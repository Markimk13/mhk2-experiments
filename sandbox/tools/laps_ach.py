"""The achievements and the number of laps (row "Runden" of "Strecke", 1.14): a won race or championship counts with any number,
"Aufholjagd" with at least two, "Geschenkesammler" and "Erzfeind" only for every lap of the race, "Erzfeind" of a race of at least three. Sandbox only; no keyboard, focus or mouse.
usage: laps_ach.py <build dir> <out dir> [boxes] [hits] [trophy] [aftertrophy]"""
import os
import struct
import subprocess
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import gegner_ach_test as A  # noqa: E402
P, S, T, G = A.P, A.S, A.T, A.G
bad = 0


def check(what, ok, more=""):
    global bad
    bad += not ok
    print("%s %s  %s" % ("ok  " if ok else "FAIL", what, more), flush=True)


def race(g, n, boxes, hits=(), karts=2):
    """A won championship race of n laps against one kart of 200 %; boxes: the laps with every item box, hits: those with a hit on kart 1."""
    g.page(0)
    time.sleep(1.0)
    A.clear_ach(g)
    A.gegner(g, karts=karts, tempo=P.TEMPO_MAX, new=1)
    if hasattr(P, "LAPS_VALUE"):
        A.wi(g, P.LAPS_VALUE, n)
    A.wi(g, P.RESET_VALUES, *P.RESET_DEFAULTS)
    A.wi(g, P.RESET_MARK, P.RESET_MAGIC)
    A.wi(g, 0x28, 3, 3, 3, 3)
    A.wi(g, P.GP_CHAMP_RACE, 0)
    wins, races = S.st_i(g, "wins"), S.st_i(g, "races")
    g.start_time_trial(2, 3, mode=1)
    while g.race_time() < 0.05:
        time.sleep(0.02)
    car = g.car()
    i32 = lambda a: struct.unpack("<i", g.read(a, 4))[0]
    start = (i32(car + P.CAR_LAPS), i32(A.KM["km_lap0"]), i32(P.BOX_LAP))
    g.write(A.KM["km_lapmask"] + 1, bytes([sum(1 << k for k in hits if k)]) * (karts - 1))
    if 0 in hits:
        given = S.st_i(g, "hits_given")
        for _ in range(4):
            S.fire(g, (g.u32(g.u32(g.u32(0x5E8520) + 0x10))), P.PU_BALL)
            time.sleep(1.0)
            if S.st_i(g, "hits_given") > given:
                break
        check("%d laps: the hit in lap 1" % n, S.st_i(g, "hits_given") > given)
    full = g.u32(P.BOX_FULL)
    for lap in range(n):
        g.write(P.BOX_MASK, struct.pack("<I", full if lap in boxes else 0))
        if lap < n - 1:
            g.write(car + P.CAR_LAPS, struct.pack("<i", 3 - n + lap + 1))
            time.sleep(0.3)
    places = g.u32(g.u32(0x5E8520) + 0x48)
    g.write(P.RT_FLAGS, struct.pack("<I", g.u32(P.RT_FLAGS) | P.RT_LASTLAP))      # last at the start of the last lap
    t0 = time.time()
    while time.time() - t0 < 0.4:
        g.write(places, struct.pack("<i", 0))
    g.force_finish((30.0, 30.0, 30.0))
    while time.time() - t0 < 1.5:
        g.write(places, struct.pack("<i", 0))
    time.sleep(1.5)
    got = {k: S.has(g, k) for k in ("rival200", "boxes", "lapshit", "noitems", "perfect", "comeback")}
    check("%d laps: the counters start at %d" % (n, 3 - n), start == (3 - n,) * 3, start)
    check("%d laps: the win and the race count in the statistics" % n, (S.st_i(g, "wins") - wins, S.st_i(g, "races") - races) == (1, 1))
    check("%d laps: Kopf an Kopf %s, Ohne Hilfe" % (n, karts == 2), got["rival200"] == (karts == 2)
          and got["noitems"] == (not g.u32(P.RT_FLAGS) & P.RT_PICKED), got)      # (the test's own shot can count as picked up)
    crashed = g.u32(P.RT_FLAGS) & (P.RT_CRASH | P.RT_HIT)
    check("%d laps: Perfektes Rennen %s" % (n, not crashed), got["perfect"] == (not crashed), "flags %X" % g.u32(P.RT_FLAGS))
    check("%d laps: Aufholjagd %s" % (n, n >= 2), got["comeback"] == (n >= 2), "flags %X" % g.u32(P.RT_FLAGS))
    all_ = lambda x: set(x) >= set(range(n))
    check("%d laps, boxes in %s: Geschenkesammler %s" % (n, sorted(boxes), all_(boxes)), got["boxes"] == all_(boxes))
    enemy = n >= 3 and all_(hits)
    check("%d laps, hits in %s: Erzfeind %s" % (n, sorted(hits), enemy), got["lapshit"] == enemy)


def trophy(g, lap0):
    g.page(0)
    time.sleep(0.5)
    A.wi(g, P.ST["ach"], 0, 0)
    champs = S.st_i(g, "champs")
    A.gegner(g, karts=7)
    A.wi(g, 0x1C, 1)
    A.wi(g, 0x10, 2)
    A.wi(g, 0x24, 1)
    A.wi(g, 0x1FC, 0, 1, 2, 3, 4, 5, 6)
    for name, x in (("km_humans", 1), ("km_n", 7), ("km_pts", 40), ("km_lap0", lap0)):
        if name in A.KM:
            g.write(A.KM[name], struct.pack("<i", x))
    g.write(P.RT_TROPHY, struct.pack("<i", 0))
    g.page(0x1B)
    time.sleep(1.0)
    got = S.has(g, "m150")
    check("the trophy of a championship of %d laps: the achievement of 150 cc, the championship counts" % (3 - lap0),
          got and S.st_i(g, "champs") == champs + 1, (got, S.st_i(g, "champs") - champs))


build, out, parts = sys.argv[1], sys.argv[2], sys.argv[3:] or ["boxes", "hits", "trophy"]
os.makedirs(out, exist_ok=True)
exe = os.path.join(T.GAME, "laps_ach.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"], check=True, stdout=subprocess.DEVNULL)
A.km_addrs(exe)
T.restore()
g = G.Game(exe)
try:
    if "boxes" in parts:
        for n, boxes in ((1, {0}), (1, ()), (2, {0, 1}), (2, {1}), (2, {0}), (3, {0, 1, 2}), (3, {1, 2}), (5, {0, 1, 2, 3, 4}), (5, {2, 3, 4})):
            race(g, n, boxes)
    if "hits" in parts:
        for n, hits in ((1, {0}), (1, ()), (2, {0, 1}), (2, {0}), (3, {0, 1, 2}), (3, {0, 1}), (5, {0, 1, 2, 3, 4}), (5, {0, 1, 2})):
            race(g, n, (), hits, 7)
    if "aftertrophy" in parts:
        g.start_time_trial(2, 3, mode=1)
        time.sleep(2)
        g.force_finish((30.0, 30.0, 30.0))
        time.sleep(3)
    if "trophy" in parts or "aftertrophy" in parts:
        for lap0 in (2, 1, 0, -2):
            trophy(g, lap0)
finally:
    g.kill()
    T.restore()
print("RESULT", "FAIL %d" % bad if bad else "ok")
sys.exit(1 if bad else 0)
