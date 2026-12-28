"""Item timings in the game, for issue #43 (sandbox; no keyboard, focus or mouse).
usage: items_probe.py <build dir> <out dir> [track] [--skip-life] [--only-life] [--skip-respawn] [--many=N] [--kinds=Fakebox,X-Feld,Wurfloch]

A championship race of 2 karts, 150 cc, player 1 standing on the grid (track 3 by default: flat).
1. Respawn: an item box is put on player 1 until it is taken (+68h 1 -> 0); the race clock until
   +68h is 1 again, three times, and the box's timer +6Ch right after the take.
2. Hit: a Fakebox, an X-Feld and a Wurfloch player 1 drops are moved onto the kart after the
   start (each in a new race, after the start's animation 20); per hit the race time of the hit
   state (animation 24 spin, 15 drop, or the hit timer car+268h of the X-Feld), and, with full
   throttle injected from the hit on, the time until the kart is faster than 5 units/s again.
3. Lying time (unless --skip-life; --only-life skips part 2): a Fakebox, an X-Feld and a Wurfloch
   are dropped, lifted 50 units (out of the computer kart's way), left 60 s of race time (a loss
   of +44h in that time is logged), then moved onto the kart: a hit means the game kept them.
4. --many=N: N of each of the three dropped and lifted 50 units in a grid; the physics world's table of
   active objects before and after; the first and the last of each kind must still hit."""
import math, os, struct, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.environ.get("MHK2_TOOLS") or (HERE if os.path.exists(os.path.join(HERE, "stats_test.py")) else
                                         os.path.join(os.getcwd(), "sandbox", "tools"))
sys.path.insert(0, TOOLS)
import classtest as C
import kart_size_test as K
import stats_test as S
G, T, f32 = K.G, K.T, K.f32
P = S.P
INJECT = 0x00884F00
H = 0.285
args = [a for a in sys.argv[1:] if not a.startswith("--")]
skip_life = "--skip-life" in sys.argv
many = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--many=")), 0)
build, outdir = args[0], args[1]
track = int(args[2]) if len(args) > 2 else 3
os.makedirs(outdir, exist_ok=True)
os.environ["E2E_PLANNERS"] = "%X" % C.km_field("km_planners", os.path.join(build, "MHK2-XXL.exe"))
exe = os.path.join(T.GAME, "ip_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
               check=True, stdout=subprocess.DEVNULL)
T.restore()
g = G.Game(exe)
out = open(os.path.join(outdir, "items_probe.txt"), "a")


def say(line):
    print(line, flush=True); print(line, file=out, flush=True)


def vec(va):
    return struct.unpack("<3f", g.read(va, 12))


def anim(car):
    return struct.unpack("<i", g.read(car + 0x29C, 4))[0]


def speed(car):
    v = vec(car + P.CAR_VELOCITY)
    return math.hypot(v[0], v[2])


def race():
    K.set_sizes(g, 100)
    g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", 2)); g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    for i in range(4):
        g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
    g.write(g.gp + 0x48, struct.pack("<i", 0))
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.start_time_trial(2, track, mode=1)
    cm = g.u32(0x5E8520)
    while f32(g, cm + 0x20) < 1.0:
        time.sleep(0.02)
    car = K.cars(g)[0]
    while g.race_time() <= 0:
        time.sleep(0.02)
    t0 = time.time()                    # the start's animation 20 refuses hits (as a respawn)
    while anim(car) == 20 and time.time() - t0 < 20:
        time.sleep(0.05)
    say("  (race start: anim 20 for %.1f s of wall time after the clock started)" % (time.time() - t0))
    return car


def on_kart(car, y):
    c = vec(car + 0x10)
    return struct.pack("<3f", c[0], c[1] - H + y, c[2])


def drop(car, kind, rear=0):
    g.write(car + 0x31D, bytes([rear]))
    before = {e[0] for e in S.entries(g) if e[0]}
    S.fire(g, car, kind)
    g.write(car + 0x31D, b"\0")
    t0 = time.time()
    while time.time() - t0 < 2.0:
        e = next((x[0] for x in S.entries(g) if x[0] and x[1] == kind and x[0] not in before), None)
        if e:
            return e
        time.sleep(0.01)
    return None


def armed(item):
    return g.read(item + 0x44, 1)[0] == 1


def wait_armed(item):
    t0 = time.time()
    while not armed(item) and time.time() - t0 < 3.0:
        time.sleep(0.02)
    return armed(item)


def calm(car):
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    t0 = time.time()
    while (hit_state(car) or speed(car) > 0.5) and time.time() - t0 < 10:
        time.sleep(0.1)
    time.sleep(0.3)


def slow(car):
    return f32(g, car + 0x268)


def hit_state(car):
    """Hit: animation 24 (spin: Lenkrakete, Glibberkugel, Fakebox), 15 (drop: Wurfloch), or the hit
    timer car+268h running (X-Feld: 2 s of x 0.96 per frame, flag car+26Ch)."""
    return anim(car) in (15, 24) or slow(car) > 0


