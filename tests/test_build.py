"""A full build from the original exe (skipped where sandbox/local.json names none)."""
import os
import shutil
import struct
import tempfile
import unittest

import helpers
import patch_200cc as p
from mhk2patch import consts as C
from mhk2patch.consts import (FACTOR_200, FACTOR_250, IMAGE_BASE, KART_SECTION, KART_SECTION_SIZE, PULL_200, PULL_250,
                              SECTION_NAME, SECTION_RVA)
from mhk2patch.seam_normal import SEAM_NORMAL

EXE = helpers.original_exe()


class SeamNormal(unittest.TestCase):
    """The table of seam_normal.asm (issue #32); needs no exe."""
    texts = [" ".join(text.split()) for _, _, text, _ in SEAM_NORMAL]

    def test_face_bit_off_asks_the_edges(self):
        # the game switches it off on bridge decks with a second side; the seams there must be mended too: the bit is
        # read only for a contact at the whole face, and off leads to the edges, not past them
        at = [i for i, t in enumerate(self.texts) if t.startswith("test al,") or t.startswith("test ax,")]
        self.assertEqual([self.texts[i] for i in at], ["test al,1"] * 2)
        offsets = [row[0] for row in SEAM_NORMAL]
        for i, shape in zip(at, ("mov ecx,esi", "lea ecx,[esi+00000080h]")):
            self.assertTrue(self.texts[i + 1].startswith("je"))
            kind, target = SEAM_NORMAL[i + 1][3]
            self.assertEqual((kind, self.texts[offsets.index(target)]), ("local", shape))

    def test_box_flat_on_a_crest_keeps_its_push(self):
        # a contact at the whole face (eax below 0) along the box's own face stays: Insel's jump ramp, 2026-12-31
        i = self.texts.index("test eax,eax")
        self.assertTrue(self.texts[i + 1].startswith("jns"))
        self.assertEqual(self.texts[i + 2], "cmp dx,3")
        limit = struct.unpack("<f", struct.pack("<I", 0x3F7F7CEE))[0]
        self.assertAlmostEqual(limit, 0.998, 6)
        j = self.texts.index("mov dword ptr [esp+0Ch],3F7F7CEEh")
        k = next(k for k in range(j, len(self.texts)) if self.texts[k].startswith("jbe"))
        kind, target = SEAM_NORMAL[k][3]
        offsets = [row[0] for row in SEAM_NORMAL]
        self.assertEqual((kind, self.texts[offsets.index(target)]), ("local", "xor eax,eax"))      # Z: no edge

    def test_face_from_behind_is_turned_round(self):
        # the triangle's normal goes into the contact with a sign: the other one for each of the two shapes
        turned = ["mov eax,dword ptr [edx]", "xor eax,ebp", "mov dword ptr [edi],eax",
                  "mov eax,dword ptr [edx+4]", "xor eax,ebp", "mov dword ptr [edi+4],eax",
                  "mov eax,dword ptr [edx+8]", "xor eax,ebp", "mov dword ptr [edi+8],eax"]
        at = self.texts.index("xor eax,ebp") - 1
        self.assertEqual(self.texts[at:at + 9], turned)
        self.assertEqual(self.texts.count("xor eax,ebp"), 3)
        for normal, sign in (("lea edx,[esi+60h]", "xor ebp,ebp"), ("lea edx,[esi+000000E0h]", "mov ebp,80000000h")):
            i = self.texts.index(normal)
            self.assertEqual(self.texts[i + 1], sign)
            self.assertTrue(self.texts[i + 2].startswith("jmp"))


