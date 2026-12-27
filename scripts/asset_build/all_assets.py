from portraits import *

def add_faces(d):
 names=['微笑','開心','大笑','平靜','思考','驚訝','擔心']
 hairstyles=['短髮','旁分','平頭','捲髮','鮑伯','長髮','馬尾','包頭','雙辮','中長髮','妹妹頭','瀏海長髮','波浪捲','短捲髮']
 for mode,views in [('表情',VIEWS),('髮型',('front','M'))]:
  for view in views:
   for section in range(1 if mode=='表情' else 2):
    pg=d.page()
    title=['正面','斜側面 A','斜側面 B','全側面 M'][VIEWS.index(view)]
    pg.title(title+'　'+mode+(['一','二'][section] if mode=='髮型' else ''),y=21,w=500)
    for i in range(7):
     j=i+section*7
     x=202+i*310 if i<4 else 357+(i-4)*310
     y=126 if i<4 else 436
     name=names[i] if mode=='表情' else hairstyles[j]
     if mode=='表情':portrait(pg.object(name),x,y,1.0,view,'long',FACES[i])
     else:portrait(pg.object(name),x,y,1.0,view,HAIRS[j],tone=[2,0,1,1,2,0,0,2,0,1,0,2,0,1][j])
     pg.text(x-108,y+216,216,48,name,align='center')

"""Run with personal-ppt-design/scripts on PYTHONPATH and a fresh output path."""
import sys
from heads import portrait as bodyhead
from flat_curves import CurveDeck,_Local,shade,plant,cup
from flat_objects import colours, PALETTES
from flat_curves import _box
import props
D='263340'; W='FFFBED'; G='226452'; R='A54B30'; B='344E73'; T='93B6A4'; Y='DBA854'
skins=['F5BE97','BF7854','F6CEAC']
def tools(g):
 def line(d,col=D,w=1.5):g.path(d,line=col,line_width=w*g.s)
 return g.path,line,g.disc

import re,math
class Joint(_Local):
 # Rotate the complete hand, including crease lines, about the forearm axis.
 def __init__(self,g,x,y,k,mirror,deg):
  super().__init__(g.o,*g.pt(x,y),k*g.s,g.flip*mirror)
  self.sn=math.sin(math.radians(deg)); self.cs=math.cos(math.radians(deg))
 def pt(self,x,y):
  return super().pt(x*self.cs-y*self.sn,x*self.sn+y*self.cs)
def wrist(g,d,skin,fabric,dx,dy):
 # Extend a single hand path inside its sleeve. The fabric is drawn over the root.
 scale=min(1,(5 if getattr(g,"sample",False) else 3.5)/(dx*dx+dy*dy)**.5) if fabric else 1
 dx*=scale;dy*=scale
 a,b=map(float,d.split()[1:3]); x,y=map(float,d.split()[-3:-1])
 assert d.endswith(' Z')
 handshape=g.path(d[:-2]+f' L {x+dx} {y+dy} L {a+dx} {b+dy} Z',skin)
 handshape.name='手掌與腕部'
 if fabric:
  ux=(x-a)*.035;uy=(y-b)*.035
  g.path(f'M {a-ux} {b-uy} L {x+ux} {y+uy} L {x+ux+dx*1.16} {y+uy+dy*1.16} L {a-ux+dx*1.16} {b-uy+dy*1.16} Z',fabric).name='袖口接合'
def grip(g,x,y,skin,fabric):
 q=_Local(g.o,*g.pt(x,y),g.s,g.flip);p,l,c=tools(q)
 wrist(q,'M 7 -1 L 11 10 Q 12 17 8 19 Q 6 23 2 20 Q -2 23 -5 20 Q -10 21 -11 15 L -11 9 L -8 -1 Z',skin,fabric,0,-7)
 l('M -5 20 L -6 13 M 2 20 L 1 12 M 8 19 L 7 12 M -10 10 Q -5 12 -3 8',shade(skin,.74),1)
def hand(g,pose,skin,fabric):
 p,l,c=tools(g); crease=shade(skin,.8)
 if pose=='wave':
  wrist(g,'M -7 1 Q -9 -7 -17 -15 C -21 -20 -18 -23 -14 -20 L -9 -15 L -12 -31 C -13 -36 -9 -37 -8 -33 L -5 -19 L -5 -37 C -5 -41 -1 -41 0 -37 L 0 -19 L 3 -34 C 4 -38 8 -37 8 -33 L 5 -18 L 10 -28 C 12 -31 15 -29 14 -26 L 10 -11 L 7 1 Z',skin,fabric,0,8)
  l('M -9 -15 Q -3 -14 -3 -8',crease,.95)

 elif pose=='thumb':
  wrist(g,'M -1 -7 Q 9 -9 12 -21 L 13 -25 C 14 -29 19 -28 19 -22 L 18 -12 L 29 -12 C 35 -12 36 -7 32 -5 Q 36 -2 32 1 Q 34 6 29 7 Q 29 12 23 12 L 14 12 L 6 8 L -1 7 Z',skin,fabric,-7,0)
  l('M 32 -5 L 23 -5 Q 20 -6 21 -9 M 32 1 L 23 1 Q 19 1 20 -3 M 29 7 L 22 7 Q 19 6 20 4',crease,.95)
 elif pose=='point':
  wrist(g,'M -1 -7 Q 5 -8 9 -11 Q 13 -14 20 -14 L 38 -14 C 44 -14 44 -9 39 -8 L 23 -6 Q 28 -4 25 1 Q 26 5 22 6 Q 22 11 16 11 L 9 10 L -1 7 Z',skin,fabric,-7,0)
  l('M 10 -7 L 19 -6 Q 24 -5 21 -2 Q 20 0 15 -1 M 25 1 L 18 2 M 22 6 L 16 6',crease,.95)

 elif pose=='leftPalm':
  # Palm facing the viewer. The raised thumb continues into the thenar pad.
  wrist(g,'M 0 -7 C 6 -7 8 -11 11 -17 L 14 -22 C 16 -25 20 -23 19 -19 L 16 -12 Q 15 -9 19 -10 L 35 -12 C 40 -12 41 -8 37 -6 L 41 -6 C 45 -6 45 -1 41 0 L 38 0 C 42 1 41 5 37 6 L 32 6 C 35 8 33 11 29 11 L 18 12 Q 12 12 6 8 L 0 7 Z',skin,fabric,-7,0)
  l('M 37 -6 L 24 -5 M 38 0 L 25 1 M 32 6 L 23 6',crease,.83)
  l('M 16 -10 C 20 -6 17 0 10 3 M 22 -4 Q 20 1 21 5',shade(skin,.74),1.06)
 elif pose=='take':
  wrist(g,'M -1 -7 Q 5 -7 11 -12 L 16 -17 C 20 -20 23 -17 20 -13 L 15 -6 L 31 -9 C 37 -10 38 -6 34 -4 Q 37 -2 32 1 L 23 7 Q 17 10 9 8 L -1 7 Z',skin,fabric,-7,0)
  l('M 15 -6 L 10 -3 M 34 -4 L 21 1 M 29 3 L 22 6',crease,.9)

 elif pose=='down':
  wrist(g,'M 7 -1 Q 8 5 11 11 L 12 16 C 12 20 9 20 8 17 L 5 12 L 6 26 C 6 29 3 30 2 28 C 2 32 -2 32 -3 29 Q -6 31 -7 26 Q -10 27 -10 22 L -9 12 L -7 -1 Z',skin,fabric,0,-7)
  l('M 2 28 L 2 18 M -3 29 L -3 19 M -7 26 L -7 18',crease,.85)

 else:
  wrist(g,'M 0 -7 C 9 -7 12 -14 15 -19 Q 20 -22 20 -16 L 16 -7 L 37 -12 Q 42 -12 41 -8 L 38 -6 Q 42 -5 38 -2 L 24 7 Q 16 11 0 8 Z',skin,fabric,-7,0)
  l('M 38 -6 L 24 0 M 16 -7 L 10 -3',crease,1.2)

