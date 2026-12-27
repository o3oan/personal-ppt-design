import json,os,re,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'examples'))
from pptx_compiler import compile_deck
import quickstart_deck


class LanguageTag(unittest.TestCase):
    def test_quickstart_tags_chinese_without_environment_and_restores_it(self):
        old=os.environ.pop('PERSONAL_DESIGN_LOCALE',None)
        try:
            with tempfile.TemporaryDirectory() as d:
                project=Path(d)/'project';spec=json.loads(Path(quickstart_deck.build(project)).read_text())
                self.assertEqual(spec['locale'],'zh-TW')
                out=Path(d)/'deck.pptx';compile_deck(spec,project,out)
                xml=zipfile.ZipFile(out).read('ppt/slides/slide2.xml').decode()
                self.assertEqual(set(re.findall(r' lang="([^"]+)"',xml)),{'zh-TW'})
                self.assertNotIn('PERSONAL_DESIGN_LOCALE',os.environ)
        finally:
            if old is not None:os.environ['PERSONAL_DESIGN_LOCALE']=old

    def test_information_fixture_creates_its_output_folder(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'new'/'folder'
            subprocess.run([sys.executable,'-B',str(ROOT/'examples/information_fixture.py'),str(out)],check=True,capture_output=True)
            self.assertTrue((out/'information-fixture.pptx').is_file())
