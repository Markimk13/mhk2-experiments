r"""karts_champ.py with "Abkürzungen" on (#47): whole championships of one or two players to the trophy page, all of that
tool's checks, and which computer karts took which shortcut.

usage: route_champ.py <build dir> <out dir> <karts> <planners hex> [--off] [karts_champ.py's arguments]
"""
import os
import struct
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness as H          # noqa: E402
import karts_champ as K      # noqa: E402

TRACKS = ("Moorhuhn X", "Winter", "Insel", "Ägypten", "Fabrik", "Bergwerk", "Burg", "Sumpf")
CTL, C_RT = 0x1F4, 0xCC


def watch(g, seen, stop):
    """{(track, number of the route's points): entries}, polled: a route lasts seconds"""
    on = {}
    while not stop.is_set():
        try:
            cm = g.u32(K.E.CARS)
            b, e = g.u32(cm + 0x10), g.u32(cm + 0x14)
            for car in struct.unpack("<%dI" % ((e - b) // 4), g.read(b, e - b)) if 0 < e - b <= 400 else ():
                ctl = g.u32(car + CTL)
                rt = g.u32(ctl + C_RT) if ctl else 0
                if rt and on.get(car, 0) != rt and 0x400000 < rt < 0x1000000:
                    track, points = g.read(rt, 2)
                    if track < 8:
                        seen[(track, points)] = seen.get((track, points), 0) + 1
                on[car] = rt
        except (OSError, struct.error):
            pass
        time.sleep(0.25)


def main():
    off = "--off" in sys.argv
    sys.argv = [a for a in sys.argv if a != "--off"]
    real = K.Km.__init__

    def init(self, g, base, karts):
        real(self, g, base, karts)
        g.write(g.gp + K.P.ROUTES_VALUE, struct.pack("<2I", 0 if off else 1, K.P.ROUTES_MAGIC))
        self.seen, self.stop = {}, threading.Event()
        threading.Thread(target=watch, args=(g, self.seen, self.stop), daemon=True).start()
        made.append(self)

    made = []
    K.Km.__init__ = init
    try:
        return K.main()
    finally:
        for k in made:
            k.stop.set()
            print("shortcuts: " + (", ".join("%s (%d points) x%d" % (TRACKS[t], n, c) for (t, n), c in sorted(k.seen.items())) or "none"))


if __name__ == "__main__":
    sys.exit(main())
