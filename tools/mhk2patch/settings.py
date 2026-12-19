"""The commands that change a settings.dat (--unlock, --lock, --physics60, --v11-data,
--debug-hud, --player-name).
"""
import struct

from .consts import *
from .pe import read_file


def read_settings(settings_path):
    data = bytearray(read_file(settings_path))
    if len(data) != 0xFD0C or struct.unpack_from("<I", data, 0)[0] != 0x100:
        raise SystemExit("%s does not look like a Moorhuhn Kart 2 settings.dat" % settings_path)
    return data


def write_settings(settings_path, data):
    with open(settings_path, "wb") as f:
        f.write(data)


def tour_set(data, step, done):
    """Put the walkthrough at a step, no page of it waiting."""
    struct.pack_into("<4I", data, TOUR_MARK - 4, TOUR_MAGIC, step, done, 0)


def unlock(settings_path, tuning=False):
    """Open 50 cc to 250 cc (and with `tuning` the tuning class): the 'highest unlocked class'
    counter, and in each of these classes championship 2 and tracks 5-8 (one bit per class).
    With `tuning` the walkthrough is complete too."""
    data = read_settings(settings_path)
    off = 0xFD08 - 4   # file = GameParameters object without its vtable pointer
    old, bits = struct.unpack_from("<iI", data, off)
    new = max(old, 5 if tuning else 4)
    new_bits = bits | 0x1F
    struct.pack_into("<iI", data, off, new, new_bits)
    if tuning:
        tour_set(data, TOUR_STEPS, TOUR_DONE_ALL)
    write_settings(settings_path, data)
    print("%s: highest unlocked class %d -> %d, championship 2 open in classes %02Xh -> %02Xh"
          % (settings_path, old, new, bits, new_bits))


def lock(settings_path):
    """Lock 200 cc and up again, as before they were won: the 'highest unlocked class' counter
    goes down to 150 cc, championship 2 of 200 cc and 250 cc closes, and the switch
    'Alles freigeschaltet' goes off. The tuning class's bit stays: its values set it once, and
    the class stays hidden until the counter reaches it again. The walkthrough starts again: the
    settings it opens stay in the save and count again when it opens them. Records and phantoms stay."""
    data = read_settings(settings_path)
    off = 0xFD08 - 4   # file = GameParameters object without its vtable pointer
    old, bits = struct.unpack_from("<iI", data, off)
    new = min(old, 2)
    new_bits = bits & ~0x18
    struct.pack_into("<iI", data, off, new, new_bits)
    mark = UNLOCK_MARK - 4
    was_on = struct.unpack_from("<I", data, mark)[0] == UNLOCK_MAGIC
    struct.pack_into("<I", data, mark, 0)
    tour_set(data, 0, 0)
    write_settings(settings_path, data)
    print("%s: highest unlocked class %d -> %d, championship 2 open in classes %02Xh -> %02Xh, "
          "Alles freigeschaltet %s -> off" % (settings_path, old, new, bits, new_bits, "on" if was_on else "off"))


def physics60(settings_path, state):
    """Set the "60-FPS-Fahrphysik" switch the way the options menu does."""
    data = read_settings(settings_path)
    off = PHYS_FLAG_OFFSET + 1 - 4
    old = bytes(data[off:off + 3]) != struct.pack("<I", PHYS_OFF_MAGIC)[:3]
    data[off:off + 3] = struct.pack("<I", PHYS_MAGIC if state == "on" else PHYS_OFF_MAGIC)[:3]
    write_settings(settings_path, data)
    print("%s: 60 FPS physics %s -> %s" % (settings_path, "on" if old else "off", state))


def v11_data(settings_path, state):
    """Set the switch "V1.1-Daten" the way the options menu does (it acts at the next start)."""
    data = read_settings(settings_path)
    off = V11_MARK - 4
    old = struct.unpack_from("<I", data, off)[0] == V11_MAGIC
    struct.pack_into("<I", data, off, V11_MAGIC if state == "on" else 0)
    write_settings(settings_path, data)
    print("%s: V1.1 data %s -> %s" % (settings_path, "on" if old else "off", state))


def debug_hud(settings_path, state):
    """Set the switch of the debug display (no menu has it): player 1's values and the counters of
    the stats in the race HUD. The game reads settings.dat at its start and writes it at its end, so
    set it while the game is closed."""
    data = read_settings(settings_path)
    off = DBG_MARK - 4
    old = struct.unpack_from("<I", data, off)[0] == DBG_MAGIC
    struct.pack_into("<I", data, off, DBG_MAGIC if state == "on" else 0)
    write_settings(settings_path, data)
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
    write_settings(settings_path, data)
    print("%s: player name %s -> %r" % (settings_path, "(none)" if old is None else repr(old), name))
