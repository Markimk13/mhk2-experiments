"""Checks of the texts of a language: is one too long for the memory the patch or the game has for it, and is a language file
complete and right (file_faults, for translators: patch_200cc.py --check-text)?
"""
import re

from . import kana
from .consts import *
from .font_letters import LETTERS_HEADING, LETTERS_TEXT

# The characters of the fonts: the game's own ones and the letters that the patch adds. The font of the headings has ° instead of < > [ ].
FONT_CHARS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 !$%&/()?+'-.,;:<>[]\""
                 "äöüÄÖÜßåÅéèôâœçÉÎàêëîïùûüÿñúí")
HEADING_CHARS = FONT_CHARS - set("<>[]") | set("ó¡°á") | set(LETTERS_HEADING)
FONT_CHARS |= set(LETTERS_TEXT) | {FONT_STAR}
HEADING_CHARS |= {FONT_STAR}
JAPANESE_CHARS = {c for c in FONT_CHARS if c < "\x80"} | set(kana.GLYPHS)       # (in all fonts; < > [ ] not in the headings)
LINE_MAX = 10000                    # the game reads a line of a file into 2710h bytes


def text_signature(text):
    """What lang_sig (payload/language.py) compares of a text before it takes it: its placeholders in order as one number, and
    whether it has a % that is none (which printf would misread): "50 % der Karts"."""
    code, lone, i = 0, 0, 0
    while i < len(text):
        i += 1
        if text[i - 1] != "%":
            continue
        if text[i:i + 1] == "%":
            i += 1
            continue
        while text[i:i + 1] and text[i] in "#+,-./0123456789":
            i += 1
        letter = text[i:i + 1].lower()
        if "a" <= letter <= "z":
            code = (code * 31 + ord(letter)) & 0xFFFFFFFF
        else:
            lone = 1
    return code, lone


class Texts(dict):
    """The texts by id. It notes which ones are read, so that a fault can name them."""
    def __init__(self, texts):
        super().__init__(texts)
        self.read, self.faults = [], []

    def __getitem__(self, n):
        self.read.append(n)
        return super().__getitem__(n)

    def fits(self, limit, *sizes):
        """Is each size below the limit? If not: a fault with the texts read since the last call."""
        for k, size in enumerate(sizes):
            if size >= limit:
                each = len(self.read) // len(sizes)
                ids = self.read[k * each:(k + 1) * each] if each * len(sizes) == len(self.read) else self.read     # those of this size
                self.faults.append("text %s: %d characters too long" % (", ".join(map(str, dict.fromkeys(ids))), size - limit + 1))
        self.read = []


def in_game(text):
    """A text with a character for each byte that the game has of it: a kana with ゛ is two."""
    return kana.pack(text).decode("cp1252", "replace") if any(c in kana.GLYPHS for c in text) else text


