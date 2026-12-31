"""How the computer karts use their items (sandbox, #43): got, used, replaced by the next box, how long held.

usage: ai_item_use.py <build dir> <out dir> [name=value ...]     (E2E_PLANNERS: "planners at" of the build)
  tracks=0,3,5,6   karts=7   secs=150   cls=2 (150 cc)   smart=0 (1: "Verbesserte Fahrer")   num=1 (the "Anzahl" of every variant)

Championship races with the game's items, every kart driven by the computer. item_log's recorder in the test build writes each
item a box gives and each use, so none is missed (not even the same item twice). A "hold" is an item from the box to its last use,
to the next box (what is left is lost) or to the end of the race. Two rows: all of them, and without the ones of the Lenkrakete that the
leader got or still held at its end (it has nobody to shoot at). With num > 1 also how long a kart waits between two uses."""
import collections
import json
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2e_race as E
import item_base as B
import item_log as L
P = B.P


def pct(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(q * len(v)))] if v else 0.0


def report(title, holds, secs):
    """holds: dicts with item, t0, t1, end ("used", "box", "race"), uses, of"""
    done = [h for h in holds if h["end"] != "race"]
    used, lost = [h for h in done if h["end"] == "used"], [h for h in done if h["end"] == "box"]
    n = max(1, len(done))
    print("%s: %d got; of the %d that ended: used up %d (%.0f %%), replaced by the next box %d (%.0f %%), of these %d never used; %d open at the end" % (
        title, len(holds), len(done), len(used), 100 * len(used) / n, len(lost), 100 * len(lost) / n, sum(not h["uses"] for h in lost), len(holds) - len(done)))
    for what, part in (("used up after", used), ("replaced after", lost)):
        d = [h["t1"] - h["t0"] for h in part]
        if d:
            print("    %s: mean %.1f s, median %.1f, 10 %% below %.1f, 10 %% above %.1f" % (what, sum(d) / len(d), pct(d, .5), pct(d, .1), pct(d, .9)))
    uses, there = sum(len(h["uses"]) for h in done), sum(h["of"] for h in done)
    print("    uses: %d of the %d in these items (%.0f %%), %.1f a minute per kart" % (uses, there, 100 * uses / max(1, there), 60 * sum(len(h["uses"]) for h in holds) / secs))
    first = [h["uses"][0] - h["t0"] for h in holds if h["uses"]]
    gaps = [b - a for h in holds for a, b in zip(h["uses"], h["uses"][1:])]
    print("    the first use after: mean %.1f s, median %.1f" % (sum(first) / max(1, len(first)), pct(first, .5)))
    if gaps:
        print("    between two uses: mean %.2f s, %.2f to %.2f" % (sum(gaps) / len(gaps), min(gaps), max(gaps)))


def one(g, track, o):
    s = B.settings(track=track, karts=o["karts"], cls=o["cls"], smart=o["smart"])
    if o["num"] > 1:
        from mhk2patch import model
        for item in range(P.ITEMS_N):
            v = [(share, model.look_num(look, o["num"]), k) for share, look, k in model.var_load(s["cells"], s["block"], item)]
            s["cells"], s["block"] = model.var_save(s["cells"], s["block"], item, v)
    cs = g.race(s, drive=True)
    kno = {c: g.i32(c + P.CAR_KART) for c in cs}
    st, now, holds, open_ = g.u32(P.RACE_POINTER), 0.0, [], {}
    t0 = g.race_time()
    n = len(cs)
    while now - t0 < o["secs"]:
        time.sleep(0.03)
        now = g.race_time()
        places = struct.unpack("<%di" % n, g.read(g.u32(st + 0x48), 4 * n))
        held = {c: g.i32(c + P.CAR_POWERUP) for c in cs}
        for e in g.log_items.take():
            c = e["car"]
            if e["what"] == "draw":
                if c in open_:
                    open_[c].update(t1=e["t"], end="box")
                    holds.append(open_.pop(c))
                open_[c] = dict(kart=kno[c], item=e["kind"], t0=e["t"], uses=[], of=o["num"], lead=places[kno[c]] == 0, place=places[kno[c]])
            elif e["what"] == "use" and c in open_:
                h = open_[c]
                h["uses"].append(e["t"])
                if len(h["uses"]) >= h["of"]:
                    h.update(t1=e["t"], end="used", lead=h["lead"] or places[kno[c]] == 0)
                    holds.append(open_.pop(c))
        for c in [c for c in open_ if held[c] < 0 and now - max([open_[c]["t0"]] + open_[c]["uses"]) > 1.0]:
            open_[c].update(t1=now, end="race")        # the kart is in the finish: the game takes the item
            holds.append(open_.pop(c))
    for h in open_.values():
        holds.append(dict(h, t1=now, end="race"))
    print("track %d (%s): %d karts, %.0f s, %d items, lost records %d" % (track, B.TRACKS[track], n, now - t0, len(holds), g.log_items.lost), flush=True)
    g.end()
    return holds, n * (now - t0)


def main(build, out, *args):
    o = dict(tracks="0,3,5,6", karts=7, secs=150, cls=2, smart=0, num=1)
    o.update((k, v if k == "tracks" else int(v)) for k, v in (a.split("=") for a in args))
    os.makedirs(out, exist_ok=True)
    make = L.build
    L.build = lambda *a: make(*a, draws=True)
    g = B.Sim(build, 60, name="iu_test.exe")
    holds, secs = [], 0.0
    try:
        for t in o["tracks"].split(","):
            h, s = one(g, int(t), o)
            holds += h
            secs += s
    finally:
        g.kill()
        B.T.restore()
    json.dump(holds, open(os.path.join(out, "holds_%d_%d_%d.json" % (o["karts"], o["smart"], o["num"])), "w"))
    print("== %s" % " ".join("%s=%s" % i for i in o.items()))
    report("all", holds, secs)
    report("without the leader's Lenkrakete", [h for h in holds if not (h["item"] == P.PU_MISSILE and h["lead"])], secs)
    for i, name in enumerate(B.NAMES):
        part = [h for h in holds if h["item"] == i and h["end"] != "race"]
        used = [h for h in part if h["end"] == "used"]
        if part:
            print("    %-13s got %3d, used up %3.0f %%, held %.1f s" % (name, len(part), 100 * len(used) / len(part), sum(h["t1"] - h["t0"] for h in part) / len(part)))
    by = collections.Counter(h["place"] for h in holds)
    print("    items by place at the box: %s" % " ".join("%d:%d" % (p + 1, by[p]) for p in sorted(by)))


if __name__ == "__main__":
    main(*sys.argv[1:])
