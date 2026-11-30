"""Stats and achievements (patch 1.12) in a sandbox game (no keyboard, focus or mouse).

usage: stats_test.py <build dir> <out dir>

<build dir>: a patcher output. The tool makes a test build of it (prep_class5.py) in a free game
folder, puts the build's text-20.csv there, and restores the fixtures before and after.

Steps (pictures in <out dir>):
1. Page 16h ("Bestzeiten"): item 3 is "Statistik" (y 400), item 7 "Zurück". "Statistik" opens
   page 24h: "Erfolge: 0 von 26", the three lines with zeros. "Erfolge" opens page 25h: 26 rows.
   "menu back" leads back step by step.
2. A time trial (250 cc), full throttle: race time, distance and top speed grow; 100 km crossed
   during the race shows the popup bottom left; the finish counts the race and a new record.
3. A championship race of the tuning class with the preset Formel 1 and Tempo 200 %, won
   (the places written): a win, the achievements Formel 1 and Tempo 200 %.
4. The trophy page of a championship won in 150 cc: "Meister 150 cc" and its label.
5. The stats page shows the numbers.
"""
import os
import re
import shutil
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_flow as F
import classtest as C
import ghostlib as G
import ghosttest as T

P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
ST = P.ST
ACH = P.ACH


def items(g):
    return [(t, y, re.sub(r"<[^>]*>", "", s)) for t, y, s in C.items(g)]


def st_i(g, name):
    return i32(g, g.gp + ST[name])


def st_f(g, name):
    return f32(g, g.gp + ST[name])


def has(g, key):
    return bool(g.u32(g.gp + ST["ach"]) >> ACH[key] & 1)


def back(g, wait=0.8):
    g.write(F.MENU_INJ, struct.pack("<f", 1.0))
    time.sleep(wait)


