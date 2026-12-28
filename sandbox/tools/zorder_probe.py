"""Does a test game stay behind the user's windows while it starts and runs?

usage: zorder_probe.py <test exe> [seconds after the menu, default 10]

Starts the build the usual way (optest.launch, so focusguard.py runs next to it) and samples
about every 5 ms, from the launch on, whether a visible window of that exe lies above the
foreground window in the z-order. Prints for how long it did, then takes a screenshot
(zorder_probe.png in the sandbox) to show the game still draws while it is behind.
Only observes; the game is ended afterwards.
"""
import ctypes
import ctypes.wintypes as wt
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H
import optest as O

u32 = ctypes.WinDLL("user32")
k32 = ctypes.WinDLL("kernel32")
u32.GetForegroundWindow.restype = wt.HWND
u32.GetTopWindow.restype = wt.HWND
u32.GetTopWindow.argtypes = [wt.HWND]
u32.GetWindow.restype = wt.HWND
u32.GetWindow.argtypes = [wt.HWND, wt.UINT]
u32.IsWindowVisible.argtypes = [wt.HWND]
u32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
k32.OpenProcess.restype = wt.HANDLE
k32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
k32.CloseHandle.argtypes = [wt.HANDLE]

_paths = {}


def exe_of(w):
    pid = wt.DWORD()
    u32.GetWindowThreadProcessId(w, ctypes.byref(pid))
    if pid.value not in _paths:
        path = ""
        h = k32.OpenProcess(0x1000, False, pid.value)
        if h:
            buf = ctypes.create_unicode_buffer(600)
            n = wt.DWORD(600)
            if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
                path = os.path.normcase(buf.value)
            k32.CloseHandle(h)
        _paths[pid.value] = path
    return _paths[pid.value]


def game_above_fg(exe):
    """True if a visible window of exe lies above the foreground window, None if exe has the foreground."""
    fg = u32.GetForegroundWindow()
    if not fg:
        return False
    if exe_of(fg) == exe:
        return None
    w = u32.GetTopWindow(None)
    for _ in range(1000):
        if not w or w == fg:
            return False
        if u32.IsWindowVisible(w) and exe_of(w) == exe:
            return True
        w = u32.GetWindow(w, 2)
    return False


def main():
    exe = os.path.abspath(sys.argv[1])
    seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0
    key = os.path.normcase(exe)
    res = {"above": 0.0, "cases": 0, "fg": 0, "n": 0}
    stop = threading.Event()

    def sample():
        last, prev = time.perf_counter(), False
        while not stop.is_set():
            now = time.perf_counter()
            a = game_above_fg(key)
            if a is None:
                res["fg"] += 1
            if a:
                res["above"] += now - last
                if not prev:
                    res["cases"] += 1
            prev = bool(a)
            res["n"] += 1
            last = now
            time.sleep(0.005)

    th = threading.Thread(target=sample, daemon=True)
    th.start()
    t0 = time.perf_counter()
    p = O.launch(exe)
    print("menu after %.1f s" % (time.perf_counter() - t0))
    t1 = time.perf_counter()
    while time.perf_counter() - t1 < seconds and p.poll() is None:
        time.sleep(0.1)
    stop.set()
    th.join()
    print("samples %d | game window above the foreground window: %.3f s in %d case(s) | game in the foreground: %d samples"
          % (res["n"], res["above"], res["cases"], res["fg"]))
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "zorder_probe.png")
    O.shot(out)
    print("screenshot:", out)
    H.kernel32.TerminateProcess(int(p._handle), H.STOP_CODE)


if __name__ == "__main__":
    main()
