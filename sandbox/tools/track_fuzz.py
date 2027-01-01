"""Broken and absurd track files through the code of the track variants, without the game: no write outside its memory, no endless loop, every
number in the changed files finite.

usage: track_fuzz.py [seconds] [seed]"""
import math
import os
import random
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import track_host as H          # noqa: E402
import track_tool as T          # noqa: E402

NUMBERS = ["0", "-1", "1e30", "-1e30", "1e-30", "99999999999999999999", "nan", "inf", "-", ".", "--5", "1.2.3", "0x10", "", "\"", "\"\"", "abc", "1,5", "ä", "\0", "\xff" * 300]
NAMES = ["Fog", "Ambient Light", "Level Settings", "Track Path", "Start Box", "PowerUpElement_2", "", "x" * 400]
KEYS = ["color", "density", "Color", "start spline offset", "position", "parameters", "count", "size", "rotation"]


def line(r):
    c = r.choice(["track", "name", "reverse", "mirror", "height", "gravity", "hill", "ramp", "box", "body", "obstacle", "remove", "set", "what", ""])
    n = lambda: r.choice(NUMBERS) if r.random() < .3 else "%g" % r.uniform(-400, 400)
    if c in ("set", "remove"):
        c += " " + " ".join(r.choice(['"%s"', "%s", '"%s']) % r.choice(x) for x in ((NAMES, KEYS) if c == "set" else (NAMES,)))
    return c + "".join(r.choice([" ", "  ", "\t"]) + n() for _ in range(r.randrange(12)))


def main():
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 40
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    r, t0, runs, most = random.Random(seed), time.time(), 0, 0
    files = {n: T.text(n, "objects", "objects.txt").encode("cp1252") for n in range(1, 9)}
    while time.time() - t0 < secs:
        level, rows = r.randrange(1, 9), r.choice([3, 20, 200, 3000])
        text = "mhk2 track 1" + r.choice(["\r\n", "\n"]) + "".join(line(r) + r.choice(["\r\n", "\n", "\r\n\r\n"]) for _ in range(rows))
        text = text[:r.choice([len(text), 65535, r.randrange(len(text))])]
        a = time.time()
        shape = H.Shape(level, 0, 0, 100, text)
        out = H.settings(files[level], shape, 1)
        for _ in range(20):
            p = H.point(shape, [r.uniform(-400, 400) for _ in range(3)])
            if not all(math.isfinite(v) for v in p):
                raise SystemExit("FAIL a point is not finite: %r\n%r" % (p, text[:2000]))
        bad = re.search(rb"(?i)[ \t](nan|-?inf|-?1\.#)", out) and not re.search(r"(?i)nan|inf", text)
        most = max(most, time.time() - a)
        if bad or H.lib().h_faults():
            open(os.path.join(H.OUT, "fuzz.txt"), "w", encoding="latin-1", errors="replace", newline="").write(text)
            raise SystemExit("FAIL %s, file %s" % ("a number" if bad else "a write outside", os.path.join(H.OUT, "fuzz.txt")))
        runs += 1
    print("ok: %d files, seed %d, the slowest %.2f s" % (runs, seed, most))


if __name__ == "__main__":
    main()
