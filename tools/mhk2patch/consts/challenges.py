"""Challenges: the runtime block, saved challenges and their page, the question page, the
challenge page's layout and texts, the draw and its sets, the medals' pace tables, the
hooks into the race, the HUD and the result pages. Also text ids that 1.13 added for other
pages (achievements, highscore lists per preset, tuning and edit page).
"""
from .tuning import *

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
# CH_METRES: the metres the HUD shows last (for the tests). CH_SEED: the generator's state (driver and
# tuning of a daily one), CH_SEED0: the six-digit seed drawn (the pages show it for a random challenge).
# CH_FROM: the challenge page was left with "Zurück" (the race mode page then selects its button).
CH_NEWBEST = CH_DATA + 0x34    # the last daily run became the best of the day (ch_promote)
CH_CAN = CH_DATA + 0x38        # the power can of this race was given (ch_finish; ch_grid clears it)
# Every challenge race gives player 1 one power can ("Powerdose", user, 2026-11-27): the held
# power-up car+270h (-1 none) becomes 7 on the first racing frame. Car::Update fires it on the
# fire key (0x4330FA..0x433129); the car reset at the race start and restart (0x436F21) clears it.
CAR_HELD_POWERUP, POWERUP_CAN = 0x270, 7
CAR_ACTIVE_POWERUP = 0x274         # the power-up working now (Blaulicht, Schutzschild, Turbodose while on), -1: none
CH_SET = CH_DATA + 0x3C        # the column of the pace tables (ch_draw): the tuning set 0..63, or CH_SET_COUNT + the preset
CH_SAVE = CH_DATA + 0x40
CH_MEDALS = CH_DATA + 0x80     # three floats: the gold, silver and bronze times of the draw (ch_medals); all 0: not measured, no medals
assert CH_SAVE + 4 * 13 <= CH_MEDALS
# Saved challenges (patch 1.12, user 2026-11-30): every challenge has a best time and a phantom
# now, not only the daily one. CH_BEST is the best time of the challenge drawn (0: none yet),
# CH_SAVED its entry in the list file STR_CHL_FILE (-1: not saved). A saved challenge is one
# entry of CHL_ENTRY bytes (CHL_FIELDS); the file grows without a limit. A random challenge is a seed and a preset
# (1.14, #45): the same seed with another preset is another entry of the file, but the list shows a seed once (challenge_saved.py): CH_SAVED is the
# place in that list, km_svrec the entry of the preset drawn, or -1. The driver splits nothing. Phantoms: daily
# daily-<day>.mhk2 (as before), a saved random one chal-<seed>-<preset>.mhk2, the random one drawn last
# chal-current.mhk2 (copied to chal-<seed>-<preset>.mhk2 when it is saved after its race).
CH_BEST = CH_DATA + 0x90
CH_SAVED = CH_DATA + 0x94
CHL_TOP = CH_DATA + 0x98       # the list page: the first entry it shows (the places of challenge_saved.py, the oldest first)
CHL_SEL = CH_DATA + 0x9C       # ... the entry selected (and drawn)
CHL_COUNT = CH_DATA + 0xA0     # ... the number of places when the page was built
CHL_PREV = CH_DATA + 0xA4      # ... the item selected when the page was built
CH_VER = CH_DATA + 0xAC        # the draw version of the challenge drawn (CH_DRAW_VERSION)
CH_PRESET = CH_DATA + 0xF4     # (+B0h..+F3h: the stats of extras.py) the preset (number in TUNE_PRESETS, or CH_PRESET_MIX + a tuning set) of the challenge drawn, -1: a daily one with a tuning set
CH_BESTCHAR = CH_DATA + 0xF8   # who drove the best time CH_BEST: the driver of the phantom (ch_ghostchar, ch_ghostcar)
CH_LEVEL = CH_DATA + 0xFC       # what of the tab "Level" is drawn: 0 nothing of it, 1..48 the level, month << 8 | 1..24 a level of that month (LV_MONTH_ID)
assert CH_LEVEL + 4 <= CH_DATA + 0x100             # the update check's block follows at CH_DATA + 100h
CHL_ENTRY = 0x20
CHL_FIELDS = ("day", "seed", "best", "track", "metres", "start", "pick", "char")   # dwords; day 0 = random, best a float
# "char": bits 0..7 who drove the best time, 8..15 the draw version, 16..23 the preset + 1 (0: a tuning set).
CHL_VER_SHIFT, CHL_PRESET_SHIFT = 8, 16
# Nothing reads CHL_UNUSED, a new entry has 0 there (builds before 1.14-pre293 wrote the stretch and a speed, those up to pre315 the preset chosen last into "pick").
CHL_UNUSED = ("metres", "start", "pick")
SV_ROOM = 256                       # entries that the memory of the list has room for at first
SV_TRIES = 400                      # so often a Mix is drawn that the seed does not have yet
# A new file whenever its entries would be other challenges now: challenges.dat has seeds of the old draw, challenges2.dat
# entries without a preset, challenges3.dat daily ones of another draw (all only before 1.14 was out). The patch leaves the old files alone.
STR_CHL_FILE = "data\\Phantom\\challenges4.dat"
STR_CHAL_FMT = "data\\Phantom\\chal-%u-%u.mhk2"    # seed, preset
STR_CHAL_CUR = "data\\Phantom\\chal-current.mhk2"
PAGE_CHL = 0x23
CHL_ROWS = 8                  # a group of a list: 1-8, 9-16, ... (user, 2026-12-26: the 8 tracks at once)
CHL_ROW_SIZE = 256            # a row in km_rows (payload/challenge_rows.py)
assert CHL_ROWS & (CHL_ROWS - 1) == 0 and CHL_ROW_SIZE & (CHL_ROW_SIZE - 1) == 0
# The heights of what a challenge page shows: one set for all of them, the four tabs, the page of two players and the question before
# "Löschen" (#45), so that the same things stand in the same places. From the top: the tabs; the preset or the offers; the driver;
# the values (one to three lines); the head of the list (its choice, how far, the pager); CHL_ROWS rows; the
# medal times; the buttons. A page without a list has that room free: Zufall for "Auswahl", both pages of 22h for the best time, which a row has.
CH_Y_TABS = 116
CH_Y_PRESET, CH_Y_DRIVER = 146, 174
CH_X_NEWS = -140.0                      # (left of the logo)
CH_Y_NEWS = 88                          # above the tabs: what opened last, or what opens next (ch_news)
CH_Y_VALUES = 204
CH_Y_HEAD, CH_Y_STATUS = 268, 270
CH_Y_ROW0, CH_Y_ROW_STEP = 294, 22
CH_Y_MEDALS, CH_Y_BEST = 476, 446
CH_Y_CHOICE, CH_Y_CHANCE = 290, 318     # Zufall: "Auswahl", "Mix-Chance"
# the buttons below the challenge, in the same places on all three tabs (user, 2026-12-23): "Seed eingeben", "Speichern" (on
# Gespeicherte "Löschen"), "Weiter", and "Zurück" below them; Q and E keep the one selected (ch_keep)
CH_X_BOTTOM, CH_Y_BOTTOM, CH_Y_BACK = (-245.0, 14.0, 245.0), 508, 550        # (14: "Gespeichert" beside "Seed eingeben «")
# the pictures of the track, left of the list, and of the driver, right of the preset and the values, in the same places on every page
# that shows the lines (x, y, width, height)
CH_PICS = ((22.0, 310.0, 88.0, 88.0), (690.0, 146.0, 88.0, 88.0))
# the seed or the date, small above the track's picture and around its middle (user, 2026-12-27), below the head of the list
CH_Y_SEED, CH_X_SEED = 290, CH_PICS[0][0] + CH_PICS[0][2] / 2 - 400
CH_BTN_SEED, CH_BTN_MIDDLE, CH_BTN_NEXT, CH_BTN_BACK = range(4)
# The track's minimap below its picture, with the stretch marked (1.14, user 2026-12-24: in place of "1255 m ab 14 %"):
# CH_MAP_N pieces of the road from the edges of the track that the race loads too (TrackPath), as wide and as stretched as
# Hud::DisplayTrack draws them. The colours are CH_COLORS; the finish is CH_MAP_BAND of the path to each side, the start
# the green dot of the race's own map (trackIcons.png, the part CH_MAP_DOT_UV).
CH_MAP_RECT = (17.0, 403.0, 98.0, 98.0)
CH_MAP_N = 128
CH_MAP_BAND = 0.013
CH_MAP_DOT_UV, CH_MAP_DOT = (0.75, 0.0, 0.25, 0.25), 12.0
STR_CH_MAP_PATH = "<PP>\\level%02d\\objects\\"
OP_NEW, TRACK_PATH_SIZE = 0x005787AA, 0xB0        # cdecl; what the race start (0x408EB2) allocates
TRACK_PATH_CTOR, TRACK_PATH_LOAD, TRACK_PATH_DELETE = 0x00445D90, 0x00445290, 0x00445E40     # thiscall: (), (char* folder), (1)
TRACK_PATH_LEFT, TRACK_PATH_RIGHT = 0x6C, 0x7C    # of a TrackPath: the vectors (begin, end) of the edges' points, 3 floats each
RW_ENGINE = 0x0087CB40                            # -> RwEngineInstance: +18h the near z, +30h RwIm2DRenderPrimitive
RSTATE_INIT, RSTATE_SET, RSTATE_RESTORE = 0x0047CD30, 0x0047CDB0, 0x0047C9E0      # thiscall, a 10h-byte object: (), (state, value), ()
# The columns of a row, their left edges (<halign left>): the name, the track, the preset, the time, the stars of its
# medal (medal_stars: up to 48 wide). The digits are not all as wide (a time up to 93), so the stars have a column of their own.
CHL_X_NAME, CHL_X_TRACK, CHL_X_PRESET, CHL_X_TIME, CHL_X_STARS = 130.0, 270.0, 396.0, 634.0, 730.0
# behind the name letters without a colour: they make the button as wide as the row, so the mouse has the whole row
CHL_ROW_FILL = "<color 0 0 0 0>%s</color>" % ("M" * 30)
CH_ROW_ORANGE = "255 170 000 "                 # the other columns of the row under the cursor: as the menu draws the button selected
assert len(CH_ROW_ORANGE) == 12
TXT_CHL_TIME = 119
CHL_ITEM_SEED, CHL_ITEM_DELETE, CHL_ITEM_NEXT, CHL_ITEM_BACK = range(CHL_ROWS, CHL_ROWS + 4)      # CH_BTN_*
# The tab row (1.14, user 2026-12-14: "they should be 3 tabs, täglich first and pre-selected"):
# Level (since #45, the first one) | Täglich | Zufall | Gespeicherte on top of the challenge pages. Page 22h shows
# Zufall (its items 0..3 are the tabs), the list page 23h the last, page 30h the first and page 32h the second (there the tabs follow Zurück, so the rows keep
# their item numbers). The active tab is a yellow heading, the others grey; the selection shows » «.
CH_TAB_LEVEL, CH_TAB_DAILY, CH_TAB_RANDOM, CH_TAB_LIST = range(4)
CH_TABS = 4
CHL_ITEM_TAB0 = CHL_ITEM_BACK + 1             # the list page's tabs
CHL_ITEM_DRIVER = CHL_ITEM_TAB0 + CH_TABS      # ... and the row of the driver (none on an empty list)
TXT_CH_TAB, TXT_CH_TAB_ON = 1287, 1291        # 1287..1290 the tabs, 1291..1294 the active one (730..735 until there were four)
CH_TAB_SCALE, CH_TAB_GREY = 0.8, "160 160 160 255"
CH_TAB_FONT = "30px_redoutline"               # the open tab of every row of tabs: the game's headings, yellow with a red outline
# The question before a delete or an overwrite (issue #22): page 26h, built for CONF_KIND. Item 0
# "Ja, löschen" / "Ja, überschreiben", item 1 "Abbrechen" (selected), then what it is about (the
# challenge's lines, or the slot and its values) and the question as the title.
PAGE_CONF = 0x26
CONF_KIND = 0x008850A0          # 1 delete the saved challenge, 2 delete the own preset, 4 reset the stats,
                                # 5 reset the achievements (1.13); up to 1.14-pre155 also 3 overwrite the own
                                # preset, 6 reset the values to their preset
