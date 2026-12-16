# SPDX-License-Identifier: GPL-3.0-or-later
"""Small looping activity icon for the FATER sidebar."""
import bpy.utils.previews
from pathlib import Path
import zlib
from time import monotonic

frames = None
notices={}
COUNT = 30
FPS = 15

def register():
    global frames
    if bpy.app.background:
        return
    import numpy as np
    frames = bpy.utils.previews.new()
    y,x = (np.indices((96,96),dtype=np.float32)+.5)/96
    x -= .5
    warning=np.zeros((96,96,4),dtype=np.float32)
    warning[(y>.09)&(abs(x)<(.96-y)*.54)]=(1,.72,.03,1)
    warning[(abs(x)<.04)&(((y>.33)&(y<.64))|((y>.18)&(y<.26)))]=(.06,.04,.01,1)
    icon=frames.new('resolution_warning')
    icon.icon_size=(32,32)
    icon.icon_pixels_float=warning.reshape(32,3,32,3,4).mean(axis=(1,3)).ravel()
    check=np.zeros_like(warning)
    check[x*x+(y-.5)**2<.42**2]=(0,1,.18,1)
    check[(x>-.24)&(x<.26)&(abs(y-.32-abs(x+.08))<.055)]=(.02,.08,.04,1)
    icon=frames.new('tile_ok')
    icon.icon_size=(32,32)
    icon.icon_pixels_float=check.reshape(32,3,32,3,4).mean(axis=(1,3)).ravel()
    for key,count in (('photo',1),('sequence',3)):
        pixels=np.zeros((96,96,4),dtype=np.float32)
        for i in range(count):
            shift=(i-1)*.14 if count==3 else 0
            dx,dy=abs(x+shift),abs(y-.5+shift)
            w,h=(.34,.235) if count==3 else (.46,.33)
            pixels[(dx<=w+.045)&(dy<=h+.045)]=0
            pixels[(dx<=w)&(dy<=h)]=1
            pixels[(dx<w-.083)&(dy<h-.083)]=0
        icon=frames.new(key)
        icon.icon_size=(32,32)
        icon.icon_pixels_float=pixels.reshape(32,3,32,3,4).mean(axis=(1,3)).ravel()
    # Blender does not expose a label's resolved position. Use a small
    # registration strip in the layout to locate the row after UI scaling.
    marker=np.zeros((32,32,4),dtype=np.float32)
    marker[11:16,6:26]=(.08,.95,.45,1)
    marker[16:21,6:26]=(.08,.5,.95,1)
    anchor=frames.new('anchor')
    anchor.image_size=(32,32)
    anchor.image_pixels_float=marker.ravel()
    pixels=np.zeros((96,96,4),dtype=np.float32)
    pixels[11:85,3:93]=1
    for left in (9,75):
        for top in (17,36,55,74):
            pixels[top:top+8,left:left+12]=0
    for top in (17,52):
        pixels[top:top+27,27:69]=0
    icon=frames.new('filmstrip')
    icon.icon_size=(32,32)
    icon.icon_pixels_float=pixels.reshape(32,3,32,3,4).mean(axis=(1,3)).ravel()
    for key in (*CYCLES,'sleeping'):
        load_scene(key)
    global handler
    handler=bpy.types.SpaceView3D.draw_handler_add(tint,(),'UI','POST_PIXEL')

CYCLES=('panic','horror','tissue','broom','towel','extinguisher','goulash','cake')

def cycle_at(percent):
    return CYCLES[min(len(CYCLES)-1,max(0,int(percent*len(CYCLES)/100)))]

def load_scene(key):
    import numpy as np
    raw=zlib.decompress(Path(__file__).with_name('dad_'+key+'.bin').read_bytes())
    sprites=np.frombuffer(raw,np.uint8).reshape(COUNT,160,160,4)
    for i,sprite in enumerate(sprites):
        frame=frames.new(key+str(i))
        frame.image_size=(160,160)
        rgba=sprite.astype(np.float32)/255
        rgba[:,:,:3]*=rgba[:,:,3:]
        frame.image_pixels_float=rgba.ravel()

def draw(layout,progress):
    if not frames:
        return
    elapsed=max(0,monotonic()-progress.cycle_started)
    key=cycle_at(progress.percent)
    row=layout.row()
    row.alignment='CENTER'
    row.template_icon(icon_value=frames[key+str(int(elapsed*FPS)%COUNT)].icon_id,scale=7.5)

handler=None
pending=set()

def finished(layout,elapsed=None):
    if frames:
        chair=layout.row()
        chair.alignment='CENTER'
        chair.template_icon(icon_value=frames['sleeping'+str(int(monotonic()*FPS)%COUNT)].icon_id,scale=7.5)
    row=layout.row(align=True)
    row.alignment='CENTER'
    row.ui_units_y=1.2
    if frames:
        pending.add(bpy.context.region.as_pointer())
        row.template_icon(icon_value=frames['anchor'].icon_id,scale=1.2)
    title=row.column()
    title.ui_units_x=9
    title.label_markdown(text='# PROCESS FINISHED',translate=False)
    if elapsed is not None:
        timing=layout.row()
        timing.alignment='CENTER'
        timing.label(text=f"Took: {elapsed:.3f} sec",translate=False)

