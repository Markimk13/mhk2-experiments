"""Stats and achievements (patch 1.12) in a sandbox game (no keyboard, focus or mouse).

usage: stats_test.py <build dir> <out dir> [part ...]

Parts (default: all, one after another): pages (steps 1 to 5), resets (7), players (8), list (9),
boxes (10), hits (6). Each part starts from the restored fixtures, so nothing of one part (a
Tempo of 200 %, say) is left in settings.dat for the next. Calls with different parts can run at
the same time, three at most: each takes its own game folder.

<build dir>: a patcher output. The tool makes a test build of it (prep_class5.py) in a free game
folder, puts the build's text files there, and restores the fixtures before and after.

Steps (pictures in <out dir>):
1. Page 16h ("Bestzeiten"): item 3 is "Statistik" (y 400), item 7 "Zurück". "Statistik" opens
   page 24h: "Erfolge: 0 von 26", the three lines with zeros. "Erfolge" opens page 25h: 26 rows.
   "menu back" leads back step by step.
2. A time trial (250 cc), full throttle: race time, distance and top speed grow; 100 km crossed
   during the race shows the popup bottom left; the finish counts the race and a new record.
3. A championship race of the tuning class with the preset Formel 1 and Tempo 200 %, won
   (the places written): a win, the achievement Formel 1; not Kopf an Kopf, which needs a
   single computer kart (1.14, #41 point 6: gegner_ach_test.py).
4. The trophy page of a championship won in 150 cc: "Meister 150 cc" and its label.
5. The stats page shows the numbers.
6. Power-up hits (see powerups()): who fired what, "Scharfschütze", "Täuschung", "Entkommen", a hit on the player.
7. The resets (resets(), 1.13): each button asks first; "Abbrechen" and "menu back" keep everything;
   each reset clears its own part only; a 1.12 save gets the achievements' counters from its stats.
8. Two-player races (two_players(), 1.13): player 1 counts as in a race of one player; the
   achievements' copies stay equal to the stats; a duel is no race against computer karts.
9. The achievements of the new list (new_list(), 1.13): Platz da!, Aufholjagd, Stehaufmännchen,
   Perfektes Rennen and Turbofinish in 150 cc; in step 2 the Turbodose and Phantomjäger (2c: per list,
   the conversion of the old bits), in step 7 the conversion
   of a 1.12 save and of a save of the 1.13 work.
10. Geschenkesammler (gift_boxes(), 1.13): item boxes taken by player 1 in every lap, a box taken
   by a computer kart, a lap with a group missing.
Steps 2 and 3 also check the result overlay's line with the race (top speed, average, crashes;
power-ups in the race with computer karts).
"""
import ctypes
import os
import re
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_flow as F
import classtest as C
import gametexts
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


def rec_has(g, bit):
    """Phantomjäger's bit (REC_BITS, a slot of the record table)."""
    return bool(g.u32(g.gp + P.REC_BITS + 4 * (bit >> 5)) >> (bit & 31) & 1)


def old_rec(g):
    """An old save's Phantomjäger bits (rec_bits): 250 cc and the tuning class on Ägypten, no REC marker."""
    rb = 1 << (4 * 8 + 3) | 1 << (5 * 8 + 3)
    g.write(g.gp + ST["rec_bits"], struct.pack("<II", rb & 0xFFFFFFFF, rb >> 32))
    g.write(g.gp + P.REC, struct.pack("<I", 0))


def tuning(g, values):
    """The tuning class with these eight values, as a save of 1.9 on."""
    g.write(g.gp + P.TUNE_VALUES, struct.pack("<8i", *values))
    for mark, magic in ((P.TUNE_MARK, P.TUNE_MAGIC), (P.VALUES8_MARK, P.VALUES8_MAGIC), (P.OPP_MARK, P.OPP_MAGIC),
                        (P.STD_MARK, P.STD_MAGIC)):
        g.write(g.gp + mark, struct.pack("<I", magic))


def st_f(g, name):
    return f32(g, g.gp + ST[name])


def ach_bits(g):
    return g.u32(g.gp + ST["ach"]) | g.u32(g.gp + ST["ach2"]) << 32


def km(g, name):
    """The address of one of the patch's arrays with an entry per kart (.mod200d, issue #16)."""
    return C.km_field(name, g.exe)


def has(g, key):
    return bool(ach_bits(g) >> ACH[key] & 1)


def item_x(g, n):
    begin = g.u32(g.menu + 0x134)
    return struct.unpack("<f", g.read(begin + n * 0x54 + 0x24, 4))[0]


def back(g, wait=0.8):
    g.write(F.MENU_INJ, struct.pack("<f", 1.0))
    time.sleep(wait)


