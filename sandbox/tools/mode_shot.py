"""A picture of the race mode page (page 4: time trial, championship, challenge, the two-player
modes) of a patcher build, to check its texts (sandbox only; no keyboard, focus or mouse).

usage: mode_shot.py <build dir> <out.png>

Uses the game folder of ghosttest (MHK2_GAME picks it, e.g. game_en for the English game data).
Makes a test build (prep_class5.py), puts the build's text-20.csv there and restores it after.
"""
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_flow as F
import classtest as C
import ghostlib as G
import ghosttest as T

P = F.P


def main():
    build, out = sys.argv[1], sys.argv[2]
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    exe = os.path.join(T.GAME, "mode_shot.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    texts = os.path.join(T.GAME, "data", "MK2", "text-20.csv")
    shutil.copyfile(texts, texts + ".bak_mode")
    shutil.copyfile(os.path.join(build, "data", "MK2", "text-20.csv"), texts)
    g = G.Game(exe)
    try:
        g.page(0)
        time.sleep(0.5)
        g.page(P.PAGE_MODE)
        time.sleep(1.0)
        print("items:", [s for _, _, s in C.items(g)])
        g.shot(out)
    finally:
        g.kill()
        time.sleep(1.0)
        shutil.copyfile(texts + ".bak_mode", texts)
        os.remove(texts + ".bak_mode")


if __name__ == "__main__":
    main()
