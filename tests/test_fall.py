"""The resets (1.14, issue #41): how long a kart waits after a fall, at the border of the track and after the reset key.
Three rows of "Gegner", where they are stored, what becomes of the old "Runterfall-Zeit", texts, hooks."""
import struct
import unittest

import helpers  # noqa: F401 (sys.path)
from mhk2patch import consts as K, model
from mhk2patch.payload import build_payload
from mhk2patch.texts import text_overrides

BASE = 0x008D6000


class Storage(unittest.TestCase):
    def test_rows(self):
        self.assertEqual(K.RESET_ROWS, (K.ROW_FALL, K.ROW_BORDER, K.ROW_KEY))
        self.assertEqual((K.ROW_LAPS, K.ROW_FALL), (K.ROW_VALUE_LAST + 1, K.ROW_VALUE_LAST + 3))
        self.assertEqual(K.ROW_ROWS, K.ROW_KEY + K.CHARS + 6)      # "Abkürzungen", "Größe", the three of "Items", "Stärke" and its "Du" behind them
        self.assertEqual(K.RESET_DEFAULTS, (-5, 0, 0))             # the game: its own time, at once, at once
        for k, row in enumerate(K.RESET_ROWS):
            lo, hi, step, std = K.RESET_TABLE[k]
            self.assertEqual((hi, step, std), (100, 5, lo))
            self.assertEqual(K.TXT_INFO[row - 1], K.TXT_RESET_INFO0 + k)
            self.assertEqual(K.row_offset(row), K.RESET_VALUES + 4 * k)

    def test_fields(self):
        end = K.LAPS_VALUE + 4
        self.assertEqual((K.RESET_VALUES, K.RESET_MARK), (K.OWN_OPP, K.OWN_OPP_MARK))
        self.assertLessEqual(end, K.RESET_MARK)
        self.assertEqual(K.RESET_MAGIC.to_bytes(4, "little"), b"RSE2")
        self.assertEqual(K.RESET_MAGIC_OLD.to_bytes(4, "little"), b"RSET")
        for lo, hi in ((K.TUNE_VALUES, K.TUNE_VALUES + 4 * K.PRESET_VALUES), (K.OWN_BASE, K.OWN_BASE + 8 * 0x20)):
            for at in (K.RESET_VALUES, end - 4, K.RESET_MARK):
                self.assertFalse(lo <= at < hi, hex(at))

    def test_convert(self):
        # "Runterfall-Zeit" of 1.14-pre134 to pre163 in % of about 1.25 s, to the nearest half second
        self.assertEqual([model.fall_convert(p) for p in (0, 25, 50, 75, 100, 125, 200, 300, 400)],
                         [0, 5, 5, 10, K.RESET_STD, 15, 25, 40, 50])
        self.assertEqual(model.fall_convert(5000), K.RESET_STD)
        for p in range(0, 401, 25):
            self.assertIn(model.fall_convert(p), range(K.RESET_STD, K.RESET_MAX + 1, K.RESET_STEP))

    def test_tuning_class_has_eight_values(self):
        self.assertEqual(K.EDIT_ROWS, K.PRESET_VALUES)
        self.assertIn((K.PAGE_KART, 1, K.PRESET_VALUES + 1), K.SUB_PAGES)
        for name, values in K.TUNE_PRESETS:
            self.assertEqual(len(values), K.PRESET_VALUES, name)


class Race(unittest.TestCase):
    def test_wait(self):
        # the drop sets the kart back after the wait, for every character
        for char in range(K.CHARS):
            length = K.HIT_ANIM_LEN[15][char]
            for wait in (0.0, 0.5, 1.0, 1.5, 3.0, 10.0):
                t, left, secs, done = 0.0, model.fall_left(wait, char), 0.0, False
                while not done:
                    t, left, done = model.hit_step(K.PU_HOLE, length, t, left, K.HOLE_ANIM_RATE / 60)
                    secs += 1 / 60
                self.assertLess(abs(secs - wait), 3.1 / 60, (char, wait))
            self.assertEqual(model.fall_left(None, char), 0)

    def test_own_settings(self):
        self.assertFalse(model.opp_custom())
        for k in range(3):
            resets = list(K.RESET_DEFAULTS)
            resets[k] = 20
            self.assertTrue(model.opp_custom(resets=resets))
            self.assertFalse(model.ach_hundred(3, 1, 50, 100, resets=resets))

    def test_payload(self):
        code, _, labels = build_payload(BASE, (1.5, 1.6), (1.5, 2.0), version="1.14")
        at = labels["opp_item_rows"] - BASE
        self.assertEqual(code[at:at + K.OPP_ROWS], bytes(K.OPP_ITEM_ROWS))
        at = labels["tune_rows"] - BASE + 8 * (K.ROW_FALL - 1)
        self.assertEqual(code[at:at + 24], b"".join(struct.pack("<4h", *row) for row in K.RESET_TABLE))
        # an X-Feld's brake would set the kart back after 1 s: a fall of another length than the game's ends it, and an
        # X-Feld that hits during such a hit or fall starts none (2026-12-21)
        for name, end, flag in (("fall_t", "border_drop", b"\xC6\x86" + K.CAR_XFIELD.to_bytes(4, "little") + b"\0"),
                                ("xfield_flag", "xfield_flag_out", bytes.fromhex(K.XFIELD_FLAG_ORIG))):
            self.assertIn(flag, code[labels[name] - BASE:labels[end] - BASE], name)


class Texts(unittest.TestCase):
    def test_texts(self):
        for lang, std, now, key in (("de", "Standard", "sofort", "Reset-Taste"), ("en", "default", "at once", "Reset key")):
            t = dict(text_overrides(lang))
            self.assertEqual([model.reset_text(t, v) for v in (-5, 0, 5, 10, 15, 100)], [std, now, "0.5 s", "1 s", "1.5 s", "10 s"])
            self.assertEqual(t[K.TXT_RESET_ROW0 + 2] % model.reset_text(t, 15), key + ": 1.5 s")
            for k in range(3):
                self.assertEqual(t[K.TXT_RESET_ROW0 + k].count(":"), 1)        # (tune_names cuts the name there)
                self.assertLess(len(t[K.TXT_RESET_ROW0 + k] % "Standard"), 0x40)


if __name__ == "__main__":
    unittest.main()
