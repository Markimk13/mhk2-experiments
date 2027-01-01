#!/usr/bin/env python3
"""Build the release zip of the Moorhuhn Kart 2 patch.

usage: make_release.py <original MHK2-XXL.exe> <mhk2-01.dat of the V1.1 update> [dist dir]

Runs the patcher and writes dist/mhk2-patch-<version>.zip with
MHK2-XXL.exe, the texts of every language (data/MK2/text-de.csv, text-en.csv ...), data/mhk2-01.dat (the data of the game's V1.1 update; the game
mounts it only while the switch "V1.1-Daten" is on), the patcher (tools/patch_200cc.py and its
package tools/mhk2patch/, for building the exe and the other commands), the race recorder
(tools/race_recorder.pyw, race_recorder.py, procaudio.py, in recordings/: they record into that
folder) and a short install note in German and in English. It also
writes dist/release-<version>.md, the text for the GitHub release page: the "In short" line of the
release's CHANGELOG section and a link to that section at the tag v<version>.
"""
import hashlib
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import patch_200cc as P

EDITOR = "track_editor.html"
RECORDER = ("race_recorder.pyw", "race_recorder.py", "procaudio.py")


def patcher_files():
    """The patcher's files, relative to tools/: patch_200cc.py, the modules of its package mhk2patch and a licence."""
    out = ["patch_200cc.py"]
    for folder, subfolders, files in os.walk(os.path.join(HERE, "mhk2patch")):
        subfolders[:] = sorted(d for d in subfolders if d != "__pycache__")
        out += [os.path.relpath(os.path.join(folder, f), HERE).replace(os.sep, "/")
                for f in sorted(files) if f.endswith(".py") or f == "OFL.txt"]          # (the licence of kana_glyphs.py)
    return out


NOTES = {
    "de": "Moorhuhn Kart 2 XXL - Patch %s (200 cc, 250 cc, Tuning, 60-FPS-Fahrphysik, eigene Phantome)\r\n"
          "\r\n"
          "Installation: den Inhalt des ZIPs in den Spielordner entpacken\r\n"
          "(vorher die originale MHK2-XXL.exe sichern). exe und data sind noetig.\r\n"
          "Das Spiel startet in der Sprache von Windows; umstellen unter Einstellungen -> Sprache\r\n"
          "(Deutsch, Englisch, Spanisch, Franzoesisch, Italienisch, Schwedisch, Japanisch).\r\n"
          "\r\n"
          "Alles sofort freischalten: Hauptmenue -> Einstellungen -> Alles freigeschaltet: An.\r\n"
          "Das oeffnet alle Klassen (auch Tuning), Meisterschaften und Strecken. Der eigene\r\n"
          "Fortschritt bleibt gespeichert und ist mit Aus wieder da.\r\n"
          "\r\n"
          "data\\mhk2-01.dat sind die Daten des offiziellen Updates V1.1. Das Spiel nutzt sie nur mit\r\n"
          "Einstellungen -> V1.1-Daten: An, nach einem Neustart des Spiels.\r\n"
          "Schon mit dem Update V1.1 gespielt? Dann den Schalter einschalten.\r\n"
          "\r\n"
          "Rennen aufnehmen (Daten, Video, Ton): recordings\\race_recorder.pyw doppelklicken\r\n"
          "(Python 3 noetig, fuer Video und Ton auch ffmpeg). Aufnahmen helfen bei Fehlermeldungen.\r\n"
          "\r\n"
          "Die exe selbst aus der originalen bauen (Python 3 noetig):\r\n"
          "  py tools\\patch_200cc.py \"<originale MHK2-XXL.exe>\" out\r\n"
          "\r\n"
          "Beschreibung: https://github.com/Markimk13/mhk2-experiments\r\n"
          "\r\n"
          "Inoffizielles Fan-Projekt. Moorhuhn Kart 2 gehoert seinen Rechteinhabern.\r\n",
    "en": "Moorhuhn Kart 2 XXL - patch %s (200 cc, 250 cc, tuning class, 60 FPS physics, own phantoms)\r\n"
          "\r\n"
          "Install: unpack the zip into the game folder\r\n"
          "(keep a backup of the original MHK2-XXL.exe). The exe and data are both needed.\r\n"
          "The game starts in the language of Windows; change it under Settings -> Language\r\n"
          "(German, English, Spanish, French, Italian, Swedish, Japanese).\r\n"
          "\r\n"
          "Unlock everything at once: Main menu -> Settings -> Everything unlocked: On.\r\n"
          "This opens all classes (Tuning too), championships and tracks. Your own progress\r\n"
          "stays saved and comes back with Off.\r\n"
          "\r\n"
          "data\\mhk2-01.dat is the data of the official V1.1 update. The game uses it only with\r\n"
          "Settings -> V1.1 data: On, after a restart of the game.\r\n"
          "Did you play with the V1.1 update before? Then switch it on.\r\n"
          "\r\n"
          "Record your races (data, video, sound): double-click recordings\\race_recorder.pyw\r\n"
          "(needs Python 3, and ffmpeg for video and sound). Recordings help with bug reports.\r\n"
          "\r\n"
          "Build the exe yourself from the original one (needs Python 3):\r\n"
          "  py tools\\patch_200cc.py \"<original MHK2-XXL.exe>\" out\r\n"
          "\r\n"
          "Description: https://github.com/Markimk13/mhk2-experiments\r\n"
          "\r\n"
          "Unofficial fan project. Moorhuhn Kart 2 belongs to its rights holders.\r\n",
}
assert NOTES.keys() <= P.TEXTS.keys()             # (the other languages: the English note)
# data\mhk2-01.dat of the V1.1 update (20 files: collision meshes and objects of seven tracks)
V11_SHA256 = "f73c0c9d811617dfd4cb5c5a1abd177fc88e384414818be7ac6141317c0a4741"


