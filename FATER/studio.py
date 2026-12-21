# SPDX-License-Identifier: GPL-3.0-or-later
import bpy
from mathutils import Vector

def inherit(s,src):
    # Copy both independent Cycles configurations, including the preview start sample.
    for prop in src.cycles.bl_rna.properties:
        key=prop.identifier
        if 'denois' in key and not prop.is_readonly:
            setattr(s.cycles,key,getattr(src.cycles,key))
    s.cycles.preview_samples=src.cycles.preview_samples

def setup(s,src,meshes,dg,use_camera,preset='Studio',existing=None,bounds=None):
    D=bpy.data
    r=s.render
    inherit(s,src)
    root=s.collection
    def add(name,data,location):
        o=D.objects.new(name,data)
        root.objects.link(o)
        o.location=location
        return o
    pts=bounds or [o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
    lo=Vector(map(min,zip(*pts)))
    hi=Vector(map(max,zip(*pts)))
    center=(lo+hi)*.5
    span=max(max(hi-lo),.0001)
    if existing:
        # In the isolated render process, reuse the artist's world, light rig
        # and camera. Keep extra set geometry out of the technical layers.
        s.world=existing.world
        for obj in existing.objects:
            if existing==src and (obj.name not in dg.view_layer.objects or obj.type=='EMPTY'):
                continue
            if obj.type in {'LIGHT','CAMERA','EMPTY'} and not obj.hide_render:
                root.objects.link(obj)
        cam=existing.camera
        if not cam:
            raise ValueError("Choose a studio camera or reset the studio")
        if cam.name not in root.objects:
            root.objects.link(cam)
        s.camera=cam
        r.pixel_aspect_x=existing.render.pixel_aspect_x
        r.pixel_aspect_y=existing.render.pixel_aspect_y
        for field in ('view_transform','look','exposure','gamma'):
            setattr(s.view_settings,field,getattr(existing.view_settings,field))
        return cam,center,span
    if use_camera:
        orig=src.camera.evaluated_get(dg)
        cam=add('Camera',orig.data.copy(),center)
        cam.data.animation_data_clear()
        cam.matrix_world=orig.matrix_world.copy()
        cam.data.dof.use_dof=False
        r.pixel_aspect_x=src.render.pixel_aspect_x
        r.pixel_aspect_y=src.render.pixel_aspect_y
    else:
        cam=add('Camera',D.cameras.new('Studio'),center)
        cam.data.lens=60
        axis=Vector((.65,-1,.37)).normalized()
        cam.rotation_euler=(-axis).to_track_quat('-Z','Y').to_euler()
        inv=cam.rotation_euler.to_matrix().transposed()
        aspect=r.resolution_x/r.resolution_y
        fx=.3*min(1,aspect)
        fy=fx/aspect
        distance=max(z+max(abs(x)/fx,abs(y)/fy)*1.12 for x,y,z in (inv@(v-center) for v in pts))
        cam.location=center+axis*distance
        cam.data.clip_start=span*.001
        cam.data.clip_end=span*500
    s.camera=cam
    
    if not use_camera:
        cam.matrix_world=cam.matrix_basis.copy()
    world=s.world=D.worlds.new('FATER | '+preset)
    world.use_nodes=True
    tree=world.node_tree
    bg=tree.nodes.get('Background')
    bg.inputs[0].default_value=(.32,.32,.32,1)
    white=(1,1,1)
    lights=[('Key',-1.1,1.35,1.35,95,1.25,white),
            ('Fill',1.4,.4,1,38,1.25,white),('Rim',.4,1,-1.2,125,1.25,white)]
    if preset=='Outdoor':
        tex=tree.nodes.new('ShaderNodeTexCoord')
        split=tree.nodes.new('ShaderNodeSeparateXYZ')
        ramp=tree.nodes.new('ShaderNodeValToRGB')
        tex.location=(-900,0)
        split.location=(-680,0)
        ramp.location=(-480,0)
        ramp.color_ramp.elements[0].color=(.54,.62,.72,1)
        ramp.color_ramp.elements[1].color=(.09,.29,.68,1)
        tree.links.new(tex.outputs['Normal'],split.inputs[0])
        tree.links.new(split.outputs['Z'],ramp.inputs[0])
        tree.links.new(ramp.outputs[0],bg.inputs[0])
        sun=D.lights.new('Afternoon sun','SUN')
        sun.energy=4.5
        sun.angle=.085
        sun.color=(1,.83,.62)
        v=cam.rotation_euler.to_matrix()@Vector((-1,1.5,.65))
        key=add('Afternoon sun',sun,center+v*span)
        key.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
        lights=[]
    elif preset=='Indoor':
        bg.inputs[0].default_value=(.16,.112,.075,1)
        lights=[('Window',-1.3,.35,.55,66,1.65,(.71,.86,1)),
                ('Warm ceiling',.4,1.35,-.3,52,1.05,(1,.56,.27)),
                ('Bounce',1.2,.1,.9,20,1.5,(1,.78,.56))]
    for label,x,y,z,power,size,color in lights:
        light=D.lights.new(label,'AREA')
        light.energy=power*span**2
        light.color=color
        light.shape='DISK' if preset=='Studio' else 'RECTANGLE'
        light.size=size*span
        if light.shape=='RECTANGLE':
            light.size_y=span*1.35
        v=cam.rotation_euler.to_matrix()@Vector((x,y,z))
        lamp=add(label,light,center+v*span)
        lamp.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
    return cam,center,span
