"""The language files (data\\MK2\\text-de.csv, text-en.csv): the patch's texts and, in the patch's own wording, the game's own ones.

The wording is the patch's own, not that of the game's text.csv. Where the game's data is in the language chosen, the
game keeps its original texts (lang_filter in payload/language.py) and these stay unused; they are for the other case: English
menus on the German data, German menus on the English data. Each language has the same keys.

GAME_TEXTS: the words of a text id; GAME_LOOKS: the tags around them, the same in every language. What is no text
(GAME_NO_TEXT) stays the game's.
"""
import re

from . import lang as languages
from .consts import *
from .texts import TEXTS, text_overrides

TITLE = "<font 30px_redoutline>%s</font>"
HEAD = "<font 30px_redoutline><scale 0.5>%s</scale></font>"
GAME_LOOKS = {
    "<scale 0.75>%s</scale>": (100, 101),
    "<scale 0.5>%s</scale>": (102, 103, 104),
    "<scale 1.5>%s</scale>": (110,),
    "<font countdown>%s</font>": (120, 121, 122, 123),
    TITLE: (130, 200, 210, 230, 280, 281, 284, 290, 300, 301, 302, 320, 330, 331, 350, 358, 359, 360, 370, 390, 500, 501,
            510, 520, 521, 530, 534, 567, 568),
    HEAD: (371, 372, 373, 374, 375, 379, 380, 394, 533),
    "<scale 2>%s</scale>": tuple(range(140, 148)),
    "<font 30px_redoutline><scale 2.0>%s</scale></font>": tuple(range(560, 567)),
}
GAME_TEXTS = {
    "de": {
        # the race and its pause page
        100: "Runde %d/3", 101: "Position %d", 102: "Zeit", 103: "Runde", 104: "Bestzeit", 110: "Falsche Richtung!",
        120: "GO", 121: "1", 122: "2", 123: "3",
        130: "Pause", 135: "Weiterfahren", 136: "Neustart", 137: "Rennen beenden",
        147: "Gewonnen!!!",
        # the main menu, the settings, the question at the end
        200: "Hauptmenü", 201: "Rennmodus", 202: "Bestzeiten", 203: "Einstellungen", 204: "Credits", 205: "Beenden",
        210: "Einstellungen", 217: "Zurück",
        230: "Möchtest Du das Spiel beenden?", 231: "Ja, beenden", 232: "Nein, weiterspielen",
        # race mode, resolution, driver, track, class, championship
        280: "Rennmodus", 281: "Ein Spieler", 282: "Zeitfahren", 283: "Meisterschaft", 284: "Zwei Spieler", 286: "Meisterschaft",
        287: "Zurück", 290: "Auflösung", 291: "Zurück",
        300: "Fahrer wählen", 301: "Spieler 1", 302: "Spieler 2", 303: "OK", 304: "Zurück",
        310: "Moorhuhn", 311: "Lesshuhn", 312: "Moorfrosch", 313: "Pumpkin", 314: "Schneemann", 315: "Kröt", 316: "Hank",
        320: "Strecke wählen", 321: "Bestzeiten", 322: "Rennen starten", 323: "Zurück",
        330: "Leistungsklasse", 331: "Leistungsklasse wählen", 332: "50 cc", 333: "100 cc", 334: "150 cc",
        340: "BEISPIEL", 341: "Zurück", 350: "Meisterschaft wählen", 353: "Meisterschaft starten", 354: "Zurück",
        400: "Moorhuhn X", 402: "Insel", 403: "Ägypten", 404: "Fabrik", 405: "Bergwerk", 406: "Burg", 407: "Sumpf",
        480: "Eigene Auswahl", 481: "Zufall", 482: "Meisterschaft 1", 483: "Meisterschaft 2",
        # the results
        358: "Spieler 1", 359: "Spieler 2", 360: "Ergebnis", 361: "Runde 1: %s", 362: "Runde 2: %s", 363: "Runde 3: %s",
        364: "Gesamt: %s", 367: "Weiter", 368: "Sieger",
        370: "Bestzeiten", 371: "Spieler", 372: "Gesamt", 373: "Fahrer", 374: "Phantom Kart", 375: "NEU", 376: "Rennen wiederholen",
        378: "Hauptmenü", 379: "Beste Runde", 380: "Platz", 382: "PHANTOM KART", 383: "NEU",
        390: "Ergebnis der Strecke", 391: "Rennen wiederholen", 392: "Weiter", 394: "Beste Runde",
        500: "Zwischenstand", 501: "Endstand", 502: "Nächste Strecke", 503: "Hauptmenü", 504: "Weiter",
        # the highscores
        510: "Neue Bestzeit", 511: "Du hast eine neue Bestzeit!<br>Wie heißt Du?",
        512: "Neue Bestzeit für Spieler 1!<br>Wie heißt Du?", 513: "Neue Bestzeit für Spieler 2!<br>Wie heißt Du?", 514: "Weiter",
        520: "Bestzeiten", 521: "Bestzeiten wählen", 522: "Zeitfahren", 523: "Meisterschaft", 524: "Zurück",
        530: "Bestzeiten<br>Zeitfahren", 531: "Lade Phantom Kart", 532: "Zurück", 533: "Punkte", 534: "Bestzeiten<br>Meisterschaft",
        # the end of a championship
        569: "Weiter",
        570: "So gut fährt hier sonst keiner!", 571: "Ganz stark gefahren!", 572: "Super!", 573: "Das war ordentlich!",
        574: "Da geht noch mehr!", 575: "Bist Du unterwegs eingeschlafen?", 576: "Reden wir nicht darüber...",
    },
    "en": {
        100: "Lap %d/3", 101: "Position %d", 102: "Time", 103: "Lap", 104: "Best time", 110: "Wrong way!",
        120: "GO", 121: "1", 122: "2", 123: "3",
        130: "Pause", 135: "Keep driving", 136: "Restart", 137: "End race",
        147: "You win!!!",
        200: "Main Menu", 201: "Race Mode", 202: "Highscore", 203: "Settings", 204: "Credits", 205: "Quit",
        210: "Settings", 217: "Back",
        230: "Do you want to quit the game?", 231: "Yes, quit", 232: "No, keep playing",
        280: "Race Mode", 281: "One player", 282: "Time Trial", 283: "Championship", 284: "Two players", 286: "Championship",
        287: "Back", 290: "Resolution", 291: "Back",
        300: "Select Driver", 301: "Player 1", 302: "Player 2", 303: "OK", 304: "Back",
        310: "Moorhuhn", 311: "Lesshuhn", 312: "Moorfrosch", 313: "Pumpkin", 314: "Snowman", 315: "Kröt", 316: "Hank",
        320: "Select Track", 321: "Best times", 322: "Start race", 323: "Back",
        330: "Power Class", 331: "Select Power Class", 332: "50 cc", 333: "100 cc", 334: "150 cc",
        340: "SAMPLE", 341: "Back", 350: "Select Championship", 353: "Start championship", 354: "Back",
        400: "Moorhuhn X", 402: "Island", 403: "Egypt", 404: "Factory", 405: "Mine", 406: "Castle", 407: "Swamp",
        480: "Your choice", 481: "Random", 482: "Championship 1", 483: "Championship 2",
        358: "Player 1", 359: "Player 2", 360: "Result", 361: "Lap 1: %s", 362: "Lap 2: %s", 363: "Lap 3: %s",
        364: "Total: %s", 367: "Next", 368: "Winner",
        370: "Highscore", 371: "Player", 372: "Total", 373: "Driver", 374: "Phantom Kart", 375: "NEW", 376: "Repeat Race",
        378: "Main Menu", 379: "Best lap", 380: "Place", 382: "PHANTOM KART", 383: "NEW",
        390: "Result of the track", 391: "Repeat Race", 392: "Next", 394: "Best lap",
        500: "Standings", 501: "Final standings", 502: "Next track", 503: "Main Menu", 504: "Next",
        510: "New record", 511: "You have set a new record!<br>What is your name?",
        512: "A new record for player 1!<br>What is your name?", 513: "A new record for player 2!<br>What is your name?", 514: "Next",
        520: "Highscore", 521: "Choose a highscore list", 522: "Time Trial", 523: "Championship", 524: "Back",
        530: "Highscore<br>Time Trial", 531: "Load Phantom Kart", 532: "Back", 533: "Points", 534: "Highscore<br>Championship",
        569: "Next",
        570: "Nobody here drives as well as you!", 571: "Very strong driving!", 572: "Great!", 573: "That was decent!",
        574: "There is more in you!", 575: "Did you fall asleep on the way?", 576: "Let's not talk about it...",
    },
}
# The credits on the other language's data: who did what, in the patch's own words and order.
CREDIT_ROLES = {
    "de": ("Herausgeber", "Spielidee", "Konzept", "Projektleitung", "Ton", "Qualitätssicherung", "Online-Programmierung", "Webdesign",
           "Verpackung", "Handbuch", "Satz", "Entwicklung", "Programmierung", "Grafik der Strecken", "Figuren und Grafik der Strecken",
           "Animation der Figuren", "Spiel und Strecken", "Strecken", "Projektmanagement", "Betatest", "Am Steuer"),
    "en": ("Publisher", "Game idea", "Concept", "Project lead", "Sound", "Quality assurance", "Online programming", "Web design",
           "Cover", "Manual", "Typesetting", "Development", "Programming", "Track graphics", "Characters and track graphics",
           "Character animation", "Game and tracks", "Tracks", "Project management", "Beta testing", "At the wheel"),
}
CREDIT_NAMES = (
    ("Phenomedia",), ("Frank Ziemlinski",), ("Michael Bohne", "Frank Ziemlinski", "Michael Zoll"), ("Michael Zoll",), ("Nils Fritze",),
    ("Thorsten Stranegger", "Yuro Kataoka", "Marc Bethke", "Florian Bützler", "David Hopmann"), ("Dirk Schiemann",), ("Thomas Schuer",),
    ("Ernst Weber", "Thomas Schuer"), ("Götz Neuhaus",), ("Erhard Thüringer",), ("Sproing Interactive",), ("Gerhard Seiler",),
    ("Johannes Graf",), ("Mason Doran",), ("Tim Meredith",), ("Harald Riegler",), ("Georg Heinz",), ("Johanna Schober",),
    ("Wolfgang Breyha", "Reinhard Franz", "Manfred Blazek", "Gerd Singer", "Stefan Wagner"),
    tuple(range(310, 317)),                         # the drivers: their texts
)
CREDIT_END = {"de": "Danke fürs Spielen!", "en": "Thank you for playing!"}
# The other languages (lang/)
for _code, _module in languages.MODULES.items():
    GAME_TEXTS[_code] = languages.filled(_module.GAME, GAME_TEXTS["en"])
    CREDIT_ROLES[_code], CREDIT_END[_code] = languages.filled(_module.ROLES, CREDIT_ROLES["en"]), _module.END


