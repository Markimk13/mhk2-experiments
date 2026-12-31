"""The evaluation of the physics check (sandbox/tools/phys_eval.py): events, places and statistics."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sandbox", "tools"))
import phys_eval as E  # noqa: E402


def drive(seconds=4.0, hz=200, speed=50.0):
    """A kart that drives straight on along x, as columns of a recording."""
    n = int(seconds * hz)
    k = {c: [0.0] * n for c in "y z vy vz fy fz ux uz brk thr route char prog".split()}
    k.update({c: [1.0] * n for c in "fx uy c0 c1 c2 c3".split()})
    k["t"] = [i / hz for i in range(n)]
    k["vx"] = [speed] * n
    k["x"] = [speed * t for t in k["t"]]
    return k


def kinds(k):
    raw, v = E.raw_events(E.grid(k))
    return sorted(kind for _, kind, _ in E.first_ones(raw, v))


class Events(unittest.TestCase):
    def test_nothing_happens(self):
        for hz in (60, 200):
            self.assertEqual(kinds(drive(hz=hz)), [])

    def test_loss_at_both_rates(self):
        for hz in (60, 200):
            k = drive(hz=hz)
            k["vx"] = [50.0 if t < 2 else 40.0 for t in k["t"]]
            self.assertEqual(kinds(k), ["loss"])

    def test_braking_is_no_loss(self):
        k = drive()
        k["vx"] = [50.0 if t < 2 else 40.0 for t in k["t"]]
        k["brk"] = [1.0] * len(k["t"])
        self.assertEqual(kinds(k), [])

    def test_kick_turn_tilt_air(self):
        k = drive()
        k["vy"] = [0.0 if t < 2 else 10.0 for t in k["t"]]
        self.assertEqual(kinds(k), ["kick"])
        k = drive()
        k["fx"] = [1.0 if t < 2 else math.cos(0.4) for t in k["t"]]
        k["fz"] = [0.0 if t < 2 else math.sin(0.4) for t in k["t"]]
        self.assertEqual(kinds(k), ["turn"])
        k = drive()
        k["uy"] = [1.0 if t < 2 else math.cos(0.2) for t in k["t"]]
        k["ux"] = [0.0 if t < 2 else math.sin(0.2) for t in k["t"]]
        self.assertEqual(kinds(k), ["tilt"])
        k = drive()
        for c in ("c0", "c1", "c2", "c3"):
            k[c] = [float(not 2 < t < 2.4) for t in k["t"]]
        self.assertEqual(kinds(k), ["air"])

    def test_a_crash_is_one_event(self):
        k = drive()
        k["vx"] = [50.0 if t < 2 else 40.0 if t < 2.5 else 30.0 for t in k["t"]]
        self.assertEqual(kinds(k), ["loss"])

    def test_set_back(self):
        k = drive()
        k["x"] = [50 * t - (0 if t < 2 else 60) for t in k["t"]]
        self.assertEqual(kinds(k), ["reset"])


class Statistics(unittest.TestCase):
    def test_fisher(self):
        self.assertAlmostEqual(E.fisher(3, 4, 1, 4), 0.4857, 3)
        self.assertAlmostEqual(E.fisher(5, 10, 5, 10), 1.0)

    def test_rank_z(self):
        self.assertAlmostEqual(E.rank_z([1, 2, 3, 4], [1, 2, 3, 4]), 0.0)
        self.assertGreater(E.rank_z([11, 12, 13, 14, 15], [1, 2, 3, 4, 5]), 2.5)

    def test_cmh(self):
        self.assertAlmostEqual(E.cmh([(5, 10, 5, 10), (2, 8, 2, 8)]), 0.0)
        self.assertGreater(E.cmh([(9, 10, 2, 10), (8, 10, 3, 10)]), 3)

    def test_characters_count_against_themselves(self):
        x = [(0, 40.0), (1, 50.0)] * 5
        y = [(0, 40.0)] * 5 + [(1, 50.0)] * 10
        self.assertAlmostEqual(E.speed_z(x, y)[1], 0.0)

    def test_apart(self):
        self.assertEqual([f[1] for f in E.apart([(5, 10), (4, 12), (3, 30), (6, 98)], 100)], [98, 10, 30])

    def test_places(self):
        s = {"way": 100.0, "events": [{"kart": 1, "char": 2, "kind": "loss", "prog": 1.25}],
             "passes": [(1, c, 50.0, 49.0) for c in range(20)]}
        r = E.Runs([s], 100.0)
        self.assertEqual(r.at(2, ("loss",)), (1, 2))
        self.assertEqual(r.at(5, ("loss",)), (0, 2))


class Mishaps(unittest.TestCase):
    def kart(self, states, speed=30.0):
        n = len(states)
        v = speed if isinstance(speed, list) else [speed] * n
        zero = [0.0] * n
        return {"t": [10 + i / 200.0 for i in range(n)], "cstate": states, "vx": v, "vz": zero, "prog": [0.5] * n, "x": zero, "z": zero,
                "route": zero}

    def kinds(self, *a):
        return [m[1] for m in E.mishaps(self.kart(*a))]

    def test_a_crash_counts_when_it_takes_speed(self):
        st = [0] * 100 + [16] * 50
        self.assertEqual(self.kinds(st), [])
        self.assertEqual(self.kinds(st, [30.0] * 100 + [20.0] * 50), ["crash"])

    def test_the_reset_after_a_fall_is_the_same_mishap(self):
        self.assertEqual(self.kinds([0] * 50 + [15] * 250 + [20] * 50), ["fall"])
        self.assertEqual(self.kinds([0] * 50 + [20] * 50), ["reset"])

    def test_clusters_take_every_point_once_and_wrap_round_the_lap(self):
        found = E.clusters([(99, "a"), (0, "b"), (1, "c"), (50, "d")], 100, 5)
        self.assertEqual([len(g) for _, g in found], [3, 1])



class Sudden(unittest.TestCase):
    """The jerks of a placed drive."""

    @staticmethod
    def rows(speeds, dt=0.005):
        return [[i * dt, 0, 0, 0, v / 3.6, 0, 0] for i, v in enumerate(speeds)]

    def test_braking_is_none(self):
        self.assertEqual(E.sudden(self.rows([200 - 0.7 * i for i in range(50)])), 0)

    def test_the_point_on_burg(self):
        # 2026-12-31: 3.7 km/h less in each of three steps on flat road
        self.assertAlmostEqual(E.sudden(self.rows([164.1, 160.5, 156.7, 153.1, 153.5, 153.8])), 11.0, places=5)

    def test_same_at_60_fps(self):
        self.assertEqual(E.sudden(self.rows([200 - 2.3 * i for i in range(20)], 1 / 60)), 0)
        self.assertGreater(E.sudden(self.rows([200, 190, 191], 1 / 60)), 9)


if __name__ == "__main__":
    unittest.main()
