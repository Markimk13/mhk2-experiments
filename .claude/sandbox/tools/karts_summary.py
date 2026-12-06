"""Per kart of an ai_race.py recording (issue #16, more karts): kart number, start and end of the
path progress, laps driven, top and mean speed, put-backs (a jump of more than 4 units), mean
throttle, and the frame rate of the recording.

usage: karts_summary.py <recording.csv> [...]
"""
import collections
import csv
import math
import sys


def main():
    for path in sys.argv[1:]:
        rows = collections.defaultdict(list)
        for r in csv.DictReader(open(path)):
            rows[int(r["kart"])].append(r)
        print(path)
        print("kart knum  start    end  driven  vmax  vmean  resets  thr")
        tot = []
        for k in sorted(rows):
            R = rows[k]
            p0, p1 = float(R[0]["prog"]), float(R[-1]["prog"])
            sp = [math.hypot(float(r["vx"]), float(r["vz"])) for r in R]
            resets = sum(math.dist((float(a["x"]), float(a["z"])), (float(b["x"]), float(b["z"]))) > 4
                         for a, b in zip(R, R[1:]))
            thr = sum(float(r["thr"]) for r in R) / len(R)
            print("%4d %4s  %5.3f  %5.3f  %6.3f  %5.1f  %5.1f  %6d  %4.2f"
                  % (k, R[0]["knum"], p0, p1, p1 - p0, max(sp), sum(sp) / len(sp), resets, thr))
            if k:
                tot.append((p1 - p0, resets))
        t = [float(r["t"]) for r in rows[0]]
        print("computer karts: %d, laps driven mean %.3f, put-backs %d; %d frames in %.1f s (%.0f FPS)"
              % (len(tot), sum(d for d, _ in tot) / len(tot), sum(r for _, r in tot), len(t), t[-1] - t[0],
                 (len(t) - 1) / (t[-1] - t[0])))


if __name__ == "__main__":
    main()
