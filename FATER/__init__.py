# SPDX-License-Identifier: GPL-3.0-or-later
"""Make a technical render fast, setup your own studio environment or pick one from the pre-made ones without changing the original scene. Avoid the tedious setup of a separate technical render environment, you can use the remaining time to be productive and focus on creating something amazing."""
import bpy, json, os, subprocess, tempfile, re, sys, tomllib
from pathlib import Path
from bpy.props import BoolProperty, StringProperty, IntProperty, FloatProperty, PointerProperty, EnumProperty
from time import monotonic
from . import flame, backgrounds, render_session

passes = ['Combined','Clay','Wireframe','Viewport','Color','Metallic','Roughness','Normal','UV']
job = None
status = ''
folder = None
progress = None
tile_tests = {}

def remember_resolution(data,result):
    if result and result.get('resolution'):
        width,height=result['resolution']
        data.setdefault('resolutions',{})[f'{width}x{height}']=result['size']

def test_path():
    if __package__.startswith('bl_ext.'):
        return Path(bpy.utils.extension_path_user(__package__))/'tile_tests.json'
    return Path(bpy.utils.user_resource('CONFIG'))/'FATER'/'tile_tests.json'

def load_tests():
    try:
        data=json.loads(test_path().read_text(encoding='utf8'))
        if not isinstance(data,dict):
            return {}
        remember_resolution(data,data.get('last'))
        return data
    except (OSError,ValueError):
        return {}

