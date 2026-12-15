# SPDX-License-Identifier: GPL-3.0-or-later
"""Encode the ordered PNGs with Blender's bundled FFmpeg in a separate process."""
import bpy, json, sys, tempfile
from pathlib import Path

cfg=json.loads(Path(sys.argv[-1]).read_text(encoding="utf8"))
window=bpy.context.window
done=0
total=sum(len(item['files']) for item in cfg['items'])

def report(scene,*args):
    print("FATER_VIDEO",key,done+scene.frame_current,total,flush=True)

bpy.app.handlers.render_write.append(report)
for item in cfg['items']:
    key=item['key']
    files=item['files']
    dest=Path(item['dest'])
    dest.parent.mkdir(exist_ok=True)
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

