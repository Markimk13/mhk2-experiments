"""Traps in the challenge of two players (1.14, #45; payload/traps.py): the item boxes in a time trial, the traps that lie
on the road at the finish of the first player's best try, and how they are laid again.
"""
from .extras import *
from .tuning import *

# The factory of the game's elements (fn 0x40E7D0) makes no PowerUpElement (an item box) while GameParameters +1Ch, the
# game mode, is 0 (time trial): mov ecx,[eax+1Ch]; test ecx,ecx; je: none.
TRAP_BOX_SITE, TRAP_BOX_ORIG = 0x0040EA9A, "8B 48 1C 85 C9"
# The traps: per kind its class (what the factory takes and the vtable), its sound flag (cleared: a road full of traps
# would sound at every start). A Wurfloch lies as it does behind its landing: +4Ch, the time it still flies, below 0.
# Vfuncs of an element: +18h its position (a pointer to 3 floats), +20h its rotation (to a quaternion x y z w).
TRAP_KINDS = {PU_HOLE: (0x00595C30, 0x0059AFBC, 0x68), PU_FAKE: (0x00595C80, 0x0059B0A4, 0x50), PU_XFIELD: (0x00595C68, 0x0059B704, 0x4C)}
assert tuple(TRAP_KINDS) == ITEM_TRAPS == tuple(range(PU_HOLE, PU_HOLE + 3))
TRAP_HOLE_FLIGHT, TRAP_HOLE_LANDED = 0x4C, -10.0
# A trap in memory: its kind (0: none, or it was hit), its position, its rotation; 32 bytes. TRAPS_N is more than a player lays
# in a try: a box comes back after 3 s.
TRAPS_N, TRAP_SIZE = 32, 32
assert 0 not in TRAP_KINDS
# The block of the traps: this head and the table. It stands behind the open round in its file (STR_TPR_FILE), and in memory
# the same way (km_tpfile, km_traphead, km_traps), so both are written at once. It is complete in itself: time is the best time that the
# traps belong to (its bits), count the traps that are left, sum the checksum of the whole block with 0 in its place (model.trap_sum).
TRAP_HEAD = ("magic", "version", "on", "time", "count", "sum")
TRAP_MAGIC, TRAP_VERSION = 0x31505254, 1                                # "TRP1"
TRAP_SUM_START, TRAP_SUM_MUL = 0x811C9DC5, 0x01000193                   # FNV-1a, over dwords
TRAP_BLOCK = 4 * len(TRAP_HEAD) + TRAPS_N * TRAP_SIZE
# km_trapon is the switch (0 off, 1 on) of the open round; it comes from the settings of the two players (TP_SET) until the first race of the round.
TRAP_MEM = (("km_traphead", 4 * len(TRAP_HEAD)), ("km_traps", TRAPS_N * TRAP_SIZE), ("km_trapon", 4), ("km_trapset", 4),       # ...; 1: the traps of this try are laid
            ("km_trapel", 4 * TRAPS_N))                                 # the element of each in this try (0: none)
# The line top right in the race: "Fallen" and their number, below the times.
TXT_TRAP_HUD = 1319
TRAP_HUD_Y, TRAP_HUD_Y_ALONE = 80.0, 60.0                               # times the HUD's y scale
STR_TRAP_FMT, STR_TRAP_TIME = "<scale 0.5>%d</scale>", "<scale 0.5>00:00:00</scale>"       # the number; what it ends below
