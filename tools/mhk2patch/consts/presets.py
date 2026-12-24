"""The tuning class's presets and the patch's fields in settings.dat: built-in presets, the own
slots, the markers of each patch version's additions and of the options' switches, and the
tuning page's entries (pick_nav). First the names of the top speed code's numbers.
"""
from .challenges import *

# The numbers of the top speed code, by name, in the order of the table top_consts (the payload's
# fc() reads them; top_const() in model.py has their values).
TOP_CONSTS = ("hundredth", "rpm_max", "drive", "traction", "drive_max", "no_limit", "downforce_speed",
              "load_g", "cap", "gravity", "rub_g", "rub_light", "rub", "downforce", "half", "rpm_mid",
              "torque_slope1", "torque_at0", "torque_slope2", "torque_at0_2", "rub_load", "air", "kmh")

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
# Challenges with a preset (#45). A daily one draws from the presets that are not slower than 150 cc (user, 2026-11-27: "too
# boring otherwise").
CH_DAY_PRESETS = tuple(k for k, (name, _) in enumerate(TUNE_PRESETS) if name not in ("50 cc", "100 cc", "Federgewicht", "Schnecke"))
assert len(CH_DAY_PRESETS) == 16
# Their medals, as CH_PACE_PAIR and CH_PACE_LOSS for the sets: the lap time per track and preset, the standing start per
# preset. 0 = not measured: a challenge with it has no medals anywhere. The factor of the driver (CH_PACE_CHAR) counts only
# in a daily challenge, which fixes the driver.
CH_PACE_PRESET = ((0.0,) * len(TUNE_PRESETS),) * len(CH_PATHS)
CH_PACE_PRESET_LOSS = (0.0,) * len(TUNE_PRESETS)
CH_PACE_COLS = CH_SET_COUNT + len(TUNE_PRESETS)          # a row of the table in the game: the sets, then the presets (CH_SET)
assert len(CH_PACE_PRESET) == len(CH_PATHS) and all(len(laps) == len(TUNE_PRESETS) for laps in CH_PACE_PRESET + (CH_PACE_PRESET_LOSS,))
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
INFO_SHOWN = OPP_MARK + 4       # the item whose explanation a detail page shows (-1: no item is selected, as with the mouse beside all)
INFO_NEW = -2                   # ... of a page just built: the names and the explanation are still empty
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
# Issue #16 added the third row of "Gegner", the karts of a race (the character of rank 3,
# +0A8h); a save without this marker gets its default (7) once. The race start checks the
# marker too (kart_count).
KARTS_VALUE = TUNE_VALUES + 4 * (ROW_KARTS - 1)
KARTS_MARK = PRE20_MARK + 4
KARTS_MAGIC = 0x5354524B        # "KRTS"
assert KARTS_VALUE == NEW_VALUE + 4 and KARTS_VALUE + 4 <= TUNE_MARK
assert KARTS_MARK + 4 <= TUNE_VALUES - 0x80
# The fourth row ("Startplatz", user 2026-12-06): where the human players start in a
# championship; a save without this marker gets 0 (by the standings) once. The grid
# (kart_grid) checks the marker too.
STARTPOS_VALUE = TUNE_VALUES + 4 * (ROW_STARTPOS - 1)
STARTPOS_MARK = KARTS_MARK + 4
STARTPOS_MAGIC = 0x4B434142     # "BACK"
assert STARTPOS_VALUE == KARTS_VALUE + 4 and STARTPOS_VALUE + 4 <= TUNE_MARK
assert STARTPOS_MARK + 4 <= TUNE_VALUES - 0x80
# The walkthrough (1.14, user 2026-12-19: "more like a walkthrough to introduce all new features"): the
# step reached, the bits of what was presented or noticed (bit n = page n below), the pages still to show.
# A save without the marker: model.tour_start. Pages 1..6 are the steps, then the tuning class, its whole
# page and the tips behind the first achievement and the first record.
TOUR_MARK = STARTPOS_MARK + 4
TOUR_MAGIC = 0x33554F54         # "TOU3"
TOUR_MAGIC2 = 0x32554F54        # "TOU2": before TOUR_VARS
# 1.14-pre98 to pre105 had "Items" (3) before "Pro Fahrer" (4); such a save is converted once (tour_init,
# model.tour_convert): its step 3 becomes 4, so nothing that was open is locked again.
TOUR_MAGIC_OLD = 0x52554F54     # "TOUR"
TOUR_STEP, TOUR_DONE, TOUR_PEND = TOUR_MARK + 4, TOUR_MARK + 8, TOUR_MARK + 12
assert TOUR_PEND + 4 <= TUNE_VALUES - 0x80
(TOUR_OPP, TOUR_KARTS, TOUR_CHARS, TOUR_ITEMS, TOUR_PERITEM, TOUR_EVERYTHING, TOUR_TUNE, TOUR_TUNE_ALL,
 TOUR_TIP_ACH, TOUR_TIP_REC, TOUR_TUNE_MORE, TOUR_VARS) = range(1, 13)
