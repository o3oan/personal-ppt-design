from all_assets import *
from flat_curves import _Local,armchair,lamp,table,bunting
from flat_curves import _box
A='C78B62';P='F5DEB4';H='A6C7D2';V='658753';K='D88568';L='D3DBAF'
d=CurveDeck.open('base.pptx',palette='pine')
def page(name):
 global pg
 pg=d.page();pg.title(name,y=28,w=940)
def tag(x,y,n):pg.text(x-132,y,264,48,n,align='center')
page('臉型變化')
for i,n in enumerate('圓臉 鵝蛋臉 方臉 尖下巴 圓潤臉'.split()):
 x=163+i*250;portrait(pg.object(n),x,207,1.18,'front','side',contour=i+1);tag(x,510,n)
page('身形變化')
for i,(n,k) in enumerate(zip(['纖瘦','標準','寬肩','圓潤'],[.81,1,1.0,1.0])):
 x=195+i*311;o=pg.object(n)
 figure(o,x,619,1.28,'stand',['knit','shirt','blazer','cardigan'][i],['ponytail','short','side','bob'][i],'front',i%3,[R,B,G,'9A6346'][i])
 for sh in o.group.shapes:
  mid=(sh.left+sh.width/2)/9144
  f=k if sh.top/9144>237 else 1+(k-1)*.24
  sh.left=int((x+(mid-x)*f)*9144-sh.width*f/2);sh.width=int(sh.width*f)
 o.group._element.recalculate_extents();tag(x,643,n)
page('聆聽與閱讀')
for i,(n,pose) in enumerate([('閱讀平板','tablet'),('坐姿聆聽','listen'),('坐姿交談','talk'),('翻閱書本','read')]):
 x=[182,467,871,1160][i];f=-1 if i==2 else 1
 if i in (1,2):chair(pg,x,615,1.24,f)
 figure(pg.object(n),x,615,1.24,pose,'knit',['bun','short','bob','curly'][i],['front','M','M','front'][i],i%3,[G,B,R,'A26645'][i],f);tag(x,644,n)
