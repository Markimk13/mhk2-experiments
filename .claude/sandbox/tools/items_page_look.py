"""Pictures of the page "Items" (#43 point 2) and of the championship page with its button and
values line, without a race. Belongs in .claude/sandbox/tools/. MHK2_GAME=game_en (with an English
text-20.csv) for the English pages. usage: items_page_look.py <out dir>

1. The championship page in stock (3 s, 0 %): its items, a picture.
2. Through "Erweitert" to "Items": must open page 28h; a picture.
3. "right" on both rows (3.5 s, 10 %), "left" twice on the first (2.5 s): the stored values.
4. "back": must go to "Erweitert" with the new values in its line; a picture.
5. Steps at the ends: respawn stops at 1 s and 5 s, special at 0 % and 100 %."""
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
        C.press(g, "back")
        time.sleep(0.4)
        print("after back: page %Xh, selected %d" % (g.menu_state(), C.sel(g)))
        ok &= (g.menu_state(), C.sel(g)) == (P.PAGE_CHAMP, P.CHAMP_ITEM_START)
        print("Erweitert:", C.items(g))
        g.shot(os.path.join(out, "champ_changed.png"))
        C.set_i32(g, P.ITEM_RESPAWN_VALUE, 30)
        C.set_i32(g, P.ITEM_SPECIAL_VALUE, 0)
    finally:
        g.kill()
    print("RESULT", "ok" if ok else "FAIL")


if __name__ == "__main__":
    main(sys.argv[1])
