r"""Race pace of each character as a computer kart, with "Pro Fahrer" (issue #41, the presets of the row).

usage: char_pace.py <out folder> [--variants "name=T0,..,T6[/smart];..."] [--cls 4] [--tracks 0,1,2,3,4,5,6,7] [--tune a,b,c,d,e,f,g,h]
                    [--races 2] [--seconds 90] [--exe fps200.exe] [--report]

Every race: 8 karts (the player standing at the start, 7 computer karts with every character once:
"Pro Fahrer" on, every character on), the 60 FPS switch on, the player's character rotating with the
race number so that each character starts from other places of the grid. A variant gives the seven
"Tempo" values (moorhuhn .. hank; "std" = Standard) and optionally "Verbessert" as 7 digits after a
slash, e.g. eq=100,100,90,110,100,110,100 or pro=150/1111111. Three games at a time (game, game2,
game3); a race that cannot start is tried again every minute; existing recordings are kept. A file
"stop" in the out folder ends the workers after their current race.

Prints per variant and character: the laps driven (car+220h, last minus first row) as a share of the
race's mean over its 7 computer karts (so the track drops out), its standard error over the races,
and the order of the characters by pace.
"""
import csv
import math
import os
import queue
import re
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SANDBOX = os.path.dirname(HERE)
NAMES = ("Moorhuhn", "Lesshuhn", "Moorfrosch", "Pumpkin", "Schneemann", "Kroet", "Hank")

def load(path):
    """-> {car index: laps driven} of the computer karts (car index 0 = the player)."""
    first, last = {}, {}
    with open(path) as f:
        for r in csv.DictReader(f):
            k = int(r["kart"])
            if k == 0:
                continue
            first.setdefault(k, float(r["prog"]))
            last[k] = float(r["prog"])
    return {k: last[k] - first[k] for k in first}

def chars_of(log):
    """-> [character per car index] from ai_race.py's line "characters: ..."."""
    m = re.search(r"characters: ([\d ]+)", open(log).read())
    return [int(x) for x in m.group(1).split()] if m else None

def ratios(out, var, tracks, races):
    """-> {character: [laps / race mean, one per race]}, {track: {character: [...]}}"""
    res, per_track = {c: [] for c in range(7)}, {}
    for t in tracks:
        for n in range(races):
            p = os.path.join(out, "%s_t%d_r%d" % (var, t, n))
            if not (os.path.exists(p + ".csv") and os.path.exists(p + ".log")):
                continue
            ch, laps = chars_of(p + ".log"), load(p + ".csv")
            if not ch or len(laps) != 7:
                continue
            m = sum(laps.values()) / len(laps)
            for k, v in laps.items():
                res[ch[k]].append(v / m)
                per_track.setdefault(t, {}).setdefault(ch[k], []).append(v / m)
    return res, per_track

def stat(v):
    if not v:
        return 0.0, 0.0
    m = sum(v) / len(v)
    se = math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1) / len(v)) if len(v) > 1 else 0.0
    return m, se

def main():
    a = sys.argv[1:]

    def opt(name, default):
        return a[a.index(name) + 1] if name in a else default

    out = a[0]
    variants = [v.split("=", 1) for v in opt("--variants", "base=100").split(";")]
    cls, seconds = int(opt("--cls", "4")), float(opt("--seconds", "90"))
    tracks = [int(x) for x in opt("--tracks", "0,1,2,3,4,5,6,7").split(",")]
    races = int(opt("--races", "2"))
    exe_name = opt("--exe", "fps200.exe")
    os.makedirs(out, exist_ok=True)
    jobs = [(v, t, n) for n in range(races) for t in tracks for v in variants]
    if "--report" not in a:
        q = queue.Queue()
        for (name, spec), t, n in jobs:
            if not os.path.exists(os.path.join(out, "%s_t%d_r%d.csv" % (name, t, n))):
                q.put((name, spec, t, n))

        def worker(folder):
            exe = os.path.join(SANDBOX, folder, exe_name)
            while not os.path.exists(os.path.join(out, "stop")):
                try:
                    name, spec, t, n = q.get_nowait()
                except queue.Empty:
                    return
                base = os.path.join(out, "%s_t%d_r%d" % (name, t, n))
                tempo, _, smart = spec.partition("/")
                more = ["--char-tempo", tempo] + (["--char-smart", smart] if smart else [])
                if tempo == "eq":                      # "Gleich schnell" chosen: the computed tempos
                    more = ["--char-tempo", "100,100,150,120,100,180,110", "--chars-preset", "1"]
                if opt("--tune", ""):
                    more += ["--tune", opt("--tune", "")]
                for attempt in range(30):
                    r = subprocess.run([sys.executable, os.path.join(HERE, "ai_race.py"), exe, base + ".part", "--track", str(t),
                                        "--seconds", str(seconds), "--cls", str(cls), "--physics60", "--karts", "8",
                                        "--chars-on", "1111111", "--char", str((n + t) % 7)] + more,
                                       capture_output=True, text=True)
                    if r.returncode == 0 and os.path.exists(base + ".part"):
                        open(base + ".log", "w").write(r.stdout)
                        os.replace(base + ".part", base + ".csv")
                        print("done %s" % os.path.basename(base), flush=True)
                        break
                    print("   %s attempt %d failed: %s" % (os.path.basename(base), attempt + 1,
                                                          (r.stdout + r.stderr)[-200:].replace("\n", " ")), flush=True)
                    time.sleep(60)

        th = [threading.Thread(target=worker, args=(f,)) for f in ("game", "game2", "game3")]
        for t in th:
            t.start()
        for t in th:
            t.join()

    for name, spec in variants:
        res, per_track = ratios(out, name, tracks, races)
        n = len(res[0])
        print("%s (%s), %d races:" % (name, spec, n))
        order = sorted(range(7), key=lambda c: -stat(res[c])[0])
        for c in range(7):
            m, se = stat(res[c])
            tr = " ".join("t%d %.3f" % (t, stat(per_track[t].get(c, []))[0]) for t in sorted(per_track))
            print("  %-10s %.3f +- %.3f   %s" % (NAMES[c], m, se, tr))
        print("  order: %s" % " > ".join(NAMES[c] for c in order))

if __name__ == "__main__":
    main()
