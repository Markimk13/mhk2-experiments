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
6. Power-up hits (see powerups()): who fired what, "Scharfschütze", "Täuschung", "Entkommen", a hit on the player.
Steps 2 and 3 also check the result overlay's line with the race (top speed, average, crashes;
power-ups in the race with computer karts).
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



def race_line(g, out, picture, race):
    """The result overlay's line with this race (1.12): top speed, average and crashes from the
    patch's RT_* counters; power-ups only in a race with computer karts."""
    for _ in range(40):
        if g.overlay_state() == 0x0E:
            break
        time.sleep(0.25)
    time.sleep(1.0)
    texts = F.overlay_texts(g)
    g.shot(os.path.join(out, picture))
    plain = [re.sub(r"<[^>]*>", "", t) for t in texts]
    line = next((t for t in plain if t.startswith("Spitze:")), None)
    top = round(f32(g, P.RT_TOP) * 3.6)
    t = f32(g, P.RT_TIME)
    avg = round(f32(g, P.RT_DIST) / t * 3.6) if t else 0
    want = "Spitze: %d km/h, Schnitt: %d km/h, Unfälle: %d" % (top, avg, i32(g, P.RT_N_CRASH))
    if race:
        want += "Power-ups: %d eingesetzt, %d Treffer, %d-mal getroffen" % (
            i32(g, P.RT_N_USED), i32(g, P.RT_N_GIVEN), i32(g, P.RT_N_HIT))
    check("result overlay: the line of this race (%s)" % want, line is not None
          and line.replace("<br>", "") == want and ("Power-ups" in line) == race and top > 0,
          "%r" % plain)

def items(g):
    return [(t, y, re.sub(r"<[^>]*>", "", s)) for t, y, s in C.items(g)]


def st_i(g, name):
    return i32(g, g.gp + ST[name])


def st_f(g, name):
    return f32(g, g.gp + ST[name])


def ach_bits(g):
    return g.u32(g.gp + ST["ach"]) | g.u32(g.gp + ST["ach2"]) << 32


def has(g, key):
    return bool(ach_bits(g) >> ACH[key] & 1)


def item_x(g, n):
    begin = g.u32(g.menu + 0x134)
    return struct.unpack("<f", g.read(begin + n * 0x54 + 0x24, 4))[0]


def back(g, wait=0.8):
    g.write(F.MENU_INJ, struct.pack("<f", 1.0))
    time.sleep(wait)


