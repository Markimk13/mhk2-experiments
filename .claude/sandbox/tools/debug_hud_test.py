"""The debug display (1.13): only `patch_200cc.py --debug-hud on` shows it, and its "when" fields.

usage: debug_hud_test.py <build dir> <out dir>

1. Switch off (the fixtures' settings.dat): a time trial, a screenshot (off.png, no display) and
   the stamps still work (the race recorder reads them). The start (animation 20 at clock 0, as
   after a restart) counts no crash.
2. `--debug-hud on` into the game folder's settings.dat, a race against computer karts (250 cc,
   Ägypten) with full throttle: screenshots at 3 s (on.png) and after a "reset car" sent to the
   player's kart (reset.png). Checks: the reset counts a crash, DBG_CRASH_T is the race clock of
   that frame, DBG_CRASH_ANIM is 20; the switch is set in the file and read by the game.
Compare the pictures with the printed values: the HUD's text is drawn, not kept anywhere.
"""
import os
import shutil
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_flow as F   # noqa: E402
import ghostlib as G         # noqa: E402
import ghosttest as T        # noqa: E402
from crash_reset_test import MSG_MGR, MSG_ID, MSG_POST, RESET_CAR   # noqa: E402

P, check, i32, f32 = F.P, F.check, F.i32, F.f32
SETTINGS = os.path.join(T.GAME, "settings.dat")


def reset_car(g):
    mgr = g.r.call(MSG_MGR)
    mid = g.r.call(MSG_ID, ecx=mgr, args=(RESET_CAR,))
    g.r.call(MSG_POST, ecx=mgr, args=(g.car() + 0x2C, mid, 0))


def wait_race(g, t):
    t0 = time.time()
    while g.race_time() < t:
        if time.time() - t0 > 60:
            raise SystemExit("the race clock did not reach %g s" % t)
        time.sleep(0.05)


def dump(g, title):
    car = g.car()
    print("%s: t %.3f anim %d lap %d item %d | crashes %d (t %.2f, %d -> %d) used %d hit by %d hits %d"
          % (title, g.race_time(), i32(g, car + P.CAR_ANIM), i32(g, car + P.CAR_LAPS), i32(g, car + P.CAR_HELD_POWERUP),
             i32(g, P.RT_N_CRASH), f32(g, P.DBG_CRASH_T), i32(g, P.DBG_CRASH_PREV), i32(g, P.DBG_CRASH_ANIM),
             i32(g, P.RT_N_USED), i32(g, P.RT_N_HIT), i32(g, P.RT_N_GIVEN)), flush=True)


def crash(g, out, name):
    """A reset: the first crash counted after it (the kart may hit walls on its own too, with
    computer karts around)."""
    n0 = i32(g, P.RT_N_CRASH)
    reset_car(g)
    t0, t_seen, anim, ct = time.time(), None, None, None
    while time.time() - t0 < 2.5:
        if t_seen is None and i32(g, P.RT_N_CRASH) > n0:
            t_seen, anim, ct = g.race_time(), i32(g, P.DBG_CRASH_ANIM), f32(g, P.DBG_CRASH_T)
        time.sleep(0.002)
    check("%s: the reset counts a crash" % name, t_seen is not None)
    check("%s: DBG_CRASH_ANIM is the respawn (20)" % name, anim == P.CAR_ANIM_RESPAWN, "%s" % anim)
    ct = ct or 0.0
    check("%s: DBG_CRASH_T is the race clock when it was counted (%.3f, seen at %s)" % (name, ct, t_seen),
          t_seen is not None and abs(ct - t_seen) < 0.1)
    dump(g, name)
    g.shot(os.path.join(out, name + ".png"))


def run(out):
    # 1. off
    T.restore()
    P.debug_hud(SETTINGS, "off")
    g = G.Game(EXE)
    try:
        g.start_time_trial(4, 3)
        g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
        wait_race(g, 3.0)
        check("off: the game reads no switch", i32(g, g.gp + P.DBG_MARK) != P.DBG_MAGIC)
        # the harness's race starts like a restart: the kart in the respawn animation 20 at clock 0
        check("off: the start counts no crash (1.13 fix)", i32(g, P.RT_N_CRASH) == 0 or f32(g, P.DBG_CRASH_T) > 0.5,
              "crashes %d, last at %.2f" % (i32(g, P.RT_N_CRASH), f32(g, P.DBG_CRASH_T)))
        dump(g, "off")
        g.shot(os.path.join(out, "off.png"))
        crash(g, out, "off-reset")
    finally:
        g.kill()
        time.sleep(1.0)
    # 2. on
    T.restore()
    P.debug_hud(SETTINGS, "on")
    data = open(SETTINGS, "rb").read()
    check("on: the switch is in the file", struct.unpack_from("<I", data, P.DBG_MARK - 4)[0] == P.DBG_MAGIC)
    g = G.Game(EXE)
    try:
        g.start_time_trial(4, 3, 1)
        g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
        wait_race(g, 3.0)
        check("on: the game read the switch", i32(g, g.gp + P.DBG_MARK) == P.DBG_MAGIC)
        dump(g, "on")
        g.shot(os.path.join(out, "on.png"))
        wait_race(g, 8.0)
        crash(g, out, "reset")
        wait_race(g, 14.0)
        dump(g, "later")
        g.shot(os.path.join(out, "later.png"))
    finally:
        g.kill()
        time.sleep(1.0)
        T.restore()


def main():
    global EXE
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    EXE = os.path.join(T.GAME, "dbg_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), EXE, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_dbg")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    try:
        run(out)
    finally:
        shutil.copyfile(texts + ".bak_dbg", texts)
        os.remove(texts + ".bak_dbg")
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
