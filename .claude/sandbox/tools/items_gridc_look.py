"""The grid of "Pro Item" after its follow-up (proposal C, 2026-12-14) without a race: the grid with
"Anteil", "Spezial" and a button "Stärken" per item, the line under it, the details page of one item
and of "Alle Items", the edits of the key-press table counted key by key, the mouse. Belongs in
.claude/sandbox/tools/. Needs ghost_new.exe and ghost_mouse.exe (prep_class5.py, --mouse) of the
build in the game folder; MHK2_GAME=game_en with an English text-20.csv for the English pages.
usage: items_gridc_look.py <out dir>

1. "Standard", "Bearbeiten": the grid (2Ah); a picture. Edit 3, "every strength 200 %, the shares
   stay": by the arrow keys to Alle Items, select, then right 4, down 1 + right 4 four times, down 2 + right 4 ("Tempo"); every
   strength cell 200 %, "Liegezeit" Nie, the shares 0, the entry "Starke Items", which has these values.
2. "Chaos": edit 1, "Fakebox Anteil 10 -> 0": down 5, select, left 2 (8 keys); edit 2, "Fakebox Treffer
   50 -> 200 %": right 2 (the Fakebox's button), select, down 1, right 6 (10 keys), then back (Esc):
   the grid, the cursor on the Fakebox's button. The line under the grid, the Alle page with
   "verschieden" for "Treffer"; pictures.
3. The mouse (ghost_mouse.exe): the grid's buttons and cells can be hovered; a click on the
   Fakebox's button opens its page, a click on a row's right arrow steps it, a click on "Zurück"
   goes back."""
import os
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.join(os.getcwd(), ".claude", "sandbox", "tools")
if not os.path.exists(os.path.join(TOOLS, "classtest.py")):
    TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import classtest as C
from grid_test import goto

P = C.P
FAKE = 5
OK = [True]


def check(cond, what):
    print(("ok   " if cond else "FAIL ") + what, flush=True)
    OK[0] &= bool(cond)


def cells(g):
    return list(struct.unpack("<%di" % len(P.ITEM_CELLS), g.read(g.gp + P.ITEM_CELL_VALUES, 4 * len(P.ITEM_CELLS))))


def cell(g, col, item):
    return cells(g)[P.ITEM_CELLS.index((col, item))]


def item_of(entry):
    return [e for e, _, _ in P.ITML_ENTRIES].index(entry)


def keys(g, seq):
    """Presses the keys of seq ("up", "down", "left", "right", "select", "back"), counts them."""
    n = 0
    for k in seq:
        if k in ("up", "down"):
            C.nav(g, k)
        else:
            C.press(g, k)
        n += 1
    return n


def texts(g):
    return [t for _, _, t in C.items(g)]


def open_grid(g, entry):
    g.page(P.PAGE_ITML)
    time.sleep(0.6)
    C.press(g, "select", item_of(entry))
    time.sleep(0.3)
    C.press(g, "select", P.ITML_ITEM_EDIT)
    time.sleep(0.6)
    check(g.menu_state() == P.PAGE_ITEMD and C.sel(g) == 0, "grid page, cursor on the first share")


def setup(g):
    C.set_i32(g, 0x10, 2)
    C.set_i32(g, C.UNLOCKED, 5)
    C.set_i32(g, P.TOUR_DONE, P.TOUR_DONE_ALL & ~(1 << P.TOUR_VARS))    # the variants (1.14) closed: the grid with "Spezial" and "Stärken"
    g.page(C.PAGE_CHAMP)
    time.sleep(0.8)
    C.set_i32(g, P.ITEM_PERITEM_VALUE, 1)