def run(g, out):
    # the tuning class open: its achievements are "?" while it is locked (1.13, hs_presets_test.py)
    g.write(g.gp + 0xFD08, struct.pack("<i", 5))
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
    check("three buttons: 'Erfolge', 'Statistik zurücksetzen', 'Zurück' at y %s (1.13)" % (P.ST_Y_BUTTONS,),
          [(t, y) for t, y, _ in its[:3]] == [(1, y) for y in P.ST_Y_BUTTONS]
          and [s for _, _, s in its[1:3]] == ["Statistik zurücksetzen", "Zurück"], repr(its[:3]))
    cols = [item_x(g, n) for n in range(3, 9)]
    check("three pairs of labels: values at x %g, names at x %g" % (P.ST_X_VALUES, P.ST_X_NAMES),
          cols == [P.ST_X_VALUES, P.ST_X_NAMES] * 3
          and [y for _, y, _ in its[3:9]] == [y for y in P.ST_Y0_ROWS for _ in (0, 1)], repr(cols))
    check("the stats block got its marker", g.u32(g.gp + ST["mark"]) == P.STATS_MAGIC and st_i(g, "avg_track") == -1)
    g.shot(os.path.join(out, "2_stats_empty.png"))
    press(g, 0)
    its = items(g)
    check("'Erfolge' opens page 25h: %d rows, 'Erfolge zurücksetzen', 'Zurück', the first one's explanation" % P.ACH_ROWS,
          g.menu_state() == P.PAGE_ACH and [t for t, _, _ in its[:P.ACH_ROWS + 2]] == [1] * (P.ACH_ROWS + 2)
          and its[0][2] == "Meister 50 cc" and its[P.ACH_ITEM_RESET][1:] == (P.ACH_Y_RESET, "Erfolge zurücksetzen")
          and its[P.ACH_ITEM_BACK][2] == "Zurück"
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
          rows[-1] == "Abgeprallt" and any(t.startswith("Lass eine Lenkrakete an Deinem Schutzschild") for _, _, t in its)
          and P.ACH_POS["escape"] == P.ACH_POS["shield"] + 1 and P.ACH_POS["hits500"] == P.ACH_POS["used100"] + 1,
          repr(its))
    for _ in range(P.ACH_POS["shield"] - P.ACH_POS["presets"]):
        g.write(C.NAV_INJ, struct.pack("<f", 1.0))
        time.sleep(0.35)
    its = items(g)
    names = ", ".join(P.TUNE_PRESETS[k][0] for k in P.PRESETS_OWN)
    check("'Alle Vorlagen' lists the %d presets still to win (1.13)" % len(P.PRESETS_OWN),
          any(t == "Gewinne noch mit jeder dieser %d Vorlagen ein Rennen: %s." % (len(P.PRESETS_OWN), names) for _, _, t in its), repr(its))
    back(g)
    check("'menu back': the stats page", g.menu_state() == P.PAGE_STATS)
    back(g)
    check("'menu back' again: page 16h with 'Statistik' selected", g.menu_state() == P.PAGE_HS and C.sel(g) == P.HS_ITEM_STATS,
          "page %02X sel %d" % (g.menu_state(), C.sel(g)))
    g.page(0)
    time.sleep(0.5)

    # 2. a time trial: 250 cc, Ägypten (its long start straight), full throttle
    g.write(g.gp + ST["a_dist"], struct.pack("<f", 100000.0 - 150.0))       # the threshold reads the achievements' own counter (1.13)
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
    check("distance counted, 100 km crossed: the achievement and its popup", st_f(g, "dist") > 100 and st_f(g, "a_dist") > 100000.0
          and has(g, "km100") and shot_done, "dist %.0f, a_dist %.0f" % (st_f(g, "dist"), st_f(g, "a_dist")))
    check("top speed counted (%.0f km/h)" % (st_f(g, "top") * 3.6), 100 < st_f(g, "top") * 3.6 < 300)
    crashed = i32(g, P.RT_FLAGS) & P.RT_CRASH
    note_crashes = st_i(g, "crashes")
    races0, rec0 = st_i(g, "races"), st_i(g, "records")
    up, written = T.finish(g, (30.0, 30.0, 30.0))
    time.sleep(1.5)
    check("the finish counts the race", st_i(g, "races") == races0 + 1)
    check("a new time trial record counts", st_i(g, "records") == rec0 + 1, "%d" % st_i(g, "records"))
    rec_bit = P.rec_slot(4, 4)                            # class 4, track 4 (Ägypten)
    check("the first record of this save in a list: its bit, no 'Phantomjäger' count (1.13)",
          st_i(g, "a_beats") == 0 and rec_has(g, rec_bit), "a_beats %d" % st_i(g, "a_beats"))
    check("no Turbodose: the achievements' top speed is the top speed; no '250 km/h' below it (%.0f km/h)"
          % (st_f(g, "a_top") * 3.6), st_f(g, "a_top") == st_f(g, "top") and has(g, "kmh250") == (st_f(g, "top") * 3.6 >= 250))
    check("a mean speed with its track (Ägypten, %.0f km/h)" % (st_f(g, "avg") * 3.6),
          st_i(g, "avg_track") == 3 and st_f(g, "avg") > 10)
    race_line(g, out, "4b_result_tt.png", False)
    g.kill()

    # 2b. the same track again with a Turbodose, faster: the own record beaten (1.13)
    # A killed game saved nothing: the record of 2. comes as an old save's bit (rec_bits, class
    # 4 x 8 + track 4 - 1), with one of the tuning class on the same track, and no REC marker:
    # st_init carries the class's bit to its slot and drops the tuning class's (2026-12-06)
    g = G.Game(g.exe)
    old_rec(g)
    g.start_time_trial(4, 3)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    time.sleep(2.0)
    fire(g, g.car(), P.POWERUP_CAN)
    active = i32(g, g.car() + P.CAR_ACTIVE_POWERUP)
    time.sleep(0.1)
    a_top0 = st_f(g, "a_top")
    time.sleep(6.0)
    check("a Turbodose is on (active %d): the race's flag, the achievements' top speed stays (%.0f -> %.0f km/h, top %.0f)"
          % (active, a_top0 * 3.6, st_f(g, "a_top") * 3.6, st_f(g, "top") * 3.6),
          active == P.POWERUP_CAN and i32(g, P.RT_FLAGS) & P.RT_CAN and st_f(g, "a_top") == a_top0)
    T.finish(g, (29.0, 29.0, 29.0))
    time.sleep(1.5)
    check("a faster run beats the own record: 'Phantomjäger' counts 1", st_i(g, "a_beats") == 1, "%d" % st_i(g, "a_beats"))
    check("an old save's bits: 250 cc carried to its slot, the tuning class's dropped (REC marker set)",
          rec_has(g, rec_bit) and not rec_has(g, 0x20 + 3) and g.u32(g.gp + P.REC) == P.REC_MAGIC)
    g.kill()

    # 2c. the first record of a preset's list on a track where the save set a tuning record
    # before (user 2026-12-06: Maximale Energie on Moorhuhn X): no 'Phantomjäger' count
    g = G.Game(g.exe)
    old_rec(g)
    max_e = [name for name, _ in P.TUNE_PRESETS].index("Maximale Energie")
    tuning(g, dict(P.TUNE_PRESETS)["Maximale Energie"])
    beats0, rec0 = st_i(g, "a_beats"), st_i(g, "records")
    g.start_time_trial(5, 3)
    T.finish(g, (29.0, 29.0, 29.0))
    time.sleep(1.5)
    me_bit = P.HS_BASES[P.HS_PRESETS.index(max_e)] + 3
    check("the first record of Maximale Energie: a record, its list's bit, no 'Phantomjäger' count",
          (st_i(g, "records"), st_i(g, "a_beats")) == (rec0 + 1, beats0) and rec_has(g, me_bit),
          "records %d, a_beats %d" % (st_i(g, "records"), st_i(g, "a_beats")))
    g.kill()
    for f in os.listdir(T.PH):                            # the new phantom of the preset
        if f.startswith("phantom-6-"):
            os.remove(os.path.join(T.PH, f))

    # 3. a championship race of the tuning class: Formel 1, Tempo 200 % (TEMPO_MAX; 150 % in 1.14-pre10..pre15), won
    g = G.Game(g.exe)
    f1 = dict(P.TUNE_PRESETS)["Formel 1"]
    g.write(g.gp + P.TUNE_VALUES, struct.pack("<8i", *f1))
    for mark, magic in ((P.TUNE_MARK, P.TUNE_MAGIC), (P.VALUES8_MARK, P.VALUES8_MAGIC), (P.OPP_MARK, P.OPP_MAGIC),
                        (P.STD_MARK, P.STD_MAGIC)):
        g.write(g.gp + mark, struct.pack("<I", magic))
    g.write(g.gp + P.OPP_VALUE, struct.pack("<i", P.TEMPO_MAX))
    wins0, opp0 = st_i(g, "wins"), st_i(g, "opp_races")
    g.start_time_trial(5, 0, mode=1)
    time.sleep(2.0)
    race = g.u32(0x5E8520)
    places = g.u32(race + 0x48)
    t0 = time.time()
    while time.time() - t0 < 0.5:                         # the race can sort the places again meanwhile
        g.write(places, struct.pack("<i", 0))
    g.force_finish((30.0, 30.0, 30.0))
    while time.time() - t0 < 1.0:
        g.write(places, struct.pack("<i", 0))
    time.sleep(1.5)
    check("a race against computer karts and a win count", (st_i(g, "opp_races"), st_i(g, "wins"), st_i(g, "places"))
          == (opp0 + 1, wins0 + 1, 1), "%d %d %d" % (st_i(g, "opp_races"), st_i(g, "wins"), st_i(g, "places")))
    check("'Formel 1'; not 'Kopf an Kopf' with 6 computer karts (1.14)", has(g, "f1") and not has(g, "rival200"))
    check("no power-up picked up: 'Ohne Hilfe'; the tuning class gives no 'Perfektes Rennen' (1.13)",
          has(g, "noitems") and not has(g, "perfect") and not has(g, "photo")
          and not i32(g, P.RT_FLAGS) & (P.RT_CRASH | P.RT_HIT | P.RT_PICKED),
          "flags %X" % i32(g, P.RT_FLAGS))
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
    g.page(0)
    time.sleep(0.3)
    g.write(g.gp + ST["preset_bits"], struct.pack("<I", 1 << P.PRESET_F1))   # as won in step 3 (the killed game saved nothing)
    g.write(P.ACH_SEL, struct.pack("<I", P.ACH_POS["presets"]))
    g.write(P.ACH_TOP, struct.pack("<I", P.ACH_POS["presets"]))
    g.page(P.PAGE_ACH)
    time.sleep(0.8)
    names = ", ".join(P.TUNE_PRESETS[k][0] for k in P.PRESETS_OWN if k != P.PRESET_F1)
    check("'Alle Vorlagen' with Formel 1 won: the page leaves it out of the presets still to win (1.13)",
          any(t == "Gewinne noch mit jeder dieser %d Vorlagen ein Rennen: %s." % (len(P.PRESETS_OWN) - 1, names)
              for _, _, t in items(g)), repr(items(g)))
    g.kill()


