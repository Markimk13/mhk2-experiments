"""The number of laps and the three resets on their tab "Strecke" (1.14): the rows, their steps and explanations, a save of 1.14-pre134 to pre163 with
"Runterfall-Zeit", the eight rows of the tuning class's edit page (sandbox; no keyboard, focus or mouse).

usage: resets_look.py <build dir> <out dir>
Pictures: reset_<state>.png (the page as in the game, each row selected), champ.png (the line on the
championship page), tour_<step>.png (the page in the walkthrough), edit.png. Prints each check and the number that failed."""
import os
import struct
import subprocess
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, TOOLS)
import gametexts
import ghostlib as G  # noqa: E402
import ghosttest as T  # noqa: E402
import classtest as C  # noqa: E402
from mhk2patch import model  # noqa: E402

P = C.P
bad = 0


def check(what, ok):
    global bad
    bad += not ok
    print("%s  %s" % ("ok  " if ok else "FAIL", what), flush=True)


def main():
    a = sys.argv[1:]
    lang = gametexts.language(T.GAME)
    build, out = a[:2]
    os.makedirs(out, exist_ok=True)
    t = dict(P.text_overrides(lang))
    exe = os.path.join(T.GAME, "resets_look.exe")
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    kept_texts = gametexts.install(build, T.GAME)
    T.restore()
    g = G.Game(exe)
    resets = lambda: struct.unpack("<3i", g.read(g.gp + P.RESET_VALUES, 12))
    row = lambda n: C.items(g)[n][2]
    want = lambda k, v: t[P.TXT_RESET_ROW0 + k] % model.reset_text(t, v)
    shot = lambda n: g.shot(os.path.join(out, n + ".png"))
    select = lambda n: (g.write(g.menu + 0x148, struct.pack("<i", n)), time.sleep(0.4))
    first = 2                                # (row 0: the laps, 1: the gravity)
    laps = lambda: C.gp_i32(g, P.LAPS_VALUE)
    try:
        for old in (None, 0, 25, 100, 200, 400):                     # what an older save has
            g.page(0)
            g.write(g.gp + P.RESET_VALUES, struct.pack("<8H", *[100] * 8))
            g.write(g.gp + P.RESET_MARK, struct.pack("<I", 0 if old is None else P.FALL_OLD_MAGIC))
            g.write(g.gp + P.FALL_OLD, struct.pack("<i", 77 if old is None else old))
            g.page(P.PAGE_RESET)
            time.sleep(0.4)
            fall = -5 if old is None else model.fall_convert(old)
            check("a save with Runterfall-Zeit %s: %s" % (old, resets()), resets() == (fall, 0, 0) and laps() == 3 and C.gp_i32(g, P.RESET_MARK) == P.RESET_MAGIC)
        for value, magic in ((99, P.RESET_MAGIC_OLD), (0, P.RESET_MAGIC), (6, P.RESET_MAGIC), (-1, P.RESET_MAGIC), (4, P.RESET_MAGIC)):
            g.page(0)
            g.write(g.gp + P.RESET_VALUES, struct.pack("<4i", 20, 10, 30, value))
            g.write(g.gp + P.RESET_MARK, struct.pack("<I", magic))
            g.page(P.PAGE_RESET)
            time.sleep(0.4)
            check("a save with marker %X and %d laps: %s, %d laps" % (magic, value, resets(), laps()),
                  resets() == (20, 10, 30) and laps() == (4 if value == 4 else 3) and C.gp_i32(g, P.RESET_MARK) == P.RESET_MAGIC)
        g.write(g.gp + P.RESET_VALUES, struct.pack("<4i", *P.RESET_DEFAULTS, P.LAPS_STD))
        g.page(P.PAGE_RESET)
        time.sleep(0.5)
        check("rows: %s" % [row(first + k) for k in range(3)], [row(first + k) for k in range(3)] == [want(k, v) for k, v in enumerate(P.RESET_DEFAULTS)])
        ys = [y for _, y, _ in C.items(g)[:5]]
        gaps = [b - a for a, b in zip(ys, ys[1:])]
        check("y of the rows: %s" % ys, gaps == [P.TUNE_Y_STEP, P.TUNE_Y_STEP + P.OPP_Y_GAP] + [P.TUNE_Y_STEP] * 2)
        shot("reset_stock")
        select(0)
        check("the row: %s" % row(0), row(0) == t[P.TXT_LAPS_ROW] % 3)
        seen = []
        for key in ["left"] * 3 + ["right"] * 5:
            C.press(g, key, 0)
            seen.append(laps())
            assert row(0) == t[P.TXT_LAPS_ROW] % laps()
        check("left and right, no further than 1 and 5: %s" % seen, seen == [2, 1, 1, 2, 3, 4, 5, 5])
        shot("laps")
        select(1)
        grav = lambda: C.gp_i32(g, P.TRACK_GRAV_VALUE)
        check("the row: %s" % row(1), row(1) == t[P.TXT_GRAV_ROW_STD] and grav() == 0)
        seen = []
        for key in ["left"] + ["right"] * 13 + ["left"] * 2:
            C.press(g, key, 1)
            seen.append(grav())
            assert row(1) == (t[P.TXT_GRAV_ROW] % grav() if grav() else t[P.TXT_GRAV_ROW_STD]), row(1)
        check("left and right in steps of 25, Standard below 25: %s" % seen, seen == [0] + list(range(25, 301, 25)) + [300, 275, 250])
        shot("gravity")
        for k, (lo, hi, step, std) in enumerate(P.RESET_TABLE):
            select(first + k)
            info = [x for _, _, x in C.items(g, raw=True)][P.TUNE_LIMIT_ITEM["reset"] + 1]
            check("explanation: %r" % info[:70], info.split("<br>")[0].split(">")[-1] in t[P.TXT_RESET_INFO0 + k])
            C.press(g, "left", first + k)
            check("left at the lowest: %s" % row(first + k), resets()[k] == lo and row(first + k) == want(k, lo))
            for v in range(lo + step, lo + 5 * step, step):
                C.press(g, "right", first + k)
                check("right: %s" % row(first + k), resets()[k] == v and row(first + k) == want(k, v))
            g.write(g.gp + P.RESET_VALUES + 4 * k, struct.pack("<i", hi - step))
            C.press(g, "right", first + k)
            C.press(g, "right", first + k)
            check("the highest: %s" % row(first + k), resets()[k] == hi and row(first + k) == want(k, hi))
            shot("reset_%d" % k)
            C.press(g, "left", first + k)
        for off, v in ((P.OPP_VALUE, 90), (P.NEW_VALUE, 6), (P.KARTS_VALUE, 50), (P.STARTPOS_VALUE, 1), (P.PERCHAR_VALUE, 0)):
            C.set_i32(g, off, v)
        g.page(C.PAGE_CHAMP)
        time.sleep(0.6)
        shot("champ")
        texts = " ".join(x for _, _, x in C.items(g, raw=True))
        check("the championship page names the three", all(t[P.TXT_ERW_V_RESET0 + k] % "9.5 s" in texts for k in range(3)) and t[P.TXT_ERW_V_LAPS] % 5 in texts and t[P.TXT_ERW_V_GRAV] % 250 in texts)
        lines = lambda: C.items(g, raw=True)[P.CHAMP_ITEM_ERW + 1][2].split("<br>")
        check("... on a line of their own, the last one: %r" % lines()[-1:], len(lines()) == 2 and t[P.TXT_ERW_V_RESET0] % "9.5 s" in lines()[-1])
        C.set_i32(g, 0x10, 5)
        g.page(C.PAGE_CHAMP)
        time.sleep(0.6)
        check("the tuning class: three lines", len(lines()) == 3)
        shot("champ_tuning")
        g.write(g.gp + P.TOUR_STEP, struct.pack("<2i", P.TOUR_PERITEM, 0))          # with the walkthrough's goal below
        g.page(C.PAGE_CHAMP)
        time.sleep(0.6)
        shot("champ_tuning_goal")
        g.write(g.gp + P.TOUR_STEP, struct.pack("<2i", P.TOUR_STEPS, P.TOUR_DONE_ALL))
        g.page(P.PAGE_KART)
        time.sleep(0.5)
        check("the edit page has eight rows", len([1 for typ, _, _ in C.items(g) if typ == 3]) == 8)
        shot("edit")
        C.set_i32(g, 0x10, 2)
        for step in (P.TOUR_OPP, P.TOUR_KARTS, P.TOUR_CHARS):
            g.page(0)
            g.write(g.gp + P.TOUR_STEP, struct.pack("<2i", step, 0))
            g.page(P.PAGE_OPP)
            time.sleep(0.4)
            shown = bool(C.items(g, raw=True)[C.tab_item(g, P.TAB_RESET)][0])
            check("walkthrough step %d: tab Reset shown %s" % (step, shown), shown == (step >= P.TOUR_CHARS))
            shot("tour_%d" % step)
        g.page(0)
    finally:
        g.kill()
        gametexts.restore(kept_texts)
        T.restore()
    print("%d failed" % bad)


if __name__ == "__main__":
    main()
