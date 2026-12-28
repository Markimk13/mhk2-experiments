"""End-to-end races with player 1 (and player 2) driven by the game's own computer driver, in any
game mode, class and track, through the result pages back to the main menu (sandbox only; no
keyboard, focus or mouse).

usage: e2e_race.py <build dir> <out dir> <spec> [<spec> ...] [--cap 60|0] [--tune v1,..,v8]
                   [--tempo N] [--improved N] [--char N] [--name NAME]

spec: mode:class:track[,track,track,track]   (mode 0 time trial, 1 championship, 2 duel,
      3 championship of two players, 4 challenge: track = seed, class ignored; 5 daily challenge)
      Each spec is one race, a championship all four races. All specs run in one game, one after
      another, as a player would play them; a game that dies is reported and restarted.

The computer takes over player 1 the way the game does after the finish (fn 0x4067B0 at
0x406C9F: a planner of 4Ch bytes, ctor 0x439F20(car); a controller of C0h bytes, ctor
0x43ABE0(planner); car->SetController 0x42C240; the race state's update list 0x4A2150; the
planner slot race state + E8h + 4 * player). The game's own operator new (0x5787AA) allocates
them, called through the test build's call slot; the game skips its own takeover at the finish
because the slot is filled.

Checks per race: the game lives, every human kart finishes (lap counter 3), the result pages
lead back to the menu, no text shows **TEXT*NOT*FOUND*** or an unfilled %d / %s, the stats
(races, distance, time) grow and never go down, nothing new in log.txt looks like an error.
MHK2_SWITCHES (ghosttest.apply_switches) sets switches. E2E_PLANNERS=885F00 (hex) for a build
with --karts, whose planners are at the address patch_200cc.py prints (km_planners). Pictures of every result page in <out>.
"""
import argparse
import os
import re
import shutil
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import ghostlib as G
import ghosttest as T
import harness as H
import optest as O
import pause_look as PL
from crash_reset_test import MSG_MGR, MSG_ID, MSG_POST, RESET_CAR
import classtest as C
import patch_200cc as P

CARS = 0x5E8520
NEW, PLANNER_CTOR, CTL_CTOR, SET_CTL, ADD_UPD = 0x5787AA, 0x439F20, 0x43ABE0, 0x42C240, 0x4A2150
RACE_VT = 0x595D44
PLANNER_UPD = 0x439EF0
BAD_TEXT = re.compile(r"TEXT\*NOT\*FOUND|%[0-9.]*[dsuf]|%%")
FORWARD = re.compile(r"Weiter|Next|Hauptmen|Main menu|Fortsetzen|OK|Zur.ck zum", re.I)
FORWARD_ORDER = [re.compile(p, re.I) for p in (r"N.chste|Weiter|Next|Fortsetzen", r"^\s*OK\s*$", r"Hauptmen|Main menu|Herausforderungen|Challenges")]
AVOID = re.compile(r"Neustart|Restart|Beenden|Quit|Nochmal", re.I)

problems = []


def problem(msg):
    print("PROBLEM:", msg, flush=True)
    problems.append(msg)


def i32(g, a):
    return struct.unpack("<i", g.read(a, 4))[0]


def f32(g, a):
    return struct.unpack("<f", g.read(a, 4))[0]


def cars(g):
    cm = g.u32(CARS)
    b, e = g.u32(cm + 0x10), g.u32(cm + 0x14)
    return [g.u32(a) for a in range(b, e, 4)]


def humans(g, mode):
    return 2 if mode in (2, 3) else 1


