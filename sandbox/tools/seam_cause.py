"""Issue #32: the kicks of the computer karts in an ai_race.py / seam_tt.py recording by cause, with the
contact code of the build that ran (contact_host.py).

usage (from sandbox): py tools/seam_cause.py <NN> <exe of the build> <race.csv> [...] [--list]
--list prints each false kick: place, triangle, what it asks for, and per edge of it whether it is on, how far the
contact leans over it and how far the nearest point lies outside. FOLD_OFF=1 in the environment:
a build that switches off Sumpf's fold (road_flags).
A kick is as in seam_compare.py. "false" = a contact tilted against its triangle asks for more than 2 cm in
the step before, "real" = only a contact along its triangle's own normal does (a kink or a bump of the
road), "neither" = no contact explains it. The contact tolerance is 1 cm: wider gaps never kick.
"""
import collections
import csv
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bsp_edge_flags as B  # noqa: E402
import contact_host as C  # noqa: E402
import seam_kicks as S  # noqa: E402

SRC = "t x y z vx vy vz ux uy uz sx sy sz c0 c1 c2 c3".split()


def main():
    show = "--list" in sys.argv and not sys.argv.remove("--list")
    lv, exe = sys.argv[1:3]
    T = B.tri_list(os.path.join(C.ROOT, "work", "l" + lv, "data", "mk2", "level" + lv, "objects", "level.bsp"))
    FL, N = B.build(T)
    if os.environ.get("FOLD_OFF"):
        B.fold_off(T, FL)
    g = collections.defaultdict(list)
    for i, (a, b, c, *_) in enumerate(T):
        if N[i] is None:
            continue
        for x in range(int(min(a[0], b[0], c[0]) // 4), int(max(a[0], b[0], c[0]) // 4) + 1):
            for z in range(int(min(a[2], b[2], c[2]) // 4), int(max(a[2], b[2], c[2]) // 4) + 1):
                g[x, z].append(i)
    host = C.Host(exe)

    def needs(r, dt):
        u, s = (r["ux"], r["uy"], r["uz"]), (r["fx"], r["fy"], r["fz"])
        f = C.cross(u, s)
        p = tuple(r[q] + 0.0875 * f[k] for k, q in enumerate("xyz"))
        ids = {j for x in range(int((p[0] - 1.2) // 4), int((p[0] + 1.2) // 4) + 1)
               for z in range(int((p[2] - 1.2) // 4), int((p[2] + 1.2) // 4) + 1) for j in g.get((x, z), ())}
        ids = [j for j in sorted(ids) if all(min(v[k] for v in T[j][:3]) < p[k] + 1.2 and max(v[k] for v in T[j][:3]) > p[k] - 1.2
                                             for k in range(3))][:250]
        out, _ = host.run((f, u, s, p), (0.625, 0.2, 0.555), [(*T[j][:3], N[j], FL[j]) for j in ids], 0.01, 0.05)
        false = real = 0
        why = None
        for j, q in zip(ids, out):
            if q["ok"] and q["q"] and q["n"]:
                need = -C.dot(q["normal"], (r["vx"], r["vy"], r["vz"])) * dt - min(z[3] for z in q["pts"])
                if abs(C.dot(q["normal"], N[j])) < 0.9995:      # -1: the face from behind (a bridge deck has two sides)
                    if need > false:
                        false, why = need, (j, q)
                else:
                    real = max(real, need)
        return false, real, why

    def edges(j, q):
        out = []
        for e in range(3):
            a, b = T[j][e], T[j][(e + 1) % 3]
            o = C.cross([b[k] - a[k] for k in range(3)], N[j])
            o = [v / math.hypot(*o) for v in o]
            out.append("%s lean %+.2f out %+.3f" % ("on " if FL[j] >> (e + 1) & 1 else "off", C.dot(q["normal"], o),
                                                   max(C.dot([p[k] - a[k] for k in range(3)], o) for p in q["pts"])))
        return " | ".join(out)

    for path in sys.argv[3:]:
        K = {}
        for r in csv.DictReader(open(path)):
            if r["kart"] != "0":
                K.setdefault(r["kart"], []).append([float(r[s]) for s in SRC])
        n = collections.Counter()
        for R in K.values():
            rows = [dict(zip(S.COLS, b[:7] + a[7:])) for a, b in zip(R, R[1:])]
            calm = [False] + [S.turn(a, b) < 0.6 and all(b["c%d" % q] for q in range(4)) for a, b in zip(rows, rows[1:])]
            for i in range(8, len(rows) - 4):
                a, b = rows[i - 1:i + 1]
                dt = b["t"] - a["t"]
                if not 0 < dt < 0.0055 or not all(calm[i - 4:i]) or math.hypot(a["vx"], a["vz"]) < 20:
                    continue
                n["steady"] += 1
                if S.turn(a, b) > 1.5 and b["y"] - a["y"] - a["vy"] * dt > 0.03:
                    false, real, why = needs(a, dt)
                    if show and false > 0.02:
                        print("   (%.1f, %.1f, %.1f) v %.0f triangle %d (n.y %.2f) asks %.3f, real %.3f: %s" % (
                            a["x"], a["y"], a["z"], math.hypot(a["vx"], a["vz"]) * 3.6, why[0], N[why[0]][1], false, real, edges(*why)))
                    n["false" if false > 0.02 else "real" if real > 0.02 else "neither"] += 1
        print("%-20s 5 ms steps %6d  kicks: false %3d  real %3d  neither %3d" % (
            os.path.basename(path), n["steady"], n["false"], n["real"], n["neither"]), flush=True)


if __name__ == "__main__":
    main()
