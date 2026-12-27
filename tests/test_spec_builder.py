import sys,tempfile,unittest,json,subprocess,os
from pathlib import Path
BASE=Path(__file__).resolve().parents[1];sys.path[:0]=[str(BASE/'scripts'),str(BASE/'examples')]
from spec_builder import Deck
from pptx_compiler import describe_findings
from layout_engine import compile_page

def bad_deck(tmp):
    d=Deck(Path(tmp)/'p','Noto Sans CJK TC')
    d.page('p1',[d.T('p1','title','標題',[0,0,12.3,.8],28,'title'),d.T('p1','note','超出',[0,6.2,12.3,.6],20),d.T('p1','a','甲',[0,2,5,1],20),d.T('p1','b','乙',[1,2.3,5,1],20)])
    return d

class SpecBuilderTest(unittest.TestCase):
    def test_check_names_page_rule_object(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError) as c:bad_deck(t).check()
            m=str(c.exception);self.assertIn('page p1',m);self.assertIn('outside_safe_area [note]',m);self.assertIn('overlap_candidate [a & b]',m);self.assertIn('12.333 x 6.5',m)
    def test_describe_findings_empty(self):
        self.assertEqual(describe_findings([],lambda f:True),'no detail available')
    def test_cover_and_big_numbers_pass_geometry(self):
        with tempfile.TemporaryDirectory() as t:
            d=Deck(Path(t)/'p','Noto Sans CJK TC',accent='0F766E')
            d.cover('p1','標題\n副標','說明文字','示範資料');d.big_numbers('p2','結論式標題',[('60','場'),('2,310','人次'),('35','人')],note='註');d.check()
            self.assertEqual(d.bgs['p1'],'16283A');self.assertEqual(d.styles['p2/n1']['text_color'],'0F766E')
    def test_big_numbers_count(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError):Deck(Path(t)/'p','F').big_numbers('p','t',[('1','a')])
    def test_chart_highlight_needs_accent(self):
        with tempfile.TemporaryDirectory() as t:
            d=Deck(Path(t)/'p','F');d.source('s',{'categories':['a','b'],'series':[{'name':'n','values':[1,2]}]},{'unit':'u','population':'p','period':'t','denominator':'d'})
            with self.assertRaises(ValueError):d.chart('c','s','bar',[0,3],highlight=[1])
    def test_accent_flows_to_chart_and_diagram(self):
        with tempfile.TemporaryDirectory() as t:
            d=Deck(Path(t)/'p','F',accent='AA0000');d.source('s',{'categories':['a','b'],'series':[{'name':'n','values':[1,2]}]},{'unit':'u','population':'p','period':'t','denominator':'d'})
            d.chart('c','s','bar',[0,3],highlight=[1]);self.assertEqual(d.info[0]['style']['highlight']['accents'],['AA0000'])
            d.source('g',{'nodes':[{'id':'x','label':'X'}],'edges':[]},{'status':'s'});d.diagram('d','g','process',{'x':[0,0,.2,.2]});self.assertEqual(d.info[1]['style']['accent'],'AA0000')
    def test_quickstart_builds_spec(self):
        from quickstart_deck import build
        with tempfile.TemporaryDirectory() as t:
            spec=json.loads(Path(build(Path(t)/'q')).read_text());self.assertEqual(len(spec['pages']),6);self.assertIn('#,##0',json.dumps(spec))  # chart labels get a thousands separator
    def test_cli_reports_json_error(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t)/'o').mkdir();(Path(t)/'s.json').write_text('{}')
            r=subprocess.run([sys.executable,'-B',str(BASE/'scripts/workflow.py'),'build',str(Path(t)/'s.json'),'--root',t,'--outdir',str(Path(t)/'o')],capture_output=True,text=True)
            self.assertNotEqual(r.returncode,0);self.assertNotIn('Traceback',r.stderr)
            self.assertEqual(json.loads(r.stdout)['status'],'FAIL')
    def test_low_contrast_note_is_rejected_and_default_is_dark(self):
        with tempfile.TemporaryDirectory() as t:
            d=Deck(Path(t)/'p','F');d.page('p1',[d.T('p1','title','標題',[0,0,12.3,.8],28,'title'),d.T('p1','note','淺灰註解',[0,5.9,12.3,.6],20,'source','BBBBBB')],bg='F6F3EC')
            with self.assertRaises(ValueError) as c:d.check()
            self.assertIn('low-contrast text',str(c.exception));self.assertIn('[note]',str(c.exception))
            d2=Deck(Path(t)/'q','F',min_contrast=0);d2.page('p1',[d2.T('p1','note','淺灰',[0,5.9,12.3,.6],20,'source','BBBBBB')]);d2.check()
    def test_templates_use_dark_notes_and_light_closing(self):
        from spec_builder import NOTE
        from token_engine import contrast
        with tempfile.TemporaryDirectory() as t:
            d=Deck(Path(t)/'p','F',accent='0F766E');d.big_numbers('p2','標題',[('1','a'),('2','b')],note='註');d.closing('p6','下一步',['甲','乙']);d.visual_page('p3','標題','table','x',side='側',note='註')
            self.assertGreaterEqual(contrast(NOTE,'F6F3EC'),7.0);self.assertEqual(d.styles['p2/note']['text_color'],NOTE);self.assertEqual(d.styles['p3/note']['text_color'],NOTE)
            self.assertEqual(d.bgs['p6'],'F6F3EC');d.check()
    def test_chart_labels_option(self):
        with tempfile.TemporaryDirectory() as t:
            d=Deck(Path(t)/'p','F');d.source('s',{'categories':['a','b'],'series':[{'name':'n','values':[1,2]}]},{'unit':'u','population':'p','period':'t','denominator':'d'})
            d.chart('c','s','bar',[0,3],labels=True);i=d.info[0];self.assertTrue(i['data_labels']);self.assertEqual(i['style'],{'axis_title':False,'hide_value_axis':True})
    def test_cli_schema_error_is_concise(self):
        with tempfile.TemporaryDirectory() as t:
            from quickstart_deck import build
            spec=json.loads(Path(build(Path(t)/'q')).read_text());spec['information'][0]['style']={'bogus':1}
            Path(t,'bad.json').write_text(json.dumps(spec,ensure_ascii=False))
            r=subprocess.run([sys.executable,'-B',str(BASE/'scripts/workflow.py'),'build',str(Path(t)/'bad.json'),'--root',str(Path(t)/'q'),'--outdir',str(Path(t)/'o'),'--font-decision','continue-with-approved-font'],capture_output=True,text=True)
            self.assertNotIn('Traceback',r.stderr);self.assertEqual(json.loads(r.stdout)['status'],'FAIL')
    def _report(self):
        return {'artifact_sha256':'a'*64,'render_check':'PASS','gates':{},'findings':[{'id':'F1','status':'REVIEW','rule':'body_balance_candidate','page':6}]}
    def test_gate_template_is_all_not_run(self):
        from qa_review import template,adjudicate
        r=self._report();t=template(r);res=adjudicate(r,t)
        self.assertEqual(res['status'],'NOT RUN');self.assertEqual(set(res['gates'].values()),{'NOT RUN'});self.assertEqual(res['unresolved'],['F1'])
    def test_gate_fully_recorded_review(self):
        from qa_review import template,adjudicate
        r=self._report();t=template(r)
        for g in t['gates']:t['gates'][g]=dict(status='PASS',reviewer='tester',reason='checked',evidence='renders/page-1.png')
        t['findings']['F1'].update(decision='resolved',reason='intentional whitespace',evidence='renders/page-6.png')
        self.assertEqual(adjudicate(r,t)['status'],'REVIEW_RECORDED')
    def test_gate_pass_without_evidence_and_wrong_hash_are_rejected(self):
        from qa_review import template,adjudicate
        r=self._report();t=template(r);t['gates']['G1']={'status':'PASS'}
        with self.assertRaises(ValueError):adjudicate(r,t)
        t=template(r);r2=dict(r,render_check='FAIL')
        with self.assertRaises(ValueError):adjudicate(r2,t)
    def test_gate_cli_roundtrip(self):
        with tempfile.TemporaryDirectory() as t:
            qa=Path(t)/'qa.json';qa.write_text(json.dumps(self._report()));rv=Path(t)/'review.json'
            run=lambda *a:subprocess.run([sys.executable,'-B',str(BASE/'scripts/qa_review.py'),*a],capture_output=True,text=True)
            self.assertEqual(run('template',str(qa),'-o',str(rv)).returncode,0);self.assertEqual(run('template',str(qa),'-o',str(rv)).returncode,1)
            r=run('check',str(qa),str(rv));self.assertEqual(r.returncode,3);self.assertEqual(json.loads(r.stdout)['status'],'NOT RUN')
    def test_production_path_templates_validate(self):
        from production_path import template,validate
        self.assertEqual(validate(template('compiler'))['status'],'RECORD_COMPLETE')
    def test_qa_flags_light_text_on_light_background(self):
        from pptx import Presentation
        from pptx.util import Inches,Pt
        from pptx.dml.color import RGBColor
        import qa_engine
        with tempfile.TemporaryDirectory() as t:
            pr=Presentation();sl=pr.slides.add_slide(pr.slide_layouts[6])
            for y,col in ((1,'BBBBBB'),(2,'9FC5E8'),(3,'222222')):
                b=sl.shapes.add_textbox(Inches(1),Inches(y),Inches(6),Inches(.6));r=b.text_frame.paragraphs[0].add_run();r.text='文字 text';r.font.size=Pt(20);r.font.color.rgb=RGBColor.from_string(col)
            f=Path(t)/'d.pptx';pr.save(f)
            rep=qa_engine.audit(f)
            rules={x['rule'] for x in rep['findings']};self.assertIn('low_contrast_text',rules)
            worst=[x for x in rep['findings'] if x['rule']=='low_contrast_text'][0]['evidence']['count'];self.assertEqual(worst,2)
    def test_deck_palette(self):
        from spec_builder import Deck
        with tempfile.TemporaryDirectory() as t:
            d=Deck(Path(t)/'p','Noto Sans TC',palette='wine-coffee')
            self.assertEqual((d.ink,d.bg,d.accent),('3A2A24','F4EBDD','7B1E2B'))  # pale accent B7A99A is never the focus colour
            d.cover('c','封面');self.assertEqual(d.bgs['c'],'3A2A24')
            with self.assertRaises(ValueError):Deck(Path(t)/'q','Noto Sans TC',palette='nope')
        with tempfile.TemporaryDirectory() as t:
            d=Deck(Path(t)/'p','Noto Sans TC',palette='ink-blue-red');self.assertEqual(d.accent,'B43F45')
            d=Deck(Path(t)/'o','Noto Sans TC',palette='cream-orange');self.assertEqual(d.accent,'E98B3A')  # accent is a focus shape colour here
    def test_every_palette_builds_a_checked_deck(self):
        import json
        from spec_builder import Deck,palettes
        for pal in palettes():
            with tempfile.TemporaryDirectory() as t:
                d=Deck(Path(t)/'p','Noto Sans TC',palette=pal['id']);d.cover('c','封面','副標','註');d.closing('e','後續行動',['a','b']);self.assertEqual(d.contrast_problems(),[],pal['id'])
    def test_palettes_command_lists_all(self):
        r=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve().parents[1]/'scripts'/'workflow.py'),'palettes'],capture_output=True,text=True,cwd=Path(__file__).resolve().parents[1]);self.assertEqual(r.returncode,0)
        for k in ('flat-brick','ink-blue-red','nordic-blue-red','sage-olive','wine-coffee','mist-navy','cream-orange'):self.assertIn(k,r.stdout)
        self.assertNotIn('（預設）',r.stdout)
    def test_palettes_preview_png(self):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/'p.png';root=Path(__file__).resolve().parents[1]
            r=subprocess.run([sys.executable,'-B',str(root/'scripts'/'workflow.py'),'palettes','--preview',str(out)],capture_output=True,text=True,cwd=root)
            self.assertEqual(r.returncode,0,r.stderr);self.assertTrue(out.read_bytes().startswith(b'\x89PNG'))
            r=subprocess.run([sys.executable,'-B',str(root/'scripts'/'workflow.py'),'palettes','--preview',str(out)],capture_output=True,text=True,cwd=root);self.assertNotEqual(r.returncode,0)
    def test_light_cover_and_section(self):
        from spec_builder import Deck
        with tempfile.TemporaryDirectory() as t:
            d=Deck(Path(t)/'p','Noto Sans CJK TC',palette='ink-blue-red')
            d.cover('p1','標題','副標','註',light=True);d.section('p2','第一部分','服務規模');d.write()
            self.assertEqual(d.bgs['p1'],d.bg)
    def test_light_chart_uses_the_focus_less_grey(self):
        import json
        from spec_builder import Deck
        with tempfile.TemporaryDirectory() as t:
            d=Deck(Path(t)/'p','Noto Sans CJK TC',palette='ink-blue-red')
            d.source('a',{'categories':['x','y'],'series':[{'name':'n','values':[1,2]}]},{'title':'t','unit':'u','population':'p','period':'q'})
            d.chart('c','a','bar',[0,3],light=True,rel='comparison');self.assertEqual(d.info[0]['style']['palette'],[d.palette['line'] if d.palette else 'B9C0C7'])
if __name__=='__main__':unittest.main()
