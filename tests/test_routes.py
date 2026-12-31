"""The shortcuts of the computer karts (#47): the row "Abkürzungen" of "Gegner", the chance by the place, the table of the
routes that goes into the exe."""
import os
import re
import struct
import unittest

from helpers import ROOT
from mhk2patch import consts as K
from mhk2patch.model import ROUTE_JUMPS, route_chance, route_fits, route_jump
from mhk2patch.payload import build_payload
from mhk2patch.sites import site_patches
from mhk2patch.texts import text_overrides

HEADER = 24


def routes():
    """[(header fields, points)] of geo_routes.inc."""
    with open(os.path.join(ROOT, "sandbox", "tools", "geo_routes.inc"), encoding="utf-8") as f:
        text = f.read()
    raw = bytes(int(v) for line in re.findall(r"^\s+db\s+(.*)$", text, re.M) for v in line.split(","))
    out, at = [], 0
    while at + 1 < len(raw) and raw[at + 1]:
        track, n, chance, vmin, entry, tmax, end, vmax, caution, clear, caution_clear, largest, smallest, who, root = struct.unpack_from("<4B3f8B", raw, at)
        points = [struct.unpack_from("<4h", raw, at + HEADER + 8 * k) for k in range(n)]
        out.append((dict(track=track, chance=chance, vmin=vmin, entry=entry, tmax=tmax, end=end, vmax=vmax, caution=caution,
                         clear=clear, caution_clear=caution_clear, largest=largest, smallest=smallest, who=who, root=root), points))
        at += HEADER + 8 * n
    return out


class Table(unittest.TestCase):
    def test_headers(self):
        all_routes = routes()
        self.assertGreaterEqual(len(all_routes), 12)
        for r, points in all_routes:
            self.assertLess(r["track"], 8)
            self.assertTrue(0 < r["chance"] <= 254, r)                      # (255 means "the route's own" in rt_kart)
            self.assertTrue(r["vmax"] == 0 or r["vmin"] < r["vmax"], r)
            self.assertTrue(0 <= r["entry"] < 1 and 0 < r["tmax"] < 60, r)
            self.assertGreater(len(points), 12)                              # 50 units of road behind the route
            self.assertTrue(r["clear"] == 0 or r["clear"] >= r["chance"], r)  # a free way never makes it rarer
            self.assertTrue(r["largest"] == 0 or r["largest"] in K.SIZE_CODES and r["largest"] >= K.SIZE_STD, r)
            self.assertLessEqual(r["smallest"], K.SIZE_STD, r)

    def test_learned_piece(self):
        """The cave entry of Ägypten: a line of its own for the improved karts in every race, the shortcut there for the others."""
        special = [(r["track"], r["who"], r["root"], round(r["entry"], 4)) for r, _ in routes() if r["who"] or r["root"]]
        self.assertEqual(special, [(3, 1, 1, 0.1543), (3, 2, 0, 0.1543)])
        r, points = next(x for x in routes() if x[0]["who"] == 1)
        self.assertEqual((r["chance"], r["caution"], K.size_pct(r["largest"])), (254, 0, 150))     # whatever the kart's place is
        speeds = [(p[3] & 255) / 2 * 1.1 * 3.6 for p in points]                                     # km/h as driven in 250 cc
        self.assertEqual((round(min(speeds[:16])), round(min(speeds[16:]))), (115, 111))            # the two turns

    def test_checks(self):
        """The checks on the way (the last byte of a point): the three jumps, and Fabrik's least speed with a free way."""
        found = [(r["track"], k, p[3] >> 8 & 255) for r, points in routes() for k, p in enumerate(points) if p[3] >> 8 & 255]
        self.assertEqual(found, [(4, 0, 1), (5, 2, 120), (5, 6, 121), (7, 2, 128 + 54), (7, 3, 122)])

    def test_points(self):
        for r, points in routes():
            for (x, y, z, _), (x2, y2, z2, _) in zip(points, points[1:]):
                self.assertLess(((x2 - x) ** 2 + (z2 - z) ** 2) ** 0.5 / 32, 7.5, r)       # 5 units apart


