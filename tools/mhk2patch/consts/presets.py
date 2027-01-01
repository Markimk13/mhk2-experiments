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
# The presets that a level, a daily challenge and an offer may have (#45), the one list for all of them: all but Maximale Energie, which
# makes no sense there (user, 2026-12-24). The code compares with their number (CH_N_PRESETS), and the pace tables have a column for each, so they must be
# the first ones of TUNE_PRESETS. Entries, phantoms and CH_PICK store the preset's number: never renumber them.
CH_PRESETS = tuple(k for k, (name, _) in enumerate(TUNE_PRESETS) if name != "Maximale Energie")
CH_N_PRESETS = len(CH_PRESETS)
assert CH_PRESETS == tuple(range(CH_N_PRESETS)) and TUNE_PRESET_DEFAULT in CH_PRESETS
# What a random challenge may have too when the player chooses it (user, 2026-12-27): Maximale Energie, without medals, and the 64 tuning
# sets of the daily challenge as "Mix 1" to "Mix 64" (the set + 1), with the medals that were measured for them. A set has the number
# CH_PRESET_MIX + set wherever a preset's number is kept (CH_PRESET, entries, phantoms); in CH_PICK CH_PRESET_MIX stands for whichever Mix
# comes. Numbers behind CH_N_NAMED belong to the own presets of the tuning class.
CH_N_NAMED, CH_PRESET_MIX = len(TUNE_PRESETS), 64
assert CH_PRESET_MIX == CH_SET_COUNT                 # so CH_SET, the column of the pace tables, is the number ^ 64
assert CH_PRESET_MIX + CH_SET_COUNT < 0xFF           # an entry has the number + 1 in a byte, CH_PICK_OWN is FFh
# A daily one draws from those that are not slower than 150 cc (user, 2026-11-27: "too boring otherwise"). The draw takes a
# number % 16 and again while it is no place of this list: the 16th was Maximale Energie, so the other days stayed as they were.
CH_DAY_PRESETS = tuple(k for k in CH_PRESETS if TUNE_PRESETS[k][0] not in ("50 cc", "100 cc", "Federgewicht", "Schnecke"))
CH_DAY_SLOTS = 16
assert len(CH_DAY_PRESETS) <= CH_DAY_SLOTS
# Their medals, as CH_PACE_PAIR and CH_PACE_LOSS for the sets: the lap time per track and preset, the standing start per
# preset. 0: a challenge with it has no medals anywhere. The factor of the driver (CH_PACE_CHAR) counts only in a daily
# challenge, which fixes the driver. Measured 2026-12-24 with the build 1.14-pre228: a race per pair (152) and 68 more of
# the uncertain ones (stretch_pace.py; pace_pairs.py --presets --tables prints CH_PACE_PRESET, CH_PACE_PRESET_LOSS,
# CH_PACE_OWN, CH_PRESET_OUT; pace_reach.py --tables prints CH_PACE_REACH).
# Schwergewicht on Fabrik and Glatteis on Bergwerk are the least sure ones: 10 races each (2026-12-26, pace_spans.py), one race
# foretells another only within 7 to 10 % in the middle. On Fabrik most karts are put back on the road at 51/64 to 56/64 of the lap, so
# this passage counts as a whole. Both are in CH_PRESET_OUT.
CH_PACE_PRESET = (
    (61.78, 51.40, 45.97, 41.04, 38.52, 28.36, 29.85, 42.89, 55.65, 37.79, 38.24, 50.30, 32.23, 32.58, 110.67, 31.08, 38.78,
     28.26, 42.35),
    (64.12, 55.98, 50.75, 45.05, 41.58, 26.75, 28.54, 40.12, 51.10, 36.90, 41.97, 47.32, 32.23, 34.91, 111.09, 33.37, 45.85,
     27.55, 41.28),
    (87.81, 75.38, 66.73, 59.78, 56.82, 44.64, 45.49, 56.30, 65.21, 55.08, 54.63, 71.75, 51.49, 46.37, 149.96, 46.81, 68.58,
     43.08, 62.18),
    (101.78, 87.49, 79.41, 71.60, 68.21, 51.88, 52.64, 77.87, 109.17, 64.66, 67.97, 82.00, 57.87, 62.78, 176.20,
     57.81, 80.49, 50.99, 70.13),
    (45.60, 39.64, 36.36, 32.41, 30.72, 25.32, 24.81, 31.38, 33.09, 28.13, 32.48, 37.84, 26.13, 27.04, 75.46, 22.80, 36.97,
     23.81, 31.19),
    (77.73, 66.09, 59.28, 53.42, 49.42, 40.68, 39.21, 51.25, 57.34, 49.64, 49.92, 62.66, 41.43, 44.43, 133.23, 39.33, 54.65,
     37.43, 52.51),
    (84.71, 69.97, 62.53, 54.81, 52.61, 36.16, 36.83, 50.73, 55.04, 50.71, 53.18, 68.18, 39.62, 46.28, 149.71, 38.50, 52.32,
     34.72, 58.49),
    (70.52, 58.23, 51.40, 47.18, 44.25, 36.19, 36.98, 45.46, 70.14, 44.56, 45.98, 56.24, 41.89, 37.95, 121.28, 37.25, 49.19,
     35.15, 47.09),
)
CH_PACE_PRESET_LOSS = (1.47, 1.79, 2.36, 1.23, 1.10, 0.79, 0.70, 0.85, 1.04, 0.99, 0.69, 1.49, 0.75, 0.93, 1.07, 0.76, 2.74,
    0.82, 1.23)
