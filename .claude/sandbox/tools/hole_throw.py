"""How far and how long a Wurfloch thrown forward flies (1.14), in sandbox time trials (no keyboard,
focus or mouse).

usage: hole_throw.py <build dir> [classes, default 2,4] [throws per class, default 4]

Per class (2 = 150 cc, 4 = 250 cc): a time trial alone on track 2. One forward throw standing on
the grid, then player 1 is driven by the game's computer driver (e2e_race.take_over) and throws
forward every 6 s. The hole's position (+10h) is followed against the race clock until it stops
(it lies where it lands). Printed per throw: the kart's speed, the hole's throw speed relative to
the kart along its way, the flight time (until the hole stops), the hole's distance from the
kart at the throw (ground distance) and how far ahead of the kart it lies when it stops (along the
kart's way, the kart where the hole last moved; negative: the kart had passed it), and whether the thrower was hit (car+29Ch 15 or 24
within 1.5 s).
"""
import math
import os
import struct
import subprocess
import sys
import time

# the sandbox tools: next to this file (its place in the repo), else .claude/sandbox/tools of the current folder
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = HERE if os.path.exists(os.path.join(HERE, "ghostlib.py")) else os.path.abspath(os.path.join(".claude", "sandbox", "tools"))
sys.path.insert(0, TOOLS)
import ghostlib as G
import ghosttest as T
import stats_test as S
import e2e_race as E

P, f32 = S.P, S.f32
CLS = {2: "150 cc", 3: "200 cc", 4: "250 cc"}


def v3(g, va):
    return struct.unpack("<3f", g.read(va, 12))


def clock(g):
    return f32(g, g.u32(0x5E8520) + 0x20)


def throw(g, car):
    g.write(car + 0x31D, b"\x00")
    before = {e[0] for e in S.entries(g) if e[0]}
    S.fire(g, car, P.PU_HOLE)
    t0, e = time.time(), None
    while e is None and time.time() - t0 < 2.0:
        e = next((x for x in S.entries(g) if x[0] and x[1] == P.PU_HOLE and x[0] not in before), None)
        time.sleep(0.002)
    if not e:
        return None
    obj = e[0]
    c0 = clock(g)
    p0 = v3(g, car + 0x10)
    vc = v3(g, car + P.CAR_VELOCITY)
    vh = v3(g, obj + 0x50)
    sp = math.hypot(vc[0], vc[2])
    fwd = (vc[0] / sp, vc[2] / sp) if sp > 1 else None
    last, land, hit, land_c, land_car = None, None, None, c0, p0
    t_start = time.time()
    while time.time() - t_start < 2.0:
        h = v3(g, obj + 0x10)
        c = clock(g)
        anim = struct.unpack("<i", g.read(car + P.CAR_ANIM, 4))[0]
        if anim in (15, 24) and hit is None:
            hit = c - c0
        # landed: the position has not changed for 0.1 s of race clock (several frames)
        if last and math.hypot(h[0] - last[0], h[2] - last[2]) < 1e-3 and abs(h[1] - last[1]) < 1e-3:
            if c - land_c >= 0.1 and land is None:
                land = (land_c, last, land_car)
        else:
            land_c, land_car = c, v3(g, car + 0x10)
        last = h
        time.sleep(0.005)
    if not land:
        return dict(sp=sp, err="did not stop")
    lc, lh, pc = land
    dist = math.hypot(lh[0] - p0[0], lh[2] - p0[2])
    ahead = ((lh[0] - pc[0]) * fwd[0] + (lh[2] - pc[2]) * fwd[1]) if fwd else math.hypot(lh[0] - pc[0], lh[2] - pc[2])
    rel_along = ((vh[0] - vc[0]) * fwd[0] + (vh[2] - vc[2]) * fwd[1]) if fwd else math.hypot(vh[0], vh[2])
    return dict(sp=sp, rel=rel_along, up=vh[1] - vc[1], t=lc - c0, dist=dist, ahead=ahead, hit=hit)


def show(name, what, r):
    if not r:
        print("%-7s %-9s no hole found" % (name, what), flush=True)
    elif "err" in r:
        print("%-7s %-9s kart %5.1f u/s: %s" % (name, what, r["sp"], r["err"]), flush=True)
    else:
        print("%-7s %-9s kart %5.1f u/s | throw +%5.1f along, %4.1f up | flight %.2f s | lands %5.1f u from the throw, "
              "%5.1f u ahead of the kart | %s" % (name, what, r["sp"], r["rel"], r["up"], r["t"], r["dist"], r["ahead"],
                                                  "HIT after %.2f s" % r["hit"] if r["hit"] is not None else "no hit"),
              flush=True)


def main():
    build = sys.argv[1]
    classes = [int(c) for c in (sys.argv[2] if len(sys.argv) > 2 else "2,4").split(",")]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    os.environ.setdefault("E2E_PLANNERS", "8D2000")
    exe = os.path.join(T.GAME, "ht_test.exe")
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    T.restore()
    g = G.Game(exe)
    try:
        for cls in classes:
            name = CLS.get(cls, "cls %d" % cls)
            g.start_time_trial(cls, 2, mode=0)
            while clock(g) < 0.05:
                time.sleep(0.02)
            car = g.car()
            show(name, "standing", throw(g, car))
            E.take_over(g, 0)
            for _ in range(n):
                time.sleep(6.0)
                show(name, "driving", throw(g, car))
            g.page(0)
            time.sleep(1.5)
    finally:
        g.kill()
        T.restore()


if __name__ == "__main__":
    main()
