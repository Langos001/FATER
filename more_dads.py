import animate_dad as art
from animate_dad import *
def canvas():
 im=Image.new('RGBA',(160*S,160*S))
 art.d=ImageDraw.Draw(im)
 return im
def palm(x,y,angle):
 for k in range(-2,3):
  a=angle+k*.48
  r=12-abs(k)*1.5
  tube([(x,y),(x+r*sin(a),y-r*cos(a))],lit,3)
 dot(x,y,7,skin,ink)
 dot(x,y-2,4,lit)
def panic(t):
 # Windmilling arms and jumping in alarm
 for side in (-1,1):
  a=sin(3*t*side)
  h=(42+side*(32+5*a),29+12*a)
  el=(42+side*35,57+9*a)
  tube([(42+side*14,81),el,h],skin,10)
  tube([(42+side*14,81),(42+side*24,70+5*a)],shirt,16)
  palm(*h,side*.26)
 oval(50+2*sin(t),64+2*sin(2*t),5,6,ink)
 for x in (83,94):
  y=13+4*sin(3*t+x)
  tube([(x,y),(x-2,y+11)],'#ffda41',4)
  dot(x-3,y+18,3.5,'#ffda41',ink,1)
def horror(t):
 # Both hands grabbing his head as his knees shake
 for side in (-1,1):
  h=(41+22*side,36+3*sin(5*t))
  e=(41+side*(34+2*cos(t*5)),68)
  tube([(41+side*13,82),e,h],skin,10)
  tube([(41+side*13,82),(41+side*23,76)],shirt,16)
  palm(*h,-side*.35)
  for j in range(2):
   x=41+side*(30+6*j)
   line([(x,17+j*4),(x+side*4,25+j*4)],'#ffdb80',2)
 for j in range(4):
  v=(j/4+t/pi)%1
  line([(74+10*v,38-15*v),(77+10*v,37-15*v)],'#8adbf9',3*(1-v)+1)
def tissue(t):
 v=sin(t*2)
 x,y=84+6*cos(t*2),62+10*v
 p=[(x,y),(x+3,y-17),(x+9,y-12),(x+18,y-19),(x+20,y-12),(x+29,y-8+4*v),(x+24,y+3),(x+27,y+11),(x+12,y+7),(x+10,y+12)]
 poly(p,'#fffdf3',ink,1.9)
 poly([(x+1,y),(x+17,y-15),(x+12,y-5),(x+22,y+6)],'#b9d6f1')
 line([(x+4,y),(x+19,y-5)],'#8595b0',1.5)
 arm((x,y),(47,96+4*v))
def broom(t):
 a=-.42+.59*sin(t*2)
 def shaft(r,h=0):
  return (54+r*cos(a)-h*sin(a),78+r*sin(a)+h*cos(a))
 tube([shaft(-15),shaft(57)],'#d18844',5)
 poly([shaft(51,-6),shaft(79,-17),shaft(82,-11),shaft(79,-6),shaft(83,0),shaft(80,4),shaft(82,12),shaft(78,17),shaft(51,6)],'#ffc559',ink,2)
 for j in range(-2,3):
  line([shaft(54,j*2),shaft(77,j*5)],'#b06c25',1.6)
 for k in (53,58):
  tube([shaft(k,-7),shaft(k,7)],'#bf3c27',2.5)
 tube([(54,79),(69,93),shaft(29)],shade,9)
 dot(*shaft(29),6,skin,ink)
 arm(shaft(1),(27,96+5*cos(2*t)))
