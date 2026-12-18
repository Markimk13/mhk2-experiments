"""How long a hit lasts ("Treffer" of "Pro Item", #43), in races (sandbox; no keyboard, focus or mouse).
Belongs in .claude/sandbox/tools/.
usage: items_hit.py <build dir> <out dir> step [step ...]
(E2E_PLANNERS: the hex address the patcher prints as "planners at"; HIT_FPS: the frame cap, default 60)

A step is kind:percent[:option...], one race each: a championship race (mode 1) of 2 karts, 150 cc,
track 3 (flat), "Pro Item" on, the item's "Treffer" at percent ("off": "Pro Item" off). Kinds: fake,
ball, missile, hole, xfield, fall (no item: the kart put into the game's own drop, animation 15).
Options:
  pics        a picture series (PIC_DT s apart, default 0.25) as one sheet, <step>.png
  cpu         the computer kart 1 is hit, not player 1
  special     a special item
  air         the kart is lifted 3 units before the hit (a hit in a jump)
  again=S     a second hit S s after the first one (again=S=kind: by another item)
  finish=S    the kart's race ends S s after the hit (its laps are filled in; from there on by the wall clock)
  char=N      player 1's character (0..6; the length of the hit's animation is the character's own)
  crop        the pictures show only the kart (PIC_N: the most pictures, default 60)
  track=N     another track (0-based)
  drive       full throttle for 3 s before the hit (a hit while driving)
  2p          mode 3, a championship of two players (player 2 is hit with cpu)
Kind race: a long race instead: race:percent[:karts=50][:secs=60][:track=0][:only=kind]: every item is an attack
item ("only": just this one), "Neue Box" 1 s, player 1 driven by the computer. Each hit of each kart is timed against
model.hit_seconds (a fall off the track against the game's length), from its last hit on; printed: the hits per kind,
the largest differences, the longest time a kart stood still outside a hit, the height of the karts in the hits.
From the hit on the kart has full throttle. Printed, in s of race time after the hit: each change of the
animation (car+29Ch) with the height then, the time the hit's animation ends, the time until the kart is faster
than 5 u/s, the height above the place of the hit (lowest, highest, the share of the time it is more than 0.5
units up), and the whole course in <step>.csv (t, animation, its time, hold timer, x, y, z, speed).
"""
import math
import os
import struct
import subprocess
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.join(os.getcwd(), ".claude", "sandbox", "tools")
if not os.path.exists(os.path.join(TOOLS, "stats_test.py")):
    TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import harness as H
import kart_size_test as K
import stats_test as S
G, T, f32 = K.G, K.T, K.f32
P = S.P
INJECT = 0x00884F00
BASE = int(os.environ.get("E2E_PLANNERS", "8D2000"), 16)
FPS = os.environ.get("HIT_FPS", "60")
PIC_DT = float(os.environ.get("PIC_DT", "0.25"))
PIC_N = int(os.environ.get("PIC_N", "60"))
HALF_H = 0.285
KINDS = {"fake": (P.PU_FAKE, 0.80), "ball": (P.PU_BALL, 0.5), "hole": (P.PU_HOLE, 0.70), "xfield": (P.PU_XFIELD, 0.02),
         "missile": (P.PU_MISSILE, 0.5), "fall": (None, 0)}
build, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
out = open(os.path.join(outdir, "items_hit.txt"), "a", encoding="utf-8")
CELL = {c: k for k, c in enumerate(P.ITEM_CELLS)}


def say(line):
    print(line, flush=True)
    print(line, file=out, flush=True)


def i32(g, va):
    return struct.unpack("<i", g.read(va, 4))[0]


def vec(g, va):
    return struct.unpack("<3f", g.read(va, 12))


def km(name):
    return K.km(BASE, name)


