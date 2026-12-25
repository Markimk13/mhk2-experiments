"""The tab "Zu zweit" of the challenges (1.14, issue #45) in a sandbox game: two players, one after the other. No keyboard, focus or mouse.
usage: challenge_two.py <build dir> <out dir> [--prepared] [prep] [look] [keys] [round] [clock] [ends] [save] [reset] [others] [mouse]     (German or English build)

look    pictures of the page in every phase, the question, the race, the result pages, the pause page.
keys    the way of the keys over the page in each phase; Q / E from every button; R / Entf; a typed seed.
round   whole rounds: who starts, the same stretch and preset for both, each one's driver, player 1's phantom with player 1's driver for
        player 2; who wins: both times, the same time, one missing, both missing; the points and the next starter against two_player_round().
clock   what counts: the driving; not the countdown, the pause, the result pages; a restart; the time up in a try, between two tries,
        no other try then; TIME_TEXT and tp_cents against two_player_cents().
ends    a round broken off by the pause page and by "Runde abbrechen": it does not count, the same player starts; the tab left and opened.
save    the points and the starter after the game was closed and started again; an old save; a round left open is gone.
reset   "Punkte zurücksetzen": no, yes.
others  what a round may not change: the player's own best times, phantoms, lists, choice, challenge counters; the other tabs behind it.
mouse   the buttons, the offers and the tabs with the test build's simulated mouse.

Up to three at once: each process claims its own game folder (game, game2, game3; MHK2_GAME picks one) and prepares the test build there.
prep      only prepares the test build in this process's folder.
--prepared  takes the test build that is there; refused when it is older than the build.
A part that dies counts as failed, the ones behind it still run, each in a new game.
"""
import ctypes
import hashlib
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import traceback

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))      # (the other tools, when this one lies elsewhere)
sys.path.append(TOOLS)
import challenge_tabs as TB
import challenge_flow as F
import classtest as C
import doc_shots as D
import ghostlib as G
import ghosttest as T
import harness as H
import pause_look as PL
from mhk2patch import model

P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
TAB = P.CHL_ITEM_TAB0 + P.CH_TAB_TWO
SEED, MID, NEXT, BACK, DRIVER, RESET, OFFER0 = (P.CHL_ITEM_SEED, P.CHL_ITEM_DELETE, P.CHL_ITEM_NEXT, P.CHL_ITEM_BACK, P.CHL_ITEM_DRIVER, P.TP_ITEM_RESET,
                                               P.LV_ITEM_OFFER0)
STRAIGHT = 341720                          # a stretch that begins on a straight: the test does not steer
SELECT, STUB = 0x00414BC0, 0x00593A40      # the pause page's "menu select"; the test build's stub (combos_restart.py)
LAB, OUT = {}, [""]


def fld(name, k=0):
    if name not in LAB:
        LAB[name] = C.km_field(name, C.MOUSE_EXE)
    return LAB[name] + 4 * k


def km(g, name, k=0):
    return i32(g, fld(name, k))


def kf(g, name, k=0):
    return f32(g, fld(name, k))


def points(g):
    return i32(g, g.gp + P.TP_POINTS), i32(g, g.gp + P.TP_POINTS + 4)


def starter(g):
    return i32(g, g.gp + P.TP_START)


def turn(g):
    """The player whose turn it is (0, 1)."""
    return starter(g) ^ (km(g, "km_tpphase") == P.TP_SECOND)


def texts(g):
    return [t for _, _, t in raw(g)]


def raw(g):
    return C.items(g, raw=True)


def shot(g, name):
    time.sleep(0.35)
    g.shot(os.path.join(OUT[0], name + ".png"))


def said(g):
    """The page's texts without their tags, to compare with says()."""
    return [C.untag(t) for t in texts(g)]


def says(n, *args):
    return C.untag(text(n, *args))


def text(n, *args):
    return F.TEXT[n] % args if args else F.TEXT[n]


def open_tab(g):
    TB.to_tab(g, P.CH_TAB_TWO)


def fresh(g, points_=(0, 0), start=0):
    """The tab with a new round: these points, this starter, a stretch with a straight start."""
    if g.menu_state() == P.PAGE_TP:
        press(g, BACK, wait=0.5)
    g.write(g.gp + P.TP_SAVE, struct.pack("<4I", P.TP_MAGIC, *points_, start))
    for k in range(2):
        g.write(g.gp + P.TP_PICKS + 4 * k, struct.pack("<I", 0))
    g.write(fld("km_tpseed"), struct.pack("<I", 0))
    open_tab(g)
    type_seed(g, STRAIGHT)


def type_seed(g, seed):
    press(g, SEED, wait=0.5)
    s = bytearray(g.read(g.menu + 0x17C, 0x1C))
    data = b"%d" % seed
    s[4:5 + len(data)] = data + b"\0"                          # (behind a race old bytes lie there)
    struct.pack_into("<II", s, 0x14, len(data), 15)
    g.write(g.menu + 0x17C, bytes(s))
    g.write(g.menu + 0x174, struct.pack("<i", len(data)))
    press(g, 0, wait=0.5)
    check("a typed seed: back on the tab with it, 'Weiter' selected", (g.menu_state(), g.u32(P.CH_SEED0), C.sel(g), km(g, "km_tpphase")) == (P.PAGE_TP, seed, NEXT, P.TP_FIRST),
          "%02X %d %d" % (g.menu_state(), g.u32(P.CH_SEED0), C.sel(g)))


