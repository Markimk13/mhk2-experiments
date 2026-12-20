"""The race recorder's window: tick what to record, press Start, play, press Stopp.

Double-click this file (it needs Python 3; video and sound also need ffmpeg). The settings come
from the list SETTINGS in race_recorder.py, so a setting added there shows up here by itself. The
last choices are kept in recorder.json beside this file. Texts follow the game's patch texts
(data\\MK2\\text-20.csv: the German or the English release); without them, German when Windows is
German, otherwise English. In the release zip this file lies in recordings\\ of the game folder and records
into that folder: videos into video\\ (with video and sound, each one .mkv with the sound), the
race data into data\\.

The box "Mit dem Spiel starten" (start with the game) writes autostart.txt beside this file: the
patched game then starts this file with --with-game when it opens. That mode has no window: it
records only the game of this folder, with the last choices, and ends after the game (or after
a minute without it, or at once when a recorder runs already). Its log: with-game.log.

Old recordings: "delete_after_days" in recorder.json (the window's field "Aufnahmen löschen nach";
0 = never, the default) deletes the videos older than that and their race data after each recording,
in both modes. The videos in its list "keep" stay, with their data: "keep": ["2026-12-12 23-15-38"].
"""
import ctypes
import json
import os
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import race_recorder as R  # noqa: E402

def game_language():
    """The language of the game's patch texts (data\\MK2\\text-20.csv beside recordings\\: text 222 is
    "Aus" in German, "Off" in English); without that file the language of Windows."""
    csv = os.path.join(os.path.dirname(R.DEFAULT_OUT), "data", "MK2", "text-20.csv")
    try:
        with open(csv, encoding="cp1252") as f:
            for line in f:
                if line.startswith("222;"):
                    return "en" if line[4:].strip().lower() == "off" else "de"
    except OSError:
        pass
    return "de" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x07 else "en"


LANG = game_language()
T = {
    "de": {"title": "Moorhuhn Kart 2 – Aufnahme", "start": "Start", "stop": "Stopp", "folder": "Aufnahmen-Ordner öffnen",
           "ready": "Bereit.", "waiting": "Warte auf das Spiel …", "recording": "Aufnahme läuft.",
           "paused": "Pause, solange das Spiel nicht vorn ist.",
           "saving": "Speichere …", "saved": "Gespeichert.", "nothing": "Nichts gewählt: Daten, Video oder Ton ankreuzen.",
           "no_ffmpeg": "Video und Ton brauchen ffmpeg:\nwinget install Gyan.FFmpeg",
           "twice": "Die Aufnahme läuft schon (in einem anderen Fenster oder einer Konsole).",
           "busy": "Die Aufnahme wird noch gespeichert. Das Fenster schließt danach von selbst.",
           "with_game": "Mit dem Spiel starten",
           "delete": "Aufnahmen löschen nach:", "days": "Tagen (0 = nie)", "deleted": "Alte Dateien gelöscht: %d.",
           "not_deleted": "Keine alten Aufnahmen gelöscht, recorder.json prüfen:\n%s"},
    "en": {"title": "Moorhuhn Kart 2 – recorder", "start": "Start", "stop": "Stop", "folder": "Open recordings folder",
           "ready": "Ready.", "waiting": "Waiting for the game …", "recording": "Recording.",
           "paused": "Paused while the game is not in front.",
           "saving": "Saving …", "saved": "Saved.", "nothing": "Nothing chosen: tick data, video or sound.",
           "no_ffmpeg": "Video and sound need ffmpeg:\nwinget install Gyan.FFmpeg",
           "twice": "The recorder runs already (in another window or a console).",
           "busy": "The recording is still being saved. The window closes by itself afterwards.",
           "with_game": "Start with the game",
           "delete": "Delete recordings after:", "days": "days (0 = never)", "deleted": "Old files deleted: %d.",
           "not_deleted": "No old recordings deleted, check recorder.json:\n%s"},
}[LANG]
OUT = R.DEFAULT_OUT
STORE = os.path.join(OUT, "recorder.json")
MARKER = os.path.join(OUT, "autostart.txt")      # the patched game starts the recorder while it is there
MARKER_TEXT = ("While this file is here, the patched game starts race_recorder.pyw --with-game when it\r\n"
               "opens: it records with the last choices of the window. Untick \"Mit dem Spiel starten\"\r\n"
               "(\"Start with the game\") in the window, or delete this file, to stop that.\r\n")
WAIT_FOR_GAME = 60                               # --with-game: seconds to wait for the game, then end