def buffer_faults(texts):
    """What of the patch's texts {id: text} does not fit the memory it is put together in (a list of messages). The sizes are the
    buffers of the payload; a text over one would overwrite what lies behind it."""
    t, name20, time = Texts({n: in_game(text) for n, text in texts.items()}), "x" * 0x1F, "99:99:99"
    fits = t.fits
    widest = (400, 1000, 400, 400, 400, 200, 800, 300)
    kw = max(str(KARTS_MAX - 1), t[TXT_KARTS_RANDOM], key=len)      # the karts (kart_text): a number or "Zufall"
    fits(16, len(kw))                                      # km_kstr
    list_ids = [TXT_FIGL_NAME0 + e for e in range(FIGL_N)] + [TXT_ITML_NAME0 + e for e in range(ITML_N)]
    list_names = [t[n] for n in list_ids]
    fits(0x20, *map(len, list_names))                 # figl_name's and itml_name's buffers; an own name: 15
    fits(0x100, len(t[TXT_OWN_RENAME] % 8), len(t[TXT_OWN_TAKEN]))            # own_prompt
    fits(16, len(t[TXT_OWN_DEFAULT] % 16))                                    # a slot's name (own_save_name)
    fits(0x5C, len(t[TXT_EDIT_CHANGED] % max(list_names, key=len)))          # edit_title_text's frame
    fits(0x5C, len(t[TXT_EDIT_CHANGED_SMALL] % max(list_names, key=len)))
    fits(NAME_WIDE + 1, *(name_width(t[n]) for n in list_ids))
    fits(0x100, *(len(t[n] % ("x" * 15)) for n in (TXT_FIGL_INFO0 + FIGL_N, TXT_ITML_INFO0 + ITML_N)))
    # the lines of "Erweitert": a name of each list, "Riesen (geändert)" (20h bytes each; an own name: 15 characters)
    tune_names = [t[preset_text_id(k)] for k in range(len(TUNE_PRESETS))]
    list_name, tune_name = (max((t[TXT_CHG_CHANGED] % n for n in names), key=len) for names in (list_names, tune_names))
    fits(0x20, *map(len, tune_names + [t[TXT_PICK_CHANGED]]))
    resets = [t[TXT_ERW_V_LAPS] % LAPS_MAX] + [t[TXT_ERW_V_RESET0 + k] % (t[TXT_ITEMS_SECS + 1] % (9, 5)) for k in range(len(RESET_ROWS))]
    fits(0x20, *(len(t[n]) for n in (TXT_RESET_STD, TXT_RESET_NOW)))
    erw_opp = max([", ".join((t[TXT_ERW_V_TEMPO] % -100, t[TXT_ERW_V_NEW] % 49, t[TXT_ERW_V_SIZE] % 400, t[TXT_ERW_V_KARTS] % kw,
                              t[TXT_ERW_V_START], t[TXT_ERW_V_ROUTES])),
                   ", ".join((t[TXT_ERW_V_KARTS] % kw, t[TXT_ERW_V_START], t[TXT_ERW_V_ROUTES], list_name))], key=len)
    erw_items = max([", ".join((t[TXT_ERW_V_SPECIAL] % 100, *(t[n] % ITEMS_ALL_ROW[1] for n in TXT_ITEMS_ALL_V),
                                t[TXT_ERW_V_BOX] % (t[TXT_ITEMS_SECS + 1] % (4, 5)))),
                     t[TXT_ERW_V_BOX] % (t[TXT_ITEMS_SECS + 1] % (4, 5)) + ", " + list_name], key=len)
    fits(OPP_TEXT_BUF, len(erw_opp) + 5)      # (erw_add writes 4 bytes)
    fits(OPP_TEXT_BUF, len(erw_items) + 5)
    erw_lines = [t[TXT_ERW_PART0 + k] % part
                 for k, part in enumerate((tune_name, erw_opp, erw_items))] + [t[TXT_ERW_PART_RESET] % ", ".join(resets)]
    fits(OPP_TEXT_BUF, len(", ".join(resets)) + 5)
    fits(OPP_TEXT_BUF, *(len(t[n]) for n in (TXT_OPP_TAB, TXT_ITEMS_TAB)))      # (erw_row_*)
    # a small name: in the lists (0A0h bytes), in its row (tune_text_named: 60h; the row itself 80h)
    fits(0xA0, len(t[TXT_PICK_SMALL + 1] % name20))
    fits(0x60, len(t[TXT_ROW_NAME_SMALL] % name20))
    fits(0x80, *(len(t[n] % (t[TXT_ROW_NAME_SMALL] % name20)) for n in (TXT_TUNE_PRESET, TXT_PERCHAR_ROW + 1, TXT_PERITEM_ROW + 1)))
    erw_last = max((t[n] for n in (TXT_ERW_NONE, TXT_ERW_NO_COUNT)), key=len)       # (never with "Strecke")
    fits(CHAMP_LINE_BUF, *(len(t[TXT_CHAMP_OPP_SMALL] % "<br>".join(lines)) for lines in (erw_lines, erw_lines[:3] + [erw_last])))
    # "Riesen (geändert)" (figl_row_name and so on: 20h bytes), a changed value (chg_fact: 40h)
    fits(0x20, *(len(t[TXT_CHG_CHANGED] % n) for n in list_names + tune_names))
    fits(0x40, *(len(t[n]) + 10 for n in range(TXT_CHG_TUNE0, TXT_CHG_LAST + 1)))
    # a row of "Fahrer" (tune_text: the name into 20h bytes, the row into 40h)
    chars = [t[TXT_CH_CHAR0 + k] for k in range(CHARS)]
    fits(0x20, *map(len, chars))
    name = max(chars, key=len)
    fits(0x40, len(t[TXT_CHAR_TEMPO] % (name, -100)))
    fits(0x40, len(t[TXT_CHAR_SIZE] % (name, SIZE_STEPS[-1])))
    fits(0x20, len(t[TXT_SIZE_DU_NAME]))
    fits(0x40, *(len(t[n] % name) for n in (TXT_CHAR_TEMPO_STD, TXT_CHAR_TEMPO_AUTO, TXT_CHAR_SMART, TXT_CHAR_SMART + 1, TXT_CHAR_STR_SAME)))
    # the lists of tuning values (values_text_id), all eight in one
    all_values = "<br>".join(t[TXT_CHG_TUNE0 + k].replace("%d.%02d", "4.00%%") % (() if not k else widest[k]) for k in range(PRESET_VALUES)).replace("4.00%", "4.00") + ",<br>"
    fits(0x200, len(all_values))
    fits(OWN_VALUES_BUF, len(t[TXT_OWN_VALUES] % all_values))
    fits(0x100, *(len(t[n] % (999, 999)) + len(t[TXT_TOP] % 999) for n in TXT_LIMIT + (TXT_LIMIT_LOW, TXT_LIMIT_OVER)))
    pause = PAUSE_FRAME - 0x180                              # the pause page's text at +180h
    fits(pause, *(len(t[n] % name20) + len(t[TXT_PAUSE_PHYS]) + len(t[TXT_PAUSE_TOP] % 999) + len(t[TXT_PAUSE_LINES_SMALL] % "<br>".join(erw_lines[1:])) for n in (TXT_PAUSE_CLASS, TXT_PAUSE_PRESET)))
    fits(0x80, *(len(t[TXT_CH_ROW0 + k] % name20) for k in range(2 * CH_ROWS)))
    fits(0x20, len(t[TXT_CH_MIX] % 64))
    fits(0x80, *(len(t[TXT_CH_ROW_MODE] % t[TXT_CH_MODE0 + k]) for k in range(2)))
    fits(0x40, *(len(t[TXT_CH_MODE0 + k]) for k in range(2)))
    fits(0x80, *(len(t[k] % name20) for k in (TXT_CH_OFFER, TXT_CH_OFFER_ON)))
    fits(0x80, *(len(t[TXT_CH_ROW_CHANCE] % t[TXT_CH_CHANCE0 + k]) for k in range(CH_CHANCES)))
    fits(0x40, *(len(t[TXT_CH_CHANCE0 + k]) for k in range(CH_CHANCES)))
    known = 64 + 2 + 0x1F                                                    # (km_lvname, ", ", a preset: known_line)
    fits(0xA0, known)
    fits(0x180, len(t[TXT_CH_KNOWN]) + known + len("<color 255 255 255 255>99:99:99</color>" + medal_stars(0)))
    fits(0x180, len(t[TXT_CH_KNOWN_NONE]) + known)
    fits(0x200, len(t[TXT_CH_VALUES] % all_values) + max(len(t[TXT_CH_TOP] % 999), len(t[TXT_CH_TOP_TWO] % (999, 999))))
    fits(0x200, len(t[TXT_CH_MEDALS] % ((time,) * 3)))
    tags = ("<color %s>" % max(CH_MEDAL_COLORS, key=len), medal_stars(0) + "</color>")      # ch_tags around a best time
    pause_head = max(len(t[TXT_CH_P_NAME] % ("x" * 64, name20)), len(t[TXT_CH_P_DAILY] % (t[TXT_CHL_NAME_DAILY] % 99999, 31, 12, 30000, name20))) + len(t[TXT_PAUSE_TOP] % 999)
    fits(pause, pause_head + max(len(t[TXT_CH_P_BEST] % (tags[0], time, tags[1])), len(t[TXT_CH_P_BEST_NONE])) + len(t[TXT_CH_P_MEDALS] % ((time,) * 3)))
    fits(pause, pause_head + len(t[TXT_TP_P_HEAD] % (1, 9, 59)))
    fits(0x100, *(len(t[n] % (tags[0], time, tags[1])) for n in (TXT_CH_BEST, TXT_CH_BEST_ANY)))
    row = 0x48                                                # a record's text of the time; the stars have 28h, the preset 40h (challenge_rows)
    fits(0x40, len(t[TXT_LV_NAME] % (6, 8)))                                  # (R_NAME of a record)
    fits(0x180, len(t[TXT_LV_ROW] % (tags[0], "x" * 0x3F, tags[1])), len(t[TXT_CHL_ROW] % (tags[0], 99999, tags[1])))
    fits(0x180, len(t[TXT_CHL_CELL]) + len(tags[0]) + len(tags[1]) + row)
    fits(row, len(t[TXT_CHL_TIME] % (tags[0], time, "</color>")), len(t[TXT_LV_LOCKED]))
    fits(0x28, len(t[TXT_CHL_TIME] % (tags[0], tags[1][1:], "")))
    fits(0x40, len(t[TXT_CHL_DAY] % (name20, 31, 12, 99)))
    fits(0x40, *(len(t[TXT_WK_DAY0 + k] % (31, 12)) for k in range(WK_DAYS)))       # the rows of a week
    fits(0x40, len(t[TXT_WK_DAYS] % WK_DAYS), len(t[TXT_WK_HIDDEN]))
    fits(row, len(t[TXT_WK_TIME] % (999, 59, 99)))
    fits(0x40, len(t[TXT_LV_NAME_MONTH] % (12, 2099, 3, 8) + t[TXT_CHL_NAME_ALSO] % 99999))
    fits(0xF0, *(len(t[n].replace("%s", time)) for n in range(TXT_TP_POINTS, TXT_TP_P_HEAD) if n in t))
    fits(0x100, *(len(t[n]) for n in (TXT_CH_R_NEW, TXT_CH_R_NEW_HEAD, TXT_CH_R_WON, TXT_CH_R_WON + 1, TXT_TP_R_LOST, TXT_TP_R_TIE, TXT_TP_R_TIE + 1, *range(TXT_CH_R_GOLD, TXT_CH_R_NONE + 1), *range(TXT_CH_R_NAME, TXT_CH_R_NAME + 4), *range(TXT_CH_R_MEDAL, TXT_CH_R_MEDAL + 3))),
         *(len(t[TXT_CH_R_LACK + k].replace("%d", "9999")) for k in range(3)), len(t[TXT_CH_R_TIME_NEW] % time), *(len(t[TXT_CH_R_TIME_MEDAL + k] % time) for k in range(3)), *(len(t[TXT_CH_R_STARS + k]) for k in range(3)), *(len(t[TXT_TP_R_NEW_TRAPS] % t[TXT_TRAPS_SET + k]) for k in (0, 1)))
    fits(0x7C, len(t[TXT_CH_R_WON + 1]), *(len(t[TXT_TP_FIN_WON + k]) for k in range(3)))          # (race_hud)
    fits(0x180, len(t[TXT_TP_ASK]))
    fits(0xF0, len(t[TXT_TP_TIME_WIN] % (1, time)))
    fits(0x80, *(len(t[n]) + CH_START_SIZE for n in TXT_CH_START))        # (race_hud)
    fits(0x40, len(t[TXT_CH_RANDOM_NAME]))
    fits(0x200, *(len(t[n] % ((-2147483648,) * k)) for n, k in ((TXT_RS_TT, 3), (TXT_RS_RACE, 6))))
    big = 99999999
    fits(ST_TEXT_BUF, len(t[TXT_ST_L1] % ((big,) * 5 + (name20,) + (big,) * 3)))
    fits(ST_TEXT_BUF, *(len(t[n] % ((big,) * k)) for n, k in ((TXT_ST_L2, 9), (TXT_ST_L3, 6))))
    fits(0x100, len(t[TXT_ACH_DESCF] % max((t[TXT_ACH_DESC0 + k] for k in range(len(ACHIEVEMENTS))), key=len)))
    names = ", ".join(t[preset_text_id(k)] for k in PRESETS_OWN)
    fits(ACH_NAMES_SIZE, len(names))
    fits(ACH_FRAME_TEXT, len(t[TXT_ACH_PRESETS] % (99, names)))
    fits(0x100, *(len(t[TXT_ACH_ROW] % ("255 255 255 255", t[TXT_ACH_NAME0 + k])) for k in range(len(ACHIEVEMENTS))))
    fits(0x200, len(t[TXT_CH_DRAW_SEED].replace("%u", "%d").replace("%03u", "%03d") % (899, 999)))
    fits(0x200, len(t[TXT_CH_DRAW_DATE] % (31, 12, 30000)))
    return t.faults


