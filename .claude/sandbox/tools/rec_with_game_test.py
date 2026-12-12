"""Live test: the patched game starts its race recorder (recordings\\autostart.txt, --with-game).

usage: rec_with_game_test.py [game folder name, default game3] [exe, default ghost_new.exe]

Two runs of a test build (setup_sandbox.py first) in a sandbox game folder:
  1. with recordings\\autostart.txt: a pythonw ... race_recorder.pyw --with-game must start at the
     first main menu, attach to this game (with-game.log: "recording"), and end by itself after
     the game is stopped ("idle").
  2. without the file: no recorder may start.
The recorder records only data (no ffmpeg, no window). It looks for MHK2-XXL.exe in the folder
above recordings\\, so the test build runs as a copy of that name. recordings\\ and the copy are
removed afterwards.
"""
import json
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import optest
import paths

SANDBOX = paths.SANDBOX
FILES = ("race_recorder.pyw", "race_recorder.py", "procaudio.py")


def recorders():
    """(pid, command line) of every running race_recorder.pyw --with-game."""
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'python*' -and $_.CommandLine -like '*race_recorder.pyw*--with-game*' }"
                        " | ForEach-Object { \"$($_.ProcessId)`t$($_.CommandLine)\" }"],
                       capture_output=True, text=True)
    return [tuple(l.split("\t", 1)) for l in r.stdout.splitlines() if l.strip()]


def run(folder, exe, marker):
    rec = os.path.join(folder, "recordings")
    shutil.rmtree(rec, ignore_errors=True)
    os.makedirs(rec)
    for f in FILES:
        shutil.copy(os.path.join(paths.REPO, "tools", f), rec)
    with open(os.path.join(rec, "recorder.json"), "w") as f:
        json.dump({"data": True, "video": False, "audio": False, "quality": "small", "merge": True}, f)
    if marker:
        open(os.path.join(rec, "autostart.txt"), "w").write("test\n")
    game = os.path.join(folder, "MHK2-XXL.exe")
    shutil.copy(os.path.join(folder, exe), game)
    optest.start(game)
    pid = int(open(os.path.join(folder, "game.pid")).read())     # the game this test started
    ok = True
    try:
        t0 = time.time()
        found = []
        while time.time() - t0 < 20 and not found:
            found = [r for r in recorders() if rec.lower() in r[1].lower()]
            time.sleep(1)
        log = os.path.join(rec, "with-game.log")
        if marker:
            time.sleep(4)
            text = open(log, encoding="utf-8").read() if os.path.exists(log) else ""
            print("recorder started:", bool(found), found[:1])
            print("log:\n" + text)
            ok = bool(found) and "recording" in text
        else:
            print("recorder started without the file:", bool(found))
            ok = not found and not os.path.exists(log)
    finally:
        subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
        time.sleep(2)
    if marker:
        t0 = time.time()
        while time.time() - t0 < 30 and recorders():
            time.sleep(1)
        text = open(os.path.join(rec, "with-game.log"), encoding="utf-8").read()
        print("after the game:\n" + text)
        left = recorders()
        print("recorder still running:", left)
        ok = ok and "idle" in text and not left
    shutil.rmtree(rec, ignore_errors=True)
    os.remove(game)
    return ok


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "game3"
    exe = sys.argv[2] if len(sys.argv) > 2 else "ghost_new.exe"
    folder = os.path.join(SANDBOX, name)
    a = run(folder, exe, True)
    b = run(folder, exe, False)
    print("with the file: %s, without: %s" % ("PASS" if a else "FAIL", "PASS" if b else "FAIL"))
    return 0 if a and b else 1


if __name__ == "__main__":
    sys.exit(main())
