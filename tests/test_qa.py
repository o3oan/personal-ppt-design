from unittest.mock import patch
import sys,tempfile,unittest,copy,json
from pathlib import Path
from PIL import Image,ImageDraw
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.enum.shapes import MSO_SHAPE
BASE=Path(__file__).resolve().parents[1];sys.path[:0]=[str(BASE/'scripts'),str(BASE/'examples')]
from qa_engine import audit,optical,sha,digest,side_balance
from qa_repair import propose,protected_compare
from qa_review import adjudicate
from compiler_fixture import fixture
from presentation_defaults import ACTIVE, resolve as preset_values

class QATests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
 def deck(self,name='deck.pptx',size=20,rounded=False,overlap=False,text='A sufficiently long synthetic text'):
  r=Presentation();s=r.slides.add_slide(r.slide_layouts[6]);box=s.shapes.add_textbox(Inches(1),Inches(1),Inches(5),Inches(1));p=box.text_frame.paragraphs[0];run=p.add_run();run.text=text;run.font.size=Pt(size);run.font.name='Noto Sans CJK TC'
  if rounded:s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,Inches(1 if overlap else 6),Inches(1),Inches(2),Inches(1))
  dest=self.root/name;r.save(dest);return dest
 def test_small_text(self):
  r=audit(self.deck(size=ACTIVE['minimum_pt'] - 0.01));self.assertEqual(r['status'],'FAIL');self.assertTrue(any(f['rule']=='type_minimum_pt' for f in r['findings']))
 def test_round_candidate(self):
  r=audit(self.deck(rounded=True));self.assertTrue(any(f['rule']=='rounded_container_candidate' and f['object_id'] for f in r['findings']));self.assertNotEqual(r['status'],'PASS')
 def test_overlap(self):self.assertTrue(any(f['rule']=='actual_bbox_overlap_candidate' for f in audit(self.deck(rounded=True,overlap=True))['findings']))
 def test_corrupt(self):
  p=self.root/'bad.pptx';p.write_bytes(b'invalid');self.assertEqual(audit(p)['gates']['G4'],'FAIL')
 def test_no_render_no_gate_pass(self):self.assertEqual(audit(self.deck())['render_check'],'NOT RUN')
 def test_missing_render(self):self.assertEqual(audit(self.deck(),self.root)['render_check'],'FAIL')
 def test_unbound_render(self):
  p=self.deck();Image.new('RGB',(100,100),'white').save(self.root/'page-1.png');self.assertEqual(audit(p,self.root)['render_check'],'NOT RUN')
 def test_top_heavy(self):
  im=Image.new('RGB',(200,100),'white');ImageDraw.Draw(im).rectangle((10,10,190,25),fill='black');p=self.root/'p.png';im.save(p);self.assertEqual(optical(p)['status'],'REVIEW')
 def test_centered_body(self):
  im=Image.new('RGB',(200,100),'white');d=ImageDraw.Draw(im);d.rectangle((10,2,190,12),fill='black');d.rectangle((30,45,170,70),fill='black');p=self.root/'p.png';im.save(p);self.assertEqual(optical(p,[0,.2,1,.8])['status'],'LOCAL_SIGNAL_CLEAR')
 def test_sparse_centered_body(self):
  im=Image.new('RGB',(200,100),'white');ImageDraw.Draw(im).rectangle((30,45,170,54),fill='black');p=self.root/'sparse.png';im.save(p);self.assertEqual(optical(p)['status'],'LOCAL_SIGNAL_CLEAR')
 def test_asymmetric_bottom_blank(self):
  im=Image.new('RGB',(200,100),'white');ImageDraw.Draw(im).rectangle((30,15,170,55),fill='black');p=self.root/'asym.png';im.save(p);self.assertEqual(optical(p)['status'],'REVIEW')
 def test_reproducible_generated_chart_dependencies(self):
  import time
  from pptx_compiler import compile_deck
  from inspect_pptx import inspect
  s=fixture(self.root);a=self.root/'a.pptx';b=self.root/'b.pptx';compile_deck(s,self.root,a);time.sleep(1.1);compile_deck(s,self.root,b)
  self.assertEqual([x['dependencies'] for x in inspect(a)['slides']],[x['dependencies'] for x in inspect(b)['slides']])
 def test_compact_near_center(self):
  im=Image.new('RGB',(200,100),'white');ImageDraw.Draw(im).rectangle((30,41,170,46),fill='black');p=self.root/'near.png';im.save(p);self.assertEqual(optical(p)['status'],'LOCAL_SIGNAL_CLEAR')
 def test_protected_changed(self):self.assertEqual(protected_compare(self.deck('a.pptx'),self.deck('b.pptx',text='changed'),[1])['status'],'FAIL')
 def test_protected_no_pixels(self):
  p=self.deck();self.assertEqual(protected_compare(p,p,[1])['status'],'NOT RUN')
 def proposal(self,s):return {'authorized':True,'spec_sha256':digest(s),'deck_sha256':'abc','reason':'test','allowed_pages':['p1'],'moves':[{'page_id':'p1','object_id':'visual','dx':0,'dy':.05}]}
 def test_authorized_translation(self):
  s=fixture(self.root);p=self.proposal(s);r=propose(s,p,'abc');self.assertEqual(r['pages'][1:],s['pages'][1:]);self.assertEqual(r['pages'][0]['objects'][0],s['pages'][0]['objects'][0]);self.assertEqual(r['information'],s['information']);self.assertNotEqual(r,s)
 def test_unapproved(self):
  s=fixture(self.root);p=self.proposal(s);p['authorized']=False
  with self.assertRaises(ValueError):propose(s,p,'abc')
 def test_wrong_hash(self):
  s=fixture(self.root)
  with self.assertRaises(ValueError):propose(s,self.proposal(s),'wrong')
 def test_title_move(self):
  s=fixture(self.root);p=self.proposal(s);p['moves'][0]['object_id']='title'
  with self.assertRaises(ValueError):propose(s,p,'abc')
 def test_bad_geometry(self):
  s=fixture(self.root);p=self.proposal(s);p['moves'][0]['dy']=100
  with self.assertRaises(ValueError):propose(s,p,'abc')
 def test_review_cannot_clear_hard_fail(self):
  r=audit(self.deck(size=ACTIVE['minimum_pt'] - 1));review={'artifact_sha256':r['artifact_sha256'],'report_sha256':digest(r),'gates':{},'findings':{f['id']:{'decision':'resolved','reason':'x','evidence':'x'} for f in r['findings']}};self.assertEqual(adjudicate(r,review)['status'],'FAIL')
 def test_review_requires_evidence(self):
  r=audit(self.deck());review={'artifact_sha256':r['artifact_sha256'],'report_sha256':digest(r),'gates':{'G1':{'status':'PASS'}}}
  with self.assertRaises(ValueError):adjudicate(r,review)

