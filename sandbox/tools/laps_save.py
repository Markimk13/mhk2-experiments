"""The number of laps in the save: set 5, start a race (the game writes settings.dat), start the game again (sandbox only).

usage: laps_save.py <build dir>
"""
import os
import struct
import subprocess
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import classtest as C          # noqa: E402

P, G, T = C.P, C.G, C.T


def main():
    exe = os.path.join(T.GAME, "laps_save.exe")
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(sys.argv[1], "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    C.NEW_EXE = exe
    lap0 = lambda g: struct.unpack("<i", g.read(C.km_field("km_lap0"), 4))[0]
    value = lambda g: struct.unpack("<i", g.read(g.gp + P.LAPS_VALUE, 4))[0]
    C.restore()
    try:
        for start in (0, 1):
            g = G.Game(exe)
            try:
                g.page(C.PAGE_CHAMP)
                time.sleep(0.6)
                if start:
                    T.check("after the restart: the laps", value(g), 5)
                else:
                    C.set_i32(g, P.LAPS_VALUE, 5)
                g.page(0)
                time.sleep(0.3)
                g.start_time_trial(2, 3, mode=1)
                T.check("the race starts", T.wait_racing(g), True)
                T.check("start %d: the counter's start" % start, lap0(g), -2)
            finally:
                g.kill()
                time.sleep(1.0)
            save = open(os.path.join(T.GAME, "settings.dat"), "rb").read()
            T.check("settings.dat", struct.unpack_from("<i", save, P.LAPS_VALUE - 4)[0], 5)
    finally:
        C.restore()
    print("RESULT", "ok" if not T.OK[1] else "%d FAILED" % T.OK[1])
    sys.exit(1 if T.OK[1] else 0)


if __name__ == "__main__":
    main()
