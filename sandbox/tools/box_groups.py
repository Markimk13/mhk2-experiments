r"""The item boxes of each track in groups, for the patcher's BOX_GROUPS (Geschenkesammler, 1.13).

usage: box_groups.py            -> prints BOX_GROUPS for tools\patch_200cc.py, and a check

A group is a row of boxes across the road or a single box: boxes closer than LINK units (x, z) to
one of the group, chained. Each group becomes (x, z, r): the middle of its boxes and the largest
distance of a box from it plus MARGIN. Read from work\lNN\objects.txt (the PowerUpElements' "Start
Position"); the V1.1 archive (mhk2-01.dat) has the same boxes on its five tracks (checked
2026-12-03). The check: every box lies within the radius of its own group only.
"""
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(os.path.dirname(HERE), "work")
LINK, MARGIN = 12.0, 1.0


def boxes(track):
    text = open(os.path.join(WORK, "l%02d" % (track + 1), "objects.txt"), encoding="cp1252").read()
    return [(float(x), float(z)) for x, _, z in
            re.findall(r'class PowerUpElement".*?"Start Position" (\S+) (\S+) (\S+)', text, re.S)]


def groups(pts):
    out = []
    for p in pts:
        near = [g for g in out if any(math.dist(p, q) < LINK for q in g)]
        for g in near:
            out.remove(g)
        out.append(sum(near, []) + [p])
    res = []
    for g in out:
        cx, cz = sum(p[0] for p in g) / len(g), sum(p[1] for p in g) / len(g)
        r = max(math.dist((cx, cz), p) for p in g) + MARGIN
        res.append((round(cx, 1), round(cz, 1), math.ceil(r)))
    return sorted(res)


def main():
    print("BOX_GROUPS = (")
    for t in range(8):
        pts = boxes(t)
        gs = groups(pts)
        for p in pts:
            inside = [g for g in gs if math.dist(p, g[:2]) < g[2]]
            assert len(inside) == 1, (t, p, inside)
        print("    (%s),   # track %d: %d boxes" % (", ".join("(%.1f, %.1f, %d)" % g for g in gs), t, len(pts)))
    print(")")


if __name__ == "__main__":
    main()
