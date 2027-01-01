"""The patched exe's facts, the new classes, and the tuning class: its values, pages, the page
"Gegner", downforce and gravity, the championship page, "Am Limit", the edit page, the top
speed model's numbers, the speed in the race.
"""
import struct

ORIGINAL_SHA256 = "272bfad50336ec4c"  # first 16 hex digits are enough to pin the build
ORIGINAL_SIZE = 0x224000
IMAGE_BASE = 0x400000
SECTION_NAME = b".mod200\0"
SECTION_RVA = 0x4C0000          # == SizeOfImage of the original
SECTION_RAW = ORIGINAL_SIZE     # appended at the end of the file
SECTION_ALIGN = 0x1000          # SectionAlignment and FileAlignment of the original exe


def section_size(code_len):
    """The section's size: the code rounded up to SECTION_ALIGN, so it grows with the code."""
    return -(-code_len // SECTION_ALIGN) * SECTION_ALIGN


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
    (-125, 200, 10, -125),      # Gegner "Tempo": the computer karts' throttle, above 100 their pull (see AI_CATCHUP);
)                               # the lowest step is "Standard" (OPP_STANDARD), the class's own pace; steps: TEMPO_STEPS
KART_ROWS = 7                   # the first seven values are on the page "Kart"
PRESET_VALUES = 8               # the values of the tuning class in a preset's words (built-in or own slot): "Kart" and "Welt"
ROW_GRAVITY, ROW_OPP = 8, 9     # rows of the pages "Welt" and "Gegner"
EDIT_ROWS = PRESET_VALUES       # the rows of the edit page
# "Gegner" (patch 1.10: a page of its own behind the championship page, for every class; in 1.9 a
# page of the tuning class, and "Tempo" a value of its presets) has two rows. "Tempo" is the ninth
# value. The second row (patch 1.10): how many of the six computer karts drive the learned
# way (the geometric driver's tables, see GEO_DRIVER and .claude/notes/mhk2-computer-kart-ai.md);
# kart numbers 1..N do. Its dword follows the nine values, its line follows the nine in the rows
# table. Neither is a value of a preset, and "Am Limit" counts neither.
ROW_NEW = 10
NEW_ROW = (0, 6, 1, 0)          # (minimum, maximum, step, default)
# The third row (issue #16): the karts of a race with computer karts, 2 to 50 (KARTS_MIN,
# KARTS_MAX in consts/menu.py; 7 is the game's, KARTS_STOCK; below 7 since 1.14-pre16, user
# 2026-12-12: "also allow only 1-5 opponents"). Two players race with at least KARTS_MIN_2P.
# Below KARTS_MIN the value KARTS_RANDOM, "Zufall" (1.14-pre18, user 2026-12-12): every race
# start draws 1..49 computer karts (two players 1..48); a championship keeps the draw of its
# first race (kart_count, km_rand). Kart numbers 7 and up are copies of the computer
# karts ("Hank 2"). Its dword follows the second row's. The page's order is OPP_ITEM_ROWS
# (tune_item_row and sub_build map item n to it with opp_item_map; rows 9..13 exist only there).
ROW_KARTS = 11
KARTS_ROW = (1, 50, 1, 7)
KARTS_RANDOM = 1
# The fourth row (issue #16, user 2026-12-06): "Startplatz", where the human players start in a
# championship: 0 by the standings (the game's), 1 at the back of every race. Its dword follows
# the third row's; the page shows it last (rows 10 and 11 swap, 12 stays).
ROW_STARTPOS = 12
STARTPOS_ROW = (0, 1, 1, 0)
# Per character (issue #41, user 2026-12-07: "allow to decide per character who gets the
# verbesserte gegner flag and who not, same for Tempo ... still keep the simple settings as
# defaults"). The fifth row of "Gegner", "Pro Fahrer" (row 13): 0 the simple rows count (the
# default), 1 every character has its own "Tempo" and "Verbessert" (rows 14..20 and 21..27, in
# the order of the characters, TXT_CH_CHAR0; copies of a kart drive as their character). Those
# 14 rows are on a page of their own, "Fahrer" (PAGE_CHARS), opened by a button of "Gegner".
# Their dwords are not behind the tuning values (no room there) but in a highscore entry of
# their own (CHARS_BASE). "Verbesserte Fahrer" counts characters since then: the computer karts
# whose slot is among the first N computer slots, with their copies.
# Since #41 point 2 there are presets of these values; since the user's rework of 2026-12-13
# ("doch nur mit An/Aus machen und die Figuren page sollte gleich aufgebaut sein wie die Tuning
# pages (eine Liste, eine Details-Seite)") the row is 0 "Aus" / 1 "An" again, and the button
# "Fahrer" opens a list of presets (PAGE_FIGL, as the tuning page) with the table of values as its
# details page (PAGE_CHARS). See CHAR_PRESETS below.
ROW_PERCHAR = 13
PERCHAR_OFF, PERCHAR_ON = 0, 1
CHARS = 7                       # the characters of the game
ROW_CHAR_TEMPO = 14             # rows 14..20: "Tempo" of each character
ROW_CHAR_SMART = ROW_CHAR_TEMPO + CHARS     # rows 21..27: "Verbessert" of each character
SMART_ROW = (0, 1, 1, 0)
# "An" of each character (rows 28..34, issue #41, user 2026-12-13: "switch characters on/off"):
# with "Pro Fahrer" the computer karts take only characters that are on (model.char_order), a
# human's character too; the last one that is on cannot be switched off (chars_keep_one). 1 = on,
# the default. Their dwords follow those of "Verbessert"; a save without them gets the default
# once (CHARS_ON_MARK).
ROW_CHAR_ON = ROW_CHAR_SMART + CHARS
PERCHAR_ROW = (PERCHAR_OFF, PERCHAR_ON, 1, PERCHAR_OFF)
ON_ROW = (0, 1, 1, 1)
# "Größe" of each character (rows 35..41) and of the human players' karts, the row "Du" (42)
# (#41 point 4, a first step of #19; user 2026-12-13: "only the look and the collision box"): the
# drawn model and the chassis box of the kart in percent, SIZE_STEPS (50 to 200 until 1.14-pre399). Mass, wheels,
# suspension and handling stay. They count only with "Pro Fahrer" on and in races with computer
# karts (championship, single race), never in a time trial or a challenge, so records and
# phantoms stay clean (kart_size_on). Since the rework of 2026-12-13 the presets set them too.
# Their dwords follow those of "An"; a save without them gets 100 % once (CHARS_SIZE_MARK).
ROW_CHAR_SIZE = ROW_CHAR_ON + CHARS
ROW_SIZE_DU = ROW_CHAR_SIZE + CHARS
SIZE_STD = 100
# The percents of "Größe" and "Stärke" (user 2026-12-29: "ist es möglich die gegner grösse (und meine) auf 25-400 zu
# erweitern?"): steps of 10 up to 200 as before, above it of 25. One byte holds a value: as a code, the percent itself up
# to SIZE_FINE, above it one code per SIZE_COARSE (201: 225 %). So every value of an older save means what it meant.
SIZE_FINE, SIZE_COARSE = 200, 25
SIZE_STEPS = (25, 30) + tuple(range(40, SIZE_FINE + 1, 10)) + tuple(range(SIZE_FINE + SIZE_COARSE, 401, SIZE_COARSE))


def size_code(percent):
    """The byte that stands for a percent of SIZE_STEPS (or any whole one up to SIZE_FINE)."""
    return percent if percent <= SIZE_FINE else SIZE_FINE + (percent - SIZE_FINE) // SIZE_COARSE


def size_pct(code):
    """The percent that a code stands for (size_pct in payload/kart_size.py)."""
    return code if code <= SIZE_FINE else SIZE_FINE + (code - SIZE_FINE) * SIZE_COARSE


SIZE_CODES = tuple(map(size_code, SIZE_STEPS))
SIZE_ROW = (SIZE_CODES[0], SIZE_CODES[-1], 10, SIZE_STD)      # as codes; the steps come from SIZE_CODES (tempo_add)
assert tuple(map(size_pct, SIZE_CODES)) == SIZE_STEPS == tuple(sorted(SIZE_STEPS)) and SIZE_CODES[-1] < 256
ROW_LAST = ROW_SIZE_DU
# The page "Items" (issue #43, PAGE_ITEMS, opened by a button of the championship page under
# "Gegner"): rows 43.. behind the rows of "Fahrer", in a highscore entry of their own (ITEMS_BASE).
# "Neue Box" (43): the time until a taken item box comes back, in tenths of a second, 1 to 5 s in
# steps of 0.5 s; the game's own is 3.0 s (GameSettings +24h, measured 2026-12-14). "Spezial-Items"
# (44): the chance in percent that an item a kart draws is a special one, SPECIAL_K times as strong
# (Größe: Wurfloch, X-Feld, Fakebox, Glibberkugel; Dauer: Schutzschild, Turbodose, Blaulicht;
# Reichweite: Lenkrakete). Both count only where "Gegner" counts, in championships (items_on).
ROW_ITEM_RESPAWN = ROW_LAST + 1
ROW_ITEM_SPECIAL = ROW_ITEM_RESPAWN + 1
RESPAWN_STD = 30                # the game's 3.0 s
RESPAWN_ROW = (10, 50, 5, RESPAWN_STD)
SPECIAL_ROW = (0, 100, 10, 0)
SPECIAL_K = 3.0
# #43 point 3: the row "Pro Item" (45, Aus / An) and the settings per item. With "Pro Item" on, the
# page "Items" shows a button "Items: <the chosen entry>" in the place of "Spezial-Items"; it opens
# the list of presets (PAGE_ITML), "Bearbeiten" there the grid of the settings per item (PAGE_ITEMD).
# The grid's cells are rows 46.. (ROW_ITEM_CELL0), one per column and item that has the setting,
# column by column (ITEM_COLS, ITEM_COL_ITEMS): "Anteil" (how often a kart draws the item; the
# shares are weights, 0..100 in steps of 5, the patch draws rand(sum); all 0 = the game's draw by
# place), "Spezial" (the chance in % that the item is a special one, in place of "Spezial-Items"),
# then the strengths: in % of the game's value "Größe" (the hit reach and the look), "Schub" (the
# part of the speed factors above 1), "Treffer" (how long a hit kart stops, spins or stays slow) and
# "Reichweite" (the rocket's life and search, the Glibberkugel's and the Wurfloch's throw); in seconds
# (ITEM_SECS_STD) "Dauer" (the own kart's effect). "Liegezeit" (point 4, ITEM_COL_LIFE): how long a
# placed Wurfloch, Fakebox or X-Feld stays on the track before it goes away, in seconds (LIFE_ROW); 0
# is "Nie", the game's own (they stay until a kart drives into them). Its three cells are in the room point 3 kept.
# "Tempo" (ITEM_COL_SPEED, user 2026-12-24: "kann man bei der rakete ihren speed einstellen?"): how fast the Lenkrakete
# flies, in % of the game's 70 and 90 units/s. Its cell is behind all others, so the cells of the saves before keep their places
# (ITEM_CELLS_36). And "Reichweite" of the Lenkrakete is its size too ("würde da kein eigenes setting machen, sondern
# das Reichweite setting für die grösse nehmen").
ROW_ITEM_PERITEM = ROW_ITEM_SPECIAL + 1
PERITEM_ROW = (0, 1, 1, 0)
ITEMS_N = 8                     # the game's items 0 Lenkrakete .. 7 Turbodose (PU_*)
ITEM_COLS = ("share", "special", "size", "dur", "push", "hit", "reach", "life", "speed")
ITEM_COL_SHARE, ITEM_COL_SPECIAL, ITEM_COL_SIZE, ITEM_COL_DUR, ITEM_COL_PUSH, ITEM_COL_HIT, ITEM_COL_REACH, \
    ITEM_COL_LIFE, ITEM_COL_SPEED = range(9)
