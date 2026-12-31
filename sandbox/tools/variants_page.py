"""The page of an item's variants (1.14, issue #43) without a race. Belongs in sandbox/tools/.
usage: variants_page.py <out dir> [look] [items] [symbol] [race] [parity] [mouse] [doc]     (E2E_PLANNERS: the patch memory, printed by the patcher)

look    pictures: the grid with the variants open and closed, the explanations; an edit by keys, "Neue Variante", "Löschen",
        back.
items   pictures: the page of every item with five variants, of one item with one to five; the widths.
symbol  the column "Symbol": left and right through all nine looks (the values, the explanation; a picture of each, closed
        and open).
race    the textures of the pictures: many times on the page and into races and back; nothing is loaded twice.
parity[seed]  random variants of every item: the page's code reads and writes the settings as the model's var_load and
        var_save do; random steps, further and fewer variants compared with the model after each key.
doc     the pictures of the docs, the walkthrough's page and goal, "Erweitert".
mouse   the arrows, "Löschen", "Neue Variante", "Zurück" by mouse.
MHK2_GAME=game_en for the English pages."""
import os
import random
import re
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.join(os.getcwd(), "sandbox", "tools")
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


def explained(g):
    return C.plain(C.items(g)[Q.VARS_ITEM_INFO][2])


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
    page(g, 4)
    for col in range(Q.VARS_COLS):
        cursor(g, 2 * Q.VARS_COLS + col)
        time.sleep(0.3)
        shot("hole5_col%d" % col)
    # keys: from the grid's button to the page and back
    preset(g, "ip_std")
    g.page(Q.PAGE_ITEMD)
    time.sleep(0.4)
    C.press(g, "select", Q.ITEMD_ITEM_STR0 + 5)
    time.sleep(0.4)
    check(g.menu_state() == Q.PAGE_VARS and C.sel(g) == 0, "the grid's button opens the page")
    C.press(g, "select", Q.VARS_ITEM_NEW)
    time.sleep(0.4)
    check(len(shown(g, 5)) == 3 and C.sel(g) == 2 * Q.VARS_COLS + Q.VARS_COL_SHARE, "Neue Variante: three, the cursor on its share (%d)" % C.sel(g))
    shot("fake_new")
    C.press(g, "select", 2 * Q.VARS_COLS + Q.VARS_COL_DEL)
    time.sleep(0.4)
    check(len(shown(g, 5)) == 2 and C.sel(g) == Q.VARS_COLS + Q.VARS_COL_DEL, "Löschen: two, the cursor on the one before (%d)" % C.sel(g))
    check(block(g) == bytes(Q.VAR_BLOCK) and C.gp_i32(g, Q.ITEM_PRESET_VALUE) == Q.ITEMS_STD, "back at Standard: the same bytes, the entry again")
    C.press(g, "select", Q.VARS_COLS + Q.VARS_COL_DEL)
    time.sleep(0.4)
    check(len(shown(g, 5)) == 1 and C.sel(g) == Q.VARS_ITEM_NEW, "Löschen: one, the cursor on Neue Variante")
    shot("fake_one")
    for _ in range(Q.VAR_MAX - 1):
        C.press(g, "select", Q.VARS_ITEM_NEW)
        time.sleep(0.4)
    new, last = C.items(g, raw=True)[Q.VARS_ITEM_NEW], (Q.VAR_MAX - 1) * Q.VARS_COLS + Q.VARS_COL_SHARE
    check(new[0] == 0 and "<color %s>" % Q.BUTTON_GREY in new[2] and C.sel(g) == last, "five variants: Neue Variante is a grey label, the cursor on the share of the fifth (%d) %r" % (C.sel(g), new))
    shot("fake_five")
    seen = []
    for start in [(Q.VAR_MAX - 1) * Q.VARS_COLS + c for c in range(Q.VARS_COLS)] + [Q.VARS_ITEM_BACK]:
        for way in ("down", "up", "left", "right"):
            if start != Q.VARS_ITEM_BACK and way != "down":
                continue
            g.write(g.menu + 0x148, struct.pack("<i", start))
            time.sleep(0.15)
            if way in ("up", "down"):
                g.write(C.NAV_INJ + 4 * ("up", "down").index(way), struct.pack("<f", 1.0))
            else:
                C.press(g, way)
            time.sleep(0.3)
            seen.append((start, way, C.sel(g)))
    check(all(s[2] != Q.VARS_ITEM_NEW for s in seen), "the keys pass over it: %s" % seen)
    C.press(g, "select", last - Q.VARS_COL_SHARE + Q.VARS_COL_DEL)
    time.sleep(0.4)
    check(len(shown(g, 5)) == 4 and C.items(g, raw=True)[Q.VARS_ITEM_NEW][0] == 1, "Löschen: four, Neue Variante is a button again")
    C.press(g, "select", Q.VARS_ITEM_BACK)
    time.sleep(0.4)
    check(g.menu_state() == Q.PAGE_ITEMD and C.sel(g) == Q.ITEMD_ITEM_STR0 + 5, "Zurück: the grid, the cursor on the item")
    C.press(g, "select", Q.ITEMD_ITEM_STR0 + Q.ITEMX_ALL)
    time.sleep(0.4)
    check(g.menu_state() == Q.PAGE_ITEMX, "Alle Items: its strengths as before")


