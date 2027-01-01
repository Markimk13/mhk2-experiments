"""The page "Strecken-Varianten" (PAGE_TV, 2.0) in a test build without keys, focus or mouse: the way in and out, the values of every row round
in both ways, a track file of data/tracks and one that is gone, Enter, "Zufall", "Standardwerte", the line under "Erweitert", pictures.

usage: track_var_page.py <out dir>          MHK2_GAME=game_en for the English pages"""
import os
import shutil
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import classtest as C            # noqa: E402
import own_slots as S            # noqa: E402
import track_host                # noqa: E402
from mhk2patch import kana       # noqa: E402

P, check = C.P, S.check
T = S.lines()
NAME = "bauernhof-test.txt"
JA = os.environ.get("MHK2_LANG") == "ja"


def plain(text):
    """a text of the game as it is in the file: in Japanese a byte is a kana"""
    return kana.unpack(b"".join(c.encode("latin-1" if "\x80" <= c < "\xA0" else "cp1252") for c in text)) if JA and text.isascii() is False and text != "Testhügel" else text


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    C.restore()
    g = C.G.Game(C.NEW_EXE)
    folder = os.path.join(os.path.dirname(g.log), "data", "tracks")
    shot = lambda n: g.shot(os.path.join(out, "page_%s.png" % n))
    val = lambda k: C.gp_i32(g, P.TRACK_VAR_VALUES + 4 * k) & 0xFFFFFFFF
    names = [(T[P.TXT_TV_VALUE0 + k] % ()).strip() for k in range(8)]
    shown = lambda k: plain(S.texts(g)[k])
    try:
        os.makedirs(folder, exist_ok=True)
        shutil.copy(os.path.join(TOOLS, "..", "fixtures", "tracks", NAME), folder)
        C.set_i32(g, C.UNLOCKED, 5)
        C.set_i32(g, 0x10, 2)
        g.page(C.PAGE_CHAMP)
        time.sleep(0.6)
        g.write(g.gp + P.TOUR_STEP, struct.pack("<2i", P.TOUR_STEPS, P.TOUR_DONE_ALL))
        g.page(C.PAGE_CHAMP)
        time.sleep(0.6)
        C.open_opp(g, P.TAB_RESET)
        check("the tab Strecke", g.menu_state(), P.PAGE_RESET)
        check("its button", plain(S.texts(g)[P.RESET_ITEM_VARS]), T[P.TXT_TV_BUTTON])
        S.select(g, P.RESET_ITEM_VARS)
        shot("tab")
        check("down leads to Weiter's row of buttons", C.nav(g, "down") > P.RESET_ITEM_VARS)
        check("and up back", C.nav(g, "up"), P.RESET_ITEM_VARS)
        S.press(g, "select", P.RESET_ITEM_VARS)
        check("the page", g.menu_state(), P.PAGE_TV)
        check("all original", [shown(k) for k in range(8)], [names[0]] * 8)
        check("the names", all(S.texts(g)[P.TV_ITEM_NAMES + k] for k in range(8)))
        shot("open")
        value = track_host.lib().h_hash(NAME.encode()) & 0xFFFFFFFF
        S.select(g, 2)
        for k in range(8):                                      # the longest value beside every name
            C.set_i32(g, P.TRACK_VAR_VALUES + 4 * k, 3)
        S.press(g, "left", 2), S.press(g, "right", 2)
        shot("long")
        for k in range(8):
            C.set_i32(g, P.TRACK_VAR_VALUES + 4 * k, 0)
        seen = []
        for _ in range(9):
            S.press(g, "right", 0)
            seen.append((val(0), shown(0)))
        check("right: every variant, the file, round", seen, [(k, names[k]) for k in range(1, 8)] + [(value, "Testhügel"), (0, names[0])])
        S.press(g, "left", 0)
        check("left from the original: the file", val(0), value)
        shot("file")
        S.press(g, "left", 1)
        check("a track without a file: the last built-in one", (val(1), shown(1)), (7, names[7]))
        check("Enter: the next row", (S.press(g, "select", 1), C.sel(g))[1], 2)
        check("Enter on the last one: back", (S.press(g, "select", 7), C.sel(g))[1], P.TV_ITEM_BACK)
        check("up from back", C.nav(g, "up"), P.TV_ITEM_STD)
        check("up from Standardwerte", C.nav(g, "up"), 7)
        check("down from the last row", C.nav(g, "down"), P.TV_ITEM_RANDOM)
        check("right from Zufall", (S.press(g, "right"), C.sel(g))[1], P.TV_ITEM_STD)
        check("left again", (S.press(g, "left"), C.sel(g))[1], P.TV_ITEM_RANDOM)
        check("down from Zufall", C.nav(g, "down"), P.TV_ITEM_BACK)
        os.remove(os.path.join(folder, NAME))
        S.press(g, "select", P.TV_ITEM_BACK)
        check("back on the tab, on the button", (g.menu_state(), C.sel(g)), (P.PAGE_RESET, P.RESET_ITEM_VARS))
        S.press(g, "back")
        line = [x for x in map(plain, S.texts(g)) if T[P.TXT_ERW_V_TRACKS] % 2 in x]
        check("the line under Erweitert", len(line), 1)
        shot("champ")
        C.open_opp(g, P.TAB_RESET)
        S.press(g, "select", P.RESET_ITEM_VARS)
        check("the file is gone", shown(0), T[P.TXT_TV_GONE].strip())
        before = [val(k) for k in range(8)]
        S.press(g, "select", P.TV_ITEM_RANDOM)
        after = [val(k) for k in range(8)]
        check("Zufall: each another built-in one", all(x != y and x < 8 for x, y in zip(after, before)))
        shot("random")
        S.press(g, "select", P.TV_ITEM_STD)
        check("Standardwerte", [val(k) for k in range(8)], [0] * 8)
        S.press(g, "back")
        S.press(g, "select", C.tab_item(g, P.TAB_RANDOM))
        check("Zufall of the tab", any(val(k) for k in range(8)))
        S.press(g, "select", C.tab_item(g, P.TAB_STD))
        check("Standardwerte of the tab", [val(k) for k in range(8)], [0] * 8)
    finally:
        g.kill()
        C.restore()
        if os.path.exists(os.path.join(folder, NAME)):
            os.remove(os.path.join(folder, NAME))
    print("RESULT", "ok" if not S.FAILS else "%d FAILED" % len(S.FAILS))
    return 1 if S.FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
