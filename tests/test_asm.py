"""The patcher's assembler: encodings, labels, branches, the listing text dumpbin is compared with."""
import unittest

import helpers  # noqa: F401 - puts tools on sys.path
from mhk2patch.asm import Asm, _imm, _le
from mhk2patch.consts import section_size
from mhk2patch.payload.ops import encode

BASE = 0x8C0000


class Immediates(unittest.TestCase):
    def test_le(self):
        self.assertEqual(_le(0x12345678), "78 56 34 12")
        self.assertEqual(_le(-1), "ff ff ff ff")

    def test_imm_like_dumpbin(self):
        self.assertEqual(_imm(0), "0")
        self.assertEqual(_imm(9), "9")
        self.assertEqual(_imm(10), "0Ah")
        self.assertEqual(_imm(0x10), "10h")
        self.assertEqual(_imm(0xFF), "0FFh")
        self.assertEqual(_imm(-1), "0FFFFFFFFh")


class Shifts(unittest.TestCase):
    def test_count(self):
        self.assertEqual(encode("shl edx,cl")[0], bytes.fromhex("D3 E2"))
        self.assertEqual(encode("shr eax,3")[0], bytes.fromhex("C1 E8 03"))
        self.assertRaises(ValueError, encode, "shl edx,bl")


class Branches(unittest.TestCase):
    def test_backward_short_jump(self):
        a = Asm(BASE)
        a.label("top")
        a.raw("90", "nop")
        a.jmp_short("top")
        code, lines = a.finish()
        self.assertEqual(code, bytes.fromhex("90 EB FD"))
        self.assertEqual(lines[1], (BASE + 1, "jmp         %08X" % BASE))

    def test_forward_near_jcc_and_call(self):
        a = Asm(BASE)
        a.jcc_near("jne", "end")
        a.call(0x401000)
        a.label("end")
        a.raw("C3", "ret")
        code, _ = a.finish()
        self.assertEqual(code[:2], b"\x0F\x85")
        self.assertEqual(int.from_bytes(code[2:6], "little"), 5)          # over the call
        self.assertEqual(int.from_bytes(code[7:11], "little", signed=True), 0x401000 - (BASE + 11))

    def test_short_jump_out_of_range_fails(self):
        a = Asm(BASE)
        a.jmp_short("far")
        a.raw("90" * 200, "nops")
        a.label("far")
        with self.assertRaises(AssertionError):
            a.finish()

    def test_label_twice_fails(self):
        a = Asm(BASE)
        a.label("x")
        with self.assertRaises(AssertionError):
            a.label("x")

    def test_later_uses_first_pass(self):
        self.assertEqual(Asm(BASE).later("x"), BASE)
        self.assertEqual(Asm(BASE, {"x": BASE + 8}).later("x"), BASE + 8)


class Section(unittest.TestCase):
    def test_size_grows_with_code(self):
        self.assertEqual(section_size(1), 0x1000)
        self.assertEqual(section_size(0x1000), 0x1000)
        self.assertEqual(section_size(0x1001), 0x2000)
        self.assertEqual(section_size(59745), 0xF000)


if __name__ == "__main__":
    unittest.main()
