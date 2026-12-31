r"""The key F12 (1.14, payload/screenshot.py): the files, the note and the hint, in a test build without keys, focus or mouse of the user.
Belongs in sandbox/tools/.

usage: screenshot_test.py <build dir> <out dir> [--res 852x480] [menu] [race] [two] [fail] [langs]     (default: menu race two fail)

F12 is "held" through REP_INJ (bit 12), once through the game's own map of keys (its function for a key that goes down). The files are
read back and compared with the window's own surface (optest.shot, without the note's corner). They land in the test game's folder
"screenshots", which this script empties before and after; copies go to <out dir>.
  menu   start page (hint on the screen, not in the file), the options, a name page while the name is typed; two in a second; a held key
  race   while driving: how long it takes, the frame time and the race clock after it; the pause page: the note is not in the second file
  two    a race of two players
  fail   "screenshots" is a file: the note says so, the game goes on
  langs  the hint and the note in all languages (pictures only)
--res    the test window's size in place of 640x480 (512x384, 852x480; larger ones do not reach the menu)."""
import glob
import os
import shutil
import struct
import subprocess
import sys
import time
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import classtest as C          # noqa: E402
import gametexts               # noqa: E402
import ghostlib as G           # noqa: E402
import ghosttest as T          # noqa: E402
import pause_look as PL        # noqa: E402
import png_crop                # noqa: E402
import prep_fps as PF          # noqa: E402

P = C.P
EXE = os.path.join(T.GAME, "shot_test.exe")
DIR = os.path.join(T.GAME, P.SHOT_DIR)
KB_PTR, KB_DOWN, KB_UP, FRAME_TIME = 0x5E8534, 0x4601F0, 0x460210, 0x87A458
RES, OUT = (640, 480), ""
fails = []


def check(what, ok, got=""):
    print("%s  %s%s" % ("ok  " if ok else "FAIL", what, "  (%s)" % (got,) if got != "" else ""), flush=True)
    if not ok:
        fails.append(what)


def clean():
    if os.path.isdir(DIR):
        shutil.rmtree(DIR)
    elif os.path.exists(DIR):
        os.remove(DIR)


def files():
    return sorted(glob.glob(os.path.join(DIR, "*")), key=lambda p: (os.path.getmtime(p), p))


def read(path):
    """width, height, RGB bytes of a file of the patch; every check sum is checked."""
    d = open(path, "rb").read()
    assert d[:8] == b"\x89PNG\r\n\x1a\n", "no PNG"
    at, parts = 8, {}
    while at < len(d):
        n, kind = struct.unpack_from(">I4s", d, at)
        body = d[at + 8:at + 8 + n]
        assert struct.unpack_from(">I", d, at + 8 + n)[0] == zlib.crc32(kind + body), "check sum of %s" % kind
        parts[kind] = body
        at += 12 + n
    assert list(parts) == [b"IHDR", b"IDAT", b"IEND"]
    w, h = struct.unpack_from(">II", parts[b"IHDR"])
    raw = zlib.decompress(parts[b"IDAT"])
    assert len(raw) == (3 * w + 1) * h
    return w, h, b"".join(raw[y * (3 * w + 1) + 1:(y + 1) * (3 * w + 1)] for y in range(h))


def window(g, name):
    path = os.path.join(OUT, name + ".png")
    g.shot(path)
    w, h, bpp, rows = png_crop.read(path)
    return w, h, b"".join(rows)


