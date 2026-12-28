#!/usr/bin/env python3
"""Moorhuhn Kart 2 XXL (V1.0, build Mar 23 2004) - 200 cc, 250 cc and tuning class mod.

Adds two engine classes ("200 cc", "250 cc") next to 50 / 100 / 150 cc:

  * engine class menu gets a fourth and a fifth entry; each is locked until
    championship 2 is won in the class below (the same chain that unlocks
    100 and 150 cc)
  * kart physics: the stock classes differ in one factor (0.9 / 1.1 / 1.3) that
    lengthens the gearing. The new classes have 1.468 and 1.545 and, unlike the
    stock ones, pull harder: 1.5 and 2 times the thrust. Together that gives
    the top speed a 150 cc kart has with the siren and with the power can
  * computer karts use the 150 cc AI / target ranking settings of each level, but the game
    holds them back less: in 200 cc by half as much, in 250 cc not at all (full throttle)
  * time trial + championship highscores, phantom karts and the highscore
    browser work for the new classes
  * settings.dat keeps its format: the new records live in table slots the game
    never uses (tracks 33-64 / championships 11-20 of the 150 cc rows for
    200 cc, of the 100 cc rows for 250 cc, of the 50 cc rows for the tuning class)

And a sixth class, "Tuning", unlocked by winning championship 2 in 250 cc (hidden until then):
choosing it shows a page where gearing, pull, grip, weight, brakes, steering and downforce of
the kart, the gravity and the pace of the computer karts are set. The values are kept in
settings.dat and apply to every kart in the race. The page's top row, "Vorlage", copies built-in
presets (the five classes and eleven more) into them.

It also adds a switch "60-FPS-Fahrphysik" to the options menu (off by default).
The stock game derives the wheel springs from the length of the physics step,
so above ~100 FPS the kart sags onto its chassis: it gets slower, slippery and
hops. Switched on, the springs are always the ones the game has at 60 FPS.
Above it a second switch, "Alles freigeschaltet" (off by default): while it is on, every class,
championship and track is open; the progress won stays in settings.dat as it is.
Below it a third, "V1.1-Daten" (off by default): the game mounts data/mhk2-01.dat, the data of
the V1.1 update, only while it is on (after a restart).

Phantom karts (ghosts) work without a helper program:

  * the game races against ghosts recorded on the same PC (the stock game
    skips every phantom file that carries its own machine id)
  * a time trial run that beats the phantom of its track and class replaces it
  * new phantom files say "V1.1" when the V1.1 data (mhk2-01.dat) is loaded
  * they carry the name typed for the highscore, and the highscore
    lists show that name

usage:
    patch_200cc.py <original MHK2-XXL.exe> <output dir> [--factor F] [--pull P] [--factor-250 F] [--pull-250 P]
                                                         [--listing FILE] [--hs-version-all]
                                                         (--hs-version-all: test builds, every highscore list shows the version)
    patch_200cc.py --unlock <settings.dat>      (open 50 cc to 250 cc with both championships)
    patch_200cc.py --unlock-tuning <settings.dat>   (the same and the tuning class)
    patch_200cc.py --lock <settings.dat>        (lock 200 cc and up again)
    patch_200cc.py --physics60 on|off <settings.dat>   (same as the menu switch)
    patch_200cc.py --v11-data on|off <settings.dat>    (same as the menu switch "V1.1-Daten")
    patch_200cc.py --player-name NAME <settings.dat>   (name for new phantoms, max 12 characters)
    patch_200cc.py --debug-hud on|off <settings.dat>   (debug display in the race; no menu has it)
    patch_200cc.py --check-text FILE            (is the text file of a language complete and right?)

The output dir receives the patched MHK2-XXL.exe and a file with every text of the game
per language, data/MK2/text-de.csv, text-en.csv ... (the settings page of the game picks one).
Copy them into the game folder. Nothing is written next to the original exe.
"""
import argparse
import math
import os

