import sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.dont_write_bytecode = True
import style_options
from pptx import Presentation


class StyleOptionsTest(unittest.TestCase):
    def test_two_pages_every_palette_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            out = style_options.build(Path(d) / 'options.pptx', 'cobalt')
            slides = list(Presentation(out).slides)
            self.assertEqual(len(slides), 2)
            text = ''.join(s.text_frame.text for s in slides[0].shapes if s.has_text_frame)
            for i in range(1, len(style_options.palettes()) + 1):
                self.assertIn(f'{i} ', text)
            self.assertIn('（目前）', text)
            with self.assertRaises(FileExistsError):
                style_options.build(out)

    def test_recommended_palettes_get_a_preview_page(self):
        with tempfile.TemporaryDirectory() as d:
            picks = ['cobalt', 'ink-blue-red', 'nordic-blue-red']
            out = style_options.build(Path(d) / 'preview.pptx', 'pine', picks, preview_only=True)
            slides = Presentation(str(out)).slides
            self.assertEqual(len(slides), 1)
            text = ' '.join(s.text_frame.text for s in slides[0].shapes if s.has_text_frame)
            for key in ['pine', *picks]:
                self.assertIn(style_options.palettes()[key]['name'], text)
            full = style_options.build(Path(d) / 'full.pptx', 'pine', picks)
            self.assertEqual(len(Presentation(str(full)).slides), 3)
            for bad in (['cobalt'], ['pine', 'cobalt', 'ink-blue-red'], ['cobalt', 'cobalt', 'ink-blue-red']):
                with self.assertRaises(ValueError):
                    style_options.build(Path(d) / 'bad.pptx', 'pine', bad)


class SwatchLabelTest(unittest.TestCase):
    def test_every_palette_is_labelled_with_its_full_name(self):
        with tempfile.TemporaryDirectory() as folder:
            out = style_options.build(Path(folder) / 'options.pptx', 'teal')
            written = [s.text_frame.text.replace('\n', '').replace('\x0b', '') for s in Presentation(out).slides[0].shapes if s.has_text_frame]
        for i, (key, value) in enumerate(style_options.palettes().items(), 1):
            self.assertIn(f"{i} {value['name']}" + ('（目前）' if key == 'teal' else ''), written)


if __name__ == '__main__':
    unittest.main()
