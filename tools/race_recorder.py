"""Record your races of Moorhuhn Kart 2 XXL: data, video and sound, next to the running game.

usage: race_recorder.py [out dir] [--exe MHK2-XXL.exe] [--once] [--data | --no-data] [--video]
                        [--audio] [--merge] [--quality normal]

The window race_recorder.pyw does the same with checkboxes. In the release zip, both lie in
recordings\\ of the game folder (next to MHK2-XXL.exe). Without an out dir they record into their
own folder: videos and sound into video\\, the race data into data\\. With an out dir, the race
data goes into that folder itself.

It only reads the game's memory (OpenProcess with read rights): no input, no focus, no writes, so
it can run while you play, in a window or in fullscreen. It waits for the game (process name
--exe), records while the game runs and waits for the next start (--once: stops after the first
race).

--data (default; --no-data switches it off) writes for each race
  <data dir>\\<date>_<time>_c<class>_t<track>.csv   one row per kart per game frame
  <data dir>\\<date>_<time>_c<class>_t<track>.json  class, track, mode, championship, tuning values, characters
The race object lives on between races, so a race ends when its clock jumps back or its list of
cars changes; a pause or the menu just stops the clock. Columns:
  t        race time (s)              kart     index in the race (0 = player 1)
  x y z    position                   vx vy vz velocity
  prog     the kart's progress along the track (laps, fractional), the value the AI compares
  thr brk steer   the computer kart's controller outputs (empty for human karts)
  item     the power-up the kart holds (car+270h, -1 = none; the AI decides from it when to use one)
  stuck    a computer kart's stuck check (controller +9Ch): 0 driving, 1 backing out, 2 trying again
  moved    the distance it has summed up in the current check (controller +90h)
  cstate ctimer   the car's state (car+29Ch; 0 normal, other values for crashes, power-ups, ...)
           and the timer at car+2D4h
  lat      the kart's place across the road as the path planner counts it (car+22Ch; 0.5 = middle)
  pathprog the kart's place along the track path (car+224h, 0..1; on Sumpf half a lap behind prog)
  surf0..3 the ground under each wheel (wheel+14h: index into the track's materials, -1 = none;
           the race's .json lists them as "surfaces": lat friction, roll friction, material resistance)
  c0..3 load0..3  wheel contact in the last physics step (wheel+18h) and load (wheel+40h)
  ux uy uz fx fy fz  the kart's up and forward axes
  phase    the race phase (car+2D0h; 2 = racing: the stats count only then)
  lap      the laps done (car+264h; the patch starts that counter at 3 minus the laps of the race)   active  the power-up working now (car+274h: 2 Blaulicht, 3 Schutzschild)
and, in player 1's rows only, what the patch's stats count in this race (patch 1.12 or newer; the
clocks need 1.13; zeros with an older exe), the numbers the debug display shows
(patch_200cc.py --debug-hud on):
  ncrash crash_t crash_anim   crashes (Unfälle), the race clock of the last one, the animation it
                              turned into (16..19 a crash, 20 a reset)
  nused used_t     power-ups fired, the clock of the last one
  nhit hit_t       hits taken, the clock of the last one
  ngiven given_t   hits given, the clock of the last one
  rflags rtop      RT_FLAGS (1 crash, 2 hit, 4 fired) and this race's top speed (units/s; x 3.6 = km/h)
A recording holds no player name, folder or PC name: only game values and file names.

--video films the game window with ffmpeg while the game runs, menus included, at the game's own
resolution:
  <out dir>\\video\\<YYYY-MM-DD HH-MM-SS>.mkv   (and a .json with the capture's start time to the
                                               millisecond, and ffmpeg's .log)
and every race's .json gets "video" (the file) and "video_t" (second of the video at race time 0).
While the player has switched to another program, the game stands still by itself, and picture and
sound pause until the player is back. The game's pause page stays in the video. Both stop the race
clock, so no rows are written meanwhile; the race's .json then gets "shifts", a list of
[race time, seconds]: from that race time on, the video is so many seconds later than
"video_t" + race time (the sound the same with "audio_t"). media_time() below does the sum.
It uses Windows' window capture (ffmpeg's gfxcapture): only the game window, also while other
windows cover it, no mouse cursor. H.264 by the first encoder that works: NVIDIA NVENC, AMD AMF,
Intel Quick Sync, else libx264 on the CPU. If the game makes a new window (resolution change), a
new file starts. MKV, so a file stays playable if the recorder is killed. At "video_t" the game's
clock shows 0:00:00 to 0:00:03.
--quality high|normal|small or a base value (lower = better, bigger; default normal). Each encoder
gets its own setting from the base value: AMF qp_i/qp_p/qp_b = q/q+2/q+4, NVENC cq q+1, QSV q+2,
libx264 crf q. At 800x600 with AMF:
  high   20   ~70-80 MB per minute   no visible loss
  normal 24   ~50 MB                 looks the same as high side by side
  small  28   ~35 MB                 sand and grass textures a bit smoother

--audio records the game's sound, and only the game's (Windows' process loopback, procaudio.py;
no chat, no notifications), from attaching to the game until it ends:
  <out dir>\\video\\<YYYY-MM-DD HH-MM-SS>.m4a  AAC 192 kbit/s, 48 kHz stereo (and .audio.json, .audio.log)
The file runs on the wall clock (silence where the game plays nothing) and pauses with the picture. Every video's .json gets
"audio" and "audio_offset" (second of the audio at second 0 of the video), every race "audio" and
"audio_t".

--merge (the window always does it) keeps only the final files. With --video and --audio it puts
the sound under each video when the game ends: one .mkv with picture and sound, no re-encoding.
When the merged file checks out (a video and a sound stream, as long as the video), the separate
files (.m4a, the .json and .log files of video and sound) are deleted, so only the .mkv is left.
If a merge fails, they all stay. With only one of video and sound, their .json and .log go.

Video and sound need ffmpeg: winget install Gyan.FFmpeg (or https://ffmpeg.org/download.html, with
ffmpeg.exe on the PATH). Data needs nothing but Python 3.
"""
import argparse
import ctypes
import ctypes.wintypes as W
import datetime
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)                 # procaudio.py lies next to this file
# In the release zip the recorder lies in <game folder>\recordings and records into its own folder:
# videos into video\, the race data into data\ (DATA_SUB), the window's choices beside the scripts.
DEFAULT_OUT = HERE
LANGUAGE_AT = 0x2BE4            # settings.dat: the language set in the game (the patcher's LANG_MARK - 4): its two letters, then "LG"
DATA_SUB = "data"
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
u32 = ctypes.WinDLL("user32", use_last_error=True)
u32.IsIconic.argtypes = u32.IsWindowVisible.argtypes = [W.HWND]
u32.GetAncestor.argtypes, u32.GetAncestor.restype = [W.HWND, W.UINT], W.HWND
READ_ACCESS = 0x0010 | 0x0400        # PROCESS_VM_READ | PROCESS_QUERY_INFORMATION
# the patch's stats of this race (patch_200cc.py): RT_FLAGS; RT_N_CRASH, RT_TOP, RT_N_USED, RT_N_GIVEN,
# RT_N_HIT; DBG_CRASH_T, _ANIM, _PREV, DBG_USED_T, _ITEM, DBG_HIT_T, _TYPE, DBG_GIVEN_T
RT_FLAGS, RT_N, DBG = 0x008851BC, 0x008851E0, 0x00885410