def person(name, lang):
    """A name of the credits; without ü and ö where the language's file cannot have them."""
    return name.replace("ü", "ue").replace("ö", "oe") if lang in languages.ENCODINGS else name


def credit_lines(lang):
    """The lines of the credits: a heading, its names, an empty line."""
    out = [TITLE % "Moorhuhn Kart 2", "", ""]
    for role, people in zip(CREDIT_ROLES[lang], CREDIT_NAMES, strict=True):
        out += [TITLE % ("<scale 0.8>%s</scale>" % role)]
        out += ["<scale 0.8>%s</scale>" % (GAME_TEXTS[lang][p] if isinstance(p, int) else person(p, lang)) for p in people] + [""]
    return out + ["", TITLE % CREDIT_END[lang]] + [""] * 6


def game_texts(lang):
    """The words of every one of the game's own texts by id: GAME_TEXTS and those that go like a text of the patch."""
    t, words = TEXTS[lang], dict(GAME_TEXTS[lang])
    words |= {140 + place: t["finish_place"] % (place + 1) for place in range(7)}
    words |= {560 + place: t["kart_place"] % (place + 1) for place in range(7)}
    words |= {567 + k: t["class_unlocked"] % name for k, name in enumerate(("100", "150"))}
    words |= {580 + k: t["unlock"] % (t["second"], name) for k, name in enumerate(("50", "100", "150"))}
    words |= {584 + k: t["unlock"] % (t["first"], name) for k, name in enumerate(("100", "150"))}
    return words


