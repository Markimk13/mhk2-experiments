"""The page "Items" (issue #43 point 2): its rows and where they are stored, its texts, the
highscore check of own settings, and the patch sites of the respawn time, the special items and
the glow of the HUD icon. Point 3: "Pro Item", the list of entries, the grid of the settings per
item (shares, specials, strengths) and how the race uses them."""
import itertools
import struct
import unittest

import helpers
from mhk2patch import consts as K
from mhk2patch import model
from mhk2patch.consts import (ITEM_FACTOR_COLS, ITEM_COL_SPEED, ITEM_CELLS_36, ITEMS7_OLD, ITEMS8_OLD, ITEMS9_OLD, ITEM_FX, ITEM_HALF, PU_MISSILE, KITEM_KART, ROCKET_REACH, ROCKET_KART, ROCKET_STEP, ROCKET_STEP_SMALL,
                              ROCKET_STEPS_MAX, GS_ROCKET_SPEED, GS_ROCKET_LOCKED, VAR_ITEM, VAR_BLOCK, ITEM_COL_SPECIAL, CHARS_BASE, HOLE_SND_SILENT, GLOW_ALPHA, GLOW_GROW, GLOW_UV, GOLD_ALPHA, HOLE_RADIUS, HOLE_SIZE, HOLE_HIGH, HOLE_SLOPE, HOLE_STEEP, HOLE_GROW, HOLE_FACE, HOLE_ABOVE, VAR_MAX, ICON_SIZES, ICON_LEFT, GLOW_BOX, HS_USED, ITEM_ALLOCS, ITEM_FACTOR, ITEM_GROW, ITEM_MODEL, ITEM_OWNER, MODEL_SCALE, PU_BALL, PU_FAKE, PU_XFIELD,
                              ITEM_RESPAWN_VALUE, ITEM_SPECIAL_VALUE, ITEMS_BASE,
                              ITEMS_END, ITEMS_MARK, KITEM_LEN_SITES, PAGE_ITEMS, RESPAWN_ROW, RESPAWN_STD,
                              ROW_ITEM_LAST, ROW_ITEM_RESPAWN, ROW_ITEM_SPECIAL, ROW_LAST, SPEC_GS_CALLS, SPEC_LEN,
                              SPEC_LEN_SITES, SPECIAL_ROW, SUB_PAGES, TUNE_LIMIT_ITEM, TXT_INFO, TXT_ITEM_RESPAWN_INFO,
                              TXT_ITEM_RESPAWN_ROW, TXT_ITEM_SPECIAL_INFO, TXT_ITEM_SPECIAL_ROW,
                              TXT_ITEMS_SECS, row_offset,
                              ROW_ITEM_PERITEM, ROW_ITEM_CELL0, ITEM_CELLS, ITEM_COL_ITEMS, ITEM_COLS, ITEMS_N,
                              ITEM_PERITEM_VALUE, ITEM_CELL_VALUES, ITEM_PRESET_VALUE, ITEMS3_MARK, ITEM_OWN_VALUES,
                              ITEM_PRESETS, ITEMS_CHANGED, LIST_OWN0, LIST_ALL, ITEMS_STD, ITML_N, ITML_COLUMNS, ITEMS_ITEM_ROWS,
                              ITEMS_HIDDEN_ROW, ITEMS_ITEM_LIST, PAGE_ITEMD, ITEM_HIT_SITES, ITEM_HIT_STORE, ITEM_SPINNERS,
                              ITEM_FX, ITEM_HALF, FX_GS_MUL, FX_GS_PUSH, FX_KM, FX_KM_MIN, HIT_ANIM,
                              HIT_ANIM_LEN, HIT_FALL_ENDS, HIT_XFIELD_S, HOLE_ANIM_RATE, SPIN_STEP, HOLE_STEP, KEY_SITE, FALL_STORE, HOLD_Y_SITES, XFIELD_FLAG_SITE, BORDER_SITE, KARTS_MAX, TXT_PERITEM_ROW, TXT_ITEMD_NEVER,
                              TXT_ITEMD_FMT0, TXT_ITEMD_PLACE, TXT_ITEM_NAME0, TXT_ITML_NAME0, TXT_ITML_INFO0,
                              SHARE_ROW, FACTOR_ROW, PERITEM_ROW, item_preset_block, item_preset_values,
                              item_std_values, itml_nav, ITML_ITEM_EDIT, ITML_ITEM_BACK,
                              ITEM_COL_LIFE, LIFE_ROW, ITEMD_X_COLS, TXT_ITEMD_NEVER, ITEM_CELL_LIFE0, ITEMS3_MAGIC,
                              ITEMS3_OLD, ITEMS4_OLD, ITEMS5_OLD, ITEMS6_OLD, LIFE_HOOKS, ITEM_BIRTH, KART_MEM, PU_HOLE, LIFE_HOLE_CLOSE,
                              BALL_FRONT_JE, BALL_FRONT_ORIG, BALL_ROOM_HOOK, BALL_ROOM_ORIG, BALL_MAKE, BALL_NONE,
                              BACK_GAP, BODY_SLOTS_SITE, BODY_SLOTS, BALL_RESERVE, SPEC_DROP, SPECIAL_K,
                              OWNER_GRACE, PAGE_ITEMX, ROW_ITEMD_END, ROW_ITEM_ALL0, ROW_VALUE_LAST, ROW_ITEMX0, ROW_ROWS,
                              ITEMX_ALL, ITEMX_SLOTS, ITEMD_CELLS, ITEMD_ROWS, ITEMD_ITEM_STR0,
                              ITEMD_Y0, ITEMD_Y_STEP, ITEM_STR_COLS, TUNE_Y_INFO, TUNE_Y_BACK, ITEMX_SEL,
                              CH_DATA, itemx_rows, item_row_col, item_all_first, item_cell_row, ITEMD_ITEM_NAMES,
                              ITEMD_ITEM_TITLE, ITEMX_ITEM_NAMES, ITEMX_ITEM_TITLE, TXT_ITEMD_STR_STD,
                              TXT_ITEMD_STR_CHANGED, TXT_ITEMD_MIXED, TXT_ITEMD_LINE, TXT_ITEMD_LINE_NONE,
                              TXT_ITEM_NAME_ALL, TXT_ITEMD_NAME_FMT, TXT_ITEMX_TITLE, ITEMD_HEADS,
                              ITEM_COL_SIZE, ITEM_COL_DUR, ITEM_COL_HIT, ITEM_COL_SHARE, ITEM_SECS_STD, ITEM_SECS_STEP,
                              TXT_ITEMD_SECS, TXT_ITEMD_TIME_INFO, TXT_ITEMD_INFO0, ITEM5_HIT_STD, hit_range, item_cell_table, item_from_pct,
                              item_pct)
from mhk2patch.texts import secs_text, text_overrides

EXE = helpers.original_exe()


class Rows(unittest.TestCase):
    def test_rows_behind_figuren(self):
        self.assertEqual((ROW_ITEM_RESPAWN, ROW_ITEM_SPECIAL), (ROW_LAST + 1, ROW_LAST + 2))
        self.assertEqual((ROW_ITEM_PERITEM, ROW_ITEM_CELL0), (ROW_ITEM_SPECIAL + 1, ROW_ITEM_SPECIAL + 2))
        self.assertEqual(ROW_ITEM_LAST, ROW_ITEM_CELL0 + len(ITEM_CELLS) - 1)
        self.assertIn((PAGE_ITEMS, K.ROW_ITEMSX0, K.ROW_ITEMSX0 + 6), SUB_PAGES)
        self.assertIn((PAGE_ITEMD, ROW_ITEM_CELL0, ROW_ITEMD_END), SUB_PAGES)
        self.assertIn((PAGE_ITEMX, ROW_ITEMX0, ROW_ITEMX0 + ITEMX_SLOTS), SUB_PAGES)
        self.assertEqual(len(TXT_INFO), ROW_ROWS)       # (1.14: the resets behind the rows of "Items")
        self.assertEqual(TXT_INFO[ROW_ITEM_RESPAWN - 1:ROW_ITEM_SPECIAL], (TXT_ITEM_RESPAWN_INFO, TXT_ITEM_SPECIAL_INFO))
        # "Neue Box", "Pro Item", "Spezial-Items" (or the button "Items" in its place), "Größe", "Treffer", "Dauer", "Zurück", then
        # the label of "Am Limit" (empty here)
        self.assertEqual(ITEMS_ITEM_ROWS, (ROW_ITEM_RESPAWN, ROW_ITEM_PERITEM, ROW_ITEM_SPECIAL) + K.ITEMS_ALL_ROWS)
        self.assertEqual(ITEMS_HIDDEN_ROW, ROW_ITEM_SPECIAL)
        self.assertEqual(ITEMS_ITEM_LIST, len(ITEMS_ITEM_ROWS))
        self.assertEqual(TUNE_LIMIT_ITEM["items"], ITEMS_ITEM_LIST + 2)

    def test_values(self):
        # 1 to 5 s in steps of 0.5 s, the game's 3 s; 0 to 100 % in steps of 10 %, none by default
        lo, hi, step, std = RESPAWN_ROW
        self.assertEqual((lo, hi, step, std), (10, 50, 5, RESPAWN_STD))
        self.assertEqual(RESPAWN_STD, 30)
        self.assertEqual(SPECIAL_ROW, (0, 100, 10, 0))

    def test_storage_in_entry_57(self):
        self.assertEqual(ITEMS_BASE, 0x234 + 57 * 0xB4)
        self.assertEqual(ITEMS_END, CHARS_BASE)
        self.assertIn(57, HS_USED)
        self.assertEqual(ITEMS_MARK, ITEMS_BASE)
        self.assertEqual(row_offset(ROW_ITEM_RESPAWN), ITEM_RESPAWN_VALUE)
        self.assertEqual(row_offset(ROW_ITEM_SPECIAL), ITEM_SPECIAL_VALUE)
        # point 3: "Pro Item", the cells (point 4's "Liegezeit" at +94h..+9Fh, the Lenkrakete's "Tempo" last), the entry, the marker
        self.assertEqual(row_offset(ROW_ITEM_PERITEM), ITEM_PERITEM_VALUE)
        self.assertEqual(row_offset(ROW_ITEM_CELL0), ITEM_CELL_VALUES)
        self.assertEqual(row_offset(ROW_ITEM_LAST) + 4, ITEM_CELL_VALUES + 4 * len(ITEM_CELLS))
        self.assertEqual(row_offset(ROW_ITEM_CELL0 + ITEM_CELL_LIFE0), ITEMS_BASE + 0x94)
        self.assertEqual(row_offset(ROW_ITEM_LAST), ITEMS_BASE + 0xA0)
        self.assertLessEqual(ITEM_CELL_VALUES + 4 * len(ITEM_CELLS), ITEMS_BASE + 0xA4)
        self.assertLessEqual(ITEM_CELL_VALUES + 4 * len(ITEM_CELLS), ITEM_PRESET_VALUE)
        self.assertLess(ITEM_PRESET_VALUE, ITEMS3_MARK)
        self.assertLessEqual(ITEMS3_MARK + 4, ITEMS_END)
        # the own cells in the free entry 56, below "Items"
        self.assertEqual(ITEM_OWN_VALUES, 0x234 + 56 * 0xB4)
        self.assertIn(56, HS_USED)
        self.assertLessEqual(ITEM_OWN_VALUES + 4 * ITEM_CELLS_36, ITEMS_BASE)


