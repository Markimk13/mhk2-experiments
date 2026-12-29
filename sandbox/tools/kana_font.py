"""The kana for the Japanese texts, out of the free font Dela Gothic One (SIL Open Font License), as glyphs like those of the game's fonts.

usage: kana_font.py <DelaGothicOne-Regular.ttf> --table            write tools/mhk2patch/kana_glyphs.py
       kana_font.py <DelaGothicOne-Regular.ttf> --look <out.png>   look at them, beside the game's own letters (keep that picture out of git)

Needs Pillow. A pixel is a number from 0 to 12, no colour: 0 nothing, 1 to 4 the outline (a quarter to all of it), 5 to 8 a letter's edge to its
inside over the outline, 9 to 12 the same with the darker colour at its right and lower side. The game puts in the colours of each of its fonts
(payload/font_letters.py), taken out of the font's own H.
"""
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "tools")]
import paths                                        # noqa: E402
from mhk2patch.kana import GLYPHS, SIGNS, VOICED                   # noqa: E402

TABLE = os.path.join(paths.REPO, "tools", "mhk2patch", "kana_glyphs.py")
SIZE = 28.5                         # pixels for the font's em
BASE = 34.0                         # the row of the baseline, as that of the game's H
OUTLINE, THIN, SHADE = 2.1, 0.5, 1.4    # pixels: the outline beyond the font's shape; the letter inside it, a little thinner than in the font; the darker side
# The marks ゛ and ゜, drawn larger than in the font, so that they can be read in small texts: the top row, how far beyond the kana's right side, the
# free room around them, the strokes' and the ring's sizes.
MARK_TOP, MARK_OUT, MARK_ROOM = 7.5, 2.5, 1.7
STROKE, STROKE_X, STROKE_Y, STROKE_STEP = 3.0, 1.8, 4.6, 4.7
RING, RING_WIDE = 9.0, 2.9
TOP, BOTTOM = 3, 45                 # rows that a glyph may use
SCALE = 8


def mark_shape(size, right, mark, more=0.0):
    """The picture of ゛ or ゜ with its right side at a column; more: that much larger on all sides."""
    big = Image.new("L", size, 0)
    draw = ImageDraw.Draw(big)
    u = lambda *v: [round(n * SCALE) for n in v]
    if mark == "゛":
        r = STROKE / 2
        for x in (right - r - STROKE_STEP - STROKE_X, right - r - STROKE_X):
            for k in range(33):                           # (a round pen along the stroke)
                cx, cy = x + STROKE_X * k / 32, MARK_TOP + r + STROKE_Y * k / 32
                draw.ellipse(u(cx - r - more, cy - r - more, cx + r + more, cy + r + more), fill=255)
    else:
        draw.ellipse(u(right - RING - more, MARK_TOP - more, right + more, MARK_TOP + RING + more), fill=255)
        if not more:
            draw.ellipse(u(right - RING + RING_WIDE, MARK_TOP + RING_WIDE, right - RING_WIDE, MARK_TOP + RING - RING_WIDE), fill=0)
    return big


