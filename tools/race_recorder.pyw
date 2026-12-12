"""The race recorder's window: tick what to record, press Start, play, press Stopp.

Double-click this file (it needs Python 3; video and sound also need ffmpeg). The settings come
from the list SETTINGS in race_recorder.py, so a setting added there shows up here by itself. The
last choices are kept in recorder.json beside this file. Texts follow the game's patch texts
(data\\MK2\\text-20.csv: the German or the English release); without them, German when Windows is
German, otherwise English. In the release zip this file lies in recordings\\ of the game folder and records
into that folder: videos into video\\ (with video and sound, each one .mkv with the sound), the
race data into data\\.

--autostart (for a shortcut in the Windows startup folder; deploy_build.py makes one): the window
opens minimized and starts at once with the last choices, records every run of the game until it
is closed, and records only the game in the folder above recordings\\. If a recorder runs
already, it ends without a message.
"""
import ctypes
import json
import os
import queue
import sys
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
           "saving": "Speichere …", "saved": "Gespeichert.", "nothing": "Nichts gewählt: Daten, Video oder Ton ankreuzen.",
           "no_ffmpeg": "Video und Ton brauchen ffmpeg:\nwinget install Gyan.FFmpeg",
           "twice": "Die Aufnahme läuft schon (in einem anderen Fenster oder einer Konsole).",
           "busy": "Die Aufnahme wird noch gespeichert. Das Fenster schließt danach von selbst."},
    "en": {"title": "Moorhuhn Kart 2 – recorder", "start": "Start", "stop": "Stop", "folder": "Open recordings folder",
           "ready": "Ready.", "waiting": "Waiting for the game …", "recording": "Recording.",
           "saving": "Saving …", "saved": "Saved.", "nothing": "Nothing chosen: tick data, video or sound.",
           "no_ffmpeg": "Video and sound need ffmpeg:\nwinget install Gyan.FFmpeg",
           "twice": "The recorder runs already (in another window or a console).",
           "busy": "The recording is still being saved. The window closes by itself afterwards."},
}[LANG]
OUT = R.DEFAULT_OUT
STORE = os.path.join(OUT, "recorder.json")


def choice_labels(s):
    """The entries of a choice as the window shows them: the label, and its size if it has one."""
    return [c[1 if LANG == "de" else 2] + (" (%s)" % c[3] if len(c) > 3 else "") for c in s["choices"]]


def load_choices():
    opt = R.default_options("ui")
    try:
        with open(STORE, encoding="utf-8") as f:
            saved = json.load(f)
        opt.update({k: v for k, v in saved.items() if k in opt})
    except (OSError, ValueError):
        pass
    return opt


def save_choices(opt):
    try:
        os.makedirs(OUT, exist_ok=True)
        with open(STORE, "w", encoding="utf-8") as f:
            json.dump(opt, f, indent=1)
    except OSError:
        pass


class Window:
    def __init__(self, root, autostart=False):
        self.root = root
        self.autostart = autostart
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
        self.hint = ttk.Label(frame, text="" if self.ffmpeg else T["no_ffmpeg"], foreground="#a33", justify="center")
        self.hint.grid(row=row + 5, column=0, columnspan=2, pady=(6, 0))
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
        if autostart:
            root.iconify()
            self.toggle()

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
        if not self.autostart:                 # autostart keeps the choices as they are
            save_choices(self.choices())
        # autostart: every run of the game until the window closes, only the game of this folder
        self.rec = R.Recorder(OUT, opt, repeat=self.autostart, on_event=lambda kind, text: self.events.put((kind, text)),
                              data_dir=os.path.join(OUT, R.DATA_SUB),
                              game_dir=R.own_game_dir() if self.autostart else None)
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
            elif kind == "saved":
                self.status.configure(text=T["saved"])
                self.show_files([os.path.basename(f) for f in text.split("\n")] if text else [])
            elif kind == "error":
                self.status.configure(text=text)
            elif kind == "idle":
                if before in ("waiting", "recording"):      # stopped before anything was saved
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


def main():
    autostart = "--autostart" in sys.argv[1:]
    root = tk.Tk()
    lock = R.one_recorder_only()
    if not lock:
        root.withdraw()
        if not autostart:
            messagebox.showinfo(T["title"], T["twice"])
        return
    Window(root, autostart)
    root.mainloop()


if __name__ == "__main__":
    main()