def fields(g, names):
    return {n: g.read(g.gp + ST[n], 4) for n in names}


def resets(g, out):
    """7. The two resets (1.13): each asks first, clears its own part and leaves the other; a save
    of 1.12 (no a_mark) starts the achievements' counters from its stats."""
    g.page(0)
    time.sleep(0.5)
    for name, v in (("time", 3600.0), ("dist", 50000.0), ("top", 80.0), ("races", 12), ("wins", 3),
                    ("records", 4), ("ch", 2), ("used", 30), ("beststreak", 2), ("crashes", 9)):
        g.write(g.gp + ST[name], struct.pack("<f" if "%s f" % name in P.ST_FIELDS else "<i", v))
    g.write(g.gp + ST["a_mark"], struct.pack("<I", 0))
    old = sum(1 << P.ACH_V12.index(k) for k in ("m50", "kmh300", "clean", "perfect", "shield", "used1000"))
    g.write(g.gp + ST["ach"], struct.pack("<II", old & 0xFFFFFFFF, old >> 32))
    for name in P.ST_A_NEW:
        g.write(g.gp + ST[name], struct.pack("<I", 0x12345678))
    g.page(P.PAGE_STATS)
    time.sleep(0.8)
    want = sum(1 << ACH[k] for k in ("m50", "shield"))
    check("a save of 1.12: the achievements' counters start from the stats; the new list keeps "
          "Meister 50 cc, Abgeprallt and drops 300 km/h, Fehlerfrei, Perfektes Rennen, Power-up-Meister (1.13)",
          all(g.read(g.gp + ST[b], 4) == g.read(g.gp + ST[a], 4) for a, b in P.ST_A_COPY)
          and st_i(g, "a_hits") == st_i(g, "hits_given")
          and all(st_i(g, name) == 0 for name in P.ST_A_NEW)
          and g.u32(g.gp + ST["a_mark"]) == P.ACH_MAGIC and ach_bits(g) == want, "bits %x, want %x" % (ach_bits(g), want))
    # a save of the 1.13 work before the new list: its counters stay, its bits are converted
    g.page(0)
    time.sleep(0.3)
    g.write(g.gp + ST["a_mark"], struct.pack("<I", P.ACH_MAGIC_V2))
    g.write(g.gp + ST["a_used"], struct.pack("<i", 7))
    g.write(g.gp + ST["ach"], struct.pack("<II", old & 0xFFFFFFFF, old >> 32))
    g.page(P.PAGE_STATS)
    time.sleep(0.8)
    check("a save of the 1.13 work (ACH2): the counters stay, the bits are converted",
          st_i(g, "a_used") == 7 and ach_bits(g) == want and g.u32(g.gp + ST["a_mark"]) == P.ACH_MAGIC,
          "a_used %d, bits %x" % (st_i(g, "a_used"), ach_bits(g)))
    # a save of the 1.13 work up to 2026-12-03 (ACH3): bits and counters stay, but Power-up-Meister
    # (1000 power-ups then, 500 hits now); a_hits from the stats' hits
    g.page(0)
    time.sleep(0.3)
    g.write(g.gp + ST["a_mark"], struct.pack("<I", P.ACH_MAGIC_V3))
    g.write(g.gp + ST["hits_given"], struct.pack("<i", 21))
    old3 = sum(1 << P.ACH_V13.index(k) for k in ("m50", "photo", "used1000"))
    g.write(g.gp + ST["ach"], struct.pack("<II", old3 & 0xFFFFFFFF, old3 >> 32))
    g.page(P.PAGE_STATS)
    time.sleep(0.8)
    want3 = sum(1 << ACH[k] for k in ("m50", "photo"))
    check("a save of the 1.13 work (ACH3): the bits stay but Power-up-Meister's, a_hits from the stats' hits",
          st_i(g, "a_used") == 7 and st_i(g, "a_hits") == 21 and ach_bits(g) == want3
          and g.u32(g.gp + ST["a_mark"]) == P.ACH_MAGIC, "a_hits %d, bits %x, want %x" % (st_i(g, "a_hits"), ach_bits(g), want3))
    for a, b in P.ST_A_COPY + (("hits_given", "a_hits"),):
        g.write(g.gp + ST[b], g.read(g.gp + ST[a], 4))
    stats0, ach0 = fields(g, P.ST_RESET_STATS), fields(g, P.ST_RESET_ACH)
    press(g, P.ST_ITEM_RESET)
    its = items(g)
    check("'Statistik zurücksetzen' asks first: page 26h, 'Abbrechen' selected",
          g.menu_state() == P.PAGE_CONF and C.sel(g) == P.CONF_ITEM_NO
          and [s for _, _, s in its[:2]] == ["Ja, zurücksetzen", "Abbrechen"]
          and "Statistik zurücksetzen?" in [s for _, _, s in its], repr(its))
    g.shot(os.path.join(out, "7_conf_stats.png"))
    press(g, P.CONF_ITEM_NO)
    check("'Abbrechen': back on the stats page with the button selected, nothing cleared",
          g.menu_state() == P.PAGE_STATS and C.sel(g) == P.ST_ITEM_RESET
          and fields(g, P.ST_RESET_STATS) == stats0, "page %02X sel %d" % (g.menu_state(), C.sel(g)))
    press(g, P.ST_ITEM_RESET)
    press(g, P.CONF_ITEM_YES)
    check("'Ja, zurücksetzen': the stats are zero, the best average has no track",
          g.menu_state() == P.PAGE_STATS and all(v == bytes(4) for v in fields(g, P.ST_RESET_STATS).values())
          and st_i(g, "avg_track") == -1, "page %02X" % g.menu_state())
    check("... the achievements and their counters stay", fields(g, P.ST_RESET_ACH) == ach0)
    its = items(g)
    check("... the page shows zeros", any(s.startswith("0 h 00 min") for _, _, s in its), repr(its))
    g.write(g.gp + ST["races"], struct.pack("<i", 5))
    stats1 = fields(g, P.ST_RESET_STATS)
    press(g, P.ST_ITEM_ACH)
    press(g, P.ACH_ITEM_RESET)
    its = items(g)
    check("'Erfolge zurücksetzen' asks first", g.menu_state() == P.PAGE_CONF and C.sel(g) == P.CONF_ITEM_NO
          and "Erfolge zurücksetzen?" in [s for _, _, s in its], repr(its))
    g.shot(os.path.join(out, "7_conf_ach.png"))
    press(g, P.CONF_ITEM_NO, key=0)
    check("'menu back': the page of achievements with the button selected, nothing cleared",
          g.menu_state() == P.PAGE_ACH and C.sel(g) == P.ACH_ITEM_RESET and fields(g, P.ST_RESET_ACH) == ach0,
          "page %02X sel %d" % (g.menu_state(), C.sel(g)))
    g.write(P.ST_POP_Q, struct.pack("<I", 1 << ACH["km100"]))
    press(g, P.ACH_ITEM_RESET)
    press(g, P.CONF_ITEM_YES)
    check("'Ja, zurücksetzen': no achievement, every counter of them zero, no popup waiting",
          g.menu_state() == P.PAGE_ACH and ach_bits(g) == 0
          and all(v == bytes(4) for v in fields(g, P.ST_RESET_ACH).values()) and g.u32(P.ST_POP_Q) == 0,
          "page %02X bits %x" % (g.menu_state(), ach_bits(g)))
    check("... the stats stay", fields(g, P.ST_RESET_STATS) == stats1)
    g.write(g.gp + ST["races"], struct.pack("<i", 0))
    check("both reset: the achievements' copies equal the stats (all zero)", not matched(g), matched(g))
    press(g, P.ACH_ITEM_BACK)
    its = items(g)
    check("the stats page: 'Erfolge: 0 von %d'" % len(P.ACHIEVEMENTS),
          its[0][2] == "Erfolge: 0 von %d" % len(P.ACHIEVEMENTS), repr(its[:1]))


