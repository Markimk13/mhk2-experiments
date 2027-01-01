"""The keys R, Entf and C (payload/hotkeys.py): what R draws from in each row (hot_values), the columns of C, the keys, the hint's texts."""
import re
import unittest

import helpers  # noqa: F401  (puts tools/ on the path)
import mhk2patch.consts as K
from mhk2patch.texts import text_overrides


class Hotkeys(unittest.TestCase):
    def test_values_are_in_the_row(self):
        rows = [None] + list(K.TUNE_ROWS[:K.PRESET_VALUES])
        for row in range(1, K.ROW_ROWS + 1):
            values = K.hot_values(row)
            if row in (K.ROW_PERCHAR, K.ROW_ITEM_PERITEM):
                self.assertEqual(values, ())
                continue
            self.assertEqual(len(values), len(set(values)))
            self.assertGreater(len(values), 1, row)
            if row <= K.PRESET_VALUES:
                lo, hi, step, std = rows[row]
                self.assertTrue(all(lo <= v <= hi and (v - lo) % step == 0 for v in values), row)
                self.assertIn(std, values)
            col = K.item_row_col(row)
            if col is not None and row <= K.ROW_ITEM_LAST:
                lo, hi, step, std = K.item_cell_table(K.ITEM_CELLS[row - K.ROW_ITEM_CELL0])
                self.assertTrue(all(lo <= v <= hi and v % step == 0 for v in values), row)
                self.assertIn(std, values)
                self.assertLessEqual(max(values), K.ITEM_LOCKED * std if std else hi)      # (open in the walkthrough too)

    def test_the_buttons_values(self):
        # where "Zufall" of a tab draws a row, R draws from the same values
        for tab in K.ERW_DRAW_ROWS.values():
            for off, row in tab.items():
                self.assertEqual(K.hot_values(row), next(v for o, _, v in K.ERW_DRAWS if o == off))

    def test_no_extremes(self):
        self.assertEqual([(min(v), max(v)) for v in map(K.hot_values, range(1, K.PRESET_VALUES + 1))],
                         [(50, 360), (100, 350), (50, 250), (25, 250), (25, 400), (100, 200), (75, 350), (25, 300)])
        self.assertEqual((K.hot_values(K.ROW_CHAR_TEMPO)[:2], K.hot_values(K.ROW_CHAR_TEMPO)[-1]), ((K.OPP_STANDARD, 50), 200))
        for v in K.hot_values(K.ROW_CHAR_TEMPO)[1:]:
            self.assertIn(v, K.TEMPO_STEPS)

    def test_table(self):
        words = [v for values in K.HOT_LISTS for v in values]
        self.assertEqual(len(K.HOT_ROWS), K.HOT_NUM)
        for values, (first, n) in zip(K.HOT_VALUES, K.HOT_ROWS):
            self.assertEqual(tuple(words[first:first + n]), values)
        self.assertEqual(K.HOT_VALUES[K.HOT_LOOK - 1], tuple(range(9)))
        self.assertEqual(K.HOT_VALUES[K.HOT_SHARE - 1], tuple(range(5, 101, 5)))

    def test_keys(self):
        used = [vk for vk, _ in K.REP_KEYS] + list(K.TAB_KEYS.values()) + [vk for vk, _ in K.KEY_STEPS.values()]
        self.assertFalse(set(K.HOT_KEYS.values()) & set(used))
        self.assertFalse(set(K.HOT_KEYS) & (set(range(len(K.REP_KEYS))) | set(K.TAB_KEYS) | set(K.KEY_STEPS)))
        self.assertEqual((list(K.HOT_KEYS), K.HOT_RANDOM, K.HOT_STD, K.HOT_COL), ([10, 11, 13], 1, 2, 8))             # R, Entf, C
        self.assertNotIn(K.SHOT_BIT, K.HOT_KEYS)

    def test_columns(self):
        # C copies a value as it is: every row of a column takes the same ones, and the columns are those of the two tables
        rows = [list(range(first, last + 1)) for first, last in K.HOT_COLS]
        for col in rows:
            self.assertEqual(len({K.hot_values(r) for r in col}), 1, col)
            cells = {K.item_cell_table(K.ITEM_CELLS[r - K.ROW_ITEM_CELL0]) for r in col if K.ROW_ITEM_CELL0 <= r <= K.ROW_ITEM_LAST}
            self.assertLessEqual(len(cells), 1, col)
        self.assertEqual(sorted(sum(rows, [])), sorted((*K.CHARS_ITEM_ROWS, *range(K.ROW_ITEM_CELL0, K.ROW_ITEMD_END))))

    def test_hint(self):
        # each case has its text: only the keys that act, and what Entf brings back; nothing when neither does
        for lang, r, words in (("de", "R: Zufall", ("Entf: Standard", "Entf: wie Vorlage", "Entf: wie gespeichert")),
                               ("en", "R: Random", ("Del: Default", "Del: as in preset", "Del: as saved"))):
            texts = dict(text_overrides(lang))
            got = [re.sub("<[^>]*>", "", texts[K.TXT_HOT0 + k]) for k in range(8)]
            self.assertEqual(got[0::2], ["", *words])
            self.assertEqual(got[1::2], [r, *(r + ", " + w for w in words)])
            self.assertEqual(texts[K.TXT_HOT0], "")
            col = "C: für alle" if lang == "de" else "C: for all"
            self.assertEqual([re.sub("<[^>]*>", "", texts[K.TXT_HOT_COL0 + k]) for k in range(3)], [", ".join((r, w, col)) for w in words])
        self.assertEqual((K.HOT_R, sorted(K.HOT_BACK.values())), (1, [0, 2, 4, 6]))
        # between the title and the first headings or the tabs (letters of scale 0.5: about 4 to 19 below the y)
        self.assertGreaterEqual(min(K.TAB_Y, K.EDIT_Y0, K.LIST_Y_HEAD, K.VARS_Y_HEAD, K.CHARS_Y_HEAD) + 4 - (K.HOT_Y + 19), 20)


if __name__ == "__main__":
    unittest.main()