def driver(g, char):
    """The player whose turn it is takes this driver, by the keys."""
    for _ in range(8):
        if g.u32(g.gp + 0x58) == char:
            return
        g.write(g.menu + 0x148, struct.pack("<i", DRIVER))
        TB.key(g, "right")
    raise SystemExit("no driver %d" % char)


def throttle(g, v):
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, v))


def wait_go(g):
    t0 = time.time()
    while f32(g, g.u32(0x5E8520) + 0x20) <= 0.0 and time.time() - t0 < 60:
        time.sleep(0.02)


def start(g, length=0.012):
    """"Weiter": the race of this turn, until the green light."""
    n0 = g.init_count()
    throttle(g, 0.0)
    press(g, NEXT, wait=0.2)
    t0 = time.time()
    while g.init_count() == n0 and time.time() - t0 < 90:
        time.sleep(0.2)
    g.write(P.CH_LEN, struct.pack("<f", length))
    wait_go(g)


def again(g, item=0):
    """"Rennen wiederholen" of the result list, until the green light."""
    throttle(g, 0.0)
    begin(g, lambda: g.select(item))


def begin(g, how):
    how()
    t0 = time.time()
    while f32(g, g.u32(0x5E8520) + 0x20) > 0.0 and time.time() - t0 < 30:
        time.sleep(0.02)
    check("the race begins again", time.time() - t0 < 30)
    wait_go(g)


def H_SEL(g):
    return g.overlay() + 0x148


def drive(g, wait=0.0, to_list=True):
    """Waits, then full throttle to the end: the time of the run. Then the result list."""
    time.sleep(wait)
    throttle(g, 1.0)
    ok, _ = F.finish_state(g)
    throttle(g, 0.0)
    run = f32(g, g.gp + P.PHANTOM_RUN + 0x58)
    check("finished (%.2f)" % run, ok)
    if to_list:
        g.select(0)
        time.sleep(0.8)
    return run


def set_time(g, player, t):
    """The best time of a player's turn as the test wants it."""
    g.write(fld("km_tptime", player), struct.pack("<f", t))


def out_of_race(g, item=2):
    n0 = g.init_count()
    g.select(item)
    g.wait_menu(n0)
    time.sleep(0.8)
    check("back on the tab", g.menu_state() == P.PAGE_TP and i32(g, P.CH_ACTIVE) == 1 and km(g, "km_tp") == 1, "%02X" % g.menu_state())


def phantom(g):
    """The driver of the phantom in this race, None without one: gp+54h. The game makes the second car in any case."""
    return F.ghost_char(g) if g.read(g.gp + 0x54, 1)[0] else None


def pause(g, name=None):
    menu, page = PL.pause(g)
    its = PL.items(g, menu)
    if name:
        shot(g, name)
    return menu, page, its


def pause_press(g, menu, item):
    stub = b"\xE8" + struct.pack("<i", STUB - SELECT - 5)
    if g.read(SELECT, 5) != stub:
        g.write(SELECT, stub)
    g.write(menu + 0x148, struct.pack("<i", item))
    g.write(G.NAME_INJ, struct.pack("<f", 1.0))


def pause_leave(g, menu):
    n0 = g.init_count()
    pause_press(g, menu, 6)
    check("out of the race by the pause page", bool(g.wait_menu(n0)))
    time.sleep(0.8)
    check("... on the tab", g.menu_state() == P.PAGE_TP, "%02X" % g.menu_state())


def files():
    """Everything a round may not change: the lists and every phantom but the round's own two."""
    found = {}
    for path in [os.path.join(T.GAME, P.STR_CHL_FILE), os.path.join(T.GAME, P.STR_LV_FILE)] + [os.path.join(T.PH, f) for f in sorted(os.listdir(T.PH))]:
        name = os.path.basename(path)
        if os.path.isfile(path) and name not in ("two-1.mhk2", "two-2.mhk2", "new-phantom.mhk2"):
            found[name] = hashlib.md5(open(path, "rb").read()).hexdigest()
    return found


def own(g):
    """What the save knows of the player's challenges and best times."""
    return {"daily": g.read(g.gp + P.DAILY_ENTRY, 12), "pick": g.read(g.gp + P.CH_PICK, 8), "highscores": hashlib.md5(g.read(g.gp + 0x234, P.STATS - 0x234) + g.read(g.gp + P.STATS + 0xB4, 0x2BB0 - P.STATS - 0xB4)).hexdigest(),
            "phantoms": hashlib.md5(g.read(g.gp + G.PH_TABLE, G.PH_SIZE * 128)).hexdigest(), "stats": {k: g.u32(g.gp + v) for k, v in P.ST.items()}}


def settings(g):
    """The player's own settings, on page 4 with no challenge drawn: F.settings_of and the dwords of GameParameters in front of the
    arrays of a race (+54h the phantom flag, +5Ch the computer karts' drivers, +74h times, +E4h names, +1A8h places, +1C4h times,
    +1E0h points, +1FCh the order, +218h the strengths dealt at each race start; the highscores begin at +234h)."""
    press(g, TB.first(g) + TB.BACK, wait=0.8)
    check("'Zurück': page 4, no challenge", (g.menu_state(), i32(g, P.CH_ACTIVE)) == (P.PAGE_MODE, 0), "%02X" % g.menu_state())
    return F.settings_of(g), struct.unpack("<21I", g.read(g.gp, 0x54))