def resolution_key(scene):
    r=scene.render
    return 'x'.join(str(max(1,n*r.resolution_percentage//100)) for n in (r.resolution_x,r.resolution_y))

def test_label(scene):
    if resolution_key(scene) in tile_tests.get('resolutions',{}):
        return 'Retest PC for best tile size'
    return 'Test PC for best tile size'

def resolution_warning(layout,scene,last):
    tested=last.get('resolution') if last else None
    key=resolution_key(scene)
    if key in tile_tests.get('resolutions',{}):
        flame.tile_notice(layout)
    elif tested and key!='x'.join(map(str,tested)):
        layout.label_multiline(text="Resolution changed, test tile size for new resolution!",
                               translate=False,icon_value=flame.frames['resolution_warning'].icon_id)

def save_test(base):
    global tile_tests
    result=json.loads((base/'result.json').read_text())
    path=test_path()
    path.parent.mkdir(parents=True,exist_ok=True)
    data=load_tests()
    data[result['profile']]=result['size']
    remember_resolution(data,result)
    data['last']=result
    with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,delete=False) as stream:
        json.dump(data,stream)
    os.replace(stream.name,path)
    tile_tests=data

class RenderProgress:
    """Track actual Cycles samples, reserving time for setup and file output."""
    def __init__(self,keys=passes,started=None):
        self.started=monotonic() if started is None else started
        self.elapsed=None
        self.surface=next((k for k in keys if k in ('Combined','Color','Metallic','Roughness','Normal')),'Combined')
        self.active_pass='UV' if 'UV' in keys else keys[0]
        self.cycle_started=monotonic()
        self._percent=0
        self.movies=[]
        self.ordinal=self.total=1
        self.prefix=''
        self.offset=0
        self.layers=[]
        self.index=-1
        self.cancelled=False
        self.last_update=monotonic()
        self.quiet=False
        self.label='Preparing studio…'

    @property
    def percent(self):
        return self._percent

    @percent.setter
    def percent(self,value):
        if flame.cycle_at(value)!=flame.cycle_at(self._percent):
            self.cycle_started=monotonic()
        self._percent=value

    def read(self,path):
        try:
            with path.open('rb') as log:
                log.seek(self.offset)
                for raw in log:
                    if not raw.endswith(b'\n'):
                        break
                    self.offset+=len(raw)
                    self.last_update=monotonic()
                    self.update(raw.decode('utf8','replace').strip())
        except OSError:
            pass

    def update(self,line):
        if line.startswith('FATER_VIDEO '):
            _,key,index,total=line.split()
            self.percent=min(99.99,100*int(index)/int(total))
            self.label='Encoding '+key
            if self.active_pass!=key:
                self.active_pass=key
        elif line.startswith('MPS warmup'):
            self.label='Warming up tile test…'
        elif line.startswith('MPS tile '):
            self.ordinal,self.total,size=map(int,line.split()[2:])
            self.prefix=f'Test {self.ordinal}/{self.total} • {size} px • '
            self.label='Testing tiles'
            self.index=-1
            self.step(0)
        elif line.startswith('MPS frame '):
            self.ordinal,self.total,frame=map(int,line.split()[2:])
            self.prefix=f'{self.ordinal}/{self.total} • '
            self.label=f'Frame {frame}'
            self.layers=[]
            self.index=-1
            self.step(0)
        elif line.startswith('MPS scan '):
            self.label='Framing animation…'
        elif line.startswith('MPS layers: '):
            self.layers=line.split(': ',1)[1].split(',')
            self.step(5)
        elif line.startswith('MPS viewport'):
            self.active_pass='Viewport'
            self.label='Rendering Viewport'
            self.step(4)
        elif line.startswith('MPS UV'):
            self.active_pass='UV'
            self.label='Drawing UV layout'
            self.step(3)
        elif 'Start rendering: ' in line:
            name=line.rsplit(', ',1)[-1]
            if name in self.layers:
                self.index=self.layers.index(name)
                self.active_pass=self.surface if name=='Surface' else name
                self.label='Rendering '+self.active_pass
                self.advance(0)
        elif 'Saved:' in line and 'result_' in line and self.layers:
            self.step(97)
            self.label='Saving images'
        elif self.index>=0:
            match=re.search(r'\bSample (\d+)/(\d+)',line)
            if match:
                self.advance(.96*int(match[1])/max(1,int(match[2])))
            elif line.endswith('| Finished'):
                self.advance(1)
                if self.index+1==len(self.layers):
                    self.label='Compositing'

    def advance(self,fraction):
        self.step(min(94,5+89*(self.index+fraction)/len(self.layers)))

    def step(self,value):
        self.percent=max(self.percent,min(99.99,((self.ordinal-1)*100+value)/self.total))

DEVICE_MODES=[
    ('AUTO','Auto','Prefer compatible GPU acceleration with CPU fallback'),
    ('GPU','GPU','Prefer GPU rendering or hardware video encoding, with CPU fallback'),
    ('CPU','CPU','Use software rendering and encoding'),
    ('HYBRID','GPU + CPU','Combine Cycles devices. Video uses CPU frame processing and hardware encoding'),
    ('CURRENT','Use current','Follow scene device settings. Video and UV follow the Cycles device'),
]

def device_settings(scene,mode):
    prefs=bpy.context.preferences.addons['cycles'].preferences
    return dict(mode=mode,backend=prefs.compute_device_type,devices={d.id:d.use for d in prefs.devices},
                graphics=bpy.context.preferences.system.gpu_backend.lower(),
                use_gpu=mode!='CPU' and (mode!='CURRENT' or scene.cycles.device=='GPU'))

# Version 1.15.0 stored fixed sizes as enum indices 2 through 8.
TILE_PIXELS=(128,256,512,1024,1536,2048,4096)

def tile_mode_get(self):
    return self.get('tile_mode',min(2,self.get('tile_size',0)))

def tile_mode_set(self,value):
    self['tile_mode']=value

def tile_pixels_get(self):
    legacy=self.get('tile_size',0)-2
    return self.get('tile_pixels',legacy if 0<=legacy<len(TILE_PIXELS) else 2)

def tile_pixels_set(self,value):
    self['tile_pixels']=value

class StudioSettings(bpy.types.PropertyGroup):
    still_device: EnumProperty(name="Current Frame Render Device",items=DEVICE_MODES,default='AUTO')
    animation_device: EnumProperty(name="Animation Render Device",items=DEVICE_MODES,default='AUTO')
    video_device: EnumProperty(name="Video Encoding Render Device",items=DEVICE_MODES,default='AUTO')
    active_studio: StringProperty(default="Studio")
    use_current_studio: BoolProperty(name="Use current scene as Studio",default=False,
        description="Render with this scene's camera, lights and world instead of the selected studio")
    path: StringProperty(name="Folder", subtype='DIR_PATH', description="Defaults to Presentation beside the project, or in your home folder")
    camera: BoolProperty(name="Use scene camera",default=True,description="Otherwise fit a three-quarter view automatically")
    visible: BoolProperty(name="All visible models",default=True,description="Ignore selection and include all visible meshes, curves and text")
    quality: EnumProperty(name="Render Quality",default='FAST',items=[
        ('PERFECT','Pixel Perfect','Full samples and separate material layers when denoising is enabled. Slower'),
        ('FAST','Fast','Use separate layers and fewer technical samples. Fine details may change'),
    ])
    tile_mode: EnumProperty(name="Tile Size",default='AUTO',get=tile_mode_get,set=tile_mode_set,items=[
        ('AUTO','Auto','Learn from completed stills and use the best measured size for animations'),
        ('SCENE','Current scene','Use the scene Cycles tile size'),
        ('MANUAL','Manual','Choose a fixed Cycles tile size'),
    ])
    tile_pixels: EnumProperty(name="Size",default='512',get=tile_pixels_get,set=tile_pixels_set,
        items=[(str(n),f'{n} px','Fixed Cycles tile size') for n in TILE_PIXELS])
    samples: IntProperty(name="Samples",default=64,min=1,max=1024)
    wireframe_thickness: FloatProperty(name="Wireframe thickness",default=0.65,min=0.01,soft_max=2.0,
        precision=2,step=5,description="Preferred line weight. Screen-space limits keep distant lines visible and close lines thin")
    alpha: BoolProperty(name="Transparent background",default=True)
    backgrounds.properties(__annotations__,passes)
    grid: BoolProperty(name="Viewport grid and rig",default=True)
    for key in passes:
        __annotations__[key.lower()] = BoolProperty(name=key,default=True)

def refresh():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type=='VIEW_3D':
                for region in a.regions:
                    if region.type=='UI':
                        region.tag_redraw()

def rock_chair():
    if job or not progress or progress.percent!=100:
        return None
    active=False
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type=='VIEW_3D' and area.spaces.active.show_region_ui:
                for region in area.regions:
                    if region.type=='UI' and region.active_panel_category=='FATER':
                        region.tag_redraw()
                        active=True
    return 1/flame.FPS if active else .5

def launch_render(base, cpu=False):
    cmd=[bpy.app.binary_path,'-b','--factory-startup','--disable-autoexec','--python-exit-code','1']
    settings=json.loads((base/'job.json').read_text(encoding='utf8'))
    if sys.platform!='darwin':
        api=settings['graphics'] if settings['mode']=='CURRENT' else 'vulkan'
        cmd.extend(['--gpu-backend','opengl' if cpu or settings['mode']=='CPU' else api])
    cmd.extend(['--log','render','--log-level','info','-P'])
    if not (cpu or settings['animation'] or settings['calibrate']):
        try:
            return render_session.launch(cmd+[str(Path(__file__).with_name('render_session.py'))],base,folder/'render.log')
        except OSError:
            render_session.shutdown()
    else:
        render_session.shutdown()
    cmd.extend([str(Path(__file__).with_name('worker.py')),'--'])
    if cpu:
        cmd.append('--fater-cpu')
    cmd.append(str(base))
    log_dir=base if (base/'testing').exists() else folder
    with (log_dir/'render.log').open('ab') as log:
        if cpu:
            log.write(b'\nFATER retry on CPU after worker failure\n')
            log.flush()
        return subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))

