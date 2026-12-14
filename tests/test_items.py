"""The page "Items" (issue #43 point 2): its rows and where they are stored, its texts, the
highscore check of own settings, and the patch sites of the respawn time, the special items and
the glow of the HUD icon."""
import struct
import unittest

import helpers
from mhk2patch import model
from mhk2patch.consts import (CHARS_BASE, GLOW_ALPHA, GLOW_PULSE, GLOW_UV, HS_USED, ITEM_ALLOCS, ITEM_FACTOR, ITEM_GROW, ITEM_MODEL, ITEM_OWNER, MODEL_SCALE, PU_BALL, PU_FAKE, PU_XFIELD,
                              ITEM_PER_ITEM, ITEM_PER_ITEM_N, ITEM_RESPAWN_VALUE, ITEM_SPECIAL_VALUE, ITEMS_BASE,
                              ITEMS_END, ITEMS_MARK, KITEM_LEN_SITES, PAGE_ITEMS, RESPAWN_ROW, RESPAWN_STD,
                              ROW_ITEM_LAST, ROW_ITEM_RESPAWN, ROW_ITEM_SPECIAL, ROW_LAST, SPEC_GS_CALLS, SPEC_LEN,
                              SPEC_LEN_SITES, SPECIAL_ROW, SUB_PAGES, TUNE_LIMIT_ITEM, TXT_INFO, TXT_ITEM_RESPAWN_INFO,
                              TXT_ITEM_RESPAWN_ROW, TXT_ITEM_SPECIAL_INFO, TXT_ITEM_SPECIAL_ROW, TXT_ITEMS_BUTTON,
                              TXT_ITEMS_LINE, TXT_ITEMS_SECS, TXT_ITEMS_TITLE, row_offset)
from mhk2patch.texts import text_overrides

EXE = helpers.original_exe()


class Rows(unittest.TestCase):
    def test_rows_behind_figuren(self):
        self.assertEqual((ROW_ITEM_RESPAWN, ROW_ITEM_SPECIAL), (ROW_LAST + 1, ROW_LAST + 2))
        self.assertEqual(ROW_ITEM_LAST, ROW_ITEM_SPECIAL)
        self.assertIn((PAGE_ITEMS, ROW_ITEM_RESPAWN, ROW_ITEM_LAST + 1), SUB_PAGES)
        self.assertEqual(len(TXT_INFO), ROW_ITEM_LAST)
        self.assertEqual(TXT_INFO[ROW_ITEM_RESPAWN - 1:], (TXT_ITEM_RESPAWN_INFO, TXT_ITEM_SPECIAL_INFO))
        # rows, "Zurück", then the label of "Am Limit" (empty here)
        self.assertEqual(TUNE_LIMIT_ITEM["items"], ROW_ITEM_LAST - ROW_ITEM_RESPAWN + 2)

    def test_values(self):
        # 1 to 5 s in steps of 0.5 s, the game's 3 s; 0 to 100 % in steps of 10 %, none by default
        lo, hi, step, std = RESPAWN_ROW
        self.assertEqual((lo, hi, step, std), (10, 50, 5, RESPAWN_STD))
        self.assertEqual(RESPAWN_STD, 30)
        self.assertEqual(SPECIAL_ROW, (0, 100, 10, 0))

    def test_storage_in_entry_57(self):
        self.assertEqual(ITEMS_BASE, 0x234 + 57 * 0xB4)
        self.assertEqual(ITEMS_END, CHARS_BASE)
        self.assertIn(57, HS_USED)
        self.assertEqual(ITEMS_MARK, ITEMS_BASE)
        self.assertEqual(row_offset(ROW_ITEM_RESPAWN), ITEM_RESPAWN_VALUE)
        self.assertEqual(row_offset(ROW_ITEM_SPECIAL), ITEM_SPECIAL_VALUE)
        # the room of #43 point 3 behind them, inside the entry
        self.assertLess(ITEM_SPECIAL_VALUE, ITEM_PER_ITEM)
        self.assertLessEqual(ITEM_PER_ITEM + ITEM_PER_ITEM_N, ITEMS_END)


class Texts(unittest.TestCase):
    def test_both_languages(self):
        for lang, secs, half, respawn, line in (("de", "3 s", "2,5 s", "Neue Box: 2,5 s", "Neue Box: 3 s, Spezial: 0 %"),
                                                ("en", "3 s", "2.5 s", "Box respawn: 2.5 s", "Box respawn: 3 s, special: 0 %")):
            t = dict(text_overrides(lang, lines_only=True))
            self.assertEqual(t[TXT_ITEMS_BUTTON], "Items")
            self.assertIn("Items", t[TXT_ITEMS_TITLE])
            self.assertEqual(t[TXT_ITEMS_SECS] % 3, secs)
            self.assertEqual(t[TXT_ITEMS_SECS + 1] % (2, 5), half)
            self.assertEqual(t[TXT_ITEM_RESPAWN_ROW] % half, respawn)
            self.assertEqual(t[TXT_ITEM_SPECIAL_ROW] % 30, ("Spezial-Items" if lang == "de" else "Special items") + ": 30 %")
            self.assertIn(line, t[TXT_ITEMS_LINE] % (secs, 0))
            self.assertLess(len(t[TXT_ITEMS_LINE] % ("x" * 0x1F, 100)), 0x80)       # items_line's buffer

    def test_no_semicolon(self):
        """text-20.csv splits at ';': a text with one is cut there in the game."""
        for lang in ("de", "en"):
            for k, v in text_overrides(lang, lines_only=True):
                if TXT_ITEMS_BUTTON <= k <= TXT_ITEM_SPECIAL_INFO:
                    self.assertNotIn(";", v, (lang, k))

    def test_custom_lists_say_settings(self):
        de = dict(text_overrides("de", lines_only=True))
        en = dict(text_overrides("en", lines_only=True))
        self.assertTrue(any(v.endswith("eigene Einstellungen") for v in de.values()))
        self.assertTrue(any(v.endswith("custom settings") for v in en.values()))
        self.assertFalse(any("eigene Gegner" in v for v in de.values()))
        self.assertFalse(any("custom opponents" in v for v in en.values()))


