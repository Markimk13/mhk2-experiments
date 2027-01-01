"""The keys R (a value at random), Entf (its default) and C (the value for the whole column) on the pages of the settings (1.14, #41, payload/hotkeys.py), in a test
build without keys, focus or mouse of the user. Belongs in sandbox/tools/.

usage: hotkeys_test.py <out dir> [rows] [presets] [figuren] [items] [vars[item]] [whole] [lists] [off] [hint] [same[kind]] [hintv] [column] [look]
                                                                                      (default: all but look)
  rows    every value row of the four tabs and of the tuning values: R gives another value of hot_values, Entf the
          default, nothing else changes; both keys at once; a key held
  presets the rows of a preset on the tabs, "Geändert" stays among them
  figuren, items  the same for every cell of the tables; the strengths of "Alle Items"
  vars    every cell of an item's variants, "Löschen", "Neue Variante", "Zurück" (items 4, 0 and 7, or vars4: one of them)
  whole   on tabs and buttons: the whole tab, with the question and where the cursor is afterwards; the edit pages
  lists   the three lists of presets
  off     the name page, the question, the championship page, the main menu; rows that the walkthrough has not opened
  hint    on every item of the tabs and the lists: the hint under the title says what R and Entf really do there; every step
          of the walkthrough
  same    the same on the edit pages (sametune, samefigl, sameitml: one of them), for a base that is built-in, own, gone; Entf on
          every value, Entf on a button and "Zurücksetzen" bring the same values
  hintv   the hint on the variants and the strengths
  column  C in every column of "Fahrer", the grid of "Items" and the variants: that value in all its cells, nothing else; its
          hint; no C on "Aus", "Auto", a look, a name, a single variant, buttons, the tabs, the lists, the tuning values
  look    pictures of every page with the hint (MHK2_GAME=game_en for the English ones)"""
import os
import re
import struct
import sys
import time

_here = os.path.dirname(os.path.abspath(__file__))
for _p in (os.environ.get("MHK2_TOOLS"), _here, os.path.join(os.getcwd(), "sandbox", "tools")):
    if _p and os.path.exists(os.path.join(_p, "classtest.py")):
        sys.path.insert(0, _p)
        break

import classtest as C   # noqa: E402
import gametexts   # noqa: E402
import own_slots as S   # noqa: E402
import mhk2patch.consts as Q   # noqa: E402
from mhk2patch import model as M   # noqa: E402
from mhk2patch import texts as TX   # noqa: E402

check = S.check
R, DEL, COL = (1 << bit for bit in Q.HOT_KEYS)
ROWS = [r for r in range(1, Q.ROW_ROWS + 1) if not Q.ROW_ITEM_ALL0 <= r <= Q.ROW_VALUE_LAST and (r <= Q.ROW_ITEM_LAST or r >= Q.ROW_ITEM_ALL0)]
TABS = tuple(Q.TAB_ITEM0)
STD = {Q.ROW_OPP: Q.OPP_STANDARD, Q.ROW_NEW: 0, Q.ROW_KARTS: Q.KARTS_STOCK, Q.ROW_STARTPOS: 0, Q.ROW_ITEM_RESPAWN: Q.RESPAWN_STD, Q.ROW_ITEM_SPECIAL: 0,
       Q.ROW_LAPS: Q.LAPS_STD, Q.ROW_TRACK_GRAV: Q.TRACK_GRAV_STD, Q.ROW_ROUTES: 0, Q.ROW_SIZE_ALL: 100, **dict.fromkeys(Q.ITEMS_ALL_ROWS, 100), **dict(zip(Q.RESET_ROWS, Q.RESET_DEFAULTS))}


def tap(g, bits, t=0.05, wait=0.14):
    g.write(Q.REP_INJ, struct.pack("<I", bits))
    time.sleep(t)
    g.write(Q.REP_INJ, struct.pack("<I", 0))
    time.sleep(wait)


def cursor(g, item):
    g.write(g.menu + 0x148, struct.pack("<i", item))
    time.sleep(0.06)


def moved_off(g, item):
    """A hidden row or a grey button (a label) loses the selection at once to an item that takes it (sel_fix, 1.14)."""
    cursor(g, item)
    return C.sel(g) != item and S.raw(g)[C.sel(g)][0] in (1, 3)


def v(g, off):
    return C.gp_i32(g, off)


def value(g, row):
    x = v(g, Q.row_offset(row))
    if row >= Q.ROW_CHAR_STR and row <= Q.ROW_STR_DU:
        return x >> 8 & 255
    return x & 255 if Q.ROW_CHAR_SIZE <= row <= Q.ROW_SIZE_DU else x


def state(g):
    """Every setting: per row its value, the variants."""
    return {**{r: value(g, r) for r in ROWS}, "block": g.read(g.gp + Q.var_block(0), Q.VAR_BLOCK),
            "names": g.read(g.gp + Q.vname_item(0, 0), Q.VNAME_SET) + g.read(g.gp + Q.vname0_item(0, 0), Q.VNAME0_SET)}


def diff(a, b):
    return {k: (a[k], b[k]) for k in a if a[k] != b[k]}


def start(cls=5, tour=True):
    C.restore()
    g = C.G.Game(C.NEW_EXE)
    C.set_i32(g, 0x10, cls)
    C.set_i32(g, C.UNLOCKED, 5)
    if tour:
        g.write(g.gp + Q.TOUR_MARK, struct.pack("<4I", Q.TOUR_MAGIC, Q.TOUR_STEPS, Q.TOUR_DONE_ALL, 0))
    g.page(C.PAGE_CHAMP)
    time.sleep(0.8)
    return g


def page(g, n):
    g.page(n)
    time.sleep(0.4)


def one(g, item, row, std, name, draws=3):
    """R draws and Entf on the item that shows the row: only this value, from its values, always another one."""
    wrong, values = [], Q.hot_values(row)
    cursor(g, item)
    for _ in range(draws):
        before = state(g)
        tap(g, R)
        now = state(g)
        d = diff(before, now)
        if set(d) != {row} or now[row] not in values or C.sel(g) != item:
            wrong.append(("R", d, C.sel(g)))
    before = state(g)
    tap(g, DEL)
    now = state(g)
    if now[row] != std or set(diff(before, now)) - {row}:
        wrong.append(("Entf", std, diff(before, now)))
    if wrong:
        check("%s, row %d (item %d)" % (name, row, item), wrong, [])
    return not wrong


def preset_no(name):
    return [n for n, _ in Q.TUNE_PRESETS].index(name)


def put_tune(g, n):
    for k, x in enumerate(Q.TUNE_PRESETS[n][1]):
        C.set_i32(g, Q.TUNE_VALUES + 4 * k, x)
    C.set_i32(g, Q.TUNE_LAST, n)


def put_list(g, kind, entry):
    L = S.List(kind)
    L.put(g, L.preset_values(entry))
    C.set_i32(g, L.preset_off, entry)
    C.set_i32(g, L.last, entry)
    C.set_i32(g, Q.PERCHAR_VALUE if L.F else Q.ITEM_PERITEM_VALUE, 1)
    if not L.F:
        g.write(g.gp + Q.var_block(0), bytes(Q.VAR_BLOCK))
    return list(L.preset_values(entry))


def shot(g, out, name):
    g.shot(os.path.join(out, name + ".png"))


