"""The challenge of two players (Rennmodus: "2 Spieler", Herausforderung; 1.14, issue #45) in a sandbox game: two players, one after the other. No keyboard, focus or mouse.
usage: challenge_two.py <build dir> <out dir> [--prepared] [prep] [mode] [look] [keys] [round] [clock] [finish] [done] [rule] [ends] [give] [killed1] [killed2] [save] [reset] [others] [mouse] [levels] [traprow] [settings] [old] [intro] [series] [hud] [between] [ask]     (German or English build)

mode    the tabs "1 Spieler" | "2 Spieler" on Rennmodus: keys, Q / E and mouse, the items of both, the game's own two, the way back.
look    pictures of the page in every phase, the question, the race, the result pages, the pause page.
keys    the way of the keys over the page in each phase; Q / E do nothing; R / Entf; a typed seed.
round   whole rounds: who starts, the same stretch and preset for both, each one's driver, player 1's phantom with player 1's driver for
        player 2; who wins: both times, the same time, one missing, both missing; the points and the next starter against two_player_round().
tie     a tie leaves the points as they are, also after the game was killed or closed and started again.
done    "Fertig" beside the grey "Rennen wiederholen" behind the finish line when the time is up there.
clock   the time runs from the first green light on: race, finish, result pages (shown there), restart, next countdown; not in the pause;
        the time up in a try, on the result list, in a countdown; TIME_TEXT and tp_cents against two_player_cents().
finish  applause or boo at the finish against two_player_finish(), the sound read from the game; the button behind the finish line: "Rennen wiederholen" by
        Enter and a click, "Fertig" when the time is up; the round ends with player 2's first faster try.
rule    that rule called in the game with times around the one to beat.
ends    the tab left and opened between the turns; "Neue Strecke".
give    giving up, from the pause page and by "Aufgeben": the turn is over, the time so far counts, for both players, with and without a time.
killed1, killed2   the game killed in the first or second turn, on the pages, and closed in a turn: the round goes on or is decided, its points come once.
save    the points, the starter and the open round after the game was closed and started again; an old save.
reset   "Punkte zurücksetzen": no, yes.
others  what a round may not change: the player's own best times, phantoms, lists, choice, challenge counters; the other tabs behind it.
levels  the random level of a round, a typed seed, the offers with each chance of a Mix, all presets.
traprow the row "Fallen": keys, R, Entf, the next rounds, the game closed.
settings  the block of the two players' settings: apart from those of Zufall, blocks that cannot be, an open round, the game closed.
old     files of an open round from builds before the levels.
between the result pages between the tries: whose turn or lost, the time left, the times, the line below them; won and lost behind the finish line, with pictures.
ask     three offers: a new round begins without one chosen, "Weiter" leads to them; keys, R, the page left and opened, "Regeln".
intro   the name and the preset at the start of a challenge, every tab, one player and two.
fade    both fade with the GO, one player and two; a pause during it. (series: pictures of the whole countdown)
hud     pictures of the race's display: both turns with and without the times, a tie, a win, the countdown; --res WxH: another window.
mouse   the buttons and the offers with the test build's simulated mouse.

Up to three at once: each process claims its own game folder (game, game2, game3; MHK2_GAME picks one) and prepares the test build there.
prep      only prepares the test build in this process's folder.
--prepared  takes the test build that is there; refused when it is older than the build.
A part that dies counts as failed, the ones behind it still run, each in a new game.
"""
import ctypes
import hashlib
import os
import re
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
import gametexts
import ghostlib as G
import ghosttest as T
import harness as H
import pause_look as PL
import prep_fps as PF
from mhk2patch import model

P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
MODE, CHANCE, TRAPS, RESET, R_BACK = P.TR_ITEM_MODE, P.TR_ITEM_CHANCE, P.TR_ITEM_TRAPS, P.TR_ITEM_RESET, P.TR_ITEM_BACK      # of the page "Regeln"
SEED, MID, NEXT, BACK, DRIVER, RULES, OFFER0 = (P.CHL_ITEM_SEED, P.CHL_ITEM_DELETE, P.CHL_ITEM_NEXT, P.CHL_ITEM_BACK, P.CHL_ITEM_DRIVER, P.TP_ITEM_RULES,
                                               P.TP_ITEM_OFFER0)
STRAIGHT = 341720                          # a stretch that begins on a straight: the test does not steer
EAR, RULE, HEARD = 0x00593F40, 0x00593F60, 0x00884FD8        # listen(): zero bytes behind the test build's stub, and of the data
SELECT, STUB = 0x00414BC0, 0x00593A40      # the pause page's "menu select"; the test build's stub (combos_restart.py)
LAB, OUT = {}, [""]
ROUND = os.path.join(T.GAME, P.STR_TPR_FILE)


def fld(name, k=0):
    if name not in LAB:
        LAB[name] = C.km_field(name, C.MOUSE_EXE)
    return LAB[name] + 4 * k


def km(g, name, k=0):
    return i32(g, fld(name, k))


def kf(g, name, k=0):
    return f32(g, fld(name, k))


RACE_COUNT = 0x13C                 # of the race state (float): 10.0 before the countdown, which goes from 4.0 to 0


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
    F.open_two(g)
    if g.menu_state() != P.PAGE_TP:
        raise SystemExit("FAIL: page %02X instead of the page of two" % g.menu_state())


def rules(g):
    """From the page of two to "Regeln", by its button."""
    if g.menu_state() != P.PAGE_TR:
        press(g, RULES, wait=0.4)
    if g.menu_state() != P.PAGE_TR:
        raise SystemExit("FAIL: page %02X instead of 'Regeln'" % g.menu_state())


def home(g):
    """... and back: its button is selected."""
    press(g, R_BACK, wait=0.4)
    check("'Zurück' of 'Regeln': the button on the page of two", (g.menu_state(), C.sel(g)) == (P.PAGE_TP, RULES), "%02X %d" % (g.menu_state(), C.sel(g)))


def sums(g):
    """The line about the rules on the page of two fits the settings."""
    offer, chance, _ = F.get_set(g)
    want = says(P.TXT_TP_SUM + 2 * offer + km(g, "km_trapon"), *((chance * P.CH_CHANCE_STEP,) if offer else ()))
    check("the line about the rules: '%s'" % want, want in said(g), repr(said(g)))


def offers(g):
    """The three offers of the round."""
    return list(g.read(fld("km_tpoffers"), 3))


def fresh(g, points_=(0, 0), start=0, offer=True, chance=P.CH_CHANCE_DEFAULT, chosen=True):
    """The tab with a new round: these points, this starter, a stretch with a straight start, three offers, the first one chosen (or all presets)."""
    F.put_set(g, offer, chance)
    if g.menu_state() == P.PAGE_TP:
        press(g, BACK, wait=0.5)
    g.write(g.gp + P.TP_SAVE, struct.pack("<4I", P.TP_MAGIC, *points_, start))
    for k in range(2):
        g.write(g.gp + P.TP_PICKS + 4 * k, struct.pack("<I", 0))
    g.write(fld("km_tpseed"), struct.pack("<I", 0))
    if os.path.exists(ROUND):
        os.remove(ROUND)
    open_tab(g)
    type_seed(g, STRAIGHT)
    if chosen:
        choose(g)


def type_seed(g, seed):
    press(g, SEED, wait=0.5)
    s = bytearray(g.read(g.menu + 0x17C, 0x1C))
    data = b"%d" % seed
    s[4:5 + len(data)] = data + b"\0"                          # (behind a race old bytes lie there)
    struct.pack_into("<II", s, 0x14, len(data), 15)
    g.write(g.menu + 0x17C, bytes(s))
    g.write(g.menu + 0x174, struct.pack("<i", len(data)))
    press(g, 0, wait=0.5)
    check("a typed seed: back on the tab with it, 'Weiter' or the first offer selected", (g.menu_state(), g.u32(P.CH_SEED0), C.sel(g), km(g, "km_tpphase")) == (P.PAGE_TP, seed, OFFER0 if asking(g) else NEXT, P.TP_FIRST),
          "%02X %d %d" % (g.menu_state(), g.u32(P.CH_SEED0), C.sel(g)))


def asking(g):
    """Three offers, and the first player has not chosen one yet."""
    return km(g, "km_tp") == 1 and km(g, "km_tpphase") == P.TP_FIRST and F.get_set(g)[0] == 1 and km(g, "km_tpask") == 1


def choose(g, k=0):
    """... who does it now, if it is still to do."""
    if asking(g):
        press(g, OFFER0 + k, wait=0.4)
        check("offer %d is chosen" % (k + 1), not asking(g) and i32(g, P.CH_PRESET) == km(g, "km_tppreset") == offers(g)[k] and C.sel(g) == OFFER0 + k, "%d" % C.sel(g))


def driver(g, char):
    """The player whose turn it is takes this driver, by the keys."""
    for way in ("right",) * 7 + ("left",) * 7:                  # (the picker goes round)
        if g.u32(g.gp + 0x58) == char:
            return
        g.write(g.menu + 0x148, struct.pack("<i", DRIVER))
        TB.key(g, way)
    if g.u32(g.gp + 0x58) == char:
        return
    raise SystemExit("no driver %d" % char)


def throttle(g, v):
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, v))


def wait_go(g):
    t0 = time.time()
    while f32(g, g.u32(0x5E8520) + 0x20) <= 0.0 and time.time() - t0 < 60:
        time.sleep(0.02)


def start(g, length=0.012):
    """"Weiter": the race of this turn, until the green light."""
    choose(g)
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


def listen(g):
    """The test game notes the name of the sound that the finish starts (the push before 0x406D8A) in HEARD, zero before."""
    code = b"\x8B\x44\x24\x04\xA3" + struct.pack("<I", HEARD) + b"\xE9" + struct.pack("<i", P.SND_NAMES - (EAR + 14))
    if g.read(EAR, len(code)) != code:
        assert not any(g.read(EAR, 16)) and not g.u32(HEARD) and g.read(0x00406D8A, 5) == b"\xE8" + struct.pack("<i", P.SND_NAMES - 0x00406D8F)
        g.write(EAR, code)
        g.write(0x00406D8A, b"\xE8" + struct.pack("<i", EAR - 0x00406D8F))
    g.write(HEARD, struct.pack("<I", 0))


def heard(g):
    p = g.u32(HEARD)
    return g.read(p, 16).split(b"\0")[0].decode("ascii") if p else None


def cross(g, name=None):
    """Full throttle over the finish line: the time of the run. Applause or boo, by the car's state and by the sound the game starts."""
    second, who = bool(km(g, "km_tp")) and km(g, "km_tpphase") == P.TP_SECOND, turn(g)      # (one player: an open round of two stays as it is)
    own, other = kf(g, "km_tptime", who), kf(g, "km_tptime", 1 - who) if second else 0.0
    listen(g)
    throttle(g, 1.0)
    t0, state = time.time(), None
    while time.time() - t0 < 60 and state not in (3, 4):
        state = i32(g, g.car() + 0x2D0)
        time.sleep(0.005)
    throttle(g, 0.0)
    time.sleep(0.1)
    run = f32(g, g.gp + P.PHANTOM_RUN + 0x58)
    good, over = model.two_player_finish(run, own, other, second)
    check("finished (%.3f; own best %.3f, to beat %.3f): %s" % (run, own, other, "applause" if good else "boo"),
          (state, heard(g), km(g, "km_tpwon")) == ((3, "RACE_finish", over) if good else (4, "RACE_failure", 0)), repr((state, heard(g), km(g, "km_tpwon"))))
    return run


def drive(g, wait=0.0, to_list=True):
    """Waits, then full throttle to the end: the time of the run. Then the result list, or the page when the round is decided."""
    time.sleep(wait)
    n0 = g.init_count()
    run = cross(g)
    if km(g, "km_tpwon"):
        decided(g, n0)
        return run
    ok, _ = F.finish_state(g)
    check("the result pages", ok)
    if to_list:
        g.select(0)
        time.sleep(0.8)
    return run


