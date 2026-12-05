"""What happens before each flip of a computer kart (ai_race.py csv): for every time the up axis'
y goes below 0 (once until it is above 0.5 again), the state 0.5 s before and at the frame the
kart passes 60 degrees of tilt: speed, throttle, wheels down, the forward axis' y (pitch) and the
side axis' y (roll), the car state, the place (path progress). Then a count by kind:
  pitch  the forward axis' y above 0.5 at 60 degrees tilt (over the nose or the tail)
  roll   the side axis' y above 0.5 (over the side)
  air    no wheel down in the whole 0.5 s before
usage: flip_causes.py <csv> [...] [--list]"""
import csv, math, sys
from collections import defaultdict, Counter

def main():
    files = [f for f in sys.argv[1:] if not f.startswith("--")]
    kinds = Counter(); speeds = Counter(); places = Counter()
    for fn in files:
        rows = defaultdict(list)
        for r in csv.DictReader(open(fn)):
            k = int(r["kart"])
            if k:
                rows[k].append(r)
        for k, rs in rows.items():
            up = False; tilt_at = None
            for i, r in enumerate(rs):
                uy = float(r["uy"])
                if uy < 0.5 and tilt_at is None and not up:
                    tilt_at = i
                if uy > 0.5:
                    tilt_at = None
                if uy < 0 and not up:
                    up = True
                    t = float(r["t"]); j = tilt_at if tilt_at is not None else i
                    b = max(0, j - 100)
                    while b > 0 and float(rs[b]["t"]) > float(rs[j]["t"]) - 0.5:
                        b -= 1
                    rt = rs[j]
                    fy, sy = float(rt["fy"]), float(rt["sy"])
                    win = rs[b:j + 1]
                    air = all(not any(int(x["c%d" % w]) for w in range(4)) for x in win)
                    v0 = math.sqrt(sum(float(rs[b][c]) ** 2 for c in ("vx", "vy", "vz")))
                    kind = ("air-" if air else "") + ("pitch" if abs(fy) >= abs(sy) else "roll") + ("+" if (fy if abs(fy) >= abs(sy) else sy) > 0 else "-")
                    kinds[kind] += 1
                    speeds[min(int(v0 // 20) * 20, 100)] += 1
                    places[(fn.split("_t")[1][:1], round(float(rt["pathprog"]) * 64))] += 1
                    if "--list" in sys.argv:
                        print("%s k%d t %.1f v0 %.0f thr %.2f -> %s fy %.2f sy %.2f cstate %s place %.3f" % (
                            fn[-16:], k, t, v0, float(rs[b]["thr"] or 0), kind, fy, sy, rt["cstate"], float(rt["pathprog"])))
                elif uy > 0.5:
                    up = False
    n = sum(kinds.values())
    print("flips:", n)
    print("kinds:", ", ".join("%s %d" % kv for kv in kinds.most_common()))
    print("speed 0.5 s before (units/s, from):", ", ".join("%d: %d" % kv for kv in sorted(speeds.items())))
    print("places (track, 64ths of the lap) with 3+:", ", ".join("t%s@%d: %d" % (a, b, c) for (a, b), c in places.most_common() if c >= 3))

main()
