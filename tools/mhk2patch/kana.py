"""The characters of the Japanese texts (1.14): hiragana and katakana, no kanji, in one byte each as the game's fonts want them.

text-ja.csv is written in Shift-JIS, two bytes for a kana, so that it can be read and changed in a text editor. When the game has read the
file, kana_pack (payload/language.py) makes one byte out of each (KANA_CODES). There are more kana than bytes: one with ゛ or ゜ is
two bytes, the kana without it and the mark. The fonts draw such a pair as one glyph (font_find in payload/font_letters.py), so が looks
as it is drawn in the font. A to Z, digits and signs stay as they are.
"""
import unicodedata

SMALL, SIGNS = "ぁぃぅぇぉっゃゅょ", "ー・、。「」"
PLAIN = "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん" + SMALL
katakana = lambda text: "".join(chr(ord(c) + 0x60) for c in text)          # (the same order in Unicode)
MARKS = "゛゜"
# Each has one byte, from 80h on. Free stay the letters of the names that players type: ä ö ü Ä Ö Ü ß é è.
KEPT = "äöüÄÖÜßéè"
BYTES = [b for b in range(0x80, 0x100) if bytes([b]).decode("cp1252", "replace") not in KEPT]
SINGLE = PLAIN + katakana(PLAIN) + SIGNS
KANA_CODES = dict(zip(MARKS + SINGLE, BYTES, strict=False))
assert len(MARKS + SINGLE) <= len(BYTES)
COMBINING = {"\u3099": "゛", "\u309A": "゜"}
# The kana with a mark: (the kana without it, the mark)
VOICED = {c: (parts[0], COMBINING[parts[1]]) for c in map(chr, range(0x3041, 0x30FB))
          if len(parts := unicodedata.normalize("NFD", c)) == 2 and parts[0] in SINGLE and not c in "ゔヷヺ"}
GLYPHS = SINGLE + "".join(VOICED)                  # the order of the glyphs in the fonts
ENCODING = "cp932"                                  # (Windows' Shift-JIS)


def pack(text):
    """The bytes that the game's fonts take for a text (kana_pack mirrors it)."""
    out = bytearray()
    for c in text:
        out += bytes(KANA_CODES[p] for p in VOICED.get(c, (c,))) if ord(c) >= 0x80 else c.encode("ascii")
    return bytes(out)


def unpack(data):
    """The text of such bytes."""
    chars = {code: c for c, code in KANA_CODES.items()}
    text = "".join(chars.get(b) or bytes([b]).decode("cp1252") for b in data)
    for c, parts in VOICED.items():
        text = text.replace("".join(parts), c)
    return text
