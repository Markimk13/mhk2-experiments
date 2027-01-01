"""Does a build drive like the reference? Physics of two builds compared place by place (sandbox; no keys, focus or mouse).

usage (from the repository):
  py sandbox/tools/phys_check.py plan <short|places|long> <plan.json> --new <build dir> --old <build dir> --orig <build dir>
  py sandbox/tools/phys_check.py run <plan.json> <out dir> [--lanes game20,game21] [--until HH:MM]
  py sandbox/tools/phys_check.py report <out dir> [--pairs new@200:v18@200,...] [--all]
  py sandbox/tools/phys_check.py drives <out dir>        the placed drives: same start, same keys
  py sandbox/tools/phys_check.py clusters <out dir> [--name new] [--top 6]     where karts crash, fall and are set back
"""
import argparse
import gzip
import json
import math
import os
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
STATES = os.path.join(os.path.dirname(TOOLS), "fixtures", "phys")
KNOWN = {6: [0, 120, 240, 361, 482, 603, 723], 1: [0, 120, 240, 360, 480]}   # start states of STATES by track: places where builds 1.11 to 1.14-pre464 lost speed in jerks (Formel1, the points
#                                    of the removed side faces), and quiet ones beside them; first step of each
LANDING = (2, list(range(0, 20, 2)), 8)         # track, start steps and rounds of Insel's landing (39, -246), harder in builds 32e61b9 to 1.14-pre489 (#32).
#                                    One drive there loses 0 to 96 km/h in every build, so only the mean of all of them counts.
LAP = (56, 61, 75, 93, 42, 66, 71, 61)          # seconds of a lap in 150 cc (the game's phantoms)
TUNES = {"250cc": (155, 200, 100, 100, 100, 100, 100, 100), "300cc": (215, 275, 125, 100, 100, 100, 100, 100),
         "Formel1": (360, 300, 200, 100, 400, 200, 350, 100), "Rakete": (345, 325, 250, 100, 400, 200, 250, 100),
         "Federleicht": (290, 325, 175, 25, 100, 100, 175, 150), "Schwergewicht": (155, 250, 100, 250, 250, 100, 200, 100),
         "Glatteis": (155, 200, 50, 100, 75, 125, 75, 100), "Mondfahrt": (155, 200, 100, 100, 100, 100, 100, 25),
         "Schnecke": (50, 100, 100, 100, 100, 100, 100, 100), "MaxEnergie": (400, 1000, 400, 400, 400, 200, 800, 100)}


def job(build, name, setup, fps, track, rep=0, **more):
    cls = setup if isinstance(setup, int) else 5
    label = ("%dcc" % (50 * (cls + 1))) if cls < 5 else setup
    j = {"id": "%s_t%d_%s_f%d%s%s" % (name, track + 1, label, fps or 200, more.pop("tag", ""), "_r%d" % rep if rep else ""), "kind": "race",
         "build": build, "name": name, "setup": label, "fps": fps, "cls": cls, "track": track,
         "secs": round(LAP[track] * (1.4 if cls < 3 or setup == "Schnecke" else 1.15)), "char": track % 7, **more}
    if cls == 5:
        j["tune"] = list(TUNES[setup])
    return j


def plan_long(new, old, orig):
    out, T = [], range(8)

    def pair(refs, setup, tracks, rep=0):
        """Both builds of two tracks after each other, so that they run under the same conditions."""
        for k in range(0, len(tracks), 2):
            for name, build, fps in refs:
                out.extend(job(build, name, setup, fps, t, rep) for t in tracks[k:k + 2])

    stock = (("orig", orig, 60), ("new", new, 60), ("new", new, 0))
    fast = (("v18", old, 0), ("new", new, 0))
    sixty = (("v18", old, 60), ("new", new, 60))
    for s in ("300cc", "250cc"):
        pair(fast, s, T)
    pair(stock, 2, T)
    for s in ("Federleicht", "Formel1", "MaxEnergie"):
        pair(fast, s, T)
    for s in (25, 50, 100, 200, 400):
        out.extend(job(new, "new", "300cc", 0, t, size=s, improved=3, routes=True, tag="_s%d" % s) for t in (T if s == 100 else (2, 5, 6)))
    for s in ("Rakete", "Schwergewicht", "Glatteis", "Mondfahrt"):
        pair(fast, s, T)
    pair(stock, 0, T)
    pair(sixty, "300cc", T)
    pair(sixty, "Federleicht", T)
    pair(stock, 1, (1, 2, 5, 6))
    pair(fast, 3, T)
    pair(fast, "Schnecke", (0, 2, 4, 6))
    for s in ("300cc", "250cc", 2):
        pair(stock if s == 2 else fast, s, T, 1)
    return out