def matched(g):
    """The pairs where the achievements' copies differ from the stats (top, distance, time, power-ups, records, challenges,
    streak)."""
    return [(x, y, g.read(g.gp + ST[x], 4).hex(), g.read(g.gp + ST[y], 4).hex())
            for x, y in P.ST_A_COPY if g.read(g.gp + ST[x], 4) != g.read(g.gp + ST[y], 4)]


def two_players(exe, out):
    """8. Two-player races (1.13, user 2026-12-02: player 1 counts for the stats and the
    achievements with a number in every mode, player 2 for nothing): a duel and a championship
    of two, 150 cc on Ägypten, player 1 first. The stats grow and the achievements' copies stay
    equal to them; a duel is no race against computer karts and no win; the popup in player 1's
    half; the trophy page of a championship of two counts."""
    for mode in (2, 3):
        g = G.Game(exe)
        try:
            g.start_time_trial(2, 3, mode=mode)
            time.sleep(0.5)
            for x, y in P.ST_A_COPY:                      # as after a reset of both
                g.write(g.gp + ST[y], g.read(g.gp + ST[x], 4))
            s0 = {n: st_i(g, n) for n in ("races", "opp_races", "wins")}
            d0 = st_f(g, "dist")
            g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
            time.sleep(5.0)
            g.write(P.ST_POP_Q, struct.pack("<I", 1 << ACH["km100"]))
            time.sleep(1.0)
            check("mode %d: the popup shows" % mode, i32(g, P.ST_POP_CUR) == ACH["km100"] + 1)
            g.shot(os.path.join(out, "8_popup_mode%d.png" % mode))
            cm = g.u32(0x5E8520)
            cl = [g.u32(a) for a in range(g.u32(cm + 0x10), g.u32(cm + 0x14), 4)]
            tab = g.u32(cm + 0x48)
            for k in range(len(cl)):
                g.write(tab + 4 * k, struct.pack("<i", k))
            for k in range(2):
                g.write(cl[k] + 0x258, struct.pack("<3fi", 30.0 + k, 30.0 + k, 30.0 + k, 3))
            time.sleep(3.0)
            s1 = {n: st_i(g, n) for n in ("races", "opp_races", "wins")}
            want = {n: s0[n] + (1 if n == "races" or mode == 3 else 0) for n in s0}
            check("mode %d (%d karts): player 1's race counts%s" % (mode, len(cl), "" if mode == 3 else ", no race against computer karts"),
                  s1 == want and st_f(g, "dist") > d0 + 50, "%r -> %r, %.0f m" % (s0, s1, st_f(g, "dist") - d0))
            check("mode %d: the achievements' copies equal the stats" % mode, not matched(g), repr(matched(g)))
            check("mode %d: 'Ohne Hilfe' %s" % (mode, "for a win against computer karts" if mode == 3 else "not in a duel"),
                  has(g, "noitems") == (mode == 3))
        finally:
            g.kill()
            time.sleep(1.0)
    g = G.Game(exe)
    try:
        g.write(g.gp + 0x1C, struct.pack("<i", 3))
        g.write(g.gp + 0x10, struct.pack("<i", 1))
        g.write(g.gp + 0x24, struct.pack("<i", 0))
        g.write(g.gp + 0x1FC, struct.pack("<7i", 0, 1, 2, 3, 4, 5, 6))
        g.page(0)
        time.sleep(0.3)
        g.page(P.PAGE_STATS)
        time.sleep(0.5)
        c0 = st_i(g, "champs")
        g.page(0x1B)
        time.sleep(1.0)
        check("a championship of two won: 'Meister 100 cc' and one championship more",
              has(g, "m100") and st_i(g, "champs") == c0 + 1, "champs %d -> %d" % (c0, st_i(g, "champs")))
    finally:
        g.kill()
        time.sleep(1.0)