class SideBalanceTests(unittest.TestCase):
 def test_side_balance(self):
  import tempfile
  from PIL import Image,ImageDraw
  d=Path(tempfile.mkdtemp())
  def mk(name,boxes):
   im=Image.new('RGB',(400,225),'white');dr=ImageDraw.Draw(im)
   for b in boxes:dr.rectangle(b,fill='black')
   p=d/name;im.save(p);return p
  self.assertEqual(side_balance(mk('left.png',[(20,70,200,190)]))['status'],'REVIEW')
  self.assertEqual(side_balance(mk('ok.png',[(20,60,190,190),(230,60,380,190)]))['status'],'LOCAL_SIGNAL_CLEAR')
  r=side_balance(mk('high.png',[(20,60,190,190),(230,60,380,110)]))
  self.assertEqual(r['status'],'REVIEW');self.assertIn('side_by_side_columns_not_vertically_balanced',r['reasons'])
  self.assertEqual(side_balance(mk('mid.png',[(20,60,190,190),(230,100,380,150)]))['status'],'LOCAL_SIGNAL_CLEAR')

class RenderFontUnverifiedTests(unittest.TestCase):
 def test_pages_without_pdf_are_not_full_pass(self):
  import tempfile,shutil
  from pptx import Presentation
  from PIL import Image
  d=Path(tempfile.mkdtemp());deck=d/'d.pptx';pr=Presentation();pr.slides.add_slide(pr.slide_layouts[6]);pr.save(deck)
  im=d/'page-1.png';Image.new('RGB',(100,100),'white').save(im)
  from qa_engine import audit,sha
  binding={'deck_sha256':sha(deck),'pages':{'page-1.png':sha(im)}}
  r=audit(deck,d,render_binding=binding)
  self.assertEqual(r['render_check'],'PASS_FONTS_UNVERIFIED')
  self.assertTrue(any(f['rule']=='render_font_check_not_run' for f in r['findings']))


