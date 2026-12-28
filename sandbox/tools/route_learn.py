r"""Learns the shortcuts of a track without a recording of a player (issue #47: a trial).

usage: route_learn.py <track> <out dir> [--rounds 3] [--cls 4] [--seconds 90] [--folders game,game2,game3] [--most 8] [--exe geo200.exe] [--found found.json] [--improved 6] [--karts 7] [--after 20] [--flat]
Without the karts in each other's way: --exe geo200nc.exe (prep_nocontact.py) --karts 50 --improved 49 --after 5 --flat

Round 0: route_find.py's ways as routes (route_find.to_route), every kart takes one with chance 1/2, so the others show the
time on the road. Later rounds: per way that a kart got through, three variants with one entry: the best one so far, the
same line with other speeds (x 0.85, x 1.2 in turn) and the line of the quickest try itself (what a kart really drove).
Where several tries of a way ended at the same place beside the road, something the files did not show is there: the place is
blocked and route_find.py looks again, so the ways of the next round go round it.
A variant's value is its mean time over ALL its tries in all rounds (a failed one counts with its real time, at most 45 s)
against the median on the road, as if two more tries had failed: few lucky tries do not win; a way with less than --least s of gain or under half its tries through is dropped at the end of a round
with 6 tries or more (after the first round only with under a third of its tries through: other speeds may help). The rest is written as learned_tN.json, a spec for route_build.py, chance 1/3.
Starts its games through ai_race.py (gameslot), one per folder in --folders at once.
"""
import argparse, json, math, os, statistics as S, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import route_build as RB
import route_find as RF
import route_report as RR

SB = os.path.dirname(HERE)
ROOM = len(RB.read_inc())


def races(out, tag, track, inc, a):
    ps, csvs = [], []
    for g, folder in enumerate(a.folders.split(",")):
        exe = os.path.join(SB, folder, a.exe)
        f = os.path.join(out, "%s_g%d_t%d.csv" % (tag, g, track))
        cmd = [sys.executable, os.path.join(HERE, "ai_race.py"), exe, f, "--seconds", str(a.seconds), "--cls", str(a.cls), "--track", str(track),
               "--improved", str(a.improved), "--physics60", "--char", str((g + int(tag[1]) * 2) % 7), "--routes", "255", "--routes-file", inc]
        if a.flat:
            cmd += ["--ai-flat", "1.0"]                 # every kart at full strength, no rubber band
        if a.karts != 7:
            cmd += ["--karts", str(a.karts)]
        ps.append(subprocess.Popen(cmd, stdout=open(f[:-4] + ".txt", "w"), stderr=subprocess.STDOUT))
        csvs.append(f)
    for p in ps:
        p.wait()
    return [f for f in csvs if os.path.exists(f)]


def tries(csvs, inc, track, after):
    """-> per route number (tries, passes on the road); a try has its rows' points"""
    routes = RB.decode(RB.read_inc(inc))
    out = {n: ([], []) for n in range(1, len(routes) + 1)}
    for f in csvs:
        for k, rows in RR.karts(f).items():
            if k:
                for p in RR.passes(rows, routes, track):
                    if p["t0"] < after:                    # the crowd of the start says little about the way
                        continue
                    if p["tried"] and not p["done"]:    # where it ended: the last place on the way
                        on = [r for r in rows[p["i0"]:p["i1"]] if r[5] == p["route"]]
                        p["end"] = on[-1][1:4] if on else None
                    if p["tried"] and p["done"] and not p["resets"]:
                        p["pts"] = [[r[1], r[2], r[3], r[9]] for r in rows[p["i0"]:min(p["i1"] + 60, len(rows))]]
                    out[p["route"]][0 if p["tried"] else 1].append(p)
    return out


def of_run(route, pts):
    """the line a kart really drove; its speeds a little higher, and 50 units of the old way behind it"""
    end = route["points"]
    last = min(range(len(end)), key=lambda i: math.dist(end[i][:3], pts[-1][:3]))
    line = [[x, y, z, min(v * 1.1 + 2, 80)] for x, y, z, v in pts] + [list(p) for p in end[last + 1:]]
    return dict(route, points=line)


