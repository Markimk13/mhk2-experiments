"""The tables (payload/grid.py, 1.14): the cursor by arrow keys, open and closed cells, the keys for more than one
step, the mouse. No race, no keyboard, focus or mouse of the user.

usage: grid_test.py <out dir> chars|items|vars|down|keys|mouse ...      (several at once: each in its own process)

chars, items, vars   a walk of random arrow keys over the page against model.page_target; Enter opens a cell (type 3,
                     arrows), left / right change it, Enter or Esc closes it (type 1, » «), up / down close and move;
                     Ja / Nein turns around with Enter; Esc on a closed cell leaves the page. Pictures.
down                 the buttons from every column: "Zurück", and up again into the column; "Tuning" > "Bearbeiten"
                     with a built-in and an own preset.
keys                 Bild auf / ab, Pos1, Ende on a page with one column and in the tables; left / right held: faster.
mouse                (ghost_mouse.exe) the mouse opens the cell it is on; its arrows change the value."""
import os
import random
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import classtest as C
from nav_test import key
P = C.P
import mhk2patch.consts as Q
from mhk2patch import model as M

bad = []


def check(cond, what, got=""):
    print(("ok   " if cond else "FAIL ") + what + ("" if cond else "   got " + str(got)), flush=True)
    if not cond:
        bad.append(what)


def layout(g):
    """(type, x, y) of the page's items; the selected closed cell counts as the arrow item it is."""
    begin, end = struct.unpack("<II", g.read(g.menu + 0x134, 8))
    raw = g.read(begin, end - begin)
    return [struct.unpack_from("<i", raw, k)[:1] + struct.unpack_from("<ff", raw, k + 0x24) for k in range(0, len(raw), 0x54)]


def column(g):
    """The column that up and down keep, from the game (km_gx)."""
    return struct.unpack("<f", g.read(C.km_field("km_gx"), 4))[0]


def kind(g):
    return layout(g)[C.sel(g)][0]


def state(g):
    return struct.unpack("<i", g.read(C.km_field("km_gstate"), 4))[0]


def cell(g, item):
    return C.items(g, raw=True)[item][2]


def goto(g, target):
    """By arrow keys only, as a player does: along the row, then the column; returns the number of presses."""
    if state(g) == Q.GRID_OPEN:                                # (else left / right change its value)
        C.press(g, "back")
    items = layout(g)
    todo, seen = [(C.sel(g), column(g), ())], set()
    while todo:                                                # the shortest way, breadth first
        item, x, way = todo.pop(0)
        if item == target:
            break
        for w in range(4):
            t = M.page_target(g.menu_state(), items, item, w, x)
            nx = items[t][1] if w > 1 else x
            if (t, nx) not in seen:
                seen.add((t, nx))
                todo.append((t, nx, way + (w,)))
    for w in way:
        key(g, ("up", "down", "left", "right")[w])
    return len(way)


def walk(g, steps, seed):
    rnd, items, wrong = random.Random(seed), layout(g), []
    item, x = C.sel(g), column(g)
    for _ in range(steps):
        way = rnd.randrange(4)
        want = M.page_target(g.menu_state(), items, item, way, x)
        key(g, ("up", "down", "left", "right")[way])
        if C.sel(g) != want:
            wrong.append((item, way, want, C.sel(g)))
        x = items[C.sel(g)][1] if way > 1 and C.sel(g) != item else x          # (the game keeps the column when the key leads nowhere)
        item = C.sel(g)
    check(not wrong, "%d random arrow keys go where the model says" % steps, wrong[:4])


def cell_check(g, item, value, name):
    """Open, change, close: value() reads what the cell stores."""
    goto(g, item)
    check((C.sel(g), kind(g), state(g)) == (item, 1, Q.GRID_CLOSED), "%s: reached by keys, closed" % name, (C.sel(g), kind(g), state(g)))
    v0 = value()
    C.press(g, "select")
    check((kind(g), state(g), value()) == (3, Q.GRID_OPEN, v0), "... Enter opens it, the value stays", (kind(g), state(g), value()))
    C.press(g, "right")
    v1 = value()
    check(v1 != v0 and C.sel(g) == item, "... right changes it", (v0, v1, C.sel(g)))
    C.press(g, "left")
    check(value() == v0, "... left changes it back", value())
    page = g.menu_state()
    C.press(g, "back")
    check((g.menu_state(), kind(g), state(g)) == (page, 1, Q.GRID_CLOSED), "... Esc closes it, the page stays", (g.menu_state(), kind(g)))
    C.press(g, "select")
    C.press(g, "select")
    check((kind(g), value()) == (1, v0), "... Enter twice: open and closed", (kind(g), value()))
    C.press(g, "select")
    key(g, "up")
    check(C.sel(g) != item and state(g) != Q.GRID_OPEN and layout(g)[item][0] == 3 and value() == v0, "... up closes it and moves on",
          (C.sel(g), state(g), layout(g)[item][0]))


