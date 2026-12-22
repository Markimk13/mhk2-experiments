"""Falls into the water or the deep with the row "Wasser / Abgrund" of "Gegner", on any track, for every character, with items during the
fall. Sandbox only; no keyboard, focus or mouse. Belongs in .claude/sandbox/tools/ (until then: MHK2_TOOLS).

usage: combos_fall.py <build dir> <out dir> <track>:<tenths of a s>:<karts>:<mode>:<items> ... [--secs N] [--cls N] [--treffer N] [--xfeld 1]
       (E2E_PLANNERS as the patcher prints it)
  items: 0 none; 1 while a kart falls it fires items (Blaulicht, Schild, Turbodose, Wurfloch, Lenkrakete, Glibberkugel), and
         items of others are put onto it, also just before the fall
  mode: 1 championship, 3 two players, 0 time trial, 4 a random challenge on the track (its fall must take the game's time)
Karts that come near a place of the track's water (the meshes of collision_drop) are set down over it, standing.
Per fall: the seconds of animation 15 until the reset (20) against model.hit_seconds (the Wurfloch's drop is the same
animation) or that value (-5: the game's time; in modes 0 and 4 always); after it the kart has to drive again within 8 s. A fall that a hit came into is
counted apart: it has to end at the later one of its own end and the ends of the hits (the build's log of hits), except with the
game's own times (its reset plane, km_fall 1). A fall during a hit (km_fall 3) has the
time it got at its start (hit_fall_test.py checks it). A drop into a Wurfloch (km_fall 0) is no fall and is not judged.
"""
import collections
import math
import os
import random
import struct
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import item_base as B  # noqa: E402
import topspeed as TS  # noqa: E402
from mhk2patch import model as M  # noqa: E402

P, E = B.P, B.E


def opt(name, default):
    if name in sys.argv:
        i = sys.argv.index(name)
        v = type(default)(sys.argv[i + 1])
        del sys.argv[i:i + 2]
        return v
    return default


SECS, CLS, TREFFER, SEED = opt("--secs", 45.0), opt("--cls", 5), opt("--treffer", 100), opt("--seed", 1)
XFELD = opt("--xfeld", 0)                              # 1: every kart is set down with an X-Feld's brake on (as 0x4316E9 writes it)
build, outdir = sys.argv[1:3]
os.makedirs(outdir, exist_ok=True)


def places(g):
    """Points of the drop meshes: the middles between neighbouring vertices of one height."""
    tr = g.u32(0x5E8500)
    out = []
    for o in range(g.u32(tr + 0x98), g.u32(tr + 0x9C), 4):
        geo = g.u32(g.u32(g.u32(o) + 0x40) + 0x18)
        n, at = g.u32(geo + 0x14), g.u32(g.u32(geo + 0x5C) + 0x14)
        v = list(struct.iter_unpack("<3f", g.read(at, 12 * n)))
        for a, b, c in zip(v, v[1:], v[2:]):
            out.append(tuple(sum(q[i] for q in (a, b, c)) / 3 for i in range(3)))
    return out


