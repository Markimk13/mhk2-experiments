---
name: showcase-video
description: Make the ~1 min showcase clip of the patch (README, release): film races and menus with race_recorder.py --video or OBS, find the scene times, cut with cut_video.py under GitHub's 10 MB. Use when the user wants a new clip, a recording checked, or a recording repaired.
---

# Showcase video

The clip shows in about 1 minute what the patch adds. GitHub takes videos of up to 10 MB in
issues, PRs, release notes and the README (free account), so the clip must stay under that.

## The user's rules for a clip

- At most ~20 s of settings, and only the most important ones.
- No track names in the labels ("we all know them").
- Few race clips (5), each 7-8 s, rather than many short ones.
- *Verbesserte Gegner* shows an opponent crossing a difficult part. `.claude/sandbox/tools/opp_ahead.py` finds
  opponents ahead of the player in curves and jumps (the 2026-11-26 clip used the Insel bridge).
- No scene in which a computer kart shows a bug.
- Menus get one continuous soundtrack: mark every menu scene after the first with `+` in the
  scene list. The picture cuts and the sound runs on. Clicks don't matter, but music that jumps
  every few seconds disturbs.

## 1. Record

**With the race recorder (preferred).** The user plays; Claude does not start the real game.

```powershell
py .claude\sandbox\tools\race_recorder.py --video --audio
```

- `--video` films the game window with ffmpeg's `gfxcapture` (only the game window, even when
  covered, no cursor, no focus) into `runs\user\video\<date time>.mkv`, at the game's own size.
  Each race's .json gets `video_t`, the second of the video at race time 0 (sync within ~20 ms), and after a pause
  in the race `shifts`: take `media_time(meta, t)` of `tools/race_recorder.py`, not `video_t` + t.
  Fullscreen works too.
- `--quality high|normal|small` (base value 20/24/28, default normal, any number works): about
  79 / 50 / 32 MB per minute with AMF. 20 and 23 look the same; from 26 the sand gets smoother.
- The encoder is the first that works of NVENC, AMF, QSV, libx264. The user's laptop uses AMF.
- `--audio` records only the game's sound (process loopback, `procaudio.py`) into a separate
  `<date time>.m4a`. The video's .json gets `audio_offset`, each race `audio_t`. Test games run
  with volume 0: never play sound on the user's speakers in a test.
- `merge_av.py VIDEO.mkv [--mp4]` or `--all` writes "<name> mit Ton.mkv" with picture and sound
  (stream copy, sound cut to the video's length).

**With OBS.** Run `race_recorder.py` next to the game, so the races can be found in the video.
Settings → Video: base and output resolution = the game's window size. Right-click the game
source → Transform → Fit to screen. Otherwise OBS scales a large canvas down and the game ends
up in a corner.

## 2. Find the scenes

1. `py .claude\sandbox\tools\video_scenes.py races RECORDING` lists the recorder's races at
   their video times (`--video` file: from `video_t`; OBS file: from its name's start time and
   the CSV file times, about ±1 s), and where karts were closest to the player.
2. `video_scenes.py sheet RECORDING FROM TO` makes a 1-second contact sheet. Pick menu scenes
   from it with about 0.5 s slack: a tile shows the frame at its time. Scenes cut on 3-second
   sheets came out wrong.
3. Write the scene list (`MM:SS-MM:SS label`). Example: `.claude/sandbox/tools/cut_video_example.txt`
   (the 2026-11-26 clip: 15 scenes, 80 s at 800x600 30 fps with `--fps 30`, 9.3 MB).

## 3. Cut

```powershell
py .claude\sandbox\tools\cut_video.py RECORDING SCENES.txt --height 448
```

`--height`: twice the game picture in the recording; leave it out for a full-size recording.
The script crops to the game picture, sharpens (CAS 0.7), adds the labels and encodes two-pass
H.264 to 9.5 MB. It is deterministic: the same scene list gives a byte-identical file. AI
upscaling was not tried: it needs a download and can invent letters in the small menu text.

## Where the clip goes

No video goes into git, not even the finished clip: every update would add ~9 MB to the history
for good. The user keeps it locally as `docs\showcase.mp4`, ignored through the checkout's
`.git/info/exclude`, not `.gitignore`. Replace the file when a new clip is made. Recordings lie
untracked in the repository and are never committed.

## Traps

- **An .mkv without an end** (no duration, players cannot jump): ffmpeg was killed, for example
  when the game closed in fullscreen. A stream copy repairs it without loss. The recorder does it
  by itself after a hard stop; `merge_av.py --fix` repairs an .mkv or .m4a of a killed recorder.
- **One recorder at a time.** A named mutex (`Local\mhk2-race-recorder`) stops a second one,
  and a file name that exists gets " (2)".