# The medals' lap is the measured one times this. The slow presets drive at full speed nearly everywhere, there the computer
# karts leave no 10 % for gold: without it gold was out of reach on 17 % of the stretches (Schnecke: nearly all). With it no
# gold needs more than the flat top speed or the karts' best pieces, whichever is faster. The start and the can: CH_FLAT_MARGIN below.
# Mondfahrt on Winter: 1.41 s more for the narrow ice passage (5/64 to 13/64 of the lap), and nothing for the rest of the lap. Single karts
# come through its parts fast, but a whole passage takes them 2 to 3 s longer than the sum of the parts; elsewhere that is 0.5 s at most.
# The user had 2 finishes in 19 tries of seed 211155 and was 2.2 s above gold (2026-12-26). The shape is in CH_PACE_OWN.
CH_PACE_ICE_SHAPE = tuple(10 * x + (384 if 5 <= j < 13 else 0) for j, x in enumerate(CH_PACE_SHAPE[1]))
CH_PACE_REACH_ICE = sum(CH_PACE_ICE_SHAPE) / (10 * sum(CH_PACE_SHAPE[1]))          # 1.031
CH_PACE_REACH = (
    (1.09, 1.07, 1.04, 1.05, 1.05, 1.00, 1.00, 1.01, 1.00, 1.00,
     1.08, 1.05, 1.00, 1.03, 1.13, 1.00, 1.00, 1.00, 1.04),
    (1.02, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.02, 1.00, 1.00,
     1.00, 1.04, 1.00, 1.00, 1.07, 1.00, CH_PACE_REACH_ICE, 1.00, 1.02),
    (1.14, 1.08, 1.06, 1.07, 1.07, 1.00, 1.00, 1.05, 1.03, 1.00,
     1.09, 1.09, 1.00, 1.08, 1.22, 1.00, 1.00, 1.00, 1.11),
    (1.06, 1.06, 1.00, 1.01, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.01, 1.04, 1.01, 1.04, 1.09, 1.00, 1.00, 1.00, 1.05),
    (1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00,
     1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.01),
    (1.14, 1.08, 1.03, 1.04, 1.07, 1.00, 1.00, 1.12, 1.01, 1.00,
     1.09, 1.00, 1.01, 1.08, 1.09, 1.01, 1.00, 1.00, 1.04),
    (1.08, 1.06, 1.03, 1.05, 1.07, 1.00, 1.00, 1.06, 1.04, 1.01,
     1.06, 1.08, 1.03, 1.00, 1.12, 1.00, 1.00, 1.00, 1.06),
    (1.10, 1.08, 1.04, 1.06, 1.07, 1.00, 1.00, 1.10, 1.00, 1.00,
     1.03, 1.02, 1.00, 1.00, 1.17, 1.02, 1.00, 1.00, 1.05),
)
# (track, preset): the time of each 1/64 of the path (any unit) of the pairs that the track's shape (CH_PACE_SHAPE, from the
# sets) misses by more than 7 % on the worst tenth of the draw's stretches: very slow or fast karts lose their time in other
# bends. In repeated races the own shape was mostly off by 1 to 5 % in the middle where the track's was off by 5 to 14 %.
#
# Ägypten: since 2026-12-31 the improved karts have a faster line into the cave (geo_routes.inc, "a piece of the learned way"), 1.1 to 1.6 s
# in 11/64 and 12/64 of the lap for most settings. The laps, shapes and CH_PACE_REACH here are the old measurement minus that gain, measured in races
# in which half of the karts had the new line. Haftung * Schwerkraft below 75 % and the Schnecke stay on the
# road: their laps are the old ones, with the old shape of the track, CH_PACE_ROAD (a negative number: a set, - CH_SET_COUNT).
# Rakete: the old shape of the track minus its own gain. With the new shape its medals changed on stretches without the cave.
CH_PACE_ROAD = (189, 149, 152, 170, 159, 146, 161, 143, 125, 128, 187, 153, 483, 172, 147, 138, 149, 316,
                202, 124, 138, 112, 157, 190, 139, 141, 129, 136, 137, 136, 136, 155, 159, 148, 138, 145,
                126, 123, 128, 163, 115, 270, 231, 168, 162, 145, 135, 143, 151, 127, 120, 112, 122, 128,
                114, 135, 135, 148, 200, 138, 124, 102, 181, 166)