def run(g, track, pct, karts, mode, items, rng, tag):
    B.resets(g, pct)
    s = B.settings(track=track, cls=CLS, mode=mode, karts=karts, tuning=[155, 200, 100, 100, 100, 100, 100, 100], hit=TREFFER, respawn=30)
    cs = g.race(s) if mode != 4 else challenge(g, s, track)
    if mode == 0:
        cs = cs[:1]                                        # (behind it the phantom: no body)
    for k in range(2 if mode in (2, 3) else 1):
        E.take_over(g, k)
    pts = places(g)
    char = [g.i32(c + 0x330) for c in cs]
    fall = pct if mode in (1, 3) else -5
    part = [B.fall_secs(fall, ch) / M.hit_seconds(P.PU_HOLE, 1.0, ch) for ch in char]
    st = [dict(anim=g.anim(c), free=(1.5 if mode == 4 else 6.0) + 0.05 * k, fall=None, touched=False, back=None, put=None) for k, c in enumerate(cs)]
    good, bad = collections.Counter(), collections.Counter()
    times, hit_times, wrong, left = collections.defaultdict(list), [], [], g.km("km_hitleft")
    t0 = g.race_time()
    short, lost = [], collections.Counter()
    while g.race_time() - t0 < SECS and not (mode in (0, 4) and g.u32(cs[0] + 0x2D0) > 2):
        now = g.race_time()
        for e in g.log_items.take():
            if e["what"] == "hit" and e["car"] in cs:
                q = st[cs.index(e["car"])]
                if q["fall"] is not None and g.i32(e["car"] + 0x274) not in (P.PU_SIREN, P.PU_SHIELD):
                    q["until"] = max(q["until"], e["t"] - q["fall"] + M.hit_seconds(e["kind"], TREFFER / 100, char[cs.index(e["car"])]))
        for k, c in enumerate(cs):
            q, a = st[k], g.anim(c)
            if q["fall"] is not None:
                since = now - q["fall"]
                lf, hold, flag, p = g.f(left + 4 * k), g.f(c + 0x268), g.read(c + P.CAR_XFIELD, 1)[0], g.vec(c + 0x10)
                o = q["last"]
                if o is None or lf > o[0] + 0.01 or lf < o[0] - 0.2 or hold > o[1] + 0.01 or flag != o[2] or math.dist(p, o[3]) > 0.3:
                    q["log"].append("%.2f: left %.2f hold %.2f brake %d moved %.1f, kart next to it %.1f" % (
                        since, lf, hold, flag, 0 if o is None else math.dist(p, o[3]), min([math.dist(p, g.vec(x + 0x10)) for x in cs if x != c] or [99])))
                q["last"] = (lf, hold, flag, p)
                want = max(M.hit_seconds(P.PU_HOLE, q["part"], char[k]), q["until"])
                if a == 15 and items and since > 0.05 and rng.random() < 0.03:
                    q["touched"] = True
                    act(g, cs, k, rng)
                if a != 15:
                    (hit_times.append((round(since, 2), char[k], a)) if q["touched"] else times[char[k]].append(since))
                    if q["touched"] and a == 20 and abs(since - want) > 0.12 and q["own"] == 2:
                        wrong.append("kart %d char %d: %.2f s, wanted %.2f: %s" % (k, char[k], since, want, "; ".join(q["log"][:1] + q["log"][-5:])))
                    if not q["touched"] and abs(since - want) > 0.12:
                        wrong.append("kart %d char %d: fall %.2f s, wanted %.2f, then animation %d: %s" % (
                            k, char[k], since, want, a, "; ".join(q["log"][:1] + q["log"][-5:])))
                    q.update(fall=None, back=now)
                elif since > max(want, 5 * TREFFER / 100) + 6:
                    wrong.append("kart %d char %d: still in the fall after %.1f s (wanted %.2f, touched %s, hitleft %.2f, hold %.2f)" % (
                        k, char[k], since, want, q["touched"], g.f(left + 4 * k), g.f(c + 0x268)))
                    q.update(fall=None, back=None, free=now + 20)
            elif a == 15 and q["anim"] != 15:
                q.update(own=g.read(g.km("km_fall") + k, 1)[0], until=0.0, part=part[k])
                if q["own"] == 3:                                    # it fell during a hit: hit_fall_test.py checks that time
                    q["part"] = 1 + g.f(left + 4 * k)
                if not q["own"]:
                    good["Wurfloch"] += 1
                    q.update(anim=a, put=None, free=now + 6)
                    continue
                q.update(fall=now, log=[], last=None, touched=(not XFELD and g.f(c + 0x268) > 1.01) or q["touched"])
                near = min([math.dist(g.vec(e + 0x10), g.vec(c + 0x10)) for e, kd in g.elements() if kd == P.PU_HOLE] or [999])
                q["log"].append("set down over water %s, nearest Wurfloch %.1f units" % (bool(q["put"]), near))
                if not items and near < 5 and not q["put"] and g.f(left + 4 * k) != part[k] - 1:      # a computer kart's Wurfloch, not the water
                    good["Wurfloch of a computer kart"] += 1
                    q["touched"] = True
                if q["put"]:
                    good[q["put"]] += 1
                    q["put"] = None
            elif q["back"] is not None:
                if a not in (15, 20, 24) and g.speed(c) > 5:
                    q.update(back=None, free=now + 3, touched=False)
                elif now - q["back"] > 8 + 5 * TREFFER / 100:
                    wrong.append("kart %d: does not drive %.1f s after its fall (animation %d, hold %.2f)" % (k, now - q["back"], a, g.f(c + 0x268)))
                    q.update(back=None, free=now + 20)
            elif q["put"]:
                if a == 20:
                    q.update(put=None, free=now + 4)
                    good["reset at once"] += 1
                elif now - q["t"] > 2.5:
                    bad[q["put"]] += 1
                    q.update(put=None, free=now + 4)
            elif now > q["free"] and a not in (15, 20, 24):
                p = g.vec(c + 0x10)
                near = [x for x in pts if math.hypot(x[0] - p[0], x[2] - p[2]) < (9999 if mode == 4 else 60) and (mode == 4 or p[1] - 25 < x[1] < p[1] + 2) and bad[x] <= good[x]]
                if near:
                    x = min(near, key=lambda x: (-min(good[x], 3), rng.random()))
                    body = g.u32(g.u32(g.u32(c + 0x44) + 0x10) + 4)
                    try:
                        at = TS.find_pos(g.h, body, g.vec(c + 0x10))
                        vel = TS.find_vel(g.h, at, g.vec(c + P.CAR_VELOCITY))
                    except (SystemExit, OSError) as e:
                        lost[str(e)[:80]] += 1
                        continue
                    if vel:
                        if items and rng.random() < 0.4:
                            act(g, cs, k, rng)
                            q["touched"] = True
                        if XFELD:
                            g.write(c + P.CAR_XFIELD, b"\1")
                            g.write(c + 0x268, struct.pack("<f", 2.0))
                        g.write(vel, bytes(12))
                        g.write(at, struct.pack("<3f", x[0], x[1] + 1.0, x[2]))
                        q.update(put=x, t=now)
            q["anim"] = a
        time.sleep(0.002)
    if mode == 4:                                          # a short stretch: a kart is set down over any water of the track
        say("     challenge raced %.1f s, player's state %d, not set down: %s" % (g.race_time() - t0, g.u32(cs[0] + 0x2D0), dict(lost)))
    speeds = [g.speed(c) for c in cs]
    n = sum(len(v) for v in times.values())
    say("%s track %d %s, class %d, fall %d, %d karts, mode %d, items %d, Treffer %d %%: %d falls without an item, %d with, %d places, reset at once %d; mean per character %s; WRONG %d" % (
        "ok  " if not wrong and (n or hit_times or pct == 0) else "FAIL", track, B.TRACKS[track], CLS, pct, len(cs), mode, items, TREFFER, n, len(hit_times),
        sum(1 for x in good if not isinstance(x, str)), good["reset at once"],
        {c: "%.2f/%.2f" % (sum(v) / len(v), B.fall_secs(fall, c)) for c, v in sorted(times.items())}, len(wrong)))
    if good["Wurfloch"]:
        say("     beside them %d drops into a Wurfloch" % good["Wurfloch"])
    if good["Wurfloch of a computer kart"]:
        say("     %d of them dropped into a Wurfloch of a computer kart" % good["Wurfloch of a computer kart"])
    for w in wrong[:12]:
        say("     " + w)
    for w in short[:8]:
        say("     hit, reset early: " + w)
    if hit_times:
        d = sorted(hit_times)
        say("     with items: shortest %s, median %s, longest %s" % (d[0], d[len(d) // 2], d[-1]))
    if max(speeds) > 300 or not all(math.isfinite(v) for v in speeds):
        say("     FAIL speeds %s" % max(speeds))
    g.shot(os.path.join(outdir, tag + ".png"))
    g.end()


def act(g, cs, k, rng):
    """The falling kart fires an item, or an item of another kart is put onto it."""
    c = cs[k]
    if rng.random() < 0.5:
        kind = rng.choice((0, 1, 2, 3, 4, 5, 6, 7))
        g.write(c + P.CAR_HELD_POWERUP, struct.pack("<i", kind))
        ctl, t = g.u32(c + 0x1F4), time.time()
        while time.time() - t < 0.04 and g.i32(c + P.CAR_HELD_POWERUP) == kind:
            g.write(ctl + 0x22, b"\1")
        return
    els = [e for e, _ in g.elements()]
    if els and rng.random() < 0.7:
        g.place(rng.choice(els), g.vec(c + 0x10))
    else:
        o = cs[rng.randrange(len(cs))]
        g.write(o + 0x31D, b"\1")
        g.write(o + P.CAR_HELD_POWERUP, struct.pack("<i", rng.choice((4, 5, 6))))
        ctl, t = g.u32(o + 0x1F4), time.time()
        while time.time() - t < 0.04 and g.i32(o + P.CAR_HELD_POWERUP) >= 0:
            g.write(ctl + 0x22, b"\1")
        g.write(o + 0x31D, b"\0")


def challenge(g, s, track):
    """A random challenge from the menu (draws until the track fits)."""
    import challenge_flow as F
    g.page(P.PAGE_MODE)
    time.sleep(1.0)
    F.press(g, P.MODE_ITEM_CH, wait=1.5)
    if g.menu_state() != P.PAGE_CH:
        raise RuntimeError("page %X, not the challenge page" % g.menu_state())
    for _ in range(80):
        F.press(g, P.CH_ITEM_RANDOM, wait=0.5)
        if F.i32(g, P.CH_ACTIVE) == 1 and F.settings_of(g)["track"] == track:
            break
    else:
        raise RuntimeError("no challenge on track %d in 80 draws (page %X, active %d, %s)" % (
            track, g.menu_state(), F.i32(g, P.CH_ACTIVE), F.settings_of(g)))
    n0 = g.init_count()
    F.press(g, P.CH_ITEM_NEXT, wait=0.2)
    t0 = time.time()
    while g.init_count() == n0 or g.race_time() <= 0.5:
        if time.time() - t0 > 90:
            raise RuntimeError("the challenge did not start")
        time.sleep(0.1)
    g.cs = B.K.cars(g)[:1]
    return g.cs


out = open(os.path.join(outdir, "fall.txt"), "a", encoding="utf-8")


def say(line):
    print(line, flush=True)
    print(line, file=out, flush=True)


g = None
rng = random.Random(SEED)
try:
    for n, spec in enumerate(sys.argv[3:]):
        if g is None:
            g = B.Sim(build, 60, name="cf_test.exe")
        try:
            run(g, *[int(x) for x in spec.split(":")], rng, "fall_%d_%s" % (n, spec.replace(":", "_")))
        except (OSError, SystemExit, RuntimeError, struct.error, ValueError) as e:
            say("FAIL %s: %r, game alive: %s" % (spec, e, B.G.H.alive()))
            g.kill()
            g = None
finally:
    if g:
        g.kill()
    B.T.restore()
