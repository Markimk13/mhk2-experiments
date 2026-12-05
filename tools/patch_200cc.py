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
  * they carry the name typed for the highscore, in the place where
    mhk2_manager keeps it, and the highscore lists show that name

usage:
    patch_200cc.py <original MHK2-XXL.exe> <output dir> [--factor F] [--pull P] [--factor-250 F] [--pull-250 P]
                                                         [--lang de|en] [--listing FILE] [--hs-version-all]
                                                         (--hs-version-all: test builds, every highscore list shows the version)
    patch_200cc.py --unlock <settings.dat>      (open 50 cc to 250 cc with both championships)
    patch_200cc.py --unlock-tuning <settings.dat>   (the same and the tuning class)
    patch_200cc.py --lock <settings.dat>        (lock 200 cc and up again)
    patch_200cc.py --physics60 on|off <settings.dat>   (same as the menu switch)
    patch_200cc.py --v11-data on|off <settings.dat>    (same as the menu switch "V1.1-Daten")
    patch_200cc.py --player-name NAME <settings.dat>   (name for new phantoms, max 12 characters)
    patch_200cc.py --debug-hud on|off <settings.dat>   (debug display in the race; no menu has it)

The output dir receives the patched MHK2-XXL.exe and data/MK2/text-20.csv
(text overrides; the game merges text-NN.csv on top of its text.csv), in German or,
with --lang en, in English (only the patch's own texts; the rest stays German).
Copy both into the game folder. Nothing is written next to the original exe.
"""
import argparse
import hashlib
import math
import os
import re
import struct
import sys

# Version: the last release is PATCH_RELEASE (tagged v<release> in the repositories). Builds in
# between carry the next release's number with "-preN" (1.10-pre5 = the fifth commit after
# release 1.9); a release has two digits, raises the second one and drops the suffix
# (make_release.py builds with release=True). After a release: set PATCH_RELEASE to it and tag
# that commit v<release>.
PATCH_RELEASE = "1.12"


def patch_version(release=False):
    """1.10-preN while working (the next release, N = commits since tag v1.9 plus the one this
    build goes into), the plain release number (1.10) with release=True. Only a checkout of the
    repository (the one with the sandbox in .claude) counts commits; a copy of this script
    anywhere else, such as the one in the release zips, builds the release number."""
    major, minor = PATCH_RELEASE.split(".")
    next_release = "%s.%d" % (major, int(minor) + 1)
    here = os.path.dirname(os.path.abspath(__file__))
    if release or not os.path.isdir(os.path.join(here, "..", ".claude", "sandbox")):
        return next_release
    import subprocess
    try:
        out = subprocess.run(["git", "rev-list", "--count", "v%s..HEAD" % PATCH_RELEASE],
                             cwd=here, capture_output=True, text=True)
        if out.returncode == 0:
            return "%s-pre%d" % (next_release, int(out.stdout.strip()) + 1)
    except OSError:
        pass
    return next_release + "-pre"


PATCH_VERSION = patch_version(release=True)   # the next release: README / CHANGELOG and the release zips' names
ORIGINAL_SHA256 = "272bfad50336ec4c"  # first 16 hex digits are enough to pin the build
ORIGINAL_SIZE = 0x224000
IMAGE_BASE = 0x400000
SECTION_NAME = b".mod200\0"
SECTION_RVA = 0x4C0000          # == SizeOfImage of the original
SECTION_RAW = ORIGINAL_SIZE     # appended at the end of the file
SECTION_SIZE = 0xF000            # 60 KB since the tuning page of 1.13 (all presets at once), 56 KB since the list of missing presets of Alle Vorlagen (52 KB since the resets of the stats and achievements, 48 KB since the two-column settings and tuning pages, 44 KB since the stats and achievements, 40 KB since the saved challenges, 36 KB since the lap table per set and track, 32 KB since the medals, 28 KB since the challenges, 24 KB since the learned driver tables, 16 KB since the geometric driver)
SIGNATURE_PREFIX = b"MHK2 200cc mod"
TXT_VERSION = 305           # the main menu's version line
# The two new classes pull harder than the stock ones (PULL: thrust and traction limit, the way
# the game's power-ups do it: siren 2.5, power can 5). The class factors (gearing) are chosen
# so that the top speed is the one a 150 cc kart has with the siren and with the power can.
PULL_200 = 1.5
PULL_250 = 2.0
FACTOR_200 = 1.468              # with PULL_200: top speed of a 150 cc kart with the siren ("blue light")
FACTOR_250 = 1.545              # with PULL_250: ... with the power can ("turbo can")

# --- tuning class (class 5) ----------------------------------------------------
# A sixth class whose values are set on menu pages of its own: seven kart values and the
# gravity. The eight values are integers in GameParameters, in a highscore entry the game
# never reaches (50 cc, track 63: the names of rank 4 and 5), with a marker in that entry's
# last "character".
TUNE_VALUES = 0x2E4C
TUNE_MARK = 0x2E7C
TUNE_MAGIC = 0x454E5554         # "TUNE"
# (minimum, maximum, step, default); the first value is the class factor in hundredths,
# the next six are percent of the chosen character's own value, the last is percent of the
# world's gravity (19.62 units/s^2)
TUNE_ROWS = (
    (50, 400, 5, 155),          # Übersetzung: gearing, like the class factor (150 cc = 1.30)
    (25, 1000, 25, 200),        # Motorkraft: pull (thrust and traction limit)
    (25, 400, 25, 100),         # Haftung: grip of the tyres, sideways and in the driving direction
    (25, 400, 25, 100),         # Gewicht: mass
    (25, 400, 25, 100),         # Bremsen: brake force
    (25, 200, 25, 100),         # Lenkung: largest steering angle
    (0, 800, 25, 100),          # Anpressdruck: downforce
    (25, 300, 25, 100),         # Schwerkraft: gravity of the physics world, for every kart and object
    (-125, 200, 25, -125),      # Gegner "Tempo": the computer karts' throttle, above 100 their pull (see AI_CATCHUP);
)                               # the lowest step is "Standard" (OPP_STANDARD), the class's own pace
KART_ROWS = 7                   # the first seven values are on the page "Kart"
PRESET_VALUES = 8               # the values of the tuning class, which a preset (built-in or own slot) holds: "Kart" and "Welt"
ROW_GRAVITY, ROW_OPP = 8, 9     # rows of the pages "Welt" and "Gegner"
# "Gegner" (patch 1.10: a page of its own behind the championship page, for every class; in 1.9 a
# page of the tuning class, and "Tempo" a value of its presets) has two rows. "Tempo" is the ninth
# value. The second row (patch 1.10): how many of the six computer karts drive the learned
# way (the geometric driver's tables, see GEO_DRIVER and .claude/notes/mhk2-computer-kart-ai.md);
# kart numbers 1..N do. Its dword follows the nine values, its line follows the nine in the rows
# table. Neither is a value of a preset, and "Am Limit" counts neither.
ROW_NEW = 10
NEW_ROW = (0, 6, 1, 0)          # (minimum, maximum, step, default)
OPP_STANDARD = TUNE_ROWS[ROW_OPP - 1][0]
assert OPP_STANDARD == TUNE_ROWS[ROW_OPP - 1][3] == -125 and -128 <= OPP_STANDARD   # geo_driver.asm (TEMPOSTD), imm8
# Computer karts: the game holds them back (throttle cap per class, rubber band, random strength
# per kart; see .claude/notes/mhk2-computer-kart-ai.md); 200 cc, 250 cc and the tuning class use
# the 150 cc row. Their throttle t becomes t + (1 - t) * g: g = 0 is the game's handicap, 1 is
# full throttle all the time, as the player has. g is "Tempo" of the page "Gegner" (percent), in
# every class (patch 1.10; in 1.9 only the tuning class had it). "Standard" there is the class's
# own g, OPP_CLASS_TEMPO: 0 from 50 to 150 cc (the game), AI_CATCHUP in 200 cc and 250 cc, and
# 100 % in the tuning class. It goes further down: below 0 the throttle is t * (1 + g)
# (-100 %: none above speed 10; below it the game gives full throttle, so they creep at 10).
# More than full throttle does nothing (tried with 1.5 and 2.0 on 2026-11-22: the game caps it),
# so above 100 % the computer karts get full throttle and Tempo / 100 times the pull instead
# (thrust and traction limit, on top of the class's pull and power-ups); the player's kart does not.
AI_CATCHUP = (0.5, 1.0)
OPP_CLASS_TEMPO = (0, 0, 0) + tuple(int(round(100 * g)) for g in AI_CATCHUP) + (100,)
# A computer kart that holds a power-up fires it when rand(800) is 0, checked at every update of
# its controller, i.e. every frame: on average after 13 s at 60 FPS, but after 4 s at 200 FPS.
# The patch scales the 800 by the frame time, so it is 800 at 60 FPS and the chance per second is
# the same at any frame rate (measured at 200 FPS before: 21 to 23 uses per minute against 12, and
# far more karts standing frozen after a hit).
AI_ITEM_UPDATES = 800           # the game's number, meant for 60 updates per second
# value number -> offsets in the Car object that it scales (see .claude/notes/mhk2-kart-parameters.md)
TUNE_APPLY = ((2, 0xB8), (2, 0xBC),                              # lateral friction front / rear
              (2, 0xC0), (2, 0xC4), (2, 0xC8), (2, 0xCC),        # roll friction (driving direction), rolling and locked
              (3, 0x60),                                         # mass
              (4, 0x110), (4, 0x114), (4, 0x118), (4, 0x11C),    # brake coefficient and maximum, front / rear
              (5, 0x18C),                                        # largest steering angle
              (6, 0x180))                                        # downforce coefficient
# The game presses a kart down with a force that grows with the square of its forward speed.
# Far beyond what the stock classes reach (much "Anpressdruck", little "Gewicht", high speed)
# one physics step no longer catches that force: the suspension starts to hammer, the kart is
# thrown into the air and, tumbling, accelerates itself without end. So in the tuning class the
# downforce stops growing at what a kart with stock weight and stock downforce has at this
# forward speed (a 250 cc kart tops out at 61). The speed that goes into the downforce is
# limited to DOWNFORCE_SPEED * sqrt(Gewicht / Anpressdruck).
# The force acts along the kart's own "down", in the air as well. While no wheel touches the
# ground the limit is DOWNFORCE_SPEED_AIR (the gearing of a 250 cc kart ends at 65, with the
# power can at 74). And a kart that is tilted by more than 60 degrees gets no downforce at
# all: on its back it would be pushed into the sky, and standing on its tail in a wheelie
# (ten times the thrust does that) it would be shoved forward faster than its engine can.
DOWNFORCE_SPEED = 120.0
DOWNFORCE_SPEED_AIR = 75.0
DOWNFORCE_UPRIGHT = 0.5         # the up axis' vertical part: cos(60 degrees)
# Gravity: RwPhysics::Init (0x468E30, at every race start) builds the physics world with
# gravity (0, -19.62, 0) and stores it at world+4Ch (world = [[[5E84FCh]+4]+4]). In the tuning
# class it is scaled right after that call.
PHYS_MANAGER = 0x005E84FC
PHYS_INIT = 0x00468E30
WORLD_GRAVITY_Y = 0x50
STOCK_GRAVITY_Y = -19.62
PAGE_TUNING = 0x1D              # menu page number (the game's own pages end at 1Ch)
PAGE_KART, PAGE_WORLD = 0x1F, 0x20
PAGE_OPTIONS = 0x01             # the settings page ("Einstellungen")
PAGE_CLASS, PAGE_CHARACTER = 8, 6
PAGE_OPP = 0x21
# Items of the tuning page: 0 "Vorlage", 1 "Kart", 2 "Welt", 3 "Zurücksetzen",
# 4 "Eigene Vorlagen", 5 "Weiter", 6 "Zurück", 7 the "Am Limit" line, 8..9 the values of the two
# groups, each under its button (the title is the last item).
# Page "Kart": items 0..6 the kart values, 7 "Zurück"; page "Welt": item 0 "Schwerkraft",
# 1 "Zurück"; page "Gegner": items 0 "Tempo", 1 "Verbesserte Gegner", 2 "Zurück". Behind "Zurück"
# each of them has the "Am Limit" line (empty on "Gegner") and then the explanation of the
# selected row. A "row" counts 0 "Vorlage", 1..10 the values.
(TUNE_ITEM_KART, TUNE_ITEM_WORLD, TUNE_ITEM_RESET, TUNE_ITEM_OWN, TUNE_ITEM_NEXT,
 TUNE_ITEM_BACK) = range(1, 7)
TUNE_Y_PRESET = 132
TUNE_ITEM_GROUPS = 8            # items 8..9: the values of "Kart", "Welt"
TUNE_Y_BUTTONS = (180, 268, 420, 454, 490, 526)        # Kart, Welt, Zurücksetzen, Eigene Vorlagen, Weiter, Zurück
TUNE_Y_GROUPS = (212, 300)                             # the values under "Kart", "Welt"
TUNE_Y0, TUNE_Y_STEP = 152, 33  # the value rows of the pages "Kart", "Welt" and "Gegner"
TUNE_X_NAMES, TUNE_X_VALUES = -425.0, 115.0   # their names (<halign right>: right edge 800 + x), values (centred at 400 + x)
TUNE_Y_BACK = 526
TUNE_Y_INFO = {"kart": 420, "world": 290, "opp": 240}     # the explanation of the selected row
# The championship page (0Ch; the game builds it anew in every frame): once the tuning class is
# unlocked it gets a button "Gegner" behind its nine items that opens that page, and a small
# line with the two values under it, as the tuning page has them under "Kart" and "Welt". For
# the room the page gets two columns (user, 2026-11-24: "image on the left, the 4 track names on
# the right ... as there will be added more Gegner settings later"): the championship row moves
# to the top, the picture to the left, the track rows to its right. Stock: the picture at
# (288, 130), 225 x 170 (the page is 800 x 600), the championship row at y 300, the tracks at
# 350, 385, 420, 455 in the middle, the line at 505, "Starte Meisterschaft" at 510.
PAGE_CHAMP = 0x0C
CHAMP_ITEMS = 9                 # 0 championship, 1..4 tracks, 5 start, 6 back, 7 the line, 8 the title
CHAMP_ITEM_START, CHAMP_ITEM_BACK, CHAMP_ITEM_OPP = 5, 6, 9      # item 10: the values under the button
CHAMP_Y_CHAMP = 126
CHAMP_PICTURE_STOCK = (288.0, 130.0, 225.0, 170.0)               # x, y, width, height
CHAMP_PICTURE = (148.0, 170.0, 225.0, 170.0)
CHAMP_X_TRACKS = 140.0          # the track rows' middle, from the middle of the page (the picture's is at -140)
CHAMP_Y_TRACKS = (177, 215, 253, 291)
CHAMP_Y_OPP, CHAMP_Y_OPP_VALUES = 356, 388
# Menu::Draw pushes the picture's rectangle (height, width, y, x) at CHAMP_RECT_HOOK; esi = menu.
CHAMP_RECT_HOOK, CHAMP_RECT_BACK = 0x004158E7, 0x004158FB
CHAMP_RECT_ORIG = "68 00 00 2A 43 68 00 00 61 43 68 00 00 02 43 68 00 00 90 43"
assert bytes.fromhex(CHAMP_RECT_ORIG) == b"".join(b"\x68" + struct.pack("<f", v) for v in reversed(CHAMP_PICTURE_STOCK))
SUB_PAGES = ((PAGE_KART, 1, ROW_GRAVITY + 1),   # (1.13: "Kart" has the eight values, "Welt" is gone)
             (PAGE_OPP, ROW_OPP, ROW_NEW + 1))   # page, first row, row behind the last
# "Am Limit": a green line on the tuning page and its two detail pages for value sets that
# are far from the defaults in a way that makes the race harder, and that the game still handles
# (patch 1.9; from 1.7 to 1.8 there were yellow warnings for three bad combinations instead).
# Near the defaults, and past what works, the line stays empty. Found in races with computer
# karts over many value sets (.claude/notes/mhk2-tuning-class.md, "Am Limit").
# Each value v of row k is turned into x = log2 of its distance from the default (Anpressdruck
# shifted by 25, so 0 % has a logarithm). Up to 1.9 "Tempo" of "Gegner" counted too (a ninth row
# and a channel "opp" times "power"); since 1.10 it is no value of the tuning class. A row gives every channel the points
# SCALE * sum(slope * max(0, side * x - knot)) over its terms (side +1: above the default,
# -1: below), rounded; the game reads these points from a table per row and grid step.
# Channel "risk" gets the products of the pairs on top (each >> shift, only where the first
# factor is positive; the second may be negative). The line shows text 1 when "push" >= PUSH_MIN and
# "risk" < RISK_HARD, text 2 when RISK_HARD <= "risk" < RISK_MAX, else nothing.
LIMIT_CHANNELS = ("risk", "push", "power", "gear", "mstab", "ustab")
LIMIT_SCALE = 32            # points per unit
UP, DOWN = 1, -1
# "risk": what the computer karts' races showed (2026-11-22/23, about 1250 races of 45 s with six computer
# karts on all eight tracks, 60 FPS; tune_sweep.py / tune_sweep_fit.py): a badness of 0 is a race
# like with the defaults, 1 one where the karts were clearly stuck, reset or in the air (airtime
# share - 0.12 over 0.25, still seconds - 5 over 25, resets - 3 over 15, added up; extra over the
# defaults on the same track). The weights are a ridge fit of that badness (tune_sweep_fit.py
# emit() writes this table), none negative except in the products: Motorkraft times "mstab" (much weight
# makes them stand up on their tails and lose the ground, downforce holds them down) and
# Übersetzung times "ustab" (downforce helps at speed).
# "push": how much harder the race gets, set by hand: faster, less grip, less steering and brakes,
# an unusual gravity or weight count; slower karts count against it.
LIMIT_POINTS = (     # per row: channel -> terms (side, knot, slope)
    {"risk": ((UP, 0, 0.41), (UP, 0.75, 0.59)),
     "push": ((UP, 0, 1.0), (DOWN, 0, -1.0)),
     "gear": ((UP, 0, 1),)},   # Übersetzung
    {"risk": ((UP, 0, 0.06), (UP, 0.75, 0.82), (DOWN, 1.5, 0.24)),
     "push": ((UP, 0, 0.5), (DOWN, 0, -0.5)),
     "power": ((UP, 0, 1),)},   # Motorkraft
    {"risk": ((UP, 0.75, 0.22), (DOWN, 0, 0.07), (DOWN, 0.75, 0.22), (DOWN, 1.5, 0.21)),
     "push": ((DOWN, 0, 1.0), (UP, 0, -0.25)),
     "mstab": ((UP, 0, -0.07),),
     "ustab": ((UP, 0, 0.01),)},   # Haftung
    {"risk": ((UP, 0, 0.37), (UP, 0.75, 0.35)),
     "push": ((UP, 0, 0.25), (DOWN, 0, 0.25)),
     "mstab": ((UP, 0, 0.1),)},   # Gewicht
    {"push": ((DOWN, 0, 0.5),)},   # Bremsen
    {"risk": ((DOWN, 0, 0.47), (DOWN, 0.75, 0.08), (DOWN, 1.5, 0.16)),
     "push": ((DOWN, 0, 0.75), (UP, 0, -0.25))},   # Lenkung
    {"risk": ((UP, 0.75, 0.05), (DOWN, 0, 0.56), (DOWN, 1.5, 0.07)),
     "push": ((DOWN, 0, 0.5), (UP, 0, -0.15)),
     "mstab": ((UP, 0, -0.02),),
     "ustab": ((UP, 0, -0.18),)},   # Anpressdruck
    {"risk": ((UP, 0.75, 0.19), (DOWN, 0.75, 0.16), (DOWN, 1.5, 0.51)),
     "push": ((UP, 0, 0.5), (DOWN, 0, 0.5))},   # Schwerkraft
)
assert len(LIMIT_POINTS) == PRESET_VALUES
LIMIT_PAIRS = (("power", "mstab", 5), ("gear", "ustab", 5))   # >> 5: / SCALE
LIMIT_PUSH_MIN = 24         # 0.75: e.g. Übersetzung 2.65, Motorkraft 575 %, Haftung 50 %
LIMIT_RISK_HARD, LIMIT_RISK_MAX = 12, 24     # races there: badness 0.26 (7 % bad) / 0.42 (15 %) / 1.5 (62 %) beyond
TXT_LIMIT = (224, 225)      # "Am Limit", "Hart am Limit", each with the points
TXT_LIMIT_LOW, TXT_LIMIT_OVER = 306, 307     # the points alone: too little challenge / too much risk
LIMIT_GREY, LIMIT_OVER_COLOR = "190 190 190 255", "255 140 90 255"
DESC_GREY = "<color 200 200 200 255>%s</color>"   # explanations of tuning values, list counts: as the version
LIMIT_COLORS = ("96 224 96 255", "40 255 40 255")
# The edit page (1.13: the page "Kart" with all eight values, user 2026-12-05: "one page for Kart
# and Welt"): items 0..7 the rows, then the buttons in two lines, Speichern, Löschen and Zurück above
# Umbenennen and Zurücksetzen (user 2026-12-05: first "put Umbenennen and Zurücksetzen one line
# above", then "swap lines 1 and 2 such that the 1st button Speichern is at top left";
# the items from left to right, because the keys step through them by number: Speichern, Umbenennen,
# Löschen, Zurücksetzen, Zurück, user 2026-12-05: "Speichern is first, so go from left to right";
# Umbenennen and Löschen are empty labels unless the values come from an own preset), the "Am Limit"
# line, the explanation, the names, the captions "Kart" and "Welt" in the left margin, the title (the
# preset's name; user 2026-12-05: without "Bearbeiten", "it just takes too much space").
EDIT_Y0, EDIT_Y_STEP, EDIT_Y_GAP = 114, 28, 8      # the rows (EDIT_Y_GAP more before "Schwerkraft")
EDIT_ITEM_SAVE, EDIT_ITEM_RENAME, EDIT_ITEM_DELETE, EDIT_ITEM_RESET, EDIT_ITEM_BACK = range(ROW_GRAVITY, ROW_GRAVITY + 5)
EDIT_Y_UPPER, EDIT_Y_LOWER = 510, 548
# Per item (in item order): its text (index in "edit_buttons"), (x, y) with an own base, (x, y) with a
# built-in one (None: an empty label). Full size, as the other pages' buttons; the lower line stands
# between the upper line's buttons.
EDIT_BUTTONS = (
    (0, (-260.0, EDIT_Y_UPPER), (-260.0, EDIT_Y_UPPER)),  # Speichern
    (1, (-160.0, EDIT_Y_LOWER), None),                    # Umbenennen
    (2, (0.0, EDIT_Y_UPPER), None),                       # Löschen
    (3, (160.0, EDIT_Y_LOWER), (0.0, EDIT_Y_LOWER)),      # Zurücksetzen
    (4, (260.0, EDIT_Y_UPPER), (260.0, EDIT_Y_UPPER)),    # Zurück
)
EDIT_X_CAPTION = -340.0
TUNE_LIMIT_ITEM = {"tuning": 7, "kart": EDIT_ITEM_BACK + 1, "world": 2, "opp": 3}      # the label's item on each page
TUNE_Y_LIMIT = {"tuning": 352, "kart": 366, "world": 220, "opp": 236}
EDIT_ITEM_CAPTIONS = TUNE_LIMIT_ITEM["kart"] + 2 + ROW_GRAVITY     # behind the names of the eight rows
EDIT_ITEM_TITLE = EDIT_ITEM_CAPTIONS + 2


def limit_x(k, v):
    """log2 distance of value v of row k from its default (see LIMIT_POINTS)."""
    d = TUNE_ROWS[k][3]
    shift = 25 if k == 6 else 0
    return math.log2((v + shift) / (d + shift))


def limit_table():
    """Points of every channel for every grid step of every row: [row][step] -> tuple."""
    tab = []
    for k, (lo, hi, step, _) in enumerate(TUNE_ROWS[:PRESET_VALUES]):
        rows = []
        for v in range(lo, hi + 1, step):
            x = limit_x(k, v)
            pts = []
            for ch in LIMIT_CHANNELS:
                terms = LIMIT_POINTS[k].get(ch, ())
                p = int(round(LIMIT_SCALE * sum(slope * max(0.0, side * x - knot) for side, knot, slope in terms)))
                pts.append(max(-128, min(127, p)))
            rows.append(tuple(pts))
        tab.append(rows)
    return tab


def tune_limit(values):
    """What the game computes: (level 0 / 1 / 2, risk, push) for the eight values (more are
    ignored); mirrors tune_limit."""
    tab = limit_table()
    ch = [0] * len(LIMIT_CHANNELS)
    for k, (lo, hi, step, _) in enumerate(TUNE_ROWS[:PRESET_VALUES]):
        idx = min(max(0, values[k] - lo) // step, (hi - lo) // step)
        for c, p in enumerate(tab[k][idx]):
            ch[c] += p
    for a, b, shift in LIMIT_PAIRS:
        pa, pb = ch[LIMIT_CHANNELS.index(a)], ch[LIMIT_CHANNELS.index(b)]
        if pa > 0:
            ch[0] += (pa * pb) >> shift
    risk, push = ch[0], ch[1]
    level = 0 if push < LIMIT_PUSH_MIN or risk >= LIMIT_RISK_MAX else 2 if risk >= LIMIT_RISK_HARD else 1
    return level, risk, push


def challenge_sets():
    """The CH_SET_COUNT sets of tuning values a challenge picks from (draw version 1)."""
    return list(CH_SETS_V1)


def challenge_draw(seed, version=1):
    """What the game draws for a seed (mirrors ch_draw): track, start, length (share of the
    path), character, the eight tuning values. Draw version 1 is the only one so far."""
    assert version == 1, version
    state = seed & 0xFFFFFFFF or 1

    def nxt():
        nonlocal state
        state ^= (state << 13) & 0xFFFFFFFF
        state ^= state >> 17
        state ^= (state << 5) & 0xFFFFFFFF
        return state
    track = nxt() % 8
    start = struct.unpack("<f", struct.pack("<f", (nxt() % 1000) * 0.001))[0]
    share = (CH_METRES_MIN + nxt() % CH_METRES_SPAN) / CH_PATHS[track]
    share = min(max(share, CH_LEN_MIN), CH_LEN_MAX)
    char = nxt() % 7
    s = nxt() % CH_SET_COUNT
    while CH_PAIR_OUT[track] >> s & 1:   # a set the computer karts drive badly on this track
        s = nxt() % CH_SET_COUNT
    return track, start, share, char, challenge_sets()[s]


def challenge_pace_cum():
    """Per track the 65 points of the cumulative lap time over the path (0 at progress 0, 1 at
    progress 1), from CH_PACE_SHAPE, as float32 (the table ch_cum_tab)."""
    out = []
    for shape in CH_PACE_SHAPE:
        total, run, cum = sum(shape), 0, []
        for j in range(65):
            cum.append(_f32(run / total))
            if j < 64:
                run += shape[j]
        out.append(cum)
    return out


def _f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


def challenge_medals(seed):
    """The gold, silver and bronze times of a draw (mirrors ch_medals): each medal a factor on
    the reference time (challenge_ref), rounded to hundredths, plus CH_MEDAL_UP hundredths."""
    track, start, share, char, _ = challenge_draw(seed)
    ref = challenge_ref(track, start, share, char, _draw_set(seed))
    return tuple((round(ref * f * 100) + CH_MEDAL_UP) / 100 for f in CH_MEDAL_FACTORS)


def challenge_ref(track, start, share, char, s):
    """The computer karts' time over a stretch: (lap time of set s on the track * share of the
    lap time over the stretch + standing loss of the set) * factor of the character."""
    cum = challenge_pace_cum()[track]

    def c(p):
        j = min(max(int(p * 64), 0), 63)
        return cum[j] + (p * 64 - j) * (cum[j + 1] - cum[j])
    e = _f32(start + share)
    part = c(e - 1.0) + 1.0 if e >= 1.0 else c(e)
    return ((part - c(start)) * CH_PACE_PAIR[track][s] + CH_PACE_LOSS[s]) * CH_PACE_CHAR[char]


def _draw_set(seed):
    """The index of the tuning set a seed draws (the set of challenge_draw)."""
    return challenge_sets().index(challenge_draw(seed)[4])


def challenge_parse_seed(text):
    """A typed seed (mirrors ch_parse): (version, seed), or None when it is no valid seed (a
    character other than a digit, a number above 2^32 - 1, an unknown version). Up to
    CH_SEED_DIGITS digits (leading zeros skipped) are a seed of version 1, a longer text is the
    version followed by the seed in CH_SEED_DIGITS digits."""
    if not all("0" <= c <= "9" for c in text):
        return None
    digits = text.lstrip("0")
    head, tail = digits[:-CH_SEED_DIGITS], digits[-CH_SEED_DIGITS:]
    version = int(head) if head else 1
    seed = int(tail) if tail else 0
    if not 1 <= version <= CH_DRAW_VERSION or seed > 0xFFFFFFFF:
        return None
    return version, seed


def challenge_seed_text(version, seed):
    """The seed as the player types it (the inverse of challenge_parse_seed)."""
    return "%d" % seed if version == 1 else "%d%0*d" % (version, CH_SEED_DIGITS, seed)


def challenge_daily_seed(day):
    return ((day * CH_DAILY_MUL) & 0xFFFFFFFF) ^ CH_DAILY_XOR


def challenge_random_seed(ticks):
    """The seed of *Zufall* from GetTickCount (mirror of `ch_update_random`)."""
    h = ticks & 0xFFFFFFFF
    for k, shift in enumerate(CH_MIX_SHIFT):
        h ^= h >> shift
        if k < len(CH_MIX_MUL):
            h = (h * CH_MIX_MUL[k]) & 0xFFFFFFFF
    return h


def challenge_date(day):
    """(day, month, year) of a day number (days since 1601-01-01), as `ch_date` computes it
    (H. Hinnant's civil_from_days, unsigned 32-bit divisions)."""
    z = day + CH_DAYS_1601_TO_0
    era, doe = divmod(z, 146097)
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1
    m = mp + 3 if mp < 10 else mp - 9
    return d, m, yoe + era * 400 + (m <= 2)


def limit_line(values, lang="de", char=0):
    """The line the tuning pages show for the eight values (with its tags, and the top speed for the
    character), as the game prints it."""
    level, risk, push = tune_limit(values)
    texts = dict(text_overrides(lang, "x", lines_only=True))
    tid = (TXT_LIMIT_OVER if risk >= LIMIT_RISK_MAX else TXT_LIMIT_LOW if push < LIMIT_PUSH_MIN
           else TXT_LIMIT[level - 1])
    return texts[tid] % (max(0, push), max(0, risk)) + texts[TXT_TOP] % top_kmh(values, char)


# Top speed (1.9, the user asked on 2026-11-23): the tuning pages and the pause page show the
# top speed the values give, in km/h (1 unit/s = 3.6 km/h). Measured on an endless straight
# (.claude/sandbox/tools/topspeed.py: about 420 runs of 60 FPS physics, all seven characters)
# and fitted by a force balance (fit error: median 1.8 %, 90 % of the sets within 6.6 %, every
# built-in preset within 2.5 %):
# - drive: the engine's torque curve (1.4 at 0 rpm, 1.0 at 2000, 0.6 at 4000, 0 at 6000) times
#   TOP_DRIVE * k * Motorkraft, at most TOP_TRACTION * Motorkraft and TOP_DRIVE_MAX, in top gear:
#   engine speed = k * speed / Übersetzung, k = 47.75 * top gear * diff ratio of the character.
# - air: TOP_AIR * speed^2.
# - the chassis on the road: once the downforce (0.5 * Anpressdruck * speed^2, the speed limited
#   as in the tuning class) and the weight (mass * 19.62 * TOP_LOAD_G * Schwerkraft) exceed
#   TOP_CAP times the weight at stock gravity, the chassis carries the rest and rubs on the
#   road: TOP_RUB + TOP_RUB_LIGHT / Gewicht + TOP_RUB_G * mass * Schwerkraft + TOP_RUB_LOAD *
#   the load above that limit. This makes the "wall" at about 61 units/s that most sets hit.
# Grip, brakes and steering made no difference. The characters differ in mass and k:
TOP_CHARS = ((20, 0.5 * 6.0), (20, 0.5 * 6.0), (17, 0.55 * 6.0), (18, 0.45 * 7.0),
             (23, 0.55 * 5.5), (17, 0.52 * 6.7), (21, 0.5 * 6.2))    # moorhuhn .. hank: mass, top gear * diff ratio
TOP_K = 47.75
TOP_DRIVE, TOP_TRACTION, TOP_DRIVE_MAX = 2.2548, 444.0, 1048.0
TOP_AIR = 0.01862
TOP_CAP, TOP_LOAD_G = 6.039, 1.0249
TOP_RUB, TOP_RUB_LIGHT, TOP_RUB_G, TOP_RUB_LOAD = 413.2, 63.8, -0.1994, 0.01078
TOP_STEPS = 20                  # bisection steps between 0 and the speed of 6000 rpm
TOP_KMH = 3.6
# With the switch "60-FPS-Fahrphysik" off the suspension is softer at high frame rates and the
# chassis rubs on the road (see the switch below). Measured 2026-11-28 at 200 FPS, the game's
# frame limit (topspeed.py --exe fps200.exe --phys off, moorhuhn, units/s against the model):
# 50 cc 27.4 / 36.1, 100 cc 33.0 / 43.3, 150 cc 36.8 / 50.1, 200 cc 46.4 / 57.3, 250 cc 47.5 /
# 61.0, 0.73 .. 0.81 of the model. The pause page shows that share with the switch off; at
# lower frame rates the kart is faster (at 60 FPS as with the switch on).
TOP_OFF_PCT = 77
TXT_TOP = 206                   # the line on the tuning pages (behind the "Am Limit" line)
# Speed in the race (1.9, the user asked on 2026-11-23): Hud::Draw (0x418EF0, ecx = the Hud,
# [Hud+4] = the player whose view it draws) prints "Runde %d/3" (text 100) at x 100, y 20 and,
# in races with opponents ([GameMode+1Ch] != 0), "Position %d" (101) at y 50, both scaled by the
# screen ([esp+20h] holds the x, [esp+10h] the y scale). Both paths meet at 0x41920D; there the
# patch adds the speed of that player's car (the CarManager's car list, |velocity| * 3.6) below.
HUD_SPEED_HOOK, HUD_SPEED_BACK = 0x0041920D, 0x00419212
HUD_GAME_MODE = 0x00403790      # returns the game mode object; +1Ch: 0 time trial, else with opponents
HUD_FONT = 0x004014E0           # the text renderer (Instance)
HUD_DRAW_TEXT = 0x00490820      # renderer->DrawText(const char*, float x, float y), thiscall
CAR_MANAGER = 0x005E8520        # CarManager*; +10h / +14h: begin and end of its car list
CAR_VELOCITY = 0x2B4
HUD_SPEED_Y = (50.0, 80.0)      # without / with the position line
TXT_SPEED = 209
# Challenges (work in progress, 2026-11-27): a time trial over a stretch of a track. A runtime
# block in the free rest of the _rwdseg page (0x885008..0x885FFF is mapped, writable and unused)
# holds the challenge; for now a test tool writes it before the race. When "active" is set:
# the grid stands at "start" (path progress, instead of the track's "start spline offset" read at
# 0x406481), the race ends when player 1 has covered "length" of progress (the lap test at
# 0x406B5A), "Runde %d/3" becomes the metres left, and the minimap shows the stretch.
CH_DATA = 0x00885100
CH_ACTIVE, CH_START, CH_LEN, CH_DONE, CH_LAST, CH_LO, CH_HI, CH_DAY, CH_METRES, CH_SEED, CH_SEED0, CH_TMP, CH_FROM = (
    CH_DATA + 4 * k for k in range(13))
# CH_ACTIVE: a challenge is drawn; GameParameters then hold its settings (CH_SWAP) and CH_SAVE the
# player's own. CH_DAY: the day of a daily challenge (days since 1601, UTC), 0 for a random one.
# CH_METRES: the metres the HUD shows last (for the tests). CH_SEED: the generator's state,
# CH_SEED0: the seed it started from (the pause page shows it for a random challenge).
# CH_FROM: the challenge page was left with "Zurück" (the race mode page then selects its button).
CH_NEWBEST = CH_DATA + 0x34    # the last daily run became the best of the day (ch_promote)
CH_CAN = CH_DATA + 0x38        # the power can of this race was given (ch_finish; ch_grid clears it)
# Every challenge race gives player 1 one power can ("Powerdose", user, 2026-11-27): the held
# power-up car+270h (-1 none) becomes 7 on the first racing frame. Car::Update fires it on the
# fire key (0x4330FA..0x433129); the car reset at the race start and restart (0x436F21) clears it.
CAR_HELD_POWERUP, POWERUP_CAN = 0x270, 7
CAR_ACTIVE_POWERUP = 0x274         # the power-up working now (Blaulicht, Schutzschild, Turbodose while on), -1: none
CH_SET = CH_DATA + 0x3C        # the index of the drawn tuning set (ch_draw)
CH_SAVE = CH_DATA + 0x40
CH_MEDALS = CH_DATA + 0x80     # three floats: the gold, silver and bronze times of the draw (ch_medals)
assert CH_SAVE + 4 * 13 <= CH_MEDALS
# Saved challenges (patch 1.12, user 2026-11-30): every challenge has a best time and a phantom
# now, not only the daily one. CH_BEST is the best time of the challenge drawn (0: none yet),
# CH_SAVED its entry in the list file STR_CHL_FILE (-1: not saved). A saved challenge is one
# entry of CHL_ENTRY bytes (CHL_FIELDS); the file grows without a limit. Phantoms: daily
# daily-<day>.mhk2 (as before), a saved random one chal-<seed>.mhk2, the random one drawn last
# chal-current.mhk2 (copied to chal-<seed>.mhk2 when it is saved after its race).
CH_BEST = CH_DATA + 0x90
CH_SAVED = CH_DATA + 0x94
CHL_TOP = CH_DATA + 0x98       # the list page: the first entry it shows (entries count newest first)
CHL_SEL = CH_DATA + 0x9C       # ... the entry selected (and drawn)
CHL_COUNT = CH_DATA + 0xA0     # ... the number of entries when the page was built
CHL_PREV = CH_DATA + 0xA4      # ... the item selected when the page was built
CH_LINES_DY = CH_DATA + 0xA8   # added to the y of the challenge's lines (the list page shows them lower)
CH_VER = CH_DATA + 0xAC        # the draw version of the challenge drawn (CH_DRAW_VERSION)
assert CH_VER + 4 <= CH_DATA + 0x100             # the update check's block follows at CH_DATA + 100h
CHL_ENTRY = 0x20
CHL_FIELDS = ("day", "seed", "best", "track", "metres", "start", "kmh", "char")   # dwords; day 0 = random, best a float
# "char" holds the draw version in its bits 8..15 (since 1.12-pre, 2026-12-01); 0 there, as in
# the entries saved before, is version 1.
CHL_VER_SHIFT = 8
STR_CHL_FILE = "data\\Phantom\\challenges.dat"
STR_CHAL_FMT = "data\\Phantom\\chal-%u.mhk2"
STR_CHAL_CUR = "data\\Phantom\\chal-current.mhk2"
PAGE_CHL = 0x23
CHL_ROWS = 6
CHL_Y_ROW0, CHL_Y_ROW_STEP = 96, 26
CHL_Y_COUNT = 252
CHL_LINES_DY = 30
CHL_Y_BUTTONS, CHL_Y_BACK = 510, 550
CHL_X_BUTTONS = (-230.0, 0.0, 230.0)          # Spielen, Löschen, Seed eingeben
# the rows' best times (user 2026-12-01: only the time in its medal's colour, not the whole row):
# a second column of labels (<halign left>: left edge at CHL_X_TIME); the rows <halign right>, right
# edge at 800 + CHL_X_ROWS (user: "make left side right-aligned"; a long first row may reach the logo)
CHL_X_ROWS, CHL_X_TIME = -210.0, 622.0
TXT_CHL_TIME = 119
CHL_ITEM_PLAY, CHL_ITEM_DELETE, CHL_ITEM_SEED, CHL_ITEM_BACK = range(CHL_ROWS, CHL_ROWS + 4)
CH_X_TOP = (-220.0, 0.0, 220.0)               # Zufall, Täglich, Gespeicherte
# The question before a delete or an overwrite (issue #22): page 26h, built for CONF_KIND. Item 0
# "Ja, löschen" / "Ja, überschreiben", item 1 "Abbrechen" (selected), then what it is about (the
# challenge's lines, or the slot and its values) and the question as the title.
PAGE_CONF = 0x26
CONF_KIND = 0x008850A0          # 1 delete the saved challenge, 2 delete the own preset, 3 overwrite it,
                                # 4 reset the stats, 5 reset the achievements (1.13), 6 reset the
                                # tuning values to their preset (1.13)
CONF_CHL, CONF_OWN_DELETE, CONF_OWN_SAVE, CONF_ST_RESET, CONF_ACH_RESET, CONF_TUNE_RESET = 1, 2, 3, 4, 5, 6
CONF_ITEM_YES, CONF_ITEM_NO = 0, 1
CONF_Y_CHL = (480, 526)         # the buttons below the challenge's lines (as on the challenge page)
CONF_Y_OWN = (290, 330)         # ... below the slot and its values (as on the page of own presets)
TXT_CONF_TITLE0 = 111           # 111..113: the question per CONF_KIND
TXT_CONF_DELETE, TXT_CONF_OVERWRITE, TXT_CONF_CANCEL = 114, 115, 116
# the resets (1.13): the two questions, "Ja, zurücksetzen", the two buttons, what each one clears
TXT_CONF_RESET_TITLE0, TXT_CONF_RESET, TXT_ST_RESET, TXT_ACH_RESET, TXT_CONF_RESET_INFO0 = 717, 719, 720, 721, 722
TXT_ACH_PRESETS = 724           # Alle Vorlagen (1.13): the explanation with the presets still to win
TXT_CH_DRAW_DATE = 725          # the challenge's lines of a daily one: with its date where a random one has its seed
TXT_CHL_SEED_BAD = 726          # the seed page's prompt after a text that is no seed
# The tuning class until it is unlocked (1.13, user 2026-12-04): the page of achievements shows its
# achievements as "?" with a hint, the highscore browser leaves out its lists
TXT_ACH_HIDDEN, TXT_ACH_HIDDEN_DESC = 727, 728
# One highscore list per built-in preset from Rakete on (1.13, issue #7): the highscore browser's
# class row names them "Tuning: <preset>"; the tuning class's own list keeps the other values
TXT_HS_TUNE_OTHER = 729         # 729: the tuning class's own list (730..743 the presets' lists up to 1.13-pre33)
TXT_HS_PRESET0 = 770            # 770..784: the presets' lists
# The tuning page's entries (1.13 redesign): a name, the loaded one in green, "(leer)" for an empty
# own column, the column headings, "Geändert", the button "Bearbeiten"
TXT_PICK, TXT_PICK_ON, TXT_PICK_NONE = 744, 745, 746
TXT_PICK_HEAD0 = 747            # 747..750 (751 free)
TXT_PICK_CHANGED, TXT_PICK_EDIT = 752, 753
# The edit page: the title (with the preset, and its "(geändert)"), the five small buttons, the note
# that every slot is taken, the captions "Kart" and "Welt"; the question before Zurücksetzen
TXT_EDIT_TITLE, TXT_EDIT_CHANGED = 754, 755
TXT_EDIT_BUTTON0 = 756          # 756..760
TXT_EDIT_FULL = 761
TXT_CONF_TUNE_TITLE, TXT_CONF_TUNE_INFO = 762, 763
TXT_EDIT_CAPTION0 = 764         # 764, 765
ACH_PRESETS_SCALE = 0.55        # (the others 0.6): 14 names take three lines
CONF_Y_RESET_INFO = 184         # the line of what a reset clears, above the buttons at CONF_Y_OWN
CH_X_BOTTOM = (-150.0, 150.0)                 # Speichern, Weiter
OWN_FLAG_SEED = 2                             # OWN_FLAG while the name page takes a seed
TXT_CH_SAVE, TXT_CH_SAVED, TXT_CH_LIST, TXT_CHL_TITLE, TXT_CHL_ROW, TXT_CHL_ROW_DAILY, TXT_CHL_EMPTY, \
    TXT_CHL_PLAY, TXT_CHL_DELETE, TXT_CHL_SEED, TXT_CHL_SEED_TITLE, TXT_CHL_SEED_PROMPT = range(188, 200)
TXT_CH_BEST_ANY, TXT_CH_BEST_ANY_NONE, TXT_CHL_COUNT, TXT_CH_DRAW_SEED = range(106, 110)
CH_SWAP = (0x10, 0x1C, 0x20, 0x4C, 0x58) + tuple(0x2E4C + 4 * k for k in range(8))   # class, mode, track,
# the 60 FPS switch, player 1's character, the eight tuning values (TUNE_VALUES)
# The menu: page 4 ("Rennmodus") gets the button "Herausforderung" as its item 3 (the game's
# label "Zwei Spieler" there becomes it, and the label comes again behind the game's items), which
# opens the challenge page 22h: "Zufall", "Täglich", "Weiter", "Zurück", and after a draw the
# lines with the challenge. "Weiter" starts the race with the game's own start (0x4122E0).
PAGE_MODE, PAGE_CH = 4, 0x22
MODE_ITEM_CH, MODE_Y_CH, MODE_Y_TWO = 3, 300, 350
TXT_TWO_PLAYERS = 284
# The two-player mode "Duell" (stock 285) is "Challenge" in the English game's text.csv, the name
# of the patch's mode: the patch names it "Duel" (user, 2026-12-02)
TXT_DUEL = 285
CH_ITEM_RANDOM, CH_ITEM_DAILY, CH_ITEM_LIST, CH_ITEM_SAVE, CH_ITEM_NEXT, CH_ITEM_BACK = range(6)
CH_Y_BUTTONS = (140, 140, 140, 480, 480, 526)   # since 1.12 three and two items side by side (CH_X_TOP, CH_X_BOTTOM)
CH_Y_LINES = (250, 310, 400, 440)    # track and driver, the values, the medals, the best time of the day
(TXT_CH_MODE, TXT_CH_TITLE, TXT_CH_RANDOM, TXT_CH_DAILY, TXT_CH_DRAW, TXT_CH_BEST,
 TXT_CH_BEST_NONE) = range(150, 157)
TXT_CH_CHAR0 = 160              # 160..166: the names of the seven characters (karts.txt order)
# The pause page in a challenge: the line with the challenge (daily with / without a best time,
# random with the seed) in place of class and switch, and the track and driver behind the values.
TXT_CH_P_DAILY, TXT_CH_P_DAILY_NONE, TXT_CH_P_RANDOM = 157, 158, 159
TXT_CH_P_DRAW = 167
# The result overlay in a challenge: "Deine Zeit: %s", then (daily) "Bestzeit: %s" or the green
# "Neue Bestzeit!".
TXT_CH_R_TIME, TXT_CH_R_BEST, TXT_CH_R_NEW = 168, 169, 170
CH_R_Y = (220, 270, 320)
CH_R_Y_BEST2 = 370              # the best time's line below a two-line medal line (silver, bronze, none: the next medal's time)
CH_R_NEW_COLOR = "<color 80 255 80 255>%s</color>"
# Medals: the challenge page (171) and the pause page (172) show the three times; the result shows
# the medal won (173..175, in this order) or "no medal" with the bronze time (176).
TXT_CH_MEDALS, TXT_CH_P_MEDALS = 171, 172
TXT_CH_R_GOLD, TXT_CH_R_NONE = 173, 176
# At the finish line the HUD shows the medal won ("Gold!!!", 127..129 for gold..bronze; nothing
# without one) big and centred, the way the two-player races show "Gewinner!!!" (stock 147, fn
# 0x418ED0 at 0x419AF6): font fields +34h / +38h = 2 while it draws. y is the text's middle, in
# units of 600 (user, 2026-12-02: "it first shows nothing, only after a few secs the result").
TXT_CH_FIN_GOLD = 127
CH_FIN_Y = 170.0
# gold, silver, bronze: saturated, so they stand out from the white text and the orange of a selected
# item (1.12; the first silver 200 205 215 looked white)
CH_MEDAL_COLORS = ("215 175 40 255", "150 175 215 255", "205 110 40 255")
TXT_TRACK0 = 400                # the game's track names
START_RACE = 0x004122E0         # Menu::StartRace (this = menu), what the game's track page calls
TIME_TEXT = 0x00411FA0          # std::string* __stdcall (std::string* out, float seconds): "mm:ss:hh"
IMP_TICKS = 0x0059514C          # GetTickCount
IMP_SYSTIME = 0x0059511C        # GetSystemTimeAsFileTime
DAY_100NS = 864000000000        # one day in FILETIME units (100 ns)
assert DAY_100NS == (DAY_100NS >> 14) << 14     # ch_today shifts by 14 before it divides
# The draw: xorshift32 from the seed (random: GetTickCount mixed by `random_seed`; daily: the
# day * 9E3779B1h xor 5EED35h), five numbers in this order: track (% 8), start (% 1000, per mille of the path),
# metres (1000 + % 601, then as a share of the path, kept in 0.3..0.7), character (% 7), set of
# tuning values (% CH_SET_COUNT). Path lengths per track measured in the game (fn 0x4437F0).
CH_PATHS = (2222.0, 1799.0, 2860.0, 3401.0, 1260.0, 2641.0, 2906.0, 2435.0)
CH_METRES_MIN, CH_METRES_SPAN = 1000, 601
CH_LEN_MIN, CH_LEN_MAX = 0.3, 0.7
CH_DAILY_MUL, CH_DAILY_XOR = 0x9E3779B1, 0x5EED35
# A random seed: the tick count through MurmurHash3's finalizer (fmix32). The tick count alone
# grew by the milliseconds between two clicks (user, 2026-12-01: "always increased by about
# 700"); fmix32 spreads it over all 2^32 seeds and stays a bijection, so every seed is reachable.
CH_MIX_MUL = (0x85EBCA6B, 0xC2B2AE35)
CH_MIX_SHIFT = (16, 13, 16)
# Draw versions (user, 2026-12-01): a seed must give the same challenge in every later build, also
# when tuning values, tracks or the *Am Limit* line change. Everything the draw reads is therefore
# frozen per version: the order and ranges of the xorshift numbers (ch_draw / challenge_draw), the
# 8 tracks and CH_PATHS, the 7 characters, CH_METRES_*, CH_LEN_*, the sets CH_SETS_V1 and the pairs
# CH_PAIR_OUT. A change of any of them is a new draw version: the old one keeps its code and
# tables, CH_DRAW_VERSION goes up. The medal tables (CH_PACE_*) are no part of it, they only move
# the medal times. A saved challenge stores its version (CHL_VER_SHIFT); a typed seed carries it
# (ch_parse): up to 10 digits are version 1, longer ones end in the 10-digit seed and begin with
# the version, e.g. 20000012345 = version 2, seed 12345.
CH_DRAW_VERSION = 1
CH_SEED_DIGITS = 10             # the digits of a seed in the long form (2^32 - 1 has 10)
CH_SET_COUNT = 64
# The 64 sets of draw version 1, frozen on 2026-12-01 (1.12-pre). They were drawn by a generator
# (random.Random(35), random values on each row's grid, gravity 50..200, kept when the tuning page
# called them "Am Limit" or "Hart am Limit" and when they were at least as fast as 150 cc with
# every driver, user 2026-11-27: "too boring otherwise"); a change of the tuning rows, the limit
# line or the top speed model changed every set, so the sets are a table now.
CH_SETS_V1 = (
    (295, 350, 175, 100, 75, 150, 300, 75), (285, 425, 75, 25, 400, 175, 425, 100),   # 0, 1
    (260, 250, 150, 75, 125, 50, 775, 200), (335, 325, 350, 50, 150, 200, 300, 75),   # 2, 3
    (345, 200, 75, 100, 325, 100, 725, 200), (355, 275, 250, 75, 400, 100, 525, 100),   # 4, 5
    (315, 375, 400, 100, 300, 175, 525, 50), (260, 300, 25, 25, 400, 150, 525, 50),   # 6, 7
    (185, 375, 50, 150, 350, 100, 250, 150), (255, 300, 100, 150, 100, 200, 350, 200),   # 8, 9
    (275, 275, 175, 150, 325, 175, 125, 75), (305, 275, 150, 150, 300, 150, 450, 200),   # 10, 11
    (245, 325, 175, 150, 375, 175, 200, 200), (190, 150, 50, 175, 300, 75, 150, 75),   # 12, 13
    (270, 300, 375, 50, 175, 75, 450, 75), (300, 225, 375, 75, 175, 100, 375, 175),   # 14, 15
    (200, 500, 75, 125, 350, 100, 625, 175), (210, 400, 375, 75, 25, 100, 700, 75),   # 16, 17
    (210, 375, 25, 75, 175, 150, 775, 75), (355, 300, 275, 50, 375, 150, 200, 175),   # 18, 19
    (245, 50, 225, 100, 25, 75, 100, 50), (400, 375, 200, 100, 325, 125, 725, 100),   # 20, 21
    (325, 375, 350, 100, 75, 75, 650, 175), (295, 300, 225, 175, 275, 100, 350, 150),   # 22, 23
    (255, 325, 275, 200, 350, 100, 775, 75), (375, 350, 175, 50, 25, 200, 300, 75),   # 24, 25
    (385, 300, 100, 150, 100, 175, 525, 75), (255, 300, 150, 25, 100, 175, 650, 100),   # 26, 27
    (310, 275, 50, 75, 225, 100, 600, 100), (175, 575, 125, 50, 400, 150, 475, 150),   # 28, 29
    (165, 500, 150, 100, 100, 75, 475, 75), (280, 400, 275, 75, 100, 125, 150, 175),   # 30, 31
    (245, 400, 100, 50, 125, 175, 150, 200), (370, 225, 50, 100, 225, 175, 325, 75),   # 32, 33
    (250, 425, 250, 125, 250, 100, 700, 75), (375, 325, 225, 125, 250, 175, 550, 125),   # 34, 35
    (355, 225, 150, 100, 275, 100, 300, 125), (215, 450, 300, 25, 100, 100, 775, 150),   # 36, 37
    (230, 525, 225, 25, 350, 200, 350, 125), (320, 375, 250, 125, 225, 175, 775, 125),   # 38, 39
    (125, 375, 50, 175, 325, 100, 150, 125), (265, 250, 50, 125, 350, 200, 450, 100),   # 40, 41
    (325, 375, 250, 25, 150, 125, 475, 50), (230, 325, 50, 75, 150, 75, 675, 50),   # 42, 43
    (365, 275, 325, 50, 325, 150, 800, 75), (310, 425, 100, 75, 275, 125, 425, 175),   # 44, 45
    (180, 550, 225, 75, 50, 175, 500, 75), (235, 250, 75, 175, 325, 100, 150, 100),   # 46, 47
    (330, 275, 150, 100, 175, 200, 175, 175), (180, 325, 150, 75, 275, 50, 650, 50),   # 48, 49
    (280, 375, 150, 50, 300, 125, 500, 125), (260, 225, 300, 50, 125, 75, 300, 100),   # 50, 51
    (220, 325, 125, 50, 25, 200, 525, 75), (185, 550, 175, 50, 300, 150, 450, 175),   # 52, 53
    (255, 275, 275, 125, 300, 75, 275, 200), (285, 425, 200, 150, 375, 125, 725, 50),   # 54, 55
    (290, 325, 100, 50, 325, 175, 375, 175), (225, 550, 175, 25, 250, 150, 700, 200),   # 56, 57
    (220, 225, 150, 175, 200, 75, 525, 150), (255, 350, 275, 50, 225, 100, 700, 50),   # 58, 59
    (225, 500, 300, 25, 125, 125, 150, 125), (350, 375, 375, 25, 100, 125, 500, 175),   # 60, 61
    (260, 425, 275, 75, 100, 125, 475, 200), (260, 400, 300, 25, 225, 200, 250, 50),   # 62, 63
)
assert len(CH_SETS_V1) == CH_SET_COUNT and len(set(CH_SETS_V1)) == CH_SET_COUNT
# Medals (bronze, silver, gold): a reference time for every draw, from pace tables measured in the
# sandbox (computer karts with the learned driver at full throttle, .claude/sandbox/tools/
# stretch_pace.py and pace_pairs.py --tables; 2026-11-28: every set on every track, 512 races with
# the 1.11-pre17 build). CH_PACE_PAIR: lap time per track and set; CH_PACE_LOSS: the standing
# start per set (seconds); CH_PACE_CHAR: factor per character; CH_PACE_SHAPE: per track the time
# of each 1/64 of the path (any unit). Up to pre17 a lap time per track times a factor per set:
# off by 3.4 % on a lap in the middle, up to 54 % (set 7 on the snow track: the karts crawl at 0.6
# of the top speed on the low-grip road, the user's seed 50270500 had no medal in reach).
# The draw skips the pairs of CH_PAIR_OUT (53 of 512): the karts crawl (below 0.8 of the track's
# usual share of the top speed) or lose their time at one spot (a stretch off the track's shape by
# more than 20 %). With the pairs in the draw, a stretch is off by 1.8 % in the middle.
# The medals are factors on the reference. The computer karts are about 30 % slower than a good
# player: the user drove the daily challenge of 2026-11-27 (Insel, 1185 m, reference 29.0 s) in
# 20.60 s without the power can and 18.12 s with it (user, 2026-11-27: "far too easy" at 0.97 /
# 1.0 / 1.1). Gold needs a good run with the can, silver a good run without it.
# The user's best runs of 12 challenges (2026-11-28, all with the can, 1 to 18 tries each,
# challenge_runs.py) took 0.87 .. 1.37 of the computer karts' time, median 1.06. One draw is far
# off: the daily of 2026-11-27 (Insel, set 24, Anpressdruck 775 %) took 0.65 with the can, 0.74
# without; four other draws on Insel took 1.03 .. 1.29, so it is the set on the track, not Insel.
# A top speed cap tried before (no medal faster than 93 / 82 / 72 % of the top speed) decided 88 %
# of the medals and missed by far: the user averaged 57 .. 115 % of the top speed.
# 0.95 / 1.05 / 1.2 until 2026-12-01 (user: "could be a little bit harder"): the 7 saved challenges
# with a best time then took 0.77 .. 0.93 (5 gold) and 1.55 / 1.58 (seeds 2 and 5, none). With
# 0.90 / 1.00 / 1.12: 2 gold, 3 silver, 2 none.
CH_MEDAL_FACTORS = (0.90, 1.00, 1.12)
# A medal of n hundredths is stored as (n + 0.99) / 100: the game's time text cuts the hundredths,
# so the medal shows n (and not n - 1 for a float a hair below), and a run wins it exactly when its
# own time shows n or less.
CH_MEDAL_UP = 0.99
# CH_PACE_PAIR: per track the lap time of each set (seconds, CH_PACE_PAIR[track][set]).
CH_PACE_PAIR = (
    (30.17, 30.79, 43.54, 31.98, 37.85, 32.52, 28.10, 44.79, 41.05, 34.06, 28.00, 33.42, 30.88,
     68.47, 35.77, 39.02, 35.16, 36.19, 42.29, 31.61, 38.25, 24.53, 30.90, 30.75, 33.33, 28.02,
     27.99, 37.33, 33.30, 38.46, 40.76, 28.36, 32.98, 37.05, 30.57, 27.28, 34.48, 34.35, 33.17,
     27.34, 50.68, 40.11, 31.58, 37.32, 31.99, 26.97, 37.70, 36.49, 30.27, 46.63, 30.89, 43.28,
     39.27, 37.25, 36.41, 27.12, 33.76, 32.85, 44.90, 33.74, 33.64, 29.57, 30.91, 34.53),
    (28.38, 30.82, 46.82, 26.82, 38.15, 31.75, 26.71, 51.91, 42.43, 33.51, 31.89, 31.14, 29.56,
     57.32, 37.21, 41.87, 36.32, 37.10, 45.09, 27.65, 45.20, 26.84, 33.48, 31.66, 33.88, 26.02,
     30.45, 33.68, 38.71, 34.63, 39.28, 27.83, 31.49, 37.92, 30.52, 26.22, 33.64, 32.65, 28.51,
     26.04, 48.94, 40.13, 27.75, 42.85, 30.17, 28.83, 33.11, 41.92, 29.53, 49.18, 30.22, 41.16,
     34.60, 33.60, 36.00, 28.19, 35.31, 28.39, 40.53, 32.06, 29.94, 28.05, 28.66, 28.82),
    (44.45, 47.71, 60.16, 47.32, 59.38, 49.57, 46.17, 62.58, 54.54, 51.33, 45.46, 50.57, 47.61,
     77.69, 54.19, 62.24, 52.20, 53.34, 57.71, 48.19, 64.57, 39.87, 45.99, 47.66, 52.82, 39.70,
     40.64, 59.21, 51.58, 58.04, 60.50, 44.05, 48.74, 54.51, 46.99, 42.00, 53.35, 53.39, 49.53,
     41.96, 68.22, 59.12, 46.22, 58.43, 52.01, 40.81, 55.08, 48.55, 46.38, 67.47, 48.41, 68.53,
     58.10, 55.40, 54.66, 43.62, 50.21, 50.23, 66.15, 51.92, 50.33, 45.17, 45.63, 51.29),
    (53.00, 55.13, 82.34, 54.43, 69.82, 58.73, 53.08, 82.91, 70.78, 59.97, 67.57, 61.23, 59.41,
     120.60, 65.92, 68.96, 61.99, 62.24, 77.17, 54.43, 74.71, 50.31, 61.17, 65.15, 62.36, 49.77,
     52.59, 65.96, 63.86, 63.49, 69.28, 52.39, 56.52, 65.39, 58.10, 52.37, 61.05, 61.06, 54.49,
     52.31, 94.26, 69.92, 53.03, 69.13, 56.76, 51.51, 63.37, 85.48, 53.43, 81.70, 54.83, 76.96,
     66.77, 63.51, 69.23, 54.06, 57.50, 55.48, 75.01, 61.09, 55.97, 50.98, 54.33, 57.01),
    (23.89, 23.92, 52.88, 25.37, 30.24, 27.90, 27.48, 28.88, 47.49, 30.96, 37.65, 28.19, 49.60,
     43.98, 30.81, 31.23, 31.24, 27.85, 28.88, 25.75, 39.69, 25.31, 70.92, 43.34, 36.53, 21.74,
     23.94, 30.02, 28.46, 28.52, 34.63, 26.03, 24.60, 33.29, 27.72, 26.66, 29.63, 26.99, 27.38,
     26.51, 44.47, 32.67, 24.60, 34.71, 27.05, 23.41, 27.80, 44.50, 28.45, 51.68, 25.38, 33.08,
     27.67, 27.79, 58.00, 25.14, 26.08, 25.63, 44.51, 28.02, 25.73, 24.23, 24.51, 26.86),
    (38.01, 37.72, 133.69, 39.69, 50.59, 42.42, 42.31, 52.55, 49.41, 43.80, 43.87, 43.79, 48.00,
     63.33, 49.62, 54.02, 47.55, 46.82, 52.08, 40.97, 55.14, 36.74, 51.67, 42.70, 46.77, 34.70,
     39.67, 45.24, 48.57, 47.44, 54.41, 36.76, 40.75, 45.43, 43.59, 36.90, 45.24, 44.16, 41.46,
     37.97, 57.38, 73.37, 37.17, 52.79, 41.07, 37.03, 47.04, 43.75, 41.38, 71.70, 40.05, 62.49,
     48.52, 46.33, 50.09, 39.13, 41.35, 40.19, 64.27, 45.49, 40.72, 36.19, 38.86, 40.94),
    (37.34, 37.41, 59.04, 36.79, 50.78, 40.13, 36.31, 49.97, 52.41, 45.64, 47.31, 41.03, 43.05,
     58.43, 45.62, 50.78, 46.40, 46.45, 50.42, 34.70, 55.34, 34.86, 40.88, 49.94, 47.28, 31.74,
     37.37, 45.02, 43.25, 49.46, 54.33, 37.90, 41.29, 43.82, 40.06, 36.59, 44.36, 44.29, 39.16,
     35.33, 59.74, 50.28, 34.78, 48.64, 36.76, 33.86, 48.38, 46.51, 38.95, 59.94, 37.40, 56.03,
     47.99, 47.81, 49.58, 37.36, 40.27, 40.79, 60.35, 42.14, 40.52, 32.71, 38.39, 39.04),
    (35.94, 36.11, 56.68, 37.91, 49.55, 41.23, 35.28, 52.13, 45.84, 40.17, 38.51, 41.51, 36.86,
     74.16, 46.46, 50.09, 42.22, 43.51, 50.11, 36.88, 48.37, 33.03, 40.45, 39.27, 43.64, 32.94,
     35.95, 46.45, 44.88, 45.90, 48.29, 35.12, 38.65, 42.78, 40.12, 34.46, 41.85, 40.95, 38.37,
     36.53, 57.56, 48.53, 36.14, 49.02, 38.96, 34.00, 44.49, 47.15, 36.00, 59.64, 38.21, 54.92,
     48.46, 47.62, 45.20, 34.32, 41.06, 38.32, 51.61, 41.55, 38.51, 34.35, 36.43, 38.79),
)
# CH_PAIR_OUT: per track the sets the draw skips (bit s = set s; pace_pairs.py OUT_SHARE, OUT_DEV).
# Part of draw version 1 (frozen 2026-12-01): new pace measurements change CH_PACE_*, never this;
# skipping other pairs is a new draw version.
CH_PAIR_OUT =(0x0000000000002000, 0x000080001050A084, 0x0000000000002000, 0x0000800000402400,
    0x04438B8241F13744, 0x000802000040B444, 0x0000000000802400, 0x0000800000002400)
assert len(CH_PACE_PAIR) == 8 and all(len(laps) == CH_SET_COUNT for laps in CH_PACE_PAIR)
assert len(CH_PAIR_OUT) == 8 and all(m < (1 << CH_SET_COUNT) - 1 for m in CH_PAIR_OUT)   # a set left on each track
CH_PACE_LOSS = (0.73, 0.49, 0.44, 0.66, 0.72, 0.71, 0.49, 0.90, 0.57, 0.81, 1.96, 0.95, 0.96, 0.73, 0.53,
    0.39, 0.36, 0.24, 0.99, 0.69, 2.93, 0.55, 0.96, 0.92, 0.00, 0.62, 1.04, 1.24, 0.83, 0.43,
    0.77, 1.11, 0.43, 0.92, 0.91, 1.19, 1.06, 0.61, 0.60, 1.03, 0.93, 1.07, 0.21, 0.82, 0.87,
    0.91, 0.43, 1.15, 0.65, 0.04, 0.35, 0.28, 0.41, 0.73, 1.16, 1.12, 0.42, 0.19, 0.54, 0.84,
    0.49, 1.35, 0.90, 0.41)
CH_PACE_CHAR = (0.988, 0.992, 1.011, 1.003, 0.983, 1.012, 1.011)
CH_PACE_SHAPE = (
    (147, 178, 176, 149, 173, 153, 164, 163, 180, 184, 156, 157, 152, 148, 146, 144, 144, 117,
     113, 121, 128, 109, 130, 145, 143, 144, 140, 109, 141, 171, 155, 154, 134, 173, 163, 165,
     175, 186, 180, 141, 149, 122, 137, 166, 220, 183, 158, 142, 165, 208, 186, 160, 134, 146,
     172, 259, 218, 182, 164, 156, 116, 153, 147, 108),
    (167, 147, 147, 181, 235, 210, 159, 168, 162, 155, 186, 256, 133, 191, 225, 162, 151, 148,
     156, 153, 166, 152, 134, 129, 137, 137, 136, 130, 125, 122, 121, 127, 130, 125, 117, 112,
     111, 89, 122, 137, 133, 132, 139, 138, 144, 155, 175, 146, 114, 155, 198, 173, 267, 190,
     155, 134, 95, 195, 188, 167, 165, 203, 221, 165),
    (115, 121, 123, 144, 156, 144, 143, 138, 135, 130, 128, 128, 141, 145, 141, 144, 130, 136,
     122, 128, 118, 135, 130, 118, 124, 136, 129, 295, 611, 163, 138, 125, 125, 125, 118, 123,
     123, 152, 513, 194, 155, 138, 131, 118, 123, 124, 127, 137, 138, 141, 156, 138, 133, 132,
     141, 152, 158, 158, 223, 252, 236, 148, 132, 125),
    (189, 149, 152, 170, 159, 146, 161, 143, 125, 128, 187, 153, 483, 172, 147, 138, 149, 316,
     202, 124, 138, 112, 157, 190, 139, 141, 129, 136, 137, 136, 136, 155, 159, 148, 138, 145,
     126, 123, 128, 163, 115, 270, 231, 168, 162, 145, 135, 143, 151, 127, 120, 112, 122, 128,
     114, 135, 135, 148, 200, 138, 124, 102, 181, 166),
    (106, 110, 105, 103, 103, 105, 104, 108, 102, 105, 163, 152, 185, 213, 291, 151, 132, 123,
     120, 185, 151, 141, 137, 123, 124, 127, 138, 126, 110, 111, 108, 107, 107, 104, 88, 98, 99,
     103, 136, 490, 194, 227, 217, 173, 116, 117, 118, 125, 129, 126, 266, 535, 432, 323, 275,
     164, 154, 137, 132, 118, 120, 115, 115, 78),
    (144, 138, 140, 173, 156, 159, 401, 193, 271, 392, 300, 159, 114, 167, 169, 152, 148, 140,
     140, 141, 137, 159, 130, 132, 123, 105, 107, 129, 115, 111, 120, 124, 127, 132, 134, 135,
     134, 127, 149, 174, 125, 172, 222, 170, 156, 149, 138, 122, 125, 127, 135, 151, 123, 142,
     134, 135, 133, 272, 203, 146, 127, 138, 137, 116),
    (137, 138, 80, 112, 151, 150, 155, 150, 154, 150, 147, 148, 145, 147, 153, 159, 156, 159,
     188, 178, 156, 145, 143, 139, 140, 134, 135, 131, 132, 153, 142, 150, 217, 299, 164, 147,
     141, 145, 141, 149, 145, 245, 190, 166, 149, 142, 135, 145, 132, 137, 145, 133, 137, 160,
     150, 147, 154, 149, 141, 147, 331, 233, 182, 145),
    (176, 231, 182, 166, 153, 135, 127, 134, 110, 129, 130, 147, 152, 142, 138, 143, 91, 111,
     153, 146, 155, 145, 151, 150, 140, 148, 191, 150, 129, 128, 146, 113, 157, 149, 190, 148,
     145, 141, 123, 150, 149, 155, 154, 143, 139, 141, 146, 142, 254, 165, 138, 126, 161, 504,
     283, 187, 169, 154, 138, 167, 141, 136, 143, 118),
)
# The best time of the day: in a highscore entry the game never reaches (50 cc, track 60).
DAILY_ENTRY = 0x234 + 59 * 0xB4     # 2BB0h: marker, day, best time (float)
DAILY_MAGIC = 0x43594144            # "DAYC"
STR_DAILY_FMT = "data\\Phantom\\daily-%d.mhk2"
CH_BAND = 0.008                 # progress around the finish drawn in its colour
# ARGB. Magenta, far from the kart dots on the minimap (red, blue, green); yellow was too close to
# the player's green (user, 2026-11-27).
CH_COLORS = {"rest": 0x60C0C0C0, "stretch": 0xFFE040FF, "finish": 0xFFFFFFFF}
CH_GRID_HOOK, CH_GRID_BACK = 0x00406481, 0x00406488
CH_FINISH_HOOK, CH_FINISH_GO, CH_FINISH_NOT = 0x00406B5A, 0x00406B67, 0x00406DD8
CH_LAPID_HOOK, CH_LAPID_BACK = 0x00419078, 0x0041907E
CH_LAPNUM_HOOK, CH_LAPNUM_BACK = 0x00419094, 0x00419099
CH_MAP_HOOK, CH_MAP_BACK = 0x00418C28, 0x00418C30
PATH_LENGTH = 0x004437F0        # TrackPath::Length (thiscall, ecx = [CarManager+1Ch]), st0 = mean of the edge splines
# A challenge is no time trial for the records: no highscore (the result pages ask 0x412A90,
# thiscall, 3 stack arguments, al = "top five"), no promotion to the track's phantom, and no
# phantom of the track at the start (both ghost loads format the file name with 0x494EB0 into a
# std::string; the challenge formats it again: an empty name, so the load finds no file).
TOP_FIVE = 0x00412A90
TOP_FIVE_CALLS = (0x00421A2F, 0x00422398)
STR_FORMAT = 0x00494EB0         # cdecl (std::string* out, const char* format, ...)
CH_GHOST_HOOKS = ((0x00409B44, "83 C4 10 C7 84 24 EC 02 00 00 2A 00 00 00", 0x294),   # race start
                  (0x00407304, "83 C4 10 C7 84 24 CC 00 00 00 06 00 00 00", 0x38))    # restart
# hook, displaced bytes, the string's offset from esp after the displaced "add esp,10h"
# The two writes of settings.dat (menu end fn 0x412100, GameMK2::Exit fn 0x4038D0): "mov ecx,esi /
# call [eax+14h]" (File::Write of the 0FD0Ch bytes); a drawn challenge is swapped out around it.
CH_SAVE_HOOKS = (0x004122BB, 0x00403B72)
CH_SAVE_ORIG = "8B CE FF 50 14"
TXT_CH_LEFT = 105               # "Noch %d m" in place of "Runde %d/3" (text 100)
# The result overlay (page 0Eh) lists laps 1..3 and the total (texts 361..364, from 0x422643 on, in
# time trials and championships; all of them end at 0x4233B5). A challenge has no laps: its own
# lines instead (TXT_CH_R_*).
CH_RESULT_HOOK, CH_RESULT_BACK, CH_RESULT_END = 0x00422643, 0x0042264A, 0x004233B5
CH_RESULT_ORIG = "53 53 E8 A6 F1 FD FF"
# The result list (page 0Fh): its three buttons, then the highscore table from 0x42351F on, the
# title "Highscore" and the end at 0x424658. A challenge skips the table.
CH_LIST_HOOK, CH_LIST_ORIG, CH_LIST_BACK, CH_LIST_END = 0x0042351F, "53 8D 84 24 60 08 00 00", 0x00423527, 0x00424658
# Hud::Draw, the best time top right: the best lap [Hud + player * 4 + 18h], read at 0x41965C.
CH_HUDBEST_HOOK, CH_HUDBEST_ORIG, CH_HUDBEST_BACK = 0x0041965C, "8B 4C 86 18 51", 0x00419661
# The phantom's driver at race start: [GameParameters + slot * 6Ch + 0A9ECh], the character in the
# header of the class's and track's phantom file (0x4099B1). A challenge's phantom always has the
# challenge's driver (the daily draw fixes it), so in a challenge it is player 1's character.
CH_GHOSTCHAR_HOOK, CH_GHOSTCHAR_ORIG = 0x004099B1, "8B AC 07 EC A9 00 00"
CH_DAYS_1601_TO_0 = 584694      # days from 1601-01-01 to the civil_from_days epoch (0000-03-01)
TXT_TOP_PAUSE = (207, 208)      # on the pause page: behind the values (tuning class), below the class line (others)


def top_speed(values, char=0):
    """Top speed in units/s for the values (gearing in hundredths, the rest in percent) and a
    character; mirrors tune_top (which computes in single precision)."""
    mass, gd = TOP_CHARS[char if 0 <= char < len(TOP_CHARS) else 0]
    k = TOP_K * gd
    s, pull, w, d, g = (values[n] * 0.01 for n in (0, 1, 3, 6, 7))
    m = mass * w
    kv = k / s
    drive = TOP_DRIVE * k * pull
    drive_cap = min(TOP_TRACTION * pull, TOP_DRIVE_MAX)
    vcl = DOWNFORCE_SPEED * math.sqrt(values[3] / values[6]) if values[6] > 0 else 1e9
    base = m * -STOCK_GRAVITY_Y * (TOP_LOAD_G * g - TOP_CAP)
    rub = TOP_RUB + TOP_RUB_LIGHT / w + TOP_RUB_G * m * g
    lo, hi = 0.0, 6000.0 / kv
    for _ in range(TOP_STEPS):
        v = (lo + hi) * 0.5
        rpm = kv * v
        t = 1.4 - 0.0002 * rpm if rpm < 4000 else 1.8 - 0.0003 * rpm
        th = min(drive * t, drive_cap)
        vd = min(v, vcl)
        over = 0.005 * values[6] * vd * vd + base
        res = TOP_AIR * v * v + (TOP_RUB_LOAD * over + rub if over > 0 else 0.0)
        if res < th:
            lo = v
        else:
            hi = v
    return lo


TOP_CONSTS = ("hundredth", "rpm_max", "drive", "traction", "drive_max", "no_limit", "downforce_speed",
              "load_g", "cap", "gravity", "rub_g", "rub_light", "rub", "downforce", "half", "rpm_mid",
              "torque_slope1", "torque_at0", "torque_slope2", "torque_at0_2", "rub_load", "air", "kmh")


def top_const(name):
    return {"hundredth": 0.01, "rpm_max": 6000.0, "drive": TOP_DRIVE, "traction": TOP_TRACTION,
            "drive_max": TOP_DRIVE_MAX, "no_limit": 1e9, "downforce_speed": DOWNFORCE_SPEED,
            "load_g": TOP_LOAD_G, "cap": TOP_CAP, "gravity": -STOCK_GRAVITY_Y, "rub_g": TOP_RUB_G,
            "rub_light": TOP_RUB_LIGHT, "rub": TOP_RUB, "downforce": 0.005, "half": 0.5,
            "rpm_mid": 4000.0, "torque_slope1": 0.0002, "torque_at0": 1.4, "torque_slope2": 0.0003,
            "torque_at0_2": 1.8, "rub_load": TOP_RUB_LOAD, "air": TOP_AIR, "kmh": TOP_KMH}[name]


def top_kmh(values, char=0):
    return int(round(top_speed(values, char) * TOP_KMH))


def top_kmh_pause(values, char=0, phys60=True):
    """The top speed on the pause page: with the switch off, TOP_OFF_PCT percent (top_text_pause)."""
    kmh = top_kmh(values, char)
    return kmh if phys60 else (kmh * TOP_OFF_PCT + 50) // 100


# Built-in presets of the "Vorlage" row: name and the eight values in the order of TUNE_ROWS.
# (Up to 1.9 a ninth value, "Tempo" of "Gegner": 50 cc -25, 100 cc and 150 cc 0, 200 cc 50,
# Hetzjagd 200, the others 100. Since 1.10 "Tempo" is set on the page "Gegner" for every class.)
# Left / right on the row copies the previous / next one into the values. The row shows the
# first preset that equals the values, or "Ungespeichert". The classes' gearing (1.468, 1.545)
# does not fit two decimals, so their copies read 1.47 and 1.55.
# Rakete, Formel 1, Rallye, Glatteis, Schwergewicht and Wahnsinn were changed in 1.9: searched
# with the "Am Limit" model and raced on all eight tracks (tune_sweep.py, preset_search.py); their
# values up to 1.8 left the computer karts stuck or reset (badness 0.4 to 1.4, see the note).
# 1.9 also dropped "Dragster" (no variant of it raced well) and added Bremsversagen, Federleicht,
# Hetzjagd and Mondrakete, found the same way. 1.13 turned Hetzjagd into "300 cc" (user
# 2026-12-05): without its Tempo 200 it was a 250 cc with 6 km/h more. 2.50 / 275 / 100 first
# (242 km/h on the flat) was too fast for the user (270 km/h in races); 2.15 / 275 / 125 is the
# middle of the two. On the flat it stops at the wall near 228 km/h; downhill the gearing counts.
TUNE_PRESETS = (
    ("50 cc",         (90, 100, 100, 100, 100, 100, 100, 100)),
    ("100 cc",        (110, 100, 100, 100, 100, 100, 100, 100)),
    ("150 cc",        (130, 100, 100, 100, 100, 100, 100, 100)),
    ("200 cc",        (147, 150, 100, 100, 100, 100, 100, 100)),
    ("250 cc",        (155, 200, 100, 100, 100, 100, 100, 100)),   # = the defaults
    ("Rakete",        (345, 325, 250, 100, 400, 200, 250, 100)),
    ("Formel 1",      (360, 300, 200, 100, 400, 200, 350, 100)),
    ("Rallye",        (180, 325, 50, 75, 100, 125, 100, 100)),
    ("Glatteis",      (155, 200, 50, 100, 75, 125, 75, 100)),
    ("Bremsversagen", (265, 250, 100, 100, 25, 100, 325, 100)),
    ("Schwergewicht", (155, 250, 100, 250, 250, 100, 200, 100)),
    ("Federgewicht",  (155, 100, 100, 50, 100, 100, 100, 100)),
    ("Federleicht",   (290, 325, 175, 25, 100, 100, 175, 150)),
    ("300 cc",        (215, 275, 125, 100, 100, 100, 100, 100)),   # 1.13: was Hetzjagd (175, 275, 150), a step above 250 cc
    ("Schnecke",      (50, 100, 100, 100, 100, 100, 100, 100)),
    ("Wahnsinn",      (315, 350, 50, 25, 25, 100, 275, 300)),
    ("Mondfahrt",     (155, 200, 100, 100, 100, 100, 100, 25)),
    ("Mondrakete",    (360, 325, 175, 100, 100, 200, 350, 50)),
    ("Jupiter",       (155, 200, 100, 100, 100, 100, 100, 250)),
    ("Maximale Energie", (400, 1000, 400, 400, 400, 200, 800, 100)),   # 1.13: every kart value at its maximum
)
TUNE_PRESET_DEFAULT = 4         # "250 cc"
# The first eight values fill the names of rank 4 and 5; "Tempo" of "Gegner" (patch 1.9) is the
# character of rank 1 (+0A0h), the marker that of rank 5 (+0B0h).
assert TUNE_VALUES + 4 * PRESET_VALUES == TUNE_MARK - 0x10 and TUNE_VALUES + 4 * len(TUNE_ROWS) <= TUNE_MARK
assert len(TUNE_ROWS) == ROW_OPP and PRESET_VALUES == ROW_GRAVITY
assert TUNE_PRESETS[TUNE_PRESET_DEFAULT][1] == tuple(row[3] for row in TUNE_ROWS[:PRESET_VALUES])
assert all(len(vals) == PRESET_VALUES for _, vals in TUNE_PRESETS)
assert all(lo <= v <= hi for _, vals in TUNE_PRESETS for v, (lo, hi, _, _) in zip(vals, TUNE_ROWS))
assert len({vals for _, vals in TUNE_PRESETS}) == len(TUNE_PRESETS)   # the row could not tell two apart
# Own presets ("Eigene Vorlagen", menu page 1Eh): eight slots in two more highscore entries the
# game never reaches (50 cc, tracks 61 and 62). A slot is the seven values as words, a word
# "filled", and a name of up to 15 characters (empty: "Eigene N"). Behind the slots: a marker,
# the slot shown on the page and the flag "the name page renames a slot".
OWN_BASE = 0x234 + 60 * 0xB4    # 2C64h
OWN_SLOT = 0x20
OWN_SLOTS = 8
OWN_FILLED, OWN_NAME = 0x0E, 0x10   # "filled" is the last value's word (up to 1.6 a word 1)
assert OWN_FILLED == 2 * (PRESET_VALUES - 1) and OWN_NAME >= 2 * PRESET_VALUES
assert TUNE_ROWS[PRESET_VALUES - 1][0] > 0      # so a filled slot never has a zero there
OWN_MARK = OWN_BASE + OWN_SLOT * OWN_SLOTS
OWN_MAGIC = 0x504E574F          # "OWNP"
OWN_CUR = OWN_MARK + 4
OWN_FLAG = OWN_MARK + 8
# Patch 1.7 added the gravity as the eighth value, where up to 1.6 the number of the preset
# copied last was kept. That number moved behind the own presets, with a marker: a save
# without it is converted once (see tune_defaults).
VALUES8_MARK = OWN_FLAG + 4
VALUES8_MAGIC = 0x544C4557      # "WELT"
TUNE_LAST = VALUES8_MARK + 4    # number of the preset copied last: where left / right count from
OLD_TUNE_LAST = TUNE_VALUES + 4 * 7
OLD_PRESETS = 14                # built-in presets up to 1.6: the own slots were numbered from there
PRESETS_18 = 16                 # ... and in 1.7 / 1.8 (a save without OPP_MARK is renumbered once)
PRESETS_19 = 19                 # ... and from 1.9 to 1.13-pre33 (a save without PRE20_MARK is renumbered once)
# Patch 1.9 added "Gegner" as the ninth value; a save without this marker gets its default once
# (up to 1.8 a character number was there).
OPP_MARK = TUNE_LAST + 4
OPP_MAGIC = 0x4E474547          # "GEGN"
INFO_SHOWN = OPP_MARK + 4       # the item whose explanation a detail page shows (-1: none yet)
# "Tempo" of the own slots in 1.9 (a slot's 20h bytes are full): eight words, then a marker.
# Unused since 1.10 ("Tempo" is no value of a preset any more); the 14h bytes stay where they are.
OWN_OPP = INFO_SHOWN + 4
OWN_OPP_MARK = OWN_OPP + 2 * OWN_SLOTS
OWN_OPP_MAGIC = 0x5350504F      # "OPPS"
# Patch 1.10 added the second row of "Gegner" behind the nine values (the character of rank 2,
# +0A4h); a save without this marker gets its default once.
NEW_VALUE = TUNE_VALUES + 4 * (ROW_NEW - 1)
NEW_MARK = OWN_OPP_MARK + 4
NEW_MAGIC = 0x4757454E          # "NEWG"
OPP_VALUE = TUNE_VALUES + 4 * (ROW_OPP - 1)
assert NEW_VALUE == 0x2E70 and OPP_VALUE == 0x2E6C      # geo_driver.asm reads them (NEWV, TEMPOV)
assert NEW_VALUE + 4 <= TUNE_MARK and ROW_NEW == len(TUNE_ROWS) + 1
# Patch 1.10 moved "Gegner" out of the tuning class: its two values apply in every class, and
# "Tempo" got the step "Standard". A save without this marker gets "Standard" once (its "Tempo"
# was the tuning class's). Whoever reads the two values checks the marker first: without it
# they are "Standard" and 0 (a save the tuning pages never saw holds character numbers there).
STD_MARK = NEW_MARK + 4
STD_MAGIC = 0x47445453          # "STDG"
assert STD_MARK == 0x2D98       # geo_driver.asm reads it (STDM, STDMAGIC)
assert STD_MARK + 4 <= TUNE_VALUES - 0x80      # entry 62 (the tuning values' entry) starts at 2DCCh
# The switch "Alles freigeschaltet" of the options menu (patch 1.10): on while this dword holds
# the magic. It only changes what the menus and the track lock read (unlock_level, unlock_test);
# the progress itself (gp+0FD08h, gp+0FD0Ch) stays as won, and a championship won while the
# switch is on still counts.
UNLOCK_MARK = STD_MARK + 4
UNLOCK_MAGIC = 0x49455246       # "FREI"
assert UNLOCK_MARK + 4 <= TUNE_VALUES - 0x80
# The switch "V1.1-Daten" of the options menu (patch 1.11): while this dword holds the magic,
# the game mounts data\mhk2-01.dat (the data of the V1.1 update, which the release zips carry);
# otherwise it skips that file. The game mounts its data files before it reads settings.dat, so
# the patch reads this dword from the file itself (v11_mount) and the switch acts after a restart.
V11_MARK = UNLOCK_MARK + 4
V11_MAGIC = 0x44313156          # "V11D"
V11_ARCHIVE = 1                 # data\mhk2-01.dat
assert V11_MARK + 4 <= TUNE_VALUES - 0x80
# The switch "Nach Updates suchen" of the options menu (patch 1.12): on unless this dword holds the
# magic, so every save starts with it on. While on, the first build of the main menu starts a
# thread that asks GitHub's API for the latest release (upd_thread); when its tag is newer than
# the patch's own release, the main menu shows a button that opens the releases page.
UPD_MARK = V11_MARK + 4
UPD_OFF_MAGIC = 0x50554F4E      # "NOUP"
assert UPD_MARK + 4 <= TUNE_VALUES - 0x80
# The debug display (1.13, user 2026-12-02): while this dword holds the magic, the race HUD of
# player 1 shows the values the race recorder records and the counters of the stats, live (dbg_hud).
# No menu sets it, only `patch_200cc.py --debug-hud on|off <settings.dat>`.
DBG_MARK = UPD_MARK + 4
DBG_MAGIC = 0x48474244          # "DBGH"
assert DBG_MARK + 4 <= TUNE_VALUES - 0x80
# 1.13 added the 20th built-in preset ("Maximale Energie"): the own slots in TUNE_LAST moved up by
# one. A save without this marker is renumbered once (tune_defaults).
PRE20_MARK = DBG_MARK + 4
PRE20_MAGIC = 0x30324550        # "PE20"
assert PRE20_MARK + 4 <= TUNE_VALUES - 0x80
PRESETS_ALL = len(TUNE_PRESETS) + OWN_SLOTS    # numbers of the "Vorlage" row: built-in, then own slots
# The tuning page since 1.13 (user 2026-12-05: "1 just for selection and seeing the values and
# another where the selected value of the 1st page can be modified, saved as Eigene Vorlage"):
# every preset at once, in four columns by kind, the classes last ("the classes 50-250cc only
# exist that they can be modified, so they should be last"). Items 0..PICK_N-1 are the entries,
# one button each; an empty own slot, and "Geändert" while the values equal a preset, are empty
# labels instead (the own column closes up). Then "Bearbeiten", "Weiter", "Zurück" in one row,
# the column headings, the values of the entry
# under the cursor, its "Am Limit" line, the title. The cursor shows an entry's values, Enter
# loads it (as the saved challenges: "otherwise I could not reach the Bearbeiten button").
PICK_CHANGED = 0xFF             # the entry "Geändert": the values equal no preset
PICK_LAST_ITEM = 0xFE           # in pick_nav: the entry selected last (PICK_LAST)
_PRESET_NO = {name: n for n, (name, _) in enumerate(TUNE_PRESETS)}
PICK_COLUMNS = (                # heading, entries
    ("own", tuple(range(len(TUNE_PRESETS), PRESETS_ALL)) + (PICK_CHANGED,)),
    ("fast", tuple(_PRESET_NO[n] for n in ("Rakete", "Formel 1", "Federleicht", "Mondrakete", "Wahnsinn",
                                           "Maximale Energie"))),
    ("feel", tuple(_PRESET_NO[n] for n in ("Rallye", "Glatteis", "Bremsversagen", "Schwergewicht", "Federgewicht",
                                           "Schnecke", "Mondfahrt", "Jupiter"))),
    ("classes", tuple(range(TUNE_PRESET_DEFAULT + 1)) + (_PRESET_NO["300 cc"],)),
)
PICK_X = (-300.0, -100.0, 100.0, 300.0)         # the columns' middles, from the middle of the page
PICK_Y_HEAD, PICK_Y0, PICK_Y_STEP = 116, 142, 24   # (the logo reaches down to about y 110 on the right)
PICK_Y_VALUES, PICK_Y_LIMIT, PICK_Y_BUTTONS = 372, 456, 525
PICK_X_BUTTONS = (-240.0, 0.0, 240.0)           # Bearbeiten, Weiter, Zurück
PICK_ENTRIES = tuple((p, c, PICK_Y0 + PICK_Y_STEP * r) for c, (_, col) in enumerate(PICK_COLUMNS)
                     for r, p in enumerate(col))
PICK_N = len(PICK_ENTRIES)
PICK_ITEM_EDIT, PICK_ITEM_NEXT, PICK_ITEM_BACK = PICK_N, PICK_N + 1, PICK_N + 2
PICK_ITEM_HEADS = PICK_N + 3    # the four headings
PICK_ITEM_VALUES = PICK_ITEM_HEADS + len(PICK_COLUMNS)
PICK_ITEM_LIMIT = PICK_ITEM_VALUES + 1
PICK_NAV_N = PICK_N + 3         # pick_nav: one byte per item and way (up, down, left, right)
assert sorted(p for p, _, _ in PICK_ENTRIES) == list(range(PRESETS_ALL)) + [PICK_CHANGED]
assert all(p == len(TUNE_PRESETS) + k for k, (p, c, _) in enumerate(PICK_ENTRIES[:OWN_SLOTS]))   # slots 0..7 = items 0..7


def pick_nav():
    """Where up, down, left and right lead from each item of the tuning page (a byte each, four
    rows of PICK_NAV_N). In a column up and down step through its entries (down from the last
    to "Bearbeiten" or "Weiter", up from the first to "Zurück"); left and right go to the entry
    of the next column nearest in height, round. The buttons: left / right along the row, up and
    down back to the entry selected last. The game skips what is hidden (pick_target)."""
    cols = [[k for k, (_, c, _) in enumerate(PICK_ENTRIES) if c == col] for col in range(len(PICK_COLUMNS))]
    nav = [[0] * PICK_NAV_N for _ in range(4)]
    for col, items in enumerate(cols):
        for r, k in enumerate(items):
            nav[0][k] = items[r - 1] if r else PICK_ITEM_BACK
            nav[1][k] = items[r + 1] if r + 1 < len(items) else (PICK_ITEM_EDIT if col < 2 else PICK_ITEM_NEXT)
            for way, step in ((2, -1), (3, 1)):
                other = cols[(col + step) % len(cols)]
                nav[way][k] = min(other, key=lambda j: (abs(PICK_ENTRIES[j][2] - PICK_ENTRIES[k][2]), j))
    row = (PICK_ITEM_EDIT, PICK_ITEM_NEXT, PICK_ITEM_BACK)
    for n, k in enumerate(row):
        nav[0][k] = nav[1][k] = PICK_LAST_ITEM
        nav[2][k] = row[n - 1]
        nav[3][k] = row[(n + 1) % len(row)]
    return bytes(b for way in nav for b in way)
# Stats and achievements (patch 1.12, user 2026-11-30). The numbers live in a highscore entry that
# the game never reaches (50 cc, track 9; the patch's other entries are tracks 60..64), with the
# marker STATS_MAGIC: ST_FIELDS, dwords (f: floats). Achievements are bits of "ach"; an earned
# one goes into a queue (ST_POP_Q), and the race HUD (or the trophy page) shows it for
# ST_POP_MS milliseconds, bottom left.
STATS = 0x234 + 8 * 0xB4            # 7D4h
STATS_MAGIC = 0x32415453            # "STA2" (1.12-pre5: two dwords of achievements; older blocks start new)
ST_FIELDS = ("mark", "time f", "dist f", "top f", "avg f", "avg_track", "races", "opp_races", "wins", "places",
             "champs", "ch", "gold", "silver", "bronze", "nomedal", "streak", "lastday", "beststreak", "used",
             "records", "dgold", "dgold_day", "champ_bits", "preset_bits", "ach", "ach2", "hits", "crashes",
             "hits_given", "presets_n",
             # the achievements' own counters (1.13): the thresholds read these, so the stats and the
             # achievements can be reset apart. They grow with the stats, the same numbers.
             "a_mark", "a_top f", "a_dist f", "a_time f", "a_used", "a_beats", "a_ch", "a_streak", "a_lastday",
             "a_beststreak",
             # 1.13 (user, 2026-12-02): a_top counts only until a Turbodose in the race ("500 km/h
             # without the can"), a_beats the records that beat an own one ("Phantomjäger"): the
             # bits of rec_bits (class * 8 + track - 1) mark the tracks with a record set in this save
             "rec_bits", "rec_bits2",
             # 1.13 (user, 2026-12-03: Power-up-Meister counts hits, 500): the hits given, from the
             # stats' hits_given once (st_init)
             "a_hits")
ST = {name.split()[0]: STATS + 4 * k for k, name in enumerate(ST_FIELDS)}
assert ST["ach2"] == ST["ach"] + 4                  # bt / bts take the achievements as one bit string
assert ST["rec_bits2"] == ST["rec_bits"] + 4 and ST[ST_FIELDS[-1].split()[0]] + 4 <= STATS + 0xB4
assert [ST[k] - ST["streak"] for k in ("lastday", "beststreak")] == [4, 8]      # st_streak takes the three
assert [ST[k] - ST["a_streak"] for k in ("a_lastday", "a_beststreak")] == [4, 8]
# A save of 1.12 has no a_* fields yet (the dwords hold the highscore entry's defaults): st_init
# copies them from the stats once. A save of 1.12 or of the 1.13 work before the new list (marker
# ACH_MAGIC_V2) gets the new list's bits (ach_remap), and a_top, a_beats, rec_bits start at zero;
# a save of the 1.13 work up to 2026-12-03 (ACH_MAGIC_V3) keeps its bits but Power-up-Meister's
# (ach_remap3). All of them start a_hits from hits_given; then the marker ACH_MAGIC.
ACH_MAGIC_V2 = 0x32484341           # "ACH2"
ACH_MAGIC_V3 = 0x33484341           # "ACH3"
ACH_MAGIC = 0x34484341              # "ACH4"
ST_A_COPY = (("dist", "a_dist"), ("time", "a_time"), ("used", "a_used"),
             ("ch", "a_ch"), ("streak", "a_streak"), ("lastday", "a_lastday"), ("beststreak", "a_beststreak"))
ST_A_NEW = ("a_top", "a_beats", "rec_bits", "rec_bits2")   # zero after the conversion
# What each reset button clears (user, 2026-12-02: "add a button for each (with confirmation) to
# reset each (separately)"). "Statistik zurücksetzen": the numbers of the stats page (avg_track
# back to -1). "Erfolge zurücksetzen": the earned bits and everything the achievements count.
ST_RESET_STATS = ("time", "dist", "top", "avg", "races", "opp_races", "wins", "places", "champs", "ch", "gold",
                  "silver", "bronze", "nomedal", "streak", "lastday", "beststreak", "used", "records", "hits",
                  "crashes", "hits_given")
ST_RESET_ACH = ("ach", "ach2", "dgold", "dgold_day", "champ_bits", "preset_bits", "presets_n", "a_top", "a_dist",
                "a_time", "a_used", "a_beats", "a_ch", "a_streak", "a_lastday", "a_beststreak", "rec_bits", "rec_bits2",
                "a_hits")
assert not set(ST_RESET_STATS) & set(ST_RESET_ACH)
assert set(ST_RESET_STATS) | set(ST_RESET_ACH) | {"mark", "a_mark", "avg_track"} == {f.split()[0] for f in ST_FIELDS}
# runtime, behind the saved challenges' block
RT_LAST, RT_DIST, RT_TIME, RT_FLAGS, RT_HELD, RT_ANIM, RT_STATE, ST_POP_CUR, ST_POP_T, RT_CAR, RT_FREE, RT_TROPHY = (
    CH_DATA + 0xB0 + 4 * k for k in range(12))
assert RT_TROPHY + 4 <= CH_DATA + 0x100
# This race of player 1, for the line on the result overlay (user 2026-12-01): crashes, top speed
# (units/s), power-ups fired, hits given, hits taken. Cleared with the other RT_* at a new race.
RT_N_CRASH, RT_TOP, RT_N_USED, RT_N_GIVEN, RT_N_HIT = (CH_DATA + 0xE0 + 4 * k for k in range(5))
assert RT_N_HIT + 4 <= CH_DATA + 0x100
# When the counters of this race last went up (1.13, for the debug display and the race recorder):
# the race clock of the last crash and the driver's animation before and after it (20 = a reset),
# of the last power-up fired and which one, of the last hit taken and its power-up, of the last hit
# given (its power-up, distance and flight time are RT_LAST_TYPE, RT_LAST_DIST, RT_LAST_DT).
# Cleared with the other RT_* at a new race.
DBG = 0x00885410
DBG_CRASH_T, DBG_CRASH_ANIM, DBG_CRASH_PREV, DBG_USED_T, DBG_USED_ITEM, DBG_HIT_T, DBG_HIT_TYPE, DBG_GIVEN_T = (
    DBG + 4 * k for k in range(8))
assert DBG_GIVEN_T + 4 <= 0x00885500        # UPD_BUF
# The achievements of one race (1.13): player 1's laps of the last frame (Aufholjagd), and for
# Platz da! per kart of the race the race clock when player 1 touched it with the Blaulicht on
# (RAM_T, 8 floats) and its animation of the last frame (RAM_ANIM, 8 bytes). Cleared at a new race.
RT_LAPS = 0x00885430
RAM_T = 0x00885440
RAM_ANIM = RAM_T + 0x20
# Turbofinish (1.13): the race clock of the last frame in which player 1 was not first, and of the
# last frame with the Turbodose on. Cleared at a new race (0: never).
RT_BEHIND_T, RT_CAN_T = RAM_ANIM + 8, RAM_ANIM + 0x0C
# Geschenkesammler (1.13): the groups of item boxes of player 1's track (a mask of all), those taken in
# the lap BOX_LAP, and the laps with all of them (BOX_FAIL once a lap missed one). Set at a new race.
BOX_FULL, BOX_MASK, BOX_LAP, BOX_OK = (RT_CAN_T + 4 + 4 * k for k in range(4))
BOX_FAIL = 0x80000000
# The top speeds (stats, this race, 250 km/h, 500 km/h) take player 1's speed over the ground through
# a limit on its rise (1.13, user 2026-12-04: "Yes, fix it"): RT_VTOP = min(speed, last RT_VTOP +
# TOP_RISE * step). A landing from a fall or a crash turns the falling speed into speed over the
# ground for a frame or two (Winter, Rakete, no power-up: 358 -> 384 km/h in one frame; a race of
# two ended with 504 km/h for Rakete, whose top speed is 324); a top speed that holds is reached
# in full. Units/s per second; the karts gain far less than this near their top speed.
RT_VTOP = BOX_OK + 4
TOP_RISE = 15.0
# The game's bug of the highscore music (1.13, user 2026-12-04): a time trial with a new highscore
# plays MHK2Highscore.ogg on the result pages (fn 0x420780 from the overlay's "Weiter"), and
# "Rennen wiederholen" kept it for the next race. HS_MUSIC = the music object it started (0: none);
# the restart starts the track's music again while that one still plays.
HS_MUSIC = RT_VTOP + 4
assert DBG_GIVEN_T + 4 <= RT_LAPS and HS_MUSIC + 4 <= 0x00885500
MUSIC_CUR = 0x005E857C          # the music object playing now
MUSIC_HIGHSCORE = 0x00420780    # stops it and plays MHK2Highscore.ogg
MUSIC_STOP = 0x00487260         # SoundManager::(stop and drop)(Sound*), thiscall
MUSIC_LOAD = 0x00487E30         # SoundManager::(load music)(const char* path), thiscall; returns the Sound*
STR_TRACK_MUSIC = 0x005962A8    # "<LP>\Music\music.ogg", the race setup's track music (0x408D8E)
# The lines of the debug display: fields (text with one %s for the number, base, offset, type,
# decimals, factor). Bases: the car of player 1, an address of the runtime memory, GameParameters,
# the car's vehicle (physics) object, that object's frame (rotation matrix), the race object.
DBG_K_CAR, DBG_K_T, DBG_K_GP, DBG_K_VEH, DBG_K_FRAME, DBG_K_RACE = range(6)
DBG_INT, DBG_HEX, DBG_FLOAT, DBG_HYPOT, DBG_TEXT = range(5)   # HYPOT: length of the floats at +0 and +8 (x and z);
                                                               # TEXT: the text alone (a heading)
DBG_HEAD = "<color 255 210 60 255>%s</color>"         # the colour of the popup's "Erfolg:"
DBG_EOL, DBG_END = 0xFE, 0xFF
DBG_FIELD = 0x14                # bytes per field in dbg_table
DBG_LINE_BUF = 0x200
DBG_SCALE = 0.42
DBG_Y0, DBG_DY = 118.0, 18.0                          # the first line's y and the step (times the HUD's y scale)
DBG_CHAR_W = 7.0                # about the widest character at DBG_SCALE (units of 800 x 600); sets the columns


def dbg_lines():
    """The debug display, line by line: (text, base, offset, type, decimals, factor, x) per field.
    Each field is a label and one number, drawn at its own x: the x of the field before plus the
    widest text that field can have (its label and DBG_W characters for the number), so a number
    that grows never moves the next field (user 2026-12-02). Units belong to the labels."""
    car, t, gp, veh, frm, race = DBG_K_CAR, DBG_K_T, DBG_K_GP, DBG_K_VEH, DBG_K_FRAME, DBG_K_RACE
    I, H, F, HY, TX = DBG_INT, DBG_HEX, DBG_FLOAT, DBG_HYPOT, DBG_TEXT

    def f(label, base, off, typ, dec=0, factor=1.0, w=None):
        if w is None:                                  # characters of the widest number
            w = {I: 4, H: 4, TX: 0}.get(typ, 6 + dec)
        return [label, base, off, typ, dec, factor, w]

    def head(text):
        return [f(DBG_HEAD % text, car, 0, TX)]

    def wheels(label, field, typ, dec=0, w=None):     # four wheels of 84h bytes from vehicle+34h
        return [f(label if k == 0 else "", veh, 0x34 + 0x84 * k + field, typ, dec, w=w) for k in range(4)]

    def last(n_label, n, t_at, *more):                 # a counter of this race, the clock of its last step
        return [f(n_label, t, n, I, w=11 - len(n_label)), f("last at", t, t_at, F, 2)] + list(more)   # columns in line
    # two parts (user 2026-12-02): the kart now, then what the stats have counted (this race, in total)
    lines = [
        head("Kart now"),
        [f("t", race, 0x20, F, 3), f("phase", car, CAR_STATE, I, w=2), f("lap", car, CAR_LAPS, I, w=2),
         f("prog", car, 0x220, F, 4), f("path", car, 0x224, F, 4), f("lat", car, 0x22C, F, 3)],
        [f("pos", car, 0x10, F, 2), f("", car, 0x14, F, 2), f("", car, 0x18, F, 2),
         f("vel", car, CAR_VELOCITY, F, 2), f("", car, CAR_VELOCITY + 4, F, 2), f("", car, CAR_VELOCITY + 8, F, 2),
         f("km/h", car, CAR_VELOCITY, HY, 1, TOP_KMH)],
        [f("anim", car, CAR_ANIM, I, w=3), f("timer", car, 0x2D4, F, 2), f("item", car, CAR_HELD_POWERUP, I, w=3),
         f("active", car, 0x274, I, w=3)],
        wheels("surf", 0x14, I, w=3) + wheels("contact", 0x18, I, w=2),
        wheels("load", 0x40, F, 1),
        [f("up", frm, 0x20, F, 3), f("", frm, 0x24, F, 3), f("", frm, 0x28, F, 3),
         f("fwd", frm, 0x30, F, 3), f("", frm, 0x34, F, 3), f("", frm, 0x38, F, 3)],
        [],
        head("Counted: this race, total"),
        last("crashes", RT_N_CRASH, DBG_CRASH_T, f("anim", t, DBG_CRASH_ANIM, I, w=3), f("from", t, DBG_CRASH_PREV, I, w=3)),
        last("used", RT_N_USED, DBG_USED_T, f("item", t, DBG_USED_ITEM, I, w=3)),
        last("hit by", RT_N_HIT, DBG_HIT_T, f("item", t, DBG_HIT_TYPE, I, w=3)),
        last("hits", RT_N_GIVEN, DBG_GIVEN_T, f("item", t, RT_LAST_TYPE, I, w=3), f("m", t, RT_LAST_DIST, F, 1),
             f("s", t, RT_LAST_DT, F, 2)),
        [f("top km/h", t, RT_TOP, F, 1, TOP_KMH), f("dist m", t, RT_DIST, F, 1, w=8), f("time s", t, RT_TIME, F, 2),
         f("flags", t, RT_FLAGS, H, w=2), f("held", t, RT_HELD, I, w=3), f("karts hit", t, RT_HITMASK, H, w=3)],
        [f("total: crashes", gp, ST["crashes"], I, w=5), f("used", gp, ST["used"], I, w=5),
         f("hit by", gp, ST["hits"], I, w=5), f("hits", gp, ST["hits_given"], I, w=5),
         f("races", gp, ST["races"], I, w=5), f("wins", gp, ST["wins"], I, w=5)],
        [f("total: top km/h", gp, ST["top"], F, 1, TOP_KMH), f("dist km", gp, ST["dist"], F, 2, 0.001, w=9),
         f("time min", gp, ST["time"], F, 1, 1 / 60.0, w=8)],
    ]
    out = []
    for line in lines:
        x, fields = 0.0, []
        for label, base, off, typ, dec, factor, w in line:
            text = (label + " %s") if label and typ != TX else (label or "%s")
            fields.append((text, base, off, typ, dec, factor, x))
            x += (len(label) + 1 + w + 2) * DBG_CHAR_W if label else (w + 1) * DBG_CHAR_W
        assert x <= 720, (line[0][0], x)                # fits the screen from the left edge of "Runde"
        out.append(fields)
    return out
# The line: below "Gesamt" (y 310), or below a challenge's lines (the best time at up to 370);
# a time trial (mode 0) without power-ups. The overlay's common end (0x4233B5, the title) is
# reached by every race; duel and two players (modes 2, 3) have their own layout and no line.
RS_HOOK, RS_ORIG, RS_BACK = 0x004233B5, "53 8D 8C 24 64 07 00 00", 0x004233BD
RS_Y, RS_Y_CH, RS_Y_CH_GOLD = 375, 430, 380      # a gold medal's result has one line less (no next medal)
TXT_RS_TT, TXT_RS_RACE = 117, 118
# Power-up hits (1.12): who fired what. PU_TAB holds the power-ups the player fired (and the
# computer karts' rockets): object, type, race clock and place of the shot, flags. The five
# places where a power-up hits a kart look the object up there.
HT = 0x00885220                     # up to 0x8853FF (the hide_faces counter is at 0x885404)
ST_POP_Q = HT                       # 8 bytes: the popups waiting, one bit per achievement
RT_HITMASK = HT + 0x08              # the karts the player hit in this race, one bit per kart index
RT_LAPMASK = HT + 0x0C              # 8 bytes, one per kart: the player's laps (bits) in which the player hit it
MSL_HITOBJ = HT + 0x14              # the last rocket that reached the player (hit or blocked)
RT_LAST_TYPE, RT_LAST_DIST, RT_LAST_DT = HT + 0x18, HT + 0x1C, HT + 0x20   # the player's last hit (for tests)
ACH_TOP, ACH_SEL, ACH_PREV = HT + 0x24, HT + 0x28, HT + 0x2C          # the page of achievements
# Left / right on a button (1.12): -1 / +1 read before the page's input (NAV_PEND), with the page and
# item then; the move happens after it (nav_wrap), or in the lists' own input
NAV_PEND, NAV_PAGE, NAV_ITEM, NAV_MENU = HT + 0x30, HT + 0x34, HT + 0x38, HT + 0x3C
STR_MENU_PRESELECT = 0x0059562C   # "MENU_preselect": Menu::Navigate's sound of a move
SOUND_GET, SOUND_START = 0x00401390, 0x00488CA0
OPTIONS_UPDATE = 0x0041F7B0       # the settings page's input; Menu::Update calls it first (0x4149B2) in every frame
NAV_NOT_PAGES = (0x0A, 0x0B, 0x13)   # no left / right on buttons: the pause pages (their volumes take left / right
                                     # after Menu::UpdateMainPages, so a move there would also change one), the name page
# The click of a button (1.12): the game's handlers play "MENU_click" themselves when "menu select"
# takes a button; the patch's handlers did not. SoundManager::Find counts every find of
# "MENU_click" or "MENU_toggle" (CLK_N); nav_pre notes "menu select" on a button (CLK_PEND, CLK_N
# then in CLK_BASE), and nav_wrap plays the click after the page's input if no menu sound came
# meanwhile (CLK_OWN counts those clicks, for tests). CLK_NOT_PAGES take their input after
# nav_wrap: the pause pages, the name page, the championship trophy page (1Bh).
CLK = 0x008850A4
CLK_N, CLK_BASE, CLK_PEND, CLK_OWN = CLK, CLK + 4, CLK + 8, CLK + 0x0C
CLK_NOT_PAGES = NAV_NOT_PAGES + (0x1B,)
PICK_LAST = CLK + 0x10          # the tuning page: the entry selected last (up / down from the buttons)
assert PICK_LAST + 4 <= CH_DATA
STR_MENU_CLICK = 0x00595614     # "MENU_click": the game's sound of a button
SND_HOOK, SND_ORIG, SND_BACK = 0x00488CB8, "55 8B 6C 24 50", 0x00488CBD   # in SoundManager::Find: push ebp ; mov ebp,[esp+50h] (the name)
PU_TAB, PU_N, PU_SIZE = HT + 0x40, 12, 0x20
assert PU_TAB + PU_N * PU_SIZE <= 0x00885400
PU_MINE, PU_NEARBOX, PU_REAR, PU_RESET = 1, 2, 4, 8     # PU_TAB flags (+14h)
PU_SIREN, PU_SHIELD = 2, 3          # the Blaulicht and the Schutzschild (car+274h: the active power-up)
PU_MISSILE, PU_BALL, PU_HOLE, PU_FAKE, PU_XFIELD = 0, 1, 4, 5, 6       # = the power-up numbers of car+270h (jump table 0x42D534)
OPP_SPEED_K = 0.15                  # Tempo 200 %: the computer karts' top speed factor 1.15 (as the Turbodose)
# The computer karts' throttle sense (ai_thr, 1.13): the throttle is cut while the kart has no
# wheel down (THR_AIR), stands on its rear wheels (THR_WHEELIE), lifts its nose (forward axis y
# against the road from THR_PS to THR_PZ: full gas to none) or is below THR_VF units/s
# (cap THR_T0 at standstill, 1 at THR_VF; THR_T0 = 1: no speed part). The road's slope is taken
# from the velocity above THR_VSLOPE units/s. Values: see the AI note.
THR_ON, THR_AIR, THR_WHEELIE = 1, 1, 1
THR_VF, THR_T0, THR_PS, THR_PZ, THR_VSLOPE = 60.0, 1.0, 0.20, 0.40, 3.0
# A computer kart whose up axis' y stays below THR_UY for THR_TU seconds goes back to the road
# ([car+5Ch]+8 = 1, as the watch does); it needs 4 more bytes in the controller (+0C8h, the time).
THR_FLIP, THR_UY, THR_TU = 1, 0.0, 1.0
THR_PMIN = 0.10                 # the air and wheelie cuts only while the nose is up this much (about 6 degrees)
PU_AGE = 40.0                       # seconds: an entry older than this is free again
PU_SNIPER_M = 100.0                 # Scharfschütze: a Glibberkugel hits a kart after flying this far from where it was
                                    # fired (it keeps ~78 m/s until a wall, up to ~6 s; ball_flight.py)
PU_XFIELD_S = 1.0                   # Rückspiegel: the X-field hits within this time
PU_HOLE_S = 2.5                     # Volltreffer: the black hole thrown forward hits within this time
PU_ESCAPE_M = 15.0                  # Entkommen: a rocket locked onto player 1 explodes (missed: more than 8 m) this close
PU_FAKE_M = 4.0                     # Täuschung: the fake lies this close to an item box
# Faster items above 150 cc (1.13, issue #42): the Lenkrakete (70 / 90 m/s from karts.txt, used per
# second at 0x457CF4), the Wurfloch (thrown forward at 60 m/s: push at 0x402975) and the
# Glibberkugel (+-80 m/s: its world velocity at 0x402476) were made for 150 cc. At every race start
# item_factor sets ITEM_K = the top speed of the class / of 150 cc (tune_top, player 1's character),
# clamped to ITEM_K_MAX; 0 up to 150 cc and when it is not above 1: the hooks then change nothing.
# All three items get the same factor (user 2026-12-05, after tries with half the extra speed: "still
# full until factor 2, but also cap at factor 2" for the rocket, then "use the same factors for hole
# and ball too").
# The rocket's arm delay (2 s, set at 0x457982) is divided by ITEM_K, so it arms after the same 140 m.
ITEM_K = CLK + 0x14
assert ITEM_K + 4 <= CH_DATA
ITEM_K_MAX = 2.0
ITEM_ROCKET_HOOK, ITEM_ROCKET_ORIG, ITEM_ROCKET_BACK = 0x00457CF4, "8B 4E 78 8B 44 24 60", 0x00457CFB
ITEM_ARM_HOOK, ITEM_ARM_ORIG, ITEM_ARM_BACK = 0x00457982, "8B 48 2C 89 8E 80 00 00 00", 0x0045798B
ITEM_HOLE_HOOK, ITEM_HOLE_ORIG, ITEM_HOLE_BACK = 0x00402975, "68 00 00 70 42", 0x0040297A
ITEM_BALL_HOOK, ITEM_BALL_ORIG, ITEM_BALL_BACK = 0x00402476, "8B 4C 24 38 50 FF 55 40", 0x0040247E
PU_CREATE_CALLS = ((0x00402301, PU_MISSILE), (0x0040235E, PU_BALL), (0x004024A2, PU_FAKE),
                   (0x004025E8, PU_XFIELD), (0x00402880, PU_HOLE))      # fn 0x4022C0: new element (esi = the car)
OBJ_CREATE = 0x0040E7D0
MSG_NAME, MSG_SEND = 0x004012B0, 0x00463BA0
# the hit messages: (va, end, type, the original instructions, object register, car)
_PUSH_ESI, _PUSH_EDI = ("56", "push        esi"), ("57", "push        edi")
_ADD_EDI = ("83 C7 2C", "add         edi,2Ch")
PU_HIT_SITES = (
    (0x0045638D, 0x0045639B, PU_FAKE, (_PUSH_ESI,), "edi", "esi-2C"),
    (0x0045C43F, 0x0045C44D, PU_XFIELD, (_PUSH_ESI,), "ebx", "esi-2C"),
    (0x004574CF, 0x004574E0, PU_BALL, (_ADD_EDI, _PUSH_EDI), "esi", "edi-2C"),
    (0x0045596A, 0x0045597B, PU_HOLE, (_ADD_EDI, _PUSH_EDI), "esi", "edi-2C"),
    (0x00457FA6, 0x00457FB4, PU_MISSILE, (_PUSH_EDI,), "esi", "esi+6C"),
)
MSL_END_CALLS = (0x00457FE2, 0x0045807B)        # the rocket is deleted (it exploded at its point: hit or missed / its time is up)
GAME_ELEMENTS = 0x00401780
BOX_HOOK, BOX_BACK = 0x004586D0, 0x004586D7     # the item box's update (ecx = box; +68h: 1 = there)
BOX_TAKE, BOX_TAKE_BACK = 0x0045889D, 0x004588A7  # ... a kart took it (edi = box, ebp = the kart's index in the car list)
CAR_LAPS = 0x264
CAR_ANIM_HIT, CAR_ANIM_RESPAWN = 24, 20
RT_CRASH, RT_HIT, RT_USED = 1, 2, 4  # RT_FLAGS: this race had a crash / a power-up hit the player / the player fired one
RT_PICKED, RT_CAN, RT_LASTLAP = 8, 0x10, 0x20   # ... picked one up / a Turbodose was on / last at the start of the last lap
ST_POP_MS = 4000
ST_POP_Y = 430.0                    # the HUD's y of the popup (the speed line is at 50 / 80)
ST_POP_Y_2P = 215.0                 # ... in a two-player race: player 1's half (player 2's picture covers 300..600)
CAR_ANIM_CRASH = (16, 17, 18, 19)   # car+29Ch: the game's crash animations by direction (21, a scratch, is no crash)
CAR_ANIM = 0x29C
CAR_STATE = 0x2D0
RACE_GET = 0x004017F0               # the race object; [+48h] = the places, one dword per car (0 = first)
PAGE_HS, PAGE_STATS, PAGE_ACH = 0x16, 0x24, 0x25
HS_ITEM_STATS, HS_ITEM_BACK, HS_Y_STATS, HS_Y_BACK = 3, 7, 400, 475
HS_ITEM_CHAMP, HS_Y_CHAMP = 2, 360   # "Meisterschaft" (stock 365): the three buttons 40 apart, "Statistik" clear of the line
HS_ITEM_LINE, HS_Y_LINE = 5, 445     # the game's line under the buttons (420 crossed "Statistik")
ST_Y0, ST_ROW_DY = 100, 26         # the stats page: rows of two columns (names right-aligned, values left)
ST_BLOCKS = (6, 4, 4)               # rows per label pair (tune_printf takes at most 10 numbers)
ST_TEXT_BUF = 0x180                 # stp_build's text buffer
ST_Y0_ROWS = tuple(ST_Y0 + ST_ROW_DY * sum(ST_BLOCKS[:k]) for k in range(len(ST_BLOCKS)))
ST_X_NAMES, ST_X_VALUES = -410.0, 410.0         # <halign right>: right edge 800 + x; <halign left>: left edge x
ST_ITEM_ACH, ST_ITEM_RESET, ST_ITEM_BACK = 0, 1, 2   # the stats page's buttons ("Erfolge: n von m", ...)
ST_Y_BUTTONS = (475, 515, 555)      # 40 apart, the first one 20 below the last row (ends at about 455)
ACH_ROWS, ACH_Y0, ACH_DY = 7, 112, 34           # the page of achievements: a list of names (full size: the
ACH_Y_DESC, ACH_Y_RESET, ACH_Y_BACK = 406, 495, 540   # menu's » « fit only unscaled text), below the logo;
ACH_Y_COUNT = 366                                 # 7 rows since 1.13 make room for "Erfolge zurücksetzen";
                                                  # "n von m" below the rows, as on the saved challenges
ACH_ITEM_RESET, ACH_ITEM_BACK = ACH_ROWS, ACH_ROWS + 1
# ach_build's frame: +0 a std::string, +40h the text of a label (up to ACH_NAMES), then the names of
# the presets still to win for Alle Vorlagen (1.13)
ACH_NAMES, ACH_NAMES_SIZE = 0x250, 0x100
ACH_FRAME = ACH_NAMES + ACH_NAMES_SIZE
ACH_FRAME_TEXT = ACH_NAMES - 0x40
HITS_N = 500                        # Power-up-Meister: hits given (user, 2026-12-03)
ACHIEVEMENTS = (    # (key, threshold for the table st_table: (field, value) or None); the bits of a save
    ("m50", None), ("m100", None), ("m150", None), ("m200", None), ("m250", None), ("mtune", None),
    ("grand", None),
    ("kmh500", ("a_top", 500 / 3.6)),
    ("km100", ("a_dist", 100000.0)), ("km1000", ("a_dist", 1000000.0)),
    ("gold", None), ("dgold10", ("dgold", 10)), ("week", ("a_beststreak", 7)), ("records10", ("a_beats", 10)),
    ("tempo200", None), ("used100", ("a_used", 100)), ("noitems", None),
    ("f1", None), ("presets", ("presets_n", 15)), ("ch50", ("a_ch", 50)),
    ("perfect", None),
    ("allhit", None), ("lapshit", None), ("escape", None), ("sniper", None), ("xfield", None), ("fake", None),
    ("hole", None), ("shield", None), ("hits500", ("a_hits", HITS_N)),
    # 1.13 (user, 2026-12-02)
    ("kmh250", None), ("comeback", None), ("ram", None), ("crashes15", None), ("photo", None),
    # 1.13 (user, 2026-12-03)
    ("boxes", None),
)
assert all(thr[0] in ST_RESET_ACH for _, thr in ACHIEVEMENTS if thr)    # a reset of the stats keeps them
ACH = {key: k for k, (key, _) in enumerate(ACHIEVEMENTS)}
# The bits of a save of 1.12 (and of the 1.13 work before 2026-12-02). The conversion (st_init,
# table ach_remap) keeps an earned achievement whose rule stayed the same; it drops the five that
# went (300 km/h, 400 km/h, Fehlerfrei, Unberührbar, Marathon) and the four with a harder rule
# (ACH_HARDER).
ACH_V12 = ("m50", "m100", "m150", "m200", "m250", "mtune", "grand", "kmh300", "kmh400", "kmh500", "km100", "km1000",
           "gold", "dgold10", "week", "records10", "tempo200", "used100", "clean", "untouched", "noitems", "f1",
           "presets", "marathon", "ch50", "perfect", "allhit", "lapshit", "escape", "sniper", "xfield", "fake",
           "hole", "shield", "used1000")
ACH_HARDER = ("kmh500", "records10", "perfect", "noitems")
ACH_REMAP = bytes(ACH_V12.index(key) if key in ACH_V12 and key not in ACH_HARDER else 0xFF for key, _ in ACHIEVEMENTS)
# The bits of a save of the 1.13 work up to 2026-12-03 (marker ACH_MAGIC_V3): the same list with
# Power-up-Meister as 1000 power-ups used (now 500 hits: dropped, re-earned from a_hits) and
# without Geschenkesammler.
ACH_V13 = ("m50", "m100", "m150", "m200", "m250", "mtune", "grand", "kmh500", "km100", "km1000", "gold", "dgold10",
           "week", "records10", "tempo200", "used100", "noitems", "f1", "presets", "ch50", "perfect", "allhit",
           "lapshit", "escape", "sniper", "xfield", "fake", "hole", "shield", "used1000", "kmh250", "comeback", "ram",
           "crashes15", "photo")
ACH_REMAP3 = bytes(ACH_V13.index(key) if key in ACH_V13 else 0xFF for key, _ in ACHIEVEMENTS)
# The page of achievements lists them in this order
ACH_ORDER = ("m50", "m100", "m150", "m200", "m250", "mtune", "grand",          # championships
             "kmh250", "kmh500", "km100", "km1000",                              # speed and distance
             "records10",                                                        # time trial
             "gold", "dgold10", "week", "ch50",                                  # challenges
             "tempo200", "noitems", "boxes", "perfect", "comeback", "photo", "crashes15",  # races
             "f1", "presets",                                                    # the tuning class
             "used100", "hits500", "allhit", "lapshit", "ram", "shield", "escape", "sniper", "xfield",
             "fake", "hole")                                                     # power-ups
assert sorted(ACH_ORDER) == sorted(ACH)
ACH_POS = {key: k for k, key in enumerate(ACH_ORDER)}
PRESETS_OWN = list(range(TUNE_PRESET_DEFAULT + 1, len(TUNE_PRESETS)))   # Alle Vorlagen: no class (300 cc counts)
PRESETS_OWN_MASK = sum(1 << k for k in PRESETS_OWN)
assert len(PRESETS_OWN) == dict(ACHIEVEMENTS)["presets"][1]
assert len(ACHIEVEMENTS) <= 64
PRESET_F1 = [name for name, _ in TUNE_PRESETS].index("Formel 1")
# The achievements that need the tuning class (1.13, user 2026-12-04): hidden ("?") on the page of
# achievements while it is locked, unless earned. 500 km/h is out of reach without it, Tempo 200 %
# needs the page Gegner, which opens with it.
ACH_TUNING = ("mtune", "kmh500", "tempo200", "f1", "presets")
ACH_TUNING_MASK = sum(1 << ACH[key] for key in ACH_TUNING)
# One highscore list per built-in preset from Rakete on (1.13, issue #7): the tuning class's
# races use the list of the preset whose values equal its eight values; any other values (the
# classes' presets, own presets, changed values) keep the class's own list (row 20h). The lists
# live in highscore entries the game never reaches: eight tracks from each base below. The
# highscore browser shows them as classes 6.. (preset = class - 1), behind 250 cc and before the
# class's own list, which it shows as class HS_OTHER (class 5 would be a race: the list of the
# current values); the championship lists keep class 5 for the tuning class.
HS_PRESETS = PRESETS_OWN            # Rakete .. Maximale Energie
HS_BASES = (72, 80, 88, 104, 112, 120, 136, 144, 152, 168, 176, 184, 16, 24, 40)
HS_OTHER = 6 + len(HS_PRESETS)      # 21
# The browser's order (user 2026-12-05): 50 cc .. 250 cc, the other classes (300 cc), then the
# columns "Schnell" and "Anders fahren" of the tuning page in its order, then the other values.
_PICK = dict(PICK_COLUMNS)
HS_ORDER = (tuple(range(TUNE_PRESET_DEFAULT + 1))
            + tuple(p + 1 for p in _PICK["classes"] if p > TUNE_PRESET_DEFAULT)
            + tuple(p + 1 for p in _PICK["fast"] + _PICK["feel"]) + (HS_OTHER,))
assert sorted(HS_ORDER) == [0, 1, 2, 3, 4] + list(range(6, HS_OTHER + 1))
# The version of the patch that set a highscore (1.13): bytes 1..3 of its character's dword
# (time trial entry +A0h + 4 * rank, championship entry +78h + 4 * rank; the game uses only
# byte 0, the patch masks its four reads): major, minor, pre (0 in a release); 0 = older
# than 1.13. HSV_LISTS names the lists of a class whose values (or new settings that are not
# at their defaults) a version changed, with that version: an entry set before it is no longer
# comparable. Such an entry is grey (rank, name, time, character) and, when it has a version,
# shows it after the name, small and in brackets; an entry set from that version on looks as
# in any other list (user 2026-12-05: "pre 1.13 is gray without tag. current is white without
# tag"). List ids: time trial classes 0..4, the presets' lists 6..20, the tuning class's own
# list HS_OTHER (a race of the tuning class is mapped like the browser); the championship
# lists 0..4 share the ids of the time trial classes, 5 is the tuning class's.
HSV_LISTS = {
    # Hetzjagd's list became that of 300 cc in 1.13-pre40 (b3b57ef), whose values were set to
    # 2.15 / 275 / 125 in 1.13-pre41 (5097ad7; the deployed builds carry their commit's number)
    1 + _PRESET_NO["300 cc"]: "1.13-pre41",
}
HSV_ALL = False                     # test builds (--hs-version-all): every entry of every list is old
HSV_BUF = 0x008854A0                # 60h bytes of runtime memory: the row's name with the version,
                                    # then each grey string of a row
HSV_GREY = "<color 128 128 128 255>%s</color>"   # as the dead online buttons


def hsv_key(version):
    """The order of two versions in the exe: major << 16 | minor << 8 | pre (FFh: a release)."""
    major, minor, pre = re.match(r"(\d+)\.(\d+)(?:-pre(\d+))?$", version).groups()
    return int(major) << 16 | int(minor) << 8 | (int(pre) if pre else 0xFF)


HSV_SCALE = 0.4                     # absolute: the rows' own text is about 0.5
HSV_FMT_REL = "%%s<scale %g> (%%d.%%d)</scale>" % HSV_SCALE
HSV_FMT_PRE = "%%s<scale %g> (%%d.%%d-pre%%d)</scale>" % HSV_SCALE
assert len(HSV_GREY) - 2 + len(HSV_FMT_PRE) - 8 + 15 + 3 + 3 + 3 < 0x60   # a grey name with the version
HS_ORDER_LOCKED = 5                 # the classes the browser shows while the tuning class is locked
CH_ORDER = (0, 1, 2, 3, 4, 5)       # the championship lists
assert len(HS_BASES) == len(HS_PRESETS) and HS_PRESETS == list(range(HS_PRESETS[0], HS_PRESETS[0] + len(HS_PRESETS)))
assert HS_PRESETS[0] == 5           # browser class c = preset c - 1
HS_USED = ({c * 64 + t for c in range(3) for t in range(8)} | {0x160 - (c << 6) + t for c in (3, 4, 5) for t in range(8)}
           | {(e - 0x234) // 0xB4 for e in (STATS, DAILY_ENTRY, OWN_BASE, OWN_BASE + 0xB4, TUNE_VALUES, 0x2F10)})   # 2F10h: NAME_OFFSET
assert all(b + t < 192 and b + t not in HS_USED for b in HS_BASES for t in range(8)) and len(set(HS_BASES)) == len(HS_BASES)
# The phantoms of these presets (1.13, #7): data\Phantom\phantom-6-<slug>-<track>.mhk2, header class 5
# (mhk2_manager knows classes 0..5 only), bytes 5, 6 = "P" and the preset (for the import). The
# menu init reads their headers into the phantom table at the rows of the lists.
PH_SLUGS = ("rakete", "formel1", "rallye", "glatteis", "bremsversagen", "schwergewicht", "federgewicht",
            "federleicht", "300cc", "schnecke", "wahnsinn", "mondfahrt", "mondrakete", "jupiter", "maxenergie")
PH_SLUG_LEN = 16                    # shl 4 in ph_fmt and ph_fmt_slug
PH_PRESET_FMT = "data\\Phantom\\phantom-6-%s-%02d.mhk2"
PH_MARK = 0x50                      # header byte 5 of a preset phantom; byte 6 = the preset
assert len(PH_SLUGS) == len(HS_PRESETS) and all(len(x) < PH_SLUG_LEN for x in PH_SLUGS)
PH_CLASS0 = 7                       # the menu init's passes for the presets: "classes" 7.. (file numbers)
KMH250_CLASS = 4                    # "250 km/h": in 250 cc
WIN_CLASSES = (2, 3, 4)             # Perfektes Rennen, Stehaufmännchen: 150 cc to 250 cc (not the tuning class)
CRASHES_N = 25                      # Stehaufmännchen: crashes in a race won (15 up to 2026-12-04: easy on Ägypten)
COMEBACK_LAP = 2                    # Aufholjagd: car+264h at the start of the last lap (the race ends at 3)
RAM_M = 3.5                         # Platz da!: player 1 touches a kart (centres this close) with the Blaulicht on
RAM_S = 4.0                         # ... and it crashes or is set back within this time
PHOTO_S = 3.0                       # Turbofinish: behind and with the Turbodose on within this time before the finish
# Geschenkesammler (user, 2026-12-03: "collect every possible item box in a race (of course it's
# enough to collect one of each group per lap)"): the item boxes of each track (levelNN - 1: gp+50h,
# which the race start sets; gp+20h is the menu's position, not the track of a championship race) in
# groups, a row across the road or a single box (most of those off the racing line), as (x, z,
# radius) of the group's middle. Made by .claude/sandbox/tools/box_groups.py from the tracks'
# objects.txt (V1.0 and V1.1 have the same boxes). A box player 1 takes counts for the group whose
# circle holds it (box_take); each of the RACE_LAPS laps needs every group of the track.
BOX_GROUPS = (
    ((-266.4, -1.2, 7), (-245.3, -110.5, 6), (-238.3, -39.6, 1), (-216.4, 222.6, 6), (-172.9, 75.1, 6), (-125.8, -75.5, 6),
     (12.4, -75.7, 6), (76.8, 124.8, 6), (134.0, 184.8, 3), (194.0, 97.9, 5)),
    ((-253.5, -4.8, 7), (-161.9, 4.4, 1), (-80.9, -1.2, 8), (-40.6, 112.4, 6), (-17.6, -144.5, 6), (15.1, 181.0, 7),
     (88.7, -9.5, 7), (93.7, 124.1, 8), (167.5, 75.0, 8)),
    ((-358.7, 172.5, 7), (-251.0, -24.6, 6), (-197.3, 49.6, 6), (-4.7, -255.3, 6), (125.3, -148.1, 5), (132.6, -44.5, 6),
     (199.6, 226.3, 5), (223.3, -45.9, 5), (232.8, 176.4, 1), (279.3, 77.9, 6), (349.7, -142.4, 6)),
    ((-313.7, -20.2, 5), (-258.2, -213.5, 1), (-243.8, -205.4, 1), (-208.5, -217.1, 1), (-121.9, 308.2, 11), (-101.2, 3.0, 5),
     (115.3, -180.3, 4), (131.2, -31.3, 6), (159.7, 121.5, 7)),
    ((-169.5, -25.3, 5), (-121.2, 38.4, 5), (-78.1, 130.4, 4), (-60.8, -121.4, 6), (83.5, -26.5, 1), (104.0, -80.9, 8),
     (123.1, 114.7, 5), (146.5, 15.7, 4)),
    ((-308.4, 60.8, 7), (-276.6, -10.1, 9), (-247.5, -102.9, 6), (-113.5, -207.7, 6), (-45.4, 156.7, 5), (0.5, -206.2, 5),
     (71.5, -14.1, 7), (88.1, -186.3, 8), (120.4, 164.6, 7), (224.8, 183.3, 7), (270.8, 99.8, 6)),
    ((-346.3, 149.7, 6), (-108.0, 74.2, 15), (-105.6, 257.0, 12), (-8.6, -175.9, 9), (116.1, 59.9, 5), (118.0, -168.6, 6),
     (127.9, -239.4, 6), (133.0, 205.1, 13), (192.9, 264.2, 6), (238.5, 169.5, 10)),
    ((-340.6, -61.8, 4), (-258.1, 95.3, 6), (-231.2, -88.1, 5), (-61.3, 148.6, 6), (-56.3, -172.5, 7), (37.0, 235.5, 7),
     (71.8, -125.0, 6), (178.8, 10.2, 5), (188.7, 237.2, 5), (233.7, -133.3, 5)),
)
assert all(0 < len(g) < 32 for g in BOX_GROUPS)
RACE_LAPS = 3                       # the race ends at car+264h = 3
TXT_ACH_NAME0, TXT_ACH_DESC0 = 600, 640
assert TXT_ACH_NAME0 + len(ACHIEVEMENTS) <= TXT_ACH_DESC0 and TXT_ACH_DESC0 + len(ACHIEVEMENTS) <= 680
TXT_ST_POPUP, TXT_ACH_ROW, TXT_ST_BUTTON, TXT_ST_TITLE, TXT_ACH_TITLE, TXT_ST_ACH, TXT_ST_L1, TXT_ST_L2, TXT_ST_L3, \
    TXT_ST_NONE = range(680, 690)
TXT_ST_N1, TXT_ST_N2, TXT_ST_N3, TXT_ACH_DONE, TXT_ACH_DESCF = range(690, 695)
TXT_ACH_PROG0 = 695                 # "Stand: %d von %d" with the units of ACH_UNITS
TXT_TUNE_NAME = 699                 # 699, 700: a row's name on the pages Kart, Welt, Gegner (700: selected)
ACH_UNITS = ("", "km", "km/h", "h")
# the page of achievements shows the progress of these: (field, factor, unit) for the threshold
ACH_PROGRESS = {"a_top": (3.6, 2), "a_dist": (0.001, 1), "a_time": (1 / 3600.0, 3)}
TROPHY_Y_POP = 400                  # the trophy page: the achievements a championship gave, as labels
TROPHY_Y_MSG = 400                  # ... where the game puts its message of an unlock (push 190h at 0x4145BF)
TROPHY_Y_POP_MSG = 355              # ... the labels' place above that message (1.13: they overlapped it)
TROPHY_END_HOOK, TROPHY_END_BACK = 0x004146CC, 0x004146D6     # Menu::SetPage, the end of the trophy page
PAGE_OWN = 0x1E
PAGE_NAME = 0x13                # the game's name entry page; renames a slot while OWN_FLAG is set
OWN_Y_SLOT, OWN_Y_VALUES = 130, 184
OWN_Y_BUTTONS = (290, 330, 370, 410)            # Laden, Speichern, Umbenennen, Löschen
OWN_Y_BACK = 526
# The pause page (0Ah, 0Bh: without / with "Neustart") shows the class, the 60 FPS switch and, in
# the tuning class, the preset and the values (patch 1.9). Its stock items move down for them.
PAUSE_Y_STOCK = (180, 220, 270, 310, 390, 430, 470)   # music, value, effects, value, continue, 430, 470
# Since the medals (user, 2026-11-27) the two volumes are one white line each: the headings
# (texts 131, 133) are empty and stand on their value lines, the values (132, 134) carry the name.
PAUSE_Y_NEW = (262, 262, 298, 298, 370, 410, 450)
PAUSE_Y_HEAD, PAUSE_Y_VALUES = 111, 144               # the line with class and switch, the values
TXT_PAUSE_MUSIC = 131      # 131..134: heading and value of the music volume, then of the effects
assert PAUSE_Y_NEW[-1] <= 550

# --- addresses inside the original executable -------------------------------
GP_GET = 0x00403790        # GameParameters* GameParameters::Instance()   (clobbers eax, ecx)
GP_POINTER = 0x005E84EC    # where Instance() keeps the object once it exists
MAIN_PROGRAM = 0x005E851C  # the main program; +4 = the current game state (the main menu while in the menus)
RACE_POINTER = 0x005E8520  # the race object (getter 0x4017F0); +10h: the human players' cars,
                           # [0] player 1, [4] player 2 (taking part while its byte +308h is set);
                           # a car's vehicle is [car+44h]
LS_GET = 0x00401940        # LevelSettings*  LevelSettings::Instance()
RAND_MOD = 0x004922D0      # int rand_mod(int n) = rand() % n  (cdecl)
TEXTMGR_GET = 0x00401710   # TextManager*    TextManager::Instance()
GET_TEXT = 0x00490C70      # std::string* TextManager::GetText(std::string* out, int id, int line)
STR_CSTR = 0x004946D0      # const char* std::string::c_str()
STR_DTOR = 0x0048CA70      # std::string::~string()  (leaves a valid empty string behind)
STR_ASSIGN = 0x004954D0    # std::string::assign(const std::string&)
ADD_LABEL = 0x00413A30     # MenuItem* Menu::AddLabel(const char* text, int y)   (not selectable)
ADD_BUTTON = 0x00413C00    # MenuItem* Menu::AddButton(const char* text, int y)
SOUNDMGR_GET = 0x00401390  # SoundManager* SoundManager::Instance()
FIND_SOUND = 0x00488CA0    # Sound* SoundManager::Find(const char* name, int)
STR_MENU_TOGGLE = 0x00595620   # "MENU_toggle"
STR_CTOR = 0x00494E70      # std::string::string(const char*)
FILEMGR_GET = 0x00401550   # FileManager* FileManager::Instance()
FILE_CLOSE = 0x00450F20    # void FileManager::Close(File*)
ARCHIVE_COUNT = 0x00410F70     # number of mounted mhk2-NN.dat files (ecx = FileManager + 4)
ARCHIVE_FIND = 0x00451360      # Entry* FileManager::Find(Archive*, const char* name); size at Entry+6Ch
SETTINGS_LOAD = 0x004136F0     # GameParameters::Load(const char* file)
V11_MOUNT_HOOK = 0x0046F7E7    # startup, the mount loop: lea ecx,[esp+28h] / mov ebx,eax before the mount
V11_SKIP = 0x0046F814          # ... the end of the loop body (frees the name, next number)
HIGHSCORE_INSERT = 0x00412AE0  # Menu::InsertTimeTrialHighscore(int kart): the name is the std::string at Menu+17Ch
PAGE_SET = 0x00413DD0          # void Menu::SetPage(int page): builds the page's items
PAUSE_PAGE_DONE = 0x004146D6  # SetPage's common end (the pause pages jump there when built)
PAGE_BUILD_LAST = 0x00422420   # the last of the three page builders SetPage calls (result pages)
PAGE_UPDATE_MAIN = 0x0041D400  # int Menu::UpdateMainPages(float dt): input of the main menu pages
RESULT_UPDATE = 0x00421970     # int Menu::UpdateResultPages(float dt): result pages 0Eh..15h, the name entry among them
STRCHR = 0x00561270            # char* strchr(const char*, int) (cdecl); the name page tests a typed character with it
MENU_NAVIGATE = 0x004117D0     # void Menu::Navigate(float dt): mouse and up / down, sets the selected item
ITEMS_CLEAR = 0x004077E0       # clears the menu's item list (this = menu + 130h)
SET_TITLE = 0x00413CE0         # MenuItem* Menu::SetTitle(const char* text)
INPUT_GET = 0x004016A0         # InputController* InputController::Instance()
INPUT_READ = 0x0045C890        # float InputController::Read(const char* action): not zero = pressed
CAR_REBUILD = 0x0042BFF0       # Car: drops the physics objects before they are built again from the values
STR_MENU_BACK = 0x00597570     # "menu back"
STR_MENU_SELECT = 0x00595F1C   # "menu select"
STR_MENU_LEFT = 0x00596D4C     # "menu left"
STR_MENU_RIGHT = 0x00596D40    # "menu right"
STR_MENU_UP = 0x00596B44       # "menu up"
STR_MENU_DOWN = 0x00596B38     # "menu down"
# Held arrow keys repeat (1.12): after REP_DELAY seconds, then every REP_RATE seconds. Read from the
# keyboard's map of held keys (fn 0x45FEF0 on the object of fn 0x401A20), only while
# the game's window is active; REP_INJ is for tests (bits like REP_FIRE; bit 31: read the keyboard
# even while the window is not active). InputController::Read
# (0x45C890) answers "pressed" for an action whose REP_FIRE bit is set in this frame.
REP = 0x00885080
REP_FIRE, REP_INJ, REP_T = REP, REP + 4, REP + 8      # REP_T: four floats, the time each key is held
REP_COUNT = REP + 0x18          # the number of repeats so far (for tests)
REP_KEYS = ((0x26, STR_MENU_UP), (0x28, STR_MENU_DOWN), (0x25, STR_MENU_LEFT), (0x27, STR_MENU_RIGHT))
REP_DELAY, REP_RATE = 0.4, 0.1
KB_INSTANCE, KB_HELD = 0x00401A20, 0x0045FEF0   # the keyboard's key maps (singleton at 0x5E8534; the keyboard
                                                 # device's Read 0x45DB70 takes it so), the held key
# No input from the loading (1.13): the game loads before its frame loop starts, and window
# messages that arrive meanwhile wait. A key or mouse button that is held when the loop starts (a
# key-up lost to the developer dialogs that take the focus at the start, or Enter that started the
# game, still held) counts as a press in the first frame, so the main menu opened Rennmodus by
# itself. The frame loop's keyboard update (0x45FF30, call at 0x472F2B) and mouse update (0x4603D0,
# call at 0x472F38) are hooked: during the first INPUT_SYNC_FRAMES frames the keyboard's presses
# of the frame are dropped and the mouse's previous buttons are set to the current ones, so only a
# key or button that goes down after that is a press. INPUT_SYNC counts those frames.
KB_UPDATE, KB_UPDATE_CALL = 0x0045FF30, 0x00472F2B
KB_SET_CLEAR = 0x0045F4E0       # frees a std::set's nodes (this = the set, [esp+4] = its root)
MOUSE_UPDATE, MOUSE_UPDATE_CALL = 0x004603D0, 0x00472F38
INPUT_SYNC = 0x008850BC
INPUT_SYNC_FRAMES = 10
IMP_ACTIVEWINDOW = 0x0059539C   # GetActiveWindow
INPUT_READ_BODY = 0x0045C895
STR_PHANTOM_FMT = 0x00595EF8   # "data\Phantom\phantom-%d-%02d.mhk2"
STR_NEW_PHANTOM = 0x00595F3C   # "data\Phantom\new-phantom.mhk2"
VERSION_STRING = 0x005C38B8    # "V1.0": the first bytes of every phantom header (writable)
# import table slots
IMP_COPYFILE = 0x005951CC
IMP_LSTRCPYN = 0x00595278
IMP_SETFILEPOINTER = 0x00595280
IMP_WRITEFILE = 0x00595284
IMP_READFILE = 0x0059528C
IMP_CREATEFILE = 0x00595290
IMP_CLOSEHANDLE = 0x005952E4
IMP_WSPRINTF = 0x00595374

# --- phantom karts -------------------------------------------------------------
# A phantom file is a 6Ch byte header followed by the recording:
#   +00 char[20h] version ("V1.0")       +4C track (1..8)    +58 total time
#   +28 char[20h] id of the PC it is from   +50 class (0..4)    +5C three lap times
#                                           +54 character
# mhk2_manager keeps the player's name in bytes 8..19 and its checksum in 20..31.
PHANTOM_SIZE = 0x6C
PHANTOM_NAME = 8
PHANTOM_NAME_LEN = 12
PHANTOM_RUN = 0xFB04           # GameParameters: header of the run just driven
PHANTOM_TABLE = 0xAA04         # GameParameters: headers of all phantom files, [class * 64 + track - 1]
# The typed name has to survive until the next run is saved. It lives in a
# highscore entry the game never reaches (50 cc, track 64, rank 5), together with
# a marker, because the stock game leaves "-" and a character number there.
NAME_OFFSET = 0x2F10
NAME_MARK_OFFSET = 0x2F30
NAME_MARK = 0x454D414E         # "NAME"
V11_FILE = b"data\\mk2\\level01\\objects\\collision_border.dff\0"
V11_FILE_SIZE = 29772          # 42004 in V1.0 (the manager's TODO.txt names the same file)

# --- "60 FPS physics" switch ---------------------------------------------------
# Stored in the three padding bytes behind the bool at GameParameters+4Ch, which
# the game writes to / reads from settings.dat with the rest of the object but
# never looks at. Only this exact value means "on", so stray bytes in an old
# settings.dat cannot switch it on by accident.
PHYS_FLAG_OFFSET = 0x4C
PHYS_MAGIC = 0x463036           # bytes "60F" at +4Dh..+4Fh
REFERENCE_STEP = 0x3C888889     # float 1/60 s: the step the suspension was tuned for

# --- text ids ----------------------------------------------------------------
TXT_200CC = 0x14F          # 335: was the engine menu's "Zurück"; class names are looked up as 332 + class
TXT_250CC = 0x150          # 336: was the engine menu's hint
TXT_TUNING = 0x151         # 337: name of the tuning class (332 + 5)
TXT_HINT = 0x156           # 342: the hint's new place
TXT_TUNE_TITLE = 0xF0      # 240: title of the tuning page (233..269 are unused in text.csv)
TXT_TUNE_ROW0 = 0xF1       # 241..247: the seven kart rows (rows 1..7: 240 + row), as wsprintf formats
TXT_TUNE_ROW8 = 0xE9       # 233: "Schwerkraft" (row 8)
TXT_CHAMP_OPP, TXT_OPP_TITLE, TXT_OPP_ROW, TXT_OPP_INFO = 343, 344, 345, 346   # the championship page's button, the page "Gegner" (row 9)
TXT_CHAMP_OPP_VALUES = 319  # ... and the small line under the button
TXT_OPP_ROW_STD = 355       # row 9 at its lowest step: "Tempo: Standard"
TXT_OPP_VALUES, TXT_OPP_VALUES_STD = 308, 309     # the two values of "Gegner" in one line, the second with "Standard"
TXT_PAUSE_OPP = (317, 318)  # ... on the pause page: behind the top speed, in the tuning class / in the others
TXT_GROUP_TEXTS = (347, 349)           # the tuning page's values of "Kart", "Welt"
TXT_NEW_ROW, TXT_NEW_INFO = 356, 357   # the second row of "Gegner" (row 10); 350..354 and 358.. are the game's
TXT_INFO = (293, 294, 295, 296, 297, 298, 299, 289, TXT_OPP_INFO, TXT_NEW_INFO)   # explanation of rows 1..10
TXT_TUNING_HIDDEN = 348    # empty: the class menu's tuning row before the class is unlocked
TXT_TUNING_UNLOCKED = 589  # "tuning class unlocked" (584 + 4 would be 588, taken by 250 cc)
MAIN_Y_VERSION = 552       # the version line under the main menu's buttons (the last one, "Beenden", is at 470) and the update button
TXT_KART_BUTTON, TXT_WORLD_BUTTON = 234, 235    # the tuning page's buttons to the two pages
TXT_KART_TITLE, TXT_WORLD_TITLE = 236, 237
TXT_TUNE_RESET = 0xF8      # 248: "Zurücksetzen"
TXT_TUNE_PRESET = 0xF9     # 249: the "Vorlage" row, a wsprintf format for the name
TXT_TUNE_PRESET0 = 0xFA    # 250..265: names of the first 16 presets
TXT_TUNE_PRESET16 = 766    # 766..769: names of presets 16.. (226..228 up to 1.13-pre33; 266.. is taken)
TXT_TUNE_OWN = 278         # "Ungespeichert"
TXT_OWN_DEFAULT = 279      # default name of a slot, "Eigene %d"
TXT_OWN_TITLE = 266        # 266..277 without 270: the page of own presets (the game takes every
                           # text with an id from 400 to 499 as a track name, so 4xx is out)
TXT_OWN_BUTTON = 267       # the tuning page's button
TXT_OWN_SLOT = 268         # "Platz %d: %s"
TXT_OWN_VALUES = 269       # the values of an own slot, 10 numbers (OWN_VALUES_BUF)
OWN_VALUES_BUF = 0x180     # buffer for that text
PAUSE_FRAME = 0x400        # the pause page's stack frame; its values text at +180h (challenge: with track, driver, medals)
TXT_OWN_EMPTY = 271
assert TXT_TUNE_PRESET0 + 16 == TXT_OWN_TITLE and TXT_LIMIT[-1] < TXT_TUNE_PRESET16
assert TXT_TUNE_PRESET16 + len(TUNE_PRESETS) - 16 <= TXT_HS_PRESET0


def preset_text_id(n):
    """Text id of the name of built-in preset n."""
    return TXT_TUNE_PRESET0 + n if n < 16 else TXT_TUNE_PRESET16 + n - 16
assert len(TUNE_ROWS) == 9          # rows 10.. would need text ids of their own (row 10: TXT_NEW_ROW)
TXT_PAUSE_PLAIN, TXT_PAUSE_TUNING = 238, 239     # the pause page's line: class, (preset,) switch
TXT_PAUSE_VALUES = 229     # ... and the tuning values below it
TXT_CLASS0 = 332           # class names: 332 + class (335..337 are the patch's)
TXT_OWN_LOAD = 272         # 272..275: Laden, Speichern, Umbenennen, Löschen
TXT_OWN_RENAME_TITLE = 276
TXT_OWN_RENAME = 277       # the name page's prompt, "... Platz %d ..."
# "Weiter" and "Zurück" of the patch's pages and the engine menu: own texts since 2026-12-01 (they
# were the stock 392 and 323, which stay German in the English build)
TXT_NEXT = 125
# The ids of the game's own text.csv (the same 189 in the German and the English game) and the
# ones the patch overrides on purpose; text_overrides refuses any other stock id (2026-12-01:
# "Weiter" / "Zurück" took 120 and 110, the countdown's "GO" and "Falsche Richtung!").
STOCK_TEXT_IDS = frozenset(n for a, b in (
    (100, 104), (110, 110), (120, 123), (130, 137), (140, 147), (200, 205), (210, 220), (230, 232),
    (270, 270), (280, 287), (290, 292), (300, 304), (310, 316), (320, 323), (330, 336), (340, 341),
    (350, 354), (358, 364), (367, 383), (390, 394), (400, 407), (480, 483), (500, 504), (510, 514),
    (520, 524), (530, 534), (540, 546), (550, 556), (560, 576), (580, 585), (590, 592)) for n in range(a, b + 1))
STOCK_TEXT_OVERRIDES = frozenset((131, 132, 133, 134, 211, 212, 213, 214, 215, 216, 218, 219, 220, 285, 335, 336, 377, 531, 583))
# (377 and 531: the dead online buttons, grey since 2026-12-05)
TXT_BACK = 124
TXT_200CC_LOCKED = 0x152   # 338: greyed-out "200 cc"
TXT_PH_TRANSFER = 377      # the result list's "Phantom Kart übertragen" (online, dead): grey
TXT_PH_LOAD = 531          # the time trial browser's "Lade Phantom Kart" (online, dead): grey
TXT_250CC_LOCKED = 0x153   # 339: greyed-out "250 cc"
TXT_CHAMP2_UNLOCKED = 0x244        # 580 + class: "championship 2 unlocked in this class" (stock: 580..582)
TXT_CHAMP2_UNLOCKED_250 = 0x24C    # 588, because 580 + 4 is the stock text "championship 1 unlocked in 100 cc"
# engine class menu rows; the stock page: heading 200, line 240, classes 260/300/340, line 400, hint 430, back 520
MENU_Y_HEADING = 160
MENU_Y_TOP_LINE = 200
MENU_Y_CLASSES = (218, 254, 290, 326, 362, 398)
MENU_Y_LINE = 442          # separator below the class list
MENU_Y_HINT = 464          # "win both championships first" hint
MENU_Y_BACK = 526
TXT_PHYS_OFF = 0xDE        # 222: "Aus" ("An" is the next id), the switch on the pause page
TXT_BACK_OPTIONS = 0xD9    # 217: the options menu's own "Zurück"
# The options menu (patch 1.11, the user asked on 2026-11-28): one white line per setting, under
# two orange group headings. The stock items stay: 0 heading music (text 211, now the heading
# "Ton und Bild"), 1 its value (212, now "Musik: %d %%"), 2 heading effects (213, now empty),
# 3 its value (214), 4 "Auflösung wählen", 5 heading quality (216, now the heading "Spiel"),
# 6 its value (218..220, now "Qualität: ..."). The patch adds 7 "Alles freigeschaltet",
# 8 "60-FPS-Fahrphysik", 9 "V1.1-Daten" and 10 "Zurück".
OPTIONS_Y_STOCK = (160, 200, 250, 290, 350, 410, 450)
OPTIONS_Y = (112, 148, 148, 182, 216, 300, 250)
OPTIONS_Y_SWITCHES = (336, 370, 404, 438)
OPTIONS_Y_BACK = 490
OPTIONS_ITEM_UNLOCK, OPTIONS_ITEM_PHYS, OPTIONS_ITEM_V11, OPTIONS_ITEM_UPD, OPTIONS_ITEM_BACK = 7, 8, 9, 10, 11
# Two columns (1.12): the items show the values only, centred at 400 + OPTIONS_X_VALUES; labels
# behind "Zurück" (items 12..19) the names, right-aligned up to 800 + OPTIONS_X_NAMES
OPTIONS_X_NAMES, OPTIONS_X_VALUES = -410.0, 155.0   # wider than the tuning pages: "60 FPS driving physics", "An (Neustart)"
OPTIONS_NAMED = (1, 3, 4, 6, OPTIONS_ITEM_UNLOCK, OPTIONS_ITEM_PHYS, OPTIONS_ITEM_V11, OPTIONS_ITEM_UPD)
OPTIONS_ITEM_NAMES = OPTIONS_ITEM_BACK + 1
TXT_OPT_NAMES = 701                 # 701..708 the names, 709..716 the same in orange (selected)
TXT_OPT_GROUPS = (211, 216)        # "Ton und Bild", "Spiel"
TXT_OPT_EMPTY = 213
TXT_OPT_VOLUMES = (212, 214)
TXT_OPT_QUALITY = 218              # 218..220
TXT_UNLOCK_OFF = 177               # 177 / 178: "Alles freigeschaltet: Aus" / "...: An"
TXT_PHYS_OPT_OFF = 179             # 179 / 180: "60-FPS-Fahrphysik: Aus" / "...: An"
TXT_V11_OFF = 181                  # 181 / 182: "V1.1-Daten: Aus" / "...: An"; 183 / 184 the same,
                                   # "(nach Neustart)": the data loaded now differ from the switch
TXT_V11_BUILTIN = 126              # "An (Spieldaten)", grey: mhk2-00.dat has the V1.1 files itself (the
                                   # English game; user 2026-12-01), the line is a label, always on
TXT_UPD_ON = 185                   # 185 / 186: "Nach Updates suchen: An" / "...: Aus" (on first: the
                                   # marker means off)
TXT_UPD_BUTTON = 187               # the main menu's button, "Update %s verfügbar" (the release's tag)
# The update check (runtime block behind the challenge's, in the free rest of the _rwdseg page;
# the buffer for GitHub's answer fills the page from 0x885500 up to its end at 0x886000).
UPD_DATA = 0x00885200
UPD_STATE, UPD_ITEM, UPD_SHOWN, UPD_TID = (UPD_DATA + 4 * k for k in range(4))
UPD_TAG = UPD_DATA + 0x10          # the latest release's tag without the "v" ("1.12"), 16 bytes
UPD_BUF = 0x00885500                # behind the counter of hide_faces (0x885404); the tag comes at about 1.4 KB
UPD_BUF_SIZE = 0x00886000 - UPD_BUF
# UPD_STATE: 0 not asked yet, 1 asking, 2 the latest release is not newer, 3 it is newer (the
# button shows), 4 failed (no network, no answer, no tag), 5 the switch is off, 6 a test build
UPD_IDLE, UPD_ASKING, UPD_CURRENT, UPD_NEWER, UPD_FAILED, UPD_SWITCHED_OFF, UPD_TEST_BUILD = range(7)
UPD_HOST = "api.github.com"
UPD_PATH = "/repos/Markimk13/mhk2-experiments/releases/latest"
UPD_URL = "https://github.com/Markimk13/mhk2-experiments/releases/latest"
UPD_AGENT = "MHK2-Patch"
UPD_PATTERN = '"tag_name":"v'
UPD_TEST_MARK = b"MHK2UPD"         # test builds set the byte behind it to 0 (pu_noinst.apply)
UPD_FLAGS = 0x84880200             # INTERNET_FLAG_RELOAD, _NO_CACHE_WRITE, _SECURE, _NO_COOKIES, _NO_UI
MAIN_Y_UPDATE = 515                # the button, with a gap below "Beenden" (470), above the version line
IMP_LOADLIBRARY = 0x005952F8
IMP_SETENDOFFILE = 0x005951E0
IMP_GETPROCADDRESS = 0x005952FC
IMP_SHELLEXECUTE = 0x00595334
IMP_HTTPOPENREQUEST = 0x00595598
IMP_HTTPSENDREQUEST = 0x0059559C
IMP_INTERNETREADFILE = 0x005955A0
IMP_INTERNETCLOSE = 0x005955A8
IMP_INTERNETOPEN = 0x005955AC
IMP_INTERNETCONNECT = 0x005955B0
MENU_ITEM_SIZE = 0x54

TXT_GROUP = "<color 255 170 0 255>%s</color>"     # "Kart:" / "Welt:" / "Gegner:" in the values text

# The patch's texts in German (the game's language) and English. Only these texts change; the
# rest of the menus comes from the game's own text.csv. Both go into text-20.csv, the file the
# German game reads; --lang picks one. Each language has the same keys.
TEXTS = {
    "de": {
        "phys": "60-FPS-Fahrphysik", "off": "Aus", "on": "An", "tuning": "Tuning",
        "unlock_all": "Alles freigeschaltet",
        "v11": "V1.1-Daten", "v11_builtin": "An (Spieldaten)", "restart": "(Neustart)", "res": "Auflösung", "res_button": "Wählen",
        "upd": "Nach Updates suchen", "upd_button": "Update auf %s verfügbar", "groups": ("Ton und Bild", "Spiel"),
        "opt_volumes": ("Musik", "Effekte"), "quality": "Qualität", "qualities": ("Niedrig", "Mittel", "Hoch"),
        "rows": ("Übersetzung", "Motorkraft", "Haftung", "Gewicht", "Bremsen", "Lenkung",
                 "Anpressdruck", "Schwerkraft"),
        "limit": ("Am Limit: extrem, aber noch fahrbar", "Hart am Limit: gerade noch fahrbar"),
        "points": "Anspruch %d, Risiko %d", "points_low": "Anspruch %%d (Am Limit ab %d), Risiko %%d",
        "points_over": "Anspruch %%d, Risiko %%d: zu riskant (fahrbar bis %d)",
        "next": "Weiter", "back": "Zurück",
        "kart": "Kart", "world": "Welt", "reset": "Zurücksetzen", "preset": "Vorlage",
        "presets": tuple(name for name, _ in TUNE_PRESETS),
        "unsaved": "Ungespeichert", "own_default": "Eigene", "own": "Eigene Vorlagen",
        "pick_heads": ("Eigene", "Schnell", "Anders fahren", "Klassen"),
        "pick_changed": "Geändert", "edit": "Bearbeiten",
        "edit_title": "%s", "edit_changed": " (geändert)",
        "edit_buttons": ("Speichern", "Umbenennen", "Löschen", "Zurücksetzen", "Zurück"),
        "ph_transfer": "Phantom Kart übertragen", "ph_load": "Lade Phantom Kart",
        "edit_full": "Alle 8 Plätze sind belegt: lösche zuerst eine Eigene Vorlage.",
        "conf_tune": "Werte zurücksetzen?", "conf_tune_info": "Alle Werte gehen zurück auf %s.",
        "slot": "Platz", "empty": "(leer)", "load": "Laden", "save": "Speichern",
        "rename": "Umbenennen", "delete": "Löschen", "rename_title": "Vorlage umbenennen",
        "rename_prompt": "Neuer Name für Platz %d:<br>(leer lassen für den Standardnamen)",
        "hint": "Bevor Du eine höhere Leistungsklasse wählen kannst,"
                "<br>musst Du zuerst beide Meisterschaften gewinnen!",
        "unlock": "Du hast die %s Meisterschaft<br>in der %scc-Klasse freigeschaltet!",
        "first": "erste", "second": "zweite",
        "tuning_unlocked": "Du hast die Tuning-Klasse<br>und %d versteckte Erfolge freigeschaltet!",
        "ach_hidden": ("?", "Ein versteckter Erfolg.<br>Gewinne Meisterschaft 2 in 250 cc, um ihn zu sehen."),
        "hs_tune": "Tuning: %s", "hs_tune_other": "andere Werte",
        "opp": "Gegner", "opp_row": "Tempo", "std": "Standard", "class": "Klasse", "top": "Top speed:", "top_about": "ca. %d km/h",
        "ch_left": "Noch %d m",
        "ch_mode": "Herausforderung", "duel": "Duell", "ch_random": "Zufall", "ch_daily": "Täglich",
        "ch_draw": "Strecke: %s, %d m ab %d %%<br>Fahrer: %s",
        "ch_best": "Deine Bestzeit heute: %s", "ch_best_none": "Heute noch keine Zeit",
        "ch_p_daily": "Tägliche Herausforderung:", "ch_p_random": "Zufällige Herausforderung:",
        "ch_p_date": "%02d.%02d.%d", "ch_l_date": "%02d.%02d.", "ch_p_best": "Bestzeit:", "ch_p_best_none": "noch keine Zeit",
        "ch_p_seed": "Seed %u", "ch_p_track": "Strecke:", "ch_p_from": "%d m ab %d %%", "ch_p_driver": "Fahrer:",
        "ch_r_time": "Deine Zeit: %s", "ch_r_best": "Bestzeit: %s", "ch_r_new": "Neue Bestzeit!",
        "ch_save": "Speichern", "ch_saved": "Gespeichert", "ch_list": "Gespeicherte",
        "conf": ("Herausforderung löschen?", "Vorlage löschen?", "Vorlage überschreiben?"),
        "conf_delete": "Ja, löschen", "conf_overwrite": "Ja, überschreiben", "conf_cancel": "Abbrechen",
        "conf_reset": ("Statistik zurücksetzen?", "Erfolge zurücksetzen?"), "conf_reset_yes": "Ja, zurücksetzen",
        "conf_reset_info": ("Alle Zahlen der Statistik gehen auf null.<br>Deine Erfolge bleiben.",
                            "Alle Erfolge und ihr Stand gehen auf null.<br>Deine Statistik bleibt."),
        "st_reset": "Statistik zurücksetzen", "ach_reset": "Erfolge zurücksetzen",
        "chl_title": "Gespeichert", "chl_row": "%s, %d m ab %d %%, %d km/h",
        "chl_empty": "Noch keine Herausforderung gespeichert", "chl_play": "Spielen",
        "chl_seed": "Seed eingeben", "chl_seed_title": "Seed eingeben",
        "chl_seed_prompt": "Gib den Seed einer Herausforderung ein:", "chl_count": "%d von %d",
        "chl_seed_bad": "Kein gültiger Seed (höchstens 4294967295):",
        "ch_best_any": "Deine Bestzeit: %s", "ch_best_any_none": "Noch keine Zeit",
        "ch_draw_seed": "Strecke: %s, %d m ab %d %%<br>Fahrer: %s, Seed %u",
        "rs": ("Spitze:", "Schnitt:", "Unfälle:", "Power-ups:", "%d eingesetzt, %d Treffer, %d-mal getroffen"),
        "st_popup": "Erfolg:", "st_button": "Statistik", "st_title": "Statistik", "ach_title": "Erfolge",
        "st_ach": "Erfolge: %d von %d", "st_none": "noch keiner",
        "st_names": (("Rennzeit", "Gefahrene Strecke", "Höchstgeschwindigkeit", "Bester Schnitt", "Rennen", "Siege"),
                     ("Mittlerer Platz", "Meisterschaften", "Neue Bestzeiten", "Herausforderungen"),
                     ("Tägliche Serie", "Power-ups", "Von Power-ups getroffen", "Unfälle")),
        "st_l1": "%d h %02d min<br>%d km<br>%d km/h<br>%d km/h (%s)<br>%d, davon %d gegen Computer-Karts<br>%d",
        "st_l2": "%d.%d<br>%d<br>%d im Zeitfahren<br>%d: {gold}, {silver}, {bronze}, ohne %d",
        "st_l3": "%d Tage, die längste %d Tage<br>%d eingesetzt, %d Treffer<br>%d-mal<br>%d",
        "ach_done": "Erreicht!", "ach_prog": "Stand: %d von %d", "ach_presets": "Gewinne noch mit jeder dieser %d Vorlagen ein Rennen: %s.",
        "ach": {"m50": ("Meister 50 cc", "Gewinne eine Meisterschaft in 50 cc."),
                "m100": ("Meister 100 cc", "Gewinne eine Meisterschaft in 100 cc."),
                "m150": ("Meister 150 cc", "Gewinne eine Meisterschaft in 150 cc."),
                "m200": ("Meister 200 cc", "Gewinne eine Meisterschaft in 200 cc."),
                "m250": ("Meister 250 cc", "Gewinne eine Meisterschaft in 250 cc."),
                "mtune": ("Tuning-Meister", "Gewinne eine Meisterschaft in der Tuning-Klasse."),
                "grand": ("Großmeister", "Gewinne jede Meisterschaft in jeder Klasse."),
                "kmh250": ("250 km/h", "Fahre in 250 cc 250 km/h schnell."),
                "kmh500": ("500 km/h", "Fahre 500 km/h schnell, bevor Du in diesem Rennen eine Turbodose einsetzt."),
                "km100": ("100 km", "Fahre insgesamt 100 km."),
                "km1000": ("1000 km", "Fahre insgesamt 1000 km."),
                "gold": ("Gold!", "Gewinne eine Goldmedaille in einer Herausforderung."),
                "dgold10": ("Goldene Tage", "Gewinne an 10 Tagen Gold in der täglichen Herausforderung."),
                "week": ("Eine Woche", "Fahre die tägliche Herausforderung an 7 Tagen hintereinander."),
                "records10": ("Phantomjäger", "Schlage im Zeitfahren 10-mal Dein eigenes Phantom."),
                "tempo200": ("Tempo 200 %", "Gewinne ein Rennen gegen Computer-Karts mit Tempo 200 %."),
                "used100": ("Power-up-Profi", "Setze 100 Power-ups ein."),
                "noitems": ("Ohne Hilfe", "Gewinne ein Rennen, ohne ein Power-up einzusammeln."),
                "f1": ("Formel 1", "Gewinne ein Rennen in der Tuning-Klasse mit der Vorlage Formel 1."),
                "presets": ("Alle Vorlagen", "Gewinne mit jeder der %d Vorlagen ab Rakete ein Rennen." % len(PRESETS_OWN)),
                "ch50": ("Herausforderer", "Fahre 50 Herausforderungen zu Ende."),
                "perfect": ("Perfektes Rennen", "Gewinne ein Rennen in 150 cc bis 250 cc ohne Unfall und ohne Treffer."),
                "allhit": ("Jeder kriegt was", "Triff in einem Rennen jedes andere Kart mit einem Power-up."),
                "lapshit": ("Erzfeind", "Triff dasselbe Kart in jeder der drei Runden eines Rennens."),
                "escape": ("Entkommen", "Lass eine Lenkrakete, die Dich im Visier hat, höchstens %d m neben Dir explodieren:"
                           " ohne Schutzschild, Blaulicht und Zurücksetzen." % PU_ESCAPE_M),
                "sniper": ("Scharfschütze", "Triff ein Kart mit einer Glibberkugel, die mindestens %d m weit geflogen ist."
                           % PU_SNIPER_M),
                "xfield": ("Rückspiegel", "Triff ein Kart direkt hinter Dir mit dem X-Feld."),
                "fake": ("Täuschung", "Leg eine Fakebox neben eine echte Item-Box und triff damit ein Kart."),
                "hole": ("Volltreffer", "Wirf ein Wurfloch genau vor das Kart vor Dir."),
                "shield": ("Abgeprallt", "Lass eine Lenkrakete an Deinem Schutzschild abprallen."),
                "hits500": ("Power-up-Meister", "Triff %d-mal ein Kart mit einem Power-up." % HITS_N),
                "boxes": ("Geschenkesammler", "Sammle in jeder der drei Runden eines Rennens jede Item-Box ein."
                          " Eine aus jeder Reihe genügt."),
                "comeback": ("Aufholjagd", "Gewinne ein Rennen, in dem Du zu Beginn der letzten Runde Letzter warst."),
                "ram": ("Platz da!", "Ramme mit dem Blaulicht ein Kart, sodass es einen Unfall baut oder von der Strecke fällt."),
                "crashes15": ("Stehaufmännchen", "Gewinne ein Rennen in 150 cc bis 250 cc trotz mindestens %d Unfällen."
                              % CRASHES_N),
                "photo": ("Turbofinish", "Überhole in den letzten %d Sekunden eines Rennens mit der Turbodose zum Sieg."
                          % PHOTO_S)},
        "medals": ("Gold", "Silber", "Bronze"),
        "volumes": ("Lautstärke Musik", "Lautstärke Effekte"),
        "ch_r_medals": ("Goldmedaille!", "Silbermedaille!", "Bronzemedaille!"),
        "ch_r_none": "Keine Medaille",
        "chars": ("Moorhuhn", "Lesshuhn", "Moorfrosch", "Pumpkin", "Schneemann", "Kröt", "Hank"),
        "new_row": "Verbesserte Gegner", "new_short": "verbessert",
        "new_info": "Wie viele der sechs Computer-Karts fahren die<br>gelernte Linie? Sie bremsen vor Kurven und"
                    "<br>kommen seltener von der Strecke ab. 0: wie im Spiel",
        "opp_info": "Wie schnell fahren die Computer-Karts?"
                    "<br>Standard: bis 150 cc 0 %, 200 cc 50 %, ab 250 cc 100 %"
                    "<br>0 %: gebremst wie im Spiel, 100 %: Vollgas wie Du"
                    "<br>über 100 %: mehr Motorkraft als Du, -100 %: Schritttempo",
        "info": ("Länge der Übersetzung, wie der Faktor einer Klasse:<br>länger: höhere Höchstgeschwindigkeit."
                 "<br>150 cc: 1.30, 200 cc: 1.47, 250 cc: 1.55",
                 "Schub des Motors, und wie viel davon die Reifen<br>auf die Straße bringen."
                 "<br>150 cc: 100 %, 200 cc: 150 %, 250 cc: 200 %",
                 "Griff der Reifen, seitlich und in Fahrtrichtung.<br>Wenig Haftung: die Räder drehen durch,"
                 "<br>das Kart rutscht. 100 %: der Wert der Figur",
                 "Masse des Karts. Leicht: schneller Antritt, aber<br>weniger Höchstgeschwindigkeit."
                 "<br>100 %: der Wert der Figur",
                 "Bremskraft.<br>100 %: der Wert der Figur",
                 "Größter Lenkeinschlag.<br>100 %: der Wert der Figur",
                 "Drückt das Kart mit der Geschwindigkeit auf die Straße:<br>mehr Griff in Kurven,"
                 " weniger Höchstgeschwindigkeit.<br>100 %: der Wert der Figur",
                 "Schwerkraft des ganzen Rennens: alle Karts<br>und losen Gegenstände."
                 "<br>100 %: wie im Spiel. Wenig: weite Sprünge"),
    },
    "en": {
        "phys": "60 FPS driving physics", "off": "Off", "on": "On", "tuning": "Tuning",
        "unlock_all": "Everything unlocked",
        "v11": "V1.1 data", "v11_builtin": "On (game data)", "restart": "(restart)", "res": "Resolution", "res_button": "Choose",
        "upd": "Check for updates", "upd_button": "Update to %s available", "groups": ("Sound and graphics", "Game"),
        "opt_volumes": ("Music", "Effects"), "quality": "Quality", "qualities": ("Low", "Medium", "High"),
        "rows": ("Gearing", "Engine power", "Grip", "Weight", "Brakes", "Steering",
                 "Downforce", "Gravity"),
        "limit": ("Pushing the limits: still raceable", "Right at the limit: only just raceable"),
        "points": "challenge %d, risk %d", "points_low": "Challenge %%d (pushing the limits from %d), risk %%d",
        "points_over": "Challenge %%d, risk %%d: too risky (raceable up to %d)",
        "next": "Next", "back": "Back",
        "kart": "Kart", "world": "World", "reset": "Reset", "preset": "Preset",
        "presets": ("50 cc", "100 cc", "150 cc", "200 cc", "250 cc", "Rocket", "Formula 1",
                    "Rally", "Black Ice", "Brake Failure", "Heavyweight", "Featherweight",
                    "Feather Light", "300 cc", "Snail", "Madness", "Moon Ride", "Moon Rocket",
                    "Jupiter", "Maximum Energy"),
        "unsaved": "Unsaved", "own_default": "Custom", "own": "Own presets",
        "pick_heads": ("Own", "Fast", "Different", "Classes"),
        "pick_changed": "Changed", "edit": "Edit",
        "edit_title": "%s", "edit_changed": " (changed)",
        "edit_buttons": ("Save", "Rename", "Delete", "Reset", "Back"),
        "ph_transfer": "Transfer Phantom Kart", "ph_load": "Load Phantom Kart",
        "edit_full": "All 8 slots are taken: delete an own preset first.",
        "conf_tune": "Reset the values?", "conf_tune_info": "All values go back to %s.",
        "slot": "Slot", "empty": "(empty)", "load": "Load", "save": "Save",
        "rename": "Rename", "delete": "Delete", "rename_title": "Rename preset",
        "rename_prompt": "New name for slot %d:<br>(leave empty for the default name)",
        "hint": "Before you can choose a higher engine class,"
                "<br>you have to win both championships first!",
        "unlock": "You have unlocked the %s championship<br>in the %scc class!",
        "first": "first", "second": "second",
        "tuning_unlocked": "You have unlocked the tuning class<br>and %d hidden achievements!",
        "ach_hidden": ("?", "A hidden achievement.<br>Win championship 2 in 250 cc to see it."),
        "hs_tune": "Tuning: %s", "hs_tune_other": "other values",
        "opp": "Opponents", "opp_row": "Pace", "std": "default", "class": "Class", "top": "Top speed:", "top_about": "about %d km/h",
        "ch_left": "%d m to go",
        "ch_mode": "Challenge", "duel": "Duel", "ch_random": "Random", "ch_daily": "Daily",
        "ch_draw": "Track: %s, %d m from %d %%<br>Driver: %s",
        "ch_best": "Your best time today: %s", "ch_best_none": "No time yet today",
        "ch_p_daily": "Daily challenge:", "ch_p_random": "Random challenge:",
        "ch_p_date": "%02d/%02d/%d", "ch_l_date": "%02d/%02d", "ch_p_best": "Best time:", "ch_p_best_none": "no time yet",
        "ch_p_seed": "seed %u", "ch_p_track": "Track:", "ch_p_from": "%d m from %d %%", "ch_p_driver": "Driver:",
        "ch_r_time": "Your time: %s", "ch_r_best": "Best time: %s", "ch_r_new": "New best time!",
        "ch_save": "Save", "ch_saved": "Saved", "ch_list": "Saved list",
        "conf": ("Delete challenge?", "Delete preset?", "Overwrite preset?"),
        "conf_delete": "Yes, delete", "conf_overwrite": "Yes, overwrite", "conf_cancel": "Cancel",
        "conf_reset": ("Reset stats?", "Reset achievements?"), "conf_reset_yes": "Yes, reset",
        "conf_reset_info": ("All numbers of the stats go back to zero.<br>Your achievements stay.",
                            "All achievements and their progress go back to zero.<br>Your stats stay."),
        "st_reset": "Reset stats", "ach_reset": "Reset achievements",
        "chl_title": "Saved", "chl_row": "%s, %d m from %d %%, %d km/h",
        "chl_empty": "No challenge saved yet", "chl_play": "Play",
        "chl_seed": "Enter seed", "chl_seed_title": "Enter seed",
        "chl_seed_prompt": "Type the seed of a challenge:", "chl_count": "%d of %d",
        "chl_seed_bad": "Not a valid seed (at most 4294967295):",
        "ch_best_any": "Your best time: %s", "ch_best_any_none": "No time yet",
        "ch_draw_seed": "Track: %s, %d m from %d %%<br>Driver: %s, seed %u",
        "rs": ("Top speed:", "Average:", "Crashes:", "Power-ups:", "%d used, %d hits, hit %d times"),
        "st_popup": "Achievement:", "st_button": "Stats", "st_title": "Stats", "ach_title": "Achievements",
        "st_ach": "Achievements: %d of %d", "st_none": "none yet",
        "st_names": (("Race time", "Distance driven", "Top speed", "Best average", "Races", "Wins"),
                     ("Mean place", "Championships", "New records", "Challenges"),
                     ("Daily streak", "Power-ups", "Hit by power-ups", "Crashes")),
        "st_l1": "%d h %02d min<br>%d km<br>%d km/h<br>%d km/h (%s)<br>%d, %d against computer karts<br>%d",
        "st_l2": "%d.%d<br>%d<br>%d in time trials<br>%d: {gold}, {silver}, {bronze}, no medal %d",
        "st_l3": "%d days, the longest %d days<br>%d used, %d hits<br>%d times<br>%d",
        "ach_done": "Earned!", "ach_prog": "Progress: %d of %d", "ach_presets": "Win one race with each of these %d presets: %s.",
        "ach": {"m50": ("Champion 50 cc", "Win a championship in 50 cc."),
                "m100": ("Champion 100 cc", "Win a championship in 100 cc."),
                "m150": ("Champion 150 cc", "Win a championship in 150 cc."),
                "m200": ("Champion 200 cc", "Win a championship in 200 cc."),
                "m250": ("Champion 250 cc", "Win a championship in 250 cc."),
                "mtune": ("Tuning champion", "Win a championship in the tuning class."),
                "grand": ("Grand champion", "Win every championship in every class."),
                "kmh250": ("250 km/h", "Drive 250 km/h in 250 cc."),
                "kmh500": ("500 km/h", "Drive 500 km/h before you use a turbo can (Turbodose) in that race."),
                "km100": ("100 km", "Drive 100 km in all."),
                "km1000": ("1000 km", "Drive 1000 km in all."),
                "gold": ("Gold!", "Win a gold medal in a challenge."),
                "dgold10": ("Golden days", "Win gold in the daily challenge on 10 days."),
                "week": ("One week", "Drive the daily challenge on 7 days in a row."),
                "records10": ("Phantom hunter", "Beat your own phantom 10 times in time trials."),
                "tempo200": ("Pace 200 %", "Win a race against computer karts at Pace 200 %."),
                "used100": ("Power-up pro", "Use 100 power-ups."),
                "noitems": ("No help", "Win a race without picking up a power-up."),
                "f1": ("Formula 1", "Win a race in the tuning class with the preset Formula 1."),
                "presets": ("All presets", "Win a race with each of the %d presets from Rocket on." % len(PRESETS_OWN)),
                "ch50": ("Challenger", "Finish 50 challenges."),
                "perfect": ("Perfect race", "Win a race in 150 cc to 250 cc without a crash and without a hit."),
                "allhit": ("Something for everyone", "Hit every other kart with a power-up in one race."),
                "lapshit": ("Arch enemy", "Hit the same kart in each of the three laps of a race."),
                "escape": ("Escaped", "Let a homing rocket (Lenkrakete) that has locked onto you explode at most %d m from you,"
                           " without a shield, blue light or reset." % PU_ESCAPE_M),
                "sniper": ("Sniper", "Hit a kart with a slime ball (Glibberkugel) that flew at least %d m." % PU_SNIPER_M),
                "xfield": ("Rear mirror", "Hit the kart right behind you with the X field (X-Feld)."),
                "fake": ("Decoy", "Drop a fake box (Fakebox) next to a real item box and hit a kart with it."),
                "hole": ("Bull's eye", "Throw a hole (Wurfloch) right in front of the kart ahead of you."),
                "shield": ("Bounced off", "Let a homing rocket (Lenkrakete) bounce off your shield (Schutzschild)."),
                "hits500": ("Power-up master", "Hit a kart with a power-up %d times." % HITS_N),
                "boxes": ("Gift collector", "Pick up every item box in each of the three laps of a race."
                          " One of each row is enough."),
                "comeback": ("Comeback", "Win a race in which you were last at the start of the last lap."),
                "ram": ("Make way!", "Ram a kart with the blue light (Blaulicht) so that it crashes or falls off the track."),
                "crashes15": ("Never give up", "Win a race in 150 cc to 250 cc in spite of at least %d crashes."
                              % CRASHES_N),
                "photo": ("Turbo finish", "Overtake for the win in the last %d seconds of a race, with a turbo can"
                          " (Turbodose) on." % PHOTO_S)},
        "medals": ("Gold", "Silver", "Bronze"),
        "volumes": ("Music volume", "Effects volume"),
        "ch_r_medals": ("Gold medal!", "Silver medal!", "Bronze medal!"),
        "ch_r_none": "No medal",
        "chars": ("Moorhuhn", "Lesshuhn", "Moorfrosch", "Pumpkin", "Snowman", "Kröt", "Hank"),
        "new_row": "Improved opponents", "new_short": "improved",
        "new_info": "How many of the six computer karts drive the<br>learned line? They brake before corners and"
                    "<br>leave the track less often. 0: as in the game",
        "opp_info": "How fast do the computer karts drive?"
                    "<br>Default: up to 150 cc 0 %, 200 cc 50 %, from 250 cc 100 %"
                    "<br>0 %: held back as in the game, 100 %: full throttle like you"
                    "<br>above 100 %: more engine power than you, -100 %: walking pace",
        "info": ("Length of the gearing, like the factor of a class:<br>longer: higher top speed."
                 "<br>150 cc: 1.30, 200 cc: 1.47, 250 cc: 1.55",
                 "Thrust of the engine, and how much of it the tyres<br>put on the road."
                 "<br>150 cc: 100 %, 200 cc: 150 %, 250 cc: 200 %",
                 "Grip of the tyres, sideways and in the driving direction.<br>Little grip: the wheels spin,"
                 "<br>the kart slides. 100 %: the character's value",
                 "Mass of the kart. Light: quick off the line, but<br>a lower top speed."
                 "<br>100 %: the character's value",
                 "Brake force.<br>100 %: the character's value",
                 "Largest steering angle.<br>100 %: the character's value",
                 "Presses the kart onto the road with its speed:<br>more grip in corners,"
                 " less top speed.<br>100 %: the character's value",
                 "Gravity of the whole race: every kart<br>and loose object."
                 "<br>100 %: as in the game. Little: long jumps"),
    },
}
assert all(TEXTS[lang].keys() == TEXTS["de"].keys() for lang in TEXTS)
assert all(len(TEXTS[lang]["info"]) == PRESET_VALUES for lang in TEXTS)
assert all(len(TEXTS[lang]["presets"]) == len(TUNE_PRESETS) and len(TEXTS[lang]["limit"]) == len(TXT_LIMIT)
           and len(TEXTS[lang]["rows"]) == PRESET_VALUES for lang in TEXTS)


def text_overrides(lang="de", version=None, lines_only=False):
    """The contents of text-20.csv in one language; version = the patch version on the main menu.
    lines_only: the (id, text) pairs instead."""
    t = TEXTS[lang]
    title = "<font 30px_redoutline>%s</font>"
    row = dict(zip(range(TXT_TUNE_ROW0, TXT_TUNE_ROW0 + 7), t["rows"][:7]))
    r = t["rows"]
    values = ("<scale 0.6>" + TXT_GROUP % (t["kart"] + ":")
              + " %s %%d.%%02d, %s %%d %%%%, %s %%d %%%%,<br>" % r[0:3]
              + "%s %%d %%%%, %s %%d %%%%, %s %%d %%%%, %s %%d %%%%<br>" % r[3:7]
              + TXT_GROUP % (t["world"] + ":") + " %s %%d %%%%" % r[7])
    restart = " " + t["restart"]
    lines = [
        (222, t["off"]), (223, t["on"]),
        (TXT_OPT_GROUPS[0], title % t["groups"][0]), (TXT_OPT_GROUPS[1], title % t["groups"][1]),
        (TXT_OPT_EMPTY, ""),
        (TXT_OPT_VOLUMES[0], "%d %%"), (TXT_OPT_VOLUMES[1], "%d %%"), (215, t["res_button"]),
    ] + [(TXT_OPT_QUALITY + k, q) for k, q in enumerate(t["qualities"])] + [
        (TXT_UNLOCK_OFF, t["off"]), (TXT_UNLOCK_OFF + 1, t["on"]),
        (TXT_PHYS_OPT_OFF, t["off"]), (TXT_PHYS_OPT_OFF + 1, t["on"]),
        (TXT_V11_OFF, t["off"]), (TXT_V11_OFF + 1, t["on"]),
        (TXT_V11_OFF + 2, t["off"] + restart), (TXT_V11_OFF + 3, t["on"] + restart),
        (TXT_V11_BUILTIN, "<color 150 150 150 255>%s</color>" % t["v11_builtin"]),
        (TXT_UPD_ON, t["on"]), (TXT_UPD_ON + 1, t["off"]),
    ] + [(TXT_OPT_NAMES + k + 8 * sel, "<halign right>" + (TXT_GROUP % name if sel else name))
         for sel in (0, 1)
         for k, name in enumerate(t["opt_volumes"] + (t["res"], t["quality"], t["unlock_all"], t["phys"], t["v11"], t["upd"]))] + [
        (TXT_UPD_BUTTON, "<scale 0.7><marker> <color 120 255 120 255>%s</color> <marker></scale>" % t["upd_button"]),
        (240, title % t["tuning"]),
        (TXT_TUNE_ROW0, r[0] + ": %d.%02d"),
    ] + [(n, row[n] + ": %d %%") for n in range(TXT_TUNE_ROW0 + 1, TXT_TUNE_ROW0 + 7)] + [
        (TXT_TUNE_ROW8, r[7] + ": %d %%"),
    ] + [(TXT_LIMIT[n], "<scale 0.6><color %s>%s</color> <color %s>(%s)</color></scale>"
          % (color, text, LIMIT_GREY, t["points"])) for n, (color, text) in enumerate(zip(LIMIT_COLORS, t["limit"]))] + [
        (TXT_LIMIT_LOW, "<scale 0.6><color %s>%s</color></scale>" % (LIMIT_GREY, t["points_low"] % LIMIT_PUSH_MIN)),
        (TXT_LIMIT_OVER, "<scale 0.6><color %s>%s</color></scale>"
         % (LIMIT_OVER_COLOR, t["points_over"] % (LIMIT_RISK_MAX - 1))),
        (234, t["kart"]), (235, t["world"]),
        (236, title % t["kart"]), (237, title % t["world"]),
        (248, t["reset"]), (249, t["preset"] + ": %s"),
    ] + [(preset_text_id(n), name) for n, name in enumerate(t["presets"])] + [
        (TXT_TUNE_OWN, t["unsaved"]),
        (TXT_PICK, "<scale 0.6><marker> %s <marker></scale>"),
        (TXT_PICK_ON, "<scale 0.6><color 120 230 120 255><marker> %s <marker></color></scale>"),
        (TXT_PICK_NONE, "<scale 0.6><color 150 150 150 255>%s</color></scale>" % t["empty"]),
        (TXT_PICK_CHANGED, t["pick_changed"]), (TXT_PICK_EDIT, t["edit"]),
    ] + [(TXT_PICK_HEAD0 + k, "<scale 0.7>" + TXT_GROUP % h + "</scale>")
         for k, h in enumerate(t["pick_heads"])] + [
        (TXT_EDIT_TITLE, title % t["edit_title"]),
        (TXT_EDIT_CHANGED, "%s<scale 0.6>" + t["edit_changed"] + "</scale>"),
        (TXT_EDIT_FULL, "<scale 0.6><color 255 140 90 255>%s</color></scale>" % t["edit_full"]),
        (TXT_CONF_TUNE_TITLE, title % t["conf_tune"]),
        (TXT_CONF_TUNE_INFO, "<scale 0.7>%s</scale>" % t["conf_tune_info"]),
    ] + [(TXT_EDIT_BUTTON0 + k, b) for k, b in enumerate(t["edit_buttons"])] + [
        (TXT_EDIT_CAPTION0, "<scale 0.65>" + TXT_GROUP % t["kart"] + "</scale>"),
        (TXT_EDIT_CAPTION0 + 1, "<scale 0.65>" + TXT_GROUP % t["world"] + "</scale>"),
        (TXT_OWN_DEFAULT, t["own_default"] + " %d"),
        (266, title % t["own"]), (267, t["own"]),
        (268, t["slot"] + " %d: %s"),
        (269, values + "</scale>"),
        (TXT_GROUP_TEXTS[0], "<scale 0.6>%s %%d.%%02d, %s %%d %%%%, %s %%d %%%%,<br>" % r[0:3]
         + "%s %%d %%%%, %s %%d %%%%, %s %%d %%%%, %s %%d %%%%</scale>" % r[3:7]),
        (TXT_GROUP_TEXTS[1], "<scale 0.6>%s %%d %%%%</scale>" % r[7]),
        (TXT_OPP_VALUES, "%s %%d %%%%, %s %%d" % (t["opp_row"], t["new_short"])),
        (TXT_OPP_VALUES_STD, "%s %s, %s %%d" % (t["opp_row"], t["std"], t["new_short"])),
        (TXT_CHAMP_OPP, t["opp"]),
        (TXT_CHAMP_OPP_VALUES, "<scale 0.6>%s</scale>"),
        (TXT_PAUSE_OPP[0], "<scale 0.5>, %s %%s</scale>" % (TXT_GROUP % (t["opp"] + ":"))),
        (TXT_PAUSE_OPP[1], "<scale 0.6>, %s %%s</scale>" % (TXT_GROUP % (t["opp"] + ":"))),
        (271, "<scale 0.6>%s</scale>" % t["empty"]),
        (TXT_PAUSE_PLAIN, "<scale 0.6>%s %%s, %s %%s</scale>" % (TXT_GROUP % (t["class"] + ":"),
                                                                    TXT_GROUP % (t["phys"] + ":"))),
        (TXT_PAUSE_TUNING, "<scale 0.6>%s %%s, %s %%s, %s %%s</scale>" % (
            TXT_GROUP % (t["class"] + ":"), TXT_GROUP % (t["preset"] + ":"), TXT_GROUP % (t["phys"] + ":"))),
        (TXT_PAUSE_VALUES, "<scale 0.5>%s %%d.%%02d, %s %%d %%%%, %s %%d %%%%, %s %%d %%%%,<br>" % r[0:4]
         + "%s %%d %%%%, %s %%d %%%%, %s %%d %%%%, %s %%d %%%%</scale>" % r[4:8]),
        (TXT_TOP, "<scale 0.6><br>%s %s</scale>" % (TXT_GROUP % t["top"], t["top_about"])),
        (TXT_TOP_PAUSE[0], "<scale 0.5><br>%s %s</scale>" % (TXT_GROUP % t["top"], t["top_about"])),
        (TXT_SPEED, "<scale 0.75>%d km/h</scale>"),
        (TXT_CH_LEFT, "<scale 0.75>%s</scale>" % t["ch_left"]),
        (TXT_CH_MODE, t["ch_mode"]), (TXT_CH_TITLE, title % t["ch_mode"]), (TXT_DUEL, t["duel"]),
        (TXT_CH_RANDOM, t["ch_random"]), (TXT_CH_DAILY, t["ch_daily"]),
        (TXT_CH_DRAW, "<scale 0.7>%s</scale>" % t["ch_draw"]),
        (TXT_CH_BEST, "<scale 0.7>%s</scale>" % (t["ch_best"] % "%s%s%s")),     # the time in its medal's colour
        (TXT_CH_BEST_NONE, "<scale 0.7>%s</scale>" % t["ch_best_none"]),
        (TXT_CH_DRAW_SEED, "<scale 0.7>%s</scale>" % t["ch_draw_seed"]),
        (TXT_CH_DRAW_DATE, "<scale 0.7>%s, %s</scale>" % (t["ch_draw"], t["ch_p_date"])),
        (TXT_CH_BEST_ANY, "<scale 0.7>%s</scale>" % (t["ch_best_any"] % "%s%s%s")),
        (TXT_CH_BEST_ANY_NONE, "<scale 0.7>%s</scale>" % t["ch_best_any_none"]),
        (TXT_CH_SAVE, t["ch_save"]), (TXT_CH_SAVED, "<color 160 160 160 255>%s</color>" % t["ch_saved"]),
        (TXT_CH_LIST, t["ch_list"]), (TXT_CHL_TITLE, title % t["chl_title"]),
        # <marker>: the menu puts its » « there for the selected row (fn 0x411300), so they take the
        # row's scale (without the tag it adds them around the text, at full size)
        (TXT_CHL_ROW, "<halign right><scale 0.6><marker> %s <marker></scale></halign>" % t["chl_row"]),
        (TXT_CHL_ROW_DAILY, "<halign right><scale 0.6><marker> %s %s <marker></scale></halign>" % (t["ch_l_date"], t["chl_row"])),
        # the row's best time in the colour of its medal (ch_tags around it), the second column
        (TXT_CHL_TIME, "<halign left><scale 0.6>%s%s%s</scale></halign>"),
        (TXT_NEXT, t["next"]), (TXT_BACK, t["back"]),
    ] + [(TXT_CONF_TITLE0 + k, title % q) for k, q in enumerate(t["conf"])] + [
        (TXT_CONF_DELETE, t["conf_delete"]), (TXT_CONF_OVERWRITE, t["conf_overwrite"]),
        (TXT_CONF_CANCEL, t["conf_cancel"]),
    ] + [(TXT_CONF_RESET_TITLE0 + k, title % q) for k, q in enumerate(t["conf_reset"])] + [
        (TXT_CONF_RESET, t["conf_reset_yes"]),
        (TXT_ST_RESET, t["st_reset"]), (TXT_ACH_RESET, t["ach_reset"]),
    ] + [(TXT_CONF_RESET_INFO0 + k, "<scale 0.7>%s</scale>" % q) for k, q in enumerate(t["conf_reset_info"])] + [
        (TXT_CHL_EMPTY, "<scale 0.6>%s</scale>" % t["chl_empty"]),
        (TXT_CHL_PLAY, t["chl_play"]), (TXT_CHL_DELETE, t["delete"]), (TXT_CHL_SEED, t["chl_seed"]),
        (TXT_CHL_SEED_TITLE, title % t["chl_seed_title"]), (TXT_CHL_SEED_PROMPT, t["chl_seed_prompt"]),
        (TXT_CHL_SEED_BAD, "<color %s>%s</color>" % (LIMIT_OVER_COLOR, t["chl_seed_bad"])),
        (TXT_CHL_COUNT, "<scale 0.5>%s</scale>" % (DESC_GREY % t["chl_count"])),
        (TXT_ST_POPUP, "<scale 0.75><color 255 210 60 255>%s</color> %%s</scale>" % t["st_popup"]),
        (TXT_RS_TT, "<scale 0.6>%s %%d km/h, %s %%d km/h, %s %%d</scale>" % tuple(TXT_GROUP % n for n in t["rs"][:3])),
        (TXT_RS_RACE, "<scale 0.6>%s %%d km/h, %s %%d km/h, %s %%d<br>%s %s</scale>" % (
            tuple(TXT_GROUP % n for n in t["rs"][:4]) + (t["rs"][4],))),
        (TXT_ACH_ROW, "<color %s>%s</color>"),
        (TXT_ST_BUTTON, t["st_button"]), (TXT_ST_TITLE, title % t["st_title"]), (TXT_ACH_TITLE, title % t["ach_title"]),
        (TXT_ST_ACH, t["st_ach"]), (TXT_ST_NONE, t["st_none"]),
    ] + [(txt, "<halign left><scale 0.6>%s</scale></halign>" % t[key].format(
        **{m: "<color %s>%%d</color>" % c for m, c in zip(("gold", "silver", "bronze"), CH_MEDAL_COLORS)}))
        for txt, key in ((TXT_ST_L1, "st_l1"), (TXT_ST_L2, "st_l2"), (TXT_ST_L3, "st_l3"))] + [
        (txt, "<halign right><scale 0.6><color 200 200 200 255>%s</color></scale></halign>" % "<br>".join(names))
        for txt, names in zip((TXT_ST_N1, TXT_ST_N2, TXT_ST_N3), t["st_names"])] + [
        (TXT_ACH_DONE, "<scale 0.6>%%s<br><color 255 210 60 255>%s</color></scale>" % t["ach_done"]),
        (TXT_ACH_PRESETS, "<scale %g>%s</scale>" % (ACH_PRESETS_SCALE, t["ach_presets"])),
        (TXT_ACH_DESCF, "<scale 0.6>%s</scale>"),
    ] + [(TXT_ACH_PROG0 + k, "<scale 0.6>%%s<br>%s</scale>" % (t["ach_prog"] + (" " + unit if unit else "")))
         for k, unit in enumerate(ACH_UNITS)] + [
    ] + [(TXT_ACH_NAME0 + k, t["ach"][key][0]) for k, (key, _) in enumerate(ACHIEVEMENTS)] + [
        (TXT_ACH_DESC0 + k, t["ach"][key][1]) for k, (key, _) in enumerate(ACHIEVEMENTS)] + [
        (TXT_CH_P_DAILY, "<scale 0.6>%s %s, %s %%s%%s%%s</scale>" % (
            TXT_GROUP % t["ch_p_daily"], t["ch_p_date"], TXT_GROUP % t["ch_p_best"])),
        (TXT_CH_P_DAILY_NONE, "<scale 0.6>%s %s, %s</scale>" % (
            TXT_GROUP % t["ch_p_daily"], t["ch_p_date"], t["ch_p_best_none"])),
        (TXT_CH_R_TIME, t["ch_r_time"]), (TXT_CH_R_BEST, t["ch_r_best"] % "%s%s%s"),
        (TXT_CH_R_NEW, CH_R_NEW_COLOR % t["ch_r_new"]),
        (TXT_CH_MEDALS, "<scale 0.7>%s</scale>" % "   ".join(
            "<color %s>%s</color> %%s" % (c, m) for c, m in zip(CH_MEDAL_COLORS, t["medals"]))),
        (TXT_CH_P_MEDALS, "<scale 0.5><br>%s</scale>" % ", ".join(
            "<color %s>%s:</color> %%s" % (c, m) for c, m in zip(CH_MEDAL_COLORS, t["medals"]))),
    ] + [(TXT_CH_R_GOLD + k, (m if k == 3 else "<color %s>%s</color>" % (CH_MEDAL_COLORS[k], m))
          + ("<br><scale 0.7><color %s>%s:</color> %%s</scale>" % (CH_MEDAL_COLORS[k - 1], t["medals"][k - 1]) if k else ""))
         for k, m in enumerate(t["ch_r_medals"] + (t["ch_r_none"],))] + [
        (TXT_CH_FIN_GOLD + k, "<scale 2><color %s>%s!!!</color></scale>" % (c, m))
        for k, (c, m) in enumerate(zip(CH_MEDAL_COLORS, t["medals"]))] + [
        (TXT_PAUSE_MUSIC, ""), (TXT_PAUSE_MUSIC + 1, t["volumes"][0] + ": %d %%"),
        (TXT_PAUSE_MUSIC + 2, ""), (TXT_PAUSE_MUSIC + 3, t["volumes"][1] + ": %d %%"),
        (TXT_CH_P_RANDOM,"<scale 0.6>%s %s</scale>" % (TXT_GROUP % t["ch_p_random"], t["ch_p_seed"])),
        (TXT_CH_P_DRAW, "<scale 0.5>, %s %%s, %s, %s %%s</scale>" % (
            TXT_GROUP % t["ch_p_track"], t["ch_p_from"], TXT_GROUP % t["ch_p_driver"])),
    ] + [(TXT_CH_CHAR0 + k, name) for k, name in enumerate(t["chars"])] + [
        (TXT_TOP_PAUSE[1], "<scale 0.6><br>%s %s</scale>" % (TXT_GROUP % t["top"], t["top_about"])),
        (272, t["load"]), (273, t["save"]), (274, t["rename"]), (275, t["delete"]),
        (276, title % t["rename_title"]),
        (277, t["rename_prompt"]),
        (335, "200 cc"), (336, "250 cc"), (337, t["tuning"]),
        (338, "<color 128 128 128 255>200 cc</color>"),
        # the game's online buttons, dead without its server: grey labels (user 2026-12-05: "they
        # should be grayed out for now"; ch_list, the browser's AddLabel at 0x41C17A)
        (TXT_PH_TRANSFER, "<color 128 128 128 255>%s</color>" % t["ph_transfer"]),
        (TXT_PH_LOAD, "<color 128 128 128 255>%s</color>" % t["ph_load"]),
        (339, "<color 128 128 128 255>250 cc</color>"),
        (342, "<font 30px_redoutline><scale 0.5>%s</scale></font>" % t["hint"]),
        (TXT_OPP_TITLE, title % t["opp"]),
        (TXT_OPP_ROW, t["opp_row"] + ": %d %%"),
        (TXT_OPP_ROW_STD, t["opp_row"] + ": " + t["std"]),
        (TXT_OPP_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["opp_info"])),
        (TXT_NEW_ROW, t["new_row"] + ": %d"),
        (TXT_TUNE_NAME, "<halign right>%s"),
        (TXT_TUNE_NAME + 1, "<halign right>" + TXT_GROUP),
        (TXT_NEW_INFO, "<scale 0.6>%s</scale>" % (DESC_GREY % t["new_info"])),
    ] + [(TXT_INFO[n], "<scale 0.6>%s</scale>" % (DESC_GREY % text)) for n, text in enumerate(t["info"])] + [
        (TXT_TUNING_HIDDEN, ""),
        (583, t["unlock"] % (t["second"], "200")),
        (586, t["unlock"] % (t["first"], "200")),
        (587, t["unlock"] % (t["first"], "250")),
        (588, t["unlock"] % (t["second"], "250")),
        (TXT_TUNING_UNLOCKED, t["tuning_unlocked"] % len(ACH_TUNING)),
        (TXT_ACH_HIDDEN, t["ach_hidden"][0]), (TXT_ACH_HIDDEN_DESC, t["ach_hidden"][1]),
        (TXT_HS_TUNE_OTHER, t["hs_tune"] % t["hs_tune_other"]),
    ] + [(TXT_HS_PRESET0 + k, t["hs_tune"] % t["presets"][p]) for k, p in enumerate(HS_PRESETS)] + [
        (TXT_VERSION, "<scale 0.5><color 200 200 200 255>Patch %s</color></scale>" % (version or PATCH_VERSION)),
    ]
    # the game lists every text with an id from 400 to 499 as a track ("Available tracks" in log.txt)
    assert not any(400 <= n < 500 for n, _ in lines)
    assert not [n for n, _ in lines if n in STOCK_TEXT_IDS - STOCK_TEXT_OVERRIDES], "a stock text id"
    assert len({n for n, _ in lines}) == len(lines)
    # the longest values lines must fit their buffers
    longest = dict(lines)
    widest = (400, 1000, 400, 400, 400, 200, 800, 300)
    opp_widest = max((longest[TXT_OPP_VALUES] % (-100, 6), longest[TXT_OPP_VALUES_STD] % 6), key=len)
    assert len(opp_widest) < 0x40 and len(longest[TXT_CHAMP_OPP_VALUES] % opp_widest) < 0x80
    assert len(longest[269].replace("%d.%02d", "4.00") % widest[1:]) < OWN_VALUES_BUF
    assert len(longest[TXT_GROUP_TEXTS[0]].replace("%d.%02d", "4.00") % widest[1:7]) < 0x100
    assert all(len(longest[n] % (999, 999)) + len(longest[TXT_TOP] % 999) < 0x100
               for n in TXT_LIMIT + (TXT_LIMIT_LOW, TXT_LIMIT_OVER))
    assert (len(longest[TXT_PAUSE_VALUES].replace("%d.%02d", "4.00") % widest[1:]) + len(longest[TXT_TOP_PAUSE[0]] % 999)
            + len(longest[TXT_PAUSE_OPP[0]] % opp_widest) < OWN_VALUES_BUF)
    assert (len(longest[TXT_PAUSE_VALUES].replace("%d.%02d", "4.00") % widest[1:]) + len(longest[TXT_TOP_PAUSE[0]] % 999)
            + len(longest[TXT_CH_P_DRAW] % ("x" * 0x1F, 9999, 100, "x" * 0x1F))
            + len(longest[TXT_CH_P_MEDALS] % (("99:99:99",) * 3)) < PAUSE_FRAME - 0x180)
    assert len(longest[TXT_CH_MEDALS] % (("99:99:99",) * 3)) < 0x200
    assert all(len(longest[n] % "99:99:99") < 0x100 for n in (TXT_CH_R_NONE, TXT_CH_R_GOLD + 1, TXT_CH_R_GOLD + 2))
    tags = ("<color %s>" % max(CH_MEDAL_COLORS, key=len), "</color>")      # ch_tags around a best time
    assert len(longest[TXT_CH_P_DAILY] % ((31, 12, 30000) + (tags[0], "99:99:99", tags[1]))) < 0x100
    assert all(len(longest[n] % (tags[0], "99:99:99", tags[1])) < 0x100 for n in (TXT_CH_BEST, TXT_CH_R_BEST, TXT_CH_BEST_ANY))
    assert len(longest[TXT_CHL_ROW_DAILY] % (31, 12, "x" * 0x1F, 9999, 100, 9999)) < 0x100
    assert len(longest[TXT_CHL_TIME] % (tags[0], "99:99:99", tags[1])) < 0x100
    assert sorted(t["ach"]) == sorted(ACH)
    assert all(len(longest[n] % ((-2147483648,) * k)) < 0x200 for n, k in ((TXT_RS_TT, 3), (TXT_RS_RACE, 6)))
    big = 99999999
    assert len(longest[TXT_ST_L1] % ((big,) * 5 + ("x" * 0x1F,) + (big,) * 3)) < ST_TEXT_BUF
    assert all(len(longest[n] % ((big,) * k)) < ST_TEXT_BUF for n, k in ((TXT_ST_L2, 9), (TXT_ST_L3, 6)))
    assert len(longest[TXT_ACH_DESCF] % max((longest[TXT_ACH_DESC0 + k] for k in range(len(ACHIEVEMENTS))), key=len)) < 0x100
    names = ", ".join(longest[preset_text_id(k)] for k in PRESETS_OWN)
    assert len(names) < ACH_NAMES_SIZE and len(longest[TXT_ACH_PRESETS] % (99, names)) < ACH_FRAME_TEXT
    assert all(len(longest[TXT_ACH_ROW] % ("255 255 255 255", longest[TXT_ACH_NAME0 + k])) < 0x100
               for k in range(len(ACHIEVEMENTS)))
    assert len(longest[TXT_CH_DRAW_SEED].replace("%u", "%d") % ("x" * 0x1F, 9999, 100, "x" * 0x1F, 4294967295)) < 0x200
    assert len(longest[TXT_CH_DRAW_DATE] % ("x" * 0x1F, 9999, 100, "x" * 0x1F, 31, 12, 30000)) < 0x200
    assert (len(longest[TXT_PAUSE_PLAIN] % ("x" * 0x1F, "x" * 0x1F)) + len(longest[TXT_TOP_PAUSE[1]] % 999)
            + len(longest[TXT_PAUSE_OPP[1]] % opp_widest) < OWN_VALUES_BUF)
    if lines_only:
        return lines
    return ("# Moorhuhn Kart 2 - 200 cc / 250 cc / tuning mod. The game merges this file over text.csv.\r\n"
            + "".join("%d;%s\r\n" % line for line in lines))


TEXT_OVERRIDES = text_overrides("de")


class Asm:
    """Tiny two-pass emitter: raw instruction bytes plus label-relative branches."""

    def __init__(self, base):
        self.base = base
        self.buf = bytearray()
        self.labels = {}
        self.fixups = []    # (offset, size, target)
        self.listing = []   # (va, text) - text uses dumpbin's syntax so it can be diffed

    @property
    def here(self):
        return self.base + len(self.buf)

    def label(self, name):
        assert name not in self.labels, name
        self.labels[name] = self.here
        return self.here

    def raw(self, hexbytes, text):
        self.listing.append((self.here, text))
        self.buf += bytes.fromhex(hexbytes)

    def data(self, blob, text):
        self.listing.append((self.here, "; " + text))
        self.buf += blob

    def _branch(self, opcode, size, target, text):
        self.listing.append((self.here, (text, target)))
        self.buf += opcode
        self.fixups.append((len(self.buf), size, target))
        self.buf += b"\0" * size

    def call(self, target):
        self._branch(b"\xE8", 4, target, "call")

    def jmp(self, target):
        self._branch(b"\xE9", 4, target, "jmp")

    def jmp_short(self, target):
        self._branch(b"\xEB", 1, target, "jmp")

    _CC = {"jb": 2, "jae": 3, "je": 4, "jne": 5, "jbe": 6, "ja": 7, "js": 8, "jns": 9, "jl": 0xC, "jge": 0xD, "jle": 0xE, "jg": 0xF}

    def jcc_short(self, cc, target):
        self._branch(bytes([0x70 + self._CC[cc]]), 1, target, cc)

    def jcc_near(self, cc, target):
        self._branch(bytes([0x0F, 0x80 + self._CC[cc]]), 4, target, cc)

    def resolve(self, target):
        return self.labels[target] if isinstance(target, str) else target

    def finish(self):
        for off, size, target in self.fixups:
            rel = self.resolve(target) - (self.base + off + size)
            if size == 1:
                assert -128 <= rel <= 127, (target, rel)
                struct.pack_into("<b", self.buf, off, rel)
            else:
                struct.pack_into("<i", self.buf, off, rel)
        lines = []
        for va, text in self.listing:
            if isinstance(text, tuple):
                text = "%-11s %08X" % (text[0], self.resolve(text[1]))
            lines.append((va, text))
        return bytes(self.buf), lines


def _le(value):
    """Little-endian dword as spaced hex."""
    return struct.pack("<I", value & 0xFFFFFFFF).hex(" ")


def _imm(value):
    """An immediate the way dumpbin prints it (the listing is diffed against dumpbin)."""
    value &= 0xFFFFFFFF
    if value < 10:
        return "%d" % value
    text = "%X" % value
    return ("0" if text[0] in "ABCDEF" else "") + text + "h"


# The computer karts' geometric driver: written in MASM (.claude/sandbox/tools/geo_driver.asm,
# where its working is explained) and turned into this table by asm2py.py. Hooked at GEO_HOOK.
GEO_HOOK, GEO_HOOK_ORIG = 0x0043A9EA, "8B 4E 10 C7 44 24 14 00 00 00 00"
GEO_LINE_HOOK, GEO_LINE_ORIG = 0x00439596, "89 7C 24 18 8D 9B 00 00 00 00"
# >>> GEO_DRIVER
# generated by .claude/sandbox/tools/asm2py.py from geo_driver.asm; do not edit by hand
GEO_DRIVER = (
    (0x0000, '60', 'pushad', None),
    (0x0001, '81 EC 14 01 00 00', 'sub         esp,114h', None),
    (0x0007, 'E8 00 00 00 00', 'call        %08X', ('local', 12)),
    (0x000C, '5B', 'pop         ebx', None),
    (0x000D, 'E8 00 00 00 00', 'call', ('ext', 4208528)),
    (0x0012, '8B D0', 'mov         edx,eax', None),
    (0x0014, '89 84 24 0C 01 00 00', 'mov         dword ptr [esp+0000010Ch],eax', None),
    (0x001B, '8B 40 10', 'mov         eax,dword ptr [eax+10h]', None),
    (0x001E, '83 F8 05', 'cmp         eax,5', None),
    (0x0021, '0F 87 E8 04 00 00', 'ja          %08X', ('local', 1295)),
    (0x0027, '0F B6 8C 03 A6 0A 00 00', 'movzx       ecx,byte ptr [ebx+eax+00000AA6h]', None),
    (0x002F, '85 C9', 'test        ecx,ecx', None),
    (0x0031, '0F 84 D8 04 00 00', 'je          %08X', ('local', 1295)),
    (0x0037, '8B 7E 10', 'mov         edi,dword ptr [esi+10h]', None),
    (0x003A, '89 7C 24 3C', 'mov         dword ptr [esp+3Ch],edi', None),
    (0x003E, '8B 87 04 03 00 00', 'mov         eax,dword ptr [edi+00000304h]', None),
    (0x0044, '83 F8 06', 'cmp         eax,6', None),
    (0x0047, '76 02', 'jbe         %08X', ('local', 75)),
    (0x0049, '33 C0', 'xor         eax,eax', None),
    (0x004B, '83 F9 02', 'cmp         ecx,2', None),
    (0x004E, '75 23', 'jne         %08X', ('local', 115)),
    (0x0050, '8B C8', 'mov         ecx,eax', None),
    (0x0052, '85 C9', 'test        ecx,ecx', None),
    (0x0054, '75 01', 'jne         %08X', ('local', 87)),
    (0x0056, '41', 'inc         ecx', None),
    (0x0057, '81 BA 98 2D 00 00 53 54 44 47', 'cmp         dword ptr [edx+00002D98h],47445453h', None),
    (0x0061, '0F 85 A8 04 00 00', 'jne         %08X', ('local', 1295)),
    (0x0067, '3B 8A 70 2E 00 00', 'cmp         ecx,dword ptr [edx+00002E70h]', None),
    (0x006D, '0F 8F 9C 04 00 00', 'jg          %08X', ('local', 1295)),
    (0x0073, '6B C0 7C', 'imul        eax,eax,7Ch', None),
    (0x0076, '8D AC 03 AE 0A 00 00', 'lea         ebp,[ebx+eax+00000AAEh]', None),
    (0x007D, '83 7D 2C 00', 'cmp         dword ptr [ebp+2Ch],0', None),
    (0x0081, '0F 84 88 04 00 00', 'je          %08X', ('local', 1295)),
    (0x0087, '8B 87 04 03 00 00', 'mov         eax,dword ptr [edi+00000304h]', None),
    (0x008D, 'E8 ED 05 00 00', 'call        %08X', ('local', 1663)),
    (0x0092, '89 84 24 08 01 00 00', 'mov         dword ptr [esp+00000108h],eax', None),
    (0x0099, '8B CF', 'mov         ecx,edi', None),
    (0x009B, 'E8 00 00 00 00', 'call', ('ext', 4378192)),
    (0x00A0, 'D9 94 24 50 01 00 00', 'fst         dword ptr [esp+00000150h]', None),
    (0x00A7, 'D9 5C 24 10', 'fstp        dword ptr [esp+10h]', None),
    (0x00AB, 'E8 00 00 00 00', 'call', ('ext', 4200432)),
    (0x00B0, '8B 48 1C', 'mov         ecx,dword ptr [eax+1Ch]', None),
    (0x00B3, '89 4C 24 28', 'mov         dword ptr [esp+28h],ecx', None),
    (0x00B7, 'E8 00 00 00 00', 'call', ('ext', 4470768)),
    (0x00BC, 'D9 5C 24 14', 'fstp        dword ptr [esp+14h]', None),
    (0x00C0, 'D9 44 24 10', 'fld         dword ptr [esp+10h]', None),
    (0x00C4, 'D8 4D 04', 'fmul        dword ptr [ebp+4]', None),
    (0x00C7, 'D9 45 00', 'fld         dword ptr [ebp]', None),
    (0x00CA, 'D8 D1', 'fcom        st(1)', None),
    (0x00CC, 'DF E0', 'fnstsw      ax', None),
    (0x00CE, 'F6 C4 01', 'test        ah,1', None),
    (0x00D1, '75 04', 'jne         %08X', ('local', 215)),
    (0x00D3, 'DD D9', 'fstp        st(1)', None),
    (0x00D5, 'EB 02', 'jmp         %08X', ('local', 217)),
    (0x00D7, 'DD D8', 'fstp        st(0)', None),
    (0x00D9, 'D8 74 24 14', 'fdiv        dword ptr [esp+14h]', None),
    (0x00DD, 'D9 5C 24 18', 'fstp        dword ptr [esp+18h]', None),
    (0x00E1, 'D9 87 24 02 00 00', 'fld         dword ptr [edi+00000224h]', None),
    (0x00E7, 'D9 5C 24 1C', 'fstp        dword ptr [esp+1Ch]', None),
    (0x00EB, 'D9 45 28', 'fld         dword ptr [ebp+28h]', None),
    (0x00EE, 'D9 EE', 'fldz', None),
    (0x00F0, 'D8 D9', 'fcomp       st(1)', None),
    (0x00F2, 'DF E0', 'fnstsw      ax', None),
    (0x00F4, 'F6 C4 41', 'test        ah,41h', None),
    (0x00F7, '74 06', 'je          %08X', ('local', 255)),
    (0x00F9, 'D9 5C 24 38', 'fstp        dword ptr [esp+38h]', None),
    (0x00FD, 'EB 2E', 'jmp         %08X', ('local', 301)),
    (0x00FF, 'D9 E0', 'fchs', None),
    (0x0101, 'D9 87 2C 02 00 00', 'fld         dword ptr [edi+0000022Ch]', None),
    (0x0107, 'D8 D1', 'fcom        st(1)', None),
    (0x0109, 'DF E0', 'fnstsw      ax', None),
    (0x010B, 'F6 C4 01', 'test        ah,1', None),
    (0x010E, '74 04', 'je          %08X', ('local', 276)),
    (0x0110, 'DD D8', 'fstp        st(0)', None),
    (0x0112, 'D9 C0', 'fld         st(0)', None),
    (0x0114, 'D9 E8', 'fld1', None),
    (0x0116, 'D8 E2', 'fsub        st,st(2)', None),
    (0x0118, 'D8 D1', 'fcom        st(1)', None),
    (0x011A, 'DF E0', 'fnstsw      ax', None),
    (0x011C, 'F6 C4 01', 'test        ah,1', None),
    (0x011F, '75 04', 'jne         %08X', ('local', 293)),
    (0x0121, 'DD D8', 'fstp        st(0)', None),
    (0x0123, 'EB 02', 'jmp         %08X', ('local', 295)),
    (0x0125, 'DD D9', 'fstp        st(1)', None),
    (0x0127, 'D9 5C 24 38', 'fstp        dword ptr [esp+38h]', None),
    (0x012B, 'DD D8', 'fstp        st(0)', None),
    (0x012D, '8B 4D 08', 'mov         ecx,dword ptr [ebp+8]', None),
    (0x0130, '41', 'inc         ecx', None),
    (0x0131, '89 4C 24 2C', 'mov         dword ptr [esp+2Ch],ecx', None),
    (0x0135, '8D 7C 24 40', 'lea         edi,[esp+40h]', None),
    (0x0139, '6A 00', 'push        0', None),
    (0x013B, 'FF 74 24 3C', 'push        dword ptr [esp+3Ch]', None),
    (0x013F, 'FF 74 24 24', 'push        dword ptr [esp+24h]', None),
    (0x0143, '8D 44 24 0C', 'lea         eax,[esp+0Ch]', None),
    (0x0147, '50', 'push        eax', None),
    (0x0148, '8B 4C 24 38', 'mov         ecx,dword ptr [esp+38h]', None),
    (0x014C, 'E8 00 00 00 00', 'call', ('ext', 4470992)),
    (0x0151, '8B 04 24', 'mov         eax,dword ptr [esp]', None),
    (0x0154, '89 07', 'mov         dword ptr [edi],eax', None),
    (0x0156, '8B 44 24 08', 'mov         eax,dword ptr [esp+8]', None),
    (0x015A, '89 47 04', 'mov         dword ptr [edi+4],eax', None),
    (0x015D, '83 C7 08', 'add         edi,8', None),
    (0x0160, 'D9 44 24 1C', 'fld         dword ptr [esp+1Ch]', None),
    (0x0164, 'D8 44 24 18', 'fadd        dword ptr [esp+18h]', None),
    (0x0168, 'D9 5C 24 1C', 'fstp        dword ptr [esp+1Ch]', None),
    (0x016C, 'FF 4C 24 2C', 'dec         dword ptr [esp+2Ch]', None),
    (0x0170, '75 C7', 'jne         %08X', ('local', 313)),
    (0x0172, 'D9 45 20', 'fld         dword ptr [ebp+20h]', None),
    (0x0175, 'D9 5C 24 24', 'fstp        dword ptr [esp+24h]', None),
    (0x0179, 'D9 EE', 'fldz', None),
    (0x017B, 'D9 5C 24 20', 'fstp        dword ptr [esp+20h]', None),
    (0x017F, '8D 7C 24 40', 'lea         edi,[esp+40h]', None),
    (0x0183, '8B 4D 08', 'mov         ecx,dword ptr [ebp+8]', None),
    (0x0186, '49', 'dec         ecx', None),
    (0x0187, '89 4C 24 2C', 'mov         dword ptr [esp+2Ch],ecx', None),
    (0x018B, 'D9 47 08', 'fld         dword ptr [edi+8]', None),
    (0x018E, 'D8 27', 'fsub        dword ptr [edi]', None),
    (0x0190, 'D9 47 0C', 'fld         dword ptr [edi+0Ch]', None),
    (0x0193, 'D8 67 04', 'fsub        dword ptr [edi+4]', None),
    (0x0196, 'D9 C1', 'fld         st(1)', None),
    (0x0198, 'D8 C8', 'fmul        st,st(0)', None),
    (0x019A, 'D9 C1', 'fld         st(1)', None),
    (0x019C, 'D8 C8', 'fmul        st,st(0)', None),
    (0x019E, 'DE C1', 'faddp       st(1),st', None),
    (0x01A0, 'D9 FA', 'fsqrt', None),
    (0x01A2, 'D9 54 24 34', 'fst         dword ptr [esp+34h]', None),
    (0x01A6, 'D8 44 24 20', 'fadd        dword ptr [esp+20h]', None),
    (0x01AA, 'D9 5C 24 20', 'fstp        dword ptr [esp+20h]', None),
    (0x01AE, 'D9 47 10', 'fld         dword ptr [edi+10h]', None),
    (0x01B1, 'D8 67 08', 'fsub        dword ptr [edi+8]', None),
    (0x01B4, 'D9 47 14', 'fld         dword ptr [edi+14h]', None),
    (0x01B7, 'D8 67 0C', 'fsub        dword ptr [edi+0Ch]', None),
    (0x01BA, 'D9 C3', 'fld         st(3)', None),
    (0x01BC, 'D8 C9', 'fmul        st,st(1)', None),
    (0x01BE, 'D9 C3', 'fld         st(3)', None),
    (0x01C0, 'D8 CB', 'fmul        st,st(3)', None),
    (0x01C2, 'D9 5C 24 30', 'fstp        dword ptr [esp+30h]', None),
    (0x01C6, 'D8 64 24 30', 'fsub        dword ptr [esp+30h]', None),
    (0x01CA, 'D9 E1', 'fabs', None),
    (0x01CC, 'D9 5C 24 30', 'fstp        dword ptr [esp+30h]', None),
    (0x01D0, 'D8 C8', 'fmul        st,st(0)', None),
    (0x01D2, 'D9 C9', 'fxch        st(1)', None),
    (0x01D4, 'D8 C8', 'fmul        st,st(0)', None),
    (0x01D6, 'DE C1', 'faddp       st(1),st', None),
    (0x01D8, 'D9 FA', 'fsqrt', None),
    (0x01DA, 'D8 4C 24 34', 'fmul        dword ptr [esp+34h]', None),
    (0x01DE, 'D9 5C 24 34', 'fstp        dword ptr [esp+34h]', None),
    (0x01E2, 'DD D8', 'fstp        st(0)', None),
    (0x01E4, 'DD D8', 'fstp        st(0)', None),
    (0x01E6, 'D9 47 10', 'fld         dword ptr [edi+10h]', None),
    (0x01E9, 'D8 27', 'fsub        dword ptr [edi]', None),
    (0x01EB, 'D8 C8', 'fmul        st,st(0)', None),
    (0x01ED, 'D9 47 14', 'fld         dword ptr [edi+14h]', None),
    (0x01F0, 'D8 67 04', 'fsub        dword ptr [edi+4]', None),
    (0x01F3, 'D8 C8', 'fmul        st,st(0)', None),
    (0x01F5, 'DE C1', 'faddp       st(1),st', None),
    (0x01F7, 'D9 FA', 'fsqrt', None),
    (0x01F9, 'D8 4C 24 34', 'fmul        dword ptr [esp+34h]', None),
    (0x01FD, 'D9 5C 24 34', 'fstp        dword ptr [esp+34h]', None),
    (0x0201, 'D9 44 24 30', 'fld         dword ptr [esp+30h]', None),
    (0x0205, 'D8 C0', 'fadd        st,st(0)', None),
    (0x0207, 'D8 45 24', 'fadd        dword ptr [ebp+24h]', None),
    (0x020A, 'D9 5C 24 30', 'fstp        dword ptr [esp+30h]', None),
    (0x020E, 'D9 44 24 34', 'fld         dword ptr [esp+34h]', None),
    (0x0212, 'D8 74 24 30', 'fdiv        dword ptr [esp+30h]', None),
    (0x0216, 'D8 45 10', 'fadd        dword ptr [ebp+10h]', None),
    (0x0219, 'D8 4D 0C', 'fmul        dword ptr [ebp+0Ch]', None),
    (0x021C, 'D8 C8', 'fmul        st,st(0)', None),
    (0x021E, 'D9 44 24 20', 'fld         dword ptr [esp+20h]', None),
    (0x0222, 'D8 4D 14', 'fmul        dword ptr [ebp+14h]', None),
    (0x0225, 'DE C1', 'faddp       st(1),st', None),
    (0x0227, 'D9 FA', 'fsqrt', None),
    (0x0229, 'D8 54 24 24', 'fcom        dword ptr [esp+24h]', None),
    (0x022D, 'DF E0', 'fnstsw      ax', None),
    (0x022F, 'F6 C4 01', 'test        ah,1', None),
    (0x0232, '74 04', 'je          %08X', ('local', 568)),
    (0x0234, 'D9 54 24 24', 'fst         dword ptr [esp+24h]', None),
    (0x0238, 'DD D8', 'fstp        st(0)', None),
    (0x023A, '83 C7 08', 'add         edi,8', None),
    (0x023D, 'FF 4C 24 2C', 'dec         dword ptr [esp+2Ch]', None),
    (0x0241, '0F 85 44 FF FF FF', 'jne         %08X', ('local', 395)),
    (0x0247, '8B 7C 24 3C', 'mov         edi,dword ptr [esp+3Ch]', None),
    (0x024B, 'C7 84 24 10 01 00 00 00 00 00 00', 'mov         dword ptr [esp+00000110h],0', None),
    (0x0256, '83 7D 44 00', 'cmp         dword ptr [ebp+44h],0', None),
    (0x025A, '0F 84 BC 00 00 00', 'je          %08X', ('local', 796)),
    (0x0260, '8B 84 24 08 01 00 00', 'mov         eax,dword ptr [esp+00000108h]', None),
    (0x0267, '85 C0', 'test        eax,eax', None),
    (0x0269, '0F 84 AD 00 00 00', 'je          %08X', ('local', 796)),
    (0x026F, 'D9 87 24 02 00 00', 'fld         dword ptr [edi+00000224h]', None),
    (0x0275, 'E8 67 04 00 00', 'call        %08X', ('local', 1761)),
    (0x027A, '85 C9', 'test        ecx,ecx', None),
    (0x027C, '0F 84 98 00 00 00', 'je          %08X', ('local', 794)),
    (0x0282, 'D9 44 24 10', 'fld         dword ptr [esp+10h]', None),
    (0x0286, 'D8 4D 48', 'fmul        dword ptr [ebp+48h]', None),
    (0x0289, 'D8 74 24 14', 'fdiv        dword ptr [esp+14h]', None),
    (0x028D, 'D8 87 24 02 00 00', 'fadd        dword ptr [edi+00000224h]', None),
    (0x0293, 'E8 49 04 00 00', 'call        %08X', ('local', 1761)),
    (0x0298, '85 C9', 'test        ecx,ecx', None),
    (0x029A, '74 09', 'je          %08X', ('local', 677)),
    (0x029C, 'D8 D1', 'fcom        st(1)', None),
    (0x029E, 'DF E0', 'fnstsw      ax', None),
    (0x02A0, 'F6 C4 01', 'test        ah,1', None),
    (0x02A3, '75 04', 'jne         %08X', ('local', 681)),
    (0x02A5, 'DD D8', 'fstp        st(0)', None),
    (0x02A7, 'EB 02', 'jmp         %08X', ('local', 683)),
    (0x02A9, 'DD D9', 'fstp        st(1)', None),
    (0x02AB, 'D8 8B 12 0E 00 00', 'fmul        dword ptr [ebx+00000E12h]', None),
    (0x02B1, 'D8 4D 44', 'fmul        dword ptr [ebp+44h]', None),
    (0x02B4, '8B 84 24 0C 01 00 00', 'mov         eax,dword ptr [esp+0000010Ch]', None),
    (0x02BB, '83 78 10 05', 'cmp         dword ptr [eax+10h],5', None),
    (0x02BF, '75 0C', 'jne         %08X', ('local', 717)),
    (0x02C1, 'DA 88 4C 2E 00 00', 'fimul       dword ptr [eax+00002E4Ch]', None),
    (0x02C7, 'D8 8B 26 0E 00 00', 'fmul        dword ptr [ebx+00000E26h]', None),
    (0x02CD, 'D9 54 24 24', 'fst         dword ptr [esp+24h]', None),
    (0x02D1, 'D8 4D 60', 'fmul        dword ptr [ebp+60h]', None),
    (0x02D4, 'D9 9C 24 10 01 00 00', 'fstp        dword ptr [esp+00000110h]', None),
    (0x02DB, 'D9 87 24 02 00 00', 'fld         dword ptr [edi+00000224h]', None),
    (0x02E1, 'C7 44 24 30 00 01 00 00', 'mov         dword ptr [esp+30h],100h', None),
    (0x02E9, 'DA 4C 24 30', 'fimul       dword ptr [esp+30h]', None),
    (0x02ED, 'D8 A3 12 0E 00 00', 'fsub        dword ptr [ebx+00000E12h]', None),
    (0x02F3, 'DB 5C 24 30', 'fistp       dword ptr [esp+30h]', None),
    (0x02F7, '8B 44 24 30', 'mov         eax,dword ptr [esp+30h]', None),
    (0x02FB, '25 FF 00 00 00', 'and         eax,0FFh', None),
    (0x0300, '8B 8C 24 08 01 00 00', 'mov         ecx,dword ptr [esp+00000108h]', None),
    (0x0307, 'F6 04 41 01', 'test        byte ptr [ecx+eax*2],1', None),
    (0x030B, '74 0F', 'je          %08X', ('local', 796)),
    (0x030D, '8B 44 24 24', 'mov         eax,dword ptr [esp+24h]', None),
    (0x0311, '89 84 24 10 01 00 00', 'mov         dword ptr [esp+00000110h],eax', None),
    (0x0318, 'EB 02', 'jmp         %08X', ('local', 796)),
    (0x031A, 'DD D8', 'fstp        st(0)', None),
    (0x031C, 'D9 44 24 24', 'fld         dword ptr [esp+24h]', None),
    (0x0320, 'D9 87 3C 03 00 00', 'fld         dword ptr [edi+0000033Ch]', None),
    (0x0326, 'D8 94 24 10 01 00 00', 'fcom        dword ptr [esp+00000110h]', None),
    (0x032D, 'DF E0', 'fnstsw      ax', None),
    (0x032F, 'F6 C4 01', 'test        ah,1', None),
    (0x0332, '74 09', 'je          %08X', ('local', 829)),
    (0x0334, 'DD D8', 'fstp        st(0)', None),
    (0x0336, 'D9 84 24 10 01 00 00', 'fld         dword ptr [esp+00000110h]', None),
    (0x033D, 'D8 D1', 'fcom        st(1)', None),
    (0x033F, 'DF E0', 'fnstsw      ax', None),
    (0x0341, 'F6 C4 01', 'test        ah,1', None),
    (0x0344, '74 04', 'je          %08X', ('local', 842)),
    (0x0346, 'DD D9', 'fstp        st(1)', None),
    (0x0348, 'EB 02', 'jmp         %08X', ('local', 844)),
    (0x034A, 'DD D8', 'fstp        st(0)', None),
    (0x034C, 'C7 87 3C 03 00 00 00 C0 79 44', 'mov         dword ptr [edi+0000033Ch],4479C000h', None),
    (0x0356, '83 7D 74 00', 'cmp         dword ptr [ebp+74h],0', None),
    (0x035A, '0F 84 D7 00 00 00', 'je          %08X', ('local', 1079)),
    (0x0360, 'E8 00 00 00 00', 'call', ('ext', 4200432)),
    (0x0365, '8B 48 10', 'mov         ecx,dword ptr [eax+10h]', None),
    (0x0368, '8B 40 14', 'mov         eax,dword ptr [eax+14h]', None),
    (0x036B, '2B C1', 'sub         eax,ecx', None),
    (0x036D, 'C1 F8 02', 'sar         eax,2', None),
    (0x0370, '89 44 24 2C', 'mov         dword ptr [esp+2Ch],eax', None),
    (0x0374, '89 4C 24 30', 'mov         dword ptr [esp+30h],ecx', None),
    (0x0378, 'FF 4C 24 2C', 'dec         dword ptr [esp+2Ch]', None),
    (0x037C, '0F 88 B5 00 00 00', 'js          %08X', ('local', 1079)),
    (0x0382, '8B 44 24 2C', 'mov         eax,dword ptr [esp+2Ch]', None),
    (0x0386, '8B 4C 24 30', 'mov         ecx,dword ptr [esp+30h]', None),
    (0x038A, '8B 0C 81', 'mov         ecx,dword ptr [ecx+eax*4]', None),
    (0x038D, '85 C9', 'test        ecx,ecx', None),
    (0x038F, '74 E7', 'je          %08X', ('local', 888)),
    (0x0391, '3B CF', 'cmp         ecx,edi', None),
    (0x0393, '74 E3', 'je          %08X', ('local', 888)),
    (0x0395, '83 79 44 00', 'cmp         dword ptr [ecx+44h],0', None),
    (0x0399, '74 DD', 'je          %08X', ('local', 888)),
    (0x039B, 'D9 81 24 02 00 00', 'fld         dword ptr [ecx+00000224h]', None),
    (0x03A1, 'D8 A7 24 02 00 00', 'fsub        dword ptr [edi+00000224h]', None),
    (0x03A7, 'D8 93 16 0E 00 00', 'fcom        dword ptr [ebx+00000E16h]', None),
    (0x03AD, 'DF E0', 'fnstsw      ax', None),
    (0x03AF, 'F6 C4 01', 'test        ah,1', None),
    (0x03B2, '74 04', 'je          %08X', ('local', 952)),
    (0x03B4, 'D9 E8', 'fld1', None),
    (0x03B6, 'DE C1', 'faddp       st(1),st', None),
    (0x03B8, 'D8 4C 24 14', 'fmul        dword ptr [esp+14h]', None),
    (0x03BC, 'D9 54 24 34', 'fst         dword ptr [esp+34h]', None),
    (0x03C0, 'D9 EE', 'fldz', None),
    (0x03C2, 'D8 D9', 'fcomp       st(1)', None),
    (0x03C4, 'DF E0', 'fnstsw      ax', None),
    (0x03C6, 'F6 C4 01', 'test        ah,1', None),
    (0x03C9, '74 65', 'je          %08X', ('local', 1072)),
    (0x03CB, 'D8 5D 78', 'fcomp       dword ptr [ebp+78h]', None),
    (0x03CE, 'DF E0', 'fnstsw      ax', None),
    (0x03D0, 'F6 C4 01', 'test        ah,1', None),
    (0x03D3, '74 A3', 'je          %08X', ('local', 888)),
    (0x03D5, 'D9 81 2C 02 00 00', 'fld         dword ptr [ecx+0000022Ch]', None),
    (0x03DB, 'D8 A7 2C 02 00 00', 'fsub        dword ptr [edi+0000022Ch]', None),
    (0x03E1, 'D9 E1', 'fabs', None),
    (0x03E3, 'D8 5D 6C', 'fcomp       dword ptr [ebp+6Ch]', None),
    (0x03E6, 'DF E0', 'fnstsw      ax', None),
    (0x03E8, 'F6 C4 01', 'test        ah,1', None),
    (0x03EB, '74 8B', 'je          %08X', ('local', 888)),
    (0x03ED, 'E8 00 00 00 00', 'call', ('ext', 4378192)),
    (0x03F2, 'D9 44 24 10', 'fld         dword ptr [esp+10h]', None),
    (0x03F6, 'D8 4D 68', 'fmul        dword ptr [ebp+68h]', None),
    (0x03F9, 'D8 D9', 'fcomp       st(1)', None),
    (0x03FB, 'DF E0', 'fnstsw      ax', None),
    (0x03FD, 'F6 C4 01', 'test        ah,1', None),
    (0x0400, '75 27', 'jne         %08X', ('local', 1065)),
    (0x0402, 'D8 45 74', 'fadd        dword ptr [ebp+74h]', None),
    (0x0405, 'D8 C8', 'fmul        st,st(0)', None),
    (0x0407, 'D9 44 24 34', 'fld         dword ptr [esp+34h]', None),
    (0x040B, 'D8 4D 14', 'fmul        dword ptr [ebp+14h]', None),
    (0x040E, 'DE C1', 'faddp       st(1),st', None),
    (0x0410, 'D9 FA', 'fsqrt', None),
    (0x0412, 'D8 D1', 'fcom        st(1)', None),
    (0x0414, 'DF E0', 'fnstsw      ax', None),
    (0x0416, 'F6 C4 01', 'test        ah,1', None),
    (0x0419, '75 07', 'jne         %08X', ('local', 1058)),
    (0x041B, 'DD D8', 'fstp        st(0)', None),
    (0x041D, 'E9 56 FF FF FF', 'jmp         %08X', ('local', 888)),
    (0x0422, 'DD D9', 'fstp        st(1)', None),
    (0x0424, 'E9 4F FF FF FF', 'jmp         %08X', ('local', 888)),
    (0x0429, 'DD D8', 'fstp        st(0)', None),
    (0x042B, 'E9 48 FF FF FF', 'jmp         %08X', ('local', 888)),
    (0x0430, 'DD D8', 'fstp        st(0)', None),
    (0x0432, 'E9 41 FF FF FF', 'jmp         %08X', ('local', 888)),
    (0x0437, 'D9 45 1C', 'fld         dword ptr [ebp+1Ch]', None),
    (0x043A, 'D8 D1', 'fcom        st(1)', None),
    (0x043C, 'DF E0', 'fnstsw      ax', None),
    (0x043E, 'F6 C4 01', 'test        ah,1', None),
    (0x0441, '75 04', 'jne         %08X', ('local', 1095)),
    (0x0443, 'DD D9', 'fstp        st(1)', None),
    (0x0445, 'EB 02', 'jmp         %08X', ('local', 1097)),
    (0x0447, 'DD D8', 'fstp        st(0)', None),
    (0x0449, 'D9 96 88 00 00 00', 'fst         dword ptr [esi+00000088h]', None),
    (0x044F, 'D8 6C 24 10', 'fsubr       dword ptr [esp+10h]', None),
    (0x0453, 'D8 4D 18', 'fmul        dword ptr [ebp+18h]', None),
    (0x0456, 'D9 EE', 'fldz', None),
    (0x0458, 'D8 D9', 'fcomp       st(1)', None),
    (0x045A, 'DF E0', 'fnstsw      ax', None),
    (0x045C, 'F6 C4 01', 'test        ah,1', None),
    (0x045F, '74 18', 'je          %08X', ('local', 1145)),
    (0x0461, 'D9 E8', 'fld1', None),
    (0x0463, 'D8 D1', 'fcom        st(1)', None),
    (0x0465, 'DF E0', 'fnstsw      ax', None),
    (0x0467, 'F6 C4 01', 'test        ah,1', None),
    (0x046A, '74 02', 'je          %08X', ('local', 1134)),
    (0x046C, 'D9 C9', 'fxch        st(1)', None),
    (0x046E, 'DD D8', 'fstp        st(0)', None),
    (0x0470, 'D9 9C 24 48 01 00 00', 'fstp        dword ptr [esp+00000148h]', None),
    (0x0477, 'EB 0D', 'jmp         %08X', ('local', 1158)),
    (0x0479, 'DD D8', 'fstp        st(0)', None),
    (0x047B, 'C7 84 24 48 01 00 00 00 00 00 00', 'mov         dword ptr [esp+00000148h],0', None),
    (0x0486, '8B 45 54', 'mov         eax,dword ptr [ebp+54h]', None),
    (0x0489, '0B 45 58', 'or          eax,dword ptr [ebp+58h]', None),
    (0x048C, '74 75', 'je          %08X', ('local', 1283)),
    (0x048E, 'D9 44 24 10', 'fld         dword ptr [esp+10h]', None),
    (0x0492, 'D8 5D 5C', 'fcomp       dword ptr [ebp+5Ch]', None),
    (0x0495, 'DF E0', 'fnstsw      ax', None),
    (0x0497, 'F6 C4 01', 'test        ah,1', None),
    (0x049A, '75 67', 'jne         %08X', ('local', 1283)),
    (0x049C, 'D9 84 24 54 01 00 00', 'fld         dword ptr [esp+00000154h]', None),
    (0x04A3, 'D8 B6 BC 00 00 00', 'fdiv        dword ptr [esi+000000BCh]', None),
    (0x04A9, 'D9 E1', 'fabs', None),
    (0x04AB, 'D8 5D 54', 'fcomp       dword ptr [ebp+54h]', None),
    (0x04AE, 'DF E0', 'fnstsw      ax', None),
    (0x04B0, 'F6 C4 01', 'test        ah,1', None),
    (0x04B3, '75 4E', 'jne         %08X', ('local', 1283)),
    (0x04B5, '83 7D 58 00', 'cmp         dword ptr [ebp+58h],0', None),
    (0x04B9, '74 39', 'je          %08X', ('local', 1268)),
    (0x04BB, '8B 84 24 08 01 00 00', 'mov         eax,dword ptr [esp+00000108h]', None),
    (0x04C2, '85 C0', 'test        eax,eax', None),
    (0x04C4, '74 3D', 'je          %08X', ('local', 1283)),
    (0x04C6, '40', 'inc         eax', None),
    (0x04C7, 'D9 87 24 02 00 00', 'fld         dword ptr [edi+00000224h]', None),
    (0x04CD, 'E8 0F 02 00 00', 'call        %08X', ('local', 1761)),
    (0x04D2, '85 C9', 'test        ecx,ecx', None),
    (0x04D4, '74 2B', 'je          %08X', ('local', 1281)),
    (0x04D6, 'D8 8B 2A 0E 00 00', 'fmul        dword ptr [ebx+00000E2Ah]', None),
    (0x04DC, 'D8 A3 2E 0E 00 00', 'fsub        dword ptr [ebx+00000E2Eh]', None),
    (0x04E2, 'D8 A7 2C 02 00 00', 'fsub        dword ptr [edi+0000022Ch]', None),
    (0x04E8, 'D9 E1', 'fabs', None),
    (0x04EA, 'D8 5D 58', 'fcomp       dword ptr [ebp+58h]', None),
    (0x04ED, 'DF E0', 'fnstsw      ax', None),
    (0x04EF, 'F6 C4 01', 'test        ah,1', None),
    (0x04F2, '75 0F', 'jne         %08X', ('local', 1283)),
    (0x04F4, 'C7 84 24 44 01 00 00 00 00 00 00', 'mov         dword ptr [esp+00000144h],0', None),
    (0x04FF, 'EB 02', 'jmp         %08X', ('local', 1283)),
    (0x0501, 'DD D8', 'fstp        st(0)', None),
    (0x0503, '81 C4 14 01 00 00', 'add         esp,114h', None),
    (0x0509, '61', 'popad', None),
    (0x050A, 'E9 00 00 00 00', 'jmp', ('ext', 4434677)),
    (0x050F, '81 C4 14 01 00 00', 'add         esp,114h', None),
    (0x0515, '61', 'popad', None),
    (0x0516, '8B 4E 10', 'mov         ecx,dword ptr [esi+10h]', None),
    (0x0519, 'C7 44 24 14 00 00 00 00', 'mov         dword ptr [esp+14h],0', None),
    (0x0521, 'E9 00 00 00 00', 'jmp', ('ext', 4434421)),
    (0x0526, '53', 'push        ebx', None),
    (0x0527, '51', 'push        ecx', None),
    (0x0528, '52', 'push        edx', None),
    (0x0529, '56', 'push        esi', None),
    (0x052A, '8B F0', 'mov         esi,eax', None),
    (0x052C, 'E8 00 00 00 00', 'call        %08X', ('local', 1329)),
    (0x0531, '5B', 'pop         ebx', None),
    (0x0532, 'E8 00 00 00 00', 'call', ('ext', 4208528)),
    (0x0537, '8B D0', 'mov         edx,eax', None),
    (0x0539, '8B 42 10', 'mov         eax,dword ptr [edx+10h]', None),
    (0x053C, '83 F8 05', 'cmp         eax,5', None),
    (0x053F, '77 49', 'ja          %08X', ('local', 1418)),
    (0x0541, '0F B6 8C 03 81 05 00 00', 'movzx       ecx,byte ptr [ebx+eax+00000581h]', None),
    (0x0549, '85 C9', 'test        ecx,ecx', None),
    (0x054B, '74 3D', 'je          %08X', ('local', 1418)),
    (0x054D, '8B 86 04 03 00 00', 'mov         eax,dword ptr [esi+00000304h]', None),
    (0x0553, '83 F8 06', 'cmp         eax,6', None),
    (0x0556, '76 02', 'jbe         %08X', ('local', 1370)),
    (0x0558, '33 C0', 'xor         eax,eax', None),
    (0x055A, '83 F9 02', 'cmp         ecx,2', None),
    (0x055D, '75 1B', 'jne         %08X', ('local', 1402)),
    (0x055F, '8B C8', 'mov         ecx,eax', None),
    (0x0561, '85 C9', 'test        ecx,ecx', None),
    (0x0563, '75 01', 'jne         %08X', ('local', 1382)),
    (0x0565, '41', 'inc         ecx', None),
    (0x0566, '81 BA 98 2D 00 00 53 54 44 47', 'cmp         dword ptr [edx+00002D98h],47445453h', None),
    (0x0570, '75 18', 'jne         %08X', ('local', 1418)),
    (0x0572, '3B 8A 70 2E 00 00', 'cmp         ecx,dword ptr [edx+00002E70h]', None),
    (0x0578, '7F 10', 'jg          %08X', ('local', 1418)),
    (0x057A, '6B C0 7C', 'imul        eax,eax,7Ch', None),
    (0x057D, '8D 84 03 89 05 00 00', 'lea         eax,[ebx+eax+00000589h]', None),
    (0x0584, '83 78 2C 00', 'cmp         dword ptr [eax+2Ch],0', None),
    (0x0588, '75 02', 'jne         %08X', ('local', 1420)),
    (0x058A, '33 C0', 'xor         eax,eax', None),
    (0x058C, '5E', 'pop         esi', None),
    (0x058D, '5A', 'pop         edx', None),
    (0x058E, '59', 'pop         ecx', None),
    (0x058F, '5B', 'pop         ebx', None),
    (0x0590, 'C3', 'ret', None),
    (0x0591, '', ':geo_obst', None),
    (0x0591, 'D9 5C 24 54', 'fstp        dword ptr [esp+54h]', None),
    (0x0595, '60', 'pushad', None),
    (0x0596, 'E8 00 00 00 00', 'call        %08X', ('local', 1435)),
    (0x059B, '5B', 'pop         ebx', None),
    (0x059C, '8B 47 10', 'mov         eax,dword ptr [edi+10h]', None),
    (0x059F, 'E8 82 FF FF FF', 'call        %08X', ('local', 1318)),
    (0x05A4, '85 C0', 'test        eax,eax', None),
    (0x05A6, '0F 84 C9 00 00 00', 'je          %08X', ('local', 1653)),
    (0x05AC, '8B E8', 'mov         ebp,eax', None),
    (0x05AE, '83 7D 6C 00', 'cmp         dword ptr [ebp+6Ch],0', None),
    (0x05B2, '0F 84 BD 00 00 00', 'je          %08X', ('local', 1653)),
    (0x05B8, '8B 4F 10', 'mov         ecx,dword ptr [edi+10h]', None),
    (0x05BB, '83 79 44 00', 'cmp         dword ptr [ecx+44h],0', None),
    (0x05BF, '0F 84 B0 00 00 00', 'je          %08X', ('local', 1653)),
    (0x05C5, '83 7E 44 00', 'cmp         dword ptr [esi+44h],0', None),
    (0x05C9, '0F 84 A6 00 00 00', 'je          %08X', ('local', 1653)),
    (0x05CF, 'E8 00 00 00 00', 'call', ('ext', 4378192)),
    (0x05D4, 'D8 4D 68', 'fmul        dword ptr [ebp+68h]', None),
    (0x05D7, '8B CE', 'mov         ecx,esi', None),
    (0x05D9, 'E8 00 00 00 00', 'call', ('ext', 4378192)),
    (0x05DE, 'DE D9', 'fcompp', None),
    (0x05E0, 'DF E0', 'fnstsw      ax', None),
    (0x05E2, 'F6 C4 01', 'test        ah,1', None),
    (0x05E5, '0F 84 8A 00 00 00', 'je          %08X', ('local', 1653)),
    (0x05EB, 'D9 44 24 38', 'fld         dword ptr [esp+38h]', None),
    (0x05EF, 'D8 8B 8B 08 00 00', 'fmul        dword ptr [ebx+0000088Bh]', None),
    (0x05F5, 'D9 C0', 'fld         st(0)', None),
    (0x05F7, 'D8 4D 70', 'fmul        dword ptr [ebp+70h]', None),
    (0x05FA, 'D9 86 24 02 00 00', 'fld         dword ptr [esi+00000224h]', None),
    (0x0600, 'D8 E1', 'fsub        st,st(1)', None),
    (0x0602, 'D9 5C 24 70', 'fstp        dword ptr [esp+70h]', None),
    (0x0606, 'D9 44 24 38', 'fld         dword ptr [esp+38h]', None),
    (0x060A, 'D8 8B 83 08 00 00', 'fmul        dword ptr [ebx+00000883h]', None),
    (0x0610, 'DE C1', 'faddp       st(1),st', None),
    (0x0612, 'D9 54 24 78', 'fst         dword ptr [esp+78h]', None),
    (0x0616, 'D9 5C 24 38', 'fstp        dword ptr [esp+38h]', None),
    (0x061A, 'DD D8', 'fstp        st(0)', None),
    (0x061C, 'D9 86 2C 02 00 00', 'fld         dword ptr [esi+0000022Ch]', None),
    (0x0622, 'D8 65 6C', 'fsub        dword ptr [ebp+6Ch]', None),
    (0x0625, 'D9 45 6C', 'fld         dword ptr [ebp+6Ch]', None),
    (0x0628, 'D8 C0', 'fadd        st,st(0)', None),
    (0x062A, 'D9 83 8F 08 00 00', 'fld         dword ptr [ebx+0000088Fh]', None),
    (0x0630, 'D8 DA', 'fcomp       st(2)', None),
    (0x0632, 'DF E0', 'fnstsw      ax', None),
    (0x0634, 'F6 C4 01', 'test        ah,1', None),
    (0x0637, '75 17', 'jne         %08X', ('local', 1616)),
    (0x0639, 'DD D8', 'fstp        st(0)', None),
    (0x063B, 'DD D8', 'fstp        st(0)', None),
    (0x063D, 'D9 E8', 'fld1', None),
    (0x063F, 'D9 E0', 'fchs', None),
    (0x0641, 'D9 86 2C 02 00 00', 'fld         dword ptr [esi+0000022Ch]', None),
    (0x0647, 'D8 45 6C', 'fadd        dword ptr [ebp+6Ch]', None),
    (0x064A, 'D9 E8', 'fld1', None),
    (0x064C, 'DE C1', 'faddp       st(1),st', None),
    (0x064E, 'EB 1D', 'jmp         %08X', ('local', 1645)),
    (0x0650, 'D9 C1', 'fld         st(1)', None),
    (0x0652, 'D8 C1', 'fadd        st,st(1)', None),
    (0x0654, 'D9 E8', 'fld1', None),
    (0x0656, 'D8 A3 8F 08 00 00', 'fsub        dword ptr [ebx+0000088Fh]', None),
    (0x065C, 'DE D9', 'fcompp', None),
    (0x065E, 'DF E0', 'fnstsw      ax', None),
    (0x0660, 'F6 C4 01', 'test        ah,1', None),
    (0x0663, '74 08', 'je          %08X', ('local', 1645)),
    (0x0665, 'DD D8', 'fstp        st(0)', None),
    (0x0667, 'D9 83 93 08 00 00', 'fld         dword ptr [ebx+00000893h]', None),
    (0x066D, 'D9 5C 24 7C', 'fstp        dword ptr [esp+7Ch]', None),
    (0x0671, 'D9 5C 24 74', 'fstp        dword ptr [esp+74h]', None),
    (0x0675, '61', 'popad', None),
    (0x0676, 'D9 44 24 50', 'fld         dword ptr [esp+50h]', None),
    (0x067A, 'E9 00 00 00 00', 'jmp', ('ext', 4430194)),
    (0x067F, '51', 'push        ecx', None),
    (0x0680, '52', 'push        edx', None),
    (0x0681, '50', 'push        eax', None),
    (0x0682, 'E8 00 00 00 00', 'call', ('ext', 4208528)),
    (0x0687, '8B 48 1C', 'mov         ecx,dword ptr [eax+1Ch]', None),
    (0x068A, '83 F9 01', 'cmp         ecx,1', None),
    (0x068D, '74 0A', 'je          %08X', ('local', 1689)),
    (0x068F, '83 F9 03', 'cmp         ecx,3', None),
    (0x0692, '74 05', 'je          %08X', ('local', 1689)),
    (0x0694, '8B 40 20', 'mov         eax,dword ptr [eax+20h]', None),
    (0x0697, 'EB 0A', 'jmp         %08X', ('local', 1699)),
    (0x0699, '8B 48 48', 'mov         ecx,dword ptr [eax+48h]', None),
    (0x069C, '83 E1 03', 'and         ecx,3', None),
    (0x069F, '8B 44 88 28', 'mov         eax,dword ptr [eax+ecx*4+28h]', None),
    (0x06A3, 'E8 00 00 00 00', 'call        %08X', ('local', 1704)),
    (0x06A8, '5A', 'pop         edx', None),
    (0x06A9, '59', 'pop         ecx', None),
    (0x06AA, '80 BA 9E 17 00 00 00', 'cmp         byte ptr [edx+0000179Eh],0', None),
    (0x06B1, '74 14', 'je          %08X', ('local', 1735)),
    (0x06B3, '83 F9 06', 'cmp         ecx,6', None),
    (0x06B6, '76 02', 'jbe         %08X', ('local', 1722)),
    (0x06B8, '33 C9', 'xor         ecx,ecx', None),
    (0x06BA, 'C1 E1 09', 'shl         ecx,9', None),
    (0x06BD, '8D 84 0A A2 17 00 00', 'lea         eax,[edx+ecx+000017A2h]', None),
    (0x06C4, '5A', 'pop         edx', None),
    (0x06C5, '59', 'pop         ecx', None),
    (0x06C6, 'C3', 'ret', None),
    (0x06C7, '3B 82 96 07 00 00', 'cmp         eax,dword ptr [edx+00000796h]', None),
    (0x06CD, '73 0D', 'jae         %08X', ('local', 1756)),
    (0x06CF, 'C1 E0 09', 'shl         eax,9', None),
    (0x06D2, '8D 84 02 9A 07 00 00', 'lea         eax,[edx+eax+0000079Ah]', None),
    (0x06D9, '5A', 'pop         edx', None),
    (0x06DA, '59', 'pop         ecx', None),
    (0x06DB, 'C3', 'ret', None),
    (0x06DC, '33 C0', 'xor         eax,eax', None),
    (0x06DE, '5A', 'pop         edx', None),
    (0x06DF, '59', 'pop         ecx', None),
    (0x06E0, 'C3', 'ret', None),
    (0x06E1, '83 EC 08', 'sub         esp,8', None),
    (0x06E4, 'C7 04 24 00 01 00 00', 'mov         dword ptr [esp],100h', None),
    (0x06EB, 'DA 0C 24', 'fimul       dword ptr [esp]', None),
    (0x06EE, 'C7 04 24 00 00 80 3F', 'mov         dword ptr [esp],3F800000h', None),
    (0x06F5, 'D8 24 24', 'fsub        dword ptr [esp]', None),
    (0x06F8, 'DB 54 24 04', 'fist        dword ptr [esp+4]', None),
    (0x06FC, 'DA 64 24 04', 'fisub       dword ptr [esp+4]', None),
    (0x0700, 'C7 04 24 00 00 00 3F', 'mov         dword ptr [esp],3F000000h', None),
    (0x0707, 'D8 04 24', 'fadd        dword ptr [esp]', None),
    (0x070A, '8B 4C 24 04', 'mov         ecx,dword ptr [esp+4]', None),
    (0x070E, '8D 51 01', 'lea         edx,[ecx+1]', None),
    (0x0711, '81 E1 FF 00 00 00', 'and         ecx,0FFh', None),
    (0x0717, '81 E2 FF 00 00 00', 'and         edx,0FFh', None),
    (0x071D, '0F B6 0C 48', 'movzx       ecx,byte ptr [eax+ecx*2]', None),
    (0x0721, '0F B6 14 50', 'movzx       edx,byte ptr [eax+edx*2]', None),
    (0x0725, '85 C9', 'test        ecx,ecx', None),
    (0x0727, '74 1B', 'je          %08X', ('local', 1860)),
    (0x0729, '85 D2', 'test        edx,edx', None),
    (0x072B, '74 17', 'je          %08X', ('local', 1860)),
    (0x072D, '89 0C 24', 'mov         dword ptr [esp],ecx', None),
    (0x0730, '89 54 24 04', 'mov         dword ptr [esp+4],edx', None),
    (0x0734, 'DB 44 24 04', 'fild        dword ptr [esp+4]', None),
    (0x0738, 'DA 24 24', 'fisub       dword ptr [esp]', None),
    (0x073B, 'DE C9', 'fmulp       st(1),st', None),
    (0x073D, 'DA 04 24', 'fiadd       dword ptr [esp]', None),
    (0x0740, '83 C4 08', 'add         esp,8', None),
    (0x0743, 'C3', 'ret', None),
    (0x0744, 'DD D8', 'fstp        st(0)', None),
    (0x0746, 'D9 EE', 'fldz', None),
    (0x0748, '33 C9', 'xor         ecx,ecx', None),
    (0x074A, '83 C4 08', 'add         esp,8', None),
    (0x074D, 'C3', 'ret', None),
    (0x074E, '', ':geo_line', None),
    (0x074E, '60', 'pushad', None),
    (0x074F, '83 EC 40', 'sub         esp,40h', None),
    (0x0752, 'E8 00 00 00 00', 'call        %08X', ('local', 1879)),
    (0x0757, '5B', 'pop         ebx', None),
    (0x0758, 'E8 00 00 00 00', 'call', ('ext', 4208528)),
    (0x075D, '8B D0', 'mov         edx,eax', None),
    (0x075F, '8B 40 10', 'mov         eax,dword ptr [eax+10h]', None),
    (0x0762, '83 F8 05', 'cmp         eax,5', None),
    (0x0765, '0F 87 24 02 00 00', 'ja          %08X', ('local', 2447)),
    (0x076B, '0F B6 BC 03 5B 03 00 00', 'movzx       edi,byte ptr [ebx+eax+0000035Bh]', None),
    (0x0773, '85 FF', 'test        edi,edi', None),
    (0x0775, '0F 84 14 02 00 00', 'je          %08X', ('local', 2447)),
    (0x077B, '8B 4E 10', 'mov         ecx,dword ptr [esi+10h]', None),
    (0x077E, '8B 81 04 03 00 00', 'mov         eax,dword ptr [ecx+00000304h]', None),
    (0x0784, '83 F8 06', 'cmp         eax,6', None),
    (0x0787, '76 02', 'jbe         %08X', ('local', 1931)),
    (0x0789, '33 C0', 'xor         eax,eax', None),
    (0x078B, '83 FF 02', 'cmp         edi,2', None),
    (0x078E, '75 23', 'jne         %08X', ('local', 1971)),
    (0x0790, '8B C8', 'mov         ecx,eax', None),
    (0x0792, '85 C9', 'test        ecx,ecx', None),
    (0x0794, '75 01', 'jne         %08X', ('local', 1943)),
    (0x0796, '41', 'inc         ecx', None),
    (0x0797, '81 BA 98 2D 00 00 53 54 44 47', 'cmp         dword ptr [edx+00002D98h],47445453h', None),
    (0x07A1, '0F 85 E8 01 00 00', 'jne         %08X', ('local', 2447)),
    (0x07A7, '3B 8A 70 2E 00 00', 'cmp         ecx,dword ptr [edx+00002E70h]', None),
    (0x07AD, '0F 8F DC 01 00 00', 'jg          %08X', ('local', 2447)),
    (0x07B3, '6B C0 7C', 'imul        eax,eax,7Ch', None),
    (0x07B6, '8D BC 03 63 03 00 00', 'lea         edi,[ebx+eax+00000363h]', None),
    (0x07BD, '83 7F 2C 00', 'cmp         dword ptr [edi+2Ch],0', None),
    (0x07C1, '0F 84 C8 01 00 00', 'je          %08X', ('local', 2447)),
    (0x07C7, '83 7F 4C 00', 'cmp         dword ptr [edi+4Ch],0', None),
    (0x07CB, '74 77', 'je          %08X', ('local', 2116)),
    (0x07CD, '8B 46 10', 'mov         eax,dword ptr [esi+10h]', None),
    (0x07D0, '8B 80 04 03 00 00', 'mov         eax,dword ptr [eax+00000304h]', None),
    (0x07D6, 'E8 A4 FE FF FF', 'call        %08X', ('local', 1663)),
    (0x07DB, '85 C0', 'test        eax,eax', None),
    (0x07DD, '74 65', 'je          %08X', ('local', 2116)),
    (0x07DF, '40', 'inc         eax', None),
    (0x07E0, 'D9 44 24 7C', 'fld         dword ptr [esp+7Ch]', None),
    (0x07E4, 'E8 F8 FE FF FF', 'call        %08X', ('local', 1761)),
    (0x07E9, '85 C9', 'test        ecx,ecx', None),
    (0x07EB, '74 55', 'je          %08X', ('local', 2114)),
    (0x07ED, 'D8 8B DF 06 00 00', 'fmul        dword ptr [ebx+000006DFh]', None),
    (0x07F3, 'D8 A3 E3 06 00 00', 'fsub        dword ptr [ebx+000006E3h]', None),
    (0x07F9, 'D8 A3 C7 06 00 00', 'fsub        dword ptr [ebx+000006C7h]', None),
    (0x07FF, 'D8 4F 64', 'fmul        dword ptr [edi+64h]', None),
    (0x0802, 'D8 83 C7 06 00 00', 'fadd        dword ptr [ebx+000006C7h]', None),
    (0x0808, 'D9 47 50', 'fld         dword ptr [edi+50h]', None),
    (0x080B, 'D9 E0', 'fchs', None),
    (0x080D, 'D8 D1', 'fcom        st(1)', None),
    (0x080F, 'DF E0', 'fnstsw      ax', None),
    (0x0811, 'F6 C4 41', 'test        ah,41h', None),
    (0x0814, '75 02', 'jne         %08X', ('local', 2072)),
    (0x0816, 'D9 C9', 'fxch        st(1)', None),
    (0x0818, 'DD D8', 'fstp        st(0)', None),
    (0x081A, 'D9 E8', 'fld1', None),
    (0x081C, 'D8 47 50', 'fadd        dword ptr [edi+50h]', None),
    (0x081F, 'D8 D1', 'fcom        st(1)', None),
    (0x0821, 'DF E0', 'fnstsw      ax', None),
    (0x0823, 'F6 C4 01', 'test        ah,1', None),
    (0x0826, '75 04', 'jne         %08X', ('local', 2092)),
    (0x0828, 'DD D8', 'fstp        st(0)', None),
    (0x082A, 'EB 02', 'jmp         %08X', ('local', 2094)),
    (0x082C, 'DD D9', 'fstp        st(1)', None),
    (0x082E, 'D8 64 24 70', 'fsub        dword ptr [esp+70h]', None),
    (0x0832, 'D8 4F 4C', 'fmul        dword ptr [edi+4Ch]', None),
    (0x0835, 'D8 44 24 70', 'fadd        dword ptr [esp+70h]', None),
    (0x0839, 'D9 5C 24 70', 'fstp        dword ptr [esp+70h]', None),
    (0x083D, 'E9 4D 01 00 00', 'jmp         %08X', ('local', 2447)),
    (0x0842, 'DD D8', 'fstp        st(0)', None),
    (0x0844, '83 7F 30 00', 'cmp         dword ptr [edi+30h],0', None),
    (0x0848, '0F 84 41 01 00 00', 'je          %08X', ('local', 2447)),
    (0x084E, '8B CD', 'mov         ecx,ebp', None),
    (0x0850, 'E8 00 00 00 00', 'call', ('ext', 4470768)),
    (0x0855, 'D9 5C 24 28', 'fstp        dword ptr [esp+28h]', None),
    (0x0859, 'D9 47 38', 'fld         dword ptr [edi+38h]', None),
    (0x085C, 'D8 67 3C', 'fsub        dword ptr [edi+3Ch]', None),
    (0x085F, 'D8 74 24 28', 'fdiv        dword ptr [esp+28h]', None),
    (0x0863, 'D8 44 24 7C', 'fadd        dword ptr [esp+7Ch]', None),
    (0x0867, 'D9 5C 24 2C', 'fstp        dword ptr [esp+2Ch]', None),
    (0x086B, 'D9 47 3C', 'fld         dword ptr [edi+3Ch]', None),
    (0x086E, 'D8 74 24 28', 'fdiv        dword ptr [esp+28h]', None),
    (0x0872, 'D9 5C 24 30', 'fstp        dword ptr [esp+30h]', None),
    (0x0876, 'C7 44 24 34 03 00 00 00', 'mov         dword ptr [esp+34h],3', None),
    (0x087E, '8D 74 24 10', 'lea         esi,[esp+10h]', None),
    (0x0882, '6A 00', 'push        0', None),
    (0x0884, '68 00 00 00 3F', 'push        3F000000h', None),
    (0x0889, 'FF 74 24 34', 'push        dword ptr [esp+34h]', None),
    (0x088D, '8D 44 24 0C', 'lea         eax,[esp+0Ch]', None),
    (0x0891, '50', 'push        eax', None),
    (0x0892, '8B CD', 'mov         ecx,ebp', None),
    (0x0894, 'E8 00 00 00 00', 'call', ('ext', 4470992)),
    (0x0899, '8B 04 24', 'mov         eax,dword ptr [esp]', None),
    (0x089C, '89 06', 'mov         dword ptr [esi],eax', None),
    (0x089E, '8B 44 24 08', 'mov         eax,dword ptr [esp+8]', None),
    (0x08A2, '89 46 04', 'mov         dword ptr [esi+4],eax', None),
    (0x08A5, '83 C6 08', 'add         esi,8', None),
    (0x08A8, 'D9 44 24 2C', 'fld         dword ptr [esp+2Ch]', None),
    (0x08AC, 'D8 44 24 30', 'fadd        dword ptr [esp+30h]', None),
    (0x08B0, 'D9 5C 24 2C', 'fstp        dword ptr [esp+2Ch]', None),
    (0x08B4, 'FF 4C 24 34', 'dec         dword ptr [esp+34h]', None),
    (0x08B8, '75 C8', 'jne         %08X', ('local', 2178)),
    (0x08BA, 'D9 44 24 18', 'fld         dword ptr [esp+18h]', None),
    (0x08BE, 'D8 64 24 10', 'fsub        dword ptr [esp+10h]', None),
    (0x08C2, 'D9 44 24 24', 'fld         dword ptr [esp+24h]', None),
    (0x08C6, 'D8 64 24 1C', 'fsub        dword ptr [esp+1Ch]', None),
    (0x08CA, 'DE C9', 'fmulp       st(1),st', None),
    (0x08CC, 'D9 44 24 1C', 'fld         dword ptr [esp+1Ch]', None),
    (0x08D0, 'D8 64 24 14', 'fsub        dword ptr [esp+14h]', None),
    (0x08D4, 'D9 44 24 20', 'fld         dword ptr [esp+20h]', None),
    (0x08D8, 'D8 64 24 18', 'fsub        dword ptr [esp+18h]', None),
    (0x08DC, 'DE C9', 'fmulp       st(1),st', None),
    (0x08DE, 'D9 5C 24 38', 'fstp        dword ptr [esp+38h]', None),
    (0x08E2, 'D8 64 24 38', 'fsub        dword ptr [esp+38h]', None),
    (0x08E6, 'D8 C0', 'fadd        st,st(0)', None),
    (0x08E8, 'D9 5C 24 38', 'fstp        dword ptr [esp+38h]', None),
    (0x08EC, 'D9 44 24 18', 'fld         dword ptr [esp+18h]', None),
    (0x08F0, 'D8 64 24 10', 'fsub        dword ptr [esp+10h]', None),
    (0x08F4, 'D8 C8', 'fmul        st,st(0)', None),
    (0x08F6, 'D9 44 24 1C', 'fld         dword ptr [esp+1Ch]', None),
    (0x08FA, 'D8 64 24 14', 'fsub        dword ptr [esp+14h]', None),
    (0x08FE, 'D8 C8', 'fmul        st,st(0)', None),
    (0x0900, 'DE C1', 'faddp       st(1),st', None),
    (0x0902, 'D9 FA', 'fsqrt', None),
    (0x0904, 'D9 44 24 20', 'fld         dword ptr [esp+20h]', None),
    (0x0908, 'D8 64 24 18', 'fsub        dword ptr [esp+18h]', None),
    (0x090C, 'D8 C8', 'fmul        st,st(0)', None),
    (0x090E, 'D9 44 24 24', 'fld         dword ptr [esp+24h]', None),
    (0x0912, 'D8 64 24 1C', 'fsub        dword ptr [esp+1Ch]', None),
    (0x0916, 'D8 C8', 'fmul        st,st(0)', None),
    (0x0918, 'DE C1', 'faddp       st(1),st', None),
    (0x091A, 'D9 FA', 'fsqrt', None),
    (0x091C, 'DE C9', 'fmulp       st(1),st', None),
    (0x091E, 'D9 44 24 20', 'fld         dword ptr [esp+20h]', None),
    (0x0922, 'D8 64 24 10', 'fsub        dword ptr [esp+10h]', None),
    (0x0926, 'D8 C8', 'fmul        st,st(0)', None),
    (0x0928, 'D9 44 24 24', 'fld         dword ptr [esp+24h]', None),
    (0x092C, 'D8 64 24 14', 'fsub        dword ptr [esp+14h]', None),
    (0x0930, 'D8 C8', 'fmul        st,st(0)', None),
    (0x0932, 'DE C1', 'faddp       st(1),st', None),
    (0x0934, 'D9 FA', 'fsqrt', None),
    (0x0936, 'DE C9', 'fmulp       st(1),st', None),
    (0x0938, 'D8 47 24', 'fadd        dword ptr [edi+24h]', None),
    (0x093B, 'D9 5C 24 3C', 'fstp        dword ptr [esp+3Ch]', None),
    (0x093F, 'D9 44 24 38', 'fld         dword ptr [esp+38h]', None),
    (0x0943, 'D8 74 24 3C', 'fdiv        dword ptr [esp+3Ch]', None),
    (0x0947, 'D8 4F 34', 'fmul        dword ptr [edi+34h]', None),
    (0x094A, 'D9 E8', 'fld1', None),
    (0x094C, 'D8 D1', 'fcom        st(1)', None),
    (0x094E, 'DF E0', 'fnstsw      ax', None),
    (0x0950, 'F6 C4 01', 'test        ah,1', None),
    (0x0953, '74 02', 'je          %08X', ('local', 2391)),
    (0x0955, 'D9 C9', 'fxch        st(1)', None),
    (0x0957, 'DD D8', 'fstp        st(0)', None),
    (0x0959, 'D9 E8', 'fld1', None),
    (0x095B, 'D9 E0', 'fchs', None),
    (0x095D, 'D8 D1', 'fcom        st(1)', None),
    (0x095F, 'DF E0', 'fnstsw      ax', None),
    (0x0961, 'F6 C4 41', 'test        ah,41h', None),
    (0x0964, '75 02', 'jne         %08X', ('local', 2408)),
    (0x0966, 'D9 C9', 'fxch        st(1)', None),
    (0x0968, 'DD D8', 'fstp        st(0)', None),
    (0x096A, 'D8 4F 30', 'fmul        dword ptr [edi+30h]', None),
    (0x096D, 'D8 83 C7 06 00 00', 'fadd        dword ptr [ebx+000006C7h]', None),
    (0x0973, 'D8 64 24 70', 'fsub        dword ptr [esp+70h]', None),
    (0x0977, 'D8 4F 40', 'fmul        dword ptr [edi+40h]', None),
    (0x097A, 'D8 44 24 70', 'fadd        dword ptr [esp+70h]', None),
    (0x097E, 'D9 5C 24 70', 'fstp        dword ptr [esp+70h]', None),
    (0x0982, '83 C4 40', 'add         esp,40h', None),
    (0x0985, '61', 'popad', None),
    (0x0986, '89 7C 24 18', 'mov         dword ptr [esp+18h],edi', None),
    (0x098A, 'E9 00 00 00 00', 'jmp', ('ext', 4429216)),
    (0x098F, '83 C4 40', 'add         esp,40h', None),
    (0x0992, '61', 'popad', None),
    (0x0993, '89 7C 24 18', 'mov         dword ptr [esp+18h],edi', None),
    (0x0997, 'E9 00 00 00 00', 'jmp', ('ext', 4429216)),
    (0x099C, '', ':geo_watch', None),
    (0x099C, '8B 4E 10', 'mov         ecx,dword ptr [esi+10h]', None),
    (0x099F, '53', 'push        ebx', None),
    (0x09A0, '57', 'push        edi', None),
    (0x09A1, 'E8 00 00 00 00', 'call        %08X', ('local', 2470)),
    (0x09A6, '5B', 'pop         ebx', None),
    (0x09A7, '8D BE C0 00 00 00', 'lea         edi,[esi+000000C0h]', None),
    (0x09AD, '80 B9 08 03 00 00 00', 'cmp         byte ptr [ecx+00000308h],0', None),
    (0x09B4, '0F 85 E7 00 00 00', 'jne         %08X', ('local', 2721)),
    (0x09BA, '83 B9 D0 02 00 00 02', 'cmp         dword ptr [ecx+000002D0h],2', None),
    (0x09C1, '0F 85 CB 00 00 00', 'jne         %08X', ('local', 2706)),
    (0x09C7, '51', 'push        ecx', None),
    (0x09C8, 'E8 00 00 00 00', 'call', ('ext', 4208528)),
    (0x09CD, '59', 'pop         ecx', None),
    (0x09CE, '8B D0', 'mov         edx,eax', None),
    (0x09D0, '8B 42 10', 'mov         eax,dword ptr [edx+10h]', None),
    (0x09D3, '83 F8 05', 'cmp         eax,5', None),
    (0x09D6, '0F 87 C5 00 00 00', 'ja          %08X', ('local', 2721)),
    (0x09DC, '80 BC 03 A8 22 00 00 00', 'cmp         byte ptr [ebx+eax+000022A8h],0', None),
    (0x09E4, '75 26', 'jne         %08X', ('local', 2572)),
    (0x09E6, '81 BA 98 2D 00 00 53 54 44 47', 'cmp         dword ptr [edx+00002D98h],47445453h', None),
    (0x09F0, '0F 85 AB 00 00 00', 'jne         %08X', ('local', 2721)),
    (0x09F6, '83 BA 70 2E 00 00 00', 'cmp         dword ptr [edx+00002E70h],0', None),
    (0x09FD, '75 0D', 'jne         %08X', ('local', 2572)),
    (0x09FF, '83 BA 6C 2E 00 00 83', 'cmp         dword ptr [edx+00002E6Ch],0FFFFFF83h', None),
    (0x0A06, '0F 84 95 00 00 00', 'je          %08X', ('local', 2721)),
    (0x0A0C, 'C6 81 4C 02 00 00 01', 'mov         byte ptr [ecx+0000024Ch],1', None),
    (0x0A13, '83 B9 9C 02 00 00 14', 'cmp         dword ptr [ecx+0000029Ch],14h', None),
    (0x0A1A, '74 67', 'je          %08X', ('local', 2691)),
    (0x0A1C, 'D9 81 20 02 00 00', 'fld         dword ptr [ecx+00000220h]', None),
    (0x0A22, 'D9 07', 'fld         dword ptr [edi]', None),
    (0x0A24, 'D9 C1', 'fld         st(1)', None),
    (0x0A26, 'D8 83 B8 22 00 00', 'fadd        dword ptr [ebx+000022B8h]', None),
    (0x0A2C, 'D8 D9', 'fcomp       st(1)', None),
    (0x0A2E, 'DF E0', 'fnstsw      ax', None),
    (0x0A30, 'F6 C4 01', 'test        ah,1', None),
    (0x0A33, '75 59', 'jne         %08X', ('local', 2702)),
    (0x0A35, 'D8 83 BC 22 00 00', 'fadd        dword ptr [ebx+000022BCh]', None),
    (0x0A3B, 'DE D9', 'fcompp', None),
    (0x0A3D, 'DF E0', 'fnstsw      ax', None),
    (0x0A3F, 'F6 C4 01', 'test        ah,1', None),
    (0x0A42, '75 4E', 'jne         %08X', ('local', 2706)),
    (0x0A44, 'D9 47 04', 'fld         dword ptr [edi+4]', None),
    (0x0A47, 'D8 84 24 94 00 00 00', 'fadd        dword ptr [esp+00000094h]', None),
    (0x0A4E, 'D9 57 04', 'fst         dword ptr [edi+4]', None),
    (0x0A51, 'D8 9B B0 22 00 00', 'fcomp       dword ptr [ebx+000022B0h]', None),
    (0x0A57, 'DF E0', 'fnstsw      ax', None),
    (0x0A59, 'F6 C4 41', 'test        ah,41h', None),
    (0x0A5C, '75 43', 'jne         %08X', ('local', 2721)),
    (0x0A5E, '8B 81 9C 02 00 00', 'mov         eax,dword ptr [ecx+0000029Ch]', None),
    (0x0A64, '83 F8 0A', 'cmp         eax,0Ah', None),
    (0x0A67, '74 38', 'je          %08X', ('local', 2721)),
    (0x0A69, '83 F8 0F', 'cmp         eax,0Fh', None),
    (0x0A6C, '74 33', 'je          %08X', ('local', 2721)),
    (0x0A6E, '83 F8 14', 'cmp         eax,14h', None),
    (0x0A71, '74 2E', 'je          %08X', ('local', 2721)),
    (0x0A73, '83 F8 18', 'cmp         eax,18h', None),
    (0x0A76, '74 29', 'je          %08X', ('local', 2721)),
    (0x0A78, '8B 41 5C', 'mov         eax,dword ptr [ecx+5Ch]', None),
    (0x0A7B, '85 C0', 'test        eax,eax', None),
    (0x0A7D, '74 22', 'je          %08X', ('local', 2721)),
    (0x0A7F, 'C6 40 08 01', 'mov         byte ptr [eax+8],1', None),
    (0x0A83, '8B 83 B4 22 00 00', 'mov         eax,dword ptr [ebx+000022B4h]', None),
    (0x0A89, '89 47 04', 'mov         dword ptr [edi+4],eax', None),
    (0x0A8C, 'EB 13', 'jmp         %08X', ('local', 2721)),
    (0x0A8E, 'DD D8', 'fstp        st(0)', None),
    (0x0A90, 'DD D8', 'fstp        st(0)', None),
    (0x0A92, '8B 81 20 02 00 00', 'mov         eax,dword ptr [ecx+00000220h]', None),
    (0x0A98, '89 07', 'mov         dword ptr [edi],eax', None),
    (0x0A9A, 'C7 47 04 00 00 00 00', 'mov         dword ptr [edi+4],0', None),
    (0x0AA1, '5F', 'pop         edi', None),
    (0x0AA2, '5B', 'pop         ebx', None),
    (0x0AA3, '8B 81 D0 02 00 00', 'mov         eax,dword ptr [ecx+000002D0h]', None),
    (0x0AA9, 'E9 00 00 00 00', 'jmp', ('ext', 4433681)),
    (0x0AAE, '47 45 4F 31 02 02 02 02 02 02 00 1F 00 00 80 40 8F C2 F5 3D 0E 00 00 00 CD CC 0C 40 00 00 80 40 00 00 48 42 00 00 00 3F 00 00 40 41 00 C0 79 44', '; GEO_DRIVER data +0', None),
    (0x0ADE, '6F 12 83 3A 00 00 00 3F 01 00 00 00 00 00 80 BE 00 00 F0 41 00 00 20 41 00 00 C0 40 CD CC CC 3E CD CC 8C 3F CD CC 4C 3E 00 00 00 3F 00 00 40 3F', '; GEO_DRIVER data +48', None),
    (0x0B0E, '00 00 00 00 00 00 00 00 00 00 C8 41 00 00 00 00 00 00 80 3F 00 00 00 3F CD CC CC 3E 00 00 A0 41 00 00 70 41 00 00 20 42 00 00 80 40 8F C2 F5 3D', '; GEO_DRIVER data +96', None),
    (0x0B3E, '0E 00 00 00 CD CC 0C 40 00 00 80 40 00 00 48 42 00 00 00 3F 00 00 40 41 00 C0 79 44 6F 12 83 3A 00 00 00 3F 01 00 00 00 00 00 80 BE 00 00 F0 41', '; GEO_DRIVER data +144', None),
    (0x0B6E, '00 00 20 41 00 00 C0 40 CD CC CC 3E CD CC 8C 3F CD CC 4C 3E 00 00 00 3F 00 00 40 3F 00 00 00 00 00 00 00 00 00 00 C8 41 00 00 00 00 00 00 80 3F', '; GEO_DRIVER data +192', None),
    (0x0B9E, '00 00 00 3F CD CC CC 3E 00 00 A0 41 00 00 70 41 00 00 20 42 00 00 80 40 8F C2 F5 3D 0E 00 00 00 CD CC 0C 40 00 00 80 40 00 00 48 42 00 00 00 3F', '; GEO_DRIVER data +240', None),
    (0x0BCE, '00 00 40 41 00 C0 79 44 6F 12 83 3A 00 00 00 3F 01 00 00 00 00 00 80 BE 00 00 F0 41 00 00 20 41 00 00 C0 40 CD CC CC 3E CD CC 8C 3F CD CC 4C 3E', '; GEO_DRIVER data +288', None),
    (0x0BFE, '00 00 00 3F 00 00 40 3F 00 00 00 00 00 00 00 00 00 00 C8 41 00 00 00 00 00 00 80 3F 00 00 00 3F CD CC CC 3E 00 00 A0 41 00 00 70 41 00 00 20 42', '; GEO_DRIVER data +336', None),
    (0x0C2E, '00 00 80 40 8F C2 F5 3D 0E 00 00 00 CD CC 0C 40 00 00 80 40 00 00 48 42 00 00 00 3F 00 00 40 41 00 C0 79 44 6F 12 83 3A 00 00 00 3F 01 00 00 00', '; GEO_DRIVER data +384', None),
    (0x0C5E, '00 00 80 BE 00 00 F0 41 00 00 20 41 00 00 C0 40 CD CC CC 3E CD CC 8C 3F CD CC 4C 3E 00 00 00 3F 00 00 40 3F 00 00 00 00 00 00 00 00 00 00 C8 41', '; GEO_DRIVER data +432', None),
    (0x0C8E, '00 00 00 00 00 00 80 3F 00 00 00 3F CD CC CC 3E 00 00 A0 41 00 00 70 41 00 00 20 42 00 00 80 40 8F C2 F5 3D 0E 00 00 00 CD CC 0C 40 00 00 80 40', '; GEO_DRIVER data +480', None),
    (0x0CBE, '00 00 48 42 00 00 00 3F 00 00 40 41 00 C0 79 44 6F 12 83 3A 00 00 00 3F 01 00 00 00 00 00 80 BE 00 00 F0 41 00 00 20 41 00 00 C0 40 CD CC CC 3E', '; GEO_DRIVER data +528', None),
    (0x0CEE, 'CD CC 8C 3F CD CC 4C 3E 00 00 00 3F 00 00 40 3F 00 00 00 00 00 00 00 00 00 00 C8 41 00 00 00 00 00 00 80 3F 00 00 00 3F CD CC CC 3E 00 00 A0 41', '; GEO_DRIVER data +576', None),
    (0x0D1E, '00 00 70 41 00 00 20 42 00 00 80 40 8F C2 F5 3D 0E 00 00 00 CD CC 0C 40 00 00 80 40 00 00 48 42 00 00 00 3F 00 00 40 41 00 C0 79 44 6F 12 83 3A', '; GEO_DRIVER data +624', None),
    (0x0D4E, '00 00 00 3F 01 00 00 00 00 00 80 BE 00 00 F0 41 00 00 20 41 00 00 C0 40 CD CC CC 3E CD CC 8C 3F CD CC 4C 3E 00 00 00 3F 00 00 40 3F 00 00 00 00', '; GEO_DRIVER data +672', None),
    (0x0D7E, '00 00 00 00 00 00 C8 41 00 00 00 00 00 00 80 3F 00 00 00 3F CD CC CC 3E 00 00 A0 41 00 00 70 41 00 00 20 42 00 00 80 40 8F C2 F5 3D 0E 00 00 00', '; GEO_DRIVER data +720', None),
    (0x0DAE, 'CD CC 0C 40 00 00 80 40 00 00 48 42 00 00 00 3F 00 00 40 41 00 C0 79 44 6F 12 83 3A 00 00 00 3F 01 00 00 00 00 00 80 BE 00 00 F0 41 00 00 20 41', '; GEO_DRIVER data +768', None),
    (0x0DDE, '00 00 C0 40 CD CC CC 3E CD CC 8C 3F CD CC 4C 3E 00 00 00 3F 00 00 40 3F 00 00 00 00 00 00 00 00 00 00 C8 41 00 00 00 00 00 00 80 3F 00 00 00 3F', '; GEO_DRIVER data +816', None),
    (0x0E0E, 'CD CC CC 3E 00 00 A0 41 00 00 70 41 00 00 20 42 00 00 00 3F 00 00 00 BF AB AA AA 3E CD CC CC 3D 00 00 40 40 0D 68 D3 3B 04 02 81 3C 08 04 C2 3F', '; GEO_DRIVER data +864', None),
    (0x0E3E, '08 00 00 00 7A 7E 7A 82 78 84 76 80 76 77 76 6E 78 6E 78 7A 78 89 78 93 76 95 74 95 72 94 72 94 72 95 72 91 72 86 72 7A 72 75 72 76 74 78 74 77', '; GEO_DRIVER data +912', None),
    (0x0E6E, '74 7A 74 82 74 7F 72 7A 72 7C 72 84 72 8A 72 8B 72 8B 70 84 70 74 70 6C 6E 71 6C 79 6C 7E 6C 7C 6C 79 6E 7A 70 79 72 7B 72 80 74 7E 74 7A 74 7A', '; GEO_DRIVER data +960', None),
    (0x0E9E, '74 79 74 77 74 75 76 73 76 70 76 6F 76 73 76 79 76 7B 76 77 78 76 78 7A 76 7A 74 75 74 73 72 72 74 72 74 71 74 70 74 6F 76 70 76 76 78 7E 78 84', '; GEO_DRIVER data +1008', None),
    (0x0ECE, '78 87 78 8B 78 8B 78 84 78 82 78 86 78 88 76 8B 76 8E 76 8E 76 8D 76 88 76 82 74 85 74 8C 74 90 74 91 74 91 74 8D 72 87 72 80 72 7F 72 7F 72 79', '; GEO_DRIVER data +1056', None),
    (0x0EFE, '74 76 74 77 76 78 76 7B 76 7E 76 81 76 83 76 86 76 88 74 88 74 88 76 8B 76 8E 78 90 78 90 78 8F 76 8E 76 8E 76 8E 76 88 76 7E 76 7B 74 7C 72 78', '; GEO_DRIVER data +1104', None),
    (0x0F2E, '72 73 72 77 72 81 72 86 72 83 72 7C 72 73 72 71 72 7A 72 88 74 91 74 92 76 8B 76 7E 76 71 74 6D 72 70 72 77 74 82 74 8C 74 92 74 94 72 92 74 8E', '; GEO_DRIVER data +1152', None),
    (0x0F5E, '74 8B 76 87 74 83 72 7F 70 7C 6E 7A 6E 74 6E 70 6E 72 6E 77 6E 7A 6E 77 70 72 72 76 72 7C 72 84 72 8D 74 92 74 92 74 8F 74 8F 74 8E 76 8C 76 8E', '; GEO_DRIVER data +1200', None),
    (0x0F8E, '76 91 76 95 76 97 76 96 76 93 78 8C 76 83 76 79 74 71 72 6B 70 68 6E 6A 6A 70 68 76 6A 7B 6C 81 6E 88 70 8D 70 8F 70 90 70 90 70 90 70 91 70 90', '; GEO_DRIVER data +1248', None),
    (0x0FBE, '70 8D 72 8A 72 8A 74 8C 74 89 74 7F 74 76 72 75 70 77 6E 77 70 76 70 77 72 7B 72 80 72 82 72 7E 74 76 74 72 74 79 74 84 74 8B 72 8D 72 8B 70 88', '; GEO_DRIVER data +1296', None),
    (0x0FEE, '70 88 6E 8C 6E 8F 6C 8A 6A 7F 66 77 5E 74 58 74 56 7E 56 8B 54 8C 56 85 5A 7F 60 7C 66 79 6C 73 6E 6D 6E 6C 70 6F 72 73 72 77 74 7B 76 7F 76 83', '; GEO_DRIVER data +1344', None),
    (0x101E, '76 87 78 8A 78 91 7A 96 78 96 78 92 76 8A 76 7D 76 73 74 6D 74 6B 76 6D 76 70 78 72 78 73 78 75 78 77 78 7A 62 86 66 86 6A 85 6C 85 6E 85 70 81', '; GEO_DRIVER data +1392', None),
    (0x104E, '72 7D 72 7D 72 7D 72 80 72 85 72 88 70 89 6A 89 64 88 64 87 62 87 62 89 64 8D 66 93 66 9E 62 9C 58 8B 4E 87 44 8E 44 89 46 7E 46 70 44 65 48 60', '; GEO_DRIVER data +1440', None),
    (0x107E, '4C 5F 4C 60 4C 5F 4A 5D 46 5A 48 5A 4C 5B 52 5D 56 60 5A 65 5E 6D 5E 78 5C 7C 54 82 50 9A 52 A5 56 A2 58 9E 5A 97 58 8D 54 86 50 83 50 7F 4E 77', '; GEO_DRIVER data +1488', None),
    (0x10AE, '4A 6E 40 68 34 65 36 67 3E 72 48 7A 4E 7F 54 87 58 89 5A 89 5A 8D 5C 8F 5C 91 5A 93 5A 95 5C 97 5E 94 5E 8D 60 88 62 89 62 8A 62 82 64 76 62 71', '; GEO_DRIVER data +1536', None),
    (0x10DE, '60 6F 60 6B 60 6B 60 6E 5C 79 5C 8F 5A 9B 58 98 5A 92 5C 8E 5C 8C 5E 8A 60 88 64 87 68 87 6C 86 6E 87 70 87 72 88 72 86 72 81 70 7D 70 7C 70 7C', '; GEO_DRIVER data +1584', None),
    (0x110E, '70 7D 70 7C 70 79 72 76 72 73 72 74 72 77 72 7A 72 7A 74 75 74 77 74 7D 74 81 74 82 74 82 76 86 74 89 74 86 74 83 74 85 74 87 72 84 72 83 70 83', '; GEO_DRIVER data +1632', None),
    (0x113E, '70 82 70 82 70 80 6E 7F 6E 7D 6E 77 6E 74 6E 78 6C 78 6C 74 6E 6E 70 6D 72 6F 74 73 74 75 76 76 78 75 76 74 76 72 74 6F 74 70 72 78 70 82 70 86', '; GEO_DRIVER data +1680', None),
    (0x116E, '70 84 70 85 6E 87 6E 84 6C 83 6A 80 6A 76 6A 6C 6A 6C 6C 72 6E 77 6E 7B 70 7D 70 7E 72 7F 74 81 74 83 76 86 74 88 74 8B 74 8E 74 90 72 91 72 91', '; GEO_DRIVER data +1728', None),
    (0x119E, '70 8F 70 8A 70 82 70 7D 70 7E 70 7C 6E 75 6E 77 6C 81 6A 85 6A 7F 68 74 66 6C 64 76 5E 92 54 A3 4C 9F 4E 97 52 90 52 89 52 7E 50 71 4C 66 4A 5F', '; GEO_DRIVER data +1776', None),
    (0x11CE, '48 5D 4A 5D 4C 5C 50 5B 54 5E 58 63 5A 66 5E 6B 60 72 5E 77 58 85 4E 98 44 9F 48 97 50 91 56 88 5A 75 5E 6A 60 6A 64 6B 66 6E 66 75 66 7D 66 83', '; GEO_DRIVER data +1824', None),
    (0x11FE, '66 87 66 8D 64 92 64 93 62 91 62 8D 60 7E 5C 66 56 5B 52 5A 4A 56 46 52 48 58 4E 65 52 72 58 7D 5C 84 5E 8B 62 8F 64 8F 64 8B 64 86 64 7E 60 73', '; GEO_DRIVER data +1872', None),
    (0x122E, '5E 79 54 92 44 A2 40 A0 44 99 4C 93 52 8E 58 88 5C 85 60 85 76 94 76 94 76 90 76 8B 74 89 74 89 74 88 74 8F 76 96 76 98 76 99 76 97 76 92 76 8C', '; GEO_DRIVER data +1920', None),
    (0x125E, '74 83 70 77 6E 70 6E 71 6E 74 6E 75 70 72 70 6D 70 6B 70 68 70 68 70 6B 70 6D 70 6F 70 72 70 72 72 72 72 73 72 74 74 79 74 7B 76 79 76 7B 76 81', '; GEO_DRIVER data +1968', None),
    (0x128E, '76 87 76 8D 76 92 76 92 76 8E 76 8A 76 8A 74 8A 72 89 70 88 6E 86 70 81 70 7C 72 76 70 6E 6C 6B 6C 6E 6C 73 6E 74 6E 72 6E 70 6E 6F 6E 6D 6C 6C', '; GEO_DRIVER data +2016', None),
    (0x12BE, '6C 6D 6C 6E 6E 71 70 73 72 6F 72 6C 72 6A 72 69 70 6C 70 74 70 80 70 8B 70 93 70 96 70 94 70 8C 6E 88 6E 89 6E 89 70 89 70 89 70 88 72 85 72 83', '; GEO_DRIVER data +2064', None),
    (0x12EE, '72 83 72 83 72 84 72 84 74 83 74 84 72 85 72 83 70 83 72 7E 72 77 72 7A 72 81 74 7C 74 71 72 70 72 76 70 7C 6E 84 6E 8B 70 8F 70 92 70 93 6E 8F', '; GEO_DRIVER data +2112', None),
    (0x131E, '62 8E 50 8D 3C 84 2E 7E 38 82 48 8A 54 90 5C 93 62 8F 66 85 68 82 6A 84 6A 88 6A 8E 6A 8F 6A 8D 6A 8C 6C 8D 6E 8E 6E 8C 6C 8B 6C 89 6C 88 6A 89', '; GEO_DRIVER data +2160', None),
    (0x134E, '6A 8B 6A 90 6C 92 6E 8F 6E 8F 6C 8D 6C 85 6E 84 6E 88 6E 8A 6E 8A 6E 89 6E 8B 6E 8F 6E 91 6E 91 66 93 58 8C 48 78 38 6B 32 6C 38 74 42 7E 4E 7F', '; GEO_DRIVER data +2208', None),
    (0x137E, '58 78 5E 75 64 74 66 74 6A 75 6C 77 6E 7B 70 7F 72 83 74 86 74 87 74 86 76 87 76 88 78 8A 76 8B 76 89 74 86 76 84 76 83 78 83 78 85 78 89 78 8B', '; GEO_DRIVER data +2256', None),
    (0x13AE, '78 8A 78 8C 76 8E 76 8F 78 8E 76 8D 74 8C 74 8A 74 88 76 87 78 88 78 87 78 86 78 87 78 84 78 81 76 83 74 87 74 87 72 80 6C 78 66 77 66 7C 6A 86', '; GEO_DRIVER data +2304', None),
    (0x13DE, '6C 90 6E 93 70 90 72 89 72 83 74 83 74 84 72 86 70 8D 70 8E 70 88 70 81 70 7C 6E 79 6E 78 6E 75 6E 71 6C 6F 6A 74 6A 7A 6A 7A 6E 77 70 74 6E 70', '; GEO_DRIVER data +2352', None),
    (0x140E, '6E 6F 6E 70 70 6C 72 6B 72 73 72 83 70 91 6E 98 6C 96 68 8F 66 85 66 79 60 87 52 A2 52 9E 5C 94 62 96 68 96 6C 94 6E 91 70 8E 72 8C 74 8B 74 89', '; GEO_DRIVER data +2400', None),
    (0x143E, '74 89 74 8F 78 87 78 89 7A 8C 7A 8E 7A 91 7A 94 7A 97 78 95 74 84 6E 63 6A 51 68 61 66 7B 68 8A 6A 8D 6C 88 6E 80 6C 75 6C 6C 6A 67 6C 65 6E 63', '; GEO_DRIVER data +2448', None),
    (0x146E, '6E 6F 6E 83 6A 83 68 7A 66 7E 66 83 66 7F 66 77 64 7C 64 91 66 9F 6A A6 6E A6 70 98 72 80 74 70 74 72 74 82 72 96 6C AC 60 C5 54 D7 4E DA 4C D4', '; GEO_DRIVER data +2496', None),
    (0x149E, '48 CE 48 BA 4C 93 54 7B 58 7B 5C 7B 62 75 66 77 66 83 6A 89 6C 86 6E 7E 6E 71 6C 62 6E 5C 70 5C 72 5F 72 66 72 6D 72 73 74 71 74 6A 74 68 74 69', '; GEO_DRIVER data +2544', None),
    (0x14CE, '76 6D 76 70 76 6F 74 6D 74 6B 74 70 74 7E 74 89 74 89 72 84 72 76 72 6C 72 74 72 85 72 92 72 99 72 92 72 80 72 7C 70 84 6E 8F 6C 9A 6A 99 6C 94', '; GEO_DRIVER data +2592', None),
    (0x14FE, '6C A2 66 C3 5E E1 58 E6 52 D3 56 C1 5E B3 62 A9 64 A5 66 A2 68 99 68 8D 68 88 68 87 68 88 6A 8F 6A 96 6E 9C 70 99 70 8F 72 8A 74 89 76 88 78 89', '; GEO_DRIVER data +2640', None),
    (0x152E, '78 89 78 89 78 8D 78 91 78 97 76 9B 74 93 72 7E 6E 72 6C 7E 6A 91 6A 9F 6C A7 6E A0 70 8C 72 77 72 72 74 7B 74 84 72 89 72 8B 70 84 70 75 70 6D', '; GEO_DRIVER data +2688', None),
    (0x155E, '70 76 70 84 72 8A 72 81 72 70 72 65 70 62 70 68 6E 78 6C 8C 6C 95 68 93 64 91 64 8C 66 81 66 7B 66 79 68 7A 6C 7C 6C 80 68 87 66 85 68 81 6A 88', '; GEO_DRIVER data +2736', None),
    (0x158E, '68 9B 62 AA 60 A9 62 A0 64 8F 64 7D 62 79 5E 7F 5C 81 5A 88 5C 90 5E 8C 62 7D 64 70 68 6C 6C 6F 70 75 72 7A 74 7F 76 80 76 83 74 84 70 84 6C 85', '; GEO_DRIVER data +2784', None),
    (0x15BE, '6A 87 6A 88 66 8B 66 8D 6A 8F 6E 8F 72 8C 72 8A 70 8B 70 91 6E 98 6E 9B 6E 9B 70 9C 72 A0 74 AB 76 AD 74 A8 74 AB 74 AC 72 A9 72 A5 70 A1 6E A1', '; GEO_DRIVER data +2832', None),
    (0x15EE, '6E A5 6E AA 6C B1 6E B8 70 AF 70 A1 72 A1 72 9C 72 8F 70 92 70 9A 70 97 70 8A 6E 79 6C 6E 6A 72 68 73 68 68 68 68 68 72 68 75 6C 74 70 76 72 79', '; GEO_DRIVER data +2880', None),
    (0x161E, '74 7A 76 76 78 75 78 76 76 79 76 80 74 89 74 8F 74 8E 74 8E 72 8F 72 88 72 7D 72 79 72 7B 74 83 76 88 76 87 74 78 74 76 74 77 74 79 74 79 74 79', '; GEO_DRIVER data +2928', None),
    (0x164E, '74 7B 74 7A 74 77 74 71 74 6B 74 6A 74 68 74 5D 74 54 74 51 74 4E 76 53 76 5F 76 72 74 8B 74 95 74 93 76 93 76 90 76 81 76 79 76 87 76 8F 74 8D', '; GEO_DRIVER data +2976', None),
    (0x167E, '74 8C 74 8C 74 8B 74 89 75 8A 73 88 6D 78 69 5C 65 45 63 4B 61 5F 5D 61 59 69 57 85 54 9F 52 A9 4E A4 4A 9A 46 94 44 99 40 9A 3C 84 3A 6B 36 73', '; GEO_DRIVER data +3024', None),
    (0x16AE, '30 93 2C 8D 2E 78 34 7B 3A 83 40 85 46 77 4C 69 52 68 56 64 58 60 5A 63 5C 62 5E 5C 62 5D 64 5E 66 5D 68 60 68 64 66 6C 62 78 5E 81 5C 7D 5A 68', '; GEO_DRIVER data +3072', None),
    (0x16DE, '58 40 54 24 54 28 54 34 54 3F 54 55 56 6D 5A 66 5C 55 5E 5E 60 71 62 84 64 92 66 8E 68 7D 6A 70 6A 6D 6C 6E 6C 6F 6E 71 6E 6C 6E 62 6E 5F 6E 62', '; GEO_DRIVER data +3120', None),
    (0x170E, '6C 64 6C 62 6A 5C 6A 59 6C 59 6C 5A 6C 5A 6C 6D 6E 89 6E 96 6E A0 6E A3 70 9D 70 94 72 85 72 7A 74 74 74 6E 74 68 76 63 76 62 76 66 74 68 76 71', '; GEO_DRIVER data +3168', None),
    (0x173E, '76 77 76 78 76 7D 78 7E 78 7A 78 79 78 7F 78 85 78 8F 78 9A 7A 9E 7A 9D 7A 98 7A 93 7A 8C 7A 8A 7C 8E 7C 8E 7C 8B 7C 8D 7A 90 7A 8D 76 8A 72 85', '; GEO_DRIVER data +3216', None),
    (0x176E, '70 80 6A 90 66 A6 62 99 5E 74 5C 5C 5A 51 58 41 56 42 52 60 50 74 4E 6C 4E 68 4E 6F 4E 76 4C 7D 4C 81 4A 84 48 85 48 84 46 82 44 7A 42 67 40 54', '; GEO_DRIVER data +3264', None),
    (0x179E, '40 4A 3E 54 3E 71 3E 87 42 8D 42 8D 42 89 48 89 4C 8A 50 84 56 76 5A 54 5C 2C 5E 24 60 38 60 5E 5E 8C 5C A3 5C 9F 60 91 62 95 64 A6 64 9F 66 82', '; GEO_DRIVER data +3312', None),
    (0x17CE, '68 77 6A 7B 6A 78 68 78 64 7D 5A 87 50 97 42 A0 30 A6 28 A5 34 95 3C 78 38 6A 30 72 26 68 26 58 30 54 38 53 3C 57 42 5E 48 64 4C 67 50 66 54 64', '; GEO_DRIVER data +3360', None),
    (0x17FE, '56 64 58 65 5A 66 5C 68 5C 71 5C 7F 5C 8E 5E 9A 60 98 62 91 64 8F 66 8D 66 8B 68 88 6A 86 6A 81 6C 7A 6E 78 6E 7C 6E 7F 6E 78 6E 60 6E 62 6E 83', '; GEO_DRIVER data +3408', None),
    (0x182E, '70 88 70 7A 72 72 72 71 72 76 74 76 74 72 74 72 74 76 74 78 74 7F 74 7D 74 7D 74 7D 74 7D 76 7C 76 7E 74 7F 74 78 72 70 72 6E 70 70 6C 6F 6A 6C', '; GEO_DRIVER data +3456', None),
    (0x185E, '6A 6C 6C 6F 6E 76 6C 7C 6C 82 6E 89 6E 8B 6C 88 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 60 7E 5A 61 4E 4E 44 65', '; GEO_DRIVER data +3504', None),
    (0x188E, '40 7B 38 7D 32 80 38 83 44 8C 4C 95 52 94 58 8F 5C 8F 5E 91 62 93 62 96 66 95 68 7F 6A 59 6C 4C 6C 64 6C 72 6C 6A 6C 6E 6E 88 70 A0 72 A5 72 96', '; GEO_DRIVER data +3552', None),
    (0x18BE, '74 7E 74 6E 76 6B 76 71 76 76 76 7C 76 82 76 82 76 7E 74 7A 74 79 72 75 72 6C 72 69 72 6B 72 6C 72 72 74 77 74 7A 74 7D 74 7C 72 77 72 78 72 79', '; GEO_DRIVER data +3600', None),
    (0x18EE, '70 76 6E 75 6E 75 70 75 72 77 72 7D 72 80 74 80 74 81 74 84 76 84 76 80 76 84 76 8D 78 91 76 94 76 97 76 93 78 88 78 85 78 88 78 88 78 82 78 7B', '; GEO_DRIVER data +3648', None),
    (0x191E, '78 79 78 7C 78 84 78 8F 78 95 78 98 78 9B 76 9A 76 95 76 94 76 90 76 8B 78 90 78 94 78 90 78 8C 78 8B 78 8A 76 89 74 89 72 89 70 8A 70 86 72 81', '; GEO_DRIVER data +3696', None),
    (0x194E, '72 84 74 89 74 85 74 80 76 81 76 82 76 85 76 88 76 8A 76 8C 74 92 72 94 72 95 72 93 72 90 70 90 72 8F 72 8D 74 8A 74 89 72 88 70 82 6E 79 6C 76', '; GEO_DRIVER data +3744', None),
    (0x197E, '6C 7E 6C 8C 6E 93 6E 90 6E 8D 6E 8F 6E 8D 6E 88 6C 83 6A 75 66 6C 62 7C 60 88 62 83 64 7F 68 80 6C 7F 6E 7E 70 7C 72 7C 74 7F 76 7D 76 79 76 76', '; GEO_DRIVER data +3792', None),
    (0x19AE, '76 75 76 79 74 7E 74 7D 74 7B 74 7D 74 83 74 86 74 85 74 83 74 82 72 83 72 7F 72 7C 72 7D 70 82 70 8A 70 8C 72 85 72 7E 72 7B 72 7B 72 76 72 6F', '; GEO_DRIVER data +3840', None),
    (0x19DE, '70 68 70 6C 72 7E 72 8D 72 90 72 91 74 94 74 8F 74 82 74 6E 72 5A 72 4D 72 4E 72 52 70 53 6E 5F 6E 6E 6E 68 6E 56 70 4E 70 4B 70 42 70 37 70 3E', '; GEO_DRIVER data +3888', None),
    (0x1A0E, '6E 5C 6E 77 6E 7A 70 7B 72 89 74 92 74 91 74 91 74 9A 74 A0 72 A1 72 96 72 89 72 8E 74 92 74 8C 76 82 76 78 78 76 78 71 78 6D 7A 72 7A 77 78 78', '; GEO_DRIVER data +3936', None),
    (0x1A3E, '76 7A 74 7E 74 68 76 63 7A 61 7C 65 7A 6D 78 7B 76 8D 74 A0 74 B4 74 CA 74 D3 74 CA 74 C8 74 D0 72 C8 70 A5 70 74 70 5B 72 5F 72 60 72 5D 72 5D', '; GEO_DRIVER data +3984', None),
    (0x1A6E, '72 5D 72 5A 72 4C 74 4F 76 76 76 90 76 B2 76 D3 76 BE 78 9B 78 7F 76 68 76 6C 76 6B 74 57 74 4C 74 50 74 5F 72 6C 72 71 72 71 72 6F 72 69 74 62', '; GEO_DRIVER data +4032', None),
    (0x1A9E, '74 5D 74 5D 74 64 72 6E 72 73 72 71 72 6A 72 64 70 63 70 65 6E 69 6E 6A 6E 6C 6E 74 6C 77 6C 74 6C 76 6C 77 6C 7A 6C 8A 6C 94 6C 8C 6C 81 6A 85', '; GEO_DRIVER data +4080', None),
    (0x1ACE, '6A 84 6A 71 68 64 64 64 64 6D 64 7B 66 80 66 78 66 70 68 6E 6A 71 6C 74 6E 77 70 7A 72 7E 74 85 74 8E 74 90 76 8E 78 88 78 82 76 81 74 84 74 84', '; GEO_DRIVER data +4128', None),
    (0x1AFE, '76 83 78 83 78 86 76 8A 74 8E 76 90 78 93 7A 95 7A 97 7A 9C 78 A0 76 A2 76 A2 76 9D 78 98 7A 9A 7C 9F 7A 9B 78 8D 74 78 72 5B 72 49 70 50 70 6A', '; GEO_DRIVER data +4176', None),
    (0x1B2E, '72 80 72 8C 74 95 76 9A 76 9B 78 9C 78 9C 76 9B 74 96 70 84 6E 5B 6E 2F 72 25 6E 42 60 6E 54 96 54 AB 5C B3 66 BA 6C B9 70 A7 74 90 78 7F 7A 75', '; GEO_DRIVER data +4224', None),
    (0x1B5E, '7A 72 7A 75 7C 78 7A 7B 78 7F 76 85 74 8A 72 8F 72 93 72 97 74 99 76 99 76 95 78 91 78 8E 78 8D 76 82 74 72 72 70 72 7B 74 88 74 8E 72 8B 70 80', '; GEO_DRIVER data +4272', None),
    (0x1B8E, '6E 77 6C 7D 6C 8E 6E 99 70 98 72 8E 72 82 72 82 72 85 74 7A 74 6C 76 71 78 7B 7A 7C 7A 7D 7A 7B 78 75 76 75 76 79 76 7D 74 7F 74 75 74 64 74 60', '; GEO_DRIVER data +4320', None),
    (0x1BBE, '76 67 78 6E 78 74 7A 75 7A 75 7A 74 78 75 76 7C 76 8D 74 97 74 96 74 95 74 94 74 94 74 96 74 95 74 97 72 99 72 96 70 90 70 89 6E 82 6C 7C 6C 78', '; GEO_DRIVER data +4368', None),
    (0x1BEE, '6C 78 6A 77 6A 78 6A 7A 6A 77 6C 72 6C 71 6C 6D 6C 69 6A 67 6C 69 6C 6F 6E 76 70 77 72 78 72 7D 72 85 72 8A 74 8C 74 8D 76 90 76 90 76 87 78 75', '; GEO_DRIVER data +4416', None),
    (0x1C1E, '76 69 6C 69 66 6C 68 82 64 A5 56 B7 4E B5 56 AB 5E A0 64 97 66 8F 6A 88 6C 7C 6E 70 6E 6F 70 6F 70 6C 72 6A 76 8A 78 8B 78 98 76 9E 76 98 76 8D', '; GEO_DRIVER data +4464', None),
    (0x1C4E, '74 83 72 7B 72 75 72 6C 72 6D 72 75 72 7B 72 7E 72 7A 72 79 74 7F 74 85 76 8B 76 8F 76 92 76 93 76 8D 76 8D 74 92 74 91 74 91 74 91 74 92 74 95', '; GEO_DRIVER data +4512', None),
    (0x1C7E, '74 95 74 96 74 95 74 95 76 94 76 92 76 8E 76 8D 76 8C 76 88 76 88 76 8E 76 91 74 91 72 90 72 8F 72 8C 72 92 72 98 72 93 72 87 72 7D 72 75 72 6A', '; GEO_DRIVER data +4560', None),
    (0x1CAE, '72 60 72 59 72 55 70 57 70 5C 70 5C 72 60 74 73 74 8A 74 98 72 A1 72 A8 72 AD 70 AF 70 AE 70 A9 70 A3 70 9D 70 99 70 9A 72 9B 72 93 74 92 76 9B', '; GEO_DRIVER data +4608', None),
    (0x1CDE, '76 9B 78 90 76 87 76 85 76 84 76 80 76 7A 74 76 74 79 74 7D 74 7C 74 7C 74 81 70 83 6E 80 6E 81 6E 81 70 84 70 93 72 9D 72 9C 72 98 74 94 74 8D', '; GEO_DRIVER data +4656', None),
    (0x1D0E, '74 7E 76 6D 76 66 78 68 76 75 76 87 74 8E 74 8D 76 89 74 8A 72 96 70 9B 70 9A 6E 95 6E 8D 6E 8E 6E 93 6E 96 70 92 74 86 76 77 76 6E 76 75 76 84', '; GEO_DRIVER data +4704', None),
    (0x1D3E, '74 91 74 97 74 95 74 87 72 80 70 7E 70 69 70 58 70 5B 70 68 72 76 72 7F 72 84 74 85 74 80 74 78 72 77 72 79 74 7A 76 7B 76 80 74 81 74 79 74 79', '; GEO_DRIVER data +4752', None),
    (0x1D6E, '72 82 72 89 70 8E 70 90 70 8E 72 86 72 7A 72 74 72 72 74 6E 74 6A 74 6C 74 77 74 85 74 8C 74 8D 76 8B 74 85 74 80 72 7D 74 7E 74 81 74 7F 74 7A', '; GEO_DRIVER data +4800', None),
    (0x1D9E, '76 7C 76 85 78 8B 78 8C 78 8E 76 91 76 91 74 93 74 98 74 9A 75 9A 75 95 75 8E 75 85 73 7B 73 7B 71 73 71 63 71 5E 71 64 71 69 70 6D 72 76 72 79', '; GEO_DRIVER data +4848', None),
    (0x1DCE, '72 75 74 7D 74 8B 74 87 72 81 72 84 70 89 70 89 70 8E 72 95 74 96 74 8C 76 7D 76 74 74 6C 70 69 68 76 64 84 60 82 5E 76 5E 6C 62 6A 64 6A 68 67', '; GEO_DRIVER data +4896', None),
    (0x1DFE, '6A 65 6E 65 70 67 70 69 70 6E 72 74 72 77 74 7F 76 88 76 8D 76 91 74 97 74 9B 74 97 70 8F 6C 8C 6C 8C 6E 8E 70 90 70 90 70 8F 70 93 70 97 70 9E', '; GEO_DRIVER data +4944', None),
    (0x1E2E, '70 A4 72 A5 72 98 72 80 74 7B 74 87 76 89 76 7F 76 80 76 8B 47 45 4F 32 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +4992', None),
    (0x1E5E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5040', None),
    (0x1E8E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5088', None),
    (0x1EBE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5136', None),
    (0x1EEE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5184', None),
    (0x1F1E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5232', None),
    (0x1F4E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5280', None),
    (0x1F7E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5328', None),
    (0x1FAE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5376', None),
    (0x1FDE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5424', None),
    (0x200E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5472', None),
    (0x203E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5520', None),
    (0x206E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5568', None),
    (0x209E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5616', None),
    (0x20CE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5664', None),
    (0x20FE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5712', None),
    (0x212E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5760', None),
    (0x215E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5808', None),
    (0x218E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5856', None),
    (0x21BE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5904', None),
    (0x21EE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +5952', None),
    (0x221E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6000', None),
    (0x224E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6048', None),
    (0x227E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6096', None),
    (0x22AE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6144', None),
    (0x22DE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6192', None),
    (0x230E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6240', None),
    (0x233E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6288', None),
    (0x236E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6336', None),
    (0x239E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6384', None),
    (0x23CE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6432', None),
    (0x23FE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6480', None),
    (0x242E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6528', None),
    (0x245E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6576', None),
    (0x248E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6624', None),
    (0x24BE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6672', None),
    (0x24EE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6720', None),
    (0x251E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6768', None),
    (0x254E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6816', None),
    (0x257E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6864', None),
    (0x25AE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6912', None),
    (0x25DE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +6960', None),
    (0x260E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7008', None),
    (0x263E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7056', None),
    (0x266E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7104', None),
    (0x269E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7152', None),
    (0x26CE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7200', None),
    (0x26FE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7248', None),
    (0x272E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7296', None),
    (0x275E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7344', None),
    (0x278E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7392', None),
    (0x27BE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7440', None),
    (0x27EE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7488', None),
    (0x281E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7536', None),
    (0x284E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7584', None),
    (0x287E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7632', None),
    (0x28AE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7680', None),
    (0x28DE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7728', None),
    (0x290E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7776', None),
    (0x293E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7824', None),
    (0x296E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7872', None),
    (0x299E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7920', None),
    (0x29CE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +7968', None),
    (0x29FE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +8016', None),
    (0x2A2E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +8064', None),
    (0x2A5E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +8112', None),
    (0x2A8E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +8160', None),
    (0x2ABE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +8208', None),
    (0x2AEE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +8256', None),
    (0x2B1E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +8304', None),
    (0x2B4E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +8352', None),
    (0x2B7E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +8400', None),
    (0x2BAE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +8448', None),
    (0x2BDE, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +8496', None),
    (0x2C0E, '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00', '; GEO_DRIVER data +8544', None),
    (0x2C3E, '00 00 00 00 00 00 00 00 00 00 00 00 47 45 4F 33 00 00 00 01 01 01 00 00 00 00 A0 40 00 00 40 C0 0A D7 A3 3C 6F 12 03 3B 00', '; GEO_DRIVER data +8592', None),
)
# <<< GEO_DRIVER

# Hidden side faces of level.bsp (issue #32, "invisible pixels"): a pass over the level's triangles
# before the race removes steep faces whose front side the road covers. Source and the rule:
# .claude/sandbox/tools/hide_faces.asm (asm2py.py writes this table; never edit it by hand).
# >>> HIDE_FACES
# generated by .claude/sandbox/tools/asm2py.py from hide_faces.asm; do not edit by hand
HIDE_FACES = (
    (0x0000, '60', 'pushad', None),
    (0x0001, '81 EC 80 00 00 00', 'sub         esp,80h', None),
    (0x0007, 'E8 00 00 00 00', 'call        %08X', ('local', 12)),
    (0x000C, '5B', 'pop         ebx', None),
    (0x000D, '8B 84 24 A4 00 00 00', 'mov         eax,dword ptr [esp+000000A4h]', None),
    (0x0014, '89 04 24', 'mov         dword ptr [esp],eax', None),
    (0x0017, '89 5C 24 04', 'mov         dword ptr [esp+4],ebx', None),
    (0x001B, 'C7 44 24 08 00 00 00 00', 'mov         dword ptr [esp+8],0', None),
    (0x0023, '8B CC', 'mov         ecx,esp', None),
    (0x0025, '51', 'push        ecx', None),
    (0x0026, '8D 53 3C', 'lea         edx,[ebx+3Ch]', None),
    (0x0029, '52', 'push        edx', None),
    (0x002A, '50', 'push        eax', None),
    (0x002B, 'E8 00 00 00 00', 'call', ('ext', 5407664)),
    (0x0030, '83 C4 0C', 'add         esp,0Ch', None),
    (0x0033, '8B 44 24 08', 'mov         eax,dword ptr [esp+8]', None),
    (0x0037, 'A3 04 54 88 00', 'mov         dword ptr ds:[00885404h],eax', None),
    (0x003C, '81 C4 80 00 00 00', 'add         esp,80h', None),
    (0x0042, '61', 'popad', None),
    (0x0043, 'E9 00 00 00 00', 'jmp', ('ext', 5053408)),
    (0x0048, '55', 'push        ebp', None),
    (0x0049, '56', 'push        esi', None),
    (0x004A, '57', 'push        edi', None),
    (0x004B, '53', 'push        ebx', None),
    (0x004C, '8B 74 24 14', 'mov         esi,dword ptr [esp+14h]', None),
    (0x0050, '8B 6C 24 18', 'mov         ebp,dword ptr [esp+18h]', None),
    (0x0054, '33 DB', 'xor         ebx,ebx', None),
    (0x0056, '0F B7 86 84 00 00 00', 'movzx       eax,word ptr [esi+00000084h]', None),
    (0x005D, '3B D8', 'cmp         ebx,eax', None),
    (0x005F, '0F 83 F5 01 00 00', 'jae         %08X', ('local', 602)),
    (0x0065, '8B 7E 04', 'mov         edi,dword ptr [esi+4]', None),
    (0x0068, '8D 3C DF', 'lea         edi,[edi+ebx*8]', None),
    (0x006B, '8B 4E 08', 'mov         ecx,dword ptr [esi+8]', None),
    (0x006E, '0F B7 07', 'movzx       eax,word ptr [edi]', None),
    (0x0071, '8D 04 40', 'lea         eax,[eax+eax*2]', None),
    (0x0074, '8D 04 81', 'lea         eax,[ecx+eax*4]', None),
    (0x0077, '89 45 6C', 'mov         dword ptr [ebp+6Ch],eax', None),
    (0x007A, '0F B7 57 02', 'movzx       edx,word ptr [edi+2]', None),
    (0x007E, '8D 14 52', 'lea         edx,[edx+edx*2]', None),
    (0x0081, '8D 14 91', 'lea         edx,[ecx+edx*4]', None),
    (0x0084, '89 55 70', 'mov         dword ptr [ebp+70h],edx', None),
    (0x0087, '0F B7 47 04', 'movzx       eax,word ptr [edi+4]', None),
    (0x008B, '8D 04 40', 'lea         eax,[eax+eax*2]', None),
    (0x008E, '8D 0C 81', 'lea         ecx,[ecx+eax*4]', None),
    (0x0091, '89 4D 74', 'mov         dword ptr [ebp+74h],ecx', None),
    (0x0094, '8B 45 6C', 'mov         eax,dword ptr [ebp+6Ch]', None),
    (0x0097, 'E8 FF 01 00 00', 'call        %08X', ('local', 667)),
    (0x009C, 'D9 45 64', 'fld         dword ptr [ebp+64h]', None),
    (0x009F, 'C7 45 68 5F 70 89 30', 'mov         dword ptr [ebp+68h],3089705Fh', None),
    (0x00A6, 'D9 45 68', 'fld         dword ptr [ebp+68h]', None),
    (0x00A9, 'DF F1', 'fcomip      st,st(1)', None),
    (0x00AB, 'DD D8', 'fstp        st(0)', None),
    (0x00AD, '0F 83 A1 01 00 00', 'jae         %08X', ('local', 596)),
    (0x00B3, 'D9 45 5C', 'fld         dword ptr [ebp+5Ch]', None),
    (0x00B6, 'D9 E1', 'fabs', None),
    (0x00B8, 'D9 45 64', 'fld         dword ptr [ebp+64h]', None),
    (0x00BB, 'C7 45 68 00 00 00 3F', 'mov         dword ptr [ebp+68h],3F000000h', None),
    (0x00C2, 'D8 4D 68', 'fmul        dword ptr [ebp+68h]', None),
    (0x00C5, 'DF F1', 'fcomip      st,st(1)', None),
    (0x00C7, 'DD D8', 'fstp        st(0)', None),
    (0x00C9, '0F 86 85 01 00 00', 'jbe         %08X', ('local', 596)),
    (0x00CF, 'D9 45 58', 'fld         dword ptr [ebp+58h]', None),
    (0x00D2, 'D8 C8', 'fmul        st,st(0)', None),
    (0x00D4, 'D9 45 60', 'fld         dword ptr [ebp+60h]', None),
    (0x00D7, 'D8 C8', 'fmul        st,st(0)', None),
    (0x00D9, 'DE C1', 'faddp       st(1),st', None),
    (0x00DB, 'D9 FA', 'fsqrt', None),
    (0x00DD, 'D9 45 64', 'fld         dword ptr [ebp+64h]', None),
    (0x00E0, 'C7 45 68 BD 37 86 35', 'mov         dword ptr [ebp+68h],358637BDh', None),
    (0x00E7, 'D8 4D 68', 'fmul        dword ptr [ebp+68h]', None),
    (0x00EA, 'DF F1', 'fcomip      st,st(1)', None),
    (0x00EC, '0F 83 60 01 00 00', 'jae         %08X', ('local', 594)),
    (0x00F2, 'D9 45 58', 'fld         dword ptr [ebp+58h]', None),
    (0x00F5, 'D8 F1', 'fdiv        st,st(1)', None),
    (0x00F7, 'D9 5D 34', 'fstp        dword ptr [ebp+34h]', None),
    (0x00FA, 'D9 45 60', 'fld         dword ptr [ebp+60h]', None),
    (0x00FD, 'D8 F1', 'fdiv        st,st(1)', None),
    (0x00FF, 'D9 5D 38', 'fstp        dword ptr [ebp+38h]', None),
    (0x0102, 'DD D8', 'fstp        st(0)', None),
    (0x0104, '8B 45 6C', 'mov         eax,dword ptr [ebp+6Ch]', None),
    (0x0107, '8B 55 70', 'mov         edx,dword ptr [ebp+70h]', None),
    (0x010A, '8B 4D 74', 'mov         ecx,dword ptr [ebp+74h]', None),
    (0x010D, 'D9 41 04', 'fld         dword ptr [ecx+4]', None),
    (0x0110, 'D9 42 04', 'fld         dword ptr [edx+4]', None),
    (0x0113, 'DF F1', 'fcomip      st,st(1)', None),
    (0x0115, '72 11', 'jb          %08X', ('local', 296)),
    (0x0117, 'D9 40 04', 'fld         dword ptr [eax+4]', None),
    (0x011A, 'DF F1', 'fcomip      st,st(1)', None),
    (0x011C, 'DD D8', 'fstp        st(0)', None),
    (0x011E, '72 1E', 'jb          %08X', ('local', 318)),
    (0x0120, '89 45 2C', 'mov         dword ptr [ebp+2Ch],eax', None),
    (0x0123, '89 55 30', 'mov         dword ptr [ebp+30h],edx', None),
    (0x0126, 'EB 1C', 'jmp         %08X', ('local', 324)),
    (0x0128, 'DD D8', 'fstp        st(0)', None),
    (0x012A, 'D9 42 04', 'fld         dword ptr [edx+4]', None),
    (0x012D, 'D9 40 04', 'fld         dword ptr [eax+4]', None),
    (0x0130, 'DF F1', 'fcomip      st,st(1)', None),
    (0x0132, 'DD D8', 'fstp        st(0)', None),
    (0x0134, '72 08', 'jb          %08X', ('local', 318)),
    (0x0136, '89 45 2C', 'mov         dword ptr [ebp+2Ch],eax', None),
    (0x0139, '89 4D 30', 'mov         dword ptr [ebp+30h],ecx', None),
    (0x013C, 'EB 06', 'jmp         %08X', ('local', 324)),
    (0x013E, '89 55 2C', 'mov         dword ptr [ebp+2Ch],edx', None),
    (0x0141, '89 4D 30', 'mov         dword ptr [ebp+30h],ecx', None),
    (0x0144, '8B 45 2C', 'mov         eax,dword ptr [ebp+2Ch]', None),
    (0x0147, '8B 55 30', 'mov         edx,dword ptr [ebp+30h]', None),
    (0x014A, 'D9 02', 'fld         dword ptr [edx]', None),
    (0x014C, 'D8 20', 'fsub        dword ptr [eax]', None),
    (0x014E, 'D8 C8', 'fmul        st,st(0)', None),
    (0x0150, 'D9 42 04', 'fld         dword ptr [edx+4]', None),
    (0x0153, 'D8 60 04', 'fsub        dword ptr [eax+4]', None),
    (0x0156, 'D8 C8', 'fmul        st,st(0)', None),
    (0x0158, 'DE C1', 'faddp       st(1),st', None),
    (0x015A, 'D9 42 08', 'fld         dword ptr [edx+8]', None),
    (0x015D, 'D8 60 08', 'fsub        dword ptr [eax+8]', None),
    (0x0160, 'D8 C8', 'fmul        st,st(0)', None),
    (0x0162, 'DE C1', 'faddp       st(1),st', None),
    (0x0164, 'C7 45 68 0A D7 23 3B', 'mov         dword ptr [ebp+68h],3B23D70Ah', None),
    (0x016B, 'D9 45 68', 'fld         dword ptr [ebp+68h]', None),
    (0x016E, 'DF F1', 'fcomip      st,st(1)', None),
    (0x0170, 'DD D8', 'fstp        st(0)', None),
    (0x0172, '0F 87 DC 00 00 00', 'ja          %08X', ('local', 596)),
    (0x0178, 'C7 45 3C 00 00 00 00', 'mov         dword ptr [ebp+3Ch],0', None),
    (0x017F, '8B 45 3C', 'mov         eax,dword ptr [ebp+3Ch]', None),
    (0x0182, '83 F8 03', 'cmp         eax,3', None),
    (0x0185, '0F 83 B7 00 00 00', 'jae         %08X', ('local', 578)),
    (0x018B, 'B9 CD CC CC 3D', 'mov         ecx,3DCCCCCDh', None),
    (0x0190, '85 C0', 'test        eax,eax', None),
    (0x0192, '74 0F', 'je          %08X', ('local', 419)),
    (0x0194, 'B9 00 00 00 3F', 'mov         ecx,3F000000h', None),
    (0x0199, '83 F8 01', 'cmp         eax,1', None),
    (0x019C, '74 05', 'je          %08X', ('local', 419)),
    (0x019E, 'B9 66 66 66 3F', 'mov         ecx,3F666666h', None),
    (0x01A3, '89 4D 68', 'mov         dword ptr [ebp+68h],ecx', None),
    (0x01A6, '8B 45 2C', 'mov         eax,dword ptr [ebp+2Ch]', None),
    (0x01A9, '8B 55 30', 'mov         edx,dword ptr [ebp+30h]', None),
    (0x01AC, 'D9 02', 'fld         dword ptr [edx]', None),
    (0x01AE, 'D8 20', 'fsub        dword ptr [eax]', None),
    (0x01B0, 'D8 4D 68', 'fmul        dword ptr [ebp+68h]', None),
    (0x01B3, 'D8 00', 'fadd        dword ptr [eax]', None),
    (0x01B5, 'D9 42 04', 'fld         dword ptr [edx+4]', None),
    (0x01B8, 'D8 60 04', 'fsub        dword ptr [eax+4]', None),
    (0x01BB, 'D8 4D 68', 'fmul        dword ptr [ebp+68h]', None),
    (0x01BE, 'D8 40 04', 'fadd        dword ptr [eax+4]', None),
    (0x01C1, 'D9 42 08', 'fld         dword ptr [edx+8]', None),
    (0x01C4, 'D8 60 08', 'fsub        dword ptr [eax+8]', None),
    (0x01C7, 'D8 4D 68', 'fmul        dword ptr [ebp+68h]', None),
    (0x01CA, 'D8 40 08', 'fadd        dword ptr [eax+8]', None),
    (0x01CD, 'C7 45 68 9A 99 99 3E', 'mov         dword ptr [ebp+68h],3E99999Ah', None),
    (0x01D4, 'D9 45 68', 'fld         dword ptr [ebp+68h]', None),
    (0x01D7, 'D8 4D 38', 'fmul        dword ptr [ebp+38h]', None),
    (0x01DA, 'DE C1', 'faddp       st(1),st', None),
    (0x01DC, 'D9 55 18', 'fst         dword ptr [ebp+18h]', None),
    (0x01DF, 'D9 5D 24', 'fstp        dword ptr [ebp+24h]', None),
    (0x01E2, 'D9 C0', 'fld         st(0)', None),
    (0x01E4, 'D8 45 68', 'fadd        dword ptr [ebp+68h]', None),
    (0x01E7, 'D9 5D 14', 'fstp        dword ptr [ebp+14h]', None),
    (0x01EA, 'C7 45 68 CD CC CC 3D', 'mov         dword ptr [ebp+68h],3DCCCCCDh', None),
    (0x01F1, 'D8 65 68', 'fsub        dword ptr [ebp+68h]', None),
    (0x01F4, 'D9 5D 20', 'fstp        dword ptr [ebp+20h]', None),
    (0x01F7, 'C7 45 68 9A 99 99 3E', 'mov         dword ptr [ebp+68h],3E99999Ah', None),
    (0x01FE, 'D9 45 68', 'fld         dword ptr [ebp+68h]', None),
    (0x0201, 'D8 4D 34', 'fmul        dword ptr [ebp+34h]', None),
    (0x0204, 'DE C1', 'faddp       st(1),st', None),
    (0x0206, 'D9 55 10', 'fst         dword ptr [ebp+10h]', None),
    (0x0209, 'D9 5D 1C', 'fstp        dword ptr [ebp+1Ch]', None),
    (0x020C, 'C7 45 28 01 00 00 00', 'mov         dword ptr [ebp+28h],1', None),
    (0x0213, 'C7 45 0C 00 00 00 00', 'mov         dword ptr [ebp+0Ch],0', None),
    (0x021A, '55', 'push        ebp', None),
    (0x021B, '8B 45 04', 'mov         eax,dword ptr [ebp+4]', None),
    (0x021E, '8D 80 55 02 00 00', 'lea         eax,[eax+00000255h]', None),
    (0x0224, '50', 'push        eax', None),
    (0x0225, '8D 45 10', 'lea         eax,[ebp+10h]', None),
    (0x0228, '50', 'push        eax', None),
    (0x0229, 'FF 75 00', 'push        dword ptr [ebp]', None),
    (0x022C, 'E8 00 00 00 00', 'call', ('ext', 5321648)),
    (0x0231, '83 C4 10', 'add         esp,10h', None),
    (0x0234, '83 7D 0C 00', 'cmp         dword ptr [ebp+0Ch],0', None),
    (0x0238, '74 1A', 'je          %08X', ('local', 596)),
    (0x023A, 'FF 45 3C', 'inc         dword ptr [ebp+3Ch]', None),
    (0x023D, 'E9 3D FF FF FF', 'jmp         %08X', ('local', 383)),
    (0x0242, '66 8B 07', 'mov         ax,word ptr [edi]', None),
    (0x0245, '66 89 47 02', 'mov         word ptr [edi+2],ax', None),
    (0x0249, '66 89 47 04', 'mov         word ptr [edi+4],ax', None),
    (0x024D, 'FF 45 08', 'inc         dword ptr [ebp+8]', None),
    (0x0250, 'EB 02', 'jmp         %08X', ('local', 596)),
    (0x0252, 'DD D8', 'fstp        st(0)', None),
    (0x0254, '43', 'inc         ebx', None),
    (0x0255, 'E9 FC FD FF FF', 'jmp         %08X', ('local', 86)),
    (0x025A, '8B C6', 'mov         eax,esi', None),
    (0x025C, '5B', 'pop         ebx', None),
    (0x025D, '5F', 'pop         edi', None),
    (0x025E, '5E', 'pop         esi', None),
    (0x025F, '5D', 'pop         ebp', None),
    (0x0260, 'C3', 'ret', None),
    (0x0261, '55', 'push        ebp', None),
    (0x0262, '8B 6C 24 18', 'mov         ebp,dword ptr [esp+18h]', None),
    (0x0266, '8B 4C 24 10', 'mov         ecx,dword ptr [esp+10h]', None),
    (0x026A, '51', 'push        ecx', None),
    (0x026B, '8B 41 1C', 'mov         eax,dword ptr [ecx+1Ch]', None),
    (0x026E, '8B 51 20', 'mov         edx,dword ptr [ecx+20h]', None),
    (0x0271, '8B 49 24', 'mov         ecx,dword ptr [ecx+24h]', None),
    (0x0274, 'E8 22 00 00 00', 'call        %08X', ('local', 667)),
    (0x0279, '58', 'pop         eax', None),
    (0x027A, 'D9 45 64', 'fld         dword ptr [ebp+64h]', None),
    (0x027D, 'C7 45 68 CD CC 4C 3E', 'mov         dword ptr [ebp+68h],3E4CCCCDh', None),
    (0x0284, 'D8 4D 68', 'fmul        dword ptr [ebp+68h]', None),
    (0x0287, 'D9 45 5C', 'fld         dword ptr [ebp+5Ch]', None),
    (0x028A, 'DF F1', 'fcomip      st,st(1)', None),
    (0x028C, 'DD D8', 'fstp        st(0)', None),
    (0x028E, '76 09', 'jbe         %08X', ('local', 665)),
    (0x0290, 'C7 45 0C 01 00 00 00', 'mov         dword ptr [ebp+0Ch],1', None),
    (0x0297, '33 C0', 'xor         eax,eax', None),
    (0x0299, '5D', 'pop         ebp', None),
    (0x029A, 'C3', 'ret', None),
    (0x029B, 'D9 02', 'fld         dword ptr [edx]', None),
    (0x029D, 'D8 20', 'fsub        dword ptr [eax]', None),
    (0x029F, 'D9 5D 40', 'fstp        dword ptr [ebp+40h]', None),
    (0x02A2, 'D9 42 04', 'fld         dword ptr [edx+4]', None),
    (0x02A5, 'D8 60 04', 'fsub        dword ptr [eax+4]', None),
    (0x02A8, 'D9 5D 44', 'fstp        dword ptr [ebp+44h]', None),
    (0x02AB, 'D9 42 08', 'fld         dword ptr [edx+8]', None),
    (0x02AE, 'D8 60 08', 'fsub        dword ptr [eax+8]', None),
    (0x02B1, 'D9 5D 48', 'fstp        dword ptr [ebp+48h]', None),
    (0x02B4, 'D9 01', 'fld         dword ptr [ecx]', None),
    (0x02B6, 'D8 20', 'fsub        dword ptr [eax]', None),
    (0x02B8, 'D9 5D 4C', 'fstp        dword ptr [ebp+4Ch]', None),
    (0x02BB, 'D9 41 04', 'fld         dword ptr [ecx+4]', None),
    (0x02BE, 'D8 60 04', 'fsub        dword ptr [eax+4]', None),
    (0x02C1, 'D9 5D 50', 'fstp        dword ptr [ebp+50h]', None),
    (0x02C4, 'D9 41 08', 'fld         dword ptr [ecx+8]', None),
    (0x02C7, 'D8 60 08', 'fsub        dword ptr [eax+8]', None),
    (0x02CA, 'D9 5D 54', 'fstp        dword ptr [ebp+54h]', None),
    (0x02CD, 'D9 45 44', 'fld         dword ptr [ebp+44h]', None),
    (0x02D0, 'D8 4D 54', 'fmul        dword ptr [ebp+54h]', None),
    (0x02D3, 'D9 45 48', 'fld         dword ptr [ebp+48h]', None),
    (0x02D6, 'D8 4D 50', 'fmul        dword ptr [ebp+50h]', None),
    (0x02D9, 'DE E9', 'fsubp       st(1),st', None),
    (0x02DB, 'D9 5D 58', 'fstp        dword ptr [ebp+58h]', None),
    (0x02DE, 'D9 45 48', 'fld         dword ptr [ebp+48h]', None),
    (0x02E1, 'D8 4D 4C', 'fmul        dword ptr [ebp+4Ch]', None),
    (0x02E4, 'D9 45 40', 'fld         dword ptr [ebp+40h]', None),
    (0x02E7, 'D8 4D 54', 'fmul        dword ptr [ebp+54h]', None),
    (0x02EA, 'DE E9', 'fsubp       st(1),st', None),
    (0x02EC, 'D9 5D 5C', 'fstp        dword ptr [ebp+5Ch]', None),
    (0x02EF, 'D9 45 40', 'fld         dword ptr [ebp+40h]', None),
    (0x02F2, 'D8 4D 50', 'fmul        dword ptr [ebp+50h]', None),
    (0x02F5, 'D9 45 44', 'fld         dword ptr [ebp+44h]', None),
    (0x02F8, 'D8 4D 4C', 'fmul        dword ptr [ebp+4Ch]', None),
    (0x02FB, 'DE E9', 'fsubp       st(1),st', None),
    (0x02FD, 'D9 5D 60', 'fstp        dword ptr [ebp+60h]', None),
    (0x0300, 'D9 45 58', 'fld         dword ptr [ebp+58h]', None),
    (0x0303, 'D8 C8', 'fmul        st,st(0)', None),
    (0x0305, 'D9 45 5C', 'fld         dword ptr [ebp+5Ch]', None),
    (0x0308, 'D8 C8', 'fmul        st,st(0)', None),
    (0x030A, 'DE C1', 'faddp       st(1),st', None),
    (0x030C, 'D9 45 60', 'fld         dword ptr [ebp+60h]', None),
    (0x030F, 'D8 C8', 'fmul        st,st(0)', None),
    (0x0311, 'DE C1', 'faddp       st(1),st', None),
    (0x0313, 'D9 FA', 'fsqrt', None),
    (0x0315, 'D9 5D 64', 'fstp        dword ptr [ebp+64h]', None),
    (0x0318, 'C3', 'ret', None),
    (0x0319, '48 49 44 45', '; HIDE_FACES data +0', None),
)
# <<< HIDE_FACES


def emit_table(a, label, table):
    """Put a table of asm2py.py into the code: plain bytes, jumps inside it, calls and jumps out."""
    base = a.label(label)
    for off, hx, text, target in table:
        assert a.here == base + off, (label, hex(off))
        if text.startswith(":"):
            a.label(text[1:])
        elif text.startswith(";"):
            a.data(bytes.fromhex(hx), text[1:].strip())
        elif target is None:
            a.raw(hx, text)
        elif target[0] == "local":
            a.raw(hx, text % (base + target[1]))
        elif text == "call":
            a.call(target[1])
        else:
            a.jmp(target[1])


def build_payload(base, factors, pulls, known=None, version=None):
    """Assemble the new code. Returns (bytes, listing, labels).

    `factors` are the class factors of 200 cc and 250 cc, `pulls` their pull factors.
    The code refers to data that is emitted behind it. `known` holds the label
    addresses of a first pass, so the second pass can fill those references in.
    """
    a = Asm(base)
    known = known or {}

    def later(label):                    # address of a label that is only defined further down
        return known.get(label, base)

    # Absolute addresses without relocations: ebp = address of a label in this code.
    def pic_base(label):
        a.call(label)
        a.label(label)
        a.raw("5D", "pop         ebp")

    def ebp_disp(label, target):
        return (target - a.labels[label]) & 0xFFFFFFFF

    def lea_eax(label, target):
        disp = ebp_disp(label, target)
        a.raw("8D 85 " + _le(disp), "lea         eax,[ebp+%08Xh]" % disp)

    def call_import(label, slot):
        disp = ebp_disp(label, slot)
        a.raw("FF 95 " + _le(disp), "call        dword ptr [ebp+%08Xh]" % disp)

    # The tuning code is spread over several routines that call each other. They all take
    # their addresses relative to one label: `call tune_base` leaves it in ebp.
    a.label("tune_base")
    a.call("tune_T")
    a.label("tune_T")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")

    def tdisp(target):                   # displacement of an address from tune_T
        target = later(target) if isinstance(target, str) else target
        return (target - a.labels["tune_T"]) & 0xFFFFFFFF

    T_REG = {"eax": 0x85, "ecx": 0x8D, "edx": 0x95, "ebx": 0x9D, "esi": 0xB5, "edi": 0xBD}

    def t_mov(reg, target):              # mov reg,[ebp+disp]
        disp = tdisp(target)
        a.raw("8B %02X %s" % (T_REG[reg], _le(disp)), "mov         %s,dword ptr [ebp+%08Xh]" % (reg, disp))

    def t_lea(reg, target):              # lea reg,[ebp+disp]
        disp = tdisp(target)
        a.raw("8D %02X %s" % (T_REG[reg], _le(disp)), "lea         %s,[ebp+%08Xh]" % (reg, disp))

    def t_call_import(slot):
        disp = tdisp(slot)
        a.raw("FF 95 " + _le(disp), "call        dword ptr [ebp+%08Xh]" % disp)

    def t_mem(op, r, target, text):
        disp = tdisp(target)
        a.raw("%s %02X %s" % (op, 0x85 | r << 3, _le(disp)), text % ("[ebp+%08Xh]" % disp))

    def t_store(target, value):          # mov dword ptr [ebp+disp],imm32
        disp = tdisp(target)
        a.raw("C7 85 %s %s" % (_le(disp), _le(value)), "mov         dword ptr [ebp+%08Xh],%s" % (disp, _imm(value)))

    def upd_off_flag():                  # flags: equal = "Nach Updates suchen" is off; clobbers eax, ecx
        a.call(GP_GET)
        a.raw("81 B8 %s %s" % (_le(UPD_MARK), _le(UPD_OFF_MAGIC)),
              "cmp         dword ptr [eax+%08Xh],%s" % (UPD_MARK, _imm(UPD_OFF_MAGIC)))

    def get_text(text_push_hex, text_push_text):
        """GetText(temp string at [esp], id, line 0); the id is pushed by the given instruction.
        Needs 1Ch free bytes at [esp] for the temp string. Leaves eax = const char*."""
        a.raw("6A 00", "push        0")
        a.raw(text_push_hex, text_push_text)
        a.raw("8D 44 24 08", "lea         eax,[esp+8]")
        a.raw("50", "push        eax")
        a.call(TEXTMGR_GET)
        a.raw("8B C8", "mov         ecx,eax")
        a.call(GET_TEXT)
        a.raw("8B C8", "mov         ecx,eax")
        a.call(STR_CSTR)

    # -- record table slots ---------------------------------------------------
    # The game indexes its [3 classes][64 tracks] tables with (class << 6) + track.
    # Classes 3 to 5 would run past the end, so their rows are folded onto the
    # upper halves of stock rows, which are never used (there are only 8 tracks):
    # class 3 (0C0h) -> slots 160..191 (0A0h, tracks 32..63 of the 150 cc row),
    # class 4 (100h) -> slots  96..127 ( 60h, tracks 32..63 of the 100 cc row),
    # class 5 (140h) -> slots  32..63  ( 20h, tracks 32..63 of the 50 cc row).
    # All are 160h - (class << 6).
    # The highscore lists and the phantom headers (1.13, issue #7): eax = class -> eax = the row
    # of its list; keeps every
    # other register. Classes 0..4 as above; class 5 (a race of the tuning class) the list of the
    # built-in preset from Rakete on whose eight values equal its values, else its own row 20h;
    # classes 6.. (the highscore browser) the list of preset class - 1.
    a.label("hs_row")
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("jb", "hs_row_stock")
    a.raw("55", "push        ebp")
    a.raw("53", "push        ebx")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("57", "push        edi")
    a.call("tune_base")
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("jne", "hs_row_browser")
    t_mov("ebx", GP_POINTER)
    a.call("hs_match")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "hs_row_preset")
    a.raw("B8 20 00 00 00", "mov         eax,20h")    # other values: the class's own list
    a.jmp_short("hs_row_done")
    a.label("hs_row_browser")
    a.raw("48", "dec         eax")                    # browser class c: preset c - 1
    a.raw("83 F8 %02X" % HS_PRESETS[-1], "cmp         eax,%s" % _imm(HS_PRESETS[-1]))
    a.jcc_short("jbe", "hs_row_preset")
    a.raw("B8 20 00 00 00", "mov         eax,20h")    # HS_OTHER (and above): the class's own list
    a.jmp_short("hs_row_done")
    a.label("hs_row_preset")
    disp = (tdisp("hs_bases") - HS_PRESETS[0]) & 0xFFFFFFFF
    a.raw("0F B6 84 05 " + _le(disp), "movzx       eax,byte ptr [ebp+eax+%08Xh]" % disp)
    a.label("hs_row_done")
    a.raw("5F", "pop         edi")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("5B", "pop         ebx")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")
    a.label("hs_row_stock")
    a.raw("C1 E0 06", "shl         eax,6")
    a.raw("3D C0 00 00 00", "cmp         eax,0C0h")
    a.jcc_short("jb", "hs_row_stock_ok")
    a.raw("F7 D8", "neg         eax")
    a.raw("05 60 01 00 00", "add         eax,160h")
    a.label("hs_row_stock_ok")
    a.raw("C3", "ret")

    # Which built-in preset from Rakete on do the eight values equal? ebx = GameParameters,
    # ebp = tune_T. Returns eax = its number, or 0. Clobbers ecx, edx, edi.
    a.label("hs_match")
    a.raw("B8 " + _le(HS_PRESETS[0]), "mov         eax,%s" % _imm(HS_PRESETS[0]))
    a.label("hs_match_next")
    a.call("tune_preset_ptr")                     # a built-in preset: edi
    a.call("tune_equal")
    a.jcc_short("je", "hs_match_done")
    a.raw("40", "inc         eax")
    a.raw("83 F8 %02X" % (HS_PRESETS[-1] + 1), "cmp         eax,%s" % _imm(HS_PRESETS[-1] + 1))
    a.jcc_short("jb", "hs_match_next")
    a.raw("33 C0", "xor         eax,eax")
    a.label("hs_match_done")
    a.raw("C3", "ret")

    # The phantoms per preset (1.13, issue #7) follow the highscore lists: eax = class ->
    # eax = the preset whose phantoms a race of this class uses (a race of the tuning class
    # with the values of a preset from Rakete on), or 0. Keeps every other register.
    a.label("ph_preset")
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("jne", "ph_preset_none")
    a.raw("55", "push        ebp")
    a.raw("53", "push        ebx")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("57", "push        edi")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.call("hs_match")
    a.raw("5F", "pop         edi")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("5B", "pop         ebx")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")
    a.label("ph_preset_none")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("C3", "ret")

    # The phantom file of a class's races, for a format call (..., format, argument, track):
    # eax = class -> ecx = the format, eax = its argument ("phantom-<class + 1>-<track>", or
    # "phantom-6-<preset>-<track>" for a preset of ph_preset). Keeps every other register.
    a.label("ph_fmt")
    a.raw("50", "push        eax")
    a.call("ph_preset")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ph_fmt_class")
    a.raw("C1 E0 04", "shl         eax,4")
    disp = (tdisp("ph_slugs") - HS_PRESETS[0] * PH_SLUG_LEN) & 0xFFFFFFFF
    a.raw("8D 84 05 " + _le(disp), "lea         eax,[ebp+eax+%08Xh]" % disp)
    t_lea("ecx", "ph_preset_fmt")
    a.raw("5D", "pop         ebp")
    a.raw("83 C4 04", "add         esp,4")
    a.raw("C3", "ret")
    a.label("ph_fmt_class")
    t_lea("ecx", STR_PHANTOM_FMT)
    a.raw("5D", "pop         ebp")
    a.raw("58", "pop         eax")
    a.raw("40", "inc         eax")
    a.raw("C3", "ret")

    XCHG = {"ecx": "91", "edx": "92", "edi": "97"}

    def hs_thunk(name, reg, tail_hex, tail_text):    # in place of "shl reg,6" + the next instruction
        a.label(name)
        if reg != "eax":
            a.raw(XCHG[reg], "xchg        eax,%s" % reg)
        a.call("hs_row")
        if reg != "eax":
            a.raw(XCHG[reg], "xchg        eax,%s" % reg)
        a.raw(tail_hex, tail_text)
        a.raw("C3", "ret")

    hs_thunk("hs_edx_esi", "edx", "03 D6", "add         edx,esi")
    hs_thunk("hs_ecx_into_edx", "ecx", "03 D1", "add         edx,ecx")
    hs_thunk("hs_ecx_edx", "ecx", "03 CA", "add         ecx,edx")
    hs_thunk("hs_edx_ecx", "edx", "03 D1", "add         edx,ecx")
    hs_thunk("hs_edx_eax_to_edi", "edx", "8D 3C 02", "lea         edi,[edx+eax]")
    hs_thunk("hs_edx_eax", "edx", "03 D0", "add         edx,eax")
    hs_thunk("hs_eax_ecx", "eax", "03 C1", "add         eax,ecx")
    hs_thunk("hs_edi_ebp", "edi", "03 FD", "add         edi,ebp")      # the phantom headers

    # The version of the patch in each new highscore (see HSV_LISTS).
    ver = re.match(r"(\d+)\.(\d+)(?:-pre(\d+))?$", version or patch_version())
    hsv = [int(x or 0) for x in ver.groups()]
    assert all(0 <= x < 256 for x in hsv) and hsv[0] > 0
    HSV = hsv[0] << 8 | hsv[1] << 16 | hsv[2] << 24
    a.label("hsv_tt_store")                       # in place of the time trial insert's character
    a.raw("81 CA " + _le(HSV), "or          edx,%s" % _imm(HSV))
    a.raw("89 94 B7 A0 00 00 00", "mov         dword ptr [edi+esi*4+000000A0h],edx")
    a.raw("C3", "ret")
    a.label("hsv_ch_store")                       # ... and the championship insert's
    a.raw("8B 44 BB 58", "mov         eax,dword ptr [ebx+edi*4+58h]")
    a.raw("0D " + _le(HSV), "or          eax,%s" % _imm(HSV))
    a.raw("89 44 B5 78", "mov         dword ptr [ebp+esi*4+78h],eax")
    a.raw("C3", "ret")
    # the game's reads of a highscore's character: byte 0 only
    a.label("hsv_char_browser")                   # 0x41C99D, best lap of the browser
    a.raw("0F B6 84 8A D4 02 00 00", "movzx       eax,byte ptr [edx+ecx*4+000002D4h]")
    a.raw("C3", "ret")
    a.label("hsv_char_rows")                      # 0x4209A5, the rows (browser, result list)
    a.raw("0F B6 8C B8 D4 02 00 00", "movzx       ecx,byte ptr [eax+edi*4+000002D4h]")
    a.raw("C3", "ret")
    a.label("hsv_char_result")                    # 0x423D36, best lap of the result list
    a.raw("0F B6 94 8D D4 02 00 00", "movzx       edx,byte ptr [ebp+ecx*4+000002D4h]")
    a.raw("C3", "ret")
    a.label("hsv_char_champ")                     # 0x420F4D, the championship rows
    a.raw("0F B6 57 64", "movzx       edx,byte ptr [edi+64h]")
    a.raw("8B 4C 24 18", "mov         ecx,dword ptr [esp+18h]")             # displaced (+4)
    a.raw("C3", "ret")

    # Is a highscore entry old (set before the version its list names in HSV_LISTS)? eax = the
    # list id, edx = the character's dword, ebp = tune_T -> eax = 1 old, 0 not (or not a list
    # of HSV_LISTS). Keeps every other register.
    a.label("hsv_old")
    a.raw("83 F8 %02X" % HS_OTHER, "cmp         eax,%s" % _imm(HS_OTHER))
    a.jcc_short("ja", "hsv_old_no0")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("8B 8C 85 %s" % _le(tdisp("hsv_since")), "mov         ecx,dword ptr [ebp+eax*4+%08Xh]" % tdisp("hsv_since"))
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "hsv_old_no")
    a.raw("8B C2", "mov         eax,edx")             # the key: major << 16 | minor << 8 | pre (FFh: release)
    a.raw("C1 E8 08", "shr         eax,8")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("C1 EA 10", "shr         edx,10h")          # pre
    a.jcc_short("jne", "hsv_old_pre")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "hsv_old_key")                  # set before 1.13: key 0
    a.raw("B2 FF", "mov         dl,0FFh")
    a.label("hsv_old_pre")
    a.raw("8A F4", "mov         dh,ah")                # minor
    a.raw("0F B6 C0", "movzx       eax,al")            # major
    a.raw("C1 E0 10", "shl         eax,10h")
    a.raw("0B C2", "or          eax,edx")
    a.label("hsv_old_key")
    a.raw("3B C1", "cmp         eax,ecx")
    a.jcc_short("jae", "hsv_old_no")
    a.raw("B8 01 00 00 00", "mov         eax,1")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")
    a.label("hsv_old_no")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.label("hsv_old_no0")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("C3", "ret")

    # The time trial list id of the rows' class: eax = the class -> eax = the list id (class 5:
    # a race of the tuning class, its preset's list or HS_OTHER). Keeps every other register.
    a.label("hsv_tt_list")
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("jne", "hsv_tt_list_ret")
    a.call("ph_preset")
    a.raw("40", "inc         eax")
    a.raw("83 F8 01", "cmp         eax,1")
    a.jcc_short("jne", "hsv_tt_list_ret")
    a.raw("B8 " + _le(HS_OTHER), "mov         eax,%s" % _imm(HS_OTHER))
    a.label("hsv_tt_list_ret")
    a.raw("C3", "ret")

    # A row's name (in place of std::string(const char*): ecx = the string, [esp+4] = the name):
    # with the version when the entry is old (hsv_old) and has one. Time trial (0x4208F1, fn
    # 0x4207D0): the class at the caller's [esp+174h], the rank at [esp+14h]; championships
    # (0x420E68, fn 0x420D90): the class at [esp+0B8h], the character's dword at [edi+64h].
    a.label("hsv_tt_name")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 84 24 80 01 00 00", "mov         eax,dword ptr [esp+00000180h]")   # the class
    a.call("hsv_tt_list")
    a.raw("8B 54 24 08", "mov         edx,dword ptr [esp+8]")              # the name: entry + 50h + 16 * rank
    a.raw("50", "push        eax")
    a.raw("6B 44 24 24 F4", "imul        eax,dword ptr [esp+24h],0FFFFFFF4h")
    a.raw("8B 54 02 50", "mov         edx,dword ptr [edx+eax+50h]")        # entry + 0A0h + 4 * rank
    a.raw("58", "pop         eax")
    a.call("hsv_old")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "hsv_name_plain")
    a.raw("8B 54 24 08", "mov         edx,dword ptr [esp+8]")
    a.raw("6B 44 24 20 F4", "imul        eax,dword ptr [esp+20h],0FFFFFFF4h")
    a.raw("8B 44 02 50", "mov         eax,dword ptr [edx+eax+50h]")
    a.jmp_short("hsv_name_fmt")
    a.label("hsv_ch_name")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 84 24 C4 00 00 00", "mov         eax,dword ptr [esp+000000C4h]")   # the class
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("ja", "hsv_name_plain")
    a.raw("8B 57 64", "mov         edx,dword ptr [edi+64h]")
    a.call("hsv_old")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "hsv_name_plain")
    a.raw("8B 54 24 08", "mov         edx,dword ptr [esp+8]")
    a.raw("8B 47 64", "mov         eax,dword ptr [edi+64h]")
    a.label("hsv_name_fmt")                       # eax = the character's dword, edx = the name
    a.raw("C1 E8 08", "shr         eax,8")
    a.jcc_short("je", "hsv_name_plain")            # set before 1.13
    a.raw("51", "push        ecx")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("C1 E8 10", "shr         eax,10h")
    a.raw("50", "push        eax")                 # pre
    a.raw("0F B6 C5", "movzx       eax,ch")
    a.raw("50", "push        eax")                 # minor
    a.raw("0F B6 C1", "movzx       eax,cl")
    a.raw("50", "push        eax")                 # major
    a.raw("52", "push        edx")
    t_lea("eax", "hsv_fmt_rel")
    a.raw("F7 C1 00 00 FF 00", "test        ecx,0FF0000h")
    a.jcc_short("je", "hsv_name_rel")
    t_lea("eax", "hsv_fmt_pre")
    a.label("hsv_name_rel")
    a.raw("50", "push        eax")
    t_lea("eax", HSV_BUF)
    a.raw("50", "push        eax")
    t_call_import(IMP_WSPRINTF)
    a.raw("83 C4 18", "add         esp,18h")
    t_lea("eax", HSV_BUF)
    a.raw("89 44 24 0C", "mov         dword ptr [esp+0Ch],eax")         # the name argument
    a.raw("59", "pop         ecx")
    a.label("hsv_name_plain")
    a.raw("5D", "pop         ebp")
    a.jmp(0x00494E70)

    # A string of a row in grey (HSV_GREY): ecx = the std::string (+4 its text or, from a
    # capacity [+18h] of 10h, a pointer to it), ebp = tune_T. Keeps ebx, esi, edi, ebp.
    a.label("hsv_grey")
    a.raw("56", "push        esi")
    a.raw("8B F1", "mov         esi,ecx")
    a.raw("8D 46 04", "lea         eax,[esi+4]")
    a.raw("83 7E 18 10", "cmp         dword ptr [esi+18h],10h")
    a.jcc_short("jb", "hsv_grey_text")
    a.raw("8B 00", "mov         eax,dword ptr [eax]")
    a.label("hsv_grey_text")
    a.raw("50", "push        eax")
    t_lea("eax", "hsv_fmt_grey")
    a.raw("50", "push        eax")
    t_lea("eax", HSV_BUF)
    a.raw("50", "push        eax")
    t_call_import(IMP_WSPRINTF)
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("83 7E 18 10", "cmp         dword ptr [esi+18h],10h")      # the string's own memory
    a.jcc_short("jb", "hsv_grey_set")
    a.raw("FF 76 04", "push        dword ptr [esi+4]")
    a.call(0x005787DA)                              # operator delete
    a.raw("83 C4 04", "add         esp,4")
    a.label("hsv_grey_set")
    t_lea("eax", HSV_BUF)
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(0x00494E70)                              # std::string(const char*) anew
    a.raw("5E", "pop         esi")
    a.raw("C3", "ret")

    # A finished row in grey when its entry is old (hsv_old). Time trial (0x420A11, fn 0x4207D0,
    # in place of `mov ecx,[esp+14h]; cmp byte ptr [ecx+edi+198h],bl`): esi = the row (strings
    # +0 rank, +1Ch name, +38h time, +54h character), the caller's [esp+14h] the rank, [esp+18h]
    # GameParameters, [esp+28h] the list (class * 64 + track), [esp+174h] the class.
    a.label("hsv_tt_grey")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 44 24 20", "mov         eax,dword ptr [esp+20h]")        # GameParameters
    a.raw("8B 54 24 30", "mov         edx,dword ptr [esp+30h]")        # the list
    a.raw("6B D2 2D", "imul        edx,edx,2Dh")
    a.raw("03 54 24 1C", "add         edx,dword ptr [esp+1Ch]")        # the rank
    a.raw("8B 94 90 D4 02 00 00", "mov         edx,dword ptr [eax+edx*4+000002D4h]")   # the character's dword
    a.raw("8B 84 24 7C 01 00 00", "mov         eax,dword ptr [esp+0000017Ch]")   # the class
    a.call("hsv_tt_list")
    a.call("hsv_old")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "hsv_tt_grey_done")
    for off in (0, 0x1C, 0x38, 0x54):
        if off:
            a.raw("8D 4E %02X" % off, "lea         ecx,[esi+%02Xh]" % off)
        else:
            a.raw("8B CE", "mov         ecx,esi")
        a.call("hsv_grey")
    a.label("hsv_tt_grey_done")
    a.raw("5D", "pop         ebp")
    a.raw("8B 4C 24 18", "mov         ecx,dword ptr [esp+18h]")        # displaced (+4)
    a.raw("38 9C 39 98 01 00 00", "cmp         byte ptr [ecx+edi+00000198h],bl")
    a.raw("C3", "ret")
    # Championships (0x420FAA, fn 0x420D90, in place of `mov eax,[esp+10h]; mov ecx,[esp+18h]`):
    # esi = the row + 38h (strings -38h rank, -1Ch name, 0 time, +1Ch points, +38h character),
    # edi + 64h the character's dword, the caller's [esp+0B8h] the class.
    a.label("hsv_ch_grey")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 84 24 C0 00 00 00", "mov         eax,dword ptr [esp+000000C0h]")   # the class
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("ja", "hsv_ch_grey_done")
    a.raw("8B 57 64", "mov         edx,dword ptr [edi+64h]")
    a.call("hsv_old")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "hsv_ch_grey_done")
    for off in (-0x38, -0x1C, 0, 0x1C, 0x38):
        if off:
            a.raw("8D 4E %02X" % (off & 0xFF), "lea         ecx,[esi%s%02Xh]" % ("-" if off < 0 else "+", abs(off)))
        else:
            a.raw("8B CE", "mov         ecx,esi")
        a.call("hsv_grey")
    a.label("hsv_ch_grey_done")
    a.raw("5D", "pop         ebp")
    a.raw("8B 44 24 14", "mov         eax,dword ptr [esp+14h]")        # displaced (+4)
    a.raw("8B 4C 24 1C", "mov         ecx,dword ptr [esp+1Ch]")
    a.raw("C3", "ret")

    # The highscore browser's class row (1.13): left / right step through HS_ORDER (the time
    # trial lists) or CH_ORDER (the championship lists); while the tuning class is locked, only
    # through the first HS_ORDER_LOCKED of them. esi = menu (class at +1ACh), edx = the step
    # (+1, -1, or 0: a class the row may not show becomes the first one), edi = the order,
    # ecx = its length, ebx = the length while locked, ebp = tune_T. Keeps all registers.
    a.label("hsb_step")
    a.raw("60", "pushad")
    t_mov("eax", GP_POINTER)
    a.raw("51", "push        ecx")
    a.call("unlock_level")
    a.raw("83 F9 05", "cmp         ecx,5")
    a.raw("59", "pop         ecx")
    a.jcc_short("jae", "hsb_step_find")
    a.raw("8B CB", "mov         ecx,ebx")
    a.label("hsb_step_find")
    a.raw("8B 86 AC 01 00 00", "mov         eax,dword ptr [esi+000001ACh]")
    a.raw("33 DB", "xor         ebx,ebx")
    a.label("hsb_step_scan")
    a.raw("0F B6 14 3B", "movzx       edx,byte ptr [ebx+edi]")
    a.raw("3B D0", "cmp         edx,eax")
    a.jcc_short("je", "hsb_step_found")
    a.raw("43", "inc         ebx")
    a.raw("3B D9", "cmp         ebx,ecx")
    a.jcc_short("jb", "hsb_step_scan")
    a.raw("33 DB", "xor         ebx,ebx")              # not shown: the first one
    a.jmp_short("hsb_step_set")
    a.label("hsb_step_found")
    a.raw("03 5C 24 14", "add         ebx,dword ptr [esp+14h]")    # the step (edx of pushad)
    a.jcc_short("jns", "hsb_step_low")
    a.raw("03 D9", "add         ebx,ecx")
    a.label("hsb_step_low")
    a.raw("3B D9", "cmp         ebx,ecx")
    a.jcc_short("jb", "hsb_step_set")
    a.raw("2B D9", "sub         ebx,ecx")
    a.label("hsb_step_set")
    a.raw("0F B6 04 3B", "movzx       eax,byte ptr [ebx+edi]")
    a.raw("89 86 AC 01 00 00", "mov         dword ptr [esi+000001ACh],eax")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    def hsb_args(step, champ):             # ebp = tune_T; the arguments of hsb_step
        a.raw("BA " + _le(step & 0xFFFFFFFF), "mov         edx,%s" % _imm(step & 0xFFFFFFFF))
        t_lea("edi", "ch_order" if champ else "hs_order")
        n, locked = (len(CH_ORDER), len(CH_ORDER) - 1) if champ else (len(HS_ORDER), HS_ORDER_LOCKED)
        a.raw("B9 " + _le(n), "mov         ecx,%s" % _imm(n))
        a.raw("BB " + _le(locked), "mov         ebx,%s" % _imm(locked))

    # in place of the game's "class + 1 (or + 2) mod 3" of the two browsers: jumps back to `back`
    # (the next instruction), after `tail` (instructions the patch site covered)
    def hsb_entry(name, step, champ, back, tail=()):
        a.label(name)
        a.raw("60", "pushad")
        a.call("tune_base")
        hsb_args(step, champ)
        a.call("hsb_step")
        a.raw("61", "popad")
        for hx, text in tail:
            a.raw(hx, text)
        a.jmp(back)

    hsb_entry("hsb_tt_click_next", 1, False, 0x0041ED55)
    hsb_entry("hsb_tt_click_prev", -1, False, 0x0041ED55)
    hsb_entry("hsb_tt_left", -1, False, 0x0041EF04)
    hsb_entry("hsb_tt_right", 1, False, 0x0041EF7D)
    hsb_entry("hsb_ch_click_next", 1, True, 0x0041F16E)
    hsb_entry("hsb_ch_click_prev", -1, True, 0x0041F16E)
    hsb_entry("hsb_ch_left", -1, True, 0x0041F227)
    hsb_entry("hsb_ch_right", 1, True, 0x0041F2A4,
              (("6A 1A", "push        1Ah"), ("8B CE", "mov         ecx,esi")))

    # The browsers' title row: a class the row may not show (the tuning class while locked, for
    # example after "Alles freigeschaltet" was switched off) becomes 50 cc; then the text id of
    # the class's name. esi = menu. Time trial: eax = the id (classes 6.. the presets' lists);
    # championships: ecx = the id. Keep every other register.
    a.label("hsb_tt_title")
    a.raw("83 BE AC 01 00 00 05", "cmp         dword ptr [esi+000001ACh],5")
    a.jcc_short("jne", "hsb_tt_title_class")
    a.raw("C7 86 AC 01 00 00 " + _le(HS_OTHER), "mov         dword ptr [esi+000001ACh],%s" % _imm(HS_OTHER))   # from the championship lists
    a.label("hsb_tt_title_class")
    a.raw("55", "push        ebp")
    a.raw("60", "pushad")
    a.call("tune_base")
    hsb_args(0, False)
    a.call("hsb_step")
    a.raw("61", "popad")
    a.raw("5D", "pop         ebp")
    a.raw("8B 86 AC 01 00 00", "mov         eax,dword ptr [esi+000001ACh]")
    a.raw("83 F8 %02X" % HS_OTHER, "cmp         eax,%s" % _imm(HS_OTHER))
    a.jcc_short("je", "hsb_tt_title_other")
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("ja", "hsb_tt_title_preset")
    a.raw("05 4C 01 00 00", "add         eax,14Ch")         # the game's: 332 + class
    a.raw("C3", "ret")
    a.label("hsb_tt_title_other")
    a.raw("B8 " + _le(TXT_HS_TUNE_OTHER), "mov         eax,%s" % _imm(TXT_HS_TUNE_OTHER))
    a.raw("C3", "ret")
    a.label("hsb_tt_title_preset")
    a.raw("05 " + _le(TXT_HS_PRESET0 - 6), "add         eax,%s" % _imm(TXT_HS_PRESET0 - 6))
    a.raw("C3", "ret")

    a.label("hsb_ch_title")
    a.raw("83 BE AC 01 00 00 %02X" % HS_OTHER, "cmp         dword ptr [esi+000001ACh],%s" % _imm(HS_OTHER))
    a.jcc_short("jne", "hsb_ch_title_class")
    a.raw("C7 86 AC 01 00 00 05 00 00 00", "mov         dword ptr [esi+000001ACh],5")   # from the time trial lists
    a.label("hsb_ch_title_class")
    a.raw("55", "push        ebp")
    a.raw("60", "pushad")
    a.call("tune_base")
    hsb_args(0, True)
    a.call("hsb_step")
    a.raw("61", "popad")
    a.raw("5D", "pop         ebp")
    a.raw("8B 8E AC 01 00 00", "mov         ecx,dword ptr [esi+000001ACh]")
    a.raw("81 C1 4C 01 00 00", "add         ecx,14Ch")
    a.raw("C3", "ret")

    # The highscore music (see HS_MUSIC): the result pages start it, and "Rennen wiederholen"
    # (fn 0x421970, return value 3) brings the track's music back while it still plays.
    a.label("hs_music_on")
    a.call(MUSIC_HIGHSCORE)
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov("eax", MUSIC_CUR)
    t_mem("89", 0, HS_MUSIC, "mov         dword ptr %s,eax")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")

    a.label("hs_retry")
    a.raw("C7 44 24 0C 03 00 00 00", "mov         dword ptr [esp+0Ch],3")    # the game's: "restart"
    a.raw("60", "pushad")
    a.call("tune_base")
    t_mov("eax", MUSIC_CUR)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "hs_retry_done")
    t_mem("3B", 0, HS_MUSIC, "cmp         eax,dword ptr %s")
    a.jcc_near("jne", "hs_retry_done")                     # not the highscore music
    t_store(HS_MUSIC, 0)
    a.raw("50", "push        eax")                         # as fn 0x420780: stop it
    a.call(SOUNDMGR_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(MUSIC_STOP)
    t_store(MUSIC_CUR, 0)
    t_lea("eax", STR_TRACK_MUSIC)                          # as the race setup: the track's music
    a.raw("50", "push        eax")
    a.call(SOUNDMGR_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(MUSIC_LOAD)
    t_mem("89", 0, MUSIC_CUR, "mov         dword ptr %s,eax")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "hs_retry_done")
    a.raw("8B 10", "mov         edx,dword ptr [eax]")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("FF 52 0C", "call        dword ptr [edx+0Ch]")  # play
    a.label("hs_retry_done")
    a.raw("61", "popad")
    a.jmp(0x00421A15)                                       # the game's "jmp 004223D2"

    # Championship tables are [3 classes][20 championships], index class*20 + id.
    # Class 3 (60..) is folded onto 50..59 (ids 10..19 of the 150 cc row, unused),
    # class 4 (80..) onto 30..39 (100 cc row), class 5 (100..) onto 10..19 (50 cc row).
    def champ_fold(name, cmp60, sub10, cmp70, sub40, cmp50, reg):
        a.raw(cmp60, "cmp         %s,3Ch" % reg)
        a.jcc_short("jb", name + "_ok")
        a.raw(sub10, "sub         %s,0Ah" % reg)       # 60.. -> 50.. (class 3); 80.. -> 70..; 100.. -> 90..
        a.raw(cmp70, "cmp         %s,46h" % reg)
        a.jcc_short("jb", name + "_ok")
        a.raw(sub40, "sub         %s,28h" % reg)       # 70.. -> 30.. (class 4); 90.. -> 50..
        a.raw(cmp50, "cmp         %s,32h" % reg)
        a.jcc_short("jb", name + "_ok")
        a.raw(sub40, "sub         %s,28h" % reg)       # 50.. -> 10.. (class 5)
        a.label(name + "_ok")

    FOLD_ECX = ("83 F9 3C", "83 E9 0A", "83 F9 46", "83 E9 28", "83 F9 32", "ecx")
    FOLD_EDX = ("83 FA 3C", "83 EA 0A", "83 FA 46", "83 EA 28", "83 FA 32", "edx")

    a.label("champ_index_ecx")
    a.raw("8D 04 80", "lea         eax,[eax+eax*4]")
    a.raw("8D 0C 81", "lea         ecx,[ecx+eax*4]")
    champ_fold("champ_index_ecx", *FOLD_ECX)
    a.raw("C3", "ret")

    a.label("champ_offset_ecx")
    champ_fold("champ_offset_ecx", *FOLD_ECX)
    a.raw("69 C9 8C 00 00 00", "imul        ecx,ecx,8Ch")
    a.raw("C3", "ret")

    a.label("champ_offset_edx")
    champ_fold("champ_offset_edx", *FOLD_EDX)
    a.raw("69 D2 8C 00 00 00", "imul        edx,edx,8Ch")
    a.raw("C3", "ret")

    # -- computer karts: per-level AI tables only exist for 3 classes ----------
    # (reached through the retargeted `call LevelSettings::Instance`; edi = class)
    a.label("ai_class_clamp")
    a.raw("83 FF 02", "cmp         edi,2")
    a.jcc_short("jbe", "ai_class_clamp_ok")
    a.raw("BF 02 00 00 00", "mov         edi,2")
    a.label("ai_class_clamp_ok")
    a.jmp(LS_GET)

    # The computer karts' "Tempo" for this race, in percent: the value of the page "Gegner", or
    # for "Standard" (and for a save without the marker) the class's own. Returns eax, keeps
    # every other register.
    a.label("opp_tempo")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov("eax", GP_POINTER)
    a.raw("51", "push        ecx")
    a.raw("8B 88 " + _le(OPP_VALUE), "mov         ecx,dword ptr [eax+%08Xh]" % OPP_VALUE)
    a.raw("81 B8 %s %s" % (_le(STD_MARK), _le(STD_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (STD_MARK, _imm(STD_MAGIC)))
    a.jcc_short("jne", "opp_tempo_class")
    a.raw("83 F9 %02X" % (OPP_STANDARD & 0xFF), "cmp         ecx,%s" % _imm(OPP_STANDARD))
    a.jcc_short("jne", "opp_tempo_done")
    a.label("opp_tempo_class")
    a.raw("8B 48 10", "mov         ecx,dword ptr [eax+10h]")                 # class
    a.raw("83 F9 05", "cmp         ecx,5")
    a.jcc_short("jbe", "opp_tempo_table")
    a.raw("33 C9", "xor         ecx,ecx")
    a.jmp_short("opp_tempo_done")
    a.label("opp_tempo_table")
    disp = tdisp("opp_class_tempo")
    a.raw("0F BE 8C 0D " + _le(disp), "movsx       ecx,byte ptr [ebp+ecx+%08Xh]" % disp)
    a.label("opp_tempo_done")
    a.raw("8B C1", "mov         eax,ecx")
    a.raw("59", "pop         ecx")
    a.raw("5D", "pop         ebp")
    a.raw("C3", "ret")

    # In place of the computer kart's "throttle factor * strength of this kart" (st0 = factor,
    # the strength is [eax+edx*4+54h]; the next instruction loads eax): the throttle t becomes
    # t + (1 - t) * g, below 0 t + t * g, g = "Tempo" in hundredths (see AI_CATCHUP). Keeps ecx, edx.
    a.label("ai_throttle")
    a.raw("D8 4C 90 54", "fmul        dword ptr [eax+edx*4+54h]")      # displaced
    a.call("opp_tempo")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ai_throttle_done")                                    # 0 %: as the game has it
    a.raw("6A 64", "push        64h")
    a.raw("50", "push        eax")
    a.jcc_short("jl", "ai_throttle_slower")                                  # (the pushes keep the flags)
    a.raw("D9 E8", "fld1")
    a.raw("D8 E1", "fsub        st,st(1)")                                   # 1 - t
    a.jmp_short("ai_throttle_mul")
    a.label("ai_throttle_slower")                 # below 0: t + t * g
    a.raw("D9 C0", "fld         st(0)")
    a.label("ai_throttle_mul")
    a.raw("DA 0C 24", "fimul       dword ptr [esp]")
    a.raw("DA 74 24 04", "fidiv       dword ptr [esp+4]")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("83 C4 08", "add         esp,8")
    a.label("ai_throttle_done")
    a.raw("8B 46 10", "mov         eax,dword ptr [esi+10h]")                 # displaced
    a.raw("C3", "ret")

    # The computer karts' throttle sense (1.13, user 2026-12-05: "know how much gas they can use
    # without landing upside down"). In place of the steering's "fld [esp+20h]; fdiv [esi+0BCh]"
    # at 0x43AB69, where the stock code has written the throttle ([esi+14h]; full throttle below
    # 10 units/s). For a computer kart (byte car+308h clear) the throttle is cut to a cap:
    # 0 while the front wheels are off and the nose is up (p above THR_PMIN): in the air (THR_AIR)
    # or on the rear wheels (THR_WHEELIE); else 1, times a speed part T0 + (1 - T0) * v / VF (capped at 1),
    # times a pitch part clamp((PZ - p) / PW, 0, 1), p = the forward axis' y minus the road's
    # slope (velocity y / v, above 3 units/s, with a wheel down; in the air p is against the
    # horizon, as a falling kart's velocity points down). And a kart on its back for THR_TU seconds goes back to
    # the road. Keeps every register.
    a.label("ai_thr")
    a.raw("60", "pushad")
    a.call("tune_base")
    a.raw("83 BD %s 00" % _le(tdisp("thr_on")), "cmp         dword ptr [ebp+%08Xh],0" % tdisp("thr_on"))
    a.jcc_near("je", "ai_thr_done")
    a.raw("8B 4E 10", "mov         ecx,dword ptr [esi+10h]")                 # the car
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_near("je", "ai_thr_done")
    a.raw("80 B9 08 03 00 00 00", "cmp         byte ptr [ecx+00000308h],0")   # a human drives it
    a.jcc_near("jne", "ai_thr_done")
    a.raw("8B 51 44", "mov         edx,dword ptr [ecx+44h]")                 # the vehicle
    a.raw("85 D2", "test        edx,edx")
    a.jcc_near("je", "ai_thr_done")
    a.raw("8B 7A 30", "mov         edi,dword ptr [edx+30h]")                 # its frame
    a.raw("85 FF", "test        edi,edi")
    a.jcc_near("je", "ai_thr_done")
    # On its back (up axis y below THR_UY) for THR_TU seconds: back to the road (the watch's way)
    a.raw("83 BD %s 00" % _le(tdisp("thr_flip")), "cmp         dword ptr [ebp+%08Xh],0" % tdisp("thr_flip"))
    a.jcc_short("je", "ai_thr_upright")
    t_mem("D9", 0, "thr_uy", "fld         dword ptr %s")
    a.raw("D9 47 24", "fld         dword ptr [edi+24h]")
    a.raw("DF F1", "fcomip      st,st(1)")
    a.raw("DD D8", "fstp        st(0)")
    a.jcc_short("jb", "ai_thr_back")
    a.label("ai_thr_upright")
    a.raw("C7 86 C8 00 00 00 00 00 00 00", "mov         dword ptr [esi+000000C8h],0")
    a.jmp_short("ai_thr_contacts")
    a.label("ai_thr_back")
    a.raw("D9 86 C8 00 00 00", "fld         dword ptr [esi+000000C8h]")
    a.raw("D8 84 24 B0 00 00 00", "fadd        dword ptr [esp+000000B0h]")    # the frame time (8Ch + 4 + 20h)
    a.raw("D9 96 C8 00 00 00", "fst         dword ptr [esi+000000C8h]")
    t_mem("D9", 0, "thr_tu", "fld         dword ptr %s")
    a.raw("DF F1", "fcomip      st,st(1)")
    a.raw("DD D8", "fstp        st(0)")
    a.jcc_short("jae", "ai_thr_contacts")                                     # not yet THR_TU seconds
    a.raw("8B 81 9C 02 00 00", "mov         eax,dword ptr [ecx+0000029Ch]")   # the game holds the car: wait
    for st in (10, 15, 20, 24):
        a.raw("83 F8 %02X" % st, "cmp         eax,%s" % _imm(st))
        a.jcc_short("je", "ai_thr_contacts")
    a.raw("8B 41 5C", "mov         eax,dword ptr [ecx+5Ch]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ai_thr_contacts")
    a.raw("C6 81 4C 02 00 00 01", "mov         byte ptr [ecx+0000024Ch],1")   # to the road, not a respawn box's place
    a.raw("C6 40 08 01", "mov         byte ptr [eax+8],1")
    a.raw("C7 86 C8 00 00 00 00 00 00 00", "mov         dword ptr [esi+000000C8h],0")
    a.label("ai_thr_contacts")
    a.raw("8B 42 4C", "mov         eax,dword ptr [edx+4Ch]")                 # front wheels' contacts
    a.raw("0B 82 D0 00 00 00", "or          eax,dword ptr [edx+000000D0h]")
    a.raw("8B 9A 54 01 00 00", "mov         ebx,dword ptr [edx+00000154h]")   # rear wheels'
    a.raw("0B 9A D8 01 00 00", "or          ebx,dword ptr [edx+000001D8h]")
    a.raw("83 EC 08", "sub         esp,8")                                    # [esp] v, [esp+4] p
    a.raw("D9 81 B4 02 00 00", "fld         dword ptr [ecx+000002B4h]")      # v = |velocity|
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("D9 81 B8 02 00 00", "fld         dword ptr [ecx+000002B8h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 81 BC 02 00 00", "fld         dword ptr [ecx+000002BCh]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")
    a.raw("D9 1C 24", "fstp        dword ptr [esp]")
    a.raw("D9 47 14", "fld         dword ptr [edi+14h]")                      # p: forward axis y ...
    a.raw("8B D0", "mov         edx,eax")
    a.raw("0B D3", "or          edx,ebx")
    a.jcc_short("je", "ai_thr_pitch")                                         # (in the air: against the horizon)
    a.raw("D9 04 24", "fld         dword ptr [esp]")
    t_mem("D9", 0, "thr_vslope", "fld         dword ptr %s")
    a.raw("DF F1", "fcomip      st,st(1)")
    a.jcc_short("jae", "ai_thr_flat")                                         # slow: no slope
    a.raw("D9 81 B8 02 00 00", "fld         dword ptr [ecx+000002B8h]")
    a.raw("DE F1", "fdivrp      st(1),st")                                    # ... minus velocity y / v
    a.raw("DE E9", "fsubp       st(1),st")
    a.jmp_short("ai_thr_pitch")
    a.label("ai_thr_flat")
    a.raw("DD D8", "fstp        st(0)")
    a.label("ai_thr_pitch")
    a.raw("D9 5C 24 04", "fstp        dword ptr [esp+4]")
    # No gas while the front wheels are off with the nose up: standing on the rear wheels (THR_WHEELIE)
    # or in the air (THR_AIR); a level crest at speed is neither
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "ai_thr_soft")
    t_mem("D9", 0, "thr_pmin", "fld         dword ptr %s")
    a.raw("D9 44 24 04", "fld         dword ptr [esp+4]")
    a.raw("DF F1", "fcomip      st,st(1)")
    a.raw("DD D8", "fstp        st(0)")
    a.jcc_short("jbe", "ai_thr_soft")
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_short("je", "ai_thr_air")
    a.raw("83 BD %s 00" % _le(tdisp("thr_wheelie")), "cmp         dword ptr [ebp+%08Xh],0" % tdisp("thr_wheelie"))
    a.jcc_short("je", "ai_thr_soft")
    a.jmp_short("ai_thr_zero")
    a.label("ai_thr_air")
    a.raw("83 BD %s 00" % _le(tdisp("thr_air")), "cmp         dword ptr [ebp+%08Xh],0" % tdisp("thr_air"))
    a.jcc_short("je", "ai_thr_soft")
    a.label("ai_thr_zero")
    a.raw("83 7E 14 00", "cmp         dword ptr [esi+14h],0")
    a.jcc_short("jle", "ai_thr_free")
    a.raw("C7 46 14 00 00 00 00", "mov         dword ptr [esi+14h],0")
    a.jmp_short("ai_thr_free")
    a.label("ai_thr_soft")
    a.raw("D9 E8", "fld1")                                                    # cap
    a.raw("D9 04 24", "fld         dword ptr [esp]")                          # speed part
    t_mem("D8", 6, "thr_vf", "fdiv        dword ptr %s")
    a.raw("D9 E8", "fld1")
    t_mem("D8", 4, "thr_t0", "fsub        dword ptr %s")
    a.raw("DE C9", "fmulp       st(1),st")
    t_mem("D8", 0, "thr_t0", "fadd        dword ptr %s")
    a.raw("DB F1", "fcomi       st,st(1)")                                    # the lower of the two
    a.jcc_short("jb", "ai_thr_min1")
    a.raw("D9 C9", "fxch        st(1)")
    a.label("ai_thr_min1")
    a.raw("DD D9", "fstp        st(1)")
    a.raw("D9 44 24 04", "fld         dword ptr [esp+4]")                    # pitch part
    t_mem("D8", 5, "thr_pz", "fsubr       dword ptr %s")                     # (PZ - p) / PW
    t_mem("D8", 6, "thr_pw", "fdiv        dword ptr %s")
    a.raw("D9 EE", "fldz")
    a.raw("DF F1", "fcomip      st,st(1)")
    a.jcc_short("jb", "ai_thr_pos")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("D9 EE", "fldz")
    a.label("ai_thr_pos")
    a.raw("D9 E8", "fld1")
    a.raw("DB F1", "fcomi       st,st(1)")
    a.jcc_short("jb", "ai_thr_min2")
    a.raw("D9 C9", "fxch        st(1)")
    a.label("ai_thr_min2")
    a.raw("DD D9", "fstp        st(1)")
    a.raw("DE C9", "fmulp       st(1),st")                                    # cap
    a.raw("D9 46 14", "fld         dword ptr [esi+14h]")
    a.raw("DB F1", "fcomi       st,st(1)")
    a.jcc_short("jbe", "ai_thr_keep")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("D9 5E 14", "fstp        dword ptr [esi+14h]")
    a.jmp_short("ai_thr_free")
    a.label("ai_thr_keep")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("DD D8", "fstp        st(0)")
    a.label("ai_thr_free")
    a.raw("83 C4 08", "add         esp,8")
    a.label("ai_thr_done")
    a.raw("61", "popad")
    a.raw("D9 44 24 24", "fld         dword ptr [esp+24h]")                  # displaced
    a.raw("D8 B6 BC 00 00 00", "fdiv        dword ptr [esi+000000BCh]")
    a.raw("C3", "ret")

    # In place of "rand(800)" in the computer kart's decision to fire its power-up (the frame
    # time is the update's argument, [esp+88h] at the call site): rand(800 / 60 / frame time).
    a.label("ai_item_chance")
    a.call("ai_item_chance_pc")
    a.label("ai_item_chance_pc")
    a.raw("58", "pop         eax")
    disp = (later("ai_item_rate") - a.labels["ai_item_chance_pc"]) & 0xFFFFFFFF
    a.raw("D9 80 " + _le(disp), "fld         dword ptr [eax+%08Xh]" % disp)
    a.raw("D8 B4 24 8C 00 00 00", "fdiv        dword ptr [esp+0000008Ch]")   # the frame time
    a.raw("50", "push        eax")
    a.raw("DB 1C 24", "fistp       dword ptr [esp]")
    a.raw("58", "pop         eax")
    a.raw("83 F8 01", "cmp         eax,1")
    a.jcc_short("jge", "ai_item_chance_ok")             # (a zero frame time gives a negative number)
    a.raw("B8 01 00 00 00", "mov         eax,1")
    a.label("ai_item_chance_ok")
    a.raw("50", "push        eax")
    a.call(RAND_MOD)
    a.raw("83 C4 04", "add         esp,4")
    a.raw("C3", "ret")

    emit_table(a, "geo_ai", GEO_DRIVER)
    emit_table(a, "hide_faces", HIDE_FACES)

    # -- engine sound: three samples (50/100/150), the new classes reuse the 150 one ---
    a.label("engine_sound")
    a.raw("83 FF 02", "cmp         edi,2")
    a.jcc_short("jbe", "engine_sound_ok")
    a.raw("BF 02 00 00 00", "mov         edi,2")
    a.label("engine_sound_ok")
    a.raw("8B 44 BC 18", "mov         eax,dword ptr [esp+edi*4+18h]")
    a.raw("53", "push        ebx")
    a.jmp(0x0042FC19)

    # -- kart physics: class factor (diff ratio /= f, torque curve *= f) -------
    a.label("class_factor")
    a.raw("DD D8", "fstp        st(0)")           # drop the stock default (1.3) loaded just before
    a.raw("8B 40 10", "mov         eax,dword ptr [eax+10h]")
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("je", "class_factor_tuning")
    a.raw("83 F8 04", "cmp         eax,4")
    a.jcc_short("jbe", "class_factor_ok")
    a.raw("B8 02 00 00 00", "mov         eax,2")
    a.label("class_factor_ok")
    a.call("class_factor_pc")                 # position independent table access
    a.label("class_factor_pc")
    a.raw("5A", "pop         edx")
    table_disp = (later("class_factor_table") - a.labels["class_factor_pc"]) & 0xFFFFFFFF
    a.raw("D9 84 82 " + _le(table_disp), "fld         dword ptr [edx+eax*4+%08Xh]" % table_disp)
    a.jmp(0x00437742)
    a.label("class_factor_tuning")                # the tuning class: its own "Übersetzung"
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.call("tune_defaults")
    t_mov("eax", GP_POINTER)
    a.raw("DB 80 " + _le(TUNE_VALUES), "fild        dword ptr [eax+%08Xh]" % TUNE_VALUES)
    disp = tdisp("hundredth")
    a.raw("D8 8D " + _le(disp), "fmul        dword ptr [ebp+%08Xh]" % disp)
    a.raw("5D", "pop         ebp")
    a.jmp(0x00437742)

    # In place of the call that drops the kart's physics objects before they are built
    # again from the values just read (ecx = car): the tuning class scales some of them.
    a.label("tune_apply")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_short("jne", "tune_apply_done")
    t_lea("edi", "tune_apply_table")
    a.label("tune_apply_next")
    a.raw("0F B6 07", "movzx       eax,byte ptr [edi]")              # value number, 0 ends the list
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "tune_apply_done")
    a.raw("DB 84 83 " + _le(TUNE_VALUES), "fild        dword ptr [ebx+eax*4+%08Xh]" % TUNE_VALUES)
    disp = tdisp("hundredth")
    a.raw("D8 8D " + _le(disp), "fmul        dword ptr [ebp+%08Xh]" % disp)   # percent -> factor
    a.raw("0F B7 47 01", "movzx       eax,word ptr [edi+1]")         # offset in the car
    a.raw("D8 0C 06", "fmul        dword ptr [esi+eax]")
    a.raw("D9 1C 06", "fstp        dword ptr [esi+eax]")
    a.raw("83 C7 03", "add         edi,3")
    a.jmp_short("tune_apply_next")
    a.label("tune_apply_done")
    a.raw("61", "popad")
    a.jmp(CAR_REBUILD)

    # In place of the call of RwPhysics::Init at every race start (ecx = the physics manager):
    # in the tuning class the new world's gravity is scaled by "Schwerkraft".
    a.label("world_gravity")
    a.call(PHYS_INIT)
    a.raw("60", "pushad")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_short("je", "world_gravity_done")
    a.call("item_factor")
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_short("jne", "world_gravity_done")
    a.call("tune_defaults")                       # a save from before 1.7 gets its gravity first
    t_mov("eax", PHYS_MANAGER)
    for _ in range(2):                            # manager -> world handle -> world
        a.raw("85 C0", "test        eax,eax")
        a.jcc_short("je", "world_gravity_done")
        a.raw("8B 40 04", "mov         eax,dword ptr [eax+4]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "world_gravity_done")
    off = TUNE_VALUES + 4 * (ROW_GRAVITY - 1)
    a.raw("DB 83 " + _le(off), "fild        dword ptr [ebx+%08Xh]" % off)
    disp = tdisp("hundredth")
    a.raw("D8 8D " + _le(disp), "fmul        dword ptr [ebp+%08Xh]" % disp)
    disp = tdisp("stock_gravity")
    a.raw("D8 8D " + _le(disp), "fmul        dword ptr [ebp+%08Xh]" % disp)
    a.raw("D9 58 %02X" % WORLD_GRAVITY_Y, "fstp        dword ptr [eax+%s]" % _imm(WORLD_GRAVITY_Y))
    a.label("world_gravity_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # -- faster items above 150 cc (issue #42) ---------------------------------
    # ITEM_K for this race: the top speed of the class / of 150 cc, at most ITEM_K_MAX; 0 when
    # it is not above 1 (and up to 150 cc). ebx = GameParameters, ebp = tune_T.
    # Clobbers eax, ecx, edx.
    k_disp = tdisp(ITEM_K)
    a.label("item_factor")
    t_store(ITEM_K, 0)
    a.raw("8B 43 10", "mov         eax,dword ptr [ebx+10h]")
    a.raw("83 F8 02", "cmp         eax,2")
    a.jcc_near("jbe", "item_factor_done")
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_near("ja", "item_factor_done")
    a.jcc_short("jb", "item_factor_class")
    a.call("tune_defaults")                       # the tuning class: its own values
    a.raw("8D 93 " + _le(TUNE_VALUES), "lea         edx,[ebx+%08Xh]" % TUNE_VALUES)
    a.jmp_short("item_factor_top")
    a.label("item_factor_class")                  # 200 cc, 250 cc: their row of item_vals
    a.raw("C1 E0 05", "shl         eax,5")
    disp = (tdisp("item_vals") - 2 * 32) & 0xFFFFFFFF
    a.raw("8D 94 05 " + _le(disp), "lea         edx,[ebp+eax+%08Xh]" % disp)
    a.label("item_factor_top")
    a.call("tune_top")
    a.raw("50", "push        eax")
    t_lea("edx", "item_vals")                     # 150 cc
    a.call("tune_top")
    a.raw("50", "push        eax")
    a.raw("DB 44 24 04", "fild        dword ptr [esp+4]")
    a.raw("DA 34 24", "fidiv       dword ptr [esp]")
    a.raw("83 C4 08", "add         esp,8")
    t_mem("D8", 2, "ch_one", "fcom        dword ptr %s")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 41", "test        ah,41h")
    a.jcc_short("jne", "item_factor_drop")        # not above 1 (or not a number)
    t_mem("D8", 2, "item_k_max", "fcom        dword ptr %s")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 41", "test        ah,41h")
    a.jcc_short("jne", "item_factor_store")
    a.raw("DD D8", "fstp        st(0)")
    t_mem("D9", 0, "item_k_max", "fld         dword ptr %s")
    a.label("item_factor_store")
    t_mem("D9", 3, ITEM_K, "fstp        dword ptr %s")
    a.raw("C3", "ret")
    a.label("item_factor_drop")
    a.raw("DD D8", "fstp        st(0)")
    a.label("item_factor_done")
    a.raw("C3", "ret")

    def item_k_check(skip):                       # ebp = tune_T; jumps to skip when ITEM_K is 0
        a.raw("83 BD %s 00" % _le(k_disp), "cmp         dword ptr [ebp+%08Xh],0" % k_disp)
        a.jcc_short("je", skip)

    # The rocket's speed for its step (ITEM_ROCKET_HOOK): ecx = [esi+78h] times ITEM_K
    a.label("item_rocket")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("8B 4E 78", "mov         ecx,dword ptr [esi+78h]")      # displaced
    item_k_check("item_rocket_done")
    a.raw("51", "push        ecx")
    a.raw("D9 04 24", "fld         dword ptr [esp]")
    t_mem("D8", 1, ITEM_K, "fmul        dword ptr %s")
    a.raw("D9 1C 24", "fstp        dword ptr [esp]")
    a.raw("59", "pop         ecx")
    a.label("item_rocket_done")
    a.raw("5D", "pop         ebp")
    a.raw("8B 44 24 60", "mov         eax,dword ptr [esp+60h]")    # displaced
    a.jmp(ITEM_ROCKET_BACK)

    # The rocket's arm delay (ITEM_ARM_HOOK, eax = GameSettings, esi = the rocket): divided by ITEM_K
    a.label("item_arm")
    a.raw("8B 48 2C", "mov         ecx,dword ptr [eax+2Ch]")      # displaced
    a.raw("55", "push        ebp")
    a.call("tune_base")
    item_k_check("item_arm_done")
    a.raw("51", "push        ecx")
    a.raw("D9 04 24", "fld         dword ptr [esp]")
    t_mem("D8", 6, ITEM_K, "fdiv        dword ptr %s")
    a.raw("D9 1C 24", "fstp        dword ptr [esp]")
    a.raw("59", "pop         ecx")
    a.label("item_arm_done")
    a.raw("5D", "pop         ebp")
    a.raw("89 8E 80 00 00 00", "mov         dword ptr [esi+00000080h],ecx")   # displaced
    a.jmp(ITEM_ARM_BACK)

    # The Wurfloch thrown forward (ITEM_HOLE_HOOK): its 60 m/s times ITEM_K
    a.label("item_hole")
    a.raw("68 00 00 70 42", "push        42700000h")                   # displaced
    a.raw("55", "push        ebp")
    a.call("tune_base")
    item_k_check("item_hole_done")
    a.raw("D9 44 24 04", "fld         dword ptr [esp+4]")
    t_mem("D8", 1, ITEM_K, "fmul        dword ptr %s")
    a.raw("D9 5C 24 04", "fstp        dword ptr [esp+4]")
    a.label("item_hole_done")
    a.raw("5D", "pop         ebp")
    a.jmp(ITEM_HOLE_BACK)

    # The Glibberkugel's velocity (ITEM_BALL_HOOK, eax = the vector in world space) times ITEM_K
    a.label("item_ball")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    item_k_check("item_ball_done")
    for off in (0, 4, 8):
        a.raw("D9 40 %02X" % off if off else "D9 00", "fld         dword ptr [eax%s]" % ("+%s" % _imm(off) if off else ""))
        t_mem("D8", 1, ITEM_K, "fmul        dword ptr %s")
        a.raw("D9 58 %02X" % off if off else "D9 18", "fstp        dword ptr [eax%s]" % ("+%s" % _imm(off) if off else ""))
    a.label("item_ball_done")
    a.raw("5D", "pop         ebp")
    a.raw("8B 4C 24 38", "mov         ecx,dword ptr [esp+38h]")    # displaced
    a.raw("50", "push        eax")
    a.raw("FF 55 40", "call        dword ptr [ebp+40h]")
    a.jmp(ITEM_BALL_BACK)

    # -- kart physics: pull of the class ---------------------------------------
    # The force function multiplies the drive torque and the traction limit by the
    # vehicle's "accel factor" (1.0, or what a power-up sets). Both places call this
    # instead and get the class's pull on top. edi = vehicle; keeps every register.
    a.label("pull_mul")
    a.raw("D8 8F 68 02 00 00", "fmul        dword ptr [edi+00000268h]")      # displaced
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.call("pull_mul_pc")
    a.label("pull_mul_pc")
    a.raw("59", "pop         ecx")
    gp_disp = (GP_POINTER - a.labels["pull_mul_pc"]) & 0xFFFFFFFF
    a.raw("8B 81 " + _le(gp_disp), "mov         eax,dword ptr [ecx+%08Xh]" % gp_disp)   # GameParameters*
    a.raw("8B 40 10", "mov         eax,dword ptr [eax+10h]")                 # class
    a.raw("83 F8 04", "cmp         eax,4")
    a.jcc_short("ja", "pull_mul_tuning")
    table_disp = (later("class_pull_table") - a.labels["pull_mul_pc"]) & 0xFFFFFFFF
    a.raw("D8 8C 81 " + _le(table_disp), "fmul        dword ptr [ecx+eax*4+%08Xh]" % table_disp)
    a.jmp_short("pull_mul_opp")
    a.label("pull_mul_tuning")                    # the tuning class: its own "Motorkraft", in percent
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("jne", "pull_mul_done")
    a.raw("8B 81 " + _le(gp_disp), "mov         eax,dword ptr [ecx+%08Xh]" % gp_disp)
    a.raw("DA 88 " + _le(TUNE_VALUES + 4), "fimul       dword ptr [eax+%08Xh]" % (TUNE_VALUES + 4))
    disp = (later("hundredth") - a.labels["pull_mul_pc"]) & 0xFFFFFFFF
    a.raw("D8 89 " + _le(disp), "fmul        dword ptr [ecx+%08Xh]" % disp)
    # "Tempo" above 100 %, in any class: a computer kart pulls Tempo / 100 times as hard
    a.label("pull_mul_opp")
    a.call("opp_tempo")
    a.raw("83 F8 64", "cmp         eax,64h")
    a.jcc_short("jle", "pull_mul_done")
    a.raw("52", "push        edx")
    a.call("pull_human")
    a.raw("5A", "pop         edx")
    a.jcc_short("je", "pull_mul_done")
    a.raw("50", "push        eax")
    a.raw("DA 0C 24", "fimul       dword ptr [esp]")
    a.raw("58", "pop         eax")
    disp = (later("hundredth") - a.labels["pull_mul_pc"]) & 0xFFFFFFFF
    a.raw("D8 89 " + _le(disp), "fmul        dword ptr [ecx+%08Xh]" % disp)
    a.label("pull_mul_done")
    a.raw("59", "pop         ecx")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # Is edi the vehicle of a human player's kart? ecx = pull_mul_pc. Returns "equal" if it is.
    # Clobbers edx.
    a.label("pull_human")
    race_disp = (RACE_POINTER - a.labels["pull_mul_pc"]) & 0xFFFFFFFF
    a.raw("8B 91 " + _le(race_disp), "mov         edx,dword ptr [ecx+%08Xh]" % race_disp)
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "pull_human_no")
    a.raw("8B 52 10", "mov         edx,dword ptr [edx+10h]")             # the human players' cars
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "pull_human_no")
    a.raw("52", "push        edx")
    a.raw("8B 12", "mov         edx,dword ptr [edx]")                   # player 1
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "pull_human_2")
    a.raw("3B 7A 44", "cmp         edi,dword ptr [edx+44h]")
    a.jcc_short("jne", "pull_human_2")
    a.raw("5A", "pop         edx")                                       # (keeps "equal")
    a.raw("C3", "ret")
    a.label("pull_human_2")
    a.raw("5A", "pop         edx")
    a.raw("8B 52 04", "mov         edx,dword ptr [edx+4]")               # player 2, if taking part
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "pull_human_no")
    a.raw("80 BA 08 03 00 00 00", "cmp         byte ptr [edx+00000308h],0")
    a.jcc_short("je", "pull_human_no")
    a.raw("3B 7A 44", "cmp         edi,dword ptr [edx+44h]")
    a.raw("C3", "ret")
    a.label("pull_human_no")
    a.raw("83 CA 01", "or          edx,1")                              # "not equal"
    a.raw("C3", "ret")

    # In place of "fdiv dword ptr [edi+26Ch]" in the force function (engine speed / the vehicle's
    # top speed factor, edi = vehicle): "Tempo" above 100 % also raises the computer karts' top
    # speed, by the factor 1 + OPP_SPEED_K * (Tempo - 100) / 100 (issue #15). Keeps every register.
    a.label("speed_div")
    a.raw("D8 B7 6C 02 00 00", "fdiv        dword ptr [edi+0000026Ch]")      # displaced
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.call("opp_tempo")
    a.raw("83 F8 64", "cmp         eax,64h")
    a.jcc_short("jle", "speed_div_done")
    a.call("speed_div_pc")
    a.label("speed_div_pc")
    a.raw("59", "pop         ecx")
    diff = (a.labels["pull_mul_pc"] - a.labels["speed_div_pc"]) & 0xFFFFFFFF
    a.raw("81 C1 " + _le(diff), "add         ecx,%s" % _imm(diff))   # pull_human wants ecx = pull_mul_pc
    a.call("pull_human")
    a.jcc_short("je", "speed_div_done")
    a.raw("83 E8 64", "sub         eax,64h")
    a.raw("50", "push        eax")
    a.raw("DB 04 24", "fild        dword ptr [esp]")
    a.raw("58", "pop         eax")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mem("D8", 1, "opp_speed_k", "fmul        dword ptr %s")
    t_mem("D8", 0, "ch_one", "fadd        dword ptr %s")
    a.raw("5D", "pop         ebp")
    a.raw("DE F9", "fdivp       st(1),st")
    a.label("speed_div_done")
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # -- kart physics: more grip does not lift the nose more (issue #25) -------------
    # The drive is a force along the kart's forward axis at each driven wheel (0x43FB71, the
    # call of AddForceAtPosition 0x4D6A00). Its point lies below the centre of mass, so the force
    # also turns the nose up, in proportion to the force. The force is the engine's, cut at the
    # tyres' traction T (0x43FAF4: roll friction x wheel load x ...). "Haftung" above 100 %
    # raises T, so more of the engine's force got through and lifted the nose: the kart did
    # wheelies and was slower after the start than with 100 %. In place of that call, in the
    # tuning class with Haftung h > 100 %: the torque is that of a force cut at T * 100 / h,
    # the traction at 100 %. The point moves along the up axis towards the centre of mass by
    # 1 - r of its height, r = min(1, T * 100 / (h * |force|)). The push stays the same, and
    # the pull lifts the nose as before.
    # cdecl as the original: [esp+4] the body (pool, index), [esp+8] the force, [esp+0Ch] the
    # point; edi = vehicle; the caller's frame starts at [esp+10h]: its [esp+10h] is +T or -T,
    # its [esp+34h] the up axis. Clobbers eax, ecx, edx (as the original).
    NOSE_LOCAL = 0x0C
    up = 0x10 + 0x34 + NOSE_LOCAL                 # the up axis, behind the locals
    a.label("drive_grip")
    a.call("drive_grip_pc")
    a.label("drive_grip_pc")
    a.raw("59", "pop         ecx")
    gp_disp = (GP_POINTER - a.labels["drive_grip_pc"]) & 0xFFFFFFFF
    a.raw("8B 81 " + _le(gp_disp), "mov         eax,dword ptr [ecx+%08Xh]" % gp_disp)   # GameParameters*
    a.raw("83 78 10 05", "cmp         dword ptr [eax+10h],5")              # the tuning class?
    a.jcc_short("jne", "drive_grip_plain")
    a.raw("8B 90 " + _le(TUNE_VALUES + 8), "mov         edx,dword ptr [eax+%08Xh]" % (TUNE_VALUES + 8))
    a.raw("83 FA 64", "cmp         edx,64h")                                # Haftung > 100 %?
    a.jcc_short("jle", "drive_grip_plain")
    a.raw("8B 44 24 08", "mov         eax,dword ptr [esp+8]")              # the force
    a.raw("D9 00", "fld         dword ptr [eax]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("D9 40 04", "fld         dword ptr [eax+4]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 40 08", "fld         dword ptr [eax+8]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")                                             # |force|
    a.raw("52", "push        edx")
    a.raw("DA 0C 24", "fimul       dword ptr [esp]")
    a.raw("5A", "pop         edx")
    disp = (later("hundredth") - a.labels["drive_grip_pc"]) & 0xFFFFFFFF
    a.raw("D8 89 " + _le(disp), "fmul        dword ptr [ecx+%08Xh]" % disp)   # h / 100 * |force|
    a.raw("D9 44 24 20", "fld         dword ptr [esp+20h]")
    a.raw("D9 E1", "fabs")                                              # T
    a.raw("D8 D1", "fcom        st(1)")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 01", "test        ah,1")
    a.jcc_short("jne", "drive_grip_cut")                                # T < h / 100 * |force|
    a.raw("DD D8", "fstp        st(0)")
    a.raw("DD D8", "fstp        st(0)")
    a.label("drive_grip_plain")
    a.jmp(0x004D6A00)
    a.label("drive_grip_cut")
    a.raw("DE F1", "fdivrp      st(1),st")                              # r = T / (h / 100 * |force|)
    a.raw("D9 E8", "fld1")
    a.raw("DE E1", "fsubrp      st(1),st")                              # k = 1 - r
    a.raw("83 EC %02X" % NOSE_LOCAL, "sub         esp,%s" % _imm(NOSE_LOCAL))   # the new point
    a.raw("8B 44 24 %02X" % (4 + NOSE_LOCAL), "mov         eax,dword ptr [esp+%s]" % _imm(4 + NOSE_LOCAL))
    a.raw("8B 08", "mov         ecx,dword ptr [eax]")
    a.raw("8B 49 10", "mov         ecx,dword ptr [ecx+10h]")
    a.raw("8B 09", "mov         ecx,dword ptr [ecx]")          # the bodies' matrices
    a.raw("8B 40 04", "mov         eax,dword ptr [eax+4]")
    a.raw("C1 E0 06", "shl         eax,6")
    a.raw("03 C8", "add         ecx,eax")                      # this body's; +30h: its centre of mass
    a.raw("8B 54 24 %02X" % (0x0C + NOSE_LOCAL), "mov         edx,dword ptr [esp+%s]" % _imm(0x0C + NOSE_LOCAL))
    for i in range(3):                                         # d = (point - centre) . up
        a.raw("D9 %s" % ("02" if i == 0 else "42 %02X" % (4 * i)),
              "fld         dword ptr [edx%s]" % ("" if i == 0 else "+%s" % _imm(4 * i)))
        a.raw("D8 61 %02X" % (0x30 + 4 * i), "fsub        dword ptr [ecx+%s]" % _imm(0x30 + 4 * i))
        a.raw("D8 4C 24 %02X" % (up + 4 * i), "fmul        dword ptr [esp+%s]" % _imm(up + 4 * i))
        if i:
            a.raw("DE C1", "faddp       st(1),st")
    a.raw("DE C9", "fmulp       st(1),st")                     # k * d
    for i in range(3):                                         # new point = point - k * d * up
        a.raw("D9 44 24 %02X" % (up + 4 * i), "fld         dword ptr [esp+%s]" % _imm(up + 4 * i))
        a.raw("D8 C9", "fmul        st,st(1)")
        a.raw("D8 %s" % ("2A" if i == 0 else "6A %02X" % (4 * i)),
              "fsubr       dword ptr [edx%s]" % ("" if i == 0 else "+%s" % _imm(4 * i)))
        a.raw("D9 5C 24 %02X" % (4 * i) if i else "D9 1C 24",
              "fstp        dword ptr [esp%s]" % ("+%s" % _imm(4 * i) if i else ""))
    a.raw("DD D8", "fstp        st(0)")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("FF 74 24 %02X" % (8 + NOSE_LOCAL + 4), "push        dword ptr [esp+%s]" % _imm(8 + NOSE_LOCAL + 4))
    a.raw("FF 74 24 %02X" % (4 + NOSE_LOCAL + 8), "push        dword ptr [esp+%s]" % _imm(4 + NOSE_LOCAL + 8))
    a.call(0x004D6A00)
    a.raw("83 C4 %02X" % (0x0C + NOSE_LOCAL), "add         esp,%s" % _imm(0x0C + NOSE_LOCAL))
    a.raw("C3", "ret")

    # -- kart physics: the tuning class limits its downforce ----------------------
    # The force function pushes the chassis along its own "down" with coefficient * (forward
    # speed)^2, in the air as well. In place of loading the coefficient (st0 = forward speed,
    # edi = vehicle, the chassis' up axis in world coordinates at [esp+3Ch] of the caller):
    # in the tuning class the speed is limited to DOWNFORCE_SPEED * sqrt(Gewicht / Anpressdruck)
    # first, to DOWNFORCE_SPEED_AIR * ... while no wheel touches the ground, and to zero
    # while the kart is tilted further than DOWNFORCE_UPRIGHT allows. Only the square of the
    # speed is used afterwards, so its sign does not matter. Keeps every register.
    a.label("downforce_cap")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.call("downforce_cap_pc")
    a.label("downforce_cap_pc")
    a.raw("59", "pop         ecx")
    gp_disp = (GP_POINTER - a.labels["downforce_cap_pc"]) & 0xFFFFFFFF
    a.raw("8B 81 " + _le(gp_disp), "mov         eax,dword ptr [ecx+%08Xh]" % gp_disp)   # GameParameters*
    a.raw("83 78 10 05", "cmp         dword ptr [eax+10h],5")
    a.jcc_short("jne", "downforce_cap_done")
    # y of the up axis (the caller's [esp+40h]) against DOWNFORCE_UPRIGHT. Compared as integers:
    # for positive floats that is the same order, and a negative one has the sign bit set.
    upright = struct.unpack("<I", struct.pack("<f", DOWNFORCE_UPRIGHT))[0]
    a.raw("81 7C 24 4C " + _le(upright), "cmp         dword ptr [esp+4Ch],%s" % _imm(upright))
    a.jcc_short("jge", "downforce_cap_upright")
    a.raw("DD D8", "fstp        st(0)")               # tilted too far: no downforce, it would shove the kart around
    a.raw("D9 EE", "fldz")
    a.jmp_short("downforce_cap_done")
    a.label("downforce_cap_upright")
    a.raw("83 B8 " + _le(TUNE_VALUES + 0x18) + " 00", "cmp         dword ptr [eax+%08Xh],0" % (TUNE_VALUES + 0x18))
    a.jcc_short("jle", "downforce_cap_done")          # no downforce: nothing to limit
    a.raw("DB 80 " + _le(TUNE_VALUES + 0x0C), "fild        dword ptr [eax+%08Xh]" % (TUNE_VALUES + 0x0C))    # Gewicht
    a.raw("DA B0 " + _le(TUNE_VALUES + 0x18), "fidiv       dword ptr [eax+%08Xh]" % (TUNE_VALUES + 0x18))    # / Anpressdruck
    a.raw("D9 FA", "fsqrt")
    a.raw("8B 47 4C", "mov         eax,dword ptr [edi+4Ch]")                 # the four wheels' "touched the ground in this step"
    a.raw("0B 87 D0 00 00 00", "or          eax,dword ptr [edi+000000D0h]")
    a.raw("0B 87 54 01 00 00", "or          eax,dword ptr [edi+00000154h]")
    a.raw("0B 87 D8 01 00 00", "or          eax,dword ptr [edi+000001D8h]")
    a.raw("83 F8 01", "cmp         eax,1")
    a.raw("1B C0", "sbb         eax,eax")
    a.raw("F7 D8", "neg         eax")                 # 1 = in the air, 0 = on the ground
    disp = (later("downforce_speed") - a.labels["downforce_cap_pc"]) & 0xFFFFFFFF
    a.raw("D8 8C 81 " + _le(disp), "fmul        dword ptr [ecx+eax*4+%08Xh]" % disp)   # st0 = limit, st1 = speed
    a.raw("D9 C1", "fld         st(1)")
    a.raw("D9 E1", "fabs")
    a.raw("D8 D9", "fcomp       st(1)")               # |speed| against the limit
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 41", "test        ah,41h")
    a.jcc_short("jne", "downforce_cap_keep")          # not above the limit (or not a number)
    a.raw("DD D9", "fstp        st(1)")               # the limit takes the speed's place
    a.jmp_short("downforce_cap_done")
    a.label("downforce_cap_keep")
    a.raw("DD D8", "fstp        st(0)")
    a.label("downforce_cap_done")
    a.raw("59", "pop         ecx")
    a.raw("58", "pop         eax")
    a.raw("D9 87 64 02 00 00", "fld         dword ptr [edi+00000264h]")          # displaced
    a.raw("C3", "ret")

    # -- phantom kart headers: scan phantom-4-NN.mhk2 into slots 160..191, --------
    # phantom-5-NN.mhk2 into slots 96..127 and phantom-6-NN.mhk2 into slots 32..63
    # (file names count classes from 1); then (1.13) one pass of eight tracks per preset from
    # Rakete on, "classes" 7.. (PH_CLASS0), phantom-6-<slug>-NN.mhk2 into the rows of HS_BASES
    a.label("phantom_inner_limit")
    a.raw("83 7C 24 14 04", "cmp         dword ptr [esp+14h],4")
    a.jcc_short("jl", "phantom_inner_normal")
    a.raw("83 7C 24 14 %02X" % PH_CLASS0, "cmp         dword ptr [esp+14h],%s" % _imm(PH_CLASS0))
    a.jcc_short("jl", "phantom_inner_new")
    a.raw("83 F8 08", "cmp         eax,8")      # a preset: eight tracks
    a.jmp_short("phantom_inner_cont")
    a.label("phantom_inner_new")
    a.raw("83 F8 20", "cmp         eax,20h")    # the new classes own 32 slots each
    a.jmp_short("phantom_inner_cont")
    a.label("phantom_inner_normal")
    a.raw("83 F8 40", "cmp         eax,40h")
    a.label("phantom_inner_cont")
    a.raw("C7 44 24 34 0F 00 00 00", "mov         dword ptr [esp+34h],0Fh")
    a.jmp(0x00413059)

    a.label("phantom_outer_next")
    a.raw("8B D7", "mov         edx,edi")
    a.raw("83 F9 03", "cmp         ecx,3")
    a.jcc_near("jl", 0x00412F58)        # classes 1, 2 done: next class
    a.jcc_short("jne", "phantom_outer_last")
    a.raw("8D 97 80 F2 FF FF", "lea         edx,[edi+FFFFF280h]")  # table end - 32 slots
    a.jmp(0x00412F58)                   # class 3 done: extra pass for class 4
    a.label("phantom_outer_last")
    a.raw("83 F9 06", "cmp         ecx,6")
    a.jcc_short("jge", "phantom_outer_preset")
    # class 4 ended at slot 192 and class 5 at slot 128: the next class starts 96 slots lower
    a.raw("8D 97 80 D7 FF FF", "lea         edx,[edi+FFFFD780h]")
    a.jmp(0x00412F58)
    a.label("phantom_outer_preset")             # ecx = the pass done; eax, ebp are free here
    a.raw("83 F9 %02X" % (PH_CLASS0 - 1 + len(HS_BASES)), "cmp         ecx,%s" % _imm(PH_CLASS0 - 1 + len(HS_BASES)))
    a.jcc_near("jge", 0x00413076)       # the last preset done: leave the loop
    a.raw("51", "push        ecx")
    a.call("tune_base")
    a.raw("59", "pop         ecx")
    disp = (tdisp("hs_bases") - (PH_CLASS0 - 1)) & 0xFFFFFFFF
    a.raw("0F B6 94 0D " + _le(disp), "movzx       edx,byte ptr [ebp+ecx+%08Xh]" % disp)
    a.raw("6B D2 6C", "imul        edx,edx,6Ch")
    t_mov("eax", GP_POINTER)
    a.raw("8D 94 10 " + _le(PHANTOM_TABLE), "lea         edx,[eax+edx+%08Xh]" % PHANTOM_TABLE)
    a.jmp(0x00412F58)

    # ... its file names: in place of the call that formats them (std::string*, format, class
    # file number, track); the presets' passes get PH_PRESET_FMT and their slug. Also the phantom
    # import (CopyPhantomKart, MHK2-XXL.exe file.mhk2): a header marked as a preset's phantom
    # (bytes 5, 6) goes to that preset's file. Its header is at [esp+58h] there.
    a.label("ph_scan_fmt")
    a.raw("83 7C 24 0C %02X" % PH_CLASS0, "cmp         dword ptr [esp+0Ch],%s" % _imm(PH_CLASS0))
    a.jcc_short("jb", "ph_fmt_stock")
    a.raw("8B 44 24 0C", "mov         eax,dword ptr [esp+0Ch]")
    a.raw("83 E8 %02X" % PH_CLASS0, "sub         eax,%s" % _imm(PH_CLASS0))
    a.jmp_short("ph_fmt_slug")
    a.label("ph_import_fmt")
    a.raw("83 7C 24 0C 06", "cmp         dword ptr [esp+0Ch],6")
    a.jcc_short("jne", "ph_fmt_stock")
    a.raw("80 7C 24 5D %02X" % PH_MARK, "cmp         byte ptr [esp+5Dh],%s" % _imm(PH_MARK))
    a.jcc_short("jne", "ph_fmt_stock")
    a.raw("0F B6 44 24 5E", "movzx       eax,byte ptr [esp+5Eh]")
    a.raw("83 E8 %02X" % HS_PRESETS[0], "sub         eax,%s" % _imm(HS_PRESETS[0]))
    a.raw("83 F8 %02X" % len(HS_PRESETS), "cmp         eax,%s" % _imm(len(HS_PRESETS)))
    a.jcc_short("jae", "ph_fmt_stock")
    a.label("ph_fmt_slug")                      # eax = the preset's index in PH_SLUGS
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("C1 E0 04", "shl         eax,4")
    disp = tdisp("ph_slugs")
    a.raw("8D 84 05 " + _le(disp), "lea         eax,[ebp+eax+%08Xh]" % disp)
    a.raw("89 44 24 10", "mov         dword ptr [esp+10h],eax")
    t_lea("eax", "ph_preset_fmt")
    a.raw("89 44 24 0C", "mov         dword ptr [esp+0Ch],eax")
    a.raw("5D", "pop         ebp")
    a.label("ph_fmt_stock")
    a.jmp(STR_FORMAT)

    # -- engine class menu: fourth and fifth entry ------------------------------
    # A class is a button once the "highest unlocked class" counter has reached
    # it, and a greyed-out label before. esi = menu, ebx = 0.
    def menu_item(text_id, add_fn, y):
        a.raw("53", "push        ebx")                       # line 0
        a.raw("8D 44 24 04", "lea         eax,[esp+4]")      # temp std::string
        a.raw("68 " + _le(text_id), "push        %s" % _imm(text_id))
        a.raw("50", "push        eax")
        a.call(TEXTMGR_GET)
        a.raw("8B C8", "mov         ecx,eax")
        a.call(GET_TEXT)
        a.raw("68 " + _le(y), "push        %s" % _imm(y))
        a.raw("8B C8", "mov         ecx,eax")
        a.call(STR_CSTR)
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(add_fn)

    # "Alles freigeschaltet": what the menus and the track lock read of the progress.
    # unlock_level: eax = GameParameters; ecx = the highest unlocked class (5 while the switch
    # is on). Keeps every other register.
    a.label("unlock_level")
    a.raw("8B 88 08 FD 00 00", "mov         ecx,dword ptr [eax+0000FD08h]")
    a.raw("81 B8 %s %s" % (_le(UNLOCK_MARK), _le(UNLOCK_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (UNLOCK_MARK, _imm(UNLOCK_MAGIC)))
    a.jcc_short("jne", "unlock_level_done")
    a.raw("B9 05 00 00 00", "mov         ecx,5")
    a.label("unlock_level_done")
    a.raw("C3", "ret")
    # In place of "cmp dword ptr [eax+0FD08h],2" in the class menu (100 cc row): the same flags.
    a.label("unlock_cmp2")
    a.raw("51", "push        ecx")
    a.call("unlock_level")
    a.raw("83 F9 02", "cmp         ecx,2")
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")
    # In place of "test dword ptr [eax+0FD0Ch],edx" in the track lock (edx = the class's bit):
    # nonzero while the switch is on.
    a.label("unlock_test")
    a.raw("81 B8 %s %s" % (_le(UNLOCK_MARK), _le(UNLOCK_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (UNLOCK_MARK, _imm(UNLOCK_MAGIC)))
    a.jcc_short("je", "unlock_test_on")
    a.raw("85 90 0C FD 00 00", "test        dword ptr [eax+0000FD0Ch],edx")
    a.raw("C3", "ret")
    a.label("unlock_test_on")
    a.raw("85 D2", "test        edx,edx")
    a.raw("C3", "ret")

    a.label("engine_menu_item")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    for cls, text_id, locked_id in ((3, TXT_200CC, TXT_200CC_LOCKED), (4, TXT_250CC, TXT_250CC_LOCKED)):
        a.call(GP_GET)
        a.call("unlock_level")
        a.raw("83 F9 %02X" % cls, "cmp         ecx,%d" % cls)
        a.jcc_short("jl", "engine_menu_locked_%d" % cls)
        menu_item(text_id, ADD_BUTTON, MENU_Y_CLASSES[cls])
        a.jmp_short("engine_menu_done_%d" % cls)
        a.label("engine_menu_locked_%d" % cls)
        menu_item(locked_id, ADD_LABEL, MENU_Y_CLASSES[cls])
        a.label("engine_menu_done_%d" % cls)
        a.raw("8B CC", "mov         ecx,esp")
        a.call(STR_DTOR)
    # the tuning class: an empty label (it is not shown) until championship 2 is won in 250 cc
    a.call(GP_GET)
    a.call("unlock_level")
    a.raw("83 F9 05", "cmp         ecx,5")
    a.jcc_short("jl", "engine_menu_locked_5")
    menu_item(TXT_TUNING, ADD_BUTTON, MENU_Y_CLASSES[5])
    a.jmp_short("engine_menu_done_5")
    a.label("engine_menu_locked_5")
    menu_item(TXT_TUNING_HIDDEN, ADD_LABEL, MENU_Y_CLASSES[5])
    a.label("engine_menu_done_5")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.raw("53", "push        ebx")                                   # displaced
    a.raw("8D 84 24 E8 08 00 00", "lea         eax,[esp+000008E8h]")  # displaced
    a.jmp(0x0041B3FC)

    # -- unlock message: "championship 2 unlocked in this class" is text 580 + class,
    # but 584 is taken by another message (edi = class on entry, text id on return)
    a.label("unlock_text")
    a.raw("81 C7 " + _le(TXT_CHAMP2_UNLOCKED), "add         edi,%s" % _imm(TXT_CHAMP2_UNLOCKED))   # displaced
    a.raw("81 FF " + _le(TXT_CHAMP2_UNLOCKED + 4), "cmp         edi,%s" % _imm(TXT_CHAMP2_UNLOCKED + 4))
    a.jcc_short("jne", "unlock_text_ok")
    a.raw("BF " + _le(TXT_CHAMP2_UNLOCKED_250), "mov         edi,%s" % _imm(TXT_CHAMP2_UNLOCKED_250))
    a.label("unlock_text_ok")
    a.raw("C3", "ret")

    # "next class unlocked" is text 584 + class: 588 would be the 250 cc message above, so
    # winning championship 2 in 250 cc (it unlocks the tuning class) shows a text of its own
    a.label("unlock_class_text")
    a.raw("81 C7 48 02 00 00", "add         edi,248h")                   # displaced
    a.raw("81 FF " + _le(TXT_CHAMP2_UNLOCKED_250), "cmp         edi,%s" % _imm(TXT_CHAMP2_UNLOCKED_250))
    a.jcc_short("jne", "unlock_class_text_ok")
    a.raw("BF " + _le(TXT_TUNING_UNLOCKED), "mov         edi,%s" % _imm(TXT_TUNING_UNLOCKED))
    a.label("unlock_class_text_ok")
    a.raw("C3", "ret")

    # -- tuning class ------------------------------------------------------------
    # Choosing "Tuning" in the class menu opens the tuning page before the character
    # menu (in place of the call that opens the next page; edi = class, [esp+4] = page).
    a.label("class_selected")
    a.raw("83 FF 05", "cmp         edi,5")
    a.jcc_short("jne", "class_selected_go")
    a.raw("C7 44 24 04 " + _le(PAGE_TUNING), "mov         dword ptr [esp+4],%s" % _imm(PAGE_TUNING))
    a.label("class_selected_go")
    a.jmp(PAGE_SET)

    # First the own presets: they exist once their marker is there, a save from before gets
    # eight empty slots. Then the tuning values: once their marker is there, else the defaults.
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("tune_defaults")
    t_mov("eax", GP_POINTER)
    a.raw("81 B8 %s %s" % (_le(OWN_MARK), _le(OWN_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (OWN_MARK, _imm(OWN_MAGIC)))
    a.jcc_short("je", "own_defaults_done")
    a.raw("57", "push        edi")
    a.raw("8D B8 " + _le(OWN_BASE), "lea         edi,[eax+%08Xh]" % OWN_BASE)
    a.raw("33 C0", "xor         eax,eax")
    n = (OWN_FLAG + 4 - OWN_BASE) // 4
    a.raw("B9 " + _le(n), "mov         ecx,%s" % _imm(n))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")          # slots, marker, slot shown, flag
    a.raw("5F", "pop         edi")
    t_mov("eax", GP_POINTER)
    a.raw("C7 80 %s %s" % (_le(OWN_MARK), _le(OWN_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (OWN_MARK, _imm(OWN_MAGIC)))
    a.label("own_defaults_done")
    # Up to 1.6 there were seven values, and the dword behind them was the number of the preset
    # copied last (own slots from 14 on). Now the gravity is there: the number moves, the
    # gravity and every filled own slot's gravity (its "filled" word, 1 up to 1.6) become 100 %.
    a.raw("81 B8 %s %s" % (_le(VALUES8_MARK), _le(VALUES8_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (VALUES8_MARK, _imm(VALUES8_MAGIC)))
    a.jcc_short("je", "values8_done")
    a.raw("8B 88 " + _le(OLD_TUNE_LAST), "mov         ecx,dword ptr [eax+%08Xh]" % OLD_TUNE_LAST)
    a.raw("83 F9 %02X" % OLD_PRESETS, "cmp         ecx,%s" % _imm(OLD_PRESETS))
    a.jcc_short("jb", "values8_last")
    a.raw("83 C1 %02X" % (PRESETS_18 - OLD_PRESETS), "add         ecx,%s" % _imm(PRESETS_18 - OLD_PRESETS))   # 1.8 numbers
    a.label("values8_last")
    a.raw("89 88 " + _le(TUNE_LAST), "mov         dword ptr [eax+%08Xh],ecx" % TUNE_LAST)
    a.raw("C7 80 %s %s" % (_le(OLD_TUNE_LAST), _le(TUNE_ROWS[ROW_GRAVITY - 1][3])),
          "mov         dword ptr [eax+%08Xh],%s" % (OLD_TUNE_LAST, _imm(TUNE_ROWS[ROW_GRAVITY - 1][3])))
    a.raw("8D 90 " + _le(OWN_BASE + OWN_FILLED), "lea         edx,[eax+%08Xh]" % (OWN_BASE + OWN_FILLED))
    a.raw("B9 " + _le(OWN_SLOTS), "mov         ecx,%s" % _imm(OWN_SLOTS))
    a.label("values8_slot")
    a.raw("66 83 3A 00", "cmp         word ptr [edx],0")
    a.jcc_short("je", "values8_empty")
    a.raw("66 C7 02 " + struct.pack("<H", TUNE_ROWS[ROW_GRAVITY - 1][3]).hex(" "), "mov         word ptr [edx],%s" % _imm(TUNE_ROWS[ROW_GRAVITY - 1][3]))
    a.label("values8_empty")
    a.raw("83 C2 %02X" % OWN_SLOT, "add         edx,%s" % _imm(OWN_SLOT))
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "values8_slot")
    a.raw("C7 80 %s %s" % (_le(VALUES8_MARK), _le(VALUES8_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (VALUES8_MARK, _imm(VALUES8_MAGIC)))
    a.label("values8_done")
    # Up to 1.8 there was no "Gegner" ("Tempo" gets its value further down)
    a.raw("81 B8 %s %s" % (_le(OPP_MARK), _le(OPP_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (OPP_MARK, _imm(OPP_MAGIC)))
    a.jcc_short("je", "opp_done")
    # ... and the own slots in the "Vorlage" row moved behind the 1.9 presets
    a.raw("8B 88 " + _le(TUNE_LAST), "mov         ecx,dword ptr [eax+%08Xh]" % TUNE_LAST)
    a.raw("83 F9 %02X" % PRESETS_18, "cmp         ecx,%s" % _imm(PRESETS_18))
    a.jcc_short("jb", "opp_last_done")
    a.raw("83 F9 %02X" % (PRESETS_18 + OWN_SLOTS), "cmp         ecx,%s" % _imm(PRESETS_18 + OWN_SLOTS))
    a.jcc_short("jae", "opp_last_done")
    a.raw("83 C1 %02X" % (PRESETS_19 - PRESETS_18), "add         ecx,%s" % _imm(PRESETS_19 - PRESETS_18))   # 1.9 numbers
    a.raw("89 88 " + _le(TUNE_LAST), "mov         dword ptr [eax+%08Xh],ecx" % TUNE_LAST)
    a.label("opp_last_done")
    a.raw("C7 80 %s %s" % (_le(OPP_MARK), _le(OPP_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (OPP_MARK, _imm(OPP_MAGIC)))
    a.label("opp_done")
    # Up to 1.13-pre33 there were 19 built-in presets: the own slots move up behind the new ones
    a.raw("81 B8 %s %s" % (_le(PRE20_MARK), _le(PRE20_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (PRE20_MARK, _imm(PRE20_MAGIC)))
    a.jcc_short("je", "pre20_done")
    a.raw("8B 88 " + _le(TUNE_LAST), "mov         ecx,dword ptr [eax+%08Xh]" % TUNE_LAST)
    a.raw("83 F9 %02X" % PRESETS_19, "cmp         ecx,%s" % _imm(PRESETS_19))
    a.jcc_short("jb", "pre20_last_done")
    a.raw("83 F9 %02X" % (PRESETS_19 + OWN_SLOTS), "cmp         ecx,%s" % _imm(PRESETS_19 + OWN_SLOTS))
    a.jcc_short("jae", "pre20_last_done")
    a.raw("83 C1 %02X" % (len(TUNE_PRESETS) - PRESETS_19), "add         ecx,%s" % _imm(len(TUNE_PRESETS) - PRESETS_19))
    a.raw("89 88 " + _le(TUNE_LAST), "mov         dword ptr [eax+%08Xh],ecx" % TUNE_LAST)
    a.label("pre20_last_done")
    a.raw("C7 80 %s %s" % (_le(PRE20_MARK), _le(PRE20_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (PRE20_MARK, _imm(PRE20_MAGIC)))
    a.label("pre20_done")
    # Up to 1.9 "Gegner" had one row: the second gets its default (a character number was there)
    a.raw("81 B8 %s %s" % (_le(NEW_MARK), _le(NEW_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (NEW_MARK, _imm(NEW_MAGIC)))
    a.jcc_short("je", "new_row_done")
    a.raw("C7 80 %s %s" % (_le(NEW_VALUE), _le(NEW_ROW[3])),
          "mov         dword ptr [eax+%08Xh],%s" % (NEW_VALUE, _imm(NEW_ROW[3])))
    a.raw("C7 80 %s %s" % (_le(NEW_MARK), _le(NEW_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (NEW_MARK, _imm(NEW_MAGIC)))
    a.label("new_row_done")
    # Up to 1.9 "Tempo" was a value of the tuning class: it becomes "Standard" once
    a.raw("81 B8 %s %s" % (_le(STD_MARK), _le(STD_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (STD_MARK, _imm(STD_MAGIC)))
    a.jcc_short("je", "std_done")
    a.raw("C7 80 %s %s" % (_le(OPP_VALUE), _le(OPP_STANDARD)),
          "mov         dword ptr [eax+%08Xh],%s" % (OPP_VALUE, _imm(OPP_STANDARD)))
    a.raw("C7 80 %s %s" % (_le(STD_MARK), _le(STD_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (STD_MARK, _imm(STD_MAGIC)))
    a.label("std_done")
    a.raw("81 B8 %s %s" % (_le(TUNE_MARK), _le(TUNE_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (TUNE_MARK, _imm(TUNE_MAGIC)))
    a.jcc_short("je", "tune_defaults_done")
    a.label("tune_reset")                         # eax = GameParameters
    a.raw("C7 80 %s %s" % (_le(TUNE_MARK), _le(TUNE_MAGIC)),
          "mov         dword ptr [eax+%08Xh],%s" % (TUNE_MARK, _imm(TUNE_MAGIC)))
    a.raw("C7 80 %s %s" % (_le(TUNE_LAST), _le(TUNE_PRESET_DEFAULT)),
          "mov         dword ptr [eax+%08Xh],%s" % (TUNE_LAST, _imm(TUNE_PRESET_DEFAULT)))
    a.raw("33 C9", "xor         ecx,ecx")           # the eight values; "Gegner" is not the tuning class's
    a.label("tune_defaults_next")
    disp = tdisp("tune_rows") + 6 & 0xFFFFFFFF
    a.raw("0F B7 94 CD " + _le(disp), "movzx       edx,word ptr [ebp+ecx*8+%08Xh]" % disp)   # the row's default
    a.raw("89 94 88 " + _le(TUNE_VALUES), "mov         dword ptr [eax+ecx*4+%08Xh],edx" % TUNE_VALUES)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "tune_defaults_next")
    # tracks 5-8 and Meisterschaft 2 are open in the tuning class from the start
    a.raw("83 88 0C FD 00 00 20", "or          dword ptr [eax+0000FD0Ch],20h")
    a.label("tune_defaults_done")
    a.raw("C3", "ret")

    # wsprintf with a format from the text file: [esp+4] = buffer, [esp+8] = text id,
    # [esp+0Ch].. = up to ten arguments (the caller removes them). ebp = tune_T.
    # Clobbers eax, ecx, edx.
    PRINTF_ARGS = 10
    last = 0x28 + 4 * (PRINTF_ARGS - 1)
    a.label("tune_printf")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    get_text("FF 74 24 28", "push        dword ptr [esp+28h]")
    for _ in range(PRINTF_ARGS):                  # the arguments, the last one first
        a.raw("FF 74 24 %02X" % last, "push        dword ptr [esp+%s]" % _imm(last))
    a.raw("50", "push        eax")                # the format
    a.raw("FF 74 24 %02X" % last, "push        dword ptr [esp+%s]" % _imm(last))              # the buffer
    t_call_import(IMP_WSPRINTF)
    a.raw("83 C4 %02X" % (4 * PRINTF_ARGS + 8), "add         esp,%s" % _imm(4 * PRINTF_ARGS + 8))
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.raw("C3", "ret")

    # Name of an own preset: the one it was given, else "Eigene N".
    # eax = slot, edx = buffer (at least 10h bytes), ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("own_name")
    t_mov("ecx", GP_POINTER)
    a.raw("50", "push        eax")
    a.raw("C1 E0 05", "shl         eax,5")
    a.raw("8D 8C 01 " + _le(OWN_BASE + OWN_NAME), "lea         ecx,[ecx+eax+%08Xh]" % (OWN_BASE + OWN_NAME))
    a.raw("58", "pop         eax")
    a.raw("80 39 00", "cmp         byte ptr [ecx],0")
    a.jcc_short("je", "own_name_default")
    a.raw("6A 10", "push        10h")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    t_call_import(IMP_LSTRCPYN)
    a.raw("C3", "ret")
    a.label("own_name_default")
    a.raw("40", "inc         eax")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_OWN_DEFAULT), "push        %s" % _imm(TXT_OWN_DEFAULT))
    a.raw("52", "push        edx")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("C3", "ret")

    # Where are the eight words of preset eax (built-in, then the own slots)? Returns
    # edi = the address, "equal" if it is an empty own slot. ebx = GameParameters, ebp = tune_T.
    a.label("tune_preset_ptr")
    a.raw("83 F8 %02X" % len(TUNE_PRESETS), "cmp         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.jcc_short("jb", "tune_preset_ptr_builtin")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("C1 E7 05", "shl         edi,5")
    disp = OWN_BASE - len(TUNE_PRESETS) * OWN_SLOT
    a.raw("8D BC 3B " + _le(disp), "lea         edi,[ebx+edi+%08Xh]" % disp)
    a.raw("66 83 7F %02X 00" % OWN_FILLED, "cmp         word ptr [edi+%s],0" % _imm(OWN_FILLED))
    a.raw("C3", "ret")
    a.label("tune_preset_ptr_builtin")
    a.raw("6B F8 %02X" % (2 * PRESET_VALUES), "imul        edi,eax,%s" % _imm(2 * PRESET_VALUES))
    a.raw("8D BC 3D " + _le(tdisp("tune_presets")), "lea         edi,[ebp+edi+%08Xh]" % tdisp("tune_presets"))
    a.raw("C3", "ret")                            # not zero: "not equal"

    # Do the preset at edi and the eight values agree? Returns "equal" if they do.
    # ebx = GameParameters. Clobbers ecx, edx.
    a.label("tune_equal")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("tune_equal_next")
    a.raw("0F B7 14 4F", "movzx       edx,word ptr [edi+ecx*2]")
    a.raw("3B 94 8B " + _le(TUNE_VALUES), "cmp         edx,dword ptr [ebx+ecx*4+%08Xh]" % TUNE_VALUES)
    a.jcc_short("jne", "tune_equal_done")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "tune_equal_next")
    a.label("tune_equal_done")                    # (after the last value the count compares "equal")
    a.raw("C3", "ret")

    # The preset at edi into the eight values. ebx = GameParameters. Clobbers eax, ecx.
    a.label("preset_load")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("preset_load_next")
    a.raw("0F B7 04 4F", "movzx       eax,word ptr [edi+ecx*2]")
    a.raw("89 84 8B " + _le(TUNE_VALUES), "mov         dword ptr [ebx+ecx*4+%08Xh],eax" % TUNE_VALUES)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "preset_load_next")
    a.raw("C3", "ret")

    # Which preset do the eight values equal? The one copied last if it still does, else the
    # first: built-in ones (0..15), then the filled own slots (16..23).
    # ebx = GameParameters, ebp = tune_T. Returns eax = its number, or -1. Clobbers ecx, edx.
    a.label("tune_match")
    a.raw("57", "push        edi")
    a.raw("8B 83 " + _le(TUNE_LAST), "mov         eax,dword ptr [ebx+%08Xh]" % TUNE_LAST)
    a.raw("83 F8 %02X" % PRESETS_ALL, "cmp         eax,%s" % _imm(PRESETS_ALL))
    a.jcc_short("jae", "tune_match_scan")
    a.call("tune_preset_ptr")
    a.jcc_short("je", "tune_match_scan")
    a.call("tune_equal")
    a.jcc_short("je", "tune_match_done")
    a.label("tune_match_scan")
    a.raw("33 C0", "xor         eax,eax")
    a.label("tune_match_next")
    a.call("tune_preset_ptr")
    a.jcc_short("je", "tune_match_skip")
    a.call("tune_equal")
    a.jcc_short("je", "tune_match_done")
    a.label("tune_match_skip")
    a.raw("40", "inc         eax")
    a.raw("83 F8 %02X" % PRESETS_ALL, "cmp         eax,%s" % _imm(PRESETS_ALL))
    a.jcc_short("jb", "tune_match_next")
    a.raw("83 C8 FF", "or          eax,0FFFFFFFFh")
    a.label("tune_match_done")
    a.raw("5F", "pop         edi")
    a.raw("C3", "ret")

    # Name for the "Vorlage" row: eax = preset number or -1 ("Ungespeichert"), edx = buffer
    # (at least 10h bytes), ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("tune_preset_name")
    a.raw("83 F8 %02X" % len(TUNE_PRESETS), "cmp         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.jcc_short("jae", "tune_preset_name_other")
    a.raw("83 F8 10", "cmp         eax,10h")
    a.jcc_short("jb", "tune_preset_name_text")
    d = TXT_TUNE_PRESET16 - 16 - TXT_TUNE_PRESET0    # presets 16..: their own range
    a.raw("05 " + _le(d), "add         eax,%s" % _imm(d))
    a.jmp_short("tune_preset_name_text")
    a.label("tune_preset_name_other")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_short("jne", "tune_preset_name_own")
    a.raw("B8 " + _le(TXT_TUNE_OWN - TXT_TUNE_PRESET0), "mov         eax,%s" % _imm(TXT_TUNE_OWN - TXT_TUNE_PRESET0))   # -> "Ungespeichert"
    a.label("tune_preset_name_text")
    a.raw("05 " + _le(TXT_TUNE_PRESET0), "add         eax,%s" % _imm(TXT_TUNE_PRESET0))
    a.raw("50", "push        eax")
    a.raw("52", "push        edx")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("C3", "ret")
    a.label("tune_preset_name_own")
    a.raw("83 E8 %02X" % len(TUNE_PRESETS), "sub         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.jmp("own_name")

    # Text of a row: the format from the text file, filled in with the value (rows 1..8) or
    # with the name of the preset that equals the values (row 0, "Vorlage").
    # eax = row, edx = buffer (40h bytes), ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("tune_text")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("8B F2", "mov         esi,edx")
    t_mov("ebx", GP_POINTER)
    a.raw("85 FF", "test        edi,edi")
    a.jcc_short("jne", "tune_text_value")
    a.raw("83 EC 20", "sub         esp,20h")      # "Vorlage: %s"
    a.call("tune_match")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_preset_name")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_TUNE_PRESET), "push        %s" % _imm(TXT_TUNE_PRESET))
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("83 C4 2C", "add         esp,2Ch")
    a.jmp_short("tune_text_done")
    a.label("tune_text_value")
    a.raw("8B 8C BB " + _le(TUNE_VALUES - 4), "mov         ecx,dword ptr [ebx+edi*4+%08Xh]" % (TUNE_VALUES - 4))
    a.raw("83 FF 01", "cmp         edi,1")
    a.jcc_short("jne", "tune_text_percent")
    a.raw("8B C1", "mov         eax,ecx")      # row 1 is in hundredths: "%d.%02d"
    a.raw("99", "cdq")
    a.raw("B9 64 00 00 00", "mov         ecx,64h")
    a.raw("F7 F9", "idiv        eax,ecx")
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    a.jmp_short("tune_text_format")
    a.label("tune_text_percent")
    a.raw("6A 00", "push        0")
    a.raw("51", "push        ecx")
    a.label("tune_text_format")
    a.raw("8D 87 " + _le(TXT_TUNE_ROW0 - 1), "lea         eax,[edi+%08Xh]" % (TXT_TUNE_ROW0 - 1))
    a.raw("83 FF %02X" % KART_ROWS, "cmp         edi,%d" % KART_ROWS)
    a.jcc_short("jbe", "tune_text_id")
    disp = TXT_TUNE_ROW8 - ROW_GRAVITY
    a.raw("8D 87 " + _le(disp), "lea         eax,[edi+%08Xh]" % disp)    # row 8: text 233
    a.raw("83 FF %02X" % ROW_GRAVITY, "cmp         edi,%d" % ROW_GRAVITY)
    a.jcc_short("jbe", "tune_text_id")
    a.raw("B8 " + _le(TXT_NEW_ROW), "mov         eax,%s" % _imm(TXT_NEW_ROW))   # row 10
    a.raw("83 FF %02X" % ROW_OPP, "cmp         edi,%d" % ROW_OPP)
    a.jcc_short("ja", "tune_text_id")
    a.raw("B8 " + _le(TXT_OPP_ROW), "mov         eax,%s" % _imm(TXT_OPP_ROW))   # row 9: "Tempo" ...
    a.raw("83 F9 %02X" % (OPP_STANDARD & 0xFF), "cmp         ecx,%s" % _imm(OPP_STANDARD))
    a.jcc_short("jne", "tune_text_id")
    a.raw("B8 " + _le(TXT_OPP_ROW_STD), "mov         eax,%s" % _imm(TXT_OPP_ROW_STD))   # ... or "Standard", its lowest step
    a.label("tune_text_id")
    a.raw("50", "push        eax")
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("83 C4 10", "add         esp,10h")
    a.label("tune_text_done")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # Text of the two upper items of the page of own presets: item 0 the slot ("Platz 3:
    # name"), item 1 its values or "(leer)". eax = item, edx = buffer (100h bytes),
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("own_text")
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    a.raw("8B FA", "mov         edi,edx")
    t_mov("ebx", GP_POINTER)
    a.raw("8B 8B " + _le(OWN_CUR), "mov         ecx,dword ptr [ebx+%08Xh]" % OWN_CUR)
    a.raw("83 E1 07", "and         ecx,7")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "own_text_values")
    a.raw("83 EC 20", "sub         esp,20h")
    a.raw("51", "push        ecx")
    a.raw("8B C1", "mov         eax,ecx")
    a.raw("8D 54 24 04", "lea         edx,[esp+4]")
    a.call("own_name")
    a.raw("59", "pop         ecx")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("41", "inc         ecx")
    a.raw("51", "push        ecx")
    a.raw("68 " + _le(TXT_OWN_SLOT), "push        %s" % _imm(TXT_OWN_SLOT))
    a.raw("57", "push        edi")
    a.call("tune_printf")
    a.raw("83 C4 30", "add         esp,30h")
    a.jmp_short("own_text_done")
    a.label("own_text_values")
    a.raw("C1 E1 05", "shl         ecx,5")
    a.raw("8D 94 0B " + _le(OWN_BASE), "lea         edx,[ebx+ecx+%08Xh]" % OWN_BASE)
    a.raw("66 83 7A %02X 00" % OWN_FILLED, "cmp         word ptr [edx+%s],0" % _imm(OWN_FILLED))
    a.jcc_short("jne", "own_text_full")
    a.raw("68 " + _le(TXT_OWN_EMPTY), "push        %s" % _imm(TXT_OWN_EMPTY))
    a.raw("57", "push        edi")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.jmp_short("own_text_done")
    a.label("own_text_full")
    a.raw("8B C7", "mov         eax,edi")
    a.call("values_text")
    a.label("own_text_done")
    a.raw("5F", "pop         edi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # The values text of an own slot (text 269, grouped "Kart" / "Welt"). edx = the
    # eight values as words, eax = buffer (OWN_VALUES_BUF bytes),
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("values_text")
    a.raw("56", "push        esi")
    a.raw("BE " + _le(TXT_OWN_VALUES), "mov         esi,%s" % _imm(TXT_OWN_VALUES))
    a.call("values_text_id")
    a.raw("5E", "pop         esi")
    a.raw("C3", "ret")
    # The same with the format esi (the pause page's, TXT_PAUSE_VALUES).
    a.label("values_text_id")
    a.raw("57", "push        edi")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("51", "push        ecx")                # (one argument more than the formats take; up to 1.9 "Tempo")
    a.raw("B9 %s" % _le(PRESET_VALUES - 1), "mov         ecx,%d" % (PRESET_VALUES - 1))
    a.label("values_text_push")                   # the percent values, the last one first
    a.raw("0F B7 04 4A", "movzx       eax,word ptr [edx+ecx*2]")
    a.raw("50", "push        eax")
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "values_text_push")
    a.raw("0F B7 02", "movzx       eax,word ptr [edx]")    # the gearing, in hundredths
    a.raw("B9 64 00 00 00", "mov         ecx,64h")
    a.raw("99", "cdq")
    a.raw("F7 F9", "idiv        eax,ecx")
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.call("tune_printf")
    n = 4 * (1 + PRESET_VALUES - 1 + 2 + 2)
    a.raw("83 C4 %02X" % n, "add         esp,%s" % _imm(n))
    a.raw("5F", "pop         edi")
    a.raw("C3", "ret")

    # The values of one group of the tuning page: eax = 0 "Kart" (seven values), 1 "Welt";
    # edx = buffer (100h bytes), ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("group_text")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("8B F2", "mov         esi,edx")
    a.raw("8B FC", "mov         edi,esp")
    t_mov("ebx", GP_POINTER)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "group_text_one")
    a.raw("B9 %s" % _le(KART_ROWS - 1), "mov         ecx,%d" % (KART_ROWS - 1))
    a.label("group_text_push")                    # the percent values, the last one first
    a.raw("FF B4 8B " + _le(TUNE_VALUES), "push        dword ptr [ebx+ecx*4+%08Xh]" % TUNE_VALUES)
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "group_text_push")
    a.raw("8B 83 " + _le(TUNE_VALUES), "mov         eax,dword ptr [ebx+%08Xh]" % TUNE_VALUES)
    a.raw("99", "cdq")
    a.raw("B9 64 00 00 00", "mov         ecx,64h")
    a.raw("F7 F9", "idiv        eax,ecx")
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_GROUP_TEXTS[0]), "push        %s" % _imm(TXT_GROUP_TEXTS[0]))
    a.jmp_short("group_text_print")
    a.label("group_text_one")                     # "Welt": value 8
    off = TUNE_VALUES + 4 * (ROW_GRAVITY - 1)
    a.raw("FF B3 " + _le(off), "push        dword ptr [ebx+%08Xh]" % off)
    a.raw("68 " + _le(TXT_GROUP_TEXTS[1]), "push        %s" % _imm(TXT_GROUP_TEXTS[1]))
    a.label("group_text_print")
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("8B E7", "mov         esp,edi")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # The two values of "Gegner" in one line ("Tempo Standard, verbessert 0"), without tags; a
    # save without the marker shows "Standard" and 0, as opp_tempo and the driver take it.
    # edx = buffer (40h bytes), ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("opp_text")
    a.raw("57", "push        edi")
    a.raw("8B FC", "mov         edi,esp")
    t_mov("eax", GP_POINTER)
    a.raw("81 B8 %s %s" % (_le(STD_MARK), _le(STD_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (STD_MARK, _imm(STD_MAGIC)))
    a.jcc_short("je", "opp_text_values")
    a.raw("6A 00", "push        0")
    a.jmp_short("opp_text_std")
    a.label("opp_text_values")
    a.raw("FF B0 " + _le(NEW_VALUE), "push        dword ptr [eax+%08Xh]" % NEW_VALUE)
    a.raw("8B 88 " + _le(OPP_VALUE), "mov         ecx,dword ptr [eax+%08Xh]" % OPP_VALUE)
    a.raw("83 F9 %02X" % (OPP_STANDARD & 0xFF), "cmp         ecx,%s" % _imm(OPP_STANDARD))
    a.jcc_short("je", "opp_text_std")
    a.raw("51", "push        ecx")
    a.raw("68 " + _le(TXT_OPP_VALUES), "push        %s" % _imm(TXT_OPP_VALUES))
    a.jmp_short("opp_text_print")
    a.label("opp_text_std")
    a.raw("68 " + _le(TXT_OPP_VALUES_STD), "push        %s" % _imm(TXT_OPP_VALUES_STD))
    a.label("opp_text_print")
    a.raw("52", "push        edx")
    a.call("tune_printf")
    a.raw("8B E7", "mov         esp,edi")
    a.raw("5F", "pop         edi")
    a.raw("C3", "ret")

    # ecx = a std::string, edx = a text: the string gets the text. Clobbers eax, ecx, edx.
    a.label("str_setc")
    a.raw("53", "push        ebx")
    a.raw("8B D9", "mov         ebx,ecx")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    a.raw("52", "push        edx")
    a.raw("8D 4C 24 04", "lea         ecx,[esp+4]")
    a.call(STR_CTOR)
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("8B CB", "mov         ecx,ebx")
    a.call(STR_ASSIGN)
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # eax = item, edx = a text, esi = menu: the item shows the text. Clobbers eax, ecx, edx.
    a.label("item_setstr")
    a.raw("6B C8 %02X" % MENU_ITEM_SIZE, "imul        ecx,eax,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("03 8E 34 01 00 00", "add         ecx,dword ptr [esi+00000134h]")
    a.raw("83 C1 08", "add         ecx,8")
    a.jmp_short("str_setc")

    # A button with a text from the text file. eax = text id, edx = y, esi = menu.
    a.label("tune_button")
    a.raw("52", "push        edx")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    get_text("50", "push        eax")
    a.raw("FF 74 24 1C", "push        dword ptr [esp+1Ch]")          # y
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_BUTTON)
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 20", "add         esp,20h")
    a.raw("C3", "ret")

    # The page title from the text file. eax = text id, esi = menu.
    a.label("tune_title")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    get_text("50", "push        eax")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(SET_TITLE)
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.raw("C3", "ret")

    # In place of the last page builder that Menu::SetPage calls (ecx = menu,
    # [esp+4] = address of the page number; the menu's own page number is still the old
    # one): builds the tuning page, the pages "Kart", "Welt" and "Gegner" and the page of own
    # presets, and adds to the main menu, the name page and the championship page.
    # Any page that is built ends a renaming on the name page.
    def limit_label(y_push_hex, y_push_text, eax_hex, eax_text, routine="tune_limit_text", size=0x100):
        """Adds the "Am Limit" label (an empty text while the values are not am Limit), or the label
        of another text routine (edx = buffer of `size` bytes, eax set by the given instruction).
        esi = menu, ebp = tune_T.
        The y is pushed after the text is made, so it must not be in eax, ecx or edx."""
        a.raw("81 EC " + _le(size), "sub         esp,%s" % _imm(size))
        a.raw("8B D4", "mov         edx,esp")
        a.raw(eax_hex, eax_text)
        a.call(routine)
        a.raw(y_push_hex, y_push_text)
        a.raw("8D 44 24 04", "lea         eax,[esp+4]")
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(ADD_LABEL)
        a.raw("81 C4 " + _le(size), "add         esp,%s" % _imm(size))

    def arrow_row(y_push_hex, y_push_text):
        """Adds an arrow item (like "Qualität") with the text at [esp]; the text buffer is 40h
        bytes at [esp], the y is pushed by the given instruction."""
        a.raw(y_push_hex, y_push_text)
        a.raw("8D 44 24 04", "lea         eax,[esp+4]")
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(ADD_BUTTON)
        a.raw("C7 00 03 00 00 00", "mov         dword ptr [eax],3")
        a.raw("83 C4 40", "add         esp,40h")

    a.label("page_build")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov("eax", GP_POINTER)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "page_build_flag")
    a.raw("83 A0 %s 00" % _le(OWN_FLAG), "and         dword ptr [eax+%08Xh],0" % OWN_FLAG)
    a.label("page_build_flag")
    a.raw("5D", "pop         ebp")
    a.raw("8B 44 24 04", "mov         eax,dword ptr [esp+4]")
    a.raw("8B 00", "mov         eax,dword ptr [eax]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "main_build")
    a.raw("83 F8 %02X" % PAGE_NAME, "cmp         eax,%s" % _imm(PAGE_NAME))
    a.jcc_near("je", "name_build")
    a.raw("83 F8 %02X" % PAGE_CH, "cmp         eax,%s" % _imm(PAGE_CH))
    a.jcc_near("je", "ch_build")
    a.raw("83 F8 %02X" % PAGE_CHL, "cmp         eax,%s" % _imm(PAGE_CHL))
    a.jcc_near("je", "chl_build")
    a.raw("83 F8 %02X" % PAGE_CONF, "cmp         eax,%s" % _imm(PAGE_CONF))
    a.jcc_near("je", "conf_build")
    for page, label in ((PAGE_HS, "hs_build"), (PAGE_STATS, "stp_build"), (PAGE_ACH, "ach_build"), (0x1B, "trophy_build")):
        a.raw("83 F8 %02X" % page, "cmp         eax,%s" % _imm(page))
        a.jcc_near("je", label)
    a.raw("83 F8 %02X" % PAGE_MODE, "cmp         eax,%s" % _imm(PAGE_MODE))
    a.jcc_near("je", "mode_build")
    a.raw("83 F8 %02X" % PAGE_CHAMP, "cmp         eax,%s" % _imm(PAGE_CHAMP))
    a.jcc_near("je", "champ_build")
    a.raw("83 F8 %02X" % PAGE_CLASS, "cmp         eax,%s" % _imm(PAGE_CLASS))
    a.jcc_near("je", "class_build")
    for page, _, _ in SUB_PAGES:
        a.raw("83 F8 %02X" % page, "cmp         eax,%s" % _imm(page))
        a.jcc_near("je", "sub_build")
    a.raw("83 F8 %02X" % PAGE_TUNING, "cmp         eax,%s" % _imm(PAGE_TUNING))
    a.jcc_near("jne", PAGE_BUILD_LAST)
    # The tuning page (1.13): the entries of PICK_ENTRIES (a name each, the one the values equal in
    # green; an empty own slot, and "Geändert" while the values equal a preset, are empty labels and
    # the own column closes up), the buttons, the headings, the values of the entry under the cursor
    # and its "Am Limit" line (empty here: pick_details fills them in), the title.
    # Frame: +0 the name (20h), +20h the text (80h), then the dwords below.
    PB_M, PB_CNT, PB_ITEM, PB_P = 0xA0, 0xA4, 0xA8, 0xAC      # tune_match; own entries shown; item; its preset
    PB = 0xB0

    def esp_rm(reg, off):                 # ModRM, SIB and disp32 of [esp+off]
        return "%02X 24 %s" % (0x84 | reg << 3, _le(off))

    pick_tab = tdisp("pick_tab")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    a.call("tune_defaults")
    t_mov("ebx", GP_POINTER)
    a.raw("81 EC " + _le(PB), "sub         esp,%s" % _imm(PB))
    a.call("tune_match")
    a.raw("89 " + esp_rm(0, PB_M), "mov         dword ptr [esp+%08Xh],eax" % PB_M)
    a.raw("33 C0", "xor         eax,eax")
    a.raw("89 " + esp_rm(0, PB_CNT), "mov         dword ptr [esp+%08Xh],eax" % PB_CNT)
    a.raw("89 " + esp_rm(0, PB_ITEM), "mov         dword ptr [esp+%08Xh],eax" % PB_ITEM)
    a.label("pick_build_entry")
    a.raw("8B " + esp_rm(1, PB_ITEM), "mov         ecx,dword ptr [esp+%08Xh]" % PB_ITEM)
    a.raw("0F B6 84 8D " + _le(pick_tab), "movzx       eax,byte ptr [ebp+ecx*4+%08Xh]" % pick_tab)
    a.raw("89 " + esp_rm(0, PB_P), "mov         dword ptr [esp+%08Xh],eax" % PB_P)
    a.raw("3D " + _le(PICK_CHANGED), "cmp         eax,%s" % _imm(PICK_CHANGED))
    a.jcc_short("jne", "pick_build_preset")
    a.raw("83 " + esp_rm(7, PB_M) + " FF", "cmp         dword ptr [esp+%08Xh],0FFFFFFFFh" % PB_M)
    a.jcc_near("jne", "pick_build_hidden")                # "Geändert" only while no preset matches
    a.raw("68 " + _le(TXT_PICK_CHANGED), "push        %s" % _imm(TXT_PICK_CHANGED))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.jmp_short("pick_build_on")
    a.label("pick_build_preset")
    a.call("tune_preset_ptr")
    a.jcc_near("je", "pick_build_hidden")                 # an empty own slot
    a.raw("8B " + esp_rm(0, PB_P), "mov         eax,dword ptr [esp+%08Xh]" % PB_P)
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_preset_name")
    a.raw("B9 " + _le(TXT_PICK), "mov         ecx,%s" % _imm(TXT_PICK))
    a.raw("8B " + esp_rm(0, PB_P), "mov         eax,dword ptr [esp+%08Xh]" % PB_P)
    a.raw("3B " + esp_rm(0, PB_M), "cmp         eax,dword ptr [esp+%08Xh]" % PB_M)
    a.jcc_short("jne", "pick_build_text")
    a.label("pick_build_on")                              # the values equal this one: green
    a.raw("B9 " + _le(TXT_PICK_ON), "mov         ecx,%s" % _imm(TXT_PICK_ON))
    a.label("pick_build_text")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("8D 44 24 28", "lea         eax,[esp+28h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("8B " + esp_rm(1, PB_ITEM), "mov         ecx,dword ptr [esp+%08Xh]" % PB_ITEM)   # its y: from the table,
    d = pick_tab + 2 & 0xFFFFFFFF
    a.raw("0F B7 84 8D " + _le(d), "movzx       eax,word ptr [ebp+ecx*4+%08Xh]" % d)    # in the own column the next row
    d = pick_tab + 1 & 0xFFFFFFFF
    a.raw("80 BC 8D %s 00" % _le(d), "cmp         byte ptr [ebp+ecx*4+%08Xh],0" % d)
    a.jcc_short("jne", "pick_build_y")
    a.raw("8B " + esp_rm(0, PB_CNT), "mov         eax,dword ptr [esp+%08Xh]" % PB_CNT)
    a.raw("6B C0 %02X" % PICK_Y_STEP, "imul        eax,eax,%s" % _imm(PICK_Y_STEP))
    a.raw("05 " + _le(PICK_Y0), "add         eax,%s" % _imm(PICK_Y0))
    a.raw("FF " + esp_rm(0, PB_CNT), "inc         dword ptr [esp+%08Xh]" % PB_CNT)
    a.label("pick_build_y")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 24", "lea         eax,[esp+24h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_BUTTON)
    a.jmp_short("pick_build_x")
    a.label("pick_build_hidden")                          # an empty label (not selectable)
    a.raw("6A 00", "push        0")
    a.raw("6A 00", "push        0")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("59", "pop         ecx")
    a.label("pick_build_x")
    a.raw("8B " + esp_rm(1, PB_ITEM), "mov         ecx,dword ptr [esp+%08Xh]" % PB_ITEM)
    a.raw("0F B6 8C 8D " + _le(d), "movzx       ecx,byte ptr [ebp+ecx*4+%08Xh]" % d)
    dx = tdisp("pick_x")
    a.raw("8B 84 8D " + _le(dx), "mov         eax,dword ptr [ebp+ecx*4+%08Xh]" % dx)
    a.call("st_last_x")
    a.raw("FF " + esp_rm(0, PB_ITEM), "inc         dword ptr [esp+%08Xh]" % PB_ITEM)
    a.raw("83 " + esp_rm(7, PB_ITEM) + " %02X" % PICK_N, "cmp         dword ptr [esp+%08Xh],%s" % (PB_ITEM, _imm(PICK_N)))
    a.jcc_near("jb", "pick_build_entry")
    a.raw("83 " + esp_rm(7, PB_CNT) + " 00", "cmp         dword ptr [esp+%08Xh],0" % PB_CNT)
    a.jcc_short("jne", "pick_build_buttons")
    a.raw("68 " + _le(TXT_PICK_NONE), "push        %s" % _imm(TXT_PICK_NONE))   # no own preset: "(leer)" in its place
    a.raw("8D 44 24 24", "lea         eax,[esp+24h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("8D 54 24 20", "lea         edx,[esp+20h]")
    a.call("item_setstr")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    bits = struct.unpack("<I", struct.pack("<f", PICK_Y0))[0]
    a.raw("C7 40 28 " + _le(bits), "mov         dword ptr [eax+28h],%s" % _imm(bits))
    a.label("pick_build_buttons")
    for text_id, x in zip((TXT_PICK_EDIT, TXT_NEXT, TXT_BACK), PICK_X_BUTTONS):
        a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
        a.raw("BA " + _le(PICK_Y_BUTTONS), "mov         edx,%s" % _imm(PICK_Y_BUTTONS))
        a.call("tune_button")
        bits = struct.unpack("<I", struct.pack("<f", x))[0]
        a.raw("B8 " + _le(bits), "mov         eax,%s" % _imm(bits))
        a.call("st_last_x")
    heads = [(PICK_Y_HEAD, x) for x in PICK_X]
    assert PICK_ITEM_VALUES == PICK_ITEM_HEADS + len(heads)
    for k, (y, x) in enumerate(heads):
        a.raw("83 EC 1C", "sub         esp,1Ch")
        get_text("68 " + _le(TXT_PICK_HEAD0 + k), "push        %s" % _imm(TXT_PICK_HEAD0 + k))
        a.raw("68 " + _le(y), "push        %s" % _imm(y))
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(ADD_LABEL)
        a.raw("8B CC", "mov         ecx,esp")
        a.call(STR_DTOR)
        a.raw("83 C4 1C", "add         esp,1Ch")
        bits = struct.unpack("<I", struct.pack("<f", x))[0]
        a.raw("B8 " + _le(bits), "mov         eax,%s" % _imm(bits))
        a.call("st_last_x")
    for y in (PICK_Y_VALUES, PICK_Y_LIMIT):               # the entry's values and "Am Limit" line
        a.raw("6A 00", "push        0")
        a.raw("68 " + _le(y), "push        %s" % _imm(y))
        a.raw("8D 44 24 04", "lea         eax,[esp+4]")
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(ADD_LABEL)
        a.raw("59", "pop         ecx")
    a.raw("B8 " + _le(TXT_TUNE_TITLE), "mov         eax,%s" % _imm(TXT_TUNE_TITLE))
    a.call("tune_title")
    # the cursor on the entry the values equal ("Geändert" if none: its byte is the low byte of -1)
    a.raw("8B " + esp_rm(0, PB_M), "mov         eax,dword ptr [esp+%08Xh]" % PB_M)
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("pick_build_find")
    a.raw("0F B6 94 8D " + _le(pick_tab), "movzx       edx,byte ptr [ebp+ecx*4+%08Xh]" % pick_tab)
    a.raw("38 C2", "cmp         dl,al")
    a.jcc_short("je", "pick_build_found")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PICK_N, "cmp         ecx,%s" % _imm(PICK_N))
    a.jcc_short("jb", "pick_build_find")
    a.raw("B9 " + _le(PICK_ITEM_NEXT), "mov         ecx,%s" % _imm(PICK_ITEM_NEXT))
    a.label("pick_build_found")
    a.raw("89 8E 48 01 00 00", "mov         dword ptr [esi+00000148h],ecx")
    t_mem("89", 1, PICK_LAST, "mov         dword ptr %s,ecx")
    a.raw("83 8B %s FF" % _le(INFO_SHOWN), "or          dword ptr [ebx+%08Xh],0FFFFFFFFh" % INFO_SHOWN)
    a.raw("81 C4 " + _le(PB), "add         esp,%s" % _imm(PB))
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The championship page, after the game built it (ecx = menu): with the tuning class unlocked
    # the championship row moves to the top and the four track rows to the right column (the
    # picture goes left in champ_rect), and the button "Gegner" (CHAMP_ITEM_OPP) and a label with
    # its two values follow as the last items. The game builds this page in every frame it shows.
    def item_float(item, field, value):           # a float of an item: +24h its x from the middle, +28h its y
        off = MENU_ITEM_SIZE * item + field
        bits = struct.unpack("<I", struct.pack("<f", value))[0]
        a.raw("C7 80 %s %s" % (_le(off), _le(bits)), "mov         dword ptr [eax+%08Xh],%s" % (off, _imm(bits)))

    # The class page, after the game built it (ecx = menu): the cursor on the class chosen last
    # (GameParameters+10h) in place of 50 cc, if its item (class + 1) is a button.
    a.label("class_build")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(PAGE_BUILD_LAST)
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call(GP_GET)
    a.raw("8B 40 10", "mov         eax,dword ptr [eax+10h]")    # the class
    a.raw("40", "inc         eax")                              # its item
    a.raw("83 F8 %02X" % (len(MENU_Y_CLASSES) + 1), "cmp         eax,%s" % _imm(len(MENU_Y_CLASSES) + 1))
    a.jcc_short("jae", "class_build_done")                      # also a class < 0
    a.raw("6B D0 %02X" % MENU_ITEM_SIZE, "imul        edx,eax,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("8B 8E 38 01 00 00", "mov         ecx,dword ptr [esi+00000138h]")
    a.raw("2B 8E 34 01 00 00", "sub         ecx,dword ptr [esi+00000134h]")
    a.raw("3B D1", "cmp         edx,ecx")
    a.jcc_short("jae", "class_build_done")                      # no such item
    a.raw("03 96 34 01 00 00", "add         edx,dword ptr [esi+00000134h]")
    a.raw("83 3A 01", "cmp         dword ptr [edx],1")
    a.jcc_short("jne", "class_build_done")                      # a locked class: a label
    a.raw("89 86 48 01 00 00", "mov         dword ptr [esi+00000148h],eax")
    a.label("class_build_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    a.label("champ_build")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(PAGE_BUILD_LAST)
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_near("je", "champ_build_done")
    a.raw("8B C3", "mov         eax,ebx")
    a.call("unlock_level")
    a.raw("83 F9 05", "cmp         ecx,5")
    a.jcc_near("jl", "champ_build_done")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    a.raw("8B 8E 38 01 00 00", "mov         ecx,dword ptr [esi+00000138h]")
    a.raw("2B C8", "sub         ecx,eax")
    a.raw("81 F9 " + _le(CHAMP_ITEMS * MENU_ITEM_SIZE), "cmp         ecx,%s" % _imm(CHAMP_ITEMS * MENU_ITEM_SIZE))
    a.jcc_near("jne", "champ_build_done")
    item_float(0, 0x28, CHAMP_Y_CHAMP)
    for k, y in enumerate(CHAMP_Y_TRACKS):        # items 1..4
        item_float(k + 1, 0x24, CHAMP_X_TRACKS)
        item_float(k + 1, 0x28, y)
    a.call("tune_defaults")
    a.raw("B8 " + _le(TXT_CHAMP_OPP), "mov         eax,%s" % _imm(TXT_CHAMP_OPP))
    a.raw("BA " + _le(CHAMP_Y_OPP), "mov         edx,%s" % _imm(CHAMP_Y_OPP))
    a.call("tune_button")
    a.raw("81 EC C0 00 00 00", "sub         esp,0C0h")       # +0 the values (40h), +40h the label's text
    a.raw("8B D4", "mov         edx,esp")
    a.call("opp_text")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_CHAMP_OPP_VALUES), "push        %s" % _imm(TXT_CHAMP_OPP_VALUES))
    a.raw("8D 44 24 48", "lea         eax,[esp+48h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("68 " + _le(CHAMP_Y_OPP_VALUES), "push        %s" % _imm(CHAMP_Y_OPP_VALUES))
    a.raw("8D 44 24 44", "lea         eax,[esp+44h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("81 C4 C0 00 00 00", "add         esp,0C0h")
    a.label("champ_build_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # In place of the four pushes of the championship page's picture (height, width, y, x; esi =
    # menu): on the left while the page has the button "Gegner", else where the game has it.
    a.label("champ_rect")
    a.raw("8B 86 38 01 00 00", "mov         eax,dword ptr [esi+00000138h]")
    a.raw("2B 86 34 01 00 00", "sub         eax,dword ptr [esi+00000134h]")
    size = (CHAMP_ITEM_OPP + 2) * MENU_ITEM_SIZE
    a.raw("3D " + _le(size), "cmp         eax,%s" % _imm(size))
    a.jcc_short("je", "champ_rect_left")
    for v in reversed(CHAMP_PICTURE_STOCK):
        bits = struct.unpack("<I", struct.pack("<f", v))[0]
        a.raw("68 " + _le(bits), "push        %s" % _imm(bits))
    a.jmp(CHAMP_RECT_BACK)
    a.label("champ_rect_left")
    for v in reversed(CHAMP_PICTURE):
        bits = struct.unpack("<I", struct.pack("<f", v))[0]
        a.raw("68 " + _le(bits), "push        %s" % _imm(bits))
    a.jmp(CHAMP_RECT_BACK)

    # The main menu: the game's page, then the patch version under the buttons. ecx = menu.
    a.label("main_build")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(PAGE_BUILD_LAST)
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov("eax", MAIN_PROGRAM)                    # only the main menu itself (a race's overlay menu
    a.raw("85 C0", "test        eax,eax")         # also goes to page 0 when it closes)
    a.jcc_near("je", "main_build_done")
    a.raw("3B 70 04", "cmp         esi,dword ptr [eax+4]")
    a.jcc_near("jne", "main_build_done")
    a.call("ch_disarm")                           # a challenge drawn before ends here
    a.raw("83 EC 1C", "sub         esp,1Ch")
    get_text("68 " + _le(TXT_VERSION), "push        %s" % _imm(TXT_VERSION))
    a.raw("68 " + _le(MAIN_Y_VERSION), "push        %s" % _imm(MAIN_Y_VERSION))
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.call("upd_start")
    t_store(UPD_SHOWN, 0)
    t_mov("eax", UPD_STATE)
    a.raw("83 F8 %02X" % UPD_NEWER, "cmp         eax,%s" % _imm(UPD_NEWER))
    a.jcc_near("jne", "main_build_done")
    a.raw("8B 86 38 01 00 00", "mov         eax,dword ptr [esi+00000138h]")   # the button's item number
    a.raw("2B 86 34 01 00 00", "sub         eax,dword ptr [esi+00000134h]")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("B9 " + _le(MENU_ITEM_SIZE), "mov         ecx,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("F7 F1", "div         eax,ecx")
    t_mem("89", 0, UPD_ITEM, "mov         dword ptr %s,eax")
    a.raw("81 EC 80 00 00 00", "sub         esp,80h")
    t_lea("eax", UPD_TAG)
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_UPD_BUTTON), "push        %s" % _imm(TXT_UPD_BUTTON))
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("68 " + _le(MAIN_Y_UPDATE), "push        %s" % _imm(MAIN_Y_UPDATE))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_BUTTON)
    a.raw("81 C4 80 00 00 00", "add         esp,80h")
    t_store(UPD_SHOWN, 1)
    a.label("main_build_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The name page (highscores, and renaming an own preset): the game's page, then the name typed
    # last goes into the field, the cursor behind it. Renaming puts the slot's name there afterwards.
    a.label("name_build")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(PAGE_BUILD_LAST)
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.call("name_prefill")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The stored name into the name field, cursor at its end (if a name was stored).
    # esi = menu, ebx = GameParameters. Clobbers eax, ecx, edx.
    a.label("name_prefill")
    a.raw("81 BB %s %s" % (_le(NAME_MARK_OFFSET), _le(NAME_MARK)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (NAME_MARK_OFFSET, _imm(NAME_MARK)))
    a.jcc_short("jne", "name_prefill_done")
    a.raw("8D 93 " + _le(NAME_OFFSET), "lea         edx,[ebx+%08Xh]" % NAME_OFFSET)
    a.raw("8D 8E 7C 01 00 00", "lea         ecx,[esi+0000017Ch]")
    a.call("str_setc")
    a.raw("8B 86 90 01 00 00", "mov         eax,dword ptr [esi+00000190h]")
    a.raw("89 86 74 01 00 00", "mov         dword ptr [esi+00000174h],eax")
    a.label("name_prefill_done")
    a.raw("C3", "ret")

    # First row and the row behind the last of a page "Kart" (rows 1..7), "Welt" (8) or
    # "Gegner" (9). ecx = page. Returns ecx, edx (0, 0 for any other page). Keeps eax.
    a.label("sub_rows")
    for page, first, end in SUB_PAGES:
        a.raw("83 F9 %02X" % page, "cmp         ecx,%s" % _imm(page))
        a.jcc_short("jne", "sub_rows_%X" % page)
        a.raw("B9 " + _le(first), "mov         ecx,%s" % _imm(first))
        a.raw("BA " + _le(end), "mov         edx,%s" % _imm(end))
        a.raw("C3", "ret")
        a.label("sub_rows_%X" % page)
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("C3", "ret")

    X_VALUES, X_NAMES = (struct.unpack("<I", struct.pack("<f", x))[0] for x in (TUNE_X_VALUES, TUNE_X_NAMES))

    # The text "Name: value" at edx becomes "value" (from behind the first ": "). Clobbers eax, ecx, edx.
    a.label("tune_cut_value")
    a.raw("8B CA", "mov         ecx,edx")
    a.label("tune_cut_value_find")
    a.raw("8A 01", "mov         al,byte ptr [ecx]")
    a.raw("84 C0", "test        al,al")
    a.jcc_short("je", "tune_cut_value_done")
    a.raw("41", "inc         ecx")
    a.raw("3C 3A", "cmp         al,3Ah")
    a.jcc_short("jne", "tune_cut_value_find")
    a.raw("80 39 20", "cmp         byte ptr [ecx],20h")
    a.jcc_short("jne", "tune_cut_value_copy")
    a.raw("41", "inc         ecx")
    a.label("tune_cut_value_copy")
    a.raw("8A 01", "mov         al,byte ptr [ecx]")
    a.raw("88 02", "mov         byte ptr [edx],al")
    a.raw("41", "inc         ecx")
    a.raw("42", "inc         edx")
    a.raw("84 C0", "test        al,al")
    a.jcc_short("jne", "tune_cut_value_copy")
    a.label("tune_cut_value_done")
    a.raw("C3", "ret")

    # The edit page (1Fh, "Kart": the eight values since 1.13) and the page "Gegner": one arrow item
    # per row (its value, right of the middle), then the buttons (the edit page: Speichern,
    # Umbenennen, Löschen, Zurücksetzen, Zurück in one row; "Gegner": Zurück), the "Am Limit" line,
    # the explanation of the selected row, one label per row (its name, right-aligned up to the
    # middle), on the edit page the captions "Kart" and "Welt", and the title. eax = the page.
    a.label("sub_build")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.raw("8B D8", "mov         ebx,eax")
    a.call("tune_base")
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    a.call("tune_defaults")
    a.raw("8B CB", "mov         ecx,ebx")
    a.call("sub_rows")
    a.raw("8B F9", "mov         edi,ecx")
    a.label("sub_build_row")
    a.raw("83 EC 40", "sub         esp,40h")
    a.raw("8B C7", "mov         eax,edi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_text")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_cut_value")
    a.raw("8B CB", "mov         ecx,ebx")      # y of the n-th row of the page
    a.call("sub_rows")
    a.raw("8B C7", "mov         eax,edi")
    a.raw("2B C1", "sub         eax,ecx")
    a.call("sub_y")
    arrow_row("50", "push        eax")
    a.raw("B8 " + _le(X_VALUES), "mov         eax,%s" % _imm(X_VALUES))
    a.call("st_last_x")
    a.raw("47", "inc         edi")
    a.raw("8B CB", "mov         ecx,ebx")
    a.call("sub_rows")
    a.raw("3B FA", "cmp         edi,edx")
    a.jcc_short("jb", "sub_build_row")
    a.raw("83 FB %02X" % PAGE_KART, "cmp         ebx,%s" % _imm(PAGE_KART))
    a.jcc_near("jne", "sub_build_back")
    a.call("edit_own")                            # the edit page's buttons: an own preset has five
    a.raw("8B F8", "mov         edi,eax")
    assert (EDIT_ITEM_SAVE, EDIT_ITEM_BACK) == (ROW_GRAVITY, ROW_GRAVITY + len(EDIT_BUTTONS) - 1)
    for k, (text, (x_own, y_own), builtin) in enumerate(EDIT_BUTTONS):
        if builtin is None:
            a.raw("85 FF", "test        edi,edi")
            a.jcc_short("jns", "sub_build_btn%d" % k)
            a.raw("6A 00", "push        0")       # a built-in preset: an empty label in its place
            a.raw("6A 00", "push        0")
            a.raw("8D 44 24 04", "lea         eax,[esp+4]")
            a.raw("50", "push        eax")
            a.raw("8B CE", "mov         ecx,esi")
            a.call(ADD_LABEL)
            a.raw("59", "pop         ecx")
            a.jmp_short("sub_build_btn%d_done" % k)
            a.label("sub_build_btn%d" % k)
            x_builtin, y_builtin = x_own, y_own
        else:
            x_builtin, y_builtin = builtin
        a.raw("B8 " + _le(TXT_EDIT_BUTTON0 + text), "mov         eax,%s" % _imm(TXT_EDIT_BUTTON0 + text))
        a.raw("BA " + _le(y_own), "mov         edx,%s" % _imm(y_own))
        if y_builtin != y_own:
            a.raw("85 FF", "test        edi,edi")
            a.jcc_short("jns", "sub_build_btn%d_y" % k)
            a.raw("BA " + _le(y_builtin), "mov         edx,%s" % _imm(y_builtin))
            a.label("sub_build_btn%d_y" % k)
        a.call("tune_button")
        bits_own, bits_builtin = (struct.unpack("<I", struct.pack("<f", x))[0] for x in (x_own, x_builtin))
        a.raw("B8 " + _le(bits_own), "mov         eax,%s" % _imm(bits_own))
        if bits_builtin != bits_own:
            a.raw("85 FF", "test        edi,edi")
            a.jcc_short("jns", "sub_build_btn%d_x" % k)
            a.raw("B8 " + _le(bits_builtin), "mov         eax,%s" % _imm(bits_builtin))
            a.label("sub_build_btn%d_x" % k)
        a.call("st_last_x")
        a.label("sub_build_btn%d_done" % k)
    a.raw("BF " + _le(TUNE_Y_LIMIT["kart"]), "mov         edi,%s" % _imm(TUNE_Y_LIMIT["kart"]))   # (the text routine clobbers eax)
    a.jmp_short("sub_build_limit")
    a.label("sub_build_back")
    a.raw("B8 " + _le(TXT_BACK), "mov         eax,%s" % _imm(TXT_BACK))
    a.raw("BA " + _le(TUNE_Y_BACK), "mov         edx,%s" % _imm(TUNE_Y_BACK))
    a.call("tune_button")
    a.raw("BF " + _le(TUNE_Y_LIMIT["opp"]), "mov         edi,%s" % _imm(TUNE_Y_LIMIT["opp"]))
    a.label("sub_build_limit")
    limit_label("57", "push        edi", "8B C3", "mov         eax,ebx")   # behind the buttons
    # the explanation of the selected row: empty here, page_update fills it in
    a.raw("BF " + _le(TUNE_Y_INFO["kart"]), "mov         edi,%s" % _imm(TUNE_Y_INFO["kart"]))
    a.raw("83 FB %02X" % PAGE_KART, "cmp         ebx,%s" % _imm(PAGE_KART))
    a.jcc_short("je", "sub_build_info")
    a.raw("BF " + _le(TUNE_Y_INFO["opp"]), "mov         edi,%s" % _imm(TUNE_Y_INFO["opp"]))
    a.label("sub_build_info")
    a.raw("6A 00", "push        0")
    a.raw("57", "push        edi")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("59", "pop         ecx")
    # the names of the rows: empty labels here, tune_names fills them in (as the explanation)
    a.raw("8B CB", "mov         ecx,ebx")
    a.call("sub_rows")
    a.raw("8B F9", "mov         edi,ecx")
    a.raw("33 C0", "xor         eax,eax")
    a.label("sub_build_name")
    a.raw("6A 00", "push        0")
    a.raw("50", "push        eax")
    a.call("sub_y")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("B8 " + _le(X_NAMES), "mov         eax,%s" % _imm(X_NAMES))
    a.call("st_last_x")
    a.raw("58", "pop         eax")
    a.raw("59", "pop         ecx")
    a.raw("40", "inc         eax")
    a.raw("47", "inc         edi")
    a.raw("8B CB", "mov         ecx,ebx")
    a.call("sub_rows")
    a.raw("3B FA", "cmp         edi,edx")
    a.jcc_short("jb", "sub_build_name")
    t_mov("eax", GP_POINTER)
    a.raw("83 88 %s FF" % _le(INFO_SHOWN), "or          dword ptr [eax+%08Xh],0FFFFFFFFh" % INFO_SHOWN)
    a.raw("83 FB %02X" % PAGE_KART, "cmp         ebx,%s" % _imm(PAGE_KART))
    a.jcc_near("jne", "sub_build_opp_title")
    for k, n in enumerate((0, ROW_GRAVITY - 1)):          # the captions "Kart", "Welt" beside their first rows
        a.raw("83 EC 1C", "sub         esp,1Ch")
        get_text("68 " + _le(TXT_EDIT_CAPTION0 + k), "push        %s" % _imm(TXT_EDIT_CAPTION0 + k))
        y = EDIT_Y0 + EDIT_Y_STEP * n + (EDIT_Y_GAP if n == ROW_GRAVITY - 1 else 0) + 6
        a.raw("68 " + _le(y), "push        %s" % _imm(y))
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(ADD_LABEL)
        a.raw("8B CC", "mov         ecx,esp")
        a.call(STR_DTOR)
        a.raw("83 C4 1C", "add         esp,1Ch")
        bits = struct.unpack("<I", struct.pack("<f", EDIT_X_CAPTION))[0]
        a.raw("B8 " + _le(bits), "mov         eax,%s" % _imm(bits))
        a.call("st_last_x")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")      # the title: "<preset>"
    a.raw("8B D4", "mov         edx,esp")
    a.call("edit_title_text")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(SET_TITLE)
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.jmp_short("sub_build_done")
    a.label("sub_build_opp_title")
    a.raw("B8 " + _le(TXT_OPP_TITLE), "mov         eax,%s" % _imm(TXT_OPP_TITLE))
    a.call("tune_title")
    a.label("sub_build_done")
    a.raw("C7 86 48 01 00 00 00 00 00 00", "mov         dword ptr [esi+00000148h],0")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The y of row n of page ebx (the edit page a little closer, with a gap before "Schwerkraft").
    # Returns eax. Keeps the other registers.
    a.label("sub_y")
    a.raw("83 FB %02X" % PAGE_KART, "cmp         ebx,%s" % _imm(PAGE_KART))
    a.jcc_short("je", "sub_y_edit")
    a.raw("6B C0 %02X" % TUNE_Y_STEP, "imul        eax,eax,%s" % _imm(TUNE_Y_STEP))
    a.raw("05 " + _le(TUNE_Y0), "add         eax,%s" % _imm(TUNE_Y0))
    a.raw("C3", "ret")
    a.label("sub_y_edit")
    a.raw("83 F8 %02X" % (ROW_GRAVITY - 1), "cmp         eax,%s" % _imm(ROW_GRAVITY - 1))
    a.jcc_short("jb", "sub_y_kart")
    a.raw("6B C0 %02X" % EDIT_Y_STEP, "imul        eax,eax,%s" % _imm(EDIT_Y_STEP))
    a.raw("05 " + _le(EDIT_Y0 + EDIT_Y_GAP), "add         eax,%s" % _imm(EDIT_Y0 + EDIT_Y_GAP))
    a.raw("C3", "ret")
    a.label("sub_y_kart")
    a.raw("6B C0 %02X" % EDIT_Y_STEP, "imul        eax,eax,%s" % _imm(EDIT_Y_STEP))
    a.raw("05 " + _le(EDIT_Y0), "add         eax,%s" % _imm(EDIT_Y0))
    a.raw("C3", "ret")

    # Do the values come from an own preset (TUNE_LAST a filled slot)? Returns eax = the slot, or
    # -1, and the flags of test eax,eax. ebp = tune_T. Clobbers ecx.
    a.label("edit_own")
    a.raw("53", "push        ebx")
    t_mov("ebx", GP_POINTER)
    a.raw("8B 83 " + _le(TUNE_LAST), "mov         eax,dword ptr [ebx+%08Xh]" % TUNE_LAST)
    a.raw("83 E8 %02X" % len(TUNE_PRESETS), "sub         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.raw("83 F8 %02X" % OWN_SLOTS, "cmp         eax,%s" % _imm(OWN_SLOTS))
    a.jcc_short("jae", "edit_own_none")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("C1 E1 05", "shl         ecx,5")
    a.raw("66 83 BC 0B %s 00" % _le(OWN_BASE + OWN_FILLED), "cmp         word ptr [ebx+ecx+%08Xh],0" % (OWN_BASE + OWN_FILLED))
    a.jcc_short("jne", "edit_own_done")
    a.label("edit_own_none")
    a.raw("83 C8 FF", "or          eax,0FFFFFFFFh")
    a.label("edit_own_done")
    a.raw("5B", "pop         ebx")
    a.raw("85 C0", "test        eax,eax")
    a.raw("C3", "ret")

    # The edit page's title: "<the preset the values equal>", or the one they came from
    # with "(geändert)". edx = buffer (100h bytes), ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("edit_title_text")
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    a.raw("8B FA", "mov         edi,edx")
    t_mov("ebx", GP_POINTER)
    a.raw("83 EC 60", "sub         esp,60h")      # +0 the name (20h), +20h with "(geändert)" (40h)
    a.call("tune_match")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("js", "edit_title_changed")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_preset_name")
    a.raw("8B C4", "mov         eax,esp")
    a.jmp_short("edit_title_print")
    a.label("edit_title_changed")
    a.raw("8B 83 " + _le(TUNE_LAST), "mov         eax,dword ptr [ebx+%08Xh]" % TUNE_LAST)
    a.raw("83 F8 %02X" % PRESETS_ALL, "cmp         eax,%s" % _imm(PRESETS_ALL))
    a.jcc_short("jb", "edit_title_base")
    a.raw("B8 " + _le(TUNE_PRESET_DEFAULT), "mov         eax,%s" % _imm(TUNE_PRESET_DEFAULT))
    a.label("edit_title_base")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_preset_name")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_EDIT_CHANGED), "push        %s" % _imm(TXT_EDIT_CHANGED))
    a.raw("8D 44 24 28", "lea         eax,[esp+28h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("8D 44 24 20", "lea         eax,[esp+20h]")
    a.label("edit_title_print")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_EDIT_TITLE), "push        %s" % _imm(TXT_EDIT_TITLE))
    a.raw("57", "push        edi")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("83 C4 60", "add         esp,60h")
    a.raw("5F", "pop         edi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # The pause page, after the game built it (esi = menu): a line with the class and the 60 FPS
    # switch, in the tuning class with the preset the values match, and then the values. In a
    # race with opponents the two values of "Gegner" follow the top speed, in every class.
    # Stack: +0 class name, +20h "An"/"Aus", +40h preset name, +60h the line (tuning class),
    # +160h the eight values (words in the tuning class, else dwords), +180h the values text
    # (tuning class) or the line with the top speed (the others), up to the end of the frame.
    a.label("pause_info")
    a.raw("C7 86 44 01 00 00 FF FF FF FF", "mov         dword ptr [esi+00000144h],0FFFFFFFFh")   # displaced
    a.raw("60", "pushad")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.raw("81 EC " + _le(PAUSE_FRAME), "sub         esp,%s" % _imm(PAUSE_FRAME))
    disp = tdisp(CH_ACTIVE)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_near("jne", "pause_ch")                 # a challenge: its own lines
    a.raw("8B 4B 10", "mov         ecx,dword ptr [ebx+10h]")                     # the class
    a.raw("81 C1 " + _le(TXT_CLASS0), "add         ecx,%s" % _imm(TXT_CLASS0))
    a.raw("51", "push        ecx")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("8B 43 %02X" % PHYS_FLAG_OFFSET, "mov         eax,dword ptr [ebx+%s]" % _imm(PHYS_FLAG_OFFSET))
    a.raw("C1 E8 08", "shr         eax,8")
    a.raw("3D " + _le(PHYS_MAGIC), "cmp         eax,%s" % _imm(PHYS_MAGIC))
    a.raw("0F 94 C0", "sete        al")
    a.raw("0F B6 C0", "movzx       eax,al")
    a.raw("05 " + _le(TXT_PHYS_OFF), "add         eax,%s" % _imm(TXT_PHYS_OFF))
    a.raw("50", "push        eax")
    a.raw("8D 44 24 24", "lea         eax,[esp+24h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_near("jne", "pause_info_plain")
    a.call("tune_match")
    a.raw("8D 54 24 40", "lea         edx,[esp+40h]")
    a.call("tune_preset_name")
    a.raw("8D 44 24 20", "lea         eax,[esp+20h]")                      # "An" / "Aus"
    a.raw("50", "push        eax")
    a.raw("8D 44 24 44", "lea         eax,[esp+44h]")                      # the preset
    a.raw("50", "push        eax")
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")                        # the class
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_PAUSE_TUNING), "push        %s" % _imm(TXT_PAUSE_TUNING))
    a.raw("8D 44 24 70", "lea         eax,[esp+70h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 14", "add         esp,14h")
    a.raw("68 " + _le(PAUSE_Y_HEAD), "push        %s" % _imm(PAUSE_Y_HEAD))
    a.raw("8D 44 24 64", "lea         eax,[esp+64h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("pause_info_words")
    a.raw("8B 84 8B " + _le(TUNE_VALUES), "mov         eax,dword ptr [ebx+ecx*4+%08Xh]" % TUNE_VALUES)
    a.raw("66 89 84 4C 60 01 00 00", "mov         word ptr [esp+ecx*2+00000160h],ax")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "pause_info_words")
    a.raw("8D 94 24 60 01 00 00", "lea         edx,[esp+00000160h]")
    a.raw("8D 84 24 80 01 00 00", "lea         eax,[esp+00000180h]")
    a.raw("56", "push        esi")
    a.raw("BE " + _le(TXT_PAUSE_VALUES), "mov         esi,%s" % _imm(TXT_PAUSE_VALUES))
    a.call("values_text_id")
    a.raw("5E", "pop         esi")
    a.raw("8D BC 24 80 01 00 00", "lea         edi,[esp+00000180h]")
    a.raw("8D 93 " + _le(TUNE_VALUES), "lea         edx,[ebx+%08Xh]" % TUNE_VALUES)
    a.raw("B8 " + _le(TXT_TOP_PAUSE[0]), "mov         eax,%s" % _imm(TXT_TOP_PAUSE[0]))
    a.call("top_text_pause")
    a.raw("B8 " + _le(TXT_PAUSE_OPP[0]), "mov         eax,%s" % _imm(TXT_PAUSE_OPP[0]))
    a.call("pause_opp")
    a.raw("68 " + _le(PAUSE_Y_VALUES), "push        %s" % _imm(PAUSE_Y_VALUES))
    a.raw("8D 84 24 84 01 00 00", "lea         eax,[esp+00000184h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.jmp("pause_info_done")
    a.label("pause_info_plain")
    a.raw("8D 44 24 20", "lea         eax,[esp+20h]")                      # "An" / "Aus"
    a.raw("50", "push        eax")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")                        # the class
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_PAUSE_PLAIN), "push        %s" % _imm(TXT_PAUSE_PLAIN))
    a.raw("8D 84 24 8C 01 00 00", "lea         eax,[esp+0000018Ch]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 10", "add         esp,10h")
    # the top speed of a stock class: the built-in preset of the same number holds its values
    assert all(TUNE_PRESETS[n][1][0] == round(100 * f) for n, f in enumerate((0.9, 1.1, 1.3)))
    assert PRESET_VALUES == 8
    a.raw("8B 4B 10", "mov         ecx,dword ptr [ebx+10h]")
    a.raw("C1 E1 04", "shl         ecx,4")
    t_lea("edx", "tune_presets")
    a.raw("03 D1", "add         edx,ecx")
    a.raw("B9 " + _le(PRESET_VALUES - 1), "mov         ecx,%d" % (PRESET_VALUES - 1))
    a.label("pause_info_class_values")
    a.raw("0F BF 04 4A", "movsx       eax,word ptr [edx+ecx*2]")
    a.raw("89 84 8C 60 01 00 00", "mov         dword ptr [esp+ecx*4+00000160h],eax")
    a.raw("49", "dec         ecx")
    a.jcc_short("jns", "pause_info_class_values")
    a.raw("8D BC 24 80 01 00 00", "lea         edi,[esp+00000180h]")
    a.raw("8D 94 24 60 01 00 00", "lea         edx,[esp+00000160h]")
    a.raw("B8 " + _le(TXT_TOP_PAUSE[1]), "mov         eax,%s" % _imm(TXT_TOP_PAUSE[1]))
    a.call("top_text_pause")
    a.raw("B8 " + _le(TXT_PAUSE_OPP[1]), "mov         eax,%s" % _imm(TXT_PAUSE_OPP[1]))
    a.call("pause_opp")
    a.raw("68 " + _le(PAUSE_Y_HEAD), "push        %s" % _imm(PAUSE_Y_HEAD))
    a.raw("8D 84 24 84 01 00 00", "lea         eax,[esp+00000184h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.label("pause_info_done")
    a.raw("81 C4 " + _le(PAUSE_FRAME), "add         esp,%s" % _imm(PAUSE_FRAME))
    a.raw("61", "popad")
    a.jmp(PAUSE_PAGE_DONE)

    # Appends the two values of "Gegner" to the text at edi, with the format eax (one %s). Not
    # in a time trial or a duel (no computer karts). ebx = GameParameters, ebp = tune_T. Clobbers
    # eax, ecx, edx.
    a.label("pause_opp")
    a.raw("83 7B 1C 00", "cmp         dword ptr [ebx+1Ch],0")
    a.jcc_short("je", "pause_opp_done")
    a.raw("83 7B 1C 02", "cmp         dword ptr [ebx+1Ch],2")
    a.jcc_short("je", "pause_opp_done")
    a.raw("83 EC 40", "sub         esp,40h")
    a.raw("50", "push        eax")
    a.raw("8D 54 24 04", "lea         edx,[esp+4]")
    a.call("opp_text")
    a.raw("59", "pop         ecx")                # the format
    a.raw("8B C4", "mov         eax,esp")          # its argument
    a.raw("8B D7", "mov         edx,edi")
    a.call("top_text_end")
    a.raw("83 C4 40", "add         esp,40h")
    a.label("pause_opp_done")
    a.raw("C3", "ret")

    # Was the action pressed in this frame? eax = its name. Returns "equal" if it was.
    a.label("tune_pressed")
    a.raw("50", "push        eax")
    a.call(INPUT_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(INPUT_READ)
    a.raw("D9 EE", "fldz")
    a.raw("DA E9", "fucompp")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 40", "test        ah,40h")       # C3: the value is zero, not pressed
    a.raw("C3", "ret")

    # Is the set of values "am Limit"? ebx = GameParameters, ebp = tune_T. Returns eax = the text
    # id of the line (TXT_LIMIT, TXT_LIMIT_LOW or TXT_LIMIT_OVER), ecx = risk, edx = challenge. Adds up the points of every channel from tune_limit_tab (one entry of
    # len(LIMIT_CHANNELS) signed bytes per grid step of a row, the row's block found through
    # tune_limit_rows: word last step, word offset), then the pairs; see LIMIT_POINTS. Clobbers ecx, edx.
    NCH = len(LIMIT_CHANNELS)

    def esp_ref(c):
        return "[esp]" if c == 0 else "[esp+%s]" % _imm(4 * c)

    def esp_modrm(reg, c):             # ModRM (+SIB, disp8) of [esp+4c] with the given reg field
        return ("%02X 24" % (0x04 | reg << 3)) if c == 0 else ("%02X 24 %02X" % (0x44 | reg << 3, 4 * c))
    a.label("tune_limit")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("83 EC %02X" % (4 * NCH), "sub         esp,%s" % _imm(4 * NCH))
    a.raw("33 C0", "xor         eax,eax")
    for c in range(NCH):
        a.raw("89 " + esp_modrm(0, c), "mov         dword ptr %s,eax" % esp_ref(c))
    a.raw("33 FF", "xor         edi,edi")                            # the row
    a.label("tune_limit_row")
    t_lea("esi", "tune_rows")
    a.raw("0F BF 04 FE", "movsx       eax,word ptr [esi+edi*8]")     # minimum
    a.raw("8B 8C BB " + _le(TUNE_VALUES), "mov         ecx,dword ptr [ebx+edi*4+%08Xh]" % TUNE_VALUES)
    a.raw("2B C8", "sub         ecx,eax")
    a.jcc_short("jge", "tune_limit_pos")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("tune_limit_pos")
    a.raw("8B C1", "mov         eax,ecx")
    a.raw("99", "cdq")
    a.raw("0F BF 4C FE 04", "movsx       ecx,word ptr [esi+edi*8+4]")   # step
    a.raw("F7 F9", "idiv        eax,ecx")
    t_lea("esi", "tune_limit_rows")
    a.raw("0F B7 0C BE", "movzx       ecx,word ptr [esi+edi*4]")     # the row's last step
    a.raw("3B C1", "cmp         eax,ecx")
    a.jcc_short("jle", "tune_limit_step")
    a.raw("8B C1", "mov         eax,ecx")
    a.label("tune_limit_step")
    a.raw("6B C0 %02X" % NCH, "imul        eax,eax,%s" % _imm(NCH))
    a.raw("0F B7 4C BE 02", "movzx       ecx,word ptr [esi+edi*4+2]")   # the row's block
    a.raw("03 C1", "add         eax,ecx")
    t_lea("esi", "tune_limit_tab")
    a.raw("03 F0", "add         esi,eax")
    for c in range(NCH):
        if c:
            a.raw("0F BE 46 %02X" % c, "movsx       eax,byte ptr [esi+%s]" % _imm(c))
        else:
            a.raw("0F BE 06", "movsx       eax,byte ptr [esi]")
        a.raw("01 " + esp_modrm(0, c), "add         dword ptr %s,eax" % esp_ref(c))
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % PRESET_VALUES, "cmp         edi,%s" % _imm(PRESET_VALUES))
    a.jcc_short("jl", "tune_limit_row")
    for n, (pa, pb, shift) in enumerate(LIMIT_PAIRS):
        ca, cb = LIMIT_CHANNELS.index(pa), LIMIT_CHANNELS.index(pb)
        a.raw("8B " + esp_modrm(0, ca), "mov         eax,dword ptr %s" % esp_ref(ca))
        a.raw("85 C0", "test        eax,eax")
        a.jcc_short("jle", "tune_limit_pair%d" % n)
        a.raw("8B " + esp_modrm(1, cb), "mov         ecx,dword ptr %s" % esp_ref(cb))   # may be negative
        a.raw("0F AF C1", "imul        eax,ecx")
        a.raw("C1 F8 %02X" % shift, "sar         eax,%s" % _imm(shift))
        a.raw("01 04 24", "add         dword ptr [esp],eax")
        a.label("tune_limit_pair%d" % n)
    assert LIMIT_CHANNELS[:2] == ("risk", "push")
    assert all(-128 <= x <= 127 for x in (LIMIT_PUSH_MIN, LIMIT_RISK_HARD, LIMIT_RISK_MAX))
    a.raw("8B 0C 24", "mov         ecx,dword ptr [esp]")
    a.raw("8B 54 24 04", "mov         edx,dword ptr [esp+4]")
    a.raw("B8 " + _le(TXT_LIMIT_OVER), "mov         eax,%s" % _imm(TXT_LIMIT_OVER))
    a.raw("83 F9 %02X" % (LIMIT_RISK_MAX & 0xFF), "cmp         ecx,%s" % _imm(LIMIT_RISK_MAX))
    a.jcc_short("jge", "tune_limit_done")
    a.raw("B8 " + _le(TXT_LIMIT_LOW), "mov         eax,%s" % _imm(TXT_LIMIT_LOW))
    a.raw("83 FA %02X" % (LIMIT_PUSH_MIN & 0xFF), "cmp         edx,%s" % _imm(LIMIT_PUSH_MIN))
    a.jcc_short("jl", "tune_limit_done")
    a.raw("B8 " + _le(TXT_LIMIT[0]), "mov         eax,%s" % _imm(TXT_LIMIT[0]))
    a.raw("83 F9 %02X" % (LIMIT_RISK_HARD & 0xFF), "cmp         ecx,%s" % _imm(LIMIT_RISK_HARD))
    a.jcc_short("jl", "tune_limit_done")
    a.raw("B8 " + _le(TXT_LIMIT[1]), "mov         eax,%s" % _imm(TXT_LIMIT[1]))
    a.label("tune_limit_done")
    a.raw("83 C4 %02X" % (4 * NCH), "add         esp,%s" % _imm(4 * NCH))
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("C3", "ret")

    # The "Am Limit" line's text (the same on the tuning pages, empty on "Gegner") with the
    # challenge and risk points (shown from 0 up). eax = the page, edx = buffer (100h bytes),
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("tune_limit_text")
    a.raw("83 F8 %02X" % PAGE_OPP, "cmp         eax,%s" % _imm(PAGE_OPP))
    a.jcc_short("jne", "tune_limit_text_go")
    a.raw("C6 02 00", "mov         byte ptr [edx],0")
    a.raw("C3", "ret")
    a.label("tune_limit_text_go")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("8B F2", "mov         esi,edx")
    t_mov("ebx", GP_POINTER)
    a.call("tune_limit")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("jge", "tune_limit_text_risk")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("tune_limit_text_risk")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("jge", "tune_limit_text_push")
    a.raw("33 D2", "xor         edx,edx")
    a.label("tune_limit_text_push")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    a.raw("56", "push        esi")
    a.call("tune_printf")
    a.raw("83 C4 10", "add         esp,10h")
    a.raw("57", "push        edi")
    a.raw("8B FE", "mov         edi,esi")
    a.raw("8D 93 " + _le(TUNE_VALUES), "lea         edx,[ebx+%08Xh]" % TUNE_VALUES)
    a.raw("B8 " + _le(TXT_TOP), "mov         eax,%s" % _imm(TXT_TOP))
    a.call("top_text")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # Appends the top speed to a text: eax = text id of the format (one %d, km/h), edx = the
    # values (dwords, as at GameParameters+TUNE_VALUES), edi = the text, ebx = GameParameters,
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("top_text")
    a.raw("50", "push        eax")
    a.call("tune_top")
    a.label("top_text_have")
    a.raw("59", "pop         ecx")
    a.raw("8B D7", "mov         edx,edi")
    a.label("top_text_end")
    a.raw("80 3A 00", "cmp         byte ptr [edx],0")
    a.jcc_short("je", "top_text_print")
    a.raw("42", "inc         edx")
    a.jmp_short("top_text_end")
    a.label("top_text_print")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("C3", "ret")

    # The same for the pause page: with the switch "60-FPS-Fahrphysik" off, TOP_OFF_PCT percent
    # of it (the top speed at 200 FPS). ebx = GameParameters.
    a.label("top_text_pause")
    a.raw("50", "push        eax")
    a.call("tune_top")
    a.raw("8B 4B %02X" % PHYS_FLAG_OFFSET, "mov         ecx,dword ptr [ebx+%s]" % _imm(PHYS_FLAG_OFFSET))
    a.raw("C1 E9 08", "shr         ecx,8")
    a.raw("81 F9 " + _le(PHYS_MAGIC), "cmp         ecx,%s" % _imm(PHYS_MAGIC))
    a.jcc_short("je", "top_text_have")
    a.raw("6B C0 %02X" % TOP_OFF_PCT, "imul        eax,eax,%s" % _imm(TOP_OFF_PCT))
    a.raw("83 C0 32", "add         eax,32h")
    a.raw("99", "cdq")
    a.raw("B9 64 00 00 00", "mov         ecx,64h")
    a.raw("F7 F9", "idiv        eax,ecx")
    a.jmp_short("top_text_have")

    # Top speed in km/h of a set of values for player 1's character; the model and its numbers
    # are at TOP_CHARS, top_speed() is the same in Python. edx = the values (dwords), ebx =
    # GameParameters, ebp = tune_T. Returns eax. Clobbers ecx, edx.
    # Locals: +4 Gewicht, +8 mass, +0Ch rpm per unit/s, +10h high and +14h low end of the
    # bisection, +18h drive per torque, +1Ch largest drive, +20h speed limit of the downforce,
    # +24h load above the chassis' limit at speed 0, +28h rubbing, +2Ch speed, +30h scratch.
    def c_disp(name):
        return tdisp("top_consts") + 4 * TOP_CONSTS.index(name) & 0xFFFFFFFF

    def fc(op, name):                            # x87 op with a constant of top_consts
        modrm = {"fld": ("D9", 0x85), "fmul": ("D8", 0x8D), "fadd": ("D8", 0x85), "fsub": ("D8", 0xA5),
                 "fsubr": ("D8", 0xAD), "fdivr": ("D8", 0xBD), "fcom": ("D8", 0x95)}[op]
        d = c_disp(name)
        a.raw("%s %02X %s" % (modrm[0], modrm[1], _le(d)), "%-11s dword ptr [ebp+%08Xh]" % (op, d))

    def fl(op, off):                             # x87 op with a local [esp+off]
        modrm = {"fld": ("D9", 0x44), "fstp": ("D9", 0x5C), "fst": ("D9", 0x54), "fmul": ("D8", 0x4C),
                 "fadd": ("D8", 0x44), "fdiv": ("D8", 0x74), "fcom": ("D8", 0x54)}[op]
        a.raw("%s %02X 24 %02X" % (modrm[0], modrm[1], off), "%-11s dword ptr [esp+%s]" % (op, _imm(off)))

    def fmin(kind, ref, label):                  # st0 = min(st0, operand)
        (fc if kind == "c" else fl)("fcom", ref)
        a.raw("DF E0", "fnstsw      ax")
        a.raw("F6 C4 41", "test        ah,41h")
        a.jcc_short("jne", label)                # not above it (or not a number): keep
        a.raw("DD D8", "fstp        st(0)")
        (fc if kind == "c" else fl)("fld", ref)
        a.label(label)

    chars = tdisp("top_chars")
    a.label("tune_top")
    a.raw("83 EC 34", "sub         esp,34h")
    a.raw("DB 42 0C", "fild        dword ptr [edx+0Ch]")         # Gewicht
    fc("fmul", "hundredth")
    fl("fstp", 0x04)
    a.raw("8B 4B 58", "mov         ecx,dword ptr [ebx+58h]")      # player 1's character
    a.raw("83 F9 %02X" % (len(TOP_CHARS) - 1), "cmp         ecx,%d" % (len(TOP_CHARS) - 1))
    a.jcc_short("jbe", "tune_top_char")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("tune_top_char")
    a.raw("D9 84 CD " + _le(chars), "fld         dword ptr [ebp+ecx*8+%08Xh]" % chars)   # its mass
    fl("fmul", 0x04)
    fl("fstp", 0x08)
    a.raw("DB 02", "fild        dword ptr [edx]")             # Übersetzung
    fc("fmul", "hundredth")
    fl("fstp", 0x30)
    a.raw("D9 84 CD " + _le(chars + 4), "fld         dword ptr [ebp+ecx*8+%08Xh]" % (chars + 4))   # its k
    fl("fdiv", 0x30)
    fl("fst", 0x0C)
    fc("fdivr", "rpm_max")
    fl("fstp", 0x10)
    a.raw("D9 EE", "fldz")
    fl("fstp", 0x14)
    a.raw("DB 42 04", "fild        dword ptr [edx+4]")           # Motorkraft
    fc("fmul", "hundredth")
    a.raw("D9 C0", "fld         st(0)")
    a.raw("D8 8C CD " + _le(chars + 4), "fmul        dword ptr [ebp+ecx*8+%08Xh]" % (chars + 4))
    fc("fmul", "drive")
    fl("fstp", 0x18)
    fc("fmul", "traction")
    fmin("c", "drive_max", "tune_top_drive_max")
    fl("fstp", 0x1C)
    fc("fld", "no_limit")
    a.raw("83 7A 18 00", "cmp         dword ptr [edx+18h],0")      # Anpressdruck
    a.jcc_short("jle", "tune_top_vcl")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("DB 42 0C", "fild        dword ptr [edx+0Ch]")
    a.raw("DA 72 18", "fidiv       dword ptr [edx+18h]")
    a.raw("D9 FA", "fsqrt")
    fc("fmul", "downforce_speed")
    a.label("tune_top_vcl")
    fl("fstp", 0x20)
    a.raw("DB 42 1C", "fild        dword ptr [edx+1Ch]")         # Schwerkraft
    fc("fmul", "hundredth")
    fl("fst", 0x30)
    fc("fmul", "load_g")
    fc("fsub", "cap")
    fc("fmul", "gravity")
    fl("fmul", 0x08)
    fl("fstp", 0x24)
    fl("fld", 0x30)
    fl("fmul", 0x08)
    fc("fmul", "rub_g")
    fc("fld", "rub_light")
    fl("fdiv", 0x04)
    a.raw("DE C1", "faddp       st(1),st")
    fc("fadd", "rub")
    fl("fstp", 0x28)
    a.raw("DB 42 18", "fild        dword ptr [edx+18h]")
    fc("fmul", "downforce")
    fl("fstp", 0x30)
    a.raw("B9 " + _le(TOP_STEPS), "mov         ecx,%s" % _imm(TOP_STEPS))
    a.label("tune_top_step")
    fl("fld", 0x14)
    fl("fadd", 0x10)
    fc("fmul", "half")
    fl("fst", 0x2C)
    fl("fmul", 0x0C)                                             # engine speed
    fc("fcom", "rpm_mid")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 01", "test        ah,1")
    a.jcc_short("je", "tune_top_high")
    fc("fmul", "torque_slope1")
    fc("fsubr", "torque_at0")
    a.jmp_short("tune_top_drive")
    a.label("tune_top_high")
    fc("fmul", "torque_slope2")
    fc("fsubr", "torque_at0_2")
    a.label("tune_top_drive")
    fl("fmul", 0x18)
    fmin("l", 0x1C, "tune_top_drive_cap")                        # st0 = drive
    fl("fld", 0x2C)
    fmin("l", 0x20, "tune_top_vd")
    a.raw("D8 C8", "fmul        st,st(0)")
    fl("fmul", 0x30)
    fl("fadd", 0x24)                                             # load above the limit
    a.raw("D9 E4", "ftst")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 41", "test        ah,41h")
    a.jcc_short("je", "tune_top_rub")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("D9 EE", "fldz")
    a.jmp_short("tune_top_air")
    a.label("tune_top_rub")
    fc("fmul", "rub_load")
    fl("fadd", 0x28)
    a.label("tune_top_air")
    fl("fld", 0x2C)
    a.raw("D8 C8", "fmul        st,st(0)")
    fc("fmul", "air")
    a.raw("DE C1", "faddp       st(1),st")                       # st0 = resistance, st1 = drive
    a.raw("DE D9", "fcompp")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("8B 54 24 2C", "mov         edx,dword ptr [esp+2Ch]")
    a.raw("F6 C4 01", "test        ah,1")
    a.jcc_short("je", "tune_top_slower")
    a.raw("89 54 24 14", "mov         dword ptr [esp+14h],edx")   # faster than this speed
    a.jmp_short("tune_top_next")
    a.label("tune_top_slower")
    a.raw("89 54 24 10", "mov         dword ptr [esp+10h],edx")
    a.label("tune_top_next")
    a.raw("49", "dec         ecx")
    a.jcc_near("jne", "tune_top_step")
    fl("fld", 0x14)
    fc("fmul", "kmh")
    a.raw("DB 5C 24 30", "fistp       dword ptr [esp+30h]")
    a.raw("8B 44 24 30", "mov         eax,dword ptr [esp+30h]")
    a.raw("83 C4 34", "add         esp,34h")
    a.raw("C3", "ret")

    # The speed in the race, below "Runde" / "Position" (see HUD_SPEED_HOOK); esi = the Hud.
    # Stack: +0 scratch, +4 the y, +8 the text (100h bytes); the caller's frame starts at +128h.
    frame = 0x108 + 0x20
    a.label("hud_speed")
    a.raw("60", "pushad")
    a.call("tune_base")
    a.raw("81 EC 08 01 00 00", "sub         esp,108h")
    t_mov("eax", CAR_MANAGER)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "hud_speed_done")
    a.raw("8B 4E 04", "mov         ecx,dword ptr [esi+4]")
    a.raw("8B 50 10", "mov         edx,dword ptr [eax+10h]")
    a.raw("8B 40 14", "mov         eax,dword ptr [eax+14h]")
    a.raw("2B C2", "sub         eax,edx")
    a.raw("C1 F8 02", "sar         eax,2")
    a.raw("3B C8", "cmp         ecx,eax")
    a.jcc_near("jae", "hud_speed_done")
    a.raw("8B 14 8A", "mov         edx,dword ptr [edx+ecx*4]")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_near("je", "hud_speed_done")
    for k in range(3):
        off = CAR_VELOCITY + 4 * k
        a.raw("D9 82 " + _le(off), "fld         dword ptr [edx+%08Xh]" % off)
        a.raw("D8 C8", "fmul        st,st(0)")
        if k:
            a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")
    fc("fmul", "kmh")
    a.raw("DB 1C 24", "fistp       dword ptr [esp]")
    a.raw("FF 34 24", "push        dword ptr [esp]")
    a.raw("68 " + _le(TXT_SPEED), "push        %s" % _imm(TXT_SPEED))
    a.raw("8D 44 24 10", "lea         eax,[esp+10h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.call(HUD_GAME_MODE)
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("83 78 1C 00", "cmp         dword ptr [eax+1Ch],0")
    a.raw("0F 95 C1", "setne       cl")
    a.raw("D9 84 24 " + _le(frame + 0x10), "fld         dword ptr [esp+%08Xh]" % (frame + 0x10))   # the y scale
    ydisp = tdisp("hud_speed_y")
    a.raw("D8 8C 8D " + _le(ydisp), "fmul        dword ptr [ebp+ecx*4+%08Xh]" % ydisp)
    a.raw("D9 5C 24 04", "fstp        dword ptr [esp+4]")
    a.raw("FF 74 24 04", "push        dword ptr [esp+4]")
    a.raw("FF B4 24 " + _le(frame + 0x20 + 4), "push        dword ptr [esp+%08Xh]" % (frame + 0x20 + 4))   # the x of "Runde"
    a.raw("8D 44 24 10", "lea         eax,[esp+10h]")
    a.raw("50", "push        eax")
    a.call(HUD_FONT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(HUD_DRAW_TEXT)
    a.raw("83 7E 04 00", "cmp         dword ptr [esi+4],0")      # player 1: the stats and the popup
    a.jcc_short("jne", "hud_speed_done")
    a.raw("8B 84 24 " + _le(frame + 0x20), "mov         eax,dword ptr [esp+%08Xh]" % (frame + 0x20))   # the x of "Runde"
    a.raw("8B 8C 24 " + _le(frame + 0x10), "mov         ecx,dword ptr [esp+%08Xh]" % (frame + 0x10))   # the y scale
    a.call("st_hud")
    a.label("hud_speed_done")
    a.raw("81 C4 08 01 00 00", "add         esp,108h")
    a.raw("61", "popad")
    a.raw("57", "push        edi")                       # displaced
    a.raw("8D 4C 24 28", "lea         ecx,[esp+28h]")
    a.jmp(HUD_SPEED_BACK)

    # -- challenges (see CH_DATA) ---------------------------------------------
    # x87 or plain ops on [ebp+disp] (ebp = tune_T): op = opcode hex, r = ModRM reg field.
    def t_active():                      # flags: equal = no challenge
        disp = tdisp(CH_ACTIVE)
        a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)

    def fpu_flags(mask):                 # after an x87 compare: test the C0 (1) / C3 (40h) bits
        a.raw("DF E0", "fnstsw      ax")
        a.raw("F6 C4 %02X" % mask, "test        ah,%s" % _imm(mask))

    def esp_op(hex_op, reg_field, off, text):    # op [esp+off] with an 8- or 32-bit displacement
        if off < 0x80:
            a.raw("%s %02X 24 %02X" % (hex_op, 0x44 | reg_field << 3, off), text % ("[esp+%s]" % _imm(off)))
        else:
            a.raw("%s %02X 24 %s" % (hex_op, 0x84 | reg_field << 3, _le(off)), text % ("[esp+%08Xh]" % off))

    def medal_times(dst):                # the three medal times as "mm:ss:hh" into std::strings at
        for k in range(3):               # [esp], [esp+20h], [esp+40h]; their texts to [esp+dst+4k]
            t_mem("FF", 6, CH_MEDALS + 4 * k, "push        dword ptr %s")
            esp_op("8D", 0, 0x20 * k + 4, "lea         eax,%s")
            a.raw("50", "push        eax")
            a.raw("8B CE", "mov         ecx,esi")
            a.call(TIME_TEXT)
            a.raw("8B C8", "mov         ecx,eax")
            a.call(STR_CSTR)
            esp_op("89", 0, dst + 4 * k, "mov         dword ptr %s,eax")

    def medal_strings_free():
        for k in range(3):
            if k:
                esp_op("8D", 1, 0x20 * k, "lea         ecx,%s")
            else:
                a.raw("8B CC", "mov         ecx,esp")
            a.call(STR_DTOR)

    # Race start, the grid (fn 0x4061E0): eax = LevelSettings; the value goes to [esp+18h].
    a.label("ch_grid")
    a.raw("55", "push        ebp")
    a.raw("51", "push        ecx")
    a.call("tune_base")
    t_active()
    a.jcc_short("je", "ch_grid_stock")
    t_mem("8B", 0, CH_START, "mov         eax,dword ptr %s")
    t_mem("89", 0, CH_LAST, "mov         dword ptr %s,eax")
    a.raw("33 C9", "xor         ecx,ecx")
    t_mem("89", 1, CH_DONE, "mov         dword ptr %s,ecx")
    t_mem("89", 1, CH_CAN, "mov         dword ptr %s,ecx")              # the can comes again
    t_mem("D9", 0, CH_LEN, "fld         dword ptr %s")
    a.raw("D9 C0", "fld         st(0)")
    t_mem("D8", 4, "ch_band", "fsub        dword ptr %s")
    t_mem("D9", 3, CH_LO, "fstp        dword ptr %s")
    t_mem("D8", 0, "ch_band", "fadd        dword ptr %s")
    t_mem("D9", 3, CH_HI, "fstp        dword ptr %s")
    a.jmp_short("ch_grid_store")
    a.label("ch_grid_stock")
    a.raw("8B 40 50", "mov         eax,dword ptr [eax+50h]")   # displaced: "start spline offset"
    a.label("ch_grid_store")
    a.raw("59", "pop         ecx")
    a.raw("5D", "pop         ebp")
    a.raw("89 44 24 18", "mov         dword ptr [esp+18h],eax")
    a.jmp(CH_GRID_BACK)

    # Race update, per car in car state 2 (fn 0x4067B0): esi = car, ebx = its index; eax, ecx,
    # edx are free. Stock: finished at 3 laps. Challenge: car 0 sums its progress steps (each
    # taken into -0.5..0.5, so the wrap at 0 and set-backs count right) and is through at "length".
    a.label("ch_finish")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_active()
    a.jcc_near("je", "ch_finish_stock")
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_near("jne", "ch_finish_not")
    # the power can, once per race, on the first racing frame
    t_mem("8B", 0, CH_CAN, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "ch_finish_has_can")
    a.raw("C7 86 %s %s" % (_le(CAR_HELD_POWERUP), _le(POWERUP_CAN)),
          "mov         dword ptr [esi+%08Xh],%s" % (CAR_HELD_POWERUP, _imm(POWERUP_CAN)))
    disp = tdisp(CH_CAN)
    a.raw("C7 85 %s 01 00 00 00" % _le(disp), "mov         dword ptr [ebp+%08Xh],1" % disp)
    a.label("ch_finish_has_can")
    a.raw("D9 86 24 02 00 00", "fld         dword ptr [esi+00000224h]")
    a.raw("D9 C0", "fld         st(0)")
    t_mem("D8", 4, CH_LAST, "fsub        dword ptr %s")
    a.raw("D9 C9", "fxch        st(1)")
    t_mem("D9", 3, CH_LAST, "fstp        dword ptr %s")
    t_mem("D8", 2, "ch_half", "fcom        dword ptr %s")
    fpu_flags(0x41)
    a.jcc_short("jne", "ch_finish_up")           # step <= 0.5
    t_mem("D8", 4, "ch_one", "fsub        dword ptr %s")
    a.label("ch_finish_up")
    t_mem("D8", 2, "ch_mhalf", "fcom        dword ptr %s")
    fpu_flags(0x01)
    a.jcc_short("je", "ch_finish_sum")           # step >= -0.5
    t_mem("D8", 0, "ch_one", "fadd        dword ptr %s")
    a.label("ch_finish_sum")
    t_mem("D8", 0, CH_DONE, "fadd        dword ptr %s")
    t_mem("D9", 2, CH_DONE, "fst         dword ptr %s")
    t_mem("D8", 3, CH_LEN, "fcomp       dword ptr %s")
    fpu_flags(0x01)
    a.jcc_short("jne", "ch_finish_not")          # done < length
    # the time: the game sums the three lap times (fn 0x4378D0), and a challenge counts no lap,
    # so its lap timer becomes lap 1. The lap counter becomes 3: at the race end fn 0x437920
    # gives every kart with fewer laps estimated times (about 90 s) for the missing laps.
    a.raw("8B 86 50 02 00 00", "mov         eax,dword ptr [esi+00000250h]")
    a.raw("89 86 58 02 00 00", "mov         dword ptr [esi+00000258h],eax")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("89 86 5C 02 00 00", "mov         dword ptr [esi+0000025Ch],eax")
    a.raw("89 86 60 02 00 00", "mov         dword ptr [esi+00000260h],eax")
    a.raw("C7 86 64 02 00 00 03 00 00 00", "mov         dword ptr [esi+00000264h],3")
    # the cheering: the game sets [esp+17h] for a place under 3 (0x406B55), and then car state 3
    # (winner.anm, "RACE_finish") instead of 4 ("RACE_failure"). In a challenge: a medal.
    a.raw("D9 86 58 02 00 00", "fld         dword ptr [esi+00000258h]")
    t_mem("D8", 3, CH_MEDALS + 8, "fcomp       dword ptr %s")
    fpu_flags(0x41)
    a.raw("0F 95 44 24 1B", "setne       byte ptr [esp+1Bh]")                    # +4: ebp pushed
    a.call("st_finish")
    a.raw("5D", "pop         ebp")
    a.jmp(CH_FINISH_GO)
    a.label("ch_finish_not")
    a.raw("5D", "pop         ebp")
    a.jmp(CH_FINISH_NOT)
    a.label("ch_finish_stock")
    a.raw("83 BE 64 02 00 00 03", "cmp         dword ptr [esi+00000264h],3")   # displaced
    a.jcc_short("jl", "ch_finish_not")
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_short("jne", "ch_finish_go")
    a.call("st_finish")                                  # player 1's race is finished
    a.label("ch_finish_go")
    a.raw("5D", "pop         ebp")
    a.jmp(CH_FINISH_GO)

    # Hud::Draw, the lap line: text 100 or, in a challenge, TXT_CH_LEFT. edx = the string, eax =
    # the font, ecx free.
    a.label("ch_lapid")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_active()
    a.raw("5D", "pop         ebp")
    a.jcc_short("jne", "ch_lapid_ch")
    a.raw("6A 64", "push        64h")                # displaced
    a.jmp_short("ch_lapid_rest")
    a.label("ch_lapid_ch")
    a.raw("6A %02X" % TXT_CH_LEFT, "push        %s" % _imm(TXT_CH_LEFT))
    a.label("ch_lapid_rest")
    a.raw("52", "push        edx")                   # displaced
    a.raw("89 78 34", "mov         dword ptr [eax+34h],edi")
    a.jmp(CH_LAPID_BACK)

    # ... and its number: the lap, or (length - done) * path length in metres (1 unit = 1 m).
    # ecx = the player, eax = the text: both kept.
    a.label("ch_lapnum")
    a.raw("8B 54 8E 20", "mov         edx,dword ptr [esi+ecx*4+20h]")   # displaced
    a.raw("42", "inc         edx")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_active()
    a.jcc_short("je", "ch_lapnum_done")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    t_mov("eax", CAR_MANAGER)
    a.raw("33 D2", "xor         edx,edx")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ch_lapnum_pop")
    a.raw("8B 48 1C", "mov         ecx,dword ptr [eax+1Ch]")
    a.call(PATH_LENGTH)
    t_mem("D9", 0, CH_LEN, "fld         dword ptr %s")
    t_mem("D8", 4, CH_DONE, "fsub        dword ptr %s")
    a.raw("DE C9", "fmulp       st(1),st")
    a.raw("52", "push        edx")
    a.raw("DB 1C 24", "fistp       dword ptr [esp]")
    a.raw("5A", "pop         edx")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("jge", "ch_lapnum_store")
    a.raw("33 D2", "xor         edx,edx")
    a.label("ch_lapnum_store")
    t_mem("89", 2, CH_METRES, "mov         dword ptr %s,edx")      # for the tests
    a.label("ch_lapnum_pop")
    a.raw("59", "pop         ecx")
    a.raw("58", "pop         eax")
    a.label("ch_lapnum_done")
    a.raw("5D", "pop         ebp")
    a.jmp(CH_LAPNUM_BACK)

    # Hud::DisplayTrack, the colour of track-line vertex k: eax = the vertex array, ecx = 1Ch * (k + 1),
    # [esp+10h] = k / 2 (the path point), st0 = the number of points; edx is free. In a challenge
    # the point's place (k / 2) / n behind the start picks the colour: stretch, finish, rest.
    a.label("ch_mapcol")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("BA " + _le(0xFFC0C0C0), "mov         edx,%s" % _imm(0xFFC0C0C0))   # the stock colour
    t_active()
    a.jcc_short("je", "ch_mapcol_store")
    a.raw("50", "push        eax")
    a.raw("DB 44 24 18", "fild        dword ptr [esp+18h]")
    a.raw("D8 F1", "fdiv        st,st(1)")
    t_mem("D8", 4, CH_START, "fsub        dword ptr %s")
    a.raw("D9 E4", "ftst")
    fpu_flags(0x01)
    a.jcc_short("je", "ch_mapcol_pos")
    t_mem("D8", 0, "ch_one", "fadd        dword ptr %s")
    a.label("ch_mapcol_pos")
    for color, bound, mask in (("rest", CH_HI, 0x41),          # beyond the finish band
                               ("finish", CH_LO, 0x01)):       # in the finish band
        a.raw("BA " + _le(CH_COLORS[color]), "mov         edx,%s" % _imm(CH_COLORS[color]))
        t_mem("D8", 2, bound, "fcom        dword ptr %s")
        fpu_flags(mask)
        a.jcc_short("je", "ch_mapcol_pop")
    a.raw("BA " + _le(CH_COLORS["stretch"]), "mov         edx,%s" % _imm(CH_COLORS["stretch"]))
    a.label("ch_mapcol_pop")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("58", "pop         eax")
    a.label("ch_mapcol_store")
    a.raw("89 54 01 F4", "mov         dword ptr [ecx+eax-0Ch],edx")
    a.raw("5D", "pop         ebp")
    a.jmp(CH_MAP_BACK)

    # The result pages' "top five?" (in place of the call): never in a challenge.
    a.label("ch_top5")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_active()
    a.raw("5D", "pop         ebp")
    a.jcc_near("je", TOP_FIVE)
    a.raw("32 C0", "xor         al,al")
    a.raw("C2 0C 00", "ret         0Ch")

    # The phantom's driver at race start (in place of "mov ebp,[edi+eax+0A9ECh]", eax =
    # GameParameters): in a challenge player 1's character, the driver of every challenge phantom.
    a.label("ch_ghostchar")
    a.call("tune_base")
    t_active()
    a.raw("8B AC 07 EC A9 00 00", "mov         ebp,dword ptr [edi+eax+0000A9ECh]")   # displaced
    a.jcc_short("je", "ch_ghostchar_done")
    a.raw("8B 68 58", "mov         ebp,dword ptr [eax+58h]")
    a.label("ch_ghostchar_done")
    a.raw("C3", "ret")

    # The result overlay (esi = menu): in a challenge no lap lines, but "Deine Zeit" and, in a
    # daily one, the best time of the day or "Neue Bestzeit!". Frame: +0 a std::string, +40h the
    # text.
    a.label("ch_result")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_active()
    a.raw("5D", "pop         ebp")
    a.jcc_short("jne", "ch_result_ch")
    a.raw("53", "push        ebx")                                               # displaced
    a.raw("53", "push        ebx")
    a.call(0x004017F0)
    a.jmp(CH_RESULT_BACK)

    def time_line(src_disp, text_id):    # the text at +40h: text_id with the time at [ebx+src_disp]
        a.raw("FF B3 " + _le(src_disp), "push        dword ptr [ebx+%08Xh]" % src_disp)
        a.raw("8D 44 24 04", "lea         eax,[esp+4]")
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(TIME_TEXT)
        a.raw("8B C8", "mov         ecx,eax")
        a.call(STR_CSTR)
        a.raw("50", "push        eax")
        a.raw("68 " + _le(text_id), "push        %s" % _imm(text_id))
        a.raw("8D 44 24 48", "lea         eax,[esp+48h]")
        a.raw("50", "push        eax")
        a.call("tune_printf")
        a.raw("83 C4 0C", "add         esp,0Ch")
        a.raw("8B CC", "mov         ecx,esp")
        a.call(STR_DTOR)

    def result_label(y):                 # y None: it is in edx
        if y is None:
            a.raw("52", "push        edx")
        else:
            a.raw("68 " + _le(y), "push        %s" % _imm(y))
        a.raw("8D 44 24 44", "lea         eax,[esp+44h]")
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(ADD_LABEL)

    a.label("ch_result_ch")
    a.call("ch_result_lines")
    a.jmp(CH_RESULT_END)

    # The result overlay's common end (esi = menu), in place of its first two instructions: a
    # line with this race of player 1 (TXT_RS_*: top speed, average, crashes; with computer karts
    # also the power-ups). Frame: +0 the text, +100h top speed, +104h average (km/h).
    a.label("rs_line")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.raw("8B 43 1C", "mov         eax,dword ptr [ebx+1Ch]")             # the race mode
    a.raw("83 F8 02", "cmp         eax,2")
    a.jcc_near("je", "rs_line_done")
    a.raw("83 F8 03", "cmp         eax,3")
    a.jcc_near("je", "rs_line_done")
    a.raw("81 EC 08 02 00 00", "sub         esp,208h")
    t_mem("D9", 0, RT_TOP, "fld         dword ptr %s")
    fc("fmul", "kmh")
    a.raw("DB 9C 24 00 02 00 00", "fistp       dword ptr [esp+00000200h]")
    a.raw("C7 84 24 04 02 00 00 00 00 00 00", "mov         dword ptr [esp+00000204h],0")
    disp = tdisp(RT_TIME)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_short("je", "rs_line_text")                                     # no time: average 0
    t_mem("D9", 0, RT_DIST, "fld         dword ptr %s")
    t_mem("D8", 6, RT_TIME, "fdiv        dword ptr %s")
    fc("fmul", "kmh")
    a.raw("DB 9C 24 04 02 00 00", "fistp       dword ptr [esp+00000204h]")
    a.label("rs_line_text")
    a.raw("BA " + _le(TXT_RS_TT), "mov         edx,%s" % _imm(TXT_RS_TT))
    a.raw("83 7B 1C 00", "cmp         dword ptr [ebx+1Ch],0")
    a.jcc_short("je", "rs_line_tt")                                       # a time trial
    a.raw("BA " + _le(TXT_RS_RACE), "mov         edx,%s" % _imm(TXT_RS_RACE))
    a.label("rs_line_tt")
    for f in (RT_N_HIT, RT_N_GIVEN, RT_N_USED, RT_N_CRASH):
        t_mem("FF", 6, f, "push        dword ptr %s")
    a.raw("FF B4 24 14 02 00 00", "push        dword ptr [esp+00000214h]")   # the average
    a.raw("FF B4 24 14 02 00 00", "push        dword ptr [esp+00000214h]")   # the top speed
    a.raw("52", "push        edx")
    a.raw("8D 44 24 1C", "lea         eax,[esp+1Ch]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 20", "add         esp,20h")
    a.raw("BF " + _le(RS_Y), "mov         edi,%s" % _imm(RS_Y))
    t_active()
    a.jcc_short("je", "rs_line_y")
    a.raw("BF " + _le(RS_Y_CH), "mov         edi,%s" % _imm(RS_Y_CH))
    a.raw("D9 83 " + _le(PHANTOM_RUN + 0x58), "fld         dword ptr [ebx+%08Xh]" % (PHANTOM_RUN + 0x58))
    t_mem("D8", 3, CH_MEDALS, "fcomp       dword ptr %s")
    fpu_flags(0x41)
    a.jcc_short("je", "rs_line_y")                                        # slower than gold
    a.raw("BF " + _le(RS_Y_CH_GOLD), "mov         edi,%s" % _imm(RS_Y_CH_GOLD))
    a.label("rs_line_y")
    a.raw("57", "push        edi")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("81 C4 08 02 00 00", "add         esp,208h")
    a.label("rs_line_done")
    a.raw("61", "popad")
    a.raw("53", "push        ebx")                                               # displaced
    a.raw("8D 8C 24 64 07 00 00", "lea         ecx,[esp+00000764h]")
    a.jmp(RS_BACK)

    # The result list (page 0Fh, after the game added its three buttons; ebx = 0): in a
    # challenge no highscore table, but the result lines again and the challenge's title. Then
    # the page's end (0x424658: "Rennen wiederholen" selected, ebp = -1).
    a.label("ch_list")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_active()
    a.jcc_short("jne", "ch_list_ch")
    a.raw("5D", "pop         ebp")
    # outside a challenge, item 1 ("Phantom Kart übertragen", online, dead) becomes a grey label
    # (type 0: the keys skip it); a challenge makes it "Speichern"
    a.raw("8B 8E 34 01 00 00", "mov         ecx,dword ptr [esi+00000134h]")
    a.raw("C7 41 %02X 00 00 00 00" % MENU_ITEM_SIZE, "mov         dword ptr [ecx+%02Xh],0" % MENU_ITEM_SIZE)
    a.raw("53", "push        ebx")                                               # displaced
    a.raw("8D 84 24 60 08 00 00", "lea         eax,[esp+00000860h]")
    a.jmp(CH_LIST_BACK)
    a.label("ch_list_ch")
    a.raw("B9 01 00 00 00", "mov         ecx,1")
    a.call("ch_save_text")
    a.call("ch_result_lines")
    a.raw("B8 " + _le(TXT_CH_TITLE), "mov         eax,%s" % _imm(TXT_CH_TITLE))
    a.call("tune_title")
    a.raw("5D", "pop         ebp")
    a.raw("83 CD FF", "or          ebp,0FFFFFFFFh")
    a.jmp(CH_LIST_END)

    # The HUD's best time (top right; in place of "mov ecx,[esi+eax*4+18h] / push ecx", the
    # best lap of player eax): in a daily challenge the best time of the day, once there is one.
    a.label("ch_hudbest")
    a.raw("8B 4C 86 18", "mov         ecx,dword ptr [esi+eax*4+18h]")              # displaced
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_active()
    a.jcc_short("je", "ch_hudbest_done")
    t_mem("8B", 2, CH_BEST, "mov         edx,dword ptr %s")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "ch_hudbest_done")
    a.raw("8B CA", "mov         ecx,edx")
    a.label("ch_hudbest_done")
    a.raw("5D", "pop         ebp")
    a.raw("51", "push        ecx")                                               # displaced
    a.jmp(CH_HUDBEST_BACK)

    # eax = a time (float): eax = the opening colour tag of the best medal it reaches, edx = the
    # closing tag; two empty strings without a medal. ebp = tune_T. Clobbers ecx.
    a.label("ch_tags")
    a.raw("D9 00", "fld         dword ptr [eax]")
    for k in range(3):
        t_lea("ecx", "ch_tag%d" % k)
        t_mem("D8", 2, CH_MEDALS + 4 * k, "fcom        dword ptr %s")
        fpu_flags(0x41)
        a.jcc_short("jne", "ch_tags_won")                                     # time <= medal
    a.raw("DD D8", "fstp        st(0)")
    t_lea("eax", "ch_tag_none")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("C3", "ret")
    a.label("ch_tags_won")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("8B C1", "mov         eax,ecx")
    t_lea("edx", "ch_tag_close")
    a.raw("C3", "ret")

    # The lines "Deine Zeit" and, in a daily challenge, the best time of the day or "Neue
    # Bestzeit!" (esi = menu). Keeps all registers.
    a.label("ch_result_lines")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.raw("81 EC 40 01 00 00", "sub         esp,140h")
    time_line(PHANTOM_RUN + 0x58, TXT_CH_R_TIME)
    result_label(CH_R_Y[0])
    # the medal won (the texts TXT_CH_R_GOLD.. follow each other), or none; silver, bronze and none
    # with the time of the next better medal
    a.raw("BF " + _le(TXT_CH_R_GOLD), "mov         edi,%s" % _imm(TXT_CH_R_GOLD))
    a.raw("D9 83 " + _le(PHANTOM_RUN + 0x58), "fld         dword ptr [ebx+%08Xh]" % (PHANTOM_RUN + 0x58))
    for k in range(3):
        t_mem("D8", 2, CH_MEDALS + 4 * k, "fcom        dword ptr %s")
        fpu_flags(0x41)
        a.jcc_short("jne", "ch_result_won")                                     # time <= medal
        a.raw("47", "inc         edi")
    a.raw("DD D8", "fstp        st(0)")
    a.label("ch_result_next")
    disp = (tdisp(CH_MEDALS) - 4 * (TXT_CH_R_GOLD + 1)) & 0xFFFFFFFF      # the medal before edi's
    a.raw("FF B4 BD " + _le(disp), "push        dword ptr [ebp+edi*4+%08Xh]" % disp)
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(TIME_TEXT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(STR_CSTR)
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")
    a.raw("8D 44 24 48", "lea         eax,[esp+48h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.jmp_short("ch_result_medal")
    a.label("ch_result_won")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("81 FF " + _le(TXT_CH_R_GOLD), "cmp         edi,%s" % _imm(TXT_CH_R_GOLD))
    a.jcc_short("jne", "ch_result_next")
    a.raw("57", "push        edi")
    a.raw("8D 44 24 44", "lea         eax,[esp+44h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.label("ch_result_medal")
    result_label(CH_R_Y[1])
    t_mem("8B", 1, CH_NEWBEST, "mov         ecx,dword ptr %s")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "ch_result_best")
    a.raw("68 " + _le(TXT_CH_R_NEW), "push        %s" % _imm(TXT_CH_R_NEW))
    a.raw("8D 44 24 44", "lea         eax,[esp+44h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.jmp_short("ch_result_line")
    a.label("ch_result_best")
    t_mem("8B", 0, CH_BEST, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "ch_result_done")
    # the best time in its medal's colour (TXT_CH_R_BEST: tag, time, tag)
    t_lea("eax", CH_BEST)
    a.call("ch_tags")
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    t_mem("FF", 6, CH_BEST, "push        dword ptr %s")
    a.raw("8D 44 24 0C", "lea         eax,[esp+0Ch]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(TIME_TEXT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(STR_CSTR)
    a.raw("59", "pop         ecx")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("68 " + _le(TXT_CH_R_BEST), "push        %s" % _imm(TXT_CH_R_BEST))
    a.raw("8D 44 24 50", "lea         eax,[esp+50h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 14", "add         esp,14h")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.label("ch_result_line")
    a.raw("BA " + _le(CH_R_Y[2]), "mov         edx,%s" % _imm(CH_R_Y[2]))
    a.raw("81 FF " + _le(TXT_CH_R_GOLD), "cmp         edi,%s" % _imm(TXT_CH_R_GOLD))
    a.jcc_short("je", "ch_result_line_y")
    a.raw("BA " + _le(CH_R_Y_BEST2), "mov         edx,%s" % _imm(CH_R_Y_BEST2))
    a.label("ch_result_line_y")
    result_label(None)
    a.label("ch_result_done")
    a.raw("81 C4 40 01 00 00", "add         esp,140h")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # eax = a day (days since 1601-01-01): eax = day of the month, ecx = month, edx = year
    # (H. Hinnant's civil_from_days; Python mirror challenge_date).
    def div_by(n):                       # eax = eax / n, edx = eax % n (unsigned)
        a.raw("33 D2", "xor         edx,edx")
        a.raw("B9 " + _le(n), "mov         ecx,%s" % _imm(n))
        a.raw("F7 F1", "div         eax,ecx")
    a.label("ch_date")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("05 " + _le(CH_DAYS_1601_TO_0), "add         eax,%s" % _imm(CH_DAYS_1601_TO_0))
    div_by(146097)
    a.raw("69 D8 " + _le(400), "imul        ebx,eax,%s" % _imm(400))            # era * 400
    a.raw("8B F2", "mov         esi,edx")                                     # doe
    a.raw("8B C6", "mov         eax,esi")
    div_by(1460)
    a.raw("8B FE", "mov         edi,esi")
    a.raw("2B F8", "sub         edi,eax")
    a.raw("8B C6", "mov         eax,esi")
    div_by(36524)
    a.raw("03 F8", "add         edi,eax")
    a.raw("8B C6", "mov         eax,esi")
    div_by(146096)
    a.raw("2B F8", "sub         edi,eax")
    a.raw("8B C7", "mov         eax,edi")
    div_by(365)                                                                  # yoe
    a.raw("03 D8", "add         ebx,eax")
    a.raw("69 F8 " + _le(365), "imul        edi,eax,%s" % _imm(365))
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("C1 E9 02", "shr         ecx,2")
    a.raw("03 F9", "add         edi,ecx")
    div_by(100)
    a.raw("2B F8", "sub         edi,eax")
    a.raw("2B F7", "sub         esi,edi")                                     # doy
    a.raw("8D 44 B6 02", "lea         eax,[esi+esi*4+2]")
    div_by(153)                                                                  # mp
    a.raw("8B F8", "mov         edi,eax")
    a.raw("69 C0 " + _le(153), "imul        eax,eax,%s" % _imm(153))
    a.raw("83 C0 02", "add         eax,2")
    div_by(5)
    a.raw("2B F0", "sub         esi,eax")
    a.raw("46", "inc         esi")                                           # day
    a.raw("8D 4F 03", "lea         ecx,[edi+3]")                                 # month
    a.raw("83 FF 0A", "cmp         edi,0Ah")
    a.jcc_short("jb", "ch_date_month")
    a.raw("83 E9 0C", "sub         ecx,0Ch")
    a.label("ch_date_month")
    a.raw("83 F9 02", "cmp         ecx,2")
    a.jcc_short("ja", "ch_date_year")
    a.raw("43", "inc         ebx")
    a.label("ch_date_year")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D3", "mov         edx,ebx")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # The pause page in a challenge (from pause_info: esi = menu, ebx = GameParameters, ebp =
    # tune_T, its frame): the line with the challenge (daily: the date and the best time;
    # random: the seed), then the values, the top speed, the track and the driver.
    # Frame: +0, +20h two std::strings, +60h the line, +160h the values as words, +170h..17Fh
    # numbers, +180h the values text.
    a.label("pause_ch")
    a.raw("33 FF", "xor         edi,edi")                                     # no string at +0 yet
    t_mem("8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "pause_ch_random")
    a.raw("C7 84 24 70 01 00 00 " + _le(TXT_CH_P_DAILY_NONE), "mov         dword ptr [esp+00000170h],%s" % _imm(TXT_CH_P_DAILY_NONE))
    a.raw("C7 84 24 74 01 00 00 00 00 00 00", "mov         dword ptr [esp+00000174h],0")
    t_mem("8B", 1, CH_BEST, "mov         ecx,dword ptr %s")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "pause_ch_date")
    a.raw("51", "push        ecx")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(TIME_TEXT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(STR_CSTR)
    a.raw("89 84 24 74 01 00 00", "mov         dword ptr [esp+00000174h],eax")
    t_lea("eax", CH_BEST)
    a.call("ch_tags")
    a.raw("89 84 24 78 01 00 00", "mov         dword ptr [esp+00000178h],eax")   # the time's tags
    a.raw("89 94 24 7C 01 00 00", "mov         dword ptr [esp+0000017Ch],edx")
    a.raw("47", "inc         edi")
    a.raw("C7 84 24 70 01 00 00 " + _le(TXT_CH_P_DAILY), "mov         dword ptr [esp+00000170h],%s" % _imm(TXT_CH_P_DAILY))
    a.label("pause_ch_date")
    t_mem("8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.call("ch_date")
    a.raw("FF B4 24 7C 01 00 00", "push        dword ptr [esp+0000017Ch]")    # the closing tag
    a.raw("FF B4 24 78 01 00 00", "push        dword ptr [esp+00000178h]")    # the best time
    a.raw("FF B4 24 80 01 00 00", "push        dword ptr [esp+00000180h]")    # the opening tag
    a.raw("52", "push        edx")
    a.raw("51", "push        ecx")
    a.raw("50", "push        eax")
    a.raw("FF B4 24 88 01 00 00", "push        dword ptr [esp+00000188h]")    # the text id
    a.raw("8D 44 24 7C", "lea         eax,[esp+7Ch]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 20", "add         esp,20h")
    a.jmp_short("pause_ch_head")
    a.label("pause_ch_random")
    t_mem("FF", 6, CH_SEED0, "push        dword ptr %s")
    a.raw("68 " + _le(TXT_CH_P_RANDOM), "push        %s" % _imm(TXT_CH_P_RANDOM))
    a.raw("8D 44 24 68", "lea         eax,[esp+68h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.label("pause_ch_head")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_short("je", "pause_ch_line")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.label("pause_ch_line")
    a.raw("68 " + _le(PAUSE_Y_HEAD), "push        %s" % _imm(PAUSE_Y_HEAD))
    a.raw("8D 44 24 64", "lea         eax,[esp+64h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    # the values and the top speed, as in the tuning class
    for k in range(PRESET_VALUES):
        a.raw("8B 83 " + _le(TUNE_VALUES + 4 * k), "mov         eax,dword ptr [ebx+%08Xh]" % (TUNE_VALUES + 4 * k))
        a.raw("66 89 84 24 %s" % _le(0x160 + 2 * k), "mov         word ptr [esp+%08Xh],ax" % (0x160 + 2 * k))
    a.raw("8D 94 24 60 01 00 00", "lea         edx,[esp+00000160h]")
    a.raw("8D 84 24 80 01 00 00", "lea         eax,[esp+00000180h]")
    a.raw("56", "push        esi")
    a.raw("BE " + _le(TXT_PAUSE_VALUES), "mov         esi,%s" % _imm(TXT_PAUSE_VALUES))
    a.call("values_text_id")
    a.raw("5E", "pop         esi")
    a.raw("8D BC 24 80 01 00 00", "lea         edi,[esp+00000180h]")
    a.raw("8D 93 " + _le(TUNE_VALUES), "lea         edx,[ebx+%08Xh]" % TUNE_VALUES)
    a.raw("B8 " + _le(TXT_TOP_PAUSE[0]), "mov         eax,%s" % _imm(TXT_TOP_PAUSE[0]))
    a.call("top_text")
    # track, metres, start, driver behind the top speed
    a.raw("8B 43 20", "mov         eax,dword ptr [ebx+20h]")
    a.raw("05 " + _le(TXT_TRACK0), "add         eax,%s" % _imm(TXT_TRACK0))
    a.raw("8B D4", "mov         edx,esp")
    a.call("ch_text")
    a.raw("89 84 24 70 01 00 00", "mov         dword ptr [esp+00000170h],eax")
    a.raw("8B 43 58", "mov         eax,dword ptr [ebx+58h]")
    a.raw("05 " + _le(TXT_CH_CHAR0), "add         eax,%s" % _imm(TXT_CH_CHAR0))
    a.raw("8D 54 24 20", "lea         edx,[esp+20h]")
    a.call("ch_text")
    a.raw("89 84 24 74 01 00 00", "mov         dword ptr [esp+00000174h],eax")
    a.raw("8B 4B 20", "mov         ecx,dword ptr [ebx+20h]")
    t_mem("D9", 0, CH_LEN, "fld         dword ptr %s")
    disp = tdisp("ch_paths")
    a.raw("D8 8C 8D " + _le(disp), "fmul        dword ptr [ebp+ecx*4+%08Xh]" % disp)
    a.raw("DB 9C 24 78 01 00 00", "fistp       dword ptr [esp+00000178h]")
    t_mem("D9", 0, CH_START, "fld         dword ptr %s")
    t_mem("D8", 1, "ch_hundred", "fmul        dword ptr %s")
    a.raw("DB 9C 24 7C 01 00 00", "fistp       dword ptr [esp+0000017Ch]")
    a.raw("8B D7", "mov         edx,edi")
    a.label("pause_ch_end")
    a.raw("80 3A 00", "cmp         byte ptr [edx],0")
    a.jcc_short("je", "pause_ch_print")
    a.raw("42", "inc         edx")
    a.jmp_short("pause_ch_end")
    a.label("pause_ch_print")
    a.raw("FF B4 24 74 01 00 00", "push        dword ptr [esp+00000174h]")    # driver
    a.raw("FF B4 24 80 01 00 00", "push        dword ptr [esp+00000180h]")    # start in percent
    a.raw("FF B4 24 80 01 00 00", "push        dword ptr [esp+00000180h]")    # metres
    a.raw("FF B4 24 7C 01 00 00", "push        dword ptr [esp+0000017Ch]")    # track
    a.raw("68 " + _le(TXT_CH_P_DRAW), "push        %s" % _imm(TXT_CH_P_DRAW))
    a.raw("52", "push        edx")
    a.call("tune_printf")
    a.raw("83 C4 18", "add         esp,18h")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("8D 4C 24 20", "lea         ecx,[esp+20h]")
    a.call(STR_DTOR)
    # the medals behind them (strings at +0, +20h, +40h, their texts at +170h..+178h)
    medal_times(0x170)
    a.raw("8B D7", "mov         edx,edi")
    a.label("pause_ch_end2")
    a.raw("80 3A 00", "cmp         byte ptr [edx],0")
    a.jcc_short("je", "pause_ch_medals")
    a.raw("42", "inc         edx")
    a.jmp_short("pause_ch_end2")
    a.label("pause_ch_medals")
    a.raw("FF B4 24 78 01 00 00", "push        dword ptr [esp+00000178h]")    # bronze
    a.raw("FF B4 24 78 01 00 00", "push        dword ptr [esp+00000178h]")    # silver
    a.raw("FF B4 24 78 01 00 00", "push        dword ptr [esp+00000178h]")    # gold
    a.raw("68 " + _le(TXT_CH_P_MEDALS), "push        %s" % _imm(TXT_CH_P_MEDALS))
    a.raw("52", "push        edx")
    a.call("tune_printf")
    a.raw("83 C4 14", "add         esp,14h")
    medal_strings_free()
    a.raw("68 " + _le(PAUSE_Y_VALUES), "push        %s" % _imm(PAUSE_Y_VALUES))
    a.raw("8D 84 24 84 01 00 00", "lea         eax,[esp+00000184h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.jmp("pause_info_done")

    # The ghost's file name at race start and restart: in a challenge, an empty name; in a race
    # of the tuning class, the phantom of its preset (ph_fmt). eax is free here: the track, the
    # format's last argument.
    for k, (va, orig, str_off) in enumerate(CH_GHOST_HOOKS):
        a.label("ch_ghost%d" % k)
        raw = bytes.fromhex(orig)
        disp, value = struct.unpack_from("<II", raw, 6)
        a.raw("8B 44 24 0C", "mov         eax,dword ptr [esp+0Ch]")
        a.raw("83 C4 10", "add         esp,10h")                                   # displaced
        a.raw(raw[3:].hex(" "), "mov         dword ptr [esp+%08Xh],%s" % (disp, _imm(value)))
        a.raw("60", "pushad")
        a.call("tune_base")
        t_active()
        a.jcc_short("je", "ch_ghost%d_class" % k)
        t_mem("8B", 0, CH_BEST, "mov         eax,dword ptr %s")
        t_lea("ecx", "ch_no_file")                    # no best time yet: no ghost
        a.raw("85 C0", "test        eax,eax")
        a.jcc_short("je", "ch_ghost%d_fmt" % k)
        a.call("ch_phantom_fmt")                      # the best run of this challenge
        a.label("ch_ghost%d_fmt" % k)
        a.raw("50", "push        eax")
        a.raw("51", "push        ecx")
        a.raw("8D 84 24 " + _le(str_off + 0x28), "lea         eax,[esp+%08Xh]" % (str_off + 0x28))
        a.raw("50", "push        eax")
        a.call(STR_FORMAT)
        a.raw("83 C4 0C", "add         esp,0Ch")
        a.jmp_short("ch_ghost%d_done" % k)
        a.label("ch_ghost%d_class" % k)
        a.call(GP_GET)
        a.raw("8B 40 10", "mov         eax,dword ptr [eax+10h]")              # the class
        a.raw("83 F8 05", "cmp         eax,5")
        a.jcc_short("jne", "ch_ghost%d_done" % k)
        a.call("ph_fmt")
        a.raw("FF 74 24 1C", "push        dword ptr [esp+1Ch]")               # the track (eax of pushad)
        a.raw("50", "push        eax")
        a.raw("51", "push        ecx")
        a.raw("8D 84 24 " + _le(str_off + 0x2C), "lea         eax,[esp+%08Xh]" % (str_off + 0x2C))
        a.raw("50", "push        eax")
        a.call(STR_FORMAT)
        a.raw("83 C4 10", "add         esp,10h")
        a.label("ch_ghost%d_done" % k)
        a.raw("61", "popad")
        a.jmp(va + len(raw))

    def ch_page(page):                   # Menu::SetPage(page), esi = menu
        a.raw("6A %02X" % page, "push        %s" % _imm(page))
        a.raw("8B CE", "mov         ecx,esi")
        a.call(PAGE_SET)

    def ch_select(item):
        a.raw("C7 86 48 01 00 00 %s" % _le(item), "mov         dword ptr [esi+00000148h],%s" % _imm(item))

    def ch_label(y, buf):                # Menu::AddLabel(text at [esp+buf], y + CH_LINES_DY), esi = menu
        t_mem("8B", 0, CH_LINES_DY, "mov         eax,dword ptr %s")
        a.raw("05 " + _le(y), "add         eax,%s" % _imm(y))
        a.raw("50", "push        eax")
        a.raw("8D 84 24 " + _le(buf + 4), "lea         eax,[esp+%08Xh]" % (buf + 4))
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(ADD_LABEL)

    # Swaps the fields CH_SWAP of GameParameters with CH_SAVE. Keeps all registers.
    a.label("ch_swap")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_near("je", "ch_swap_done")
    for k, off in enumerate(CH_SWAP):
        a.raw("8B 83 " + _le(off), "mov         eax,dword ptr [ebx+%08Xh]" % off)
        t_mem("8B", 1, CH_SAVE + 4 * k, "mov         ecx,dword ptr %s")
        a.raw("89 8B " + _le(off), "mov         dword ptr [ebx+%08Xh],ecx" % off)
        t_mem("89", 0, CH_SAVE + 4 * k, "mov         dword ptr %s,eax")
    a.label("ch_swap_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # ... only while a challenge is drawn (around the two writes of settings.dat). Keeps all registers.
    a.label("ch_swap_if")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_active()
    a.jcc_short("je", "ch_swap_if_done")
    a.call("ch_swap")
    a.label("ch_swap_if_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # A draw begins: the player's settings go to CH_SAVE (once). Keeps all registers.
    a.label("ch_arm")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_active()
    a.jcc_short("jne", "ch_arm_done")
    a.call("tune_defaults")              # the player's tuning values get their marker first: else
    a.call("ch_swap")                    # the race start would put the defaults over the challenge's
    t_store(CH_ACTIVE, 1)
    a.label("ch_arm_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The challenge ends (back to the race mode page or the main menu): the player's settings
    # come back. Keeps all registers.
    a.label("ch_disarm")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_active()
    a.jcc_short("je", "ch_disarm_done")
    a.call("ch_swap")
    t_store(CH_ACTIVE, 0)
    a.label("ch_disarm_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # -- saved challenges (1.12) ---------------------------------------------------------------
    # The list file STR_CHL_FILE: CHL_ENTRY bytes per challenge (CHL_FIELDS), oldest first; the
    # list page counts them newest first. Every routine opens and closes the file itself.

    # eax = a handle of the list file (made when missing; read and write) or -1. ebp = tune_T.
    # Clobbers ecx, edx.
    a.label("chl_open")
    a.raw("6A 00", "push        0")
    a.raw("68 80 00 00 00", "push        80h")
    a.raw("6A 04", "push        4")                           # OPEN_ALWAYS
    a.raw("6A 00", "push        0")
    a.raw("6A 03", "push        3")                           # others may read and write
    a.raw("68 00 00 00 C0", "push        0C0000000h")         # GENERIC_READ | GENERIC_WRITE
    t_lea("eax", "chl_file")
    a.raw("50", "push        eax")
    t_call_import(IMP_CREATEFILE)
    a.raw("C3", "ret")

    # eax = handle, ecx = entry: the file pointer to the entry. Clobbers eax, ecx, edx.
    a.label("chl_seek")
    a.raw("6A 00", "push        0")                           # FILE_BEGIN
    a.raw("6A 00", "push        0")
    a.raw("C1 E1 05", "shl         ecx,5")
    a.raw("51", "push        ecx")
    a.raw("50", "push        eax")
    t_call_import(IMP_SETFILEPOINTER)
    a.raw("C3", "ret")

    # eax = handle: eax = the number of entries, the file pointer at the end. Clobbers ecx, edx.
    a.label("chl_count")
    a.raw("6A 02", "push        2")                           # FILE_END
    a.raw("6A 00", "push        0")
    a.raw("6A 00", "push        0")
    a.raw("50", "push        eax")
    t_call_import(IMP_SETFILEPOINTER)
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_short("jne", "chl_count_ok")
    a.raw("33 C0", "xor         eax,eax")
    a.label("chl_count_ok")
    a.raw("C1 E8 05", "shr         eax,5")
    a.raw("C3", "ret")

    # eax = handle, edx = CHL_ENTRY bytes: one entry from / to the file pointer. Clobbers eax, ecx, edx.
    for name, imp in (("chl_read", IMP_READFILE), ("chl_write", IMP_WRITEFILE)):
        a.label(name)
        a.raw("6A 00", "push        0")                       # the bytes done
        a.raw("8B CC", "mov         ecx,esp")
        a.raw("6A 00", "push        0")
        a.raw("51", "push        ecx")
        a.raw("6A %02X" % CHL_ENTRY, "push        %s" % _imm(CHL_ENTRY))
        a.raw("52", "push        edx")
        a.raw("50", "push        eax")
        t_call_import(imp)
        a.raw("59", "pop         ecx")
        a.raw("C3", "ret")

    # eax = handle: closes it. Clobbers eax, ecx, edx.
    a.label("chl_close")
    a.raw("50", "push        eax")
    t_call_import(IMP_CLOSEHANDLE)
    a.raw("C3", "ret")

    # The challenge drawn (CH_DAY, CH_SEED0, CH_VER): CH_SAVED = its entry or -1, CH_BEST = its best time
    # (the entry's; a daily one of today: DAILY_ENTRY's) or 0. ebx = GameParameters, ebp = tune_T.
    # Clobbers eax, ecx, edx.
    a.label("chl_find")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("53", "push        ebx")
    t_store(CH_SAVED, 0xFFFFFFFF)
    t_store(CH_BEST, 0)
    a.call("chl_open")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_near("je", "chl_find_daily")
    a.raw("8B F0", "mov         esi,eax")
    a.call("chl_count")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("33 C9", "xor         ecx,ecx")
    a.call("chl_seek")
    a.raw("83 EC 20", "sub         esp,20h")
    a.raw("33 DB", "xor         ebx,ebx")
    a.label("chl_find_loop")
    a.raw("3B DF", "cmp         ebx,edi")
    a.jcc_short("jae", "chl_find_close")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("chl_read")
    a.raw("8B 04 24", "mov         eax,dword ptr [esp]")
    t_mem("3B", 0, CH_DAY, "cmp         eax,dword ptr %s")
    a.jcc_short("jne", "chl_find_next")
    a.raw("8B 44 24 04", "mov         eax,dword ptr [esp+4]")
    t_mem("3B", 0, CH_SEED0, "cmp         eax,dword ptr %s")
    a.jcc_short("jne", "chl_find_next")
    a.raw("0F B6 44 24 1D", "movzx       eax,byte ptr [esp+1Dh]")          # the entry's draw version
    a.raw("83 F8 01", "cmp         eax,1")
    a.raw("83 D0 00", "adc         eax,0")                              # 0 (saved before 1.12-pre) is 1
    t_mem("3B", 0, CH_VER, "cmp         eax,dword ptr %s")
    a.jcc_short("jne", "chl_find_next")
    t_mem("89", 3, CH_SAVED, "mov         dword ptr %s,ebx")
    a.raw("8B 44 24 08", "mov         eax,dword ptr [esp+8]")
    t_mem("89", 0, CH_BEST, "mov         dword ptr %s,eax")
    a.jmp_short("chl_find_close")
    a.label("chl_find_next")
    a.raw("43", "inc         ebx")
    a.jmp_short("chl_find_loop")
    a.label("chl_find_close")
    a.raw("83 C4 20", "add         esp,20h")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_close")
    a.label("chl_find_daily")
    a.raw("5B", "pop         ebx")
    t_mem("8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "chl_find_done")
    a.raw("81 BB %s %s" % (_le(DAILY_ENTRY), _le(DAILY_MAGIC)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (DAILY_ENTRY, _imm(DAILY_MAGIC)))
    a.jcc_short("jne", "chl_find_done")
    a.raw("3B 83 " + _le(DAILY_ENTRY + 4), "cmp         eax,dword ptr [ebx+%08Xh]" % (DAILY_ENTRY + 4))
    a.jcc_short("jne", "chl_find_done")
    a.raw("8B 83 " + _le(DAILY_ENTRY + 8), "mov         eax,dword ptr [ebx+%08Xh]" % (DAILY_ENTRY + 8))
    t_mem("89", 0, CH_BEST, "mov         dword ptr %s,eax")
    a.label("chl_find_done")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("C3", "ret")

    # Saves the challenge drawn, unless it is saved already: one entry at the end of the list
    # file; a random one with a best time also gets its phantom (chal-current -> chal-<seed>).
    # ebx = GameParameters, ebp = tune_T. Keeps all registers.
    a.label("ch_save")
    a.raw("60", "pushad")
    t_active()
    a.jcc_near("je", "ch_save_done")
    t_mem("8B", 0, CH_SAVED, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("jns", "ch_save_done")
    a.raw("83 EC 20", "sub         esp,20h")
    t_mem("8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.raw("89 04 24", "mov         dword ptr [esp],eax")
    t_mem("8B", 0, CH_SEED0, "mov         eax,dword ptr %s")
    a.raw("89 44 24 04", "mov         dword ptr [esp+4],eax")
    t_mem("8B", 0, CH_BEST, "mov         eax,dword ptr %s")
    a.raw("89 44 24 08", "mov         dword ptr [esp+8],eax")
    a.raw("8B 4B 20", "mov         ecx,dword ptr [ebx+20h]")
    a.raw("89 4C 24 0C", "mov         dword ptr [esp+0Ch],ecx")
    t_mem("D9", 0, CH_LEN, "fld         dword ptr %s")
    disp = tdisp("ch_paths")
    a.raw("D8 8C 8D " + _le(disp), "fmul        dword ptr [ebp+ecx*4+%08Xh]" % disp)
    a.raw("DB 5C 24 10", "fistp       dword ptr [esp+10h]")
    t_mem("D9", 0, CH_START, "fld         dword ptr %s")
    t_mem("D8", 1, "ch_hundred", "fmul        dword ptr %s")
    a.raw("DB 5C 24 14", "fistp       dword ptr [esp+14h]")
    a.raw("8D 93 " + _le(TUNE_VALUES), "lea         edx,[ebx+%08Xh]" % TUNE_VALUES)
    a.call("tune_top")
    a.raw("89 44 24 18", "mov         dword ptr [esp+18h],eax")
    t_mem("8B", 0, CH_VER, "mov         eax,dword ptr %s")
    a.raw("C1 E0 %02X" % CHL_VER_SHIFT, "shl         eax,%s" % _imm(CHL_VER_SHIFT))
    a.raw("0B 43 58", "or          eax,dword ptr [ebx+58h]")          # the character and the draw version
    a.raw("89 44 24 1C", "mov         dword ptr [esp+1Ch],eax")
    a.call("chl_open")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_near("je", "ch_save_free")
    a.raw("8B F0", "mov         esi,eax")
    a.call("chl_count")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("chl_write")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_close")
    t_mem("89", 7, CH_SAVED, "mov         dword ptr %s,edi")
    t_mem("8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "ch_save_free")
    t_mem("8B", 0, CH_BEST, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ch_save_free")
    a.raw("83 EC 40", "sub         esp,40h")
    t_mem("FF", 6, CH_SEED0, "push        dword ptr %s")
    t_lea("eax", "ch_chal_fmt")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")
    a.raw("50", "push        eax")
    t_call_import(IMP_WSPRINTF)
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("6A 00", "push        0")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    t_lea("eax", "ch_chal_cur")
    a.raw("50", "push        eax")
    t_call_import(IMP_COPYFILE)
    a.raw("83 C4 40", "add         esp,40h")
    a.label("ch_save_free")
    a.raw("83 C4 20", "add         esp,20h")
    a.label("ch_save_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # CH_BEST into the entry CH_SAVED of the list file. ebp = tune_T. Keeps all registers.
    a.label("chl_set_best")
    a.raw("60", "pushad")
    a.call("chl_open")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_short("je", "chl_set_best_done")
    a.raw("8B F0", "mov         esi,eax")
    a.raw("83 EC 20", "sub         esp,20h")
    t_mem("8B", 1, CH_SAVED, "mov         ecx,dword ptr %s")
    a.call("chl_seek")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("chl_read")
    t_mem("8B", 0, CH_BEST, "mov         eax,dword ptr %s")
    a.raw("89 44 24 08", "mov         dword ptr [esp+8],eax")
    a.raw("8B C6", "mov         eax,esi")
    t_mem("8B", 1, CH_SAVED, "mov         ecx,dword ptr %s")
    a.call("chl_seek")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("chl_write")
    a.raw("83 C4 20", "add         esp,20h")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_close")
    a.label("chl_set_best_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # Deletes entry ecx of the list file (the later ones move up one place) and, for a random
    # challenge, its phantom. CH_SAVED follows. ebp = tune_T. Keeps all registers.
    a.label("chl_delete")
    a.raw("60", "pushad")
    a.raw("8B F9", "mov         edi,ecx")
    a.call("chl_open")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_near("je", "chl_delete_done")
    a.raw("8B F0", "mov         esi,eax")
    a.call("chl_count")
    a.raw("8B D8", "mov         ebx,eax")
    a.raw("3B FB", "cmp         edi,ebx")
    a.jcc_near("jae", "chl_delete_close")
    a.raw("83 EC 20", "sub         esp,20h")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B CF", "mov         ecx,edi")
    a.call("chl_seek")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("chl_read")
    a.raw("83 3C 24 00", "cmp         dword ptr [esp],0")
    a.jcc_short("jne", "chl_delete_saved")                # a daily phantom stays (the day's best)
    a.raw("83 EC 40", "sub         esp,40h")
    a.raw("FF 74 24 44", "push        dword ptr [esp+44h]")     # the seed
    t_lea("eax", "ch_chal_fmt")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")
    a.raw("50", "push        eax")
    t_call_import(IMP_WSPRINTF)
    a.raw("83 C4 0C", "add         esp,0Ch")
    t_lea("eax", "upd_kernel32")
    a.raw("50", "push        eax")
    t_call_import(IMP_LOADLIBRARY)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "chl_delete_kept")
    t_lea("ecx", "chl_delete_file")
    a.raw("51", "push        ecx")
    a.raw("50", "push        eax")
    t_call_import(IMP_GETPROCADDRESS)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "chl_delete_kept")
    a.raw("8B CC", "mov         ecx,esp")
    a.raw("51", "push        ecx")
    a.raw("FF D0", "call        eax")                     # DeleteFileA
    a.label("chl_delete_kept")
    a.raw("83 C4 40", "add         esp,40h")
    a.label("chl_delete_saved")                           # CH_SAVED: gone, or one place up
    t_mem("8B", 0, CH_SAVED, "mov         eax,dword ptr %s")
    a.raw("3B C7", "cmp         eax,edi")
    a.jcc_short("jl", "chl_delete_shift")
    a.jcc_short("jne", "chl_delete_later")
    t_store(CH_SAVED, 0xFFFFFFFF)
    a.raw("83 3C 24 00", "cmp         dword ptr [esp],0")
    a.jcc_short("jne", "chl_delete_shift")
    t_store(CH_BEST, 0)                                   # its phantom is gone
    a.jmp_short("chl_delete_shift")
    a.label("chl_delete_later")
    a.raw("48", "dec         eax")
    t_mem("89", 0, CH_SAVED, "mov         dword ptr %s,eax")
    a.label("chl_delete_shift")
    a.raw("47", "inc         edi")
    a.label("chl_delete_move")
    a.raw("3B FB", "cmp         edi,ebx")
    a.jcc_short("jae", "chl_delete_cut")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B CF", "mov         ecx,edi")
    a.call("chl_seek")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("chl_read")
    a.raw("8D 4F FF", "lea         ecx,[edi-1]")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_seek")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("chl_write")
    a.raw("47", "inc         edi")
    a.jmp_short("chl_delete_move")
    a.label("chl_delete_cut")
    a.raw("8D 4B FF", "lea         ecx,[ebx-1]")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_seek")
    a.raw("56", "push        esi")
    t_call_import(IMP_SETENDOFFILE)
    a.raw("83 C4 20", "add         esp,20h")
    a.label("chl_delete_close")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_close")
    a.label("chl_delete_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The phantom file of the challenge drawn: ecx = a wsprintf format, eax = its argument
    # (daily-<day>, chal-<seed> when saved, chal-current). ebp = tune_T. Clobbers edx.
    a.label("ch_phantom_fmt")
    t_mem("8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    t_lea("ecx", "ch_daily_fmt")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "ch_phantom_fmt_done")
    t_mem("8B", 0, CH_SEED0, "mov         eax,dword ptr %s")
    t_lea("ecx", "ch_chal_fmt")
    t_mem("8B", 2, CH_SAVED, "mov         edx,dword ptr %s")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("jns", "ch_phantom_fmt_done")
    t_lea("ecx", "ch_chal_cur")
    a.label("ch_phantom_fmt_done")
    a.raw("C3", "ret")

    # The texts of the best time line: eax = with a time, edx = without one ("heute" for the
    # daily challenge of today). ebp = tune_T. Clobbers ecx.
    a.label("ch_best_ids")
    t_mem("8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ch_best_ids_any")
    a.call("ch_today")
    t_mem("3B", 0, CH_DAY, "cmp         eax,dword ptr %s")
    a.jcc_short("jne", "ch_best_ids_any")
    a.raw("B8 " + _le(TXT_CH_BEST), "mov         eax,%s" % _imm(TXT_CH_BEST))
    a.raw("BA " + _le(TXT_CH_BEST_NONE), "mov         edx,%s" % _imm(TXT_CH_BEST_NONE))
    a.raw("C3", "ret")
    a.label("ch_best_ids_any")
    a.raw("B8 " + _le(TXT_CH_BEST_ANY), "mov         eax,%s" % _imm(TXT_CH_BEST_ANY))
    a.raw("BA " + _le(TXT_CH_BEST_ANY_NONE), "mov         edx,%s" % _imm(TXT_CH_BEST_ANY_NONE))
    a.raw("C3", "ret")

    # eax = a typed seed (challenge_parse_seed): eax = the seed, edx = its draw version, or edx = 0
    # when the text is no seed (a character other than a digit, a number above 2^32 - 1, a version
    # that does not exist). Leading zeros are skipped; up to CH_SEED_DIGITS digits are a seed of
    # version 1, the digits before the last CH_SEED_DIGITS the version. Clobbers ecx.
    a.label("ch_parse")
    a.raw("56", "push        esi")
    a.raw("53", "push        ebx")
    a.raw("8B F0", "mov         esi,eax")
    a.label("ch_parse_zero")
    a.raw("80 3E 30", "cmp         byte ptr [esi],30h")
    a.jcc_short("jne", "ch_parse_count")
    a.raw("46", "inc         esi")
    a.jmp_short("ch_parse_zero")
    a.label("ch_parse_count")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("ch_parse_count_char")
    a.raw("0F B6 04 0E", "movzx       eax,byte ptr [esi+ecx]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ch_parse_counted")
    a.raw("83 E8 30", "sub         eax,30h")
    a.raw("83 F8 09", "cmp         eax,9")
    a.jcc_short("ja", "ch_parse_bad")
    a.raw("41", "inc         ecx")
    a.jmp_short("ch_parse_count_char")
    a.label("ch_parse_counted")
    a.raw("BB 01 00 00 00", "mov         ebx,1")
    a.raw("83 E9 %02X" % CH_SEED_DIGITS, "sub         ecx,%s" % _imm(CH_SEED_DIGITS))
    a.jcc_short("jle", "ch_parse_seed")
    a.raw("83 F9 05", "cmp         ecx,5")
    a.jcc_short("ja", "ch_parse_bad")
    a.raw("33 DB", "xor         ebx,ebx")
    a.label("ch_parse_version")
    a.raw("0F B6 06", "movzx       eax,byte ptr [esi]")
    a.raw("83 E8 30", "sub         eax,30h")
    a.raw("6B DB 0A", "imul        ebx,ebx,0Ah")
    a.raw("03 D8", "add         ebx,eax")
    a.raw("46", "inc         esi")
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "ch_parse_version")
    a.raw("83 FB %02X" % CH_DRAW_VERSION, "cmp         ebx,%s" % _imm(CH_DRAW_VERSION))
    a.jcc_short("ja", "ch_parse_bad")
    a.label("ch_parse_seed")
    a.raw("33 C0", "xor         eax,eax")
    a.label("ch_parse_char")
    a.raw("0F B6 0E", "movzx       ecx,byte ptr [esi]")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "ch_parse_done")
    a.raw("83 E9 30", "sub         ecx,30h")
    a.raw("BA 0A 00 00 00", "mov         edx,0Ah")
    a.raw("F7 E2", "mul         eax,edx")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("jne", "ch_parse_bad")
    a.raw("03 C1", "add         eax,ecx")
    a.jcc_short("jb", "ch_parse_bad")
    a.raw("46", "inc         esi")
    a.jmp_short("ch_parse_char")
    a.label("ch_parse_done")
    a.raw("8B D3", "mov         edx,ebx")
    a.raw("5B", "pop         ebx")
    a.raw("5E", "pop         esi")
    a.raw("C3", "ret")
    a.label("ch_parse_bad")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("5B", "pop         ebx")
    a.raw("5E", "pop         esi")
    a.raw("C3", "ret")

    # In place of the name page's strchr(allowed characters, typed character) at 0x421DA7: while
    # the page takes a seed, only the digits; else the game's own (letters, digits, äöüÄÖÜß-.!).
    a.label("name_char")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov("eax", GP_POINTER)
    a.raw("5D", "pop         ebp")
    a.raw("83 B8 %s %02X" % (_le(OWN_FLAG), OWN_FLAG_SEED), "cmp         dword ptr [eax+%08Xh],%s" % (OWN_FLAG, _imm(OWN_FLAG_SEED)))
    a.jcc_near("jne", STRCHR)
    a.raw("8B 44 24 08", "mov         eax,dword ptr [esp+8]")
    a.raw("83 E8 30", "sub         eax,30h")
    a.raw("83 F8 0A", "cmp         eax,0Ah")
    a.raw("1B C0", "sbb         eax,eax")                     # -1: a digit (any non-zero takes it), 0: not
    a.raw("C3", "ret")

    # Draws the entry CHL_SEL of the list page (newest first): its day, its seed, its version, CH_SAVED and
    # CH_BEST. ebx = GameParameters, ebp = tune_T. Keeps all registers.
    a.label("chl_load")
    a.raw("60", "pushad")
    a.call("chl_open")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_near("je", "chl_load_done")
    a.raw("8B F0", "mov         esi,eax")
    a.call("chl_count")
    a.raw("8B F8", "mov         edi,eax")
    t_mem("8B", 1, CHL_SEL, "mov         ecx,dword ptr %s")
    a.raw("3B CF", "cmp         ecx,edi")
    a.jcc_short("jae", "chl_load_close")
    a.raw("8B C7", "mov         eax,edi")
    a.raw("2B C1", "sub         eax,ecx")
    a.raw("48", "dec         eax")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_seek")
    a.raw("83 EC 20", "sub         esp,20h")
    a.raw("8B C6", "mov         eax,esi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("chl_read")
    a.raw("8B 04 24", "mov         eax,dword ptr [esp]")
    t_mem("89", 0, CH_DAY, "mov         dword ptr %s,eax")
    a.raw("0F B6 44 24 1D", "movzx       eax,byte ptr [esp+1Dh]")          # the entry's draw version
    a.raw("83 F8 01", "cmp         eax,1")
    a.raw("83 D0 00", "adc         eax,0")                              # 0 (saved before 1.12-pre) is 1
    t_mem("89", 0, CH_VER, "mov         dword ptr %s,eax")
    a.call("ch_arm")
    a.raw("8B 44 24 04", "mov         eax,dword ptr [esp+4]")
    a.call("ch_draw")
    a.call("chl_find")
    a.raw("83 C4 20", "add         esp,20h")
    a.label("chl_load_close")
    a.raw("8B C6", "mov         eax,esi")
    a.call("chl_close")
    a.label("chl_load_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # Item ecx of the page (esi = menu) says "Speichern" or, once the challenge is saved,
    # "Gespeichert". ebp = tune_T. Keeps all registers.
    a.label("ch_save_text")
    a.raw("60", "pushad")
    a.raw("8B F9", "mov         edi,ecx")
    a.raw("B8 " + _le(TXT_CH_SAVE), "mov         eax,%s" % _imm(TXT_CH_SAVE))
    disp = tdisp(CH_SAVED)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_short("jl", "ch_save_text_set")
    a.raw("B8 " + _le(TXT_CH_SAVED), "mov         eax,%s" % _imm(TXT_CH_SAVED))
    a.label("ch_save_text_set")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    a.raw("8B D4", "mov         edx,esp")
    a.call("ch_text")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("8B C7", "mov         eax,edi")
    a.call("item_setstr")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # A label with a text from the text file. eax = text id, edx = y, esi = menu.
    a.label("tune_label")
    a.raw("52", "push        edx")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    get_text("50", "push        eax")
    a.raw("FF 74 24 1C", "push        dword ptr [esp+1Ch]")          # y
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 20", "add         esp,20h")
    a.raw("C3", "ret")

    # The list page (ecx = menu): CHL_ROWS rows from CHL_TOP (buttons; labels behind the last
    # entry), "Spielen", "Löschen", "Seed eingeben", "Zurück", then "n von m", the lines of the
    # challenge drawn (the selected one) and the title. Frame: +0 a std::string, +20h an entry,
    # +40h the handle, +44h the number of entries, +48h the seed drawn before, +4Ch / +50h the
    # row's colour tags, +80h the text, from CHL_F_BEST per row its best time (0: none), opening
    # and closing tag. A row's best time is a label of the second column (after all other items,
    # so the item numbers stay) in its medal's colour: the row's seed is drawn for the medal times
    # (ch_draw only computes), and the challenge drawn before is drawn again after the rows.
    CHL_F_BEST = 0x180
    CHL_F_OPEN, CHL_F_CLOSE = CHL_F_BEST + 4 * CHL_ROWS, CHL_F_BEST + 8 * CHL_ROWS
    CHL_FRAME = CHL_F_BEST + 12 * CHL_ROWS
    a.label("chl_build")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    a.raw("81 EC " + _le(CHL_FRAME), "sub         esp,%s" % _imm(CHL_FRAME))
    a.raw("C7 44 24 44 00 00 00 00", "mov         dword ptr [esp+44h],0")
    a.call("chl_open")
    a.raw("89 44 24 40", "mov         dword ptr [esp+40h],eax")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_short("je", "chl_build_rows")
    a.call("chl_count")
    a.raw("89 44 24 44", "mov         dword ptr [esp+44h],eax")
    a.label("chl_build_rows")
    t_mem("8B", 0, CH_SEED0, "mov         eax,dword ptr %s")
    a.raw("89 44 24 48", "mov         dword ptr [esp+48h],eax")
    a.raw("8B 44 24 44", "mov         eax,dword ptr [esp+44h]")
    t_mem("89", 0, CHL_COUNT, "mov         dword ptr %s,eax")
    a.raw("33 FF", "xor         edi,edi")
    a.label("chl_build_row")
    t_mem("8B", 0, CHL_TOP, "mov         eax,dword ptr %s")
    a.raw("03 C7", "add         eax,edi")
    a.raw("3B 44 24 44", "cmp         eax,dword ptr [esp+44h]")
    a.jcc_near("jae", "chl_build_empty")
    a.raw("8B 4C 24 44", "mov         ecx,dword ptr [esp+44h]")
    a.raw("2B C8", "sub         ecx,eax")
    a.raw("49", "dec         ecx")
    a.raw("8B 44 24 40", "mov         eax,dword ptr [esp+40h]")
    a.call("chl_seek")
    a.raw("8B 44 24 40", "mov         eax,dword ptr [esp+40h]")
    a.raw("8D 54 24 20", "lea         edx,[esp+20h]")
    a.call("chl_read")
    t_lea("eax", "ch_tag_none")                                           # the colour: none
    a.raw("89 44 24 4C", "mov         dword ptr [esp+4Ch],eax")
    a.raw("89 44 24 50", "mov         dword ptr [esp+50h],eax")
    a.raw("83 7C 24 28 00", "cmp         dword ptr [esp+28h],0")            # no best time
    a.jcc_short("je", "chl_build_text")
    t_active()
    a.jcc_short("je", "chl_build_text")
    a.raw("8B 44 24 24", "mov         eax,dword ptr [esp+24h]")            # the seed
    a.call("ch_draw")
    a.raw("8D 44 24 28", "lea         eax,[esp+28h]")                      # the best time
    a.call("ch_tags")
    a.raw("89 44 24 4C", "mov         dword ptr [esp+4Ch],eax")
    a.raw("89 54 24 50", "mov         dword ptr [esp+50h],edx")
    a.label("chl_build_text")
    for src, dst in ((0x28, CHL_F_BEST), (0x4C, CHL_F_OPEN), (0x50, CHL_F_CLOSE)):   # best time, tags
        a.raw("8B 44 24 %02X" % src, "mov         eax,dword ptr [esp+%s]" % _imm(src))
        a.raw("89 84 BC " + _le(dst), "mov         dword ptr [esp+edi*4+%08Xh],eax" % dst)   # ... of the row
    a.raw("8B 44 24 2C", "mov         eax,dword ptr [esp+2Ch]")            # the track
    a.raw("05 " + _le(TXT_TRACK0), "add         eax,%s" % _imm(TXT_TRACK0))
    a.raw("8B D4", "mov         edx,esp")
    a.call("ch_text")
    a.raw("FF 74 24 38", "push        dword ptr [esp+38h]")                # km/h
    a.raw("FF 74 24 38", "push        dword ptr [esp+38h]")                # start in percent
    a.raw("FF 74 24 38", "push        dword ptr [esp+38h]")                # metres
    a.raw("50", "push        eax")                                        # the track
    a.raw("8B 44 24 30", "mov         eax,dword ptr [esp+30h]")            # the day
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "chl_build_random")
    a.call("ch_date")
    a.raw("51", "push        ecx")                                        # month
    a.raw("50", "push        eax")                                        # day of the month
    a.raw("68 " + _le(TXT_CHL_ROW_DAILY), "push        %s" % _imm(TXT_CHL_ROW_DAILY))
    a.raw("8D 84 24 9C 00 00 00", "lea         eax,[esp+0000009Ch]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 20", "add         esp,20h")
    a.jmp_short("chl_build_add")
    a.label("chl_build_random")
    a.raw("68 " + _le(TXT_CHL_ROW), "push        %s" % _imm(TXT_CHL_ROW))
    a.raw("8D 84 24 94 00 00 00", "lea         eax,[esp+00000094h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 18", "add         esp,18h")
    a.label("chl_build_add")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("6B C7 %02X" % CHL_Y_ROW_STEP, "imul        eax,edi,%s" % _imm(CHL_Y_ROW_STEP))
    a.raw("83 C0 %02X" % CHL_Y_ROW0, "add         eax,%s" % _imm(CHL_Y_ROW0))
    a.raw("50", "push        eax")
    a.raw("8D 84 24 84 00 00 00", "lea         eax,[esp+00000084h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_BUTTON)
    a.jmp_short("chl_build_next")
    a.label("chl_build_empty")                                           # no entry: an empty label
    a.raw("C7 84 BC %s 00 00 00 00" % _le(CHL_F_BEST), "mov         dword ptr [esp+edi*4+%08Xh],0" % CHL_F_BEST)
    a.raw("6B C7 %02X" % CHL_Y_ROW_STEP, "imul        eax,edi,%s" % _imm(CHL_Y_ROW_STEP))
    a.raw("83 C0 %02X" % CHL_Y_ROW0, "add         eax,%s" % _imm(CHL_Y_ROW0))
    a.raw("50", "push        eax")
    t_lea("eax", "ch_no_file")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.label("chl_build_next")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % CHL_ROWS, "cmp         edi,%s" % _imm(CHL_ROWS))
    a.jcc_near("jb", "chl_build_row")
    a.raw("8B 44 24 40", "mov         eax,dword ptr [esp+40h]")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_short("je", "chl_build_buttons")
    a.call("chl_close")
    t_active()
    a.jcc_short("je", "chl_build_buttons")
    a.raw("8B 44 24 48", "mov         eax,dword ptr [esp+48h]")            # the challenge drawn before, again
    a.call("ch_draw")
    a.label("chl_build_buttons")
    for text_id in (TXT_CHL_PLAY, TXT_CHL_DELETE, TXT_CHL_SEED):              # items CHL_ROWS..
        a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
        a.raw("BA " + _le(CHL_Y_BUTTONS), "mov         edx,%s" % _imm(CHL_Y_BUTTONS))
        a.call("tune_button")
    a.raw("B8 " + _le(TXT_BACK), "mov         eax,%s" % _imm(TXT_BACK))
    a.raw("BA " + _le(CHL_Y_BACK), "mov         edx,%s" % _imm(CHL_Y_BACK))
    a.call("tune_button")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    for k, x in enumerate(CHL_X_BUTTONS):
        item_float(CHL_ITEM_PLAY + k, 0x24, x)
    for k in range(CHL_ROWS):
        item_float(k, 0x24, CHL_X_ROWS)
    a.raw("83 7C 24 44 00", "cmp         dword ptr [esp+44h],0")
    a.jcc_short("jne", "chl_build_have")
    a.raw("68 " + _le(TXT_CHL_EMPTY), "push        %s" % _imm(TXT_CHL_EMPTY))   # no entry at all
    a.raw("8D 84 24 84 00 00 00", "lea         eax,[esp+00000084h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("8D 94 24 80 00 00 00", "lea         edx,[esp+00000080h]")
    a.call("item_setstr")
    ch_select(CHL_ITEM_SEED)
    a.jmp("chl_build_title")
    a.label("chl_build_have")
    a.raw("FF 74 24 44", "push        dword ptr [esp+44h]")
    t_mem("8B", 0, CHL_SEL, "mov         eax,dword ptr %s")
    a.raw("40", "inc         eax")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_CHL_COUNT), "push        %s" % _imm(TXT_CHL_COUNT))
    a.raw("8D 84 24 8C 00 00 00", "lea         eax,[esp+0000008Ch]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 10", "add         esp,10h")
    a.raw("68 " + _le(CHL_Y_COUNT), "push        %s" % _imm(CHL_Y_COUNT))
    a.raw("8D 84 24 84 00 00 00", "lea         eax,[esp+00000084h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    t_active()
    a.jcc_short("je", "chl_build_times")
    t_store(CH_LINES_DY, CHL_LINES_DY)
    a.call("ch_lines")
    t_store(CH_LINES_DY, 0)
    a.label("chl_build_times")                         # the second column: the rows' best times
    a.raw("33 FF", "xor         edi,edi")
    a.label("chl_build_time")
    a.raw("8B 84 BC " + _le(CHL_F_BEST), "mov         eax,dword ptr [esp+edi*4+%08Xh]" % CHL_F_BEST)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "chl_build_time_next")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(TIME_TEXT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(STR_CSTR)
    a.raw("FF B4 BC " + _le(CHL_F_CLOSE), "push        dword ptr [esp+edi*4+%08Xh]" % CHL_F_CLOSE)
    a.raw("50", "push        eax")
    a.raw("FF B4 BC " + _le(CHL_F_OPEN + 8), "push        dword ptr [esp+edi*4+%08Xh]" % (CHL_F_OPEN + 8))
    a.raw("68 " + _le(TXT_CHL_TIME), "push        %s" % _imm(TXT_CHL_TIME))
    a.raw("8D 84 24 90 00 00 00", "lea         eax,[esp+00000090h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 14", "add         esp,14h")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("6B C7 %02X" % CHL_Y_ROW_STEP, "imul        eax,edi,%s" % _imm(CHL_Y_ROW_STEP))
    a.raw("83 C0 %02X" % CHL_Y_ROW0, "add         eax,%s" % _imm(CHL_Y_ROW0))
    a.raw("50", "push        eax")
    a.raw("8D 84 24 84 00 00 00", "lea         eax,[esp+00000084h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    bits = struct.unpack("<I", struct.pack("<f", CHL_X_TIME))[0]
    a.raw("B8 " + _le(bits), "mov         eax,%s" % _imm(bits))
    a.call("st_last_x")
    a.label("chl_build_time_next")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % CHL_ROWS, "cmp         edi,%s" % _imm(CHL_ROWS))
    a.jcc_near("jb", "chl_build_time")
    a.label("chl_build_select")
    t_mem("8B", 0, CHL_SEL, "mov         eax,dword ptr %s")
    t_mem("2B", 0, CHL_TOP, "sub         eax,dword ptr %s")
    a.raw("89 86 48 01 00 00", "mov         dword ptr [esi+00000148h],eax")
    a.label("chl_build_title")
    a.raw("B8 " + _le(TXT_CHL_TITLE), "mov         eax,%s" % _imm(TXT_CHL_TITLE))
    a.call("tune_title")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    t_mem("89", 0, CHL_PREV, "mov         dword ptr %s,eax")
    a.raw("81 C4 " + _le(CHL_FRAME), "add         esp,%s" % _imm(CHL_FRAME))
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The question page (ecx = menu): CONF_ITEM_YES, CONF_ITEM_NO (selected), what it is about,
    # the question as the title (see PAGE_CONF).
    a.label("conf_build")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    t_mem("8B", 7, CONF_KIND, "mov         edi,dword ptr %s")
    a.raw("83 FF %02X" % CONF_TUNE_RESET, "cmp         edi,%s" % _imm(CONF_TUNE_RESET))
    a.jcc_near("je", "conf_build_tune")
    a.raw("83 FF %02X" % CONF_CHL, "cmp         edi,%s" % _imm(CONF_CHL))
    a.jcc_short("jne", "conf_build_own")
    for text_id, y in zip((TXT_CONF_DELETE, TXT_CONF_CANCEL), CONF_Y_CHL):
        a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
        a.raw("BA " + _le(y), "mov         edx,%s" % _imm(y))
        a.call("tune_button")
    t_active()
    a.jcc_near("je", "conf_build_title")
    a.call("ch_lines")                                    # the challenge (the entry selected is drawn)
    a.jmp("conf_build_title")
    a.label("conf_build_own")
    a.raw("83 FF %02X" % CONF_ST_RESET, "cmp         edi,%s" % _imm(CONF_ST_RESET))
    a.jcc_near("jae", "conf_build_reset")
    a.raw("B8 " + _le(TXT_CONF_DELETE), "mov         eax,%s" % _imm(TXT_CONF_DELETE))
    a.raw("83 FF %02X" % CONF_OWN_SAVE, "cmp         edi,%s" % _imm(CONF_OWN_SAVE))
    a.jcc_short("jne", "conf_build_yes")
    a.raw("B8 " + _le(TXT_CONF_OVERWRITE), "mov         eax,%s" % _imm(TXT_CONF_OVERWRITE))
    a.label("conf_build_yes")
    a.raw("BA " + _le(CONF_Y_OWN[0]), "mov         edx,%s" % _imm(CONF_Y_OWN[0]))
    a.call("tune_button")
    a.raw("B8 " + _le(TXT_CONF_CANCEL), "mov         eax,%s" % _imm(TXT_CONF_CANCEL))
    a.raw("BA " + _le(CONF_Y_OWN[1]), "mov         edx,%s" % _imm(CONF_Y_OWN[1]))
    a.call("tune_button")
    a.raw("81 EC " + _le(OWN_VALUES_BUF), "sub         esp,%s" % _imm(OWN_VALUES_BUF))
    for item, y in ((0, OWN_Y_SLOT), (1, OWN_Y_VALUES)):  # the slot and its values, as on its page
        a.raw("B8 %s" % _le(item), "mov         eax,%s" % _imm(item))
        a.raw("8B D4", "mov         edx,esp")
        a.call("own_text")
        a.raw("68 " + _le(y), "push        %s" % _imm(y))
        a.raw("8D 44 24 04", "lea         eax,[esp+4]")
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(ADD_LABEL)
    a.raw("81 C4 " + _le(OWN_VALUES_BUF), "add         esp,%s" % _imm(OWN_VALUES_BUF))
    a.jmp("conf_build_title")
    a.label("conf_build_reset")                          # a reset (1.13): "Ja, zurücksetzen", "Abbrechen", what it clears
    for text_id, y in ((TXT_CONF_RESET, CONF_Y_OWN[0]), (TXT_CONF_CANCEL, CONF_Y_OWN[1])):
        a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
        a.raw("BA " + _le(y), "mov         edx,%s" % _imm(y))
        a.call("tune_button")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    a.raw("8D 87 " + _le(TXT_CONF_RESET_INFO0 - CONF_ST_RESET), "lea         eax,[edi+%08Xh]" % (TXT_CONF_RESET_INFO0 - CONF_ST_RESET))
    a.raw("8B D4", "mov         edx,esp")
    a.call("ch_text")
    a.raw("68 " + _le(CONF_Y_RESET_INFO), "push        %s" % _imm(CONF_Y_RESET_INFO))
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.jmp("conf_build_title")
    a.label("conf_build_tune")                           # Zurücksetzen on the edit page (1.13): the preset's name
    for text_id, y in ((TXT_CONF_RESET, CONF_Y_OWN[0]), (TXT_CONF_CANCEL, CONF_Y_OWN[1])):
        a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
        a.raw("BA " + _le(y), "mov         edx,%s" % _imm(y))
        a.call("tune_button")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")       # +0 the name (40h), +40h the line
    a.raw("8B 83 " + _le(TUNE_LAST), "mov         eax,dword ptr [ebx+%08Xh]" % TUNE_LAST)
    a.raw("83 F8 %02X" % PRESETS_ALL, "cmp         eax,%s" % _imm(PRESETS_ALL))
    a.jcc_short("jb", "conf_build_tune_name")
    a.raw("B8 " + _le(TUNE_PRESET_DEFAULT), "mov         eax,%s" % _imm(TUNE_PRESET_DEFAULT))
    a.label("conf_build_tune_name")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_preset_name")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_CONF_TUNE_INFO), "push        %s" % _imm(TXT_CONF_TUNE_INFO))
    a.raw("8D 44 24 48", "lea         eax,[esp+48h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("68 " + _le(CONF_Y_RESET_INFO), "push        %s" % _imm(CONF_Y_RESET_INFO))
    a.raw("8D 44 24 44", "lea         eax,[esp+44h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.raw("B8 " + _le(TXT_CONF_TUNE_TITLE), "mov         eax,%s" % _imm(TXT_CONF_TUNE_TITLE))
    a.call("tune_title")
    a.jmp_short("conf_build_select")
    a.label("conf_build_title")
    t_mem("8B", 0, CONF_KIND, "mov         eax,dword ptr %s")
    a.raw("83 F8 %02X" % CONF_ST_RESET, "cmp         eax,%s" % _imm(CONF_ST_RESET))
    a.jcc_short("jae", "conf_build_title_reset")
    a.raw("83 C0 %02X" % (TXT_CONF_TITLE0 - 1), "add         eax,%s" % _imm(TXT_CONF_TITLE0 - 1))
    a.jmp_short("conf_build_title_go")
    a.label("conf_build_title_reset")
    a.raw("05 " + _le(TXT_CONF_RESET_TITLE0 - CONF_ST_RESET), "add         eax,%s" % _imm(TXT_CONF_RESET_TITLE0 - CONF_ST_RESET))
    a.label("conf_build_title_go")
    a.call("tune_title")
    a.label("conf_build_select")
    ch_select(CONF_ITEM_NO)
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The question page's input (ecx = menu, [esp+4] = frame time): "Ja" does it and returns to
    # the page it came from with the list or the slot changed; "Abbrechen" or "menu back" returns
    # with the button selected that asked.
    a.label("conf_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.raw("FF 74 24 14", "push        dword ptr [esp+14h]")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(MENU_NAVIGATE)
    t_lea("eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_near("je", "conf_no")
    t_lea("eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "tune_out")
    a.raw("83 BE 48 01 00 00 %02X" % CONF_ITEM_YES, "cmp         dword ptr [esi+00000148h],%s" % _imm(CONF_ITEM_YES))
    a.jcc_near("jne", "conf_no")
    t_mem("8B", 0, CONF_KIND, "mov         eax,dword ptr %s")
    a.raw("83 F8 %02X" % CONF_TUNE_RESET, "cmp         eax,%s" % _imm(CONF_TUNE_RESET))
    a.jcc_short("jne", "conf_yes_nottune")
    a.raw("8B 83 " + _le(TUNE_LAST), "mov         eax,dword ptr [ebx+%08Xh]" % TUNE_LAST)   # the preset's values
    a.raw("83 F8 %02X" % PRESETS_ALL, "cmp         eax,%s" % _imm(PRESETS_ALL))
    a.jcc_short("jae", "conf_tune_default")
    a.call("tune_preset_ptr")
    a.jcc_short("je", "conf_tune_default")
    a.call("preset_load")
    a.jmp_short("conf_tune_done")
    a.label("conf_tune_default")                          # (no preset: the defaults, 250 cc)
    a.raw("8B C3", "mov         eax,ebx")
    a.call("tune_reset")
    a.label("conf_tune_done")
    a.call("play_toggle")
    a.jmp("conf_no")
    a.label("conf_yes_nottune")
    a.raw("83 F8 %02X" % CONF_CHL, "cmp         eax,%s" % _imm(CONF_CHL))
    a.jcc_near("je", "chl_delete_yes")
    a.raw("83 F8 %02X" % CONF_ST_RESET, "cmp         eax,%s" % _imm(CONF_ST_RESET))
    a.jcc_short("jne", "conf_yes_notstats")
    a.call("st_init")
    a.call("st_reset_stats")
    a.jmp_short("conf_reset_done")
    a.label("conf_yes_notstats")
    a.raw("83 F8 %02X" % CONF_ACH_RESET, "cmp         eax,%s" % _imm(CONF_ACH_RESET))
    a.jcc_short("jne", "conf_yes_own")
    a.call("st_init")
    a.call("st_reset_ach")
    a.label("conf_reset_done")
    a.call("play_toggle")
    a.jmp_short("conf_no")
    a.label("conf_yes_own")
    a.raw("8B 8B " + _le(OWN_CUR), "mov         ecx,dword ptr [ebx+%08Xh]" % OWN_CUR)
    a.raw("83 E1 07", "and         ecx,7")
    a.raw("C1 E1 05", "shl         ecx,5")
    a.raw("8D BC 0B " + _le(OWN_BASE), "lea         edi,[ebx+ecx+%08Xh]" % OWN_BASE)   # the slot
    a.raw("83 F8 %02X" % CONF_OWN_SAVE, "cmp         eax,%s" % _imm(CONF_OWN_SAVE))
    a.jcc_short("je", "conf_save")
    a.raw("33 C0", "xor         eax,eax")                                 # delete: the slot goes,
    a.raw("B9 %s" % _le(OWN_SLOT // 4), "mov         ecx,%s" % _imm(OWN_SLOT // 4))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    a.raw("C7 83 %s %s" % (_le(TUNE_LAST), _le(TUNE_PRESET_DEFAULT)),     # the values stay ("Geändert")
          "mov         dword ptr [ebx+%08Xh],%s" % (TUNE_LAST, _imm(TUNE_PRESET_DEFAULT)))
    a.call("play_toggle")
    ch_page(PAGE_TUNING)
    a.jmp("tune_out")
    a.label("conf_save")                                                  # overwrite: as "Speichern"
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("conf_save_copy")
    a.raw("8B 84 8B " + _le(TUNE_VALUES), "mov         eax,dword ptr [ebx+ecx*4+%08Xh]" % TUNE_VALUES)
    a.raw("66 89 04 4F", "mov         word ptr [edi+ecx*2],ax")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "conf_save_copy")
    a.label("conf_own_done")
    a.call("play_toggle")
    a.label("conf_no")
    t_mem("8B", 0, CONF_KIND, "mov         eax,dword ptr %s")
    a.raw("83 F8 %02X" % CONF_ST_RESET, "cmp         eax,%s" % _imm(CONF_ST_RESET))
    a.jcc_short("jne", "conf_no_notstats")
    ch_page(PAGE_STATS)                                   # back to the button that asked
    ch_select(ST_ITEM_RESET)
    a.jmp("tune_out")
    a.label("conf_no_notstats")
    a.raw("83 F8 %02X" % CONF_ACH_RESET, "cmp         eax,%s" % _imm(CONF_ACH_RESET))
    a.jcc_short("jne", "conf_no_notach")
    ch_page(PAGE_ACH)
    ch_select(ACH_ITEM_RESET)
    t_store(ACH_PREV, ACH_ITEM_RESET)
    a.jmp("tune_out")
    a.label("conf_no_notach")
    a.raw("83 F8 %02X" % CONF_CHL, "cmp         eax,%s" % _imm(CONF_CHL))
    a.jcc_short("jne", "conf_no_own")
    ch_page(PAGE_CHL)
    ch_select(CHL_ITEM_DELETE)
    t_store(CHL_PREV, CHL_ITEM_DELETE)
    a.jmp("tune_out")
    a.label("conf_no_own")                                # the edit page, on the button that asked
    a.raw("BF " + _le(EDIT_ITEM_DELETE), "mov         edi,%s" % _imm(EDIT_ITEM_DELETE))
    a.raw("83 F8 %02X" % CONF_OWN_SAVE, "cmp         eax,%s" % _imm(CONF_OWN_SAVE))
    a.jcc_short("jne", "conf_no_reset")
    a.raw("BF " + _le(EDIT_ITEM_SAVE), "mov         edi,%s" % _imm(EDIT_ITEM_SAVE))
    a.label("conf_no_reset")
    a.raw("83 F8 %02X" % CONF_TUNE_RESET, "cmp         eax,%s" % _imm(CONF_TUNE_RESET))
    a.jcc_short("jne", "conf_no_open")
    a.raw("BF " + _le(EDIT_ITEM_RESET), "mov         edi,%s" % _imm(EDIT_ITEM_RESET))
    a.label("conf_no_open")
    ch_page(PAGE_KART)
    a.raw("89 BE 48 01 00 00", "mov         dword ptr [esi+00000148h],edi")
    a.jmp("tune_out")

    # The list page's input (ecx = menu, [esp+4] = frame time). A row selected (keys or mouse)
    # draws its challenge and builds the page again; "menu down" on the last row and "menu up" on
    # the first scroll the list.
    # A list page takes a pending left / right itself (after its Menu::Navigate): the move, and
    # edi's bit for its own scrolling (bit 0 "down" for right, bit 1 "up" for left).
    def list_side(prefix):
        t_mem("8B", 0, NAV_PEND, "mov         eax,dword ptr %s")
        a.raw("85 C0", "test        eax,eax")
        a.jcc_short("je", prefix + "_noside")
        t_store(NAV_PEND, 0)
        a.raw("85 C0", "test        eax,eax")
        a.jcc_short("jg", prefix + "_right")
        a.raw("83 CF 02", "or          edi,2")
        a.jmp_short(prefix + "_side")
        a.label(prefix + "_right")
        a.raw("83 CF 01", "or          edi,1")
        a.label(prefix + "_side")
        a.call("nav_move")
        a.label(prefix + "_noside")

    a.label("chl_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.raw("33 FF", "xor         edi,edi")                  # bit 0 "menu down", bit 1 "menu up"
    t_lea("eax", STR_MENU_DOWN)
    a.call("tune_pressed")
    a.jcc_short("jne", "chl_update_nodown")
    a.raw("83 CF 01", "or          edi,1")
    a.label("chl_update_nodown")
    t_lea("eax", STR_MENU_UP)
    a.call("tune_pressed")
    a.jcc_short("jne", "chl_update_noup")
    a.raw("83 CF 02", "or          edi,2")
    a.label("chl_update_noup")
    a.raw("FF 74 24 14", "push        dword ptr [esp+14h]")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(MENU_NAVIGATE)
    list_side("chl_update")
    t_lea("eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_near("je", "chl_update_back")
    t_mem("8B", 1, CHL_COUNT, "mov         ecx,dword ptr %s")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_near("je", "chl_update_input")
    t_mem("8B", 0, CHL_PREV, "mov         eax,dword ptr %s")
    a.raw("F7 C7 01 00 00 00", "test        edi,1")
    a.jcc_short("je", "chl_update_up")
    a.raw("83 F8 %02X" % CHL_ITEM_BACK, "cmp         eax,%s" % _imm(CHL_ITEM_BACK))
    a.jcc_short("jne", "chl_update_notback")
    t_store(CHL_TOP, 0)                                # down on "Zurück": the list from its top
    t_store(CHL_SEL, 0)
    a.jmp("chl_update_reload")
    a.label("chl_update_notback")
    a.raw("83 F8 %02X" % (CHL_ROWS - 1), "cmp         eax,%s" % _imm(CHL_ROWS - 1))
    a.jcc_short("jne", "chl_update_up")
    t_mem("8B", 2, CHL_SEL, "mov         edx,dword ptr %s")
    a.raw("42", "inc         edx")
    a.raw("3B D1", "cmp         edx,ecx")
    a.jcc_short("jae", "chl_update_up")
    t_mem("89", 2, CHL_SEL, "mov         dword ptr %s,edx")
    t_mem("FF", 0, CHL_TOP, "inc         dword ptr %s")
    a.jmp_short("chl_update_reload")
    a.label("chl_update_up")
    a.raw("F7 C7 02 00 00 00", "test        edi,2")
    a.jcc_short("je", "chl_update_moved")
    a.raw("83 F8 %02X" % CHL_ITEM_PLAY, "cmp         eax,%s" % _imm(CHL_ITEM_PLAY))
    a.jcc_short("je", "chl_update_last")                   # up on the first button below the list: the last entry
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "chl_update_moved")
    t_mem("8B", 2, CHL_TOP, "mov         edx,dword ptr %s")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "chl_update_moved")                  # up on the first entry: the game's wrap to the last item
    a.raw("4A", "dec         edx")
    t_mem("89", 2, CHL_TOP, "mov         dword ptr %s,edx")
    t_mem("89", 2, CHL_SEL, "mov         dword ptr %s,edx")
    a.jmp_short("chl_update_reload")
    a.label("chl_update_last")                          # the last entry
    a.raw("8D 41 FF", "lea         eax,[ecx-1]")
    t_mem("89", 0, CHL_SEL, "mov         dword ptr %s,eax")
    a.raw("83 E9 %02X" % CHL_ROWS, "sub         ecx,%s" % _imm(CHL_ROWS))
    a.jcc_short("jge", "chl_update_lasttop")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("chl_update_lasttop")
    t_mem("89", 1, CHL_TOP, "mov         dword ptr %s,ecx")
    a.jmp_short("chl_update_reload")
    a.label("chl_update_moved")
    a.raw("8B 96 48 01 00 00", "mov         edx,dword ptr [esi+00000148h]")
    a.raw("3B D0", "cmp         edx,eax")
    a.jcc_short("je", "chl_update_input")
    t_mem("89", 2, CHL_PREV, "mov         dword ptr %s,edx")
    a.raw("83 FA %02X" % CHL_ROWS, "cmp         edx,%s" % _imm(CHL_ROWS))
    a.jcc_short("jae", "chl_update_input")
    t_mem("03", 2, CHL_TOP, "add         edx,dword ptr %s")
    a.raw("3B D1", "cmp         edx,ecx")
    a.jcc_short("jae", "chl_update_input")
    t_mem("89", 2, CHL_SEL, "mov         dword ptr %s,edx")
    a.label("chl_update_reload")
    a.call("chl_load")
    a.label("chl_update_rebuild")
    ch_page(PAGE_CHL)
    a.jmp("tune_out")
    a.label("chl_update_input")
    t_lea("eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "tune_out")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 F8 %02X" % CHL_ITEM_PLAY, "cmp         eax,%s" % _imm(CHL_ITEM_PLAY))
    a.jcc_short("jb", "chl_update_row")                   # a row: on to "Spielen"
    a.jcc_short("je", "chl_update_play")
    a.raw("83 F8 %02X" % CHL_ITEM_DELETE, "cmp         eax,%s" % _imm(CHL_ITEM_DELETE))
    a.jcc_short("je", "chl_update_delete")
    a.raw("83 F8 %02X" % CHL_ITEM_SEED, "cmp         eax,%s" % _imm(CHL_ITEM_SEED))
    a.jcc_near("je", "chl_update_seed")
    a.raw("83 F8 %02X" % CHL_ITEM_BACK, "cmp         eax,%s" % _imm(CHL_ITEM_BACK))
    a.jcc_near("je", "chl_update_back")
    a.jmp("tune_out")
    # Enter on a row (user 2026-12-01): only the focus moves to "Spielen" (the entry stays drawn),
    # a second Enter starts. Without it the keyboard reached "Löschen" only with the newest or the
    # oldest entry, since every way from a row to the buttons passes the other rows.
    a.label("chl_update_row")
    ch_select(CHL_ITEM_PLAY)
    t_store(CHL_PREV, CHL_ITEM_PLAY)
    a.jmp("tune_out")
    a.label("chl_update_play")
    disp = tdisp(CHL_COUNT)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_near("je", "tune_out")
    t_active()
    a.jcc_near("je", "tune_out")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(START_RACE)
    a.jmp("tune_out")
    a.label("chl_update_delete")                         # "Löschen": the question first (conf_update)
    disp = tdisp(CHL_COUNT)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_near("je", "tune_out")
    t_store(CONF_KIND, CONF_CHL)
    ch_page(PAGE_CONF)
    a.jmp("tune_out")
    a.label("chl_delete_yes")                            # from conf_update: the entry CHL_SEL goes
    t_mem("8B", 1, CHL_COUNT, "mov         ecx,dword ptr %s")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_near("je", "tune_out")
    t_mem("8B", 0, CHL_SEL, "mov         eax,dword ptr %s")
    a.raw("2B C8", "sub         ecx,eax")
    a.raw("49", "dec         ecx")
    a.call("chl_delete")
    a.call("play_toggle")
    t_mem("8B", 1, CHL_COUNT, "mov         ecx,dword ptr %s")
    a.raw("49", "dec         ecx")
    t_mem("89", 1, CHL_COUNT, "mov         dword ptr %s,ecx")
    a.jcc_near("je", "chl_update_rebuild")                # the last one went: nothing to draw
    t_mem("8B", 0, CHL_SEL, "mov         eax,dword ptr %s")
    a.raw("3B C1", "cmp         eax,ecx")
    a.jcc_short("jb", "chl_update_sel_ok")
    a.raw("8D 41 FF", "lea         eax,[ecx-1]")
    t_mem("89", 0, CHL_SEL, "mov         dword ptr %s,eax")
    a.label("chl_update_sel_ok")
    t_mem("8B", 2, CHL_TOP, "mov         edx,dword ptr %s")
    a.raw("3B D0", "cmp         edx,eax")
    a.jcc_short("jbe", "chl_update_top_sel")
    a.raw("8B D0", "mov         edx,eax")
    a.label("chl_update_top_sel")
    a.raw("8B C1", "mov         eax,ecx")
    a.raw("83 E8 %02X" % CHL_ROWS, "sub         eax,%s" % _imm(CHL_ROWS))
    a.jcc_short("jns", "chl_update_top_max")
    a.raw("33 C0", "xor         eax,eax")
    a.label("chl_update_top_max")
    a.raw("3B D0", "cmp         edx,eax")
    a.jcc_short("jle", "chl_update_top_ok")
    a.raw("8B D0", "mov         edx,eax")
    a.label("chl_update_top_ok")
    t_mem("89", 2, CHL_TOP, "mov         dword ptr %s,edx")
    a.jmp("chl_update_reload")
    a.label("chl_update_seed")                           # the game's name page takes the seed
    ch_page(PAGE_NAME)
    a.raw("C7 83 %s %s" % (_le(OWN_FLAG), _le(OWN_FLAG_SEED)),
          "mov         dword ptr [ebx+%08Xh],%s" % (OWN_FLAG, _imm(OWN_FLAG_SEED)))
    a.raw("8D 8E 7C 01 00 00", "lea         ecx,[esi+0000017Ch]")
    t_lea("edx", "ch_no_file")                            # an empty field
    a.call("str_setc")
    a.raw("C7 86 74 01 00 00 00 00 00 00", "mov         dword ptr [esi+00000174h],0")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    for text_id, item in ((TXT_CHL_SEED_TITLE, 3), (TXT_CHL_SEED_PROMPT, 2)):   # the title, the prompt
        a.raw("68 " + _le(text_id), "push        %s" % _imm(text_id))
        a.raw("8D 44 24 04", "lea         eax,[esp+4]")
        a.raw("50", "push        eax")
        a.call("tune_printf")
        a.raw("83 C4 08", "add         esp,8")
        a.raw("B8 %s" % _le(item), "mov         eax,%s" % _imm(item))
        a.raw("8B D4", "mov         edx,esp")
        a.call("item_setstr")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.jmp("tune_out")
    a.label("chl_update_back")
    ch_page(PAGE_CH)
    ch_select(CH_ITEM_LIST)
    a.jmp("tune_out")

    # The name page while it takes a seed (from result_update; ebx = GameParameters, esi = menu):
    # "Weiter" draws the random challenge of the typed seed and shows it on the challenge page;
    # "menu back" (or an empty field) returns to the list page; after a text that is no seed (a
    # number above 2^32 - 1, a draw version that does not exist) the prompt says so in orange
    # (TXT_CHL_SEED_BAD) and the text stays to be corrected. Typing is left to the
    # game, which takes only digits here (name_char).
    a.label("seed_update")
    t_lea("eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_near("je", "seed_update_back")
    t_lea("eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "rename_game")
    a.raw("83 BE 48 01 00 00 00", "cmp         dword ptr [esi+00000148h],0")   # "Weiter"
    a.jcc_near("jne", "rename_game")
    a.raw("83 BE 90 01 00 00 00", "cmp         dword ptr [esi+00000190h],0")   # nothing typed
    a.jcc_near("je", "seed_update_back")
    a.raw("8D 8E 7C 01 00 00", "lea         ecx,[esi+0000017Ch]")
    a.call(STR_CSTR)
    a.call("ch_parse")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "seed_update_bad")
    t_mem("89", 2, CH_VER, "mov         dword ptr %s,edx")
    a.raw("50", "push        eax")
    t_store(CH_DAY, 0)
    a.call("ch_arm")
    a.raw("58", "pop         eax")
    a.call("ch_draw")
    a.call("chl_find")
    ch_page(PAGE_CH)
    a.jmp("tune_out")
    a.label("seed_update_bad")                             # no seed: the prompt says so, the text stays
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    a.raw("68 " + _le(TXT_CHL_SEED_BAD), "push        %s" % _imm(TXT_CHL_SEED_BAD))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("B8 02 00 00 00", "mov         eax,2")                 # the prompt
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.jmp("tune_out")
    a.label("seed_update_back")
    ch_page(PAGE_CHL)
    a.jmp("tune_out")

    # The result list of a challenge (page 0Fh, from result_update): "menu select" on item 1
    # (the game's "Phantom Kart übertragen", which says "Speichern" in a challenge) saves it.
    a.label("chres_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_active()
    a.jcc_short("je", "chres_update_game")
    a.raw("83 BE 48 01 00 00 01", "cmp         dword ptr [esi+00000148h],1")
    a.jcc_short("jne", "chres_update_game")
    t_lea("eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_short("jne", "chres_update_game")
    t_mov("ebx", GP_POINTER)
    a.call("ch_save")
    a.raw("B9 01 00 00 00", "mov         ecx,1")
    a.call("ch_save_text")
    a.call("play_toggle")
    a.jmp("tune_out")
    a.label("chres_update_game")
    a.raw("8B CE", "mov         ecx,esi")
    a.raw("5D", "pop         ebp")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.jmp(RESULT_UPDATE)

    # -- stats and achievements (1.12) ---------------------------------------------------------
    def st_inc(name):                    # inc dword ptr [ebx+ST[name]] (ebx = GameParameters)
        a.raw("FF 83 " + _le(ST[name]), "inc         dword ptr [ebx+%08Xh]" % ST[name])

    def rt_inc(target):                  # inc dword ptr [ebp+disp] (ebp = tune_T)
        t_mem("FF", 0, target, "inc         dword ptr %s")

    def dbg_stamp(target):               # target = the race clock of the last HUD frame (RT_LAST); x87 only
        t_mem("D9", 0, RT_LAST, "fld         dword ptr %s")
        t_mem("D9", 3, target, "fstp        dword ptr %s")

    def st_unlock_id(key):
        a.raw("B8 " + _le(ACH[key]), "mov         eax,%s" % _imm(ACH[key]))
        a.call("st_unlock")

    # The stats block gets its marker and zeros once. ebx = GameParameters. Keeps all registers.
    a.label("st_init")
    a.raw("81 BB %s %s" % (_le(ST["mark"]), _le(STATS_MAGIC)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (ST["mark"], _imm(STATS_MAGIC)))
    a.jcc_short("je", "st_init_done")
    a.raw("60", "pushad")
    a.raw("8D BB " + _le(STATS), "lea         edi,[ebx+%08Xh]" % STATS)
    a.raw("33 C0", "xor         eax,eax")
    a.raw("B9 " + _le(len(ST_FIELDS)), "mov         ecx,%s" % _imm(len(ST_FIELDS)))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    a.raw("C7 83 %s FF FF FF FF" % _le(ST["avg_track"]), "mov         dword ptr [ebx+%08Xh],0FFFFFFFFh" % ST["avg_track"])
    a.raw("C7 83 %s %s" % (_le(ST["mark"]), _le(STATS_MAGIC)),
          "mov         dword ptr [ebx+%08Xh],%s" % (ST["mark"], _imm(STATS_MAGIC)))
    a.raw("61", "popad")
    a.label("st_init_done")
    # the achievements' own counters (1.13): a save of 1.12 starts them from its stats; a save of
    # 1.12 or of the 1.13 work before the new list gets the new list's bits (ach_remap); a save of
    # the 1.13 work up to 2026-12-03 keeps its bits but Power-up-Meister's (ach_remap3); a_hits
    # starts from hits_given in all three
    a.raw("81 BB %s %s" % (_le(ST["a_mark"]), _le(ACH_MAGIC)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (ST["a_mark"], _imm(ACH_MAGIC)))
    a.jcc_near("je", "st_init_ach")
    a.raw("60", "pushad")
    a.raw("8B 83 " + _le(ST["hits_given"]), "mov         eax,dword ptr [ebx+%08Xh]" % ST["hits_given"])
    a.raw("89 83 " + _le(ST["a_hits"]), "mov         dword ptr [ebx+%08Xh],eax" % ST["a_hits"])
    t_lea("esi", "ach_remap3")
    a.raw("81 BB %s %s" % (_le(ST["a_mark"]), _le(ACH_MAGIC_V3)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (ST["a_mark"], _imm(ACH_MAGIC_V3)))
    a.jcc_near("je", "st_init_bits")
    a.raw("81 BB %s %s" % (_le(ST["a_mark"]), _le(ACH_MAGIC_V2)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (ST["a_mark"], _imm(ACH_MAGIC_V2)))
    a.jcc_short("je", "st_init_copied")
    for src, dst in ST_A_COPY:
        a.raw("8B 83 " + _le(ST[src]), "mov         eax,dword ptr [ebx+%08Xh]" % ST[src])
        a.raw("89 83 " + _le(ST[dst]), "mov         dword ptr [ebx+%08Xh],eax" % ST[dst])
    a.label("st_init_copied")
    for name in ST_A_NEW:
        a.raw("C7 83 %s 00 00 00 00" % _le(ST[name]), "mov         dword ptr [ebx+%08Xh],0" % ST[name])
    t_lea("esi", "ach_remap")
    a.label("st_init_bits")                               # esi = the table of the save's version
    a.raw("FF B3 " + _le(ST["ach2"]), "push        dword ptr [ebx+%08Xh]" % ST["ach2"])
    a.raw("FF B3 " + _le(ST["ach"]), "push        dword ptr [ebx+%08Xh]" % ST["ach"])   # [esp]: the old bits
    for name in ("ach", "ach2"):
        a.raw("C7 83 %s 00 00 00 00" % _le(ST[name]), "mov         dword ptr [ebx+%08Xh],0" % ST[name])
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("st_init_remap")
    a.raw("0F B6 04 31", "movzx       eax,byte ptr [ecx+esi]")
    a.raw("3D FF 00 00 00", "cmp         eax,0FFh")
    a.jcc_short("je", "st_init_next")                     # gone, or a harder rule now
    a.raw("0F A3 04 24", "bt          dword ptr [esp],eax")
    a.jcc_short("jae", "st_init_next")                    # not earned
    a.raw("0F AB 8B " + _le(ST["ach"]), "bts         dword ptr [ebx+%08Xh],ecx" % ST["ach"])
    a.label("st_init_next")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % len(ACHIEVEMENTS), "cmp         ecx,%s" % _imm(len(ACHIEVEMENTS)))
    a.jcc_short("jb", "st_init_remap")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("C7 83 %s %s" % (_le(ST["a_mark"]), _le(ACH_MAGIC)),
          "mov         dword ptr [ebx+%08Xh],%s" % (ST["a_mark"], _imm(ACH_MAGIC)))
    a.raw("61", "popad")
    a.label("st_init_ach")
    a.raw("C3", "ret")

    # Flags "below or equal" in a two-player race (modes 2 duel, 3 championship of two): the
    # popup goes into player 1's half. ebx = GameParameters. Keeps all registers.
    a.label("st_two")
    a.raw("50", "push        eax")
    a.raw("8B 43 1C", "mov         eax,dword ptr [ebx+1Ch]")
    a.raw("83 E8 02", "sub         eax,2")
    a.raw("83 F8 01", "cmp         eax,1")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # The resets (1.13, from the question page). ebx = GameParameters, ebp = tune_T. Keep all registers.
    a.label("st_reset_stats")
    for name in ST_RESET_STATS:
        a.raw("C7 83 %s 00 00 00 00" % _le(ST[name]), "mov         dword ptr [ebx+%08Xh],0" % ST[name])
    a.raw("C7 83 %s FF FF FF FF" % _le(ST["avg_track"]), "mov         dword ptr [ebx+%08Xh],0FFFFFFFFh" % ST["avg_track"])
    a.raw("C3", "ret")
    a.label("st_reset_ach")
    for name in ST_RESET_ACH:
        a.raw("C7 83 %s 00 00 00 00" % _le(ST[name]), "mov         dword ptr [ebx+%08Xh],0" % ST[name])
    for f in (ST_POP_Q, ST_POP_Q + 4, ST_POP_CUR):      # no popup of an achievement that is gone
        t_store(f, 0)
    a.raw("C3", "ret")

    # One more day of a daily streak: eax = today, edi = the streak's three dwords (days in a row,
    # the last day, the longest). Clobbers edx.
    a.label("st_streak")
    a.raw("8B 57 04", "mov         edx,dword ptr [edi+4]")
    a.raw("3B D0", "cmp         edx,eax")
    a.jcc_short("je", "st_streak_done")                   # played today already
    a.raw("42", "inc         edx")
    a.raw("3B D0", "cmp         edx,eax")
    a.jcc_short("je", "st_streak_more")                   # yesterday: one more
    a.raw("C7 07 00 00 00 00", "mov         dword ptr [edi],0")
    a.label("st_streak_more")
    a.raw("FF 07", "inc         dword ptr [edi]")
    a.raw("89 47 04", "mov         dword ptr [edi+4],eax")
    a.raw("8B 17", "mov         edx,dword ptr [edi]")
    a.raw("3B 57 08", "cmp         edx,dword ptr [edi+8]")
    a.jcc_short("jbe", "st_streak_done")
    a.raw("89 57 08", "mov         dword ptr [edi+8],edx")
    a.label("st_streak_done")
    a.raw("C3", "ret")

    # Achievement eax is earned (once): its bit, and the popup queue. ebx = GameParameters,
    # ebp = tune_T. Keeps all registers.
    a.label("st_unlock")
    a.raw("0F AB 83 " + _le(ST["ach"]), "bts         dword ptr [ebx+%08Xh],eax" % ST["ach"])
    a.jcc_short("jb", "st_unlock_done")
    t_mem("0F AB", 0, ST_POP_Q, "bts         dword ptr %s,eax")
    a.label("st_unlock_done")
    a.raw("C3", "ret")

    # The achievements with a threshold (st_table). ebx = GameParameters, ebp = tune_T. Keeps all.
    a.label("st_check")
    a.raw("60", "pushad")
    a.raw("8B 83 " + _le(ST["preset_bits"]), "mov         eax,dword ptr [ebx+%08Xh]" % ST["preset_bits"])
    a.raw("25 " + _le(PRESETS_OWN_MASK), "and         eax,%s" % _imm(PRESETS_OWN_MASK))
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("st_check_count")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "st_check_counted")
    a.raw("8D 50 FF", "lea         edx,[eax-1]")
    a.raw("23 C2", "and         eax,edx")
    a.raw("41", "inc         ecx")
    a.jmp_short("st_check_count")
    a.label("st_check_counted")
    a.raw("89 8B " + _le(ST["presets_n"]), "mov         dword ptr [ebx+%08Xh],ecx" % ST["presets_n"])
    t_lea("esi", "st_table")
    a.label("st_check_loop")
    a.raw("8B 06", "mov         eax,dword ptr [esi]")
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_short("je", "st_check_done")
    a.raw("0F A3 83 " + _le(ST["ach"]), "bt          dword ptr [ebx+%08Xh],eax" % ST["ach"])
    a.jcc_short("jb", "st_check_next")
    a.raw("8B 4E 04", "mov         ecx,dword ptr [esi+4]")
    a.raw("83 7E 0C 00", "cmp         dword ptr [esi+0Ch],0")
    a.jcc_short("jne", "st_check_float")
    a.raw("8B 14 0B", "mov         edx,dword ptr [ebx+ecx]")
    a.raw("3B 56 08", "cmp         edx,dword ptr [esi+8]")
    a.jcc_short("jl", "st_check_next")
    a.jmp_short("st_check_earned")
    a.label("st_check_float")
    a.raw("D9 04 0B", "fld         dword ptr [ebx+ecx]")
    a.raw("D8 5E 08", "fcomp       dword ptr [esi+8]")
    fpu_flags(0x01)
    a.jcc_short("jne", "st_check_next")                  # below the threshold
    a.label("st_check_earned")
    a.raw("8B 06", "mov         eax,dword ptr [esi]")       # fnstsw took ax
    a.call("st_unlock")
    a.label("st_check_next")
    a.raw("83 C6 10", "add         esi,10h")
    a.jmp_short("st_check_loop")
    a.label("st_check_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # Every HUD frame of player 1 (edx = the car, ebp = tune_T): race time, distance, top speed,
    # crashes, power-ups fired and hits, for the stats and this race. Keeps all registers.
    a.label("st_frame")
    a.raw("60", "pushad")
    a.raw("8B FA", "mov         edi,edx")
    t_mov("ebx", GP_POINTER)
    a.call("st_init")
    t_mov("ecx", CAR_MANAGER)
    a.raw("D9 41 20", "fld         dword ptr [ecx+20h]")                # the race clock
    t_mem("3B", 7, RT_CAR, "cmp         edi,dword ptr %s")
    a.jcc_short("jne", "st_frame_new")
    t_mem("D8", 2, RT_LAST, "fcom        dword ptr %s")
    fpu_flags(0x01)
    a.jcc_near("je", "st_frame_have")                     # the clock did not go back
    a.label("st_frame_new")                               # a new race, or a restart
    t_mem("89", 7, RT_CAR, "mov         dword ptr %s,edi")
    a.raw("33 C0", "xor         eax,eax")
    for f in (RT_DIST, RT_TIME, RT_FLAGS, RT_ANIM, RT_STATE, RT_TROPHY, RT_N_CRASH, RT_TOP, RT_N_USED, RT_N_GIVEN, RT_N_HIT,
              DBG_CRASH_T, DBG_CRASH_ANIM, DBG_CRASH_PREV, DBG_USED_T, DBG_USED_ITEM, DBG_HIT_T, DBG_HIT_TYPE, DBG_GIVEN_T,
              RT_LAPS, RT_BEHIND_T, RT_CAN_T, RT_VTOP) + tuple(range(RAM_T, RAM_ANIM + 8, 4)):
        t_mem("89", 0, f, "mov         dword ptr %s,eax")
    t_store(RT_HELD, 0xFFFFFFFF)
    # the animation the kart starts with is no crash: a restart (and a race the tests start from
    # the main menu) begins with the respawn 20 while the clock stands at 0 (fixed in 1.13)
    a.raw("8B 87 " + _le(CAR_ANIM), "mov         eax,dword ptr [edi+%08Xh]" % CAR_ANIM)
    t_mem("89", 0, RT_ANIM, "mov         dword ptr %s,eax")
    t_mem("D9", 2, RT_LAST, "fst         dword ptr %s")
    a.call("pu_clear")
    a.call("box_init")
    a.label("st_frame_have")
    a.raw("D9 C0", "fld         st(0)")
    t_mem("D8", 4, RT_LAST, "fsub        dword ptr %s")
    a.raw("D9 C9", "fxch        st(1)")
    t_mem("D9", 3, RT_LAST, "fstp        dword ptr %s")       # st0 = the step
    t_mem("D8", 2, "st_quarter", "fcom        dword ptr %s")
    fpu_flags(0x41)
    a.jcc_short("jne", "st_frame_step")                   # <= 0.25 s
    a.raw("DD D8", "fstp        st(0)")
    a.raw("D9 EE", "fldz")
    a.label("st_frame_step")
    a.raw("8B 87 " + _le(CAR_STATE), "mov         eax,dword ptr [edi+%08Xh]" % CAR_STATE)
    t_mem("89", 0, RT_STATE, "mov         dword ptr %s,eax")
    a.raw("83 F8 02", "cmp         eax,2")
    a.jcc_near("jne", "st_frame_skip")                    # only while racing
    for k, off in enumerate((CAR_VELOCITY, CAR_VELOCITY + 8)):     # the speed over the ground (x, z)
        a.raw("D9 87 " + _le(off), "fld         dword ptr [edi+%08Xh]" % off)
        a.raw("D8 C8", "fmul        st,st(0)")
        if k:
            a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")                               # v, step
    # the speed for the top speeds: min(v, RT_VTOP + TOP_RISE * step), see RT_VTOP
    a.raw("D9 C1", "fld         st(1)")                   # step, v, step
    t_mem("D8", 1, "st_rise", "fmul        dword ptr %s")
    t_mem("D8", 0, RT_VTOP, "fadd        dword ptr %s")      # the limit, v, step
    a.raw("D8 D1", "fcom        st(1)")
    fpu_flags(0x41)
    a.jcc_short("jne", "st_frame_rise")                   # limit <= v: the limit
    a.raw("DD D8", "fstp        st(0)")
    a.raw("D9 C0", "fld         st(0)")                   # else v
    a.label("st_frame_rise")
    t_mem("D9", 2, RT_VTOP, "fst         dword ptr %s")      # vtop, v, step
    # the stats and the achievements' copies of them (player 1 in every mode, two players too);
    # the achievements' top speed only until a Turbodose in this race (500 km/h, 1.13)
    rt_flags = tdisp(RT_FLAGS)
    a.raw("83 BF %s %02X" % (_le(CAR_ACTIVE_POWERUP), POWERUP_CAN),
          "cmp         dword ptr [edi+%08Xh],%s" % (CAR_ACTIVE_POWERUP, _imm(POWERUP_CAN)))
    a.jcc_short("jne", "st_frame_nocan")
    a.raw("83 8D %s %02X" % (_le(rt_flags), RT_CAN), "or          dword ptr [ebp+%08Xh],%s" % (rt_flags, _imm(RT_CAN)))
    a.label("st_frame_nocan")
    a.raw("F6 85 %s %02X" % (_le(rt_flags), RT_CAN), "test        byte ptr [ebp+%08Xh],%s" % (rt_flags, _imm(RT_CAN)))
    a.jcc_short("jne", "st_frame_atop")
    a.raw("D8 93 " + _le(ST["a_top"]), "fcom        dword ptr [ebx+%08Xh]" % ST["a_top"])
    fpu_flags(0x41)
    a.jcc_short("jne", "st_frame_atop")                   # not above the achievements' top speed
    a.raw("D9 93 " + _le(ST["a_top"]), "fst         dword ptr [ebx+%08Xh]" % ST["a_top"])
    a.label("st_frame_atop")
    a.raw("83 7B 10 %02X" % KMH250_CLASS, "cmp         dword ptr [ebx+10h],%s" % _imm(KMH250_CLASS))
    a.jcc_short("jne", "st_frame_k250")
    t_mem("D8", 2, "st_kmh250", "fcom        dword ptr %s")
    fpu_flags(0x01)
    a.jcc_short("jne", "st_frame_k250")                   # below 250 km/h
    st_unlock_id("kmh250")
    a.label("st_frame_k250")
    a.raw("D8 93 " + _le(ST["top"]), "fcom        dword ptr [ebx+%08Xh]" % ST["top"])
    fpu_flags(0x41)
    a.jcc_short("jne", "st_frame_top")                    # not above the top speed
    a.raw("D9 93 " + _le(ST["top"]), "fst         dword ptr [ebx+%08Xh]" % ST["top"])
    a.label("st_frame_top")
    t_mem("D8", 2, RT_TOP, "fcom        dword ptr %s")       # ... and of this race
    fpu_flags(0x41)
    a.jcc_short("jne", "st_frame_rtop")
    t_mem("D9", 2, RT_TOP, "fst         dword ptr %s")
    a.label("st_frame_rtop")
    a.raw("DD D8", "fstp        st(0)")                   # v, step
    a.raw("D8 C9", "fmul        st,st(1)")                # metres, step
    for rt, field, label in ((RT_DIST, "dist", "st_frame_dist"), (RT_TIME, "time", "st_frame_time")):
        a.raw("D9 C0", "fld         st(0)")
        t_mem("D8", 0, rt, "fadd        dword ptr %s")
        t_mem("D9", 3, rt, "fstp        dword ptr %s")
        for name in ("a_" + field, field):
            a.raw("D9 C0", "fld         st(0)")
            a.raw("D8 83 " + _le(ST[name]), "fadd        dword ptr [ebx+%08Xh]" % ST[name])
            a.raw("D9 9B " + _le(ST[name]), "fstp        dword ptr [ebx+%08Xh]" % ST[name])
        a.raw("DD D8", "fstp        st(0)")                # the metres, then the step
    # a crash: the driver's animation turns into one of the crash animations 16..19 (not the
    # scratch 21; a scratch just before keeps it the same crash, so grinding a wall counts once)
    a.raw("8B 87 " + _le(CAR_ANIM), "mov         eax,dword ptr [edi+%08Xh]" % CAR_ANIM)
    t_mem("8B", 1, RT_ANIM, "mov         ecx,dword ptr %s")
    t_mem("89", 0, RT_ANIM, "mov         dword ptr %s,eax")
    a.raw("8D 50 F0", "lea         edx,[eax-10h]")
    a.raw("83 FA 03", "cmp         edx,3")
    a.jcc_short("ja", "st_frame_nocrash")
    a.raw("8D 51 F0", "lea         edx,[ecx-10h]")
    a.raw("83 FA 03", "cmp         edx,3")
    a.jcc_short("jbe", "st_frame_nocrash")               # the same crash
    a.raw("83 F9 15", "cmp         ecx,15h")
    a.jcc_short("je", "st_frame_nocrash")
    st_inc("crashes")
    rt_inc(RT_N_CRASH)
    disp = tdisp(RT_FLAGS)
    a.raw("83 8D %s %02X" % (_le(disp), RT_CRASH), "or          dword ptr [ebp+%08Xh],%s" % (disp, _imm(RT_CRASH)))
    t_mem("89", 0, DBG_CRASH_ANIM, "mov         dword ptr %s,eax")
    t_mem("89", 1, DBG_CRASH_PREV, "mov         dword ptr %s,ecx")
    dbg_stamp(DBG_CRASH_T)                                # the x87 stack is empty here
    a.label("st_frame_nocrash")
    # a reset (fallen off the track, set back): a crash too, and the rockets flying now no
    # longer count for "Entkommen"
    a.raw("83 F8 %02X" % CAR_ANIM_RESPAWN, "cmp         eax,%s" % _imm(CAR_ANIM_RESPAWN))
    a.jcc_short("jne", "st_frame_noreset")
    a.raw("83 F9 %02X" % CAR_ANIM_RESPAWN, "cmp         ecx,%s" % _imm(CAR_ANIM_RESPAWN))
    a.jcc_short("je", "st_frame_noreset")
    st_inc("crashes")
    rt_inc(RT_N_CRASH)
    disp = tdisp(RT_FLAGS)
    a.raw("83 8D %s %02X" % (_le(disp), RT_CRASH), "or          dword ptr [ebp+%08Xh],%s" % (disp, _imm(RT_CRASH)))
    t_mem("89", 0, DBG_CRASH_ANIM, "mov         dword ptr %s,eax")
    t_mem("89", 1, DBG_CRASH_PREV, "mov         dword ptr %s,ecx")
    dbg_stamp(DBG_CRASH_T)                                # the x87 stack is empty here
    a.call("pu_reset")
    a.label("st_frame_noreset")
    # a power-up fired: the held one is gone (a hit takes it too, and starts the animation 24)
    a.raw("8B 87 " + _le(CAR_HELD_POWERUP), "mov         eax,dword ptr [edi+%08Xh]" % CAR_HELD_POWERUP)
    a.raw("83 BF %s %02X" % (_le(CAR_ANIM), CAR_ANIM_HIT), "cmp         dword ptr [edi+%08Xh],%s" % (CAR_ANIM, _imm(CAR_ANIM_HIT)))
    a.jcc_short("jne", "st_frame_held")
    a.raw("83 C8 FF", "or          eax,0FFFFFFFFh")
    t_mem("89", 0, RT_HELD, "mov         dword ptr %s,eax")
    a.label("st_frame_held")
    t_mem("8B", 1, RT_HELD, "mov         ecx,dword ptr %s")
    t_mem("89", 0, RT_HELD, "mov         dword ptr %s,eax")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("js", "st_frame_nouse")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jns", "st_frame_nouse")
    st_inc("a_used")
    st_inc("used")
    rt_inc(RT_N_USED)
    t_mem("89", 1, DBG_USED_ITEM, "mov         dword ptr %s,ecx")
    dbg_stamp(DBG_USED_T)
    disp = tdisp(RT_FLAGS)
    a.raw("83 8D %s %02X" % (_le(disp), RT_USED), "or          dword ptr [ebp+%08Xh],%s" % (disp, _imm(RT_USED)))
    a.label("st_frame_nouse")
    a.call("st_race")
    a.call("st_check")
    a.jmp_short("st_frame_out")                           # the x87 stack is empty here
    a.label("st_frame_skip")
    a.raw("DD D8", "fstp        st(0)")
    a.label("st_frame_out")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The achievements of one race (1.13), each racing frame of player 1 after st_frame's counters:
    # a power-up picked up (Ohne Hilfe), the place at the start of the last lap (Aufholjagd), and
    # Platz da!: a kart that player 1 touched with the Blaulicht on (RAM_T, the race clock) and
    # that crashes or is set back within RAM_S. edi = the car, ebx = GameParameters, ebp = tune_T;
    # the x87 stack is empty. Keeps all registers.
    a.label("st_race")
    a.raw("60", "pushad")
    a.raw("8B F7", "mov         esi,edi")
    a.call("box_lap")
    rt_flags = tdisp(RT_FLAGS)
    a.raw("83 BE %s 00" % _le(CAR_HELD_POWERUP), "cmp         dword ptr [esi+%08Xh],0" % CAR_HELD_POWERUP)
    a.jcc_short("jl", "st_race_nopick")
    a.raw("83 8D %s %02X" % (_le(rt_flags), RT_PICKED), "or          dword ptr [ebp+%08Xh],%s" % (rt_flags, _imm(RT_PICKED)))
    a.label("st_race_nopick")
    a.raw("83 BE %s %02X" % (_le(CAR_ACTIVE_POWERUP), POWERUP_CAN),
          "cmp         dword ptr [esi+%08Xh],%s" % (CAR_ACTIVE_POWERUP, _imm(POWERUP_CAN)))
    a.jcc_short("jne", "st_race_nocan")
    t_mov("eax", RT_LAST)
    t_mem("89", 0, RT_CAN_T, "mov         dword ptr %s,eax")
    a.label("st_race_nocan")
    t_mov("ecx", CAR_MANAGER)                             # the cars
    a.raw("8B 51 14", "mov         edx,dword ptr [ecx+14h]")
    a.raw("2B 51 10", "sub         edx,dword ptr [ecx+10h]")
    a.raw("C1 FA 02", "sar         edx,2")                  # the number of karts
    a.raw("83 FA 03", "cmp         edx,3")
    a.jcc_short("jb", "st_race_first")                    # a duel or a time trial
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.call(RACE_GET)
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("8B 40 48", "mov         eax,dword ptr [eax+48h]")
    a.raw("83 38 00", "cmp         dword ptr [eax],0")
    a.jcc_short("je", "st_race_first")
    t_mov("eax", RT_LAST)
    t_mem("89", 0, RT_BEHIND_T, "mov         dword ptr %s,eax")    # not first in this frame
    a.label("st_race_first")
    a.raw("8B 86 " + _le(CAR_LAPS), "mov         eax,dword ptr [esi+%08Xh]" % CAR_LAPS)
    t_mem("3B", 0, RT_LAPS, "cmp         eax,dword ptr %s")
    a.jcc_short("je", "st_race_lap")
    t_mem("89", 0, RT_LAPS, "mov         dword ptr %s,eax")
    a.raw("83 F8 %02X" % COMEBACK_LAP, "cmp         eax,%s" % _imm(COMEBACK_LAP))
    a.jcc_short("jne", "st_race_lap")                     # not the start of the last lap
    a.raw("83 FA 03", "cmp         edx,3")
    a.jcc_short("jb", "st_race_lap")                      # a duel or a time trial
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    a.call(RACE_GET)
    a.raw("5A", "pop         edx")
    a.raw("59", "pop         ecx")
    a.raw("8B 40 48", "mov         eax,dword ptr [eax+48h]")
    a.raw("8B 00", "mov         eax,dword ptr [eax]")     # player 1's place, 0 = first
    a.raw("40", "inc         eax")
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_short("jne", "st_race_lap")
    a.raw("83 8D %s %02X" % (_le(rt_flags), RT_LASTLAP), "or          dword ptr [ebp+%08Xh],%s" % (rt_flags, _imm(RT_LASTLAP)))
    a.label("st_race_lap")
    a.raw("83 FA 08", "cmp         edx,8")
    a.jcc_near("ja", "st_race_done")
    a.raw("8B 49 10", "mov         ecx,dword ptr [ecx+10h]")
    a.raw("33 FF", "xor         edi,edi")
    a.label("st_race_kart")
    a.raw("3B FA", "cmp         edi,edx")
    a.jcc_near("jae", "st_race_done")
    a.raw("8B 04 B9", "mov         eax,dword ptr [ecx+edi*4]")
    a.raw("3B C6", "cmp         eax,esi")
    a.jcc_near("je", "st_race_next")
    a.raw("83 BE %s %02X" % (_le(CAR_ACTIVE_POWERUP), PU_SIREN),
          "cmp         dword ptr [esi+%08Xh],%s" % (CAR_ACTIVE_POWERUP, _imm(PU_SIREN)))
    a.jcc_short("jne", "st_race_anim")
    a.raw("D9 40 10", "fld         dword ptr [eax+10h]")
    a.raw("D8 66 10", "fsub        dword ptr [esi+10h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("D9 40 18", "fld         dword ptr [eax+18h]")
    a.raw("D8 66 18", "fsub        dword ptr [esi+18h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    t_mem("D8", 3, "ram_m2", "fcomp       dword ptr %s")
    fpu_flags(0x01)
    a.jcc_short("je", "st_race_anim")                     # not this close
    t_mov("eax", RT_LAST)
    ram_t = tdisp(RAM_T)
    a.raw("89 84 BD " + _le(ram_t), "mov         dword ptr [ebp+edi*4+%08Xh],eax" % ram_t)
    a.label("st_race_anim")
    a.raw("8B 04 B9", "mov         eax,dword ptr [ecx+edi*4]")
    a.raw("8B 80 " + _le(CAR_ANIM), "mov         eax,dword ptr [eax+%08Xh]" % CAR_ANIM)
    a.raw("51", "push        ecx")
    ram_anim = tdisp(RAM_ANIM)
    a.raw("0F B6 8C 3D " + _le(ram_anim), "movzx       ecx,byte ptr [ebp+edi+%08Xh]" % ram_anim)
    a.raw("88 84 3D " + _le(ram_anim), "mov         byte ptr [ebp+edi+%08Xh],al" % ram_anim)
    a.raw("83 E8 10", "sub         eax,10h")
    a.raw("83 F8 04", "cmp         eax,4")
    a.jcc_short("ja", "st_race_pop")                      # no crash (16..19) or reset (20) now
    a.raw("83 E9 10", "sub         ecx,10h")
    a.raw("83 F9 04", "cmp         ecx,4")
    a.jcc_short("jbe", "st_race_pop")                     # the same one as in the last frame
    a.raw("83 BC BD %s 00" % _le(ram_t), "cmp         dword ptr [ebp+edi*4+%08Xh],0" % ram_t)
    a.jcc_short("je", "st_race_pop")                      # never touched
    t_mem("D9", 0, RT_LAST, "fld         dword ptr %s")
    a.raw("D8 A4 BD " + _le(ram_t), "fsub        dword ptr [ebp+edi*4+%08Xh]" % ram_t)
    t_mem("D8", 3, "ram_s", "fcomp       dword ptr %s")
    fpu_flags(0x41)
    a.jcc_short("je", "st_race_pop")                      # touched too long ago
    st_unlock_id("ram")
    a.label("st_race_pop")
    a.raw("59", "pop         ecx")
    a.label("st_race_next")
    a.raw("47", "inc         edi")
    a.jmp("st_race_kart")
    a.label("st_race_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The popup to show now: eax = achievement or -1 (the next one from the queue after
    # ST_POP_MS). ebp = tune_T. Clobbers ecx, edx.
    a.label("st_pop")
    t_mem("8B", 0, ST_POP_CUR, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "st_pop_take")
    t_call_import(IMP_TICKS)
    t_mem("2B", 0, ST_POP_T, "sub         eax,dword ptr %s")
    a.raw("3D " + _le(ST_POP_MS), "cmp         eax,%s" % _imm(ST_POP_MS))
    a.jcc_short("jb", "st_pop_show")
    t_store(ST_POP_CUR, 0)
    a.label("st_pop_take")
    a.call("st_pop_next")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("js", "st_pop_none")
    a.raw("41", "inc         ecx")
    t_mem("89", 1, ST_POP_CUR, "mov         dword ptr %s,ecx")
    t_call_import(IMP_TICKS)
    t_mem("89", 0, ST_POP_T, "mov         dword ptr %s,eax")
    a.label("st_pop_show")
    t_mem("8B", 0, ST_POP_CUR, "mov         eax,dword ptr %s")
    a.raw("48", "dec         eax")
    a.raw("C3", "ret")
    a.label("st_pop_none")
    a.raw("83 C8 FF", "or          eax,0FFFFFFFFh")
    a.raw("C3", "ret")

    # ecx = the next achievement of the queue (taken out of it), or -1. ebp = tune_T. Clobbers eax.
    a.label("st_pop_next")
    for k in range(2):
        t_mem("8B", 0, ST_POP_Q + 4 * k, "mov         eax,dword ptr %s")
        a.raw("0F BC C8", "bsf         ecx,eax")
        a.jcc_short("je", "st_pop_next%d" % k)
        a.raw("0F B3 C8", "btr         eax,ecx")
        t_mem("89", 0, ST_POP_Q + 4 * k, "mov         dword ptr %s,eax")
        if k:
            a.raw("83 C1 20", "add         ecx,20h")
        a.raw("C3", "ret")
        a.label("st_pop_next%d" % k)
    a.raw("83 C9 FF", "or          ecx,0FFFFFFFFh")
    a.raw("C3", "ret")

    # The popup line of achievement eax into the text at edi (TXT_ST_POPUP with its name).
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("st_pop_text")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    a.raw("05 " + _le(TXT_ACH_NAME0), "add         eax,%s" % _imm(TXT_ACH_NAME0))
    a.raw("8B D4", "mov         edx,esp")
    a.call("ch_text")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_ST_POPUP), "push        %s" % _imm(TXT_ST_POPUP))
    a.raw("57", "push        edi")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.raw("C3", "ret")

    # From the race HUD of player 1 (eax = the x of "Runde", ecx = the HUD's y scale, both float
    # bits; ebp = tune_T): the stats of the frame, then the popup bottom left. Keeps all registers.
    a.label("st_hud")
    a.raw("60", "pushad")
    a.raw("81 EC 08 01 00 00", "sub         esp,108h")
    a.raw("89 44 24 04", "mov         dword ptr [esp+4],eax")
    a.raw("89 0C 24", "mov         dword ptr [esp],ecx")
    t_mov("eax", CAR_MANAGER)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "st_hud_done")
    a.raw("8B 50 10", "mov         edx,dword ptr [eax+10h]")
    a.raw("3B 50 14", "cmp         edx,dword ptr [eax+14h]")
    a.jcc_near("je", "st_hud_done")
    a.raw("8B 12", "mov         edx,dword ptr [edx]")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_near("je", "st_hud_done")
    a.raw("8B 0C 24", "mov         ecx,dword ptr [esp]")              # the y scale
    a.call("ch_hud_medal")
    a.call("st_frame")
    a.raw("8B 44 24 04", "mov         eax,dword ptr [esp+4]")              # the x of "Runde"
    a.call("dbg_hud")
    a.call("st_pop")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("js", "st_hud_done")
    a.raw("8D 7C 24 08", "lea         edi,[esp+8]")
    a.call("st_pop_text")
    a.raw("D9 04 24", "fld         dword ptr [esp]")
    t_mov("ebx", GP_POINTER)
    a.call("st_two")
    a.jcc_short("jbe", "st_hud_two")
    t_mem("D8", 1, "st_pop_y", "fmul        dword ptr %s")
    a.jmp_short("st_hud_y")
    a.label("st_hud_two")                                 # player 2's picture covers the lower half
    t_mem("D8", 1, "st_pop_y2", "fmul        dword ptr %s")
    a.label("st_hud_y")
    a.raw("D9 1C 24", "fstp        dword ptr [esp]")
    a.raw("FF 34 24", "push        dword ptr [esp]")                  # y
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")              # x
    a.raw("8D 44 24 10", "lea         eax,[esp+10h]")
    a.raw("50", "push        eax")
    a.call(HUD_FONT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(HUD_DRAW_TEXT)
    a.label("st_hud_done")
    a.raw("81 C4 08 01 00 00", "add         esp,108h")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The debug display (DBG_MARK): player 1's values, line by line from the table dbg_table, small,
    # on the left below the speed. eax = the x of "Runde", ecx = the HUD's y scale (float bits),
    # edx = the car, ebp = tune_T. Keeps all registers.
    # Frame: +0 y scale, +4 y, +8 car, +0Ch the number, +10h its text (20h), +30h its format,
    # +34h its sign, +38h x, +3Ch the field's x, +40h the field's text (DBG_LINE_BUF).
    frame = 0x40 + DBG_LINE_BUF
    a.label("dbg_hud")
    a.raw("60", "pushad")
    t_mov("ebx", GP_POINTER)
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_near("je", "dbg_hud_out")
    a.raw("81 BB %s %s" % (_le(DBG_MARK), _le(DBG_MAGIC)), "cmp         dword ptr [ebx+%08Xh],%s" % (DBG_MARK, _imm(DBG_MAGIC)))
    a.jcc_near("jne", "dbg_hud_out")
    a.raw("81 EC " + _le(frame), "sub         esp,%s" % _imm(frame))
    a.raw("89 0C 24", "mov         dword ptr [esp],ecx")
    a.raw("89 54 24 08", "mov         dword ptr [esp+8],edx")
    a.raw("89 44 24 38", "mov         dword ptr [esp+38h],eax")
    t_mem("D9", 0, "dbg_y0", "fld         dword ptr %s")
    a.raw("D9 5C 24 04", "fstp        dword ptr [esp+4]")
    t_lea("esi", "dbg_table")
    a.label("dbg_hud_next")                               # a field: its scale first
    a.raw("8D 7C 24 40", "lea         edi,[esp+40h]")
    t_lea("eax", "dbg_prefix")
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")
    t_call_import(IMP_WSPRINTF)
    a.raw("83 C4 08", "add         esp,8")
    a.raw("03 F8", "add         edi,eax")
    a.raw("0F B6 46 04", "movzx       eax,byte ptr [esi+4]")
    a.raw("3C %02X" % DBG_EOL, "cmp         al,%s" % _imm(DBG_EOL))
    a.jcc_near("je", "dbg_hud_eol")
    a.raw("3C %02X" % DBG_END, "cmp         al,%s" % _imm(DBG_END))
    a.jcc_near("je", "dbg_hud_done")
    # the base of the field: ecx (0 = not there)
    a.raw("8B 4C 24 08", "mov         ecx,dword ptr [esp+8]")
    a.raw("3C %02X" % DBG_K_CAR, "cmp         al,%s" % _imm(DBG_K_CAR))
    a.jcc_short("je", "dbg_hud_base")
    a.raw("8B CD", "mov         ecx,ebp")
    a.raw("3C %02X" % DBG_K_T, "cmp         al,%s" % _imm(DBG_K_T))
    a.jcc_short("je", "dbg_hud_base")
    a.raw("8B CB", "mov         ecx,ebx")
    a.raw("3C %02X" % DBG_K_GP, "cmp         al,%s" % _imm(DBG_K_GP))
    a.jcc_short("je", "dbg_hud_base")
    t_mov("ecx", CAR_MANAGER)
    a.raw("3C %02X" % DBG_K_RACE, "cmp         al,%s" % _imm(DBG_K_RACE))
    a.jcc_short("je", "dbg_hud_base")
    a.raw("8B 4C 24 08", "mov         ecx,dword ptr [esp+8]")
    a.raw("8B 49 44", "mov         ecx,dword ptr [ecx+44h]")      # the vehicle (physics) object
    a.raw("3C %02X" % DBG_K_VEH, "cmp         al,%s" % _imm(DBG_K_VEH))
    a.jcc_short("je", "dbg_hud_base")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "dbg_hud_base")
    a.raw("8B 49 30", "mov         ecx,dword ptr [ecx+30h]")      # its frame: +20h up, +30h forward
    a.label("dbg_hud_base")
    a.raw("8D 54 24 10", "lea         edx,[esp+10h]")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("jne", "dbg_hud_value")
    a.raw("66 C7 02 2D 00", "mov         word ptr [edx],2Dh")         # "-"
    a.jmp("dbg_hud_append")
    a.label("dbg_hud_value")
    a.raw("03 4E 08", "add         ecx,dword ptr [esi+8]")
    a.raw("0F B6 46 05", "movzx       eax,byte ptr [esi+5]")
    a.raw("3C %02X" % DBG_TEXT, "cmp         al,%s" % _imm(DBG_TEXT))
    a.jcc_short("jne", "dbg_hud_number")
    a.raw("C6 02 00", "mov         byte ptr [edx],0")            # a heading: no number
    a.jmp("dbg_hud_append")
    a.label("dbg_hud_number")
    a.raw("3C %02X" % DBG_FLOAT, "cmp         al,%s" % _imm(DBG_FLOAT))
    a.jcc_short("jae", "dbg_hud_float")
    a.raw("FF 31", "push        dword ptr [ecx]")                  # an integer: "%d" or "%X"
    a.raw("C1 E0 02", "shl         eax,2")
    t_lea("ecx", "dbg_fmt_int")
    a.raw("03 C8", "add         ecx,eax")
    a.raw("51", "push        ecx")
    a.raw("52", "push        edx")
    t_call_import(IMP_WSPRINTF)
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.jmp("dbg_hud_append")
    a.label("dbg_hud_float")
    a.raw("D9 01", "fld         dword ptr [ecx]")
    a.raw("3C %02X" % DBG_HYPOT, "cmp         al,%s" % _imm(DBG_HYPOT))
    a.jcc_short("jne", "dbg_hud_scale")
    a.raw("D8 C8", "fmul        st,st(0)")                          # the speed over the ground: x and z
    a.raw("D9 41 08", "fld         dword ptr [ecx+8]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")
    a.label("dbg_hud_scale")
    a.raw("D8 4E 0C", "fmul        dword ptr [esi+0Ch]")
    a.raw("0F B6 46 06", "movzx       eax,byte ptr [esi+6]")         # the decimals
    disp = tdisp("dbg_pow_f")
    a.raw("D8 8C 85 " + _le(disp), "fmul        dword ptr [ebp+eax*4+%08Xh]" % disp)
    a.raw("DB 5C 24 0C", "fistp       dword ptr [esp+0Ch]")
    disp = tdisp("dbg_pow_i")
    a.raw("8B 8C 85 " + _le(disp), "mov         ecx,dword ptr [ebp+eax*4+%08Xh]" % disp)
    a.raw("C1 E0 04", "shl         eax,4")
    disp = tdisp("dbg_fmt_dec")
    a.raw("8D 84 05 " + _le(disp), "lea         eax,[ebp+eax+%08Xh]" % disp)
    a.raw("89 44 24 30", "mov         dword ptr [esp+30h],eax")
    a.raw("8B 44 24 0C", "mov         eax,dword ptr [esp+0Ch]")
    t_lea("edx", "dbg_plus")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jns", "dbg_hud_sign")
    a.raw("F7 D8", "neg         eax")
    t_lea("edx", "dbg_minus")
    a.label("dbg_hud_sign")
    a.raw("89 54 24 34", "mov         dword ptr [esp+34h],edx")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("52", "push        edx")                               # the decimals' digits
    a.raw("50", "push        eax")                               # the whole part
    a.raw("FF 74 24 3C", "push        dword ptr [esp+3Ch]")         # the sign
    a.raw("FF 74 24 3C", "push        dword ptr [esp+3Ch]")         # the format
    a.raw("8D 44 24 20", "lea         eax,[esp+20h]")
    a.raw("50", "push        eax")
    t_call_import(IMP_WSPRINTF)
    a.raw("83 C4 14", "add         esp,14h")
    a.label("dbg_hud_append")                             # the field's text with the number into the line
    a.raw("8D 44 24 10", "lea         eax,[esp+10h]")
    a.raw("50", "push        eax")
    a.raw("8B 06", "mov         eax,dword ptr [esi]")
    a.raw("03 C5", "add         eax,ebp")
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")
    t_call_import(IMP_WSPRINTF)
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("03 F8", "add         edi,eax")
    # each field at its own x (x of "Runde" + its column x the HUD's y scale), so a number that
    # grows never moves the fields after it (user 2026-12-02)
    t_lea("eax", "dbg_suffix")
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")
    t_call_import(IMP_WSPRINTF)
    a.raw("83 C4 08", "add         esp,8")
    a.raw("D9 44 24 04", "fld         dword ptr [esp+4]")
    a.raw("D8 0C 24", "fmul        dword ptr [esp]")
    a.raw("D9 5C 24 0C", "fstp        dword ptr [esp+0Ch]")
    a.raw("D9 46 10", "fld         dword ptr [esi+10h]")
    a.raw("D8 0C 24", "fmul        dword ptr [esp]")
    a.raw("D8 44 24 38", "fadd        dword ptr [esp+38h]")
    a.raw("D9 5C 24 3C", "fstp        dword ptr [esp+3Ch]")
    a.raw("FF 74 24 0C", "push        dword ptr [esp+0Ch]")         # y
    a.raw("FF 74 24 40", "push        dword ptr [esp+40h]")         # x
    a.raw("8D 44 24 48", "lea         eax,[esp+48h]")
    a.raw("50", "push        eax")
    a.call(HUD_FONT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(HUD_DRAW_TEXT)
    a.raw("83 C6 %02X" % DBG_FIELD, "add         esi,%s" % _imm(DBG_FIELD))
    a.jmp("dbg_hud_next")
    a.label("dbg_hud_eol")                                # the next line
    a.raw("D9 44 24 04", "fld         dword ptr [esp+4]")
    t_mem("D8", 0, "dbg_dy", "fadd        dword ptr %s")
    a.raw("D9 5C 24 04", "fstp        dword ptr [esp+4]")
    a.raw("83 C6 %02X" % DBG_FIELD, "add         esi,%s" % _imm(DBG_FIELD))
    a.jmp("dbg_hud_next")
    a.label("dbg_hud_done")
    a.raw("81 C4 " + _le(frame), "add         esp,%s" % _imm(frame))
    a.label("dbg_hud_out")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # In a challenge, once player 1 is through (edx = the car, car+264h = 3 from ch_finish): the
    # medal of its time big in the middle (TXT_CH_FIN_GOLD..; nothing without a medal). ecx = the
    # HUD's y scale (float bits), ebp = tune_T. Keeps all registers.
    a.label("ch_hud_medal")
    a.raw("60", "pushad")
    t_active()
    a.jcc_near("je", "ch_hud_medal_done")
    a.raw("83 BA 64 02 00 00 03", "cmp         dword ptr [edx+00000264h],3")
    a.jcc_near("jl", "ch_hud_medal_done")
    a.raw("BF " + _le(TXT_CH_FIN_GOLD), "mov         edi,%s" % _imm(TXT_CH_FIN_GOLD))
    a.raw("D9 82 58 02 00 00", "fld         dword ptr [edx+00000258h]")
    for k in range(3):
        t_mem("D8", 2, CH_MEDALS + 4 * k, "fcom        dword ptr %s")
        fpu_flags(0x41)
        a.jcc_short("jne", "ch_hud_medal_won")                                 # time <= medal
        a.raw("47", "inc         edi")
    a.raw("DD D8", "fstp        st(0)")
    a.jmp_short("ch_hud_medal_done")
    a.label("ch_hud_medal_won")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("83 EC 20", "sub         esp,20h")                  # +0 the y, +4 a std::string
    a.raw("89 0C 24", "mov         dword ptr [esp],ecx")
    a.raw("D9 04 24", "fld         dword ptr [esp]")
    t_mem("D8", 1, "ch_fin_y", "fmul        dword ptr %s")
    a.raw("D9 1C 24", "fstp        dword ptr [esp]")
    a.raw("8B C7", "mov         eax,edi")
    a.raw("8D 54 24 04", "lea         edx,[esp+4]")
    a.call("ch_text")
    a.raw("8B D8", "mov         ebx,eax")
    a.call(HUD_FONT)
    a.raw("8B F0", "mov         esi,eax")
    a.raw("FF 76 34", "push        dword ptr [esi+34h]")
    a.raw("FF 76 38", "push        dword ptr [esi+38h]")
    a.raw("C7 46 34 02 00 00 00", "mov         dword ptr [esi+34h],2")
    a.raw("C7 46 38 02 00 00 00", "mov         dword ptr [esi+38h],2")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")              # y
    a.raw("6A 00", "push        0")                                     # x (centred)
    a.raw("53", "push        ebx")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(HUD_DRAW_TEXT)
    a.raw("8F 46 38", "pop         dword ptr [esi+38h]")
    a.raw("8F 46 34", "pop         dword ptr [esi+34h]")
    a.raw("8D 4C 24 04", "lea         ecx,[esp+4]")
    a.call(STR_DTOR)
    a.raw("83 C4 20", "add         esp,20h")
    a.label("ch_hud_medal_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The popups waiting in the queue as labels of a menu page (esi = menu), from y edx down.
    # ebp = tune_T. Keeps all registers.
    a.label("st_pop_labels")
    a.raw("60", "pushad")
    a.raw("8B DA", "mov         ebx,edx")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    a.label("st_pop_labels_next")
    a.call("st_pop_next")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("js", "st_pop_labels_done")
    a.raw("8B C1", "mov         eax,ecx")
    a.raw("8B FC", "mov         edi,esp")
    a.call("st_pop_text")
    a.raw("53", "push        ebx")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("83 C3 1E", "add         ebx,1Eh")
    a.jmp_short("st_pop_labels_next")
    a.label("st_pop_labels_done")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # A race of player 1 is finished (esi = the car; from ch_finish), in every mode. A duel has
    # no computer karts: it is no race against them, and no win counts there. Keeps all registers.
    a.label("st_finish")
    a.raw("60", "pushad")
    t_mov("ebx", GP_POINTER)
    a.call("st_init")
    st_inc("races")
    t_active()
    a.jcc_short("jne", "st_finish_opp")                   # a challenge: no lap race
    t_mem("D9", 0, RT_TIME, "fld         dword ptr %s")
    t_mem("D8", 2, "st_ten", "fcom        dword ptr %s")
    fpu_flags(0x01)
    a.jcc_short("jne", "st_finish_noavg")                 # under 10 s: forced or broken
    t_mem("D9", 0, RT_DIST, "fld         dword ptr %s")
    a.raw("D8 F1", "fdiv        st,st(1)")
    a.raw("D8 93 " + _le(ST["avg"]), "fcom        dword ptr [ebx+%08Xh]" % ST["avg"])
    fpu_flags(0x41)
    a.jcc_short("jne", "st_finish_slower")                # not above the best average
    a.raw("D9 93 " + _le(ST["avg"]), "fst         dword ptr [ebx+%08Xh]" % ST["avg"])
    a.raw("8B 43 50", "mov         eax,dword ptr [ebx+50h]")   # the race's level (gp+20h: the menu's, 1.13 fix)
    a.raw("89 83 " + _le(ST["avg_track"]), "mov         dword ptr [ebx+%08Xh],eax" % ST["avg_track"])
    a.label("st_finish_slower")
    a.raw("DD D8", "fstp        st(0)")
    a.label("st_finish_noavg")
    a.raw("DD D8", "fstp        st(0)")
    a.label("st_finish_opp")
    a.raw("83 7B 1C 00", "cmp         dword ptr [ebx+1Ch],0")
    a.jcc_near("je", "st_finish_done")                    # a time trial
    a.raw("83 7B 1C 02", "cmp         dword ptr [ebx+1Ch],2")
    a.jcc_near("je", "st_finish_done")                    # a duel: no computer karts
    # Geschenkesammler: every lap with every group of item boxes (the last lap counts here if the
    # finish did not move car+264h on yet)
    t_mov("esi", RT_CAR)
    a.call("box_lap")
    t_mov("eax", BOX_OK)
    t_mov("ecx", BOX_MASK)
    t_mem("3B", 1, BOX_FULL, "cmp         ecx,dword ptr %s")
    a.jcc_short("jne", "st_finish_boxlap")
    a.raw("40", "inc         eax")
    a.label("st_finish_boxlap")
    a.raw("83 F8 %02X" % RACE_LAPS, "cmp         eax,%s" % _imm(RACE_LAPS))
    a.jcc_short("jl", "st_finish_boxes")                  # a lap without all, or too few laps
    disp = tdisp(BOX_FULL)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_short("je", "st_finish_boxes")                  # a track without a table
    st_unlock_id("boxes")
    a.label("st_finish_boxes")
    a.call(RACE_GET)
    a.raw("8B 40 48", "mov         eax,dword ptr [eax+48h]")
    a.raw("8B 00", "mov         eax,dword ptr [eax]")     # player 1's place, 0 = first
    st_inc("opp_races")
    a.raw("8D 48 01", "lea         ecx,[eax+1]")
    a.raw("01 8B " + _le(ST["places"]), "add         dword ptr [ebx+%08Xh],ecx" % ST["places"])
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("jne", "st_finish_done")
    st_inc("wins")
    a.raw("81 BB %s %s" % (_le(STD_MARK), _le(STD_MAGIC)),
          "cmp         dword ptr [ebx+%08Xh],%s" % (STD_MARK, _imm(STD_MAGIC)))
    a.jcc_short("jne", "st_finish_flags")
    a.raw("81 BB %s %s" % (_le(OPP_VALUE), _le(200)), "cmp         dword ptr [ebx+%08Xh],%s" % (OPP_VALUE, _imm(200)))
    a.jcc_short("jne", "st_finish_flags")
    st_unlock_id("tempo200")
    a.label("st_finish_flags")
    t_mem("8B", 1, RT_FLAGS, "mov         ecx,dword ptr %s")
    a.raw("F6 C1 %02X" % RT_PICKED, "test        cl,%s" % _imm(RT_PICKED))
    a.jcc_short("jne", "st_finish_noitems")
    st_unlock_id("noitems")
    a.label("st_finish_noitems")
    a.raw("F6 C1 %02X" % RT_LASTLAP, "test        cl,%s" % _imm(RT_LASTLAP))
    a.jcc_short("je", "st_finish_comeback")
    st_unlock_id("comeback")
    a.label("st_finish_comeback")
    for t in (RT_BEHIND_T, RT_CAN_T):                     # Turbofinish: both within PHOTO_S of the end
        t_mov("eax", t)
        a.raw("85 C0", "test        eax,eax")
        a.jcc_short("je", "st_finish_photo")
        t_mem("D9", 0, RT_LAST, "fld         dword ptr %s")
        t_mem("D8", 4, t, "fsub        dword ptr %s")
        t_mem("D8", 3, "photo_s", "fcomp       dword ptr %s")
        fpu_flags(0x41)
        a.jcc_short("je", "st_finish_photo")              # longer ago
    st_unlock_id("photo")
    a.label("st_finish_photo")
    assert WIN_CLASSES == tuple(range(WIN_CLASSES[0], WIN_CLASSES[-1] + 1))
    a.raw("8B 43 10", "mov         eax,dword ptr [ebx+10h]")
    a.raw("83 E8 %02X" % WIN_CLASSES[0], "sub         eax,%s" % _imm(WIN_CLASSES[0]))
    a.raw("83 F8 %02X" % (len(WIN_CLASSES) - 1), "cmp         eax,%s" % _imm(len(WIN_CLASSES) - 1))
    a.jcc_short("ja", "st_finish_class")                  # not 150 cc to 250 cc
    a.raw("F6 C1 %02X" % (RT_CRASH | RT_HIT), "test        cl,%s" % _imm(RT_CRASH | RT_HIT))
    a.jcc_short("jne", "st_finish_perfect")
    st_unlock_id("perfect")
    a.label("st_finish_perfect")
    t_mem("8B", 0, RT_N_CRASH, "mov         eax,dword ptr %s")
    a.raw("83 F8 %02X" % CRASHES_N, "cmp         eax,%s" % _imm(CRASHES_N))
    a.jcc_short("jl", "st_finish_class")
    st_unlock_id("crashes15")
    a.label("st_finish_class")
    a.raw("83 7B 10 05", "cmp         dword ptr [ebx+10h],5")
    a.jcc_short("jne", "st_finish_done")
    a.call("tune_match")
    a.raw("83 F8 %02X" % len(TUNE_PRESETS), "cmp         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.jcc_short("jae", "st_finish_done")                  # an own preset, or none
    a.raw("0F AB 83 " + _le(ST["preset_bits"]), "bts         dword ptr [ebx+%08Xh],eax" % ST["preset_bits"])
    a.raw("83 F8 %02X" % PRESET_F1, "cmp         eax,%s" % _imm(PRESET_F1))
    a.jcc_short("jne", "st_finish_presets")
    st_unlock_id("f1")
    a.label("st_finish_presets")
    a.label("st_finish_done")
    a.call("st_check")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # st0 = a time of the challenge drawn: ecx = its medal (0 gold .. 2 bronze, 3 none), st0 popped.
    # ebp = tune_T. Clobbers eax.
    a.label("st_medal")
    for k in range(3):
        a.raw("B9 %s" % _le(k), "mov         ecx,%s" % _imm(k))
        t_mem("D8", 2, CH_MEDALS + 4 * k, "fcom        dword ptr %s")
        fpu_flags(0x41)
        a.jcc_short("jne", "st_medal_done")               # time <= medal
    a.raw("B9 03 00 00 00", "mov         ecx,3")
    a.label("st_medal_done")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("C3", "ret")

    # A challenge run is finished (from ch_promote: the run's time in the run header; CH_BEST is
    # still the challenge's best before it, 0 for none). The challenges and medals count each
    # challenge once, with the medal of its best run (user, 2026-11-30): its first run counts it, a
    # faster run moves it to its new medal. Then the daily streak and the days with gold.
    # ebp = tune_T. Keeps all registers.
    a.label("st_challenge")
    a.raw("60", "pushad")
    t_mov("ebx", GP_POINTER)
    a.call("st_init")
    a.raw("D9 83 " + _le(PHANTOM_RUN + 0x58), "fld         dword ptr [ebx+%08Xh]" % (PHANTOM_RUN + 0x58))
    a.call("st_medal")
    t_mem("8B", 0, CH_BEST, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "st_challenge_again")
    a.label("st_challenge_new")
    st_inc("a_ch")
    st_inc("ch")
    a.raw("FF 84 8B " + _le(ST["gold"]), "inc         dword ptr [ebx+ecx*4+%08Xh]" % ST["gold"])
    a.jmp_short("st_challenge_medal")
    a.label("st_challenge_again")
    a.raw("D9 83 " + _le(PHANTOM_RUN + 0x58), "fld         dword ptr [ebx+%08Xh]" % (PHANTOM_RUN + 0x58))
    t_mem("D8", 3, CH_BEST, "fcomp       dword ptr %s")
    fpu_flags(0x01)
    a.jcc_short("je", "st_challenge_medal")               # not faster than its best
    a.raw("51", "push        ecx")
    t_mem("D9", 0, CH_BEST, "fld         dword ptr %s")
    a.call("st_medal")
    a.raw("83 BC 8B %s 00" % _le(ST["gold"]), "cmp         dword ptr [ebx+ecx*4+%08Xh],0" % ST["gold"])
    a.raw("59", "pop         ecx")
    a.jcc_short("je", "st_challenge_new")                 # the stats were reset since its best: a new one there
    a.raw("51", "push        ecx")
    t_mem("D9", 0, CH_BEST, "fld         dword ptr %s")
    a.call("st_medal")
    a.raw("FF 8C 8B " + _le(ST["gold"]), "dec         dword ptr [ebx+ecx*4+%08Xh]" % ST["gold"])
    a.raw("59", "pop         ecx")
    a.raw("FF 84 8B " + _le(ST["gold"]), "inc         dword ptr [ebx+ecx*4+%08Xh]" % ST["gold"])
    a.label("st_challenge_medal")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("jne", "st_challenge_daily")
    st_unlock_id("gold")
    a.label("st_challenge_daily")
    t_mem("8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "st_challenge_done")
    a.raw("51", "push        ecx")
    a.call("ch_today")
    a.raw("59", "pop         ecx")
    t_mem("3B", 0, CH_DAY, "cmp         eax,dword ptr %s")
    a.jcc_short("jne", "st_challenge_done")               # an earlier day's challenge
    for name in ("streak", "a_streak"):                   # the stats' streak and the achievements' own
        a.raw("8D BB " + _le(ST[name]), "lea         edi,[ebx+%08Xh]" % ST[name])
        a.call("st_streak")
    a.label("st_challenge_gold")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("jne", "st_challenge_done")
    a.raw("3B 83 " + _le(ST["dgold_day"]), "cmp         eax,dword ptr [ebx+%08Xh]" % ST["dgold_day"])
    a.jcc_short("je", "st_challenge_done")
    st_inc("dgold")
    a.raw("89 83 " + _le(ST["dgold_day"]), "mov         dword ptr [ebx+%08Xh],eax" % ST["dgold_day"])
    a.label("st_challenge_done")
    a.call("st_check")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # A new time trial record (phantom_promote copied the run). Keeps all registers.
    a.label("st_record")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.call("st_init")
    st_inc("records")
    # Phantomjäger (1.13): the run beat a record that this save set before on this class and
    # track (rec_bits); esi = the run's header (+4Ch track from 1, +50h class)
    a.raw("8B 46 50", "mov         eax,dword ptr [esi+50h]")
    a.raw("83 F8 05", "cmp         eax,5")
    a.jcc_short("ja", "st_record_done")
    a.raw("8B 4E 4C", "mov         ecx,dword ptr [esi+4Ch]")
    a.raw("49", "dec         ecx")
    a.raw("83 F9 07", "cmp         ecx,7")
    a.jcc_short("ja", "st_record_done")
    a.raw("8D 04 C1", "lea         eax,[ecx+eax*8]")
    a.raw("0F AB 83 " + _le(ST["rec_bits"]), "bts         dword ptr [ebx+%08Xh],eax" % ST["rec_bits"])
    a.jcc_short("jae", "st_record_done")                  # the first record here in this save
    st_inc("a_beats")
    a.label("st_record_done")
    a.call("st_check")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The championship trophy page (ecx = menu): the game's page; a championship won counts
    # (once per race), then the earned achievements as labels.
    a.label("trophy_build")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(PAGE_BUILD_LAST)
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.call("st_init")
    a.raw("83 BB FC 01 00 00 00", "cmp         dword ptr [ebx+000001FCh],0")    # kart 0 first
    a.jcc_near("jne", "trophy_build_labels")
    disp = tdisp(RT_TROPHY)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_near("jne", "trophy_build_labels")              # counted already
    t_store(RT_TROPHY, 1)
    st_inc("champs")
    a.raw("8B 43 10", "mov         eax,dword ptr [ebx+10h]")
    a.raw("83 F8 06", "cmp         eax,6")
    a.jcc_short("jae", "trophy_build_labels")
    a.call("st_unlock")                                   # "Meister <class>" (achievements 0..5)
    a.raw("8B 4B 24", "mov         ecx,dword ptr [ebx+24h]")
    a.raw("83 E1 03", "and         ecx,3")
    a.raw("8D 0C 81", "lea         ecx,[ecx+eax*4]")
    a.raw("0F AB 8B " + _le(ST["champ_bits"]), "bts         dword ptr [ebx+%08Xh],ecx" % ST["champ_bits"])
    a.raw("8B 93 " + _le(ST["champ_bits"]), "mov         edx,dword ptr [ebx+%08Xh]" % ST["champ_bits"])
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("trophy_build_count")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "trophy_build_counted")
    a.raw("8D 42 FF", "lea         eax,[edx-1]")
    a.raw("23 D0", "and         edx,eax")
    a.raw("41", "inc         ecx")
    a.jmp_short("trophy_build_count")
    a.label("trophy_build_counted")
    a.raw("83 F9 0C", "cmp         ecx,0Ch")                # two championships in each of six classes
    a.jcc_short("jb", "trophy_build_labels")
    st_unlock_id("grand")
    a.label("trophy_build_labels")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The end of the trophy page's own build in Menu::SetPage (esi = menu), in place of its
    # "no item selected": the achievements earned as labels.
    a.label("trophy_end")
    a.raw("C7 86 48 01 00 00 9C FF FF FF", "mov         dword ptr [esi+00000148h],0FFFFFF9Ch")   # displaced
    a.raw("60", "pushad")
    a.call("tune_base")
    a.raw("BA " + _le(TROPHY_Y_POP), "mov         edx,%s" % _imm(TROPHY_Y_POP))
    # the last item the game's message of an unlock (a label at TROPHY_Y_MSG): the labels above it
    a.raw("8B 86 38 01 00 00", "mov         eax,dword ptr [esi+00000138h]")
    a.raw("3B 86 34 01 00 00", "cmp         eax,dword ptr [esi+00000134h]")
    a.jcc_short("je", "trophy_end_labels")
    bits = struct.unpack("<I", struct.pack("<f", TROPHY_Y_MSG))[0]
    off = (0x28 - MENU_ITEM_SIZE) & 0xFFFFFFFF
    a.raw("81 B8 %s %s" % (_le(off), _le(bits)), "cmp         dword ptr [eax+%08Xh],%s" % (off, _imm(bits)))
    a.jcc_short("jne", "trophy_end_labels")
    a.raw("BA " + _le(TROPHY_Y_POP_MSG), "mov         edx,%s" % _imm(TROPHY_Y_POP_MSG))
    a.label("trophy_end_labels")
    a.call("st_pop_labels")
    a.raw("61", "popad")
    a.jmp(TROPHY_END_BACK)

    # The highscore page (16h, ecx = menu): its "Zurück" (item 3) becomes "Statistik", and
    # "Zurück" comes again as item 7.
    a.label("hs_build")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(PAGE_BUILD_LAST)
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("8B 86 38 01 00 00", "mov         eax,dword ptr [esi+00000138h]")
    a.raw("2B 86 34 01 00 00", "sub         eax,dword ptr [esi+00000134h]")
    a.raw("3D " + _le(7 * MENU_ITEM_SIZE), "cmp         eax,%s" % _imm(7 * MENU_ITEM_SIZE))
    a.jcc_short("jne", "hs_build_done")
    a.raw("B9 " + _le(HS_ITEM_STATS), "mov         ecx,%s" % _imm(HS_ITEM_STATS))
    a.raw("B8 " + _le(TXT_ST_BUTTON), "mov         eax,%s" % _imm(TXT_ST_BUTTON))
    a.call("st_item_text")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    item_float(HS_ITEM_CHAMP, 0x28, HS_Y_CHAMP)
    item_float(HS_ITEM_STATS, 0x28, HS_Y_STATS)
    item_float(HS_ITEM_LINE, 0x28, HS_Y_LINE)
    a.raw("B8 " + _le(TXT_BACK), "mov         eax,%s" % _imm(TXT_BACK))
    a.raw("BA " + _le(HS_Y_BACK), "mov         edx,%s" % _imm(HS_Y_BACK))
    a.call("tune_button")
    a.label("hs_build_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # Item ecx of the page (esi = menu) gets text eax. Keeps all registers.
    a.label("st_item_text")
    a.raw("60", "pushad")
    a.raw("8B F9", "mov         edi,ecx")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    a.raw("8B D4", "mov         edx,esp")
    a.call("ch_text")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("8B C7", "mov         eax,edi")
    a.call("item_setstr")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The highscore page's input: "menu select" on "Statistik" or on the new "Zurück"; all else
    # goes to the game's handler.
    a.label("hs_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_lea("eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_short("jne", "hs_update_game")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 F8 %02X" % HS_ITEM_STATS, "cmp         eax,%s" % _imm(HS_ITEM_STATS))
    a.jcc_short("je", "hs_update_stats")
    a.raw("83 F8 %02X" % HS_ITEM_BACK, "cmp         eax,%s" % _imm(HS_ITEM_BACK))
    a.jcc_short("jne", "hs_update_game")
    ch_page(0)
    ch_select(1)                                          # "Bestzeiten"
    a.jmp("tune_out")
    a.label("hs_update_stats")
    ch_page(PAGE_STATS)
    a.jmp("tune_out")
    a.label("hs_update_game")
    a.raw("8B CE", "mov         ecx,esi")
    a.raw("5D", "pop         ebp")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.jmp(PAGE_UPDATE_MAIN)

    # -- power-up hits (1.12) ------------------------------------------------------------------
    # eax = player 1's car, or 0. ebp = tune_T. Keeps the other registers.
    a.label("st_player")
    t_mov("eax", CAR_MANAGER)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "st_player_done")
    a.raw("52", "push        edx")
    a.raw("8B 50 10", "mov         edx,dword ptr [eax+10h]")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "st_player_none")
    a.raw("8B 02", "mov         eax,dword ptr [edx]")
    a.label("st_player_none")
    a.raw("5A", "pop         edx")
    a.label("st_player_done")
    a.raw("C3", "ret")

    # eax = the PU_TAB entry of object ecx (ecx = 0: a free entry), or 0. ebp = tune_T.
    a.label("pu_find")
    a.raw("52", "push        edx")
    t_lea("eax", PU_TAB)
    a.raw("BA " + _le(PU_N), "mov         edx,%s" % _imm(PU_N))
    a.label("pu_find_loop")
    a.raw("39 08", "cmp         dword ptr [eax],ecx")
    a.jcc_short("je", "pu_find_done")
    a.raw("83 C0 %02X" % PU_SIZE, "add         eax,%s" % _imm(PU_SIZE))
    a.raw("4A", "dec         edx")
    a.jcc_short("jne", "pu_find_loop")
    a.raw("33 C0", "xor         eax,eax")
    a.label("pu_find_done")
    a.raw("5A", "pop         edx")
    a.raw("C3", "ret")

    # A new race: no power-ups, no hits. ebp = tune_T. Keeps all registers.
    a.label("pu_clear")
    a.raw("60", "pushad")
    t_lea("edi", RT_HITMASK)
    a.raw("33 C0", "xor         eax,eax")
    a.raw("B9 " + _le((PU_TAB + PU_N * PU_SIZE - RT_HITMASK) // 4), "mov         ecx,%s" % _imm((PU_TAB + PU_N * PU_SIZE - RT_HITMASK) // 4))
    a.raw("F3 AB", "rep stos    dword ptr es:[edi]")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # Player 1 was reset: the rockets in the air no longer count for "Entkommen". Keeps all.
    a.label("pu_reset")
    a.raw("60", "pushad")
    t_lea("eax", PU_TAB)
    a.raw("B9 " + _le(PU_N), "mov         ecx,%s" % _imm(PU_N))
    a.label("pu_reset_loop")
    a.raw("80 48 14 %02X" % PU_RESET, "or          byte ptr [eax+14h],%s" % _imm(PU_RESET))
    a.raw("83 C0 %02X" % PU_SIZE, "add         eax,%s" % _imm(PU_SIZE))
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "pu_reset_loop")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # In place of "call 0040E7D0" in fn 0x4022C0 (a new game element; esi = the car that fired):
    # the element, and a PU_TAB entry when player 1 fired it (or when it is a rocket).
    for va, kind in PU_CREATE_CALLS:
        a.label("pu_create%d" % kind)
        a.raw("6A %02X" % kind, "push        %s" % _imm(kind))
        a.jmp("pu_create")
    a.label("pu_create")
    for _ in range(3):
        a.raw("FF 74 24 10", "push        dword ptr [esp+10h]")
    a.call(OBJ_CREATE)
    a.raw("60", "pushad")
    a.call("tune_base")
    a.raw("8B 5C 24 20", "mov         ebx,dword ptr [esp+20h]")      # the kind
    a.raw("8B F8", "mov         edi,eax")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_near("je", "pu_create_done")
    a.raw("8B CF", "mov         ecx,edi")
    a.call("pu_find")                                         # an old entry of this address
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "pu_create_new")
    a.raw("C7 00 00 00 00 00", "mov         dword ptr [eax],0")
    a.label("pu_create_new")
    a.call("st_player")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "pu_create_done")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("3B F0", "cmp         esi,eax")
    a.jcc_short("jne", "pu_create_other")
    a.raw("B2 %02X" % PU_MINE, "mov         dl,%s" % _imm(PU_MINE))
    a.jmp_short("pu_create_keep")
    a.label("pu_create_other")
    a.raw("83 FB %02X" % PU_MISSILE, "cmp         ebx,%s" % _imm(PU_MISSILE))
    a.jcc_near("jne", "pu_create_done")                   # only the rockets of the others
    a.label("pu_create_keep")
    a.raw("52", "push        edx")                                       # the flags
    t_mov("ecx", CAR_MANAGER)
    a.raw("D9 41 20", "fld         dword ptr [ecx+20h]")             # the race clock
    t_lea("edx", PU_TAB)                                      # a free entry, or one older than PU_AGE
    a.raw("B9 " + _le(PU_N), "mov         ecx,%s" % _imm(PU_N))
    a.label("pu_create_slot")
    a.raw("83 3A 00", "cmp         dword ptr [edx],0")
    a.jcc_short("je", "pu_create_got")
    a.raw("D9 42 08", "fld         dword ptr [edx+8]")
    t_mem("D8", 0, "pu_age", "fadd        dword ptr %s")
    a.raw("D8 D9", "fcomp       st(1)")
    fpu_flags(0x01)
    a.jcc_short("jne", "pu_create_got")                   # old + PU_AGE < now
    a.raw("83 C2 %02X" % PU_SIZE, "add         edx,%s" % _imm(PU_SIZE))
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "pu_create_slot")
    a.raw("DD D8", "fstp        st(0)")
    a.raw("5A", "pop         edx")
    a.jmp_short("pu_create_done")                         # full
    a.label("pu_create_got")
    a.raw("8B C2", "mov         eax,edx")
    a.raw("5A", "pop         edx")
    a.raw("D9 58 08", "fstp        dword ptr [eax+8]")
    a.raw("89 38", "mov         dword ptr [eax],edi")
    a.raw("89 58 04", "mov         dword ptr [eax+4],ebx")
    a.raw("83 FB %02X" % PU_HOLE, "cmp         ebx,%s" % _imm(PU_HOLE))
    a.jcc_short("jne", "pu_create_front")
    a.raw("80 BE 1D 03 00 00 00", "cmp         byte ptr [esi+0000031Dh],0")   # thrown backwards
    a.jcc_short("je", "pu_create_front")
    a.raw("80 CA %02X" % PU_REAR, "or          dl,%s" % _imm(PU_REAR))
    a.label("pu_create_front")
    a.raw("89 50 14", "mov         dword ptr [eax+14h],edx")
    a.raw("8B 4E 10", "mov         ecx,dword ptr [esi+10h]")         # where it was fired (x, z)
    a.raw("89 48 0C", "mov         dword ptr [eax+0Ch],ecx")
    a.raw("8B 4E 18", "mov         ecx,dword ptr [esi+18h]")
    a.raw("89 48 10", "mov         dword ptr [eax+10h],ecx")
    a.label("pu_create_done")
    a.raw("61", "popad")
    a.raw("59", "pop         ecx")
    a.raw("C2 0C 00", "ret         0Ch")

    # The hit messages of the five power-ups: the message as the game sends it, then the hit for
    # the stats (eax = 0: the kart was hit; else a blue light, a shield or a reset held it off).
    regs = {"eax": 0, "ecx": 1, "edx": 2, "ebx": 3, "esp": 4, "ebp": 5, "esi": 6, "edi": 7}
    for va, end, kind, orig, obj, car in PU_HIT_SITES:
        a.label("pu_hit%d" % kind)
        a.raw("50", "push        eax")
        for hexb, text in orig:
            a.raw(hexb, text)
        a.call(MSG_NAME)
        a.raw("8B C8", "mov         ecx,eax")
        a.call(MSG_SEND)
        a.raw("60", "pushad")
        a.raw("8B %02X" % (0xC8 + regs[obj]), "mov         ecx,%s" % obj)
        reg, op, off = car[:3], car[3], int(car[4:], 16)
        if op == "-":
            a.raw("8D %02X %02X" % (0x50 + regs[reg], (-off) & 0xFF), "lea         edx,[%s-%Xh]" % (reg, off))
        else:
            a.raw("8B %02X %02X" % (0x50 + regs[reg], off), "mov         edx,dword ptr [%s+%Xh]" % (reg, off))
        a.raw("BE " + _le(kind), "mov         esi,%s" % _imm(kind))
        a.call("pu_hit")
        a.raw("61", "popad")
        a.jmp(end)

    # A power-up hit: eax = the answer of the hit message (0: hit), ecx = the power-up, edx = the
    # kart (or 0), esi = the kind. Clobbers all registers but esp.
    a.label("pu_hit")
    a.call("tune_base")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_near("je", "pu_hit_done")
    a.raw("8B F8", "mov         edi,eax")
    # The answer does not tell a refused message from a hit. The kart's handler (0x4305F0)
    # refuses every power-up while its Blaulicht or Schutzschild is on (car+274h 2, 3) or while
    # it is set back (car+29Ch 20); a hit sets car+274h to -1 and car+29Ch to 24.
    a.raw("8B 82 74 02 00 00", "mov         eax,dword ptr [edx+00000274h]")
    a.raw("83 F8 %02X" % PU_SIREN, "cmp         eax,%s" % _imm(PU_SIREN))
    a.jcc_short("je", "pu_hit_held")
    a.raw("83 F8 %02X" % PU_SHIELD, "cmp         eax,%s" % _imm(PU_SHIELD))
    a.jcc_short("je", "pu_hit_held")
    a.raw("83 BA 9C 02 00 00 %02X" % CAR_ANIM_RESPAWN, "cmp         dword ptr [edx+0000029Ch],%s" % _imm(CAR_ANIM_RESPAWN))
    a.jcc_short("jne", "pu_hit_answer")
    a.label("pu_hit_held")
    a.raw("BF 01 00 00 00", "mov         edi,1")
    a.label("pu_hit_answer")
    t_mov("ebx", GP_POINTER)
    a.call("st_init")
    a.call("st_player")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "pu_hit_done")
    a.raw("3B D0", "cmp         edx,eax")
    a.jcc_short("jne", "pu_hit_other")
    # player 1 is the target
    a.raw("83 FE %02X" % PU_MISSILE, "cmp         esi,%s" % _imm(PU_MISSILE))
    a.jcc_short("jne", "pu_hit_me")
    t_mem("89", 1, MSL_HITOBJ, "mov         dword ptr %s,ecx")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_short("je", "pu_hit_me")                        # it hit
    a.raw("83 BA 74 02 00 00 %02X" % PU_SHIELD, "cmp         dword ptr [edx+00000274h],%s" % _imm(PU_SHIELD))
    a.jcc_short("jne", "pu_hit_me")                       # held off, but not by the shield
    st_unlock_id("shield")
    a.label("pu_hit_me")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_near("jne", "pu_hit_done")
    st_inc("hits")
    rt_inc(RT_N_HIT)
    t_mem("89", 6, DBG_HIT_TYPE, "mov         dword ptr %s,esi")
    dbg_stamp(DBG_HIT_T)
    disp = tdisp(RT_FLAGS)
    a.raw("83 8D %s %02X" % (_le(disp), RT_HIT), "or          dword ptr [ebp+%08Xh],%s" % (disp, _imm(RT_HIT)))
    a.jmp("pu_hit_done")
    a.label("pu_hit_other")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_near("jne", "pu_hit_done")
    a.raw("50", "push        eax")                                       # [esp] = player 1's car
    a.call("pu_find")
    a.raw("8B F8", "mov         edi,eax")                               # the entry
    a.raw("85 FF", "test        edi,edi")
    a.jcc_near("je", "pu_hit_pop")
    a.raw("F6 47 14 %02X" % PU_MINE, "test        byte ptr [edi+14h],%s" % _imm(PU_MINE))
    a.jcc_near("je", "pu_hit_pop")
    a.raw("39 77 04", "cmp         dword ptr [edi+4],esi")
    a.jcc_near("jne", "pu_hit_pop")
    st_inc("hits_given")
    st_inc("a_hits")
    rt_inc(RT_N_GIVEN)
    dbg_stamp(DBG_GIVEN_T)
    t_mem("89", 6, RT_LAST_TYPE, "mov         dword ptr %s,esi")
    t_mov("ecx", CAR_MANAGER)
    a.raw("D9 41 20", "fld         dword ptr [ecx+20h]")
    a.raw("D8 67 08", "fsub        dword ptr [edi+8]")
    t_mem("D9", 3, RT_LAST_DT, "fstp        dword ptr %s")      # seconds since it was fired
    a.raw("8B 0C 24", "mov         ecx,dword ptr [esp]")
    a.raw("D9 42 10", "fld         dword ptr [edx+10h]")
    a.raw("D8 61 10", "fsub        dword ptr [ecx+10h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("D9 42 18", "fld         dword ptr [edx+18h]")
    a.raw("D8 61 18", "fsub        dword ptr [ecx+18h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")
    t_mem("D9", 3, RT_LAST_DIST, "fstp        dword ptr %s")    # metres between the kart and player 1
    a.raw("8B 4F 14", "mov         ecx,dword ptr [edi+14h]")         # the flags
    for kind, key in ((PU_BALL, "sniper"), (PU_XFIELD, "xfield"), (PU_FAKE, "fake"), (PU_HOLE, "hole")):
        a.raw("83 FE %02X" % kind, "cmp         esi,%s" % _imm(kind))
        a.jcc_short("jne", "pu_hit_not_" + key)
        if kind == PU_BALL:                       # how far the ball flew: from where it was fired
            a.raw("8B 07", "mov         eax,dword ptr [edi]")
            a.raw("D9 40 10", "fld         dword ptr [eax+10h]")
            a.raw("D8 67 0C", "fsub        dword ptr [edi+0Ch]")
            a.raw("D8 C8", "fmul        st,st(0)")
            a.raw("D9 40 18", "fld         dword ptr [eax+18h]")
            a.raw("D8 67 10", "fsub        dword ptr [edi+10h]")
            a.raw("D8 C8", "fmul        st,st(0)")
            a.raw("DE C1", "faddp       st(1),st")
            a.raw("D9 FA", "fsqrt")
            t_mem("D8", 3, "pu_sniper", "fcomp       dword ptr %s")
            fpu_flags(0x01)
            a.jcc_short("jne", "pu_hit_not_" + key)       # nearer
        elif kind == PU_FAKE:
            a.raw("F6 C1 %02X" % PU_NEARBOX, "test        cl,%s" % _imm(PU_NEARBOX))
            a.jcc_short("je", "pu_hit_not_" + key)
        else:
            if kind == PU_HOLE:
                a.raw("F6 C1 %02X" % PU_REAR, "test        cl,%s" % _imm(PU_REAR))
                a.jcc_short("jne", "pu_hit_not_" + key)
            t_mem("D9", 0, RT_LAST_DT, "fld         dword ptr %s")
            t_mem("D8", 3, "pu_%s_s" % key, "fcomp       dword ptr %s")
            fpu_flags(0x41)
            a.jcc_short("je", "pu_hit_not_" + key)        # later
        st_unlock_id(key)
        a.label("pu_hit_not_" + key)
    for kind in (PU_BALL, PU_FAKE, PU_MISSILE):           # gone with the hit
        a.raw("83 FE %02X" % kind, "cmp         esi,%s" % _imm(kind))
        a.jcc_short("jne", "pu_hit_stays%d" % kind)
        a.raw("C7 07 00 00 00 00", "mov         dword ptr [edi],0")
        a.label("pu_hit_stays%d" % kind)
    # which kart: its index in the race
    a.raw("5E", "pop         esi")                                        # player 1's car
    t_mov("eax", CAR_MANAGER)
    a.raw("8B 48 10", "mov         ecx,dword ptr [eax+10h]")
    a.raw("8B 40 14", "mov         eax,dword ptr [eax+14h]")
    a.raw("2B C1", "sub         eax,ecx")
    a.raw("C1 F8 02", "sar         eax,2")                               # the number of karts
    a.raw("83 F8 08", "cmp         eax,8")
    a.jcc_near("ja", "pu_hit_check")
    a.raw("33 FF", "xor         edi,edi")
    a.label("pu_hit_index")
    a.raw("3B F8", "cmp         edi,eax")
    a.jcc_near("jae", "pu_hit_check")
    a.raw("39 14 B9", "cmp         dword ptr [ecx+edi*4],edx")
    a.jcc_short("je", "pu_hit_found")
    a.raw("47", "inc         edi")
    a.jmp_short("pu_hit_index")
    a.label("pu_hit_found")
    t_mem("0F AB", 7, RT_HITMASK, "bts         dword ptr %s,edi")
    a.raw("8B 8E " + _le(CAR_LAPS), "mov         ecx,dword ptr [esi+%08Xh]" % CAR_LAPS)
    a.raw("83 F9 07", "cmp         ecx,7")
    a.jcc_short("jbe", "pu_hit_lap")
    a.raw("B9 07 00 00 00", "mov         ecx,7")
    a.label("pu_hit_lap")
    a.raw("B2 01", "mov         dl,1")
    a.raw("D2 E2", "shl         dl,cl")
    disp = tdisp(RT_LAPMASK)
    a.raw("08 94 3D " + _le(disp), "or          byte ptr [ebp+edi+%08Xh],dl" % disp)
    a.raw("8A 94 3D " + _le(disp), "mov         dl,byte ptr [ebp+edi+%08Xh]" % disp)
    a.raw("80 E2 07", "and         dl,7")
    a.raw("80 FA 07", "cmp         dl,7")
    a.jcc_short("jne", "pu_hit_laps")
    st_unlock_id("lapshit")
    a.label("pu_hit_laps")
    a.raw("8B C8", "mov         ecx,eax")                               # every other kart hit?
    a.raw("33 D2", "xor         edx,edx")
    a.raw("42", "inc         edx")
    a.raw("D3 E2", "shl         edx,cl")
    a.raw("83 EA 02", "sub         edx,2")
    a.raw("83 F9 03", "cmp         ecx,3")
    a.jcc_short("jb", "pu_hit_check")                     # a duel: one hit is no "Jeder kriegt was"
    t_mem("3B", 2, RT_HITMASK, "cmp         edx,dword ptr %s")
    a.jcc_short("jne", "pu_hit_check")
    st_unlock_id("allhit")
    a.label("pu_hit_check")
    a.call("st_check")
    a.jmp_short("pu_hit_done")
    a.label("pu_hit_pop")
    a.raw("58", "pop         eax")
    a.label("pu_hit_done")
    a.raw("C3", "ret")

    # In place of "call 00401780" where a rocket is deleted (esi = the rocket): a rocket of the
    # others that had locked onto player 1 and did not reach the kart: "Entkommen".
    a.label("pu_rocket_near")                             # 0x457FE2: it exploded at its point
    a.raw("6A 01", "push        1")
    a.jmp_short("pu_rocket_end_go")
    a.label("pu_rocket_end")                              # 0x45807B: its time is up
    a.raw("6A 00", "push        0")
    a.label("pu_rocket_end_go")
    a.raw("60", "pushad")
    a.call("tune_base")
    a.raw("8B CE", "mov         ecx,esi")
    a.call("pu_find")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "pu_rocket_end_done")
    a.raw("C7 00 00 00 00 00", "mov         dword ptr [eax],0")
    a.raw("F6 40 14 %02X" % (PU_MINE | PU_RESET), "test        byte ptr [eax+14h],%s" % _imm(PU_MINE | PU_RESET))
    a.jcc_short("jne", "pu_rocket_end_done")
    a.call("st_player")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "pu_rocket_end_done")
    a.raw("39 46 6C", "cmp         dword ptr [esi+6Ch],eax")
    a.jcc_short("jne", "pu_rocket_end_done")             # it had not locked onto player 1
    t_mem("3B", 6, MSL_HITOBJ, "cmp         esi,dword ptr %s")
    a.jcc_short("je", "pu_rocket_end_done")               # it reached the kart
    a.raw("83 7C 24 20 00", "cmp         dword ptr [esp+20h],0")
    a.jcc_short("je", "pu_rocket_end_done")               # its time ran out
    a.raw("8B 90 74 02 00 00", "mov         edx,dword ptr [eax+00000274h]")
    a.raw("83 FA %02X" % PU_SIREN, "cmp         edx,%s" % _imm(PU_SIREN))
    a.jcc_short("je", "pu_rocket_end_done")
    a.raw("83 FA %02X" % PU_SHIELD, "cmp         edx,%s" % _imm(PU_SHIELD))
    a.jcc_short("je", "pu_rocket_end_done")
    a.raw("D9 46 10", "fld         dword ptr [esi+10h]")       # it exploded close to player 1
    a.raw("D8 60 10", "fsub        dword ptr [eax+10h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("D9 46 18", "fld         dword ptr [esi+18h]")
    a.raw("D8 60 18", "fsub        dword ptr [eax+18h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D9 FA", "fsqrt")
    t_mem("D8", 3, "pu_escape", "fcomp       dword ptr %s")
    fpu_flags(0x41)
    a.jcc_short("je", "pu_rocket_end_done")               # farther
    t_mov("ebx", GP_POINTER)
    a.call("st_init")
    st_unlock_id("escape")
    a.label("pu_rocket_end_done")
    a.raw("61", "popad")
    a.raw("83 C4 04", "add         esp,4")
    a.jmp(GAME_ELEMENTS)

    # The item box's update (BOX_HOOK, ecx = the box): a fake box of player 1 close to a box that
    # is there gets PU_NEARBOX.
    a.label("pu_box")
    a.raw("83 EC 24", "sub         esp,24h")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("8B F9", "mov         edi,ecx")
    a.raw("80 7F 68 00", "cmp         byte ptr [edi+68h],0")
    a.jcc_short("je", "pu_box_back")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_lea("esi", PU_TAB)
    a.raw("B9 " + _le(PU_N), "mov         ecx,%s" % _imm(PU_N))
    a.label("pu_box_loop")
    a.raw("8B 06", "mov         eax,dword ptr [esi]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "pu_box_next")
    a.raw("83 7E 04 %02X" % PU_FAKE, "cmp         dword ptr [esi+4],%s" % _imm(PU_FAKE))
    a.jcc_short("jne", "pu_box_next")
    a.raw("F6 46 14 %02X" % PU_MINE, "test        byte ptr [esi+14h],%s" % _imm(PU_MINE))
    a.jcc_short("je", "pu_box_next")
    a.raw("F6 46 14 %02X" % PU_NEARBOX, "test        byte ptr [esi+14h],%s" % _imm(PU_NEARBOX))
    a.jcc_short("jne", "pu_box_next")
    a.raw("D9 47 10", "fld         dword ptr [edi+10h]")
    a.raw("D8 60 10", "fsub        dword ptr [eax+10h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("D9 47 18", "fld         dword ptr [edi+18h]")
    a.raw("D8 60 18", "fsub        dword ptr [eax+18h]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    t_mem("D8", 3, "pu_fake_m2", "fcomp       dword ptr %s")
    fpu_flags(0x01)
    a.jcc_short("je", "pu_box_next")                      # not closer
    a.raw("80 4E 14 %02X" % PU_NEARBOX, "or          byte ptr [esi+14h],%s" % _imm(PU_NEARBOX))
    a.label("pu_box_next")
    a.raw("83 C6 %02X" % PU_SIZE, "add         esi,%s" % _imm(PU_SIZE))
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "pu_box_loop")
    a.raw("61", "popad")
    a.label("pu_box_back")
    a.jmp(BOX_BACK)

    # Geschenkesammler (1.13). At a new race (st_frame_new; ebx = GameParameters, edi = player 1's
    # car, ebp = tune_T): the mask of all groups of the track (gp+50h), no group and no lap yet. Keeps all
    # registers.
    a.label("box_init")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("8B 4B 50", "mov         ecx,dword ptr [ebx+50h]")             # the level of this race, 0..7
    a.raw("33 C0", "xor         eax,eax")
    a.raw("83 F9 %02X" % len(BOX_GROUPS), "cmp         ecx,%s" % _imm(len(BOX_GROUPS)))
    a.jcc_short("jae", "box_init_set")                    # no table: never earned
    disp = tdisp("box_counts")
    a.raw("0F B6 8C 0D " + _le(disp), "movzx       ecx,byte ptr [ebp+ecx+%08Xh]" % disp)
    a.raw("83 C8 FF", "or          eax,0FFFFFFFFh")
    a.raw("D3 E0", "shl         eax,cl")
    a.raw("F7 D0", "not         eax")                    # (1 << groups) - 1
    a.label("box_init_set")
    t_mem("89", 0, BOX_FULL, "mov         dword ptr %s,eax")
    a.raw("8B 87 " + _le(CAR_LAPS), "mov         eax,dword ptr [edi+%08Xh]" % CAR_LAPS)
    t_mem("89", 0, BOX_LAP, "mov         dword ptr %s,eax")
    a.raw("33 C0", "xor         eax,eax")
    t_mem("89", 0, BOX_MASK, "mov         dword ptr %s,eax")
    t_mem("89", 0, BOX_OK, "mov         dword ptr %s,eax")
    a.raw("59", "pop         ecx")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # A new lap of player 1 (esi = the car, ebp = tune_T): the lap before counts if it had every
    # group, else BOX_OK becomes BOX_FAIL for the rest of the race. Keeps all registers.
    a.label("box_lap")
    a.raw("50", "push        eax")
    a.raw("8B 86 " + _le(CAR_LAPS), "mov         eax,dword ptr [esi+%08Xh]" % CAR_LAPS)
    t_mem("3B", 0, BOX_LAP, "cmp         eax,dword ptr %s")
    a.jcc_short("jle", "box_lap_done")
    t_mem("89", 0, BOX_LAP, "mov         dword ptr %s,eax")
    t_mov("eax", BOX_MASK)
    t_store(BOX_MASK, 0)
    t_mem("3B", 0, BOX_FULL, "cmp         eax,dword ptr %s")
    a.jcc_short("jne", "box_lap_miss")
    rt_inc(BOX_OK)
    a.jmp_short("box_lap_done")
    a.label("box_lap_miss")
    t_store(BOX_OK, BOX_FAIL)
    a.label("box_lap_done")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # A kart took an item box (BOX_TAKE, edi = the box, ebp = the kart's index): if it is player 1,
    # the box's group goes into BOX_MASK.
    a.label("box_take")
    a.raw("8B 48 24", "mov         ecx,dword ptr [eax+24h]")   # the game's code: the box's respawn time
    a.raw("89 4F 6C", "mov         dword ptr [edi+6Ch],ecx")
    a.raw("C6 47 68 00", "mov         byte ptr [edi+68h],0")
    a.raw("60", "pushad")
    a.raw("8B F5", "mov         esi,ebp")
    a.call("tune_base")
    t_mov("ecx", CAR_MANAGER)
    a.raw("8B 49 10", "mov         ecx,dword ptr [ecx+10h]")
    a.raw("8B 34 B1", "mov         esi,dword ptr [ecx+esi*4]")       # the kart
    t_mem("3B", 6, RT_CAR, "cmp         esi,dword ptr %s")
    a.jcc_short("jne", "box_take_done")                   # not player 1
    a.call("box_lap")                                     # a lap counted in this frame
    t_mov("ebx", GP_POINTER)
    a.raw("8B 4B 50", "mov         ecx,dword ptr [ebx+50h]")             # the level of this race, 0..7
    a.raw("83 F9 %02X" % len(BOX_GROUPS), "cmp         ecx,%s" % _imm(len(BOX_GROUPS)))
    a.jcc_short("jae", "box_take_done")
    disp = tdisp("box_first")
    a.raw("0F B6 84 0D " + _le(disp), "movzx       eax,byte ptr [ebp+ecx+%08Xh]" % disp)
    disp = tdisp("box_counts")
    a.raw("0F B6 8C 0D " + _le(disp), "movzx       ecx,byte ptr [ebp+ecx+%08Xh]" % disp)
    a.raw("8D 04 40", "lea         eax,[eax+eax*2]")
    t_lea("edx", "box_tab")
    a.raw("8D 14 82", "lea         edx,[edx+eax*4]")         # the track's first group: x, z, radius squared
    a.raw("33 DB", "xor         ebx,ebx")
    a.label("box_take_loop")
    a.raw("3B D9", "cmp         ebx,ecx")
    a.jcc_short("jae", "box_take_done")                   # in no group
    a.raw("D9 47 10", "fld         dword ptr [edi+10h]")
    a.raw("D8 22", "fsub        dword ptr [edx]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("D9 47 18", "fld         dword ptr [edi+18h]")
    a.raw("D8 62 04", "fsub        dword ptr [edx+4]")
    a.raw("D8 C8", "fmul        st,st(0)")
    a.raw("DE C1", "faddp       st(1),st")
    a.raw("D8 5A 08", "fcomp       dword ptr [edx+8]")
    fpu_flags(0x01)
    a.jcc_short("jne", "box_take_group")                  # inside its circle
    a.raw("83 C2 0C", "add         edx,0Ch")
    a.raw("43", "inc         ebx")
    a.jmp_short("box_take_loop")
    a.label("box_take_group")
    t_mem("0F AB", 3, BOX_MASK, "bts         dword ptr %s,ebx")
    a.label("box_take_done")
    a.raw("61", "popad")
    a.jmp(BOX_TAKE_BACK)

    # ecx = the number of achievements earned. ebx = GameParameters. Clobbers eax, edx.
    a.label("st_ach_count")
    a.raw("33 C9", "xor         ecx,ecx")
    for k in range(2):
        a.raw("8B 93 " + _le(ST["ach"] + 4 * k), "mov         edx,dword ptr [ebx+%08Xh]" % (ST["ach"] + 4 * k))
        a.label("st_ach_count%d" % k)
        a.raw("85 D2", "test        edx,edx")
        a.jcc_short("je", "st_ach_counted%d" % k)
        a.raw("8D 42 FF", "lea         eax,[edx-1]")
        a.raw("23 D0", "and         edx,eax")
        a.raw("41", "inc         ecx")
        a.jmp_short("st_ach_count%d" % k)
        a.label("st_ach_counted%d" % k)
    a.raw("C3", "ret")

    # The x of the item added last (esi = menu) = the float bits in eax. Keeps all registers.
    a.label("st_last_x")
    a.raw("51", "push        ecx")
    a.raw("8B 8E 38 01 00 00", "mov         ecx,dword ptr [esi+00000138h]")
    a.raw("89 41 %02X" % ((0x24 - MENU_ITEM_SIZE) & 0xFF), "mov         dword ptr [ecx-%02Xh],eax" % (MENU_ITEM_SIZE - 0x24))
    a.raw("59", "pop         ecx")
    a.raw("C3", "ret")

    # The stats page (ecx = menu): item 0 "Erfolge: n von m", 1 "Statistik zurücksetzen", 2 "Zurück",
    # three pairs of labels
    # (the names right-aligned up to the middle, the values left-aligned from there), the title.
    # Frame: +0 a std::string, +60h a number, +100h the text.
    ST_FRAME = 0x100 + ST_TEXT_BUF
    a.label("stp_build")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    a.call("st_init")
    a.raw("81 EC " + _le(ST_FRAME), "sub         esp,%s" % _imm(ST_FRAME))

    def st_label(y):                     # the text at +100h as the values' label at y, with the names' label
        a.raw("68 " + _le(y), "push        %s" % _imm(y))
        a.raw("8D 84 24 04 01 00 00", "lea         eax,[esp+00000104h]")
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(ADD_LABEL)
        a.raw("B8 " + _le(struct.unpack("<I", struct.pack("<f", ST_X_VALUES))[0]), "mov         eax,%s" % _imm(struct.unpack("<I", struct.pack("<f", ST_X_VALUES))[0]))
        a.call("st_last_x")
        block = ST_Y0_ROWS.index(y)
        a.raw("B8 " + _le((TXT_ST_N1, TXT_ST_N2, TXT_ST_N3)[block]), "mov         eax,%s" % _imm((TXT_ST_N1, TXT_ST_N2, TXT_ST_N3)[block]))
        a.raw("8B D4", "mov         edx,esp")
        a.call("ch_text")
        a.raw("68 " + _le(y), "push        %s" % _imm(y))
        a.raw("50", "push        eax")
        a.raw("8B CE", "mov         ecx,esi")
        a.call(ADD_LABEL)
        a.raw("8B CC", "mov         ecx,esp")
        a.call(STR_DTOR)
        a.raw("B8 " + _le(struct.unpack("<I", struct.pack("<f", ST_X_NAMES))[0]), "mov         eax,%s" % _imm(struct.unpack("<I", struct.pack("<f", ST_X_NAMES))[0]))
        a.call("st_last_x")

    def st_printf(text_id, nargs):       # the nargs dwords pushed before -> the text at +100h
        a.raw("68 " + _le(text_id), "push        %s" % _imm(text_id))
        off = 0x100 + 4 * (nargs + 1)
        a.raw("8D 84 24 " + _le(off), "lea         eax,[esp+%08Xh]" % off)
        a.raw("50", "push        eax")
        a.call("tune_printf")
        a.raw("83 C4 %02X" % (4 * (nargs + 2)), "add         esp,%s" % _imm(4 * (nargs + 2)))

    def st_round(field, factor=None):    # eax = the float field (times a constant of top_consts), rounded
        a.raw("D9 83 " + _le(ST[field]), "fld         dword ptr [ebx+%08Xh]" % ST[field])
        if factor:
            fc("fmul", factor)
        a.raw("DB 5C 24 60", "fistp       dword ptr [esp+60h]")     # behind the std::string, also after pushes
        a.raw("8B 44 24 60", "mov         eax,dword ptr [esp+60h]")

    # item 0: "Erfolge: n von m"
    a.call("st_ach_count")
    a.raw("6A %02X" % len(ACHIEVEMENTS), "push        %s" % _imm(len(ACHIEVEMENTS)))
    a.raw("51", "push        ecx")
    st_printf(TXT_ST_ACH, 2)
    a.raw("68 " + _le(ST_Y_BUTTONS[ST_ITEM_ACH]), "push        %s" % _imm(ST_Y_BUTTONS[ST_ITEM_ACH]))
    a.raw("8D 84 24 04 01 00 00", "lea         eax,[esp+00000104h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_BUTTON)
    for text_id, item in ((TXT_ST_RESET, ST_ITEM_RESET), (TXT_BACK, ST_ITEM_BACK)):
        a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
        a.raw("BA " + _le(ST_Y_BUTTONS[item]), "mov         edx,%s" % _imm(ST_Y_BUTTONS[item]))
        a.call("tune_button")
    # block 1: race time, distance, top speed, best average and its track, races, wins
    a.raw("B8 " + _le(TXT_ST_NONE), "mov         eax,%s" % _imm(TXT_ST_NONE))
    a.raw("8B 8B " + _le(ST["avg_track"]), "mov         ecx,dword ptr [ebx+%08Xh]" % ST["avg_track"])
    a.raw("83 F9 08", "cmp         ecx,8")
    a.jcc_short("jae", "stp_build_track")
    a.raw("8D 81 " + _le(TXT_TRACK0), "lea         eax,[ecx+%08Xh]" % TXT_TRACK0)
    a.label("stp_build_track")
    a.raw("8B D4", "mov         edx,esp")
    a.call("ch_text")
    a.raw("89 44 24 64", "mov         dword ptr [esp+64h],eax")
    for name in ("wins", "opp_races", "races"):
        a.raw("FF B3 " + _le(ST[name]), "push        dword ptr [ebx+%08Xh]" % ST[name])
    a.raw("FF 74 24 70", "push        dword ptr [esp+70h]")              # the track
    st_round("avg", "kmh")
    a.raw("50", "push        eax")
    st_round("top", "kmh")
    a.raw("50", "push        eax")
    st_round("dist")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("B9 E8 03 00 00", "mov         ecx,3E8h")
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("50", "push        eax")                                       # km
    st_round("time")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("B9 3C 00 00 00", "mov         ecx,3Ch")
    a.raw("F7 F1", "div         eax,ecx")                                # minutes
    a.raw("33 D2", "xor         edx,edx")
    a.raw("F7 F1", "div         eax,ecx")                                # hours, minutes
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    st_printf(TXT_ST_L1, 9)
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    st_label(ST_Y0_ROWS[0])
    # block 2: the mean place, championships, time trial records, challenges and medals
    for name in ("nomedal", "bronze", "silver", "gold", "ch", "records", "champs"):
        a.raw("FF B3 " + _le(ST[name]), "push        dword ptr [ebx+%08Xh]" % ST[name])
    a.raw("8B 8B " + _le(ST["opp_races"]), "mov         ecx,dword ptr [ebx+%08Xh]" % ST["opp_races"])
    a.raw("33 C0", "xor         eax,eax")
    a.raw("85 C9", "test        ecx,ecx")
    a.jcc_short("je", "stp_build_place")
    a.raw("6B 83 %s 0A" % _le(ST["places"]), "imul        eax,dword ptr [ebx+%08Xh],0Ah" % ST["places"])
    a.raw("8B D1", "mov         edx,ecx")
    a.raw("D1 EA", "shr         edx,1")
    a.raw("03 C2", "add         eax,edx")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("F7 F1", "div         eax,ecx")                                # the mean place times 10
    a.label("stp_build_place")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("B9 0A 00 00 00", "mov         ecx,0Ah")
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    st_printf(TXT_ST_L2, 9)
    st_label(ST_Y0_ROWS[1])
    # block 3: the daily streak, power-ups used and hits, hit by power-ups, crashes
    for name in ("crashes", "hits", "hits_given", "used", "beststreak"):
        a.raw("FF B3 " + _le(ST[name]), "push        dword ptr [ebx+%08Xh]" % ST[name])
    a.call("ch_today")
    a.raw("2B 83 " + _le(ST["lastday"]), "sub         eax,dword ptr [ebx+%08Xh]" % ST["lastday"])
    a.raw("8B 8B " + _le(ST["streak"]), "mov         ecx,dword ptr [ebx+%08Xh]" % ST["streak"])
    a.raw("83 F8 01", "cmp         eax,1")
    a.jcc_short("jbe", "stp_build_streak")
    a.raw("33 C9", "xor         ecx,ecx")                                # the last daily is older than yesterday
    a.label("stp_build_streak")
    a.raw("51", "push        ecx")
    st_printf(TXT_ST_L3, 6)
    st_label(ST_Y0_ROWS[2])
    a.raw("81 C4 " + _le(ST_FRAME), "add         esp,%s" % _imm(ST_FRAME))
    a.raw("B8 " + _le(TXT_ST_TITLE), "mov         eax,%s" % _imm(TXT_ST_TITLE))
    a.call("tune_title")
    ch_select(0)
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The page of achievements (ecx = menu): items 0..ACH_ROWS-1 the names from ACH_TOP (gold once
    # earned, else grey), "Erfolge zurücksetzen", "Zurück", then the explanation and the state of the one selected
    # (ACH_SEL), the title. Frame: +0 a std::string, +40h the text.
    a.label("ach_build")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    a.call("st_init")
    a.raw("81 EC " + _le(ACH_FRAME), "sub         esp,%s" % _imm(ACH_FRAME))
    a.raw("33 FF", "xor         edi,edi")
    a.label("ach_build_row")
    t_mem("8B", 0, ACH_TOP, "mov         eax,dword ptr %s")
    a.raw("03 C7", "add         eax,edi")
    disp = tdisp("ach_order")
    a.raw("0F B6 84 05 " + _le(disp), "movzx       eax,byte ptr [ebp+eax+%08Xh]" % disp)
    a.raw("50", "push        eax")
    a.raw("05 " + _le(TXT_ACH_NAME0), "add         eax,%s" % _imm(TXT_ACH_NAME0))
    a.raw("8B 0C 24", "mov         ecx,dword ptr [esp]")
    a.call("ach_hidden")
    a.jcc_short("jae", "ach_build_shown")
    a.raw("B8 " + _le(TXT_ACH_HIDDEN), "mov         eax,%s" % _imm(TXT_ACH_HIDDEN))
    a.label("ach_build_shown")
    a.raw("8D 54 24 04", "lea         edx,[esp+4]")
    a.call("ch_text")
    a.raw("59", "pop         ecx")
    t_lea("edx", "st_grey")
    a.raw("0F A3 8B " + _le(ST["ach"]), "bt          dword ptr [ebx+%08Xh],ecx" % ST["ach"])
    a.jcc_short("jae", "ach_build_colour")
    t_lea("edx", "st_gold")
    a.label("ach_build_colour")
    a.raw("50", "push        eax")                                       # the name
    a.raw("52", "push        edx")                                       # its colour
    a.raw("68 " + _le(TXT_ACH_ROW), "push        %s" % _imm(TXT_ACH_ROW))
    a.raw("8D 44 24 4C", "lea         eax,[esp+4Ch]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 10", "add         esp,10h")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("6B C7 %02X" % ACH_DY, "imul        eax,edi,%s" % _imm(ACH_DY))
    a.raw("05 " + _le(ACH_Y0), "add         eax,%s" % _imm(ACH_Y0))
    a.raw("50", "push        eax")
    a.raw("8D 44 24 44", "lea         eax,[esp+44h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_BUTTON)
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % ACH_ROWS, "cmp         edi,%s" % _imm(ACH_ROWS))
    a.jcc_near("jb", "ach_build_row")
    for text_id, y in ((TXT_ACH_RESET, ACH_Y_RESET), (TXT_BACK, ACH_Y_BACK)):     # ACH_ITEM_RESET, ACH_ITEM_BACK
        a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
        a.raw("BA " + _le(y), "mov         edx,%s" % _imm(y))
        a.call("tune_button")
    # the one selected: its explanation and below it its state, in one label (a long explanation
    # takes two lines): earned, the progress towards its threshold, or nothing
    t_mem("8B", 0, ACH_SEL, "mov         eax,dword ptr %s")
    a.raw("0F B6 84 05 " + _le(disp), "movzx       eax,byte ptr [ebp+eax+%08Xh]" % disp)
    a.raw("8B C8", "mov         ecx,eax")
    a.call("ach_hidden")
    a.jcc_near("jb", "ach_build_hidden")
    a.raw("05 " + _le(TXT_ACH_DESC0), "add         eax,%s" % _imm(TXT_ACH_DESC0))
    a.raw("8B D4", "mov         edx,esp")
    a.call("ch_text")
    a.raw("8B F8", "mov         edi,eax")                 # the explanation (its std::string at [esp])
    t_mem("8B", 1, ACH_SEL, "mov         ecx,dword ptr %s")
    a.raw("0F B6 8C 0D " + _le(disp), "movzx       ecx,byte ptr [ebp+ecx+%08Xh]" % disp)
    a.raw("0F A3 8B " + _le(ST["ach"]), "bt          dword ptr [ebx+%08Xh],ecx" % ST["ach"])
    a.jcc_short("jae", "ach_build_open")
    a.raw("B8 " + _le(TXT_ACH_DONE), "mov         eax,%s" % _imm(TXT_ACH_DONE))
    a.jmp("ach_build_one")
    a.label("ach_build_open")
    a.raw("83 F9 %02X" % ACH["presets"], "cmp         ecx,%s" % _imm(ACH["presets"]))
    a.jcc_near("je", "ach_build_presets")
    a.raw("C1 E1 04", "shl         ecx,4")
    t_lea("edx", "ach_prog")
    a.raw("03 CA", "add         ecx,edx")
    a.raw("8B 11", "mov         edx,dword ptr [ecx]")
    a.raw("B8 " + _le(TXT_ACH_DESCF), "mov         eax,%s" % _imm(TXT_ACH_DESCF))
    a.raw("85 D2", "test        edx,edx")
    a.jcc_near("je", "ach_build_one")                    # no number to show
    a.raw("0F BA F2 1F", "btr         edx,1Fh")
    a.jcc_short("jb", "ach_build_float")
    a.raw("DB 04 13", "fild        dword ptr [ebx+edx]")
    a.jmp_short("ach_build_value")
    a.label("ach_build_float")
    a.raw("D9 04 13", "fld         dword ptr [ebx+edx]")
    a.raw("D8 49 04", "fmul        dword ptr [ecx+4]")
    a.label("ach_build_value")
    a.raw("DB 5C 24 30", "fistp       dword ptr [esp+30h]")
    a.raw("8B 44 24 30", "mov         eax,dword ptr [esp+30h]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jns", "ach_build_low")
    a.raw("33 C0", "xor         eax,eax")
    a.label("ach_build_low")
    a.raw("3B 41 08", "cmp         eax,dword ptr [ecx+8]")
    a.jcc_short("jl", "ach_build_high")
    a.raw("8B 41 08", "mov         eax,dword ptr [ecx+8]")       # not earned yet: below the target
    a.raw("48", "dec         eax")
    a.label("ach_build_high")
    a.raw("FF 71 08", "push        dword ptr [ecx+8]")
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")
    a.raw("FF 71 0C", "push        dword ptr [ecx+0Ch]")
    a.raw("8D 44 24 50", "lea         eax,[esp+50h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 14", "add         esp,14h")
    a.jmp("ach_build_label")
    # Alle Vorlagen (1.13): the explanation names the presets still to win (in place of "Stand")
    a.label("ach_build_presets")
    a.raw("8D 94 24 " + _le(ACH_NAMES), "lea         edx,[esp+%08Xh]" % ACH_NAMES)
    a.raw("C6 02 00", "mov         byte ptr [edx],0")
    assert PRESETS_OWN == list(range(PRESETS_OWN[0], PRESETS_OWN[-1] + 1))
    a.raw("57", "push        edi")
    a.raw("6A 00", "push        0")                       # [esp]: the presets still to win
    a.raw("BF " + _le(PRESETS_OWN[0]), "mov         edi,%s" % _imm(PRESETS_OWN[0]))
    a.label("ach_build_preset")
    a.raw("0F A3 BB " + _le(ST["preset_bits"]), "bt          dword ptr [ebx+%08Xh],edi" % ST["preset_bits"])
    a.jcc_short("jb", "ach_build_won")
    a.raw("52", "push        edx")
    a.raw("8B C7", "mov         eax,edi")
    a.call("tune_preset_name")
    a.raw("5A", "pop         edx")
    a.raw("FF 04 24", "inc         dword ptr [esp]")
    a.label("ach_build_end")
    a.raw("80 3A 00", "cmp         byte ptr [edx],0")
    a.jcc_short("je", "ach_build_sep")
    a.raw("42", "inc         edx")
    a.jmp_short("ach_build_end")
    a.label("ach_build_sep")
    a.raw("66 C7 02 2C 20", "mov         word ptr [edx],202Ch")      # ", "
    a.raw("83 C2 02", "add         edx,2")
    a.label("ach_build_won")
    a.raw("47", "inc         edi")
    a.raw("83 FF %02X" % (PRESETS_OWN[-1] + 1), "cmp         edi,%s" % _imm(PRESETS_OWN[-1] + 1))
    a.jcc_short("jb", "ach_build_preset")
    a.raw("59", "pop         ecx")
    a.raw("5F", "pop         edi")
    a.raw("8D 84 24 " + _le(ACH_NAMES), "lea         eax,[esp+%08Xh]" % ACH_NAMES)
    a.raw("3B D0", "cmp         edx,eax")
    a.jcc_short("je", "ach_build_names")
    a.raw("C6 42 FE 00", "mov         byte ptr [edx-2],0")    # no ", " after the last one
    a.label("ach_build_names")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("68 " + _le(TXT_ACH_PRESETS), "push        %s" % _imm(TXT_ACH_PRESETS))
    a.raw("8D 44 24 4C", "lea         eax,[esp+4Ch]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 10", "add         esp,10h")
    a.jmp("ach_build_label")
    # a hidden one (1.13): the hint, nothing else
    a.label("ach_build_hidden")
    a.raw("B8 " + _le(TXT_ACH_HIDDEN_DESC), "mov         eax,%s" % _imm(TXT_ACH_HIDDEN_DESC))
    a.raw("8B D4", "mov         edx,esp")
    a.call("ch_text")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("B8 " + _le(TXT_ACH_DESCF), "mov         eax,%s" % _imm(TXT_ACH_DESCF))
    a.label("ach_build_one")                              # eax = a text with the explanation only
    a.raw("57", "push        edi")
    a.raw("50", "push        eax")
    a.raw("8D 44 24 48", "lea         eax,[esp+48h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.label("ach_build_label")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("68 " + _le(ACH_Y_DESC), "push        %s" % _imm(ACH_Y_DESC))
    a.raw("8D 44 24 44", "lea         eax,[esp+44h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    # the position of the one selected in the list, "n von m" (the saved challenges' text)
    a.raw("68 " + _le(len(ACHIEVEMENTS)), "push        %s" % _imm(len(ACHIEVEMENTS)))
    t_mem("8B", 0, ACH_SEL, "mov         eax,dword ptr %s")
    a.raw("40", "inc         eax")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_CHL_COUNT), "push        %s" % _imm(TXT_CHL_COUNT))
    a.raw("8D 44 24 4C", "lea         eax,[esp+4Ch]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 10", "add         esp,10h")
    a.raw("68 " + _le(ACH_Y_COUNT), "push        %s" % _imm(ACH_Y_COUNT))
    a.raw("8D 44 24 44", "lea         eax,[esp+44h]")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.label("ach_build_title")
    a.raw("81 C4 " + _le(ACH_FRAME), "add         esp,%s" % _imm(ACH_FRAME))
    a.raw("B8 " + _le(TXT_ACH_TITLE), "mov         eax,%s" % _imm(TXT_ACH_TITLE))
    a.call("tune_title")
    t_mem("8B", 0, ACH_SEL, "mov         eax,dword ptr %s")
    t_mem("2B", 0, ACH_TOP, "sub         eax,dword ptr %s")
    a.raw("89 86 48 01 00 00", "mov         dword ptr [esi+00000148h],eax")
    t_mem("89", 0, ACH_PREV, "mov         dword ptr %s,eax")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # Is achievement ecx hidden ("?")? "below" if it is: one of ACH_TUNING, not earned, and the
    # tuning class locked ("Alles freigeschaltet" shows it). ebx = GameParameters, ebp = tune_T.
    # Keeps all registers.
    a.label("ach_hidden")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    disp = tdisp("ach_tuning_mask")
    a.raw("0F A3 8D " + _le(disp), "bt          dword ptr [ebp+%08Xh],ecx" % disp)
    a.jcc_short("jae", "ach_hidden_done")
    a.raw("0F A3 8B " + _le(ST["ach"]), "bt          dword ptr [ebx+%08Xh],ecx" % ST["ach"])
    a.jcc_short("jb", "ach_hidden_earned")
    a.raw("8B C3", "mov         eax,ebx")
    a.call("unlock_level")
    a.raw("83 F9 05", "cmp         ecx,5")                # below 5: locked
    a.jmp_short("ach_hidden_done")
    a.label("ach_hidden_earned")
    a.raw("F8", "clc")
    a.label("ach_hidden_done")
    a.raw("59", "pop         ecx")
    a.raw("58", "pop         eax")
    a.raw("C3", "ret")

    # The input of the page of achievements (ecx = menu, [esp+4] = frame time): a row selected
    # (keys or mouse) shows its explanation; "menu down" on the last row and "menu up" on the
    # first scroll the list; "Zurück" and "menu back" lead to the stats page.
    a.label("ach_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("33 FF", "xor         edi,edi")                  # bit 0 "menu down", bit 1 "menu up"
    t_lea("eax", STR_MENU_DOWN)
    a.call("tune_pressed")
    a.jcc_short("jne", "ach_update_nodown")
    a.raw("83 CF 01", "or          edi,1")
    a.label("ach_update_nodown")
    t_lea("eax", STR_MENU_UP)
    a.call("tune_pressed")
    a.jcc_short("jne", "ach_update_noup")
    a.raw("83 CF 02", "or          edi,2")
    a.label("ach_update_noup")
    a.raw("FF 74 24 14", "push        dword ptr [esp+14h]")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(MENU_NAVIGATE)
    list_side("ach_update")
    t_lea("eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_near("je", "ach_update_back")
    t_mem("8B", 0, ACH_PREV, "mov         eax,dword ptr %s")
    a.raw("F7 C7 01 00 00 00", "test        edi,1")
    a.jcc_short("je", "ach_update_up")
    a.raw("83 F8 %02X" % ACH_ITEM_BACK, "cmp         eax,%s" % _imm(ACH_ITEM_BACK))
    a.jcc_short("jne", "ach_update_notback")
    t_store(ACH_TOP, 0)                                # down on "Zurück": the list from its top
    t_store(ACH_SEL, 0)
    a.jmp("ach_update_rebuild")
    a.label("ach_update_notback")
    a.raw("83 F8 %02X" % (ACH_ROWS - 1), "cmp         eax,%s" % _imm(ACH_ROWS - 1))
    a.jcc_short("jne", "ach_update_up")
    t_mem("8B", 2, ACH_SEL, "mov         edx,dword ptr %s")
    a.raw("42", "inc         edx")
    a.raw("83 FA %02X" % len(ACHIEVEMENTS), "cmp         edx,%s" % _imm(len(ACHIEVEMENTS)))
    a.jcc_short("jae", "ach_update_up")
    t_mem("89", 2, ACH_SEL, "mov         dword ptr %s,edx")
    t_mem("FF", 0, ACH_TOP, "inc         dword ptr %s")
    a.jmp_short("ach_update_rebuild")
    a.label("ach_update_up")
    a.raw("F7 C7 02 00 00 00", "test        edi,2")
    a.jcc_short("je", "ach_update_moved")
    a.raw("83 F8 %02X" % ACH_ITEM_RESET, "cmp         eax,%s" % _imm(ACH_ITEM_RESET))
    a.jcc_short("je", "ach_update_last")                   # up on the first button below the list: the last entry
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "ach_update_moved")
    t_mem("8B", 2, ACH_TOP, "mov         edx,dword ptr %s")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "ach_update_moved")                  # up on the first entry: the game's wrap to the last item
    a.raw("4A", "dec         edx")
    t_mem("89", 2, ACH_TOP, "mov         dword ptr %s,edx")
    t_mem("89", 2, ACH_SEL, "mov         dword ptr %s,edx")
    a.jmp_short("ach_update_rebuild")
    a.label("ach_update_last")                          # the last entry
    t_store(ACH_TOP, len(ACHIEVEMENTS) - ACH_ROWS)
    t_store(ACH_SEL, len(ACHIEVEMENTS) - 1)
    a.jmp_short("ach_update_rebuild")
    a.label("ach_update_moved")
    a.raw("8B 96 48 01 00 00", "mov         edx,dword ptr [esi+00000148h]")
    a.raw("3B D0", "cmp         edx,eax")
    a.jcc_short("je", "ach_update_input")
    t_mem("89", 2, ACH_PREV, "mov         dword ptr %s,edx")
    a.raw("83 FA %02X" % ACH_ROWS, "cmp         edx,%s" % _imm(ACH_ROWS))
    a.jcc_short("jae", "ach_update_input")
    t_mem("03", 2, ACH_TOP, "add         edx,dword ptr %s")
    t_mem("89", 2, ACH_SEL, "mov         dword ptr %s,edx")
    a.label("ach_update_rebuild")
    ch_page(PAGE_ACH)
    a.jmp("tune_out")
    a.label("ach_update_input")
    t_lea("eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "tune_out")
    a.raw("83 BE 48 01 00 00 %02X" % ACH_ITEM_RESET, "cmp         dword ptr [esi+00000148h],%s" % _imm(ACH_ITEM_RESET))
    a.jcc_short("jne", "ach_update_notreset")
    t_store(CONF_KIND, CONF_ACH_RESET)                     # the question first (conf_update)
    ch_page(PAGE_CONF)
    a.jmp("tune_out")
    a.label("ach_update_notreset")
    a.raw("83 BE 48 01 00 00 %02X" % ACH_ITEM_BACK, "cmp         dword ptr [esi+00000148h],%s" % _imm(ACH_ITEM_BACK))
    a.jcc_near("jne", "tune_out")
    a.label("ach_update_back")
    ch_page(PAGE_STATS)
    a.jmp("tune_out")

    # The input of the stats page and of the page of achievements.
    a.label("stp_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("FF 74 24 14", "push        dword ptr [esp+14h]")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(MENU_NAVIGATE)
    t_lea("eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_short("je", "stp_update_back")
    t_lea("eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "tune_out")
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_STATS, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_STATS))
    a.jcc_short("jne", "stp_update_back")                 # the page of achievements: "Zurück"
    a.raw("83 BE 48 01 00 00 %02X" % ST_ITEM_RESET, "cmp         dword ptr [esi+00000148h],%s" % _imm(ST_ITEM_RESET))
    a.jcc_short("jne", "stp_update_notreset")
    t_store(CONF_KIND, CONF_ST_RESET)                      # the question first (conf_update)
    ch_page(PAGE_CONF)
    a.jmp("tune_out")
    a.label("stp_update_notreset")
    a.raw("83 BE 48 01 00 00 %02X" % ST_ITEM_ACH, "cmp         dword ptr [esi+00000148h],%s" % _imm(ST_ITEM_ACH))
    a.jcc_short("jne", "stp_update_back")
    for f in (ACH_TOP, ACH_SEL, ACH_PREV):
        t_store(f, 0)
    ch_page(PAGE_ACH)
    a.jmp("tune_out")
    a.label("stp_update_back")
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_STATS, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_STATS))
    a.jcc_short("jne", "stp_update_to_stats")
    ch_page(PAGE_HS)
    ch_select(HS_ITEM_STATS)
    a.jmp("tune_out")
    a.label("stp_update_to_stats")
    ch_page(PAGE_STATS)
    a.jmp("tune_out")

    # In place of "mov ecx,esi / call [eax+14h]" (File::Write of GameParameters, at both places
    # that save settings.dat): the file gets the player's own settings, never the challenge's.
    for k, va in enumerate(CH_SAVE_HOOKS):
        a.label("ch_save%d" % k)
        a.call("ch_swap_if")
        a.raw("8B CE", "mov         ecx,esi")
        a.raw("FF 50 14", "call        dword ptr [eax+14h]")
        a.call("ch_swap_if")
        a.jmp(va + 5)

    # xorshift32 on CH_SEED: eax = the next number. ebp = tune_T. Clobbers edx.
    a.label("ch_next")
    t_mem("8B", 0, CH_SEED, "mov         eax,dword ptr %s")
    for op, sh in (("shl", 13), ("shr", 17), ("shl", 5)):
        a.raw("8B D0", "mov         edx,eax")
        a.raw("C1 %s %02X" % ("E2" if op == "shl" else "EA", sh), "%-11s edx,%s" % (op, _imm(sh)))
        a.raw("33 C2", "xor         eax,edx")
    t_mem("89", 0, CH_SEED, "mov         dword ptr %s,eax")
    a.raw("C3", "ret")

    def ch_mod(n):                       # eax = edx = the next number % n (unsigned)
        a.call("ch_next")
        a.raw("33 D2", "xor         edx,edx")
        a.raw("B9 " + _le(n), "mov         ecx,%s" % _imm(n))
        a.raw("F7 F1", "div         eax,ecx")
        a.raw("8B C2", "mov         eax,edx")

    # The draw: eax = seed, ebx = GameParameters, ebp = tune_T. Writes the challenge's settings
    # into GameParameters (see challenge_draw). Clobbers eax, ecx, edx. This is draw version 1,
    # the only one so far: a version 2 branches on CH_VER here and keeps this code and its tables
    # for version 1 (chl_build then sets CH_VER per row for the medal colours, and back after).
    a.label("ch_draw")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "ch_draw_seed")
    a.raw("40", "inc         eax")
    a.label("ch_draw_seed")
    t_mem("89", 0, CH_SEED, "mov         dword ptr %s,eax")
    t_mem("89", 0, CH_SEED0, "mov         dword ptr %s,eax")
    ch_mod(8)
    a.raw("89 43 20", "mov         dword ptr [ebx+20h],eax")         # track
    ch_mod(1000)
    t_mem("89", 0, CH_TMP, "mov         dword ptr %s,eax")
    t_mem("DB", 0, CH_TMP, "fild        dword ptr %s")
    t_mem("D8", 1, "ch_milli", "fmul        dword ptr %s")
    t_mem("D9", 3, CH_START, "fstp        dword ptr %s")
    ch_mod(CH_METRES_SPAN)
    a.raw("05 " + _le(CH_METRES_MIN), "add         eax,%s" % _imm(CH_METRES_MIN))
    t_mem("89", 0, CH_TMP, "mov         dword ptr %s,eax")
    t_mem("DB", 0, CH_TMP, "fild        dword ptr %s")
    a.raw("8B 4B 20", "mov         ecx,dword ptr [ebx+20h]")
    disp = tdisp("ch_paths")
    a.raw("D8 B4 8D " + _le(disp), "fdiv        dword ptr [ebp+ecx*4+%08Xh]" % disp)
    t_mem("D8", 2, "ch_len_min", "fcom        dword ptr %s")
    fpu_flags(0x01)
    a.jcc_short("je", "ch_draw_min")                 # share >= minimum
    a.raw("DD D8", "fstp        st(0)")
    t_mem("D9", 0, "ch_len_min", "fld         dword ptr %s")
    a.label("ch_draw_min")
    disp = tdisp("ch_len_min") + 4
    a.raw("D8 95 " + _le(disp), "fcom        dword ptr [ebp+%08Xh]" % disp)
    fpu_flags(0x41)
    a.jcc_short("jne", "ch_draw_max")                # share <= maximum
    a.raw("DD D8", "fstp        st(0)")
    a.raw("D9 85 " + _le(disp), "fld         dword ptr [ebp+%08Xh]" % disp)
    a.label("ch_draw_max")
    t_mem("D9", 3, CH_LEN, "fstp        dword ptr %s")
    ch_mod(7)
    a.raw("89 43 58", "mov         dword ptr [ebx+58h],eax")         # player 1's character
    a.label("ch_draw_set")
    ch_mod(CH_SET_COUNT)
    a.raw("8B 4B 20", "mov         ecx,dword ptr [ebx+20h]")
    disp = tdisp("ch_pair_out")                      # 8 bytes per track, bit = set
    a.raw("0F A3 84 CD " + _le(disp), "bt          dword ptr [ebp+ecx*8+%08Xh],eax" % disp)
    a.jcc_short("jb", "ch_draw_set")                 # a set the computer karts drive badly here
    t_mem("89", 0, CH_SET, "mov         dword ptr %s,eax")
    a.raw("C1 E0 04", "shl         eax,4")
    t_lea("ecx", "ch_sets")
    a.raw("03 C8", "add         ecx,eax")
    for k in range(PRESET_VALUES):
        if k:
            a.raw("0F B7 41 %02X" % (2 * k), "movzx       eax,word ptr [ecx+%s]" % _imm(2 * k))
        else:
            a.raw("0F B7 01", "movzx       eax,word ptr [ecx]")
        a.raw("89 83 " + _le(TUNE_VALUES + 4 * k), "mov         dword ptr [ebx+%08Xh],eax" % (TUNE_VALUES + 4 * k))
    a.raw("C7 43 10 05 00 00 00", "mov         dword ptr [ebx+10h],5")       # the tuning class
    a.raw("C7 43 1C 00 00 00 00", "mov         dword ptr [ebx+1Ch],0")       # time trial
    # 60 FPS physics on; the low byte is the game's own bool, which must stay the player's: with
    # 0 the race start (0x408777) takes the debug path (track from the config's "level", 150 cc,
    # Moorhuhn)
    assert CH_SWAP[3] == PHYS_FLAG_OFFSET
    t_mem("8B", 0, CH_SAVE + 4 * 3, "mov         eax,dword ptr %s")
    a.raw("25 FF 00 00 00", "and         eax,0FFh")
    a.raw("0D " + _le(PHYS_MAGIC << 8), "or          eax,%s" % _imm(PHYS_MAGIC << 8))
    a.raw("89 43 %02X" % PHYS_FLAG_OFFSET, "mov         dword ptr [ebx+%s],eax" % _imm(PHYS_FLAG_OFFSET))
    a.call("ch_medals")
    a.raw("C3", "ret")

    # st0 = p (progress, 0 <= p < 1), ecx = track: st0 = the share of the lap time up to p
    # (ch_cum_tab, between two of its 65 points). ebp = tune_T. Clobbers eax, edx.
    cum = tdisp("ch_cum_tab")
    a.label("ch_cum")
    a.raw("D9 C0", "fld         st(0)")
    t_mem("D8", 1, "ch_n64", "fmul        dword ptr %s")
    a.raw("D9 C0", "fld         st(0)")
    t_mem("D8", 4, "ch_half", "fsub        dword ptr %s")
    t_mem("DB", 3, CH_TMP, "fistp       dword ptr %s")                    # j = floor(64 p)
    t_mem("8B", 0, CH_TMP, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jge", "ch_cum_lo")
    a.raw("33 C0", "xor         eax,eax")
    a.label("ch_cum_lo")
    a.raw("83 F8 3F", "cmp         eax,3Fh")
    a.jcc_short("jle", "ch_cum_hi")
    a.raw("B8 3F 00 00 00", "mov         eax,3Fh")
    a.label("ch_cum_hi")
    t_mem("89", 0, CH_TMP, "mov         dword ptr %s,eax")
    t_mem("DA", 4, CH_TMP, "fisub       dword ptr %s")                    # 64 p - j
    a.raw("69 D1 " + _le(65 * 4), "imul        edx,ecx,%s" % _imm(65 * 4))
    a.raw("8D 14 82", "lea         edx,[edx+eax*4]")
    a.raw("D9 84 15 " + _le(cum + 4), "fld         dword ptr [ebp+edx+%08Xh]" % (cum + 4))
    a.raw("D8 A4 15 " + _le(cum), "fsub        dword ptr [ebp+edx+%08Xh]" % cum)
    a.raw("DE C9", "fmulp       st(1),st")
    a.raw("D8 84 15 " + _le(cum), "fadd        dword ptr [ebp+edx+%08Xh]" % cum)
    a.raw("DD D9", "fstp        st(1)")
    a.raw("C3", "ret")

    # The medal times of the draw (ebx = GameParameters, ebp = tune_T; see challenge_medals).
    # Clobbers eax, ecx, edx.
    a.label("ch_medals")
    a.raw("8B 4B 20", "mov         ecx,dword ptr [ebx+20h]")                  # the track
    t_mem("D9", 0, CH_START, "fld         dword ptr %s")
    t_mem("D8", 0, CH_LEN, "fadd        dword ptr %s")                    # the end
    t_mem("D8", 2, "ch_one", "fcom        dword ptr %s")
    fpu_flags(0x01)
    a.jcc_short("jne", "ch_medals_end")                                         # end < 1
    t_mem("D8", 4, "ch_one", "fsub        dword ptr %s")
    a.call("ch_cum")
    t_mem("D8", 0, "ch_one", "fadd        dword ptr %s")
    a.jmp_short("ch_medals_start")
    a.label("ch_medals_end")
    a.call("ch_cum")
    a.label("ch_medals_start")
    t_mem("D9", 0, CH_START, "fld         dword ptr %s")
    a.call("ch_cum")
    a.raw("DE E9", "fsubp       st(1),st")                                   # share of the lap
    t_mem("8B", 0, CH_SET, "mov         eax,dword ptr %s")
    a.raw("C1 E1 06", "shl         ecx,6")
    a.raw("03 C8", "add         ecx,eax")                                    # track * 64 + set
    disp = tdisp("ch_pace_pair")
    a.raw("D8 8C 8D " + _le(disp), "fmul        dword ptr [ebp+ecx*4+%08Xh]" % disp)
    disp = tdisp("ch_pace_loss")
    a.raw("D8 84 85 " + _le(disp), "fadd        dword ptr [ebp+eax*4+%08Xh]" % disp)
    a.raw("8B 43 58", "mov         eax,dword ptr [ebx+58h]")
    disp = tdisp("ch_pace_char")
    a.raw("D8 8C 85 " + _le(disp), "fmul        dword ptr [ebp+eax*4+%08Xh]" % disp)
    for k in range(3):
        if k < 2:
            a.raw("D9 C0", "fld         st(0)")
        disp = tdisp("ch_medal_factors") + 4 * k
        a.raw("D8 8D " + _le(disp), "fmul        dword ptr [ebp+%08Xh]" % disp)
        t_mem("D8", 1, "ch_hundred", "fmul        dword ptr %s")
        a.raw("D9 FC", "frndint")
        t_mem("D8", 0, "ch_medal_up", "fadd        dword ptr %s")
        t_mem("D8", 1, "hundredth", "fmul        dword ptr %s")
        t_mem("D9", 3, CH_MEDALS + 4 * k, "fstp        dword ptr %s")
    a.raw("C3", "ret")

    # eax = today, in days since 1601 (UTC). ebp = tune_T. Clobbers ecx, edx.
    a.label("ch_today")
    a.raw("83 EC 08", "sub         esp,8")
    a.raw("54", "push        esp")
    t_call_import(IMP_SYSTIME)
    # FILETIME / DAY_100NS, exact: the game runs the x87 in single precision (Direct3D), so a
    # float division put the day change up to about 20 minutes off midnight (UTC). DAY_100NS =
    # 2^14 * 52734375: a shift, then a 64 / 32 bit division in two steps.
    a.raw("8B 04 24", "mov         eax,dword ptr [esp]")
    a.raw("8B 54 24 04", "mov         edx,dword ptr [esp+4]")
    a.raw("0F AC D0 0E", "shrd        eax,edx,0Eh")
    a.raw("C1 EA 0E", "shr         edx,0Eh")
    a.raw("89 04 24", "mov         dword ptr [esp],eax")
    a.raw("B9 " + _le(DAY_100NS >> 14), "mov         ecx,%s" % _imm(DAY_100NS >> 14))
    a.raw("8B C2", "mov         eax,edx")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("8B 04 24", "mov         eax,dword ptr [esp]")
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("C3", "ret")

    # eax = text id, edx = room for a std::string (1Ch bytes, not built yet): eax = the text.
    # Clobbers ecx, edx.
    a.label("ch_text")
    a.raw("6A 00", "push        0")
    a.raw("50", "push        eax")
    a.raw("52", "push        edx")
    a.call(TEXTMGR_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(GET_TEXT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(STR_CSTR)
    a.raw("C3", "ret")

    # The race mode page (4), after the game built it (ecx = menu): in the main menu its item 3,
    # the label "Zwei Spieler", becomes the button "Herausforderung", and the label comes again
    # behind the items. A challenge drawn before ends here.
    a.label("mode_build")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(PAGE_BUILD_LAST)
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov("eax", MAIN_PROGRAM)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "mode_build_done")
    a.raw("3B 70 04", "cmp         esi,dword ptr [eax+4]")
    a.jcc_near("jne", "mode_build_done")
    a.call("ch_disarm")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    a.raw("8B 8E 38 01 00 00", "mov         ecx,dword ptr [esi+00000138h]")
    a.raw("2B C8", "sub         ecx,eax")
    a.raw("81 F9 " + _le(7 * MENU_ITEM_SIZE), "cmp         ecx,%s" % _imm(7 * MENU_ITEM_SIZE))
    a.jcc_near("jb", "mode_build_done")
    item = MODE_ITEM_CH * MENU_ITEM_SIZE
    a.raw("C7 80 %s 01 00 00 00" % _le(item), "mov         dword ptr [eax+%08Xh],1" % item)   # a button
    bits = struct.unpack("<I", struct.pack("<f", MODE_Y_CH))[0]
    a.raw("C7 80 %s %s" % (_le(item + 0x28), _le(bits)), "mov         dword ptr [eax+%08Xh],%s" % (item + 0x28, _imm(bits)))
    a.raw("83 EC 1C", "sub         esp,1Ch")
    a.raw("B8 " + _le(TXT_CH_MODE), "mov         eax,%s" % _imm(TXT_CH_MODE))
    a.raw("8B D4", "mov         edx,esp")
    a.call("ch_text")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("8B 8E 34 01 00 00", "mov         ecx,dword ptr [esi+00000134h]")
    a.raw("81 C1 " + _le(item + 8), "add         ecx,%s" % _imm(item + 8))
    a.call("str_setc")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("B8 " + _le(TXT_TWO_PLAYERS), "mov         eax,%s" % _imm(TXT_TWO_PLAYERS))
    a.raw("8B D4", "mov         edx,esp")
    a.call("ch_text")
    a.raw("68 " + _le(MODE_Y_TWO), "push        %s" % _imm(MODE_Y_TWO))
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ADD_LABEL)
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    disp = tdisp(CH_FROM)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_short("je", "mode_build_done")
    t_store(CH_FROM, 0)
    ch_select(MODE_ITEM_CH)
    a.label("mode_build_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The challenge page (ecx = menu): the four buttons, and after a draw the lines with the
    # challenge. Stack: +0 and +20h two std::strings (track, character), +40h one for the time,
    # +60h the eight values as words, +70h two numbers, +80h the text (200h bytes).
    CH_FRAME, CH_BUF = 0x280, 0x80
    a.label("ch_build")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.raw("8D 8E 30 01 00 00", "lea         ecx,[esi+00000130h]")
    a.call(ITEMS_CLEAR)
    for text_id, y in zip((TXT_CH_RANDOM, TXT_CH_DAILY, TXT_CH_LIST), CH_Y_BUTTONS):   # items 0..2
        a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
        a.raw("BA " + _le(y), "mov         edx,%s" % _imm(y))
        a.call("tune_button")
    # item 3: "Speichern" after a draw, "Gespeichert" (a label) once saved, else an empty label
    a.raw("BA " + _le(CH_Y_BUTTONS[CH_ITEM_SAVE]), "mov         edx,%s" % _imm(CH_Y_BUTTONS[CH_ITEM_SAVE]))
    a.raw("B8 " + _le(TXT_OPT_EMPTY), "mov         eax,%s" % _imm(TXT_OPT_EMPTY))
    t_active()
    a.jcc_short("je", "ch_build_save_label")
    a.raw("B8 " + _le(TXT_CH_SAVED), "mov         eax,%s" % _imm(TXT_CH_SAVED))
    disp = tdisp(CH_SAVED)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_short("jge", "ch_build_save_label")
    a.raw("B8 " + _le(TXT_CH_SAVE), "mov         eax,%s" % _imm(TXT_CH_SAVE))
    a.call("tune_button")
    a.jmp_short("ch_build_save_done")
    a.label("ch_build_save_label")
    a.call("tune_label")
    a.label("ch_build_save_done")
    for text_id, y in zip((TXT_NEXT, TXT_BACK), CH_Y_BUTTONS[CH_ITEM_NEXT:]):   # items 4, 5
        a.raw("B8 " + _le(text_id), "mov         eax,%s" % _imm(text_id))
        a.raw("BA " + _le(y), "mov         edx,%s" % _imm(y))
        a.call("tune_button")
    a.raw("8B 86 34 01 00 00", "mov         eax,dword ptr [esi+00000134h]")
    for item, x in zip((CH_ITEM_RANDOM, CH_ITEM_DAILY, CH_ITEM_LIST, CH_ITEM_SAVE, CH_ITEM_NEXT), CH_X_TOP + CH_X_BOTTOM):
        item_float(item, 0x24, x)
    t_active()
    a.jcc_near("je", "ch_build_title")
    t_store(CH_LINES_DY, 0)
    a.call("ch_lines")
    a.jmp("ch_build_title")

    # The lines of the challenge drawn (esi = menu, ebx = GameParameters, ebp = tune_T), at
    # CH_Y_LINES + CH_LINES_DY: track, metres, start, driver (and the seed of a random one), the
    # values and the top speed, the medal times, the best time. Keeps ebx, esi, ebp.
    a.label("ch_lines")
    a.raw("81 EC " + _le(CH_FRAME), "sub         esp,%s" % _imm(CH_FRAME))
    # track, metres, start, driver
    a.raw("8B 43 20", "mov         eax,dword ptr [ebx+20h]")
    a.raw("05 " + _le(TXT_TRACK0), "add         eax,%s" % _imm(TXT_TRACK0))
    a.raw("8B D4", "mov         edx,esp")
    a.call("ch_text")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("8B 43 58", "mov         eax,dword ptr [ebx+58h]")
    a.raw("05 " + _le(TXT_CH_CHAR0), "add         eax,%s" % _imm(TXT_CH_CHAR0))
    a.raw("8D 54 24 20", "lea         edx,[esp+20h]")
    a.call("ch_text")
    a.raw("8B 4B 20", "mov         ecx,dword ptr [ebx+20h]")
    t_mem("D9", 0, CH_LEN, "fld         dword ptr %s")
    disp = tdisp("ch_paths")
    a.raw("D8 8C 8D " + _le(disp), "fmul        dword ptr [ebp+ecx*4+%08Xh]" % disp)
    a.raw("DB 5C 24 70", "fistp       dword ptr [esp+70h]")
    t_mem("D9", 0, CH_START, "fld         dword ptr %s")
    t_mem("D8", 1, "ch_hundred", "fmul        dword ptr %s")
    a.raw("DB 5C 24 74", "fistp       dword ptr [esp+74h]")
    # three words after the driver: the date of a daily one (day, month, year), the seed of a
    # random one (and two the text does not read)
    a.raw("89 44 24 78", "mov         dword ptr [esp+78h],eax")       # the driver (free until the medals)
    t_mem("8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "ch_lines_daily")
    a.raw("50", "push        eax")
    a.raw("50", "push        eax")
    t_mem("FF", 6, CH_SEED0, "push        dword ptr %s")
    a.raw("B9 " + _le(TXT_CH_DRAW_SEED), "mov         ecx,%s" % _imm(TXT_CH_DRAW_SEED))   # random: with its seed
    a.jmp_short("ch_lines_draw")
    a.label("ch_lines_daily")
    a.call("ch_date")
    a.raw("52", "push        edx")                                   # year
    a.raw("51", "push        ecx")                                   # month
    a.raw("50", "push        eax")                                   # day
    a.raw("B9 " + _le(TXT_CH_DRAW_DATE), "mov         ecx,%s" % _imm(TXT_CH_DRAW_DATE))   # daily: with its date
    a.label("ch_lines_draw")
    a.raw("FF B4 24 84 00 00 00", "push        dword ptr [esp+00000084h]")   # the driver
    a.raw("FF B4 24 84 00 00 00", "push        dword ptr [esp+00000084h]")   # start in percent
    a.raw("FF B4 24 84 00 00 00", "push        dword ptr [esp+00000084h]")   # metres
    a.raw("57", "push        edi")                                   # the track
    a.raw("51", "push        ecx")
    a.raw("8D 84 24 " + _le(CH_BUF + 0x20), "lea         eax,[esp+%08Xh]" % (CH_BUF + 0x20))
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 24", "add         esp,24h")
    ch_label(CH_Y_LINES[0], CH_BUF)
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("8D 4C 24 20", "lea         ecx,[esp+20h]")
    a.call(STR_DTOR)
    # the tuning values and the top speed, as on the pause page
    for k in range(PRESET_VALUES):
        a.raw("8B 83 " + _le(TUNE_VALUES + 4 * k), "mov         eax,dword ptr [ebx+%08Xh]" % (TUNE_VALUES + 4 * k))
        a.raw("66 89 44 24 %02X" % (0x60 + 2 * k), "mov         word ptr [esp+%Xh],ax" % (0x60 + 2 * k))
    a.raw("8D 54 24 60", "lea         edx,[esp+60h]")
    a.raw("8D 84 24 " + _le(CH_BUF), "lea         eax,[esp+%08Xh]" % CH_BUF)
    a.raw("56", "push        esi")
    a.raw("BE " + _le(TXT_PAUSE_VALUES), "mov         esi,%s" % _imm(TXT_PAUSE_VALUES))
    a.call("values_text_id")
    a.raw("5E", "pop         esi")
    a.raw("8D BC 24 " + _le(CH_BUF), "lea         edi,[esp+%08Xh]" % CH_BUF)
    a.raw("8D 93 " + _le(TUNE_VALUES), "lea         edx,[ebx+%08Xh]" % TUNE_VALUES)
    a.raw("B8 " + _le(TXT_TOP_PAUSE[0]), "mov         eax,%s" % _imm(TXT_TOP_PAUSE[0]))
    a.call("top_text")
    ch_label(CH_Y_LINES[1], CH_BUF)
    # the medals: three times into the strings at +0, +20h, +40h, their texts at +70h..+78h
    medal_times(0x70)
    a.raw("FF 74 24 78", "push        dword ptr [esp+78h]")           # bronze
    a.raw("FF 74 24 78", "push        dword ptr [esp+78h]")           # silver
    a.raw("FF 74 24 78", "push        dword ptr [esp+78h]")           # gold
    a.raw("68 " + _le(TXT_CH_MEDALS), "push        %s" % _imm(TXT_CH_MEDALS))
    a.raw("8D 84 24 " + _le(CH_BUF + 0x10), "lea         eax,[esp+%08Xh]" % (CH_BUF + 0x10))
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 14", "add         esp,14h")
    ch_label(CH_Y_LINES[2], CH_BUF)
    medal_strings_free()
    # the best time (of the day, for the daily challenge of today)
    a.call("ch_best_ids")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("89 54 24 7C", "mov         dword ptr [esp+7Ch],edx")
    t_mem("8B", 0, CH_BEST, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "ch_build_no_best")
    t_lea("eax", CH_BEST)
    a.call("ch_tags")
    a.raw("52", "push        edx")                                         # the closing tag
    a.raw("50", "push        eax")                                         # the opening tag
    t_mem("FF", 6, CH_BEST, "push        dword ptr %s")
    a.raw("8D 44 24 4C", "lea         eax,[esp+4Ch]")
    a.raw("50", "push        eax")
    a.call(TIME_TEXT)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(STR_CSTR)
    a.raw("59", "pop         ecx")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("57", "push        edi")
    a.raw("8D 84 24 " + _le(CH_BUF + 0x10), "lea         eax,[esp+%08Xh]" % (CH_BUF + 0x10))
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 14", "add         esp,14h")
    a.raw("8D 4C 24 40", "lea         ecx,[esp+40h]")
    a.call(STR_DTOR)
    a.jmp_short("ch_build_best")
    a.label("ch_build_no_best")
    a.raw("FF 74 24 7C", "push        dword ptr [esp+7Ch]")
    a.raw("8D 84 24 " + _le(CH_BUF + 4), "lea         eax,[esp+%08Xh]" % (CH_BUF + 4))
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.label("ch_build_best")
    ch_label(CH_Y_LINES[3], CH_BUF)
    a.label("ch_build_lines_done")
    a.raw("81 C4 " + _le(CH_FRAME), "add         esp,%s" % _imm(CH_FRAME))
    a.raw("C3", "ret")
    a.label("ch_build_title")
    a.raw("B8 " + _le(TXT_CH_TITLE), "mov         eax,%s" % _imm(TXT_CH_TITLE))
    a.call("tune_title")
    ch_select(CH_ITEM_RANDOM)
    t_active()
    a.jcc_short("je", "ch_build_done")
    ch_select(CH_ITEM_NEXT)                         # after a draw: "Weiter"
    a.label("ch_build_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The challenge page's input (ecx = menu, [esp+4] = frame time).
    a.label("ch_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("FF 74 24 14", "push        dword ptr [esp+14h]")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(MENU_NAVIGATE)
    t_mov("ebx", GP_POINTER)
    t_lea("eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_near("je", "ch_update_back")
    t_lea("eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "tune_out")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    for item, label in ((CH_ITEM_RANDOM, "ch_update_random"), (CH_ITEM_DAILY, "ch_update_daily"),
                        (CH_ITEM_LIST, "ch_update_list"), (CH_ITEM_SAVE, "ch_update_save"),
                        (CH_ITEM_NEXT, "ch_update_go"), (CH_ITEM_BACK, "ch_update_back")):
        a.raw("83 F8 %02X" % item, "cmp         eax,%s" % _imm(item))
        a.jcc_near("je", label)
    a.jmp("tune_out")
    a.label("ch_update_random")
    t_store(CH_DAY, 0)
    t_call_import(IMP_TICKS)
    for k, shift in enumerate(CH_MIX_SHIFT):         # challenge_random_seed; ecx is free here
        a.raw("8B C8", "mov         ecx,eax")
        a.raw("C1 E9 %02X" % shift, "shr         ecx,%s" % _imm(shift))
        a.raw("33 C1", "xor         eax,ecx")
        if k < len(CH_MIX_MUL):
            a.raw("69 C0 " + _le(CH_MIX_MUL[k]), "imul        eax,eax,%s" % _imm(CH_MIX_MUL[k]))
    a.jmp_short("ch_update_draw")
    a.label("ch_update_daily")
    a.call("ch_today")
    t_mem("89", 0, CH_DAY, "mov         dword ptr %s,eax")
    a.raw("69 C0 " + _le(CH_DAILY_MUL), "imul        eax,eax,%s" % _imm(CH_DAILY_MUL))
    a.raw("35 " + _le(CH_DAILY_XOR), "xor         eax,%s" % _imm(CH_DAILY_XOR))
    a.label("ch_update_draw")
    a.call("ch_arm")
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_near("je", "tune_out")
    t_store(CH_VER, CH_DRAW_VERSION)                # Zufall and Täglich draw with the newest version
    a.call("ch_draw")
    a.call("chl_find")
    ch_page(PAGE_CH)
    a.jmp("tune_out")
    a.label("ch_update_list")                      # the list page, its newest entry drawn
    t_store(CHL_TOP, 0)
    t_store(CHL_SEL, 0)
    a.call("chl_load")
    ch_page(PAGE_CHL)
    a.jmp("tune_out")
    a.label("ch_update_save")
    a.call("ch_save")
    a.call("play_toggle")
    ch_page(PAGE_CH)
    a.jmp("tune_out")
    a.label("ch_update_go")
    t_active()
    a.jcc_near("je", "tune_out")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(START_RACE)
    a.jmp("tune_out")
    a.label("ch_update_back")
    a.call("ch_disarm")
    t_store(CH_FROM, 1)
    ch_page(PAGE_MODE)
    a.jmp("tune_out")

    # The race mode page's input (ecx = menu): "menu select" on "Herausforderung" opens the
    # challenge page; everything else goes to the game's handler.
    a.label("mode_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("83 BE 48 01 00 00 %02X" % MODE_ITEM_CH, "cmp         dword ptr [esi+00000148h],%s" % _imm(MODE_ITEM_CH))
    a.jcc_short("jne", "mode_update_game")
    t_lea("eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_short("jne", "mode_update_game")
    ch_page(PAGE_CH)
    a.jmp("tune_out")
    a.label("mode_update_game")
    a.raw("8B CE", "mov         ecx,esi")
    a.raw("5D", "pop         ebp")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.jmp(PAGE_UPDATE_MAIN)

    # The main menu's input (ecx = menu, [esp+4] = frame time): once the update check has found
    # a newer release, the page is built again (the button appears, the selection stays);
    # "menu select" on the button opens the releases page in the browser. All else goes to the
    # game's handler.
    a.label("main_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov("eax", MAIN_PROGRAM)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "main_update_game")
    a.raw("3B 70 04", "cmp         esi,dword ptr [eax+4]")
    a.jcc_near("jne", "main_update_game")
    t_mov("eax", UPD_STATE)
    a.raw("83 F8 %02X" % UPD_NEWER, "cmp         eax,%s" % _imm(UPD_NEWER))
    a.jcc_near("jne", "main_update_game")
    t_mov("eax", UPD_SHOWN)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jne", "main_update_button")
    a.raw("FF B6 48 01 00 00", "push        dword ptr [esi+00000148h]")
    ch_page(0)
    a.raw("8F 86 48 01 00 00", "pop         dword ptr [esi+00000148h]")
    a.jmp("tune_out")
    a.label("main_update_button")
    t_mov("eax", UPD_ITEM)
    a.raw("39 86 48 01 00 00", "cmp         dword ptr [esi+00000148h],eax")
    a.jcc_short("jne", "main_update_game")
    t_lea("eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_short("jne", "main_update_game")
    a.call("play_toggle")
    a.raw("6A 01", "push        1")                   # SW_SHOWNORMAL
    a.raw("6A 00", "push        0")
    a.raw("6A 00", "push        0")
    t_lea("eax", "upd_url")
    a.raw("50", "push        eax")
    t_lea("eax", "upd_open")
    a.raw("50", "push        eax")
    a.raw("6A 00", "push        0")
    t_call_import(IMP_SHELLEXECUTE)
    a.jmp("tune_out")
    a.label("main_update_game")
    a.raw("8B CE", "mov         ecx,esi")
    a.raw("5D", "pop         ebp")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.jmp(PAGE_UPDATE_MAIN)

    # Starts the update check once (ebp = tune_T): with the switch on, a thread asks GitHub
    # (upd_thread). Keeps ebx, esi, edi, ebp.
    a.label("upd_start")
    t_mov("eax", UPD_STATE)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("jne", "upd_start_done")
    upd_off_flag()
    a.jcc_short("jne", "upd_start_on")
    t_store(UPD_STATE, UPD_SWITCHED_OFF)
    a.raw("C3", "ret")
    a.label("upd_start_on")
    disp = tdisp("upd_enabled")
    a.raw("80 BD %s 00" % _le(disp), "cmp         byte ptr [ebp+%08Xh],0" % disp)
    a.jcc_short("jne", "upd_start_go")
    t_store(UPD_STATE, UPD_TEST_BUILD)
    a.raw("C3", "ret")
    a.label("upd_start_go")
    t_store(UPD_STATE, UPD_ASKING)
    t_lea("eax", "upd_kernel32")
    a.raw("50", "push        eax")
    t_call_import(IMP_LOADLIBRARY)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "upd_start_fail")
    t_lea("ecx", "upd_create_thread")
    a.raw("51", "push        ecx")
    a.raw("50", "push        eax")
    t_call_import(IMP_GETPROCADDRESS)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "upd_start_fail")
    t_lea("ecx", UPD_TID)
    a.raw("51", "push        ecx")                    # the thread id
    a.raw("6A 00", "push        0")                   # runs at once
    a.raw("6A 00", "push        0")
    t_lea("ecx", "upd_thread")
    a.raw("51", "push        ecx")
    a.raw("6A 00", "push        0")                   # the default stack
    a.raw("6A 00", "push        0")
    a.raw("FF D0", "call        eax")                 # CreateThread
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "upd_start_fail")
    a.raw("50", "push        eax")
    t_call_import(IMP_CLOSEHANDLE)
    a.raw("C3", "ret")
    a.label("upd_start_fail")
    t_store(UPD_STATE, UPD_FAILED)
    a.label("upd_start_done")
    a.raw("C3", "ret")

    # The thread (stdcall, one argument): GET https://api.github.com<UPD_PATH> into UPD_BUF,
    # then upd_parse sets UPD_STATE. Only this thread writes UPD_TAG and, after it, UPD_STATE.
    def inet_close(reg_hex, reg):
        a.raw(reg_hex, "push        %s" % reg)
        t_call_import(IMP_INTERNETCLOSE)

    a.label("upd_thread")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    a.raw("83 EC 08", "sub         esp,8")              # [esp] bytes so far, [esp+4] bytes of one read
    a.raw("C7 04 24 00 00 00 00", "mov         dword ptr [esp],0")
    a.raw("6A 00", "push        0")
    a.raw("6A 00", "push        0")
    a.raw("6A 00", "push        0")
    a.raw("6A 00", "push        0")                   # INTERNET_OPEN_TYPE_PRECONFIG
    t_lea("eax", "upd_agent")
    a.raw("50", "push        eax")
    t_call_import(IMP_INTERNETOPEN)
    a.raw("8B D8", "mov         ebx,eax")
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_near("je", "upd_thread_end")
    a.raw("6A 00", "push        0")
    a.raw("6A 00", "push        0")
    a.raw("6A 03", "push        3")                   # INTERNET_SERVICE_HTTP
    a.raw("6A 00", "push        0")
    a.raw("6A 00", "push        0")
    a.raw("68 BB 01 00 00", "push        1BBh")         # port 443
    t_lea("eax", "upd_host")
    a.raw("50", "push        eax")
    a.raw("53", "push        ebx")
    t_call_import(IMP_INTERNETCONNECT)
    a.raw("8B F0", "mov         esi,eax")
    a.raw("85 F6", "test        esi,esi")
    a.jcc_near("je", "upd_thread_close1")
    a.raw("6A 00", "push        0")
    a.raw("68 " + _le(UPD_FLAGS), "push        %s" % _imm(UPD_FLAGS))
    a.raw("6A 00", "push        0")
    a.raw("6A 00", "push        0")
    a.raw("6A 00", "push        0")
    t_lea("eax", "upd_path")
    a.raw("50", "push        eax")
    t_lea("eax", "upd_get")
    a.raw("50", "push        eax")
    a.raw("56", "push        esi")
    t_call_import(IMP_HTTPOPENREQUEST)
    a.raw("8B F8", "mov         edi,eax")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_near("je", "upd_thread_close2")
    a.raw("6A 00", "push        0")
    a.raw("6A 00", "push        0")
    a.raw("6A 00", "push        0")
    a.raw("6A 00", "push        0")
    a.raw("57", "push        edi")
    t_call_import(IMP_HTTPSENDREQUEST)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "upd_thread_close3")
    a.label("upd_thread_read")
    a.raw("B8 " + _le(UPD_BUF_SIZE - 1), "mov         eax,%s" % _imm(UPD_BUF_SIZE - 1))
    a.raw("2B 04 24", "sub         eax,dword ptr [esp]")
    a.jcc_short("jbe", "upd_thread_got")
    a.raw("8D 4C 24 04", "lea         ecx,[esp+4]")
    a.raw("51", "push        ecx")
    a.raw("50", "push        eax")
    t_lea("eax", UPD_BUF)
    a.raw("03 44 24 08", "add         eax,dword ptr [esp+8]")
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")
    t_call_import(IMP_INTERNETREADFILE)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "upd_thread_got")
    a.raw("8B 44 24 04", "mov         eax,dword ptr [esp+4]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "upd_thread_got")
    a.raw("01 04 24", "add         dword ptr [esp],eax")
    a.jmp_short("upd_thread_read")
    a.label("upd_thread_got")
    t_lea("ecx", UPD_BUF)
    a.raw("03 0C 24", "add         ecx,dword ptr [esp]")
    a.raw("C6 01 00", "mov         byte ptr [ecx],0")
    a.call("upd_parse")
    a.label("upd_thread_close3")
    inet_close("57", "edi")
    a.label("upd_thread_close2")
    inet_close("56", "esi")
    a.label("upd_thread_close1")
    inet_close("53", "ebx")
    a.label("upd_thread_end")
    t_mov("eax", UPD_STATE)
    a.raw("83 F8 %02X" % UPD_ASKING, "cmp         eax,%s" % _imm(UPD_ASKING))
    a.jcc_short("jne", "upd_thread_done")
    t_store(UPD_STATE, UPD_FAILED)
    a.label("upd_thread_done")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("5D", "pop         ebp")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("C2 04 00", "ret         4")

    # Finds "tag_name":"v<major>.<minor> in UPD_BUF, copies the tag to UPD_TAG and sets
    # UPD_STATE to UPD_NEWER or UPD_CURRENT (against the patch's own release); leaves it alone
    # when there is no tag. ebp = tune_T. Keeps ebx, ebp.
    my_major, my_minor = (int(x) for x in re.match(r"(\d+)\.(\d+)", version or PATCH_VERSION).groups())
    a.label("upd_parse")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    t_lea("esi", UPD_BUF)
    a.label("upd_parse_scan")
    a.raw("80 3E 00", "cmp         byte ptr [esi],0")
    a.jcc_short("je", "upd_parse_done")
    a.raw("56", "push        esi")
    t_lea("edi", "upd_pattern")
    a.raw("B9 " + _le(len(UPD_PATTERN)), "mov         ecx,%s" % _imm(len(UPD_PATTERN)))
    a.raw("F3 A6", "repe cmps   byte ptr [esi],byte ptr es:[edi]")
    a.raw("5E", "pop         esi")
    a.jcc_short("je", "upd_parse_found")
    a.raw("46", "inc         esi")
    a.jmp_short("upd_parse_scan")
    a.label("upd_parse_found")
    a.raw("83 C6 %02X" % len(UPD_PATTERN), "add         esi,%s" % _imm(len(UPD_PATTERN)))
    a.raw("56", "push        esi")
    t_lea("edi", UPD_TAG)
    a.raw("B9 0F 00 00 00", "mov         ecx,0Fh")
    a.label("upd_parse_copy")
    a.raw("8A 06", "mov         al,byte ptr [esi]")
    a.raw("3C 2E", "cmp         al,2Eh")
    a.jcc_short("je", "upd_parse_char")
    a.raw("3C 30", "cmp         al,30h")
    a.jcc_short("jb", "upd_parse_copied")
    a.raw("3C 39", "cmp         al,39h")
    a.jcc_short("ja", "upd_parse_copied")
    a.label("upd_parse_char")
    a.raw("88 07", "mov         byte ptr [edi],al")
    a.raw("46", "inc         esi")
    a.raw("47", "inc         edi")
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "upd_parse_copy")
    a.label("upd_parse_copied")
    a.raw("C6 07 00", "mov         byte ptr [edi],0")
    a.raw("5E", "pop         esi")
    a.call("upd_number")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("80 3E 2E", "cmp         byte ptr [esi],2Eh")
    a.jcc_short("jne", "upd_parse_done")
    a.raw("46", "inc         esi")
    a.call("upd_number")
    a.raw("BF " + _le(UPD_NEWER), "mov         edi,%s" % _imm(UPD_NEWER))
    a.raw("81 FA " + _le(my_major), "cmp         edx,%s" % _imm(my_major))
    a.jcc_short("ja", "upd_parse_store")
    a.jcc_short("jb", "upd_parse_current")
    a.raw("3D " + _le(my_minor), "cmp         eax,%s" % _imm(my_minor))
    a.jcc_short("ja", "upd_parse_store")
    a.label("upd_parse_current")
    a.raw("BF " + _le(UPD_CURRENT), "mov         edi,%s" % _imm(UPD_CURRENT))
    a.label("upd_parse_store")
    t_mem("89", 7, UPD_STATE, "mov         dword ptr %s,edi")
    a.label("upd_parse_done")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("C3", "ret")

    # eax = the decimal number at esi; esi behind it. Clobbers ecx.
    a.label("upd_number")
    a.raw("33 C0", "xor         eax,eax")
    a.label("upd_number_digit")
    a.raw("0F B6 0E", "movzx       ecx,byte ptr [esi]")
    a.raw("83 E9 30", "sub         ecx,30h")
    a.raw("83 F9 09", "cmp         ecx,9")
    a.jcc_short("ja", "upd_number_done")
    a.raw("6B C0 0A", "imul        eax,eax,0Ah")
    a.raw("03 C1", "add         eax,ecx")
    a.raw("46", "inc         esi")
    a.jmp_short("upd_number_digit")
    a.label("upd_number_done")
    a.raw("C3", "ret")

    # Which row does an item of the current page show? eax = item, esi = menu.
    # Returns eax = the row (0 "Vorlage", 1..9 the values) or -1. Clobbers ecx, edx.
    a.label("tune_item_row")
    a.raw("8B 8E 40 01 00 00", "mov         ecx,dword ptr [esi+00000140h]")
    a.raw("83 F9 %02X" % PAGE_TUNING, "cmp         ecx,%s" % _imm(PAGE_TUNING))
    a.jcc_short("je", "tune_item_row_tuning")
    a.call("sub_rows")
    a.raw("03 C1", "add         eax,ecx")
    a.raw("3B C1", "cmp         eax,ecx")
    a.jcc_short("jl", "tune_item_row_none")       # no item selected (-1)
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_short("jge", "tune_item_row_none")
    a.raw("C3", "ret")
    a.label("tune_item_row_tuning")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "tune_item_row_done")
    a.label("tune_item_row_none")
    a.raw("83 C8 FF", "or          eax,0FFFFFFFFh")
    a.label("tune_item_row_done")
    a.raw("C3", "ret")

    # The item shows its text again (after a value changed), on any of the pages.
    # eax = item, esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("tune_settext")
    a.raw("57", "push        edi")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("81 EC " + _le(OWN_VALUES_BUF), "sub         esp,%s" % _imm(OWN_VALUES_BUF))
    a.raw("8B D4", "mov         edx,esp")
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_OWN, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_OWN))
    a.jcc_short("jne", "tune_settext_tuning")
    a.call("own_text")
    a.jmp_short("tune_settext_set")
    a.label("tune_settext_tuning")
    a.call("tune_item_row")
    a.raw("50", "push        eax")
    a.raw("8D 54 24 04", "lea         edx,[esp+4]")
    a.call("tune_text")
    a.raw("58", "pop         eax")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jle", "tune_settext_set")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_cut_value")
    a.label("tune_settext_set")
    a.raw("8B C7", "mov         eax,edi")
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("81 C4 " + _le(OWN_VALUES_BUF), "add         esp,%s" % _imm(OWN_VALUES_BUF))
    a.raw("5F", "pop         edi")
    a.raw("C3", "ret")

    # Every arrow item of the current page shows its text again (they are the first items).
    # esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("tune_refresh")
    a.raw("57", "push        edi")
    a.raw("33 FF", "xor         edi,edi")
    a.label("tune_refresh_next")
    a.raw("8B C7", "mov         eax,edi")
    a.call("tune_item_row")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jl", "tune_refresh_done")
    a.raw("8B C7", "mov         eax,edi")
    a.call("tune_settext")
    a.raw("47", "inc         edi")
    a.jmp_short("tune_refresh_next")
    a.label("tune_refresh_done")
    a.raw("B8 " + _le(TUNE_LIMIT_ITEM["tuning"]), "mov         eax,%s" % _imm(TUNE_LIMIT_ITEM["tuning"]))   # the "Am Limit" label
    a.raw("8B 8E 40 01 00 00", "mov         ecx,dword ptr [esi+00000140h]")
    for name, page in (("kart", PAGE_KART), ("opp", PAGE_OPP)):
        a.raw("83 F9 %02X" % page, "cmp         ecx,%s" % _imm(page))
        a.jcc_short("jne", "tune_refresh_not_" + name)
        a.raw("B8 " + _le(TUNE_LIMIT_ITEM[name]), "mov         eax,%s" % _imm(TUNE_LIMIT_ITEM[name]))
        a.label("tune_refresh_not_" + name)
    a.label("tune_refresh_limit")
    a.raw("50", "push        eax")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    a.raw("8B D4", "mov         edx,esp")
    a.raw("8B 86 40 01 00 00", "mov         eax,dword ptr [esi+00000140h]")
    a.call("tune_limit_text")
    a.raw("8B 84 24 00 01 00 00", "mov         eax,dword ptr [esp+00000100h]")
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_KART, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_KART))
    a.jcc_short("jne", "tune_refresh_end")
    a.raw("8B D4", "mov         edx,esp")         # the edit page: its title ("(geändert)")
    a.call("edit_title_text")
    a.raw("B8 " + _le(EDIT_ITEM_TITLE), "mov         eax,%s" % _imm(EDIT_ITEM_TITLE))
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.label("tune_refresh_end")
    a.raw("81 C4 04 01 00 00", "add         esp,104h")
    a.raw("5F", "pop         edi")
    a.raw("C3", "ret")

    # The explanation on a detail page follows the selected item: the text of its row, or
    # nothing while "Zurück" (or no item) is selected. esi = menu, ebx = GameParameters,
    # ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("tune_info")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("3B 83 " + _le(INFO_SHOWN), "cmp         eax,dword ptr [ebx+%08Xh]" % INFO_SHOWN)
    a.jcc_short("je", "tune_info_done")
    a.raw("89 83 " + _le(INFO_SHOWN), "mov         dword ptr [ebx+%08Xh],eax" % INFO_SHOWN)
    a.call("tune_names")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.call("tune_item_row")
    a.raw("B9 " + _le(TXT_TUNING_HIDDEN), "mov         ecx,%s" % _imm(TXT_TUNING_HIDDEN))
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jle", "tune_info_set")
    disp = tdisp("tune_info_texts") - 2 & 0xFFFFFFFF
    a.raw("0F B7 8C 45 " + _le(disp), "movzx       ecx,word ptr [ebp+eax*2+%08Xh]" % disp)
    a.label("tune_info_set")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    get_text("51", "push        ecx")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("B8 " + _le(TUNE_LIMIT_ITEM["kart"] + 1), "mov         eax,%s" % _imm(TUNE_LIMIT_ITEM["kart"] + 1))
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_KART, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_KART))
    a.jcc_short("je", "tune_info_item")
    a.raw("B8 " + _le(TUNE_LIMIT_ITEM["opp"] + 1), "mov         eax,%s" % _imm(TUNE_LIMIT_ITEM["opp"] + 1))
    a.label("tune_info_item")
    a.call("item_setstr")
    a.raw("8B CC", "mov         ecx,esp")
    a.call(STR_DTOR)
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.label("tune_info_done")
    a.raw("C3", "ret")

    # The name labels of a detail page (behind its explanation), the selected row's in orange.
    # esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("tune_names")
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    a.raw("8B 8E 40 01 00 00", "mov         ecx,dword ptr [esi+00000140h]")
    for n, (name, page) in enumerate((("kart", PAGE_KART), ("opp", PAGE_OPP))):
        a.raw("BB " + _le(TUNE_LIMIT_ITEM[name] + 2), "mov         ebx,%s" % _imm(TUNE_LIMIT_ITEM[name] + 2))
        a.raw("83 F9 %02X" % page, "cmp         ecx,%s" % _imm(page))
        a.jcc_short("je" if n < 1 else "jne", "tune_names_go" if n < 1 else "tune_names_done")
    a.label("tune_names_go")
    a.raw("33 FF", "xor         edi,edi")
    a.label("tune_names_next")
    a.raw("8B C7", "mov         eax,edi")
    a.call("tune_item_row")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jle", "tune_names_done")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_text")
    a.raw("8B C4", "mov         eax,esp")
    a.label("tune_names_cut")
    a.raw("80 38 00", "cmp         byte ptr [eax],0")
    a.jcc_short("je", "tune_names_cut_done")
    a.raw("80 38 3A", "cmp         byte ptr [eax],3Ah")
    a.jcc_short("je", "tune_names_cut_done")
    a.raw("40", "inc         eax")
    a.jmp_short("tune_names_cut")
    a.label("tune_names_cut_done")
    a.raw("C6 00 00", "mov         byte ptr [eax],0")
    a.raw("8B C4", "mov         eax,esp")
    a.raw("50", "push        eax")
    a.raw("B8 " + _le(TXT_TUNE_NAME), "mov         eax,%s" % _imm(TXT_TUNE_NAME))
    a.raw("3B BE 48 01 00 00", "cmp         edi,dword ptr [esi+00000148h]")
    a.jcc_short("jne", "tune_names_fmt")
    a.raw("40", "inc         eax")
    a.label("tune_names_fmt")
    a.raw("50", "push        eax")
    a.raw("8D 84 24 88 00 00 00", "lea         eax,[esp+00000088h]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("8D 04 3B", "lea         eax,[ebx+edi]")
    a.raw("8D 94 24 80 00 00 00", "lea         edx,[esp+00000080h]")
    a.call("item_setstr")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.raw("47", "inc         edi")
    a.jmp_short("tune_names_next")
    a.label("tune_names_done")
    a.raw("5F", "pop         edi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # The settings page: when the selection moved, its name labels again (the selected one orange).
    a.label("opt_update")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_short("je", "opt_update_done")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("3B 83 " + _le(INFO_SHOWN), "cmp         eax,dword ptr [ebx+%08Xh]" % INFO_SHOWN)
    a.jcc_short("je", "opt_update_done")
    a.raw("89 83 " + _le(INFO_SHOWN), "mov         dword ptr [ebx+%08Xh],eax" % INFO_SHOWN)
    a.call("opt_names")
    a.label("opt_update_done")
    a.raw("61", "popad")
    a.jmp(PAGE_UPDATE_MAIN)

    # The names of the settings page (labels 12..19). esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    a.label("opt_names")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    for k, item in enumerate(OPTIONS_NAMED):
        a.raw("B8 " + _le(TXT_OPT_NAMES + k), "mov         eax,%s" % _imm(TXT_OPT_NAMES + k))
        a.raw("83 BE 48 01 00 00 %02X" % item, "cmp         dword ptr [esi+00000148h],%s" % _imm(item))
        a.jcc_short("jne", "opt_names_%d" % k)
        a.raw("83 C0 08", "add         eax,8")
        a.label("opt_names_%d" % k)
        a.raw("50", "push        eax")
        a.raw("8D 44 24 04", "lea         eax,[esp+4]")
        a.raw("50", "push        eax")
        a.call("tune_printf")
        a.raw("83 C4 08", "add         esp,8")
        a.raw("B8 " + _le(OPTIONS_ITEM_NAMES + k), "mov         eax,%s" % _imm(OPTIONS_ITEM_NAMES + k))
        a.raw("8B D4", "mov         edx,esp")
        a.call("item_setstr")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.raw("C3", "ret")

    # Left / right on an arrow row. eax = row (0..9), edx = +1 or -1, esi = menu, ebp = tune_T.
    a.label("tune_change")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("jne", "tune_step")
    # Row 0, "Vorlage": the next or previous preset (built-in ones, then the filled own
    # slots), counted from the one the values equal (see tune_match), or else from the one
    # copied last.
    # Its values go into the rows.
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    t_mov("ebx", GP_POINTER)
    a.raw("52", "push        edx")
    a.call("tune_match")
    a.raw("5A", "pop         edx")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jge", "tune_preset_next")
    a.raw("8B 83 " + _le(TUNE_LAST), "mov         eax,dword ptr [ebx+%08Xh]" % TUNE_LAST)
    a.raw("83 F8 %02X" % PRESETS_ALL, "cmp         eax,%s" % _imm(PRESETS_ALL))
    a.jcc_short("jb", "tune_preset_next")
    a.raw("B8 " + _le(TUNE_PRESET_DEFAULT), "mov         eax,%s" % _imm(TUNE_PRESET_DEFAULT))
    a.label("tune_preset_next")
    a.raw("03 C2", "add         eax,edx")
    a.jcc_short("jge", "tune_preset_low_ok")
    a.raw("83 C0 %02X" % PRESETS_ALL, "add         eax,%s" % _imm(PRESETS_ALL))   # before the first: the last
    a.label("tune_preset_low_ok")
    a.raw("83 F8 %02X" % PRESETS_ALL, "cmp         eax,%s" % _imm(PRESETS_ALL))
    a.jcc_short("jb", "tune_preset_high_ok")
    a.raw("33 C0", "xor         eax,eax")                                   # behind the last: the first
    a.label("tune_preset_high_ok")
    a.call("tune_preset_ptr")
    a.jcc_short("je", "tune_preset_next")                                  # an empty slot: one further
    a.raw("89 83 " + _le(TUNE_LAST), "mov         dword ptr [ebx+%08Xh],eax" % TUNE_LAST)
    a.call("preset_load")
    a.jmp_short("tune_step_refresh")

    # One step up or down for a value, then its row shows the new value.
    # eax = row (1..8), edx = +1 or -1, esi = menu, ebp = tune_T.
    a.label("tune_step")
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    a.raw("8B F8", "mov         edi,eax")
    t_mov("ebx", GP_POINTER)
    disp = tdisp("tune_rows") - 8 & 0xFFFFFFFF
    a.raw("8D 8C FD " + _le(disp), "lea         ecx,[ebp+edi*8+%08Xh]" % disp)
    a.raw("0F B7 41 04", "movzx       eax,word ptr [ecx+4]")         # step
    a.raw("0F AF C2", "imul        eax,edx")
    a.raw("03 84 BB " + _le(TUNE_VALUES - 4), "add         eax,dword ptr [ebx+edi*4+%08Xh]" % (TUNE_VALUES - 4))
    a.raw("0F BF 11", "movsx       edx,word ptr [ecx]")              # minimum (may be negative)
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_short("jge", "tune_step_min_ok")
    a.raw("8B C2", "mov         eax,edx")
    a.label("tune_step_min_ok")
    a.raw("0F B7 51 02", "movzx       edx,word ptr [ecx+2]")         # maximum
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_short("jle", "tune_step_max_ok")
    a.raw("8B C2", "mov         eax,edx")
    a.label("tune_step_max_ok")
    a.raw("89 84 BB " + _le(TUNE_VALUES - 4), "mov         dword ptr [ebx+edi*4+%08Xh],eax" % (TUNE_VALUES - 4))
    a.label("tune_step_refresh")
    a.call("tune_refresh")
    a.label("tune_step_done")
    a.call("play_toggle")
    a.raw("5F", "pop         edi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # In place of the call that handles the input of the main menu pages
    # (ecx = menu, [esp+4] = frame time): the tuning page and the page of own presets.
    def open_page(page):
        a.raw("6A %02X" % page, "push        %s" % _imm(page))
        a.raw("8B CE", "mov         ecx,esi")
        a.call(PAGE_SET)

    def select_item(item):
        a.raw("C7 86 48 01 00 00 %s" % _le(item), "mov         dword ptr [esi+00000148h],%s" % _imm(item))

    # In place of the call of Menu::UpdateMainPages (ecx = menu, [esp+4] = frame time): left / right
    # on a button (item type 1) of any page but the name page is read first (nav_pre; the game's
    # and the patch's handlers ignore it there); after the page's input the selection moves like
    # up / down would move it (nav_move), unless the page or the item changed meanwhile or the
    # page took the move itself (the lists of achievements and saved challenges).
    a.label("nav_first")                                  # in place of the call of the settings page's input
    a.raw("51", "push        ecx")                     # (0x4149B2), the first page input of Menu::Update
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")       # the frame time
    a.call("rep_update")
    a.call("nav_pre")
    a.raw("59", "pop         ecx")
    a.jmp(OPTIONS_UPDATE)
    a.label("nav_wrap")
    a.raw("FF 74 24 04", "push        dword ptr [esp+4]")
    a.call("page_update")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_mov("eax", CLK_PEND)                                # "menu select" on a button: its click, unless
    a.raw("85 C0", "test        eax,eax")                 # the page's input played a menu sound itself
    a.jcc_short("je", "nav_wrap_nav")
    t_store(CLK_PEND, 0)
    t_mov("eax", CLK_N)
    t_mem("3B", 0, CLK_BASE, "cmp         eax,dword ptr %s")
    a.jcc_short("jne", "nav_wrap_nav")
    t_mem("FF", 0, CLK_OWN, "inc         dword ptr %s")
    a.raw("6A 01", "push        1")
    t_lea("eax", STR_MENU_CLICK)
    a.raw("50", "push        eax")
    a.call(SOUNDMGR_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(FIND_SOUND)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "nav_wrap_nav")
    a.raw("8B 10", "mov         edx,dword ptr [eax]")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("FF 52 28", "call        dword ptr [edx+28h]")
    a.label("nav_wrap_nav")
    t_mem("8B", 0, NAV_PEND, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "nav_wrap_done")
    t_mov("esi", NAV_MENU)
    a.raw("8B 8E 40 01 00 00", "mov         ecx,dword ptr [esi+00000140h]")
    t_mem("3B", 1, NAV_PAGE, "cmp         ecx,dword ptr %s")
    a.jcc_short("jne", "nav_wrap_done")
    a.raw("8B 8E 48 01 00 00", "mov         ecx,dword ptr [esi+00000148h]")
    t_mem("3B", 1, NAV_ITEM, "cmp         ecx,dword ptr %s")
    a.jcc_short("jne", "nav_wrap_done")
    a.call("nav_move")
    a.label("nav_wrap_done")
    t_store(NAV_PEND, 0)
    t_store(REP_FIRE, 0)                                  # no repeat outside the menu's frame
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The held arrow keys ([esp+4] = the frame time): REP_FIRE gets the bit of each key that repeats
    # in this frame. Keeps all registers.
    a.label("rep_update")
    a.raw("60", "pushad")
    a.call("tune_base")
    t_store(REP_FIRE, 0)
    a.raw("33 F6", "xor         esi,esi")                 # the keyboard device
    t_mov("eax", REP_INJ)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("js", "rep_update_kb")                    # tests: read the keyboard even without the focus
    t_call_import(IMP_ACTIVEWINDOW)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "rep_update_keys")
    a.label("rep_update_kb")
    a.call(KB_INSTANCE)                                   # the keyboard's key maps (as the keyboard device's Read takes them)
    a.raw("8B F0", "mov         esi,eax")
    a.label("rep_update_keys")
    t_mov("ebx", REP_INJ)
    a.raw("85 F6", "test        esi,esi")
    a.jcc_short("je", "rep_update_held")
    for k, (vk, _) in enumerate(REP_KEYS):
        a.raw("6A %02X" % vk, "push        %s" % _imm(vk))
        a.raw("8B CE", "mov         ecx,esi")
        a.call(KB_HELD)
        a.raw("84 C0", "test        al,al")
        a.jcc_short("je", "rep_update_up%d" % k)
        a.raw("83 CB %02X" % (1 << k), "or          ebx,%s" % _imm(1 << k))
        a.label("rep_update_up%d" % k)
    a.label("rep_update_held")
    for k in range(len(REP_KEYS)):
        a.raw("F6 C3 %02X" % (1 << k), "test        bl,%s" % _imm(1 << k))
        a.jcc_short("jne", "rep_update_on%d" % k)
        t_store(REP_T + 4 * k, 0)
        a.jmp_short("rep_update_next%d" % k)
        a.label("rep_update_on%d" % k)
        t_mem("D9", 0, REP_T + 4 * k, "fld         dword ptr %s")
        a.raw("D8 44 24 24", "fadd        dword ptr [esp+24h]")
        t_mem("D9", 2, REP_T + 4 * k, "fst         dword ptr %s")
        t_mem("D8", 3, "rep_delay", "fcomp       dword ptr %s")
        fpu_flags(0x01)
        a.jcc_short("jne", "rep_update_next%d" % k)       # held shorter than REP_DELAY
        t_mem("D9", 0, REP_T + 4 * k, "fld         dword ptr %s")
        t_mem("D8", 4, "rep_rate", "fsub        dword ptr %s")
        t_mem("D9", 3, REP_T + 4 * k, "fstp        dword ptr %s")
        disp = tdisp(REP_FIRE)
        a.raw("83 8D %s %02X" % (_le(disp), 1 << k), "or          dword ptr [ebp+%08Xh],%s" % (disp, _imm(1 << k)))
        t_mem("FF", 0, REP_COUNT, "inc         dword ptr %s")
        a.label("rep_update_next%d" % k)
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The keyboard update of the frame loop (ecx = the keyboard, [esp+4] = the frame time): during
    # the first INPUT_SYNC_FRAMES frames its presses (the set at +1Ch) are dropped again, as the
    # update itself clears them at its start (0x45FF37..0x45FF5B); keys held from the loading then
    # stand in the map of the last frame (+4) and never count as pressed.
    a.label("kb_sync")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(KB_UPDATE)
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.call("tune_base")
    disp = tdisp(INPUT_SYNC)
    a.raw("83 BD %s %02X" % (_le(disp), INPUT_SYNC_FRAMES),
          "cmp         dword ptr [ebp+%08Xh],%s" % (disp, _imm(INPUT_SYNC_FRAMES)))
    a.jcc_short("jae", "kb_sync_done")
    a.raw("8B F9", "mov         edi,ecx")
    a.raw("8B 47 20", "mov         eax,dword ptr [edi+20h]")
    a.raw("8B 48 04", "mov         ecx,dword ptr [eax+4]")
    a.raw("8D 77 1C", "lea         esi,[edi+1Ch]")
    a.raw("51", "push        ecx")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(KB_SET_CLEAR)
    a.raw("8B 46 04", "mov         eax,dword ptr [esi+4]")
    a.raw("89 40 04", "mov         dword ptr [eax+4],eax")
    a.raw("8B 46 04", "mov         eax,dword ptr [esi+4]")
    a.raw("C7 46 08 00 00 00 00", "mov         dword ptr [esi+8],0")
    a.raw("89 00", "mov         dword ptr [eax],eax")
    a.raw("8B 46 04", "mov         eax,dword ptr [esi+4]")
    a.raw("89 40 08", "mov         dword ptr [eax+8],eax")
    a.label("kb_sync_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # The mouse update of the frame loop (ecx = the mouse, [esp+4]), after the keyboard's: during
    # the first INPUT_SYNC_FRAMES frames the buttons of the last frame (+2Ch) become this frame's
    # (+30h), so no button counts as pressed (0x4603B0: +30h and not +2Ch). Counts the frame.
    a.label("mouse_sync")
    a.raw("51", "push        ecx")
    a.raw("FF 74 24 08", "push        dword ptr [esp+8]")
    a.call(MOUSE_UPDATE)
    a.raw("59", "pop         ecx")
    a.raw("60", "pushad")
    a.call("tune_base")
    disp = tdisp(INPUT_SYNC)
    a.raw("83 BD %s %02X" % (_le(disp), INPUT_SYNC_FRAMES),
          "cmp         dword ptr [ebp+%08Xh],%s" % (disp, _imm(INPUT_SYNC_FRAMES)))
    a.jcc_short("jae", "mouse_sync_done")
    a.raw("8B 51 30", "mov         edx,dword ptr [ecx+30h]")
    a.raw("89 51 2C", "mov         dword ptr [ecx+2Ch],edx")
    t_mem("FF", 0, INPUT_SYNC, "inc         dword ptr %s")
    a.label("mouse_sync_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # InputController::Read (0x45C890; ecx = the controller, [esp+4] = the action): a menu arrow
    # key that repeats in this frame (REP_FIRE) reads as pressed, the rest as the game reads it.
    a.label("read_hook")
    a.raw("55", "push        ebp")
    a.call("tune_base")
    t_mov("edx", REP_FIRE)
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "read_hook_game")
    a.raw("8B 44 24 08", "mov         eax,dword ptr [esp+8]")
    a.raw("51", "push        ecx")
    for k, (_, name) in enumerate(REP_KEYS):
        t_lea("ecx", name)
        a.raw("3B C1", "cmp         eax,ecx")
        a.jcc_short("jne", "read_hook_not%d" % k)
        a.raw("F6 C2 %02X" % (1 << k), "test        dl,%s" % _imm(1 << k))
        a.jcc_short("jne", "read_hook_fire")
        a.label("read_hook_not%d" % k)
    a.raw("59", "pop         ecx")
    a.label("read_hook_game")
    a.raw("5D", "pop         ebp")
    for h, t in (("51", "push        ecx"), ("53", "push        ebx"), ("55", "push        ebp"),
                 ("56", "push        esi"), ("57", "push        edi")):
        a.raw(h, t)                                       # displaced
    a.jmp(INPUT_READ_BODY)
    a.label("read_hook_fire")
    a.raw("59", "pop         ecx")
    a.raw("5D", "pop         ebp")
    a.raw("D9 E8", "fld1")
    a.raw("C2 04 00", "ret         4")

    # In SoundManager::Find (name at [esp+50h] after its push ebp): counts the finds of the menu's
    # click and toggle sounds in CLK_N. eax is free there.
    a.label("snd_hook")
    a.raw("55", "push        ebp")                                # displaced
    a.call("tune_base")
    a.raw("8B 44 24 50", "mov         eax,dword ptr [esp+50h]")
    t_lea("edx", STR_MENU_CLICK)                                  # edx is free too (thiscall)
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_short("je", "snd_hook_menu")
    t_lea("edx", STR_MENU_TOGGLE)
    a.raw("3B C2", "cmp         eax,edx")
    a.jcc_short("jne", "snd_hook_go")
    a.label("snd_hook_menu")
    t_mem("FF", 0, CLK_N, "inc         dword ptr %s")
    a.label("snd_hook_go")
    a.raw("8B E8", "mov         ebp,eax")                            # displaced: mov ebp,[esp+50h]
    a.jmp(SND_BACK)

    # NAV_PEND = -1 for "menu left", +1 for "menu right" while a button is selected, else 0.
    # ecx = menu. Keeps all registers.
    a.label("nav_pre")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_store(NAV_PEND, 0)
    t_store(CLK_PEND, 0)
    t_mem("89", 6, NAV_MENU, "mov         dword ptr %s,esi")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("jl", "nav_pre_done")
    a.raw("8B 96 34 01 00 00", "mov         edx,dword ptr [esi+00000134h]")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_near("je", "nav_pre_done")
    a.raw("6B C8 %02X" % MENU_ITEM_SIZE, "imul        ecx,eax,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("83 3C 11 01", "cmp         dword ptr [ecx+edx],1")
    a.jcc_near("jne", "nav_pre_done")                    # no button: arrows (left / right change a value) or none
    a.raw("8B 8E 40 01 00 00", "mov         ecx,dword ptr [esi+00000140h]")
    for page in NAV_NOT_PAGES:
        a.raw("83 F9 %02X" % page, "cmp         ecx,%s" % _imm(page))
        a.jcc_near("je", "nav_pre_done")
    t_mem("89", 1, NAV_PAGE, "mov         dword ptr %s,ecx")
    t_mem("89", 0, NAV_ITEM, "mov         dword ptr %s,eax")
    for page in CLK_NOT_PAGES:
        if page not in NAV_NOT_PAGES:
            a.raw("83 F9 %02X" % page, "cmp         ecx,%s" % _imm(page))
            a.jcc_short("je", "nav_pre_lr")
    # "menu select" read straight (not through tune_pressed, which a test build serves from its
    # one-shot keys: this look must not take the key from the page's input)
    t_lea("eax", STR_MENU_SELECT)
    a.raw("50", "push        eax")
    a.call(INPUT_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(INPUT_READ)
    a.raw("D9 EE", "fldz")
    a.raw("DA E9", "fucompp")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 40", "test        ah,40h")
    a.jcc_short("jne", "nav_pre_lr")                      # zero: not pressed
    t_mov("eax", CLK_N)
    t_mem("89", 0, CLK_BASE, "mov         dword ptr %s,eax")
    t_store(CLK_PEND, 1)
    a.label("nav_pre_lr")
    t_lea("eax", STR_MENU_LEFT)
    a.call("tune_pressed")
    a.raw("B9 FF FF FF FF", "mov         ecx,0FFFFFFFFh")
    a.jcc_short("je", "nav_pre_set")
    t_lea("eax", STR_MENU_RIGHT)
    a.call("tune_pressed")
    a.raw("B9 01 00 00 00", "mov         ecx,1")
    a.jcc_short("jne", "nav_pre_done")
    a.label("nav_pre_set")
    t_mem("89", 1, NAV_PEND, "mov         dword ptr %s,ecx")
    a.label("nav_pre_done")
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # The selection of menu esi one item back (eax < 0) or on (eax > 0), as Menu::Navigate moves it:
    # labels (type 0) and lines (type 2) are skipped, the ends wrap; with its sound. ebp = tune_T.
    # Clobbers eax, ecx, edx.
    a.label("nav_move")
    a.raw("53", "push        ebx")
    a.raw("57", "push        edi")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("8B 86 38 01 00 00", "mov         eax,dword ptr [esi+00000138h]")
    a.raw("2B 86 34 01 00 00", "sub         eax,dword ptr [esi+00000134h]")
    a.raw("33 D2", "xor         edx,edx")
    a.raw("B9 %s" % _le(MENU_ITEM_SIZE), "mov         ecx,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("F7 F1", "div         eax,ecx")
    a.raw("8B D8", "mov         ebx,eax")                 # the number of items
    a.raw("85 DB", "test        ebx,ebx")
    a.jcc_short("je", "nav_move_done")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("8B CB", "mov         ecx,ebx")                 # at most once round
    a.label("nav_move_next")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_short("jl", "nav_move_back")
    a.raw("40", "inc         eax")
    a.raw("3B C3", "cmp         eax,ebx")
    a.jcc_short("jl", "nav_move_type")
    a.raw("33 C0", "xor         eax,eax")
    a.jmp_short("nav_move_type")
    a.label("nav_move_back")
    a.raw("48", "dec         eax")
    a.jcc_short("jge", "nav_move_type")
    a.raw("8D 43 FF", "lea         eax,[ebx-1]")
    a.label("nav_move_type")
    a.raw("6B D0 %02X" % MENU_ITEM_SIZE, "imul        edx,eax,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("03 96 34 01 00 00", "add         edx,dword ptr [esi+00000134h]")
    a.raw("8B 12", "mov         edx,dword ptr [edx]")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "nav_move_skip")
    a.raw("83 FA 02", "cmp         edx,2")
    a.jcc_short("jne", "nav_move_set")
    a.label("nav_move_skip")
    a.raw("49", "dec         ecx")
    a.jcc_short("jne", "nav_move_next")
    a.jmp_short("nav_move_done")
    a.label("nav_move_set")
    a.raw("89 86 48 01 00 00", "mov         dword ptr [esi+00000148h],eax")
    a.raw("6A 01", "push        1")
    t_lea("eax", STR_MENU_PRESELECT)
    a.raw("50", "push        eax")
    a.call(SOUND_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(SOUND_START)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "nav_move_done")
    a.raw("8B 10", "mov         edx,dword ptr [eax]")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("FF 52 28", "call        dword ptr [edx+28h]")
    a.label("nav_move_done")
    a.raw("5F", "pop         edi")
    a.raw("5B", "pop         ebx")
    a.raw("C3", "ret")

    # The tuning page's input (ecx = menu, [esp+4] = frame time). Up, down, left and right go where
    # pick_nav says (the game's Navigate steps by item number and still serves the mouse); the
    # entry under the cursor shows its values; Enter on an entry loads it and moves on to "Weiter".
    a.label("pick_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.raw("33 FF", "xor         edi,edi")                  # bit 0 "menu down", bit 1 "menu up"
    t_lea("eax", STR_MENU_DOWN)
    a.call("tune_pressed")
    a.jcc_short("jne", "pick_update_nodown")
    a.raw("83 CF 01", "or          edi,1")
    a.label("pick_update_nodown")
    t_lea("eax", STR_MENU_UP)
    a.call("tune_pressed")
    a.jcc_short("jne", "pick_update_noup")
    a.raw("83 CF 02", "or          edi,2")
    a.label("pick_update_noup")
    a.raw("FF B6 48 01 00 00", "push        dword ptr [esi+00000148h]")   # the item before
    a.raw("FF 74 24 18", "push        dword ptr [esp+18h]")            # the frame time
    a.raw("8B CE", "mov         ecx,esi")
    a.call(MENU_NAVIGATE)
    a.raw("58", "pop         eax")
    t_mov("edx", NAV_PEND)                                # left / right (nav_pre): this page's own
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("je", "pick_update_keys")
    t_store(NAV_PEND, 0)
    a.raw("B9 03 00 00 00", "mov         ecx,3")
    a.raw("85 D2", "test        edx,edx")
    a.jcc_short("jg", "pick_update_way")
    a.raw("B9 02 00 00 00", "mov         ecx,2")
    a.jmp_short("pick_update_way")
    a.label("pick_update_keys")
    a.raw("B9 01 00 00 00", "mov         ecx,1")
    a.raw("F7 C7 01 00 00 00", "test        edi,1")
    a.jcc_short("jne", "pick_update_way")
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("F7 C7 02 00 00 00", "test        edi,2")
    a.jcc_short("je", "pick_update_moved")
    a.label("pick_update_way")                            # eax = the item before, ecx = the way
    a.raw("83 F8 %02X" % PICK_ITEM_BACK, "cmp         eax,%s" % _imm(PICK_ITEM_BACK))
    a.jcc_short("ja", "pick_update_moved")               # (none: -1)
    a.raw("51", "push        ecx")
    a.call("pick_target")
    a.raw("59", "pop         ecx")
    a.raw("89 86 48 01 00 00", "mov         dword ptr [esi+00000148h],eax")
    a.raw("83 F9 02", "cmp         ecx,2")
    a.jcc_short("jb", "pick_update_moved")               # (up and down: Navigate played the sound)
    a.call("pick_sound")
    a.label("pick_update_moved")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 F8 %02X" % PICK_N, "cmp         eax,%s" % _imm(PICK_N))
    a.jcc_short("jae", "pick_update_info")
    t_mem("89", 0, PICK_LAST, "mov         dword ptr %s,eax")
    a.label("pick_update_info")
    a.raw("3B 83 " + _le(INFO_SHOWN), "cmp         eax,dword ptr [ebx+%08Xh]" % INFO_SHOWN)
    a.jcc_short("je", "pick_update_input")
    a.raw("89 83 " + _le(INFO_SHOWN), "mov         dword ptr [ebx+%08Xh],eax" % INFO_SHOWN)
    a.call("pick_details")
    a.label("pick_update_input")
    t_lea("eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_near("je", "pick_update_back")
    t_lea("eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "tune_out")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 F8 %02X" % PICK_N, "cmp         eax,%s" % _imm(PICK_N))
    a.jcc_short("jb", "pick_update_load")
    for item, page in ((PICK_ITEM_EDIT, PAGE_KART), (PICK_ITEM_NEXT, PAGE_CHARACTER)):
        a.raw("83 F8 %02X" % item, "cmp         eax,%s" % _imm(item))
        a.jcc_short("jne", "pick_update_not%d" % item)
        open_page(page)
        a.jmp("tune_out")
        a.label("pick_update_not%d" % item)
    a.raw("83 F8 %02X" % PICK_ITEM_BACK, "cmp         eax,%s" % _imm(PICK_ITEM_BACK))
    a.jcc_near("jne", "tune_out")
    a.label("pick_update_back")
    open_page(PAGE_CLASS)
    a.jmp("tune_out")
    a.label("pick_update_load")                           # an entry: its values, then "Weiter"
    a.raw("0F B6 84 85 " + _le(pick_tab), "movzx       eax,byte ptr [ebp+eax*4+%08Xh]" % pick_tab)
    a.raw("3D " + _le(PICK_CHANGED), "cmp         eax,%s" % _imm(PICK_CHANGED))
    a.jcc_short("je", "pick_update_next")
    a.call("tune_preset_ptr")
    a.jcc_near("je", "tune_out")
    a.raw("89 83 " + _le(TUNE_LAST), "mov         dword ptr [ebx+%08Xh],eax" % TUNE_LAST)
    a.call("preset_load")
    a.call("play_toggle")
    open_page(PAGE_TUNING)
    a.label("pick_update_next")
    select_item(PICK_ITEM_NEXT)
    a.jmp("tune_out")

    # Where does way ecx (0 up, 1 down, 2 left, 3 right) lead from item eax of the tuning page?
    # pick_nav, past what is hidden: up and down go on in the column; left and right take the
    # nearest shown entry above in that column (only the own column hides entries, items 0..),
    # else the next column. esi = menu, ebp = tune_T. Returns eax. Clobbers edx.
    nav = tdisp("pick_nav")
    a.label("pick_target")
    a.raw("6B D1 %02X" % PICK_NAV_N, "imul        edx,ecx,%s" % _imm(PICK_NAV_N))
    a.raw("03 D0", "add         edx,eax")
    a.raw("0F B6 84 15 " + _le(nav), "movzx       eax,byte ptr [ebp+edx+%08Xh]" % nav)
    a.raw("3D " + _le(PICK_LAST_ITEM), "cmp         eax,%s" % _imm(PICK_LAST_ITEM))
    a.jcc_short("jne", "pick_target_type")
    t_mov("eax", PICK_LAST)
    a.label("pick_target_type")
    a.raw("6B D0 %02X" % MENU_ITEM_SIZE, "imul        edx,eax,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("03 96 34 01 00 00", "add         edx,dword ptr [esi+00000134h]")
    a.raw("83 3A 00", "cmp         dword ptr [edx],0")
    a.jcc_short("jne", "pick_target_done")               # shown (a button)
    a.raw("83 F9 02", "cmp         ecx,2")
    a.jcc_short("jae", "pick_target_side")
    a.label("pick_target_on")
    a.raw("6B D1 %02X" % PICK_NAV_N, "imul        edx,ecx,%s" % _imm(PICK_NAV_N))
    a.raw("03 D0", "add         edx,eax")
    a.raw("0F B6 84 15 " + _le(nav), "movzx       eax,byte ptr [ebp+edx+%08Xh]" % nav)
    a.jmp_short("pick_target_type")
    a.label("pick_target_side")
    a.raw("8B D0", "mov         edx,eax")
    a.label("pick_target_scan")
    a.raw("4A", "dec         edx")
    a.jcc_short("js", "pick_target_on")
    a.raw("50", "push        eax")
    a.raw("6B C2 %02X" % MENU_ITEM_SIZE, "imul        eax,edx,%s" % _imm(MENU_ITEM_SIZE))
    a.raw("03 86 34 01 00 00", "add         eax,dword ptr [esi+00000134h]")
    a.raw("83 38 00", "cmp         dword ptr [eax],0")
    a.raw("58", "pop         eax")
    a.jcc_short("je", "pick_target_scan")
    a.raw("8B C2", "mov         eax,edx")
    a.label("pick_target_done")
    a.raw("C3", "ret")

    # Menu::Navigate's sound of a move. Clobbers eax, ecx, edx.
    a.label("pick_sound")
    a.raw("6A 01", "push        1")
    t_lea("eax", STR_MENU_PRESELECT)
    a.raw("50", "push        eax")
    a.call(SOUND_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(SOUND_START)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "pick_sound_done")
    a.raw("8B 10", "mov         edx,dword ptr [eax]")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("FF 52 28", "call        dword ptr [edx+28h]")
    a.label("pick_sound_done")
    a.raw("C3", "ret")

    # The values and the "Am Limit" line of the entry under the cursor of the tuning page (the
    # values as they are for "Geändert", the buttons and no selection). esi = menu,
    # ebx = GameParameters, ebp = tune_T. Clobbers eax, ecx, edx.
    PD_BUF = max(OWN_VALUES_BUF, 0x100)
    PD_SAVE, PD_WORDS = PD_BUF, PD_BUF + 4 * PRESET_VALUES
    PD = PD_WORDS + 2 * PRESET_VALUES
    a.label("pick_details")
    a.raw("57", "push        edi")
    a.raw("81 EC " + _le(PD), "sub         esp,%s" % _imm(PD))
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 F8 %02X" % PICK_N, "cmp         eax,%s" % _imm(PICK_N))
    a.jcc_short("jae", "pick_details_now")
    a.raw("0F B6 84 85 " + _le(pick_tab), "movzx       eax,byte ptr [ebp+eax*4+%08Xh]" % pick_tab)
    a.raw("3D " + _le(PICK_CHANGED), "cmp         eax,%s" % _imm(PICK_CHANGED))
    a.jcc_short("je", "pick_details_now")
    a.call("tune_preset_ptr")
    a.jcc_short("jne", "pick_details_words")
    a.label("pick_details_now")                           # the values as words, as a preset has them
    a.raw("8D BC 24 " + _le(PD_WORDS), "lea         edi,[esp+%08Xh]" % PD_WORDS)
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("pick_details_copy")
    a.raw("8B 84 8B " + _le(TUNE_VALUES), "mov         eax,dword ptr [ebx+ecx*4+%08Xh]" % TUNE_VALUES)
    a.raw("66 89 04 4F", "mov         word ptr [edi+ecx*2],ax")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "pick_details_copy")
    a.label("pick_details_words")                         # edi = the eight words
    a.raw("8B D7", "mov         edx,edi")
    a.raw("8B C4", "mov         eax,esp")
    a.call("values_text")
    a.raw("B8 " + _le(PICK_ITEM_VALUES), "mov         eax,%s" % _imm(PICK_ITEM_VALUES))
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("33 C9", "xor         ecx,ecx")                 # the line of those values: they stand in
    a.label("pick_details_save")                          # for the tuning values meanwhile
    a.raw("8B 84 8B " + _le(TUNE_VALUES), "mov         eax,dword ptr [ebx+ecx*4+%08Xh]" % TUNE_VALUES)
    a.raw("89 84 8C " + _le(PD_SAVE), "mov         dword ptr [esp+ecx*4+%08Xh],eax" % PD_SAVE)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "pick_details_save")
    a.call("preset_load")
    a.raw("B8 " + _le(PAGE_TUNING), "mov         eax,%s" % _imm(PAGE_TUNING))
    a.raw("8B D4", "mov         edx,esp")
    a.call("tune_limit_text")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("pick_details_back")
    a.raw("8B 84 8C " + _le(PD_SAVE), "mov         eax,dword ptr [esp+ecx*4+%08Xh]" % PD_SAVE)
    a.raw("89 84 8B " + _le(TUNE_VALUES), "mov         dword ptr [ebx+ecx*4+%08Xh],eax" % TUNE_VALUES)
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "pick_details_back")
    a.raw("B8 " + _le(PICK_ITEM_LIMIT), "mov         eax,%s" % _imm(PICK_ITEM_LIMIT))
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("81 C4 " + _le(PD), "add         esp,%s" % _imm(PD))
    a.raw("5F", "pop         edi")
    a.raw("C3", "ret")

    a.label("page_update")
    a.raw("8B 81 40 01 00 00", "mov         eax,dword ptr [ecx+00000140h]")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "main_update")
    a.raw("83 F8 %02X" % PAGE_OPTIONS, "cmp         eax,%s" % _imm(PAGE_OPTIONS))
    a.jcc_near("je", "opt_update")
    a.raw("83 F8 %02X" % PAGE_CH, "cmp         eax,%s" % _imm(PAGE_CH))
    a.jcc_near("je", "ch_update")
    a.raw("83 F8 %02X" % PAGE_CHL, "cmp         eax,%s" % _imm(PAGE_CHL))
    a.jcc_near("je", "chl_update")
    a.raw("83 F8 %02X" % PAGE_CONF, "cmp         eax,%s" % _imm(PAGE_CONF))
    a.jcc_near("je", "conf_update")
    for page, label in ((PAGE_HS, "hs_update"), (PAGE_STATS, "stp_update"), (PAGE_ACH, "ach_update")):
        a.raw("83 F8 %02X" % page, "cmp         eax,%s" % _imm(page))
        a.jcc_near("je", label)
    a.raw("83 F8 %02X" % PAGE_MODE, "cmp         eax,%s" % _imm(PAGE_MODE))
    a.jcc_near("je", "mode_update")
    a.raw("83 F8 %02X" % PAGE_CHAMP, "cmp         eax,%s" % _imm(PAGE_CHAMP))
    a.jcc_near("je", "champ_update")
    a.raw("83 F8 %02X" % PAGE_TUNING, "cmp         eax,%s" % _imm(PAGE_TUNING))
    a.jcc_near("je", "pick_update")
    a.raw("83 F8 %02X" % PAGE_KART, "cmp         eax,%s" % _imm(PAGE_KART))
    a.jcc_short("je", "page_update_go")
    a.raw("83 F8 %02X" % PAGE_OPP, "cmp         eax,%s" % _imm(PAGE_OPP))
    a.jcc_near("jne", PAGE_UPDATE_MAIN)
    a.label("page_update_go")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("FF 74 24 14", "push        dword ptr [esp+14h]")          # the frame time
    a.raw("8B CE", "mov         ecx,esi")
    a.call(MENU_NAVIGATE)
    t_mov("ebx", GP_POINTER)
    a.call("tune_info")                           # the explanation of the selected row
    t_lea("eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_short("jne", "tune_no_back")
    a.label("tune_sub_back")                      # "menu back", or "Zurück": the edit page goes back to
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_KART, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_KART))
    a.jcc_short("jne", "tune_sub_back_opp")       # the tuning page (its cursor on the values' entry)
    open_page(PAGE_TUNING)
    a.jmp("tune_out")
    a.label("tune_sub_back_opp")
    open_page(PAGE_CHAMP)                         # "Gegner": the championship page
    select_item(CHAMP_ITEM_OPP)
    a.jmp("tune_out")
    a.label("tune_no_back")
    t_lea("eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "tune_no_select")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")   # the selected item
    a.call("tune_item_row")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("jl", "tune_buttons")
    a.raw("8B 96 4C 01 00 00", "mov         edx,dword ptr [esi+0000014Ch]")   # arrow under the mouse: 1 left, 2 right
    a.raw("83 FA 01", "cmp         edx,1")
    a.jcc_short("jne", "tune_select_up")
    a.raw("C6 86 9D 01 00 00 01", "mov         byte ptr [esi+0000019Dh],1")   # clicked an arrow: keep the mouse on it
    a.jmp("tune_left")
    a.label("tune_select_up")
    a.raw("83 FA 02", "cmp         edx,2")
    a.jcc_near("jne", "tune_out")                 # "select" on the row itself does nothing, as for "Qualität"
    a.raw("C6 86 9D 01 00 00 01", "mov         byte ptr [esi+0000019Dh],1")
    a.jmp("tune_right")
    a.label("tune_buttons")
    a.raw("83 BE 40 01 00 00 %02X" % PAGE_KART, "cmp         dword ptr [esi+00000140h],%s" % _imm(PAGE_KART))
    a.jcc_near("jne", "tune_sub_button")          # "Gegner" has one button: "Zurück"
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    for item, label in ((EDIT_ITEM_SAVE, "edit_save"), (EDIT_ITEM_RENAME, "edit_rename"),
                        (EDIT_ITEM_DELETE, "edit_delete"), (EDIT_ITEM_RESET, "edit_reset"),
                        (EDIT_ITEM_BACK, "tune_sub_back")):
        a.raw("83 F8 %02X" % item, "cmp         eax,%s" % _imm(item))
        a.jcc_near("je", label)
    a.jmp("tune_out")
    a.label("tune_sub_button")                    # "Gegner": "Zurück", unless no item is selected
    a.raw("83 BE 48 01 00 00 00", "cmp         dword ptr [esi+00000148h],0")   # (a click beside every item)
    a.jcc_near("jl", "tune_out")
    a.jmp("tune_sub_back")
    a.label("tune_no_select")
    t_lea("eax", STR_MENU_LEFT)
    a.call("tune_pressed")
    a.jcc_short("jne", "tune_no_left")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.call("tune_item_row")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("jl", "tune_out")
    a.label("tune_left")
    a.raw("83 CA FF", "or          edx,0FFFFFFFFh")
    a.call("tune_change")
    a.jmp("tune_out")
    a.label("tune_no_left")
    t_lea("eax", STR_MENU_RIGHT)
    a.call("tune_pressed")
    a.jcc_near("jne", "tune_out")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.call("tune_item_row")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("jl", "tune_out")
    a.label("tune_right")
    a.raw("BA 01 00 00 00", "mov         edx,1")
    a.call("tune_change")
    a.jmp("tune_out")

    # The edit page's buttons (esi = menu, ebx = GameParameters, ebp = tune_T). "Speichern": values
    # from an own preset go back into its slot (after the question), others into the first free
    # slot, then its name; "Umbenennen" and "Löschen" (after the question) work on that slot;
    # "Zurücksetzen" puts the preset's values back (after the question).
    a.label("edit_save")
    a.call("edit_own")
    a.jcc_short("js", "edit_save_new")
    a.raw("89 83 " + _le(OWN_CUR), "mov         dword ptr [ebx+%08Xh],eax" % OWN_CUR)
    t_store(CONF_KIND, CONF_OWN_SAVE)
    open_page(PAGE_CONF)
    a.jmp("tune_out")
    a.label("edit_save_new")
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("edit_save_free")
    a.raw("8B D1", "mov         edx,ecx")
    a.raw("C1 E2 05", "shl         edx,5")
    a.raw("66 83 BC 13 %s 00" % _le(OWN_BASE + OWN_FILLED), "cmp         word ptr [ebx+edx+%08Xh],0" % (OWN_BASE + OWN_FILLED))
    a.jcc_short("je", "edit_save_slot")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % OWN_SLOTS, "cmp         ecx,%s" % _imm(OWN_SLOTS))
    a.jcc_short("jb", "edit_save_free")
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")      # every slot taken: the explanation says so
    a.raw("68 " + _le(TXT_EDIT_FULL), "push        %s" % _imm(TXT_EDIT_FULL))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("B8 " + _le(TUNE_LIMIT_ITEM["kart"] + 1), "mov         eax,%s" % _imm(TUNE_LIMIT_ITEM["kart"] + 1))
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.jmp("tune_out")
    a.label("edit_save_slot")                     # ecx = the slot, edx = its offset
    a.raw("89 8B " + _le(OWN_CUR), "mov         dword ptr [ebx+%08Xh],ecx" % OWN_CUR)
    a.raw("8D BC 13 " + _le(OWN_BASE), "lea         edi,[ebx+edx+%08Xh]" % OWN_BASE)
    a.raw("33 C9", "xor         ecx,ecx")
    a.label("edit_save_copy")
    a.raw("8B 84 8B " + _le(TUNE_VALUES), "mov         eax,dword ptr [ebx+ecx*4+%08Xh]" % TUNE_VALUES)
    a.raw("66 89 04 4F", "mov         word ptr [edi+ecx*2],ax")
    a.raw("41", "inc         ecx")
    a.raw("83 F9 %02X" % PRESET_VALUES, "cmp         ecx,%d" % PRESET_VALUES)
    a.jcc_short("jb", "edit_save_copy")           # the last value (never 0) marks the slot as filled
    a.raw("C6 47 %02X 00" % OWN_NAME, "mov         byte ptr [edi+%s],0" % _imm(OWN_NAME))   # "Eigene N" until named
    a.raw("8B 83 " + _le(OWN_CUR), "mov         eax,dword ptr [ebx+%08Xh]" % OWN_CUR)
    a.raw("83 C0 %02X" % len(TUNE_PRESETS), "add         eax,%s" % _imm(len(TUNE_PRESETS)))
    a.raw("89 83 " + _le(TUNE_LAST), "mov         dword ptr [ebx+%08Xh],eax" % TUNE_LAST)
    a.call("play_toggle")
    a.jmp_short("own_rename")
    a.label("edit_rename")
    a.call("edit_own")
    a.jcc_near("js", "tune_out")
    a.raw("89 83 " + _le(OWN_CUR), "mov         dword ptr [ebx+%08Xh],eax" % OWN_CUR)
    a.jmp_short("own_rename")
    a.label("edit_delete")
    a.call("edit_own")
    a.jcc_near("js", "tune_out")
    a.raw("89 83 " + _le(OWN_CUR), "mov         dword ptr [ebx+%08Xh],eax" % OWN_CUR)
    t_store(CONF_KIND, CONF_OWN_DELETE)
    open_page(PAGE_CONF)
    a.jmp("tune_out")
    a.label("edit_reset")
    t_store(CONF_KIND, CONF_TUNE_RESET)
    open_page(PAGE_CONF)
    a.jmp("tune_out")
    # "Umbenennen": the game's name page, with the name of slot OWN_CUR in the field
    a.label("own_rename")
    open_page(PAGE_NAME)
    a.raw("C7 83 %s 01 00 00 00" % _le(OWN_FLAG), "mov         dword ptr [ebx+%08Xh],1" % OWN_FLAG)
    a.raw("81 EC 00 01 00 00", "sub         esp,100h")
    a.raw("8B 83 " + _le(OWN_CUR), "mov         eax,dword ptr [ebx+%08Xh]" % OWN_CUR)
    a.raw("83 E0 07", "and         eax,7")
    a.raw("8B D4", "mov         edx,esp")
    a.call("own_name")
    a.raw("8D 8E 7C 01 00 00", "lea         ecx,[esi+0000017Ch]")    # the typed name
    a.raw("8B D4", "mov         edx,esp")
    a.call("str_setc")
    a.raw("8B 86 90 01 00 00", "mov         eax,dword ptr [esi+00000190h]")   # its length
    a.raw("89 86 74 01 00 00", "mov         dword ptr [esi+00000174h],eax")   # = the cursor
    a.raw("68 " + _le(TXT_OWN_RENAME_TITLE), "push        %s" % _imm(TXT_OWN_RENAME_TITLE))
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("B8 03 00 00 00", "mov         eax,3")                  # the title
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("8B 83 " + _le(OWN_CUR), "mov         eax,dword ptr [ebx+%08Xh]" % OWN_CUR)
    a.raw("83 E0 07", "and         eax,7")
    a.raw("40", "inc         eax")
    a.raw("50", "push        eax")
    a.raw("68 " + _le(TXT_OWN_RENAME), "push        %s" % _imm(TXT_OWN_RENAME))
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")
    a.raw("50", "push        eax")
    a.call("tune_printf")
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("B8 02 00 00 00", "mov         eax,2")                  # the prompt
    a.raw("8B D4", "mov         edx,esp")
    a.call("item_setstr")
    a.raw("81 C4 00 01 00 00", "add         esp,100h")
    a.label("tune_out")
    a.raw("B8 9D FF FF FF", "mov         eax,0FFFFFF9Dh")            # what the stock handler returns
    a.raw("5D", "pop         ebp")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.raw("C2 04 00", "ret         4")

    # The championship page (ecx = menu, [esp+4] = frame time) with the button "Gegner" behind
    # the game's items (and a label behind it). The game steps through the items by their number, so "menu down" would reach
    # the button behind "Zurück". Before the game's handler runs, the selected item is set so
    # that the game's step lands where the page shows it: the last track row (the championship,
    # while the tracks are labels) -> the button -> "Starte Meisterschaft". "menu select" on the
    # button opens the page "Gegner"; the game's handler does nothing for that item.
    def champ_step(frm, to, label):               # from item `frm`: the game steps on from `to`
        a.raw("B8 " + _le(to), "mov         eax,%s" % _imm(to))
        a.raw("83 FF %02X" % frm, "cmp         edi,%s" % _imm(frm))
        a.jcc_short("je", label)

    a.label("champ_update")
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    a.raw("8B 86 38 01 00 00", "mov         eax,dword ptr [esi+00000138h]")
    a.raw("2B 86 34 01 00 00", "sub         eax,dword ptr [esi+00000134h]")
    size = (CHAMP_ITEM_OPP + 2) * MENU_ITEM_SIZE
    a.raw("3D " + _le(size), "cmp         eax,%s" % _imm(size))
    a.jcc_near("jne", "champ_update_game")        # no button (the tuning class is locked)
    a.raw("8B BE 48 01 00 00", "mov         edi,dword ptr [esi+00000148h]")   # the selected item
    t_lea("eax", STR_MENU_DOWN)
    a.call("tune_pressed")
    a.jcc_short("jne", "champ_no_down")
    champ_step(CHAMP_ITEM_OPP, CHAMP_ITEM_START - 1, "champ_set")
    champ_step(CHAMP_ITEM_BACK, -1, "champ_set")
    champ_step(4, CHAMP_ITEM_OPP - 1, "champ_set")
    a.raw("85 FF", "test        edi,edi")
    a.jcc_short("jne", "champ_select")
    a.raw("8B 8E 34 01 00 00", "mov         ecx,dword ptr [esi+00000134h]")
    a.raw("83 79 %02X 00" % MENU_ITEM_SIZE, "cmp         dword ptr [ecx+%s],0" % _imm(MENU_ITEM_SIZE))   # item 1: a label?
    a.jcc_short("jne", "champ_select")
    a.jmp_short("champ_set")
    a.label("champ_no_down")
    t_lea("eax", STR_MENU_UP)
    a.call("tune_pressed")
    a.jcc_short("jne", "champ_select")
    champ_step(CHAMP_ITEM_START, CHAMP_ITEM_OPP + 1, "champ_set")
    champ_step(CHAMP_ITEM_OPP, CHAMP_ITEM_START, "champ_set")   # (the game skips the tracks while they are labels)
    champ_step(0, CHAMP_ITEM_BACK + 1, "champ_set")
    a.jmp_short("champ_select")
    a.label("champ_set")
    a.raw("89 86 48 01 00 00", "mov         dword ptr [esi+00000148h],eax")
    a.label("champ_select")
    t_lea("eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_short("jne", "champ_update_game")
    a.raw("83 BE 48 01 00 00 %02X" % CHAMP_ITEM_OPP, "cmp         dword ptr [esi+00000148h],%s" % _imm(CHAMP_ITEM_OPP))
    a.jcc_short("jne", "champ_update_game")
    open_page(PAGE_OPP)
    a.jmp("tune_out")
    a.label("champ_update_game")
    a.raw("8B CE", "mov         ecx,esi")
    a.raw("5D", "pop         ebp")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.jmp(PAGE_UPDATE_MAIN)

    # In place of the call that handles the result pages, the name entry among them
    # (ecx = menu, [esp+4] = frame time): while a slot is renamed, "Weiter" stores the typed
    # name in the slot and "menu back" leaves it as it was; both return to the page of own
    # presets. Typing is left to the game.
    a.label("result_update")
    a.raw("83 B9 40 01 00 00 0F", "cmp         dword ptr [ecx+00000140h],0Fh")
    a.jcc_near("je", "chres_update")
    a.raw("83 B9 40 01 00 00 %02X" % PAGE_NAME, "cmp         dword ptr [ecx+00000140h],%s" % _imm(PAGE_NAME))
    a.jcc_near("jne", RESULT_UPDATE)
    a.raw("53", "push        ebx")
    a.raw("56", "push        esi")
    a.raw("57", "push        edi")
    a.raw("55", "push        ebp")
    a.raw("8B F1", "mov         esi,ecx")
    a.call("tune_base")
    t_mov("ebx", GP_POINTER)
    a.raw("83 BB %s %02X" % (_le(OWN_FLAG), OWN_FLAG_SEED), "cmp         dword ptr [ebx+%08Xh],%s" % (OWN_FLAG, _imm(OWN_FLAG_SEED)))
    a.jcc_near("je", "seed_update")
    a.raw("83 BB %s 01" % _le(OWN_FLAG), "cmp         dword ptr [ebx+%08Xh],1" % OWN_FLAG)
    a.jcc_near("jne", "name_confirm_check")
    t_lea("eax", STR_MENU_BACK)
    a.call("tune_pressed")
    a.jcc_short("je", "rename_done")
    t_lea("eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "rename_game")
    a.raw("83 BE 48 01 00 00 00", "cmp         dword ptr [esi+00000148h],0")   # "Weiter"
    a.jcc_near("jne", "rename_game")
    a.raw("8D 8E 7C 01 00 00", "lea         ecx,[esi+0000017Ch]")
    a.call(STR_CSTR)
    a.raw("8B 8B " + _le(OWN_CUR), "mov         ecx,dword ptr [ebx+%08Xh]" % OWN_CUR)
    a.raw("83 E1 07", "and         ecx,7")
    a.raw("C1 E1 05", "shl         ecx,5")
    a.raw("8D 8C 0B " + _le(OWN_BASE + OWN_NAME), "lea         ecx,[ebx+ecx+%08Xh]" % (OWN_BASE + OWN_NAME))
    a.raw("6A 10", "push        10h")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    t_call_import(IMP_LSTRCPYN)
    a.label("rename_done")
    open_page(PAGE_KART)                          # ends the renaming: back to the edit page
    select_item(EDIT_ITEM_RENAME)
    a.jmp("tune_out")
    # A highscore name: "Weiter" with an empty field takes the stored name; a typed one is stored
    # (time trial names are stored again in name_confirm, which also stamps the phantom).
    a.label("name_confirm_check")
    t_lea("eax", STR_MENU_SELECT)
    a.call("tune_pressed")
    a.jcc_near("jne", "rename_game")
    a.raw("83 BE 48 01 00 00 00", "cmp         dword ptr [esi+00000148h],0")   # "Weiter"
    a.jcc_near("jne", "rename_game")
    a.raw("83 BE 90 01 00 00 00", "cmp         dword ptr [esi+00000190h],0")   # the typed name's length
    a.jcc_short("jne", "name_confirm_store")
    a.call("name_prefill")
    a.jmp_short("rename_game")
    a.label("name_confirm_store")
    a.raw("8D 8E 7C 01 00 00", "lea         ecx,[esi+0000017Ch]")
    a.call(STR_CSTR)
    a.raw("8D BB " + _le(NAME_OFFSET), "lea         edi,[ebx+%08Xh]" % NAME_OFFSET)
    a.raw("33 C9", "xor         ecx,ecx")
    for off in (0, 4, 8, 12):
        a.raw("89 4F %02X" % off if off else "89 0F",
              "mov         dword ptr [edi+%s],ecx" % _imm(off) if off else "mov         dword ptr [edi],ecx")
    a.raw("6A %02X" % (PHANTOM_NAME_LEN + 1), "push        %s" % _imm(PHANTOM_NAME_LEN + 1))
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")
    t_call_import(IMP_LSTRCPYN)
    a.raw("C7 83 %s %s" % (_le(NAME_MARK_OFFSET), _le(NAME_MARK)),
          "mov         dword ptr [ebx+%08Xh],%s" % (NAME_MARK_OFFSET, _imm(NAME_MARK)))
    a.label("rename_game")
    a.raw("8B CE", "mov         ecx,esi")
    a.raw("5D", "pop         ebp")
    a.raw("5F", "pop         edi")
    a.raw("5E", "pop         esi")
    a.raw("5B", "pop         ebx")
    a.jmp(RESULT_UPDATE)

    # -- "60 FPS physics" switch -------------------------------------------------
    magic = _le(PHYS_MAGIC)

    def phys_flag():                     # flags: equal = switched on; clobbers eax, ecx
        a.call(GP_GET)
        a.raw("8B 40 4C", "mov         eax,dword ptr [eax+4Ch]")
        a.raw("C1 E8 08", "shr         eax,8")
        a.raw("3D " + magic, "cmp         eax,%s" % _imm(PHYS_MAGIC))

    def unlock_flag():                   # flags: equal = "Alles freigeschaltet" is on; clobbers eax, ecx
        a.call(GP_GET)
        a.raw("81 B8 %s %s" % (_le(UNLOCK_MARK), _le(UNLOCK_MAGIC)),
              "cmp         dword ptr [eax+%08Xh],%s" % (UNLOCK_MARK, _imm(UNLOCK_MAGIC)))

    # Wheel spring/damper -> the solver's soft-contact pair, once per wheel and step.
    # Stock:  P0 = 1 / (dt * (c + k*dt))      P1 = k*dt / (c + k*dt)
    # The solver uses 1/P0 as damper and P1/(P0*dt) as spring, i.e. the spring is
    # k*dt: at 200 FPS (dt = 5 ms) it is 3.3 times softer than at 60 FPS.
    # Switched on: P0 = 1 / (h0 * (c + k*h0)), P1 = k*dt / (c + k*h0) with h0 = 1/60 s,
    # which is the 60 FPS spring and damper at any step length.
    # In: st0 = k, st1 = c, eax = &P0/P1, dt at [esp+0E8h].
    a.label("suspension")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    phys_flag()
    a.raw("59", "pop         ecx")
    a.raw("58", "pop         eax")
    a.jcc_short("je", "suspension_fixed")
    a.raw("D8 8C 24 E8 00 00 00", "fmul        dword ptr [esp+000000E8h]")   # displaced; stock path
    a.jmp(0x0043FB8F)
    a.label("suspension_fixed")
    a.raw("68 " + _le(REFERENCE_STEP), "push        %s" % _imm(REFERENCE_STEP))  # h0
    a.raw("D9 C0", "fld         st(0)")
    a.raw("D8 0C 24", "fmul        dword ptr [esp]")
    a.raw("DE C2", "faddp       st(2),st")                               # k, s = c + k*h0
    a.raw("D8 8C 24 EC 00 00 00", "fmul        dword ptr [esp+000000ECh]")   # k*dt
    a.raw("D9 54 24 14", "fst         dword ptr [esp+14h]")              # the stock code leaves k*dt here
    a.raw("D8 F1", "fdiv        st,st(1)")
    a.raw("D9 58 04", "fstp        dword ptr [eax+4]")                   # P1
    a.raw("D8 0C 24", "fmul        dword ptr [esp]")                     # h0 * s
    a.raw("D9 E8", "fld1")
    a.raw("DE F1", "fdivrp      st(1),st")
    a.raw("D9 18", "fstp        dword ptr [eax]")                        # P0
    a.raw("83 C4 04", "add         esp,4")
    a.raw("8B 5C 24 40", "mov         ebx,dword ptr [esp+40h]")          # what the skipped stock code sets up
    a.raw("33 ED", "xor         ebp,ebp")
    a.raw("8B D0", "mov         edx,eax")
    a.raw("8B 4C 24 44", "mov         ecx,dword ptr [esp+44h]")
    a.jmp(0x0043FBCF)

    # Options menu: the stock loop now stops after item 6 (quality); this adds the
    # heading (7), the switch (8) and "Zurück" (9). edi = menu, ebx = 0.
    def text_to_item(y, add_fn):         # GetText arguments are on the stack already
        a.call(TEXTMGR_GET)
        a.raw("8B C8", "mov         ecx,eax")
        a.call(GET_TEXT)
        a.raw("68 " + _le(y), "push        %s" % _imm(y))
        a.raw("8B C8", "mov         ecx,eax")
        a.call(STR_CSTR)
        a.raw("50", "push        eax")
        a.raw("8B CF", "mov         ecx,edi")
        a.call(add_fn)

    def add_item(text_id, y, add_fn):
        a.raw("53", "push        ebx")                       # line 0
        a.raw("8D 44 24 04", "lea         eax,[esp+4]")      # temp std::string
        a.raw("68 " + _le(text_id), "push        %s" % _imm(text_id))
        a.raw("50", "push        eax")
        text_to_item(y, add_fn)

    def drop_temp():
        a.raw("8B CC", "mov         ecx,esp")
        a.call(STR_DTOR)

    def flag_text(flag_fn, base):        # eax = text id of a switch: base (off) or base + 1 (on)
        flag_fn()
        a.raw("0F 94 C0", "sete        al")
        a.raw("0F B6 C0", "movzx       eax,al")
        a.raw("05 " + _le(base), "add         eax,%s" % _imm(base))

    def v11_text_eax():
        a.call("v11_text")
        a.raw("8B C1", "mov         eax,ecx")

    def switch_value(text_fn, y):        # the value item of a switch, "Name: Aus" / "Name: An" with arrows
        text_fn()
        a.raw("53", "push        ebx")
        a.raw("50", "push        eax")
        a.raw("8D 44 24 08", "lea         eax,[esp+8]")
        a.raw("50", "push        eax")
        text_to_item(y, ADD_BUTTON)
        a.raw("C7 00 03 00 00 00", "mov         dword ptr [eax],3")      # value item with arrows, like "Qualität"
        drop_temp()

    a.label("options_items")
    a.raw("83 EC 1C", "sub         esp,1Ch")
    switch_value(lambda: flag_text(unlock_flag, TXT_UNLOCK_OFF), OPTIONS_Y_SWITCHES[0])
    switch_value(lambda: flag_text(phys_flag, TXT_PHYS_OPT_OFF), OPTIONS_Y_SWITCHES[1])
    switch_value(v11_text_eax, OPTIONS_Y_SWITCHES[2])
    a.call("v11_builtin")                                 # V1.1 in mhk2-00.dat: a label, no arrows
    a.jcc_short("jne", "options_v11_switch")
    a.raw("8B 8F 38 01 00 00", "mov         ecx,dword ptr [edi+00000138h]")
    a.raw("C7 41 %02X 00 00 00 00" % ((-MENU_ITEM_SIZE) & 0xFF), "mov         dword ptr [ecx-%02Xh],0" % MENU_ITEM_SIZE)
    a.label("options_v11_switch")
    switch_value(lambda: flag_text(upd_off_flag, TXT_UPD_ON), OPTIONS_Y_SWITCHES[3])
    add_item(TXT_BACK_OPTIONS, OPTIONS_Y_BACK, ADD_BUTTON)
    drop_temp()
    a.raw("83 C4 1C", "add         esp,1Ch")
    # two columns: the values right of the middle, the names as labels (filled in by opt_names)
    x_values = struct.unpack("<I", struct.pack("<f", OPTIONS_X_VALUES))[0]
    x_names = struct.unpack("<I", struct.pack("<f", OPTIONS_X_NAMES))[0]
    a.raw("8B 8F 34 01 00 00", "mov         ecx,dword ptr [edi+00000134h]")
    for item in OPTIONS_NAMED:
        off = item * MENU_ITEM_SIZE + 0x24
        a.raw("C7 81 %s %s" % (_le(off), _le(x_values)), "mov         dword ptr [ecx+%08Xh],%s" % (off, _imm(x_values)))
    for item in OPTIONS_NAMED:
        y = OPTIONS_Y[item] if item < len(OPTIONS_Y) else OPTIONS_Y_SWITCHES[item - OPTIONS_ITEM_UNLOCK]
        a.raw("53", "push        ebx")
        a.raw("68 " + _le(y), "push        %s" % _imm(y))
        a.raw("8D 44 24 04", "lea         eax,[esp+4]")
        a.raw("50", "push        eax")
        a.raw("8B CF", "mov         ecx,edi")
        a.call(ADD_LABEL)
        a.raw("59", "pop         ecx")
        a.raw("8B 8F 38 01 00 00", "mov         ecx,dword ptr [edi+00000138h]")
        a.raw("C7 41 %02X %s" % ((0x24 - MENU_ITEM_SIZE) & 0xFF, _le(x_names)),
              "mov         dword ptr [ecx-%02Xh],%s" % (MENU_ITEM_SIZE - 0x24, _imm(x_names)))
    a.call(GP_GET)
    a.raw("83 88 %s FF" % _le(INFO_SHOWN), "or          dword ptr [eax+%08Xh],0FFFFFFFFh" % INFO_SHOWN)
    a.raw("53", "push        ebx")                                   # displaced
    a.raw("8D 8C 24 A0 01 00 00", "lea         ecx,[esp+000001A0h]")  # displaced
    a.jmp(0x004206F8)

    # ecx = text id of "V1.1-Daten": TXT_V11_OFF + the switch (0 / 1), + 2 while the data
    # loaded now ("V1.1" in the phantom version, see version_detect) differ from it.
    # Clobbers eax, ecx.
    a.label("v11_text")
    a.call("v11_builtin")
    a.jcc_short("jne", "v11_text_switch")
    a.raw("B9 " + _le(TXT_V11_BUILTIN), "mov         ecx,%s" % _imm(TXT_V11_BUILTIN))
    a.raw("C3", "ret")
    a.label("v11_text_switch")
    a.call(GP_GET)
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("81 B8 %s %s" % (_le(V11_MARK), _le(V11_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (V11_MARK, _imm(V11_MAGIC)))
    a.raw("0F 94 C1", "sete        cl")
    a.call("v11_text_pc")
    a.label("v11_text_pc")
    a.raw("58", "pop         eax")
    disp = (VERSION_STRING + 3 - a.labels["v11_text_pc"]) & 0xFFFFFFFF
    a.raw("80 B8 %s 31" % _le(disp), "cmp         byte ptr [eax+%08Xh],31h" % disp)
    a.raw("0F 94 C0", "sete        al")
    a.raw("3A C1", "cmp         al,cl")
    a.jcc_short("je", "v11_text_same")
    a.raw("83 C1 02", "add         ecx,2")
    a.label("v11_text_same")
    a.raw("81 C1 " + _le(TXT_V11_OFF), "add         ecx,%s" % _imm(TXT_V11_OFF))
    a.raw("C3", "ret")

    # Flip a switch, refresh its menu text, play the menu's toggle sound.
    # esi = menu; keeps ebx, esi, edi, ebp.
    a.label("v11_toggle")
    a.call("v11_builtin")                                  # built in: nothing to switch
    a.jcc_short("jne", "v11_toggle_switch")
    a.raw("C3", "ret")
    a.label("v11_toggle_switch")
    a.call(GP_GET)
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("81 B8 %s %s" % (_le(V11_MARK), _le(V11_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (V11_MARK, _imm(V11_MAGIC)))
    a.jcc_short("je", "v11_toggle_store")
    a.raw("B9 " + _le(V11_MAGIC), "mov         ecx,%s" % _imm(V11_MAGIC))
    a.label("v11_toggle_store")
    a.raw("89 88 " + _le(V11_MARK), "mov         dword ptr [eax+%08Xh],ecx" % V11_MARK)
    a.call("v11_text")
    a.raw("BA " + _le(OPTIONS_ITEM_V11 * MENU_ITEM_SIZE + 8),
          "mov         edx,%s" % _imm(OPTIONS_ITEM_V11 * MENU_ITEM_SIZE + 8))
    a.jmp("switch_text_id")

    a.label("phys_toggle")
    a.call(GP_GET)
    a.raw("8B 48 4C", "mov         ecx,dword ptr [eax+4Ch]")
    a.raw("8B D1", "mov         edx,ecx")
    a.raw("C1 EA 08", "shr         edx,8")
    a.raw("81 E1 FF 00 00 00", "and         ecx,0FFh")               # keep the game's own bool
    a.raw("81 FA " + magic, "cmp         edx,%s" % _imm(PHYS_MAGIC))
    a.jcc_short("je", "phys_toggle_store")
    a.raw("81 C9 " + _le(PHYS_MAGIC << 8), "or          ecx,%s" % _imm(PHYS_MAGIC << 8))
    a.label("phys_toggle_store")
    a.raw("89 48 4C", "mov         dword ptr [eax+4Ch],ecx")
    a.raw("C1 E9 08", "shr         ecx,8")
    a.raw("BA " + _le(OPTIONS_ITEM_PHYS * MENU_ITEM_SIZE + 8),
          "mov         edx,%s" % _imm(OPTIONS_ITEM_PHYS * MENU_ITEM_SIZE + 8))
    a.raw("B8 " + _le(TXT_PHYS_OPT_OFF), "mov         eax,%s" % _imm(TXT_PHYS_OPT_OFF))
    a.jmp("switch_text")

    # "Nach Updates suchen": the marker means off, so the text is TXT_UPD_ON + (marker set).
    # Switched on while the check was skipped for the switch, the next main menu asks.
    a.label("upd_toggle")
    a.call(GP_GET)
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("81 B8 %s %s" % (_le(UPD_MARK), _le(UPD_OFF_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (UPD_MARK, _imm(UPD_OFF_MAGIC)))
    a.jcc_short("je", "upd_toggle_store")
    a.raw("B9 " + _le(UPD_OFF_MAGIC), "mov         ecx,%s" % _imm(UPD_OFF_MAGIC))
    a.label("upd_toggle_store")
    a.raw("89 88 " + _le(UPD_MARK), "mov         dword ptr [eax+%08Xh],ecx" % UPD_MARK)
    a.call("upd_toggle_pc")
    a.label("upd_toggle_pc")
    a.raw("58", "pop         eax")
    disp = (UPD_STATE - a.labels["upd_toggle_pc"]) & 0xFFFFFFFF
    a.raw("83 B8 %s %02X" % (_le(disp), UPD_SWITCHED_OFF), "cmp         dword ptr [eax+%08Xh],%s" % (disp, _imm(UPD_SWITCHED_OFF)))
    a.jcc_short("jne", "upd_toggle_text")
    a.raw("83 A0 %s 00" % _le(disp), "and         dword ptr [eax+%08Xh],0" % disp)
    a.label("upd_toggle_text")
    a.raw("BA " + _le(OPTIONS_ITEM_UPD * MENU_ITEM_SIZE + 8),
          "mov         edx,%s" % _imm(OPTIONS_ITEM_UPD * MENU_ITEM_SIZE + 8))
    a.raw("B8 " + _le(TXT_UPD_ON), "mov         eax,%s" % _imm(TXT_UPD_ON))
    a.jmp("switch_text")

    a.label("unlock_toggle")
    a.call(GP_GET)
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("81 B8 %s %s" % (_le(UNLOCK_MARK), _le(UNLOCK_MAGIC)),
          "cmp         dword ptr [eax+%08Xh],%s" % (UNLOCK_MARK, _imm(UNLOCK_MAGIC)))
    a.jcc_short("je", "unlock_toggle_store")
    a.raw("B9 " + _le(UNLOCK_MAGIC), "mov         ecx,%s" % _imm(UNLOCK_MAGIC))
    a.label("unlock_toggle_store")
    a.raw("89 88 " + _le(UNLOCK_MARK), "mov         dword ptr [eax+%08Xh],ecx" % UNLOCK_MARK)
    a.raw("BA " + _le(OPTIONS_ITEM_UNLOCK * MENU_ITEM_SIZE + 8),
          "mov         edx,%s" % _imm(OPTIONS_ITEM_UNLOCK * MENU_ITEM_SIZE + 8))
    a.raw("B8 " + _le(TXT_UNLOCK_OFF), "mov         eax,%s" % _imm(TXT_UNLOCK_OFF))

    # ecx = the switch's new state (nonzero: on), eax = its text "off" (+ 1: "on"),
    # edx = offset of its item's text in the item list
    a.label("switch_text")
    a.raw("85 C9", "test        ecx,ecx")
    a.raw("0F 95 C1", "setne       cl")
    a.raw("0F B6 C9", "movzx       ecx,cl")
    a.raw("03 C8", "add         ecx,eax")
    a.label("switch_text_id")                 # ecx = the text id
    a.raw("83 EC 1C", "sub         esp,1Ch")
    a.raw("52", "push        edx")
    a.raw("6A 00", "push        0")
    a.raw("51", "push        ecx")
    a.raw("8D 44 24 0C", "lea         eax,[esp+0Ch]")
    a.raw("50", "push        eax")
    a.call(TEXTMGR_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(GET_TEXT)
    a.raw("50", "push        eax")
    a.raw("8B 8E 34 01 00 00", "mov         ecx,dword ptr [esi+00000134h]")
    a.raw("03 4C 24 04", "add         ecx,dword ptr [esp+4]")
    a.call(STR_ASSIGN)
    a.raw("5A", "pop         edx")
    drop_temp()
    a.raw("83 C4 1C", "add         esp,1Ch")
    a.label("play_toggle")                    # also called on its own: the menu's toggle sound
    a.raw("6A 01", "push        1")
    a.call("phys_toggle_pc")                  # position independent address of "MENU_toggle"
    a.label("phys_toggle_pc")
    a.raw("58", "pop         eax")
    disp = (STR_MENU_TOGGLE - a.labels["phys_toggle_pc"]) & 0xFFFFFFFF
    a.raw("8D 80 " + _le(disp), "lea         eax,[eax+%08Xh]" % disp)
    a.raw("50", "push        eax")
    a.call(SOUNDMGR_GET)
    a.raw("8B C8", "mov         ecx,eax")
    a.call(FIND_SOUND)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "phys_toggle_done")
    a.raw("8B 10", "mov         edx,dword ptr [eax]")
    a.raw("8B C8", "mov         ecx,eax")
    a.raw("FF 52 28", "call        dword ptr [edx+28h]")
    a.label("phys_toggle_done")
    a.raw("C3", "ret")

    # "menu select": returns the item number for the stock jump table in eax.
    a.label("options_select")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.raw("83 F8 07", "cmp         eax,7")
    a.jcc_short("jb", "options_select_done")          # 1..6: stock items
    a.raw("83 F8 %02X" % OPTIONS_ITEM_BACK, "cmp         eax,%s" % _imm(OPTIONS_ITEM_BACK))
    a.jcc_short("ja", "options_select_done")
    a.jcc_short("je", "options_select_back")
    a.raw("8B D0", "mov         edx,eax")                # 7..9: the switches
    a.raw("8B 86 4C 01 00 00", "mov         eax,dword ptr [esi+0000014Ch]")
    a.raw("48", "dec         eax")
    a.raw("83 F8 01", "cmp         eax,1")
    a.jcc_short("ja", "options_select_toggle")
    a.raw("C6 86 9D 01 00 00 01", "mov         byte ptr [esi+0000019Dh],1")   # clicked an arrow: keep the mouse on it
    a.label("options_select_toggle")
    a.raw("8B C2", "mov         eax,edx")
    a.call("options_toggle")
    a.raw("B8 02 00 00 00", "mov         eax,2")      # item 2 is a heading: the stock table does nothing
    a.raw("C3", "ret")
    a.label("options_select_back")
    a.raw("B8 07 00 00 00", "mov         eax,7")      # "Zurück" moved from item 7 to OPTIONS_ITEM_BACK
    a.label("options_select_done")
    a.raw("C3", "ret")

    # eax = item: flips the switch of that item, if it is one. Keeps ebx, esi, edi, ebp.
    a.label("options_toggle")
    a.raw("83 F8 %02X" % OPTIONS_ITEM_UNLOCK, "cmp         eax,%s" % _imm(OPTIONS_ITEM_UNLOCK))
    a.jcc_near("je", "unlock_toggle")
    a.raw("83 F8 %02X" % OPTIONS_ITEM_PHYS, "cmp         eax,%s" % _imm(OPTIONS_ITEM_PHYS))
    a.jcc_near("je", "phys_toggle")
    a.raw("83 F8 %02X" % OPTIONS_ITEM_V11, "cmp         eax,%s" % _imm(OPTIONS_ITEM_V11))
    a.jcc_near("je", "v11_toggle")
    a.raw("83 F8 %02X" % OPTIONS_ITEM_UPD, "cmp         eax,%s" % _imm(OPTIONS_ITEM_UPD))
    a.jcc_near("je", "upd_toggle")
    a.raw("C3", "ret")

    # "menu left" / "menu right" on a switch
    a.label("options_left")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.call("options_toggle")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")   # displaced
    a.raw("C3", "ret")

    a.label("options_right")
    a.raw("8B 86 48 01 00 00", "mov         eax,dword ptr [esi+00000148h]")
    a.call("options_toggle")
    a.raw("8B B6 48 01 00 00", "mov         esi,dword ptr [esi+00000148h]")   # displaced
    a.raw("C3", "ret")

    # -- phantom karts ------------------------------------------------------------
    def stored_name_to(reg_hex, reg):    # copy the 12 name bytes at edi to [reg+8]
        for i in range(0, PHANTOM_NAME_LEN, 4):
            a.raw("8B 07" if i == 0 else "8B 47 %02X" % i,
                  "mov         eax,dword ptr [edi%s]" % ("+%s" % _imm(i) if i else ""))
            a.raw("89 %s %02X" % (reg_hex, PHANTOM_NAME + i),
                  "mov         dword ptr [%s+%s],eax" % (reg, _imm(PHANTOM_NAME + i)))

    def table_entry(modrm, reg):         # reg = table entry for the class and track of the header at esi; ebx = GameParameters
        a.raw("8B 46 50", "mov         eax,dword ptr [esi+50h]")
        a.raw("8B 4E 4C", "mov         ecx,dword ptr [esi+4Ch]")
        a.call("hs_eax_ecx")
        a.raw("6B C0 6C", "imul        eax,eax,6Ch")
        disp = PHANTOM_TABLE - PHANTOM_SIZE              # track numbers start at 1
        a.raw("8D %s 03 %s" % (modrm, _le(disp)), "lea         %s,[ebx+eax+%08Xh]" % (reg, disp))

    def phantom_path(pc):                # 40h bytes on the stack: the phantom file of the header at esi (ph_fmt)
        a.raw("83 EC 40", "sub         esp,40h")
        a.raw("FF 76 4C", "push        dword ptr [esi+4Ch]")
        a.raw("8B 46 50", "mov         eax,dword ptr [esi+50h]")
        a.call("ph_fmt")
        a.raw("50", "push        eax")
        a.raw("51", "push        ecx")
        a.raw("8D 44 24 0C", "lea         eax,[esp+0Ch]")
        a.raw("50", "push        eax")
        call_import(pc, IMP_WSPRINTF)
        a.raw("83 C4 10", "add         esp,10h")

    # Time trial finish, just before the header of new-phantom.mhk2 is written.
    # The game has filled in version, id, track, class, character and the times,
    # but bytes 5..31 are still those of the ghost it loaded at the start (with
    # mhk2_manager: the other driver's name and checksum). esi = header.
    a.label("phantom_stamp")
    a.raw("33 C0", "xor         eax,eax")
    for off in range(4, 0x20, 4):
        a.raw("89 46 %02X" % off, "mov         dword ptr [esi+%s],eax" % _imm(off))
    a.call(GP_GET)
    a.raw("81 B8 %s %s" % (_le(NAME_MARK_OFFSET), _le(NAME_MARK)),
          "cmp         dword ptr [eax+%08Xh],%s" % (NAME_MARK_OFFSET, _imm(NAME_MARK)))
    a.jcc_short("jne", "phantom_stamp_done")
    for i in range(0, PHANTOM_NAME_LEN, 4):
        a.raw("8B 88 " + _le(NAME_OFFSET + i), "mov         ecx,dword ptr [eax+%08Xh]" % (NAME_OFFSET + i))
        a.raw("89 4E %02X" % (PHANTOM_NAME + i), "mov         dword ptr [esi+%s],ecx" % _imm(PHANTOM_NAME + i))
    a.label("phantom_stamp_done")
    a.raw("8B 46 50", "mov         eax,dword ptr [esi+50h]")
    a.call("ph_preset")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "phantom_stamp_class")
    a.raw("C6 46 05 %02X" % PH_MARK, "mov         byte ptr [esi+5],%s" % _imm(PH_MARK))   # a preset's phantom
    a.raw("88 46 06", "mov         byte ptr [esi+6],al")
    a.label("phantom_stamp_class")
    a.raw("8B 45 00", "mov         eax,dword ptr [ebp]")     # displaced
    a.raw("6A 6C", "push        6Ch")                          # displaced
    a.jmp(0x00406C6E)

    # Time trial finish, in place of the call that closes new-phantom.mhk2: a run
    # that is faster than the phantom of its track and class replaces it. A track
    # without phantom file has 10:39.99 in the table, so the first run always wins.
    a.label("phantom_promote")
    a.raw("FF 74 24 04", "push        dword ptr [esp+4]")
    a.call(FILE_CLOSE)
    a.raw("60", "pushad")
    a.call("tune_base")
    t_active()
    a.jcc_near("jne", "ch_promote")               # a challenge run is no record
    pic_base("promote_pc")
    a.call(GP_GET)
    a.raw("8B D8", "mov         ebx,eax")
    a.raw("8D B3 " + _le(PHANTOM_RUN), "lea         esi,[ebx+%08Xh]" % PHANTOM_RUN)
    table_entry("BC", "edi")
    a.raw("D9 46 58", "fld         dword ptr [esi+58h]")
    a.raw("D8 5F 58", "fcomp       dword ptr [edi+58h]")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("80 E4 45", "and         ah,45h")
    a.raw("80 FC 01", "cmp         ah,1")                 # strictly faster
    a.jcc_short("jne", "phantom_promote_done")
    phantom_path("promote_pc")
    a.raw("6A 00", "push        0")                       # replace an existing file
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    lea_eax("promote_pc", STR_NEW_PHANTOM)
    a.raw("50", "push        eax")
    call_import("promote_pc", IMP_COPYFILE)
    a.raw("83 C4 40", "add         esp,40h")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "phantom_promote_done")
    a.call("st_record")
    a.raw("B9 %s" % _le(PHANTOM_SIZE // 4), "mov         ecx,%s" % _imm(PHANTOM_SIZE // 4))
    a.raw("F3 A5", "rep movs    dword ptr es:[edi],dword ptr [esi]")   # the menus read the table, not the file
    a.label("phantom_promote_done")
    a.raw("61", "popad")
    a.raw("C2 04 00", "ret         4")

    # ... a challenge run (ebp = tune_T, inside the pushad above): a run faster than the
    # challenge's best time (or its first) becomes its phantom (ch_phantom_fmt) and CH_BEST; the
    # daily challenge of today also keeps it in DAILY_ENTRY, a saved one in the list file.
    a.label("ch_promote")
    a.call("st_challenge")
    disp = tdisp(CH_NEWBEST)
    a.raw("C7 85 %s 00 00 00 00" % _le(disp), "mov         dword ptr [ebp+%08Xh],0" % disp)
    t_mov("ebx", GP_POINTER)
    a.raw("8D B3 " + _le(PHANTOM_RUN), "lea         esi,[ebx+%08Xh]" % PHANTOM_RUN)
    t_mem("8B", 0, CH_BEST, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ch_promote_save")
    a.raw("D9 46 58", "fld         dword ptr [esi+58h]")
    t_mem("D8", 3, CH_BEST, "fcomp       dword ptr %s")
    a.raw("DF E0", "fnstsw      ax")
    a.raw("F6 C4 01", "test        ah,1")
    a.jcc_near("je", "phantom_promote_done")        # not faster than the best time
    a.label("ch_promote_save")
    a.raw("83 EC 40", "sub         esp,40h")
    a.call("ch_phantom_fmt")
    a.raw("50", "push        eax")
    a.raw("51", "push        ecx")
    a.raw("8D 44 24 08", "lea         eax,[esp+8]")
    a.raw("50", "push        eax")
    t_call_import(IMP_WSPRINTF)
    a.raw("83 C4 0C", "add         esp,0Ch")
    a.raw("6A 00", "push        0")                       # replace the file
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    t_lea("eax", STR_NEW_PHANTOM)
    a.raw("50", "push        eax")
    t_call_import(IMP_COPYFILE)
    a.raw("83 C4 40", "add         esp,40h")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_near("je", "phantom_promote_done")
    a.raw("8B 46 58", "mov         eax,dword ptr [esi+58h]")
    t_mem("89", 0, CH_BEST, "mov         dword ptr %s,eax")
    a.raw("C7 85 %s 01 00 00 00" % _le(tdisp(CH_NEWBEST)), "mov         dword ptr [ebp+%08Xh],1" % tdisp(CH_NEWBEST))
    t_mem("8B", 0, CH_DAY, "mov         eax,dword ptr %s")
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "ch_promote_list")
    a.call("ch_today")
    t_mem("3B", 0, CH_DAY, "cmp         eax,dword ptr %s")
    a.jcc_short("jne", "ch_promote_list")            # an earlier day's challenge: not the best of today
    a.raw("C7 83 %s %s" % (_le(DAILY_ENTRY), _le(DAILY_MAGIC)),
          "mov         dword ptr [ebx+%08Xh],%s" % (DAILY_ENTRY, _imm(DAILY_MAGIC)))
    a.raw("89 83 " + _le(DAILY_ENTRY + 4), "mov         dword ptr [ebx+%08Xh],eax" % (DAILY_ENTRY + 4))
    a.raw("8B 46 58", "mov         eax,dword ptr [esi+58h]")
    a.raw("89 83 " + _le(DAILY_ENTRY + 8), "mov         dword ptr [ebx+%08Xh],eax" % (DAILY_ENTRY + 8))
    a.label("ch_promote_list")
    disp = tdisp(CH_SAVED)
    a.raw("83 BD %s 00" % _le(disp), "cmp         dword ptr [ebp+%08Xh],0" % disp)
    a.jcc_near("jl", "phantom_promote_done")
    a.call("chl_set_best")
    a.jmp("phantom_promote_done")

    # A name was typed for a new time trial highscore (in place of the call that
    # stores the highscore; ecx = menu, [esp+4] = kart). Remember the name for the
    # phantoms of later runs. The phantom of this run is on disk already, without
    # it: write the name into new-phantom.mhk2, and into the track's phantom file
    # if that is this run and no mhk2_manager checksum covers its header.
    a.label("name_confirm")
    a.raw("60", "pushad")
    a.raw("8B F1", "mov         esi,ecx")
    pic_base("name_pc")
    a.call(GP_GET)
    a.raw("8B D8", "mov         ebx,eax")
    a.raw("83 BE 90 01 00 00 00", "cmp         dword ptr [esi+00000190h],0")   # an empty name: the stored one
    a.jcc_short("jne", "name_confirm_typed")
    a.call("name_prefill")
    a.label("name_confirm_typed")
    a.raw("83 7B 1C 00", "cmp         dword ptr [ebx+1Ch],0")        # time trial, not a duel
    a.jcc_near("jne", "name_confirm_done")
    a.raw("83 7C 24 24 00", "cmp         dword ptr [esp+24h],0")
    a.jcc_near("jne", "name_confirm_done")
    a.raw("8D 8E 7C 01 00 00", "lea         ecx,[esi+0000017Ch]")
    a.call(STR_CSTR)
    a.raw("8D BB " + _le(NAME_OFFSET), "lea         edi,[ebx+%08Xh]" % NAME_OFFSET)
    a.raw("33 C9", "xor         ecx,ecx")
    a.raw("89 0F", "mov         dword ptr [edi],ecx")
    for off in (4, 8, 12):
        a.raw("89 4F %02X" % off, "mov         dword ptr [edi+%s],ecx" % _imm(off))
    a.raw("6A %02X" % (PHANTOM_NAME_LEN + 1), "push        %s" % _imm(PHANTOM_NAME_LEN + 1))
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")
    call_import("name_pc", IMP_LSTRCPYN)                  # at most 12 characters, zero padded
    a.raw("C7 83 %s %s" % (_le(NAME_MARK_OFFSET), _le(NAME_MARK)),
          "mov         dword ptr [ebx+%08Xh],%s" % (NAME_MARK_OFFSET, _imm(NAME_MARK)))
    a.raw("8D B3 " + _le(PHANTOM_RUN), "lea         esi,[ebx+%08Xh]" % PHANTOM_RUN)
    a.raw("8B 43 74", "mov         eax,dword ptr [ebx+74h]")         # the time this highscore is for
    a.raw("3B 46 58", "cmp         eax,dword ptr [esi+58h]")         # ... is the run the header describes?
    a.jcc_near("jne", "name_confirm_done")
    stored_name_to("46", "esi")
    lea_eax("name_pc", STR_NEW_PHANTOM)
    a.call("stamp_file")
    table_entry("94", "edx")
    a.raw("83 7A 14 00", "cmp         dword ptr [edx+14h],0")        # mhk2_manager's checksum
    a.jcc_short("jne", "name_confirm_done")
    a.raw("B9 4C 00 00 00", "mov         ecx,4Ch")                   # track, class, character, four times
    a.label("name_confirm_same")
    a.raw("8B 04 0E", "mov         eax,dword ptr [esi+ecx]")
    a.raw("3B 04 0A", "cmp         eax,dword ptr [edx+ecx]")
    a.jcc_short("jne", "name_confirm_done")
    a.raw("83 C1 04", "add         ecx,4")
    a.raw("83 F9 68", "cmp         ecx,68h")
    a.jcc_short("jb", "name_confirm_same")
    stored_name_to("42", "edx")
    phantom_path("name_pc")
    a.raw("8B C4", "mov         eax,esp")
    a.call("stamp_file")
    a.raw("83 C4 40", "add         esp,40h")
    a.label("name_confirm_done")
    a.raw("61", "popad")
    a.jmp(HIGHSCORE_INSERT)

    # Write the stored name into bytes 8..19 of a phantom file.
    # eax = file name, ebx = GameParameters, ebp = name_pc.
    a.label("stamp_file")
    a.raw("57", "push        edi")
    a.raw("6A 00", "push        0")
    a.raw("68 80 00 00 00", "push        80h")
    a.raw("6A 03", "push        3")                       # the file must exist
    a.raw("6A 00", "push        0")
    a.raw("6A 01", "push        1")                       # others may read it meanwhile
    a.raw("68 00 00 00 40", "push        40000000h")      # write access
    a.raw("50", "push        eax")
    call_import("name_pc", IMP_CREATEFILE)
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_short("je", "stamp_file_done")
    a.raw("8B F8", "mov         edi,eax")
    a.raw("6A 00", "push        0")                       # from the start of the file
    a.raw("6A 00", "push        0")
    a.raw("6A %02X" % PHANTOM_NAME, "push        %s" % _imm(PHANTOM_NAME))
    a.raw("57", "push        edi")
    call_import("name_pc", IMP_SETFILEPOINTER)
    a.raw("6A 00", "push        0")                       # receives the number of bytes written
    a.raw("8B C4", "mov         eax,esp")
    a.raw("6A 00", "push        0")
    a.raw("50", "push        eax")
    a.raw("6A %02X" % PHANTOM_NAME_LEN, "push        %s" % _imm(PHANTOM_NAME_LEN))
    a.raw("8D 83 " + _le(NAME_OFFSET), "lea         eax,[ebx+%08Xh]" % NAME_OFFSET)
    a.raw("50", "push        eax")
    a.raw("57", "push        edi")
    call_import("name_pc", IMP_WRITEFILE)
    a.raw("58", "pop         eax")
    a.raw("57", "push        edi")
    call_import("name_pc", IMP_CLOSEHANDLE)
    a.label("stamp_file_done")
    a.raw("5F", "pop         edi")
    a.raw("C3", "ret")

    # Highscore lists: the phantom's row says "PHANTOM KART". Show the name from its
    # header instead if there is one (in place of the call that sets the row's name;
    # ecx = the row's name string, [esp+4] = "PHANTOM KART", edi = table index).
    a.label("phantom_row_name")
    a.raw("51", "push        ecx")
    a.call(GP_GET)
    a.raw("6B D7 6C", "imul        edx,edi,6Ch")
    disp = PHANTOM_TABLE + PHANTOM_NAME
    a.raw("8D 84 10 " + _le(disp), "lea         eax,[eax+edx+%08Xh]" % disp)
    a.raw("59", "pop         ecx")
    a.raw("83 78 44 00", "cmp         dword ptr [eax+44h],0")        # track 0: no phantom file for this row
    a.jcc_near("je", STR_ASSIGN)
    a.raw("80 38 00", "cmp         byte ptr [eax],0")
    a.jcc_near("je", STR_ASSIGN)
    a.raw("83 EC 2C", "sub         esp,2Ch")                         # 16 bytes of text, then a std::string
    a.raw("8B 10", "mov         edx,dword ptr [eax]")
    a.raw("89 14 24", "mov         dword ptr [esp],edx")
    a.raw("8B 50 04", "mov         edx,dword ptr [eax+4]")
    a.raw("89 54 24 04", "mov         dword ptr [esp+4],edx")
    a.raw("8B 50 08", "mov         edx,dword ptr [eax+8]")
    a.raw("89 54 24 08", "mov         dword ptr [esp+8],edx")
    a.raw("C6 44 24 0C 00", "mov         byte ptr [esp+0Ch],0")      # a 12 character name has no terminator
    a.raw("51", "push        ecx")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("8D 4C 24 18", "lea         ecx,[esp+18h]")
    a.call(STR_CTOR)
    a.raw("59", "pop         ecx")
    a.raw("8D 44 24 10", "lea         eax,[esp+10h]")
    a.raw("50", "push        eax")
    a.call(STR_ASSIGN)
    a.raw("8D 4C 24 10", "lea         ecx,[esp+10h]")
    a.call(STR_DTOR)
    a.raw("83 C4 2C", "add         esp,2Ch")
    a.raw("C2 04 00", "ret         4")

    # Startup, after the data files are mounted (in place of the call that loads
    # settings.dat): which data version is this? The game looks files up in the
    # newest mhk2-NN.dat first, so do the same for one that differs between the
    # versions, and let new phantom files say "V1.1" where it applies.
    a.label("version_detect")
    a.raw("60", "pushad")
    pic_base("version_pc")
    a.call(FILEMGR_GET)
    a.raw("8B F0", "mov         esi,eax")
    a.raw("8D 4E 04", "lea         ecx,[esi+4]")
    a.call(ARCHIVE_COUNT)
    a.raw("8B F8", "mov         edi,eax")
    a.label("version_next")
    a.raw("4F", "dec         edi")
    a.jcc_short("js", "version_done")
    a.raw("6B C7 54", "imul        eax,edi,54h")
    a.raw("03 46 08", "add         eax,dword ptr [esi+8]")
    disp = ebp_disp("version_pc", later("v11_file"))
    a.raw("8D 95 " + _le(disp), "lea         edx,[ebp+%08Xh]" % disp)
    a.raw("52", "push        edx")
    a.raw("50", "push        eax")
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ARCHIVE_FIND)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "version_next")
    a.raw("81 78 6C " + _le(V11_FILE_SIZE), "cmp         dword ptr [eax+6Ch],%s" % _imm(V11_FILE_SIZE))
    a.jcc_short("jne", "version_done")
    disp = ebp_disp("version_pc", VERSION_STRING + 3)
    a.raw("C6 85 %s 31" % _le(disp), "mov         byte ptr [ebp+%08Xh],31h" % disp)   # "V1.0" -> "V1.1"
    a.label("version_done")
    a.raw("61", "popad")
    a.jmp(SETTINGS_LOAD)

    # ZF = 1 when data\mhk2-00.dat (the first archive) has the V1.1 version of V11_FILE itself, as
    # the English game's has (user 2026-12-01): then V1.1 is always on. Keeps all registers.
    a.label("v11_builtin")
    a.raw("60", "pushad")
    pic_base("v11b_pc")
    a.call(FILEMGR_GET)
    a.raw("8B F0", "mov         esi,eax")
    a.raw("8D 4E 04", "lea         ecx,[esi+4]")
    a.call(ARCHIVE_COUNT)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "v11_builtin_no")
    disp = ebp_disp("v11b_pc", later("v11_file"))
    a.raw("8D 95 " + _le(disp), "lea         edx,[ebp+%08Xh]" % disp)
    a.raw("52", "push        edx")
    a.raw("FF 76 08", "push        dword ptr [esi+8]")                 # archive 0
    a.raw("8B CE", "mov         ecx,esi")
    a.call(ARCHIVE_FIND)
    a.raw("85 C0", "test        eax,eax")
    a.jcc_short("je", "v11_builtin_no")
    a.raw("81 78 6C " + _le(V11_FILE_SIZE), "cmp         dword ptr [eax+6Ch],%s" % _imm(V11_FILE_SIZE))
    a.raw("61", "popad")
    a.raw("C3", "ret")
    a.label("v11_builtin_no")
    a.raw("33 C0", "xor         eax,eax")
    a.raw("40", "inc         eax")                                    # ZF = 0
    a.raw("61", "popad")
    a.raw("C3", "ret")

    # Startup, the loop that mounts data\mhk2-00.dat .. mhk2-99.dat (edi = the number, eax = the
    # FileManager): mhk2-01.dat only while the switch "V1.1-Daten" is on. settings.dat is not
    # loaded yet, so read the switch's dword from the file (no file: off). V1.1 built into
    # mhk2-00.dat: always (for the one file it lacks there).
    a.label("v11_mount")
    a.raw("83 FF %02X" % V11_ARCHIVE, "cmp         edi,%s" % _imm(V11_ARCHIVE))
    a.jcc_short("jne", "v11_mount_go")
    a.call("v11_builtin")
    a.jcc_short("je", "v11_mount_go")
    a.raw("60", "pushad")
    pic_base("v11_pc")
    a.raw("6A 00", "push        0")                       # the dword read
    a.raw("6A 00", "push        0")                       # the number of bytes read
    a.raw("6A 00", "push        0")
    a.raw("68 80 00 00 00", "push        80h")
    a.raw("6A 03", "push        3")                       # the file must exist
    a.raw("6A 00", "push        0")
    a.raw("6A 03", "push        3")                       # others may read and write it meanwhile
    a.raw("68 00 00 00 80", "push        80000000h")      # read access
    lea_eax("v11_pc", 0x00595DBC)                         # "settings.dat"
    a.raw("50", "push        eax")
    call_import("v11_pc", IMP_CREATEFILE)
    a.raw("83 F8 FF", "cmp         eax,0FFFFFFFFh")
    a.jcc_short("je", "v11_mount_read")
    a.raw("8B F0", "mov         esi,eax")
    a.raw("6A 00", "push        0")                       # from the start of the file
    a.raw("6A 00", "push        0")
    a.raw("68 " + _le(V11_MARK - 4), "push        %s" % _imm(V11_MARK - 4))   # file = object without its vtable pointer
    a.raw("56", "push        esi")
    call_import("v11_pc", IMP_SETFILEPOINTER)
    a.raw("6A 00", "push        0")
    a.raw("8D 44 24 04", "lea         eax,[esp+4]")
    a.raw("50", "push        eax")
    a.raw("6A 04", "push        4")
    a.raw("8D 44 24 10", "lea         eax,[esp+10h]")
    a.raw("50", "push        eax")
    a.raw("56", "push        esi")
    call_import("v11_pc", IMP_READFILE)
    a.raw("56", "push        esi")
    call_import("v11_pc", IMP_CLOSEHANDLE)
    a.label("v11_mount_read")
    a.raw("8B 44 24 04", "mov         eax,dword ptr [esp+4]")
    a.raw("83 C4 08", "add         esp,8")
    a.raw("3D " + _le(V11_MAGIC), "cmp         eax,%s" % _imm(V11_MAGIC))
    a.raw("61", "popad")
    a.jcc_near("jne", V11_SKIP)
    a.label("v11_mount_go")
    a.raw("8D 4C 24 28", "lea         ecx,[esp+28h]")   # displaced
    a.raw("8B D8", "mov         ebx,eax")               # displaced
    a.jmp(V11_MOUNT_HOOK + 6)

    # -- data (kept behind the code) -------------------------------------------
    a.label("class_factor_table")
    a.data(struct.pack("<5f", 0.9, 1.1, 1.3, *factors), "float 0.9, 1.1, 1.3, %g, %g" % tuple(factors))
    a.label("class_pull_table")
    a.data(struct.pack("<5f", 1.0, 1.0, 1.0, *pulls), "float 1, 1, 1, %g, %g" % tuple(pulls))
    a.label("ai_item_rate")
    a.data(struct.pack("<f", AI_ITEM_UPDATES / 60.0), "float %g: the game's 800 updates, in seconds at 60 FPS" % (AI_ITEM_UPDATES / 60.0))
    a.label("opp_class_tempo")
    a.data(struct.pack("<6b", *OPP_CLASS_TEMPO) + b"\0\0",
           "\"Tempo\" of the computer karts at \"Standard\", per class in percent: %d, %d, %d, %d, %d, %d" % OPP_CLASS_TEMPO)
    # The throttle sense (ai_thr): the marker, then three switches and five floats; test tools
    # (thr_params.py) find them by the marker and change them while a game runs
    a.data(b"THRO", "data marker \"THRO\"")
    for name, value in (("thr_on", THR_ON), ("thr_air", THR_AIR), ("thr_wheelie", THR_WHEELIE),
                        ("thr_flip", THR_FLIP)):
        a.label(name)
        a.data(struct.pack("<i", value), "%s %d" % (name, value))
    for name, value in (("thr_vf", THR_VF), ("thr_t0", THR_T0), ("thr_pz", THR_PZ), ("thr_pw", THR_PZ - THR_PS),
                        ("thr_vslope", THR_VSLOPE), ("thr_uy", THR_UY), ("thr_tu", THR_TU), ("thr_pmin", THR_PMIN)):
        a.label(name)
        a.data(struct.pack("<f", value), "float %s %g" % (name, value))
    a.label("opp_speed_k")
    a.data(struct.pack("<f", OPP_SPEED_K / 100.0), "float: OPP_SPEED_K / 100 (top speed of the computer karts per percent of Tempo above 100)")
    a.label("hundredth")
    a.data(struct.pack("<f", 0.01), "float 0.01")
    a.label("stock_gravity")
    a.data(struct.pack("<f", STOCK_GRAVITY_Y), "float %g: the world's gravity" % STOCK_GRAVITY_Y)
    a.label("downforce_speed")
    a.data(struct.pack("<2f", DOWNFORCE_SPEED, DOWNFORCE_SPEED_AIR),
           "float %g, %g: where the downforce of the tuning class stops growing, on the ground and in the air" % (DOWNFORCE_SPEED, DOWNFORCE_SPEED_AIR))
    a.label("top_consts")
    a.data(struct.pack("<%df" % len(TOP_CONSTS), *(top_const(n) for n in TOP_CONSTS)),
           "top speed: " + ", ".join("%s %g" % (n, top_const(n)) for n in TOP_CONSTS))
    a.label("hud_speed_y")
    a.data(struct.pack("<2f", *HUD_SPEED_Y), "float %g, %g: y of the speed in the race without / with the position" % HUD_SPEED_Y)
    a.label("ch_band")
    a.data(struct.pack("<f", CH_BAND), "float %g: challenge, finish band on the minimap" % CH_BAND)
    a.label("ch_one")
    a.data(struct.pack("<f", 1.0), "float 1")
    a.label("item_k_max")
    a.data(struct.pack("<f", ITEM_K_MAX), "float %g: the items' speed factor at most (issue #42)" % ITEM_K_MAX)
    a.label("item_vals")                          # 150 cc, 200 cc, 250 cc as dwords, for tune_top
    for name, vals in TUNE_PRESETS[2:5]:
        a.data(struct.pack("<8i", *vals), "dword %s: %s" % (", ".join(map(str, vals)), name))
    a.label("ch_half")
    a.data(struct.pack("<f", 0.5), "float 0.5")
    a.label("ch_mhalf")
    a.data(struct.pack("<f", -0.5), "float -0.5")
    a.label("ch_no_file")
    a.data(b"\0", "empty string: the ghost of a random challenge")
    a.label("st_table")
    tab = b""
    for k, (key, thr) in enumerate(ACHIEVEMENTS):
        if thr:
            field, value = thr
            is_float = "%s f" % field in ST_FIELDS
            tab += struct.pack("<II", k, ST[field]) + (struct.pack("<f", value) if is_float else struct.pack("<i", value)) \
                + struct.pack("<I", 1 if is_float else 0)
    a.data(tab + struct.pack("<i", -1), "stats: achievement, field, threshold, float? (the achievements with a threshold)")
    for label, value, what in (("pu_age", PU_AGE, "a PU_TAB entry is free again after"),
                               ("pu_sniper", PU_SNIPER_M, "Scharfschütze: metres the ball flew"),
                               ("pu_escape", PU_ESCAPE_M, "Entkommen: metres from player 1"),
                               ("rep_delay", REP_DELAY, "held arrow keys: the first repeat after (s)"),
                               ("rep_rate", REP_RATE, "held arrow keys: then every (s)"),
                               ("pu_xfield_s", PU_XFIELD_S, "Rückspiegel: seconds"),
                               ("pu_hole_s", PU_HOLE_S, "Volltreffer: seconds"),
                               ("pu_fake_m2", PU_FAKE_M ** 2, "Täuschung: square of the metres")):
        a.label(label)
        a.data(struct.pack("<f", value), "float %g: %s" % (value, what))
    a.label("ach_order")
    a.data(bytes(ACH[key] for key in ACH_ORDER), "the page of achievements: the achievement of each position (ACH_ORDER)")
    a.label("ach_remap")
    a.data(ACH_REMAP, "achievements: the bit of a 1.12 save each one keeps (FFh: none)")
    a.label("box_first")
    firsts = [sum(len(g) for g in BOX_GROUPS[:t]) for t in range(len(BOX_GROUPS))]
    a.data(bytes(firsts), "Geschenkesammler: the first group of each track in box_tab")
    a.label("box_counts")
    a.data(bytes(len(g) for g in BOX_GROUPS), "Geschenkesammler: the groups of each track")
    a.label("box_tab")
    a.data(b"".join(struct.pack("<3f", x, z, r * r) for g in BOX_GROUPS for x, z, r in g),
           "Geschenkesammler: x, z, radius squared of each group of item boxes (BOX_GROUPS)")
    a.label("ach_remap3")
    a.data(ACH_REMAP3, "achievements: the bit of a save of the 1.13 work up to 2026-12-03 each one keeps (FFh: none)")
    for label, value, what in (("st_kmh250", 250 / 3.6, "250 km/h: units/s"),
                               ("st_rise", TOP_RISE, "top speeds: the most they rise per second (RT_VTOP)"),
                               ("ram_m2", RAM_M ** 2, "Platz da!: square of the metres"),
                               ("ram_s", RAM_S, "Platz da!: seconds from the touch"),
                               ("photo_s", PHOTO_S, "Turbofinish: seconds before the finish")):
        a.label(label)
        a.data(struct.pack("<f", value), "float %g: %s" % (value, what))
    a.label("ach_prog")
    tab = b""
    for key, thr in ACHIEVEMENTS:
        if thr:
            field, value = thr
            is_float = "%s f" % field in ST_FIELDS
            factor, unit = ACH_PROGRESS.get(field, (1.0, 0))
            tab += struct.pack("<IfiI", ST[field] | (1 << 31 if is_float else 0), factor,
                               int(round(value * factor)), TXT_ACH_PROG0 + unit)
        else:
            tab += bytes(16)
    a.data(tab, "achievements: field (bit 31: float), factor, target, text of the progress (0: none)")
    a.label("st_quarter")
    a.data(struct.pack("<f", 0.25), "float 0.25: the longest step the stats take")
    a.label("st_ten")
    a.data(struct.pack("<f", 10.0), "float 10: the shortest race with a mean speed")
    a.label("st_pop_y")
    a.data(struct.pack("<f", ST_POP_Y), "float %g: the y of the popup (times the HUD's y scale)" % ST_POP_Y)
    a.label("st_pop_y2")
    a.data(struct.pack("<f", ST_POP_Y_2P), "float %g: ... in a two-player race" % ST_POP_Y_2P)
    # the debug display (dbg_hud)
    dbg_texts = {}
    for line in dbg_lines():
        for f in line:
            if f[0] not in dbg_texts:
                dbg_texts[f[0]] = "dbg_s%d" % len(dbg_texts)
                a.label(dbg_texts[f[0]])
                a.data(f[0].encode("ascii") + b"\0", "debug display: " + f[0])
    a.label("dbg_prefix")
    a.data(b"<scale %g>\0" % DBG_SCALE, "debug display: start of a line")
    a.label("dbg_suffix")
    a.data(b"</scale>\0", "debug display: end of a line")
    a.label("dbg_plus")
    a.data(b"\0", "debug display: no sign")
    a.label("dbg_minus")
    a.data(b"-\0", "debug display: sign")
    a.label("dbg_fmt_int")
    a.data(b"%d\0\0%X\0\0", "debug display: an integer (4 bytes per type)")
    a.label("dbg_fmt_dec")
    for dec in range(5):
        a.data((b"%s%d" + (b".%%0%dd" % dec if dec else b"")).ljust(16, b"\0"), "debug display: a float with %d decimals" % dec)
    a.label("dbg_pow_f")
    a.data(struct.pack("<5f", 1, 10, 100, 1000, 10000), "float 1, 10, 100, 1000, 10000")
    a.label("dbg_pow_i")
    a.data(struct.pack("<5I", 1, 10, 100, 1000, 10000), "dword 1, 10, 100, 1000, 10000")
    a.label("dbg_y0")
    a.data(struct.pack("<f", DBG_Y0), "float %g: the y of the debug display's first line" % DBG_Y0)
    a.label("dbg_dy")
    a.data(struct.pack("<f", DBG_DY), "float %g: the step between its lines" % DBG_DY)
    a.label("dbg_table")
    tab = b""
    for line in dbg_lines():
        for text, kind, off, typ, dec, factor, x in line:
            if kind == DBG_K_T:
                off = tdisp(off)
            tab += struct.pack("<IBBBxIff", tdisp(dbg_texts[text]), kind, typ, dec, off & 0xFFFFFFFF, factor, x)
        tab += struct.pack("<IBBBxIff", 0, DBG_EOL, 0, 0, 0, 0.0, 0.0)
    tab += struct.pack("<IBBBxIff", 0, DBG_END, 0, 0, 0, 0.0, 0.0)
    assert len(tab) % DBG_FIELD == 0
    a.data(tab, "debug display: text, base, type, decimals, offset, factor, x (%d bytes per field)" % DBG_FIELD)
    a.label("ch_fin_y")
    a.data(struct.pack("<f", CH_FIN_Y), "float %g: the y of the medal at the finish (times the HUD's y scale)" % CH_FIN_Y)
    for label, colour in (("st_gold", "255 210 60 255"), ("st_white", "230 230 230 255"), ("st_grey", "130 130 130 255")):
        a.label(label)
        a.data(colour.encode() + b"\0", "colour " + colour)
    a.label("chl_file")
    a.data(STR_CHL_FILE.encode() + b"\0", "the list of saved challenges")
    a.label("ch_chal_fmt")
    a.data(STR_CHAL_FMT.encode() + b"\0", "the phantom of a saved random challenge")
    a.label("ch_chal_cur")
    a.data(STR_CHAL_CUR.encode() + b"\0", "the phantom of the random challenge drawn last")
    a.label("chl_delete_file")
    a.data(b"DeleteFileA\0", "DeleteFileA")
    a.label("ph_preset_fmt")
    a.data(PH_PRESET_FMT.encode() + bytes(1), "the phantom of a preset: " + PH_PRESET_FMT.replace("\\", "\\\\"))
    a.label("ph_slugs")
    a.data(b"".join(x.encode().ljust(PH_SLUG_LEN, bytes(1)) for x in PH_SLUGS), "the presets' names in their phantom files")
    a.label("ch_daily_fmt")
    a.data(STR_DAILY_FMT.encode() + b"\0", "the phantom of the day: " + STR_DAILY_FMT.replace("\\", "\\\\"))
    a.label("ch_milli")
    a.data(struct.pack("<f", 0.001), "float 0.001")
    a.label("ch_hundred")
    a.data(struct.pack("<f", 100.0), "float 100")
    a.label("ch_len_min")
    a.data(struct.pack("<2f", CH_LEN_MIN, CH_LEN_MAX), "float %g, %g: a challenge's share of the path" % (CH_LEN_MIN, CH_LEN_MAX))
    a.label("ch_paths")
    a.data(struct.pack("<8f", *CH_PATHS), "float: path length of the eight tracks")
    a.label("ch_sets")
    a.data(b"".join(struct.pack("<8H", *vals) for vals in challenge_sets()),
           "the %d sets of tuning values of the challenges, 8 words each" % CH_SET_COUNT)
    a.label("ch_n64")
    a.data(struct.pack("<f", 64.0), "float 64")
    a.label("ch_medal_up")
    a.data(struct.pack("<f", CH_MEDAL_UP), "float %g: a medal of n hundredths is n.99, see CH_MEDAL_UP" % CH_MEDAL_UP)
    for k, c in enumerate(CH_MEDAL_COLORS):
        a.label("ch_tag%d" % k)
        a.data(("<color %s>" % c).encode() + b"\0", "the colour tag of %s" % ("gold", "silver", "bronze")[k])
    a.label("ch_tag_close")
    a.data(b"</color>\0", "the closing colour tag")
    a.label("ch_tag_none")
    a.data(b"\0", "no tag")
    a.label("ch_medal_factors")
    a.data(struct.pack("<3f", *CH_MEDAL_FACTORS), "float %g, %g, %g: gold, silver, bronze on the reference time" % CH_MEDAL_FACTORS)
    a.label("ch_pace_pair")
    a.data(b"".join(struct.pack("<%df" % CH_SET_COUNT, *laps) for laps in CH_PACE_PAIR),
           "float: medals, lap time per track and tuning set, 64 per track")
    a.label("ch_pair_out")
    a.data(struct.pack("<8Q", *CH_PAIR_OUT), "the sets the draw skips, 64 bits per track (bit = set)")
    a.label("ch_pace_loss")
    a.data(struct.pack("<%df" % CH_SET_COUNT, *CH_PACE_LOSS), "float: medals, standing start per tuning set")
    a.label("ch_pace_char")
    a.data(struct.pack("<7f", *CH_PACE_CHAR), "float: medals, factor per character")
    a.label("ch_cum_tab")
    a.data(b"".join(struct.pack("<65f", *cum) for cum in challenge_pace_cum()),
           "float: medals, share of the lap time up to each 1/64 of the path, 65 per track")
    a.label("top_chars")
    a.data(b"".join(struct.pack("<2f", m, TOP_K * gd) for m, gd in TOP_CHARS),
           "top speed: mass and rpm per unit/s in top gear of the seven characters")
    a.label("tune_rows")
    a.data(b"".join(struct.pack("<4h", *row) for row in TUNE_ROWS + (NEW_ROW,)),
           "tuning rows: minimum, maximum, step, default (the last: the second row of Gegner)")
    a.label("hs_bases")
    a.data(bytes(HS_BASES), "highscore lists of the presets from Rakete on: the first entry (class * 64 + track)")
    a.label("hsv_since")
    a.data(b"".join(struct.pack("<I", 0xFFFFFF if HSV_ALL else hsv_key(HSV_LISTS[k]) if k in HSV_LISTS else 0)
                    for k in range(HS_OTHER + 1)),
           "highscore lists: an entry set before this version is old (HSV_LISTS, hsv_key; 0 = never)")
    a.label("hsv_fmt_grey")
    a.data(HSV_GREY.encode() + bytes(1), "an old entry's strings")
    a.label("hsv_fmt_rel")
    a.data(HSV_FMT_REL.encode() + bytes(1), "a row's name with the version of a release")
    a.label("hsv_fmt_pre")
    a.data(HSV_FMT_PRE.encode() + bytes(1), "... of a pre version")
    a.label("hs_order")
    a.data(bytes(HS_ORDER), "highscore browser: the order of the time trial lists (classes 6..: presets)")
    a.label("ch_order")
    a.data(bytes(CH_ORDER), "highscore browser: the order of the championship lists")
    a.label("ach_tuning_mask")
    a.data(struct.pack("<Q", ACH_TUNING_MASK), "the achievements hidden while the tuning class is locked")
    a.label("pick_tab")
    a.data(b"".join(struct.pack("<BBH", p, c, y if c else 0) for p, c, y in PICK_ENTRIES),
           "tuning page: per entry its preset (FFh Geändert), column and y (the own column counts)")
    a.label("pick_x")
    a.data(struct.pack("<%df" % len(PICK_X), *PICK_X), "tuning page: the columns' x")
    a.label("pick_nav")
    a.data(pick_nav(), "tuning page: the item up, down, left, right of each item (FEh: the entry selected last)")
    a.label("tune_presets")
    a.data(b"".join(struct.pack("<%dh" % PRESET_VALUES, *vals) for _, vals in TUNE_PRESETS),
           "tuning presets: the eight values of " + ", ".join(name for name, _ in TUNE_PRESETS))
    tab = limit_table()
    a.label("tune_limit_rows")
    rows, off = b"", 0
    for steps in tab:
        rows += struct.pack("<2H", len(steps) - 1, off)
        off += len(steps) * len(LIMIT_CHANNELS)
    a.data(rows, "Am Limit: per row the last grid step and the offset of its block in tune_limit_tab")
    a.label("tune_limit_tab")
    a.data(b"".join(struct.pack("<%db" % len(LIMIT_CHANNELS), *pts) for steps in tab for pts in steps),
           "Am Limit: points of %s per grid step of every row" % ", ".join(LIMIT_CHANNELS))
    a.label("tune_info_texts")
    a.data(struct.pack("<%dH" % len(TXT_INFO), *TXT_INFO), "text ids of the explanations of rows 1..10")
    a.label("tune_apply_table")
    a.data(b"".join(struct.pack("<BH", n, off) for n, off in TUNE_APPLY) + b"\0",
           "tuning: value number and the car field it scales")
    for label, text in (("upd_kernel32", "kernel32.dll"), ("upd_create_thread", "CreateThread"),
                        ("upd_agent", UPD_AGENT), ("upd_host", UPD_HOST), ("upd_get", "GET"),
                        ("upd_path", UPD_PATH), ("upd_pattern", UPD_PATTERN), ("upd_open", "open"),
                        ("upd_url", UPD_URL)):
        a.label(label)
        a.data(text.encode() + b"\0", "update check: " + text)
    a.data(UPD_TEST_MARK, "update check: the mark of the switch below (test builds set it to 0)")
    a.label("upd_enabled")
    a.data(b"\1", "update check: 1 = ask GitHub")
    signature = SIGNATURE_PREFIX + b" " + (version or PATCH_VERSION).encode() + b"\0"
    a.data(signature, "signature")
    a.label("v11_file")
    a.data(V11_FILE, "a file that differs between the data versions")

    code, listing = a.finish()
    if a.labels != known:
        return build_payload(base, factors, pulls, dict(a.labels), version)   # second pass: forward references are known now
    assert len(code) <= SECTION_SIZE
    return code, listing, a.labels


def site_patches(labels):
    """(va, original bytes, new bytes, description) for everything outside the new section."""
    L = labels
    P = []

    def rel(op, va, target):
        return bytes([op]) + struct.pack("<i", target - (va + 5))

    def call(va, orig_hex, label, what):
        orig = bytes.fromhex(orig_hex)
        new = rel(0xE8, va, L[label]) + b"\x90" * (len(orig) - 5)
        P.append((va, orig, new, what))

    def jump(va, orig_hex, label, what):
        orig = bytes.fromhex(orig_hex)
        new = rel(0xE9, va, L[label]) + b"\x90" * (len(orig) - 5)
        P.append((va, orig, new, what))

    def retarget(va, old_target, label, what):
        P.append((va, rel(0xE8, va, old_target), rel(0xE8, va, L[label]), what))

    # the time trial browser's "Lade Phantom Kart" (online, dead): AddLabel in place of AddButton
    # (same arguments), so a grey label the keys skip (text TXT_PH_LOAD)
    P.append((0x0041C17A, rel(0xE8, 0x0041C17A, ADD_BUTTON), rel(0xE8, 0x0041C17A, ADD_LABEL),
              "highscore browser: 'Lade Phantom Kart' a label (online, dead)"))

    def data(va, orig_hex, new_hex, what):
        P.append((va, bytes.fromhex(orig_hex), bytes.fromhex(new_hex), what))

    # record table slots
    call(0x004099A4, "C1 E7 06 03 FD", "hs_edi_ebp", "race start: phantom header slot")
    call(0x00412C59, "89 94 B7 A0 00 00 00", "hsv_tt_store", "time trial highscore: the version with the character")
    call(0x00412E8F, "8B 44 BB 58 89 44 B5 78", "hsv_ch_store", "championship highscore: the version with the character")
    call(0x0041C99D, "8B 84 8A D4 02 00 00", "hsv_char_browser", "highscore browser: best lap's character, byte 0")
    call(0x004209A5, "8B 8C B8 D4 02 00 00", "hsv_char_rows", "highscore rows: the character, byte 0")
    call(0x00423D36, "8B 94 8D D4 02 00 00", "hsv_char_result", "result list: best lap's character, byte 0")
    call(0x00420F4D, "8B 57 64 8B 4C 24 14", "hsv_char_champ", "championship rows: the character, byte 0")
    retarget(0x004208F1, 0x00494E70, "hsv_tt_name", "highscore rows: the name, with the version (HSV_LISTS)")
    retarget(0x00420E68, 0x00494E70, "hsv_ch_name", "championship rows: the name, with the version (HSV_LISTS)")
    call(0x00420A11, "8B 4C 24 14 38 9C 39 98 01 00 00", "hsv_tt_grey", "highscore rows: an old entry in grey (HSV_LISTS)")
    call(0x00420FAA, "8B 44 24 10 8B 4C 24 18", "hsv_ch_grey", "championship rows: an old entry in grey (HSV_LISTS)")
    retarget(0x00412F74, STR_FORMAT, "ph_scan_fmt", "phantom scan: the presets' file names")
    retarget(0x0040C41B, STR_FORMAT, "ph_import_fmt", "phantom import: a preset's phantom to its file")
    call(0x00412A9E, "C1 E2 06 03 D6", "hs_edx_esi", "time trial: is new highscore")
    call(0x00412B0B, "C1 E1 06 03 D1", "hs_ecx_into_edx", "time trial: insert highscore")
    call(0x0041C788, "C1 E1 06 03 CA", "hs_ecx_edx", "highscore browser: best lap")
    call(0x0041C816, "C1 E2 06 03 D1", "hs_edx_ecx", "highscore browser: best lap holder")
    call(0x0041C976, "C1 E1 06 03 CA", "hs_ecx_edx", "highscore browser: character")
    call(0x00420817, "C1 E2 06 8D 3C 02", "hs_edx_eax_to_edi", "time trial highscore rows")
    call(0x00423B2F, "C1 E2 06 03 D0", "hs_edx_eax", "result page: best lap")
    call(0x00423BCE, "C1 E0 06 03 C1", "hs_eax_ecx", "result page: best lap holder")
    call(0x00423D2C, "C1 E1 06 03 CA", "hs_ecx_edx", "result page: character")
    call(0x00412D0F, "8D 04 80 8D 0C 81", "champ_index_ecx", "championship: is new highscore")
    call(0x00412D9B, "69 C9 8C 00 00 00", "champ_offset_ecx", "championship: insert highscore")
    call(0x00420DDA, "69 D2 8C 00 00 00", "champ_offset_edx", "championship highscore rows")

    # AI tables / engine sound / physics
    retarget(0x0043A504, LS_GET, "ai_class_clamp", "AI speed factors: clamp class")
    retarget(0x0043A5BB, LS_GET, "ai_class_clamp", "AI target ranking: clamp class")
    call(0x0043A5CA, "D8 4C 90 54 8B 46 10", "ai_throttle", "AI throttle: 200 cc, 250 cc and 'Gegner' catch up")
    call(0x0043AB69, "D9 44 24 20 D8 B6 BC 00 00 00", "ai_thr", "AI throttle sense: no wheelies, no gas in the air")
    call(0x0043A5E5, "68 20 03 00 00 E8 E1 7C 05 00 83 C4 04", "ai_item_chance",
         "AI fires its power-up with the same chance per second at any frame rate")
    jump(GEO_HOOK, GEO_HOOK_ORIG, "geo_ai", "AI: corner speed from the track's centre line (geometric driver)")
    jump(GEO_LINE_HOOK, GEO_LINE_ORIG, "geo_line", "AI path planner: a line to the inside of the bends")
    jump(CHAMP_RECT_HOOK, CHAMP_RECT_ORIG, "champ_rect", "championship page: the picture on the left while the page has 'Gegner'")
    jump(0x0043996A, "D9 5C 24 54 D9 44 24 50", "geo_obst",
         "AI path planner: a larger obstacle box for a slow kart ahead (learned driver; off by default)")
    jump(0x0043A708, "8B 4E 10 8B 81 D0 02 00 00", "geo_watch",
         "AI: a kart without progress for 5 s goes back to the road (200 cc, 250 cc, tuning class)")
    data(0x0040976D, "68 C0 00 00 00", "68 CC 00 00 00", "AI controller: 12 bytes more (the watch's place and time, the time on its back)")
    jump(0x0042FC14, "8B 44 BC 18 53", "engine_sound", "engine sample selection")
    jump(0x00437724, "8B 40 10 3B C3", "class_factor", "class factor table")
    call(0x0043F7F4, "D8 8F 68 02 00 00", "pull_mul", "drive torque: pull of the class")
    call(0x0043FAFF, "D8 8F 68 02 00 00", "pull_mul", "traction limit: pull of the class")
    call(0x0043F7A1, "D8 B7 6C 02 00 00", "speed_div", "engine speed: Tempo above 100 % raises the computer karts' top speed")
    call(0x0043FCE0, "D9 87 64 02 00 00", "downforce_cap", "downforce: limited in the tuning class")

    # phantom header scan
    jump(0x0041304E, "83 F8 40 C7 44 24 34 0F 00 00 00", "phantom_inner_limit", "phantom scan: slots per class")
    jump(0x0041306B, "83 F9 03 8B D7 0F 8C E2 FE FF FF", "phantom_outer_next", "phantom scan: fourth to sixth class")

    # engine class menu: two more entries, so the rows move closer to the top
    def push_imm(va, old, new, what):
        data(va, "68 " + _le(old), "68 " + _le(new), "engine menu: " + what)

    jump(0x0041B3F4, "53 8D 84 24 E8 08 00 00", "engine_menu_item", "engine menu: add the 200 cc, 250 cc and tuning entries")
    push_imm(0x0041B3FC, 0x14F, TXT_BACK, "'Zurück' comes from the patch's text %d (335 is '200 cc' now)" % TXT_BACK)
    push_imm(0x0041B448, 0x150, TXT_HINT, "the hint comes from text 342 (336 and 337 are class names now)")
    push_imm(0x0041B0ED, 200, MENU_Y_HEADING, "heading")
    push_imm(0x0041B48D, 240, MENU_Y_TOP_LINE, "upper separator")
    push_imm(0x0041B13C, 260, MENU_Y_CLASSES[0], "50 cc")
    push_imm(0x0041B19C, 300, MENU_Y_CLASSES[1], "100 cc")
    push_imm(0x0041B255, 300, MENU_Y_CLASSES[1], "100 cc, locked")
    push_imm(0x0041B2DC, 340, MENU_Y_CLASSES[2], "150 cc")
    push_imm(0x0041B395, 340, MENU_Y_CLASSES[2], "150 cc, locked")
    push_imm(0x0041B49A, 400, MENU_Y_LINE, "lower separator")
    push_imm(0x0041B45A, 430, MENU_Y_HINT, "hint text")
    push_imm(0x0041B40E, 520, MENU_Y_BACK, "'Zurück'")
    data(0x0041E1EF, "83 F8 03", "83 F8 06", "engine menu: items 1..6 select a class")
    data(0x0041E1F4, "83 F8 04", "83 F8 07", "engine menu: item 7 is 'back'")

    # tuning class: its own page between the class menu and the character menu, and the kart values
    retarget(0x0041E233, PAGE_SET, "class_selected", "engine menu: 'Tuning' opens the tuning page")
    retarget(0x00413E20, PAGE_BUILD_LAST, "page_build", "menu: builder of the tuning page")
    jump(INPUT_READ, "51 53 55 56 57", "read_hook", "input: held menu arrow keys repeat")
    retarget(KB_UPDATE_CALL, KB_UPDATE, "kb_sync", "input: no key press from the loading (first frames)")
    retarget(MOUSE_UPDATE_CALL, MOUSE_UPDATE, "mouse_sync", "input: no mouse click from the loading (first frames)")
    jump(SND_HOOK, SND_ORIG, "snd_hook", "sound: count the menu's click and toggle sounds")
    retarget(0x004149B2, OPTIONS_UPDATE, "nav_first", "menu: left / right on buttons, read before every page input")
    retarget(0x004149EA, PAGE_UPDATE_MAIN, "nav_wrap", "menu: input of the tuning page and the own presets, left / right on buttons")
    retarget(0x004149CC, RESULT_UPDATE, "result_update", "menu: the name page renames an own preset")
    retarget(0x00421DA7, STRCHR, "name_char", "menu: the name page takes only digits for a seed")
    retarget(0x00437772, CAR_REBUILD, "tune_apply", "kart values of the tuning class")
    retarget(0x00409048, PHYS_INIT, "world_gravity", "race start: gravity of the tuning class")

    # winning championship 2 in 150 cc unlocks 200 cc, in 200 cc 250 cc, in 250 cc the tuning class
    data(0x00414571, "83 FF 02", "83 FF 05", "unlock chain: 200 cc, 250 cc and the tuning class")
    call(0x0041457A, "81 C7 48 02 00 00", "unlock_class_text", "unlock message for the tuning class")
    call(0x00414540, "81 C7 44 02 00 00", "unlock_text", "unlock message for championship 2 in 250 cc")
    # "Alles freigeschaltet": the class menu and the track lock (Meisterschaft 2, tracks 5-8) read
    # the progress through the switch; the unlock chain above keeps the real one
    call(0x0041B173, "8B 88 08 FD 00 00", "unlock_level", "class menu: 100 cc row reads the switch")
    call(0x0041B2B9, "83 B8 08 FD 00 00 02", "unlock_cmp2", "class menu: 150 cc row reads the switch")
    call(0x00413110, "85 90 0C FD 00 00", "unlock_test", "track lock: open while the switch is on")

    # highscore browser: the class row steps through the time trial lists (the presets' lists of
    # the tuning class included) or the championship lists, without the tuning class while locked
    NEXT = "8B 86 AC 01 00 00 40 99 B9 03 00 00 00 F7 F9 89 96 AC 01 00 00"       # class + 1 mod 3
    PREV = "8B 86 AC 01 00 00 83 C0 02 99 B9 03 00 00 00 F7 F9 89 96 AC 01 00 00"  # class + 2 mod 3
    jump(0x0041ED40, NEXT, "hsb_tt_click_next", "highscore browser: click on the class row's right arrow")
    jump(0x0041ED88, "8B 86 AC 01 00 00 83 C0 02 EB B4", "hsb_tt_click_prev",
         "highscore browser: click on the class row's left arrow")
    jump(0x0041EEAF, PREV, "hsb_tt_left", "highscore browser: left on the class row")
    jump(0x0041EF68, NEXT, "hsb_tt_right", "highscore browser: right on the class row")
    jump(0x0041F09C, NEXT, "hsb_ch_click_next", "championship lists: click on the class row's right arrow")
    jump(0x0041F0D4, PREV, "hsb_ch_click_prev", "championship lists: click on the class row's left arrow")
    jump(0x0041F1D2, PREV, "hsb_ch_left", "championship lists: left on the class row")
    jump(0x0041F28B, "8B 86 AC 01 00 00 40 99 B9 03 00 00 00 F7 F9 6A 1A 8B CE 89 96 AC 01 00 00",
         "hsb_ch_right", "championship lists: right on the class row")
    P.append((0x0041C0B7, bytes.fromhex("8B 86 AC 01 00 00 33 DB 53 05 4C 01 00 00"),
              rel(0xE8, 0x0041C0B7, L["hsb_tt_title"]) + bytes.fromhex("33 DB 53") + b"\x90" * 6,
              "highscore browser: the class row's text (the presets' lists, the hidden tuning class)"))
    P.append((0x0041CBE8, bytes.fromhex("8B 8E AC 01 00 00 53 81 C1 4C 01 00 00"),
              rel(0xE8, 0x0041CBE8, L["hsb_ch_title"]) + bytes.fromhex("53") + b"\x90" * 7,
              "championship lists: the class row's text (the hidden tuning class)"))
    # the game's bug: "Rennen wiederholen" after a new highscore kept the highscore music
    retarget(0x00421A3A, MUSIC_HIGHSCORE, "hs_music_on", "result pages: the highscore music, noted")
    jump(0x00421A0D, "C7 44 24 0C 03 00 00 00", "hs_retry", "result pages: a restart brings the track's music back")

    # hidden side faces of the level (issue #32): a pass before the edge flags are built
    retarget(0x00408DBF, 0x004D1BE0, "hide_faces", "race setup: remove the hidden side faces of level.bsp")

    # issue #25: Haftung above 100 % does not lift the nose more than 100 % would
    retarget(0x0043FB71, 0x004D6A00, "drive_grip", "drive force: more grip does not lift the nose more")

    # lap count (issue #34): the start box counts a lap when the kart passed path progress 0 at
    # least once since the last lap (stock: exactly once), so a missed start box costs one lap,
    # not the rest of the race; the lap code then re-syncs the expected count
    data(0x0043068E, "0F 85 C6 00 00 00", "0F 8C C6 00 00 00", "lap count: jne -> jl")

    # "60 FPS physics" switch
    jump(0x0043FB88, "D8 8C 24 E8 00 00 00", "suspension", "wheel spring/damper: optional 60 FPS reference step")
    data(0x0040318C, "88 5E 4C", "89 5E 4C", "new settings: clear the padding bytes that hold the switch")
    data(0x004206CD, "45 83 FD 08", "45 83 FD 07", "options menu: the stock loop stops after 'quality'")
    jump(0x004206F0, "53 8D 8C 24 A0 01 00 00", "options_items", "options menu: add the switch and 'Zurück'")
    for row, (old, new) in enumerate(zip(OPTIONS_Y_STOCK, OPTIONS_Y)):
        slot = "C7 44 24 %02X " % (0x48 + 4 * row)
        data(0x00420328 + 8 * row, slot + _le(old), slot + _le(new), "options menu: row %d moves up to make room" % row)
    call(0x0041FB88, "8B 86 48 01 00 00", "options_select", "options menu: select on the new items")
    call(0x0041FD71, "8B 86 48 01 00 00", "options_left", "options menu: left flips the switch")
    call(0x0041FE2D, "8B B6 48 01 00 00", "options_right", "options menu: right flips the switch")

    # pause page: class, switch, tuning preset and values above the stock items, which move down
    jump(0x004142FC, "C7 86 44 01 00 00 FF FF FF FF", "pause_info", "pause page: class, switch, tuning values")
    jump(HUD_SPEED_HOOK, "57 8D 4C 24 28", "hud_speed", "race: the speed below lap and position")
    jump(CH_GRID_HOOK, "8B 40 50 89 44 24 18", "ch_grid", "challenge: the grid at the challenge's start")
    for va, kind in PU_CREATE_CALLS:
        retarget(va, OBJ_CREATE, "pu_create%d" % kind, "power-ups: who fired it (kind %d)" % kind)
    for va, end, kind, orig, obj, car in PU_HIT_SITES:
        window = "50 " + " ".join(h for h, _ in orig) + " E8 ?? 8B C8 E8 ??"
        raw = bytes.fromhex("50" + "".join(h.replace(" ", "") for h, _ in orig)) \
            + rel(0xE8, va + 1 + sum(len(bytes.fromhex(h)) for h, _ in orig), MSG_NAME) + b"\x8B\xC8"
        raw += rel(0xE8, va + len(raw), MSG_SEND)
        assert va + len(raw) == end, (hex(va), window)
        jump(va, raw.hex(" "), "pu_hit%d" % kind, "power-ups: a hit for the stats (kind %d)" % kind)
    for va, label in zip(MSL_END_CALLS, ("pu_rocket_near", "pu_rocket_end")):
        retarget(va, GAME_ELEMENTS, label, "power-ups: a rocket ends (Entkommen)")
    jump(BOX_HOOK, "83 EC 24 56 57 8B F9", "pu_box", "power-ups: a fake box next to an item box")
    jump(ITEM_ROCKET_HOOK, ITEM_ROCKET_ORIG, "item_rocket", "items above 150 cc: the rocket's speed (#42)")
    jump(ITEM_ARM_HOOK, ITEM_ARM_ORIG, "item_arm", "items above 150 cc: the rocket's arm delay (#42)")
    jump(ITEM_HOLE_HOOK, ITEM_HOLE_ORIG, "item_hole", "items above 150 cc: the Wurfloch's throw (#42)")
    jump(ITEM_BALL_HOOK, ITEM_BALL_ORIG, "item_ball", "items above 150 cc: the Glibberkugel's speed (#42)")
    jump(BOX_TAKE, "8B 48 24 89 4F 6C C6 47 68 00", "box_take", "Geschenkesammler: player 1 took an item box")
    jump(TROPHY_END_HOOK, "C7 86 48 01 00 00 9C FF FF FF", "trophy_end", "trophy page: the achievements a championship gave")
    jump(CH_FINISH_HOOK, "83 BE 64 02 00 00 03 0F 8C 71 02 00 00", "ch_finish",
         "challenge: finished after the challenge's stretch instead of 3 laps")
    jump(CH_LAPID_HOOK, "6A 64 52 89 78 34", "ch_lapid", "challenge: metres left instead of the lap (text)")
    jump(CH_LAPNUM_HOOK, "8B 54 8E 20 42", "ch_lapnum", "challenge: metres left instead of the lap (number)")
    call(CH_GHOSTCHAR_HOOK, CH_GHOSTCHAR_ORIG, "ch_ghostchar", "challenge: the phantom drives the challenge's character")
    jump(CH_RESULT_HOOK, CH_RESULT_ORIG, "ch_result", "challenge: the result overlay shows the time and the best of the day")
    jump(RS_HOOK, RS_ORIG, "rs_line", "result overlay: a line with this race (top speed, average, crashes, power-ups)")
    jump(CH_LIST_HOOK, CH_LIST_ORIG, "ch_list", "challenge: the result list without the highscore table")
    jump(CH_HUDBEST_HOOK, CH_HUDBEST_ORIG, "ch_hudbest", "challenge: the HUD's best time is the best of the day")
    jump(CH_MAP_HOOK, "C7 44 01 F4 C0 C0 C0 FF", "ch_mapcol", "challenge: the stretch in colour on the minimap")
    for va in TOP_FIVE_CALLS:
        retarget(va, TOP_FIVE, "ch_top5", "challenge: no highscore entry")
    for k, (va, orig, _) in enumerate(CH_GHOST_HOOKS):
        jump(va, orig, "ch_ghost%d" % k, "challenge: no phantom of the track (daily: the phantom of the day)")
    for k, va in enumerate(CH_SAVE_HOOKS):
        jump(va, CH_SAVE_ORIG, "ch_save%d" % k, "challenge: settings.dat gets the player's own settings")
    for row, (y, new) in enumerate(zip(PAUSE_Y_STOCK[:5], PAUSE_Y_NEW)):
        slot = "C7 44 24 %02X " % (0x30 + 4 * row)
        data(0x00413E92 + 8 * row, slot + _le(y), slot + _le(new), "pause page: item %d moves" % row)
    for va, y, new in ((0x00413FE1, PAUSE_Y_STOCK[5], PAUSE_Y_NEW[5]), (0x0041405B, PAUSE_Y_STOCK[5], PAUSE_Y_NEW[5]),
                       (0x004140D2, PAUSE_Y_STOCK[6], PAUSE_Y_NEW[6])):
        data(va, "68 " + _le(y), "68 " + _le(new), "pause page: button at %d moves" % y)

    # phantom karts
    # The stock game compares the id in a phantom file with its own and skips the file
    # if they are equal: it never shows a ghost that was recorded on the same PC.
    data(0x00409BAF, "74 1E", "90 90", "race start: load the phantom even if it is from this PC")
    data(0x0040736E, "74 1E", "90 90", "race restart: load the phantom even if it is from this PC")
    data(0x0040C406, "0F 84 C1 00 00 00", "90 90 90 90 90 90", "phantom import (MHK2-XXL.exe file.mhk2): accept own files")
    jump(0x00406C69, "8B 45 00 6A 6C", "phantom_stamp", "time trial finish: clean header, player name")
    retarget(0x00406C91, FILE_CLOSE, "phantom_promote", "time trial finish: a faster run becomes the phantom")
    retarget(0x00422340, HIGHSCORE_INSERT, "name_confirm", "name entry: remember the name, add it to this run's phantom")
    retarget(0x00420B70, STR_ASSIGN, "phantom_row_name", "highscore lists: name of the phantom's driver")
    retarget(0x0046F857, SETTINGS_LOAD, "version_detect", "startup: new phantoms say V1.1 with the V1.1 data")
    jump(V11_MOUNT_HOOK, "8D 4C 24 28 8B D8", "v11_mount", "startup: mount mhk2-01.dat only with the switch 'V1.1-Daten'")
    return P


class PE:
    def __init__(self, data):
        self.data = bytearray(data)
        self.pe = struct.unpack_from("<I", self.data, 0x3C)[0]
        assert self.data[self.pe:self.pe + 4] == b"PE\0\0"
        self.nsec = struct.unpack_from("<H", self.data, self.pe + 6)[0]
        self.optsz = struct.unpack_from("<H", self.data, self.pe + 20)[0]
        self.opt = self.pe + 24
        self.sectab = self.opt + self.optsz

    def sections(self):
        for i in range(self.nsec):
            o = self.sectab + 40 * i
            name = bytes(self.data[o:o + 8])
            vsize, rva, rsize, roff = struct.unpack_from("<IIII", self.data, o + 8)
            yield name, rva, vsize, roff, rsize

    def va_to_off(self, va):
        rva = va - IMAGE_BASE
        for name, srva, vsize, roff, rsize in self.sections():
            if srva <= rva < srva + rsize:
                return roff + (rva - srva)
        raise ValueError("VA %08X is not backed by the file" % va)

    def relocated_addresses(self):
        """VAs of all dwords the loader would fix up if the image were rebased."""
        rva, size = struct.unpack_from("<II", self.data, self.opt + 96 + 8 * 5)
        off, end, out = self.va_to_off(IMAGE_BASE + rva), 0, set()
        end = off + size
        while off < end:
            page, block = struct.unpack_from("<II", self.data, off)
            if block < 8:
                break
            for i in range((block - 8) // 2):
                entry = struct.unpack_from("<H", self.data, off + 8 + 2 * i)[0]
                if entry >> 12 == 3:   # IMAGE_REL_BASED_HIGHLOW
                    out.add(IMAGE_BASE + page + (entry & 0xFFF))
            off += block
        return out

    def add_section(self, name, rva, raw_off, size, characteristics, content):
        hdr = self.sectab + 40 * self.nsec
        assert not any(self.data[hdr:hdr + 40]), "no room for another section header"
        assert hdr + 40 <= struct.unpack_from("<I", self.data, self.opt + 60)[0]  # SizeOfHeaders
        assert len(self.data) == raw_off
        assert struct.unpack_from("<I", self.data, self.opt + 56)[0] == rva       # SizeOfImage
        struct.pack_into("<8sIIIIIIHHI", self.data, hdr, name, len(content), rva, size, raw_off,
                         0, 0, 0, 0, characteristics)
        self.nsec += 1
        struct.pack_into("<H", self.data, self.pe + 6, self.nsec)
        struct.pack_into("<I", self.data, self.opt + 56, rva + size)              # SizeOfImage
        code = struct.unpack_from("<I", self.data, self.opt + 4)[0]
        struct.pack_into("<I", self.data, self.opt + 4, code + size)              # SizeOfCode
        self.data += content.ljust(size, b"\0")


def read_file(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError as e:
        raise SystemExit("cannot read %s: %s" % (path, e.strerror or e))


def patch_exe(src, factors, pulls, version=None):
    data = read_file(src)
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != ORIGINAL_SIZE or not digest.startswith(ORIGINAL_SHA256):
        if SIGNATURE_PREFIX in data:
            raise SystemExit("%s already contains the 200 cc mod - start from the original exe." % src)
        raise SystemExit("%s is not the expected MHK2-XXL.exe V1.0 (German, build Mar 23 2004).\n"
                         "  this file: %d bytes, sha256 %s\n"
                         "  expected:  %d bytes, sha256 %s...\n"
                         "See 'Other versions of the exe' in the README."
                         % (src, len(data), digest, ORIGINAL_SIZE, ORIGINAL_SHA256))
    pe = PE(data)
    base = IMAGE_BASE + SECTION_RVA
    code, listing, labels = build_payload(base, factors, pulls, version=version)
    patches = site_patches(labels)
    relocs = pe.relocated_addresses()
    for va, orig, new, what in patches:
        # the new bytes hold no absolute addresses, so they must not sit on a relocation
        clash = [r for r in range(va - 3, va + len(orig)) if r in relocs]
        assert not clash, "patch at %08X overlaps relocation %08X" % (va, clash[0])
        off = pe.va_to_off(va)
        found = bytes(pe.data[off:off + len(orig)])
        if found != orig:
            raise SystemExit("unexpected bytes at %08X (%s): %s" % (va, what, found.hex(" ")))
        assert len(new) == len(orig)
        pe.data[off:off + len(new)] = new
    # code | execute | read
    pe.add_section(SECTION_NAME, SECTION_RVA, SECTION_RAW, SECTION_SIZE, 0x60000020, code)
    return bytes(pe.data), listing, patches


def read_settings(settings_path):
    data = bytearray(read_file(settings_path))
    if len(data) != 0xFD0C or struct.unpack_from("<I", data, 0)[0] != 0x100:
        raise SystemExit("%s does not look like a Moorhuhn Kart 2 settings.dat" % settings_path)
    return data


def unlock(settings_path, tuning=False):
    """Open 50 cc to 250 cc (and with `tuning` the tuning class): the 'highest unlocked class'
    counter, and in each of these classes championship 2 and tracks 5-8 (one bit per class)."""
    data = read_settings(settings_path)
    off = 0xFD08 - 4   # file = GameParameters object without its vtable pointer
    old, bits = struct.unpack_from("<iI", data, off)
    new = max(old, 5 if tuning else 4)
    new_bits = bits | 0x1F
    struct.pack_into("<iI", data, off, new, new_bits)
    open(settings_path, "wb").write(data)
    print("%s: highest unlocked class %d -> %d, championship 2 open in classes %02Xh -> %02Xh"
          % (settings_path, old, new, bits, new_bits))


def lock(settings_path):
    """Lock 200 cc and up again, as before they were won: the 'highest unlocked class' counter
    goes down to 150 cc, championship 2 of 200 cc and 250 cc closes, and the switch
    'Alles freigeschaltet' goes off. The tuning class's bit stays: its values set it once, and
    the class stays hidden until the counter reaches it again. Records and phantoms stay."""
    data = read_settings(settings_path)
    off = 0xFD08 - 4   # file = GameParameters object without its vtable pointer
    old, bits = struct.unpack_from("<iI", data, off)
    new = min(old, 2)
    new_bits = bits & ~0x18
    struct.pack_into("<iI", data, off, new, new_bits)
    mark = UNLOCK_MARK - 4
    was_on = struct.unpack_from("<I", data, mark)[0] == UNLOCK_MAGIC
    struct.pack_into("<I", data, mark, 0)
    open(settings_path, "wb").write(data)
    print("%s: highest unlocked class %d -> %d, championship 2 open in classes %02Xh -> %02Xh, "
          "Alles freigeschaltet %s -> off" % (settings_path, old, new, bits, new_bits, "on" if was_on else "off"))


def physics60(settings_path, state):
    """Set the "60-FPS-Fahrphysik" switch the way the options menu does."""
    data = read_settings(settings_path)
    off = PHYS_FLAG_OFFSET + 1 - 4
    magic = struct.pack("<I", PHYS_MAGIC)[:3]
    old = bytes(data[off:off + 3]) == magic
    data[off:off + 3] = magic if state == "on" else b"\0\0\0"
    open(settings_path, "wb").write(data)
    print("%s: 60 FPS physics %s -> %s" % (settings_path, "on" if old else "off", state))


def v11_data(settings_path, state):
    """Set the switch "V1.1-Daten" the way the options menu does (it acts at the next start)."""
    data = read_settings(settings_path)
    off = V11_MARK - 4
    old = struct.unpack_from("<I", data, off)[0] == V11_MAGIC
    struct.pack_into("<I", data, off, V11_MAGIC if state == "on" else 0)
    open(settings_path, "wb").write(data)
    print("%s: V1.1 data %s -> %s" % (settings_path, "on" if old else "off", state))


def debug_hud(settings_path, state):
    """Set the switch of the debug display (no menu has it): player 1's values and the counters of
    the stats in the race HUD. The game reads settings.dat at its start and writes it at its end, so
    set it while the game is closed."""
    data = read_settings(settings_path)
    off = DBG_MARK - 4
    old = struct.unpack_from("<I", data, off)[0] == DBG_MAGIC
    struct.pack_into("<I", data, off, DBG_MAGIC if state == "on" else 0)
    open(settings_path, "wb").write(data)
    print("%s: debug display %s -> %s" % (settings_path, "on" if old else "off", state))


def player_name(settings_path, name):
    """Set the name that new phantom files get (the game sets it when a highscore name is typed)."""
    try:
        raw = name.encode("cp1252")
    except UnicodeEncodeError:
        raise SystemExit("the name can only have letters of the Windows code page 1252 (no emoji)")
    if len(raw) > PHANTOM_NAME_LEN:
        raise SystemExit("the name can have at most %d characters" % PHANTOM_NAME_LEN)
    data = read_settings(settings_path)
    off, mark = NAME_OFFSET - 4, NAME_MARK_OFFSET - 4
    old = None
    if struct.unpack_from("<I", data, mark)[0] == NAME_MARK:
        old = bytes(data[off:off + PHANTOM_NAME_LEN]).split(b"\0")[0].decode("cp1252")
    data[off:off + 16] = raw.ljust(16, b"\0")
    struct.pack_into("<I", data, mark, NAME_MARK)
    open(settings_path, "wb").write(data)
    print("%s: player name %s -> %r" % (settings_path, "(none)" if old is None else repr(old), name))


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
    ap.add_argument("--lang", choices=sorted(TEXTS), default="de",
                    help="language of the patch's own menu texts in text-20.csv (default %(default)s)")
    ap.add_argument("--listing", help="write the assembled payload + patch list to this file")
    ap.add_argument("--unlock", metavar="SETTINGS.DAT",
                    help="open 50 cc to 250 cc with both championships in a settings.dat and exit")
    ap.add_argument("--unlock-tuning", metavar="SETTINGS.DAT",
                    help="the same, and the tuning class too")
    ap.add_argument("--lock", metavar="SETTINGS.DAT",
                    help="lock 200 cc, 250 cc and the tuning class again in a settings.dat and exit")
    ap.add_argument("--physics60", nargs=2, metavar=("on|off", "SETTINGS.DAT"),
                    help="set the 60 FPS physics switch in a settings.dat and exit")
    ap.add_argument("--v11-data", nargs=2, metavar=("on|off", "SETTINGS.DAT"),
                    help="set the switch 'V1.1-Daten' (mount data\\mhk2-01.dat) in a settings.dat and exit")
    ap.add_argument("--debug-hud", nargs=2, metavar=("on|off", "SETTINGS.DAT"),
                    help="set the switch of the debug display in the race (no menu has it) and exit")
    ap.add_argument("--hs-version-all", action="store_true",
                    help="test builds: every highscore entry is old (grey, with its version)")
    ap.add_argument("--player-name", nargs=2, metavar=("NAME", "SETTINGS.DAT"),
                    help="set the name written into new phantom files and exit")
    args = ap.parse_args()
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
    global HSV_ALL
    HSV_ALL = args.hs_version_all
    patched, listing, patches = patch_exe(args.exe, factors, pulls, version)
    os.makedirs(os.path.join(args.outdir, "data", "MK2"), exist_ok=True)
    exe_out = os.path.join(args.outdir, "MHK2-XXL.exe")
    txt_out = os.path.join(args.outdir, "data", "MK2", "text-20.csv")
    if os.path.abspath(exe_out) == os.path.abspath(args.exe):
        raise SystemExit("refusing to overwrite the original exe - choose another output directory")
    open(exe_out, "wb").write(patched)
    open(txt_out, "wb").write(text_overrides(args.lang, version).encode("cp1252"))
    if args.listing:
        with open(args.listing, "w", encoding="utf-8") as f:
            for va, text in listing:
                f.write("%08X: %s\n" % (va, text))
            f.write("\n")
            for va, orig, new, what in patches:
                f.write("%08X: %-32s -> %-32s ; %s\n" % (va, orig.hex(" "), new.hex(" "), what))
    print("wrote %s (version %s, %d site patches, %d listing lines, class factors %g / %g, pull %g / %g)"
          % (exe_out, version, len(patches), len(listing), factors[0], factors[1], pulls[0], pulls[1]))
    print("wrote %s" % txt_out)


if __name__ == "__main__":
    main()
