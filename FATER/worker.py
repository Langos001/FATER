# SPDX-License-Identifier: GPL-3.0-or-later
import sys,json,bpy,shutil,platform
from pathlib import Path
from time import monotonic
from mathutils import Vector
if str(Path(__file__).parent) not in sys.path:
    sys.path.insert(0,str(Path(__file__).parent))
from uv import export_uv
from strand_geometry import subjects_for_frame, particle_instances
from tiling import TileHistory, candidates

base=Path(sys.argv[-1])
cfg=json.loads((base/'job.json').read_text(encoding='utf8'))
out=Path(cfg['out'])
keys=cfg['keys']
backgrounds=cfg['backgrounds']
def mode_for(key):
    mode=backgrounds[key][0]
    return 'WORLD' if mode=='AUTO' and key in ('Combined','Clay') else mode

def solid_color(key):
    return backgrounds[key][1] if mode_for(key)=='SOLID' and not cfg.get('legacy_solid') else None

D=bpy.data
bpy.ops.wm.open_mainfile(filepath=str(base/'source.blend'),load_ui=False,use_scripts=False)
src=D.scenes[cfg['scene']]
win=bpy.context.window
win.scene=src
win.view_layer=src.view_layers[cfg['layer']]
animation=cfg['animation']
frames=range(src.frame_start,src.frame_end+1,src.frame_step) if animation else [src.frame_current]
bounds=None
uv_cache=globals().get('shared_uv_cache',{} if animation else None)
uv_task=None

def schedule_uv(encode):
    global uv_task
    from concurrent.futures import ThreadPoolExecutor
    pool=ThreadPoolExecutor(max_workers=1)
    uv_task=(pool,pool.submit(encode))

def finish_uv():
    global uv_task
    if uv_task:
        pool,task=uv_task
        uv_task=None
        pool.shutdown(wait=True)
        task.result()
tile_history=None
job_tile=None
cycles_seconds=0.0

def destination(key):
    if animation:
        return out/key/f"{cfg['name']}_{key}_{frame:04d}.png"
    return out/f"{cfg['name']}_{key}.png"

def collect():
    global dg,meshes,bones
    dg=bpy.context.evaluated_depsgraph_get()
    meshes=[]
    bones=[]
    rigs=set()
    instances=particle_instances([src.objects[n] for n in cfg["models"]],dg)
    for name in cfg['models']:
        obj=src.objects[name]
        meshes.extend(subjects_for_frame(obj,dg,instances))
        if 'Viewport' not in keys or not cfg['grid']:
            continue
        rig=obj.find_armature()
        if rig and rig not in rigs:
            rigs.add(rig)
            arm=rig.evaluated_get(dg)
            bones.extend((arm.matrix_world@b.head,arm.matrix_world@b.tail) for b in arm.pose.bones if b.bone.use_deform and b.length>0)
    if not meshes:
        raise ValueError('No renderable geometry in selection')
    if 'UV' in keys:
        print('MPS UV',flush=True)
        print(export_uv(meshes,destination('UV'),4096,True,use_gpu=use_gpu,cache=uv_cache,
                        solid=solid_color('UV'),submit=schedule_uv if len(keys)>1 else None),flush=True)

def material(name,color,emit=False):
    m=D.materials.new(name)
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1)
    if emit:
        p.inputs['Emission Color'].default_value=(*color,1)
        p.inputs['Emission Strength'].default_value=.6
    return m

def instrument(mat,maps):
    mat.use_nodes=True
    t=mat.node_tree
    p=next((x for x in t.nodes if x.type=='BSDF_PRINCIPLED' and not x.mute),None)
    for k in maps:
        a=t.nodes.new('ShaderNodeOutputAOV')
        a.aov_name='Studio'+k
        dest=a.inputs['Color']
        custom=next((x for x in t.nodes if x.type=='OUTPUT_AOV' and x.aov_name.lower()==k.lower() and not x.mute),None)
        socket=next((i for i in custom.inputs if i.is_linked),None) if custom else None
        if socket is None and p:
            socket=p.inputs['Base Color' if k=='Color' else k]
            if k=='Normal':
                srcnode=socket.links[0].from_node if socket.is_linked else None
                socket=srcnode.inputs['Color'] if srcnode and srcnode.type=='NORMAL_MAP' else None
        if socket and socket.is_linked:
            t.links.new(socket.links[0].from_socket,dest)
        elif k=='Color':
            dest.default_value=socket.default_value if socket else mat.diffuse_color
        elif socket and k=='Normal':
            dest.default_value=socket.default_value
        else:
            val=socket.default_value if socket else (.5 if k=='Roughness' else 0)
            dest.default_value=(.5,.5,1,1) if k=='Normal' else (val,val,val,1)