def new_list(exe, out):
    """9. The achievements of the new list (1.13) in a race of 150 cc against computer karts on
    Ägypten: the Blaulicht on the grid touches the karts next to the player (km_ram_t); a kart that
    was touched and is then set back (the test writes its animation 20) gives 'Platz da!', one that
    was not touched does not. Then the player is last when the last lap starts (the test writes the
    place and the laps), 25 crashes (CRASHES_N), a win: 'Aufholjagd', 'Stehaufmännchen', 'Perfektes Rennen'
    (no crash, no hit), and no 'Ohne Hilfe' (the Blaulicht was picked up)."""
    g = G.Game(exe)
    try:
        g.start_time_trial(2, 3, mode=1)
        cm = g.u32(0x5E8520)
        while f32(g, cm + 0x20) < 0.05:
            time.sleep(0.02)
        cars = [g.u32(g.u32(cm + 0x10) + 4 * k) for k in range(7)]
        pos = [struct.unpack("<3f", g.read(c + 0x10, 12)) for c in cars]
        dist = [((p[0] - pos[0][0]) ** 2 + (p[2] - pos[0][2]) ** 2) ** 0.5 for p in pos]
        fire(g, cars[0], P.PU_SIREN)
        on = i32(g, cars[0] + P.CAR_ACTIVE_POWERUP) == P.PU_SIREN
        time.sleep(1.0)
        stamps = struct.unpack("<7f", g.read(km(g, "km_ram_t"), 28))
        touched = [k for k in range(1, 7) if stamps[k]]
        check("the Blaulicht on (%s) touches the karts next to the player on the grid: %s (metres %s)"
              % (on, touched, ["%.1f" % d for d in dist]), on and touched)
        for k in [k for k in range(1, 7) if not stamps[k]][:1] + touched[:1]:
            t0 = time.time()
            while time.time() - t0 < 0.4:
                g.write(cars[k] + P.CAR_ANIM, struct.pack("<i", P.CAR_ANIM_RESPAWN))
            time.sleep(0.2)
            check("kart %d %s, then set back: %s'Platz da!'" % (k, "touched" if stamps[k] else "not touched",
                                                               "" if stamps[k] else "no "), has(g, "ram") == bool(stamps[k]))
        g.write(cars[0] + P.CAR_HELD_POWERUP, struct.pack("<i", P.PU_SHIELD))
        time.sleep(0.3)                                   # held for some frames: picked up
        g.write(cars[0] + P.CAR_HELD_POWERUP, struct.pack("<i", -1))
        tab = g.u32(cm + 0x48)
        t0 = time.time()
        while time.time() - t0 < 0.6:
            g.write(tab, struct.pack("<i", 6))
            if time.time() - t0 > 0.2:
                g.write(cars[0] + P.CAR_LAPS, struct.pack("<i", P.COMEBACK_LAP))
        check("last at the start of the last lap: the race's flag", i32(g, P.RT_FLAGS) & P.RT_LASTLAP,
              "flags %X" % i32(g, P.RT_FLAGS))
        g.write(P.RT_N_CRASH, struct.pack("<i", P.CRASHES_N))
        fire(g, cars[0], P.POWERUP_CAN)                   # second with the can on, then first: Turbofinish
        t0 = time.time()
        while time.time() - t0 < 0.4:
            g.write(tab, struct.pack("<i", 1))
        t0 = time.time()
        while time.time() - t0 < 0.3:
            g.write(tab, struct.pack("<i", 0))
        g.force_finish((30.0, 30.0, 30.0))
        while time.time() - t0 < 0.8:
            g.write(tab, struct.pack("<i", 0))
        time.sleep(2.0)
        flags = i32(g, P.RT_FLAGS)
        keys = ("comeback", "crashes15", "perfect", "photo", "noitems", "kmh250")
        check("a win in 150 cc: 'Aufholjagd', 'Stehaufmännchen', 'Perfektes Rennen', 'Turbofinish'; no 'Ohne Hilfe', no '250 km/h'",
              [has(g, k) for k in keys] == [True, True, not flags & (P.RT_CRASH | P.RT_HIT), True, False, False],
              "flags %X, %s" % (flags, [(k, has(g, k)) for k in keys]))
        g.shot(os.path.join(out, "9_new_list.png"))
    finally:
        g.kill()
        time.sleep(1.0)