# TOUR_VARS, the variants of the items (1.14): behind the last step of "Erweitert", but a bit of TOUR_DONE, as the numbers
# behind it are taken. A championship won with "Pro Item" and own values ("Bearbeiten") opens it. A save of before that
# had everything open (TOUR_DONE_OLD) gets it with its page (tour_init).
# The tuning class has three steps (user 2026-12-20): TOUR_TUNE the five presets, TOUR_TUNE_MORE every built-in
# preset and "Bearbeiten" with the first TOUR_EDIT_ROWS rows, TOUR_TUNE_ALL the other rows and the own presets. The
# middle one came later and took the next free number, so the bit TOUR_TUNE_ALL of an older save still means
# everything (tour_open: it opens TOUR_TUNE_MORE too).
TOUR_EDIT_ROWS = 2              # "Übersetzung", "Motorkraft"
TOUR_STEPS = TOUR_EVERYTHING    # the steps of "Erweitert"
TOUR_CHARS_EDIT = TOUR_ITEMS    # "Bearbeiten" and the own presets of "Fahrer" come with "Items"
TOUR_OLD_ITEMS, TOUR_OLD_CHARS = 3, 4           # (in TOUR_MAGIC_OLD's order)
assert (TOUR_CHARS, TOUR_ITEMS) == (TOUR_OLD_ITEMS, TOUR_OLD_CHARS)
# The resets (1.14, RESET_ROWS): three dwords in the room of 1.9's OWN_OPP (unused since 1.10), the marker where 1.9's
# OPPS was. A save without it gets the game's values once (tune_defaults). The builds 1.14-pre134 to pre163 had one value,
# "Runterfall-Zeit" of the tuning class, in % of the game's time (FALL_OLD, marker "FALL", the own slots' values where the
# three are now): it becomes the time after a fall (model.fall_convert).
RESET_VALUES = OWN_OPP
RESET_MARK = OWN_OPP_MARK
RESET_MAGIC = 0x32455352        # "RSE2"
RESET_MAGIC_OLD = 0x54455352    # "RSET": 1.14-pre164 to pre207, the three resets without the laps (they become LAPS_STD)
LAPS_VALUE = RESET_VALUES + 4 * len(RESET_ROWS)     # ROW_LAPS: the laps of a championship race, 1 to LAPS_MAX (anything else: LAPS_STD)
FALL_OLD, FALL_OLD_MAGIC, FALL_OLD_STD = TOUR_PEND + 4, 0x4C4C4146, 100         # "FALL"
assert FALL_OLD + 4 == TUNE_VALUES - 0x80 and LAPS_VALUE + 4 <= RESET_MARK
TOUR_PAGES = TOUR_VARS
TOUR_DONE_ALL = sum(1 << n for n in range(TOUR_TUNE, TOUR_PAGES + 1))
TOUR_DONE_OLD = 1 << TOUR_TUNE | 1 << TOUR_TUNE_ALL      # (of TOUR_MAGIC2: the whole tuning page is open)
# Per character (issue #41): the row "Pro Fahrer" and the 14 rows of the page "Fahrer" in a
# highscore entry the game never reaches (50 cc, track 59; HS_USED): the marker, then one dword
# per row from row 13 on. A save without the marker gets the defaults once (tune_defaults).
CHARS_BASE = 0x234 + 58 * 0xB4  # 2AFCh
CHARS_MARK = CHARS_BASE
CHARS_MAGIC = 0x52474946        # "FIGR"
PERCHAR_VALUE = CHARS_BASE + 4
CHAR_TEMPO_VALUES = PERCHAR_VALUE + 4 * (ROW_CHAR_TEMPO - ROW_PERCHAR)
CHAR_SMART_VALUES = PERCHAR_VALUE + 4 * (ROW_CHAR_SMART - ROW_PERCHAR)
CHAR_ON_VALUES = PERCHAR_VALUE + 4 * (ROW_CHAR_ON - ROW_PERCHAR)
CHARS_END = PERCHAR_VALUE + 4 * (ROW_LAST + 1 - ROW_PERCHAR)
# "An" of the characters (1.14): a save without this marker gets every character on once. The
# marker sits in the entry's last dword, so later rows can follow CHARS_END.
CHARS_ON_MARK = CHARS_BASE + 0xB0
CHARS_ON_MAGIC = 0x4E4F4746     # "FGON"
assert CHARS_END <= CHARS_ON_MARK and CHARS_ON_MARK + 4 == CHARS_BASE + 0xB4
# Up to 1.14-pre90 "Fahrer" had one "Eigene" instead of the own slots (LIST_SLOT): while a built-in
# preset was chosen, the player's own "Tempo" and "Verbessert" waited here as 14 words, in the order
# of the rows, right in front of the marker of "An" (#41 point 2);
# the other 15 values ("An", "Größe", "Du") as bytes in CHARS_OWN2. Only lists_defaults reads them, once.
CHARS_OWN_N = 2 * CHARS
CHARS_OWN_VALUES = CHARS_ON_MARK - 2 * CHARS_OWN_N
# "Größe" of the characters and "Du" (#41 point 4): rows 35..42 right behind "An" (CHAR_SIZE_VALUES,
# SIZE_DU_VALUE); a save without this marker gets 100 % once. The marker sits in front of the own
# values, so CHARS_ROOM dwords between CHARS_END and it stay free for later rows of "Fahrer".
CHAR_SIZE_VALUES = PERCHAR_VALUE + 4 * (ROW_CHAR_SIZE - ROW_PERCHAR)
SIZE_DU_VALUE = PERCHAR_VALUE + 4 * (ROW_SIZE_DU - ROW_PERCHAR)
CHARS_SIZE_MARK = CHARS_OWN_VALUES - 4
CHARS_SIZE_MAGIC = 0x5A534746   # "FGSZ"
CHARS_ROOM = (CHARS_SIZE_MARK - CHARS_END) // 4
# The list of "Fahrer" (2026-12-13): the chosen entry (CHARS_CHANGED, a built-in preset or an own slot;
# see LIST_OWN0), then the
# own values of the rows ROW_CHAR_ON..ROW_LAST as bytes. No marker: a save of 1.14-pre24..pre40 had
# its preset in PERCHAR_VALUE (2..5, CHARS_OLD_PRESET0) and zeros here; tune_defaults moves such a
# preset here once (PERCHAR_VALUE 1, the own "An" and "Größe" the rows' values).
CHARS_PRESET_VALUE = CHARS_END
CHARS_OWN2 = CHARS_PRESET_VALUE + 4
CHARS_OWN2_N = ROW_LAST + 1 - ROW_CHAR_ON
CHARS_OLD_PRESET0 = 2           # PERCHAR_VALUE of the first preset up to 1.14-pre40 (4 presets, like CHAR_PRESETS[:4])
assert CHARS_OWN2 + CHARS_OWN2_N <= CHARS_SIZE_MARK and CHARS_OWN_N + CHARS_OWN2_N == CHARS_PRESET_ROWS
assert CHAR_SMART_VALUES == CHAR_TEMPO_VALUES + 4 * CHARS and SIZE_DU_VALUE == CHAR_SIZE_VALUES + 4 * CHARS
assert CHARS_ROOM >= 0 and SIZE_DU_VALUE + 4 == CHARS_END


