"""The achievements of the settings of "Gegner" (1.14, issue #41 point 6): their conditions
(model.ach_hundred, ach_rival, ach_pros, ach_david), their bits and the reset of the old *Tempo 200 %*."""
import unittest

import helpers  # noqa: F401  (puts tools/ on the path)
from mhk2patch import model
from mhk2patch.consts import (ACH, ACH_MAGIC, ACH_MAGIC_V4, ACH_ORDER, ACH_REMAP4, ACH_TUNING, ACH_V14,
                              ACHIEVEMENTS, CHARS, DAVID_DU, DAVID_MIN, DAVID_OPP, KARTS_MAX, OPP_STANDARD,
                              PERCHAR_OFF, PERCHAR_ON, CHARS_PROS, CHARS_CHANGED, LIST_OWN0, CHAR_PRESETS, SIZE_STD,
                              char_preset_values,
                              TEMPO_MAX)
from mhk2patch.texts import TEXTS

STD = [OPP_STANDARD] * CHARS


class Hundred(unittest.TestCase):
    def test_stock(self):
        self.assertTrue(model.ach_hundred(4, 1, 50, 100))
        self.assertTrue(model.ach_hundred(4, 1, 50, 100, perchar=PERCHAR_ON, char_tempo=STD, char_on=[1] * CHARS,
                                          sizes=[SIZE_STD] * 8))

    def test_one_part_missing(self):
        self.assertFalse(model.ach_hundred(3, 1, 50, 100))          # 200 cc
        self.assertFalse(model.ach_hundred(4, 1, 49, 100))          # 48 computer karts
        self.assertFalse(model.ach_hundred(4, 2, 50, 100))          # two players
        self.assertFalse(model.ach_hundred(4, 1, 50, 97))           # one race not won
        self.assertFalse(model.ach_hundred(4, 1, 50, 100, tempo=150))
        self.assertFalse(model.ach_hundred(4, 1, 50, 100, perchar=PERCHAR_ON, char_tempo=[OPP_STANDARD] * 6 + [190]))
        self.assertFalse(model.ach_hundred(4, 1, 50, 100, perchar=PERCHAR_ON, char_on=[1] * 6 + [0]))
        self.assertFalse(model.ach_hundred(4, 1, 50, 100, perchar=PERCHAR_ON, sizes=[SIZE_STD] * 7 + [50]))

    def test_sizes_without_per_character_count_as_stock(self):
        self.assertTrue(model.ach_hundred(4, 1, 50, 100, perchar=PERCHAR_OFF, sizes=[200] * 8))


class Rival(unittest.TestCase):
    def test_rows(self):
        self.assertTrue(model.ach_rival(0, 1, 2, tempo=TEMPO_MAX, new_value=1))
        self.assertTrue(model.ach_rival(0, 2, 3, tempo=TEMPO_MAX, new_value=6))      # two players, one computer kart
        self.assertFalse(model.ach_rival(1, 1, 2, tempo=TEMPO_MAX, new_value=1))     # second
        self.assertFalse(model.ach_rival(0, 1, 3, tempo=TEMPO_MAX, new_value=6))     # two computer karts
        self.assertFalse(model.ach_rival(0, 1, 2, tempo=190, new_value=1))
        self.assertFalse(model.ach_rival(0, 1, 2, tempo=TEMPO_MAX, new_value=0))     # not improved

    def test_per_character(self):
        tempo, smart = [OPP_STANDARD] * CHARS, [0] * CHARS
        tempo[4], smart[4] = TEMPO_MAX, 1
        self.assertTrue(model.ach_rival(0, 1, 2, perchar=PERCHAR_ON, char=4, char_tempo=tempo, char_smart=smart))
        self.assertFalse(model.ach_rival(0, 1, 2, perchar=PERCHAR_ON, char=3, char_tempo=tempo, char_smart=smart))
        # the rows do not count with "Pro Fahrer" on
        self.assertFalse(model.ach_rival(0, 1, 2, tempo=TEMPO_MAX, new_value=1, perchar=PERCHAR_ON, char=3,
                                         char_tempo=tempo, char_smart=smart))
        # the preset Rival with Schneemann as the one computer kart
        v = char_preset_values(1 + [p[0] for p in CHAR_PRESETS].index("cp_rival"))
        self.assertTrue(model.ach_rival(0, 1, 2, perchar=PERCHAR_ON, char=4, char_tempo=v[:CHARS], char_smart=v[CHARS:2 * CHARS]))


