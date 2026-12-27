import sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.dont_write_bytecode = True
from deliver_options import deliver
from pptx import Presentation

PICKS = ['cocoa=像舊布料', 'indigo=沉穩', 'plum=活潑']
ASSETS = ['講者:16:封面', '翻閱書本:21:內頁', '服務人員:17:報名', '果樹:46:結尾', '靈感:59:重點']


class DeliverOptionsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.deck = Path(self.temp.name) / '簡報.pptx'
        Presentation().save(self.deck)

    def tearDown(self):
        self.temp.cleanup()

    def test_three_sample_pages_and_the_reply_ends_with_the_question(self):
        out, reply = deliver(self.deck, 'teal', '扁平人物', PICKS, ASSETS)
        self.assertEqual(len(Presentation(out).slides), 3)
        for word in ('像舊布料', '沉穩', '活潑', '**講者**（第 16 頁）', '青碧'):
            self.assertIn(word, reply)
        self.assertEqual(reply.splitlines()[-1], '要不要改成手繪風、換配色，或是換素材？')

    def test_formal_deck_gets_only_the_palette_preview(self):
        out, reply = deliver(self.deck, 'teal', '無插畫', PICKS, no_assets=True)
        self.assertEqual(len(Presentation(out).slides), 1)
        self.assertNotIn('素材', reply)

    def test_incomplete_input_is_refused(self):
        for picks, assets in ((PICKS[:2], ASSETS), (['cocoa', *PICKS[1:]], ASSETS), (PICKS, ASSETS[:4]),
                              (PICKS, ['講者:99:封面', *ASSETS[1:]])):
            with self.assertRaises(ValueError):
                deliver(self.deck, 'teal', 'x', picks, assets)


if __name__ == '__main__':
    unittest.main()
