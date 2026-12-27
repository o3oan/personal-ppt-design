import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from pptx import Presentation
from pptx.util import Inches

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from powerpoint_adapter import compare, sha
from powerpoint_text_edit import edit_text


class PowerPointTextEditTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "source.pptx"
        self.output = self.root / "edited.pptx"
        deck = Presentation()
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        slide.shapes.add_textbox(Inches(1), Inches(1), Inches(3), Inches(1)).text = "授權文字"
        slide.shapes.add_textbox(Inches(1), Inches(2), Inches(3), Inches(1)).text = "保護文字"
        deck.save(self.source)
        self.part = "ppt/slides/slide1.xml"
        self.shape_id = str(slide.shapes[0].shape_id)
        self.scope = {"source_sha256": sha(self.source), "slides": {self.part: [self.shape_id]}}

    def test_surgical_edit_preserves_package_and_sets_all_script_fonts(self):
        result = edit_text(self.source, self.output, sha(self.source), self.part, self.shape_id,
                           "授權文字", "授權文字－修正版", "Source Han Sans TC")
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(compare(self.source, self.output, self.scope)["status"], "PASS")
        raw = ZipFile(self.output).read(self.part).decode("utf-8")
        self.assertIn("授權文字－修正版", raw)
        self.assertIn("保護文字", raw)
        self.assertEqual(raw.count('typeface="Source Han Sans TC"'), 3)

    def test_refuses_wrong_hash_overwrite_and_ambiguous_text(self):
        with self.assertRaisesRegex(ValueError, "hash"):
            edit_text(self.source, self.output, "0" * 64, self.part, self.shape_id, "授權文字", "新", None)
        with self.assertRaisesRegex(ValueError, "missing or ambiguous"):
            edit_text(self.source, self.output, sha(self.source), self.part, self.shape_id, "不存在", "新", None)
