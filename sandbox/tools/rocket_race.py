"""The Lenkrakete's "Tempo" and size ("Reichweite") in races: its speed, when it takes a target, whether it hits. Sandbox only.

usage: rocket_race.py <build dir> <fps> <case> ...      (E2E_PLANNERS)
case: class:tempo:reach[:key=value,...]     class 2 = 150 cc, 4 = 250 cc, 5 = tuning; tempo and reach in %
keys: size (every kart, %), karts, track, rear=1, shots, near / far (distance to the leader at the shot), who=lead (the leader fires),
shield=1 (the leader has the shield on: "hit" then says how many were stopped), preset (of the tuning class), tune=160/200/... (its first
values, the others 100), opp ("Tempo" of the computer karts, default 100), can=1 (the thrower uses a Turbodose 1 s before)
The computer drives every kart. A kart behind the leader fires, one rocket after the other. Per case: the measured speeds in units/s
before and with a target, after how many units it took it, and how the rockets ended: "hit", "own" (its thrower), "other", "end" (at its
point or its life, no hit), "pass" (it was nearer to its target than its reach and flew on: must not happen), "stays" (still there after its time).
Also the karts' speed during the flights (median, 95 %, the fastest), and "SLOW" for a missile below model.rocket_speed or its thrower."""
import collections
import math
import os
import statistics
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import item_base as B  # noqa: E402

P = B.P
from mhk2patch import model  # noqa: E402


set_sizes = B.K.set_sizes                                       # (it sets every "Tempo" to "Standard")


def med(v):
    return "%.1f" % statistics.median(v) if v else "-"


def shot(g, cs, o, reach, size, speeds):
    race = g.u32(P.RACE_POINTER)
    cars, places = g.u32(race + 0x10), g.u32(race + 0x38)
    order = [g.u32(cars + 4 * g.u32(places + 4 * k)) for k in range(min(len(cs), 6))]
    lead = order[0]
    if g.hit_state(lead) or g.anim(lead) == 20:
        return None
    for me in ([lead] if o.get("who") == "lead" else order[1:]):
        d = math.dist(g.vec(me + 0x10), g.vec(lead + 0x10))
        if not g.hit_state(me) and g.anim(me) != 20 and (me == lead or float(o.get("near", 12)) < d < float(o.get("far", 70))):
            break
    else:
        return None
    if o.get("shield"):
        B.S.fire(g, lead, 3)
    if o.get("can"):
        B.S.fire(g, me, P.PU_TURBO)
        g.wait(1)
    before = g.speed(me)
    e = g.fire(me, P.PU_MISSILE, rear=int(o.get("rear", 0)), wait=1.0)
    if not e:
        return None
    thrower, seen = max(before, g.speed(me)), 0
    t0, last, r = g.race_time(), None, dict(free=[], lock=[], at=None, way=0.0, end="end", near=1e9, d=d, life=0, thrower=thrower)
    target, limit = None, g.f(e + 0x84) + 2                   # its life is GS+30h x "Reichweite"
    while True:
        t = g.race_time()
        if t - t0 > limit:
            r["end"] = "stays"
            break
        try:
            if g.u32(e) != 0x59B324 or not g.read(e + 0x44, 1)[0]:
                break
            p, x = g.vec(e + 0x10), g.u32(e + 0x6C)
            if x:
                target = x
                q = g.vec(x + 0x10)
                r["near"] = min(r["near"], math.hypot(p[0] - q[0], (p[1] - q[1]) / 4, p[2] - q[2]))
        except OSError:
            break
        r["life"] = t - t0
        if last and t > last[0] + 1e-4:
            s = math.dist(p, last[1])
            if s < 400:
                r["way"] += s
                r["lock" if x and last[2] else "free"].append(s / (t - last[0]))
        if t > seen + 0.05:
            speeds += [g.speed(c) for c in cs]
            seen = t
        if x and r["at"] is None:
            r["at"] = r["way"]
        if not last or t > last[0]:
            last = (t, p, x)
        time.sleep(0.001)
    time.sleep(0.05)
    for ev in g.log_items.take():
        if ev["what"] == "hit" and ev["elem"] == e:
            r["end"] = "own" if ev["car"] == me else "hit" if ev["car"] == target else "other"
            if o.get("shield"):
                time.sleep(0.1)
                r["end"] = "hit, stopped" if g.anim(ev["car"]) == 24 else "hit, shielded"
            r["gap"] = math.hypot(ev["at"][0] - ev["cat"][0], (ev["at"][1] - ev["cat"][1]) / 4, ev["at"][2] - ev["cat"][2])
    if r["end"] == "end" and r["near"] < model.rocket_reach(reach / 100, size) - 0.6 and reach:
        r["end"] = "pass"
    return r