MAX_CARS = 64                         # a sane car list (the patch races up to 50 karts, issue #16)
RACE = 0x005E8520                    # race object: +10h/+14h vector of the cars, +20h race time
GP = 0x005E84EC                      # GameParameters
AI_VTABLE = 0x00598C94               # the computer karts' controller class (constructor 0x43ABE0)
# The game's frame loop (0x472D40) does nothing (no picture, no race clock) while its window is minimized or
# hidden, while IN_FRONT is 0, or in fullscreen while ACTIVE is 0: the Windows key takes the activation and
# leaves the focus. Windowed the loop sets ACTIVE back to 1 at each call, so a 0 that lasts means a stop too.
IN_FRONT = 0x005C4F94                # byte: the game's window has the focus (WM_SETFOCUS 1, WM_KILLFOCUS 0)
ACTIVE = 0x0087B0DE                  # byte: the game is the active program (WM_ACTIVATE)
GAME_WINDOW = 0x0087B0C8             # the game's window (a child of its frame window)

# --quality: a base value q, lower = better and bigger (constant quality). Sizes: see the module doc.
QUALITY = {"high": 20, "normal": 24, "small": 28}
DEFAULT_QUALITY = "normal"
NO_WINDOW = 0x08000000               # CREATE_NO_WINDOW: ffmpeg gets no console, so it can never take the focus


def parse_quality(text):
    """'high', 'normal', 'small' or a base value 0..47 -> the base value; ValueError otherwise."""
    if text in QUALITY:
        return QUALITY[text]
    if str(text).isdigit() and 0 <= int(text) <= 47:
        return int(text)
    raise ValueError("quality: high, normal, small or a number 0..47 (lower = better, bigger)")


# The recorder's settings, each described once: the command line and the window
# (race_recorder.pyw) are both built from this list, so a new setting needs one entry here.
#   key        name in Recorder's options and in recordings\recorder.json (the window's last choices)
#   kind       "switch" (on / off) or "choice" (one of `choices`: value, German label, English label, size)
#   cli        default on the command line; ui: default in the window
#   window     False: not shown in the window (it sets the value itself, see the note)
#   ffmpeg     True: needs ffmpeg (greyed out in the window without it)
#   needs      key of a switch that must be on for this setting to count (greyed out in the window)
#   de / en    label in the window; help: the line of --help
#   size       (German, English) how much disk space it takes, shown next to it in the window
#   size_from  key of a choice whose selected entry gives the size (the video: its quality)
SETTINGS = [
    {"key": "data", "kind": "switch", "cli": True, "ui": False, "de": "Daten", "en": "Data",
     "size": ("~0,6 MB/min je Kart", "~0.6 MB/min per kart"),
     "help": "write every kart's values of every frame as .csv, one per race (default on; --no-data: off)"},
    {"key": "video", "kind": "switch", "cli": False, "ui": True, "ffmpeg": True, "de": "Video", "en": "Video",
     "size_from": "quality",
     "help": "film the game window (.mkv)"},
    {"key": "audio", "kind": "switch", "cli": False, "ui": True, "ffmpeg": True, "de": "Ton", "en": "Sound",
     "size": ("~1,4 MB/min", "~1.4 MB/min"),
     "help": "record the game's sound (.m4a)"},
    {"key": "quality", "kind": "choice", "cli": DEFAULT_QUALITY, "ui": DEFAULT_QUALITY, "needs": "video",
     "choices": [("high", "hoch", "high", "~75 MB/min"), ("normal", "normal", "normal", "~50 MB/min"),
                 ("small", "klein", "small", "~35 MB/min")],
     "parse": parse_quality, "de": "Qualität", "en": "Quality",
     "help": "video quality: high (~75 MB/min), normal (~50), small (~35) or a base value 0..47"},
    # the window always keeps only the final files
    {"key": "merge", "kind": "switch", "cli": False, "ui": True, "window": False, "de": "", "en": "",
     "help": "keep only the final files: when the game ends, put the sound under the video, "
             "then delete the separate sound and the sync and log files"},
]


def default_options(where="cli"):
    return {s["key"]: s[where] for s in SETTINGS}


class PE32(ctypes.Structure):
    _fields_ = [("dwSize", W.DWORD), ("cntUsage", W.DWORD), ("th32ProcessID", W.DWORD),
                ("th32DefaultHeapID", ctypes.c_void_p), ("th32ModuleID", W.DWORD), ("cntThreads", W.DWORD),
                ("th32ParentProcessID", W.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", W.DWORD),
                ("szExeFile", ctypes.c_char * 260)]


def set_language(settings):
    """The language set in the game, two letters, out of its settings.dat; None: not set (the game takes that of Windows)."""
    try:
        with open(settings, "rb") as f:
            f.seek(LANGUAGE_AT)
            second, first, mark = struct.unpack("<cc2s", f.read(4))
    except (OSError, struct.error):
        return None
    return (first + second).decode("ascii", "replace") if mark == b"LG" else None


def exe_path(pid):
    """The full path of a process's exe, or None (no rights, or it ended)."""
    h = k32.OpenProcess(0x1000, False, pid)            # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return None
    try:
        buf = ctypes.create_unicode_buffer(1024)
        n = W.DWORD(len(buf))
        return buf.value if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) else None
    finally:
        k32.CloseHandle(h)


def find_pid(name, folder=None):
    """The process id of a running exe of this name, or None. folder: only an exe in that folder
    (the recorder's own game, not another copy of the game that runs at the same time)."""
    want = os.path.normcase(os.path.abspath(folder)) if folder else None
    snap = k32.CreateToolhelp32Snapshot(2, 0)
    e = PE32()
    e.dwSize = ctypes.sizeof(PE32)
    ok = k32.Process32First(snap, ctypes.byref(e))
    pid = None
    while ok:
        if e.szExeFile.decode("latin-1").lower() == name.lower():
            path = exe_path(e.th32ProcessID) if want else None
            if not want or (path and os.path.normcase(os.path.dirname(path)) == want):
                pid = e.th32ProcessID
        ok = k32.Process32Next(snap, ctypes.byref(e))
    k32.CloseHandle(snap)
    return pid


def own_game_dir():
    """The game folder of a recorder in <game folder>\recordings (the release zip, deploy_build.py):
    the folder above this file when MHK2-XXL.exe lies there, otherwise None."""
    up = os.path.dirname(HERE)
    return up if os.path.isfile(os.path.join(up, "MHK2-XXL.exe")) else None


class Proc:
    def __init__(self, pid):
        self.h = k32.OpenProcess(READ_ACCESS, False, pid)
        if not self.h:
            raise OSError("cannot open process %d" % pid)

    def read(self, addr, n):
        b = ctypes.create_string_buffer(n)
        got = ctypes.c_size_t()
        if not addr or not k32.ReadProcessMemory(self.h, ctypes.c_void_p(addr), b, n, ctypes.byref(got)):
            return None
        return b.raw

    def u32(self, addr):
        r = self.read(addr, 4)
        return struct.unpack("<I", r)[0] if r else 0

    def i32(self, addr):
        r = self.read(addr, 4)
        return struct.unpack("<i", r)[0] if r else 0

    def f32(self, addr):
        r = self.read(addr, 4)
        return struct.unpack("<f", r)[0] if r else 0.0

    def alive(self):
        code = W.DWORD()
        return k32.GetExitCodeProcess(self.h, ctypes.byref(code)) and code.value == 259

    def close(self):
        if self.h:
            k32.CloseHandle(self.h)
            self.h = None


def game_window(pid):
    """The game's main window: its largest visible top-level window (the developer dialogs are hidden)."""
    best = [0, 0]
    proc = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)

    def cb(hwnd, _):
        owner = W.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and u32.IsWindowVisible(hwnd):
            r = W.RECT()
            u32.GetClientRect(hwnd, ctypes.byref(r))
            area = (r.right - r.left) * (r.bottom - r.top)
            if area > best[1]:
                best[:] = [hwnd, area]
        return True

    u32.EnumWindows(proc(cb), 0)
    return best[0] if best[1] >= 320 * 240 else 0


