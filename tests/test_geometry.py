import unittest,sys,json,copy,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from layout_engine import compile_page,split
from font_install import preflight,install,validate_files,user_dir
BASE=Path(__file__).resolve().parents[1]
from presentation_defaults import ACTIVE

class Layout(unittest.TestCase):
 def setUp(self):self.s=json.loads((BASE/'examples/balanced-page.json').read_text())
 def test_good(self):
  r=compile_page(self.s);self.assertEqual(r['status'],'PASS_GEOMETRY_ONLY');self.assertAlmostEqual(r['balance_signals']['upper_gap'],r['balance_signals']['lower_gap'])
 def test_split(self):self.assertEqual(split([0,0,10,4],[2,1],1,'x'),[[0,0,6,4],[7,0,3,4]])
 def test_invalid_split(self):
  with self.assertRaises(ValueError):split([0,0,1,1],[1,1],1,'x')
 def test_duplicate(self):
  self.s['objects'].append(copy.deepcopy(self.s['objects'][0]));self.assertRaises(ValueError,compile_page,self.s)
 def test_outside(self):
  self.s['objects'][0]['rect']=[-1,0,12,1];self.assertEqual(compile_page(self.s)['status'],'FAIL')
 def test_minimum(self):
  self.s['objects'][1]['font_pt']=ACTIVE['minimum_pt'] - 0.01;self.assertEqual(compile_page(self.s)['status'],'FAIL')
 def test_overlap(self):
  a=copy.deepcopy(self.s['objects'][1]);a['id']='other';self.s['objects'].append(a);r=compile_page(self.s);self.assertTrue(any(x['rule']=='overlap_candidate' for x in r['findings']));self.s['intentional_overlaps']=[{'ids':['body-text','other'],'reason':'test overlay'}];self.assertTrue(any(x['rule']=='intentional_overlap' for x in compile_page(self.s)['findings']))
 def test_overflow(self):
  self.s['objects'][1]['measured_height']=2;self.assertTrue(any(x['rule']=='estimated_text_overflow' for x in compile_page(self.s)['findings']))
 def test_no_forced_center(self):
  self.s['objects'][1]['align']=['start','end'];r=compile_page(self.s);self.assertEqual(r['objects'][1]['absolute_rect'][1],5.5)
 def test_unknown_group(self):
  self.s['objects'][1]['group']='x';self.assertRaises(ValueError,compile_page,self.s)
class Fonts(unittest.TestCase):
 def test_missing(self):self.assertEqual(preflight([])['status'],'ASK_CONSENT')
 def test_unknown(self):
  with patch('font_install.inventory',side_effect=RuntimeError('unavailable')):self.assertEqual(preflight()['status'],'UNKNOWN')
 def test_no_consent(self):self.assertEqual(install('gensen-tw','nonexistent',False)['status'],'CONSENT_REQUIRED')
 def test_bad_source(self):
  with tempfile.TemporaryDirectory() as d:
   (Path(d)/'manifest.json').write_text(json.dumps({'font_id':'gensen-tw','release_url':'https://invalid.example'}));self.assertRaises(ValueError,validate_files,'gensen-tw',d)
 def test_dirs(self):self.assertEqual(user_dir('Darwin').name,'Fonts');self.assertEqual(user_dir('Linux').name,'fonts')
class DeclaredOverlap(unittest.TestCase):
 def spec(self,declared):
  import json,copy
  s=json.loads((BASE/'examples/balanced-page.json').read_text())
  img=dict(id='photo',region='right',kind='image',role='other',rect=[0,0,4.5,3],payload_ref='x');t_=copy.deepcopy(s['objects'][2]);t_.update(id='caption',rect=[0.2,2.0,3.5,0.9]);[t_.pop(k,None) for k in ('size','align','group')]
  s['objects']=[o for o in s['objects'] if o['id']!='support']+[img,t_];s['intentional_overlaps']=[{'ids':['photo','caption'],'reason':'caption on scrim; contrast reviewed'}] if declared else [];return s
 def test_undeclared(self):self.assertTrue(any(f['rule']=='overlap_candidate' for f in compile_page(self.spec(False))['findings']))
 def test_declared(self):
  r=compile_page(self.spec(True));self.assertFalse(any(f['rule']=='overlap_candidate' for f in r['findings']));self.assertTrue(any(f['rule']=='intentional_overlap' for f in r['findings']))
if __name__=='__main__':unittest.main()