ITEM_COL_ITEMS = (tuple(range(ITEMS_N)), tuple(range(ITEMS_N)),
                  (1, 4, 5, 6),         # Größe: Glibberkugel, Wurfloch, Fakebox, X-Feld
                  (2, 3, 7),            # Dauer: Blaulicht, Schutzschild, Turbodose
                  (2, 7),               # Schub: Blaulicht, Turbodose
                  (0, 1, 4, 5, 6),      # Treffer: Lenkrakete, Glibberkugel, Wurfloch, Fakebox, X-Feld
                  (0, 1, 4),            # Reichweite: Lenkrakete, Glibberkugel, Wurfloch
                  (4, 5, 6),            # Liegezeit: Wurfloch, Fakebox, X-Feld
                  (0,))                 # Tempo: Lenkrakete
ITEM_CELLS = tuple((c, item) for c, items in enumerate(ITEM_COL_ITEMS) for item in items)
ROW_ITEM_CELL0 = ROW_ITEM_PERITEM + 1
ROW_ITEM_LAST = ROW_ITEM_CELL0 + len(ITEM_CELLS) - 1
ITEM_CELLS_36 = 36                # the cells of the builds up to 1.14-pre219: all but "Tempo", the last one
ITEM_CELLS_LIFE = len(ITEM_COL_ITEMS[ITEM_COL_LIFE])   # the last of them: "Liegezeit" (point 4)
ITEM_CELL_LIFE0 = ITEM_CELLS_36 - ITEM_CELLS_LIFE
assert ITEM_CELLS[ITEM_CELL_LIFE0:] == tuple((ITEM_COL_LIFE, i) for i in ITEM_COL_ITEMS[ITEM_COL_LIFE]) + ((ITEM_COL_SPEED, 0),)
ITEM_FACTOR_COLS = tuple(range(ITEM_COL_SIZE, ITEM_COL_LIFE)) + (ITEM_COL_SPEED,)      # the strengths with a value of the game's (ITEM_FX)
assert ROW_ITEM_LAST < 0x80     # rows are compared as imm8


def item_cell_row(col, item):
    """The row of the cell of column `col` and item `item` of the grid (None: the item has no such setting)."""
    return ROW_ITEM_CELL0 + ITEM_CELLS.index((col, item)) if (col, item) in ITEM_CELLS else None


# The grid since the follow-up of 2026-12-14 (user: "item settings page is too full. too many values
# on one page"; proposal C, user: "Build C"): it keeps the arrow cells of "Anteil" and "Spezial"
# (ITEMD_CELLS, rows ROW_ITEM_CELL0 .. ROW_ITEMD_END - 1) and gets a column "Stärken": per item a
# button, "geändert" or "wie im Spiel", that opens the details page PAGE_ITEMX with the item's
# strengths as rows (itemx_rows), and a last row "Alle Items" (ITEMX_ALL) whose button opens the
# same page with one row per strength for every item that has it: rows ROW_ITEM_ALL0 .. ROW_VALUE_LAST,
# without storage of their own. Such a row shows the value of its column's first item
# (item_all_first), or "verschieden" while the column's values differ, and a step writes the new
# value into every cell of the column (items_edit). The details page's items 0 .. ITEMX_SLOTS - 1
# show the sub rows ROW_ITEMX0 + k, which opp_item_map turns into the k-th row of itemx_rows(the
# chosen item, ITEMX_SEL); an item with fewer strengths has empty labels in the rest. "Alle Items"
# is in % of each item's own value in every column but "Liegezeit", also for "Dauer", whose cells hold seconds.
ITEMD_CELLS = 2 * ITEMS_N
assert ITEM_CELLS[:ITEMD_CELLS] == tuple((c, i) for c in (ITEM_COL_SHARE, ITEM_COL_SPECIAL) for i in range(ITEMS_N))
ROW_ITEMD_END = ROW_ITEM_CELL0 + ITEMD_CELLS
ITEM_STR_COLS = tuple(range(ITEM_COL_SIZE, len(ITEM_COLS)))
ROW_ITEM_ALL0 = ROW_ITEM_LAST + 1
ROW_VALUE_LAST = ROW_ITEM_ALL0 + len(ITEM_STR_COLS) - 1     # the last row of "Items" (the rows of "Alle Items" end here)
ITEMX_ALL = ITEMS_N             # "Alle Items": the ninth row of the grid
ITEMD_ROWS = ITEMS_N + 1
ITEMX_SLOTS = len(ITEM_STR_COLS)
ITEMX_STRIDE = 8                # itemx_tab: the rows of each item, 0-terminated
# The resets (1.14; user 2026-12-22, in place of "Runterfall-Zeit" of the tuning class: "herunterfallen setting aufsplitten in
# wasser, strecke reset und manueller reset", "Tab Gegner"): how long a kart waits until it is back on the road, in tenths of
# a second, three rows of "Gegner" that count in championships of every class. ROW_FALL: after a fall into water or the deep
# (the game's drop: car animation 15, FALL_STORE); RESET_STD, the game's own time, is the length of the drop animation, per
# character 1.12 to 1.44 s. ROW_BORDER: when it touches the border of the track (surface kind 4), ROW_KEY: after the
# reset key; both at once in the game. The Wurfloch's hit (also animation 15) keeps its own "Treffer".
# The first row of their tab "Strecke" (until 1.14-pre207 "Reset") is ROW_LAPS, the laps of a championship race (payload/laps.py;
# user 2026-12-23: "den reset tab nach Strecke umbenennen und als 1. punkt die Rundenzahl mit werten 1-5 erlauben").
ROW_LAPS = ROW_VALUE_LAST + 1
LAPS_STD, LAPS_MAX = 3, 5
LAPS_ROW = (1, LAPS_MAX, 1, LAPS_STD)
# "Schwerkraft" of that tab (1.14, #20; user 2027-01-01: "move the Gravity setting to the Tracks tab", and "No, keep it there too"
# for the tuning class): the gravity of every race of a championship, in every class, in % of the game's. TRACK_GRAV_STD ("Standard"):
# the class's own, in the tuning class the value of its preset. Saved at TRACK_GRAV_VALUE (world_gravity, track_grav).
ROW_TRACK_GRAV = ROW_LAPS + 1
TRACK_GRAV_STD = 0
TRACK_GRAV_ROW = (TRACK_GRAV_STD, TUNE_ROWS[ROW_GRAVITY - 1][1], TUNE_ROWS[ROW_GRAVITY - 1][2], TRACK_GRAV_STD)
ROW_FALL, ROW_BORDER, ROW_KEY = RESET_ROWS = tuple(range(ROW_TRACK_GRAV + 1, ROW_TRACK_GRAV + 4))
TRACK_ROWS = (ROW_LAPS, ROW_TRACK_GRAV) + RESET_ROWS
RESET_STD, RESET_STEP, RESET_MAX = -5, 5, 100
RESET_TABLE = ((RESET_STD, RESET_MAX, RESET_STEP, RESET_STD),) + ((0, RESET_MAX, RESET_STEP, 0),) * 2
RESET_DEFAULTS = tuple(row[3] for row in RESET_TABLE)
TRACK_DEFAULTS = (LAPS_STD, TRACK_GRAV_STD) + RESET_DEFAULTS      # of TRACK_ROWS
# "Abkürzungen" of "Gegner" (#47): do the computer karts take shortcuts (geo_driver.asm, "Routes"; payload/routes.py)? Its
# value is saved apart from the others (ROUTES_VALUE), as there is no room behind "Startplatz".
ROW_ROUTES = ROW_KEY + 1
ROUTES_ROW = (0, 1, 1, 0)
# "Größe" of "Gegner" (1.14, #41; user 2026-12-30: "wenn pro Gegner aus ist, dass man dann die grösse (aller karts) nicht
# auswählen kann, sollte dort noch als weitere option existieren"): one size for all karts, the players' too, only while
# "Pro Fahrer" is off (size_all). A code as "Größe" of "Fahrer" (SIZE_ROW); the strength follows it. Saved at SIZE_ALL_VALUE.
ROW_SIZE_ALL = ROW_ROUTES + 1
# "Größe", "Treffer" and "Dauer" of "Items" (1.14, #43; user 2026-12-30: "ohne item varianten würden glaub doch grösse und
# treffer sinn machen", "ok, passt dann die 3 neuen zeilen für die items"): one strength for every item that has it
# (ITEMS_ALL_COLS), in % of the game's, only while "Pro Item" is off, in championships (items_all, var_load). "Spezial-Items" is
# on top of it: three times as large and as long. "Dauer" in %, as in "Alle Items". Saved at ITEMS_ALL_VALUES.
ROW_ITEMS_SIZE = ROW_SIZE_ALL + 1
ITEMS_ALL_ROWS = tuple(range(ROW_ITEMS_SIZE, ROW_ITEMS_SIZE + 3))
ITEMS_ALL_COLS = (ITEM_COL_SIZE, ITEM_COL_HIT, ITEM_COL_DUR)
# "Stärke" of each character and of "Du" (1.14, #41; user 2026-12-21: "add figur setting stärke, next to size",
# "Weight in crashes"): the mass of the kart in percent, so a strong kart pushes the others away; every force
# and torque that goes with the mass is scaled with it, so alone on the track it drives the same (kart_scale).
# STR_FOLLOW, the default: "wie Größe", as heavy as its size, as before this setting. The eight rows (ROW_CHAR_STR ..
# ROW_STR_DU) have no dword of their own: the value sits in the second byte of the "Größe" of the same character
# (char_size_pack), as its place in STR_CODES: 0 for STR_FOLLOW, 1..16 for 50..200 % as before the wider range, then
# what is above and below. So a save, an own slot and a preset from before hold "wie Größe", and whatever compares or
# copies the 29 values handles both. Below 80h: the own slots and the presets keep signed words.
ROW_CHAR_STR = ITEMS_ALL_ROWS[-1] + 1
ROW_STR_DU = ROW_CHAR_STR + CHARS
STR_FOLLOW = 0
STR_CODES = (STR_FOLLOW,) + tuple(c for c in SIZE_CODES if c >= 50) + tuple(c for c in SIZE_CODES if c < 50)    # as codes of "Größe"
STR_ROW = (STR_FOLLOW, len(STR_CODES) - 1, 1, STR_FOLLOW)      # places in STR_CODES; the steps go by the percent
assert STR_CODES[1:17] == tuple(range(50, 201, 10)) and len(STR_CODES) == len(SIZE_CODES) + 1 <= 0x80
ROW_ROWS = ROW_STR_DU           # the rows with a value (tune_rows, TXT_INFO): 1..ROW_ROWS


def char_size_pack(size, strength=STR_FOLLOW):
    """The stored value of "Größe" (percent) with "Stärke" (percent, or STR_FOLLOW) in its second byte."""
    return size_code(size) | STR_CODES.index(size_code(strength)) << 8


def char_size_split(value):
    """A stored value of "Größe" -> (size, strength), in percent; strength STR_FOLLOW: as the size (str_code, also for a
    place behind the end of STR_CODES)."""
    n = (value & 0xFFFFFFFF) >> 8
    return size_pct(value & 0xFF), size_pct(STR_CODES[n]) if n < len(STR_CODES) else STR_FOLLOW