BOX_VTABLE = 0x0059B41C       # PowerUpElement (the item box; its update 0x4586D0 is the vfunc at +30h)


def find_boxes(g, track):
    """The item boxes of the race in memory: objects with the vtable whose position (+10h, +18h) is
    one of the track's boxes in objects.txt. {(x, z): object}"""
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)

    class MBI(ctypes.Structure):
        _fields_ = [("base", ctypes.c_void_p), ("abase", ctypes.c_void_p), ("aprot", ctypes.c_uint32),
                    ("size", ctypes.c_size_t), ("state", ctypes.c_uint32), ("prot", ctypes.c_uint32),
                    ("type", ctypes.c_uint32)]
    k32.VirtualQueryEx.argtypes = (ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t)
    k32.VirtualQueryEx.restype = ctypes.c_size_t
    want = {(round(x, 2), round(z, 2)) for x, z in TRACK_BOXES[track]}
    vt = struct.pack("<I", BOX_VTABLE)
    found, a, mbi = {}, 0x10000, MBI()
    while a < 0x7FFF0000 and k32.VirtualQueryEx(g.h, a, ctypes.byref(mbi), ctypes.sizeof(mbi)):
        size = mbi.size
        if mbi.state == 0x1000 and mbi.prot in (0x04, 0x40) and mbi.type == 0x20000:    # committed private RW
            try:
                blob = g.read(a, size)
            except Exception:
                blob = b""
            k = blob.find(vt)
            while k >= 0:
                if k % 4 == 0 and k + 0x1C <= len(blob):
                    x, _, z = struct.unpack_from("<3f", blob, k + 0x10)
                    if (round(x, 2), round(z, 2)) in want:
                        found[(round(x, 2), round(z, 2))] = a + k
                k = blob.find(vt, k + 1)
        a += size
    return found


