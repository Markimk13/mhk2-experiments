"""Text ids, the rows of the engine class menu, the options menu and the update check."""
from .game import *

# --- text ids ----------------------------------------------------------------
TXT_200CC = 0x14F          # 335: was the engine menu's "Zurück"; class names are looked up as 332 + class
TXT_250CC = 0x150          # 336: was the engine menu's hint
TXT_TUNING = 0x151         # 337: name of the tuning class (332 + 5)
TXT_HINT = 0x156           # 342: the hint's new place
TXT_TUNE_TITLE = 0xF0      # 240: title of the tuning page (233..269 are unused in text.csv)
TXT_TUNE_ROW0 = 0xF1       # 241..247: the seven kart rows (rows 1..7: 240 + row), as wsprintf formats
TXT_TUNE_ROW8 = 0xE9       # 233: "Schwerkraft" (row 8)
TXT_CHAMP_OPP, TXT_OPP_TITLE, TXT_OPP_ROW, TXT_OPP_INFO = 343, 344, 345, 346   # the championship page's button, the page "Gegner" (row 9)
TXT_CHAMP_OPP_VALUES = 319  # ... and the small line under the button
TXT_OPP_ROW_STD = 355       # row 9 at its lowest step: "Tempo: Standard"
TXT_OPP_VALUES, TXT_OPP_VALUES_STD = 308, 309     # the two values of "Gegner" in one line, the second with "Standard"
TXT_PAUSE_OPP = (317, 318)  # ... on the pause page: behind the top speed, in the tuning class / in the others
TXT_GROUP_TEXTS = (347, 349)           # the tuning page's values of "Kart", "Welt"
TXT_NEW_ROW, TXT_NEW_INFO = 356, 357   # the second row of "Gegner" (row 10); 350..354 and 358.. are the game's
TXT_INFO = (293, 294, 295, 296, 297, 298, 299, 289, TXT_OPP_INFO, TXT_NEW_INFO)   # explanation of rows 1..10
TXT_TUNING_HIDDEN = 348    # empty: the class menu's tuning row before the class is unlocked
TXT_TUNING_UNLOCKED = 589  # "tuning class unlocked" (584 + 4 would be 588, taken by 250 cc)
MAIN_Y_VERSION = 552       # the version line under the main menu's buttons (the last one, "Beenden", is at 470) and the update button
TXT_KART_BUTTON, TXT_WORLD_BUTTON = 234, 235    # the tuning page's buttons to the two pages
TXT_KART_TITLE, TXT_WORLD_TITLE = 236, 237
TXT_TUNE_RESET = 0xF8      # 248: "Zurücksetzen"
TXT_TUNE_PRESET = 0xF9     # 249: the "Vorlage" row, a wsprintf format for the name
TXT_TUNE_PRESET0 = 0xFA    # 250..265: names of the first 16 presets
TXT_TUNE_PRESET16 = 766    # 766..769: names of presets 16.. (226..228 up to 1.13-pre33; 266.. is taken)
TXT_TUNE_OWN = 278         # "Ungespeichert"
TXT_OWN_DEFAULT = 279      # default name of a slot, "Eigene %d"
TXT_OWN_TITLE = 266        # 266..277 without 270: the page of own presets (the game takes every
                           # text with an id from 400 to 499 as a track name, so 4xx is out)
TXT_OWN_BUTTON = 267       # the tuning page's button
TXT_OWN_SLOT = 268         # "Platz %d: %s"
TXT_OWN_VALUES = 269       # the values of an own slot, 10 numbers (OWN_VALUES_BUF)
OWN_VALUES_BUF = 0x180     # buffer for that text
PAUSE_FRAME = 0x400        # the pause page's stack frame; its values text at +180h (challenge: with track, driver, medals)
TXT_OWN_EMPTY = 271
assert TXT_TUNE_PRESET0 + 16 == TXT_OWN_TITLE and TXT_LIMIT[-1] < TXT_TUNE_PRESET16
assert TXT_TUNE_PRESET16 + len(TUNE_PRESETS) - 16 <= TXT_HS_PRESET0


def preset_text_id(n):
    """Text id of the name of built-in preset n."""
    return TXT_TUNE_PRESET0 + n if n < 16 else TXT_TUNE_PRESET16 + n - 16
