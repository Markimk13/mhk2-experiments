"""Pictures of the result overlay (page 0Eh) in the race modes with opponents, with given places.

usage: result_look.py <build dir> <out dir> [mode:place[:place2] ...]

Default: 1:0 1:1 1:2 1:3 2:0:1 2:1:0 3:2:0 (mode 1 championship, 2 duel, 3 championship of two
players; places 0-based, the second one for player 2). Per race: the cars, the overlay's texts
and a picture <out>/m<mode>_p<places>.png, before it the HUD at HUD_SHOTS seconds after the
finish. ch:g / ch:s / ch:b / ch:n: a short challenge whose medal times give gold, silver, bronze
or none; pictures of the HUD after the finish (the medal message, 1.13). ch:d: the picture of the docs, made-up numbers of a
normal race with silver, gold still to beat (ch_d.png is screenshots/24-race-line.png). MHK2_GAME=game_en for the
English game data. <build dir> is a patcher output; the tool makes a test
build of it (prep_class5.py) and puts the build's text files into the sandbox game while it runs.
"""
import os
import re
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_flow as F
import gametexts
import ghostlib as G
import ghosttest as T

CARS = 0x5E8520
HUD_SHOTS = (0.5, 1.5, 3.0)     # seconds after the finish: pictures <stem>_hud<t>.png


def cars(g):
    cm = g.u32(CARS)
    begin, end = g.u32(cm + 0x10), g.u32(cm + 0x14)
    return [g.u32(a) for a in range(begin, end, 4)]


def race(g, out, mode, places):
    g.start_time_trial(1, 0, mode=mode)
    time.sleep(2.0)
    cl = cars(g)
    print("mode %d: %d cars" % (mode, len(cl)))
    race_obj = g.u32(CARS)
    tab = g.u32(race_obj + 0x48)
    for k, p in enumerate(places):
        g.write(tab + 4 * k, struct.pack("<i", p))
    for k in range(len(places)):
        g.write(cl[k] + 0x258, struct.pack("<3fi", 30.0 + k, 30.0 + k, 30.0 + k, 3))
    stem = "m%d_p%s" % (mode, "_".join(str(p) for p in places))
    for k, t in enumerate(HUD_SHOTS):           # the HUD between the finish and the overlay
        time.sleep(t - (HUD_SHOTS[k - 1] if k else 0.0))
        g.shot(os.path.join(out, "%s_hud%.1f.png" % (stem, t)))
    for _ in range(80):
        try:
            if g.overlay_state() == 0x0E:
                break
        except Exception:
            pass
        time.sleep(0.25)
    time.sleep(1.5)
    texts = F.overlay_texts(g)
    for t in texts:
        print("   ", re.sub(r"<[^>]*>", "", t).replace("\n", " | "))
    name = stem + ".png"
    g.shot(os.path.join(out, name))
    print("    ->", name)


CH_MEDAL_SETS = {"g": (999.0, 999.0, 999.0), "s": (0.01, 999.0, 999.0), "b": (0.01, 0.01, 999.0),
                  "n": (0.01, 0.01, 0.01), "d": (0.01, 999.0, 999.0)}
DOC_TIME, DOC_MEDALS, DOC_DIST, DOC_TOP = 24.54, (23.87, 25.94, 28.60), 1247.0, 252 / 3.6      # ch:d


def ch_race(g, out, medal):
    """A short challenge (Moorhuhn X from its start line, 0.006 of the path), full throttle, with
    medal times that give the medal g / s / b or none (n); pictures of the HUD after the finish
    and of the result overlay."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools"))
    import patch_200cc as P
    g.write(P.CH_DATA, struct.pack("<I2f4f", 1, 0.0, 0.006, 0, 0, 0, 0))
    g.write(P.CH_MEDALS, struct.pack("<3f", *CH_MEDAL_SETS[medal]))
    g.start_time_trial(2, 0, mode=0)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    car = cars(g)[0]
    t0 = time.time()
    while struct.unpack("<i", g.read(car + 0x264, 4))[0] < 3:
        if time.time() - t0 > 40:
            raise SystemExit("challenge not finished")
        time.sleep(0.02)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 0.0))
    print("challenge %s: through at %.2f s" % (medal, struct.unpack("<f", g.read(car + 0x258, 4))[0]))
    for k, t in enumerate(HUD_SHOTS):
        time.sleep(t - (HUD_SHOTS[k - 1] if k else 0.0))
        g.shot(os.path.join(out, "ch_%s_hud%.1f.png" % (medal, t)))
    if medal == "d":
        for a, *v in ((P.CH_MEDALS, *DOC_MEDALS), (P.CH_BEST, DOC_TIME), (g.gp + P.PHANTOM_RUN + 0x58, DOC_TIME),
                      (P.RT_TIME, DOC_TIME), (P.RT_DIST, DOC_DIST), (P.RT_TOP, DOC_TOP)):
            g.write(a, struct.pack("<%df" % len(v), *v))
    for _ in range(80):                        # then the result overlay (screenshots/24-race-line.png)
        try:
            if g.overlay_state() == 0x0E:
                break
        except Exception:
            pass
        time.sleep(0.25)
    time.sleep(1.5)
    for t in F.overlay_texts(g):
        print("   ", re.sub(r"<[^>]*>", "", t).replace("\n", " | "))
    g.shot(os.path.join(out, "ch_%s.png" % medal))


def main():
    build, out = sys.argv[1], sys.argv[2]
    runs = sys.argv[3:] or ["1:0", "1:1", "1:2", "1:3", "2:0:1", "2:1:0", "3:2:0"]
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "rl_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    kept_texts = gametexts.install(build, T.GAME)
    T.restore()
    try:
        for spec in runs:
            g = G.Game(exe)
            try:
                if spec.startswith("ch:"):
                    ch_race(g, out, spec[3:])
                    continue
                mode, *places = (int(x) for x in spec.split(":"))
                race(g, out, mode, places)
            finally:
                g.kill()
                time.sleep(1.0)
    finally:
        gametexts.restore(kept_texts)
        T.restore()


if __name__ == "__main__":
    main()
