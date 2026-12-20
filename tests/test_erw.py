"""The page "Erweitert": its layout, its texts, what stands for a whole page in its line (model.erw_parts,
erw_line)."""
import re
import unittest

import helpers  # noqa: F401 - puts tools on sys.path
import mhk2patch.consts as K
from mhk2patch.model import (changes_chars, changes_items, changes_tune, erw_line, erw_parts, erw_row, erw_width,
                             erw_wrap)
from mhk2patch.texts import text_overrides


class Erw(unittest.TestCase):
    def test_page_number_is_free(self):
        pages = {n: v for n, v in vars(K).items() if n.startswith("PAGE_") and isinstance(v, int) and v < 0x100}
        self.assertEqual([n for n, v in pages.items() if v == K.PAGE_ERW], ["PAGE_ERW"])

    def test_layout(self):
        # a button's letters begin 8 units below its y and end at 35, a small line's at 5 and 21
        for rows in (K.ERW_Y_ROWS, K.ERW_Y_ROWS_PLAIN):
            ys = rows + (K.ERW_Y_RANDOM,)
            for y, below in zip(ys, ys[1:]):
                self.assertGreaterEqual(below + 8 - (y + K.ERW_Y_LINE2 + 21), 20)
        self.assertGreaterEqual(K.ERW_Y_LINE2 - K.ERW_Y_LINE, 22)
        self.assertGreaterEqual(K.ERW_Y_STD - K.ERW_Y_RANDOM, 35)
        self.assertGreaterEqual(K.TUNE_Y_BACK - K.ERW_Y_STD, 60)
        # the championship page: the picture, the button with one to three lines of 28 units, the walkthrough's
        # goal, the game's line at 505
        bottom = K.CHAMP_PICTURE[1] + K.CHAMP_PICTURE[3]
        for more in range(3):
            up = more * K.CHAMP_Y_ERW_UP
            self.assertGreaterEqual(K.CHAMP_Y_ERW - up + 8 - bottom, 16)
            self.assertGreaterEqual(K.CHAMP_Y_GOAL + 5 - (K.CHAMP_Y_ERW_LINE - up + 28 * more + 21), 14)
        self.assertGreaterEqual(505 - (K.CHAMP_Y_GOAL + 21), 20)
        self.assertGreaterEqual(K.CHAMP_PICTURE[1] - (K.CHAMP_Y_CHAMP + 35), 8)

    def test_question_kinds(self):
        self.assertEqual(K.CONF_ERW_STD - K.CONF_ERW_RANDOM, K.ERW_ITEM_STD - K.ERW_ITEM_RANDOM)
        self.assertGreater(K.CONF_ERW_RANDOM, K.CONF_TUNE_RESET)       # the question page compares with "jae"

    def test_parts(self):
        rows, more = ["Tempo 120 %", None], ["Karts 20", None]
        self.assertEqual(erw_parts(False, 0, 10, [None] * 2, [None] * 2), [10])  # off: the chosen entry does not count
        self.assertEqual(erw_parts(False, 0, 10, rows, more), ["Tempo 120 %", "Karts 20"])     # ... the values do
        self.assertEqual(erw_parts(True, 5, 10, rows, [None] * 2), [5])        # on: its name, the hidden rows do not count
        self.assertEqual(erw_parts(True, 5, 10, rows, more), ["Karts 20", 5])  # ... behind the other settings
        self.assertEqual(erw_parts(True, 10, 10, rows, [None] * 2), [10])
        self.assertEqual(erw_parts(True, 10, 10, rows, more), ["Karts 20"])    # "Standard", but 19 computer karts
        self.assertEqual(erw_parts(True, 0, 10, rows, more), ["Karts 20", 0])        # "Geändert": own values of "Figuren"

    def test_line(self):
        t = dict(text_overrides("de", lines_only=True))
        plain = lambda *args, **kw: re.sub("</?color[^>]*>", "", erw_line(t, *args, **kw))
        many = ["Tempo 120 %", "verbessert 3", "Karts 49", "ganz hinten"]
        self.assertEqual(erw_line(t, [K.CHARS_STD], [K.ITEMS_STD]),
                         "%s Standard<br>%s Standard" % (K.TXT_GROUP % "Gegner:", K.TXT_GROUP % "Items:"))
        self.assertEqual(plain(many, [K.ITEMS_STD], items_open=False), "Gegner: " + ", ".join(many))
        self.assertEqual(plain(many, ["Spezial 50 %"], "300 cc"),
                         "Tuning: 300 cc<br>Gegner: %s<br>Items: Spezial 50 %%" % ", ".join(many))
        self.assertEqual(plain([K.CHARS_STD], [K.ITEMS_STD], "300 cc", items_open=False), "Tuning: 300 cc<br>Gegner: Standard")
        self.assertEqual(plain(["Karts 49", K.CHARS_STD - 4], [K.ITEMS_STD]), "Gegner: Karts 49, Zwerge<br>Items: Standard")

    def test_wrap(self):
        self.assertEqual(erw_wrap("x" * 72), "x" * 72)
        self.assertEqual(erw_width("<color 1 2 3 4>WMa</color>"), 5)
        text = erw_wrap("<color 1 2 3 4>" + "ab " * 30 + "</color>")
        self.assertEqual(text.count("<br>"), 1)
        self.assertEqual(erw_wrap("a" * 40 + " 200 %, " + "b" * 40), "a" * 40 + " 200 %,<br>" + "b" * 40)

    def test_changes(self):
        t = dict(text_overrides("de", lines_only=True))
        moon = dict(K.TUNE_PRESETS)["Mondfahrt"]
        self.assertEqual(changes_tune(t, moon), ["Übersetzung 1.55", "Motorkraft 200 %", "Schwerkraft 25 %"])
        chars = list(K.char_preset_values(K.CHARS_STD))
        self.assertEqual(changes_chars(t, chars), [])
        chars[K.ROW_CHAR_ON - K.ROW_CHAR_TEMPO + 6] = 0
        chars[4] = 200
        chars[-1] = 50
        self.assertEqual(changes_chars(t, chars), ["Hank aus", "Schneemann Tempo 200 %", "Dein Kart 50 % groß"])
        self.assertEqual(changes_chars(t, K.char_preset_values(4)), ["Alle Tempo 150 %", "Alle verbessert"])
        items = list(K.item_std_values())
        self.assertEqual(changes_items(t, items), [])
        self.assertIn("Alle Items Dauer 200 %", changes_items(t, K.item_preset_values(5)))
        items[K.ITEM_CELLS.index((K.ITEM_COL_DUR, 2))] = 450
        items[K.ITEM_CELLS.index((K.ITEM_COL_LIFE, 4))] = 10
        items[K.ITEM_CELLS.index((K.ITEM_COL_SHARE, 7))] = 15
        self.assertEqual(changes_items(t, items), ["Turbodose Anteil 15", "Blaulicht Dauer 4,5 s", "Wurfloch Liegezeit 10 s"])

    def test_rows_fit(self):
        # two lines of at most 82 characters (8.1 pixels each of the 688 at scale 0.55), whole entries
        for lang in ("de", "en"):
            t = dict(text_overrides(lang, lines_only=True))
            rows = [erw_row(t, t[K.TXT_ERW_TUNE_LINE] % (999, t[K.preset_text_id(n)]), changes=changes_tune(t, values))
                    for n, (_, values) in enumerate(K.TUNE_PRESETS)]
            rows.append(erw_row(t, t[K.TXT_ERW_TUNE_LINE] % (999, "W" * 15), changes=changes_tune(t, [399] * 8)))
            self.assertNotIn(t[K.TXT_CHG_MORE][:3], "".join(rows[:-1]), lang)                  # a built-in one has room
            for first, name0, n, line, value in (
                    (K.TXT_ERW_D_FIGL0, K.TXT_FIGL_NAME0, len(K.CHAR_PRESETS), K.TXT_OPP_VALUES_PRESET, t[K.TXT_KARTS_RANDOM]),
                    (K.TXT_ERW_D_ITML0, K.TXT_ITML_NAME0, len(K.ITEM_PRESETS), K.TXT_ITEMS_LINE_PRESET, "4.5 s")):
                for k in range(n):
                    self.assertNotIn("<br>", t[first + k])
                    rows.append(erw_row(t, t[line] % (value, t[name0 + k + 1]), t[first + k] % ()))
                for name in ("W" * 15, t[K.TXT_PICK_CHANGED]):
                    many = changes_chars(t, K.char_preset_values(9)) if name0 == K.TXT_FIGL_NAME0 else changes_items(t, K.item_preset_values(7))
                    rows.append(erw_row(t, t[line] % (value, name), changes=many))
                    self.assertIn(t[K.TXT_CHG_MORE][:2], rows[-1])
            for row in rows:
                self.assertLess(len(row), K.CHAMP_LINE_BUF)
                for part in row.split("<br>"):
                    self.assertLessEqual(erw_width(part), 82, (lang, row))
            for k in range(K.TXT_CHG_CHAR0, K.TXT_CHG_ITEM_DUR_ALL + 1):                       # chg_add's 40h bytes
                self.assertLess(len(t[k]) + 20, 0x40)

    def test_random_rows(self):
        # "Alles Zufall" draws each row that no preset holds from values its row has, never the switches
        offs = [off for off, _, _ in K.ERW_DRAWS]
        self.assertEqual(sorted(offs), sorted({K.KARTS_VALUE, K.STARTPOS_VALUE, K.OPP_VALUE, K.NEW_VALUE,
                                               K.ITEM_RESPAWN_VALUE, K.ITEM_SPECIAL_VALUE}))
        self.assertNotIn(K.PERCHAR_VALUE, offs)
        self.assertNotIn(K.ITEM_PERITEM_VALUE, offs)
        for off, (lo, hi, step, std), values in K.ERW_DRAWS:
            self.assertEqual(len(set(values)), len(values))
            self.assertIn(std, values)          # the game's own can come up
            self.assertLess(len(values), 0x80)  # push imm8
            for v in values:
                if off == K.OPP_VALUE:
                    self.assertIn(v, K.TEMPO_STEPS)
                else:
                    self.assertTrue(lo <= v <= hi and (v - lo) % step == 0, (off, v))
            if off == K.KARTS_VALUE:
                self.assertGreaterEqual(min(values), K.KARTS_MIN_2P)   # never "Zufall", two players fit

    def test_texts(self):
        t = dict(text_overrides("de", lines_only=True))
        self.assertEqual(t[K.TXT_ERW_TUNE_LINE] % (220, "Mondfahrt"), "ca. 220 km/h, Mondfahrt")
        for lang in ("de", "en"):                                       # text-20.csv splits at ";"
            for k, v in text_overrides(lang, lines_only=True):
                if K.TXT_ERW_BUTTON <= k <= K.TXT_CHG_ITEM_DUR_ALL:
                    self.assertNotIn(";", v, (lang, k))


if __name__ == "__main__":
    unittest.main()