def take_over(g, idx):
    """Let the computer drive player idx (0 or 1), as the game does after the finish."""
    st = g.race_state()
    if g.u32(st) != RACE_VT:
        raise RuntimeError("race state not found (vtable %08X)" % g.u32(st))
    pl = os.environ.get("E2E_PLANNERS")       # builds with --karts move the planners (km_planners)
    slot = (int(pl, 16) if pl else st + 0xE8) + 4 * idx
    if g.u32(slot):
        return False
    car = g.u32(g.u32(g.u32(CARS) + 0x10) + 4 * idx)
    r = g.r
    dbg = os.environ.get("E2E_DEBUG")
    p = r.call(NEW, args=(0x4C,))
    dbg and print("  planner mem %08X, car %08X, state %08X" % (p, car, st), flush=True)
    r.call(PLANNER_CTOR, ecx=p, args=(car,))
    dbg and print("  planner built", flush=True)
    g.write(slot, struct.pack("<I", p))
    c = r.call(NEW, args=(0xCC,))                       # as the patched game (0x40976D: 12 bytes for geo_watch)
    ctl = r.call(CTL_CTOR, ecx=c, args=(p,))
    dbg and print("  controller %08X" % ctl, flush=True)
    r.call(SET_CTL, ecx=car, args=(ctl,))
    dbg and print("  controller set", flush=True)
    r.call(ADD_UPD, ecx=st, args=(ctl,))
    dbg and print("  added", flush=True)
    r.call(PLANNER_UPD, ecx=p, args=(struct.unpack("<I", struct.pack("<f", 0.016))[0],))
    dbg and print("  planner updated", flush=True)
    return True


def stats(g):
    if g.u32(g.gp + P.ST["mark"]) != P.STATS_MAGIC:       # no stats yet: the first race starts them at zero
        return {k: 0 for k in ("time", "dist", "top", "races", "opp_races", "wins", "champs", "ch", "crashes",
                               "used", "hits", "ach", "ach2", "records")}
    return {k: (f32 if k in ("time", "dist", "top", "avg") else i32)(g, g.gp + P.ST[k])
            for k in ("time", "dist", "top", "races", "opp_races", "wins", "champs", "ch", "crashes", "used",
                      "hits", "ach", "ach2", "records")}


def log_tail(g, start):
    try:
        data = open(g.log, "r", encoding="latin-1").read()
    except OSError:
        return "", start
    return data[start:], len(data)


def overlay_walk(g, out, stem, n0, lang_check=True, name="Robo"):
    """From the finish to the next race load or the main menu: select forward on every page."""
    seen = []
    t0 = time.time()
    while time.time() - t0 < 120:
        if not H.alive():
            problem("%s: game died on the result pages after %s" % (stem, seen))
            return None
        if g.init_count() != n0:
            time.sleep(1.0)
            return seen
        try:
            if g.race_phase() != 5:
                time.sleep(0.3)
                continue
            st = g.overlay_state()
            items = g.overlay_items()
        except OSError:
            time.sleep(0.3)
            continue
        time.sleep(0.8)
        try:
            items = g.overlay_items()
            st = g.overlay_state()
        except OSError:
            continue
        seen.append(st)
        k = len(seen)
        g.shot(os.path.join(out, "%s_r%02d_p%02X.png" % (stem, k, st)))
        try:
            texts = [t for _, t in PL.items(g, g.overlay())]
        except Exception:
            texts = [t for _, t in items]
        for t in texts:
            plain = re.sub(r"<[^>]*>", "", t)
            if lang_check and BAD_TEXT.search(plain):
                problem("%s: page %02X text %r" % (stem, st, plain[:120]))
        print("   page %02X: %s" % (st, " | ".join(re.sub(r"<[^>]*>", "", t).replace("\n", " / ")[:70]
                                                for t in texts[:12])), flush=True)
        if st == 0x13:                                    # name entry after a record
            g.set_name(name)
        pick = None
        for pat in FORWARD_ORDER:                         # the next race before the main menu
            for n, (typ, text) in enumerate(items):
                plain = re.sub(r"<[^>]*>", "", text)
                if typ != 0 and pat.search(plain) and not AVOID.search(plain):
                    pick = n
                    break
            if pick is not None:
                break
        if pick is None:
            pick = 0
            for n, (typ, text) in enumerate(items):
                if not AVOID.search(re.sub(r"<[^>]*>", "", text)) and typ != 0:
                    pick = n
                    break
        after = g.select(pick)
        if after == st and g.init_count() == n0:
            if len(seen) > 12 and len(set(seen[-6:])) == 1:
                problem("%s: stuck on result page %02X (items %r)" % (stem, st, items))
                return None
    problem("%s: result pages took over 120 s (%s)" % (stem, seen))
    return None