def run(g, out):
    # 1. the pages
    g.page(P.PAGE_HS)
    time.sleep(0.6)
    its = items(g)
    F.show(g, "page 16h")
    check("page 16h: item 3 'Statistik' at y 400, item 7 'Zurück' at y 440",
          its[P.HS_ITEM_STATS][1:] == (400, "Statistik") and its[P.HS_ITEM_BACK][1:] == (440, "Zurück"), repr(its))
    g.shot(os.path.join(out, "1_highscore.png"))
    press(g, P.HS_ITEM_STATS)
    check("'Statistik' opens page 24h", g.menu_state() == P.PAGE_STATS, "page %02X" % g.menu_state())
    F.show(g, "stats page")
    its = items(g)
    check("a new save: 'Erfolge: 0 von 26', zeros, no best average", its[0][2] == "Erfolge: 0 von 26"
          and any("Rennzeit: 0 h 00 min" in s and "(noch keiner)" in s for _, _, s in its), repr(its))
    check("the stats block got its marker", g.u32(g.gp + ST["mark"]) == P.STATS_MAGIC and st_i(g, "avg_track") == -1)
    g.shot(os.path.join(out, "2_stats_empty.png"))
    press(g, 0)
    check("'Erfolge' opens page 25h with 26 rows and 'Zurück'", g.menu_state() == P.PAGE_ACH
          and len([1 for t, _, s in items(g) if t == 0 and ":" in s]) == 26, "page %02X, %d items" % (g.menu_state(), len(items(g))))
    F.show(g, "achievements page")
    g.shot(os.path.join(out, "3_achievements.png"))
    back(g)
    check("'menu back': the stats page", g.menu_state() == P.PAGE_STATS)
    back(g)
    check("'menu back' again: page 16h with 'Statistik' selected", g.menu_state() == P.PAGE_HS and C.sel(g) == P.HS_ITEM_STATS,
          "page %02X sel %d" % (g.menu_state(), C.sel(g)))
    g.page(0)
    time.sleep(0.5)

    # 2. a time trial: 250 cc, Ägypten (its long start straight), full throttle
    g.write(g.gp + ST["dist"], struct.pack("<f", 100000.0 - 150.0))
    g.start_time_trial(4, 3)
    t0 = f32(g, g.u32(0x5E8520) + 0x20)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    shot_done = False
    for _ in range(60):
        time.sleep(0.25)
        if not shot_done and i32(g, P.ST_POP_CUR) == ACH["km100"] + 1:
            time.sleep(0.5)
            g.shot(os.path.join(out, "4_popup.png"))
            shot_done = True
    rt = f32(g, g.u32(0x5E8520) + 0x20) - t0
    check("race time counted (%.1f s, race clock %.1f s)" % (st_f(g, "time"), rt), abs(st_f(g, "time") - rt) < 1.0)
    check("distance counted, 100 km crossed: the achievement and its popup", st_f(g, "dist") > 100000.0
          and has(g, "km100") and shot_done, "dist %.0f" % st_f(g, "dist"))
    check("top speed counted (%.0f km/h)" % (st_f(g, "top") * 3.6), 100 < st_f(g, "top") * 3.6 < 300)
    crashed = i32(g, P.RT_FLAGS) & P.RT_CRASH
    note_crashes = st_i(g, "crashes")
    races0, rec0 = st_i(g, "races"), st_i(g, "records")
    up, written = T.finish(g, (30.0, 30.0, 30.0))
    time.sleep(1.5)
    check("the finish counts the race", st_i(g, "races") == races0 + 1)
    check("a new time trial record counts", st_i(g, "records") == rec0 + 1, "%d" % st_i(g, "records"))
    check("'Fehlerfrei' exactly when the race had no crash (crashes %d)" % note_crashes, has(g, "clean") == (not crashed))
    check("a mean speed with its track (Ägypten, %.0f km/h)" % (st_f(g, "avg") * 3.6),
          st_i(g, "avg_track") == 3 and st_f(g, "avg") > 10)
    g.kill()

    # 3. a championship race of the tuning class: Formel 1, Tempo 200 %, won
    g = G.Game(g.exe)
    f1 = dict(P.TUNE_PRESETS)["Formel 1"]
    g.write(g.gp + P.TUNE_VALUES, struct.pack("<8i", *f1))
    for mark, magic in ((P.TUNE_MARK, P.TUNE_MAGIC), (P.VALUES8_MARK, P.VALUES8_MAGIC), (P.OPP_MARK, P.OPP_MAGIC),
                        (P.STD_MARK, P.STD_MAGIC)):
        g.write(g.gp + mark, struct.pack("<I", magic))
    g.write(g.gp + P.OPP_VALUE, struct.pack("<i", 200))
    wins0, opp0 = st_i(g, "wins"), st_i(g, "opp_races")
    g.start_time_trial(5, 0, mode=1)
    time.sleep(2.0)
    race = g.u32(0x5E8520)
    places = g.u32(race + 0x48)
    g.write(places, struct.pack("<i", 0))
    g.force_finish((30.0, 30.0, 30.0))
    time.sleep(2.0)
    check("a race against computer karts and a win count", (st_i(g, "opp_races"), st_i(g, "wins"), st_i(g, "places"))
          == (opp0 + 1, wins0 + 1, 1), "%d %d %d" % (st_i(g, "opp_races"), st_i(g, "wins"), st_i(g, "places")))
    check("'Formel 1' and 'Tempo 200 %'", has(g, "f1") and has(g, "tempo200"))
    check("the preset's bit", g.u32(g.gp + ST["preset_bits"]) >> P.PRESET_F1 & 1 == 1)
    g.kill()

    # 4. the trophy page of a championship won in 150 cc
    g = G.Game(g.exe)
    g.write(g.gp + 0x1C, struct.pack("<i", 1))
    g.write(g.gp + 0x10, struct.pack("<i", 2))
    g.write(g.gp + 0x24, struct.pack("<i", 1))
    g.write(g.gp + 0x1FC, struct.pack("<7i", 0, 1, 2, 3, 4, 5, 6))
    c0 = st_i(g, "champs")
    g.page(0x1B)
    time.sleep(1.0)
    F.show(g, "trophy page")
    g.shot(os.path.join(out, "5_trophy.png"))
    check("a championship won: counted, 'Meister 150 cc'", st_i(g, "champs") == c0 + 1 and has(g, "m150"))
    check("... and its label on the page", any(s == "Erfolg: Meister 150 cc" for _, _, s in items(g)), repr(items(g)))
    g.page(0)
    time.sleep(0.3)
    g.page(P.PAGE_STATS)
    time.sleep(0.8)
    F.show(g, "stats page")
    g.shot(os.path.join(out, "6_stats.png"))
    its = items(g)
    n = bin(g.u32(g.gp + ST["ach"])).count("1")
    check("the stats page: 'Erfolge: %d von 26', the counts" % n, its[0][2] == "Erfolge: %d von 26" % n
          and any("Meisterschaften gewonnen: 1" in s for _, _, s in its), repr(its))   # (a killed test game saves nothing)
    return g


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "st_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_st")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    T.restore()
    g = G.Game(exe)
    try:
        g = run(g, out)
    finally:
        g.kill()
        time.sleep(1.0)
        shutil.copyfile(texts + ".bak_st", texts)
        os.remove(texts + ".bak_st")
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
