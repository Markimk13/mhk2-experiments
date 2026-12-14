"""Pictures and checks of "Liegezeit" (#43 point 4) without a race: the conversion of a point-3 save
(ITM3), the page "Items" with "Pro Item" on, the list, the grid with a cell of "Liegezeit". Belongs in
.claude/sandbox/tools/. MHK2_GAME=game_en (with the build's ghost_new.exe and an English
text-20.csv) for the English pages. usage: items_life_look.py <out dir>

1. Before the start, settings.dat gets a save as point 3's builds wrote it: ITEM, "Pro Item" on, the
   cells of "Chaos" with 77 in the three cells of "Liegezeit" and in the three own ones of entry 56
   (never written by ITM3 builds), the entry "Eigene", the marker ITM3. The championship page runs
   tune_defaults: the six cells become 0 ("Nie"), every other cell stays, the marker becomes ITM4.
2. Page "Items" (28h), the cursor on the button "Items": items.png.
3. The list (29h), the cursor on "Chaos": list.png.
4. The grid (2Ah): each cell of "Liegezeit" shows "Nie"; "right" on the X-Feld's: 5 s, 10 s;
   "left" twice: Nie; "left" at Nie stays Nie; "right" twice again: 10 s, the entry "Eigene";
   grid.png with that cell selected; grid_wurfloch.png with the Wurfloch's cell selected.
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

    chaos = len(P.ITEM_PRESETS)
    main = list(P.item_preset_values(chaos))
    own = list(P.item_std_values())
    for k in range(P.ITEM_CELLS_LIFE):
        main[LIFE0 + k] = GARBAGE
        own[LIFE0 + k] = GARBAGE
    put(P.ITEMS_MARK, P.ITEMS_MAGIC, 30, 0, 1)            # ITEM, "Neue Box" 3 s, "Spezial-Items" 0 %, "Pro Item" on
    put(P.ITEM_CELL_VALUES, *main)
    put(P.ITEM_OWN_VALUES, *own)
    put(P.ITEM_PRESET_VALUE, P.ITEMS_OWN, P.ITEMS3_OLD)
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
        g.page(C.PAGE_CHAMP)
        time.sleep(0.8)
        mark = C.gp_i32(g, P.ITEMS3_MARK) & 0xFFFFFFFF
        check(mark == P.ITEMS3_MAGIC, "ITM3 save: marker now ITM4 (%08X)" % mark)
        want_main = [0 if i >= LIFE0 else v for i, v in enumerate(main_cells)]
        want_own = [0 if i >= LIFE0 else v for i, v in enumerate(own_cells)]
        check(cells(g) == want_main, "cells: Liegezeit Nie, the rest kept")
        check(cells(g, P.ITEM_OWN_VALUES) == want_own, "own cells (entry 56): Liegezeit Nie, the rest kept")
        check(C.gp_i32(g, P.ITEM_PERITEM_VALUE) == 1 and C.gp_i32(g, P.ITEM_PRESET_VALUE) == P.ITEMS_OWN,
              "Pro Item on, entry Eigene kept")
        C.press(g, "select", P.CHAMP_ITEM_ITEMS)
        time.sleep(0.5)
        check(g.menu_state() == P.PAGE_ITEMS, "Items page")
        select(g, P.ITEMS_ITEM_LIST)
        print("items:", C.items(g))
        g.shot(os.path.join(out, "items.png"))
        C.press(g, "select", P.ITEMS_ITEM_LIST)
        time.sleep(0.6)
        check(g.menu_state() == P.PAGE_ITML, "list page")
        select(g, len(P.ITEM_PRESETS))
        print("list:", C.items(g))
        g.shot(os.path.join(out, "list.png"))
        C.press(g, "select", P.ITML_ITEM_EDIT)
        time.sleep(0.6)
        check(g.menu_state() == P.PAGE_ITEMD, "grid page")
        its = C.items(g, raw=True)
        print("grid:", its)
        never = sum(1 for t in its[:N] if t[2].strip() == T["itemd_never"])
        check(never == P.ITEM_CELLS_LIFE, "%d cells show %r (%d)" % (P.ITEM_CELLS_LIFE, T["itemd_never"], never))
        life_items = P.ITEM_COL_ITEMS[P.ITEM_COL_LIFE]
        xf = LIFE0 + life_items.index(P.PU_XFIELD)                  # the cells: menu items 0..N-1
        steps = (("right", 5), ("right", 10), ("left", 5), ("left", 0), ("left", 0), ("right", 5), ("right", 10))
        for key, want in steps:
            C.press(g, key, xf)
            time.sleep(0.3)
            got = cells(g)[xf]
            shown = C.items(g, raw=True)[xf][2].strip()
            check(got == want and shown == life_text(want), "%s: %d (%r)" % (key, got, shown))
        check(C.gp_i32(g, P.ITEM_PRESET_VALUE) == P.ITEMS_OWN, "entry Eigene")
        select(g, xf)
        g.shot(os.path.join(out, "grid.png"))
        select(g, LIFE0)
        g.shot(os.path.join(out, "grid_wurfloch.png"))
        C.set_i32(g, P.ITEM_CELL_VALUES + 4 * xf, 0)
        C.set_i32(g, P.ITEM_PERITEM_VALUE, 0)
    finally:
        g.kill()
    print("RESULT", "ok" if ok else "FAIL")


if __name__ == "__main__":
    main(sys.argv[1])
