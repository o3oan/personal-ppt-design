import io
from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from chart_preservation import compare


class ChartPreservationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.before, self.after = [Path(temp.name) / n for n in ("before.pptx", "after.pptx")]
        deck = Presentation()
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        inputs = CategoryChartData()
        inputs.categories = ["a", "b"]
        inputs.add_series("counts", (72, 18))
        slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(1), Inches(1), Inches(6), Inches(4), inputs)
        deck.save(self.before)

    def rewrite(self, transform):
        with ZipFile(self.before) as original, ZipFile(self.after, "w") as revised:
            for name in original.namelist():
                data = transform(name, original.read(name))
                if data is not None:
                    revised.writestr(name, data)

    def test_unchanged(self):
        self.rewrite(lambda _, raw: raw)
        self.assertEqual(compare(self.before, self.after)["status"], "PASS")

    def test_dropped_workbook_with_same_chart_cache(self):
        def transform(name, raw):
            if name.endswith(".xlsx"):
                return None
            if name == "ppt/charts/chart1.xml":
                root = etree.fromstring(raw)
                node = root.find("{*}externalData")
                root.remove(node)
                return etree.tostring(root)
            if name == "ppt/charts/_rels/chart1.xml.rels":
                return None
            return raw
        self.rewrite(transform)
        self.assertEqual([f["rule"] for f in compare(self.before, self.after)["findings"]],
                         ["embedded_workbook_missing"])

    def test_changed_workbook_with_same_chart_cache(self):
        def transform(name, raw):
            if not name.endswith(".xlsx"):
                return raw
            rebuilt = io.BytesIO()
            with ZipFile(io.BytesIO(raw)) as old, ZipFile(rebuilt, "w") as new:
                for path in old.namelist():
                    data = old.read(path)
                    if path == "xl/worksheets/sheet1.xml":
                        data = data.replace(b">72<", b">70<")
                    new.writestr(path, data)
            return rebuilt.getvalue()
        self.rewrite(transform)
        self.assertEqual(compare(self.before, self.after)["findings"],
                         [{"chart": "1/2", "rule": "embedded_workbook_changed",
                           "parts": ["xl/worksheets/sheet1.xml"]}])

    def test_explicit_reviewed_shape_id_remap(self):
        self.rewrite(lambda name, raw: raw.replace(b'cNvPr id="2"', b'cNvPr id="68"')
                     if name == "ppt/slides/slide1.xml" else raw)
        self.assertEqual(compare(self.before, self.after)["status"], "FAIL")
        self.assertEqual(compare(self.before, self.after, {"1/2": "1/68"})["status"], "PASS")

    def test_changed_cache_with_same_workbook(self):
        self.rewrite(lambda name, raw: raw.replace(b">72<", b">70<") if name == "ppt/charts/chart1.xml" else raw)
        self.assertEqual([f["rule"] for f in compare(self.before, self.after)["findings"]],
                         ["chart_data_xml_changed"])
