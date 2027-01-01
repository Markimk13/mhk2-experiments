"""Numbers of the eight tracks for the track variants (work/all, the unpacked game data; numbers only).

usage: track_tool.py starts <dir>   the "start spline offset" of each track driven the other way: as far before the lap line as on the
                                    original, at least 8 units (from the edges that track_var_live.py writes there with TRACK_GRID=1, variant 0)
       track_tool.py pairs <dir>    how far apart the edges' points are that the game took as opposite each other, per track and variant
       track_tool.py hangs <trace.txt ...>   where karts stood or were set back (TRACK_TRACE=1)
"""
import bisect
import math
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mhk2crypt                                    # noqa: E402

ALL = os.path.join(HERE, "..", "work", "all", "data", "mk2")


def text(level, part, name):
    d = open(os.path.join(ALL, "level%02d" % level, "settings", part, name), "rb").read()
    return (d if b" START" in d or b'"' in d[:200] else mhk2crypt.decrypt(d)).decode("cp1252")


def spline(path):
    d = open(path, "rb").read()
    n = struct.unpack_from("<I", d, 44)[0]
    return [struct.unpack_from("<3f", d, 52 + 12 * i) for i in range(n)]


def edges(level):
    """the two edges of the road in driving direction: street_left / right.spl, else the files "_rev", which the game turns round"""
    o = os.path.join(ALL, "level%02d" % level, "objects")
    rev = "" if os.path.exists(os.path.join(o, "street_left.spl")) else "_rev"
    files = ["street_left%s.spl" % rev, "street_right%s.spl" % rev]
    return [spline(os.path.join(o, f))[::-1 if rev else 1] for f in files], files


def walk(pts, n=8000):
    """n points at even distances round the closed line, and its length"""
    p = pts if math.dist(pts[0], pts[-1]) < 1e-3 else pts + pts[:1]
    s = [0]
    for a, b in zip(p, p[1:]):
        s.append(s[-1] + math.dist(a, b))
    out = []
    for i in range(n):
        x = s[-1] * i / n
        k = min(bisect.bisect_right(s, x) - 1, len(p) - 2)
        f = (x - s[k]) / ((s[k + 1] - s[k]) or 1)
        out.append([p[k][j] + (p[k + 1][j] - p[k][j]) * f for j in range(3)])
    return out, s[-1]


def start_box(level):
    for block in re.split(r"DYNAMIC OBJECT START", text(level, "objects", "objects.txt")):
        if "RotatedBoxArea" in block and re.search(r'"message"\s+"start"', block):
            return [float(v) for v in re.search(r'"position"\s+([-\d. ]+)', block).group(1).split()]


def game_edges(folder, level, variant=0):
    """the two edges as the game has them in a race (thinned out to pairs of points): files of track_var_live.py with TRACK_GRID=1"""
    return [[tuple(map(float, x.split())) for x in open(os.path.join(folder, "L%d_%d_edge%s.txt" % (level, variant, e))).read().splitlines()[1:]][1:-2] for e in ("2C", "30")]


def starts(folder):
    for n in range(1, 9):
        a, b = game_edges(folder, n)
        mid = [[(x + y) / 2 for x, y in zip(p, q)] for p, q in zip(a, b)]
        count = len(mid)

        def at(p):
            p = p % 1 * count
            i = int(p)
            return [x + (p - i) * (y - x) for x, y in zip(mid[i], mid[(i + 1) % count])]
        length = sum(math.dist(mid[i], mid[(i + 1) % count]) for i in range(count))
        box = start_box(n)
        line = min((i / 8000 for i in range(8000)), key=lambda p: math.dist(at(p), box))
        off = float(re.search(r'"start spline offset"\s+([-\d.]+)', text(n, "objects", "objects.txt")).group(1))
        before = max((line - off + .5) % 1 - .5, 8 / length)
        other = (1 - line - before) % 1
        print("track %d: length %.0f, line at %.4f, start at %.4f -> the other way %.4f, %.1f before the line, at (%s)" % (
            n, length, line, off, other, before * length, " ".join("%.0f" % x for x in at(1 - other))))


def pairs(folder):
    for n in range(1, 9):
        for v in range(4):
            if os.path.exists(os.path.join(folder, "L%d_%d_edge2C.txt" % (n, v))):
                w = [math.dist(p, q) for p, q in zip(*game_edges(folder, n, v))]
                print("track %d variant %d: %d pairs, %.0f to %.0f apart" % (n, v, len(w), min(w), max(w)))


def hangs(files):
    """from the traces of track_var_live.py (TRACK_TRACE=1): where the karts stood (seconds) or were set back (times), in squares of 25 units"""
    square = lambda p: (round(p[1] / 25) * 25, round(p[3] / 25) * 25)
    for f in files:
        karts, still, back = {}, {}, {}
        for x in open(f):
            w = x.split()
            karts.setdefault(w[1], []).append((float(w[0]),) + tuple(map(float, w[3:6])))
        for way in karts.values():
            for i in range(20, len(way)):
                a, b, c = way[i - 20], way[i], way[i - 1]
                if b[0] > 8 and math.dist(a[1:], b[1:]) < 2 * (b[0] - a[0]):
                    still[square(b)] = still.get(square(b), 0) + b[0] - c[0]
                if math.dist(c[1:], b[1:]) > 15:
                    back[square(c)] = back.get(square(c), 0) + 1
        top = lambda d, least: ", ".join("(%d, %d) %.0f" % (*k, v) for k, v in sorted(d.items(), key=lambda e: -e[1])[:6] if v > least)
        print("%s  still, s: %s   set back: %s" % (os.path.basename(f), top(still, 4), top(back, 1)))


if __name__ == "__main__":
    if sys.argv[1:2] == ["starts"]:
        starts(sys.argv[2])
    elif sys.argv[1:2] == ["pairs"]:
        pairs(sys.argv[2])
    elif sys.argv[1:2] == ["hangs"]:
        import glob
        hangs([f for a in sys.argv[2:] for f in glob.glob(a)])
    else:
        raise SystemExit(__doc__)
