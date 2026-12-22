"""The page of an item's variants (1.14, issue #43) without a race. Belongs in .claude/sandbox/tools/.
usage: variants_page.py <out dir> [look] [parity] [mouse]     (E2E_PLANNERS: the patch memory, printed by the patcher)

look    pictures: the grid with the variants open and closed, the page with two, one, five variants, of the items with
        the most and the fewest strengths; the explanations; an edit by keys, "Neue Variante", "Löschen", back.
parity[seed]  random variants of every item: the page's code reads and writes the settings as the model's var_load and
        var_save do; random steps, further and fewer variants compared with the model after each key.
doc     the pictures of the docs, the walkthrough's page and goal, "Erweitert".
mouse   the arrows, "Löschen", "Neue Variante", "Zurück" by mouse.
MHK2_GAME=game_en with an English text-20.csv for the English pages."""
import os
import random
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.join(os.getcwd(), ".claude", "sandbox", "tools")
if not os.path.exists(os.path.join(TOOLS, "classtest.py")):
    TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import classtest as C
import kart_size_test as K
P = C.P
from mhk2patch import model as M
import mhk2patch.consts as Q

BASE = int(os.environ.get("E2E_PLANNERS", "8D2000"), 16)
OK = [True]


def check(cond, what, quiet=False):
    if not (quiet and cond):
        print(("ok   " if cond else "FAIL ") + what, flush=True)
    OK[0] &= bool(cond)
    return bool(cond)


def cells(g):
    return list(struct.unpack("<%di" % len(Q.ITEM_CELLS), g.read(g.gp + Q.ITEM_CELL_VALUES, 4 * len(Q.ITEM_CELLS))))


def block(g):
    return g.read(g.gp + Q.var_block(0), Q.VAR_BLOCK)


def put(g, values, blk):
    g.write(g.gp + Q.ITEM_CELL_VALUES, struct.pack("<%di" % len(values), *values))
    g.write(g.gp + Q.var_block(0), blk)


def shown(g, item, name="km_vpage"):
    """The expanded variants in the game's memory as the model has them."""
    data = g.read(K.km(BASE, name) + (Q.VAR_W * item if name == "km_var" else 0), Q.VAR_W)
    n = struct.unpack_from("<I", data)[0]
    out = []
    for v in range(n):
        f = struct.unpack_from("<6i", data, 4 + Q.VAR_V * v)
        out.append((f[0], f[1], tuple(f[2:2 + len(Q.var_cells(item))])))
    return out


def cursor(g, item):
    g.write(g.menu + 0x148, struct.pack("<i", item))


def texts(g):
    return [t for _, _, t in C.items(g)]


def setup(g, tour=True):
    C.set_i32(g, 0x10, 2)
    C.set_i32(g, C.UNLOCKED, 5)
    g.write(g.gp + Q.TOUR_MARK, struct.pack("<4I", Q.TOUR_MAGIC, Q.TOUR_STEPS, Q.TOUR_DONE_ALL if tour else Q.TOUR_DONE_OLD, 0))
    g.page(C.PAGE_CHAMP)
    time.sleep(0.8)
    C.set_i32(g, Q.ITEM_PERITEM_VALUE, 1)


def page(g, item):
    g.write(Q.ITEMX_SEL, struct.pack("<i", item))
    g.page(Q.PAGE_VARS)
    time.sleep(0.4)


def preset(g, name):
    values = Q.item_preset_values([p[0] for p in Q.ITEM_PRESETS].index(name) + 1)
    put(g, values, bytes(Q.VAR_BLOCK))
    return values


FIVE = {0: [(35, 0x10, (100, 100)), (25, 0x01, (50, 50)), (20, 0x22, (300, 100)), (15, 0x11, (100, 400)), (5, 0x20, (1200, 1200))],
        4: [(20, 0x10, (100, 100, 100, 0)), (20, 0x01, (50, 50, 100, 20)), (20, 0x22, (300, 200, 100, 0)),
            (20, 0x11, (200, 100, 400, 60)), (20, 0x21, (1200, 1200, 1200, 5))],
        7: [(50, 0x10, (500, 100)), (50, 0x12, (6000, 1200))]}