def test_rows(out):
    g = start()
    try:
        C.set_i32(g, Q.PERCHAR_VALUE, 0)
        C.set_i32(g, Q.ITEM_PERITEM_VALUE, 0)
        for name, n, rows in (("Gegner", Q.PAGE_OPP, Q.OPP_ITEM_ROWS), ("Items", Q.PAGE_ITEMS, Q.ITEMS_ITEM_ROWS), ("Strecke", Q.PAGE_RESET, Q.TRACK_ROWS)):
            page(g, n)
            todo = [(i, r) for i, r in enumerate(rows) if Q.hot_values(r)]
            ok = [one(g, i, r, STD[r], name, 8) for i, r in todo]
            check("%s: R (8 times) and Entf on %d rows" % (name, len(ok)), all(ok))
        # the tuning values: of the preset they came from
        for preset in ("Rakete", "250 cc"):
            n = preset_no(preset)
            put_tune(g, n)
            page(g, Q.PAGE_KART)
            ok = [one(g, k, k + 1, Q.TUNE_PRESETS[n][1][k], preset, 5) for k in range(8)]
            check("tuning values of %s: R (5 times) and Entf on 8 rows" % preset, all(ok))
        cursor(g, 0)
        tap(g, R)
        shot(g, out, "rows_kart")
        check("R: the values are changed ones, as after right", v(g, Q.TUNE_LAST), preset_no("250 cc"))
        before = state(g)
        tap(g, R | DEL)
        check("both keys at once: nothing", diff(before, state(g)), {})
        tap(g, R, 1.5)
        a = state(g)
        time.sleep(0.3)
        check("R held for 1.5 s: one new value, then none", (set(diff(before, a)), diff(a, state(g))), ({1}, {}))
        tap(g, DEL)                                     # held: a draw per frame would leave the value moving
        seen = set()
        g.write(Q.REP_INJ, struct.pack("<I", R))
        for _ in range(40):
            time.sleep(0.03)
            seen.add(value(g, 1))
        g.write(Q.REP_INJ, struct.pack("<I", 0))
        check("... %d values seen while held" % len(seen), len(seen) <= 2)
    finally:
        g.kill()
        C.restore()


def test_presets(out):
    """The rows of the presets on the tabs."""
    g = start()
    try:
        put_tune(g, preset_no("250 cc"))
        page(g, Q.PAGE_ERW)
        cursor(g, 0)
        for k in range(4):
            before = state(g)
            tap(g, R)
            now = state(g)
            check("Tuning, R on Vorlage: a built-in preset, another one, nothing else (%d)" % v(g, Q.TUNE_LAST),
                  (tuple(now[r] for r in range(1, 9)) in [tuple(x[:8]) for _, x in Q.TUNE_PRESETS], 0 < len(diff(before, now)), set(diff(before, now)) <= set(range(1, 9)), C.sel(g)),
                  (True, True, True, 0))
        shot(g, out, "rows_tuning")
        tap(g, DEL)
        check("... Entf: 250 cc", [value(g, r) for r in range(1, 9)], list(Q.TUNE_PRESETS[Q.TUNE_PRESET_DEFAULT][1][:8]))
        for kind, n, item, switch in (("figl", Q.PAGE_OPP, Q.OPP_ITEM_PERCHAR, Q.PERCHAR_VALUE), ("itml", Q.PAGE_ITEMS, Q.ITEMS_ITEM_PERITEM, Q.ITEM_PERITEM_VALUE)):
            L = S.List(kind)
            C.set_i32(g, switch, 0)
            page(g, n)
            cursor(g, item)
            tap(g, DEL)
            check("%s: Entf on the row while it is off: off" % kind, (v(g, switch), C.sel(g)), (0, item))
            for _ in range(5):
                before, rest = v(g, L.preset_off), {k: x for k, x in state(g).items() if k in (Q.ROW_KARTS, Q.ROW_ITEM_RESPAWN, *Q.TRACK_ROWS)}
                tap(g, R, wait=0.3)
                now = v(g, L.preset_off)
                check("%s: R on the row: on, another built-in preset (%d -> %d), its values, the other rows stay" % (kind, before, now),
                      (v(g, switch) != 0, now != before and now in range(1, L.std + 100), L.get(g) == list(L.preset_values(now)),
                       {k: state(g)[k] for k in rest}, C.sel(g)), (True, True, True, rest, item))
            shot(g, out, "rows_" + kind)
            L.put(g, L.preset_values(L.std))            # changed values: kept, as when left and right leave them
            C.set_i32(g, L.last, L.std)                 # (behind the first preset, "Standard")
            C.set_i32(g, L.preset_off, 0)
            C.set_i32(g, L.values0 + 4 * L.k, L.get(g)[L.k] + 5)
            mine = L.get(g)
            tap(g, R, wait=0.3)
            check("%s: R over changed values: a preset" % kind, (v(g, L.preset_off) > 0, L.get(g) != mine), (True, True))
            # ... and "Geändert" still in the row, right behind "Standard": left of every preset R draws but "Standard" itself
            drawn = v(g, L.preset_off)
            for _ in range(20):
                C.press(g, "right" if drawn == L.std else "left", item)
                if v(g, L.preset_off) == 0 or not v(g, switch):
                    break
            check("... %s of preset %d the changed ones come again" % ("right" if drawn == L.std else "left", drawn), (v(g, L.preset_off), L.get(g)), (0, mine))
            C.press(g, "left", item)
            check("... left of them Standard", (v(g, switch) != 0, v(g, L.preset_off)), (True, L.std))
            C.press(g, "right", item)
            check("... right of Standard the changed ones", (v(g, L.preset_off), L.get(g)), (0, mine))
            tap(g, DEL, wait=0.3)
            check("%s: Entf on the row: off" % kind, (v(g, switch), C.sel(g), L.get(g) == mine), (0, item, True))
    finally:
        g.kill()
        C.restore()


def test_figuren(out):
    g = start()
    try:
        for entry in (Q.CHARS_STD, 5):
            base = put_list(g, "figl", entry)
            page(g, Q.PAGE_CHARS)
            ok = []
            for i, r in enumerate(Q.CHARS_ITEM_ROWS):
                k = (r - Q.ROW_CHAR_TEMPO) if r < Q.ROW_CHAR_STR else (r - Q.ROW_CHAR_STR + Q.ROW_CHAR_SIZE - Q.ROW_CHAR_TEMPO)
                std = base[k] >> 8 if r >= Q.ROW_CHAR_STR else base[k] & 255 if r >= Q.ROW_CHAR_SIZE else base[k]
                ok.append(one(g, i, r, std, "Fahrer", 2))
            check("Fahrer, preset %d: R and Entf in %d cells" % (entry, len(ok)), all(ok))
            check("... every value back: the preset again", v(g, Q.CHARS_PRESET_VALUE), entry)
            cursor(g, 9)
            tap(g, R)
            check("... after R: Geändert", v(g, Q.CHARS_PRESET_VALUE), 0)
        shot(g, out, "cells_figuren")
    finally:
        g.kill()
        C.restore()


