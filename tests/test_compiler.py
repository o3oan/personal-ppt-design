import copy,io,sys,tempfile,unittest,zipfile,json
from pathlib import Path
from PIL import Image
from pptx import Presentation
from lxml import etree as E
base=Path(__file__).resolve().parents[1];sys.path[:0]=[str(base/'scripts'),str(base/'examples')]
from compiler_fixture import fixture
from pptx_compiler import compile_deck
from asset_engine import sha
from convert_media import convert
from presentation_defaults import ACTIVE

class CompilerTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.s=fixture(self.root);self.out=self.root/'out.pptx'
 def run_compile(self):return compile_deck(self.s,self.root,self.out)
 def rejects(self):
  with self.assertRaises((ValueError,KeyError)):self.run_compile()
  self.assertFalse(self.out.exists())
 def test_native_objects_notes(self):
  report=self.run_compile();r=Presentation(self.out);self.assertEqual(len(r.slides),5);self.assertTrue(any(x.has_chart for x in r.slides[0].shapes));self.assertTrue(any(x.has_table for x in r.slides[2].shapes));self.assertIn('Synthetic research',r.slides[1].notes_slide.notes_text_frame.text);self.assertEqual(report['status'],'REVIEW_REQUIRED');self.assertEqual(len(report['records']),18)
 def test_svg_relationship_and_original(self):
  self.run_compile()
  with zipfile.ZipFile(self.out) as z:
   p=[x for x in z.namelist() if x.endswith('.svg')];self.assertEqual(len(p),1);self.assertEqual(z.read(p[0]),(self.root/'vector.svg').read_bytes());root=E.fromstring(z.read('ppt/slides/slide4.xml'));rel=E.fromstring(z.read('ppt/slides/_rels/slide4.xml.rels'));blip=root.xpath('//*[local-name()="svgBlip"]')[0];rid=next(iter(blip.attrib.values()));self.assertTrue(any(x.get('Id')==rid and x.get('Target')=='../media/'+Path(p[0]).name for x in rel));self.assertIn(b'image/svg+xml',z.read('[Content_Types].xml'))
 def test_gif_exact_and_timing(self):
  self.run_compile()
  with zipfile.ZipFile(self.out) as z:
   data=z.read(next(n for n in z.namelist() if n.endswith('.gif')));self.assertEqual(data,(self.root/'motion.gif').read_bytes());im=Image.open(io.BytesIO(data));self.assertEqual(im.n_frames,3);d=[]
   for i in range(im.n_frames):im.seek(i);d.append(im.info['duration'])
   self.assertEqual(d,[100,200,300]);self.assertEqual(im.info['loop'],0)
 def test_manifest_changed(self):
  (self.root/'vector.svg').write_text('changed');self.rejects()
 def test_missing_manifest(self):
  self.s['manifest'].pop();self.rejects()
 def test_mismatched_information(self):
  self.s['information'][0]['data']['series'][0]['values'][0]=999;self.rejects()
 def test_bad_geometry(self):
  self.s['pages'][0]['objects'][1]['rect'][0]=100;self.rejects()
 def test_low_font(self):
  self.s['pages'][0]['objects'][0]['font_pt']=ACTIVE['minimum_pt'] - 0.01;self.rejects()
 def test_unsupported_motion_no_flatten(self):
  a=self.s['assets']['assets'][1];p=self.root/'motion.png';frames=[]
  with Image.open(self.root/'motion.gif') as im:
   for i in range(im.n_frames):im.seek(i);frames.append(im.convert('RGBA'))
  frames[0].save(p,save_all=True,append_images=frames[1:],duration=[100,200,300],loop=0);a.update(file=p.name,sha256=sha(p));self.s['manifest'][1]=dict(file=p.name,sha256=sha(p));self.rejects()
 def test_overwrite_refused(self):
  self.out.write_bytes(b'old');
  with self.assertRaises(ValueError):self.run_compile()
  self.assertEqual(self.out.read_bytes(),b'old')
 def test_orphan_placement(self):
  self.s['assets']['placements'][0]['page_id']='absent';self.rejects()
 def test_crop_readback(self):
  u=self.s['assets']['placements'][2];u['crop']=[.1,.1,.9,.9];self.run_compile();r=Presentation(self.out);pic=next(x for x in r.slides[3].shapes if x.name.startswith('p4/raster/'));self.assertAlmostEqual(pic.crop_left,.1,places=4);self.assertAlmostEqual(pic.crop_bottom,.1,places=4)
 def test_source_snapshot_mismatch(self):
  self.s['sources'][0]['data']['series'][0]['values'][0]=999;self.s['information'][0]['data']['series'][0]['values'][0]=999;self.rejects()
 def test_pdf_svg_conversion(self):
  import fitz
  p=self.root/'test.pdf';q=self.root/'test.svg'
  with fitz.open() as d:
   pg=d.new_page(width=200,height=150);pg.draw_rect(fitz.Rect(20,20,100,90),color=(0,0,0),fill=(.2,.3,.4));d.save(p)
  h=sha(p);r=convert(p,q,consent=True,reason='fixture');self.assertEqual(sha(p),h);self.assertEqual(r['derivative_media']['kind'],'vector')
 def test_apng_gif_conversion(self):
  p=self.root/'test.png';q=self.root/'test.gif';frames=[]
  with Image.open(self.root/'motion.gif') as im:
   for i in range(im.n_frames):im.seek(i);frames.append(im.convert('RGB'))
  frames[0].save(p,save_all=True,append_images=frames[1:],duration=[100,200,300],loop=0)
  r=convert(p,q,consent=True,reason='fixture',gif_loop=0);self.assertEqual(r['derivative_media']['durations_ms'],[100,200,300])
 def test_conversion_permission(self):
  with self.assertRaises(ValueError):convert(self.root/'vector.svg',self.root/'test.png')
 def test_static_webp_png(self):
  p=self.root/'test.webp';q=self.root/'test.png'
  with Image.open(self.root/'raster.png') as im:im.save(p,lossless=True)
  r=convert(p,q,consent=True,reason='fixture');self.assertEqual(r['normalized_preview_mae'],[0.0])
 def test_project_appearance(self):
  self.s['appearance']={'page_backgrounds':{'p5':'F2F2F2'},'text_styles':{'p5/title':{'text_color':'8C3D36','bold':True,'align':'center'}}};self.s['information'][0]['style']={'palette':['8C3D36']};self.run_compile();r=Presentation(self.out);slide=r.slides[4];self.assertEqual(str(slide.background.fill.fore_color.rgb),'F2F2F2');self.assertEqual(str(slide.shapes[0].text_frame.paragraphs[0].runs[0].font.color.rgb),'8C3D36');self.assertTrue(slide.shapes[0].text_frame.paragraphs[0].runs[0].font.bold)
 def test_animated_webp_gif_conversion(self):
  p=self.root/'test.webp';q=self.root/'test.gif';frames=[]
  with Image.open(self.root/'motion.gif') as im:
   for i in range(im.n_frames):im.seek(i);frames.append(im.convert('RGB'))
  frames[0].save(p,save_all=True,append_images=frames[1:],duration=[100,200,300],loop=0,lossless=True)
  r=convert(p,q,consent=True,reason='fixture',gif_loop=0);self.assertEqual(r['derivative_media']['durations_ms'],[100,200,300])
 def replace_chart(self,typ,rel,data,context,axis):
  i=self.s['information'][0];i.update(chart_type=typ,relationship=rel,data=data,context=context,axis=axis);src=self.s['sources'][0];src.update(data=copy.deepcopy(data),context=copy.deepcopy(context));p=self.root/src['file'];p.write_text(json.dumps({k:v for k,v in src.items() if k!='file'}));next(x for x in self.s['manifest'] if x['file']==src['file'])['sha256']=sha(p);return self.run_compile()
 def test_line_readback(self):
  ctx=copy.deepcopy(self.s['information'][0]['context']);d={'categories':['A','B','C'],'time_positions':[1,2,3],'series':[{'name':'Series','values':[10,20,30]}]};self.replace_chart('line','trend',d,ctx,[0,40])
 def test_stacked_readback(self):
  ctx=copy.deepcopy(self.s['information'][0]['context']);ctx.update(exclusive=True,common_denominator=True,total=100);d={'categories':['A','B'],'series':[{'name':'X','values':[20,40]},{'name':'Y','values':[80,60]}]};self.replace_chart('stacked','part-to-whole',d,ctx,[0,100])
 def test_scatter_readback(self):
  ctx=copy.deepcopy(self.s['information'][0]['context']);ctx['x_unit']='X';d={'series':[{'name':'Series','points':[[1,2],[3,4],[5,6]]}]};self.replace_chart('scatter','association',d,ctx,[0,10])