CONF_TP_RESET = 3                # reset the points of the two players (1.14)
CONF_CHL, CONF_OWN_DELETE, CONF_ST_RESET, CONF_ACH_RESET = 1, 2, 4, 5
CONF_ERW_RANDOM, CONF_ERW_STD = 7, 8      # "Zufall", "Standardwerte" of a tab over values that no preset has (1.14)
CONF_ITEM_YES, CONF_ITEM_NO = 0, 1
CONF_Y_CHL = (CH_Y_BOTTOM, CH_Y_BACK)      # the buttons below the challenge's lines
CONF_Y_OWN = (290, 330)         # ... below the slot and its values (as on the page of own presets)
TXT_CONF_TITLE0 = 111           # 111, 112: the question per CONF_KIND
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
# own column, the column headings, the button "Zufall", "Geändert", the button "Bearbeiten"
TXT_PICK, TXT_PICK_ON, TXT_PICK_NONE = 744, 745, 746
TXT_PICK_HEAD0 = 747            # 747..750
TXT_PICK_RANDOM = 751           # the button "Zufall" (#43 point 5)
TXT_PICK_CHANGED, TXT_PICK_EDIT = 752, 753
# The edit page: the title (with the preset, and its "(geändert)"), the five small buttons, the note
# that every slot is taken, the captions "Kart" and "Welt"; "Speichern" of an own preset
TXT_EDIT_TITLE, TXT_EDIT_CHANGED = 754, 755
TXT_EDIT_BUTTON0 = 756          # 756..760
TXT_EDIT_FULL = 761
TXT_EDIT_COPY = 762             # (763: TXT_CH_TOP)
TXT_EDIT_CAPTION0 = 764         # 764, 765
ACH_PRESETS_SCALE = 0.55        # (the others 0.6): 14 names take three lines
CONF_Y_RESET_INFO = 184         # the line of what a reset clears, above the buttons at CONF_Y_OWN
OWN_FLAG_SEED = 2                             # OWN_FLAG while the name page takes a seed
OWN_FLAG_VAR = 3                              # ... the name of a variant (vars_rename)
TXT_CH_SAVE, TXT_CH_SAVED, TXT_CH_LIST, TXT_CHL_TITLE, TXT_CHL_ROW, TXT_CHL_DAY, TXT_CHL_EMPTY, \
    TXT_CH_VALUES, TXT_CHL_DELETE, TXT_CHL_SEED, TXT_CHL_SEED_TITLE, TXT_CHL_SEED_PROMPT = range(188, 200)
