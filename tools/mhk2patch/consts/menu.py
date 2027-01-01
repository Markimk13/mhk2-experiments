"""Text ids, the rows of the engine class menu, the options menu and the update check."""
from .game import *
from .traps import *

# --- text ids ----------------------------------------------------------------
TXT_200CC = 0x14F          # 335: was the engine menu's "Zurück"; class names are looked up as 332 + class
TXT_250CC = 0x150          # 336: was the engine menu's hint
TXT_TUNING = 0x151         # 337: name of the tuning class (332 + 5)
TXT_HINT = 0x156           # 342: the hint's new place
TXT_TUNE_TITLE = 0xF0      # 240: title of the tuning page (233..269 are unused in text.csv)
TXT_TUNE_ROW0 = 0xF1       # 241..247: the seven kart rows (rows 1..7: 240 + row), as wsprintf formats
TXT_TUNE_ROW8 = 0xE9       # 233: "Schwerkraft" (row 8)
TXT_OPP_ROW, TXT_OPP_INFO = 345, 346   # the page "Gegner" (row 9)
TXT_CHAMP_OPP_VALUES = 319  # the small line under the championship page's button
TXT_OPP_ROW_STD = 355       # row 9 at its lowest step: "Tempo: Standard"
TXT_PAUSE_LINES = 317         # the same lines on the pause page, below the top speed
# ... both smaller, when a line has more characters than fit into the page's width (erw_wide; "Größe", "Treffer", "Dauer" of "Items")
TXT_CHAMP_OPP_SMALL, TXT_PAUSE_LINES_SMALL = 237, 248
CHAMP_LINE_CHARS, PAUSE_LINE_CHARS = 74, 62
TXT_NEW_ROW, TXT_NEW_INFO = 356, 357   # the second row of "Gegner" (row 10); 350..354 and 358.. are the game's
TXT_KARTS_ROW, TXT_KARTS_INFO = 789, 790   # the third row of "Gegner" (row 11, issue #16)
TXT_STARTPOS_ROW = 834                   # the fourth row of "Gegner" (row 12): 834 + its value (0, 1)
TXT_STARTPOS_INFO = TXT_STARTPOS_ROW + 2
# per character (issue #41): the fifth row of "Gegner" (row 13, 837 + its value), the rows of the
# page "Fahrer" ("<character>: <value>"; "Verbessert" 842 + its value), the button, title, headings
TXT_PERCHAR_ROW = 837
# "Abkürzungen" (ROW_ROUTES): the row (+ its value), its explanation, its part of the line under "Erweitert"
TXT_ROUTES_ROW, TXT_ROUTES_INFO, TXT_ERW_V_ROUTES = 1453, 1455, 1456
# ... the same of "Größe" (ROW_SIZE_ALL)
TXT_SIZE_ALL_ROW, TXT_SIZE_ALL_INFO, TXT_ERW_V_SIZE = 1457, 1458, 1459
# "Größe", "Treffer", "Dauer" of "Items" (ITEMS_ALL_ROWS): their explanations (the rows: TXT_ITEMD_FMT0 + column, the parts of
# the line under "Erweitert": TXT_ITEMS_ALL_V)
TXT_ITEMS_ALL_INFO0 = 234
TXT_PERCHAR_INFO = 839
TXT_CHAR_TEMPO, TXT_CHAR_TEMPO_STD = 840, 841
TXT_CHAR_SMART = 842
TXT_CHAR_TEMPO_INFO, TXT_CHAR_SMART_INFO = 844, 845
TXT_CHARS_TITLE = 847
TXT_CHARS_HEAD = 848            # 848, 849: the headings "Tempo", "Verbessert"
# The page "Erweitert" (PAGE_ERW): the button on the championship page, the title, the lines under the
# button ("Tuning: %s", "Gegner: %s", "Items: %s"), the line of "Tuning", the two buttons, their questions
# (1008, 1009) and what gets lost, the button "Tuning"
TXT_ERW_BUTTON, TXT_ERW_TITLE, TXT_ERW_PART0, TXT_ERW_ROW_PLAIN = 1000, 1001, 1002, 1005
TXT_ERW_RANDOM, TXT_ERW_STD, TXT_ERW_CONF0, TXT_ERW_CONF_INFO = 1006, 1007, 1008, 1010
# The walkthrough: per page (1..TOUR_PAGES) its title and text, per step reached the next goal (the line on
# the championship page; behind them the tuning class's two and the one of TOUR_VARS), the sentences of TOUR_PRESETS
TXT_TOUR_TITLE0 = 1012
TXT_TOUR_TEXT0 = TXT_TOUR_TITLE0 + TOUR_PAGES
TXT_TOUR_GOAL0 = TXT_TOUR_TEXT0 + TOUR_PAGES
TXT_TOUR_GOAL_TUNE = TXT_TOUR_GOAL0 + TOUR_STEPS
TXT_TOUR_GOAL_VARS = TXT_TOUR_GOAL_TUNE + 2
TXT_TOUR_PICK0 = TXT_TOUR_GOAL_VARS + 1
# The changed values in the lines under "Erweitert": "Tempo 120 %", "verbessert 3", "Karts 20", the start at the back, "Spezial 50 %", "Neue Box 1 s"
(TXT_ERW_V_TEMPO, TXT_ERW_V_NEW, TXT_ERW_V_KARTS, TXT_ERW_V_START, TXT_ERW_V_SPECIAL,
 TXT_ERW_V_BOX) = range(TXT_TOUR_PICK0 + len(TOUR_PRESETS), TXT_TOUR_PICK0 + len(TOUR_PRESETS) + 6)
# The page "Erweitert": what the built-in presets of "Fahrer" and "Items" do (their lists' texts without line
# breaks), the small label
TXT_ERW_D_FIGL0 = TXT_ERW_V_BOX + 1
TXT_ERW_D_ITML0 = TXT_ERW_D_FIGL0 + len(CHAR_PRESETS)
TXT_ERW_ROW_LABEL = TXT_ERW_D_ITML0 + len(ITEM_PRESETS)
# The list of changed values there (chg_*, model.chg_list): "+ 5 weitere", the names "Alle" and "Dein Kart", "Riesen
# (geändert)", who takes part ("Nur ...", "Ohne ...", "Fallen", "Alle Fahrer", "Alle Items"), then the values: the
# eight of the tuning class and "Runterfall-Zeit", of "Fahrer", per column of the items' grid, the special cases,
# a variant ("70 % Größe 50 %")
(TXT_CHG_MORE, TXT_CHG_ALL, TXT_CHG_DU, TXT_CHG_CHANGED, TXT_CHG_ONLY, TXT_CHG_WITHOUT, TXT_CHG_TRAPS,
 TXT_CHG_EVERY0) = range(TXT_ERW_ROW_LABEL + 1, TXT_ERW_ROW_LABEL + 9)
TXT_CHG_TUNE0 = TXT_CHG_EVERY0 + 2
TXT_CHG_CHAR0 = TXT_CHG_TUNE0 + PRESET_VALUES                # "Tempo", "verbessert", "Größe", "Stärke"
TXT_CHG_ITEM0 = TXT_CHG_CHAR0 + 4
TXT_CHG_NUM = TXT_CHG_ITEM0 + len(ITEM_COLS)                 # ... behind the columns "Anzahl" (CHG_NUM)
(TXT_CHG_TEMPO_STD, TXT_CHG_SMART_NO, TXT_CHG_STR_SIZE, TXT_CHG_SHARE_EQUAL, TXT_CHG_SHARE_PLACE, TXT_CHG_DUR_PCT,
 TXT_CHG_LIFE_NEVER, TXT_CHG_VARIANT) = range(TXT_CHG_NUM + 1, TXT_CHG_NUM + 9)
TXT_CHG_LAST = TXT_CHG_VARIANT
TXT_ITEMS_ALL_V = (TXT_CHG_ITEM0 + ITEM_COL_SIZE, TXT_CHG_ITEM0 + ITEM_COL_HIT, TXT_CHG_DUR_PCT)
TXT_TAB0, TXT_TAB_ON0 = 1224, 1228       # the tabs "Tuning", "Gegner", "Items", "Strecke"; the active one
# The table behind a list (km_chgm, chg_emit): per subject (the seven characters and "Dein Kart", or the eight items; the
# last one "Alle") and property a score and the value, two words. Properties: the tuning values, the columns of
# "Fahrer" without "An", or those of the items' grid, "Anzahl" (CHG_NUM) and from CHG_VAR0 on the variants (value: CHG_VAR_VAL x item + variant).
# The score: how far the value is from its base, as a ratio in % (50 % of it counts as 200 %).
CHG_TUNE, CHG_CHARS, CHG_ITEMS = 0, 1, 2
CHG_SUBJECTS, CHG_NUM, CHG_VAR0, CHG_VAR_VAL = 9, len(ITEM_COLS), len(ITEM_COLS) + 1, 8
CHG_PROPS = CHG_VAR0 + VAR_MAX
assert ITEMS_N == CHARS + 1 == CHG_SUBJECTS - 1 and PRESET_VALUES + 1 <= CHG_PROPS and VAR_MAX < CHG_VAR_VAL
CHG_FAR, CHG_NEVER, CHG_SMART, CHG_FIRST = 100 * ITEM_STRONG, 300, 150, 0x7FFF     # the most, "Nie", "verbessert", the gearing
CHG_EQUAL, CHG_PLACE = -1, -2   # the shares: "gleich oft", "nach Platz"
CHAMP_LINE_BUF = 0x1E0          # the buffers of those lines (champ_line; erw_text writes into the first)
TAB_TEXT_BUF = 0x380            # a tab's text (erw_row_*)
OPP_TEXT_BUF = 0x7C             # the buffer of one of them (erw_opp, erw_items, resets_text)
TXT_KARTS_NUM, TXT_KARTS_RANDOM = 853, 854   # the karts of "Gegner" as a string (kart_text): "%d", "Zufall"
TXT_CHARS_HEAD_ON = 855        # "Fahrer": the heading "An" (its rows show "Ja" / "Nein" as TXT_CHAR_SMART)
TXT_CHAR_ON_INFO = 856
# (857..864: the presets of the row "Pro Fahrer" and their lines of "Gegner", 1.14-pre24..pre40; free
# but 857: "Tempo" of a character while "Gleich schnell" is chosen, "<character>: Auto", and 858..863)
TXT_CHAR_TEMPO_AUTO = 857
# The highscore browser's titles of the championship lists of own "Gegner" settings (#41 point 3):
# class c (0..5) of CH_CUSTOM0 + c, "250 cc: eigene Gegner"
TXT_CH_CUSTOM0 = 865
assert TXT_CH_CUSTOM0 == 865
# "Größe" of "Fahrer" (#41 point 4): the heading, the value ("<character>: 120", a plain number:
# the column has no room for " %"), the explanations of the seven rows and of "Du", the name "Du"
TXT_CHARS_HEAD_SIZE = TXT_CH_CUSTOM0 + 6
TXT_CHAR_SIZE, TXT_CHAR_SIZE_INFO, TXT_SIZE_DU_INFO, TXT_SIZE_DU_NAME = range(TXT_CHARS_HEAD_SIZE + 1, TXT_CHARS_HEAD_SIZE + 5)
assert TXT_CHARS_HEAD_SIZE == 871
# "Stärke" (1.14): the heading, the value "wie Größe" (a set one: TXT_CHAR_SIZE), the explanations; the names
# of the page, plain and selected (scale 0.8)
(TXT_CHARS_HEAD_STR, TXT_CHAR_STR_SAME, TXT_CHAR_STR_INFO, TXT_STR_DU_INFO, TXT_CHARS_NAME) = range(858, 863)
assert TXT_CHARS_NAME + 1 < TXT_CH_CUSTOM0
TXT_CHARS_HEADS = (TXT_CHARS_HEAD_ON, TXT_CHARS_HEAD, TXT_CHARS_HEAD + 1, TXT_CHARS_HEAD_SIZE,
                   TXT_CHARS_HEAD_STR)   # the headings of CHARS_COLS
