import sys,tempfile,unittest,copy
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'scripts'),str(R/'examples')]
from asset_engine import audit,crop_geometry,bind_page
from asset_fixture import fixture
class AssetTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.s=fixture(self.root)
    def tearDown(self):self.tmp.cleanup()
    def report(self):return audit(self.s,self.root)
    def has(self,rule):return any(f['rule']==rule for f in self.report()['findings'])
    def test_exact(self):self.assertTrue(self.has('exact_duplicate'))
    def test_crop_recolor(self):
        pairs=[set(f['assets']) for f in self.report()['findings'] if f['rule']=='perceptual_duplicate_candidate'];self.assertIn({'original','crop'},pairs);self.assertIn({'original','recolor'},pairs);self.assertNotIn({'original','different'},pairs)
    def test_resolution(self):self.assertTrue(self.has('low_effective_ppi'))
    def test_hash(self):self.s['assets'][0]['sha256']='0'*64;self.assertEqual(self.report()['status'],'FAIL')
    def test_rights(self):self.s['assets'][0]['rights']['status']='unknown';self.assertEqual(self.report()['status'],'UNKNOWN')
    def test_generated_evidence(self):self.s['assets'][0].update(origin='generated',role='evidence');self.assertTrue(self.has('generated_evidence'))
    def test_path(self):self.s['assets'][0]['file']='../outside.png';self.assertRaises(ValueError,self.report)
    def test_crop(self):self.assertEqual(crop_geometry([800,600],[3,3])['visible_pixels'],[600,600]);self.assertRaises(ValueError,crop_geometry,[800,600],[3,3],[0,0,1,1])
    def test_protected(self):self.s['assets'][0]['protected_regions']=[{'label':'text','box':[0,0,.1,.1]}];self.s['placements'][0].update(inches=[3,3],mode='cover');self.assertTrue(self.has('protected_region_clipped'))
    def test_palette(self):self.assertAlmostEqual(sum(x['fraction'] for x in self.report()['assets'][0]['palette']),1,places=3)
    def test_reuse(self):u=copy.deepcopy(self.s['placements'][0]);u['page_id']='extra';self.s['placements'].append(u);self.assertTrue(self.has('asset_reuse'))
    def test_binding(self):
        p={'page_id':'p1','objects':[{'kind':'image','id':'visual','payload_ref':'original','absolute_rect':[1,1,4,3]}]};self.assertEqual(len(bind_page(p,self.report())),1);p['objects'][0]['payload_ref']='crop';self.assertRaises(ValueError,bind_page,p,self.report())
    def test_no_false_pass(self):self.assertEqual(self.report()['status'],'REVIEW')
    def test_contain(self):self.assertEqual(crop_geometry([800,600],[4,4],mode='contain')['actual_inches'],[4,3])
if __name__=='__main__':unittest.main()