def look(g, out):
    shot = lambda name: g.shot(os.path.join(out, name + ".png"))
    setup(g, tour=False)
    preset(g, "ip_chaos")
    g.page(Q.PAGE_ITEMD)
    time.sleep(0.5)
    shot("grid_closed")
    check(C.items(g)[Q.ITEMS_N][0] == 3 and texts(g)[Q.ITEMS_N], "closed: the column Spezial has its cells")
    setup(g)
    values = preset(g, "ip_chaos")
    for item, v in FIVE.items():
        values, blk = M.var_save(values, block(g), item, v)
        put(g, values, blk)
    g.page(Q.PAGE_ITEMD)
    time.sleep(0.5)
    print("grid:", texts(g))
    check(not any(texts(g)[Q.ITEMS_N:2 * Q.ITEMS_N]), "open: no cells of Spezial")
    cursor(g, Q.ITEMD_ITEM_STR0 + 4)
    time.sleep(0.3)
    shot("grid_open")
    for item, name in ((0, "missile5"), (4, "hole5"), (7, "turbo2"), (5, "fake_default")):
        page(g, item)
        print(name, texts(g))
        shot(name)
    page(g, 4)
    for row in range(Q.VARS_ROWS):
        cursor(g, 2 * Q.VARS_ROWS + row)
        time.sleep(0.3)
        shot("hole5_row%d" % row)
    # keys: from the grid's button to the page and back
    preset(g, "ip_std")
    g.page(Q.PAGE_ITEMD)
    time.sleep(0.4)
    C.press(g, "select", Q.ITEMD_ITEM_STR0 + 5)
    time.sleep(0.4)
    check(g.menu_state() == Q.PAGE_VARS and C.sel(g) == 0, "the grid's button opens the page")
    C.press(g, "select", Q.VARS_ITEM_NEW)
    time.sleep(0.4)
    check(len(shown(g, 5)) == 3 and C.sel(g) == 2 * Q.VARS_ROWS, "Neue Variante: three, the cursor on its chance (%d)" % C.sel(g))
    shot("fake_new")
    C.press(g, "select", 2 * Q.VARS_ROWS + Q.VARS_ROW_DEL)
    time.sleep(0.4)
    check(len(shown(g, 5)) == 2 and C.sel(g) == Q.VARS_ROWS + Q.VARS_ROW_DEL, "Löschen: two, the cursor on the one before (%d)" % C.sel(g))
    check(block(g) == bytes(Q.VAR_BLOCK) and C.gp_i32(g, Q.ITEM_PRESET_VALUE) == Q.ITEMS_STD, "back at Standard: the same bytes, the entry again")
    C.press(g, "select", Q.VARS_ROWS + Q.VARS_ROW_DEL)
    time.sleep(0.4)
    check(len(shown(g, 5)) == 1 and C.sel(g) == Q.VARS_ITEM_NEW, "Löschen: one, the cursor on Neue Variante")
    shot("fake_one")
    C.press(g, "select", Q.VARS_ITEM_BACK)
    time.sleep(0.4)
    check(g.menu_state() == Q.PAGE_ITEMD and C.sel(g) == Q.ITEMD_ITEM_STR0 + 5, "Zurück: the grid, the cursor on the item")
    C.press(g, "select", Q.ITEMD_ITEM_STR0 + Q.ITEMX_ALL)
    time.sleep(0.4)
    check(g.menu_state() == Q.PAGE_ITEMX, "Alle Items: its strengths as before")