def grab(step=2, crop=False):
    """(w, h, BGRA rows) of the game's picture, every step-th pixel."""
    w, h, raw = H.capture(H.main_window())
    px = memoryview(raw).cast("I")
    if crop:                                      # the middle of the lower half: player 1's kart
        x0, x1, y0, y1 = w * 3 // 10, w * 7 // 10, h * 3 // 10, h * 95 // 100
        return (x1 - x0) // step, (y1 - y0) // step, [bytes(px[y * w + x0:y * w + x0 + (x1 - x0) // step * step:step].tobytes())
                                                     for y in range(y0, y0 + (y1 - y0) // step * step, step)]
    return w // step, h // step, [bytes(px[y * w:y * w + w // step * step:step].tobytes()) for y in range(0, h // step * step, step)]


def sheet(path, pics, cols=5):
    w, h = pics[0][0], pics[0][1]
    rows = []
    for k in range(0, len(pics), cols):
        part = pics[k:k + cols]
        for y in range(h):
            rows.append(b"".join(p[2][y] for p in part) + bytes(4 * w * (cols - len(part))))
        rows.append(b"\xff" * (4 * w * cols))
    raw = b"".join(rows)
    rgb = bytearray(len(raw) // 4 * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = raw[2::4], raw[1::4], raw[0::4]
    H.write_png(path, w * cols, len(rows), bytes(rgb))


def race(g, percent, track, mode, char, karts=2, shares=None, respawn=30):
    K.set_sizes(g, 100)
    g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", karts))
    g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    for i in range(4):
        g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
    g.write(g.gp + 0x48, struct.pack("<i", 0))
    g.write(g.gp + P.ITEM_RESPAWN_VALUE, struct.pack("<2i", respawn, 0))
    g.write(g.gp + P.ITEMS_MARK, struct.pack("<I", P.ITEMS_MAGIC))
    g.write(g.gp + P.ITEM_PERITEM_VALUE, struct.pack("<i", percent is not None))
    cells = list(P.item_std_values())
    for (c, i), k in CELL.items():
        if c == P.ITEM_COL_HIT and percent is not None:
            cells[k] = percent
        if c == P.ITEM_COL_SHARE and shares is not None:
            cells[k] = shares.get(i, 0)
    g.write(g.gp + P.ITEM_CELL_VALUES, struct.pack("<%di" % len(cells), *cells))
    g.write(g.gp + P.ITEMS3_MARK, struct.pack("<I", P.ITEMS3_MAGIC))
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.write(g.gp + 0x58, struct.pack("<i", char))
    g.start_time_trial(2, track, mode=mode)
    cs = K.cars(g)
    t0 = time.time()
    while (i32(g, cs[0] + 0x2D0) != 2 or i32(g, cs[0] + 0x29C) == 20) and time.time() - t0 < 30:
        time.sleep(0.01)
    return cs


def make(g, cs, target, name, special):
    """The item of the next hit: a placed one dropped by player 1, a rocket or ball of the other kart (lifted until the hit) or None."""
    kind, _ = KINDS[name]
    other = (cs[1] if target == cs[0] else cs[0]) if name in ("missile", "ball") else cs[0]
    if kind is None:
        return None
    before = {e[0] for e in S.entries(g) if e[0]}
    g.write(other + 0x31D, bytes([name not in ("missile", "ball")]))
    g.write(km("km_spec") + i32(g, other + 0x304), bytes([special]))
    S.fire(g, other, kind)
    g.write(other + 0x31D, b"\0")
    t0 = time.time()
    while time.time() - t0 < 2:
        e = next((x[0] for x in S.entries(g) if x[0] and x[1] == kind and x[0] not in before), None)
        if e:
            if name == "missile":
                g.write(e + 0x6C, struct.pack("<I", target))
            elif name != "ball":
                while g.read(e + 0x44, 1)[0] != 1 and time.time() - t0 < 4:
                    time.sleep(0.01)
            return e
        if name == "ball" and i32(g, target + 0x29C) == 24:
            return None                           # it has hit already
        time.sleep(0.002)
    raise RuntimeError("no item " + name)


def strike(g, cs, target, name, special=0, marker=None):
    """Hit target with the item; the race time of the hit (None: no hit within 4 s)."""
    if name == "fall":
        g.write(target + 0x268, struct.pack("<f", 1.0))
        g.write(target + 0x2A0, struct.pack("<f", 0.0))
        g.write(target + 0x29C, struct.pack("<i", 15))
        return g.race_time()
    if name == "ball":                            # its place is its physics body's: give it a reach of 20 (not for its owner)
        g.write(km("km_lenx") + 4 * P.PU_BALL, struct.pack("<f", 20.0))
    item = make(g, cs, target, name, special)
    if marker:
        g.write(target + 0x268, struct.pack("<f", marker))
    t0 = time.time()
    while time.time() - t0 < (12 if name == "missile" else 4):
        if name != "ball" and item:
            c = vec(g, target + 0x10)
            g.write(item + 0x10, struct.pack("<3f", c[0], c[1] - HALF_H + KINDS[name][1], c[2]))
        time.sleep(0.002)
        if marker is None:
            if i32(g, target + 0x29C) in (15, 24) or f32(g, target + 0x268) > 0:
                return g.race_time()
        elif not marker - 0.5 < f32(g, target + 0x268) < marker + 0.5 and i32(g, target + 0x29C) in (15, 24):
            return g.race_time()
    return None


def long_race(g, text, percent, opts):
    import e2e_race as E
    from mhk2patch.model import hit_seconds
    karts, secs, f = int(opts.get("karts", 50)), float(opts.get("secs", 60)), 1.0 if percent is None else percent / 100
    kinds = [KINDS[opts["only"]][0]] if "only" in opts else [KINDS[k][0] for k in ("fake", "ball", "hole", "xfield", "missile")]
    cs = race(g, percent, int(opts.get("track", 0)), 1, int(opts.get("char", 0)), karts, {k: 10 for k in kinds}, 10)
    E.take_over(g, 0)
    n = len(cs)
    chars = [i32(g, c + 0x330) for c in cs]
    left_va = km("km_hitleft")
    cur, still, worst, dt_max = [None] * n, [None] * n, [], 0.0
    done = {}                                     # what -> [(difference, kart, seconds, expected, up)]
    t0 = last = g.race_time()
    wall, fr = time.time(), 0
    while last - t0 < secs and time.time() - wall < secs + 30:
        t = g.race_time()
        if t == last:
            time.sleep(0.001)
            continue
        fr, dt_max, last = fr + 1, max(dt_max, t - last), t
        lefts = struct.unpack("<%df" % n, g.read(left_va, 4 * n))
        for k, c in enumerate(cs):
            blk = g.read(c, 0x2D4)
            a, at = struct.unpack_from("<if", blk, 0x29C)
            y = struct.unpack_from("<f", blk, 0x14)[0]
            h = cur[k]
            if a in (15, 24):
                still[k] = None
                if h is None or h[0] != a or at < h[2] - 1e-3 or lefts[k] > h[3] + 1e-3:   # a new hit (or one more)
                    cur[k] = h = [a, t - at / (1.25 if a == 15 else 1.0), at, lefts[k], y, 0.0, lefts[k] != 0 or f == 1, blk[0x26C]]
                h[2], h[3] = at, lefts[k]
                h[5] = y - h[4]
                continue
            if h is not None:
                fall = h[0] == 15 and not h[6]
                want = hit_seconds(P.PU_HOLE if h[0] == 15 else P.PU_FAKE, 1.0 if fall else f, chars[k])
                done.setdefault("fall" if fall else "hole" if h[0] == 15 else "spin", []).append(
                    (t - h[1] - want, k, t - h[1], want, h[5]))
                if abs(t - h[1] - want) > 0.1:
                    say("   kart %d: hit at %.1f s (anim %d, X-Feld flag %d, left %.2f at the end), ended after %.2f, not %.2f s; y %.2f..%.2f, then anim %d at y %.2f, controller %d, flag2AC %d" % (
                        k, h[1] - t0, h[0], h[7], h[3], t - h[1], want, h[4], h[4] + h[5], a, y, struct.unpack_from("<i", blk, 0x2D0)[0], blk[0x2AC]))
                cur[k] = None
            v = struct.unpack_from("<3f", blk, P.CAR_VELOCITY) if P.CAR_VELOCITY + 12 <= 0x2D4 else vec(g, c + P.CAR_VELOCITY)
            slow = math.hypot(v[0], v[2]) < 1.0 and struct.unpack_from("<f", blk, 0x268)[0] <= 0
            if not slow:
                if still[k] is not None:
                    worst.append((t - still[k], k, round(still[k] - t0, 1)))
                still[k] = None
            elif still[k] is None:
                still[k] = t
    worst += [(last - s0, k, round(s0 - t0, 1)) for k, s0 in enumerate(still) if s0 is not None]
    say("%s: %d karts, %.0f s of race, %.0f looks/s, longest gap %.3f s, alive %s" % (
        text, n, last - t0, fr / (time.time() - wall), dt_max, H.alive()))
    for what, hits in sorted(done.items()):
        hits.sort()
        say("   %s: %d hits of %d karts; s - expected %+.3f..%+.3f (median %+.3f); longest %.2f s; height over the hit's place at its end %.2f..%.2f" % (
            what, len(hits), len({h[1] for h in hits}), hits[0][0], hits[-1][0], hits[len(hits) // 2][0], max(h[2] for h in hits),
            min(h[4] for h in hits), max(h[4] for h in hits)))
        say("      largest: %s" % [(round(h[0], 2), h[1], round(h[2], 2)) for h in hits[:2] + hits[-3:]])
    say("   standing outside a hit, longest (s, kart, since): %s" % [(round(w[0], 2),) + w[1:] for w in sorted(worst, reverse=True)[:6]])
    say("   laps of the karts: %s" % sorted(i32(g, c + P.CAR_LAPS) for c in cs))
    g.shot(os.path.join(outdir, text.replace(":", "_").replace("=", "") + ".png"))


def one(g, text):
    part = text.split(":")
    if part[0] == "race":
        return long_race(g, text, None if part[1] == "off" else int(part[1]), dict((o.split("=", 1) + [""])[:2] for o in part[2:]))
    name, percent, opts = part[0], None if part[1] == "off" else int(part[1]), dict(
        (o.split("=", 1) + [""])[:2] for o in part[2:])
    track = int(opts.get("track", 3))
    cs = race(g, percent, track, 3 if "2p" in opts else 1, int(opts.get("char", 0)))
    target = cs[1] if "cpu" in opts else cs[0]
    g.write(INJECT, struct.pack("<3f", 0, 0, 1.0 if "drive" in opts else 0))
    if "drive" in opts:
        time.sleep(3.0)
    if "air" in opts:
        body = vec(g, target + 0x10)
        v = g.u32(target + 0x44)
        b = g.u32(g.u32(v + 0x10) + 4)
        vel = g.u32(g.u32(g.u32(b) + 0x10) + 8) + (g.u32(b + 4) << 5)
        t0 = time.time()
        while vec(g, target + 0x10)[1] < body[1] + 3 and time.time() - t0 < 2:
            x = struct.unpack("<3f", g.read(vel, 12))
            g.write(vel, struct.pack("<3f", x[0], 12.0, x[2]))
    t_hit = strike(g, cs, target, name, 1 if "special" in opts else 0)
    if t_hit is None:
        say("%s: NO HIT" % text)
        return
    g.write(INJECT, struct.pack("<3f", 0, 0, 1.0))
    y0 = vec(g, target + 0x10)[1]
    rows, pics, events, anim, t_end, t_go = [], [], [], None, None, None
    again = opts.get("again")
    t_again = float(again.split("=")[0]) if again else None
    t_fin = float(opts["finish"]) if "finish" in opts else None
    limit, clock = time.time() + (20 if t_fin else 40), None
    next_pic = 0.0
    while time.time() < limit:
        t = g.race_time() - t_hit if clock is None else clock[0] + time.time() - clock[1]
        a, at, hold = i32(g, target + 0x29C), f32(g, target + 0x2A0), f32(g, target + 0x268)
        x, y, z = vec(g, target + 0x10)
        v = vec(g, target + P.CAR_VELOCITY)
        sp = math.hypot(v[0], v[2])
        if not rows or rows[-1][0] != t:
            rows.append((t, a, at, hold, x, y - y0, z, sp))
        if a != anim:
            events.append("%.2f anim %d (y %+.2f)" % (t, a, y - y0))
            anim = a
        if "pics" in opts and t >= next_pic and len(pics) < PIC_N:
            pics.append(grab(crop="crop" in opts))
            next_pic = len(pics) * PIC_DT
        if t_again is not None and t >= t_again:
            k2 = again.split("=")[1] if "=" in again else name
            t2 = strike(g, cs, target, k2, marker=50.0 if k2 != "xfield" else None)
            events.append("second hit (%s) at %s" % (k2, t2 and round(t2 - t_hit, 2)))
            t_again = None
        if t_fin is not None and t >= t_fin:
            g.write(target + 0x258, struct.pack("<3fi", 40.0, 40.0, 40.0, 3))
            events.append("race ended at %.2f" % t)
            clock = (t, time.time())              # the race clock stands from here on
            t_fin = None
        if t_end is None and t > 0.1 and a not in (15, 24) and hold <= 0 and t_again is None:
            t_end = t
        if t_end is not None and t_go is None and sp > 5 and a != 20:
            t_go = t
        if t_go is not None and t > t_go + 0.7 and t_fin is None:
            break
        time.sleep(0.002)
    stem = os.path.join(outdir, text.replace(":", "_").replace("=", "") + "_fps" + FPS)
    with open(stem + ".csv", "w") as f:
        f.write("t,anim,animt,hold,x,y,z,speed\n" + "".join("%.4f,%d,%.4f,%.4f,%.3f,%.3f,%.3f,%.2f\n" % r for r in rows))
    if pics:
        sheet(stem + ".png", pics, 12 if "crop" in opts else 5)
    during = [r for r in rows if t_go is None or r[0] <= t_go]
    up = sum(b[0] - a[0] for a, b in zip(during, during[1:]) if a[5] > 0.5)
    say("%-28s fps %s: hit state over %s s, faster than 5 u/s %s s; y %+.2f..%+.2f, %.2f s above +0.5; %s" % (
        text, FPS, t_end and round(t_end, 2), t_go and round(t_go, 2), min(r[5] for r in during), max(r[5] for r in during),
        up, "; ".join(events)))


def main():
    exe = os.path.join(T.GAME, "ih_test.exe")
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, FPS],
                   check=True, stdout=subprocess.DEVNULL)
    T.restore()
    g = G.Game(exe)
    try:
        for st in sys.argv[3:]:
            try:
                one(g, st)
            except RuntimeError as e:
                say("%s: %s" % (st, e))
            g.write(INJECT, struct.pack("<3f", 0, 0, 0))
            g.page(0)
            time.sleep(1.5)
        say("game alive: %s" % H.alive())
    finally:
        g.kill()
        T.restore()


main()
