"""Pictures and checks of "Pro Item" (#43 point 3) without a race: the page "Items" off and on, the
list of entries, the grid of the settings per item, back to the championship page. Belongs in
.claude/sandbox/tools/. MHK2_GAME=game_en (with the build's ghost_new.exe and an English
text-20.csv) for the English pages. usage: items_peritem_look.py <out dir>

1. Page "Items" (28h) with "Pro Item" off: a picture; "right" on "Pro Item" (item 1): the page
   anew with the button "Items" in place of "Spezial-Items", the cursor still on item 1.
2. "select" on the button (ITEMS_ITEM_LIST): the list (29h); a picture; "select" on "Chaos": the
   cells get its values; a picture.
3. "select" on "Bearbeiten": the grid (2Ah); pictures with a share, a factor selected;
   "right" on the first share: the entry becomes "Eigene", the cell +5.
4. "back": the list, the cursor on "Bearbeiten"; "back": "Items", the cursor on the button;
   "back": the championship page with "Neue Box: 3 s, Items: Eigene"; pictures.
5. All shares 0 (the preset "Standard"): the grid's share column shows "Platz"; a picture."""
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


def cells(g):
    return list(struct.unpack("<%di" % len(P.ITEM_CELLS), g.read(g.gp + P.ITEM_CELL_VALUES, 4 * len(P.ITEM_CELLS))))


def item_of(entry):
    """The list's item of an entry (since #43 point 5 "Zufall" is item 1, so items and entries differ)."""
    return [e for e, _, _ in P.ITML_ENTRIES].index(entry)


def select(g, item):
    g.write(g.menu + 0x148, struct.pack("<i", item))
    time.sleep(0.5)


def main(out):
    os.makedirs(out, exist_ok=True)
    C.restore()
    g = C.G.Game(C.NEW_EXE)
    ok = True

    def check(cond, what):
        nonlocal ok
        print(("ok   " if cond else "FAIL ") + what, flush=True)
        ok &= bool(cond)

    try:
        C.set_i32(g, 0x10, 2)
        C.set_i32(g, C.UNLOCKED, 5)
        g.page(C.PAGE_CHAMP)
        time.sleep(0.8)
        mark = C.gp_i32(g, P.ITEMS3_MARK) & 0xFFFFFFFF
        check(mark == P.ITEMS3_MAGIC, "marker ITM3 after tune_defaults (%08X)" % mark)
        check(C.gp_i32(g, P.ITEM_PRESET_VALUE) == P.ITEMS_STD, "entry Standard")
        check(cells(g) == list(P.item_std_values()), "cells Standard")
        C.press(g, "select", P.CHAMP_ITEM_ITEMS)
        time.sleep(0.5)
        check(g.menu_state() == P.PAGE_ITEMS, "Items page")
        print("items (off):", C.items(g))
        g.shot(os.path.join(out, "items_off.png"))
        select(g, P.ITEMS_ITEM_PERITEM)
        g.shot(os.path.join(out, "items_off_info.png"))
        C.press(g, "right", P.ITEMS_ITEM_PERITEM)
        time.sleep(0.6)
        check(C.gp_i32(g, P.ITEM_PERITEM_VALUE) == 1, "Pro Item on")
        check(g.menu_state() == P.PAGE_ITEMS and C.sel(g) == P.ITEMS_ITEM_PERITEM, "page anew, cursor on Pro Item")
        print("items (on):", C.items(g))
        g.shot(os.path.join(out, "items_on.png"))
        select(g, P.ITEMS_ITEM_LIST)
        g.shot(os.path.join(out, "items_on_button.png"))
        C.press(g, "select", P.ITEMS_ITEM_LIST)
        time.sleep(0.6)
        check(g.menu_state() == P.PAGE_ITML, "list page (%Xh)" % g.menu_state())
        print("list:", C.items(g))
        g.shot(os.path.join(out, "list.png"))
        chaos = len(P.ITEM_PRESETS)
        C.press(g, "select", item_of(chaos))
        time.sleep(0.6)
        check(C.gp_i32(g, P.ITEM_PRESET_VALUE) == chaos, "entry Chaos")
        check(cells(g) == list(P.item_preset_values(chaos)), "cells of Chaos")
        g.shot(os.path.join(out, "list_chaos.png"))
        C.press(g, "select", P.ITML_ITEM_EDIT)
        time.sleep(0.6)
        check(g.menu_state() == P.PAGE_ITEMD, "grid page (%Xh)" % g.menu_state())
        print("grid:", C.items(g))
        g.shot(os.path.join(out, "grid.png"))
        select(g, 0)
        g.shot(os.path.join(out, "grid_share.png"))
        hit0 = P.ITEM_CELLS.index((P.ITEM_COL_HIT, 0))
        select(g, hit0)
        g.shot(os.path.join(out, "grid_hit.png"))
        before = cells(g)
        C.press(g, "right", 0)
        time.sleep(0.4)
        after = cells(g)
        check(after[0] == before[0] + 5 and after[1:] == before[1:], "right on the first share: +5")
        check(C.gp_i32(g, P.ITEM_PRESET_VALUE) == P.ITEMS_OWN, "entry Eigene after the change")
        g.shot(os.path.join(out, "grid_own.png"))
        C.press(g, "back")
        time.sleep(0.6)
        check(g.menu_state() == P.PAGE_ITML and C.sel(g) == P.ITML_ITEM_EDIT, "back: the list, cursor on Bearbeiten")
        g.shot(os.path.join(out, "list_own.png"))
        C.press(g, "back")
        time.sleep(0.6)
        check(g.menu_state() == P.PAGE_ITEMS and C.sel(g) == P.ITEMS_ITEM_LIST, "back: Items, cursor on the button")
        print("items:", C.items(g))
        g.shot(os.path.join(out, "items_own.png"))
        C.press(g, "back")
        time.sleep(0.6)
        check(g.menu_state() == C.PAGE_CHAMP, "back: the championship page")
        print("champ:", C.items(g))
        g.shot(os.path.join(out, "champ_own.png"))
        # the preset Standard: all shares 0, "Platz"
        C.set_i32(g, P.ITEM_PRESET_VALUE, P.ITEMS_OWN)
        g.page(P.PAGE_ITML)
        time.sleep(0.6)
        C.press(g, "select", item_of(P.ITEMS_STD))
        time.sleep(0.4)
        C.press(g, "select", P.ITML_ITEM_EDIT)
        time.sleep(0.6)
        print("grid (Standard):", C.items(g))
        g.shot(os.path.join(out, "grid_std.png"))
        # "Eigene" again: the own values with the +5
        g.page(P.PAGE_ITML)
        time.sleep(0.6)
        C.press(g, "select", item_of(P.ITEMS_OWN))
        time.sleep(0.4)
        check(cells(g) == after, "Eigene brings the own cells back")
        C.set_i32(g, P.ITEM_PERITEM_VALUE, 0)
    finally:
        g.kill()
    print("RESULT", "ok" if ok else "FAIL")


if __name__ == "__main__":
    main(sys.argv[1])