# The page "Items" (issue #43): a highscore entry the game never reaches (50 cc, track 57; HS_USED),
# next to the one of "Fahrer": the marker, then one dword per row from ROW_ITEM_RESPAWN on: "Neue
# Box", "Spezial-Items", "Pro Item" (+0Ch) and the cells of the grid (point 3, +10h on, in the order
# of ITEM_CELLS; "Tempo", the last one since 1.14-pre220, in a dword that was 0 before), then the chosen entry of
# the list (ITEM_PRESET_VALUE, as CHARS_PRESET_VALUE) and the marker of point 3
# (ITEMS3_MARK). A save without ITEMS_MARK gets the game's values once, a save without ITEMS3_MARK
# (point 2's builds) "Pro Item" off, "Standard" chosen and the game's values in the cells
# (tune_defaults); a save with point 3's marker (ITEMS3_OLD) keeps them and gets "Nie" in "Liegezeit";
# one with ITEMS4_OLD had "Dauer" in %, it becomes seconds; one with ITEMS5_OLD had "Treffer" in seconds,
# it becomes %; one with ITEMS6_OLD or ITEMS7_OLD gets 100 % in "Tempo". Up to 1.14-pre90 the values of the single "Eigene" waited in entry 56 (ITEM_OWN_VALUES, one
# dword per cell) while a built-in preset was chosen; only lists_defaults reads them, once.
ITEMS_BASE = 0x234 + 57 * 0xB4  # 2A48h
ITEMS_MARK = ITEMS_BASE
ITEMS_MAGIC = 0x4D455449        # "ITEM"
ITEM_RESPAWN_VALUE = ITEMS_BASE + 4
ITEM_SPECIAL_VALUE = ITEM_RESPAWN_VALUE + 4 * (ROW_ITEM_SPECIAL - ROW_ITEM_RESPAWN)
ITEM_PERITEM_VALUE = ITEMS_BASE + 0x0C
ITEM_CELL_VALUES = ITEMS_BASE + 0x10
ITEM_PRESET_VALUE = ITEMS_BASE + 0xA8
ITEMS3_MARK = ITEMS_BASE + 0xAC
ITEMS3_MAGIC = 0x384D5449       # "ITM8" (since 1.14-pre220: the cell of "Tempo" is valid, the built-in presets have the values of now)
ITEMS7_OLD = 0x374D5449         # "ITM7" (1.14-pre219): no "Tempo"
ITEMS6_OLD = 0x364D5449         # "ITM6" ("Dauer" in hundredths of a second): four presets had other values. A chosen
                                # built-in preset is chosen again once, "Geändert" and the own slots keep their values