ROW_ITEMX0 = ROW_ROWS + 1
assert ROW_ITEMX0 + ITEMX_SLOTS <= 0x80 and ITEMX_SLOTS < ITEMX_STRIDE
# The page "Items": its items are the sub rows ROW_ITEMSX0 + n, which opp_item_map turns into ITEMS_ITEM_ROWS[n].
ROW_ITEMSX0 = ROW_ITEMX0 + ITEMX_SLOTS
ITEMS_ROWS = 6
# The page "Gegner": its items are the sub rows ROW_OPPX0 + n, which opp_item_map turns into OPP_ITEM_ROWS[n].
ROW_OPPX0 = ROW_ITEMSX0 + ITEMS_ROWS
OPP_ROWS = 7
# The page "Fahrer": its items are the sub rows ROW_CHARSX0 + n, which opp_item_map turns into CHARS_ITEM_ROWS[n].
# They go past 7Fh, so these are compared as imm32.
ROW_CHARSX0 = ROW_OPPX0 + OPP_ROWS


def item_row_col(row):
    """The column of a cell row or of a row of "Alle Items" (None for any other row)."""
    if ROW_ITEM_CELL0 <= row <= ROW_ITEM_LAST:
        return ITEM_CELLS[row - ROW_ITEM_CELL0][0]
    if ROW_ITEM_ALL0 <= row <= ROW_VALUE_LAST:
        return ITEM_STR_COLS[row - ROW_ITEM_ALL0]
    return None


def itemx_rows(item):
    """The rows of the details page of item `item` (0..7), or of "Alle Items" (ITEMX_ALL)."""
    if item == ITEMX_ALL:
        return tuple(range(ROW_ITEM_ALL0, ROW_VALUE_LAST + 1))
    return tuple(r for r in (item_cell_row(c, item) for c in ITEM_STR_COLS) if r is not None)


def item_all_first(row):
    """The cell whose value a row of "Alle Items" shows (and steps from): its column's first item."""
    col = item_row_col(row)
    return item_cell_row(col, ITEM_COL_ITEMS[col][0])


SHARE_ROW = (0, 100, 5, 0)
# The strengths in % of the game's value. Up to ITEM_LOCKED times it in steps of 25 %, above in steps of 100 %, up to
# ITEM_STRONG times it (1.14, the user 2026-12-21: "can the ranges be extended that Spezial 400% is covered?":
# 400 % x SPECIAL_K). Until the variants are open (TOUR_VARS) the pages stop at ITEM_LOCKED times it, as before.
ITEM_LOCKED, ITEM_STRONG = 4, 12
FACTOR_ROW = (0, 100 * ITEM_STRONG, 25, 100)
FACTOR_STEP2 = 100
LIFE_ROW = (0, 60, 5, 0)        # "Liegezeit" in s: 0 "Nie" (the game's), 5 .. 60
# "Dauer" in seconds (user 2026-12-18: "change the values for items from relative to absolute",
# "Dauer+Liegezeit should be seconds", "keep Alle Items in %"): the cells hold hundredths of a second,
# because every 25 % of each of the game's times (ITEM_SECS_STD) is a whole number of them: no
# conversion between % and seconds rounds (the presets, "Alle Items", the saves of ITEMS4_OLD with %
# in these cells). Shown in tenths (item_secs). 0 to 4 times the game's time; a step goes to the next
# multiple of ITEM_SECS_STEP (item_step). "Treffer" stays in % (user 2026-12-19: "we should keep
# percentage for it and show a short description about the 100% time in there"), because the
# characters have their own lengths of a hit (hit_time).
ITEM_SECS_STD = {(ITEM_COL_DUR, 2): 800, (ITEM_COL_DUR, 3): 1500, (ITEM_COL_DUR, 7): 500}
ITEM_SECS_STEP = {ITEM_COL_DUR: 100}
ITEM_SECS_STEP2 = 500            # above ITEM_LOCKED times the game's time
# The builds with ITEMS5_OLD had "Treffer" in hundredths of a second too, with these as the game's.
ITEM5_HIT_STD = {0: 300, 1: 300, 4: 128, 5: 300, 6: 200}
assert tuple(ITEM5_HIT_STD) == ITEM_COL_ITEMS[ITEM_COL_HIT]


def item_cell_table(cell):
    """Minimum, maximum, step and the game's value of cell (column, item) (its entry in tune_rows)."""
    col = cell[0]
    if col in ITEM_SECS_STEP:
        return 0, ITEM_STRONG * ITEM_SECS_STD[cell], ITEM_SECS_STEP[col], ITEM_SECS_STD[cell]
    return {ITEM_COL_SHARE: SHARE_ROW, ITEM_COL_SPECIAL: SPECIAL_ROW, ITEM_COL_LIFE: LIFE_ROW}.get(col, FACTOR_ROW)


def item_from_pct(cell, value):
    """The value of cell (column, item) at `value` % of the game's (item_from_pct); in a column whose
    game's value is 0 (the shares, the special chances, "Liegezeit") the value itself."""
    std = item_cell_table(cell)[3]
    return value * std // 100 if std else value


def item_pct(cell, value):
    """The cell's value in % of the game's, rounded down (item_pct_of); "Liegezeit" and so on: itself."""
    std = item_cell_table(cell)[3]
    return value * 100 // std if std else value


assert set(ITEM_SECS_STD) == {cell for cell in ITEM_CELLS if cell[0] in ITEM_SECS_STEP}
assert all(std * FACTOR_ROW[2] % 100 == 0 and ITEM_STRONG * std < 0x8000 for std in ITEM_SECS_STD.values())
# The variants of an item (1.14, the user 2026-12-21: "mehrere varianten für dasselbe item, was dann zufall
# entscheidet"; "all strengths"): up to VAR_MAX per item. A kart that draws the item gets one of them by chance:
# each has a share like the items themselves (0 to 100; the user 2026-12-23: "absolutwert auswählen, und prozentwert
# berechnen"; before, percents that added up to 100), its own strengths and its own mark in the HUD, a colour and a size of the
# icon (VAR_LOOKS: colour | size << 4). Variant 0, "Normal", has the cells of the grid as its strengths. While the player
# has not changed an item's variants it has two: "Normal" and "Spezial", which is SPECIAL_K times as strong where the
# special items of the builds before were (var_mult), gold and large, and comes with the chance of the
# cell "Spezial" (without "Pro Item": of the row "Spezial-Items"). So old saves, own slots and presets play as before.
VAR_MAX = 5
VAR_STRENGTHS = 4               # the most strengths an item has (the Wurfloch)
VAR_COLORS = ("normal", "blue", "gold")
VAR_SIZES = ("small", "normal", "large")
VAR_LOOK_STD, VAR_LOOK_SPECIAL = 0 | 1 << 4, 2 | 2 << 4
VAR_SHARE_NEW = 10              # the share of a new variant
# the looks a new variant takes: the first that no other one of the item has
VAR_NEW_LOOKS = (1 | 1 << 4, 2 | 1 << 4, 1 | 0 << 4, 2 | 2 << 4, 1 | 2 << 4, 2 | 0 << 4, 0 | 0 << 4, 0 | 2 << 4, VAR_LOOK_STD)
assert sorted(VAR_NEW_LOOKS) == sorted(c | s << 4 for c in range(len(VAR_COLORS)) for s in range(len(VAR_SIZES)))


# The looks in the order in which left and right go through them on the page: normal, blue, gold, each small, normal, large
VAR_LOOKS = tuple(c | s << 4 for c in range(len(VAR_COLORS)) for s in range(len(VAR_SIZES)))


# "Anzahl" (user 2026-12-29: "pro variante kann man noch die anzahl 1-5 mitgeben"): how many times a kart can use the item it got.
# It belongs to the look of a variant (look_num, var_num): number - 1 above the look's byte, in a save in the bits of that
# byte that no look has (look_pack, look_unpack; 0 in every save from before: once).
NUM_MAX = 5
NUM_BITS = 0xCC


def look_num(look, n):
    """The look with the number n (1..NUM_MAX) in place of its own."""
    return look & 0xFF | n - 1 << 8


def var_num(look):
    """How many times the item of a variant with this look can be used."""
    return (look >> 8) + 1


def look_pack(look):
    """The byte of a look with its number in a save (look_pack)."""
    n = look >> 8
    return look & 0x33 | (n & 3) << 2 | (n & 0xC) << 4


def look_unpack(byte):
    """The look with its number of a byte in a save (look_unpack); a number above NUM_MAX counts as 1."""
    n = (byte & 0x0C) >> 2 | (byte & 0xC0) >> 4
    return byte & 0x33 | (n if n < NUM_MAX else 0) << 8


assert not any(look & NUM_BITS for look in VAR_LOOKS)
assert all(look_unpack(look_pack(look_num(look, n))) == look_num(look, n) for look in VAR_LOOKS for n in range(1, NUM_MAX + 1))


def var_mult(cell):
    """How many times as strong "Spezial" is in this cell: the special items grew in "Größe" and "Dauer", and the
    Lenkrakete in "Reichweite"."""
    return int(SPECIAL_K) if cell[0] in (ITEM_COL_SIZE, ITEM_COL_DUR) or cell == (ITEM_COL_REACH, 0) else 1


def var_cells(item):
    """The cells (their indexes in ITEM_CELLS) of the strengths of an item, in the order of its page."""
    return tuple(ITEM_CELLS.index((c, item)) for c in ITEM_STR_COLS if (c, item) in ITEM_CELLS)


assert max(len(var_cells(i)) for i in range(ITEMS_N)) == VAR_STRENGTHS
# An item's variants expanded in memory (var_load, var_save): the number, then per variant VAR_V bytes: the share, the
# look with its number, the strengths (dwords; those of a variant that is not there: 0)
VAR_V = 8 + 4 * VAR_STRENGTHS
VAR_W = 0x80
assert 4 + VAR_V * VAR_MAX <= VAR_W


# The words of a variant's strengths in a save (VAR_REC) that builds before "Tempo" left 0: (item, which strength) -> the
# game's value. They are stored XOR this value, so their 0 is the game's (var_load, var_save).
VAR_XOR = {(0, var_cells(0).index(ITEM_CELLS.index((ITEM_COL_SPEED, 0)))): FACTOR_ROW[3]}


def item_steps(row):
    """(border, step above it) of a row of "Items" from ROW_ITEM_CELL0 on: up to ITEM_LOCKED times the game's value it
    steps by its own step, above by the second one ((0, 0): one step everywhere)."""
    col = item_row_col(row)
    if col in (ITEM_COL_SHARE, ITEM_COL_SPECIAL, ITEM_COL_LIFE):
        return 0, 0
    if row <= ROW_ITEM_LAST and ITEM_CELLS[row - ROW_ITEM_CELL0] in ITEM_SECS_STD:
        return ITEM_LOCKED * ITEM_SECS_STD[ITEM_CELLS[row - ROW_ITEM_CELL0]], ITEM_SECS_STEP2
    return ITEM_LOCKED * FACTOR_ROW[3], FACTOR_STEP2


def var_field(item, cell):
    """Where the strength `cell` (its index in ITEM_CELLS) of variant 0 is in km_var."""
    return VAR_W * item + 12 + 4 * var_cells(item).index(cell)