def test_items(out):
    g = start()
    try:
        for entry in (Q.ITEMS_STD, 3):
            base = put_list(g, "itml", entry)
            page(g, Q.PAGE_ITEMD)
            ok = []
            for i in range(Q.ITEMS_N):                   # (the column "Spezial" is not shown once the variants are open)
                ok.append(one(g, i, Q.ROW_ITEM_CELL0 + i, base[i], "Items", 3))
            check("Items, preset %d: R and Entf on %d shares" % (entry, len(ok)), all(ok))
            check("... the preset again", v(g, Q.ITEM_PRESET_VALUE), entry)
        # an own preset is the default of its cells
        L = S.List("itml")
        mine = list(L.preset_values(Q.ITEMS_STD))
        mine[2] = 35
        L.fill(g, 0, mine, b"Mix")
        L.put(g, mine)
        C.set_i32(g, L.preset_off, Q.LIST_OWN0 if hasattr(Q, "LIST_OWN0") else 0x20)
        C.set_i32(g, L.last, Q.LIST_OWN0 if hasattr(Q, "LIST_OWN0") else 0x20)
        page(g, Q.PAGE_ITEMD)
        check("Items, an own preset: its value comes back", one(g, 2, Q.ROW_ITEM_CELL0 + 2, 35, "own", 2))
        shot(g, out, "cells_items")
        # a cell reached by keys (closed), and one that is open
        cursor(g, 0)
        C.press(g, "select")
        gs = lambda: struct.unpack("<i", g.read(C.km_field("km_gstate"), 4))[0]
        for _ in range(2):
            before, was = state(g), gs()
            tap(g, R)
            check("R in a cell that is %s: it stays so" % ("open" if was == Q.GRID_OPEN else "closed"), (set(diff(before, state(g))), gs(), C.sel(g)), ({Q.ROW_ITEM_CELL0}, was, 0))
            C.press(g, "select")
        # "Alle Items": the strengths of every item
        base = put_list(g, "itml", 3)
        g.write(Q.ITEMX_SEL, struct.pack("<i", Q.ITEMX_ALL))
        page(g, Q.PAGE_ITEMX)
        cols = [c for c in Q.ITEM_STR_COLS]
        for k, col in enumerate(cols):
            mine = {Q.ROW_ITEM_CELL0 + n for n, (c, _) in enumerate(Q.ITEM_CELLS) if c == col}
            cursor(g, k)
            wrong = []
            for _ in range(3):
                before = state(g)
                tap(g, R)
                now = state(g)
                if not set(diff(before, now)) or set(diff(before, now)) - mine:
                    wrong.append(diff(before, now))
                for r in mine:
                    top = Q.item_cell_table(Q.ITEM_CELLS[r - Q.ROW_ITEM_CELL0])
                    if not top[0] <= now[r] <= top[1] or top[3] and now[r] > 4 * top[3] * 1.01:
                        wrong.append((r, now[r]))
            before = state(g)
            tap(g, DEL)
            now = state(g)
            if [now[r] for r in mine] != [base[r - Q.ROW_ITEM_CELL0] for r in mine] or set(diff(before, now)) - mine:
                wrong.append(("Entf", diff(before, now)))
            check("Alle Items, column %d (%d items): R and Entf" % (col, len(mine)), wrong, [])
        shot(g, out, "cells_all")
        cursor(g, 0)
        tap(g, R)
        cursor(g, 1)
        tap(g, R)
        page(g, Q.PAGE_ITEMD)
        cursor(g, Q.ITEMD_ITEM_STR0 + Q.ITEMX_ALL)
        before = state(g)
        tap(g, R)
        check("the grid's button Stärken: R does nothing", diff(before, state(g)), {})
        tap(g, DEL, wait=0.3)
        check("... Entf: the strengths of all items", (S.List("itml").get(g), C.sel(g), g.menu_state()), (base, Q.ITEMD_ITEM_STR0 + Q.ITEMX_ALL, Q.PAGE_ITEMD))
    finally:
        g.kill()
        C.restore()


def variants(g, item):
    data = g.read(C.km_field("km_vpage"), Q.VAR_W)
    out = []
    for n in range(struct.unpack_from("<I", data)[0]):
        f = struct.unpack_from("<6i", data, 4 + Q.VAR_V * n)
        out.append((f[0], f[1], tuple(f[2:2 + len(Q.var_cells(item))])))
    return out


def stored(g, item):
    cells = [v(g, Q.ITEM_CELL_VALUES + 4 * k) for k in range(len(Q.ITEM_CELLS))]
    return M.var_load(cells, g.read(g.gp + Q.var_block(0), Q.VAR_BLOCK), item)


def test_vars(out, only=(4, 0, 7)):
    g = start()
    try:
        for item, entry in ((4, Q.ITEMS_STD), (0, 3), (7, 6)):
            if item not in only:
                continue
            base = M.var_load(put_list(g, "itml", entry), bytes(Q.VAR_BLOCK), item)
            g.write(Q.ITEMX_SEL, struct.pack("<i", item))
            page(g, Q.PAGE_VARS)
            C.press(g, "select", Q.VARS_ITEM_NEW)         # a third variant that the preset does not have
            cells = Q.var_cells(item)
            wrong, n = [], 0
            for var in range(3):
                for row in range(Q.VARS_COLS):
                    cell = Q.VARS_COLS * var + row
                    cursor(g, cell)
                    if row == Q.VARS_COL_DEL or row >= Q.VARS_COL_STR + len(cells):
                        before = (state(g), variants(g, item))
                        tap(g, R)
                        tap(g, DEL)
                        if (state(g), variants(g, item)) != before:
                            wrong.append((cell, "not a value, but changed"))
                        continue
                    n += 1
                    draws = Q.HOT_VALUES[Q.HOT_LOOK - 1 + row] if row < Q.VARS_COL_STR else Q.hot_values(Q.ROW_ITEM_CELL0 + cells[row - Q.VARS_COL_STR])
                    get = lambda x: (Q.VAR_LOOKS.index(x[var][1] & 0xFF), x[var][0], Q.var_num(x[var][1]), *x[var][2])[row]
                    rest = lambda x: [(0 if row == 1 and k == var else c, (0 if row == 0 and k == var else look & 0xFF, 0 if row == Q.VARS_COL_NUM and k == var else Q.var_num(look)),
                                       tuple(0 if k == var and row == Q.VARS_COL_STR + s else z for s, z in enumerate(st))) for k, (c, look, st) in enumerate(x)]
                    for key in (R, R, DEL):
                        a, sa = variants(g, item), state(g)
                        tap(g, key)
                        b, sb = variants(g, item), state(g)
                        if key == DEL:
                            new = (Q.VAR_LOOKS.index(Q.VAR_LOOK_STD), Q.VAR_SHARE_NEW, 1, *base[0][2])[row]
                            want = get(base) if var < len(base) else new
                            ok = get(b) == want
                        else:
                            ok = get(b) in draws and get(b) != get(a)
                        others = {k for k in diff(sa, sb) if k != "block"} - {Q.ROW_ITEM_CELL0 + cells[row - Q.VARS_COL_STR] if row >= Q.VARS_COL_STR else 0, Q.ROW_ITEM_CELL0 + Q.ITEMS_N + item}
                        if not ok or rest(a) != rest(b) or stored(g, item) != b or others or C.sel(g) != cell:
                            wrong.append((var, row, "Entf" if key == DEL else "R", a, b, others))
            check("item %d, preset %d: %d cells of three variants" % (item, entry, n), wrong[:3], [])
            shot(g, out, "vars_%d" % item)
            cursor(g, Q.VARS_ITEM_NEW)
            before = state(g)
            tap(g, R)
            check("... R on Neue Variante: nothing", diff(before, state(g)), {})
            tap(g, DEL, wait=0.3)
            check("... Entf on it: the item as in the preset, the preset again", (variants(g, item), v(g, Q.ITEM_PRESET_VALUE), g.menu_state(), C.sel(g)),
                  (base, entry, Q.PAGE_VARS, Q.VARS_ITEM_NEW))
            C.press(g, "select", Q.VARS_COLS + Q.VARS_COL_DEL)
            cursor(g, Q.VARS_COL_SHARE)
            before = variants(g, item)
            tap(g, R)
            now = variants(g, item)
            check("... the share of a single variant changes, it stays at 100 %", (len(before), len(now), now[0][0] != before[0][0],
                  C.plain(C.items(g)[Q.VARS_COL_SHARE][2]).count("(100 %)")), (1, 1, True, 1))
            for _ in range(Q.VAR_MAX - 1):
                C.press(g, "select", Q.VARS_ITEM_NEW)
            check("five variants", len(variants(g, item)), Q.VAR_MAX)
            cursor(g, Q.VARS_ITEM_BACK)
            tap(g, DEL, wait=0.3)
            check("... Entf on Zurück: the item as in the preset", (variants(g, item), C.sel(g)), (base, Q.VARS_ITEM_BACK))
            cursor(g, 0)
            tap(g, R)
            page(g, Q.PAGE_ITEMD)
            other = (item + 1) % Q.ITEMS_N
            cursor(g, other)
            tap(g, R)
            share = value(g, Q.ROW_ITEM_CELL0 + other)
            cursor(g, Q.ITEMD_ITEM_STR0 + item)
            tap(g, DEL, wait=0.3)
            check("... Entf on the item's button in the grid: its variants, the rest stays",
                  (stored(g, item), value(g, Q.ROW_ITEM_CELL0 + other), C.sel(g)), (base, share, Q.ITEMD_ITEM_STR0 + item))
    finally:
        g.kill()
        C.restore()


