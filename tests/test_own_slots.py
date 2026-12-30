"""The eight own slots of the lists of "Fahrer" and "Items" (#43, #41): their place in settings.dat,
which entry the values equal (model.list_match), the base of "Speichern" and "Zurücksetzen"
(list_base), the old single "Eigene" as slot 1 (list_migrate), the names, the keys."""
import unittest

import helpers  # noqa: F401  (puts tools/ on the path)
from mhk2patch import model
from mhk2patch.consts import (CHAR_PRESETS, CHARS_DWARFS, CHARS_GIANTS, CHARS_PRESET_ROWS, CHARS_STD, FIGL_COLUMNS, FIGL_ENTRIES, FIGL_ITEM_EDIT,
                              FIGL_LAST, FIGL_N, FIGL_ORDER, ITML_ORDER, TUNE_ORDER, FIGL_SLOTS, HS_USED, ITEM_CELLS, ITEM_CELLS_36, ITEM_OWN_VALUES, ITEM_PRESETS,
                              ITEMS_BASE, ITEMS_STD, ITML_COLUMNS, ITML_ENTRIES, ITML_ITEM_EDIT, ITML_LAST, ITML_MORE, VAR_BLOCK, VAR_RUNS, VNAME0_SET, ITML_N, ITML_SLOTS,
                              LIST_ALL, LIST_BASE, LIST_END, LIST_FILLED, LIST_LAST_ITEM, LIST_MARK, LIST_NAME,
                              LIST_OWN0, LIST_SLOT, LIST_SLOTS, LIST_VALUES, NAME_WIDE, OPP_X_NAMES, OPP_X_VALUES, OWN_LIST, TUNE_PRESETS,
                              TXT_EDIT_CHANGED_SMALL, TXT_FIGL_INFO0, TXT_ITML_INFO0, TXT_OWN_DEFAULT, TXT_PICK,
                              TXT_FIGL_NAME0, TXT_ITML_NAME0, TXT_PICK_CHANGED, TXT_PICK_ON, TXT_PICK_SMALL, char_preset_values, preset_text_id, figl_nav, item_preset_block, item_preset_values, itml_nav,
                              name_width)
from mhk2patch.lang import LANGS
from mhk2patch.text_check import in_game
from mhk2patch.texts import text_overrides

LISTS = {"figl": ([list(char_preset_values(k)) for k in range(1, len(CHAR_PRESETS) + 1)], CHARS_STD),
         "itml": ([list(item_preset_values(k)) + list(item_preset_block(k)) for k in range(1, len(ITEM_PRESETS) + 1)], ITEMS_STD)}


class Orders(unittest.TestCase):
    def test_a_tab_steps_as_the_list_reads(self):
        """The entries of a tab's row in the order of the lists' columns, left to right; the own ones last."""
        for order, n in ((FIGL_ORDER, len(CHAR_PRESETS)), (ITML_ORDER, len(ITEM_PRESETS))):
            own = [e for e in order if e >= LIST_OWN0]
            self.assertEqual(sorted(e for e in order if e < LIST_OWN0), list(range(1, n + 1)))
            self.assertEqual(list(order[-len(own):]), own)
            self.assertEqual(own, sorted(own))
        self.assertEqual(sorted(TUNE_ORDER)[:len(TUNE_PRESETS)], list(range(len(TUNE_PRESETS))))
        self.assertTrue(all(p >= len(TUNE_PRESETS) for p in TUNE_ORDER[len(TUNE_PRESETS):]))


