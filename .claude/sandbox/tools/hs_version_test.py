"""The version of the patch in each highscore (1.13) in a sandbox game (no keyboard, focus or mouse).

usage: hs_version_test.py <build dir> <out dir> all|none

all:  a build made with `patch_200cc.py --hs-version-all` (every list shows the version);
none: a normal build (only the lists in HSV_LISTS, 300 cc's, show the version).

Steps (pictures in <out dir>):
1. Time trials in 150 cc on Winter: each new highscore keeps the version in bytes 1..3 of its
   character's dword, byte 0 stays the character; a faster run pushes it down with its version.
   The result list and the highscore browser show "<name> (1.13-preN)" small after the name
   (all) or the plain name (none); entries of the fixture (no version) stay plain; the
   character column keeps its names. A name of 15 characters, for the width.
2. The tuning class with Rakete's values: the result list maps the race to Rakete's list. Then
   300 cc's values: its list is in HSV_LISTS, so it shows the version in both builds.
3. A championship highscore (150 cc, Meisterschaft 1): its version, the championship list.
"""
import os
import re
import shutil
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_flow as F
import classtest as C
import ghostlib as G
import ghosttest as T
import hs_presets_test as H

P, check = F.P, F.check
OUT = None
CHARS = P.TEXTS["de"]["chars"]


def version_bytes(build):
    log = open(os.path.join(build, "build.log"), encoding="utf-8").read() if os.path.exists(
        os.path.join(build, "build.log")) else ""
    m = re.search(r"version (\d+)\.(\d+)(?:-pre(\d+))?", log)
    return tuple(int(x or 0) for x in m.groups())


def vtext(v):
    return "%d.%d" % v[:2] + ("-pre%d" % v[2] if v[2] else "")


def rows(g):
    """The rows of a highscore list: (rank, name, time, [points,] character) by y."""
    by_y = {}
    try:
        its = H.items(g)
    except OSError:                                         # the result pages: not readable here
        return None
    for t, y, s in its:
        if t == 0 and 205 < y < 360:
            by_y.setdefault(y, []).append(s)
    return [tuple(v) for _, v in sorted(by_y.items()) if len(v) in (4, 5)]    # championships: points


def tt_entry(g, slot):
    e = g.read(g.gp + 0x234 + slot * 0xB4, 0xB4)
    names = [e[0x50 + 16 * i:0x60 + 16 * i].split(b"\0")[0].decode("cp1252") for i in range(5)]
    chars = list(struct.unpack_from("<5I", e, 0xA0))
    return names, chars


def ch_entry(g, idx):
    e = g.read(g.gp + 0x8934 + idx * 0x8C, 0x8C)
    names = [e[0x28 + 16 * i:0x38 + 16 * i].split(b"\0")[0].decode("cp1252") for i in range(5)]
    chars = list(struct.unpack_from("<5I", e, 0x78))
    return names, chars


def ver_of(dword):
    return (dword >> 8 & 0xFF, dword >> 16 & 0xFF, dword >> 24)


def run(g, cls, track0, total, name):
    g.start_time_trial(cls, track0)
    check("race started (%s)" % name, T.wait_racing(g))
    T.finish(g, (total / 3,) * 3)
    st = g.select(0)
    check("'Weiter' -> name entry", st == 0x13, "page %r" % st)
    g.set_name(name)
    st = g.select(0)
    check("name confirmed -> result list", st == 0x0F, "page %r" % st)
    time.sleep(1.0)
    g.shot(os.path.join(OUT, "run_%s.png" % re.sub(r"[^A-Za-z]", "_", name)))
    return rows(g)


def to_menu(g):
    g.select(2)
    time.sleep(2.0)


def shown(name, v, mode):
    return name + (" (%s)" % vtext(v) if mode == "all" else "")


def check_rows(label, rs, want, mode, v):
    if rs is None:
        print("(%s: not readable, see the picture)" % label)
        return
    names = [r[1] for r in rs]
    for n in want:
        check("%s: %r %s" % (label, n, "with the version" if mode == "all" else "plain"), shown(n, v, mode) in names,
              repr(names))
    old = [r[1] for r in rs if r[1] not in [shown(n, v, mode) for n in want]]
    check("%s: the other rows plain (%r)" % (label, old), all("(" not in n for n in old), repr(names))
    chars = [r[-1] for r in rs]
    check("%s: the character column has names" % label, all(c in CHARS for c in chars), repr(chars))