class ProductionPathAndBuilder(unittest.TestCase):
 def good(self,path='compiler'):
  chk={k:{'status':'PASS','evidence':'e'} for k in ('sources','fonts','content_protection','render','g1','g2','g3','g4')}
  r={'path':path,'tools':[{'name':'pptx_compiler','version':'deck-1','purpose':'build'}],'checks':chk}
  if path!='compiler':r.update(reason='need top-anchored free layout',selection_basis=['composition_freedom'],compiler_unsupported=['free-form annotation layer'])
  if path=='hybrid':r['pages_by_path']={'compiler':[1,2],'direct':[3]}
  return r
 def test_compiler_record_ok(self):
  from production_path import validate;self.assertEqual(validate(self.good())['status'],'RECORD_COMPLETE')
 def test_direct_needs_reason_features_tools(self):
  from production_path import validate;r=self.good('direct');self.assertEqual(validate(r)['status'],'RECORD_COMPLETE')
  for k in ('reason','selection_basis','compiler_unsupported'):
   b=copy.deepcopy(r);b.pop(k);self.assertEqual(validate(b)['status'],'INVALID',k)
  b=copy.deepcopy(r);b['tools']=[{'name':'python-pptx'}];self.assertEqual(validate(b)['status'],'INVALID')
 def test_alternative_path_cannot_skip_qa(self):
  from production_path import validate;r=self.good('direct');r['checks'].pop('g4');self.assertEqual(validate(r)['status'],'INVALID')
  r=self.good('direct');r['checks']['render']={'status':'NOT RUN'};self.assertEqual(validate(r)['status'],'INVALID')
  r=self.good('direct');r['checks']['render']={'status':'NOT RUN','reason':'no renderer on this host'};v=validate(r);self.assertEqual(v['status'],'RECORD_COMPLETE');self.assertTrue(v['not_run'])
 def test_hybrid_needs_page_split(self):
  from production_path import validate;r=self.good('hybrid');self.assertEqual(validate(r)['status'],'RECORD_COMPLETE');r['pages_by_path']={'compiler':[1]};self.assertEqual(validate(r)['status'],'INVALID')
 def test_spec_builder_compiles(self):
  from spec_builder import Deck
  d=Deck(Path(tempfile.mkdtemp())/'proj','Noto Sans CJK TC');self.addCleanup(lambda:__import__('shutil').rmtree(d.root.parent,ignore_errors=True))
  d.source('s1',{'categories':['已編目','待編目'],'series':[{'name':'筆數','values':[72,18]}]},{'unit':'筆數','population':'展品清冊','period':'示例期間','denominator':'90 筆展品清冊；排除封存 40 筆'})
  d.chart('c1','s1','bar',[0,90],style={'highlight':{'points':[0]}},data_labels=True)
  t,h=d.Tf('p1','title','標題',0,0,12.3,28,'title');d.page('p1',[t,d.V('chart1','chart','c1',[0,1.4,8,4.5])])
  spec=d.write();out=d.root.parent/'out.pptx';rep=compile_deck(json.loads(spec.read_text()),d.root,out);self.assertTrue(out.exists());self.assertEqual(len(Presentation(out).slides),1)