assert len(TXT_CHARS_HEADS) == len(CHARS_COLS)
# The list of "Fahrer" (2026-12-13): the names of its entries ("Geändert", CHAR_PRESETS; an own slot
# has its own name, figl_name), their descriptions (the one behind the last: an own slot's, with its name),
# the four headings and
# the button of "Gegner" ("Fahrer: Profis")
TXT_FIGL_NAME0 = 880
TXT_FIGL_INFO0 = TXT_FIGL_NAME0 + FIGL_N
TXT_FIGL_HEAD0 = TXT_FIGL_INFO0 + FIGL_N + 1
TXT_CHARS_BUTTON_PRESET = TXT_FIGL_HEAD0 + len(FIGL_COLUMNS)
assert TXT_CHARS_BUTTON_PRESET < 950
# The page "Items" (#43): the two rows (the time as "%d s" or "%d.%d s" first, items_secs), their
# explanations.
TXT_ITEMS_SECS = 923            # 923 whole seconds, 924 with a tenth
TXT_ITEM_RESPAWN_ROW, TXT_ITEM_SPECIAL_ROW = 925, 926
TXT_ITEM_RESPAWN_INFO, TXT_ITEM_SPECIAL_INFO = 927, 928
assert TXT_CHARS_BUTTON_PRESET < TXT_ITEMS_SECS
# #43 point 3: the row "Pro Item" (Aus, An) and its explanation, the button of "Items"
# ("Items: Standard"), the list's title, per column of the grid (point 4's "Liegezeit"
# included) the value format, the heading and the explanation, the share "Platz" (all shares 0:
# the game's draw by place), the items' names, the championship page's line with "Pro Item" on
# ("Standard, Neue Box: 3 s"). Behind all other ids (they were 969..991 up to seven presets): the
# list's entry names and their descriptions (as those of "Fahrer"; room for ITML_ROOM each) and its headings.
TXT_PERITEM_ROW = 930           # 930 Aus, 931 An
TXT_PERITEM_INFO, TXT_ITML_TITLE = 932, 935
ITEMD_COLS_ALL = len(ITEM_COLS)
TXT_ITEMD_FMT0 = 936
TXT_ITEMD_PLACE = TXT_ITEMD_FMT0 + ITEMD_COLS_ALL
TXT_ITEMD_HEAD0 = TXT_ITEMD_PLACE + 1
# (since the grid's follow-up it has three headings: "Anteil", "Spezial", "Stärken"; the block's rest:
# the button "Stärken" as in the game / changed, "verschieden", the line's "alle Stärken wie im
# Spiel"; one free)
TXT_ITEMD_STR_STD, TXT_ITEMD_STR_CHANGED, TXT_ITEMD_MIXED, TXT_ITEMD_LINE_NONE = \
    range(TXT_ITEMD_HEAD0 + ITEMD_HEADS, TXT_ITEMD_HEAD0 + ITEMD_HEADS + 4)
assert TXT_ITEMD_LINE_NONE < TXT_ITEMD_HEAD0 + ITEMD_COLS_ALL
TXT_ITEMD_INFO0 = TXT_ITEMD_HEAD0 + ITEMD_COLS_ALL
TXT_ITEM_NAME0 = TXT_ITEMD_INFO0 + ITEMD_COLS_ALL
ITML_ROOM = 28
TXT_ITML_NAME0 = 1460           # ... 1519 (there is no room for more presets behind TXT_CHG_LAST)
TXT_ITML_INFO0 = TXT_ITML_NAME0 + ITML_ROOM
TXT_ITML_HEAD0 = TXT_ITML_INFO0 + ITML_ROOM
# The variants of the items (1.14): the grid's button ("70 / 30 %"), its heading and the line under the grid; the
# page: the title, the names of the rows, the buttons, the value formats, the explanations of the buttons, the headings of
# the columns (the icon, the share, the number, the strengths), the explanations of the share and the number (those of the strengths are the grid's),
# per look the explanation that names it; the entry of the list of changed values ("Fakebox: 3 Varianten")
VARS_HEADS_TXT = VARS_COL_STR + len(ITEM_STR_COLS)
TXT_VARS = TXT_CHG_LAST + 5
(TXT_VARS_BTN_FMT, TXT_VARS_HEAD, TXT_VARS_LINE, TXT_VARS_TITLE, TXT_VARS_NORMAL, TXT_VARS_SPECIAL,
 TXT_VARS_N, TXT_VARS_DEL, TXT_VARS_NEW, TXT_VARS_PCT, TXT_VARS_STR, TXT_VARS_SECS, TXT_VARS_NEVER, TXT_CHG_VARS,
 TXT_VARS_INFO_DEL, TXT_VARS_INFO_NEW, TXT_VARS_SHARE, TXT_VARS_LOOK, TXT_VARS_INFO_SHARE, TXT_VARS_NUM,
 TXT_VARS_INFO_NUM) = range(TXT_VARS, TXT_VARS + 21)