def decided(g, n0):
    """Player 2 was faster: behind the finish line the game goes to the page with the result, past the result pages."""
    seen = set()
    while g.init_count() == n0 and len(seen) < 99:
        try:
            seen.add(phase_of(g))
        except OSError:
            pass
        time.sleep(0.02)
    check("... no result pages in between", 5 not in seen and 3 in seen, repr(seen))
    g.wait_menu(n0)
    time.sleep(0.8)
    check("... the page with the result, the faster player has won, 'Weiter' selected", (g.menu_state(), km(g, "km_tpphase"), km(g, "km_tpwin"), C.sel(g)) == (P.PAGE_TP, P.TP_RESULT, starter(g), NEXT),
          "%02X %d %d" % (g.menu_state(), km(g, "km_tpphase"), km(g, "km_tpwin")))


def set_time(g, player, t):
    """The best time of a player's turn as the test wants it."""
    g.write(fld("km_tptime", player), struct.pack("<f", t))


def out_of_race(g, item=2):
    if g.menu_state() == P.PAGE_TP and km(g, "km_tpphase") == P.TP_RESULT:      # (decided: there already)
        return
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
        if os.path.isfile(path) and name not in ("two-1.mhk2", "two-2.mhk2", "two-round.dat", "new-phantom.mhk2"):
            found[name] = hashlib.md5(open(path, "rb").read()).hexdigest()
    return found


