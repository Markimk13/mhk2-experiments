"""The best time of each driver (1.14, #45): the store's names, the line top right, its place in the patched exe."""
import re
import unittest

import helpers
from mhk2patch import consts as C
from mhk2patch.texts import text_overrides

EXE = helpers.original_exe()


class Store(unittest.TestCase):
    def test_names(self):
        """No name is one that another tool or the patch takes for something else: mhk2_manager reads every "phantom-" file."""
        names = [C.STR_DR_FILE, C.STR_DR_FMT % (800000, 19, 6), C.STR_DR_CUR % 6]
        self.assertEqual(len(set(names)), 3)
        for name in names:
            self.assertTrue(name.startswith("data\\Phantom\\driver"), name)
            self.assertLess(len(name), 64)                     # the buffer on the stack
        others = (C.STR_CHL_FILE, C.STR_LV_FILE, C.STR_LV_FMT, C.STR_LV_FMT_MONTH, C.STR_CHAL_FMT, C.STR_TP_FMT, C.STR_TPR_FILE)
        self.assertFalse([o for o in others if o.startswith("data\\Phantom\\driver")])

    def test_fields(self):
        size = C.KM_SIZE
        self.assertEqual(size["km_drv"], 4 * C.CHARS + 8)      # the times, a byte per driver behind them
        self.assertEqual(size["km_cudrv"], 4 * C.CHARS)
        self.assertEqual(size["km_drent"], C.CHL_ENTRY)


class Line(unittest.TestCase):
    def test_texts(self):
        for lang in ("de", "en"):
            texts = dict(text_overrides(lang, "1.14", lines_only=True))
            rows = [texts[C.TXT_DR_HUD + k] for k in range(C.CHARS)]
            self.assertEqual(len(set(rows)), C.CHARS)
            for row in rows:
                scale, name = re.fullmatch(r"<scale (0\.\d+)>(.*)</scale>", row).groups()
                self.assertLessEqual(float(scale) * len(name), 4.5, row)      # "Schneemann" at 0.5 ran into the time

    def test_heights(self):
        """The rows are 20 apart; with gold the best time is at 40 and the driver's at 60."""
        self.assertEqual(C.DR_ROW, 80.0)

    @unittest.skipUnless(EXE, "no original exe on this PC (sandbox/local.json)")
    def test_site(self):
        with open(EXE, "rb") as f:
            stock = f.read()
        at = C.DR_HUD_HOOK - 0x400000
        orig = bytes.fromhex(C.DR_HUD_ORIG)
        self.assertEqual(stock[at:at + len(orig)], orig)
        self.assertEqual(C.DR_HUD_HOOK + len(orig), C.DR_HUD_BACK)
        self.assertEqual(C.DR_HUD_HOOK, C.CH_HUDBEAT_END)       # behind the third line, which is drawn once more


if __name__ == "__main__":
    unittest.main()