def figure(o,x,b,s=1,pose='stand',outfit='knit',hair='side',view='A',tone=0,top=G,flip=1,face='smile',leg=0,lower='pants',bust=False,extra="",age="adult"):
 seated=pose in ('talk','notes','listen')
 height=171 if bust else 288 if seated else 365+leg
 g=_Local(o,x,b-height*s,s,flip)
 p,l,c=tools(g);skin=skins[tone];dark=shade(top,.72)
 def palm(u,v,kind,scale=1,mirror=1,deg=0):
  hand(Joint(g,u,v,scale,mirror,deg),kind,skin,top)
 if outfit=='gown':
  bodyhead(o,*g.pt(0,1),.5*s,view,hair,face,tone,flip,elder=False)
  p('M -10 73 Q -14 79 -28 82 L -32 110 L 0 128 L 33 109 L 27 82 Q 14 78 10 73 L -10 73 Z',skin).name='胸口'
  p('M -28 101 Q -37 107 -27 147 C -52 192 -45 281 -110 355 Q -78 367 -54 362 Q -38 372 -10 367 Q 19 375 48 366 Q 77 369 110 355 C 46 291 53 198 28 147 Q 37 101 28 101 Q 8 105 0 115 Q -10 105 -28 101 Z','203356')
  l('M -22 161 C -46 239 -35 282 -87 355 M 24 166 C 41 229 31 286 84 357','142540',4)
  l('M -12 160 Q -16 295 -43 358 M 14 158 Q 22 312 42 361','384F76',3.3)
  l('M -14 157 C -3 208 2 314 -12 363 M 26 190 Q 26 244 57 352','182B4C',2)
  l('M -98 352 Q -79 360 -54 356 Q -39 365 -10 360 Q 19 369 48 359 Q 71 363 99 352','CFAD76',1.15)
  for f in (-1,1):
   q=_Local(o,*g.pt(0,0),s,f*flip);u,v,_=tools(q)
   u('M 26 82 Q 55 86 49 198 L 33 198 L 26 121 Z',skin).name='裸臂'
  p('M -43 98 Q -23 89 0 109 Q 16 94 43 98 L 47 113 Q 20 109 0 127 Q -24 109 -47 113 Z','354E75')
  l('M -44 99 Q -26 94 0 111 Q 21 95 44 99','E2C58C',1.45)
  l('M -29 114 Q -7 123 22 144 M 28 115 Q 12 120 5 127 M -27 129 Q -10 135 15 147','51678B',1.5)
  p('M -27 143 Q -4 150 27 138 L 29 147 Q -5 158 -28 150 Z','16263E')
  l('M -27 146 Q 0 153 27 141','DCB578',1.6)
  p('M 18 137 L 24 144 L 18 152 L 12 145 Z','E2BD70');c(18,144.5,2.4,'FFF5D7')
  l('M -15 79 Q 0 99 15 79','C29354',1)
  for i in range(11):
   t=i/10;c(-15+30*t,79+40*t*(1-t),1.52,'FFF4D7')
  c(0,93,2.6,'FFF4D7')
  for f in (-1,1):
   q=_Local(o,*g.pt(0,0),s,f*flip);u,v,_=tools(q)
   hand(_Local(o,*g.pt(41*f,196),s,-f*flip),'down',skin,None)
   pass
  return
 if bust:pass
 elif pose=='walk':
  p('M -32 155 L 18 166 L -9 254 L -74 343 L -96 330 L -42 243 Z','2F3D4B')
  p('M -92 328 L -75 337 L -71 355 Q -72 363 -80 359 L -104 340 Z',D)
  p('M -22 159 L 32 157 L 51 247 L 82 341 L 57 350 L 15 259 L -27 199 Z',D)
  p('M 59 345 L 80 339 Q 85 350 107 355 L 109 364 L 60 364 Z','20242B')
 elif seated:
  p('M -24 152 Q -40 190 0 192 L 55 193 L 47 271 L 71 271 Q 101 181 83 172 L 20 151 Z','43505E')
  p('M 48 264 L 69 264 Q 71 276 91 280 Q 96 283 94 288 L 44 288 Z',D)
  p('M -32 150 Q -48 198 -10 198 L 38 198 L 82 274 L 102 267 L 73 180 Q 70 170 54 167 L 12 152 Z',D)
  l('M -22 191 Q -11 198 38 197 L 73 255','596B7A',1.3)
  p('M 82 270 L 100 264 Q 110 276 129 278 Q 136 281 134 288 L 87 288 Z','20242B')
 else:
  y=height
  for a in (-31,18):
   _box(g,a,y-100 if lower in ('pants','wide') else 212,a+15,y-11,skin,1)
   q=_Local(o,*g.pt(a+7,y),s,flip*(-1 if view=='front' and a<0 else 1));u,k,_=tools(q)
   u('M -8 -17 L 8 -17 Q 12 -10 23 -8 Q 30 -6 29 0 L -11 0 Z','242029')
   k('M -9 -3 L 27 -3','57606A',1.4)
  if lower in ('skirt','pleats'):
   pass
  if lower=='shorts':
   pass
   p('M -33 155 L 32 155 L 39 249 L 7 249 L 0 207 L -7 249 L -40 249 Z',D)
  elif lower in ('long','dress','gown','qipao','mini'):
   w,h={'long':(56,319),'dress':(63,274),'gown':(87,354),'qipao':(39,309),'mini':(49,242)}[lower]
   pass
   p(f'M -32 152 L 32 152 Q 34 205 {w} {h} Q 0 {h+10} {-w} {h} Q -35 201 -32 152 Z',D if lower in ('long','mini') else top)
   if lower=='qipao':l('M 27 239 L 29 309',Y,2)
  elif lower=='skirt':
   p('M -33 155 L 32 155 Q 42 189 37 279 Q 0 285 -36 279 Q -43 183 -33 155 Z',D)
   l('M 23 208 L 21 277','526072')
  elif lower=='pleats':
   p('M -31 155 L 30 155 L 63 293 Q 0 309 -63 293 Z',top)
   for a in [-42,-21,0,21,42]:l(f'M {a*.53} 190 L {a} 291',dark,1.5)
  else:
   wide=lower=='wide';k=48 if wide else 37
   p(f'M -32 157 L 31 157 Q 39 193 {k} {y-25} L 8 {y-25} L 0 212 L -9 {y-25} L {-k} {y-25} Q -41 192 -32 157 Z',D)
   l(f'M -19 210 L -23 {y-40} M 19 210 L 22 {y-40}','45576A',1.25)
 if extra=='backpack':_box(g,-57,85,55,167,D,13)
 child=age=='child'
 bodyhead(o,*g.pt(0,-15 if child else 1),(.61 if child else .5)*s,view,hair,face,tone,flip,elder=age=='elder')
 p('M -12 74 Q -48 80 -43 110 L -32 133 L -36 168 Q 0 175 36 168 L 32 130 Q 47 86 11 74 Q 0 88 -12 74 Z',top)
 if outfit in ('blazer','suit','lab'):
  p('M -12 74 Q 0 84 11 74 L 4 140 Z',W)
  if outfit=='suit':p('M -5 80 L 5 80 L 2 87 L 6 119 L 4 133 L -2 111 L -2 87 Z',R)
  p('M -12 73 L -24 86 L -15 89 L -22 94 L 4 139 Z M 11 73 L 22 86 L 15 89 L 21 94 L 4 139 Z',dark)
  if outfit=='lab':
   p('M -34 147 L 34 147 L 45 226 L 4 226 L 0 205 L -4 226 L -44 226 Z',top)
   l('M 3 140 L 3 212 M -31 180 L -13 180 L -13 197 L -31 197 Z M 14 180 L 31 180 L 31 197 L 14 197 Z',dark)
   l('M 17 109 L 29 109',B,3)
  else:l('M -28 150 L -12 148 M 14 148 L 29 150',dark,2)
  c(4,145,2,Y);c(4,158,2,Y)
 elif outfit in ('shirt','apron','cardigan'):
  p('M -11 73 L 0 80 L -9 94 L -21 77 Z M 11 73 L 0 80 L 9 94 L 21 77 Z',W)
  l('M 0 82 L 0 168',dark,1)
  for yy in range(99,164,15):c(2,yy,1.7,W)
  if outfit=='apron':
   l('M -22 80 L -18 111 M 22 80 L 18 111',D,6)
   p('M -24 100 L 24 100 L 39 215 L -39 215 Z',D)
   p('M -19 151 L 19 151 L 19 175 Q 0 184 -19 175 Z','475867')
  if outfit=='cardigan' and not age=='elder':
   l('M -15 78 L 4 129 L 17 78',Y,2.5)
   _box(g,-7,124,15,144,W,1);l('M -3 131 L 11 131 M -3 136 L 5 136',top,2)
 else:
  l('M -12 76 Q 0 87 12 76 M -30 163 Q 0 168 30 163',dark,4)
  if outfit=='stripe':
   for yy in range(98,158,12):l(f'M -32 {yy} L 32 {yy}',W,4)
  if outfit=='high':_box(g,-15,69,15,83,top,2)
 if age=='elder' and view=='front':
  for a in [-12,12]:l(f'M {a-9} 39 L {a+9} 39 Q {a+10} 51 {a} 51 Q {a-10} 51 {a-9} 39 Z',D,1.3)
  l('M -3 41 L 3 41 M -21 40 L -27 39 M 21 40 L 27 39',D)
 if outfit in ('tie','bow','vest','waist','polo','double','tux'):
  p('M -19 77 L 0 81 L -9 96 Z M 19 77 L 0 81 L 9 96 Z',W)
  if outfit in ('vest','waist','double','tux'):
   p('M -26 80 L -17 76 L 0 115 L 17 76 L 29 82 L 31 163 L 13 172 L 0 164 L -13 172 L -31 163 Z',B if outfit=='vest' else D)
   if outfit in ('double','tux'):
    p('M -16 75 L -29 90 L -19 91 L -24 95 L 7 131 Z M 16 75 L 29 90 L 19 91 L 24 95 L -3 122 Z','526479')
   for yy in [125,139,153]:
    for xx in ([-9,9] if outfit=='double' else [0]):c(xx,yy,2,Y)
  if outfit=='tie':p('M -6 82 L 6 82 L 3 91 L 8 145 L 0 156 L -8 145 L -3 91 Z',R)
  if outfit in ('bow','tux'):
   p('M -13 81 L 0 86 L 13 81 L 13 94 L 0 89 L -13 94 Z',Y)
   if outfit=='bow':p('M 0 85 L 12 114 L 4 110 L 0 91 L -6 116 L -12 114 Z',Y)
  if outfit=='polo':l('M 0 83 L 0 105',W,2);l('M 15 107 L 25 107',W,3)
 if outfit in ('coat','jacket','mandarin','qipao','hoodie'):
  if outfit=='coat':
   p('M -34 138 L 34 138 L 47 242 L -47 242 Z',top)
   l('M 0 90 L 0 240 M -29 178 L -13 170 M 29 178 L 13 170',dark,2)
   for yy in range(124,235,24):c(5,yy,2.6,D)
  elif outfit=='hoodie':
   p('M -27 82 Q -27 61 -10 74 L 0 82 L 11 74 Q 31 65 27 83 L 0 96 Z',dark)
   l('M -6 90 L -7 112 M 6 90 L 7 107',W,2)
   p('M -17 128 L 17 128 L 28 152 L -28 152 Z',dark)
  elif outfit=='jacket':
   l('M 0 81 L 0 166 M -25 147 L -13 132 M 25 147 L 13 132',W,2)
   _box(g,-3,86,3,98,Y,1)
  else:
   _box(g,-13,70,13,82,top,2)
   l('M -13 71 Q 0 76 13 71 M 0 74 L 0 88 C 0 100 24 94 31 113' if outfit=='qipao' else 'M -13 71 Q 0 76 13 71 M 0 74 L 0 161',Y,1.5)
   for a,b in ([(0,83),(7,95),(22,103)] if outfit=='qipao' else [(0,j) for j in range(88,161,17)]):
    l(f'M {a-5} {b} L {a+5} {b}',Y,2);c(a-5,b,2,Y)
 if outfit=='sailor':
  p('M -28 81 L -15 74 L 0 103 L 15 74 L 28 81 L 0 116 Z',B)
  l('M -22 80 L 0 110 L 22 80',W,2)
  p('M -5 106 L 5 106 L 2 112 L 6 132 L -5 132 L -2 112 Z',R)
 if outfit=='overalls':
  l('M -20 78 L -17 120 M 20 78 L 17 120',D,8)
  _box(g,-23,104,23,169,D,2);_box(g,-32,145,32,172,D,2)
  for a in [-17,17]:c(a,110,2,Y)
  l('M -12 121 L 12 121 L 12 135 L 0 140 L -12 135 Z',T,1.5)
 if outfit in ('dress','gown'):
  l('M -30 158 Q 0 163 30 158',Y,6)
  if outfit=='gown':
   p('M -25 80 Q 0 104 25 80 L 0 119 Z',skin)
   l('M -17 84 Q 0 108 17 84',W,2);c(0,97,3,Y)
 if extra=='cap':
  p('M -32 25 C -31 -11 29 -9 33 23 L 46 28 L -31 29 Z',B);l('M -3 24 L 42 28',D,3)
 if extra=='beret':
  p('M -35 24 C -51 7 -18 -9 5 -7 Q 37 -6 31 14 Z',R);l('M -10 -5 L -12 -11',R,4)
 if extra=='beanie':
  p('M -33 26 Q -36 -12 0 -11 Q 33 -12 33 26 Z',Y);c(0,-12,8,W);_box(g,-34,15,34,29,'C68937',4)
 if extra=='scarf':
  p('M -17 74 L 5 80 L -8 143 L -24 138 Z',R)
  l('M -20 128 L -7 132 M -21 133 L -8 137',Y,2)
  p('M -18 70 Q 0 80 18 70 L 23 85 Q 0 98 -24 84 Z',R)
 if extra=='backpack':l('M -24 80 Q -35 106 -25 132 M 24 80 Q 35 106 25 132',B,6)
 if extra=='lanyard':
  l('M -14 77 L 0 130 L 14 77',Y,2.6);_box(g,-12,125,12,145,W,2);l('M -7 132 L 7 132 M -7 138 L 2 138',B,2)
 if pose in ('cheer','hips','walk','shake'):
  for f in [-1,1]:
   q=_Local(o,*g.pt(0,0),s,f*flip);u,v,_=tools(q)
   if pose=='cheer':
    u('M 18 78 Q 46 67 65 10 L 83 17 Q 61 97 29 116 Z',top)
    v('M 62 18 L 79 25',dark,2)
    hand(Joint(g,74*f,13,.88,f,21),'wave',skin,top)
   elif pose=='hips':
    u('M 20 77 Q 40 78 72 124 Q 77 130 70 136 L 45 159 L 33 145 L 51 126 L 25 108 Z',top)
    v('M 25 108 L 51 126 L 33 145 M 40 139 L 51 152',dark)
    wrist(q,'M 45 156 L 37 166 Q 32 172 30 168 Q 26 169 26 165 Q 22 166 22 162 Q 17 161 21 156 L 27 150 L 23 144 C 22 140 26 139 29 142 L 34 145 Z',skin,top,6,-6)
    v('M 30 168 L 35 161 M 26 165 L 31 158 M 22 162 L 27 156',shade(skin,.76),.95)
   elif pose=='walk' or f==-1:
    u('M 20 78 Q 39 79 53 129 L 74 184 L 57 192 Q 39 159 30 135 L 22 108 Z',top)
    v('M 55 185 L 71 178',dark)
    hand(Joint(g,66*f,188,.95,-f,21),'down',skin,top)
   else:
    u('M 21 78 Q 40 78 53 133 Q 54 138 59 139 L 96 148 L 94 166 L 46 162 C 32 160 31 142 23 117 Z',top)
    v('M 88 147 L 86 165',dark,2)
    if flip==1:
     wrist(q,'M 94 150 Q 104 149 110 146 Q 115 145 125 154 Q 127 159 122 158 L 115 155 L 124 164 Q 126 169 121 169 Q 118 173 114 171 Q 111 174 106 170 L 94 164 Z',skin,top,-8,-1)
     v('M 115 155 L 111 155 M 121 169 L 115 163 M 114 171 L 109 166',shade(skin,.73),1)
    else:
     wrist(q,'M 94 150 L 109 147 L 125 154 Q 129 160 121 167 L 109 171 L 94 164 Z',skin,top,-8,-1)

  return
 if pose=='stand' and (extra in ('tote','cane') or outfit in ('tee','polo','gown','dress')):
  for f in (-1,1):
   q=_Local(o,*g.pt(0,0),s,f*flip);u,v,_=tools(q)
   if f==1 and extra=='cane':
    u('M 21 79 C 40 80 44 106 49 132 Q 50 141 55 149 L 69 176 L 51 186 Q 26 147 26 136 Z',top)
    v('M 59 191 Q 59 180 73 184 Q 82 184 82 195 L 82 362','805037',6)
    wrist(q,'M 68 175 Q 82 174 87 181 Q 90 188 85 192 Q 83 196 78 193 Q 74 196 70 192 L 67 187 Q 60 197 52 184 Z',skin,top,-4,-7)
    v('M 70 192 L 69 185 M 78 193 L 77 185 M 84 192 L 84 185',shade(skin,.75),1)
    continue
   if outfit!='gown' and extra!='cane':    # short sleeve: arm and hand are one piece, so no line crosses the wrist
    if extra=='tote' and f==1:u('M 49 112 L 47 196 L 33 196 L 31 112 Z',skin).name='裸臂'
    else:
     u('M 31 112 L 33 195 Q 32 201 29 207 L 28 212 C 28 216 31 216 32 213 L 35 208 L 34 222 C 34 225 37 226 38 224 C 38 228 42 228 43 225 Q 46 227 47 222 Q 50 223 50 218 L 49 208 L 47 195 L 49 112 Z',skin).name='裸臂手'
     v('M 38 224 L 38 215 M 43 225 L 43 216 M 47 222 L 47 215',shade(skin,.8),.85)
    u('M 19 78 C 40 80 49 98 50.5 125 L 28 128 L 26 100 Z',top)
    v('M 30 123 L 48 121',dark,2)
   else:u('M 26 83 Q 56 86 49 198 L 33 198 L 26 121 Z',skin).name='裸臂'
   if extra=='cane':
    u('M 22 78 Q 51 75 51 197 L 31 197 L 27 120 Z',top)
    v('M 30 120 L 31 195 M 31 188 L 49 188',dark)
   if extra=='tote' and f==1:
    v('M 22 232 Q 40 177 58 232',D,4)
    u('M 0 229 L 82 229 L 74 304 L 8 304 Z','D2A469')
    v('M 5 237 L 79 237',W,2)
   if extra=='tote' and f==1:grip(g,41,196,skin,None)
   elif outfit=='gown' or extra=='cane':hand(_Local(o,*g.pt(41*f,196),s,-f*flip),'down',skin,top if extra=='cane' else None)
  return
 if pose=='think':
  p('M 19 78 Q 49 81 53 134 Q 56 161 31 161 L -34 156 L -33 135 L 29 136 Q 19 104 19 78 Z',top)
  l('M -33 135 L 29 136 L 27 108',dark,1.6)
  p('M -20 80 Q -50 83 -52 132 Q -53 156 -36 156 L -24 118 Z',top)
  p('M -52 137 Q -52 157 -36 156 Q -27 155 -23 146 L -1 90 L -19 82 Z',top)
  l('M -1 90 L -23 146 Q -27 155 -36 156 Q -52 157 -52 137 L -19 82',dark,1.6)
  q=_Local(o,*g.pt(7,4),s,flip)
  p,l,c=tools(q)
  wrist(q,'M -24 77 Q -24 70 -26 64 L -30 55 Q -31 51 -28 51 L -28 47 Q -27 44 -24 46 Q -23 41 -20 44 L -17 48 L -16 45 C -15 42 -12 43 -12 47 L -10 58 Q -8 63 -4 65 Q -2 68 -7 72 L -11 81 Z',skin,top,-3,9)
  l('M -28 51 L -24 59 M -24 46 L -20 57 M -17 48 L -16 56',shade(skin,.74),.95)
  return
 if pose in ('read','tablet'):
  p('M -36 84 Q -57 98 -49 147 L -15 152 L 19 147 L 51 144 Q 54 91 24 81 L 21 120 L -25 120 Z',top)
  if pose=='tablet':
   _box(g,-42,99,42,153,'344454',5)
   _box(g,-39,102,39,150,'8297A2',4)
   c(-32,108,4,D);c(-32,108,1.7,T);c(0,126,5.5,'B6C6C9')
  else:
   # Book exterior faces viewer. Page edges appear above the boards.
   p('M -40 101 L -38 95 Q -18 94 1 106 Q 21 91 41 92 L 43 100 L 2 115 Z',W)
   l('M -37 98 Q -18 98 1 107 Q 22 95 40 95','DCCDAF',1)
   p('M -43 99 L -2 108 L 2 155 L -37 146 Z','375A80')
   p('M 4 108 L 45 96 L 39 145 L 4 155 Z','2B4666')
   p('M -2 108 L 5 108 L 5 155 Q 2 157 -1 155 Z','1F324C')
   l('M 0 115 L 3 115 M 1 148 L 3 148',Y,1.6)
   c(-17,119,4.5,'F5C372')
   p('M -35 125 L -25 114 L -11 135 L -33 130 Z','99C5BD')
   p('M -33 130 L -16 123 L -9 135 Z','5B9896')
   l('M -29 137 L -15 140','F5C372',1.5)
   p('M 12 143 L 20 141 L 20 145 L 12 147 Z',W)
  for f in [-1,1]:
   q=_Local(o,*g.pt(f*39,132),s,f*flip);u,v,_=tools(q)
   u('M 1 -8 Q 14 -13 16 0 Q 19 16 6 20 L -10 22 L -14 7 L 0 1 Z',top)
   v('M 1 -8 Q 8 -11 12 -7 M 6 20 L -10 22 L -14 7',dark,1.4)
   wrist(q,'M 8 14 Q 12 5 5 -4 L -6 -9 C -11 -11 -14 -7 -10 -5 L -4 -2 L -14 -4 C -19 -4 -19 1 -15 2 Q -18 6 -13 7 Q -15 10 -10 12 L -4 17 Z',skin,None,2,4)
   v('M -4 -2 L 0 0 M -15 2 L -5 4 M -13 7 L -4 9',shade(skin,.76),.9)

   u('M -8 16 L 9 11 L 8 18 L -6 20 Z',top)
   v('M -8 16 L 9 11',dark,1.4)
  return
 if pose in ('hold','notes'):
  p('M 19 84 C 42 77 44 109 54 131 L 63 145 L 78 126 Q 95 128 86 153 C 81 167 68 176 54 170 Q 40 164 23 130 Z',top)
  p('M 7 102 L 78 116 L 61 163 L -9 149 Z','98B4AD')
  p('M 11 105 L 74 117 L 59 158 L -4 147 Z',W)
  l('M 23 117 L 58 124 M 21 124 L 46 129 M 42 142 L 55 145','8AA2AA',2)
  p('M -35 84 Q -53 91 -49 144 Q -48 162 -30 158 L 17 145 L 12 126 L -23 133 C -20 113 -13 84 -35 84 Z',top)
  l('M -21 109 L -23 133 L 12 126 M 6 128 L 10 146',dark)
  p('M 78 126 Q 93 127 89 144 Q 86 157 75 163 L 66 153 L 76 143 Z',top)
  wrist(g,'M 80 130 Q 73 125 69 127 L 62 131 Q 56 133 60 136 Q 56 139 62 141 Q 59 144 66 145 L 79 143 Z',skin,top,5,1)
  l('M 60 136 L 68 134 M 62 141 L 69 139',shade(skin,.74),.9)
  if seated:
   l('M 36 143 L 21 113',D,2.8)
   p('M 34.8 143 L 37.2 142 L 38 147 Z',D)
   wrist(g,'M 12 128 Q 19 121 23 121 Q 26 121 32 126 C 36 130 32 133 29 130 L 25 128 L 29 136 Q 30 140 26 141 L 17 143 Z',skin,top,-8,1)
   l('M 25 128 L 22 127 M 28 136 L 24 135',shade(skin,.76),1)
  else:
   wrist(g,'M 12 128 L 22 120 C 27 117 30 120 26 124 L 24 126 L 35 128 Q 40 130 36 133 Q 38 137 33 138 Q 34 142 28 142 L 17 144 Z',skin,top,-8,1)
   l('M 36 133 L 26 132 M 33 138 L 25 137',shade(skin,.76),.9)

  return
 if seated:
  if pose=='listen':
   p('M 23 80 Q 45 81 44 140 L 70 151 L 64 166 L 29 162 L 19 119 Z',top)
   wrist(g,'M 66 152 Q 75 151 87 157 Q 94 162 89 165 Q 87 170 79 168 L 63 165 Z',skin,top,-4,0)
   l('M 86 164 L 79 161',shade(skin,.76),1)
  else:
   # Place the far arm above the lap with space below the elbow.
   p('M 18 78 C 37 80 43 99 57 117 Q 60 122 65 119 L 99 99 L 108 115 C 89 129 66 148 51 145 Q 41 143 35 132 L 18 101 Z',top)
   l('M 23 111 L 35 132 Q 41 143 51 145 C 66 148 89 129 108 115 M 93 103 L 102 119',dark,1.35)
   palm(103.6,107,'leftPalm',.87,1,-29)
  # The near forearm and hand follow the slope of the thigh.
  p('M -32 83 C -50 86 -50 119 -48 146 Q -47 164 -30 166 Q -5 170 29 170 L 31 153 L -22 143 Q -15 83 -32 83 Z',top)
  l('M -22 109 Q -21 127 -22 143 L 31 153 M 24 152 L 22 169 M -30 166 Q -5 170 29 170',dark,1.35)
  wrist(g,'M 31 155 Q 40 154 46 157 Q 52 159 61 166 C 64 169 61 171 58 170 Q 57 173 52 172 Q 49 175 44 173 L 29 168 Z',skin,top,-7,-1)
  l('M 58 170 L 49 165 M 52 172 L 44 168 M 42 159 Q 47 159 51 162',shade(skin,.76),.9)
  return
 elif pose=='cross':
  p('M 19 79 Q 50 80 53 130 Q 55 158 37 160 L 28 112 Z',top)
  p('M -19 79 Q -50 80 -53 130 Q -55 158 -37 160 L -28 112 Z',top)
  p('M 53 134 Q 57 160 34 162 L -34 146 L -30 124 L 38 134 Z',top)
  l('M 53 134 Q 57 160 34 162 L -12 151',dark,1.6)
  p('M -53 134 Q -57 161 -33 162 L 30 140 L 23 119 L -38 134 Z',top)
  l('M -53 134 Q -57 161 -33 162 L 30 140 M 23 119 L -38 134',dark,1.6)
  wrist(g,'M 23 120 Q 29 112 38 111 L 46 111 C 50 111 50 115 47 116 Q 53 117 50 121 Q 53 125 47 127 Q 47 131 41 132 L 30 140 Z',skin,top,-8,3)
  l('M 47 116 L 37 118 M 50 121 L 39 123 M 47 127 L 38 128',shade(skin,.76),.9)
  return
 else:
  p('M -30 81 C -52 85 -53 123 -51 151 L -49 197 L -31 197 L -29 136 Q -15 83 -30 81 Z',top)
  l('M -27 114 L -31 194 M -48 188 L -31 188',dark)
  palm(-40,198,'down',.93)
 if pose=='stand':
  p('M 19 78 C 43 80 52 106 51 149 L 49 197 L 31 197 L 27 110 Z',top)
  l('M 29 112 L 31 194 M 31 188 L 48 188',dark)
  palm(40,198,'down',.93,-1)
 elif pose in ('wave','raise'):
  if pose=='wave':
   p('M 19 79 Q 39 80 57 122 Q 60 128 62 122 L 78 82 L 96 87 Q 79 163 59 156 Q 44 154 23 114 Z',top)
   l('M 62 122 L 57 134 M 75 90 L 94 95',dark)
   palm(87,84,'wave',.92,1,15)
  else:
   p('M 19 78 C 49 81 50 64 52 45 L 56 -2 L 74 0 C 76 86 64 111 29 114 Z',top)
   palm(65,-1,'wave',.92,1,5)
   l('M 56 7 L 74 8',dark)
 elif pose in ('give','receive','mail'):
  p('M 20 79 C 38 81 44 113 53 138 Q 55 142 61 142 L 104 146 L 104 164 C 87 166 57 167 43 164 Q 35 162 31 150 L 20 111 Z',top)
  l('M 25 127 L 31 150 Q 35 162 43 164 C 57 167 87 166 104 164 M 97 146 L 97 164',dark)
  if pose=='mail':
   wrist(g,'M 104 148 Q 107 148 111 143 L 122 134 C 127 131 130 135 126 139 L 119 146 L 129 146 C 134 146 134 151 130 152 Q 133 156 128 157 Q 129 161 123 161 Q 121 165 114 164 L 104 162 Z',skin,top,-8,0)
   l('M 119 146 L 114 148 M 130 152 L 120 152 M 128 157 L 119 157 M 123 161 L 117 161',shade(skin,.74),.9)
  else:palm(105,155,'take',1,1,1)

 elif pose in ('call','coffee','bag'):
  if pose=='bag':
   p('M 19 78 Q 53 81 50 191 L 31 191 L 27 110 Z',top)
   l('M 29 112 L 31 190 M 31 182 L 49 182',dark)
   l('M 25 222 L 25 210 Q 25 205 30 205 L 52 205 Q 57 205 57 210 L 57 222',D,5)
   _box(g,-2,217,85,275,'95503A',5)
   _box(g,-2,217,85,241,'BE7048',4)
   for a in [12,64]:_box(g,a,236,a+7,247,Y,1)
   grip(g,41,190,skin,top)

  elif pose=='call':
   p('M 17 78 Q 42 80 64 126 Q 68 145 49 143 Q 35 141 23 109 Z',top)
   p('M 30 74 L 45 66 L 65 127 Q 70 144 53 144 Q 47 144 45 135 Z',top)
   l('M 30 74 L 45 135 Q 47 144 53 144 Q 70 144 65 127 M 32 81 L 47 73',dark)
   q=_Local(o,*g.pt(9,2),s,flip)
   p,l,c=tools(q)
   _box(q,17,26,33,63,D,3);c(21,31,2,T)
   wrist(q,'M 22 72 L 18 61 Q 14 56 15 50 Q 16 47 19 50 L 21 54 L 20 39 C 20 35 24 35 24 39 L 26 48 L 26 38 C 26 34 30 35 30 38 L 31 48 L 32 42 C 33 39 36 40 36 43 L 36 50 C 37 46 40 47 40 51 Q 40 60 35 65 Z',skin,top,3,8)
   l('M 21 54 L 22 57 M 25 45 L 26 51 M 31 44 L 31 51 M 36 49 L 36 54',shade(skin,.76),.9)

  else:
   p('M 19 79 Q 40 79 52 128 L 73 110 L 87 124 Q 67 149 53 153 Q 36 159 30 139 L 23 116 Z',top)
   l('M 25 122 L 30 139 Q 36 159 53 153 Q 67 149 87 124 M 68 115 L 82 129',dark)
   p('M 79 114 L 72 80 L 105 80 L 99 114 Z',W)
   _box(g,69,78,106,84,D,2);_box(g,73,91,102,108,'CA8751',1)
   wrist(g,'M 72 111 L 72 108 C 71 105 67 99 72 93 Q 75 89 78 92 L 76 97 L 91 95 C 96 95 96 100 92 101 Q 98 103 93 106 Q 96 109 91 111 Q 92 115 85 116 L 85 123 Z',skin,top,-5,6)
   l('M 92 101 L 80 102 M 93 106 L 81 107 M 91 111 L 82 112',shade(skin,.76),.85)

 else:
  if pose=='point':
   p('M 19 79 C 37 80 44 112 56 124 L 102 104 L 108 121 Q 56 153 43 145 Q 31 140 20 108 Z',top)
   l('M 20 108 Q 31 140 43 145 Q 56 153 108 121 M 95 107 L 102 125',dark,1.4)
   palm(106,112,'point',.9,1,-17)
  else:
   p('M 19 79 Q 37 81 55 123 Q 57 127 62 124 L 100 104 L 108 121 Q 56 156 44 148 Q 30 140 19 110 Z',top)
   l('M 19 110 Q 30 140 44 148 Q 56 156 108 121 M 94 107 L 102 125',dark,1.4)
   palm(103.6,112.8,'thumb' if pose=='thumb' else 'leftPalm',.9,1,-24)

