import os, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.dont_write_bytecode = True
import asset_library as al
from pptx import Presentation
from pptx.oxml.ns import qn


from flat_curves import CurveDeck


class AssetLibraryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.old = os.environ.get('PERSONAL_PPT_CACHE')
        os.environ['PERSONAL_PPT_CACHE'] = cls.temp.name

    @classmethod
    def tearDownClass(cls):
        al._decks.clear()
        if cls.old is None:
            del os.environ['PERSONAL_PPT_CACHE']
        else:
            os.environ['PERSONAL_PPT_CACHE'] = cls.old
        cls.temp.cleanup()

    def test_catalogue_covers_sixty_pages(self):
        self.assertEqual({n for n, _ in al.catalogue()}, set(range(1, 61)))

    def test_place_both_finishes_with_unique_ids(self):
        deck = Presentation()
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        for i, style in enumerate(('flat', 'hand', '手繪')):
            shape = al.place(slide, '圓潤', 300 + i * 300, 700, 400, style=style, source_page=37)
            self.assertEqual(shape.shape_type, 6)
            self.assertAlmostEqual(shape.height / al.PX, 400, delta=1)
            self.assertAlmostEqual((shape.top + shape.height) / al.PX, 700, delta=1)
        ids = [e.get('id') for e in slide._element.iter(qn('p:cNvPr'))]
        self.assertEqual(len(ids), len(set(ids)))
        deck.save(Path(self.temp.name) / 'placed.pptx')

    def test_an_outlined_shape_keeps_its_own_line_colour(self):
        import asset_library as lib
        source, out = Path(self.temp.name) / 'rims.pptx', Path(self.temp.name) / 'rims-hand.pptx'
        deck = CurveDeck(palette='pine')
        lens = deck.page().object('眼鏡')
        lens.oval(300, 300, 120, 100, 'FFFFFF', line='8D3420', line_width=8)
        deck.save(str(source))
        lib.hand_finish(source, out)
        inked = [s for s in Presentation(out).slides[0]._element.iter(qn('p:sp'))
                 if s[0][0].get('name') == '手繪線']
        self.assertEqual([e.get('val') for e in inked[0].iter(qn('a:srgbClr'))], ['8D3420'])

    def test_unknown_name_and_style(self):
        deck = Presentation()
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        with self.assertRaises(KeyError):
            al.place(slide, '不存在', 0, 0, 100)
        with self.assertRaises(ValueError):
            al.place(slide, '圓潤', 0, 0, 100, style='oil')

    def test_clothes_follow_the_palette_and_skin_stays(self):
        import asset_library as lib
        table = lib.recolouring('cobalt')
        self.assertEqual(table['A54B30'], '1E4CAF')
        for kept in ('F5BE97', 'BF7854', '35252C', 'FFFFFF'):
            self.assertNotIn(kept, table)
        self.assertRaises(ValueError, lib.recolouring, 'nope')

    def test_new_figures_beyond_the_catalogue(self):
        import asset_library as lib
        try:
            deck = CurveDeck(palette='cobalt')
        except ValueError as error:
            self.skipTest(str(error))
        page = deck.page()
        for style in ('flat', 'hand'):
            made = lib.draw(page, 300, 700, 400, name='接電話', pose='call', outfit='hoodie', hair='curly', style=style)
            self.assertEqual((made.name, made.height), (lib.PREFIX + '接電話', 400 * lib.PX))
        lib.draw(page, 700, 700, 400, outfit='polo', body='圓潤', top='8E2A31')
        lib.draw(page, 900, 700, 320, pose='notes')
        self.assertRaises(ValueError, lib.draw, page, 0, 0, 100, pose='fly')
        self.assertRaises(ValueError, lib.draw, page, 0, 0, 100, pose='talk', body='圓潤')

    def test_every_listed_option_draws(self):
        import asset_library as lib
        try:
            deck = CurveDeck(palette='pine')
        except ValueError as error:
            self.skipTest(str(error))
        for key, values in lib.OPTIONS.items():
            for value in values:
                lib.draw(deck.page(), 300, 700, 400, **{key: value})

    def test_one_outline_per_thing_and_none_for_inner_details(self):
        from flat_curves import CurveDeck
        from pptx import Presentation
        with tempfile.TemporaryDirectory() as d:
            deck = CurveDeck(palette='pine')
            o = deck.page().object('盆栽')
            o.rect(200, 300, 300, 220, '873A1F')    # pot: one outline
            o.oval(320, 380, 60, 60, 'D8D2C2')      # something inside it: none
            o.poly([(230, 330), (330, 331), (230, 333)], '9CC9AE')    # a vein: none
            o.oval(700, 300, 90, 90, '3F8F68')      # two overlapping leaves: one silhouette under both
            o.oval(740, 320, 90, 90, '2F7353')
            deck.save(str(Path(d) / 'flat.pptx'))
            al.hand_finish(Path(d) / 'flat.pptx', Path(d) / 'hand.pptx')
            names = [e.get('name') for e in Presentation(str(Path(d) / 'hand.pptx')).slides[0]._element.iter()
                     if e.tag.endswith('}cNvPr')]
            self.assertEqual(names.count('手繪線'), 3)    # the pot, and one ribbon for each leaf under the pair

    def test_hand_finish_never_inks_a_drawing_twice(self):
        from flat_curves import CurveDeck
        from pptx import Presentation

        def ink(path):
            names = [e.get('name') for e in Presentation(str(path)).slides[0]._element.iter() if e.tag.endswith('}cNvPr')]
            return names.count('手繪線'), names.count('蠟筆')

        with tempfile.TemporaryDirectory() as d:
            deck = CurveDeck(palette='pine')
            page = deck.page()
            al.draw(page, 300, 600, 400, style='hand')
            al.draw(page, 800, 600, 400, style='flat')
            deck.save(str(Path(d) / 'mixed.pptx'))
            al.hand_finish(Path(d) / 'mixed.pptx', Path(d) / 'once.pptx')
            al.hand_finish(Path(d) / 'once.pptx', Path(d) / 'twice.pptx')
            before, once, twice = (ink(Path(d) / n) for n in ('mixed.pptx', 'once.pptx', 'twice.pptx'))
            self.assertGreater(once[0], before[0])    # the flat figure gets the finish
            self.assertLess(once[0], before[0] * 2.5)    # the hand-drawn one does not get it again
            self.assertEqual(once, twice)

            def sizes(path):    # drawings must not shrink inside their shapes on a second pass
                return [(int(q.get('w')), int(q.get('h'))) for q in Presentation(str(path)).slides[0]._element.iter(qn('a:path'))]
            self.assertEqual(sizes(Path(d) / 'once.pptx'), sizes(Path(d) / 'twice.pptx'))


if __name__ == '__main__':
    unittest.main()