@unittest.skipUnless(EXE, "no original exe on this PC (sandbox/local.json)")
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

    def test_removed_faces_are_not_listed(self):
        # issue #32: hide_faces leaves a point of a covered face; the contacts' list of triangles leaves it out
        site = 0x4D74A6
        orig, new = next((o, n) for va, o, n, _ in self.patches if va == site)
        self.assertEqual((orig, new[0], len(new)), (bytes.fromhex("8D04D2 8B1E"), 0xE9, 5))
        rva, _, roff, _ = self.section()[SECTION_NAME]
        at = site + 5 + struct.unpack("<i", new[1:5])[0]
        code = bytes(p.PE(self.data).data[roff + at - IMAGE_BASE - rva:][:39])
        jumps = [at + i + 5 + struct.unpack_from("<i", code, i + 1)[0] for i in (24, 34)]
        self.assertEqual((code[24], code[34]), (0xE9, 0xE9))
        self.assertEqual(jumps, [0x4D7557, 0x4D74AB])               # the next triangle; back into the list
        self.assertEqual(code[29:34], orig)                         # with the two instructions the jump replaced
        self.assertEqual((at + 17 + code[16], at + 24 + code[23]), (at + 29, at + 29))      # another corner: listed as before

    def test_challenge_times(self):
        """The times top right: with gold the best time's height is the game's lap line's; the skip ends at its label. The next
        medal's time takes the menu's text (TIME_TEXT) in place of the HUD's."""
        with open(EXE, "rb") as f:
            stock = f.read()
        base = 0x400000
        self.assertEqual(struct.unpack_from("<f", stock, C.HUD_ROW_LAP - base)[0], 40.0)
        self.assertEqual(struct.unpack_from("<f", stock, C.HUD_ROW_BEST - base)[0], 60.0)
        self.assertEqual(struct.unpack_from("<f", stock, C.HUD_LABEL_X - base)[0], 200.0)
        self.assertEqual(struct.unpack_from("<I", stock, C.CH_HUDLABEL_HOOK + 6 - base)[0], C.HUD_LABEL_X)
        for va, orig in ((C.CH_HUDLAP_HOOK, C.CH_HUDLAP_ORIG), (C.CH_HUDROW_HOOK, C.CH_HUDROW_ORIG), (C.CH_HUDLABEL_HOOK, C.CH_HUDLABEL_ORIG),
                         (C.CH_HUDMED_HOOK, C.CH_HUDMED_ORIG)):
            self.assertEqual(stock[va - base:va - base + len(bytes.fromhex(orig))], bytes.fromhex(orig))
            self.assertEqual(self.data[va - base], 0xE9)
        # both label lines begin alike (push edi; lea reg,[esp+28h]; push id): text 67h the lap, 68h the best time
        self.assertEqual(stock[C.CH_HUDLAP_END - base:C.CH_HUDLAP_END - base + 7], bytes.fromhex("57 8D 4C 24 28 6A 68"))
        self.assertEqual(struct.unpack_from("<I", stock, C.CH_HUDROW_HOOK + 6 - base)[0], C.HUD_ROW_BEST)
        call = C.CH_HUDTIME_CALL - base
        self.assertEqual((stock[call], C.CH_HUDTIME_CALL + 5 + struct.unpack_from("<i", stock, call + 1)[0]), (0xE8, C.HUD_TIME_TEXT))
        # both functions: (string, seconds), ret 8; the next medal's line ends where the lap line does
        self.assertEqual(stock[C.HUD_TIME_TEXT - base:C.HUD_TIME_TEXT - base + 6], stock[C.TIME_TEXT - base:C.TIME_TEXT - base + 6])
        self.assertTrue(C.CH_HUDLAP_BACK < C.CH_HUDMED_HOOK < C.CH_HUDTIME_CALL < C.CH_HUDLAP_END)

    def test_challenge_grid(self):
        """The grid of a challenge at the lap line: only "start left" and "start right" may turn a kart, a set-back stays the game's."""
        with open(EXE, "rb") as f:
            stock = f.read()
        base = 0x400000
        # the place across the road: 0.5 unless the message is one of the two (mov [esp+14h] / [esp+10h], float)
        across = [struct.unpack_from("<f", stock, va + 4 - base)[0] for va in (0x430AD9, 0x430AF8, 0x430B15)]
        self.assertEqual([round(v, 5) for v in across], [0.5, 0.4, 0.6])
        site = C.GRID_POINT_SITE
        orig, new = next((o, n) for va, o, n, _ in self.patches if va == site)
        self.assertEqual((orig[0], site + 5 + struct.unpack("<i", orig[1:])[0]), (0xE8, C.PATH_POINT))
        rva, _, roff, _ = self.section()[SECTION_NAME]
        at = site + 5 + struct.unpack("<i", new[1:])[0]
        code = bytes(p.PE(self.data).data[roff + at - IMAGE_BASE - rva:][:240])
        code = code[:code.index(bytes.fromhex("C2 10 00")) + 3]         # it drops the call's four values, as the game's function
        calls = [at + i + 5 + struct.unpack_from("<i", code, i + 1)[0] for i in range(len(code) - 5) if code[i] == 0xE8]
        self.assertEqual(calls.count(C.PATH_POINT), 3)                  # the game's own point, then one before and one behind it
        half, before, behind = (code.index(struct.pack("<f", v)) for v in (0.5, -C.GRID_NEAR, C.GRID_NEAR))
        self.assertTrue(half < before < behind)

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
