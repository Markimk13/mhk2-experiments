"""The second phantom of a race (1.14, issue #45, payload/second_phantom.py) in a sandbox game: the best run of another driver and the own best one of
the driver chosen. No keyboard, focus or mouse.
usage: phantom_two.py <build dir> <out dir> [timing] [rules] [many] [many_one] [many_none] [fps] [exits]     (German or English build; all without a word)

First the game's computer driver drives the stretches of level 1 and 2; the recordings make the
phantom files, the own one beside the line and slower, so the two cannot be mistaken for each other.

timing  both cars against their own file at the clock of their own recorder, in every frame; the clocks against the race time; after restarts
        from the pause page and across "Nächstes Level".
rules   no time, the same driver, no own time, an own one: which cars are there and drawn; the pictures of both; a first own run, then a faster one.
many    races and restarts in one game (MANY=30): private memory, handles, the number of cars, no crash.
fps     frames per second without a cap: no phantom, one, two.
exits   out of the race from the pause page, the result list, a time trial and a championship race behind it: nothing of the second phantom stays.
"""
import ctypes
import math
import os
import shutil
import statistics
import struct
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import challenge_drivers as DR
import challenge_flow as F
import challenge_levels as L
import challenge_presets as S
import challenge_tabs as TB
import challenge_times as M
import classtest as C
import e2e_race as E
import ghostlib as G
import ghosttest as T
import pause_look as PL
import phantom_timing as PT

P, check, press, i32, f32 = F.P, F.check, F.press, F.i32, F.f32
GROWTH = 0.5                                       # MB: the game itself takes about that much with one phantom or none (many_one, many_none)
BEST, OWN = 5, 0                                   # the drivers
OUT, RUNS = "", {}
SHIFT, SLOWER = 1.5, 1.12                          # the own recording: that far beside the line, that much slower


class Memory(ctypes.Structure):                    # PROCESS_MEMORY_COUNTERS_EX
    _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in (
        "peak_ws", "ws", "a", "b", "c", "d", "pagefile", "peak_pagefile", "private")]


def memory(g):
    """(private memory in MB, handles) of the test game."""
    m, h = Memory(), ctypes.c_ulong()
    m.cb = ctypes.sizeof(m)
    f = ctypes.WinDLL("psapi").GetProcessMemoryInfo
    f.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
    f(g.h, ctypes.byref(m), m.cb)
    k = ctypes.WinDLL("kernel32").GetProcessHandleCount
    k.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    k(g.h, ctypes.byref(h))
    return m.private / 1e6, h.value


def phantoms(g):
    """{1: car, 2: car}: the cars of the first and the second phantom."""
    return {g.read(c + 0x2AC, 1)[0]: c for c in PT.cars(g) if g.read(c + 0x2AC, 1) != b"\0"}


def recorders(g):
    name2 = struct.unpack("<I", struct.pack("<I", L.LAB["ph2_name"]))[0]
    return {1: g.r.call(PT.GET_REC, args=(PT.NAME_REPLAY,)), 2: g.r.call(PT.GET_REC, args=(name2,))}


def pos(g, car):
    return struct.unpack("<3f", g.read(car + 0x10, 12))


def flags(g):
    """(a first phantom, a second one)"""
    return g.read(g.gp + 0x54, 1)[0] == 1, L.km(g, "km_ph2on") == 1


def name_of(k, which):
    seed, preset = L.KEYS[k]
    return "level-%d-%d.mhk2" % (seed, preset) if which == 1 else "driver-%d-%d-%d.mhk2" % (seed, preset, OWN)


def variant(data, char, shift, slow):
    """A phantom file made of a recording: its driver, beside the line, slower by a factor."""
    d = bytearray(data)
    size = struct.unpack_from("<I", d, 0x7C)[0]
    for o in range(PT.DATA, PT.DATA + size, PT.FRAME):
        t, x, y, z = struct.unpack_from("<4f", d, o)
        struct.pack_into("<4f", d, o, t * slow, x + shift, y, z)
    total = struct.unpack_from("<f", d, 0x58)[0]
    struct.pack_into("<if", d, 0x54, char, total * slow)
    return bytes(d), total * slow