def widest(item, n):
    """n variants of the item with the widest values."""
    looks = (0x10, 0x22, 0x01, 0x21, 0x12)
    v = [(100 if k < 2 else 5, looks[k], tuple(Q.item_cell_table(Q.ITEM_CELLS[c])[1] for c in Q.var_cells(item))) for k in range(n)]
    return [(100, 0x10, v[0][2])] if n == 1 else v


def items(g, out):
    setup(g)
    for item, n in [(i, Q.VAR_MAX) for i in range(Q.ITEMS_N)] + [(4, n) for n in range(1, Q.VAR_MAX)]:
        put(g, *M.var_save(list(Q.item_std_values()), bytes(Q.VAR_BLOCK), item, widest(item, n)))
        page(g, item)
        cursor(g, 0)
        time.sleep(0.3)
        g.shot(os.path.join(out, "item%d_%d.png" % (item, n)))
        check(shown(g, item) == widest(item, n) and not any("NOT*FOUND" in t for t in texts(g)), "item %d, %d variants" % (item, n))


def symbol(g, out):
    """Every look through the keys, its explanation, a picture closed and open."""
    setup(g)
    put(g, *M.var_save(list(Q.item_std_values()), bytes(Q.VAR_BLOCK), 0, FIVE[0][:3]))
    page(g, 0)
    cell = Q.VARS_COLS + Q.VARS_COL_LOOK
    cursor(g, cell)                                         # (from outside: the cell opens, as under the mouse)
    time.sleep(0.3)
    names, seen = set(), []
    at = Q.VAR_LOOKS.index(shown(g, 0)[1][1])
    for k in range(len(Q.VAR_LOOKS) + 1):
        want = Q.VAR_LOOKS[(at + k) % len(Q.VAR_LOOKS)]
        time.sleep(0.15)
        seen.append(shown(g, 0)[1][1] == want and stored_look(g, 0, 1) == want)
        names.add(explained(g))
        g.shot(os.path.join(out, "look%d_open.png" % k))
        C.press(g, "right")
    check(all(seen) and len(seen) == 10, "right: all nine looks, then the first again %s" % seen)
    check(len(names) == 9, "nine explanations: %s" % sorted(names))
    C.press(g, "left")                                      # (ten to the right: one behind the start)
    check(shown(g, 0)[1][1] == Q.VAR_LOOKS[at], "left: back")
    C.press(g, "back")
    time.sleep(0.3)
    g.shot(os.path.join(out, "look_closed.png"))
    # all nine on two pages, for a sheet
    for n, looks in enumerate((Q.VAR_LOOKS[:5], Q.VAR_LOOKS[5:] + (Q.VAR_LOOK_STD,))):
        put(g, *M.var_save(list(Q.item_std_values()), bytes(Q.VAR_BLOCK), 4, [(20, look, (100, 100, 100, 0)) for look in looks]))
        page(g, 4)
        cursor(g, Q.VARS_ITEM_BACK)
        time.sleep(0.3)
        g.shot(os.path.join(out, "looks%d.png" % n))


def stored_look(g, item, v):
    return M.var_load(cells(g), block(g), item)[v][1]


