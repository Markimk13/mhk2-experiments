"""The themes of the level packs and the months (payload/themes.py, 1.14, issue #45) in a sandbox game. No keyboard, focus or mouse.

usage: challenge_themes.py <build dir> <out dir> [list] [months] [start] [two]          (all without a word, about 6 minutes; MHK2_LANG=<language> for its texts)

list:   the band behind the choice of the list for each pack: its colour in the picture is the theme's (challenge_theme).
months: the same for the twelve months, and for the list of the month before.
start:  the band at the race start of the levels 2.8 and 3.1, of a middle and an outer month and of the month before; gone after the GO; none for a random challenge.
two:    two players: the band of the level that has the round's stretch, none for a round without one.
"""
import os
import struct
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import challenge_flow as F
import challenge_levels as L
import challenge_tabs as TB
import challenge_two as W
import classtest as C
import gametexts
import ghostlib as G
import ghosttest as T
from sheet import read_png

P, check = F.P, F.check
km = L.km


def spot(path, x, y):
    """The colour of the picture at x, y (units of 800 x 600)."""
    wide, high, rows = read_png(path)[:3]
    px = rows[int(y * high / 600)]
    k = int(x * wide / 800) * 3
    return tuple(px[k:k + 3])


def near(got, want, off=14):
    return all(abs(a - b) <= off for a, b in zip(got, want))


def head_at():
    """The middle of the band behind the choice of the list, above its letters."""
    return 400 + P.LV_X_LIST, P.THEME_HEAD_Y + 1.5


def head(g, out, name):
    """The page's background moves and is another one each time: the band's colour with any background shining through."""
    L.shot(g, out, name)
    theme = P.challenge_theme(g.u32(P.CH_LEVEL))
    got = spot(os.path.join(out, name + ".png"), *head_at())
    low = [v * P.THEME_BAND_ALPHA for v in P.THEMES[theme]]
    check("%s: the band of theme %d behind the choice of the list" % (name, theme), all(-6 <= a - b <= 255 * (1 - P.THEME_BAND_ALPHA) + 6 for a, b in zip(got, low)), repr((got, P.THEMES[theme])))


def band(g, out, name, theme, button=None):
    """Starts the challenge that is chosen: the band in the countdown, nothing left of it after the GO."""
    n0 = g.init_count()
    F.press(g, button if button is not None else P.CHL_ITEM_NEXT if theme >= 0 else TB.first(g) + TB.NEXT, wait=0.2)
    while g.init_count() == n0:
        time.sleep(0.05)
    W.until(g, 1)
    time.sleep(0.6)
    g.shot(os.path.join(out, name + ".png"))
    at = (400 - P.THEME_HALF_MIN - P.THEME_SYMBOL_GAP - P.THEME_SYMBOL / 2, P.THEME_BAND_Y + 4)       # above the symbol of the narrowest band
    got = spot(os.path.join(out, name + ".png"), *at)
    W.wait_go(g)
    time.sleep(P.CH_START_FADE + 0.3)
    g.shot(os.path.join(out, name + "_gone.png"))
    after = spot(os.path.join(out, name + "_gone.png"), *at)
    if theme < 0:
        check("%s: no band" % name, all(abs(a - b) < 90 for a, b in zip(got, after)), repr((got, after)))
    else:
        want = [v * P.THEME_BAND_ALPHA + b * (1 - P.THEME_BAND_ALPHA) for v, b in zip(P.THEMES[theme], after)]
        check("%s: the band of theme %d, gone after the GO" % (name, theme), near(got, want, 30) and not near(after, P.THEMES[theme]), repr((got, after, want)))
    menu, _, its = W.pause(g)
    if button is not None:
        return W.pause_leave(g, menu)
    n0 = g.init_count()
    W.pause_press(g, menu, W.way_out_of(its))
    g.wait_menu(n0)
    time.sleep(0.8)


def main():
    build, out = sys.argv[1:3]
    parts = sys.argv[3:] or ["list", "months", "start", "two"]
    os.makedirs(out, exist_ok=True)
    W.OUT[0] = out
    F.use_words(build)
    L.LAB.update(F.labels(build))
    W.LAB.update(L.LAB)
    subprocess.run([sys.executable, os.path.join(L.TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    kept = gametexts.install(build, T.GAME)
    try:
        T.restore(tour=True)
        L.put_file(L.FILE, [L.level_entry(k, 1 + k * 7 % 3, k % 7) for k in range(48)])
        g = G.Game(C.MOUSE_EXE)
        try:
            g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
            L.open_level(g)
            for pack in range(6) if "list" in parts else ():
                L.goto(g, 8 * pack + 1)
                head(g, out, "pack_%d" % (pack + 1))
            for month in range(1, 13) if "months" in parts else ():
                L.set_day(g, L.day_of(2027, month, 9))
                L.open_level(g)
                L.to_list(g, 1)
                head(g, out, "month_%02d" % month)
            if "months" in parts:
                L.to_list(g, 2)
                head(g, out, "month_before")
            if "start" in parts:
                L.to_list(g, 0)
                for n in (16, 17):
                    L.goto(g, n)
                    band(g, out, "start_%d_%d" % P.challenge_level_number(n), (n - 1) // 8)
                for month in (1, 5, 12):
                    L.set_day(g, L.day_of(2027 - (month == 12), month, 9))
                    L.open_level(g)
                    L.to_list(g, 1)
                    band(g, out, "start_month_%02d" % month, P.THEME_MONTH0 + month - 1)
                L.to_list(g, 2)
                band(g, out, "start_month_before", P.THEME_MONTH0 + 10)
                TB.to_tab(g, P.CH_TAB_RANDOM)
                band(g, out, "start_random", -1)
            if "two" in parts:
                for name, seed, theme in (("two_level", P.CH_LEVELS[21][0], 2), ("two_none", 341720, -1)):
                    W.fresh(g)
                    W.type_seed(g, seed)
                    W.choose(g)
                    band(g, out, name, theme, W.NEXT)
        finally:
            g.kill()
            time.sleep(1.0)
    finally:
        gametexts.restore(kept)
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