assert len(TUNE_ROWS) == 9          # rows 10.. would need text ids of their own (row 10: TXT_NEW_ROW)
TXT_PAUSE_PLAIN, TXT_PAUSE_TUNING = 238, 239     # the pause page's line: class, (preset,) switch
TXT_PAUSE_VALUES = 229     # ... and the tuning values below it
TXT_CLASS0 = 332           # class names: 332 + class (335..337 are the patch's)
TXT_OWN_LOAD = 272         # 272..275: Laden, Speichern, Umbenennen, Löschen
TXT_OWN_RENAME_TITLE = 276
TXT_OWN_RENAME = 277       # the name page's prompt, "... Platz %d ..."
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
STOCK_TEXT_OVERRIDES = frozenset((131, 132, 133, 134, 211, 212, 213, 214, 215, 216, 218, 219, 220, 285, 335, 336, 377, 531, 583))
# (377 and 531: the dead online buttons, grey since 2026-12-05)
TXT_BACK = 124
TXT_200CC_LOCKED = 0x152   # 338: greyed-out "200 cc"
TXT_PH_TRANSFER = 377      # the result list's "Phantom Kart übertragen" (online, dead): grey
TXT_PH_LOAD = 531          # the time trial browser's "Lade Phantom Kart" (online, dead): grey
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
TXT_PHYS_OFF = 0xDE        # 222: "Aus" ("An" is the next id), the switch on the pause page
TXT_BACK_OPTIONS = 0xD9    # 217: the options menu's own "Zurück"
# The options menu (patch 1.11, the user asked on 2026-11-28): one white line per setting, under
# two orange group headings. The stock items stay: 0 heading music (text 211, now the heading
# "Ton und Bild"), 1 its value (212, now "Musik: %d %%"), 2 heading effects (213, now empty),
# 3 its value (214), 4 "Auflösung wählen", 5 heading quality (216, now the heading "Spiel"),
# 6 its value (218..220, now "Qualität: ..."). The patch adds 7 "Alles freigeschaltet",
# 8 "60-FPS-Fahrphysik", 9 "V1.1-Daten" and 10 "Zurück".
OPTIONS_Y_STOCK = (160, 200, 250, 290, 350, 410, 450)
OPTIONS_Y = (112, 148, 148, 182, 216, 300, 250)
OPTIONS_Y_SWITCHES = (336, 370, 404, 438)
OPTIONS_Y_BACK = 490
OPTIONS_ITEM_UNLOCK, OPTIONS_ITEM_PHYS, OPTIONS_ITEM_V11, OPTIONS_ITEM_UPD, OPTIONS_ITEM_BACK = 7, 8, 9, 10, 11
# Two columns (1.12): the items show the values only, centred at 400 + OPTIONS_X_VALUES; labels
# behind "Zurück" (items 12..19) the names, right-aligned up to 800 + OPTIONS_X_NAMES
OPTIONS_X_NAMES, OPTIONS_X_VALUES = -410.0, 155.0   # wider than the tuning pages: "60 FPS driving physics", "An (Neustart)"
OPTIONS_NAMED = (1, 3, 4, 6, OPTIONS_ITEM_UNLOCK, OPTIONS_ITEM_PHYS, OPTIONS_ITEM_V11, OPTIONS_ITEM_UPD)
OPTIONS_ITEM_NAMES = OPTIONS_ITEM_BACK + 1
TXT_OPT_NAMES = 701                 # 701..708 the names, 709..716 the same in orange (selected)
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

# More karts in a race (issue #16, test builds only: patch_200cc.py --karts N). The game has room
# for 7 karts (arrays of 7 in GameParameters and GameMK2, see .claude/notes/mhk2-more-opponents.md).
# A kart number of 7 and up drives as a copy of a slot of the game: kart_slot() in model.py.
KARTS_STOCK = 7
KARTS_MAX = 50                      # the physics world's pool of 50 vehicles (RwPhysics::Init, 0x468EA0);
                                    # user, 2026-12-06: 50 is enough, no bigger pool
# GameMK2's planners [7] at +E8h move to the planner array of KARTS_MAX. The array and the fields
# below live in a writable section of their own behind the code (KART_SECTION, only in --karts
# builds); the code reaches them by the labels "km_planners", "km_humans", "km_veh", "km_veh_n".
KART_SECTION = b".mod200d"
KART_SECTION_SIZE = 0x1000
KART_MEM = (("km_planners", 4 * KARTS_MAX),     # GameMK2's planners
            ("km_humans", 4),             # the race's human players (GameMK2+3Ch), set at the race start
            ("km_veh", 4),                # test aid: the crash logger is installed (1)
            ("km_veh_n", 4))              # ... and how many exceptions it wrote to log.txt
assert sum(size for _, size in KART_MEM) <= KART_SECTION_SIZE and KARTS_MAX <= 127
LOG_PRINTF = 0x0044B2B0             # cdecl printf into log.txt
KART_VEH_MAX = 6
GAMEMK2_HUMANS = 0x3C
GP_SLOT_CHAR = 0x58                 # GameParameters: the character of each of the 7 slots
GP_RANK_KART = 0x1A8                # GameParameters: the kart of each of the 7 ranks at the race end
CAR_KART_NUMBER = 0x304
RACE_KART_AT_RANK = 0x00437A80      # thiscall (rank): the kart number at this rank
RACE_END_RANKS_BACK = 0x0040765E    # behind the game's loop over the 7 ranks
PLAYER_FLAGS_GET = 0x004018D0       # the object of the human players' input; +48h one byte per kart