class Pros(unittest.TestCase):
    def test_conditions(self):
        self.assertEqual(CHAR_PRESETS[CHARS_PROS - 1][0], "cp_pros")
        on = PERCHAR_ON
        self.assertTrue(model.ach_pros(0, 4, 1, KARTS_MAX, on, CHARS_PROS))
        self.assertFalse(model.ach_pros(0, 4, 1, KARTS_MAX - 1, on, CHARS_PROS))     # 48 computer karts
        self.assertFalse(model.ach_pros(0, 4, 2, KARTS_MAX, on, CHARS_PROS))         # two players: 48
        self.assertFalse(model.ach_pros(0, 3, 1, KARTS_MAX, on, CHARS_PROS))
        self.assertFalse(model.ach_pros(1, 4, 1, KARTS_MAX, on, CHARS_PROS))
        self.assertFalse(model.ach_pros(0, 4, 1, KARTS_MAX, on, CHARS_CHANGED))      # changed values
        self.assertFalse(model.ach_pros(0, 4, 1, KARTS_MAX, on, LIST_OWN0))          # an own preset
        self.assertFalse(model.ach_pros(0, 4, 1, KARTS_MAX, PERCHAR_OFF, CHARS_PROS))  # "Pro Fahrer" off


class David(unittest.TestCase):
    def test_conditions(self):
        self.assertTrue(model.ach_david(0, 1, [DAVID_DU] + [DAVID_OPP] * DAVID_MIN))
        self.assertTrue(model.ach_david(0, 2, [DAVID_DU, DAVID_DU] + [DAVID_OPP] * 20))
        self.assertFalse(model.ach_david(0, 1, [DAVID_DU] + [DAVID_OPP] * (DAVID_MIN - 1)))
        self.assertFalse(model.ach_david(0, 1, [DAVID_DU] + [DAVID_OPP] * 5 + [190]))
        self.assertFalse(model.ach_david(0, 1, [60] + [DAVID_OPP] * DAVID_MIN))
        self.assertFalse(model.ach_david(1, 1, [DAVID_DU] + [DAVID_OPP] * DAVID_MIN))
        self.assertFalse(model.ach_david(0, 1, [SIZE_STD] * 8))                    # sizes do not count

    def test_from_the_settings(self):
        chars = [0, 1, 2, 3, 4, 5, 6, 0]
        sizes = [model.kart_size(k, 1, chars, [DAVID_OPP] * CHARS, DAVID_DU) for k in range(8)]
        self.assertTrue(model.ach_david(0, 1, sizes))
        off = [model.kart_size(k, 1, chars, [DAVID_OPP] * CHARS, DAVID_DU, counts=False) for k in range(8)]
        self.assertFalse(model.ach_david(0, 1, off))


class Bits(unittest.TestCase):
    def test_new_ones_at_the_end(self):
        keys = [k for k, _ in ACHIEVEMENTS]
        self.assertEqual(keys[:len(ACH_V14)], [("rival200" if k == "tempo200" else k) for k in ACH_V14])
        self.assertEqual(keys[len(ACH_V14):], ["hundred49", "pros", "david"])
        self.assertEqual(ACH_ORDER[-4:], ("hundred49", "rival200", "pros", "david"))
        self.assertTrue({"hundred49", "rival200", "pros", "david"} <= set(ACH_TUNING))
        self.assertLessEqual(len(ACHIEVEMENTS), 40)                              # text ids 600..639

    def test_reset_of_tempo200(self):
        self.assertNotEqual(ACH_MAGIC, ACH_MAGIC_V4)
        self.assertEqual(ACH_REMAP4[ACH["rival200"]], 0xFF)
        for key, bit in ACH.items():
            if key in ACH_V14:
                self.assertEqual(ACH_REMAP4[bit], ACH_V14.index(key))
            elif key != "rival200":
                self.assertEqual(ACH_REMAP4[bit], 0xFF)

    def test_texts(self):
        for lang in ("de", "en"):
            for key in ("hundred49", "rival200", "pros", "david"):
                name, desc = TEXTS[lang]["ach"][key]
                self.assertTrue(name and desc and "200 %" not in name)
            self.assertNotIn("tempo200", TEXTS[lang]["ach"])


if __name__ == "__main__":
    unittest.main()
