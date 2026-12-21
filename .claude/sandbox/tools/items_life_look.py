"""Pictures and checks of "Liegezeit" (#43 point 4) without a race: the conversion of a point-3 save
(ITM3), the page "Items" with "Pro Item" on, the list, the pages with the row "Liegezeit". Belongs in
.claude/sandbox/tools/. MHK2_GAME=game_en (with the build's ghost_new.exe and an English
text-20.csv) for the English pages. usage: items_life_look.py <out dir>

1. Before the start, settings.dat gets a save as point 3's builds wrote it: ITEM, "Pro Item" on, the
   cells of "Chaos" with 77 in the three cells of "Liegezeit" and in the three own ones of entry 56
   (never written by ITM3 builds), the entry "Eigene" (now slot 1), the marker ITM3. The championship page runs
   tune_defaults: the six cells become 0 ("Nie"), every other cell stays, the marker becomes ITM6
   (and "Dauer" goes from % to hundredths of a second).
2. Page "Items" (28h), the cursor on the button "Items": items.png.
3. The list (29h), the cursor on "Chaos": list.png.
4. The grid (2Ah), then the page of strengths (2Bh) of each item with "Liegezeit": it shows "Nie"
   (a picture each); "right" on the X-Feld's: 5 s, 10 s; "left" twice: Nie; "left" at Nie stays
   Nie; "right" twice again: 10 s, the entry "Geändert"; xfield10.png.
The settings.dat offsets: the file starts 4 bytes after GameParameters (file = gp - 4)."""
import os
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.join(os.getcwd(), ".claude", "sandbox", "tools")
if not os.path.exists(os.path.join(TOOLS, "classtest.py")):
    TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import classtest as C

P = C.P
LANG = "en" if os.path.basename(os.path.normpath(C.GAME)).lower().endswith("_en") else "de"
N = len(P.ITEM_CELLS)
LIFE0 = P.ITEM_CELL_LIFE0
GARBAGE = 77


def cells(g, base=None):
    base = P.ITEM_CELL_VALUES if base is None else base
    return list(struct.unpack("<%di" % N, g.read(g.gp + base, 4 * N)))


def select(g, item):
    g.write(g.menu + 0x148, struct.pack("<i", item))
    time.sleep(0.5)


def write_itm3_save(path):
    """A save of point 3's builds: the six dwords of "Liegezeit" hold what was there before (here 77)."""
    d = bytearray(open(path, "rb").read())

    def put(gp_off, *values):
        struct.pack_into("<%di" % len(values), d, gp_off - 4, *values)

    chaos = [p[0] for p in P.ITEM_PRESETS].index("ip_chaos") + 1
    main = [P.item_pct(c, v) for c, v in zip(P.ITEM_CELLS, P.item_preset_values(chaos))]      # ITM3: all in %
    own = [P.item_pct(c, v) for c, v in zip(P.ITEM_CELLS, P.item_std_values())]
    for k in range(P.ITEM_CELLS_LIFE):
        main[LIFE0 + k] = GARBAGE
        own[LIFE0 + k] = GARBAGE
    put(P.ITEMS_MARK, P.ITEMS_MAGIC, 30, 0, 1)            # ITEM, "Neue Box" 3 s, "Spezial-Items" 0 %, "Pro Item" on
    put(P.ITEM_CELL_VALUES, *main)
    put(P.ITEM_OWN_VALUES, *own)
    put(P.ITEM_PRESET_VALUE, 0, P.ITEMS3_OLD)
    open(path, "wb").write(bytes(d))
    return main, own


