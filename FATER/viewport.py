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

