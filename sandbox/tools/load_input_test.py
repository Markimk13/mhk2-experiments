"""No input from the loading (1.13): a key or mouse button held when the frame loop starts must
not count as a press in the main menu (sandbox; no keyboard, focus or mouse).

usage: load_input_test.py <build dir> [<build dir> ...] [--mouse]

For each build (a patcher output) it makes a test build (prep_class5.py) in a free game folder,
starts it and, as soon as the keyboard object exists (the first frame), has the game call its
own WM_KEYDOWN handler for Enter (0x4601F0 through the command slot, so on the game's thread,
within the first frames) and leaves the key down, as a key-up lost during the loading would.
--mouse instead sets the mouse's left button (0x460440(-1, -1, MK_LBUTTON)), as a WM_LBUTTONDOWN.
Three seconds later the menu must still be on the main menu (page 0), with "Rennmodus" not
opened. A build without the fix opens "Rennmodus" (page 4). Then the test lets the key (button)
go and presses it again: now the menu must open "Rennmodus", so later presses still count.
"""
import ctypes
import os
import struct
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gameslot     # noqa: E402
import ghosttest as T   # noqa: E402

k32 = ctypes.windll.kernel32
CALL_VA = 0x00884F60
KB_PTR, KB_KEYDOWN, KB_KEYUP = 0x005E8534, 0x004601F0, 0x00460210
MOUSE_GET, MOUSE_SET = 0x0045D350, 0x00460440


def run(build, mouse):
    exe = os.path.join(T.GAME, "load_input_test.exe")
    subprocess.run([sys.executable, os.path.join(HERE, "prep_class5.py"), os.path.join(build, "MHK2-XXL.exe"), exe, "60"],
                   check=True, stdout=subprocess.DEVNULL)
    T.restore()
    pidfile = os.path.join(T.GAME, "game.pid")
    if os.path.exists(pidfile):
        os.remove(pidfile)
    box = {}
    th = threading.Thread(target=lambda: box.setdefault("p", gameslot.spawn(exe)), daemon=True)
    th.start()
    while not os.path.exists(pidfile):
        time.sleep(0.001)
    time.sleep(0.01)
    h = None
    while not h:
        h = k32.OpenProcess(0x0438, False, int(open(pidfile).read().strip()))

    def rd(a, need=False):
        buf = ctypes.create_string_buffer(4)
        got = ctypes.c_size_t()
        ok = k32.ReadProcessMemory(h, ctypes.c_void_p(a), buf, 4, ctypes.byref(got))
        if need and not ok:
            raise SystemExit("read at %08X failed: the game is gone (exit code %s)" % (a, box["p"].poll() if "p" in box else "?"))
        return struct.unpack("<I", buf.raw)[0] if ok else 0

    def wr(a, data):
        got = ctypes.c_size_t()
        if not k32.WriteProcessMemory(h, ctypes.c_void_p(a), data, len(data), ctypes.byref(got)):
            raise SystemExit("write at %08X failed: error %d, game exit code %s" % (a, k32.GetLastError(), box["p"].poll() if "p" in box else "?"))

    try:
        t0 = time.time()
        while not rd(KB_PTR):
            if time.time() - t0 > 60:
                raise SystemExit("no keyboard object")
            time.sleep(0.0005)
        if mouse:
            # the mouse device is a singleton too: 0x45D350 has no arguments; call it through the
            # slot first, then its button setter
            wr(CALL_VA + 4, struct.pack("<II", 0, 0))
            wr(CALL_VA, struct.pack("<I", MOUSE_GET))
            while rd(CALL_VA):
                time.sleep(0.0005)
            dev = rd(CALL_VA + 0x24)
            wr(CALL_VA + 4, struct.pack("<IIiii", dev, 3, -1, -1, 1))
            wr(CALL_VA, struct.pack("<I", MOUSE_SET))
        else:
            wr(CALL_VA + 4, struct.pack("<III", rd(KB_PTR), 1, 0x0D))
            wr(CALL_VA, struct.pack("<I", KB_KEYDOWN))
        while rd(CALL_VA):
            time.sleep(0.0005)
        sync = rd(0x008850BC)
        time.sleep(3.0)
        page = rd(rd(rd(0x005E851C, True) + 4, True) + 0x140, True)

        def slot(func, ecx, *args):
            wr(CALL_VA + 4, struct.pack("<II%di" % len(args), ecx, len(args), *args))
            wr(CALL_VA, struct.pack("<I", func))
            while rd(CALL_VA):
                time.sleep(0.0005)
        if mouse:
            slot(MOUSE_SET, dev, -1, -1, 0)
            time.sleep(0.2)
            slot(MOUSE_SET, dev, -1, -1, 1)
            time.sleep(0.2)
            slot(MOUSE_SET, dev, -1, -1, 0)
        else:
            slot(KB_KEYUP, rd(KB_PTR), 0x0D)
            time.sleep(0.2)
            slot(KB_KEYDOWN, rd(KB_PTR), 0x0D)
            time.sleep(0.2)
            slot(KB_KEYUP, rd(KB_PTR), 0x0D)
        time.sleep(1.5)
        later = rd(rd(rd(0x005E851C, True) + 4, True) + 0x140, True)
        return page, sync, later
    finally:
        th.join(70)
        if "p" in box and box["p"].poll() is None:
            box["p"].kill()
        time.sleep(1.0)
        T.restore()


def main():
    a = sys.argv[1:]
    mouse = "--mouse" in a
    builds = [x for x in a if not x.startswith("--")]
    bad = 0
    for b in builds:
        page, sync, later = run(b, mouse)
        print("%-14s %s held in the first frames (sync frame %d): page %d -> %s; pressed again later: page %d -> %s" % (
            b, "left button" if mouse else "Enter", sync, page, "ok, main menu" if page == 0 else "OPENED page %d" % page,
            later, "ok, Rennmodus" if later == 4 else "NOT opened"), flush=True)
        bad += page != 0 or later != 4
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
