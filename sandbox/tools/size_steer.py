"""Steering of player 1 at several kart sizes (sandbox; no keyboard, no focus).
usage: size_steer.py <build dir> <out dir> [sizes] [speeds] [track] [--cls N] [--hold S]

A championship race of 2 karts (so the sizes count). Player 1 gets full throttle until it
reaches the speed, then full steering to the left while the throttle holds the speed (on / off),
for --hold seconds (default 1.0; --steer 0..1, default 1). Prints per size and speed: the turn rate of the body (degrees
per second) and the radius of the path (speed / turn rate of the velocity) in the last half of
the hold, the time until the body turns at 63 % of that rate, and the slip angle."""
import math, os, struct, subprocess, sys, time
TOOLS = os.environ["MHK2_TOOLS"]; sys.path.insert(0, TOOLS)
import classtest as C
import kart_size_test as K
G, T, P, f32 = K.G, K.T, K.P, K.f32
INJECT = 0x00884F00                     # steer, brake, throttle (player controller of the test build)
argv = sys.argv[1:]
def opt(name, default):
    if name in argv:
        i = argv.index(name); v = argv[i + 1]; del argv[i:i + 2]; return v
    return default
cls = int(opt("--cls", 4)); side = -1.0 if "--right" in argv else 1.0
if "--right" in argv: argv.remove("--right")
hold = float(opt("--hold", 1.0)); steer = float(opt("--steer", 1.0))
build, outdir = argv[0], argv[1]
sizes = [int(x) for x in argv[2].split(",")] if len(argv) > 2 else [100, 50, 200]
speeds = [float(x) for x in argv[3].split(",")] if len(argv) > 3 else [15, 30, 45]
track = int(argv[4]) if len(argv) > 4 else 3
os.makedirs(outdir, exist_ok=True)
os.environ["E2E_PLANNERS"] = "%X" % C.km_field("km_planners", os.path.join(build, "MHK2-XXL.exe"))
exe = os.path.join(T.GAME, "ks_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"], check=True, stdout=subprocess.DEVNULL)
T.restore()
g = G.Game(exe)
out = open(os.path.join(outdir, "steer.txt"), "a")

def yaw(m):          # heading of the body's forward axis (frame +30h) in the ground plane
    return math.atan2(m[0], m[2])

try:
    for v_target in speeds:
        for size in sizes:
            K.set_sizes(g, size)
            g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", 2)); g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
            for i in range(4): g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
            g.write(g.gp + 0x48, struct.pack("<i", 0))
            g.write(INJECT, struct.pack("<3f", 0, 0, 0))
            g.start_time_trial(cls, track, mode=1)
            c = K.cars(g)[0]
            veh = g.u32(c + 0x44); fr = g.u32(veh + 0x30)
            rows, t_steer, last = [], None, None
            t0 = time.time()
            while time.time() - t0 < 30:
                rt = g.race_time()
                if rt == last:
                    continue
                last = rt
                vel = struct.unpack("<3f", g.read(c + P.CAR_VELOCITY, 12))
                v = math.hypot(vel[0], vel[2])
                fwd = struct.unpack("<3f", g.read(fr + 0x10, 12))      # the kart's long axis is x
                wa = f32(g, c + 0x1E4)
                wd = sum(struct.unpack("<i", g.read(veh + 0x34 + 0x84 * k + 0x18, 4))[0] != 0 for k in range(4))
                if t_steer is None and v >= v_target:
                    t_steer = rt
                thr = 1.0 if v < v_target else 0.0
                g.write(INJECT, struct.pack("<3f", 0.0 if t_steer is None else steer * side, 0.0, thr))
                if t_steer is not None:
                    rows.append((rt - t_steer, v, yaw(fwd), math.atan2(vel[0], vel[2]), wa, wd))
                    if rt - t_steer > hold:
                        break
            g.write(INJECT, struct.pack("<3f", 0, 0, 0))
            def unwrap(a):
                o, k = [a[0]], 0.0
                for x, y in zip(a, a[1:]):
                    d = y - x
                    k += -2 * math.pi if d > math.pi else 2 * math.pi if d < -math.pi else 0
                    o.append(y + k)
                return o
            ts = [r[0] for r in rows]; vs = [r[1] for r in rows]
            by = unwrap([r[2] for r in rows]); vy = unwrap([r[3] for r in rows])
            half = [i for i, t in enumerate(ts) if t >= hold / 2]
            i0, i1 = half[0], half[-1]
            dt = ts[i1] - ts[i0]
            rate_b = (by[i1] - by[i0]) / dt; rate_v = (vy[i1] - vy[i0]) / dt
            vm = sum(vs[i0:i1 + 1]) / (i1 - i0 + 1)
            radius = vm / abs(rate_v) if rate_v else float("inf")
            t63 = next((ts[i] for i in range(1, len(ts)) if abs((by[i] - by[i - 1]) / max(ts[i] - ts[i - 1], 1e-4)) >= 0.63 * abs(rate_b)), float("nan"))
            slip = (math.degrees(sum(by[i] - vy[i] for i in range(i0, i1 + 1)) / (i1 - i0 + 1)) + 180) % 360 - 180
            line = ("speed %4.0f size %3d class %d track %d: body turns %6.1f deg/s, path radius %6.2f (speed %.1f), "
                    "63 %% of the turn after %.2f s, slip %5.1f deg, steer %.2f" % (v_target, size, cls, track, math.degrees(abs(rate_b)), radius, vm, t63, slip, steer))
            trace = []
            for k in range(1, int(hold * 10) + 1):
                j = [i for i, t in enumerate(ts) if k * 0.1 - 0.1 <= t < k * 0.1]
                if len(j) > 1:
                    a, b = j[0], j[-1]
                    trace.append("%.0f/%.0f/%.0f/%d" % (math.degrees(abs(by[b] - by[a]) / (ts[b] - ts[a])), vs[b], abs(rows[b][4]), min(rows[i][5] for i in j)))
            line += "\n    per 0.1 s: turn deg/s / speed / wheel angle / fewest wheels down: " + " ".join(trace)
            print(line, flush=True); print(line, file=out, flush=True)
            g.page(0); time.sleep(1.5)
finally:
    g.kill(); T.restore()
