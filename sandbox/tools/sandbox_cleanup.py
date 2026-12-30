#!/usr/bin/env python3
"""Delete what the sandbox no longer needs: test runs, results, builds, screenshots and working
files that nothing has changed for a number of days.

usage: sandbox_cleanup.py            list what would go (nothing is deleted)
       sandbox_cleanup.py --delete   delete it now
       sandbox_cleanup.py --hook     the same as --delete, at most once a day, as
                                     .githooks/post-commit runs it (output in cleanup.log)

The settings are in sandbox/local.json (ignored by git), key "sandbox_cleanup", like the
race recorder's recorder.json:

    "sandbox_cleanup": {
      "delete_after_days": 7,
      "bulk_after_days": 2,
      "keep": ["game_v11", "game_v11l", "runs/maxai"]
    }

delete_after_days  a whole number; 0 = never (also when the key is missing)
bulk_after_days    the same for single pictures and race data (BULK: .png, .csv) inside runs/, which
                   take nearly all the room: logs, tables and scripts beside them stay. Also in
                   the runs/ of the worktrees under .claude/worktrees. 0 or missing = never.
                   A folder of runs/ that a note in .claude/notes names (runs/medals) keeps
                   its pictures, not its race data.
keep               paths relative to the sandbox, / as separator, * and ? allowed ("runs/c300*")

What counts as one entry: each file or folder directly in runs/, results/, builds/, work/ and
shots/, and each other file or folder at the top of the sandbox. An entry is old when the newest
file or folder in it has not changed for delete_after_days days. A folder's own date counts too,
so a run that a test only just started stays.

Never deleted, whatever its age (PROTECTED): the scripts and fixtures (in git), local.json, the
game folders (game, game2, ..., game_en), the issue snapshot, what setup_sandbox.py builds into
work/ and the other files the tools read from there (the disassembly, the track texts l01..l08),
the job timings in runs/ and the builds folders tools keep their state in.

Deleted files are gone (no recycle bin). A file in use (an open video, a running game) stays and
goes the next time. Nothing is deleted when the settings are not readable; the script says why.
"""
import datetime
import fnmatch
import json
import os
import re
import shutil
import stat
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402

SANDBOX = paths.SANDBOX
CONTAINERS = ("runs", "results", "builds", "work", "shots")
STAMP = ".cleanup.stamp"
LOG = "cleanup.log"
BULK = (".png", ".csv")
NOTES = os.path.join(os.path.dirname(SANDBOX), ".claude", "notes")
WORKTREES = os.path.join(os.path.dirname(SANDBOX), ".claude", "worktrees")
PROTECTED = (
    "README.md", "tools", "fixtures", "local.json", ".setup.lock", "focusguard.log", "gameexits.log", "issues", STAMP, LOG,
    "game", "game[0-9]*", "game_en",
    # setup_sandbox.py and the tools that read work/ (dis.py, box_groups.py, ...)
    "work/MHK2-XXL.orig.exe", "work/disasm.txt", "work/disasm.pickle", "work/cfg", "work/txt",
    "work/l0[1-8]", "work/l0[1-8]v11", "work/track_l[1-8].txt",
    "work/spl",                                        # track_line.py: the road edges
    "work/chdraw",                                     # draw_snapshot.py: the snapshot it checks
    "runs/jobtimes.json",                              # jobs.py: how long each job took
    "builds/identical", "builds/geo", "builds/contact_host",
)


def settings(config=None):
    """(days, keep, bulk days) from local.json; ValueError when they are not readable."""
    if config is None:
        with open(paths.CONFIG, encoding="utf-8") as f:
            config = json.load(f)
    c = config.get("sandbox_cleanup") or {}
    if not isinstance(c, dict):
        raise ValueError('sandbox_cleanup: {"delete_after_days": 7, "keep": [...]}')
    days, keep, bulk = c.get("delete_after_days", 0), c.get("keep", []), c.get("bulk_after_days", 0)
    for name, n in (("delete_after_days", days), ("bulk_after_days", bulk)):
        if isinstance(n, bool) or not isinstance(n, int) or n < 0:
            raise ValueError("sandbox_cleanup.%s: a whole number of days, 0 = never" % name)
    if not isinstance(keep, list) or not all(isinstance(k, str) and k.strip() for k in keep):
        raise ValueError('sandbox_cleanup.keep: a list of paths, such as ["game_v11", "runs/maxai"]')
    return days, [k.strip().replace("\\", "/").strip("/") for k in keep], bulk


def matches(rel, patterns):
    """rel (a/b) is one of the patterns, or inside one of them."""
    parts = rel.split("/")
    return any(fnmatch.fnmatchcase("/".join(parts[:n]), p)
               for p in patterns for n in range(1, len(parts) + 1))


def newest(path):
    """The newest change time of path and everything in it."""
    t = os.path.getmtime(path)
    if os.path.isdir(path):
        for top, dirs, files in os.walk(path):
            for n in dirs + files:
                try:
                    t = max(t, os.path.getmtime(os.path.join(top, n)))
                except OSError:
                    pass
    return t


def size(path):
    if not os.path.isdir(path):
        return os.path.getsize(path)
    total = 0
    for top, _, files in os.walk(path):
        for n in files:
            try:
                total += os.path.getsize(os.path.join(top, n))
            except OSError:
                pass
    return total