def textures(g):
    """The names of the textures that the game has loaded."""
    m = g.u32(0x005E84E4)
    b, e = struct.unpack("<II", g.read(m + Q.TEX_LIST, 8))
    out = []
    for t in struct.unpack("<%dI" % ((e - b) // 4), g.read(b, e - b)):
        raw = g.read(t + Q.TEX_NAME, 0x1C)
        s = raw[4:20] if struct.unpack_from("<I", raw, 0x18)[0] < 16 else g.read(struct.unpack_from("<I", raw, 4)[0], 80)
        out.append(s.split(b"\0")[0].decode("latin-1"))
    return out


def raster(g, name):
    """The raster of the loaded texture of that name, 0 without one."""
    m = g.u32(0x005E84E4)
    for t, n in zip(struct.unpack("<%dI" % ((g.u32(m + Q.TEX_LIST + 4) - g.u32(m + Q.TEX_LIST)) // 4),
                                  g.read(g.u32(m + Q.TEX_LIST), g.u32(m + Q.TEX_LIST + 4) - g.u32(m + Q.TEX_LIST))), textures(g)):
        if n == name:
            return g.u32(t + Q.TEX_RASTER)
    return 0


def race(g, out):
    """The page before and after races: its textures come once each and go with the menu, the HUD's are as ever."""
    import ghosttest as T
    setup(g)
    menu, hud = sorted(textures(g)), None
    for n in range(3):
        for k in range(40):                                # every item, again and again
            g.write(Q.ITEMX_SEL, struct.pack("<i", k % Q.ITEMS_N))
            g.page(Q.PAGE_VARS)
            time.sleep(0.05)
        time.sleep(0.3)
        now = textures(g)
        more = sorted(now)
        for name in menu:
            if name in more:
                more.remove(name)
            else:
                print("   not there now:", name)
        # (counted over all textures: an earlier part may have opened the page, so the pictures can be there before the first look)
        got = sorted(t for t in now if t.startswith(("pu_", "trackline")))
        check(got == ["pu_%d.png" % i for i in range(1, 9)] + ["trackline.png"], "menu %d: 40 times the page, each picture loaded once: %s" % (n, got))
        g.shot(os.path.join(out, "menu%d.png" % n))
        g.start_time_trial(2, 0)
        T.wait_racing(g)
        time.sleep(1.0)
        now = sorted(textures(g))
        hud = hud or now
        check(now == hud and all(now.count(t) == 1 for t in now if t.startswith(("pu_", "trackline"))), "race %d: the race's own textures, %d, the HUD's pictures once each (twice in the game itself: %s)" % (n, len(now), sorted({t for t in now if now.count(t) > 1} | set(now) ^ set(hud))))
        g.shot(os.path.join(out, "race%d.png" % n))
        g.force_finish((70.0, 70.0, 70.0))
        g.wait_overlay(0x0E, 30)
        if g.select(0) == 0x13:
            g.set_name("Zwischen")
            g.select(0)
        g.select(2)
        time.sleep(2.0)
        check(not [t for t in textures(g) if t.startswith("pu_")], "... back in the menu: none of them")
        setup(g)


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
                v = [(rnd.randrange(0, 101, 5) if rnd.random() < 0.8 else 0, Q.look_num(rnd.choice(Q.VAR_NEW_LOOKS), rnd.randint(1, Q.NUM_MAX)),
                      tuple(rnd.randint(0, Q.item_cell_table(Q.ITEM_CELLS[k])[1]) for k in Q.var_cells(i))) for _ in range(rnd.randint(1, Q.VAR_MAX))]
                values, blk = M.var_save(values, blk, i, v)
        put(g, values, blk)
        page(g, item)
        want = M.var_load(values, blk, item)
        bad += not check(shown(g, item) == want, "load %d: %s / %s" % (item, shown(g, item), want), quiet=True)
        for _ in range(6):
            cols = Q.VARS_COL_STR + len(Q.var_cells(item))
            act = rnd.random()
            if act < 0.15 and len(want) < Q.VAR_MAX:
                press("select", Q.VARS_ITEM_NEW)
                want = M.var_add(want)
                what = "new"
            elif act < 0.3 and len(want) > 1:
                v = rnd.randrange(1, len(want))
                press("select", v * Q.VARS_COLS + Q.VARS_COL_DEL)
                want = M.var_delete(want, v)
                what = "delete %d" % v
            else:
                v, r, way = rnd.randrange(len(want)), rnd.randrange(cols), rnd.choice((-1, 1))
                press("left" if way < 0 else "right", v * Q.VARS_COLS + r)
                share, mark, st = want[v]
                if r == Q.VARS_COL_SHARE:
                    want[v] = (M.var_share_step(share, way), mark, st)
                elif r == Q.VARS_COL_LOOK:
                    want[v] = (share, Q.look_num(Q.VAR_LOOKS[(Q.VAR_LOOKS.index(mark & 0xFF) + way) % len(Q.VAR_LOOKS)], Q.var_num(mark)), st)
                elif r == Q.VARS_COL_NUM:
                    want[v] = (share, Q.look_num(mark & 0xFF, min(Q.NUM_MAX, max(1, Q.var_num(mark) + way))), st)
                else:
                    k = Q.var_cells(item)[r - Q.VARS_COL_STR]
                    tmp = list(Q.item_std_values())
                    tmp[k] = st[r - Q.VARS_COL_STR]
                    st = list(st)
                    st[r - Q.VARS_COL_STR] = M.item_step(Q.ROW_ITEM_CELL0 + k, tmp, way)
                    want[v] = (share, mark, tuple(st))
                what = "variant %d column %d way %d" % (v, r, way)
            values, blk = M.var_save(values, blk, item, want)
            shares = [x[0] for x in want]
            told = [C.plain(C.items(g)[k * Q.VARS_COLS + Q.VARS_COL_SHARE][2]).strip("<>«»◀▶ ") for k in range(len(want))]
            bad += not check([[int(x) for x in re.findall(r"\d+", t)[-2:]] for t in told] == [[c, M.var_pct(shares, k)] for k, c in enumerate(shares)],
                             "the shares and their percent: %s, %s" % (told, shares), quiet=True)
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
            hits = scan(limit, only=[item], dy=23 if item >= Q.VARS_CELLS else 12)
            key = next((k for k in hits if k[0] == item and (not arrow or k[1] == arrow)), None)
            if not check(key, "item %d can be hovered" % item):
                return
            move(*centre(hits, key))
            click()
            time.sleep(0.4)
        hit(Q.VARS_COLS + Q.VARS_COL_SHARE, 2)
        check([v[0] for v in shown(g, 5)] == [100, 5], "right arrow of Spezial's share: 100 and 5")
        for arrow, look in ((2, 0x00), (1, 0x22), (1, 0x12)):
            hit(Q.VARS_COLS + Q.VARS_COL_LOOK, arrow)
            check(shown(g, 5)[1][1] == look, "arrow %d of its Symbol: %02X" % (arrow, shown(g, 5)[1][1]))
        hit(Q.VARS_COLS + Q.VARS_COL_STR, 1)
        check(shown(g, 5)[1][2][0] == 275, "left arrow of its Größe: %s" % (shown(g, 5)[1][2],))
        hit(Q.VARS_ITEM_NEW, 0)
        check(len(shown(g, 5)) == 3, "Neue Variante")
        hit(2 * Q.VARS_COLS + Q.VARS_COL_DEL, 0)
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
    fake = [(70, Q.look_num(0x01, 3), (50, 50, 0)), (25, 0x10, (200, 100, 0)), (5, 0x22, (1000, 200, 30))]
    for item, v in ((5, fake), (0, [(60, 0x10, (100, 100)), (30, 0x11, (50, 300)), (10, 0x22, (300, 1200))]),
                    (7, [(100, 0x10, (500, 100))])):
        values, blk = M.var_save(values, blk, item, v)
    put(g, values, blk)
    g.page(Q.PAGE_ITEMD)
    time.sleep(0.5)
    cursor(g, Q.ITEMD_ITEM_STR0 + 5)
    time.sleep(0.4)
    shot("doc_grid")
    g.write(g.gp + Q.vname_item(0, 5), b"Big\0\0\0\0\0Monster\0")          # (names of the player, 1.14-pre202)
    page(g, 5)
    cursor(g, Q.VARS_COLS + Q.VARS_COL_LOOK)
    time.sleep(0.4)
    shot("doc_variants")
    g.write(g.gp + Q.vname_item(0, 5), bytes(Q.VNAME_ITEM))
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
    if {"look", "doc", "items", "symbol", "race"} & set(what) or any(w.startswith("parity") for w in what):
        C.restore()
        g = C.G.Game(C.NEW_EXE)
        try:
            for name, part in (("look", look), ("items", items), ("symbol", symbol), ("race", race)):
                if name in what:
                    part(g, out)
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
    sys.exit(1 if not OK[0] else 0)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or ["look", "items", "symbol", "race", "parity", "mouse"])
