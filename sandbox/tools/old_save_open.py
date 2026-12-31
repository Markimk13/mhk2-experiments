"""A real save of the build before the challenges opened step by step (made by that build itself) opened by the new one (1.14). No keyboard, focus or mouse.
usage: old_save_open.py <build dir> <out dir> <folder with settings.dat, Phantom, info.json> [<another folder> ...]

For a player who had everything open and has driven challenges ("level1" in info.json): no intro page, the first levels keep medal, time and phantom, the best times
of the day and of the saved one are there, statistics and achievements stay, a new race and a restart work. For one who never drove any: the intro page once.
"""
import json
import os
import shutil
import struct
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import challenge_unlock as U          # noqa: E402
import stats_test as S               # noqa: E402

F, L, TB, C, G, T, P, check, press = U.F, U.L, U.TB, U.C, U.G, U.T, U.P, U.check, U.press

TB.tabs = lambda g: [g.menu_state() == page for page in U.TABS]        # (by the page: a locked tab is grey in its own way)


def new_game():
    g = G.Game(C.MOUSE_EXE)
    g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
    return g


def leave(g):
    g.select(0)
    time.sleep(0.8)
    F.leave(g)
    time.sleep(0.6)


def one(folder, out):
    info = json.load(open(os.path.join(folder, "info.json")))
    name = os.path.basename(folder)
    T.restore()
    shutil.rmtree(T.PH)
    shutil.copytree(os.path.join(folder, "Phantom"), T.PH)
    shutil.copyfile(os.path.join(folder, "settings.dat"), os.path.join(T.GAME, "settings.dat"))
    g = new_game()
    try:
        L.shot(g, out, name + "_main")
        check(name + ": statistics and achievements as before", (S.ach_bits(g) & info["ach"], g.u32(g.gp + P.ST["ch"]), g.u32(g.gp + 0xFD08)) == (info["ach"], info["ch"], info["level"]),
              repr((hex(S.ach_bits(g)), g.u32(g.gp + P.ST["ch"]), g.u32(g.gp + 0xFD08), info)))
        g.page(P.PAGE_MODE)
        time.sleep(0.6)
        st = g.menu_state()
        driven = "level1" in info
        check(name + ": %s" % ("no intro page" if driven else "the intro page of the challenges"), st == (P.PAGE_MODE if driven else P.PAGE_TOUR) or not driven and U.km(g, "km_tour") == P.TOUR_CH, "%02X" % st)
        L.shot(g, out, name + "_mode")
        if not driven:
            press(g, 0, wait=0.6)
            g.page(0)
            time.sleep(0.4)
            g.page(P.PAGE_MODE)
            time.sleep(0.6)
            check(name + ": ... once", g.menu_state() == P.PAGE_MODE, "%02X" % g.menu_state())
        press(g, P.MODE_ITEM_CH, wait=0.7)
        L.shot(g, out, name + "_levels")
        print("   tour bits", hex(g.u32(g.gp + P.TOUR_DONE)), "old", hex(info["done"]), "medals", L.medals_of(g, 9), flush=True)
        short = [P.challenge_short(L.KEYS[k][0]) is not None for k in range(9)]
        want = [3] * 3 if driven else [0, 4, 4]
        check(name + ": the medals of the first levels", L.medals_of(g, 3) == want, repr((L.medals_of(g, 9), short)))
        if driven:
            for n in (1, 2, 3):
                L.goto(g, n)
                check(name + ": level %d keeps its time" % n, abs(L.f32(g, P.CH_BEST) - info["level%d" % n]) < 1e-3, repr((L.f32(g, P.CH_BEST), info["level%d" % n])))
            L.goto(g, 1)
            check(name + ": level 1 starts", L.start(g))
            check(name + ": ... with its phantom", L.S.ghost(g)[0], repr(L.S.ghost(g)))
            L.drive(g, name + ": level 1 again", 3.0)
            check(name + ": ... a slower run keeps the time", abs(L.f32(g, P.CH_BEST) - info["level1"]) < 1e-3, repr(L.f32(g, P.CH_BEST)))
            leave(g)
            g.write(g.gp + P.UNLOCK_MARK, struct.pack("<I", P.UNLOCK_MAGIC))        # (Täglich and Gespeicherte open: what their files hold)
            g.page(0)
            time.sleep(0.3)
            g.page(P.PAGE_MODE)
            time.sleep(0.4)
            press(g, P.MODE_ITEM_CH, wait=0.6)
            TB.to_tab(g, P.CH_TAB_DAILY)
            time.sleep(0.6)
            L.shot(g, out, name + "_daily")
            short_day = P.challenge_short(P.challenge_daily_seed(info["day"])) is not None
            check(name + ": the best time of the day%s" % (" is dropped (short now)" if short_day else ""), abs(L.f32(g, P.CH_BEST) - (0 if short_day else info["daily"])) < 1e-3, repr((L.f32(g, P.CH_BEST), info["daily"], short_day)))
            TB.to_tab(g, P.CH_TAB_LIST)
            time.sleep(0.6)
            L.shot(g, out, name + "_saved")
            drop = P.challenge_short(info["seed"]) is not None
            check(name + ": the saved one%s" % (" without its time (short now)" if drop else " with its time"), g.u32(P.CH_SEED0) == info["seed"] and abs(L.f32(g, P.CH_BEST) - (0 if drop else info["random"])) < 1e-3,
                  repr((g.u32(P.CH_SEED0), L.f32(g, P.CH_BEST), info["seed"], info["random"])))
        else:
            check(name + ": level 1 starts", L.start(g))
            L.drive(g, name + ": level 1", 0.0)
            leave(g)
        medals = L.medals_of(g, 9) if not driven else None
        g.kill()
        time.sleep(1.0)
        g = new_game()
        g.page(P.PAGE_MODE)                                 # (the key of press() is not read on the main menu)
        time.sleep(0.8)
        check(name + ": after a restart no page in between", g.menu_state() == P.PAGE_MODE, "%02X" % g.menu_state())
        press(g, P.MODE_ITEM_CH, wait=0.7)
        L.shot(g, out, name + "_again")
        check(name + ": ... level 1 has its medal", L.medals_of(g, 1) == [3], repr((L.medals_of(g, 9), medals)))
    finally:
        g.kill()
        time.sleep(1.0)


def main():
    build, out = sys.argv[1], sys.argv[2]
    U.OUT[0] = out
    os.makedirs(out, exist_ok=True)
    F.use_words(build)
    L.LAB.update(F.labels(build))
    L.LAB_BUILD[:] = [build]
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    kept = L.gametexts.install(build, T.GAME)
    try:
        for folder in sys.argv[3:]:
            one(folder.rstrip("/\\"), out)
    finally:
        L.gametexts.restore(kept)
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