def tile_notice(layout):
    import blf
    region=bpy.context.region
    scale=bpy.context.preferences.system.ui_scale
    width=max(72*scale,region.width-92*scale)
    lines=['']
    for word in "Best tile size already known for this resolution.".split():
        line=(lines[-1]+' '+word).strip()
        if lines[-1] and blf.dimensions(0,line)[0]>width:
            lines.append(word)
        else:
            lines[-1]=line
    notices[region.as_pointer()]=len(lines)
    for i,line in enumerate(lines):
        if i:
            layout.label(text=line,translate=False,icon='BLANK1')
        else:
            layout.label(text=line,translate=False,icon_value=frames['tile_ok'].icon_id)

def tint():
    region=bpy.context.region
    pointer=region.as_pointer()
    if pointer not in pending and pointer not in notices:
        return
    import gpu
    import numpy as np
    from gpu_extras.presets import draw_texture_2d
    fb=gpu.state.active_framebuffer_get()
    w,h=region.width,region.height
    if w<60 or h<32:
        return
    def read(x,y,width,height):
        buf=fb.read_color(x,y,width,height,4,0,'UBYTE')
        return np.frombuffer(buf,np.uint8).reshape(height,width,4).copy()
    scale=bpy.context.preferences.system.ui_scale
    if pointer in notices:
        count=notices.pop(pointer)
        # Locate the green check and tint only its adjacent text rows.
        strip=read(0,0,min(w,round(90*scale)),h)
        red,green,blue=strip[:,:,:3].transpose(2,0,1)
        ys,xs=np.where((red<12)&(green>245)&(blue>32)&(blue<150))
        if len(xs)>12 and np.ptp(ys)<22*scale:
            left=int(xs.max()+3*scale)
            right=min(w-round(24*scale),left+round(340*scale))
            top=min(h,int(np.median(ys)+9*scale))
            if right>left:
                for line in range(count):
                    bottom=max(0,top-round(19*scale))
                    if bottom>=top:
                        break
                    pixels=read(left,bottom,right-left,top-bottom).astype(np.float32)/255
                    bg=pixels[:,0:1,:3].copy()
                    ink=np.max(abs(pixels[:,:,:3]-bg),axis=2,keepdims=True)
                    if ink.max()<.15 or np.any(ink[0]>.2) or np.any(ink[-1]>.2):
                        break
                    pixels[:,:,:3]=bg+ink/ink.max()*(np.array([.22,.93,.48])-bg)
                    buf=gpu.types.Buffer('FLOAT',pixels.size,pixels.ravel())
                    texture=gpu.types.GPUTexture((right-left,top-bottom),format='RGBA32F',data=buf)
                    draw_texture_2d(texture,(left,bottom),right-left,top-bottom)
                    top=bottom
    if pointer not in pending:
        return
    pending.discard(pointer)
    start=max(0,w//2-round(150*scale))
    strip=read(start,0,w//2-start,h)
    r,g,b=strip[:,:,:3].transpose(2,0,1)
    # Match the two adjacent bands together. Green calibration text and
    # unrelated blue icons elsewhere in the sidebar must not shift the anchor.
    green=(r<60)&(g>200)&(b>70)&(b<150)
    blue=(r<60)&(g>75)&(g<165)&(b>200)
    gap=max(1,round(3*scale))
    ys,xs=np.where(green[:-gap]&blue[gap:])
    if len(xs)<4:
        return
    x=int(np.median(xs))
    y=int(round(np.median(ys)+gap/2))
    x+=start
    left=max(0,x-round(9*scale))
    bottom=max(0,y-round(10*scale))
    width=min(w-left,round(197*scale))
    height=min(h-bottom,round(21*scale))
    data=read(left,bottom,width,height).astype(np.float32)/255
    bg=data[:,0:1,:].copy()
    data[:,:round(18*scale)]=bg
    # Preserve the font's coverage, kerning and native rasterization.
    ink=np.max(abs(data[:,:,:3]-bg[:,:,:3]),axis=2,keepdims=True)
    ink=np.roll(ink,-round(6*scale),axis=1)
    strength=np.maximum(ink.max(),.01)
    data[:,:,:3]=bg[:,:,:3]+(ink/strength)*(np.array([.22,.93,.48])-bg[:,:,:3])
    buf=gpu.types.Buffer('FLOAT',data.size,data.ravel())
    texture=gpu.types.GPUTexture((width,height),format='RGBA32F',data=buf)
    draw_texture_2d(texture,(left,bottom),width,height)

def unregister():
    global frames,handler
    if handler:
        bpy.types.SpaceView3D.draw_handler_remove(handler,'UI')
        handler=None
    pending.clear()
    notices.clear()
    if frames is not None:
        bpy.utils.previews.remove(frames)
        frames=None

