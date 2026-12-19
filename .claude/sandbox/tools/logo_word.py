"""Draw the word EXPERIMENTS under the logo's 2 and write it as tools/mhk2patch/logo_word.py.

The letters are drawn here, from polygons and arcs: no font, no picture of the game.

usage: logo_word.py [preview.ppm]     (the preview: 4x, on a brown ground)
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = os.path.join(ROOT, "tools", "mhk2patch", "logo_word.py")
H = 15.0                # height of a letter in pixels of logo.png (512 x 256)
T = 0.27                # thickness of a stroke, in letter heights
EDGE = 2.2              # width of the red outline
SPACE = 0.17            # between two letters, in letter heights
SS = 6                  # samples per pixel and axis
RED, YELLOW = (205, 22, 14), (255, 243, 0)


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def arc(cx, cy, rx, ry, a0, a1, t, n=24):       # a bent stroke; angles in degrees, y down
    out, inn = [], []
    for i in range(n + 1):
        w = math.radians(a0 + (a1 - a0) * i / n)
        out.append((cx + (rx + t / 2) * math.cos(w), cy + (ry + t / 2) * math.sin(w)))
        inn.append((cx + (rx - t / 2) * math.cos(w), cy + (ry - t / 2) * math.sin(w)))
    return out + inn[::-1]


def letter(c):
    """(width, polygons) in a box of height 1, y down."""
    t, h = T, 0.235                             # h: the horizontal strokes are a little thinner
    if c == "E":
        return 0.68, [rect(0, 0, t, 1), rect(0, 0, .68, h), rect(0, .5 - h / 2, .62, .5 + h / 2), rect(0, 1 - h, .68, 1)]
    if c == "X":
        s = .36
        return 0.98, [[(0, 0), (s, 0), (.98, 1), (.98 - s, 1)], [(.98 - s, 0), (.98, 0), (s, 1), (0, 1)]]
    if c in "PR":
        r = .31 - h / 2
        polys = [rect(0, 0, t, 1), rect(t / 2, 0, .42, h), rect(t / 2, .62 - h, .42, .62), arc(.42, .31, r, r, -90, 90, h)]
        if c == "R":
            polys.append([(.28, .55), (.60, .55), (.84, 1), (.50, 1)])
        return (.84 if c == "R" else .75), polys
    if c == "I":
        return t, [rect(0, 0, t, 1)]
    if c == "M":
        return 1.08, [rect(0, 0, t, 1), rect(1.08 - t, 0, 1.08, 1), [(0, 0), (.30, 0), (.54, .42), (.54, .82)],
                      [(1.08, 0), (.78, 0), (.54, .42), (.54, .82)]]
    if c == "N":
        return 0.90, [rect(0, 0, t, 1), rect(.90 - t, 0, .90, 1), [(0, 0), (.30, 0), (.90, 1), (.60, 1)]]
    if c == "T":
        return 0.76, [rect(0, 0, .76, h), rect(.38 - t / 2, 0, .38 + t / 2, 1)]
    if c == "S":
        ry, rx = (.5 + h / 2) / 2 - h / 2, .22
        y0, y1 = h / 2 + ry, 1 - h / 2 - ry
        return 0.72, [arc(.36, y0, rx, ry, -25, -270, h), arc(.36, y1, rx, ry, -90, 155, h)]
    raise ValueError(c)


def inside(poly, x, y):
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def draw(word):
    """(width, height, bytes): per pixel the high nibble = opacity, the low one = red 0 .. yellow 15."""
    polys, x = [], 0.0
    for c in word:
        w, ps = letter(c)
        polys += [[((px + x) * H + EDGE, py * H + EDGE) for px, py in p] for p in ps]
        x += w + SPACE
    width, height = math.ceil((x - SPACE) * H + 2 * EDGE), math.ceil(H + 2 * EDGE)
    W, HH = width * SS, height * SS
    fill = [bytearray(W) for _ in range(HH)]
    for p in polys:
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        for j in range(max(0, int(min(ys) * SS) - 1), min(HH, int(max(ys) * SS) + 2)):
            for i in range(max(0, int(min(xs) * SS) - 1), min(W, int(max(xs) * SS) + 2)):
                if not fill[j][i] and inside(p, (i + .5) / SS, (j + .5) / SS):
                    fill[j][i] = 1
    r = EDGE * SS
    disc = [(dx, dy) for dy in range(-int(r), int(r) + 1) for dx in range(-int(r), int(r) + 1) if dx * dx + dy * dy <= r * r]
    wide = [bytearray(W) for _ in range(HH)]
    for j in range(HH):
        for i in range(W):
            if fill[j][i] and not (0 < i < W - 1 and 0 < j < HH - 1 and fill[j][i - 1] and fill[j][i + 1]
                                   and fill[j - 1][i] and fill[j + 1][i]):
                for dx, dy in disc:
                    if 0 <= i + dx < W and 0 <= j + dy < HH:
                        wide[j + dy][i + dx] = 1
            elif fill[j][i]:
                wide[j][i] = 1
    out = bytearray()
    for y in range(height):
        for x in range(width):
            f = sum(sum(fill[y * SS + k][x * SS:(x + 1) * SS]) for k in range(SS))
            o = sum(sum(wide[y * SS + k][x * SS:(x + 1) * SS]) for k in range(SS))
            alpha = round(15 * o / SS ** 2)
            out.append(alpha << 4 | (round(15 * f / o) if alpha else 0))
    return width, height, bytes(out)


def main():
    width, height, pix = draw("EXPERIMENTS")
    lines = ['"""The word EXPERIMENTS of the logo, written by .claude/sandbox/tools/logo_word.py.',
             "", "Never edit it by hand. One byte per pixel: the high nibble is the opacity, the low nibble the",
             'colour from LOGO_RED (0) to LOGO_YELLOW (15).', '"""', "",
             '__all__ = ["LOGO_H", "LOGO_PIXELS", "LOGO_RED", "LOGO_W", "LOGO_YELLOW"]', "", "",
             "LOGO_W, LOGO_H = %d, %d" % (width, height), "LOGO_RED, LOGO_YELLOW = %r, %r" % (RED, YELLOW),
             "LOGO_PIXELS = bytes.fromhex("]
    hx = pix.hex()
    lines += ['    "%s"' % hx[i:i + 110] for i in range(0, len(hx), 110)]
    lines[-1] += ")"
    with open(OUT, "w", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("%d x %d, %d bytes -> tools/mhk2patch/logo_word.py" % (width, height, len(pix)))
    if len(sys.argv) > 1:
        k, img = 4, bytearray()
        for y in range(height * k):
            for x in range(width * k):
                v = pix[y // k * width + x // k]
                for c in range(3):
                    s = RED[c] + (YELLOW[c] - RED[c]) * (v & 15) / 15
                    b = (70, 55, 30)[c]
                    img.append(round(b + (s - b) * (v >> 4) / 15))
        with open(sys.argv[1], "wb") as f:
            f.write(b"P6 %d %d 255\n" % (width * k, height * k) + img)


if __name__ == "__main__":
    main()
