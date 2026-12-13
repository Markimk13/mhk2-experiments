"""Pictures of the page "Figuren" with the column "Größe" and the row "Du" (#41 point 4).

usage: chars_size_look.py <out dir>   (MHK2_GAME=game_en for English; MHK2_TOOLS = the tools folder
when the script is not in it)"""

import os, struct, sys, time

sys.path.insert(0, os.environ.get("MHK2_TOOLS") or os.path.dirname(os.path.abspath(__file__)))

import classtest as C

P = C.P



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

        C.set_i32(g, P.PERCHAR_VALUE, 1)

        g.page(C.PAGE_CHARS)

        time.sleep(0.8)

        print("items:", C.items(g))

        g.write(g.menu + 0x148, (3 * 7).to_bytes(4, "little"))     # "Größe" of character 0

        time.sleep(0.5)

        C.press(g, "left", 3 * 7)                                  # 90

        C.press(g, "left", 3 * 7)                                  # 80

        time.sleep(0.4)

        g.write(g.menu + 0x148, (3 * 7 + 3).to_bytes(4, "little"))

        time.sleep(0.4)

        for _ in range(10):

            C.press(g, "right", 3 * 7 + 3)                         # 200

        time.sleep(0.5)

        g.shot(os.path.join(out, "chars_size.png"))

        print("sizes:", struct.unpack("<8i", g.read(g.gp + P.CHAR_SIZE_VALUES, 32)))

        g.write(g.menu + 0x148, (P.CHARS_ITEM_DU).to_bytes(4, "little"))

        time.sleep(0.4)

        for _ in range(5):

            C.press(g, "left", P.CHARS_ITEM_DU)                    # 50

        time.sleep(0.5)

        g.shot(os.path.join(out, "chars_du.png"))

        print("sizes:", struct.unpack("<8i", g.read(g.gp + P.CHAR_SIZE_VALUES, 32)))

        print("items:", C.items(g))

        g.write(g.menu + 0x148, (P.CHARS_ITEM_DU + 1).to_bytes(4, "little"))   # "Zurück"

        time.sleep(0.5)

        g.shot(os.path.join(out, "chars_back.png"))

        g.write(g.menu + 0x148, (6).to_bytes(4, "little"))         # "An" of the last character

        time.sleep(0.5)

        g.shot(os.path.join(out, "chars_on.png"))

    finally:

        g.kill()



if __name__ == "__main__":

    main(sys.argv[1])

