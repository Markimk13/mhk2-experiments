"""The cheer of an achievement (1.14, #41 point 5) in a sandbox game (no keyboard, focus, mouse or sound).

usage: cheer_test.py <build dir> <out dir>

Test games run with volume 0, so the check reads the game's sound objects instead of listening:
the cheer counter CHEER_N, the sound object CHEER_OBJ (its AudioEvent's sample name, its "playing"
flag +14h, its 3D place +3Ch), CHEER_SKIP.

1. A time trial with each of the 7 characters (GameParameters +58h): one popup -> one cheer, the
   shout of that character (CMH, CLH, CMF, CPK, CSM, CML = turtle, CTL = hank, the game's own table),
   placed at player 1's kart.
2. Two achievements at once: one cheer now, the second when the second popup shows (4 s later).
3. Player 1's kart shouting itself (animation 22): no cheer, CHEER_SKIP + 1.
4. The trophy page (a menu page) with a championship won: its label, no cheer and no
   "AudioEvent ... not found" in log.txt (the menu's sound set has no character sounds).
"""
import os
import re
import shutil
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(HERE, "ghostlib.py")):          # run from outside the sandbox tools
    HERE = os.path.join(os.getcwd(), ".claude", "sandbox", "tools")
sys.path.insert(0, HERE)
import challenge_flow as F
import ghostlib as G
import ghosttest as T

P, check, i32, f32 = F.P, F.check, F.i32, F.f32
ACH = P.ACH
NAMES = ["CMH", "CLH", "CMF", "CPK", "CSM", "CML", "CTL"]   # the game's shout per character 0..6


def sample_of(g, obj):
    """The sample name of the sound object's AudioEvent (instance +30h, event +10h: std::string)."""
    ev = g.u32(obj + 0x30)
    raw = g.read(ev + 0x10, 0x1C)
    blobs = [raw]
    for off in (0, 4):
        p = struct.unpack_from("<I", raw, off)[0]
        if 0x10000 < p < 0x7FFF0000:
            try:
                blobs.append(g.read(p, 32))
            except Exception:                       # noqa: BLE001 - not a pointer
                pass
    for blob in blobs:
        m = re.search(rb"C[A-Z]{2}_SHOUT", blob)
        if m:
            return m.group().decode()
    return None


def counters(g):
    return i32(g, P.CHEER_N), i32(g, P.CHEER_SKIP)


def wait_cheer(g, n0, timeout=3.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if i32(g, P.CHEER_N) > n0:
            return True
        time.sleep(0.05)
    return False


def race(exe, out):
    for ch in range(7):
        g = G.Game(exe)
        try:
            g.write(g.gp + P.GP_SLOT_CHAR, struct.pack("<i", ch))
            g.start_time_trial(2, 3)
            car = g.car()
            time.sleep(1.0)
            n0, s0 = counters(g)
            g.write(P.ST_POP_Q, struct.pack("<I", 1 << ACH["km100"]))
            ok = wait_cheer(g, n0)
            time.sleep(0.1)
            obj = g.u32(P.CHEER_OBJ)
            name = sample_of(g, obj) if obj else None
            pos = struct.unpack("<3f", g.read(obj + 0x3C, 12)) if obj else None
            cpos = struct.unpack("<3f", g.read(car + 0x10, 12))
            check("character %d (car+330h %d): the popup cheers once with %s_shout" % (ch, g.u32(car + P.CAR_CHAR), NAMES[ch]),
                  ok and counters(g) == (n0 + 1, s0) and i32(g, P.ST_POP_CUR) == ACH["km100"] + 1
                  and name == NAMES[ch] + "_SHOUT" and g.u32(car + P.CAR_CHAR) == ch,
                  "n %d->%d, sample %r" % (n0, i32(g, P.CHEER_N), name))
            check("character %d: the sound plays (flag +14h) at player 1's kart" % ch,
                  bool(obj) and g.read(obj + 0x14, 1) == b"\x01"
                  and pos is not None and max(abs(a - b) for a, b in zip(pos, cpos)) < 5.0,
                  "pos %r car %r flag %r" % (pos, cpos, g.read(obj + 0x14, 1) if obj else None))
            if ch == 0:
                g.shot(os.path.join(out, "1_popup.png"))
                # 2. two at once: one cheer per popup shown
                time.sleep(P.ST_POP_MS / 1000.0 + 0.5)
                n0, _ = counters(g)
                g.write(P.ST_POP_Q, struct.pack("<I", 1 << ACH["km100"] | 1 << ACH["m150"]))
                wait_cheer(g, n0)
                time.sleep(1.0)
                n1, _ = counters(g)
                time.sleep(P.ST_POP_MS / 1000.0 + 0.5)
                n2, _ = counters(g)
                check("two achievements at once: one cheer, the second with the second popup",
                      (n1, n2) == (n0 + 1, n0 + 2), "%d %d %d" % (n0, n1, n2))
                # 3. player 1's kart shouts itself: no cheer
                time.sleep(P.ST_POP_MS / 1000.0 + 0.5)
                n0, s0 = counters(g)
                t0 = time.time()
                g.write(car + P.CAR_ANIM, struct.pack("<i", 22))
                g.write(P.ST_POP_Q, struct.pack("<I", 1 << ACH["km100"]))
                while time.time() - t0 < 0.5:
                    g.write(car + P.CAR_ANIM, struct.pack("<i", 22))
                    time.sleep(0.005)
                check("player 1's kart in its shout animation: no cheer, CHEER_SKIP + 1",
                      counters(g) == (n0, s0 + 1) and i32(g, P.ST_POP_CUR) == ACH["km100"] + 1,
                      "%r -> %r" % ((n0, s0), counters(g)))
        finally:
            g.kill()
            time.sleep(1.0)


def trophy(exe, out):
    """No cheer in a menu: the menu's sound set has no character sounds (Find would log
    "AudioEvent ... not found"). The trophy page still lists the achievement."""
    g = G.Game(exe)
    try:
        g.write(g.gp + 0x1C, struct.pack("<i", 1))
        g.write(g.gp + 0x10, struct.pack("<i", 2))
        g.write(g.gp + 0x24, struct.pack("<i", 1))
        g.write(g.gp + 0x1FC, struct.pack("<7i", 0, 1, 2, 3, 4, 5, 6))
        log0 = open(g.log, "rb").read().count(b"AudioEvent")
        n0, s0 = counters(g)
        g.page(0x1B)
        time.sleep(1.0)
        labels = [s for _, s in g.menu_items()]
        g.shot(os.path.join(out, "4_trophy.png"))
        log1 = open(g.log, "rb").read().count(b"AudioEvent")
        check("trophy page: 'Meister 150 cc' listed, no cheer, nothing in log.txt",
              any("Meister 150 cc" in s for s in labels) and counters(g) == (n0, s0) and log1 == log0,
              "%r -> %r, log %d -> %d, %r" % ((n0, s0), counters(g), log0, log1, labels))
    finally:
        g.kill()
        time.sleep(1.0)


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "cheer_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_cheer")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    T.restore()
    try:
        race(exe, out)
        trophy(exe, out)
    finally:
        shutil.copyfile(texts + ".bak_cheer", texts)
        os.remove(texts + ".bak_cheer")
        T.restore()
    bad = [n for n, ok in F.results if not ok]
    print("%d checks, %d failed%s" % (len(F.results), len(bad), (": " + ", ".join(bad)) if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