class Pauses:
    """The stretches of wall clock time (time.time()) that picture and sound leave out."""

    def __init__(self):
        self.spans = []              # [start, end], the end None while the pause lasts
        self.lock = threading.Lock()

    def begin(self, wall):
        with self.lock:
            self.spans.append([wall, None])

    def end(self, wall):
        with self.lock:
            self.spans[-1][1] = wall

    def active(self):
        with self.lock:
            return bool(self.spans) and self.spans[-1][1] is None

    def last_end(self):
        """When the last pause ended (0 without one, None while it lasts)."""
        with self.lock:
            return self.spans[-1][1] if self.spans else 0

    def settled(self, wall):
        """No pause at `wall` nor in the second before it."""
        with self.lock:
            return not self.spans or (self.spans[-1][1] is not None and wall - self.spans[-1][1] >= 1.0)

    def inside(self, wall):
        with self.lock:
            return any(a <= wall and (b is None or wall < b) for a, b in self.spans)

    def clock(self, wall):
        """`wall` without the pauses before it. The difference of two such values is the time between
        them in the video and in the sound file."""
        with self.lock:
            return wall - sum((wall if b is None else min(b, wall)) - a for a, b in self.spans if a < wall)


class FrontWatch(threading.Thread):
    """Pauses the recording while the player has switched to another program: is_out() says so.
    changed(out) is called after each change of `pauses`."""
    SHORT = 0.3                      # s: a shorter stop of the game does not pause anything
    POLL = 0.05

    def __init__(self, is_out, pauses, changed, now=time.time):
        super().__init__(daemon=True)
        self.is_out, self.pauses, self.changed, self.now = is_out, pauses, changed, now
        self.stop_event = threading.Event()
        self.since = None            # when the game was first seen out, while it is

    def step(self, first=False):
        """One look. first: a game that is out already when the recording starts pauses at once."""
        now, out, paused = self.now(), self.is_out(), self.pauses.active()
        if not out:
            self.since = None
        elif self.since is None:
            self.since = now
        if out and not paused and (first or now - self.since >= self.SHORT):
            self.pauses.begin(now)
            self.changed(True)
        elif paused and not out:
            self.pauses.end(now)
            self.changed(False)

    def run(self):
        while not self.stop_event.wait(self.POLL):
            self.step()

    def stop(self):
        self.stop_event.set()
        if self.is_alive():
            self.join(5)


def tabbed_out(p, user=u32):
    """A function that says whether the game behind `p` stands still because the player switched to
    another program: by Alt+Tab, by the Windows key or by minimizing it. It asks what the game's frame
    loop asks, and whether the frame window is minimized (the game would draw on, unseen by the capture;
    only a test can do that, Windows takes the focus too)."""
    def out():
        hwnd = p.u32(GAME_WINDOW)
        if hwnd and (user.IsIconic(hwnd) or not user.IsWindowVisible(hwnd) or user.IsIconic(user.GetAncestor(hwnd, 2))):
            return True                  # GA_ROOT: the frame window; minimized, the capture gets no picture
        return b"\0" in (p.read(IN_FRONT, 1), p.read(ACTIVE, 1))
    return out


class ClockShifts:
    """How far picture and sound get ahead of the race clock: the clock stands still on the pause page
    and while the game is not in front, and picture and sound run on (the second only for a moment).

    sample() takes the race time and the time in the recording (Pauses.clock). A single late sample
    means nothing, only that this program was slow: the clock stopped when all samples of WINDOW
    seconds are more than LIMIT later than before, and the earliest of them counts. A sample cannot be
    early, so a single one counts when the clock jumps ahead (the game takes up to 0.3 s of a longer
    stop for race time when no pause page is open)."""
    LIMIT, WINDOW = 0.04, 0.25

    def __init__(self, zero):
        """zero: the time in the recording at race time 0 ("video_t")."""
        self.zero = self.offset = zero
        self.late = []
        self.shifts = []             # [race time, seconds]: the .json's "shifts"

    def sample(self, t, at):
        """True when `shifts` has a new entry."""
        off = at - t
        if off < self.offset - self.LIMIT:
            self.late = [(t, off)]
        elif off <= self.offset + self.LIMIT:
            self.offset = min(self.offset, off)
            self.late.clear()
            return False
        else:
            self.late.append((t, off))
            if t - self.late[0][0] < self.WINDOW:
                return False
        self.offset = min(o for _, o in self.late)
        self.shifts.append([round(self.late[0][0], 3), round(self.offset - self.zero, 3)])
        self.late.clear()
        return True


def media_time(meta, t, key="video_t"):
    """The second of the video (key "audio_t": of the sound file) at race time t of the race whose .json
    holds `meta`; a file from before "shifts" counts as a race without a pause."""
    return meta[key] + t + next((s for t0, s in reversed(meta.get("shifts") or []) if t >= t0), 0.0)


def finish_mkv(path, ffmpeg):
    """Give an .mkv that ffmpeg could not close (killed) its end and index: stream copy into a new
    file, which replaces the old one only if ffmpeg succeeded. Same frames, no re-encoding."""
    tmp = path[:-4] + ".repair.mkv"
    subprocess.run([ffmpeg, "-v", "error", "-y", "-i", path, "-map", "0", "-c", "copy", tmp],
                   capture_output=True, creationflags=NO_WINDOW)
    if os.path.exists(tmp) and os.path.getsize(tmp) > 0.9 * os.path.getsize(path):
        os.replace(tmp, path)               # "File ended prematurely" makes the return code 0 or not; size decides
        return True
    remove(tmp)
    return False


def remove(*paths):
    for p in paths:
        try:
            os.remove(p)
        except OSError:
            pass


# the files a recording leaves: in video\ named after the second it started, in data\ after the race's
VIDEO_FILE = re.compile(r"(\d{4}-\d\d-\d\d \d\d-\d\d-\d\d)(?: \(\d+\))?(?:\.merge|\.repair|\.audio)?\.(?:mkv|m4a|json|log)")
DATA_FILE = re.compile(r"(\d{8}_\d{6})_c-?\d+_t-?\d+\.(?:csv|json)")
KEEP_SPAN = 10                       # s: a separate sound file can start a little before its video


def recording_time(name):
    """When a recording started, from a name that begins like a video's (2026-12-12 23-15-38) or a
    race's (20261212_231550); None for any other text."""
    for n, fmt in ((19, "%Y-%m-%d %H-%M-%S"), (15, "%Y%m%d_%H%M%S")):
        try:
            return datetime.datetime.strptime(name[:n], fmt)
        except ValueError:
            pass
    return None


