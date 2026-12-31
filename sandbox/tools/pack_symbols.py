"""The symbols of the level packs and of the months (1.14, issue #45) as one picture with an opacity per pixel: own drawings, nothing else needed.

usage: pack_symbols.py [preview.png]      write tools/mhk2patch/pack_symbols.py; with a file name also a picture of the 18 tiles in their colours

A symbol is a list of shapes in a box of 100 x 100 (y down), each drawn over the ones before it: a function (x, y) -> inside?, and its opacity, 0 cuts
a hole. The game shows them white over a tile in the pack's colour (THEMES in consts/challenges.py). The picture (payload/themes.py makes it when the
game asks for its texture): THEME_CELLS cells of 64 x 64, eight in a row, and the same cells once more in 32 x 32 below them, for the small tile.
"""
import base64
import math
import os
import struct
import sys
import zlib

import paths

sys.path.insert(0, os.path.join(paths.REPO, "tools"))
from mhk2patch import consts as c

TABLE = os.path.join(paths.REPO, "tools", "mhk2patch", "pack_symbols.py")
SAMPLES = 6                                         # per pixel and direction, at 64 x 64


def poly(*points):
    def inside(x, y):
        hit = False
        for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
            if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
                hit = not hit
        return hit
    return inside


def line(x0, y0, x1, y1, wide):
    dx, dy = x1 - x0, y1 - y0
    n = dx * dx + dy * dy or 1

    def inside(x, y):
        t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / n))
        return math.hypot(x - x0 - t * dx, y - y0 - t * dy) <= wide / 2
    return inside


def path(points, wide):
    parts = [line(*p, *q, wide) for p, q in zip(points, points[1:])]
    return lambda x, y: any(part(x, y) for part in parts)


def oval(x0, y0, rx, ry=None, turn=0):
    ry, s, k = ry or rx, math.sin(math.radians(turn)), math.cos(math.radians(turn))
    return lambda x, y: (((x - x0) * k + (y - y0) * s) / rx) ** 2 + (((y - y0) * k - (x - x0) * s) / ry) ** 2 <= 1


def box(x0, y0, x1, y1, r=0):
    return lambda x, y: x0 <= x <= x1 and y0 <= y <= y1 and math.hypot(max(x0 + r - x, x - x1 + r, 0), max(y0 + r - y, y - y1 + r, 0)) <= max(r, 1e-9)


def lens(x0, y0, x1, y1, wide):
    """A leaf from one tip to the other."""
    d = math.hypot(x1 - x0, y1 - y0)
    r = (d * d / 4 + wide * wide / 4) / wide
    mx, my, ux, uy = (x0 + x1) / 2, (y0 + y1) / 2, (y0 - y1) / d, (x1 - x0) / d
    k = r - wide / 2
    return lambda x, y: math.hypot(x - mx - ux * k, y - my - uy * k) <= r and math.hypot(x - mx + ux * k, y - my + uy * k) <= r


def turned(shapes, deg, x0=50, y0=50):
    s, k = math.sin(math.radians(deg)), math.cos(math.radians(deg))
    turn = lambda f: lambda x, y: f(x0 + (x - x0) * k + (y - y0) * s, y0 + (y - y0) * k - (x - x0) * s)
    return [(turn(f), v) for f, v in shapes]


def curve(p0, p1, p2, n=12):
    return [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * e for a, b, e in zip(p0, p1, p2)) for t in (k / n for k in range(n + 1))]


def flag():
    top = [(30 + 56 * t, 17 + 7 * math.sin(2 * math.pi * t)) for t in (k / 16 for k in range(17))]
    return [(line(25, 12, 25, 92, 8), 1), (poly(*top, *((x, y + 42) for x, y in reversed(top))), 1)]


def flask():
    return [(line(37, 11, 63, 11, 9), 1), (poly((40, 11), (60, 11), (60, 38), (86, 82), (80, 91), (20, 91), (14, 82), (40, 38)), 1),
            (poly((47, 16), (53, 16), (53, 41), (62, 57), (38, 57), (47, 41)), 0), (oval(41, 74, 5), 0), (oval(57, 68, 4), 0), (oval(60, 81, 3.5), 0)]


def barbell():
    side = [(box(17, 22, 31, 78, 5), 1), (box(4, 34, 14, 66, 4), 1)]
    return [(line(8, 50, 92, 50, 9), 1), *side, *((lambda x, y, f=f: f(100 - x, y), v) for f, v in side)]


def rocket():
    left, right = curve((50, 3), (31, 20), (34, 66)), curve((50, 3), (69, 20), (66, 66))
    fin = poly((32, 44), (15, 64), (17, 82), (35, 69))
    return turned([(fin, 1), (lambda x, y: fin(100 - x, y), 1), (poly(*left, *reversed(right)), 1), (oval(50, 33, 8.5), 0),
                   (box(34, 68, 66, 72), 0), (poly((38, 74), (62, 74), (50, 98)), 0.8)], 38)