TXT_CH_TOP = 763                # TXT_CH_VALUES, TXT_CH_TOP: a challenge's values in three short lines between its pictures, the top speed behind the last
TXT_CH_BEST_ANY, TXT_CH_BEST_ANY_NONE, TXT_CHL_COUNT, TXT_CH_DRAW_SEED = range(106, 110)
CH_SWAP = (0x10, 0x1C, 0x20, 0x4C, 0x58) + tuple(0x2E4C + 4 * k for k in range(8))   # class, mode, track,
# the 60 FPS switch, player 1's character, the eight tuning values (TUNE_VALUES)
# The menu: page 4 ("Rennmodus"). The game's items: 0 the label "Ein Spieler", 1 Zeitfahren, 2 Meisterschaft, 3 the label "Zwei Spieler",
# 4 Duell, 5 Meisterschaft, 6 Zurück, 7..9 the lines, 10 the title; its input goes by these numbers (1, 2, 4, 5: game mode 0..3). The patch
# (1.14, #45): item 0 is the tab "1 Spieler", item 11 (behind the game's own) the tab "2 Spieler" (km_mode2: the open one), item 3 the button "Herausforderung", and of the game's two pairs
# only the one of the choice shows, in the same places; the other pair is empty labels. "Herausforderung" opens the challenge pages, or
# for two players page 31h. There "Weiter" starts the race with the game's own start (0x4122E0).
PAGE_MODE, PAGE_CH = 4, 0x22
MODE_ITEM_PLAYERS, MODE_ITEM_CH, MODE_ITEM_LINE = 0, 3, 8
MODE_ITEM_LINE_TABS, MODE_ITEM_TAB2 = 7, 11      # the game's line below "Ein Spieler" (hidden: payload/tab_look.py draws both lines, as wide as the tabs), the second tab
MODE_ITEMS = ((1, 2), (4, 5))                    # the game's pair for one player, for two
MODE_ITEM_BACK, MODE_ITEM_LINE_BACK = 6, 9
MODE_Y = (230, 275, 320)                         # the pair, Herausforderung
MODE_Y_TABS, MODE_Y_LINE_TABS = 160, 205         # the tabs and the line below them, in the places of the game's label "Ein Spieler" and its line
MODE_Y_WHY = 440                                 # why Herausforderung is grey
MODE_Y_LINE_BACK, MODE_Y_BACK = 381, 391         # as far below Herausforderung as the pair is below its line (the game: 510, 520)
TXT_MODE_PLAYERS = 1310                          # 1310 "1 Spieler", 1311 "2 Spieler": the open tab
TXT_MODE_PLAYERS_OFF = 1346                      # 1346, 1347: the other one, grey
# The two-player mode "Duell" (stock 285) is "Challenge" in the English game's text.csv, the name
# of the patch's mode: the patch names it "Duel" (user, 2026-12-02)
TXT_DUEL = 285
CH_ITEM_LEVEL, CH_ITEM_DAILY, CH_ITEM_RANDOM, CH_ITEM_LIST, CH_ITEM_SEED, CH_ITEM_SAVE, CH_ITEM_NEXT, CH_ITEM_BACK = range(8)   # 0..3 the tabs, then CH_BTN_*
# The rows of the preset and of the driver (1.14, #45): on Zufall arrow items behind the buttons (left / right, a click on
# an arrow, R, Entf). Gespeicherte has only the row of the driver
# (CHL_ITEM_DRIVER). ch_row_add, ch_row_input; the row's number: 0 the preset, 1 the driver.
CH_ITEM_ROW0 = CH_ITEM_BACK + 1
CH_ROWS = 2
# Zufall has a third row, "Auswahl", above them (1.14, #45): all presets, or the three offers (offers_roll) as three
# buttons in place of the row of the preset (its item is an empty label then). ch_row_add's number of the row: 2.
CH_ROW_MODE = 2
CH_ITEM_MODE = CH_ITEM_ROW0 + CH_ROW_MODE
# ... and with the offers a fourth one below it, "Mix-Chance" (CH_MIX_SAVE); ch_row_add's number of the row: 3.
CH_ROW_CHANCE = 3
CH_ITEM_CHANCE = CH_ITEM_ROW0 + CH_ROW_CHANCE
CH_ROW_TRAPS = 4                # "Fallen", only for ch_row_input and only on the page "Regeln" of two players (TR_ITEM_TRAPS)
CH_ITEM_OFFER0 = CH_ITEM_CHANCE + 1
CH_N_OFFERS = 3
CH_ITEM_OFFER_END = CH_ITEM_OFFER0 + CH_N_OFFERS
CH_X_OFFERS = (-186.0, 0.0, 186.0)                                      # (between the pictures; TXT_CH_OFFER is so small that the three longest names fit)
TXT_CH_ROW_MODE, TXT_CH_MODE0, TXT_CH_OFFER, TXT_CH_OFFER_ON = 1280, 1281, 1283, 1284     # 1281, 1282: the two choices
TXT_CH_ROW0 = 1271              # 1271, 1272 the arrow items, 1273, 1274 the labels
TXT_CH_ROW2 = TXT_CH_ROW0 + CH_ROWS
TXT_CH_MIX = 1275               # "Mix 37": the name of a tuning set (CH_PRESET_MIX), in a daily challenge too
TXT_CH_ROW_CHANCE, TXT_CH_CHANCE0 = 1362, 1363     # 1363..1367: the five chances
# Zufall, the line of the best time when a list knows the seed: its name and the time, or no time; the name with a preset
TXT_LV_NOSAVE = 1373                                    # "Speichern" of a locked level, grey
TXT_CONF_CHL_ALL, CONF_Y_ALL = 1372, 330                # the question before a seed with several presets goes
TXT_CH_KNOWN, TXT_CH_KNOWN_NONE, TXT_CH_KNOWN_PRESET = 1368, 1369, 1370       # 1371: the name alone
TXT_CH_TOP_TWO = 1276           # TXT_CH_TOP with a top speed for each of two players (they may have different drivers)
# The pause page in a challenge: its name and the preset, of a daily one with the date, of one without a name with the seed; behind the top speed
# the best time or that there is none; the line of the medals
TXT_CH_P_NAME, TXT_CH_P_DAILY, TXT_CH_P_SEED, TXT_CH_P_BEST, TXT_CH_P_BEST_NONE, TXT_CH_P_MEDALS = 1278, 157, 159, 158, 207, 1279
TXT_CH_RETURN = 1285            # the way out of a challenge's race, in place of "Hauptmenü" (pause page, result list)
TXT_VALUES_NONE = 1286          # a list of tuning values where all are the default
(TXT_CH_MODE, TXT_CH_TITLE, TXT_CH_RANDOM, TXT_CH_DAILY, TXT_CH_DRAW, TXT_CH_BEST,
 TXT_CH_BEST_NONE) = range(150, 157)
TXT_CH_CHAR0 = 160              # 160..166: the names of the seven characters (karts.txt order)
# The result pages in a challenge (challenge_result.py), one layout for one player and for two: a headline (the medal won or that there is none,
# without medal times a new best one; whose turn it is), below it the time left of two players, then the times in two columns (their names from the
# left edge CH_R_X_NAME on, the times up to the right edge 800 + CH_R_X_TIME), CH_R_STEP apart, and one line CH_R_GAP below them.
CH_R_Y_HEAD, CH_R_Y_LEFT, CH_R_Y_ROWS, CH_R_STEP, CH_R_GAP = 138, 172, 220, 34, 10
CH_R_X_NAME, CH_R_X_TIME = 242.0, -242.0
CH_R_NEW_COLOR = "<color 80 255 80 255>%s</color>"
TXT_CH_R_LACK = 168                                     # 168..170: how much is missing to gold, silver, bronze
TXT_CH_R_GOLD, TXT_CH_R_NONE = 173, 176                 # the headlines: 173..175 the medal, 176 none
TXT_CH_R_TIME, TXT_CH_R_TIME_NEW, TXT_CH_R_NEW = 1340, 1430, 1431      # a time, a new best one; the line of a new best time
TXT_CH_R_NAME = 1433                                    # the names of the times: this try, player 1, player 2, the best one
TXT_CH_R_MEDAL, TXT_CH_R_NEW_HEAD = 1439, 1442          # ... 1439..1441: gold, silver, bronze; "Neue Bestzeit" as the headline
CH_WON_STAGE = 0x100                                    # km_chwon: ... and the next part of the challenges (TXT_CHU_WON0)
TXT_CH_R_WON = 1443                                     # a new medal; 1444: which also opens a level
TXT_CH_R_TIME_MEDAL = 1445                              # 1445..1447: a time in the colour of gold, silver, bronze
TXT_CH_R_STARS, CH_R_X_STARS = 1567, 572.0              # 1567..1569: its stars, in a column of their own behind the times (one player), as in the lists
TXT_TP_R_LOST = 1448                                    # the headline of the second player when the time is up
TXT_TP_FIN_WON = 1449                                   # 1449..1451: won, lost, tied, big behind the finish line
TXT_TP_ASK = 1452                                       # three offers: the first player has to choose
# The three medal times: the challenge page (171), the pause page (TXT_CH_P_MEDALS)
TXT_CH_MEDALS = 171
# At the finish line the HUD shows the medal won ("Gold!!!", 127..129 for gold..bronze; nothing
# without one) big and centred, the way the two-player races show "Gewinner!!!" (stock 147, fn
# 0x418ED0 at 0x419AF6): font fields +34h / +38h = 2 while it draws. y is the text's middle, in
# units of 600 (user, 2026-12-02: "it first shows nothing, only after a few secs the result").
TXT_CH_FIN_GOLD = 127
CH_FIN_Y = 170.0
CH_WON_Y = 240.0                                        # below it a new medal and what it opens (race_hud)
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
# The draw (user, 2026-12-23/24: exactly six digits, shown as two blocks of three, "die 1. stelle legt direkt die strecke
# fest"): seed = T * 100000 + r. T = 1..8 is the track + 1 (0 is no seed, 9 stays free for a ninth track, #30). r = 0..99999
# stands for one of CH_STARTS x CH_LENGTHS pairs of a start and a length, each exactly once: p = (r * CH_R_MUL + CH_R_ADD)
# % 100000 gives k = p / 250 and j = p % 250, then j = (j + k * k) % 250 and k = (k + j * j) % 400. Every step can be undone,
# so no pair comes twice, and the squares keep neighbouring seeds apart. Start = k / 400 of the path; the length goes in equal
# steps from the track's shortest to its longest (CH_LEN_TAB). Path lengths per track measured in the game (fn 0x4437F0).
CH_PATHS = (2222.0, 1799.0, 2860.0, 3401.0, 1260.0, 2641.0, 2906.0, 2435.0)
CH_SEED_DIGITS = 6
CH_SEED_FIRST, CH_SEED_COUNT = 100000, 800000            # the seeds 100000..899999
CH_TRACK_SEEDS = 100000                                  # seeds per track
CH_STARTS, CH_LENGTHS = 400, 250
assert CH_STARTS * CH_LENGTHS == CH_TRACK_SEEDS and CH_SEED_COUNT == CH_TRACK_SEEDS * len(CH_PATHS)
CH_R_MUL, CH_R_ADD = 27183, 31416
assert CH_R_MUL % 2 and CH_R_MUL % 5 and (CH_TRACK_SEEDS - 1) * CH_R_MUL + CH_R_ADD < 1 << 32
# Metres of a stretch: 1000..1600, on a short track at most 40 % and 70 % of the path (#44: Fabrik always had 882 m)
CH_STRETCH_M, CH_STRETCH_SHARE = (1000.0, 1600.0), (0.4, 0.7)
CH_LEN_TAB = tuple((min(CH_STRETCH_M[0] / p, CH_STRETCH_SHARE[0]),
                    (min(CH_STRETCH_M[1] / p, CH_STRETCH_SHARE[1]) - min(CH_STRETCH_M[0] / p, CH_STRETCH_SHARE[0])) / (CH_LENGTHS - 1))
                   for p in CH_PATHS)                     # per track: the shortest share of the path, the step to the next