class NoNameTwice(unittest.TestCase):
    """No two presets of one kind with the same name (user 2026-12-30)."""
    BUILT_IN = ("Geändert", "Standard", "Große Räder")

    def taken(self, name, slot=0, names=("Mix",) + (None,) * 7):
        return model.own_name_taken(name, slot, list(names), self.BUILT_IN, "Eigene %d")

    def test_built_in(self):
        for name in ("Standard", "standard", " STANDARD  ", "geändert", "GEÄNDERT", "große räder"):
            self.assertTrue(self.taken(name), name)
        for name in ("Standard 2", "Stand ard", "Standar", "Große  Räder", "Grosse Räder"):
            self.assertFalse(self.taken(name), name)

    def test_other_slots(self):
        names = ["Mix", "Übung", "", None, "Foo", None, None, None]
        self.assertTrue(self.taken("übung ", 0, names))
        self.assertFalse(self.taken("ÜBUNG", 1, names))          # its own name, written differently
        self.assertTrue(self.taken("mix", 1, names))
        for n in range(2, 9):                                    # the number of another slot: saved, empty or named
            self.assertTrue(self.taken("eigene %d" % n, 0, names), n)
        self.assertFalse(self.taken("Eigene 1", 0, names))
        self.assertFalse(self.taken("Eigene 9", 0, names))

    def test_empty_field(self):
        self.assertFalse(self.taken(""))
        self.assertFalse(self.taken("  "))
        self.assertTrue(self.taken("", 2, ["Eigene 3", None, "Foo"] + [None] * 5))

    def test_an_old_save_with_two_equal_names(self):
        names = ["Mix", "Mix"] + [None] * 6
        self.assertFalse(self.taken("Mix", 0, names))
        self.assertFalse(self.taken("mix", 1, names))
        self.assertTrue(self.taken("Mix", 2, names))

    def test_the_name_of_a_saved_one(self):
        free = lambda slot, names: model.own_name_free(slot, names, self.BUILT_IN, "Eigene %d")
        self.assertEqual(free(2, ["Mix", "", None] + [None] * 5), "")
        self.assertEqual(free(2, ["eigene 3", "", None] + [None] * 5), "Eigene 9")
        self.assertEqual(free(2, ["Eigene 3", "Eigene 9", None, "Eigene 10"] + [None] * 4), "Eigene 11")
        self.assertEqual(free(7, ["Eigene %d" % n for n in (8, 9, 10, 11, 12, 13, 14)] + [None]), "Eigene 15")

    def test_no_built_in_names_twice(self):
        """In every language: the built-in names of a kind differ, none is an own slot's "Eigene N", and that name fits a slot."""
        for lang in ("de", "en", *LANGS):
            t = text_overrides(lang)
            t = t if isinstance(t, dict) else dict(t)
            for ids in ([preset_text_id(n) for n in range(len(TUNE_PRESETS))] + [TXT_PICK_CHANGED],
                        range(TXT_FIGL_NAME0, TXT_FIGL_NAME0 + FIGL_N), range(TXT_ITML_NAME0, TXT_ITML_NAME0 + ITML_N)):
                names = [model.own_name_fold(t[n]) for n in ids]
                self.assertEqual(len(names), len(set(names)), lang)
                for n in range(1, 17):
                    self.assertNotIn(model.own_name_fold(t[TXT_OWN_DEFAULT] % n), names)
            self.assertLessEqual(len(in_game(t[TXT_OWN_DEFAULT] % 16)), 15, lang)


