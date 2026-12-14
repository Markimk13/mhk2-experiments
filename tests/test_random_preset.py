"""#43 point 5: "Zufall" in the three preset lists (the tuning page, "Figuren", "Items"): the draw
(model.random_preset, the game's random_preset), the item and the texts, and that "Zufall" is never a
value a choice holds."""
import random
import unittest
from collections import Counter

import helpers  # noqa: F401  (puts tools/ on the path)
from mhk2patch import model
from mhk2patch.consts import (CHAR_PRESETS, FIGL_COLUMNS, FIGL_ITEMS, FIGL_N, FIGL_RANDOM, ITEM_PRESETS, ITML_COLUMNS,
                              ITML_ITEMS, ITML_N, ITML_RANDOM, PICK_ITEM_BACK, PICK_ITEM_EDIT, PICK_ITEM_NEXT,
                              PICK_ITEM_RANDOM, PICK_LAST_ITEM, PICK_N, PICK_NAV_N, PICK_X_BUTTONS, PICK_X_RANDOM,
                              TUNE_PRESETS, TXT_FIGL_INFO0, TXT_FIGL_NAME0, TXT_ITML_INFO0, TXT_ITML_NAME0,
                              TXT_PICK_RANDOM, pick_nav)
from mhk2patch.texts import text_overrides


def lines(lang):
    return dict(text_overrides(lang, lines_only=True))


class Draw(unittest.TestCase):
    def test_never_the_chosen_one(self):
        for n in (len(TUNE_PRESETS), len(CHAR_PRESETS), len(ITEM_PRESETS)):
            for chosen in range(n):
                got = {model.random_preset(n, chosen, lambda m, r=r: r) for r in range(n - 1)}
                self.assertEqual(got, set(range(n)) - {chosen}, (n, chosen))   # each other one exactly once

    def test_none_chosen(self):
        for chosen in (-1, 8, 20, 27):                      # "Eigene" (entry 0 - 1), an own slot, out of range
            got = {model.random_preset(8, chosen, lambda m, r=r: r) for r in range(8)}
            self.assertEqual(got, set(range(8)), chosen)

    def test_one_preset(self):
        self.assertEqual(model.random_preset(1, 0, lambda m: 0), 0)

    def test_even(self):
        rng = random.Random(43)
        n, chosen = len(CHAR_PRESETS), 3
        counts = Counter(model.random_preset(n, chosen, rng.randrange) for _ in range(8000))
        self.assertNotIn(chosen, counts)
        self.assertEqual(len(counts), n - 1)
        self.assertLess(max(counts.values()) - min(counts.values()), 250)

    def test_the_rand_range(self):
        asked = []
        model.random_preset(10, 4, lambda m: asked.append(m) or 0)
        model.random_preset(10, -1, lambda m: asked.append(m) or 0)
        self.assertEqual(asked, [9, 10])


class Lists(unittest.TestCase):
    def test_random_is_an_item_not_a_value(self):
        self.assertEqual((FIGL_RANDOM, FIGL_ITEMS), (FIGL_N, FIGL_N + 1))
        self.assertEqual((ITML_RANDOM, ITML_ITEMS), (ITML_N, ITML_N + 1))
        self.assertEqual(FIGL_COLUMNS[0][-1], FIGL_RANDOM)          # under "Eigene"
        self.assertEqual(ITML_COLUMNS[0][-1], ITML_RANDOM)

    def test_pick_button_row(self):
        self.assertEqual(PICK_ITEM_RANDOM, PICK_ITEM_BACK + 1)
        xs = (PICK_X_RANDOM,) + PICK_X_BUTTONS                           # evenly spaced, left to right
        self.assertEqual(len({b - a for a, b in zip(xs, xs[1:])}), 1)
        self.assertEqual(xs[0], -xs[-1])
        nav = pick_nav()
        up, down, left, right = (nav[w * PICK_NAV_N:(w + 1) * PICK_NAV_N] for w in range(4))
        row = (PICK_ITEM_RANDOM, PICK_ITEM_EDIT, PICK_ITEM_NEXT, PICK_ITEM_BACK)
        for n, k in enumerate(row):
            self.assertEqual((up[k], down[k]), (PICK_LAST_ITEM, PICK_LAST_ITEM))
            self.assertEqual(right[k], row[(n + 1) % len(row)])
            self.assertEqual(left[k], row[n - 1])
        self.assertTrue(all(down[k] in (PICK_ITEM_EDIT, PICK_ITEM_NEXT) or down[k] < PICK_N for k in range(PICK_N)))

    def test_texts(self):
        for lang, word in (("de", "Zufall"), ("en", "Random")):
            t = lines(lang)
            self.assertEqual(t[TXT_PICK_RANDOM], word)
            self.assertEqual(t[TXT_FIGL_NAME0 + FIGL_RANDOM], word)
            self.assertEqual(t[TXT_ITML_NAME0 + ITML_RANDOM], word)
            for info in (t[TXT_FIGL_INFO0 + FIGL_RANDOM], t[TXT_ITML_INFO0 + ITML_RANDOM]):
                self.assertIn(word + ":", info)
                self.assertLessEqual(info.count("<br>"), 2)


if __name__ == "__main__":
    unittest.main()