def plan_places(new, old, orig, tracks=range(8), setups=("250cc", "Formel1", 2)):
    """Placed drives: both builds from the same places of a race with the same keys, and once more 1 cm beside them.
    The recorded race comes first when it is not there yet (its id is the one of the long plan)."""
    out = []
    for setup in setups:
        fps, refs = (60, (("orig", orig), ("new", new))) if setup == 2 else (0, (("v18", old), ("new", new)))
        for t in tracks:
            src = job(new, "new", setup, fps, t)
            out.append(src)
            for name, build in refs:
                j = dict(src, build=build, name=name, kind="places", states=src["id"], every=10.0, hold=0.5, reps=2, nudge=0.01, limit=200)
                j["id"] = "p%s_on_%s" % (name, src["id"])
                out.append(j)
    return out


def plan_short(new, old, orig):
    """Races of a minute: the seams of Sumpf, Insel's bridges, Burg's climb and bends, with the fast sets and 150 cc;
    then placed drives of a minute (see `drives`)."""
    out = []
    for setup, tracks in (("300cc", (1, 2, 6, 7)), ("Federleicht", (6,)), ("Formel1", (2,)), (2, (7,))):
        for t in tracks:
            for name, build in (("old", old), ("new", new)):
                out.append(dict(job(build, name, setup, 0, t), secs=62))
    for name, build in (("orig", orig), ("new", new)):
        out.append(dict(job(build, name, 2, 60, 2), secs=62))
    for t, at in KNOWN.items():                                            # the regression of 2026-12-31: always the same starts
        for name, build in (("old", old), ("new", new)):
            out.append(dict(job(build, name, "Formel1", 0, t), kind="places", states=os.path.join(STATES, "t%d_Formel1" % (t + 1)), at=at,
                            hold=0.5, reps=2, nudge=0.01, limit=90, id="p%s_on_known_t%d" % (name, t + 1)))
    t, at, reps = LANDING
    for name, build in (("old", old), ("new", new)):
        out.append(dict(job(build, name, "Formel1", 0, t), kind="places", states=os.path.join(STATES, "t%d_Formel1" % (t + 1)), at=at,
                        hold=0.5, reps=reps, nudge=0.01, limit=200, pooled=True, id="p%s_on_landing_t%d" % (name, t + 1)))
    for setup, t in (("300cc", 1), ("Formel1", 2)):        # the sharpest part: same start, same keys
        src = job(new, "new", setup, 0, t)
        for name, build in (("old", old), ("new", new)):
            out.append(dict(src, build=build, name=name, kind="places", states=src["id"], every=20.0, hold=0.5, reps=2, nudge=0.01, limit=70,
                            id="p%s_on_%s" % (name, src["id"])))
    missing = {j["states"] for j in out if j["kind"] == "places" and not os.path.isabs(j["states"])} - {j["id"] for j in out}
    assert not missing, "drives without their race: %s" % missing
    return out


PAIRS = "new@200:old@200,new@200:v18@200,new@60:v18@60,new@60:orig@60,new@200:orig@60,new@200:new@60"
TRACKS = ("Moorhuhn X", "Winter", "Insel", "Ägypten", "Fabrik", "Bergwerk", "Burg", "Sumpf")


