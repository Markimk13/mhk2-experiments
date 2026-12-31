"""The 48 fixed levels of the tab "Level" of the challenges (issue #45, 1.14).

One line is one level: its seed (the stretch: the first digit is the track + 1) and the name of its preset. The order of
the lines is the order of the levels. They come in packs of 8. Each pack has every track once, in the order of the game: Moorhuhn X, Winter,
Insel, Ägypten, Fabrik, Bergwerk, Burg, Sumpf. So level n has the track (n - 1) mod 8, and a line can only trade places with
one of the same track. From pack to pack the presets get faster and the stretches longer. To replace a level, change its line. Then:

1. `py -m unittest discover -s tests`: test_challenges.py checks the table (48 lines, seeds, presets with medals on the track,
   no line twice, the tracks of every pack) and names the line that is wrong. Its fixture (LEVELS_CRC) holds the table as it was: put the
   new number there, so that the levels never change by mistake.
2. `py sandbox/tools/level_table.py` compares each line with what the computer karts really drove over that stretch
   (races recorded per preset and track): bronze must be clearly within reach.

A best time belongs to the seed and the preset, not to the number of the level. So a player keeps times and medals when the lines move, and
a level with a medal stays open. The driver is the player's choice. The table was picked with the recorded races.
"""
from .challenges import LV_LEVELS
from .presets import TUNE_PRESETS

CH_LEVELS = (
    # pack 1: levels 1 to 8, shown as 1.1 to 1.8
    (110478, "150 cc"),
    (279680, "250 cc"),
    (313537, "150 cc"),
    (408024, "200 cc"),
    (582488, "Jupiter"),
    (606780, "Jupiter"),
    (799437, "150 cc"),
    (810866, "150 cc"),
    # pack 2: levels 9 to 16, shown as 2.1 to 2.8
    (124928, "200 cc"),
    (257412, "300 cc"),
    (356716, "Schwergewicht"),
    (467148, "Bremsversagen"),
    (555586, "Federleicht"),
    (676142, "Rallye"),
    (727496, "200 cc"),
    (846854, "200 cc"),
    # pack 3: levels 17 to 24, shown as 3.1 to 3.8
    (187944, "Formel 1"),
    (282477, "Bremsversagen"),
    (301416, "250 cc"),
    (441878, "Schwergewicht"),
    (575846, "Mondfahrt"),                 # (level_table.py finds no clean pass: most karts fall at 55/64 of the lap; 23.3 to 42 s with that)
    (660037, "Schwergewicht"),
    (752344, "Rallye"),
    (809474, "250 cc"),
    # pack 4: levels 25 to 32, shown as 4.1 to 4.8
    (118457, "300 cc"),
    (205845, "Rallye"),
    (342803, "Bremsversagen"),
    (491049, "Formel 1"),
    (510422, "Mondrakete"),
    (657869, "Federleicht"),
    (737004, "300 cc"),
    (819895, "300 cc"),
    # pack 5: levels 33 to 40, shown as 5.1 to 5.8
    (169591, "Bremsversagen"),
    (200401, "Mondrakete"),
    (354742, "Rakete"),
    (462138, "Federleicht"),
    (520706, "Wahnsinn"),
    (640680, "Rakete"),
    (741034, "Mondfahrt"),
    (893868, "Formel 1"),
    # pack 6: levels 41 to 48, shown as 6.1 to 6.8
    (186769, "Formel 1"),
    (292248, "Wahnsinn"),
    (309943, "Formel 1"),
    (405446, "Rakete"),
    (598183, "Glatteis"),
    (685685, "Mondrakete"),
    (776554, "Glatteis"),
    (801588, "Wahnsinn"),
)
CH_LEVEL_KEYS = tuple((seed, [n for n, _ in TUNE_PRESETS].index(name)) for seed, name in CH_LEVELS)      # (seed, the preset's number)
assert len(CH_LEVELS) == LV_LEVELS, "%d levels in place of %d" % (len(CH_LEVELS), LV_LEVELS)
