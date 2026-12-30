r"""Routes for the computer karts (their shortcuts, issue #47): other ways than the track's own line.

usage: route_build.py <spec.json> [out.inc]        writes geo_routes.inc (or out.inc) and prints the routes
       route_build.py --show [file.inc]

spec.json: a list of routes, each {"name", "track" 0..7, "chance" 0..1, "vmin", "vmax" (0: any), "caution" 0..1 (what the
first place takes off the chance in the last lap), "chance_clear", "caution_clear" (once at most two movable things stand on it; 0: as
before), "largest", "smallest" (the kart in percent, 0: any), "behind" (1: never for the first third of the field), "tmax", perhaps "checks" {point: speed} (1..127 the
least speed there, 128 + v the highest; else the kart goes back to the normal way), and the way:
  "points": [[x, y, z, speed], ...]  or
  "run": [recording, t0, t1]}        (a race_recorder.py CSV: kart 0 between two race times)
The way starts on the road before the shortcut and must run on for 50 units after the place where the normal
driver takes over ("end": units along the way; without it 50 units before its last point). "entry" is the
progress car+224h of the first point; with a run it comes from the recording.
The format is described in geo_driver.asm ("Routes"): points every 5 units, x y z in 1/32 unit, 2 * speed.
"""
import csv
import json
import math
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from mhk2patch.consts import size_code, size_pct

OUT = os.path.join(HERE, "geo_routes.inc")
STEP = 5.0
HEADER = 24
TAIL = 50.0                      # the planner looks 9 nodes * 5 units ahead


def from_run(path, t0, t1):
    rows = []
    with open(path) as f:
        for r in csv.DictReader(f):
            if r["kart"] == "0" and t0 <= float(r["t"]) <= t1:
                rows.append(r)
    pts = [(float(r["x"]), float(r["y"]), float(r["z"]), math.sqrt(sum(float(r[k]) ** 2 for k in ("vx", "vy", "vz")))) for r in rows]
    return pts, float(rows[0]["pathprog"])


def resample(pts, step=STEP):
    """points [x, y, z, speed] -> one every `step` units along the way, smoothed 1 2 1"""
    out, need = [tuple(pts[0])], step
    for a, b in zip(pts, pts[1:]):
        seg = math.dist(a[:3], b[:3])
        pos = 0.0
        while seg - pos >= need:
            pos += need
            t = pos / seg
            out.append(tuple(a[c] + (b[c] - a[c]) * t for c in range(4)))
            need = step
        need -= seg - pos
    return [out[0]] + [tuple((out[i - 1][c] + 2 * out[i][c] + out[i + 1][c]) / 4 for c in range(4)) for i in range(1, len(out) - 1)] + [out[-1]]


def encode(route, exact=False):
    """exact: the points as they are (a decoded route). Otherwise they are resampled and smoothed, which cuts the bends a little
    each time: a narrow bend that worked fails after two or three rounds of decode and encode"""
    pts = [tuple(p) for p in route["points"]] if exact else resample(route["points"])
    assert 14 <= len(pts) <= 255, (route["name"], len(pts))
    end = route.get("end", (len(pts) - 1) * STEP - TAIL)
    assert end + TAIL <= (len(pts) - 1) * STEP + 0.01, "%s: the way must run on %g units behind its end" % (route["name"], TAIL)
    b256 = lambda key, std=0.0: min(255, int(round(256 * route.get(key, std))))
    blob = struct.pack("<4B3f8B", route["track"], len(pts), b256("chance", 1 / 3), int(route.get("vmin", 0)), route["entry"], route["tmax"], end,
                       int(route.get("vmax", 0)), b256("caution"), b256("chance_clear"), b256("caution_clear"),
                       size_code(route.get("largest", 0)), route.get("behind", 0), size_code(route.get("smallest", 0)), 0)
    checks = {int(k): v for k, v in route.get("checks", {}).items()}
    assert not checks or exact, "the checks belong to points: exact only"
    for k, (x, y, z, v) in enumerate(pts):
        assert max(abs(x), abs(y), abs(z)) < 1023
        blob += struct.pack("<3h2B", *(int(round(32 * c)) for c in (x, y, z)), max(2, min(254, int(round(2 * v)))), checks.get(k, 0))
    return blob


def decode(blob):
    out, p = [], 0
    while p + HEADER <= len(blob) and blob[p + 1]:
        track, n, chance, vmin, entry, tmax, end, vmax, caution, chance2, caution2, largest, behind, smallest = struct.unpack_from("<4B3f7B", blob, p)
        pts = [struct.unpack_from("<3h2B", blob, p + HEADER + 8 * i) for i in range(n)]
        out.append(dict(track=track, chance=chance / 256, vmin=vmin, entry=entry, tmax=tmax, end=end, vmax=vmax,
                        caution=caution / 256, chance_clear=chance2 / 256, caution_clear=caution2 / 256, largest=size_pct(largest), behind=behind, smallest=size_pct(smallest),
                        points=[(x / 32, y / 32, z / 32, v / 2) for x, y, z, v, _ in pts],
                        checks={k: q[4] for k, q in enumerate(pts) if q[4]}))
        p += HEADER + 8 * n
    return out


def read_inc(path=OUT):
    blob = bytearray()
    for line in open(path):
        if line.strip().startswith("db"):
            blob += bytes(int(x) for x in line.strip()[2:].split(","))
    return bytes(blob)


def load_spec(path):
    routes = json.load(open(path))
    for r in routes:
        if "run" in r:
            r["points"], entry = from_run(os.path.expandvars(r["run"][0]), r["run"][1], r["run"][2])
            r.setdefault("entry", entry)
    return routes


def write_inc(path, routes, exact=False):
    with open(path, "w", newline="\n") as f:
        f.write("; generated by route_build.py; do not edit by hand\n; per route a header (track, points, chance, least speed; entry, most seconds, end; highest speed, caution, chance and caution when the way is free, largest kart, 1 = not the first third, smallest kart) and its points\n")
        for r in routes:
            blob = encode(r, exact)
            f.write("; track %d %s\n" % (r["track"], r["name"]))
            for k in range(0, len(blob), 32):
                f.write("    db  " + ", ".join("%d" % x for x in blob[k:k + 32]) + "\n")


def main():
    a = sys.argv[1:]
    if a[0] != "--show":
        write_inc(a[1] if len(a) > 1 else OUT, load_spec(a[0]))
    path = a[1] if len(a) > 1 else OUT
    blob = read_inc(path)
    print("%s: %d bytes" % (path, len(blob)))
    for r in decode(blob):
        v = [p[3] for p in r["points"]]
        print("  track %d  entry %.4f  %3d points, end %.0f, chance %.2f caution %.2f (clear %.2f %.2f), size %d to %d %%, behind %d, entry %d..%d, at most %.1f s, speed %.0f..%.0f, from (%.0f %.0f %.0f) to (%.0f %.0f %.0f)"
              % (r["track"], r["entry"], len(v), r["end"], r["chance"], r["caution"], r["chance_clear"], r["caution_clear"], r["smallest"], r["largest"], r["behind"], r["vmin"], r["vmax"], r["tmax"], min(v), max(v), *r["points"][0][:3], *r["points"][-1][:3]))


if __name__ == "__main__":
    main()