class SideBalanceUnknownTests(unittest.TestCase):
 def test_unjudgeable_page_is_reported_not_skipped(self):
  import tempfile
  from pptx import Presentation
  from PIL import Image
  d=Path(tempfile.mkdtemp());deck=d/'d.pptx';pr=Presentation()
  for _ in range(2):pr.slides.add_slide(pr.slide_layouts[6])
  pr.save(deck)
  im1=d/'page-1.png';Image.new('RGB',(200,120),'white').save(im1)
  im2=d/'page-2.png';im=Image.new('RGB',(200,120),'white')
  for xy in ((0,0),):im.putpixel(xy,(0,0,0))
  im.save(im2)
  from qa_engine import audit,sha
  r=audit(deck,d,render_binding={'deck_sha256':sha(deck),'pages':{'page-1.png':sha(im1),'page-2.png':sha(im2)}})
  self.assertTrue(any(f['rule']=='side_balance_unknown' and f.get('page')==2 for f in r['findings']))


class DoctorPdffontsTests(unittest.TestCase):
 def test_missing_pdffonts_blocks_ready_status(self):
  from unittest.mock import patch
  import shutil,workflow
  real=shutil.which
  with patch('shutil.which',side_effect=lambda n,*a,**k:None if n=='pdffonts' else real(n,*a,**k)):
   r=workflow.doctor()
  self.assertIsNone(r['tools']['pdffonts']);self.assertEqual(r['status'],'DEPENDENCY_REVIEW')


class TitlelessTableAndPerPageScanTests(unittest.TestCase):
 def _deck(self,shapes_fn):
  import tempfile
  from pptx import Presentation
  d=Path(tempfile.mkdtemp());deck=d/'d.pptx';pr=Presentation();s=pr.slides.add_slide(pr.slide_layouts[6]);shapes_fn(s,pr);pr.save(deck);return deck
 def test_titleless_table_only_page_is_checked(self):
  from pptx.util import Inches
  from qa_engine import audit
  deck=self._deck(lambda s,pr:s.shapes.add_table(2,2,Inches(0.5),Inches(2),Inches(4),Inches(1)))
  r=audit(deck,None)
  self.assertTrue(any(f['rule']=='table_only_page_alignment_candidate' for f in r['findings']))
 def test_centred_titleless_table_not_flagged(self):
  from pptx.util import Inches
  from qa_engine import audit
  deck=self._deck(lambda s,pr:s.shapes.add_table(2,2,Inches(3.0),Inches(2),Inches(4),Inches(1)))
  r=audit(deck,None)
  self.assertFalse(any(f['rule']=='table_only_page_alignment_candidate' for f in r['findings']))