def turn_of(g, seconds, char=None, name=None):
    """A whole turn with one run (seconds: how long it stands first; None: no valid time). Returns the time."""
    if char is not None:
        driver(g, char)
    who, ph = turn(g), km(g, "km_tpphase")
    start(g)
    if name:
        shot(g, name + "_race")
    if seconds is None:                              # the time runs out, the pause page ends the turn
        g.write(fld("km_tpbase"), struct.pack("<f", P.TP_LIMIT))
        time.sleep(0.2)
        menu, page, its = pause(g, name and name + "_pause_up")
        check("the time is up: no restart on the pause page, 'Fertig'", (page, its[5][0], C.untag(its[5][1]).strip(), its[6][1]) == (0x0B, 0, "", text(P.TXT_TP_END)), repr(its[4:7]))
        pause_leave(g, menu)
        run = 0.0
    else:
        run = drive(g, seconds, to_list=False)
        if name:
            shot(g, name + "_overlay")
        g.select(0)
        time.sleep(0.8)
        if name:
            shot(g, name + "_list")
        check("the time is this turn's best", abs(kf(g, "km_tptime", who) - run) < 1e-4 and km(g, "km_tpchar", who) == g.u32(g.gp + 0x58), "%.3f, %.3f" % (kf(g, "km_tptime", who), run))
        out_of_race(g)
    check("after the turn: phase %d" % (ph + 1), km(g, "km_tpphase") == ph + 1, "%d" % km(g, "km_tpphase"))
    return run


def look(g):
    fresh(g, (3, 2))
    shot(g, "1_first")
    F.show(g, "phase 1")
    seed = g.u32(P.CH_SEED0)
    turn_of(g, 0.0, 2, "2_p1")
    shot(g, "3_second")
    F.show(g, "phase 2")
    turn_of(g, 1.0, 5, "4_p2")
    shot(g, "5_result")
    F.show(g, "result")
    check("the values of the result end without a comma", not any(re.search(r", *$", t) for t in said(g)), repr(said(g)))
    press(g, RESET, wait=0.5)
    check("the question", g.menu_state() == P.PAGE_CONF)
    F.show(g, "question")
    shot(g, "6_question")
    press(g, P.CONF_ITEM_NO, wait=0.5)
    press(g, NEXT, wait=0.5)
    shot(g, "7_next")
    check("a new round: another seed, player 2 starts", g.u32(P.CH_SEED0) != seed and turn(g) == 1 and km(g, "km_tpphase") == P.TP_FIRST)
    turn_of(g, None, None, "8_none")
    shot(g, "8_none_second")
    start(g)
    menu, _, its = pause(g, "9_pause")
    print([C.untag(t) for _, t in its])
    pause_leave(g, menu)
    shot(g, "9_broken")
    for n in (999, 0):
        fresh(g, (n, 0))
        shot(g, "points_%d" % n)