def tornado():
    return [(line(*p, 11), 1) for p in ((14, 13, 86, 13), (22, 30, 78, 30), (34, 47, 76, 47), (42, 64, 66, 64), (46, 80, 56, 80))] + [(oval(47, 93, 4), 1)]


def tree():
    return [(box(43, 80, 57, 96), 1), *((poly((50, t), (50 + w, b), (50 - w, b)), 1) for t, w, b in ((4, 21, 34), (20, 30, 58), (40, 39, 84)))]


def flake():
    arm = [(line(50, 50, 50, 7, 7), 1), (path([(36, 13), (50, 26), (64, 13)], 6), 1), (path([(39, 29), (50, 39), (61, 29)], 5), 1)]
    return [s for k in range(6) for s in turned(arm, 60 * k)]


def snowman():
    return [(oval(50, 71, 26, 25), 1), (oval(50, 47, 20), 0), (oval(50, 38, 18), 1), (box(30, 20, 70, 25, 2), 0), (box(28, 15, 72, 22, 3), 1), (box(37, 4, 63, 18, 2), 1),
            (oval(43, 36, 3), 0), (oval(57, 36, 3), 0), (poly((49, 41), (62, 45), (49, 47)), 0), (oval(50, 65, 3.2), 0), (oval(50, 78, 3.2), 0),
            (line(27, 63, 8, 46, 5), 1), (line(73, 63, 92, 46, 5), 1)]


def sprout():
    return [(path(curve((50, 90), (52, 70), (50, 46)), 8), 1), (lens(51, 52, 8, 20, 27), 1), (lens(50, 62, 93, 22, 30), 1), (line(43, 45, 24, 31, 3.5), 0), (line(59, 52, 78, 36, 3.5), 0)]


def flower():
    petals = [(oval(50 + 27 * math.sin(math.radians(72 * k)), 50 - 27 * math.cos(math.radians(72 * k)), 19), 1) for k in range(5)]
    return petals + [(oval(50, 50, 15), 0), (oval(50, 50, 9), 1)]


def butterfly():
    wing = [(oval(27, 32, 25, 20, 35), 1), (oval(32, 69, 20, 15, -40), 1), (oval(25, 31, 9, 6.5, 35), 0), (oval(31, 70, 6, 4.5, -40), 0)]
    half = wing + [(path(curve((49, 26), (46, 10), (36, 6)), 4), 1)]
    return half + [(lambda x, y, f=f: x > 50 and f(100 - x, y), v) for f, v in half] + [(line(50, 28, 50, 78, 15), 0), (line(50, 28, 50, 80, 8), 1)]


def cherry():
    return [(path(curve((28, 66), (34, 32), (62, 12)), 6), 1), (path(curve((70, 70), (72, 38), (62, 12)), 6), 1), (lens(61, 13, 17, 17, 18), 1), (oval(28, 73, 21), 1), (oval(71, 76, 21), 1),
            (oval(20, 66, 6, 4, -40), 0), (oval(63, 69, 6, 4, -40), 0)]


def sun():
    ray = poly((50, 2), (58, 21), (42, 21))
    return [s for k in range(8) for s in turned([(ray, 1)], 45 * k)] + [(oval(50, 50, 24), 1)]


def ice():
    cone = poly((25, 50), (75, 50), (50, 98))
    return [(oval(33, 37, 17), 1), (oval(67, 37, 17), 1), (oval(50, 21, 18), 1), (box(22, 42, 78, 53, 5), 1), (box(20, 53, 80, 57), 0), (lambda x, y: y > 57 and cone(x, y), 1),
            (line(38, 57, 60, 82, 3.5), 0), (line(62, 57, 40, 82, 3.5), 0)]


def apple():
    return [(oval(35, 60, 25, 31), 1), (oval(65, 60, 25, 31), 1), (box(38, 40, 62, 84), 1), (poly((41, 28), (59, 28), (50, 42)), 0), (path(curve((50, 38), (50, 22), (44, 8)), 6), 1),
            (lens(53, 22, 82, 7, 14), 1), (oval(24, 53, 5, 10, 15), 0)]


def leaf():
    half = [(50, 4), (57, 20), (67, 14), (64, 38), (76, 26), (80, 34), (94, 31), (88, 46), (95, 51), (74, 67), (77, 75), (53, 71)]
    return [(poly(*half, *((100 - x, y) for x, y in reversed(half[1:]))), 1), (line(50, 66, 50, 94, 6), 1), (line(50, 30, 50, 68, 3), 0), (line(50, 62, 76, 44, 3), 0), (line(50, 62, 24, 44, 3), 0)]


