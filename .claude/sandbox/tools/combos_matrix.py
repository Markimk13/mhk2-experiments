"""item_matrix.py's races and checks with more axes: "Stärke", "Runterfall-Zeit", more tunings and classes.
Sandbox only; no keyboard, focus or mouse. Belongs in .claude/sandbox/tools/ (until then: MHK2_TOOLS = that folder).

usage: as item_matrix.py (E2E_PLANNERS as the patcher prints it), --report <out dir> too

New axes: str_me / str ("Stärke" of "Du" / the characters, 0: wie Größe, -1: 50, 0, 200 in turn), fall
("Runterfall-Zeit" in %, counts in the tuning class only). New check:
  km       km_size, km_str of every kart, FALL_VALUE and km_var's counts are what the case sets
"""
import itertools
import os
import struct
import sys

TOOLS = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import item_matrix as I

I.AXES.update({
    "str_me": (0, 50, 200),
    "str": (0, 50, 200, -1),
    "fall": (100, 0, 400),
    "tuning": ("50", "100", "150", "200", "250", "g25", "g300", "w25", "w400", "m25", "m1000", "max",
               "300 cc", "Wahnsinn", "Federleicht", "Mondrakete", "Jupiter", "Schwergewicht"),
})
CLASS = {"50": 0, "100": 1, "150": 2, "200": 3, "250": 4}
stock_tuning, stock_settings, stock_run = I.tuning, I.B_settings, I.run_case


def tuning(name):
    import item_base as B
    if name in CLASS:
        return CLASS[name], None
    presets = dict(B.P.TUNE_PRESETS)
    return (5, list(presets[name])) if name in presets else stock_tuning(name)


def wanted(c):
    """[(size, strength)] of the seven characters and "Du"; strength 0: as the size"""
    sizes = [c["others"] or (50, 100, 200)[k % 3] for k in range(7)] + [c["me"]]
    st = c.get("str", 0)
    strengths = [st if st >= 0 else (50, 0, 200)[k % 3] for k in range(7)] + [c.get("str_me", 0)]
    return list(zip(sizes, strengths))


def B_settings(c, x):
    import item_base as B
    s = stock_settings(c, x)
    s["sizes"] = [B.P.char_size_pack(a, b) if b else a for a, b in wanted(c)]
    return s


def run_case(B, g, c, rng, secs, fault=None, quiet=False):
    P = B.P
    fall = c.get("fall", 100)
    race = type(g).race

    def with_fall(s, drive=False):
        g.write(g.gp + P.FALL_VALUE, struct.pack("<i", fall))
        g.write(g.gp + P.FALL_MARK, struct.pack("<I", P.FALL_MAGIC))
        cs = race(g, s, drive)
        g.case_fails = []
        want, chars = wanted(c), g.read(g.km("km_char"), len(cs))
        size, strength = g.read(g.km("km_size"), len(cs)), g.read(g.km("km_str"), len(cs))
        for k, car in enumerate(cs):
            a, b = want[7 if k < c["players"] else chars[k]]
            if (size[k], strength[k]) != (a, b or a):
                g.case_fails.append(dict(n=k, got=(size[k], strength[k]), want=(a, b or a), char=chars[k]))
        got = struct.unpack("<i", g.read(g.gp + P.FALL_VALUE, 4))[0]
        if got != fall:
            g.case_fails.append(dict(fall=got, want=fall))
        for item in range(P.ITEMS_N):
            n = g.u32(g.km("km_var") + P.VAR_W * item)
            if n != (5 if c.get("vars") else 2):
                g.case_fails.append(dict(item=item, variants=n))
        return cs
    g.race = with_fall
    # a fall at "Runterfall-Zeit" 400 % takes up to 1.44 x 4 s: "stuck" allows it
    try:
        I.FALL_EXTRA = 1.5 * fall / 100 if tuning(c["tuning"])[0] == 5 else 1.5
        r = stock_run(B, g, c, rng, secs, fault, quiet)
    finally:
        del g.race
    if g.case_fails:
        r["fails"]["km"] = [len(g.case_fails), g.case_fails[:6]]
    return r


def pairs(rng):
    """item_matrix.pairs, sorted once per case (its own sorts 40 times: minutes with these axes)."""
    names = list(I.AXES)
    combos = list(itertools.combinations(names, 2))
    left = {(a, x, b, y) for a, b in combos for x in I.AXES[a] for y in I.AXES[b]}
    out = []
    while left:
        todo, best = sorted(left, key=str), None
        for _ in range(40):
            a, x, b, y = rng.choice(todo)
            c = {n: rng.choice(I.AXES[n]) for n in names}
            c[a], c[b] = x, y
            n = sum((p, c[p], q, c[q]) in left for p, q in combos)
            if best is None or n > best[0]:
                best = (n, c)
        out.append(best[1])
        left -= {(p, best[1][p], q, best[1][q]) for p, q in combos}
    return out


I.tuning, I.B_settings, I.run_case, I.pairs = tuning, B_settings, run_case, pairs


def patched(name="item_matrix"):
    """run_case with the longer drop in its "longest" (one line of item_matrix.py)."""
    src = open(os.path.join(TOOLS, name + ".py"), encoding="utf-8").read()
    old = "longest = max(5.0 * most_hit / 100, 1.0) + 2.5"
    assert src.count(old) == 1
    src = src.replace(old, "longest = max(5.0 * most_hit / 100, 1.0, FALL_EXTRA) + 2.5")
    ns = {}
    at = src.index("def run_case(")
    exec(compile(src[at:src.index("\ndef report(")], name + ".run_case", "exec"), I.__dict__, ns)
    return ns["run_case"]


stock_run = patched()
if __name__ == "__main__":
    I.main()
