"""Pictures on a page of the menu (payload/pics.py, #43): the rasters of the item icons beside the game's own, and the drivers'
and tracks' pictures drawn by pic_draw. Belongs in sandbox/tools/. No keyboard, focus or mouse.
usage: menu_pics.py <out dir>      (E2E_PLANNERS as for variants_page.py)

The type and flags of the icon's raster must be those of a picture that the game itself keeps in the menu (a track's): then
the game restores both the same way when the screen is lost (Alt+Tab in full screen, which no test can do). A driver's and two
tracks' pictures are put in place of the Wurfloch's icon and photographed. Other resolutions need full screen: not tested (the
game writes the menu's scale, +158h, in every frame, so changing it there does nothing)."""
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import classtest as C
import mhk2patch.consts as Q
import variants_page as V
from mhk2patch import model as M


def main(out):
    C.restore()
    g = C.G.Game(C.NEW_EXE)
    try:
        V.setup(g)
        V.put(g, *M.var_save(list(Q.item_std_values()), bytes(Q.VAR_BLOCK), 4, V.widest(4, 5)))
        V.page(g, 4)
        time.sleep(0.4)
        pics = struct.unpack("<2I", g.read(C.km_field("km_pics"), 8))
        kind = lambda r: (g.read(r + 0x20, 1)[0], g.read(r + 0x21, 1)[0], g.read(r + 0x23, 1)[0])
        own = V.raster(g, "track_01.png")
        V.check(all(pics) and own, "both rasters there")
        print("  type, flags, format: icon %s, tile %s, the game's track picture %s" % (kind(pics[0]), kind(pics[1]), kind(own)))
        V.check(kind(pics[0])[:2] == kind(own)[:2] == kind(pics[1])[:2], "... of the same kind as the game's own")
        for name in ("character_hank.png", "track_03.png", "track_05_lock.png"):
            V.page(g, 4)
            g.write(C.km_field("km_pics"), struct.pack("<I", V.raster(g, name)))
            time.sleep(0.3)
            g.shot(os.path.join(out, name))
    finally:
        g.kill()
        C.restore()


os.makedirs(sys.argv[1], exist_ok=True)
main(sys.argv[1])
print("RESULT", "ok" if V.OK[0] else "FAIL")
sys.exit(1 if not V.OK[0] else 0)