def set_with_game(on):
    """Write or delete the file that makes the patched game start the recorder."""
    try:
        if on:
            with open(MARKER, "w", encoding="ascii", newline="") as f:
                f.write(MARKER_TEXT)
        elif os.path.exists(MARKER):
            os.remove(MARKER)
    except OSError:
        pass


def choice_labels(s):
    """The entries of a choice as the window shows them: the label, and its size if it has one."""
    return [c[1 if LANG == "de" else 2] + (" (%s)" % c[3] if len(c) > 3 else "") for c in s["choices"]]


def read_store():
    """What recorder.json holds ({} without the file); ValueError when it is not readable."""
    try:
        with open(STORE, encoding="utf-8-sig") as f:
            saved = json.load(f)
    except FileNotFoundError:
        return {}
    except OSError as e:
        raise ValueError(str(e)) from None
    if not isinstance(saved, dict):
        raise ValueError("recorder.json: not a JSON object")
    return saved


def load_choices():
    opt = R.default_options("ui")
    try:
        opt.update({k: v for k, v in read_store().items() if k in opt})
    except ValueError:
        pass
    return opt


def save_choices(opt):
    """Write these values into recorder.json; the others in it stay ("keep" is edited by hand). A
    file with a typing mistake stays as it is, so the list in it is not lost."""
    try:
        saved = read_store()
        saved.update(opt)
        os.makedirs(OUT, exist_ok=True)
        with open(STORE, "w", encoding="utf-8") as f:
            json.dump(saved, f, indent=1, ensure_ascii=False)
    except (OSError, ValueError):
        pass


def delete_old():
    """Delete the old recordings as recorder.json says (read now, so an edit by hand counts at once).
    Returns (names of the deleted files, error text or None)."""
    try:
        saved = read_store()
        return R.delete_old_recordings(os.path.join(OUT, "video"), os.path.join(OUT, R.DATA_SUB),
                                       saved.get("delete_after_days", 0), saved.get("keep", [])), None
    except (OSError, ValueError) as e:
        return [], str(e)