def ready(g, cls=2):
    C.set_i32(g, 0x10, cls)
    C.set_i32(g, C.UNLOCKED, 5)
    g.write(g.gp + Q.TOUR_MARK, struct.pack("<4I", Q.TOUR_MAGIC, Q.TOUR_STEPS, Q.TOUR_DONE_ALL, 0))
    g.page(C.PAGE_CHAMP)
    time.sleep(0.8)


def chars(g, out):
    g.page(P.PAGE_CHARS)
    time.sleep(0.8)
    check((C.sel(g), kind(g)) == (0, 1), "Fahrer opens on its first cell, closed", (C.sel(g), kind(g)))
    g.shot(os.path.join(out, "chars_closed.png"))
    n = goto(g, Q.CHARS_ITEM_DU)
    check(C.sel(g) == Q.CHARS_ITEM_DU and n <= 10, "Größe of Du in at most 10 presses", n)
    walk(g, 60, 1)
    size = lambda: g.read(g.gp + Q.CHAR_SIZE_VALUES + 4 * Q.CHARS, 1)[0]
    cell_check(g, Q.CHARS_ITEM_DU, size, "Größe of Du")
    goto(g, Q.CHARS_ITEM_DU)
    g.shot(os.path.join(out, "chars_du_closed.png"))
    C.press(g, "select")
    g.shot(os.path.join(out, "chars_du_open.png"))
    C.press(g, "back")
    on = lambda: C.gp_i32(g, Q.CHAR_ON_VALUES + 4)
    goto(g, 1)
    v = on()
    C.press(g, "select")
    check((on(), kind(g)) == (1 - v, 1), "An of Lesshuhn: Enter turns it around, no open cell", (v, on(), kind(g)))
    C.press(g, "select")
    check(on() == v, "... and back", on())
    C.press(g, "back")
    check(g.menu_state() == P.PAGE_FIGL, "Esc on a closed cell: the list of presets", g.menu_state())


def grid_items(g, out):
    g.page(P.PAGE_ITEMD)
    time.sleep(0.8)
    walk(g, 60, 2)
    share = lambda: C.gp_i32(g, Q.ITEM_CELL_VALUES + 4 * 5)
    cell_check(g, 5, share, "Anteil of the Fakebox")
    goto(g, Q.ITEMD_ITEM_STR0 + 5)
    g.shot(os.path.join(out, "items_button.png"))
    C.press(g, "select")
    check(g.menu_state() == P.PAGE_VARS, "Enter on a button of the grid: its variants", g.menu_state())
    C.press(g, "back")
    check((g.menu_state(), C.sel(g)) == (P.PAGE_ITEMD, Q.ITEMD_ITEM_STR0 + 5), "Esc: back on that button", C.sel(g))
    key(g, "left")
    check((C.sel(g), state(g)) == (5, Q.GRID_CLOSED), "left: the item's share", (C.sel(g), state(g)))


def variants(g, out):
    g.write(P.ITEMX_SEL, struct.pack("<i", 5))
    g.page(P.PAGE_VARS)
    time.sleep(0.8)
    goto(g, Q.VARS_ITEM_NEW)
    C.press(g, "select")
    check((C.sel(g), kind(g)) == (2 * Q.VARS_COLS + Q.VARS_COL_SHARE, 1), "Neue Variante: the cursor on its share, closed", (C.sel(g), kind(g)))
    walk(g, 60, 3)
    look = lambda: g.u32(C.km_field("km_vpage") + 4 + Q.VAR_V + 4)
    for col, name in ((Q.VARS_COL_SHARE, "share"), (Q.VARS_COL_LOOK, "look"), (Q.VARS_COL_STR, "size")):
        cell_check(g, Q.VARS_COLS + col, look if col == Q.VARS_COL_LOOK else lambda: cell(g, Q.VARS_COLS + col), "variant 2, " + name)
    goto(g, Q.VARS_COLS + Q.VARS_COL_STR)
    g.shot(os.path.join(out, "vars_closed.png"))
    C.press(g, "select")
    g.shot(os.path.join(out, "vars_open.png"))
    C.press(g, "back")
    C.press(g, "back")
    check(g.menu_state() == P.PAGE_ITEMD, "Esc on a closed cell: the grid", g.menu_state())


