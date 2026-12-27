import sys,json
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches,Pt
base=Path(__file__).resolve().parents[1];sys.path.insert(0,str(base/'scripts'))
from information_engine import render,box
from layout_engine import compile_page

def fixtures():
    chart={'categories':['已編目','待編目'],'series':[{'name':'筆數','values':[72,18]}]}
    ctx={'unit':'筆數','population':'展品清冊','period':'示例期間','denominator':'90 筆展品清冊；排除封存 40 筆'}
    nodes=[{'id':'x','label':'變數 X'},{'id':'m','label':'中介 M'},{'id':'y','label':'結果 Y'}]
    edges=[{'id':'h1','from':'x','to':'m','relation':'hypothesis','directed':True,'label':'H1'},{'id':'h2','from':'m','to':'y','relation':'hypothesis','directed':True,'label':'H2'}]
    table={'columns':['狀態','筆數','占展品清冊比例'],'rows':[['已編目','72','80%'],['待編目','18','20%'],['合計','90','100%']]}
    common={'font':'Noto Sans CJK TC','font_pt':20}
    return [dict(common,kind='chart',source_id='collection-chart',context=ctx,data=chart,relationship='comparison',chart_type='bar',axis=[0,90]),dict(common,kind='diagram',source_id='illustrative-model',context={'status':'假設，非已證實關係'},data={'nodes':nodes,'edges':edges},relationship='research-model',positions={'x':[.02,.35,.22,.23],'m':[.39,.35,.22,.23],'y':[.76,.35,.22,.23]},edge_labels={'h1':[.25,.20,.13,.13],'h2':[.62,.20,.13,.13]}),dict(common,kind='table',source_id='collection-table',context=ctx,data=table,relationship='comparison',weights=[2,1,2],alignments=['left','right','right'])]

def build(out):
    out.mkdir(parents=True,exist_ok=True)
    r=Presentation();r.slide_width=Inches(13.333);r.slide_height=Inches(7.5);reports=[]
    titles=['展品清冊的確認狀態','研究模型與待驗證關係','展品清冊的數值與比例']
    notes=['合成資料｜分母為 90 筆展品清冊，不含 40 筆封存紀錄。','合成研究模型｜箭頭表示假設，並非已證實的因果關係。','合成資料｜72 ÷ 90 = 80%；18 ÷ 90 = 20%。']
    sources=[];specs=fixtures()
    # Independent fixture declaration, not external verified evidence.
    for i,s in enumerate(specs):
        source={'id':s['source_id'],'data':s['data'],'context':s['context']};sources.append(source)
        page={'version':'page-1','page_id':str(i+1),'canvas':[13.333,7.5],'margins':[.5,.5,.5,.5],'regions':[],'objects':[{'id':'title','kind':'text','role':'title','region':'safe','rect':[0,0,12.333,.8],'font_pt':36,'text':titles[i]},{'id':'visual','kind':s['kind'],'role':'body','region':'safe','rect':[.3,1.2,11.733,4.3],'payload_ref':s['source_id']},{'id':'note','kind':'text','role':'source','region':'safe','rect':[0,5.8,12.333,.7],'font_pt':20,'text':notes[i]}]}
        plan=compile_page(page);assert plan['status']=='PASS_GEOMETRY_ONLY',plan
        slide=r.slides.add_slide(r.slide_layouts[6]);
        for o in plan['objects']:
            if o['kind']=='text':box(slide,o['absolute_rect'],o['text'],dict(s,font_pt=o['font_pt']))
            else:reports.append({'page':i+1,'geometry':plan,'information':render(slide,o['absolute_rect'],s,source)})
    r.save(out/'information-fixture.pptx');(out/'specs.json').write_text(json.dumps(specs,ensure_ascii=False,indent=2));(out/'sources.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2));(out/'plans.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2))
if __name__=='__main__':build(Path(sys.argv[1]))