# The patcher's code is the package mhk2patch beside this file (its __init__.py lists the
# modules). Every public name of those modules is also a name of this one: the sandbox tools
# and make_release.py use them as P.NAME. A name with a leading underscore needs its own line.
from mhk2patch.version import *    # noqa: F401,F403
from mhk2patch.consts import *    # noqa: F401,F403
from mhk2patch.consts.presets import _PRESET_NO    # noqa: F401
from mhk2patch.consts.extras import _ADD_EDI, _PICK, _PUSH_EDI, _PUSH_ESI    # noqa: F401
from mhk2patch.texts import *    # noqa: F401,F403
from mhk2patch.game_texts import *    # noqa: F401,F403
from mhk2patch.text_check import *    # noqa: F401,F403
from mhk2patch.model import *    # noqa: F401,F403
from mhk2patch.model import _draw_set, _f32    # noqa: F401
from mhk2patch.asm import *    # noqa: F401,F403
from mhk2patch.geo_driver import *    # noqa: F401,F403
from mhk2patch.hide_faces import *    # noqa: F401,F403
from mhk2patch.seam_normal import *   # noqa: F401,F403
from mhk2patch.payload import build_payload    # noqa: F401
from mhk2patch.sites import site_patches    # noqa: F401
from mhk2patch.pe import PE, patch_exe, read_file    # noqa: F401
from mhk2patch.settings import (    # noqa: F401
    debug_hud, lock, physics60, player_name, read_settings, unlock, v11_data)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("exe", nargs="?", help="original MHK2-XXL.exe")
    ap.add_argument("outdir", nargs="?", help="directory for the patched files")
    ap.add_argument("--factor", "--factor-200", type=float, default=FACTOR_200, dest="factor",
                    help="200 cc class factor (150 cc is 1.3; default %(default)s)")
    ap.add_argument("--factor-250", type=float, default=FACTOR_250, dest="factor_250",
                    help="250 cc class factor (default %(default)s)")
    ap.add_argument("--pull", "--pull-200", type=float, default=PULL_200, dest="pull",
                    help="200 cc pull: thrust and traction limit, 1 = like 150 cc (default %(default)s)")
    ap.add_argument("--pull-250", type=float, default=PULL_250, dest="pull_250",
                    help="250 cc pull (default %(default)s)")
    ap.add_argument("--check-text", metavar="FILE", help="check the text file of a language (docs/translating.md) and exit")
    ap.add_argument("--listing", help="write the assembled payload + patch list to this file")
    ap.add_argument("--unlock", metavar="SETTINGS.DAT",
                    help="open 50 cc to 250 cc with both championships in a settings.dat and exit")
    ap.add_argument("--unlock-tuning", metavar="SETTINGS.DAT",
                    help="the same, and the tuning class too")
    ap.add_argument("--lock", metavar="SETTINGS.DAT",
                    help="lock 200 cc, 250 cc and the tuning class again in a settings.dat, start the walkthrough again, and exit")
    ap.add_argument("--physics60", nargs=2, metavar=("on|off", "SETTINGS.DAT"),
                    help="set the 60 FPS physics switch in a settings.dat and exit")
    ap.add_argument("--v11-data", nargs=2, metavar=("on|off", "SETTINGS.DAT"),
                    help="set the switch 'V1.1-Daten' (mount data\\mhk2-01.dat) in a settings.dat and exit")
    ap.add_argument("--debug-hud", nargs=2, metavar=("on|off", "SETTINGS.DAT"),
                    help="set the switch of the debug display in the race (no menu has it) and exit")
    ap.add_argument("--hs-version-all", action="store_true",
                    help="test builds: every highscore entry is old (grey, with its version)")
    ap.add_argument("--crash-log", action="store_true",
                    help="test builds: write the first crashes (system exceptions) of a race to log.txt")
    ap.add_argument("--player-name", nargs=2, metavar=("NAME", "SETTINGS.DAT"),
                    help="set the name written into new phantom files and exit")
    args = ap.parse_args()
    if args.check_text:
        with open(args.check_text, "rb") as f:
            faults = file_faults(f.read(), text_file("en").encode("cp1252"))
        print("\n".join(faults) or "no faults")
        raise SystemExit(1 if faults else 0)
    if args.unlock or args.unlock_tuning:
        unlock(args.unlock or args.unlock_tuning, tuning=bool(args.unlock_tuning))
        return
    if args.lock:
        lock(args.lock)
        return
    if args.physics60:
        if args.physics60[0] not in ("on", "off"):
            ap.error("--physics60 takes on or off")
        physics60(args.physics60[1], args.physics60[0])
        return
    if args.v11_data:
        if args.v11_data[0] not in ("on", "off"):
            ap.error("--v11-data takes on or off")
        v11_data(args.v11_data[1], args.v11_data[0])
        return
    if args.debug_hud:
        if args.debug_hud[0] not in ("on", "off"):
            ap.error("--debug-hud takes on or off")
        debug_hud(args.debug_hud[1], args.debug_hud[0])
        return
    if args.player_name:
        player_name(args.player_name[1], args.player_name[0])
        return
    if not args.exe or not args.outdir:
        ap.error("need the original exe and an output directory")
    factors = (args.factor, args.factor_250)
    pulls = (args.pull, args.pull_250)
    for name, value in (("--factor", args.factor), ("--factor-250", args.factor_250),
                        ("--pull", args.pull), ("--pull-250", args.pull_250)):
        if not (math.isfinite(value) and 0.5 <= value <= 5):
            ap.error("%s must be a number from 0.5 to 5" % name)
    version = patch_version()
    patched, listing, patches = patch_exe(args.exe, factors, pulls, version, hsv_all=args.hs_version_all, crash_log=args.crash_log)
    os.makedirs(os.path.join(args.outdir, "data", "MK2"), exist_ok=True)
    exe_out = os.path.join(args.outdir, "MHK2-XXL.exe")
    if os.path.abspath(exe_out) == os.path.abspath(args.exe):
        raise SystemExit("refusing to overwrite the original exe - choose another output directory")
    open(exe_out, "wb").write(patched)
    text_files = [os.path.join(args.outdir, "data", "MK2", text_name(lang)) for lang in TEXTS]
    for lang, path in zip(TEXTS, text_files):
        open(path, "wb").write(text_file(lang, version).encode("cp1252"))
    if args.listing:
        with open(args.listing, "w", encoding="utf-8") as f:
            for va, text in listing:
                f.write("%08X: %s\n" % (va, text))
            f.write("\n")
            for va, orig, new, what in patches:
                f.write("%08X: %-32s -> %-32s ; %s\n" % (va, orig.hex(" "), new.hex(" "), what))
    print("wrote %s (version %s, %d site patches, %d listing lines, class factors %g / %g, pull %g / %g)"
          % (exe_out, version, len(patches), len(listing), factors[0], factors[1], pulls[0], pulls[1]))
    print("wrote %s" % ", ".join(text_files))
    print("planners at %08X (E2E_PLANNERS)" % patch_exe.labels["km_planners"])


if __name__ == "__main__":
    main()
