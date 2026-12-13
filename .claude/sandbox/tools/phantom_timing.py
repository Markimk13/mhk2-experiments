"""Is the phantom kart in step with the run it was recorded from? (sandbox only; no keys, no focus)

usage:
  phantom_timing.py record <exe> <out dir> [--cls 2] [--track 4] [--phys on|off]
      A time trial with the game's computer driver at the wheel of player 1 (a build
      with more karts needs E2E_PLANNERS, the address the patcher prints, as for e2e_race.py). Logs player 1
      every frame (race time, recorder clocks, position) into rec.csv, waits for the finish,
      keeps the game's new-phantom.mhk2 as run.mhk2 and the official time (gp+74h) in rec.json.
  phantom_timing.py play <exe> <out dir> <phantom.mhk2> [--cls 2] [--track 4] [--phys on|off]
      Installs the file as the track's phantom (phantom-<cls+1>-<track+1>.mhk2), starts the same
      time trial with player 1 parked and logs the phantom kart every frame into play.csv until
      its recording has played to the end (race time 2 s past the last frame's clock).
  phantom_timing.py analyze <record dir> <play dir>
      Per frame of the play run: where along the recorded path the phantom stands, as the race
      time at which player 1 of the record run stood there. lag = play time - record time
      (positive: the phantom is behind its run). Prints the lag along the race and when the
      phantom passes the run's finish point, against the run's finish and the official time.
  phantom_timing.py samples <phantom.mhk2> [--play <play dir>]
      Without a record run (the game's original phantoms): the file's sample clock, and with
      --play the phantom kart's position against the file's own samples at the replay clock:
      against the stock spline (frames i-2..i+1) and the centred one (i-1..i+2), and the lag
      against the path through the samples.

The exe is a test build in the game folder this process claims (fps200.exe: 200 FPS;
c5_new60.exe: 60 FPS; or any prep_class5 / prep_fps build), or an absolute path. --phys writes
the switch 60-FPS-Fahrphysik into GameParameters before the start ("60F" on, "OFF" off).

Addresses (MHK2-XXL.exe V1.0): recorder objects by name through fn 0x43B980 ("phantom record"
0x595DCC, "phantom replay" 0x595DE4); an object's clock is the float at +0 (advanced by fn
0x43B3D0 in the race update, reset at the race start). The phantom car is the car with byte
+2ACh = 1. Position = car+10h. Phantom file: frames of 22 bytes from 0x80 (clock, x, y, z,
three angles as words); the data size is the dword at 0x7C.
"""
import argparse
import bisect
import csv
import json
import math
import os
import shutil
import statistics
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = HERE if os.path.exists(os.path.join(HERE, "ghostlib.py")) else os.environ["MHK2_TOOLS"]
sys.path.insert(0, TOOLS)

GET_REC = 0x43B980
NAME_RECORD, NAME_REPLAY = 0x595DCC, 0x595DE4
CARS = 0x5E8520
FRAME = 22                    # clock (float), x, y, z (floats), three angles (words)
DATA = 0x80                   # first frame: 0x6C header + 20 bytes chunk header (1, 3, "car", 22, size)


# -- phantom files -------------------------------------------------------------------------
def frames(path):
    """[(clock, x, y, z)] of the file's "car" chunk, and the header's total time."""
    d = open(path, "rb").read()
    size = struct.unpack_from("<I", d, 0x7C)[0]
    out = [struct.unpack_from("<4f", d, o) for o in range(DATA, DATA + size, FRAME)]
    return out, struct.unpack_from("<f", d, 0x58)[0]


def catmull(t, a, b, c, d):
    """fn 0x492010: Catmull-Rom through a, b, c, d; t = 0 gives b, t = 1 gives c."""
    return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t)


def replay_pos(fr, clock, first=-1):
    """The position the replay draws at this clock: frame i = the last with time <= clock,
    t = (clock - t_i) / (t_(i+1) - t_i), a spline through frames i+first .. i+first+3, indices
    clamped to the recording. The stock game uses first = -2, the fix -1."""
    ts = [f[0] for f in fr]
    i = max(0, bisect.bisect_right(ts, clock) - 1)
    n = len(fr)
    j = min(i + 1, n - 1)
    dt = fr[j][0] - fr[i][0]
    t = (clock - fr[i][0]) / dt if dt > 0 else 0.0
    pts = [fr[min(max(i + k, 0), n - 1)] for k in range(first, first + 4)]
    return tuple(catmull(t, *(p[c] for p in pts)) for c in (1, 2, 3))