def main(out):
    os.makedirs(out, exist_ok=True)
    C.restore()
    g = C.G.Game(C.NEW_EXE)
    try:
        setup(g)
        # 1. Standard, edit 3
        open_grid(g, P.ITEMS_STD)
        print("grid (Standard):", texts(g))
        g.shot(os.path.join(out, "grid_std.png"))
        seq = ["right"] * 4 + (["down"] + ["right"] * 4) * 4 + ["down"] * 2 + ["right"] * 4       # (not "Liegezeit")
        n = goto(g, P.ITEMD_ITEM_STR0 + P.ITEMX_ALL) + keys(g, ["select"])
        check(g.menu_state() == P.PAGE_ITEMX and C.sel(g) == 0, "by arrow keys, select: the page of Alle Items (%Xh)" % g.menu_state())
        print("Alle Items (Standard):", texts(g))
        g.shot(os.path.join(out, "all_std.png"))
        n += keys(g, seq)
        v = cells(g)
        strengths = [x for (c, _), x in zip(P.ITEM_CELLS, v) if c in P.ITEM_STR_COLS and c != P.ITEM_COL_LIFE]
        pcts = [P.item_pct(c, x) for c, x in zip(P.ITEM_CELLS, v) if c[0] in P.ITEM_STR_COLS and c[0] != P.ITEM_COL_LIFE]
        check(pcts == [200] * len(strengths), "edit 3 in %d keys: every strength 200 %% (%d cells)" % (n, len(strengths)))
        check([x for (c, _), x in zip(P.ITEM_CELLS, v) if c == P.ITEM_COL_LIFE] == [0, 0, 0], "Liegezeit stays Nie")
        check(v[:P.ITEMD_CELLS] == [0] * P.ITEMD_CELLS, "shares and specials stay")
        check(C.gp_i32(g, P.ITEM_PRESET_VALUE) == 5, "entry Starke Items, which has these values")
        print("Alle Items (200):", texts(g))
        g.shot(os.path.join(out, "all_200.png"))
        C.press(g, "back")
        time.sleep(0.4)
        check(g.menu_state() == P.PAGE_ITEMD and C.sel(g) == P.ITEMD_ITEM_STR0 + P.ITEMX_ALL, "back: the grid, the cursor on Alle Items")
        print("grid (all 200):", texts(g))
        g.shot(os.path.join(out, "grid_all200.png"))
        # 2. Chaos, edits 1 and 2
        open_grid(g, [p[0] for p in P.ITEM_PRESETS].index("ip_chaos") + 1)
        print("grid (Chaos):", texts(g))
        g.shot(os.path.join(out, "grid_chaos.png"))
        n = goto(g, FAKE) + keys(g, ["select"] + ["left"] * 2)
        check(C.sel(g) == FAKE and cell(g, P.ITEM_COL_SHARE, FAKE) == 0, "edit 1 in %d keys: Fakebox Anteil 0" % n)
        g.shot(os.path.join(out, "grid_share0.png"))
        n = goto(g, P.ITEMD_ITEM_STR0 + FAKE)
        check(C.sel(g) == P.ITEMD_ITEM_STR0 + FAKE, "%d keys from its share: the Fakebox's button (%d)" % (n, C.sel(g)))
        line = texts(g)[P.TUNE_LIMIT_ITEM["itemd"] + 1]
        print("line:", line)
        check("Fakebox: " in line or "Fake box: " in line, "the line names the Fakebox")
        g.shot(os.path.join(out, "grid_line.png"))
        n += keys(g, ["select"])
        check(g.menu_state() == P.PAGE_ITEMX, "select: its page")
        print("Fakebox:", texts(g))
        n += keys(g, ["down"] + ["right"] * 6)
        check(cell(g, P.ITEM_COL_HIT, FAKE) == 200, "edit 2 in %d keys: Fakebox Treffer 200 %%" % n)
        g.shot(os.path.join(out, "fakebox.png"))
        C.press(g, "back")
        time.sleep(0.4)
        check(g.menu_state() == P.PAGE_ITEMD and C.sel(g) == P.ITEMD_ITEM_STR0 + FAKE, "Esc: the grid, the cursor on the Fakebox's button")
        line = texts(g)[P.TUNE_LIMIT_ITEM["itemd"] + 1]
        print("line:", line)
        g.shot(os.path.join(out, "grid_line200.png"))
        C.nav(g, "down")
        C.nav(g, "down")
        C.nav(g, "down")
        print("line (Alle Items):", texts(g)[P.TUNE_LIMIT_ITEM["itemd"] + 1])
        g.shot(os.path.join(out, "grid_line_all.png"))
        C.press(g, "select", P.ITEMD_ITEM_STR0 + P.ITEMX_ALL)
        time.sleep(0.4)
        t = texts(g)
        print("Alle Items (Chaos, Fakebox hit 200):", t)
        mixed = {"de": "verschieden", "en": "mixed"}
        check(any(m in x for x in t for m in mixed.values()), "Alle Items shows 'verschieden' (Treffer)")
        g.shot(os.path.join(out, "all_mixed.png"))
        # a step on the mixed row writes every item's cell
        hit_row = P.itemx_rows(P.ITEMX_ALL).index(P.ROW_ITEM_ALL0 + P.ITEM_STR_COLS.index(P.ITEM_COL_HIT))
        C.press(g, "right", hit_row)
        time.sleep(0.3)
        hits = [P.item_pct(c, x) for c, x in zip(P.ITEM_CELLS, cells(g)) if c[0] == P.ITEM_COL_HIT]
        check(len(set(hits)) == 1, "right on the mixed Treffer: one %% for all (%s)" % hits)
        C.set_i32(g, P.ITEM_PERITEM_VALUE, 0)
    finally:
        g.kill()
    mouse_check(out)
    print("RESULT", "ok" if OK[0] else "FAIL")


