"""The strengths of an item (#43, follow-up): "Dauer" in seconds, "Treffer" in % with the game's times in its
explanation, "Alle Items" in %, without a race. Belongs in .claude/sandbox/tools/. MHK2_GAME=game_en (with the build's ghost_new.exe and an
English text-20.csv) for the English pages. usage: items_secs_look.py <out dir> [step ...]   (default: all)

  convert  settings.dat as a build of point 4 wrote it (ITM4, every cell in %): the cells of "Chaos" with
           175 % and 400 % in some cells, own cells other ones. After tune_defaults: the cells of
           model.items_convert, the marker ITM6; a second visit of the page changes nothing.
  pages    the page of each item and of "Alle Items" at the game's values and at the widest ones (every
           strength at its end), one picture per row with a time (its explanation) and one of each page.
  keys     each row of "Dauer" and the Wurfloch's and the Fakebox's "Treffer": right to the end, left to the other end, right again, each
           step against model.item_step and the shown text (SECS_CELLS: only these cells, "3:2,5:4";
           about 40 s a cell, so run them side by side).
  presets  each entry of the list: its cells, the line of "Alle Items" (one % or "verschieden").
  all      the rows of "Alle Items" to both ends: the cells and the shown %."""
import os
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.join(os.getcwd(), ".claude", "sandbox", "tools")
if not os.path.exists(os.path.join(TOOLS, "classtest.py")):
    TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import classtest as C
from mhk2patch import model
from mhk2patch.texts import secs_text

P = C.P
LANG = "en" if os.path.basename(os.path.normpath(C.GAME)).lower().endswith("_en") else "de"
MIXED = {"de": "verschieden", "en": "mixed"}[LANG]
CELLS = P.ITEM_CELLS
OK = [True]


def check(cond, what):
    print(("ok   " if cond else "FAIL ") + what, flush=True)
    OK[0] &= bool(cond)


def cells(g, base=None):
    return list(struct.unpack("<%di" % len(CELLS), g.read(g.gp + (P.ITEM_CELL_VALUES if base is None else base), 4 * len(CELLS))))


def put(g, values):
    g.write(g.gp + P.ITEM_CELL_VALUES, struct.pack("<%di" % len(CELLS), *values))


def texts(g):
    return [t for _, _, t in C.items(g)]


def select(g, item):
    g.write(g.menu + 0x148, struct.pack("<i", item))
    time.sleep(0.35)


def setup(g):
    C.set_i32(g, 0x10, 2)
    C.set_i32(g, C.UNLOCKED, 5)
    C.set_i32(g, P.TOUR_DONE, P.TOUR_DONE_ALL & ~(1 << P.TOUR_VARS))    # the variants (1.14) closed: the grid with "Spezial" and "Stärken"
    g.page(C.PAGE_CHAMP)
    time.sleep(0.8)
    C.set_i32(g, P.ITEM_PERITEM_VALUE, 1)


def open_item(g, item):
    """The page of strengths of an item (P.ITEMX_ALL: "Alle Items"), through the grid's button."""
    g.page(P.PAGE_ITEMD)
    time.sleep(0.5)
    C.press(g, "select", P.ITEMD_ITEM_STR0 + item)
    time.sleep(0.5)
    if g.menu_state() != P.PAGE_ITEMX:
        check(False, "page of item %d (%Xh)" % (item, g.menu_state()))
    return P.itemx_rows(item)


def std():
    return list(P.item_std_values())


def widest(way):
    return [P.item_cell_table(c)[1 if way > 0 else 0] if c[0] in P.ITEM_STR_COLS else v for c, v in zip(CELLS, std())]