# -- the game ------------------------------------------------------------------------------
def i32(g, a):
    return struct.unpack("<i", g.read(a, 4))[0]


def f32(g, a):
    return struct.unpack("<f", g.read(a, 4))[0]


def cars(g):
    cm = g.u32(CARS)
    b, e = g.u32(cm + 0x10), g.u32(cm + 0x14)
    return [g.u32(a) for a in range(b, e, 4)]


def setup(a):
    import ghostlib as G
    import ghosttest as T
    T.restore()
    exe = a.exe if os.path.isabs(a.exe) else os.path.join(T.GAME, a.exe)
    return G, T, exe


def start(g, a):
    """Start the time trial; returns the recorder objects (record, replay)."""
    g.write(g.gp + 0x4D, b"60F" if a.phys == "on" else b"OFF")
    g.start_time_trial(a.cls, a.track, 0)
    return g.r.call(GET_REC, args=(NAME_RECORD,)), g.r.call(GET_REC, args=(NAME_REPLAY,))


def poll(g, fn, until, limit):
    """fn(race time) once per new game frame (the race time changed) until until(row), limit s,
    or 3 s without a new frame (the race clock stops at the finish)."""
    cm = g.u32(CARS)
    last = None
    rows = []
    t0 = shown = seen = time.time()
    while time.time() - t0 < limit and time.time() - seen < 3.0:
        if time.time() - shown > 15:
            shown = time.time()
            print("  %.0f s: %s" % (shown - t0, rows[-1] if rows else None), flush=True)
        rt = f32(g, cm + 0x20)
        if rt != last:
            last, seen = rt, time.time()
            row = fn(rt)
            rows.append(row)
            if until(row):
                break
        else:
            time.sleep(0)
    return rows


def cmd_record(a):
    G, T, exe = setup(a)
    import e2e_race as E
    os.makedirs(a.out, exist_ok=True)
    g = G.Game(exe)
    try:
        rec, rep = start(g, a)
        if not E.take_over(g, 0):
            raise SystemExit("the computer did not take over player 1 (E2E_PLANNERS?)")
        car = cars(g)[0]

        def row(rt):
            p = struct.unpack("<3f", g.read(car + 0x10, 12))
            return (rt, f32(g, rec), f32(g, rep), *p, i32(g, car + 0x264), i32(g, car + 0x2D0))

        rows = poll(g, row, lambda r: r[6] >= 3, 600)
        time.sleep(1.5)
        official = f32(g, g.gp + 0x74)
        shutil.copyfile(os.path.join(T.PH, "new-phantom.mhk2"), os.path.join(a.out, "run.mhk2"))
    finally:
        g.kill()
    with open(os.path.join(a.out, "rec.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t", "clock_rec", "clock_rep", "x", "y", "z", "laps", "state"])
        w.writerows(rows)
    fr, total = frames(os.path.join(a.out, "run.mhk2"))
    info = {"exe": os.path.basename(exe), "cls": a.cls, "track": a.track, "phys": a.phys, "official": official,
            "header_total": total, "frames": len(fr), "first_clock": fr[0][0], "last_clock": fr[-1][0]}
    json.dump(info, open(os.path.join(a.out, "rec.json"), "w"), indent=1)
    print(json.dumps(info))


