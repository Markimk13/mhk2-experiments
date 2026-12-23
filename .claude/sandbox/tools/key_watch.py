"""Where do the keys go in the user's real game? Waits for a real MHK2-XXL.exe (not a sandbox one) and writes down, every 20 ms,
what changes: the foreground window's program, the active and the focused window of the game's thread, its two "in front" bytes,
the menu's page and selection, and the arrow / Enter / Esc keys, as Windows has them and as the game's own maps have them. Read only: no input, no focus, no writes. Only these
six keys are looked at, and only while the game runs.

usage: key_watch.py [seconds to wait for the game, default 7200] [seconds to watch, default 90]"""
import ctypes, ctypes.wintypes as wt, os, struct, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gameslot
u, k = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
k.OpenProcess.restype = wt.HANDLE
u.GetForegroundWindow.restype = wt.HWND
KEYS = {0x26: "up", 0x28: "down", 0x25: "left", 0x27: "right", 0x0D: "enter", 0x1B: "esc"}


class GTI(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("flags", wt.DWORD)] + [(n, wt.HWND) for n in ("active", "focus", "capture", "menu", "move", "caret")] + [("rc", wt.RECT)]


def main():
    wait, watch = [float(x) for x in (sys.argv[1:] + ["7200", "90"][len(sys.argv) - 1:])[:2]]
    t0 = time.time()
    while True:
        real = [g for g in gameslot.games() if g["real"] or os.environ.get("WATCH_ANY")]
        if real:
            break
        if time.time() - t0 > wait:
            return print("no real game was started")
        time.sleep(1)
    pid = real[0]["pid"]
    h = wt.HANDLE(k.OpenProcess(0x1010, False, pid))

    def rd(a, n=4):
        b, got = ctypes.create_string_buffer(n), ctypes.c_size_t()
        k.ReadProcessMemory(h, ctypes.c_void_p(a), b, n, ctypes.byref(got))
        return b.raw if n != 4 else struct.unpack("<I", b.raw)[0]

    def owner(w):
        p = wt.DWORD()
        t = u.GetWindowThreadProcessId(wt.HWND(w), ctypes.byref(p)) if w else 0
        return p.value, t

    def cls(w):
        c = ctypes.create_unicode_buffer(60)
        u.GetClassNameW(wt.HWND(w), c, 60)
        return "%X %s" % (w, c.value) if w else "none"

    def program(p):
        ph = wt.HANDLE(k.OpenProcess(0x1000, False, p))
        b, n = ctypes.create_unicode_buffer(300), wt.DWORD(300)
        k.QueryFullProcessImageNameW(ph, 0, b, ctypes.byref(n)); k.CloseHandle(ph)
        return os.path.basename(b.value)

    def tree(addr):
        """The keys of a std::map / std::set of the keyboard object (nodes: left, parent, right, key)."""
        head, out, todo = rd(addr + 4), [], []
        if head:
            todo = [rd(head + 4)]
        while todo and len(out) < 40:
            n = todo.pop()
            if n and n != head:
                out.append(rd(n + 12)); todo += [rd(n), rd(n + 8)]
        return sorted(KEYS.get(x, "%X" % x) for x in out if x in KEYS)

    t0, last = time.time(), None
    print("the game: pid %d" % pid, flush=True)
    while time.time() - t0 < watch:
        code = wt.DWORD(); k.GetExitCodeProcess(h, ctypes.byref(code))
        if code.value != 259:
            print("%6.2f the game ended" % (time.time() - t0)); break
        w = rd(0x87B0C8)
        g = GTI(); g.cb = ctypes.sizeof(g)
        u.GetGUIThreadInfo(owner(w)[1] if w else 0, ctypes.byref(g))
        fg = u.GetForegroundWindow()
        fp = owner(fg)[0]
        kb, m = rd(0x5E8534), rd(rd(0x5E851C) + 4) if rd(0x5E851C) else 0
        now = ("foreground %s %s" % ("THE GAME" if fp == pid else program(fp), cls(fg) if fp == pid else ""),
               "window %s" % cls(w), "active %s" % cls(g.active), "focus %s" % cls(g.focus), "bytes %d %d" % (rd(0x5C4F94) & 255, rd(0x87B0DE) & 255),
               "page %d item %d" % (rd(m + 0x140), struct.unpack("<i", struct.pack("<I", rd(m + 0x148)))[0]) if m else "no menu",
               "windows has %s" % [n for v, n in KEYS.items() if u.GetAsyncKeyState(v) & 0x8000],
               "game has %s" % (tree(kb + 0x10) if kb else "no keyboard"))
        if now != last:
            print("%6.2f" % (time.time() - t0), " | ".join(x for i, x in enumerate(now) if last is None or x != last[i]), flush=True)
            last = now
        time.sleep(.02)


main()
