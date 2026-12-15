"""Source for the FATER progress cartoons. Run with Pillow to rebuild the sprite modules."""
from PIL import Image,ImageDraw
from math import sin,cos,pi,tau
from pathlib import Path
import zlib,base64
S=4
N=30
out=Path('model_pass_studio')
ink='#151321'; hair='#472826';skin='#ffad6e';lit='#ffd299';shade='#d96546';shirt='#242535'
def pts(p):return [(round(x*S),round(y*S)) for x,y in p]
def oval(x,y,w,h,c,k=None,t=2):
 d.ellipse(pts([(x-w,y-h),(x+w,y+h)]),fill=c,outline=k,width=round(t*S))
def dot(x,y,r,c,k=None,t=2):oval(x,y,r,r,c,k,t)
def box(x,y,w,h,r,c,k=None,t=2):
 d.rounded_rectangle(pts([(x,y),(x+w,y+h)]),radius=round(r*S),fill=c,outline=k,width=round(t*S))
def line(p,c,w=2):
 d.line(pts(p),fill=c,width=round(w*S),joint='curve')
 for x,y in [p[0],p[-1]]:dot(x,y,w/2,c)
def poly(p,c,k=None,t=2):
 d.polygon(pts(p),fill=c)
 if k:line(p+[p[0]],k,t)
def curve(p):
 a,b,c,e=p
 return [tuple((1-v)**3*a[i]+3*v*(1-v)**2*b[i]+3*v*v*(1-v)*c[i]+v**3*e[i] for i in [0,1]) for v in [j/18 for j in range(19)]]
def tube(p,c,w):
 line(p,ink,w+4);line(p,c,w)
def pc(t):
 box(96,89,54,55,5,'#515770',ink,3)
 box(100,94,23,44,2,'#262635',ink)
 box(124,90,25,53,4,'#272537',ink)
 for j,col in enumerate(['#66f8ff','#b095ff']):
  x,y=136,105+j*22
  dot(x,y,10,ink)
  dot(x,y,8,col);dot(x,y,6,'#293249')
  for i in range(4):
   a=t*3+i*pi/2
   line([(x,y),(x+5*cos(a),y+5*sin(a))],col,2)
  dot(x,y,2,'white')
 for i in range(3):box(104,120+i*5,14,2,1,'#697890')
 dot(112,107,7,'#f95832');dot(112,107,4,'#ffd44a')
 for x in (100,138):box(x,142,8,4,1,ink)
 line([(98,90),(143,90)],'#ffb146',3)
def blaze(t,amp):
 for i in range(6):
  v=(t/tau*2+i*.33)%1
  x=102+i*8+4*sin(5*v+i)
  y=84-v*amp*64
  dot(x,y,1.9*(1-v)+.3,'#ffb738' if i%2 else '#ff6530')
 for j,col in enumerate(['#e53524','#ff7519','#ffda33','#fff7a4']):
  for i in [0,2,1]:
   phase=t*3+i*8
   x=123+(i-1)*(14-j*2)
   h=amp*((48 if i==1 else 32)+6*sin(phase)+4*sin(t*4+i))*(1-j*.21)
   w=(15 if i==1 else 12)-j*2
   tip=(x+sin(phase)*6,91-h)
   a=(x-w,85);b=(x+w,85)
   poly(curve([a,(x-w*1.3,87-h*.42),(x+w*.37,92-h*.56),tip])+curve([tip,(x+sin(phase)*4,95-h*.59),(x+w*1.4,90-h*.53),b])+curve([b,(x+w,97),(x-w,97),a]),col)
def body(t):
 for x,dx in [(30,-8),(51,3)]:
  tube([(x,103),(x+dx,132)],'#415c85',16)
  line([(x-5,115),(x+dx-5,129)],'#6a8bb5',2)
  box(x+dx-11,132,27,13,5,'#392b32',ink,2.5)
  line([(x+dx-9,141),(x+dx+13,141)],'#89614a',2)
 box(16,65,49,49,14,shirt,ink,3)
 oval(39,92,28,21,shirt,ink,2)
 box(16,79,43,23,6,shirt)
 line([(17,99),(23,106),(47,107)],'#393950',3)
 box(30,58,21,19,7,skin,ink)
