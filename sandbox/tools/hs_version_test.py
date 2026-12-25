"""The version of the patch in each highscore (1.13) in a sandbox game (no keyboard, focus or mouse).

usage: hs_version_test.py <build dir> <out dir> all|none

all:  a build made with `patch_200cc.py --hs-version-all` (every entry of every list is old:
      grey, and with its version when it has one);
none: a normal build (only the lists in HSV_LISTS, 300 cc's, have old entries: those set before
      the version the list names, 1.13-pre41).

Steps (pictures in <out dir>):
1. Time trials in 150 cc on Winter: each new highscore keeps the version in bytes 1..3 of its
   character's dword, byte 0 stays the character; a faster run pushes it down with its version.
   The result list and the highscore browser show "<name> (1.13-preN)" small after the name
   and the row grey (all) or the plain name in white (none); entries of the fixture (no
   version) are grey without a version (all) or white (none); the character column keeps its
   names. A name of 15 characters, for the width.
2. The tuning class with Rakete's values: the result list maps the race to Rakete's list. Then
   300 cc's values: its list is in HSV_LISTS. The new entry is current (white, no version) in
   the normal build; the list's default entries (no version) are grey in both builds. Set to
   1.13-pre40 the entry turns grey with "(1.13-pre40)", at 1.13-pre41 it is current again.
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
    major, minor, pre = (int(x or 0) for x in m.groups())
    return major, minor, min(pre, P.HSV_PRE_MAX)            # as the exe stores it


def vtext(v):
    return "%d.%d" % v[:2] + ("-pre%d" % v[2] if v[2] else "")


GREY = "<color 128 128 128 255>"


def rows(g):
    """The rows of a highscore list, the texts with their tags: (rank, name, time, [points,]
    character) by y."""
    by_y = {}
    try:
        its = C.items(g)
    except OSError:                                         # the result pages: not readable here
        return None
    for t, y, s in its:
        if t == 0 and 205 < y < 360:
            by_y.setdefault(y, []).append(s)
    return [tuple(v) for _, v in sorted(by_y.items()) if len(v) in (4, 5)]    # championships: points


def plain(s):
    return re.sub(r"<[^>]*>", "", s)


def row_look(r):
    """(name, version text or None, grey or None when only some strings are grey)."""
    m = re.match(r"(.*?)(?: \((\d+\.\d+(?:-pre\d+)?)\))?$", plain(r[1]))
    n_grey = sum(GREY in s for s in r if plain(s))
    return m.group(1), m.group(2), True if n_grey == len([s for s in r if plain(s)]) else False if not n_grey else None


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


def check_rows(label, rs, want, others_grey):
    """want: {name: (version text or None, grey)}; every other row: no version, others_grey."""
    if rs is None:
        print("(%s: not readable, see the picture)" % label)
        return
    looks = {}
    for r in rs:
        if plain(r[0]) == "--":                             # the last race below its entry: not an entry
            continue
        n, tag, grey = row_look(r)
        looks.setdefault(n, (tag, grey))
    for n, (tag, grey) in want.items():
        check("%s: %r %s, %s" % (label, n, "with (%s)" % tag if tag else "without a version", "grey" if grey else "white"),
              looks.get(n) == (tag, grey), repr(looks.get(n)))
    rest = {n: l for n, l in looks.items() if n not in want}
    check("%s: the other rows without a version, %s" % (label, "grey" if others_grey else "white"),
          all(l == (None, others_grey) for l in rest.values()), repr(rest))
    chars = [plain(r[-1]) for r in rs]
    check("%s: the character column has names" % label, all(c in CHARS for c in chars), repr(chars))


def want_new(names, mode, v):
    """New entries of this build: old in the "all" build (grey, with the version), else current."""
    return {n: (vtext(v), True) if mode == "all" else (None, False) for n in names}


def step1(g, out, mode, v):
    slot = 2 * 64 + 1                                       # 150 cc, Winter
    rs = run(g, 2, 1, 45.0, "Versionstest")
    g.shot(os.path.join(out, "1_result_%s.png" % mode))
    check_rows("result list", rs, want_new(["Versionstest"], mode, v), mode == "all")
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
    check_rows("browser 150 cc Winter", rs, want_new(["Versionstest", "Zweitlauf", "Maximilianshöhe"], mode, v),
               mode == "all")
    g.page(0)
    time.sleep(0.3)


def step2(g, out, mode, v):
    g.write(g.gp + H.UNLOCKED, struct.pack("<i", 5))
    C.set_tune(g, H.preset_values("Rakete"))
    rs = run(g, 5, 1, 150.0, "Raketenfahrer")
    g.shot(os.path.join(out, "2_result_rakete_%s.png" % mode))
    check_rows("result list, Rakete's values", rs, want_new(["Raketenfahrer"], mode, v), mode == "all")
    to_menu(g)
    # 300 cc (1.13, was Hetzjagd): its list is in HSV_LISTS; the default entries are old in both
    # builds, the new one only in the "all" build
    C.set_tune(g, H.preset_values("300 cc"))
    rs = run(g, 5, 1, 150.0, "Dreihundert")
    g.shot(os.path.join(out, "2_result_300cc_%s.png" % mode))
    check_rows("result list, 300 cc's values", rs, want_new(["Dreihundert"], mode, v), True)
    to_menu(g)
    preset = P._PRESET_NO["300 cc"]
    slot = P.HS_BASES[P.HS_PRESETS.index(preset)] + 1       # Winter
    names, chars = tt_entry(g, slot)
    k = names.index("Dreihundert") if "Dreihundert" in names else None
    check("300 cc: the entry in its list", k is not None, repr(names))
    if k is None:
        return
    cls = 1 + preset                                        # the browser's class: the list id
    for ver, want in (((1, 13, 40), ("1.13-pre40", True)),
                      ((1, 13, 41), want_new(["x"], mode, (1, 13, 41))["x"])):
        dword = chars[k] & 0xFF | ver[0] << 8 | ver[1] << 16 | ver[2] << 24
        g.write(g.gp + 0x234 + slot * 0xB4 + 0xA0 + 4 * k, struct.pack("<I", dword))
        H.open_browser(g, 0x17, cls)
        g.write(g.menu + 0x1A4, struct.pack("<i", 1))
        H.open_browser(g, 0x17, cls)
        rs = rows(g)
        g.shot(os.path.join(out, "2_browser_300cc_%s_%s.png" % (vtext(ver), mode)))
        check_rows("browser 300 cc Winter, the entry at %s" % vtext(ver), rs, {"Dreihundert": want}, True)
        g.page(0)
        time.sleep(0.3)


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
    check_rows("championship list 150 cc", rs, want_new(["Meisterlich"], mode, v), mode == "all")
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
