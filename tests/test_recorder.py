"""The race recorder: deleting old recordings (race_recorder.py, race_recorder.pyw). No game, no window."""
import datetime
import importlib.machinery
import importlib.util
import json
import os
import sys
import tempfile
import unittest

TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
sys.path.insert(0, TOOLS)
import race_recorder as R  # noqa: E402

NOW = datetime.datetime(2026, 12, 20, 12, 0, 0)


def window_module():
    loader = importlib.machinery.SourceFileLoader("race_recorder_window", os.path.join(TOOLS, "race_recorder.pyw"))
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    old, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = old
    return mod


class DeleteOldRecordings(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = os.path.join(tmp.name, "video")
        self.data = os.path.join(tmp.name, "data")
        os.mkdir(self.dir)
        os.mkdir(self.data)

    def make(self, *names):
        for n in names:
            open(os.path.join(self.dir, n), "w").close()

    def test_age_and_keep(self):
        self.make("2026-12-06 00-00-34.mkv", "2026-12-12 23-15-38.mkv", "2026-12-12 23-15-37.m4a",
                  "2026-12-13 11-59-59.mkv", "2026-12-13 12-00-00.mkv", "2026-12-19 23-45-51.mkv")
        gone = R.delete_old_recordings(self.dir, self.data, 7, ["2026-12-12 23-15-38"], NOW)
        self.assertEqual(gone, ["2026-12-06 00-00-34.mkv", "2026-12-13 11-59-59.mkv"])
        self.assertEqual(len(os.listdir(self.dir)), 4)

    def race(self, base, video=None, text=None):
        open(os.path.join(self.data, base + ".csv"), "w").close()
        with open(os.path.join(self.data, base + ".json"), "w") as f:
            f.write(text or json.dumps({"video": video, "video_t": 1.0} if video else {}))

    def races(self):
        return sorted({n.split(".")[0] for n in os.listdir(self.data)})

    def test_race_data_goes_with_its_video(self):
        self.race("20261206_000455_c5_t0", "2026-12-06 00-04-40.mkv")    # old
        self.race("20261213_003000_c5_t0", "2026-12-12 23-15-38.mkv")    # of a kept video
        self.race("20261213_120500_c5_t0", "2026-12-13 11-50-00.mkv")    # its video is just too old
        self.race("20261210_100000_c5_t0")                               # no video: its own date
        self.race("20261210_110000_c5_t0")                               # the same, in keep
        self.race("20261210_120000_c5_t0", text="{broken")               # unknown video: stays
        self.race("20261219_014755_c0_t0", "2026-12-19 01-46-02.mkv")    # new
        open(os.path.join(self.data, "notes.csv"), "w").close()
        gone = R.delete_old_recordings(self.dir, self.data, 7, ["2026-12-12 23-15-38", "20261210_110000_c5_t0"], NOW)
        self.assertEqual(len(gone), 6)
        self.assertEqual(self.races(), ["20261210_110000_c5_t0", "20261210_120000_c5_t0", "20261213_003000_c5_t0",
                                        "20261219_014755_c0_t0", "notes"])

    def test_only_recordings(self):
        mine = ["my best race.mkv", "2026-12-01 10-00-00 best.mkv", "2026-12-01 10-00-00.mp4",
                "2026-99-01 10-00-00.mkv"]
        self.make(*mine, "2026-12-01 10-00-00 (2).mkv", "2026-12-01 10-00-00.audio.json")
        self.assertEqual(len(R.delete_old_recordings(self.dir, self.data, 1, [], NOW)), 2)
        self.assertEqual(sorted(os.listdir(self.dir)), sorted(mine))

    def test_nothing_deleted(self):
        self.make("2026-12-01 10-00-00.mkv")
        self.assertEqual(R.delete_old_recordings(self.dir, self.data, 0, [], NOW), [])
        self.assertEqual(R.delete_old_recordings(os.path.join(self.dir, "none"), self.data, 7, [], NOW), [])
        self.assertEqual(R.delete_old_recordings(self.dir, self.data, 7, ["2026-12-01 10-00-00.mkv"], NOW), [])
        for days, keep in ((7, ["12.12. 23:15"]), (7, "2026-12-01 10-00-00"), ("7", []), (-1, []), (True, [])):
            with self.assertRaises(ValueError):
                R.delete_old_recordings(self.dir, self.data, days, keep, NOW)
        self.assertEqual(os.listdir(self.dir), ["2026-12-01 10-00-00.mkv"])

    def test_store(self):
        w = window_module()
        w.OUT = os.path.dirname(self.dir)
        w.STORE = os.path.join(w.OUT, "recorder.json")
        for n in ("2020-01-01 10-00-00.mkv", "2020-01-02 10-00-00.mkv"):
            self.make(n)
        self.assertEqual(w.delete_old(), ([], None))            # no file: never
        with open(w.STORE, "w") as f:
            json.dump({"quality": "small", "delete_after_days": 7, "keep": ["2020-01-02 10-00-00"]}, f)
        w.save_choices(w.load_choices())                        # the window's Start keeps both
        self.assertEqual(w.delete_old(), (["2020-01-01 10-00-00.mkv"], None))
        with open(w.STORE, "w") as f:
            f.write('{"delete_after_days": 7, "keep": ["2020-01-02 10-00-00"')
        gone, err = w.delete_old()
        self.assertTrue(gone == [] and err)
        w.save_choices({"delete_after_days": 1})                # a broken file is not overwritten
        with open(w.STORE) as f:
            self.assertIn("2020-01-02", f.read())


if __name__ == "__main__":
    unittest.main()
