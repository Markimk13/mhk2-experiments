"""The game's upload of a phantom is dead: no window, no connection (UPLOAD_DEAD, 1.14)."""
import re
import unittest

import helpers
from mhk2patch.consts import UPLOAD_BACK, UPLOAD_DEAD, UPLOAD_SITE
from mhk2patch.payload import build_payload
from mhk2patch.sites import site_patches

WINDOW, UPLOAD, CONNECT = (va for va, *_ in UPLOAD_DEAD)


class Upload(unittest.TestCase):
    def test_sites(self):
        _, _, labels = build_payload(0x008D6000, (1.5, 1.6), (1.5, 2.0), version="1.14")
        new = {va: (orig, n) for va, orig, n, _ in site_patches(labels)}
        self.assertEqual(new[WINDOW][1], b"\xC3")                       # ret
        self.assertEqual(new[UPLOAD][1], b"\x33\xC0\xC3")               # xor eax,eax; ret: the caller clears the stack
        self.assertEqual(new[CONNECT][1], b"\x33\xC0\xC2\x10\x00")      # xor eax,eax; ret 10h: not connected
        orig, site = new[UPLOAD_SITE]
        self.assertEqual((site[0], len(orig), len(site)), (0xE9, 8, 8))
        self.assertEqual(UPLOAD_SITE + 5 + int.from_bytes(site[1:5], "little", signed=True), labels["chres_click"])
        self.assertGreater(UPLOAD_BACK, UPLOAD_SITE)


@unittest.skipUnless(helpers.original_exe(), "no original exe")
class Original(unittest.TestCase):
    """In the original exe these are the only ways there."""
    @classmethod
    def setUpClass(cls):
        cls.exe = open(helpers.original_exe(), "rb").read()

    def calls(self, target):
        return [0x400000 + m.start() for m in re.finditer(b"[\xE8\xE9]", self.exe[:0x195000])
                if (0x400000 + m.start() + 5 + int.from_bytes(self.exe[m.start() + 1:m.start() + 5], "little", signed=True)) == target]

    def test_callers(self):
        self.assertEqual(self.calls(WINDOW), [0x00421AF8])
        self.assertEqual(self.calls(UPLOAD), [0x004989DA])
        self.assertEqual(self.calls(CONNECT), [0x00497DDD, 0x004986D2])

    def test_bytes_and_connections(self):
        for va, old, _, _ in UPLOAD_DEAD:
            old = bytes.fromhex(old)
            self.assertEqual(self.exe[va - 0x400000:va - 0x400000 + len(old)], old)
        # InternetOpenA and InternetConnectA: only in HttpConnection::Connect
        for slot in (0x005955AC, 0x005955B0):
            at = [m.start() + 0x400000 for m in re.finditer(re.escape(slot.to_bytes(4, "little")), self.exe[:0x195000])]
            self.assertEqual(len(at), 1)
            self.assertTrue(CONNECT < at[0] < CONNECT + 0xE0)


if __name__ == "__main__":
    unittest.main()