def delete_old_recordings(media, data_dir, days, keep=(), now=None):
    """Delete the recordings that started more than `days` days ago: the videos in `media` and the race
    data in `data_dir`; returns the names of the deleted files. days 0: nothing. keep: names that stay
    ("2026-12-12 23-15-38", with or without .mkv). A race goes and stays with its video (its .json
    names it), so it counts from the video's start; a race without a video goes by its own date, and
    its own name in keep holds it. Only files named like a recording count. ValueError, and nothing
    deleted, when days or an entry of keep is not readable."""
    if isinstance(days, bool) or not isinstance(days, int) or days < 0:
        raise ValueError("delete_after_days: a whole number of days, 0 = never")
    if not isinstance(keep, (list, tuple)):
        raise ValueError('keep: a list of names, such as ["2026-12-12 23-15-38"]')
    kept = []
    for k in keep:
        t = recording_time(str(k).strip())
        if not t:
            raise ValueError("keep: %r is not the name of a recording (2026-12-12 23-15-38)" % (k,))
        kept.append(t)
    if not days:
        return []
    now = now or datetime.datetime.now()

    def held(t):
        return any(abs((t - k).total_seconds()) <= KEEP_SPAN for k in kept)

    def old(t):
        return t is not None and (now - t).total_seconds() > days * 86400 and not held(t)

    gone = []

    def delete(folder, name):
        path = os.path.join(folder, name)
        remove(path)
        if os.path.exists(path):             # open in a player or an editor: stays until the next time
            return False
        gone.append(name)
        return True

    for name in sorted(os.listdir(media)) if os.path.isdir(media) else []:
        if VIDEO_FILE.fullmatch(name) and old(recording_time(name)):
            delete(media, name)
    names = sorted(os.listdir(data_dir)) if os.path.isdir(data_dir) else []
    for base in sorted({os.path.splitext(n)[0] for n in names if DATA_FILE.fullmatch(n)}):
        own = start = recording_time(base)
        if base + ".json" in names:
            try:
                with open(os.path.join(data_dir, base + ".json")) as f:
                    start = recording_time(str(json.load(f).get("video") or "")) or own
            except (OSError, ValueError, AttributeError):
                continue                     # its video is not known, perhaps a kept one: it stays
        if not old(start) or (start != own and own in kept):
            continue
        # the .json last: without it the .csv would lose the name of its video
        if base + ".csv" not in names or delete(data_dir, base + ".csv"):
            if base + ".json" in names:
                delete(data_dir, base + ".json")
    return gone


