"""Restart, quit and pause in the middle of falls and flying items, long races and the game's memory. Sandbox only; no
keyboard, focus or mouse. Belongs in .claude/sandbox/tools/ (until then: MHK2_TOOLS).

usage: combos_restart.py <build dir> <out dir> [restart] [pause] [long] [quit]     (E2E_PLANNERS; LONG_S: seconds of "long")
  restart  50 karts, five variants per item, "Runterfall-Zeit" 400 %: 8 times a full race start in the middle of falls, hits and
           flying items; afterwards the variants, sizes, hold times and the body slots must be those of a new race
  pause    the pause page in a fall and in a flight: the clock and every kart stand still, then the race goes on
  quit     the race left for the main menu in the middle of all that, 6 times, each time another number of karts
  long     a race of LONG_S (90) s with all of it: memory, handles and the clock's rate at the start and the end"""
import ctypes
import math
import os
import random
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
import item_base as B  # noqa: E402
import pause_look as PL  # noqa: E402
import combos_rand as R  # noqa: E402

P, E, Q, M = B.P, B.E, R.Q, R.M
PAUSE_SELECT, NAME_STUB, NAME_INJ = 0x00414BC0, 0x00593A40, 0x00884F50   # the pause page's "menu select"; prep_ghost.py's stub
build, outdir = sys.argv[1:3]
os.makedirs(outdir, exist_ok=True)
bad = 0


def check(cond, what):
    global bad
    print(("  ok   " if cond else "  FAIL ") + what, flush=True)
    bad += not cond


def begin(g, rng, karts, track=7, cls=5, mode=1):
    s = B.settings(track=track, cls=cls, karts=karts, mode=mode, tuning=[155, 200, 100, 100, 100, 100, 100, 100], respawn=10,
                   sizes=[Q.char_size_pack(rng.randrange(50, 201, 10), rng.choice((0, 50, 200))) for _ in range(8)])
    cells, block = s["cells"], s["block"]
    for item in range(Q.ITEMS_N):
        cells, block = M.var_save(cells, block, item, R.variants(rng, item, 5))
    s["cells"], s["block"] = cells, block
    g.write(g.gp + P.FALL_VALUE, struct.pack("<i", 400))
    g.write(g.gp + P.FALL_MARK, struct.pack("<I", P.FALL_MAGIC))
    cs = g.race(s, drive=True)
    return cs, s


def press_pause(g, menu, item):
    """Select an item of the pause page and press "menu select"."""
    if g.read(PAUSE_SELECT, 5) != b"\xE8" + struct.pack("<i", NAME_STUB - PAUSE_SELECT - 5):    # the test build has no hook there
        g.write(PAUSE_SELECT, b"\xE8" + struct.pack("<i", NAME_STUB - PAUSE_SELECT - 5))
    g.write(menu + 0x148, struct.pack("<i", item))
    g.write(NAME_INJ, struct.pack("<f", 1.0))
    time.sleep(0.3)


def havoc(g, cs, rng, secs):
    """Every 0.1 s a kart fires an item of any variant; kart 1 is thrown into the air over the water of Sumpf now and then."""
    t0 = time.time()
    fired = 0
    while time.time() - t0 < secs:
        c = rng.choice(cs)
        g.write(g.km("km_spec") + g.i32(c + 0x304), bytes([rng.randrange(5)]))
        g.write(c + P.CAR_HELD_POWERUP, struct.pack("<i", rng.randrange(8)))
        ctl, t = g.u32(c + 0x1F4), time.time()
        while time.time() - t < 0.05 and g.i32(c + P.CAR_HELD_POWERUP) >= 0:
            g.write(ctl + 0x22, b"\1")
        fired += 1
        time.sleep(0.05)
    return fired


def sane(g, cs, s, what):
    ok = []
    for k, c in enumerate(cs):
        p, v = g.vec(c + 0x10), g.vec(c + P.CAR_VELOCITY)
        if not all(math.isfinite(x) and abs(x) < 1e5 for x in p + v):
            ok.append((k, p, v))
    check(not ok, "%s: %d karts at finite places %s" % (what, len(cs), ok[:3]))
    for item in range(Q.ITEMS_N):
        want = M.var_load(s["cells"], s["block"], item)
        d = g.read(g.km("km_var") + Q.VAR_W * item, Q.VAR_W)
        got = [(f[0], f[1], tuple(f[2:2 + len(Q.var_cells(item))])) for f in (struct.unpack_from("<6i", d, 4 + Q.VAR_V * k) for k in range(struct.unpack_from("<I", d)[0]))]
        if got != want:
            check(False, "%s: variants of %s: %s, wanted %s" % (what, B.NAMES[item], got, want))


def fresh(g, cs, what):
    """No trace of the race before."""
    n = len(cs)
    spec = g.read(g.km("km_spec"), n)
    els = len(g.elements())
    used, size = g.phys()
    check(g.race_time() < 6 and els < 30 and used < size, "%s: clock %.1f, %d items on the track, %d of %d bodies, variants held %s" % (
        what, g.race_time(), els, used, size, sum(map(bool, spec))))