TXT_VARS_COL0 = TXT_VARS + 21
TXT_VARS_LOOK0 = TXT_VARS_COL0 + VARS_HEADS_TXT
TXT_VARS_END = TXT_VARS_LOOK0 + len(VAR_LOOKS)
# ... a variant's name in its row, a wide one (VARS_NAME_WIDE); its explanation; the title and the prompt of the name page
TXT_VNAME, TXT_VNAME_SMALL, TXT_VNAME_INFO, TXT_VNAME_TITLE, TXT_VNAME_PROMPT = range(1251, 1256)
TXT_ITEMD_NEVER = TXT_ITEM_NAME0 + ITEMS_N     # #43 point 4: "Liegezeit: Nie" (the cell's value 0)
# The grid's follow-up: the items' names are plain (TXT_ITEM_NAME0..), the grid shows them through
# TXT_ITEMD_NAME_FMT; "Alle Items"; the details page's title "Stärken: %s"; the line of a button
# "Stärken" ("<item>: <its strengths>", then "Enter oder Klick: ...").
TXT_ITEM_NAME_ALL, TXT_ITEMD_NAME_FMT, TXT_ITEMX_TITLE, TXT_ITEMD_LINE = range(TXT_ITEMD_NEVER + 1, TXT_ITEMD_NEVER + 5)
assert ITML_N + 1 <= ITML_ROOM and TXT_ITEMD_LINE < 998
# "Dauer" in seconds: the format of an item's row ("Dauer: %s", the time as a string; TXT_ITEMD_FMT0 +
# column is the one in % of "Alle Items"). And an explanation per item of "Dauer" and "Treffer", with
# the game's time (TXT_ITEMD_INFO0 + column: "Alle Items"), in the order of the cells.
TXT_ITEMD_SECS = {ITEM_COL_DUR: 998}
TXT_ITEMD_TIME_INFO = {cell: 736 + k for k, cell in enumerate(c for c in ITEM_CELLS if c[0] in (ITEM_COL_DUR, ITEM_COL_HIT))}
# ... and the one of "Reichweite" of the Lenkrakete, which is its size too
TXT_ROCKET_REACH_INFO = 1270
TXT_ITEMD_CELL_INFO = {**TXT_ITEMD_TIME_INFO, (ITEM_COL_REACH, 0): TXT_ROCKET_REACH_INFO}
assert max(TXT_ITEMD_TIME_INFO.values()) < TXT_PICK
# The resets (RESET_ROWS, 1.14): "Standard" and "sofort" (reset_text), then per row its text, its explanation and its
# part of the line under "Erweitert"
TXT_RESET_STD, TXT_RESET_NOW = 1210, 1211
assert TXT_VARS_END <= TXT_RESET_STD
TXT_RESET_ROW0, TXT_RESET_INFO0, TXT_ERW_V_RESET0 = 1212, 1215, 1218
TXT_RESET_TAB, TXT_ERW_PART_RESET = 1232, 1233       # the explanation on the tab "Strecke"; the line of its changed rows under "Erweitert"
# The laps (ROW_LAPS): the row, its explanation, its part of that line; "Runde %d/N" of the HUD for the other numbers of laps
# (TXT_HUD_LAPS + N; three: the game's text 100); a lap in the result overlay ("Runde 4: 00:41:20", for the game's texts 361..363)
TXT_LAPS_ROW, TXT_LAPS_INFO, TXT_ERW_V_LAPS, TXT_HUD_LAPS = 1256, 1257, 1258, 1258
TXT_LAPS_LINE = TXT_HUD_LAPS + LAPS_MAX + 1
TXT_LAPS_ALL = 364                  # the game's "Gesamt: %s"
TXT_LAPS_LINE_SMALL, TXT_LAPS_ALL_SMALL = TXT_LAPS_LINE + 1, TXT_LAPS_LINE + 2      # both smaller: four and five laps
# "Schwerkraft" of "Strecke" (ROW_TRACK_GRAV): the row ("Standard", a value), its explanation, its part of the line under "Erweitert"
TXT_GRAV_ROW_STD, TXT_GRAV_ROW, TXT_GRAV_INFO, TXT_ERW_V_GRAV = range(1200, 1204)
LAPS_Y0, LAPS_Y_STEP = 190, 40      # the lap lines of the result overlay (the game's); four laps 32, five 28 apart (laps_lines)
LAP_STORE_SITE = 0x00430702         # car update, a lap done: "fstp [esi+edi*4+22Ch]"
# A box area looks whether a kart is inside (0x45A3F0, edi = the box): "fcomp [esp+28h]; fnstsw ax" of half the height against the kart's
# height over the box's middle. The start box (its message begins with "star", no other box's does) has no top (start_box in payload/laps.py)
START_BOX_SITE, START_BOX_ORIG = 0x0045A58D, "D8 5C 24 28 DF E0"
BOX_MESSAGE, START_MESSAGE = 0x64, 0x72617473
LAPS_TWO_HOOK, LAPS_TWO_BACK = 0x00422BE5, 0x00422BEF        # result overlay of two players, a column behind its heading
LAPS_TWO_ORIG = "8B 4C 24 18 53 52 C6 41 50 01"
LAPS_TWO_WINNER = 0x004231EC        # ... behind its total: the winner's line
TXT_ROW_NAME_SMALL = 1234           # a preset's name in its row on a tab when it is too wide for large letters (NAME_WIDE): smaller, in the row's middle
TXT_OPP_TAB, TXT_ITEMS_TAB = 1235, 1236                # what the tabs "Gegner" and "Items" set (while "Pro Fahrer" / "Pro Item" is off)
TXT_ERW_ROW_HINT = 1223             # as TXT_ERW_ROW_LABEL, with "Enter: Bearbeiten" above it (on the row of a preset),
TXT_ERW_ROW_GAP = 1237              # ... or an empty line there (the cursor elsewhere: the text does not jump)
TXT_TAB_KEYS = 1238                 # "Q / E" in front of the tabs
# The last line under "Erweitert": nothing changed; only what the highscore lists do not count
TXT_ERW_NONE, TXT_ERW_NO_COUNT = 1240, 1241            # (1242: a third line, in 1.14-pre191 to pre203)
# What R and Entf do at the cursor's place, under the title of the pages with values and of the lists of presets (hot_what, hot_show):
# the text TXT_HOT0 + one of HOT_BACK (what Entf brings back) + HOT_R if R does something; 0: neither, no text
TXT_HOT0 = 1243
HOT_R = 1
HOT_BACK = {"": 0, "std": 2, "preset": 4, "saved": 6}     # nothing; the game's value; the built-in preset's; the own preset's as saved
HOT_GAME, HOT_PRESET, HOT_SAVED = HOT_BACK["std"], HOT_BACK["preset"], HOT_BACK["saved"]
TXT_HOT_COL0 = 1204                 # ... where C works too: R with "std", "preset", "saved" and C
HOT_X, HOT_Y = 35.0, 68             # ... its left edge (that of the title) and its y
TXT_INFO = (293, 294, 295, 296, 297, 298, 299, 289, TXT_OPP_INFO, TXT_NEW_INFO, TXT_KARTS_INFO,
            TXT_STARTPOS_INFO, TXT_PERCHAR_INFO) + (TXT_CHAR_TEMPO_INFO,) * CHARS + (TXT_CHAR_SMART_INFO,) * CHARS \
    + (TXT_CHAR_ON_INFO,) * CHARS + (TXT_CHAR_SIZE_INFO,) * CHARS + (TXT_SIZE_DU_INFO,) \
    + (TXT_ITEM_RESPAWN_INFO, TXT_ITEM_SPECIAL_INFO, TXT_PERITEM_INFO) + tuple(TXT_ITEMD_CELL_INFO.get(cell, TXT_ITEMD_INFO0 + cell[0])
                                                                                       for cell in ITEM_CELLS) \
    + tuple(TXT_ITEMD_INFO0 + c for c in ITEM_STR_COLS) + (TXT_LAPS_INFO, TXT_GRAV_INFO) + tuple(TXT_RESET_INFO0 + k for k in range(len(RESET_ROWS))) + (TXT_ROUTES_INFO, TXT_SIZE_ALL_INFO) \
    + tuple(TXT_ITEMS_ALL_INFO0 + k for k in range(len(ITEMS_ALL_ROWS))) \
    + (TXT_CHAR_STR_INFO,) * CHARS + (TXT_STR_DU_INFO,)
assert len(TXT_INFO) == ROW_ROWS     # explanation of rows 1.. (the cells, the rows of "Alle Items", the resets)
TXT_TUNING_HIDDEN = 348    # empty: the class menu's tuning row before the class is unlocked
TXT_TUNING_UNLOCKED = 589  # "tuning class unlocked" (584 + 4 would be 588, taken by 250 cc)
MAIN_Y_VERSION = 552       # the version line under the main menu's buttons (the last one, "Beenden", is at 470) and the update button
# 266, 267, 272..275, 343, 347, 349: free since 1.14
TXT_TUNE_PRESET = 0xF9     # 249: the "Vorlage" row, a wsprintf format for the name
TXT_TUNE_PRESET0 = 0xFA    # 250..265: names of the first 16 presets
TXT_TUNE_PRESET16 = 766    # 766..769: names of presets 16.. (226..228 up to 1.13-pre33; 266.. is taken)
TXT_TUNE_OWN = 278         # "Ungespeichert"
TXT_PICK_SMALL = 505        # 505, 506: TXT_PICK, TXT_PICK_ON for a name wider than its column
TXT_EDIT_CHANGED_SMALL = 507   # ... in the title of an edit page, with "(geändert)" behind it
TXT_EDIT_TITLE_SMALL = 508     # ... without it
TXT_ITEMD_LINE2 = 509          # TXT_ITEMD_LINE with more than three strengths: two lines, so without its last one
TXT_OWN_DEFAULT = 279      # default name of a slot, "Eigene %d"
# (The game takes every text with an id from 400 to 499 as a track name, so 4xx is out.)
TXT_OWN_SLOT = 268         # "Platz %d: %s"
TXT_OWN_VALUES = 269       # the values of an own slot, one %s (values_text_id; OWN_VALUES_BUF)
OWN_VALUES_BUF = 0x180     # buffer for that text
PAUSE_FRAME = 0x480        # the pause page's stack frame; its lines are one text at +180h
TXT_OWN_EMPTY = 271
assert TXT_TUNE_PRESET0 + 16 <= TXT_OWN_SLOT and TXT_LIMIT[-1] < TXT_TUNE_PRESET16
assert TXT_TUNE_PRESET16 + len(TUNE_PRESETS) - 16 <= TXT_HS_PRESET0


def preset_text_id(n):
    """Text id of the name of built-in preset n."""
    return TXT_TUNE_PRESET0 + n if n < 16 else TXT_TUNE_PRESET16 + n - 16
assert len(TUNE_ROWS) == 9          # rows 10.. need text ids of their own (TXT_NEW_ROW, TXT_KARTS_ROW)
# The pause page's lines: the class, or in the tuning class the preset; the switch, only when it is off; the top speed
TXT_PAUSE_CLASS, TXT_PAUSE_PRESET, TXT_PAUSE_PHYS, TXT_PAUSE_TOP = 238, 239, 229, 208
# The lists of tuning values (values_text_id): the text around them, how many of them stand in a line, and whether a comma
# (behind a full line a new line too) follows for the top speed. Only values other than the default (250 cc) are in them,
# TXT_VALUES_NONE when there is none (user, 2026-12-24).
VALUES_PER_LINE, VALUES_MORE = 0x10000, 0x80000000
VALUES_OWN = TXT_OWN_VALUES | 4 * VALUES_PER_LINE
VALUES_CH = TXT_CH_VALUES | 3 * VALUES_PER_LINE | VALUES_MORE
TXT_CLASS0 = 332           # class names: 332 + class (335..337 are the patch's)
TXT_OWN_RENAME_TITLE = 276
TXT_OWN_RENAME = 277       # the name page's prompt, "... Platz %d ..."
TXT_OWN_TAKEN = 1579       # ... after a name that another preset of the kind has (payload/own_names.py)
# "Weiter" and "Zurück" of the patch's pages and the engine menu: own texts since 2026-12-01 (they
# were the stock 392 and 323, which stay German in the English build)
TXT_NEXT = 125
# The ids of the game's own text.csv (the same 189 in the German and the English game) and the
# ones the patch overrides on purpose; text_overrides refuses any other stock id (2026-12-01:
# "Weiter" / "Zurück" took 120 and 110, the countdown's "GO" and "Falsche Richtung!").
STOCK_TEXT_IDS = frozenset(n for a, b in (
    (100, 104), (110, 110), (120, 123), (130, 137), (140, 147), (200, 205), (210, 220), (230, 232),
    (270, 270), (280, 287), (290, 292), (300, 304), (310, 316), (320, 323), (330, 336), (340, 341),
    (350, 354), (358, 364), (367, 383), (390, 394), (400, 407), (480, 483), (500, 504), (510, 514),
    (520, 524), (530, 534), (540, 546), (550, 556), (560, 576), (580, 585), (590, 592)) for n in range(a, b + 1))
STOCK_TEXT_OVERRIDES = frozenset((131, 132, 133, 134, 211, 212, 213, 214, 215, 216, 218, 219, 220, 285, 335, 336, 377, 401, 583))
# (377: the dead online button, grey since 2026-12-05; 401: "Winter " without its space)
TXT_BACK = 124
TXT_200CC_LOCKED = 0x152   # 338: greyed-out "200 cc"
TXT_PH_TRANSFER = 377      # the result list's "Phantom Kart übertragen" (online, dead): grey
# The time trial's highscores (page 18h, payload/driver_list.py): the row "Rangliste" / "Pro Fahrer" (item 2) in place of the button "Lade Phantom Kart",
# which opened a page of the game's server; the head of the names in the view of the drivers; that view's seven rows between the game's two lines
TXT_HS_VIEW, TXT_HS_DRIVER = 1359, 1361        # 1359, 1360: the two views
HS_Y_VIEW, HS_VIEW_Y0, HS_VIEW_STEP = 500, 220, 21
# The time trial's result list (page 0Fh, result_own.py): the call that fills its six rows, the step to the next one, the line below them.
TT_ROWS, RL_ROWS_CALL, RL_STEP = 0x004207D0, 0x004236A9, 25
RL_STEP_HOOK, RL_STEP_ORIG = 0x00423AD6, "83 C5 19 81 C1 8C 00 00 00 81 FD 72 01 00 00"
RL_OWN_HOOK, RL_OWN_ORIG, RL_OWN_BACK = 0x00423B08, "68 80 02 00 00", 0x00423B0D
# Both highscore pages: the row of the class stops at its ends (menu rule 16, user 2026-12-27; the game went round), that of the track goes round. Where the game begins a
# step, with its sound: the address, the row, the step, and where the page goes on when nothing happens. The championship's own
# row has two entries and turns over.
HSB_ENDS = ((0x0041ED22, "tt", 1, 0x0041EE5B), (0x0041ED6A, "tt", -1, 0x0041EE5B), (0x0041EE91, "tt", -1, 0x0041EF14), (0x0041EF4A, "tt", 1, 0x0041F678),
            (0x0041F07E, "champ", 1, 0x0041F17E), (0x0041F0B6, "champ", -1, 0x0041F17E), (0x0041F1B4, "champ", -1, 0x0041F237), (0x0041F26D, "champ", 1, 0x0041F678))
