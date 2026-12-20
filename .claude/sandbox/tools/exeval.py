"""Numbers stored in the original exe. usage: exeval.py ADDR[:f|d|i] ... (hex; f is the default)"""
import json, os, struct, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
sys.path.insert(0, os.path.join(R, "tools"))
from mhk2patch.pe import PE
e = json.load(open(os.path.join(R, ".claude", "sandbox", "local.json")))["original_exe"]
d = open(e if os.path.isabs(e) else os.path.join(R, e), "rb").read()
for a in sys.argv[1:]:
    a, _, t = a.partition(":"); t = t or "f"; rva = int(a, 16) - 0x400000
    for n, rv, vs, ro, rs in PE(d).sections():
        if rv <= rva < rv + vs:
            print(a, struct.unpack_from("<" + t, d, ro + rva - rv)[0])
