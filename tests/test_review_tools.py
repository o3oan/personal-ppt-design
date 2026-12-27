import sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from pptx import Presentation

from compare_versions import compare
from flat_objects import colours
from qa_engine import triage
from style_preflight import DEFAULT_FONT, import_error


class ReviewTools(unittest.TestCase):
    def deck(self, folder, name, boxes):
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        for i, text in enumerate(boxes):
            slide.shapes.add_textbox(0, i * 500000, 4000000, 400000).text_frame.text = text
        prs.save(Path(folder) / name)
        return Path(folder) / name

    def test_compare_ignores_layout_and_finds_missing_numbers(self):
        with tempfile.TemporaryDirectory() as folder:
            a = self.deck(folder, 'a.pptx', ['領域專長', '智慧科技、環境治理', '共 63 項，565 人'])
            same = self.deck(folder, 'b.pptx', ['領域專長', '智慧科技、', '環境治理', '共63項 565人'])
            short = self.deck(folder, 'c.pptx', ['領域專長', '智慧科技、環境治理'])
            self.assertEqual(compare(a, same)['differences'], [])
            self.assertEqual(compare(a, short)['differences'][0]['numbers_only_in_a'], ['565', '63'])

    def test_palette_colours(self):
        sage = colours(palette='sage-olive')
        self.assertEqual((sage['red'], sage['accent_text']), ('7A8B64', sage['dark']))
        self.assertEqual(colours()['panel'], 'E6DACA')
        self.assertEqual(colours()['red'], '9B3A1F')
        from flat_objects import PALETTES
        from spec_builder import _contrast
        for p in PALETTES.values():    # the warning colour is text, so it must read on every background
            self.assertGreaterEqual(_contrast(sage['warn'], p['background']), 7, p['id'])
        with self.assertRaises(ValueError):
            colours(palette='nope')

    def test_title_colour_and_chart_fonts(self):
        from pptx.chart.data import CategoryChartData
        from pptx.oxml.ns import qn
        from flat_objects import FlatDeck
        from spec_builder import _contrast
        sage = colours(palette='sage-olive')
        self.assertEqual((sage['bg'], sage['title']), ('FBF9F3', '5F6F4B'))
        self.assertGreaterEqual(_contrast(sage['title'], sage['bg']), 4.5)
        self.assertEqual(colours()['title'], colours()['dark'])
        with tempfile.TemporaryDirectory() as folder:
            def chart_deck(deck, name):
                data = CategoryChartData()
                data.categories = ['教學']
                data.add_series('經費', [1])
                deck.page().slide.shapes.add_chart(57, 0, 0, 4000000, 3000000, data)
                return deck.save(Path(folder) / name)
            deck = FlatDeck('Source Han Sans TC', 'Source Han Sans TC', palette='sage-olive')
            title = deck.page().title('經費')
            self.assertEqual(str(title.text_frame.paragraphs[0].runs[0].font.color.rgb), '5F6F4B')
            saved = chart_deck(deck, 'a.pptx')
            chart = next(s for slide in Presentation(saved).slides for s in slide.shapes if s.has_chart).chart
            faces = [e.get('typeface') for e in chart._chartSpace.iter(qn('a:ea'))]
            self.assertEqual(faces, ['Source Han Sans TC'])
            reopened = FlatDeck.open(saved, title_font='Source Han Sans TC', body_font='Source Han Sans TC', palette='sage-olive')
            self.assertEqual(len(reopened.kept_charts), 1)

    def test_triage_groups_minor_findings_only(self):
        row = lambda i, severity, page: dict(id=str(i), rule='r', severity=severity, status='REVIEW', page=page)
        result = triage([row(1, 'Minor', 2), row(2, 'Minor', 3), row(3, 'Major', 4)])
        self.assertEqual([f['id'] for f in result['action']], ['3'])
        self.assertEqual(result['minor'], [dict(rule='r', count=2, pages=[2, 3])])

    def test_preflight_defaults_and_real_import(self):
        self.assertEqual(DEFAULT_FONT['formal'], 'sans')
        self.assertIsNone(import_error('pillow'))
        self.assertIsNotNone(import_error('no-such-package'))


if __name__ == '__main__':
    unittest.main()
