"""Runterfall-Zeit (ROW_FALL, 1.14): the time from a kart's fall into the water (car animation 15) to its reset
(animation 20), with the value at given percents (sandbox; no keyboard, focus or mouse).

usage: fall_time_test.py <build dir> <out dir> <percent>[,<percent>...] [--drops N] [--char N] [--cls N]
  A time trial (class 5 = the tuning class with the 250 cc values) on Sumpf, player 1
  driven by the computer; N times (default 3), when it passes the place, its kart is set down there, standing,
  0.6 above open water ("water deep 1" of water_test.py on Sumpf; one drop per lap at most). Prints per drop
  the seconds from the fall to the reset, and the mean. A build without the value (before 1.14-pre135)
  ignores it: run it with 100 to compare.
  --cls 2: 150 cc (the value counts only in the tuning class).
"""
import os, struct, subprocess, sys, time
TOOLS = os.environ.get("MHK2_TOOLS", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, TOOLS)
import kart_size_test as K
import stats_test as S
import e2e_race as E
import topspeed as TS
from mhk2patch.pe import PE
G, T, P, f32 = K.G, K.T, S.P, K.f32


def opt(name, default):
    if name in sys.argv:
        i = sys.argv.index(name)
        v = type(default)(sys.argv[i + 1])
        del sys.argv[i:i + 2]
        return v
    return default


TRACK, DROPS, CHAR, CLS = 7, opt("--drops", 3), opt("--char", 0), opt("--cls", 5)
build, outdir, pcts = sys.argv[1:4]
PCTS = [int(v) for v in pcts.split(",")]
PLACE = (-309, 70, 2.42, 0.50)      # x, z, the water surface, the track progress there ("water deep 1" of water_test.py)
os.makedirs(outdir, exist_ok=True)
data = bytearray(open(os.path.join(build, "MHK2-XXL.exe"), "rb").read())
BASE = P.IMAGE_BASE + next(r for n, r, *_ in PE(data).sections() if n.rstrip(b"\0") == P.KART_SECTION)
os.environ["E2E_PLANNERS"] = "%X" % BASE
exe = os.path.join(T.GAME, "fall_time_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
               check=True, stdout=subprocess.DEVNULL)
out = open(os.path.join(outdir, "fall_%s.txt" % os.path.basename(os.path.normpath(build))), "a", encoding="utf-8")


def say(line):
    print(line, flush=True)
    print(line, file=out, flush=True)


def vec(g, a):
    return struct.unpack("<3f", g.read(a, 12))


def run(g, pct):
    T.restore()
    S.tuning(g, (155, 200, 100, 100, 100, 100, 100, 100))
    if hasattr(P, "FALL_VALUE"):
        g.write(g.gp + P.FALL_VALUE, struct.pack("<i", pct))
        g.write(g.gp + P.FALL_MARK, struct.pack("<I", P.FALL_MAGIC))
    g.write(g.gp + 0x58, struct.pack("<i", CHAR))
    g.start_time_trial(CLS, TRACK, mode=0)
    time.sleep(0.3)
    if hasattr(P, "FALL_VALUE"):
        assert struct.unpack("<i", g.read(g.gp + P.FALL_VALUE, 4))[0] == pct
    E.take_over(g, 0)
    c = K.cars(g)[0]
    anim = lambda: struct.unpack("<i", g.read(c + P.CAR_ANIM, 4))[0]
    times, other = [], []
    t_wait = g.race_time() + 6.0
    n = 0
    t_end = g.race_time() + 240.0
    while n < DROPS and g.race_time() < t_end and g.u32(c + 0x2D0) <= 2:     # (until the finish)
        while g.race_time() < t_wait:
            time.sleep(0.02)
        if anim() in (15, 20) or abs(f32(g, c + 0x224) % 1.0 - PLACE[3]) > 0.012:     # as water_test.py: only
            time.sleep(0.005)                                                           # where the kart is near it
            continue
        x, z, y, _ = PLACE
        body = g.u32(g.u32(g.u32(c + 0x44) + 0x10) + 4)
        try:
            at = TS.find_pos(g.h, body, vec(g, c + 0x10))
        except (SystemExit, OSError):
            continue
        vel = TS.find_vel(g.h, at, vec(g, c + P.CAR_VELOCITY))
        if not vel:
            continue
        g.write(vel, bytes(12))
        g.write(at, struct.pack("<3f", x, y + 0.285 + 0.6, z))
        t_set = g.race_time()
        t_fall = t_reset = None
        shot = False
        while g.race_time() - t_set < 12.0:
            a, now = anim(), g.race_time()
            if t_fall is None:
                if a == 15:
                    t_fall = now
                elif a == 20:
                    other.append("reset without a fall after %.2f s" % (now - t_set))
                    break
                elif now - t_set > 3.0:
                    other.append("no fall within 3 s")
                    break
            else:
                if not shot and now - t_fall > 0.5:
                    g.shot(os.path.join(outdir, "fall_%d_%d.png" % (pct, n)))
                    shot = True
                if a != 15:
                    t_reset = now
                    times.append(t_reset - t_fall)
                    if a != 20:
                        other.append("after the fall animation %d" % a)
                    break
            time.sleep(0.003)
        n += 1
        t_wait = g.race_time() + 4.0
    mean = sum(times) / len(times) if times else float("nan")
    say("%s, track %d, class %d, character %d, Runterfall-Zeit %3d %%: fall to reset %s s, mean %.2f s%s"
        % (os.path.basename(os.path.normpath(build)), TRACK, CLS, CHAR, pct, " ".join("%.2f" % t for t in times), mean,
           ("; " + "; ".join(other)) if other else ""))


for pct in PCTS:
    g = G.Game(exe)
    try:
        run(g, pct)
    finally:
        g.kill()
        T.restore()
        time.sleep(1.0)