class ItemsAll(unittest.TestCase):
    """"Größe", "Treffer" and "Dauer" of the page "Items": one strength for all its items while "Pro Item" is off."""
    def test_storage(self):
        self.assertEqual((K.ITEMS_ALL_VALUES, K.ITEMS_ALL_MARK), (0xA57C, 0xA588))      # in the save files of the players
        self.assertEqual([row_offset(r) for r in K.ITEMS_ALL_ROWS], [0xA57C, 0xA580, 0xA584])
        self.assertEqual(K.ITEMS_ALL_ROW, (0, 400, 25, 100))
        self.assertEqual(struct.pack("<I", K.ITEMS_ALL_MAGIC), b"ITMC")

    def test_what_counts(self):
        self.assertEqual(model.items_all((0, 400, 25)), (0, 400, 25))
        for off in ({"peritem": 1}, {"opened": False}, {"marked": False}):
            self.assertEqual(model.items_all((0, 400, 25), **off), (100, 100, 100))
        self.assertEqual(model.items_all((-1, 401, 0x7FFFFFFF)), (100, 100, 100))       # a broken save

    def test_cells(self):
        std = list(K.item_std_values())
        self.assertEqual(model.items_all_cells((100, 100, 100)), std)
        cells = model.items_all_cells((50, 200, 400))
        for (col, _), was, now in zip(ITEM_CELLS, std, cells):
            self.assertEqual(now, was * {K.ITEM_COL_SIZE: 50, K.ITEM_COL_HIT: 200, K.ITEM_COL_DUR: 400}.get(col, 100) // 100)
        # "Spezial-Items": three times as large and as long, a hit as long; inside the cells' range, also at 400 %
        for item, col, times in ((4, K.ITEM_COL_SIZE, 3), (4, K.ITEM_COL_HIT, 1), (3, K.ITEM_COL_DUR, 3)):
            k = ITEM_CELLS.index((col, item))
            (_, _, normal), (_, _, strong) = model.var_default(model.items_all_cells((400, 400, 400)), item, 30)
            s = K.var_cells(item).index(k)
            self.assertEqual((normal[s], strong[s]), (4 * std[k], times * 4 * std[k]))
            self.assertLessEqual(strong[s], item_cell_table(ITEM_CELLS[k])[1])

    def test_own_settings(self):
        for k in range(3):
            items = [100] * 3
            items[k] = 125
            self.assertTrue(model.opp_custom(items=items))
            self.assertFalse(model.opp_custom(items=items, peritem=1))                  # hidden
            self.assertFalse(model.ach_hundred(3, 1, 50, 100, items=items))

    def test_texts(self):
        t = dict(text_overrides("de"))
        self.assertEqual([t[K.TXT_ITEMD_FMT0 + c] % 200 for c in K.ITEMS_ALL_COLS], ["Größe: 200 %", "Treffer: 200 %", "Dauer: 200 %"])
        self.assertEqual([t[n] % 200 for n in K.TXT_ITEMS_ALL_V], ["Größe 200 %", "Treffer 200 %", "Dauer 200 %"])
        self.assertEqual([K.TXT_INFO[r - 1] for r in K.ITEMS_ALL_ROWS], [234, 235, 236])


class Texts(unittest.TestCase):
    def test_both_languages(self):
        for lang, secs, half, respawn in (("de", "3 s", "2.5 s", "Neue Box: 2.5 s"),
                                          ("en", "3 s", "2.5 s", "Box respawn: 2.5 s")):
            t = dict(text_overrides(lang))
            self.assertEqual(t[TXT_ITEMS_SECS] % 3, secs)
            self.assertEqual(t[TXT_ITEMS_SECS + 1] % (2, 5), half)
            self.assertEqual(t[TXT_ITEM_RESPAWN_ROW] % half, respawn)
            self.assertEqual(t[TXT_ITEM_SPECIAL_ROW] % 30, ("Spezial-Items" if lang == "de" else "Special items") + ": 30 %")

    def test_no_semicolon(self):
        """a text file splits at ';': a text with one is cut there in the game."""
        for lang in ("de", "en"):
            for k, v in text_overrides(lang):
                if TXT_ITEMS_SECS <= k <= TXT_ITEM_SPECIAL_INFO:
                    self.assertNotIn(";", v, (lang, k))

    def test_custom_lists_say_settings(self):
        de = dict(text_overrides("de"))
        en = dict(text_overrides("en"))
        self.assertTrue(any(v.endswith("eigene Einstellungen") for v in de.values()))
        self.assertTrue(any(v.endswith("custom settings") for v in en.values()))
        self.assertFalse(any("eigene Gegner" in v for v in de.values()))
        self.assertFalse(any("custom opponents" in v for v in en.values()))


class Custom(unittest.TestCase):
    def test_items_make_it_custom(self):
        self.assertFalse(model.opp_custom())
        self.assertFalse(model.opp_custom(respawn=RESPAWN_STD, special=0))
        self.assertTrue(model.opp_custom(respawn=10))
        self.assertTrue(model.opp_custom(respawn=50))
        self.assertTrue(model.opp_custom(special=10))
        self.assertTrue(model.opp_custom(special=100))

    def test_hundred_needs_stock_items(self):
        self.assertTrue(model.ach_hundred(4, 1, 50, 100))
        self.assertFalse(model.ach_hundred(4, 1, 50, 100, special=50))
        self.assertFalse(model.ach_hundred(4, 1, 50, 100, respawn=20))


class PerItem(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(ITEMS_N, 8)
        self.assertEqual(ITEM_COLS, ("share", "special", "size", "dur", "push", "hit", "reach", "life", "speed"))
        # "Liegezeit" (point 4): Wurfloch, Fakebox, X-Feld, the last three of the 36 cells of before "Tempo"; 0 = "Nie" (the game's)
        self.assertEqual(ITEM_COL_ITEMS[ITEM_COL_LIFE], (4, 5, 6))
        self.assertEqual(ITEM_CELLS[ITEM_CELL_LIFE0:ITEM_CELLS_36], ((ITEM_COL_LIFE, 4), (ITEM_COL_LIFE, 5), (ITEM_COL_LIFE, 6)))
        self.assertEqual(LIFE_ROW, (0, 60, 5, 0))
        self.assertEqual(item_std_values()[ITEM_CELL_LIFE0:ITEM_CELLS_36], (0, 0, 0))
        self.assertEqual(ITEM_CELLS[ITEM_CELLS_36:], ((ITEM_COL_SPEED, PU_MISSILE),))
        self.assertEqual(len(ITEMD_X_COLS), 3)          # Anteil, Spezial, Stärken (the grid's follow-up)
        # shares and specials for every item; a strength only where the item has that effect
        self.assertEqual(ITEM_COL_ITEMS[0], tuple(range(8)))
        self.assertEqual(ITEM_COL_ITEMS[1], tuple(range(8)))
        self.assertEqual(ITEM_CELLS, tuple((c, i) for c, items in enumerate(ITEM_COL_ITEMS) for i in items))
        self.assertEqual(PERITEM_ROW, (0, 1, 1, 0))
        self.assertEqual(SHARE_ROW[:2], (0, 100))
        self.assertEqual(FACTOR_ROW[3], 100)
        self.assertGreaterEqual(FACTOR_ROW[1], 200)

    def test_presets(self):
        self.assertEqual(ITML_N, len(ITEM_PRESETS) + 1)
        self.assertEqual(ITEMS_CHANGED, 0)
        self.assertEqual(ITEM_PRESETS[ITEMS_STD - 1][0], "ip_std")
        self.assertEqual(tuple(item_preset_values(ITEMS_STD)), item_std_values())
        for k in range(1, ITML_N):
            values = item_preset_values(k)
            self.assertEqual(len(values), len(ITEM_CELLS))
            for cell, v in zip(ITEM_CELLS, values):
                lo, hi, step, _ = item_cell_table(cell)
                self.assertTrue(lo <= v <= hi, (k, cell, v))
                if cell not in ITEM_SECS_STD:            # the seconds: whole % (Seconds.test_presets)
                    self.assertEqual((v - lo) % step, 0, (k, cell, v))
        self.assertEqual(sorted(e for col in ITML_COLUMNS for e in col), list(range(ITML_N)) + list(range(LIST_OWN0, LIST_ALL)))
        self.assertEqual(ITML_COLUMNS[0], (*range(LIST_OWN0, LIST_ALL), ITEMS_CHANGED))     # the own slots, then "Geändert"

    def test_numbers_stay(self):
        """The saves hold the entry numbers: a new preset goes to the end, no slot of the save moves."""
        self.assertEqual([p[0] for p in ITEM_PRESETS],
                         ["ip_std", "ip_equal", "ip_attack", "ip_speed", "ip_strong", "ip_weak", "ip_chaos",
                          "ip_bigtraps", "ip_longstop", "ip_shortstop", "ip_trapchaos",
                          "ip_lucky", "ip_jackpot", "ip_turbolotto", "ip_trapmix",
                          "ip_slime", "ip_rockets", "ip_holes", "ip_smallbig", "ip_triple"])
        self.assertLess(ITML_N, LIST_OWN0)
        presets = [list(item_preset_values(k)) + list(item_preset_block(k)) for k in range(1, ITML_N)]
        self.assertEqual(len(set(map(tuple, presets))), len(presets))        # so the values name one entry
        for k in range(1, 8):                                                # a save of the seven presets
            self.assertEqual(model.list_match(presets[k - 1], k, presets, [None] * 8), k)
            self.assertEqual(model.list_base(k, ITEMS_STD, presets, [None] * 8), k)
        slots = [list(presets[7])] + [None] * 7                              # an own slot with the values of a new one
        self.assertEqual(model.list_match(presets[7], LIST_OWN0, presets, slots), LIST_OWN0)

    def test_traps(self):
        """The presets of only the placed items (the column "Fallen"), and those of all five that stop a kart, each item
        equally often: the changed strengths only for the items that come."""
        self.assertEqual(ITML_COLUMNS[2], (5, 6, 7, 9, 10, 12, 13, 19))
        self.assertEqual(ITML_COLUMNS[3], (8, 11, 15, 18))
        for k, items, size, hit, special in ((8, (4, 5, 6), 400, 100, 0), (9, (0, 1, 4, 5, 6), 100, 200, 0),
                                             (10, (0, 1, 4, 5, 6), 100, 50, 0), (11, (4, 5, 6), 200, 50, 70)):
            for (col, item), v, std in zip(ITEM_CELLS, item_preset_values(k), item_std_values()):
                comes = item in items
                want = {0: 10, 1: special, ITEM_COL_SIZE: size, ITEM_COL_HIT: hit}.get(col, std) if comes else std
                self.assertEqual(v, want, (k, col, item))
            shares = item_preset_values(k)[:8]
            self.assertEqual([[model.item_draw(shares, n) for n in range(10 * len(items))].count(i) for i in range(8)],
                             [10 * (i in items) for i in range(8)])

    def test_strengths_of_items_that_come(self):
        """No built-in preset with shares changes a strength of an item with the share 0 (all shares 0: drawn by place)."""
        for k in range(1, ITML_N):
            values = dict(zip(ITEM_CELLS, item_preset_values(k)))
            shares = [values[ITEM_COL_SHARE, i] for i in range(8)]
            for (col, item), v in values.items():
                if any(shares) and not shares[item]:
                    self.assertEqual(v, item_cell_table((col, item))[3], (ITEM_PRESETS[k - 1][0], col, item))

    def test_nav(self):
        nav = itml_nav()
        self.assertEqual(len(nav) % 4, 0)
        n = len(nav) // 4
        self.assertGreater(n, ITML_ITEM_BACK)
        for b in nav:
            self.assertTrue(b < n or b == 0xFE, b)
        self.assertNotEqual(ITML_ITEM_EDIT, ITML_ITEM_BACK)

    def test_draw(self):
        shares = (20, 0, 50, 0, 0, 0, 0, 30)
        counts = [0] * 8
        for r in range(sum(shares)):
            counts[model.item_draw(shares, r)] += 1
        self.assertEqual(tuple(counts), shares)
        with self.assertRaises(ValueError):
            model.item_draw(shares, 100)

    def test_fx(self):
        self.assertAlmostEqual(model.item_fx(FX_GS_MUL, 2.0, game=3.0), 6.0)
        self.assertAlmostEqual(model.item_fx(FX_GS_PUSH, 2.0, game=1.5), 2.0)     # Schub: 1 + (v - 1) * f
        self.assertAlmostEqual(model.item_fx(FX_GS_PUSH, 0.0, game=1.5), 1.0)
        self.assertAlmostEqual(model.item_fx(FX_GS_PUSH, 1.0, game=1.5), 1.5)
        # the hold of a hit that ends with its animation: never longer than the game's
        self.assertAlmostEqual(model.item_fx(FX_KM_MIN, 2.0, a=1.0), 1.0)
        self.assertAlmostEqual(model.item_fx(FX_KM_MIN, 0.5, a=1.0), 0.5)
        self.assertAlmostEqual(model.item_fx(FX_KM_MIN, 1.0, a=1.0), 1.0)
        for mode, target, cell, a, b in ITEM_FX:
            # at 100 % every value is the game's
            if mode in (FX_GS_MUL, FX_GS_PUSH):
                self.assertAlmostEqual(model.item_fx(mode, 1.0, game=1.7, a=a, b=b), 1.7)

    def test_hit_length(self):
        # "Treffer": the hit lasts the game's time x the factor, for every character and frame rate
        add = {t[1]: (a, b) for _, t, _, a, b in ITEM_FX if isinstance(t, tuple) and t[0] == "km_hitadd"}
        self.assertEqual(set(add), set(HIT_ANIM))
        self.assertEqual(set(HIT_ANIM), set(ITEM_SPINNERS) | {PU_HOLE})
        for kind, fps, char in itertools.product(HIT_ANIM, (60, 200), range(7)):
            rate = HOLE_ANIM_RATE if kind == PU_HOLE else 1.0
            length = HIT_ANIM_LEN[HIT_ANIM[kind]][char]
            for percent in range(0, 425, 25):
                f = percent / 100
                t, secs, done, left = 0.0, 0.0, False, model.item_fx(FX_KM, f, a=add[kind][0], b=add[kind][1])
                if percent == 100:
                    self.assertEqual(left, 0.0)
                while not done:
                    t, left, done = model.hit_step(kind, length, t, left, rate / fps)
                    secs += 1 / fps
                self.assertLess(abs(secs - model.hit_seconds(kind, f, char)), 2.1 / fps, (kind, fps, percent, char))
                # the game's hold ends before the hit does, so nothing holds the kart once it is set back
                self.assertLessEqual(model.item_fx(FX_KM_MIN, f, a=1.0), model.hit_seconds(kind, f, char))
        self.assertAlmostEqual(model.hit_seconds(PU_FAKE, 2.0), 6.0)
        self.assertAlmostEqual(model.hit_seconds(PU_HOLE, 1.0), 1.28)
        self.assertAlmostEqual(model.hit_seconds(PU_XFIELD, 0.5), 1.0)
        self.assertEqual(dict(KART_MEM)["km_hitleft"], 4 * KARTS_MAX)

    def test_fall_hit(self):
        # an item that hits a kart during its fall (user, 2026-12-21: "Longer time wins"): the set-back comes at the later
        # of the two ends, for every kind, time of the hit and wait after the fall; a second hit does not shorten it either
        fps, rate = 60, HOLE_ANIM_RATE
        for kind, char, fall, first, second, at in itertools.product(HIT_FALL_ENDS, (0, 2, 4), (0.5, None, 2.5, 5.0), (0.0, 0.5, 1.0, 4.0),
                                                                     (None, 0.5), (0.1, 0.6, 0.95)):
            length, left = HIT_ANIM_LEN[15][char], model.fall_left(fall, char)
            end = model.hit_seconds(PU_HOLE, 1.0, char) if fall is None else fall
            hits = [(at * end, first)] + ([(at * end + 0.2, second)] if second is not None else [])
            t, secs, done = 0.0, 0.0, False
            while not done:
                if hits and secs >= hits[0][0]:
                    f = hits.pop(0)[1]
                    left = model.fall_hit(kind, f, char, length, t, left)
                    end = max(end, secs + model.hit_seconds(kind, f, char))
                t, left, done = model.hit_step(PU_HOLE, length, t, left, rate / fps)
                secs += 1 / fps
            self.assertLess(abs(secs - end), 3.1 / fps, (kind, char, fall, first, second, at))
        # in the game the hit always ends later, so its own time is right there and the handler runs as it is
        for kind, char in itertools.product(HIT_FALL_ENDS, range(7)):
            self.assertGreaterEqual(model.hit_seconds(kind, 1.0, char), model.hit_seconds(PU_HOLE, 1.0, char))
        self.assertEqual(set(HIT_FALL_ENDS), {kind for _, kind, _ in ITEM_HIT_SITES})

    def test_hit_then_fall(self):
        # a kart that falls while a hit holds it (user, 2026-12-21: "Yes, same rule"): the later one of the two ends too, also
        # when another item hits it in the fall
        fps = 60
        for kind, char, fall, f, at, again in itertools.product(ITEM_SPINNERS[:1] + (PU_XFIELD,), (0, 2, 4), (0.0, 0.5, None, 5.0),
                                                                        (0.5, 1.0, 4.0), (0.1, 0.5, 0.9), (None, 0.25, 2.0)):
            whole = model.hit_seconds(kind, f, char)
            t, left, secs, brake = 0.0, f - 1.0, 0.0, HIT_XFIELD_S * f if kind == PU_XFIELD else None
            while secs < at * whole:                                   # the hit
                if brake is None:
                    t, left, done = model.hit_step(kind, HIT_ANIM_LEN[24][char], t, left, 1 / fps)
                    self.assertFalse(done)
                else:
                    brake -= 1 / fps
                secs += 1 / fps
            rest = model.hit_rest(char, t, left, brake)
            self.assertLess(abs(rest - (whole - secs)), 0.05, (kind, char, f, at))
            end = max(whole, secs + (model.hit_seconds(PU_HOLE, 1.0, char) if fall is None else fall))
            left, t, done, length = model.hit_then_fall(fall, rest, char), 0.0, False, HIT_ANIM_LEN[15][char]
            fell = secs
            while not done:                                            # the fall
                if again is not None and secs >= fell + 0.2:
                    left = model.fall_hit(PU_FAKE, again, char, length, t, left)
                    end, again = max(end, secs + model.hit_seconds(PU_FAKE, again, char)), None
                t, left, done = model.hit_step(PU_HOLE, length, t, left, HOLE_ANIM_RATE / fps)
                secs += 1 / fps
            self.assertLess(abs(secs - end), 0.08, (kind, char, fall, f, at, again))

    def test_hole_sound(self):
        # the sample's silence ends before the shortest drop of each character, at every "Treffer" below 100 %
        for char in range(7):
            for percent in range(0, 101, 25):
                f = percent / 100
                self.assertLessEqual(model.hole_sound_start(f), model.hit_seconds(PU_HOLE, f, char) + 1e-9, (char, f))
        self.assertAlmostEqual(model.hole_sound_start(2.0), HOLE_SND_SILENT)
        self.assertAlmostEqual(HOLE_SND_SILENT, 0.783, places=3)

    def test_hit_sites(self):
        self.assertEqual([va for va, _, _ in ITEM_HIT_SITES], [0x431161, 0x431391, 0x4315B5, 0x4316E9, 0x43181A])
        self.assertEqual(ITEM_HIT_STORE, "C7 86 3C 02 00 00")
        self.assertEqual({k for _, k, _ in ITEM_HIT_SITES} >= set(ITEM_SPINNERS), True)

    def test_custom(self):
        std = item_std_values()
        self.assertFalse(model.opp_custom(peritem=1, cells=std))
        self.assertFalse(model.opp_custom(peritem=1, cells=std, special=50))   # the hidden row counts no more
        changed = list(std)
        changed[0] = 10
        self.assertTrue(model.opp_custom(peritem=1, cells=changed))
        self.assertFalse(model.opp_custom(peritem=0, cells=changed))
        self.assertFalse(model.ach_hundred(4, 1, 50, 100, peritem=1, cells=changed))
        for k in range(ITEM_CELL_LIFE0, ITEM_CELLS_36):     # any "Liegezeit" other than "Nie" (point 4)
            life = list(std)
            life[k] = 5
            self.assertTrue(model.opp_custom(peritem=1, cells=life))

    def test_custom_hidden_special(self):
        """The cell "Spezial" of an item with own variants is hidden and replaced by them: it does not count."""
        cells = list(item_std_values())
        cells[ITEM_CELLS.index((ITEM_COL_SPECIAL, 2))] = 50
        block = bytearray(VAR_BLOCK)
        self.assertTrue(model.opp_custom(peritem=1, cells=cells, block=block))        # no variants: the cell is their chance
        block[VAR_ITEM * 2] = 2                                                       # two variants, the second without a share
        self.assertFalse(model.opp_custom(peritem=1, cells=cells, block=block))
        block[VAR_ITEM * 2 + 2] = 10
        self.assertTrue(model.opp_custom(peritem=1, cells=cells, block=block))
        self.assertFalse(model.opp_custom(peritem=0, cells=cells, block=block))
        block = bytearray(VAR_BLOCK)
        block[VAR_ITEM * 1] = 2                                                       # another item's variants
        self.assertTrue(model.opp_custom(peritem=1, cells=cells, block=block))

    def test_life(self):
        # the markers; a save of point 3 (ITM3) keeps its cells and gets "Nie" in "Liegezeit", one of
        # point 4 (ITM4) gets seconds in "Dauer", one of ITM5 % in "Treffer" (Seconds.test_convert)
        self.assertEqual(struct.pack("<I", ITEMS3_MAGIC), b"ITMA")
        self.assertEqual(struct.pack("<I", ITEMS9_OLD), b"ITM9")
        self.assertEqual(struct.pack("<I", ITEMS8_OLD), b"ITM8")
        self.assertEqual(struct.pack("<I", ITEMS7_OLD), b"ITM7")
        self.assertEqual(struct.pack("<I", ITEMS6_OLD), b"ITM6")
        self.assertEqual(struct.pack("<I", ITEMS5_OLD), b"ITM5")
        self.assertEqual(struct.pack("<I", ITEMS4_OLD), b"ITM4")
        self.assertEqual(struct.pack("<I", ITEMS3_OLD), b"ITM3")
        self.assertEqual([k for k, _, _, _ in LIFE_HOOKS], [PU_HOLE, PU_FAKE, PU_XFIELD])
        self.assertEqual(ITEM_BIRTH, ITEM_GROW - 4)
        self.assertEqual(dict(KART_MEM)["km_life"], 4 * ITEMS_N * VAR_MAX)
        self.assertGreater(LIFE_HOLE_CLOSE, 0)
        self.assertLessEqual(LIFE_HOLE_CLOSE, 0.25)    # the part of the close in which the hole shrinks
        for kind, va, orig, back in LIFE_HOOKS:
            self.assertGreaterEqual(back - va, 5)
            self.assertLess(ITEM_FACTOR[kind] + ITEM_BIRTH, 0x80)

    def test_texts(self):
        for lang in ("de", "en"):
            t = dict(text_overrides(lang))
            self.assertIn(":", t[TXT_PERITEM_ROW])
            self.assertIn(":", t[TXT_PERITEM_ROW + 1])
            self.assertIn("%s", t[TXT_PERITEM_ROW + 1])
            for c in range(len(ITEM_COLS)):
                text = t[TXT_ITEMD_FMT0 + c] % ((100, 100) if c == ITEM_COL_SHARE else 400)
                self.assertLess(len(text), 0x40)
                self.assertIn(": ", text)
                self.assertEqual(text.count(":"), 1)            # the line drops it (itemd_line)
                if c in ITEM_STR_COLS:
                    self.assertNotIn("<", text)                 # the details page: full size
            self.assertTrue(t[TXT_ITEMD_FMT0 + ITEM_COL_LIFE].endswith(" s"))
            self.assertIn({"de": "Nie", "en": "Never"}[lang], t[TXT_ITEMD_NEVER])
            self.assertIn(": ", t[TXT_ITEMD_PLACE])
            for i in range(ITEMS_N):                                     # plain names, the grid's format around them
                self.assertNotIn("<", t[TXT_ITEM_NAME0 + i])
                self.assertLess(len(t[TXT_ITEMD_NAME_FMT] % t[TXT_ITEM_NAME0 + i]), 0x40)
                self.assertLess(len(t[TXT_ITEMX_TITLE] % t[TXT_ITEM_NAME0 + i]), 0x100)
            self.assertTrue(t[TXT_ITEMD_NAME_FMT].startswith("<halign right>"))
            self.assertNotIn("<", t[TXT_ITEM_NAME_ALL])
            self.assertNotIn("<", t[TXT_ITEMD_MIXED] + t[TXT_ITEMD_LINE_NONE])
            for k in (TXT_ITEMD_STR_STD, TXT_ITEMD_STR_CHANGED):          # buttons with <scale> need <marker>
                self.assertEqual(t[k].count("<marker>"), 2)
            self.assertEqual(t[TXT_ITEMD_LINE].count("%s"), 2)
            # the longest line: "Alle Items" with every strength "verschieden", two lines of three
            parts = ", ".join(["Reichweite " + t[TXT_ITEMD_MIXED]] * 3)
            line = t[TXT_ITEMD_LINE] % (t[TXT_ITEM_NAME_ALL], parts + "<br>" + parts)
            self.assertLess(len(line), 0x200)
            for e in range(ITML_N):
                self.assertTrue(t[TXT_ITML_NAME0 + e])
                self.assertIn(t[TXT_ITML_NAME0 + e] + ":", t[TXT_ITML_INFO0 + e])
                self.assertLess(len(t[TXT_PERITEM_ROW + 1] % t[TXT_ITML_NAME0 + e]), 0x40)
            for k, v in t.items():
                if TXT_PERITEM_ROW <= k <= TXT_ITEMD_NEVER or TXT_ITML_NAME0 <= k < TXT_ITML_INFO0 + ITML_N:
                    self.assertNotIn(";", v, (lang, k))


class Special(unittest.TestCase):
    def test_elements_grow(self):
        self.assertEqual(ITEM_GROW, 12)                 # the factor, the owner, the birth time of #43 point 4
        self.assertEqual(ITEM_OWNER, 4)
        self.assertEqual(sorted(ITEM_FACTOR), [0, 1, 4, 5, 6])
        for va, orig, kind, size in ITEM_ALLOCS:
            self.assertEqual(ITEM_FACTOR[kind], size)
            self.assertEqual(int(orig.split()[1], 16), size)

    def test_reach_sites(self):
        vas = {va for va, _, _ in KITEM_LEN_SITES}
        self.assertEqual(set(SPEC_LEN), set(SPEC_LEN_SITES))
        self.assertTrue(set(SPEC_LEN_SITES.values()) <= vas)
        # the hit car's register at each site is the one item_len_* sizes the reach by
        labels = {va: label for va, label, _ in KITEM_LEN_SITES}
        for kind, (elem, car, reach) in SPEC_LEN.items():
            self.assertNotEqual(elem, car)
            self.assertTrue(labels[SPEC_LEN_SITES[kind]].startswith("item_len_" + car), kind)

    def test_glow(self):
        # a steady tile (no pulse), the icon of a special item 1.5 x, the tile a frame around it
        self.assertTrue(0.5 <= GLOW_ALPHA <= 1.0)
        self.assertTrue(0.15 <= GOLD_ALPHA <= 0.3)           # the layer over the icon: the icon stays readable
        self.assertEqual(ICON_SIZES[1:], (1.0, 1.5))
        self.assertTrue(0.6 <= ICON_SIZES[0] < 0.9)
        self.assertTrue(0 < GLOW_GROW < 0.1)
        self.assertTrue(0 <= ICON_LEFT <= 0.5)
        # the grown box stays left of the texts (x 103.5) and inside the screen
        x, w = 10 - 80 * (ICON_SIZES[2] - 1) * ICON_LEFT, 80 * ICON_SIZES[2]
        self.assertGreater(x + w * (GLOW_BOX[0] - GLOW_GROW), -2.0)
        self.assertLess(x + w * GLOW_BOX[2], 103.5)
        # the boxes of all sizes have the same middle, that of the large one
        lefts = [10 - 80 * s for s in K.ICON_SHIFT]
        for left, k in zip(lefts, ICON_SIZES):
            self.assertAlmostEqual(left + 80 * k * (GLOW_BOX[0] + GLOW_BOX[2]) / 2, 52.8, 5)
        self.assertAlmostEqual(lefts[2], x, 5)

    def test_hole_reach(self):
        # the Wurfloch hits as far as it looks: the disc of hole_alpha.bmp (60..62 of 64 px) x its
        # size (hole+5Ch), for the stock size 2.5, the special one and any "Größe"
        self.assertEqual(HOLE_SIZE, 0x5C)
        self.assertTrue(60 / 64 <= HOLE_RADIUS <= 62 / 64)
        self.assertAlmostEqual(HOLE_RADIUS * 2.5, 2.375)
        self.assertAlmostEqual(HOLE_RADIUS * 2.5 * SPECIAL_K, 7.125)

    def test_hole_look(self):
        # the drawing collects the triangles of everything the hole can hit: the box reaches past
        # the disc, and as high and as deep as the hit (HOLE_HIGH + HOLE_SLOPE x the distance)
        for size in (2.5, 7.5, 10.0, 30.0):
            box = size + HOLE_HIGH
            self.assertGreater(box, HOLE_RADIUS * size)
            self.assertGreater(box, HOLE_HIGH + HOLE_SLOPE * HOLE_RADIUS * size)
        self.assertEqual(HOLE_HIGH, SPEC_LEN[PU_HOLE][2])       # at its middle the game's reach
        self.assertTrue(0.2 < HOLE_STEEP < 0.5)                 # walls out, every road slope in
        self.assertLess(HOLE_SLOPE, (1 - HOLE_STEEP ** 2) ** 0.5 / HOLE_STEEP)   # no hit on what is never drawn

    def test_item_model(self):
        # the models of the kinds whose look grows: no Wurfloch (GS+60h); each
        # offset inside the element's stock size, below its factor
        self.assertEqual(set(ITEM_MODEL), {PU_MISSILE, PU_FAKE, PU_XFIELD, PU_BALL})
        for kind, off in ITEM_MODEL.items():
            self.assertLess(off + 4, ITEM_FACTOR[kind] + 1)
        self.assertEqual(MODEL_SCALE, 0x2C)

    def test_spec_drop(self):
        # behind the kart (x < 0), a special one farther than the stock one, out of the special
        # reach (SPEC_LEN x SPECIAL_K plus the kart's part) and behind the camera (about 5)
        self.assertEqual({k for _, k, _, _ in SPEC_DROP}, {PU_BALL, PU_FAKE, PU_XFIELD, PU_HOLE})
        for va, kind, stock, special in SPEC_DROP:
            self.assertLess(stock, 0)
            self.assertLess(special, stock)
            reach = HOLE_RADIUS * 2.5 if kind == PU_HOLE else SPEC_LEN[kind][2]   # the hole: its disc
            self.assertGreater(-special, reach * SPECIAL_K + 0.6 if kind == PU_HOLE else model.item_reach(kind, 1.0, True) + 0.6)
            self.assertGreater(-special, 5.0)
        self.assertTrue(0.5 <= OWNER_GRACE <= 3.0)
        # a Wurfloch: at least its disc's radius + the gap back; the game's 3 for the normal one
        # (radius 2.375 + 0.6 > 3 only above "Größe" 100 %), 10 for a special one up to 130 %
        for size in (50, 100, 200, 225, 300, 400):              # thrown forward: outside of the thrower's own reach
            self.assertGreater(model.ball_ahead(size), 1.3 + 0.6 * max(0, size / 100 - 1) + 0.6)
        self.assertEqual(model.ball_ahead(200), 3.0)
        drop = model.drop_distance
        self.assertEqual(drop(PU_HOLE, 1.0), 3.0)
        self.assertEqual(drop(PU_HOLE, 1.0, True), 10.0)
        self.assertAlmostEqual(drop(PU_HOLE, 2.0), 5.35)
        for va, kind, stock, special in SPEC_DROP:
            self.assertEqual(drop(kind, 1.0), -stock)           # 100 %: as before
            self.assertEqual(drop(kind, 1.0, True), -special)
            for f in (0.0, 0.33, 1.0, 2.0, 4.0):
                for size in (25, 50, 100, 200, 400):
                    for spec in (False, True):                  # a standing owner is outside of its reach
                        if kind == PU_HOLE:
                            reach = HOLE_RADIUS * 2.5 * f * (SPECIAL_K if spec else 1) + 0.6 * max(0, size / 100 - 1)
                        else:
                            reach = model.item_reach(kind, f, spec, size=size, corner=kind == PU_FAKE)
                            if kind == PU_BALL and not spec:     # (it flies away)
                                reach = min(reach, model.item_reach(kind, 1.0, size=size))
                        self.assertGreater(drop(kind, f, spec, size), reach + 0.35)

    def test_item_reach(self):
        # the game's at 100 %; a larger item reaches as much farther as it is drawn larger, so a kart
        # is hit when it touches it, at every size; 0 % never hits
        for kind in (PU_BALL, PU_FAKE, PU_XFIELD):
            half = ITEM_HALF[kind]
            stock = SPEC_LEN[kind][2]
            self.assertAlmostEqual(model.item_reach(kind, 1.0), stock)
            self.assertEqual(model.item_reach(kind, 0.0, True), 0.0)
            for f in (0.25, 1.0, 4.0):
                for spec in (False, True):
                    over = model.item_reach(kind, f, spec) - half * f * (SPECIAL_K if spec else 1)
                    self.assertTrue(0.6 < over < 0.81, (kind, f, spec, over))
                    if kind != PU_BALL and (f, spec) != (1.0, False):
                        for size in (50, 100, 200):         # the kart's front is 0.64 x its size ahead, its corner 0.85
                            over = model.item_reach(kind, f, spec, size) - half * f * (SPECIAL_K if spec else 1)
                            self.assertTrue(0.64 <= over / (size / 100) <= 0.85)
            # what items_on writes gives the same reach
            fx = {t: (mode, a, b) for mode, t, _, a, b in ITEM_FX if isinstance(t, tuple)}
            for spec in (False, True):                      # (a variant of 3 x f)
                mode, a, b = fx["km_lenx", kind]
                for f in (0.33, 1.0, 4.0):
                    grown = model.item_fx(mode, f * (SPECIAL_K if spec else 1), a=a, b=b)
                    if kind == PU_BALL:
                        self.assertAlmostEqual(stock + grown, model.item_reach(kind, f, spec))
                    else:                                   # cube_len's half side
                        self.assertAlmostEqual(half + grown, half * f * (SPECIAL_K if spec else 1))
                self.assertLess(model.item_fx(mode, 0.0, a=a, b=b), -100)

    def test_cube_gap(self):
        # the drawn square: its corner hits as its side does, whatever way it is turned
        gap = model.cube_gap
        self.assertAlmostEqual(gap((4.2 + 0.8, 0, 0), 4.2), 0)
        self.assertAlmostEqual(gap((4.2 + 0.8, 0, 4.2), 4.2), 0)       # beside the corner
        self.assertLess(gap((4.2 + 0.5, 0, 4.2 + 0.5), 4.2), 0)        # 6.65 from the middle: in front of the corner
        self.assertGreater(gap((4.2 + 0.6, 0, 4.2 + 0.6), 4.2), 0)
        self.assertAlmostEqual(gap((1.0, 0.285, 0), 0.35, 200), 0.65 - 1.6)   # a 200 % kart's middle is higher
        self.assertGreater(gap((0, 0, 0), -1000 + 0.35), 900)          # "Groesse" 0 %
        self.assertTrue(0 < BACK_GAP <= 0.2)

    def test_glow_uv(self):
        u, v, w, h = GLOW_UV                              # inside the white middle of trackline.png
        self.assertTrue(0.25 <= u and u + w <= 0.75 and w > 0)
        self.assertEqual((v, h), (0.0, 1.0))


@unittest.skipUnless(EXE, "no original exe on this PC (sandbox/local.json)")
class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import patch_200cc as p
        cls.p = p
        cls.data, cls.listing, cls.patches = p.patch_exe(EXE, (p.FACTOR_200, p.FACTOR_250), (p.PULL_200, p.PULL_250),
                                                         version="1.14")
        cls.labels = p.patch_exe.labels
        cls.by_va = {va: (orig, new) for va, orig, new, _ in cls.patches}

    def test_born(self):
        # every element with a grace for its owner gets its birth time: without it the Glibberkugel's
        # was what the memory held, and from then on (race clock) a special one hit its owner at once
        self.assertLessEqual(set(SPEC_LEN), set(ITEM_FACTOR))
        code = bytes(self.data)
        for kind, off in ITEM_FACTOR.items():
            off += ITEM_BIRTH
            store = bytes([0x89, 0x47, off]) if off < 0x80 else bytes([0x89, 0x87]) + struct.pack("<I", off)
            self.assertIn(bytes([0x83, 0xFB, kind, 0x75, len(store)]) + store, code, kind)

    def test_hole_look_sites(self):
        for va in (HOLE_GROW, HOLE_FACE, HOLE_ABOVE):
            orig, new = self.by_va[va]
            label = {HOLE_GROW: "hole_box", HOLE_FACE: "hole_face", HOLE_ABOVE: "hole_above"}[va]
            self.assertEqual(new[:5], b"\xE8" + struct.pack("<i", self.labels[label] - (va + 5)))
            self.assertEqual(new[5:], b"\x90" * (len(orig) - 5))

    def test_hud_times_keep_their_place(self):
        # The game places the times top right at the width - the x of the lap line, which hud_x moves: hud_speed puts the game's x back (1.14).
        at = lambda label, n: bytes(self.data)[(off := self.labels[label] - K.IMAGE_BASE - rva + raw):off + n]
        rva, raw = next((r, o) for name, r, _, o, _ in self.p.PE(self.data).sections() if name == K.SECTION_NAME)
        self.assertEqual(at("hud_x", 6), b"\x59\x68" + struct.pack("<f", K.HUD_TEXT_X / K.HUD_X_GAME))
        self.assertGreater(K.HUD_TEXT_X, K.HUD_X_GAME)
        done = at("hud_speed_done", 0x40)
        back = bytes.fromhex("61 68") + struct.pack("<f", 100.0) + bytes.fromhex("D9 04 24 D8 4C 24 20 D9 5C 24 24 83 C4 04 57 8D 4C 24 28 E9")
        self.assertIn(back, done)                                   # popad, slot 20h = 100.0 * the x scale (slot 1Ch), the displaced code
        # ... and the game's code there reads that slot behind a push: fsub [esp+24h]; the hook lies before it
        with open(EXE, "rb") as f:
            f.seek(0x4193B5 - K.IMAGE_BASE)
            self.assertEqual(f.read(9).hex(), "d944241855d8642424")
        self.assertEqual(bytes(self.data)[0x4193B5 - K.IMAGE_BASE:][:9].hex(), "d944241855d8642424")
        self.assertTrue(K.HUD_X_SITE < K.HUD_SPEED_HOOK < 0x4193B5)

    def test_allocators(self):
        for va, orig, kind, size in ITEM_ALLOCS:
            old, new = self.by_va[va]
            self.assertEqual(old, bytes.fromhex(orig))
            value = new[1] if new[0] == 0x6A else struct.unpack("<I", new[1:5])[0]
            self.assertEqual(value, size + ITEM_GROW)

    def test_calls_retargeted(self):
        p = self.p
        for va, _, _ in SPEC_GS_CALLS:
            old, new = self.by_va[va]
            self.assertEqual(old[0], 0xE8)
            self.assertEqual(va + 5 + struct.unpack("<i", old[1:5])[0], p.GS_GET)
        old, _ = self.by_va[p.HUD_ICON_CALL]
        self.assertEqual(p.HUD_ICON_CALL + 5 + struct.unpack("<i", old[1:5])[0], p.SPRITE_DRAW)
        for va in SPEC_LEN_SITES.values():
            self.assertIn(va, self.by_va)

    def test_life_hooks(self):
        for kind, va, orig, back in LIFE_HOOKS:
            old, new = self.by_va[va]
            self.assertEqual(old, bytes.fromhex(" ".join(h for h, _ in orig)))
            self.assertEqual(new[0], 0xE9)
            self.assertEqual(len(new), back - va)

    def test_land_air(self):
        # a kart set back (animation 20, no item hits it) lands after 0.05 s in the air, not 0.3 s
        from mhk2patch.consts import LAND_AIR_SITE, LAND_AIR_ADD, CAR_AIR
        old, new = self.by_va[LAND_AIR_SITE]
        self.assertEqual(old, b"\xD9\x86" + struct.pack("<I", CAR_AIR))
        self.assertEqual((new[0], new[5:]), (0xE8, b"\x90"))
        self.assertTrue(0 < LAND_AIR_ADD < 0.3)               # never with no time in the air

    def test_slow_throw(self):
        # thrown with "Reichweite" below 100 %, a normal ball or hole spares its owner at first too
        from mhk2patch.consts import ITEM_SPEED
        self.assertEqual(set(ITEM_SPEED), {PU_BALL, PU_HOLE})
        for kind in ITEM_SPEED:
            self.assertIn(("km_throw", kind), [t for _, t, _, _, _ in ITEM_FX])
            self.assertIn("spec_len%d_fresh" % kind, self.labels)

    def test_drop_sites(self):
        # no bubble any more: the draws of the elements and the kart and the race end's call are
        # the game's
        for va in (0x00455480, 0x00456120, 0x00456EC0, 0x004577C0, 0x0042E6BD, 0x00403999):
            self.assertNotIn(va, self.by_va)
        for va, kind, stock, special in SPEC_DROP:              # push <stock x>
            old, new = self.by_va[va]
            self.assertEqual(old, b"\x68" + struct.pack("<f", stock))
            self.assertEqual(new[0], 0xE9)

    def test_ball_room(self):
        # the game's branches: the front ball's je and the rear one's jne lead to BALL_MAKE / BALL_NONE
        front = bytes.fromhex(BALL_FRONT_ORIG)
        self.assertEqual(BALL_FRONT_JE + 2 + front[1], BALL_MAKE)
        rear = bytes.fromhex(BALL_ROOM_ORIG)
        self.assertEqual(rear[2:4], b"\x0F\x85")
        self.assertEqual(BALL_ROOM_HOOK + 8 + struct.unpack("<i", rear[4:8])[0], BALL_NONE)
        self.assertEqual(BALL_ROOM_HOOK + 8, BALL_MAKE)
        # patched: the front je goes to the hook, the hook jumps to ball_room
        old, new = self.by_va[BALL_FRONT_JE]
        self.assertEqual(old, front)
        self.assertEqual(BALL_FRONT_JE + 2 + new[1], BALL_ROOM_HOOK)
        old, new = self.by_va[BALL_ROOM_HOOK]
        self.assertEqual(old, rear)
        self.assertEqual(new[0], 0xE9)
        self.assertEqual(new[5:], b"\x90" * 3)
        self.assertEqual(BALL_ROOM_HOOK + 5 + struct.unpack("<i", new[1:5])[0], self.labels["ball_room"])

    def test_body_slots(self):
        old, new = self.by_va[BODY_SLOTS_SITE]
        self.assertEqual(old, bytes.fromhex("6A 64"))
        self.assertEqual(new, bytes([0x6A, BODY_SLOTS]))
        self.assertGreater(BODY_SLOTS + 4 - 50 - 34, 2 * BALL_RESERVE)     # 50 karts on Fabrik still fire balls

    def test_hit_stores(self):
        for va, kind, secs in ITEM_HIT_SITES:
            old, new = self.by_va[va]
            self.assertEqual(old, bytes.fromhex(ITEM_HIT_STORE) + struct.pack("<f", secs))
            self.assertEqual(new[0], 0xE8)
            self.assertEqual(new[5:], b"\x90" * 5)

    def test_hit_steps(self):
        for va, label in ((SPIN_STEP, "spin_step"), (HOLE_STEP, "hole_step"), (FALL_STORE, "fall_t"),
                          (HOLD_Y_SITES[0], "hold_y"), (HOLD_Y_SITES[1], "hold_y"), (XFIELD_FLAG_SITE, "xfield_flag"), (BORDER_SITE, "border_drop"), (KEY_SITE, "key_reset")):
            _, new = self.by_va[va]
            self.assertEqual(new[0], 0xE8)
            self.assertEqual(va + 5 + struct.unpack("<i", new[1:5])[0], self.labels[label])


if __name__ == "__main__":
    unittest.main()


class GridC(unittest.TestCase):
    """The grid's follow-up (2026-12-14, proposal C): the grid with "Anteil", "Spezial" and a button
    "Stärken" per item, the details page of one item or of "Alle Items"."""
    def test_rows(self):
        self.assertEqual(ITEMD_CELLS, 16)
        self.assertEqual(ROW_ITEMD_END, ROW_ITEM_CELL0 + 16)
        self.assertEqual(ROW_ITEM_ALL0, ROW_ITEM_LAST + 1)
        self.assertEqual(ROW_VALUE_LAST - ROW_ITEM_ALL0 + 1, len(ITEM_STR_COLS))
        self.assertEqual(ROW_ITEMX0, ROW_ROWS + 1)
        self.assertLessEqual(ROW_ITEMX0 + ITEMX_SLOTS, 0x80)
        # every strength cell is on exactly one item's page, in column order
        rows = [r for i in range(ITEMS_N) for r in itemx_rows(i)]
        self.assertEqual(sorted(rows), list(range(ROW_ITEMD_END, ROW_ITEM_LAST + 1)))
        for i in range(ITEMS_N):
            cols = [item_row_col(r) for r in itemx_rows(i)]
            self.assertEqual(cols, sorted(cols))
            self.assertTrue(cols)
        self.assertEqual(itemx_rows(5), (item_cell_row(2, 5), item_cell_row(5, 5), item_cell_row(7, 5)))  # Fakebox
        self.assertEqual(len(itemx_rows(ITEMX_ALL)), ITEMX_SLOTS)
        for row in itemx_rows(ITEMX_ALL):
            col = item_row_col(row)
            self.assertEqual(item_row_col(item_all_first(row)), col)
            self.assertEqual(ITEM_CELLS[item_all_first(row) - ROW_ITEM_CELL0], (col, ITEM_COL_ITEMS[col][0]))
        self.assertEqual(TXT_INFO[ROW_ITEM_ALL0 - 1:ROW_VALUE_LAST], tuple(TXT_ITEMD_INFO0 + item_row_col(r) for r in itemx_rows(ITEMX_ALL)))

    def test_items(self):
        # grid: 16 cells, 9 buttons, Zurück, the limit line, the explanation, 9 names, 3 heads, the title
        self.assertEqual(ITEMD_ITEM_STR0, 16)
        self.assertEqual(TUNE_LIMIT_ITEM["itemd"], 16 + ITEMD_ROWS + 5)     # ... and the five buttons
        self.assertEqual(ITEMD_ITEM_NAMES, TUNE_LIMIT_ITEM["itemd"] + 2)
        self.assertEqual(ITEMD_ITEM_TITLE, ITEMD_ITEM_NAMES + ITEMD_ROWS + ITEMD_HEADS)
        # details: 6 rows (an empty label where the item has fewer), Zurück, limit, explanation, 6 names, title
        self.assertEqual(TUNE_LIMIT_ITEM["itemx"], ITEMX_SLOTS + 1)
        self.assertEqual(ITEMX_ITEM_TITLE, ITEMX_ITEM_NAMES + ITEMX_SLOTS)
        self.assertLessEqual(ITEMX_SEL + 4, CH_DATA)

    def test_layout(self):
        # the last row ("Alle Items") about 20 units above the explanation, which ends above "Zurück"
        self.assertGreaterEqual(TUNE_Y_INFO["itemd"] - (ITEMD_Y0 + ITEMD_Y_STEP * ITEMX_ALL + 24), 20)
        self.assertLessEqual(TUNE_Y_INFO["itemd"] + 3 * 22, TUNE_Y_BACK - 20)
        self.assertEqual(ITEMD_X_COLS, tuple(sorted(ITEMD_X_COLS)))

    def test_model(self):
        std = list(item_std_values())
        self.assertEqual(model.share_pct([0] * 8, 3), None)
        shares = [20, 15, 10, 5, 15, 10, 15, 10]
        self.assertEqual([model.share_pct(shares, i) for i in range(8)], [20, 15, 10, 5, 15, 10, 15, 10])
        self.assertEqual(model.share_pct([10, 30, 0, 0, 0, 0, 0, 0], 0), 25)
        self.assertEqual(model.share_pct([1, 2, 0, 0, 0, 0, 0, 0], 0), 33)
        self.assertEqual(model.share_pct([1, 1, 1, 0, 0, 0, 0, 0], 0), 33)
        self.assertEqual(model.items_all_value(std, ITEM_COL_SIZE), 100)
        self.assertEqual(model.items_all_value(std, ITEM_COL_LIFE), 0)
        changed = list(std)
        changed[item_cell_row(ITEM_COL_HIT, 5) - ROW_ITEM_CELL0] = 50
        self.assertIsNone(model.items_all_value(changed, ITEM_COL_HIT))
        self.assertTrue(model.item_changed(changed, 5))
        self.assertTrue(model.item_changed(changed, ITEMX_ALL))
        self.assertFalse(model.item_changed(changed, 4))
        self.assertFalse(model.item_changed(std, ITEMX_ALL))
        # shares and specials do not count as strengths
        changed2 = list(std)
        changed2[0] = 50
        self.assertFalse(model.item_changed(changed2, 0))
        # "Alle Items" 200 % on Größe: every cell of the column
        cells = model.items_set_all(std, ITEM_COL_SIZE, 200)
        self.assertEqual(model.items_all_value(cells, ITEM_COL_SIZE), 200)
        self.assertEqual(sum(1 for a, b in zip(cells, std) if a != b), len(ITEM_COL_ITEMS[ITEM_COL_SIZE]))
        self.assertEqual(model.items_set_all(std, ITEM_COL_SIZE, 100), std)

    def test_tables_in_build(self):
        if EXE is None:
            self.skipTest("no original exe")
        import patch_200cc as p
        data, _, _ = p.patch_exe(EXE, (p.FACTOR_200, p.FACTOR_250), (p.PULL_200, p.PULL_250), version="1.14")
        labels, pe = p.patch_exe.labels, p.PE(data)

        def at(label, n):
            off = pe.va_to_off(labels[label])
            return data[off:off + n]
        tab = at("itemx_tab", 8 * ITEMD_ROWS)
        for i in range(ITEMD_ROWS):
            self.assertEqual(tuple(b for b in tab[8 * i:8 * i + 8] if b), itemx_rows(i))
            self.assertEqual(tab[8 * i + len(itemx_rows(i))], 0)
        n = len(ITEM_CELLS) + len(ITEM_STR_COLS)
        cells = at("itemd_cells", 2 * n)
        self.assertEqual(list(cells[0::2]), [c for c, _ in ITEM_CELLS] + list(ITEM_STR_COLS))
        rows = [struct.unpack("<4h", at("tune_rows", 8 * ROW_VALUE_LAST)[8 * r:8 * r + 8]) for r in range(ROW_VALUE_LAST)]
        self.assertEqual(rows[ROW_ITEM_CELL0 - 1:ROW_ITEM_LAST], [item_cell_table(cell) for cell in ITEM_CELLS])
        self.assertEqual(rows[ROW_ITEM_ALL0 - 1:], [FACTOR_ROW] * 5 + [LIFE_ROW, FACTOR_ROW])


class Rocket(unittest.TestCase):
    """The Lenkrakete's "Tempo" and its size ("Reichweite")."""
    def test_reach(self):
        self.assertEqual(model.rocket_reach(1), ROCKET_REACH)
        self.assertAlmostEqual(model.rocket_reach(0), ROCKET_KART)                # the kart's own half
        self.assertAlmostEqual(model.rocket_reach(3) - model.rocket_reach(2), ITEM_HALF[PU_MISSILE])   # its nose
        self.assertAlmostEqual(model.rocket_reach(1, 200) - model.rocket_reach(1), KITEM_KART)

    def test_rocket_never_slower_than_the_karts(self):
        """rocket_floor, rocket_lock: every "Tempo" at least the fastest kart's top speed; up to 150 cc one of 100 % as in the game."""
        presets = dict(model.TUNE_PRESETS)
        for cls, values in [(c, model.class_values(c)) for c in range(5)] + [(5, list(v[:8])) for v in presets.values()]:
            for karts in ([(0, 100)], [(0, 100)] + [(c, 200) for c in range(1, 7)]):
                fastest = max(model.top_speed(model.equal_values(values, t), c) for c, t in karts)
                last = 0
                for tempo in (0, 0.1, 0.5, 1, 2, 12):
                    free, locked = (model.rocket_speed(values, cls, tempo, karts, locked=x) for x in (False, True))
                    self.assertGreaterEqual(free, fastest)
                    self.assertGreaterEqual(locked, free)
                    self.assertGreaterEqual(free, last)
                    last = free
        for cls in range(3):
            for thrower in (0, 80):                    # (a thrower down a hill with a Turbodose changes nothing either)
                self.assertEqual([model.rocket_speed(model.class_values(cls), cls, 1, thrower=thrower, locked=x) for x in (False, True)], [70, 90])
        self.assertEqual(model.rocket_speed(model.class_values(2), 2, 0.5, thrower=60), 60)
        self.assertAlmostEqual(model.rocket_speed(model.class_values(4), 4, 2), 2 * model.rocket_speed(model.class_values(4), 4, 1))

    def test_steps(self):
        """As in the game: one update; faster or smaller: no step longer than ROCKET_STEP(_SMALL), so it cannot jump a kart."""
        self.assertEqual(model.rocket_steps(90, 1 / 60, 1, 1), 1)
        self.assertEqual(model.rocket_steps(63, 1 / 60, 63 / 70, 1), 1)               # lifted to the karts' speed (rocket_floor)
        self.assertEqual(model.rocket_steps(45, 1 / 60, 0.5, 3), 1)
        for fps in (60, 200):
            for tempo in (1.25, 2, 4, 12):
                for f in (0.25, 1, 12):
                    way = 90 * 1.545 * tempo / fps
                    step = ROCKET_STEP_SMALL if f < 1 else ROCKET_STEP
                    n = model.rocket_steps(90 * 1.545 * tempo, 1 / fps, tempo, f)
                    self.assertLess(n, ROCKET_STEPS_MAX)
                    self.assertLessEqual(way / n, step)
                    self.assertLess(way / n, 2 * model.rocket_reach(f))

    def test_both_speeds(self):
        cell = (ITEM_COL_SPEED, PU_MISSILE)
        self.assertEqual({fx[1] for fx in ITEM_FX if fx[2] == cell}, {GS_ROCKET_SPEED, GS_ROCKET_LOCKED})
        self.assertEqual(item_cell_table(cell), FACTOR_ROW)


class Seconds(unittest.TestCase):
    """"Dauer" in hundredths of a second, "Alle Items" in % of each item's own time; "Treffer" in % with the
    game's times in its explanation."""
    OLD = [100 if c in ITEM_FACTOR_COLS else 0 for c, _ in ITEM_CELLS]       # the cells of "Standard" in %

    def test_rows(self):
        self.assertEqual({c for c, _ in ITEM_SECS_STD}, {ITEM_COL_DUR})
        for item in ITEM_COL_ITEMS[ITEM_COL_HIT]:
            self.assertEqual(item_cell_table((ITEM_COL_HIT, item)), FACTOR_ROW)
        for (col, item), std in ITEM_SECS_STD.items():
            self.assertEqual(item_cell_table((col, item)), (0, 12 * std, ITEM_SECS_STEP[col], std))
            for pct in range(0, 401, 25):                # no rounding, both ways
                self.assertEqual(item_from_pct((col, item), pct) * 100, std * pct)
                self.assertEqual(item_pct((col, item), item_from_pct((col, item), pct)), pct)

    def test_presets(self):
        std, strong, weak, chaos = (item_preset_values(k) for k in (ITEMS_STD, 5, 6, 7))
        self.assertEqual([p[0] for p in ITEM_PRESETS[4:7]], ["ip_strong", "ip_weak", "ip_chaos"])
        for cell, s, up, down, c in zip(ITEM_CELLS, std, strong, weak, chaos):
            if cell in ITEM_SECS_STD:
                self.assertEqual((s, up, down), (ITEM_SECS_STD[cell], 4 * s, s / 4))
                self.assertEqual(c * 100, s * 150)
        for values, pcts in ((std, (100, 100)), (strong, (400, 200)), (weak, (25, 25)), (chaos, (150, 50))):
            self.assertEqual(tuple(model.items_all_value(values, c) for c in (ITEM_COL_DUR, ITEM_COL_HIT)), pcts)

    def test_convert(self):
        self.assertEqual(model.items_convert(self.OLD), list(item_std_values()))
        for pct in range(0, 401, 25):                    # every old cell keeps its effect exactly
            old = [pct if cell[0] in range(2, ITEM_COL_LIFE) else 5 for cell in ITEM_CELLS]
            for cell, v in zip(ITEM_CELLS, model.items_convert(old)):
                if cell in ITEM_SECS_STD:
                    self.assertEqual(v / ITEM_SECS_STD[cell], pct / 100)
                else:
                    self.assertEqual(v, pct if cell[0] in range(2, ITEM_COL_LIFE) else 5)
            # ITM5: "Treffer" in hundredths of a second (here the % of a preset), the rest as it is
            old5 = [pct * ITEM5_HIT_STD[i] // 100 if c == ITEM_COL_HIT else 7 for c, i in ITEM_CELLS]
            self.assertEqual(model.items_convert(old5, ITEMS5_OLD), [pct if c == ITEM_COL_HIT else 7 for c, _ in ITEM_CELLS])
        # ITM6, ITM7: the 36 cells as they are, "Tempo" (there 0) 100 %
        for mark in (ITEMS6_OLD, ITEMS7_OLD):
            self.assertEqual(model.items_convert(list(range(ITEM_CELLS_36)) + [0], mark), list(range(ITEM_CELLS_36)) + [100])
        self.assertEqual(model.items_convert(list(range(ITEM_CELLS_36 + 1)), ITEMS8_OLD), list(range(ITEM_CELLS_36 + 1)))      # ITM8: as they are
        # its steps of 0.5 s in between go to the nearest 25 %
        for item, v, want in ((0, 50, 25), (0, 350, 125), (0, 1200, 400), (4, 150, 125), (4, 500, 400), (6, 250, 125), (6, 0, 0)):
            old5 = [v if c == ITEM_COL_HIT and i == item else 0 for c, i in ITEM_CELLS]
            self.assertEqual(sum(model.items_convert(old5, ITEMS5_OLD)), want)

    def test_step(self):
        def walk(row, way, start=None):
            values = list(item_std_values())
            if start is not None:
                values[row - ROW_ITEM_CELL0] = start
            out = []
            while True:
                k = row - ROW_ITEM_CELL0
                new = model.item_step(row, values, way)
                if new == values[k]:
                    return out
                out.append(new)
                values[k] = new
        for cell, std in ITEM_SECS_STD.items():
            row, step = item_cell_row(*cell), ITEM_SECS_STEP[cell[0]]
            self.assertEqual((walk(row, 1)[-1], walk(row, -1)[-1]), (12 * std, 0))
            self.assertIn(std, walk(row, 1, 0))          # the game's value is a step from both ends
            self.assertIn(std, walk(row, -1, 4 * std))
            self.assertTrue(all(v % step == 0 for v in walk(row, 1, 0) + walk(row, -1, 4 * std)))
        turbo = item_cell_row(ITEM_COL_DUR, 7)
        self.assertEqual(walk(turbo, 1, 750)[0], 800)    # a value of a preset goes on to the next second
        self.assertEqual(walk(turbo, -1, 750)[0], 700)
        self.assertEqual(walk(item_cell_row(ITEM_COL_HIT, PU_HOLE), 1, 0), list(range(25, 401, 25)) + list(range(500, 1201, 100)))
        self.assertEqual(walk(item_cell_row(ITEM_COL_HIT, PU_HOLE), -1, 1200),
                         list(range(1100, 399, -100)) + list(range(375, -1, -25)))
        # until the variants are open the pages stop at 4 x the game's value
        size, values = item_cell_row(ITEM_COL_SIZE, PU_HOLE), list(item_std_values())
        for start, way, want in ((375, 1, 400), (400, 1, 400), (400, -1, 375), (900, -1, 400)):
            values[size - ROW_ITEM_CELL0] = start
            self.assertEqual(model.item_step(size, values, way, locked=True), want)
        # the other cells as before: plain steps
        self.assertEqual(walk(item_cell_row(ITEM_COL_SIZE, PU_HOLE), -1), [75, 50, 25, 0])
        self.assertEqual(walk(item_cell_row(ITEM_COL_SHARE, 0), 1), list(range(5, 101, 5)))
        self.assertEqual(walk(item_cell_row(ITEM_COL_LIFE, PU_HOLE), 1), list(range(5, 61, 5)))

    def test_all_items(self):
        for col in ITEM_STR_COLS:
            row = ROW_ITEM_ALL0 + ITEM_STR_COLS.index(col)
            values, seen = list(item_std_values()), []
            for way in (-1, 1):
                for _ in range(30):
                    values = model.items_set_all(values, col, model.item_step(row, values, way))
                    self.assertIsNotNone(model.items_all_value(values, col))      # never "verschieden" after a step
                    seen.append(model.items_all_value(values, col))
            self.assertEqual(sorted(set(seen)), list(range(0, 61, 5)) if col == ITEM_COL_LIFE else list(range(0, 401, 25)) + list(range(500, 1201, 100)))
        # one item differs: "verschieden", a step sets one % for all from the first item's
        for start, way, want in ((100, 1, 25), (100, -1, 0), (900, 1, 125), (900, -1, 100), (800, 1, 125)):
            values = list(item_std_values())
            values[ITEM_CELLS.index((ITEM_COL_DUR, 2))] = start
            values[ITEM_CELLS.index((ITEM_COL_DUR, 7))] = 600
            self.assertIsNone(model.items_all_value(values, ITEM_COL_DUR))
            self.assertEqual(model.item_step(ROW_ITEM_ALL0 + ITEM_STR_COLS.index(ITEM_COL_DUR), values, way), want)
        # no value a step can reach on the first item lies between a multiple of 25 % and the next whole %
        for cell in ((ITEM_COL_DUR, 2),):
            for v in range(0, 4 * ITEM_SECS_STD[cell] + 1, ITEM_SECS_STEP[cell[0]]):
                if item_pct(cell, v) % 25 == 0:
                    self.assertEqual(item_from_pct(cell, item_pct(cell, v)), v)

    def test_texts(self):
        for value, de in ((128, "1.3 s"), (64, "0.6 s"), (512, "5.1 s"), (750, "7.5 s"), (6000, "60 s"), (0, "0 s"),
                          (125, "1.3 s"), (2000, "20 s")):
            self.assertEqual(secs_text(value), de)
            whole, tenth = model.item_secs(value)
            self.assertEqual(de, "%d.%d s" % (whole, tenth) if tenth else "%d s" % whole)
        for lang, dur in (("de", "Dauer"), ("en", "Time")):
            t = dict(text_overrides(lang))
            self.assertEqual(t[TXT_ITEMD_SECS[ITEM_COL_DUR]], dur + ": %s")
            self.assertEqual(set(TXT_ITEMD_TIME_INFO), {c for c in ITEM_CELLS if c[0] in (ITEM_COL_DUR, ITEM_COL_HIT)})
            for cell, text in TXT_ITEMD_TIME_INFO.items():
                self.assertEqual(TXT_INFO[item_cell_row(*cell) - 1], text)
                self.assertNotIn("{", t[text])
                self.assertLessEqual(t[text].count("<br>"), 2)
            for cell, std in ITEM_SECS_STD.items():
                self.assertIn(">%s: " % secs_text(std), t[TXT_ITEMD_TIME_INFO[cell]])
                self.assertNotIn("%", t[TXT_ITEMD_TIME_INFO[cell]])
                self.assertIn(secs_text(std), t[TXT_ITEMD_INFO0 + ITEM_COL_DUR])     # "Alle Items": each item's time
            # "Treffer": 100 % as the range over the characters
            for item, de in ((0, "1.8 bis 3 s"), (1, "1.8 bis 3 s"), (4, "1.1 bis 1.4 s"), (5, "1.8 bis 3 s"), (6, "2 s")):
                times = [model.hit_seconds(item, 1.0, char) for char in range(7)]
                self.assertEqual(hit_range((item,)), (round(100 * min(times)), round(100 * max(times))))
                want = de if lang == "de" else de.replace(",", ".").replace("bis", "to")
                self.assertIn("100 %: ", t[TXT_ITEMD_TIME_INFO[(ITEM_COL_HIT, item)]])
                self.assertIn(", " + want, t[TXT_ITEMD_TIME_INFO[(ITEM_COL_HIT, item)]])
            self.assertIn("1.1 bis 3 s" if lang == "de" else "1.1 to 3 s", t[TXT_ITEMD_INFO0 + ITEM_COL_HIT])
