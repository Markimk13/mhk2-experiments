"""The challenge draw's Python mirror: the 800000 six-digit seeds, the daily challenge, the draws of a snapshot."""
import collections
import functools
import json
import math
import os
import random
import re
import struct
import unittest
from unittest import mock

import helpers
from mhk2patch import model
from mhk2patch.consts import (CH_CHANCE_CAP, CH_CHAR_OUT, CH_DAY_PRESETS, CH_DRAW_VERSION, CH_FLAT_MARGIN, CH_FLAT_START, CH_LENGTHS, CH_LEN_TAB, CH_LEVELS, CH_PAIR_OUT,
                              CH_PATHS, CH_SEED_COUNT,
                              CH_SEED_FIRST, CH_SET_COUNT, CH_STARTS, CH_N_PRESETS, CH_PACE_OWN, CH_PACE_PRESET, CH_PACE_ROAD_SETS, CH_PRESET_OUT,
                              CH_PRESETS, CH_PRESET_MIX, CH_PRESET_OUT, CH_SETS_V1, CH_SHORT, CH_SHORT_ADD, CH_SHORT_M, CH_SHORT_MUL, LV_MONTH_BIT, TUNE_PRESETS, WK_BYTES, WK_HEAD,
                              WK_SHORT, WK_SLOTS)

DAY0 = 155492                       # 2026-09-21

# slow, and the same on every call
model.challenge_sets = functools.lru_cache(None)(model.challenge_sets)
model.challenge_pace_cum = functools.lru_cache(None)(model.challenge_pace_cum)
model.challenge_pace_rows = functools.lru_cache(None)(model.challenge_pace_rows)


