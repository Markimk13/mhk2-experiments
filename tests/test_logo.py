"""The word EXPERIMENTS on the logo of the main menu and the loading screens (payload/logo.py)."""
import struct
import unittest

import helpers  # noqa: F401 (sys.path)
from mhk2patch.consts import LOGO_CROP, LOGO_CROPS, LOGO_PICTURES, LOGO_X, LOGO_Y
from mhk2patch.logo_word import LOGO_H, LOGO_PIXELS, LOGO_W
from mhk2patch.payload import build_payload
from mhk2patch.sites import site_patches

BASE = 0x008D6000


class Logo(unittest.TestCase):
    def test_pixels(self):
        self.assertEqual(len(LOGO_PIXELS), LOGO_W * LOGO_H)
        self.assertTrue(any(v >> 4 == 15 and v & 15 == 15 for v in LOGO_PIXELS))   # full yellow
        self.assertTrue(any(v >> 4 == 15 and v & 15 == 0 for v in LOGO_PIXELS))    # full red

    def test_place(self):
        self.assertGreater(LOGO_Y, 222)                     # below the 2
        self.assertEqual(LOGO_X + LOGO_W, 510)              # flush with the logo's right edge
        self.assertGreater(LOGO_Y, 256 * LOGO_CROP)         # sub-menus and credits: cut off
        self.assertGreater(256 * LOGO_CROP, 222)            # ... but nothing of the logo is
        for name, height, x, y in LOGO_PICTURES:
            width = {256: 512, 600: 800}[height]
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


if __name__ == "__main__":
    unittest.main()
