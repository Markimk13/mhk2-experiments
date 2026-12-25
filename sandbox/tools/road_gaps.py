"""Where karts really drive close above an invisible mesh that puts them back (mesh_gaps.py, but only under
the wheels of recorded karts).

usage: road_gaps.py <track folder number 1..8> <recording folder> [...] [--max 0.6]
Every recorded kart with four wheels down and a state other than 15 / 20: the ground of level.bsp under it
and the nearest face below that ground of collision_drop and collision_border (V1.0 and V1.1 data; work/l0N
and work/v11all from datextract.py). Grouped in cells of 24 units: driven places (2 x 2 units), gap.
"""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mesh_gaps as M
W = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "work")


def main():
    mx = M.opt("--max", 0.6); n = int(sys.argv[1]); seen = {}
    files = 0
    for d in sys.argv[2:]:
        for j in glob.glob(os.path.join(d, "**", "*.json"), recursive=True):
            try:
                if not j.endswith("_t%d.json" % (n - 1)): continue
                f = open(j[:-5] + ".csv", encoding="utf-8")
            except OSError: continue
            files += 1
            ix = {c: i for i, c in enumerate(f.readline().strip().split(","))}
            need = [ix[c] for c in ("x", "y", "z", "c0", "c1", "c2", "c3", "cstate")]
            for k, l in enumerate(f):
                if k % 7: continue
                r = l.split(",")
                try: x, y, z, a, b, c, d_, s = [float(r[i]) for i in need]
                except (ValueError, IndexError): continue
                if a and b and c and d_ and s not in (15, 20): seen.setdefault((int(x // 2), int(z // 2)), (x, y, z))
            f.close()
    L = "data/mk2/level%02d/objects" % n
    ground = M.grid(M.tris(os.path.join(W, "l%02d" % n, L, "level.bsp")), 0.6)
    print("level%02d: %d recordings, %d places" % (n, files, len(seen)))
    for base in ("l%02d" % n, "v11all"):
        for kind in ("collision_drop", "collision_border"):
            p = os.path.join(W, base, L, kind + ".dff")
            if not os.path.exists(p): continue
            mesh = M.grid(M.tris(p)); cells = {}
            for x, y, z in seen.values():
                G = [h for h, _ in M.heights(ground, x, z) if y - 1.2 < h < y]
                if not G: continue
                h = max(G); low = [m for m, _ in M.heights(mesh, x, z) if 0 <= h - m <= mx]
                if low: cells.setdefault((int(x // 24), int(z // 24)), []).append((h - max(low), round(x), round(h, 2), round(z)))
            print("  %s %-16s %4d driven places within %.2f" % ("V1.0" if base[0] == "l" else "V1.1", kind, sum(map(len, cells.values())), mx))
            for k, c in sorted(cells.items(), key=lambda e: min(e[1]))[:12]:
                c.sort(); print("      %3d places, gap %.2f (%d %.2f %d), median %.2f" % (len(c), *c[0], c[len(c) // 2][0]))


main()