def poll_job():
    global job,status
    if not job:
        return
    proc,tmp,n=job
    if proc.poll() is None:
        progress.read((Path(tmp.name) if n==-1 else folder)/('video.log' if progress.movies else 'render.log'))
        progress.quiet=monotonic()-progress.last_update>60
        status='Waiting for render update…' if progress.quiet else progress.prefix+progress.label
        refresh()
        return .5 if progress.quiet else 1/flame.FPS
    if progress.cancelled:
        status="Render cancelled"
    elif n==-1:
        if proc.returncode:
            status='Tile test failed. Previous result retained.'
        else:
            try:
                save_test(Path(tmp.name))
                status=''
                progress.elapsed=monotonic()-progress.started
                progress.percent=100
            except (OSError,ValueError,KeyError):
                status='Could not save tile test. Previous result retained.'
    elif proc.returncode and not progress.movies and '--fater-cpu' not in proc.args and not (Path(tmp.name)/'cpu').exists():
        # A driver crash can terminate Blender before Python can catch it.
        try:
            progress.offset=(folder/'render.log').stat().st_size
            job=(launch_render(Path(tmp.name),cpu=True),tmp,n)
            progress.percent=0
            progress.layers=[]
            progress.index=-1
            progress.prefix=''
            progress.label=status='Retrying on CPU…'
            progress.last_update=monotonic()
            return .2
        except OSError as exc:
            status=f"CPU retry failed: {exc}"
    elif progress.movies and (proc.returncode or not all(p.is_file() and p.stat().st_size for p in progress.movies)):
        status="Incomplete • see video.log"
    elif not progress.movies and (proc.returncode or sum(1 for _ in folder.rglob('*.png'))!=n):
        status="Incomplete • see render.log"
    else:
        # Workers timestamp the last output so UI polling delay is excluded.
        try:
            finished=float((Path(tmp.name)/'finished.time').read_text())
        except (OSError,ValueError):
            finished=monotonic()
        progress.elapsed=finished-progress.started
        progress.percent=100
        status=''
        if not bpy.app.background and not bpy.app.timers.is_registered(rock_chair):
            bpy.app.timers.register(rock_chair)
    job=None
    refresh()
    tmp.cleanup()

