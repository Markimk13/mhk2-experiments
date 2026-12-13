"""The class line of the championship result pages (pages 10h race result, 11h standings, 12h
final standings; 1.14: the tuning class with its preset, ", eigene Gegner"), without a race:
made-up standings go into the kart fields (KART_MEM, as result_pages_look.py), the class, the
tuning values and the settings of "Gegner" into GameParameters, then the page opens straight
from the main menu. No keyboard, focus or mouse. Belongs in .claude/sandbox/tools/.

usage: result_class_look.py <build dir> <out dir> [case ...]

A case is <name>:<class>:<preset>:<custom>[:<page hex>[:<mode>]]
  class 0..5; preset (tuning class): a built-in preset's number, "own" (own slot 1 filled with
  the values of "Rakete" and the 15-character name OWN_NAME, the values set to it) or "chg"
  (values that match no preset); custom 1 = 13 karts in "Gegner" (own settings), 0 = stock;
  page default 10; mode (GameParameters +1Ch) default 1 (championship, 3 = two players).
Default: CASES. Each case: a picture <out>/<name>.png and the page's items.
<build dir>: a patcher output (German or English texts) with its build.log (for the address
of KART_MEM); the tool makes a test build of it (prep_class5.py) and puts its text-20.csv into
the sandbox game while it runs.
"""
import os
import re
import shutil
import struct
import subprocess
import sys
import time

HERE = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(HERE, "ghostlib.py")):
    HERE = os.path.join(os.getcwd(), ".claude", "sandbox", "tools")
sys.path.insert(0, HERE)
import classtest as C
import ghostlib as G
import ghosttest as T

P = C.P
OWN_NAME = "Wwwwwwwwwwwwwww"         # 15 characters, wide letters: the longest an own slot can have
CASES = ["c250:4:0:0", "c250_custom:4:0:1", "max_custom:5:19:1", "own_custom:5:own:1", "chg:5:chg:0"]


def wi(g, off, *values):
    g.write(g.gp + off, struct.pack("<%di" % len(values), *values))


def kart_base(build):
    log = open(os.path.join(build, "build.log"), encoding="utf-8", errors="replace").read()
    return int(re.search(r"planners at ([0-9A-F]{8})", log).group(1), 16)


def case(g, out, base, spec):
    parts = spec.split(":")
    name = parts[0]
    cls = int(parts[1]) if len(parts) > 1 else 4
    preset = parts[2] if len(parts) > 2 else "0"
    custom = len(parts) > 3 and parts[3] == "1"
    page = int(parts[4], 16) if len(parts) > 4 else 0x10
    mode = int(parts[5]) if len(parts) > 5 else 1
    g.page(0)
    time.sleep(0.3)
    karts = 13 if custom else 7
    C.set_gegner(g, karts=karts)
    wi(g, 0x1C, mode)
    wi(g, 0x10, cls)
    if cls == 5:
        if preset == "own":
            v = P.TUNE_PRESETS[5][1]                  # "Rakete"'s values in own slot 1
            raw = struct.pack("<8H", *v) + OWN_NAME.encode("cp1252").ljust(16, b"\0")
            g.write(g.gp + P.OWN_BASE, raw)
            wi(g, P.OWN_MARK, P.OWN_MAGIC)
            values = list(v)
            last = len(P.TUNE_PRESETS)
        elif preset == "chg":
            values = list(P.TUNE_PRESETS[5][1])
            values[1] += 7
            last = 5
        else:
            values = list(P.TUNE_PRESETS[int(preset)][1])
            last = int(preset)
        wi(g, P.TUNE_VALUES, *values)
        wi(g, P.TUNE_LAST, last)
    at, a = {}, base
    for n, size in P.KART_MEM:
        at[n] = a
        a += size

    def put(n, fmt, vals):
        g.write(at[n], struct.pack("<%d%s" % (len(vals), fmt), *vals))

    put("km_humans", "i", [1])
    put("km_n", "i", [karts])
    put("km_pts", "i", [10 * (karts - k) for k in range(karts)])
    put("km_tot", "f", [300.0 + 5 * k for k in range(karts)])
    put("km_order", "i", list(range(karts)))
    put("km_rank", "i", list(range(karts)))
    put("km_time", "f", [75.0 + k for k in range(karts)])
    put("km_page", "i", [0])
    put("km_sel", "i", [0])
    g.page(page)
    time.sleep(1.0)
    path = os.path.join(out, name + ".png")
    g.shot(path)
    print("%s: page %02X, state %02X -> %s" % (spec, page, g.menu_state(), path), flush=True)


def main():
    build, out = sys.argv[1], sys.argv[2]
    cases = sys.argv[3:] or CASES
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "rcl_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_rcl")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    base = kart_base(build)
    T.restore()
    g = G.Game(exe)
    try:
        for c in cases:
            case(g, out, base, c)
    finally:
        g.kill()
        time.sleep(1.0)
        shutil.copyfile(texts + ".bak_rcl", texts)
        os.remove(texts + ".bak_rcl")
        T.restore()


if __name__ == "__main__":
    main()