def report(a):
    """Events and speeds of the pairs of variants, per setup and place."""
    import phys_eval as E
    import phys_race as R
    from concurrent.futures import ProcessPoolExecutor
    lens = [len(R.line_of(t)) for t in range(8)]
    jobs = [j for j in json.load(open(os.path.join(a.out, "plan.json"))) if j["kind"] == "race" and "name" in j and j["name"] != "x"
            and os.path.exists(os.path.join(a.out, j["id"] + ".json"))]
    with ProcessPoolExecutor(8) as ex:
        sums = list(ex.map(E.cached, [a.out] * len(jobs), [j["id"] for j in jobs], [lens[j["track"]] for j in jobs]))
    var = {}
    for j, s in zip(jobs, sums):
        var.setdefault(("%s@%d%s" % (j["name"], j["fps"] or 200, "s%d" % j["size"] if "size" in j else ""), j["setup"], j["track"]), []).append(s)
    runs = {k: E.Runs(v, lens[k[2]]) for k, v in var.items()}
    print("events per 10,000 units of way, all tracks")
    print("%-14s %-10s %5s %8s " % ("setup", "build", "races", "way") + " ".join("%6s" % k for k in E.EVENTS))
    for setup, v in sorted({(k[1], k[0]) for k in runs}):
        q = [runs[k] for k in runs if k[0] == v and k[1] == setup]
        way = sum(r.way for r in q)
        print("%-14s %-10s %5d %8.0f " % (setup, v, sum(len(r.sums) for r in q), way) + " ".join(
            "%6.2f" % (1e4 * sum(r.rate((e,))[0] for r in q) / way) for e in E.EVENTS))
    for pair in a.pairs.split(","):
        x, y = pair.split(":")
        keys = sorted({k[1:] for k in runs if k[0] == x} & {k[1:] for k in runs if k[0] == y})
        if not keys:
            continue
        print("\n== %s against %s: jolts (loss, turn, kick, tilt) per 10,000 units, way-weighted speed difference" % (x, y))
        for setup in sorted({k[0] for k in keys}):
            cells = []
            for t in [k[1] for k in keys if k[0] == setup]:
                p, q = runs[x, setup, t], runs[y, setup, t]
                d = [E.speed_z(p.speed(c), q.speed(c))[1] for c in range(0, p.n, E.SPAN)]
                cells.append("%d: %.1f/%.1f %+.1f" % (t + 1, p.rate(E.BUMPS)[1], q.rate(E.BUMPS)[1], 3.6 * E.median(d)))
            print("  %-14s %s" % (setup, " | ".join(cells)))
        for t in range(8):
            ks = [k for k in keys if k[1] == t]
            if not ks:
                continue
            n = runs[(x, *ks[0])].n
            found, slow = [], []
            for c in range(n):
                tabs = [runs[(x, *k)].at(c, E.BUMPS) + runs[(y, *k)].at(c, E.BUMPS) for k in ks]
                z = E.cmh(tabs)
                if abs(z) >= a.z:
                    tot = [sum(q) for q in zip(*tabs)]
                    found.append((z, c, "jolts %d/%d against %d/%d" % tuple(tot)))
                sp = [E.speed_z(runs[(x, *k)].speed(c), runs[(y, *k)].speed(c)) for k in ks]
                sp = [q for q in sp if q[0]]
                if sp:
                    zs = sum(q[0] for q in sp) / len(sp) ** 0.5
                    if abs(zs) >= a.z:
                        slow.append((zs, c, "%+.1f km/h (median of the setups)" % (3.6 * E.median([q[1] for q in sp]))))
            found, slow = E.apart(found, n), E.apart(slow, n)
            print("  %s: %d places, jolts more often at %d, less often at %d; slower at %d, faster at %d" % (
                TRACKS[t], n, sum(f[0] > 0 for f in found), sum(f[0] < 0 for f in found), sum(f[0] < 0 for f in slow), sum(f[0] > 0 for f in slow)))
            bad = [f for f in found if f[0] > 0 or a.all] + [f for f in slow if f[0] < 0 or a.all]
            for z, c, text in sorted(bad, key=lambda f: -abs(f[0]))[:a.top]:
                print("      lap %.3f..%.3f  z %+.1f  %s" % (c / n, (c + E.SPAN) / n, z, text))


def ends(drive):
    """What a placed drive came to: (speed at the end in km/h, its direction, the largest vertical speed, (x, z))."""
    rows = drive["rows"]
    e = rows[-1]
    return 3.6 * math.hypot(e[4], e[6]), math.degrees(math.atan2(e[6], e[4])), max(r[5] for r in rows), (e[1], e[3])


def harder(new, old, least=10.0, z=2.5):
    """The losses of many drives from one place (km/h): (difference of the means, its z, whether the new build is worse)."""
    mean = lambda v: sum(v) / len(v)
    var = lambda v: sum((x - mean(v)) ** 2 for x in v) / (len(v) - 1)
    d = mean(new) - mean(old)
    s = d / max(math.sqrt(var(new) / len(new) + var(old) / len(old)), 1e-6)
    return d, s, d > least and s > z