def part_restart(g, rng):
    for k in range(8):
        karts = rng.choice((50, 50, 31, 7))
        cs, s = begin(g, rng, karts)
        fresh(g, cs, "start %d" % k)
        n = havoc(g, cs, rng, 5)
        anims = [g.anim(c) for c in cs]
        sane(g, cs, s, "start %d, %d items fired, %d karts in a hit or a fall" % (k, n, sum(a in (15, 24) for a in anims)))
        if k % 2:                                        # "Rennen neu starten" on the pause page, else straight a new race
            menu, _ = PL.pause(g)
            time.sleep(0.4)
            items = [t for _, t in PL.items(g, menu)]
            i = next((i for i, t in enumerate(items) if "neu" in t.lower() or "wiederh" in t.lower()), None)
            print("    pause items %s" % [t[:30] for t in items[:6]], flush=True)
            n0 = g.init_count()
            if i is not None:
                press_pause(g, menu, i)
                t0 = time.time()
                while time.time() - t0 < 30 and g.race_time() > 1.5:
                    time.sleep(0.05)
                time.sleep(2)
                cs = B.K.cars(g)
                check(len(cs) == karts, "restart from the pause page: %d karts, clock %.1f (loads %d -> %d)" % (len(cs), g.race_time(), n0, g.init_count()))
                fresh(g, cs, "restarted")
                E.take_over(g, 0)
                havoc(g, cs, rng, 4)
                sane(g, cs, s, "after the restart")
        g.end()


def part_quit(g, rng):
    for k, karts in enumerate((50, 2, 50, 7, 31, 50)):
        cs, s = begin(g, rng, karts, track=rng.randrange(8), cls=5 if k % 2 else 4)
        havoc(g, cs, rng, 3)
        sane(g, cs, s, "race %d of %d karts" % (k, karts))
        g.end()
        check(B.G.H.alive() and g.menu_state() == 0, "left for the main menu (page %X)" % g.menu_state())


def part_pause(g, rng):
    cs, s = begin(g, rng, 50)
    for k in range(4):
        havoc(g, cs, rng, 4)
        menu, _ = PL.pause(g)
        time.sleep(0.3)
        look = lambda: (g.race_time(), [g.vec(c + 0x10) for c in cs], [g.f(c + 0x268) for c in cs], [g.f(g.km("km_hitleft") + 4 * i) for i in range(50)])
        a = look()
        time.sleep(1.5)
        b = look()
        anims = [g.anim(c) for c in cs]
        check(a == b, "pause %d with %d karts in a hit, %d in a fall: everything stands still" % (k, anims.count(24), anims.count(15)))
        texts = [t for _, t in PL.items(g, menu)]
        press_pause(g, menu, texts.index("Rennen fortsetzen"))
        t0 = time.time()
        while g.race_time() <= b[0] and time.time() - t0 < 5:
            time.sleep(0.02)
        check(g.race_time() > b[0], "... and goes on")
        sane(g, cs, s, "after pause %d" % k)
    g.end()


class PMC(ctypes.Structure):
    _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in (
        "peak_ws", "ws", "a", "b", "c", "d", "pagefile", "peak_pagefile", "private")]


def memory(g):
    m, h = PMC(), ctypes.c_ulong()
    m.cb = ctypes.sizeof(m)
    f = ctypes.WinDLL("psapi").GetProcessMemoryInfo
    f.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
    f(g.h, ctypes.byref(m), m.cb)
    k = ctypes.WinDLL("kernel32").GetProcessHandleCount
    k.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    k(g.h, ctypes.byref(h))
    return m.private / 1e6, h.value


def part_long(g, rng):
    secs = float(os.environ.get("LONG_S", "90"))
    cs, s = begin(g, rng, 50, track=rng.randrange(8))
    rows, t0, w0 = [], g.race_time(), time.time()
    while time.time() - w0 < secs:
        w, t = time.time(), g.race_time()
        havoc(g, cs, rng, 10)
        rows.append((g.race_time() - t0, (g.race_time() - t) / (time.time() - w), len(g.elements()), g.phys()[0]) + memory(g))
        print("    %.0f s: rate %.2f, %d items, %d bodies, %.0f MB, %d handles" % rows[-1], flush=True)
    sane(g, cs, s, "after %.0f s" % rows[-1][0])
    check(rows[-1][1] > 0.9 and rows[-1][4] - rows[0][4] < 60 and rows[-1][5] - rows[0][5] < 50, "no slowdown, no growth")
    g.end()


g = B.Sim(build, 60, name="cr_test.exe")
rng = random.Random(int(os.environ.get("SEED", "1")))
try:
    for part in sys.argv[3:] or ("restart", "pause", "quit", "long"):
        print("== " + part, flush=True)
        globals()["part_" + part](g, rng)
finally:
    g.kill()
    B.T.restore()
print("RESULT", "ok" if not bad else "FAIL %d" % bad)