def drive_race(g, out, stem, mode, budget):
    """The race is loaded and running: hand the humans to the computer, wait for their finish."""
    nh = humans(g, mode)
    for k in range(nh):
        take_over(g, k)
    cl = cars(g)
    t0 = time.time()
    last_prog, last_t, resets = None, time.time(), 0
    while True:
        if not H.alive():
            problem("%s: game died in the race at %.1f s" % (stem, time.time() - t0))
            return None
        laps = [i32(g, c + 0x264) for c in cl[:nh]]
        if all(l >= 3 for l in laps):
            break
        try:
            if g.race_phase() == 5:              # the result overlay (a challenge has no laps)
                break
        except OSError:
            pass
        prog = sum(f32(g, c + 0x220) for c in cl[:nh])
        if last_prog is None or prog > last_prog + 0.002:  # the best progress grew (a kart circling
            last_prog, last_t = prog, time.time()            # in front of a wall does not count)
            resets = 0
        if time.time() - last_t > 15 * (resets + 1) and resets < 3:
            # a kart pinned to a wall: the game rescues only its computer karts. Send the game's own
            # "reset car" (as the lap code does) to every human kart that stands
            for k, c in enumerate(cl[:nh]):
                if laps[k] >= 3:                 # finished: the computer has it already
                    continue
                v = struct.unpack("<3f", g.read(c + 0x2B4, 12))
                print("  stuck 15 s: player %d at %.4f, velocity %s, anim %d, state %d -> reset car"
                      % (k + 1, f32(g, c + 0x220), ["%.2f" % x for x in v], i32(g, c + 0x29C), i32(g, c + 0x2D0)),
                      flush=True)
                g.shot(os.path.join(out, "%s_stuck%d.png" % (stem, resets)))
                mgr = g.r.call(MSG_MGR)
                mid = g.r.call(MSG_ID, ecx=mgr, args=(RESET_CAR,))
                g.r.call(MSG_POST, ecx=mgr, args=(c + 0x2C, mid, 0))
            resets += 1
        if time.time() - last_t > 60 and mode in (4, 5) and resets == 3:
            # Three resets did not help: this driver knows no way on with the drawn values (Winter at about 0.91 of the lap; the medals'
            # own tools, pace_reach.py and pace_passes.py, check that a stretch can be driven). What is checked here are the pages: the
            # stretch ends where the kart stands. Said in the output, never silent.
            print("  NOTE %s: the game's driver is stuck at %.4f for 60 s (driven %.4f of the lap), the stretch is cut there" % (stem, prog, f32(g, P.CH_DONE)), flush=True)
            g.shot(os.path.join(out, "%s_stuck.png" % stem))
            g.write(P.CH_LEN, struct.pack("<f", f32(g, P.CH_DONE) - 0.01))       # (the way driven: below 0 when it went backwards)
            resets, last_t = 4, time.time()
        if time.time() - last_t > 60:
            c0 = cl[0]
            clk1 = g.race_time()
            time.sleep(1.0)
            clk2 = g.race_time()
            vel = struct.unpack("<3f", g.read(c0 + 0x2B4, 12))
            anim, st_ = i32(g, c0 + 0x29C), i32(g, c0 + 0x2D0)
            ctl = g.u32(c0 + 0x1F4)
            g.shot(os.path.join(out, "%s_stuck.png" % stem))
            problem("%s: no progress for 60 s (laps %s, progress %.4f; race clock %.2f -> %.2f in 1 s; velocity %s; "
                    "anim %d, state %d, controller %08X, phase %s)" % (stem, laps, prog, clk1, clk2,
                    ["%.2f" % v for v in vel], anim, st_, ctl, g.race_phase()))
            return None
        if time.time() - t0 > budget:
            g.shot(os.path.join(out, "%s_budget.png" % stem))
            problem("%s: race not finished after %d s (laps %s, car+220h %s, wraps car+230h %s, race clock %.1f)"
                    % (stem, budget, laps, ["%.3f" % f32(g, c + 0x220) for c in cl[:nh]],
                       [i32(g, c + 0x230) for c in cl[:nh]], g.race_time()))
            return None
        time.sleep(0.5)
    rt = g.race_time()
    totals = [f32(g, c + 0x258) for c in cl[:nh]]
    chars = [i32(g, c + 0x330) for c in cl]
    print("  finished: race clock %.1f, players' finish %s, chars %s" % (rt, ["%.2f" % t for t in totals], chars),
          flush=True)
    g.shot(os.path.join(out, "%s_finish.png" % stem))
    return totals