def record(g):
    """The computer drives level 1 and 2 once: their recordings."""
    for k in (0, 1):
        L.open_level(g)
        L.goto(g, k + 1)
        DR.go(g)
        if not E.take_over(g, 0):
            check("the computer drives", False)
        ok, _ = F.finish_state(g, 90)
        check("level %d recorded" % (k + 1), ok)
        time.sleep(0.5)
        RUNS[k] = open(os.path.join(T.PH, "new-phantom.mhk2"), "rb").read()
        open(os.path.join(OUT, "record%d.mhk2" % k), "wb").write(RUNS[k])
        print("   level", k + 1, "time %.3f" % struct.unpack_from("<f", RUNS[k], 0x58)[0], len(RUNS[k]), "bytes")
        g.select(0)
        time.sleep(0.8)
        F.leave(g)


def files(own=True, best=True, char=BEST):
    """The files of both levels: the best run by `char`, the own one by OWN."""
    for f in os.listdir(T.PH):
        if f.startswith(("driver", "level", "chal")):
            os.remove(os.path.join(T.PH, f))
    levels, store = [], []
    for k in (0, 1):
        seed, preset = L.KEYS[k]
        a, ta = variant(RUNS[k], char, 0.0, 1.0)
        b, tb = variant(RUNS[k], OWN, SHIFT, SLOWER)
        if best:
            open(os.path.join(T.PH, name_of(k, 1)), "wb").write(a)
            levels.append(L.entry(0, seed, preset, 0, ta, char))
        if own:
            open(os.path.join(T.PH, name_of(k, 2)), "wb").write(b)
            store.append(L.entry(0, seed, preset, 0, tb, OWN))
    L.put_file(L.FILE, levels)
    L.put_file(DR.STORE, store)


def level(g, k, char=OWN):
    TB.to_tab(g, P.CH_TAB_DAILY)
    L.open_level(g)
    L.goto(g, k + 1)
    DR.driver(g, char)


def start(g, k, char=OWN):
    level(g, k, char)
    DR.go(g)


def hold(g):
    """The player's kart stays on the start."""
    v = g.car() + P.CAR_VELOCITY
    g.write(v, bytes(12))


def follow(g, k, name, seconds=8.0):
    """Both phantoms for some seconds: each frame's place against the own file at the own recorder's clock."""
    rec, cars = recorders(g), phantoms(g)
    if sorted(cars) != [1, 2] or not all(rec.values()):
        return check(name + ": two cars, two recorders", False, repr((cars, rec, flags(g))))
    fr = {n: PT.frames(os.path.join(T.PH, name_of(k, n)))[0] for n in (1, 2)}
    clock, off, lag, drift, last = g.u32(PT.CARS) + 0x20, {1: [], 2: []}, {1: [], 2: []}, {1: [], 2: []}, None
    t0 = time.time()
    while time.time() - t0 < seconds:
        t = f32(g, clock)
        if t == last or t < 1.0:
            time.sleep(0.001)
            continue
        c = {n: f32(g, rec[n]) for n in rec}
        p = {n: pos(g, cars[n]) for n in cars}
        if f32(g, clock) != t:
            continue                                        # (the next frame came between the reads)
        last = t
        hold(g)
        for n in (1, 2):
            drift[n].append(c[n] - t)
            off[n].append(min(math.dist(p[n], PT.replay_pos(fr[n], c[n] + dt)) for dt in (0.0, -1 / 60, 1 / 60)))
            near, d = PT.nearest_on(fr[n], p[n], *(lambda i: (i - 12, i + 12))(next((i for i, f in enumerate(fr[n]) if f[0] > c[n]), len(fr[n]))))
            if near is not None and d < 2.0:
                lag[n].append(c[n] - near)
    for n in (1, 2):
        ok = len(off[n]) > 60 and len(lag[n]) > 60
        q = lambda v, f: sorted(v)[int(f * (len(v) - 1))] if v else float("nan")
        check("%s: phantom %d on its line in time" % (name, n), ok and q(off[n], 0.9) < 0.35 and abs(statistics.median(lag[n])) < 0.02 and max(map(abs, drift[n])) < 0.03,
              "%d frames, off median %.3f, 90 %% %.3f units; behind its recording %+.4f s; clock - race time %+.4f .. %+.4f s"
              % (len(off[n]), q(off[n], 0.5), q(off[n], 0.9), statistics.median(lag[n]) if lag[n] else 9, min(drift[n]), max(drift[n])))
    check(name + ": the drivers", [i32(g, cars[n] + 0x330) for n in (1, 2)] == [BEST, OWN], repr([i32(g, cars[n] + 0x330) for n in (1, 2)]))


def restart(g):
    M.OUT = OUT
    M.again(g, lambda: M.restart(g))
    M.wait_go(g)


