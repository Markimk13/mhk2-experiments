"""One race with many karts and what to watch in it (issue #16): the load time, the physics
world's table of active objects, the player's engine sound, and optionally the race recorder.
Read only, next to ai_race.py (which starts the game through gameslot).

usage: karts_check.py <build dir> <out dir> <karts> [--track N] [--seconds S] [--recorder] [--profile]

- load: every new line of log.txt gets a time stamp; printed: the time from "RwPhysics::Init"
  (the race setup) to the race's "GameMK2::Init done", and the time per kart model.
- physics: [[car+44h]+24h] is the world, +48h the size of its table of active objects, +4Ch the
  objects in it (cars and moving props such as boxes and the Glibberball).
- sound: the player's engine voice is car+2E8h; +14h active, +38h the sound buffer it plays on
  (0 = silent). Printed: the share of samples with a buffer.
- --profile: every 5 ms the main thread's eip (Wow64GetThreadContext; the thread is suspended for
  that moment only), counted by function (dis.py's index) over the race's load.
- --recorder: race_recorder.py --once --data into <out>/rec; printed: rows per kart against the
  frames of the race.
"""
import argparse
import os
import shutil
import struct
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness as H
import ghosttest as T
from karts_probe import pid_of

RACE = 0x005E8520
CODE_END = 0x55F000                   # the C runtime starts here (--crt: count its functions too)


def main_thread(pid, every=False):
    """The id of the process's first thread (the game's main thread); every=True: all its threads."""
    import ctypes
    from ctypes import wintypes

    class TE(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ThreadID", wintypes.DWORD),
                    ("th32OwnerProcessID", wintypes.DWORD), ("tpBasePri", wintypes.LONG),
                    ("tpDeltaPri", wintypes.LONG), ("dwFlags", wintypes.DWORD)]
    k = ctypes.windll.kernel32
    k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    snap = k.CreateToolhelp32Snapshot(4, 0)
    te = TE()
    te.dwSize = ctypes.sizeof(TE)
    ok = k.Thread32First(wintypes.HANDLE(snap), ctypes.byref(te))
    tids = []
    while ok:
        if te.th32OwnerProcessID == pid:
            tids.append(te.th32ThreadID)
            if not every:
                break
        ok = k.Thread32Next(wintypes.HANDLE(snap), ctypes.byref(te))
    k.CloseHandle(wintypes.HANDLE(snap))
    return tids if every else (tids[0] if tids else 0)


def others(pid, samples, stop, h):
    """Every 50 ms each other thread's place (eip, or the first return address into the exe's code)
    into `samples` (time, thread id, address)."""
    import ctypes
    from ctypes import wintypes
    k = ctypes.windll.kernel32
    k.OpenThread.restype = wintypes.HANDLE
    first = main_thread(pid)
    ctx = (ctypes.c_ubyte * 0x2CC)()
    while not stop.is_set():
        for tid in main_thread(pid, every=True):
            if tid == first:
                continue
            th = k.OpenThread(0x0002 | 0x0008 | 0x0040, False, tid)
            if not th:
                continue
            ctypes.memset(ctx, 0, 0x2CC)
            struct.pack_into("<I", ctx, 0, 0x00010001)
            if k.Wow64SuspendThread(wintypes.HANDLE(th)) != 0xFFFFFFFF:
                got = k.Wow64GetThreadContext(wintypes.HANDLE(th), ctx)
                k.ResumeThread(wintypes.HANDLE(th))
                if got:
                    eip, esp = struct.unpack_from("<I", ctx, 0xB8)[0], struct.unpack_from("<I", ctx, 0xC4)[0]
                    if not 0x401000 <= eip < 0x590000:
                        try:
                            stack = struct.unpack("<256I", H.read(h, esp, 1024))
                            eip = next((v for v in stack if 0x401000 <= v < 0x590000), eip)
                        except (OSError, TypeError, struct.error):
                            pass
                    samples.append((time.time(), tid, eip))
            k.CloseHandle(wintypes.HANDLE(th))
        time.sleep(0.05)