STOCK = {Q.TAB_OPP: {Q.OPP_VALUE: Q.OPP_STANDARD, Q.NEW_VALUE: 0, Q.KARTS_VALUE: 7, Q.STARTPOS_VALUE: 0, Q.PERCHAR_VALUE: 0, Q.ROUTES_VALUE: 0, Q.SIZE_ALL_VALUE: 100},
         Q.TAB_ITEMS: {Q.ITEM_RESPAWN_VALUE: Q.RESPAWN_STD, Q.ITEM_SPECIAL_VALUE: 0, Q.ITEM_PERITEM_VALUE: 0, **{Q.ITEMS_ALL_VALUES + 4 * k: 100 for k in range(3)}},
         Q.TAB_RESET: {Q.RESET_VALUES + 4 * k: x for k, x in enumerate(Q.RESET_DEFAULTS + (Q.LAPS_STD,))}}


def test_whole(out):
    g = start()
    try:
        put_list(g, "figl", 5)
        put_list(g, "itml", 3)
        for k, n in enumerate(TABS):
            page(g, n)
            first = Q.TAB_ITEM0[n]
            spots = [first + k, first + Q.TAB_RANDOM, first + Q.TAB_STD] + [i for i, (t, _) in enumerate(S.raw(g)[:first]) if t == 1]
            for item in spots:
                cursor(g, item)
                before = state(g)
                changed = False
                for _ in range(3):
                    tap(g, R, wait=0.3)
                    changed |= state(g) != before
                own = {Q.TAB_TUNE: set(range(1, 9)), Q.TAB_OPP: set(range(9, Q.ROW_LAST + 1)) | {Q.ROW_ROUTES, Q.ROW_SIZE_ALL} | set(range(Q.ROW_CHAR_STR, Q.ROW_STR_DU + 1)),
                       Q.TAB_ITEMS: set(range(Q.ROW_ITEM_RESPAWN, Q.ROW_ITEM_LAST + 1)) | set(Q.ITEMS_ALL_ROWS) | {"block"}, Q.TAB_RESET: set(Q.TRACK_ROWS)}[k]
                check("tab %d, item %d: R draws the tab, only it, the cursor stays" % (k, item), (changed, set(diff(before, state(g))) - own, g.menu_state(), C.sel(g)), (True, set(), n, item))
                if k == Q.TAB_TUNE:
                    continue
                tap(g, DEL, wait=0.3)
                there = item if S.raw(g)[item][0] else first + Q.TAB_STD      # ("Alle Vorlagen" goes with its row: the button "Standardwerte")
                check("... Entf: its default values", ([v(g, o) for o in STOCK[k]], C.sel(g)), (list(STOCK[k].values()), there))
                if k in (Q.TAB_OPP, Q.TAB_ITEMS):
                    C.set_i32(g, Q.PERCHAR_VALUE if k == Q.TAB_OPP else Q.ITEM_PERITEM_VALUE, 1)
                    page(g, n)
            if k == Q.TAB_TUNE:
                cursor(g, first + k)
                tap(g, DEL, wait=0.3)
                check("... Entf: 250 cc", [value(g, r) for r in range(1, 9)], list(Q.TUNE_PRESETS[Q.TUNE_PRESET_DEFAULT][1][:8]))
        # the question over changed values, the way back to where the cursor was
        for no in (True, False):
            put_list(g, "figl", 5)
            C.set_i32(g, Q.CHARS_PRESET_VALUE, 0)
            C.set_i32(g, Q.CHAR_TEMPO_VALUES, 110)
            page(g, Q.PAGE_OPP)
            tab = Q.TAB_ITEM0[Q.PAGE_OPP] + Q.TAB_OPP
            cursor(g, tab)
            tap(g, R, wait=0.4)
            check("Fahrer changed, R on the tab: the question", (g.menu_state(), C.sel(g)), (Q.PAGE_CONF, Q.CONF_ITEM_NO))
            before = state(g)
            tap(g, R)
            tap(g, DEL)
            check("... the keys do nothing there", (diff(before, state(g)), g.menu_state()), ({}, Q.PAGE_CONF))
            if no:
                C.press(g, "back")
                check("... Esc: nothing changed, the cursor on the tab again", (diff(before, state(g)), g.menu_state(), C.sel(g)), ({}, Q.PAGE_OPP, tab))
            else:
                C.press(g, "select", Q.CONF_ITEM_YES)
                check("... Ja: drawn", (v(g, Q.CHARS_PRESET_VALUE) > 0, g.menu_state()), (True, Q.PAGE_OPP))
        put_list(g, "figl", 5)
        C.set_i32(g, Q.CHARS_PRESET_VALUE, 0)
        C.set_i32(g, Q.CHAR_TEMPO_VALUES, 110)
        page(g, Q.PAGE_OPP)
        C.press(g, "select", Q.TAB_ITEM0[Q.PAGE_OPP] + Q.TAB_RANDOM)
        C.press(g, "back")
        check("by the button: Esc leads to the button", (g.menu_state(), C.sel(g)), (Q.PAGE_OPP, Q.TAB_ITEM0[Q.PAGE_OPP] + Q.TAB_RANDOM))
        # the edit pages: R on a button nothing, Entf as "Zurücksetzen"
        put_tune(g, preset_no("Rakete"))
        for n, save, area, want in ((Q.PAGE_KART, Q.EDIT_ITEM_SAVE, (Q.TUNE_VALUES, 8), list(Q.TUNE_PRESETS[preset_no("Rakete")][1][:8])),
                                    (Q.PAGE_CHARS, Q.CHARS_ITEM_SAVE, (Q.CHAR_TEMPO_VALUES, Q.CHARS_PRESET_ROWS), put_list(g, "figl", 5)),
                                    (Q.PAGE_ITEMD, Q.ITEMD_ITEM_SAVE, (Q.ITEM_CELL_VALUES, len(Q.ITEM_CELLS)), put_list(g, "itml", 3))):
            page(g, n)
            now = lambda: [v(g, area[0] + 4 * k) for k in range(area[1])]
            for off in (0, 4):
                for i in (0, 1, 2):
                    cursor(g, i)
                    tap(g, R)
                before = state(g)
                cursor(g, save + off)
                tap(g, R)
                check("page %Xh, button %d: R does nothing" % (n, off), (diff(before, state(g)), now() != want), ({}, True))
                tap(g, DEL, wait=0.3)
                check("... Entf: every value of the preset, the cursor stays", (now(), g.menu_state(), C.sel(g)), (want, n, save + off))
    finally:
        g.kill()
        C.restore()


def test_lists(out):
    g = start()
    try:
        for name, n, off, std, last in (("Tuning", Q.PAGE_TUNING, Q.TUNE_LAST, Q.TUNE_PRESET_DEFAULT, len(Q.TUNE_PRESETS)),
                                        ("Fahrer", Q.PAGE_FIGL, Q.CHARS_PRESET_VALUE, Q.CHARS_STD, 0x20), ("Items", Q.PAGE_ITML, Q.ITEM_PRESET_VALUE, Q.ITEMS_STD, 0x20)):
            page(g, n)
            cursor(g, -1)
            before = state(g)
            tap(g, R)
            tap(g, DEL)
            check("%s: nothing selected: the keys do nothing" % name, (diff(before, state(g)), g.menu_state()), ({}, n))
            for item in (0, 2):
                cursor(g, item)
                for _ in range(3):
                    old = v(g, off)
                    tap(g, R, wait=0.3)
                    check("%s: R: another built-in preset (%d -> %d)" % (name, old, v(g, off)), (v(g, off) != old, v(g, off) < last, g.menu_state()), (True, True, n))
            tap(g, DEL, wait=0.3)
            check("%s: Entf: the default one" % name, (v(g, off), g.menu_state()), (std, n))
            shot(g, out, "lists_%X" % n)
    finally:
        g.kill()
        C.restore()


