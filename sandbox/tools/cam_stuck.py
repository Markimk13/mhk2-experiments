"""How fast the camera behind player 1's kart comes back after a wall pulled it in, per kart size
(KCAM_BALL_SITES, KCAM_GROW_SITE; sandbox, no keyboard, focus or mouse).

usage: cam_stuck.py <build dir> <out file> [sizes 50,70,85,100,200] [tracks 1] [--secs N]
                    [--preset NAME]  (the tuning class with that preset, player 1's opponents at 200 %)
  --at P [--karts N] [--tune A,B,..]: every kart at that size; the camera follows each kart that comes
    to the place P along the path, is pulled in there, and the time until it is back is measured (the
    user's race on Winter, 2026-12-20: --at 0.923 --tune 215,275,125,100,100,100,100,100).
Per size a race of 7 karts (class 250 cc), player 1 driven by the computer. Every 4.5 s the camera is
pulled in as by a wall (+ACh = 0.15 as after a crash, --pull, +B0h = 0.2): the time until +ACh is back at 95 % of the longest
distance +A8h (4 s = not back). Also the share of all samples with the camera nearer than that, without
the pulls' own samples, and how long the longest such stretch was.
"""
import math, os, struct, subprocess, sys, time
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import kart_size_test as K
import e2e_race as E
from mhk2patch.pe import PE
G, T, P, S, f32 = K.G, K.T, K.P, K.S, K.f32
SECS = 40.0
if "--secs" in sys.argv:
    i = sys.argv.index("--secs"); SECS = float(sys.argv[i + 1]); del sys.argv[i:i + 2]
def opt(name, default):
    if name in sys.argv:
        i = sys.argv.index(name); v = type(default)(sys.argv[i + 1]); del sys.argv[i:i + 2]
        return v
    return default


AT, KARTS, TUNE = opt("--at", -1.0), opt("--karts", 7), opt("--tune", "")
PULL = opt("--pull", 0.15)                        # a crash can bring it nearer than the 0.5 of a wall
PRESET = None
if "--preset" in sys.argv:
    i = sys.argv.index("--preset"); PRESET = sys.argv[i + 1]; del sys.argv[i:i + 2]
build, outf = sys.argv[1:3]
sizes = [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else "50,70,85,100,200").split(",")]
tracks = [int(x) for x in (sys.argv[4] if len(sys.argv) > 4 else "1").split(",")]
data = bytearray(open(os.path.join(build, "MHK2-XXL.exe"), "rb").read())
BASE = P.IMAGE_BASE + next(r for n, r, *_ in PE(data).sections() if n.rstrip(b"\0") == P.KART_SECTION)
os.environ["E2E_PLANNERS"] = "%X" % BASE
exe = os.path.join(T.GAME, "cam_stuck.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
               check=True, stdout=subprocess.DEVNULL)
os.makedirs(os.path.dirname(os.path.abspath(outf)), exist_ok=True)
out = open(outf, "w", encoding="utf-8")


def say(s):
    print(s, flush=True); print(s, file=out, flush=True)


def place(g, track, size, cam, far):
    """Camera cam follows one kart after the other from 0.01 before AT; pulled in at AT."""
    cs, back, t0 = K.cars(g), [], g.race_time()
    prog = lambda c: f32(g, c + 0x224) % 1.0
    anim = lambda c: g.u32(c + P.CAR_ANIM)
    hold = []
    while g.race_time() - t0 < SECS:
        k = next((c for c in cs if AT - 0.012 < prog(c) < AT - 0.004), None)
        if not k:
            time.sleep(0.005); continue
        g.write(cam + 0xA4, struct.pack("<I", k))
        t = g.race_time()
        while not AT <= prog(k) < AT + 0.05 and g.race_time() - t < 2:
            time.sleep(0.004)
        t, n, touch = g.race_time(), 0, 0
        g.write(cam + 0xB0, struct.pack("<f", 0.2)); g.write(cam + 0xAC, struct.pack("<f", PULL))
        while f32(g, cam + 0xAC) < 0.95 * far and g.race_time() - t < 4 and anim(k) not in (15, 20):
            n += 1; touch += f32(g, cam + 0xB0) > 0.19
            time.sleep(0.004)
        if anim(k) not in (15, 20):
            back.append(g.race_time() - t); hold.append(100.0 * touch / max(n, 1))
    b = sorted(back)
    say("track %d size %3d at %.3f: %d passes, back after median %.2f s, mean %.2f, over 1.5 s %d, not in 4 s %d; ball touched something in %.0f %% of the samples"
        % (track, size, AT, len(b), b[len(b) // 2], sum(b) / len(b), sum(x > 1.5 for x in b), sum(x >= 3.99 for x in b), sum(hold) / len(hold)))
    g.page(0); time.sleep(1.5)


def race(g, track, size):
    K.set_sizes(g, size)
    g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", KARTS))
    g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
    for i in range(4):
        g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
    g.write(g.gp + 0x48, struct.pack("<i", 0))
    if PRESET:
        S.tuning(g, dict(P.TUNE_PRESETS)[PRESET])
        g.write(g.gp + P.CHAR_SIZE_VALUES, struct.pack("<8i", *[200] * 7 + [size]))
    if TUNE:
        S.tuning(g, [int(x) for x in TUNE.split(",")])
    g.start_time_trial(5 if PRESET or TUNE else 4, track, mode=1)
    time.sleep(0.5)
    car = K.cars(g)[0]
    s = (size if size >= 100 else round(math.sqrt(size * 100))) / 100
    E.take_over(g, 0)
    while g.race_time() < 4:
        time.sleep(0.05)
    cams = [c for c in K.find_values(g, K.CAM_VT) if g.u32(c + 0xA4) == car and abs(f32(g, c + 0xA8) - 3.5355 * s) < 0.02]
    # the one in use: its position (+10h) follows the kart
    cams = [c for c in cams if math.dist(struct.unpack("<3f", g.read(c + 0x10, 12)), struct.unpack("<3f", g.read(car + 0x10, 12))) < 5]
    if not cams:
        return say("track %d size %d: no camera" % (track, size))
    c = cams[0]
    far = f32(g, c + 0xA8)
    if AT >= 0:
        return place(g, track, size, c, far)
    back, near, n, longest, since, pulled = [], 0, 0, 0.0, None, None
    t0 = g.race_time(); nxt = t0 + 1
    while g.race_time() - t0 < SECS:
        now, d = g.race_time(), f32(g, c + 0xAC)
        ok = d >= 0.95 * far
        if pulled is not None:
            if ok or now - pulled > 4:
                back.append(min(now - pulled, 4.0)); pulled = None; since = None
                nxt = now + 1.5
        else:
            n += 1; near += not ok
            since = None if ok else (since if since is not None else now)
            if since is not None:
                longest = max(longest, now - since)
            if now >= nxt and ok or now >= nxt + 5:
                g.write(c + 0xB0, struct.pack("<f", 0.2)); g.write(c + 0xAC, struct.pack("<f", PULL))
                pulled = now
        time.sleep(0.004)
    b = sorted(back)
    say("track %d size %3d: longest %.2f, pulled in %2d times: back after median %.2f s, longest %.2f s, not back in 4 s %d; by itself nearer %4.1f %% of the time, longest %.1f s"
        % (track, size, far, len(b), b[len(b) // 2], b[-1], sum(x >= 4 for x in b), 100.0 * near / max(n, 1), longest))
    g.page(0); time.sleep(1.5)


T.restore()
g = G.Game(exe)
try:
    for t in tracks:
        for s in sizes:
            race(g, t, s)
finally:
    g.kill(); T.restore()