class Storage(unittest.TestCase):
    def test_places(self):
        """Both lists' slots in the free highscore entries 48..55, the marks behind them, nothing twice."""
        self.assertEqual(LIST_BASE, 0x234 + 48 * 0xB4)
        self.assertTrue(set(range(48, 56)) <= set(HS_USED))
        used = [(FIGL_SLOTS, LIST_SLOTS * LIST_SLOT), (ITML_SLOTS, LIST_SLOTS * LIST_SLOT)] + [
            (off, 4) for off in (LIST_MARK, FIGL_LAST, ITML_LAST, OWN_LIST)]
        used.sort()
        for (a, n), (b, _) in zip(used, used[1:]):
            self.assertLessEqual(a + n, b)
        self.assertEqual(used[0][0], LIST_BASE)
        self.assertLessEqual(ITML_SLOTS + LIST_SLOTS * LIST_SLOT, LIST_END)
        self.assertEqual(LIST_END, ITEM_OWN_VALUES)                     # entry 56: the old own values, the marks
        self.assertEqual(used[2][0], LIST_MARK)
        self.assertGreaterEqual(LIST_MARK, ITEM_OWN_VALUES + 4 * ITEM_CELLS_36)
        self.assertLessEqual(used[-1][0] + used[-1][1], ITEMS_BASE)

    def test_slot(self):
        self.assertLessEqual(max(CHARS_PRESET_ROWS, ITEM_CELLS_36), LIST_VALUES)
        # the 37th value of "Items" ("Tempo" of the Lenkrakete): a word per slot behind the names
        self.assertEqual(len(ITEM_CELLS), ITEM_CELLS_36 + 1)
        self.assertEqual(ITML_MORE, VAR_RUNS[4] + VAR_BLOCK + 7 * VNAME0_SET)
        self.assertEqual((LIST_NAME, LIST_FILLED, LIST_SLOT), (2 * LIST_VALUES, LIST_NAME + 16, LIST_FILLED + 2))

    def test_every_preset_fits_a_slot(self):
        for presets, _ in LISTS.values():
            self.assertTrue(all(-0x8000 <= v < 0x8000 for values in presets for v in values))


class Choice(unittest.TestCase):
    def test_match(self):
        for presets, std in LISTS.values():
            own = list(presets[std - 1])
            own[0] += 5
            slots = [None, own] + [None] * 6
            for k in range(1, len(presets) + 1):
                self.assertEqual(model.list_match(presets[k - 1], std, presets, slots), k)
            self.assertEqual(model.list_match(own, std, presets, slots), LIST_OWN0 + 1)
            changed = list(own)
            changed[1] += 5
            self.assertEqual(model.list_match(changed, LIST_OWN0 + 1, presets, slots), 0)

    def test_the_base_comes_first(self):
        """A slot saved from an unchanged preset stays chosen; the same values in two slots: the one chosen."""
        presets, std = LISTS["figl"]
        slots = [list(presets[1]), list(presets[1])] + [None] * 6
        self.assertEqual(model.list_match(presets[1], LIST_OWN0 + 1, presets, slots), LIST_OWN0 + 1)
        self.assertEqual(model.list_match(presets[1], 2, presets, slots), 2)
        self.assertEqual(model.list_match(presets[1], std, presets, slots), 2)

    def test_base(self):
        presets, std = LISTS["itml"]
        slots = [None, list(presets[2])] + [None] * 6
        self.assertEqual(model.list_base(LIST_OWN0 + 1, std, presets, slots), LIST_OWN0 + 1)
        self.assertEqual(model.list_base(3, std, presets, slots), 3)
        for gone in (LIST_OWN0, LIST_ALL, 0, 99, -1):           # an empty slot, broken values
            self.assertEqual(model.list_base(gone, std, presets, slots), std)

    def test_migration(self):
        for presets, std in LISTS.values():
            stock, preset = presets[std - 1], presets[1]
            mine = list(stock)
            mine[2] += 10
            zero = [0] * len(stock)
            # "Eigene" chosen with own values: slot 1, chosen
            self.assertEqual(model.list_migrate(0, mine, zero, std, stock), (LIST_OWN0, LIST_OWN0, mine))
            # a preset chosen: the kept ones become slot 1, the preset stays
            self.assertEqual(model.list_migrate(2, preset, mine, std, stock), (2, 2, mine))
            # never touched: no slot, "Standard" chosen
            self.assertEqual(model.list_migrate(0, stock, zero, std, stock), (std, std, None))
            self.assertEqual(model.list_migrate(2, preset, stock, std, stock), (2, 2, None))

    def test_giants_and_dwarfs_of_an_older_build(self):
        presets, std = LISTS["figl"]
        for entry, old in ((CHARS_GIANTS, 150), (CHARS_DWARFS, 50)):
            before = [old if 21 <= k < 28 else v for k, v in enumerate(presets[entry - 1])]
            self.assertNotEqual(before, list(presets[entry - 1]))
            self.assertEqual(model.list_again(entry, before, presets), list(presets[entry - 1]))
        mine = [7] * len(presets[0])
        for entry in (0, std, LIST_OWN0):
            self.assertEqual(model.list_again(entry, mine, presets), mine)