CH_PACE_ROAD_SETS = (7, 13, 18, 28, 33, 40, 41, 43)
CH_PACE_OWN = {
    (0, 8): (94, 109, 124, 106, 126, 112, 133, 201, 329, 186, 123, 116, 108, 102, 105, 103, 105, 87, 96, 146, 313, 210, 163,
             141, 119, 114, 108, 84, 114, 177, 217, 158, 106, 135, 145, 166, 148, 365, 177, 108, 113, 97, 115, 136, 305,
             433, 125, 106, 123, 181, 174, 129, 96, 132, 161, 801, 174, 132, 114, 109, 82, 109, 104, 76),
    (1, 16): CH_PACE_ICE_SHAPE,
    (2, 8): (102, 105, 107, 128, 150, 135, 127, 120, 115, 110, 107, 115, 132, 143, 130, 130, 122, 127, 115, 125, 115, 125,
             120, 110, 115, 123, 115, 136, 1230, 176, 130, 120, 125, 138, 165, 164, 165, 142, 491, 222, 146, 125, 116, 108,
             113, 112, 111, 116, 120, 137, 169, 153, 123, 117, 128, 135, 133, 125, 114, 149, 422, 130, 116, 107),
    (2, 16): (98, 102, 100, 121, 119, 117, 117, 114, 107, 102, 102, 104, 117, 131, 117, 117, 109, 117, 107, 114, 107, 119,
             114, 104, 112, 117, 109, 138, 1621, 164, 119, 109, 107, 107, 102, 107, 104, 123, 860, 224, 136, 117, 107, 100,
             103, 103, 105, 112, 112, 121, 141, 132, 120, 117, 125, 124, 127, 179, 157, 165, 248, 134, 117, 104),
    (3, 0): (162, 152, 183, 200, 168, 161, 148, 146, 141, 143, 151, 72, 261, 175, 163, 151, 149, 191, 186, 131, 144,
             117, 173, 206, 156, 151, 136, 144, 151, 149, 152, 177, 169, 157, 144, 160, 148, 144, 125, 177, 131, 196,
             215, 205, 180, 157, 152, 172, 174, 148, 152, 130, 125, 133, 117, 146, 156, 169, 168, 152, 143, 108, 122,
             139),
    (3, 7): CH_PACE_ROAD,
    (3, 8): (92, 87, 429, 154, 103, 93, 399, 148, 182, 100, 99, 330, 406, 119, 96, 106, 94, 332, 149, 96, 134, 91,
             329, 198, 127, 327, 129, 417, 121, 93, 88, 177, 148, 104, 86, 94, 92, 156, 145, 144, 101, 163, 140, 155,
             101, 97, 88, 90, 105, 84, 85, 73, 79, 92, 328, 116, 100, 446, 127, 93, 81, 72, 269, 101),
    (3, 13): (200, 136, 152, 155, 149, 132, 454, 138, 122, 122, 148, 70, 340, 159, 146, 132, 127, 262, 195, 112, 122,
              98, 141, 184, 134, 131, 117, 120, 130, 132, 130, 149, 160, 150, 130, 132, 117, 114, 110, 400, 127, 220,
              213, 268, 141, 131, 137, 136, 161, 129, 122, 106, 104, 109, 101, 124, 134, 145, 146, 132, 132, 104,
              375, 149),
    (3, 14): (152, 154, 174, 170, 169, 165, 149, 152, 145, 146, 162, 93, 253, 176, 166, 155, 150, 143, 148, 125, 146,
              123, 188, 211, 162, 148, 139, 148, 152, 151, 157, 180, 174, 165, 151, 170, 151, 147, 128, 175, 131,
              211, 197, 172, 145, 158, 155, 186, 172, 154, 152, 131, 130, 138, 123, 150, 162, 175, 172, 153, 146,
              114, 128, 131),
    (3, 16): (206, 134, 141, 370, 146, 124, 128, 666, 148, 121, 141, 259, 663, 155, 128, 122, 116, 278, 184, 110,
              120, 95, 135, 191, 141, 137, 130, 123, 120, 117, 118, 145, 213, 145, 120, 122, 106, 108, 108, 154, 125,
              187, 185, 194, 144, 131, 120, 118, 137, 110, 110, 99, 97, 102, 101, 118, 119, 141, 141, 120, 108, 89,
              108, 107),
    (3, 5): (193, 152, 155, 174, 162, 149, 164, 146, 128, 131, 133, 50, 386, 176, 208, 141, 152, 323, 206, 127, 141,
             114, 160, 194, 142, 144, 132, 139, 140, 139, 139, 158, 162, 151, 141, 148, 129, 126, 131, 166, 117, 276,
             236, 172, 165, 148, 138, 146, 154, 130, 123, 114, 125, 131, 116, 138, 138, 151, 204, 141, 127, 104, 185,
             170),
    **{(3, s - CH_SET_COUNT): CH_PACE_ROAD for s in CH_PACE_ROAD_SETS},
    (4, 0): (121, 124, 121, 117, 121, 118, 118, 124, 121, 139, 164, 190, 237, 300, 234, 168, 150, 135, 135, 197, 160, 152,
             142, 128, 128, 124, 131, 132, 128, 128, 124, 122, 124, 118, 106, 117, 121, 133, 153, 286, 191, 149, 135, 201,
             161, 153, 142, 146, 150, 139, 183, 421, 282, 248, 201, 172, 158, 150, 142, 128, 128, 121, 124, 85),
    (4, 1): (118, 118, 113, 111, 113, 113, 113, 118, 118, 130, 155, 181, 223, 311, 240, 164, 147, 134, 130, 193, 202, 176,
             155, 134, 134, 122, 130, 130, 126, 126, 122, 118, 118, 117, 101, 112, 113, 126, 143, 254, 217, 162, 151, 193,
             153, 147, 139, 136, 139, 130, 164, 464, 296, 275, 237, 176, 162, 147, 140, 126, 123, 118, 122, 80),
    (4, 2): (115, 115, 110, 106, 106, 110, 105, 116, 115, 124, 147, 167, 202, 325, 316, 165, 151, 137, 124, 174, 190, 186,
             156, 137, 133, 124, 126, 124, 119, 121, 119, 115, 115, 110, 96, 110, 110, 115, 128, 197, 206, 165, 165, 192,
             137, 137, 133, 133, 137, 128, 147, 492, 309, 362, 257, 197, 179, 156, 147, 128, 124, 115, 119, 78),
    (4, 3): (103, 108, 108, 106, 103, 106, 108, 115, 113, 123, 154, 170, 200, 323, 301, 159, 144, 128, 123, 179, 199, 195,
             149, 128, 128, 123, 123, 123, 113, 118, 113, 113, 113, 108, 98, 108, 113, 118, 134, 184, 179, 148, 180, 190,
             139, 134, 134, 134, 139, 128, 144, 543, 374, 401, 266, 185, 170, 152, 141, 123, 118, 113, 113, 77),
    (4, 4): (108, 114, 114, 108, 108, 114, 108, 114, 114, 125, 157, 173, 195, 325, 298, 152, 136, 125, 119, 222, 211, 169,
             142, 125, 125, 119, 120, 119, 114, 114, 114, 114, 114, 108, 98, 108, 114, 119, 130, 179, 190, 141, 184, 190,
             136, 136, 130, 136, 141, 127, 146, 515, 384, 407, 271, 179, 166, 152, 136, 119, 119, 114, 114, 81),
    (4, 7): (106, 117, 111, 111, 106, 111, 111, 117, 106, 111, 159, 149, 170, 249, 265, 127, 111, 111, 106, 186, 178, 149,
             122, 111, 111, 106, 111, 104, 96, 106, 106, 106, 106, 106, 90, 101, 98, 101, 111, 149, 143, 106, 191, 215, 117,
             122, 111, 135, 138, 117, 127, 311, 327, 374, 244, 1311, 133, 127, 122, 111, 111, 106, 106, 80),
    (4, 8): (96, 101, 96, 96, 96, 96, 96, 101, 98, 121, 201, 176, 199, 322, 222, 146, 131, 121, 111, 159, 347, 192, 141,
             116, 116, 111, 112, 111, 106, 106, 106, 101, 101, 96, 86, 101, 101, 116, 131, 257, 176, 126, 262, 660, 131,
             141, 130, 202, 161, 131, 126, 232, 312, 386, 256, 176, 166, 156, 136, 116, 111, 101, 106, 70),
    (4, 9): (124, 130, 124, 124, 124, 127, 130, 131, 124, 131, 154, 148, 142, 231, 237, 154, 142, 137, 130, 184, 130, 147,
             142, 142, 142, 130, 136, 130, 118, 118, 118, 118, 124, 118, 101, 112, 112, 112, 118, 171, 160, 130, 183, 172,
             118, 124, 130, 136, 142, 136, 142, 355, 400, 323, 655, 166, 152, 142, 142, 136, 136, 130, 127, 89),
    (4, 10): (97, 103, 97, 97, 97, 97, 97, 103, 103, 118, 161, 169, 190, 313, 272, 144, 128, 118, 113, 164, 241, 164, 128,
             113, 113, 108, 113, 108, 103, 103, 103, 103, 103, 97, 87, 97, 103, 113, 128, 226, 174, 154, 185, 169, 128, 128,
             118, 133, 133, 122, 154, 358, 406, 287, 185, 1009, 154, 144, 128, 113, 108, 103, 103, 72),
    (4, 13): (111, 117, 117, 111, 111, 111, 113, 117, 111, 117, 185, 172, 172, 293, 245, 142, 129, 117, 111, 262, 203, 166,
             142, 117, 117, 114, 117, 111, 105, 105, 105, 111, 111, 105, 92, 99, 99, 105, 117, 222, 172, 123, 191, 172, 117,
             117, 111, 136, 148, 123, 136, 474, 418, 450, 292, 421, 154, 148, 136, 118, 117, 111, 111, 80),
    (4, 14): (130, 135, 130, 128, 128, 130, 130, 134, 128, 159, 179, 210, 238, 230, 205, 183, 163, 148, 148, 168, 157, 159,
             154, 137, 139, 135, 146, 150, 137, 137, 131, 129, 131, 128, 110, 126, 128, 148, 163, 213, 183, 139, 137, 207,
             163, 166, 155, 157, 159, 146, 163, 260, 230, 174, 205, 181, 166, 159, 155, 137, 139, 130, 135, 91),
    (4, 16): (86, 90, 86, 87, 86, 90, 87, 91, 90, 104, 135, 144, 164, 365, 258, 158, 131, 113, 104, 153, 374, 233, 140, 113,
             104, 99, 99, 95, 90, 95, 90, 90, 90, 90, 80, 90, 95, 99, 108, 137, 162, 130, 232, 917, 122, 123, 113, 131, 143,
             117, 117, 238, 339, 414, 230, 561, 153, 147, 126, 104, 100, 95, 95, 63),
    (5, 8): (122, 122, 134, 151, 148, 128, 429, 186, 212, 437, 389, 171, 139, 163, 163, 134, 131, 122, 122, 125, 122, 131,
             125, 122, 110, 97, 122, 174, 125, 107, 110, 115, 119, 123, 119, 116, 119, 125, 142, 195, 195, 329, 279, 154,
             131, 122, 110, 113, 125, 125, 154, 158, 127, 139, 128, 139, 171, 278, 189, 122, 113, 125, 122, 104),
    (5, 11): (154, 149, 149, 157, 164, 145, 268, 178, 189, 279, 258, 159, 112, 165, 159, 151, 156, 154, 158, 159, 157, 183,
             150, 144, 137, 117, 117, 127, 125, 127, 137, 140, 144, 152, 154, 154, 153, 146, 178, 175, 117, 181, 178, 157,
             150, 153, 145, 132, 136, 133, 138, 165, 138, 159, 154, 157, 140, 199, 187, 139, 136, 152, 152, 125),
    (5, 14): (156, 159, 161, 173, 179, 161, 181, 150, 134, 278, 240, 175, 120, 169, 165, 154, 155, 153, 160, 177, 173, 220,
             156, 153, 142, 123, 124, 134, 126, 128, 138, 141, 148, 151, 152, 150, 158, 151, 178, 178, 119, 184, 195, 173,
             155, 150, 141, 131, 140, 135, 136, 161, 133, 156, 153, 162, 149, 139, 163, 135, 135, 151, 154, 130),
    (5, 16): (131, 128, 149, 229, 174, 134, 374, 954, 225, 131, 327, 205, 110, 146, 147, 134, 134, 128, 130, 131, 125, 137,
             137, 131, 117, 104, 107, 116, 110, 110, 116, 119, 125, 128, 126, 123, 125, 129, 149, 143, 101, 149, 302, 173,
             143, 131, 119, 110, 116, 113, 116, 137, 126, 137, 131, 140, 131, 150, 171, 128, 113, 128, 128, 110),
    (6, 10): (135, 135, 81, 100, 144, 138, 141, 132, 135, 135, 138, 144, 141, 144, 150, 153, 153, 163, 206, 197, 153, 141,
             138, 138, 138, 132, 134, 129, 132, 144, 135, 144, 125, 843, 150, 135, 132, 138, 135, 147, 144, 216, 163, 153,
             141, 135, 134, 141, 125, 135, 141, 132, 138, 160, 150, 153, 144, 141, 138, 142, 251, 205, 156, 138),
    (7, 8): (109, 162, 136, 108, 97, 88, 93, 98, 83, 104, 100, 100, 102, 97, 142, 80, 22, 693, 157, 109, 111, 116, 112, 121,
             101, 98, 97, 85, 81, 119, 504, 85, 112, 575, 121, 98, 93, 90, 100, 630, 116, 100, 100, 95, 90, 93, 97, 148,
             412, 116, 90, 139, 545, 152, 675, 131, 109, 100, 89, 108, 91, 90, 103, 78),
    (7, 16): (232, 189, 164, 156, 140, 125, 122, 125, 105, 125, 125, 139, 139, 132, 129, 132, 81, 102, 146, 138, 142, 142,
             135, 142, 135, 139, 138, 122, 112, 134, 149, 112, 152, 152, 146, 129, 129, 125, 129, 146, 135, 132, 139, 135,
             132, 135, 141, 147, 176, 150, 125, 119, 143, 251, 1224, 190, 156, 140, 123, 149, 129, 122, 135, 115),
}
# Pairs that do not work: per track the presets (bit k = preset k) with an average speed below 0.8 of the track's usual share
# of the top speed (the karts crawl), or with a pace that is chance (laps of repeated races differ). The
# daily challenge and the offers skip them; a random one may have them (the player's choice).
CH_PRESET_OUT = (0x00100, 0x10100, 0x00000, 0x00100, 0x00400, 0x10100, 0x00000, 0x00100)
# Per track the drivers (bit = driver) that the daily challenge skips: the Schneemann on Sumpf (#44: 44 tries of the user, 3
# finished, the best 21.00 s, the best pieces together 18.8 s, gold 16.80 s). No factor of the medals helps: the computer karts
# do not see it, their Schneemann is among the fastest there, as everywhere (the drivers' factors differ by 1 to 2 % between tracks).
CH_CHAR_OUT = (0, 0, 0, 0, 0, 0, 0, 1 << 4)
CH_PACE_COLS = CH_SET_COUNT + CH_N_PRESETS          # a row of the table in the game: the sets, then the presets (CH_SET)
# The medals' reference is never faster than a full-throttle run over the stretch (user, 2026-12-25: gold is harder with slow presets, and
# the Turbodose gives them less; level 2, 150 cc on Sumpf, asked for 183 km/h on average at a top speed of 180). Such a run =
# metres / speed + CH_FLAT_START, and gold is at least CH_FLAT_MARGIN times it. Speed: the driver's top speed on the flat; where the
# computer karts drive faster than that (light karts with a strong engine: 300 cc, Rallye, Jupiter), their fastest lap average / CH_FLAT_KARTS. A
# random challenge counts the Moorhuhn (none is faster), a daily one the driver drawn: with 150 cc the Kröt needs 13 % longer at full
# throttle, CH_PACE_CHAR has 6 % (by the measurement 2 %). The user's best runs of levels 1 to 5 took 1.00 to 1.06 times this run, level 2 1.03.
# CH_FLAT_START: per set, then per preset, the seconds that the standing start costs minus what one Turbodose saves (can_model.py --tables).
CH_FLAT_MARGIN, CH_FLAT_KARTS = 1.035, 0.97
CH_FLAT_START = (
    -1.19, -2.13, -3.59, -2.28, -5.65, -2.37, -0.72, -4.20, -1.18, -1.23, -1.79, -1.36, -1.05, 1.02, -2.85, -4.79,
    -0.77, -1.55, -1.68, -2.66, 1.11, 0.61, -0.51, -0.38, -0.16, -1.53, 0.49, -4.19, -2.69, -1.33, -1.21, -1.45,
    -1.89, -3.57, -0.68, 0.28, -3.78, -2.11, -1.79, 0.03, -0.26, -3.03, -2.40, -1.96, -3.08, -0.97, -1.16, -1.28,
    -2.00, -2.15, -1.83, -5.60, -2.39, -1.36, -1.96, 0.11, -2.38, -1.67, -2.88, -2.06, -1.96, -1.97, -1.24, -2.41,
    -0.55, -0.50, -0.49, 0.24, 0.22, -0.95, -1.06, -2.07, -0.35, -3.20, 0.73, -1.05, -3.57, -1.92, -0.81, -2.93,
    0.14, -0.67, -0.71,
)
assert len(CH_FLAT_START) == CH_PACE_COLS
# A short stretch (CH_SHORT) has a second line as its limit, because the start and the Turbodose do not fit into a constant there: seconds per metre at the
# model's top speed and seconds, through the force model's times over the first metres (can_model.py --short). The longer one of both counts; together
# they are at most 0.26 s off the model from 350 to 1000 m, CH_FLAT_START alone up to 4.8 s. The limits only make medals slower.
CH_FLAT_SHORT = (
    (0.00893, 1.59), (0.00831, 0.74), (0.01090, 0.71), (0.00747, 1.29), (0.01064, 1.24), (0.00813, 1.59),
    (0.00839, 1.96), (0.00945, 0.60), (0.01413, 0.62), (0.01104, 1.60), (0.00998, 1.43), (0.01058, 1.87),
    (0.01104, 1.35), (0.01432, 1.05), (0.00852, 1.13), (0.00998, 0.84), (0.01174, 1.40), (0.01176, 0.69),
    (0.01203, 0.61), (0.00768, 1.15), (0.01520, 1.09), (0.00760, 2.42), (0.00820, 2.14), (0.01063, 2.03),
    (0.01169, 2.27), (0.00717, 1.42), (0.00900, 2.54), (0.00908, 0.81), (0.00869, 1.39), (0.01352, 0.26),
    (0.01416, 0.67), (0.00879, 1.14), (0.00954, 0.74), (0.00939, 1.43), (0.00975, 1.95), (0.00847, 2.43),
    (0.00961, 1.32), (0.01032, 0.64), (0.00975, 0.59), (0.00856, 2.49), (0.01818, 0.51), (0.01141, 1.13),
    (0.00756, 0.98), (0.01097, 0.83), (0.00769, 1.28), (0.00782, 1.73), (0.01286, 0.63), (0.01117, 1.42),
    (0.00886, 1.50), (0.01530, -0.13), (0.00848, 1.06), (0.00996, 0.73), (0.01134, 0.46), (0.01266, 0.38),
    (0.01139, 1.03), (0.00907, 2.62), (0.00843, 1.04), (0.01015, 0.53), (0.01523, 0.49), (0.00933, 0.91),
    (0.01007, 0.47), (0.00751, 1.02), (0.00909, 1.33), (0.00884, 0.68), (0.02724, -0.35), (0.02200, 0.01),
    (0.01852, 0.27), (0.01696, 0.48), (0.01625, 0.29), (0.00840, 1.77), (0.00848, 1.83), (0.01324, 0.37),
    (0.01480, 0.46), (0.01136, 0.66), (0.01515, 1.39), (0.02256, -1.08), (0.00796, 0.90), (0.01187, 0.53),
    (0.04841, -0.81), (0.00776, 0.90), (0.01568, 0.46), (0.00822, 1.94), (0.01888, -0.60),
)
assert len(CH_FLAT_SHORT) == CH_PACE_COLS
# The standing start on a short stretch, seconds per column: CH_PACE_LOSS and CH_PACE_PRESET_LOSS, but never less than the force model's start up to the
# karts' average speed (can_model.py --short). The races gave a few columns too little (Schwergewicht 0.69 s, the model 1.34 s; set 24 0.00 and 1.22 s):
# the shorter the stretch, the more that counts. The normal ones keep their medals.
CH_PACE_SHORT_MODEL = (
    0.78, 0.33, 0.37, 0.45, 0.84, 0.60, 0.85, 0.21, 0.70, 0.97, 0.86, 1.03, 0.89, 0.95, 0.37, 0.47,
    0.82, 0.56, 0.47, 0.43, 2.21, 1.02, 0.71, 1.01, 1.22, 0.54, 1.20, 0.30, 0.55, 0.37, 0.53, 0.57,
    0.38, 0.61, 0.96, 1.10, 0.67, 0.31, 0.31, 1.17, 0.70, 0.63, 0.35, 0.47, 0.50, 0.74, 0.51, 0.88,
    0.70, 0.35, 0.49, 0.29, 0.39, 0.39, 0.65, 1.28, 0.43, 0.35, 0.87, 0.44, 0.25, 0.38, 0.69, 0.27,
    0.85, 1.03, 1.16, 0.84, 0.66, 0.75, 0.79, 0.34, 0.49, 0.61, 1.34, 0.49, 0.26, 0.58, 0.47, 0.32,
    0.60, 0.83, 0.60,
)
CH_PACE_SHORT_LOSS = tuple(map(max, CH_PACE_LOSS + CH_PACE_PRESET_LOSS, CH_PACE_SHORT_MODEL))
assert len(CH_PACE_SHORT_MODEL) == len(CH_PACE_SHORT_LOSS) == CH_PACE_COLS
assert len(CH_PACE_PRESET) == len(CH_PACE_REACH) == len(CH_PRESET_OUT) == len(CH_CHAR_OUT) == len(CH_PATHS)
assert all(len(laps) == CH_N_PRESETS for laps in CH_PACE_PRESET + CH_PACE_REACH + (CH_PACE_PRESET_LOSS,))
assert all(len(shape) == 64 and (k < 0 or CH_PACE_PRESET[t][k]) for (t, k), shape in CH_PACE_OWN.items())
assert len(CH_PATHS) + len(CH_PACE_OWN) < 256                                          # ch_cum_row has bytes
assert all(any(not out >> k & 1 for k in CH_DAY_PRESETS) for out in CH_PRESET_OUT) and all(out < 0x7F for out in CH_CHAR_OUT)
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
# "Abkürzungen" (#47): do the computer karts take shortcuts; a save without this marker gets 0 (off) once. No dword is free
# behind "Startplatz" (TUNE_MARK) nor behind its marker, so both are behind the last field of the unused highscore entry
# DAILY_ENTRY (ACH_MIX, extras.py). The race (routes_on) checks the marker too.
ROUTES_VALUE = TP_SET + 0x14
ROUTES_MARK = ROUTES_VALUE + 4
ROUTES_MAGIC = 0x54554F52       # "ROUT"
# "Größe" of "Gegner" (#41), right behind it: a code (size_code); a save without this marker gets 100 % once. The race
# (size_all) checks the marker too.
SIZE_ALL_VALUE = ROUTES_MARK + 4
SIZE_ALL_MARK = SIZE_ALL_VALUE + 4
SIZE_ALL_MAGIC = 0x415A4953     # "SIZA"
# "Schwerkraft" of "Strecke" (#20), right behind it: TRACK_GRAV_STD or %; without this marker TRACK_GRAV_STD once. The race (track_grav) checks
# the marker too.
TRACK_GRAV_VALUE = SIZE_ALL_MARK + 4
TRACK_GRAV_MARK = TRACK_GRAV_VALUE + 4
TRACK_GRAV_MAGIC = 0x56415247   # "GRAV"
# The variants of the eight tracks in a championship (2.0, tab "Strecke"), right behind it: per level (level01 first) 0 = original, 1..7 = built in
# (TRACK_VARIANTS), else the hash of a track file's name (track_mod.c, hash); without this marker all original. The race checks the marker too.
TRACK_VARIANTS = ((0, 0, 100), (1, 0, 100), (0, 1, 100), (1, 1, 100), (0, 0, 50), (0, 0, 150), (0, 0, 200), (0, 0, 300))      # reversed, mirrored, height in %
TRACK_VAR_VALUES = TRACK_GRAV_MARK + 4
TRACK_VAR_MARK = TRACK_VAR_VALUES + 4 * 8
TRACK_VAR_MAGIC = 0x52415654    # "TVAR"
assert TRACK_VAR_MARK + 4 <= DAILY_ENTRY + 0xB4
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
 TOUR_TIP_ACH, TOUR_TIP_REC, TOUR_TUNE_MORE, TOUR_VARS, TOUR_CH) = range(1, 14)