def run(g, out):
    # 1. the pages
    g.page(P.PAGE_HS)
    time.sleep(0.6)
    its = items(g)
    F.show(g, "page 16h")
    check("page 16h: item 3 'Statistik' at y %d, item 7 'Zurück' at y %d, the line at %d" % (P.HS_Y_STATS, P.HS_Y_BACK, P.HS_Y_LINE),
          its[P.HS_ITEM_STATS][1:] == (P.HS_Y_STATS, "Statistik") and its[P.HS_ITEM_BACK][1:] == (P.HS_Y_BACK, "Zurück")
          and its[P.HS_ITEM_LINE][:2] == (2, P.HS_Y_LINE), repr(its))
    g.shot(os.path.join(out, "1_highscore.png"))
    press(g, P.HS_ITEM_STATS)
    check("'Statistik' opens page 24h", g.menu_state() == P.PAGE_STATS, "page %02X" % g.menu_state())
    F.show(g, "stats page")
    its = items(g)
    n_ach = len(P.ACHIEVEMENTS)
    check("a new save: 'Erfolge: 0 von %d', zeros, no best average" % n_ach, its[0][2] == "Erfolge: 0 von %d" % n_ach
          and any(s.startswith("0 h 00 min") and "(noch keiner)" in s for _, _, s in its), repr(its))
    cols = [item_x(g, n) for n in range(2, 8)]
    check("three pairs of labels: values at x %g, names at x %g" % (P.ST_X_VALUES, P.ST_X_NAMES),
          cols == [P.ST_X_VALUES, P.ST_X_NAMES] * 3
          and [y for _, y, _ in its[2:8]] == [y for y in P.ST_Y0_ROWS for _ in (0, 1)], repr(cols))
    check("the stats block got its marker", g.u32(g.gp + ST["mark"]) == P.STATS_MAGIC and st_i(g, "avg_track") == -1)
    g.shot(os.path.join(out, "2_stats_empty.png"))
    press(g, 0)
    its = items(g)
    check("'Erfolge' opens page 25h: %d rows, 'Zurück', the first one's explanation" % P.ACH_ROWS,
          g.menu_state() == P.PAGE_ACH and [t for t, _, _ in its[:P.ACH_ROWS + 1]] == [1] * (P.ACH_ROWS + 1)
          and its[0][2] == "Meister 50 cc" and its[P.ACH_ITEM_BACK][2] == "Zurück"
          and its[P.ACH_ITEM_BACK + 1][2] == "Gewinne eine Meisterschaft in 50 cc.", repr(its))
    check("below the rows: '1 von %d' at y %d" % (n_ach, P.ACH_Y_COUNT),
          its[P.ACH_ITEM_BACK + 2][1:] == (P.ACH_Y_COUNT, "1 von %d" % n_ach), repr(its))
    F.show(g, "achievements page")
    g.shot(os.path.join(out, "3_achievements.png"))
    for _ in range(P.ACH_POS["km100"]):
        g.write(C.NAV_INJ + 4, struct.pack("<f", 1.0))
        time.sleep(0.35)
    its = items(g)
    top = P.ACH_POS["km100"] - (P.ACH_ROWS - 1)
    check("'menu down' %d times scrolls: '100 km' in the last row, its explanation and progress" % P.ACH_POS["km100"],
          (g.u32(P.ACH_TOP), g.u32(P.ACH_SEL), C.sel(g)) == (top, P.ACH_POS["km100"], P.ACH_ROWS - 1)
          and its[P.ACH_ROWS - 1][2] == "100 km" and "Fahre insgesamt 100 km.Stand: 0 von 100 km" in [s for _, _, s in its]
          and "%d von %d" % (P.ACH_POS["km100"] + 1, len(P.ACHIEVEMENTS)) in [s for _, _, s in its], repr(its))
    g.shot(os.path.join(out, "3a_achievements_scrolled.png"))
    for _ in range(P.ACH_ROWS):
        g.write(C.NAV_INJ, struct.pack("<f", 1.0))
        time.sleep(0.35)
    check("'menu up' on the first row scrolls back up", (g.u32(P.ACH_TOP), g.u32(P.ACH_SEL), C.sel(g)) == (top - 1, top - 1, 0),
          "%d %d %d" % (g.u32(P.ACH_TOP), g.u32(P.ACH_SEL), C.sel(g)))
    for _ in range(P.ACH_POS["shield"] - (top - 1)):      # the list's order (1.12): ACH_ORDER
        g.write(C.NAV_INJ + 4, struct.pack("<f", 1.0))
        time.sleep(0.35)
    its = items(g)
    rows = [t for _, _, t in its[:P.ACH_ROWS]]
    check("the list's order: 'Abgeprallt' right above 'Entkommen', 'Power-up-Meister' right below 'Power-up-Profi'",
          rows[-1] == "Abgeprallt" and any(t.startswith("Lass eine Lenkrakete an deinem Schutzschild") for _, _, t in its)
          and P.ACH_POS["escape"] == P.ACH_POS["shield"] + 1 and P.ACH_POS["used1000"] == P.ACH_POS["used100"] + 1,
          repr(its))
    for _ in range(P.ACH_POS["shield"] - P.ACH_POS["presets"]):
        g.write(C.NAV_INJ, struct.pack("<f", 1.0))
        time.sleep(0.35)
    its = items(g)
    check("'Alle Vorlagen' counts the %d presets that are no class: 'Stand: 0 von %d'" % (len(P.PRESETS_OWN), len(P.PRESETS_OWN)),
          any(t.endswith("Stand: 0 von %d" % len(P.PRESETS_OWN)) for _, _, t in its), repr(its))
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
    race_line(g, out, "4b_result_tt.png", False)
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
    check("'Alle Vorlagen': 1 of %d presets (1.12)" % len(P.PRESETS_OWN), st_i(g, "presets_n") == 1, "%d" % st_i(g, "presets_n"))
    race_line(g, out, "4c_result_race.png", True)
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
    n = bin(ach_bits(g)).count("1")
    check("the stats page: 'Erfolge: %d von %d'" % (n, len(P.ACHIEVEMENTS)),
          its[0][2] == "Erfolge: %d von %d" % (n, len(P.ACHIEVEMENTS)), repr(its))   # (a killed test game saves nothing)
    g.kill()
    return powerups(G.Game(g.exe), out)


