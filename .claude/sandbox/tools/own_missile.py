"""Does a Lenkrakete hit the kart that fired it? Sandbox only; no keyboard, focus or mouse.
A missile without a target locks onto the kart in first place when that is up to GS+38h ahead of it (0x457DAB..0x457E93); it never asks
who fired it. So a leader that overtakes its own missile, or fires it backwards, is hit by it.

usage: own_missile.py <build dir> <class>:<preset or ->:<rear 0|1>[:<variant>] ... [--secs N]     (E2E_PLANNERS)
A race of 4 karts on Burg (6), the computer drives; the kart in first place fires one missile after the other. Printed per missile: the
speed at the shot, what it locked onto (own / other / none), when, how far ahead that kart was, and whether it hit it; then the counts."""
import collections
import math
import os
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import item_base as B  # noqa: E402

P = B.P
SECS = 60.0
if "--secs" in sys.argv:
    i = sys.argv.index("--secs")
    SECS = float(sys.argv[i + 1])
    del sys.argv[i:i + 2]
g = B.Sim(sys.argv[1], 60, name="om_test.exe")
try:
    for spec in sys.argv[2:]:
        cls, preset, rear, variant = (spec.split(":") + ["0"])[:4]
        tune = list(dict(P.TUNE_PRESETS)[preset]) if preset != "-" else None
        cs = g.race(B.settings(track=6, cls=int(cls), mode=1, karts=4, tuning=tune, respawn=600))
        B.E.take_over(g, 0)
        g.wait(8)
        res, t0 = collections.Counter(), g.race_time()
        while g.race_time() - t0 < SECS:
            race = g.u32(P.RACE_POINTER)                         # +38h: the cars by place, +10h: the cars
            car = g.u32(g.u32(race + 0x10) + 4 * g.u32(g.u32(race + 0x38)))
            car = car if car in cs else None
            if car is None or g.hit_state(car) or g.anim(car) == 20:
                time.sleep(0.05)
                continue
            v = g.speed(car)
            e = g.fire(car, 0, special=int(variant), rear=int(rear), wait=1.0)
            if not e:
                continue
            t, lock, when, dist, hit = g.race_time(), None, 0, 0, ""
            while g.race_time() - t < 6:
                try:
                    if g.u32(e) != 0x59B324 or not g.read(e + 0x44, 1)[0]:
                        break
                    x = g.u32(e + 0x6C)
                except OSError:
                    break
                if x and not lock:
                    lock, when, dist = x, g.race_time() - t, math.dist(g.vec(e + 0x10), g.vec(x + 0x10))
                time.sleep(0.003)
            for ev in g.log_items.take():
                if ev["what"] == "hit" and ev["elem"] == e:
                    hit = "hits its thrower" if ev["car"] == car else "hits another kart"
            who = "none" if not lock else "own" if lock == car else "other"
            res[(who, hit)] += 1
            print("   speed %.0f: locks onto %s after %.2f s, %.1f units away; %s" % (v, who, when, dist, hit or "no hit"), flush=True)
            time.sleep(0.3)
        print("%s class %s %s %s variant %s: %s" % (os.path.basename(sys.argv[1]), cls, preset, "backwards" if rear == "1" else "forwards", variant,
                                                   ", ".join("%s/%s %d" % (a, b or "no hit", n) for (a, b), n in sorted(res.items()))), flush=True)
        g.end()
finally:
    g.kill()
    B.T.restore()
