"""The best time of each driver (1.14, #45): the store's names, the line top right, its place in the patched exe."""
import re
import struct
import unittest

import helpers
from mhk2patch import consts as C
from mhk2patch.texts import text_overrides

EXE = helpers.original_exe()


class Store(unittest.TestCase):
    def test_names(self):
        """No name is one that another tool or the patch takes for something else ("phantom-": the tracks' phantoms)."""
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


class TimeTrial(unittest.TestCase):
    def test_names(self):
        """A file per class or preset, track and driver; none begins with "phantom-", the prefix of the tracks' phantoms."""
        names = [C.TT_OWN_FMT % (c, t, d) for c in range(1, 7) for t in range(1, 9) for d in range(C.CHARS)]
        names += [C.TT_OWN_PRESET_FMT % (s, t, d) for s in C.PH_SLUGS for t in range(1, 9) for d in range(C.CHARS)]
        self.assertEqual(len(set(names)), len(names))
        for name in names:
            self.assertTrue(name.startswith("data\\Phantom\\own-"), name)
            self.assertLess(len(name), 64)

    def test_view(self):
        """The view of the drivers in the highscores: seven rows between the game's lines at 205 and 370, each class's list has its files."""
        last = C.HS_VIEW_Y0 + (C.CHARS - 1) * C.HS_VIEW_STEP
        self.assertGreaterEqual(C.HS_VIEW_Y0, 205 + 15)
        self.assertLessEqual(last, 346)                             # (the last of the game's rows is at 345)
        self.assertEqual([c - 1 for c in C.HS_ORDER if 5 < c < C.HS_OTHER and c - 1 not in C.HS_PRESETS], [])
        for lang in ("de", "en"):
            texts = dict(text_overrides(lang, "1.14"))
            self.assertNotEqual(texts[C.TXT_HS_VIEW], texts[C.TXT_HS_VIEW + 1])

    @unittest.skipUnless(EXE, "no original exe on this PC (sandbox/local.json)")
    def test_ends(self):
        """The rows of the highscore pages: each step for a key and a click, and nothing else of the game stands there."""
        with open(EXE, "rb") as f:
            stock = f.read()
        for va, _, _, _ in C.HSB_ENDS:                              # push 1; push "MENU_toggle"
            self.assertEqual(stock[va - 0x400000:va - 0x400000 + 7].hex(" "), "6a 01 68 20 56 59 00", hex(va))
        for va, *to, orig in C.HSB_CLICKS + C.HSB_SIDES:
            self.assertEqual(stock[va - 0x400000:va - 0x400000 + len(bytes.fromhex(orig))], bytes.fromhex(orig), hex(va))
        reached = [x for _, *to, _ in C.HSB_CLICKS + C.HSB_SIDES for x in to[:2]]
        self.assertEqual({va for va, *_ in C.HSB_ENDS} - set(reached), set())
        for row in ("tt", "champ"):
            self.assertEqual(sorted(s for _, r, s, _ in C.HSB_ENDS if r == row), [-1, -1, 1, 1])
        self.assertEqual({r for _, r, _, _ in C.HSB_ENDS}, {"tt", "champ"})             # the track goes round, as in the game

    @unittest.skipUnless(EXE, "no original exe on this PC (sandbox/local.json)")
    def test_dead_button(self):
        """What "Lade Phantom Kart" did: it only opened an address (ShellExecuteA, fn 0x496C50), so nothing of the game goes with it."""
        with open(EXE, "rb") as f:
            stock = f.read()
        self.assertEqual(stock[0x96C50:0x96C6C].hex(), "8b4424088b4c2404506a006a0051686cc859006a00ff1534535900c3")
        self.assertEqual(stock[0x19C86C:0x19C871], b"open\0")


class Line(unittest.TestCase):
    def test_texts(self):
        for lang in ("de", "en"):
            texts = dict(text_overrides(lang, "1.14"))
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


@unittest.skipUnless(EXE, "no original exe on this PC (sandbox/local.json)")
class SecondPhantom(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(EXE, "rb") as f:
            cls.stock = f.read()

    def test_calls(self):
        """Every call of the first recorder that the second one follows goes to the function it stands for, with "phantom replay" as the name."""
        name = b"\x68" + struct.pack("<I", 0x595DE4)
        self.assertEqual(self.stock[0x195DE4:0x195DF3], b"phantom replay\0")
        for va, target, label in C.PH2_CALLS:
            at = va - 0x400000
            self.assertEqual((self.stock[at], va + 5 + struct.unpack_from("<i", self.stock, at + 1)[0]), (0xE8, target), label)
            if label != "ph2_reset":
                self.assertIn(name, self.stock[at - 60:at], label)
        self.assertNotEqual(C.STR_PH2, "phantom replay")

    def test_every_use_is_known(self):
        """The places that name "phantom replay": those above and the one car's, its loads and the look at the exit."""
        name, n, uses = b"\x68" + struct.pack("<I", 0x595DE4), 0, []
        while (n := self.stock.find(name, n + 1)) >= 0:
            uses.append(n + 0x400000)
        self.assertEqual(len(uses), 12)

    def test_hooks(self):
        for va, orig in ((C.PH2_SHOWN_HOOK, C.PH2_SHOWN_ORIG), (C.PH2_DOT_HOOK, C.PH2_DOT_ORIG), (C.PH2_CAR_HOOK, C.PH2_CAR_ORIG)):
            orig = bytes.fromhex(orig)
            self.assertEqual(self.stock[va - 0x400000:va - 0x400000 + len(orig)], orig)


if __name__ == "__main__":
    unittest.main()