def sleeping(t):
 im=canvas()
 # curved wooden runners, spindles and seat
 wood='#a1502a';edge='#f2a854'
 for x in (39,106):
  tube([(x,98),(x-6,135)],wood,7)
 tube([(10,46),(42,109),(112,109)],wood,11)
 line([(12,44),(44,104),(109,104)],edge,2)
 dot(10,44,7,wood,ink)
 for x in (26,31,36):
  line([(x,68),(x+21,103)],'#77381e',3)
 tube([(84,99),(113,96),(132,121)],'#34466e',16)
 box(125,110,28,16,6,'#53312a',ink)
 tube([(80,103),(106,105),(120,129)],'#5675a5',17)
 box(110,121,33,16,7,'#523634',ink,3)
 line([(115,133),(139,133)],'#cd8b52',2)
 # Reclining head and breathing stomach
 oval(58,81,32,28,shirt,ink,3)
 h=canvas()
 head(0,True,True)
 h=h.rotate(25,resample=Image.Resampling.BICUBIC,center=(41*S,44*S))
 im.alpha_composite(h,(1*S,2*S))
 art.d=ImageDraw.Draw(im)
 rise=2.2*sin(2*t)
 oval(81,81-rise,37,29+rise,shirt,ink,3)
 line(curve([(65,60-rise),(80,48-rise),(105,55-rise),(111,75-rise)]),'#4c4a60',3)
 for x,y,r in [(88,75,7),(95,79,6),(90,86,3),(101,72,2),(77,68,3),(72,65,2),(99,89,2)]:
  dot(x,y-rise,r,'#c04721')
 dot(89,73-rise,3,'#ec6822')
 for j in range(18):
  x=64+(j*17)%43;y=61+(j*13)%31-rise
  if (x-81)**2/31**2+(y-79)**2/22**2<1:
   line([(x,y),(x+1.6,y+j%3-1)],['#ffb23d','#ffe499','#de8336'][j%3],2.7)
 tube([(39,76),(53,92),(73,85-rise)],skin,12)
 tube([(38,76),(46,86)],shirt,17)
 dot(74,85-rise,8,skin,ink)
 for j in range(3):line([(73+j*3,84-rise),(75+j*3,88-rise)],shade,1.2)
 tube([(42,100),(102,100)],wood,6)
 tube([(53,101),(53,113)],wood,5)
 tube([(98,101),(98,113)],wood,5)
 runner=curve([(9,124),(32,151),(113,149),(145,122)])
 tube(runner,wood,8)
 line([(x,y-2) for x,y in runner],edge,2)
 rocker=im.rotate(6*sin(t),resample=Image.Resampling.BICUBIC,center=(78*S,126*S))
 final=canvas()
 oval(78,146,69,6,(9,9,20,115))
 final.alpha_composite(rocker,(round(6*S*sin(t)),0))
 for j in range(3):
  v=(t/tau+j/3)%1
  x=76+v*42;y=48-36*v;w=4+7*v
  line([(x,y),(x+w,y),(x,y+w),(x+w,y+w)],'#b2eafa',2+v)
 return final
def make(fn):
 seq=[]
 for i in range(N):
  t=tau*i/N
  if fn==sleeping: im=fn(t)
  else:
   im=canvas()
   oval(81,145,78,6,(9,9,20,140))
   pc(t);blaze(t,1)
   guy=canvas()
   body(t);head(t,False);fn(t)
   x,y=0,0
   if fn==panic:x,y=3,-round(8*abs(sin(t*3)))
   if fn==horror:x,y=round(4+3*sin(t*6)),round(2*cos(t*6))
   im.alpha_composite(guy,(x*S,y*S))
  seq.append(im.resize((160,160),Image.Resampling.LANCZOS))
 raw=b''.join(f.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes() for f in seq)
 (out/('dad_'+fn.__name__+'.bin')).write_bytes(zlib.compress(raw,9))
 return seq
if __name__=='__main__':
 loops=[make(fn) for fn in (panic,horror,tissue,broom,sleeping)]
 frames=[]
 for i in range(N):
  im=Image.new('RGB',(800,160),'#383838')
  for j,loop in enumerate(loops):
   f=loop[i];im.paste(f,(160*j,0),f)
  frames.append(im)
 frames[3].save('dad19.png')
 frames[0].save('FATER-new-animations.gif',save_all=True,append_images=frames[1:],duration=67,loop=0,disposal=2)