def map_shader(source,key):
    # Cycles denoises Combined, not arbitrary shader AOVs. Present the map as
    # unlit color in its own layer so the project's native denoiser handles it.
    mat=source.copy()
    tree=mat.node_tree
    output=tree.get_output_node('CYCLES') or tree.nodes.new('ShaderNodeOutputMaterial')
    aov=next(n for n in tree.nodes if n.type=='OUTPUT_AOV' and n.aov_name=='Studio'+key)
    def transfer(src,dst):
        if src.is_linked:
            tree.links.new(src.links[0].from_socket,dst)
        else:
            dst.default_value=src.default_value
    emit=tree.nodes.new('ShaderNodeEmission')
    transfer(aov.inputs['Color'],emit.inputs['Color'])
    result=emit.outputs[0]
    bsdf=next((x for x in tree.nodes if x.type=='BSDF_PRINCIPLED' and not x.mute),None)
    if bsdf and (bsdf.inputs['Alpha'].is_linked or bsdf.inputs['Alpha'].default_value<1):
        mix=tree.nodes.new('ShaderNodeMixShader')
        transfer(bsdf.inputs['Alpha'],mix.inputs[0])
        tree.links.new(tree.nodes.new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[1])
        tree.links.new(result,mix.inputs[2])
        result=mix.outputs[0]
    tree.links.new(result,output.inputs['Surface'])
    return mat

def choose_device(prefs):
    available={item[0] for item in prefs.get_device_types(bpy.context)}
    kinds=(cfg['backend'],) if current else ('OPTIX','CUDA','HIP','ONEAPI','METAL')
    for kind in kinds:
        if kind not in available:
            continue
        try:
            prefs.compute_device_type=kind
            devices=prefs.get_devices_for_type(kind)
            for dev in devices:
                selected=cfg['devices'].get(dev.id,dev.use) if current else (dev.type==kind or mode=='HYBRID')
                dev.use=selected and (dev.type=='CPU' or dev.meets_driver_requirement)
            if any(dev.use and dev.type==kind for dev in devices):
                print('FATER Cycles',kind,[d.name for d in devices if d.use],flush=True)
                return kind
        except (RuntimeError,TypeError,ValueError) as exc:
            print('Skipping',kind,exc,flush=True)
    return None

prefs=bpy.context.preferences.addons['cycles'].preferences
backend=None
mode='CPU' if '--fater-cpu' in sys.argv else cfg.get('mode','AUTO')
current=mode=='CURRENT'
use_gpu=mode!='CPU' and (not current or src.cycles.device=='GPU')
print('FATER mode',mode,flush=True)
if use_gpu and keys!=['UV']:
    backend=choose_device(prefs)
if not use_gpu and not (current and src.render.compositor_device=='GPU'):
    (base/'cpu').touch()
    print('FATER CPU mode',flush=True)

