import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from pptx import Presentation
from pptx.util import Inches
from PIL import Image
from direct_production import DirectDeck,sha
from spec_builder import Deck

from presentation_defaults import ACTIVE

class DirectTest(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name)
        self.addCleanup(self.t.cleanup)
        # Unit fixtures intentionally isolate font inventory from the test host.
        for name,result in [('preflight',{'status':'AVAILABLE'}),('resolve',{'status':'AVAILABLE'})]:
            p=patch('direct_production.'+name,return_value=result);p.start();self.addCleanup(p.stop)
        self.d=DirectDeck(self.root,authority='B',font='Arial',reason='custom annotation geometry',selection_basis='composition_freedom')
        self.d.page('p1')
    def test_native_readback_and_reports(self):
        d=self.d
        data={'columns':['A','B'],'rows':[['x','2']]}
        src={'id':'s','data':data,'context':{'period':'synthetic'}}
        (self.root/'s.json').write_text(json.dumps(src))
        d.source('s','s.json',description='synthetic fixture')
        d.text('p1','title',[.5,.5,12,1],'Fixture',pt=28,locked=True,role='title')
        spec={'kind':'table','source_id':'s','data':data,'context':src['context'],'font':'Arial','font_pt':20,'relationship':'comparison','weights':[1,1],'alignments':['left','right']}
        d.information('p1','table',[.5,2,5,2],spec)
        p=self.root/'image.png';Image.new('RGB',(600,400),'white').save(p)
        a={'id':'img','file':'image.png','sha256':sha(p),'origin':'original','source':'synthetic','rights':{'status':'cleared','basis':'original fixture','reference':'test'},'role':'explanation'}
        d.image('p1','img',[6,2,5,2],a,purpose='fixture')
        d.native('p1','custom',[.5,5,2,1],lambda s:s.shapes.add_textbox(Inches(.5),Inches(5),Inches(2),Inches(1)),reason='custom native geometry')
        result=d.save(self.root/'out')
        self.assertEqual(len(result['report']['readback']),3)
        self.assertEqual(result['qa']['artifact_sha256'],sha(result['artifact']))
        self.assertEqual(len(Presentation(result['artifact']).slides[0].shapes),4)
        v=json.loads((self.root/'out/editorial-view.json').read_text())
        self.assertTrue(v['blocks'][0]['locked']);self.assertEqual(v['blocks'][0]['role'],'title')
        self.assertTrue(any(x.get('status')=='NOT RUN' for x in result['report']['signals']))
    def test_chart_diagram_data_readback(self):
        from information_engine import verify
        d=self.d
        data={"categories":["A","B"],"series":[{"name":"Count","values":[2,4]}]}
        ctx={"unit":"Count","population":"fixture","period":"fixture","denominator":"6"}
        spec={"kind":"chart","source_id":"chart","data":data,"context":ctx,"font":"Arial","font_pt":20,"relationship":"comparison","chart_type":"bar","axis":[0,5]}
        (self.root/'chart.json').write_text(json.dumps({"id":"chart","data":data,"context":ctx}))
        d.source("chart","chart.json",description="synthetic")
        bad=copy.deepcopy(spec);bad["data"]["series"][0]["values"][0]=3
        with self.assertRaisesRegex(ValueError,"source data mismatch"):d.information("p1","bad",[.5,1,6,4],bad)
        d.information("p1","chart",[.5,1,6,4],spec)
        nodes=[{"id":"x","label":"X"},{"id":"y","label":"Y"}]
        edges=[{"id":"e","from":"x","to":"y","relation":"flow","directed":True}]
        data={"nodes":nodes,"edges":edges};ctx={"status":"fixture"}
        spec={"kind":"diagram","source_id":"diag","data":data,"context":ctx,"font":"Arial","font_pt":20,
              "relationship":"process","positions":{"x":[.05,.35,.3,.3],"y":[.65,.35,.3,.3]},"edge_labels":{}}
        (self.root/'diag.json').write_text(json.dumps({"id":"diag","data":data,"context":ctx}))
        d.source("diag","diag.json",description="synthetic")
        d.information("p1","diagram",[7,1,5,4],spec)
        report=d.save(self.root/'out')["report"]
        self.assertEqual([r["kind"] for r in report["readback"]],["chart","diagram"])
    def test_geometry_and_minimum(self):
        d=self.d;d.text('p1','one',[.5,.5,3,1],'x')
        with self.assertRaisesRegex(ValueError,'overlap'):d.text('p1','two',[1,.5,3,1],'x')
        with self.assertRaisesRegex(ValueError,f"{ACTIVE['minimum_pt']} pt"):d.text('p1','three',[5,.5,3,1],'x',pt=ACTIVE['minimum_pt'] - 1)
        with self.assertRaisesRegex(ValueError,'outside canvas'):d.text('p1','four',[12,.5,3,1],'x')
    def test_source_change_and_escape(self):
        p=self.root/'a.txt';p.write_text('original')
        self.d.source('src','a.txt',description='fixture');p.write_text('changed')
        with self.assertRaisesRegex(ValueError,'source changed'):self.d.text('p1','one',[.5,.5,3,1],'x',source_ids=['src'])
        with self.assertRaisesRegex(ValueError,'unsafe'):self.d.source('bad','../missing',description='fixture')
    def test_unregistered_shape_blocks(self):
        self.d.pages['p1']['slide'].shapes.add_textbox(Inches(1),Inches(1),Inches(2),Inches(1))
        with self.assertRaisesRegex(ValueError,'unregistered'):self.d.save(self.root/'out')
        self.assertFalse((self.root/'out').exists())
    def test_modified_registered_object_blocks(self):
        sh=self.d.text('p1','one',[.5,.5,3,1],'x',locked=True);sh.text='y'
        with self.assertRaisesRegex(ValueError,'changed'):self.d.save(self.root/'out')
    def test_font_approval_required(self):
        with patch('direct_production.preflight',return_value={'status':'ASK_CONSENT'}):
            with self.assertRaisesRegex(ValueError,'font preflight'):DirectDeck(self.root,authority='C',font='Arial',reason='free',selection_basis='composition_freedom')
    def test_builder_path_safety(self):
        b=Deck(self.root/'spec','Arial')
        with self.assertRaisesRegex(ValueError,'unsafe'):b.add_file('../escape','not allowed')
        self.assertFalse((self.root/'escape').exists())

if __name__=='__main__':unittest.main()
