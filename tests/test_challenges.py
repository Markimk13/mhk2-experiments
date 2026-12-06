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
