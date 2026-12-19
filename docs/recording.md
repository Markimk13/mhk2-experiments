[← Overview](../README.md) · [All documents](README.md)

# Race recorder

The race recorder is a small program next to the game. It records your races as a video with
sound, and it can also record the data of every kart. Use it to keep a good run, or to show a
problem when you report it.

## Where to find it

The zip has the recorder in the folder `recordings` of your game folder. It needs two programs:

1. Install [Python 3](https://www.python.org/downloads/). The patcher's commands need it too.
2. For video and sound, install ffmpeg. Open PowerShell and run this command:

```powershell
winget install Gyan.FFmpeg
```

3. Double-click `recordings\race_recorder.pyw`. A small window opens.

Without ffmpeg, the window greys out *Video* and *Ton* (sound). *Daten* (data) works without it.

## How to use it

1. Tick what you want to record.
2. Click *Start*. The recorder waits for the game. Start the game before or after.
3. Play. The window shows how long it has recorded.
4. Click *Stopp* (stop), or close the game. The recorder saves the files.
5. Click *Aufnahmen-Ordner öffnen* (open recordings folder) to see them.

Next to each setting, the window shows how much disk space it takes per minute. It keeps your
choices for the next time. Its texts are in the language of the game's patch texts: German with the
German zip, English with the English zip.

| Setting | Values | Default | What it does |
| --- | --- | --- | --- |
| *Daten* (data) | on, off | off | Writes the position, speed and more of every kart in every frame, as a `.csv` file for each race. |
| *Video* | on, off | on | Films the game window, menus included. |
| *Ton* (sound) | on, off | on | Records the sound of the game, and only of the game. Chat and other programs are not in it. |
| *Aufnahmen löschen nach* (delete recordings after) | 0 to 9999 days | 0 (never) | Deletes videos and data that are older than this. See [Delete old recordings](#delete-old-recordings). |
| *Qualität* (quality) | *hoch*, *normal*, *klein* (high, normal, small) | *normal* | Sets the video's quality and size. *normal* looks the same as *hoch*. *klein* makes sand and grass a little smoother. |

## Start it with the game

The game can start the recorder itself, so you never forget it. Tick *Mit dem Spiel starten*
(start with the game) in the recorder's window. From then on, each time you open the game:

- The recorder starts in the background, without a window, and records with the choices you
  made last in the window.
- It records only the game in its own game folder, not another copy of the game.
- When you close the game, it saves the files and ends.

The box writes the file `recordings\autostart.txt`. The game starts the recorder only while that
file is there. Untick the box, or delete the file, to stop it. If a recorder runs already, for
example the window, the one the game starts ends at once. What it did is in
`recordings\with-game.log`.

## Delete old recordings

The recorder can delete old recordings itself. Set the number of days in *Aufnahmen löschen nach*
(delete recordings after). With 0, it keeps all recordings.

The recorder checks the files after each recording, also when the game started it. It uses the
date in the file name. It deletes the files permanently, not into the recycle bin. The data of a
race is deleted together with its video.

To keep a video and the data of its races longer, add the video's name to the list `keep`:

1. Open `recordings\recorder.json` in a text editor. If the file is not there, change the number
   of days in the window once.
2. Add the list `keep` with the names of the videos, without `.mkv`:

```json
{
 "delete_after_days": 7,
 "keep": ["2026-12-12 23-15-38", "2026-12-19 01-46-02"]
}
```

3. Leave the other lines in the file as they are. Put a comma between two entries.

If you recorded a race without video, use the name of its data file, such as
`20261219_014755_c0_t0`.

To let the recorder delete a recording again, remove its name from the list. If the recorder cannot
read the file or a name in it, it deletes nothing and says so.

## Where the files go

The recorder writes into its own folder `recordings` in your game folder:

- `recordings\video\<date> <time>.mkv`: the video. With *Video* and *Ton* on, the sound is in
  the same file. The recorder deletes the separate sound file and its helper files when it has
  put the sound into the video.
- `recordings\data\<date>_<time>_c<class>_t<track>.csv` and `.json`: the data of one race, with
  *Daten* on.

A minute of video takes about 35 MB (*klein*) to 75 MB (*hoch*). The data of a race of three
minutes takes about 2 MB for each kart in the race. The sound alone takes about 1.4 MB per minute.

## Report a problem with a recording

A recording shows what happened better than a description. To report a problem:

1. Start the recorder with *Video* and *Ton*. Also tick *Daten* when the problem is about how
   a kart drives, a crash or the computer karts.
2. Play until the problem happens. Then click *Stopp*.
3. Open a [GitHub issue](https://github.com/Markimk13/mhk2-experiments/issues). Say what
   happened and at which second of the video.
4. Attach the files. GitHub takes files up to 100 MB. Cut a longer video, or share it by a
   link.

What a recording contains:

- The video shows only the game window. It shows no mouse pointer and no other windows.
- The sound comes only from the game.
- The data has only values of the game: class, track, karts, positions, speeds, tuning values.
  It has no names of players, folders or of your PC.
- The video can show your player name when the game shows it, for example in the highscore list.

## Good to know

- The recorder only reads the game. It sends no keys and changes nothing in the game or in
  `settings.dat`.
- It works in a window and in fullscreen.
- Only one recorder runs at a time.
- When you change the resolution, the game makes a new window. The recorder then starts a new
  video file.
- If a merge of picture and sound fails, the recorder keeps the separate files and says so in
  its window.

## Details

This section is for players who want the numbers and for players who analyse the data.

The video is H.264 at 60 frames per second. The recorder takes the first encoder that works:
NVIDIA, AMD, Intel, or else the processor. The sound is AAC at 192 kbit/s. The sizes per minute
come from 800x600 on a PC with an AMD graphics chip: *hoch* about 75 MB, *normal* about 50 MB,
*klein* about 35 MB.

Each race's `.json` names the video and the second of the video at which the race clock starts
(`video`, `video_t`). The `.csv` has one row for each kart and each frame of the game. The top
of `recordings\race_recorder.py` describes every column.

The recorder also runs in PowerShell, without the window. Open PowerShell in the game folder.
These commands show its options and record data, video and sound into one file for each video:

```powershell
py recordings\race_recorder.py --help
```

```powershell
py recordings\race_recorder.py --video --audio --merge
```