def probe(ffmpeg, path):
    """(duration in s or None, number of video streams, number of audio streams) of a media file,
    read from ffmpeg's own report (works without ffprobe)."""
    r = subprocess.run([ffmpeg, "-hide_banner", "-i", path], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
    m = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", r.stderr)
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else None
    return (dur, len(re.findall(r"Stream #\d+:\d+.*?: Video:", r.stderr)),
            len(re.findall(r"Stream #\d+:\d+.*?: Audio:", r.stderr)))


def merge_av(ffmpeg, video, audio, offset, out):
    """Put the sound `audio` under `video` into `out` by stream copy. offset: second of the audio at
    second 0 of the video (> 0: the sound started first, its beginning is skipped; < 0: delayed).
    The sound is cut to the length of the video. Returns True when ffmpeg succeeded."""
    audio_in = ["-ss", "%.3f" % offset, "-i", audio] if offset >= 0 else ["-itsoffset", "%.3f" % -offset, "-i", audio]
    r = subprocess.run([ffmpeg, "-v", "error", "-y", "-i", video, *audio_in,
                        "-map", "0:v", "-map", "1:a", "-c", "copy", "-shortest", out],
                       capture_output=True, creationflags=NO_WINDOW)
    return r.returncode == 0 and os.path.exists(out)


def free_base(folder, stamp, exts):
    """folder\\stamp, or folder\\stamp (2), (3), ... if a file with one of `exts` exists already:
    a recorder never writes into another one's file."""
    base, n = os.path.join(folder, stamp), 1
    while any(os.path.exists(base + e) for e in exts):
        n += 1
        base = os.path.join(folder, "%s (%d)" % (stamp, n))
    return base


def one_recorder_only():
    """Two recorders on one game film it twice and record every race twice. A named mutex lets only
    one run: returns its handle (keep it), or None if another recorder runs already."""
    k32.CreateMutexW.restype = ctypes.c_void_p
    h = k32.CreateMutexW(None, False, "Local\\mhk2-race-recorder")
    if ctypes.get_last_error() == 183:                 # ERROR_ALREADY_EXISTS
        k32.CloseHandle(ctypes.c_void_p(h))
        return None
    return h


def find_ffmpeg():
    path = shutil.which("ffmpeg")
    winget = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Links", "ffmpeg.exe")
    return path or (winget if os.path.exists(winget) else None)


def encoders(q):
    """H.264 encoders in the order they are tried, each with its settings for base value q."""
    return [
        ("h264_nvenc", ["-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", str(q + 1), "-b:v", "0"]),
        ("h264_amf", ["-quality", "quality", "-rc", "cqp", "-qp_i", str(q), "-qp_p", str(q + 2), "-qp_b", str(q + 4)]),
        ("h264_qsv", ["-preset", "medium", "-global_quality", str(q + 2)]),
        ("libx264", ["-preset", "veryfast", "-crf", str(q)]),
    ]


def pick_encoder(ffmpeg, q=QUALITY[DEFAULT_QUALITY]):
    for name, opts in encoders(q):
        r = subprocess.run([ffmpeg, "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=640x480:r=60:d=0.2",
                            "-pix_fmt", "yuv420p", "-c:v", name, *opts, "-f", "null", "-"],
                           capture_output=True, creationflags=NO_WINDOW)
        if r.returncode == 0:
            return name, opts
    return None


def first_frames(log):
    """The wall clock times of the video's second 0 that setpts wrote into ffmpeg's .log (see film)."""
    try:
        with open(log, encoding="utf-8", errors="replace") as f:
            return [float(x) / 1e6 for x in re.findall(r"\[Eval @ \w+\] (\d{15,}\.\d+)", f.read(20000))]
    except OSError:
        return []


_NO_REPEATS = {}


def no_repeats(ffmpeg):
    """':dup_frames=0' when this ffmpeg's gfxcapture has the option (newer than 9.1, where it repeats the
    last picture when none comes; VideoCapture.STALL needs to see that no picture comes), else ''."""
    if ffmpeg not in _NO_REPEATS:
        try:
            r = subprocess.run([ffmpeg, "-hide_banner", "-h", "filter=gfxcapture"], capture_output=True, text=True,
                               timeout=20, creationflags=NO_WINDOW)
            _NO_REPEATS[ffmpeg] = ":dup_frames=0" if "dup_frames" in r.stdout else ""
        except (OSError, subprocess.SubprocessError):
            _NO_REPEATS[ffmpeg] = ""
    return _NO_REPEATS[ffmpeg]


class VideoCapture(threading.Thread):
    """Films the game window with ffmpeg as long as the game runs; a new file per game window, and a new
    file when the capture gets stuck.

    Windows' capture can stop sending pictures of the game's window although the game draws: seen once
    after the player came back to a fullscreen game from the Windows key (Windows minimizes such a game
    and the capture had sent a picture of the minimized window), for almost four minutes, until the next
    pause; when a picture came at last, -fps_mode cfr filled the gap with the one before. ffmpeg's video
    time stands still while no picture comes; STALL seconds of that while the game is in front end this
    file, and a new one starts with a new capture."""
    STALL = 3.0
    STALL_POLL = 0.25

    def __init__(self, ffmpeg, encoder, pid, out_dir, audio=None, log=print, pauses=None):
        super().__init__(daemon=True)
        self.ffmpeg, self.encoder, self.pid, self.out_dir = ffmpeg, encoder, pid, out_dir
        self.audio = audio           # a running procaudio.ProcessAudio of the same game, or None
        self.log = log
        self.pauses = pauses or Pauses()
        self.dropped = False         # the player left before the first frame: this file is not wanted
        self.stop_event = threading.Event()
        self.lock = threading.Lock()
        self.proc = None
        self.file = None
        self.started = None          # time.time() when ffmpeg delivered its first frame (about)
        self.last_new = 0            # time.time() when ffmpeg's video time last grew
        self.stalls = 0              # files ended because the capture got stuck
        self.done = []               # finished videos: (base path without .mkv, it plays to the end)

    def position(self, wall):
        """(file name, second in that file) of the wall clock time `wall`, or None."""
        with self.lock:
            if self.file and self.started and wall >= self.started:
                return os.path.basename(self.file), round(self.pauses.clock(wall) - self.pauses.clock(self.started), 3)
        return None

    def pause_changed(self, out):
        """After a change of `pauses`: ffmpeg gives every frame the time setpts says. While the game is
        out they all get 0, and frames of a time that is over already are dropped (-fps_mode cfr);
        afterwards the time of the pauses is taken off, so the video goes on without a gap."""
        with self.lock:
            proc, started = self.proc, self.started
            if not proc or proc.poll() is not None or proc.stdin.closed:
                return
            if started is None:
                self.dropped = self.dropped or out
            else:
                now = time.time()
                cut = now - started - self.pauses.clock(now) + self.pauses.clock(started)
                try:                 # ffmpeg's own key command: c<filter> <time, -1 = now> <option> <value>
                    proc.stdin.write(b"csetpts -1 expr %s\n" % (b"0" if out else b"PTS-%.6f/TB" % cut))
                    proc.stdin.flush()
                except OSError:
                    pass
                return
        if self.dropped:
            self.end_proc(proc)

    def run(self):
        os.makedirs(self.out_dir, exist_ok=True)
        fails = 0
        while not self.stop_event.is_set():
            if self.pauses.active():             # nothing to film before the player is back
                self.stop_event.wait(0.05)
                continue
            hwnd = game_window(self.pid)
            if not hwnd:
                if self.stop_event.wait(0.5):
                    break
                continue
            ok = self.film(hwnd)
            fails = 0 if ok else fails + 1
            if fails >= 5:
                self.log("video: ffmpeg failed 5 times in a row, filming stopped (see the .log)")
                return
            self.stop_event.wait(1.0 if ok else 3.0)

    def film(self, hwnd):
        now = time.time()
        stamp = datetime.datetime.fromtimestamp(now).strftime("%Y-%m-%d %H-%M-%S")
        base = free_base(self.out_dir, stamp, (".mkv", ".json", ".log"))
        name, opts = self.encoder
        cmd = [self.ffmpeg, "-hide_banner", "-nostats", "-loglevel", "info", "-y",
               "-progress", "pipe:1", "-stats_period", "0.2",
               # the capture as an input of its own (-f lavfi), not in one filter graph with setpts: the
               # game draws nothing while it is not in front, the capture then waits for a picture, and
               # a graph that waits takes no command (pause_changed)
               "-f", "lavfi", "-i", f"gfxcapture=hwnd={hwnd}:capture_cursor=0:max_framerate=60:resize_mode=scale_aspect"
                                    f"{no_repeats(self.ffmpeg)},"
                                    "hwdownload,format=bgra,format=yuv420p",
               "-vf", "setpts=PTS+0*if(lt(N\\,60)\\,print(RTCTIME-T*1000000\\,16))",
               "-c:v", name, *opts, "-r", "60", "-fps_mode", "cfr",
               "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
               "-cluster_time_limit", "200", "-flush_packets", "1",       # little is lost if it is killed
               base + ".mkv"]
        log = open(base + ".log", "w", encoding="utf-8")
        log.write(" ".join(cmd) + "\n")
        log.flush()
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log,
                                creationflags=NO_WINDOW)
        with self.lock:
            self.proc, self.file, self.started = proc, base + ".mkv", None
            self.dropped = self.pauses.active()
            self.last_new = time.time()
        if self.stop_event.is_set() or self.dropped:
            self.end_proc(proc)
        threading.Thread(target=self.watch_stall, args=(proc,), daemon=True).start()
        # Sync: for its first 60 frames, setpts writes the wall clock minus the frame's time in the video
        # into the .log. The smallest of them is the start of the video to within a frame (measured:
        # 7 ms late with every encoder). Without such a line, the start comes from ffmpeg's reports of
        # how much video it has written (out_time_us, every 0.2 s): wall clock minus that, again the
        # smallest, 25 to 140 ms late because the encoder holds some frames back. The time of the
        # pauses is not in the video, so it goes off the wall clock too; around a pause nothing is
        # measured, because frames on their way when it begins still get into the file.
        best, exact, video_us = None, False, 0

        def save():
            info = {"video": os.path.basename(base + ".mkv"), "encoder": name,
                    "start": datetime.datetime.fromtimestamp(best).isoformat(timespec="milliseconds")}
            if self.audio and self.audio.start_wall:
                # second of the audio file at second 0 of this video
                info["audio"] = os.path.basename(self.audio.path)
                info["audio_offset"] = self.audio.position(best)
            with open(base + ".json", "w") as f:
                json.dump(info, f, indent=1)

        for line in proc.stdout:
            now = time.time()
            m = line.strip().split(b"=", 1)
            if len(m) == 2 and m[0] == b"out_time_us" and m[1].strip().isdigit() and int(m[1]) > video_us:
                video_us = int(m[1])
                with self.lock:
                    self.last_new = now
                stamps = first_frames(base + ".log") if int(m[1]) < 5e6 else []
                exact = exact or bool(stamps)
                start = min(stamps) if stamps else best if exact else now - int(m[1]) / 1e6
                if best is not None and not exact:
                    start -= now - best - self.pauses.clock(now) + self.pauses.clock(best)
                if best is None or (start < best - 0.0005 and (exact or self.pauses.settled(now))):
                    first = best is None
                    best = start
                    with self.lock:
                        if not self.dropped:
                            self.started = best
                    if first:
                        save()
                        self.log("video: filming -> %s.mkv (%s)" % (base, name))
            if not u32.IsWindow(hwnd) or self.stop_event.is_set():
                self.end_proc(proc)
        self.end_proc(proc)
        proc.wait()
        if best is not None and not self.dropped:
            save()
        whole = proc.returncode == 0
        if proc.returncode != 0 and os.path.exists(base + ".mkv"):
            # killed (seen after the game closed in fullscreen: gfxcapture got no "closed" event and
            # ffmpeg ignored 'q'): the file has no end. A stream copy gives it one, nothing lost.
            whole = finish_mkv(base + ".mkv", self.ffmpeg)
            log.write("\n[race_recorder] ffmpeg ended with %s; file repaired by stream copy: %s\n" % (proc.returncode, whole))
            self.log("video: ffmpeg had to be stopped hard; file %s" % ("repaired" if whole else "NOT repaired"))
        log.close()
        with self.lock:
            self.proc = None
        if best is not None and not self.dropped:
            self.done.append((base, whole))
        else:                        # no frame at all: nothing worth keeping
            remove(base + ".mkv", base + ".json", base + ".log")
        return best is not None or self.dropped

    def watch_stall(self, proc):
        """Ends `proc` when its video time has not grown for STALL seconds while the game is in front
        (after its first picture; the time of a pause and the second after it do not count)."""
        while proc.poll() is None and not self.stop_event.wait(self.STALL_POLL):
            now = time.time()
            with self.lock:
                started, last = self.started, self.last_new
            end = self.pauses.last_end()
            if started is None or end is None or now - max(last, end + 1.0) < self.STALL:
                continue
            self.stalls += 1
            self.log("video: the capture sent no picture for %.0f s while the game was in front; "
                     "filming goes on in a new file" % (now - max(last, end)))
            self.end_proc(proc, quick=True)
            return

    def end_proc(self, proc, quick=False):
        """Ask ffmpeg to finish the file ('q'); kill it if it has not ended 10 s later. While the game
        is not in front, or when the capture got stuck (quick), the capture gets no picture and ffmpeg
        does not end by itself: 2 s are enough then (film() repairs the file; the last half second
        before can be missing)."""
        if proc.poll() is None and not proc.stdin.closed:
            try:
                proc.stdin.write(b"q")
                proc.stdin.close()
            except OSError:
                pass
            threading.Timer(2 if quick or self.pauses.active() else 10, lambda: proc.poll() is None and proc.kill()).start()

    def stop(self):
        self.stop_event.set()
        with self.lock:
            proc = self.proc
        if proc:
            self.end_proc(proc)
        self.join(15)


