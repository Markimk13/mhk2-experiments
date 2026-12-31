"""Makes a real old save for old_save_open.py with the game of an old build: run it from the exported tree of that old commit (its own sandbox/tools).

usage: old_save_make.py <build dir> <out dir> <mid|none>        mid: three levels, a daily one and a saved one driven; none: no challenge yet"""
import json, os, shutil, struct, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import challenge_levels as L, challenge_tabs as TB, challenge_flow as F, stats_test as S, ghosttest as T, classtest as C, ghostlib as G
P = L.P
build, out, kind = sys.argv[1:4]
F.use_words(build); L.LAB.update(F.labels(build)); L.LAB_BUILD[:] = [build]
os.makedirs(out, exist_ok=True)
subprocess.run([sys.executable, os.path.join(L.TOOLS, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), C.MOUSE_EXE, "60", "--mouse"], check=True)
kept = L.gametexts.install(build, T.GAME)
info = {}
try:
    T.restore(tour=True)
    g = G.Game(C.MOUSE_EXE)
    g.write(C.MOUSE_INJ, bytes(12))
    def leave():
        g.select(0); time.sleep(0.8); F.leave(g); time.sleep(0.6)
    if kind == "mid":
        L.open_level(g)
        for n in (1, 2, 3):
            L.goto(g, n); L.start(g); L.drive(g, "level %d" % n, 0.0); info["level%d" % n] = L.f32(g, P.CH_BEST); leave()
        TB.to_tab(g, P.CH_TAB_DAILY); time.sleep(0.5)
        L.start(g); L.drive(g, "daily", 0.0); info["daily"] = L.f32(g, P.CH_BEST); info["day"] = g.u32(P.CH_DAY); leave()
        F.put_pick(g, 2, 3); TB.to_tab(g, P.CH_TAB_RANDOM); time.sleep(0.5)
        L.shot(g, out, "old_random")
        F.press(g, P.CH_ITEM_SAVE, wait=0.5) if hasattr(P, "CH_ITEM_SAVE") else print("no save item", [n for n in dir(P) if "SAVE" in n])
        info["seed"] = g.u32(P.CH_SEED0)
        L.start(g, TB.first(g) + TB.NEXT); L.drive(g, "random", 0.0); info["random"] = L.f32(g, P.CH_BEST); leave()
    g.page(0); time.sleep(0.5)
    info.update(ach=S.ach_bits(g), ch=g.u32(g.gp + P.ST["ch"]), races=g.u32(g.gp + P.ST["races"]) if "races" in P.ST else 0, level=g.u32(g.gp + 0xFD08), done=g.u32(g.gp + P.TOUR_DONE))
    # the game closed the way a player closes it: "Beenden" writes the settings
    F.press(g, 4, wait=0.8)
    L.shot(g, out, "old_quit")
    for _ in range(3):
        try:
            g.menu_state(); F.press(g, 0, wait=1.0)
        except Exception as e:
            print("game closed:", type(e).__name__); break
    time.sleep(1.5)
    try: g.kill()
    except Exception: pass
    shutil.copytree(T.PH, os.path.join(out, "Phantom"), dirs_exist_ok=True)
    shutil.copyfile(os.path.join(T.GAME, "settings.dat"), os.path.join(out, "settings.dat"))
    json.dump(info, open(os.path.join(out, "info.json"), "w")); print(info, sorted(os.listdir(T.PH)))
finally:
    L.gametexts.restore(kept); T.restore()