class Names(unittest.TestCase):
    def test_names_on_the_tabs(self):
        """The row of a preset: up to NAME_WIDE, so every built-in name, the letters are large and end clear of the row's name;
        a wider one is smaller. "No fake boxes" is 208 pixels wide in large letters, the arrow takes 24; 1.163 units a pixel."""
        room = (400 + OPP_X_VALUES - (800 + OPP_X_NAMES)) / 1.163
        large = 208 / name_width("No fake boxes")
        self.assertLess(NAME_WIDE * large / 2 + 24, room - 10)
        self.assertLess(name_width("W" * 15 + " (geändert)") * large * 0.55 / 2 + 24 * 0.55, room - 10)
        self.assertLess(400 + OPP_X_VALUES + (NAME_WIDE * large / 2 + 24) * 1.163, 790)

    def test_wide_names_are_smaller(self):
        self.assertGreater(name_width("W" * 15), NAME_WIDE)
        self.assertLessEqual(name_width("W" * 15) * 0.38 / 0.6, 160)        # ... and fit their column then
        for name in ("Eigene 8", "n" * 15, "Schneemann-Cup"):
            self.assertLessEqual(name_width(name), NAME_WIDE, name)
        self.assertTrue(all(name_width(name) <= NAME_WIDE for name, _ in TUNE_PRESETS))

    def test_texts(self):
        for lang in ("de", "en"):
            t = dict(text_overrides(lang))
            for k in (0, 1):
                small = t[TXT_PICK_SMALL + k]                       # in the middle of the row's height
                self.assertIn(t[(TXT_PICK, TXT_PICK_ON)[k]].replace("0.6", "0.38"), small)
                self.assertTrue(small.startswith("<valign center><scale 0.6> "))
            self.assertEqual(t[TXT_EDIT_CHANGED_SMALL].count("%s"), 1)
            for n in (TXT_FIGL_INFO0 + FIGL_N, TXT_ITML_INFO0 + ITML_N):        # an own slot's line, printed with its name
                self.assertIn("W" * 15 + ":", t[n] % ("W" * 15))
            self.assertLess(len(t[TXT_OWN_DEFAULT] % 8), 16)


class Keys(unittest.TestCase):
    def test_nav(self):
        for entries, nav, edit in ((FIGL_ENTRIES, figl_nav(), FIGL_ITEM_EDIT), (ITML_ENTRIES, itml_nav(), ITML_ITEM_EDIT)):
            n = len(nav) // 4
            self.assertEqual(edit, len(entries))
            up, down, left, right = (nav[w * n:(w + 1) * n] for w in range(4))
            for k in range(len(entries)):
                for way in (left, right):                       # (an empty slot is skipped in the game: nav_target)
                    self.assertNotEqual(entries[way[k]][1], entries[k][1])
            first = {c: k for k, (_, c, _) in reversed(list(enumerate(entries)))}
            for c, k in first.items():                          # down through a column, then the buttons
                seen = [k]
                while down[seen[-1]] < len(entries):
                    seen.append(down[seen[-1]])
                self.assertEqual([entries[x][1] for x in seen], [c] * len(seen))
                self.assertEqual(len(seen), sum(1 for e in entries if e[1] == c))
                self.assertEqual(down[seen[-1]], edit)
            for k in range(edit, edit + 3):
                self.assertEqual((up[k], down[k]), (LIST_LAST_ITEM, LIST_LAST_ITEM))

    def test_columns(self):
        for columns in (FIGL_COLUMNS, ITML_COLUMNS):
            self.assertEqual(columns[0], (*range(LIST_OWN0, LIST_ALL), 0))
        self.assertEqual((FIGL_COLUMNS[1][0], ITML_COLUMNS[1][0]), (CHARS_STD, ITEMS_STD))      # "Standard" on top


if __name__ == "__main__":
    unittest.main()