def game_lines(lang):
    """(id, text) of the game's own texts in one language, the credits last."""
    looks = {n: look for look, ids in GAME_LOOKS.items() for n in ids}
    return [(n, languages.spaced(lang, looks.get(n, "%s").replace("%s", text))) for n, text in sorted(game_texts(lang).items())] + [
        (TXT_CREDITS, line) for line in credit_lines(lang)]


# Lines at the top of a language file. The kana that the exe draws are those of a free font, so its copyright and licence go along.
FILE_HEADS = {"ja": (
    "# encoding: shift_jis",
    "# Kana only, no kanji. The kana in MHK2-XXL.exe are drawn after the font Dela Gothic One, changed for this game:",
    "# Copyright 2020 The Dela Gothic Project Authors (https://github.com/syakuzen/DelaGothic)",
    "# SIL Open Font License, Version 1.1: https://openfontlicense.org, and tools/mhk2patch/OFL.txt in the patch.")}


def text_name(lang):
    """The file of a language in the game's folder data\\MK2."""
    return "text-%s.csv" % lang


def text_file(lang, version=None):
    """The contents of a language file; version = the patch version on the main menu."""
    return "".join("%s\r\n" % line for line in (
        "# Moorhuhn Kart 2 - 200 cc / 250 cc / tuning mod: every text of the game in one language (docs/translating.md).",
        *(FILE_HEADS.get(lang, ())), "# id;text", *("%d;%s" % (n, csv_field(text)) for n, text in game_lines(lang) + text_overrides(lang, version))))


def text_bytes(lang, version=None):
    """The language file as it is on the disk."""
    return text_file(lang, version).encode(languages.ENCODINGS.get(lang, "cp1252"))


def csv_field(text):
    """A text as the game's reader wants it: in quotes when it has a separator or quotes."""
    return '"%s"' % text.replace('"', '""') if re.search('[;"]', text) else text


assert all(set(game_texts(lang)) == LANG_OWN - {TXT_CREDITS} for lang in TEXTS)