# The page "Items": item 0 "Neue Box", 1 "Pro Item", 2 "Spezial-Items" (an empty label while "Pro
# Item" is on), 3..5 "Größe", "Treffer", "Dauer" (hidden with it), 6 the button "Items: <the chosen entry>" in the place of
# "Spezial-Items" (an empty label while "Pro Item" is off), 7 "Zurück" (opp_item_map, ITEMS_ITEM_ROWS).
ITEMS_ITEM_ROWS = (ROW_ITEM_RESPAWN, ROW_ITEM_PERITEM, ROW_ITEM_SPECIAL) + ITEMS_ALL_ROWS
assert len(ITEMS_ITEM_ROWS) == ITEMS_ROWS
ITEMS_ITEM_PERITEM = ITEMS_ITEM_ROWS.index(ROW_ITEM_PERITEM)
ITEMS_ITEM_LIST = len(ITEMS_ITEM_ROWS)
ITEMS_HIDDEN_ROW = ROW_ITEM_SPECIAL       # ... and ITEMS_ALL_ROWS
ITEMS_ALL_ROW = (0, ITEM_LOCKED * FACTOR_ROW[3], FACTOR_ROW[2], FACTOR_ROW[3])
# The presets of the list (ITEM_PRESETS; the built-in ones are numbered from 1, as "Fahrer"):
# (name key in texts.py, column of the list, the shares of items 0..7, the special chances, the
# strength in % of every strength cell, or per column those that are not 100). "Standard": the game
# (draw by place, no special items, all strengths 100 %). The numbers are in the saves: a new
# preset goes to the end. Column 3, "Fallen" (user 2026-12-21): only the placed items. "Lang gestoppt" and "Kurz
# gestoppt" have all five items that stop a kart (user 2026-12-24). An item that never comes keeps the game's strengths
# (item_preset_values): others would only stand in the grid as changed. When the values of a preset change, ITEMS3_MAGIC
# gets a new one too: tune_defaults then chooses the preset of an older save again (items_again).
_P = (0,) * ITEMS_N
ITEM_TRAPS = (4, 5, 6)          # the placed items: Wurfloch, Fakebox, X-Feld
ITEM_ATTACK = (0, 1) + ITEM_TRAPS       # every item that stops a kart: Lenkrakete and Glibberkugel too


def _only(items, value):
    return tuple(value if i in items else 0 for i in range(ITEMS_N))


ITEM_PRESETS = (
    ("ip_std", 1, _P, _P, 100),
    ("ip_equal", 1, (10,) * ITEMS_N, _P, 100),
    ("ip_attack", 1, (20, 20, 0, 0, 20, 20, 20, 0), _P, 100),
    ("ip_speed", 1, (0, 0, 50, 0, 0, 0, 0, 50), _P, 100),
    ("ip_strong", 2, _P, _P, {**dict.fromkeys(ITEM_STR_COLS, 400), ITEM_COL_HIT: 200}),
    ("ip_weak", 2, _P, _P, 25),
    ("ip_chaos", 2, (20, 15, 10, 5, 15, 10, 15, 10), (30,) * ITEMS_N,
     {ITEM_COL_SIZE: 200, ITEM_COL_DUR: 150, ITEM_COL_PUSH: 200, ITEM_COL_HIT: 50, ITEM_COL_REACH: 200,
      ITEM_COL_SPEED: 150}),
    ("ip_bigtraps", 3, _only(ITEM_TRAPS, 10), _P, {ITEM_COL_SIZE: 400}),
    ("ip_longstop", 2, _only(ITEM_ATTACK, 10), _P, {ITEM_COL_HIT: 200}),
    ("ip_shortstop", 2, _only(ITEM_ATTACK, 10), _P, {ITEM_COL_HIT: 50}),
    ("ip_trapchaos", 3, _only(ITEM_TRAPS, 10), _only(ITEM_TRAPS, 70), {ITEM_COL_SIZE: 200, ITEM_COL_HIT: 50}),
    ("ip_lucky", 2, _P, _P, 100),
    ("ip_jackpot", 2, _P, _P, 100),
    ("ip_turbolotto", 1, (0, 0, 50, 0, 0, 0, 0, 50), _P, 100),
    ("ip_trapmix", 3, _only(ITEM_TRAPS, 10), _P, 100),
    ("ip_slime", 1, _only((1,), 100), _P, 100),
    ("ip_rockets", 1, (80, 0, 0, 20, 0, 0, 0, 0), _P, 100),
    ("ip_holes", 3, _only((4,), 100), _P, 100),
    ("ip_smallbig", 2, _only(ITEM_ATTACK, 10), _P, 100),
    ("ip_triple", 1, _P, _P, 100),
)
# The last ones have variants (user 2026-12-21: "paar neue presets für item varianten finden"): per preset the variants
# behind "Normal" of every item that comes, as (chance, look, strength in % as in ITEM_PRESETS), or per item its own
# variants (an item that is not named has only "Normal"). In the walkthrough they are there once the variants are open
# (TOUR_VARS, itml_ptr). The last four (user 2026-12-28): "Raketenhagel" (only the Lenkrakete has variants, about every fifth
# item is a normal Schutzschild), "Glibberschlacht", "Nur Löcher" (five sizes equally often), "Klein, aber oho" (small
# items stop a kart for very long, large ones only shortly; the size of the Lenkrakete is its "Reichweite").
ITEM_PRESET_VARS = {
    "ip_lucky": ((25, 1 | 0 << 4, 50), (25, 2 | 2 << 4, 200)),
    "ip_jackpot": ((10, 2 | 2 << 4, 400),),
    "ip_turbolotto": ((30, 1 | 0 << 4, 50), (20, 1 | 2 << 4, 200), (10, 2 | 2 << 4, 400)),
    "ip_trapmix": ((30, 1 | 0 << 4, {ITEM_COL_SIZE: 50, ITEM_COL_HIT: 200}), (30, 2 | 2 << 4, {ITEM_COL_SIZE: 300, ITEM_COL_HIT: 50})),
    "ip_rockets": {0: ((25, 1 | 0 << 4, {ITEM_COL_REACH: 50, ITEM_COL_SPEED: 300, ITEM_COL_HIT: 50}),
                       (15, 1 | 2 << 4, {ITEM_COL_REACH: 400, ITEM_COL_SPEED: 50}),
                       (15, 2 | 1 << 4, {ITEM_COL_HIT: 200}),
                       (10, 2 | 2 << 4, {ITEM_COL_REACH: 600, ITEM_COL_SPEED: 600, ITEM_COL_HIT: 300}))},
    "ip_slime": ((25, 1 | 0 << 4, {ITEM_COL_SIZE: 50, ITEM_COL_REACH: 300}),
                 (20, 1 | 2 << 4, {ITEM_COL_SIZE: 400, ITEM_COL_REACH: 75, ITEM_COL_HIT: 50}),
                 (10, 2 | 1 << 4, {ITEM_COL_HIT: 300}),
                 (10, 2 | 2 << 4, {ITEM_COL_SIZE: 800, ITEM_COL_HIT: 200})),
    "ip_holes": ((20, 0 | 0 << 4, {ITEM_COL_SIZE: 50}), (20, 0 | 2 << 4, {ITEM_COL_SIZE: 200}),
                 (20, 1 | 2 << 4, {ITEM_COL_SIZE: 300}), (20, 2 | 2 << 4, {ITEM_COL_SIZE: 400})),
    "ip_smallbig": ((40, 1 | 0 << 4, {ITEM_COL_SIZE: 50, (ITEM_COL_REACH, 0): 50, ITEM_COL_HIT: 400}),
                    (40, 2 | 2 << 4, {ITEM_COL_SIZE: 300, (ITEM_COL_REACH, 0): 300, ITEM_COL_HIT: 25})),
}
# "Anzahl" of the variants, where one is more than 1 (user 2026-12-29): per preset for every item that comes, or per item: that of
# "Normal", then of the variants behind it (for an item without any that of "Spezial"). "Wundertüte": all mixed up ("komplett
# durcheinander"). "Dreierpack": the items as in the game, each three times.
ITEM_PRESET_NUMS = {
    "ip_chaos": (3, 1), "ip_trapchaos": (3, 1), "ip_triple": (3, 3),
    "ip_lucky": {0: (2, 4, 1), 1: (5, 1, 3), 2: (1, 3, 2), 3: (3, 1, 4), 4: (4, 5, 2), 5: (1, 2, 5), 6: (3, 4, 1), 7: (2, 5, 3)},
    "ip_rockets": {0: (1, 3, 1, 1, 1)},
    "ip_slime": (1, 5, 1, 1, 1),
    "ip_holes": (1, 5, 3, 1, 1),
}
ITEMS_VAR0 = 1 + min(k for k, p in enumerate(ITEM_PRESETS) if p[0] in ITEM_PRESET_VARS)     # from this entry on: once the variants are open
assert all(p[0] in ITEM_PRESET_VARS or p[0] in ITEM_PRESET_NUMS for p in ITEM_PRESETS[ITEMS_VAR0 - 1:])
# The entries with a block (item_preset_block, vars_ptr)
ITEM_BLOCKS = tuple(k for k, p in enumerate(ITEM_PRESETS, 1) if p[0] in ITEM_PRESET_VARS or p[0] in ITEM_PRESET_NUMS)
ITEMS_CHANGED = 0               # the list's entry "Geändert": the cells equal no preset
ITEMS_STD = 1                   # "Standard": the entry a new save chooses
ITEMS_EQUAL = 2                 # "Alle gleich": the entry the walkthrough starts "Pro Item" with
ITEM_PRESET_ROWS = len(ITEM_CELLS)


def item_strengths(strength, cells):
    """The values of strength cells from ITEM_PRESETS' last field: % for all, or per column (or cell) those that are not 100."""
    return tuple(LIFE_ROW[3] if c[0] == ITEM_COL_LIFE else         # every built-in preset: "Nie", as the game
                 item_from_pct(c, strength.get(c, strength.get(c[0], 100)) if isinstance(strength, dict) else strength) for c in cells)


def item_preset_values(k):
    """The values of the grid's cells (rows ROW_ITEM_CELL0..ROW_ITEM_LAST) of built-in preset k (1..)."""
    _, _, shares, specials, strength = ITEM_PRESETS[k - 1]
    out = []
    for col, item in ITEM_CELLS:
        if col == ITEM_COL_SHARE:
            out.append(shares[item])
        elif col == ITEM_COL_SPECIAL:
            out.append(specials[item])
        else:                                   # (all shares 0: drawn by place, every item comes)
            out += item_strengths(strength if shares[item] or not any(shares) else 100, ((col, item),))
    return tuple(out)


def item_std_values():
    """The values of the cells as the game has them (every row's default)."""
    return tuple(item_cell_table(cell)[3] for cell in ITEM_CELLS)


assert item_preset_values(ITEMS_STD) == item_std_values()
assert all(SHARE_ROW[0] <= v <= SHARE_ROW[1] and v % SHARE_ROW[2] == 0 for k in range(1, len(ITEM_PRESETS) + 1)
           for (col, _), v in zip(ITEM_CELLS, item_preset_values(k)) if col == ITEM_COL_SHARE)
assert all(0 <= p <= FACTOR_ROW[1] and p % FACTOR_ROW[2] == 0 and item_from_pct(cell, p) == v
           for k in range(1, len(ITEM_PRESETS) + 1) for cell, v in zip(ITEM_CELLS, item_preset_values(k))
           if cell[0] in ITEM_FACTOR_COLS for p in [item_pct(cell, v)])