def glyph(font, char):
    """(first row, rows of numbers) of a character."""
    char, mark = VOICED.get(char, (char, None))
    left, _, right, _ = font.getbbox(char, anchor="ls")
    edge = int(OUTLINE + 1)
    w = -(-(right - left) // SCALE) + 2 * edge
    mark_right = edge + (right - left) / SCALE + MARK_OUT
    wide = w + (round(MARK_OUT) if mark else 0)
    size = (wide * SCALE, 50 * SCALE)

    def shape(stroke):
        big = Image.new("L", size, 0)
        ImageDraw.Draw(big).text(((w * SCALE - (right - left)) // 2 - left, int(BASE * SCALE)), char, fill=255, font=font, anchor="ls", stroke_width=max(stroke, 0))
        return big.filter(ImageFilter.MinFilter(1 - 2 * stroke)) if stroke < 0 else big
    fill, line = shape(0 if char in SIGNS else -round(THIN * SCALE)), shape(round(OUTLINE * SCALE))
    if mark:
        fill = ImageChops.add(ImageChops.subtract(fill, mark_shape(size, mark_right, mark, MARK_ROOM)), mark_shape(size, mark_right, mark))
        line = ImageChops.lighter(line, mark_shape(size, mark_right, mark, OUTLINE + THIN))
    move = -round(SHADE * SCALE)                          # dark: what is outside when it moves down and to the right
    dark = ImageChops.subtract(fill, ImageChops.offset(fill, move, move))
    fill, line, dark = (big.resize((wide, 50), Image.BOX) for big in (fill, line, dark))
    rows = []
    for y in range(50):
        row = []
        for x in range(wide):
            f, o, d = (round(m.getpixel((x, y)) * 4 / 255) for m in (fill, line, dark))
            row.append(8 + f if f and d >= 2 else 4 + f if f else o)
        rows.append(row)
    used = [y for y, row in enumerate(rows) if any(row)]
    assert TOP <= used[0] and used[-1] < BOTTOM, (char, used[0], used[-1])
    return used[0], rows[used[0]:used[-1] + 1]


def pack(rows):
    """Runs over all rows: length - 1 (high half), number."""
    flat, out = [n for row in rows for n in row], bytearray()
    while flat:
        n = next((k for k, v in enumerate(flat[:16]) if v != flat[0]), min(16, len(flat)))
        out.append((n - 1) << 4 | flat[0])
        del flat[:n]
    return bytes(out)


def main():
    if len(sys.argv) < 3 or sys.argv[2] not in ("--table", "--look"):
        raise SystemExit(__doc__)
    font = ImageFont.truetype(sys.argv[1], round(SIZE * SCALE))
    glyphs = {c: glyph(font, c) for c in GLYPHS}
    print("%d glyphs, %d bytes, widest %d, rows %d to %d" % (len(glyphs), sum(4 + len(pack(r)) for _, r in glyphs.values()), max(len(r[0]) for _, r in glyphs.values()),
                                                             min(y for y, _ in glyphs.values()), max(y + len(r) for y, r in glyphs.values()) - 1))
    if sys.argv[2] == "--table":
        with open(TABLE, "w", encoding="utf-8", newline="\n") as f:
            f.write('''"""The kana of the Japanese texts as glyphs, written by sandbox/tools/kana_font.py --table (what the numbers mean: there). Never edit it by hand.

Drawn from the font Dela Gothic One, Copyright 2020 The Dela Gothic Project Authors (https://github.com/syakuzen/DelaGothic), under the
SIL Open Font License, Version 1.1. These glyphs are a modified version of it, under the same license: OFL.txt beside this file.
"""
from base64 import b85decode

# character: (width, first row, number of rows, runs: length - 1 in the high half, the pixels' number in the low half)
KANA_GLYPHS = {c: (w, y, h, b85decode(runs)) for c, w, y, h, runs in (
''')
            import base64
            for c, (y, rows) in glyphs.items():
                f.write('    ("%s", %d, %d, %d,\n' % (c, len(rows[0]), y, len(rows)))
                text = base64.b85encode(pack(rows)).decode()
                f.write("\n".join('     "%s"' % text[k:k + 130] for k in range(0, len(text), 130)) + "),\n")
            f.write(")}\n")
        return
    import font_accents as F
    out = []
    lines = sys.argv[4:] or ["Mixを えらぶ 200 cc", "レースを はじめる", "ゲームモード", "せってい", "がぎぐ ぱぴぷ ヴァイオリン"]
    for name in F.FONTS:
        own, _ = F.load("fnt30px_" + name)
        h = own["H"]
        color = lambda x: tuple(h[28][4 * x:4 * x + 3])
        line, light, shade = color(1), color(6), color(9)
        mix = lambda a, b, k: tuple(round(a[i] + (b[i] - a[i]) * k / 4) for i in range(3)) + (255,)
        colors = [(0, 0, 0, 0)] + [line + (round(255 * k / 4),) for k in (1, 2, 3, 4)] + [mix(line, light, k) for k in (1, 2, 3, 4)] + [mix(line, shade, k) for k in (1, 2, 3, 4)]
        for text in lines:
            im, x = Image.new("RGBA", (900, 50), (40, 60, 120, 255)), 6
            for c in text:
                if c == " ":
                    x += 12
                    continue
                if c in glyphs:
                    y0, rows = glyphs[c]
                    g = Image.new("RGBA", (len(rows[0]), 50))
                    for y, row in enumerate(rows):
                        for i, n in enumerate(row):
                            g.putpixel((i, y0 + y), colors[n])
                else:
                    g = Image.frombytes("RGBA", (F.width(own[c]), 50), b"".join(map(bytes, own[c])))
                im.alpha_composite(g, (x, 0))
                x += g.width - 3
            out.append(im)
    small = [im.resize((450, 25), Image.BILINEAR) for im in out[:len(lines)]]
    sheet = Image.new("RGB", (900, 50 * len(out) + 25 * len(small)))
    for k, im in enumerate(out):
        sheet.paste(im.convert("RGB"), (0, 50 * k))
    for k, im in enumerate(small):
        sheet.paste(im.convert("RGB"), (0, 50 * len(out) + 25 * k))
    sheet.save(sys.argv[3])


if __name__ == "__main__":
    main()