def parity(g, seed=7, secs=55):
    setup(g)
    rnd, n, end = random.Random(seed), 0, time.time() + secs

    def press(key, item):                             # (C.press waits 0.6 s)
        if key != "select":                           # (from outside: the cell opens, as in C.press)
            g.write(g.menu + 0x148, struct.pack("<i", -1))
            time.sleep(0.06)
        g.write(g.menu + 0x148, struct.pack("<i", item))
        g.write(C.O.MENU_INJ + 4 * C.O.KEYS[key], struct.pack("<f", 1.0))
        time.sleep(0.12)
    bad = 0
    while time.time() < end:
        n += 1
        item = rnd.randrange(Q.ITEMS_N)
        values, blk = list(Q.item_std_values()), bytes(Q.VAR_BLOCK)
        for i in range(Q.ITEMS_N):
            for k in Q.var_cells(i):
                lo, hi, _, _ = Q.item_cell_table(Q.ITEM_CELLS[k])
                values[k] = rnd.randint(lo, hi)
            values[Q.ITEMS_N + i] = rnd.randrange(0, 101, 5)
            if rnd.random() < 0.6:
                c = sorted([0, 100] + [rnd.randrange(0, 101, 5) for _ in range(rnd.randint(1, Q.VAR_MAX) - 1)])
                v = [(b - a, rnd.choice(Q.VAR_NEW_LOOKS), tuple(rnd.randint(0, Q.item_cell_table(Q.ITEM_CELLS[k])[1]) for k in Q.var_cells(i)))
                     for a, b in zip(c, c[1:])]
                values, blk = M.var_save(values, blk, i, v)
        put(g, values, blk)
        page(g, item)
        want = M.var_load(values, blk, item)
        bad += not check(shown(g, item) == want, "load %d: %s / %s" % (item, shown(g, item), want), quiet=True)
        for _ in range(6):
            rows = 3 + len(Q.var_cells(item))
            act = rnd.random()
            if act < 0.15 and len(want) < Q.VAR_MAX:
                press("select", Q.VARS_ITEM_NEW)
                want = M.var_add(want)
                what = "new"
            elif act < 0.3 and len(want) > 1:
                v = rnd.randrange(1, len(want))
                press("select", v * Q.VARS_ROWS + Q.VARS_ROW_DEL)
                want = M.var_delete(want, v)
                what = "delete %d" % v
            else:
                v, r, way = rnd.randrange(len(want)), rnd.randrange(rows), rnd.choice((-1, 1))
                press("left" if way < 0 else "right", v * Q.VARS_ROWS + r)
                chance, mark, st = want[v]
                if r == 0:
                    want = [(c,) + tuple(x[1:]) for c, x in zip(M.var_chance_step([x[0] for x in want], v, way), want)]
                elif r == 1:
                    want[v] = (chance, mark & 0xF0 | (mark % 16 + way) % len(Q.VAR_COLORS), st)
                elif r == 2:
                    want[v] = (chance, mark & 15 | (mark // 16 + way) % len(Q.VAR_SIZES) << 4, st)
                else:
                    k = Q.var_cells(item)[r - 3]
                    tmp = list(Q.item_std_values())
                    tmp[k] = st[r - 3]
                    st = list(st)
                    st[r - 3] = M.item_step(Q.ROW_ITEM_CELL0 + k, tmp, way)
                    want[v] = (chance, mark, tuple(st))
                what = "variant %d row %d way %d" % (v, r, way)
            values, blk = M.var_save(values, blk, item, want)
            if not check(shown(g, item) == want and cells(g) == values and block(g) == blk,
                         "item %d, %s: %s, wanted %s%s%s" % (item, what, shown(g, item), want, "" if cells(g) == values else " (cells)",
                                                             "" if block(g) == blk else " (block)"), quiet=True):
                bad += 1
                break
    print("parity: %d settings, %d wrong" % (n, bad))


def mouse(out):
    C.restore()
    g = C.G.Game(C.MOUSE_EXE)
    try:
        move, click, scan, centre, warps = C.mouse_tools(g)
        setup(g)
        preset(g, "ip_std")
        page(g, 5)

        def hit(item, arrow, limit=Q.VARS_ITEM_INFO):
            hits = scan(limit, only=[item])
            key = next((k for k in hits if k[0] == item and (not arrow or k[1] == arrow)), None)
            if not check(key, "item %d can be hovered" % item):
                return
            move(*centre(hits, key))
            click()
            time.sleep(0.4)
        hit(Q.VARS_ROWS, 2)
        check([v[0] for v in shown(g, 5)] == [95, 5], "right arrow of Spezial's chance: 95 / 5")
        hit(Q.VARS_ROWS + 3, 1)
        check(shown(g, 5)[1][2][0] == 275, "left arrow of its Größe: %s" % (shown(g, 5)[1][2],))
        hit(Q.VARS_ITEM_NEW, 0)
        check(len(shown(g, 5)) == 3, "Neue Variante")
        hit(2 * Q.VARS_ROWS + Q.VARS_ROW_DEL, 0)
        check(len(shown(g, 5)) == 2, "Löschen")
        hit(Q.VARS_ITEM_BACK, 0)
        check(g.menu_state() == Q.PAGE_ITEMD, "Zurück")
        g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
    finally:
        g.kill()


def doc(g, out):
    """The pictures of the docs, the walkthrough's pages of the last two steps and its goal, "Erweitert"."""
    shot = lambda name: g.shot(os.path.join(out, name + ".png"))
    setup(g)
    values, blk = preset(g, "ip_chaos"), bytes(Q.VAR_BLOCK)
    fake = [(70, 0x01, (50, 50, 0)), (25, 0x10, (200, 100, 0)), (5, 0x22, (1000, 200, 30))]
    for item, v in ((5, fake), (0, [(60, 0x10, (100, 100)), (30, 0x11, (50, 300)), (10, 0x22, (300, 1200))]),
                    (7, [(100, 0x10, (500, 100))])):
        values, blk = M.var_save(values, blk, item, v)
    put(g, values, blk)
    g.page(Q.PAGE_ITEMD)
    time.sleep(0.5)
    cursor(g, Q.ITEMD_ITEM_STR0 + 5)
    time.sleep(0.4)
    shot("doc_grid")
    page(g, 5)
    cursor(g, Q.VARS_ROWS + 3)
    time.sleep(0.4)
    shot("doc_variants")
    C.set_i32(g, Q.ITEM_PRESET_VALUE, Q.ITEMS_CHANGED)
    g.page(Q.PAGE_ERW)
    time.sleep(0.5)
    shot("advanced")
    for k, name in ((Q.TOUR_STEPS, "tour6"), (Q.TOUR_VARS, "tour_vars")):
        g.write(g.gp + Q.TOUR_MARK, struct.pack("<4I", Q.TOUR_MAGIC, Q.TOUR_STEPS, Q.TOUR_DONE_ALL, 1 << k))
        g.write(K.km(BASE, "km_tseen"), bytes(4))
        g.page(0)
        time.sleep(0.6)
        shot(name)
    g.write(g.gp + Q.TOUR_MARK, struct.pack("<4I", Q.TOUR_MAGIC, Q.TOUR_STEPS, Q.TOUR_DONE_ALL & ~(1 << Q.TOUR_VARS), 0))
    g.page(C.PAGE_CHAMP)
    time.sleep(0.6)
    shot("goal")


def main(out, what):
    os.makedirs(out, exist_ok=True)
    if {"look", "doc"} & set(what) or any(w.startswith("parity") for w in what):
        C.restore()
        g = C.G.Game(C.NEW_EXE)
        try:
            if "look" in what:
                look(g, out)
            if "doc" in what:
                doc(g, out)
            for w in what:
                if w.startswith("parity"):
                    parity(g, int(w[6:] or 7))
        finally:
            g.kill()
    if "mouse" in what:
        mouse(out)
    print("RESULT", "ok" if OK[0] else "FAIL")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or ["look", "parity", "mouse"])
