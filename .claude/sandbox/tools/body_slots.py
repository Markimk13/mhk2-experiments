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


def step_onefree(g):
    cs = race(g, 50, 3)
    burst = int(os.environ.get("BURST", "10"))
    time.sleep(2)
    for r in range(int(os.environ.get("ROUNDS", "5"))):
        cs = K.cars(g)
        k = 1
        while True:
            used, top, _ = slots(g)
            if used >= top - 1:
                break
            S.fire(g, cs[k % len(cs)], P.PU_BALL)
            k += 1
        used, top, _ = slots(g)
        if used != top - 1:
            say("round %d: could not stop at one free slot (used %d of %d)" % (r + 1, used, top))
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
        say("round %d: one free slot (used %d of %d); %d of %d karts fired at once; used after %d: %d new "
            "bodies, %d gone (new <= 1 + gone: %s); table %s" % (
            r + 1, used, top, fired, burst, after, new, gone, new <= 1 + gone, "; ".join(bad) if bad else "consistent"))
        time.sleep(25)                       # the balls die (20 s), the table empties again
    next_race(g)


exe = os.path.join(T.GAME, "bs_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
               check=True, stdout=subprocess.DEVNULL)
T.restore()
g = G.Game(exe)
try:
    say("== %s %s" % (step, " ".join(sys.argv[4:])))
    if step == "onefree":
        step_onefree(g)
    elif step == "tracks":
        step_tracks(g, [int(x) for x in sys.argv[4].split(",")], [int(x) for x in sys.argv[5].split(",")])
    else:
        step_items(g)
finally:
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.kill()
    T.restore()
