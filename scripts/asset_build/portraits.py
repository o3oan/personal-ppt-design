"""Editable portrait library. Set PYTHONPATH to personal-ppt-design/scripts.
portrait(page.object('人物'), x, y, scale, view='M', hairdo='long', face='smile')
The origin is the centre of the hairline canvas at the crown. Use flip=-1 to mirror.
"""
from flat_curves import CurveDeck,_Local,HAIRS,FACES
import sys
VIEWS=('front','A','B','M')
def portrait(o,x,y,s,view='M',hairdo='long',face='smile',tone=0,flip=1,opening=1,contour=0):
 global _round
 _round=contour==5
 if hairdo not in HAIRS or face not in FACES or flip not in (-1,1):raise ValueError('Unsupported portrait option')
 v=VIEWS.index(view)
 angle=[0,1,1,2][v]
 version=[1,1,2,2][v]
 style=tone
 curve=True
 g=_Local(o,x,y,s,flip)
 p,c=g.path,g.disc
 skin,shadow,rose,hair,shine,coat=[
 ('F5BE97','DE8D6B','EF987D','35252C','6C4140','226452'),
 ('BF7854','9E523F','B65E48','242330','484050','98492E'),
 ('F6CEAC','DF9D79','F1AA8A','603632','96564B','344E73')][style]
 ink='30212A';lip='793B37' if style!=1 else '55262C'
 def l(d,col=ink,w=2):p(d,line=col,line_width=w*s)
 def oval(a,b,rx,ry,col):return o.oval(*g.pt(a-rx*flip,b-ry),2*rx*s,2*ry*s,col)
 a=angle

 import re
 h=hairdo
 if a==0 and h in ('short','side'):
  wide=1.12 if globals().get('_round') else 1.07
  plain=p
  def p(d,*args,**kw):
   if args and args[0]==hair:d=re.sub(r'(-?[0-9.]+) (-?[0-9.]+)',lambda m:f'{float(m[1])*wide:.1f} {m[2]}',d)
   return plain(d,*args,**kw)
 if h=='long':
  p(['M -62 55 C -66 115 -66 135 -79 166 Q -8 189 79 166 Q 66 137 62 55 Z','M -69 59 Q -70 143 -88 158 Q -28 187 65 157 Q 52 136 56 63 Z','M -73 67 Q -74 140 -93 156 Q -43 181 37 154 L 23 65 Z'][a],hair)

 if h in ('bob','mei','parted','long_bangs'):
  left=[-67,-71,-75][a];right=[67,61,30][a];bottom=161 if h=="long_bangs" else 149 if h=="parted" else 122
  p(f'M {left+10} 47 C {left-1} 62 {left+8} {bottom-21} {left-3} {bottom-6} Q {left+14} {bottom+8} {right} {bottom-2} Q {right-5} 95 {right-4} 55 Q 0 5 {left+10} 47 Z',hair)
 if h=='ponytail':
  p('M -45 33 C -112 9 -75 110 -102 134 Q -56 135 -55 75 L -33 49 Z',hair)
  l('M -62 33 L -64 53','CA8640',6)
 if h=='braids':
  for b in ([-56,56] if not a else [-57,47] if a==1 else [-50,-30]):
   l(f'M {b} 79 L {b} 146',hair,13)
   for i in range(6):
    oval(b+(-1)**i*2,93+i*11,10-i*.6,9,hair)
    l(f'M {b-4} {91+i*11} L {b+3} {94+i*11}',shine,1.4)
   c(b,159,8,hair);l(f'M {b-6} 151 L {b+5} 151','CF8743',5)
 if h=='wavy':
  p('M -65 54 C -64 82 -86 88 -75 114 C -67 133 -67 144 -87 148 Q -78 160 -59 154 Q -63 162 -72 164 Q -47 176 -23 155 L 4 128 L 0 36 Z',hair)
  p(['M 61 44 C 72 70 60 76 75 102 C 89 128 59 135 85 155 Q 74 160 62 154 Q 65 162 71 163 Q 44 172 19 151 L 0 62 Z','M 61 44 C 75 86 52 92 68 117 Q 80 135 62 148 Q 58 157 69 162 Q 39 172 16 151 L 0 61 Z','M -54 51 Q -75 91 -47 125 Q -36 142 -51 154 Q -21 167 -12 139 L -8 76 Z'][a],hair)
  l('M -59 80 C -82 113 -44 118 -61 142',shine,2)
  if a==0:l('M 61 90 C 81 119 51 125 65 145',shine,2)
 if h=='bun':
  bx=[-12,-43,-64][a];c(bx,9,28,hair)
  l(f'M {bx-18} 6 Q {bx-15} -7 {bx-2} -10',shine,2.4)
  l(f'M {bx-20} 20 Q {bx} 11 {bx+20} 16','C38942',5)
 p('M -21 107 L 21 107 L 22 149 L 45 158 L 0 194 L -45 158 L -22 149 Z',skin)
 if a==2 and curve:
  p('M -21 102 L 21 115 L 22 136 Q -7 130 -21 108 Z',shadow)
 else:p(['M -21 116 L 21 116 L 22 141 Q 0 153 -22 137 Z','M -21 116 L 21 116 L 22 145 Q -9 144 -21 127 Z','M -21 107 L 21 115 L 22 138 Q -7 132 -21 109 Z' if version else 'M -21 111 L 21 115 L 22 145 Q -7 137 -21 112 Z'][a],shadow)
 p('M -100 209 Q -96 166 -46 155 L -23 146 Q 0 171 23 146 L 48 155 Q 96 166 100 209 Z',coat)
 if style==1:l('M -29 151 Q 0 179 29 151','713728',5)
 else:
  p('M -23 146 L 0 159 L -16 180 L -41 153 Z M 23 146 L 0 159 L 16 180 L 41 153 Z','FFFDF1')
  c(0,190,3,'F3D295')

 if a==2:
  if face=='surprise' and opening:
   edge='M -57 61 C -57 -4 45 -4 52 51 C 53 61 47 67 48 74 C 49 81 55 84 55 87 Q 55 91 46 92 '
   if opening==1:
    edge+='C 44 96 46 98 45.5 101 Q 45.2 102.6 43 103 C 41.2 104.8 40 110 41 112 C 42.2 113 42.5 114 41.8 116 C 39 124 33 131 24 131 '
   else:
    edge+='C 44 97 47 100 45 103 C 37 103 36 110 41 112 Q 43 113 41 116 C 38 124 32 130 24 130 '
   p(edge+'C 9 130 -10 117 -21 104 L -50 89 Z',skin)
  else:
   p('M -57 61 C -57 -4 45 -4 52 51 C 53 61 47 67 48 74 C 49 81 55 84 55 87 Q 55 91 46 92 C 44 96 46 101 45 105 Q 45 106 43 107 C 42 117 35 128 26 128 C 10 128 -10 117 -21 104 L -50 89 Z',skin)
 elif a==1 and version:
  p(['','M -54 64 C -54 -4 58 -3 58 62 Q 55 73 58 83 C 62 105 39 136 19 136 Q -5 136 -39 96 Z','M -54 64 C -54 -4 58 -3 58 62 Q 54 74 58 85 C 61 108 41 134 23 134 Q -7 134 -35 96 Z'][version],skin)
 elif a==0:
  a,b,c1,e=[(53,51,21,138),(56,55,32,133),(51,47,20,143),(54,54,40,136),(51,46,11,140),(58,60,34,140)][contour]
  p(f'M -56 66 C -56 -5 56 -5 56 66 L {a} 92 C {b} 117 {c1} {e} 0 {e} C {-c1} {e} {-b} 117 {-a} 92 Z',skin)
  a=0

 if h=='wavy':
  p(['M -55 83 C -89 30 -43 -17 9 5 C 42 -5 79 24 62 79 L 49 83 C 52 53 23 53 11 27 C -3 53 -42 42 -49 81 Z','M -42 94 C -94 43 -46 -19 25 5 Q 66 3 63 63 Q 48 54 35 30 C 15 57 -25 38 -32 84 Z','M -26 119 C -103 80 -72 -9 -6 1 Q 41 -4 56 46 Q 36 44 21 28 C 14 54 -7 45 -10 80 Z'][a],hair)
  l(['M 5 16 C -15 38 -39 23 -55 57','M 21 18 C 1 41 -37 23 -52 59','M 11 18 C -8 43 -40 31 -50 65'][a],shine,2.3)
 elif h=='perm':
  p(['M -54 84 Q -70 75 -65 57 C -77 39 -63 21 -52 20 Q -48 2 -26 4 Q -6 -11 13 1 Q 40 -4 48 15 Q 71 20 64 43 Q 74 56 55 80 L 48 77 Q 51 60 39 51 Q 27 51 21 37 Q 15 51 -6 49 Q 2 45 2 39 Q -13 56 -33 50 Q -48 54 -47 81 Z','M -42 97 Q -71 87 -67 62 Q -81 37 -59 26 Q -56 4 -33 5 Q -13 -11 6 0 Q 34 -5 42 12 Q 67 14 61 35 Q 71 48 60 59 Q 49 58 42 40 Q 27 54 10 46 Q 17 44 18 39 Q 1 55 -15 49 Q -30 54 -31 83 Z','M -24 116 Q -50 117 -55 98 Q -77 91 -71 71 Q -85 50 -65 33 Q -66 10 -43 9 Q -26 -9 -6 0 Q 17 -8 29 8 Q 52 5 54 24 Q 69 35 55 52 Q 40 53 33 39 Q 28 52 10 50 Q 17 47 17 41 Q -3 48 -7 82 Z'][a],hair)
  l(['M -55 40 Q -53 23 -34 24 Q -28 9 -10 13 M 5 28 Q 20 26 20 14','M -55 43 Q -51 26 -33 26 Q -25 11 -10 14 M 13 29 Q 29 26 30 15','M -57 49 Q -55 32 -38 30 Q -34 13 -15 16 M 8 29 Q 22 26 24 15'][a],shine,2)
 elif h=='curly':
  shift=[0,-4,-10][a]
  for xx,yy,r in [(-50,51,19),(-43,32,20),(-26,20,22),(-4,17,20),(18,19,22),(39,29,19),(51,43,15),(-21,38,18),(5,36,16),(28,36,17)]:
   c(xx+shift,yy,r,hair)
  p(['M -62 50 L -42 43 L -49 88 L -60 79 Z M 42 44 L 60 45 L 55 85 L 50 79 Z','M -69 48 L -27 39 L -34 86 L -47 103 Q -67 89 -69 48 Z','M -77 44 L 0 34 L -10 81 L -30 111 Q -75 103 -77 44 Z'][a],hair)

 elif h=='buzz':
  p(['M -54 79 C -82 -19 82 -19 54 79 L 43 43 Q 0 37 -43 43 Z','M -44 98 C -104 19 35 -46 58 49 L -26 46 Z','M -24 109 C -86 87 -79 10 -21 8 Q 35 4 53 40 L -2 43 Z'][a],hair)
 elif h in ('mei','long_bangs'):
  p(['M -54 81 C -96 -23 79 -29 58 73 L 48 50 L 14 50 L 10 38 L 8 50 L -44 50 Z','M -45 88 C -107 3 55 -37 61 51 L 30 51 L 26 38 L 24 51 L -29 53 Z','M -23 108 C -92 88 -86 3 -20 2 Q 37 -1 55 47 L 27 48 L 23 36 L 21 48 L -3 51 L -9 80 Z'][a],hair)
 elif h in ('short','side'):
  p(['M -55 81 C -80 32 -40 8 -24 12 Q 15 -3 55 25 L 54 82 L 43 49 Q -1 37 -41 47 Z','M -45 95 C -102 29 -28 -18 52 27 L 59 56 L 39 43 L -26 49 Z','M -25 111 C -103 66 -66 -10 13 11 Q 46 17 54 45 L 1 42 L -9 79 Z'][a],hair)
  if h=='side':
   p('M -49 46 Q -20 -10 58 12 Q 50 54 -49 54 Z',hair)
   l('M -26 40 Q -3 25 31 22',shine,2)
  else:
   p('M -41 33 Q -38 11 -16 8 Q 12 5 24 1 Q 25 10 19 15 L 34 13 Q 32 30 -14 35 Z',hair)
 elif h=='parted':
  p(['M -62 80 C -92 17 -11 -13 0 13 C 22 -9 85 16 63 78 Q 15 54 0 31 Q -12 54 -62 80 Z','M -43 85 C -110 22 -13 -15 23 12 Q 59 3 61 58 Q 36 49 23 30 Q 10 54 -28 60 Z','M -23 105 C -90 89 -91 7 -24 1 Q 4 -2 23 15 Q 48 16 55 50 Q 35 42 22 31 Q 12 60 -10 70 Z'][a],hair)
 else:
  p(['M -55 85 C -85 39 -45 -2 -9 1 C 48 -6 79 42 55 84 L 46 74 Q 42 46 19 32 Q -7 58 -43 61 L -48 83 Z','M -41 90 C -91 79 -75 7 -16 2 C 33 -6 66 20 60 62 Q 49 55 40 33 Q 16 50 -26 57 L -36 87 Z','M -24 114 C -88 101 -96 17 -32 4 Q 30 -11 54 44 Q 36 42 20 29 Q 12 55 -7 62 L -11 84 L -16 101 Z'][a],hair)
  l(['M -49 46 Q -22 43 4 22','M -42 46 Q -6 42 19 22','M -53 54 Q -19 46 0 23'][a],shine,2.1)
 for e in [[-54,54],[-43 if not version else -39 if version==1 else -35],[-17 if not version else -14]][a]:
  oval(e,86,11,14,skin).name='耳朵左' if e*flip<0 else '耳朵右'
  t=1 if e<0 else -1
  l(f'M {e-5*t} 83 Q {e+1*t} 76 {e+5*t} 89 L {e+1*t} 91',shadow,2.3)
  if h not in ("short","side","buzz","curly"):c(e,99,3.7,'DEA03E')
 eyes=[(-23,23),(4,44),(10,48),(33,)][v]
 for i,u in enumerate(eyes):
  r=10 if not i or not a else 6
  y0=66
  if face=='think':y0+=4 if i else -2
  if face=='surprise':y0-=3
  slope=(4 if i else -4) if face=='worry' else 0
  l(f'M {u-r-1} {y0-slope} Q {u-1} {y0-5} {u+r-1} {y0+slope}',hair,3.1)
  ey=76 if a==2 else 78 if a else 79
  if face in ('calm','laugh'):
   bend=ey+(6 if face=='calm' else -9)
   w=6 if r==10 else 4
   l(f'M {u-w} {ey} Q {u} {bend} {u+w} {ey}',ink,2.9)
  else:
   k=1.28 if face=='surprise' else 1
   oval(u+(3 if face=='think' else 0),ey-(3 if face=='think' else 0),(3.2 if a==2 else 3.6 if r==10 else 2.7)*k,(4.6 if a==2 or r==6 else 5)*k,ink)
 if v==0:l('M 0 82 Q -1 89 -4 93 Q -4 96 3 96',shadow,2.3)
 if v==1:l('M 26 81 C 26 86 31 89 31 92 Q 31 95 25 95',shadow,2.1)
 if v==2:p('M 31 77 Q 34 86 39 91 Q 40 96 30 95 Q 35 92 31 77 Z',shadow)
 for xx in [[-34,34],[-9,51],[-4,53],[15]][v]:oval(xx,94 if v else 96,4 if xx>45 else 9,3.4 if xx>45 else 4.6,rose)
 if face=='smile':
  l(['M -13 108 Q 0 119 13 108','M 13 106 Q 23 116 35 106','M 19 105 Q 29 115 39 105','M 29 104 Q 34 108 43 107'][v],lip,2.1 if v==3 else 2.5)
  return
 # Profile lips meet the approved M contour at (43,107).
 if v==3:
  if face in ('grin','laugh'):
   if face=='laugh':
    p('M 26 101 Q 34 104 45.17 104 L 45 105 Q 45 106 43 107 Q 42.6 111 41.1 115 Q 31 114 26 101 Z',lip)
    p('M 29 102.6 Q 35 104.8 43 104.8 L 43 107.4 Q 33 108 29 102.6 Z','FFFDF1')
   else:
    p('M 28 103 Q 36 105.5 45 105 Q 45 106 43 107 L 42.6 110 C 36 110 31 108 28 103 Z',lip)
    p('M 31 104.6 Q 36 106 43 105.8 L 42.9 107.8 Q 36 108 31 104.6 Z','FFFDF1')
  elif face=='surprise':
   if opening==1:
    p('M 43 103 C 36 102 33.5 106.5 35.8 110.5 Q 37.5 113.2 41 112 C 40 110 41.2 104.8 43 103 Z',lip)
   elif opening==2:
    l('M 45 103 C 37 103 36 110 41 112',lip,2.1)
   else:p('M 45.15 101 C 36 100 34 111 42 112 Q 42.8 109.5 43 107 Q 45 106 45 105 Q 45.45 103 45.15 101 Z',lip)
  elif face=='think':l('M 33 108 Q 37 105.5 43 107',lip,2.1)
  elif face=='calm':l('M 33 106 Q 37 108 43 107',lip,2.1)
  else:l('M 30 110 Q 35 104 43 107',lip,2.1)
  return
 # Align each mouth with its view's smile, compressing the far corner.
 m=[0,24,29][v];w=[13,11,10][v];b=[108,106,105][v]
 if face in ('grin','laugh'):
  depth=17 if face=='laugh' else 10
  mid=m+v
  p(f'M {m-w} {b-2} Q {mid} {b} {m+w} {b-2} C {m+w-2} {b+depth} {m-w+2+v} {b+depth} {m-w} {b-2} Z',lip)
  p(f'M {m-w+2} {b-1} Q {mid} {b+1} {m+w-2} {b-1} L {m+w-4} {b+3} L {m-w+4+v} {b+3} Z','FFFDF1')
 elif face=='surprise':oval(m+v,b+3,5-v*0.5,6.5,lip)
 elif face=='think':l(f'M {m-5} {b+4} Q {m} {b} {m+5} {b+2}',lip,2.4)
 elif face=='calm':l(f'M {m-6} {b+1} Q {m} {b+5} {m+6} {b+1}',lip,2.3)
 else:l(f'M {m-7} {b+5} Q {m} {b-3} {m+7} {b+5}',lip,2.5)

def build(out):
 d=CurveDeck(palette='pine')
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
 d.save(out)
if __name__=='__main__':build(sys.argv[1])