class NegativeBarFlag(unittest.TestCase):
 def mk(self,vals):
  from pptx.chart.data import CategoryChartData
  from pptx.enum.chart import XL_CHART_TYPE
  from pptx.util import Inches
  d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);pr=Presentation();sl=pr.slides.add_slide(pr.slide_layouts[6]);cd=CategoryChartData();cd.categories=['a','b'];cd.add_series('s',vals)
  sl.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED,Inches(1),Inches(1),Inches(6),Inches(4),cd);f=Path(d.name)/'x.pptx';pr.save(f);return f
 def test_negative_bar_values_flagged(self):
  from qa_engine import audit
  r=audit(self.mk([5,-3]));rows=[f for f in r['findings'] if f['rule']=='negative_value_render_unverified'];self.assertEqual(len(rows),1);self.assertEqual(rows[0]['status'],'REVIEW')
  self.assertEqual([f for f in audit(self.mk([5,3]))['findings'] if f['rule']=='negative_value_render_unverified'],[])
class CategoryLabelFit(unittest.TestCase):
 def mk(self,n,w):
  from pptx.chart.data import CategoryChartData
  from pptx.enum.chart import XL_CHART_TYPE
  from pptx.util import Inches,Pt
  d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);pr=Presentation();sl=pr.slides.add_slide(pr.slide_layouts[6]);cd=CategoryChartData();cd.categories=[f'{k}月' for k in range(1,n+1)];cd.add_series('s',list(range(n)))
  g=sl.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS,Inches(.5),Inches(1),Inches(w),Inches(4),cd);g.chart.category_axis.tick_labels.font.size=Pt(20);f=Path(d.name)/'x.pptx';pr.save(f);return f
 def test_crowded_flagged_and_wide_not(self):
  from qa_engine import audit
  rule=lambda r:[f for f in r['findings'] if f['rule']=='chart_category_label_fit_candidate']
  self.assertEqual(len(rule(audit(self.mk(12,7.7)))),1);self.assertEqual(rule(audit(self.mk(12,12.3))),[]);self.assertEqual(rule(audit(self.mk(4,7.7))),[])