def subjects(context,p):
    selected=set(context.selected_objects)
    for obj in tuple(selected):
        if obj.type in {'ARMATURE','EMPTY'}:
            selected.update(obj.children_recursive)
            if obj.type=='ARMATURE':
                selected.update(o for o in context.visible_objects if o.find_armature()==obj)
    models=[o for o in context.visible_objects if o.type in {'MESH','CURVES','CURVE','SURFACE','FONT'} and not o.hide_render and not o.is_shadow_catcher]
    if not p.visible and any(o.type in {'MESH','CURVES','CURVE','SURFACE','FONT','ARMATURE','EMPTY'} for o in selected):
        models=[o for o in models if o in selected or (o.type=='CURVES' and (o.data.surface in selected or o.parent in selected))]
    return models

from .library import (STUDIO_OT_preview, STUDIO_OT_new, STUDIO_OT_capture, STUDIO_MT_list,
                      draw_library, owner, current, names)

class STUDIO_OT_render(bpy.types.Operator):
    bl_idname="modelstudio.render"
    bl_label="Render Current Frame"
    calibrate: BoolProperty(default=False,options={'SKIP_SAVE','HIDDEN'})
    animation: BoolProperty(default=False,options={'SKIP_SAVE','HIDDEN'})

    @classmethod
    def description(cls,context,properties):
        if properties.calibrate:
            return "Time up to three tile sizes using the current frame device, quality and Cycles passes. Save the fastest size for matching jobs"
        if properties.animation:
            s=owner(context.scene)
            return f"Render frames {s.frame_start}–{s.frame_end}, step {s.frame_step}, as a PNG sequence for each selected pass"
        return "Render the current frame for each selected pass"

    def execute(self,context):
        global job,status,folder,progress
        if job or context.mode not in {'OBJECT','POSE'}:
            self.report({'ERROR'},"Finish the current job and switch to Object or Pose mode")
            return {'CANCELLED'}
        started=monotonic()
        s=owner(context.scene)
        stage=current(context.scene)
        p=s.model_studio
        if context.scene==s and p.use_current_studio:
            stage=s
        keys=[k for k in passes if getattr(p,k.lower())]
        if self.calibrate:
            keys=[key for key in keys if key not in ('UV','Viewport','Wireframe')]
            if not keys:
                self.report({'ERROR'},'Enable at least one Cycles pass')
                return {'CANCELLED'}
        layer=context.view_layer.name
        if context.scene!=s:
            models=[s.objects[n] for n in names(stage) if n in s.objects]
            layer=stage.get('mp_layer','')
            if layer not in s.view_layers:
                layer=s.view_layers[0].name
        else:
            models=subjects(context,p)
        if models and all(o.type=='CURVES' for o in models) and 'UV' in keys:
            keys.remove('UV')
            self.report({'WARNING'},'UV layout requires mesh faces. Skipping UV for hair-only selection')
        if not models or not keys or (stage and not stage.camera) or (not stage and p.camera and not s.camera):
            self.report({'ERROR'},"Check model selection, enabled passes and camera")
            return {'CANCELLED'}
        tmp=tempfile.TemporaryDirectory(prefix='modelstudio_')
        try:
            modes=backgrounds.settings(p,keys)
            images={} if self.calibrate else backgrounds.images(p,modes)
            root=Path(bpy.data.filepath).parent if bpy.data.filepath else Path.home()
            dest=Path(bpy.path.abspath(p.path)) if p.path else root/'Presentation'
            name=bpy.path.clean_name(Path(bpy.data.filepath).stem or models[0].name)[:64] or 'Model'
            base=Path(tmp.name)
            if self.calibrate:
                out=base
                (base/'testing').touch()
            else:
                dest.mkdir(parents=True,exist_ok=True)
                for i in range(1,10000):
                    out=dest/f"{name}_{i:03}"
                    try:
                        out.mkdir()
                        break
                    except FileExistsError:
                        continue
                else:
                    raise RuntimeError("Choose another output folder")
            if self.animation:
                (out/'.fater.json').write_text(json.dumps(video_settings(s)),encoding='utf8')
            cfg=dict(animation=self.animation,scene=s.name,layer=layer,studio=stage.name if stage else '',models=[o.name for o in models],keys=keys,
                     camera=p.camera,grid=p.grid,samples=p.samples,quality=p.quality,alpha=p.alpha,name=name,out=str(out.resolve()))
            cfg['wireframe_thickness']=p.wireframe_thickness
            cfg['backgrounds']=modes
            cfg['legacy_solid']=p.legacy_solid
            cfg['background_images']=images
            if 'Viewport' in keys:
                cfg['theme_background']=list(context.preferences.themes[0].view_3d.space.gradients.high_gradient)
            cfg.update(device_settings(s,p.animation_device if self.animation else p.still_device))
            cfg['calibrate']=self.calibrate
            cfg['tested_tiles']=tile_tests
            cfg['tile_size']='AUTO' if self.calibrate else (p.tile_pixels if p.tile_mode=='MANUAL' else p.tile_mode)
            if p.tile_mode=='AUTO' and __package__.startswith('bl_ext.'):
                directory=bpy.utils.extension_path_user(__package__)
                if directory:
                    cfg['tile_history']=str(Path(directory)/'tile_times.json')
            (base/'job.json').write_text(json.dumps(cfg),encoding='utf8')
            bpy.data.libraries.write(str(base/'source.blend'),{s,stage} if stage else {s},path_remap='ABSOLUTE')
            if not self.calibrate:
                folder=out
            proc=launch_render(base)
            count=len(range(s.frame_start,s.frame_end+1,s.frame_step)) if self.animation else 1
            job=(proc,tmp,-1 if self.calibrate else len(keys)*count)
            progress=RenderProgress(keys,started)
            status="Preparing studio…"
            bpy.app.timers.register(poll_job,persistent=True)
            refresh()
            return {'FINISHED'}
        except Exception as e:
            tmp.cleanup()
            self.report({'ERROR'},str(e))
            return {'CANCELLED'}