class Custom(unittest.TestCase):
    def test_items_make_it_custom(self):
        self.assertFalse(model.opp_custom())
        self.assertFalse(model.opp_custom(respawn=RESPAWN_STD, special=0))
        self.assertTrue(model.opp_custom(respawn=10))
        self.assertTrue(model.opp_custom(respawn=50))
        self.assertTrue(model.opp_custom(special=10))
        self.assertTrue(model.opp_custom(special=100))

    def test_hundred_needs_stock_items(self):
        self.assertTrue(model.ach_hundred(4, 1, 50, 100))
        self.assertFalse(model.ach_hundred(4, 1, 50, 100, special=50))
        self.assertFalse(model.ach_hundred(4, 1, 50, 100, respawn=20))


class Special(unittest.TestCase):
    def test_elements_grow(self):
        self.assertEqual(ITEM_GROW, 12)                 # the factor, the owner, the birth time of #43 point 4
        self.assertEqual(ITEM_OWNER, 4)
        self.assertEqual(sorted(ITEM_FACTOR), [0, 1, 4, 5, 6])
        for va, orig, kind, size in ITEM_ALLOCS:
            self.assertEqual(ITEM_FACTOR[kind], size)
            self.assertEqual(int(orig.split()[1], 16), size)

    def test_reach_sites(self):
        vas = {va for va, _, _ in KITEM_LEN_SITES}
        self.assertEqual(set(SPEC_LEN), set(SPEC_LEN_SITES))
        self.assertTrue(set(SPEC_LEN_SITES.values()) <= vas)
        # the hit car's register at each site is the one item_len_* sizes the reach by
        labels = {va: label for va, label, _ in KITEM_LEN_SITES}
        for kind, (elem, car, reach) in SPEC_LEN.items():
            self.assertNotEqual(elem, car)
            self.assertTrue(labels[SPEC_LEN_SITES[kind]].startswith("item_len_" + car), kind)

    def test_glow_alpha(self):
        self.assertAlmostEqual(GLOW_ALPHA - GLOW_PULSE, 0.35)
        self.assertAlmostEqual(GLOW_ALPHA + GLOW_PULSE, 0.75)

    def test_item_model(self):
        # the models of the kinds whose look grows: no Wurfloch (GS+60h) and no rocket; each
        # offset inside the element's stock size, below its factor
        self.assertEqual(set(ITEM_MODEL), {PU_FAKE, PU_XFIELD, PU_BALL})
        for kind, off in ITEM_MODEL.items():
            self.assertLess(off + 4, ITEM_FACTOR[kind] + 1)
        self.assertEqual(MODEL_SCALE, 0x2C)

    def test_glow_uv(self):
        u, v, w, h = GLOW_UV                              # inside the white middle of trackline.png
        self.assertTrue(0.25 <= u and u + w <= 0.75 and w > 0)
        self.assertEqual((v, h), (0.0, 1.0))


@unittest.skipUnless(EXE, "no original exe on this PC (.claude/sandbox/local.json)")
class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import patch_200cc as p
        cls.p = p
        cls.data, cls.listing, cls.patches = p.patch_exe(EXE, (p.FACTOR_200, p.FACTOR_250), (p.PULL_200, p.PULL_250),
                                                         version="1.14")
        cls.by_va = {va: (orig, new) for va, orig, new, _ in cls.patches}

    def test_allocators(self):
        for va, orig, kind, size in ITEM_ALLOCS:
            old, new = self.by_va[va]
            self.assertEqual(old, bytes.fromhex(orig))
            value = new[1] if new[0] == 0x6A else struct.unpack("<I", new[1:5])[0]
            self.assertEqual(value, size + ITEM_GROW)

    def test_calls_retargeted(self):
        p = self.p
        for va, _, _ in SPEC_GS_CALLS:
            old, new = self.by_va[va]
            self.assertEqual(old[0], 0xE8)
            self.assertEqual(va + 5 + struct.unpack("<i", old[1:5])[0], p.GS_GET)
        old, _ = self.by_va[p.HUD_ICON_CALL]
        self.assertEqual(p.HUD_ICON_CALL + 5 + struct.unpack("<i", old[1:5])[0], p.SPRITE_DRAW)
        for va in SPEC_LEN_SITES.values():
            self.assertIn(va, self.by_va)


if __name__ == "__main__":
    unittest.main()
