# SPDX-License-Identifier: GPL-3.0-or-later
import bpy
from mathutils import Vector

def render_viewport(studio, objects, bones, center, span, cfg, filepath):
    """Render the evaluated geometry with Blender's native solid viewport shader."""
    scene=bpy.data.scenes.new('Viewport')
    scene.frame_set(studio.frame_current)
    r=scene.render
    r.engine='BLENDER_WORKBENCH'
    for field in ('resolution_x','resolution_y','resolution_percentage','pixel_aspect_x','pixel_aspect_y'):
        setattr(r,field,getattr(studio.render,field))
    scene.collection.objects.link(studio.camera)
    scene.camera=studio.camera
    scene.view_settings.view_transform='Standard'
    scene.display.render_aa='8' if cfg.get('quality')=='FAST' else '32'
    sh=scene.display.shading
    sh.type='SOLID'
    sh.light='MATCAP'
    sh.studio_light='basic_bright.exr'
    sh.color_type='RANDOM'
    sh.wireframe_color_type='THEME'
    sh.background_type='THEME'
    sh.show_object_outline=True
    sh.object_outline_color=(0,0,0)
    sh.show_backface_culling=False
    sh.show_specular_highlight=False
    sh.show_xray=False
    sh.show_shadows=False
    sh.use_dof=False
    sh.show_cavity=False
    r.film_transparent=cfg['alpha']
    if not cfg['alpha']:
        # Workbench final renders read the world instead of the interactive theme.
        scene.world=bpy.data.worlds.new('Viewport background')
        theme=cfg.get('theme_background',(.239,.239,.239))
        scene.world.color=tuple(c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in theme)
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGBA' if cfg['alpha'] else 'RGB'
    r.image_settings.color_depth='16'
    if cfg.get('solid') is not None:
        r.compositor_device=studio.render.compositor_device
        tree=scene.compositing_node_group=bpy.data.node_groups.new('Viewport background','CompositorNodeTree')
        tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
        source=tree.nodes.new('CompositorNodeRLayers')
        source.scene=scene
        over=tree.nodes.new('CompositorNodeAlphaOver')
        over.inputs['Background'].default_value=(*cfg['solid'],1)
        tree.links.new(source.outputs['Image'],over.inputs['Foreground'])
        tree.links.new(over.outputs[0],tree.nodes.new('NodeGroupOutput').inputs[0])
        r.image_settings.color_mode='RGB'
    r.filepath=str(filepath)
    for obj in objects:
        scene.collection.objects.link(obj)
    if cfg['grid']:
        add_overlays(scene.collection,objects,studio.camera,bones,center,span)
    print('MPS viewport',sh.studio_light,sh.color_type,flush=True)
    if 'FINISHED' not in bpy.ops.render.render(scene=scene.name,write_still=True):
        raise RuntimeError('Viewport render cancelled')


def add_overlays(collection, objects, camera, bones, center, span):
    def add(data):
        collection.objects.link(bpy.data.objects.new('Display',data))
    floor=min((o.matrix_world@Vector(v)).z for o in objects for v in o.bound_box)
    origin=Vector((center.x,center.y,floor))
    for j in range(3):
        curve=bpy.data.curves.new('Grid','CURVE')
        curve.dimensions='3D'
        curve.bevel_depth=span*(.00065 if not j else .001)
        curve.bevel_resolution=0
        for axis in range(2):
            for i in range(-24,25):
                if (axis+1 if i==0 else 0)!=j:
                    continue
                spline=curve.splines.new('POLY')
                spline.points.add(1)
                for point,t in zip(spline.points,(-6,6)):
                    xy=(t,i*.25) if axis==0 else (i*.25,t)
                    point.co=(*(origin+Vector((*xy,0))*span),1)
        add(curve)
    if bones:
        verts=[]
        faces=[]
        for a,b in bones:
            v=b-a
            u=v.orthogonal().normalized()*v.length*.105
            w=v.normalized().cross(u)
            mid=a+v*.2
            n=len(verts)
            for x in (a,b,mid+u,mid+w,mid-u,mid-w):
                if camera.data.type=='ORTHO':
                    x=x+camera.rotation_euler.to_matrix()@Vector((0,0,span))
                else:
                    x=camera.location+(x-camera.location)*.35
                verts.append(x)
            for i in range(4):
                x=n+2+i
                y=n+2+(i+1)%4
                faces.extend([(n,y,x),(n+1,x,y)])
        mesh=bpy.data.meshes.new('Pose')
        mesh.from_pydata(verts,[],faces)
        add(mesh)