def meta(p, cars):
    gp = p.u32(GP)
    mode, menu_track = p.i32(gp + 0x1C), p.i32(gp + 0x20)
    tracks = struct.unpack("<4i", p.read(gp + 0x28, 16) or bytes(16))
    # the track of this race, as the game takes it (race setup 0x4087C6): in a championship (modes 1
    # and 3) entry gp+48h of the list at gp+28h; gp+20h is the track of the time trial menu
    track = tracks[p.i32(gp + 0x48) & 3] if mode in (1, 3) else menu_track
    m = {"class": p.i32(gp + 0x10), "mode": mode, "track": track, "menu_track": menu_track,
         "championship_race": p.i32(gp + 0x48),
         "championship": p.i32(gp + 0x24), "karts": len(cars),
         "championship_tracks": list(struct.unpack("<4i", p.read(gp + 0x28, 16) or b"\0" * 16)),
         "start_position": list(struct.unpack("<3f", p.read(cars[0] + 0x10, 12) or b"\0" * 12)) if cars else None}
    if m["class"] == 5:
        m["tuning"] = list(struct.unpack("<9i", p.read(gp + 0x2E4C, 36) or b"\0" * 36))
    # "Gegner" (any class since patch 1.10): "Tempo" in percent (-125 = "Standard") and how many karts drive
    # the learned way; both count only with the marker "STDG"
    m["gegner"] = list(struct.unpack("<2i", p.read(gp + 0x2E6C, 8) or b"\0" * 8))
    m["gegner_valid"] = (p.read(gp + 0x2D98, 4) or b"") == b"STDG"
    # "Größe" (1.14): the size of all karts, a code (up to 200 the percent, above it 25 % per step), only with "SIZA"
    if p.read(gp + 0x2C04, 4) == b"SIZA":
        code = p.i32(gp + 0x2C00)
        m["gegner_size"] = code if code <= 200 else 200 + (code - 200) * 25
    # "Größe", "Treffer", "Dauer" of "Items" (1.14) in %, for every item while "Pro Item" is off; only with "ITMC"
    if p.read(gp + 0xA588, 4) == b"ITMC":
        m["items_all"] = list(struct.unpack("<3i", p.read(gp + 0xA57C, 12)))
    # a challenge (patch 1.11, CH_DATA 0x885100): active, start, length (path shares), day, the seed
    # it started from, the medal times. Since 1.14 also the preset (its number, -1: a daily challenge with a set
    # of values) and the driver; "set" is the set, or 64 + the preset. Medal times of 0: there are none.
    if p.i32(0x885100):
        m["challenge"] = {"start": p.f32(0x885104), "length": p.f32(0x885108), "day": p.i32(0x88511C),
                          "seed": p.u32(0x885128), "set": p.i32(0x88513C), "preset": p.i32(0x8851F4), "driver": p.i32(gp + 0x58),
                          "medals": list(struct.unpack("<3f", p.read(0x885180, 12) or bytes(12)))}
        level = p.u32(0x8851FC) or 0                    # the tab "Level": the level, or month << 8 | the level of the month
        if level >> 8:
            m["challenge"].update(month="%d-%02d" % ((level >> 8) // 12, (level >> 8) % 12 + 1), month_stretch=level & 255)
        elif level:
            m["challenge"]["level"] = level
    m["kart_index"] = [p.i32(c + 0x304) for c in cars]
    m["human_flag_308"] = [(p.read(c + 0x308, 1) or b"\0")[0] for c in cars]
    return m


def controller(p, car):
    """The computer kart's AI controller, if this car has one ([car+1F4h], set in fn 0x42C240; its +10h is the car)."""
    c = p.u32(car + 0x1F4)
    return c if c and p.u32(c + 0x10) == car else 0


def wheel_columns(p, c):
    """",surf0..3,c0..3,load0..3,ux,uy,uz,fx,fy,fz" of car c: the ground under each wheel (index into
    the track's materials, -1 none), contact in the last step, load; the kart's up and forward axes"""
    v = p.u32(c + 0x44)                                # the vehicle (physics) object
    w = p.read(v + 0x34, 4 * 0x84) if v else None      # four wheels of 84h bytes
    fr = p.u32(v + 0x30) if v else 0
    m = p.read(fr + 0x10, 48) if fr else None          # frame matrix: right, up, at (+ pad)
    if not w or not m:
        return "," * 18
    surf = [struct.unpack_from("<i", w, k * 0x84 + 0x14)[0] for k in range(4)]
    cont = [struct.unpack_from("<i", w, k * 0x84 + 0x18)[0] for k in range(4)]
    load = [struct.unpack_from("<f", w, k * 0x84 + 0x40)[0] for k in range(4)]
    mf = struct.unpack("<12f", m)
    return "," + ",".join(["%d" % s for s in surf] + ["%d" % x for x in cont] + ["%.1f" % x for x in load]
                          + ["%.4f" % x for x in (mf[4], mf[5], mf[6], mf[8], mf[9], mf[10])])


def surfaces(p):
    """the track's materials: [lat friction, roll friction, material resistance] per surface index"""
    st = p.u32(0x5E8500)
    if not st:
        return []
    sb, se = p.u32(st + 0x44), p.u32(st + 0x48)
    if not sb or se <= sb or (se - sb) % 0x7C or (se - sb) // 0x7C > 64:
        return []
    out = []
    for k in range((se - sb) // 0x7C):
        raw = p.read(sb + k * 0x7C + 0x2C, 12)
        out.append([round(x, 4) for x in struct.unpack("<3f", raw)] if raw else None)
    return out


def stats_columns(p):
    """",ncrash,crash_t,crash_anim,nused,used_t,nhit,hit_t,ngiven,given_t,rflags,rtop": what the patch's
    stats count in this race for player 1 (zeros where a build has none of it)"""
    crash, top, used, given, hit = struct.unpack("<ifiii", p.read(RT_N, 20) or bytes(20))
    crash_t, crash_anim, _, used_t, _, hit_t, _, given_t = struct.unpack("<fiififif", p.read(DBG, 32) or bytes(32))
    return ",%d,%.3f,%d,%d,%.3f,%d,%.3f,%d,%.3f,%d,%.3f" % (crash, crash_t, crash_anim, used, used_t, hit, hit_t,
                                                           given, given_t, p.i32(RT_FLAGS), top)


def write_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=1)


def record(p, out_dir, once, stop, video=None, audio=None, log=print, races=None, pauses=None):
    """Write every race of the game behind `p` while it runs and `stop` (an Event) is not set.
    `races` (a list) collects the .json path of each race. pauses: the stretches that `video` and
    `audio` leave out."""
    pauses = pauses or Pauses()
    while p.alive() and not stop.is_set():
        race = p.u32(RACE)
        t0 = p.f32(race + 0x20) if race else 0.0
        time.sleep(0.05)
        t1 = p.f32(race + 0x20) if race else 0.0
        race_zero = time.time() - t1                       # wall clock time of race time 0
        if not race or not (0.0 < t1 < 3.0) or t1 == t0:   # only a race that has just started and runs
            stop.wait(0.1)
            continue
        b, e = p.u32(race + 0x10), p.u32(race + 0x14)
        if not b or e <= b or (e - b) // 4 > MAX_CARS:
            stop.wait(0.2)
            continue
        cars = [p.u32(b + 4 * i) for i in range((e - b) // 4)]
        ctrls = [controller(p, c) for c in cars]
        lap0 = [p.i32(c + 0x264) for c in cars]        # no kart has done a lap yet: 0, or 3 minus the laps of the race
        m = meta(p, cars)
        m["controllers"] = [bool(c) for c in ctrls]
        at = video.position(race_zero) if video else None
        if at:
            m["video"], m["video_t"] = at
        if audio and audio.start_wall and race_zero >= audio.start_wall:
            m["audio"], m["audio_t"] = os.path.basename(audio.path), audio.position(race_zero)
        shifts = ClockShifts(pauses.clock(race_zero)) if "video" in m or "audio" in m else None
        m["surfaces"] = surfaces(p)                    # surfN columns index this list
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        base = os.path.join(out_dir, "%s_c%d_t%d" % (stamp, m["class"], m["track"]))
        write_json(base + ".json", m)
        if races is not None:
            races.append(base + ".json")
        log("race: class %d, track %d, mode %d, %d karts -> %s.csv" % (m["class"], m["track"], m["mode"], len(cars), base))
        rows = 0
        last = None
        with open(base + ".csv", "w") as f:
            f.write("t,kart,x,y,z,vx,vy,vz,prog,thr,brk,steer,item,stuck,moved,cstate,ctimer,lat,pathprog,"
                    "surf0,surf1,surf2,surf3,c0,c1,c2,c3,load0,load1,load2,load3,ux,uy,uz,fx,fy,fz,"
                    "phase,lap,active,ncrash,crash_t,crash_anim,nused,used_t,nhit,hit_t,ngiven,given_t,rflags,rtop\n")
            t_last = 0.0
            while p.alive() and not stop.is_set() and p.u32(RACE) == race \
                    and (p.u32(race + 0x10), p.u32(race + 0x14)) == (b, e):
                raw, now = p.read(race + 0x20, 4), time.time()
                if raw is None:
                    break
                if raw == last:
                    time.sleep(0.001)
                    continue
                last = raw
                t = struct.unpack("<f", raw)[0]
                if t < t_last - 0.5:
                    break                                  # the clock started again: a new race
                t_last = t
                if shifts and shifts.sample(t, pauses.clock(now)):
                    m["shifts"] = shifts.shifts
                    write_json(base + ".json", m)
                for i, (c, ct) in enumerate(zip(cars, ctrls)):
                    pos = p.read(c + 0x10, 12)
                    vel = p.read(c + 0x2B4, 12)
                    if pos is None or vel is None:
                        continue
                    x, y, z = struct.unpack("<3f", pos)
                    vx, vy, vz = struct.unpack("<3f", vel)
                    prog = p.f32(c + 0x220)
                    extra = ","
                    if ct:
                        thr, brk, steer = struct.unpack("<3f", p.read(ct + 0x14, 12) or b"\0" * 12)
                        ctl = "%.3f,%.3f,%.3f" % (thr, brk, steer)
                        if p.u32(ct) == AI_VTABLE:             # a computer kart: its stuck check too
                            _, moved, _, _, state = struct.unpack("<4fi", p.read(ct + 0x8C, 0x14) or b"\0" * 0x14)
                            extra = "%d,%.3f" % (state, moved)
                    else:
                        ctl = ",,"
                    item = p.i32(c + 0x270)
                    extra += ",%d,%.3f,%.4f,%.4f" % (p.i32(c + 0x29C), p.f32(c + 0x2D4), p.f32(c + 0x22C), p.f32(c + 0x224))
                    extra += wheel_columns(p, c)
                    extra += ",%d,%d,%d" % (p.i32(c + 0x2D0), p.i32(c + 0x264) - lap0[i], p.i32(c + 0x274))
                    extra += stats_columns(p) if i == 0 else "," * 11
                    f.write("%.4f,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.4f,%s,%d,%s\n"
                            % (t, i, x, y, z, vx, vy, vz, prog, ctl, item, extra))
                    rows += 1
        log("   race over: %d rows" % rows)
        if once:
            return


class Recorder:
    """Records while the game runs, in its own thread: start() waits for the game, stop() ends the
    recording (and merges). Used by the command line and by the window race_recorder.pyw.

    options: a dict of SETTINGS' keys (missing ones take their command line default).
    game_dir: record only a game started from this folder (None: any game of the name exe).
    on_event(kind, text): called from the recorder's thread. kinds:
      "waiting"    waiting for the game to start
      "recording"  attached to the game (elapsed() counts from here)
      "paused"     the player switched to another program: picture and sound pause (elapsed() too)
      "resumed"    the player is back
      "saving"     the game ended or stop() was called: finishing and merging the files
      "saved"      done with this game; text: the files that are left (one per line)
      "idle"       the recorder ended (after stop(), the end of the game with repeat=False, or --once)
      "info"       a line of progress (races, files)
      "error"      something did not work; text: what
    """

    def __init__(self, out_dir, options=None, exe="MHK2-XXL.exe", once=False, repeat=True, on_event=None,
                 data_dir=None, game_dir=None):
        self.out_dir, self.exe, self.once, self.repeat = out_dir, exe, once, repeat
        self.game_dir = game_dir     # only a game whose exe lies in this folder (None: any)
        self.data_dir = data_dir or out_dir      # the race .csv / .json; videos always go to out_dir\video
        self.opt = default_options("cli")
        self.opt.update(options or {})
        self.on_event = on_event or (lambda kind, text: text and print(text, flush=True))
        self.stop_event = threading.Event()
        self.thread = None
        self.attached_at = None      # time.time() of attaching to the game, None while not recording
        self.ffmpeg = self.encoder = None
        self.pauses = Pauses()

    def event(self, kind, text=""):
        try:
            self.on_event(kind, text)
        except Exception:            # noqa: BLE001 - a broken listener must not stop the recording
            pass

    def info(self, text):
        self.event("info", text)

    def elapsed(self):
        t = self.attached_at
        return self.pauses.clock(time.time()) - self.pauses.clock(t) if t else None

    def running(self):
        return bool(self.thread and self.thread.is_alive())

    def check(self):
        """Prepare ffmpeg and the encoder. Returns an error text, or None when all is ready."""
        if not (self.opt["data"] or self.opt["video"] or self.opt["audio"]):
            return "nothing to record: switch on data, video or sound"
        if self.opt["video"] or self.opt["audio"]:
            self.ffmpeg = find_ffmpeg()
            if not self.ffmpeg:
                return "video and sound need ffmpeg: winget install Gyan.FFmpeg"
        if self.opt["video"]:
            try:
                q = parse_quality(self.opt["quality"])
            except ValueError as e:
                return str(e)
            self.encoder = pick_encoder(self.ffmpeg, q)
            if not self.encoder:
                return "no H.264 encoder of ffmpeg works on this PC"
            self.info("video: %s, quality %s (%s)" % (self.encoder[0], self.opt["quality"], " ".join(self.encoder[1])))
        return None

    def start(self):
        self.stop_event.clear()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self, wait=True):
        self.stop_event.set()
        if wait and self.thread:
            self.thread.join()

    def _run(self):
        try:
            err = self.check()
            if err:
                self.event("error", err)
                return
            os.makedirs(self.out_dir, exist_ok=True)
            self.info("recordings go to %s" % os.path.abspath(self.out_dir))
            while not self.stop_event.is_set():
                self.event("waiting", "waiting for %s" % self.exe)
                pid = None
                while not self.stop_event.is_set():
                    pid = find_pid(self.exe, self.game_dir)
                    if pid:
                        break
                    self.stop_event.wait(1.0)
                if not pid:
                    break
                self._session(pid)
                if self.once or not self.repeat:
                    break
                self.stop_event.wait(2.0)
        except Exception as e:       # noqa: BLE001 - reported to the window / the console
            self.event("error", "%s: %s" % (type(e).__name__, e))
        finally:
            self.attached_at = None
            self.event("idle")

    def _session(self, pid):
        """Record one run of the game, from attaching until it ends or stop()."""
        p = Proc(pid)
        media = os.path.join(self.out_dir, "video")
        video = audio = None
        races = []
        self.pauses = pauses = Pauses()

        def changed(out):
            if video:
                video.pause_changed(out)
            self.event("paused" if out else "resumed",
                       "paused: the game is not in front" if out else "the game is in front again")

        watch = FrontWatch(tabbed_out(p), pauses, changed)
        self.attached_at = time.time()
        self.event("recording", "attached to the game (pid %d, read only)" % pid)
        try:
            if self.opt["audio"] or self.encoder:     # the data needs no pause: the race clock stands still
                watch.step(first=True)
                watch.start()
            if self.opt["audio"]:
                from procaudio import ProcessAudio
                os.makedirs(media, exist_ok=True)
                stamp = os.path.basename(free_base(media, datetime.datetime.now().strftime("%Y-%m-%d %H-%M-%S"),
                                                   (".m4a", ".audio.json", ".audio.log")))
                audio = ProcessAudio(pid, os.path.join(media, stamp + ".m4a"), self.ffmpeg, pauses=pauses)
                audio.start()
                audio.ready.wait(15)
                if audio.error or not audio.start_wall:
                    self.event("error", "sound: not recording (%s)" % (audio.error or "no answer from Windows"))
                    audio.stop()
                    remove(audio.path, audio.log)
                    audio = None
                else:
                    with open(os.path.join(media, stamp + ".audio.json"), "w") as f:
                        json.dump({"audio": stamp + ".m4a", "start": datetime.datetime.fromtimestamp(
                            audio.start_wall).isoformat(timespec="milliseconds")}, f, indent=1)
                    self.info("sound: recording -> %s.m4a" % os.path.join(media, stamp))
            if self.encoder:
                video = VideoCapture(self.ffmpeg, self.encoder, pid, media, audio, self.info, pauses)
                video.start()
            if self.opt["data"]:
                os.makedirs(self.data_dir, exist_ok=True)
                record(p, self.data_dir, self.once, self.stop_event, video, audio, self.info, races, pauses)
            else:
                while p.alive() and not self.stop_event.is_set():
                    self.stop_event.wait(0.5)
        finally:
            self.event("saving", "the game ended" if not p.alive() else "stopping")
            for m in (watch, video, audio):
                if m:
                    m.stop()
            p.close()
            self.attached_at = None
            left = self._tidy(media, video, audio, races)
            self.event("saved", "\n".join(left))

    def _tidy(self, media, video, audio, races):
        """With merge: one .mkv per video with the sound under it, the separate files deleted once it
        checks out. Returns the files that are left of this game (videos, sound, data)."""
        left = [r[:-5] + ".csv" for r in races]
        videos = video.done if video else []
        apath = audio.path if audio else None
        if apath and not audio.frames:         # the game was never in front: an empty file
            remove(apath, apath[:-4] + ".audio.json", apath[:-4] + ".audio.log")
        if apath and not os.path.exists(apath):
            apath = None
        merge = self.opt["merge"] and apath and videos
        all_merged = bool(merge)
        for base, whole in videos:
            mkv = base + ".mkv"
            if merge and whole:
                ok = self._merge_one(base, apath)
                all_merged &= ok
                if not ok:
                    self.event("error", "could not merge sound and video of %s; the separate files stay"
                               % os.path.basename(mkv))
            elif merge:
                all_merged = False
            elif self.opt["merge"] and whole:      # nothing to merge (no sound): keep just the video
                remove(base + ".json", base + ".log")
            left.append(mkv)
        if apath:
            abase = apath[:-4]
            if all_merged:
                remove(apath, abase + ".audio.json", abase + ".audio.log")
                for r in races:                    # the sound is in the video now
                    self._drop_audio(r)
            else:
                if self.opt["merge"] and not videos:
                    remove(abase + ".audio.json", abase + ".audio.log")
                left.append(apath)
        return left

    def _merge_one(self, base, apath):
        mkv, side = base + ".mkv", base + ".json"
        try:
            with open(side) as f:
                offset = float(json.load(f).get("audio_offset", 0.0))
        except (OSError, ValueError):
            return False
        tmp = base + ".merge.mkv"
        if not merge_av(self.ffmpeg, mkv, apath, offset, tmp):
            remove(tmp)
            return False
        vdur, _, _ = probe(self.ffmpeg, mkv)
        mdur, nv, na = probe(self.ffmpeg, tmp)
        if not (vdur and mdur and nv == 1 and na == 1 and abs(mdur - vdur) <= 1.0):
            remove(tmp)
            return False
        os.replace(tmp, mkv)
        remove(side, base + ".log")
        return True

    @staticmethod
    def _drop_audio(race_json):
        try:
            with open(race_json) as f:
                m = json.load(f)
            if m.pop("audio", None) is not None:
                m.pop("audio_t", None)
                with open(race_json, "w") as f:
                    json.dump(m, f, indent=1)
        except (OSError, ValueError):
            pass


def parse_args(argv, default_out):
    ap = argparse.ArgumentParser(description="Record your races of Moorhuhn Kart 2 XXL: data, video and sound "
                                             "(see the top of race_recorder.py for the file formats).")
    ap.add_argument("out_dir", nargs="?", default=default_out, help="folder for the recordings (default: %(default)s)")
    ap.add_argument("--exe", default="MHK2-XXL.exe", help="process name of the game (default: %(default)s)")
    ap.add_argument("--once", action="store_true", help="stop after the first race")
    for s in SETTINGS:
        flag = "--" + s["key"]
        if s["kind"] == "switch":
            ap.add_argument(flag, action=argparse.BooleanOptionalAction, default=s["cli"], help=s["help"])
        else:
            ap.add_argument(flag, default=s["cli"], help=s["help"], metavar="|".join(c[0] for c in s["choices"]))
    a = ap.parse_args(argv)
    for s in SETTINGS:
        if s.get("parse"):
            try:
                s["parse"](getattr(a, s["key"]))
            except ValueError as e:
                ap.error(str(e))
    return a


def main(argv=None, default_out=DEFAULT_OUT):
    a = parse_args(sys.argv[1:] if argv is None else argv, default_out)
    lock = one_recorder_only()
    if not lock:
        sys.exit("another race recorder is running already (a window or another terminal); end it first")
    # the default folder (the recorder's own) keeps the race data in data\, a folder given or the
    # sandbox's runs\user in the folder itself
    data_dir = os.path.join(a.out_dir, DATA_SUB) if os.path.abspath(a.out_dir) == DEFAULT_OUT else None
    rec = Recorder(a.out_dir, {s["key"]: getattr(a, s["key"]) for s in SETTINGS}, a.exe, a.once, data_dir=data_dir)
    rec.start()
    try:
        while rec.running():
            rec.thread.join(0.5)
    except KeyboardInterrupt:
        print("stopping ...", flush=True)
        rec.stop()


if __name__ == "__main__":
    main()
