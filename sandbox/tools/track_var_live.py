"""Track variants (2.0) in the real game: a championship race on each variant, without keyboard, focus or mouse: does the track load, do the
computer karts get round, pictures.

usage: track_var_live.py <out dir> [--secs S] [--cls C] <level>:<variant>[:<shot seconds,..>] ...      six games at a time
variant: 0 original, 1 reversed, 2 mirrored, 3 both, 4..7 the height 50, 150, 200, 300 %, or the name of a file in data/tracks
(copied from sandbox/fixtures/tracks or the path given before "=": <path>=<name.txt>)
"""
import math
import os
import shutil
import struct
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
# the player's place at the start of each original track (the last of seven): a variant that starts there was not applied
STARTS = {1: (39, 4.4, 211), 2: (104, 5.6, 209), 3: (98, .9, -33), 4: (169, .2, -33), 5: (40, -1.7, 170), 6: (-212, 6.4, 145), 7: (-323, 61.0, 63), 8: (237, 4.6, 85)}
CAR_PROG = 0x220            # laps driven, as a number with a fraction


def game_pid(g):
    import ctypes
    return ctypes.windll.kernel32.GetProcessId(ctypes.c_void_p(g.h))


def one(out, secs, cls, spec):
    import classtest as C
    import kart_size_test as K
    import track_host
    P, G = C.P, C.G
    level, var, *rest = spec.split(":")
    level = int(level)
    shots = [float(x) for x in rest[0].split(",")] if rest else [0.5, secs / 2, secs]
    C.restore()
    g = G.Game(C.NEW_EXE)
    stem = os.path.join(out, "L%d_%s_" % (level, os.path.splitext(var.split("=")[-1])[0]))
    copied = None
    try:
        if var.isdigit():
            value = int(var)
        else:
            src, _, name = var.rpartition("=")
            folder = os.path.join(os.path.dirname(g.log), "data", "tracks")
            os.makedirs(folder, exist_ok=True)
            shutil.copy(src or os.path.join(TOOLS, "..", "fixtures", "tracks", name), os.path.join(folder, name))
            copied = os.path.join(folder, name)
            value = track_host.lib().h_hash(name.encode()) & 0xFFFFFFFF
        C.set_i32(g, C.UNLOCKED, 5)
        C.set_i32(g, 0x1C, 1)
        C.set_i32(g, 0x10, cls)
        g.write(g.gp + P.TOUR_STEP, struct.pack("<2i", P.TOUR_STEPS, P.TOUR_DONE_ALL))
        g.write(g.gp + P.TRACK_VAR_VALUES + 4 * (level - 1), struct.pack("<I", value))
        g.write(g.gp + P.TRACK_VAR_MARK, struct.pack("<I", P.TRACK_VAR_MAGIC))       # (without it the race sets all to the original)
        for k in range(4):
            C.set_i32(g, 0x28 + 4 * k, level - 1)
        C.set_i32(g, 0x24, 2)                                   # a championship of chosen tracks
        t0 = time.time()
        if os.environ.get("TRACK_HANG"):                        # where does it hang?
            import threading
            import game_stack

            def look():
                time.sleep(20)
                raw = []
                for (eip, st), r in zip(game_stack.sample(game_pid(g), pause=0.5, raw=raw), raw):
                    i = r.index(0x4D1757) if 0x4D1757 in r else None
                    print("at %08X  %s  %s" % (eip, " ".join("%X" % v for v in st), ["%X" % v for v in r[i:i + 40]] if i is not None else ""), flush=True)
                g.kill()
                os._exit(3)
            threading.Thread(target=look, daemon=True).start()
        g.start_time_trial(cls, level - 1, mode=1)
        load = time.time() - t0
        cars = K.cars(g)
        pos = lambda c: struct.unpack("<3f", g.read(c + 0x10, 12))
        prog = lambda c: struct.unpack("<f", g.read(c + CAR_PROG, 4))[0]
        start = {c: prog(c) for c in cars}
        if os.environ.get("TRACK_GRID"):
            tp = g.u32(g.u32(0x5E8520) + 0x1C) if hasattr(g, "u32") else struct.unpack("<I", g.read(struct.unpack("<I", g.read(0x5E8520, 4))[0] + 0x1C, 4))[0]
            for e in (0x2C, 0x30):                              # the edges of the road as the game has them
                sp = struct.unpack("<I", g.read(struct.unpack("<I", g.read(tp + e, 4))[0], 4))[0]
                n, kind = struct.unpack("<2I", g.read(sp + 8, 8))
                with open(stem + "edge%X.txt" % e, "w") as f:
                    f.write("%d %d\n" % (n, kind) + "".join("%.1f %.1f %.1f\n" % struct.unpack("<3f", g.read(sp + 0x38 + 12 * i, 12)) for i in range(n)))
            print("     grid " + " ".join("%.4f(%.0f %.1f %.0f)" % (start[c], *pos(c)) for c in cars), flush=True)
        first = [pos(c) for c in cars]
        last, far, back, r0 = {c: pos(c) for c in cars}, dict.fromkeys(cars, 0.0), dict.fromkeys(cars, 0), g.race_time()
        n, log = 0, []
        while True:
            t = g.race_time() - r0
            while n < len(shots) and t >= shots[n]:
                g.shot(stem + "%d.png" % n)
                n += 1
            if t >= secs:
                break
            time.sleep(0.05)
            for k, c in enumerate(cars):
                p = pos(c)
                if k and os.environ.get("TRACK_TRACE"):        # every kart's way: time, kart, progress, place, speed, steering, state of its driver
                    a = struct.unpack("<I", g.read(c + 0x1F4, 4))[0]
                    log.append("%.2f %d %.4f %.1f %.1f %.1f %.1f %.2f %d" % (t, k, prog(c), *p, math.hypot(*struct.unpack("<3f", g.read(c + 0x58, 12))),
                                                                          struct.unpack("<f", g.read(a + 0x1C, 4))[0], struct.unpack("<I", g.read(a + 0x9C, 4))[0]))
                d = math.dist(p, last[c])
                if d < 15:
                    far[c] += d
                else:
                    back[c] += 1
                last[c] = p
        if os.environ.get("TRACK_WHERE"):                       # where the karts are now; the player's kart there, for a picture
            spots = [(round(prog(c) - start[c], 3), [round(x, 1) for x in pos(c)], round(math.hypot(*struct.unpack("<3f", g.read(c + 0x58, 12))), 1)) for c in cars[1:]]
            print("     " + str(sorted(spots)), flush=True)
        if log:
            with open(stem + "trace.txt", "w") as f:
                f.write("\n".join(log))
        done = sorted((prog(c) - start[c] for c in cars[1:]), reverse=True)
        same = math.dist(first[0], STARTS[level]) < 1.2
        kept = struct.unpack("<I", g.read(g.gp + P.TRACK_VAR_VALUES + 4 * (level - 1), 4))[0] == value
        print(("OK " if kept and (value >= 4 or same == (not value)) else "FAIL (the variant is not there)") + " %s: load %.1f s, start at (%.0f %.1f %.0f); laps %s; driven %s; jumps back %s; rounds %s; height %.0f..%.0f; gravity %.0f %%" % (
            spec, load, *first[0], ["%.2f" % x for x in done], [round(far[c]) for c in cars[1:]], [back[c] for c in cars[1:]],
            [struct.unpack("<i", g.read(c + 0x264, 4))[0] for c in cars[1:]], min(q[1] for q in last.values()), max(q[1] for q in last.values()), C.world_gravity(g) / -19.62 * 100))
    finally:
        g.kill()
        if copied:
            os.remove(copied)
        C.restore()


def main():
    a = sys.argv[1:]
    out, secs, cls = a.pop(0), 30.0, 2
    while a and a[0].startswith("--"):
        k, v = a.pop(0), a.pop(0)
        if k == "--secs":
            secs = float(v)
        elif k == "--cls":
            cls = int(v)
    os.makedirs(out, exist_ok=True)
    if len(a) == 1:
        return one(out, secs, cls, a[0])
    run = lambda s: subprocess.run([sys.executable, os.path.abspath(__file__), out, "--secs", str(secs), "--cls", str(cls), s], capture_output=True, text=True, errors="replace")
    with ThreadPoolExecutor(6) as pool:
        for s, r in zip(a, pool.map(run, a)):
            line = [x for x in r.stdout.splitlines() if x.startswith(("OK ", "FAIL"))]
            for x in r.stdout.splitlines():
                if x.startswith("     "):
                    print(x)
            print(line[0] if line else "FAIL %s\n%s%s" % (s, r.stdout[-500:], r.stderr[-700:]), flush=True)


if __name__ == "__main__":
    main()
