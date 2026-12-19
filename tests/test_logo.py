"""The word EXPERIMENTS on the logo of the main menu and the loading screens (payload/logo.py)."""
import struct
import unittest

import helpers  # noqa: F401 (sys.path)
from mhk2patch.consts import LOGO_CROP, LOGO_CROP_UV, LOGO_CROPS, LOGO_PICTURES, LOGO_PNG_H
from mhk2patch.logo_word import LOGO_H, LOGO_PIXELS, LOGO_W, LOGO_X, LOGO_Y
from mhk2patch.payload import build_payload
from mhk2patch.sites import site_patches

BASE = 0x008D6000


class Logo(unittest.TestCase):
    def test_pixels(self):
        self.assertEqual(len(LOGO_PIXELS), LOGO_W * LOGO_H)
        self.assertTrue(any(v >> 4 == 15 and v & 15 == 15 for v in LOGO_PIXELS))   # full yellow
        self.assertTrue(any(v >> 4 == 15 and v & 15 == 0 for v in LOGO_PIXELS))    # full red

    def test_place(self):
        self.assertGreater(256 * LOGO_CROP, 222)            # sub-menus and credits: the whole logo
        self.assertLessEqual(LOGO_Y + LOGO_H, LOGO_PNG_H)
        self.assertEqual(LOGO_PICTURES[0][2:], (0, LOGO_PNG_H))     # logo.png: only the lower copy gets the word
        for name, height, x, y in LOGO_PICTURES:
            width, height = {256: (512, 512), 600: (800, 600)}[height]
            self.assertLessEqual(len(name), 9)
            self.assertLessEqual(x + LOGO_X + LOGO_W, width)
            self.assertLessEqual(y + LOGO_Y + LOGO_H, height)

    def test_table_and_sites(self):
        code, _, labels = build_payload(BASE, (1.5, 1.6), (1.5, 2.0), version="1.14")
        at = labels["logo_tab"] - BASE
        for i, (name, height, x, y) in enumerate(LOGO_PICTURES):
            row = code[at + 24 * i:at + 24 * i + 24]
            self.assertEqual(row[:12].rstrip(b"\0"), name)
            self.assertEqual(struct.unpack("<3I", row[12:]), (height, x + LOGO_X, y + LOGO_Y))
        self.assertEqual(code[at + 24 * len(LOGO_PICTURES):][:4], b"\0" * 4)
        at = labels["logo_pixels"] - BASE
        self.assertEqual(code[at:at + len(LOGO_PIXELS)], LOGO_PIXELS)
        new = {va: (orig, n) for va, orig, n, _ in site_patches(labels)}
        for va, height, _ in LOGO_CROPS:
            self.assertEqual(struct.unpack("<f", new[va][0][1:])[0], height)
            self.assertEqual(struct.unpack("<f", new[va][1][1:])[0], height * 0.875)
        for va in LOGO_CROP_UV:
            self.assertEqual(struct.unpack("<f", new[va][1][1:])[0], 0.4375)

    def test_slope(self):
        # the word's upper side runs parallel to the 2's lower edge (0.1243, logo_word.py)
        tops = []
        for x in (8, LOGO_W - 12):                          # the flat tops of the E and the S's neighbourhood
            col = [y for y in range(LOGO_H) if LOGO_PIXELS[y * LOGO_W + x] >> 4 >= 8]
            tops.append(col[0])
        self.assertAlmostEqual((tops[0] - tops[1]) / (LOGO_W - 20), 0.1243, delta=0.012)


if __name__ == "__main__":
    unittest.main()
