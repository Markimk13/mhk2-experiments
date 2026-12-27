"""The traps of the challenge of two players (1.14, #45): their table in memory, their classes in the original exe."""
import struct
import unittest

import helpers
from mhk2patch import consts as C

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