def rain():
    return [(oval(30, 42, 19), 1), (oval(53, 30, 23), 1), (oval(74, 43, 17), 1), (box(28, 38, 76, 61, 8), 1), *((line(x, 72, x - 9, 93, 7), 1) for x in (33, 54, 75))]


def tile():
    return [(box(2, 2, 98, 98, 18), 1)]


def fade():
    """The band at the race start: full in the middle, away to both ends."""
    return None


def bolt():
    return [(poly((60, 3), (20, 56), (46, 56), (36, 97), (80, 40), (54, 40), (70, 3)), 1)]


# In the order of THEMES: the packs 1 to 6, January to December; then the tile and the band
SYMBOLS = (flag, flask, barbell, bolt, rocket, tornado, flake, snowman, sprout, flower, butterfly, cherry, sun, ice, apple, leaf, rain, tree, tile, fade)


def cell(shapes, size):
    """size x size opacities 0..15."""
    if shapes is None:
        ramp = lambda x: min(1.0, min(x + 0.5, size - x - 0.5) / (size * 0.15))
        return [[round(15 * ramp(x)) for x in range(size)] for _ in range(size)]
    n = SAMPLES * 64 // size
    rows = []
    for py in range(size):
        row = []
        for px in range(size):
            total = 0
            for sy in range(n):
                y = (py + (sy + 0.5) / n) * 100 / size
                for sx in range(n):
                    x = (px + (sx + 0.5) / n) * 100 / size
                    for f, v in reversed(shapes):
                        if f(x, y):
                            total += v
                            break
            row.append(round(15 * total / n / n))
        rows.append(row)
    return rows


def pack(flat):
    """Runs: length - 1 (high half; 15: a byte with the rest follows), opacity."""
    out, k = bytearray(), 0
    while k < len(flat):
        n = 1
        while k + n < len(flat) and n < 271 and flat[k + n] == flat[k]:
            n += 1
        out += bytes([(n - 1) << 4 | flat[k]]) if n < 16 else bytes([0xF0 | flat[k], n - 16])
        k += n
    return bytes(out)


def png(name, wide, rows):
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    with open(name, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", wide, len(rows), 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(b"".join(b"\0" + bytes(v for p in row for v in p) for row in rows))) + chunk(b"IEND", b""))


def preview(name, big, small):
    """The 18 tiles, six in a row, at 64 pixels and at 32 and 18 beside them."""
    wide, high = 6 * 150 + 10, 3 * 90 + 10
    out = [[(58, 54, 50)] * wide for _ in range(high)]

    def draw(k, x0, y0, size, cells, inner):
        src = len(cells[0])
        for of, at, side, colour in ((18, 0, size, c.THEMES[k]), (k, (size - inner) // 2, inner, (255, 255, 255))):
            step = src / side
            for y in range(side):
                for x in range(side):
                    ys = range(int(y * step), max(int((y + 1) * step), int(y * step) + 1))
                    xs = range(int(x * step), max(int((x + 1) * step), int(x * step) + 1))
                    v = sum(cells[of][b][a] for b in ys for a in xs) / len(ys) / len(xs) / 15
                    row = out[y0 + at + y]
                    row[x0 + at + x] = tuple(round(o + (n - o) * v) for o, n in zip(row[x0 + at + x], colour))
    for k in range(18):
        x, y = 10 + 150 * (k % 6), 10 + 90 * (k // 6)
        draw(k, x, y, 80, big, 64)
        draw(k, x + 90, y, 40, small, 32)
        draw(k, x + 90, y + 50, 20, small, 16)
    png(name, wide, out)


def main():
    big, small = ([cell(f(), size) for f in SYMBOLS] for size in (64, 32))
    assert len(SYMBOLS) == c.THEME_CELLS
    flat = [0] * (c.THEME_W * c.THEME_H)
    for cells, size, top in ((big, 64, 0), (small, 32, c.THEME_SMALL_Y)):
        for k, rows in enumerate(cells):
            x, y = k % (c.THEME_W // size) * size, top + k // (c.THEME_W // size) * size
            for j, row in enumerate(rows):
                flat[(y + j) * c.THEME_W + x:(y + j) * c.THEME_W + x + size] = row
    data = pack(flat)
    text = base64.b85encode(data).decode()
    print("%d bytes" % len(data))
    with open(TABLE, "w", encoding="utf-8", newline="\n") as f:
        f.write('"""The symbols of the level packs and the months, an opacity per pixel: written by sandbox/tools/pack_symbols.py. Never edit it by hand."""\n'
                "from base64 import b85decode\n\n# THEME_W x THEME_H pixels in runs: length - 1 (high half; 15: a byte with the rest follows), opacity 0..15\n")
        f.write("PACK_SYMBOLS = b85decode(\n%s)\n" % "\n".join('    "%s"' % text[k:k + 150] for k in range(0, len(text), 150)))
    if len(sys.argv) > 1:
        preview(sys.argv[1], big, small)


if __name__ == "__main__":
    main()
