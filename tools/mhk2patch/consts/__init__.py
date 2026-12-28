"""Every constant of the patcher: addresses and offsets in the game, the patch's own
memory and settings.dat fields, text ids, page layouts, tables. One module per area,
in an order in which each may use the ones before it; `from .consts import *` gives all.
"""
from .tuning import *
from .challenges import *
from .presets import *
from .levels import *
from .extras import *
from .game import *
from .traps import *
from .menu import *
from .language import *

import types as _types

# What `from .consts import *` gives: the constants and their functions, not the modules
# (payload has modules of the same names: presets, challenges, menu).
__all__ = [_name for _name, _value in list(globals().items())
           if not _name.startswith("_") and not isinstance(_value, _types.ModuleType)]
