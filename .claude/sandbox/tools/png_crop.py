"""Crop and enlarge a part of several PNG pictures into one strip, without PIL (the sandbox's
Python has none). Belongs in .claude/sandbox/tools/. Reads 8-bit RGB / RGBA PNGs (the pictures of
optest.shot), writes RGB. Also importable: read(path) -> (w, h, bytes per pixel, rows), write(path,
w, h, pixels).

usage: png_crop.py <out.png> <x0,y0,x1,y1> <k> <picture> [picture ...]
  (each picture's box x0..x1, y0..y1, k times larger, side by side; for example the HUD's item
  icon of items_special.py's glow pictures: 0,0,100,100 3)
"""
import zlib, struct, sys
def read(p):
    d = open(p, 'rb').read(); pos = 8; idat = b''; w = h = 0
    while pos < len(d):
        n, t = struct.unpack('>I4s', d[pos:pos+8]); body = d[pos+8:pos+8+n]; pos += 12 + n
        if t == b'IHDR': w, h, bd, ct = struct.unpack('>IIBB', body[:10])
        elif t == b'IDAT': idat += body
    bpp = {2: 3, 6: 4}[ct]; raw = zlib.decompress(idat); st = w * bpp; rows = []; prev = bytearray(st); i = 0
    for y in range(h):
        f = raw[i]; line = bytearray(raw[i+1:i+1+st]); i += 1 + st
        for x in range(st):
            a = line[x-bpp] if x >= bpp else 0; b = prev[x]; c = prev[x-bpp] if x >= bpp else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b) & 255
            elif f == 3: line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                pp = a + b - c; pa, pb, pc = abs(pp-a), abs(pp-b), abs(pp-c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(bytes(line)); prev = line
    return w, h, bpp, rows
def write(p, w, h, px):
    raw = b''.join(b'\0' + bytes(c for xy in row for c in xy) for row in px)
    chunk = lambda t, b: struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
    open(p, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))
def crop_strip(out, files, box, k):
    x0, y0, x1, y1 = box; tiles = []
    for f in files:
        w, h, bpp, rows = read(f)
        tiles.append([[tuple(rows[y][x*bpp:x*bpp+3]) for x in range(x0, x1) for _ in range(k)] for y in range(y0, y1) for _ in range(k)])
    W = (x1 - x0) * k; H = (y1 - y0) * k; gap = 6
    px = [sum(([(255, 255, 255)] * gap + t[y] for t in tiles), []) for y in range(H)]
    write(out, len(px[0]), H, px)
if __name__ == '__main__':
    out, box, k = sys.argv[1], tuple(int(v) for v in sys.argv[2].split(',')), int(sys.argv[3])
    crop_strip(out, sys.argv[4:], box, k)
