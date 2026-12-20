"""The sites of the hole's hit sound (hole_snd, snd_skip), the set-back's end (back_end) and the drawn ball's
height (ball_y)."""
import struct
import unittest

import helpers  # noqa: F401 (sys.path)
from mhk2patch.consts import (BACK_END_ORIG, BACK_END_SITE, BALL_AGE, BALL_GEOM_RADIUS, BALL_GONE_AGE, BALL_POS_ORIG, BALL_R_MIN, BALL_POS_SITE, CAR_HIT_T, CAR_XFIELD_FLAG, HOLE_SND_ORIG, HOLE_SND_SITE,
                              SND_VOICE_ORIG, SND_VOICE_SITE)
from mhk2patch.payload import build_payload
from mhk2patch.sites import site_patches

BASE = 0x008D6000


class BackSites(unittest.TestCase):
    def test_sites(self):
        code, _, labels = build_payload(BASE, (1.5, 1.6), (1.5, 2.0), version="1.14")
        new = {va: (orig, n) for va, orig, n, _ in site_patches(labels)}
        for va, orig, label in ((HOLE_SND_SITE, HOLE_SND_ORIG, "hole_snd"), (SND_VOICE_SITE, SND_VOICE_ORIG, "snd_skip"),
                                (BACK_END_SITE, BACK_END_ORIG, "back_end"), (BALL_POS_SITE, BALL_POS_ORIG, "ball_y")):
            old, patched = new[va]
            self.assertEqual(old, bytes.fromhex(orig), label)
            self.assertEqual(patched[0], 0xE8, label)
            self.assertEqual(va + 5 + struct.unpack("<i", patched[1:5])[0], labels[label], label)
            self.assertEqual(patched[5:], b"\x90" * (len(old) - 5), label)
        # the site of snd_skip ends where 0x489592 jumps to (0x48959C), and none of its bytes is a jump target
        self.assertEqual(SND_VOICE_SITE + len(bytes.fromhex(SND_VOICE_ORIG)), 0x0048959C)
        # back_end: the game's store of animation 20, then car+268h and the X-Feld's flag (esi = car+2Ch)
        at = labels["back_end"] - BASE
        self.assertEqual(code[at:at + 10], bytes.fromhex(BACK_END_ORIG))
        self.assertEqual(code[at + 10:at + 12], b"\xC7\x86")
        self.assertEqual(struct.unpack("<I", code[at + 12:at + 16])[0], CAR_HIT_T - 0x2C)
        self.assertEqual(struct.unpack("<I", code[at + 22:at + 26])[0], CAR_XFIELD_FLAG - 0x2C)
        # drive_grip: the torque of the game's Turbodose at most
        at = labels["turbo_nose"] - BASE
        self.assertEqual(struct.unpack("<f", code[at:at + 4])[0], 5.0)
        # ball_y: the game's copy into the model first
        at = labels["ball_y"] - BASE
        self.assertEqual(code[at:at + 9], bytes.fromhex(BALL_POS_ORIG))
        # ... below 100 % the sphere's radius (geometry +4Ch), at 0 % BALL_R_MIN and the ball's end
        body = code[at:labels["ball_y_done"] - BASE + 1]
        self.assertIn(bytes.fromhex("D9 5A %02X" % BALL_GEOM_RADIUS), body)
        self.assertIn(bytes.fromhex("C7 42 %02X" % BALL_GEOM_RADIUS) + struct.pack("<f", BALL_R_MIN), body)
        self.assertIn(bytes.fromhex("C7 46 %02X" % BALL_AGE) + struct.pack("<f", BALL_GONE_AGE), body)
        self.assertEqual(body[-1], 0xC3)


if __name__ == "__main__":
    unittest.main()