def box_tab_addr(g):
    """Where box_tab (the groups of item boxes, BOX_GROUPS) is in the running game."""
    blob = b"".join(struct.pack("<3f", x, z, r * r) for grp in P.BOX_GROUPS for x, z, r in grp)
    base = 0x00400000
    pe = g.u32(base + 0x3C)
    n = struct.unpack("<H", g.read(base + pe + 6, 2))[0]
    opt = struct.unpack("<H", g.read(base + pe + 20, 2))[0]
    for i in range(n):
        name, vsize, va = struct.unpack("<8sII", g.read(base + pe + 24 + opt + 40 * i, 16))
        if name.rstrip(b"\0") == b".mod200":
            sec = g.read(base + va, vsize)
            return base + va + sec.index(blob)
    raise SystemExit("no .mod200")


def gift_boxes(exe, out):
    """10. Geschenkesammler (1.13) in a championship race of 150 cc (its level is gp+50h). The player's kart stands
    on the grid, so the test moves a box onto it; the box's group is looked up where the box is
    taken, so for each group the test points that group's entry of box_tab at the grid (the page
    made writable in this test game only) and puts it back after. Every group in each of the three
    laps, then the finish: earned. A box that a computer kart takes counts nothing. A second race
    with one group missing in lap 2: not earned."""
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.VirtualProtectEx.argtypes = (ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32,
                                     ctypes.POINTER(ctypes.c_uint32))
    for race, skip in ((1, None), (2, (1, 4))):           # skip: (lap, group) not taken
        g = G.Game(exe)
        try:
            g.write(g.gp + ST["ach"], struct.pack("<II", 0, 0))
            tab = box_tab_addr(g)
            old = ctypes.c_uint32()
            assert k32.VirtualProtectEx(g.h, tab, 12 * 80, 0x40, ctypes.byref(old))
            g.start_time_trial(2, 3, mode=1)
            cm = g.u32(0x5E8520)
            while f32(g, cm + 0x20) < 0.05:
                time.sleep(0.02)
            cars = [g.u32(g.u32(cm + 0x10) + 4 * k) for k in range(7)]
            track = i32(g, g.gp + 0x50)                   # the level of the race, 0..7
            groups = P.BOX_GROUPS[track]
            first = sum(len(grp) for grp in P.BOX_GROUPS[:track])
            boxes = find_boxes(g, track)
            check("race %d: the %d item boxes of track %d found; BOX_FULL has %d groups"
                  % (race, len(TRACK_BOXES[track]), track, len(groups)),
                  len(boxes) == len(TRACK_BOXES[track]) and g.u32(P.BOX_FULL) == (1 << len(groups)) - 1,
                  "found %d, full %x" % (len(boxes), g.u32(P.BOX_FULL)))
            box = next(iter(boxes.values()))
            home = g.read(box + 0x10, 12)

            def take(car, group=None):
                """The box onto `car` until it is taken; then back home and there again."""
                if group is not None:
                    px, _, pz = struct.unpack("<3f", g.read(car + 0x10, 12))
                    g.write(tab + 12 * (first + group), struct.pack("<3f", px, pz, 100.0))
                t0 = time.time()
                while g.read(box + 0x68, 1)[0] and time.time() - t0 < 2.0:
                    g.write(box + 0x10, g.read(car + 0x10, 12))
                    time.sleep(0.01)
                taken = not g.read(box + 0x68, 1)[0]
                time.sleep(0.1)
                g.write(box + 0x10, home)
                g.write(box + 0x68, b"\1")
                if group is not None:
                    x, z, r = groups[group]
                    g.write(tab + 12 * (first + group), struct.pack("<3f", x, z, r * r))
                return taken

            if race == 1:
                taken = take(cars[1])
                check("a box taken by a computer kart: no group", taken and g.u32(P.BOX_MASK) == 0,
                      "taken %s, mask %x" % (taken, g.u32(P.BOX_MASK)))
            for lap in range(P.RACE_LAPS):
                missed = [k for k in range(len(groups)) if (lap, k) != skip and not take(cars[0], k)]
                mask = g.u32(P.BOX_MASK)
                want = (1 << len(groups)) - 1 - (1 << skip[1] if skip and skip[0] == lap else 0)
                check("race %d, lap %d: the groups taken (%x)" % (race, lap, want), mask == want and not missed,
                      "mask %x, boxes not taken for groups %s" % (mask, missed))
                if lap < P.RACE_LAPS - 1:
                    g.write(cars[0] + P.CAR_LAPS, struct.pack("<i", lap + 1))
                    time.sleep(0.3)
            ok = i32(g, P.BOX_OK)
            if race == 1:                                 # the best average: a race of 60 s, 2000 m
                g.write(g.gp + ST["avg"], struct.pack("<f", 0.0))
                g.write(P.RT_TIME, struct.pack("<f", 60.0))
                g.write(P.RT_DIST, struct.pack("<f", 2000.0))
            g.force_finish((30.0, 30.0, 30.0))
            time.sleep(2.0)
            if race == 1:
                check("a championship race's best average has the race's track %d, not the menu's %d (1.13 fix)"
                      % (track, i32(g, g.gp + 0x20)), st_i(g, "avg_track") == track != i32(g, g.gp + 0x20),
                      "avg_track %d" % st_i(g, "avg_track"))
                check("every group in all three laps: 'Geschenkesammler' (laps counted before the finish: %d)" % ok,
                      ok == 2 and has(g, "boxes"))
            else:
                check("a group missing in lap 2: no 'Geschenkesammler'", ok < 0 and not has(g, "boxes"), "ok %d" % ok)
            g.shot(os.path.join(out, "10_boxes_%d.png" % race))
        finally:
            g.kill()
            time.sleep(1.0)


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
    g.write(g.gp + P.ST["a_hits"], struct.pack("<i", P.HITS_N - 1))      # Power-up-Meister (1.13): 500 hits,
    g.write(g.gp + P.ST["a_used"], struct.pack("<i", 1000))               # not 1000 power-ups used
    time.sleep(0.3)
    check("%d hits and 1000 power-ups used: no 'Power-up-Meister' yet" % (P.HITS_N - 1), not has(g, "hits500"))
    fire(g, cars[0], P.PU_BALL)
    time.sleep(1.0)
    check("the hit is number %d: 'Power-up-Meister' (1.13)" % P.HITS_N, st_i(g, "a_hits") == P.HITS_N and has(g, "hits500"),
          "a_hits %d" % st_i(g, "a_hits"))
    mask = g.u32(km(g, "km_hitmask"))                     # (which kart: the nearest in the ball's way)
    k = mask.bit_length() - 1
    check("a Glibberkugel on the grid hits a kart: counted, its bit, the lap of the hit",
          st_i(g, "hits_given") == given0 + 1 and mask and not mask & 1 and g.read(km(g, "km_lapmask") + k, 1)[0] == 1
          and i32(g, P.RT_LAST_TYPE) == P.PU_BALL and 0 < f32(g, P.RT_LAST_DIST) < 20,          # a short flight (Scharfschütze: 100 m)
          "given %d, mask %s, laps %s, dist %.1f" % (st_i(g, "hits_given"), bin(mask),
                                                     g.read(km(g, "km_lapmask"), 7).hex(), f32(g, P.RT_LAST_DIST)))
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
        g.write(P.MSL_HITOBJ, struct.pack("<I", 0))       # the next rocket can get the address of the last one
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
    check("... and %d hits gave 'Power-up-Meister' (1.13, at the start of this step)" % P.HITS_N, has(g, "hits500"))
    g.shot(os.path.join(out, "7_powerups.png"))
    # more items on the road than the table has entries: the newest one is always in it (1.14; before, it was left out)
    lost = 0
    for _ in range(P.PU_N + 3):
        was = max(e[2] for e in entries(g))
        fire(g, cars[0], P.PU_FAKE)
        time.sleep(0.1)
        lost += max(e[2] for e in entries(g)) <= was
    check("%d Fakeboxes: each new one gets an entry" % (P.PU_N + 3), not lost and all(e[0] for e in entries(g)), "%d left out" % lost)