def drives(a):
    """The placed drives of the new build against the reference's, with the reference's own spread (1 cm beside) next to it."""
    import phys_eval as E
    import phys_race as R
    jobs = {j["id"]: j for j in json.load(open(os.path.join(a.out, "plan.json"))) if j["kind"] == "places" and j["id"].startswith("p")}
    done = {i: j for i, j in jobs.items() if os.path.exists(os.path.join(a.out, i + ".json"))}
    print("%-34s %6s | %-31s | %-31s" % ("places of", "places", "new - reference: speed, turn, up", "reference 1 cm beside"))
    for i, j in sorted(done.items(), key=lambda q: (q[1]["setup"], q[1]["track"])):
        ref = next((k for k in done if done[k]["states"] == j["states"] and done[k]["name"] != "new"), None)
        if j["name"] != "new" or not ref:
            continue
        if j.get("pooled"):
            lost = [[E.sudden(q["rows"]) for q in json.load(gzip.open(os.path.join(a.out, k + ".places.gz"), "rt"))["drives"]] for k in (i, ref)]
            if min(map(len, lost)) < 40:
                print("%-34s too few drives: %d and %d" % (os.path.basename(j["states"]), *map(len, lost)))
                continue
            d, z, worse = harder(*lost)
            print("%-34s lost in jerks, mean of %d / %d drives: new %.1f, reference %.1f km/h (%+.1f, z %+.1f)" % (
                os.path.basename(j["states"]), len(lost[0]), len(lost[1]), sum(lost[0]) / len(lost[0]), sum(lost[1]) / len(lost[1]), d, z))
            if worse:
                print("      SUDDEN LOSS: %.0f km/h more in jerks than the reference, in the mean of all drives" % d)
            continue
        got = []
        for k in (i, ref):
            d = json.load(gzip.open(os.path.join(a.out, k + ".places.gz"), "rt"))
            got.append({(q["i"], q["rep"]): ends(q) + (E.sudden(q["rows"]),) for q in d["drives"]})
            where = d["places"]
        new, old = got
        turn = lambda p, q: abs((p[1] - q[1] + 180) % 360 - 180) if min(p[0], q[0]) > 20 else 0.0
        diff = lambda p, q: (p[0] - q[0], turn(p, q), p[2] - q[2])
        both = [k for k in where if all((int(k), 0) in g for g in got)]
        twice = [k for k in both if all((int(k), 1) in g for g in got)]     # (the time limit can cut the second round)
        if not twice:
            continue
        main = [diff(new[int(k), r], old[int(k), r]) for r in (0, 1) for k in (twice if r else both)]
        own = [diff(old[int(k), 1], old[int(k), 0]) for k in twice]
        cell = lambda v: "%+5.1f (|%4.1f|) %4.1f %+5.2f (|%4.2f|)" % (
            sum(x[0] for x in v) / len(v), sum(abs(x[0]) for x in v) / len(v), sum(x[1] for x in v) / len(v), sum(x[2] for x in v) / len(v),
            sum(abs(x[2]) for x in v) / len(v))
        print("%-34s %6d | %s | %s" % (os.path.basename(j["states"]), len(both), cell(main), cell(own)))
        for k in both:                                    # worse in every start, and by more than the start's 1 cm makes
            reps = (0, 1) if k in twice else (0,)
            d = [diff(new[int(k), r], old[int(k), r]) for r in reps]
            o = diff(old[int(k), 1], old[int(k), 0]) if k in twice else (0.0, 0.0, 0.0)
            at = "x %.0f z %.0f (%.0f km/h, %s)" % (where[k][0], where[k][2], 3.6 * math.hypot(*where[k][3:6]), "both starts" if k in twice else "one start only")
            jerk = min(new[int(k), r][-1] - old[int(k), r][-1] for r in reps)
            if jerk > 4:
                print("      SUDDEN LOSS at %s: %.0f km/h in jerks that the reference does not have" % (at, jerk))
            if min(-q[0] for q in d) > max(8, 1.5 * abs(o[0])) or min(q[2] for q in d) > max(2.5, 1.5 * abs(o[2])):
                print("      worse at %s: speed %s, turn %s, up %s; own %+.0f, %.0f, %+.1f" % (
                    at, " / ".join("%+.0f" % q[0] for q in d), " / ".join("%.0f" % q[1] for q in d), " / ".join("%+.1f" % q[2] for q in d), *o))
    print("A flagged place is a lead: repeat it alone (a places job with \"at\": [steps], \"reps\": 3); a kart can still be stunned from the drive before.")


def mishaps_of(args):
    """A race's crashes, falls and resets, and its passes: ([(place, kind, x, z, group)], {(place, group): passes})."""
    import phys_eval as E
    out, j, length = args
    pts, passes = [], {}
    for kart, k in E.load(os.path.join(out, j["id"] + ".csv.gz")).items():
        if kart == 0:                                     # the test's own simple driver
            continue
        kind = "improved" if kart <= j.get("improved", 0) else "stock"
        cell = lambda prog: int(prog * length / E.CELL)
        seen = None
        for p, t, way in zip(k["prog"], k["t"], k["route"]):
            if t >= 5 and cell(p) != seen:
                seen = cell(p)
                key = (seen % int(length / E.CELL), kind + (" shortcut" if way else ""))
                passes[key] = passes.get(key, 0) + 1
        pts += [(cell(m[2]), m[1], round(m[3]), round(m[4]), kind + (" shortcut" if m[5] else "")) for m in E.mishaps(k)]
    return pts, passes


