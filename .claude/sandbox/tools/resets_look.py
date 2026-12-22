"""The three resets on the tab "Gegner" (1.14): the rows, their steps and explanations, a save of 1.14-pre134 to pre163 with
"Runterfall-Zeit", the eight rows of the tuning class's edit page (sandbox; no keyboard, focus or mouse).

usage: resets_look.py <build dir> <out dir> [--lang de|en]
Pictures: opp_<state>.png (the page as in the game, changed, with "Pro Figur", each reset selected), champ.png (the line on the
championship page), tour_<step>.png (the page in the walkthrough), edit.png. Prints each check and the number that failed."""
import os
import shutil
import struct
import subprocess
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, TOOLS)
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
    lang = a[a.index("--lang") + 1] if "--lang" in a else "de"
    build, out = a[:2]
    os.makedirs(out, exist_ok=True)
    t = dict(P.text_overrides(lang, lines_only=True))
    exe = os.path.join(T.GAME, "resets_look.exe")
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    tx = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(tx, tx + ".bak_resets")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), tx)
    T.restore()
    g = G.Game(exe)
    resets = lambda: struct.unpack("<3i", g.read(g.gp + P.RESET_VALUES, 12))
    row = lambda n: C.items(g)[n][2]
    want = lambda k, v: t[P.TXT_RESET_ROW0 + k] % model.reset_text(t, v)
    shot = lambda n: g.shot(os.path.join(out, n + ".png"))
    select = lambda n: (g.write(g.menu + 0x148, struct.pack("<i", n)), time.sleep(0.4))
    first = P.OPP_ITEM_ROWS.index(P.ROW_FALL)
    try:
        for old in (None, 0, 25, 100, 200, 400):                     # what an older save has
            g.page(0)
            g.write(g.gp + P.RESET_VALUES, struct.pack("<8H", *[100] * 8))
            g.write(g.gp + P.RESET_MARK, struct.pack("<I", 0 if old is None else P.FALL_OLD_MAGIC))
            g.write(g.gp + P.FALL_OLD, struct.pack("<i", 77 if old is None else old))
            g.page(P.PAGE_OPP)
            time.sleep(0.4)
            fall = -5 if old is None else model.fall_convert(old)
            check("a save with Runterfall-Zeit %s: %s" % (old, resets()), resets() == (fall, 0, 0) and C.gp_i32(g, P.RESET_MARK) == P.RESET_MAGIC)
        g.write(g.gp + P.RESET_VALUES, struct.pack("<3i", *P.RESET_DEFAULTS))
        g.page(P.PAGE_OPP)
        time.sleep(0.5)
        check("rows: %s" % [row(first + k) for k in range(3)], [row(first + k) for k in range(3)] == [want(k, v) for k, v in enumerate(P.RESET_DEFAULTS)])
        ys = [y for _, y, _ in C.items(g)[:len(P.OPP_ITEM_ROWS)]]
        gaps = [b - a for a, b in zip(ys, ys[1:])]
        check("y of the rows: %s" % ys, all(x == P.OPP_Y_STEP + P.OPP_Y_GAP * (k == 1) for k, x in enumerate(gaps) if k != 4) and ys[5] == P.OPP_Y_RESETS)
        shot("opp_stock")
        for k, (lo, hi, step, std) in enumerate(P.RESET_TABLE):
            select(first + k)
            info = [x for _, _, x in C.items(g, raw=True)][P.TUNE_LIMIT_ITEM["opp"] + 1]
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
            shot("opp_%d" % k)
            C.press(g, "left", first + k)
        C.set_i32(g, P.PERCHAR_VALUE, 1)
        g.page(P.PAGE_OPP)
        select(first + 1)
        check("with Pro Figur: %s" % [row(first + k) for k in range(3)], [row(first + k) for k in range(3)] == [want(k, 95) for k in range(3)])
        shot("opp_perchar")
        for off, v in ((P.OPP_VALUE, 90), (P.NEW_VALUE, 6), (P.KARTS_VALUE, 50), (P.STARTPOS_VALUE, 1), (P.PERCHAR_VALUE, 0)):
            C.set_i32(g, off, v)
        g.page(C.PAGE_CHAMP)
        time.sleep(0.6)
        shot("champ")
        texts = " ".join(x for _, _, x in C.items(g, raw=True))
        check("the championship page names the three", all(t[P.TXT_ERW_V_RESET0 + k] % "9.5 s" in texts for k in range(3)))
        C.set_i32(g, 0x10, 5)
        g.page(P.PAGE_KART)
        time.sleep(0.5)
        check("the edit page has eight rows", len([1 for typ, _, _ in C.items(g) if typ == 3]) == 8)
        shot("edit")
        C.set_i32(g, 0x10, 2)
        for step in (P.TOUR_OPP, P.TOUR_KARTS, P.TOUR_CHARS):
            g.page(0)
            g.write(g.gp + P.TOUR_STEP, struct.pack("<2i", step, 0))
            g.page(P.PAGE_OPP)
            select(P.OPP_ITEM_ROWS.index(P.ROW_NEW))
            shown = [bool(row(first + k).strip()) for k in range(3)]
            check("walkthrough step %d: resets shown %s" % (step, shown), shown == [step >= P.TOUR_CHARS] * 3)
            shot("tour_%d" % step)
        g.page(0)
    finally:
        g.kill()
        shutil.copyfile(tx + ".bak_resets", tx)
        os.remove(tx + ".bak_resets")
        T.restore()
    print("%d failed" % bad)


if __name__ == "__main__":
    main()
