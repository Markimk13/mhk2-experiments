"""The number of laps of a championship race (ROW_LAPS, payload/laps.py) and the gaps between the groups of the tabs."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

from mhk2patch import consts as K, model
from mhk2patch.payload import build_payload
from mhk2patch.texts import TEXTS, text_overrides

BASE = 0x008D6000


def slots(times, n):
    """The three lap slots and the lap counter of a kart after `times` of a race of n laps (lap_store)."""
    laps, out = 3 - n, [0.0] * 3
    for t in times:
        out[max(laps, 0)] = t + (out[0] if 3 - n < laps <= 0 else 0.0)
        laps += 1
    return laps, out


class Laps(unittest.TestCase):
    def test_row(self):
        self.assertEqual(K.LAPS_ROW, (1, 5, 1, 3))
        self.assertEqual(K.TRACK_ROWS, (K.ROW_LAPS, K.ROW_TRACK_GRAV, K.ROW_FALL, K.ROW_BORDER, K.ROW_KEY))
        self.assertIn((K.PAGE_RESET, K.ROW_LAPS, K.ROW_KEY + 1), K.SUB_PAGES)
        self.assertEqual(K.row_offset(K.ROW_LAPS), 0x2D8C)
        self.assertEqual(K.TXT_INFO[K.ROW_LAPS - 1], K.TXT_LAPS_INFO)
        self.assertEqual(K.hot_values(K.ROW_LAPS), (1, 2, 3, 4, 5))
        code, _, labels = build_payload(BASE, (1.5, 1.6), (1.5, 2.0), version="1.14")
        at = labels["tune_rows"] - BASE + 8 * (K.ROW_LAPS - 1)
        self.assertEqual(code[at:at + 8], struct.pack("<4h", *K.LAPS_ROW))

    def test_gravity_row(self):
        self.assertEqual(K.TRACK_GRAV_ROW, (0, 300, 25, 0))
        self.assertEqual((K.row_offset(K.ROW_TRACK_GRAV), K.TRACK_GRAV_MARK), (0x2C08, 0x2C0C))      # in the save files of the players
        self.assertEqual(K.TXT_INFO[K.ROW_TRACK_GRAV - 1], K.TXT_GRAV_INFO)
        self.assertEqual(len(K.TRACK_DEFAULTS), len(K.TRACK_ROWS))
        code, _, labels = build_payload(BASE, (1.5, 1.6), (1.5, 2.0), version="1.14")
        at = labels["tune_rows"] - BASE + 8 * (K.ROW_TRACK_GRAV - 1)
        self.assertEqual(code[at:at + 8], struct.pack("<4h", *K.TRACK_GRAV_ROW))
        for lang, std, half, short in (("de", "Schwerkraft: Standard", "Schwerkraft: 50 %", "Schwerkraft 50 %"), ("en", "Gravity: default", "Gravity: 50 %", "gravity 50 %")):
            t = dict(text_overrides(lang))
            self.assertEqual((t[K.TXT_GRAV_ROW_STD], t[K.TXT_GRAV_ROW] % 50, t[K.TXT_ERW_V_GRAV] % 50), (std, half, short))

    def test_gravity(self):
        for mode in (0, 1, 2, 3, 4, 5):
            champ = mode in (1, 3)
            self.assertEqual(model.world_gravity(mode, 4, 50), 50 if champ else 100)
            self.assertEqual(model.world_gravity(mode, 5, 50, 250), 50 if champ else 250)       # Jupiter
            self.assertEqual(model.world_gravity(mode, 5, 0, 250), 250)
            self.assertEqual(model.world_gravity(mode, 5, 100, 250), 100 if champ else 250)     # 100 % is not "Standard"
            self.assertEqual(model.world_gravity(mode, 4, 0), 100)
        for broken in (-25, 301, 0x7FFFFFFF):
            self.assertEqual(model.world_gravity(1, 4, broken), 100)
        self.assertEqual(model.world_gravity(1, 5, 50, 250, opened=False), 250)
        self.assertEqual(model.world_gravity(1, 4, 50, marked=False), 100)
        self.assertTrue(model.opp_custom(gravity=100))
        self.assertFalse(model.opp_custom(gravity=0))

    def test_custom(self):
        for n in range(1, 6):
            self.assertEqual(model.opp_custom(laps=n), n != 3)
        self.assertTrue(model.ach_hundred(4, 1, 50, 100))
        self.assertFalse(model.ach_hundred(4, 1, 50, 100, laps=2))

    def test_texts(self):
        for lang, name, short, lap in (("de", "Runden", "Runden 5", "Runde"), ("en", "Laps", "laps 5", "Lap")):
            t = dict(text_overrides(lang))
            self.assertEqual((t[K.TXT_LAPS_ROW] % 5, t[K.TXT_ERW_V_LAPS] % 5), (name + ": 5", short))
            self.assertEqual([t.get(K.TXT_HUD_LAPS + n, "") % 1 if n != 3 else None for n in range(1, 6)],
                             ["<scale 0.75>%s 1/%d</scale>" % (lap, n) if n != 3 else None for n in range(1, 6)])
            self.assertNotIn(K.TXT_HUD_LAPS + 3, t)                 # three laps: the game's own text 100

    def test_achievements_from_one_lap(self):
        """Perfektes Rennen and Geschenkesammler count with any number of laps, Aufholjagd needs two, Erzfeind three (user 2026-12-26: with
        one lap, one hit would do)."""
        for lang, two, three in (("de", "ab zwei Runden", "ab drei Runden"), ("en", "two or more laps", "three or more laps")):
            ach = TEXTS[lang]["ach"]
            for key in ("perfect", "boxes"):
                self.assertNotRegex(ach[key][1], "Runden|laps")
            self.assertIn(two, ach["comeback"][1])
            self.assertIn(three, ach["lapshit"][1])

    def test_result_lines(self):
        # the lines of the overlay keep their distance and end above the winner's line (355) and "rs_line"
        for n, step in ((1, 40), (2, 40), (4, 32), (5, 28)):
            self.assertEqual(step, K.LAPS_Y_STEP if n < 3 else K.LAPS_Y_STEP - 4 + 4 * (3 - n))
            self.assertLessEqual(K.LAPS_Y0 + n * step + 25, 355)

    def test_slots(self):
        for n in range(1, 6):
            laps, s = slots([10.0 + k for k in range(n)], n)
            self.assertEqual((laps, sum(s)), (3, sum(10.0 + k for k in range(n))))
            self.assertEqual(s[2], 9.0 + n)                         # the last lap always ends in the last slot

    def test_finish_times(self):
        # a kart at a steady pace behind the last player gets its own time, in a race of any length
        for n in range(1, 6):
            for pace in (52.0, 60.0, 75.0, 95.0):
                T = 50.0 * n
                done = T / pace
                laps, s = slots([pace] * int(done), n)
                t = model.finish_times([(3, float(n), slots([50.0] * n, n)[1]), (laps, done, s)], n)[1]
                want = pace * n if done >= 1 else T + (n - done) * T        # (less than a lap: T per lap)
                self.assertAlmostEqual(sum(t), want, 3, (n, pace))


if __name__ == "__main__":
    unittest.main()
