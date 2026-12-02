"""What the patch's stats and achievements do in the two-player modes (sandbox, no keys).

usage: twop_probe.py <build dir> <out dir> [mode ...]

Per mode (default 2 duel, 3 championship of two players; 1 for comparison): starts a race of
150 cc on Moorhuhn X, drives both karts at full throttle for a few seconds, puts an achievement
into the popup queue and takes pictures of the split screen, then finishes with player 1 first
and prints the cars, the stats fields that changed and the achievements earned.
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

P = F.P
CARS = 0x5E8520


def cars(g):
    cm = g.u32(CARS)
    begin, end = g.u32(cm + 0x10), g.u32(cm + 0x14)
    return [g.u32(a) for a in range(begin, end, 4)]


def stats(g):
    out = {}
    for k, name in enumerate(P.ST_FIELDS):
        key = name.split()[0]
        raw = g.read(g.gp + P.ST[key], 4)
        out[key] = struct.unpack("<f" if name.endswith(" f") else "<i", raw)[0]
    return out


def ach(g):
    bits = g.u32(g.gp + P.ST["ach"]) | g.u32(g.gp + P.ST["ach2"]) << 32
    return [key for key, k in P.ACH.items() if bits >> k & 1]


def race(g, out, mode):
    s0, a0 = stats(g), ach(g)
    g.start_time_trial(2, 0, mode=mode)
    cl = cars(g)
    print("mode %d: %d cars, phantom flags %s" % (mode, len(cl), [g.read(c + 0x2AC, 1)[0] for c in cl]))
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    time.sleep(6.0)
    for k, c in enumerate(cl[:2]):
        v = struct.unpack("<3f", g.read(c + P.CAR_VELOCITY, 12))
        print("   car %d speed %.0f km/h" % (k, (v[0] ** 2 + v[2] ** 2) ** 0.5 * 3.6))
    g.write(P.ST_POP_Q, struct.pack("<I", 1 << P.ACH["kmh300"]))
    time.sleep(1.0)
    g.shot(os.path.join(out, "m%d_popup.png" % mode))
    tab = g.u32(g.u32(CARS) + 0x48)
    for k in range(len(cl)):
        g.write(tab + 4 * k, struct.pack("<i", k))
    for k in range(min(2, len(cl))):
        g.write(cl[k] + 0x258, struct.pack("<3fi", 30.0 + k, 30.0 + k, 30.0 + k, 3))
    time.sleep(3.0)
    s1, a1 = stats(g), ach(g)
    print("   stats changed:", {k: (s0[k], s1[k]) for k in s0 if s0[k] != s1[k]})
    print("   achievements new:", [k for k in a1 if k not in a0])
    for _ in range(60):
        try:
            if g.overlay_state() == 0x0E:
                break
        except Exception:
            pass
        time.sleep(0.25)
    time.sleep(1.0)
    g.shot(os.path.join(out, "m%d_result.png" % mode))


def main():
    build, out = sys.argv[1], sys.argv[2]
    modes = [int(m) for m in sys.argv[3:]] or [2, 3]
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "twop_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_2p")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    T.restore()
    try:
        for mode in modes:
            g = G.Game(exe)
            try:
                race(g, out, mode)
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        shutil.copyfile(texts + ".bak_2p", texts)
        os.remove(texts + ".bak_2p")
        T.restore()


if __name__ == "__main__":
    main()