class DiagramGlueTests(unittest.TestCase):
 def test_connectors_glued_to_nodes_and_thick(self):
  import tempfile
  from pptx_compiler import compile_deck
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);s=fixture(root);out=root/'o.pptx';compile_deck(s,root,out)
   prs=Presentation(out)
   seen=0
   for sl in prs.slides:
    cx=sl._element.xpath('.//p:cxnSp')
    if not cx:continue
    ids={sp.get('id') for sp in sl._element.xpath('.//p:sp/p:nvSpPr/p:cNvPr')}
    for c in cx:
     st=c.xpath('.//a:stCxn');en=c.xpath('.//a:endCxn')
     self.assertTrue(st and en,'connector not glued at both ends');self.assertIn(st[0].get('id'),ids);self.assertIn(en[0].get('id'),ids)
     self.assertEqual(int(c.xpath('.//a:ln')[0].get('w')), Pt(ACTIVE['diagram_line_pt']));seen+=1
    for sp in sl._element.xpath('.//p:sp[p:spPr/a:prstGeom[@prst="rect"]][p:spPr/a:ln]'):
     self.assertEqual(int(sp.xpath('.//a:ln')[0].get('w')), Pt(ACTIVE['diagram_line_pt']))
   self.assertGreaterEqual(seen,2)


class CjkLangTests(unittest.TestCase):
 @patch.dict("os.environ",PERSONAL_DESIGN_LOCALE="zh-TW")
 def test_compiler_sets_lang_and_qa_flags_missing(self):
  import tempfile,re,zipfile
  from pptx_compiler import compile_deck
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);s=fixture(root);out=root/'o.pptx';compile_deck(s,root,out)
   x=''.join(zipfile.ZipFile(out).read(n).decode('utf8') for n in zipfile.ZipFile(out).namelist() if re.fullmatch(r'ppt/slides/slide\d+\.xml',n))
   self.assertIn('lang="zh-TW"',x)
   self.assertFalse(any(f['rule']=='cjk_run_without_lang' for f in audit(out)['findings']))
   # a deck with CJK text and no lang is flagged
   r=Presentation();sl=r.slides.add_slide(r.slide_layouts[6]);b=sl.shapes.add_textbox(Inches(1),Inches(1),Inches(5),Inches(1));b.text_frame.paragraphs[0].add_run().text='中文，沒有語言屬性。';p=root/'n.pptx';r.save(p)
   self.assertTrue(any(f['rule']=='cjk_run_without_lang' and f['page']==1 for f in audit(p)['findings']))


class NegativeBarTests(unittest.TestCase):
 def test_negative_bars_keep_fill_and_labels_low(self):
  import tempfile,zipfile,re
  from spec_builder import Deck
  from pptx_compiler import compile_deck
  with tempfile.TemporaryDirectory() as t:
   d=Deck(Path(t)/'in','GenSenRounded2 TW')
   d.source('s',dict(categories=['甲','乙','丙'],series=[dict(name='變化',values=[8.0,-4.0,15.0])]),dict(unit='%',population='測試',period='測試',denominator='測試'))
   d.chart('c','s','bar',[-10,16],style=dict(highlight=dict(points=[2,1])))
   d.page('p1',[d.T('p1','title','標題',[0,0,12,.9],28,'title'),d.V('chart','chart','c',[0,1.2,8,4])])
   spec=json.loads(d.write().read_text());out=Path(t)/'o.pptx';compile_deck(spec,Path(t)/'in',out)
   z=zipfile.ZipFile(out);x=''.join(z.read(n).decode('utf8') for n in z.namelist() if re.fullmatch(r'ppt/charts/chart\d*\.xml',n))
   self.assertGreaterEqual(x.count('<c:invertIfNegative val="0"/>'),3)
   self.assertIn('tickLblPos val="low"',x)


class SvgFallbackTests(unittest.TestCase):
 def test_flags_svg_without_png_fallback(self):
  import tempfile,zipfile,re,shutil
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);s=fixture(root);out=root/'o.pptx'
   from pptx_compiler import compile_deck
   compile_deck(s,root,out)
   self.assertFalse(any(f['rule']=='svg_without_png_fallback' for f in audit(out)['findings']))
   z=zipfile.ZipFile(out);bad=root/'bad.pptx';zo=zipfile.ZipFile(bad,'w',zipfile.ZIP_DEFLATED)
   for it in z.infolist():
    d=z.read(it.filename)
    if re.fullmatch(r'ppt/slides/slide\d+\.xml',it.filename):
     d=re.sub(rb'(<a:blip) r:embed="[^"]*"(>\s*<a:extLst><a:ext uri="\{96DAC541)',rb'\1\2',d)
    zo.writestr(it,d)
   zo.close()
   self.assertTrue(any(f['rule']=='svg_without_png_fallback' for f in audit(bad)['findings']))

