import sys,tempfile,unittest
from pathlib import Path
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from media_formats import inspect
from asset_engine import audit,sha
SVG='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100"><rect width="200" height="100" fill="#ffffff"/><circle cx="60" cy="50" r="35" fill="#244e78"/></svg>'
class MediaTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def svg(self,s=SVG):p=self.root/'a.svg';p.write_text(s);return p
 def motion(self,fmt):
  frames=[]
  for x in (10,25,40):
   im=Image.new('RGB',(100,60),'white');ImageDraw.Draw(im).rectangle((x,10,x+20,40),fill='blue');frames.append(im)
  p=self.root/('a.'+{'PNG':'png','GIF':'gif','WEBP':'webp'}[fmt]);frames[0].save(p,format=fmt,save_all=True,append_images=frames[1:],duration=[100,200,300],loop=2,lossless=True);return p
 def spec(self,p,**kw):return {'assets':[dict(id='a',file=p.name,sha256=sha(p),origin='original',source='fixture',rights={'status':'cleared','basis':'self','reference':'test'},role='explanation',**kw)],'placements':[dict(page_id='p',object_id='o',asset_id='a',inches=[4,2],mode='cover',purpose='test')],'briefs':[],'review_ppi':150,'similarity_review_distance':.08}
 def test_svg(self):
  im,m,_=inspect(self.svg());self.assertEqual(m['kind'],'vector');self.assertEqual(im.size,(1024,512));self.assertIsNone(m['pixels'])
 def test_svg_ppi(self):
  r=audit(self.spec(self.svg()),self.root);self.assertIsNone(r['placements'][0]['effective_ppi']);self.assertFalse(any(f['rule']=='low_effective_ppi' for f in r['findings']))
 def test_svg_external(self):self.assertRaises(ValueError,inspect,self.svg(SVG.replace('<circle','<image href="https://example.org/a.png"/><circle')))
 def test_svg_script(self):self.assertRaises(ValueError,inspect,self.svg(SVG.replace('</svg>','<script>hi</script></svg>')))
 def test_svg_dtd(self):
  from defusedxml.common import DTDForbidden
  self.assertRaises(DTDForbidden,inspect,self.svg('<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]>'+SVG))
 def test_svg_text(self):self.assertRaises(ValueError,inspect,self.svg(SVG.replace('</svg>','<text x="10" y="10">test</text></svg>')))
 def test_pdf_vector(self):
  import fitz
  p=self.root/'a.pdf';d=fitz.open();page=d.new_page(width=200,height=100);page.draw_rect(fitz.Rect(10,10,80,80),fill=(.2,.4,.6));d.save(p);d.close();_,m,_=inspect(p);self.assertEqual(m['embedding'],'vector_conversion_required')
 def test_pdf_mixed(self):
  import fitz,io
  p=self.root/'a.pdf';d=fitz.open();page=d.new_page(width=200,height=100);b=io.BytesIO();Image.new('RGB',(20,20)).save(b,format='PNG');page.insert_image(fitz.Rect(10,10,80,80),stream=b.getvalue());d.save(p);d.close();self.assertRaises(ValueError,inspect,p)
 def test_gif(self):
  _,m,f=inspect(self.motion('GIF'),1);self.assertEqual((m['frame_count'],m['duration_ms'],m['loop_raw'],m['poster_frame']),(3,600,2,1));self.assertEqual(len(f),3)
 def test_apng(self):
  _,m,_=inspect(self.motion('PNG'));self.assertEqual(m['format'],'APNG');self.assertEqual(m['duration_ms'],600)
 def test_webp(self):
  _,m,_=inspect(self.motion('WEBP'));self.assertEqual(m['frame_count'],3);self.assertEqual(m['duration_ms'],600)
 def test_poster(self):self.assertRaises(ValueError,inspect,self.motion('GIF'),3)
 def test_motion_audit(self):
  r=audit(self.spec(self.motion('GIF')),self.root);self.assertIn('animation_playback_required',[f['rule'] for f in r['findings']]);self.assertEqual(r['status'],'REVIEW')
 def test_motion_crops(self):
  s=self.spec(self.motion('GIF'),poster_frame=1,protected_regions=[{'label':'subject','box':[0,0,.1,.1]}]);s['placements'][0]['inches']=[1,2];self.assertEqual(audit(s,self.root)['status'],'FAIL')
if __name__=='__main__':unittest.main()
