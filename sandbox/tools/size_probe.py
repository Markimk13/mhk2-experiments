"""Heights for the item reach of kart sizes (sandbox; no keyboard, focus or mouse).
usage: size_probe.py <build dir> <out dir> [track] [secs]

1. Grid of a 2-kart championship race at 50 / 100 / 200 %: player 1's centre (car+10h) y; the
   centre's height above the ground is h * s, so h = y(200) - y(100). Then the player drops a
   Fakebox, an X-Feld and a rear Wurfloch: where each lies 1.5 s later, relative to the car
   (along, up, across), and its height above the ground (y - (y(100) - h)).
2. A 7-kart championship race at 100 %, computer karts only (player 1 taken over): every item
   box taken, with the horizontal distance and the height of the taking kart's centre over the
   box (car y - box y) at that frame."""
import math, os, struct, subprocess, sys, time
TOOLS = os.environ["MHK2_TOOLS"]; sys.path.insert(0, TOOLS)
import classtest as C
import kart_size_test as K
import stats_test as S
import e2e_race as E
G, T, f32 = K.G, K.T, K.f32
P = S.P
argv = sys.argv[1:]
build, outdir = argv[0], argv[1]
track = int(argv[2]) if len(argv) > 2 else 3
secs = float(argv[3]) if len(argv) > 3 else 60
os.makedirs(outdir, exist_ok=True)
os.environ["E2E_PLANNERS"] = "%X" % C.km_field("km_planners", os.path.join(build, "MHK2-XXL.exe"))
exe = os.path.join(T.GAME, "ks_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"], check=True, stdout=subprocess.DEVNULL)
T.restore()
g = G.Game(exe)
out = open(os.path.join(outdir, "probe.txt"), "a")

def say(line):
    print(line, flush=True); print(line, file=out, flush=True)

def vec(va):
    return struct.unpack("<3f", g.read(va, 12))

def race(size, karts):
    K.set_sizes(g, size)
    g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", karts)); g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    for i in range(4): g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
    g.write(g.gp + 0x48, struct.pack("<i", 0))
    g.start_time_trial(2, track, mode=1)
    cm = g.u32(0x5E8520)
    while f32(g, cm + 0x20) < 1.0:
        time.sleep(0.02)
    return K.cars(g)

def local(car, p):
    """p relative to the car: along its x (forward), world up, across."""
    c = vec(car + 0x10)
    fr = g.u32(g.u32(car + 0x44) + 0x30)
    fx = vec(fr + 0x10)
    d = [a - b for a, b in zip(p, c)]
    n = math.hypot(fx[0], fx[2]) or 1
    fwd = (fx[0] / n, fx[2] / n)
    return d[0] * fwd[0] + d[2] * fwd[1], d[1], -d[0] * fwd[1] + d[2] * fwd[0]

try:
    ys = {}
    for size in (100, 200, 50):
        car = race(size, 2)[0]
        ys[size] = vec(car + 0x10)[1]
        drops = []
        for kind, name, rear in ((P.PU_FAKE, "Fakebox", 0), (6, "X-Feld", 0), (P.PU_HOLE, "Wurfloch rear", 1)):
            g.write(car + 0x31D, bytes([rear]))
            before = {e[0] for e in S.entries(g) if e[0]}
            S.fire(g, car, kind)
            g.write(car + 0x31D, b"\0")
            time.sleep(1.5)
            e = next((x[0] for x in S.entries(g) if x[0] and x[1] == kind and x[0] not in before), None)
            if e:
                drops.append((name, local(car, vec(e + 0x10)), vec(e + 0x10)[1]))
        h = ys.get(200, 0) - ys.get(100, 0)
        ground = ys[100] - h if 200 in ys else None
        say("size %3d: centre y %.3f" % (size, ys[size]) + "".join(
            " | %s at along %.2f up %.2f across %.2f%s" % (n, a, u, c, "" if ground is None else ", %.2f over the ground" % (y - ground))
            for n, (a, u, c), y in drops))
        g.page(0); time.sleep(1.5)
    h = ys[200] - ys[100]
    say("centre height over the ground at 100 %%: h = %.3f (50 %%: %.3f, expected %.3f)" % (h, ys[100] - ys[50], h / 2))
    # 2. boxes taken in a race of computer karts
    cars = race(100, 7)
    E.take_over(g, 0)
    level = struct.unpack("<i", g.read(g.gp + 0x50, 4))[0]
    boxes = list(S.find_boxes(g, level).values())
    there = {b: g.read(b + 0x68, 1)[0] for b in boxes}
    t0 = time.time()
    taken = []
    while time.time() - t0 < secs:
        for b in boxes:
            now = g.read(b + 0x68, 1)[0]
            if there[b] and not now:
                bp = vec(b + 0x10)
                best = None
                for c in cars:
                    cp = vec(c + 0x10)
                    dh = math.hypot(cp[0] - bp[0], cp[2] - bp[2])
                    if best is None or dh < best[0]:
                        best = (dh, cp[1] - bp[1], math.dist(cp, bp))
                taken.append(best)
            there[b] = now
        time.sleep(0.003)
    for dh, dy, d3 in taken:
        say("box taken: horizontal %.2f, car centre over the box %.2f, 3D %.2f" % (dh, dy, d3))
    if taken:
        say("boxes taken %d: car centre over the box min %.2f, median %.2f, max %.2f" % (
            len(taken), min(t[1] for t in taken), sorted(t[1] for t in taken)[len(taken) // 2], max(t[1] for t in taken)))
finally:
    g.kill(); T.restore()