class TableOnlyCentering(unittest.TestCase):
 def mk(self,left,with_text=False):
  from pptx.util import Inches
  d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);pr=Presentation();pr.slide_width=Inches(13.333);pr.slide_height=Inches(7.5);sl=pr.slides.add_slide(pr.slide_layouts[6])
  sl.shapes.add_textbox(Inches(.5),Inches(.4),Inches(12),Inches(.8)).text_frame.text='標題'
  sl.shapes.add_table(3,2,Inches(left),Inches(1.5),Inches(6),Inches(2)).table
  sl.shapes.add_textbox(Inches(.5),Inches(6.3),Inches(12),Inches(.5)).text_frame.text='來源'
  if with_text:sl.shapes.add_textbox(Inches(7.5),Inches(1.5),Inches(5),Inches(2)).text_frame.text='說明文字'
  f=Path(d.name)/'x.pptx';pr.save(f);return f
 def test_rule(self):
  from qa_engine import audit
  rule=lambda r:[f for f in r['findings'] if f['rule']=='table_only_page_alignment_candidate']
  self.assertEqual(len(rule(audit(self.mk(.5)))),1);self.assertEqual(rule(audit(self.mk(3.667))),[]);self.assertEqual(rule(audit(self.mk(.5,True))),[])
 def test_centered_helper(self):
  from spec_builder import Deck
  d=Deck(Path(tempfile.mkdtemp())/'p','Noto Sans CJK TC');self.addCleanup(lambda:__import__('shutil').rmtree(d.root.parent,ignore_errors=True));self.assertAlmostEqual(d.centered(8.5),(13.333-1-8.5)/2,3)