# Short stretches (1.14, user 2026-12-31: "etwa 15% kurz [...] für gold ruhig etwa mind. 5 sekunden"): the length number j is a short one when
# m = (j * CH_SHORT_MUL + CH_SHORT_ADD) % 250 is below CH_SHORT (38 of 250). Its length goes in equal steps from CH_SHORT_M of the track to just below
# the track's shortest other one, so every length stays another one, and all other seeds keep theirs. MUL and ADD were picked so that 7 of the 48
# levels are short, in five groups on six tracks, each at least a fifth shorter, with medals that recorded and live runs of computer karts confirm. The rows of CH_LEN_TAB behind the eight tracks.
CH_SHORT, CH_SHORT_MUL, CH_SHORT_ADD = 38, 97, 22
assert CH_SHORT_MUL % 2 and CH_SHORT_MUL % 5 and CH_SHORT_ADD < CH_LENGTHS
CH_SHORT_M = (450, 450, 450, 450, 350, 450, 450, 450)
CH_LEN_TAB += tuple((m / p, (lo - m / p) / CH_SHORT) for m, p, (lo, _) in zip(CH_SHORT_M, CH_PATHS, CH_LEN_TAB))
# The daily challenge: the day d gives r = d * CH_DAY_MUL % 100000, so no seed comes twice within 100000 days (273 years).
# The track: every block of eight days has all eight tracks once, (o + i * s) % 8 for its day i, with an even o and an odd s
# from the block's number (CH_DAILY_MUL); so two days in a row never have the same track, also from one block to the next.
CH_DAILY_MUL, CH_DAY_MUL = 0x9E3779B1, 40503
assert CH_DAY_MUL % 2 and CH_DAY_MUL % 5
# The seed fixes the stretch only (1.14, #45). The preset and the driver of a random challenge are the player's choice
# (CH_PICK); its CH_PRESET is set before ch_draw. A daily challenge fixes both from the day: an xorshift32 generator starts
# from the day with the bit CH_DAY_KEY, mixed by ch_mix; the driver is its first number % 7. Of the two days 2n and
# 2n + 1 one has a preset of CH_DAY_PRESETS (the next number % CH_DAY_SLOTS), the other one of the sets (% CH_SET_COUNT, again
# while it is out on the track); which one, bit 0 of the mixed n | CH_PAIR_KEY says.
CH_DAY_KEY, CH_PAIR_KEY = 0x80000000, 0x40000000
# The three offers of Zufall and of two players and the Mix behind "Mix ?" do not follow from the seed (user, 2026-12-27): they are drawn anew with
# each stretch (offers_roll, mix_roll; ch_next from the mixed tick count) and stay until the next one. The player sets the chance of a
# Mix, CH_CHANCE_STEP % x 0..4. Only CH_CHANCE_CAP of the three places can have one (user: "nur die anzahl plätze dafür auslosen, die es
# max. sein können"), each of them with that chance; the others have presets of CH_PRESETS without those of CH_PRESET_OUT on the
# track. Then the three are shuffled. All are different, and no Mix is out on the track (CH_PAIR_OUT).
CH_CHANCE_STEP, CH_CHANCE_CAP = 25, (0, 1, 2, 3, 3)
CH_CHANCES, CH_CHANCE_DEFAULT = len(CH_CHANCE_CAP), 1
assert CH_CHANCE_STEP * (CH_CHANCES - 1) == 100
# ch_mix: MurmurHash3's finalizer (fmix32), a bijection. A random seed is the mixed tick count % CH_SEED_COUNT +
# CH_SEED_FIRST: the tick count alone grew by the milliseconds between two clicks (user, 2026-12-01: "always increased
# by about 700").
CH_MIX_MUL = (0x85EBCA6B, 0xC2B2AE35)
CH_MIX_SHIFT = (16, 13, 16)
# Draw versions: version 1 was changed in place for the six-digit seeds (1.14, user 2026-12-24: nobody else had the patch
# yet); the 32-bit seeds of 1.11..1.14-pre are gone. A saved challenge stores its version (CHL_VER_SHIFT). A typed text
# that has not exactly six digits is no seed: longer ones stay free for later draw versions. Everything the draw reads
# belongs to it: the constants above, the 7 characters, the sets CH_SETS_V1, the pairs CH_PAIR_OUT, CH_PRESET_OUT, CH_DAY_PRESETS, CH_DAY_SLOTS, the
# values of the presets. The medal tables
# (CH_PACE_*) are no part of it, they only move the medal times. Once others play it, a change of the draw is a new
# version.
CH_DRAW_VERSION = 1
# The version of a short stretch (CH_SHORT), also of its entries in the files: until 1.14-pre477 its seed gave a longer one (version 1), and no time of
# that one may count. ch_draw sets CH_VER; an entry of version 1 loses its time when it is read (chl_fix). All other seeds keep version 1 and their times.
CH_SHORT_VERSION = 2
CH_SET_COUNT = 64
# The 64 sets of draw version 1, a table since 2026-12-01 (1.12-pre). They were drawn by a generator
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
# sandbox (computer karts with the learned driver at full throttle, sandbox/tools/
# stretch_pace.py and pace_pairs.py --tables; 2026-11-28: every set on every track, 512 races with
# the 1.11-pre17 build). CH_PACE_PAIR: lap time per track and set; CH_PACE_LOSS: the standing
# start per set (seconds); CH_PACE_CHAR: factor per character; CH_PACE_SHAPE: per track the time
# of each 1/64 of the path (any unit). Up to pre17 a lap time per track times a factor per set:
# off by 3.4 % on a lap in the middle, up to 54 % (set 7 on the snow track: the karts crawl at 0.6
# of the top speed on the low-grip road, the user's seed 50270500 had no medal in reach).
# The draw skips the pairs of CH_PAIR_OUT (53 of 512): the karts crawl (below 0.8 of the track's
# usual share of the top speed) or lose their time at one spot (a stretch off the track's shape by
# more than 20 %). With the pairs in the draw, a stretch is off by 1.8 % in the middle.
# Ägypten again 2026-12-31: its laps and shape minus the gain of the improved karts' new line into the cave (consts/presets.py, CH_PACE_ROAD).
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
    (51.68, 54.30, 80.98, 53.28, 68.10, 56.85, 51.38, 82.91, 69.61, 58.76, 66.42, 59.74, 58.35, 120.60, 64.62, 67.42,
     60.62, 60.97, 77.17, 53.10, 73.39, 48.44, 59.88, 63.67, 61.09, 48.20, 51.28, 64.80, 63.86, 62.35, 67.84, 51.03,
     55.04, 65.39, 56.90, 51.05, 59.56, 60.19, 53.89, 50.88, 94.26, 69.92, 52.56, 69.13, 55.13, 49.86, 62.12, 84.99,
     52.16, 80.45, 53.40, 75.59, 65.40, 62.48, 67.90, 52.46, 56.08, 54.47, 73.38, 60.17, 54.89, 49.65, 53.00, 56.17),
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
# Part of the draw: new pace measurements change CH_PACE_*, not this.
CH_PAIR_OUT =(0x0000000000002000, 0x000080001050A084, 0x0000000000002000, 0x0000800000402400,
    0x04438B8241F13744, 0x000802000040B444, 0x0000000000802400, 0x0000800000002400)