def video_settings(scene):
    r=scene.render
    return dict(size=[x*r.resolution_percentage//100 for x in (r.resolution_x,r.resolution_y)],
                fps=r.fps,fps_base=r.fps_base,aspect=[r.pixel_aspect_x,r.pixel_aspect_y])

class STUDIO_OT_video(bpy.types.Operator):
    bl_idname="modelstudio.video"
    bl_label="Video from sequence"
    bl_description="Create silent H.264 MP4s for all pass folders. Shift-click to choose another sequence folder"
    directory: StringProperty(subtype='DIR_PATH',options={'SKIP_SAVE'})
    filter_folder: BoolProperty(default=True,options={'HIDDEN'})

    def invoke(self,context,event):
        if not event.shift and folder and any((folder/k).is_dir() for k in passes):
            self.directory=str(folder)
            return self.execute(context)
        if folder:
            self.directory=str(folder.parent)+os.sep
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self,context):
        global folder,progress,job,status
        if job:
            return {'CANCELLED'}
        started=monotonic()
        tmp=tempfile.TemporaryDirectory(prefix='fater_video_')
        try:
            root=Path(bpy.path.abspath(self.directory)).resolve() if self.directory else folder
            if not root or not root.is_dir():
                raise ValueError('Choose a FATER sequence folder')
            one=root.name if root.name in passes and any(root.glob('*.png')) else None
            if one:
                root=root.parent
            info=root/'.fater.json'
            cfg=json.loads(info.read_text(encoding='utf8')) if info.exists() else video_settings(owner(context.scene))
            if any(x%2 for x in cfg['size']):
                raise ValueError('H.264 requires an even output width and height')
            items=[]
            for key in ([one] if one else passes):
                sub=root/key
                if not sub.is_dir():
                    continue
                sequences={}
                for path in sub.glob('*.png'):
                    match=re.fullmatch(r'(.+?)_(-?\d+)',path.stem)
                    if match:
                        sequences.setdefault(match[1],[]).append((int(match[2]),str(path)))
                for name,sequence in sequences.items():
                    dest=sub/'_video'/(name+'.mp4')
                    suffix=1
                    while dest.exists():
                        dest=sub/'_video'/f'{name}_{suffix:03}.mp4'
                        suffix+=1
                    items.append(dict(key=key,dest=str(dest),files=[p for _,p in sorted(sequence)]))
            if not items:
                raise ValueError('No numbered PNGs found in the pass folders')
            scene=owner(context.scene)
            cfg.update(device_settings(scene,scene.model_studio.video_device))
            cfg['items']=items
            file=Path(tmp.name)/'video.json'
            file.write_text(json.dumps(cfg),encoding='utf8')
            cmd=[bpy.app.binary_path,'-b','--factory-startup','--disable-autoexec','--python-exit-code','1',
                 '-P',str(Path(__file__).with_name('video.py')),'--',str(file)]
            with (root/'video.log').open('wb') as log:
                proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            folder=root
            job=(proc,tmp,len(items))
            progress=RenderProgress([items[0]['key']],started)
            progress.movies=[Path(item['dest']) for item in items]
            progress.label=status='Preparing video…'
            bpy.app.timers.register(poll_job,persistent=True)
            refresh()
            return {'FINISHED'}
        except Exception as exc:
            tmp.cleanup()
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}

