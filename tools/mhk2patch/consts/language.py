"""The language of the texts (1.14): the files, the setting, the game's loader of texts."""
from .challenges import DAILY_ENTRY, TP_SET
from .extras import ACH_MIX
from .menu import STOCK_TEXT_IDS, STOCK_TEXT_OVERRIDES

# The language of the texts (1.14, payload/language.py): a file per language, data\MK2\text-<two letters>.csv. A language's number: both letters,
# the first in the high byte. In settings.dat behind the settings of the two players: the number, the marker in the high word; without it
# the language of Windows.
LANG_DE, LANG_EN, LANG_JA = 0x6465, 0x656E, 0x6A61    # "de", "en", "ja"
LANG_MARK = TP_SET + 4
LANG_MAGIC = 0x474C                 # "LG"
assert LANG_MARK + 4 <= ACH_MIX and ACH_MIX < DAILY_ENTRY + 0xB4
LANG_PASSES = 3
LANG_KEY = 0x40                     # the text by which the row "Sprache" sorts a language (lang_key)
LANG_PROBE = 203                    # the menu's button "Einstellungen": tells the language of the game's data
TEXT_LOAD, TEXT_PARSE = 0x004918C0, 0x00491480      # TextManager::Load(const char* file): text.csv, then the loop over text-NN.csv; one file of it
TEXT_CLEAR = 0x004916E0             # empties the map of texts at ecx+4
TEXT_FIND, TEXT_NEXT, TEXT_ERASE = 0x00490B60, 0x0043B410, 0x00491030      # map<int, string>::lower_bound (end: none), ++iterator, erase
FILE_EXISTS = 0x00453520            # bool FileManager::Exists(const char* file)
STR_TEXT_CSV = 0x005968EC           # "<PP>\text.csv"
IMP_GETLOCALEINFO, IMP_FINDFIRST, IMP_FINDNEXT, IMP_FINDCLOSE = 0x005951AC, 0x005952B8, 0x005952BC, 0x005952C0
IMP_LSTRCMPI = 0x00595238
LOCALE_ISO639 = 0x59                # LOCALE_SISO639LANGNAME: "de"
# The game's texts that are no words: "%s" and "%d x %d", an empty text, places on the screen (590, 591), the game's page on the internet
# (592), the messages of the closed online service (540..556). No language file has them.
GAME_NO_TEXT = frozenset((292, 351, 352, 369, 381, 393, 590, 591, 592, *range(540, 547), *range(550, 557)))
TXT_CREDITS = 270                   # one line of the credits per line with this id
# The game's texts in a language file (game_texts.py): a bit per id from LANG_OWN0 on.
LANG_OWN = STOCK_TEXT_IDS - STOCK_TEXT_OVERRIDES - GAME_NO_TEXT
LANG_OWN0 = min(LANG_OWN) & -8
LANG_OWN_N = (max(LANG_OWN) - LANG_OWN0 | 7) + 1
# The game's fonts and the letters that the patch adds (font_letters.py, payload/font_letters.py). A font: the characters in their order (a string),
# a vector of glyphs (?, x, y, width, height: floats, of the picture and then of the texture), the width of a space.
FONT_SCAN, FONT_SCAN_CALL = 0x0048B1F0, 0x0048C1B5     # finds the glyphs in the font's picture; its call in the loader of a font
FONT_PACK, FONT_PACK_CALL = 0x00489EF0, 0x0048C242     # puts them into a texture and computes the space
FONT_CHARSET, FONT_RECTS, FONT_SPACE, FONT_GLYPH_SIZE = 0x3C, 0x5C, 0x78, 0x14
FONT_GLYPHS = 111                                      # the menu's fonts and that of the headings (ü is twice in their lists); each has another last character
FONT_HEIGHT = 50                                       # of their pictures; the small font of the debug display has the same list of characters
FONT_LAST_TEXT, FONT_LAST_HEADING = 0xED, 0xE1         # í, á
FONT_GAP = 8                                           # empty columns between two new glyphs; the game needs three
FONT_WIDTH, FONT_WIDTH_CALLS = 0x0048A2B0, (0x0048C997, 0x0048E449)      # how wide a character is; its calls: for the width of a text, to draw it (edi = the character's place in the text)
FONT_FIND, FONT_FIND_CALLS = 0x004947B0, (0x0048A2D3, 0x0048A33D, 0x0048A3CD)     # string::find(char, from): a character's place in the font's list, for its width, its texture, its size
FONT_SPACING = 0x7C
FONT_STAR = "*"                                         # the star of the medals, the last one of the list; no text of the game has this character


def medal_stars(k):
    """What stands behind medal k (0 gold .. 2 bronze), its name or its time, in its colour: three, two, one star."""
    return " " + FONT_STAR * (3 - k)


FONT_KANA = 1                                          # stands for each kana in the list of a font that has them, at its end
FONT_H, FONT_H_ROW, FONT_H_COLUMNS = 7, 28, (1, 6, 9)  # the H: its place in the list; where it has the colours of the outline, of the letter, of its darker side
FONT_ONE, FONT_SPACE_SCALE = 0x00595EA0, 0x00596000    # 1.0, the space as a part of the mean width of the glyphs
