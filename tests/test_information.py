import sys,unittest,copy,json,tempfile
from pathlib import Path
from pptx import Presentation
base=Path(__file__).resolve().parents[1];sys.path[:0]=[str(base/'scripts'),str(base/'examples')]
from information_engine import verify,render
from information_fixture import fixtures
from jsonschema import ValidationError
from presentation_defaults import ACTIVE

class InformationTest(unittest.TestCase):
 def setUp(self): self.chart,self.diagram,self.table=fixtures()
 def source(self,s):return {'id':s['source_id'],'data':copy.deepcopy(s['data']),'context':copy.deepcopy(s['context'])}
 def check(self,s):return verify(s,self.source(s))
 def bad(self,s):
  with self.assertRaises((ValueError,ValidationError)):self.check(s)
 def _chart_fills(self,style):
  from pptx import Presentation as P;import re,zipfile,io
  spec=copy.deepcopy(self.chart);spec['style']=style;pr=P();sl=pr.slides.add_slide(pr.slide_layouts[6]);render(sl,[0.5,0.5,6,4],spec,self.source(spec))
  b=io.BytesIO();pr.save(b);z=zipfile.ZipFile(b);x=z.read([n for n in z.namelist() if n.startswith('ppt/charts/chart') and n.endswith('.xml')][0]).decode()
  return re.findall(r'<c:dPt>.*?<a:srgbClr val="([0-9A-F]{6})"',x)
 def test_category_palette_and_brand_override(self):
  from pptx import Presentation
  from io import BytesIO
  chart=copy.deepcopy(self.chart)
  chart['data']['series'].append({'name':'Other', 'values':[15,20]})
  for style, expected in [({}, ['525252','898989']),
                          ({'palette':['643B80','268063']}, ['643B80','268063'])]:
   with self.subTest(style=style):
    chart['style']=style
    deck=Presentation()
    slide=deck.slides.add_slide(deck.slide_layouts[6])
    render(slide,[.5,.5,8,4],chart,self.source(chart))
    stream=BytesIO()
    deck.save(stream)
    series=Presentation(stream).slides[0].shapes[0].chart.series
    self.assertEqual([str(s.format.fill.fore_color.rgb) for s in series],expected)
 def test_highlight_one_focus_uses_one_accent(self):
  fills=self._chart_fills({'highlight':{'points':[0]}});self.assertEqual(fills,['146D68','9AA3AD'])
 def test_highlight_two_focus_uses_two_accents(self):
  fills=self._chart_fills({'highlight':{'points':[0,1]}});self.assertEqual(fills,['146D68','995400'])
 def test_highlight_rejects_bad_input(self):
  for style in ({'highlight':{'points':[5]}},{'highlight':{'points':[0,0]}}):
   with self.assertRaises(ValueError):self._chart_fills(style)
  with self.assertRaises(ValidationError):self._chart_fills({'highlight':{'points':[0,1,2]}})
 def test_table_plain_has_no_fill_and_filled_restores(self):
  from pptx import Presentation as P;import zipfile,io
  def xml(style):
   spec=copy.deepcopy(self.table);spec['style']=style;pr=P();sl=pr.slides.add_slide(pr.slide_layouts[6]);render(sl,[0.5,0.5,8,3],spec,self.source(spec));b=io.BytesIO();pr.save(b);return zipfile.ZipFile(b).read('ppt/slides/slide1.xml').decode()
  self.assertNotIn('<a:solidFill><a:srgbClr val="E8EEF3"',xml({}));self.assertIn('E8EEF3',xml({'table_variant':'filled'}))
 def _typo_findings(self,make):
  import tempfile;from typography_engine import audit as typo;from pptx import Presentation as P
  d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);pr=P();sl=pr.slides.add_slide(pr.slide_layouts[6]);make(sl);f=Path(d.name)/'c.pptx';pr.save(f);return typo(f)['findings']
 def test_engine_chart_is_determinate(self):
  spec=copy.deepcopy(self.chart);fs=self._typo_findings(lambda sl:render(sl,[0.5,0.5,6,4],spec,self.source(spec)))
  self.assertFalse(any(f['rule']=='chart_generated_labels_or_defaults' for f in fs),fs)
 def test_unstyled_chart_stays_unknown(self):
  from pptx.chart.data import CategoryChartData;from pptx.enum.chart import XL_CHART_TYPE;from pptx.util import Inches
  def make(sl):
   cd=CategoryChartData();cd.categories=['a','b'];cd.add_series('s',[1,2]);sl.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED,Inches(1),Inches(1),Inches(5),Inches(3),cd)
  allf=self._typo_findings(make);fs=[f for f in allf if f['rule']=='chart_generated_labels_or_defaults'];self.assertTrue(fs);self.assertIn('auto_title_possible',fs[0]['unresolved']);self.assertEqual(any(f['rule']=='chart_default_minimum_pt' for f in allf), 18 < ACTIVE['minimum_pt'])  # python-pptx default chart text is 18 pt
 def _slide_xml(self,spec,rect=(0.5,0.5,8,4)):
  from pptx import Presentation as P;import zipfile,io
  pr=P();sl=pr.slides.add_slide(pr.slide_layouts[6]);render(sl,list(rect),spec,self.source(spec));b=io.BytesIO();pr.save(b);return zipfile.ZipFile(b),sl
 def test_data_labels_native_and_determinate(self):
  spec=copy.deepcopy(self.chart);spec['data_labels']=True;spec['label_number_format']='0';z,_=self._slide_xml(spec)
  x=z.read([n for n in z.namelist() if n.startswith('ppt/charts/chart') and n.endswith('.xml')][0]).decode()
  self.assertIn('<c:showVal val="1"/>',x);self.assertIn('formatCode="0"',x)
  fs=self._typo_findings(lambda sl:render(sl,[0.5,0.5,6,4],spec,self.source(spec)));self.assertFalse(any(f['rule']=='chart_generated_labels_or_defaults' for f in fs),fs)
 def test_scatter_labels_rejected(self):
  from jsonschema import ValidationError
  spec=copy.deepcopy(self.chart);spec['data_labels']=True;spec['chart_type']='scatter'
  with self.assertRaises((ValueError,ValidationError,KeyError,TypeError)):self._slide_xml(spec)
 def test_valign_top_default_middle(self):
  spec=copy.deepcopy(self.table);z,_=self._slide_xml(spec)
  from information_engine import box
  from pptx import Presentation as P
  pr=P();sl=pr.slides.add_slide(pr.slide_layouts[6]);sh=box(sl,[1,1,3,1],'x',{'font':'Noto Sans CJK TC','font_pt':20,'style':{'valign':'top'}});sh2=box(sl,[1,3,3,1],'y',{'font':'Noto Sans CJK TC','font_pt':20})
  self.assertEqual(sh.text_frame.vertical_anchor.name if hasattr(sh.text_frame.vertical_anchor,'name') else str(sh.text_frame.vertical_anchor),'TOP');self.assertIn('MIDDLE',str(sh2.text_frame.vertical_anchor))
 def _moderated(self):
  spec=copy.deepcopy(self.diagram);spec['data']['nodes'].append({'id':'z','label':'調節 Z'});spec['data']['edges'].append({'id':'h3','from':'z','relation':'hypothesis','directed':True,'label':'H3','to_edge':'h1'})
  spec['positions']['z']=[.10,.70,.22,.23];spec['edge_labels']['h3']=[.30,.55,.13,.13];return spec
 def test_edge_to_edge_renders_extra_connector(self):
  spec=self._moderated();_,sl=self._slide_xml(spec,(0.5,0.5,10,5))
  conns=[sh for sh in sl.shapes if sh.shape_type is not None and 'CONNECTOR' in str(getattr(sh,'shape_type',''))] or [sh for sh in sl.shapes if sh._element.tag.endswith('}cxnSp')]
  self.assertEqual(len(conns),3)
 def test_to_edge_validation(self):
  for bad in ('h3','nope'):
   spec=self._moderated();spec['data']['edges'][-1]['to_edge']=bad
   with self.assertRaises(ValueError):self._slide_xml(spec,(0.5,0.5,10,5))
  spec=self._moderated();spec['data']['edges'][-1]['to']='y'
  with self.assertRaises(ValueError):self._slide_xml(spec,(0.5,0.5,10,5))
 def test_valid(self):
  for s in (self.chart,self.diagram,self.table):self.assertEqual(self.check(s)['status'],'PASS_LOCAL_CHECKS')
 def test_source_mismatch(self):
  src=self.source(self.chart);self.chart['data']['series'][0]['values'][0]=73
  with self.assertRaises(ValueError):verify(self.chart,src)
 def test_context_mismatch(self):
  src=self.source(self.chart);self.chart['context']['denominator']='130'
  with self.assertRaises(ValueError):verify(self.chart,src)
 def test_missing(self):self.chart['data']['series'][0]['values'][0]=None;self.bad(self.chart)
 def test_baseline(self):self.chart['axis']=[10,90];self.bad(self.chart)
 def test_clip(self):self.chart['axis']=[0,70];self.bad(self.chart)
 def test_small_font(self):self.chart['font_pt']=ACTIVE['minimum_pt'] - 0.01;self.bad(self.chart)
 def test_missing_context(self):del self.chart['context']['denominator'];self.bad(self.chart)
 def test_uneven_time(self):
  s=self.chart;s.update(chart_type='line',relationship='trend');s['data']={'categories':['A','B','C'],'series':[{'name':'S','values':[1,2,3]}],'time_positions':[0,1,4]};self.bad(s)
 def test_stacked(self):
  s=self.chart;s.update(chart_type='stacked',relationship='part-to-whole',axis=[0,100]);s['data']={'categories':['A'],'series':[{'name':'Y','values':[72]},{'name':'N','values':[18]}]};s['context'].update(exclusive=True,common_denominator=True,total=90);self.check(s);s['context']['total']=130;self.bad(s)
 def test_uncertainty(self):self.chart['context']['uncertainty_required']=True;self.bad(self.chart)
 def test_endpoint(self):self.diagram['data']['edges'][0]['to']='unknown';self.bad(self.diagram)
 def test_hypothesis(self):self.diagram['data']['edges'][0]['label']='proven';self.bad(self.diagram)
 def test_node_collision(self):self.diagram['positions']['m']=self.diagram['positions']['x'];self.bad(self.diagram)
 def test_table_ragged(self):self.table['data']['rows'][0].pop();self.bad(self.table)
 def test_native_roundtrip(self):
  r=Presentation()
  for s in (self.chart,self.diagram,self.table):render(r.slides.add_slide(r.slide_layouts[6]),(.5,1,9,4),s,self.source(s))
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'a.pptx';r.save(p);rr=Presentation(p);ch=rr.slides[0].shapes[0].chart;self.assertEqual(list(ch.series[0].values),[72,18]);self.assertEqual([c.label for c in ch.plots[0].categories],['已編目','待編目']);self.assertEqual(ch.value_axis.minimum_scale,0);self.assertEqual(rr.slides[2].shapes[0].table.cell(1,2).text,'80%');self.assertEqual(sum('cxnSp' in sh._element.tag for sh in rr.slides[1].shapes),2)
 def test_line_scatter_native(self):
  for typ,rel,data in [('line','trend',{'categories':['A','B'],'series':[{'name':'S','values':[1,2]}],'time_positions':[0,1]}),('scatter','association',{'series':[{'name':'S','points':[[1,2],[2,3]]}]})]:
   s=copy.deepcopy(self.chart);s.update(chart_type=typ,relationship=rel,data=data);s['context']['x_unit']='time';r=Presentation();render(r.slides.add_slide(r.slide_layouts[6]),(.5,1,9,4),s,self.source(s))
if __name__=='__main__':unittest.main()
