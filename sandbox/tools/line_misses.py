r"""Passes of the start line beside or above the start box, over many recordings of race_recorder.py.

usage: line_misses.py <recordings\data> [--last N] [--dat mhk2-originals\data\mhk2-00.dat]

For every kart of the N newest recordings (default 60): each crossing of the box's plane within NEAR units of its centre
(other parts of the road cross the plane farther away) that is outside the box of the original game. "over": above it
(counts since 1.14, `start_box` in payload/laps.py), "beside": past its side.
"""
import argparse
import csv
import glob
import json
import os
import start_box

NEAR = 60


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--last", type=int, default=60)
    ap.add_argument("--dat", default=os.path.join(start_box.HERE, "..", "..", "mhk2-originals", "data", "mhk2-00.dat"))
    a = ap.parse_args()
    files = sorted(glob.glob(os.path.join(a.folder, "*.csv")))[-a.last:]
    passes = 0
    for path in files:
        try:
            with open(os.path.splitext(path)[0] + ".json") as f:
                track = json.load(f)["track"]
        except OSError:
            continue
        pos, rot, size = start_box.start_boxes(a.dat, track)[0]
        loc, prev = start_box.to_local(pos, rot), {}
        with open(path) as f:
            rows = csv.reader(f)
            head = next(rows, None)
            if not head:
                continue
            t, k, x = head.index("t"), head.index("kart"), head.index("x")
            for r in rows:
                if len(r) < len(head):
                    continue
                q = loc([float(v) for v in r[x:x + 3]])
                p, prev[r[k]] = prev.get(r[k]), q
                if p is None or p[2] * q[2] >= 0 or abs(q[0]) > NEAR or abs(p[2] - q[2]) > 10:
                    continue
                passes += 1
                side, over = abs(q[0]) > size[0] / 2, q[1] > size[1] / 2
                if side or over or q[1] < -size[1] / 2:
                    print(f"{os.path.basename(path)} track {track} kart {r[k]:>2} t {float(r[t]):7.2f} across {q[0]:6.1f} height {q[1]:6.1f} "
                          f"{'beside ' if side else ''}{'over' if over else ''}")
    print(f"{len(files)} recordings, {passes} passes")


if __name__ == "__main__":
    main()