class LongPostScriptFontNameTests(unittest.TestCase):
 def test_poppler_full_name_overrides_truncated_span_name(self):
  from qa_engine import missing_rendered_families
  from render_font_evidence import parse_pdffonts
  raw='''name                                 type              encoding         emb sub uni object ID\n------------------------------------ ----------------- ---------------- --- --- --- ---------\nAAAAAA+SourceHanSansTC-ExtraLight    CID Type 0C       Identity-H       yes yes yes      1  0\nAAAAAB+SourceHanSerifTC-SemiBold     CID Type 0C       Identity-H       yes yes yes      2  0\n'''
  names=parse_pdffonts(raw)
  evidence={'pages':[{'spans':[{'font':'SourceHanSansTC-ExtraLig'},{'font':'SourceHanSerifTC-SemiBol'}]}],'font_names':names}
  missing,rendered=missing_rendered_families({'Source Han Sans TC ExtraLight','Source Han Serif TC SemiBold'},evidence)
  self.assertEqual(missing,[])
  self.assertIn('SourceHanSansTC-ExtraLight',rendered)


class PdfTextExtractionTests(unittest.TestCase):
 def test_nfkc_accepts_compatibility_glyphs_and_rejects_garbled_text(self):
  import tempfile
  from render_font_evidence import extraction_mismatches
  with tempfile.TemporaryDirectory() as t:
   deck=Path(t)/'text.pptx';prs=Presentation();slide=prs.slides.add_slide(prs.slide_layouts[6])
   slide.shapes.add_textbox(Inches(1),Inches(1),Inches(5),Inches(1)).text='授權文字與頁面內容';prs.save(deck)
   good=[{'page':1,'spans':[{'text':'授權⽂字與⾴面內容'}]}]
   bad=[{'page':1,'spans':[{'text':'授權亂碼'}]}]
   self.assertEqual(extraction_mismatches(deck,good),[])
   self.assertEqual(extraction_mismatches(deck,bad)[0]['page'],1)


class AltTextTests(unittest.TestCase):
 def test_compiler_writes_purpose_as_alt_and_qa_flags_generic(self):
  import tempfile
  from pptx_compiler import compile_deck
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);s=fixture(root);out=root/'o.pptx';compile_deck(s,root,out)
   prs=Presentation(out);descrs=[c.get('descr') for sl in prs.slides for c in sl._element.xpath('.//p:pic/p:nvPicPr/p:cNvPr')]
   self.assertTrue(descrs and all(d and not d.lower().startswith('image.') for d in descrs),descrs)
   self.assertFalse(any(f['rule']=='generic_alt_text' for f in audit(out)['findings']))
   for sl in prs.slides:
    for c in sl._element.xpath('.//p:pic/p:nvPicPr/p:cNvPr'):c.set('descr','image.png')
   bad=root/'bad.pptx';prs.save(bad)
   self.assertTrue(any(f['rule']=='generic_alt_text' for f in audit(bad)['findings']))


class MultiSeriesLabelTests(unittest.TestCase):
 def test_labels_spread_and_crowding_reported(self):
  import tempfile,zipfile,re
  from spec_builder import Deck
  from pptx_compiler import compile_deck
  with tempfile.TemporaryDirectory() as t:
   d=Deck(Path(t)/'in','GenSenRounded2 TW')
   d.source('s',dict(categories=['A','B'],time_positions=[0,1],series=[dict(name='高',values=[18.0,19.0]),dict(name='中',values=[10.0,10.5]),dict(name='低',values=[9.8,3.0])]),dict(unit='x',population='t',period='t',denominator='t'))
   d.chart('c','s','line',[0,20],data_labels=True)
   d.page('p1',[d.T('p1','title','標題',[0,0,12,.9],28,'title'),d.V('chart','chart','c',[0,1.2,8,4])])
   spec=json.loads(d.write().read_text());out=Path(t)/'o.pptx';rep=compile_deck(spec,Path(t)/'in',out)
   z=zipfile.ZipFile(out);x=''.join(z.read(n).decode('utf8') for n in z.namelist() if re.fullmatch(r'ppt/charts/chart\d*\.xml',n))
   for v in ('t','b','r'):self.assertIn(f'<c:dLblPos val="{v}"/>',x)
   self.assertIn('collide',json.dumps(rep,ensure_ascii=False))