ITEMS5_OLD = 0x354D5449         # "ITM5" (1.14-pre87): "Treffer" in hundredths of a second too (ITEM5_HIT_STD)
ITEMS4_OLD = 0x344D5449         # "ITM4" (#43 point 4: the cells of "Liegezeit" are valid): "Dauer" in %
ITEMS3_OLD = 0x334D5449         # "ITM3" (point 3's builds): every cell but "Liegezeit"; its three cells and
                                # the three own ones become "Nie" once (the own ones were never written)
ITEMS_END = ITEMS_BASE + 0xB4
ITEM_OWN_VALUES = 0x234 + 56 * 0xB4   # 2994h: entry 56
# The variants of the items (1.14): a block per set of values, 0 the values now, k own slot k of the list. Per item
# VAR_ITEM bytes: how many variants (0: "Normal" and "Spezial" as they are derived, so a block of zeros is a save of
# before) and from bit VAR_SHARE_SHIFT on the share of "Normal" (0: what the others leave of 100, as in the builds with
# chances in percent; else share / 5 + 1), the look of "Normal", then for each further one its share, its look and its
# strengths as words, in the order of var_cells (the strengths of "Normal" are the cells). The blocks sit in championship
# tables (GameParameters+8934h, 60 of 8Ch) that nothing uses: ids 6..11 of each ten (CH_USED, CH_CUSTOM_USED),
# two in each run of six. VAR_MARK: a save without it gets zeros once (vars_defaults).
CHAMP_TABLE, CHAMP_ENTRY = 0x8934, 0x8C
VAR_REC = 2 + 2 * VAR_STRENGTHS
VAR_SHARE_SHIFT = 3
VAR_COUNT_MASK = (1 << VAR_SHARE_SHIFT) - 1
assert VAR_MAX <= VAR_COUNT_MASK and (SHARE_ROW[1] // SHARE_ROW[2] + 1 << VAR_SHARE_SHIFT | VAR_MAX) < 256
VAR_ITEM = 2 + VAR_REC * (VAR_MAX - 1)
VAR_BLOCK = VAR_ITEM * ITEMS_N
VAR_RUNS = tuple(CHAMP_TABLE + CHAMP_ENTRY * i for i in (6, 16, 26, 36, 46))
VAR_RUN_STEP = VAR_RUNS[1] - VAR_RUNS[0]
VAR_RUN_SIZE = 6 * CHAMP_ENTRY
VAR_MARK = VAR_RUNS[0] + 2 * VAR_BLOCK
VAR_MAGIC = 0x49524156          # "VARI"
assert VAR_BLOCK % 4 == 0 and 2 * VAR_BLOCK + 4 <= VAR_RUN_SIZE and 2 * len(VAR_RUNS) >= 1 + LIST_SLOTS


def var_block(k):
    """Where block k is in GameParameters (0: the values now, 1..: the own slots)."""
    return VAR_RUNS[k >> 1] + (k & 1) * VAR_BLOCK


# The names of the variants (user 2026-12-23): VNAME_LEN characters, padded with zeros, for each variant behind "Normal" of an
# item (all zeros: "Spezial" / "Variante 3"), per block of variants a set of them: 0 the values now, k own slot k. A name counts
# as a change of the preset, but not as an own setting for the highscore lists. The sets sit in entries that nothing uses: 0..3 in the
# highscore entries 10..15 (50 cc, tracks 11..16; HS_USED), 4 and 5 in the championship tables 56..59, 6 in 0 and 1 (the game keeps
# no highscore for these ids), 7 and 8 in halves of four items behind the blocks of the first four runs. VNAME_MARK: a save
# without it gets zeros once (vars_defaults).
VNAME_LEN = 8
VNAME_ITEM = VNAME_LEN * (VAR_MAX - 1)
VNAME_SET = VNAME_ITEM * ITEMS_N
VNAME_MARK = VAR_MARK + 4
VNAME_MAGIC = 0x4D414E56        # "VNAM"
HS_VNAMES = tuple(range(10, 16))
VNAME_REST = 2 * VAR_BLOCK + 8  # behind the blocks of a run (and behind both markers in the first one)
VNAME_SPANS = ((0x234 + HS_VNAMES[0] * 0xB4, 4 * VNAME_SET), (CHAMP_TABLE + 56 * CHAMP_ENTRY, 2 * VNAME_SET), (CHAMP_TABLE, VNAME_SET)) + tuple(
    (run + VNAME_REST, VNAME_SET // 2) for run in VAR_RUNS[:4])
assert 4 * VNAME_SET <= len(HS_VNAMES) * 0xB4 and 2 * VNAME_SET <= 4 * CHAMP_ENTRY and VNAME_SET <= 2 * CHAMP_ENTRY
assert VNAME_REST + VNAME_SET // 2 <= VAR_RUN_SIZE and VNAME_MARK + 4 == VAR_RUNS[0] + VNAME_REST
assert sum(n for _, n in VNAME_SPANS) == (1 + LIST_SLOTS) * VNAME_SET


# The name of the first variant ("Normal", all zeros; user 2026-12-23) of each item, in sets of their own: 0..6 behind the block of the
# last run, 7 and 8 in halves behind the names in the first four. No marker: vars_defaults has filled the whole runs with zeros since
# the first build with VAR_MARK, so a save with it has zeros there.
VNAME0_SET = VNAME_LEN * ITEMS_N
VNAME0_SPANS = ((VAR_RUNS[4] + VAR_BLOCK, 7 * VNAME0_SET),) + tuple((run + VNAME_REST + VNAME_SET // 2, VNAME0_SET // 2) for run in VAR_RUNS[:4])
assert VAR_BLOCK + 7 * VNAME0_SET <= VAR_RUN_SIZE and VNAME_REST + (VNAME_SET + VNAME0_SET) // 2 <= VAR_RUN_SIZE
assert LIST_SLOTS == 8 and sum(n for _, n in VNAME0_SPANS) == (1 + LIST_SLOTS) * VNAME0_SET


def vname0_item(k, item):
    """Where the name of the first variant of an item in set k is in GameParameters."""
    pos = VNAME_LEN * (k * ITEMS_N + item)
    for start, size in VNAME0_SPANS:
        if pos < size:
            return start + pos
        pos -= size


def vname_item(k, item):
    """Where the names of the variants 1.. of an item in set k are in GameParameters."""
    pos = k * VNAME_SET + item * VNAME_ITEM
    for start, size in VNAME_SPANS:
        if pos < size:
            return start + pos
        pos -= size


assert ITEMS_END == CHARS_BASE and ITEM_SPECIAL_VALUE + 4 <= ITEM_PERITEM_VALUE
assert ITEM_CELL_VALUES + 4 * len(ITEM_CELLS) <= ITEM_PRESET_VALUE < ITEMS3_MARK < ITEMS_END
assert ITEM_OWN_VALUES + 4 * ITEM_CELLS_36 <= ITEMS_BASE
assert ITEM_CELL_VALUES + 4 * ITEM_CELL_LIFE0 == ITEMS_BASE + 0x94   # point 3's room for them: +94h..+A3h
# The own slots of the lists of "Fahrer" and "Items" (user 2026-12-19): eight each in the highscore
# entries 48..55 (50 cc, tracks 49..56, which the game never reaches; HS_USED), two slots per entry. Both
# lists have the same slot: room for 36 values as words (the 29 rows of "Fahrer", the 36 cells of "Items"), a name
# of up to 15 characters (empty: "Eigene N"), a word "filled" (1). Behind the old own values in entry 56:
# the marker, the preset each list copied last (as TUNE_LAST: the base of "(geändert)", "Speichern" and
# "Zurücksetzen") and which page the question and the name page work for (OWN_LIST: 0 the tuning
# class, 1 "Fahrer", 2 "Items"; the slot is OWN_CUR for all three). A save without the marker gets empty
# slots, and own values other than "Standard" become slot 1 (lists_defaults, model.list_migrate).
LIST_BASE = 0x234 + 48 * 0xB4   # 23F4h
LIST_VALUES = 36
LIST_NAME = 2 * LIST_VALUES     # +48h
LIST_FILLED = LIST_NAME + 0x10  # +58h
LIST_SLOT = LIST_FILLED + 2     # 5Ah
FIGL_SLOTS, ITML_SLOTS = LIST_BASE, LIST_BASE + LIST_SLOTS * LIST_SLOT
LIST_END = ITML_SLOTS + LIST_SLOTS * LIST_SLOT
LIST_MARK = ITEM_OWN_VALUES + 4 * ITEM_CELLS_36
LIST_MAGIC = 0x38544F4C         # "LOT8"
FIGL_LAST, ITML_LAST, OWN_LIST = LIST_MARK + 4, LIST_MARK + 8, LIST_MARK + 12
OWN_LIST_FIGL, OWN_LIST_ITML = 1, 2
assert LIST_SLOTS == OWN_SLOTS and 2 * LIST_SLOT == 0xB4 and LIST_END == ITEM_OWN_VALUES
assert max(CHARS_PRESET_ROWS, ITEM_CELLS_36) <= LIST_VALUES and OWN_LIST + 4 <= ITEMS_BASE
# The slots of "Items" are full with 36 words: "Tempo", the 37th value, sits apart, a word per slot (ITML_MORE), XOR the
# game's 100, so the 0 of the builds before is 100 %. It is behind the names in the last run of the variants, which is 0 since the
# variants (VAR_MARK). itml_ptr puts the 37 words of a slot together (km_itmlown).
ITML_MORE = VAR_RUNS[4] + VAR_BLOCK + 7 * VNAME0_SET
ITML_MORE_STD = FACTOR_ROW[3]
assert len(ITEM_CELLS) == LIST_VALUES + 1 and ITML_MORE + 2 * LIST_SLOTS <= VAR_RUNS[4] + VAR_RUN_SIZE


def row_offset(row):
    """Where the dword of value row `row` (1..ROW_ITEM_LAST, TRACK_ROWS, ROW_CHAR_STR..) is in GameParameters (tune_row_ptr)."""
    if row == ROW_LAPS:
        return LAPS_VALUE
    if row in RESET_ROWS:
        return RESET_VALUES + 4 * (row - ROW_FALL)
    if row >= ROW_CHAR_STR:                     # "Stärke": in the "Größe" of the same character (char_size_pack)
        return CHAR_SIZE_VALUES + 4 * (row - ROW_CHAR_STR)
    if row >= ROW_ITEM_RESPAWN:
        return ITEM_RESPAWN_VALUE + 4 * (row - ROW_ITEM_RESPAWN)
    return TUNE_VALUES + 4 * (row - 1) if row < ROW_PERCHAR else PERCHAR_VALUE + 4 * (row - ROW_PERCHAR)


assert row_offset(ROW_STARTPOS) == STARTPOS_VALUE and row_offset(ROW_PERCHAR) == PERCHAR_VALUE
assert row_offset(ROW_PERCHAR - 1) + 4 <= TUNE_MARK and row_offset(ROW_LAST) + 4 == CHARS_END
assert row_offset(ROW_ITEM_SPECIAL) == ITEM_SPECIAL_VALUE and row_offset(ROW_ITEM_PERITEM) == ITEM_PERITEM_VALUE
assert row_offset(ROW_ITEM_CELL0) == ITEM_CELL_VALUES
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
PICK_X = LIST_X_COLS            # the columns' middles, from the middle of the page: "Klassen" on the left, the own ones on the right
PICK_Y_HEAD, PICK_Y0, PICK_Y_STEP = 116, 142, 24   # (the logo reaches down to about y 110 on the right)
PICK_Y_VALUES, PICK_Y_LIMIT, PICK_Y_BUTTONS = 372, 456, 525
# The buttons left to right: "Zufall" (#43 point 5: a built-in preset at random, never the one the
# values equal; random_preset, model.random_preset), "Bearbeiten", "Weiter", "Zurück", 180 apart
# (at the columns' x ±300 the » « of a selected end button came within 8 px of the screen's edge).
# "Zufall" is the last item of the row (PICK_ITEM_RANDOM) and the first in the row's order. It has
# no room as an entry: the own column holds up to nine (eight slots and "Geändert").
PICK_X_BUTTONS = (-90.0, 90.0, 270.0)           # Bearbeiten, Weiter, Zurück
PICK_X_RANDOM = -270.0
assert LIST_X_BUTTONS[1:] == (PICK_X_BUTTONS[2], PICK_X_RANDOM)      # the lists: the same places, "Bearbeiten" in the middle
# Opened from the tab "Tuning" the page has no "Weiter" (it did the same as "Zurück"), "Bearbeiten" stands in the middle
# (pick_erw; user 2026-12-22); on the walkthrough's short page "Zufall" and "Zurück" are left.
PICK_X_ERW_SHORT = 130.0
assert (LIST_Y_HEAD, LIST_Y0, LIST_Y_STEP, LIST_Y_INFO, LIST_Y_BUTTONS) == (
    PICK_Y_HEAD, PICK_Y0, PICK_Y_STEP, PICK_Y_VALUES, PICK_Y_BUTTONS) and FIGL_X == ITML_X == PICK_X
PICK_ENTRIES = tuple((p, c, PICK_Y0 + PICK_Y_STEP * r) for c, (_, col) in enumerate(PICK_COLUMNS)
                     for r, p in enumerate(col))
PICK_N = len(PICK_ENTRIES)
PICK_ITEM_EDIT, PICK_ITEM_NEXT, PICK_ITEM_BACK, PICK_ITEM_RANDOM = PICK_N, PICK_N + 1, PICK_N + 2, PICK_N + 3
PICK_ITEM_HEADS = PICK_N + 4    # the four headings
PICK_ITEM_VALUES = PICK_ITEM_HEADS + len(PICK_COLUMNS)
PICK_ITEM_LIMIT = PICK_ITEM_VALUES + 1
PICK_NAV_N = PICK_N + 4         # pick_nav: one byte per item and way (up, down, left, right)
# The short tuning page of the walkthrough (until a championship is won in the tuning class): five
# presets that differ clearly, one below the other, the first one chosen at the first visit; a sentence
# in place of the eight values, no "Bearbeiten".
TOUR_PRESETS = tuple(_PRESET_NO[n] for n in ("300 cc", "Rakete", "Glatteis", "Mondfahrt", "Schnecke"))
TOUR_PICK_Y0, TOUR_PICK_Y_STEP = 170, 32
TOUR_PICK_X_BUTTONS = (-200.0, 0.0, 200.0)      # Zufall, Weiter, Zurück
# The second step: the whole page without own presets. Its own column holds only "Geändert"; while that is not
# shown, the other three columns move to the middle.
TOUR_PICK_SHIFT = LIST_SHIFT
assert sorted(p for p, _, _ in PICK_ENTRIES) == list(range(PRESETS_ALL)) + [PICK_CHANGED]
assert all(p == len(TUNE_PRESETS) + k for k, (p, c, _) in enumerate(PICK_ENTRIES[:OWN_SLOTS]))   # slots 0..7 = items 0..7


# The order in which left and right on the row "Vorlage" step through the entries: as the page shows them.
TUNE_ORDER = tuple(p for col in visual_columns([col for _, col in PICK_COLUMNS], PICK_X) for p in col if p != PICK_CHANGED)


def pick_nav():
    """Where up, down, left and right lead from each item of the tuning page (a byte each, four
    rows of PICK_NAV_N). In a column up and down step through its entries (down from the last
    to "Bearbeiten", up from the first to "Zurück"); left and right go to the entry
    of the next column nearest in height, round. The buttons: left / right along the row, up and
    down back to the entry selected last. The game skips what is hidden (pick_target)."""
    cols = [[k for k, (_, c, _) in enumerate(PICK_ENTRIES) if c == col] for col in range(len(PICK_COLUMNS))]
    cols = visual_columns(cols, PICK_X)
    nav = [[0] * PICK_NAV_N for _ in range(4)]
    for col, items in enumerate(cols):
        for r, k in enumerate(items):
            nav[0][k] = items[r - 1] if r else PICK_ITEM_BACK
            nav[1][k] = items[r + 1] if r + 1 < len(items) else PICK_ITEM_EDIT
            for way, step in ((2, -1), (3, 1)):
                other = cols[(col + step) % len(cols)]
                nav[way][k] = min(other, key=lambda j: (abs(PICK_ENTRIES[j][2] - PICK_ENTRIES[k][2]), j))
    row = (PICK_ITEM_RANDOM, PICK_ITEM_EDIT, PICK_ITEM_NEXT, PICK_ITEM_BACK)
    for n, k in enumerate(row):
        nav[0][k] = nav[1][k] = PICK_LAST_ITEM
        nav[2][k] = row[n - 1]
        nav[3][k] = row[(n + 1) % len(row)]
    return bytes(b for way in nav for b in way)


def tour_pick_ys():
    """The y of each entry on the short tuning page; 0: hidden."""
    return [float(TOUR_PICK_Y0 + TOUR_PICK_Y_STEP * TOUR_PRESETS.index(p)) if p in TOUR_PRESETS else 0.0
            for p, _, _ in PICK_ENTRIES]


def tour_nav():
    """pick_nav of the short tuning page: one column, then "Zufall", "Weiter", "Zurück" in a row."""
    items = [next(k for k, (p, _, _) in enumerate(PICK_ENTRIES) if p == t) for t in TOUR_PRESETS]
    nav = [[PICK_ITEM_NEXT] * PICK_NAV_N for _ in range(4)]
    for r, k in enumerate(items):
        nav[0][k] = items[r - 1] if r else PICK_ITEM_NEXT
        nav[1][k] = items[r + 1] if r + 1 < len(items) else PICK_ITEM_NEXT
        nav[2][k] = nav[3][k] = k
    row = (PICK_ITEM_RANDOM, PICK_ITEM_NEXT, PICK_ITEM_BACK)
    for n, k in enumerate(row):
        nav[0][k] = nav[1][k] = PICK_LAST_ITEM
        nav[2][k] = row[n - 1]
        nav[3][k] = row[(n + 1) % len(row)]
    return bytes(b for way in nav for b in way)


def item_preset_block(k):
    """The variants of built-in preset k (1..) as a block of a save (VAR_BLOCK bytes, zeros without some)."""
    key, _, shares, _, _ = ITEM_PRESETS[k - 1]
    variants, out = ITEM_PRESET_VARS.get(key, ()), b""
    for item in range(ITEMS_N):
        data = b""
        if variants and (shares[item] or not any(shares)):
            data = bytes((len(variants) + 1, VAR_LOOK_STD))
            for chance, look, strength in variants:
                cells = [ITEM_CELLS[c] for c in var_cells(item)]
                words = (item_strengths(strength, cells) + (0,) * VAR_STRENGTHS)[:VAR_STRENGTHS]
                data += struct.pack("<BB%dH" % VAR_STRENGTHS, chance, look, *(v ^ VAR_XOR.get((item, s), 0) for s, v in enumerate(words)))
        out += data.ljust(VAR_ITEM, b"\0")
    return out
