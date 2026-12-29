"""Which texts of a language are wider than the German and the English one? Those are the ones to look at first in the game.

usage: text_widths.py [language ...] [--over 1.15] [--min 60]        (default: every language of tools/mhk2patch/lang/)

Prints per text its width in units of the screen (800 wide, at the text's own sizes) and by how much it is wider than the wider one of
German and English, the largest first. The widths come from the font in the player's data; the kerning of single pairs is left out.
"""
import argparse
import os
import re
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools")]
import font_accents
from mhk2patch import lang as languages
from mhk2patch.font_letters import LETTERS_HEADING, LETTERS_TEXT
from mhk2patch.game_texts import game_lines
from mhk2patch.kana_glyphs import KANA_GLYPHS
from mhk2patch.star_glyph import STAR_GLYPH
from mhk2patch.texts import text_overrides

SPACING = -3


def font(name, new):
    glyphs, _ = font_accents.load(name)
    widths = {c: font_accents.width(g) + SPACING for c, g in glyphs.items()}
    widths[" "] = 0.5 * sum(w - SPACING + 1 for w in widths.values()) / len(widths)
    return {**widths, **{c: w + SPACING for c, (w, _) in new.items()}, **{c: glyph[0] + SPACING for c, glyph in KANA_GLYPHS.items()}, "*": STAR_GLYPH[0] + SPACING}


def width(text, fonts):
    """The widest line of a text; a placeholder counts as three digits or letters."""
    best, x, scales, heading = 0, 0, [1.0], [False]
    for tag, chars in re.findall("<([^<>]*)>|([^<>]+)", re.sub(r"%[0-9.]*[dsu]", "000", text.replace("%%", "%"))):
        if tag == "br":
            x = 0
        elif tag.startswith("scale "):
            scales.append(scales[-1] * float(tag[6:]))
        elif tag.startswith("font "):
            heading.append("redoutline" in tag)
        elif tag in ("/scale", "/font"):
            (scales if tag == "/scale" else heading).pop()
        x += sum(fonts[heading[-1]].get(c, 20) for c in chars) * scales[-1]
        best = max(best, x)
    return best


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("languages", nargs="*")
    p.add_argument("--over", type=float, default=1.15, help="only texts this many times as wide")
    p.add_argument("--min", type=float, default=60, help="only texts at least this wide")
    args = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    fonts = {False: font("fnt30px_white", LETTERS_TEXT), True: font("fnt30px_redoutline", LETTERS_HEADING)}
    texts = {lang: dict(game_lines(lang)) | dict(text_overrides(lang)) for lang in ("de", "en", *languages.LANGS)}
    for lang in args.languages or languages.LANGS:
        rows = []
        for n, text in texts[lang].items():
            old, w = max(width(texts[o][n], fonts) for o in ("de", "en")), width(text, fonts)
            if w >= args.min and w > old * args.over:
                rows.append((w - old, w, old, n, text))
        print("%s: %d texts" % (lang, len(rows)))
        for more, w, old, n, text in sorted(rows, reverse=True):
            print("  %5d %4d (%4d)  %s   [%s]" % (n, w, old, text[:110], re.sub("<[^<>]*>", " ", texts["de"][n])[:50]))


if __name__ == "__main__":
    main()