def draw(n,x,y,s=1,o=None):
 o=o or pg.object(n);g=_Local(o,x,y,s);p,l,c=tools(g)
 def box(a,b,w,h,col,r=4):_box(g,a,b,a+w,b+h,col,r)
 def line(x,y,X,Y,col=D,t=2):l(f'M {x} {y} L {X} {Y}',col,t)
 def rays(r,r2,count,col):
  for i in range(count):
   t=i*math.pi*2/count;line(r*math.cos(t),r*math.sin(t),r2*math.cos(t),r2*math.sin(t),col,3)
 def leaf(x,y,f,col):p(f'M {x} {y} Q'+f' {x+f*5} {y-32} {x+f*38} {y-34} Q {x+f*32} {y-2} {x} {y} Z',col)
 def book(y,col,mark=False):
  box(-82,y,164,34,col,6);box(-74,y+5,156,24,W,3);line(-65,y+16,76,y+16,'D1BC9B',1)
  if mark:p(f'M 29 {y+13} L 48 {y+13} L 49 {y+53} L 39 {y+46} L 28 {y+53} Z',R)
 if n=='精裝書':book(-19,B,True)
 elif n=='疊放書本':
  for i,col in enumerate([G,R,Y,B]):book(32-i*34,col)
 elif n=='直立書本':
  for i,col in enumerate([B,Y,R,G]):
   x=-77+i*39;t=[-62,-81,-53,-75][i];box(x,t,37,72-t,col);box(x+7,t+16,23,42,W,2);line(x+4,55,x+33,55,P,4)
 elif n=='攤開書本':
  p('M -100 -47 L 0 -36 L 99 -48 L 100 61 L 0 72 L -101 60 Z',G)
  for f in (-1,1):
   p(f'M 0 -45 Q {43*f} -70 {94*f} -56 L {94*f} 51 Q {44*f} 38 0 62 Z',W)
   for t in range(-34,39,16):l(f'M {15*f} {t} Q {48*f} {t-12} {80*f} {t-6}','869596',2)
 elif n in ['索引卡','便條紙','報名表','剪貼板','筆記本','試算表','行事曆','平板電腦']:
  wide=n in ('行事曆','索引卡','試算表');a,b=(91,64) if wide else (64,78)
  box(-a,-b,2*a,2*b,{'便條紙':Y,'筆記本':G,'平板電腦':D,'剪貼板':A}.get(n,B),8)
  if n=='筆記本':
   box(-46,-76,4,152,P,1);box(-29,-52,72,39,W);line(-18,-30,33,-30,T,3);line(48,-78,48,78,Y,5)
  else:
   box(8-a,9-b,2*a-16,2*b-18,P if n=='便條紙' else W,3)
   if n=='剪貼板':box(-29,-83,58,21,D)
   if n in ('試算表','行事曆'):
    box(-a,-b,a*2,30,G if n=='試算表' else R)
    for t in range(4):line(-78,-11+t*18,78,-11+t*18,T)
    for t in range(-60,70,24):line(t,-33,t,52,T)
    if n=='行事曆':
     for z in [-58,58]:line(z,-78,z,-50,D,7)
     c(24,16,7,R)
   else:
    for i in range(5):line(23-a,29-b+19*i,a-25-(17 if i%2 else 0),29-b+19*i,R if not i else '879F9D',6 if not i else 3)
    if n=='平板電腦':box(-45,30,90,25,T);c(0,73,3,W)
 elif n=='收納盒':
  box(-84,-38,168,103,A)
  for i,col in enumerate([G,Y,W]):box(-73+i*4,-80+i*16,136,70,col)
  p('M -98 -22 L 98 -22 L 85 73 L -84 73 Z','C7B48F');box(-35,2,70,29,W);line(-20,17,20,17,B)
 elif n=='資料夾':
  box(-88,-48,176,110,Y);box(-88,-68,76,35,Y);box(-75,-45,148,92,W);p('M -95 -20 L 96 -20 L 86 63 L -85 63 Z',G);box(-72,-6,56,23,P)
 elif n=='通知信':
  box(-89,-59,178,118,P);p('M -88 -58 L 0 11 L 88 -58 Z',W);l('M -86 56 L -23 -6 M 86 56 L 23 -6',A);c(0,9,16,R);l('M -7 9 L -1 15 L 8 3',W,3)
 elif n=='鉛筆':
  p('M -95 65 L -79 23 L 57 -74 L 78 -44 L -60 50 Z',P);p('M -79 23 L 57 -74 L 78 -44 L -60 50 Z',Y);p('M -95 65 L -88 47 L -79 58 Z',D);line(-69,35,61,-57,P,4);p('M 46 -66 L 69 -82 L 90 -53 L 67 -37 Z',K)
 elif n=='筆筒':
  for i,col in enumerate([Y,G,B,R]):line(-20+i*13,15,-53+i*35,-76+17*(i%2),col,12)
  p('M -57 -12 L 56 -12 L 46 78 L -46 78 Z',H);line(-49,4,47,4,W,3)
 elif n=='放大鏡':
  line(12,11,77,76,A,24);c(-22,-20,61,D);c(-22,-20,52,H);l('M -59 -19 Q -57 -52 -25 -57',W,7)
 elif n in ['背包','公事包','購物袋']:
  l('M -29 -21 Q -31 -87 0 -84 Q 32 -85 29 -21',D,8)
  if n=='背包':
   box(-65,-62,130,143,G,32);box(-49,8,98,60,T,12);line(-38,24,36,24,D,3);box(-17,-38,34,24,P)
  elif n=='公事包':
   box(-88,-42,176,117,'824532');box(-89,-49,178,60,A);box(-14,1,28,26,Y)
  else:
   p('M -68 -35 L 69 -35 L 81 78 L -81 78 Z',P);leaf(0,49,-1,V);leaf(0,38,1,G)
 elif n=='手機公告':
  box(-48,-88,96,176,D,13);box(-41,-75,82,144,H);c(0,-6,32,R);p('M -10 -23 L 17 -6 L -10 12 Z',W);c(0,79,4,W)
 elif n=='識別證':
  l('M -57 -81 L 0 6 L 57 -81',G,11);box(-63,-7,126,84,W);box(-22,-14,44,13,D);c(-30,31,16,B);line(0,24,47,24,G,6);line(0,43,33,43,T,4)
 elif n=='太陽':rays(65,84,13,Y);c(0,0,52,Y)
 elif n in ('白雲','雨雲'):
  p('M -69 19 C -110 20 -108 -34 -62 -34 C -56 -86 14 -96 35 -47 Q 67 -58 74 -24 C 108 -11 98 21 67 21 Z',H if n=='雨雲' else W)
  if n=='雨雲':
   for i in range(5):line(i*31-58,35,i*31-70,66-i%2*12,B,5)
 elif n=='月亮':
  p('M 22 -78 C -98 -90 -89 89 28 69 Q 59 64 78 24 C 3 60 -40 -39 22 -78 Z',Y)
  for x,y in [(40,-26),(71,-53)]:l(f'M {x-9} {y} L {x+9} {y} M {x} {y-10} L {x} {y+10}',A,4)
 elif n=='山巒':
  p('M -106 70 L -25 -79 L 64 70 Z',G);p('M -55 -23 L -25 -79 L 7 -24 L -14 -35 L -28 -20 L -40 -34 Z',W);p('M -14 70 L 52 -39 L 105 70 Z',T)
 elif n=='彩虹':
  for i,col in enumerate([R,Y,V,H,B]):
   r=91-13*i;l(f'M {-r} 46 C {-r} {-r} {r} {-r} {r} 46',col,12)
 elif n in ('果樹','松樹','幼苗','花朵','葉子','仙人掌'):
  if n=='果樹':
   for a,b,r in [(-30,-8,46),(28,-9,47),(0,-45,43)]:c(a,b,r,V)
   l('M 0 81 L 0 -32 M 0 29 L 36 -10 M 0 9 L -33 -19','774D3E',8)
   for x,y in [(-45,3),(20,-50),(-19,-48),(54,-12)]:c(x,y,9,R)
  if n=='松樹':
   box(-10,27,20,57,A)
   for i in [2,1,0]:
    a=45+i*16;b=-89+i*38;p(f'M 0 {b} L {a} {b+71} L {-a} {b+71} Z',[V,G,'234C45'][i])
  if n in ('幼苗','葉子','花朵'):
   l('M -7 75 Q 5 38 0 -35',G,5)
   for i in range(2 if n=='花朵' else 4):leaf(0,56-25*i,(-1)**i,[V,G,T,V][i])
   if n=='花朵':
    for j in range(7):c(29*math.cos(j*.898),-37+29*math.sin(j*.898),20,K)
    c(0,-37,22,Y)
   if n=='幼苗':p('M -76 80 Q 0 25 76 80 Z',A)
   if n=='葉子':leaf(0,-30,-1,G)
  if n=='仙人掌':
   l('M 0 40 L 0 -69 M 0 -3 Q -51 1 -47 -40 M 0 13 Q 53 16 48 -33',G,30)
   l('M -3 25 L -3 -66 M -47 -32 Q -47 -9 -20 -9',T,3);p('M -48 21 L 48 21 L 35 82 L -35 82 Z',R);box(-54,17,108,17,A)
 elif n in ('小屋','商店','學校','大樓','圖書館','路標'):
  if n=='路標':
   box(-6,-87,12,178,A);p('M -66 -69 L 57 -69 L 89 -45 L 57 -21 L -66 -21 Z',G);p('M 63 -11 L -54 -11 L -88 12 L -54 37 L 63 37 Z',R);line(-45,-45,48,-45,W,4);line(-39,12,44,12,P,4)
  elif n=='圖書館':
   for x1 in range(-73,80,42):box(x1,-32,19,98,P)
   p('M -100 -38 L 0 -87 L 100 -38 Z',B);c(0,-56,10,W);box(-96,60,192,17,A);box(-85,-38,170,13,A)
  else:
   b=-44 if n!='大樓' else -83;box(-79,b,158,76-b,P if n!='大樓' else H)
   for i in [-58,-26,6,38]:
    for t in range(b+15,32,36):box(i,t,22,24,B,2)
   box(-17,27,34,49,R)
   if n=='小屋':box(42,-83,20,48,A);p('M -99 -32 L 0 -93 L 100 -32 Z',R)
   if n=='學校':box(-26,-84,52,81,Y);c(0,-53,19,W);l('M 0 -67 L 0 -52 L 11 -48',D,3)
   if n=='商店':
    for j in range(8):box(-91+j*23,-57,23,49,[R,W][j%2],7)
 elif n in ('蘋果','麵包','咖啡杯','茶壺','水瓶','餐盤'):
  if n=='蘋果':
   p('M 0 -39 C -87 -78 -91 40 -34 72 Q -17 79 0 69 C 70 102 102 -72 0 -39 Z',R);line(0,-35,-9,-76,A,6);leaf(-5,-50,1,G);l('M -48 -13 Q -55 2 -49 12',K,6)
  if n=='麵包':
   p('M -95 35 C -98 -69 81 -90 98 26 Q 99 67 -73 55 Q -96 48 -95 35 Z',A)
   for i in (-50,-8,34):l(f'M {i} -24 Q {i+17} -13 {i+17} 13',P,8)
  if n=='咖啡杯':
   p('M -50 -58 L 50 -58 L 37 80 L -36 80 Z',W);box(-58,-72,116,22,D);box(-46,-16,92,60,A);c(0,14,20,G);l('M -6 20 Q -12 13 5 6',W,3)
  if n=='茶壺':
   l('M 46 -20 C 117 -56 107 42 44 46',R,13);p('M -38 -8 L -100 -42 L -56 38 L -32 31 Z',R);c(0,12,64,R);box(-48,-53,96,13,A);c(0,-65,12,Y)
  if n=='水瓶':box(-46,-61,92,145,H,23);box(-29,-83,58,30,B);box(-46,-13,92,59,W);leaf(-15,32,1,V)
  if n=='餐盤':
   c(0,0,81,B);c(0,0,71,W);c(-13,6,44,P);c(-19,7,22,Y);leaf(19,22,1,G);c(35,-25,17,R)
 elif n.endswith('攤'):
  for t in [-84,78]:box(t,-65,7,142,A)
  box(-94,23,188,63,A);box(-99,17,198,13,'84543B')
  if n=='衣物攤':p('M -31 -49 L -11 -49 Q 0 -31 11 -49 L 31 -49 L 54 -26 L 35 -10 L 26 -19 L 26 17 L -26 17 L -26 -19 L -35 -10 L -54 -26 Z',B)
  if n=='家電攤':box(-51,-41,102,57,D);box(-43,-33,86,40,H);line(-25,13,25,13,T,7)
  for j,(item,dx) in enumerate({'手作攤':[('購物袋',-32),('背包',37)],'書籍攤':[('直立書本',-37),('疊放書本',33)],'食物攤':[('麵包',-38),('蘋果',31)],'植物攤':[('仙人掌',-30),('仙人掌',32)]}.get(n,[])):
   draw(item,x+s*dx,y-s*12,s*.38,o)
  col={'衣物攤':R,'書籍攤':B,'食物攤':Y,'手作攤':K,'家電攤':G,'植物攤':V}[n]
  for j in range(8):    # one sloping awning: neighbouring stripes share their edges, with a scalloped hem
   a,b=-88+j*22,-104+j*26
   p(f'M {a} -92 L {a+22} -92 L {b+26} -57 Q {b+13} -42 {b} -57 Z',[col,P][j%2])
  box(-42,41,84,27,P);line(-28,54,28,54,col,4)
 elif n=="馬克杯":cup(o,x-10*s,y+70*s,1.3*s,body=G)
 elif n=="落地燈":lamp(o,x-24*s,y+88*s,.44*s,R)
 elif n=='沙發椅':armchair(o,x,y+84*s,.65*s,B)
 elif n=='桌巾圓桌':table(o,x,y+64*s,174*s,124*s,G)
 elif n=='盆栽':plant(o,x,y+82*s,1*s,pot=R)
 elif n=='座椅':
  l('M -58 7 L -71 82 M 45 7 L 55 82',D,7);box(-69,-82,24,106,T);box(-69,-9,139,26,T)
 elif n=='書架':
  box(-93,-83,186,167,A)
  for j in [0,1]:
   box(-85,-75+j*79,170,70,'805039')
   for i in range(9):
    t=41+((i*13+j*3)%27);box(-80+i*18,-6+j*79-t,16,t,[B,T,R,Y,W][(i+j)%5],2);line(-77+i*18,-14+j*79,-68+i*18,-14+j*79,P,2)
 else:raise ValueError(n)
