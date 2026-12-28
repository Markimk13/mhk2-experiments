"""The text files of a build in a test game: a file per language since 1.14 (text-de.csv, text-en.csv), text-20.csv before.
A new exe reads only the first, an old one only the second, so both can lie in the same folder.

The language of a test game is the setting in its settings.dat: language() for every test (ghosttest.restore puts it in), "de" except in
the folder game_en (the English game data); MHK2_LANG=de|en picks the other one."""
import glob
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
import mhk2patch.consts as K
from mhk2patch.text_check import read_texts


def language(game=""):
    """The language the tests run in."""
    return os.environ.get("MHK2_LANG") or ("en" if os.path.basename(os.path.normpath(game or os.environ.get("MHK2_GAME", ""))) == "game_en" else "de")


def set_language(settings, lang=None):
    """Write the setting "Sprache" into a settings.dat."""
    lang = lang or language(os.path.dirname(settings))
    with open(settings, "r+b") as f:
        f.seek(K.LANG_MARK - 4)
        f.write(struct.pack("<I", K.LANG_MAGIC << 16 | ord(lang[0]) << 8 | ord(lang[1])))


def files(folder):
    """The text files of a build or a game folder."""
    return sorted(glob.glob(os.path.join(folder, "data", "MK2", "text-*.csv")))


def install(build, game):
    """Copy the build's text files into the game folder. Returns what was there, for restore()."""
    assert files(build), "%s has no text files" % build
    kept = {}
    for path in files(build):
        there = os.path.join(game, "data", "MK2", os.path.basename(path))
        kept[there] = open(there, "rb").read() if os.path.exists(there) else None
        with open(path, "rb") as f, open(there, "wb") as g:
            g.write(f.read())
    return kept


def restore(kept):
    """Put the game folder's text files back."""
    for path, data in kept.items():
        if data is None:
            os.remove(path)
        else:
            with open(path, "wb") as f:
                f.write(data)


def path_of(folder, lang=None):
    """A build's or game folder's file with the texts of a language."""
    path = os.path.join(folder, "data", "MK2", "text-%s.csv" % (lang or language()))
    return path if os.path.exists(path) else os.path.join(folder, "data", "MK2", "text-20.csv")


def read(folder, lang=None):
    """The texts of a build or a game folder in a language: {id: text} (the first line of an id)."""
    with open(path_of(folder, lang), "rb") as f:
        return {n: lines[0] for n, lines in read_texts(f.read())[0].items()}
