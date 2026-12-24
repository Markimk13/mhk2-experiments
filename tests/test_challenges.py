"""The challenge draw's Python mirror: the 800000 six-digit seeds, the daily challenge, the draws of a snapshot."""
import functools
import json
import os
import unittest

import helpers
from mhk2patch import model
from mhk2patch.consts import (CH_DRAW_VERSION, CH_LENGTHS, CH_PAIR_OUT, CH_PATHS, CH_SEED_COUNT, CH_SEED_FIRST,
                              CH_STARTS)

DAY0 = 155492                       # 2026-09-21

# slow, and the same on every call
model.challenge_sets = functools.lru_cache(None)(model.challenge_sets)
model.challenge_pace_cum = functools.lru_cache(None)(model.challenge_pace_cum)


class Draws(unittest.TestCase):
    """The snapshot (draw_snapshot.py fixture writes it) shows a change of the draw by accident. Version 1 was changed in
    place for the six-digit seeds (1.14). Once others play it, a change needs a new draw version."""

    def test_draws_match_snapshot(self):
        with open(os.path.join(helpers.FIXTURES, "challenge_draws_v1.json"), encoding="utf-8") as f:
            snap = json.load(f)
        self.assertGreaterEqual(len(snap["draws"]), 200)
        for key, want in snap["draws"].items():
            seed, day = (int(x) for x in key.split("/"))
            track, start, share, char, values = model.challenge_draw(seed, day)
            self.assertEqual([track, start, share, char, list(values)], want, "seed %d, day %d" % (seed, day))
            if day:
                self.assertEqual(model.challenge_daily_seed(day), seed, day)

    def test_every_seed_its_own_stretch(self):
        seen = bytearray(CH_SEED_COUNT)
        for seed in range(CH_SEED_FIRST, CH_SEED_FIRST + CH_SEED_COUNT):
            track, k, j = model.challenge_stretch(seed)
            self.assertTrue(track == seed // 100000 - 1 and 0 <= k < CH_STARTS and 0 <= j < CH_LENGTHS, seed)
            seen[(track * CH_STARTS + k) * CH_LENGTHS + j] = 1
        self.assertEqual(sum(seen), 800000)                      # each (track, start, length) once

    def test_lengths(self):
        """The metres of #44: evenly from min(1000 m, 40 %) to min(1600 m, 70 %) of the path, every step another length."""
        ends = {}
        for track, path in enumerate(CH_PATHS):
            shares = {}
            for seed in range((track + 1) * 100000, (track + 2) * 100000):
                j = model.challenge_stretch(seed)[2]
                if j not in shares:
                    shares[j] = model.challenge_draw(seed)[2]
                    if len(shares) == CH_LENGTHS:
                        break
            metres = [round(shares[j] * path) for j in range(CH_LENGTHS)]
            self.assertEqual(metres, sorted(set(metres)), track)
            steps = [b - a for a, b in zip(metres, metres[1:])]
            self.assertLessEqual(max(steps) - min(steps), 1, track)
            ends[track] = (metres[0], metres[-1])
        self.assertEqual(ends, {0: (889, 1555), 1: (720, 1259), 2: (1000, 1600), 3: (1000, 1600), 4: (504, 882),
                                5: (1000, 1600), 6: (1000, 1600), 7: (974, 1600)})

    def test_neighbours_differ(self):
        near = 0
        for seed in range(341000, 343000):
            (_, k0, j0), (_, k1, j1) = model.challenge_stretch(seed), model.challenge_stretch(seed + 1)
            near += min((k1 - k0) % 400, (k0 - k1) % 400) < 20 and abs(j1 - j0) < 13
        self.assertLess(near, 2000 * 0.02)                       # independent draws: about 1 %

    def test_draw_skips_bad_pairs(self):
        sets = model.challenge_sets()
        for seed in range(CH_SEED_FIRST, CH_SEED_FIRST + CH_SEED_COUNT, 1201):
            for day in (0, DAY0 + seed % 1000):
                track, _, _, _, values = model.challenge_draw(seed, day)
                self.assertFalse(CH_PAIR_OUT[track] >> sets.index(values) & 1, seed)

    def test_medals_in_order(self):
        for seed in range(CH_SEED_FIRST, CH_SEED_FIRST + CH_SEED_COUNT, 16001):
            gold, silver, bronze = model.challenge_medals(seed)
            self.assertLess(0, gold)
            self.assertLessEqual(gold, silver)
            self.assertLessEqual(silver, bronze)

    def test_percent(self):
        self.assertEqual([model.challenge_percent(model._f32(k / 400)) for k in (0, 1, 3, 4, 200, 399)], [0, 0, 1, 1, 50, 100])


class Seeds(unittest.TestCase):
    def test_text(self):
        self.assertEqual(model.challenge_seed_text(341720), "341 720")
        self.assertEqual(model.challenge_seed_text(500007), "500 007")
        for seed in (100000, 341720, 899999):
            for text in (model.challenge_seed_text(seed), str(seed), " %d " % seed):
                self.assertEqual(model.challenge_parse_seed(text), (CH_DRAW_VERSION, seed), text)

    def test_bad_seeds(self):
        for text in ("", " ", "0", "34172", "3417201", "0341720", "041720", "099999", "900000", "999999", "34172a", "-34172",
                     "341.720", "341-720", "4294967295", "10000341720"):
            self.assertIsNone(model.challenge_parse_seed(text), text)

    def test_random_seeds(self):
        seeds = [model.challenge_random_seed(t) for t in range(0, 4000000, 401)] + [model.challenge_random_seed(0xFFFFFFFF)]
        self.assertTrue(all(CH_SEED_FIRST <= s < CH_SEED_FIRST + CH_SEED_COUNT for s in seeds))
        tracks = [sum(s // 100000 == t for s in seeds) / len(seeds) for t in range(1, 9)]
        self.assertTrue(all(0.11 < x < 0.14 for x in tracks), tracks)

    def test_daily(self):
        """100000 days (273 years): a valid seed, none twice, another track every day, all eight tracks in each block of
        eight days."""
        seeds = [model.challenge_daily_seed(d) for d in range(DAY0, DAY0 + 100000)]
        self.assertEqual(len(set(seeds)), 100000)
        self.assertTrue(CH_SEED_FIRST <= min(seeds) and max(seeds) < CH_SEED_FIRST + CH_SEED_COUNT)
        tracks = [s // 100000 for s in seeds]
        self.assertFalse(any(a == b for a, b in zip(tracks, tracks[1:])))
        first = -DAY0 % 8
        self.assertTrue(all(len(set(tracks[k:k + 8])) == 8 for k in range(first, 99992, 8)))

    def test_daily_driver_and_set(self):
        draws = [model.challenge_draw(model.challenge_daily_seed(d), d) for d in range(DAY0, DAY0 + 1400)]
        self.assertGreater(min(sum(x[3] == c for x in draws) for c in range(7)), 140)       # 200 each on average
        self.assertEqual(len({x[4] for x in draws}), 63)        # all sets but 13, which is out on every track
        self.assertLess(sum(a[3] == b[3] for a, b in zip(draws, draws[1:])), 280)           # 200 on average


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