def timing(g):
    import challenge_next as N
    files()
    start(g, 0)
    follow(g, 0, "race", 8.0)
    for k in range(3):
        restart(g)
        follow(g, 0, "restart %d" % (k + 1), 5.0)
    g.write(P.CH_LEN, struct.pack("<f", 0.006))
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    t0 = time.time()
    while L.km(g, "km_racesel") < 0 and time.time() - t0 < 1 or i32(g, g.car() + 0x264) < 3 and time.time() - t0 < 60:
        time.sleep(0.02)
    time.sleep(1.2)
    g.write(G.INJECT, bytes(12))
    N.go_next(g, "Nächstes Level")
    follow(g, 1, "the next level", 8.0)
    restart(g)
    follow(g, 1, "the next level again", 5.0)


def shown(g, name, want):
    """want: the numbers of the cars that are there, and the flags."""
    time.sleep(0.3)
    g.shot(os.path.join(OUT, name + ".png"))
    got = sorted(phantoms(g)), flags(g)
    check("%s: %r" % (name, want), got == want, repr((got, DR.times(g), f32(g, P.CH_BEST), i32(g, P.CH_BESTCHAR))))


def rules(g):
    race = lambda k, char: (start(g, k, char), wait(g, 1.6))
    files(best=False, own=False)
    race(0, OWN)
    shown(g, "rules_none", ([1], (False, False)))
    out(g)
    files(own=False)
    race(0, BEST)
    shown(g, "rules_same", ([1], (True, False)))
    out(g)
    files()
    race(0, BEST)
    shown(g, "rules_same_others", ([1], (True, False)))
    out(g)
    files(own=False)
    race(0, OWN)
    shown(g, "rules_no_own", ([1, 2], (True, False)))
    own = DR.drive(g, "a first own run", 25.0)                       # (slower than the level's recording)
    DR.again(g)
    time.sleep(1.6)
    shown(g, "rules_first_own", ([1, 2], (True, True)))
    check("... the second one is that run", abs(DR.own_time(g) and struct.unpack("<f", struct.pack("<I", DR.own_time(g)))[0] - own) < 1e-3)
    DR.drive(g, "the best run", 0.0)
    DR.again(g)
    time.sleep(1.6)
    shown(g, "rules_beaten", ([1, 2], (True, False)))
    check("... the first one drives with the driver chosen", i32(g, phantoms(g)[1] + 0x330) == OWN)
    out(g)
    files()
    race(0, OWN)
    shown(g, "rules_two", ([1, 2], (True, True)))
    time.sleep(1.5)
    g.shot(os.path.join(OUT, "rules_two_later.png"))
    out(g)


def wait(g, t):
    clock = g.u32(PT.CARS) + 0x20
    t0 = time.time()
    while f32(g, clock) < t and time.time() - t0 < t + 30:
        hold(g)
        time.sleep(0.01)


def out(g):
    """From the race to the challenge page (pause page, "Herausforderungen")."""
    n0 = g.init_count()
    menu, page = PL.pause(g)
    item = F.pause_way(g, page)
    g.write(M.PAUSE_SELECT, b"\xE8" + struct.pack("<i", M.NAME_STUB - M.PAUSE_SELECT - 5))
    g.write(menu + 0x148, struct.pack("<i", item))
    g.write(0x00884F50, struct.pack("<f", 1.0))
    g.wait_menu(n0)
    time.sleep(1.0)