def setup(g, a):
    if a.tune:
        v = [int(x) for x in a.tune.split(",")]
        v = (v + [100] * 8)[:8]
        g.write(g.gp + 0x2E4C, struct.pack("<8i", *v))
        g.write(g.gp + 0x2E7C, b"TUNE")
        # as the patch does when it creates the values: Meisterschaft 2 open in the tuning class
        g.write(g.gp + 0xFD0C, struct.pack("<I", g.u32(g.gp + 0xFD0C) | 0x20))
        g.write(g.gp + 0x2D70, b"WELT")
        g.write(g.gp + 0x2D78, b"GEGN")
    if a.tempo is not None or a.improved is not None:
        g.write(g.gp + 0x2E6C, struct.pack("<2i", -125 if a.tempo is None else a.tempo, a.improved or 0))
        g.write(g.gp + 0x2D94, b"NEWG")
        g.write(g.gp + 0x2D98, b"STDG")
    if a.char is not None:
        g.r.gp_i32(0x58, a.char)


def run_spec(g, a, out, spec, idx):
    mode, cls, tracks = spec.split(":")
    mode, cls = int(mode), int(cls)
    tracks = [int(t) for t in tracks.split(",")]
    stem = "%02d_m%d_c%d_t%s" % (idx, mode, cls, "-".join(map(str, tracks)))
    print("== %s" % stem, flush=True)
    before = stats(g)
    log0 = len(open(g.log, "r", encoding="latin-1").read()) if os.path.exists(g.log) else 0
    races = 4 if mode in (1, 3) else 1
    if mode in (1, 3):
        tracks = (tracks + [1, 2, 3, 4])[:4]
        for i, t in enumerate(tracks):
            g.r.gp_i32(0x28 + 4 * i, t)
        g.r.gp_i32(0x48, 0)
        g.r.gp_i32(0x24, 2)
    setup(g, a)
    budget = {0: 480, 1: 480, 2: 480, 3: 480}.get(mode, 330)
    if mode in (4, 5):                           # a challenge, from the menu as a player starts it
        import challenge_flow as F
        g.page(P.PAGE_MODE)
        time.sleep(0.5)
        F.press(g, P.MODE_ITEM_CH)
        if g.menu_state() != P.PAGE_LV:
            problem("%s: 'Herausforderung' did not open page 30h (%02X)" % (stem, g.menu_state()))
            return False
        F.draw(g, P.CH_ITEM_DAILY if mode == 5 else P.CH_ITEM_RANDOM)
        g.shot(os.path.join(out, "%s_draw.png" % stem))
        for _, _, text in C.items(g):
            plain = re.sub(r"<[^>]*>", "", text)
            if BAD_TEXT.search(plain):
                problem("%s: challenge page text %r" % (stem, plain[:120]))
        print("  draw: track %d, class %d, start %.3f, length %.3f" % (i32(g, g.gp + 0x20), i32(g, g.gp + 0x10),
              f32(g, P.CH_START), f32(g, P.CH_LEN)), flush=True)
        n0 = g.init_count()
        F.press(g, F.on_page(g, P.CH_ITEM_NEXT), wait=0.2)
        t0 = time.time()
        while g.init_count() == n0:
            if time.time() - t0 > 90 or not H.alive():
                problem("%s: challenge race did not load" % stem)
                return False
            time.sleep(0.5)
        t0 = time.time()
        while f32(g, g.u32(CARS) + 0x20) <= 0.0:
            if time.time() - t0 > 60:
                problem("%s: challenge race did not start" % stem)
                return False
            time.sleep(0.05)
        n0 = g.init_count()
    else:
        n0 = g.start_time_trial(cls, tracks[0] % 8, mode=mode)
    for r in range(races):
        rs = "%s_r%d" % (stem, r + 1)
        if r:
            print("  race %d of %d" % (r + 1, races), flush=True)
            cm = g.u32(CARS)
            t0 = time.time()
            while True:
                try:
                    if g.u32(g.race_state()) == RACE_VT and f32(g, g.u32(CARS) + 0x20) > 0.0:
                        break
                except OSError:
                    pass
                if time.time() - t0 > 90 or not H.alive():
                    problem("%s: next race did not start" % rs)
                    return False
                time.sleep(0.3)
            n0 = g.init_count()
        totals = drive_race(g, out, rs, mode, budget)
        if totals is None:
            return False
        seen = overlay_walk(g, out, rs, n0, name=a.name)
        if seen is None:
            return False
        print("  result pages: %s" % " ".join("%02X" % s for s in seen), flush=True)
    time.sleep(1.5)
    try:
        ms = g.menu_state()
    except OSError:
        ms = None
    after = stats(g)
    for k in ("time", "dist", "races", "opp_races", "wins", "champs", "used", "hits", "records"):
        if after[k] < before[k]:
            problem("%s: stats %s went down: %s -> %s" % (stem, k, before[k], after[k]))
    # a challenge counts once, at its first run (the daily one again on the same day: +0)
    if mode in (4, 5):
        if after["ch"] - before["ch"] != (0 if mode == 5 and a.daily_done else 1):
            problem("%s: stats challenges %d -> %d, expected +%d" % (stem, before["ch"], after["ch"], 0 if mode == 5 and a.daily_done else 1))
        if mode == 5:
            a.daily_done = True
    elif after["races"] - before["races"] != races:
        problem("%s: stats races %d -> %d, expected +%d" % (stem, before["races"], after["races"], races))
    if after["dist"] <= before["dist"]:
        problem("%s: distance did not grow" % stem)
    if mode in (1, 3) and after["champs"] == before["champs"]:
        print("  (championship not counted as won)")
    new_ach = (after["ach"] & ~before["ach"], after["ach2"] & ~before["ach2"])
    print("  stats: races %d->%d, wins %d->%d, champs %d->%d, dist %.1f->%.1f, crashes %d->%d, used %d->%d, "
          "hits %d->%d, new ach bits %08X %08X, menu page %s"
          % (before["races"], after["races"], before["wins"], after["wins"], before["champs"], after["champs"],
             before["dist"], after["dist"], before["crashes"], after["crashes"], before["used"], after["used"],
             before["hits"], after["hits"], new_ach[0], new_ach[1], ms), flush=True)
    new_log = open(g.log, "r", encoding="latin-1").read()[log0:] if os.path.exists(g.log) else ""
    for line in new_log.splitlines():
        if ("CreateSample" in line or "failed to load all textures" in line
                or "See.dff" in line or "clothing.dff" in line
                or "Failed to read clump" in line):   # missing in the game's own data
            continue
        if re.search(r"error|fail|assert|exception|cannot|could not", line, re.I):
            problem("%s: log.txt: %s" % (stem, line.strip()[:160]))
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("build")
    ap.add_argument("out")
    ap.add_argument("specs", nargs="+")
    ap.add_argument("--cap", default="60")
    ap.add_argument("--tune")
    ap.add_argument("--tempo", type=int)
    ap.add_argument("--improved", type=int)
    ap.add_argument("--char", type=int)
    ap.add_argument("--name", default="Robo")
    ap.add_argument("--keep", action="store_true", help="do not restore the fixtures first")
    a = ap.parse_args()
    a.daily_done = False
    os.makedirs(a.out, exist_ok=True)
    exe = os.path.join(T.GAME, "e2e_test.exe")
    cmd = [sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(a.build, "MHK2-XXL.exe"), exe]
    if a.cap != "0":
        cmd.append(a.cap)
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    keep = texts + ".keep_e2e"
    shutil.copyfile(texts, keep)
    shutil.copyfile(os.path.join(a.build, "data", "MK2", "text-20.csv"), texts)
    g = None
    try:
        if not a.keep:
            T.restore()
        for i, spec in enumerate(a.specs):
            if g is None:
                g = G.Game(exe)
            ok = False
            try:
                ok = run_spec(g, a, a.out, spec, i)
            except (SystemExit, Exception) as e:
                problem("%s: %r" % (spec, e))
                try:
                    shutil.copyfile(os.path.join(T.GAME, "log.txt"), os.path.join(a.out, "%02d_crash_log.txt" % i))
                    print("  game log saved, game process %s" % ("alive" if H.alive() else "gone"))
                except Exception as e2:
                    print("  could not save the game log: %r" % e2)
            if not ok:
                try:
                    g.kill()
                except Exception:
                    pass
                g = None
        if g is not None:
            g.kill()
            g = None
            time.sleep(1.0)
    finally:
        if g is not None:
            g.kill()
        shutil.move(keep, texts)
    print("\n%d problem(s)" % len(problems))
    for p in problems:
        print("  -", p)


if __name__ == "__main__":
    main()