def main():
    build, fps, cases = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
    g = B.Sim(build, fps, name="rr_%s.exe" % os.path.basename(build.rstrip("/\\"))[:12])
    try:
        for c in cases:
            cls, tempo, reach, more = (c.split(":") + [""])[:4]
            o = dict(kv.split("=") for kv in more.split(",") if kv)
            cls, tempo, reach, size = int(cls), int(tempo), int(reach), int(o.get("size", 100))
            tune = list(dict(P.TUNE_PRESETS)[o["preset"]]) if "preset" in o else None
            if "tune" in o:
                tune = ([int(v) for v in o["tune"].split("/")] + [100] * 8)[:8]
            opp, speeds = int(o.get("opp", 100)), []
            B.K.set_sizes = lambda g, size, tempo=opp: (set_sizes(g, size), g.write(g.gp + P.CHAR_TEMPO_VALUES, B.struct.pack("<7i", *[tempo] * 7)))
            cells = {("reach", 0): reach, ("hit", 0): 100 if "shield" in o else 0}
            if "speed" in B.COLS:
                cells[("speed", 0)] = tempo
            cs = g.race(B.settings(track=int(o.get("track", 6)), cls=cls, karts=int(o.get("karts", 6)), sizes=size, tuning=tune,
                                   respawn=600, cells=cells), drive=True)
            g.wait(6)
            res, t1 = [], time.time()
            while len(res) < int(o.get("shots", 8)) and time.time() - t1 < 25:
                r = shot(g, cs, o, reach, size, speeds)
                if r:
                    res.append(r)
                time.sleep(0.1)
            ends = collections.Counter(r["end"] for r in res)
            print("%s %d fps class %d tempo %d reach %d %s: free %s, target %s u/s, target after %s units, life %s s; %s; gap %s" % (
                os.path.basename(build), fps, cls, tempo, reach, more, med([v for r in res for v in r["free"]]), med([v for r in res for v in r["lock"]]),
                med([r["at"] for r in res if r["at"] is not None]), med([r["life"] for r in res]),
                " ".join("%s %d" % kv for kv in sorted(ends.items())), " ".join("%.2f" % r["gap"] for r in res if "gap" in r)), flush=True)
            karts = [(g.u32(g.gp + 0x58), 100)] + [(c, opp) for c in range(7)]
            want = [model.rocket_speed(model.class_values(cls, tune), cls, tempo / 100, karts, locked=k) for k in (False, True)]
            speeds.sort()
            slow = [r for r in res if r["free"] and statistics.median(r["free"]) < max(want[0], r["thrower"] if tempo < 100 else 0) - 1.5]
            print("   model %.1f, %.1f; the karts: %s; throwers up to %.1f%s" % (*want, " ".join("%.1f" % speeds[int(q * (len(speeds) - 1))] for q in (0.5, 0.95, 1)) if speeds else "-",
                  max([r["thrower"] for r in res], default=0), "; SLOW %d" % len(slow) if slow else ""), flush=True)
            print("   distance at the shot > units until the target, end: " + "  ".join("%.0f>%s %s %.1fs" % (r["d"], "-" if r["at"] is None else "%.0f" % r["at"], r["end"], r["life"]) for r in res), flush=True)
            g.end()
    finally:
        g.kill()
        B.T.restore()


main()
