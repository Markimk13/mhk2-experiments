"""The patch's texts (text-20.csv), the preset names and the tuning page's navigation table."""
import re
import unittest

import helpers  # noqa: F401 - puts tools on sys.path
from mhk2patch.consts import PICK_LAST_ITEM, PICK_NAV_N, TUNE_PRESETS, hsv_key, pick_nav, preset_text_id
from mhk2patch.texts import TEXTS, text_overrides


class Texts(unittest.TestCase):
    def test_same_ids_in_every_language(self):
        ids = {lang: [i for i, _ in text_overrides(lang, "1.13", lines_only=True)] for lang in TEXTS}
        for lang, lang_ids in ids.items():
            self.assertEqual(lang_ids, ids["de"], lang)

    def test_no_id_twice(self):
        ids = [i for i, _ in text_overrides("de", "1.13", lines_only=True)]
        twice = sorted({i for i in ids if ids.count(i) > 1})
        self.assertEqual(twice, [])

    def test_lines_fit_the_csv(self):
        for lang in TEXTS:
            for i, text in text_overrides(lang, "1.13", lines_only=True):
                self.assertNotIn("\n", text, (lang, i))
                text.encode("cp1252")                       # the game reads cp1252

    def test_tags_balanced(self):
        for lang in TEXTS:
            for i, text in text_overrides(lang, "1.13", lines_only=True):
                for tag in ("color", "scale", "font"):
                    self.assertEqual(len(re.findall("<%s[ >]" % tag, text)), text.count("</%s>" % tag),
                                     (lang, i, tag, text))
                self.assertEqual(text.count("<marker>") % 2, 0, (lang, i, text))


class Menu(unittest.TestCase):
    def test_preset_text_ids_unique(self):
        ids = [preset_text_id(n) for n in range(len(TUNE_PRESETS))]
        self.assertEqual(len(set(ids)), len(ids))

    def test_pick_nav_stays_on_the_page(self):
        nav = pick_nav()
        self.assertEqual(len(nav), 4 * PICK_NAV_N)
        self.assertTrue(all(b < PICK_NAV_N or b == PICK_LAST_ITEM for b in nav))   # FEh: the entry selected last

    def test_version_order(self):
        order = ["1.12", "1.13-pre1", "1.13-pre54", "1.13", "1.14-pre1", "2.0-pre1"]
        self.assertEqual(sorted(order, key=hsv_key), order)


if __name__ == "__main__":
    unittest.main()
