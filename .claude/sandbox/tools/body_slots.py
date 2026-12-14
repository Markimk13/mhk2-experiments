"""The physics world's body table in races (ball_room, #16 / #43; sandbox, no keyboard, focus or mouse).
Belongs in .claude/sandbox/tools/. Run from the repository root.
usage: body_slots.py <build dir> <out dir> tracks <track,track,...> <karts,karts,...>
       body_slots.py <build dir> <out dir> items
(set E2E_PLANNERS to the hex address the patcher prints as "planners at")

The table: [[car+44h]+24h] (the world the karts' bodies are in, = [[[0x5E84FC]+4]+0]): +4 the slot-bit
dwords, +44h the slots (100), +58h the slot bits, +48h / +4Ch the enabled bodies (max / count).
  tracks  a championship race (150 cc) per track and kart count, player 1 driven by the computer:
          used slots at race clock 1 s, then every 0.5 s for HOLD_S s (default 30): min and max.
  items   8 karts, track 3: player 1 fires each item (also the special Lenkrakete and Glibberkugel);
          used slots before, 0.3 s and 2 s after.
  onefree 50 karts, track 3, ROUNDS rounds (default 5): balls one by one until exactly one slot is
          free, then BURST karts (default 10) fire a Glibberkugel in the same frame (their held item
          and fire key written in one tight loop): how many fired, how many slots were taken, and
          the table's consistency (each used slot has its own body, whose +20h is that slot and +24h
          the table).
  endlook 50 karts, track 3, player 1 standing: once the field has driven off, player 1 fires a
          Glibberkugel forward and it ends at its life (GS+44h); then another one, the table is
          filled by the other karts until the reserve ends it. Pictures as fast as possible around
          each end (end_life_*.png, end_reserve_*.png) with the ball's age and +44h.
"""
import os
import struct
import subprocess
import sys
import time

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.join(os.getcwd(), ".claude", "sandbox", "tools")
if not os.path.exists(os.path.join(TOOLS, "stats_test.py")):
    TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import kart_size_test as K
import stats_test as S
G, T, f32 = K.G, K.T, K.f32
P = S.P
INJECT = 0x00884F00
BASE = int(os.environ.get("E2E_PLANNERS", "8D4000"), 16)
build, outdir, step = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(outdir, exist_ok=True)
out = open(os.path.join(outdir, "body_slots.txt"), "a", encoding="utf-8")


def say(line):
    print(line, flush=True)
    print(line, file=out, flush=True)


def slots(g):
    """(used slots below the max, max, enabled count)"""
    t = g.u32(g.u32(K.cars(g)[0] + 0x44) + 0x24)
    words, top, bits = g.u32(t + 4), g.u32(t + 0x44), g.u32(t + 0x58)
    raw = g.read(bits, 4 * words)
    used = sum(1 for k in range(top) if raw[k >> 3] >> (k & 7) & 1)
    return used, top, g.u32(t + 0x4C)


def race(g, karts, track):
    K.set_sizes(g, 100)
    g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", karts))
    g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    for i in range(4):
        g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
    g.write(g.gp + 0x48, struct.pack("<i", 0))
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.start_time_trial(2, track, mode=1)
    cm = g.u32(0x5E8520)
    while f32(g, cm + 0x20) < 1.0:
        time.sleep(0.02)
    return K.cars(g)


def next_race(g):
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.page(0)
    time.sleep(1.5)


def step_tracks(g, tracks, counts):
    import e2e_race as E
    hold = float(os.environ.get("HOLD_S", "30"))
    for n in counts:
        for tr in tracks:
            cs = race(g, n, tr)
            used, top, en = slots(g)
            E.take_over(g, 0)
            lo = hi = used
            t0 = g.race_time()
            while g.race_time() - t0 < hold:
                u = slots(g)[0]
                lo, hi = min(lo, u), max(hi, u)
                time.sleep(0.5)
            say("track %d, %d karts: used %d of %d at 1 s (enabled %d); over %.0f s of race %d..%d; "
                "used - karts = %d, free for balls %d" % (tr, len(cs), used, top, en, hold, lo, hi,
                                                          used - len(cs), top - used))
            next_race(g)


ITEMS = ((P.PU_MISSILE, 0, 0, "Lenkrakete"), (P.PU_MISSILE, 0, 1, "Lenkrakete spezial"),
         (P.PU_BALL, 0, 0, "Glibberkugel"), (P.PU_BALL, 1, 0, "Glibberkugel hinten"),
         (P.PU_BALL, 0, 1, "Glibberkugel spezial"),
         (P.PU_HOLE, 0, 0, "Wurfloch geworfen"), (P.PU_HOLE, 1, 0, "Wurfloch fallen gelassen"),
         (P.PU_FAKE, 0, 0, "Fakebox"), (P.PU_XFIELD, 0, 0, "X-Feld"), (2, 0, 0, "Blaulicht"),
         (3, 0, 0, "Schutzschild"), (7, 0, 0, "Turbodose"))


