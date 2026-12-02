"""A set-back counts as an *Unfall* (1.12): the stats' crash count and the race's crash flag.

usage: crash_reset_test.py <build dir> <out dir>

A time trial (250 cc, Ägypten) with full throttle; after 3 s the player's kart gets the game's own
message "reset car" (as the "lap" code at 0x406EF0 sends it, through the command slot on the
game's thread), which sets it back onto the path and plays the respawn animation (car+29Ch 20),
the same as after a fall from the track. Checks: the animation 20 was seen, "crashes" grew by one,
RT_FLAGS has RT_CRASH, and the finish does not give "Fehlerfrei".
"""
import os
import shutil
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_flow as F
import ghostlib as G
import ghosttest as T

P, check, i32 = F.P, F.check, F.i32
MSG_MGR = 0x004012B0         # the message system (returns this for the next two)
MSG_ID = 0x00465380          # id of a message name (this = MSG_MGR(), arg: the name)
MSG_POST = 0x00463BA0        # post (this = MSG_MGR(), args: target, id, 0)
RESET_CAR = 0x00595F2C       # "reset car"


def run(g, out):
    g.start_time_trial(4, 3)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    while g.race_time() < 3.0:
        time.sleep(0.05)
    car = g.car()
    crashes0 = i32(g, g.gp + P.ST["crashes"])
    flags0 = i32(g, P.RT_FLAGS)
    mgr = g.r.call(MSG_MGR)
    mid = g.r.call(MSG_ID, ecx=mgr, args=(RESET_CAR,))
    g.r.call(MSG_POST, ecx=mgr, args=(car + 0x2C, mid, 0))
    seen, t0 = set(), time.time()
    while time.time() - t0 < 2.5:
        seen.add(i32(g, car + P.CAR_ANIM))
        time.sleep(0.002)
    crashes1 = i32(g, g.gp + P.ST["crashes"])
    check("the reset plays the respawn animation 20 (seen %s)" % sorted(seen), P.CAR_ANIM_RESPAWN in seen)
    check("the reset counts one crash (%d -> %d)" % (crashes0, crashes1), crashes1 == crashes0 + 1)
    check("the race has the crash flag", bool(i32(g, P.RT_FLAGS) & P.RT_CRASH), "flags %X -> %X" % (flags0, i32(g, P.RT_FLAGS)))
    g.shot(os.path.join(out, "reset.png"))
    T.finish(g, (30.0, 30.0, 30.0))
    time.sleep(1.5)
    check("the finished race keeps its crash flag (no 'Perfektes Rennen')", bool(i32(g, P.RT_FLAGS) & P.RT_CRASH))
    return g


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "st_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_cr")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    T.restore()
    g = G.Game(exe)
    try:
        g = run(g, out)
    finally:
        g.kill()
        time.sleep(1.0)
        shutil.copyfile(texts + ".bak_cr", texts)
        os.remove(texts + ".bak_cr")
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
