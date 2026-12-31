"""Standing starts of challenges, driven by the learned computer driver with the Turbodose (sandbox; no keyboard, focus or mouse).

usage: short_runs.py <build dir> <out file.jsonl> <job> [<job> ...] [--stop-file F]
job: preset:track:start[/start..][:metres[:driver.can[/driver.can..]]]   driver 0..6, can = the second of the Turbodose (-: none).   preset = its number (Mix: not here), start = k of 400.
One driver per job: a restart keeps the driver. The stretch is set too long to finish: one run gives the time at every
distance. One line per run, written at once: {"preset","track","k","can","at":[[metres, seconds], ...], "top", "why"}. Runs that are in
the file already are skipped, so a run can go on after a stop."""
import json, os, struct, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import challenge_flow as F, challenge_presets as X, challenge_tabs as TB, challenge_times as M, classtest as C
import e2e_race as E, gametexts, geo_params as GEO, ghostlib as G, ghosttest as T, harness as H
P, f32, i32 = F.P, F.f32, F.i32
MARKS = [100, 150] + list(range(200, 1700, 50))


def opt(a, n, d):
    if n in a:
        i = a.index(n); v = a[i + 1]; del a[i:i + 2]; return v
    return d


def seed_of(track):
    return 341720 % 100000 + (track + 1) * 100000


def full(g):
    """No throttle limit for the computer's driver, the learned way of driving."""
    g.write(g.gp + 0x2E6C, struct.pack("<2i", 100, 6)); g.write(g.gp + 0x2D94, b"NEWG"); g.write(g.gp + 0x2D98, b"STDG")
    GEO.apply(g.write, g.read, C.MOUSE_EXE, [1] * 6, {"on": 1})
    g.write(g.gp + 0x4D, b"60F")


def drive(g, track, can, metres):
    X.go(g)
    full(g)
    slot = int(os.environ["E2E_PLANNERS"], 16)
    g.write(slot, bytes(4))
    E.take_over(g, 0)
    car, path, cm = g.car(), P.CH_PATHS[track], g.u32(0x5E8520)
    ctl, at, n, last, best, top, t_best, fired = g.u32(car + 0x1F4), [], 0, -1.0, 0.0, 0.0, 0.0, None
    marks = [m for m in MARKS if m <= metres]
    pt, pm = 0.0, 0.0
    if can is None:
        g.write(P.CH_CAN, struct.pack("<I", 1)); g.write(car + 0x270, struct.pack("<i", -1))
    while True:
        t = f32(g, cm + 0x20)
        if t == last:
            if fired is None and can is not None and t >= can:
                g.write(ctl + 0x22, b"\1")
            else:
                time.sleep(0.001)
            continue
        last = t
        m = f32(g, P.CH_DONE) * path
        if fired is None and can is not None and t >= can:
            g.write(ctl + 0x22, b"\1")
        if fired is None and i32(g, car + 0x274) == 7:
            fired = round(t, 3)
        while n < len(marks) and m >= marks[n]:
            at.append([marks[n], round(pt + (t - pt) * (marks[n] - pm) / max(m - pm, 1e-6), 3)]); n += 1
        v = struct.unpack("<3f", g.read(car + 0x2B4, 12)); top = max(top, (v[0] ** 2 + v[2] ** 2) ** 0.5)
        if m > best + 0.5:
            best, t_best = m, t
        pt, pm = t, m
        why = "end" if n == len(marks) else "stuck" if t > t_best + 6 else "slow" if t > 60 else None
        if why:
            return {"at": at, "top": round(top, 1), "why": why, "fired": fired, "char": i32(g, car + 0x330)}


def main():
    a = sys.argv[1:]
    metres, stop = float(opt(a, "--metres", 1050)), opt(a, "--stop-file", None)
    build, out, jobs = a[0], a[1], a[2:]
    done = set()
    if os.path.exists(out):
        done = {(r["preset"], r["track"], r["k"], r["char"], r["can"]) for r in map(json.loads, open(out))}
    os.environ["E2E_PLANNERS"] = [l for l in open(os.path.join(build, "build.log")) if "E2E_PLANNERS" in l][0].split()[2]
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(C.__file__)), "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"),
                    C.MOUSE_EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    kept, g = gametexts.install(build, T.GAME), None
    M.OUT = T.GAME
    try:
        for job in jobs:
            preset, track, ks, far, tries = (job.split(":") + [None, None])[:5] if job.count(":") < 4 else job.split(":")
            far = float(far or metres)
            preset, track = int(preset), int(track)
            how = [x.split(".", 1) for x in (tries or "0.0.6").split("/")]
            todo = [(int(k), int(c), None if s == "-" else float(s)) for k in ks.split("/") for c, s in how]
            todo = [x for x in todo if (preset, track, x[0], x[1], x[2]) not in done]
            if not todo:
                continue
            if stop and os.path.exists(stop):
                break
            try:
                if g is None:
                    T.restore(tour=True)
                    g = G.Game(C.MOUSE_EXE)
                    g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
                F.put_pick(g, preset, todo[0][1])
                TB.to_tab(g, P.CH_TAB_RANDOM)
                X.seed_page(g, seed_of(track))
                F.put_pick(g, preset, todo[0][1])
                X.seed_page(g, seed_of(track) + 1)
                assert i32(g, g.gp + 0x20) == track and i32(g, P.CH_PRESET) == preset, (i32(g, g.gp + 0x20), i32(g, P.CH_PRESET))
                n0 = g.init_count()
                g.write(P.CH_START, struct.pack("<f", todo[0][0] / 400)); g.write(P.CH_LEN, struct.pack("<f", 0.95))
                F.press(g, TB.first(g) + TB.NEXT, wait=0.2)
                t0 = time.time()
                while g.init_count() == n0:
                    assert time.time() - t0 < 90, "no load"
                    time.sleep(0.2)
                for n, (k, char, can) in enumerate(todo):
                    if n:
                        g.write(P.CH_START, struct.pack("<f", k / 400)); g.write(P.CH_LEN, struct.pack("<f", 0.95))
                        g.write(g.gp + 0x58, struct.pack("<I", char))
                        M.again(g, lambda: M.restart(g))
                    r = dict(preset=preset, track=track, k=k, can=can, **drive(g, track, can, far))
                    with open(out, "a") as f:
                        f.write(json.dumps(r) + "\n")
                    print(preset, track, k, r["char"], can, r["why"], r["fired"], r["top"], r["at"][::4], flush=True)
                g.write(P.CH_LEN, struct.pack("<f", 0.001))          # through at once: back to the page with the same game, which keeps its place among the games
                assert F.finish_state(g)[0], "no finish"
                g.select(0); time.sleep(0.8); F.leave(g); time.sleep(0.5)
            except (Exception, SystemExit) as e:
                print("ERROR", job, repr(e), flush=True)
                if g is not None:
                    g.kill(); g = None; time.sleep(1.0)
    finally:
        if g is not None:
            g.kill()
        gametexts.restore(kept)
        T.restore()


if __name__ == "__main__":
    main()
