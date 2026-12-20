"""The race recorder: deleting old recordings, the pause while the game is not in front, race time to
video time (race_recorder.py, race_recorder.pyw). No game, no window."""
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


class PauseWhileTabbedOut(unittest.TestCase):
    def watch(self, looks, first=False):
        """Run a FrontWatch over [(time, the game is out), ...]; returns (pauses, calls of changed)."""
        calls, at = [], {}
        pauses = R.Pauses()
        w = R.FrontWatch(lambda: at["out"], pauses, calls.append, now=lambda: at["now"])
        for at["now"], at["out"] in looks:
            w.step(first)
            first = False
        return pauses, calls

    def test_pause_and_return(self):
        pauses, calls = self.watch([(10, False), (11, True), (11.2, True), (11.3, True), (20, True), (21, False)])
        self.assertEqual((pauses.spans, calls), ([[11.3, 21]], [True, False]))

    def test_short_focus_loss(self):
        pauses, calls = self.watch([(10, True), (10.25, True), (10.3, False), (10.4, True), (10.6, True), (10.65, False)])
        self.assertEqual((pauses.spans, calls), ([], []))

    def test_out_at_start_and_end(self):
        pauses, _ = self.watch([(10, True), (15, False), (20, True), (20.5, True), (30, True)], first=True)
        self.assertEqual(pauses.spans, [[10, 15], [20.5, None]])
        self.assertTrue(pauses.active())
        self.assertEqual(pauses.clock(30) - pauses.clock(10), 5.5)

    def test_what_the_game_asks(self):
        """Out when the frame loop stands still: focus or activation lost (the Windows key in fullscreen
        clears only the activation), the window minimized or hidden; also the frame window minimized."""
        class Game:
            mem = {R.GAME_WINDOW: 0x1234, R.IN_FRONT: 1, R.ACTIVE: 1}

            def u32(self, a):
                return self.mem[a]

            def read(self, a, n):
                return bytes([self.mem[a]])

        class User:
            iconic, visible, frame_iconic = 0, 1, 0

            def IsIconic(self, h):
                return self.iconic if h == 0x1234 else self.frame_iconic if h == 0x99 else 0

            def GetAncestor(self, h, how):
                return 0x99 if (h, how) == (0x1234, 2) else None

            def IsWindowVisible(self, h):
                return self.visible if h == 0x1234 else 0

        g, u = Game(), User()
        out = R.tabbed_out(g, u)
        self.assertFalse(out())
        for key in (R.IN_FRONT, R.ACTIVE):
            g.mem[key] = 0
            self.assertTrue(out(), hex(key))
            g.mem[key] = 1
        for attr, value in (("iconic", 1), ("visible", 0), ("frame_iconic", 1)):
            setattr(u, attr, value)
            self.assertTrue(out(), attr)
            setattr(u, attr, 1 - value)
        g.mem[R.GAME_WINDOW] = 0                 # no window yet: only the bytes count
        self.assertFalse(out())

    def test_clock(self):
        p = R.Pauses()
        self.assertEqual((p.clock(7), p.settled(7), p.active()), (7, True, False))
        p.begin(10)
        self.assertEqual((p.clock(9), p.clock(10), p.clock(12), p.settled(12)), (9, 10, 10, False))
        p.end(14)
        p.begin(20)
        p.end(21)
        self.assertEqual((p.clock(12), p.clock(15), p.clock(25)), (10, 11, 20))
        self.assertEqual([p.inside(w) for w in (9.9, 10, 13.9, 14, 20.5, 21)], [False, True, True, False, True, False])
        self.assertEqual((p.settled(21.5), p.settled(22)), (False, True))


class StuckCapture(unittest.TestCase):
    """A capture that sends no picture while the game is in front ends its file (VideoCapture.watch_stall);
    a pause and the second after it do not count."""

    class Proc:
        def __init__(self):
            self.ended, self.stdin = None, self

        def poll(self):
            return self.ended

        def write(self, b):
            self.ended = 0

        closed = False

        def close(self):
            pass

        def flush(self):
            pass

        def kill(self):
            self.ended = -9

    def run_watch(self, pauses, last_new, started=1.0, wait=0.4):
        logs = []
        v = R.VideoCapture("ffmpeg", ("x", []), 0, ".", log=logs.append, pauses=pauses)
        v.STALL, v.STALL_POLL = 0.15, 0.02
        v.started, v.last_new = started, last_new
        proc = self.Proc()
        import threading
        import time
        t = threading.Thread(target=v.watch_stall, args=(proc,))
        t.start()
        t.join(wait)
        v.stop_event.set()
        t.join()
        return proc.ended is not None, v.stalls, logs

    def test_stuck(self):
        import time
        ended, stalls, logs = self.run_watch(R.Pauses(), time.time())
        self.assertEqual((ended, stalls, len(logs)), (True, 1, 1))

    def test_pictures_come(self):
        import time
        p = R.Pauses()
        ended, stalls, _ = self.run_watch(p, time.time() + 5)      # the video time grows
        self.assertEqual((ended, stalls), (False, 0))

    def test_not_while_paused_nor_before_the_first_picture(self):
        import time
        p = R.Pauses()
        p.begin(time.time() - 10)
        self.assertEqual(self.run_watch(p, 0)[:2], (False, 0))
        self.assertEqual(self.run_watch(R.Pauses(), 0, started=None)[:2], (False, 0))
        p.end(time.time())                                          # back: one second more for the first picture
        self.assertEqual(self.run_watch(p, 0, wait=0.6)[:2], (False, 0))


class RaceTimeToVideoTime(unittest.TestCase):
    def shifts(self, samples, zero=100.0):
        s = R.ClockShifts(zero)
        new = sum(s.sample(t, at) for t, at in samples)
        self.assertEqual(new, len(s.shifts))
        return s.shifts

    @staticmethod
    def run_of(t0, t1, offset, late=()):
        """Samples at 100 per second of race time, `offset` ahead of it; those in `late` come 80 ms late."""
        return [(k / 100, k / 100 + offset + (0.08 if k in late else 0.004 * (k % 3)))
                for k in range(int(t0 * 100), int(t1 * 100))]

    def test_no_stop(self):
        self.assertEqual(self.shifts(self.run_of(0, 20, 100.0)), [])

    def test_late_samples_are_no_stop(self):
        self.assertEqual(self.shifts(self.run_of(0, 20, 100.0, late={300, 301, 302, 303, 900})), [])

    def test_two_stops(self):
        got = self.shifts(self.run_of(0, 5, 100.0) + self.run_of(5, 9, 115.0, late={500}) + self.run_of(9, 12, 115.5))
        self.assertEqual(got, [[5.0, 15.0], [9.0, 15.5]])
        meta = {"video": "x.mkv", "video_t": 100.0, "audio_t": 101.0, "shifts": got}
        self.assertEqual([R.media_time(meta, t) for t in (0, 4.99, 5, 8, 9, 60)], [100, 104.99, 120, 123, 124.5, 175.5])
        self.assertEqual(R.media_time(meta, 6, "audio_t"), 122)

    def test_clock_jumps_ahead(self):
        self.assertEqual(self.shifts(self.run_of(0, 5, 100.0) + [(t, t + 99.7) for t in (5.3, 5.31, 5.6, 5.9)]), [[5.3, -0.3]])

    def test_old_file(self):
        self.assertEqual(R.media_time({"video": "x.mkv", "video_t": 143.0}, 2.5), 145.5)


if __name__ == "__main__":
    unittest.main()
