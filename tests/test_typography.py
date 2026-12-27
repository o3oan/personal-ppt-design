import unittest,sys,tempfile, pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
from typography_engine import audit,measure_wrapped
from font_manager import resolve,inventory
from token_engine import validate,contrast
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.oxml.xmlchemy import OxmlElement
from presentation_defaults import ACTIVE

class T(unittest.TestCase):
 def excess_sizes(self):
  return [ACTIVE['minimum_pt'] + i for i in range(ACTIVE['preferred_size_count'] + 1)]
 def fixture(self, sizes, inherited=False, table=False, shrink=False, families=None):
  d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);p=pathlib.Path(d.name)/'test.pptx';r=Presentation();s=r.slides.add_slide(r.slide_layouts[6]);
  for i,pt in enumerate(sizes):
   tf=s.shapes.add_table(1,1,Inches(1),Inches(1),Inches(3),Inches(1)).table.cell(0,0).text_frame if table else s.shapes.add_textbox(Inches(1),Inches(1+i*.6),Inches(5),Inches(.5)).text_frame
   para=tf.paragraphs[0];run=para.add_run();run.text='Test text';f=para.font if inherited else run.font
   if pt is not None:f.size=Pt(pt)
   f.name=families[i] if families else 'DejaVu Sans'
   if shrink:
    b=tf._txBody.bodyPr
    for c in list(b):
     if c.tag.endswith('Autofit'):b.remove(c)
    e=OxmlElement('a:normAutofit');e.set('fontScale','90000');b.append(e)
  r.save(p);return p
 def two_page(self,cover,content):
  d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);p=pathlib.Path(d.name)/'two.pptx';r=Presentation()
  for sizes in (cover,content):
   sl=r.slides.add_slide(r.slide_layouts[6])
   for i,pt in enumerate(sizes):
    run=sl.shapes.add_textbox(Inches(1),Inches(1+i*.6),Inches(5),Inches(.5)).text_frame.paragraphs[0].add_run();run.text='Test text';run.font.size=Pt(pt);run.font.name='DejaVu Sans'
  r.save(p);return p
 def test_cover_only_size_not_counted(self):
  self.assertFalse(any(f['rule']=='size_count' for f in audit(self.two_page([40],[28,24,20]))['findings']))
 def test_content_page_fourth_size_still_flagged(self):
  fs=[f for f in audit(self.two_page([40],self.excess_sizes()))['findings'] if f['rule']=='size_count'];self.assertTrue(fs);self.assertEqual(fs[0]['values'],self.excess_sizes())
 def test_cover_size_shared_with_content_is_counted(self):
  self.assertTrue(any(f['rule']=='size_count' for f in audit(self.two_page([self.excess_sizes()[0]],self.excess_sizes()))['findings']))
 def test_boundary(self):
  self.assertEqual(audit(self.fixture([ACTIVE['minimum_pt'] - 0.01]))['status'],'FAIL');self.assertFalse(any(f['rule']=='minimum_pt' for f in audit(self.fixture([20]))['findings']))
 def test_inherited(self):self.assertEqual(audit(self.fixture([ACTIVE['minimum_pt'] - 1],True))['status'],'FAIL')
 def test_table(self):self.assertEqual(audit(self.fixture([ACTIVE['minimum_pt'] - 1],table=True))['status'],'FAIL')
 def test_shrink(self):self.assertEqual(audit(self.fixture([ACTIVE['minimum_pt']],shrink=True))['status'],'FAIL')
 def test_unknown(self):self.assertEqual(audit(self.fixture([None]))['status'],'UNKNOWN')
 def test_four_sizes(self):self.assertTrue(any(f['rule']=='size_count' for f in audit(self.fixture(self.excess_sizes()))['findings']))
 @staticmethod
 def _installed_latin_families(n):
  """probe the real environment instead of assuming DejaVu/Liberation are installed."""
  from font_manager import inventory
  out=[]
  seen=set()
  for row in inventory():
   names=[f for f in row['families'] if f.isascii()]
   if not names or any(f in seen for f in row['families']):continue  # one name per distinct font, skip aliases of an already used family
   if resolve(names[0],'ABC',rows=[row])['status']=='AVAILABLE':
    out.append(names[0]);seen.update(row['families'])
   if len(out)>=n:break
  return out
 def test_fonts(self):
  self.assertEqual(resolve('missing-example-family',rows=[])['status'],'MISSING')
  fams=self._installed_latin_families(1)
  if not fams:self.skipTest('no installed ASCII font family found')
  self.assertEqual(resolve(fams[0],'ABC')['status'],'AVAILABLE')
 def test_family_count(self):
  fams=self._installed_latin_families(ACTIVE['maximum_family_count'] + 1)
  if len(fams)<=ACTIVE['maximum_family_count']:self.skipTest('fewer than 4 installed font families')
  r=audit(self.fixture([ACTIVE["minimum_pt"]]*len(fams),families=fams),True);self.assertTrue(any(f['rule']=='family_count' for f in r['findings']),r['findings'])
 def test_wrap(self):
  faces=resolve('Noto Sans CJK TC','臺灣',style='Regular')['faces']
  if not faces:self.skipTest('CJK fixture font unavailable')
  face=faces[0];r=measure_wrapped('臺灣研究設計 ABC\n第二段',face['file'],20,1,.3,index=face['index']);self.assertGreater(len(r['lines']),2);self.assertTrue(r['height_overflow_candidate'])
 def test_tokens(self):
  self.assertAlmostEqual(contrast('000000','FFFFFF'),21);s=dict(sizes={'body':20},fonts={'body':'Test'},colors={'text':'000000','background':'FFFFFF'});self.assertEqual(validate(s)['status'],'PASS_TOKEN_CHECKS');s['sizes']['body']=ACTIVE['minimum_pt'] - 0.01
  with self.assertRaises(ValueError):validate(s)
if __name__=='__main__':unittest.main()
