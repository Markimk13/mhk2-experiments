"""The star behind the name of a medal, as a glyph like the kana (kana_font.py says what the numbers mean): an own drawing, no font needed.

usage: star_font.py            write tools/mhk2patch/star_glyph.py and print the star

The game draws it into each of its fonts when it loads them (payload/font_letters.py); in a text it is the character "*".
"""
import base64
import math
import os

import paths

TABLE = os.path.join(paths.REPO, "tools", "mhk2patch", "star_glyph.py")
WIDE, HIGH = 31, 50                                 # pixels
MIDDLE, OUTER, INNER = 23.5, 11.6, 5.7              # the row of its middle, the points' and the corners' distance from it
ROUND, OUTLINE, SHADE = 0.9, 2.1, 1.4               # how round the points are; the outline beyond that; the darker side (as kana_font.py)
SCALE = 8                                           # samples per pixel and direction
CORNERS = [(WIDE / 2 + r * math.sin(k * math.pi / 5), MIDDLE - r * math.cos(k * math.pi / 5)) for k in range(10) for r in ((OUTER, INNER)[k % 2],)]


def distance(x, y):
    """How far a point is from the star, 0 inside."""
    inside, best = False, 1e9
    for (x0, y0), (x1, y1) in zip(CORNERS, CORNERS[1:] + CORNERS[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            inside = not inside
        t = max(0.0, min(1.0, ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2)))
        best = min(best, math.hypot(x - x0 - t * (x1 - x0), y - y0 - t * (y1 - y0)))
    return 0.0 if inside else best


def pixel(x, y):
    """The number of a pixel, as in kana_font.glyph."""
    fill = line = dark = 0
    for i in range(SCALE):
        for j in range(SCALE):
            px, py = x + (i + 0.5) / SCALE, y + (j + 0.5) / SCALE
            d = distance(px, py)
            line += d <= ROUND + OUTLINE
            if d <= ROUND:
                fill += 1
                dark += distance(px + SHADE, py + SHADE) > ROUND
    fill, line, dark = (round(n * 4 / SCALE ** 2) for n in (fill, line, dark))
    return 8 + fill if fill and dark >= 2 else 4 + fill if fill else line


def pack(rows):
    """Runs over all rows: length - 1 (high half), number."""
    flat, out = [n for row in rows for n in row], bytearray()
    while flat:
        n = next((k for k, v in enumerate(flat[:16]) if v != flat[0]), min(16, len(flat)))
        out.append((n - 1) << 4 | flat[0])
        del flat[:n]
    return bytes(out)


def main():
    rows = [[pixel(x, y) for x in range(WIDE)] for y in range(HIGH)]
    used = [y for y, row in enumerate(rows) if any(row)]
    rows = rows[used[0]:used[-1] + 1]
    assert not any(row[0] or row[-1] for row in rows)
    print("\n".join("".join(" .-+=oxX#oxX#"[n] * 2 for n in row) for row in rows))
    text = base64.b85encode(pack(rows)).decode()
    print("%d wide, rows %d to %d, %d bytes" % (WIDE, used[0], used[-1], len(pack(rows))))
    with open(TABLE, "w", encoding="utf-8", newline="\n") as f:
        f.write('"""The star behind the name of a medal, "*" in a text: written by sandbox/tools/star_font.py. Never edit it by hand."""\n'
                "from base64 import b85decode\n\n# width, first row, number of rows, runs (as KANA_GLYPHS)\n")
        f.write("STAR_GLYPH = (%d, %d, %d, b85decode(\n%s))\n" % (WIDE, used[0], len(rows), "\n".join('    "%s"' % text[k:k + 130] for k in range(0, len(text), 130))))


if __name__ == "__main__":
    main()