def clusters(a):
    """Crashes, falls and resets of the computer karts of one build at 200 FPS, 100 % size, by track and place."""
    import phys_eval as E
    import phys_race as R
    from concurrent.futures import ProcessPoolExecutor
    lens = [len(R.line_of(t)) for t in range(8)]
    jobs = [j for j in json.load(open(os.path.join(a.out, "plan.json"))) if j["kind"] == "race" and j.get("name") == a.name and not j["fps"] and j.get("size", 100) == 100
            and os.path.exists(os.path.join(a.out, j["id"] + ".json"))]
    with ProcessPoolExecutor(6) as ex:
        res = list(ex.map(mishaps_of, [(a.out, j, lens[j["track"]]) for j in jobs]))
    groups, span = ("stock", "improved", "improved shortcut", "stock shortcut"), 5
    print("| Track | Lap share (place x, z) | Kind | " + " | ".join(groups) + " | setups |\n|---|---|---|" + "---|" * (len(groups) + 1))
    for t in range(8):
        n = int(lens[t] / E.CELL)
        mine = [(j, r) for j, r in zip(jobs, res) if j["track"] == t]
        pts = [(*p[:1], *p[1:], j["setup"]) for j, r in mine for p in r[0]]
        rows = []
        for kind in E.MISHAPS:
            for c, got in E.clusters([p for p in pts if p[1] == kind], n, span):
                rows.append((len(got), c, kind, got))
        for num, c, kind, got in sorted(rows, key=lambda q: -q[0])[:a.top]:
            cells = []
            for g in groups:
                way = max(sum(r[1].get(((c + q) % n, g), 0) for _, r in mine) for q in range(span))
                hit = sum(p[4] == g for p in got)
                cells.append("%d / %d (%.0f %%)" % (hit, way, 100.0 * hit / way) if way else "-")
            by = {}
            for p in got:
                by[p[5]] = by.get(p[5], 0) + 1
            print("| %s | %.3f..%.3f (%d, %d) | %s | %s | %s |" % (TRACKS[t], c / n, (c + span) / n % 1, E.median([p[2] for p in got]), E.median([p[3] for p in got]),
                  kind, " | ".join(cells), ", ".join("%s %d" % q for q in sorted(by.items(), key=lambda q: -q[1])[:4])))


def run(a):
    os.makedirs(a.out, exist_ok=True)
    lanes = []
    for name in a.lanes.split(","):
        log = open(os.path.join(a.out, "lane_%s.log" % name), "a")
        cmd = [sys.executable, "-u", os.path.join(TOOLS, "phys_race.py"), a.plan, a.out] + (["--until", a.until] if a.until else [])
        lanes.append(subprocess.Popen(cmd, stdout=log, stderr=log, env=dict(os.environ, MHK2_GAME=name, MHK2_MAX_GAMES=os.environ.get("MHK2_MAX_GAMES", "3"))))
        time.sleep(6)
    for p in lanes:
        p.wait()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("which"), p.add_argument("plan")
    for n in ("new", "old", "orig"):
        p.add_argument("--" + n, required=True)
    p = sub.add_parser("run")
    p.add_argument("plan"), p.add_argument("out"), p.add_argument("--lanes", default="game20,game21"), p.add_argument("--until", default="")
    p = sub.add_parser("report")
    p.add_argument("out"), p.add_argument("--pairs", default=PAIRS), p.add_argument("--z", type=float, default=3.5)
    p.add_argument("--all", action="store_true"), p.add_argument("--top", type=int, default=8)
    p = sub.add_parser("drives")
    p.add_argument("out")
    p = sub.add_parser("clusters")
    p.add_argument("out"), p.add_argument("--name", default="new"), p.add_argument("--top", type=int, default=6)
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.cmd == "plan":
        jobs = {"short": plan_short, "long": plan_long, "places": plan_places}[a.which](a.new, a.old, a.orig)
        json.dump(jobs, open(a.plan, "w"), indent=0)
        print("%d races, about %.1f h with two games" % (len(jobs), sum(j["secs"] + 18 if j["kind"] == "race" else 80 for j in jobs) / 7200))
    elif a.cmd in ("report", "clusters", "drives"):
        {"report": report, "clusters": clusters, "drives": drives}[a.cmd](a)
    else:
        run(a)


if __name__ == "__main__":
    main()