def cmd_play(a):
    G, T, exe = setup(a)
    os.makedirs(a.out, exist_ok=True)
    shutil.copyfile(a.file, os.path.join(T.PH, "phantom-%d-%02d.mhk2" % (a.cls + 1, a.track + 1)))
    fr, total = frames(a.file)
    end_clock = fr[-1][0]
    g = G.Game(exe)
    try:
        rec, rep = start(g, a)
        ph = [c for c in cars(g) if g.read(c + 0x2AC, 1) != b"\0"]
        if not ph:
            raise SystemExit("no phantom kart in this race")
        car = ph[0]

        def row(rt):
            p = struct.unpack("<3f", g.read(car + 0x10, 12))
            return (rt, f32(g, rec), f32(g, rep), *p)

        rows = poll(g, row, lambda r: r[0] > end_clock + 2.0, end_clock + 60)
    finally:
        g.kill()
    with open(os.path.join(a.out, "play.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t", "clock_rec", "clock_rep", "x", "y", "z"])
        w.writerows(rows)
    shutil.copyfile(a.file, os.path.join(a.out, "phantom.mhk2"))
    info = {"exe": os.path.basename(exe), "cls": a.cls, "track": a.track, "phys": a.phys, "rows": len(rows),
            "file": os.path.basename(a.file), "header_total": total}
    json.dump(info, open(os.path.join(a.out, "play.json"), "w"), indent=1)
    print(json.dumps(info))


# -- analysis ------------------------------------------------------------------------------
def load(path):
    with open(path, newline="") as f:
        return [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]


def nearest_on(points, p, lo, hi):
    """(time, distance) of the point nearest to p on the polyline points[lo..hi] of (t, x, y, z)."""
    best = (None, 1e9)
    for i in range(max(lo, 0), min(hi, len(points) - 1)):
        A, B = points[i], points[i + 1]
        dv = [B[m] - A[m] for m in (1, 2, 3)]
        l2 = sum(x * x for x in dv)
        u = 0.0 if l2 == 0 else max(0.0, min(1.0, sum((p[m - 1] - A[m]) * dv[m - 1] for m in (1, 2, 3)) / l2))
        d = math.dist(p, [A[m] + u * dv[m - 1] for m in (1, 2, 3)])
        if d < best[1]:
            best = (A[0] + u * (B[0] - A[0]), d)
    return best


def speed(rows, i):
    j, k = min(i + 1, len(rows) - 1), max(i - 1, 0)
    dt = rows[j]["t"] - rows[k]["t"]
    if dt <= 0:
        return 0.0
    return math.dist((rows[j]["x"], rows[j]["y"], rows[j]["z"]), (rows[k]["x"], rows[k]["y"], rows[k]["z"])) / dt


def summary(vals):
    if not vals:
        return "n/a"
    vals = sorted(vals)
    q = lambda f: vals[min(len(vals) - 1, int(f * len(vals)))]
    return "median %+.4f s (10 %% %+.4f, 90 %% %+.4f, n %d)" % (statistics.median(vals), q(0.1), q(0.9), len(vals))