class Draws(unittest.TestCase):
    """The snapshot (draw_snapshot.py fixture writes it) shows a change of the draw by accident. Version 1 was changed in
    place for the six-digit seeds and the free choice of preset and driver (1.14). Once others play it, a change needs a new draw version."""

    def test_draws_match_snapshot(self):
        with open(os.path.join(helpers.FIXTURES, "challenge_draws_v1.json"), encoding="utf-8") as f:
            snap = json.load(f)
        self.assertGreaterEqual(len(snap["draws"]), 200)
        for key, want in snap["draws"].items():
            seed, day, preset = (int(x) for x in key.split("/"))
            track, start, share, char, values = model.challenge_draw(seed, day, preset)
            if model.challenge_short(seed) is not None:         # a short stretch since then: only the length is another one
                self.assertLess(share, CH_LEN_TAB[track][0], seed)
                share = want[2]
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
            short = {j: (j * CH_SHORT_MUL + CH_SHORT_ADD) % CH_LENGTHS for j in range(CH_LENGTHS)}
            row = sorted((m, shares[j] * path) for j, m in short.items() if m < CH_SHORT)
            self.assertEqual(len(row), 38)                       # 15.2 % of the seeds
            self.assertAlmostEqual(row[0][1], CH_SHORT_M[track], 1)
            self.assertTrue(all(5 < b[1] - a[1] < 15 for a, b in zip(row, row[1:])) or track == 4, track)
            self.assertEqual(len({round(x, 1) for _, x in row}), 38, track)
            metres = [round(shares[j] * path) if short[j] >= CH_SHORT else round((lo + j * step) * path) for lo, step in [CH_LEN_TAB[track]] for j in range(CH_LENGTHS)]
            self.assertEqual(metres, sorted(set(metres)), track)
            self.assertLess(row[-1][1], metres[0] - 2, track)    # every length another one: a seed is still a stretch of its own
            steps = [b - a for a, b in zip(metres, metres[1:])]
            self.assertLessEqual(max(steps) - min(steps), 1, track)
            ends[track] = (metres[0], metres[-1])
        self.assertEqual(ends, {0: (889, 1555), 1: (720, 1259), 2: (1000, 1600), 3: (1000, 1600), 4: (504, 882),
                                5: (1000, 1600), 6: (1000, 1600), 7: (974, 1600)})

    def test_short_levels(self):
        """The levels on a short stretch: 7 of the 48, in five of the six groups. A seed keeps its version, a short one has the new one."""
        hit = [k for k, (seed, _) in enumerate(CH_LEVELS) if model.challenge_short(seed) is not None]
        self.assertEqual(hit, [6, 10, 15, 22, 25, 40, 45])
        self.assertEqual({k // 8 for k in hit}, {0, 1, 2, 3, 5})
        for k, (seed, _) in enumerate(CH_LEVELS):
            self.assertEqual(model.challenge_seed_version(seed), 2 if k in hit else 1)

    def test_short_gold(self):
        """Gold of a short stretch takes 5 seconds or about that with every preset, and more than a full-throttle run."""
        rnd, least = random.Random(5), {}
        seeds = [s for s in (rnd.randrange(CH_SEED_FIRST, CH_SEED_FIRST + CH_SEED_COUNT) for _ in range(9000)) if model.challenge_short(s) is not None]
        for seed in seeds:
            for preset in range(CH_N_PRESETS):
                gold = model.challenge_medals(seed, 0, preset)[0]
                if gold:
                    least[preset] = min(gold, least.get(preset, 99))
        self.assertGreater(min(least.values()), 4.7, least)

    def test_short_start(self):
        """The start loss of a short stretch is never less than that of the others, and a normal stretch does not see it."""
        from mhk2patch.consts import CH_PACE_LOSS, CH_PACE_PRESET_LOSS, CH_PACE_SHORT_LOSS
        table = CH_PACE_LOSS + CH_PACE_PRESET_LOSS
        self.assertTrue(all(a >= b for a, b in zip(CH_PACE_SHORT_LOSS, table)))
        self.assertGreater(CH_PACE_SHORT_LOSS[CH_SET_COUNT + 10], table[CH_SET_COUNT + 10] + 0.5)          # Schwergewicht
        for share, step in ((CH_LEN_TAB[2][0], 0), (CH_LEN_TAB[2][0] * 0.999, 1)):
            now = model.challenge_ref(2, 0.485, share, None, CH_SET_COUNT + 10)
            with mock.patch.object(model, "CH_PACE_SHORT_LOSS", table):
                self.assertEqual(now > model.challenge_ref(2, 0.485, share, None, CH_SET_COUNT + 10), bool(step))

    def test_week_file_short(self):
        """A time of the longer stretch that a day had before 1.14-pre471 does not count any more; the other days keep theirs."""
        days = range(155492, 155492 + WK_SLOTS)
        data = model.challenge_week_file({d: 20.0 for d in days})
        self.assertEqual(set(model.challenge_week_times(data)), set(days))
        old = bytearray(data)
        for k in range(WK_SLOTS):                                # as a build before it wrote it
            at = WK_HEAD + 8 * k
            struct.pack_into("<I", old, at, struct.unpack_from("<I", old, at)[0] & ~WK_SHORT)
        struct.pack_into("<I", old, WK_BYTES - 4, model.challenge_week_sum(bytes(old)))
        short = {d for d in days if model.challenge_short(model.challenge_daily_seed(d)) is not None}
        self.assertTrue(short)
        self.assertEqual(set(model.challenge_week_times(bytes(old))), set(days) - short)

    def test_neighbours_differ(self):
        near = 0
        for seed in range(341000, 343000):
            (_, k0, j0), (_, k1, j1) = model.challenge_stretch(seed), model.challenge_stretch(seed + 1)
            near += min((k1 - k0) % 400, (k0 - k1) % 400) < 20 and abs(j1 - j0) < 13
        self.assertLess(near, 2000 * 0.02)                       # independent draws: about 1 %

    def test_draw_skips_bad_pairs(self):
        for day in range(DAY0, DAY0 + 8000):
            track = model.challenge_stretch(model.challenge_daily_seed(day))[0]
            char, col = model.challenge_day_tuning(day, track)
            out = CH_PRESET_OUT[track] >> col - CH_SET_COUNT if col >= CH_SET_COUNT else CH_PAIR_OUT[track] >> col
            self.assertFalse(out & 1, day)
            self.assertFalse(CH_CHAR_OUT[track] >> char & 1, day)
            self.assertGreater(model.challenge_medals(model.challenge_daily_seed(day), day)[0], 0, day)

    def test_random_draw_is_the_players_choice(self):
        """The seed fixes the stretch only: the same with every preset and driver."""
        stretch = model.challenge_draw(341720)[:3]
        for preset in CH_PRESETS:
            values = TUNE_PRESETS[preset][1]
            for char in range(7):
                self.assertEqual(model.challenge_draw(341720, 0, preset, char), stretch + (char, values))
        # Maximale Energie and the 64 Mixes too
        for preset, values in ((CH_N_PRESETS, TUNE_PRESETS[CH_N_PRESETS][1]), *((CH_PRESET_MIX + k, v) for k, v in enumerate(CH_SETS_V1))):
            self.assertEqual(model.challenge_draw(341720, 0, preset, 3), stretch + (3, values))

    def test_medals_in_order(self):
        for day in range(DAY0, DAY0 + 200):
            seed = model.challenge_daily_seed(day)
            gold, silver, bronze = model.challenge_medals(seed, day)
            self.assertLess(0, gold)
            self.assertLessEqual(gold, silver)
            self.assertLessEqual(silver, bronze)

    def test_medals_of_the_drivers(self):
        """The factors of the drivers count only in a daily challenge, and give none less time than the computer karts' races did (user, 2026-12-30)."""
        measured = (0.988, 0.992, 1.011, 1.003, 0.983, 1.012, 1.011)
        self.assertTrue(all(new >= old for new, old in zip(model.CH_PACE_CHAR, measured)))
        ref = [model.challenge_ref(0, 0.1, 0.5, char, 0) for char in (0, 5)]
        self.assertAlmostEqual(ref[1] / ref[0], 1.050 / 0.988, 3)
        self.assertAlmostEqual(model.challenge_ref(0, 0.1, 0.5, None, 0) * 0.988, ref[0], 3)

    def test_medals_of_a_preset(self):
        """A lap time in CH_PACE_PRESET is all that a preset's medals need; the player's driver does not count."""
        laps = tuple(tuple(50.0 if (t, k) == (2, 5) else 0.0 for k in CH_PRESETS) for t in range(8))
        with mock.patch.object(model, "CH_PACE_PRESET", laps), mock.patch.object(model, "CH_PACE_OWN", {}):
            gold, silver, bronze = model.challenge_medals(341720, 0, 5)
            self.assertTrue(0 < gold < silver < bronze < 100)
            self.assertEqual(model.challenge_medals(341720, 0, 6), (0, 0, 0))
            self.assertEqual(model.challenge_medals(441720, 0, 5), (0, 0, 0))

    def test_medals_of_a_mix(self):
        """Those of its tuning set in a daily challenge on the same stretch; Maximale Energie has none."""
        for t in range(8):
            seed = (t + 1) * 100000 + 41720
            for k in range(CH_SET_COUNT):
                medals = model.challenge_medals(seed, 0, CH_PRESET_MIX + k)
                self.assertTrue(0 < medals[0] < medals[1] < medals[2], (seed, k))
            self.assertEqual(model.challenge_medals(seed, 0, CH_N_PRESETS), (0, 0, 0))

    def test_medals_of_every_pair(self):
        """Medals with every preset on every track. The user's best runs of 2026-12-26 with the two least sure pairs win gold."""
        self.assertTrue(all(laps[k] for laps in CH_PACE_PRESET for k in CH_PRESETS))
        for t in range(8):
            for k in CH_PRESETS:
                gold, silver, bronze = model.challenge_medals((t + 1) * 100000 + 41720, 0, k)
                self.assertTrue(5 < gold < silver < bronze < 200, (t, k))
        for (seed, preset), best in {(512345, 10): 10.82, (620370, 8): 21.71}.items():
            self.assertGreater(model.challenge_medals(seed, 0, preset)[0], best)
            self.assertTrue(CH_PRESET_OUT[seed // 100000 - 1] >> preset & 1)

    def test_ice_passage(self):
        """Mondfahrt on Winter: a stretch through the narrow ice passage has 1.41 s more than the track's shape gives, the others nothing."""
        self.assertAlmostEqual(model.challenge_medals(211155, 0, 16)[0], 27.25, 2)         # 25.98 without it
        col, lap = CH_SET_COUNT + 16, CH_PACE_PRESET[1][16]
        plain = lambda *args: model.challenge_ref(1, *args, None, col)
        with mock.patch.object(model, "CH_PACE_OWN", {}), mock.patch.object(model, "challenge_pace_laps", lambda t: (lap,) * (col + 1)), \
                mock.patch.object(model, "challenge_pace_cum", lambda cum=model.challenge_pace_cum(): cum), \
                mock.patch.object(model, "challenge_pace_rows", lambda: [[t] * (col + 1) for t in range(8)]):
            old = [plain(*args) for args in ((0.25, 0.6), (0.95, 0.5))]
        self.assertAlmostEqual(plain(0.25, 0.6), old[0], 2)
        self.assertAlmostEqual(plain(0.95, 0.5), old[1] + 1.41, 2)

    def test_gold_in_reach(self):
        """The average speed that gold needs against the top speed on the flat. Downhill and through the inside of the bends
        the computer karts themselves drove whole stretches at up to 1.22 (300 cc, Moorhuhn X) and 1.33 times it (Federleicht,
        Burg) in the measuring races, so a few golds may be above 1; without CH_PACE_REACH 17 % of these are above 1.05."""
        ratios = []
        for t in range(8):
            for k in CH_PRESETS:
                values = TUNE_PRESETS[k][1]
                top = sum(model.top_kmh(values, c) for c in range(7)) / 7
                for r in range(0, 100000, 4999):
                    seed = (t + 1) * 100000 + r
                    gold = model.challenge_medals(seed, 0, k)[0]
                    if gold:
                        ratios.append(model.challenge_draw(seed, 0, k)[2] * CH_PATHS[t] / gold * 3.6 / top)
        self.assertLess(max(ratios), 1.25)
        self.assertLess(sum(x > 1.05 for x in ratios) / len(ratios), 0.1)

    def test_flat_limit(self):
        """No gold is faster than CH_FLAT_MARGIN times a full-throttle run of the driver with one Turbodose: random challenges with every
        preset that its top speed on the flat describes. On the others the computer karts drive faster than it, and their pace counts."""
        tops = [model.top_speed(TUNE_PRESETS[k][1]) for k in CH_PRESETS]
        light = {k for k in CH_PRESETS if model.challenge_flat(CH_SET_COUNT + k)[0] * 0.9 / CH_FLAT_MARGIN * tops[k] < 0.999}
        self.assertEqual({TUNE_PRESETS[k][0] for k in light},
                         {"50 cc", "100 cc", "Rallye", "Federgewicht", "Federleicht", "300 cc", "Schnecke", "Wahnsinn",
                          "Jupiter"})
        for t in range(8):
            for k in CH_PRESETS:
                for r in range(0, 100000, 4999):
                    _, _, share = model.challenge_draw((t + 1) * 100000 + r, 0, k)[:3]
                    gold = model.challenge_medals((t + 1) * 100000 + r, 0, k)[0]
                    if gold and k not in light:
                        run = share * CH_PATHS[t] / tops[k] + CH_FLAT_START[CH_SET_COUNT + k]
                        self.assertGreater(gold, CH_FLAT_MARGIN * run - 0.01, (t, k, r))
        self.assertAlmostEqual(model.challenge_medals(810866, 0, 2)[0], 29.66, 2)          # level 2: 28.63 without the limit

    def test_flat_limit_of_the_driver(self):
        """With 150 cc at full throttle the Kroet needs longer than the Moorhuhn, in a daily challenge only."""
        col, args = CH_SET_COUNT + 2, (7, 0.2, 0.6)
        times = [model.challenge_ref(*args, char, col) for char in range(7)]
        self.assertEqual(max(times), times[5])
        self.assertGreater(times[5], 1.08 * times[0])
        for col in range(CH_SET_COUNT + CH_N_PRESETS):
            pace = [model.challenge_flat(col, char)[0] for char in range(7)]
            self.assertEqual(min(pace), pace[0])

    def test_pace_rows(self):
        """The row of ch_cum_tab: the track's own for most sets and presets, a row of its own per pair of CH_PACE_OWN."""
        rows, cum = model.challenge_pace_rows(), model.challenge_pace_cum()
        self.assertEqual(len(cum), 8 + len(CH_PACE_OWN))
        self.assertTrue(all(c[0] == 0 and c[-1] == 1 and list(c) == sorted(c) for c in cum))
        own = [rows[t][CH_SET_COUNT + k] for t, k in CH_PACE_OWN]
        self.assertEqual(own, list(range(8, len(cum))))
        self.assertEqual(sum(row != t for t in range(8) for row in rows[t]), len(own))

    def test_pace_road(self):
        """Ägypten: whoever has too little grip for the line into the cave (geo_driver.asm, RT_GRIP) has the pace of the road."""
        slippery = lambda v: v[2] * v[7] < 7500
        self.assertEqual([s for s, v in enumerate(model.challenge_sets()) if slippery(v)], list(CH_PACE_ROAD_SETS))
        for k in range(CH_N_PRESETS):
            if slippery(TUNE_PRESETS[k][1]):
                self.assertGreater(CH_PACE_OWN[3, k][12], 300)                      # the box at the cave: no gain there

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
        draws = [model.challenge_day_tuning(d, model.challenge_daily_seed(d) // 100000 - 1) for d in range(DAY0, DAY0 + 2800)]
        self.assertGreater(min(sum(char == c for char, _ in draws) for c in range(7)), 320)      # 400 each on average
        self.assertLess(sum(a[0] == b[0] for a, b in zip(draws, draws[1:])), 480)                # 400 on average
        kind = [col >= CH_SET_COUNT for _, col in draws]
        self.assertTrue(all(a != b for a, b in zip(kind[DAY0 % 2::2], kind[DAY0 % 2 + 1::2])))   # one of two days a preset
        self.assertTrue(600 < sum(kind[::2]) < 800)                                             # ... not always the same one
        self.assertEqual(len({col for _, col in draws if col < CH_SET_COUNT}), 63)              # all sets but 13, which is out on every track
        self.assertEqual({col - CH_SET_COUNT for _, col in draws if col >= CH_SET_COUNT}, set(CH_DAY_PRESETS))

    def test_daily_presets(self):
        self.assertEqual({TUNE_PRESETS[k][0] for k in range(len(TUNE_PRESETS)) if k not in CH_DAY_PRESETS},
                         {"50 cc", "100 cc", "Federgewicht", "Schnecke", "Maximale Energie"})

    def test_presets_of_the_challenges(self):
        """Levels, days, offers: all but Maximale Energie (user, 2026-12-24), the first ones of the tuning class's list: the numbers are stored."""
        self.assertEqual([TUNE_PRESETS[k][0] for k in range(len(TUNE_PRESETS)) if k not in CH_PRESETS], ["Maximale Energie"])
        self.assertEqual((CH_PRESETS, CH_N_PRESETS), (tuple(range(19)), 19))
        self.assertTrue(set(CH_DAY_PRESETS) <= set(CH_PRESETS))


class RandomOffers(unittest.TestCase):
    """The three presets that Zufall offers and its Mix: drawn anew with each stretch, with the chance that the player sets."""
    N = 24000

    def draws(self, chance, track=None):
        return [model.challenge_roll_offers(k % 8 if track is None else track, chance, model.challenge_mix(k + 1)) for k in range(self.N)]

    def test_shares(self):
        """Only as many places as can be a Mix are drawn, each with the chance; each of the three positions as often."""
        for chance, cap in enumerate((0, 1, 2, 3, 3)):
            self.assertEqual(CH_CHANCE_CAP[chance], cap)
            mixes = [[k >= CH_PRESET_MIX for k in offers] for offers in self.draws(chance)]
            count = collections.Counter(map(sum, mixes))
            p = chance / 4
            for k in range(4):
                self.assertAlmostEqual(count[k] / self.N, math.comb(cap, k) * p ** k * (1 - p) ** (cap - k), delta=0.012, msg="%d %% %d" % (25 * chance, k))
            for n in range(3):
                self.assertAlmostEqual(sum(m[n] for m in mixes) / self.N, cap * p / 3, delta=0.012, msg="%d %% place %d" % (25 * chance, n))

    def test_rules(self):
        """Three different ones, none that is out on the track."""
        for chance in range(5):
            for k, offers in enumerate(self.draws(chance)):
                self.assertEqual(len(set(offers)), 3)
                for preset in offers:
                    mix = preset >= CH_PRESET_MIX
                    self.assertTrue(mix or preset in CH_PRESETS)
                    self.assertFalse((CH_PAIR_OUT if mix else CH_PRESET_OUT)[k % 8] >> (preset - CH_PRESET_MIX if mix else preset) & 1)

    def test_every_preset_as_often(self):
        for track in range(8):
            count = collections.Counter(k for row in self.draws(1, track) for k in row if k < CH_PRESET_MIX)
            self.assertEqual(set(count), {k for k in CH_PRESETS if not CH_PRESET_OUT[track] >> k & 1}, track)
            self.assertLess(max(count.values()), 1.15 * min(count.values()), track)
            count = collections.Counter(k for row in self.draws(4, track) for k in row)
            self.assertEqual(set(count), {CH_PRESET_MIX + k for k in range(CH_SET_COUNT) if not CH_PAIR_OUT[track] >> k & 1}, track)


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


class Week(unittest.TestCase):
    """The tab "Täglich": the week of a day, which days can be driven, the sum, the file, "Eine Woche"."""

    def test_week(self):
        import datetime
        day0 = datetime.date(1601, 1, 1)
        for date in (datetime.date(2026, 12, 28), datetime.date(2026, 12, 31), datetime.date(2027, 1, 3), datetime.date(2028, 2, 29)):
            monday = day0 + datetime.timedelta(model.challenge_week((date - day0).days))
            self.assertEqual((monday.weekday(), (date - monday).days), (0, date.weekday()))

    def test_open(self):
        monday = model.challenge_week(DAY0)
        for today in range(monday, monday + 7):
            self.assertEqual([d for d in range(monday - 9, monday + 16) if model.challenge_week_open(d, today)], list(range(monday, today + 1)))
        self.assertFalse(model.challenge_week_open(monday + 6, monday + 7))            # the week is over
        self.assertFalse(model.challenge_week_open(monday + 1, monday))                # the clock was set back

    def test_total(self):
        self.assertEqual(model.challenge_week_total([]), (0, 0))
        self.assertEqual(model.challenge_week_total([18.75, 61.5, 9.25]), (3, 1875 + 6150 + 925))

    def test_file(self):
        times = {DAY0 + k: 10.5 + k for k in range(14)}
        data = model.challenge_week_file(times, DAY0)
        self.assertEqual((len(data), model.challenge_week_times(data)), (WK_BYTES, times))
        for bad in (b"", data[:-1], data[:40], bytes(WK_BYTES), *(data[:k] + bytes([data[k] ^ 1]) + data[k + 1:] for k in range(WK_BYTES))):
            self.assertEqual(model.challenge_week_times(bad), {})

    def test_achievement(self):
        """Drives on some days of three weeks, each on its day: 7 only at the end of a week that has all of them."""
        monday = model.challenge_week(DAY0)
        for gaps, want in ((set(), {6, 13, 20}), ({0}, {13, 20}), ({3}, {13, 20}), ({7}, {6, 20}), ({6, 13}, {20}), ({2, 9, 16}, set())):
            streak, last, done = 0, 0, set()
            for k in range(21):
                if k not in gaps:
                    streak, last = streak + 1 if last == monday + k - 1 else 1, monday + k
                    whole = not any(g in gaps for g in range(k - k % 7, k))
                    self.assertEqual(model.challenge_week_days(streak, last, last), k % 7 + 1 if whole else 0, (gaps, k))
                    if model.challenge_week_days(streak, last, last) == 7:
                        done.add(k)
            self.assertEqual(done, want, gaps)
        # shown on a later day: yesterday's still counts, a new week and a gap begin at 0; a clock set back shows nothing
        self.assertEqual([model.challenge_week_days(3, monday + 2, monday + k) for k in (1, 2, 3, 4, 7)], [0, 3, 3, 0, 0])
        self.assertEqual(model.challenge_week_days(7, monday + 6, monday + 7), 0)


LEVELS_CRC = 0xE7408505                    # zlib.crc32(repr(CH_LEVELS).encode()): change it together with the table
MONTHS_CRC = 0xDF9451E6                    # ... of the stretches of 2026-12 to 2028-11: they are the same for everybody, so never change them


class Levels(unittest.TestCase):
    """The tab "Level": the 48 levels (consts/levels.py), the 24 levels of a month, their times in the file, which levels are open."""

    def test_table(self):
        from mhk2patch.consts import CH_LEVEL_KEYS, CH_LEVELS
        self.assertEqual(len(CH_LEVELS), 48)
        self.assertEqual(len(set(CH_LEVELS)), 48, "a line twice")
        self.assertEqual(len({seed for seed, _ in CH_LEVELS}), 48, "a stretch twice")
        never = {"50 cc", "100 cc", "Schnecke", "Federgewicht", "Maximale Energie"}
        for k, ((seed, name), (_, preset)) in enumerate(zip(CH_LEVELS, CH_LEVEL_KEYS)):
            line = "level %d: %d, %s" % (k + 1, seed, name)
            self.assertTrue(CH_SEED_FIRST <= seed < CH_SEED_FIRST + CH_SEED_COUNT, line)
            self.assertEqual(TUNE_PRESETS[preset][0], name, line)
            self.assertIn(preset, CH_PRESETS, line)
            self.assertNotIn(name, never, line)
            self.assertFalse(CH_PRESET_OUT[seed // 100000 - 1] >> preset & 1, line + ": the times of this preset on this track are not sure")
            gold, silver, bronze = model.challenge_medals(seed, 0, preset)
            self.assertTrue(0 < gold < silver < bronze, line)

    def test_table_packs(self):
        """Six packs of 8: every track once, in the order of the game; at least four presets in each (the first pack is for beginners), and
        the karts get faster from pack to pack (Glatteis, slow and hard, left out)."""
        from mhk2patch.consts import CH_LEVEL_KEYS, CH_LEVELS
        self.assertEqual([k + 1 for k, (seed, _) in enumerate(CH_LEVELS) if seed // 100000 != k % 8 + 1], [], "levels on another track than their place in the pack")
        packs = [CH_LEVELS[k:k + 8] for k in range(0, 48, 8)]
        self.assertTrue(all(len({name for _, name in p}) >= 4 for p in packs), [len({name for _, name in p}) for p in packs])
        self.assertGreaterEqual(len({name for _, name in CH_LEVELS}), 12)
        self.assertFalse({441033, 306290} & {seed for seed, _ in CH_LEVELS}, "a level that was taken out")
        tops = []
        for k in range(0, 48, 8):
            of = [sum(model.top_kmh(TUNE_PRESETS[p][1], ch) for ch in range(7)) / 7 for _, p in CH_LEVEL_KEYS[k:k + 8] if TUNE_PRESETS[p][0] != "Glatteis"]
            tops.append(sum(of) / len(of))
        self.assertEqual(tops, sorted(tops))

    def test_table_unchanged(self):
        import zlib
        from mhk2patch.consts import CH_LEVELS
        got = zlib.crc32(repr(CH_LEVELS).encode())
        self.assertEqual(got, LEVELS_CRC, "the levels have changed: if you meant it, set LEVELS_CRC = 0x%08X" % got)

    def test_months(self):
        """Months of 100 years: 24 different stretches in packs of 8 with the tracks in the order of the game, none of the month before again.
        Their presets: at most twice each, never twice in a row, never twice on a track, all with medals."""
        last = set()
        for month in range(2026 * 12, 2126 * 12):
            seeds = [model.challenge_month_seed(month, k) for k in range(24)]
            tracks = [s // 100000 for s in seeds]
            self.assertEqual(len(set(seeds)), 24, month)
            self.assertTrue(all(CH_SEED_FIRST <= s < CH_SEED_FIRST + CH_SEED_COUNT for s in seeds), month)
            self.assertEqual(tracks, list(range(1, 9)) * 3, month)
            self.assertFalse(last & set(seeds), month)
            last = set(seeds)
            presets = model.challenge_month_presets(month)
            self.assertEqual(len(presets), 24)
            self.assertTrue(all(model.challenge_medals(s, 0, p)[0] > 0 for s, p in zip(seeds, presets)), month)
            if month >= 2027 * 12:
                self.assertLessEqual(max(map(presets.count, presets)), 2, month)
                self.assertTrue(all(a != b for a, b in zip(presets, presets[1:])), month)
                self.assertEqual(len(set(zip(tracks, presets))), 24, month)
                self.assertFalse(any(CH_PRESET_OUT[t - 1] >> p & 1 for t, p in zip(tracks, presets)), month)

    def test_month_of_a_day(self):
        import datetime
        first = datetime.date(1601, 1, 1)
        for day in range(DAY0, DAY0 + 1500):
            d = first + datetime.timedelta(day)
            self.assertEqual(model.challenge_month(day), d.year * 12 + d.month - 1)
        dec, jan = ((datetime.date(*x) - first).days for x in ((2026, 12, 31), (2027, 1, 1)))
        self.assertEqual(jan, dec + 1)
        self.assertEqual(model.challenge_month(jan), model.challenge_month(dec) + 1)
        self.assertGreater(2026 * 12 * 32, DAY0 + 100000)            # no stretch of a month is a day's challenge (test_daily)

    def test_months_unchanged(self):
        import zlib
        raw = [(model.challenge_month_seed(m, k), model.challenge_month_presets(m)[k]) for m in range(2026 * 12 + 11, 2028 * 12 + 11) for k in range(24)]
        self.assertEqual(zlib.crc32(repr(raw).encode()), MONTHS_CRC, "the levels of the months have changed")

    def test_month_file(self):
        """The numbers of the phantom files: two months in a row never share one, all fit "month-%02d-%d". A new time takes the entry with
        its number only, so this month and the one before keep theirs, also over the year's end, a skipped month and a clock set back."""
        import random
        slots = lambda m: {model.challenge_month_slot(m, k) for k in range(24)}
        for m in range(2026 * 12, 2028 * 12):
            self.assertEqual((len(slots(m)), slots(m) & slots(m + 1), slots(m) | slots(m + 1)), (24, set(), set(range(0, 144, 3))))
        rnd, dec = random.Random(3), 2026 * 12 + 11
        # the file of 1.14-pre266: a level, 90 entries of December with another bit
        rows = [(0, 110478, 3, 0)] + [(0x80000000 | dec, 100000 + n, 3, n) for n in range(90)]
        months = [dec, dec, dec + 1, dec + 2, dec + 4, dec + 4, dec + 3, dec + 5, dec + 6]       # skipped one, then back one, then on
        want = {}
        for now in months:
            for _ in range(60):
                m, k = now - rnd.randrange(2), rnd.randrange(24)
                seed = model.challenge_month_seed(m, k)
                row = (LV_MONTH_BIT | m, seed, model.challenge_month_presets(m)[k], model.challenge_month_slot(m, k))
                at = model.challenge_month_entry(rows, m, k)
                if at is None:
                    rows.append(row)
                else:
                    gone = rows[at]
                    self.assertTrue(gone == row or gone[0] != LV_MONTH_BIT | now and gone[0] != LV_MONTH_BIT | now - 1, gone)
                    rows[at] = row
                want = {key: r for key, r in want.items() if r[3] != row[3]}
                want[row[:3]] = row
            for r in want.values():
                self.assertIn(r, rows)
            new = [r[3] for r in rows if r[0] >= LV_MONTH_BIT]
            self.assertEqual(len(new), len(set(new)))
            self.assertLessEqual(len(rows), 1 + 90 + 48)
            self.assertEqual(rows[0], (0, 110478, 3, 0))

    def test_all_levels(self):
        """All 96 in one row (package 7 draws from them): the levels, this month, the month before; what an id stands for, its name."""
        from mhk2patch import consts as c
        from mhk2patch.texts import level_name
        jan = 2027 * 12
        ids = [model.challenge_level_id(n, jan) for n in range(1, c.LV_ALL + 1)]
        self.assertEqual((c.LV_ALL, len(set(ids))), (96, 96))
        self.assertEqual((ids[0], ids[47], ids[48], ids[71], ids[72], ids[95]), (1, 48, jan << 8 | 1, jan << 8 | 24, jan - 1 << 8 | 1, jan - 1 << 8 | 24))
        of = [model.challenge_level_of(i) for i in ids]
        self.assertEqual([seed // 100000 for seed, _ in of], list(range(1, 9)) * 12)
        self.assertTrue(all(model.challenge_medals(seed, 0, preset)[0] > 0 for seed, preset in of))
        self.assertEqual([level_name("de", ids[k]) for k in (6, 54, 78)], ["Level 1.7", "Monat 1/2027, Level 1.7", "Monat 12/2026, Level 1.7"])
        self.assertEqual([level_name("en", ids[k]) for k in (6, 78)], ["Level 1.7", "Month 12/2026, level 1.7"])

    def test_level_names(self):
        """A level is named by its group and its track in it, 1.1 to 6.8, of a month 1.1 to 3.8: the first and the last of each group."""
        from mhk2patch import consts as c
        from mhk2patch.texts import TEXTS, level_name
        for group in range(1, c.LV_LEVELS // c.CHL_ROWS + 1):
            for n, track in ((group * 8 - 7, 1), (group * 8, 8)):
                self.assertEqual(c.challenge_level_number(n), (group, track))
                self.assertEqual(level_name("de", n), "Level %d.%d" % (group, track))
                if n <= c.LV_MONTHLY:
                    self.assertEqual(level_name("de", (2026 * 12 + 11) << 8 | n), "Monat 12/2026, Level %d.%d" % (group, track))
        self.assertEqual([c.challenge_level_number(n) for n in range(1, 49)], [(g, t) for g in range(1, 7) for t in range(1, 9)])
        self.assertEqual((c.LV_LEVELS % c.CHL_ROWS, c.LV_MONTHLY % c.CHL_ROWS), (0, 0))         # (the pager says 8 for the last one of every group)
        for lang, t in TEXTS.items():
            self.assertEqual(t["lv_pager_levels"].count("%d"), 4, lang)
            self.assertTrue(all("%d.%d" in text for text in (t["lv_name"], t["lv_name_month"], t["lv_why"], t["ch_r_won"][1])), lang)

    def test_open(self):
        opened = model.challenge_levels_open
        self.assertEqual(opened([0] * 5), [True, False, False, False, False])
        self.assertEqual(opened([1, 0, 0]), [True, True, False])
        self.assertEqual(opened([0, 0, 3, 0, 0]), [True, False, True, True, False])      # moved lines: a medal keeps its level open
        self.assertEqual(opened([0] * 3, True), [True] * 3)

    def test_layout(self):
        from mhk2patch import consts as c
        self.assertEqual(c.CHL_ITEM_TAB0 + c.CH_TABS, c.CHL_ITEM_DRIVER)
        self.assertEqual((c.LV_ITEM_LIST, c.LV_ITEM_PAGER), (c.CHL_ITEM_DRIVER + 1, c.CHL_ITEM_DRIVER + 2))
        self.assertLess(max(p for _, p in c.CH_LEVEL_KEYS), 1 << 32 - c.LV_KEY_SHIFT)
        self.assertLess(c.CH_SEED_FIRST + c.CH_SEED_COUNT, 1 << c.LV_KEY_SHIFT)


class TwoPlayers(unittest.TestCase):
    """Two players (#45): the round's points, its place in the save, its page, the picker on Rennmodus."""

    def test_cents(self):
        cents = model.two_player_cents
        self.assertEqual([cents(t) for t in (0.0, 0.5, 31.25, 31.259, 59.999, 90.0, 639.99)], [0, 50, 3125, 3125, 5999, 9000, 63999])
        self.assertEqual(sorted(map(cents, (12.0, 12.3, 12.34, 61.7))), [1200, 1230, 1234, 6170])

    def test_round(self):
        from mhk2patch.consts import TP_NOBODY, TP_P1, TP_P2, TP_TIE
        play = model.two_player_round
        self.assertEqual(play(30.5, 31.5), (TP_P1, (1, 0)))
        self.assertEqual(play(31.5, 30.5), (TP_P2, (0, 1)))
        self.assertEqual(play(30.501, 30.507), (TP_TIE, (0, 0)))          # the same hundredth on the page
        self.assertEqual(play(30.501, 0), (TP_P1, (1, 0)))
        self.assertEqual(play(0, 89.0), (TP_P2, (0, 1)))
        self.assertEqual(play(0, 0), (TP_NOBODY, (0, 0)))

    def test_finish(self):
        end = model.two_player_finish
        # the first player: applause for the first time and a new best one of this turn; nothing ends the turn
        self.assertEqual([end(t, own, 0, False) for t, own in ((30.5, 0), (30.5, 31.0), (31.0, 30.5), (30.507, 30.509))], [(True, False), (True, False), (False, False), (False, False)])
        # the second: only the other one's time counts, and beating it ends the round
        self.assertEqual([end(t, own, other, True) for t, own, other in ((30.5, 0, 31.0), (31.5, 32.0, 31.0), (31.501, 0, 31.509), (50.0, 0, 0))],
                         [(True, True), (False, False), (False, False), (True, True)])
        # it ends exactly when the second player wins the round
        for a, b in ((30.5, 30.4), (30.5, 30.5), (30.509, 30.501), (30.5, 30.6), (0, 45.0)):
            self.assertEqual(end(b, 0, a, True)[1], model.two_player_round(a, b)[1] == (0, 1), (a, b))

    def test_open_round(self):
        """The file of the open round: a game that ends at any moment neither loses a turn nor books a round twice."""
        from mhk2patch import consts as c
        self.assertEqual((len(c.TPR_FIELDS), c.TPR_WAITS, c.TPR_TURN), (13, 0, 1))
        base = dict(zip(c.TPR_FIELDS, (c.TPR_MAGIC, c.CH_DRAW_VERSION, c.TPR_TURN, 3, 2, 1, c.TP_FIRST, 341720, 7, 0, 0, 0, 0)))
        opens = lambda points=(3, 2), start=1, **change: model.two_player_reopen({**base, **change}, points, start)
        self.assertEqual(model.two_player_reopen(None, (0, 0), 0), "new")                                 # an old save
        self.assertEqual(opens(), "second")                                                               # closed in the first turn
        self.assertEqual(opens(state=c.TPR_WAITS, phase=c.TP_SECOND), "second")                           # ... between the turns
        self.assertEqual(opens(phase=c.TP_SECOND), "result")                                              # ... in the second one
        self.assertEqual([opens(state=c.TPR_NONE), opens(seed=0), opens(magic=0), opens(version=0)], ["new"] * 4)
        # closed behind the decision: settings.dat has the points of before (booked now) or those of behind it (never again)
        for first, second in ((30.5, 31.5), (31.5, 30.5), (30.5, 30.5), (0, 40.0), (0, 0)):
            won = model.two_player_round(first, second)[1]
            after = (3 + won[0], 2 + won[1]), 0
            self.assertEqual(opens(phase=c.TP_SECOND), "result")
            self.assertEqual(opens(*after, phase=c.TP_SECOND), "new", (first, second))

    def test_giving_up(self):
        """No turn is taken back: nothing says that a round does not count, and the way out of the race is "Fertig"."""
        from mhk2patch import consts as c
        from mhk2patch.texts import text_overrides
        for lang, giveup, done, again in (("de", "Aufgeben", "Fertig", "Rennen wiederholen"), ("en", "Give up", "Done", "Repeat Race")):
            texts = dict(text_overrides(lang, "1.14"))
            self.assertEqual((texts[c.TXT_TP_GIVEUP], texts[c.TXT_TP_END]), (giveup, done))
            # the button behind the finish line looks like a selected one, both texts alike
            self.assertEqual(texts[c.TXT_RACE_AGAIN].replace(again, done), texts[c.TXT_RACE_DONE])
            self.assertEqual(texts[c.TXT_RACE_DONE].count("%s"), 2)
            self.assertFalse(any("abgebrochen und" in t or "Runde abbrechen" in t or "Cancel round" in t for t in texts.values()))

    def test_button_wait(self):
        """The button behind the finish line: not in the first half second (the key of the items presses it too), then for most of the wait."""
        from mhk2patch import consts as c
        self.assertEqual((c.RACE_FINISH_TIME, c.RACE_PRESS_GUARD), (4.0, 0.5))

    def test_button_pair(self):
        """"Rennen wiederholen" and "Nächstes Level" behind the finish line: the same words as elsewhere, orange with its marks when selected, else white."""
        from mhk2patch import consts as c
        from mhk2patch.texts import text_overrides
        for lang, again in (("de", "Rennen wiederholen"), ("en", "Repeat Race")):
            texts = dict(text_overrides(lang, "1.14"))
            for (on, off), words in zip(c.TXT_RACE_PAIR, (again, texts[c.TXT_CH_NEXT])):
                self.assertEqual(texts[on], "<scale 0.8><color 255 170 0 255>%%s%s%%s</color></scale>" % words)
                self.assertEqual(texts[off], "<scale 0.8>%s</scale>" % words)
            self.assertEqual([texts[n] for n in c.TXT_RACE_OFF], ["<scale 0.8><color %s>%s</color></scale>" % (c.BUTTON_GREY, w) for w in (again, texts[c.TXT_CH_NEXT])])
            # on Täglich the same buttons say "Nächster Tag"
            day = texts[c.TXT_CH_NEXT + c.TXT_CH_NEXT_DAY]
            self.assertEqual(day, {"de": "Nächster Tag", "en": "Next day"}[lang])
            for n in (c.TXT_CH_NEXT_LOCKED, *c.TXT_RACE_PAIR[1], c.TXT_RACE_OFF[1]):
                self.assertEqual(texts[n + c.TXT_CH_NEXT_DAY], texts[n].replace(texts[c.TXT_CH_NEXT], day))
            # what grey_item writes is a grey button for sel_fix (GREY_TAG)
            self.assertEqual(texts[c.TXT_GREY] % "Neustart", "<color %s>Neustart</color>" % c.BUTTON_GREY)
        self.assertEqual(len({n for pair in c.TXT_RACE_PAIR for n in pair}), 4)

    def test_layout(self):
        from mhk2patch import consts as c
        # the save: behind CH_MODE, inside the highscore row of the daily best time
        self.assertGreaterEqual(c.TP_SAVE, c.CH_MODE + 4)
        self.assertEqual((c.CH_MIX_SAVE, c.TP_SET), (c.TP_PICKS + 8, c.TP_PICKS + 12))
        self.assertLessEqual(c.TP_SET + 4, c.DAILY_ENTRY + 0xB4)
        self.assertEqual((c.TP_ITEM_RULES, c.TP_ITEM_OFFER0), tuple(c.CHL_ITEM_DRIVER + n for n in (1, 2)))
        # "Regeln": the rows in the order of ch_row_input's numbers
        self.assertEqual([c.TR_ITEM_MODE - c.CH_ROW_MODE + row for row in (c.CH_ROW_MODE, c.CH_ROW_CHANCE, c.CH_ROW_TRAPS)], [c.TR_ITEM_MODE, c.TR_ITEM_CHANCE, c.TR_ITEM_TRAPS])
        # both pages have room between their lines
        for ys in ((c.CH_Y_HEAD, c.TP_Y_POINTS, c.TP_Y_STATUS, *c.TP_Y_TIMES, c.TP_Y_BUTTON, c.TP_Y_RULES, c.CH_Y_BOTTOM), (*c.TR_Y_ROWS, c.TR_Y_RESET, c.TR_Y_INFO, c.TR_Y_FIXED, c.MENU_Y_BACK)):
            self.assertTrue(all(b - a >= 28 for a, b in zip(ys, ys[1:])), ys)
        # "Regeln" above its line as "Erweitert" above its lines, clear of the times
        self.assertEqual(c.TP_Y_RULES - c.TP_Y_BUTTON, c.CHAMP_Y_ERW_LINE - c.CHAMP_Y_ERW)
        self.assertGreaterEqual(c.TP_Y_BUTTON + 8 - (c.TP_Y_TIMES[1] + 24), 20)
        # the points stand on one line with the names, larger than them
        from mhk2patch.texts import text_overrides
        for lang in ("de", "en"):
            points = dict(text_overrides(lang, "1.14"))[c.TXT_TP_POINTS]
            self.assertTrue(points.startswith("<valign center>"))
            names, numbers = (float(points.split("<scale ")[k].split(">")[0]) for k in (1, 2))
            self.assertGreater(numbers, names)
        # the result has the top speeds of both drivers when they differ
        for lang in ("de", "en"):
            texts = dict(text_overrides(lang, "1.14"))
            self.assertEqual(texts[c.TXT_CH_TOP_TWO].replace("%d / %d", "%d"), texts[c.TXT_CH_TOP])
        # the result pages: the lines in their order, also with three times, above the line of values
        ys = (c.CH_R_Y_HEAD, c.CH_R_Y_LEFT, *(c.CH_R_Y_ROWS + k * c.CH_R_STEP for k in range(3)), c.CH_R_Y_ROWS + 3 * c.CH_R_STEP + c.CH_R_GAP, c.RS_Y_CH, 440)
        self.assertTrue(all(b - a >= 28 for a, b in zip(ys, ys[1:])))
        self.assertEqual(c.CH_R_X_NAME, -c.CH_R_X_TIME)

    def test_settings(self):
        from mhk2patch import consts as c
        pack = lambda offers, chance, traps, magic=c.TP_SET_MAGIC: offers << c.TP_SET_MODE | chance << c.TP_SET_CHANCE | traps << c.TP_SET_TRAPS | magic << 24
        for offers in (0, 1):
            for chance in range(c.CH_CHANCES):
                for traps in (0, 1):
                    self.assertEqual(model.two_player_settings(pack(offers, chance, traps)), (offers, chance, traps))
        default = (False, c.CH_CHANCE_DEFAULT, False)                       # all presets, 25 %, no traps
        for bad in (0, pack(0, 1, 0), pack(2, 1, 0), pack(1, c.CH_CHANCES, 1), pack(1, 0, 2), pack(1, 2, 1, 0x54), 0xFFFFFFFF, 0x52540001):
            self.assertEqual(model.two_player_settings(bad), default, hex(bad))

    def test_mode_page(self):
        from mhk2patch import consts as c
        # "Zurück" and its line follow the options as the first option follows its line; the game's 10 between them
        self.assertEqual(c.MODE_Y_BACK - c.MODE_Y_LINE_BACK, 10)
        glyphs = lambda y: y + 22                          # the middle of a row's letters; a line's is at y + 4
        self.assertEqual(c.MODE_Y_LINE_BACK + 4 - glyphs(c.MODE_Y[-1]), glyphs(c.MODE_Y[0]) - (205 + 4))

    def test_texts(self):
        from mhk2patch import consts as c
        from mhk2patch.texts import TEXTS, text_overrides
        for lang, t in TEXTS.items():
            texts = dict(text_overrides(lang, "1.14"))
            # the tabs: the open one as the game's headings, the other one grey
            for k, name in enumerate(t["mode_players"]):
                self.assertEqual(texts[c.TXT_MODE_PLAYERS + k], "<marker> <font 30px_redoutline>%s</font> <marker>" % name)
                self.assertEqual(texts[c.TXT_MODE_PLAYERS_OFF + k], "<marker> <color %s>%s</color> <marker>" % (c.CH_TAB_GREY, name))
            # the time to beat top right: the other player's name, not "Bestzeit"
            for k in (0, 1):
                self.assertIn(t["tp_player"] % (k + 1), texts[c.TXT_TP_HUD_BEAT + k])
            self.assertEqual(texts[c.TXT_TP_HUD_LEFT] % (1, 5), "1:05")
            # the mode goes by its button's name everywhere: the page is titled like it, the pause page says so
            self.assertEqual(texts[c.TXT_TP_NAME], t["ch_mode"])
            self.assertNotIn("Zu zweit", "".join(texts.values()))
            # the longest name of a level fits into the lines that have it (km_lvname, km_chintxt)
            self.assertLess(max(len(name) for n, name in texts.items() if n in (c.TXT_CH_RANDOM_NAME, c.TXT_TP_NAME)), 64)
            # "Fallen": off, on, as a row and grey as a label
            for k, name in enumerate((t["off"], t["on"])):
                self.assertIn(name, texts[c.TXT_TRAP_ROW + k])
                self.assertIn("%s %s</color>" % (t["trap_row"], name), texts[c.TXT_TRAP_LABEL + k])
            # the line about the rules: all presets, three offers with the chance of a Mix, each without and with traps
            lines = [texts[c.TXT_TP_SUM + k] for k in range(4)]
            self.assertEqual([line.count("%d") for line in lines], [0, 0, 1, 1])
            self.assertEqual(len(set(lines)), 4)
            self.assertIn("25 %", lines[3] % 25)
            self.assertEqual([texts[c.TXT_TRAPS_SET + k].count("%d") for k in (0, 1)], [1, 1])

    def test_race_mode_page(self):
        from mhk2patch import consts as c
        # the game's items and its input's numbers: 1, 2 one player, 3 its second label, 4, 5 two players, 6 Zurück, 7..9 the lines
        items = sorted(sum(c.MODE_ITEMS, ()) + (c.MODE_ITEM_PLAYERS, c.MODE_ITEM_CH, 6))
        self.assertEqual(items, list(range(7)))
        self.assertIn(c.MODE_ITEM_LINE, (7, 8, 9))
        ys = (160, 205) + c.MODE_Y + (510,)                    # the picker, the line below it, the line above Zurück
        self.assertTrue(all(b - a >= 20 for a, b in zip(ys, ys[1:])), ys)


class TwoPlayersInput(unittest.TestCase):
    """The page is built again with the item in eax selected: a call right before that may not leave its own value there."""

    def test_selection_after_calls(self):
        import inspect
        import re
        from mhk2patch.payload import challenge_two_page
        source = inspect.getsource(challenge_two_page.emit_two_input)
        ways = re.findall(r"([^;\"]+); jmp tp_update_(?:show|to)\b", source)
        self.assertGreaterEqual(len(ways), 5)
        for before in ways:
            self.assertRegex(before.strip(), r"^(tp_\w+:$|mov eax,|cmp eax,|call tp_below$|call tp_first$)")


class Tabs(unittest.TestCase):
    """The tab row of the challenge pages (1.14): Level | Täglich | Zufall | Gespeicherte."""

    def test_texts(self):
        from mhk2patch.consts import CH_TAB_FONT, CH_TAB_GREY, CH_TABS, TXT_CH_TAB, TXT_CH_TAB_ON
        from mhk2patch.texts import TEXTS, text_overrides
        self.assertEqual(TXT_CH_TAB_ON, TXT_CH_TAB + CH_TABS)          # ch_tabs adds CH_TABS for the active one
        for lang, t in TEXTS.items():
            texts = dict(text_overrides(lang, "1.14"))
            for k, name in enumerate(("lv_tab", "ch_daily", "ch_random", "ch_list")):
                for base, look in ((TXT_CH_TAB, "<color %s>" % CH_TAB_GREY), (TXT_CH_TAB_ON, "<font %s>" % CH_TAB_FONT)):
                    text = texts[base + k]
                    self.assertIn(t[name], text, lang)
                    self.assertIn(look + t[name], text, lang)
                    self.assertEqual(text.count("<marker>"), 2, lang)   # scaled: the » « need the tags

    def test_items(self):
        from mhk2patch.consts import (CH_ITEM_DAILY, CH_ITEM_LEVEL, CH_ITEM_LIST, CH_ITEM_RANDOM, CH_TAB_DAILY, CH_TAB_LEVEL,
                                      CH_TAB_LIST, CH_TAB_RANDOM, CH_TABS, CHL_ITEM_BACK, CHL_ITEM_TAB0)
        # page 22h: the tabs are items 0..3 in the order of the row (ch_tab_go, tab_side)
        self.assertEqual((CH_ITEM_LEVEL, CH_ITEM_DAILY, CH_ITEM_RANDOM, CH_ITEM_LIST), (CH_TAB_LEVEL, CH_TAB_DAILY, CH_TAB_RANDOM, CH_TAB_LIST))
        self.assertEqual((CH_TAB_LEVEL, CH_TAB_DAILY, CH_TAB_RANDOM, CH_TAB_LIST, CH_TABS), (0, 1, 2, 3, 4))
        # page 23h: behind "Zurück"; the input compares with 8-bit immediates
        self.assertEqual(CHL_ITEM_TAB0, CHL_ITEM_BACK + 1)
        self.assertLess(CHL_ITEM_TAB0 + CH_TABS, 0x80)

    def test_rows(self):
        from mhk2patch import consts as c
        # the rows of the preset and the driver: behind the buttons and tabs, so that no other item moves
        self.assertEqual((c.CH_ITEM_ROW0, c.CHL_ITEM_DRIVER), (c.CH_ITEM_BACK + 1, c.CHL_ITEM_TAB0 + c.CH_TABS))
        # Zufall: the row of the choice above them
        self.assertEqual(c.CH_ITEM_MODE, c.CH_ITEM_ROW0 + c.CH_ROWS)
        self.assertEqual((c.CH_ITEM_CHANCE, c.CH_ITEM_OFFER0), (c.CH_ITEM_MODE + 1, c.CH_ITEM_MODE + 2))
        # ... and the chance of a Mix behind the round of two players, with a marker that no old file has
        self.assertGreaterEqual(c.CH_MIX_SAVE, c.TP_PICKS + 8)
        self.assertGreater(c.CH_MIX_MAGIC << 16, 0xFFFF)
        # the mode lies behind the choice, a value of its own that no old file has
        self.assertEqual(c.CH_MODE, c.CH_PICK + 4)
        self.assertGreater(c.CH_MODE_OFFERS, 0xFFFF)
        # what an entry keeps in one dword: driver, draw version, preset + 1
        self.assertLess(len(c.TUNE_PRESETS) + 1, 256)
        self.assertEqual((c.CHL_VER_SHIFT, c.CHL_PRESET_SHIFT), (8, 16))
        # the choice lies in the highscore row of the daily best time, behind its 12 bytes
        self.assertTrue(12 <= c.CH_PICK - c.DAILY_ENTRY <= 0xB0)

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
            self.assertFalse({"Spielen", "Play"} & set(dict(text_overrides(lang, "1.14")).values()), lang)

    def test_runtime_fields_apart(self):
        """The fields of the challenge block, the stats' among them: no two at one address, CH_MEDALS its three floats alone."""
        from mhk2patch import consts as c
        block = {}
        for name, v in vars(c).items():
            if name.isupper() and isinstance(v, int) and c.CH_DATA < v < c.CH_DATA + 0x100:
                block.setdefault(v, []).append(name)
        self.assertEqual({hex(v): n for v, n in block.items() if len(n) > 1}, {})
        self.assertIn(c.CH_PRESET, block)
        self.assertIn(c.RT_N_HIT, block)
        self.assertFalse(set(range(c.CH_MEDALS + 1, c.CH_MEDALS + 12)) & set(block))

    def test_pictures(self):
        from mhk2patch import consts as c
        from mhk2patch.texts import TEXTS, text_overrides
        (x0, y0, w0, h0), (x1, y1, w1, h1) = c.CH_PICS                 # the track left, the driver right, as far from the middle
        self.assertEqual((w0, h0), (w1, h1))
        self.assertEqual((w0, x0 + w0 + x1), (h0, 800))
        self.assertGreaterEqual(x0, 20)
        # the driver beside the preset and the values, above the head of the list and its times; the track beside the rows
        self.assertGreaterEqual(y1, c.CH_Y_PRESET)
        self.assertGreaterEqual(c.CH_Y_HEAD - (y1 + h1), 20)
        self.assertGreaterEqual(c.CHL_X_NAME - (x0 + w0), 20)
        # the seed (about 12 high, its middle 11 below its y) between the head of the list and the picture
        self.assertEqual(c.CH_X_SEED + 400, x0 + w0 / 2)
        self.assertGreaterEqual(c.CH_Y_SEED + 5, c.CH_Y_HEAD + 20)
        self.assertGreaterEqual(y0 - (c.CH_Y_SEED + 17), 3)
        # the map below the track's picture, around the same middle, above the buttons; its dot is one of the race's
        x, y, w, h = c.CH_MAP_RECT
        self.assertEqual((x + w / 2, w), (x0 + w0 / 2, h))
        self.assertGreaterEqual(y, y0 + h0 + 5)
        self.assertGreaterEqual(c.CH_Y_BOTTOM + 11 - (y + h), 16)          # (the buttons' letters begin 11 below their y)
        self.assertEqual(c.CH_MAP_DOT_UV, (0.75, 0.0, 0.25, 0.25))

    def test_values(self):
        """The lists of tuning values have only the changed ones, a line has as many as fit, the top speed follows."""
        from mhk2patch import consts as c
        from mhk2patch.model import values_list
        grey = re.compile(re.escape(c.DESC_GREY).replace("%s", "(.*)"))                      # the challenge's values are grey, as every explanation

        def body(vals, frame, lang="de"):
            text = re.sub("^<scale [0-9.]+>|</scale>$", "", values_list(vals, frame, lang))
            return grey.fullmatch(text)[1] if frame == c.VALUES_CH else text
        std = c.TUNE_PRESETS[c.TUNE_PRESET_DEFAULT][1]
        self.assertEqual(body(std, c.VALUES_CH), "Standardwerte, ")
        self.assertEqual(body(std, c.VALUES_OWN, "en"), "Default values")
        preset = dict(c.TUNE_PRESETS)
        self.assertEqual(body(preset["150 cc"], c.VALUES_OWN), "Übersetzung 1.30, Motorkraft 100 %")
        self.assertEqual(body(preset["Mondfahrt"], c.VALUES_CH, "en"), "Gravity 25 %, ")
        self.assertEqual(body(preset["Rallye"], c.VALUES_OWN),
                         "Übersetzung 1.80, Motorkraft 325 %, Haftung 50 %, Gewicht 75 %,<br>Lenkung 125 %")
        self.assertEqual(body(preset["Schwergewicht"], c.VALUES_CH),
                         "Motorkraft 250 %, Gewicht 250 %, Bremsen 250 %,<br>Anpressdruck 200 %, ")
        for lang in ("de", "en"):
            for name, vals in c.TUNE_PRESETS + tuple(("set", v) for v in c.CH_SETS_V1):
                for frame, lines in ((c.VALUES_CH, 3), (c.VALUES_OWN, 2)):
                    text = body(vals, frame, lang)
                    self.assertLess(text.count("<br>"), lines, (name, text))
                    self.assertEqual(text.count("%") + ("." in text), sum(a != b for a, b in zip(vals, std)), (name, text))

    def test_saved_order(self):
        """The picker of a saved seed: the driven presets by medal, equal ones in the usual order, then the others, a new Mix at the end."""
        from mhk2patch import consts as c
        from mhk2patch.model import challenge_saved_order as order
        named, mix = c.CH_PRESET_ORDER[:-1], c.CH_PRESET_MIX
        self.assertEqual(order({}), named)
        a, b, d, e = named[7], named[2], named[11], named[0]
        got = order({a: 1, b: 3, d: 3, mix + 5: 2, e: 0}, saved=(mix + 9, named[4]), new=mix + 60)
        self.assertEqual(got[:5], (b, d, mix + 5, a, e))
        self.assertEqual(got[5:], (*(p for p in named if p not in (a, b, d, e)), mix + 9, mix + 60))
        self.assertEqual(c.SV_RANKS, len(order({}, saved=range(mix, mix + c.CH_SET_COUNT))))

    def test_preset_order(self):
        """The row "Vorlage" goes through the named presets as the tuning page lists them: its columns, top to bottom; at its end the Mix."""
        from mhk2patch import consts as c
        order = c.CH_PRESET_ORDER[:-1]
        self.assertEqual((sorted(order), c.CH_PRESET_ORDER[-1]), (list(range(len(c.TUNE_PRESETS))), c.CH_PRESET_MIX))
        places = {p: (c_, y) for p, c_, y in c.PICK_ENTRIES}
        self.assertEqual(list(order), [p for p in c.TUNE_ORDER if p < len(c.TUNE_PRESETS)])
        columns = [places[p][0] for p in order]
        self.assertEqual(len([1 for a, b in zip(columns, columns[1:]) if a != b]), len(set(columns)) - 1)   # column by column
        for p, q in zip(order, order[1:]):
            self.assertTrue(places[p][0] != places[q][0] or places[p][1] < places[q][1], (p, q))

    def test_return(self):
        """The way out of a challenge's race names the challenges, in both languages, and is no longer than its place."""
        from mhk2patch import consts as c
        from mhk2patch.texts import TEXTS, text_overrides
        for lang in TEXTS:
            text = dict(text_overrides(lang, "1.14"))[c.TXT_CH_RETURN]
            self.assertTrue(0 < len(text) <= 20, text)

    def test_track_name(self):
        """The game's own text 401 is "Winter " with a space; each language has its own."""
        from mhk2patch import consts as c
        from mhk2patch.texts import TEXTS, text_overrides
        for lang in TEXTS:
            texts = dict(text_overrides(lang, "1.14"))
            self.assertEqual({n: t for n, t in texts.items() if c.TXT_TRACK0 <= n < c.TXT_TRACK0 + 8}, {c.TXT_TRACK0 + 1: TEXTS[lang]["winter"]}, lang)

    def test_result_next(self):
        """The result list with a button for the next one: four buttons, clear of the lines above and of the game's line at 540."""
        from mhk2patch import consts as c
        from mhk2patch.texts import TEXTS, text_overrides
        self.assertEqual((c.RESULT_ITEM_NEXT, c.RESULT_ITEM_OUT), (c.RESULT_ITEM_MENU, c.RESULT_ITEM_MENU + 2))      # (the line is between them)
        ys = c.RESULT_Y_NEXT
        self.assertGreaterEqual(min(b - a for a, b in zip(ys, ys[1:])), 40)
        self.assertGreaterEqual(c.RESULT_Y_LINE - (ys[c.RESULT_ITEM_NEXT] + 30), 20)             # (a line of text is 30 high)
        self.assertGreaterEqual(ys[0] - (c.CH_R_Y_ROWS + 3 * c.CH_R_STEP + c.CH_R_GAP + 30), 20)
        for lang, t in TEXTS.items():
            texts = dict(text_overrides(lang, "1.14"))
            # one text for a level, a stretch and a saved challenge (user 2026-12-26)
            self.assertEqual(texts[c.TXT_CH_NEXT], t["ch_next"], lang)
            self.assertIn(">%s<" % t["ch_next"], texts[c.TXT_CH_NEXT_LOCKED])
            # one player: the stars of a medal's time, in its colour, in the column behind the times
            for k, color in enumerate(c.CH_MEDAL_COLORS):
                self.assertIn("<halign left>", texts[c.TXT_CH_R_STARS + k], lang)
                self.assertIn("<color %s>" % color, texts[c.TXT_CH_R_MEDAL + k], lang)       # (the medal's name; its time is TXT_CH_R_TIME, white)
                self.assertIn("<color %s>" % color, texts[c.TXT_CH_R_STARS + k], lang)
                self.assertIn(c.medal_stars(k).strip(), texts[c.TXT_CH_R_STARS + k], lang)
            # two players: the winner's time is the other one's, green
            self.assertEqual(re.sub("</?color[^>]*>", "", texts[c.TXT_TP_TIME_WIN]), texts[c.TXT_TP_TIME], lang)
        # the pause page: the way out as far below the button as the page's other buttons stand apart
        self.assertEqual(c.PAUSE_Y_WAY - c.PAUSE_Y_NEW[-1], c.PAUSE_Y_NEW[-1] - c.PAUSE_Y_NEW[-2])

    def test_tab_next(self):
        from mhk2patch import consts as c
        # "Weiter" of each tab of "Erweitert" is right in front of its explanation (tab_nav)
        self.assertEqual(tuple(c.TAB_NEXT), tuple(c.TAB_ITEM0))
        self.assertEqual(c.TAB_NEXT, {c.PAGE_ERW: c.ERW_ITEM_BACK, c.PAGE_OPP: c.OPP_ITEM_CHARS + 1,
                                      c.PAGE_ITEMS: c.ITEMS_ITEM_LIST + 1, c.PAGE_RESET: c.RESET_ITEM_VARS + 1})

    def test_groups(self):
        """Left and right in a list: the next group of 8, the same row of it, in a shorter one its last row; two groups turn over, more stop at both ends."""
        from mhk2patch.model import challenge_group
        self.assertEqual([challenge_group(p, 48, 1) for p in (0, 7, 40, 47)], [8, 15, 40, 47])
        self.assertEqual([challenge_group(p, 48, -1) for p in (0, 7, 8, 47)], [0, 7, 0, 39])
        self.assertEqual([challenge_group(p, 9, 1) for p in (0, 5, 8)], [8, 8, 0])
        self.assertEqual([challenge_group(p, 9, -1) for p in (0, 5, 8)], [8, 8, 0])
        self.assertEqual([challenge_group(p, 19, 1) for p in (6, 10, 14, 17)], [14, 18, 18, 17])
        self.assertEqual([challenge_group(p, 8, s) for p, s in ((3, 1), (3, -1))], [3, 3])

    def test_heights(self):
        """One set of heights: no builder of a challenge page has a number of its own, the parts of the page do not touch."""
        import inspect
        from mhk2patch import consts as c
        from mhk2patch.payload import challenge_level_page, challenge_list_page, challenge_pages, challenge_two_page, question_page
        pages = {name: inspect.getsource(f) for name, f in (("Täglich, Zufall", challenge_pages.emit_pages), ("Level", challenge_level_page.emit_level_page),
                 ("Gespeicherte", challenge_list_page.emit_list_page), ("two players", challenge_two_page.emit_two_page), ("question", question_page.emit_question_page))}
        for name, code in pages.items():
            self.assertRegex(code, r'call ch_lines|a\.call\("ch_lines"\)', name)         # the seed, the values, the medals, the best time
            self.assertIn("CH_Y_PRESET", code, name)
            self.assertIn("CH_Y_DRIVER", code, name)
        for name in ("Level", "Gespeicherte"):
            self.assertRegex(pages[name], "call ch_pager|TXT_LV_PAGER_LEVELS")
            self.assertRegex(pages[name], "call ch_rows.*(?s:.*)call ch_row_cells")
        self.assertEqual({n for n in vars(c) if re.match("(LV|CHL|TP)_Y_", n)}, {"TP_Y_POINTS", "TP_Y_STATUS", "TP_Y_TIMES", "TP_Y_BUTTON", "TP_Y_RULES"})
        # glyphs: a 0.8 text about 22 units high, a 0.6 row 17, a line of the values 19 (three of them)
        ys = [c.CH_Y_TABS, c.CH_Y_PRESET, c.CH_Y_DRIVER, c.CH_Y_VALUES]
        self.assertTrue(all(b - a >= 28 for a, b in zip(ys, ys[1:])), ys)
        ys = [c.CH_Y_VALUES + 2 * 19, c.CH_Y_HEAD, *(c.CH_Y_ROW0 + k * c.CH_Y_ROW_STEP for k in range(c.CHL_ROWS)), c.CH_Y_MEDALS]
        self.assertTrue(all(b - a >= 22 for a, b in zip(ys, ys[1:])), ys)
        ys = (c.CH_Y_CHOICE, c.CH_Y_BEST, c.CH_Y_MEDALS, c.CH_Y_BOTTOM, c.CH_Y_BACK)
        self.assertTrue(all(b - a >= 28 for a, b in zip(ys, ys[1:])), ys)
        self.assertEqual(c.CONF_Y_CHL, (c.CH_Y_BOTTOM, c.CH_Y_BACK))