def head(t,happy,sleep=False):
 x=41+2*sin(t);y=44+2*sin(2*t)
 oval(x-2,y,25,23,hair,ink,3)
 oval(x+2,y,22,25,skin,ink,2.6)
 oval(x+3,y-11,18,11,lit)
 oval(x-4,y-15,6,2.5,'#ffe9c2')
 poly([(x-22,y-8),(x-16,y-14),(x-13,y-5),(x-9,y-7),(x-11,y+7),(x-19,y+8)],hair)
 dot(x-17,y+5,7,skin,ink);dot(x-17,y+5,3,shade)
 for i in (0,1):
  a=x+1+14*i
  if sleep:line([(a-4,y-1),(a,y+1),(a+4,y-1)],ink,2.4)
  elif t>5.9 or (happy and sin(t)>.8):line([(a-3,y),(a,y-2),(a+3,y)],ink,2)
  else:
   oval(a,y,5,6,'#fff6dc',ink,1.3);dot(a+2,y+1,2.6,ink)
  slope=1 if happy else (1 if i else -1)*3
  line([(a-4,y-9-slope/2),(a+3,y-9+slope/2)],hair,3.8)
 oval(x+8,y+18,5,3 if happy else 4,ink)
 if happy and not sleep:line([(x+5,y+18),(x+10,y+18)],'white',1.8)
 for s in (-1,1):
  def pt(u,v):return (x+8+s*u,y+v)
  p=curve([pt(-1,11),pt(6,5),pt(16,22),pt(21,8)])+curve([pt(21,8),pt(22,25),pt(4,21),pt(-1,13)])
  poly(p,hair,ink,1.5)
  line([pt(6,14),pt(12,16)],'#865040',1.4)
 oval(x+10,y+7,7,5,'#fc9259',ink,1.6);oval(x+11,y+5,3,1.5,lit)
 if not happy:
  dot(x-25,y-1,3,'#7aeaff',ink,1)
  poly([(x-28,y-2),(x-24,y-10),(x-22,y-1)],'#7aeaff')
def arm(end,elbow):
 p=[(26,79),elbow,end]
 tube(p,skin,10)
 line([elbow,end],lit,3)
 tube([p[0],(26+(elbow[0]-26)*.55,79+(elbow[1]-79)*.55)],'#161725',16)
 dot(*end,7,skin,ink);dot(end[0]+1,end[1]-2,3,lit)
def towel(t):
 a=sin(t)
 hand=(76+9*cos(t),50+22*a)
 x,y=hand
 edge=[]
 for i in range(31):
  v=i/30
  edge.append((x+57*v,y+9*sin(v*8-t*2)*v-12*sin(pi*v)+13*v))
 poly(edge+[(u-3,w+5+16*i/30) for i,(u,w) in reversed(list(enumerate(edge)))],'#68dbef',ink,2.4)
 line([(u,w+3) for u,w in edge],'#dafcff',3)
 for i in [24,26]:line([edge[i],(edge[i][0]-2,edge[i][1]+17)],'#267dac',2)
 for i in range(5):
  v=(i*.27+t/tau*2)%1
  dot(x+26+i*7+6*v,y+12+25*v,2.5-1.6*v,'#77edff')
 arm(hand,(42,93+10*a))
def extinguisher(t):
 box(59,79,23,46,8,'#ed302e',ink,2.5)
 box(63,86,4,32,2,'#ff8350')
 box(60,93,21,16,1,'#fff1c7')
 line([(65,98),(76,98)],'#d62822',2)
 line([(65,103),(73,103)],'#48475b',2)
 box(66,72,10,9,1,'#8895ad',ink)
 line([(63,69),(80,69)],ink,4)
 h=(86,65+9*sin(t))
 tube(curve([(71,74),(88,93),(76,80),h]),'#46475c',4)
 x,y=h
 poly([(x,y-3),(x+12,y-7),(x+12,y+6),(x,y+3)],'#485369',ink)
 for i in range(22):
  v=(i/22+3*t/tau)%1
  dot(98+48*v,y+v*(sin(i*4)*12+6),2+6*v,['#cee3f6','#fff','#eef9ff'][i%3])
 arm(h,(43,95))