class STUDIO_OT_stop(bpy.types.Operator):
    bl_idname="modelstudio.stop"
    bl_label="Cancel render"
    def execute(self,context):
        if job:
            progress.cancelled=True
            job[0].terminate()
        return {'FINISHED'}

with Path(__file__).with_name('blender_manifest.toml').open('rb') as manifest:
    VERSION=tomllib.load(manifest)['version']

class STUDIO_PT_panel(bpy.types.Panel):
    bl_label=f"FATER (Fast Technical Render) {VERSION}"
    bl_idname="STUDIO_PT_presentation"
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category="FATER"
    def draw(self,context):
        l=self.layout
        src=owner(context.scene)
        p=src.model_studio
        settings=l.column()
        settings.enabled=not job
        def section(title,icon):
            box=settings.box()
            box.label(text=title,icon=icon)
            return box
        if src==context.scene:
            subject=section("Subject",'OBJECT_DATA')
            subject.prop(p,'visible')
        studio=section("Studio",'LIGHT')
        draw_library(studio,context.scene)
        b=section("Passes",'RENDERLAYERS')
        g=b.grid_flow(columns=2,even_columns=True,row_major=False)
        for key in passes:
            g.prop(p,key.lower())
        if p.viewport:
            b.prop(p,'grid')
        backgrounds.draw(section("Background",'WORLD'),p,passes)
        override=section("Render Override",'OPTIONS')
        override.prop(p,'quality',text='Quality')
        override.prop(p,'samples')
        override.prop(p,'wireframe_thickness')
        tiles=override.column(align=True)
        tiles.label(text='Tile Size')
        tiles.prop(p,'tile_mode',text='')
        if p.tile_mode=='AUTO':
            test=tiles.row(align=True)
            test.enabled=any(getattr(p,k.lower()) for k in passes if k not in ('UV','Viewport','Wireframe'))
            test.operator('modelstudio.render',text=test_label(src)).calibrate=True
            last=tile_tests.get('last')
            resolution_warning(tiles,src,last)
            if last:
                tiles.label(text=f"Last test: {last['size']} px ({last['quality']})")
        elif p.tile_mode=='MANUAL':
            tiles.prop(p,'tile_pixels',text='')
            resolution_warning(tiles,src,tile_tests.get('last'))
        output=section("Output",'FILE_FOLDER')
        output.prop(p,'path',text="")
        if not p.path:
            output.label(text="Presentation • "+("Project folder" if bpy.data.filepath else "Home folder"))
        def device_action(operator,label,icon,prop,title,enabled=True):
            group=l.column(align=True)
            group.label(text=title)
            group.prop(p,prop,text='')
            button=group.row()
            button.enabled=enabled
            button.scale_y=1.4
            op=button.operator(operator,text=label,icon_value=flame.frames[icon].icon_id)
            return op

        if job:
            row=l.row()
            row.scale_y=1.4
            row.operator("modelstudio.stop",text='Cancel encoding' if progress.movies else 'Cancel render',icon='CANCEL')
        else:
            enabled=any(getattr(p,k.lower()) for k in passes)
            device_action('modelstudio.render','Render Current Frame','photo',
                          'still_device','Current Frame Render Device',enabled).animation=False
            device_action('modelstudio.render','Render Animation','sequence',
                          'animation_device','Animation Render Device',enabled).animation=True
        if job and progress:
            if not progress.cancelled and not progress.quiet:
                flame.draw(l,progress)
            bar=l.row()
            bar.scale_y=1.2
            bar.progress(factor=progress.percent/100,type='BAR',text=f"{int(progress.percent)}%")
        elif progress and progress.percent==100:
            flame.finished(l,progress.elapsed)
        if status:
            l.label(text=status,icon='TIME' if job else 'INFO')
        if not job:
            device_action('modelstudio.video','Video from Sequence','filmstrip',
                          'video_device','Video Encoding Render Device')
        if folder and not job:
            l.operator("wm.path_open",text="Open Output",icon='FILE_FOLDER').filepath=str(folder)

classes=(StudioSettings,*backgrounds.classes,STUDIO_OT_preview,STUDIO_OT_new,STUDIO_OT_capture,STUDIO_MT_list,STUDIO_OT_render,STUDIO_OT_video,STUDIO_OT_stop,STUDIO_PT_panel)
def register():
    global tile_tests
    tile_tests=load_tests()
    flame.register()
    for c in classes:
        bpy.utils.register_class(c)
    bpy.types.Scene.studio_source=PointerProperty(type=bpy.types.Scene)
    bpy.types.Scene.model_studio=PointerProperty(type=StudioSettings)

def unregister():
    flame.unregister()
    if job:
        progress.cancelled=True
        job[0].terminate()
        job[0].wait()
        poll_job()
    render_session.shutdown()
    if bpy.app.timers.is_registered(render_session.expire):
        bpy.app.timers.unregister(render_session.expire)
    if bpy.app.timers.is_registered(poll_job):
        bpy.app.timers.unregister(poll_job)
    if bpy.app.timers.is_registered(rock_chair):
        bpy.app.timers.unregister(rock_chair)
    del bpy.types.Scene.studio_source
    del bpy.types.Scene.model_studio
    for c in reversed(classes):
        bpy.utils.unregister_class(c)