def sampler(pid, samples, stop, h=None):
    """eip of the main thread every 5 ms into `samples` (time, eip) until `stop` is set."""
    import ctypes
    from ctypes import wintypes
    k = ctypes.windll.kernel32
    k.OpenThread.restype = wintypes.HANDLE
    th = k.OpenThread(0x0002 | 0x0008 | 0x0040, False, main_thread(pid))   # suspend/resume, get context, query
    if not th:
        return
    ctx = (ctypes.c_ubyte * 0x2CC)()
    while not stop.is_set():
        ctypes.memset(ctx, 0, 0x2CC)
        struct.pack_into("<I", ctx, 0, 0x00010001)                      # WOW64_CONTEXT_CONTROL
        if k.Wow64SuspendThread(wintypes.HANDLE(th)) != 0xFFFFFFFF:
            got = k.Wow64GetThreadContext(wintypes.HANDLE(th), ctx)
            k.ResumeThread(wintypes.HANDLE(th))
            if got:
                eip, esp = struct.unpack_from("<I", ctx, 0xB8)[0], struct.unpack_from("<I", ctx, 0xC4)[0]
                caller = 0
                if not 0x401000 <= eip < 0x590000 and h:
                    try:                                    # the first return address into the exe's code
                        stack = struct.unpack("<256I", H.read(h, esp, 1024))
                        caller = next((v for v in stack if 0x401000 <= v < CODE_END), 0)   # CODE_END: past the C runtime or not
                    except (OSError, TypeError, struct.error):
                        pass
                samples.append((time.time(), caller or eip))
        time.sleep(0.005)
    k.CloseHandle(wintypes.HANDLE(th))


def release_claims():
    """ghosttest claims a game folder when imported; ai_race.py (a child) claims it again."""
    import msvcrt
    import gameslot
    for f in gameslot._held.values():
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        f.close()
    gameslot._held.clear()