def steam(t):
 for i in range(3):
  v=(t/tau*2+i*.35)%1
  line([(108+i*12+sin(v*7+j*.8)*3,44-v*23-j*1.9) for j in range(6)],(255,244,218,int(255*(1-v))),2.8)
def goulash(t):
 steam(t)
 tube([(91,94),(121,19),(152,94)],'#66616a',3)
 line([(121,19),(121,30)],ink,3)
 line([(98,55),(121,29),(145,55)],'#272534',2)
 oval(121,59,25,20,'#252434',ink,3)
 box(96,52,50,12,4,'#252434')
 line([(105,69),(112,73),(127,73)],'#63617a',3)
 oval(121,52,28,7,'#9392a3',ink)
 oval(121,52,24,4,'#d44010')
 for i in range(7):
  dot(103+6*i,52+2*sin(i*3+t),2,['#ffab2d','#ffe68a','#8dbb30'][i%3])
 hand=(81+6*cos(t),45+7*sin(t))
 tube([hand,(119+10*cos(t),52+2*sin(t))],'#c58342',4)
 arm(hand,(51,94))
def cake(t):
 steam(t)
 tube([(148,94),(148,53)],'#676075',4)
 h=(78,55+5*sin(t))
 tube([h,(91,50),(151,50)],'#c98949',4)
 box(95,36,49,29,12,'#b7450f',ink,2)
 for i in range(6):
  x=96+i*7
  p=[(x+3*cos(t*2+j*.21),39+j) for j in range(23)]
  line(p,'#883006',7)
  line(p,'#e9841c',5.5)
  line(p[:8],'#ffd47b',3)
 oval(140,50,6,13,'#ffb441',ink)
 oval(141,50,3,9,'#59250e')
 line([(141,50),(152,50)],'#dfa465',3)
 for i in range(12):
  dot(97+i*3,50+9*sin(t*2+i*4),1.1,'#fff6ce')
 arm(h,(47,94+5*sin(t)))
def render(fn,i):
 global d
 im=Image.new('RGBA',(160*S,160*S))
 d=ImageDraw.Draw(im)
 t=tau*i/N
 oval(81,145,78,6,(9,9,20,140))
 if fn!=extinguisher:
  pos={towel:(74+8*cos(t),59+20*sin(t)),goulash:(90+6*cos(t),47+6*sin(t)),cake:(89,50)}[fn]
  tube([(47,80),(67,88),pos],shade,9)
  dot(*pos,6,skin,ink)
 body(t);pc(t)
 cooking=fn in (cake,goulash)
 blaze(t,.6 if cooking else 1)
 head(t,cooking)
 fn(t)
 if fn==extinguisher:
  dot(60,102,6,skin,ink)
  line([(60,101),(65,102)],shade,1.3)
 return im.resize((160,160),Image.Resampling.LANCZOS)
def build(fn):
 frames=[render(fn,i) for i in range(N)]
 raw=b''.join(f.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes() for f in frames)
 (out/('dad_'+fn.__name__+'.bin')).write_bytes(zlib.compress(raw,9))
 return frames
if __name__=='__main__':
 loops=[build(fn) for fn in (towel,extinguisher,goulash,cake)]
 previews=[]
 for i in range(N):
  im=Image.new('RGB',(640,160),'#383838')
  for j,loop in enumerate(loops):
   im.paste(loop[i],(160*j,0),loop[i])
  previews.append(im)
 previews[2].save('dad-test.png')
 previews[0].save('FATER-dads.gif',save_all=True,append_images=previews[1:],duration=67,loop=0,disposal=2)