def corner(w, h, px):
    """The place of the note and the hint."""
    y0 = int(h * 0.94)
    return b"".join(px[y * w * 3:(y * w + w * 2 // 5) * 3] for y in range(y0, h))


def differ(a, b, far=24):
    """Share of the colour values that are clearly different."""
    return sum(1 for x, y in zip(a, b) if abs(x - y) > far) / max(1, len(a))


def letters(w, h, px):
    """How many points of the corner have a letter's colour: grey or white, which the menu's moving background is not."""
    c = corner(w, h, px)
    return sum(1 for r, g, b in zip(c[::3], c[1::3], c[2::3]) if min(r, g, b) > 120 and max(r, g, b) - min(r, g, b) < 12)


def rest(w, h, px):
    return px[:int(h * 0.94) * w * 3]


def field(g, name):
    return g.u32(P.SHOT[name])


def taken(g, n0, timeout=10):
    t0 = time.time()
    while field(g, "n") == n0:
        if time.time() - t0 > timeout:
            return False
        time.sleep(0.001)
    return True


def key(g, down):
    g.write(P.REP_INJ, struct.pack("<I", 1 << P.SHOT_BIT if down else 0))


def press(g):
    """One press of F12; False when no picture was taken."""
    n0 = field(g, "n")
    key(g, True)
    ok = taken(g, n0)
    key(g, False)
    g.frames(3)
    return ok


def ms(g):
    f = G.k32
    import ctypes
    q = ctypes.c_int64()
    f.QueryPerformanceFrequency(ctypes.byref(q))
    return field(g, "ticks") * 1000.0 / q.value


def one(g, what, name, far=0.12):
    """A press, one more file, which shows what the window shows. far: the share of the points that may differ (the menu's background
    moves; None: a race, only the size). Returns its content."""
    before = files()
    check("%s: a picture is taken" % what, press(g))
    now = [f for f in files() if f not in before]
    check("%s: one new file, note \"saved\"" % what, len(now) == 1 and field(g, "note") == P.TXT_SHOT_SAVED, "%s, %.0f ms" % ([os.path.basename(f) for f in now], ms(g)))
    seen = window(g, name + "_window")
    w, h, px = read(now[0])
    shutil.copyfile(now[0], os.path.join(OUT, name + "_file.png"))
    check("%s: the size of the window" % what, (w, h) == seen[:2], "%dx%d" % (w, h))
    if far is not None:
        d = differ(rest(w, h, px), rest(*seen))
        check("%s: the file shows what the window shows" % what, d < far, "%.2f %% differ" % (100 * d))
        a, b = letters(w, h, px), letters(*seen)
        check("%s: the note is on the screen, not in the file" % what, b > a + 200, "letter points %d, %d" % (b, a))
    return w, h, px


def part_menu(g):
    time.sleep(1.0)
    check("no F12: no picture, no folder", field(g, "n") == 0 and not os.path.exists(DIR))
    seen = window(g, "start_hint")
    one(g, "start page", "start")
    check("two in a second: two files", press(g) and press(g) and len(files()) == 3, [os.path.basename(f) for f in files()])
    a, b, c = (read(f) for f in files())
    check("the note is not in the pictures behind it, nor the hint", max(letters(*x) for x in (a, b, c)) < 20, [letters(*x) for x in (a, b, c)])
    check("the hint is on the start page's screen", letters(*seen) > 100, letters(*seen))
    time.sleep(P.SHOT_NOTE_MS / 1000 + 0.3)
    check("the note goes", field(g, "note") == 0)
    n0 = field(g, "n")
    key(g, True)
    time.sleep(1.0)
    key(g, False)
    check("a held key: one picture", field(g, "n") == n0 + 1, field(g, "n") - n0)
    g.frames(3)
    # the game's own way: its function for WM_KEYDOWN, its map of keys (bit 31: read without the focus)
    g.write(P.REP_INJ, struct.pack("<I", 1 << 31))
    n0, kb = field(g, "n"), g.u32(KB_PTR)
    g.r.call(KB_DOWN, ecx=kb, args=(P.VK_F12,))
    ok = taken(g, n0, 3)
    g.r.call(KB_UP, ecx=kb, args=(P.VK_F12,))
    g.frames(3)
    check("through the game's map of keys: one picture", ok and field(g, "n") == n0 + 1)
    g.write(P.REP_INJ, bytes(4))
    n0 = field(g, "n")
    g.r.call(KB_DOWN, ecx=kb, args=(P.VK_F12,))
    g.frames(5)
    g.r.call(KB_UP, ecx=kb, args=(P.VK_F12,))
    check("without the focus: none", field(g, "n") == n0)
    time.sleep(P.SHOT_NOTE_MS / 1000 + 0.2)
    g.page(P.PAGE_OPTIONS)
    a = one(g, "options", "options")
    time.sleep(P.SHOT_NOTE_MS / 1000 + 0.2)
    check("options: no hint there", letters(*window(g, "options_after")) < letters(*a) + 20)
    g.page(P.PAGE_NAME)
    name = lambda: G.O.read_str(g.h, g.menu + 0x17C)
    before, state = name(), g.menu_state()
    one(g, "name page", "name")
    g.write(P.REP_INJ, struct.pack("<I", 1 << 31))
    g.r.call(KB_DOWN, ecx=kb, args=(P.VK_F12,))
    g.frames(5)
    g.r.call(KB_UP, ecx=kb, args=(P.VK_F12,))
    g.write(P.REP_INJ, bytes(4))
    check("name page: F12 types nothing", (name(), g.menu_state()) == (before, state), (before, name()))


def part_race(g):
    g.start_time_trial(2, 0, 0)
    g.write(G.INJECT, struct.pack("<3f", 0.0, 0.0, 1.0))
    time.sleep(4.0)
    took = []
    for k in range(3):
        n0, r0, t0 = field(g, "n"), g.race_time(), time.perf_counter()
        key(g, True)
        dts = []
        while time.perf_counter() - t0 < 1.0:
            dts.append(G.f32(g.h, FRAME_TIME))
        key(g, False)
        r1, t1 = g.race_time(), time.perf_counter()
        took.append(ms(g))
        lost = 1000 * ((t1 - t0) - (r1 - r0))
        check("race %d: one picture, no long frame after it" % k, field(g, "n") == n0 + 1 and max(dts) < 0.05, "%.0f ms, longest frame time %.1f ms" % (took[-1], 1000 * max(dts)))
        check("race %d: the race clock stands still meanwhile" % k, abs(lost - took[-1]) < 45, "%.0f ms less than the real time" % lost)
        time.sleep(0.3)
    one(g, "race", "race", far=None)
    time.sleep(0.5)
    PL.pause(g)
    time.sleep(P.SHOT_NOTE_MS / 1000 + 0.3)
    a = one(g, "pause", "pause", 0.001)
    b = one(g, "pause again, note on the screen", "pause2", 0.001)
    check("pause: both files are the same", differ(a[2], b[2]) < 0.002, "%.3f %% differ" % (100 * differ(a[2], b[2])))


def part_two(g):
    g.start_time_trial(2, 0, 2)
    time.sleep(2.0)
    one(g, "two players", "two", far=None)
    time.sleep(0.5)
    window(g, "two_after")
    PL.pause(g)
    one(g, "two players, pause", "two_pause", 0.001)


def part_fail(g):
    with open(DIR, "wb") as f:
        f.write(b"x")
    check("no folder possible: tried", press(g))
    check("the note says \"not saved\"", field(g, "note") == P.TXT_SHOT_FAILED and open(DIR, "rb").read() == b"x", field(g, "note"))
    window(g, "fail_window")
    os.remove(DIR)
    one(g, "after it", "fail_after")




def main():
    global RES, OUT
    args = sys.argv[1:]
    if "--res" in args:
        i = args.index("--res")
        RES = tuple(int(v) for v in args[i + 1].split("x"))
        del args[i:i + 2]
    build, OUT = args[0], args[1]
    os.makedirs(OUT, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), EXE, "60", "--mouse"], check=True, stdout=subprocess.DEVNULL)
    if RES != (640, 480):
        d = bytearray(open(EXE, "rb").read())
        for va, size, v in ((0x0046F85C, 0x28, RES[0]), (0x0046F864, 0x2C, RES[1])):       # the table's first size, 640x480
            old = struct.pack("<4sI", bytes((0xC7, 0x44, 0x24, size)), {0x28: 640, 0x2C: 480}[size])
            PF.patch(d, va, old.hex(" "), old[:4] + struct.pack("<I", v))
        open(EXE, "wb").write(d)
    kept = gametexts.install(build, T.GAME)
    try:
        for part in args[2:] or ["menu", "race", "two", "fail"]:
            for lang in (P.TEXTS if part == "langs" else [None]):
                print("-- %s %s" % (part, lang or ""), flush=True)
                clean()
                T.restore()
                if lang:
                    gametexts.set_language(os.path.join(T.GAME, "settings.dat"), lang)
                g = G.Game(EXE)
                try:
                    g.write(C.MOUSE_INJ, struct.pack("<3f", 0.0, 0.0, 0.0))
                    if lang:
                        time.sleep(0.5)
                        window(g, "hint_" + lang)
                        check("%s: a picture" % lang, press(g))
                        window(g, "note_" + lang)
                    else:
                        globals()["part_" + part](g)
                finally:
                    g.kill()
    finally:
        clean()
        gametexts.restore(kept)
        if os.path.exists(EXE):
            os.remove(EXE)
    print("%d FAILED: %s" % (len(fails), "; ".join(fails)) if fails else "all ok")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