def rounds(g):
    # what the pages show against the memory, the draw, the phantom
    fresh(g)
    check("player 1 starts, no points", (turn(g), points(g)) == (0, (0, 0)) and says(P.TXT_TP_STARTS, 1) in said(g), repr(raw(g)[:4]))
    offers = model.challenge_offers(STRAIGHT)
    press(g, OFFER0 + 1, wait=0.5)
    check("the second offer taken", i32(g, P.CH_PRESET) == offers[1] == km(g, "km_tppreset"))
    turn_of(g, 0.8, 2)
    old = F.settings_of(g)
    check("player 2: the same seed and preset", (g.u32(P.CH_SEED0), i32(g, P.CH_PRESET), turn(g)) == (STRAIGHT, offers[1], 1) and says(P.TXT_TP_NEXT, 2) in said(g), repr(said(g)[:4]))
    check("no offers and no seed to choose", all(typ == 0 for typ, _, _ in [raw(g)[SEED]] + raw(g)[OFFER0:OFFER0 + 1]), repr(raw(g)[OFFER0:]))
    t1 = kf(g, "km_tptime", 0)
    driver(g, 5)
    check("... another driver, the same values", F.settings_of(g)["values"] == old["values"] and F.settings_of(g)["track"] == old["track"])
    start(g)
    check("player 2 sees a phantom, player 1's driver in it", phantom(g) == 2, repr(phantom(g)))
    check("... with player 1's time", abs(struct.unpack_from("<f", open(os.path.join(T.PH, "two-1.mhk2"), "rb").read(), 0x58)[0] - t1) < 1e-4 and abs(f32(g, P.CH_BEST) - t1) < 1e-5)
    t2 = drive(g, 1.5)
    begin(g, lambda: g.select(0))
    check("the second try: still player 1's phantom", phantom(g) == 2 and abs(f32(g, P.CH_BEST) - t1) < 1e-5)
    t3 = drive(g, 0.0)
    check("the better of two tries counts", abs(kf(g, "km_tptime", 1) - min(t2, t3)) < 1e-4, "%.2f %.2f %.2f" % (t2, t3, kf(g, "km_tptime", 1)))
    out_of_race(g)
    win, pts = model.two_player_round(t1, min(t2, t3))
    check("the result: %r" % ((win, pts),), (km(g, "km_tpwin"), points(g), starter(g), km(g, "km_tpphase")) == (win, pts, 1, P.TP_RESULT), repr((km(g, "km_tpwin"), points(g), starter(g))))
    # the starter's own second try has his own phantom
    press(g, NEXT, wait=0.5)
    type_seed(g, STRAIGHT)
    check("the next round: player 2 starts, with the driver of the last round", turn(g) == 1 and g.u32(g.gp + 0x58) == 5)
    start(g)
    check("no phantom at the first try", phantom(g) is None and km(g, "km_tpghost") == 0)
    t2 = drive(g, 0.0)
    begin(g, lambda: g.select(0))
    check("the starter's second try: the own phantom", phantom(g) == 5 and abs(f32(g, P.CH_BEST) - t2) < 1e-5)
    drive(g, 1.0)
    out_of_race(g)
    check("player 1 with the driver of the last round", turn(g) == 0 and g.u32(g.gp + 0x58) == 2)
    base = points(g)
    # the same time, one missing, both missing: real turns, the time that decides written
    turn_of(g, 0.0)
    pts = model.two_player_round(kf(g, "km_tptime", 0), kf(g, "km_tptime", 1))[1]
    check("points", points(g) == (base[0] + pts[0], base[1] + pts[1]) and starter(g) == 0, repr((points(g), base, pts)))
    for name, first, second in (("the same time", 1.0, "same"), ("the same hundredth", 1.0, "near"), ("the second missing", 0.0, None), ("the first missing", None, 0.0), ("both missing", None, None)):
        press(g, NEXT, wait=0.5)
        type_seed(g, STRAIGHT)
        who, base = turn(g), points(g)
        turn_of(g, first)
        t = kf(g, "km_tptime", who)
        if isinstance(second, str):
            start(g)
            drive(g, 0.5)
            cut = int(t * 100) / 100 + 0.002
            set_time(g, who, t if second == "same" else cut)
            set_time(g, 1 - who, t if second == "same" else cut + 0.005)
            out_of_race(g)
        else:
            if first is None:
                driver(g, 3)
                start(g)
                check("no time of the first player: no phantom of theirs", km(g, "km_tptime", who) == 0 and i32(g, P.CH_BEST) == 0 and phantom(g) is None and km(g, "km_tpghost") == 0)
                if second is None:
                    g.write(fld("km_tpbase"), struct.pack("<f", P.TP_LIMIT))
                    time.sleep(0.2)
                    pause_leave(g, pause(g)[0])
                else:
                    drive(g, second)
                    out_of_race(g)
            else:
                turn_of(g, second)
        times = kf(g, "km_tptime", 0), kf(g, "km_tptime", 1)
        win, pts = model.two_player_round(*times)
        check("%s: %r" % (name, (win, pts)), (km(g, "km_tpwin"), points(g), starter(g)) == (win, (base[0] + pts[0], base[1] + pts[1]), 1 - who) and win == {"the same time": P.TP_TIE, "the same hundredth": P.TP_TIE,
              "the second missing": who, "the first missing": 1 - who, "both missing": P.TP_NOBODY}[name], "%r %r %r" % (times, points(g), km(g, "km_tpwin")))
        want = {P.TP_TIE: says(P.TXT_TP_TIE), P.TP_NOBODY: says(P.TXT_TP_NOBODY)}.get(win) or says(P.TXT_TP_WINS, win + 1)
        its = said(g)
        check("... on the page: the line, both times, the points", its[1] == want and its[0] == says(P.TXT_TP_POINTS, *points(g)) and
              its[2:4] == [says(P.TXT_TP_TIME, k + 1, F.time_text(times[k])) if times[k] else says(P.TXT_TP_TIME_NONE, k + 1) for k in range(2)], repr(its[:4]))
        shot(g, "round_" + name.replace(" ", "_"))
    fresh(g, (P.TP_MAX, P.TP_MAX))
    turn_of(g, 0.0)
    turn_of(g, 0.5)
    check("the points stop at %d" % P.TP_MAX, points(g) == (P.TP_MAX, P.TP_MAX), repr(points(g)))


def left(g):
    return P.TP_LIMIT - kf(g, "km_tpbase") - kf(g, "km_tpcur")