def step1(g, out, mode, v):
    slot = 2 * 64 + 1                                       # 150 cc, Winter
    rs = run(g, 2, 1, 45.0, "Versionstest")
    g.shot(os.path.join(out, "1_result_%s.png" % mode))
    check_rows("result list", rs, ["Versionstest"], mode, v)
    names, chars = tt_entry(g, slot)
    k = names.index("Versionstest") if "Versionstest" in names else None
    check("the entry: the version in bytes 1..3, a character in byte 0", k is not None and ver_of(chars[k]) == v
          and (chars[k] & 0xFF) < len(CHARS), repr((names, ["%08X" % c for c in chars])))
    to_menu(g)
    rs = run(g, 2, 1, 42.0, "Zweitlauf")
    names2, chars2 = tt_entry(g, slot)
    k2 = names2.index("Versionstest") if "Versionstest" in names2 else None
    check("a faster run pushes it down with its version", k is not None and k2 == k + 1 and chars2[k2] == chars[k],
          repr((names2, ["%08X" % c for c in chars2])))
    to_menu(g)
    rs = run(g, 2, 1, 39.0, "Maximilianshöhe")              # 15 characters
    g.shot(os.path.join(out, "1_result_long_%s.png" % mode))
    to_menu(g)
    H.open_browser(g, 0x17, 2)
    g.write(g.menu + 0x1A4, struct.pack("<i", 1))
    H.open_browser(g, 0x17, 2)
    rs = rows(g)
    g.shot(os.path.join(out, "1_browser_%s.png" % mode))
    check_rows("browser 150 cc Winter", rs, ["Versionstest", "Zweitlauf", "Maximilianshöhe"], mode, v)
    g.page(0)
    time.sleep(0.3)


def step2(g, out, mode, v):
    g.write(g.gp + H.UNLOCKED, struct.pack("<i", 5))
    C.set_tune(g, H.preset_values("Rakete"))
    rs = run(g, 5, 1, 150.0, "Raketenfahrer")
    g.shot(os.path.join(out, "2_result_rakete_%s.png" % mode))
    check_rows("result list, Rakete's values", rs, ["Raketenfahrer"], mode, v)
    to_menu(g)
    # 300 cc (1.13, was Hetzjagd): its list is in HSV_LISTS, so it shows the version in both builds
    C.set_tune(g, H.preset_values("300 cc"))
    rs = run(g, 5, 1, 150.0, "Dreihundert")
    g.shot(os.path.join(out, "2_result_300cc_%s.png" % mode))
    check_rows("result list, 300 cc's values", rs, ["Dreihundert"], "all", v)
    to_menu(g)


def step3(g, out, mode, v):
    idx = 2 * 20 + 2                                        # 150 cc, Meisterschaft 1
    C.trophy_page(g, 2, 2, 4, 0x1F)
    g.write(g.gp + 0x1C4, struct.pack("<f", 200.0))         # time
    C.set_i32(g, 0x1E0, 60)                                 # points
    st = C.menu_select(g, 0)
    check("championship: 'Weiter' -> name entry", st == 0x13, "page %r" % st)
    C.set_menu_name(g, "Meisterlich")
    C.menu_select(g, 0, tries=1)
    time.sleep(1.0)
    names, chars = ch_entry(g, idx)
    k = names.index("Meisterlich") if "Meisterlich" in names else None
    check("championship entry: the version in bytes 1..3", k is not None and ver_of(chars[k]) == v
          and (chars[k] & 0xFF) < len(CHARS), repr((names, ["%08X" % c for c in chars])))
    g.page(0)
    time.sleep(0.3)
    H.open_browser(g, 0x19, 2)
    g.write(g.menu + 0x1A4, struct.pack("<i", 0))
    H.open_browser(g, 0x19, 2)
    rs = rows(g)
    g.shot(os.path.join(out, "3_champ_browser_%s.png" % mode))
    check_rows("championship list 150 cc", rs, ["Meisterlich"], mode, v)
    g.page(0)
    time.sleep(0.3)


def main():
    build, out, mode = sys.argv[1], sys.argv[2], sys.argv[3]
    assert mode in ("all", "none")
    global OUT
    OUT = out
    v = version_bytes(build)
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "hsv_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_hsv")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    T.restore()
    g = G.Game(exe)
    try:
        step1(g, out, mode, v)
        step2(g, out, mode, v)
        step3(g, out, mode, v)
    finally:
        g.kill()
        time.sleep(1.0)
        shutil.copyfile(texts + ".bak_hsv", texts)
        os.remove(texts + ".bak_hsv")
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