sets=[
('書本與筆記','精裝書 疊放書本 直立書本 攤開書本 筆記本 索引卡'),
('文具與整理','鉛筆 筆筒 便條紙 剪貼板 資料夾 收納盒'),
('報名與通知','手機公告 報名表 試算表 通知信 行事曆 識別證'),
('隨身物品','平板電腦 放大鏡 背包 公事包 購物袋 水瓶'),
('閱讀空間','沙發椅 落地燈 桌巾圓桌 座椅 書架 盆栽'),
('餐桌上的物件','蘋果 麵包 咖啡杯 茶壺 餐盤 馬克杯'),
('天氣與風景','太陽 白雲 雨雲 月亮 山巒 彩虹'),
('植物與庭園','幼苗 葉子 花朵 仙人掌 果樹 松樹'),
('街道與建築','小屋 商店 學校 圖書館 大樓 路標'),
('市集攤位','衣物攤 書籍攤 家電攤 植物攤 手作攤 食物攤')]
for title,names in sets:
 page(title)
 for i,n in enumerate(names.split()):
  x=237+430*(i%3);y=221+304*(i//3)
  draw(n,x,y,1.09);tag(x,y+108,n)
def trail(n,path,col=R,w=4):
 pg.object(n).path(path,line=col,line_width=w)
page('閱讀與知識整理')
trail('閱讀紅線','M 56 460 C 240 230 330 630 553 405 Q 640 317 788 401')
for i,n in enumerate(['便條紙','索引卡','鉛筆']):draw(n,[155,362,547][i],[308,525,294][i],.9)
draw('直立書本',890,425,2.49);draw('精裝書',808,603,1.5);draw('仙人掌',1192,520,1.04)
page('筆記的分類')
for i,n in enumerate(['便條紙','索引卡','筆記本']):
 draw(n,251,211+i*199,.85)
 trail('分類線'+str(i+1),f'M 366 {211+i*199} Q 480 {211+i*199} 618 412',T,4)
draw('收納盒',883,437,2.37);draw('鉛筆',1120,578,1.1)
page('謝謝聆聽')
trail('收尾紅線','M 44 532 C 261 681 331 325 515 526 C 751 714 878 438 1255 548')
draw('疊放書本',653,446,2.37);draw('馬克杯',962,503,1.27);draw('直立書本',328,491,1.38)
page('市集報名流程')
for i,n in enumerate('手機公告 報名表 試算表 通知信 行事曆'.split()):
 x=166+i*250;draw(n,x,350,.95);tag(x,504,['查看公告','填寫表單','彙整名單','寄發通知','確認日期'][i])
 if i<4:
  g=_Local(pg.object('流程箭頭'+str(i+1)),x+124,350,1)
  g.path('M -23 0 L -15 0 M -8 0 L 1 0 M 8 0 L 23 0 M 13 -9 L 23 0 L 13 9',line=R,line_width=4)
page('攤位配置與確認狀態')
for i in range(12):
 x=180+i%4*205;y=208+i//4*176;o=pg.object(f'攤位 {i+1}');g=_Local(o,x,y,1)
 _box(g,-83,-59,83,59,[G,B,'A34E33'][[0,0,1,0,1,0,2,1,0,2,0,0][i]],11)
 o.text(x-58,y-26,116,52,str(i+1),pt=25,color=W,bold=True)
for i,n in enumerate(['已確認','待回覆','可申請']):
 y=254+i*102;g=_Local(pg.object(n),1003,y,1);_box(g,-22,-22,22,22,[G,B,'A34E33'][i]);pg.text(1060,y-22,182,48,n)
page('週末市集')
bunting(pg.object('彩旗'),65,1260,131,69,[G,R,Y,B])
for i,n in enumerate(['書籍攤','植物攤','食物攤']):draw(n,247+i*422,486,1.87)
page('一對一傾聽')
for i,x in enumerate([357,963]):
 f=1-2*i;chair(pg,x,670,1.65,f);figure(pg.object(['發言者','聆聽者'][i]),x,670,1.65,['talk','listen'][i],['blazer','knit'][i],['long','short'][i],'M',i,[G,B][i],f)
props.desk(pg.object('茶几'),664,670,1,191,114);draw('咖啡杯',658,508,.59)
page('圖書館自習區')
draw('書架',246,462,2.29);lamp(pg.object('落地燈'),1072,669,1.19,R)
figure(pg.object('平板閱讀者'),772,651,1.37,'tablet','knit','ponytail','front',0,G)
props.desk(pg.object('長桌'),748,673,1,521,182,A,T);draw('疊放書本',572,439,.73);draw('筆筒',930,425,.75)
page('社區街景')
draw('太陽',1091,206,.88);draw('白雲',294,183,.87);draw('白雲',860,236,.65)
draw('小屋',269,450,2.28);draw('果樹',1138,487,1.91);draw('路標',866,519,1.02)
figure(pg.object('散步者'),609,672,1.29,'bag','knit','side','M',0,G)
page('閱讀角落')
lamp(pg.object('落地燈'),163,681,1.26,R);armchair(pg.object('沙發椅'),431,684,1.61,G)
props.desk(pg.object('小桌'),785,679,1,289,179,A);draw('精裝書',733,476,.93);draw('咖啡杯',880,440,.68);draw('盆栽',1112,503,2.03)
page('引導與標記')
for i,n in enumerate('前進 轉向 循環 勾選 提醒 定位 重點 對話 提問 靈感 喜愛 收藏'.split()):
 x=192+(i%4)*316;y=167+190*(i//4)
 g=_Local(pg.object(n),x,y,.78);p,l,c=tools(g);col=[G,B,R,'996332'][i%4]
 if i==0:l('M -78 0 L -54 0 M -39 0 L -12 0 M 4 0 L 75 0 M 43 -32 L 75 0 L 43 32',col,10)
 if i==1:l('M -65 36 Q -69 -35 -13 -35 L 63 -35 M 33 -62 L 64 -35 L 33 -6',col,10)
 if i==2:l('M -51 -13 C -28 -83 52 -55 54 -10 M 32 -20 L 55 -6 L 66 -32 M 51 16 C 24 82 -51 52 -55 12 M -33 20 L -57 9 L -70 34',col,9)
 if i==3:c(0,0,60,G);l('M -34 0 L -7 27 L 36 -25',W,10)
 if i==4:p('M -70 57 L -8 -56 Q 0 -69 9 -56 L 70 57 Z',Y);l('M 0 -15 L 0 15',D,9);c(0,37,6,D)
 if i==5:p('M 0 68 C -148 -95 148 -95 0 68 Z',R);c(0,-17,20,W)
 if i==6:
  for j in range(8):l('M %.2f %.2f L %.2f %.2f'%tuple(q*v for q in (18,65 if j%2 else 72) for v in (math.cos(j*.785),math.sin(j*.785))),Y,8)
 if i==7:p('M -72 -44 Q 0 -63 72 -44 L 72 32 L 8 35 L -35 61 L -28 34 L -72 32 Z',B);[c(j,0,7,W) for j in (-32,0,32)]
 if i==8:c(0,0,60,G);l('M -21 -20 C -20 -53 40 -43 19 -13 Q 0 0 0 12',W,9);c(0,34,6,W)
 if i==9:c(0,-15,47,Y);l('M -17 -16 L 0 3 L 19 -16 M 0 3 L 0 30',W,5);l('M -18 39 L 18 39 M -12 53 L 12 53',D,8)
 if i==10:p('M 0 58 C -136 -31 -37 -87 0 -36 C 41 -95 130 -27 0 58 Z',R)
 if i==11:p('M -39 -63 L 39 -63 L 39 63 L 0 34 L -39 63 Z',B);l('M -24 -43 L 24 -43',W,4)
 tag(x,y+64,n)
page('書香市集')
bunting(pg.object('彩旗'),60,1264,112,36,[R,B,G,Y])
draw('果樹',202,493,2.13)
figure(pg.object('志工'),663,678,1.26,'wave','shirt','short','A',0,G)
props.desk(pg.object('展示桌'),667,678,1,558,214,A,'93B6A4')
draw('直立書本',473,401,.84);draw('疊放書本',875,418,.65)
figure(pg.object('讀者'),1108,675,1.23,'read','knit','bob','front',2,B)
d.presentation.save('source.pptx')