def many(g, kind="two"):
    """kind one / none: the same races with one phantom or none, to see what the game itself takes."""
    files(own=kind == "two", best=kind != "none")
    want = {"two": ([1, 2], (True, True)), "one": ([1], (True, False)), "none": ([1], (False, False))}[kind]
    n = int(os.environ.get("MANY", "30"))
    rows = []
    for k in range(n):
        start(g, k % 2, BEST if kind == "one" else OWN)
        wait(g, 0.6)
        if k % 3 == 0:
            for _ in range(3):
                restart(g)
                wait(g, 0.4)
        ok = (sorted(phantoms(g)), flags(g)) == want and all(recorders(g).values())
        rows.append((k, len(PT.cars(g)), ok) + memory(g))
        out(g)
    for r in rows[::max(1, n // 10)] + rows[-1:]:
        print("   race %d: %d cars, %s, %.1f MB, %d handles" % r)
    check("%d races: %s phantoms in each" % (n, kind), all(r[2] for r in rows))
    half = rows[n // 3:]
    xs, ys = [r[0] for r in half], [r[3] for r in half]
    slope = statistics.linear_regression(xs, ys).slope
    check("%s: the memory grows by less than %.1f MB a race" % (kind, GROWTH), slope < GROWTH, "%.2f MB a race, %.1f -> %.1f MB from race %d on, handles %d -> %d" % (slope, ys[0], ys[-1], xs[0], half[0][4], half[-1][4]))


def many_one(g):
    many(g, "one")


def many_none(g):
    many(g, "none")


def fps(g):
    clock = g.u32(PT.CARS) + 0x20
    res = {}
    for rnd in range(2):
        for name, kw in (("none", dict(best=False, own=False)), ("one", dict(own=False)), ("two", {})):
            files(**kw)
            start(g, 0, BEST if name == "one" else OWN)
            clock = g.u32(PT.CARS) + 0x20
            wait(g, 0.5)
            n, last, t0 = 0, None, time.perf_counter()
            while time.perf_counter() - t0 < 6.0:
                t = f32(g, clock)
                n += t != last
                last = t
            res.setdefault(name, []).append(n / 6.0)
            out(g)
    print("   frames per second:", {k: ["%.0f" % x for x in v] for k, v in res.items()})
    check("two phantoms: the frame rate stays", max(res["two"]) > 0.9 * max(res["one"]), repr(res))


def exits(g):
    files()
    start(g, 0)
    wait(g, 0.6)
    out(g)
    check("out from the pause page: no recorder left", list(recorders(g).values()) == [0, 0], repr(recorders(g)))
    start(g, 0)
    DR.drive(g, "to the result", 0.0)
    DR.back(g)
    check("out from the result: no recorder left", list(recorders(g).values()) == [0, 0], repr(recorders(g)))
    F.to_main(g)
    for mode, name, n in ((0, "a time trial", 3), (1, "a championship race", 7)):
        g.start_time_trial(2, 0, mode)
        time.sleep(1.0)
        cars = PT.cars(g)
        # (the time trial has the second car ready, not drawn: the track's phantom is another driver's, and the driver chosen has no run)
        check("%s behind it: %d cars, no second phantom" % (name, n), len(cars) == n and not flags(g)[1], repr((len(cars), phantoms(g), flags(g))))
        g.shot(os.path.join(OUT, "exits_%d.png" % mode))
        if mode == 0:
            n0 = g.init_count()
            menu, page = PL.pause(g)
            print("   ", [C.plain(t) for _, t in PL.items(g, menu)])
            g.write(M.PAUSE_SELECT, b"\xE8" + struct.pack("<i", M.NAME_STUB - M.PAUSE_SELECT - 5))
            g.write(menu + 0x148, struct.pack("<i", P.PAUSE_ITEM_WAY[page]))
            g.write(0x00884F50, struct.pack("<f", 1.0))
            g.wait_menu(n0)
            time.sleep(1.0)


def main():
    global OUT
    build, OUT = sys.argv[1:3]
    os.makedirs(OUT, exist_ok=True)
    game_texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(game_texts, game_texts + ".bak_p2")
    F.use_words(build)
    L.LAB.update(F.labels(build))
    DR.OUT = OUT

    def use(cap):
        subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, str(cap), "--mouse"], check=True, stdout=subprocess.DEVNULL)
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), game_texts)
    try:
        kept = [os.path.join(OUT, "record%d.mhk2" % k) for k in (0, 1)]       # (from an earlier part: not driven again)
        if all(map(os.path.exists, kept)):
            RUNS.update({k: open(f, "rb").read() for k, f in enumerate(kept)})
        for part in (["record"] if not RUNS else []) + (sys.argv[3:] or ["timing", "rules", "many", "fps", "exits"]):
            T.restore(tour=True)
            use(1000 if part == "fps" else 60)
            if part != "record":                    # (every level open)
                files()
            print("--", part, flush=True)
            g = G.Game(C.MOUSE_EXE)
            try:
                os.environ["E2E_PLANNERS"] = "%X" % C.km_field("km_planners")
                g.write(C.MOUSE_INJ, bytes(12))
                g.write(g.gp + P.UNLOCK_MARK, struct.pack("<I", P.UNLOCK_MAGIC))
                globals()[part](g)
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        shutil.copyfile(game_texts + ".bak_p2", game_texts)
        os.remove(game_texts + ".bak_p2")
        for f in os.listdir(T.PH):
            if f.startswith(("driver", "chal", "level", "month")):
                os.remove(os.path.join(T.PH, f))
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