def select_tile(s,enabled):
    global tile_history
    requested=cfg.get('tile_size','AUTO')
    if requested=='SCENE':
        return src.cycles.tile_size
    if requested!='AUTO':
        return int(requested)
    r=s.render
    width,height=(max(1,n*r.resolution_percentage//100) for n in (r.resolution_x,r.resolution_y))
    devices=sorted(d.id for d in prefs.devices if d.use and d.type in (backend,'CPU')) if backend else []
    passes=sorted(k for k in keys if k not in ('UV','Viewport','Wireframe'))
    if not passes:
        return 512
    profile=(bpy.app.version,platform.machine(),platform.processor(),backend,devices,r.threads,r.compositor_device,
             width,height,cfg.get('quality'),s.cycles.samples,enabled,s.cycles.denoiser,
             passes,cfg['scene'],cfg['studio'],sorted(cfg['models']),cfg['camera'],cfg['alpha'])
    tile_history=TileHistory(cfg.get('tile_history'),profile,candidates(width,height,bool(backend),cfg.get('quality')=='FAST'))
    tested=cfg.get('tested_tiles',{}).get(tile_history.key)
    if tested in tile_history.sizes and not cfg.get('calibrate'):
        print('Calibrated tile',tested,flush=True)
        return tested
    size=tile_history.choose(animation)
    print('Auto tile',size,'prior seconds',tile_history.times,flush=True)
    return size

def draw_topology(group,camera,scene,thickness):
    """Draw one Grease Pencil stroke per evaluated mesh edge, before triangulation."""
    import numpy as np
    ink=D.materials.new('Topology ink')
    D.materials.create_gpencil_data(ink)
    ink.grease_pencil.color=(0,0,0,1)
    graph=bpy.context.evaluated_depsgraph_get()
    cam=camera.evaluated_get(graph)
    view=cam.matrix_world.normalized().inverted_safe()
    ortho=cam.data.type=='ORTHO'
    r=scene.render
    w,h=(max(1,n*r.resolution_percentage//100) for n in (r.resolution_x,r.resolution_y))
    projection=cam.calc_matrix_camera(graph,x=w,y=h,scale_x=r.pixel_aspect_x,scale_y=r.pixel_aspect_y)
    focal=np.array([abs(projection[0][0])*w,abs(projection[1][1])*h],dtype=np.float32)*.5
    pixels=max(1e-6,float(min(focal)))
    forward=view.inverted_safe().to_quaternion() @ Vector((0,0,1))
    drawings={}
    pending=[]
    for obj in list(group.objects):
        if obj.type!='MESH' or (obj.particle_systems and not obj.show_instancer_for_render):
            continue
        ev=obj.evaluated_get(graph)
        mesh=ev.data
        count=len(mesh.edges)
        if not count:
            continue
        matrix=ev.matrix_world.copy()
        scale=max(1e-8,max(matrix.to_scale()))
        transform=view @ matrix
        depth=max(cam.data.clip_start,-transform[2][3])
        # Share drawings only between small instances at similar projected scales.
        key=obj
        if obj.get('mp_particle') and (ortho or max(ev.dimensions)<depth*.05):
            key=(obj.data,round(16*np.log2(scale*pixels/(1 if ortho else depth))))
        if key not in drawings:
            gp=D.grease_pencils.new('Topology')
            gp.stroke_depth_order='3D'
            gp.materials.append(ink)
            layer=gp.layers.new('Edges',set_active=True)
            layer.use_lights=False
            drawing=layer.frames.new(scene.frame_current).drawing
            drawing.add_strokes([2]*count)
            vertices=np.empty((len(mesh.vertices),3),dtype=np.float32)
            edges=np.empty(count*2,dtype=np.int32)
            mesh.vertices.foreach_get('co',vertices.ravel())
            mesh.edges.foreach_get('vertices',edges)
            attrs=drawing.attributes
            # Convert screen pixels back to local stroke radii at both endpoints.
            m=np.asarray(transform,dtype=np.float32)
            xyz=vertices @ m[:3,:3].T+m[:3,3]
            depths=np.maximum(-xyz[:,2],cam.data.clip_start)
            divisor=np.ones_like(depths) if ortho else depths
            # Bias along each camera ray so off-axis strokes stay on their edges.
            # A larger depth margin keeps antialiased strokes on sloped faces intact.
            if not obj.get('mp_particle'):
                delta=-xyz.copy()
                if ortho:
                    delta[:]=(0,0,1)
                margin=np.minimum(2.0*divisor/pixels,.5*(depths-cam.data.clip_start))
                delta*=(margin/divisor)[:,None]
                inv=np.asarray(transform.inverted_safe().to_3x3(),dtype=np.float32)
                vertices+=delta @ inv.T
            attrs['position'].data.foreach_set('vector',vertices[edges].ravel())
            xy=xyz[:,:2]*focal/divisor[:,None]
            lengths=np.linalg.norm(xy[edges[::2]]-xy[edges[1::2]],axis=1)
            # Use neighboring edge spacing to soften dense topology.
            spacing=np.bincount(edges,weights=np.repeat(lengths,2))/np.maximum(1,np.bincount(edges))
            spacing=spacing[edges].astype(np.float32)
            # Projected spacing shrinks with distance, independent of scene units.
            target=1.65*(thickness/.65)**.4*np.clip((spacing/15)**.08,.88,1.14)
            diameter=np.clip(np.minimum(target,spacing*.32),1.25,2.1)
            widths=diameter*divisor[edges]/(2*pixels*scale)
            opacity=np.ones_like(widths)
            for name,values in [('radius',widths),('opacity',opacity)]:
                attr=attrs.get(name) or attrs.new(name,'FLOAT','POINT')
                attr.data.foreach_set('value',values)
            drawing.tag_positions_changed()
            drawings[key]=gp
        # Keep the depth offset below one pixel even for widely spaced models.
        if obj.get('mp_particle'):
            matrix.translation+=forward*(.65*(1 if ortho else depth)/pixels)
        pending.append((drawings[key],matrix))
    # Small depth bias keeps coplanar strokes visible. The clay mesh hides back edges.
    for gp,matrix in pending:
        lines=D.objects.new('Topology',gp)
        lines.matrix_world=matrix
        group.objects.link(lines)


def finish_backgrounds(studio,manual=()):
    """Composite only explicit overrides. Keep native transparent PNGs untouched."""
    import numpy as np
    finish_uv()
    pending=[k for k in keys if k in manual or (mode_for(k)!='TRANSPARENT' and solid_color(k) is None)]
    if not pending or cfg.get('calibrate'):
        return
    output=D.scenes.new('Background output')
    output.view_settings.view_transform='Raw'
    output.render.dither_intensity=0
    fmt=output.render.image_settings
    fmt.file_format='PNG'
    fmt.color_mode='RGB'
    fmt.color_depth='16'
    plate=None
    # Blender exposes byte-backed sRGB pixels encoded, but float buffers linear.
    # Decode background images once. Foregrounds stay in PNG space until blending.
    encoded=np.arange(256,dtype=np.float32)/255
    linear=np.where(encoded<=.04045,encoded/12.92,((encoded+.055)/1.055)**2.4)
    def pixels(path,foreground=False):
        image=D.images.load(str(path),check_existing=False)
        try:
            if foreground:
                image.colorspace_settings.name="Non-Color"
            w,h=image.size
            rgba=np.empty((h,w,4),dtype=np.float32)
            image.pixels.foreach_get(rgba.ravel())
            if not image.is_float and image.colorspace_settings.name=='sRGB':
                for start in range(0,h,128):
                    rgb=rgba[start:start+128,:,:3]
                    rgb[:]=linear[np.rint(rgb*255).astype(np.uint8)]
            # Non-Color PNGs retain straight RGB even in float buffers.
            # Dividing those values by coverage would brighten the silhouette.
            if not foreground and image.is_float and image.alpha_mode in ('STRAIGHT','PREMUL'):
                alpha=rgba[:,:,3:]
                np.divide(rgba[:,:,:3],alpha,out=rgba[:,:,:3],where=alpha>0)
            return rgba
        finally:
            D.images.remove(image)
    if any(mode_for(k)=='WORLD' for k in pending):
        sky=D.scenes.new('Studio world')
        sky.world=studio.world
        sky.collection.objects.link(studio.camera)
        sky.camera=studio.camera
        sky.frame_set(studio.frame_current)
        sky.render.engine='CYCLES'
        sky.cycles.device=studio.cycles.device
        sky.cycles.samples=1
        sky.cycles.use_denoising=False
        for field in ('resolution_x','resolution_y','resolution_percentage','pixel_aspect_x','pixel_aspect_y'):
            setattr(sky.render,field,getattr(studio.render,field))
        for field in ('view_transform','look','exposure','gamma'):
            setattr(sky.view_settings,field,getattr(studio.view_settings,field))
        sky.render.image_settings.file_format='PNG'
        sky.render.image_settings.color_depth='16'
        sky.render.filepath='//world.png'
        if 'FINISHED' not in bpy.ops.render.render(scene=sky.name,write_still=True):
            raise RuntimeError('World background render cancelled')
        plate=pixels(base/'world.png')
        D.scenes.remove(sky)
    last_image=None
    photo=None
    for key in pending:
        path=destination(key)
        rgba=pixels(path,foreground=True)
        h,w=rgba.shape[:2]
        solid=np.asarray(backgrounds[key][1],dtype=np.float32)
        if mode_for(key)=='AUTO':
            solid=np.zeros(3,dtype=np.float32)
            if key=='Viewport':
                theme=np.asarray(cfg['theme_background'],dtype=np.float32)
                solid=np.where(theme<=.04045,theme/12.92,((theme+.055)/1.055)**2.4)
        world=mode_for(key)=='WORLD'
        custom=mode_for(key)=='IMAGE'
        fmt.color_mode='RGBA' if custom else 'RGB'
        if custom:
            source=cfg['background_images'][key]
            if source!=last_image:
                photo=pixels(source)
                if not photo.size:
                    raise ValueError(f'Cannot decode background image: {source}')
                photo[:,:,:3]*=photo[:,:,3:]
                last_image=source
            ph,pw=photo.shape[:2]
            scale=min(ph/h,pw/w)
            # Interpolate premultiplied samples so transparent borders stay clean.
            def coords(start,end,size,limit):
                pos=np.clip((np.arange(start,end,dtype=np.float32)+.5-size/2)*scale+(limit-1)/2,0,limit-1)
                lo=pos.astype(np.int32)
                return lo,np.minimum(lo+1,limit-1),(pos-lo).astype(np.float32)
            x0,x1,tx=coords(0,w,w,pw)
            tx=tx[None,:,None]
        if world:
            ph,pw=plate.shape[:2]
            scale=min(ph/h,pw/w)
            xs=np.clip(((np.arange(w)+.5-w/2)*scale+pw/2).astype(int),0,pw-1)
        # PNG inputs have straight alpha. Blend in linear space in bounded strips.
        for y in range(0,h,128):
            block=rgba[y:y+128]
            bg=solid
            if world:
                ys=np.clip(((np.arange(y,y+len(block))+.5-h/2)*scale+ph/2).astype(int),0,ph-1)
                bg=plate[ys[:,None],xs,:3]
            a=block[:,:,3:]
            # Keep opaque PNG values byte-for-byte. Blend only the uncovered area.
            rgb=block[:,:,:3]
            uncovered=a<1
            if not uncovered.any():
                continue
            fg=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
            if custom:
                y0,y1,ty=coords(y,y+len(block),h,ph)
                ty=ty[:,None,None]
                top=photo[y0[:,None],x0]*(1-tx)+photo[y0[:,None],x1]*tx
                bottom=photo[y1[:,None],x0]*(1-tx)+photo[y1[:,None],x1]*tx
                bg=top*(1-ty)+bottom*ty
                mixed=fg*a+bg[:,:,:3]*(1-a)
                a[:]=a+bg[:,:,3:]*(1-a)
                np.divide(mixed,a,out=mixed,where=a>0)
            else:
                mixed=fg*a+bg*(1-a)
                a[:]=1
            encoded_rgb=np.where(mixed<=.0031308,12.92*mixed,1.055*np.maximum(mixed,0)**(1/2.4)-.055)
            np.copyto(rgb,encoded_rgb,where=uncovered)
            rgb*=a
        result=D.images.new('Background',w,h,alpha=True,float_buffer=True)
        try:
            result.pixels.foreach_set(rgba.ravel())
            result.save_render(str(path),scene=output)
        finally:
            D.images.remove(result)
        del rgba
    D.scenes.remove(output)

def run():
    global job_tile,cycles_seconds
    s=D.scenes.new('Studio')
    r=s.render
    r.engine='CYCLES'
    r.resolution_x=src.render.resolution_x
    r.resolution_y=src.render.resolution_y
    r.resolution_percentage=src.render.resolution_percentage
    r.film_transparent=True
    if cfg.get('mode')=='CURRENT':
        for name in ('samples','max_bounces','diffuse_bounces','glossy_bounces','transmission_bounces',
                     'transparent_max_bounces','volume_bounces','use_adaptive_sampling','adaptive_threshold',
                     'adaptive_min_samples','time_limit','seed','use_animated_seed','sample_clamp_direct',
                     'sample_clamp_indirect','use_light_tree','use_auto_tile','tile_size'):
            if hasattr(src.cycles,name):
                setattr(s.cycles,name,getattr(src.cycles,name))
    else:
        s.cycles.samples=cfg['samples']
        s.cycles.max_bounces=4
    s.frame_set(src.frame_current)
    from studio import setup
    root=s.collection
    existing=D.scenes.get(cfg['studio']) if cfg['studio'] else None
    cam,center,span=setup(s,src,meshes,dg,cfg['camera'],existing=existing,bounds=bounds)
    s.cycles.device='GPU' if backend else 'CPU'
    # An integrated GPU can run the compositor even without a Cycles backend.
    r.compositor_device='GPU' if use_gpu else 'CPU'
    optix=backend=='OPTIX' and prefs.has_optixdenoiser_gpu_devices()
    gpu_denoise=bool(optix or (backend and prefs.has_oidn_gpu_devices()))
    s.cycles.denoiser='OPTIX' if optix else 'OPENIMAGEDENOISE'
    s.cycles.denoising_use_gpu=gpu_denoise
    r.compositor_denoise_device='GPU' if gpu_denoise else 'CPU'
    if current:
        r.compositor_device=src.render.compositor_device
        r.compositor_denoise_device=src.render.compositor_denoise_device
        if backend:
            s.cycles.denoiser=src.cycles.denoiser
            s.cycles.denoising_use_gpu=src.cycles.denoising_use_gpu
    print('FATER render',s.cycles.device,'compositor',r.compositor_device,
          'requested graphics',sys.argv[sys.argv.index('--gpu-backend')+1] if '--gpu-backend' in sys.argv else 'Auto',flush=True)
    if existing:
        print('Using studio',existing.name,cam.data.lens,[o.name for o in s.objects if o.type=='LIGHT'],flush=True)
    source_layer=src.view_layers[cfg['layer']].cycles
    enabled=s.cycles.use_denoising and source_layer.use_denoising
    fast=cfg.get('quality')=='FAST'
    # Device selection above also covers explicit CPU jobs and driver retries.
    r.compositor_precision='AUTO'
    r.threads_mode='AUTO'
    s.cycles.use_auto_tile=True
    if job_tile is None:
        job_tile=select_tile(s,enabled)
    s.cycles.tile_size=job_tile
    r.use_texture_cache=True
    r.use_auto_generate_texture_cache=True
    r.use_persistent_data=True
    r.preview_pixel_size='AUTO'
    print('Performance settings: compositor',r.compositor_device,r.compositor_precision,
          'threads',r.threads_mode,r.threads,'tile',s.cycles.tile_size,
          'texture cache',r.use_texture_cache,'auto generate',r.use_auto_generate_texture_cache,
          'persistent',r.use_persistent_data,'viewport',r.preview_pixel_size,flush=True)
    print('FATER quality', 'Fast' if fast else 'Pixel Perfect',flush=True)
    print('Project render denoising',enabled,s.cycles.denoiser,s.cycles.denoising_quality,
          s.cycles.denoising_prefilter,s.cycles.denoising_input_passes,s.cycles.denoising_use_gpu,flush=True)
    win.scene=s
    win.view_layer.update()
    groups={}
    maps=[k for k in keys if k in ('Color','Normal','Metallic','Roughness')]
    native=maps if enabled or fast else []
    shared=maps if not native else []
    for k in ('Surface','Clay','Wireframe',*native):
        if (k=='Surface' and ('Combined' in keys or shared)) or k in keys:
            groups[k]=D.collections.new('Studio '+k)
            root.children.link(groups[k])
    if existing and existing!=src:
        for obj in existing.objects:
            if obj.get('mp_proxy') or obj.hide_render or obj.type in {'LIGHT','CAMERA','EMPTY'}:
                continue
            for key in ('Surface','Clay','Wireframe'):
                if key in groups:
                    groups[key].objects.link(obj)
    clay=material('Porcelain',(.72,.72,.72))
    cache={}
    shaders={}
    particle_data={}
    for o in meshes:
        if 'Surface' in groups or native:
            if 'Surface' in groups:
                groups['Surface'].objects.link(o)
            if not o.data.materials:
                o.data.materials.append(None)
            for i,m in enumerate(list(o.data.materials)):
                if m not in cache:
                    copy=m.copy() if m else material('Default',(.55,.55,.55))
                    cache[m]=cache[copy]=copy
                    instrument(copy,maps)
                o.data.materials[i]=cache[m]
            for key in native:
                dup=o.copy()
                groups[key].objects.link(dup)
                for slot in dup.material_slots:
                    pair=(slot.material,key)
                    if pair not in shaders:
                        shaders[pair]=map_shader(*pair)
                    slot.link='OBJECT'
                    slot.material=shaders[pair]
        # Both views consume the same evaluated porcelain mesh this frame.
        # Keep separate objects so collection visibility stays independent.
        mesh=None
        for k in ('Clay','Wireframe'):
            if k not in groups:
                continue
            if k=='Wireframe' and o.type=='CURVES':
                continue
            if o.type=='CURVES' or o.particle_systems:
                dup=o.copy()
                dup.data=o.data.copy()
                if not dup.data.materials:
                    dup.data.materials.append(clay)
                for slot in dup.material_slots:
                    slot.material=clay
                groups[k].objects.link(dup)
                if k=='Wireframe' and o.type=='MESH':
                    # Suppress legacy strands only on this layer's emitter copy.
                    for mod in dup.modifiers:
                        if mod.type=='PARTICLE_SYSTEM' and mod.particle_system:
                            settings=mod.particle_system.settings
                            if settings.type=='HAIR' and settings.render_type=='PATH':
                                mod.show_render=mod.show_viewport=False
                continue
            if o.get('mp_particle'):
                pair=o.data
                if pair not in particle_data:
                    data=o.data.copy()
                    data.materials.clear()
                    data.materials.append(clay)
                    particle_data[pair]=data
                dup=D.objects.new(k,particle_data[pair])
                dup.matrix_world=o.matrix_world
                groups[k].objects.link(dup)
                continue
            if mesh is None:
                mesh=o.data.copy()
                mesh.materials.clear()
                mesh.materials.append(clay)
                mesh.transform(o.matrix_world)
                if o.matrix_world.is_negative:
                    mesh.flip_normals()
            dup=D.objects.new(k,mesh)
            groups[k].objects.link(dup)
    native_wire=False
    if 'Wireframe' in groups:
        from viewport import render_wire_overlay
        try:
            render_wire_overlay(s,groups['Wireframe'],dict(cfg,alpha=True,use_gpu=use_gpu,solid=solid_color('Wireframe')),destination('Wireframe'))
        except Exception as exc:
            print('Viewport overlay unavailable, using Grease Pencil:',repr(exc),flush=True)
            draw_topology(groups['Wireframe'],cam,s,cfg['wireframe_thickness'])
        else:
            root.children.unlink(groups.pop('Wireframe'))
            native_wire=True
    if 'Viewport' in keys:
        from viewport import render_viewport
        render_viewport(s,meshes,bones,center,span,dict(cfg,alpha=True,solid=solid_color('Viewport')),destination('Viewport'))
    if not groups:
        finish_backgrounds(s)
        return
    layers={}
    for k,col in groups.items():
        l=s.view_layers.new(k) if layers else s.view_layers[0]
        l.name=k
        layers[k]=l
        # Keep the studio world out of technical maps.
        l.use_sky=k in ('Surface','Clay')
        if k=='Wireframe':
            l.use_pass_z=True
        for other in groups.values():
            if other!=col:
                l.layer_collection.children[other.name].exclude=True
        if fast and k!='Surface':
            l.samples=min(s.cycles.samples,16 if k=='Clay' else 8)
        if k=='Surface':
            for key in shared:
                a=l.aovs.add()
                a.name='Studio'+key
                a.type='COLOR'
        l.cycles.use_denoising=source_layer.use_denoising
        for field in ('denoising_pass_follow_reflections','denoising_pass_use_albedo_roughness_weighting'):
            setattr(l.cycles,field,getattr(source_layer,field))
        l.update_render_passes()
    c=s.compositing_node_group=D.node_groups.new('Studio','CompositorNodeTree')
    c.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    output=c.nodes.new('NodeGroupOutput')
    f=c.nodes.new('CompositorNodeOutputFile')
    f.directory='//'
    f.file_name='result_'
    def fmt(settings):
        settings.media_type='IMAGE'
        settings.file_format='PNG'
        settings.color_mode='RGBA'
    fmt(f.format)
    link=c.links.new
    manual=set()
    def write_pass(key,image,item,alpha):
        color=solid_color(key)
        beauty=key in ('Combined','Clay','Wireframe')
        # Convert To Display lacks exposure, gamma and custom curve controls.
        view=s.view_settings
        if color is not None and beauty and (view.exposure!=0 or view.gamma!=1 or view.use_curve_mapping):
            manual.add(key)
            color=None
        if color is not None:
            unpremul=c.nodes.new('CompositorNodePremulKey')
            unpremul.inputs['Type'].default_value='To Straight'
            link(image,unpremul.inputs[0])
            opaque=c.nodes.new('CompositorNodeSetAlpha')
            opaque.inputs['Type'].default_value='Replace Alpha'
            opaque.inputs['Alpha'].default_value=1
            link(unpremul.outputs[0],opaque.inputs[0])
            image=opaque.outputs[0]
            # Match the saved foreground's display transform before blending.
            if beauty:
                display=c.nodes.new('CompositorNodeConvertToDisplay')
                for attr in ('view_transform','look'):
                    setattr(display.view_settings,attr,getattr(s.view_settings,attr))
                link(image,display.inputs[0])
                image=display.outputs[0]
            original=image
            clip=c.nodes.new('ShaderNodeMix')
            clip.data_type='RGBA'
            clip.clamp_result=True
            clip.inputs[0].default_value=0
            link(image,clip.inputs[6])
            image=clip.outputs[2]
            if key!='Color':
                decode=c.nodes.new('CompositorNodeConvertColorSpace')
                decode.from_color_space='sRGB'
                decode.to_color_space='Linear Rec.709'
                link(image,decode.inputs[0])
                image=decode.outputs[0]
            over=c.nodes.new('CompositorNodeAlphaOver')
            over.inputs['Background'].default_value=(*color,1)
            link(alpha,over.inputs['Factor'])
            link(image,over.inputs['Foreground'])
            image=over.outputs[0]
            if key!='Color':
                encode=c.nodes.new('CompositorNodeConvertColorSpace')
                encode.from_color_space='Linear Rec.709'
                encode.to_color_space='sRGB'
                link(image,encode.inputs[0])
                image=encode.outputs[0]
            # Bypass the decode/encode round trip on fully covered pixels.
            full=c.nodes.new('ShaderNodeMath')
            full.operation='GREATER_THAN'
            full.inputs[1].default_value=.999999
            link(alpha,full.inputs[0])
            mix=c.nodes.new('ShaderNodeMix')
            mix.data_type='RGBA'
            link(full.outputs[0],mix.inputs[0])
            link(image,mix.inputs[6])
            link(original,mix.inputs[7])
            image=mix.outputs[2]
            item.override_node_format=True
            fmt(item.format)
            item.format.color_mode='RGB'
            item.format.color_depth='16' if beauty else '8'
            item.format.color_management='OVERRIDE'
            item.format.view_settings.view_transform='Standard' if key=='Color' else 'Raw'
        link(image,f.inputs[key])
    for index,k in enumerate(layers):
        node=c.nodes.new('CompositorNodeRLayers')
        node.layer=k
        if index==0:
            link(node.outputs['Image'],output.inputs[0])
        label='Combined' if k=='Surface' else k
        if label in keys:
            item=f.file_output_items.new('RGBA',label)
            if k in native:
                item.override_node_format=True
                fmt(item.format)
                item.format.color_management='OVERRIDE'
                item.format.view_settings.view_transform='Standard' if k=='Color' else 'Raw'
            write_pass(label,node.outputs['Image'],item,node.outputs['Alpha'])
        if k=='Surface':
            for key in shared:
                i=f.file_output_items.new('RGBA',key)
                i.override_node_format=True
                fmt(i.format)
                i.format.color_management='OVERRIDE'
                i.format.view_settings.view_transform='Standard' if key=='Color' else 'Raw'
                a=c.nodes.new('CompositorNodeSetAlpha')
                a.inputs['Type'].default_value='Replace Alpha'
                link(node.outputs['Studio'+key],a.inputs[0])
                link(node.outputs['Alpha'],a.inputs[1])
                write_pass(key,a.outputs[0],i,node.outputs['Alpha'])
    if cfg.get('calibrate'):
        times={}
        sizes=tile_history.sizes
        # Initialize kernels and the compositor before comparing tile sizes.
        if len(sizes)>1:
            print('MPS warmup',flush=True)
            samples=s.cycles.samples
            limits=[layer.samples for layer in layers.values()]
            s.cycles.samples=1
            for layer in layers.values():
                layer.samples=1
            if 'FINISHED' not in bpy.ops.render.render(scene=s.name):
                raise RuntimeError('Tile warm-up cancelled')
            s.cycles.samples=samples
            for layer,limit in zip(layers.values(),limits):
                layer.samples=limit
        for index,size in enumerate(sizes,1):
            s.cycles.tile_size=size
            print('MPS tile',index,len(sizes),size,flush=True)
            print('MPS layers: '+','.join(layers),flush=True)
            start=monotonic()
            if 'FINISHED' not in bpy.ops.render.render(scene=s.name):
                raise RuntimeError('Tile test cancelled')
            times[size]=monotonic()-start
        result=dict(profile=tile_history.key,size=min(times,key=times.get),times=times,
                    resolution=[max(1,n*r.resolution_percentage//100) for n in (r.resolution_x,r.resolution_y)],
                    quality='Fast' if fast else 'Pixel Perfect')
        (base/'result.json').write_text(json.dumps(result))
        return
    print('MPS layers: '+','.join(layers),flush=True)
    start=monotonic()
    bpy.ops.render.render(scene=s.name)
    cycles_seconds+=monotonic()-start
    for key in keys:
        if key not in ('UV','Viewport') and not (key=='Wireframe' and native_wire):
            shutil.move(str(base/('result_'+key+'.png')),str(destination(key)))
    finish_backgrounds(s,manual)

if animation:
    for key in keys:
        (out/key).mkdir(exist_ok=True)
    if not cfg['studio'] and not cfg['camera'] and keys!=['UV']:
        # A single fixed studio framing keeps travel and changes of pose visible.
        import itertools
        low=[float('inf')]*3
        high=[-float('inf')]*3
        for number,frame in enumerate(frames):
            if number%20==0:
                print('MPS scan',frame,flush=True)
            src.frame_set(frame)
            graph=bpy.context.evaluated_depsgraph_get()
            models=[src.objects[n] for n in cfg['models']]
            evaluated=[obj.evaluated_get(graph) for obj in models]
            boxes=[(ev,ev.matrix_world) for ev in evaluated]
            for systems in particle_instances(models,graph).values():
                for particles in systems.values():
                    boxes.extend((source.evaluated_get(graph),matrix) for source,matrix in particles)
            for ev,matrix in boxes:
                for corner in ev.bound_box:
                    v=matrix@Vector(corner)
                    low=list(map(min,low,v))
                    high=list(map(max,high,v))
        bounds=[Vector(v) for v in itertools.product(*zip(low,high))]

def generated_ids():
    return {item for kind in ('scenes','collections','objects','meshes','hair_curves','grease_pencils','curves','materials',
            'node_groups','lights','cameras','worlds') for item in getattr(D,kind)}

for number,frame in enumerate(frames,1):
    if animation:
        print('MPS frame',number,len(frames),frame,flush=True)
        src.frame_set(frame)
        if cfg['studio']:
            D.scenes[cfg['studio']].frame_set(frame)
        original=generated_ids()
    collect()
    if keys!=['UV'] or mode_for('UV')=='WORLD':
        run()
    else:
        finish_backgrounds(None)
    if number<len(frames):
        win.scene=src
        win.view_layer=src.view_layers[cfg['layer']]
        D.batch_remove(ids=list(generated_ids()-original))

(base/'finished.time').write_text(str(monotonic()))
if tile_history and cycles_seconds and not cfg.get('calibrate') and not animation and '--fater-cpu' not in sys.argv:
    tile_history.record(job_tile,cycles_seconds)
