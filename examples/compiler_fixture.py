import sys,json,copy
from pathlib import Path
from PIL import Image,ImageDraw
BASE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE/'scripts'));sys.path.insert(0,str(BASE/'examples'))
from pptx_compiler import compile_deck
from information_fixture import fixtures
from asset_engine import sha

def fixture(root):
 root=Path(root);root.mkdir(parents=True,exist_ok=True)
 (root/'vector.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="800" height="600" viewBox="0 0 800 600"><rect width="800" height="600" fill="#ffffff"/><circle cx="400" cy="300" r="185" fill="#244E78"/><path d="M260 300 L370 410 L560 190" fill="none" stroke="#ffffff" stroke-width="35"/></svg>')
 frames=[]
 for x in (90,220,350):
  im=Image.new('RGB',(480,360),'white');ImageDraw.Draw(im).rectangle((x,125,x+75,200),fill='#244E78');frames.append(im)
 frames[0].save(root/'motion.gif',save_all=True,append_images=frames[1:],duration=[100,200,300],loop=0)
 frames[0].save(root/'raster.png')
 assets=[];placements=[];pages=[];infos=fixtures();sources=[]
 def obj(id,kind,rect,**kw):return dict(id=id,kind=kind,role='body' if id!='title' else 'title',region='safe',rect=rect,**kw)
 def page(id,title,objects):return dict(version='page-1',page_id=id,canvas=[13.333,7.5],margins=[.5]*4,regions=[],objects=[obj('title','text',[0,0,12.333,.8],font_pt=28,text=title)]+objects)
 for i,s in enumerate(infos):
  s['id']='info'+str(i);sources.append(dict(id=s['source_id'],data=copy.deepcopy(s['data']),context=copy.deepcopy(s['context'])));pages.append(page('p'+str(i+1),['展品清冊確認狀態','研究模型：待驗證的中介關係','展品清冊數值與比例'][i],[obj('visual',s['kind'],[.3,1.2,11.7,4.3],payload_ref=s['id']),obj('note','text',[0,5.8,12.3,.6],font_pt=20,text='合成工程測試資料，非實際研究結果。')]))
 for i,(id,f) in enumerate([('vector','vector.svg'),('motion','motion.gif'),('raster','raster.png')]):
  a=dict(id=id,file=f,sha256=sha(root/f),origin='original',source='synthetic fixture',rights=dict(status='cleared',basis='original fixture',reference='compiler_fixture.py'),role='explanation');
  if id=='motion':a['poster_frame']=0
  assets.append(a);placements.append(dict(page_id='p4',object_id=id,asset_id=id,inches=[3.8,2.85],mode='contain',purpose='format integration'))
 pages.append(page('p4','素材格式：向量、動畫與點陣',[obj(id,'image',[i*4.1,1.7,3.8,2.85],payload_ref=id) for i,id in enumerate(('vector','motion','raster'))]+[obj('note','text',[0,5,12.3,.7],font_pt=20,text='SVG / GIF / PNG｜動畫播放與向量保真仍需 Office 驗證。')]))
 pages.append(page('p5','自由構圖：原生幾何物件',[obj('rect','shape',[.5,2,4,2],payload_ref='block'),obj('ellipse','custom',[7,1.7,2.6,2.6],payload_ref='circle'),obj('note','text',[0,5.3,12.3,.7],font_pt=20,text='原生矩形與橢圓；此頁僅為工程介面測試。')]))
 source_files=[]
 for source in sources:
  f=source['id']+'.json';(root/f).write_text(json.dumps(source,ensure_ascii=False,indent=2));source['file']=f;source_files.append(dict(file=f,sha256=sha(root/f)))
 return dict(version='deck-1',contract=dict(mode='new_deck',content_authority='approved_spec'),font='Noto Sans CJK TC',manifest=[dict(file=a['file'],sha256=a['sha256']) for a in assets]+source_files,pages=pages,sources=sources,information=infos,assets=dict(assets=assets,placements=placements,briefs=[],review_ppi=150,similarity_review_distance=.12),custom=[dict(id='block',type='rect',fill='244E78'),dict(id='circle',type='ellipse',fill='B5C7D8',semantic_reason='geometry fixture')],notes={'p2':'Synthetic research hypothesis; not actual evidence.'})
if __name__=='__main__':
 root=Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=False);s=fixture(root);(root/'deck-spec.json').write_text(json.dumps(s,ensure_ascii=False,indent=2));report=compile_deck(s,root,root/'compiler-fixture.pptx');(root/'compile-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