class OutputChecks(unittest.TestCase):
 def deck(self,name='proj'):
  from spec_builder import Deck
  d=Deck(Path(tempfile.mkdtemp())/name,'Noto Sans CJK TC');self.addCleanup(lambda:__import__('shutil').rmtree(d.root.parent,ignore_errors=True));return d
 def build(self,d):
  spec=d.write();out=d.root.parent/'o.pptx';compile_deck(json.loads(spec.read_text()),d.root,out);return out
 def test_unlabeled_flow_edges_and_error_messages(self):
  d=self.deck();nodes=[{'id':k,'label':l} for k,l in(('a','盤點'),('b','試辦'),('c','量測'))]
  d.source('f',{'nodes':nodes,'edges':[{'id':'e1','from':'a','to':'b','relation':'flow','directed':True},{'id':'e2','from':'b','to':'c','relation':'flow','directed':True}]},{'status':'x'})
  d.diagram('d','f','process',{'a':[0,.3,.2,.4],'b':[.4,.3,.2,.4],'c':[.8,.3,.2,.4]})
  t,_=d.Tf('p1','t','流程',0,0,12,28,'title');d.page('p1',[t,d.V('dg','diagram','d',[0,1.3,12,2.5])]);self.assertTrue(self.build(d).exists())
  with self.assertRaises(ValueError) as c:d.diagram('d2','f','sequence',{},{})
  self.assertIn('allowed',str(c.exception))
  with self.assertRaises(ValueError) as c:d.chart('c1','f','pie',[0,1])
  self.assertIn('allowed',str(c.exception))
 def test_absolute_stacked_and_series_highlight(self):
  d=self.deck();d.source('m',{'categories':['甲','乙'],'series':[{'name':'空調','values':[230,150]},{'name':'照明','values':[140,95]},{'name':'其他','values':[123,140]}]},{'unit':'千度','population':'x','period':'y','denominator':'z','exclusive':True,'common_denominator':True})
  d.chart('c','m','stacked',[0,500],style={'highlight_series':{'names':['空調']}})
  t,_=d.Tf('p1','t','堆疊',0,0,12,28,'title');d.page('p1',[t,d.V('ch','chart','c',[0,1.2,8,4.4])]);out=self.build(d)
  import zipfile,re
  x=zipfile.ZipFile(out).read('ppt/charts/chart1.xml').decode();cols=re.findall(r'<c:ser>.*?<a:srgbClr val="([0-9A-F]{6})"',x,re.S);self.assertEqual(cols[0],'146D68');self.assertEqual(len(set(cols[1:])),2);self.assertNotIn('8C3D36',cols)
  d2=self.deck('p2');d2.source('m',{'categories':['甲'],'series':[{'name':'a','values':[1]}]},{'unit':'u','population':'x','period':'y','denominator':'z'})
  with self.assertRaises(ValueError):d2.chart('c','m','stacked',[0,2])
 def test_asset_inches_derived_and_table_auto_weights(self):
  d=self.deck();(d.root/'i.png').write_bytes(__import__('base64').b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=='))
  with self.assertRaises(ValueError):d.asset('x','i.png','illustration','s','p1','img',rights_basis='b')
  d.add_file('i.png');d.asset('x','i.png','context','author','p1','img',purpose='t',rights_basis='original');t,_=d.Tf('p1','t','圖',0,0,12,28,'title');d.page('p1',[t,d.V('img','image','x',[0,1.3,4,4])]);d.write()
  self.assertEqual(d.placements[0]['inches'],[4,4])
  w=d.auto_weights({'columns':['措施','期間'],'rows':[['空調時段調整','下一學年第一學期'],['LED 照明汰換','下一學年']]});self.assertGreater(w[0],6*20/72);self.assertGreater(w[1],8*20/72)
 def test_table_orphan_wrap_flag(self):
  from qa_engine import audit
  from pptx.util import Inches
  def mk(width,text):
   d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);pr=Presentation();sl=pr.slides.add_slide(pr.slide_layouts[6]);g=sl.shapes.add_table(2,1,Inches(1),Inches(1),Inches(width),Inches(1.5));g.table.cell(1,0).text=text
   for r in g.table.rows:
    for p in r.cells[0].text_frame.paragraphs:
     for rn in p.runs:rn.font.size=__import__('pptx').util.Pt(20)
   f=Path(d.name)/'x.pptx';pr.save(f);return f
  rule=lambda r:[f for f in r['findings'] if f['rule']=='table_cell_orphan_wrap_candidate']
  self.assertEqual(len(rule(audit(mk(1.9,'空調時段調整')))),1);self.assertEqual(rule(audit(mk(3.5,'空調時段調整'))),[])
if __name__=='__main__':unittest.main()
