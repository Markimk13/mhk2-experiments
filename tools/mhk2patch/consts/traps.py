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
# km_trapon is the switch (0 off, the default; 1 on), in memory only, until the page of the two has a row for it.
TRAP_MEM = (("km_trapon", 4), ("km_trapset", 4),          # ...; 1: the traps of this try are laid
            ("km_traps", TRAPS_N * TRAP_SIZE), ("km_trapel", 4 * TRAPS_N))      # ...; the element of each in this try (0: none)