class Chance(unittest.TestCase):
    def test_by_lap(self):
        """The place counts in the last lap in full, in the one before by half, earlier not at all (user, 2026-12-30)."""
        self.assertEqual([route_chance(128, 192, 0, 7, left) for left in (5, 4, 3, 2, 1)], [128, 128, 128, 80, 32])
        self.assertEqual([route_chance(128, 192, p, 7) for p in range(7)], [32, 52, 71, 90, 109, 119, 128])
        self.assertEqual({route_chance(128, 192, p, 50) for p in range(21, 50)}, {128})     # 30th or 50th: the same
        self.assertEqual({route_chance(100, 0, p, 50) for p in range(50)}, {100})           # no caution: the place does not matter

    def test_range(self):
        for karts in (2, 7, 50):
            for r, _ in routes():
                for left in (1, 2, 3):
                    chances = [route_chance(r["chance"], r["caution"], p, karts, left) for p in range(karts)]
                    self.assertEqual(chances, sorted(chances))
                    self.assertGreaterEqual(chances[0], 0)
                    if karts > 2:                                                 # without points: as early in the race
                        self.assertEqual(chances[-1], r["chance"])

    def test_fits(self):
        self.assertEqual([route_fits(size, 200) for size in (25, 200, 210)], [True, True, False])
        self.assertEqual([route_fits(size, 200, smallest=50) for size in (25, 50, 100)], [False, True, True])


class Jump(unittest.TestCase):
    def test_table(self):
        with open(os.path.join(ROOT, "sandbox", "tools", "geo_jumps.inc"), encoding="utf-8") as f:
            rows = [tuple(float(v) for v in m.split(",")) for m in re.findall(r"^\s+dd\s+([^;]*)", f.read(), re.M)]
        self.assertEqual(rows, [tuple(map(float, r)) for r in ROUTE_JUMPS])

    def test_as_raced(self):
        for row, speed, mass, downforce, gravity, over in (
                (1, 43, 17, 0.5, 19.62, True), (1, 31, 18, 0.5, 19.62, False),        # too slow for the big jump of Bergwerk
                (1, 43, 20, 0.5, 49.05, False), (1, 40, 23, 0.5, 4.905, True),       # Jupiter, Mondfahrt
                (0, 52, 20, 0.5, 19.62, True), (0, 45, 18, 0.0, 19.62, False),       # no downforce: off at the bump
                (0, 46, 4.4, 1.375, 58.86, False), (0, 54, 20, 1.75, 9.81, False),   # Wahnsinn, Mondrakete: too much of it
                (0, 43, 17, 0.5, 49.05, False), (0, 53, 21, 0.5, 49.05, True),       # Jupiter
                (2, 48, 17, 0.5, 19.62, True), (2, 48, 52, 1.0, 19.62, False), (2, 48, 21, 0.5, 49.05, True)):
            self.assertEqual(route_jump(row, speed, mass, downforce, gravity), over, (row, speed, mass, downforce, gravity))


class Controller(unittest.TestCase):
    def test_every_controller_has_the_fields(self):
        """The game makes a controller in two places, at the race start and for the player's kart at the finish. The routes
        write their fields (up to 0DCh) into both, so both need the size and the constructor that clears them."""
        _, _, labels = build_payload(0x008D6000, (1.5, 1.6), (1.5, 2.0), version="1.14")
        new = {va: n for va, _, n, _ in site_patches(labels)}
        for size, ctor in ((0x40976D, 0x4097A7), (0x406CD7, 0x406D0F)):
            self.assertEqual(new[size], bytes((0x68,)) + struct.pack("<I", 0xDC + 4))
            self.assertEqual(ctor + 5 + struct.unpack("<i", new[ctor][-4:])[0], labels["route_ctor"])


class Row(unittest.TestCase):
    def test_off_and_saved(self):
        self.assertEqual(K.ROUTES_ROW, (0, 1, 1, 0))
        self.assertEqual(K.row_offset(K.ROW_ROUTES), K.ROUTES_VALUE)
        self.assertEqual((K.ROUTES_VALUE, K.ROUTES_MARK), (0x2BF8, 0x2BFC))              # in the save files of the players
        self.assertEqual(K.ROUTES_VALUE, K.ACH_MIX_BITS + 8)                            # behind the last field in there
        with open(os.path.join(ROOT, "sandbox", "fixtures", "settings.dat"), "rb") as f:
            self.assertNotEqual(struct.unpack_from("<I", f.read(), K.ROUTES_MARK - 4)[0], K.ROUTES_MAGIC)
        self.assertEqual(K.OPP_ITEM_ROWS.index(K.ROW_ROUTES), K.OPP_ITEM_PERCHAR - 1)

    def test_texts(self):
        for lang in ("de", "en", "es", "fr", "it", "sv", "ja"):
            t = dict(text_overrides(lang))
            self.assertNotEqual(t[K.TXT_ROUTES_ROW], t[K.TXT_ROUTES_ROW + 1])
            for k in (0, 1):                                                  # the value stands in the explanation too
                self.assertIn("<br>" + t[K.TXT_ROUTES_ROW + k].split(": ")[1], t[K.TXT_ROUTES_INFO])
            self.assertTrue(t[K.TXT_ROUTES_INFO] and t[K.TXT_ERW_V_ROUTES])


if __name__ == "__main__":
    unittest.main()