def main(out):
    os.makedirs(out, exist_ok=True)
    C.restore()
    main_cells, own_cells = write_itm3_save(os.path.join(C.GAME, "settings.dat"))
    g = C.G.Game(C.NEW_EXE)
    ok = True
    T = P.TEXTS[LANG]

    def check(cond, what):
        nonlocal ok
        print(("ok   " if cond else "FAIL ") + what, flush=True)
        ok &= bool(cond)

    def life_text(v):
        return T["itemd_never"] if v == 0 else "%d s" % v

    try:
        C.set_i32(g, 0x10, 2)
        C.set_i32(g, C.UNLOCKED, 5)
        C.set_i32(g, P.TOUR_DONE, P.TOUR_DONE_ALL & ~(1 << P.TOUR_VARS))    # the variants (1.14) closed: the grid with "Spezial" and "Stärken"
        g.page(C.PAGE_CHAMP)
        time.sleep(0.8)
        mark = C.gp_i32(g, P.ITEMS3_MARK) & 0xFFFFFFFF
        check(mark == P.ITEMS3_MAGIC, "ITM3 save: marker now ITM6 (%08X)" % mark)
        want_main = [0 if i >= LIFE0 else P.item_from_pct(P.ITEM_CELLS[i], v) for i, v in enumerate(main_cells)]
        want_own = [0 if i >= LIFE0 else P.item_from_pct(P.ITEM_CELLS[i], v) for i, v in enumerate(own_cells)]
        check(cells(g) == want_main, "cells: Liegezeit Nie, the rest kept")
        check(cells(g, P.ITEM_OWN_VALUES) == want_own, "own cells (entry 56): Liegezeit Nie, the rest kept")
        check(C.gp_i32(g, P.ITEM_PERITEM_VALUE) == 1 and C.gp_i32(g, P.ITEM_PRESET_VALUE) == P.LIST_OWN0,
              "Pro Item on, Eigene is own slot 1 now")
        C.open_items(g)
        time.sleep(0.5)
        check(g.menu_state() == P.PAGE_ITEMS, "Items page")
        select(g, P.ITEMS_ITEM_LIST)
        print("items:", C.items(g))
        g.shot(os.path.join(out, "items.png"))
        C.press(g, "select", P.ITEMS_ITEM_LIST)
        time.sleep(0.6)
        check(g.menu_state() == P.PAGE_ITML, "list page")
        select(g, [e for e, _, _ in P.ITML_ENTRIES].index([p[0] for p in P.ITEM_PRESETS].index("ip_chaos") + 1))
        print("list:", C.items(g))
        g.shot(os.path.join(out, "list.png"))
        C.press(g, "select", P.ITML_ITEM_EDIT)
        time.sleep(0.6)
        check(g.menu_state() == P.PAGE_ITEMD, "grid page")
        print("grid:", C.items(g))
        life_items = P.ITEM_COL_ITEMS[P.ITEM_COL_LIFE]
        xf = LIFE0 + life_items.index(P.PU_XFIELD)
        for item in life_items:                                     # each item's page of strengths
            g.page(P.PAGE_ITEMD)
            time.sleep(0.4)
            C.press(g, "select", P.ITEMD_ITEM_STR0 + item)
            time.sleep(0.5)
            at = P.itemx_rows(item).index(P.item_cell_row(P.ITEM_COL_LIFE, item))
            shown = C.items(g)[at][2]
            check(shown.endswith(": " + T["itemd_never"]), "item %d: %r" % (item, shown))
            select(g, at)
            g.shot(os.path.join(out, "item%d.png" % item))
        g.page(P.PAGE_ITEMD)
        time.sleep(0.4)
        C.press(g, "select", P.ITEMD_ITEM_STR0 + P.PU_XFIELD)
        time.sleep(0.5)
        at = P.itemx_rows(P.PU_XFIELD).index(P.item_cell_row(P.ITEM_COL_LIFE, P.PU_XFIELD))
        steps = (("right", 5), ("right", 10), ("left", 5), ("left", 0), ("left", 0), ("right", 5), ("right", 10))
        for key, want in steps:
            C.press(g, key, at)
            time.sleep(0.3)
            got, shown = cells(g)[xf], C.items(g)[at][2]
            check(got == want and shown.endswith(": " + life_text(want)), "%s: %d (%r)" % (key, got, shown))
        check(C.gp_i32(g, P.ITEM_PRESET_VALUE) == P.ITEMS_CHANGED, "entry Geändert")
        g.shot(os.path.join(out, "xfield10.png"))
        C.set_i32(g, P.ITEM_CELL_VALUES + 4 * xf, 0)
        C.set_i32(g, P.ITEM_PERITEM_VALUE, 0)
    finally:
        g.kill()
    print("RESULT", "ok" if ok else "FAIL")


if __name__ == "__main__":
    main(sys.argv[1])
