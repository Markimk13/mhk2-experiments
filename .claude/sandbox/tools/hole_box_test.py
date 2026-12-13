"""The Wurfloch's speed and the improved karts' item boxes (1.14), in sandbox races (no keyboard,
focus or mouse).

usage: hole_box_test.py <build dir> <out dir> [km base hex, default 8D2000] [parts: hole boxes]

hole: time trial alone, 150 cc, track 2, player 1 driven by the game's computer driver
  (e2e_race.take_over). After 8 s it throws a Wurfloch forward, later one backwards (car+31Dh);
  the hole's velocity (+50h) must be the kart's (car+2B4h) plus HOLE_THROW (19 since 2026-12-13) units/s along the kart and
  10 up; backwards the game's drop (0, -10, 0), whatever the kart's speed. Also once standing
  on the grid.
aim: championship races with six improved computer karts, box aiming on and off (the test writes
  0 into box_aim_lat): per pass of a row of boxes by a computer kart that holds no power-up and
  finds a box there, whether one of the boxes it found (0.008 laps before the row) is gone 0.6 s later (the item itself
  comes later, after the roulette).
behind: the same with aiming off, and on with BOX_AIM_BEHIND 20 and 35 (written at run time);
  also the laps each kart drove in the time.
boxes: championship races with six computer karts, the player standing on the grid, Verbesserte
  Gegner 0 and 6 on the same tracks: the item boxes of the race (km_boxes: count, progress,
  lateral) and how many boxes the computer karts take per minute (a box's +68h going 1 -> 0).
"""
import math
import os
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ghostlib as G
import ghosttest as T
import stats_test as S
import e2e_race as E

P, f32 = S.P, S.f32
CAR_VEL = P.CAR_VELOCITY


def vec(g, va):
    return struct.unpack("<3f", g.read(va, 12))


def fire_hole(g, car, rear):
    g.write(car + 0x31D, b"\x01" if rear else b"\x00")
    before = {e[0] for e in S.entries(g) if e[0]}
    v_car = vec(g, car + CAR_VEL)
    S.fire(g, car, P.PU_HOLE)
    t0, e = time.time(), None
    while e is None and time.time() - t0 < 2.0:
        e = next((x for x in S.entries(g) if x[0] and x[1] == P.PU_HOLE and x[0] not in before), None)
        time.sleep(0.005)
    g.write(car + 0x31D, b"\x00")
    if not e:
        return None
    v_hole = vec(g, e[0] + 0x50)
    v_car2 = vec(g, car + CAR_VEL)
    rel = [h - (a + b) / 2 for h, a, b in zip(v_hole, v_car, v_car2)]
    return v_car, v_hole, rel


def show(out, what, r):
    if not r:
        print("%-22s no hole found" % what, file=out, flush=True)
        return
    v_car, v_hole, rel = r
    sp = math.hypot(v_car[0], v_car[2])
    fwd = (v_car[0] / sp, v_car[2] / sp) if sp > 1 else None
    along = (rel[0] * fwd[0] + rel[2] * fwd[1]) if fwd else float("nan")
    print("%-22s kart %5.1f u/s | hole %5.1f u/s | hole - kart: horizontal %5.1f, along the kart's way %6.1f, up %5.1f"
          % (what, sp, math.hypot(v_hole[0], v_hole[2]), math.hypot(rel[0], rel[2]), along, rel[1]), file=out, flush=True)


def part_hole(g, out):
    g.start_time_trial(2, 2, mode=0)
    cars = [g.car()]
    show(out, "standing, forward", fire_hole(g, cars[0], False))
    time.sleep(1.0)
    show(out, "standing, backwards", fire_hole(g, cars[0], True))
    E.take_over(g, 0)
    for k, rear in enumerate((False, True, False, True)):
        time.sleep(6.0)
        show(out, "driving, %s" % ("backwards" if rear else "forward"), fire_hole(g, cars[0], rear))
    g.page(0)
    time.sleep(1.5)


def boxes_of(g, base):
    at = base
    for name, size in P.KART_MEM:
        if name == "km_box_n":
            n = g.u32(at)
            tab = g.read(at + 4, 12 * n) if n else b""
            return [struct.unpack_from("<Iff", tab, 12 * k) for k in range(n)]
        at += size
    raise SystemExit("no km_box_n")


