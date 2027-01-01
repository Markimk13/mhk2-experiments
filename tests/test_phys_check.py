"""The short plan of the physics check (sandbox/tools/phys_check.py): Insel's landing, judged by the mean of many drives."""
import os
import sys
import unittest

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sandbox", "tools")
sys.path.insert(0, TOOLS)
import phys_check as C  # noqa: E402
import phys_race as R  # noqa: E402

# km/h lost in single drives, spread as measured: 0 to 96 in every build
OLD = [0, 5, 10, 20, 25, 30, 35, 40, 50, 60, 75, 96] * 6


class Landing(unittest.TestCase):
    def test_same_spread_is_no_fault(self):
        self.assertFalse(C.harder(OLD, OLD)[2])
        self.assertFalse(C.harder([x + 5 for x in OLD], OLD)[2])

    def test_harder_in_the_mean(self):
        self.assertTrue(C.harder([min(x + 22, 96) for x in OLD], OLD)[2])

    def test_few_drives_prove_nothing(self):
        self.assertFalse(C.harder([96, 40, 30, 60], [0, 96, 40, 20])[2])

    def test_fixture_holds_every_drive(self):
        track, at, _ = C.LANDING
        s = R.read_states(os.path.join(C.STATES, "t%d_Formel1.state.gz" % (track + 1)))
        self.assertGreater(s[-1]["t"], s[max(at)]["t"] + 0.5)
        self.assertLess(max(q["t"] - p["t"] for p, q in zip(s, s[1:])), 0.006)

    def test_short_plan_has_it_for_both_builds(self):
        jobs = [j for j in C.plan_short("n", "o", "x") if j.get("pooled")]
        self.assertEqual(sorted(j["name"] for j in jobs), ["new", "old"])
        self.assertGreaterEqual(len(jobs[0]["at"]) * jobs[0]["reps"], 80)


if __name__ == "__main__":
    unittest.main()
