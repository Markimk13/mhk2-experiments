"""The tuning value "Runterfall-Zeit" (1.14, issue #41): its row behind the rows of "Items", where it is stored (the
current value, the own slots, the marker that converts an old save), its texts, the edit page's ninth row and the
list of changed values."""
import unittest

import helpers  # noqa: F401 (sys.path)
from mhk2patch import model
from mhk2patch.consts import (CAR_XFIELD, CHARS, EDIT_ITEM_ROWS, EDIT_ROWS, FALL_MAGIC, FALL_MARK, FALL_ROW, FALL_STD, FALL_VALUE,
                              ITEMX_SLOTS, OWN_BASE, OWN_FALL, OWN_OPP, OWN_OPP_MARK, PAGE_KART, PRESET_VALUES,
                              ROW_EDITX0, ROW_FALL, ROW_ITEMX0, ROW_ROWS, ROW_VALUE_LAST, SUB_PAGES, TOUR_PEND,
                              TUNE_PRESETS, TUNE_VALUES, TXT_CHG_FALL, TXT_FALL_INFO, TXT_FALL_PART, TXT_FALL_ROW,
                              TXT_INFO, XFIELD_FLAG_ORIG, row_offset)
from mhk2patch.payload import build_payload
from mhk2patch.texts import text_overrides

BASE = 0x008D6000


class Storage(unittest.TestCase):
    def test_row(self):
        self.assertEqual(ROW_FALL, ROW_VALUE_LAST + 1)
        self.assertEqual(ROW_ROWS, ROW_FALL + CHARS + 1)      # "Stärke" and its "Du" behind it
        self.assertEqual(ROW_ITEMX0, ROW_ROWS + 1)
        self.assertEqual(FALL_ROW, (0, 400, 25, 100))
        self.assertEqual(FALL_ROW[3], FALL_STD)
        self.assertEqual(TXT_INFO[ROW_FALL - 1], TXT_FALL_INFO)

    def test_fields(self):
        self.assertEqual(FALL_VALUE, TOUR_PEND + 4)
        self.assertEqual(FALL_VALUE, 0x2DC8)
        self.assertEqual(row_offset(ROW_FALL), FALL_VALUE)
        # the own slots' values sit in the eight words of 1.9's unused table, the marker in its marker's place
        self.assertEqual((OWN_FALL, FALL_MARK), (OWN_OPP, OWN_OPP_MARK))
        self.assertGreaterEqual(FALL_MARK, OWN_FALL + 8 * 2)
        self.assertEqual(FALL_MAGIC.to_bytes(4, "little"), b"FALL")
        # not inside the tuning values or the own slots
        for lo, hi in ((TUNE_VALUES, TUNE_VALUES + 4 * PRESET_VALUES), (OWN_BASE, OWN_BASE + 8 * 0x20)):
            for at in (FALL_VALUE, FALL_MARK, OWN_FALL):
                self.assertFalse(lo <= at < hi, hex(at))

    def test_presets_keep_eight_values(self):
        # the built-in presets hold no fall value: they count as 100 %, so their records and phantoms stay
        for name, values in TUNE_PRESETS:
            self.assertEqual(len(values), PRESET_VALUES, name)


class EditPage(unittest.TestCase):
    def test_rows(self):
        self.assertEqual(EDIT_ROWS, PRESET_VALUES + 1)
        self.assertEqual(EDIT_ITEM_ROWS, tuple(range(1, PRESET_VALUES + 1)) + (ROW_FALL,))
        self.assertEqual(ROW_EDITX0, ROW_ITEMX0 + ITEMX_SLOTS)
        self.assertIn((PAGE_KART, ROW_EDITX0, ROW_EDITX0 + EDIT_ROWS), SUB_PAGES)

    def test_tables_in_payload(self):
        code, _, labels = build_payload(BASE, (1.5, 1.6), (1.5, 2.0), version="1.14")
        at = labels["edit_item_rows"] - BASE
        self.assertEqual(code[at:at + EDIT_ROWS], bytes(EDIT_ITEM_ROWS))
        at = labels["tune_rows"] - BASE + 8 * (ROW_FALL - 1)
        self.assertEqual(code[at:at + 8], b"".join(v.to_bytes(2, "little") for v in FALL_ROW))

    def test_brake_ends(self):
        # an X-Feld's brake would set the kart back after 1 s: a fall of another length than the game's ends it, and an
        # X-Feld that hits during such a hit or fall starts none (2026-12-21)
        code, _, labels = build_payload(BASE, (1.5, 1.6), (1.5, 2.0), version="1.14")
        for name, end, flag in (("fall_t", "border_drop", b"\xC6\x86" + CAR_XFIELD.to_bytes(4, "little") + b"\0"),
                                ("xfield_flag", "xfield_flag_out", bytes.fromhex(XFIELD_FLAG_ORIG))):
            self.assertIn(flag, code[labels[name] - BASE:labels[end] - BASE], name)


class Texts(unittest.TestCase):
    def test_texts(self):
        for lang, name in (("de", "Runterfall-Zeit"), ("en", "Fall time")):
            t = dict(text_overrides(lang, lines_only=True))
            self.assertEqual(t[TXT_FALL_ROW] % 125, name + ": 125 %")
            self.assertEqual(t[TXT_FALL_PART] % 200, ", " + name + " 200 %")
            self.assertEqual(t[TXT_CHG_FALL] % 0, name + " 0 %")
            self.assertIn("100 %", t[TXT_FALL_INFO])

    def test_changes(self):
        t = dict(text_overrides("de", lines_only=True))
        values = (155, 200, 100, 100, 100, 100, 100, 100)
        self.assertEqual(model.changes_tune(t, values), model.changes_tune(t, values, 100))
        self.assertEqual(model.changes_tune(t, values, 300)[1], ", Runterfall-Zeit 300 %")     # the strongest first
        self.assertEqual(len(model.changes_tune(t, values, 300)), len(model.changes_tune(t, values)) + 1)


if __name__ == "__main__":
    unittest.main()
