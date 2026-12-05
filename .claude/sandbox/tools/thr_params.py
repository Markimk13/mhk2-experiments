"""The computer karts' throttle sense (ai_thr in the patcher, 1.13): find its values in a build and
write them into a running game.

Behind the marker "THRO": on, air, wheelie, flip (dwords), then vf, t0, pz, pw, vslope, uy, tu,
pmin (floats). A spec is "k=v,...": on, air, wh, flip (0/1), vf, t0, ps, pz, vslope, uy, tu; ps is given
as the start of the pitch range and stored as pw = pz - ps.
"""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
import patch_200cc as PATCH

KEYS = ("on", "air", "wh", "flip", "vf", "t0", "ps", "pz", "vslope", "uy", "tu", "pmin")
FMT = "<4i8f"


def marker_va(exe):
    data = open(exe, "rb").read()
    off = data.find(b"THRO")
    assert off > 0 and data.find(b"THRO", off + 1) < 0, "no single THRO marker in %s" % exe
    pe = PATCH.PE(data)
    for name, rva, vsize, roff, rsize in pe.sections():
        if roff <= off < roff + rsize:
            return PATCH.IMAGE_BASE + rva + off - roff + 4, data[off + 4:off + 4 + struct.calcsize(FMT)]
    raise SystemExit("marker outside the sections")


def parse(spec):
    out = {}
    for part in filter(None, (spec or "").split(",")):
        k, v = part.split("=")
        assert k in KEYS, "unknown key %s (%s)" % (k, ", ".join(KEYS))
        out[k] = float(v)
    return out


def apply(write, exe, spec):
    """Write the values of spec (a dict from parse) over the build's defaults; returns them all."""
    va, raw = marker_va(exe)
    on, air, wh, flip, vf, t0, pz, pw, vs, uy, tu, pmin = struct.unpack(FMT, raw)
    v = {"on": on, "air": air, "wh": wh, "flip": flip, "vf": vf, "t0": t0, "ps": pz - pw, "pz": pz,
         "vslope": vs, "uy": uy, "tu": tu, "pmin": pmin}
    v.update(spec)
    write(va, struct.pack(FMT, int(v["on"]), int(v["air"]), int(v["wh"]), int(v["flip"]), v["vf"], v["t0"],
                          v["pz"], v["pz"] - v["ps"], v["vslope"], v["uy"], v["tu"], v["pmin"]))
    return v


if __name__ == "__main__":
    va, raw = marker_va(sys.argv[1])
    print("THRO values at %08X: %s" % (va, struct.unpack(FMT, raw)))
