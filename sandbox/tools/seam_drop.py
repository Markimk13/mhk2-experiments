"""Issue #32: a recorded moment again in the real game: player 1's kart is put on the road a few steps
before a kick, with the place, turn and speed of a race_recorder.py recording, again and again at
slightly other places, full throttle; how often does it jump? (sandbox; no keyboard, focus or mouse)

usage (from sandbox): py tools/seam_drop.py <build dir> <recording.csv> <t> [--track 2] [--size 50]
           [--tune a,..,h] [--tries 600] [--fps 170] [--ahead M] [--side M] [--back S] [--limit S]
--fps 170: 5.9 ms a step as in the race of 2026-12-20; at a cap of exactly 200 the frame (4.99 ms) is below the
physics' shortest step (5 ms) and it runs every second frame only.
<t>: the race time of the last calm row, one step before the kick. Each try: the kart is put at the row
--back seconds (0.023) before <t> until it drives there as calm as recorded, then at <t>, up to --ahead (0.02)
before or behind that place and --side (0.01) beside it (a fixed series, the same for every build). The
process stands still while all copies of the body's matrix and its speed are written; a write that a
running physics step undoes is repeated. A kick: a turn of more than 5 degrees or a rise of more than
8 units/s above the recorded row's within 0.04 s; the last line gives the change of the speed (a real bump turns the kart, a
false push also takes its speed). Stops after --limit (80) seconds.
"""
import argparse, ctypes, math, os, struct, subprocess, sys, time
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import kart_size_test as K
import stats_test as S
from mhk2patch.pe import PE
G, T, P, f32 = K.G, K.T, S.P, K.f32
INJECT = 0x00884F00                     # steer, brake, throttle


