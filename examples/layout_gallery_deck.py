"""Six approved page layouts with illustrative (fictional) content.

    python examples/layout_gallery_deck.py OUT.pptx [TITLE_FONT BODY_FONT]
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import flat_objects as fo
from flat_curves import CurveDeck
from asset_library import place
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.dml.color import RGBColor

OUT = sys.argv[1]
TITLE, BODY = (sys.argv[2], sys.argv[3]) if len(sys.argv) > 3 else ('Source Han Serif TC', 'Source Han Sans TC')
byid = {p['id']: p for p in fo.PALETTES.values()}
deck = CurveDeck(title_font=TITLE, body_font=BODY, palette='pine')
C = {}
def new(pid):
    C.clear(); C.update(fo.colours(palette=pid)); deck.palette=pid; C['acc']=byid[pid]['accent']; C['pri']=byid[pid]['primary']
    deck.colors=dict(C); return deck.page()
def foot(pg,pid,kind):
    pg.text(58,690,900,36,f'版型：{kind}　色票：{byid[pid]["name"]}　虛構示範內容',20)

def circle_pts(cx,cy,rx,ry,a0,a1,n=18):
    return [(cx+rx*math.cos(math.radians(a0+(a1-a0)*i/n)), cy-ry*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
def person(pg,x,base,s,name,source):
    place(pg,name,x,base,round(190*s),source_page=source)
def books(o,x,base,specs):
    for w,h,c in specs:
        o.rect(x,base-h,w,h,c); o.rect(x+3,base-h+9,w-6,4,'FFFFFF'); x+=w+3

# 3 full-bleed scene
pg=new('pine')
pg.backdrop(600,0,733,750)
pg.title('活動構想',y=70,w=460)
pg.text(58,200,480,200,'讀完的書留在社區裡流動，\n帶一本來、換一本走。',28,C['pri'],True,title=True)
pg.text(58,350,480,120,'每人最多交換五本\n沒帶書也可以到場閱讀',20)
o=pg.object('書架')
o.rect(660,110,610,430,C['white'])
for r,base in enumerate((245,385,525)):
    cols=[C['pri'],C['tan'],C['acc'],C['dark'],C['taupe']]
    books(o,680,base,[(20+(i*7+r*5)%17, 78+(i*23+r*11)%40, cols[(i*2+r)%5]) for i in range(16) if 680+i*35<1245])
    o.rect(660,base,610,12,C['dark'])
o=pg.object('交換桌與讀者',shadow=False)
person(pg,720,668,1.55,'翻閱書本',21)
person(pg,1225,668,1.55,'講者',16)
o.rect(850,543,260,16,C['dark']); o.rect(870,559,12,109,C['dark']); o.rect(1078,559,12,109,C['dark'])
books(o,890,543,[(70,26,C['acc']),(62,18,C['tan']),(74,34,C['pri'])])
foot(pg,'pine','大圖側欄')

# 4 timeline
pg=new('indigo')
pg.title('當日時程')
o=pg.object('時間軸'); o.rect(58,390,1217,6,C['dark'])
items=[('09:30','志工布置','桌椅與分類牌'),('10:00','收書登記','檢查書況、發點券'),('11:00','自由交換','依點券挑書'),('13:00','故事時間','親子共讀'),('15:00','撤場整理','餘書裝箱')]
for i,(t,a,b) in enumerate(items):
    cx=170+i*248; up=i%2==0
    m=pg.object('節點'+a); m.oval(cx-14,379,28,28,C['acc']); m.rect(cx-2,330 if up else 407,4,49,C['dark'])
    ty=140 if up else 590
    pg.text(cx-115,(150 if up else 465),230,36,t,20,C['acc_text'] if 'acc_text' in C else C['acc'],True,'center')
    pg.text(cx-115,(190 if up else 505),230,40,a,28,bold=True,align='center',title=True)
    pg.text(cx-115,(245 if up else 560),230,36,b,20,align='center')
    g=pg.object('圖示'+a); by=600 if up else 330
    if i==0: g.rect(cx-55,by-55,110,10,C['pri']); g.rect(cx-45,by-45,8,45,C['dark']); g.rect(cx+37,by-45,8,45,C['dark']); g.rect(cx-30,by-90,60,35,C['tan'])
    if i==1: g.rect(cx-38,by-100,76,100,C['white'],line=C['dark']); [g.rect(cx-24,by-80+k*22,48,8,C['tan']) for k in range(3)]; g.oval(cx+14,by-32,36,36,C['acc'])
    if i==2: books(g,cx-52,by,[(30,88,C['pri']),(24,70,C['acc']),(34,96,C['tan'])])
    if i==3: g.poly([(cx-70,by-70),(cx,by-52),(cx,by),(cx-70,by-18)],C['white'],line=C['dark']); g.poly([(cx+70,by-70),(cx,by-52),(cx,by),(cx+70,by-18)],C['white'],line=C['dark']); g.oval(cx-14,by-105,28,28,C['acc'])
    if i==4: g.rect(cx-55,by-70,110,70,C['tan']); g.poly([(cx-55,by-70),(cx-72,by-95),(cx-8,by-95),(cx,by-70)],C['sand']); g.poly([(cx+55,by-70),(cx+72,by-95),(cx+8,by-95),(cx,by-70)],C['sand']); g.rect(cx-6,by-70,12,30,C['pri'])
foot(pg,'indigo','交錯時間軸')

# 5 central object with callouts
pg=new('plum')
pg.title('收書條件')
o=pg.object('攤開的書')
L=[(420,270)]+[(420+247*i/12,270-55*math.sin(math.pi*i/12)+10*i/12) for i in range(13)]
o.poly([(405,262),(667,295),(929,262),(929,545),(667,585),(405,545)],C['pri'])
left=[(420+247*i/14,250-48*math.sin(math.pi*i/14*0.9)+30*(i/14)**2) for i in range(15)]
o.poly(left+[(667,562),(540,520),(420,530)],C['white'],line=C['dark'])
o.poly([(1334-x,y) for x,y in left]+[(667,562),(794,520),(914,530)],C['white'],line=C['dark'])
for k in range(7):
    o.rect(458,300+k*28,160-(k%3)*18,8,C['tan']); o.rect(712,300+k*28,160-((k+1)%3)*18,8,C['tan'])
o.poly([(840,215),(872,215),(872,330),(856,312),(840,330)],C['acc'])
def call(x,y,h,b,px,py,align):
    ex=x+300 if align=='left' else x-10
    d=pg.object('標線'+h); d.poly([(ex,y+22),(px,py),(px,py+3),(ex,y+25)],C['dark']); d.oval(px-7,py-6,14,14,C['acc'])
    pg.text(x,y,300,44,h,28,C['pri'],True,title=True); pg.text(x,y+55,300,80,b,20)
call(58,180,'封面','書名清楚可辨\n沒有嚴重破損',450,265,'left')
call(58,470,'內頁','沒有缺頁、泡水\n劃記不影響閱讀',480,460,'left')
call(1010,180,'出版時間','工具書限近五年\n文學類不限',890,255,'right')
call(1010,470,'不收項目','教科書、雜誌\n盜版或影印本',880,470,'right')
foot(pg,'plum','中央物件標註')

# 6 split comparison
pg=new('teal')
pg.backdrop(667,0,666,750)
pg.title('交換方式',w=400)
for x,name,rows,kind in ((58,'現場交換',('活動當天帶書到場','志工當場確認書況','立刻拿到點券'),0),(725,'預先寄放',('前一週投入里辦書箱','志工統一整理','當天到場領點券'),1)):
    pg.text(x,140,400,44,name,28,C['pri'],True,title=True)
    g=pg.object(name)
    if kind==0:
        person(pg,x+140,500,1.35,'翻閱書本',21); person(pg,x+370,500,1.35,'講者',16)
        g.rect(x+200,383,110,12,C['dark']); g.rect(x+250,395,10,105,C['dark'])
    else:
        g.rect(x+200,320,210,180,C['pri']); g.rect(x+235,350,140,16,C['dark']); g.poly([(x+258,350),(x+282,285),(x+336,299),(x+320,350)],C['acc'])
        g.text(x+200,410,210,40,'還書箱',20,'FFFFFF',True)
        person(pg,x+120,500,1.35,'翻閱書本',21)
    g.rect(x,500,540,6,C['dark'])
    for i,(lab,v) in enumerate(zip(('交書','檢查','點券'),rows)):
        pg.text(x,532+i*48,90,36,lab,20,C['acc'],True); pg.text(x+100,532+i*48,440,36,v,20)
foot(pg,'teal','左右對照')

# 7 asymmetric chart + art
pg=new('cobalt')
pg.title('書籍類別')
d=CategoryChartData(); d.categories=['童書','文學小說','生活風格','社會科普','語言學習']
d.add_series('本數',(86,64,41,33,18))
gf=pg.slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED,58*9144,140*9144,800*9144,440*9144,d)
ch=gf.chart; ch.has_legend=False; ch.has_title=False
ch.font.size=20*12700; ch.font.name=BODY; ch.font.color.rgb=RGBColor.from_string(C['dark'])
ca=ch.category_axis; ca.reverse_order=True; ca.format.line.color.rgb=RGBColor.from_string(C['dark'])
va=ch.value_axis; va.visible=False; va.has_major_gridlines=False; va.minimum_scale=0
pl=ch.plots[0]; pl.gap_width=45; pl.has_data_labels=True; pl.data_labels.show_value=True; pl.data_labels.number_format='0'; pl.data_labels.number_format_is_linked=False
s=pl.series[0]; s.invert_if_negative=False; s.format.fill.solid(); s.format.fill.fore_color.rgb=RGBColor.from_string(C['tan'])
pt=s.points[0]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb=RGBColor.from_string(C['acc'])
o=pg.object('童書讀者')
person(pg,985,440,1.35,'翻閱書本',21)
books(o,1105,440,[(34,120,C['pri']),(28,96,C['tan']),(36,140,C['acc'])])
o.rect(920,440,355,7,C['dark'])
pg.text(940,480,330,80,'童書最多，親子區\n需要多留桌面',28,C['pri'],True,title=True)
pg.text(58,610,700,36,'單位：本（示範數字，非實際統計）',20)
foot(pg,'cobalt','不對稱圖表')

# 8 floor plan
pg=new('navy')
pg.title('場地配置')
o=pg.object('場地'); o.rect(58,140,860,510,C['white'],line=C['dark'],line_width=3)
o.rect(570,645,100,10,C['bg']); o.text(570,605,100,36,'入口',20,bold=True)
def zone(x,y,w,h,name,col,tc):
    g=pg.object(name); g.rect(x,y,w,h,col); g.text(x,y+h/2-16,w,36,name,20,tc,True)
zone(100,180,300,100,'文學小說',C['tan'],C['dark']); zone(440,180,200,100,'科普語言',C['tan'],C['dark'])
zone(680,180,200,240,'親子共讀',C['acc'],'FFFFFF'); zone(100,330,130,200,'生活',C['tan'],C['dark'])
zone(300,520,240,70,'收書登記',C['pri'],'FFFFFF')
g=pg.object('閱讀座位')
for cx,cy in ((370,390),(520,390)):
    g.oval(cx-38,cy-38,76,76,C['sand'])
    for dx,dy in ((-58,0),(58,0),(0,-58),(0,58)): g.oval(cx+dx-13,cy+dy-13,26,26,C['pri'])
a=pg.arrow([(620,602),(620,555),(546,555)],'動線1'); a2=pg.arrow([(300,555),(265,555),(265,310),(420,310),(420,295)],'動線2')
for i,(h,b) in enumerate((('先登記','進門左轉到登記桌'),('再挑書','沿牆面依類別走'),('親子區','靠內側，避開出入口'))):
    pg.text(970,190+i*140,320,44,h,28,C['pri'],True,title=True); pg.text(970,245+i*140,330,36,b,20)
foot(pg,'navy','平面配置')

deck.save(OUT)
