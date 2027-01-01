"""The track editor (tools/track_editor.html) against the code that changes a track in the game (sandbox/tools/track_mod.c): what the editor
shows and writes is what the game does."""
import os
import re
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))


def text(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


PAGE, CODE = text("tools", "track_editor.html"), text("sandbox", "tools", "track_mod.c")


class TrackEditor(unittest.TestCase):
    def test_ramps_of_the_other_way(self):
        """the ramps of reversed tracks: the same in both"""
        table = re.search(r"static const short t\[\]\[10\] = \{(.*?)\n    \};", CODE, re.S).group(1)
        game = {}
        for row in re.findall(r"\{([^}]*)\}", table):
            n, *v = [int(x) for x in row.split(",")]
            self.assertEqual(len(v), 9)
            game.setdefault(n, []).append([x / 10 for x in v])
        page = {int(n): [[float(x) for x in r.split(",")] for r in re.findall(r"\[([^\[\]]+)\]", rows)]
                for n, rows in re.findall(r"^  (\d): \[(.*)\],$", re.search(r"const RAMPS = \{(.*?)\n\};", PAGE, re.S).group(1), re.M)}
        self.assertTrue(game)
        self.assertEqual(game, page)
        for rows in game.values():
            for x1, _, z1, x2, _, z2, length, fall, deep in rows:
                self.assertTrue(abs(length) >= 1 and 0 < fall <= 200 and 0 < deep <= 200)
                self.assertNotEqual((x1, z1), (x2, z2))

    def test_commands(self):
        """every command that the editor writes is one that the game reads"""
        items = re.findall(r"^  (\w+): \{ de: ", re.search(r"const ITEMS = \{(.*?)\n\};", PAGE, re.S).group(1), re.M)
        self.assertEqual(sorted(items), ["body", "box", "hill", "obstacle", "ramp", "remove"])
        for c in items + ["track", "name", "reverse", "mirror", "height", "gravity", "set"]:
            self.assertRegex(CODE, r'"%s"' % c, c)

    def test_limits(self):
        for name, lo, hi in (("height", 25, 400), ("gravity", 25, 300)):
            self.assertRegex(CODE, r'"%s"\)\) .*within\(next_number\(&q, l\), %d, %d\)' % (name, lo, hi))
            self.assertRegex(PAGE, r'id="%s" min="%d" max="%d"' % (name, lo, hi))

    def test_built_in_variants(self):
        """the variants of the page "Strecken-Varianten" are those of the code that changes the track"""
        from mhk2patch.consts import TRACK_VARIANTS
        height = re.search(r"static const u8 height\[\] = \{([^}]*)\}", CODE).group(1)
        self.assertEqual([v[2] for v in TRACK_VARIANTS], [50 * int(h) for h in height.split(",")])
        self.assertEqual([v[:2] for v in TRACK_VARIANTS], [(int(v in (1, 3)), int(v in (2, 3))) for v in range(8)])

    def test_start_of_the_other_way(self):
        """eight places of four digits, near the start of the road as in the original"""
        digits = "".join(re.findall(r'"(\d{4})"', re.search(r"static float other_way\(int level\) \{(.*?);", CODE, re.S).group(1)))
        self.assertEqual(len(digits), 32)
        for k in range(8):
            v = int(digits[4 * k:4 * k + 4]) / 10000
            self.assertLess(min(v, 1 - v), .1)

    def test_nothing_leaves_the_page(self):
        """the page loads nothing and sends nothing"""
        self.assertIn("default-src 'none'", PAGE)
        self.assertIn("connect-src 'none'", PAGE)
        self.assertNotRegex(PAGE, r"https?://|fetch\(|XMLHttpRequest|WebSocket|sendBeacon|import\(")

    def test_both_languages(self):
        for tag in re.findall(r"<[^>]*data-(?:de|en)=[^>]*>", PAGE):
            self.assertTrue("data-de=" in tag and "data-en=" in tag, tag)


if __name__ == "__main__":
    unittest.main()
