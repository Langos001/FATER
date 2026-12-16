# SPDX-License-Identifier: GPL-3.0-or-later
import bpy
from mathutils import Vector

def build_viewport(collection, objects, camera, bones, center, span, width, height, grid=True):
    def mat(color):
        m=bpy.data.materials.new('Solid')
        m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value=(*color,1)
        p.inputs['Emission Color'].default_value=(*color,1)
        p.inputs['Emission Strength'].default_value=.22
        return m
    def add(data):
        o=bpy.data.objects.new('Display',data)
        collection.objects.link(o)
        o.visible_shadow=False
        o.visible_diffuse=False
        o.visible_glossy=False
        return o
    palette=[mat(c) for c in [(.36,.14,.23),(.16,.36,.21),(.15,.26,.45),(.55,.28,.1)]]
    colors={}
    for o in objects:
        mesh=o.data.copy()
        if not mesh.materials:
            mesh.materials.append(palette[1])
        else:
            for i,m in enumerate(list(mesh.materials)):
                mesh.materials[i]=palette[colors.setdefault(m,len(colors)%len(palette))]
        add(mesh).matrix_world=o.matrix_world
    if not grid:
        return
    floor=min((o.matrix_world@Vector(v)).z for o in objects for v in o.bound_box)
    origin=Vector((center.x,center.y,floor))
    for j,c in enumerate([(.095,.12,.15),(.55,.035,.025),(.045,.35,.08)]):
        curve=bpy.data.curves.new('Grid','CURVE')
        curve.dimensions='3D'
        curve.bevel_depth=span*(.00065 if not j else .001)
        curve.bevel_resolution=0
        curve.materials.append(mat(c))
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
        mesh.materials.append(mat((.24,.26,.3)))
        add(mesh)

