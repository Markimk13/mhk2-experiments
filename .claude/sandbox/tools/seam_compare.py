"""Issue #32: kicks at road seams in ai_race.py recordings, one line per file, to compare two builds.

usage (from .claude/sandbox): py tools/seam_compare.py <NN> <race.csv> [...]      (NN: the level's number, 08)

For every steady step of the computer karts (four steps before with all wheels down, faster than 20): a kick is a turn
of more than 1.5 degrees and a rise of more than 0.03 in one step. "seam steps" are the steady steps that
begin with a front or rear bottom corner of the chassis box 0..6 mm before a seam and -2..12 mm above the
road (seam_kicks.py), "kicked there" how many of them kick. Then what must not change: how far the karts
got (laps), jumps of the place (resets), the share of steady steps with a corner deeper than 2 cm in the
road and the deepest 0.1 %, the share of steps without any wheel down. Kart size 100 % only.
"""
import csv
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seam_kicks as S  # noqa: E402


def main():
    road = S.Road(sys.argv[1])
    for path in sys.argv[2:]:
        rd = csv.reader(open(path))
        ix = {n: i for i, n in enumerate(next(rd))}
        src = ["t", "x", "y", "z", "vx", "vy", "vz", "ux", "uy", "uz", "sx", "sy", "sz", "c0", "c1", "c2", "c3"]
        col, karts, prog = [ix[n] for n in src], {}, {}
        for r in rd:
            karts.setdefault(r[1], []).append(dict(zip(S.COLS, (float(r[i]) for i in col))))
            prog[r[1]] = float(r[ix["prog"]])
        # these recorders read the turn and the wheels (the physics frame) one step ahead of the place (car+10h)
        for k, rows in karts.items():
            karts[k] = [{**b, **{n: a[n] for n in S.COLS[7:]}} for a, b in zip(rows, rows[1:])]
        steady = kicks = at = there = resets = deep = air = n = 0
        cl, dist = [], 0.0
        for k, rows in karts.items():
            if k == "0":
                continue
            dts = sorted(b["t"] - a["t"] for a, b in zip(rows, rows[1:]))
            step = dts[len(dts) // 2]
            lim = 0.6 if step < 0.01 else 1.2
            calm = [False] + [S.turn(a, b) < lim and all(b["c%d" % q] for q in range(4)) and b["t"] - a["t"] < 1.5 * step
                              for a, b in zip(rows, rows[1:])]
            for i in range(8, len(rows) - 4):
                a, b = rows[i - 1:i + 1]
                d = math.dist((a["x"], a["y"], a["z"]), (b["x"], b["y"], b["z"]))
                resets += d > 5 and b["t"] - a["t"] < 4 * step
                dist += min(d, 5)
                n += 1
                air += not any(a["c%d" % q] for q in range(4))
                dt = b["t"] - a["t"]
                v = math.hypot(a["vx"], a["vz"])
                if not all(calm[i - 4:i]) or v < 20 or dt > 1.5 * step:
                    continue
                steady += 1
                kick = S.turn(a, b) > 1.5 and b["y"] - a["y"] - a["vy"] * dt > 0.03
                kicks += kick
                s = any(x[1] < 0.006 and -0.002 < x[2] < 0.012 for x in S.seams(road, a, dt))
                at, there = at + s, there + (s and kick)
                if i % 5 == 0:
                    for p in S.corners(a):
                        g = road.under(p)
                        if g:
                            cl.append(p[1] - g[0])
        cl.sort()
        deep = sum(c < -0.02 for c in cl)
        print("%-28s steady %6d  kicks %4d (%.2f per 1000 steady)  seam steps %4d, kicked there %3d (%4.1f %%)  laps %s  "
              "resets %d  deep %.2f %% (0.1%%: %.3f)  air %.2f %%" % (
                  os.path.basename(path), steady, kicks, 1000 * kicks / max(steady, 1), at, there, 100 * there / max(at, 1),
                  "%.2f" % (sum(v for k, v in prog.items() if k != "0") / max(sum(k != "0" for k in prog), 1)), resets,
                  100 * deep / max(len(cl), 1), cl[len(cl) // 1000] if cl else 0, 100 * air / max(n, 1)), flush=True)


if __name__ == "__main__":
    main()
