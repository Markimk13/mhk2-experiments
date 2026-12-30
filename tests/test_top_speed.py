"""The speed that the top speeds count (model.counted_speed, st_frame in payload/stats.py)."""
import unittest

import helpers  # noqa: F401
from mhk2patch import model


def run(speeds, fps=60):
    return max(model.counted_speed([(1 / fps, v / 3.6) for v in speeds])) * 3.6


class TopSpeed(unittest.TestCase):
    def test_jolts_do_not_count(self):
        for fps in (30, 60, 200):
            base = [300] * (2 * fps)
            frames = max(1, int(0.033 * fps))                       # Winter, Rakete: 358 -> 384 km/h for a frame or two
            self.assertLess(run(base + [326] * frames + [300] * fps, fps), 303)
            self.assertLess(run(base + [400] * int(0.09 * fps) + [200] * fps, fps), 306)

    def test_real_speed_counts(self):
        for fps in (30, 60, 200):
            up = [min(450, 60 + 240 * k / fps) for k in range(2 * fps)]     # 240 km/h per second, then the top speed
            self.assertAlmostEqual(run(up + [450] * int(0.25 * fps), fps), 450, delta=0.5)
            self.assertGreater(run(up[:int(1.5 * fps)] + [0] * fps, fps), 420 - 240 * 0.25)   # a wall before it is reached

    def test_never_above_the_speed(self):
        speeds = [(0.016, (k * 37 % 101) / 2) for k in range(500)]
        self.assertTrue(all(c <= v for c, (_, v) in zip(model.counted_speed(speeds), speeds)))


if __name__ == "__main__":
    unittest.main()
