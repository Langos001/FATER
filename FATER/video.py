# SPDX-License-Identifier: GPL-3.0-or-later
"""Use the packaged hardware encoder or fall back to Blender's CPU encoder."""
import bpy, json, sys, tempfile, shutil, subprocess
from fractions import Fraction
from pathlib import Path
from time import monotonic

cfg=json.loads(Path(sys.argv[-1]).read_text(encoding="utf8"))
window=bpy.context.window
done=0
total=sum(len(item['files']) for item in cfg['items'])

def find_ffmpeg():
    if sys.platform=='win32':
        bundled=Path(__file__).resolve().parent/'tools'/'windows-x64'/'ffmpeg.exe'
        return bundled if bundled.is_file() else None
    return shutil.which('ffmpeg')

def hardware_video(files,dest):
    ffmpeg=find_ffmpeg()
    if not ffmpeg:
        print('Hardware encoder unavailable, using Blender',flush=True)
        return False
    print('FATER FFmpeg',ffmpeg,flush=True)
    width,height=cfg['size']
    rate=Fraction(cfg['fps']/cfg['fps_base']).limit_denominator(100000)
    aspect=Fraction(cfg['aspect'][0]/cfg['aspect'][1]).limit_denominator(10000)
    filters=(f'format=gbrap,premultiply=inplace=1,scale={width}:{height}:force_original_aspect_ratio=decrease,'
             f'pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar={aspect},format=yuv420p')
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    encoders=['h264_nvenc','h264_qsv','h264_amf','h264_videotoolbox']
    if sys.platform.startswith('linux'):
        encoders.append('h264_vaapi')
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix='fater_') as work:
        for codec in encoders:
            movie=Path(work)/(codec+'.mp4')
            args=[str(ffmpeg),'-hide_banner','-loglevel','error']
            vf=filters
            if codec=='h264_vaapi':
                args+=['-vaapi_device','/dev/dri/renderD128']
                vf+=',format=nv12,hwupload'
            args+=['-f','image2pipe','-framerate',str(rate),'-c:v','png','-i','pipe:0',
                   '-vf',vf,'-an','-c:v',codec,'-g','18','-bf','0','-b:v',
                   str(max(2000000,int(width*height*float(rate)*.16))),str(movie)]
            try:
                with subprocess.Popen(args,stdin=subprocess.PIPE,creationflags=flags) as proc:
                    for index,path in enumerate(files):
                        with open(path,'rb') as frame:
                            shutil.copyfileobj(frame,proc.stdin)
                        print('FATER_VIDEO',key,done+index,total,flush=True)
                    proc.stdin.close()
                    code=proc.wait()
                if code==0 and movie.stat().st_size:
                    movie.rename(dest)
                    print('FATER hardware encoder',codec,flush=True)
                    return True
            except OSError as exc:
                print('Unavailable encoder',codec,exc,flush=True)
    return False

def report(scene,*args):
    print("FATER_VIDEO",key,done+scene.frame_current,total,flush=True)

bpy.app.handlers.render_write.append(report)
for item in cfg['items']:
    key=item['key']
    files=item['files']
    dest=Path(item['dest'])
    dest.parent.mkdir(exist_ok=True)
    if cfg.get('use_gpu',True) and hardware_video(files,dest):
        done+=len(files)
        continue
    print('FATER CPU encoder',flush=True)
    s=bpy.data.scenes.new("FATER Video")
    window.scene=s
    r=s.render
    r.resolution_x,r.resolution_y=cfg['size']
    r.resolution_percentage=100
    r.fps=cfg['fps']
    r.fps_base=cfg['fps_base']
    r.pixel_aspect_x,r.pixel_aspect_y=cfg['aspect']
    r.use_sequencer=True
    r.use_file_extension=True
    r.film_transparent=False
    r.image_settings.media_type='VIDEO'
    r.image_settings.file_format='FFMPEG'
    f=r.ffmpeg
    f.format='MPEG4'
    f.codec='H264'
    f.constant_rate_factor='MEDIUM'
    f.ffmpeg_preset='GOOD'
    f.gopsize=18
    f.use_max_b_frames=False
    f.max_b_frames=0
    f.use_autosplit=False
    f.audio_codec='NONE'
    r.image_settings.color_mode='RGB'
    r.image_settings.color_depth='8'
    r.image_settings.color_management='FOLLOW_SCENE'
    s.display_settings.display_device='sRGB'
    s.view_settings.view_transform='Standard'
    s.view_settings.look='None'
    s.view_settings.exposure=0
    s.view_settings.gamma=1
    s.sequencer_colorspace_settings.name='sRGB'
    s.frame_start=1
    s.frame_end=len(files)
    ed=s.sequence_editor_create()
    strip=ed.strips.new_image(key,files[0],channel=1,frame_start=1,fit_method='FIT')
    strip.transform.filter='BOX'
    for path in files[1:]:
        strip.elements.append(Path(path).name)
    strip.frame_final_duration=len(files)
    strip.alpha_mode='STRAIGHT'
    strip.blend_type='ALPHA_OVER'
    print('Encoding',key,r.resolution_x,r.resolution_y,r.fps/r.fps_base,len(files),flush=True)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix='fater_') as work:
        r.filepath=str(Path(work)/'movie')
        if 'FINISHED' not in bpy.ops.render.render(animation=True,scene=s.name):
            raise RuntimeError('Encoding cancelled')
        movie,=Path(work).glob('*.mp4')
        if not movie.stat().st_size:
            raise RuntimeError('Empty video')
        movie.rename(dest)
    done+=len(files)
    window.scene=bpy.data.scenes[0]
    bpy.data.scenes.remove(s)

Path(sys.argv[-1]).with_name('finished.time').write_text(str(monotonic()))

