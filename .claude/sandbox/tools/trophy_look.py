"""The championship trophy page (page 1Bh) with the patch's achievement labels and the game's
unlock message, for a look at the layout (no keyboard, focus or mouse). Belongs in
.claude/sandbox/tools/.

usage: trophy_look.py <build dir> <out dir> [case ...]

A case is <labels>:<message>[:<name>]: 3:two = three achievement labels and the two-line unlock
message of Meisterschaft 2 in 250 cc (championship id 2); 1:one = one label and the game's
one-line message of the 100 cc class (50 cc, championship id 3; text 584 made one line
in the test folder's text-20.csv: the game's own messages all have two); 2:none = no
unlock (250 cc, Meisterschaft 2 already open); 0:two = no label (Meister already earned).
Default: 1:none 1:two 2:two 3:two 4:two 4:none.
Each case: a picture <out>/<name or trophy_<lang>_<labels>_<message>>.png and the items (type,
y, text). The labels are *Meister <class>* (earned by the trophy page itself) plus 0..3 more
queued popups (ST_POP_Q). <build dir>: a patcher output (German or English texts).
"""
import os
import shutil
import struct
import subprocess
import sys
import time

HERE = os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(HERE, "ghostlib.py")):
    HERE = os.path.join(os.getcwd(), ".claude", "sandbox", "tools")
sys.path.insert(0, HERE)
import challenge_flow as F
import classtest as C
import ghostlib as G
import ghosttest as T
import optest as O

P = F.P
ST, ACH = P.ST, P.ACH
EXTRA = ("boxes", "hundred49", "hits500")     # queued popups after Meister 250 cc


def wi(g, off, *values):
    g.write(g.gp + off, struct.pack("<%di" % len(values), *values))


def case(g, out, lang, n, msg, name=None):
    g.page(0)
    time.sleep(0.3)
    wi(g, ST["mark"], P.STATS_MAGIC)
    wi(g, ST["a_mark"], P.ACH_MAGIC)
    cls = 0 if msg == "one" else 4
    master = 1 << ACH[("m50", "m100", "m150", "m200", "m250")[cls]]
    wi(g, ST["ach"], master if n == 0 else 0, 0)        # Meister <class> comes from the page itself
    q = sum(1 << ACH[k] for k in EXTRA[:max(n - 1, 0)])
    g.write(P.ST_POP_Q, struct.pack("<II", q & 0xFFFFFFFF, q >> 32))
    wi(g, 0x1C, 1)
    wi(g, 0x10, cls)
    wi(g, 0x24, 3 if msg == "one" else 2)                # 3: the next class opens, 2: Meisterschaft 2
    wi(g, 0x1FC, 0, 1, 2, 3, 4, 5, 6)
    if msg == "one":
        wi(g, 0xFD08, 0)
    else:
        fd0c = g.u32(g.gp + 0xFD0C)
        wi(g, 0xFD0C, fd0c & ~0x10 if msg != "none" else fd0c | 0x10)
    g.write(P.RT_TROPHY, struct.pack("<i", 0))
    g.page(0x1B)
    time.sleep(float(os.environ.get("TL_WAIT", "4")))     # the cup flies in for about 2 s
    its = C.items(g, raw=True)
    F.show(g, "trophy page %s %d:%s" % (lang, n, msg))
    name = os.path.join(out, (name or "trophy_%s_%d_%s" % (lang, n, msg)) + ".png")
    g.shot(name)
    print("   ->", name)
    return its


def main():
    build, out = sys.argv[1], sys.argv[2]
    cases = sys.argv[3:] or ["1:none", "1:two", "2:two", "3:two", "4:two", "4:none"]
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "tl_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_tl")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    lang = "en" if b"You have unlocked" in open(texts, "rb").read() else "de"
    if any(c.split(":")[1] == "one" for c in cases):    # every message of the game has two lines:
        one = b"Du hast die 100cc-Klasse freigeschaltet!" if lang == "de" else b"You have unlocked the 100cc class!"
        with open(texts, "ab") as f:                        # text 584 (stock, in the .dat) as one line
            f.write(b"584;" + one + b"\r\n")
    T.restore()
    g = G.Game(exe)
    try:
        for c in cases:
            parts = c.split(":")
            case(g, out, lang, int(parts[0]), parts[1], parts[2] if len(parts) > 2 else None)
    finally:
        g.kill()
        time.sleep(1.0)
        shutil.copyfile(texts + ".bak_tl", texts)
        os.remove(texts + ".bak_tl")
        T.restore()


if __name__ == "__main__":
    main()
