"""The other languages of the texts (1.14, #45), a module for each: sv, fr, it, es, ja. German and English are in texts.py and game_texts.py.

A module has
    TEXTS   the patch's texts, with the keys and the shape of TEXTS["en"] in texts.py
    GAME    the game's own texts in our own words, with the ids of GAME_TEXTS["en"] in game_texts.py
    ROLES   the headings of the credits, as CREDIT_ROLES["en"]
    END     the last line of the credits

A new text of the patch: add it to German and English, then to each module here. Until then the language shows the English one, and
test_language.py names it (missing). The words are translated from the patch's own English texts, never taken from a text file of the game.
A new language: a module here, its two letters in LANGS. Every text needs only characters that the fonts have (text_check.FONT_CHARS);
Japanese is in kana (kana.py), its file in Shift-JIS.
"""
import re
from importlib import import_module

LANGS = ("es", "fr", "it", "sv", "ja")              # (in the order of the row "Sprache": their own names Español, Français, Italiano, Svenska; another script last, menu rule 22)
ENCODINGS = {"ja": "shift_jis"}                     # of the files; the others: windows-1252
SPACE_BEFORE_COLON = ("fr",)                        # "Tempo : 100 %"
MODULES = {code: import_module("." + code, __name__) for code in LANGS}


def spaced(lang, text):
    """The text with the space that the language has before a colon; not in a time (1:23). Japanese: with one behind 、 and 。, whose glyphs have none."""
    if lang == "ja":
        return re.sub(r"(?<=[、。])(?=[^ <、。)]|<color)", " ", text)
    return re.sub(r"(?<=[^\s:]):(?=[ <]|$)", " :", text) if lang in SPACE_BEFORE_COLON else text


def filled(own, model):
    """A text, a tuple or a dict of texts in the shape of the English one; what is not there is English."""
    if isinstance(model, dict):
        return {key: filled(own[key], text) if key in own else text for key, text in model.items()}
    if isinstance(model, tuple):
        return tuple(filled(own[k], text) if k < len(own) else text for k, text in enumerate(model))
    return own


def missing(own, model, name=""):
    """The names of the texts that a language does not have, and of those that English does not have."""
    if isinstance(model, dict):
        return [found for key in {**model, **own} for found in (
            ["%s%s" % (name, key)] if key not in own or key not in model else missing(own[key], model[key], "%s%s." % (name, key)))]
    if isinstance(model, tuple):
        if not isinstance(own, tuple) or len(own) != len(model):
            return ["%s (%d texts)" % (name.rstrip("."), len(model))]
        return [found for k, text in enumerate(model) for found in missing(own[k], text, "%s%d." % (name, k))]
    return [] if isinstance(own, str) else [name.rstrip(".")]