# The branches that lead there (their bytes have no relocation): a click (the address, the step up, down, else), left / right (... of item 0, item 1, else)
HSB_CLICKS = ((0x0041EC8C, 0x0041EC96, 0x0041ECD4, 0x0041EE5B, "48 74 45 48 0F 85 C5 01 00 00"),
              (0x0041ED18, 0x0041ED22, 0x0041ED6A, 0x0041EE5B, "48 74 4F 48 0F 85 39 01 00 00"),
              (0x0041F074, 0x0041F07E, 0x0041F0B6, 0x0041F17E, "48 74 3F 48 0F 85 00 01 00 00"))
HSB_SIDES = ((0x0041EE85, 0x0041EEC8, 0x0041EE91, 0x0041EF14, "83 E8 00 74 3E 48 0F 85 83 00 00 00"),
             (0x0041EF3E, 0x0041EF92, 0x0041EF4A, 0x0041F678, "83 E8 00 74 4F 48 0F 85 2E 07 00 00"),
             (0x0041F1A8, 0x0041F1EB, 0x0041F1B4, 0x0041F237, "83 E8 00 74 3E 48 0F 85 83 00 00 00"),
             (0x0041F261, 0x0041F2B5, 0x0041F26D, 0x0041F678, "83 E8 00 74 4F 48 0F 85 0B 04 00 00"))
TXT_250CC_LOCKED = 0x153   # 339: greyed-out "250 cc"
TXT_CHAMP2_UNLOCKED = 0x244        # 580 + class: "championship 2 unlocked in this class" (stock: 580..582)
TXT_CHAMP2_UNLOCKED_250 = 0x24C    # 588, because 580 + 4 is the stock text "championship 1 unlocked in 100 cc"
# engine class menu rows; the stock page: heading 200, line 240, classes 260/300/340, line 400, hint 430, back 520
MENU_Y_HEADING = 160
MENU_Y_TOP_LINE = 200
MENU_Y_CLASSES = (218, 254, 290, 326, 362, 398)
MENU_Y_LINE = 442          # separator below the class list
MENU_Y_HINT = 464          # "win both championships first" hint
MENU_Y_BACK = 526
TXT_BACK_OPTIONS = 0xD9    # 217: the options menu's own "Zurück"
# The options menu (patch 1.11, the user asked on 2026-11-28): one white line per setting, under
# two orange group headings. The stock items stay: 0 heading music (text 211, now the heading
# "Ton und Bild"), 1 its value (212, now "Musik: %d %%"), 2 heading effects (213, now empty),
# 3 its value (214), 4 "Auflösung wählen", 5 heading quality (216, now the heading "Spiel"),
# 6 its value (218..220, now "Qualität: ..."). The patch adds behind them (OPTIONS_ITEM_...)
# "Sprache" (1.14), "Alles freigeschaltet", "60-FPS-Fahrphysik", "V1.1-Daten", "Nach Updates suchen" and "Zurück".
OPTIONS_Y_STOCK = (160, 200, 250, 290, 350, 410, 450)
OPTIONS_Y = (112, 148, 148, 182, 216, 300, 250)
OPTIONS_Y_SWITCHES = (336, 370, 404, 438, 472)
OPTIONS_Y_BACK = 524
OPTIONS_ITEM_LANG, OPTIONS_ITEM_UNLOCK, OPTIONS_ITEM_PHYS, OPTIONS_ITEM_V11, OPTIONS_ITEM_UPD, OPTIONS_ITEM_BACK = range(7, 13)
# Two columns (1.12): the items show the values only, centred at 400 + OPTIONS_X_VALUES; labels
# behind "Zurück" (OPTIONS_ITEM_NAMES on) the names, right-aligned up to 800 + OPTIONS_X_NAMES
OPTIONS_X_NAMES, OPTIONS_X_VALUES = -410.0, 155.0   # wider than the tuning pages: "60 FPS driving physics", "An (Neustart)"
OPTIONS_NAMED = (1, 3, 4, 6, OPTIONS_ITEM_LANG, OPTIONS_ITEM_UNLOCK, OPTIONS_ITEM_PHYS, OPTIONS_ITEM_V11, OPTIONS_ITEM_UPD)
OPTIONS_ITEM_NAMES = OPTIONS_ITEM_BACK + 1
TXT_LANG_NAME = 1399                # the name of the file's language in that language: "Deutsch"
TXT_OPT_NAMES = 1400                # a name per row of OPTIONS_NAMED, then the same in orange (selected)
TXT_OPT_GROUPS = (211, 216)        # "Ton und Bild", "Spiel"
TXT_OPT_EMPTY = 213
TXT_OPT_VOLUMES = (212, 214)
TXT_OPT_QUALITY = 218              # 218..220
TXT_UNLOCK_OFF = 177               # 177 / 178: "Alles freigeschaltet: Aus" / "...: An"
TXT_PHYS_OPT_OFF = 179             # 179 / 180: "60-FPS-Fahrphysik: Aus" / "...: An"
TXT_V11_OFF = 181                  # 181 / 182: "V1.1-Daten: Aus" / "...: An"; 183 / 184 the same,
                                   # "(nach Neustart)": the data loaded now differ from the switch
TXT_V11_BUILTIN = 126              # "An (Spieldaten)", grey: mhk2-00.dat has the V1.1 files itself (the
                                   # English game; user 2026-12-01), the line is a label, always on
TXT_UPD_ON = 185                   # 185 / 186: "Nach Updates suchen: An" / "...: Aus" (on first: the
                                   # marker means off)
TXT_UPD_BUTTON = 187               # the main menu's button, "Update %s verfügbar" (the release's tag)
# The update check (runtime block behind the challenge's, in the free rest of the _rwdseg page;
# the buffer for GitHub's answer fills the page from 0x885500 up to its end at 0x886000).
UPD_DATA = 0x00885200
UPD_STATE, UPD_ITEM, UPD_SHOWN, UPD_TID = (UPD_DATA + 4 * k for k in range(4))
UPD_TAG = UPD_DATA + 0x10          # the latest release's tag without the "v" ("1.12"), 16 bytes
UPD_BUF = 0x00885500                # behind the counter of hide_faces (0x885404); the tag comes at about 1.4 KB
UPD_BUF_SIZE = 0x00886000 - UPD_BUF
# UPD_STATE: 0 not asked yet, 1 asking, 2 the latest release is not newer, 3 it is newer (the
# button shows), 4 failed (no network, no answer, no tag), 5 the switch is off, 6 a test build
UPD_IDLE, UPD_ASKING, UPD_CURRENT, UPD_NEWER, UPD_FAILED, UPD_SWITCHED_OFF, UPD_TEST_BUILD = range(7)
UPD_HOST = "api.github.com"
UPD_PATH = "/repos/Markimk13/mhk2-experiments/releases/latest"
UPD_URL = "https://github.com/Markimk13/mhk2-experiments/releases/latest"
UPD_AGENT = "MHK2-Patch"
UPD_PATTERN = '"tag_name":"v'
UPD_TEST_MARK = b"MHK2UPD"         # test builds set the byte behind it to 0 (pu_noinst.apply)
UPD_FLAGS = 0x84880200             # INTERNET_FLAG_RELOAD, _NO_CACHE_WRITE, _SECURE, _NO_COOKIES, _NO_UI
# The race recorder with the game: at the first main menu of a game run, when the switch file
# REC_MARKER is there (the recorder's window or deploy_build.py writes it), the game opens
# REC_FILE REC_ARGS in REC_DIR (ShellExecuteA, relative to the game folder). Without the file
# nothing starts, so a PC without Python never sees an "open with" dialog.
REC_MARKER = "recordings\\autostart.txt"
REC_FILE = "race_recorder.pyw"
REC_ARGS = "--with-game"
REC_DIR = "recordings"
SW_SHOWMINNOACTIVE = 7
MAIN_Y_UPDATE = 515                # the button, with a gap below "Beenden" (470), above the version line
IMP_LOADLIBRARY = 0x005952F8
IMP_SETENDOFFILE = 0x005951E0
IMP_GETPROCADDRESS = 0x005952FC
IMP_SHELLEXECUTE = 0x00595334
IMP_HTTPOPENREQUEST = 0x00595598
IMP_HTTPSENDREQUEST = 0x0059559C
IMP_INTERNETREADFILE = 0x005955A0
IMP_INTERNETCLOSE = 0x005955A8
IMP_INTERNETOPEN = 0x005955AC
IMP_INTERNETCONNECT = 0x005955B0
MENU_ITEM_SIZE = 0x54

TXT_GROUP = "<color 255 170 0 255>%s</color>"     # "Kart:" / "Welt:" / "Gegner:" in the values text

# More karts in a race (issue #16): the third row of "Gegner" (KARTS_VALUE) sets how many karts a race
# with computer karts has. The game has room for 7 karts (arrays of 7 in GameParameters and
# GameMK2, see .claude/notes/mhk2-more-opponents.md). A kart number of 7 and up drives as a copy
# of a slot of the game: kart_slot() in model.py.
KARTS_STOCK = 7
KARTS_MIN, KARTS_MIN_2P = 2, 3       # one computer kart with one or two players (kart_min)
KARTS_MAX = 50                      # the physics world's pool of 50 vehicles (RwPhysics::Init, 0x468EA0);
                                    # user, 2026-12-06: 50 is enough, no bigger pool
