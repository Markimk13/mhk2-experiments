"""Pictures of the page "Figuren" (issue #41) without a race: the first row selected ("An"), then
"Tempo" of the first row selected, with "Pro Figur" on; then "Gegner" with the preset "Gleich
schnell" and its explanation, and the championship page's line with it (#41 point 2). MHK2_GAME=game_en (with an English
text-20.csv) for the English page. usage: chars_page_look.py <out dir>"""
import os
import sys
import time

import classtest as C


def main(out):
    os.makedirs(out, exist_ok=True)
    C.restore()
    g = C.G.Game(C.NEW_EXE)
    try:
        C.set_i32(g, 0x10, 2)
        C.set_i32(g, C.UNLOCKED, 5)
        g.page(C.PAGE_CHAMP)
        time.sleep(0.8)
        C.press(g, "select", C.CHAMP_ITEM_OPP)
        time.sleep(0.4)
        C.set_i32(g, C.P.PERCHAR_VALUE, 1)
        g.page(C.PAGE_CHARS)
        time.sleep(0.8)
        C.press(g, "right", 2)                  # character 2 off: a "Nein" in the column
        g.shot(os.path.join(out, "chars_on.png"))
        g.write(g.menu + 0x148, (7).to_bytes(4, "little"))
        time.sleep(0.6)
        g.shot(os.path.join(out, "chars_tempo.png"))
        g.write(g.menu + 0x148, (16).to_bytes(4, "little"))
        time.sleep(0.6)
        g.shot(os.path.join(out, "chars_smart.png"))
        print("items:", C.items(g))
        C.set_i32(g, C.P.PERCHAR_VALUE, C.P.PERCHAR_ON)
        C.set_i32(g, C.P.CHARS_PRESET_VALUE, 1)                 # the preset "Gleich schnell"
        g.page(C.PAGE_OPP)
        time.sleep(0.8)
        g.write(g.menu + 0x148, (2).to_bytes(4, "little"))
        time.sleep(0.6)
        g.shot(os.path.join(out, "gegner_preset.png"))
        print("items:", C.items(g))
        g.page(C.PAGE_CHAMP)
        time.sleep(0.8)
        g.shot(os.path.join(out, "champ_preset.png"))
        print("items:", C.items(g))
    finally:
        g.kill()


if __name__ == "__main__":
    main(sys.argv[1])
