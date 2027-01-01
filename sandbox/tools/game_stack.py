"""Where a test game of ours hangs: suspends its main thread a few times and prints the instruction and the return addresses on the stack
(read only, 32-bit). Used as: game_stack.sample(pid) -> list of (eip, [addresses in the exe]). Only for games started by the sandbox tools."""
import ctypes as ct
import struct
import time
from ctypes import wintypes as w

K = ct.WinDLL("kernel32", use_last_error=True)
K.OpenThread.restype = K.OpenProcess.restype = K.CreateToolhelp32Snapshot.restype = w.HANDLE


class TE(ct.Structure):
    _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("tid", w.DWORD), ("pid", w.DWORD), ("base", w.LONG), ("delta", w.LONG), ("flags", w.DWORD)]


def threads(pid):
    s = w.HANDLE(K.CreateToolhelp32Snapshot(4, 0))
    t = TE()
    t.size = ct.sizeof(t)
    out = []
    ok = K.Thread32First(s, ct.byref(t))
    while ok:
        if t.pid == pid:
            out.append(t.tid)
        ok = K.Thread32Next(s, ct.byref(t))
    K.CloseHandle(s)
    return out


def sample(pid, times=6, pause=0.1, lo=0x401000, hi=0x950000, raw=None):
    p = w.HANDLE(K.OpenProcess(0x0410, False, pid))
    out = []
    tid = threads(pid)[0]
    for _ in range(times):
        h = w.HANDLE(K.OpenThread(0x0002 | 0x0008, False, tid))
        K.Wow64SuspendThread(h)
        c = (ct.c_ubyte * 716)()                            # WOW64_CONTEXT
        struct.pack_into("<I", c, 0, 0x10007)
        K.Wow64GetThreadContext(h, c)
        eip, esp = struct.unpack_from("<I", c, 0xB8)[0], struct.unpack_from("<I", c, 0xC4)[0]
        buf, n = ct.create_string_buffer(2048), ct.c_size_t()
        K.ReadProcessMemory(p, ct.c_void_p(esp), buf, 2048, ct.byref(n))
        K.ResumeThread(h)
        K.CloseHandle(h)
        if raw is not None:
            raw.append(struct.unpack_from("<%dI" % (n.value // 4), buf))
        out.append((eip, [v for v in struct.unpack_from("<%dI" % (n.value // 4), buf) if lo <= v < hi][:14]))
        time.sleep(pause)
    K.CloseHandle(p)
    return out