def down(g, out):
    """Down through every column of the pages with values: "Zurück" is the first button reached, up from it the value."""
    def column_walk(name, page):
        first, back = Q.GRID_BACK[page]
        items, wrong = layout(g), []
        top = min(y for n, (t, x, y) in enumerate(items[:first]) if t not in (0, 2))
        for n, (t, x, y) in enumerate(items[:first]):
            if t in (0, 2) or y > top + Q.GRID_ROW_TOL:
                continue
            g.page(page)
            time.sleep(0.4)
            if page != P.PAGE_KART:
                goto(g, n)
            at = [C.sel(g)]
            while at[-1] < first and len(at) < 14:
                key(g, "down")
                at.append(C.sel(g))
            key(g, "up")
            up = C.sel(g)
            g.page(page)
            time.sleep(0.4)
            if page != P.PAGE_KART:
                goto(g, n)
            else:
                C.nav(g, "up", n)
            if page != P.PAGE_KART:
                key(g, "up")
            if (at[-1], up, C.sel(g)) != (back, at[-2], back):
                wrong.append((n, at, up, C.sel(g)))
        check(not wrong, "%s: down and up from every column to Zurück, up from it back to the value" % name, wrong[:4])

    for name, page in (("Fahrer", P.PAGE_CHARS), ("Items", P.PAGE_ITEMD), ("variants", P.PAGE_VARS)):
        g.write(P.ITEMX_SEL, struct.pack("<i", 5))
        g.page(page)
        time.sleep(0.8)
        column_walk(name, page)
    C.set_i32(g, 0x10, 5)
    g.page(P.PAGE_TUNING)
    time.sleep(0.6)
    C.press(g, "select", Q.PICK_ITEM_EDIT)
    check(g.menu_state() == P.PAGE_KART, "Tuning: Bearbeiten", g.menu_state())
    column_walk("Tuning, built-in", P.PAGE_KART)
    C.press(g, "select", Q.EDIT_ITEM_SAVE)                     # an own preset: the name page, then its edit page
    time.sleep(0.5)
    g.page(P.PAGE_KART)
    time.sleep(0.6)
    shown = [k for k in range(Q.EDIT_ITEM_SAVE, Q.EDIT_ITEM_BACK + 1) if layout(g)[k][0]]
    check(len(shown) == 5, "Tuning, own preset: five buttons in two lines", shown)
    column_walk("Tuning, own preset", P.PAGE_KART)
    g.page(P.PAGE_KART)
    time.sleep(0.4)
    seen = []
    for _ in range(24):
        key(g, "down")
        seen.append(C.sel(g))
    n = seen.index(Q.EDIT_ITEM_BACK)
    check(seen[n + 1] in (Q.EDIT_ITEM_RENAME, Q.EDIT_ITEM_RESET) and seen[n + 2] == 0, "down again: the lower line, then the first value", seen)
    g.shot(os.path.join(out, "down_kart.png"))


def hold(g, bit, secs):
    g.write(P.REP_INJ, struct.pack("<I", 1 << bit))
    time.sleep(secs)
    g.write(P.REP_INJ, struct.pack("<I", 0))
    time.sleep(0.3)


