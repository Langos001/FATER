# SPDX-License-Identifier: GPL-3.0-or-later
"""Background controls and user presets shared between projects."""
import json
from pathlib import Path
import bpy
from bpy.props import StringProperty, EnumProperty, FloatVectorProperty, BoolProperty

MODES=[('WORLD','World','Studio world through the render camera'),
       ('TRANSPARENT','Transparent','Keep the alpha channel'),
       ('SOLID','Solid Color','Use a flat background color'),
       ('AUTO','Auto','Use each pass’s original opaque background'),
       ('IMAGE','Custom Image','Fill the frame with a centered image, cropping to fit')]
LABELS={k:name for k,name,_ in MODES}
COLOR=(.18,.18,.18)

def color():
    return FloatVectorProperty(name='Background color',subtype='COLOR',size=3,min=0,max=1,default=COLOR)

def image_path():
    return StringProperty(name='Background image',subtype='FILE_PATH',description='Choose an image to fill the frame')

def absolute(value):
    return str(Path(bpy.path.abspath(value)).resolve()) if value else ''

def properties(fields,passes):
    fields['legacy_solid']=BoolProperty(name='Legacy solid blending',default=False,
        description='Use the slower FATER 1.21.3 PNG blending method to match previous solid background exports')
    fields['background_image']=image_path()
    fields['background_color']=color()
    fields['background_mode']=EnumProperty(name='All passes',items=MODES,default='TRANSPARENT')
    fields['show_backgrounds']=BoolProperty(name='Per pass')
    for key in passes:
        fields['bg_'+key]=EnumProperty(name=key,items=[('DEFAULT','All passes','Follow the common setting')]+MODES)
        fields['color_'+key]=color()
        fields['image_'+key]=image_path()

def common(p):
    if not p.is_property_set('background_mode') and not p.alpha:
        return 'AUTO'
    return p.background_mode

def settings(p,keys):
    result={}
    for key in keys:
        override=getattr(p,'bg_'+key)
        mode=common(p) if override=='DEFAULT' else override
        rgb=p.background_color if override=='DEFAULT' else getattr(p,'color_'+key)
        result[key]=[mode,list(rgb)]
    return result

def images(p,settings):
    result={}
    for key,(mode,_) in settings.items():
        if mode!='IMAGE':
            continue
        value=p.background_image if getattr(p,'bg_'+key)=='DEFAULT' else getattr(p,'image_'+key)
        name=absolute(value)
        if not name or not Path(name).is_file():
            raise ValueError(f'{key}: choose an existing background image')
        result[key]=name
    return result

def path():
    return Path(bpy.utils.user_resource('CONFIG'))/'fater_backgrounds.json'

def presets():
    try:
        data=json.loads(path().read_text(encoding='utf8'))
        return data if isinstance(data,dict) else {}
    except (OSError,ValueError):
        return {}

def snapshot(p):
    from . import passes
    return dict(mode=common(p),color=list(p.background_color),image=absolute(p.background_image),
        images={k:absolute(getattr(p,'image_'+k)) for k in passes},passes={
        k:[getattr(p,k.lower()),getattr(p,'bg_'+k),list(getattr(p,'color_'+k))] for k in passes})

class FATER_OT_background(bpy.types.Operator):
    bl_idname='modelstudio.background'
    bl_label='Apply background preset'
    bl_options={'UNDO'}
    mode: StringProperty()
    preset: StringProperty()

    def execute(self,context):
        from . import passes,owner
        p=owner(context.scene).model_studio
        if self.mode in LABELS:
            p.background_mode=self.mode
            for key in passes:
                setattr(p,'bg_'+key,'DEFAULT')
            return {'FINISHED'}
        data=presets().get(self.preset)
        if not data:
            return {'CANCELLED'}
        p.background_mode=data['mode']
        p.background_color=data['color']
        p.background_image=data.get('image','')
        for k in passes:
            setattr(p,'image_'+k,data.get('images',{}).get(k,''))
            enabled,mode,rgb=data['passes'][k]
            setattr(p,k.lower(),enabled)
            setattr(p,'bg_'+k,mode)
            setattr(p,'color_'+k,rgb)
        return {'FINISHED'}

class FATER_OT_save_background(bpy.types.Operator):
    bl_idname='modelstudio.save_background'
    bl_label='Save pass preset'
    bl_description='Save enabled passes, background modes and colors for use in other projects'
    label: StringProperty(name='Name',maxlen=64,options={'SKIP_SAVE'})
    delete: BoolProperty(options={'HIDDEN','SKIP_SAVE'})

    def invoke(self,context,event):
        if self.delete:
            return context.window_manager.invoke_confirm(self,event,title='Delete '+self.label+'?',confirm_text='Delete')
        return context.window_manager.invoke_props_dialog(self)

    def execute(self,context):
        from . import owner
        data=presets()
        name=self.label.strip()
        if self.delete:
            data.pop(name,None)
        else:
            if not name or name.casefold() in {x.casefold() for x in (*LABELS.values(),*data)}:
                self.report({'ERROR'},'Choose a unique preset name')
                return {'CANCELLED'}
            data[name]=snapshot(owner(context.scene).model_studio)
        try:
            file=path()
            file.parent.mkdir(parents=True,exist_ok=True)
            tmp=file.with_suffix('.tmp')
            tmp.write_text(json.dumps(data),encoding='utf8')
            tmp.replace(file)
        except OSError as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}

class FATER_MT_background(bpy.types.Menu):
    bl_label='Apply to all passes'
    def draw(self,context):
        for mode,label in LABELS.items():
            self.layout.operator('modelstudio.background',text=label).mode=mode
        data=presets()
        if data:
            self.layout.separator()
            self.layout.label(text='Saved pass presets')
        for label in data:
            row=self.layout.row(align=True)
            row.operator('modelstudio.background',text=label).preset=label
            op=row.operator('modelstudio.save_background',text='',icon='TRASH')
            op.delete=True
            op.label=label

classes=(FATER_OT_background,FATER_OT_save_background,FATER_MT_background)

def draw(box,p,passes):
    row=box.row(align=True)
    row.label(text='All passes')
    row.menu('FATER_MT_background',text=LABELS[common(p)])
    row.operator('modelstudio.save_background',text='',icon='ADD')
    if common(p)=='SOLID':
        box.prop(p,'background_color',text='')
    elif common(p)=='IMAGE':
        box.prop(p,'background_image',text='')
    if common(p)=='SOLID' or any(getattr(p,'bg_'+k)=='SOLID' for k in passes):
        box.prop(p,'legacy_solid')
    custom=any(getattr(p,'bg_'+k)!='DEFAULT' for k in passes)
    box.prop(p,'show_backgrounds',text='Per pass'+(' (custom)' if custom else ''),
             icon='TRIA_DOWN' if p.show_backgrounds else 'TRIA_RIGHT',emboss=False)
    if p.show_backgrounds:
        for k in passes:
            row=box.row(align=True)
            row.label(text=k)
            row.prop(p,'bg_'+k,text='')
            if getattr(p,'bg_'+k)=='SOLID':
                row.prop(p,'color_'+k,text='')
            elif getattr(p,'bg_'+k)=='IMAGE':
                box.prop(p,'image_'+k,text='')