assert len(CH_PACE_PAIR) == 8 and all(len(laps) == CH_SET_COUNT for laps in CH_PACE_PAIR)
assert len(CH_PAIR_OUT) == 8 and all(m < (1 << CH_SET_COUNT) - 1 for m in CH_PAIR_OUT)   # a set left on each track
CH_PACE_LOSS = (0.73, 0.49, 0.44, 0.66, 0.72, 0.71, 0.49, 0.90, 0.57, 0.81, 1.96, 0.95, 0.96, 0.73, 0.53,
    0.39, 0.36, 0.24, 0.99, 0.69, 2.93, 0.55, 0.96, 0.92, 0.00, 0.62, 1.04, 1.24, 0.83, 0.43,
    0.77, 1.11, 0.43, 0.92, 0.91, 1.19, 1.06, 0.61, 0.60, 1.03, 0.93, 1.07, 0.21, 0.82, 0.87,
    0.91, 0.43, 1.15, 0.65, 0.04, 0.35, 0.28, 0.41, 0.73, 1.16, 1.12, 0.42, 0.19, 0.54, 0.84,
    0.49, 1.35, 0.90, 0.41)
# No longer the pure measurement (0.988, 0.992, 1.011, 1.003, 0.983, 1.012, 1.011, which pace_fit.py and pace_pairs.py --tables still print):
# in the user's runs of saved daily challenges with several drivers the slower ones lost more than the computer karts do, so all but
# Moorhuhn and Hank have more time since 2026-12-31 (0 to 3.8 %). No medal became harder.
CH_PACE_CHAR = (0.988, 1.010, 1.040, 1.020, 1.000, 1.050, 1.011)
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
    (193, 152, 155, 174, 163, 149, 165, 146, 128, 131, 160, 75, 382, 176, 151, 141, 152, 323, 207, 127, 141, 115,
     161, 194, 142, 144, 132, 139, 140, 139, 139, 158, 163, 151, 141, 148, 129, 126, 131, 167, 118, 276, 236, 172,
     166, 148, 138, 146, 154, 130, 123, 115, 125, 131, 117, 138, 138, 151, 204, 141, 127, 104, 185, 170),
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
DAILY_MAGIC = 0x34594144            # "DAY4", only read since the week has its file (STR_WK_FILE) ("DAYC", "DAY2", "DAY3" before 1.14: best times of other draws)
# The preset and the driver chosen for random challenges, kept in settings.dat behind the best time of the day: bits 0..7
# the preset, 8..15 the driver (7 and more: the player's own one, until another is chosen), 16..31 the marker.
CH_PICK = DAILY_ENTRY + 0x10
CH_PICK_MAGIC = 0x4350              # "PC"
CH_PICK_OWN = 0xFF
CH_MODE = CH_PICK + 4               # CH_MODE_OFFERS: Zufall shows the seed's three offers; anything else: all presets
CH_MODE_OFFERS = 0x3352464F         # "OFR3"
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
RESULT_ITEM_MENU = 2             # its button "Hauptmenü"
# In a list (Level, a month, Gespeicherte) the page has a fourth button, "Nächstes Level": item 2 starts the next one (grey: none is open), item 3
# is the way out, below the game's line at 540. Three buttons stand between the lines of the result and that line, where the game has
# two (440, 490).
RESULT_ITEM_NEXT, RESULT_ITEM_OUT = 2, 4             # (3 is the line)
RESULT_Y_NEXT = (410, 450, 490, 550)                 # the four buttons
RESULT_Y_LINE = 540
TXT_CH_NEXT = 1314               # "Nächstes Level", for a level of the month and a saved challenge too (1315, 1316: TXT_RACE_PAIR)
TXT_CH_NEXT_LOCKED = 1318        # "Nächstes Level", grey
TXT_CH_NEXT_DAY = 260            # on Täglich "Nächster Tag": each of these texts and those behind the finish line (TXT_RACE_PAIR, TXT_RACE_OFF) + this
# The same button on the pause page (0Bh; 0Ah without "Neustart"): in place of the way out, which moves down (added behind the title).
PAUSE_ITEM_WAY = {0x0A: 5, 0x0B: 6}
PAUSE_Y_WAY = 514                # its y below a button for the next one
# The pause page has read "menu select": mov eax,[esi+148h], the selection it acts on.
PAUSE_SEL_HOOK, PAUSE_SEL_ORIG = 0x00414BD8, "8B 86 48 01 00 00"
# The menu's loading picture (fn 0x415E70): the call between its path ([esp]) and the read. The race's one: loading_%02d.bmp, the number
# is the track's folder: gp+0xFB78 (the track list) of its position + 1.
LOADPIC_CALL, LOADPIC_ORIG = 0x004161B9, 0x004082B0
STR_LOADPIC_TRACK, GP_TRACK_LIST = 0x0059644C, 0xFB78
CHL_E_TRACK = 0x0C               # an entry of the list file: its track
CH_LIST_HOOK, CH_LIST_ORIG, CH_LIST_BACK, CH_LIST_END = 0x0042351F, "53 8D 84 24 60 08 00 00", 0x00423527, 0x00424658
# Hud::Draw, the best time top right: the best lap [Hud + player * 4 + 18h], read at 0x41965C.
CH_HUDBEST_HOOK, CH_HUDBEST_ORIG, CH_HUDBEST_BACK = 0x0041965C, "8B 4C 86 18 51", 0x00419661
# Its three lines top right: total (y 20), lap (y 40: text 103 and its time, 0x4193FA..0x4195D2),
# best time (y 60, times the HUD's scale, at 0x4195E6). A challenge has no laps, so its lap time
# always equals the total: no lap time there (user 2026-12-23). The best time takes its line when no medal is left.
CH_HUDLAP_HOOK, CH_HUDLAP_ORIG, CH_HUDLAP_BACK = 0x004193FA, "57 8D 54 24 28 6A 67", 0x00419401
CH_HUDLAP_END = 0x004195D2
# Two players (1.14, #45): the lap line is the player's own best time of the turn (with the game's text 104, "Bestzeit"), the third line the
# time to beat of the other one, with the player's name; each one only when there is such a time.
CH_HUDBEAT_HOOK, CH_HUDBEAT_ORIG, CH_HUDBEAT_BACK = CH_HUDLAP_END, "57 8D 4C 24 28 6A 68", 0x004195D9
CH_HUDBEAT_END, TXT_HUD_BEST = 0x004197A4, 104          # behind the third line (ebp = 0Fh there)
CH_HUDROW_HOOK, CH_HUDROW_ORIG, CH_HUDROW_BACK = 0x004195E6, "D9 44 24 10 D8", 0x004195F0
# The labels of these lines start HUD_LABEL_X (the game's float 200.0) units of 800 left of the right edge, the times begin HUD_X_GAME left of it, 100
# behind the labels. "Giocatore 2" (104 wide) needs more: two players have TP_HUD_LABEL_X for all their lines.
CH_HUDLABEL_HOOK, CH_HUDLABEL_ORIG, CH_HUDLABEL_BACK, HUD_LABEL_X = 0x00419221, "D9 44 24 1C D8", 0x0041922B, 0x00597338
TP_HUD_LABEL_X = 220.0
HUD_ROW_LAP, HUD_ROW_BEST = 0x0059731C, 0x005965D8     # the game's floats 40.0 and 60.0
# In a challenge the lap line is the next better medal than CH_BEST (user 2026-12-23): its name in its colour in place
# of the game's text 103, its time in place of the lap time (read at 0x419484). The game writes a time as "mm:ss:hh" in
# two functions that round differently: the HUD's (0x418090) and the menu's (TIME_TEXT). The medal's time takes the
# menu's, so it is the same text as on the challenge page and the pause page. With gold there is no such line.
CH_HUDMED_HOOK, CH_HUDMED_ORIG, CH_HUDMED_BACK = 0x00419484, "8B 4C 86 10 51", 0x00419489
CH_HUDTIME_CALL, HUD_TIME_TEXT = 0x00419497, 0x00418090
TXT_CH_HUD_MEDAL = 1267         # 1267..1269: gold, silver, bronze
# The phantom's driver at race start: [GameParameters + slot * 6Ch + 0A9ECh], the character in the
# header of the class's and track's phantom file (0x4099B1). A challenge's phantom always has the
# challenge's driver (the daily draw fixes it), so in a challenge it is player 1's character.
CH_GHOSTCHAR_HOOK, CH_GHOSTCHAR_ORIG = 0x004099B1, "8B AC 07 EC A9 00 00"
# The car reset (race start and restart) builds each car again, with its own character and name (0x4343E0): the phantom's
# car takes the driver of the best time there, who can be another one since the race started (ch_ghostcar).
CH_GHOSTCAR_HOOK, CH_GHOSTCAR_ORIG = 0x00437048, "8B 86 30 03 00 00"
CH_CAR_NAMES = ("moorhuhn", "lesshuhn", "moorfrosch", "pumpkin", "snowman", "turtle", "hank")
CH_DAYS_1601_TO_0 = 584694      # days from 1601-01-01 to the civil_from_days epoch (0000-03-01)
# The tab "Level" (1.14, #45; payload/challenge_levels.py, challenge_level_page.py): the 48 levels of CH_LEVELS, the 24 levels of the
# month and those of the month before, page 30h. Both kinds come in packs of 8, each with the 8 tracks in the order of the game. A level of the month
# has the stretch of a day that no calendar reaches, month * 32 + 0..23, on the track of its number (challenge_month_seed), and one preset (user,
# 2026-12-28; before, the three offers of its seed: LV_MONTH_FILES numbers per level, of which only the first is used now).
PAGE_LV = 0x30
LV_LEVELS, LV_MONTHLY = 48, 24
LV_LISTS = 3                                            # km_lvlist: 0 the levels, 1 this month, 2 the month before
LV_ALL = LV_LEVELS + 2 * LV_MONTHLY                     # all of them, in this order (lv_all, challenge_level_id)
LV_MONTH_ID = 8                                         # CH_LEVEL: from this bit on the month (challenge_month)
LV_KEYS = max(LV_LEVELS, LV_MONTHLY)                    # the levels of the longest list
LV_MONTH_FILES = 3
# The presets of a month (challenge_month_presets, lv_preset): those of CH_DAY_PRESETS that the track allows, each one again only when all others were there.
# Part of the draw. The months from LV_MONTH_FIRST on that LV_MONTH_SET lists have what the first offer of each seed was, so the times stayed.
LV_PRESET_KEY, LV_MONTH_FIRST = 0x10000000, 2026 * 12 + 10
LV_MONTH_SET = ((15, 4, 2, 2, 12, 12, 6, 17, 2, 15, 5, 5, 15, 9, 7, 12, 4, 10, 13, 7, 12, 12, 12, 9),
                (5, 9, 8, 13, 17, 5, 3, 5, 9, 6, 8, 2, 12, 3, 12, 15, 7, 4, 15, 17, 4, 5, 18, 4))