class Window:
    def __init__(self, root):
        self.root = root
        self.ffmpeg = R.find_ffmpeg()
        self.events = queue.Queue()
        self.rec = None
        self.closing = False
        self.last = None
        root.title(T["title"])
        root.resizable(False, False)
        frame = ttk.Frame(root, padding=12)
        frame.grid(sticky="nsew")

        opt = load_choices()
        self.vars, self.widgets = {}, {}
        self.sizes = {}              # key -> the grey label with its disk space
        row = 0
        for s in R.SETTINGS:         # one row per setting: the switch or the choice, then its size
            if s.get("window") is False:
                continue
            if s["kind"] == "switch":
                v = tk.BooleanVar(value=bool(opt[s["key"]]))
                w = ttk.Checkbutton(frame, text=s[LANG], variable=v, command=self.update_widgets)
                w.grid(row=row, column=0, sticky="w", pady=1)
                size = ttk.Label(frame, foreground="#777")
                size.grid(row=row, column=1, sticky="w", padx=(10, 0))
                self.sizes[s["key"]] = size
            else:
                labels = choice_labels(s)
                values = [c[0] for c in s["choices"]]
                v = tk.StringVar(value=labels[values.index(opt[s["key"]])] if opt[s["key"]] in values else labels[0])
                ttk.Label(frame, text=s[LANG] + ":").grid(row=row, column=0, sticky="w", pady=(6, 0))
                w = ttk.Combobox(frame, textvariable=v, values=labels, state="readonly",
                                 width=max(len(x) for x in labels) + 1)
                w.grid(row=row, column=1, sticky="w", padx=(10, 0), pady=(6, 0))
                w.bind("<<ComboboxSelected>>", lambda e: self.update_widgets())
            row += 1
            self.vars[s["key"]], self.widgets[s["key"]] = v, w

        # after how many days a recording goes (0: never); saved at once, it counts after the next recording
        ttk.Label(frame, text=T["delete"]).grid(row=row, column=0, sticky="w", pady=(6, 0))
        days = ttk.Frame(frame)
        days.grid(row=row, column=1, sticky="w", padx=(10, 0), pady=(6, 0))
        try:
            saved_days = read_store().get("delete_after_days", 0)
        except ValueError:
            saved_days = 0
        self.days = tk.StringVar(value=str(saved_days))
        digits = root.register(lambda text: text == "" or (text.isascii() and text.isdigit() and len(text) <= 4))
        ttk.Spinbox(days, from_=0, to=9999, width=5, textvariable=self.days, validate="key",
                    validatecommand=(digits, "%P")).grid(row=0, column=0)
        ttk.Label(days, text=T["days"]).grid(row=0, column=1, padx=(6, 0))
        self.days.trace_add("write", lambda *a: self.days.get().isdigit() and
                            save_choices({"delete_after_days": int(self.days.get())}))
        row += 1

        self.clock = ttk.Label(frame, text="00:00", font=("Segoe UI", 26))
        self.clock.grid(row=row, column=0, columnspan=2, pady=(10, 0))
        self.status = ttk.Label(frame, text=T["ready"], wraplength=300, justify="center")
        self.status.grid(row=row + 1, column=0, columnspan=2)
        # the files of the last game, one per line: a list with a scrollbar, since a long game
        # leaves one .csv per race; shown only after a save
        self.files = ttk.Frame(frame)
        self.files.grid(row=row + 2, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        self.files.columnconfigure(0, weight=1)
        self.file_list = tk.Listbox(self.files, width=1, height=1, activestyle="none", borderwidth=1,
                                    highlightthickness=0, font=("Segoe UI", 9))
        self.file_list.grid(row=0, column=0, sticky="ew")
        self.file_scroll = ttk.Scrollbar(self.files, orient="vertical", command=self.file_list.yview)
        self.file_list.configure(yscrollcommand=self.file_scroll.set)
        self.files.grid_remove()
        self.button = ttk.Button(frame, text=T["start"], command=self.toggle, width=14)
        self.button.grid(row=row + 3, column=0, columnspan=2, pady=(10, 4))
        link = ttk.Label(frame, text=T["folder"], foreground="#0563c1", cursor="hand2", font=("Segoe UI", 9, "underline"))
        link.grid(row=row + 4, column=0, columnspan=2)
        link.bind("<Button-1>", lambda e: self.open_folder())
        # the game starts the recorder: only next to a game (the folder above holds MHK2-XXL.exe)
        self.with_game = tk.BooleanVar(value=os.path.exists(MARKER))
        box = ttk.Checkbutton(frame, text=T["with_game"], variable=self.with_game,
                              command=lambda: set_with_game(self.with_game.get()))
        box.grid(row=row + 5, column=0, columnspan=2, pady=(8, 0))
        if not R.own_game_dir():
            box.state(["disabled"])
        self.hint = ttk.Label(frame, text="" if self.ffmpeg else T["no_ffmpeg"], foreground="#a33", justify="center")
        self.hint.grid(row=row + 6, column=0, columnspan=2, pady=(6, 0))
        self.update_widgets()
        # wide enough for the whole title: Windows draws it in Segoe UI 9, with the icon and three
        # buttons (about 170 px) beside it
        root.update_idletasks()
        self.width = max(root.winfo_reqwidth(), tkfont.Font(family="Segoe UI", size=9).measure(T["title"]) + 170)
        root.minsize(self.width, 0)
        self.fit()
        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)
        root.columnconfigure(0, weight=1)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.tick()

    def choices(self):
        opt = {}
        for s in R.SETTINGS:
            if s["key"] not in self.vars:
                opt[s["key"]] = s["ui"]
            elif s["kind"] == "switch":
                opt[s["key"]] = self.vars[s["key"]].get()
            else:
                opt[s["key"]] = s["choices"][choice_labels(s).index(self.vars[s["key"]].get())][0]
        return opt

    def update_widgets(self):
        busy = self.rec is not None
        opt = self.choices()
        for s in R.SETTINGS:
            w = self.widgets.get(s["key"])
            if not w:
                continue
            if s["key"] in self.sizes:     # its disk space; the video's comes from the chosen quality
                text = s["size"][LANG != "de"] if s.get("size") else ""
                src = next((x for x in R.SETTINGS if x["key"] == s.get("size_from")), None)
                if src:
                    entry = next(c for c in src["choices"] if c[0] == opt[src["key"]])
                    text = entry[3] if len(entry) > 3 else ""
                self.sizes[s["key"]].configure(text=text)
            usable = not busy and not (s.get("ffmpeg") and not self.ffmpeg) and (not s.get("needs") or opt[s["needs"]])
            if s["kind"] == "switch":
                w.state(["!disabled"] if usable else ["disabled"])
            else:
                w.configure(state="readonly" if usable else "disabled")

    def toggle(self):
        if self.rec:
            self.button.state(["disabled"])
            self.rec.stop(wait=False)
            return
        opt = self.choices()
        if not self.ffmpeg:
            opt = {k: (v and not any(s["key"] == k and s.get("ffmpeg") for s in R.SETTINGS)) if isinstance(v, bool) else v
                   for k, v in opt.items()}
        if not (opt["data"] or opt["video"] or opt["audio"]):
            self.status.configure(text=T["nothing"])
            return
        save_choices(self.choices())
        self.rec = R.Recorder(OUT, opt, repeat=False, on_event=lambda kind, text: self.events.put((kind, text)),
                              data_dir=os.path.join(OUT, R.DATA_SUB))
        self.button.configure(text=T["stop"])
        self.clock.configure(text="00:00")
        self.show_files([])
        self.last = None
        self.update_widgets()
        self.rec.start()

    def tick(self):
        while True:
            try:
                kind, text = self.events.get_nowait()
            except queue.Empty:
                break
            before = self.last
            if kind != "info":
                self.last = kind
            if kind in ("waiting", "recording", "saving"):
                self.status.configure(text=T[kind])
            elif kind in ("paused", "resumed"):
                self.status.configure(text=T["paused" if kind == "paused" else "recording"])
            elif kind == "saved":
                gone, err = delete_old()
                note = T["not_deleted"] % err if err else T["deleted"] % len(gone) if gone else ""
                self.status.configure(text=T["saved"] + ("\n" + note if note else ""))
                self.show_files([os.path.basename(f) for f in text.split("\n")] if text else [])
            elif kind == "error":
                self.status.configure(text=text)
            elif kind == "idle":
                if before in ("waiting", "recording", "paused", "resumed"):      # stopped before anything was saved
                    self.status.configure(text=T["ready"])
                self.rec = None
                self.button.configure(text=T["start"])
                self.button.state(["!disabled"])
                self.update_widgets()
                if self.closing:
                    self.root.destroy()
                    return
        t = self.rec.elapsed() if self.rec else None
        if t is not None:
            self.clock.configure(text="%02d:%02d" % divmod(int(t), 60) if t < 3600 else
                                 "%d:%02d:%02d" % (t // 3600, t % 3600 // 60, t % 60))
        self.root.after(250, self.tick)

    FILE_ROWS = 8                    # the list's height; more files scroll

    def show_files(self, names):
        """The saved files in the list below the status (none: hidden), the window fitted to it."""
        self.file_list.delete(0, "end")
        for n in names:
            self.file_list.insert("end", n)
        if names:
            self.file_list.configure(height=min(len(names), self.FILE_ROWS))
            if len(names) > self.FILE_ROWS:
                self.file_scroll.grid(row=0, column=1, sticky="ns")
            else:
                self.file_scroll.grid_remove()
            self.files.grid()
        else:
            self.files.grid_remove()
        self.fit()

    def fit(self):
        """The window as high as its content (it is not resizable, so it does not grow by itself)."""
        self.root.update_idletasks()
        self.root.geometry("%dx%d" % (self.width, self.root.winfo_reqheight()))

    def open_folder(self):
        os.makedirs(OUT, exist_ok=True)
        os.startfile(OUT)

    def close(self):
        if not self.rec:
            self.root.destroy()
            return
        self.closing = True
        self.status.configure(text=T["busy"])
        self.button.state(["disabled"])
        self.rec.stop(wait=False)


def with_game():
    """--with-game, started by the patched game: no window; record the game of this folder with the
    last choices until it ends. Ends at once when a recorder runs already, and after
    WAIT_FOR_GAME seconds when no game of this folder shows up."""
    lock = R.one_recorder_only()
    if not lock:
        return
    opt = load_choices()
    if not R.find_ffmpeg():
        opt["video"] = opt["audio"] = False
    done = threading.Event()
    last = {"kind": None}
    with open(os.path.join(OUT, "with-game.log"), "w", encoding="utf-8") as log:
        def on_event(kind, text=""):
            if kind != "info":
                last["kind"] = kind
            log.write("%s %-9s %s\n" % (time.strftime("%H:%M:%S"), kind, text.replace("\n", " | ")))
            log.flush()
            if kind == "idle":
                done.set()
        rec = R.Recorder(OUT, opt, repeat=False, on_event=on_event, data_dir=os.path.join(OUT, R.DATA_SUB),
                         game_dir=R.own_game_dir())
        rec.start()
        start = time.time()
        while not done.wait(1.0):
            if last["kind"] == "waiting" and time.time() - start > WAIT_FOR_GAME:
                on_event("info", "no game of this folder after %d s - ending" % WAIT_FOR_GAME)
                rec.stop()
        gone, err = delete_old()
        if err:
            on_event("error", "no old recordings deleted: %s" % err)
        elif gone:
            on_event("info", "old files deleted: %s" % ", ".join(gone))


def main():
    if "--with-game" in sys.argv[1:]:
        with_game()
        return
    root = tk.Tk()
    lock = R.one_recorder_only()
    if not lock:
        root.withdraw()
        messagebox.showinfo(T["title"], T["twice"])
        return
    Window(root)
    root.mainloop()


if __name__ == "__main__":
    main()
