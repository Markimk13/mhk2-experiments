"""Standing start of player 1 (driven by the computer) at several sizes: speed every 0.5 s for 8 s.
usage: size_start.py <build dir> <out dir> [sizes] [track] [--cls N]"""
import math, os, struct, subprocess, sys, time
TOOLS = os.environ["MHK2_TOOLS"]; sys.path.insert(0, TOOLS)
import classtest as C
import kart_size_test as K
G, T, P, f32, E = K.G, K.T, K.P, K.f32, K.E
args = [a for a in sys.argv[1:] if not a.startswith("--")]
cls = 4
if "--cls" in sys.argv:
    cls = int(sys.argv[sys.argv.index("--cls") + 1]); args.remove(str(cls))
build, outdir = args[0], args[1]
sizes = [int(x) for x in args[2].split(",")] if len(args) > 2 else [100, 50, 200]
track = int(args[3]) if len(args) > 3 else 3
os.makedirs(outdir, exist_ok=True)
os.environ["E2E_PLANNERS"] = "%X" % C.km_field("km_planners", os.path.join(build, "MHK2-XXL.exe"))
exe = os.path.join(T.GAME, "ks_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"], check=True, stdout=subprocess.DEVNULL)
T.restore()
g = G.Game(exe)
out = open(os.path.join(outdir, "start.txt"), "a")
try:
    for size in sizes:
        K.set_sizes(g, size)
        g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", 2)); g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
        for i in range(4): g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
        g.write(g.gp + 0x48, struct.pack("<i", 0))
        g.start_time_trial(cls, track, mode=1)
        E.take_over(g, 0)
        c = K.cars(g)[0]
        marks, nxt = [], 0.5
        n = up_min = 0; front_off = rear_off = 0; up_min = 1.0
        veh = g.u32(c + 0x44)
        while g.race_time() < 8.0:
            rt = g.race_time()
            if rt < 3.0:
                ct = [struct.unpack("<i", g.read(veh + 0x34 + 0x84 * k + 0x18, 4))[0] for k in range(4)]
                upy = f32(g, g.u32(veh + 0x30) + 0x24)
                n += 1; front_off += not (ct[0] or ct[1]); rear_off += not (ct[2] or ct[3]); up_min = min(up_min, upy)
            if rt >= nxt:
                v = struct.unpack("<3f", g.read(c + P.CAR_VELOCITY, 12))
                marks.append("%.1f" % math.sqrt(sum(x * x for x in v)))
                nxt += 0.5
            time.sleep(0.01)
        line = "size %d class %d track %d: speed every 0.5 s: %s | first 3 s: front wheels off %.0f %%, rear off %.0f %%, up.y min %.3f" % (
            size, cls, track, " ".join(marks), 100.0 * front_off / max(n, 1), 100.0 * rear_off / max(n, 1), up_min)
        print(line, flush=True); print(line, file=out, flush=True)
        g.page(0); time.sleep(1.5)
finally:
    g.kill(); T.restore()