def keys(g, out):
    C.set_i32(g, 0x10, 5)
    P_UP, P_DOWN, HOME, END = 4, 5, 6, 7
    g.page(P.PAGE_KART)
    time.sleep(0.8)
    power = lambda: C.tune_values(g)[1]
    C.press(g, "right", 1)
    v = power()
    hold(g, P_UP, 0.12)
    check(power() == v + 125, "Motorkraft: Bild auf = 5 steps", (v, power()))
    hold(g, P_DOWN, 0.12)
    check(power() == v, "... Bild ab: back", power())
    hold(g, END, 0.9)
    check(power() == 1000, "... Ende: 1000 %", power())
    g.shot(os.path.join(out, "keys_end.png"))
    hold(g, HOME, 0.12)
    check(power() == 25, "... Pos1: 25 %", power())
    c0 = g.u32(P.REP_COUNT)
    hold(g, 3, 1.9)
    n, want = g.u32(P.REP_COUNT) - c0, (1.0 - P.REP_DELAY) / P.REP_RATE + (1.9 - Q.REP_FAST_AFTER) / Q.REP_FAST
    check(0.75 * want <= n <= 1.15 * want and n > 20, "right held 1.9 s: about %d steps (15 before)" % want, n)
    g.page(P.PAGE_OPP)
    time.sleep(0.8)
    karts = lambda: C.gp_i32(g, Q.TUNE_VALUES + 4 * (Q.ROW_KARTS - 1))
    C.press(g, "right", 0)
    hold(g, END, 0.12)
    check(karts() == P.KARTS_MAX, "Computer-Karts: Ende = the most", karts())
    hold(g, HOME, 0.12)
    check(karts() == Q.KARTS_RANDOM, "... Pos1: Zufall", karts())
    start = lambda: C.gp_i32(g, Q.TUNE_VALUES + 4 * (Q.ROW_STARTPOS - 1))
    C.press(g, "right", 1)
    v = start()
    hold(g, END, 0.12)
    check(start() == 1 - v, "Startplatz (two values): one step only", (v, start()))
    g.page(P.PAGE_CHARS)
    time.sleep(0.8)
    goto(g, Q.CHARS_ITEM_DU)
    size = lambda: g.read(g.gp + Q.CHAR_SIZE_VALUES + 4 * Q.CHARS, 2)
    s = size()
    hold(g, END, 0.12)
    check((size()[0], size()[1], kind(g)) == (Q.size_code(400), s[1], 1), "Größe of Du, closed: Ende = 400 %, Stärke stays", (size()[0], size()[1], kind(g)))
    goto(g, Q.CHARS_ITEM_SAVE)
    hold(g, END, 0.12)
    goto(g, 0)
    C.press(g, "select")
    check(struct.unpack("<i", g.read(C.km_field("km_steps"), 4))[0] <= 0, "a key on a button leaves no steps behind")
    g.write(P.ITEMX_SEL, struct.pack("<i", 5))
    g.page(P.PAGE_VARS)
    time.sleep(0.8)
    goto(g, Q.VARS_COLS + Q.VARS_COL_STR)
    hold(g, END, 0.12)
    check("1200" in cell(g, Q.VARS_COLS + Q.VARS_COL_STR), "size of a variant: Ende = 1200 %", cell(g, Q.VARS_COLS + Q.VARS_COL_STR))
    goto(g, Q.VARS_COLS + Q.VARS_COL_SHARE)
    hold(g, END, 0.12)
    check("100  (50 %)" in cell(g, Q.VARS_COLS + Q.VARS_COL_SHARE) and "100  (50 %)" in cell(g, Q.VARS_COL_SHARE), "share: Ende = 100, both 50 %", (cell(g, Q.VARS_COLS + Q.VARS_COL_SHARE), cell(g, Q.VARS_COL_SHARE)))


def mouse(g, out):
    g.page(P.PAGE_CHARS)
    time.sleep(0.8)
    move, click, scan, centre, _ = C.mouse_tools(g)
    size = lambda: g.read(g.gp + Q.CHAR_SIZE_VALUES + 4 * 3, 1)[0]
    item = Q.CHARS_COL_ITEMS[3] + 3
    hits = {arrow: centre(found, (item, arrow)) for found in [scan(item + 1, (item,))] for _, arrow in found}
    check({0, 1, 2} <= set(hits), "the mouse finds the value and both arrows of a cell", hits)
    if {0, 1, 2} <= set(hits):
        v = size()
        move(*hits[2])
        time.sleep(0.1)
        check(state(g) == Q.GRID_OPEN, "the mouse opens the cell", state(g))
        for _ in range(2):
            move(*hits[2])
            click()
        check(size() == v + 20, "two clicks on the right arrow: + 20", (v, size()))
        move(*hits[1])
        click()
        check(size() == v + 10, "a click on the left arrow: - 10", (v, size()))
        g.shot(os.path.join(out, "mouse_open.png"))
        key(g, "left")
        g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))


def main():
    out, parts = sys.argv[1], sys.argv[2:]
    os.makedirs(out, exist_ok=True)
    for part in parts:
        C.restore()
        exe = C.NEW_EXE if part != "mouse" else os.path.join(os.path.dirname(C.NEW_EXE), "ghost_mouse.exe")
        g = C.G.Game(exe)
        try:
            ready(g)
            {"chars": chars, "items": grid_items, "vars": variants, "down": down, "keys": keys, "mouse": mouse}[part](g, out)
        finally:
            g.kill()
            time.sleep(0.5)
            C.restore()
    print("%d failed" % len(bad))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
