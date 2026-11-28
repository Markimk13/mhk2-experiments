"""A sandbox test exe whose physics runs more steps per frame (issue #32).

usage: substep_exe.py <in.exe> <out.exe> <rate>

RwPhysics::Update (0x469060) splits a frame into n = round(dt * 60) steps (at least 1; frames under
5 ms are added to the next one): the 60 is the float at 0x59C3B4 (0x426FFFFF, 59.999996; read only
at 0x469085). This writes <rate> there, so a 60-FPS frame becomes rate / 60 steps. Use it with the
60-FPS-Fahrphysik switch (ai_race.py --physics60): without it the springs get softer with the shorter
step ([[mhk2-fps-physics-root-cause]]).
"""
import struct
import sys

OFF = 0x19C3B4          # file offset of VA 0x59C3B4 (.rdata: VA 0x595000 = file 0x195000)
ORIG = bytes.fromhex("ffff6f42")

src, dst, rate = sys.argv[1], sys.argv[2], float(sys.argv[3])
data = bytearray(open(src, "rb").read())
assert data[OFF:OFF + 4] == ORIG, "not the expected bytes at 0x59C3B4: %s" % data[OFF:OFF + 4].hex()
data[OFF:OFF + 4] = struct.pack("<f", rate)
open(dst, "wb").write(data)
print("%s: physics steps per second %g (was 60)" % (dst, rate))