# The challenges (1.14, user 2026-12-31) open with championship 2 of 150 cc (TOUR_CH, with a page), then with the groups of the levels: the
# stage s = 1..5 with level s+1.1 (CH_STAGES; model.challenge_stage). Which levels are open follows from their medals (km_lvopen, lv_look), so
# nothing is saved but the bits of TOUR_DONE: TOUR_CH the challenges were opened, the others that their part was used (tour_seen: its line
# "Neu" goes). A bit keeps its stage open.
CH_STAGES = TOUR_CH_DAILY, TOUR_CH_SAVED, TOUR_CH_RANDOM, TOUR_CH_SEED, TOUR_CH_MONTHS = tuple(range(TOUR_CH + 1, TOUR_CH + 6))
TOUR_CH_LEVEL = 3               # GameParameters +FD08h: the highest class, 3 = 200 cc, which championship 2 of 150 cc opens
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
TOUR_PAGES = TOUR_CH
TOUR_DONE_START = sum(1 << n for n in range(TOUR_TUNE, TOUR_VARS + 1))      # what a save from before the walkthrough with the tuning class has
TOUR_DONE_ALL = TOUR_DONE_START | sum(1 << n for n in range(TOUR_CH, CH_STAGES[-1] + 1))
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
# it becomes %; one with ITEMS6_OLD or ITEMS7_OLD gets 100 % in "Tempo"; one of these, with ITEMS8_OLD or ITEMS9_OLD chooses its built-in preset again. Up to 1.14-pre90 the values of the single "Eigene" waited in entry 56 (ITEM_OWN_VALUES, one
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
ITEMS3_MAGIC = 0x414D5449       # "ITMA": some built-in presets have a number ("Anzahl", ITEM_PRESET_NUMS)
ITEMS9_OLD = 0x394D5449         # "ITM9": three built-in presets have other values than in the builds with ITEMS8_OLD
ITEMS8_OLD = 0x384D5449         # "ITM8" (since 1.14-pre220: the cell of "Tempo" is valid)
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
# strengths as words, in the order of var_cells (the strengths of "Normal" are the cells). The free bits of a look have the
# number of its variant (look_pack), also with 0 variants: "Normal", and in the first record "Spezial". The blocks sit in championship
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


