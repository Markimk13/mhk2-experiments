"""Pictures of the loading screens with the logo (the word EXPERIMENTS): the title, the menu, the tracks
(sandbox; no keyboard, focus or mouse).

usage: logo_look.py <build dir> <out dir> [track ...]      (tracks 1..8, default all)

Starts the game, takes a picture several times a second while it loads, then starts a time trial on
each track and goes back to the menu. Look at the pictures
_title_NNN, _track_N_NNN and _menu_N_NNN (the menu's loading after a race).
"""
import os
import shutil
import struct
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ghostlib as G    # noqa: E402
import ghosttest as T   # noqa: E402
import optest as O      # noqa: E402


class Shots:
    """Pictures in the background until the block ends."""
    def __init__(self, out, name):
        self.out, self.name, self.go, self.files = out, name, True, []

    def run(self):
        while self.go:
            p = os.path.join(self.out, "_%s_%03d.png" % (self.name, len(self.files)))
            try:
                O.shot(p)
                self.files.append(p)
            except (Exception, SystemExit):     # no window yet
                pass
            time.sleep(0.15)

    def __enter__(self):
        self.th = threading.Thread(target=self.run, daemon=True)
        self.th.start()
        return self

    def __exit__(self, *_):
        self.go = False
        self.th.join()
        print("%s: %d pictures" % (self.name, len(self.files)))


def main():
    build, out = sys.argv[1], sys.argv[2]
    tracks = [int(t) for t in sys.argv[3:]] or list(range(1, 9))
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    exe = os.path.join(T.GAME, "logo_look.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"),
                    exe, "60"], check=True, stdout=subprocess.DEVNULL)
    T.restore()
    pid = os.path.join(T.GAME, "game.pid")
    if os.path.exists(pid):
        os.remove(pid)
    g = None
    try:
        with Shots(out, "title"):
            g = G.Game(exe)
        for i, t in enumerate(tracks):
            with Shots(out, "track_%d" % t):
                n = g.start_time_trial(0, t - 1)
            with Shots(out, "menu_%d" % t):
                n = g.init_count()
                g.force_finish((170.0, 170.0, 170.0))
                g.wait_overlay(0x0E, 30)
                if g.select(0) == 0x13:
                    g.set_name("Logo")
                    g.select(0)
                g.select(2)                                 # "Hauptmenue"
                if not g.wait_menu(n):
                    raise SystemExit("not back in the menu")
    finally:
        if g is not None:
            g.kill()
        T.restore()


if __name__ == "__main__":
    main()
