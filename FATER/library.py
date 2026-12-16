# SPDX-License-Identifier: GPL-3.0-or-later
"""Project-local studio scenes. Only preview proxies are temporary."""
import bpy
import json
from uuid import uuid4
from bpy.props import StringProperty, EnumProperty
from .studio import setup, inherit

DEFAULTS=('Studio','Outdoor','Indoor')
ITEMS=[(k,k,desc) for k,desc in zip(DEFAULTS,(
    'Three neutral softboxes','Warm sunlight and a sky gradient','Cool window with warm ceiling and bounce lights'))]

def owner(scene):
    return scene.studio_source or scene

def stages(src):
    return [s for s in bpy.data.scenes if s.studio_source==src and s.get('mp_id') and not s.library]

def lookup(src,key):
    return next((s for s in stages(src) if s['mp_id']==key),None)

def current(scene):
    if scene.studio_source:
        return scene
    return lookup(scene,scene.model_studio.active_studio)

def title(stage):
    return stage['mp_label'] if stage else 'Studio'

def names(stage):
    return json.loads(stage.get('mp_subjects','[]'))

def free_proxies(stage):
    for o in list(stage.collection.objects):
        if not o.get('mp_proxy'):
            continue
        stage.collection.objects.unlink(o)
        if o.users==0:
            mesh=o.data
            bpy.data.objects.remove(o)
            if mesh and not mesh.users:
                bpy.data.meshes.remove(mesh)

def discard(stage):
    free_proxies(stage)
    owned=[o for o in stage.collection.objects if o.get('mp_generated')]
    world=stage.world
    bpy.data.scenes.remove(stage)
    for o in owned:
        if not o.users:
            data=o.data
            bpy.data.objects.remove(o)
            if data and not data.users:
                bpy.data.batch_remove(ids=[data])
    if world and not world.users and world.get('mp_generated'):
        bpy.data.worlds.remove(world)

def leave(context):
    stage=context.scene
    src=stage.studio_source
    space=context.space_data
    context.window.scene=src
    layer=src.view_layers.get(stage.get('mp_layer',''))
    if layer:
        context.window.view_layer=layer
    if space and space.type=='VIEW_3D' and 'studio_shading' in stage:
        space.shading.type=stage['studio_shading']
        space.region_3d.view_perspective=stage['studio_perspective']
    free_proxies(stage)
    return src

def enter(context,src,key,label,template,models,replace=None):
    stage=None if replace else lookup(src,key)
    new=stage is None
    if new:
        stage=bpy.data.scenes.new('FATER | '+label)
        stage.studio_source=src
        stage['mp_id']=key
        stage['mp_label']=label
        stage['mp_template']=template
    p=src.model_studio
    space=context.space_data
    view=space if space and space.type=='VIEW_3D' else None
    try:
        free_proxies(stage)
        dg=context.evaluated_depsgraph_get()
        stage['mp_layer']=context.window.view_layer.name
        stage['mp_subjects']=json.dumps([o.name for o in models])
        stage.render.engine='CYCLES'
        stage.cycles.samples=p.samples
        stage.frame_set(src.frame_current)
        for prop in ('resolution_x','resolution_y','resolution_percentage'):
            setattr(stage.render,prop,getattr(src.render,prop))
        copies=[]
        for obj in models:
            ev=obj.evaluated_get(dg)
            mesh=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg)
            if not mesh:
                continue
            for i,slot in enumerate(ev.material_slots):
                if i<len(mesh.materials):
                    mesh.materials[i]=slot.material.original if slot.material else None
            proxy=bpy.data.objects.new('Subject | '+obj.name,mesh)
            proxy.matrix_world=ev.matrix_world.copy()
            proxy['mp_proxy']=True
            proxy.hide_select=True
            stage.collection.objects.link(proxy)
            copies.append(proxy)
        if not copies:
            raise ValueError('Select a model with geometry')
        if new:
            setup(stage,src,copies,dg,p.camera,template)
            stage.world['mp_generated']=True
            for obj in stage.objects:
                if not obj.get('mp_proxy'):
                    obj['mp_generated']=True
        else:
            inherit(stage,src)
        stage.view_layers[0].cycles.use_denoising=context.window.view_layer.cycles.use_denoising
        if view:
            stage['studio_shading']=view.shading.type
            stage['studio_perspective']=view.region_3d.view_perspective
        context.window.scene=stage
        if view:
            view.region_3d.view_perspective='CAMERA' if stage.camera else 'PERSP'
            view.shading.type='RENDERED'
        p.active_studio=key
    except Exception:
        context.window.scene=src
        if new:
            discard(stage)
        else:
            free_proxies(stage)
        raise
    if replace:
        discard(replace)
        stage.name='FATER | '+label
    return stage