def _wire_resolver(width,height,factor):
    """Reduce RGBA8 samples on-device, keeping integer sums exact."""
    import gpu
    import numpy as np
    info=gpu.types.GPUShaderCreateInfo()
    info.sampler(0,'FLOAT_2D','inputTex')
    info.image(0,'RGBA32F','FLOAT_2D','sums',qualifiers={'WRITE'})
    info.local_group_size(16,16)
    info.compute_source("""
        void main() {
            ivec2 p=ivec2(gl_GlobalInvocationID.xy);
            if (any(greaterThanEqual(p,imageSize(sums)))) return;
            vec4 value=vec4(0.0);
            for(int j=0;j<FACTOR;j++)
                for(int i=0;i<FACTOR;i++)
                    value+=round(texelFetch(inputTex,p*FACTOR+ivec2(i,j),0)*255.0);
            imageStore(sums,p,value);
        }
    """.replace('FACTOR',str(factor)))
    shader=gpu.shader.create_from_info(info)
    texture=gpu.types.GPUTexture((width,height),format='RGBA32F')
    def resolve(buffer):
        shader.bind()
        shader.uniform_sampler('inputTex',buffer.texture_color)
        shader.image('sums',texture)
        gpu.compute.dispatch(shader,(width+15)//16,(height+15)//16,1)
        return np.asarray(texture.read()).reshape(height,width,4)
    return resolve

def render_wire_overlay(studio, collection, cfg, filepath):
    """Capture Blender's Solid viewport with the native Wireframe overlay."""
    import gpu
    import numpy as np
    gpu.init()
    ctx=bpy.context
    area=next(a for a in ctx.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    space=area.spaces.active
    render=studio.render
    w,h=(max(1,n*render.resolution_percentage//100) for n in (render.resolution_x,render.resolution_y))
    camera=studio.camera.evaluated_get(ctx.evaluated_depsgraph_get())
    view=camera.matrix_world.normalized().inverted_safe()
    projection=camera.calc_matrix_camera(ctx.evaluated_depsgraph_get(),x=w,y=h,
        scale_x=render.pixel_aspect_x,scale_y=render.pixel_aspect_y)
    scene=bpy.data.scenes.new('Wire overlay')
    scene.collection.children.link(collection)
    scene.frame_set(studio.frame_current)
    scene.view_settings.view_transform='Standard'
    fmt=scene.render.image_settings
    fmt.file_format='PNG'
    fmt.color_mode='RGBA' if cfg['alpha'] else 'RGB'
    fmt.color_depth='16'
    buffer=image=None
    try:
        ctx.window.scene=scene
        with ctx.temp_override(area=area,region=region):
            ctx.view_layer.update()
            ctx.view_layer.objects.active=None
            for obj in collection.objects:
                obj.select_set(False)
            ctx.view_layer.update()
            theme=ctx.preferences.themes[0].view_3d
            theme.object_selected=theme.object_active=theme.wire=(0,0,0)
            space.show_gizmo=False
            sh=space.shading
            sh.type='SOLID'
            sh.light='STUDIO'
            sh.color_type='SINGLE'
            sh.single_color=(.8,.8,.8)
            sh.show_xray=False
            sh.show_object_outline=False
            sh.show_specular_highlight=False
            ov=space.overlay
            for flag in ('show_floor','show_axis_x','show_axis_y','show_axis_z','show_cursor',
                         'show_extras','show_relationship_lines','show_object_origins','show_text',
                         'show_outline_selected','show_stats','show_bones','show_motion_paths'):
                setattr(ov,flag,False)
            ov.show_overlays=True
            ov.show_wireframes=True
            ov.wireframe_threshold=1
            weight=cfg['wireframe_thickness']/.65
            ov.wireframe_opacity=1.0
            from mathutils import Matrix
            factor=2 if weight>=.8 else 3
            # Tile the projection to bound GPU memory independently of output size.
            tw,th=min(w,3072//factor),min(h,2304//factor)
            width,height=tw*factor,th*factor
            buffer=gpu.types.GPUOffScreen(width,height)
            resolve=None
            if cfg.get('use_gpu'):
                try:
                    resolve=_wire_resolver(tw,th,factor)
                except Exception as exc:
                    print('Using CPU wire reduction:',exc,flush=True)
            def capture():
                nonlocal resolve
                result=np.empty((h,w,4),dtype=np.float32)
                for y in range(0,h,th):
                    for x in range(0,w,tw):
                        crop=Matrix.Identity(4)
                        crop[0][0],crop[1][1]=w/tw,h/th
                        crop[0][3],crop[1][3]=(w-2*x)/tw-1,(h-2*y)/th-1
                        buffer.draw_view3d(scene,ctx.view_layer,space,region,view,crop @ projection,
                            do_color_management=False,draw_background=False)
                        tile=result[y:y+th,x:x+tw]
                        rows,cols=tile.shape[:2]
                        if resolve:
                            try:
                                tile[:]=resolve(buffer)[:rows,:cols]
                                tile/=factor*factor
                                tile/=255
                                continue
                            except Exception as exc:
                                print('Using CPU wire reduction:',exc,flush=True)
                                resolve=None
                        with buffer.bind():
                            data=gpu.state.active_framebuffer_get().read_color(0,0,width,height,4,0,'UBYTE')
                            samples=np.asarray(data).reshape(height,width,4)
                            # Accumulate only the visible tile. Up to nine byte
                            # samples sum exactly in float32, including alpha.
                            tile.fill(0)
                            for j in range(factor):
                                for i in range(factor):
                                    tile+=samples[j:rows*factor:factor,i:cols*factor:factor]
                            tile/=factor*factor
                            tile/=255
                return result
            rgba=capture()
            print('Wire reduction','GPU' if resolve else 'CPU',flush=True)
            # Recover black line cores after supersampling without darkening the solid.
            ov.show_wireframes=False
            solid=capture()
            gain=factor*(1.15+.35*min(weight,1))
            # Contiguous four-channel arithmetic avoids strided RGB temporaries.
            coverage=rgba[:,:,3].copy()
            np.subtract(solid,rgba,out=rgba)
            np.maximum(rgba,0,out=rgba)
            ink=rgba[:,:,:3].copy() if weight>1.001 else None
            rgba*=gain
            np.subtract(solid,rgba,out=rgba)
            np.maximum(rgba,0,out=rgba)
            rgba[:,:,3]=coverage
            del solid
            if weight>1.001:
                # Widen only the overlay, without spreading shading or alpha.
                spread=ink.copy()
                for axis in (0,1):
                    a,b=np.swapaxes(ink,0,axis),np.swapaxes(spread,0,axis)
                    np.maximum(b[1:],a[:-1],out=b[1:])
                    np.maximum(b[:-1],a[1:],out=b[:-1])
                rgba[:,:,:3]=np.maximum(0,rgba[:,:,:3]-min(1,(weight-1)*.5)*(spread-ink))
            if cfg.get('solid') is not None:
                np.minimum(rgba,coverage[:,:,None],out=rgba)
                np.subtract(1,coverage,out=coverage)
                for channel,value in enumerate(cfg['solid']):
                    rgba[:,:,channel]+=coverage*np.float32(value)
                rgba[:,:,3]=1
                fmt.color_mode='RGB'
            image=bpy.data.images.new('Wireframe',w,h,alpha=True,float_buffer=True)
            image.pixels.foreach_set(rgba.ravel())
            image.save_render(str(filepath),scene=scene)
            print('FATER native viewport overlay',w,h,flush=True)
    finally:
        if buffer is not None:
            buffer.free()
        if image is not None:
            bpy.data.images.remove(image)
        ctx.window.scene=studio
        bpy.data.scenes.remove(scene)