# The presets of "Fahrer" (#41; list page PAGE_FIGL since the rework of 2026-12-13): each sets every
# value of "Fahrer", the 29 rows ROW_CHAR_TEMPO..ROW_LAST in row order (CHARS_PRESET_ROWS): "Tempo"
# and "Verbessert" of the seven characters, "An", "Größe" and "Du". The built-in ones are numbered
# from 1, the own slots from LIST_OWN0; entry 0 (CHARS_CHANGED) is "Geändert", while the rows equal
# no preset. Choosing one writes its values into the rows, a change on the details page looks up which
# one the rows equal now (figl_choose, figl_match, model.list_match), as on the tuning page. The rows
# always hold what a race uses. The numbers are in the saves: a new preset goes to the end.
# Per preset: (name key in texts.py, column of the list page, "Tempo" of the seven characters
# in the order moorhuhn, lesshuhn, moorfrosch, pumpkin, schneemann, kroet, hank, "Verbessert",
# "An", "Größe" of each, "Größe" of "Du", "Stärke" of the seven and of "Du": STR_FOLLOW or percent).
# "Gleich schnell" (user 2026-12-13: "use the computed top speed that they are as close as
# possible"): its rows hold the steps of "Tempo" whose top speed comes closest to Moorhuhn's in 150,
# 200 and 250 cc, but while it is chosen a race does not use them: at the race start chars_equal
# computes each character's tempo for the class or the tuning values of this race
# (model.equal_tempos, CHARS_EQUAL), and the page shows "Auto" in the column "Tempo". The fixed
# steps were far off in the tuning class (user 2026-12-13: "Gleich schnell stimmt nicht bei
# Formel 1"): there the drag and not the gearing sets the top speed, the characters are within
# 2.3 % at 100 %, and Kröt's 180 % made it 30 % faster than Moorhuhn. Measured race pace differs
# far less than the top speed (a few %, see .claude/notes/mhk2-computer-kart-ai.md, "Pace per
# character"). "Rivale": Schneemann at 200 %, the others
# the class's own; "Umgekehrt": a wide spread against the top speed, the
# slowest character 200 %, the fastest 50 %; "Profis": all improved at 150 % (above 100 % the
# throttle is full all the time, so the rubber band on the distance to the player and the random
# strength per kart have nothing left to hold back; the achievement "Profis" asks for this preset).
# The rework added presets that use the other columns (user: "Eigene, Tempo, Größe, Kombinationen
# und wo nur 1 Figur an ist; z.B. auch David gegen Goliath als Preset"): "Riesen" and "Zwerge" (the
# computer karts at 400 % / 25 %, your kart as it is; until the wider range 150 % / 50 %), "David gegen Goliath" (every computer kart
# 200 %, your kart 50 %: what the achievement asks for, DAVID_DU / DAVID_OPP), "Schneemänner" (only
# Schneemann on: every computer kart is one) and "Chaos" (each character another size and tempo).
# The last five (user 2026-12-28): "Goliath" (you large, the others small), "Rempler" (small, strong computer karts against your
# weak one), "Halb und halb" (four drivers improved, faster and larger, the others the game's), "Hühner-Duell" (only
# Moorhuhn and Lesshuhn), "Maus und Elefant" (the "Tempo" of "Umgekehrt", the fast ones small and the slow ones large).
# Every built-in preset drives improved, "Verbessert" on for all seven (user 2026-12-13: "all
# presets should be with Verbesserte Gegner"): the learned driver is the better opponent; "Halb und halb" has it for four. The one
# without is "Standard" (since the own slots, as the one of "Items"): the game's own opponents, what a
# new save starts with and what "Standardwerte" goes back to when no other preset is the base.
_S = -125                       # OPP_STANDARD
_ALL, _STD7, _STR8 = (1,) * 7, (100,) * 7, (STR_FOLLOW,) * 8
_HALF = (1, 0, 1, 0, 1, 0, 1)   # "Halb und halb": Moorhuhn, Moorfrosch, Schneemann, Hank
CHAR_PRESETS = (
    ("cp_equal", 1, (100, 100, 150, 120, 100, 180, 110), _ALL, _ALL, _STD7, 100, _STR8),
    ("cp_rival", 1, (_S, _S, _S, _S, 200, _S, _S), _ALL, _ALL, _STD7, 100, _STR8),
    ("cp_reverse", 1, (50, 70, 170, 140, 100, 200, 120), _ALL, _ALL, _STD7, 100, _STR8),
    ("cp_pros", 1, (150,) * 7, _ALL, _ALL, _STD7, 100, _STR8),
    ("cp_giants", 2, (_S,) * 7, _ALL, _ALL, (400,) * 7, 100, _STR8),
    ("cp_dwarfs", 2, (_S,) * 7, _ALL, _ALL, (25,) * 7, 100, _STR8),
    ("cp_david", 2, (_S,) * 7, _ALL, _ALL, (200,) * 7, 50, _STR8),
    ("cp_snowmen", 3, (_S,) * 7, _ALL, (0, 0, 0, 0, 1, 0, 0), _STD7, 100, _STR8),
    ("cp_chaos", 3, (150, 60, 120, 80, 100, 130, 70), _ALL, _ALL, (50, 200, 80, 170, 120, 60, 150), 100, _STR8),
    ("cp_std", 1, (_S,) * 7, (0,) * 7, _ALL, _STD7, 100, _STR8),
    ("cp_goliath", 2, (_S,) * 7, _ALL, _ALL, (50,) * 7, 200, _STR8),
    ("cp_bullies", 2, (_S,) * 7, _ALL, _ALL, (50,) * 7, 100, (200,) * 7 + (50,)),
    ("cp_hens", 3, (_S,) * 7, _ALL, (1, 1, 0, 0, 0, 0, 0), _STD7, 100, _STR8),
    ("cp_half", 3, tuple(120 if h else _S for h in _HALF), _HALF, _ALL, tuple(120 if h else 100 for h in _HALF), 100,
     tuple(100 if h else STR_FOLLOW for h in _HALF) + (STR_FOLLOW,)),
    ("cp_mouse", 3, (50, 70, 170, 140, 100, 200, 120), _ALL, _ALL, (200, 170, 60, 80, 100, 50, 90), 100, _STR8),
)
CHARS_CHANGED = 0               # the list's entry "Geändert"; CHAR_PRESETS[k] is entry k + 1
CHARS_STD = 10                  # "Standard": the entry a new save chooses (its number is in the saves)
assert CHAR_PRESETS[CHARS_STD - 1][0] == "cp_std"
CHARS_GIANTS, CHARS_DWARFS = 5, 6       # their sizes were 150 and 50 % up to 1.14-pre400: a save with one chosen gets the new ones
assert [CHAR_PRESETS[k - 1][0] for k in (CHARS_GIANTS, CHARS_DWARFS)] == ["cp_giants", "cp_dwarfs"]
assert CHAR_PRESETS[CHARS_STD - 1][2:] == ((_S,) * 7, (SMART_ROW[3],) * 7, (ON_ROW[3],) * 7, (SIZE_ROW[3],) * 7, SIZE_ROW[3], _STR8)
CHARS_PRESET_ROWS = ROW_LAST + 1 - ROW_CHAR_TEMPO       # 29 values per preset


def char_preset_values(k):
    """The 29 values of built-in preset k (1..), in the order of the rows ROW_CHAR_TEMPO..ROW_LAST."""
    _, _, tempos, smart, on, sizes, du, strengths = CHAR_PRESETS[k - 1]
    return tuple(tempos) + tuple(smart) + tuple(on) + tuple(map(char_size_pack, (*sizes, du), strengths))


# The columns of "Fahrer" from left to right, each with the first of its seven rows: item n shows
# row CHARS_ITEM_ROWS[n] (opp_item_map), so the keys step down "An", then "Tempo", then
# "Verbessert", then "Größe" with the row "Du" (item CHARS_ITEM_DU) at its end, then "Stärke" with
# "Du" (item CHARS_ITEM_STR_DU). The page's sub rows (SUB_PAGES) count ROW_CHARSX0 + n.
CHARS_COLS = (ROW_CHAR_ON, ROW_CHAR_TEMPO, ROW_CHAR_SMART, ROW_CHAR_SIZE, ROW_CHAR_STR)
CHARS_ITEM_ROWS = tuple(first + c for first in CHARS_COLS[:-1] for c in range(CHARS)) + (ROW_SIZE_DU,) \
    + tuple(range(ROW_CHAR_STR, ROW_STR_DU + 1))
CHARS_ITEM_DU = CHARS_ITEM_ROWS.index(ROW_SIZE_DU)
CHARS_ITEM_STR = CHARS_ITEM_ROWS.index(ROW_CHAR_STR)
CHARS_ITEM_STR_DU = CHARS_ITEM_ROWS.index(ROW_STR_DU)
CHARS_COL_ITEMS = tuple(CHARS_ITEM_ROWS.index(first) for first in CHARS_COLS)      # each column's first item
assert sorted(CHARS_ITEM_ROWS) == list(range(ROW_CHAR_TEMPO, ROW_LAST + 1)) + list(range(ROW_CHAR_STR, ROW_STR_DU + 1))
# The page "Gegner" since #41 (user 2026-12-07: "Computer Karts, Startplatz, then a small space,
# then Pro Figur, Tempo, Verbesserte Gegner; and Tempo, Verbesserte Gegner should disappear from
# here when Pro Figur is on"): OPP_HIDDEN_ROWS become empty labels while "Pro Fahrer" is on, and
# the page is built anew when that row changes. A gap of OPP_Y_GAP above "Pro Fahrer".
OPP_ITEM_ROWS = (ROW_KARTS, ROW_STARTPOS, ROW_ROUTES, ROW_PERCHAR, ROW_OPP, ROW_NEW, ROW_SIZE_ALL)
assert len(OPP_ITEM_ROWS) == OPP_ROWS
OPP_ITEM_PERCHAR = OPP_ITEM_ROWS.index(ROW_PERCHAR)
OPP_HIDDEN_ROWS = (ROW_OPP, ROW_NEW, ROW_SIZE_ALL)
OPP_Y_GAP = 16                  # between the groups of a tab: above "Pro Fahrer", "Pro Item" and the three resets
OPP_Y_INFO_ON = 346             # the explanation while "Pro Fahrer" is on: right below "Alle Vorlagen" (else TUNE_Y_INFO, below the last row)
OPP_Y_INFO_TOUR = 379           # ... while the walkthrough has "Pro Fahrer" and "Größe" closed: a row less
ITEMS_Y_INFO_ALL = 379          # "Items" with "Größe", "Treffer" and "Dauer": below six rows too (else TUNE_Y_INFO)
OPP_STANDARD = TUNE_ROWS[ROW_OPP - 1][0]
assert OPP_STANDARD == TUNE_ROWS[ROW_OPP - 1][3] == -125 and -128 <= OPP_STANDARD   # geo_driver.asm (TEMPOSTD), imm8
# The steps of "Tempo" (the row of "Gegner" and the seven of "Fahrer"; patch 1.14, user
# 2026-12-12: "only -50% to 150% is usable ... make the steps below 0% and above 100% smaller"):
# left / right go to the next of these values (tempo_add, model.tempo_step), so a value of an older
# save between or outside them (up to 1.14-pre9: -100 to 200 in steps of 25) joins them at the
# next press. The row's step (25) is not used.
TEMPO_STEPS = (OPP_STANDARD,) + tuple(range(-50, 201, 10))     # 10 % steps (user 2026-12-12), up to 200 % again
assert _S == OPP_STANDARD and all(t in TEMPO_STEPS and len(tempos) == len(smart) == len(on) == len(sizes) == CHARS
                                  and set(smart) <= {0, 1} and set(on) <= {0, 1} and 1 in on
                                  and all(v in SIZE_STEPS for v in sizes + (du,))
                                  and len(strengths) == CHARS + 1
                                  and all(v == STR_FOLLOW or v in SIZE_STEPS for v in strengths)
                                  for _, _, tempos, smart, on, sizes, du, strengths in CHAR_PRESETS for t in tempos)
