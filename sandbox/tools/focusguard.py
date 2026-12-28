"""Watch that the sandboxed test game does not keep the keyboard focus.

usage: focusguard.py <pid> [hwnd that had the focus before the launch]
       (started by optest.launch; ends with the game or after 20 minutes)

The test builds do not activate their window (prep_fps.py, no_activation). Should a window of
the game become the foreground window anyway, this script writes the handle of the window that
was in the foreground before into the game's hand-back slot; the game then passes the foreground
on itself, at its next frame (only the process that owns the foreground may do that).
It also keeps the game's window behind the user's windows (to_back; MHK2_WINDOW_FRONT=1 turns
that off). No code is put into the game's process.
When the game ends it writes one line with the exit code into gameexits.log (note_exit).
"""
import ctypes
import ctypes.wintypes as wt
import os
import struct
import sys
import time

LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "focusguard.log")
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
u32 = ctypes.WinDLL("user32", use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.WriteProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.GetExitCodeProcess.argtypes = [wt.HANDLE, ctypes.POINTER(wt.DWORD)]
k32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
k32.WaitForSingleObject.argtypes = [wt.HANDLE, wt.DWORD]
u32.GetForegroundWindow.restype = wt.HWND
u32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
u32.IsWindow.argtypes = [wt.HWND]
u32.GetWindow.restype = wt.HWND
u32.GetWindow.argtypes = [wt.HWND, wt.UINT]
u32.GetTopWindow.restype = wt.HWND
u32.GetTopWindow.argtypes = [wt.HWND]
u32.IsIconic.argtypes = [wt.HWND]
u32.IsWindowVisible.argtypes = [wt.HWND]
u32.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
u32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
u32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
u32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.UINT]

HWND_BOTTOM = wt.HWND(1)
BACK = os.environ.get("MHK2_WINDOW_FRONT") != "1"   # set it to 1 to watch a test game in front

HANDBACK_VA = 0x00884F90            # the test build's hand-back slot (prep_fps.py)
SHELL_CLASSES = ("Progman", "WorkerW", "Shell_TrayWnd")
ACCESS = 0x0008 | 0x0010 | 0x0020 | 0x1000 | 0x100000   # write (two rights) and read memory, query limited information, wait
CRASH_VA = 0x00884FEC               # the test build's note of a crash (prep_fps.crash_note)


def owner(hwnd):
    p = wt.DWORD()
    u32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
    return p.value


def below(pid):
    """First ordinary visible window under the game's windows in the z-order."""
    w = u32.GetTopWindow(None)
    seen_game = False
    for _ in range(500):
        if not w:
            break
        if owner(w) == pid:
            seen_game = True
        elif seen_game and u32.IsWindowVisible(w) and not u32.IsIconic(w):
            r = wt.RECT()
            u32.GetWindowRect(w, ctypes.byref(r))
            c = ctypes.create_unicode_buffer(100)
            u32.GetClassNameW(w, c, 100)
            tool = u32.GetWindowLongW(w, -20) & 0x80
            if not tool and r.right - r.left > 200 and r.bottom - r.top > 100 and c.value not in SHELL_CLASSES:
                return w
        w = u32.GetWindow(w, 2)
    return None


def to_back(pid, fg):
    """Put the game's visible windows that lie above the foreground window at the bottom of the
    z-order. A window that is shown without activation still comes up on top of the others;
    this sends it behind the user's windows (it keeps drawing, and optest.shot copies its own
    surface, so screenshots still work). Only the z-order changes: no activation, no move."""
    w = u32.GetTopWindow(None)
    for _ in range(500):
        if not w or w == fg:
            return
        nxt = u32.GetWindow(w, 2)                        # GW_HWNDNEXT, read before w moves
        if owner(w) == pid and u32.IsWindowVisible(w) and not u32.GetWindowLongW(w, -20) & 0x8:   # not WS_EX_TOPMOST
            u32.SetWindowPos(w, HWND_BOTTOM, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010 | 0x0200)
        w = nxt                                          # NOSIZE | NOMOVE | NOACTIVATE | NOOWNERZORDER


def rd(h, addr, n):
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t()
    return buf.raw if k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got)) else None