def clock(g):
    fresh(g)
    n0 = g.init_count()
    press(g, NEXT, wait=0.2)
    while g.init_count() == n0:
        time.sleep(0.2)
    g.write(P.CH_LEN, struct.pack("<f", 0.012))
    time.sleep(1.0)
    check("the countdown: the whole time is left", left(g) == P.TP_LIMIT and f32(g, g.u32(0x5E8520) + 0x20) <= 0, "%.2f" % left(g))
    shot(g, "clock_countdown")
    wait_go(g)
    t0, a = f32(g, g.u32(0x5E8520) + 0x20), left(g)
    time.sleep(3.0)
    t1, b = f32(g, g.u32(0x5E8520) + 0x20), left(g)
    check("in the race the time runs like the race clock", abs((a - b) - (t1 - t0)) < 0.1, "%.2f %.2f" % (a - b, t1 - t0))
    menu, _, its = pause(g)
    a = left(g)
    time.sleep(3.0)
    check("the pause takes no time", left(g) == a, "%.2f %.2f" % (a, left(g)))
    check("the pause page: 'Runde abbrechen', the restart is there", its[6][1] == text(P.TXT_TP_ABORT) and its[5][0] == 1 and any(text(P.TXT_TP_P_HEAD, 1, F.time_text(a)) == t for _, t in its), repr(its))
    begin(g, lambda: pause_press(g, menu, 5))
    check("a restart: the broken try has taken its time", abs(kf(g, "km_tpbase") - (P.TP_LIMIT - a)) < 0.05 and P.TP_LIMIT - left(g) < P.TP_LIMIT - a + 0.6, "%.2f, base %.2f" % (left(g), kf(g, "km_tpbase")))
    base = kf(g, "km_tpbase")
    run = drive(g, 0.0)
    a = left(g)
    check("the finish: base and this run", abs(P.TP_LIMIT - a - base - run) < 0.03, "%.3f %.3f %.3f" % (a, base, run))
    its = [t for _, t in PL.items(g, g.overlay())]
    check("the result list says the time left", text(P.TXT_TP_R_LEFT) % F.time_text(a) in its, repr(its))
    time.sleep(2.5)
    check("the result pages take no time", left(g) == a)
    begin(g, lambda: g.select(0))
    check("another try: the clock goes on", abs(kf(g, "km_tpbase") - base - run) < 0.03, "%.3f" % kf(g, "km_tpbase"))
    # the time is up in the middle of a try: it may be finished, it counts, no other one
    best = kf(g, "km_tptime", 0)
    set_time(g, 0, best + 60)
    g.write(fld("km_tpbase"), struct.pack("<f", P.TP_LIMIT - 1.0 - kf(g, "km_tpcur")))
    time.sleep(1.6)
    check("the time is up, the race goes on", left(g) < 0 and km(g, "km_tprun") == 1)
    shot(g, "clock_last")
    run = drive(g, 0.0, to_list=False)
    check("the running try counts", abs(kf(g, "km_tptime", 0) - run) < 1e-4)
    shot(g, "clock_up_overlay")
    its = PL.items(g, g.overlay())
    print("the overlay's items", its)
    g.select(0)
    time.sleep(0.8)
    shot(g, "clock_up_list")
    its = PL.items(g, g.overlay())
    check("no other try: 'Rennen wiederholen' is gone, 'Fertig' selected", its[0][0] == 0 and C.untag(its[0][1]).strip() == "" and i32(g, H_SEL(g)) == 2 and its[2][1] == text(P.TXT_TP_END)
          and text(P.TXT_TP_R_OVER) in [t for _, t in its], repr((i32(g, H_SEL(g)), its)))
    n0, t0 = g.init_count(), kf(g, "km_tpbase")
    g.write(H_SEL(g), struct.pack("<i", 0))
    time.sleep(0.2)
    check("item 0 cannot be selected", i32(g, H_SEL(g)) == 2 and (g.init_count(), kf(g, "km_tpbase")) == (n0, t0))
    out_of_race(g)
    check("player 2 has the whole time", km(g, "km_tpphase") == P.TP_SECOND and left(g) == P.TP_LIMIT)
    # the time is up exactly between two tries
    start(g)
    g.write(fld("km_tpbase"), struct.pack("<f", P.TP_LIMIT - 60))
    drive(g, 0.0)
    g.write(fld("km_tpbase"), struct.pack("<f", P.TP_LIMIT - kf(g, "km_tpcur")))
    check("not a hundredth left", left(g) <= 1e-4)
    out_of_race(g)
    # the hundredths, as the menu writes them and as the points are given
    bad = []
    for n in range(400):
        t = [0.0, 0.29, 1.15, 59.99, 89.999][n] if n < 5 else (n * 7919 % 9000) / 100 + (n % 7) * 0.0017
        bits = struct.unpack("<i", struct.pack("<f", t))[0]
        g.write(0x00884FA0, b"\0" * 0x1C)
        TB.slot(g, P.TIME_TEXT, 0, 0x00884FA0, bits)
        s = g.read(0x00884FA4, 8).decode("ascii")
        if int(s[:2]) * 6000 + int(s[3:5]) * 100 + int(s[6:]) != model.two_player_cents(t):
            bad.append((t, s, model.two_player_cents(t)))
    check("TIME_TEXT and two_player_cents: 400 times", not bad, repr(bad[:4]))


def ends(g):
    fresh(g, (1, 1), 1)
    seed = g.u32(P.CH_SEED0)
    start(g)
    drive(g, 0.0)
    begin(g, lambda: g.select(0))                      # a valid time is there, the second try is left on the road
    time.sleep(1.0)
    pause_leave(g, pause(g)[0])
    check("broken off in player 2's turn: no point, player 2 starts again, a new stretch", (points(g), starter(g), km(g, "km_tpphase")) == ((1, 1), 1, P.TP_FIRST) and g.u32(P.CH_SEED0) != seed
          and km(g, "km_tptime", 0) == km(g, "km_tptime", 1) == 0)
    check("... the page says so", said(g)[3] == says(P.TXT_TP_BROKEN), repr(raw(g)[3]))
    type_seed(g, STRAIGHT)
    turn_of(g, 0.0)
    start(g)
    time.sleep(1.0)
    pause_leave(g, pause(g)[0])
    check("broken off in the second turn: the same", (points(g), starter(g), km(g, "km_tpphase")) == ((1, 1), 1, P.TP_FIRST), repr((points(g), starter(g))))
    type_seed(g, STRAIGHT)
    turn_of(g, 0.0)
    t = kf(g, "km_tptime", 1)
    press(g, TAB - 1, wait=0.6)
    open_tab(g)
    check("the tab left and opened: the open round is there", (km(g, "km_tpphase"), kf(g, "km_tptime", 1), g.u32(P.CH_SEED0), turn(g)) == (P.TP_SECOND, t, STRAIGHT, 0))
    press(g, MID, wait=0.6)
    check("'Runde abbrechen': no point, player 2 starts again", (points(g), starter(g), km(g, "km_tpphase")) == ((1, 1), 1, P.TP_FIRST) and said(g)[3] == says(P.TXT_TP_BROKEN))
    press(g, MID, wait=0.6)
    check("'Neue Strecke': another seed, the line is gone", km(g, "km_tpphase") == P.TP_FIRST and said(g)[3] != says(P.TXT_TP_BROKEN) and C.sel(g) == MID)