# "Größe", "Treffer" and "Dauer" of "Items" (ITEMS_ALL_ROWS, #43), behind them in the same run: a dword each, in %. A save
# without the marker gets 100 % once; the race (items_all) checks it too.
ITEMS_ALL_VALUES = ITML_MORE + 2 * LIST_SLOTS
ITEMS_ALL_MARK = ITEMS_ALL_VALUES + 4 * len(ITEMS_ALL_ROWS)
ITEMS_ALL_MAGIC = 0x434D5449    # "ITMC"
assert ITEMS_ALL_VALUES % 4 == 0 and ITEMS_ALL_MARK + 4 <= VAR_RUNS[4] + VAR_RUN_SIZE


def row_offset(row):
    """Where the dword of value row `row` (1..ROW_ITEM_LAST, TRACK_ROWS, ROW_CHAR_STR..) is in GameParameters (tune_row_ptr)."""
    if row == ROW_LAPS:
        return LAPS_VALUE
    if row == ROW_ROUTES:
        return ROUTES_VALUE
    if row == ROW_SIZE_ALL:
        return SIZE_ALL_VALUE
    if row == ROW_TRACK_GRAV:
        return TRACK_GRAV_VALUE
    if row in ITEMS_ALL_ROWS:
        return ITEMS_ALL_VALUES + 4 * (row - ROW_ITEMS_SIZE)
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
# the row "Vorlage" of a random challenge goes the same way (user, 2026-12-24), at its end the Mix
CH_PRESET_ORDER = tuple(p for p in TUNE_ORDER if p < CH_N_NAMED) + (CH_PRESET_MIX,)
SV_RANKS = CH_N_NAMED + CH_SET_COUNT      # every preset of a random challenge: the named ones in this order, the Mixes (sv_rank)
assert SV_RANKS % 4 == 0
assert sorted(CH_PRESET_ORDER) == [*range(CH_N_NAMED), CH_PRESET_MIX] and CH_N_NAMED + OWN_SLOTS <= CH_PRESET_MIX
# What two players can choose while the challenges open step by step (preset_lim; model.challenge_presets_out), a bit per preset, bit 31 a Mix:
# before TOUR_CH_DAILY only 50 cc to 250 cc and TOUR_PRESETS, before TOUR_CH_RANDOM neither a Mix nor "Maximale Energie".
CH_LIM_MIX = 31
CH_LIM_NAMED = 1 << CH_LIM_MIX | sum(1 << k for k in range(CH_N_NAMED) if k not in CH_PRESETS)
CH_LIM_FIRST = 1 << CH_LIM_MIX | sum(1 << k for k in range(CH_N_NAMED) if k > TUNE_PRESET_DEFAULT and k not in TOUR_PRESETS)
assert CH_LIM_FIRST & CH_LIM_NAMED == CH_LIM_NAMED and CH_N_NAMED < CH_LIM_MIX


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
    of_item = lambda table, item: table.get(item, ()) if isinstance(table, dict) else table
    out = b""
    for item in range(ITEMS_N):
        comes, data = shares[item] or not any(shares), b""
        variants = of_item(ITEM_PRESET_VARS.get(key, ()), item) if comes else ()
        nums = (of_item(ITEM_PRESET_NUMS.get(key, ()), item) if comes else ()) or (1,) * (len(variants) or 1) + (1,)
        assert len(nums) == (len(variants) or 1) + 1
        if not variants:                                  # the two by themselves: only their numbers
            data = bytes((0, look_pack(look_num(0, nums[0])), 0, look_pack(look_num(0, nums[1]))))
        else:
            data = bytes((len(variants) + 1, look_pack(look_num(VAR_LOOK_STD, nums[0]))))
            for (chance, look, strength), num in zip(variants, nums[1:]):
                cells = [ITEM_CELLS[c] for c in var_cells(item)]
                words = (item_strengths(strength, cells) + (0,) * VAR_STRENGTHS)[:VAR_STRENGTHS]
                data += struct.pack("<BB%dH" % VAR_STRENGTHS, chance, look_pack(look_num(look, num)), *(v ^ VAR_XOR.get((item, s), 0) for s, v in enumerate(words)))
        out += data.ljust(VAR_ITEM, b"\0")
    return out
