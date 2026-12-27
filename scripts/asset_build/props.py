"""Editable work-object candidates. Add the skill's scripts directory to sys.path.
Same positional signatures and occupied bounds as the catalogue objects.
Original drawings; intentionally not installed into the canonical skill.
"""
import math
from flat_curves import _Local, shade
from flat_curves import _box

BLUE='1F4FB5'
INK='2F343D'
PALE='DCE6EE'
WHITE='FFFFFF'

def _line(g,d,c=INK,w=1.4):
    g.path(d,line=c,line_width=w*g.s)

def _doc(g,x,y,w,h,accent=BLUE):
    g.path(f'M {x} {y} L {x+w-9} {y} L {x+w} {y+9} L {x+w} {y+h} L {x} {y+h} Z',WHITE)
    g.path(f'M {x+w-9} {y} L {x+w-9} {y+9} L {x+w} {y+9} Z',PALE)
    for dy,ww,col in ((12,w*.35,accent),(20,w*.65,'A8B8CA'),(27,w*.5,'A8B8CA')):
        _line(g,f'M {x+7} {y+dy} L {x+7+ww} {y+dy}',col,1.5)

def laptop(o,x,base,s=1.,body='555B63',screen=PALE):
    g=_Local(o,x,base,s)
    _box(g,-48,-68,48,-10,body,4)
    _box(g,-43,-63,43,-15,screen,1.5)
    g.disc(0,-65.4,.9,'C9D0D6')
    _box(g,-38,-58,38,-20,WHITE,1)
    g.path('M -38 -58 L -17 -58 L -17 -20 L -38 -20 Z',BLUE)
    for y,w in ((-51,12),(-45,10),(-39,12)):
        _line(g,f'M -34 {y} L {-34+w} {y}','B7C9EF',1)
    _doc(g,-8,-53,28,29)
    g.path('M -48 -10 L 48 -10 L 58 -3 L -58 -3 Z','B5BEC8')
    g.path('M -58 -3 L 58 -3 L 52 0 L -52 0 Z',shade(body))
    g.path('M -10 -8 L 10 -8 L 14 -5 L -14 -5 Z','8795A5')

def monitor(o,x,base,s=1.,body=INK,screen=PALE,bar=BLUE):
    g=_Local(o,x,base,s)
    g.path('M -8 -30 L 8 -30 L 11 -7 L -11 -7 Z','A4AFBC')
    _box(g,-32,-7,32,0,body,3)
    _box(g,-72,-124,72,-28,body,5)
    _box(g,-66,-118,66,-40,screen,1)
    g.path('M -66 -118 L 66 -118 L 66 -106 L -66 -106 Z',bar)
    for x1 in (-59,-53,-47): g.disc(x1,-112,1.4,WHITE)
    _doc(g,-57,-98,42,49,bar)
    for y,w in ((-95,56),(-86,40),(-77,48)):
        _line(g,f'M -3 {y} L {w-3} {y}','91A4BA',2)
    g.path('M -3 -64 L 17 -64 L 17 -51 L -3 -51 Z',bar)
    _line(g,'M 26 -61 L 54 -61 M 26 -54 L 46 -54','91A4BA',2)
    g.disc(0,-34,1.4,'CBD3DD')

def phone(o,x,base,s=1.,body=INK,screen=PALE):
    g=_Local(o,x,base,s)
    _box(g,-16,-58,16,0,body,5)
    _box(g,-13,-55,13,-3,screen,3)
    _box(g,-5,-55,5,-52,body,1.5)
    _box(g,-9,-47,9,-29,WHITE,2)
    g.disc(0,-39,5,BLUE)
    _line(g,'M -2.5 -39 L -0.5 -37 L 3 -41',WHITE,1.1)
    for y,w in ((-24,18),(-19,13),(-14,16)):
        _line(g,f'M -9 {y} L {-9+w} {y}','8A9DB4',1.3)
    _line(g,'M -4 -6 L 4 -6',body,1)

