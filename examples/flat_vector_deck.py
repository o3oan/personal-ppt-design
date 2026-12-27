#!/usr/bin/env python3
"""Three sample pages in the flat geometric style: categories, a tool flow and a legend (demo data).

    python -B examples/flat_vector_deck.py NEW.pptx [BRAND_RRGGBB]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from flat_objects import LEFT, FlatDeck

def build(out, brand=None, deck_class=FlatDeck, palette='cocoa'):
    deck = deck_class(brand=brand) if deck_class.default_palette else deck_class(brand=brand, palette=palette)
    BG, PANEL, RED, DARK, TAUPE, TAN, SAND, WHITE, OLIVE, ACCENT_TEXT, ON_ACCENT = (deck.colors[k] for k in
        ('bg', 'panel', 'red', 'dark', 'taupe', 'tan', 'sand', 'white', 'olive', 'accent_text', 'on_accent'))
    # ---------------- page 1: categories ----------------
    p=deck.page()
    p.title('市集攤位類型')
    p.text(LEFT,130,1190,40,'舊物換到新主人手上，每一類需要的場地與準備都不同',20)
    base=545
    def stall(o,cx,awning):
        o.rect(cx-78,base-190,6,190,DARK); o.rect(cx+72,base-190,6,190,DARK)
        for i in range(6): o.rect(cx-90+i*30,base-215,30,44,awning if i%2==0 else WHITE)
        o.rect(cx-90,base-80,180,80,SAND)
    cxs=[155,360,565,770,975,1180]
    # clothes
    o=p.object('衣物攤'); c=cxs[0]; stall(o,c,RED)
    o.rect(c-62,base-160,124,5,DARK)
    for dx,col in ((-48,TAUPE),(-4,RED),(40,DARK)):
        o.poly([(c+dx-18,base-155),(c+dx+18,base-155),(c+dx+26,base-132),(c+dx+14,base-128),(c+dx+14,base-92),(c+dx-14,base-92),(c+dx-14,base-128),(c+dx-26,base-132)],col)
    o=p.object('書籍攤'); c=cxs[1]; stall(o,c,TAUPE)
    x=c-62
    for w,h,col in ((20,62,RED),(16,54,DARK),(24,70,TAUPE),(18,48,WHITE),(20,66,DARK),(18,58,RED)):
        o.rect(x,base-80-h,w,h,col); x+=w+2
    o=p.object('家電攤'); c=cxs[2]; stall(o,c,DARK)
    o.rect(c-62,base-150,70,70,TAUPE); o.rect(c-52,base-140,50,30,WHITE); o.oval(c-40,base-104,16,16,DARK)
    o.poly([(c+24,base-135),(c+62,base-135),(c+52,base-160),(c+34,base-160)],RED); o.rect(c+40,base-135,6,50,DARK); o.rect(c+28,base-88,30,8,DARK)
    o=p.object('植物攤'); c=cxs[3]; stall(o,c,RED)
    for dx,r in ((-40,26),(8,34),(50,22)):
        o.oval(c+dx-r,base-122-r*1.6,r*2,r*2,TAUPE if dx==8 else OLIVE)
        o.poly([(c+dx-18,base-110),(c+dx+18,base-110),(c+dx+12,base-80),(c+dx-12,base-80)],RED)
    o=p.object('手作攤'); c=cxs[4]; stall(o,c,TAUPE)
    o.oval(c-60,base-138,58,58,RED); o.oval(c-42,base-120,22,22,SAND)
    o.poly([(c+10,base-80),(c+36,base-150),(c+62,base-80)],DARK); o.oval(c+27,base-164,18,18,RED)
    o=p.object('食物攤'); c=cxs[5]; stall(o,c,DARK)
    for dx in (-48,0,48):
        o.oval(c+dx-22,base-124,44,40,TAN); o.rect(c+dx-24,base-102,48,22,RED)
    o=p.object('地面'); o.rect(0,base,1333,7,DARK)
    for c,(a,b) in zip(cxs,[('衣物','分類、定價'),('書籍','書況標示'),('家電','通電測試'),('植物','遮陽、給水'),('手作','材料說明'),('食物','衛生登記')]):
        p.text(c-100,575,200,40,a,bold=True,align='center',title=True)
        p.text(c-100,625,200,40,b,align='center')

    # ---------------- page 2: tool flow ----------------
    p=deck.page()
    p.backdrop(560,0,773,750)
    p.title('攤位報名流程',y=60,w=440)
    p.text(LEFT,250,470,220,'看到公告後填表單，主辦整理名單，\n再回信通知，最後把日期放進行事曆。',20)
    p.text(LEFT,560,430,110,'資料在工具之間搬來搬去，\n哪一步最容易漏掉？',20,ACCENT_TEXT,True,title=True)
    o=p.object('手機公告'); o.rect(640,70,120,210,DARK); o.rect(650,86,100,178,TAN); o.oval(672,145,56,56,RED); o.poly([(692,159),(692,187),(716,173)],WHITE)
    o=p.object('報名表單'); o.rect(1010,80,220,180,WHITE,line=DARK); o.rect(1030,100,120,18,RED)
    for j in range(3): o.rect(1030,140+j*36,20,20,None,line=DARK); o.rect(1064,145+j*36,140,10,TAN)
    o=p.object('名單試算表'); o.rect(1010,360,220,150,WHITE,line=DARK); o.rect(1010,360,220,34,TAUPE)
    for j in range(1,4): o.rect(1010,394+j*29,220,3,TAN)
    for i in (1,2): o.rect(1010+i*73,394,3,116,TAN)
    o=p.object('通知信'); o.rect(640,375,200,130,WHITE,line=DARK); o.poly([(640,375),(740,450),(840,375)],TAN,line=DARK)
    o=p.object('行事曆'); o.rect(820,590,180,100,WHITE,line=DARK); o.rect(820,590,180,28,RED)
    for i in range(5):
        for j in range(2): o.rect(836+i*32,630+j*26,18,16,RED if (i,j)==(3,0) else TAN)
    for x,y,w,t in ((640,295,120,'社群公告'),(1010,275,220,'報名表單'),(1010,525,220,'名單試算表'),(640,520,200,'通知信'),(820,700,180,'行事曆')):
        p.text(x,y,w,34,t,bold=True,align='center')
    p.arrow([(770,170),(990,170)],'填寫報名'); p.text(770,128,220,34,'填寫報名',color=ACCENT_TEXT,bold=True,align='center')
    p.arrow([(1250,200),(1290,250),(1290,400),(1250,430)],'匯出名單'); p.text(1085,312,160,34,'匯出名單',color=ACCENT_TEXT,bold=True,align='center')
    p.arrow([(990,440),(860,440)],'寄送通知'); p.text(848,398,155,34,'寄送通知',color=ACCENT_TEXT,bold=True,align='center')
    p.arrow([(720,562),(720,640),(800,640)],'加入日期'); p.text(590,660,200,34,'加入日期',color=ACCENT_TEXT,bold=True,align='center')

    # ---------------- page 3: legend ----------------
    p=deck.page()
    p.title('攤位配置與確認狀態')
    p.text(LEFT,130,1190,40,'平面圖上的樣式代表每個攤位目前的狀態（示範資料）',20)
    o=p.object('場地'); o.rect(58,200,572,480,WHITE,line=DARK,line_width=3); o.rect(58,200,572,56,DARK)
    o.rect(310,672,80,12,BG)
    o.text(400,640,220,30,'入口（南側）',align='left')
    state={(0,0):'ok',(0,1):'ok',(0,2):'wait',(0,3):'ok',(1,0):'ok',(1,1):'ask',(1,2):'ok',(1,3):'wait',(2,0):'ok',(2,1):'ok',(2,2):'ask',(2,3):'ok'}
    for (r,c),st in state.items():
        x,y=105+c*128,292+r*122
        o=p.object(f'攤位{r*4+c+1}')
        if st=='ok': o.rect(x,y,100,82,RED)
        elif st=='wait': o.rect(x,y,100,82,PANEL,line=RED,line_width=4,dash=True)
        else: o.rect(x,y,100,82,TAN)
        o.text(x,y+22,100,36,'？' if st=='ask' else str(r*4+c+1),20,ON_ACCENT if st=='ok' else DARK,bold=True)
    o.text(70,212,548,36,'中庭平面',color=WHITE,bold=True)
    rows=[('ok','已確認','已繳費，保留位置',8),('wait','候補','有人取消時依序遞補',2),('ask','待回覆','已寄通知，尚未回覆',2)]
    for i,(st,a,b,n) in enumerate(rows):
        y=240+i*105; o=p.object('圖例'+a)
        if st=='ok': o.rect(690,y,44,44,RED)
        elif st=='wait': o.rect(690,y,44,44,PANEL,line=RED,line_width=4,dash=True)
        else: o.rect(690,y,44,44,TAN); 
        if st=='ask': o.text(690,y+6,44,34,'？',bold=True)
        p.text(760,y+8,150,40,a,20,ACCENT_TEXT,True,title=True); p.text(920,y+8,350,40,b)
        o=p.object('分隔'+a); o.rect(690,y+72,570,2,TAN)
    p.text(690,588,50,50,'8',28,ACCENT_TEXT,True,title=True); p.text(740,596,180,40,'個已確認')
    p.text(990,588,50,50,'4',28,bold=True,title=True); p.text(1040,596,200,40,'個尚未確定')
    return deck.save(out)


if __name__ == '__main__':
    print(build(*sys.argv[1:3]))
