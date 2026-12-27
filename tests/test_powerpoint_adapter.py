import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from pptx import Presentation
from pptx.util import Inches
from powerpoint_adapter import compare, sha


class PowerPointAdapterTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name) / "source.pptx"
        self.edited = Path(temp.name) / "edited.pptx"
        deck = Presentation()
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        for label in ("authorized", "protected"):
            slide.shapes.add_textbox(Inches(1), Inches(1), Inches(3), Inches(1)).text = label
        deck.slides.add_slide(deck.slide_layouts[6])
        deck.save(self.source)
        self.part = "ppt/slides/slide1.xml"
        self.scope = {"source_sha256": sha(self.source),
                      "slides": {self.part: [str(slide.shapes[0].shape_id)]}}

    def rewrite(self, changes):
        with ZipFile(self.source) as before, ZipFile(self.edited, "w") as after:
            for name in before.namelist():
                raw = before.read(name)
                after.writestr(name, changes[name](raw) if name in changes else raw)

    def test_authorized_edit(self):
        self.rewrite({self.part: lambda raw: raw.replace(b">authorized<", b">revised<")})
        result = compare(self.source, self.edited, self.scope)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["gates"]["g4"], "NOT RUN")
        self.assertEqual(result["changed_parts"], [self.part])

    def test_protected_object_edit(self):
        self.rewrite({self.part: lambda raw: raw.replace(b">protected<", b">revised<")})
        with self.assertRaisesRegex(ValueError, "protected slide"):
            compare(self.source, self.edited, self.scope)

    def test_protected_package_part(self):
        self.rewrite({"ppt/slides/slide2.xml": lambda raw: raw + b"\n"})
        with self.assertRaisesRegex(ValueError, "protected part"):
            compare(self.source, self.edited, self.scope)

    def test_missing_id_and_wrong_hash(self):
        self.rewrite({self.part: lambda raw: raw.replace(b">authorized<", b">revised<")})
        self.scope["slides"][self.part] = ["999"]
        with self.assertRaisesRegex(ValueError, "shape missing"):
            compare(self.source, self.edited, self.scope)
        self.scope["source_sha256"] = "wrong"
        with self.assertRaisesRegex(ValueError, "frozen source"):
            compare(self.source, self.edited, self.scope)

    def test_same_file_and_no_change(self):
        with self.assertRaisesRegex(ValueError, "distinct copy"):
            compare(self.source, self.source, self.scope)
        self.rewrite({})
        with self.assertRaisesRegex(ValueError, "no observed"):
            compare(self.source, self.edited, self.scope)

    def test_xml_declaration_only_is_not_an_authorized_edit(self):
        self.rewrite({self.part: lambda raw: raw.split(b"?>", 1)[1]})
        with self.assertRaisesRegex(ValueError, "no observed"):
            compare(self.source, self.edited, self.scope)

    def test_office_roundtrip_separates_structural_protection_from_strict_package(self):
        def office_rewrite(raw):
            return raw.replace(b"<p:grpSpPr/>", b'<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>')
        self.rewrite({self.part: lambda raw: office_rewrite(raw).replace(b">authorized<", b">revised<"),
                      "ppt/slides/slide2.xml": office_rewrite})
        with self.assertRaisesRegex(ValueError, "protected"):
            compare(self.source, self.edited, self.scope)
        result = compare(self.source, self.edited, self.scope, "office-roundtrip")
        self.assertEqual(result["status"], "REVIEW_REQUIRED")
        self.assertEqual(result["structural_protection"], "PASS")
        self.assertEqual(result["strict_package_preservation"], "FAIL")
