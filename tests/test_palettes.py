"""Topic palettes keep text readable."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import flat_objects as fo

TOPIC_PALETTES = ('indigo', 'pine', 'plum', 'cobalt', 'teal', 'cocoa', 'moss', 'navy')


class TopicPalettes(unittest.TestCase):
    def test_topic_palettes_reach_text_contrast(self):
        for key in TOPIC_PALETTES:
            p = fo.PALETTES[key]
            for role in ('ink', 'primary', 'accent'):
                self.assertGreaterEqual(fo.contrast(p[role].lstrip('#'), p['background'].lstrip('#')), 7.0, (key, role))


if __name__ == '__main__':
    unittest.main()
