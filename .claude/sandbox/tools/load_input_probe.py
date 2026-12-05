"""When the frame loop runs relative to the loading screen and the first menu page (sandbox).

Samples a test game from its start: frames (the frame loop's QPC stamp at 0x87B110 changes once
per frame), the menu object and its page (menu+140h), the keyboard object (0x5E8534). Prints a
line whenever one of them changes. Read only.

usage: load_input_probe.py <exe in a game folder> [--secs 25]
"""
import ctypes
import os
import struct
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gameslot  # noqa: E402

k32 = ctypes.windll.kernel32


def main():
    exe = os.path.abspath(sys.argv[1])
    secs = float(sys.argv[sys.argv.index("--secs") + 1]) if "--secs" in sys.argv else 25.0
    # spawn returns only once the menu is up: sample in a thread from the pid file on
    pidfile = os.path.join(os.path.dirname(exe), "game.pid")
    if os.path.exists(pidfile):
        os.remove(pidfile)
    box = {}
    th = threading.Thread(target=lambda: box.setdefault("p", gameslot.spawn(exe)), daemon=True)
    th.start()
    while not os.path.exists(pidfile):
        time.sleep(0.001)
    time.sleep(0.01)
    pid = int(open(pidfile).read().strip())
    h = None
    t0 = time.perf_counter()
    frames, last_stamp, last = 0, None, None

    def rd(a, n=4):
        buf = ctypes.create_string_buffer(n)
        got = ctypes.c_size_t()
        if not k32.ReadProcessMemory(h, ctypes.c_void_p(a), buf, n, ctypes.byref(got)):
            return None
        return buf.raw

    def u32(a):
        b = rd(a)
        return struct.unpack("<I", b)[0] if b else None
    try:
        while time.perf_counter() - t0 < secs:
            if not h:
                h = k32.OpenProcess(0x0410, False, pid)
                if not h:
                    continue
            stamp = rd(0x87B110, 8)
            if stamp and stamp != last_stamp:
                if last_stamp is not None:
                    frames += 1
                last_stamp = stamp
            mgr = u32(0x5E851C)
            menu = u32(mgr + 4) if mgr else None
            page = u32(menu + 0x140) if menu else None
            kb = u32(0x5E8534)
            row = (bool(menu), page, bool(kb), frames > 0)
            if row != last:
                print("%7.3f s  frames %5d  menu %s  page %s  keyboard %s" % (
                    time.perf_counter() - t0, frames, row[0], page, row[2]), flush=True)
                last = row
            time.sleep(0.0005)
        print("%7.3f s  frames %5d (end)" % (time.perf_counter() - t0, frames))
    finally:
        th.join(70)
        if "p" in box and box["p"].poll() is None:
            box["p"].kill()


if __name__ == "__main__":
    main()
