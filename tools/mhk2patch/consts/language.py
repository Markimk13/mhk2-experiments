"""The language of the texts (1.14): the files, the setting, the game's loader of texts."""
from .challenges import DAILY_ENTRY, TP_SET
from .menu import STOCK_TEXT_IDS, STOCK_TEXT_OVERRIDES

# The language of the texts (1.14, payload/language.py): a file per language, data\MK2\text-<two letters>.csv. A language's number: both letters,
# the first in the high byte. In settings.dat behind the settings of the two players: the number, the marker in the high word; without it
# the language of Windows.
LANG_EN = 0x656E                    # "en"
LANG_MARK = TP_SET + 4
LANG_MAGIC = 0x474C                 # "LG"
assert LANG_MARK + 4 <= DAILY_ENTRY + 0xB4
LANG_PASSES = 3
LANG_PROBE = 203                    # the menu's button "Einstellungen": tells the language of the game's data
TEXT_LOAD, TEXT_PARSE = 0x004918C0, 0x00491480      # TextManager::Load(const char* file): text.csv, then the loop over text-NN.csv; one file of it
TEXT_CLEAR = 0x004916E0             # empties the map of texts at ecx+4
TEXT_FIND, TEXT_NEXT, TEXT_ERASE = 0x00490B60, 0x0043B410, 0x00491030      # map<int, string>::lower_bound (end: none), ++iterator, erase
FILE_EXISTS = 0x00453520            # bool FileManager::Exists(const char* file)
STR_TEXT_CSV = 0x005968EC           # "<PP>\text.csv"
IMP_GETLOCALEINFO, IMP_FINDFIRST, IMP_FINDNEXT, IMP_FINDCLOSE = 0x005951AC, 0x005952B8, 0x005952BC, 0x005952C0
LOCALE_ISO639 = 0x59                # LOCALE_SISO639LANGNAME: "de"
# The game's texts that are no words: "%s" and "%d x %d", an empty text, places on the screen (590, 591), the game's page on the internet
# (592), the messages of the closed online service (540..556). No language file has them.
GAME_NO_TEXT = frozenset((292, 351, 352, 369, 381, 393, 590, 591, 592, *range(540, 547), *range(550, 557)))
TXT_CREDITS = 270                   # one line of the credits per line with this id
# The game's texts in a language file (game_texts.py): a bit per id from LANG_OWN0 on.
LANG_OWN = STOCK_TEXT_IDS - STOCK_TEXT_OVERRIDES - GAME_NO_TEXT
LANG_OWN0 = min(LANG_OWN) & -8
LANG_OWN_N = (max(LANG_OWN) - LANG_OWN0 | 7) + 1
