"""The phantom kart's replay: in step with its recording (the spline from frame i to i+1)."""
import unittest

import helpers  # noqa: F401  (puts tools/ on the path)
import patch_200cc as p
from mhk2patch import model
from mhk2patch.consts import (PHANTOM_REFLECT_VA, PHANTOM_RUN_ON, PHANTOM_RUN_ON_VA, PHANTOM_SPLINE_FIRST,
                              PHANTOM_SPLINE_FIRST_STOCK, PHANTOM_SPLINE_VA)

EXE = helpers.original_exe()


def straight(speed=40.0, step=0.2, n=50):
    """Frames of a kart at constant speed along x, 0.2 s apart (plus a bit, as the recorder does)."""
    out, t = [], 0.0
    for k in range(n):
        out.append((t, speed * t, 0.0, 0.0))
        t += step + (0.005 if k % 3 == 0 else 0.0)
    return out


class Replay(unittest.TestCase):
    def test_spline_ends(self):
        self.assertEqual(model.catmull_rom(0.0, 1, 2, 3, 4), 2)
        self.assertEqual(model.catmull_rom(1.0, 1, 2, 3, 4), 3)

    def test_fixed_replay_is_in_step(self):
        fr = straight()
        for clock in (1.0, 2.37, 5.111, 8.5):
            x = model.phantom_replay_pos(fr, clock)[0]
            self.assertAlmostEqual(x / 40.0, clock, delta=0.003)

    def test_stock_replay_was_one_frame_behind(self):
        fr = straight()
        for clock in (1.0, 2.37, 5.111, 8.5):
            x = model.phantom_replay_pos(fr, clock, PHANTOM_SPLINE_FIRST_STOCK, patched=False)[0]
            lag = clock - x / 40.0
            self.assertGreater(lag, 0.19)
            self.assertLess(lag, 0.215)

    def test_start(self):
        fr = straight(n=5)
        self.assertEqual(model.phantom_replay_pos(fr, 0.0), (0.0, 0.0, 0.0))

    def test_drives_on_across_the_line(self):
        """The finish lies up to one interval behind the last frame: the kart gets there in time."""
        fr = straight(n=20)
        last = fr[-1][0]
        for extra in (0.0, 0.05, 0.1, 0.2, 0.24):
            x = model.phantom_replay_pos(fr, last + extra)[0]
            self.assertAlmostEqual(x / 40.0, last + extra, delta=0.01)      # uneven frames: up to two game frames
        self.assertIsNone(model.phantom_replay_pos(fr, last + PHANTOM_RUN_ON + 0.01))

    def test_stock_ended_at_the_last_frame(self):
        fr = straight(n=20)
        self.assertIsNone(model.phantom_replay_pos(fr, fr[-1][0] + 0.01, PHANTOM_SPLINE_FIRST_STOCK, patched=False))
        x = model.phantom_replay_pos(fr, fr[-1][0] - 0.01, PHANTOM_SPLINE_FIRST_STOCK, patched=False)[0]
        self.assertLess(x / 40.0, fr[-2][0] + 0.01)      # still one frame behind


@unittest.skipUnless(EXE, "no original exe on this PC (.claude/sandbox/local.json)")
class Site(unittest.TestCase):
    def test_patched_exe_starts_at_frame_i_minus_1(self):
        data, _, _ = p.patch_exe(EXE, (p.FACTOR_200, p.FACTOR_250), (p.PULL_200, p.PULL_250), version="1.13")
        off = p.PE(data).va_to_off(PHANTOM_SPLINE_VA)
        orig = open(EXE, "rb").read()
        self.assertEqual(orig[off:off + 5], bytes.fromhex("BF FE FF FF FF"))     # mov edi,-2
        self.assertEqual(data[off:off + 5], bytes.fromhex("BF FF FF FF FF"))     # mov edi,-1
        for va in (PHANTOM_RUN_ON_VA, PHANTOM_REFLECT_VA):
            o = p.PE(data).va_to_off(va)
            self.assertEqual(data[o], 0xE9)                                       # jmp into .mod200


if __name__ == "__main__":
    unittest.main()