def step_convert(g, out):
    main, own = OLD
    check(C.gp_i32(g, P.ITEMS3_MARK) & 0xFFFFFFFF == P.ITEMS3_MAGIC, "ITM4 save: the marker is ITM6")
    for base, old, name in ((P.ITEM_CELL_VALUES, main, "cells"), (P.ITEM_OWN_VALUES, own, "own cells")):
        n = P.ITEM_CELLS_36                              # (the own "Tempo", the 37th value, sits apart: ITML_MORE)
        check(cells(g, base)[:n] == list(model.items_convert(old))[:n], "%s converted: %s" % (name, cells(g, base)[:n]))
    check(cells(g)[P.ITEM_CELLS_36:] == [100], "... Tempo 100 %")
    before = cells(g), cells(g, P.ITEM_OWN_VALUES)
    g.page(C.PAGE_CHAMP)
    time.sleep(0.5)
    check((cells(g), cells(g, P.ITEM_OWN_VALUES)) == before, "a second visit changes nothing")
    open_item(g, 0)
    print("rocket (converted):", texts(g))
    g.shot(os.path.join(out, "convert_rocket.png"))


def step_pages(g, out):
    for name, values in (("std", std()), ("max", widest(1)), ("min", widest(-1))):
        put(g, values)
        for item in list(range(8)) + [P.ITEMX_ALL]:
            rows = open_item(g, item)
            label = "all" if item == P.ITEMX_ALL else "item%d" % item
            print("%s %s:" % (name, label), texts(g), flush=True)
            for k, row in enumerate(rows):
                col = P.item_row_col(row) if row >= P.ROW_ITEM_ALL0 else CELLS[row - P.ROW_ITEM_CELL0][0]
                if name == "max" or (name == "std" and col in (P.ITEM_COL_DUR, P.ITEM_COL_HIT)):
                    select(g, k)
                    if name == "std" or k == len(rows) - 1:
                        g.shot(os.path.join(out, "%s_%s_%d.png" % (name, label, k)))
        g.page(P.PAGE_ITEMD)
        time.sleep(0.5)
        select(g, P.ITEMD_ITEM_STR0 + 0)
        print("%s grid:" % name, texts(g))
        g.shot(os.path.join(out, "%s_grid.png" % name))


def step_keys(g, out):
    for col, item in list(P.ITEM_SECS_STD) + [(P.ITEM_COL_HIT, P.PU_HOLE), (P.ITEM_COL_HIT, P.PU_FAKE)]:
        game = P.item_cell_table((col, item))[3]
        show = (lambda v: secs_text(v)) if (col, item) in P.ITEM_SECS_STD else (lambda v: "%d %%" % v)
        if "%d:%d" % (col, item) not in os.environ.get("SECS_CELLS", "%d:%d" % (col, item)).split(","):
            continue
        put(g, std())
        rows = open_item(g, item)
        row = P.item_cell_row(col, item)
        at, k = rows.index(row), CELLS.index((col, item))
        want, seen, bad = std(), [], 0
        for way, key in ((1, "right"), (-1, "left"), (1, "right")):
            way_up = len(seen)
            for _ in range(80):
                new = model.item_step(row, want, way, locked=True)
                end = new == want[k]
                want[k] = new
                C.press(g, key, at)
                time.sleep(0.06)
                got, text = cells(g)[k], texts(g)[at]
                bad += got != new or not text.endswith(" " + show(new)) or cells(g) != want
                seen.append(text.split(": ")[-1])
                if end:
                    break
            if way < 0:
                g.shot(os.path.join(out, "keys_%d_%d_min.png" % (col, item)))
        check(not bad, "col %d item %d: %d steps as the model (%s)" % (col, item, len(seen), " ".join(dict.fromkeys(seen))))
        check(show(game) in seen[way_up:], "  the game's %s on the way up" % show(game))


