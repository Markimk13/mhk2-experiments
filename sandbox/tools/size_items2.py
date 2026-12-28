"""Item reach against karts of several sizes, at the items' real heights (sandbox; no keyboard,
focus or mouse).
usage: size_items2.py <build dir> <out dir> [sizes] [track] [--own-only]

A championship race of 2 karts (the sizes count), 150 cc, player 1.
1. Standing on the grid: an item box, then a Fakebox, an X-Feld and a Wurfloch the player drops,
   are put in front of the kart and beside it, at the height above the road where each lies in
   the game (box 0.755, Fakebox 0.80, X-Feld 0.02, Wurfloch 0.70; the road = the kart's centre -
   0.285 x size), from 3.0 units in, 0.1 at a time, until the box is taken or the item hits (its
   +44h, "armed", goes from 1 to 0; during the countdown the kart's animation does not change).
   Before it is moved, each dropped item is watched until it is armed (the Wurfloch on landing)
   and 1 s more: a hit there is the kart hit by its own item.
2. Driving (throttle by INJECT): per kind a new race, 1.5 s of full gas, then the player fires it
   (rear: Fakebox, X-Feld, Wurfloch, Glibberkugel; forward: Wurfloch, Glibberkugel) and is
   watched for 2.5 s for a hit by its own item."""
import math, os, struct, subprocess, sys, time
TOOLS = os.environ["MHK2_TOOLS"]; sys.path.insert(0, TOOLS)
import classtest as C
import kart_size_test as K
import stats_test as S
G, T, f32 = K.G, K.T, K.f32
P = S.P
INJECT = 0x00884F00
H = 0.285
args = [a for a in sys.argv[1:] if not a.startswith("--")]
own_only = "--own-only" in sys.argv
standing_only = "--standing-only" in sys.argv
build, outdir = args[0], args[1]
sizes = [int(x) for x in args[2].split(",")] if len(args) > 2 else [100, 50, 200]
track = int(args[3]) if len(args) > 3 else 3
os.makedirs(outdir, exist_ok=True)
os.environ["E2E_PLANNERS"] = "%X" % C.km_field("km_planners", os.path.join(build, "MHK2-XXL.exe"))
exe = os.path.join(T.GAME, "ks_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"], check=True, stdout=subprocess.DEVNULL)
T.restore()
g = G.Game(exe)
out = open(os.path.join(outdir, "items2.txt"), "a")

def say(line):
    print(line, flush=True); print(line, file=out, flush=True)

def vec(va):
    return struct.unpack("<3f", g.read(va, 12))

def anim(car):
    return struct.unpack("<i", g.read(car + 0x29C, 4))[0]

def race(size):
    K.set_sizes(g, size)
    g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", 2)); g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    for i in range(4): g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
    g.write(g.gp + 0x48, struct.pack("<i", 0))
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.start_time_trial(2, track, mode=1)
    cm = g.u32(0x5E8520)
    while f32(g, cm + 0x20) < 1.0:
        time.sleep(0.02)
    return K.cars(g)[0]

def axes(car):
    fr = g.u32(g.u32(car + 0x44) + 0x30)
    fx = vec(fr + 0x10)
    n = math.hypot(fx[0], fx[2]) or 1
    return (fx[0] / n, fx[2] / n), (-fx[2] / n, fx[0] / n)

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

def wait_calm(car):
    t0 = time.time()
    while anim(car) == 24 and time.time() - t0 < 8:
        time.sleep(0.1)
    time.sleep(0.5)

def near(car, dv, d, y):
    """The point d units along dv from the kart's centre (read now), y above the road."""
    c = vec(car + 0x10)
    return struct.pack("<3f", c[0] + dv[0] * d, c[1] - H * car_s + y, c[2] + dv[1] * d)

def armed(item):
    return g.read(item + 0x44, 1)[0] == 1

try:
    for size in sizes:
        s = car_s = size / 100
        res = []
        if not own_only:
            car = race(size)
            c = vec(car + 0x10)
            ground = c[1] - H * s
            fwd, side = axes(car)
            level = struct.unpack("<i", g.read(g.gp + 0x50, 4))[0]
            box = next(iter(S.find_boxes(g, level).values()))
            home = g.read(box + 0x10, 12)
            for dname, dv in (("front", fwd), ("side", side)):
                took = None
                for k in range(30):
                    d = round(3.0 - 0.1 * k, 2)
                    g.write(box + 0x68, b"\1")
                    g.write(box + 0x10, near(car, dv, d, 0.755))
                    time.sleep(0.12)
                    if not g.read(box + 0x68, 1)[0]:
                        took = d
                        break
                g.write(box + 0x10, home); g.write(box + 0x68, b"\1")
                res.append("box %s %s" % (dname, took))
                time.sleep(0.4)
            for kind, name, y, rear in ((P.PU_FAKE, "Fakebox", 0.80, 0), (P.PU_XFIELD, "X-Feld", 0.02, 0), (P.PU_HOLE, "Wurfloch", 0.70, 1)):
                for dname, dv in (("front", fwd), ("side", side)):
                    wait_calm(car)
                    a0 = anim(car)
                    item = drop(car, kind, rear)
                    if item is None:
                        res.append("%s %s: none" % (name, dname)); continue
                    t0 = time.time()
                    while not armed(item) and time.time() - t0 < 3.0:
                        time.sleep(0.02)
                    t0 = time.time(); own = False
                    while time.time() - t0 < 1.0:
                        if not armed(item):
                            own = True; break
                        time.sleep(0.02)
                    if own:
                        res.append("%s %s: OWN HIT on dropping" % (name, dname)); continue
                    got = None
                    for k in range(30):
                        d = round(3.0 - 0.1 * k, 2)
                        g.write(item + 0x10, near(car, dv, d, y))
                        time.sleep(0.12)
                        if not armed(item):
                            got = d; break
                    res.append("%s %s %s" % (name, dname, got))
            say("size %3d standing: %s" % (size, " | ".join(res)))
            g.page(0); time.sleep(1.5)
        own = []
        if standing_only:
            continue
        for kind, name, rear in ((P.PU_FAKE, "Fakebox", 0), (P.PU_XFIELD, "X-Feld", 0), (P.PU_HOLE, "Wurfloch rear", 1),
                                 (P.PU_BALL, "Glibber rear", 1), (P.PU_HOLE, "Wurfloch fwd", 0), (P.PU_BALL, "Glibber fwd", 0)):
            car = race(size)
            while g.race_time() <= 0:
                time.sleep(0.02)
            g.write(INJECT, struct.pack("<3f", 0, 0, 1.0))
            time.sleep(1.5)
            a0 = anim(car)
            v0 = math.hypot(*vec(car + P.CAR_VELOCITY)[::2])
            item = drop(car, kind, rear)
            t0 = time.time(); got = None
            seen = False
            while time.time() - t0 < 2.5:
                if item is not None and armed(item):
                    seen = True
                if anim(car) != a0 or (seen and kind in (P.PU_FAKE, P.PU_XFIELD) and not armed(item)):
                    got = round(time.time() - t0, 2); break
                time.sleep(0.02)
            g.write(INJECT, struct.pack("<3f", 0, 0, 0))
            own.append("%s at %.0f u/s: %s" % (name, v0, "HIT after %.2f s" % got if got is not None else ("no item" if item is None else "not hit")))
            g.page(0); time.sleep(1.5)
        say("size %3d driving, own items: %s" % (size, " | ".join(own)))
finally:
    g.write(INJECT, struct.pack("<3f", 0, 0, 0))
    g.kill(); T.restore()
