"""Letters that the game's menu fonts lack, put together out of its own: a letter plus the accent of another one, ¿ and ¡ turned, Æ and Œ
out of two letters. The patch does the same in the game (payload/font_letters.py) with the places that this tool finds.

usage: font_accents.py --table                    write tools/mhk2patch/font_letters.py: what each new letter is put together of
       font_accents.py <out dir> [letters]        look at them (all that French, Italian, Spanish and Portuguese need)

Writes fnt30px_*.txt, textures8bit\\fnt30px_*.png and look.png. They hold the game's glyphs: keep them in an ignored folder. How the
game reads a font: a picture of all glyphs in a row, three or more empty columns between two (0x48B1F0), and a text file with their characters
in the same order, one byte each (0x48B7D0). It takes loose files (the text not encrypted) only under a name that is not in its archive,
so a test needs a copy of the exe with another folder in "misc\\fonts\\<TP>\\fnt30px_...".
"""
import os
import re
import struct
import sys
import unicodedata
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import datlist
import mhk2crypt
import paths

TABLE = os.path.join(paths.REPO, "tools", "mhk2patch", "font_letters.py")
FONTS = ("white", "orange", "yellow", "redoutline")
LETTERS = "áàâãæçéèêëíìîïñóòôõœúùûüÿ¿¡ÁÀÂÃÆÇÈÊËÍÌÏÑÓÒÔÕŒÚÙÛŸ"
ACCENTS = {"\u0300": "èe", "\u0301": "ée", "\u0302": "êe", "\u0303": "ñn", "\u0308": "üu"}      # where an accent is taken from, and that letter without it