assert all(len(month) == LV_MONTHLY for month in LV_MONTH_SET)
LV_KEY_SHIFT = 20                                       # a key: seed | preset << 20
LV_LOCKED = 4                                           # km_lvmed: 0..3 the medal (3 gold), 4 a locked level
# The best times: entries like those of challenges4.dat (CHL_FIELDS). Their day is 0 for a level and LV_MONTH_BIT | month for a level of
# the month, their track the number of the phantom file (0..143, challenge_month_slot): even and odd months have their own half, so this month
# never writes over the one before. LV_ANY (km_lvwant): any of both. (Until 1.14-pre266 the months had 30 other stretches and the bit
# 80000000h: such entries match nothing and go when their number is needed.)
STR_LV_FILE = "data\\Phantom\\levels1.dat"
STR_LV_FMT, STR_LV_FMT_MONTH = "data\\Phantom\\level-%d-%d.mhk2", "data\\Phantom\\month-%02d-%d.mhk2"
LV_MONTH_BIT, LV_ANY = 0xC0000000, 1
# The best time of each driver (payload/challenge_drivers.py): entries like those of challenges4.dat with the day 0, one per seed, preset and driver, and
# their phantoms (seed, preset, driver); those of the random challenge that is not saved (driver). The line top right: behind the
# game's third line, the driver's name in its small font.
STR_DR_FILE = "data\\Phantom\\drivers1.dat"
STR_DR_FMT, STR_DR_CUR = "data\\Phantom\\driver-%d-%d-%d.mhk2", "data\\Phantom\\driver-current-%d.mhk2"
TXT_DR_HUD = 1348                                       # 1348..1354: the drivers
DR_HUD_HOOK, DR_HUD_ORIG, DR_HUD_BACK = CH_HUDBEAT_END, "8B 56 04 D9 84 96 84 00 00 00", 0x004197AE
# The time trial's phantom per driver (payload/driver_trial.py), beside phantom-<class>-<track> and phantom-6-<preset>-<track>: no name with "phantom-", the
# prefix of those. The id of this PC, 32 characters, is what the game writes into the header (+28h) of a run.
TT_OWN_FMT, TT_OWN_PRESET_FMT = "data\\Phantom\\own-%d-%02d-%d.mhk2", "data\\Phantom\\own-6-%s-%02d-%d.mhk2"
MACHINE_ID = 0x005C38DC
# The second phantom (payload/second_phantom.py), the own run of the driver chosen when the best one is another driver's: a second car without a body (Car+2ACh
# is 2 there, 1 in the first one's; the game asks for 0 or not) and a second recorder. The game's functions of a recorder: by its name find, make, delete;
# stop, advance the clock, start (1 record, 0 replay), clock to 0, load a file.
CAR_PHANTOM, PHANTOM_SECOND = 0x2AC, 2
STR_PH2 = "phantom replay 2"
REC_FIND, REC_CREATE, REC_DESTROY = 0x0043B980, 0x0043DC60, 0x0043DCF0
REC_STOP, REC_TICK, REC_START, REC_RESET, REC_LOAD = 0x0043B380, 0x0043B3D0, 0x0043CF00, 0x0043CF70, 0x0043E340
FILE_OPEN, STR_OPEN_READ = 0x00451850, 0x00595EF4        # File* FileManager::Open(name, mode, 0); "rb"
PH2_CALLS = ((0x004092B6, REC_CREATE, "ph2_create"), (0x00406779, REC_RESET, "ph2_reset"), (0x0040746E, REC_TICK, "ph2_tick"),
             (0x00403924, REC_DESTROY, "ph2_destroy"), (0x00409BEC, REC_START, "ph2_start"), (0x004073AC, REC_START, "ph2_start"),
             (0x00432B15, REC_FIND, "ph2_find"))
PH2_SHOWN_HOOK, PH2_SHOWN_ORIG = 0x0042E60E, "39 AE D0 02 00 00"
PH2_DOT_HOOK, PH2_DOT_ORIG = 0x00433FD2, "8A 48 54 84 C9"           # the phantom's dot on the minimap: is there one (gp+54h)?
PH2_CAR_HOOK, PH2_CAR_ORIG, PH2_CAR_BACK = 0x00409A8B, "33 F6 8D 49 00", 0x00409A90    # behind the phantom's car
PHANTOM_CAR_MAKE = 0x00409910                           # ... where the game makes it
DR_ROW = 80.0                                           # its height (with gold HUD_ROW_BEST)
LV_ITEM_LIST = CHL_ITEM_DRIVER + 1                      # behind the items of the list page: the choice of the list, the pager
LV_ITEM_PAGER = LV_ITEM_LIST + 1
CHL_ITEM_PRESET = LV_ITEM_LIST                          # Gespeicherte has the row of the preset there
LV_X_LIST, LV_X_COUNTS, LV_X_COUNTS_WIDE, LV_X_PAGER = -222.0, 38.0, -6.0, 274.0       # the head of a list: its choice, the medals (with 100 or more, only on Gespeicherte), the pager
# The tab "Täglich" (1.14, #45; payload/challenge_week.py), page 32h: the days of this week or of the last one, Monday to Sunday, and the sum of their
# times, with the item numbers of the tab "Level" (no pager). Day 0 (1601-01-01) was a Monday, so day % 7 is the weekday. The best times in a file of
# their own: the magic, the version of the draw, the Monday of the week in which the last week was shown first (challenge_week_open), then per
# day % WK_SLOTS the day and its time (float), a checksum over all of it (challenge_week_sum).
PAGE_WK = 0x32
WK_DAYS, WK_SLOTS = 7, 14
STR_WK_FILE = "data\\Phantom\\week1.dat"
WK_MAGIC = 0x314B4557                                   # "WEK1"
WK_HEAD, WK_BYTES = 12, 12 + 8 * WK_SLOTS + 4
WK_SHORT = 0x40000000                                   # in the day of a slot: the time is one of a short stretch (CH_SHORT_VERSION)
(TXT_LV_LIST_BEFORE, TXT_WK_THIS, TXT_WK_LAST, TXT_WK_ROW) = range(1383, 1387)      # the month before in its picker; the picker of the weeks; a row
TXT_WK_DAY0 = 1387                                      # 1387..1393: Monday to Sunday with the date
TXT_WK_DAYS, TXT_WK_TIME, TXT_WK_HIDDEN, TXT_WK_OVER = range(1395, 1399)      # the last row: "5 von 7", the time; "???"; "Weiter" of the last week