BOXES = []                    # the item boxes of all tracks (x, z), from the decrypted objects.txt in work\lNN
TRACK_BOXES = {}              # ... per track index
for _n in range(1, 9):
    _f = os.path.join(HERE, "..", "work", "l%02d" % _n, "objects.txt")
    if os.path.exists(_f):
        for _blk in open(_f, encoding="cp1252", errors="replace").read().split("PowerUpElement] ")[1:]:
            for _l in _blk.splitlines()[:14]:
                if '"Start Position"' in _l:
                    _v = [float(v) for v in _l.split()[2:5]]
                    BOXES.append((_v[0], _v[2]))
                    TRACK_BOXES.setdefault(_n - 1, []).append((_v[0], _v[2]))
                    break


def in_game(part):
    """A part that takes a running game: starts it and stops it after."""
    def go(exe, out):
        g = G.Game(exe)
        try:
            part(g, out)
        finally:
            g.kill()
    return go


PARTS = {"pages": in_game(run), "resets": in_game(resets), "players": two_players, "list": new_list,
         "boxes": gift_boxes, "hits": in_game(powerups)}


def main():
    build, out, parts = sys.argv[1], sys.argv[2], sys.argv[3:] or list(PARTS)
    unknown = [n for n in parts if n not in PARTS]
    if unknown:
        raise SystemExit("unknown part %s; there are %s" % (", ".join(unknown), ", ".join(PARTS)))
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "st_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    kept_texts = gametexts.install(build, T.GAME)
    try:
        for name in parts:
            T.restore()
            PARTS[name](exe, out)
            time.sleep(1.0)
    finally:
        gametexts.restore(kept_texts)
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
