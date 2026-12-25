"""Read only: dump the physics object (car+44h) of every car of a running race (issue #16, the
limit of 50 karts). For each car: the object's first dwords, the first entries of its table at
+10h (12 bytes each), and the object it hangs in (+24h) once, with every distinct one.

usage: karts_mem.py <exe name of the running test game, e.g. k49.exe>
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H
from karts_probe import pid_of


def dw(h, addr, n):
    return struct.unpack("<%dI" % n, H.read(h, addr, 4 * n))


def hexs(vals):
    return " ".join("%08X" % v for v in vals)


def main():
    pid = pid_of(sys.argv[1])
    if not pid:
        raise SystemExit("no single game with that exe name")
    h = H.kernel32.OpenProcess(0x0410, False, pid)
    cm = H.u32(h, 0x5E8520)
    b, e = H.u32(h, cm + 0x10), H.u32(h, cm + 0x14)
    cars = [H.u32(h, b + 4 * i) for i in range((e - b) // 4)]
    print("cars:", len(cars))
    worlds = {}
    for c in cars:
        k = H.u32(h, c + 0x304)
        obj = H.u32(h, c + 0x44)
        if not obj:
            print("kart %2d: no object" % k)
            continue
        o = dw(h, obj, 16)
        tab, n = o[4], struct.unpack_from("<HH", struct.pack("<I", o[3]))
        ents = dw(h, tab, 9) if tab else ()
        print("kart %2d obj %08X: %s | +0C words %d/%d | tab %s" % (k, obj, hexs(o[:12]), n[0], n[1], hexs(ents)))
        w = o[9]
        if w and w not in worlds:
            worlds[w] = k
    for w, k in worlds.items():
        print("world %08X (first seen at kart %d):" % (w, k))
        vals = dw(h, w, 48)
        for i in range(0, 48, 8):
            print("  +%02X %s" % (4 * i, hexs(vals[i:i + 8])))


if __name__ == "__main__":
    main()
