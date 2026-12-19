"""Several screenshots of one size on one sheet, to look at them at once (pure Python, no game).
Belongs in .claude/sandbox/tools/. usage: sheet.py <out.png> <columns> <picture.png> [...]"""
import os
import struct
import sys
import zlib


def read_png(path):
    """(width, height, rows of RGB bytes) of an 8-bit RGB / RGBA png."""
    d = open(path, "rb").read()
    at, idat, w = 8, b"", 0
    while at < len(d):
        n, kind = struct.unpack_from(">I4s", d, at)
        if kind == b"IHDR":
            w, h, bits, color = struct.unpack_from(">IIBB", d, at + 8)
            assert bits == 8 and color in (2, 6), path
            bpp = 3 if color == 2 else 4
        elif kind == b"IDAT":
            idat += d[at + 8:at + 8 + n]
        at += 12 + n
    raw, rows, prev = zlib.decompress(idat), [], bytearray(w * bpp)
    for y in range(h):
        line = bytearray(raw[y * (w * bpp + 1) + 1:(y + 1) * (w * bpp + 1)])
        kind = raw[y * (w * bpp + 1)]
        if kind:
            for i in range(len(line)):
                a, b, c = (line[i - bpp] if i >= bpp else 0), prev[i], (prev[i - bpp] if i >= bpp else 0)
                p = a + b - c
                pred = {1: a, 2: b, 3: (a + b) // 2,
                        4: min((abs(p - a), 0, a), (abs(p - b), 1, b), (abs(p - c), 2, c))[2]}[kind]
                line[i] = (line[i] + pred) & 0xFF
        prev = line
        rows.append(bytes(line) if bpp == 3 else b"".join(bytes(line[4 * x:4 * x + 3]) for x in range(w)))
    return w, h, rows


def main():
    out, cols, names = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
    pics = [read_png(n) for n in names]
    w, h = max(p[0] for p in pics), max(p[1] for p in pics)
    data = bytearray()
    for r in range(0, len(pics), cols):
        row = pics[r:r + cols]
        for y in range(h):
            data.append(0)
            for c in range(cols):
                line = row[c][2][y] if c < len(row) and y < row[c][1] else b""
                data += line.ljust(3 * w, b"\x30")
    chunk = lambda k, b: struct.pack(">I", len(b)) + k + b + struct.pack(">I", zlib.crc32(k + b))
    with open(out, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * cols, h * -(-len(pics) // cols), 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(data), 6)) + chunk(b"IEND", b""))
    print("%s: %s" % (os.path.basename(out), ", ".join(os.path.basename(n) for n in names)))


if __name__ == "__main__":
    main()