def step_items(g):
    cs = race(g, 8, 3)
    time.sleep(3)
    spec = K.km(BASE, "km_spec")
    for kind, rear, special, name in ITEMS:
        before = slots(g)[0]
        g.write(cs[0] + 0x31D, bytes([rear]))
        g.write(spec + g.u32(cs[0] + 0x304), bytes([special]))
        S.fire(g, cs[0], kind)
        g.write(cs[0] + 0x31D, b"\0")
        time.sleep(0.3)
        a = slots(g)[0]
        time.sleep(1.7)
        b = slots(g)[0]
        say("%-26s used %d before, %d after 0.3 s, %d after 2 s" % (name, before, a, b))
        time.sleep(1)
    next_race(g)


def bodies(g):
    """the set of bodies in used slots"""
    t = g.u32(g.u32(K.cars(g)[0] + 0x44) + 0x24)
    words, top, bits, ptrs = g.u32(t + 4), g.u32(t + 0x44), g.u32(t + 0x58), g.u32(t + 0x50)
    raw = g.read(bits, 4 * words)
    tab = struct.unpack("<%dI" % top, g.read(ptrs, 4 * top))
    return {tab[k] for k in range(top) if raw[k >> 3] >> (k & 7) & 1}


def check_table(g):
    """problems of the table: a used slot without a body, a body twice, a body with another index"""
    t = g.u32(g.u32(K.cars(g)[0] + 0x44) + 0x24)
    words, top, bits, ptrs = g.u32(t + 4), g.u32(t + 0x44), g.u32(t + 0x58), g.u32(t + 0x50)
    raw = g.read(bits, 4 * words)
    tab = struct.unpack("<%dI" % top, g.read(ptrs, 4 * top))
    bad, seen = [], set()
    for k in range(top):
        if not raw[k >> 3] >> (k & 7) & 1:
            continue
        b = tab[k]
        if not b:
            bad.append("slot %d: no body" % k)
            continue
        if b in seen:
            bad.append("slot %d: body %08X twice" % (k, b))
        seen.add(b)
        idx = struct.unpack("<H", g.read(b + 0x20, 2))[0]
        if idx != k or g.u32(b + 0x24) != t:
            bad.append("slot %d: body %08X has index %d, table %08X" % (k, b, idx, g.u32(b + 0x24)))
    return bad


BALL_VT = 0x59B2BC


