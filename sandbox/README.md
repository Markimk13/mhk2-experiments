# sandbox – test tools and test games

Where the exe is taken apart and the patch is tested. Nothing in it is needed to build or use
the patch. Git keeps the scripts and the test fixtures; the rest is ignored (`.gitignore`)
because it can be rebuilt or is the output of test runs.

| Folder | In git | Content |
| --- | --- | --- |
| `tools/` | yes | The scripts, see the table at the end |
| `fixtures/` | yes | `Phantom\` and `settings.dat` every test scenario starts from: the game's 24 original phantoms and the user's `settings.dat` as it was on 2026-11-18 (highscores; muted and set to 640x480). The times and ranks the tests expect belong to these files |
| `work/` | no | `MHK2-XXL.orig.exe`, its disassembly (`disasm.txt`, `disasm.pickle`), texts taken out of the game data (`cfg\karts.txt`, …), listings of single functions |
| `game/`, `game2/`, … | no | Game folders to run (the extra ones for test games side by side, made by `gameslot.py`): `data\mhk2-00.dat`, the test builds (`ghost_new.exe`, `ghost_mouse.exe`, `c5_new60.exe`, `ghost_orig.exe`), `settings.dat`, `data\Phantom` |
| `builds/` | no | Outputs of the patcher that were checked or tested, with their listings |
| `runs/` | no | Recordings and logs of test runs; `runs23` is the verification of patch 1.4 |
| `shots/` | no | Screenshots the tests take |

What nothing has changed for a week goes by itself: `tools/sandbox_cleanup.py` (below) deletes old
entries of `runs/`, `results/`, `builds/`, `work/`, `shots/` and the top of the sandbox once a day.
Pictures and race data (`.png`, `.csv`) in `runs/` go after two days already, also in the worktrees.
Keep a folder longer with its path in `local.json`, `"sandbox_cleanup": {"keep": [...]}`. A
file a tool reads from `work/` (or a folder a tool keeps its state in) belongs in the script's list
`PROTECTED`, or the cleanup deletes it after a week.

## Rebuilding it

```powershell
py sandbox\tools\setup_sandbox.py
```

The game files are not in git. `sandbox\local.json` (ignored by git) says where they
are on this PC; `tools\paths.py` reads it and describes the format:

```json
{
  "original_exe": "D:/Games/Moorhuhn Kart 2/MHK2-XXL.exe",
  "game_data": "D:/Games/Moorhuhn Kart 2/data/mhk2-00.dat",
  "v11_data": "D:/Games/Moorhuhn Kart 2/data/source/mhk2-01.dat"
}
```

Only `original_exe` is required (the unpatched German V1.0). The files are only read.

The script builds `output\` with the patcher (ignored by git), copies the original exe to `work\` (SHA-256 starts with `272bfad50336ec4c`,
2 244 608 bytes), disassembles it with Visual Studio's `dumpbin.exe` (31 MB of text, 556 010
instructions) and indexes that for `dis.py`, takes `karts.txt`, `config.txt` and `text.csv` out
of `mhk2-00.dat`, copies that file to `game\data` (144 MB), restores the fixtures and makes the
test builds from `output\MHK2-XXL.exe` and the original. Run it again whenever the patcher
changed; `--no-disasm` skips the disassembly. `builds\`, `runs\` and `shots\` hold
results only and fill up again as tests run.

A test build (`prep_class5.py <exe> game\<name>.exe [frame cap] [--mouse]`, or `prep_ghost.py`,
`prep_opt.py`, `prep_fps.py`) is a windowed copy of the game that runs without focus and takes
its inputs from memory. Without a frame cap it runs at the game's own 200 FPS.

## Running the tests

First the unit tests, which need no game run (about a second; the build tests are skipped
without `local.json`): `py -m unittest discover -s tests`. They live in `tests\` at the
repository root, with their fixture `tests\fixtures\challenge_draws_v1.json` (202 random and
200 daily draws; `draw_snapshot.py fixture` writes it again after a wanted change of the draw).
Run them after every change to the patcher.

The skill [game-test](../.claude/skills/game-test/SKILL.md) says how: `jobs.py`, single scenarios, the
rules of `gameslot.py` for several test games at once, and how to stop them. The skill
[patch-check](../.claude/skills/patch-check/SKILL.md) compares new patcher code with dumpbin's listing.

## The scripts

### Setup

- `paths.py` (where the game files are: `local.json`)
- `font_accents.py --table` (writes `tools/mhk2patch/font_letters.py`: what each letter with an accent that the menu fonts lack is put together of; the patch does it in the game out of the player's own glyphs) or `font_accents.py <out dir> [letters]` (pictures of those letters; they hold the game's glyphs, so they go into an ignored folder like `sandbox/runs/`)
- `kana_font.py <DelaGothicOne-Regular.ttf> --table` (writes `tools/mhk2patch/kana_glyphs.py`, the kana of the Japanese texts, out of that free font; the font itself is not in git) or `--look <out.png>` (a picture beside the game's letters: into an ignored folder)
- `star_font.py` (draws the star of the medals and writes `tools/mhk2patch/star_glyph.py`)
- `pack_symbols.py [preview.png]` (draws the symbols of the level packs and the months and writes `tools/mhk2patch/pack_symbols.py`, half a minute; the preview shows the 18 tiles)
- `gametexts.py` (the language files of a test folder: put a build's in and take them out again, read the game's texts, set the language in a `settings.dat`. **The language of a test game:** `MHK2_LANG=de`, `en`, `es`, `fr`, `it`, `sv` or `ja`; without it English for the folder `game_en`, else German)
- `language_test.py <build dir> <out dir> [first] [switch] [files] [fonts] [pages_de ...] [same]` (the languages (1.14): every text in the game's memory against the language files, the start with and without a language in the save, the row *Sprache* back and forth, a third and a faulty file, one file alone; `fonts`: the letters that the patch adds; `pages_de`, `pages_fr` and so on: pictures of every page in that language, side by side; `same`, after them: the same texts after a switch as after a start; `MHK2_GAME=game_en`: on the English data)
- `text_widths.py [language ...]` (which texts of a language are wider than the German and the English one, from the fonts' own widths: look at those first in the game)
- `setup_sandbox.py` (rebuilds `output\`, `work\` and `game\`)
- `jobs.py` (all checks or a part, as small jobs on up to six game folders at once; the groups that measure driving come last, on three)
- `run_checks.sh` (the same for Git Bash)
- `deploy_build.py` (run by the git hook `.githooks/post-commit`, which `--install` turns on per clone with `core.hooksPath`: after each commit on `main` builds the exe and copies it with `text-de.csv` and `text-en.csv` into the game folders `local.json` names under `"deploy"`, `{"de": ..., "en": ...}`; only over an exe that is already patched, never while that game runs)
- `sandbox_cleanup.py` (also run by `.githooks/post-commit`, at most once a day, in the background: deletes the sandbox entries unchanged for `delete_after_days` days, except its list `PROTECTED` and the paths in `keep`; settings in `local.json`, `"sandbox_cleanup": {"delete_after_days": 7, "bulk_after_days": 2, "keep": ["game_v11"]}`, 0 or missing = off; `bulk_after_days`: the pictures and race data in `runs/`, here and in the worktrees, but not the pictures of a folder that a note names; prints the free space; report in `cleanup.log`; without arguments it only lists what would go, `--delete` deletes now)

### Disassembly

- `dis.py` (navigation over the dumpbin listing)
- `pestrings.py`
- `iat.py`
- `gpuse.py` (who uses which GameParameters field)
- `fnlist.py`
- `vt.py`
- `decall.py`
- `dispscan.py`
- `findptr.py`
- `showsites.py`

### Game data

- `datlist.py`
- `box_groups.py` (the item boxes of each track in groups, for the patcher's `BOX_GROUPS`)
- `datextract.py` (the `mhk2-NN.dat` archives)
- `mhk2crypt.py` (cipher of the `.txt` files inside)
- `settings_dump.py`
- `settings_diff.py`
- `phantom_slots.py`

### Test builds

- `prep_fps.py` (windowed, frame caps, unattended; the test builds' command slot also has a copy routine and an add routine that adds float deltas to a list of addresses in one frame, `COPY_VA` / `ADD_VA`)
- `prep_opt.py` (menu page command, injected menu keys and mouse; `prep_class5.py` adds "menu up" / "menu down" for every page, `NAV_INJ`)
- `prep_ghost.py` (name entry)
- `prep_class5.py` (the same plus "select" on the engine class menu and the championship trophy page, left / right in the highscore browsers, the inputs of the tuning page; `--mouse` for a simulated mouse)
- `pu_noinst.py` (drops the single-instance lock and switches the update check off; every build above gets it)

### Driving the game

- `gameslot.py` (starts every test game: own game folder, limit, never next to the user's game)
- `harness.py` (process, memory, screenshots)
- `optest.py` (start without focus, menu)
- `focusguard.py` (safety net: asks the game to hand the focus back, should it ever have it; keeps the game window behind the user's windows, `MHK2_WINDOW_FRONT=1` turns that off). It also
  writes how each test game ended into `sandbox/gameexits.log`: stopped by a test (exit code 7E57), by itself, or crashed, then with the address, the registers and the return addresses.
  Windows logs no crash of a test build, so look there. The `log.txt` of a game that no test stopped is kept in `runs/gone/`
- `zorder_probe.py` (measures whether a test game shows up in front)
- `remote_test.py` (has the game call its own functions through the test build's command slot; nothing is injected)
- `ghostlib.py` (time trials, forced finish, result pages, name entry)

### Test runs

- `jobs.py` (see the skill game-test)
- `parallel_check.py` (two test games side by side: start rules, focus, own pid, CPU)
- `repeat_test.py <run> <n> "<tool.py args>" ...` (runs test commands n times over the game folders and counts the failures per command, and the games that no test stopped; for a flaky test)
- `start_loop.py <exe> <starts>` (starts a test game again and again: does it always reach its menu?)
- `ghosttest.py` (phantom karts)
- `classtest.py` (the update check and its button, 200 cc, 250 cc, tuning class: class menu, records, phantom files, unlock chain, championship highscores, highscore browsers, the tuning page and the edit page with keys and with a simulated mouse, kart values)
- `focus_probe.py` (how long a test build holds the foreground while it starts)
- `class_runs.py` (standing start and top speed of a class)
- `tune_runs.py` (straight-line runs of the tuning class with given values)
- `tune_shot.py` (picture of the tuning page with given values and a selected row)
- `page_look.py` (opens any menu page and prints its items)
- `logo_word.py [preview.ppm]` (draws the word EXPERIMENTS of the logo, own letterforms, and writes `tools/mhk2patch/logo_word.py`)
- `logo_look.py <build dir> <out dir> [track ...]` (pictures of the loading screens: the title, the tracks, the menu after a race; about 20 s a track, so split the tracks over the game folders)
- `mode_shot.py` (picture of the race mode page of a build; `MHK2_GAME=game_en` for the English game data)
- `pause_look.py` (pauses a sandbox race and takes a picture of the pause page, with given tuning values and switch)
- `topspeed.py` (top speed on an endless straight: the kart jumps back along Ägypten's start straight; single runs or resumable sets on three games, any character)
- `topspeed_fit.py` (fits the patcher's top speed model to those runs)
- `topspeed_check.py` (drives a preset on the endless straight and compares with the shown top speed; jobs group `topspeed`)
- `hud_look.py` (drives a race and takes a picture of the HUD with the speed)
- `release_check.py` (builds the release zips with `make_release.py` into a sandbox folder and checks them: the files, the exe, the texts, every file of the patcher, and that the patcher of the unpacked zip builds the zip's exe; then a CHANGELOG section for the release; jobs group `release`)
- `tune_pages_look.py` (pictures of the tuning pages with given values and a selected item)
- `pick_test.py` (1.13: the tuning page with every preset, its keys against the patcher's `pick_nav`, *Geändert*, Enter; the edit page's buttons, questions and own presets; also classtest `tunepick`)
- `pick_look.py` (pictures of the tuning page with given own slots and values)
- `tune_races.py` (races of the tuning class with computer karts for sets of values, at any frame rate; flags karts whose speed runs away)
- `tune_sweep.py` (many races of random or given value sets, three games side by side, resumable; badness numbers per race)
- `tune_sweep_fit.py` (fits the *Am Limit* risk points to those races and prints the patcher's `LIMIT_POINTS`)
- `tune_limit_check.py` (races grouped by what the *Am Limit* line shows)
- `preset_search.py` (searches preset values per idea with the *Am Limit* computation)
- `preset_report.py` (raced preset candidates side by side)
- `pu_run.py` (straight-line run with a speed power-up switched on and off from outside, or with the throttle lifted at a given speed)
- `pu_survey.py` (length of every start straight)
- `regress_drive.py` (speed per class from a standing start)
- `browser_shot.py` (picture of the highscore browser)
- `savetest.py`
- `mousetest.py`
- `optrace.py`
- `text_test.py` (options switch)
- `physruns.py`
- `drive.py` (physics measurements: a scripted drive without keys, one row per frame)
- `ai_race.py` (records every kart of a race with computer karts, with the ground under each wheel (`surf0..3`), the up axis and the car state (`cstate`, power-up hits); `--ai-flat F` sets their throttle table, `--tune` takes seven or eight values, `--chars-on 0010101` / `off` sets *Pro Fahrer* and the column *An* of *Fahrer*, the line `characters:` gives each kart's character)
- `chars_page_look.py` (pictures of the page *Fahrer* without a race: *An*, *Tempo* and *Verbessert* selected; `MHK2_GAME=game_en` with the current `ghost_new.exe` in `game_en` for the English page)
- `chars_size_look.py <out dir>` (pictures of *Fahrer* with the column *Größe* and the row *Du*; `MHK2_GAME=game_en` for English)
- `figl_test.py <out dir> [look]` (the list of *Fahrer* and its details page, 2026-12-13: the row *Pro Fahrer* An / Aus, the button *Fahrer: <preset>*, the list's keys and descriptions, Enter on a preset, *Bearbeiten*, an edit that makes the choice *Geändert*, the championship line, an old save with *Pro Fahrer: Rivale*; pictures of each state; `look` skips the key checks and adds one picture per description, `info_<entry>.png`; `MHK2_GAME=game_en` with the English `text-20.csv` and the current `ghost_new.exe` in `game_en`)
- `char_pace.py <out> --variants "name=T0,..,T6[/smart];..." [--cls 4] [--tune a,..,h] [--races 2]` (race pace of each character as a computer kart, #41; a variant `name=eq` chooses *Gleich schnell*, whose tempos `ai_race.py` prints as `km_eqt:`; `ai_race.py --chars-preset N` sets the chosen entry of *Fahrer*). `gleich_look.py <out dir>` (the details page of *Fahrer* with *Gleich schnell*: *Auto* in the column *Tempo*, the numbers after an edit; `MHK2_GAME=game_en` for English)
- `kart_size_test.py <build> <out> [sizes] [tracks] [--secs N] [--karts N] [--cls N] [--preset NAME]` (the physics check of the kart size, #41 point 4: championship races (250 cc unless `--cls`; `--preset "Maximale Energie"` with `--cls 5`) with all karts at one size or mixed (size 0), counts flips, resets, hard hits and blow-ups, reads back each kart's model scale, chassis box, mass, wheel radius and the camera's longest distance, speed at 2 s / 4 s, pictures of the grid and after 12 s)
- `strength_test.py <build> <out> [pick] [values] [start] [steer] [drive] [crash] [mix] [--sets S:T,...] [--hits A:B,...] [--reps N] [--cls N] [--speed V] [--secs S]` (*Stärke*, 1.14: size and mass of every kart in each mode, the scaled Car values, standing start, full lock, the computer driving without items with its time at every 0.02 laps, one kart run into the back of a standing one, 50 mixed karts; also for a build without *Stärke*; `E2E_PLANNERS`, default 8D9000)
- `strength_look.py <out>` (*Stärke* on the menu pages: default, steps and limits, *Größe* and *Stärke* apart, an own slot, a preset, *Erweitert*, *Alles Zufall*; a picture with a selected cell of each column; `MHK2_GAME=game_en` for English)
- `water_test.py <build> <out> race|drop|mesh|dash [size] [--off] [--small] [--boost] [--cls C] [--tune A,..,H] [--raise X0,X1,Z0,Z1] [--du N] [--karts N] [--secs S] [--mode 0|4] [--track N]` (the invisible water of Sumpf, with `--track 5` of Bergwerk (`dash`: karts set in front of the wooden ramp at 100 to 500 km/h) and with `--track 1` of Winter, `payload/water.py`: falls at the low bridge and the shortcut in a race, karts set down on the road and in open water, the heights of the mesh in memory; `--off` = the game's water in the same build; `TAG=` names the files, `MHK2_SWITCHES=v11` for the V1.1 data, which then stays as `mhk2-01.dat` in the game folder: delete it)
- `resets_race.py <build> <out> key:<tenths of a s>[:<mode>[:<class>]] border:<tenths>[:<mode>[:<class>[:<track>]]] ... [--secs N]` (*Streckenrand* and *Reset-Taste* of *Gegner*, 1.14: the seconds from the key press, which the test puts in behind the key's read, or from the border mesh to the set-back; also a key held down, two players, a time trial with the game's times)
- `laps_race.py <build> <out> <laps>[:<mode>[:<karts>[:<races>[:<track>[:<class>]]]]] ... [--off]` (races of 1 to 5 laps, 1.14: each lap timed from the race clock against the slots, the result overlay, the order, the result pages, the next race; time trial and duel keep three; about 45 s a lap in 250 cc, several specs side by side)
- `laps_ach.py <build> <out> [boxes] [hits] [trophy]` (won races and trophies of 1 to 5 laps: which achievements count)
- `laps_save.py <build>` (5 laps in the save, still there after a restart)
- `resets_look.py <build> <out>` (*Runden* and the three resets on the tab *Strecke*: saves without the laps, saves with *Runterfall-Zeit*, the rows, steps and explanations, the championship page's line, the eight rows of *Bearbeiten*, the walkthrough)
- `track_var_live.py <out> [--secs S] <level>:<variant> ...` (track variants in races, six games at a time; TRACK_GRID, TRACK_TRACE, TRACK_WHERE: see the notes [Track variants](../.claude/notes/mhk2-track-variants.md))
- `track_var_page.py <out>` (the page *Strecken-Varianten*, pictures too; MHK2_LANG for another language)
- `track_tool.py starts|pairs|hangs` (numbers of the tracks: the start of a reversed track, the pairs of the road edges, where karts stand in a trace)
- `track_mod.c` (the code that changes a track; `track_mod.sh` turns it into the patcher's table with `c2py.py`, `track_host.py` runs it without the game, `track_check_all.sh` checks every file of every track)
- `track_fuzz.py [seconds] [seed]` (broken and absurd track files through `track_mod.c`, without the game)
- `track_editor_serve.py [port]` (the track editor with the sandbox's game data for the built-in browser, on this PC only)
- `game_stack.py` (where a hanging test game of ours stands: its stack, read only)
- `track_gravity.py <build> <out> [case ..]` (*Schwerkraft* of the tab *Strecke*: the world's gravity at the race start in every mode against `model.world_gravity`, and that the computer karts drive; 13 cases side by side, about a minute)
- `unit_parallel.sh` (the unit tests, one process per file, six at a time: 5 s instead of 20)
- `cam_stuck.py <build> <out file> [sizes] [tracks] [--at P --karts N --tune A,..,H] [--pull D]` (how fast the camera goes back behind a kart after a wall or a crash pulled it in; how often the track itself pulls it in, `--shots N`: pictures of these places), `cam_replay.py <recording.csv> <level.bsp> <size> <from> <to>` (the same computed along a recording, no game)
- `exeval.py ADDR[:f|d|i] ...` (numbers stored in the original exe)
- `finish_test.py <build> <out> live|pace [size] [--track N] [--karts N] [--cls N] [--mode N] [--tune A,..,H] [--tempo N] [--stand K,..] [--force] [--secs S] [--laps N]` (the times of the karts still on the road at the race end: against `model.finish_times` in a race, and against the times the karts then really reach; `--force` with `--mode 3`: computer karts put through the line just before and after player 1, against `model.finish_order`)
- `mesh_gaps.py`, `road_gaps.py <track folder 1..8> <recordings> [--max 0.6]` (where the ground lies close above an invisible mesh that puts karts back; the second only where recorded karts drove)
- `size_jerk.py <build> <out> race|lift <size> [--track N] [--secs S] [--karts N] [--fps N]` (sudden losses of speed at one size: in a race of computer karts, split by throttle and steering; and the move full lock, then off the throttle, with player 1)
- `size_start.py <build> <out> [sizes] [track] [--cls N]` (standing start of player 1 at each size, 2 karts: speed every 0.5 s for 8 s, front / rear wheels off and the lowest up.y in the first 3 s)
- `size_steer.py <build> <out> [sizes] [speeds] [track] [--cls N] [--hold S] [--steer F] [--right]` (steering of player 1 at each size, 2 karts: full throttle to the speed, then full lock while the throttle holds the speed; turn rate, path radius, time to 63 % of the turn, slip, and a trace every 0.1 s of turn rate / speed / wheel angle / fewest wheels down. Use track 0: the Egypt start is too bumpy for it)
- `size_tap.py <build> <out file> tap|hills <size> [--track N] [--tune a,..,h] [--speed V] [--secs S] [--reps N]` (tap: the turn of player 1 after full lock for 0.1 / 0.2 / 0.5 s at a speed; hills: 7 computer karts at one size on Bergwerk, share of time with a wheel off the road, jumps of the turn rate, laps)
- `size_speed.py <build> <out file> <sizes, e.g. 100,50,200,200/50> [--tests go,flat,brake,turn] [--tune preset|a,..,h] [--speed V] [--frames csv] [--slide F] [--res F] [--gap D]` (speed of player 1 per size and *Stärke*, 2 karts, Egypt, `turn` on Moorhuhn X: `flat` = full throttle from 40 units/s on level road, the reliable one; `go` = standing start, `brake`, `turn`. A line that says "other kart 2.4", a large "aside" or "hit by an item" is spoilt. For every new value that acts on the kart: 50 and 200 % must match 100 %)
- `size_race.py <build> <out csv> [--tune ..] [--tracks 5,3] [--rot 0-6] [--secs S] [--smart 0|1] [--same SIZE] [--stops file]`, `size_race.py report <csv>..` (whole races of 7 computer karts of mixed sizes 50 / 100 / 200 %, the sizes rotated over the characters: laps per size against 100 %; `--stops` lists where and how each kart fell from over 30 to under 15 units/s)
- `size_items.py <build> <out> [sizes] [track]` (reach of an item box and a Fakebox against player 1 standing on the grid at each size, moved in from 3.0 in steps of 0.1; then pictures with the shield and with the siren on. Use a flat grid (track 3): on Winter's slope the height between kart and box makes the distance read short)
- `size_items2.py <build> <out> [sizes] [track] [--standing-only|--own-only]` (item box, Fakebox, X-Feld, Wurfloch put in front of and beside player 1 at their real heights above the road, moved in from 3.0 by 0.1 until taken or hit (item +44h "armed" 1 -> 0; in the countdown the kart's animation does not change); own-item hits on dropping; then, driving at full gas, own-item hits per kind. Reads the kart's position at each step: an injected brake reverses the kart)
- `size_probe.py <build> <out> [track] [secs]` (the kart centre's height over the road per size, where dropped items lie relative to the kart, and the height of the kart centre against the box when computer karts take item boxes)
- `items_probe.py <build dir> <out dir> [track] [--skip-respawn] [--kinds=Fakebox,X-Feld,Wurfloch] [--skip-life] [--only-life] [--many=N]` (issue #43; championship of 2 karts, 150 cc, track 3, player 1 standing, every part in a new race after the start's animation 20: an item box's respawn time on the race clock; per dropped Fakebox / X-Feld / Wurfloch moved onto the kart the hit state (animation 24 spin, 15 drop, or the hit timer car+268h) and the time to 5 u/s at full throttle; the three lifted 50 units for 60 s, then moved onto the kart (still there?); `--many` N of each lifted at once with the physics world's object count. Items within the computer kart's reach get taken: lift them. It finds dropped items through PU_TAB, so at most about 12 per kind)
- `items_special.py <build dir> <out dir> step [step ...]` (issue #43 point 2; set `E2E_PLANNERS` to the build's "planners at" when it is not 8D2000; championship of 2 karts, 150 cc, track 3, player 1 standing; the settings of *Items* written into GameParameters before each race. Steps: `respawn` (*Neue Box* 1 s and 5 s, timed on the race clock), `draw` (km_spec after a box at 100 / 0 / 50 %), `timers` (car+278h of Schutzschild, Turbodose, Blaulicht stock and special; pictures of the special shield every 2 s), `rocket` (life +84h and factor of kart 1's rocket; player 1's rocket at the start: direction +7Ch, locked car, distances, pictures), `reach` (Fakebox, X-Feld, Wurfloch dropped, then held at 0.5 / 2 / 2.8 / 3.3 times the stock reach from kart 1, and at 0.5 / 2 from its owner), `look` (each kind dropped or thrown by player 1, stock and special: pictures), `ahead` (a Fakebox and an X-Feld dropped, then moved 6 / 10 / 16 units ahead of the kart, env AHEAD_SIDE units to the side (-5: away from kart 1): pictures and the model's scale +2Ch), `glow` / `glow2p` (the HUD tile in 1P and in the split screen, and with it switched off / a computer kart's special), `many` (50 karts, 100 % special, 1 s respawn, 90 s with player 1 driven by the computer driver). A special item is made by writing km_spec of the kart before `stats_test.fire`). Since the follow-up of 2026-12-14 also `owner` (player 1 drops or throws Fakebox, X-Feld, Wurfloch (dropped and thrown), Glibberkugel (rear and front), stock and special, standing and after OWNER_RUN s of full throttle: hit by its own item? the closest distance, a picture; env OWNER_KINDS), `edge` (the hit distance beside kart 1 by halving, EDGE_TRIES, EDGE_KINDS), `grace` (a special item put on its owner 0.5 s and 2 s after the drop), `blink` (the HUD tile with km_spec set and no item held), `mark` (the bubble, removed in 77adb8e: needs an older build; special items put ahead or fired, a special Schutzschild, then at race speed; env MARK bubble / none), `holeedge` (a grown Wurfloch moved beside player 1 after the grace, the fall distance by halving; env HOLE_CASES "size:special,...", EDGE_TRIES; pictures at each try, `_fall_` / `_miss_`), `holedisc` (a special hole centred on its owner in the grace: pictures of the disc), `holeside` (a special hole beside the kart at HOLE_SIDE_K x its size, HOLE_SIDE_SIZE %, HOLE_SIDE_AHEAD units ahead: pictures for `disc_ratio.py`), `holedrop` (a hole dropped behind standing, HOLE_DROP_SIZES: its distance, the disc's radius, whether its owner falls in), `pivot` (element vs model position, offset, scale), `holescale` (the Wurfloch's models), `hudprobe` (the HUD's item fields after a box take)
- `disc_ratio.py <png_crop.py's folder> <picture> [...]` (the Wurfloch's black disc on `holeside` pictures: the widest black run, R/d against the picture's middle column).
- `vtab.py <va hex> [count]`: the dwords at a virtual address of the original exe (vtables).
- `items_page_look.py <out dir>` (the championship page with the button *Items* and its values line, the page *Items* opened by "select", "right" / "left" on the rows and at their ends, *Größe*, *Treffer* and *Dauer* with *Pro Item* on and off, "back"; pictures; `MHK2_LANG` for another language, `MHK2_GAME=game_en` for the English pages)
- `items_pause_look.py <build dir> <out dir> [class|tuning|two|off|locked|champ|doc ...]` (the lines *Gegner*, *Items* and *Reset* on the pause page and under *Erweitert* on the championship page: none to all of them, the longest ones, the steps of the walkthrough, the places of the volumes and buttons, pictures; about 25 s a step, `champ` 60 s, steps can run side by side; `doc` with `MHK2_GAME=game_en` makes `15-pause-info.png`)
- `items_peritem_look.py <out dir>` (#43 point 3: the page *Items* with *Pro Item* off and on, the list of entries, the grid, a change making it *Geändert*, back to the championship page with its line; checks and pictures; `MHK2_GAME=game_en` with the build's `ghost_new.exe` and an English `text-20.csv` for the English pages)
- `items_presets.py <out dir> look | save[:<entry>...] | race:<entry>[:karts=20][:secs=60] ...` (the built-in presets of the list of *Items*: the column *Fallen* with its keys and texts, the choice after a restart, and per preset a race of computer karts: what they drew, how many special, the size of the placed items, how long each hit held against `model.hit_seconds`; `MHK2_GAME=game_en` for English, `E2E_PLANNERS`, default 8D9000)
- `menu_markers.py <build dir> <out dir> [menu] [results] [race]` (the arrows of every item a player can select: each button or arrow item with a `<scale>` needs its two `<marker>` tags inside it; 51 page states in about 2 minutes, the items of each page in `items_<part>.txt`; `E2E_PLANNERS` as the patcher prints it. After every new or changed page, with its state added to `part_menu`).
- `items_gridc_look.py <out dir>` (#43, the grid's follow-up: the slim grid of *Pro Item*, the line under it, the page of strengths of one item and of *Alle Items* with *verschieden*, the edits of the key-press table counted key by key (7, 13, 27), Esc back to the item's button, the mouse (hover, a click on a button, an arrow, *Zurück*) with `ghost_mouse.exe`; needs `ghost_new.exe` and `ghost_mouse.exe` from `prep_class5.py` (`--mouse`); `MHK2_GAME=game_en` with an English `text-20.csv` for the English pages)
- The Lenkrakete's *Tempo* and size (#43, 2026-12-24; all but the page take `E2E_PLANNERS`): `rocket_values.py <build>` (the race's values against the model, at 100 % the game's), `rocket_race.py <build> <fps> <class:tempo:reach[:key=value,...]> ...` (speeds, when it takes a target, hits, flights through a kart; keys in its head; *Tempo* 0 with *Reichweite* 1200 % stands for 180 s), `rocket_escape.py <build>` (*Entkommen*, hit or nothing beside the kart), `rocket_look.py <build> <out> [reach ...]` (pictures, scale, height), `rocket_page_look.py <out>` (its page, *Alle Items*, own slot, restart; `MHK2_GAME=game_en`)
- `items_again.py <old build> <out> <case> ...` (#43: a save of the build before with a built-in preset, *Geändert* or an own slot, read by the new one)
- `items_secs_look.py <out dir> [convert] [pages] [keys] [presets] [all]` (#43, *Dauer* in seconds, *Treffer* in % with its range, no race: an `ITM4` save converted, the page of each item and of *Alle Items* at the game's, widest and smallest values, every key step to both ends against `model.item_step`, the presets, the steps of *Alle Items*; `SECS_CELLS=3:2,5:4` limits `keys`, about 40 s a cell, so run the steps side by side; `MHK2_GAME=game_en` for English)
- `items_secs_save.py <old build dir> <out dir>` (#43: a save written by an older build (`ITM4`: 18b1d61, `ITM5`: 4cacc50), read by `ghost_new.exe`: cells, own cells, marker; it puts the old build's own `text-20.csv` in for the old build, 1.14-pre up to b16c55c)
- **Combinations of settings** (2026-12-21; all take `E2E_PLANNERS`, random settings from `combos_rand.py`):
  - `combos_matrix.py <build> <out> [--secs --race --part i/n --random --seed --fps --clock --case]` (`item_matrix.py` with *Stärke*, the wait after a fall and more tunings as axes; checks that the raced values are the set ones)
  - `fall_hit_test.py <build> <out> <track:fall %:Treffer %[:karts[:mode[:class]]]> ... [--secs --seed --twice 1 --variants 1 --far 1 --old 1]` (an item of each kind put onto a falling kart, early and late: the set-back against "Longer time wins", from the log of hits; Ägypten needs `--far 1`)
  - `hit_fall_test.py <build> <out> <track:fall %:Treffer %[:karts[:mode[:class]]]> ... [--secs --seed --twice 1 --variants 1 --far 1 --border 1 --air 1]` (the other order: a hit kart set down over the water or on the border, early and late in the hit; uses `fall_hit_test.py`), `own_missile.py <build> <class:preset|-:rear 0|1[:variant]> ... [--secs N]` (whom the leader's Lenkrakete locks onto)
  - `combos_fall.py <build> <out> <track:tenths of a s:karts:mode:items> ... [--secs --cls --treffer --xfeld 1]` (karts set down over water: the time of each fall, also hit by or firing items, against the later end; run mode 4, a random challenge, as the only or last one), `combos_early.py <build> <out> <tracks> [--fall --treffer --karts --secs --size]` (races as they are: falls and hits that end early, and why), `combos_brake.py <build> <out> <Treffer,...>` (Fakebox and Wurfloch before, during and without an X-Feld's brake)
  - `combos_side.py <build> <out> [S:T-S:T,...] [--speed V] [--angle side|back|front]` (crashes of two karts of any *Größe* and *Stärke*), `combos_jump.py <build> <out> <races> [--track --karts --size --str --preset --secs]` (jumps of a kart's place: the game's reset seen a frame early, or not)
  - `combos_restart.py <build> <out> [restart] [pause] [long] [quit]` (in the middle of falls and flying items; `long`: memory, handles and clock over `LONG_S` s)
  - `combos_save.py <build> <out> <seeds> [--old <old build>]` (random settings and own slots written, read after a restart, through all pages, raced), `combos_champ.py <seed> <build> <out> <karts> <planners> [--back] [mode:class:tracks ...]` (`karts_champ.py` with them), `combos_challenge.py` (a challenge while they are set), `combos_phantom.py <build> <out> [track] [percent]` (a time trial with falls and its replay)
  - `combos_fuzz.py <build> <rounds> [seed]` (the variants' routines called in the running game with random values, against the model: 1,900 calls in 30 s), `combos_monkey.py <build> <out> <clicks> [seed] [tour]` (random clicks on all settings pages, every stored value checked after each)
  - `combos_grid.py <build> <out> <track:karts:sizes> ...` (the grid from the first frame to 1 s after the start: karts that slide or bump, collision boxes that stand in each other; `PRESET=`, `SEED=`, `OLD=1`)
- `items_grid_mocks.py <background shot> <out dir>` with `mock_render.ps1` beside it (drawn mocks of menu layouts: the old texts blurred away, new texts in the game's colours via System.Drawing, coordinates in 800 x 600 units; the three proposals for the grid of *Pro Item*)
- `items_hit.py <build dir> <out dir> kind:percent[:option...] ...` (#43, *Treffer*; `E2E_PLANNERS` from the build, `HIT_FPS`): a hit by `fake`, `ball`, `missile`, `hole`, `xfield` at that percent (`off`: *Pro Item* off): the time until the reset and until 5 u/s, the animations, the height, the course as csv; options `pics`, `crop`, `cpu`, `2p`, `special`, `air`, `drive`, `again=S=kind`, `finish=S`, `char=N`, `track=N`. `race:percent[:karts=50][:secs=60][:track=N][:only=kind]`: a long race with attack items only, every hit timed against `model.hit_seconds`, karts that stand still. About 10 s per hit; steps can run side by side in up to three games
- `items_var_presets.py <out dir> [list] [locked] [race[:<entry>[:<karts>[:<seconds>]]]]` (the built-in presets of *Items* with variants, 1.14: chosen on the list and with ← →, hidden in the walkthrough, `km_var` in a race, the save)
- `driver_presets.py <out dir> [list] [race[:<entry>...]]` (the built-in presets of *Fahrer*, 1.14: chosen on the list, their values, descriptions and pages; in a race of 20 karts who drives, `km_size` and `km_str` against the preset; the save)
- `variants_page.py <out dir> [look] [items] [symbol] [race] [doc] [parity[seed]] [mouse]` (#43, the page of an item's variants: pictures, `items` every item with one to five variants, `symbol` the nine looks, `race` the textures before and after three races, keys, random settings and steps against `model.var_*` for 55 s, the mouse; `doc`: the pictures of the docs, the walkthrough's page and goal; `MHK2_GAME=game_en` for English, `E2E_PLANNERS`)
- `menu_pics.py <out dir>` (#43: pictures on a page of the menu: the icons' rasters of the same kind as the game's own, a driver's and two tracks' pictures drawn)
- `variants_names.py <out dir> [keys] [slots] [slots0] [save] [before] [old] [typing] [mouse] [look]` (#41, the names of the variants, *Normal* too: the way to the name, the name page, R and Entf, own slots, settings.dat, a save of 1.14-pre212 (`before`: `ghost_old.exe`, `ghost_old.csv` in the game folder), a save without names, the characters it takes, pictures; `E2E_PLANNERS`)
- `variants_shares_save.py <old tools dir> <out dir> [seed ...]` (#43: a save with chances in percent, up to pre184: the same variants and odds, the same bytes afterwards)
- `variants_race.py <build dir> <out dir> [fx] [all] [draw] [draw2] [fake] [xfield] [hole] [flying] [balls] [time] [life] [mix] [hud] [hud2p] [many]` (#43, the variants in races: every computed value against the model, `all`: *Größe*, *Treffer* and *Dauer* of the page *Items*, the drawn shares, per variant the size, the reach, the hit, the time, *Liegezeit*, the HUD's marks for one and two players, 50 karts; up to a minute a step, three side by side; `BALLS_S`, `BALLS_TRACK`, `DRAW_S`, `DRAW_BOX`, `MANY_S`, `MANY_SEED`, `MANY_TRACK`)
- `variants_save.py <old build dir> <old tools dir> <old planners hex> <out dir> [special] [chaos] [traps] [own]` (#43: a save written by a build before the variants, raced by it and by `ghost_new.exe`: the same strengths and chances, the walkthrough's marker)
- `items_number.py <build dir> <out dir> [each] [once] [box] [hits] [again] [two] [hud] [closed] [ai] [lines] [balls] [holes] [--res WxH]` (#43, *Anzahl*: every item five times out of a real item box, a key held down, a new box, a hit while some are left, a new race, two players, the number at the icon, `lines`: the lap, position and speed beside the icon in every mode, the computer karts' gaps, 50 karts with 5 Glibberkugeln or Wurflöcher each: `MANY_S`; up to a minute a step, three side by side)
- `items_fall.py <build dir> <out dir> [water] [own] [border] [borderwait] [key] [keywait] [hits] [hitsfall] [hitsown]` (#43: a fall, the border and the reset key leave the held item and the uses left, each of the five hits takes them, on the road and in a fall; player and computer karts; up to three minutes a step, three side by side; `FALL_SECS`, `TIMES`, `WHO`, `KINDS`)
- `ai_item_use.py <build dir> <out dir> [tracks=0,3,5,6] [karts=7] [secs=150] [cls=2] [smart=0] [num=1]` (how the computer karts use their items: got, used up, replaced by the next box, how long held, per item; `num`: that *Anzahl* for every variant)
- `item_log.py` (module, 2026-12-20): `build()` makes `prep_class5.py`'s test build plus a recorder in
  the slack of `.mod200`: one record per item a kart fires and per hit, with the clock, both places,
  the factor, the owner and the birth, in a ring behind `.mod200d`. `Log(g).take()` gives the new ones, so
  a test misses no hit between two of its reads. `build(..., draws=True)` also records each item from a
  box ("draw", with the item held before) and each use ("use").
- `item_base.py` (module, 2026-12-20): `Sim(<build dir>, fps)` with `race(settings(...))` for any item
  settings, kart sizes, kart count, track and tuning, `fire`, `place`, `ghosts` (karts no item
  hits), `boxes`, and the Wurfloch's drawn triangles (`hole_tris`, `covered`). `E2E_PLANNERS` from the build.
- `item_geo.py <build dir> <out dir> <track> [Groesse] [places]`: does the Wurfloch draw what it
  hits? At the item boxes of a track, against every triangle of the ground (about 25 s; the filters
  are switched off in the test process for the comparison).
- `item_matrix.py <build dir> <out dir> [--secs N] [--fps 60|200] [--seed N] [--part k/n] [--random] [--clock S] [--fault X] [--case JSON]`
  (#43, 2026-12-20; **after every change to the items**): races with combinations of every item setting, kart size,
  kart count, track, tuning, one and two players. First a list of about 77 cases that holds every
  pair of values, then random ones; about 47 s per case, up to three processes. Karts fire items all the time; the checks
  (own hit at the throw, hits far outside the look, the Wurfloch's drawing, stuck or standing karts, NaN, jumps,
  times, Liegezeit, body slots, crash) are in its docstring. `--fault` makes a fault happen, to see its check work;
  `--clock 150` starts late in a race; a file `STOP` in the out dir ends it; `--report <out dir>` sums up.
- `item_touch.py <build dir> <Groesse> <0|1 special> <kart size> [fps]`: how far a Fakebox and an X-Feld still come
  between the first touch of the drawn outlines and the hit, from five sides (late +, early -).
- `turbo_flip.py` (*Formel 1* and a Turbodose per *Schub*, from a standstill or `START` units/s: flips, nose, speeds; `ITEM=2` the Blaulicht, `SPEC=1` special)
- `wheelie.py <out.jsonl> <run> ...` (front wheels in the air at a standing start, per class or tuning values)
- `item_speed.py <build dir> [fps cap]` (#42, how fast the items fly per class), `rocket_trace.py <build dir> <class>` (the path of one Lenkrakete, frame by frame)
- `hole_throw.py <build dir> [classes]` (how far a Wurfloch thrown forward flies), `hole_selfhit.py <build dir>` (whether it hits its own kart)
- `hole_box_test.py <build dir> <out dir> [km base hex] [parts: hole boxes]` (the Wurfloch's speed, and how the improved karts steer to item boxes)
- `ball_look.py` (the drawn Glibberkugel per *Größe*: pictures and its height above the body)
- `ball_touch.py <build dir> [Größe ...]` (a kart drives into a lying Glibberkugel: its sphere's radius, hit or the nearest, how far the kart pushed it)
- `xfield_back.py` (a kart set back while an X-Feld still brakes it: how many set-backs, how long in animation 20; `SHOT=<folder>` for a picture)
- `hole_sound.py` (the Wurfloch's hit sound with *Treffer* below 100 %: what part of the sample is skipped and when it starts, read from the patch's fields)
- `item_backon.py <build dir> [Groesse] [special] [kart size] [fps]`: a kart is set back onto each item: does the item stay,
  spare the kart until it is away, and hit it after that?
- `item_reach.py <build dir> <Groesse> <kart size>`: the distance from which a Fakebox, an X-Feld and a
  Wurfloch hit a kart, normal and special (about 60 s).
- `item_holehit.py <build dir> <Groesse> <0|1 special>`: which karts a Wurfloch swallows, by distance and
  height (8 places, about 20 s).
- `items_life.py <build dir> <out> <steps...>` (#43 point 4, *Liegezeit*): builds `il_test.exe`
  (60 FPS) in the game folder and runs championship races on track 3 (2 karts) or track 0
  (50 karts). Steps: `life` (5 s and 10 s per kind: when +44h drops, when the element leaves the
  vector, the PU_TAB entry), `never` (*Nie*: each kind still armed at 20 s and still hits, one
  race per kind), `pause` (a 10 s pause does not age an item), `close` (a thrown Wurfloch closing,
  pictures at ages 3.0 / 5.03 / 5.12 / 5.2 / 6.0), `many` (50 karts, only Wurfloch / Fakebox /
  X-Feld, *Neue Box* 1 s, a whole race: elements by kind, physics count, frames/s), `flood`
  (FLOOD_ROUNDS rounds, every kart drops an item, lifted), `ballrace` (50 karts, only the
  Glibberkugel, a whole race), `balls` (every kart fires a Glibberkugel VOLLEYS times,
  VOLLEY_GAP s apart). E2E_PLANNERS, MANY_S as in the other race tools. MANY_TRACK (0) the track of
  many / flood-free steps (balls, ballrace, many).
- `body_slots.py <build dir> <out> tracks <t,t,..> <karts,karts,..>` / `... items` / `... onefree` /
  `... endlook` / `... where` (ball_room, #16 / #43): the physics world's body table
  ([[car+44h]+24h]: +44h slots, +58h slot bits, +50h the body per slot) in races.
  `tracks`: used slots at race clock 1 s and their range over HOLD_S s (default 30), player 1 driven,
  per track and kart count. `items`: 8 karts on track 3, player 1 fires each item (the special
  Lenkrakete and Glibberkugel too, by km_spec): used slots before, 0.3 s and 2 s after.
  `onefree`: 50 karts on TRACK (3), the table filled to FREE free slots (1; take 9 with the
  reserve), then BURST karts (10) fire in the same frame, ROUNDS (5) times: fired, new and gone
  bodies, the table's consistency. `endlook`: 50 karts on track 3, player 1 standing; a ball held
  still in front of the kart (its body's velocity zeroed for 1.5 s) ends at its life, a second one
  is ended by the reserve while the other karts fill the table; pictures around each end
  (`end_life_*`, `end_reserve_*`). `where`: 2 karts, where a ball fired forward / backward goes.
  E2E_PLANNERS as in the other race tools.
- `items_life_look.py <out>` (#43 point 4): no race. Writes a point-3 save (ITM3, 77 in the six
- `erw_page.py <out dir> [plain] [draws] [tuning] [steps] [desc] [desc2] [fuzz] [look]` (the tabs of *Erweitert*: the button and its lines on the championship page, the keys, the rows of the presets and the ways back, the tabs' texts, *Zufall*, *Standardwerte*, the questions; `MHK2_GAME=game_en` for English)
- `tour_test.py <out dir> [steps] [later] [tuning] [race] [tips] [saves] [line] [old] [random] [middle] [variants]` (the walkthrough: a new player's way through all steps, the three steps of the tuning class, locked settings in a race, old saves, *Alles freigeschaltet*, the line under *Erweitert*, the saves with the first order of the steps, *Alles Zufall* with the tuning class locked; `MHK2_GAME=game_en` for English; every other tool gets a save with the walkthrough complete from `ghosttest.restore()`)
- `sheet.py <out.png> <columns> <picture.png> ...` (several screenshots on one sheet)
- `preset_names.py <out dir> [tune] [figl] [itml]` (no two own presets of one kind with the same name: the name page of *Umbenennen* and *Kopie speichern* against `model.own_name_taken`, the message, Esc, an old save with equal names; needs `ghost_new.exe`; every language with `MHK2_LANG`; about 110 s for a kind)
- `own_slots.py <out dir> [figl] [itml] [mouse_figl] [mouse_itml] [look] [doc] [mig_figl:<old build dir>] [mig_itml:<old build dir>] [race]` (the eight own slots of *Fahrer* and *Items*: save, name, overwrite, delete, reset, all taken, every key against `list_nav`, a restart; the mouse; pictures with 15 wide letters; a save of the build before (316ecc8 or older) with *Eigene* chosen and not; a championship with an own slot of each; `doc`: the pictures 17 and 25 to 29 of the docs; about 130 s for a list, so run the parts side by side)
- `zufall_test.py <out dir> [tuning] [figl] [itml]` (#43 point 5: *Zufall* on the tuning page and in the lists of *Fahrer* and *Items*, each part in a game of its own: the button / entry, its description, ZUFALL_DRAWS (6) presses and on until a preset that a race can show, after each: another built-in preset, the cursor on it, green, its values in the rows; then a race: the gravity (tuning), the size of every kart (*Fahrer*), every strength of ITEM_FX against `model.item_fx` (*Items*); pictures; `MHK2_GAME=game_en` with the build's `ghost_new.exe` and an English `text-20.csv`; `E2E_PLANNERS`, default 8D4000)
  *Liegezeit* dwords) and checks the conversion to ITM6; pictures of *Items*, the list and the
  pages with *Liegezeit*; steps the X-Feld's Nie → 5 → 10 → 5 → Nie → Nie (clamp) → 5 → 10.
  `MHK2_GAME=game_en` (with the build's `ghost_new.exe`) for English.
- `items_peritem.py <build dir> <out dir> step ...` (#43 point 3 in races, `E2E_PLANNERS` from the build: `fx` every value of ITEM_FX against `model.item_fx`, also *Pro Item* off and a time trial; `draw` counts per item over 60 box takes with own shares and *Spezial* per item; `dur`, `push`, `hit` (car+268h, time to 5 u/s), `reach` (Fakebox *Größe*, special on top, the rocket's life, the ball's speed), `extreme` (250 cc and *Maximale Energie* with *Schub* 400 %))
- `items_custom.py <build dir> <out dir> <planners hex> [--respawn N] [--special N] [--tracks 0,1,2,3] [--peritem [col:item:value]]` (karts_champ.py's championship at 150 cc with *Gegner* stock and only *Items* changed, default *Neue Box* 1 s: player 1's highscore entry must be in the custom list, "eigene Einstellungen"; `--respawn 30 --peritem`: *Pro Item* on at *Standard*, in the usual list; `--peritem 5:4:125`: the Wurfloch's *Treffer* 125 %, in the custom one)
- `png_crop.py <out.png> <x0,y0,x1,y1> <k> <picture> ...` (crops and enlarges a box of several pictures into one strip, without PIL; for the HUD's item icon: `0,0,100,100 3`)
- `rwmesh.py` (triangles of RenderWare .dff / .bsp files: chunk tree, triangles near a point; collision meshes and level.bsp of a track)
- `scratch_rate.py` (how often karts enter the game's scratch / crash animations per minute, middle of the road or edge, while steering; the animation only changes near the camera, so for `ai_race.py` count karts near kart 0)
- `loss_kinds.py` (sudden speed losses of the player in `race_recorder.py` recordings, or of the computer karts in `ai_race.py` recordings, sorted by the game's own reaction (crash, scratch, drop, ...) and by airborne, road edge or middle of the road, per ground; issue #32)
- `loss_context.py` (any track: per loss the hard-hit frame, the nearest wall of the three loaded collision meshes and of level.bsp, steps in the ground, height above the ground, the nearest kart)
- `loss_spots.py` (hits that repeat at one place)
- `loss_boxes.py` (hits inside the track's RotatedBoxArea boxes)
- `loss_walls.py` (low ground edges or tall walls)
- `track_objects.py` (placed objects of objects.txt near a point)
- `loss_crash_look.py` (the player's velocity change per loss)
- `hit_frames.py` (the frames around one hit: step length, velocity, contacts, up axis)
- `loss_vertex.py` (hits near corners of the road mesh)
- `bsp_hidden_faces.py` (a level.bsp copy without hidden side faces whose front side the road covers)
- `flush_faces_at.py` (what lies in front of the flush faces at the hits; all issue #32)
- `bsp_edge_flags.py` (the game's edge flags of a level.bsp rebuilt, and the edges it leaves active inside flat road)
- `loss_sectors.py` (hits where a kart reaches another world sector's triangles)
- `box_clear.py` (the lowest corner of the chassis box above the road, before hits and in all frames)
- `hit_tris.py` (per hard hit what the chassis box and the wheels touch in level.bsp and the collision meshes, after setting aside power-up freezes, computer karts braking, landings, placed objects and other karts; issue #32)
- `seam_kicks.py` (per recording of race_recorder.py the kicks out of steady driving, with video time, and whether a corner of the chassis box was just before a seam between two road triangles; issue #32)
- `seam_compare.py <NN> <csv ...>` (kicks of the computer karts in `ai_race.py` / `seam_tt.py` recordings, one line per file, to compare two builds: kicks per steady step, at seams, laps, resets, depth in the road; corrects the turn and wheels being read one step ahead of the place; issue #32)
- `seam_cause.py <NN> <exe> <csv ...>` (the same kicks by cause, with the contact code of the build that ran: a false push at a seam or a real road face; `--list`: each false one with its triangle and edges; `FOLD_OFF=1`: Sumpf's fold off, as `road_flags` does; issue #32)
- `climb_test.py <build dir> <line.json> <out.json>` (the same stretch again and again at full throttle along a recorded line, to compare builds, frame rates, drivers and single hooks (`--patch`): speeds, swing of the wheel loads, median and spread; made for Burg's climb; the line comes from a recording and stays out of git)
- `seam_tt.py <exe> <out.csv>` (a time trial with the computer at the wheel of player 1, every step recorded; needs E2E_PLANNERS; issue #32)
- `seam_drop.py <build dir> <recording.csv> <t>` (player 1's kart put again and again at a recorded moment in the real game, with the recorded place, turn and speed; counts the kicks; issue #32)
- `edge_flags_live.py <build dir> <track index>` (the contact flags of every road triangle read from the running game, against `bsp_edge_flags.py`; issue #32)
- `contact_host.py <NN> <new exe>` (the contact code of two exes on random boxes at a track's triangles, without the game: which contacts differ; class `Host` for single boxes; with `contact_host.c`, built on the first use)
- `seam_normal.asm` (the patch's fix of the push at road seams; `asm2py.py tools\seam_normal.asm SEAM_NORMAL ..\..\tools\mhk2patch\seam_normal.py`)
- `cut_steps.py` (the step length right after each hard hit)
- `reset_walls.py` (which respawns of the player touched the track's reset mesh `collision_border.dff`, V1.1 by default, and whether there is floor on either side of the wall; issue #32)
- `hide_faces.asm` (the patch's pass that removes the covered side faces of level.bsp before a race; `asm2py.py tools\hide_faces.asm HIDE_FACES ..\..\tools\mhk2patch\hide_faces.py`)
- `phys_check.py plan <short|places|long> <plan.json> --new <build dir> --old <build dir> --orig <build dir>`, then `run <plan.json> <out dir> [--lanes game20,game21] [--until HH:MM]`, `report <out dir>`, `drives <out dir>`, `clusters <out dir>` (does a build drive like the reference? Whole races compared place by place, and *placed drives*: the same start and the same steering in both builds, each also 1 cm beside, as the yardstick. `drives` prints `SUDDEN LOSS` where the new build loses speed in jerks and the reference does not; a flagged place is a lead, repeat it alone. `short`: about 10 minutes on three lanes, with the fixed start states in `fixtures/phys/`: `t2`, `t7` where builds 1.11 to 1.14-pre464 lost speed in jerks, and `t3`, Insel's landing at (39, -246), harder in builds 32e61b9 to 1.14-pre489 (#32). One drive there loses 0 to 96 km/h in every build, so `drives` compares the mean of 80 drives per build and prints `SUDDEN LOSS` from 10 km/h and z 2.5 on (unit test `tests/test_phys_check.py`); `long`: hours, a run can be stopped with a file `stop` in the out dir and continued. References: a build of tag `v1.8`, and the original exe for 60 FPS up to 150 cc)
- `phys_race.py <plan.json> <out dir> [--until HH:MM]` (one lane of it, game folder from `MHK2_GAME`), `phys_eval.py` (its evaluation: events, speeds, mishaps, clusters; unit test `tests/test_phys_eval.py`)
- `physcompare.py` (scripted drives of several test builds side by side: launch, turn, rest height, slip)
- `substep_exe.py` (a test exe with more physics steps per frame)
- `bsp_posts.py` (a level.bsp copy whose narrow tall parts of one material end at their lowest point; Insel's bamboo posts, issue #32)
- `surf_loss.py` (sudden speed losses in `ai_race.py` recordings by the ground under the wheels, and the rate per ground; issue #32)
- `gravity_probe.py` (changes the physics world's gravity during a race and prints the kart's height)
- `race_recorder.py` (since 2026-12-05 public in `tools\race_recorder.py`, in the release zip with its window `tools\race_recorder.pyw` and `tools\procaudio.py`, which the zip and `deploy_build.py` put into `recordings\` of the game folder, where they record into their own folder: `video\`, `data\`, `recorder.json`; the sandbox's `race_recorder.py` only calls it with the out dir `runs\user`, and `--merge` is off there, so the separate video, sound and .json files stay for `video_scenes.py` and `cut_video.py`. It records the user's own races read-only, next to the running game: every kart, every frame, AI controller outputs, since 2026-11-27 also the ground under each wheel, wheel contacts and loads, the up and forward axes, and the track's surface table in the race's .json; since 2026-12-02 the race phase, laps and active power-up of every kart and, for player 1, the stats' counters of the race with the race clock of the last crash, power-up and hit; into `runs\user`; `--video` also films the game window with ffmpeg into `runs\user\video`, races synced to the millisecond; `--audio` records only the game's sound into a separate .m4a there, via `procaudio.py`; `merge_av.py` puts it under the video without re-encoding, `--fix` makes an .m4a of a killed recorder seekable)
- `ai_offtrack.py` (where computer karts were reset onto the track)
- `race_compare.py` (the player against the computer karts along the lap)
- `flip_report.py <race.csv> [...] [--player]` (wheelies and flips of the computer karts per speed band), `flip_causes.py` (the state before each flip)
- `thr_batch.py <out dir> <name>:<ai_race args> [...]` (races for the computer karts' throttle sense, `ai_thr`, resumable), `thr_summary.py <batch dir>` (its variants side by side), `thr_params.py` (module: reads and writes the values in a running game)
- `karts_check.py <build dir> <out dir> <karts>` (#16, one race with many karts: load time, the physics world's table, the engine sound), `karts_probe.py` (watches a race while it loads), `karts_mem.py`, `karts_world.py` (read the cars' physics objects and the physics world), `karts_summary.py <recording.csv>` (one line per kart)
- `runout_check.py <race csv> <ai_race.py output>` (how far each kart drives on after the finish)
- `ai_batch_summary.py` (resets, speed and standing time per setting of a batch)
- `item_rate.py` (how often the computer karts fire power-ups, and how long they stand frozen after hits)
- `geo_build.py` (geometric driver: `geo_driver.asm` -> `asm2py.py` -> patcher -> dumpbin check -> geo60.exe / geo200.exe)
- Routes of the computer karts (shortcuts, #47, off unless *Abkürzungen* of *Gegner* is on): `route_find.py <track>` (looks for shortcuts in the track files alone), `route_learn.py <track> <out dir>` (test karts try the ways, drop the bad ones, block the places where they get stuck and improve speed and line; `--start` begins with an .inc file), `route_build.py` (spec .json -> `geo_routes.inc`, the format), `route_shift.py <way> <point>=<units> ... [--write]` (moves points of a way sideways), `route_report.py <run.csv>` (tries, time won, resets of runs made with `ai_race.py --routes`), `route_shares.py <race.csv> ...` (the chance meant, the share that turned in and got through, what kept the others from it; also for recordings of `race_recorder.py`), `route_where.py <run.csv> --routes <inc> --n <route>` (where along a way the karts lose it), `route_map.py` (an SVG map). `ai_race.py --routes 255` switches the routes on (255 = the route's own chance, 0..254 in 256ths; 8 values = per kart number; `menu` / `menu0`: by the row of the menu, Auch Gegner / Nur Du), `--routes-file` takes another .inc. `prep_nocontact.py <geo200.exe> <out>` makes a test build where karts do not touch or dodge each other and no item box exists, `route_noise.py` compares how much the times scatter. `route_champ.py <build dir> <out dir> <karts> <planners hex>` (`karts_champ.py` with the shortcuts on: whole championships of one or two players, and who took which way).
- `geo_params.py`
- `geo_batch.py` (races value sets of the driver against each other and stock)
- `geo_summary.py`
- `geo_resets.py`
- `track_line.py` (a track's centre line, width and curvature from its road edge splines)
- `speed_profile.py` (speed profile from curves and physics, fitted against the resets of driver batches)
- `speed_signs.py` (crash spots of driver batches and the entry speed that separates clean passes from resets)
- `rec_with_game_test.py` (the patched game starts its race recorder: with `recordings\autostart.txt` a `race_recorder.pyw --with-game` starts at the first main menu, attaches, saves and ends with the game; without the file nothing starts; runs in a sandbox game folder, default `game3`)
- `rec_pause_test.py`, `av_source.py` (the race recorder leaves out the time the player is tabbed out: a window that shows its time as a bar code, plays an inaudible tone each second and stands still like the game; compares every frame and tone of the recording with the time it should have; no game, about 40 s)
- `rec_tab_test.py` (the recorder next to a real race in a build that keeps the game's reaction to a lost focus: pause page, WM_KILLFOCUS posted for 8 s and 0.15 s, minimized, the Windows key (WM_ACTIVATE), out at the end; writes the picture's race clock at mapped race times into `runs\rec_tab\clocks.png`; `[--mode M] [--track N]`, about 70 s)
- `rec_restore_test.py` (does the picture come back after a pause: the test game's window minimized, shrunk to 160x26 and restored in seven orders with the focus messages, and the game suspended for 4 s so the capture gets stuck; prints the video's frozen stretches and the frames after each resume; `[--cases A,..,S]`, about 2 min)
- `user_laps.py` (the player's laps in `race_recorder.py` recordings: lap times, resets, hits, where the kart left the road)
- `datpack.py` (writes a .dat archive; as `data\mhk2-02.dat` in a sandbox game it replaces entries of the game's archives)
- `startpos_test.py` (time trial from a moved start: position, path progress, wraps and laps per frame; see [mhk2-challenges](../.claude/notes/mhk2-challenges.md))
- `challenge_test.py` (a challenge in a test build: writes the patch's challenge block, drives, records progress and "done", pictures of the HUD and the minimap; `--weiter` presses "Weiter" on the result overlay and prints the next page)
- `hotkeys_test.py <out dir> [rows] [presets] [figuren] [items] [vars[item]] [whole] [lists] [off] [hint] [same[kind]] [hintv] [look]` (the keys R and Entf in every row and
  cell: only that value changes, in its range, Entf restores it; whole tabs with the question; where they do nothing; `look`: every
  page with the hint, also picture 30 of the docs; about a minute per part)
  New parts (1.14, the hint): `hint` compares on every item of the tabs and lists, in every step of the walkthrough, what the hint says with what
  the keys do (8 minutes); `same` (`sametune`, `samefigl`, `sameitml`) the edit pages with a base that is built-in, own, gone: Entf on every value,
  Entf on a button and *Zurücksetzen* bring the same values; `hintv` the variants and the strengths. The test exe must come from
  `prep_class5.py` (cap 60), not from `prep_ghost.py`: without its stub the pages of the patch never read a key press of `press`, while `tap`
  (R, Entf) still works, so only some checks fail.
- `mouse_pages.py <out dir> mouse|rest|rest_more|keys|ways|own|buttons [page hex ...]` (`buttons`: the edit pages' buttons, three with a built-in preset and five with an own one, the keys among them, pictures; every menu page of the patch: with the simulated mouse, are all names there right after a page change, clicks through the tabs, lists and tables; Q and E on the tabs, a selected button stays; does every arrow key lead that way; `rest`, `rest_more`: a key wins over a mouse that rests on an item, a click right after it still hits, the name page and the pause page; 1.14)
- `button_lines.py <out dir>` (prints the lines of buttons of every menu page with x and item, for the rule of left / right from a button alone in its line; 1.14)
- `grid_test.py` (the tables of *Fahrer*, *Items* and the variants: the cursor against `model.grid_target`, open and closed cells, Bild auf / ab, Pos1, Ende, held keys, the mouse; parts run side by side; 1.14)
- `nav_test.py` (left / right on buttons of the challenge page (since 1.14 its tab row), the settings and the tuning page's buttons, and the wrapping list of achievements; 1.12)
- `load_input_probe.py` (when the frame loop, the menu and the keyboard object start, from the game's start; 1.13)
- `startclose_time.py` (time from the process start to the main menu and from WM_CLOSE to the end, several builds in turns; found the 3 s of sound buffer copies in 1.14)
- `load_input_test.py` (a key or mouse button held from the loading must not open *Rennmodus*, a later press must; 1.13)
- `click_test.py` (the click of a button: the patch's buttons click once, the game's keep their own, arrow items only toggle; counts finds of the menu sounds, 1.12)
- `ball_flight.py` (how far the player's Glibberkugel flies in a time trial, at any frame cap; 1.12)
- `doc_shots.py` (the pictures 18, 20, 21, 22, 36, 37 and 38 of `screenshots/`: made-up stats, saved challenges with medals, a random draw with the preset *Rakete* and the driver Pumpkin; 22 with `MHK2_SWITCHES=unlocktuning ... --ach-sel lv48 --only-ach` (`ach-lv48.png`), so *500 km/h* shows instead of *?*; `--only-ach KEY` checks the achievements page with a long explanation, `--only-ch` takes only 18, 36, 37 and 38). Picture 07 is the highscore page of `e2e_race.py output <out> 0:3:4 --name Marki13` (200 cc, Fabrik: the fixture's list there still has the game's 6-minute entries, so the run is *NEU*).
- `menu_shots.py` (the menu pictures 01 to 04, 06, 08, 09, 10, 13, 14, both 17 and 23 of `screenshots/`; 02 to 05 are used by no doc, each in its own game with its own switches; `<build dir> <out dir> [name ...]`). **The pictures of `screenshots/` are English** (user 2026-12-06): `MHK2_GAME=game_en`, which makes the tools set English too, (the English game data of `mhk2-originals/data-en`) for every tool: `doc_shots.py` (18, 20, 21; 22 as above), `menu_shots.py`, `e2e_race.py` (07), `result_look.py <build> <out> ch:d` (24: `ch_d.png`, silver with made-up numbers of a normal race), and with the build's test exe put into `game_en` for the run: `pause_look.py --mode 1 --tune 155,200,100,100,100,100,100,100,-100 --improved 6` (15; since 2026-12-06 the opponents part is a line of its own, TXT_PAUSE_OPP), `hud_look.py --mode 1 --track 1 --seconds 2.5` (16; on track 0 the player starts behind a pillar since the grid of all karts), `doc_shots.py <build> <out> --only-race` (19: the race of a Pumpkin draw, a picture of the countdown `race-cd*.png`), `karts_champ.py <build> <out> 7 <E2E_PLANNERS hex> 1:3:0,1,2,3` (05: the final standings, page 12h; since the karts work `e2e_race.py` also needs that address, `E2E_PLANNERS=<hex>`, or player 1 stands still at the start).
- `stats_test.py` (stats and achievements, 1.12: the pages and the scroll list, a time trial, a won race, the trophy page, the popup, power-up hits: a hit on the grid, the Fakebox flag, a rocket escaped and one that hits; 1.13: the two resets, two-player races; `stats_test.py <build> <out> [part ...]` with the parts pages, resets, players, list, boxes, hits: calls with different parts can run at the same time, three at most)
- `cheer_test.py <build> <out>` (the shout of an achievement, 1.14, #41 point 5: one shout of the right character per popup for all 7 characters, two at once, the skip while the kart shouts itself, the quiet trophy page)
- `hidden_rows.py <build dir> <out dir> [opp] [items] [cell] [tour] [lists] [win] [tabs] [fuzz]` (settings that a tab hides have no effect: races with each hidden row set (what the karts get, 18 races of 20 karts for the way they drive), the items and variants drawn, a race per step of the walkthrough, the highscore list of a result, the walkthrough's win, *Zufall* / *Standardwerte*, random settings against the model; it calls `ch_custom`, `opp_tempo_car` and `opp_smart` in the game, their addresses from the build's `labels.json`, which it writes; `SEED`, `ROUNDS`, `RACES`; 18 min in all, parts side by side)
- `gegner_ach_test.py <build> <out> [rival pros david hundred reset look]` (the achievements of *Gegner*, 1.14, #41 point 6: *Kopf an Kopf*, *Profis*, *David gegen Goliath*, *Hundert gegen 49*, each earned and not earned when one part is missing; the reset of the old *Tempo 200 %*; the pages in German / English)
- `ach_lists_test.py <build> <out> [levels month first short drivers mix daily two older:<build before> look]` (the achievements from saved times and Mix presets, 1.14, #45: *Goldsammler*, *Goldener Monat*, *Alle am Steuer*, *Gut gemixt*, each earned and not earned when one is missing; a save from before, a restart, the reset, a round of two players, the numbers on the page; the parts can run side by side as processes of their own)
- `trophy_look.py <build> <out> [n:msg[:name] ...]` (the championship trophy page with n achievement labels and the unlock message: two = Meisterschaft 2 in 250 cc, one = a one-line text 584 written into the test folder's language file, none; prints the items' y, one picture per case, taken 4 s after the page opens (TL_WAIT) when the cup is at rest)
- `h49_champ.py <build> <out> <E2E_PLANNERS hex> [--lose N] [--cap U]` (*Hundert gegen 49* in a real 250 cc championship of 50 karts: karts_champ.py's checks plus the achievement bit and where the highscore entry went; test-only help: the computer karts' speed limit car+33Ch held at U (15); `--lose N` holds player 1 at 5 units/s for the first 45 s of race N; about 25 min a run)
- `phantom_timing.py` (is the phantom in step with its run: a computer-driven time trial is recorded, its phantom replayed on any build, lag along the lap and at the finish; samples mode for files without a record run; 1.14, point 7)
- `hs_version_test.py` (1.13: the version in each highscore, stored in the character's dword; `all` with a build of `--hs-version-all` shows it in every list, `none` with a normal build shows none)
- `hs_presets_test.py` (1.13, issue #7: the highscore lists of the presets, the browser's class row with the tuning class locked and open, the hidden tuning achievements, the highscore music after *Rennen wiederholen*, the trophy page's labels above an unlock message; `look` takes only the pictures, `MHK2_LANG=en`)
- `twop_probe.py` (a duel and a championship of two: the stats and achievements that change, pictures of the popup and the result, 1.13)
- `music_change_test.py` (race starts while the music is refilled: the crash of the original game at 0x489218, 1.14; the refill is slowed down in memory, so a build without the fix crashes at the first start)
- `crash_reset_test.py` (a set-back by the game's "reset car" counts as a crash, 1.12)
- `debug_hud_test.py` (the debug display of `--debug-hud`: pictures with the switch off and on, and the race clock of a counted crash, 1.13)
- `race_start_probe.py` (phase, animation and the crash count of player 1 from the load of a race on; a race started by the harness, like a restart, begins with the animation 20, which counted a crash before the 1.13 fix)
- `challenge_saved.py` (saved challenges, 1.12: saving, the list page and its groups of 8 with numbers, loading, deleting, seed entry: digits only through the call slot, the long form with the draw version, no seed; the draw version in each entry; since 1.14 with the tab row, *Zurück* to page 4)
- `challenge_pics.py` (the pictures of the track and the driver on the challenge tabs, 1.14; `<build dir> <out dir>`, German or English build, parts of under a minute each: `look` (pictures with the widest and shortest texts), `ways` (the right raster for every track and driver after every way to a challenge, no texture loaded), `race` (before and after a race from each tab), `empty`)
- `challenge_times.py` (the times top right of a challenge race, 1.14: total time, the next medal (none with gold) and best time, no lap time; `<build dir> <out dir> [--res WxH]`, German or English build, about 3 minutes, parts: `first` (countdown, race, finish, repeat, a slower run, *Neustart*), `nomedal` (no medal row without medal times), `medals` (each best time around the medals, a run that wins bronze, the text of the pause page), `saved` (daily, saved), `line` (a stretch across the start line), `normal` (a time trial, computer karts and a duel after a challenge: three lines). Reads the lines from the pictures. `--res` sets the test window's size: 512x384 and 680x510 work, 1024x768 does not start)
- `challenge_layout.py` (the common layout of the five challenge pages, 1.14; `<build dir> <out dir> [--res WxH] [pages] [wide] [lists] [pause]`, German or English build, about a minute each: `pages` opens every
  page, compares the heights of the driver, seed, preset, values, medals and best time with the constants and takes its picture, the sheet `0_alle_seiten.png`; `wide` the presets with the longest values on *Zufall*, *Gespeicherte* and *Level*; `lists` *Gespeicherte* with 0, 1, 8, 9 and 128 entries, locked levels, the last groups; `pause` the names on the pause page (a level, saved, both, none). Look at the pictures for overlaps)
- `challenge_driver.py` (Enter on the row *Fahrer* leads on, on every challenge page, 1.14; `<build dir> <out dir> [level] [random] [saved] [two] [winter]`, German or English build, about a minute each: all but `winter` Enter, Space, the mouse resting on the row and its arrows, clicks; `winter` the track's name without the game's space behind it, with pictures)
- `enter_test.py` (Enter on every row with arrows leads on, 1.14, menu rule 29; `<build dir> <out dir> [menu] [tabs] [challenges] [two] [--table]`: one real press on each arrow item of each page, and from each tab to *Weiter* with Enter alone; `--table` only writes what happens, for an older build)
- `challenge_tabs.py` (the tab row of the challenge pages, 1.14: *Level* preselected, left / right round the row, *Zufall* draws on every choice, up / down between the tab row and the buttons on both pages, hover and click with the simulated mouse (`prep_class5.py --mouse`), a race from each tab; `<build dir> <out dir>`, German or English build; about a minute each: `stay` (Q and E from every button of every tab), `pages` (the seed page from every tab, clicks), `empty` (an empty list, one entry), `enter` and `enter0` (Enter and Space on the active tab as down, a click there; `enter0`: an empty list))
- `tabs_look.py` (every row of tabs, 1.14: *Rennmodus*, *Erweitert*, the challenges; `<build dir> <out dir> [mode] [settings] [challenges] [gaps]`, German or English build (`_en` in its name): pictures of each tab open, selected and not; `gaps` checks the same gap between all tabs of a row)
- `challenge_presets.py` (the preset and the driver of a random challenge, 1.14; `<build dir> <out dir> [look] [keys] [race] [medals] [pairs] [nomedal] [old] [gone] [days] [mix] [most]`, German or English build, about a minute each: `look` pictures of the page with every preset, the daily with a set and with a preset, the list; `keys` the rows with keys, R, Entf and mouse, the choice kept; `race` one seed with two presets: the kart's values, two best times, entries and phantoms, the phantom's driver, also after *Rennen wiederholen*; `medals` every preset against Python, the list's colours; `pairs` the medals of the pairs measured last on the page; `nomedal` a pair without a lap time (set to 0 in the running game); `old` the files of the build before; `gone` a preset that no challenge has (an own one, a damaged number) as the kept choice and in the list; `days` 60 days drawn by the game as entries of the list, against Python; `mix` the Mix at the end of the row: when it is drawn anew, R, saved, raced, pause page; `most` Maximale Energie: no medals on any page)
- `challenge_two.py` (the tabs of *Rennmodus* and the challenge of two players, 1.14; `<build dir> <out dir> [--res WxH] [mode] [look] [keys] [round] [clock] [finish] [done] [rule] [ends] [give] [killed1] [killed2] [save] [reset] [others] [mouse] [levels] [traprow] [settings] [old] [intro] [hud]`,
  German or English build: `mode` the tabs with keys, Q / E and mouse, the items of both and the ways back; `finish` applause or boo (the sound the game starts), *Rennen wiederholen* behind the finish line, the end of the round; `done` *Fertig* there; `give` giving up in each turn; `killed1`, `killed2` the game killed or closed in a turn and started again; `rule` that rule called in the game; a round of two players with its clock, points, phantom, ways out and the save; `levels` the random level of a round, all presets, the Mix, the offers; `look`, `keys`, `reset` also the page *Regeln* in each phase; `traprow` its row *Fallen* and its place in the save; `settings` the block of the two players' settings, apart from those of Zufall, blocks that cannot be, an open round; `old` files of an open round from older builds; `intro` the name and the preset at the start of a challenge, on every tab; `series` pictures of them through the whole countdown and the *GO*; `between` the result pages between the tries and *Gewonnen* / *Verloren* behind the finish line, with pictures; `ask` a new round with three offers starts only after a choice, by keys and mouse; `others`: nothing else of
  the save, the lists and the settings changes)
- `challenge_traps.py` (the traps of the first player in the challenge of two, 1.14; `<build dir> <out dir> [--prepared] [boxes] [lay] [second] [turns] [start] [behind] [others] [saved] [line] [many] [full] [--res 852x480]`, German or English build, about a minute each, `many` 12: `boxes` the item boxes and what they give; `lay`, `second` traps laid by driving, at the same places in the next tries and for the second player, a hit one gone, *3 Fallen gesetzt* after a new best time; `turns` giving up, a new round; `start` traps where the karts start; `behind` the computer behind the finish line; `others` one player with the switch on; `saved` the game closed and killed in both turns, damaged and old files of the open round, about 4 minutes; `line` pictures of the line *Fallen* top right; `many` ten rounds with 32 traps in one game). The switch is the row *Fallen* (`km_trapon`, `TP_SET`)
- `race_state_test.py` (the race's own rules, 1.14; `<build dir> <out dir> [--old] [--prepared] [rear] [control_tt] [control_duel] [control_ch] [repeat_page] [repeat_button] [waits] [many] [look]`, a minute or two each: `rear` the rear view key in the countdown and over the green light, one player and the split screen; `control_*` keys held through the finish line, in the first try and after repeats; `repeat_*` what is booked before a repeat, from the finish line and from the result page; `--old` only prints, for a build from before)
- `challenge_levels.py` (the tab *Level*, 1.14; `<build dir> <out dir> [look] [keys] [open] [race] [saved] [month] [year] [all] [mouse] [old:<build dir>]`, German or English build, about a minute each, `race` 4: `look` pictures of the pages; `keys` every way through the three lists; `open` which levels are open, from made-up files, against Python; `race` no medal, bronze, a restart, the phantom, a level of the month and one of the month before; `saved` the same challenge under Gespeicherte; `month` several months against Python, the change of the month (it writes a constant into the test game's `ch_today`); `year` a race over the end of the year, a month skipped, the clock set back; `all` seed, preset and name of all 96 against Python; `old:` files driven with a build from before 1.14-pre267; `mouse`). It and `challenge_next.py` patch the build folder anew: with several at once, give each its own copy of the folder
- `challenge_unlock.py` (the challenges open step by step, 1.14; `<build dir> <out dir> [stages] [two] [two3] [intro] [won] [ach] [ach3]`: the grey button with its reason, tabs, *Speichern*, *Seed eingeben* and months at each stage against `model.challenge_stage`, what two players draw and choose, the page after championship 2 of 150 cc, old saves, the result line, hidden achievements; each part 1 to 2 minutes, two parts can run side by side)
- `challenge_gaps.py` (short random challenges with the race recorder and with the shortcuts, 1.14; `<build dir> <out dir> [seed ...]`, 6 minutes): with *Abkürzungen* on the computer's driver takes none in a challenge; made to take one, the race still ends once, with the clock's time, also where the shortcut leads past the line; what the recorder writes (seed, start, length, preset, medals, time, way).
- `old_save_open.py` (`<build dir> <out dir> <folder> ...`): real saves of a build from before the challenges opened step by step, each a folder with `settings.dat`, `Phantom` and an `info.json` (what is in it; `old_save_make.py` makes it in the exported tree of the old commit), opened by the new build: nothing locked again, medals, times, phantoms, statistics kept.
- `challenge_week.py` (the tab *Täglich*, the week as a list, 1.14; `<build dir> <out dir> [look] [rows] [keys] [mouse] [first] [files] [race] [night] [ach] [cases] [saved] [old:<build dir>]`, German or English build, one to four minutes each: `look` pictures; `rows` every day against Python; `keys`, `mouse`; `first` the last week shown once, the clock set back and forward; `files` damaged files; `race` today's race and one of an earlier day; `night` races over midnight and over the week's end; `ach`, `cases` the achievement *Eine Woche*; `saved` days that are saved; `old:` today driven with a build from before 1.14-pre301). It sets the day in the test game's `ch_today`, as `challenge_levels.py` does; several at once need a copy of the build folder each
- `screenshot_test.py` (the key F12, 1.14; `<build dir> <out dir> [--res 852x480] [menu] [race] [two] [fail] [langs]`, half a minute a step: the files against the window's own picture, the note and the hint not in them, the name, a held key, the game's own map of keys, the time a picture takes and the frame time and race clock after it, a race of two, a folder that cannot be made, the pictures of all languages. It empties the test game's folder `screenshots`)
- `driver_trial.py` (`<build dir> <out dir> [rules] [imported] [names] [timing] [preset] [many] [list]`): the best run of each driver in the time trial: the own files after each finish, imported phantoms, classes and presets, both phantoms in time.
- `driver_scores.py` (`<build dir> <out dir> [views] [lists] [race] [ends_keys] [ends_mouse]`): the view *Pro Fahrer* of the time trial's highscores: its rows, keys and mouse, every class and preset, after a run; no line of the driver in the race; the ends of the rows of both highscore pages.
- `phantom_two.py` (`<build dir> <out dir> [timing] [rules] [many] [many_one] [many_none] [fps] [exits]`): the second phantom of a race: both cars against their own recording and clock, also after restarts and across *Nächstes Level*, when there are one or two, 30 races in one game with memory and handles, frames per second, the ways out of the race.
- `challenge_drivers.py` (the best time of each driver, 1.14; `<build dir> <out dir> [random] [save] [level] [month] [names] [old:<build dir>]`, German or English build, 1 to 4 minutes each: the times of two drivers in turn, the line top right counted in the pictures; `random` a challenge that is not saved, `save` *Speichern*, a restart, *Löschen*, the same challenge as a level, `level`, `month` a place of a month written over, `names` the line with every driver, `old:` files driven with a build from before 1.14-pre274)
- `level_table.py [runs folder] [--md]` (the 48 levels against the computer karts' recorded races, `runs/medals`; run it after a change of `consts/levels.py`; no game)
- `grey_focus.py <build dir> <out dir> [menu] [results] [race] [two] [locked] [held]` (1.14; no grey button takes the focus: every page of `menu_markers.py` and a new player's, up and down from every item, the way to *Zurück*, the mouse on each grey item, `locked` a start button that gets locked while selected, `held` *Speichern* on *Level*, *Täglich* and *Zufall*: it turns grey and stays selected, Enter and a click do nothing, once left nothing selects it, a click beside everything takes nothing; `grey_<parts>.txt` lists every grey entry, `KEEP` the exceptions; *menu* takes 10 minutes)
- `challenge_themes.py` (the symbols and colours of the level packs and the months, 1.14; `<build dir> <out dir> [list] [months] [start] [two]`, `MHK2_LANG` for another language, about 6 minutes: the colour of the tile and of the band in the pictures against `challenge_theme`)
- `finish_line.py` (the finish line of a challenge on the road, 1.14; `<build dir> <out dir> [--tracks 0,1,..] [--places 0.2,0.5[/<next track>]] [--back 14] [--size 25] [--drive] [--things]`,
  under 2 minutes: pictures of the line at any place of any track, `--drive` the kart's place when the clock stops against the line, `--things` items and the shadow on it, pause, restart, the time of a frame with and without it)
- `challenge_grid.py` (how the kart stands at the start of a challenge, 1.14; `<build dir> <out dir> [--tracks 0,1,..] [--starts 0,399,..] [--against <grid.json of another build>]`,
  5 minutes: all 400 starts of each track, the kart's direction against the road and its place on the path; k = 108 of track 3 varies by 0.6 units from run to run)
- `challenge_next.py` (the button for the next level, level of the month or saved challenge on the result page, 1.14; `<build dir> <out dir> [level] [last] [month] [saved] [others] [mouse] [pause] [pause_saved] [saving] [lines] [finish] [finish_held] [finish_many] [finish_month] [finish_month2] [finish_saved]`, 1 to 6 minutes each: the button on the result and the pause page, when it is there, when it is grey, every frame of the loading, the next race against the one the page starts, whose time and phantom, the way back, keys and mouse; `saving`: *Speichern* turns grey and stays selected, Enter and a click do nothing, once left the keys pass over it; `lines`: what both result pages say with each medal, none, a new best time and no medal times, with pictures; `finish*`: the same button beside *Rennen wiederholen* behind the finish line)
- `challenge_back.py` (the way back from a challenge's race, 1.14; `<build dir> <out dir> [back] [order] [modes] [map0] [map1] [map2]`: result list and pause page back to each tab, the order of the presets and their values, the other race modes, the map against the race's own on all 8 tracks)
- `challenge_offers.py` (all presets or three offers on *Zufall*, the chance of a Mix, 1.14; `<build dir> <out dir> [look] [seeds] [chance] [keys] [mouse] [race]`, German or English build: `look` pictures of both kinds of the page with every chance; `seeds` types 32 seeds of every track with each chance and compares names, preset and medals (`seeds0` to `seeds2`: three parts to run side by side, 2 minutes each); `chance` the row *Mix-Chance*, when the offers are drawn anew and when they stay, a restart; `keys` and `mouse` every way through the page, the choice after a restart; `race` the kart's values with each offer, the same entry from both kinds)
- `challenge_places.py` (one place per seed on *Gespeicherte* with every preset, 1.14; `<build dir> <out dir> [list] [keys] [mouse] [race] [stay] [zufall] [delete] [many] [year] [head] [old:<build>] [release:<build>]`, German or English build, about a minute each: the picker with its Mixes, times and medals, the driven presets first, the best one for each entry and after a restart, races with new presets, `stay` the preset driven is still chosen on every way back from a race (pause page, result page, after *Rennen wiederholen*), the best one only when the entry is selected anew, *Speichern* after a run with another preset, deleting in the middle, 600 entries, the longest presets with a date of 2026 and 2027, `head` the colour of the arrows above the lists and the medals there, with 900 entries; `old:` and `release:` let the game of an older build write its list first, builds of 1.14-pre282 and 1.13 from `git archive`)
- `challenge_known.py` (what the lists know of a seed on *Zufall*, and the colours of the chosen row, 1.14; `<build dir> <out dir> [line] [ghosts] [rows]`, German or English build, about a minute each: `line` seeds of levels, months and saved ones with their preset and another one, a locked level, no time; `ghosts` their phantoms in the race; `rows` orange with the cursor on the row and green without, with keys and mouse)
- `challenge_seeds.py` (the six-digit seeds, 1.14; `<build dir> <out dir> [draws] [type] [old]`, German or English build: `draws` runs the game's own `ch_draw` for all 800000 seeds and 100000 days in one call of the command slot (class `Batch`, a small stub in the game) and compares every bit with Python, also 120000 draws of the three offers for each chance of a Mix and how many Mixes they have; `type` types seeds with the game's key handler; `old` starts with the files of an older build)
- `draw_snapshot.py` (`write` / `check`: draws and medals of 4920 challenges against a snapshot in `work\chdraw\`, to notice a change of the draw that nobody wanted; `fixture`: writes the unit tests' fixture; see [mhk2-challenges](../.claude/notes/mhk2-challenges.md))
- `result_pages_look.py <build dir> <out dir> [karts:page hex[:class] ...]` (the result pages of a championship with more karts in under a minute, no race:
- `result_class_look.py <build dir> <out dir> [name:class:preset:custom[:page[:mode]] ...]` (the class line of the championship result pages, 1.14: "Tuning: <preset>", ", eigene Gegner"; opened straight from the main menu with made-up standings; one picture per case; `MHK2_GAME=game_en` for an English build)
  made-up standings in the kart fields, the page opened from the main menu; pictures of each page; the page number
  is never selected, left / right and a click on its arrows turn the pages and stop at the ends, Enter still presses *Weiter*. `karts_champ.py` is the full check with races, ~10 min)
- `champ_one_race.py <build dir> <out dir> <karts> <planners hex> [mode:class:tracks]` (`karts_champ.py` up to the standings of the first race: the points, the order and every result page for one number of karts; run three numbers side by side)
- `result_look.py` (pictures of the result overlay in championship, duel and 2P championship with given places, the HUD after the finish, and challenges with a given medal: the medal message at the finish line, 1.13)
- `challenge_flow.py` (the challenge menu end to end: page 4, page 22h, draw, race, daily phantom and best time, settings swap; `--random`, `--tuned`, `--draws N`: N more random draws against Python, each with another preset and driver; German or English build: `use_words` and `w` give the build's words; its `labels`, `pick`, `python_draw` serve the other challenge tools)
- `stretch_pace.py` (the medal measurement: races of computer karts with the learned driver for each challenge set and track, reduced to the crossing time of each 1/64 of the lap per kart; resumable; `--sets presets` or `--pairs s:t,..` for the presets (columns 64..83), `--char N` the player's driver, `--exe` picks the build, `--cans GAP` gives the computer karts Turbodosen)
- `pace_table.py` (a run's segment table, lap time and standing-start loss)
- `pace_fit.py` (the product model of the medals up to 1.11-pre17, lap per track x factor per set; `--check` leaves one run out at a time)
- `pace_pairs.py` (per set and track: lap, share of the top speed, which pairs the draw skips; `--tables` prints the patcher's `CH_PACE_PAIR`, `CH_PAIR_OUT`, `CH_PACE_LOSS`, `CH_PACE_CHAR`, `CH_PACE_SHAPE`; `--presets --tables` with all folders of runs prints `CH_PACE_PRESET`, `CH_PACE_PRESET_LOSS`, `CH_PACE_OWN`, `CH_PRESET_OUT` and driver x track; `--repeat` how well one run foretells another)
- `pace_reach.py <pace dirs> [--tables]` (is every gold of the presets in reach: against the flat top speed and the karts' best pieces; `--tables` prints `CH_PACE_REACH`)
- `pace_spans.py <column>:<track> <pace dirs> [--span A-B] [--own]` (one pair from many races: the clean parts against whole passes, so where the karts fall or get stuck; a passage counted as a whole; how well one race foretells another; the line for `CH_PACE_OWN`)
- `medal_limit.py [--month YYYY-MM] [--days N]` (what the medals' full-throttle limit, `CH_FLAT_MARGIN`, changes: the 48 levels, a month's levels, every preset on every track, the daily challenges per driver; how close gold is to such a run; no game)
- `ch_can_check.py <out dir>` (whether one of the 64 tuning sets of the challenges blows up the physics with a Powerdose)
- `can_model.py [--tables] [--short]` (a full-throttle run with one Turbodose from the force model, what it saves per preset; `--tables` prints `CH_FLAT_START`, `--short` the
  values of the short stretches, `CH_FLAT_SHORT` and `CH_PACE_SHORT_MODEL`; no game)
- `challenge_short.py` (the short stretches of the challenges, 1.14; `<build dir> <out dir> [files] [race] [week] [two] [unlock] [drive]`: files of before with the times of a longer
  stretch, what closes and opens behind a level that lost its medal, three short stretches driven to their real finish with a restart and a repeat; one to four minutes each)
- `short_runs.py` (standing starts of challenges driven by the learned driver, one line of times per run; `<build dir> <out file.jsonl> <preset:track:start:metres:driver.can> ...`; for the medals of a stretch)
- `can_gain.py <can races> <pace dirs>` (what one Turbodose saves the computer karts, from `stretch_pace.py --cans 5` against the races without. With slow presets the learned driver lifts, 150 cc reaches 198 km/h where a player reaches 220: so the medals use the force model)
- `pace_passes.py <pace dirs>` (every preset's golds against the best unbroken pass of a computer kart over the same stretch, per pair and for the fastest golds)
- `challenge_runs.py` (the player's challenge runs in `race_recorder.py` recordings against their medal times)
- `build_check.sh` (builds the patcher into `builds\<name>` and runs the dumpbin check)
- `start_box.py` (every pass of a kart through the plane of the track's start box in a `race_recorder.py` recording: inside or beside / above it; a lap counts inside and, since 1.14, above)
- `line_misses.py` (the passes beside or above the start box over many recordings)
- `learn_tables.py` (speed and line tables per track from the player's recorded time trials, written as `geo_tables.inc` for `geo_driver.asm`; `geo_free.json` lists the stretches where the learned speed overrules a speed limit box of the game, `geo_adjust.json` the changes of `table_repair.py`)
- `geo_duel.py` (races two table sets, or several driver settings, against each other in the same races: three karts each, 120 s, recordings kept; distance, time lost to incidents, resets, time per sixth of the lap)
- `geo_incidents.py` (resets and hits of the computer karts in recordings, by place of the lap, with the seconds before each)
- `hang_spots.py` (where computer karts stand for a second or more, joined by position, and how each hang ended; also reads the user's own races from `race_recorder.py`)
- `no_progress.py` (how long karts go without getting beyond their farthest place)
- `watch_report.py` (compares the even and the odd races of a `geo_duel.py --odd "..."` batch, for example the watch on and off)
- `opp_speed.py` (top speed and laps of the computer karts in those recordings; issue #15)
- `opp_races.py` (races with the two values of the page *Gegner* in any class: how far the improved karts and the game's get, how often they are set back; `--more` hands driver values per kart to `ai_race.py`)
- `race_result.py` (who finished when in a recording of `race_recorder.py`; a kart that finished before the player must be found by its finishing time, not by its distance at the end)
- `pack_report.py` (how the computer karts get in each other's way: stops, pile-ups, gaps between them; `--against` compares sets with z values)
- `geo_boxes.py` (the game's speed limit boxes in a `geo_duel.py` batch and the time through each with the box and with it overruled)
- `table_repair.py` (the search: finds the places where the karts with the learned tables get into trouble and races changes of speed and line there, four challengers against the champion table per race)
- `e2e_race.py` (end-to-end races in any mode, championships and challenges included, with player 1 and 2 driven by the game's own computer driver: the takeover the game does after the finish, replayed at the start through the call slot; drives to the finish, walks the result pages back to the menu, checks texts, stats and log.txt; `reset car` for a kart that makes no progress)
- `page_tour.py` (opens many menu pages in one game with a build's texts and takes a picture of each)
- `speed_spike.py` (every frame's speed of a race driven by the computer driver, with the frames around each sample above a limit; the counted speed `RT_VTOP` of each frame against `model.counted_speed`; `--jolt KMH:SECONDS` gives the kart short jolts)

### Evaluation

- `hold_speed.py` (top speed from `pu_run.py` runs)
- `top_from_plain.py` (top speed from a plain standing start, through the force model)
- `class_model.py` (the force model: top speed and standing start for any gearing and pull)
- `ai_progress.py` (distance and speed per kart from an `ai_race.py` recording)
- `runaway_look.py` (the frames before a kart's speed runs away)
- `load_by_speed.py` (wheel load against speed: what the downforce does)
- `lift_check.py` (deceleration after the throttle is lifted)
- `analyze.py`
- `rest.py`
- `contact.py`
- `corner.py`
- `timeshift.py`
- `ai_stats.py`
- `ai_grip.py`
- `gears.py`
- `carinfo.py`
- `carscan.py`

### Patcher check

- `verify_listing.py` (the patcher's listing against dumpbin's disassembly, see the skill patch-check)
- `build_identical.py` (for a change that must not change the output, such as a move or a rename of patcher code: `record --rev HEAD` stores what the committed patcher builds, a run without arguments builds again and compares the exe, both text files and the listing of five variants, the `settings.dat` commands, and the names the tools use as `P.NAME`)

### Video

- `cut_video.py` (cuts a gameplay recording into a short clip with ffmpeg: scenes and labels from a text file, crops to the game picture, CAS sharpening, two-pass encode under GitHub's 10 MB; work files in `video\`; example scene list `cut_video_example.txt`)
- `opp_ahead.py [run prefix]` (scenes for a clip: a computer kart ahead of the player in a curve or a jump)
- `video_scenes.py` (the race recorder's races at their times in an OBS recording; 1-second contact sheets for picking scene limits)

They are working tools: small, made for one job, some superseded by later ones. The scripts
find the sandbox through their own location (`tools\..`).

No script sends key presses or takes the focus. The test builds take every input from memory.