def chair(pg,x,b,s,f):
 p,l,c=tools(_Local(pg.object('座椅'),x,b,s,f))
 l('M -48 -96 L -62 -3 M 24 -96 L 29 -3',D,6)
 p('M -76 -194 Q -76 -205 -64 -205 L -48 -205 L -34 -111 L 59 -111 Q 69 -99 57 -91 L -55 -91 Q -65 -91 -66 -111 Z','92A99C')

def build(destination):
 d=CurveDeck(palette='pine')
 add_faces(d)
 def page(title,pal='pine'):
  d.colors=colours(palette=pal)
  pg=d.page();pg.title(title,y=36,w=700)
  return pg
 def label(x,name,y=646):pg.text(x-123,y,246,48,name,align='center')
 pg=page('站姿比例')
 for i,(x,leg,name) in enumerate([(238,-34,'約五頭身'),(645,0,'約五頭半'),(1052,38,'約六頭身')]):
  figure(pg.object(name),x,612,1.2,'stand','knit','bob','front',0,G,leg=leg)
  label(x,name)
 pg=page('站姿與坐姿')
 for i,(x,pose,name) in enumerate([(196,'stand','正面站姿'),(488,'cross','雙手抱胸'),(754,'talk','坐姿交談'),(1138,'notes','坐姿筆記')]):
  if i>1:chair(pg,x,603,1.22,1 if i==2 else -1)
  figure(pg.object(name),x,603,1.22,pose,['shirt','knit','blazer','knit'][i],['short','bun','bob','curly'][i],['front','A','M','B'][i],i%3,[B,R,G,B][i],-1 if i==3 else 1)
  label(x,name)
 pg=page('手勢細節')
 for i,(kind,name) in enumerate(zip(['open','point','thumb','wave','take','down'],['攤手說明','指向','比讚','揮手','接取','自然垂手'])):
  x=240+i%3*426;y=227+285*(i//3);s=2.75 if i==3 else 3.25
  g=_Local(pg.object(name),x+(0 if i in (3,5) else 5),y+(14 if i==3 else -62 if i==5 else 0),s)
  p,l,c=tools(g);col=[G,R,B][i%3]
  g.sample=True
  if i==3:p('M -12 0 L 12 0 L 14 15 L -14 15 Z',col)
  elif i==5:p('M -13 -19 L 13 -19 L 10 0 L -10 0 Z',col)
  else:p('M -36 -14 L 0 -10 L 0 11 L -36 14 Z',col)
  hand(g,kind,skins[i%3],col);label(x,name,y+94)
 pg=page('動作與視線')
 for i,(pose,name) in enumerate(zip(['wave','explain','point','thumb','hold','think'],['揮手','說明','指向','比讚','手拿文件','托腮思考'])):
  x=224+i%3*428;y=364+323*(i//3)
  figure(pg.object(name),x-22,y,.68,pose,'knit',['bun','side','bob','short','curly','ponytail'][i],['front','A','M','A','B','A'][i],i%3,[R,G,B][i%3],face=['grin','smile','smile','laugh','calm','think'][i])
  label(x,name,y+4)
 for j in range(2):
  pg=page(['日常服裝','工作服裝'][j])
  for i,x in enumerate([165,493,814,1140]):
   name,outfit,lower,h,top=[('條紋衫與寬褲','stripe','wide','bob',B),('針織衫','knit','pants','curly',R),('高領百褶洋裝','high','pleats','bun',G),('襯衫與長褲','shirt','pants','side','708E98'),('西裝與領帶','suit','pants','short',B),('西裝與窄裙','blazer','skirt','ponytail',G),('工作圍裙','apron','pants','long',R),('實驗袍','lab','pants','side','BBD0CF')][4*j+i]
   figure(pg.object(name),x,610,1.24,'stand',outfit,h,'A' if i%2 else 'front',i%3,top,lower=lower)
   label(x,name)
 pg=page('一對一面談')
 for i,f in enumerate([1,-1]):
  x=667-f*284
  chair(pg,x,660,1.5,f)
  figure(pg.object(['受訪者','訪談者'][i]),x,660,1.5,['talk','notes'][i],['blazer','knit'][i],['long','curly'][i],'M',i,[G,R][i],f)
 props.desk(pg.object('小桌'),667,660,1.12,143,124,'D1A275')
 plant(pg.object('盆栽'),667,518,.55,pot=R)
 pg=page('上台簡報','indigo')
 g=_Local(pg.object('投影幕'),553,476,1)
 p,l,c=tools(g)
 _box(g,-247,-320,247,0,'FFFFFF',1)
 _box(g,-254,-330,254,-313,D,3);_box(g,-249,-8,249,0,D,2)
 for i,h in enumerate([88,156,117,212]):
  _box(g,-178+i*97,-55-h,-120+i*97,-55,[T,T,T,B][i],1)
 l('M -205 -54 L 206 -54',D,3)
 figure(pg.object('講者'),923,656,1.32,'point','blazer','bun','M',2,R,-1,'smile')
 for i,(x,col,hair,skin) in enumerate(zip([303,498,693],[B,D,R],['35252C','694032','28202A'],skins)):
  g=_Local(pg.object('聽眾'+str(i+1)),x,688,1.43)
  p,l,c=tools(g)
  p('M -13 -84 L 13 -84 L 15 -54 L -15 -54 Z',skin)
  p('M -59 0 Q -61 -55 -16 -62 Q 0 -50 16 -62 Q 60 -55 59 0 Z',col)
  l('M -19 -61 Q 0 -47 19 -61',shade(col,.73),4)
  for a in (-28,28):c(a,-91,6,skin)
  p('M -25 -78 C -46 -143 44 -143 25 -78 Q 20 -64 0 -65 Q -20 -64 -25 -78 Z',hair)
  if i==0:c(-9,-124,16,hair);l('M -19 -115 Q -10 -119 2 -116',Y,3)
  if i==1:
   for a,t in [(-23,-104),(-14,-116),(1,-119),(15,-115),(24,-103)]:c(a,t,11,hair)
  if i==2:p('M -28 -104 Q -35 -57 -39 -45 Q -6 -32 37 -46 L 27 -104 Z',hair)
  p('M -62 0 L -62 -23 Q -62 -35 -49 -35 L 49 -35 Q 62 -35 62 -23 L 62 0 Z','232F49')
 pg=page('櫃台服務','teal')
 figure(pg.object('服務人員'),522,665,1.33,'receive','cardigan','ponytail','M',0,'155A62')
 props.desk(pg.object('服務櫃台'),425,665,1,540,248,'BC9977','245A61')
 props.monitor(pg.object('螢幕'),302,414,1.54,bar='155A62')
 figure(pg.object('洽公者'),915,665,1.33,'give','shirt','side','M',1,R,-1)
 g=_Local(pg.object('申請文件'),720,385,1)
 p,l,c=tools(g)
 p('M -52 -7 L 32 -7 L 50 0 L -38 0 Z','ACBBB7')
 p('M -52 -7 L -43 -49 L 49 -49 L 38 -7 Z',W)
 l('M -38 -38 L 4 -38 M -40 -27 L 28 -27 M -42 -17 L 16 -17','8EA6A3',3)
 props.clock(pg.object('時鐘'),710,247,1.38,hand=R)
 plant(pg.object('盆栽'),1148,665,1.27,pot='AC6044')
 pg=page('開會討論','cobalt')
 for i,(x,pose,h,view,col,f) in enumerate([(330,'explain','bob','B',B,1),(666,'think','side','A',R,-1),(995,'hold','bun','B',G,-1)]):
  figure(pg.object(['發言者','與會者','紀錄者'][i]),x,684,1.36,pose,['blazer','knit','shirt'][i],h,view,i,col,f,'think' if i==1 else 'smile')
 props.desk(pg.object('會議桌'),666,684,1,1030,192,'B6875D','A4B7C7')
 props.laptop(pg.object('筆電'),535,489,1.55)
 props.papers(pg.object('文件'),836,489,1.35)
 cup(pg.object('茶杯'),1073,489,1.27,body=B)
 pg=page('課堂')
 props.whiteboard(pg.object('白板'),505,568,1.78,main=G,accent=R)
 figure(pg.object('老師'),872,632,1.32,'point','blazer','parted','M',0,G,-1)
 for i,(x,col) in enumerate([(368,R),(712,B)]):
  g=_Local(pg.object('舉手的學生' if not i else '聽課的學生'),x,697,1.27)
  p,l,c=tools(g)
  p('M -59 0 Q -65 -90 -37 -106 Q -4 -122 35 -107 Q 62 -97 58 0 Z',col)
  p('M -14 -133 L 13 -133 L 14 -109 Q 0 -95 -14 -109 Z',skins[i])
  for a in (-32,32):c(a,-144,7,skins[i])
  p('M -31 -134 C -53 -196 49 -201 33 -135 Q 29 -118 0 -118 Q -26 -118 -31 -134 Z',['3C2A29','242330'][i])
  if not i:
   p('M -34 -105 Q -68 -116 -88 -171 L -106 -163 Q -98 -93 -46 -67 Z',col)
   hand(Joint(g,-97,-167,.93,-1,23),'wave',skins[i],col)
   for a in (-28,28):
    p(f'M {a-8} -152 L {a-7} -136 Q {a-12} -128 {a-7} -122 Q {a-11} -114 {a-6} -109 Q {a-10} -101 {a-5} -97 Q {a-8} -89 {a} -86 Q {a+8} -89 {a+5} -97 Q {a+10} -101 {a+6} -109 Q {a+11} -114 {a+7} -122 Q {a+12} -128 {a+7} -136 L {a+8} -152 Z','3C2A29')
    for y in (-122,-109,-97):l(f'M {a-5} {y-4} L {a} {y} L {a+5} {y-4}','6C4A47',1.4)
    l(f'M {a-4} -85 L {a+5} -85',Y,4)
  else:
   for a,t in [(-25,-159),(-15,-175),(0,-177),(18,-172),(29,-158)]:c(a,t,12,'242330')
  p,l,c=tools(_Local(pg.object('椅背'+str(i+1)),x,697,1.27))
  p('M -74 0 L -74 -47 Q -74 -58 -62 -58 L 62 -58 Q 74 -58 74 -47 L 74 0 Z','B3855F')
  l('M -54 -39 L 54 -39','906746',3)
 pg=page('托腮與抱胸')
 for x,pose,name,h,col in [(370,'think','托腮思考','ponytail',B),(960,'cross','雙手抱胸','bun',R)]:
  figure(pg.object(name),x,609,2.65,pose,'knit',h,'A',0,col,face='think' if pose=='think' else 'smile',bust=True)
  label(x,name)
 pg=page('日常動作')
 for i,(pose,name) in enumerate(zip(['call','read','coffee','bag'],['接電話','翻閱書本','拿外帶杯','提公事包'])):
  x=[167,478,794,1090][i]
  figure(pg.object(name),x,615,1.27,pose,['knit','knit','shirt','blazer'][i],['side','bob','ponytail','short'][i],['A','front','B','A'][i],i%3,[G,R,B,'507780'][i],face='calm' if i==1 else 'smile')
  label(x,name)
 pg=page('辦公與生活道具')
 for i,(fn,name,s) in enumerate(zip([props.laptop,props.monitor,props.phone,props.clock,props.papers,cup,plant,props.desk],['筆記型電腦','桌上螢幕','手機','掛鐘','文件','馬克杯','盆栽','書桌'],[1.95,1.23,2.45,2,2.1,2.2,1.02,.86])):
  x=180+i%4*323;y=265+i//4*305
  fn(pg.object(name),x,y,s);label(x,name,y+38)
 pg=page('午間閱讀')
 g=_Local(pg.object('書架'),401,356,1)
 p,l,c=tools(g)
 _box(g,-133,-10,133,4,'AE805A',2)
 for j,h in enumerate([81,103,94,109,65,86]):
  a=-111+j*24;_box(g,a,-10-h,a+23,-10,[B,T,R,Y,G,B][j],2)
  l(f'M {a+4} -26 L {a+19} -26 M {a+5} {-h} L {a+18} {-h}',W,3)
 plant(pg.object('小盆栽'),478,346,.67,pot=R)
 figure(pg.object('讀者'),669,614,2.45,'read','knit','bun','front',0,G,face='calm',bust=True)
 props.desk(pg.object('長桌'),670,674,1,918,104,'BB916A','A6BBAE')
 cup(pg.object('熱茶'),941,568,1.65,body=R)
 props.clock(pg.object('壁鐘'),975,295,1.65,hand=R)
 for title,items in [
 ('週末穿搭',[('T 恤與短褲','tee','shorts','short',R,'cap'),('帽 T 與寬褲','hoodie','wide','bob',G,''),('吊帶褲','overalls','pants','side',Y,'backpack'),('洋裝','dress','dress','wavy',B,'tote')]),
 ('秋冬穿搭',[('條紋衫','stripe','wide','bob',B,'beret'),('夾克','jacket','pants','short',G,'beanie'),('長大衣','coat','pants','side','BF9463','scarf'),('高領與長裙','high','long','perm',R,'')]),
 ('校園穿搭',[('水手服','sailor','pleats','long','C3D6DD',''),('Polo 衫','polo','pants','short',G,'lanyard'),('針織背心','vest','pants','side','A0BEBE',''),('開襟衫','cardigan','pleats','braids',R,'')]),
 ('商務正裝',[('襯衫與領帶','tie','pants','short','B9D2D9',''),('雙排扣西裝','double','pants','side',D,''),('西裝背心','waist','pants','curly','B8D0D3',''),('蝴蝶結襯衫','bow','skirt','wavy',R,'')]),
 ('典禮服裝',[('禮服西裝','tux','pants','side',D,''),('立領外套','mandarin','pants','short',G,''),('旗袍','qipao','qipao','bun','953A45',''),('晚禮服','gown','gown','wavy',B,'')]),
 ('裙裝搭配',[('襯衫與短裙','shirt','mini','ponytail',G,''),('高領與百褶裙','high','pleats','bob',B,''),('西裝與窄裙','blazer','skirt','bun',R,''),('針織衫與長裙','knit','long','perm','AC7242','')])]:
  pg=page(title)
  for i,(name,out,lo,h,col,ex) in enumerate(items):
   x=169+i*329
   figure(pg.object(name),x,613,1.25,'stand',out,h,'front' if i%2==0 else 'A',[0,1,2,0][i],col,lower=lo,extra=ex)
   label(x,name)
 pg=page('肢體動作')
 for i,(pose,name) in enumerate(zip(['raise','cheer','hips','walk'],['舉手','歡呼','雙手插腰','步行'])):
  x=154+332*i
  figure(pg.object(name),x,610,1.16,pose,'knit',['bob','short','wavy','side'][i],['A','front','front','M'][i],i%3,[G,R,B,G][i],face='laugh' if i==1 else 'smile')
  label(x,name)
 pg=page('握手與交接')
 g=_Local(pg.object('信封'),990,363,1)
 _box(g,-49,-27,49,23,'E2B980',2)
 g.path('M -48 22 L -10 -4 M 48 22 L 10 -4',line='C59961',line_width=1.3)
 g.path('M -48 -26 L 0 3 L 48 -26',line='A67943',line_width=1.8)
 for i in [1,0,2,3]:
  f=[1,-1][i%2];x=[335,990][i//2]-f*[111,158][i//2]*1.12
  figure(pg.object(['握手左','握手右','遞交者','接收者'][i]),x,611,1.12,['shake','shake','mail','mail'][i],'blazer',['side','bun','bob','short'][i],'M',i%3,[B,R,G,B][i],f)

 label(335,'握手');label(990,'遞交信封')
 pg=page('年齡層')
 for i,(age,h,action,out,ex) in enumerate([('child','short','wave','knit',''),('child','braids','cheer','knit',''),('adult','side','stand','shirt',''),('adult','long','hold','blazer',''),('elder','short','stand','cardigan','cane'),('elder','perm','wave','mandarin','')]):
  x=[118,307,545,728,979,1178][i]
  figure(pg.object(['孩童','成人','長者'][i//2]+str(i%2+1)),x,610,[.85,1.18,1.11][i//2],action,out,h,'front',i%3,[B,R,G,R,B,G][i],leg=-50 if i<2 else 0,age=age,extra=ex,lower='dress' if i==1 else 'skirt' if i==3 else 'pants')
 for x,n in zip([215,640,1080],['孩童','成人','長者']):label(x,n)
 pg=page('教室與接待區')
 props.whiteboard(pg.object('白板'),345,580,1.35,main=G,accent=R)
 props.desk(pg.object('櫃台'),982,580,1,442,216,'BC9977','245A61')
 props.monitor(pg.object('櫃台螢幕'),892,362,1.45)
 plant(pg.object('桌上盆栽'),1100,362,.85,pot=R)
 label(345,'白板');label(982,'接待櫃台')
 pg=page('現場換書')
 for i in range(19):
  x=105+i*62
  q=_Local(pg.object('彩旗'+str(i)),x,121+42*(1-((i-9)/9)**2),1)
  q.path('M -24 0 L 24 0 L 0 31 Z',[G,Y,R,B][i%4])
 figure(pg.object('帶書的讀者'),361,674,1.24,'give','knit','ponytail','M',0,R)
 figure(pg.object('換書志工'),792,674,1.24,'receive','apron','side','M',2,G,-1)
 props.desk(pg.object('交換桌'),778,674,1,545,235,'BB8961','94B3A2')
 def book(x,y,col):
  g=_Local(pg.object('精裝書'),x,y,1)
  _box(g,-60,-24,60,0,col,4);_box(g,-56,-20,60,-4,W,2)
  g.path('M -43 -12 L 49 -12',line='D0BDA1',line_width=1.5)
 book(577,405,B)
 for i,col in enumerate([R,G,Y]):book(953+i%2*10,437-i*24,col)
 plant(pg.object('盆栽'),1160,674,1.1,pot=R)
 pg=page('成果回顧會議','cobalt')
 g=_Local(pg.object('成果圖表'),665,134,1)
 _box(g,-229,0,229,272,'FFFFFF',3)
 for i,h in enumerate([68,109,87,141,175]):
  _box(g,-175+i*78,232-h,-133+i*78,232,T if i<4 else G,1)
 g.path('M -190 233 L 190 233',line=D,line_width=3)
 g.path('M -155 139 L -77 91 L 1 114 L 79 62 L 157 31',line=R,line_width=4)
 for x,y in [(-155,139),(-77,91),(1,114),(79,62),(157,31)]:g.disc(x,y,6,R)
 for i,f in enumerate([1,-1]):
  x=665-363*f
  chair(pg,x,678,1.43,f)
  figure(pg.object(['報告者','紀錄者'][i]),x,678,1.43,['talk','notes'][i],'knit',['wavy','short'][i],'M',i,[R,B][i],f)
 props.desk(pg.object('會議桌'),665,678,1,510,168,'BC916F','98ADBA')
 props.laptop(pg.object('筆電'),633,509,1.31)
 cup(pg.object('馬克杯'),795,509,1.05,body=G)
 d.save(destination)
if __name__=='__main__':build(sys.argv[1])