TEMPO_MAX = TEMPO_STEPS[-1]     # the achievement "Kopf an Kopf" (rival200; before 1.14 "Tempo 200 %", tempo200)
assert TEMPO_STEPS == tuple(sorted(TEMPO_STEPS)) and TEMPO_MAX == TUNE_ROWS[ROW_OPP - 1][1]
# "Gleich schnell" per class and tuning (chars_equal at the race start, model.equal_tempos): the
# target is the highest top speed of the seven characters at 100 % (model.top_speed with the values
# of the class, TUNE_PRESETS 50..250 cc, or the tuning values). Each character gets the lowest tempo
# from 100 % in steps of 1 % (gearing x (1 + OPP_SPEED_K (T - 100) / 100) rounded, pull x T / 100)
# whose top speed reaches that target, or comes within EQ_WALL units/s of its own top speed at
# TEMPO_MAX (a kart at the speed wall: more tempo only adds pull). Into km_eqt; opp_tempo_car takes
# them while the chosen entry of "Fahrer" is CHARS_EQUAL.
CHARS_EQUAL = 1                 # the entry of "Gleich schnell" in the list of "Fahrer"
assert CHAR_PRESETS[CHARS_EQUAL - 1][0] == "cp_equal"
EQ_WALL = 0.05
EQ_TEMPO_MIN = 100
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
PAGE_KART = 0x1F
PAGE_FIGL = 0x20                # "Fahrer": the list of presets (2026-12-13; the page "Welt" of 1.7 .. 1.12 had this number)
PAGE_OPTIONS = 0x01             # the settings page ("Einstellungen")
PAGE_CLASS, PAGE_CHARACTER = 8, 6
PAGE_OPP = 0x21
PAGE_CHARS = 0x27               # "Fahrer": An, Tempo, Verbessert and Größe of each character (issue #41)
PAGE_ITEMS = 0x28               # "Items" (issue #43): Neue Box, Pro Item, Spezial-Items or the button "Items", "Zurück"
PAGE_ITML = 0x29                # "Items": the list of presets (#43 point 3)
PAGE_ITEMD = 0x2A               # "Items": the grid of the settings per item (#43 point 3)
PAGE_ITEMX = 0x2B               # "Items": the strengths of one item, or of all (the grid's follow-up)
PAGE_ERW = 0x2C                 # "Erweitert" (1.14): "Tuning", "Gegner" and "Items" with their values, all at random, all standard
PAGE_VARS = 0x2E                # "Items": the variants of one item (1.14, in place of PAGE_ITEMX once they are open)
PAGE_RESET = 0x2F               # "Strecke": the laps and the three waits before a kart is back on the road (1.14, a tab of its own; user 2026-12-22)
PAGE_TOUR = 0x2D                # the walkthrough: what a step opened (in place of the main menu, once)
TOUR_Y_TEXT, TOUR_Y_NEXT = 150, 500
# The lists of presets of "Fahrer" (PAGE_FIGL) and "Items" (PAGE_ITML), built like the tuning page
# (PICK_ENTRIES in presets.py; user 2026-12-13: "gleich aufgebaut wie die Tuning pages (eine Liste, eine
# Details-Seite)", 2026-12-19: "make tuning, gegner and items settings more similar", with eight own
# slots and "Zufall" at the same place). The entries in columns with orange headings, each a
# <scale 0.6> button, the chosen one green: first the own column (the filled slots, then "Geändert"
# while the values equal no preset; the rest are empty labels and the column closes up), then the
# built-in presets by kind. Below the description of the entry under the cursor. The buttons stand where the
# tuning page has them: "Zufall", "Bearbeiten" (the details page), "Zurück" ("Weiter" is only there:
# its next page is the character, these lists return to "Gegner" or "Items"). The cursor only shows an
# entry's description; Enter chooses it and moves to "Zurück". "Zufall" chooses a built-in preset at
# random, never the one chosen now (random_preset, model.random_preset), the cursor lands on it.
# Numbers of the entries (CHARS_PRESET_VALUE, ITEM_PRESET_VALUE): 0 "Geändert", 1.. the built-in presets
# (xxxx_N = the first number behind them), LIST_OWN0.. the own slots, far enough behind the presets
# that a later release can add some without moving a save's slots.
LIST_SLOTS = 8                  # own slots per list (= OWN_SLOTS of the tuning class)
LIST_OWN0 = 0x20
LIST_ALL = LIST_OWN0 + LIST_SLOTS
LIST_Y_HEAD, LIST_Y0, LIST_Y_STEP = 116, 142, 24
LIST_Y_INFO, LIST_Y_BUTTONS = 372, 525
LIST_X_BUTTONS = (0.0, 270.0, -270.0)           # Bearbeiten, Zurück, Zufall (in item order)
# The x of the columns, in the order of the items: the own presets are the first items and the last column (user 2026-12-22:
# "generell Eigene zuletzt"); a name of 178 pixels there ends 9 pixels from the screen's edge with its arrows. Without the
# own column (the walkthrough) the others move by LIST_SHIFT to the middle.
LIST_X_COLS = (270.0, -300.0, -110.0, 80.0)
LIST_SHIFT = 110.0
LIST_LAST_ITEM = 0xFE           # in list_nav: the entry selected last (PICK_LAST)


def name_width(name):
    """About how wide a name is on a list of presets (in pixels of a 688 wide picture): the typed ones have up to
    15 characters, from 5 ("i") to 16 ("W") wide."""
    def wide(c):
        if c in "WMmw@%":
            return 16
        if c in " iIlj.,:;'!|":
            return 5
        if c in "frt-()1":
            return 7
        return 12 if c.isupper() or c.isdigit() else 11
    return sum(wide(c) for c in name)


NAME_WIDE = 178     # wider ones are drawn smaller: a column is 172 wide, the longest built-in name
                    # ("David gegen Goliath") 178


def list_columns(presets, ncols, first=()):
    """The entries of a list column by column: the own slots and "Geändert", then the built-in
    presets by their column (the entries `first` on top of theirs)."""
    own = tuple(range(LIST_OWN0, LIST_ALL)) + (0,)
    return (own,) + tuple(tuple(sorted((k for k in range(1, len(presets) + 1) if presets[k - 1][1] == c), key=lambda k: k not in first))
                          for c in range(1, ncols))


def visual_columns(columns, xs):
    """The columns from left to right as the page shows them (xs: the x of each)."""
    return [col for _, col in sorted(zip(xs, columns), key=lambda c: c[0])]


def list_order(columns, xs):
    """The entries as left and right step through them on the tab's row: column by column as the page shows them."""
    return tuple(e for col in visual_columns(columns, xs) for e in col if e)


def list_entries(columns):
    """(entry, column, y) per item of a list (the y counts for the built-in presets)."""
    return tuple((e, c, LIST_Y0 + LIST_Y_STEP * r) for c, col in enumerate(columns) for r, e in enumerate(col))


def list_nav(entries, ncols, item_edit):
    """Where up, down, left and right lead from each item of a list of presets (a byte each, four
    rows), as pick_nav on the tuning page: up and down in a column (down from the last
    entry to "Bearbeiten", up from the first to "Zurück"), left and right to the entry of
    the next column nearest in height, round; the buttons left / right along the row, up and down
    back to the entry selected last. entries: (entry, column, y) per item; the buttons follow them:
    item_edit "Bearbeiten", then "Zurück", "Zufall". The game skips what is hidden."""
    item_back, item_random = item_edit + 1, item_edit + 2
    cols = visual_columns([[k for k, (_, c, _) in enumerate(entries) if c == col] for col in range(ncols)], LIST_X_COLS)
    nav = [[0] * (item_random + 1) for _ in range(4)]
    for col, items in enumerate(cols):
        for r, k in enumerate(items):
            nav[0][k] = items[r - 1] if r else item_back
            nav[1][k] = items[r + 1] if r + 1 < len(items) else item_edit
            for way, step in ((2, -1), (3, 1)):
                other = cols[(col + step) % len(cols)]
                nav[way][k] = min(other, key=lambda j: (abs(entries[j][2] - entries[k][2]), j))
    row = (item_random, item_edit, item_back)
    for n, k in enumerate(row):
        nav[0][k] = nav[1][k] = LIST_LAST_ITEM
        nav[2][k] = row[n - 1]
        nav[3][k] = row[(n + 1) % len(row)]
    return bytes(b for way in nav for b in way)


# "Fahrer": the presets of "Tempo" ("Standard" on top), of "Größe", of the characters.
FIGL_N = len(CHAR_PRESETS) + 1
FIGL_X = LIST_X_COLS
FIGL_COLUMNS = list_columns(CHAR_PRESETS, len(FIGL_X), (CHARS_STD,))
FIGL_ENTRIES = list_entries(FIGL_COLUMNS)
FIGL_ORDER = list_order(FIGL_COLUMNS, FIGL_X)
FIGL_ITEMS = len(FIGL_ENTRIES)
assert sorted(e for e, _, _ in FIGL_ENTRIES) == list(range(FIGL_N)) + list(range(LIST_OWN0, LIST_ALL))
FIGL_ITEM_EDIT, FIGL_ITEM_BACK, FIGL_ITEM_RANDOM = range(FIGL_ITEMS, FIGL_ITEMS + 3)
FIGL_ITEM_HEADS = FIGL_ITEMS + 3
FIGL_ITEM_INFO = FIGL_ITEM_HEADS + len(FIGL_COLUMNS)
FIGL_NAV_N = FIGL_ITEMS + 3         # list_nav: one byte per item and way (up, down, left, right)


def figl_nav():
    """Where up, down, left and right lead from each item of the list (list_nav)."""
    return list_nav(FIGL_ENTRIES, len(FIGL_COLUMNS), FIGL_ITEM_EDIT)


# "Items": "Anteile" (the presets that change the shares), "Stärke" (the strengths), "Fallen" (only the placed items).
ITML_N = len(ITEM_PRESETS) + 1
ITML_X = LIST_X_COLS
ITML_COLUMNS = list_columns(ITEM_PRESETS, len(ITML_X))
ITML_ENTRIES = list_entries(ITML_COLUMNS)
ITML_ORDER = list_order(ITML_COLUMNS, ITML_X)
ITML_ITEMS = len(ITML_ENTRIES)
assert sorted(e for e, _, _ in ITML_ENTRIES) == list(range(ITML_N)) + list(range(LIST_OWN0, LIST_ALL))
ITML_ITEM_EDIT, ITML_ITEM_BACK, ITML_ITEM_RANDOM = range(ITML_ITEMS, ITML_ITEMS + 3)
ITML_ITEM_HEADS = ITML_ITEMS + 3
ITML_ITEM_INFO = ITML_ITEM_HEADS + len(ITML_COLUMNS)
ITML_NAV_N = ITML_ITEMS + 3         # list_nav: one byte per item and way (up, down, left, right)


def itml_nav():
    """Where up, down, left and right lead from each item of the list (list_nav)."""
    return list_nav(ITML_ENTRIES, len(ITML_COLUMNS), ITML_ITEM_EDIT)


