"""The achievements that follow from saved times and from the Mix presets (consts/extras.py, payload/ach_lists.py; the game itself: ach_lists_test.py)."""
import unittest

import helpers  # noqa: F401  (puts tools/ on the path)
from mhk2patch import consts as K
from mhk2patch.lang import LANGS
from mhk2patch.texts import text_overrides


class AchLists(unittest.TestCase):
    def test_what_they_need(self):
        self.assertEqual(K.ACH_LISTS, {"lv48": 48, "lvmonth": 24, "drivers7": K.CHARS, "mix10": 10, "lvall": 48})
        self.assertEqual(set(K.ACH_LISTS) - set(K.ACH_NEED), {"drivers7"})        # hidden until their challenges are open; a time trial always is
        self.assertTrue(all(thr is None for key, thr in K.ACHIEVEMENTS if key in K.ACH_LISTS))

    def test_bits(self):
        # a save of an older version has none of them
        for key in K.ACH_LISTS:
            self.assertEqual({K.ACH_REMAP[K.ACH[key]], K.ACH_REMAP3[K.ACH[key]], K.ACH_REMAP4[K.ACH[key]]}, {0xFF})
        self.assertGreaterEqual(K.ACH["lv48"], len(K.ACHIEVEMENTS) - len(K.ACH_LISTS))

    def test_save_block(self):
        # behind everything else of its highscore entry, and inside it
        self.assertGreaterEqual(K.ACH_MIX, K.LANG_MARK + 4)
        self.assertEqual(K.ACH_MIX_BITS, K.ACH_MIX + 4)
        self.assertLessEqual(K.ACH_MIX_BITS + 8, K.DAILY_ENTRY + 0xB4)
        self.assertEqual(K.CH_PRESET_MIX, 64)
        self.assertEqual(len({0, K.ACH_MIX_NEW, K.ACH_MIX_MAGIC}), 3)

    def test_texts(self):
        # an id of its own for each name and explanation, in every language
        ids = [base + k for base in (K.TXT_ACH_NAME0, K.TXT_ACH_DESC0) for k in range(len(K.ACHIEVEMENTS))]
        for lang in ("de", "en", *LANGS):
            texts = text_overrides(lang)
            found = [n for n, _ in texts]
            for n in ids:
                self.assertEqual(found.count(n), 1, (lang, n))
            by_id = dict(texts)
            for key, number in K.ACH_LISTS.items():
                name, desc = (by_id[base + K.ACH[key]] for base in (K.TXT_ACH_NAME0, K.TXT_ACH_DESC0))
                self.assertIn(str(number), desc, (lang, key))
                self.assertTrue(name)
                self.assertNotIn(";", name + desc)


if __name__ == "__main__":
    unittest.main()