def own(g):
    """What the save knows of the player's challenges and best times."""
    return {"daily": F.week_time(TB.today()), "pick": g.read(g.gp + P.CH_PICK, 8), "highscores": hashlib.md5(g.read(g.gp + 0x234, P.STATS - 0x234) + g.read(g.gp + P.STATS + 0xB4, 0x2BB0 - P.STATS - 0xB4)).hexdigest(),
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
        g.write(fld("km_tptaken"), struct.pack("<f", P.TP_LIMIT))
        time.sleep(0.2)
        menu, page, its = pause(g, name and name + "_pause_up")
        check("the time is up: the restart grey on the pause page, 'Fertig'", (page, *its[5], its[6][1]) == (0x0B, 0, text(P.TXT_GREY) % text(136), text(P.TXT_TP_END)), repr(its[4:7]))
        pause_leave(g, menu)
        run = 0.0
    else:
        run = drive(g, seconds, to_list=False)
        if km(g, "km_tpphase") == ph:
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
    sums(g)
    rules(g)
    shot(g, "1_rules")
    F.show(g, "rules")
    check("the rows and how long a turn is", [raw(g)[k][0] for k in range(7)] == [3, 3, 3, 1, 0, 0, 1] and says(P.TXT_TP_RULES) in said(g), repr(raw(g)))
    home(g)
    seed = g.u32(P.CH_SEED0)
    turn_of(g, 0.0, 2, "2_p1")
    shot(g, "3_second")
    F.show(g, "phase 2")
    sums(g)
    rules(g)
    shot(g, "3_rules")
    check("the second player: nothing to change, and why", [raw(g)[k][0] for k in range(7)] == [0] * 6 + [1] and says(P.TXT_TR_FIXED) in said(g) and C.sel(g) == R_BACK, repr(raw(g)))
    home(g)
    turn_of(g, 1.0, 5, "4_p2")
    shot(g, "5_result")
    F.show(g, "result")
    check("no list of values ends with a comma", not any(re.search(r", *$", t) for t in said(g)), repr(said(g)))
    rules(g)
    shot(g, "5_rules")
    check("the result: only the reset", [raw(g)[k][0] for k in range(7)] == [0, 0, 0, 1, 0, 0, 1], repr(raw(g)))
    press(g, RESET, wait=0.5)
    check("the question", g.menu_state() == P.PAGE_CONF)
    F.show(g, "question")
    shot(g, "6_question")
    press(g, P.CONF_ITEM_NO, wait=0.5)
    home(g)
    press(g, NEXT, wait=0.5)
    shot(g, "7_next")
    check("a new round: another seed, player 2 starts", g.u32(P.CH_SEED0) != seed and turn(g) == 1 and km(g, "km_tpphase") == P.TP_FIRST)
    turn_of(g, None, None, "8_none")
    shot(g, "8_none_second")
    start(g)
    menu, _, its = pause(g, "9_pause")
    print([C.untag(t) for _, t in its])
    pause_leave(g, menu)
    shot(g, "9_given_up")
    fresh(g)
    turn_of(g, 0.0)
    press(g, MID, wait=0.6)
    shot(g, "9_given_up_between")
    for n in (999, 0):
        fresh(g, (n, 0), offer=n == 0)
        sums(g)
        shot(g, "points_%d" % n)
        if n:
            rules(g)
            shot(g, "rules_all")
            check("all presets: the chance is a label", [raw(g)[k][0] for k in range(4)] == [3, 0, 3, 1], repr(raw(g)))
            home(g)


def rounds(g):
    # what the pages show against the memory, the draw, the phantom
    fresh(g)
    check("player 1 starts, no points", (turn(g), points(g)) == (0, (0, 0)) and says(P.TXT_TP_STARTS, 1) in said(g), repr(raw(g)[:4]))
    second = offers(g)[1]
    press(g, OFFER0 + 1, wait=0.5)
    check("the second offer taken", i32(g, P.CH_PRESET) == second == km(g, "km_tppreset"))
    turn_of(g, 0.8, 2)
    old = F.settings_of(g)
    check("player 2: the same seed and preset", (g.u32(P.CH_SEED0), i32(g, P.CH_PRESET), turn(g)) == (STRAIGHT, second, 1) and says(P.TXT_TP_NEXT, 2) in said(g), repr(said(g)[:4]))
    check("no offers and no seed to choose", all(typ == 0 for typ, _, _ in [raw(g)[SEED]] + raw(g)[OFFER0:TRAPS + 1]), repr(raw(g)[OFFER0:]))
    t1 = kf(g, "km_tptime", 0)
    driver(g, 5)
    check("... another driver, the same values", F.settings_of(g)["values"] == old["values"] and F.settings_of(g)["track"] == old["track"])
    start(g)
    check("player 2 sees a phantom, player 1's driver in it", phantom(g) == 2, repr(phantom(g)))
    check("... with player 1's time", abs(struct.unpack_from("<f", open(os.path.join(T.PH, "two-1.mhk2"), "rb").read(), 0x58)[0] - t1) < 1e-4 and abs(f32(g, P.CH_BEST) - t1) < 1e-5)
    t2 = drive(g, 1.8)                                    # (slower than player 1: the round goes on)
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
            set_time(g, who, 0.5)                         # (nobody beats that: the round goes on)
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
                    g.write(fld("km_tptaken"), struct.pack("<f", P.TP_LIMIT))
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
        green = P.CH_R_NEW_COLOR.split("%s")[0]
        check("... the winner's time green, no other one", [green in C.items(g, raw=True)[2 + k][2] for k in range(2)] == [win == k for k in range(2)], repr(C.items(g, raw=True)[2:4]))
        shot(g, "round_" + name.replace(" ", "_"))
    fresh(g, (P.TP_MAX, P.TP_MAX))
    turn_of(g, 0.0)
    turn_of(g, 0.5)
    check("the points stop at %d" % P.TP_MAX, points(g) == (P.TP_MAX, P.TP_MAX), repr(points(g)))


def tie(g):
    """A tie changes no points: at once, after the game was killed (the round is decided again) and after it was closed (settings.dat has it)."""
    fresh(g, (4, 3))
    close(g)                                              # (settings.dat has them)
    g = G.Game(C.MOUSE_EXE)
    open_tab(g)
    who = turn(g)
    turn_of(g, 1.0)
    start(g)
    set_time(g, who, 0.5)                                 # (nobody beats that: the round goes on)
    drive(g, 0.5)
    for k in (0, 1):
        set_time(g, k, 30.0)
    out_of_race(g)
    for name, stop in (("", None), (", the game killed", lambda: g.kill()), (", the game closed", lambda: close(g))):
        if stop:
            stop()
            time.sleep(1.0)
            g = G.Game(C.MOUSE_EXE)
            open_tab(g)
        shot(g, "tie" + name.replace(", the game ", "_"))
        said_tie = says(P.TXT_TP_TIE) in said(g)
        check("a tie%s: 4 : 3 as before, the other one starts" % name, points(g) == (4, 3) and (starter(g) == 1 - who), repr((points(g), starter(g), km(g, "km_tpwin"), km(g, "km_tpphase"))))
        check("... the page says so" if km(g, "km_tpphase") == P.TP_RESULT else "... a new round", said_tie == (km(g, "km_tpphase") == P.TP_RESULT), repr(said(g)[:4]))
    return g


def left(g):
    return P.TP_LIMIT - kf(g, "km_tptaken")


def phase_of(g):
    """The race state's phase (0 camera, 1 countdown, 2 race, 3 way out, 4 behind the finish, 5 result pages)."""
    return g.u32(g.u32(g.u32(0x5E851C) + 4) + P.RACE_PHASE)


def until(g, phase, t=30):
    t0 = time.time()
    while phase_of(g) != phase and time.time() - t0 < t:
        time.sleep(0.01)
    check("phase %d reached" % phase, phase_of(g) == phase, "%d" % phase_of(g))


def runs(g, what, seconds):
    a, t0 = left(g), time.time()
    time.sleep(seconds)
    b, t1 = left(g), time.time()
    check("%s: the time runs (%.2f s in %.2f s)" % (what, a - b, t1 - t0), abs((a - b) - (t1 - t0)) < 0.25)


def ms(t):
    return divmod(int(t + 0.99), 60)


def list_says_left(g, what):
    for _ in range(3):                                # (the text changes once a second)
        a = left(g)
        its = [t for _, t in PL.items(g, g.overlay())]
        if int(a + 0.99) == int(left(g) + 0.99):
            break
    check("%s: the time left on it" % what, any(text(P.TXT_TP_R_LEFT, *ms(max(0, a + d))) in its for d in (0, 0.05)), "%.2f %r" % (a, its))


def to_countdown(g):
    n0 = g.init_count()
    press(g, NEXT, wait=0.2)
    while g.init_count() == n0:
        time.sleep(0.05)
    check("the loading and the camera take nothing", P.TP_LIMIT - 0.1 < left(g) <= P.TP_LIMIT and phase_of(g) in (0, 1), "%.2f, phase %d" % (left(g), phase_of(g)))
    g.write(P.CH_LEN, struct.pack("<f", 0.012))
    until(g, 1)


def shown_time(t):
    return "%02d:%02d:%02d" % (t // 6000, t // 100 % 60, t % 100)


def result_page(g, what, run, line=None):
    """The result page of a turn: whose it is, the time left, the times from fast to slow, one line (or none)."""
    who, second, new = turn(g), km(g, "km_tpphase") == P.TP_SECOND, i32(g, P.CH_NEWBEST) == 1
    own = kf(g, "km_tptime", who)
    rows = [(says(P.TXT_CH_R_NAME + 2 - who), kf(g, "km_tptime", 1 - who))] * second + [(says(P.TXT_CH_R_NAME + 3), own)]         # (a tie: the other one first)
    rows = [(says(P.TXT_CH_R_NAME), run)] + sorted(rows, key=lambda r: r[1] or 1e9)
    for _ in range(3):                                # (the text changes once a second)
        a = left(g)
        its = F.overlay_texts(g)
        if int(a + 0.99) == int(left(g) + 0.99):
            break
    said_ = [C.untag(t) for t in its]
    other = kf(g, "km_tptime", 1 - who) if second else 0.0
    cents = model.two_player_cents
    want = [says(P.TXT_TP_R_LOST) if second and a <= 0 and cents(own) > cents(other) else says(P.TXT_TP_NEXT, who + 1), says(P.TXT_TP_R_LEFT, *ms(a)) if a > 0 else says(P.TXT_TP_R_OVER)]
    for name, t in rows:
        want += [name, shown_time(model.two_player_cents(t)) if t else "--:--:--"]
    want += [line] if line else []
    at = said_.index(want[0]) if want[0] in said_ else 0
    lines = {says(n) for n in (P.TXT_CH_R_NEW, P.TXT_TP_R_TIE, P.TXT_TP_R_TIE + 1)} | {t for t in said_ if t.startswith(says(P.TXT_CH_R_NEW)) or re.fullmatch(says(P.TXT_TP_R_LACK).replace("%d.%02d", r"[0-9.]+"), t)}
    check("the result page, %s: %s" % (what, " | ".join(want)), said_[at:at + len(want)] == want and (line or not lines & set(said_)), repr(said_))
    green = text(P.TXT_CH_R_TIME_NEW, shown_time(model.two_player_cents(own)))
    new = own < other if second else new                          # (the second player's is green only when it wins)
    check("... the best time is %s" % ("green" if new else "white"), (green in its) == new, repr(its))


def between(g):
    """The result pages between the tries, with pictures of each."""
    def both(name, run, line=None):
        result_page(g, name + ", the first one", run, line)
        shot(g, "between_%s_a" % name)
        g.select(0)
        time.sleep(0.8)
        result_page(g, name, run, line)
        shot(g, "between_" + name)
    def second_turn():
        fresh(g)
        start(g)
        drive(g, 0.0)
        out_of_race(g)
        start(g)
        set_time(g, 0, 0.5)
    fresh(g)
    start(g)
    both("new", drive(g, 0.0, to_list=False), says(P.TXT_CH_R_NEW))
    begin(g, lambda: g.select(0))
    both("slower", drive(g, 1.0, to_list=False))
    begin(g, lambda: g.select(0))
    run = drive(g, 1.0, to_list=False)
    g.write(fld("km_tptaken"), struct.pack("<f", P.TP_LIMIT))
    time.sleep(0.4)
    both("up", run)
    out_of_race(g)
    start(g)
    set_time(g, 0, 0.5)
    lack = lambda: says(P.TXT_TP_R_LACK, *divmod(model.two_player_cents(kf(g, "km_tptime", 1)) - model.two_player_cents(0.5), 100))
    run = drive(g, 0.0, to_list=False)
    both("second", run, lack())
    begin(g, lambda: g.select(0))
    run = drive(g, 1.0, to_list=False)
    both("second_slower", run, lack())
    # behind, and the time ends on the open page: lost
    begin(g, lambda: g.select(0))
    run = cross(g)
    shot(g, "between_behind_line")
    ok, _ = F.finish_state(g)
    check("the result pages, behind with time left", ok)
    both("behind", run, lack())
    g.write(fld("km_tptaken"), struct.pack("<f", P.TP_LIMIT))
    time.sleep(0.4)
    result_page(g, "lost, the time ends on the page", run, lack())
    shot(g, "between_lost_ends")
    out_of_race(g)
    second_turn()
    run = cross(g)
    g.write(fld("km_tptaken"), struct.pack("<f", P.TP_LIMIT))                 # ... and behind the finish line
    shot(g, "between_lost_line")
    ok, _ = F.finish_state(g)
    check("the result pages, lost", ok)
    both("lost", run, lack())
    out_of_race(g)
    second_turn()
    drive(g, 0.0)
    # the same time as the first player: a call to beat it, until the time ends on the open page
    begin(g, lambda: g.select(0))
    run = cross(g)
    set_time(g, 0, min(run, kf(g, "km_tptime", 1)))
    ok, _ = F.finish_state(g)
    check("the result pages of a tie", ok)
    both("tie", run, says(P.TXT_TP_R_TIE))
    g.write(fld("km_tptaken"), struct.pack("<f", P.TP_LIMIT))
    time.sleep(0.4)
    result_page(g, "tie, the time ends on the page", run, says(P.TXT_TP_R_TIE + 1))
    shot(g, "between_tie_ends")
    out_of_race(g)
    fresh(g)                                          # the last try ends with a tie
    start(g)
    drive(g, 0.0)
    out_of_race(g)
    start(g)
    set_time(g, 0, 1.0)
    run = cross(g)
    set_time(g, 0, run)
    g.write(fld("km_tptaken"), struct.pack("<f", P.TP_LIMIT))
    ok, _ = F.finish_state(g)
    check("the result pages of a tie, the time is up", ok)
    both("tie_up", run, says(P.TXT_TP_R_TIE + 1))
    out_of_race(g)
    fresh(g)                                          # the second player wins
    start(g)
    drive(g, 0.0)
    out_of_race(g)
    start(g)
    set_time(g, 0, 60.0)
    n0 = g.init_count()
    cross(g)
    shot(g, "between_won_line")
    decided(g, n0)


def ask(g):
    """Three offers: the first player has to choose one, in every new round."""
    hint = says(P.TXT_TP_ASK)
    on = text(P.TXT_CH_OFFER_ON).split("<color ")[1].split(">")[0]
    green = lambda: [k for k in range(3) if on in raw(g)[OFFER0 + k][2]]
    open_ = lambda what, sel=OFFER0: check("%s: no offer chosen, the page says so" % what, asking(g) and green() == [] and hint in said(g) and C.sel(g) == sel, "%d %r %d %r" % (asking(g), green(), C.sel(g), said(g)))
    def taken(what, k):
        check("%s: offer %d chosen, its values are there" % (what, k + 1), not asking(g) and green() == [k] and hint not in said(g) and i32(g, P.CH_PRESET) == km(g, "km_tppreset") == offers(g)[k] and C.sel(g) == OFFER0 + k, "%r %d %r" % (green(), C.sel(g), said(g)))
    def go(way):
        TB.key(g, way)
        time.sleep(0.2)
        return C.sel(g)
    fresh(g, chosen=False)
    open_("a new round")
    shot(g, "ask_open")
    n0 = g.init_count()
    press(g, NEXT, wait=1.0)
    check("'Weiter' leads to the offers, no race", g.menu_state() == P.PAGE_TP and g.init_count() == n0 and km(g, "km_tpphase") == P.TP_FIRST)
    open_("... then")
    check("right and left only move", [go("right"), go("right"), go("right"), go("left")] == [OFFER0 + 1, OFFER0 + 2, OFFER0, OFFER0 + 2] and asking(g) and green() == [], "%d" % C.sel(g))
    shot(g, "ask_third")
    press(g, OFFER0 + 2, wait=0.4)
    taken("Enter on the third", 2)
    shot(g, "ask_taken")
    check("... now left takes the next one", go("left") == OFFER0 + 1 and green() == [1])
    press(g, NEXT, wait=0.2)
    t0 = time.time()
    while g.init_count() == n0 and time.time() - t0 < 60:
        time.sleep(0.2)
    check("'Weiter' starts the race", g.init_count() > n0)
    wait_go(g)
    pause_leave(g, pause(g)[0])
    check("the second player: nothing to choose, 'Weiter' or the driver", km(g, "km_tpphase") == P.TP_SECOND and not asking(g) and hint not in said(g))
    press(g, MID, wait=0.5)                                                  # "Aufgeben"
    press(g, NEXT, wait=0.5)
    open_("'Weiter' after the result")
    shot(g, "ask_next")
    press(g, OFFER0, wait=0.4)
    taken("the first one is a choice too", 0)
    press(g, MID, wait=0.5)
    open_("'Neue Strecke'", MID)
    g.write(g.menu + 0x148, struct.pack("<i", OFFER0 + 1))
    time.sleep(0.2)
    TB.tap(g, 1 << min(P.HOT_KEYS))                                          # R: one at random
    check("R is a choice too", not asking(g) and len(green()) == 1 and C.sel(g) == OFFER0 + green()[0], "%r %d" % (green(), C.sel(g)))
    press(g, MID, wait=0.5)
    press(g, BACK, wait=0.5)
    open_tab(g)
    open_("the page left and opened")
    press(g, OFFER0 + 1, wait=0.4)
    press(g, BACK, wait=0.5)
    open_tab(g)
    check("chosen, the page left and opened: still chosen", not asking(g) and green() == [1])
    rules(g)
    g.write(g.menu + 0x148, struct.pack("<i", MODE))
    go("right")
    home(g)
    check("all presets: nothing to choose", not asking(g) and raw(g)[OFFER0][0] == 3 and hint not in said(g))
    rules(g)
    g.write(g.menu + 0x148, struct.pack("<i", MODE))
    go("right")
    home(g)
    open_("three offers again", RULES)
    move, off, _, click = TB.mouse_tools(g)                                  # the mouse: "Weiter", then an offer
    def click_on(k, dy):
        move((400 + C.item_x(g, k)) * 0.86, (raw(g)[k][1] + dy) * 0.88)
        time.sleep(0.3)
        n0 = g.init_count()
        click()
        time.sleep(0.5)
        return g.init_count() == n0 and g.menu_state() == P.PAGE_TP
    check("a click on 'Weiter' starts no race", click_on(NEXT, 23) and asking(g) and green() == [])
    click_on(OFFER0 + 1, 12)
    taken("a click on the second", 1)
    off()
    open_tab(g)
    press(g, MID, wait=0.5)
    open_("before the game is closed", MID)
    close(g)
    g = G.Game(C.MOUSE_EXE)
    open_tab(g)
    check("the game started again: no offer chosen", asking(g) and green() == [] and hint in said(g) and km(g, "km_tpphase") == P.TP_FIRST, "%d %r" % (asking(g), green()))
    press(g, OFFER0 + 2, wait=0.4)
    taken("... the third", 2)
    return g


def clock(g):
    fresh(g)
    to_countdown(g)
    time.sleep(1.0)
    shot(g, "clock_countdown")
    check("the first countdown takes nothing", phase_of(g) == 1 and km(g, "km_tptaken") == 0, "%d %.2f" % (phase_of(g), left(g)))
    wait_go(g)
    check("the green light: the clock starts", 0 < kf(g, "km_tptaken") < 0.3, "%.2f" % kf(g, "km_tptaken"))
    runs(g, "the race", 3.0)
    menu, _, its = pause(g)
    a = left(g)
    time.sleep(3.0)
    check("the pause takes no time", left(g) == a, "%.2f %.2f" % (a, left(g)))
    check("the pause page: 'Fertig', the restart is there", its[6][1] == text(P.TXT_TP_END) and its[5][0] == 1 and PL.gap_at(g, menu) == 2 and PL.lines(g, menu)[2:] == [C.untag(text(P.TXT_TP_P_HEAD, 1, *ms(a)).split("<br>")[-1])], repr(its))
    begin(g, lambda: pause_press(g, menu, 5))
    check("a restart: the clock went on", P.TP_LIMIT / 2 < left(g) < a - 1.0, "%.2f after %.2f" % (left(g), a))
    throttle(g, 1.0)
    until(g, 4, 60)
    throttle(g, 0.0)
    run = f32(g, g.gp + P.PHANTOM_RUN + 0x58)
    runs(g, "behind the finish line", 1.0)
    until(g, 5)
    runs(g, "the first result page", 1.5)
    list_says_left(g, "the first result page")
    shot(g, "clock_overlay")
    g.select(0)
    time.sleep(0.8)
    runs(g, "the result list", 2.5)
    list_says_left(g, "the result list")
    a = left(g)
    g.select(0)
    until(g, 1)
    runs(g, "a later countdown", 1.0)
    wait_go(g)
    check("another try: the clock went on", left(g) < a - 1.0, "%.2f after %.2f" % (left(g), a))
    # Enter behind the finish line: the next try, the clock goes on
    throttle(g, 1.0)
    until(g, 4, 60)
    throttle(g, 0.0)
    time.sleep(0.6)
    a = left(g)
    begin(g, lambda: TB.real_press(g, 0x0D))
    check("Enter behind the finish line: another try, the clock went on", 3.0 < a - left(g) < 9.0, "%.2f s" % (a - left(g)))
    drive(g, 0.0, to_list=False)
    # the time is up in the middle of a try: it may be finished, it counts, no other one
    g.select(0)
    time.sleep(0.5)
    begin(g, lambda: g.select(0))
    best = kf(g, "km_tptime", 0)
    set_time(g, 0, best + 60)
    g.write(fld("km_tptaken"), struct.pack("<f", P.TP_LIMIT - 0.8))
    time.sleep(1.4)
    check("the time is up, the race goes on", left(g) < 0 and phase_of(g) == 2, "%.2f" % left(g))
    shot(g, "clock_last")
    run = drive(g, 0.0, to_list=False)
    check("the running try counts", abs(kf(g, "km_tptime", 0) - run) < 1e-4)
    shot(g, "clock_up_overlay")
    g.select(0)
    time.sleep(0.8)
    shot(g, "clock_up_list")
    no_more(g, "the result list")
    out_of_race(g)
    check("player 2 has the whole time", km(g, "km_tpphase") == P.TP_SECOND and left(g) == P.TP_LIMIT)
    # the time ends on the result list: no other try from there
    start(g)
    t = kf(g, "km_tptime", 0)
    set_time(g, 0, 0.5)                                   # (nobody beats that: the round goes on)
    drive(g, 0.0)
    check("the result list with time left: another try", PL.items(g, g.overlay())[0][0] == 1)
    g.write(fld("km_tptaken"), struct.pack("<f", P.TP_LIMIT - 1.0))
    time.sleep(1.6)
    shot(g, "clock_ends_on_list")
    no_more(g, "the time ends on the result list", 0)
    out_of_race(g)
    check("both have driven: the result", km(g, "km_tpphase") == P.TP_RESULT)
    # the time ends in a later countdown: no try, the turn is over; the times so far count
    for tries in (1,):
        press(g, NEXT, wait=0.5)
        type_seed(g, STRAIGHT)
        who = turn(g)
        start(g)
        drive(g, 0.0)
        t = kf(g, "km_tptime", who)
        g.select(0)
        until(g, 1)
        n0 = g.init_count()
        g.write(fld("km_tptaken"), struct.pack("<f", P.TP_LIMIT - 0.3))
        check("the time ends in a countdown (%d tries before): out of the race" % tries, bool(g.wait_menu(n0)))
        time.sleep(0.8)
        check("... the other player's turn, the time so far counts", (g.menu_state(), km(g, "km_tpphase")) == (P.PAGE_TP, P.TP_SECOND)
              and kf(g, "km_tptime", who) == (t if tries else 0), "%02X %d %.2f" % (g.menu_state(), km(g, "km_tpphase"), kf(g, "km_tptime", who)))
        shot(g, "clock_countdown_end%d" % tries)
        turn_of(g, 0.0)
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


def no_more(g, what, sel=2):
    """The time is up on the result list; sel: the item selected (0: "Rennen wiederholen", which turned grey under the selection)."""
    its = PL.items(g, g.overlay())
    check("%s: 'Rennen wiederholen' is grey, %s selected" % (what, "still" if sel == 0 else "'Fertig'"), its[0] == (sel == 0, text(P.TXT_GREY) % text(391)) and i32(g, H_SEL(g)) == sel and its[2][1] == text(P.TXT_TP_END)
          and text(P.TXT_TP_R_OVER) in [t for _, t in its], repr((i32(g, H_SEL(g)), its)))
    n0 = g.init_count()
    if sel == 0:
        g.write(F.MENU_INJ + 4, struct.pack("<f", 1.0))
        time.sleep(0.6)
        g.write(F.MENU_INJ + 4, struct.pack("<f", 0.0))
        check("... Enter does nothing there", i32(g, H_SEL(g)) == 0 and g.init_count() == n0 and phase_of(g) == 5)
        g.write(C.NAV_INJ + 4, struct.pack("<f", 1.0))
        time.sleep(0.4)
        check("... down leads to 'Fertig'", i32(g, H_SEL(g)) == 2 and PL.items(g, g.overlay())[0][0] == 0)
        g.write(C.NAV_INJ + 4, struct.pack("<f", 1.0))
        time.sleep(0.4)
    g.write(H_SEL(g), struct.pack("<i", 0))
    time.sleep(0.2)
    check("... item 0 cannot be selected", i32(g, H_SEL(g)) == 2 and g.init_count() == n0)


def finish(g):
    ls = lambda: [phase_of(g), f32(g, g.u32(g.u32(0x5E851C) + 4) + P.RACE_FINISH_WAIT)]
    fresh(g)
    start(g)
    cross(g)                                              # the first time: applause
    shot(g, "finish_applause")
    check("behind the finish line, with the button", ls()[0] == 4 and ls()[1] > 1, repr(ls()))
    until(g, 5)
    g.select(0)
    time.sleep(0.8)
    begin(g, lambda: g.select(0))
    time.sleep(1.5)
    t1 = kf(g, "km_tptime", 0)
    slow = cross(g)                                       # slower: the boo
    check("(slower)", slow > t1)
    time.sleep(0.6)
    shot(g, "finish_boo")
    begin(g, lambda: TB.real_press(g, "mouse"))
    check("a click: the next try, with the turn's best time", phase_of(g) == 2 and abs(kf(g, "km_tptime", 0) - t1) < 1e-4 and phantom(g) is not None, repr(ls()))
    set_time(g, 0, 50.0)                                  # a new best time of the turn: applause again; with an achievement's line
    g.write(P.ST_POP_Q, struct.pack("<I", 1 << P.ACH["km100"]))
    cross(g)
    shot(g, "finish_popup")
    until(g, 5)
    g.select(0)
    time.sleep(0.8)
    out_of_race(g)
    # the second player: slower than the first one, though it is the own best time: boo; the same hundredth: boo
    t1 = kf(g, "km_tptime", 0)
    start(g)
    set_time(g, 0, 1.0)
    cross(g)
    until(g, 5)
    g.select(0)
    time.sleep(0.8)
    its = PL.items(g, g.overlay())
    check("not beaten: 'Rennen wiederholen' is there", its[0][0] == 1, repr(its))
    begin(g, lambda: g.select(0))
    set_time(g, 1, 60.0)
    cross(g)                                              # the own best time again, still not faster: boo
    until(g, 5)
    g.select(0)
    time.sleep(0.8)
    begin(g, lambda: g.select(0))
    n0 = g.init_count()
    set_time(g, 0, 60.0)
    cross(g)                                              # faster: the round is over; skipped at once
    shot(g, "finish_won")
    check("the points are not given before the page", points(g) == (0, 0))
    t0 = time.time()
    time.sleep(0.5)
    shot(g, "finish_won_button")
    TB.real_press(g, 0x0D)
    decided(g, n0)
    check("... with Enter %.1f s" % (time.time() - t0), points(g) == (0, 1), repr(points(g)))
    shot(g, "finish_result")
    # no time of the first player: the second one's first finish ends it
    press(g, NEXT, wait=0.5)
    type_seed(g, STRAIGHT)
    who = turn(g)
    turn_of(g, None)
    start(g)
    drive(g, 0.5)
    check("no time of the first player: the first finish ends the round", (km(g, "km_tpphase"), km(g, "km_tpwin")) == (P.TP_RESULT, 1 - who))


def done(g):
    """The time is up behind the finish line: "Fertig" there, which leads to the result page as the game's wait does."""
    fresh(g)
    start(g)
    g.write(fld("km_tptaken"), struct.pack("<f", P.TP_LIMIT - 0.3))
    cross(g)
    time.sleep(0.6)
    shot(g, "done_button")
    check("the time is up behind the line", left(g) <= 0 and phase_of(g) == 4)
    n0, t0 = g.init_count(), time.time()
    TB.real_press(g, 0x0D)
    until(g, 5)
    check("Enter on 'Fertig': the result page behind the fade of 2 s", time.time() - t0 < 2.6 and g.init_count() == n0, "%.2f" % (time.time() - t0))
    time.sleep(0.5)
    g.select(0)
    time.sleep(0.8)
    no_more(g, "behind it")
    out_of_race(g)
    check("the other player is next", km(g, "km_tpphase") == P.TP_SECOND)


def round_file():
    data = open(ROUND, "rb").read()[:4 * len(P.TPR_FIELDS)]                  # (behind it the traps)
    return dict(zip(P.TPR_FIELDS, struct.unpack("<%dI" % len(P.TPR_FIELDS), data)))


def reopen(kill_g, what):
    """The game is killed, as in a crash, and started again: the page of two."""
    kill_g.kill()
    time.sleep(1.0)
    print("   killed", what)
    g = G.Game(C.MOUSE_EXE)
    open_tab(g)
    return g


def give(g, first=True):
    """Giving up from the pause page: the turn is over, the time so far counts (two_player_round)."""
    fresh(g, (4, 4))
    start(g)
    time.sleep(0.5)
    pause_leave(g, pause(g)[0])
    check("player 1 gives up without a time: player 2 is next, the same stretch", (km(g, "km_tpphase"), turn(g), points(g), g.u32(P.CH_SEED0), kf(g, "km_tptime", 0)) == (P.TP_SECOND, 1, (4, 4), STRAIGHT, 0.0))
    check("... the page: no time", says(P.TXT_TP_TIME_NONE, 1) in said(g), repr(said(g)[:4]))
    shot(g, "give_first_none")
    start(g)
    time.sleep(0.5)
    pause_leave(g, pause(g)[0])
    check("player 2 too: no time, no point", (km(g, "km_tpphase"), km(g, "km_tpwin"), points(g), starter(g)) == (P.TP_RESULT, P.TP_NOBODY, (4, 4), 1))
    shot(g, "give_both_none")
    press(g, NEXT, wait=0.5)
    type_seed(g, STRAIGHT)                                 # player 2 starts: a time, then the second try left on the road
    start(g)
    t = drive(g, 0.3)
    begin(g, lambda: g.select(0))
    time.sleep(0.5)
    pause_leave(g, pause(g)[0])
    check("player 2 gives up with a time: it counts", (km(g, "km_tpphase"), turn(g)) == (P.TP_SECOND, 0) and abs(kf(g, "km_tptime", 1) - t) < 1e-4)
    shot(g, "give_first_time")
    start(g)
    time.sleep(0.4)
    pause_leave(g, pause(g)[0])
    check("player 1 gives up without a time: the point is player 2's", (km(g, "km_tpphase"), km(g, "km_tpwin"), points(g), starter(g)) == (P.TP_RESULT, P.TP_P2, (4, 5), 0), repr((km(g, "km_tpwin"), points(g))))
    shot(g, "give_second_none")
    press(g, NEXT, wait=0.5)
    type_seed(g, STRAIGHT)
    turn_of(g, 0.0)
    press(g, MID, wait=0.6)
    check("'Aufgeben' between the turns: the point is player 1's, 'Weiter' selected", (km(g, "km_tpphase"), km(g, "km_tpwin"), points(g), starter(g), C.sel(g)) == (P.TP_RESULT, P.TP_P1, (5, 5), 1, NEXT), repr(points(g)))
    # the second player with a time that does not beat the first one's: the point is the first one's
    press(g, NEXT, wait=0.5)
    type_seed(g, STRAIGHT)
    turn_of(g, 0.0)
    start(g)
    drive(g, 1.2)
    begin(g, lambda: g.select(0))
    pause_leave(g, pause(g)[0])
    check("the second one gives up with a slower time: the point is the first one's", (km(g, "km_tpwin"), points(g)) == (P.TP_P2, (5, 6)), repr((km(g, "km_tpwin"), points(g))))


def killed1(g):
    """The game killed in the first turn: without a time, with one, between the turns."""
    fresh(g, (2, 1))
    start(g)
    check("the file: a turn runs", (round_file()["state"], round_file()["phase"], round_file()["points1"], round_file()["points2"]) == (P.TPR_TURN, P.TP_FIRST, 2, 1), repr(round_file()))
    g = reopen(g, "in the first turn, no time")
    check("the first turn is over without a time, player 2 is next on the same stretch", (km(g, "km_tpphase"), turn(g), points(g), g.u32(P.CH_SEED0), kf(g, "km_tptime", 0)) == (P.TP_SECOND, 1, (2, 1), STRAIGHT, 0.0), repr(said(g)[:4]))
    shot(g, "killed_first")
    g = reopen(g, "on the page between the turns")
    check("... still so", (km(g, "km_tpphase"), turn(g), points(g), g.u32(P.CH_SEED0)) == (P.TP_SECOND, 1, (2, 1), STRAIGHT))
    turn_of(g, 0.0)
    check("... player 2 drives and wins", (km(g, "km_tpwin"), points(g), starter(g)) == (P.TP_P2, (2, 2), 1), repr(points(g)))
    press(g, NEXT, wait=0.5)
    type_seed(g, STRAIGHT)
    start(g)
    t = drive(g, 0.0)
    begin(g, lambda: g.select(0))
    g = reopen(g, "in the first turn's second try")
    check("the time of the first try counts", (km(g, "km_tpphase"), turn(g), points(g)) == (P.TP_SECOND, 0, (2, 2)) and abs(kf(g, "km_tptime", 1) - t) < 1e-4, repr((points(g), kf(g, "km_tptime", 1), t)))
    start(g)
    check("... with its phantom", phantom(g) is not None and abs(f32(g, P.CH_BEST) - t) < 1e-4)
    return g


def killed2(g):
    """The game killed in the second turn and on the page with the result: the points come exactly once."""
    fresh(g, (2, 1))
    t = turn_of(g, 0.0)
    start(g)
    g = reopen(g, "in the second turn, no time")
    check("the round is decided: player 1 has won", (km(g, "km_tpphase"), km(g, "km_tpwin"), points(g), starter(g)) == (P.TP_RESULT, P.TP_P1, (3, 1), 1), repr((km(g, "km_tpphase"), points(g))))
    check("... with the time of the first turn", abs(kf(g, "km_tptime", 0) - t) < 1e-4)
    shot(g, "killed_second")
    g = reopen(g, "on the page with the result, before settings.dat had the points")
    check("the same result again, one point", (km(g, "km_tpphase"), km(g, "km_tpwin"), points(g), starter(g)) == (P.TP_RESULT, P.TP_P1, (3, 1), 1), repr((km(g, "km_tpphase"), points(g))))
    press(g, BACK, wait=0.5)
    open_tab(g)
    check("the page left and opened: no second point", points(g) == (3, 1))
    close(g)                                               # (as the player: settings.dat gets the points)
    g = G.Game(C.MOUSE_EXE)
    open_tab(g)
    check("closed and started again: the points once, a new round, player 2 starts", (points(g), starter(g), km(g, "km_tpphase")) == ((3, 1), 1, P.TP_FIRST), repr((points(g), starter(g), km(g, "km_tpphase"))))
    type_seed(g, STRAIGHT)
    turn_of(g, 0.8)
    start(g)
    t = drive(g, 1.6)                                      # slower than player 2
    begin(g, lambda: g.select(0))
    close(g)                                               # the window closed in the middle of the turn
    g = G.Game(C.MOUSE_EXE)
    open_tab(g)
    check("the window closed in the second turn: both times count, player 2 has the point", (km(g, "km_tpphase"), km(g, "km_tpwin"), points(g), starter(g)) == (P.TP_RESULT, P.TP_P2, (3, 2), 0) and abs(kf(g, "km_tptime", 0) - t) < 1e-4, repr(points(g)))
    rules(g)
    press(g, RESET, wait=0.5)
    press(g, P.CONF_ITEM_YES, wait=0.5)
    check("the reset: no open round on disk", round_file()["state"] == P.TPR_NONE and points(g) == (0, 0))
    return g


def rule(g):
    """tp_finish called in the game, in both turns, with times around the one to beat (the same hundredth too), against two_player_finish()."""
    fresh(g)
    lab = F.labels(sys.argv[1])
    call = lambda at, name: b"\xE8" + struct.pack("<i", lab[name] - (RULE + at + 5))
    assert not any(g.read(RULE, 32))
    g.write(RULE, b"\x55" + call(1, "tune_base") + b"\x8B\x44\x24\x08" + call(10, "tp_finish") + b"\x5D\xC3")     # push ebp ; ... ; mov eax,[esp+8] ; ... ; pop ebp ; ret
    bits = lambda t: struct.unpack("<i", struct.pack("<f", t))[0]
    bad, n = [], 0
    for phase in (P.TP_FIRST, P.TP_SECOND):
        g.write(fld("km_tpphase"), struct.pack("<i", phase))
        who = turn(g)
        for own, other in ((0.0, 0.0), (0.0, 31.257), (31.257, 0.0), (31.257, 40.5), (40.5, 31.257), (31.257, 31.251)):
            set_time(g, who, own)
            set_time(g, 1 - who, other)
            for t in (12.0, 31.24, 31.249, 31.25, 31.2501, 31.255, 31.257, 31.2599, 31.26, 31.27, 40.49, 40.5, 41.0, 88.8):
                g.write(fld("km_tpwon"), struct.pack("<i", 0))
                got = bool(TB.slot(g, RULE, 0, bits(t))), bool(km(g, "km_tpwon"))
                want = model.two_player_finish(t, own, other if phase == P.TP_SECOND else 0.0, phase == P.TP_SECOND)
                n += 1
                if got != want:
                    bad.append((phase, own, other, t, got, want))
    g.write(fld("km_tpwon"), struct.pack("<i", 0))
    check("the rule at the finish: %d cases as two_player_finish" % n, not bad, repr(bad[:4]))


def ends(g):
    """The page left between the turns; "Neue Strecke" before anybody has driven."""
    fresh(g, (1, 1), 1)
    turn_of(g, 0.0)
    t = kf(g, "km_tptime", 1)
    press(g, BACK, wait=0.6)
    open_tab(g)
    check("the page left and opened: the open round is there", (km(g, "km_tpphase"), kf(g, "km_tptime", 1), g.u32(P.CH_SEED0), turn(g)) == (P.TP_SECOND, t, STRAIGHT, 0))
    press(g, MID, wait=0.6)
    press(g, NEXT, wait=0.5)
    seed = g.u32(P.CH_SEED0)
    base = points(g), starter(g)
    press(g, MID, wait=0.6)
    check("'Neue Strecke': another seed, nothing counted", km(g, "km_tpphase") == P.TP_FIRST and g.u32(P.CH_SEED0) != seed and C.sel(g) == MID and base == (points(g), starter(g)))


def keys(g):
    fresh(g)
    go, places = lambda *names: [TB.key(g, n) for n in names] and C.sel(g), []
    for phase in range(3):
        g.write(fld("km_tpphase"), struct.pack("<i", phase))
        g.write(fld("km_tpwin"), struct.pack("<i", 0))
        press(g, BACK, wait=0.6)
        check("phase %d: 'Zurück': Rennmodus with 2 players, on Herausforderung" % phase, (g.menu_state(), C.sel(g), km(g, "km_mode2")) == (P.PAGE_MODE, P.MODE_ITEM_CH, 1), "%02X %d" % (g.menu_state(), C.sel(g)))
        open_tab(g)
        shot(g, "keys_%d" % phase)
        below = [OFFER0, DRIVER, NEXT][phase]
        check("... the page opens on the first thing to choose", C.sel(g) == below, "%d" % C.sel(g))
        if phase == P.TP_FIRST:
            check("... right and left take an offer", go("right") == OFFER0 + 1 and i32(g, P.CH_PRESET) == km(g, "km_tppreset") == offers(g)[1] and go("left") == OFFER0)
            way = [DRIVER, RULES, NEXT, BACK, OFFER0]
            got = [go("down") for _ in way]
            check("... down: the driver, 'Regeln', the buttons, round", got == way, repr(got))
            got, way = [go("up") for _ in way], [BACK, MID, RULES, DRIVER, OFFER0]
            check("... up: the same way back (from Zurück the button above it)", got == way, repr(got))
            go("right"), go("down")
            check("... up from the driver: the offer chosen", go("up") == OFFER0 + 1 and go("left") == OFFER0)
            press(g, OFFER0, wait=0.3)
            check("... Enter on the offer chosen", C.sel(g) in (OFFER0, DRIVER), "%d" % C.sel(g))
        elif phase == P.TP_SECOND:
            got = [go(key) for key in ("down", "up", "up", "down")]
            check("... down, up, up, down", got == [RULES, DRIVER, BACK, DRIVER], repr(got))
        else:
            got = [go(key) for key in ("up", "down", "down", "down", "down")]
            check("... up, down, round", got == [RULES, NEXT, BACK, RULES, NEXT], repr(got))
        seed = raw(g)[SEED]
        look_of = lambda on, n: (1, text(n)) if on else (0, C.plain(text(P.TXT_GREY) % text(n)))
        check("... 'Seed eingeben': %s" % ("a button" if phase == P.TP_FIRST else "grey"), (seed[0], seed[2]) == look_of(phase == P.TP_FIRST, P.TXT_CHL_SEED), repr(seed))
        mid = raw(g)[MID]
        check("... beside it '%s'" % ("Neue Strecke", "Aufgeben", "Neue Strecke, grey")[phase], (mid[0], mid[2]) == look_of(phase != P.TP_RESULT, P.TXT_TP_GIVEUP if phase == P.TP_SECOND else P.TXT_TP_NEW), repr(mid))
        places.append([C.item_x(g, n) for n in (SEED, MID, NEXT)])
        check("... all in their places, 'Weiter' too", places[-1] == [P.CH_X_BOTTOM[0], P.TP_X_GIVEUP if phase == P.TP_SECOND else P.TP_X_NEW, P.CH_X_BOTTOM[2]] and raw(g)[NEXT][2] == text(P.TXT_NEXT), repr(places[-1]))
        g.write(g.menu + 0x148, struct.pack("<i", NEXT))
        time.sleep(0.1)
        row = [k for k in (SEED, MID, NEXT) if raw(g)[k][0] == 1]
        got = [go("right") for _ in row]
        check("... right along the row of buttons, round", len(row) == 1 or got == row[:-1] + [NEXT] or got[-1] == NEXT, repr((row, got)))
        g.write(g.menu + 0x148, struct.pack("<i", BACK))
        time.sleep(0.1)
        got = go("left")
        want = [k for k in (SEED, MID, NEXT) if raw(g)[k][0] == 1]          # (another button alone in its row is no way out: grid_target)
        check("... left from 'Zurück', alone in its row: the row above", got in (want if len(want) > 1 else [BACK]), repr(got))
        g.write(g.menu + 0x148, struct.pack("<i", RULES))
        time.sleep(0.1)
        got = go("left"), go("right")
        check("... left and right on 'Regeln': it stays", got == (RULES, RULES), repr(got))
        rules(g)
        rows = [k for k in range(7) if raw(g)[k][0]]
        g.write(g.menu + 0x148, struct.pack("<i", rows[0]))
        time.sleep(0.1)
        got = [go("down") for _ in rows], [go("up") for _ in rows]
        check("... 'Regeln': down and up through its rows, round", got == (rows[1:] + rows[:1], rows[::-1]), repr(got))
        press(g, R_BACK, key=0, wait=0.4)
        check("... the back key: its button", (g.menu_state(), C.sel(g)) == (P.PAGE_TP, RULES), "%02X %d" % (g.menu_state(), C.sel(g)))
        for bit in (1 << 9, 1 << 8):
            for item in (SEED, NEXT, BACK, DRIVER):
                if raw(g)[item][0] == 0:
                    continue
                g.write(g.menu + 0x148, struct.pack("<i", item))
                time.sleep(0.12)
                TB.tap(g, bit)
                time.sleep(0.3)
                check("... %s on item %d: nothing" % ("E" if bit == 512 else "Q", item), (g.menu_state(), C.sel(g), km(g, "km_tpphase")) == (P.PAGE_TP, item, phase), "%02X %d" % (g.menu_state(), C.sel(g)))
    g.write(fld("km_tpphase"), struct.pack("<i", 0))
    press(g, BACK, wait=0.6)
    open_tab(g)
    seen = set()
    for _ in range(8):                                    # R: another driver, another offer; Entf: the first offer, the own driver
        g.write(g.menu + 0x148, struct.pack("<i", DRIVER))
        time.sleep(0.1)
        TB.tap(g, 1 << min(P.HOT_KEYS))
        seen.add(g.u32(g.gp + 0x58))
    check("R on the driver: others", len(seen) > 2, repr(seen))
    own_pick = g.read(g.gp + P.CH_PICK, 4)
    check("the player's own choice stays", own_pick == struct.pack("<I", PICK[0]), own_pick.hex())
    press(g, SEED, wait=0.5)
    press(g, 0, key=0, wait=0.5)
    check("the seed page left: 'Seed eingeben' of this tab", (g.menu_state(), C.sel(g)) == (P.PAGE_TP, SEED))
    press(g, BACK, wait=0.5)
    check("'Zurück': page 4, no challenge, the tab's state is off", (g.menu_state(), i32(g, P.CH_ACTIVE), km(g, "km_tp"), km(g, "km_tpoff")) == (P.PAGE_MODE, 0, 0, 0))


PICK = (P.CH_PICK_MAGIC << 16 | 4 << 8 | 7, 0)


def reset(g):
    fresh(g, (4, 7), 1)
    rules(g)
    press(g, RESET, wait=0.5)
    its = raw(g)
    check("the question, 'Abbrechen' selected", g.menu_state() == P.PAGE_CONF and C.sel(g) == P.CONF_ITEM_NO and says(P.TXT_TP_CONF_INFO) in said(g), repr(its))
    press(g, P.CONF_ITEM_NO, wait=0.5)
    check("'Abbrechen': nothing changed", (g.menu_state(), points(g), starter(g), C.sel(g)) == (P.PAGE_TR, (4, 7), 1, RESET))
    press(g, RESET, wait=0.5)
    press(g, P.CONF_ITEM_NO, key=0, wait=0.5)
    check("back: nothing changed", (g.menu_state(), points(g), starter(g), C.sel(g)) == (P.PAGE_TR, (4, 7), 1, RESET))
    press(g, RESET, wait=0.5)
    press(g, P.CONF_ITEM_YES, wait=0.5)
    check("'Ja': 0 : 0, player 1 starts", (g.menu_state(), points(g), starter(g), C.sel(g), turn(g)) == (P.PAGE_TR, (0, 0), 0, RESET, 0) and not home(g) and said(g)[0] == says(P.TXT_TP_POINTS, 0, 0)
          and said(g)[1] == says(P.TXT_TP_STARTS, 1), repr(raw(g)[:2]))
    turn_of(g, 0.0)
    rules(g)
    check("no reset between the two turns", raw(g)[RESET][0] == 0)
    home(g)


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
        check("after a restart of the game: the points, the starter; the open round is still there", (points(g), starter(g), km(g, "km_tpphase"), turn(g), g.u32(P.CH_SEED0)) == (pts, 1, P.TP_SECOND, 0, STRAIGHT), repr((points(g), starter(g))))
        check("... the driver of each player", (g.u32(g.gp + 0x58), g.u32(g.gp + P.TP_PICKS + 4) >> 8 & 0xFF) == (6, 1))
    finally:
        g.kill()
        time.sleep(1.0)
    os.remove(ROUND)                                       # (no save before this version has it)
    # an old save without the data, and one with rubbish there
    path = os.path.join(T.GAME, "settings.dat")
    for name, junk in (("no file of the round", data[P.TP_SAVE - 4:P.TP_SAVE + 20]), ("an old save", b"\0" * 24), ("rubbish behind the marker", struct.pack("<6I", P.TP_MAGIC, 2, 3, 7, 0xFFFFFFFF, 0x12345678)), ("rubbish", b"\xEE" * 24)):
        new = bytearray(data)
        new[P.TP_SAVE - 4:P.TP_SAVE + 20] = junk
        open(path, "wb").write(new)
        g = G.Game(C.MOUSE_EXE)
        try:
            own_char = g.u32(g.gp + 0x58)
            open_tab(g)
            want = ((2, 3), 1) if "behind" in name else (pts, 1) if "file" in name else ((0, 0), 0)
            check("%s: %r, a new round, both with the player's own driver" % (name, want), (points(g), starter(g), km(g, "km_tpphase")) == (*want, P.TP_FIRST) and ("file" in name or g.u32(g.gp + 0x58) == own_char), repr((points(g), starter(g), g.u32(g.gp + 0x58))))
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
    check("a level: 'Speichern' and 'Herausforderungen' as before", F.TEXT[P.TXT_CH_RETURN] == its[F.way_out(g)] and its[1] in (F.TEXT[P.TXT_CH_SAVE], F.TEXT[P.TXT_CH_SAVED]), repr(its))
    n0 = g.init_count()
    F.result_press(g, F.way_out(g))
    g.wait_menu(n0)
    time.sleep(0.8)
    check("... back on the tab Level, the time is in its file", g.menu_state() == P.PAGE_LV and os.path.exists(os.path.join(T.GAME, P.STR_LV_FILE)), "%.2f" % run)


def mouse(g):
    fresh(g, (2, 1))
    move, off, tab_spot, click = TB.mouse_tools(g)

    def spot(k):
        x, y = C.item_x(g, k), raw(g)[k][1]
        return (400 + x) * 0.86, (y + (23 if k in (SEED, MID, NEXT, BACK, RULES) else 12)) * 0.88
    for name, item, seen in (("an offer", OFFER0 + 2, lambda: i32(g, P.CH_PRESET) == km(g, "km_tppreset") == offers(g)[2]),
                             ("'Seed eingeben'", SEED, lambda: g.menu_state() == P.PAGE_NAME), ("'Neue Strecke'", MID, lambda: g.u32(P.CH_SEED0) != STRAIGHT),
                             ("'Regeln'", RULES, lambda: g.menu_state() == P.PAGE_TR), ("'Zurück'", BACK, lambda: g.menu_state() == P.PAGE_MODE)):
        off()
        open_tab(g)
        move(*spot(item))
        time.sleep(0.2)
        got = [C.sel(g) for _ in range(40) if not time.sleep(0.005)]
        click()
        check("the mouse on %s, a click" % name, item in got and seen(), "%r page %02X" % (set(got), g.menu_state()))
    off()
    open_tab(g)
    g.write(fld("km_tpphase"), struct.pack("<i", 2))
    press(g, BACK, wait=0.6)
    open_tab(g)
    for item in (0, 1, 2, 3, SEED, MID, DRIVER, OFFER0, OFFER0 + 1, OFFER0 + 2):
        move(*spot(item))
        time.sleep(0.1)
        got = {C.sel(g) for _ in range(20) if not time.sleep(0.005)}
        check("the result: item %d is no button" % item, item not in got, repr(got))
    off()


def mode(g):
    """Rennmodus: the two tabs and the options of each."""
    label = lambda k, on: C.plain(text((P.TXT_MODE_PLAYERS if on else P.TXT_MODE_PLAYERS_OFF) + k))
    TAB = (P.MODE_ITEM_PLAYERS, P.MODE_ITEM_TAB2)
    g.page(P.PAGE_MODE)
    time.sleep(0.5)

    def shown():
        its = raw(g)
        return [(k, round(its[k][1])) for k in (1, 2, P.MODE_ITEM_CH, 4, 5) if its[k][0] == 1]
    own_two = {0: P.MODE_ITEMS[0], 1: P.MODE_ITEMS[1]}

    def is_(n, what, sel=None):
        """Tab n is open: a heading, the other one grey; its three options in the same places, "Zurück" below them, the game's own lines hidden."""
        want = list(zip((*own_two[n], P.MODE_ITEM_CH), P.MODE_Y))
        its = raw(g)
        check("%s: tab %d open, its three options in the same places" % (what, n + 1), [its[TAB[k]][::2] for k in (0, 1)] == [(1, label(k, k == n)) for k in (0, 1)]
              and sorted(shown()) == sorted(want) and [its[k][0] for k in (P.MODE_ITEM_LINE_TABS, P.MODE_ITEM_LINE_BACK)] == [0, 0] and round(its[P.MODE_ITEM_BACK][1]) == P.MODE_Y_BACK
              and km(g, "km_mode2") == n and (sel is None or C.sel(g) == sel), repr((its, C.sel(g))))

    def put(item):
        g.write(g.menu + 0x148, struct.pack("<i", item))
        time.sleep(0.1)
    go = lambda *names: [TB.key(g, n) for n in names] and C.sel(g)
    CH, BACK_ = P.MODE_ITEM_CH, P.MODE_ITEM_BACK
    is_(0, "the first start", 1)
    shot(g, "mode_1")
    put(1)
    check("up and down go round all of them", [go("down") for _ in range(5)] == [2, CH, BACK_, TAB[0], 1] and [go("up") for _ in range(5)] == [TAB[0], BACK_, CH, 2, 1], "%d" % C.sel(g))
    # left and right on a tab: the other one, round
    put(TAB[0])
    for n, name in enumerate(("right", "right", "left", "left")):
        go(name)
        is_(1 - n % 2, name, TAB[1 - n % 2])
    go("right")
    shot(g, "mode_2")
    check("2 players: down and up", [go("down") for _ in range(5)] == [4, 5, CH, BACK_, TAB[1]] and go("up", "up") == CH, "%d" % C.sel(g))
    # left and right below the tabs: nothing opens
    for item in (4, CH, BACK_):
        put(item)
        for name in ("left", "right"):
            go(name)
            check("%s on item %d: the tab stays" % (name, item), km(g, "km_mode2") == 1, "%d" % C.sel(g))
    # Q and E: the other tab; "Herausforderung" and "Zurück" stay selected, from the pair the selection goes to the tab
    for bits, name in ((256, "Q"), (512, "E")):
        for n in (0, 1):
            for item in (TAB[n], own_two[n][0], own_two[n][1], CH, BACK_):
                F.players(g, n)
                put(item)
                TB.tap(g, bits)
                is_(1 - n, "%s from item %d" % (name, item), item if item in (CH, BACK_) else TAB[1 - n])
    # Enter: on the open tab down, on the other one (only the mouse gets there) it opens
    for n in (0, 1):
        F.players(g, n)
        press(g, TAB[n], wait=0.4)
        is_(n, "Enter on the open tab", own_two[n][0])
        press(g, TAB[1 - n], wait=0.4)
        is_(1 - n, "Enter on the other tab", TAB[1 - n])
    # the game's own options, through its own input (the test build's one-shot floats do not reach them): its mode number, the next page, and back
    def enter(item, vk=0x0D):
        g.write(g.menu + 0x148, struct.pack("<i", item))
        time.sleep(0.1)
        TB.real_press(g, vk)
        time.sleep(0.6)
    for n in (0, 1):
        for k, item in enumerate(own_two[n]):
            F.players(g, n)
            enter(item)
            check("'%s', item %d: game mode %d, page 8" % (label(n, 1), item, 2 * n + k), (g.menu_state(), i32(g, g.gp + 0x1C)) == (8, 2 * n + k), "%02X %d" % (g.menu_state(), i32(g, g.gp + 0x1C)))
            for _ in range(3):
                if g.menu_state() == P.PAGE_MODE:
                    break
                enter(0, 0x1B)
            is_(n, "back from there", item)
    # Herausforderung and back, by its button and by the back key
    for n, page, back in ((0, P.PAGE_LV, P.CHL_ITEM_BACK), (1, P.PAGE_TP, BACK)):
        for key in (1, 0):
            F.players(g, n)
            press(g, P.MODE_ITEM_CH, wait=0.6)
            check("Herausforderung with '%s'" % label(n, 1), g.menu_state() == page, "%02X" % g.menu_state())
            press(g, back, key=key, wait=0.6)
            is_(n, "back from it", P.MODE_ITEM_CH)
    enter(6)
    check("'Zurück': the main menu", g.menu_state() == 0)
    g.page(P.PAGE_MODE)
    time.sleep(0.5)
    is_(1, "opened again")
    # the mouse: hovering and a click on each tab, open or not, and on the button
    move, off, _, click = TB.mouse_tools(g)
    y = (P.MODE_Y_TABS + 20) * 0.88
    spots = {t: [] for t in TAB}
    move(344.0, (P.MODE_Y[1] + 20) * 0.88)
    for x in range(100, 600, 4):
        move(float(x), y)
        if C.sel(g) in spots:
            spots[C.sel(g)].append(x)
    check("the mouse finds both tabs, side by side", all(len(v) > 25 for v in spots.values()) and max(spots[TAB[0]]) < 344 < min(spots[TAB[1]]), repr({t: (v[:1], v[-1:]) for t, v in spots.items()}))
    for n in (0, 1):
        for k in (0, 1):
            for x in (spots[TAB[k]][1], spots[TAB[k]][-2]):
                off()
                F.players(g, n)
                move(float(x), y)
                time.sleep(0.2)
                check("the mouse over tab %d opens nothing" % (k + 1), km(g, "km_mode2") == n and C.sel(g) == TAB[k], "%d %d" % (km(g, "km_mode2"), C.sel(g)))
                click()
                is_(k, "a click on tab %d at x %d with tab %d open" % (k + 1, x, n + 1))
    off()
    F.players(g, 1)
    move(344.0, (P.MODE_Y[2] + 20) * 0.88)
    time.sleep(0.2)
    click()
    check("a click on Herausforderung", g.menu_state() == P.PAGE_TP, "%02X" % g.menu_state())
    off()


def level_seeds(g):
    """{seed: the name of its level} of the 96 levels a round can have."""
    now = P.challenge_month(int(time.time() // 86400) + 134774)
    out = {seed: "Level %d.%d" % P.challenge_level_number(k + 1) for k, (seed, _) in enumerate(P.CH_LEVELS)}
    for month in (now, now - 1):
        out.update({P.challenge_month_seed(month, k): "%d/%d, Level %d.%d" % (month % 12 + 1, month // 12, *P.challenge_level_number(k + 1)) for k in range(24)})
    return out


def levels(g):
    """The stretch of a round: a random one of the 96 levels, with its name; a typed seed; all presets, the Mix; Zufall in between."""
    fresh(g)
    names, seen, bad = level_seeds(g), [], []
    for k in range(60):
        press(g, MID, wait=0.12)
        seed = g.u32(P.CH_SEED0)
        seen.append(seed)
        if seed not in names or not any(t.lower().endswith(names[seed].lower()) for t in said(g)):
            bad.append((seed, names.get(seed), said(g)[-6:]))
    check("60 new stretches: each one a level, its name on the page", not bad, repr(bad[:2]))
    kinds = {names[s].split(",")[0] if "/" in names[s] else "Level" for s in seen}
    check("... of all three lists, never the same twice in a row", len(kinds) == 3 and all(a != b for a, b in zip(seen, seen[1:])), repr((kinds, len(set(seen)))))
    press(g, MID, wait=0.12)
    month = next(s for s in names if "/" in names[s])
    for seed, name in ((P.CH_LEVELS[30][0], "Level 4.7"), (month, names[month]), (STRAIGHT, None)):
        type_seed(g, seed)
        check("the seed %d typed: %s" % (seed, name), any(t.lower().endswith(name.lower()) for t in said(g)) if name else not any("Level" in t for t in said(g)), repr(said(g)[-6:]))
        shot(g, "levels_%d" % seed)
    # Zufall draws its own offers in between: the round keeps its
    was = offers(g), i32(g, P.CH_PRESET), g.u32(P.CH_SEED0)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    open_tab(g)
    check("Zufall in between: the round keeps its offers, its preset", (offers(g), i32(g, P.CH_PRESET), g.u32(P.CH_SEED0)) == was and list(g.read(fld("km_offers"), 3)) == was[0], repr(was))
    # the offers: suitable ones; with the chance of a Mix some are
    out = P.CH_PRESET_OUT[STRAIGHT // 100000 - 1]
    rules(g)
    g.write(g.menu + 0x148, struct.pack("<i", CHANCE))
    time.sleep(0.1)
    mixes = []
    for _ in range(4):
        TB.key(g, "right")
        three = offers(g)
        mixes.append(sum(p >= P.CH_PRESET_MIX for p in three))
        check("... the offers %r" % (three,), len(set(three)) == 3 and i32(g, P.CH_PRESET) == three[0] == km(g, "km_tppreset") and all(p >= P.CH_PRESET_MIX or not out >> p & 1 for p in three))
    check("the chance of a Mix at its end: three", mixes[-1] == 3, repr(mixes))
    home(g)
    press(g, OFFER0 + 1, wait=0.3)
    mix = i32(g, P.CH_PRESET)
    start(g)
    check("a Mix: its values in the race", mix >= P.CH_PRESET_MIX and tuple(F.settings_of(g)["values"]) == tuple(P.challenge_values(mix ^ P.CH_PRESET_MIX)), repr((mix, F.settings_of(g)["values"])))
    pause_leave(g, pause(g, "levels_mix_pause")[0])
    check("... player 2 has the same one", i32(g, P.CH_PRESET) == mix and turn(g) == 1 and any(t.endswith("Mix %d" % (mix - P.CH_PRESET_MIX + 1)) for t in said(g)), repr(said(g)))
    # all presets: Maximale Energie, "Mix ?"
    fresh(g, offer=False)
    check("all presets: the row", [raw(g)[OFFER0 + k][0] for k in range(3)] == [3, 0, 0], repr(raw(g)[OFFER0:]))
    g.write(g.menu + 0x148, struct.pack("<i", OFFER0))
    time.sleep(0.1)
    order = [i32(g, P.CH_PRESET)]
    for _ in range(len(P.CH_PRESET_ORDER)):
        TB.key(g, "right")
        order.append(i32(g, P.CH_PRESET))
    check("... right: round the row", order[-1] == order[0] < P.CH_PRESET_MIX and max(order) >= P.CH_PRESET_MIX, repr(order))
    for _ in range(len(P.CH_PRESET_ORDER)):
        if i32(g, P.CH_PRESET) >= P.CH_PRESET_MIX:
            break
        TB.key(g, "left")
    order.append(i32(g, P.CH_PRESET))
    check("... left to the Mix, the same one", order[-1] == max(order) and km(g, "km_tppreset") == order[-1], repr(order))
    shot(g, "levels_mix_row")
    mix = order[-1]
    press(g, MID, wait=0.4)
    check("... a new stretch: another Mix", i32(g, P.CH_PRESET) >= P.CH_PRESET_MIX and i32(g, P.CH_PRESET) != mix)
    type_seed(g, STRAIGHT)
    full = P.CH_N_NAMED - 1
    g.write(g.menu + 0x148, struct.pack("<i", OFFER0))
    time.sleep(0.1)
    for _ in range(40):
        if i32(g, P.CH_PRESET) == full:
            break
        TB.key(g, "left")
    check("Maximale Energie", i32(g, P.CH_PRESET) == km(g, "km_tppreset") == full)
    go = [TB.key(g, k) or C.sel(g) for k in ("down", "down", "up")]
    check("... down: the driver, 'Regeln', up", go == [DRIVER, RULES, DRIVER], repr(go))
    turn_of(g, 0.0, None, "levels_full")
    check("... player 2 with it, no medals", i32(g, P.CH_PRESET) == full and g.u32(P.CH_MEDALS) == 0)
    g.write(g.menu + 0x148, struct.pack("<i", DRIVER))
    time.sleep(0.1)
    TB.key(g, "right")
    check("... another driver, the same preset", i32(g, P.CH_PRESET) == full == km(g, "km_tppreset"))
    turn_of(g, 0.5)
    shot(g, "levels_full_result")


def two_settings(g):
    """The settings of the two players: one block, apart from those of Zufall; a block that cannot be; an open round; the game closed."""
    alone = lambda: g.read(g.gp + P.CH_MODE, 4) + g.read(g.gp + P.CH_MIX_SAVE, 4)
    def on(item, *keys):
        g.write(g.menu + 0x148, struct.pack("<i", item))
        time.sleep(0.1)
        for key in keys:
            TB.key(g, key)
    fresh(g)
    was = alone()
    rules(g)
    check("the block at the start", F.get_set(g) == (True, P.CH_CHANCE_DEFAULT, False), repr(F.get_set(g)))
    on(CHANCE, "right", "right")
    check("Mix-Chance: 75 %", F.get_set(g) == (True, P.CH_CHANCE_DEFAULT + 2, False) and "75 %" in C.untag(raw(g)[CHANCE][2]), repr((F.get_set(g), raw(g)[CHANCE])))
    on(TRAPS, "right")
    on(MODE, "right")
    check("Fallen, Auswahl: the others stay", F.get_set(g) == (False, P.CH_CHANCE_DEFAULT + 2, True) and km(g, "km_trapon") == 1, repr(F.get_set(g)))
    check("... those of Zufall too", alone() == was, repr((was, alone())))
    home(g)
    sums(g)
    TB.to_tab(g, P.CH_TAB_RANDOM)
    mine = F.get_set(g)
    at = {P.CH_ITEM_MODE: 1, P.CH_ITEM_CHANCE: 2}
    for item in at:
        if raw(g)[item][0]:
            on(item, "right", "left", "right")
    check("Zufall changed: the block stays", alone() != was and F.get_set(g) == mine, repr((alone(), F.get_set(g))))
    open_tab(g)
    for name, block in (("empty", 0), ("Auswahl 2", P.TP_SET_DEFAULT | 2), ("chance 5", P.TP_SET_DEFAULT | 7 << P.TP_SET_CHANCE), ("Fallen 2", P.TP_SET_DEFAULT | 2 << P.TP_SET_TRAPS), ("another marker", 0x52540001)):
        g.write(g.gp + P.TP_SET, struct.pack("<I", block))
        press(g, MID, wait=0.4)
        check("a block with %s: the defaults" % name, g.u32(g.gp + P.TP_SET) == P.TP_SET_DEFAULT and km(g, "km_trapon") == 0 and raw(g)[OFFER0][0] == 3, hex(g.u32(g.gp + P.TP_SET)))
    fresh(g)
    rules(g)
    on(TRAPS, "right")
    home(g)
    turn_of(g, 0.0)
    F.put_set(g, False, 4, False)                       # (as an online match could send other settings: the open round keeps its own)
    press(g, BACK, wait=0.5)
    open_tab(g)
    check("other settings in an open round: it keeps its traps", km(g, "km_trapon") == 1 and raw(g)[OFFER0][0] == 0, repr(raw(g)[OFFER0:]))
    press(g, BACK, wait=0.5)
    close(g)
    g = G.Game(C.MOUSE_EXE)
    open_tab(g)
    check("the game closed: the round and the settings", km(g, "km_trapon") == 1 and F.get_set(g) == (False, 4, False), repr(F.get_set(g)))
    turn_of(g, 0.5)
    press(g, NEXT, wait=0.5)
    check("the next round takes them", km(g, "km_trapon") == 0 and raw(g)[OFFER0][0] == 3, repr(raw(g)[OFFER0:]))
    return g


def trap_row(g):
    """"Fallen" on the page "Regeln": the keys, R, Entf; the round, the setting in settings.dat; the second player's label."""
    fresh(g)
    rules(g)
    on = lambda: (rules(g), km(g, "km_trapon"), C.untag(raw(g)[TRAPS][2]))[1:]
    word = [C.untag(F.TEXT[P.TXT_TRAP_ROW + k]).strip() for k in (0, 1)]
    at = lambda: (on()[0], on()[1].strip())
    check("the first time: off", at() == (0, word[0]), repr((at(), word)))
    g.write(g.menu + 0x148, struct.pack("<i", TRAPS))
    time.sleep(0.1)
    got = []
    for key in ("right", "right", "left", "left", "right"):
        TB.key(g, key)
        got.append(at()[0])
    check("left and right: on and off", got == [1, 0, 1, 0, 1] and C.sel(g) == TRAPS and at() == (1, word[1]), repr(got))
    shot(g, "traps_on")
    for bit, want in ((min(P.HOT_KEYS), 0), (min(P.HOT_KEYS), 1), (list(P.HOT_KEYS)[1], 0), (list(P.HOT_KEYS)[1], 0)):
        TB.tap(g, 1 << bit)
        time.sleep(0.2)
        check("key %d: %s" % (bit, word[want]), at() == (want, word[want]), repr(at()))
    TB.key(g, "right")
    home(g)
    sums(g)
    press(g, MID, wait=0.4)
    check("a new stretch: still on", at() == (1, word[1]))
    home(g)
    press(g, BACK, wait=0.5)
    open_tab(g)
    check("the page left and opened: still on", at() == (1, word[1]))
    home(g)
    type_seed(g, STRAIGHT)
    turn_of(g, 0.0, None, "traps_race")
    rules(g)
    label = raw(g)[TRAPS]
    check("the second player: a grey label", label[0] == 0 and C.untag(label[2]).strip() == word[1] and km(g, "km_trapon") == 1, repr(label))
    home(g)
    turn_of(g, 0.5)
    sums(g)
    press(g, NEXT, wait=0.5)
    check("the next round: still on", at() == (1, word[1]))
    home(g)
    press(g, BACK, wait=0.5)
    close(g)
    g = G.Game(C.MOUSE_EXE)
    open_tab(g)
    check("the game closed and started: still on", at() == (1, word[1]), repr(at()))
    g.write(g.menu + 0x148, struct.pack("<i", TRAPS))
    time.sleep(0.1)
    TB.key(g, "left")
    home(g)
    type_seed(g, STRAIGHT)
    turn_of(g, 0.0)
    rules(g)
    check("off for this round", km(g, "km_trapon") == 0 and C.untag(raw(g)[TRAPS][2]).strip() == word[0])
    return g


def old_round(g):
    """The file of an open round as builds before the levels wrote it (the same 13 dwords and traps), with each kind of preset."""
    fresh(g)
    turn_of(g, 0.0)
    good = open(ROUND, "rb").read()
    at = 4 * P.TPR_FIELDS.index("preset")
    level = P.CH_LEVELS[4][0]
    seed_at = 4 * P.TPR_FIELDS.index("seed")
    for name, data, open_ in (("preset 7, without traps", good[:at] + struct.pack("<I", 7) + good[at + 4:4 * len(P.TPR_FIELDS)], True), ("a Mix", good[:at] + struct.pack("<I", P.CH_PRESET_MIX + 5) + good[at + 4:], True),
                              ("a level's seed", good[:seed_at] + struct.pack("<I", level) + good[seed_at + 4:], True), ("no preset", good[:at] + struct.pack("<I", 40) + good[at + 4:], False), ("cut off", good[:30], False)):
        g.kill()
        time.sleep(1.0)
        open(ROUND, "wb").write(data)
        g = G.Game(C.MOUSE_EXE)
        open_tab(g)
        check("an open round on disk, %s: %s" % (name, "player 2 is next" if open_ else "a new round"), km(g, "km_tpphase") == (P.TP_SECOND if open_ else P.TP_FIRST) and
              (not open_ or i32(g, P.CH_PRESET) == struct.unpack_from("<I", data, at)[0]) and (km(g, "km_tplevel") == 5 or "level" not in name), repr((km(g, "km_tpphase"), i32(g, P.CH_PRESET), km(g, "km_tplevel"))))
    return g


def intro(g):
    """The name and the preset at the start of a challenge, once per start from a page: every tab, one player and two."""
    def begin_race(name):
        n0 = g.init_count()
        throttle(g, 0.0)
        press(g, NEXT if name.startswith("two") else TB.first(g) + TB.NEXT, wait=0.2)
        t0 = time.time()
        while g.init_count() == n0 and time.time() - t0 < 90:
            time.sleep(0.05)
        until(g, 1)
        st = g.u32(g.u32(0x5E851C) + 4)
        while phase_of(g) == 1 and f32(g, st + RACE_COUNT) > 0.8:                 # the last number
            time.sleep(0.01)
        g.shot(os.path.join(OUT[0], "intro_%s.png" % name))
        check("... the picture is of the countdown", phase_of(g) == 1)
        got = [C.untag(g.read(fld("km_chintxt") + P.CH_START_SIZE * k, P.CH_START_SIZE).split(b"\0")[0].decode("cp1252")) for k in (0, 1)]
        on = km(g, "km_chintro")
        wait_go(g)
        g.shot(os.path.join(OUT[0], "intro_%s_go.png" % name))
        menu, _, its = pause(g, "intro_%s_pause" % name)
        head = " ".join(C.untag(t) for _, t in its)
        seed = "%d %03d" % divmod(g.u32(P.CH_SEED0), 1000)     # a stretch without a name: the pause page has its seed
        name_there = seed in head if got[0] in (says(P.TXT_CH_RANDOM_NAME), says(P.TXT_TP_NAME)) else got[0] in head
        g.write(menu + 0x148, struct.pack("<i", 5))
        pause_press(g, menu, 5)                               # "Neustart"
        time.sleep(0.6)
        wait_go(g)
        check("%s: %r at the start, not after 'Neustart'" % (name, got), on == 1 and km(g, "km_chintro") == 0 and got[0] and got[1] and name_there and got[1] in head, repr((on, km(g, "km_chintro"), head[:300])))
        return got
    for name, tab in (("level", P.CH_TAB_LEVEL), ("daily", P.CH_TAB_DAILY), ("random", P.CH_TAB_RANDOM), ("saved", P.CH_TAB_LIST)):
        TB.to_tab(g, tab)
        begin_race(name)
        n0 = g.init_count()
        menu, _, its = pause(g)
        pause_press(g, menu, way_out_of(its))
        g.wait_menu(n0)
        time.sleep(0.8)
    fresh(g)
    type_seed(g, P.CH_LEVELS[21][0])
    choose(g)
    for name in ("two_1", "two_2"):
        got = begin_race(name)
        check("... the level's name", got[0] == says(P.TXT_LV_NAME, *P.challenge_level_number(22)), repr(got))
        pause_leave(g, pause(g)[0])


def series(g):
    """Pictures of the name and the preset through the whole countdown of player 1 and the fade after the green light: series_NN_<phase>_<seconds left>.png."""
    st, t0, n = to_intro(g), time.time(), 0
    while time.time() - t0 < 7.0:
        g.shot(os.path.join(OUT[0], "series_%02d_%d_%.2f.png" % (n, phase_of(g), f32(g, st + RACE_COUNT))))
        n += 1


def fade(g):
    """After the green light the name, the preset and the GO fade together: pictures of one player and of two; a pause during it stops the fade, after it goes on."""
    for name in ("one", "two"):
        if name == "one":
            TB.to_tab(g, P.CH_TAB_LEVEL)
        st = to_intro(g, name == "one")
        for k, at in enumerate((0.3, -0.05, -0.5, -1.0)):
            while f32(g, st + RACE_COUNT) > at:
                time.sleep(0.003)
            g.shot(os.path.join(OUT[0], "fade_%s_%d_%.2f.png" % (name, k, f32(g, st + RACE_COUNT))))
        menu, _, _ = pause(g)
        a = f32(g, st + RACE_COUNT)
        g.shot(os.path.join(OUT[0], "fade_%s_4_pause_%.2f.png" % (name, a)))
        time.sleep(2.5)
        b = f32(g, st + RACE_COUNT)
        check("%s: paused in the fade, it stands still" % name, a == b and -2.0 < a < -1.0, "%.3f %.3f" % (a, b))
        pause_press(g, menu, 4)                               # "Rennen fortsetzen"
        for k, at in ((5, a - 0.2), (6, -2.05)):
            t0 = time.time()
            while f32(g, st + RACE_COUNT) > at and time.time() - t0 < 5:
                time.sleep(0.003)
            g.shot(os.path.join(OUT[0], "fade_%s_%d_%.2f.png" % (name, k, f32(g, st + RACE_COUNT))))
        check("... then it goes on to its end", f32(g, st + RACE_COUNT) <= -2.05 and phase_of(g) == 2, "%.3f" % f32(g, st + RACE_COUNT))
        n0 = g.init_count()
        menu, _, its = pause(g)
        pause_press(g, menu, way_out_of(its) if name == "one" else 6)
        g.wait_menu(n0)
        time.sleep(0.8)


def to_intro(g, one=False):
    """A race of a level that starts from its page, up to the countdown. Returns the race state."""
    if not one:
        fresh(g)
        type_seed(g, P.CH_LEVELS[21][0])
        choose(g)
    n0 = g.init_count()
    throttle(g, 0.0)
    press(g, TB.first(g) + TB.NEXT if one else NEXT, wait=0.2)
    t0 = time.time()
    while g.init_count() == n0 and time.time() - t0 < 90:
        time.sleep(0.05)
    until(g, 1)
    return g.u32(g.u32(0x5E851C) + 4)


def way_out_of(its):
    """The pause page's item back to the challenges."""
    return next(k for k, (_, t) in enumerate(its) if C.untag(t).strip() == C.untag(F.TEXT[P.TXT_CH_RETURN]).strip())


def hud(g):
    fresh(g, (3, 2))
    n0 = g.init_count()
    press(g, NEXT, wait=0.2)
    while g.init_count() == n0:
        time.sleep(0.05)
    shot(g, "hud_camera")
    until(g, 1)
    for k in range(4):
        shot(g, "hud_countdown%d" % k)
        time.sleep(0.4)
    wait_go(g)
    shot(g, "hud_go")
    time.sleep(1.5)
    shot(g, "hud_first_none")
    g.write(fld("km_trapon"), struct.pack("<I", 1))
    g.write(P.CH_LEN, struct.pack("<f", 0.012))
    drive(g, 0.0)
    begin(g, lambda: g.select(0))
    time.sleep(1.0)
    shot(g, "hud_first_best")
    drive(g, 0.0)
    out_of_race(g)
    start(g)
    time.sleep(1.0)
    shot(g, "hud_second_none")
    first = 1 - turn(g)
    set_time(g, first, 0.0)
    shot(g, "hud_second_nobody")
    set_time(g, turn(g), 61.0)
    shot(g, "hud_second_own_only")
    set_time(g, turn(g), 0.0)
    set_time(g, 1 - turn(g), 1.0)                         # (out of reach: a faster first try would decide the round)
    drive(g, 0.0)
    begin(g, lambda: g.select(0))
    time.sleep(0.5)
    shot(g, "hud_second_best")
    own_ = kf(g, "km_tptime", turn(g))
    for name, other in (("tie", own_), ("won", own_ + 1.0)):             # (the moment behind the finish line)
        set_time(g, first, other)
        shot(g, "hud_second_" + name)


PARTS = {"series": series, "fade": fade, "between": between, "ask": ask, "mode": mode, "look": look, "keys": keys, "round": rounds, "tie": tie, "clock": clock, "finish": finish, "done": done, "rule": rule, "ends": ends, "give": give, "killed1": killed1, "killed2": killed2, "save": save, "reset": reset, "others": others, "mouse": mouse, "levels": levels, "traprow": trap_row, "settings": two_settings, "old": old_round, "intro": intro, "hud": hud}


def main():
    build, OUT[0] = sys.argv[1], sys.argv[2]
    os.makedirs(OUT[0], exist_ok=True)
    F.use_words(build)
    exe, words = os.path.join(build, "MHK2-XXL.exe"), sys.argv[3:]
    res = None
    if "--res" in words:
        i = words.index("--res")
        res = [int(v) for v in words[i + 1].split("x")]
        del words[i:i + 2]
    if "--prepared" in words:
        words.remove("--prepared")
        if not os.path.exists(C.MOUSE_EXE) or os.path.getmtime(C.MOUSE_EXE) < os.path.getmtime(exe):
            raise SystemExit("the test build in %s is missing or older than the build: run 'prep' first" % os.path.basename(T.GAME))
    else:
        subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"), exe, C.MOUSE_EXE, "60", "--mouse"],
                       check=True, stdout=subprocess.DEVNULL)
    print("game folder:", os.path.basename(T.GAME))
    if res:
        data = bytearray(open(C.MOUSE_EXE, "rb").read())
        for va, size, v in ((0x0046F85C, 0x28, res[0]), (0x0046F864, 0x2C, res[1])):       # the table's first size, 640x480
            old = struct.pack("<4sI", bytes((0xC7, 0x44, 0x24, size)), {0x28: 640, 0x2C: 480}[size])
            PF.patch(data, va, old.hex(" "), old[:4] + struct.pack("<I", v))
        open(C.MOUSE_EXE, "wb").write(data)
    if words == ["prep"]:
        return
    kept_texts = gametexts.install(build, T.GAME)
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
                g = PARTS[part](g) or g                      # (a part that starts the game again returns the last one)
            except (Exception, SystemExit) as err:
                traceback.print_exc()
                check("%s: runs to its end" % part, False, "%s: %s" % (type(err).__name__, err))
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        gametexts.restore(kept_texts)
        T.restore()
        for f in os.listdir(T.PH):
            if f.startswith(("daily-", "chal-", "two-", "level-")):
                os.remove(os.path.join(T.PH, f))
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + "; ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