def encoding(data):
    """(the encoding of a language file, its fault or None): the line "# encoding: windows-1250", or else windows-1252. The game skips
    the line and has one byte per character in any case, so only the one-byte Windows encodings are possible, and Shift-JIS for the kana
    of text-ja.csv (kana.py)."""
    found = re.search(rb"^#[ \t]*encoding:[ \t]*([^\r\n]*?)[ \t]*\r?$", data, re.I | re.M)
    name = found[1].decode("ascii", "replace").lower() if found else "windows-1252"
    if re.fullmatch("windows-125[0-8]", name):
        return name.replace("windows-", "cp"), None
    if name in ("shift_jis", "shift-jis", "windows-932"):
        return kana.ENCODING, None
    return "cp1252", "encoding %s: only windows-1250 to windows-1258 are possible, and shift_jis for text-ja.csv" % name


def read_texts(data):
    """The texts of a language file as the game reads them: {id: its lines}, and the faults of the file itself."""
    code, fault = encoding(data)
    texts, faults = {}, [fault] if fault else []
    if data[:3] == b"\xEF\xBB\xBF":
        faults.append("saved as UTF-8: save it as ANSI (Windows-1252)")
    for no, line in enumerate(re.split(b"[\r\n]+", data), 1):
        found = re.match(rb"\s*(\d+)[^;]*;(.*)", line)
        if line[:1] == b"#" or not line.strip():
            continue
        if not found:
            faults.append("line %d: no \"number;text\"" % no)
            continue
        if len(line) >= LINE_MAX:
            faults.append("line %d: longer than %d characters" % (no, LINE_MAX - 1))
        text = re.match(r'(?:""|"(?:[^"]|"")*(?:"|$)|[^";])*', found[2].decode(code, "replace"))[0]
        texts.setdefault(int(found[1]), []).append(re.sub('"("?)', r"\1", text))
    return texts, faults