def crash_text(h):
    """The place of a crash (None: none): exception, address, registers, and what looks like return addresses into
    the game's code on the stack, innermost first."""
    p = rd(h, CRASH_VA, 4)
    p = struct.unpack("<I", p)[0] if p else 0
    two = rd(h, p, 8) if p else None
    if not two:
        return None
    rec, ctx = struct.unpack("<II", two)
    r, c = rd(h, rec, 0x20), rd(h, ctx, 0xCC)
    if not r or not c:
        return "exception, its record is not readable"
    code, _, _, at, n, a0, a1 = struct.unpack_from("<7I", r)
    regs = dict(zip("edi esi ebx edx ecx eax ebp eip cs efl esp".split(), struct.unpack_from("<11I", c, 0x9C)))
    text = "exception %08X at %08X" % (code, at)
    if n >= 2:
        text += " (%s %08X)" % ({0: "read", 1: "write", 8: "execute"}.get(a0, a0), a1)
    text += " | " + " ".join("%s %08X" % (k, regs[k]) for k in "eax ebx ecx edx esi edi ebp esp".split())
    stack = b""
    while len(stack) < 0x1000:
        part = rd(h, regs["esp"] + len(stack), 0x40)
        if not part:
            break
        stack += part
    code_ = [v for v in struct.unpack("<%dI" % (len(stack) // 4), stack) if 0x401000 <= v < 0x594000 or 0x8C0000 <= v < 0x8EB000]
    return text + " | stack " + " ".join("%08X" % v for v in code_[:40])


def note_exit(h, pid, path, t0, crash):
    """One line per ended test game in gameexits.log: exit code and what it means. The log.txt of a game that no
    test stopped is kept in runs\\gone, because the next start in that folder deletes it."""
    import shutil

    import harness as H
    code = wt.DWORD()
    k32.GetExitCodeProcess(h, ctypes.byref(code))
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    kept = ""
    if code.value != H.STOP_CODE:
        gone = os.path.join(os.path.dirname(LOG), "runs", "gone")
        kept = os.path.join(gone, "%s_%d.txt" % (time.strftime("%Y%m%d_%H%M%S"), pid))
        try:
            os.makedirs(gone, exist_ok=True)
            shutil.copyfile(os.path.join(os.path.dirname(path), "log.txt"), kept)
        except OSError:
            kept = "no log.txt"
    with open(os.path.join(os.path.dirname(LOG), "gameexits.log"), "a", encoding="utf-8") as f:
        f.write("%s pid %d %s after %.1f s: %s (%08X) %s\n%s"
                % (stamp, pid, path, time.time() - t0, H.exit_text(code.value), code.value, kept,
                   "    %s\n" % crash if crash else ""))


def main():
    pid = int(sys.argv[1])
    h = k32.OpenProcess(ACCESS, False, pid)
    if not h:
        return
    buf, size = ctypes.create_unicode_buffer(600), wt.DWORD(600)
    k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
    t0 = time.time()
    last_other = int(sys.argv[2]) if len(sys.argv) > 2 else None
    t_end = time.time() + 20 * 60
    crash = None
    while time.time() < t_end:
        code = wt.DWORD()
        crash = crash or crash_text(h)
        if not k32.GetExitCodeProcess(h, ctypes.byref(code)) or code.value != 259:
            break
        fg = u32.GetForegroundWindow()
        if fg and owner(fg) != pid and BACK:
            to_back(pid, fg)
        if fg and owner(fg) == pid:
            ok = last_other and u32.IsWindow(last_other) and owner(last_other) != pid
            target = last_other if ok else below(pid)
            if target:
                n = ctypes.c_size_t()
                k32.WriteProcessMemory(h, ctypes.c_void_p(HANDBACK_VA), struct.pack("<I", target), 4, ctypes.byref(n))
                try:                    # so a test run can tell whether the game ever held the foreground
                    with open(LOG, "a") as f:
                        f.write("%s pid %d was in the foreground, handed back to %#x\n" % (time.strftime("%H:%M:%S"), pid, target))
                except OSError:
                    pass
                time.sleep(0.05)
        elif fg:
            last_other = fg
        time.sleep(0.01)
    while k32.WaitForSingleObject(h, 500) != 0:
        crash = crash or crash_text(h)
    note_exit(h, pid, buf.value, t0, crash)


if __name__ == "__main__":
    main()