# Items of the tuning page: 0 "Vorlage", 1 "Kart", 2 "Welt", 3 "Standardwerte",
# 4 "Eigene Vorlagen", 5 "Weiter", 6 "Zurück", 7 the "Am Limit" line, 8..9 the values of the two
# groups, each under its button (the title is the last item).
# Page "Kart": items 0..6 the kart values, 7 "Zurück"; page "Welt": item 0 "Schwerkraft",
# 1 "Zurück"; page "Gegner": items 0 "Karts", 1 "Startplatz", 2 "Abkürzungen", 3 "Pro Fahrer", 4 "Tempo",
# 5 "Verbesserte Fahrer", 6 "Fahrer", 7 "Zurück"; page "Fahrer": items 0..6 "An", 7..13 "Tempo",
# 14..20 "Verbessert" and 21..27 "Größe" of the seven characters, 28 "Größe" of "Du", then the five
# buttons of the edit page (EDIT_BUTTONS), as the grid of "Items" has them. Behind "Zurück"
# each of them has the "Am Limit" line (empty on "Gegner" and "Fahrer") and then the explanation of the
# selected row. A "row" counts 0 "Vorlage", 1..42 the values.
TUNE_Y0, TUNE_Y_STEP = 152, 33  # the value rows of the pages "Kart", "Welt" and "Gegner"
TUNE_X_NAMES, TUNE_X_VALUES = -425.0, 115.0   # their names (<halign right>: right edge 800 + x), values (centred at 400 + x)
# The tabs further apart, so that every built-in preset has its name in large letters (NAME_WIDE); first "Gegner" (#41 point 2): the widest value, "Pro Fahrer"'s "◀ Gleich schnell ▶" (about
# 290 units), touched the names at the columns of "Kart"
OPP_X_NAMES, OPP_X_VALUES = -455.0, 162.0
TUNE_Y_BACK = 526
TUNE_Y_INFO = {"kart": 420, "world": 290, "opp": 410, "chars": 428, "items": 280, "erw": 231, "reset": 346, "itemd": 432, "itemx": 405}     # the explanation of the selected row
OPP_ITEM_CHARS = len(OPP_ITEM_ROWS)     # "Gegner": the button "Fahrer" behind the rows (with "Pro Fahrer" on,
                                        # in the row below it; else an empty label), then "Zurück"
# The page "Fahrer": the characters' names (right-aligned up to 800 + x), then the columns of
# CHARS_COLS ("An", "Tempo", "Verbessert"; each centred at 400 + x, a heading above), one row per
# character, and the row "Du" below the seven with only "Größe" (#41 point 4; the explanation moved
# down a row). With "Stärke" (five columns) the names are at scale 0.8 and the values at 0.7, as in the
# grid of "Items": at full size four columns filled the page (800 x 600). "Größe" and "Stärke" are
# plain numbers (the explanation says they are percent). The headings are at scale 0.6.
CHARS_X_NAMES = -606.0
CHARS_X_COLS = (-153.0, -34.0, 93.0, 188.0, 297.0)
CHARS_Y_HEAD = 118
assert len(CHARS_X_COLS) == len(CHARS_COLS)
# The grid of "Items" (PAGE_ITEMD, #43 point 3; since the follow-up three columns, proposal C): the
# items' names and "Alle Items" (scale 0.8, right-aligned up to 800 + x), one row per item (game
# order; ITEMD_Y0 + ITEMD_Y_STEP * item), the columns "Anteil" (the share and its part of the sum,
# "10  (9 %)"), "Spezial" (both arrow cells at scale 0.7) and "Stärken" (a button per row, scale
# 0.7), each centred at 400 + x with an orange heading above (scale 0.6). A selected share
# "◀ 100  (100 %) ▶" is about 170 units wide, a selected special "◀ 100 % ▶" about 120, the
# button "» wie im Spiel «" about 170.
# Items: the cells (ITEMD_CELLS), the nine buttons "Stärken" (ITEMD_ITEM_STR0..), the five buttons of
# the edit page (EDIT_BUTTONS, from ITEMD_ITEM_SAVE), the "Am
# Limit" line (empty), the explanation (the selected cell's column, or the selected button's item:
# its strengths other than the game's, itemd_line), the nine names, the three headings, the title.
ITEMD_X_NAMES = -508.0
ITEMD_X_COLS = (0.0, 140.0, 290.0)
ITEMD_Y_HEAD = 116
ITEMD_Y0, ITEMD_Y_STEP = 148, 30
ITEMD_ITEM_STR0 = ITEMD_CELLS
ITEMD_HEADS = len(ITEMD_X_COLS)
ITEMD_ITEM_SAVE = ITEMD_ITEM_STR0 + ITEMD_ROWS     # the five buttons of EDIT_BUTTONS
CHARS_ITEM_SAVE = len(CHARS_ITEM_ROWS)            # ... of "Fahrer"
# Once the variants are open (TOUR_VARS) the grid has no column "Spezial", and its buttons show the variants' chances
# ("70 / 30 %") and open their page; only the one of "Alle Items" still opens the strengths.
ITEMD_X_VARS = 228.0
# The page of an item's variants (PAGE_VARS), a table like the grid (user 2026-12-23: "varianten tabelle umkehren"): a row
# per variant. Row v has VARS_COLS items from v * VARS_COLS on: the look (the icon as a picture, pics.py), the share (behind it:
# user 2026-12-23), the number (user 2026-12-29: "lieber nach dem anteil"), the strengths, the name (a button that opens the game's name page), "Löschen" (not in the first row; empty labels
# where there is nothing). Then "Neue Variante", "Zurück", the explanation, the headings of the columns, the title.
VARS_SHIFT = 4                  # (the items behind "Löschen": empty labels)
VARS_COLS = 1 << VARS_SHIFT
VARS_COL_LOOK, VARS_COL_SHARE, VARS_COL_NUM, VARS_COL_STR = 0, 1, 2, 3
VARS_HEADS = VARS_COL_STR + VAR_STRENGTHS
VARS_COL_NAME = VARS_HEADS
VARS_COL_DEL = VARS_COL_NAME + 1
assert VARS_COL_DEL < VARS_COLS
VARS_CELLS = VAR_MAX * VARS_COLS
VARS_ITEM_NEW, VARS_ITEM_BACK, VARS_ITEM_INFO, VARS_ITEM_HEADS = range(VARS_CELLS, VARS_CELLS + 4)
VARS_Y_HEAD, VARS_Y0, VARS_Y_STEP, VARS_Y_INFO, VARS_Y_BUTTONS = 112, 150, 50, 412, 520
VARS_X_BUTTONS = 150.0
VARS_W_NAMES, VARS_W_DEL = 120, 94        # how wide the rows' names and "Löschen" with their arrows are
VARS_NAME_WIDE = 96             # (name_width) a typed name wider than that is drawn smaller
VARS_LOOK_ROOM = 11             # the spaces between the arrows of a look, for its picture


