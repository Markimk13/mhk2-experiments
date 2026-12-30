"""The column "Stärke" of "Fahrer" (1.14, #41) on the menu pages (sandbox; no keyboard, focus or mouse): an old
save shows "wie Größe", the steps and limits of a character's and of "Du"'s cell, "Größe" and "Stärke" leave each
other alone, "(geändert)", an own slot saves and loads it, a built-in preset sets it back, the line of "Erweitert",
"Zufall". A picture with a selected cell of each column.

usage: strength_look.py <out dir>   (MHK2_GAME=game_en for English; MHK2_TOOLS = the tools folder when the
script is not in it)"""
import os
import struct
import sys
import time

sys.path.insert(0, os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__)))
import classtest as C  # noqa: E402
import figl_test as F  # noqa: E402
from mhk2patch import model  # noqa: E402

P, check = C.P, F.check
pack = P.char_size_pack


def main(out):
    os.makedirs(out, exist_ok=True)
    L = F.lines()
    same = L[P.TXT_CHAR_STR_SAME].replace("<marker>", "").split(": ")[-1].split("> ")[-1].strip()
    C.restore()
    g = C.G.Game(C.NEW_EXE)
    sizes = lambda: list(struct.unpack("<8i", g.read(g.gp + P.CHAR_SIZE_VALUES, 32)))
    cell = lambda n: F.texts(g)[n].split("> ")[-1].replace("<scale 0.7>", "").strip()

    def select(n):
        g.write(g.menu + 0x148, struct.pack("<i", n))
        time.sleep(0.4)
    try:
        C.set_i32(g, 0x10, 2)
        C.set_i32(g, C.UNLOCKED, 5)
        g.page(C.PAGE_CHAMP)
        time.sleep(0.8)
        C.open_opp(g)
        time.sleep(0.4)
        C.set_i32(g, P.PERCHAR_VALUE, 1)
        g.page(C.PAGE_FIGL)
        time.sleep(0.6)
        C.press(g, "select", F.item_of(P.CHARS_STD))
        C.press(g, "select", P.FIGL_ITEM_EDIT)
        time.sleep(0.6)
        s0, du = P.CHARS_ITEM_STR, P.CHARS_ITEM_STR_DU
        check("the page, every Stärke '%s'" % same, (g.menu_state(), {cell(s0 + c) for c in range(8)}, sizes()),
              (P.PAGE_CHARS, {same}, [100] * 8))
        g.shot(os.path.join(out, "std_an.png"))
        for name, item in (("tempo", 7 + 4), ("verb", 14 + 4), ("groesse", 21 + 4)):
            select(item)
            g.shot(os.path.join(out, "std_%s.png" % name))
        select(s0 + 4)
        g.shot(os.path.join(out, "std_staerke.png"))
        C.press(g, "left", s0 + 4)
        check("left on '%s': stays" % same, sizes(), [100] * 8)
        C.press(g, "right", s0 + 4)
        check("right: 25", (cell(s0 + 4), sizes()[4]), ("25", pack(100, 25)))
        title = F.texts(g)[P.CHARS_ITEM_TITLE]
        check("the title says (geändert)", (title, F.preset(g)), (C.plain(L[P.TXT_EDIT_CHANGED]) % L[P.TXT_FIGL_NAME0 + P.CHARS_STD], 0))
        for _ in range(len(P.SIZE_STEPS) + 1):
            C.press(g, "right", s0 + 4)
        check("the top: 400", (cell(s0 + 4), sizes()), ("400", [100] * 4 + [pack(100, 400)] + [100] * 3))
        g.shot(os.path.join(out, "staerke_400.png"))
        for _ in range(3):
            C.press(g, "left", 21 + 4)
        check("Größe steps to 70, Stärke stays 400", (cell(21 + 4), cell(s0 + 4), sizes()[4]), ("70", "400", pack(70, 400)))
        for _ in range(3):
            C.press(g, "left", s0 + 4)
        check("Stärke steps to 325, Größe stays 70", (cell(21 + 4), cell(s0 + 4), sizes()[4]), ("70", "325", pack(70, 325)))
        for _ in range(12):
            C.press(g, "right", du)
        check("Du: Stärke 130", (cell(du), cell(P.CHARS_ITEM_DU), sizes()[7]), ("130", "100", pack(100, 130)))
        select(du)
        g.shot(os.path.join(out, "du_130.png"))
        select(P.CHARS_ITEM_SAVE)
        g.shot(os.path.join(out, "changed.png"))
        mine = F.values(g)
        C.press(g, "select", P.CHARS_ITEM_SAVE)                        # into the first free own slot
        time.sleep(0.6)
        print("after Speichern: page %X" % g.menu_state())
        if g.menu_state() != P.PAGE_CHARS and g.menu_state() != P.PAGE_FIGL:
            C.press(g, "select", 0)
            time.sleep(0.6)
        slot = P.LIST_OWN0
        check("saved into slot 1", (F.preset(g), F.values(g)), (slot, mine))
        g.page(P.PAGE_FIGL)
        time.sleep(0.6)
        C.press(g, "select", F.item_of(P.CHARS_DAVID))
        check("David gegen Goliath: its values, no Stärke", F.values(g), list(P.char_preset_values(P.CHARS_DAVID)))
        C.press(g, "select", F.item_of(slot))
        check("the own slot loads the Stärke again", (F.preset(g), F.values(g)), (slot, mine))
        g.page(P.PAGE_OPP)
        time.sleep(0.6)
        want = [w.strip(";, ") for w in model.changes_chars(L, mine)]
        line = F.texts(g)[P.TUNE_LIMIT_ITEM["opp"] + 1]
        check("the tab Gegner lists %r" % want, all(w in line.replace("<br>", " ") for w in want), True)
        g.shot(os.path.join(out, "erweitert.png"))
        for k in range(8):
            C.press(g, "select", C.tab_item(g, P.TAB_RANDOM))
            time.sleep(0.4)
            if g.menu_state() != P.PAGE_OPP:                       # the question before unsaved values go
                C.press(g, "select", 0)
                time.sleep(0.4)
            check("Zufall %d: a built-in preset, no Stärke" % k,
                  (0 < F.preset(g) < P.FIGL_N, F.values(g) == list(P.char_preset_values(F.preset(g)))), (True, True))
        g.page(0)
    finally:
        g.kill()
        C.restore()
    print("%d failed" % len(F.FAILS) if F.FAILS else "all ok")
    return not F.FAILS


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1]) else 1)