def keys(g):
    fresh(g)
    go = lambda *names: [TB.key(g, n) for n in names] and C.sel(g)
    for phase in range(3):
        g.write(fld("km_tpphase"), struct.pack("<i", phase))
        g.write(fld("km_tpwin"), struct.pack("<i", 0))
        press(g, TAB - 1, wait=0.6)
        open_tab(g)
        shot(g, "keys_%d" % phase)
        below = [OFFER0, DRIVER, NEXT][phase]
        check("phase %d: down from the tab" % phase, go("down") == below, "%d" % C.sel(g))
        if phase == P.TP_FIRST:
            check("... right and left take an offer", go("right") == OFFER0 + 1 and i32(g, P.CH_PRESET) == km(g, "km_tppreset") == model.challenge_offers(STRAIGHT)[1] and go("left") == OFFER0)
            check("... down: the driver, the button; up again", (go("down"), go("down"), go("up"), go("up"), go("up")) == (DRIVER, NEXT, DRIVER, OFFER0, TAB))
            press(g, OFFER0, wait=0.3)
            check("... Enter on the offer chosen", C.sel(g) in (OFFER0, DRIVER), "%d" % C.sel(g))
        elif phase == P.TP_SECOND:
            check("... down, up, up", (go("down"), go("up"), go("up")) == (NEXT, DRIVER, TAB))
        else:
            check("... up", go("up") == TAB)
        g.write(g.menu + 0x148, struct.pack("<i", TAB))         # (Enter on the offer went on to the driver)
        time.sleep(0.12)
        check("... up from the tab: 'Zurück'; down from it: the tab", (go("up"), go("down")) == (BACK, TAB), "%d" % C.sel(g))
        g.write(g.menu + 0x148, struct.pack("<i", NEXT))
        time.sleep(0.1)
        row = [k for k in (SEED, MID, NEXT) if raw(g)[k][0] == 1]
        got = [go("right") for _ in row]
        check("... right along the row of buttons, round", len(row) == 1 or got == row[:-1] + [NEXT] or got[-1] == NEXT, repr((row, got)))
        if raw(g)[RESET][0] == 1:
            g.write(g.menu + 0x148, struct.pack("<i", BACK))
            time.sleep(0.1)
            check("... from 'Zurück' right to 'Punkte zurücksetzen' and back", (go("right"), go("left")) == (RESET, BACK), "%d" % C.sel(g))
            g.write(g.menu + 0x148, struct.pack("<i", RESET))
            time.sleep(0.1)
            check("... up from it: 'Weiter'", go("up") == NEXT, "%d" % C.sel(g))
        for bit, to in ((1 << 9, P.CH_TAB_LEVEL), (1 << 8, P.CH_TAB_LIST)):
            for item in (SEED, MID, NEXT, BACK, RESET, DRIVER):
                if raw(g)[item][0] == 0:
                    continue
                open_tab(g)
                g.write(g.menu + 0x148, struct.pack("<i", item))
                time.sleep(0.12)
                TB.tap(g, bit)
                time.sleep(0.4)
                check("phase %d: %s from item %d: tab %d" % (phase, "E" if bit == 512 else "Q", item, to), TB.where(g)[2] == to, repr(TB.where(g)))
                TB.tap(g, bit ^ 0x300)
                time.sleep(0.4)
                check("... and back", TB.where(g)[2] == P.CH_TAB_TWO and raw(g)[C.sel(g)][0] in (1, 3), repr(TB.where(g)))
            open_tab(g)
    g.write(fld("km_tpphase"), struct.pack("<i", 0))
    press(g, TAB - 1, wait=0.6)
    open_tab(g)
    seen = set()
    for _ in range(8):                                    # R: another driver, another offer; Entf: the first offer, the own driver
        g.write(g.menu + 0x148, struct.pack("<i", DRIVER))
        time.sleep(0.1)
        TB.tap(g, 1 << min(P.HOT_KEYS))
        seen.add(g.u32(g.gp + 0x58))
    check("R on the driver: others", len(seen) > 2, repr(seen))
    own_pick = g.read(g.gp + P.CH_PICK, 8)
    check("the player's own choice stays", own_pick == struct.pack("<2I", *PICK), own_pick.hex())
    press(g, SEED, wait=0.5)
    press(g, 0, key=0, wait=0.5)
    check("the seed page left: 'Seed eingeben' of this tab", (g.menu_state(), C.sel(g)) == (P.PAGE_TP, SEED))
    press(g, BACK, wait=0.5)
    check("'Zurück': page 4, no challenge, the tab's state is off", (g.menu_state(), i32(g, P.CH_ACTIVE), km(g, "km_tp"), km(g, "km_tpoff")) == (P.PAGE_MODE, 0, 0, 0))


PICK = (P.CH_PICK_MAGIC << 16 | 4 << 8 | 7, 0)


