"""More karts in a race (issue #16, test builds with --karts): the slot each kart number drives as."""
import unittest

import helpers  # noqa: F401  (puts tools/ on the path)
import patch_200cc as p
from mhk2patch import model
from mhk2patch.consts import FACTOR_200, FACTOR_250, KART_SECTION, KARTS_MAX, PULL_200, PULL_250
from mhk2patch.pe import PE

EXE = helpers.original_exe()


class KartSlot(unittest.TestCase):
    def test_game_slots_stay(self):
        for humans in (1, 2):
            for kart in range(7):
                self.assertEqual(model.kart_slot(kart, humans), kart)

    def test_copies_repeat_the_computer_karts(self):
        self.assertEqual([model.kart_slot(k, 1) for k in range(7, 19)], list(range(1, 7)) * 2)
        self.assertEqual([model.kart_slot(k, 2) for k in range(7, 17)], list(range(2, 7)) * 2)

    def test_every_copy_is_a_computer_kart(self):
        for humans in (1, 2):
            for kart in range(7, KARTS_MAX):
                self.assertTrue(humans <= model.kart_slot(kart, humans) < 7)


@unittest.skipUnless(EXE, "no original exe on this PC (.claude/sandbox/local.json)")
class KartsBuild(unittest.TestCase):
    def build(self, karts):
        return p.patch_exe(EXE, (FACTOR_200, FACTOR_250), (PULL_200, PULL_250), version="1.13", karts=karts)

    def test_karts_section(self):
        names = [s[0] for s in PE(self.build(KARTS_MAX)[0]).sections()]
        self.assertEqual(names[-1], KART_SECTION)
        self.assertNotIn(KART_SECTION, [s[0] for s in PE(self.build(7)[0]).sections()])

    def test_karts_build(self):
        data, listing, patches = self.build(13)
        self.assertIn(0x00409443, [va for va, _, _, _ in patches])
        spans = sorted((va, va + len(orig)) for va, orig, _, _ in patches)
        for (a0, a1), (b0, b1) in zip(spans, spans[1:]):
            self.assertLessEqual(a1, b0, "patches at %08X and %08X overlap" % (a0, b0))


if __name__ == "__main__":
    unittest.main()
