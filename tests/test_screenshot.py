"""The key F12 (payload/screenshot.py): the parts of a PNG file that the exe holds, put together as the code does it."""
import struct
import unittest
import zlib

import helpers  # noqa: F401  (the path to tools/)
from mhk2patch import consts as K
from mhk2patch.payload import screenshot as S
from mhk2patch.texts import TEXTS


def as_the_game(w, h, pixels):
    """The file of a picture (rows of RGB bytes), written step by step like shot_take."""
    size = (3 * w + 6) * h + K.SHOT_EXTRA
    f = bytearray(S.shot_head()[:K.SHOT_ROWS])
    struct.pack_into(">II", f, 16, w, h)
    struct.pack_into(">I", f, K.SHOT_IDAT, size - (K.SHOT_EXTRA - 6))
    struct.pack_into(">I", f, 29, zlib.crc32(f[12:29]))
    adler = 1
    for y, row in enumerate(pixels):
        n = 3 * w + 1
        f += struct.pack("<BHHB", y == h - 1, n, n ^ 0xFFFF, 0) + row
        adler = zlib.adler32(b"\0" + row, adler)
    f += struct.pack(">I", adler)
    f += struct.pack(">I", zlib.crc32(f[K.SHOT_IDAT + 4:]))
    f += struct.pack(">I", 0) + b"IEND" + struct.pack(">I", zlib.crc32(b"IEND"))
    return size, bytes(f)


class Screenshot(unittest.TestCase):
    def test_file(self):
        w, h = 5, 3
        rows = [bytes((x * 7 + y * 31) & 255 for x in range(3 * w)) for y in range(h)]
        size, f = as_the_game(w, h, rows)
        self.assertEqual(len(f), size)
        at, parts = 8, []
        while at < len(f):
            n, kind = struct.unpack_from(">I4s", f, at)
            body = f[at + 8:at + 8 + n]
            self.assertEqual(struct.unpack_from(">I", f, at + 8 + n)[0], zlib.crc32(kind + body), kind)
            parts.append((kind, body))
            at += 12 + n
        self.assertEqual([k for k, _ in parts], [b"IHDR", b"IDAT", b"IEND"])
        self.assertEqual(struct.unpack(">IIBBBBB", parts[0][1]), (w, h, 8, 2, 0, 0, 0))
        self.assertEqual(zlib.decompress(parts[1][1]), b"".join(b"\0" + r for r in rows))

    def test_row_fits_a_stored_block(self):
        self.assertLess(3 * 7680 + 1, 0x10000)                  # (an 8K screen)

    def test_fields_are_free(self):
        self.assertGreater(min(K.SHOT.values()), K.ITEMX_SEL)
        self.assertEqual(K.SHOT["t0_high"], K.SHOT["t0"] + 4)       # 8 bytes of QueryPerformanceCounter
        self.assertEqual(K.SHOT["bits"], K.SHOT["pitch"] + 4)       # D3DLOCKED_RECT

    def test_texts(self):
        for lang, t in TEXTS.items():
            self.assertEqual(len(t["shot"]), 3, lang)
            self.assertIn("F12", t["shot"][0], lang)


if __name__ == "__main__":
    unittest.main()