assert KARTS_ROW[:2] == (KARTS_RANDOM, KARTS_MAX) and KARTS_RANDOM == KARTS_MIN - 1 and KARTS_ROW[3] == KARTS_STOCK
# GameMK2's planners [7] at +E8h move to the planner array of KARTS_MAX. The array and the fields
# below live in a writable section of their own behind the code (KART_SECTION); the code reaches
# them by their labels (km_...). Per-kart arrays are indexed by the kart number (car+304h), the
# rank arrays by the place (0 = first).
KART_SECTION = b".mod200d"
KART_SECTION_SIZE = 0x4000
_KM_BYTES = (KARTS_MAX + 3) // 4 * 4             # one byte per kart, rounded up to dwords
KART_MEM = (("km_planners", 4 * KARTS_MAX),     # GameMK2's planners
            ("km_humans", 4),             # the race's human players (GameMK2+3Ch), set at the race start
            ("km_n", 4),                  # the race's karts (kart_count, at the race start; 0 before the first race)
            ("km_veh", 4),                # test aid (--crash-log): the crash logger is installed (1)
            ("km_veh_n", 4),              # ... and how many exceptions it wrote to log.txt
            # the championship of all karts (GameParameters keeps 7 of each)
            ("km_pts", 4 * KARTS_MAX),    # points per kart (int; GameParameters+1E0h)
            ("km_tot", 4 * KARTS_MAX),    # total time per kart (float; +1C4h); right behind km_pts (cleared together)
            ("km_order", 4 * KARTS_MAX),  # the standings: the kart of each place (+1FCh), also the grid
            ("km_rank", 4 * KARTS_MAX),   # the last race: the kart of each place (+1A8h)
            ("km_time", 4 * KARTS_MAX),   # the last race: time per kart (float; +74h)
            ("km_page", 4),               # the result pages: the page shown (0 = the first)
            ("km_sel", 4),                # ... the item to select after a page turn (0 = none)
            ("km_btn", 4),                # ... the item of the page number (an arrow item)
            ("km_resbtn", 4),             # ... the button that has the selection
            ("km_reshover", 4),           # ... 1: the mouse is on the page number
            ("km_place", 4),              # the trophy page: the human players' best place (0 = first)
            ("km_rand", 4),               # "Zufall": the karts drawn at the last race start (kart_count)
            ("km_kstr", 16),              # kart_text: the karts of "Gegner" as a string
            # the patch's own per-kart arrays of 8 (achievements), for every kart
            ("km_ram_t", 4 * KARTS_MAX),  # Platz da!: the race clock of the touch (4 bytes per kart)
            ("km_ram_anim", _KM_BYTES),   # ... the animation of the last frame (1 byte per kart); behind km_ram_t
            ("km_hitmask", (KARTS_MAX + 31) // 32 * 4),   # the karts player 1 hit (RT_HITMASK), one bit each
            ("km_lapmask", _KM_BYTES),    # Erzfeind: the laps of the hits per kart (one byte each); behind km_hitmask
            ("km_charmask", 4),           # Jeder kriegt was above 8 karts: the characters hit, one bit each; behind km_lapmask
            # the archive reader's last read (kart_fread; kart_seek skips the fseek while all four still hold)
            ("km_rd_file", 4),            # the FILE (0 = none)
            ("km_rd_pos", 4),             # its position after the read
            ("km_rd_ptr", 4),             # FILE._ptr and _cnt after the read: any other use of the stream
            ("km_rd_cnt", 4),             # through the C runtime changes them
            # a grid across the start line (ch_grid sets km_front, lap_prog the rest)
            ("km_front", 4),              # the grid's front: path position (float) of place 1, every race
            ("km_lapfix", _KM_BYTES),     # per kart: laps added to its progress, -1 behind the line, +1 / 0 (signed byte)
            ("km_run", 4 * KARTS_MAX),    # per kart: metres driven after the finish (float; runout, cleared by lap_prog)
            # the item boxes of the race for the improved karts (box_reg, box_aim; cleared by pl_clear)
            ("km_box_n", 4),              # boxes in km_boxes
            ("km_boxes", 12 * BOX_AIM_N),  # per box: the box, path progress, lateral (floats)
            # the character of each kart (kart_pick at the race start; issue #41, "An" of "Fahrer")
            ("km_char", _KM_BYTES),       # per kart: its character (0..6), as the car loads it
            ("km_omask", 4),              # the characters of karts 1..N-1, one bit each (Jeder kriegt was)
            ("km_clist", 8),              # chars_list: the characters the computer karts take in turn (bytes)
            ("km_cn", 4),                 # ... how many
            # the size of each kart (#41 point 4, "Größe" of "Fahrer"; kart_size_pick at the race start)
            ("km_size", _KM_BYTES),       # per kart: its size as a code (SIZE_CODES; 0 = never set: 100)
            ("km_str", _KM_BYTES),        # per kart: its mass as such a code ("Stärke", or its size when that says "wie Größe")
            ("km_gridd", 4),              # the grid (kart_grid_len): how far behind the first place the last one placed stands, 1/100 units
            ("km_grids", 4),              # ... and its size in percent
            ("km_szon", 4),               # 1: the sizes count in this race (kart_size_on, at kart 0)
            # "Gleich schnell": the tempo of each character for this race's class / tuning values (chars_equal)
            ("km_eqt", 4 * CHARS),
            # the page "Items" in this race (#43; items_on at the race start, payload/items.py)
            ("km_respawn", 4),            # the item boxes' respawn time in s (float; 0 before the first race: the game's)
            ("km_reset", 4 * len(RESET_ROWS)),   # the waits of the resets in s in this race (floats; the fall: below 0 the game's time)
            # the laps of this race (payload/laps.py): what each kart's lap counter (CAR_LAPS) starts at, LAPS_STD - laps, so
            # that every race ends at the game's 3 (0 before the first race: three laps)
            ("km_lap0", 4),
            ("km_lapx", 4 * 2 * LAPS_MAX),   # per human kart: the times of the laps that end below slot 1 (floats; lap_store)
            ("km_key", _KM_BYTES * 4),    # per kart: the race time (float) when a reset key that began a drop was last seen held
            ("km_special", 4),            # the chance of a special item in % (0 outside championships)
            ("km_spec", _KM_BYTES),       # per kart: the variant of the held item (1 "Spezial"; the draw sets it, ActivatePowerUp takes it)
            ("km_spact", _KM_BYTES),      # per kart: the variant of the item used last (the elements it makes)
            # how many times it can still be used ("Anzahl"): per kart the uses behind the next one, MORE_USED once one of
            # several is done; 1 until its key is seen up after such a use; the race clock when a computer kart uses it again (float)
            ("km_more", _KM_BYTES), ("km_fkey", _KM_BYTES), ("km_next", 4 * KARTS_MAX),
            ("km_hudn", 4), ("km_hudr", 4),          # the HUD's icon that is being drawn: the number it shows (0: none), its rectangle
            # the variants of the items in this race (payload/variants.py)
            ("km_vact", ITEMS_N * KARTS_MAX),       # per kart and item: the variant used last (Blaulicht, Schutzschild, Turbodose)
            ("km_hitv", _KM_BYTES),       # per kart (car+304h): the variant of the item that hit it last (pu_hit<kind> -> hit_t<kind>)
            ("km_var", VAR_W * ITEMS_N),  # per item: its variants, expanded (vars_race -> var_load; VAR_W)
            ("km_vpage", VAR_W),          # ... of the item on the page of the variants
            ("km_vname", 4),              # ... the variant that the name page is for (vars_rename); for an own slot's name the sum of the refused one, 0: no
                                          # message (own_names.py)
            ("km_pics", 4 * 2),           # ... its icon and the white tile (rasters, 0: not there; vars_build, vars_pics)
            ("km_varstd", 4),             # var_load takes the game's strengths and km_special (vars_race without "Pro Item"), 2: with items_all
            ("km_gsv", GS_ITEMS_END * VAR_MAX),     # per variant: GameSettings' [PowerUpInfo] (offsets as in GameSettings)
            # #43 point 3, the settings per item in this race (items_on)
            ("km_peritem", 4),            # 1: "Pro Item" counts in this race (the shares and the special chances per item)
            ("km_gs0", GS_ITEMS_END),     # GameSettings' [PowerUpInfo] as the game loaded it (copied once)
            ("km_gs0ok", 4),              # 1: km_gs0 holds it
            # ... the next six per variant and item: [variant * ITEMS_N + item]
            ("km_hit", 4 * ITEMS_N * VAR_MAX),      # the time a hit car gets at car+268h (float; the five hit items)
            ("km_hitadd", 4 * ITEMS_N * VAR_MAX),   # what "Treffer" adds to the hit's animation, in its lengths (float; -: less)
            ("km_hitleft", 4 * KARTS_MAX),  # per kart: ... of its last hit, what is left of it (hit_t<kind>, spin_step, hole_step)
            ("km_fall", _KM_BYTES),       # per kart: its drop is a fall off the track (FALL_GAME ..; 0: a Wurfloch)
            ("km_lenx", 4 * ITEMS_N * VAR_MAX),     # what the hit reach grows by ("Größe"; float, subtracted from the length)
            ("km_look", 4 * ITEMS_N * VAR_MAX),     # the scale of its model ("Größe"; Fakebox, X-Feld, Glibberkugel)
            ("km_throw", 4 * ITEMS_N * VAR_MAX),    # the throw of the Glibberkugel, of the Wurfloch forward ("Reichweite"; float)
            ("km_life", 4 * ITEMS_N * VAR_MAX),     # #43 point 4: "Liegezeit" in s (float; 0 "Nie": Wurfloch, Fakebox, X-Feld)
            ("km_sndi", 4),               # the hole's hit sound to start later (hole_snd -> snd_skip; 0: none)
            ("km_sndk", 4),               # ... the part of its sample to skip (float)
            ("km_sndt", 4),               # ... the race clock at the hit
            ("km_sndp", 4),               # ... the position snd_skip set last, in bytes (for the tests)
            ("km_backt", 4 * KARTS_MAX),  # per kart: the race clock when it last touched a placed item since it was set back (back_fresh)
            # the menu
            ("km_erw", 4),                # 1: the tuning page was opened by "Erweitert" (it goes back there)
            ("km_tab", 4),                # the tab of "Zufall" / "Standardwerte" (what they change; the question goes back there)
            ("km_tabedit", 4),            # 1: a tab's row opened the table (it goes back there, else to the list)
            # the values of "Geändert" that a tab's row has stepped away from (tab_step): the preset they came from + 1 (0:
            # none), then the values as in GameParameters, for "Items" the variants and their names behind them
            ("km_keep_tune", 4 + 4 * PRESET_VALUES), ("km_keep_figl", 4 + 4 * CHARS_PRESET_ROWS),
            ("km_itmlown", 2 * len(ITEM_CELLS) + 2),       # the values of an own slot of "Items" (itml_ptr), words
            ("km_keep_itml", 4 + 4 * len(ITEM_CELLS) + VAR_BLOCK + VNAME_SET + VNAME0_SET),
            ("km_tabpage", 4),            # the page that is being built (tabs_build)
            ("km_erwn", 4),               # the lines under "Erweitert" (1..4) or on the pause page (0..3)
            ("km_chgn", 4),               # the list of changed values on "Erweitert": how many did not fit (chg_add)
            ("km_chgroom", 4),            # ... the characters left
            ("km_chgln", 4),              # ... "Items": the lines left (chg_emit)
            ("km_chgsame", 4),            # ... the names behind the first in this one
            ("km_chgwrap", 4),            # ... 1: the text has its lines already (erw_wrap)
            ("km_chgout", 4),             # ... the pieces so far
            ("km_chgkind", 4),            # ... CHG_TUNE, CHG_CHARS, CHG_ITEMS
            ("km_chgalive", 4),           # ... how many characters / items take part
            ("km_chgnur", 4),             # ... 1: "Nur ..." stands at the end of the list
            ("km_chgkey", 4),             # ... (chg_all, chg_items: the value to compare with)
            ("km_chgbvar", 4),            # ... the base's block of variants (0: none)
            ("km_chgm", 4 * CHG_SUBJECTS * CHG_PROPS),   # the changed values: score, value (words)
            ("km_chgon", 8),              # who takes part (bytes 0 / 1), behind km_chgm
            ("km_chgwas", 8),             # ... in the base; behind km_chgon
            ("km_chgv", VAR_W),           # an item's variants, expanded
            ("km_tour", 4),               # the walkthrough: the page shown (1..TOUR_PAGES)
            ("km_tseen", 4),              # ... 1: one was shown since the last race
            ("km_tnew", 4),               # ... 1: the short tuning page chose its first preset just now
            # the tables (payload/grid.py; cleared by page_build)
            ("km_gsel", 4),               # the selected item + 2 as the table knows it (1: none, 0: the page is new)
            ("km_gstate", 4),             # GRID_NONE, GRID_CLOSED, GRID_OPEN: what that item is
            ("km_gx", 4),                 # the column that up and down keep (x of an item, float)
            # the keys on the pages with values (rep_update, key_step)
            ("km_keys", 4),               # Bild auf / ab, Pos1, Ende pressed in this frame (bits of KEY_STEPS)
            ("km_keyt", 16),              # ... how long each is held (4 floats, s)
            ("km_tabheld", 4),            # Q (bit 0) and E (bit 1) held in the last frame (rep_update),
            ("km_tabkey", 4),             # ... pressed in this one: the tab before, the next one
            ("km_hotheld", 4),            # R, Entf and C (HOT_RANDOM, HOT_STD, HOT_COL) held in the last frame,
            ("km_hotkey", 4),             # ... pressed in this one: one of these bits (0: none)
            ("km_hotnow", 4),             # ... the one that a page is working on (hot_go, vars_hot)
            ("km_hotsel", 4),             # the item + 1 on which R or Entf took a whole tab: the cursor goes back there (0: to the button)
            ("km_hotat", 4),              # the item that the hint of both keys speaks of (hot_show; INFO_NEW: the page is new)
            ("km_chbtn", 4),              # the button + 1 (CH_BTN_*) that Q or E keeps on the challenge tabs (ch_keep; 0: none)
            ("km_chseed", 4),             # the page that "Seed eingeben" was chosen on: PAGE_CH, PAGE_CHL
            ("km_chpage", 4),             # the challenge page (its number) that started the race: the way out leads back there (main_build)
            ("km_chnextk", 4),            # the result list and the pause page of a challenge: the place in its list that the button for the next one starts (0: no button; a grey one has a place too)
            ("km_chnext", 4),             # ... that button was pressed: the page of km_chpage starts this place at once (0: no)
            ("km_chpic", 4),              # ... 1: the menu loads with the picture of that race's track (km_chpicf)
            ("km_chpicf", 64),            # ... its path
            ("km_gheld", 4),              # 1: the item selected is a button that has just turned grey (sel_fix)
            ("km_gritem", 4),             # the item selected at the end of the last frame of the menu
            ("km_gpage", 4), ("km_gmenu", 4),       # ... its page and menu
            ("km_greal", 4),              # ... 1: a button or an arrow item
            ("km_chintro", 4),            # the name and the preset at the start of a challenge's race: 2 it starts from a page (ch_start), 1 they show (ch_intro), 0 after a restart
            ("km_chintxt", CH_START_SIZE * len(CH_START_Y)),           # ... both texts
            ("km_chmap", 4),              # the track (number + 1) whose minimap km_chmapp holds, 0: none (ch_map_load)
            ("km_chmapp", 16 * (CH_MAP_N + 1)),   # ... per point of the road x, y of the left and of the right edge, 0..1 (floats)
            ("km_chmapt", 4 * 2),         # ... the rasters of the line and of the dots (each time a page is built)
            ("km_themes", 4),             # the raster of the themes' picture (theme_load)
            ("km_chpics", 4 * 2),         # the pictures beside the challenge's lines: its track, its driver (rasters; 0: none; ch_lines, ch_pics)
            ("km_choff", 4),              # the item of the first offer on the page (ch_offer_row, ch_offer_input)
            ("km_offers", 4),             # the three offers of Zufall or of two players (offers_roll), one byte each
            ("km_mix", 4), ("km_roll", 4),           # the Mix behind "Mix ?" (mix_roll); what the last draw of them began with (roll_new)
            ("km_kn", 4 * 2),             # the preset with which a list knows the seed, its time (seed_known)
            ("km_lvopen", 8),             # which levels are open, a bit each, from the last look at them (lv_scan)
            ("km_svbuf", 4), ("km_svcap", 4), ("km_svn", 4), ("km_svp", 4), ("km_svrec", 4),       # the saved challenges (challenge_saved.py)
            ("km_svlv", 4), ("km_svsel", 4),          # ... the entries of the level file behind them (sv_levels), the preset of the entry selected (-1: none; sv_shown)
            ("km_svrank", SV_RANKS), ("km_svlist", SV_RANKS + 4),       # ... what the presets of an entry have (sv_fill), its picker (sv_mixes)
            ("km_svcnt", 4 * 4),          # the medals of their rows: bronze, silver, gold in 1..3 (chl_counts)
            ("km_rowcell", 4),            # the item of the first column behind the names of a list (ch_row_cells)
            # the tab "Level" (challenge_levels.py): the list shown (0 the levels, 1 this month, 2 the month before), per list its first row and the selected one
            ("km_lvlist", 4), ("km_lvtop", 4 * LV_LISTS), ("km_lvsel", 4 * LV_LISTS),
            # the tab "Täglich" (challenge_week.py): 1 the last week, the day its page opened on, the day selected; its file; the day on which the run began (ch_grid)
            ("km_wklast", 4), ("km_wktoday", 4), ("km_wkday", 4), ("km_wk", WK_BYTES), ("km_runday", 4),
            ("km_lvmonth", 4), ("km_lvnow", 4),      # the month of the list shown (challenge_month); the tag of the month now
            ("km_lvlock", 4),                                          # 1: the one drawn is locked
            ("km_lvwant", 4), ("km_lvsrc", 4), ("km_lvslot", 4),       # lv_want; where the phantom of the best time is (lv_find)
            ("km_lvmine", 4),             # ... the number of the phantom file that the challenge drawn has as a level of a month (lv_want)
            ("km_lvname", 64),            # the name of a level (lv_name), of a saved one, or both (ch_names)
            ("km_rows", CHL_ROWS * CHL_ROW_SIZE),        # the rows of a list on the challenge pages (challenge_rows.py)
            ("km_lvnext", 4), ("km_lvcnt", 4 * 4), ("km_lvn", 4),      # the next to do; how many with a medal, bronze, silver, gold; the keys
            ("km_lvent", CHL_ENTRY), ("km_lvkey", 4 * LV_KEYS),        # an entry of a file; per key: seed | preset << LV_KEY_SHIFT
            ("km_lvbest", 4 * LV_KEYS + (LV_KEYS + 3) // 4 * 4),       # ... its best time, then who drove it (bytes)
            ("km_lvsav", 4 * LV_KEYS + (LV_KEYS + 3) // 4 * 4),        # ... the same under Gespeicherte (behind km_lvbest)
            ("km_lvmed", (LV_KEYS + 3) // 4 * 4),                      # ... its medal, LV_LOCKED
            ("km_achg", 4 * 2),           # how many levels have gold: of the 48, of this month or the one before, whichever has more (ach_golds)
            # the challenge of two players (challenge_two.py): 1 while its page or race is on; what ch_pick_get adds to CH_PICK (0: the player's own)
            ("km_tp", 4), ("km_tpoff", 4),
            # the round: its phase, its seed (0: none yet) and preset, per player the best time (float, 0: none) and its driver, who won
            ("km_tpphase", 4), ("km_tpseed", 4), ("km_tppreset", 4), ("km_tplevel", 4),        # (the level of its stretch: its id, 0 none)
            ("km_tpoffers", 4), ("km_tpmix", 4),                       # ... its offers and its Mix, as km_offers, km_mix (tp_keep)
            ("km_tptime", 4 * 2), ("km_tpchar", 4 * 2), ("km_tpwin", 4),
            # the clock (float): the seconds of the turn so far; the item of the result page with the time
            # left (0: none), the second it shows
            ("km_tptaken", 4), ("km_tplab", 4), ("km_tpsec", 4), ("km_tpwon", 4), ("km_tprace", 4),        # the last try has beaten the first player's time; the race state
            ("km_tptie", 4),                                           # the item of the result page that says "Gleichstand" (0: none)
            ("km_tphead", 4),                                          # ... and the one of the headline, "Spieler 2 ist dran" or "Verloren"
            ("km_tpask", 4),                                           # 1: three offers and the first player has not chosen one yet (tp_ask)
            ("km_trapnew", 4),                                         # how many traps the last new best time has added (trap_store)
            ("km_chwon", 4),                                           # the last try of one player: 0 no new medal, 1 a new one, else also the number of the level that it opens (ch_won)
            ("km_racenext", 4), ("km_racesel", 4),                     # behind the finish line: the place that "Nächstes Level" starts (0: no such button, -1: a grey one); 1: it is selected
            # the best time of each driver (challenge_drivers.py): of the challenge drawn, behind them one byte each (1: the store has it); seed, key and times
            # of the random challenge that chal-current is of; an entry of the store; the time of the line that is drawn; seed and key of an
            # entry that was deleted, of one that was written over
            ("km_drv", 4 * CHARS + 8), ("km_cuseed", 4), ("km_cukey", 4), ("km_cudrv", 4 * CHARS), ("km_drent", CHL_ENTRY), ("km_drhud", 4), ("km_drgone", 8), ("km_drlost", 8),
            ("km_ph2on", 4), ("km_ph2make", 4), ("km_ttent", 4), ("km_ttown", 4), ("km_tthdr", 12), ("km_hsview", 4),        # the second phantom has a recording; the race start makes its car now
            ("km_mode2", 4), ("km_modeit", 4),    # Rennmodus: 0 one player, 1 two; the item chosen last (0: none)
            ("km_tpghost", 4), ("km_tpfile", 4 * len(TPR_FIELDS)),     # the phantom's file (1, 2); the open round as its file has it
            *TRAP_MEM,                    # ... the traps of the first player (consts/traps.py)
            ("km_lrt", 4),                # how long left or right is held (float, s)
            ("km_lrrate", 4),             # the rate of left and right in this frame (float, s)
            ("km_lang", 4), ("km_langcode", 4),   # the language of the texts, its two letters as a text (payload/language.py)
            ("km_langpass", 4), ("km_langkeep", 4),       # the pass of the loader; 1: the game's data is in this language
            ("km_langwin", 4), ("km_langpath", 0x40),     # the language of Windows (0: not asked yet); a file's name
            ("km_steps", 4))              # the steps of the next change of a value (0 = 1; tune_step, vars_change)
assert CHARS <= 8                   # km_clist
assert sum(size for _, size in KART_MEM) <= KART_SECTION_SIZE and KARTS_MAX <= 127
_KM = [name for name, _ in KART_MEM]
assert all(_KM.index(b) == _KM.index(a) + 1 for a, b in (("km_pts", "km_tot"), ("km_ram_t", "km_ram_anim"),
                                                       ("km_hitmask", "km_lapmask"), ("km_lapmask", "km_charmask"),
                                                       ("km_tpfile", "km_traphead"), ("km_traphead", "km_traps"), ("km_chgm", "km_chgon"), ("km_lvbest", "km_lvsav"), ("km_chgon", "km_chgwas")))
KM_SIZE = dict(KART_MEM)
# The championship's points per place: the game's table (dwords at 0x597050: 10 8 6 4 2 1 0) up to
# 11 karts; with more karts more places score, the 25 points only against 49 computer karts (user,
# 2026-12-19). (most karts, points of places 1..)
CHAMP_POINTS_TABLES = ((11, (10, 8, 6, 4, 2, 1)),
                       (23, (15, 12, 10, 8, 7, 6, 5, 4, 3, 2, 1)),
                       (KARTS_MAX - 1, (20, 17, 15) + tuple(range(13, 0, -1))),
                       (KARTS_MAX, (25, 22, 20) + tuple(range(18, 0, -1))))
CHAMP_POINTS_ROW = 24               # bytes per row of the patch's table (kart_points)
assert all(len(p) <= CHAMP_POINTS_ROW and max(p) < 256 for _, p in CHAMP_POINTS_TABLES)
assert [len(p) for _, p in CHAMP_POINTS_TABLES] == [6, 11, 16, 21]
# The achievements of the settings of "Gegner" (1.14, #41 point 6, user 2026-12-13; model.ach_hundred,
# ach_rival, ach_pros, ach_david). Hundert gegen 49: a championship of 250 cc with 49 computer karts
# and one player that ends with HUNDRED_POINTS (each of the four races won), the other settings
# stock (ch_opp_stock: ch_custom without the karts). Kopf an Kopf: a race won against exactly one
# computer kart at TEMPO_MAX and improved. Profis: a race of 250 cc won against 49 computer karts
# with the preset CHARS_PROS of "Fahrer". David gegen Goliath: a race won with player 1's kart at DAVID_DU
# and every computer kart at DAVID_OPP, at least DAVID_MIN of them (only a championship with "Pro
# Fahrer" has sizes, km_szon).
ACH_CLASS = 4                       # 250 cc
ACH_OPP = KARTS_MAX - 1             # 49 computer karts
HUNDRED_POINTS = 100
assert HUNDRED_POINTS == 4 * CHAMP_POINTS_TABLES[-1][1][0]    # four races of 50 karts, each won
CHARS_PROS = 1 + [p[0] for p in CHAR_PRESETS].index("cp_pros")      # the list's entry of "Profis"
DAVID_DU, DAVID_OPP = 50, 200        # (percent, and the same as codes in km_size)
CHARS_DAVID = 1 + [p[0] for p in CHAR_PRESETS].index("cp_david")   # the preset that sets up "David gegen Goliath"
assert char_preset_values(CHARS_DAVID)[-1] == DAVID_DU and set(char_preset_values(CHARS_DAVID)[3 * CHARS:4 * CHARS]) == {DAVID_OPP}
DAVID_MIN = 6                       # computer karts (user's choice: "so it is not too easy")
JEDER_KARTS = 8                     # Jeder kriegt was: up to 8 karts every other kart, above every other character
GP_CHAMP_RACE = 0x48                # GameParameters: the race of the championship (0 = the first)
GP_KART_NAME = 0xE4                 # GameParameters: the driver names of the 7 slots (std::string, 1Ch each)
GP_CHAMP_POINTS, GP_CHAMP_TIME, GP_CHAMP_ORDER = 0x1E0, 0x1C4, 0x1FC
RACE_KART_TIME = 0x004378D0         # thiscall (kart, lap) -> st0: the kart's time (lap -1: the whole race)
CHAMP_POINTS_SAVE = 0x00421664      # the end of fn 0x421220 (points and sort): saves settings.dat
                                    # (its frame: sub esp,40h and four pushes)
# The result pages 10h (race), 11h (standings), 12h (final standings) show 7 rows. With more
# karts: every human player and the next 7 - humans computer karts in the order of the list,
# buttons to page through the rest (user, 2026-12-06).
RES_PAGES = (0x10, 0x12)            # the first and the last of them
RES_Y = 425                         # the page number's y (an arrow item; rows to 395, "Weiter" at 490)
RES_HL = "120 255 120 255"          # the colour of a human player's row
RES_NAME_PAD = "  "                 # from 10 karts on before each name: the place column has room for one digit
TXT_RES_PAGE = 787                  # (785, 786: the buttons "Seite zurück" / "Seite vor" up to 1.14-pre)
TXT_KART_PLACE = 788                # the trophy page from the eighth place: "... %d. Platz!"
# The class line of the result pages 10h..12h (the game: text 393 with the class's name at x 580
# on page 10h, 620 on 11h / 12h, y 180): the tuning class with its preset ("Tuning: Rakete", an
# own slot's name, "Geändert"), a championship with own "Gegner" settings (ch_custom) with
# ", eigene Gegner"; right-aligned to the end of the line under it (`res_class`).
RES_CLASS_SITES = (0x004240D7, 0x004248B8)    # call STR_FORMAT (text 393 with the class's name)
RES_CLASS_X_SITES = (0x00424125, 0x00424906)  # push x of the class line's AddLabel: 244h, 26Ch
RES_CLASS_X_ORIG = (0x244, 0x26C)
RES_CLASS_RIGHT = 678               # the right end of the line under it (the game's 620 + "Tuning" ends there)
RES_CLASS_LABEL_SITES = (0x00424139, 0x0042491A)  # call ADD_LABEL_XY of the class line (y 180)
RES_CLASS_LINE = 22                 # two lines (res_class_label): the label one line higher, so
                                    # its second line stays in the row of the track's name
# "<halign right>%s", "%s: %s", "%s, eigene Gegner", the same in two lines for the tuning class
# ("Tuning: <preset><br>eigene Gegner": an own slot's name has up to 15 characters, and in one
# line 15 wide letters ran into "Meisterschaft 2")
TXT_RES_CLASS, TXT_RES_TUNE, TXT_RES_CUSTOM, TXT_RES_CUSTOM2 = 876, 877, 878, 879
RES_CLASS_FRAME = 0x100             # two text buffers of 80h
CRT_FSEEK, CRT_FREAD = 0x005623D7, 0x005627C6     # the C runtime's locked fseek / fread (cdecl)
PHYS_OBJECTS = 127                  # RwPhysics::Init's vehicle count (0x468EA0, 50 in the game): the moving
                                    # bodies (karts, flying Glibberkugeln); 100 up to 1.14-pre70, full with 50 karts
                                    # and 50 balls (a ball then never moved); 127 so the body table (131) is the limit
assert KARTS_MAX + 43 <= PHYS_OBJECTS < 0x80     # the game's 7 karts left 43 for props; push imm8
TXT_FINISH0 = 140                   # the finish message: 140 + the place (0 = first), stock up to 146
TXT_FINISH_PLACE = 791              # ... from the eighth place: 791 + place - 7, up to KARTS_MAX
assert TXT_FINISH_PLACE + KARTS_MAX - 7 <= TXT_STARTPOS_ROW and TXT_STARTPOS_INFO < TXT_PERCHAR_ROW
TXT_PLACE0, TXT_COMMENT0 = 0x230, 0x23A   # the trophy page's texts for places 1..7 (stock)
LOG_PRINTF = 0x0044B2B0             # cdecl printf into log.txt
KART_VEH_MAX = 6
GAMEMK2_HUMANS = 0x3C
GP_SLOT_CHAR = 0x58                 # GameParameters: the character of each of the 7 slots
GP_RANK_KART = 0x1A8                # GameParameters: the kart of each of the 7 ranks at the race end
CAR_KART_NUMBER = 0x304
RACE_KART_AT_RANK = 0x00437A80      # thiscall (rank): the kart number at this rank
RACE_PLACE_OF = 0x00437A90          # thiscall (kart): the place of this kart (0 = first)
CHAR_DRAW_SITE = 0x00412360         # fn 0x4122E0: inc eax ; cdq (the next character when the drawn one is taken)
FIN_PLACE_SITE = 0x00406B4B         # the race update: a human kart finished; places 0..2 cheer, the others boo
RACE_END_RANKS_BACK = 0x0040765E    # behind the game's loop over the 7 ranks
PLAYER_FLAGS_GET = 0x004018D0       # the object of the human players' input; +48h one byte per kart

# "Zufall" on a tab draws its rows that no preset holds too (user 2026-12-20: "Alles
# Zufall should also draw the Gegner/Item settings that are not in presets (except the ProFigure/Item
# switch itself)"): per row (its value's offset, the row as (minimum, maximum, step, default), the values
# it draws from, each as likely). A range that makes a playable race: 3 to 20 computer karts (the row's
# value is the karts of the race, one more; no "Zufall": the player sees the count before the race), "Tempo" Standard or 80 to 120 %, "Spezial-Items" up to 50 %.
# It changes only what the player sees (user 2026-12-22): "Pro Fahrer" / "Pro Item" stays as it is; off, the rows
# "Tempo", "Verbesserte Fahrer", "Größe", "Spezial-Items" and ITEMS_ALL_ROWS are drawn, on, a preset and not these; no row the walkthrough hides.
ERW_DRAWS = (
    (KARTS_VALUE, KARTS_ROW, tuple(n + 1 for n in (3, 4, 5, 6, 8, 10, 12, 15, 20))),
    (STARTPOS_VALUE, STARTPOS_ROW, (0, 1)),
    (OPP_VALUE, TUNE_ROWS[ROW_OPP - 1], (OPP_STANDARD, 80, 90, 100, 110, 120)),
    (NEW_VALUE, NEW_ROW, tuple(range(NEW_ROW[0], NEW_ROW[1] + 1))),
    (LAPS_VALUE, LAPS_ROW, tuple(range(1, LAPS_MAX + 1))),
    (TRACK_GRAV_VALUE, TRACK_GRAV_ROW, (TRACK_GRAV_STD, 50, 75, 125, 150, 200)),
    (RESET_VALUES, RESET_TABLE[0], (RESET_STD, 0, 10, 20, 30)),
    (RESET_VALUES + 4, RESET_TABLE[1], (0, 10, 20, 30)),
    (RESET_VALUES + 8, RESET_TABLE[2], (0, 10, 20, 30)),
    (ITEM_RESPAWN_VALUE, RESPAWN_ROW, tuple(range(RESPAWN_ROW[0], RESPAWN_ROW[1] + 1, RESPAWN_ROW[2]))),
    (ITEM_SPECIAL_VALUE, SPECIAL_ROW, tuple(range(0, 51, SPECIAL_ROW[2]))),
    (ROUTES_VALUE, ROUTES_ROW, (0, 1)),
    (SIZE_ALL_VALUE, SIZE_ROW, (50, 80, 100, 120, 150, 200)),
    *((ITEMS_ALL_VALUES + 4 * k, ITEMS_ALL_ROW, (50, 75, 100, 125, 150, 200)) for k in range(len(ITEMS_ALL_ROWS))),
)
ERW_DRAW_ROWS = {TAB_OPP: {KARTS_VALUE: ROW_KARTS, STARTPOS_VALUE: ROW_STARTPOS, OPP_VALUE: ROW_OPP, NEW_VALUE: ROW_NEW,
                           ROUTES_VALUE: ROW_ROUTES, SIZE_ALL_VALUE: ROW_SIZE_ALL},
                 TAB_ITEMS: {ITEM_RESPAWN_VALUE: ROW_ITEM_RESPAWN, ITEM_SPECIAL_VALUE: ROW_ITEM_SPECIAL,
                             **{ITEMS_ALL_VALUES + 4 * k: row for k, row in enumerate(ITEMS_ALL_ROWS)}},
                 TAB_RESET: {LAPS_VALUE: ROW_LAPS, TRACK_GRAV_VALUE: ROW_TRACK_GRAV, **{RESET_VALUES + 4 * k: row for k, row in enumerate(RESET_ROWS)}}}       # per tab its values and their rows
assert all(-0x8000 <= v < 0x8000 for _, _, values in ERW_DRAWS for v in values)


def hot_values(row):
    """The values that the key R draws from in a row (one of them, never the one it has now): where the button "Zufall" of
    a tab draws the row, the same; else what the built-in presets use, in the row's steps, without the extremes ("Maximale
    Energie", strengths above ITEM_LOCKED times the game's). Empty for the rows of a preset."""
    for tab in ERW_DRAW_ROWS.values():
        for off, r in tab.items():
            if r == row:
                return next(values for o, _, values in ERW_DRAWS if o == off)
    if 1 <= row <= PRESET_VALUES:
        used = [vals[row - 1] for name, vals in TUNE_PRESETS if name != "Maximale Energie"]
        return tuple(range(min(used), max(used) + 1, TUNE_ROWS[row - 1][2]))
    if ROW_CHAR_TEMPO <= row < ROW_CHAR_SMART:
        return (OPP_STANDARD,) + tuple(t for t in TEMPO_STEPS if t >= 50)
    if ROW_CHAR_SMART <= row < ROW_CHAR_SIZE:
        return 0, 1
    if ROW_CHAR_SIZE <= row <= ROW_SIZE_DU:
        return tuple(c for c in SIZE_CODES if 50 <= c <= 200)        # (without the extremes)
    if ROW_CHAR_STR <= row <= ROW_STR_DU:
        return tuple(n for n, c in enumerate(STR_CODES) if not c or 50 <= c <= 200)
    col = item_row_col(row)
    if col == ITEM_COL_SHARE:
        return tuple(range(0, 51, SHARE_ROW[2]))
    if col == ITEM_COL_SPECIAL:
        return tuple(range(0, 51, SPECIAL_ROW[2]))
    if col == ITEM_COL_LIFE:
        return tuple(range(LIFE_ROW[0], LIFE_ROW[1] + 1, LIFE_ROW[2]))
    if col is not None:
        std, step = 100, FACTOR_ROW[2]
        if row <= ROW_ITEM_LAST and ITEM_CELLS[row - ROW_ITEM_CELL0] in ITEM_SECS_STD:
            std, step = ITEM_SECS_STD[ITEM_CELLS[row - ROW_ITEM_CELL0]], ITEM_SECS_STEP[col]
        return tuple(v for v in range(0, ITEM_LOCKED * std + 1, step) if 2 * v >= std)      # 50 to 400 %
    return ()


# Behind the rows: the cells of an item's variants that are no strength (vars_hot), in the order of its columns: the look
# (its number in VAR_LOOKS), the share (not 0: the variant would never come), "Anzahl"
HOT_LOOK, HOT_SHARE, HOT_NUM = range(ROW_ROWS + 1, ROW_ROWS + 4)
HOT_VALUES = tuple(hot_values(row) for row in range(1, ROW_ROWS + 1)) \
    + (tuple(range(len(VAR_LOOKS))), tuple(range(SHARE_ROW[2], SHARE_ROW[1] + 1, SHARE_ROW[2])),
       tuple(range(1, NUM_MAX + 1)))
HOT_LISTS = tuple(dict.fromkeys(HOT_VALUES))          # each list once
# The columns in which C takes the selected value for every row (hot_col): (first, last row), "Größe" and "Stärke" with "Du". All
# rows of a column have the same range of values.
HOT_COLS = ((ROW_CHAR_TEMPO, ROW_CHAR_TEMPO + CHARS - 1), (ROW_CHAR_SMART, ROW_CHAR_SMART + CHARS - 1), (ROW_CHAR_ON, ROW_CHAR_ON + CHARS - 1),
            (ROW_CHAR_SIZE, ROW_SIZE_DU), (ROW_CHAR_STR, ROW_STR_DU),
            (ROW_ITEM_CELL0, ROW_ITEM_CELL0 + ITEMS_N - 1), (ROW_ITEM_CELL0 + ITEMS_N, ROW_ITEMD_END - 1))
HOT_ROWS = tuple((sum(len(v) for v in HOT_LISTS[:HOT_LISTS.index(values)]), len(values)) for values in HOT_VALUES)   # (first, number)
assert [row for row in range(1, ROW_ROWS + 1) if not HOT_VALUES[row - 1]] == [ROW_PERCHAR, ROW_ITEM_PERITEM]

# The rows of tabs (payload/tab_look.py): page, item of the first tab, count, items from one to the next, the y of the line below them (0: none), the top and the
# bottom of the upright lines between them, the gap between two tabs, the y of a second line as long as the first one. Only Rennmodus has
# lines below, a pair with the one above "Zurück" (user 2026-12-27). The line is the game's (line.png, TAB_LINE_H high with its empty
# edges) and goes TAB_LINE_PAD beyond the first and the last tab.
MENU_LINE_TEX = 0xEC                                                 # menu: the texture line.png
TEXT_RECT, FONT_SET, STR_FONT_WHITE = 0x004908F0, 0x0048E760, 0x00596398      # the text renderer: (rect*, text) in pixels, (font); "30px_white"
TAB_LINE_H, TAB_LINE_PAD = 8, 4.0
TAB_GAP, TAB_GAP_MODE = 65.0, 84.0             # room for the » « of a selected tab beside the upright line (Rennmodus: at full size)
TAB_X_KEYS = 60.0                              # the middle of "Q / E" in front of the first tab's left end
TAB_X_KEYS_MIN = -372.0                        # and not further left than this (from the middle of the screen): long names of the tabs would push it off the screen
TAB_LOOK = ((PAGE_MODE, MODE_ITEM_PLAYERS, 2, MODE_ITEM_TAB2 - MODE_ITEM_PLAYERS, MODE_Y_LINE_TABS, 168.0, 197.0, TAB_GAP_MODE, MODE_Y_LINE_BACK),
            *((page, item0, TABS_N, 1, 0.0, TAB_Y + 6.0, TAB_Y + 29.0, TAB_GAP, 0.0) for page, item0 in TAB_ITEM0.items()),
            *((page, item0, CH_TABS, 1, 0.0, CH_Y_TABS + 6.0, CH_Y_TABS + 29.0, TAB_GAP, 0.0)
              for page, item0 in ((PAGE_CH, CH_ITEM_LEVEL), (PAGE_LV, CHL_ITEM_TAB0), (PAGE_WK, CHL_ITEM_TAB0), (PAGE_CHL, CHL_ITEM_TAB0))))
