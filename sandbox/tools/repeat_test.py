r"""Repeat tests to see how often each fails: a flaky one, before and after its repair.

usage: repeat_test.py <run name> <n> [--games 6] "<tool.py args>" ["<tool.py args>" ...]

Every command runs <n> times, mixed with the others, one process per game folder (game, game2, ...; the tool gets it as
MHK2_GAME). {out} in a command becomes a folder of its own per run, {game} the name of the game folder. Logs and pictures: runs\<run name>\. At the end, per command:
runs, failures, the failed checks with how often; and every game that no test stopped (gameexits.log). A file "stop" in the
run's folder ends it after the running ones. What measures speeds: --games 3.
"""
import collections
import os
import queue
import re
import shlex
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SANDBOX = os.path.dirname(HERE)
BAD = re.compile(r"^\s*(FAIL\b.*|PROBLEM.*|FAILED.*|\w*(?:Error|GameGone|Exception)\b: .*|SystemExit.*|.*did not reach the menu.*)", re.M)


def main():
    a = sys.argv[1:]
    games = 6
    if "--games" in a:
        i = a.index("--games")
        games = int(a[i + 1])
        del a[i:i + 2]
    out, n, cmds = os.path.join(SANDBOX, "runs", a[0]), int(a[1]), a[2:]
    os.makedirs(out, exist_ok=True)
    exits = os.path.join(SANDBOX, "gameexits.log")
    at = os.path.getsize(exits) if os.path.exists(exits) else 0
    todo, res, lock = queue.Queue(), collections.defaultdict(list), threading.Lock()
    for k in range(n):
        for c, cmd in enumerate(cmds):
            todo.put((k, c, cmd))

    def work(folder):
        env = dict(os.environ, MHK2_GAME=folder, MHK2_MAX_GAMES=str(games), PYTHONIOENCODING="utf-8")
        while not os.path.exists(os.path.join(out, "stop")):
            try:
                k, c, cmd = todo.get_nowait()
            except queue.Empty:
                return
            name = "%02d_%02d" % (c, k)
            d = os.path.join(out, name)
            os.makedirs(d, exist_ok=True)
            argv = shlex.split(cmd.replace("{out}", d.replace("\\", "/")).replace("{game}", folder))
            t0 = time.time()
            log = os.path.join(out, name + ".log")
            with open(log, "w", encoding="utf-8") as f:
                rc = subprocess.run([sys.executable, "-u", os.path.join(HERE, argv[0])] + argv[1:], cwd=os.path.dirname(SANDBOX), env=env,
                                    stdout=f, stderr=subprocess.STDOUT).returncode
            bad = [m.strip() for m in BAD.findall(open(log, encoding="utf-8", errors="replace").read())]
            with lock:
                res[c].append((name, rc, bad))
                print("%s %-6s %s %4.0f s rc %d %s%s" % (time.strftime("%H:%M:%S"), folder, name, time.time() - t0, rc, cmd[:60],
                                                         "".join("\n      " + b[:230] for b in bad[:6])), flush=True)

    ths = [threading.Thread(target=work, args=("game%s" % (i or ""),)) for i in [0] + list(range(2, games + 1))]
    for t in ths:
        t.start()
        time.sleep(0.3)
    for t in ths:
        t.join()
    print("\n== per command")
    for c, cmd in enumerate(cmds):
        rs = res[c]
        print("%d of %d runs failed: %s" % (sum(1 for _, rc, bad in rs if rc or bad), len(rs), cmd))
        for text, cnt in collections.Counter(re.sub(r"\d{3,}", "N", b)[:200] for _, _, bad in rs for b in set(bad)).most_common(12):
            print("   %dx %s" % (cnt, text))
    if os.path.exists(exits):
        with open(exits, encoding="utf-8") as f:
            f.seek(at)
            new = f.read().splitlines()
        gone = [k for k, line in enumerate(new) if line[:1].isdigit() and "stopped by a test" not in line]
        print("== games that no test stopped: %d" % len(gone))
        for k in gone:
            print(new[k] + ("\n" + new[k + 1] if k + 1 < len(new) and new[k + 1].startswith("    ") else ""))


if __name__ == "__main__":
    main()
