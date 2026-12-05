"""How fast the items fly per class (issue #42), in a sandbox single race (no keyboard, focus or mouse).

usage: item_speed.py <build dir> [fps cap]

Makes a test build of <build dir>\\MHK2-XXL.exe (prep_class5.py; default cap 60), then for 150 cc,
250 cc and the tuning class with the presets "300 cc" and "Rakete": starts a single race on track 2,
reads ITEM_K and lets the standing player fire a Glibberkugel, a Wurfloch and a Lenkrakete
forward. Speeds are measured from the items' positions against the race clock; the rocket also
shows its speed field (+78h, unscaled by design) and its arm delay (+80h, 2 s / ITEM_KR).
Ball and hole get ITEM_K2 = (1 + ITEM_K) / 2, the rocket ITEM_KR (ITEM_K, at most 2). In the fast classes kart 1 also fires a rocket locked
onto the player, which must reach it.
Up to 150 cc ITEM_K must be 0 and the items as in the base game (ball ~78 m/s, rocket ~70 m/s).
"""
import math
import os
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ghostlib as G
import ghosttest as T
import stats_test as S

P, f32 = S.P, S.f32
PRESET = {name: vals for name, vals in P.TUNE_PRESETS}
DEBUG = os.environ.get("IS_DEBUG")
# The first race of the tuning class in the sandbox's save writes the default values over the
# test's (no marker yet): "T 250 cc" takes that race and must give the factor of 250 cc.
CASES = (("150 cc", 2, None), ("200 cc", 3, None), ("250 cc", 4, None), ("T 250 cc", 5, "250 cc"),
         ("300 cc", 5, "300 cc"), ("Rakete", 5, "Rakete"), ("Max. E.", 5, "Maximale Energie"),
         ("Schnecke", 5, "Schnecke"))


def clock(g):
    return f32(g, g.u32(0x5E8520) + 0x20)


def new_entry(g, kind, before):
    for e in S.entries(g):
        if e[0] and e[1] == kind and e[0] not in before:
            return e
    return None


def track_item(g, obj, x0, z0, secs):
    """(race clock, distance from the shot, path length) samples of obj+10h / +18h for secs."""
    out, t0, px, pz, path = [], time.time(), x0, z0, 0.0
    while time.time() - t0 < secs:
        x, z = struct.unpack("<f4xf", g.read(obj + 0x10, 12))
        c = clock(g)
        if x == 0.0 and z == 0.0:
            break
        path += math.hypot(x - px, z - pz)
        px, pz = x, z
        out.append((c, math.hypot(x - x0, z - z0), path))
        time.sleep(0.02)
    return out


def speed(samples, t_from, t_to):
    """Mean speed between t_from and t_to seconds after the first sample."""
    if len(samples) < 2:
        return float("nan")
    c0 = samples[0][0]
    win = [s for s in samples if t_from <= s[0] - c0 <= t_to]
    if len(win) < 2 or win[-1][0] == win[0][0]:
        return float("nan")
    return (win[-1][2] - win[0][2]) / (win[-1][0] - win[0][0])        # along its path


def fire_one(g, car, kind):
    before = {e[0] for e in S.entries(g) if e[0]}
    S.fire(g, car, kind)
    t0 = time.time()
    e = None
    while e is None and time.time() - t0 < 2.0:
        e = new_entry(g, kind, before)
        time.sleep(0.01)
    return e


def one(g, name, cls, preset):
    if preset:
        g.write(g.gp + P.TUNE_VALUES, struct.pack("<8i", *PRESET[preset]))
    g.start_time_trial(cls, 2, mode=0)       # alone: nothing for the ball to hit
    cm = g.u32(0x5E8520)
    while f32(g, cm + 0x20) < 0.05:
        time.sleep(0.02)
    cars = [g.u32(g.u32(cm + 0x10) + 4 * k) for k in range(7)]
    k = f32(g, P.ITEM_K)
    res = {"k": k, "k2": f32(g, P.ITEM_K2), "kr": f32(g, P.ITEM_KR), "vals": struct.unpack("<8i", g.read(g.gp + P.TUNE_VALUES, 32)), "char": g.u32(g.gp + 0x58)}
    e = fire_one(g, cars[0], P.PU_BALL)
    if e:
        smp = track_item(g, e[0], e[3], e[4], 1.0)
        res["ball"] = speed(smp, 0.02, 0.25)      # before it reaches a wall
        if DEBUG:
            print("  ball", ["%.3f:%.1f" % s[:2] for s in smp[:12]])
    time.sleep(1.0)
    e = fire_one(g, cars[0], P.PU_HOLE)
    if e:
        vx, vy, vz = struct.unpack("<3f", g.read(e[0] + 0x50, 12))
        res["hole_v"] = math.hypot(vx, vz)
        s = track_item(g, e[0], e[3], e[4], 1.5)
        res["hole_d"] = s[-1][1] if s else float("nan")
    time.sleep(1.0)
    e = fire_one(g, cars[0], P.PU_MISSILE)
    if e:
        res["rocket_field"] = f32(g, e[0] + 0x78)
        res["rocket_arm"] = f32(g, e[0] + 0x80)
        # before its arm delay ends (2 s / ITEM_KR, at least 1 s): alone on the track it
        # then locks onto the player's own kart, flies back and ends (the stock game does the same)
        res["rocket"] = speed(track_item(g, e[0], e[3], e[4], 0.8), 0.1, 0.55)
    g.page(0)
    time.sleep(1.5)
    if cls >= 3:                                  # a locked rocket still reaches its kart
        g.start_time_trial(cls, 2, mode=1)
        while f32(g, cm + 0x20) < 0.05:
            time.sleep(0.02)
        cars = [g.u32(g.u32(cm + 0x10) + 4 * k) for k in range(7)]
        res["lock"] = "no rocket"
        for _ in range(3):
            m = S.locked_rocket(g, cars)
            t0 = time.time()
            while m and g.u32(P.MSL_HITOBJ) != m and time.time() - t0 < 8.0:
                time.sleep(0.05)
            if m and g.u32(P.MSL_HITOBJ) == m:
                res["lock"] = "hit after %.1f s" % (time.time() - t0)
                break
            res["lock"] = "missed"
        g.page(0)
        time.sleep(1.5)
    return res


def main():
    build = sys.argv[1]
    cap = sys.argv[2] if len(sys.argv) > 2 else "60"
    exe = os.path.join(T.GAME, "is_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe]
                   + ([cap] if cap != "0" else []), check=True, stdout=subprocess.DEVNULL)
    T.restore()
    g = G.Game(exe)
    try:
        for name, cls, preset in CASES:
            r = one(g, name, cls, preset)
            if DEBUG:
                print("  values", r["vals"], "char", r["char"])
            print("%-7s ITEM_K %.3f / K2 %.3f / KR %.3f | ball %5.1f m/s | hole throw %5.1f m/s, after 1.5 s %5.1f m | "
                  "rocket %5.1f m/s (field %.0f, arm %.2f s) | locked: %s"
                  % (name, r["k"], r["k2"] if r["k"] else 0.0, r["kr"] if r["k"] else 0.0, r.get("ball", float("nan")), r.get("hole_v", float("nan")),
                     r.get("hole_d", float("nan")), r.get("rocket", float("nan")),
                     r.get("rocket_field", float("nan")), r.get("rocket_arm", float("nan")), r.get("lock", "-")), flush=True)
    finally:
        g.kill()
        T.restore()


if __name__ == "__main__":
    main()