def hit(car, item, y):
    """Move the item onto the kart; returns (time in animation 15 / 24 or the timer, time to
    5 u/s, the animation, the timer at the hit) in race seconds."""
    t_hit = None
    for _ in range(40):
        g.write(item + 0x10, on_kart(car, y))
        time.sleep(0.02)
        if hit_state(car):
            t_hit = g.race_time(); a_hit = anim(car); s_hit = slow(car); break
    if t_hit is None:
        say("  (no hit: anim %d, active %d, held %d, +2ACh %d, speed %.1f, item armed %d)" % (
            anim(car), struct.unpack("<i", g.read(car + 0x274, 4))[0], struct.unpack("<i", g.read(car + 0x270, 4))[0],
            g.read(car + 0x2AC, 1)[0], speed(car), g.read(item + 0x44, 1)[0]))
        return None
    g.write(INJECT, struct.pack("<3f", 0, 0, 1.0))
    t_anim = t_go = None
    t0 = time.time()
    while time.time() - t0 < 12 and (t_anim is None or t_go is None):
        t = g.race_time()
        if t_anim is None and not hit_state(car):
            t_anim = t - t_hit
        if t_go is None and speed(car) > 5.0:
            t_go = t - t_hit
        time.sleep(0.01)
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    return t_anim, t_go, a_hit, s_hit


KINDS = ((P.PU_FAKE, "Fakebox", 0.80, 0), (P.PU_XFIELD, "X-Feld", 0.02, 0), (P.PU_HOLE, "Wurfloch", 0.70, 1))
only = next((a.split("=")[1].split(",") for a in sys.argv if a.startswith("--kinds=")), None)
if only:
    KINDS = tuple(k for k in KINDS if k[1] in only)
skip_respawn = "--skip-respawn" in sys.argv
only_life = "--only-life" in sys.argv
try:
    car = race()
    level = struct.unpack("<i", g.read(g.gp + 0x50, 4))[0]
    box = next(iter(S.find_boxes(g, level).values()))
    home = g.read(box + 0x10, 12)
    for n in range(0 if skip_respawn else 3):
        g.write(box + 0x68, b"\1")
        took = None
        for _ in range(60):
            g.write(box + 0x10, on_kart(car, 0.755))
            time.sleep(0.02)
            if not g.read(box + 0x68, 1)[0]:
                took = g.race_time(); break
        timer = f32(g, box + 0x6C)
        g.write(box + 0x10, home)
        back = None
        t0 = time.time()
        while took is not None and time.time() - t0 < 15:
            if g.read(box + 0x68, 1)[0]:
                back = g.race_time() - took; break
            time.sleep(0.005)
        say("respawn %d: taken at %s, timer after the take %.3f, back after %s s" % (
            n, took and round(took, 2), timer, back and round(back, 3)))
        time.sleep(0.5)
    for kind, name, y, rear in (() if only_life else KINDS):
        for n in range(2):
            g.page(0); time.sleep(1.5)
            car = race()
            calm(car)
            item = drop(car, kind, rear)
            if item is None or not wait_armed(item):
                say("hit %s %d: no armed item" % (name, n)); continue
            time.sleep(0.5)
            r = hit(car, item, y)
            say("hit %s %d: %s" % (name, n, "not hit" if r is None else
                "hit state for %s s, 5 u/s after %s s (animation %s, timer car+268h %s at the hit)" % tuple(None if v is None else round(v, 2) for v in r)))
    if not skip_life:
        g.page(0); time.sleep(1.5)
        car = race()
        calm(car)
        items = []
        for kind, name, y, rear in KINDS:
            item = drop(car, kind, rear)
            if item is not None and wait_armed(item):
                c = vec(item + 0x10)      # 50 units up: out of reach of the computer kart's laps
                g.write(item + 0x10, struct.pack("<3f", c[0] + 3 * len(items), c[1] + 50, c[2]))
                items.append((kind, name, y, item, g.race_time()))
            time.sleep(1.0)
        t_end = g.race_time() + 60
        lost = set()
        while g.race_time() < t_end:
            for kind, name, y, item, t_drop in items:
                if name not in lost and not armed(item):
                    lost.add(name)
                    say("lying %s: +44h went 0 after %.1f s" % (name, g.race_time() - t_drop))
            time.sleep(0.5)
        for kind, name, y, item, t_drop in items:
            calm(car)
            r = hit(car, item, y)
            say("lying %s: %.0f s after the drop %s" % (name, g.race_time() - t_drop,
                "not hit (gone?)" if r is None else "still hits (hit state for %s s)" % (r[0] and round(r[0], 2))))
    if many:
        g.page(0); time.sleep(1.5)
        car = race()
        # Many placed items at once: the physics world's table of active objects (#16: [[car+44h]+24h],
        # +48h size, +4Ch count) before and after, then the first and the last of each kind must still hit.
        world = g.u32(g.u32(car + 0x44) + 0x24)
        phys = lambda: (g.u32(world + 0x48), g.u32(world + 0x4C))
        say("many: physics table size %d, count %d before" % phys())
        calm(car)
        placed = []
        for kind, name, y, rear in KINDS:
            for n in range(many):
                item = drop(car, kind, rear)
                if item is None or not wait_armed(item):
                    continue
                c = vec(item + 0x10)
                k = len(placed)
                g.write(item + 0x10, struct.pack("<3f", c[0] + 3 * (k % 10), c[1] + 50, c[2] + 3 * (k // 10 - 5)))
                placed.append((name, y, item))
        say("many: %d items placed (%s), physics table size %d, count %d" % ((len(placed), ", ".join(
            "%s %d" % (k[1], sum(1 for p in placed if p[0] == k[1])) for k in KINDS)) + phys()))
        for name in ("Fakebox", "X-Feld", "Wurfloch"):
            mine = [p for p in placed if p[0] == name]
            for _, y, item in (mine[:1] + mine[-1:]) if mine else ():
                calm(car)
                r = hit(car, item, y)
                say("many: %s %s" % (name, "not hit" if r is None else "hits"))
finally:
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.kill(); T.restore()
