"""The page "Erweitert": its layout, its texts, the name that stands for a whole page (model.erw_entry)."""
import unittest

import helpers  # noqa: F401 - puts tools on sys.path
import mhk2patch.consts as K
from mhk2patch.model import erw_entry
from mhk2patch.texts import text_overrides


class Erw(unittest.TestCase):
    def test_page_number_is_free(self):
        pages = {n: v for n, v in vars(K).items() if n.startswith("PAGE_") and isinstance(v, int) and v < 0x100}
        self.assertEqual([n for n, v in pages.items() if v == K.PAGE_ERW], ["PAGE_ERW"])

    def test_layout(self):
        # a button is about 30 units high, its line about 18; 20 units of clear space to the next button
        for rows in (K.ERW_Y_ROWS, K.ERW_Y_ROWS_PLAIN):
            ys = rows + (K.ERW_Y_RANDOM,)
            for y, below in zip(ys, ys[1:]):
                self.assertGreaterEqual(below - (y + K.ERW_Y_LINE + 18), 20)
        self.assertGreaterEqual(K.ERW_Y_STD - K.ERW_Y_RANDOM, 35)
        # the championship page: the last track, the picture, the button, its line, the game's line at 505
        self.assertGreaterEqual(K.CHAMP_Y_ERW - (K.CHAMP_PICTURE[1] + K.CHAMP_PICTURE[3]), 20)
        self.assertGreaterEqual(505 - (K.CHAMP_Y_ERW_LINE + 18), 20)

    def test_question_kinds(self):
        self.assertEqual(K.CONF_ERW_STD - K.CONF_ERW_RANDOM, K.ERW_ITEM_STD - K.ERW_ITEM_RANDOM)
        self.assertGreater(K.CONF_ERW_RANDOM, K.CONF_TUNE_RESET)       # the question page compares with "jae"

    def test_entry(self):
        self.assertEqual(erw_entry(False, 5, 10, True, True), 10)      # off: the chosen entry does not count
        self.assertEqual(erw_entry(False, 5, 10, False, True), 0)
        self.assertEqual(erw_entry(False, 5, 10, True, False), 0)
        self.assertEqual(erw_entry(True, 5, 10, False, False), 5)      # on: its name, the hidden rows do not count
        self.assertEqual(erw_entry(True, 10, 10, False, True), 10)
        self.assertEqual(erw_entry(True, 10, 10, True, False), 0)      # "Standard", but 49 computer karts
        self.assertEqual(erw_entry(True, 0, 10, True, True), 0)

    def test_texts(self):
        t = dict(text_overrides("de", lines_only=True))
        self.assertEqual(t[K.TXT_ERW_LINE] % ("Riesen", "Nur Angriff"), "Gegner: Riesen, Items: Nur Angriff")
        self.assertEqual(t[K.TXT_ERW_LINE_TUNE] % ("Mondfahrt", "Riesen", "Standard"),
                         "Tuning: Mondfahrt, Gegner: Riesen, Items: Standard")
        self.assertEqual(t[K.TXT_ERW_TUNE_LINE] % ("Mondfahrt", 220), "Mondfahrt, Spitze etwa 220 km/h")
        for lang in ("de", "en"):                                       # text-20.csv splits at ";"
            for k, v in text_overrides(lang, lines_only=True):
                if K.TXT_ERW_BUTTON <= k <= K.TXT_ERW_TUNE:
                    self.assertNotIn(";", v, (lang, k))


if __name__ == "__main__":
    unittest.main()