def release_notes(changelog, version):
    """The text of the GitHub release page: the "In short" line of the release's CHANGELOG section and a
    link to that section at the release's tag. None when the section or its "In short" line is missing."""
    section = changelog.split("\n## %s\n" % version, 1)
    if len(section) < 2:
        return None
    section = section[1].split("\n## ", 1)[0]
    short = section.split("**In short:**", 1)
    if len(short) < 2:
        return None
    short = " ".join(short[1].split("\n\n", 1)[0].split())
    short = short[:1].upper() + short[1:]
    return ("%s\n\nWhat changed in %s: [CHANGELOG.md](https://github.com/Markimk13/mhk2-experiments/blob/v%s/"
            "CHANGELOG.md#%s)\n" % (short, version, version, version.replace(".", "")))


def main():
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    exe, v11 = sys.argv[1:3]
    dist = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "dist")
    v11_data = open(v11, "rb").read()
    if hashlib.sha256(v11_data).hexdigest() != V11_SHA256:
        raise SystemExit("%s is not the mhk2-01.dat of the V1.1 update" % v11)
    os.makedirs(dist, exist_ok=True)
    version = P.patch_version(release=True)          # a release has two digits: the next one after PATCH_RELEASE
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "CHANGELOG.md"),
              encoding="utf-8") as f:
        notes = release_notes(f.read(), version)
    if notes is None:
        raise SystemExit("CHANGELOG.md has no section '## %s' with an '**In short:**' line: bring CHANGELOG, "
                         "README and docs/ up to date for this release first" % version)
    patched, _, patches = P.patch_exe(exe, (P.FACTOR_200, P.FACTOR_250), (P.PULL_200, P.PULL_250), version)
    out = os.path.join(dist, "mhk2-patch-%s.zip" % version)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("MHK2-XXL.exe", patched)
        for lang in P.TEXTS:
            z.writestr("data/MK2/" + P.text_name(lang), P.text_bytes(lang, version))
        z.writestr("data/mhk2-01.dat", v11_data)
        for f in patcher_files():                              # for building the exe and the other commands
            z.write(os.path.join(HERE, f), "tools/" + f)
        z.write(os.path.join(HERE, EDITOR), "tools/" + EDITOR)
        for f in RECORDER:                                     # the race recorder and its window
            z.write(os.path.join(HERE, f), "recordings/" + f)
        for lang, name in (("de", "LIESMICH.txt"), ("en", "README.txt")):
            z.writestr(name, (NOTES[lang] % version).encode("cp1252"))
    print("wrote %s (%d bytes, %d patch sites)" % (out, os.path.getsize(out), len(patches)))
    out = os.path.join(dist, "release-%s.md" % version)     # the text for the GitHub release page
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(notes)
    print("wrote %s" % out)


if __name__ == "__main__":
    main()