def dot(a, b): return sum(x * y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


class Stopped:
    """The game's process stands still inside the with block."""
    def __init__(self, pid):
        self.h = ctypes.windll.kernel32.OpenProcess(0x0800, False, pid)

    def __enter__(self):
        ctypes.windll.ntdll.NtSuspendProcess(self.h)

    def __exit__(self, *_):
        ctypes.windll.ntdll.NtResumeProcess(self.h)


def recorded(path, t):
    with open(path) as f:
        cols = f.readline().strip().split(",")
        best = None
        for line in f:
            v = line.split(",")
            if v[1] == "0" and (best is None or abs(float(v[0]) - t) < abs(float(best[0]) - t)):
                best = v
            if float(v[0]) > t + 1:
                break
    r = dict(zip(cols, best))
    g = lambda *n: tuple(float(r[k]) for k in n)
    side, up = g("fx", "fy", "fz"), g("ux", "uy", "uz")          # (the recorder's fx fy fz: the side axis)
    return g("x", "y", "z"), g("vx", "vy", "vz"), (cross(up, side), up, side)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("build"); ap.add_argument("csv"); ap.add_argument("t", type=float)
    ap.add_argument("--track", type=int, default=2)
    ap.add_argument("--size", type=int, default=50)
    ap.add_argument("--tune", default="215,275,125,100,100,100,100,100")
    ap.add_argument("--tries", type=int, default=600)
    ap.add_argument("--fps", type=int, default=170)
    ap.add_argument("--ahead", type=float, default=0.02)
    ap.add_argument("--back", type=float, default=0.023)
    ap.add_argument("--limit", type=float, default=80)
    ap.add_argument("--side", type=float, default=0.01)
    a = ap.parse_args()
    last, start = recorded(a.csv, a.t), recorded(a.csv, a.t - a.back)
    src = os.path.join(a.build, "MHK2-XXL.exe")
    exe = os.path.join(T.GAME, "drop_test.exe")
    subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), src, exe, str(a.fps)], check=True, stdout=subprocess.DEVNULL)
    T.restore()
    g = G.Game(exe)
    try:
        K.set_sizes(g, 100)
        g.write(g.gp + P.CHAR_SIZE_VALUES, struct.pack("<8i", *[100] * 7, a.size))
        S.tuning(g, [int(x) for x in a.tune.split(",")])
        for i in range(4):
            g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", a.track))
        g.write(g.gp + 0x48, struct.pack("<i", 0))
        g.start_time_trial(5, a.track, mode=1)
        car = K.cars(g)[0]
        base = P.IMAGE_BASE + next(r for n, r, *_ in PE(open(src, "rb").read()).sections() if n.rstrip(b"\0") == P.KART_SECTION)
        time.sleep(2.0)
        pc = g.u32(car + 0x44)
        fr = g.u32(pc + 0x30)
        entry = g.u32(g.u32(pc + 0x10) + 4)
        arr, idx = g.u32(g.u32(entry) + 0x10), g.u32(entry + 4)
        mat, vl = g.u32(arr) + 64 * idx, g.u32(arr + 8) + 32 * idx
        vec = lambda p, n=3: struct.unpack("<%df" % n, g.read(p, 4 * n))
        stop = Stopped(int(open(os.path.join(T.GAME, "game.pid")).read()))
        # every copy of the kart's matrix: the body's, the two of its frame, the two of the car's frame
        o10 = g.u32(pc + 0x10)
        copies = [mat, g.u32(o10 + 8), g.u32(o10 + 8) + 0x40, fr + 0x10, fr + 0x50]
        with stop:                                              # each copy's axes and place seen from the car's frame
            F, p, Ms = vec(fr + 0x10, 12), vec(car + 0x10), [vec(c, 16) for c in copies]
        frame = [F[0:3], F[4:7], F[8:11]]                       # forward, up, side
        Q = [[[dot(M[4 * i:4 * i + 3], f) for f in frame] for i in range(3)] for M in Ms]
        D = [[dot([M[12 + k] - F0 for k, F0 in enumerate(p)], f) for f in frame] for M in Ms]
        print("km_size %s, offsets %s, axes' diagonals %s" % (list(g.read(K.km(base, "km_size"), 2)),
              [[round(x, 3) for x in d] for d in D], [[round(q[i][i], 2) for i in range(3)] for q in Q]), flush=True)
        g.write(INJECT, struct.pack("<3f", 0, 0, 1.0))
        def put(row, s, w):
            """The kart at the recorded row, s ahead and w beside; True when it is there one step later."""
            p0, v0, r0 = row
            sp = math.sqrt(dot(v0, v0))
            at = [p0[k] + v0[k] / sp * s + r0[2][k] * w for k in range(3)]
            now = g.race_time()
            while g.race_time() == now:
                pass
            with stop:
                for c, q, d in zip(copies, Q, D):
                    for i in range(3):
                        g.write(c + 16 * i, struct.pack("<3f", *(sum(q[i][j] * r0[j][k] for j in range(3)) for k in range(3))))
                    g.write(c + 48, struct.pack("<3f", *(at[k] + sum(d[j] * r0[j][k] for j in range(3)) for k in range(3))))
                g.write(car + 0x10, struct.pack("<3f", *at))
                g.write(vl, struct.pack("<3f", *v0))
                g.write(vl + 16, struct.pack("<3f", 0, 0, 0))
            wait(1.3 / a.fps)
            return math.dist(vec(car + 0x10), at) < 1.5

        def wait(s):
            t = g.race_time()
            while g.race_time() - t < s:
                pass

        def calm(row):
            return dot(vec(fr + 0x20), row[2][1]) > 0.9998 and math.dist(vec(car + P.CAR_VELOCITY), row[1]) < 1.5

        kicks, n, writes, rest, row_bad, worst, change = 0, 0, 0, 0, 0, [], []
        t_all = time.time()
        while n < a.tries and time.time() - t_all < a.limit:
            if struct.unpack("<i", g.read(car + P.CAR_ANIM, 4))[0] >= 15:
                time.sleep(0.05)
                continue
            writes += 1
            if not put(start, 0, 0):                            # a write inside a physics step is lost
                continue
            wait(1.3 / a.fps)
            if not calm(start):                                 # still tumbling from the try before
                rest += 1
                row_bad += 1
                if row_bad % 4 == 0:                            # let it roll out or be set back
                    time.sleep(0.7)
                continue
            row_bad = 0
            s, w = a.ahead * (2 * (n * 0.618034 % 1) - 1), a.side * (2 * (n * 0.754878 % 1) - 1)
            if not put(last, s, w):
                continue
            t0, turn, rise, dv = g.race_time(), 0.0, -99.0, 0.0
            while g.race_time() - t0 < 0.04:
                u, v = vec(fr + 0x20), vec(car + P.CAR_VELOCITY)
                turn = max(turn, math.degrees(math.acos(max(-1, min(1, dot(u, last[2][1]))))))
                rise = max(rise, v[1] - last[1][1])
                dv = max(dv, math.dist(v, last[1]))
            n += 1
            k = turn > 5 or rise > 8
            kicks += k
            if k:
                print("  kick: %+.1f mm ahead, %+.0f mm beside, turn %.1f, rise %.1f, speed changed by %.1f" % (s * 1000, w * 1000, turn, rise, dv), flush=True)
            worst.append((round(turn, 1), round(rise, 1)))
            change.append(dv)
        print("%d writes, %d times not calm yet" % (writes, rest))
        if not worst:
            raise SystemExit("the kart never stood calm at the start")
        worst.sort(reverse=True)
        print("%s: %d tries, %d kicks; turn and rise of the worst: %s; the middle one %s" % (
            os.path.basename(os.path.normpath(a.build)), n, kicks, worst[:6], worst[len(worst) // 2]), flush=True)
        change.sort()
        print("change of the speed (units/s, any direction): median %.1f, 90 %% %.1f, most %.1f; over 10: %d of %d" % (
            change[n // 2], change[n * 9 // 10], change[-1], sum(c > 10 for c in change), n), flush=True)
    finally:
        g.kill()
        T.restore()


if __name__ == "__main__":
    main()
