"""Gleich schnell: the details page of "Figuren" shows "Auto" in the column "Tempo" while the preset
is chosen, the numbers again after an edit (-> "Geändert"). Pictures of both.

usage: gleich_look.py <out dir>   (MHK2_TOOLS = the sandbox tools folder)"""
import os
import sys
import time

for _p in (os.environ.get("MHK2_TOOLS"), os.path.join(os.getcwd(), ".claude", "sandbox", "tools")):
    if _p and os.path.exists(os.path.join(_p, "classtest.py")):
        sys.path.insert(0, _p)
        break
import classtest as C   # noqa: E402
from figl_test import check, texts, item_of, values, preset, lines, FAILS   # noqa: E402

P = C.P


def main(out):
    os.makedirs(out, exist_ok=True)
    L = lines()
    C.restore()
    g = C.G.Game(C.NEW_EXE)
    try:
        C.set_i32(g, 0x10, 5)
        C.set_i32(g, C.UNLOCKED, 5)
        g.page(C.PAGE_CHAMP)
        time.sleep(0.8)
        C.set_i32(g, P.PERCHAR_VALUE, 1)
        C.set_i32(g, P.CHARS_PRESET_VALUE, 0)
        C.press(g, "select", C.CHAMP_ITEM_OPP)
        time.sleep(0.4)
        C.press(g, "select", P.OPP_ITEM_CHARS)
        time.sleep(0.4)
        C.press(g, "select", item_of(P.CHARS_EQUAL))
        C.press(g, "select", P.FIGL_ITEM_EDIT)
        t = texts(g)
        names = [C.plain(L[P.TXT_CH_CHAR0 + c]) for c in range(P.CHARS)]
        tempo_items = [P.CHARS_ITEM_ROWS.index(P.ROW_CHAR_TEMPO + c) for c in range(P.CHARS)]
        check("Gleich schnell: the column Tempo shows Auto",
              (preset(g), [t[k] for k in tempo_items]),
              (P.CHARS_EQUAL, [C.plain(L[P.TXT_CHAR_TEMPO_AUTO] % n).split(": ")[-1] for n in names]))
        g.shot(os.path.join(out, "details_equal.png"))
        C.press(g, "left", tempo_items[0])
        t = texts(g)
        check("an edit: Geändert, the numbers", (preset(g), t[tempo_items[2]]),
              (0, C.plain(L[P.TXT_CHAR_TEMPO] % (names[2], 150)).split(": ")[-1]))
        g.shot(os.path.join(out, "details_edited.png"))
    finally:
        g.kill()
    print("%d failed" % len(FAILS) if FAILS else "all ok")
    return not FAILS


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1]) else 1)