def elements(g):
    st = g.race_state()
    begin, end = struct.unpack("<II", g.read(st + 0x48, 8))
    if not begin or end < begin or end - begin > 0x40000:
        return []
    return list(struct.unpack("<%dI" % ((end - begin) // 4), g.read(begin, end - begin)))


def balls(g):
    return [e for e in elements(g) if g.u32(e) == BALL_VT]


def ball_state(g, b):
    if b not in balls(g):
        return "gone"
    return "age %.3f, +44h %d" % (f32(g, b + 0x48), g.read(b + 0x44, 1)[0])


def shots(g, b, tag, secs, after=15):
    t0 = time.time()
    n = gone = 0
    while time.time() - t0 < secs:
        st = ball_state(g, b)
        path = os.path.join(outdir, "%s_%02d.png" % (tag, n))
        g.shot(path)
        say("  %s_%02d: race %.3f s, ball %s" % (tag, n, g.race_time(), st))
        n += 1
        gone += st == "gone"
        if gone > after:
            break


def vel_addr(g, b):
    """the ball body's linear velocity (angular at +10h), as 0x468BC0 / 0x468C80 write them"""
    x = g.u32(g.u32(g.u32(b + 0x50)) + 0x10)
    e = g.u32(x + 4)
    if not e:
        return None
    return g.u32(g.u32(g.u32(e) + 0x10) + 8) + 32 * g.u32(e + 4)


def fire_one(g, car, freeze=0.0):
    """fire a ball; with freeze > 0 its velocity is held at 0 from the first sight for that long, so
    it stays a few units in front of the kart, in the camera's view"""
    before = set(balls(g))
    S.fire(g, car, P.PU_BALL)
    t0 = time.time()
    new = []
    while not new and time.time() - t0 < 1.0:
        new = [b for b in balls(g) if b not in before]
    if not new:
        return None
    b = new[0]
    t1 = time.time()
    while time.time() - t1 < freeze:
        v = vel_addr(g, b)
        if v:
            g.write(v, b"\0" * 12)
            g.write(v + 0x10, b"\0" * 12)
    return b


def step_endlook(g):
    cs = race(g, 50, 3)
    time.sleep(12)                                    # the field drives off; player 1 stands
    life = 20.0
    a = fire_one(g, cs[0], 1.5)
    say("life end: ball %08X at %s, kart at %s" % (a or 0, a and [round(v, 1) for v in struct.unpack("<3f", g.read(a + 0x10, 12))],
                                                   [round(v, 1) for v in struct.unpack("<3f", g.read(cs[0] + 0x10, 12))]))
    while a and ball_state(g, a) != "gone" and f32(g, a + 0x48) < life - 0.25:
        time.sleep(0.05)
    if a:
        shots(g, a, "end_life", 3.0)
    t0 = time.time()
    while balls(g) and time.time() - t0 < 30:          # no older live ball than the next one
        time.sleep(0.5)
    b = fire_one(g, cs[0], 1.5)
    say("reserve: ball %08X, %s, at %s" % (b or 0, ball_state(g, b) if b else "-",
                                           b and [round(v, 1) for v in struct.unpack("<3f", g.read(b + 0x10, 12))]))
    time.sleep(1.5)
    k = 1
    while slots(g)[1] - slots(g)[0] > 11 and k < 400:
        S.fire(g, cs[k % len(cs) or 1], P.PU_BALL)
        k += 1
    say("  filled: used %d of %d, ball %s" % (slots(g)[0], slots(g)[1], ball_state(g, b)))
    g.shot(os.path.join(outdir, "end_reserve_before.png"))
    for j in range(60):                                    # until a fire finds 8 or fewer free
        u, top, _ = slots(g)
        S.fire(g, cs[1 + (k + j) % (len(cs) - 1)], P.PU_BALL)
        if ball_state(g, b) == "gone" or f32(g, b + 0x48) > 1e8:
            say("  fire %d at used %d of %d (free %d before it) marked the ball" % (j + 1, u, top, top - u))
            break
    shots(g, b, "end_reserve", 3.0)
    say("  after: used %d of %d" % slots(g)[:2])
    next_race(g)


def step_where(g):
    """where a ball fired forward / backward goes, relative to the standing player 1 (2 karts)"""
    cs = race(g, 2, 3)
    time.sleep(12)
    for rear in (0, 1):
        g.write(cs[0] + 0x31D, bytes([rear]))
        b = fire_one(g, cs[0])
        g.write(cs[0] + 0x31D, b"\0")
        for t in (0.3, 1, 2, 4, 6):
            time.sleep(t - (0.3 if t > 0.3 else 0) if False else 0)
        t0 = time.time()
        for t in (0.5, 1.5, 3, 6):
            while time.time() - t0 < t:
                time.sleep(0.02)
            c = struct.unpack("<3f", g.read(cs[0] + 0x10, 12))
            p_ = struct.unpack("<3f", g.read(b + 0x10, 12)) if ball_state(g, b) != "gone" else None
            say("rear %d, %.1f s: kart %s ball %s" % (rear, t, [round(x, 1) for x in c], p_ and [round(x, 1) for x in p_]))
            g.shot(os.path.join(outdir, "where_%d_%.1f.png" % (rear, t)))
        time.sleep(15)
    next_race(g)


def step_onefree(g):
    """FREE (default 1) slots left, then BURST karts fire in the same frame. With the reserve
    (ball_room ends the oldest ball at BALL_RESERVE or fewer free) the table no longer fills to one
    free slot: take FREE = 9 there."""
    cs = race(g, 50, int(os.environ.get("TRACK", "3")))
    burst = int(os.environ.get("BURST", "10"))
    want = int(os.environ.get("FREE", "1"))
    time.sleep(2)
    for r in range(int(os.environ.get("ROUNDS", "5"))):
        cs = K.cars(g)
        k = 1
        while k < 400:
            used, top, _ = slots(g)
            if top - used <= want:
                break
            S.fire(g, cs[k % len(cs)], P.PU_BALL)
            k += 1
        used, top, _ = slots(g)
        if top - used > want:
            say("round %d: could not get to %d free (used %d of %d)" % (r + 1, want, used, top))
            time.sleep(25)
            continue
        group = [cs[(k + j) % len(cs)] for j in range(burst)]
        b0 = bodies(g)
        for car in group:
            g.write(car + P.CAR_HELD_POWERUP, struct.pack("<i", P.PU_BALL))
        ctls = [g.u32(car + 0x1F4) for car in group]
        t0 = time.time()
        while time.time() - t0 < 0.3:
            for c in ctls:
                g.write(c + 0x22, b"\x01")
        time.sleep(0.3)
        fired = sum(1 for car in group if struct.unpack("<i", g.read(car + P.CAR_HELD_POWERUP, 4))[0] != P.PU_BALL)
        after = slots(g)[0]
        b1 = bodies(g)
        bad = check_table(g)
        new, gone = len(b1 - b0), len(b0 - b1)
        say("round %d: %d free (used %d of %d); %d of %d karts fired at once; used after %d: %d new "
            "bodies, %d gone (new <= free + gone: %s); table %s" % (
            r + 1, top - used, used, top, fired, burst, after, new, gone, new <= top - used + gone,
            "; ".join(bad) if bad else "consistent"))
        time.sleep(25)                       # the balls die (20 s), the table empties again
    next_race(g)


exe = os.path.join(T.GAME, "bs_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
               check=True, stdout=subprocess.DEVNULL)
T.restore()
g = G.Game(exe)
try:
    say("== %s %s" % (step, " ".join(sys.argv[4:])))
    if step == "where":
        step_where(g)
    elif step == "endlook":
        step_endlook(g)
    elif step == "onefree":
        step_onefree(g)
    elif step == "tracks":
        step_tracks(g, [int(x) for x in sys.argv[4].split(",")], [int(x) for x in sys.argv[5].split(",")])
    else:
        step_items(g)
finally:
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.kill()
    T.restore()
