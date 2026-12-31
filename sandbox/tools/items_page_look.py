"""Pictures of the page "Items" (#43 point 2) and of the championship page with its button and
values line, without a race. Belongs in sandbox/tools/. MHK2_GAME=game_en for the English pages. usage: items_page_look.py <out dir>

1. The championship page in stock (3 s, 0 %): its items, a picture.
2. Through "Erweitert" to "Items": must open page 28h; a picture.
3. "right" on both rows (3.5 s, 10 %), "left" twice on the first (2.5 s): the stored values.
4. "back": must go to "Erweitert" with the new values in its line; a picture.
5. Steps at the ends: respawn stops at 1 s and 5 s, special at 0 % and 100 %.
6. "Größe", "Treffer", "Dauer": 100 % with the marker, steps, the ends 0 and 400 %, a picture of each explanation; "Pro Item" on: gone, their
   values stay, off again: back; the page before the walkthrough has them.
MHK2_LANG=<language> for pictures in it."""
import os
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.join(os.getcwd(), "sandbox", "tools")
if not os.path.exists(os.path.join(TOOLS, "classtest.py")):
    TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import classtest as C

P = C.P


def vals(g):
    return C.gp_i32(g, P.ITEM_RESPAWN_VALUE), C.gp_i32(g, P.ITEM_SPECIAL_VALUE)


def main(out):
    os.makedirs(out, exist_ok=True)
    C.restore()
    g = C.G.Game(C.NEW_EXE)
    ok = True
    try:
        C.set_i32(g, 0x10, 2)
        C.set_i32(g, C.UNLOCKED, 5)
        g.page(C.PAGE_CHAMP)
        time.sleep(0.8)
        print("marker %08X, values %s" % (C.gp_i32(g, P.ITEMS_MARK) & 0xFFFFFFFF, vals(g)))
        print("champ:", C.items(g))
        g.shot(os.path.join(out, "champ_stock.png"))
        C.open_items(g)
        time.sleep(0.4)
        print("after select on Items: page %Xh" % g.menu_state())
        ok &= g.menu_state() == P.PAGE_ITEMS
        print("items page:", C.items(g))
        g.shot(os.path.join(out, "items_stock.png"))
        C.press(g, "right", 0)
        C.press(g, "right", P.ITEMS_ITEM_ROWS.index(P.ROW_ITEM_SPECIAL))
        print("right on both: %s" % (vals(g),))
        ok &= vals(g) == (35, 10)
        C.press(g, "left", 0)
        C.press(g, "left", 0)
        print("left twice on the first: %s" % (vals(g),))
        ok &= vals(g) == (25, 10)
        g.shot(os.path.join(out, "items_changed.png"))
        g.write(g.menu + 0x148, struct.pack("<i", P.ITEMS_ITEM_ROWS.index(P.ROW_ITEM_SPECIAL)))
        time.sleep(0.5)
        g.shot(os.path.join(out, "items_info_special.png"))
        print("items page (special selected):", C.items(g))
        for _ in range(12):
            C.press(g, "right", P.ITEMS_ITEM_ROWS.index(P.ROW_ITEM_SPECIAL))
        for _ in range(8):
            C.press(g, "right", 0)
        print("right at the ends: %s" % (vals(g),))
        ok &= vals(g) == (50, 100)
        g.shot(os.path.join(out, "items_max.png"))
        for _ in range(12):
            C.press(g, "left", P.ITEMS_ITEM_ROWS.index(P.ROW_ITEM_SPECIAL))
        for _ in range(10):
            C.press(g, "left", 0)
        print("left at the ends: %s" % (vals(g),))
        ok &= vals(g) == (10, 0)
        C.press(g, "right", P.ITEMS_ITEM_ROWS.index(P.ROW_ITEM_SPECIAL))
        C.press(g, "right", P.ITEMS_ITEM_ROWS.index(P.ROW_ITEM_SPECIAL))
        all3 = lambda: tuple(C.gp_i32(g, P.ITEMS_ALL_VALUES + 4 * k) for k in range(3))
        first = P.ITEMS_ITEM_ROWS.index(P.ITEMS_ALL_ROWS[0])
        ok &= all3() == (100, 100, 100) and g.u32(g.gp + P.ITEMS_ALL_MARK) == P.ITEMS_ALL_MAGIC
        for k, (key, n) in enumerate((("right", 2), ("left", 3), ("right", 1))):
            for _ in range(n):
                C.press(g, key, first + k)
            time.sleep(0.5)
            g.shot(os.path.join(out, "items_all%d.png" % k))
        print("Größe, Treffer, Dauer: %s, %s" % (all3(), [x[2] for x in C.items(g)[first:first + 3]]))
        ok &= all3() == (150, 25, 125)
        for key, end in (("right", 400), ("left", 0)):
            for k in range(3):
                for _ in range(18):
                    C.press(g, key, first + k)
            print("%s to the end: %s" % (key, all3()))
            ok &= all3() == (end,) * 3
        g.write(g.gp + P.ITEMS_ALL_VALUES, struct.pack("<3i", 150, 25, 125))
        for on in (1, 0):
            C.press(g, "right" if on else "left", P.ITEMS_ITEM_PERITEM)
            time.sleep(0.5)
            there = [bool(x[2].strip()) for x in C.items(g)[first:first + 3]]
            print("Pro Item %s: %s, %s" % ("on" if on else "off", there, all3()))
            ok &= there == [not on] * 3 and all3() == (150, 25, 125) and C.sel(g) == P.ITEMS_ITEM_PERITEM
            g.shot(os.path.join(out, "items_peritem_%s.png" % ("on" if on else "off")))
        step, done = C.gp_i32(g, P.TOUR_STEP), C.gp_i32(g, P.TOUR_DONE)
        C.set_i32(g, P.TOUR_STEP, P.TOUR_PERITEM)
        C.set_i32(g, P.TOUR_DONE, 0)
        g.page(P.PAGE_ITEMS)
        time.sleep(0.5)
        g.shot(os.path.join(out, "items_tour5.png"))
        C.set_i32(g, P.TOUR_STEP, step)
        C.set_i32(g, P.TOUR_DONE, done)
        g.page(P.PAGE_ITEMS)
        time.sleep(0.5)
        C.press(g, "back")
        time.sleep(0.4)
        print("after back: page %Xh, selected %d" % (g.menu_state(), C.sel(g)))
        ok &= (g.menu_state(), C.sel(g)) == (P.PAGE_CHAMP, P.CHAMP_ITEM_START)
        print("Erweitert:", C.items(g))
        g.shot(os.path.join(out, "champ_changed.png"))
        C.set_i32(g, P.ITEM_RESPAWN_VALUE, 30)
        C.set_i32(g, P.ITEM_SPECIAL_VALUE, 0)
        g.write(g.gp + P.ITEMS_ALL_VALUES, struct.pack("<3i", 100, 100, 100))
    finally:
        g.kill()
    print("RESULT", "ok" if ok else "FAIL")
    sys.exit(1 if not ok else 0)


if __name__ == "__main__":
    main(sys.argv[1])
