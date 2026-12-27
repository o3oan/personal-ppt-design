import sys
import tempfile
import unittest
import shutil
from pathlib import Path
import fitz
from pptx import Presentation
from pptx.util import Inches
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from native_render import import_pdf
from qa_engine import audit, sha


class NativeRenderTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.deck = self.root / "test.pptx"
        r = Presentation()
        r.slide_width, r.slide_height = Inches(10), Inches(5)
        r.slides.add_slide(r.slide_layouts[6])
        r.save(self.deck)
        self.pdf = self.root / "test.pdf"
        self.make_pdf()
        self.out = self.root / "evidence"

    def make_pdf(self, count=1, width=720):
        with fitz.open() as doc:
            for _ in range(count):
                doc.new_page(width=width, height=360)
            doc.save(self.pdf)

    def invoke(self, digest=None, note="Synthetic PDF test, not actual Office export"):
        return import_pdf(self.deck, self.pdf, self.out, digest or sha(self.deck), "test", note)

    def test_wrong_hash(self):
        with self.assertRaises(ValueError):
            self.invoke("a"*64)
        self.assertFalse(self.out.exists())

    def test_count(self):
        self.make_pdf(2)
        with self.assertRaises(ValueError):
            self.invoke()

    def test_aspect(self):
        self.make_pdf(width=360)
        with self.assertRaises(ValueError):
            self.invoke()

    def test_empty_attestation(self):
        with self.assertRaises(ValueError):
            self.invoke(note=" ")

    def test_no_overwrite(self):
        self.out.mkdir()
        with self.assertRaises(FileExistsError):
            self.invoke()

    @unittest.skipUnless(shutil.which("pdftoppm"), "Poppler not available")
    def test_binding_and_qa(self):
        h = sha(self.deck)
        b, p = self.invoke()
        self.assertEqual(b["deck_sha256"], h)
        self.assertEqual(b["pdf_sha256"], sha(p))
        self.assertEqual(b["pages"]["page-1.png"], sha(self.out / "page-1.png"))
        self.assertEqual(b["provenance"], "ATTESTED_EXTERNAL_EXPORT")
        self.assertNotEqual(audit(self.deck, self.out, pdf=p, render_binding=b)["status"], "PASS")
        self.assertEqual(sha(self.deck), h)