def read_png(data):
    """(width, height, rows of RGBA) of an 8 bit RGBA picture."""
    at, packed = 8, b""
    while at < len(data):
        n, kind = struct.unpack_from(">I4s", data, at)
        if kind == b"IHDR":
            w, h, depth, color = struct.unpack_from(">IIBB", data, at + 8)
            assert (depth, color) == (8, 6)
        elif kind == b"IDAT":
            packed += data[at + 8:at + 8 + n]
        at += 12 + n
    raw, size, before, rows = zlib.decompress(packed), 4 * w, bytearray(4 * w), []
    for y in range(h):
        kind, row = raw[y * (size + 1)], bytearray(raw[y * (size + 1) + 1:(y + 1) * (size + 1)])
        for x in range(size):
            a, b, c = row[x - 4] if x >= 4 else 0, before[x], before[x - 4] if x >= 4 else 0
            pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
            row[x] = (row[x] + (0, a, b, (a + b) // 2, a if pa <= pb and pa <= pc else b if pb <= pc else c)[kind]) & 255
        rows.append(row)
        before = row
    return w, h, rows


def write_png(path, rows):
    part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", len(rows[0]) // 4, len(rows), 8, 6, 0, 0, 0))
                + part(b"IDAT", zlib.compress(b"".join(b"\0" + bytes(r) for r in rows), 9)) + part(b"IEND", b""))


def load(name):
    """({character: its picture as rows}, the font's text file) out of the game's archive."""
    path = paths.game_data()
    with open(path, "rb") as f:
        def entry(which):
            off, size = next((o, n) for e, o, n, _ in datlist.read_index(path)[3] if e.lower() == "data\\mk2\\misc\\fonts\\" + which)
            f.seek(off)
            return f.read(size)
        text = mhk2crypt.decrypt(entry(name + ".txt")).decode("cp1252", "replace")
        w, h, rows = read_png(entry("textures8bit\\" + name + ".png"))
    used, places = [any(r[4 * x + 3] for r in rows) for x in range(w)], []
    for x in range(w):                                        # as 0x48B1F0
        if used[x] and places and x - places[-1][1] < 3:
            places[-1][1] = x + 1
        elif used[x]:
            places.append([x, x + 1])
    chars = re.search("charset ([^\r\n]*)", text)[1]
    assert len(places) == len(chars)
    return {c: [r[4 * a:4 * b] for r in rows] for c, (a, b) in zip(chars, places)}, text


def width(glyph):
    return len(glyph[0]) // 4


def empty(w, h):
    return [bytearray(4 * w) for _ in range(h)]


def ink(glyph, y0=0, y1=999):
    """(left, right, top, bottom) of what is drawn between two rows."""
    ys = [y for y, row in enumerate(glyph) if y0 <= y < y1 and any(row[3::4])]
    xs = [x for x in range(width(glyph)) if any(glyph[y][4 * x + 3] for y in ys)]
    return xs[0], xs[-1] + 1, ys[0], ys[-1] + 1


LOG = []                                                      # the calls of draw: (id of the picture, id of the glyph, dx, dy, y0, y1)


def draw(on, glyph, dx, dy=0, y0=0, y1=999):
    """Draw rows y0..y1 of a glyph over a picture."""
    LOG.append((on, glyph, dx, dy, y0, min(y1, len(glyph))))
    for y in range(max(0, y0), min(len(glyph), y1)):
        for x in range(width(glyph)):
            new, to = glyph[y][4 * x:4 * x + 4], 4 * (x + dx)
            if new[3] and 0 <= y + dy < len(on) and 0 <= x + dx < width(on):
                old = on[y + dy][to:to + 4]
                a, b = new[3] / 255, old[3] / 255 * (1 - new[3] / 255)
                on[y + dy][to:to + 4] = bytes([round((new[k] * a + old[k] * b) / (a + b)) for k in range(3)] + [round(255 * (a + b))])


def accent_end(with_accent, letter):
    """The row below the accent: the darkest one (its outline) above the letter."""
    top = ink(letter)[2]
    light = lambda y: sum(p[3] * sum(p[:3]) // 765 for p in (with_accent[y][k:k + 4] for k in range(0, len(with_accent[y]), 4)))
    return min(range(ink(with_accent)[2] + 4, top + 5), key=lambda y: (light(y), abs(y - top))) + 1


def compose(glyphs, char):
    """The glyph of a character out of the others; None: no way to build it."""
    h = len(glyphs["A"])
    if char in "¿¡":
        turned = [bytearray(b"".join(bytes(row[k:k + 4]) for k in range(len(row) - 4, -1, -4))) for row in reversed(glyphs["?" if char == "¿" else "!"])]
        out = empty(width(turned), h)
        draw(out, turned, 0, ink(glyphs["x"])[2] - ink(turned)[2])
        return out
    if char in "æÆŒ":
        first, second, both = {"æ": ("a", "e", 7), "Æ": ("A", "E", 11), "Œ": ("O", "E", 9)}[char]
        first, second = glyphs[first], glyphs[second]
        out = empty(width(first) + width(second) - both, h)
        draw(out, first, 0)
        draw(out, second, width(first) - both)
        return out
    parts = unicodedata.normalize("NFD", char)
    if char == "Ç":
        low, out = ink(glyphs["c"])[3], empty(width(glyphs["C"]), h)
        draw(out, glyphs["C"], 0)
        draw(out, glyphs["ç"], (width(out) - width(glyphs["ç"])) // 2 + 1, ink(glyphs["C"])[3] - low, low - 3)
        return out
    if len(parts) != 2 or parts[1] not in ACCENTS or parts[0] not in glyphs:
        return None
    letter = glyphs[parts[0]]
    if parts[0] == "i":                                       # without its dot
        letter = empty(width(glyphs["í"]), h)
        draw(letter, glyphs["í"], 0, 0, accent_end(glyphs["í"], glyphs["n"]) - 1)
    source, plain = (glyphs[c] for c in ACCENTS[parts[1]])
    end = accent_end(source, plain)
    left, right, top, _ = ink(source, 0, end)
    a, b, letter_top, _ = ink(letter)
    out = empty(max(width(letter), right - left), h)
    off = (width(out) - width(letter)) // 2
    draw(out, letter, off)
    draw(out, source, max(-left, min(round(off + (a + b - left - right) / 2), width(out) - right)), max(letter_top - ink(plain)[2], -top), 0, end)
    return out


def strip(glyphs, gap=8):
    """All glyphs in a row, as the game wants them."""
    rows = [bytearray(4 * gap) for _ in glyphs[0]]
    for glyph in glyphs:
        for row, part in zip(rows, glyph):
            row += part + bytes(4 * gap)
    return rows


def recipe(glyphs, char):
    """What a new letter is put together of: (its width, ((letter, dx, dy, first row, row behind the last), ...)), "turned" as the first
    row for ¿ and ¡."""
    LOG.clear()
    new, names, parts = compose(glyphs, char), {id(g): c for c, g in glyphs.items()}, {}
    for on, glyph, dx, dy, y0, y1 in LOG:
        if id(glyph) in names or id(glyph) not in parts:
            step = [(names[id(glyph)], dx, dy, y0, y1) if id(glyph) in names else ({"¿": "?", "¡": "!"}[char], dx, dy, "turned", y1)]
        else:                                                 # (the i without its dot, drawn before)
            step = [(c, a + dx, b + dy, p, q) for c, a, b, p, q in parts[id(glyph)]]
        parts.setdefault(id(on), []).extend(step)
    return width(new), tuple(parts[id(new)])


def write_table():
    fonts = {}
    for name in FONTS:
        glyphs, _ = load("fnt30px_" + name)
        fonts[name] = {c: recipe(glyphs, c) for c in LETTERS if c not in glyphs}
    assert fonts["white"] == fonts["orange"] == fonts["yellow"]
    with open(TABLE, "w", encoding="utf-8", newline="\n") as f:
        f.write('''"""The letters that the game's fonts lack and what they are put together of (written by sandbox/tools/font_accents.py --table; no picture of
the font is in here). A letter: its width, then the glyphs drawn over each other: (letter, dx, dy, first row, the row behind the last);
the first row "turned": the whole glyph turned by 180 degrees. The game does it when it loads a font (payload/font_letters.py).
"""
''')
        for const, name, what in (("LETTERS_TEXT", "white", "fnt30px_white, _orange, _yellow: the menu's font"), ("LETTERS_HEADING", "redoutline", "fnt30px_redoutline: the headings")):
            f.write("# %s\n%s = {\n%s}\n" % (what, const, "".join("    \"%s\": %s,\n" % (c, repr(r).replace("'", '"')) for c, r in fonts[name].items())))


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    if sys.argv[1] == "--table":
        return write_table()
    out, letters = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else LETTERS
    os.makedirs(os.path.join(out, "textures8bit"), exist_ok=True)
    look = []
    for name in ("fnt30px_" + f for f in FONTS):
        glyphs, text = load(name)
        new = {c: compose(glyphs, c) for c in letters if c not in glyphs}
        print("%s: %d glyphs, new: %s%s" % (name, len(glyphs), "".join(c for c in new if new[c]), "".join("; no way: " + c for c in new if not new[c])))
        new = {c: g for c, g in new.items() if g}
        write_png(os.path.join(out, "textures8bit", name + ".png"), strip([*glyphs.values(), *new.values()]))
        with open(os.path.join(out, name + ".txt"), "wb") as f:
            f.write(re.sub("charset [^\r\n]*", lambda _: "charset " + "".join([*glyphs, *new]), text).encode("cp1252", "replace"))
        look.append(strip([{**glyphs, **new}[c] for c in letters if c in glyphs or c in new]))
    size = max(len(rows[0]) for rows in look)
    for rows in look:
        for row in rows:
            row += bytes(size - len(row))
            for k in range(0, size, 4):                       # on dark blue
                a = row[k + 3] / 255
                row[k:k + 4] = bytes([round(row[k + n] * a + (40, 60, 120)[n] * (1 - a)) for n in range(3)] + [255])
    write_png(os.path.join(out, "look.png"), [row for rows in look for row in rows])


if __name__ == "__main__":
    main()