def test_off(out):
    g = start()
    try:
        for name, n in (("the championship page", C.PAGE_CHAMP), ("the main menu", 0), ("the settings", 1), ("the challenges", Q.PAGE_CH)):
            page(g, n)
            cursor(g, 1)
            before = state(g)
            tap(g, R)
            tap(g, DEL)
            check("%s: nothing" % name, (diff(before, state(g)), g.menu_state()), ({}, n))
        page(g, Q.PAGE_OPP)
        cursor(g, 0)
        time.sleep(0.2)
        check("... and nothing is kept for the next page", diff(before, state(g)), {})
        # the name page
        put_list(g, "figl", 5)
        page(g, Q.PAGE_CHARS)
        C.press(g, "select", Q.CHARS_ITEM_SAVE)
        time.sleep(0.3)
        check("the name page is open", g.menu_state(), Q.PAGE_NAME)
        before, name = state(g), C.typed_name(g)
        tap(g, R)
        tap(g, DEL)
        check("... the keys change no value and leave the page open", (diff(before, state(g)), g.menu_state(), C.typed_name(g)), ({}, Q.PAGE_NAME, name))
        C.press(g, "back")
        page(g, Q.PAGE_CHARS)
        time.sleep(0.2)
        check("... nothing is kept for later", diff(before, state(g)), {})
        # hidden rows: "Tempo" and "Verbessert" while "Pro Fahrer" is on, "Spezial" while "Pro Item" is
        put_list(g, "itml", 3)
        for n, rows, hidden in ((Q.PAGE_OPP, Q.OPP_ITEM_ROWS, (Q.ROW_OPP, Q.ROW_NEW)), (Q.PAGE_ITEMS, Q.ITEMS_ITEM_ROWS, (Q.ROW_ITEM_SPECIAL, *Q.ITEMS_ALL_ROWS))):
            page(g, n)
            for r in hidden:
                before = state(g)
                if S.raw(g)[rows.index(r)][0] == 1:
                    continue
                check("page %Xh: row %d is hidden: it cannot be selected" % (n, r), (moved_off(g, rows.index(r)), diff(before, state(g))), (True, {}))
        # outside the tuning class its preset row does not change
        C.set_i32(g, 0x10, 2)
        page(g, Q.PAGE_ERW)
        cursor(g, 0)
        before = state(g)
        tap(g, R)
        tap(g, DEL)
        check("250 cc: the tuning values stay", {k for k in diff(before, state(g)) if isinstance(k, int) and k <= 8}, set())
        # the walkthrough: nothing open yet, then step by step
        C.set_i32(g, 0x10, 5)
        C.set_i32(g, Q.PERCHAR_VALUE, 0)
        C.set_i32(g, Q.ITEM_PERITEM_VALUE, 0)
        for step in range(0, Q.TOUR_STEPS):
            g.write(g.gp + Q.TOUR_MARK, struct.pack("<4I", Q.TOUR_MAGIC, step, 0, 0))
            for n, rows in ((Q.PAGE_OPP, Q.OPP_ITEM_ROWS), (Q.PAGE_ITEMS, Q.ITEMS_ITEM_ROWS), (Q.PAGE_RESET, Q.TRACK_ROWS)):
                page(g, n)
                if g.menu_state() != n:
                    continue
                shown = S.raw(g)
                wrong, free = [], 0
                for i, r in enumerate(rows):
                    if r in (Q.ROW_PERCHAR, Q.ROW_ITEM_PERITEM):
                        continue
                    if shown[i][0] == 0:
                        if not moved_off(g, i):
                            wrong.append((r, "selected"))
                        continue
                    before = state(g)
                    cursor(g, i)
                    tap(g, R)
                    d = diff(before, state(g))
                    if bool(d) != (shown[i][0] == 3):
                        wrong.append((r, shown[i], d))
                    free += bool(d)
                    tap(g, DEL)
                check("walkthrough step %d, page %Xh: R on the open rows only (%d)" % (step, n, free), wrong, [])
    finally:
        g.kill()
        C.restore()


def test_look(out):
    g = start()
    try:
        L = {k: S.List(k) for k in ("figl", "itml")}
        for k in L:
            put_list(g, k, 5)
            for s in range(8):
                L[k].fill(g, s, list(L[k].preset_values(5)), S.WIDE)
        g.write(Q.ITEMX_SEL, struct.pack("<i", 4))
        for name, n, item in (("tuning", Q.PAGE_ERW, 0), ("gegner", Q.PAGE_OPP, 0), ("items", Q.PAGE_ITEMS, 0), ("reset", Q.PAGE_RESET, 0), ("kart", Q.PAGE_KART, 0),
                              ("chars", Q.PAGE_CHARS, 9), ("itemd", Q.PAGE_ITEMD, 0), ("vars", Q.PAGE_VARS, 3), ("itemx", Q.PAGE_ITEMX, 0),
                              ("l_tuning", Q.PAGE_TUNING, 0), ("l_figl", Q.PAGE_FIGL, 0), ("l_itml", Q.PAGE_ITML, 0)):
            if n == Q.PAGE_ITEMX:
                g.write(Q.ITEMX_SEL, struct.pack("<i", Q.ITEMX_ALL))
            page(g, n)
            cursor(g, item)
            time.sleep(0.4)
            shot(g, out, "look_" + name)
        for k in L:                                     # the longest title: a wide own name
            e = 0x20
            L[k].put(g, L[k].preset_values(5))
            C.set_i32(g, L[k].preset_off, e)
            C.set_i32(g, L[k].last, e)
            page(g, L[k].edit)
            time.sleep(0.3)
            shot(g, out, "look_wide_" + k)
        for name, n, item in (("saved_itemd", Q.PAGE_ITEMD, 0), ("saved_button", Q.PAGE_ITEMD, Q.ITEMD_ITEM_SAVE + 3), ("saved_vars", Q.PAGE_VARS, 0)):
            g.write(Q.ITEMX_SEL, struct.pack("<i", 4))
            page(g, n)
            cursor(g, item)
            time.sleep(0.3)
            shot(g, out, "look_" + name)
        C.press(g, "select", Q.VARS_ITEM_NEW)           # a variant that the preset does not have, and "Löschen": no hint
        for name, item in (("vars_new", len(variants(g, 4)) * Q.VARS_COLS - Q.VARS_COLS), ("vars_del", Q.VARS_COL_DEL)):
            cursor(g, item)
            time.sleep(0.3)
            shot(g, out, "look_" + name)
        g.write(g.gp + Q.TOUR_MARK, struct.pack("<4I", Q.TOUR_MAGIC, Q.TOUR_STEPS, 0, 0))
        put_list(g, "itml", 5)                          # the picture of the docs: the strengths before the variants are open
        g.write(Q.ITEMX_SEL, struct.pack("<i", 5))
        page(g, Q.PAGE_ITEMX)
        cursor(g, 1)
        time.sleep(0.4)
        shot(g, out, "30-item-strengths")
        for name, n in (("tour_tuning", Q.PAGE_TUNING), ("tour_erw", Q.PAGE_ERW), ("tour_kart", Q.PAGE_KART)):
            page(g, n)
            time.sleep(0.3)
            shot(g, out, "look_" + name)
    finally:
        g.kill()
        C.restore()