def mouse_check(out):
    C.restore()
    g = C.G.Game(C.MOUSE_EXE)
    try:
        mouse, click, scan, centre, warps = C.mouse_tools(g)
        setup(g)
        open_grid(g, [p[0] for p in P.ITEM_PRESETS].index("ip_chaos") + 1)
        hits = scan(P.TUNE_LIMIT_ITEM["itemd"], only=[0, 8, P.ITEMD_ITEM_STR0 + FAKE, P.ITEMD_ITEM_STR0 + P.ITEMX_ALL])
        found = sorted({k[0] for k in hits})
        check(found == sorted([0, 8, P.ITEMD_ITEM_STR0 + FAKE, P.ITEMD_ITEM_STR0 + P.ITEMX_ALL]), "hovered: %s" % found)
        check(all((n, 1) in hits and (n, 2) in hits for n in (0, 8)), "the cells have both arrows")
        key = next((k for k in hits if k[0] == P.ITEMD_ITEM_STR0 + FAKE), None)
        if key:
            mouse(*centre(hits, key))
            click()
            time.sleep(0.3)
        check(g.menu_state() == P.PAGE_ITEMX, "a click on the Fakebox's button opens its page")
        before = cell(g, P.ITEM_COL_SIZE, FAKE)
        hits = scan(P.ITEMX_SLOTS + 1, only=[0, P.ITEMX_SLOTS])
        key = (0, 2)
        if key in hits:
            mouse(*centre(hits, key))
            click()
            time.sleep(0.3)
        check(cell(g, P.ITEM_COL_SIZE, FAKE) == before + 25, "a click on Größe's right arrow: +25 (%d -> %d)" % (before, cell(g, P.ITEM_COL_SIZE, FAKE)))
        key = next((k for k in hits if k[0] == P.ITEMX_SLOTS), None)
        if key:
            mouse(*centre(hits, key))
            click()
            time.sleep(0.4)
        # (the selection then follows the mouse, which still points where "Zurück" was)
        check(g.menu_state() == P.PAGE_ITEMD, "a click on Zurück: the grid (%Xh)" % g.menu_state())
        g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
        C.set_i32(g, P.ITEM_PERITEM_VALUE, 0)
    finally:
        g.kill()


if __name__ == "__main__":
    main(sys.argv[1])
