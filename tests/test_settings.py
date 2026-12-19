"""The commands that change a settings.dat, on a copy of the sandbox fixture (never a real one)."""
import contextlib
import io
import os
import shutil
import struct
import tempfile
import unittest

import helpers
from mhk2patch import settings
from mhk2patch.consts import (DBG_MAGIC, DBG_MARK, NAME_OFFSET, PHYS_FLAG_OFFSET, PHYS_MAGIC,
                              TOUR_DONE, TOUR_DONE_ALL, TOUR_MAGIC, TOUR_MARK, TOUR_PEND, TOUR_STEP, TOUR_STEPS,
                              UNLOCK_MARK, UNLOCK_MAGIC, V11_MAGIC, V11_MARK)

FIXTURE = os.path.join(helpers.SANDBOX_FIXTURES, "settings.dat")
CLASS_OFF = 0xFD08 - 4      # highest unlocked class, then the championship-2 bits


@unittest.skipUnless(os.path.isfile(FIXTURE), "no settings.dat fixture")
class SettingsCommands(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "settings.dat")
        shutil.copyfile(FIXTURE, self.path)

    def tearDown(self):
        shutil.rmtree(self.dir)

    def run_quiet(self, fn, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            fn(self.path, *args)
        with open(self.path, "rb") as f:
            return f.read()

    def dword(self, data, off):
        return struct.unpack_from("<I", data, off - 4)[0]

    def test_unlock_and_lock(self):
        data = self.run_quiet(settings.unlock, True)
        cls, bits = struct.unpack_from("<iI", data, CLASS_OFF)
        self.assertEqual((cls, bits & 0x1F), (5, 0x1F))
        data = self.run_quiet(settings.lock)
        cls, bits = struct.unpack_from("<iI", data, CLASS_OFF)
        self.assertEqual((cls, bits & 0x18), (2, 0))
        self.assertNotEqual(self.dword(data, UNLOCK_MARK), UNLOCK_MAGIC)

    def test_unlock_and_lock_the_walkthrough(self):
        for args, step, done in (((settings.unlock, True), TOUR_STEPS, TOUR_DONE_ALL), ((settings.lock,), 0, 0)):
            data = self.run_quiet(*args)
            self.assertEqual(tuple(self.dword(data, o) for o in (TOUR_MARK, TOUR_STEP, TOUR_DONE, TOUR_PEND)),
                             (TOUR_MAGIC, step, done, 0))

    def test_switches(self):
        data = self.run_quiet(settings.physics60, "on")
        self.assertEqual(data[PHYS_FLAG_OFFSET + 1 - 4:PHYS_FLAG_OFFSET + 4 - 4], struct.pack("<I", PHYS_MAGIC)[:3])
        data = self.run_quiet(settings.physics60, "off")
        self.assertEqual(data[PHYS_FLAG_OFFSET + 1 - 4:PHYS_FLAG_OFFSET + 4 - 4], b"OFF")
        for fn, mark, magic in ((settings.v11_data, V11_MARK, V11_MAGIC), (settings.debug_hud, DBG_MARK, DBG_MAGIC)):
            self.assertEqual(self.dword(self.run_quiet(fn, "on"), mark), magic)
            self.assertEqual(self.dword(self.run_quiet(fn, "off"), mark), 0)

    def test_player_name(self):
        data = self.run_quiet(settings.player_name, "Jörg")
        self.assertEqual(data[NAME_OFFSET - 4:NAME_OFFSET - 4 + 5], "Jörg".encode("cp1252") + b"\0")
        with self.assertRaises(SystemExit):
            self.run_quiet(settings.player_name, "x" * 13)
        with self.assertRaises(SystemExit):
            self.run_quiet(settings.player_name, "🙂")

    def test_only_touches_its_bytes(self):
        with open(FIXTURE, "rb") as f:
            before = f.read()
        after = self.run_quiet(settings.v11_data, "on")
        changed = [i for i in range(len(before)) if before[i] != after[i]]
        self.assertTrue(all(V11_MARK - 4 <= i < V11_MARK for i in changed), changed)

    def test_rejects_other_files(self):
        with open(self.path, "wb") as f:
            f.write(b"\0" * 100)
        with self.assertRaises(SystemExit):
            settings.read_settings(self.path)


if __name__ == "__main__":
    unittest.main()


class PhantomHunterBits(unittest.TestCase):
    """Phantomjäger's bits per highscore list (REC_BITS, 1.13): one per slot of the record table."""

    def test_rec_slot_is_the_slot_of_each_class(self):
        from mhk2patch.consts import HS_BASES, HS_USED, REC_DWORDS, rec_slot
        slots = [rec_slot(c, t) for c in range(5) for t in range(1, 9)]
        self.assertEqual(len(set(slots)), 40)
        self.assertTrue(all(s in HS_USED for s in slots))
        self.assertEqual([rec_slot(c, 1) for c in range(5)], [0, 64, 128, 160, 96])
        bits = 32 * REC_DWORDS          # the preset lists and the tuning class's own list fit too
        self.assertTrue(all(b + t < bits for b in HS_BASES + (0x20,) for t in range(8)))

    def test_rec_entry_is_free(self):
        from mhk2patch.consts import HS_BASES, REC, REC_BITS, REC_DWORDS, STATS
        row = (REC - 0x234) // 0xB4
        self.assertEqual(REC, 0x234 + row * 0xB4)
        self.assertNotIn(row, [b + t for b in HS_BASES for t in range(8)])
        self.assertNotEqual(REC, STATS)
        self.assertLessEqual(REC_BITS + 4 * REC_DWORDS, REC + 0xB4)
