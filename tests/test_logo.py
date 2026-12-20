"""The word EXPERIMENTS on the logo of the main menu and the loading screens, EXP on the small logo (payload/logo.py)."""
import struct
import unittest

import helpers  # noqa: F401 (sys.path)
from mhk2patch import logo_word
from mhk2patch.consts import (LOGO_COPIES, LOGO_CROP, LOGO_CROP_UV, LOGO_CROPS, LOGO_PICTURES, LOGO_PNG_H,
                              LOGO_PLAIN_PAGES, LOGO_UV_CALL, LOGO_UV_SMALL_CALL)
from mhk2patch.logo_word import LOGO_H, LOGO_PIXELS, LOGO_W
from mhk2patch.payload import build_payload
from mhk2patch.sites import site_patches

BASE = 0x008D6000
WORDS = ("LOGO", "LOGO_EXP")


def word(name):
    return [getattr(logo_word, name + k) for k in ("_X", "_Y", "_W", "_H", "_PIXELS")]


class Logo(unittest.TestCase):
    def test_pixels(self):
        for name in WORDS:
            _, _, w, h, pix = word(name)
            self.assertEqual(len(pix), w * h)
            self.assertTrue(any(v >> 4 == 15 and v & 15 == 15 for v in pix))   # full yellow
            self.assertTrue(any(v >> 4 == 15 and v & 15 == 0 for v in pix))    # full red

    def test_place(self):
        self.assertGreater(256 * LOGO_CROP, 222)            # credits: the whole logo
        self.assertEqual(LOGO_COPIES & (LOGO_COPIES - 1), 0)    # a power of two
        for name in WORDS:
            x, y, w, h, _ = word(name)
            self.assertLessEqual(y + h, LOGO_PNG_H)         # within its copy
            self.assertLessEqual(x + w, 512)
            self.assertGreater(y + h, 256 * LOGO_CROP)
        self.assertGreater(logo_word.LOGO_EXP_H, 1.15 * LOGO_H)     # the small logo is shown at half size
        # logo.png: EXP into copy 1 (then it is LOGO_COPIES times as high), EXPERIMENTS into copy 2
        self.assertEqual(LOGO_PICTURES[0], (b"logo.png", LOGO_PNG_H, 0, LOGO_PNG_H, "LOGO_EXP"))
        self.assertEqual(LOGO_PICTURES[1], (b"logo.png", LOGO_COPIES * LOGO_PNG_H, 0, 2 * LOGO_PNG_H, "LOGO"))
        for name, height, x, y, w in LOGO_PICTURES[2:]:
            self.assertEqual((height, w), (600, "LOGO"))
            self.assertLessEqual(len(name), 9)
            self.assertLessEqual(x + logo_word.LOGO_X + LOGO_W, 800)
            self.assertLessEqual(y + logo_word.LOGO_Y + LOGO_H, 600)

    def test_table_and_sites(self):
        code, _, labels = build_payload(BASE, (1.5, 1.6), (1.5, 2.0), version="1.14")
        at = labels["logo_tab"] - BASE
        offset = {"LOGO": 0, "LOGO_EXP": len(LOGO_PIXELS)}
        for i, (name, height, x, y, w) in enumerate(LOGO_PICTURES):
            wx, wy, ww, wh, _ = word(w)
            row = code[at + 32 * i:at + 32 * i + 32]
            self.assertEqual(row[:12].rstrip(b"\0"), name)
            self.assertEqual(struct.unpack("<4I2H", row[12:]), (height, x + wx, y + wy, offset[w], ww, wh))
        self.assertEqual(code[at + 32 * len(LOGO_PICTURES):][:4], b"\0" * 4)
        at = labels["logo_pixels"] - BASE
        both = LOGO_PIXELS + logo_word.LOGO_EXP_PIXELS
        self.assertEqual(code[at:at + len(both)], both)
        new = {va: (orig, n) for va, orig, n, _ in site_patches(labels)}
        for va, height, _ in LOGO_CROPS:
            self.assertEqual(struct.unpack("<f", new[va][0][1:])[0], height)
            self.assertEqual(struct.unpack("<f", new[va][1][1:])[0], height * 0.875)
        for va in LOGO_CROP_UV:
            self.assertEqual(struct.unpack("<f", new[va][1][1:])[0], 224 / 1024)
        for va, label in ((LOGO_UV_CALL, "logo_uv"), (LOGO_UV_SMALL_CALL, "logo_uv_small")):
            self.assertEqual(new[va][1][0], 0xE8)
            self.assertEqual(va + 5 + struct.unpack("<i", new[va][1][1:5])[0], labels[label])
        self.assertNotIn(0x0041114A, new)                   # the small logo's rectangle stays as it was
        self.assertEqual(len(LOGO_PLAIN_PAGES), 5)
        self.assertTrue(all(page < 0x80 for page in LOGO_PLAIN_PAGES))      # cmp eax,imm8

    def test_slope(self):
        # the word's upper side runs parallel to the 2's lower edge (0.1243, logo_word.py)
        tops = []
        for x in (8, LOGO_W - 12):                          # the flat tops of the E and the S's neighbourhood
            col = [y for y in range(LOGO_H) if LOGO_PIXELS[y * LOGO_W + x] >> 4 >= 8]
            tops.append(col[0])
        self.assertAlmostEqual((tops[0] - tops[1]) / (LOGO_W - 20), 0.1243, delta=0.012)
        x, y, w, h, pix = word("LOGO_EXP")              # EXP: the tops of the E and the P
        tops = [[r for r in range(h) if pix[r * w + c] >> 4 >= 8][0] for c in (10, w - 16)]
        self.assertAlmostEqual((tops[0] - tops[1]) / (w - 26), 0.1243, delta=0.02)


if __name__ == "__main__":
    unittest.main()