HINTS = {c: {b: tuple(S.clean(x) for x in (w["hot_r"], w[b])) for b in ("hot_std", "hot_preset", "hot_saved")}
         for c, w in ((c, {k: TX.TEXTS[c][k] for k in ("hot_r", "hot_std", "hot_preset", "hot_saved")}) for c in ("de", "en"))}[gametexts.language(C.GAME)]
WORDS = {"std": HINTS["hot_std"][1], "preset": HINTS["hot_preset"][1], "saved": HINTS["hot_saved"][1]}
WORD_R = HINTS["hot_std"][0]


WORD_COL = S.clean(TX.TEXTS[gametexts.language(C.GAME)]["hot_col"])


def hint_col(g):
    return re.sub(r"<[^>]*>", "", S.raw(g)[-1][1]).strip().endswith(", " + WORD_COL)


def hint(g):
    """What the hint (the last item) says: (R, what Entf brings back or "")."""
    x = S.raw(g)[-1][1]
    x = re.sub(r"<[^>]*>", "", x).strip().removesuffix(", " + WORD_COL)          # (C: hint_col)
    back = [k for k, w in WORDS.items() if w in x]
    want = ", ".join(([WORD_R] if WORD_R in x else []) + [WORDS[k] for k in back])
    if x != want or len(back) > 1:
        raise AssertionError("not a hint: %r" % x)
    return WORD_R in x, back[0] if back else ""


def everything(g):
    """The settings with the presets' numbers and, on the page of the variants, those."""
    more = {o: v(g, o) for o in (Q.PERCHAR_VALUE, Q.ITEM_PERITEM_VALUE, Q.CHARS_PRESET_VALUE, Q.ITEM_PRESET_VALUE)}
    return {**state(g), **{"at%X" % o: x for o, x in more.items()}, "vars": g.read(C.km_field("km_vpage"), Q.VAR_W) if g.menu_state() == Q.PAGE_VARS else b""}


def acts(g, item, key, tries=1):
    """Whether the key changes something on that item (or asks first)."""
    n = g.menu_state()
    for _ in range(tries):
        cursor(g, item)
        before = everything(g)
        tap(g, key, wait=0.16)
        if g.menu_state() == Q.PAGE_CONF:
            C.press(g, "back")
            page(g, n)
            return True
        if diff(before, everything(g)):
            return True
    return False


def all_hints(g, name, word, items=None):
    """Tabs and lists: on every item the hint and what the keys do. R first, so Entf has something to bring back."""
    wrong, n, lit = [], g.menu_state(), 0
    for i in items or range(len(S.raw(g)) - 1):
        shown = S.raw(g)
        if i >= len(shown) - 1 or shown[i][0] == 0:
            continue
        cursor(g, i)
        time.sleep(0.05)
        says = hint(g)
        r = acts(g, i, R, 4)
        d = acts(g, i, DEL)
        for _ in range(3):                              # (R may have drawn the default itself)
            d = d or r and acts(g, i, R, 4) and acts(g, i, DEL)
        lit += 1
        if says != (r, word if d else ""):
            wrong.append((i, shown[i], "hint", says, "R acts", r, "Entf acts", d))
        if g.menu_state() != n:
            page(g, n)
    check("%s: the hint on %d items says what the keys do" % (name, lit), wrong[:6], [])
    cursor(g, -1)
    check("... nothing selected: no hint", hint(g), (False, ""))


def test_hint(out):
    g = start()
    try:
        put_tune(g, preset_no("Rakete"))
        put_list(g, "figl", 5)
        put_list(g, "itml", 3)
        for name, n in (("tab Tuning", Q.PAGE_ERW), ("tab Gegner", Q.PAGE_OPP), ("tab Items", Q.PAGE_ITEMS), ("tab Reset", Q.PAGE_RESET),
                        ("list Tuning", Q.PAGE_TUNING), ("list Fahrer", Q.PAGE_FIGL), ("list Items", Q.PAGE_ITML)):
            C.set_i32(g, Q.PERCHAR_VALUE, 1)
            C.set_i32(g, Q.ITEM_PERITEM_VALUE, 1)
            page(g, n)
            all_hints(g, name, "std")
        for step in range(Q.TOUR_STEPS + 1):            # the walkthrough, step by step
            g.write(g.gp + Q.TOUR_MARK, struct.pack("<4I", Q.TOUR_MAGIC, step, 0, 0))
            for n in (*TABS, Q.PAGE_TUNING, Q.PAGE_FIGL, Q.PAGE_ITML):
                C.set_i32(g, Q.PERCHAR_VALUE, 0)
                C.set_i32(g, Q.ITEM_PERITEM_VALUE, 0)
                page(g, n)
                if g.menu_state() == n and (n not in TABS or S.raw(g)[Q.TAB_ITEM0[n] + TABS.index(n)][0]):       # (a tab that is there already)
                    all_hints(g, "walkthrough step %d, page %Xh" % (step, n), "std")
    finally:
        g.kill()
        C.restore()


BASES = (("built-in", "preset"), ("own", "saved"), ("gone", "preset"))


def base_tune(g, base):
    """The tuning values from a preset -> what they are to come back to."""
    n = len(Q.TUNE_PRESETS)
    if base == "built-in":
        put_tune(g, preset_no("Rakete"))
        return list(Q.TUNE_PRESETS[preset_no("Rakete")][1])
    mine = list(Q.TUNE_PRESETS[preset_no("Rakete")][1])
    mine[1] = Q.TUNE_PRESETS[Q.TUNE_PRESET_DEFAULT][1][1]
    g.write(g.gp + Q.OWN_BASE, struct.pack("<8h", *(mine if base == "own" else [0] * 8)) + b"Mix".ljust(16, b"\0"))
    for k, x in enumerate(mine):
        C.set_i32(g, Q.TUNE_VALUES + 4 * k, x)
    C.set_i32(g, Q.TUNE_LAST, n)
    return mine if base == "own" else list(Q.TUNE_PRESETS[Q.TUNE_PRESET_DEFAULT][1])


def base_list(g, kind, base):
    L = S.List(kind)
    mine = put_list(g, kind, 5 if L.F else 3)
    if base == "built-in":
        return mine
    if not L.F:                                         # with a second variant, made on its page
        g.write(Q.ITEMX_SEL, struct.pack("<i", 4))
        page(g, Q.PAGE_VARS)
        C.press(g, "select", Q.VARS_ITEM_NEW)
        cursor(g, Q.VARS_COLS + Q.VARS_COL_SHARE)
        tap(g, R)
        mine = L.get(g)
        g.write(g.gp + Q.var_block(1), g.read(g.gp + Q.var_block(0), Q.VAR_BLOCK))
    else:
        mine[L.k] += 7
        L.put(g, mine)
    L.fill(g, 0, mine, b"Mix")
    if base == "gone":
        g.write(g.gp + L.slots + Q.LIST_FILLED, struct.pack("<H", 0))
    C.set_i32(g, L.preset_off, Q.LIST_OWN0 if base == "own" else 0)
    C.set_i32(g, L.last, Q.LIST_OWN0)
    return mine if base == "own" else list(L.preset_values(L.std))


def values(g, kind):
    """What a preset of the page holds: its values, with "Items" the variants too."""
    if kind == "tune":
        return [v(g, Q.TUNE_VALUES + 4 * k) for k in range(8)]
    L = S.List(kind)
    return (L.get(g), [stored(g, i) for i in range(Q.ITEMS_N)]) if kind == "itml" else L.get(g)