class STUDIO_OT_preview(bpy.types.Operator):
    bl_idname='modelstudio.preview'
    bl_label='Show Studio'
    bl_description='Edit camera, lights, world and set pieces in a separate studio scene'
    key: StringProperty(options={'SKIP_SAVE'})
    action: EnumProperty(items=[('OPEN','Open',''),('RESET','Reset',''),('DELETE','Delete','')],options={'SKIP_SAVE'})

    def invoke(self,context,event):
        if self.action!='OPEN':
            stage=current(context.scene)
            if not stage:
                return {'CANCELLED'}
            verb='Reset' if self.action=='RESET' else 'Delete'
            return context.window_manager.invoke_confirm(self,event,title=verb+' '+title(stage)+'?',
                message='This discards the studio edits and set pieces.',confirm_text=verb)
        return self.execute(context)

    def execute(self,context):
        return change(self,context,self.key,self.action)

class STUDIO_OT_new(bpy.types.Operator):
    bl_idname='modelstudio.new'
    bl_label='New Studio'
    bl_description='Create an independent studio from a built-in lighting setup'
    label: StringProperty(name='Name',default='My Studio',maxlen=40,options={'SKIP_SAVE'})
    template: EnumProperty(name='Start from',items=ITEMS,options={'SKIP_SAVE'})

    def invoke(self,context,event):
        stage=current(context.scene)
        if stage:
            self.template=stage['mp_template']
        return context.window_manager.invoke_props_dialog(self)

    def execute(self,context):
        src=owner(context.scene)
        label=self.label.strip()
        used=list(DEFAULTS)+[title(s) for s in stages(src)]
        if not label or label.casefold() in {x.casefold() for x in used}:
            self.report({'ERROR'},'Enter a unique studio name')
            return {'CANCELLED'}
        return change(self,context,uuid4().hex,'NEW',label,self.template)

def change(op,context,key,action,label=None,template=None):
    from . import subjects
    scene=context.scene
    src=owner(scene)
    p=src.model_studio
    previous=current(scene)
    inside=scene!=src
    if context.mode!='OBJECT':
        op.report({'ERROR'},'Switch to Object mode first')
        return {'CANCELLED'}
    if action=='OPEN' and inside and not key:
        leave(context)
        return {'FINISHED'}
    if action in ('DELETE','RESET'):
        if not previous or (action=='DELETE' and previous['mp_id'] in DEFAULTS):
            op.report({'WARNING'},'Built-in studios cannot be deleted')
            return {'CANCELLED'}
        if any(w.scene==previous and w!=context.window for w in context.window_manager.windows):
            op.report({'ERROR'},'Close the other view of this studio first')
            return {'CANCELLED'}
        key=previous['mp_id']
    if action=='DELETE':
        if inside:
            leave(context)
        p.active_studio='Studio'
        discard(previous)
        return {'FINISHED'}
    key=key or p.active_studio
    target=lookup(src,key)
    if action!='NEW':
        if not target and key not in DEFAULTS:
            key='Studio'
            target=lookup(src,key)
        label=title(target) if target else key
        template=target['mp_template'] if target else key
    if inside:
        models=[src.objects[n] for n in names(scene) if n in src.objects]
    else:
        models=subjects(context,p)
    if not models or (p.camera and not src.camera and (not target or action=='RESET')):
        op.report({'ERROR'},'Check selection and scene camera')
        return {'CANCELLED'}
    if inside:
        leave(context)
    try:
        enter(context,src,key,label,template,models,previous if action=='RESET' else None)
    except Exception as exc:
        op.report({'ERROR'},str(exc))
        return {'CANCELLED'}
    return {'FINISHED'}

class STUDIO_MT_list(bpy.types.Menu):
    bl_idname='STUDIO_MT_list'
    bl_label='Choose Studio'
    def draw(self,context):
        src=owner(context.scene)
        for key,icon in zip(DEFAULTS,('LIGHT_AREA','LIGHT_SUN','HOME')):
            self.layout.operator('modelstudio.preview',text=key,icon=icon).key=key
        custom=[s for s in stages(src) if s['mp_id'] not in DEFAULTS]
        if custom:
            self.layout.separator()
            for s in custom:
                self.layout.operator('modelstudio.preview',text=title(s),icon='SCENE_DATA').key=s['mp_id']

def draw_library(box,scene):
    stage=current(scene)
    if not scene.studio_source:
        box.prop(scene.model_studio,'camera',text='Scene camera on create / reset')
    row=box.row(align=True)
    row.menu('STUDIO_MT_list',text=title(stage),icon='LIGHT')
    row.operator('modelstudio.new',text='',icon='ADD')
    trash=row.row(align=True)
    trash.enabled=bool(stage and stage['mp_id'] not in DEFAULTS)
    trash.operator('modelstudio.preview',text='',icon='TRASH').action='DELETE'
    if scene.studio_source:
        box.label(text='Edit lights, camera and world')
        box.prop(stage,'camera')
        box.operator('modelstudio.preview',text='Reset to '+stage['mp_template'],icon='LOOP_BACK').action='RESET'
        box.operator('modelstudio.preview',text='Return to Model',icon='BACK')
    else:
        box.operator('modelstudio.preview',text='Edit Studio' if stage else 'Show Studio',icon='CAMERA_DATA')
        if stage:
            box.operator('modelstudio.preview',text='Reset to '+stage['mp_template'],icon='LOOP_BACK').action='RESET'

