import sys, unittest, tempfile, json, hashlib
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from workflow import verify_package,build,doctor
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches
from qa_engine import audit
class FinalIntegrationTests(unittest.TestCase):
    def test_missing_font_blocks_before_creating_output(self):
        with tempfile.TemporaryDirectory() as d,patch('font_install.selected_preflight',return_value={'status':'FONT_DECISION_REQUIRED'}):
            spec=Path(d)/'input.json';spec.write_text(json.dumps({'font':'Fixture'}))
            out=Path(d)/'output';self.assertEqual(build(spec,d,out)['status'],'FONT_DECISION_REQUIRED');self.assertFalse(out.exists())
    def test_manifest_detects_changes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'x').write_text('a');(p/'package-manifest.json').write_text(json.dumps({'x':hashlib.sha256(b'a').hexdigest()}));self.assertEqual(verify_package(p)['status'],'PASS');(p/'x').write_text('b');self.assertEqual(verify_package(p)['changed'],['x'])
    def test_manifest_detects_missing_and_extra(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'x').write_text('a');(p/'package-manifest.json').write_text(json.dumps({'y':'0'}));r=verify_package(p);self.assertEqual(r['missing'],['y']);self.assertEqual(r['extra'],['x'])
    def test_separator_candidates_are_review_only(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.pptx';r=Presentation();s=r.slides.add_slide(r.slide_layouts[6]);
            for i in range(3):s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1), Inches(1+i), Inches(3), Inches(.02))
            r.save(p);f=[x for x in audit(p)['findings'] if x['rule']=='separator_frequency_candidate'];self.assertEqual(len(f),1);self.assertEqual(f[0]['status'],'REVIEW')
    def test_doctor_does_not_install(self):
        with patch('font_install.preflight',return_value={'status':'ASK_CONSENT'}):self.assertEqual(doctor()['optional_font_inventory']['status'],'INCOMPLETE')
    def test_manifest_ignores_git_and_local_files(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'x').write_text('a');(p/'package-manifest.json').write_text(json.dumps({'x':hashlib.sha256(b'a').hexdigest()}))
            for extra in ('.git/HEAD','.venv/lib.py','.DS_Store'):
                (p/extra).parent.mkdir(exist_ok=True);(p/extra).write_text('local')
            self.assertEqual(verify_package(p)['status'],'PASS')