def entries(root=SANDBOX):
    """The relative paths (a/b) of all entries the cleanup judges."""
    for name in sorted(os.listdir(root)):
        if name in CONTAINERS and os.path.isdir(os.path.join(root, name)):
            for sub in sorted(os.listdir(os.path.join(root, name))):
                yield name + "/" + sub
        else:
            yield name


def old_entries(days, keep, root=SANDBOX, now=None):
    """[(rel, bytes, newest change)] of the entries older than days, not protected or kept."""
    if not days:
        return []
    now = now or time.time()
    out = []
    for rel in entries(root):
        if matches(rel, PROTECTED) or matches(rel, keep):
            continue
        path = os.path.join(root, *rel.split("/"))
        t = newest(path)
        if now - t > days * 86400:
            out.append((rel, size(path), t))
    return out


def noted(notes=NOTES):
    """The folders of runs/ that a note names, as patterns ("runs/medals")."""
    found = set()
    for name in sorted(os.listdir(notes)) if os.path.isdir(notes) else ():
        if name.endswith(".md"):
            with open(os.path.join(notes, name), encoding="utf-8") as f:
                found.update(re.findall(r"runs[/\\]+([\w.-]*\w)", f.read()))
    return ["runs/" + n for n in sorted(found)]


def bulk_files(days, keep, root=SANDBOX, now=None, pictures=()):
    """[(rel, bytes, change)] of the pictures and race data in runs/ older than days, not kept;
    pictures: folders whose pictures stay."""
    out, now = [], now or time.time()
    for top, _, files in os.walk(os.path.join(root, "runs")) if days else ():
        for n in files:
            path = os.path.join(top, n)
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            if not n.lower().endswith(BULK) or matches(rel, PROTECTED) or matches(rel, keep):
                continue
            if n.lower().endswith(".png") and matches(rel, pictures):
                continue
            try:
                s = os.stat(path)
            except OSError:
                continue
            if now - s.st_mtime > days * 86400:
                out.append((rel, s.st_size, s.st_mtime))
    return out


def bulk_roots():
    """This sandbox and those of the worktrees."""
    names = sorted(os.listdir(WORKTREES)) if os.path.isdir(WORKTREES) else []
    return [SANDBOX] + [os.path.join(WORKTREES, n, "sandbox") for n in names]


def _writable(func, path, _exc):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def remove(path):
    """Delete a file or folder; False when some of it stays (in use)."""
    try:
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path, onerror=_writable)
        else:
            os.chmod(path, stat.S_IWRITE)
            os.remove(path)
    except OSError:
        pass
    return not os.path.exists(path)


def mb(n):
    return "%.0f MB" % (n / 1048576) if n >= 1048576 else "%.1f MB" % (n / 1048576)


def run(delete, out=print):
    try:
        days, keep, bulk = settings()
    except (OSError, ValueError) as e:
        out("sandbox cleanup: nothing deleted - %s" % e)
        return 1
    if not days and not bulk:
        out("sandbox cleanup: off (local.json: sandbox_cleanup.delete_after_days 0 or missing)")
        return 0
    old = old_entries(days, keep)
    total, stayed = 0, []
    for rel, n, t in old:
        day = datetime.date.fromtimestamp(t).isoformat()
        if delete:
            if remove(os.path.join(SANDBOX, *rel.split("/"))):
                total += n
                out("deleted  %8s  %s  %s" % (mb(n), day, rel))
            else:
                stayed.append(rel)
                out("in use   %8s  %s  %s (stays until the next time)" % (mb(n), day, rel))
        else:
            total += n
            out("%8s  %s  %s" % (mb(n), day, rel))
    verb = "deleted" if delete else "would delete (sandbox_cleanup.py --delete)"
    out("sandbox cleanup: %d entries older than %d days, %s %s" % (len(old) - len(stayed), days,
                                                                   verb, mb(total)))
    pictures = noted()
    for root in bulk_roots():
        found, total, stayed = bulk_files(bulk, keep, root, pictures=pictures), 0, 0
        for rel, n, _ in found:
            if delete and not remove(os.path.join(root, *rel.split("/"))):
                stayed += 1
            else:
                total += n
        if found:
            out("%s: %d pictures and race data files older than %d days, %s %s"
                % (os.path.relpath(root, os.path.dirname(SANDBOX)), len(found) - stayed, bulk, verb, mb(total)))
    out("free on this drive: %.0f GB" % (shutil.disk_usage(SANDBOX).free / 1e9))
    return 0


def hook():
    """Once a day at most: delete, and write the report into cleanup.log (the last 2000 lines)."""
    stamp = os.path.join(SANDBOX, STAMP)
    today = datetime.date.today().isoformat()
    if os.path.exists(stamp) and open(stamp).read().strip() == today:
        return 0
    with open(stamp, "w") as f:
        f.write(today)
    lines = ["== %s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M")]
    code = run(True, lines.append)
    log = os.path.join(SANDBOX, LOG)
    old = open(log, encoding="utf-8").read().splitlines() if os.path.exists(log) else []
    with open(log, "w", encoding="utf-8") as f:
        f.write("\n".join((old + lines)[-2000:]) + "\n")
    return code


def main(argv):
    if not os.path.exists(paths.CONFIG):
        return 0                                       # a clone without a sandbox (a worktree)
    if "--hook" in argv:
        return hook()
    return run("--delete" in argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
