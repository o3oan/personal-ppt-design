import sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'examples')]
from font_manager import resolve

HAS_FONTS = all(any('error' not in f for f in resolve(name, sample='市集')['faces'])
                for name in ('Source Han Serif TC', 'Source Han Sans TC'))


@unittest.skipUnless(HAS_FONTS, 'Source Han fonts are not installed')
class FlatStyle(unittest.TestCase):
    def setUp(self):
        import flat_vector_deck
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.dir = Path(self.folder.name)
        self.deck = flat_vector_deck.build(self.dir / 'flat.pptx')

    def test_objects_are_movable_groups_without_shadows(self):
        from pptx import Presentation
        from pptx.oxml.ns import qn
        slides = list(Presentation(self.deck).slides)
        self.assertEqual(len(slides), 3)
        for slide in slides:
            groups = [s for s in slide.shapes if s.name.startswith('插畫：')]
            self.assertTrue(groups)
            self.assertFalse(list(slide._element.iter(qn('a:outerShdw'), qn('p:style'))))

    def test_limits(self):
        from flat_objects import FlatDeck
        from pptx.oxml.ns import qn
        deck = FlatDeck(palette='cocoa')
        page = deck.page()
        with self.assertRaises(ValueError):
            page.text(0, 0, 100, 40, '太小', pt=14)
        shadowed = page.object('卡片', shadow=True)
        shadowed.rect(10, 10, 100, 100, 'FFFFFF')
        self.assertEqual(len(list(shadowed.group._element.iter(qn('a:outerShdw')))), 1)
        with self.assertRaises(FileExistsError):
            deck.save(self.deck)
        with self.assertRaises(ValueError):
            FlatDeck(title_font='No Such Family', palette='cocoa')

    def test_merge_and_review_signals(self):
        from merge_decks import merge
        from pptx import Presentation
        from qa_engine import audit
        content = Presentation()
        content.slide_width, content.slide_height = 12192000, 6858000
        content.slides.add_slide(content.slide_layouts[6])
        content.save(self.dir / 'content.pptx')
        merge(self.dir / 'content.pptx', self.deck, self.dir / 'all.pptx', ['A1', 'C1', 'A2', 'A3'])
        rows = audit(self.dir / 'all.pptx')['findings']
        hard = [f for f in rows if f['severity'] in ('Major', 'Critical')
                and f['rule'] in ('outside_canvas_candidate', 'actual_bbox_overlap_candidate', 'type_minimum_size')]
        self.assertEqual(hard, [])

    def test_palette_is_required(self):
        from flat_objects import FlatDeck
        for options in ({}, {'brand': '1F5AA6'}):
            with self.assertRaisesRegex(ValueError, 'choose a palette'):
                FlatDeck(**options)

    def test_brand_colour_and_title_width(self):
        from flat_objects import FlatDeck, colours
        import flat_vector_deck
        from pptx import Presentation
        deck = flat_vector_deck.build(self.dir / 'brand.pptx', '1F5AA6')
        xml = ''.join(s._element.xml for s in Presentation(deck).slides)
        self.assertIn('1F5AA6', xml)
        self.assertNotIn(colours()['red'], xml)
        self.assertEqual(colours('FFE08A')['accent_text'], colours()['dark'])    # too pale for words
        with self.assertRaises(ValueError):
            FlatDeck(brand='#123', palette='cocoa')
        with self.assertRaises(ValueError):
            FlatDeck(palette='cocoa').page().title('很長的標題' * 12)

    def test_contrast_uses_the_shape_behind_the_text(self):
        from qa_engine import audit
        rows = audit(self.deck)['findings']
        self.assertFalse([f for f in rows if f['rule'] in ('low_contrast_text', 'type_size_count')])
        from flat_objects import FlatDeck
        deck = FlatDeck(palette='cocoa')
        deck.page().text(100, 100, 400, 60, '白字印在米色頁面', color=deck.colors['white'])
        rows = audit(deck.save(self.dir / 'pale.pptx'))['findings']
        self.assertTrue([f for f in rows if f['rule'] == 'low_contrast_text'])

    def test_contrast_follows_outlines_and_flags_pictures(self):
        import io
        from PIL import Image
        from flat_objects import FlatDeck, UNIT
        from qa_engine import audit
        deck = FlatDeck(palette='cocoa')
        page = deck.page()
        dot = page.object('圓')
        dot.oval(100, 100, 200, 200, deck.colors['dark'])
        page.text(105, 100, 30, 30, '角', color=deck.colors['white'])    # inside the box, outside the circle
        picture = io.BytesIO()
        Image.new('RGB', (8, 8), 'black').save(picture, 'PNG')
        page.slide.shapes.add_picture(picture, 600 * UNIT, 100 * UNIT, 200 * UNIT, 200 * UNIT)
        page.text(640, 180, 100, 40, '圖上字', color=deck.colors['white'])
        rules = {f['rule']: f for f in audit(deck.save(self.dir / 'shapes.pptx'))['findings']}
        self.assertEqual(rules['low_contrast_text']['evidence']['count'], 1)
        self.assertEqual(rules['text_contrast_over_picture']['evidence']['count'], 1)

    def test_objects_beside_a_native_chart(self):
        from flat_objects import FlatDeck
        from pptx import Presentation
        from pptx.chart.data import CategoryChartData
        from pptx.enum.chart import XL_CHART_TYPE
        built = Presentation()
        built.slide_width, built.slide_height = 12192000, 6858000
        slide = built.slides.add_slide(built.slide_layouts[6])
        data = CategoryChartData()
        data.categories = ['a', 'b']
        data.add_series('s', (1, 2))
        slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, 457200, 1371600, 6400800, 4114800, data)
        built.save(self.dir / 'built.pptx')
        deck = FlatDeck.open(self.dir / 'built.pptx', palette='cocoa')
        page = deck.page_at(1)
        page.backdrop(0, 0, 1333, 750)
        page.object('房子').rect(900, 250, 250, 250, deck.colors['red'])
        shapes = Presentation(deck.save(self.dir / 'both.pptx')).slides[0].shapes
        self.assertEqual(shapes[0].name, '底板：區塊')
        self.assertTrue(shapes[1].has_chart)
        self.assertEqual(shapes[2].name, '插畫：房子')
        page.object('遮住圖表').rect(300, 300, 100, 100, deck.colors['red'])
        with self.assertRaises(ValueError):
            deck.save(self.dir / 'covered.pptx')
        with self.assertRaises(ValueError):
            deck.page_at(2)

    def test_hand_finish_on_custom_drawings(self):
        import flat_vector_deck
        from asset_library import hand_finish
        from pptx import Presentation
        from pptx.oxml.ns import qn
        try:
            plain = flat_vector_deck.build(self.dir / 'plain.pptx')
        except ValueError as error:
            self.skipTest(str(error))
        hand_finish(plain, self.dir / 'hand.pptx')
        count = lambda f: sum(1 for s in Presentation(f).slides for _ in s._element.iter(qn('p:sp')))
        self.assertGreater(count(self.dir / 'hand.pptx'), count(plain))
        self.assertRaises(FileExistsError, hand_finish, plain, self.dir / 'hand.pptx')


if __name__ == '__main__':
    unittest.main()
