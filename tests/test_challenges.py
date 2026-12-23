"""The challenge draw's Python mirror: a seed must give the same challenge in every later build."""
import functools
import json
import os
import unittest

import helpers
from mhk2patch import model
from mhk2patch.consts import CH_DRAW_VERSION, CH_PAIR_OUT, CH_SEED_DIGITS

# slow, and the same on every call
model.challenge_sets = functools.lru_cache(None)(model.challenge_sets)
model.challenge_pace_cum = functools.lru_cache(None)(model.challenge_pace_cum)


class FrozenDraws(unittest.TestCase):
    def test_draws_match_snapshot(self):
        with open(os.path.join(helpers.FIXTURES, "challenge_draws_v1.json"), encoding="utf-8") as f:
            draws = json.load(f)["draws"]
        for seed, want in draws.items():
            track, start, share, char, values = model.challenge_draw(int(seed))
            self.assertEqual([track, start, share, char, list(values)], want, "seed %s" % seed)

    def test_draw_skips_bad_pairs(self):
        sets = model.challenge_sets()
        for seed in range(300):
            track, _, _, _, values = model.challenge_draw(seed)
            self.assertFalse(CH_PAIR_OUT[track] >> sets.index(values) & 1, seed)

    def test_medals_in_order(self):
        for seed in range(50):
            gold, silver, bronze = model.challenge_medals(seed)
            self.assertLess(0, gold)
            self.assertLessEqual(gold, silver)
            self.assertLessEqual(silver, bronze)


class Seeds(unittest.TestCase):
    def test_text_round_trip(self):
        for version in range(1, CH_DRAW_VERSION + 1):
            for seed in (0, 1, 42, 123456789, 0xFFFFFFFF):
                text = model.challenge_seed_text(version, seed)
                self.assertEqual(model.challenge_parse_seed(text), (version, seed), text)

    def test_bad_seeds(self):
        self.assertIsNone(model.challenge_parse_seed("12a"))
        self.assertIsNone(model.challenge_parse_seed("-5"))
        self.assertIsNone(model.challenge_parse_seed("4294967296"))                    # 2^32
        self.assertIsNone(model.challenge_parse_seed("%d%0*d" % (CH_DRAW_VERSION + 1, CH_SEED_DIGITS, 1)))

    def test_leading_zeros(self):
        self.assertEqual(model.challenge_parse_seed("0007"), (1, 7))
        self.assertEqual(model.challenge_parse_seed(""), (1, 0))

    def test_daily_seeds_differ(self):
        seeds = {model.challenge_daily_seed(d) for d in range(154235, 154235 + 3000)}
        self.assertEqual(len(seeds), 3000)


class Dates(unittest.TestCase):
    def test_known_days(self):
        import datetime
        day0 = datetime.date(1601, 1, 1)
        for date in (datetime.date(2026, 12, 6), datetime.date(2024, 2, 29), datetime.date(2000, 1, 1),
                     datetime.date(2100, 3, 1)):
            day = (date - day0).days
            self.assertEqual(model.challenge_date(day), (date.day, date.month, date.year))


if __name__ == "__main__":
    unittest.main()