def papers(o,x,base,s=1.,paper=WHITE,edge='A8A294',mark='555B63'):
    g=_Local(o,x,base,s)
    # A shallow three-quarter view keeps the original stack's footprint.
    for y in (0,-5,-10):
        g.path(f'M -36 {y-17} L 18 {y-27} L 36 {y-10} L -18 {y} Z',edge)
        g.path(f'M -36 {y-19} L 18 {y-29} L 36 {y-12} L -18 {y-2} Z',paper)
    g.path('M -29 -28 L -10 -32 L -5 -28 L -24 -24 Z',BLUE)
    for dx in (0,6,12):
        _line(g,f'M {-17+dx} {-22+dx*.65} L {15+dx} {-28+dx*.65}',mark,.8)
    _line(g,'M 5 -35 L 11 -30 Q 14 -27 17 -29 Q 19 -31 16 -34 L 12 -38',edge,1.4)

def clock(o,x,base,s=1.,rim=INK,face=WHITE,hand='9B3A1F'):
    g=_Local(o,x,base,s)
    g.disc(0,-36,36,rim);g.disc(0,-36,31,face)
    for i in range(12):
        a=math.pi*i/6
        r=24 if i%3==0 else 26
        _line(g,f'M {r*math.sin(a):.2f} {-36-r*math.cos(a):.2f} L {28*math.sin(a):.2f} {-36-28*math.cos(a):.2f}',rim,1.7 if i%3==0 else .8)
    _line(g,'M 0 -36 L -12 -44',rim,2.8)
    _line(g,'M 0 -36 L 10 -54',rim,2)
    _line(g,'M -4 -29 L 12 -57',hand,.9)
    g.disc(0,-36,2.8,hand)

def whiteboard(o,x,base,s=1.,frame='8A8F96',board=WHITE,main=BLUE,accent='9B3A1F'):
    g=_Local(o,x,base,s)
    _line(g,'M -110 -44 L -116 -8 M 110 -44 L 116 -8',frame,6)
    _line(g,'M -130 -8 L -102 -8 M 102 -8 L 130 -8',frame,5)
    for dx in (-123,-109,109,123): g.disc(dx,-3,3,INK)
    _box(g,-150,-232,150,-40,frame,4);_box(g,-144,-226,144,-46,board,1)
    # Connected notes depict a generic process, never fabricated numeric data.
    for a,col in ((-116,main),(-28,main),(60,accent)):
        g.path(f'M {a} -185 L {a+56} -185 L {a+56} -143 L {a} -143 Z',col)
        _line(g,f'M {a+10} -173 L {a+42} -173 M {a+10} -163 L {a+33} -163','FFFFFF',2)
    for a in (-56,32): _line(g,f'M {a} -164 L {a+21} -164 M {a+15} -170 L {a+21} -164 L {a+15} -158',frame,2)
    _line(g,'M -114 -112 L -106 -104 L -92 -120',main,3)
    _line(g,'M -80 -111 L 96 -111 M -114 -84 L 44 -84','B4BEC9',3)
    _box(g,-130,-44,130,-35,frame,2)
    _box(g,65,-50,103,-44,main,1);_box(g,110,-50,126,-44,accent,1)

def desk(o,x,base,s=1.,w=260,h=110,top='B98F63',panel=None):
    g=_Local(o,x,base,s);a=w/2
    if panel:
        g.path(f'M {-a+8} {-h+12} L {a-8} {-h+12} L {a-8} -5 L {-a+8} -5 Z',panel)
        g.path(f'M {a-35} {-h+12} L {a-8} {-h+12} L {a-8} -5 L {a-35} -5 Z',shade(panel,.84))
        g.path(f'M {-a+14} -5 L {a-14} -5 L {a-14} 0 L {-a+14} 0 Z',INK)
        _line(g,f'M {-a+26} {-h+38} L {a-53} {-h+38}',shade(panel,1.15),2)
    else:
        for xx in (-a+16,a-25):
            g.path(f'M {xx} {-h+12} L {xx+9} {-h+12} L {xx+7} 0 L {xx-2} 0 Z',INK)
        g.path(f'M {-a+20} {-h+14} L {a-20} {-h+14} L {a-20} {-h+24} L {-a+20} {-h+24} Z',shade(top,.75))
        _box(g,a-79,-h+13,a-24,-h+49,shade(top,.9),2)
        _line(g,f'M {a-63} {-h+28} L {a-40} {-h+28}',INK,2)
    g.path(f'M {-a} {-h+3} L {a} {-h+3} L {a} {-h+14} L {-a} {-h+14} Z',shade(top,.82))
    _box(g,-a,-h-3,a,-h+5,top,2)
