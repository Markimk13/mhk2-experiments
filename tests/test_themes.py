"""The symbols and colours of the level packs and the months (payload/themes.py, 1.14, #45)."""
import unittest

import helpers  # noqa: F401 (sys.path)
from mhk2patch import consts as c, model
from mhk2patch.pack_symbols import PACK_SYMBOLS


def light(rgb):
    part = [v / 255 / 12.92 if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in rgb]
    return 0.2126 * part[0] + 0.7152 * part[1] + 0.0722 * part[2]


def pixels():
    """The picture as theme_image makes it."""
    out, k = bytearray(), 0
    while k < len(PACK_SYMBOLS):
        n, v = PACK_SYMBOLS[k] >> 4, PACK_SYMBOLS[k] & 15
        k += 1
        if n == 15:
            n += PACK_SYMBOLS[k]
            k += 1
        out += bytes([v]) * (n + 1)
    return out


class Themes(unittest.TestCase):
    def test_theme_of_a_level(self):
        self.assertEqual([model.challenge_theme(n) for n in (0, 1, 8, 9, 16, 17, 48)], [-1, 0, 0, 1, 1, 2, 5])
        january = 2027 * 12
        self.assertEqual([model.challenge_theme(january + k << c.LV_MONTH_ID | n) for k, n in ((0, 1), (0, 24), (1, 1), (11, 24), (12, 1))], [6, 6, 7, 17, 6])
        self.assertEqual({model.challenge_theme(model.challenge_level_id(n, january)) for n in range(1, c.LV_ALL + 1)}, {*range(6), 6, 17})

    def test_colours(self):
        self.assertEqual(len(c.THEMES), c.LV_LEVELS // 8 + 12)
        self.assertEqual(len(set(c.THEMES)), len(c.THEMES))
        for rgb in c.THEMES:                                             # (large white text with a black outline: 3 to 1)
            self.assertGreater(1.05 / (light(rgb) + 0.05), 3.0, rgb)

    def test_picture(self):
        """Every cell has something in it, no symbol touches its cell's edge, the large and the small ones."""
        flat = pixels()
        self.assertEqual(len(flat), c.THEME_W * c.THEME_H)
        self.assertEqual(len(c.THEMES), c.THEME_BAND)
        for size, top in ((64, 0), (32, c.THEME_SMALL_Y)):
            for k in range(c.THEME_CELLS):
                x, y = k % (c.THEME_W // size) * size, top + k // (c.THEME_W // size) * size
                rows = [flat[(y + j) * c.THEME_W + x:(y + j) * c.THEME_W + x + size] for j in range(size)]
                self.assertEqual(max(map(max, rows)), 15, (size, k))
                if k < c.THEME_BAND:
                    self.assertFalse(any(rows[0]) or any(rows[-1]) or any(r[0] or r[-1] for r in rows), (size, k))
        self.assertLessEqual(c.THEME_SMALL_Y + 64, c.THEME_H)

    def test_name(self):
        """No picture of the game begins with these four letters (theme_image takes every such name)."""
        self.assertEqual(len(c.THEME_PICTURE), 8)
        self.assertFalse(any(name.startswith(c.THEME_PICTURE[:4].encode()) for name, *_ in c.LOGO_PICTURES))


if __name__ == "__main__":
    unittest.main()