def vars_x(item):
    """The x of the columns of an item's page (0..799), whose texts are centred there: (the look, the share, the number, its strengths,
    "Löschen"), the rows' names. The four strengths of the Wurfloch stand as close as their headings allow; an item
    with fewer has them further apart. All of it in the middle."""
    n = len(var_cells(item))
    xs = [85, 172, 256, 326, 406, 497, 588, 667] if n == VAR_STRENGTHS else [100, 200, 293] + [383 + 94 * k for k in range(n + 1)]
    left = (800 - (VARS_W_NAMES // 2 + xs[-1] + VARS_W_DEL // 2)) // 2 + VARS_W_NAMES // 2
    return [left + x for x in xs], left


def vars_x_row(item):
    """The same as the item's row of the table in the code: per column x from the page's middle."""
    (look, share, num, *strengths, delete), names = vars_x(item)
    row = [look, share, num] + strengths + [400] * (VAR_STRENGTHS - len(strengths)) + [names, delete]
    row += [400] * (VARS_COLS - len(row))
    return [float(x - 400) for x in row]


# The details page (PAGE_ITEMX): the rows as on "Items" (names right-aligned up to 800 +
# TUNE_X_NAMES, values at TUNE_X_VALUES, TUNE_Y0 + TUNE_Y_STEP * k), "Zurück", the "Am Limit" line
# (empty), the explanation of the selected row, the names, the title "Stärken: <item>".
# The championship page (0Ch; the game builds it anew in every frame): once the tuning class is
# unlocked it gets a button "Erweitert" behind its nine items that opens that page, and a small
# line under it that names what is chosen there (before 2026-12-19 two buttons, "Gegner" and "Items"). For
# the room the page gets two columns (user, 2026-11-24: "image on the left, the 4 track names on
# the right ... as there will be added more Gegner settings later"): the championship row moves
# to the top, the picture to the left, the track rows to its right. Stock: the picture at
# (288, 130), 225 x 170 (the page is 800 x 600), the championship row at y 300, the tracks at
# 350, 385, 420, 455 in the middle, the line at 505, "Starte Meisterschaft" at 510.
PAGE_CHAMP = 0x0C
CHAMP_ITEMS = 9                 # 0 championship, 1..4 tracks, 5 start, 6 back, 7 the line, 8 the title
CHAMP_ITEM_START, CHAMP_ITEM_BACK, CHAMP_ITEM_ERW = 5, 6, 9      # item 10: the line under the button
CHAMP_Y_CHAMP = 118
CHAMP_PICTURE_STOCK = (288.0, 130.0, 225.0, 170.0)               # x, y, width, height
CHAMP_PICTURE = (148.0, 162.0, 225.0, 170.0)
CHAMP_PICTURE_SMALL = (166.5, 162.0, 188.0, 142.0)               # ... above four lines under the button (CHAMP_LINES)
CHAMP_X_TRACKS = 140.0          # the track rows' middle, from the middle of the page (the picture's is at -140)
CHAMP_Y_TRACKS = (169, 207, 245, 283)
CHAMP_Y_ERW, CHAMP_Y_ERW_LINE = 388, 422
CHAMP_Y_ERW_UP = 0, 0, 24, 48, 76    # ... both higher by this with 0 to 4 lines ("Tuning", "Gegner", "Items", "Strecke" or the grey one; erw_text)
CHAMP_LINES = len(CHAMP_Y_ERW_UP) - 1
CHAMP_Y_GOAL, CHAMP_Y_GOAL_FIRST = 460, 400  # item 11: the walkthrough's next goal (without the button: higher)
CHAMP_ITEMS_ALL = CHAMP_ITEM_ERW + 3        # the page's items with the button, its line and the goal
# The four tabs behind "Erweitert" (user 2026-12-21; payload/tabs.py): "Tuning" (PAGE_ERW, only in the tuning class),
# "Gegner" (PAGE_OPP), "Items" (PAGE_ITEMS), "Strecke" (PAGE_RESET). Behind a page's own items (TAB_ITEM0): the four tabs, "Zufall",
# "Standard" (of the open tab). PAGE_ERW: the row "Vorlage", "Alle Vorlagen", "Zurück", the "Am Limit" line (empty), the
# explanation, the row's name, the title. The tabs that are there stand around the middle (tab_place).
TAB_TUNE, TAB_OPP, TAB_ITEMS, TAB_RESET, TAB_RANDOM, TAB_STD = range(6)
TABS_N = 4
TAB_Y = 108
TAB_Y_ALL, TAB_X_ALL = 482, 150.0
(ERW_ITEM_ROW, ERW_ITEM_LIST, ERW_ITEM_BACK, ERW_ITEM_LIMIT, ERW_ITEM_INFO, ERW_ITEM_NAME, ERW_ITEM_TITLE) = range(7)
# The text's width in characters (erw_width): above ERW_LINE_WIDTH it takes two lines, the break at a space from
# ERW_WRAP_EARLY before its middle on; with a list of changed values it has at most ERW_ROW_WIDTH, and
# "+ 29 weitere" takes ERW_MORE_WIDTH of them
ERW_LINE_WIDTH, ERW_WRAP_LINE, ERW_WRAP_EARLY, ERW_ROW_WIDTH, ERW_MORE_WIDTH = 72, 66, 7, 300, 14
# The changed values of "Items": a line per item (user 2026-12-22), or for up to ERW_ITEM_NAMES items with the same ones; at most
# ERW_ITEM_LINES of ERW_ITEM_WIDTH characters, what does not fit counts in a last line "+ 5 weitere".
ERW_ITEM_LINES, ERW_ITEM_WIDTH, ERW_ITEM_NAMES = 8, 78, 4
# Menu::Draw pushes the picture's rectangle (height, width, y, x) at CHAMP_RECT_HOOK; esi = menu.
CHAMP_RECT_HOOK, CHAMP_RECT_BACK = 0x004158E7, 0x004158FB
CHAMP_RECT_ORIG = "68 00 00 2A 43 68 00 00 61 43 68 00 00 02 43 68 00 00 90 43"
assert bytes.fromhex(CHAMP_RECT_ORIG) == b"".join(b"\x68" + struct.pack("<f", v) for v in reversed(CHAMP_PICTURE_STOCK))
assert ROW_OPPX0 + OPP_ROWS <= 0x80
SUB_PAGES = ((PAGE_KART, 1, EDIT_ROWS + 1),   # page, first row, row behind the last (1.13: "Kart" has the eight values, "Welt" is gone)
             (PAGE_OPP, ROW_OPPX0, ROW_OPPX0 + OPP_ROWS),
             (PAGE_CHARS, ROW_CHARSX0, ROW_CHARSX0 + len(CHARS_ITEM_ROWS)),
             (PAGE_ITEMS, ROW_ITEMSX0, ROW_ITEMSX0 + ITEMS_ROWS),
             (PAGE_ITEMD, ROW_ITEM_CELL0, ROW_ITEMD_END),
             (PAGE_ITEMX, ROW_ITEMX0, ROW_ITEMX0 + ITEMX_SLOTS),
             (PAGE_RESET, ROW_LAPS, ROW_KEY + 1),
             (PAGE_ERW, 0, 1))                # (row 0: "Vorlage")
# The tables (1.14, payload/grid.py): the arrow keys move from cell to cell; Enter opens a cell (GRID_OPEN: left /
# right change it) and closes it. A closed cell is drawn like a button (» «), an open one with its arrows (◀ ▶).
# A value of two (Ja / Nein) turns around with Enter and never opens. Items whose y differ by at most
# GRID_ROW_TOL stand in one row.
GRID_PAGES = (PAGE_CHARS, PAGE_ITEMD, PAGE_VARS)
GRID_NONE, GRID_CLOSED, GRID_OPEN = range(3)
GRID_ROW_TOL = 6
GRID_WRAP_Y, GRID_WRAP_X = 1000, 4000            # more than the page is high and wide: the way round the edge
# From GRID_Y_BUTTONS down stand the buttons, in one or two lines (user 2026-12-22: "in die Richtung navigiert, wo man
# hindrückt"): between them up and down keep the button's own x, not the column's. Left and right stay in their line; from a button
# alone in its line they go to the next line of two or more (model.lone_target).
GRID_Y_BUTTONS = 470
VALUE_PAGES = (PAGE_KART, PAGE_OPP, PAGE_CHARS, PAGE_ITEMS, PAGE_ITEMD, PAGE_ITEMX, PAGE_VARS, PAGE_RESET)   # (REP_FAST, KEY_STEPS)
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
LIMIT_GREY, LIMIT_OVER_COLOR = "200 200 200 255", "255 140 90 255"
DESC_GREY = "<color 200 200 200 255>%s</color>"   # explanations of tuning values, list counts: as the version
LIMIT_COLORS = ("96 224 96 255", "40 255 40 255")
# The edit page (1.13: the page "Kart" with all eight values, user 2026-12-05: "one page for Kart
# and Welt"): items 0..7 the rows, then the buttons in two lines: Speichern, Löschen and
# Zurück above Umbenennen and Zurücksetzen (user 2026-12-05: first "put Umbenennen and Originalwerte one line
# above", then "swap lines 1 and 2 such that the 1st button Speichern is at top left";
# the items from left to right, because the keys step through them by number: Speichern, Umbenennen,
# Löschen, Zurücksetzen, Zurück, user 2026-12-05: "Speichern is first, so go from left to right";
# Umbenennen and Löschen are empty labels unless the values come from an own preset; the other three then have
# places of their own, user 2026-12-23: "ohne irgendwelche extra spaces"), the "Am Limit"
# line, the explanation, the names, the captions "Kart" and "Welt" in the left margin, the title (the
# preset's name; user 2026-12-05: without "Bearbeiten", "it just takes too much space").
EDIT_Y0, EDIT_Y_STEP, EDIT_Y_GAP = 114, 28, 8      # the rows (EDIT_Y_GAP more before "Schwerkraft")
EDIT_ITEM_SAVE, EDIT_ITEM_RENAME, EDIT_ITEM_DELETE, EDIT_ITEM_RESET, EDIT_ITEM_BACK = range(EDIT_ROWS, EDIT_ROWS + 5)
EDIT_Y_UPPER, EDIT_Y_LOWER = 510, 548
# Per item (in item order): its text (index in "edit_buttons"), (x, y) with an own preset, (x, y) with a built-in
# base (None: an empty label). Full size, as the other pages' buttons; the lower line stands between the
# upper line's buttons: with a built-in base two above, as "Zufall" and "Standardwerte" of a tab, and one in the middle below. "Fahrer" and the grid of "Items" have the same five at the same
# places (edit_buttons; CHARS_ITEM_SAVE, ITEMD_ITEM_SAVE).
EDIT_BUTTONS = (
    (0, (-225.0, EDIT_Y_UPPER), (-TAB_X_ALL, EDIT_Y_UPPER)),   # Kopie speichern (TXT_EDIT_COPY)
    (1, (-160.0, EDIT_Y_LOWER), None),     # Umbenennen
    (2, (45.0, EDIT_Y_UPPER), None),       # Löschen
    (3, (160.0, EDIT_Y_LOWER), (0.0, EDIT_Y_LOWER)),          # Zurücksetzen
    (4, (260.0, EDIT_Y_UPPER), (TAB_X_ALL, EDIT_Y_UPPER)),    # Zurück; with changes of an own preset, which leaving saves: Speichern (edit_back)
)
EDIT_X_CAPTION = -340.0
# The edit page in the second step of the tuning class (edit_short): two rows, further down, and in place of
# the five buttons "Zurücksetzen" and "Zurück".
EDIT_Y0_SHORT, EDIT_Y_STEP_SHORT = 200, 48
EDIT_X_SHORT = (-130.0, 130.0)
TUNE_LIMIT_ITEM = {"tuning": 7, "erw": ERW_ITEM_LIMIT, "kart": EDIT_ITEM_BACK + 1, "world": 2, "opp": OPP_ITEM_CHARS + 2,
                   "chars": CHARS_ITEM_SAVE + len(EDIT_BUTTONS),
                   "items": ITEMS_ITEM_LIST + 2,                  # the rows, the button "Items", "Zurück"
                   "itemd": ITEMD_ITEM_SAVE + len(EDIT_BUTTONS),    # the cells, the buttons "Stärken", the five
                   "reset": len(TRACK_ROWS) + 2,    # the rows, "Strecken-Varianten", "Weiter"
                   "itemx": ITEMX_SLOTS + 1}      # the label's item on each page
TUNE_Y_LIMIT = {"tuning": 352, "kart": 366, "world": 220, "opp": 351, "chars": 428, "items": 351, "itemd": 432,
                "itemx": 405}
ITEMS_ITEM_TITLE = TUNE_LIMIT_ITEM["items"] + 2 + len(ITEMS_ITEM_ROWS)   # behind the explanation and the names
OPP_ITEM_TITLE = TUNE_LIMIT_ITEM["opp"] + 2 + len(OPP_ITEM_ROWS)
# ... and its button "Strecken-Varianten" (2.0), which opens PAGE_TV: eight values, "Zufall", "Standardwerte", "Zurück", the explanation, eight names
RESET_ITEM_VARS, RESET_Y_VARS = len(TRACK_ROWS), 436
PAGE_TV = 0x34
TV_ITEM_RANDOM, TV_ITEM_STD, TV_ITEM_BACK, TV_ITEM_INFO, TV_ITEM_NAMES = range(8, 13)
TV_Y0, TV_Y_STEP, TV_Y_INFO = 108, 33, 384
TV_X_NAMES, TV_X_VALUES = -468.0, 142.0
RESET_ITEM_TITLE = TUNE_LIMIT_ITEM["reset"] + 2 + len(TRACK_ROWS)
TAB_ITEM0 = {PAGE_ERW: ERW_ITEM_TITLE + 1, PAGE_OPP: OPP_ITEM_TITLE + 1, PAGE_ITEMS: ITEMS_ITEM_TITLE + 1,
             PAGE_RESET: RESET_ITEM_TITLE + 1}
# ... and its button "Weiter" (right in front of the explanation)
TAB_NEXT = {page: TUNE_LIMIT_ITEM[name] - 1 for page, name in ((PAGE_ERW, "erw"), (PAGE_OPP, "opp"), (PAGE_ITEMS, "items"), (PAGE_RESET, "reset"))}
# Up and down from the values lead to "Zurück", whatever the column (user, 2026-12-22): page -> its first button, "Zurück".
GRID_BACK = {PAGE_KART: (EDIT_ITEM_SAVE, EDIT_ITEM_BACK), PAGE_CHARS: (CHARS_ITEM_SAVE, CHARS_ITEM_SAVE + 4),
             PAGE_ITEMD: (ITEMD_ITEM_SAVE, ITEMD_ITEM_SAVE + 4), PAGE_VARS: (VARS_ITEM_NEW, VARS_ITEM_BACK)}
CHARS_NAMES = CHARS + 1         # the names of "Fahrer": the seven characters and "Du"
CHARS_ITEM_HEADS = TUNE_LIMIT_ITEM["chars"] + 2 + CHARS_NAMES     # behind the explanation and the eight names
CHARS_ITEM_TITLE = CHARS_ITEM_HEADS + len(CHARS_COLS)              # the title ("Fahrer: <the chosen preset>")
EDIT_ITEM_CAPTIONS = TUNE_LIMIT_ITEM["kart"] + 2 + EDIT_ROWS       # behind the names of the rows
EDIT_ITEM_TITLE = EDIT_ITEM_CAPTIONS + 2
ITEMD_ITEM_NAMES = TUNE_LIMIT_ITEM["itemd"] + 2                    # behind the explanation
ITEMD_ITEM_HEADS = ITEMD_ITEM_NAMES + ITEMD_ROWS
ITEMD_ITEM_TITLE = ITEMD_ITEM_HEADS + ITEMD_HEADS
ITEMX_ITEM_NAMES = TUNE_LIMIT_ITEM["itemx"] + 2
ITEMX_ITEM_TITLE = ITEMX_ITEM_NAMES + ITEMX_SLOTS

# Top speed (1.9, the user asked on 2026-11-23): the tuning pages and the pause page show the
# top speed the values give, in km/h (1 unit/s = 3.6 km/h). Measured on an endless straight
# (sandbox/tools/topspeed.py: about 420 runs of 60 FPS physics, all seven characters)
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