def reset(g):
    fresh(g, (4, 7), 1)
    press(g, RESET, wait=0.5)
    its = raw(g)
    check("the question, 'Abbrechen' selected", g.menu_state() == P.PAGE_CONF and C.sel(g) == P.CONF_ITEM_NO and says(P.TXT_TP_CONF_INFO) in said(g), repr(its))
    press(g, P.CONF_ITEM_NO, wait=0.5)
    check("'Abbrechen': nothing changed", (g.menu_state(), points(g), starter(g), C.sel(g)) == (P.PAGE_TP, (4, 7), 1, RESET))
    press(g, RESET, wait=0.5)
    press(g, P.CONF_ITEM_NO, key=0, wait=0.5)
    check("back: nothing changed", (g.menu_state(), points(g), starter(g), C.sel(g)) == (P.PAGE_TP, (4, 7), 1, RESET))
    press(g, RESET, wait=0.5)
    press(g, P.CONF_ITEM_YES, wait=0.5)
    check("'Ja': 0 : 0, player 1 starts", (g.menu_state(), points(g), starter(g), C.sel(g), turn(g)) == (P.PAGE_TP, (0, 0), 0, RESET, 0) and said(g)[0] == says(P.TXT_TP_POINTS, 0, 0)
          and said(g)[1] == says(P.TXT_TP_STARTS, 1), repr(raw(g)[:2]))
    turn_of(g, 0.0)
    check("no reset between the two turns", raw(g)[RESET][0] == 0)


def close(g):
    """Closes the game as the player does (WM_CLOSE to its own window), so it writes settings.dat."""
    import startclose_time as SC
    pid = int(open(os.path.join(T.GAME, "game.pid")).read())
    for h in SC.windows_of(pid):
        SC.u32.PostMessageW(h, SC.WM_CLOSE, 0, 0)
    t0 = time.time()
    while H.alive() and time.time() - t0 < 30:
        time.sleep(0.2)
    check("the game closes", not H.alive())
    time.sleep(1.0)


def save(g):
    fresh(g, (5, 3))
    turn_of(g, 0.0, 6)
    turn_of(g, 0.8, 1)
    pts = points(g)
    press(g, NEXT, wait=0.5)
    type_seed(g, STRAIGHT)
    turn_of(g, 0.0)
    press(g, BACK, wait=0.5)
    close(g)
    data = open(os.path.join(T.GAME, "settings.dat"), "rb").read()
    check("settings.dat: the points, who starts", struct.unpack_from("<4I", data, P.TP_SAVE - 4) == (P.TP_MAGIC, *pts, 1), repr(struct.unpack_from("<4I", data, P.TP_SAVE - 4)))
    g = G.Game(C.MOUSE_EXE)
    try:
        open_tab(g)
        check("after a restart of the game: the points, the starter; the open round is gone", (points(g), starter(g), km(g, "km_tpphase"), turn(g)) == (pts, 1, P.TP_FIRST, 1), repr((points(g), starter(g))))
        check("... the driver of each player", (g.u32(g.gp + 0x58), g.u32(g.gp + P.TP_PICKS) >> 8 & 0xFF) == (1, 6))
    finally:
        g.kill()
        time.sleep(1.0)
    # an old save without the data, and one with rubbish there
    path = os.path.join(T.GAME, "settings.dat")
    for name, junk in (("an old save", b"\0" * 24), ("rubbish behind the marker", struct.pack("<6I", P.TP_MAGIC, 2, 3, 7, 0xFFFFFFFF, 0x12345678)), ("rubbish", b"\xEE" * 24)):
        new = bytearray(data)
        new[P.TP_SAVE - 4:P.TP_SAVE + 20] = junk
        open(path, "wb").write(new)
        g = G.Game(C.MOUSE_EXE)
        try:
            own_char = g.u32(g.gp + 0x58)
            open_tab(g)
            want = ((2, 3), 1) if "behind" in name else ((0, 0), 0)
            check("%s: %r, both with the player's own driver" % (name, want), (points(g), starter(g), g.u32(g.gp + 0x58)) == (*want, own_char), repr((points(g), starter(g), g.u32(g.gp + 0x58))))
        finally:
            g.kill()
            time.sleep(1.0)