def fire(g, car, kind):
    """Car fires power-up kind (the controller's fire key, Car::Update 0x433113)."""
    g.write(car + P.CAR_HELD_POWERUP, struct.pack("<i", kind))
    ctl = g.u32(car + 0x1F4)
    t0 = time.time()
    while i32(g, car + P.CAR_HELD_POWERUP) == kind and time.time() - t0 < 3.0:
        for _ in range(50):
            g.write(ctl + 0x22, b"\x01")


def entries(g):
    tab = g.read(P.PU_TAB, P.PU_N * P.PU_SIZE)
    return [struct.unpack_from("<IIfffI", tab, k * P.PU_SIZE) for k in range(P.PU_N)]


def locked_rocket(g, cars):
    """Kart 1 fires a Lenkrakete, locked onto the player: the rocket's object (or None)."""
    fire(g, cars[1], P.PU_MISSILE)
    rockets = [e for e in entries(g) if e[0] and e[1] == P.PU_MISSILE]
    if not rockets:
        return None
    g.write(rockets[0][0] + 0x6C, struct.pack("<I", cars[0]))
    return rockets[0][0]


def powerups(g, out):
    """6. Power-up hits in a single race (150 cc; the player first on the grid, the computer karts
    behind): a Glibberkugel fired on the grid hits a kart behind; a Fakebox moved next to an item
    box gets the flag of "Täuschung"; a Lenkrakete of kart 1 that the test locks onto the player
    and lets run out gives "Entkommen"; one that reaches the player counts as a hit."""
    g.start_time_trial(2, 3, mode=1)
    cm = g.u32(0x5E8520)
    while f32(g, cm + 0x20) < 0.05:
        time.sleep(0.02)
    cars = [g.u32(g.u32(cm + 0x10) + 4 * k) for k in range(7)]
    given0, hits0 = st_i(g, "hits_given"), st_i(g, "hits")
    fire(g, cars[0], P.PU_BALL)
    time.sleep(1.0)
    mask = g.u32(P.RT_HITMASK)
    k = mask.bit_length() - 1
    check("a Glibberkugel on the grid hits a kart: counted, its bit, the lap of the hit",
          st_i(g, "hits_given") == given0 + 1 and mask and not mask & 1 and g.read(P.RT_LAPMASK + k, 1)[0] == 1
          and i32(g, P.RT_LAST_TYPE) == P.PU_BALL and 0 < f32(g, P.RT_LAST_DIST) < 10,
          "given %d, mask %s, dist %.1f" % (st_i(g, "hits_given"), bin(mask), f32(g, P.RT_LAST_DIST)))
    check("... and its entry is free again", not any(e[0] and e[1] == P.PU_BALL for e in entries(g)))
    check("a hit after a short flight is no 'Scharfschütze'", not has(g, "sniper"))
    # Scharfschütze (1.12): the ball must fly PU_SNIPER_M from where it was fired. A ball fired on
    # the grid hits a kart at once (above); here the test moves the place where it was fired (its
    # PU_TAB entry) 150 m away as soon as the entry is there, before the hit. (The ball's own
    # position cannot be written: +10h is a copy of its physics body's.)
    for _ in range(3):                                    # the hit can come before the test's write
        given = st_i(g, "hits_given")
        g.write(cars[0] + P.CAR_HELD_POWERUP, struct.pack("<i", P.PU_BALL))
        ctl, t0, moved = g.u32(cars[0] + 0x1F4), time.time(), False
        while not moved and time.time() - t0 < 3.0:
            g.write(ctl + 0x22, b"\x01")
            for n, e in enumerate(entries(g)):
                if e[0] and e[1] == P.PU_BALL:
                    g.write(P.PU_TAB + n * P.PU_SIZE + 0x0C, struct.pack("<f", e[3] + 150.0))
                    moved = True
        time.sleep(1.0)
        if has(g, "sniper") or st_i(g, "hits_given") == given:
            break
    check("a Glibberkugel that flew %d m or more: 'Scharfschütze'" % P.PU_SNIPER_M, has(g, "sniper"))
    fire(g, cars[0], P.PU_FAKE)
    obj = [e for e in entries(g) if e[1] == P.PU_FAKE][0][0]
    near = None
    for x, z in BOXES:
        for _ in range(10):
            g.write(obj + 0x10, struct.pack("<f", x))
            g.write(obj + 0x18, struct.pack("<f", z))
            time.sleep(0.01)
        if [e for e in entries(g) if e[0] == obj][0][5] & P.PU_NEARBOX:
            near = (x, z)
            break
    check("a Fakebox next to an item box gets the flag of 'Täuschung'", near is not None)
    fire(g, cars[1], P.PU_MISSILE)
    rockets = [e for e in entries(g) if e[0] and e[1] == P.PU_MISSILE]
    check("kart 1's Lenkrakete gets an entry (not the player's)", len(rockets) == 1 and not rockets[0][5] & P.PU_MINE)
    if rockets:
        m = rockets[0][0]
        g.write(m + 0x6C, struct.pack("<I", cars[0]))      # locked onto the player
        g.write(m + 0x84, struct.pack("<f", 0.001))        # its time is up
        time.sleep(0.5)
    check("a Lenkrakete locked onto the player that runs out of time: no 'Entkommen' (1.12)", not has(g, "escape"))
    # Entkommen (1.12) needs a rocket that explodes at its point next to the player and misses
    # (more than 8 m). A test cannot make one: the rocket's position (+10h) is a copy of its
    # physics body's, a test-made explosion point makes the rocket turn back, and a real dodge at
    # full throttle missed by 300 m or hit. Writing the shield into car+274h crashed the game.
    hits1, m, t0 = st_i(g, "hits"), None, time.time()
    for _ in range(3):                                    # a rocket now and then never comes
        m = locked_rocket(g, cars)
        t0 = time.time()
        while m and st_i(g, "hits") == hits1 and time.time() - t0 < 8.0:
            time.sleep(0.1)
        if st_i(g, "hits") != hits1:
            break
    check("a Lenkrakete that reaches the player counts as a hit on the player (%.1f s)" % (time.time() - t0),
          st_i(g, "hits") == hits1 + 1 and m and g.u32(P.MSL_HITOBJ) == m)
    check("... and that is no 'Abgeprallt'", not has(g, "shield"))
    fire(g, cars[0], P.PU_SHIELD)                         # a real Schutzschild of the player
    check("the player's Schutzschild is on", i32(g, cars[0] + 0x274) == P.PU_SHIELD, "active %d" % i32(g, cars[0] + 0x274))
    hits2 = st_i(g, "hits")
    for _ in range(3):
        m = locked_rocket(g, cars)
        t0 = time.time()
        while m and g.u32(P.MSL_HITOBJ) != m and time.time() - t0 < 8.0:
            if i32(g, cars[0] + 0x274) != P.PU_SHIELD:      # it ran out before the rocket came: a new one
                fire(g, cars[0], P.PU_SHIELD)
            time.sleep(0.02)
        if m and g.u32(P.MSL_HITOBJ) == m:
            break
    check("a Lenkrakete that reaches the player's shield: 'Abgeprallt', no hit, no 'Entkommen' (1.12)",
          has(g, "shield") and st_i(g, "hits") == hits2 and not has(g, "escape"),
          "shield %s, hits %d -> %d" % (has(g, "shield"), hits2, st_i(g, "hits")))
    g.write(g.gp + P.ST["used"], struct.pack("<i", 1000))
    time.sleep(0.3)
    check("1000 power-ups used: 'Power-up-Meister' (1.12)", has(g, "used1000"))
    g.shot(os.path.join(out, "7_powerups.png"))
    return g


BOXES = []                    # the item boxes of all tracks (x, z), from the decrypted objects.txt in work\lNN
for _n in range(1, 9):
    _f = os.path.join(HERE, "..", "work", "l%02d" % _n, "objects.txt")
    if os.path.exists(_f):
        for _blk in open(_f, encoding="cp1252", errors="replace").read().split("PowerUpElement] ")[1:]:
            for _l in _blk.splitlines()[:14]:
                if '"Start Position"' in _l:
                    _v = [float(v) for v in _l.split()[2:5]]
                    BOXES.append((_v[0], _v[2]))
                    break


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
