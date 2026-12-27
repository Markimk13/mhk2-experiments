"""The traps of the challenge of two players (1.14, #45): their table in memory, their classes in the original exe."""
import struct
import unittest

import helpers
from mhk2patch import consts as C
from mhk2patch import model

EXE = helpers.original_exe()


class Table(unittest.TestCase):
    def test_kinds(self):
        """A kind for each item that is laid on the road; 0 stands for "no trap"."""
        self.assertEqual(tuple(C.TRAP_KINDS), C.ITEM_TRAPS)
        self.assertNotIn(0, C.TRAP_KINDS)

    def test_memory(self):
        self.assertEqual(struct.calcsize("<I3f4f"), C.TRAP_SIZE)
        self.assertEqual(C.KM_SIZE["km_traps"], C.TRAPS_N * C.TRAP_SIZE)
        self.assertEqual(C.KM_SIZE["km_trapel"], 4 * C.TRAPS_N)


class File(unittest.TestCase):
    """The block behind the open round (model.trap_block, trap_reopen; the game against them: challenge_traps.py saved)."""
    TRAPS = [(C.PU_HOLE, (1.0, 0.5, 2.0), (0.7, 0.7, 0.0, 0.0)), None, (C.PU_FAKE, (3.0, 0.7, 4.0), (0.0, 0.0, 1.0, 0.0))]

    def test_there_and_back(self):
        block = model.trap_block(1, 12.5, self.TRAPS)
        self.assertEqual(len(block), C.TRAP_BLOCK)
        self.assertEqual(model.trap_reopen(block, 12.5), (1, block[24:]))
        self.assertEqual(model.trap_reopen(model.trap_block(1, 0.0, []), 0.0), (1, bytes(C.TRAPS_N * C.TRAP_SIZE)))

    def test_refused(self):
        """Of another time, missing or cut off, any bit changed, another version, a kind that is no trap."""
        block = model.trap_block(1, 12.5, self.TRAPS)
        self.assertIsNone(model.trap_reopen(block, 12.4))
        self.assertIsNone(model.trap_reopen(b"", 12.5))
        self.assertIsNone(model.trap_reopen(block[:-4], 12.5))
        for k in range(0, len(block), 7):
            self.assertIsNone(model.trap_reopen(block[:k] + bytes([block[k] ^ 0x10]) + block[k + 1:], 12.5), k)
        self.assertIsNone(model.trap_reopen(model.trap_block(1, 12.5, [(7, (0, 0, 0), (0, 0, 0, 1))]), 12.5))


@unittest.skipUnless(EXE, "needs the original exe")
class Original(unittest.TestCase):
    def test_names(self):
        """The name that the factory takes is the class of the vtable's kind."""
        with open(EXE, "rb") as f:
            data = f.read()
        for kind, name in ((C.PU_HOLE, b"BlackHole"), (C.PU_FAKE, b"FakePowerUp"), (C.PU_XFIELD, b"XField")):
            at = C.TRAP_KINDS[kind][0] - 0x400000
            self.assertEqual(data[at:data.index(b"\0", at)], name)


if __name__ == "__main__":
    unittest.main()
