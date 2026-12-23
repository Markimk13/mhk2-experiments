"""The tables of "Figuren", "Items" and the variants (payload/grid.py): where the arrow keys lead
(model.grid_target), and the keys for more than one step."""
import unittest

import helpers  # noqa: F401 - puts tools on sys.path
from mhk2patch.consts import (CHARS, CHARS_COL_ITEMS, CHARS_ITEM_DU, CHARS_ITEM_ROWS, CHARS_ITEM_SAVE, PAGE_CHARS, CHARS_ITEM_STR_DU, CHARS_X_COLS,
                              EDIT_BUTTONS, KEY_STEPS, REP_KEYS, TUNE_ROWS)
from mhk2patch.model import grid_target, page_target

UP, DOWN, LEFT, RIGHT = range(4)


def chars_page(own):
    """(type, x, y) of the items of "Figuren": the cells column by column, the five buttons."""
    out = []
    for n in range(len(CHARS_ITEM_ROWS)):
        col = max(c for c, first in enumerate(CHARS_COL_ITEMS) if first <= n)
        out.append((3, CHARS_X_COLS[col], 160 + 30 * (n - CHARS_COL_ITEMS[col])))
    for _, place, builtin in EDIT_BUTTONS:
        place = place if own else builtin
        out.append((1,) + place if place else (0, 0.0, 510))
    return out


class Grid(unittest.TestCase):
    def walk(self, items, start, ways):
        item, x = start, items[start][1]
        for way in ways:
            item = grid_target(items, item, way, x)
            x = items[item][1] if way > 1 else x
        return item

    def test_reach(self):
        items = chars_page(False)
        # the size of "Du": three columns to the right, then seven rows down (before: 28 times down)
        self.assertEqual(self.walk(items, 0, [RIGHT] * 3 + [DOWN] * CHARS), CHARS_ITEM_DU)
        self.assertEqual(self.walk(items, 0, [LEFT] + [DOWN] * CHARS), CHARS_ITEM_STR_DU)

    def test_column_kept(self):
        items = chars_page(False)
        # "An" has no row "Du": the way down passes "Größe" of "Du", the way back up is in "An" again
        self.assertEqual(self.walk(items, CHARS - 1, [DOWN]), CHARS_ITEM_DU)
        self.assertEqual(self.walk(items, CHARS - 1, [DOWN, UP]), CHARS - 1)
        self.assertEqual(self.walk(items, CHARS - 1, [DOWN, DOWN]), CHARS_ITEM_SAVE)

    def test_down_to_back(self):
        back = CHARS_ITEM_SAVE + 4
        for own in (False, True):
            items = chars_page(own)
            for n in range(CHARS_ITEM_SAVE):
                for way in (UP, DOWN):                   # from every column the same button, never another one
                    self.assertIn(page_target(PAGE_CHARS, items, n, way), (*range(CHARS_ITEM_SAVE), back))
            for x in CHARS_X_COLS:
                self.assertEqual(page_target(PAGE_CHARS, items, CHARS_ITEM_DU, DOWN, x), back)
                self.assertLess(page_target(PAGE_CHARS, items, back, UP, x), CHARS_ITEM_SAVE)
            for way in (LEFT, RIGHT):                    # along the buttons as before
                self.assertEqual(page_target(PAGE_CHARS, items, back, way), grid_target(items, back, way))

    def test_edges(self):
        for own in (False, True):
            items = chars_page(own)
            shown = [n for n, (kind, _, _) in enumerate(items) if kind]
            for n in shown:
                for way, back in ((UP, DOWN), (LEFT, RIGHT)):
                    self.assertIn(grid_target(items, n, way), shown)
                self.assertEqual(grid_target(items, grid_target(items, n, LEFT), RIGHT), n)
            # up from the first row: the lowest line of buttons
            low = max(items[n][2] for n in shown)
            self.assertEqual(items[grid_target(items, 0, UP)][2], low)

    def test_buttons_go_that_way(self):
        # up and down lead to a button that lies there, left and right stay in the line, round its ends (user, 2026-12-22)
        items = chars_page(True)
        buttons = range(CHARS_ITEM_SAVE, CHARS_ITEM_SAVE + 5)
        for n in buttons:
            _, x, y = items[n]
            for way in (LEFT, RIGHT):
                self.assertEqual(items[grid_target(items, n, way)][2], y)
            for way, there in ((UP, lambda m: m[2] < y), (DOWN, lambda m: m[2] > y)):
                if any(there(items[k]) for k in buttons):
                    self.assertTrue(there(items[grid_target(items, n, way)]), (n, way))
        save, rename, delete, reset, back = buttons
        self.assertEqual([self.walk(items, save, [RIGHT] * k) for k in range(4)], [save, delete, back, save])
        self.assertEqual([self.walk(items, rename, [RIGHT] * k) for k in range(3)], [rename, reset, rename])
        self.assertEqual(grid_target([(1, 0.0, 526.0), (1, -150.0, 482.0)], 0, LEFT), 0)       # alone in its line: stays
        self.assertEqual(self.walk(items, CHARS_ITEM_SAVE, [DOWN]), CHARS_ITEM_SAVE + 1)

    def test_buttons_of_a_built_in_preset(self):
        # three of the five, in two lines: left and right in the upper one, "Zurücksetzen" in the middle below (user, 2026-12-23)
        items = chars_page(False)
        save, reset, back = CHARS_ITEM_SAVE, CHARS_ITEM_SAVE + 3, CHARS_ITEM_SAVE + 4
        self.assertEqual([self.walk(items, save, [RIGHT] * k) for k in range(3)], [save, back, save])
        self.assertEqual([grid_target(items, n, DOWN) for n in (save, back)], [reset, reset])
        self.assertEqual([grid_target(items, reset, way) for way in (UP, LEFT, RIGHT)], [save, reset, reset])     # up: the left one, as from "Weiter" of a tab
        self.assertLess(grid_target(items, reset, DOWN), CHARS_ITEM_SAVE)          # round to the table

    def test_keys(self):
        self.assertFalse(set(KEY_STEPS) & set(range(len(REP_KEYS))))
        # Pos1 and Ende reach the first and the last value of every row
        for low, high, step, _ in TUNE_ROWS:
            self.assertLessEqual((high - low) / step, min(abs(n) for _, n in KEY_STEPS.values() if abs(n) > 5))


if __name__ == "__main__":
    unittest.main()
