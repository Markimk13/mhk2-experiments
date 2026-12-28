r"""Builds the release zip with tools\make_release.py and checks them (sandbox; no game needed).

usage: release_check.py <out dir>

Copies tools\make_release.py and the patcher (tools\patch_200cc.py, tools\mhk2patch\) into
<out dir>\tools, runs it on the original exe (original_exe in sandbox\local.json, see
paths.py) into <out dir>\dist and checks the zip: the files, the exe (= the
patcher's own build with the release number), the version in the exe and on the main menu, the
patcher copy (every file; run from the unpacked zip it builds the zip's exe), the texts of each
language (file_faults, the language), then a CHANGELOG section for the release. Prints
"N checks ok, M failed" (jobs.py group "release").
"""
import os
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, HERE)
import paths  # noqa: E402
import patch_200cc as P  # noqa: E402
from make_release import RECORDER, patcher_files, release_notes  # noqa: E402 - the recorder's and the patcher's files in the zip

OK = [0, 0]


def check(label, got, want=True):
    good = got == want
    OK[0 if good else 1] += 1
    print("  %s %s: %r%s" % ("ok  " if good else "FAIL", label, got, "" if good else "   (expected %r)" % (want,)), flush=True)


def main():
    out = os.path.abspath(sys.argv[1])
    tools, dist = os.path.join(out, "tools"), os.path.join(out, "dist")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(tools)
    shutil.copy(os.path.join(REPO, "tools", "make_release.py"), tools)
    for f in patcher_files():                           # patch_200cc.py and the package mhk2patch
        os.makedirs(os.path.dirname(os.path.join(tools, f)), exist_ok=True)
        shutil.copy(os.path.join(REPO, "tools", f), os.path.join(tools, f))
    for f in RECORDER:
        shutil.copy(os.path.join(REPO, "tools", f), tools)
    with open(os.path.join(REPO, "CHANGELOG.md"), encoding="utf-8") as f:
        changelog = f.read()
    section = "\n## %s\n" % P.patch_version(release=True)        # make_release.py wants the release's section with its line
    short = release_notes(changelog, P.patch_version(release=True)) is not None      # "In short"; a missing one is put into the copy and reported at the end
    copy = changelog if section in changelog else changelog + section
    with open(os.path.join(out, "CHANGELOG.md"), "w", encoding="utf-8") as f:
        f.write(copy if short else copy.replace(section, section + "\n**In short:** test\n\n", 1))
    orig = paths.original_exe()
    r = subprocess.run([sys.executable, os.path.join(tools, "make_release.py"), orig, paths.v11_data(), dist], cwd=out,
                       capture_output=True, text=True)
    print(r.stdout + r.stderr)
    check("make_release.py ran", r.returncode, 0)
    version = P.patch_version(release=True)
    check("the release number has two digits", version.count("."), 1)
    want_exe = P.patch_exe(orig, (P.FACTOR_200, P.FACTOR_250), (P.PULL_200, P.PULL_250), version)[0]
    path = os.path.join(dist, "mhk2-patch-%s.zip" % version)
    check("one zip", [f for f in os.listdir(dist) if f.endswith(".zip")], [os.path.basename(path)])
    z = zipfile.ZipFile(path)
    names = set(z.namelist())
    texts = ["data/MK2/" + P.text_name(lang) for lang in P.TEXTS]
    for f in ("MHK2-XXL.exe", *texts, "data/mhk2-01.dat", "LIESMICH.txt", "README.txt", *("recordings/" + r for r in RECORDER)):
        check("the zip has %s" % f, f in names)
    check("tools/ holds the patcher's files and no others", sorted(n for n in names if n.startswith("tools/")), sorted("tools/" + f for f in patcher_files()))
    check("data/MK2/ holds the text files and no others", sorted(n for n in names if n.startswith("data/MK2/")), sorted(texts))
    check("data/mhk2-01.dat is the V1.1 data", z.read("data/mhk2-01.dat") == open(paths.v11_data(), "rb").read())
    exe = z.read("MHK2-XXL.exe")
    check("the exe is the patcher's release build", exe == want_exe)
    check("the exe carries version %s" % version, (P.SIGNATURE_PREFIX + b" " + version.encode() + b"\0") in exe)
    check("the patcher copy is this repo's", [f for f in patcher_files() if "tools/" + f not in names
                                              or z.read("tools/" + f) != open(os.path.join(REPO, "tools", f), "rb").read()], [])
    # the unpacked zip's patcher, run as a player runs it: it builds the zip's files (no module is missing)
    unpacked = os.path.join(out, "unpacked")
    z.extractall(unpacked, [n for n in names if n.startswith("tools/")])
    r = subprocess.run([sys.executable, os.path.join(unpacked, "tools", "patch_200cc.py"), orig, os.path.join(unpacked, "out")],
                       capture_output=True, text=True)
    check("the zip's patcher runs", (r.returncode, r.stderr), (0, ""))
    built = os.path.join(unpacked, "out", "MHK2-XXL.exe")
    check("the zip's patcher builds the zip's exe", os.path.exists(built) and open(built, "rb").read() == exe)
    english = z.read(texts[list(P.TEXTS).index("en")])
    for lang, name in zip(P.TEXTS, texts):
        raw = z.read(name)
        check("%s: no fault (complete, placeholders, fonts, lengths)" % lang, P.file_faults(raw, english), [])
        check("%s: the texts are the patcher's" % lang, raw == P.text_file(lang, version).encode("cp1252"))
        lines = P.read_texts(raw)[0]
        check("%s: main menu shows patch %s" % (lang, version), ("Patch %s<" % version) in lines[P.TXT_VERSION][0])
        check("%s: top speed line in the language" % lang, lines[P.TXT_TOP][0].endswith("ca. %d km/h</scale>" if lang == "de" else "about %d km/h</scale>"))
    check("CHANGELOG.md has a section for %s" % version, section in changelog)
    check("... with its line \"In short\" (it comes at the release)", short)
    print("%d checks ok, %d failed" % tuple(OK))


if __name__ == "__main__":
    main()
