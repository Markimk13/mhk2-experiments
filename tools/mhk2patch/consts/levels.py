"""The 50 fixed levels of the tab "Level" of the challenges (issue #45, 1.14).

One line is one level: its seed (the stretch: the first digit is the track + 1) and the name of its preset. The order of
the lines is the order of the levels. To sort them anew, move the lines. To replace a level, change its line. Then:

1. `py -m unittest discover -s tests`: test_challenges.py checks the table (50 lines, seeds, presets with medals on the track,
   no line twice, no track twice in a row) and names the line that is wrong. Its fixture (LEVELS_CRC) holds the table as it was: put the
   new number there, so that the levels never change by mistake.
2. `py .claude/sandbox/tools/level_table.py` compares each line with what the computer karts really drove over that stretch
   (races recorded per preset and track): bronze must be clearly within reach.

A best time belongs to the seed and the preset, not to the number of the level. So a player keeps times and medals when the lines move, and
a level with a medal stays open. The driver is the player's choice. The table was picked with the recorded races: the presets go from
150 cc to Wahnsinn, the stretches from short and fast to long and winding ones.
"""
from .challenges import LV_LEVELS
from .presets import TUNE_PRESETS

CH_LEVELS = (
    (799437, "150 cc"),
    (810866, "150 cc"),
    (408024, "200 cc"),
    (110478, "150 cc"),
    (727496, "200 cc"),
    (606780, "Jupiter"),
    (313537, "150 cc"),
    (124928, "200 cc"),
    (279680, "250 cc"),
    (752344, "Rallye"),
    (846854, "200 cc"),
    (441033, "250 cc"),
    (660037, "Schwergewicht"),
    (737004, "300 cc"),
    (582488, "Jupiter"),
    (809474, "250 cc"),
    (676142, "Rallye"),
    (257412, "300 cc"),
    (467148, "Bremsversagen"),
    (301416, "250 cc"),
    (187944, "Mondfahrt"),
    (819895, "300 cc"),
    (441878, "Schwergewicht"),
    (555586, "Federleicht"),
    (356716, "Schwergewicht"),
    (118457, "300 cc"),
    (282477, "Bremsversagen"),
    (893868, "Formel 1"),
    (306290, "Jupiter"),
    (575846, "Formel 1"),
    (657869, "Federleicht"),
    (169591, "Bremsversagen"),
    (205845, "Rallye"),
    (491049, "Formel 1"),
    (510422, "Mondrakete"),
    (640680, "Rakete"),
    (342803, "Bremsversagen"),
    (462138, "Federleicht"),
    (186769, "Formel 1"),
    (520706, "Wahnsinn"),
    (741034, "Mondfahrt"),
    (354742, "Rakete"),
    (801588, "Wahnsinn"),
    (200401, "Mondrakete"),
    (598183, "Glatteis"),
    (309943, "Formel 1"),
    (405446, "Rakete"),
    (685685, "Mondrakete"),
    (776554, "Glatteis"),
    (292248, "Wahnsinn"),
)
CH_LEVEL_KEYS = tuple((seed, [n for n, _ in TUNE_PRESETS].index(name)) for seed, name in CH_LEVELS)      # (seed, the preset's number)
assert len(CH_LEVELS) == LV_LEVELS, "%d levels in place of %d" % (len(CH_LEVELS), LV_LEVELS)