def walls(T, ln):
    """places beside the road where at least 3 tries (and a third of the failed ones) ended: the files did not show what is there"""
    ends = [p["end"] for p in T if p.get("end")]
    out = []
    while ends:
        near = max(([q for q in ends if math.dist(p, q) < 6] for p in ends), key=len)
        if len(near) < 3 or len(near) * 3 < len(T):
            break
        c = tuple(sorted(q[k] for q in near)[len(near) // 2] for k in range(3))
        i, d = ln.nearest(c[0], c[2])
        if d > ln.width[i] / 2 + 2 or abs(ln.pts[i][1] - c[1]) > 5:
            out.append(c)
        ends = [q for q in ends if q not in near]
    return out


def same(a, b):
    """two found ways: the same line?"""
    if abs(a["k0"] - b["k0"]) > 0.03 or abs(a["k1"] - b["k1"]) > 0.03:
        return False
    return max(min(math.dist(p, q) for q in b["pts"]) for p in a["pts"]) < 4


def fresh_copy(r):
    return {k: v for k, v in r.items() if k not in ("dts", "tries", "done", "mean", "gain", "score")}


def size(r):
    try:
        return len(RB.encode(r))
    except (AssertionError, IndexError):
        return 1 << 20


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("track", type=int)
    ap.add_argument("out")
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--cls", type=int, default=4)
    ap.add_argument("--seconds", type=float, default=90)
    ap.add_argument("--folders", default="game,game2,game3")
    ap.add_argument("--most", type=int, default=8)
    ap.add_argument("--exe", default="geo200.exe")
    ap.add_argument("--found")
    ap.add_argument("--start", help="begin with the routes of this .inc file (its routes of the track) instead of route_find.py's ways, and look for no others")
    ap.add_argument("--improved", type=int, default=6)
    ap.add_argument("--karts", type=int, default=7)
    ap.add_argument("--after", type=float, default=20, help="passes that began before this race time do not count (the crowd of the start)")
    ap.add_argument("--flat", action="store_true")
    ap.add_argument("--least", type=float, default=0.3)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    ln = RF.Line(a.track, step=2.0)
    ways, blocked, seen_ways = [], [], []
    if a.start:
        found = []
        for q in RB.decode(RB.read_inc(a.start)):
            if q["track"] == a.track:
                q["name"] = "t%d-%.3f" % (a.track, q["entry"])
                while size(q) == 1 << 20 and q["end"] > 20:
                    q["end"] -= 5                       # rounding made the way a little shorter, a long one more
                ways.append(dict(name=q["name"], guess=0, variants=[dict(q, label="start")], best=None))
    elif a.found:
        found = json.load(open(a.found))
    else:
        found = RF.find(a.track, 2.5, 0.3)[1]
    # a way across progress 0 only where the game's own lap counter takes it (0.8.. -> ..0.2); the best --most by the estimate
    found = [w for w in found if w["k1"] > w["k0"] or w["k0"] >= 0.8 and w["k1"] < 0.2][:a.most]
    seen_ways += found
    for k, w in enumerate(found):
        r = RF.to_route(a.track, ln, None, w, "t%d-%.3f-%.3f" % (a.track, w["k0"], w["k1"]))
        ways.append(dict(name=r["name"], guess=w["gain"], variants=[dict(r, label="found", k0=w["k0"], k1=w["k1"])], best=None))
    for rnd in range(a.rounds):
        fresh = []
        batches, cur, used = [], [], 0                  # the routes of a round in lots that fit into the exe's room
        for w in ways:
            ch = [1 / 2] if len(w["variants"]) == 1 else [1 / 4, 1 / 3, 1 / 2][:len(w["variants"])]
            for v, c in zip(w["variants"], ch):
                v["chance"] = c
            need = sum(size(v) for v in w["variants"])
            if need > ROOM:
                w["variants"], need = w["variants"][:1], size(w["variants"][0])
                if need > ROOM:
                    continue
            if used + need > ROOM:
                batches.append(cur)
                cur, used = [], 0
            cur.append(w)
            used += need
        batches.append(cur)
        for b, lot in enumerate(batches):
            rs = [(w, v) for w in lot for v in w["variants"]]
            if not rs:
                continue
            inc = os.path.join(a.out, "r%d_%d.inc" % (rnd, b))
            RB.write_inc(inc, [v for _, v in rs])
            res = tries(races(a.out, "r%d_%d" % (rnd, b), a.track, inc, a), inc, a.track, a.after)
            for n, (w, v) in enumerate(rs, 1):
                T, R = res[n]
                fresh += walls(T, ln)
                v["dts"] = v.get("dts", []) + [p["dt"] for p in T]          # the best one keeps its tries of the rounds before
                w["road"] = w.get("road", []) + ([p["dt"] for p in R] if v is w["variants"][0] else [])
                v["tries"], v["done"] = len(v["dts"]), v.get("done", 0) + sum(p["done"] for p in T)
                v["mean"] = S.mean(v["dts"]) if v["dts"] else None
                v["road"] = S.median(w["road"]) if w["road"] else None
                v["gain"] = v["road"] - v["mean"] if v["dts"] and w["road"] else None
                # what counts: the gain as if two more tries had failed (6 s each), so 3 lucky tries do not beat 15 good ones
                v["score"] = (v["road"] * (v["tries"] + 2) - sum(v["dts"]) - 2 * (v["road"] + 6)) / (v["tries"] + 2) if v["gain"] is not None else None
                good = [p for p in T if "pts" in p]
                v["quick"] = min(good, key=lambda p: p["dt"])["pts"] if good else None
                print("round %d  %-22s %-9s tries %2d done %2d  mean %s  road %s (%d)  gain %s" % (rnd, w["name"], v["label"], v["tries"], v["done"],
                      *("%.2f" % x if x is not None else "-" for x in (v["mean"], v["road"])), len(R), "%+.2f  score %+.2f" % (v["gain"], v["score"]) if v["gain"] is not None else "-"), flush=True)
        keep = []
        for w in ways:
            seen = [v for v in w["variants"] if v.get("gain") is not None]
            if not seen:
                print("  %s: never tried (or no kart on the road there)" % w["name"])
                continue
            best = max(seen, key=lambda v: v["score"])
            if best["tries"] >= 6 and (best["gain"] < (a.least if rnd else -1.0) or best["done"] < 0.5 * best["tries"] and best["gain"] < 1.0) and not (rnd == 0 and best["done"] * 3 >= best["tries"]) or not best["done"]:
                print("  %s: dropped" % w["name"])
                continue
            w["best"] = {k: v for k, v in best.items() if k != "quick"}
            f = 0.85 if rnd % 2 else 1.2
            w["variants"] = [dict(w["best"], label="best")]
            if best["quick"]:
                w["variants"].append(dict(fresh_copy(of_run(w["best"], best["quick"])), label="driven"))
            w["variants"].append(dict(fresh_copy(w["best"]), points=[[x, y, z, max(12, min(90, v * f))] for x, y, z, v in w["best"]["points"]], label="speed%.2f" % f))
            w["variants"] = [v for v in w["variants"] if size(v) < 1 << 20]
            keep.append(w)
        ways = keep
        if fresh and rnd < a.rounds - 1 and not a.start:                # something is in the way there: look for other ways round it
            blocked += fresh
            print("  in the way: " + ", ".join("(%.0f %.0f %.0f)" % c for c in fresh), flush=True)
            for w in RF.find(a.track, 2.5, 0.0, blocked)[1]:
                if len(ways) >= a.most:
                    break
                if (w["k1"] > w["k0"] or w["k0"] >= 0.8 and w["k1"] < 0.2) and not any(same(w, o) for o in seen_ways) and not any(
                        w["k0"] < o["best"]["k1"] and w["k1"] > o["best"]["k0"] for o in ways if o["best"] and "k0" in o["best"]):
                    seen_ways.append(w)
                    q = RF.to_route(a.track, ln, None, w, "t%d-%.3f-%.3f" % (a.track, w["k0"], w["k1"]))
                    ways.append(dict(name=q["name"], guess=w["gain"], variants=[dict(q, label="round %d" % (rnd + 1), k0=w["k0"], k1=w["k1"])], best=None))
        if not ways:
            break
    ways = [w for w in ways if w["best"]]
    out = [dict({k: w["best"][k] for k in ("track", "vmin", "entry", "tmax", "points")}, name=w["name"], chance=1 / 3, gain=w["best"]["gain"]) for w in ways]
    json.dump(out, open(os.path.join(a.out, "learned_t%d.json" % a.track), "w"))
    for w in ways:
        b = w["best"]
        print("learned: %s  gain %+.2f s, %d of %d tries through" % (w["name"], b["gain"], b["done"], b["tries"]))


if __name__ == "__main__":
    main()