class ChartLangTests(unittest.TestCase):
 @patch.dict("os.environ",PERSONAL_DESIGN_LOCALE="zh-TW")
 def test_chart_text_has_language(self):
  import tempfile,zipfile,re
  from pptx_compiler import compile_deck
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);s=fixture(root);out=root/'o.pptx';compile_deck(s,root,out)
   z=zipfile.ZipFile(out);x=''.join(z.read(n).decode('utf8') for n in z.namelist() if re.fullmatch(r'ppt/charts/chart\d*\.xml',n))
   props=re.findall(r'<a:(?:defRPr|rPr)\b[^>]*>',x);self.assertTrue(props)
   self.assertTrue(all('lang="zh-TW"' in p for p in props),props[:3])


class ElbowConnectorTests(unittest.TestCase):
 def test_staggered_nodes_use_elbow_aligned_use_straight(self):
  import tempfile,zipfile,re
  from spec_builder import Deck
  from pptx_compiler import compile_deck
  with tempfile.TemporaryDirectory() as t:
   d=Deck(Path(t)/'in','GenSenRounded2 TW')
   d.source('s',dict(nodes=[dict(id=k,label=k) for k in 'abcd'],edges=[dict(id='e0',**{'from':'a','to':'b'},relation='flow',directed=True),dict(id='e1',**{'from':'b','to':'c'},relation='flow',directed=True),dict(id='e2',**{'from':'c','to':'d'},relation='flow',directed=True)]),dict(status='t'))
   d.diagram('d','s','process',{'a':[0,.05,.2,.3],'b':[.27,.6,.2,.3],'c':[.54,.6,.2,.3],'d':[.8,.6,.2,.3]},{})
   d.page('p1',[d.T('p1','title','標題',[0,0,12,.9],28,'title'),d.V('diagram','diagram','d',[0,1.2,12,4.2])])
   spec=json.loads(d.write().read_text());out=Path(t)/'o.pptx';compile_deck(spec,Path(t)/'in',out)
   x=zipfile.ZipFile(out).read('ppt/slides/slide1.xml').decode()
   g=re.findall(r'<a:prstGeom prst="(bentConnector3|line|straightConnector1)"',x)
   self.assertEqual(g.count('bentConnector3'),1,g);self.assertEqual(len(re.findall('stCxn',x)),3);self.assertEqual(len(re.findall('endCxn',x)),3)


class RemainderScanTests(unittest.TestCase):
 def test_negative_flag_has_page_and_long_text_skips_table_check(self):
  import tempfile
  from spec_builder import Deck
  from pptx_compiler import compile_deck
  with tempfile.TemporaryDirectory() as t:
   d=Deck(Path(t)/'in','GenSenRounded2 TW')
   d.source('s',dict(categories=['甲','乙'],series=[dict(name='變化',values=[8.0,-4.0])]),dict(unit='%',population='t',period='t',denominator='t'))
   d.chart('c','s','bar',[-10,16])
   d.page('p1',[d.T('p1','title','標題',[0,0,12,.9],28,'title'),d.V('chart','chart','c',[0,1.2,8,4])])
   spec=json.loads(d.write().read_text());out=Path(t)/'o.pptx';compile_deck(spec,Path(t)/'in',out)
   f=[x for x in audit(out)['findings'] if x['rule']=='negative_value_render_unverified']
   self.assertTrue(f and f[0]['page']==1,f)


class DiagramLineWidthTests(unittest.TestCase):
 def test_default_diagram_line_is_2_5_pt(self):
  import information_engine
  self.assertEqual(preset_values({})['diagram_line_pt'],2.5)