def tags(text):
    """The tags of a text that change its look or hold a place. Left out: <br>, and the sizes (a translator may make a long text smaller)."""
    return [tag for tag in re.findall("<[^<>]*>", text) if tag != "<br>" and not re.match("</?scale", tag)]


def file_faults(data, english):
    """What is wrong with a language file (its bytes); english: the bytes of text-en.csv, which has every text."""
    texts, faults = read_texts(data)
    japanese = encoding(data)[0] == kana.ENCODING
    known = read_texts(english)[0]
    faults += ["text %d: missing" % n for n in sorted(known.keys() - texts.keys())]
    faults += ["text %d: the game has no such text" % n for n in sorted(texts.keys() - known.keys())]
    for n in sorted(texts.keys() & known.keys() - {TXT_CREDITS}):
        text, model = texts[n][-1], known[n][-1]
        if len(texts[n]) > 1:
            faults.append("text %d: there twice" % n)
        (code, lone), (model_code, model_lone) = text_signature(text), text_signature(model)
        if code != model_code or lone > model_lone:
            faults.append("text %d: other placeholders than the English text (%%d, %%s, their order; a percent sign is %%%%)" % n)
        if len(tags(text)) != len(tags(model)):
            faults.append("text %d: other tags than the English text (<...>)" % n)
        if text.count("<scale ") != text.count("</scale>"):
            faults.append("text %d: a <scale ...> without its </scale>, or the other way round" % n)
    for n, lines in sorted(texts.items()):
        for text in lines:
            chars = HEADING_CHARS if "_redoutline>" in text else FONT_CHARS
            if japanese:
                chars = JAPANESE_CHARS & chars | set(kana.GLYPHS)
            missing = sorted(set(re.sub("<[^<>]*>", "", text)) - chars)
            if missing:
                faults.append("text %d: the game's font has no %s" % (n, " ".join(missing)))
    if not faults:
        faults = buffer_faults({n: lines[-1] for n, lines in texts.items()})
    return faults