def test_same(out, only=("tune", "figl", "itml")):
    """The edit pages for a base that is built-in, own, gone: the hint on every item, and Entf in every cell = Entf on a button =
    "Zurücksetzen"."""
    g = start()
    try:
        for kind, n, cells, save in (("tune", Q.PAGE_KART, range(8), Q.EDIT_ITEM_SAVE), ("figl", Q.PAGE_CHARS, range(len(Q.CHARS_ITEM_ROWS)), Q.CHARS_ITEM_SAVE),
                                     ("itml", Q.PAGE_ITEMD, range(Q.ITEMS_N), Q.ITEMD_ITEM_SAVE)):
            if kind not in only:
                continue
            for base, word in BASES:
                name = "%s, base %s" % (kind, base)
                want = base_tune(g, base) if kind == "tune" else base_list(g, kind, base)
                if kind == "itml":
                    block = g.read(g.gp + Q.var_block(1), Q.VAR_BLOCK) if base == "own" else bytes(Q.VAR_BLOCK)
                    want = (want, [M.var_load(want, block, i) for i in range(Q.ITEMS_N)])
                page(g, n)
                g_items = S.raw(g)
                wrong = []

                def change():
                    for i in cells:
                        cursor(g, i)
                        tap(g, R, wait=0.12)

                for i in cells:
                    cursor(g, i)
                    says, before = hint(g), everything(g)
                    cells_on = {q for q in range(Q.ROW_CHAR_ON, Q.ROW_CHAR_ON + Q.CHARS) if before.get(q)}
                    tap(g, R, wait=0.12)
                    last = kind == "figl" and cells_on == {Q.CHARS_ITEM_ROWS[i]}      # (the only character that is still on stays on)
                    if says != (bool(diff(before, everything(g))) or last, word):
                        wrong.append((i, g_items[i], says, diff(before, everything(g))))
                check("%s: the hint in %d cells, R acts there" % (name, len(cells)), wrong[:5], [])
                check("... changed values", values(g, kind) != want)
                for i in cells:
                    cursor(g, i)
                    tap(g, DEL, wait=0.12)
                if kind == "itml":                      # ... and per item its variants, on its button
                    for i in range(Q.ITEMS_N):
                        cursor(g, Q.ITEMD_ITEM_STR0 + i)
                        tap(g, DEL, wait=0.25)
                check("%s: Entf on every value: the base" % name, values(g, kind), want)
                change()
                C.press(g, "select", save + 3)
                time.sleep(0.3)
                check("%s: Zurücksetzen: the same" % name, (values(g, kind), g.menu_state()), (want, n))
                wrong = []
                shown = S.raw(g)
                buttons = [i for i in range(cells[-1] + 1, len(shown) - 1) if shown[i][0]]
                for i in buttons:
                    change()
                    if kind == "itml":                  # (the buttons of an item: something of that item, "Alle Items": a strength)
                        for k, (col, _) in enumerate(Q.ITEM_CELLS):
                            if col >= Q.ITEM_COL_SIZE:
                                C.set_i32(g, Q.ITEM_CELL_VALUES + 4 * k, v(g, Q.ITEM_CELL_VALUES + 4 * k) + 5)
                    cursor(g, i)
                    time.sleep(0.05)
                    says, r, d = hint(g), acts(g, i, R), acts(g, i, DEL)
                    if says != (r, word if d else "") or not d:
                        wrong.append((i, shown[i], says, r, d))
                    if i >= save and values(g, kind) != want:
                        wrong.append((i, shown[i], "Entf: other values"))
                    if i < save:
                        cursor(g, save)
                        tap(g, DEL, wait=0.3)
                check("%s: %d buttons: the hint, R nothing, Entf the same as Zurücksetzen" % (name, len(buttons)), wrong[:5], [])
                cursor(g, -1)
                time.sleep(0.1)
                check("... nothing selected: no hint", hint(g), (False, ""))
    finally:
        g.kill()
        C.restore()


