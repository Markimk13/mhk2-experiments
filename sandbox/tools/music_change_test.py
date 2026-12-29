"""The game does not crash when its music changes while the timer refills it (1.14, `music_free`).

usage: music_change_test.py <build dir> <out dir> [n]      (default: 6 race starts)

The timer's thread refills the music every 100 ms; the crash needs the music to go in just that moment. The test makes it certain: the
thread sleeps 20 ms with each piece, right before it uses the buffer again (0x489215). Then races start one after another; each start takes the
music of the menu or of the race before away. A build without the fix ends with an access violation at 0x489218.
"""
import ctypes
import os
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_flow as F
import gametexts
import ghostlib as G
import ghosttest as T

SITE, SITE_BYTES = 0x00489215, bytes.fromhex("8B 43 40 8B 30 52")       # mov eax,[ebx+40h]; mov esi,[eax]; push edx
SLEEP = 0x005952C8
K = ctypes.WinDLL("kernel32", use_last_error=True)
K.VirtualAllocEx.restype = ctypes.c_void_p
K.VirtualAllocEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_uint32]
K.OpenProcess.restype = ctypes.c_void_p
K.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
K.GetProcessId.argtypes = [ctypes.c_void_p]
K.VirtualProtectEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_void_p]
K.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_void_p]


def slow_refill(g, pid):
    """The cave: count, Sleep(20), the game's three instructions. Returns the address of the counter."""
    h = K.OpenProcess(0x1F0FFF, 0, pid)
    cave = K.VirtualAllocEx(h, None, 0x1000, 0x3000, 0x40)
    count = cave + 0x100
    code = b"\x60\xF0\xFF\x05" + struct.pack("<I", count) + b"\x6A\x14\xFF\x15" + struct.pack("<I", SLEEP) + b"\x61" + SITE_BYTES
    code += b"\xE9" + struct.pack("<i", SITE + 6 - (cave + len(code) + 5))
    old, ok = ctypes.c_uint32(), True
    ok &= bool(K.WriteProcessMemory(h, cave, code, len(code), None))
    assert g.read(SITE, 6) == SITE_BYTES
    K.VirtualProtectEx(h, SITE, 6, 0x40, ctypes.byref(old))
    ok &= bool(K.WriteProcessMemory(h, SITE, b"\xE9" + struct.pack("<i", cave - SITE - 5) + b"\x90", 6, None))
    assert ok, "write failed"
    return count


def main():
    build, out = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    os.makedirs(out, exist_ok=True)
    exe = os.path.join(T.GAME, "music_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    kept = gametexts.install(build, T.GAME)
    T.restore()
    g = G.Game(exe)
    done, seen, why = 0, 0, ""
    try:
        count = slow_refill(g, K.GetProcessId(g.h))
        time.sleep(1.0)
        F.check("the timer refills the music here", F.i32(g, count) > 0, "%d pieces" % F.i32(g, count))
        for k in range(n):
            g.start_time_trial(k % 5, k % 8)
            t0 = time.time()
            while g.race_time() < 0.5 and time.time() - t0 < 30:
                time.sleep(0.05)
            assert g.race_time() >= 0.5, "race %d does not run" % (k + 1)
            done += 1
        seen = F.i32(g, count)
    except (Exception, SystemExit) as e:                      # (the game is gone)
        why = "%s: %s" % (type(e).__name__, str(e)[:120])
    finally:
        g.kill()
        time.sleep(1.0)
        gametexts.restore(kept)
        T.restore()
    F.check("%d race starts without a crash" % n, done == n, "%d started, %d pieces %s" % (done, seen, why))
    sys.exit(0 if all(ok for _, ok in F.results) else 1)


if __name__ == "__main__":
    main()
