"""Read only: watch the physics world while a race loads (issue #16, the kart limits). Every
0.1 s, while the game runs: RwPhysics ([0x5E84FC]) and its world ([+4]), 0x80 bytes each,
printed whenever they changed.

usage: karts_world.py <exe name of the test game, e.g. k99.exe> [seconds, default 120]
"""
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H
from karts_probe import pid_of


def dump(h, addr, n=32):
    try:
        return struct.unpack("<%dI" % n, H.read(h, addr, 4 * n))
    except OSError:
        return None


def main():
    t_end = time.time() + (float(sys.argv[2]) if len(sys.argv) > 2 else 120)
    pid = 0
    while not pid and time.time() < t_end:
        pid = pid_of(sys.argv[1])
        time.sleep(0.2)
    h = H.kernel32.OpenProcess(0x0410 | 0x100000, False, pid)
    last = None
    while time.time() < t_end and H.kernel32.WaitForSingleObject(h, 0) != 0:
        phys = dump(h, 0x5E84FC, 1)
        phys = phys[0] if phys else 0
        p = dump(h, phys) if phys else None
        w = dump(h, p[1]) if p and p[1] else None
        now = (phys, p, w)
        if now != last:
            print("%.1f phys %08X" % (time.time(), phys))
            for name, v in (("phys", p), ("world", w)):
                if v:
                    for i in range(0, 32, 8):
                        print("  %s +%02X %s" % (name, 4 * i, " ".join("%08X" % x for x in v[i:i + 8])))
            last = now
        time.sleep(0.1)
    print("game ended" if H.kernel32.WaitForSingleObject(h, 0) == 0 else "time up")


if __name__ == "__main__":
    main()
