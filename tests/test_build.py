"""A full build from the original exe (skipped where .claude/sandbox/local.json names none)."""
import os
import shutil
import struct
import tempfile
import unittest

import helpers
import patch_200cc as p
from mhk2patch.consts import (FACTOR_200, FACTOR_250, IMAGE_BASE, KART_SECTION, KART_SECTION_SIZE, PULL_200, PULL_250,
                              SECTION_NAME, SECTION_RVA)

EXE = helpers.original_exe()


@unittest.skipUnless(EXE, "no original exe on this PC (.claude/sandbox/local.json)")
class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.listing, cls.patches = p.patch_exe(EXE, (FACTOR_200, FACTOR_250), (PULL_200, PULL_250),
                                                         version="1.13")

    def section(self):
        pe = p.PE(self.data)
        return {name: (rva, vsize, roff, rsize) for name, rva, vsize, roff, rsize in pe.sections()}

    def test_section_holds_the_code(self):
        rva, vsize, roff, rsize = self.section()[SECTION_NAME]
        self.assertEqual(rva, SECTION_RVA)
        self.assertEqual(rsize % 0x1000, 0)
        self.assertLessEqual(vsize, rsize)
        # the writable section of more karts (issue #16) right behind it, the last of the file
        krva, kvsize, kroff, krsize = self.section()[KART_SECTION]
        self.assertEqual((krva, kroff, krsize), (rva + rsize, roff + rsize, KART_SECTION_SIZE))
        self.assertEqual(len(self.data), kroff + krsize)
        pe = p.PE(self.data)
        size_of_image = struct.unpack_from("<I", pe.data, pe.opt + 56)[0]
        self.assertEqual(size_of_image, krva + krsize)

    def test_listing_inside_the_section(self):
        rva, vsize, _, _ = self.section()[SECTION_NAME]
        start = IMAGE_BASE + rva
        vas = [va for va, _ in self.listing]
        self.assertEqual(vas, sorted(vas))
        self.assertTrue(start <= vas[0] and vas[-1] < start + vsize)

    def test_patches_do_not_overlap(self):
        spans = sorted((va, va + len(orig)) for va, orig, _, _ in self.patches)
        for (_, end), (start, _) in zip(spans, spans[1:]):
            self.assertLessEqual(end, start)

    def test_hole_forward_push(self):
        # the Wurfloch's forward push: the game's 60 minus the 150 cc top speed, times HOLE_FWD_K
        push = [new for va, orig, new, _ in self.patches if va == p.HOLE_THROW_SITE]
        self.assertEqual(len(push), 1)
        self.assertEqual(push[0][:1], b"\x68")
        self.assertAlmostEqual(struct.unpack("<f", push[0][1:5])[0], (60.0 - 50.5) * p.HOLE_FWD_K, places=5)

    def test_seam_normal(self):
        # issue #32: three jumps from the game's contact code into seam_normal.asm, and only jumps back into it
        labels = {}
        for va, text in self.listing:
            labels.setdefault(va, text)
        rva, vsize, _, _ = self.section()[SECTION_NAME]
        targets = []
        for site, size in ((0x4F5AFE, 12), (0x4EF9CC, 7), (0x4EFA2A, 7)):
            orig, new = next((o, n) for va, o, n, _ in self.patches if va == site)
            self.assertEqual((len(orig), len(new), new[0]), (size, size, 0xE9))
            self.assertEqual(new[5:], b"\x90" * (size - 5))
            target = site + 5 + struct.unpack("<i", new[1:5])[0]
            self.assertTrue(IMAGE_BASE + rva <= target < IMAGE_BASE + rva + vsize)
            self.assertIn(target, labels)
            targets.append(target)
        self.assertLess(targets[0], targets[1])
        self.assertLess(targets[1], targets[2])
        pe = p.PE(self.data)
        off = next(roff + targets[0] - IMAGE_BASE - r for r, _, roff, _ in [self.section()[SECTION_NAME]])
        # the two instructions the first jump replaces come first
        self.assertEqual(bytes(pe.data[off:off + 12]), bytes.fromhex("66C746540300" "66C746560000"))

    def test_build_is_deterministic(self):
        again, _, _ = p.patch_exe(EXE, (FACTOR_200, FACTOR_250), (PULL_200, PULL_250), version="1.13")
        self.assertEqual(again, self.data)

    def test_patched_exe_is_refused(self):
        d = tempfile.mkdtemp()
        try:
            path = os.path.join(d, "MHK2-XXL.exe")
            with open(path, "wb") as f:
                f.write(self.data)
            with self.assertRaises(SystemExit) as e:
                p.patch_exe(path, (FACTOR_200, FACTOR_250), (PULL_200, PULL_250))
            self.assertIn("already contains", str(e.exception))
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
