"""Waits until a sub-session stands still, then ends. Run it with run_in_background: its end wakes the orchestrator.

    py -u .claude/skills/orchestrator/stall_watch.py <transcript.jsonl> [--quiet 15] [--busy 75] [--every 5]

Ends when the transcript had no new line for --quiet minutes and no test runs (no process with "sandbox" in its
command line or path), or for --busy minutes although a test runs (it may hang). Reads only file times and the process
list; it stops nothing."""
import argparse
import json
import os
import subprocess
import time

LIST = ("Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne $PID } | "
        "Select-Object ProcessId,Name,ExecutablePath,CommandLine | ConvertTo-Json -Compress")


def tests():
    """The running test scripts and test games of this project; None when the process list could not be read."""
    done = subprocess.run(["powershell", "-NoProfile", "-Command", LIST], capture_output=True,
                          creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        rows = json.loads(done.stdout.decode("utf-8", "replace"))
    except ValueError:
        return None
    found = []
    for row in rows:
        name = (row["Name"] or "").lower()
        path = (row["ExecutablePath"] or "").lower().replace("\\", "/")
        line = (row["CommandLine"] or "").lower().replace("\\", "/")
        if "/sandbox/" in path or name.startswith("py") and "sandbox/" in line:
            found.append("%s %s" % (row["ProcessId"], row["Name"]))
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("transcript")
    ap.add_argument("--quiet", type=float, default=15)
    ap.add_argument("--busy", type=float, default=75)
    ap.add_argument("--every", type=float, default=5)
    a = ap.parse_args()
    while True:
        age = (time.time() - os.path.getmtime(a.transcript)) / 60
        if age >= a.quiet:
            running = tests()
            if running == [] or age >= a.busy:
                print("%s quiet for %.0f min, tests running: %s" % (
                    time.strftime("%H:%M"), age, "unknown" if running is None else ", ".join(running) or "none"))
                return
        time.sleep(a.every * 60)


if __name__ == "__main__":
    main()
