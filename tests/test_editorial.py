import copy, json, tempfile, unittest
from pathlib import Path
from editorial_engine import lint, compare, extract, validate, write_new

def view(*texts, authority="B"):
    return {"locale":"zh-TW", "authority":authority, "blocks":[{"id":f"b{i}", "page_id":"p1", "text":t, "role":"body", "locked":False} for i,t in enumerate(texts)]}

class EditorialTests(unittest.TestCase):
    def test_candidate_not_failure_and_offset(self):
        v=view("前言\n以下四項步驟：\n建立來源清單")
        r=lint(v)
        f=next(f for f in r["findings"] if f["rule_id"]=="E06")
        self.assertEqual(v["blocks"][0]["text"][slice(*f["span"])],f["excerpt"])
        self.assertEqual(f["status"],"CANDIDATE")
        self.assertEqual(r["status"],"REVIEW_REQUIRED")
        self.assertTrue(r["not_run"])
    def test_title_and_source_excluded(self):
        v=view("打造全方位工作","賦能")
        v["blocks"][0]["role"]="title";v["blocks"][1]["role"]="source"
        self.assertFalse(lint(v)["findings"])
    def test_repeat_candidates(self):
        v=view("研究限制與資料解讀說明","研究限制與資料解讀說明")
        r=lint(v)
        self.assertEqual(len([x for x in r["findings"] if x["rule_id"]=="E08"]),2)
    def test_protection(self):
        a=view("打造全方位工作","正文");a["blocks"][0]["locked"]=True
        self.assertEqual(lint(a)["findings"][0]["permission"],"REVIEW_ONLY")
        b=copy.deepcopy(a);b["blocks"][0]["text"]="改寫"
        self.assertEqual(compare(a,b)["status"],"FAIL")
        self.assertEqual(compare(a,a)["status"],"LOCAL_TEXT_MATCH")
        self.assertEqual(compare(view("無鎖定"),view("變更"))["status"],"NOT RUN")
    def test_authority_a_additions_and_order(self):
        a=view("甲","乙",authority="A")
        b=copy.deepcopy(a);b["blocks"].reverse()
        self.assertEqual(compare(a,b)["status"],"FAIL")
        b=copy.deepcopy(a);b["blocks"].append({**b["blocks"][0],"id":"new"})
        self.assertEqual(compare(a,b)["status"],"FAIL")
    def test_authority_mismatch_and_unknown_reporting(self):
        with self.assertRaises(ValueError): compare(view("甲",authority="A"),view("甲",authority="B"))
        a=view("自訂文字");a["blocks"][0]["role"]="unknown"
        self.assertEqual(next(x for x in lint(a)["not_run"] if x["check"]=="unclassified_block_phrase_scan")["block_ids"],["b0"])
    def test_duplicates_rejected(self):
        a=view("甲","乙"); a["blocks"][1]["id"]="b0"
        with self.assertRaises(ValueError): validate(a)
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"out.json";write_new(p,{"x":1})
            with self.assertRaises(FileExistsError): write_new(p,{"x":2})
            self.assertEqual(json.loads(p.read_text()),{"x":1})
    def test_native_extract_text_and_cell_roles(self):
        from pptx import Presentation
        from pptx.util import Inches
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/"case.pptx";r=Presentation();s=r.slides.add_slide(r.slide_layouts[5])
            s.shapes.title.text="標題"
            s.shapes.add_textbox(Inches(1), Inches(1), Inches(3), Inches(1)).text="自訂文字"
            t=s.shapes.add_table(1,1,Inches(1), Inches(3), Inches(3), Inches(1)).table;t.cell(0,0).text="儲存格"
            r.save(f); old=f.read_bytes();v=extract(f,"A")
            self.assertEqual(old,f.read_bytes())
            self.assertTrue(all(b["locked"] for b in v["blocks"]))
            self.assertEqual({b["text"]:b["role"] for b in v["blocks"]},{"標題":"title","自訂文字":"unknown","儲存格":"table"})
            self.assertEqual(compare(v,v)["status"],"LOCAL_TEXT_MATCH")
if __name__=="__main__": unittest.main()
