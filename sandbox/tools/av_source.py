"""A window that shows the time as a bar code and plays a tone burst at each full second, to measure a
recording of race_recorder.py (picture against sound, pauses) without the game (sandbox).

usage: av_source.py SECONDS [FROM-TO ...]    (prints its window handle and start time; rec_pause_test.py starts and reads it)

The picture: 32 squares, the milliseconds of time.time() modulo 2^31 as bits (the last square is the
inverse of the first, a check). The sound: 1 kHz for 60 ms from each full second of time.time() on, at
24 of 32767 (-63 dB: nobody hears it on the speakers, the recorder does). Windows plays it about 80 ms
later (its packets reach the recorder 81 to 86 ms after the full second). The window never takes the
focus and lies behind all others. FROM-TO: seconds after the start in which it draws nothing, as the game
does while it is not in front (Windows then delivers no picture at all to a capture).
"""
import ctypes
import ctypes.wintypes as W
import math
import struct
import sys
import threading
import time

u32, g32, k32, mm = (ctypes.WinDLL(n) for n in ("user32", "gdi32", "kernel32", "winmm"))
WIDTH, HEIGHT, N, SQ = 640, 480, 32, 80          # 8 x 4 squares of 80 pixels, from the top left
RATE, TONE, BURST, AMP = 48000, 1000, 0.060, 24
PROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
u32.DefWindowProcW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
u32.DefWindowProcW.restype = ctypes.c_ssize_t
u32.CreateWindowExW.restype = W.HWND
u32.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD] + [ctypes.c_int] * 4 + [
    W.HWND, W.HMENU, W.HMODULE, ctypes.c_void_p]
u32.GetDC.restype = W.HDC
u32.GetDC.argtypes = u32.UpdateWindow.argtypes = [W.HWND]
u32.ShowWindow.argtypes = [W.HWND, ctypes.c_int]
u32.SetWindowPos.argtypes = [W.HWND, W.HWND] + [ctypes.c_int] * 4 + [W.UINT]
g32.StretchDIBits.argtypes = [W.HDC] + [ctypes.c_int] * 8 + [ctypes.c_char_p, ctypes.c_char_p, W.UINT, W.DWORD]
k32.GetModuleHandleW.restype = W.HMODULE
k32.GetModuleHandleW.argtypes = [W.LPCWSTR]


class WNDCLASS(ctypes.Structure):
    _fields_ = [("style", W.UINT), ("proc", PROC), ("a", ctypes.c_int), ("b", ctypes.c_int), ("inst", W.HMODULE),
                ("icon", W.HANDLE), ("cursor", W.HANDLE), ("brush", W.HANDLE), ("menu", W.LPCWSTR), ("name", W.LPCWSTR)]


class WAVEFORMATEX(ctypes.Structure):
    _fields_ = [("tag", W.WORD), ("ch", W.WORD), ("rate", W.DWORD), ("bytes", W.DWORD), ("align", W.WORD),
                ("bits", W.WORD), ("size", W.WORD)]


class WAVEHDR(ctypes.Structure):
    _fields_ = [("data", ctypes.c_char_p), ("len", W.DWORD), ("rec", W.DWORD), ("user", ctypes.c_void_p),
                ("flags", W.DWORD), ("loops", W.DWORD), ("next", ctypes.c_void_p), ("res", ctypes.c_void_p)]


def play(seconds):
    """One buffer for the whole run, so its samples lie at fixed distances."""
    out = ctypes.c_void_p()
    fmt = WAVEFORMATEX(1, 1, RATE, RATE * 2, 2, 16, 0)
    if mm.waveOutOpen(ctypes.byref(out), W.UINT(0xFFFFFFFF), ctypes.byref(fmt), None, None, 0):
        print("no sound device", flush=True)
        return
    n = int(seconds * RATE)
    pcm = bytearray(2 * n)
    start = time.time() + 0.05 + seconds * 0.002
    burst = b"".join(struct.pack("<h", round(AMP * math.sin(2 * math.pi * TONE * i / RATE)))
                     for i in range(int(BURST * RATE)))
    s = math.ceil(start)
    while s - start < seconds - 1:
        i = 2 * int((s - start) * RATE)
        pcm[i:i + len(burst)] = burst
        s += 1
    hdr = WAVEHDR(bytes(pcm), len(pcm))
    mm.waveOutPrepareHeader(out, ctypes.byref(hdr), ctypes.sizeof(hdr))
    time.sleep(max(0, start - time.time()))
    mm.waveOutWrite(out, ctypes.byref(hdr), ctypes.sizeof(hdr))
    time.sleep(seconds)


def main():
    seconds = float(sys.argv[1])
    still = [tuple(map(float, x.split("-"))) for x in sys.argv[2:]]
    proc = PROC(lambda h, m, w, l: u32.DefWindowProcW(h, m, w, l))
    inst = k32.GetModuleHandleW(None)
    wc = WNDCLASS(proc=proc, inst=inst, name="mhk2_av_source")
    u32.RegisterClassW(ctypes.byref(wc))
    hwnd = u32.CreateWindowExW(0x08000000 | 0x80, "mhk2_av_source", "av_source", 0x80000000, 40, 40, WIDTH, HEIGHT,
                               None, None, inst, None)           # WS_EX_NOACTIVATE | TOOLWINDOW, WS_POPUP
    u32.SetWindowPos(hwnd, W.HWND(1), 0, 0, 0, 0, 0x13)          # at the bottom, not activated
    u32.ShowWindow(hwnd, 4)                                      # SW_SHOWNOACTIVATE
    u32.SetWindowPos(hwnd, W.HWND(1), 0, 0, 0, 0, 0x13)
    threading.Thread(target=play, args=(seconds,), daemon=True).start()
    dc = u32.GetDC(hwnd)
    head = struct.pack("<IiiHHIIiiII", 40, 8, -6, 1, 32, 0, 0, 0, 0, 0, 0)
    msg = W.MSG()
    mm.timeBeginPeriod(1)
    t0 = time.time()
    print(hwnd, t0, flush=True)
    while time.time() - t0 < seconds:
        while u32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
            u32.DispatchMessageW(ctypes.byref(msg))
        if any(a <= time.time() - t0 < b for a, b in still):
            time.sleep(0.004)
            continue
        ms = int(time.time() * 1000) & 0x7FFFFFFF
        bits = [ms >> k & 1 for k in range(31)]
        bits.append(1 - bits[0])
        px = b"".join(struct.pack("<I", 0xFFFFFF * b) for b in bits) + bytes(4 * 16)
        g32.StretchDIBits(dc, 0, 0, WIDTH, HEIGHT, 0, 0, 8, 6, px, head, 0, 0x00CC0020)
        g32.GdiFlush()
        time.sleep(0.004)


if __name__ == "__main__":
    main()