def challenge_level_number(n):
    """How the number of a level (1..48, of a month 1..24) is shown, "2.3" (mirrors lv_nums): (its group, the track in it), both from 1."""
    return (n - 1) // CHL_ROWS + 1, (n - 1) % CHL_ROWS + 1


LV_FILE_MAX = LV_LEVELS + 2 * LV_MONTHLY * LV_MONTH_FILES   # the entries that STR_LV_FILE can have
TXT_CHL_NAME, TXT_CHL_NAME_ALSO, TXT_CH_DAILY_NAME, TXT_CHL_NAME_DAILY = range(1355, 1359)      # a saved one: its name, the same behind a level's name; the day's, the same saved
(TXT_LV_LIST, TXT_LV_LIST_MONTH, TXT_LV_PAGER, TXT_LV_STATUS, TXT_LV_PAGER_LEVELS, TXT_LV_ROW, TXT_LV_PAGER_ONE, TXT_CHL_CELL,
 TXT_LV_LOCKED, TXT_LV_LOCKED_BUTTON, _, _, TXT_LV_WHY, TXT_LV_NAME, TXT_LV_NAME_MONTH) = range(1295, 1310)
# The challenge of two players (1.14, #45; payload/challenge_two.py, challenge_two_page.py) on one PC, one after the other, page 31h. A
# round: the stretch of a random level (one of the LV_ALL, whatever is locked) or of a typed seed, the same preset for both, TP_LIMIT seconds of driving for each. Its phases (km_tpphase): the starter picks the
# preset and drives, the other one drives, the result.
PAGE_TP = 0x31
TP_FIRST, TP_SECOND, TP_RESULT = range(3)
TP_LIMIT = 90.0
TP_P1, TP_P2, TP_TIE, TP_NOBODY = range(4)               # km_tpwin: who won the round
TP_MAX = 999                                            # the points stop there
# In settings.dat behind CH_MODE: the marker, the points of both players, who starts the next round (0, 1), the driver each one
# picked last (as CH_PICK, which stays the player's own).
TP_SAVE = CH_PICK + 8
TP_MAGIC = 0x314C5032                                   # "2PL1"
TP_POINTS, TP_START, TP_PICKS = TP_SAVE + 4, TP_SAVE + 12, TP_SAVE + 16
# ... and behind them the chance of a Mix (0..4) with a marker in the high word, for Zufall and for two players.
CH_MIX_SAVE = TP_PICKS + 8
CH_MIX_MAGIC = 0x584D                                   # "MX"
# ... and behind it the settings of the two players, one block of four bytes, apart from those of one player and from the state of a round, so that an
# online mode can send it as a whole and fix it for a match: "Auswahl" (0 all presets, 1 three offers), the chance of a Mix (0..CH_CHANCES - 1),
# "Fallen" (0, 1), the marker. tp_set_get reads it, tp_set is the only one that writes it (model.two_player_settings).
TP_SET = CH_MIX_SAVE + 4
TP_SET_MODE, TP_SET_CHANCE, TP_SET_TRAPS = 0, 8, 16     # the shift of each
TP_SET_MAGIC = 0x53
TP_SET_DEFAULT = TP_SET_MAGIC << 24 | CH_CHANCE_DEFAULT << TP_SET_CHANCE
assert TP_SET + 4 <= DAILY_ENTRY + 0xB4
STR_TP_FMT = "data\\Phantom\\two-%d.mhk2"               # the best run of this round of player 1, 2
# The open round in a file of its own, one dword per field: what runs, then the points and the starter from before it, then the round.
STR_TPR_FILE = "data\\Phantom\\two-round.dat"
TPR_FIELDS = ("magic", "version", "state", "points1", "points2", "start", "phase", "seed", "preset", "time1", "time2", "char1", "char2")
TPR_MAGIC = 0x31525054                                  # "TPR1"
TPR_WAITS, TPR_TURN, TPR_NONE = range(3)                # the second player has not begun; a turn runs, or is over but not booked; no round
OPEN_EXISTING, OPEN_ALWAYS = 3, 4
FTOL = 0x0056055C                                       # st0 -> eax, cut (what TIME_TEXT cuts the hundredths with)
# Its items: 0..3 the points, what comes next, two lines (the times of both); CHL_ITEM_* as on the other pages; the button "Regeln"; then the three
# offers, or the preset and two empty labels.
TP_ITEM_RULES = CHL_ITEM_DRIVER + 1
TP_ITEM_OFFER0 = TP_ITEM_RULES + 1
# The page "Regeln" (payload/challenge_rules_page.py), 33h: "Auswahl", "Mix-Chance", "Fallen" (in the order of CH_ROW_MODE..), the reset, two lines, "Zurück".
PAGE_TR = 0x33
TR_ITEM_MODE, TR_ITEM_CHANCE, TR_ITEM_TRAPS, TR_ITEM_RESET, _, _, TR_ITEM_BACK = range(7)
TR_Y_ROWS, TR_Y_RESET = (190, 226, 262), 322
TR_Y_INFO, TR_Y_FIXED = 396, 424
# The middle button: "Neue Strecke" a little beside CH_X_BOTTOM, so that it stays clear of "Seed eingeben", and "Aufgeben"
TP_X_NEW, TP_X_GIVEUP = 28.0, CH_X_BOTTOM[1]
# The same places in every phase: the points, who is next or has won, the times; the button "Regeln" and the line about the rules below it, as
# "Erweitert" and its lines on the championship page
TP_Y_POINTS, TP_Y_STATUS, TP_Y_TIMES, TP_Y_RULES = 298, 340, (372, 400), 474
TP_Y_BUTTON = TP_Y_RULES - (CHAMP_Y_ERW_LINE - CHAMP_Y_ERW)
# The clock: from the first green light of a turn on every frame counts (race_tick, in the race update behind its pause branch: no pause, no
# loading), over the finish, the result pages and a restart. A countdown (or the camera before it) that still runs when the time is up
# ends the turn as "Fertig" does (the race state's way out). A try of the second
# player that beats the first one's time ends the round (km_tpwon): behind that wait comes the way out in place of the result pages.
RACE_TICK_HOOK, RACE_TICK_ORIG, RACE_TICK_BACK = 0x00406ADA, "39 AF 18 01 00 00", 0x00406AE0
RACE_LEAVE = 0x00406A5D                                 # phase 3, the fade, the main menu; esi = 1.0
PAGE_OVERLAY, PAGE_RLIST = 0x0E, 0x0F                   # the result overlay, the result list
RACE_PHASE, RACE_FINISH_WAIT, RACE_COUNTDOWN, RACE_MENU = 0x118, 0x138, 0x13C, 0x144
# The button behind the finish line in every challenge (race_state.py), in the middle at the bottom, during the wait of 4 s there (+138h) without
# its first half second: "Rennen wiederholen", as on the pause page (RACE_REPEAT); when two players have no other try it is grey, with "Fertig" beside it.
RACE_REPEAT = 0x00406A39
RACE_FINISH_TIME, RACE_PRESS_GUARD, RACE_BTN_Y = 4.0, 0.5, 536.0
# One player in a list (ch_after): "Nächstes Level" beside it, grey when it is not open. The middles of the two, from the middle of the picture, and
# their y: below the map of the track (units of 800 x 600, times the HUD's y scale)
RACE_PAIR_X, RACE_PAIR_Y = (-150.0, 175.0), 560.0
# The hand-over of a kart to the computer at the finish line, and the keys of the views (fn REAR_POLL, the game asks them in phase 2 only)
FINISH_AI_HOOK, FINISH_AI_ORIG = 0x00406CA6, "85 C0 0F 85 A0 00 00 00"
FINISH_AI_NEW, FINISH_AI_HAVE, FINISH_AI_NOT = 0x00406CAE, 0x00406CD7, 0x00406D4E      # no planner yet, one to use (eax), nothing to do
HUMAN_VT = 0x00598D50                                   # the controller of a player
CAR_CONTROLLER, CAR_STATE, CAR_LOOKS_BACK = 0x1F4, 0x2D0, 0x31D
REAR_POLL = 0x004032B0
REAR_CAM_HOOK, REAR_CAM_ORIG, REAR_CAM_BACK, REAR_CAM_SKIP = 0x0040338B, "8B 06 8B 4F 28", 0x00403390, 0x004033CF
REAR_PLAYER_HOOK, REAR_PLAYER_ORIG, REAR_PLAYER_BACK, REAR_PLAYER_SKIP = 0x0040330F, "55 8D 44 24 24", 0x00403314, 0x00403539
TP_HUD_Y = 16.0                                         # the time left in the middle at the top (times the HUD's y scale)
(TXT_TP_POINTS, TXT_TP_STARTS, TXT_TP_NEXT, TXT_TP_WINS, TXT_TP_TIE, TXT_TP_NOBODY, TXT_TP_TIME, TXT_TP_TIME_NONE,
 TXT_TP_RULES, TXT_RACE_DONE, TXT_TP_NEW, TXT_TP_GIVEUP, _, TXT_TP_RESET, TXT_TP_CONF_TITLE, TXT_TP_CONF_INFO, TXT_TP_END,
 TXT_TP_HUD_LEFT, TXT_TP_HUD_LAST, _, _, TXT_TP_R_LEFT, TXT_TP_R_OVER, TXT_TP_R_LACK, TXT_TP_P_HEAD,
 _) = range(1320, 1346)                                  # (1340: TXT_CH_R_TIME, 1345: TXT_RACE_PAIR)
