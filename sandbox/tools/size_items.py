"""Reach of item boxes and items against karts of several sizes (sandbox; no keyboard, focus or mouse).
usage: size_items.py <build dir> <out dir> [sizes] [track]

A championship race of 2 karts (so the sizes count), 150 cc; player 1 stands on the grid. An item
box, then a Fakebox the player drops, are moved beside the kart (along world x, at the kart's
height), from 3.0 units in, 0.1 at a time, until the box is taken (+68h 1 -> 0) or the kart is
hit (car+29Ch 24, the hit animation). Then pictures with the shield and with the siren on
player 1. Prints the distance per size; the game's reach at 100 %
is 1.0 for both, the patch takes it times the size."""
import os, struct, subprocess, sys, time
TOOLS = os.environ["MHK2_TOOLS"]; sys.path.insert(0, TOOLS)
import classtest as C
import kart_size_test as K
import stats_test as S
G, T, f32 = K.G, K.T, K.f32
P = S.P
argv = sys.argv[1:]
build, outdir = argv[0], argv[1]
sizes = [int(x) for x in argv[2].split(",")] if len(argv) > 2 else [100, 50, 200]
track = int(argv[3]) if len(argv) > 3 else 3
os.makedirs(outdir, exist_ok=True)
os.environ["E2E_PLANNERS"] = "%X" % C.km_field("km_planners", os.path.join(build, "MHK2-XXL.exe"))
exe = os.path.join(T.GAME, "ks_test.exe")
subprocess.run([sys.executable, os.path.join(TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"], check=True, stdout=subprocess.DEVNULL)
T.restore()
g = G.Game(exe)
out = open(os.path.join(outdir, "items.txt"), "a")

def say(line):
    print(line, flush=True); print(line, file=out, flush=True)

def steps():
    return [round(3.0 - 0.1 * k, 2) for k in range(30)]

try:
    for size in sizes:
        K.set_sizes(g, size)
        g.write(g.gp + P.KARTS_VALUE, struct.pack("<i", 2)); g.write(g.gp + P.KARTS_MARK, struct.pack("<I", P.KARTS_MAGIC))
        for i in range(4): g.write(g.gp + 0x28 + 4 * i, struct.pack("<i", track))
        g.write(g.gp + 0x48, struct.pack("<i", 0))
        g.start_time_trial(2, track, mode=1)
        cm = g.u32(0x5E8520)
        while f32(g, cm + 0x20) < 1.0:
            time.sleep(0.02)
        car = K.cars(g)[0]
        level = struct.unpack("<i", g.read(g.gp + 0x50, 4))[0]
        pos = struct.unpack("<3f", g.read(car + 0x10, 12))
        # item box
        boxes = S.find_boxes(g, level)
        box = next(iter(boxes.values()))
        home = g.read(box + 0x10, 12)
        took = None
        for d in steps():
            g.write(box + 0x68, b"\1")
            g.write(box + 0x10, struct.pack("<3f", pos[0] + d, pos[1], pos[2]))
            time.sleep(0.12)
            if not g.read(box + 0x68, 1)[0]:
                took = d
                break
        g.write(box + 0x10, home); g.write(box + 0x68, b"\1")
        # Fakebox
        time.sleep(0.5)
        g.write(car + P.CAR_HELD_POWERUP, struct.pack("<i", -1))
        before = {e[0] for e in S.entries(g) if e[0]}
        S.fire(g, car, P.PU_FAKE)
        fake = None
        t0 = time.time()
        while fake is None and time.time() - t0 < 2.0:
            fake = next((e[0] for e in S.entries(g) if e[0] and e[1] == P.PU_FAKE and e[0] not in before), None)
            time.sleep(0.01)
        hit = None
        if fake:
            for d in steps():
                if struct.unpack("<i", g.read(car + 0x29C, 4))[0] == 24:
                    hit = d + 0.1
                    break
                g.write(fake + 0x10, struct.pack("<3f", pos[0] + d, pos[1], pos[2]))
                time.sleep(0.12)
                if struct.unpack("<i", g.read(car + 0x29C, 4))[0] == 24:
                    hit = d
                    break
        g.shot(os.path.join(outdir, "items_%d.png" % size))
        # the shield, then the siren on player 1, a picture of each
        t0 = time.time()
        while struct.unpack("<i", g.read(car + 0x29C, 4))[0] == 24 and time.time() - t0 < 6:
            time.sleep(0.1)
        for kind, name in ((3, "shield"), (2, "siren")):
            S.fire(g, car, kind)
            time.sleep(0.6)
            g.shot(os.path.join(outdir, "items_%d_%s.png" % (size, name)))
            g.write(car + 0x278, struct.pack("<f", 0.01))      # its time over
            time.sleep(0.5)
        say("size %3d track %d: item box taken at %s (want %.2f), Fakebox hit at %s (want %.2f)%s" % (
            size, level, took, size / 100, hit, size / 100, "" if fake else " -- no Fakebox found"))
        g.page(0); time.sleep(1.5)
finally:
    g.kill(); T.restore()