def others(g):
    TB.to_tab(g, P.CH_TAB_LEVEL)
    mine = settings(g)
    TB.to_tab(g, P.CH_TAB_LEVEL)
    before, was = files(), own(g)
    fresh(g)
    turn_of(g, 0.0, 2)
    turn_of(g, 0.6, 5)
    press(g, NEXT, wait=0.5)
    type_seed(g, STRAIGHT)
    start(g)
    pause_leave(g, pause(g)[0])
    TB.to_tab(g, P.CH_TAB_LEVEL)
    now, then = own(g), settings(g)
    check("the player's own settings are back", then[0] == mine[0], "%r, before %r" % (then[0], mine[0]))
    check("... and all else in front of the arrays of a race", all(x == y or k == 0x50 // 4 for k, (x, y) in enumerate(zip(mine[1], then[1]))),       # +50h: the track of the last race, after a level too
          repr([(hex(4 * k), x, y) for k, (x, y) in enumerate(zip(mine[1], then[1])) if x != y]))
    diff = {k: (was["stats"][k], v) for k, v in now["stats"].items() if v != was["stats"][k]}
    print("   the stats that changed:", {k: v for k, v in diff.items()})
    check("the lists and all phantoms are the same, byte for byte", files() == before, repr({k for k in set(files().items()) ^ set(before.items())}))
    check("daily best time, own choice, highscores, phantom table", all(now[k] == was[k] for k in ("daily", "pick", "highscores", "phantoms")), repr([k for k in now if k != "stats" and now[k] != was[k]]))
    check("only the numbers of driving changed", set(diff) <= {"races", "time", "dist", "top", "top_track", "crashes", "used", "hits", "hit", "a_top", "a_dist", "a_time"}, repr(diff))
    # the other tabs behind it: a level and a random challenge have their medals and keep their time
    for tab in (P.CH_TAB_LEVEL, P.CH_TAB_RANDOM, P.CH_TAB_DAILY, P.CH_TAB_LIST):
        TB.to_tab(g, tab)
        check("tab %d behind it: no state of two players, medals, the own driver" % tab, km(g, "km_tp") == km(g, "km_tpoff") == 0 and g.u32(P.CH_MEDALS) != 0, "%r" % f32(g, P.CH_MEDALS))
    TB.to_tab(g, P.CH_TAB_LEVEL)
    F.put_pick(g, 7, 4)
    press(g, TB.first(g) + TB.NEXT, wait=0.2)
    T.wait_racing(g)
    g.write(P.CH_LEN, struct.pack("<f", 0.012))
    run = drive(g, 0.0)
    its = [t for _, t in PL.items(g, g.overlay())]
    check("a level: 'Speichern' and 'Herausforderungen' as before", F.TEXT[P.TXT_CH_RETURN] == its[2] and its[1] in (F.TEXT[P.TXT_CH_SAVE], F.TEXT[P.TXT_CH_SAVED]), repr(its))
    n0 = g.init_count()
    g.select(2)
    g.wait_menu(n0)
    time.sleep(0.8)
    check("... back on the tab Level, the time is in its file", g.menu_state() == P.PAGE_LV and os.path.exists(os.path.join(T.GAME, P.STR_LV_FILE)), "%.2f" % run)


def mouse(g):
    fresh(g, (2, 1))
    move, off, tab_spot, click = TB.mouse_tools(g)

    def spot(k):
        x, y = C.item_x(g, k), raw(g)[k][1]
        return (400 + x) * 0.86, (y + (23 if k in (SEED, MID, NEXT, BACK) else 12)) * 0.88
    for name, item, seen in (("an offer", OFFER0 + 2, lambda: i32(g, P.CH_PRESET) == km(g, "km_tppreset") == model.challenge_offers(g.u32(P.CH_SEED0))[2]),
                             ("'Seed eingeben'", SEED, lambda: g.menu_state() == P.PAGE_NAME), ("'Neue Strecke'", MID, lambda: g.u32(P.CH_SEED0) != STRAIGHT),
                             ("'Punkte zurücksetzen'", RESET, lambda: g.menu_state() == P.PAGE_CONF), ("'Zurück'", BACK, lambda: g.menu_state() == P.PAGE_MODE)):
        off()
        open_tab(g)
        move(*spot(item))
        time.sleep(0.2)
        got = [C.sel(g) for _ in range(40) if not time.sleep(0.005)]
        click()
        check("the mouse on %s, a click" % name, item in got and seen(), "%r page %02X" % (set(got), g.menu_state()))
    off()
    open_tab(g)
    for k in range(P.CH_TABS):
        at = tab_spot(k)
        check("the mouse finds tab %d" % k, at is not None, repr(at))
    g.write(fld("km_tpphase"), struct.pack("<i", 2))
    press(g, TAB - 1, wait=0.6)
    open_tab(g)
    for item in (0, 1, 2, 3, SEED, MID, DRIVER, P.TP_ITEM_SEED, OFFER0):
        move(*spot(item))
        time.sleep(0.1)
        got = {C.sel(g) for _ in range(20) if not time.sleep(0.005)}
        check("the result: item %d is no button" % item, item not in got, repr(got))
    off()


PARTS = {"look": look, "keys": keys, "round": rounds, "clock": clock, "ends": ends, "save": save, "reset": reset, "others": others, "mouse": mouse}


def main():
    build, OUT[0] = sys.argv[1], sys.argv[2]
    os.makedirs(OUT[0], exist_ok=True)
    F.use_words(build)
    exe, words = os.path.join(build, "MHK2-XXL.exe"), sys.argv[3:]
    if "--prepared" in words:
        words.remove("--prepared")
        if not os.path.exists(C.MOUSE_EXE) or os.path.getmtime(C.MOUSE_EXE) < os.path.getmtime(exe):
            raise SystemExit("the test build in %s is missing or older than the build: run 'prep' first" % os.path.basename(T.GAME))
    else:
        subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"), exe, C.MOUSE_EXE, "60", "--mouse"],
                       check=True, stdout=subprocess.DEVNULL)
    print("game folder:", os.path.basename(T.GAME))
    if words == ["prep"]:
        return
    csv = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(csv, csv + ".bak_two")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), csv)
    try:
        for part in words or PARTS:
            print("== " + part)
            T.restore(tour=True)
            with open(os.path.join(T.GAME, P.STR_CHL_FILE), "wb") as f:
                for e in D.SAVED:
                    f.write(D.entry(*e))
            g = G.Game(C.MOUSE_EXE)
            try:
                g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
                g.write(g.gp + P.CH_PICK, struct.pack("<2I", *PICK))
                PARTS[part](g)
            except (Exception, SystemExit) as err:
                traceback.print_exc()
                check("%s: runs to its end" % part, False, "%s: %s" % (type(err).__name__, err))
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        shutil.copyfile(csv + ".bak_two", csv)
        os.remove(csv + ".bak_two")
        T.restore()
        for f in os.listdir(T.PH):
            if f.startswith(("daily-", "chal-", "two-", "level-")):
                os.remove(os.path.join(T.PH, f))
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + "; ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