def part_boxes(g, out, base, tracks=(0, 3, 5, 7), secs=90):
    for track in tracks:
        for improved in (0, 6):
            g.write(g.gp + 0x2E6C, struct.pack("<2i", -125, improved))
            g.write(g.gp + 0x2D94, b"NEWG")
            g.write(g.gp + 0x2D98, b"STDG")
            for i in range(4):                              # a championship takes its track from its list
                g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
            g.write(g.gp + 0x48, struct.pack("<i", 0))
            g.start_time_trial(4, track, mode=1)            # 250 cc, championship race
            time.sleep(0.5)
            bx = boxes_of(g, base)
            if improved == 0:
                print("track %d: %d boxes; progress / lateral: %s" % (
                    track, len(bx), " ".join("%.3f/%.2f" % (p, l) for _, p, l in sorted(bx, key=lambda b: b[1]))),
                    file=out, flush=True)
            state = {b[0]: g.read(b[0] + 0x68, 1)[0] for b in bx}
            taken, t0 = 0, g.race_time()
            while g.race_time() - t0 < secs:
                for b, _, _ in bx:
                    s = g.read(b + 0x68, 1)[0]
                    if state[b] and not s:
                        taken += 1
                    state[b] = s
                time.sleep(0.02)
            mins = (g.race_time() - t0) / 60
            print("track %d, Verbesserte Gegner %d: %d boxes taken in %.1f min (%.1f per minute)"
                  % (track, improved, taken, mins, taken / mins), file=out, flush=True)
            g.page(0)
            time.sleep(1.5)


def lat_va(build, text="road widths beside the line"):
    for line in open(os.path.join(build, "listing.txt"), encoding="utf-8"):
        if text in line:
            return int(line.split(":")[0], 16)
    raise SystemExit("%r not in the listing" % text)


def part_aim(g, out, base, build, tracks=(0, 3, 5, 7), secs=120, behinds=None):
    """behinds: BOX_AIM_BEHIND values to try with aiming on (written at run time); None: on and off."""
    va, vb = lat_va(build), lat_va(build, "to this many behind it")
    for track in tracks:
        for on in (behinds or (True, False)):
            if behinds and on:
                g.write(vb, struct.pack("<f", -on))
            g.write(va, struct.pack("<f", P.BOX_AIM_LAT if on else 0.0))
            g.write(g.gp + 0x2E6C, struct.pack("<2i", -125, 6))
            g.write(g.gp + 0x2D94, b"NEWG")
            g.write(g.gp + 0x2D98, b"STDG")
            for i in range(4):
                g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
            g.write(g.gp + 0x48, struct.pack("<i", 0))
            g.start_time_trial(4, track, mode=1)
            time.sleep(0.5)
            bx = boxes_of(g, base)
            rows = []
            for b, p, _ in sorted(bx, key=lambda b: b[1]):
                if rows and p - rows[-1][0] < 0.01:
                    rows[-1][1].append(b)
                else:
                    rows.append([p, [b]])
            cm = g.u32(0x5E8520)
            cars = [g.u32(g.u32(cm + 0x10) + 4 * k) for k in range(1, 7)]
            prev = {c: f32(g, c + 0x224) for c in cars}
            lap0 = [f32(g, c + 0x220) for c in cars]
            pending, passes, hits = [], 0, 0
            t0 = g.race_time()
            while g.race_time() - t0 < secs:
                now = g.race_time()
                for c in cars:
                    cur = f32(g, c + 0x224)
                    held = struct.unpack("<i", g.read(c + P.CAR_POWERUP, 4))[0]
                    if 0 <= cur - prev[c] < 0.05 and held < 0:
                        for p, row in rows:
                            if prev[c] < p - 0.008 <= cur:
                                there = [b for b in row if g.read(b + 0x68, 1)[0]]
                                if there:
                                    pending.append((now + 0.6, c, tuple(there)))
                    prev[c] = cur
                for x in [x for x in pending if x[0] <= now]:
                    pending.remove(x)
                    passes += 1
                    hits += any(not g.read(b + 0x68, 1)[0] for b in x[2])
                time.sleep(0.01)
            laps = sum(f32(g, c + 0x220) - l0 for c, l0 in zip(cars, lap0)) / len(cars)
            print("track %d, aiming %s: %.3f laps per kart; %d of %d passes took a box (%.0f %%)"
                  % (track, ("on, behind %g" % on) if behinds and on else "on " if on else "off", laps, hits, passes, 100.0 * hits / max(passes, 1)), file=out, flush=True)
            g.page(0)
            time.sleep(1.5)


class Tee:
    def __init__(self, path):
        self.f = open(path, "a", encoding="utf-8")

    def write(self, s):
        sys.stdout.write(s)
        self.f.write(s)

    def flush(self):
        sys.stdout.flush()
        self.f.flush()


def main():
    build, outdir = sys.argv[1], sys.argv[2]
    base = int(sys.argv[3], 16) if len(sys.argv) > 3 and not sys.argv[3].isalpha() else 0x8D2000
    parts = [a for a in sys.argv[3:] if a.isalpha()] or ["hole", "boxes"]
    os.makedirs(outdir, exist_ok=True)
    os.environ["E2E_PLANNERS"] = "%X" % base
    out = Tee(os.path.join(outdir, "result.txt"))
    exe = os.path.join(T.GAME, "hb_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    T.restore()
    g = G.Game(exe)
    try:
        if "hole" in parts:
            part_hole(g, out)
        if "aim" in parts:
            part_aim(g, out, base, build)
        if "behind" in parts:
            part_aim(g, out, base, build, behinds=(0, 20.0, 35.0))
        if "boxes" in parts:
            part_boxes(g, out, base)
    finally:
        g.kill()
        T.restore()


if __name__ == "__main__":
    main()