def test_hintv(out):
    """The hint on the variants and on the strengths (before the variants are open; "Alle Items")."""
    g = start()
    try:
        for base, word in BASES:
            for item in (4, 0):
                base_list(g, "itml", base)
                g.write(Q.ITEMX_SEL, struct.pack("<i", item))
                page(g, Q.PAGE_VARS)
                has = len(variants(g, item)) if base != "gone" else len(M.var_load(list(Q.item_preset_values(Q.ITEMS_STD)), bytes(Q.VAR_BLOCK), item))
                for _ in range(3 - len(variants(g, item))):
                    C.press(g, "select", Q.VARS_ITEM_NEW)
                check("three variants", len(variants(g, item)), 3)
                wrong, shown = [], S.raw(g)
                for i in [k for k in range(Q.VARS_ITEM_BACK + 1) if shown[k][0] or k % Q.VARS_COLS == Q.VARS_COL_DEL or k >= 3 * Q.VARS_COLS and k < Q.VARS_CELLS]:
                    if shown[i][0] == 0:
                        if not moved_off(g, i):
                            wrong.append((i, "selected"))
                        continue
                    cursor(g, i)
                    time.sleep(0.05)
                    says = hint(g)
                    whole = i >= Q.VARS_CELLS
                    r = acts(g, i, R)
                    if not whole and i % Q.VARS_COLS == Q.VARS_COL_NAME:                      # (a name of the player, for Entf)
                        g.write(g.gp + (Q.vname_item(0, item) + (i // Q.VARS_COLS - 1) * Q.VNAME_LEN if i >= Q.VARS_COLS else Q.vname0_item(0, item)), b"Hut")
                    d = acts(g, i, DEL) if not whole else True
                    for _ in range(3):                  # (R may have drawn that value itself)
                        d = d or r and acts(g, i, R) and acts(g, i, DEL)
                    back = word if whole or i // Q.VARS_COLS < has else "std"
                    if says != (r, back if d else ""):
                        wrong.append((i, shown[i], says, r, d))
                check("variants of item %d, base %s (%d of 3 in the base): the hint" % (item, base, has), wrong[:6], [])
                for i in (Q.VARS_ITEM_NEW, Q.VARS_ITEM_BACK):
                    cursor(g, 0)
                    tap(g, R)
                    check("... Entf on item %d acts" % i, acts(g, i, DEL))
        g.shot(os.path.join(out, "hintv.png"))
        for tour, items in ((True, (Q.ITEMX_ALL,)), (False, (4, 5, Q.ITEMX_ALL))):
            if not tour:
                g.write(g.gp + Q.TOUR_MARK, struct.pack("<4I", Q.TOUR_MAGIC, Q.TOUR_STEPS, 0, 0))
            for base, word in BASES:
                for item in items:
                    put_list(g, "itml", 3)
                    if base != "built-in":
                        L = S.List("itml")
                        mine = L.get(g)
                        L.fill(g, 0, mine, b"Mix")
                        g.write(g.gp + L.slots + Q.LIST_FILLED, struct.pack("<H", base == "own"))
                        C.set_i32(g, L.preset_off, Q.LIST_OWN0 if base == "own" else 0)
                        C.set_i32(g, L.last, Q.LIST_OWN0)
                    g.write(Q.ITEMX_SEL, struct.pack("<i", item))
                    page(g, Q.PAGE_ITEMX)
                    if g.menu_state() != Q.PAGE_ITEMX:
                        check("the page of item %d opens" % item, False)
                        continue
                    wrong, shown, k = [], S.raw(g), 0
                    for i in [i for i in range(len(shown) - 1) if shown[i][0]]:
                        k += 1
                        cursor(g, i)
                        time.sleep(0.05)
                        says, r = hint(g), acts(g, i, R)
                        if shown[i][0] != 3:            # (a button: something to bring back)
                            cursor(g, 0)
                            tap(g, R)
                        d = acts(g, i, DEL)
                        for _ in range(3):
                            d = d or acts(g, i if r else 0, R) and acts(g, i, DEL)
                        if says != (r, word if d else ""):
                            wrong.append((i, shown[i], says, r, d))
                    check("strengths of item %d, base %s, variants %s: the hint on %d items" % (item, base, "open" if tour else "closed", k), wrong[:6], [])
    finally:
        g.kill()
        C.restore()


def column(g, item, mine, others, get):
    """R, then C on a cell -> what is wrong: every one of `others` (the column) has its value, nothing else changed."""
    cursor(g, item)
    tap(g, R, wait=0.12)
    time.sleep(0.05)
    a, says, want = state(g), hint_col(g), get(mine)
    tap(g, COL, wait=0.12)
    got, d = [get(o) for o in others], set(diff(a, state(g)))
    return [] if says and got == [want] * len(others) and C.sel(g) == item and not d - set(others) - {"block"} else [(item, says, want, got, d, C.sel(g))]


def no_column(g, item, key=COL):
    """C does nothing there, and the hint does not name it."""
    cursor(g, item)
    time.sleep(0.05)
    a, says, n = everything(g), hint_col(g), g.menu_state()
    tap(g, key, wait=0.12)
    return [] if not says and not diff(a, everything(g)) and g.menu_state() == n else [(item, says, diff(a, everything(g)))]


def test_column(out):
    g = start()
    try:
        get = lambda row: value(g, row)
        at = Q.CHARS_ITEM_ROWS.index
        put_list(g, "figl", 5)
        page(g, Q.PAGE_CHARS)
        for first, last in Q.HOT_COLS[:5]:
            rows, wrong = list(range(first, last + 1)), []
            for row in rows:
                if first == Q.ROW_CHAR_ON:                  # (off before R, so it is on behind it; another one stays on)
                    for q in rows:
                        C.set_i32(g, Q.row_offset(q), q != row and q % 2)
                wrong += column(g, at(row), row, rows, get)
            check("Fahrer, rows %d to %d: C from each of %d cells" % (first, last, len(rows)), wrong[:3], [])
        check("... the preset: Geändert", v(g, Q.CHARS_PRESET_VALUE), 0)
        cursor(g, at(Q.ROW_CHAR_SIZE))
        time.sleep(0.2)
        shot(g, out, "column_figuren")
        on = at(Q.ROW_CHAR_ON)
        cursor(g, on)
        tap(g, R)                                       # An -> Aus, the cursor stays
        check("Aus in the column An: no C", (value(g, Q.ROW_CHAR_ON), no_column(g, on)), (0, []))
        tap(g, R)
        time.sleep(0.05)
        check("... An again: the hint names it without a move", (value(g, Q.ROW_CHAR_ON), hint_col(g)), (1, True))
        check("... a button: no C", no_column(g, Q.CHARS_ITEM_SAVE), [])
        item = at(Q.ROW_CHAR_SIZE)
        cursor(g, item)
        tap(g, R)
        before = state(g)
        tap(g, R | COL)
        check("R and C at once: nothing", diff(before, state(g)), {})
        put_list(g, "figl", Q.CHARS_EQUAL)
        page(g, Q.PAGE_CHARS)
        check("Gleich schnell: no C on Auto", no_column(g, at(Q.ROW_CHAR_TEMPO)), [])
        check("... but on Größe", column(g, item, Q.ROW_CHAR_SIZE, list(range(Q.ROW_CHAR_SIZE, Q.ROW_SIZE_DU + 1)), get), [])
        # the grid of "Items": the shares; "Spezial" before the variants are open
        put_list(g, "itml", 3)
        page(g, Q.PAGE_ITEMD)
        rows = list(range(Q.ROW_ITEM_CELL0, Q.ROW_ITEM_CELL0 + Q.ITEMS_N))
        check("Items: C from each of 8 shares", sum((column(g, i, row, rows, get) for i, row in enumerate(rows)), []), [])
        cursor(g, 0)
        time.sleep(0.2)
        shot(g, out, "column_items")
        check("... its buttons: no C", no_column(g, Q.ITEMD_ITEM_STR0) + no_column(g, Q.ITEMD_ITEM_SAVE + 3), [])
        # the variants: every column but the look and the name
        for item in (4, 0):
            put_list(g, "itml", Q.ITEMS_STD)
            g.write(Q.ITEMX_SEL, struct.pack("<i", item))
            page(g, Q.PAGE_VARS)
            for _ in range(len(variants(g, item)) - 1):
                C.press(g, "select", Q.VARS_COLS + Q.VARS_COL_DEL)
            check("item %d, a single variant: no C" % item, (len(variants(g, item)), no_column(g, Q.VARS_COL_SHARE)), (1, []))
            C.press(g, "select", Q.VARS_ITEM_NEW)
            C.press(g, "select", Q.VARS_ITEM_NEW)
            wrong, cols = [], (Q.VARS_COL_SHARE, Q.VARS_COL_NUM, *range(Q.VARS_COL_STR, Q.VARS_COL_STR + len(Q.var_cells(item))))
            for var in range(3):
                for c in cols:
                    cursor(g, Q.VARS_COLS * var + c)
                    tap(g, R, wait=0.12)
                    time.sleep(0.05)
                    a, says = variants(g, item), hint_col(g)
                    tap(g, COL, wait=0.12)
                    b = variants(g, item)
                    num = lambda look, n: look & ~0xFF00 | n << 8
                    share, look, st = a[var]
                    want = [(share, k, s) if c == Q.VARS_COL_SHARE else (q, num(k, look >> 8 & 255), s) if c == Q.VARS_COL_NUM else
                            (q, k, tuple(st[z] if z == c - Q.VARS_COL_STR else y for z, y in enumerate(s))) for q, k, s in a]
                    if not says or b != want or stored(g, item) != b:
                        wrong.append((var, c, says, a, b, want))
            check("item %d: C in %d columns of three variants" % (item, len(cols)), wrong[:2], [])
            check("... the look, the name, Löschen, Neue Variante: no C", sum((no_column(g, Q.VARS_COLS + c) for c in (Q.VARS_COL_LOOK, Q.VARS_COL_NAME, Q.VARS_COL_DEL)), []) + no_column(g, Q.VARS_ITEM_NEW), [])
            cursor(g, Q.VARS_COL_SHARE)
            time.sleep(0.2)
            shot(g, out, "column_vars_%d" % item)
        # pages without a table: C is no key, above all not R or Entf
        g.write(Q.ITEMX_SEL, struct.pack("<i", Q.ITEMX_ALL))
        for name, n in (("tuning values", Q.PAGE_KART), ("Alle Items", Q.PAGE_ITEMX), ("Tuning", Q.PAGE_ERW), ("Gegner", Q.PAGE_OPP), ("Items", Q.PAGE_ITEMS), ("Strecke", Q.PAGE_RESET),
                        ("list Tuning", Q.PAGE_TUNING), ("list Fahrer", Q.PAGE_FIGL), ("list Items", Q.PAGE_ITML), ("Zufall", Q.PAGE_CH)):
            page(g, n)
            todo = [i for i, x in enumerate(S.raw(g)[:-1]) if x[0]][:8]
            check("%s: C does nothing on %d items" % (name, len(todo)), (g.menu_state(), sum((no_column(g, i) for i in todo), [])), (n, []))
        g.write(g.gp + Q.TOUR_MARK, struct.pack("<4I", Q.TOUR_MAGIC, Q.TOUR_STEPS, 0, 0))
        put_list(g, "itml", 3)
        page(g, Q.PAGE_ITEMD)
        rows = [row + Q.ITEMS_N for row in rows]
        check("Items before the variants: C from each of 8 cells of Spezial", sum((column(g, Q.ITEMS_N + i, row, rows, get) for i, row in enumerate(rows)), []), [])
    finally:
        g.kill()
        C.restore()


def main():
    out, parts = sys.argv[1], sys.argv[2:] or ["rows", "presets", "figuren", "items", "vars", "whole", "lists", "off", "hint", "same", "hintv", "column"]
    os.makedirs(out, exist_ok=True)
    for p in parts:
        if p[:4] == "vars" and p[4:]:
            test_vars(out, (int(p[4:]),))
        elif p[:4] == "same" and p[4:]:
            test_same(out, (p[4:],))
        else:
            globals()["test_" + p](out)
    print("RESULT", "ok" if not S.FAILS else "%d FAILED" % len(S.FAILS))
    return 1 if S.FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