def u32(h, a):
    try:
        return struct.unpack("<I", H.read(h, a, 4))[0]
    except (OSError, TypeError, struct.error):
        return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("build")
    ap.add_argument("out")
    ap.add_argument("karts", type=int)
    ap.add_argument("--track", type=int, default=0)
    ap.add_argument("--seconds", type=float, default=60.0)
    ap.add_argument("--recorder", action="store_true")
    ap.add_argument("--profile", action="store_true")
    ap.add_argument("--crt", action="store_true")
    ap.add_argument("--shots", default="", help="race seconds for pictures of the game window, e.g. 2,8")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    global CODE_END
    if a.crt:
        CODE_END = 0x590000
    name = "kchk%d.exe" % a.karts
    exe = os.path.join(T.GAME, name)
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(a.build, "MHK2-XXL.exe"), exe],
                   check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    keep = texts + ".keep_kchk"
    shutil.copyfile(texts, keep)
    shutil.copyfile(os.path.join(a.build, "data", "MK2", "text-20.csv"), texts)
    rec = None
    release_claims()
    try:
        race = subprocess.Popen([sys.executable, os.path.join(HERE, "ai_race.py"), exe, os.path.join(a.out, "race"),
                                 "--karts", str(a.karts), "--track", str(a.track), "--seconds", str(a.seconds)],
                                stdout=open(os.path.join(a.out, "ai_race.log"), "w"), stderr=subprocess.STDOUT)
        pid = 0
        while not pid and race.poll() is None:
            pid = pid_of(name)
            time.sleep(0.2)
        if not pid:
            raise SystemExit("the game did not start")
        game_dir = None
        for _ in range(100):                  # gameslot may pick another game folder
            for d in ("game", "game2", "game3"):
                if os.path.exists(os.path.join(HERE, "..", d, name)) and \
                        os.path.exists(os.path.join(HERE, "..", d, "game.pid")) and \
                        open(os.path.join(HERE, "..", d, "game.pid")).read().strip() == str(pid):
                    game_dir = os.path.join(HERE, "..", d)
            if game_dir:
                break
            time.sleep(0.1)
        game_dir = game_dir or T.GAME
        log = os.path.join(game_dir, "log.txt")
        if a.recorder:
            rec = subprocess.Popen([sys.executable, os.path.join(HERE, "..", "..", "..", "tools", "race_recorder.py"),
                                    os.path.join(a.out, "rec"), "--exe", name, "--once", "--data", "--no-video",
                                    "--no-audio"], stdout=open(os.path.join(a.out, "recorder.log"), "w"),
                                   stderr=subprocess.STDOUT)
        h = H.kernel32.OpenProcess(0x0410 | 0x100000, False, pid)
        samples, osamples, stop = [], [], threading.Event()
        if a.profile:
            threading.Thread(target=sampler, args=(pid, samples, stop, h), daemon=True).start()
            threading.Thread(target=others, args=(pid, osamples, stop, h), daemon=True).start()
        stamps, seen = [], 0
        shots = sorted(float(x) for x in a.shots.split(",") if x)
        sizes, voice = [], []
        while H.kernel32.WaitForSingleObject(h, 0) != 0 and race.poll() is None:
            try:
                lines = open(log, encoding="cp1252", errors="replace").read().splitlines()
            except OSError:
                lines = []
            now = time.time()
            for line in lines[seen:]:
                stamps.append((now, line))
            seen = max(seen, len(lines))
            r = u32(h, RACE)
            if r and shots:
                try:
                    clock = struct.unpack("<f", H.read(h, r + 0x20, 4))[0]
                except (OSError, TypeError, struct.error):
                    clock = 0.0
                if clock >= shots[0]:
                    for k, (hwnd, *_rest) in enumerate(H.windows(pid)[:1]):
                        w, ht, bgra = H.capture(hwnd)
                        rgb = bytearray(w * ht * 3)
                        rgb[0::3], rgb[1::3], rgb[2::3] = bgra[2::4], bgra[1::4], bgra[0::4]
                        H.write_png(os.path.join(a.out, "race_%02d.png" % shots[0]), w, ht, bytes(rgb))
                    shots.pop(0)
            b = u32(h, r + 0x10) if r else 0
            if b:
                car = u32(h, b)
                phys = u32(h, car + 0x44)
                world = u32(h, phys + 0x24) if phys else 0
                if world:
                    sizes.append((u32(h, world + 0x48), u32(h, world + 0x4C)))
                v = u32(h, car + 0x2E8)
                if v:
                    act = (H.read(h, v + 0x14, 1) or b"\0")[0]
                    voice.append((act, u32(h, v + 0x38)))
            time.sleep(0.05)
        stop.set()
        race.wait()
    finally:
        shutil.copyfile(keep, texts)
        os.remove(keep)
    phys_t = [t for t, l in stamps if "RwPhysics::Init" in l]
    done_t = [t for t, l in stamps if "GameMK2::Init done" in l]
    kart_t = [t for t, l in stamps if "loading Clump" in l and "Karts" in l and "_LOD" not in l]
    if phys_t and len(done_t) >= 2:
        print("load: %.1f s from RwPhysics::Init to the race's GameMK2::Init done" % (done_t[-1] - phys_t[-1]))
    if len(kart_t) > 1:
        print("kart models: %d, %.2f s each (first to last %.1f s)" % (
            len(kart_t), (kart_t[-1] - kart_t[0]) / (len(kart_t) - 1), kart_t[-1] - kart_t[0]))
    if samples and phys_t and len(done_t) >= 2:
        import collections
        import dis as D
        lo, hi = phys_t[-1], done_t[-1]
        hits = collections.Counter()
        n = 0
        for t, eip in samples:
            if lo <= t <= hi:
                n += 1
                hits[eip if 0x401000 <= eip < 0x5C0000 else eip & 0xFFFF0000] += 1
        print("profile of the load: %d samples" % n)
        for fn, c in hits.most_common(15):
            print("  %08X (fn %08X) %5.1f %%" % (fn, D.func_bounds(fn)[0] if fn < 0x5C0000 else 0, 100.0 * c / n))
    if osamples and phys_t and len(done_t) >= 2:
        import collections
        lo, hi = phys_t[-1], done_t[-1]
        per = collections.defaultdict(collections.Counter)
        for t, tid, eip in osamples:
            if lo <= t <= hi:
                per[tid][eip & 0xFFFFFFF0 if eip < 0x590000 else eip & 0xFFFF0000] += 1
        for tid, c in per.items():
            print("thread %d: %s" % (tid, ", ".join("%08X %d" % kv for kv in c.most_common(4))))
    if sizes:
        print("physics: table size %s, objects min %d max %d (last %d)" % (
            sorted({s for s, _ in sizes}), min(n for _, n in sizes), max(n for _, n in sizes), sizes[-1][1]))
    if voice:
        on = [c for act, c in voice if act]
        print("engine voice: %d samples active, %.0f %% of them with a buffer" % (
            len(on), 100.0 * sum(1 for c in on if c) / max(1, len(on))))
    with open(os.path.join(a.out, "log_stamps.txt"), "w", encoding="utf-8") as f:
        t0 = stamps[0][0] if stamps else 0
        for t, l in stamps:
            f.write("%8.2f %s\n" % (t - t0, l))
    if rec:
        rec.wait(timeout=60)
        print(open(os.path.join(a.out, "recorder.log"), encoding="utf-8", errors="replace").read()[-600:])


if __name__ == "__main__":
    main()