def cmd_analyze(a):
    allrec = load(os.path.join(a.record, "rec.csv"))
    info = json.load(open(os.path.join(a.record, "rec.json")))
    play = load(os.path.join(a.play, "play.csv"))
    rec = [r for r in allrec if r["t"] > 0]
    pts = [(r["t"], r["x"], r["y"], r["z"]) for r in rec]
    ts = [r["t"] for r in rec]
    fin = next((r for r in rec if r["laps"] >= 3), rec[-1])
    T = info["official"]
    lags, per, last = [], {}, []
    for i, r in enumerate(play):
        if r["t"] < 0.5 or r["t"] > fin["t"] + 0.3 or speed(play, i) < 5:
            continue
        lo = bisect.bisect_left(ts, r["t"] - 3.0) - 1
        hi = bisect.bisect_right(ts, r["t"] + 3.0) + 1
        tr, d = nearest_on(pts, (r["x"], r["y"], r["z"]), lo, hi)
        if tr is None or d > 2.0:
            continue
        if r["t"] > fin["t"] - 0.6:
            if tr < fin["t"] + 0.001:            # up to the run's finish point
                last.append(r["t"] - tr)
            continue
        lags.append(r["t"] - tr)
        per.setdefault(int(r["t"] // 30), []).append(r["t"] - tr)
    print("record %s (%s, phys %s): official %.3f s, finish frame at race time %.4f, %d recorder frames, clock %.4f..%.4f"
          % (a.record, info["exe"], info["phys"], T, fin["t"], info["frames"], info["first_clock"], info["last_clock"]))
    pinfo = json.load(open(os.path.join(a.play, "play.json")))
    print("play %s (%s, phys %s)" % (a.play, pinfo["exe"], pinfo["phys"]))
    clk = [r["clock_rec"] - r["t"] for r in allrec if r["state"] == 2 and r["t"] > 0.5]
    print("  record run: record clock - race time %s" % summary(clk))
    print("  play run:   replay clock - race time %s" % summary([r["clock_rep"] - r["t"] for r in play if r["t"] > 0.5]))
    print("lag of the phantom along the race: %s" % summary(lags))
    print("  the last 0.6 s up to the run's finish point: %s" % summary(last))
    for k in sorted(per):
        print("  %3d..%3d s: %s" % (k * 30, k * 30 + 30, summary(per[k])))
    # the finish: the record run's position in its finish frame; when does the phantom pass it?
    fp = (fin["x"], fin["y"], fin["z"])
    ppts = [(r["t"], r["x"], r["y"], r["z"]) for r in play]
    pts_t = [r["t"] for r in play]
    lo = bisect.bisect_left(pts_t, fin["t"] - 3.0)
    hi = bisect.bisect_right(pts_t, fin["t"] + 3.0)
    cross, d = nearest_on(ppts, fp, lo, hi)
    if cross is not None:
        print("finish: the run reached its finish point at race time %.4f (official %.3f); the phantom passes it "
              "at %.4f: %+.4f s against the run, %+.4f against the official time (%.2f units off)"
              % (fin["t"], T, cross, cross - fin["t"], cross - T, d))
    print("RESULT lag_median %.4f finish_vs_run %s finish_vs_official %s"
          % (statistics.median(lags) if lags else float("nan"),
             "%.4f" % (cross - fin["t"]) if cross is not None else "n/a",
             "%.4f" % (cross - T) if cross is not None else "n/a"))


def cmd_samples(a):
    fr, total = frames(a.file)
    ts = [f[0] for f in fr]
    d = [b - x for x, b in zip(ts, ts[1:])]
    print("%s: %d frames, clock %.4f..%.4f, total %.3f, interval mean %.5f min %.5f max %.5f"
          % (a.file, len(fr), ts[0], ts[-1], total, statistics.mean(d), min(d), max(d)))
    if not a.play:
        return
    play = load(os.path.join(a.play, "play.csv"))
    use = [(i, r) for i, r in enumerate(play) if 0.5 < r["clock_rep"] < ts[-1] - 0.3 and speed(play, i) >= 5]
    for first, name in ((-2, "stock spline (frames i-2..i+1)"), (-1, "centred spline (frames i-1..i+2)")):
        dists = sorted(math.dist((r["x"], r["y"], r["z"]), replay_pos(fr, r["clock_rep"], first)) for _, r in use)
        print("  position against the %s at the replay clock: median %.3f units, 90 %% %.3f"
              % (name, statistics.median(dists), dists[int(0.9 * len(dists))]))
    lags = []
    for _, r in use:
        c = r["clock_rep"]
        j = bisect.bisect_right(ts, c)
        tr, dd = nearest_on(fr, (r["x"], r["y"], r["z"]), j - 8, j + 8)
        if tr is not None and dd < 2.0:
            lags.append(c - tr)
    print("  lag against the sampled path (replay clock - its clock at the nearest point): %s" % summary(lags))
    print("RESULT samples_lag %.4f" % statistics.median(lags))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("record", "play"):
        p = sub.add_parser(name)
        p.add_argument("exe")
        p.add_argument("out")
        if name == "play":
            p.add_argument("file")
        p.add_argument("--cls", type=int, default=2)
        p.add_argument("--track", type=int, default=4)
        p.add_argument("--phys", choices=("on", "off"), default="on")
    p = sub.add_parser("analyze")
    p.add_argument("record")
    p.add_argument("play")
    p = sub.add_parser("samples")
    p.add_argument("file")
    p.add_argument("--play")
    a = ap.parse_args()
    {"record": cmd_record, "play": cmd_play, "analyze": cmd_analyze, "samples": cmd_samples}[a.cmd](a)


if __name__ == "__main__":
    main()