def step_presets(g, out):
    for p in [P.ITEMS_STD] + list(range(1, len(P.ITEM_PRESETS) + 1)):
        if p == 12:                                      # (12 and up have variants: they open with TOUR_VARS)
            C.set_i32(g, P.TOUR_DONE, P.TOUR_DONE_ALL)
        g.page(P.PAGE_ITML)
        time.sleep(0.5)
        C.press(g, "select", [e for e, _, _ in P.ITML_ENTRIES].index(p))
        time.sleep(0.3)
        check(cells(g) == list(P.item_preset_values(p)), "entry %d: its cells" % p)
        rows = open_item(g, P.ITEMX_ALL)
        t = texts(g)
        for k, row in enumerate(rows):
            v = model.items_all_value(cells(g), P.item_row_col(row))
            want = MIXED if v is None else None if P.item_row_col(row) == P.ITEM_COL_LIFE else "%d %%" % v
            check(want is None or t[k].endswith(" " + want), "  %s (%s)" % (t[k], v))
        g.shot(os.path.join(out, "preset%d_all.png" % p))
        if p < 12:                                       # (with the variants open an item's button leads to their page)
            open_item(g, 5)
            print("  Fakebox:", texts(g))


def step_all(g, out):
    for col in (P.ITEM_COL_DUR, P.ITEM_COL_HIT, P.ITEM_COL_SIZE):
        put(g, std())
        rows = open_item(g, P.ITEMX_ALL)
        row = P.ROW_ITEM_ALL0 + P.ITEM_STR_COLS.index(col)
        at, want, seen, bad = rows.index(row), std(), [], 0
        for way, key, n in ((1, "right", 13), (-1, "left", 17), (1, "right", 4)):
            for _ in range(n):
                want = model.items_set_all(want, col, model.item_step(row, want, way, locked=True))
                C.press(g, key, at)
                time.sleep(0.06)
                text = texts(g)[at]
                bad += cells(g) != list(want) or not text.endswith(" %d %%" % model.items_all_value(want, col))
                seen.append(text.split(": ")[-1])
        check(not bad, "Alle Items col %d: %s" % (col, " ".join(seen)))
        check(cells(g) == std(), "  back at 100 %: the game's values")


def old_save(path):
    """The values of a build of point 4 (ITM4): every strength in %."""
    d = bytearray(open(path, "rb").read())
    chaos = [P.item_pct(c, v) for c, v in zip(CELLS, P.item_preset_values([p[0] for p in P.ITEM_PRESETS].index("ip_chaos") + 1))]
    own = [P.item_pct(c, v) for c, v in zip(CELLS, std())]
    for c, v in (((P.ITEM_COL_HIT, 0), 175), ((P.ITEM_COL_DUR, P.PU_SHIELD), 400), ((P.ITEM_COL_HIT, P.PU_HOLE), 25)):
        chaos[CELLS.index(c)] = v
    for c, v in (((P.ITEM_COL_HIT, 0), 0), ((P.ITEM_COL_DUR, P.PU_TURBO), 375), ((P.ITEM_COL_LIFE, P.PU_HOLE), 30)):
        own[CELLS.index(c)] = v
    for off, values in ((P.ITEMS_MARK, (P.ITEMS_MAGIC, 30, 0, 1)), (P.ITEM_CELL_VALUES, chaos), (P.ITEM_OWN_VALUES, own),
                        (P.ITEM_PRESET_VALUE, (0, P.ITEMS4_OLD))):
        struct.pack_into("<%di" % len(values), d, off - 4, *values)
    open(path, "wb").write(bytes(d))
    return chaos, own


def main(out, steps):
    global OLD
    os.makedirs(out, exist_ok=True)
    C.restore()
    if "convert" in steps:
        OLD = old_save(os.path.join(C.GAME, "settings.dat"))
    g = C.G.Game(C.NEW_EXE)
    try:
        setup(g)
        for s in steps:
            print("== " + s, flush=True)
            globals()["step_" + s](g, out)
        C.set_i32(g, P.ITEM_PERITEM_VALUE, 0)
    finally:
        g.kill()
    print("RESULT", "ok" if OK[0] else "FAIL")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or ["convert", "pages", "keys", "presets", "all"])