TXT_TP_TIME_WIN = 1570                                  # TXT_TP_TIME with the time in green: the one that has won the round
TXT_TP_NAME, TXT_TP_LEVEL = 1374, 1375                  # what a round is called that is no level; the level's name on the page
TXT_TRAP_ROW, TXT_TRAP_LABEL = 1376, 1378               # "Fallen": the row off, on; the label off, on
# The page "Regeln": its button and title, the reset that is off, why nothing can be changed, "Auswahl" and "Mix-Chance" as labels; the line on the page of
# two players: all presets with "Fallen" off, on, three offers with them off, on; how many traps a new best time leaves: one, more.
TXT_TR_BUTTON, TXT_TR_TITLE, TXT_TR_RESET_OFF, TXT_TR_FIXED, TXT_TR_MODE, TXT_TR_CHANCE, TXT_TP_SUM = range(1418, 1425)
TXT_TRAPS_SET = 1428
TXT_TP_R_NEW_TRAPS = 1432                               # a new best time with the traps it leaves
TXT_TP_R_TIE = 1437                                     # the same time as the first player, while there is another try; 1438: when the time is up
TRAPS_SET_Y = CH_START_Y0 = 84.0                        # behind the finish line, below the time left (units of 800 x 600, times the HUD's y scale)
# At the start of a challenge its name and its preset (race_hud), once: not after a restart (km_chintro). Through the whole countdown
# (4 s; RACE_PHASE 1), between the line at the top and its numbers (y 150..290), gone with the GO. The game shows no such texts before the countdown.
TXT_CH_RANDOM_NAME, TXT_CH_START = 1380, (1381, 1382)
CH_START_Y, CH_START_SIZE = (CH_START_Y0, 118.0), 0x40
# The themes (user, 2026-12-31), so that a new pack is seen at once: each pack of 8 levels and each month has a symbol and a dark colour, white text can
# be read on all of them. No words. They show at the race start, a band behind both texts with the symbol at each end (theme_band), and on the tab "Level",
# a band behind the choice of the list with the symbol beside it (theme_head). The middle month of a season has the pure colour, the outer ones one towards the season beside them.
THEMES = ((28, 110, 52), (30, 84, 172), (150, 56, 34), (180, 112, 0), (108, 50, 164), (132, 16, 50),                     # flag, flask, barbell, lightning, rocket, tornado
          (36, 122, 180), (22, 120, 136), (28, 118, 92), (56, 126, 44), (98, 126, 26), (136, 126, 18),                   # snowflake, snowman, sprout, flower, butterfly, cherry
          (182, 138, 0), (190, 106, 8), (188, 78, 20), (146, 62, 28), (100, 80, 66), (74, 68, 172))                      # sun, ice cream, apple, leaf, rain cloud, fir tree
THEME_MONTH0 = LV_LEVELS // 8                                           # January's; then the others
# Their picture (pack_symbols.py; written by sandbox/tools/pack_symbols.py): the symbols and the band in cells of 64 x 64, eight in a row, and in cells of
# 32 x 32 from THEME_SMALL_Y on. The game's image reader makes it for the name THEME_PICTURE (theme_image), so the game keeps it as a texture like any other.
THEME_CELLS, THEME_W, THEME_H, THEME_SMALL_Y = 19, 512, 256, 192
THEME_BAND = 18
THEME_PICTURE = "mhkpacks"
# In units of 800 x 600. The band behind both texts of CH_START_Y: y and height, how far it goes beyond half the wider text (at least THEME_HALF_MIN, so that
# the levels have the same) to each side, its ends fade; its symbols: y, size, the inner edge from the end of the text.
THEME_BAND_Y, THEME_BAND_H, THEME_BAND_PAD, THEME_BAND_ALPHA = 79.0, 74.0, 140.0, 0.85
THEME_HALF_MIN, THEME_SYMBOL_Y, THEME_SYMBOL, THEME_SYMBOL_GAP = 125.0, 89.0, 54.0, 14.0
# The band behind the choice of the list on the tab "Level" with the symbol beside it, on its right with THEME_HEAD_RIGHT, else on its left (theme_head): y and height, how far it goes beyond both to
# each side and how much of that fades (as wide in any language, so the symbol has the full colour behind it); the symbol: y, size, the gap to the arrow.
THEME_HEAD_Y, THEME_HEAD_H, THEME_HEAD_PAD, THEME_HEAD_FADE = CH_Y_HEAD + 1.0, 21.5, 30.0, 22.0
THEME_HEAD_SYMBOL_Y, THEME_HEAD_SYMBOL, THEME_HEAD_GAP = CH_Y_HEAD + 2.0, 19.0, 4.0
THEME_HEAD_RIGHT = False
CH_START_FADE = 2.0                                                     # seconds from the GO until it and both texts are gone, as the game fades the GO
TXT_TP_HUD_BEAT = 1312                                  # 1312, 1313: the time to beat of player 1, 2
TXT_RACE_AGAIN = 1317                                   # "Rennen wiederholen" behind the finish line (TXT_RACE_DONE: "Fertig")
TXT_RACE_OFF = (1305, 1306)                              # "Rennen wiederholen" and "Nächstes Level" there, grey: the time is up, or none is open
TXT_RACE_PAIR = ((TXT_RACE_AGAIN, 1345), (1316, 1315))  # ... and "Nächstes Level": each one selected (orange, » «) and not (white)
# The challenges open step by step (payload/challenge_unlock.py): the grey tabs behind Level, why "Herausforderungen" is grey, per stage 1..5 what
# opens it, that it is new, the line on the result pages
TXT_CHU_TAB0 = 1178
TXT_CHU_OFF = TXT_CHU_TAB0 + CH_TABS - 1
TXT_CHU_WHY0 = TXT_CHU_OFF + 1
TXT_CHU_NEW0 = TXT_CHU_WHY0 + 5
TXT_CHU_WON0 = TXT_CHU_NEW0 + 5
assert TXT_CHU_WON0 + 5 <= 1197                  # (TXT_SHOT_HINT)
