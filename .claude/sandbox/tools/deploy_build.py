#!/usr/bin/env python3
"""Build the patched exe and copy it into the user's own game folders (German and English texts).

usage: deploy_build.py              build and copy now
       deploy_build.py --hook       the same, as .githooks/post-commit runs it (main only)
       deploy_build.py --install    turn on .githooks/ for this clone (git config core.hooksPath)

The targets are in .claude/sandbox/local.json (ignored by git), key "deploy", one game folder
per language of the patch's texts:

    "deploy": {"de": "C:/Games/Moorhuhn Kart 2", "en": "D:/MHK2 English"}

Each folder gets MHK2-XXL.exe, data/MK2/text-20.csv and the race recorder in recordings/ (its
scripts only; the recordings and recorder.json there stay), the files a release zip holds. The
exe is replaced only when the folder already has a patched one (a build of this patcher), so an
original exe is never lost; nothing else in the folder (records, phantoms, settings) is touched.
A folder whose game is running keeps its old exe; the script says so.

The version is the one of the commit just made (1.13-pre14 = the 14th commit since v1.12), not
the next one patch_version() names for a build before a commit. The release commit (the one that
sets PATCH_RELEASE, before its tag exists) gets the release number, as in the release zips.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

sys.path.insert(0, os.path.dirname(paths.PATCHER))
import patch_200cc as P
from make_release import RECORDER


def git(*args):
    r = subprocess.run(["git", *args], cwd=paths.REPO, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def head_version():
    """1.13-pre14 between two releases. The release itself (PATCH_RELEASE) at its commit: the hook
    runs before the tag v<release> exists (no count), or HEAD is the tag (count 0)."""
    major, minor = P.PATCH_RELEASE.split(".")
    count = git("rev-list", "--count", "v%s..HEAD" % P.PATCH_RELEASE)
    if count in (None, "0"):
        return P.PATCH_RELEASE
    return "%s.%d-pre%s" % (major, int(minor) + 1, count)


def write_if_changed(path, data):
    """True when the file was written, False when it already held data."""
    if os.path.exists(path):
        with open(path, "rb") as f:
            if f.read() == data:
                return False
    with open(path, "wb") as f:
        f.write(data)
    return True


def deploy():
    targets = paths._config().get("deploy") or {}
    if not targets:
        print("deploy_build: no \"deploy\" in %s - nothing to copy" % paths.CONFIG)
        return 0
    version = head_version()
    patched, _, _ = P.patch_exe(paths.original_exe(), (P.FACTOR_200, P.FACTOR_250),
                                (P.PULL_200, P.PULL_250), version)
    failed = 0
    for lang, folder in sorted(targets.items()):
        if lang not in P.TEXTS:
            print("deploy_build: unknown language %r (have %s)" % (lang, ", ".join(sorted(P.TEXTS))))
            failed += 1
            continue
        folder = paths._path(folder)
        exe = os.path.join(folder, "MHK2-XXL.exe")
        if not os.path.isfile(exe):
            print("deploy_build: %s: no MHK2-XXL.exe there - skipped" % folder)
            failed += 1
            continue
        with open(exe, "rb") as f:
            if P.SIGNATURE_PREFIX not in f.read():
                print("deploy_build: %s holds an unpatched exe - skipped (install the patch there once "
                      "by hand, keeping a copy of the original)" % exe)
                failed += 1
                continue
        try:
            os.makedirs(os.path.join(folder, "data", "MK2"), exist_ok=True)
            new_exe = write_if_changed(exe, patched)
            new_txt = write_if_changed(os.path.join(folder, "data", "MK2", "text-20.csv"),
                                       P.text_overrides(lang, version).encode("cp1252"))
            os.makedirs(os.path.join(folder, "recordings"), exist_ok=True)
            for f in RECORDER:                      # the race recorder: the same files as in the zip
                with open(os.path.join(os.path.dirname(paths.PATCHER), f), "rb") as src:
                    new_txt |= write_if_changed(os.path.join(folder, "recordings", f), src.read())
        except PermissionError:
            print("deploy_build: %s is in use (game running?) - kept the old build" % folder)
            failed += 1
            continue
        print("deploy_build: %s [%s] %s %s" % (folder, lang, version,
                                               "updated" if new_exe or new_txt else "already current"))
    return 1 if failed else 0


def install():
    """Turn on the hooks in .githooks/ (tracked in git) for this clone: git does not run hooks of
    the repository's files until core.hooksPath points at them."""
    r = subprocess.run(["git", "config", "core.hooksPath", ".githooks"], cwd=paths.REPO)
    if r.returncode:
        raise SystemExit("git config failed")
    print("core.hooksPath = .githooks: git now runs .githooks/post-commit after each commit")


def main():
    if "--install" in sys.argv[1:]:
        install()
        return 0
    if "--hook" in sys.argv[1:]:
        # Only commits on main in the main checkout: worktrees and branches hold unfinished work.
        if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
            return 0
        if os.path.abspath(os.path.join(paths.REPO, git("rev-parse", "--git-dir") or "")) != \
                os.path.abspath(os.path.join(paths.REPO, git("rev-parse", "--git-common-dir") or "x")):
            return 0
    return deploy()


if __name__ == "__main__":
    sys.exit(main())