class Tabs(unittest.TestCase):
    """The tab row of the challenge pages (1.14): Täglich | Zufall | Gespeicherte."""

    def test_texts(self):
        from mhk2patch.consts import CH_TAB_GREY, CH_TAB_ORANGE, CH_TABS, TXT_CH_TAB, TXT_CH_TAB_ON
        from mhk2patch.texts import TEXTS, text_overrides
        self.assertEqual(TXT_CH_TAB_ON, TXT_CH_TAB + CH_TABS)          # ch_tabs adds CH_TABS for the active one
        for lang, t in TEXTS.items():
            texts = dict(text_overrides(lang, "1.14", lines_only=True))
            for k, name in enumerate(("ch_daily", "ch_random", "ch_list")):
                for base, color in ((TXT_CH_TAB, CH_TAB_GREY), (TXT_CH_TAB_ON, CH_TAB_ORANGE)):
                    text = texts[base + k]
                    self.assertIn(t[name], text, lang)
                    self.assertIn("<color %s>" % color, text, lang)
                    self.assertEqual(text.count("<marker>"), 2, lang)   # scaled: the » « need the tags

    def test_items(self):
        from mhk2patch.consts import (CH_ITEM_DAILY, CH_ITEM_LIST, CH_ITEM_RANDOM, CH_TAB_DAILY, CH_TAB_LIST,
                                      CH_TAB_RANDOM, CH_TABS, CH_X_TABS, CHL_ITEM_BACK, CHL_ITEM_TAB0)
        # page 22h: the tabs are items 0..2 in the order of the row (ch_tab_go, tab_side)
        self.assertEqual((CH_ITEM_DAILY, CH_ITEM_RANDOM, CH_ITEM_LIST), (CH_TAB_DAILY, CH_TAB_RANDOM, CH_TAB_LIST))
        self.assertEqual((CH_TAB_DAILY, CH_TAB_RANDOM, CH_TAB_LIST, CH_TABS), (0, 1, 2, 3))
        self.assertEqual(list(CH_X_TABS), sorted(CH_X_TABS))
        # page 23h: behind "Zurück"; the input compares with 8-bit immediates
        self.assertEqual(CHL_ITEM_TAB0, CHL_ITEM_BACK + 1)
        self.assertLess(CHL_ITEM_TAB0 + CH_TABS, 0x80)

    def test_buttons(self):
        from mhk2patch import consts as c
        from mhk2patch.texts import TEXTS, text_overrides
        # the same four buttons in the same order behind the tabs of 22h and the rows of 23h (ch_keep)
        order = (c.CH_BTN_SEED, c.CH_BTN_MIDDLE, c.CH_BTN_NEXT, c.CH_BTN_BACK)
        self.assertEqual(order, (0, 1, 2, 3))
        self.assertEqual([c.CH_ITEM_SEED + k for k in order], [c.CH_ITEM_SEED, c.CH_ITEM_SAVE, c.CH_ITEM_NEXT, c.CH_ITEM_BACK])
        self.assertEqual([c.CHL_ITEM_SEED + k for k in order], [c.CHL_ITEM_SEED, c.CHL_ITEM_DELETE, c.CHL_ITEM_NEXT, c.CHL_ITEM_BACK])
        self.assertEqual((c.CH_ITEM_SEED, c.CHL_ITEM_SEED), (c.CH_TABS, c.CHL_ROWS))
        self.assertEqual(list(c.CH_X_BOTTOM), sorted(c.CH_X_BOTTOM))
        for lang in TEXTS:                                            # nothing says "Spielen" any more
            self.assertNotIn({"de": "Spielen", "en": "Play"}[lang], dict(text_overrides(lang, "1.14", lines_only=True)).values(), lang)

    def test_pictures(self):
        from mhk2patch import consts as c
        from mhk2patch.texts import TEXTS, text_overrides
        (x0, y0, w0, h0), (x1, y1, w1, h1) = c.CH_PICS                 # the track left, the driver right, as far from the middle
        self.assertEqual((y0, w0, h0), (y1, w1, h1))
        self.assertEqual((w0, x0 + w0 + x1), (h0, 800))
        self.assertGreaterEqual(x0, 20)
        # below the last row's best time (glyphs down to about 23 below its y), above the medals of the tabs without a list
        self.assertGreaterEqual(y0 - (c.CHL_Y_ROW0 + (c.CHL_ROWS - 1) * c.CHL_Y_ROW_STEP + 23), 10)
        self.assertGreaterEqual(c.CH_Y_LINES[2] - (y0 + h0), 20)
        # the values between them: three lines, all eight in the pause page's order, the top speed behind the last
        for lang in TEXTS:
            texts = dict(text_overrides(lang, "1.14", lines_only=True))
            args = (2, 25, 100, 200, 300, 400, 500, 600, 700)
            one = lambda text: (text % args).replace("<br>", " ").rstrip(",/<>acels").replace(",</scale>", "")
            self.assertEqual(texts[c.TXT_CH_VALUES].count("<br>"), 2, lang)
            self.assertNotIn("<br>", texts[c.TXT_CH_TOP], lang)
            self.assertEqual(one(texts[c.TXT_CH_VALUES]), one(texts[c.TXT_PAUSE_VALUES]), lang)

    def test_tab_next(self):
        from mhk2patch import consts as c
        # "Weiter" of each tab of "Erweitert" is right in front of its explanation (tab_nav)
        self.assertEqual(tuple(c.TAB_NEXT), tuple(c.TAB_ITEM0))
        self.assertEqual(c.TAB_NEXT, {c.PAGE_ERW: c.ERW_ITEM_BACK, c.PAGE_OPP: c.OPP_ITEM_CHARS + 1,
                                      c.PAGE_ITEMS: c.ITEMS_ITEM_LIST + 1, c.PAGE_RESET: len(c.TRACK_ROWS)})

    def test_list_layout(self):
        from mhk2patch.consts import (CH_Y_TABS, CHL_LINES_DY, CHL_ROWS, CH_Y_BOTTOM, CHL_Y_COUNT, CHL_Y_ROW0,
                                      CHL_Y_ROW_STEP, CH_Y_LINES)
        # glyphs: a 0.8 tab about 22 units high, a 0.6 row or count 17; ≥ 14 units between them
        self.assertGreaterEqual(CHL_Y_ROW0 - (CH_Y_TABS + 22), 14)
        last_row = CHL_Y_ROW0 + (CHL_ROWS - 1) * CHL_Y_ROW_STEP
        self.assertGreaterEqual(CHL_Y_COUNT - (last_row + 17), 0)
        self.assertGreaterEqual(CH_Y_LINES[0] + CHL_LINES_DY - (CHL_Y_COUNT + 17), 5)
        self.assertGreaterEqual(CH_Y_BOTTOM - (CH_Y_LINES[-1] + CHL_LINES_DY + 28), 10)   # the best-time line
