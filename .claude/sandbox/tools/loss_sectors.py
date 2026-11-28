"""Do the hits fall where a kart reaches the triangles of another world sector? (issue #32)

usage (from .claude/sandbox): py tools/loss_sectors.py <level 01..08> <recording.csv> [...] [--margin 1.5] [--window 0.05] [--min-speed 45]

The exe makes one collision object (an Rwp trilist) per atomic sector of level.bsp (race setup,
loop at 0x408DF0: 0x4D14F0 per sector). So a kart that reaches a sector's triangles gets a new
object to collide with. Here a sector's box is the box of its triangles, grown by --margin.
"Entered" = some sector's box holds the kart at the frame but not at a frame --window seconds
earlier. Compared: the hard hits (sorted as in loss_context.py, which this runs) against every
frame above --min-speed of the same recordings (the base rate).
"""
import argparse
import bisect
import collections
import csv
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rwmesh  # noqa: E402

LINE = re.compile(r"^(\S+)\s+#(\d+) t\s+([\d.]+).*?wall\s+([\d.]+).*?step ([\d.]+).*?kart\s+([\d.]+) jolt\s+([\d.]+) bsp\s+([\d.]+) flush\s+([\d.]+)\s+(-?[\d.]+) lat\s+(-?[\d.]+)\s+\((-?[\d.]+) (-?[\d.]+) (-?[\d.]+)\)")


def sector_boxes(level):
    base = os.path.join(HERE, "..", "work", "l%s" % level, "data", "mk2", "level%s" % level, "objects", "level.bsp")
    boxes = []
    for name, tris in rwmesh.load(os.environ.get("LOSS_BSP") or base):
        if not tris:
            continue
        pts = [v for t in tris for v in t[:3]]
        boxes.append(([min(p[k] for p in pts) for k in range(3)], [max(p[k] for p in pts) for k in range(3)], name))
    return boxes


def inside(box, p, m):
    lo, hi, _ = box
    return all(lo[k] - m <= p[k] <= hi[k] + m for k in range(3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("level")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--margin", type=float, default=1.5)
    ap.add_argument("--window", type=float, default=0.05)
    ap.add_argument("--min-speed", type=float, default=45)
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    boxes = sector_boxes(a.level)
    cells = collections.defaultdict(list)
    for bi, (lo, hi, _) in enumerate(boxes):
        for gx in range(int((lo[0] - a.margin) // 20), int((hi[0] + a.margin) // 20) + 1):
            for gz in range(int((lo[2] - a.margin) // 20), int((hi[2] + a.margin) // 20) + 1):
                cells[(gx, gz)].append(bi)

    def holding(p):
        return {bi for bi in cells.get((int(p[0] // 20), int(p[2] // 20)), ()) if inside(boxes[bi], p, a.margin)}

    out = subprocess.run([sys.executable, os.path.join(HERE, "loss_context.py"), a.level, *a.files, "--list"],
                         capture_output=True, text=True).stdout
    hits = collections.defaultdict(list)
    for line in out.splitlines():
        m = LINE.match(line)
        if not m:
            continue
        f, kn, t, wd, st, kd, jolt, bd, fd = m.group(1), int(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5)), float(m.group(6)), float(m.group(7)), float(m.group(8)), float(m.group(9))
        if jolt < 10:
            continue
        x, y, z = float(m.group(12)), float(m.group(13)), float(m.group(14))
        cat = "flush face" if fd < 1.5 else "collision mesh" if wd < 1.5 else "bsp wall" if bd < 1.5 else "kart" if kd < 3 else "step" if st >= 0.1 else "none"
        hits[f].append((kn, t, (x, y, z), cat))
    res = collections.defaultdict(lambda: [0, 0])
    base = [0, 0]
    for path in a.files:
        karts = collections.defaultdict(list)
        with open(path) as fh:
            for r in csv.DictReader(fh):
                try:
                    karts[int(float(r["kart"]))].append((float(r["t"]), float(r["x"]), float(r["y"]), float(r["z"]),
                                                         math.sqrt(float(r["vx"]) ** 2 + float(r["vy"]) ** 2 + float(r["vz"]) ** 2)))
                except (ValueError, KeyError):
                    pass
        hold = {}
        for kn, rows in karts.items():
            ts = [r[0] for r in rows]
            hs = [holding(r[1:4]) for r in rows]
            hold[kn] = (ts, hs)
            for i, r in enumerate(rows):
                if r[4] < a.min_speed:
                    continue
                j = bisect.bisect_left(ts, r[0] - a.window)
                if j >= i:
                    continue
                base[1] += 1
                if hs[i] - hs[j]:
                    base[0] += 1
        for kn, t, p, cat in hits[os.path.basename(path)[:24]]:
            rows = karts[kn]
            ts, hs = hold[kn]
            i0, i1 = bisect.bisect_left(ts, t - 0.05), bisect.bisect_left(ts, t + 0.35)
            if i1 <= i0:
                continue
            i = min(range(i0, i1), key=lambda k: math.dist(rows[k][1:4], p))
            j = bisect.bisect_left(ts, ts[i] - a.window)
            new = hs[i] - hs[j]
            res[cat][1] += 1
            if new:
                res[cat][0] += 1
            if a.list:
                print("%-12s #%d t %7.2f (%.1f %.1f %.1f) %-14s %s" % (os.path.basename(path)[:12], kn, ts[i], *p, cat,
                      "entered " + ",".join(boxes[b][2] for b in new) if new else ""))
    print("level%s, margin %.1f, window %.2f s: base rate %d of %d frames above %g units/s = %.1f %%"
          % (a.level, a.margin, a.window, base[0], base[1], a.min_speed, 100 * base[0] / max(base[1], 1)))
    for cat, (k, n) in sorted(res.items(), key=lambda kv: -kv[1][1]):
        print("  hard hits, %-15s %3d of %3d entered a sector (%.0f %%)" % (cat, k, n, 100 * k / n))


if __name__ == "__main__":
    main()
