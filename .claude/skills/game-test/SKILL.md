---
name: game-test
description: Run the real game for a live check of the patch, unattended and without disturbing the user's desktop: rebuild the sandbox, run all checks or a part with jobs.py, start single test games through gameslot.spawn, stop them safely. Use whenever a change to the patcher needs a check in the game, or the user asks for a test run.
---

# Testing in the game

The user works on this PC while tests run. A test game may not take the keyboard focus, send
keys or move the mouse. The test builds make that possible: they run in a window, never take
the foreground and take their inputs from memory. How they do it, with the addresses:
[mhk2-windowed-test-recipe](../../notes/mhk2-windowed-test-recipe.md).

## 1. Build and set up

```powershell
py sandbox\tools\setup_sandbox.py
```

This builds `output\` with the patcher, the test builds and the game folder `game\`. Run it
again whenever the patcher changed; `--no-disasm` skips the disassembly. Before an exe with new
patcher code is used, run the skill [patch-check](../patch-check/SKILL.md).

**Disk space** (user, 2026-12-30, after 74 GB of race data: "sollte regelmässig was aufgeräumt werden"):
delete raw race data (`.csv`) right after its evaluation, keep the tables. Before a long test run
`py sandbox\tools\sandbox_cleanup.py`: it shows the free space; below 60 GB clean up first (`--delete`).

## 2. Run the checks

`jobs.py` runs the checks as small jobs, up to six at a time, each in its own game folder; the
groups that measure driving (races, straight) come last, three at a time. A job is
one classtest or ghosttest scenario, one race set or one straight run. Each worker takes the
longest job left, using the times of earlier runs (`runs\jobtimes.json`).

```powershell
py sandbox\tools\jobs.py <name>
```

That runs everything: test builds from `output\`, then 62 jobs, in about 16 minutes. Results go
to `runs\<name>`: `summary.txt`, `progress.log`, one log per job in `jobs\`, and the joined logs
(`classtest.log`, `ghosttest.log`, `corners.log`, `singles.log`, `tune.log`, `classes.log`,
`lift.log`, `ai.log`). After a change, run only the part it touches:

```powershell
py sandbox\tools\jobs.py <name> classtest --no-setup
```

Selectors are groups (`classtest`, `ghosttest`, `races` = `corners` + `singles`, `straight` =
`tune` + `classes` + `lift` + `ai`), single jobs (`classtest:tt250`) or prefixes
(`classtest:tune`). `jobs.py --list [selector ...]` shows the jobs and the expected time.
`--no-setup` skips the test builds when `output\` has not changed. A long run goes into the
background.

**What to run for a change** (user, 2026-12-28: no more tests than the change touches). Always the unit tests, the skill patch-check
and, with new texts, `--check-text`. In the game, once with the final build, only the parts of the scripts for what was changed:

| Changed | Scripts |
| --- | --- |
| challenge pages (`challenge_*` in `payload/`) | the `challenge_*.py` of that page; the layout: `challenge_layout.py`; keys: `challenge_tabs.py` |
| two players, traps | `challenge_two.py`, `challenge_traps.py` |
| pause page, HUD | `pause_look.py`, `items_pause_look.py`, `classtest.py pause hud`, `challenge_layout.py pause` |
| result pages, finish line | `challenge_next.py`, `result_look.py`, `result_class_look.py`, `result_pages_look.py`, `finish_test.py` |
| *Erweitert*, *Gegner*, *Fahrer* | `erw_page.py`, `figl_test.py`, `tabs_look.py`, `classtest.py gegner` |
| items, variants | `items_*.py` and `variants_*.py` of that part, `rocket_*.py` for the Lenkrakete, one `combos_*.py` |
| tuning, classes | `pick_test.py`, `classtest.py tuning tunepick tunekart` |
| highscores, phantoms | `hs_presets_test.py`, `hs_version_test.py`, `ghosttest.py` |
| buttons, focus, keys of a page | `grey_focus.py`, `nav_test.py`, `enter_test.py` |
| texts, fonts, languages | `language_test.py` (`text_test.py` only prints, from a game that runs already); `MHK2_LANG=ja` only for pictures (most scripts compare raw text) |

By module of `tools/mhk2patch/payload/` (2026-12-30), when the change is inside one:

| Changed module | Scripts |
| --- | --- |
| `powerups.py` | `stats_test.py <build> <out> hits`, `items_fall.py hits`, `hole_box_test.py`, `items_hit.py` |
| `stats.py`, `stats_finish.py`, `stats_pages.py` | `stats_test.py`, `finish_test.py`, `gegner_ach_test.py`, `cheer_test.py` |
| `ach_lists.py`, `gegner_ach.py` | `ach_lists_test.py`, `gegner_ach_test.py` |
| `items.py`, `items_list.py` | `items_special.py`, `items_peritem.py`, `items_life.py`, `items_presets.py`, `items_*_look.py` |
| `variants.py`, `variants_page.py` | `variants_race.py`, `variants_page.py`, `variants_names.py`, `items_number.py`, `items_fall.py` |
| `list_slots.py`, `chars_list.py`, `presets.py` | `own_slots.py figl itml`, `preset_names.py` (names; also `own_names.py`), `driver_presets.py`, `items_presets.py`, `figl_test.py`, `classtest.py oldsave` |
| `opponents.py`, `karts.py` | `classtest.py gegner`, `karts_champ.py`, `figl_test.py` |
| `kart_size.py` | `kart_size_test.py`, `strength_test.py`, `size_start.py`, `size_steer.py` |
| `laps.py`, `finish_times.py`, `water.py` | `finish_test.py`, `resets_look.py`, `water_test.py` |
| `routes.py`, `geo_driver.asm` | `route_champ.py`, `challenge_gaps.py`, `hole_box_test.py`, `ai_race.py` with `route_report.py` |
| `physics.py`, `limit.py`, `classes.py` | `jobs.py races straight`, `topspeed_check.py`, `classtest.py tunelimit`, `phys_check.py` (short) |
| `kart_size.py`, `water.py`, `hide_faces.asm`, `seam_normal.asm`: anything in the driving or collision code | `phys_check.py plan short`, `run`, `report`, `drives` against `phys_v18` and `phys_orig` (about 10 minutes on three lanes; before the commit) |
| `tuning_input.py`, `tuning_pages.py`, `options.py` | `pick_test.py`, `classtest.py tuning tunepick tunekart`, `ghosttest.py options` |
| `tabs.py`, `tab_look.py`, `advanced.py`, `changes.py` | `erw_page.py`, `tabs_look.py`, `items_pause_look.py` |
| `grid.py`, `hotkeys.py`, `menu_input.py`, `question_page.py` | `grid_test.py`, `hotkeys_test.py`, `mouse_pages.py`, `grey_focus.py`, `nav_test.py`, `enter_test.py`, `click_test.py` |
| `menu.py`, `update_check.py`, `language.py`, `font_letters.py` | `load_input_test.py`, `classtest.py update`, `language_test.py` |
| `pics.py`, `logo.py` | `challenge_pics.py`, `logo_look.py` |
| `finish_line.py` (the finish line on the road) | `finish_line.py` (`--drive`, `--things`), `challenge_two.py` (the way back to the menu) |
| `challenges.py`: `ch_grid`, `grid_point` (the grid of a challenge) | `challenge_grid.py`, `challenge_two.py` (`round`) |
| `screenshot.py` | `screenshot_test.py` |
| `tour.py` | `tour_test.py` |
| `challenge_unlock.py` | `challenge_unlock.py`, `challenge_tabs.py`, `challenge_two.py levels`, `ach_lists_test.py`, `old_save_open.py` |
| `highscores.py`, `driver_list.py`, `driver_trial.py` | `hs_presets_test.py`, `hs_version_test.py`, `driver_scores.py`, `driver_trial.py` |
| `phantoms.py`, `second_phantom.py` | `ghosttest.py`, `phantom_timing.py`, `phantom_two.py` |
| `race_state.py` | `race_state_test.py`, `challenge_next.py`, `finish_test.py` |
| `hud.py`, `debug_hud.py` | `classtest.py hud`, `hud_look.py`, `debug_hud_test.py` |
| `traps.py`, `challenge_two.py`, `challenge_two_page.py`, `challenge_rules_page.py` | `challenge_two.py`, `challenge_traps.py` |
| `challenge_list.py`, `challenge_list_keys.py`, `challenge_list_page.py`, `challenge_saved.py` | `challenge_saved.py`, `challenge_places.py`, `challenge_known.py`, `challenge_drivers.py save gone` |
| `challenge_drivers.py`, `challenge_result.py` | `challenge_drivers.py`, `challenge_times.py`, `challenge_next.py` |
| `challenge_levels.py`, `challenge_level_page.py`, `challenge_map.py` | `challenge_levels.py`, `challenge_layout.py` |
| `challenge_week.py` | `challenge_week.py` |
| `challenges.py`, `challenge_pages.py`, `challenge_rows.py` | `challenge_flow.py`, `challenge_presets.py`, `challenge_offers.py`, `challenge_seeds.py`, `challenge_layout.py`, `challenge_tabs.py`; the draw or its versions: `challenge_short.py`, `challenge_gaps.py` |
| a value or marker in `settings.dat` | `combos_save.py <build> <out> 1,2,3`, `classtest.py oldsave` |
| `common.py`, `ops.py`, a clean-up | `build_identical.py`; the same bytes need no game test |

**The whole row** (`jobs.py` and all scripts above): at the end of a round, before a release, and when a part that all pages share
changed (`common.py`, `menu_input.py`, `tabs.py`, `race_state.py`, the save files).
**How long:** 1 h 40 min with six test games and the user's game closed (2026-12-29, 1.14-pre355): 81 min for the 68 script groups through
`repeat_test.py`, 15 min for `jobs.py`, 3 min for `classtest.py v11`. The longest groups: `hotkeys_test.py` 26 min, `challenge_traps.py start ... full` 22, `erw_page.py` 17.
2026-12-30 (1.14-pre415, 76 groups): 1 h 43 min; memory stayed flat (at least 14 GB free, committed at most 24 GB, nonpaged pool 1,447 to 1,484 MB).

The scripts also run on their own, one game at a time:

```powershell
py sandbox\tools\classtest.py tuning tunemouse tunepick tunekart tttune menu tt250 tt200 champ oldsave browser
```

```powershell
py sandbox\tools\ghosttest.py main cc200 options
```

`ghosttest.py` also has `stock version cliname import`. Every scenario first puts the fixtures
back into its game folder, so the scenarios do not depend on each other.

`MHK2_SWITCHES` (comma list of `physics60`, `unlockall`, `v11`, `debughud`, `unlock`,
`unlocktuning`, `name=NAME`) sets those switches in `settings.dat` after every
`ghosttest.restore()`, so any scenario runs with them. End-to-end races with player 1 driven by
the computer, in every mode, through the result pages: `e2e_race.py <build dir> <out dir>
mode:class:track[,...] ...` (modes 0 time trial, 1 championship, 2 duel, 3 championship of two,
4 random challenge, 5 daily challenge). A *Tempo* below 0 also slows the driver of player 1.

## Rules for every test game

`gameslot.spawn` starts every test game (`optest.launch` and `optest.start` call it). Never
start a game exe another way. It keeps these rules:

- One game per game folder, because a game writes `settings.dat`, `log.txt` and
  `data\Phantom` there. A test claims its folder with a lock file (`.claim.lock`) that Windows
  frees when the test process ends. `ghosttest.py` and `classtest.py` take the first free one
  of `game`, `game2` .. `game6` (`MHK2_GAME=game2` picks one).
- Nothing starts while the user's real game runs.
- At most `MHK2_MAX_GAMES` test games (default 6 since 2026-12-27, 3 before; the user agreed) on the
  whole PC, all sandboxes and worktrees together.
- **What measures (speeds, lap times, medal paces, FPS) runs with at most three games on the PC:** set
  `MHK2_MAX_GAMES=3` for it, and start nothing else beside it. Six games fill the small graphics chip
  the games run on (98 %), and 4 of 15 straight runs came out wrong, one top speed as 1380 km/h.
  Checks of menus, texts, files and rules may run six at a time.
- A build that still has the single-instance lock (an old build, the original exe) runs alone,
  after 40 s without any game.
- One start at a time on the whole PC, until the game reaches its menu.

`py sandbox\tools\gameslot.py` lists the running games. The pid of a started game is in
`<game folder>\game.pid`. `parallel_check.py` checks all of these rules with two live games.

Also:

- Test games run with volume 0. Never play sound on the user's speakers.
- Take pictures with `optest.shot` (BitBlt). It works while the window is covered. PrintWindow
  stalls the game's frame loop.
- The game writes `settings.dat` when a race starts, so whatever a test wrote into
  GameParameters stays for the next run. Scenarios call `ghosttest.restore()` first, and a
  script that sets a switch sets it on every run, on or off.
- A test game is gone or a read fails: look into `sandbox/gameexits.log`, one line per ended game (stopped by a test, by
  itself, or a crash with its address). Windows logs no crash of a test build.
- A flaky test: `py sandbox\tools\repeat_test.py <run> <n> "<tool.py args>" ...` repeats commands over the game folders and
  counts the failures per command (`{out}` and `{game}` in a command are filled in).
- `focusguard.py` logs into `focusguard.log` whenever a test game had the foreground. An empty
  log means the game never had it. `MHK2_WINDOW_FRONT=1` keeps the test windows in front, to
  watch a test.
- Never change Windows Defender settings, add exclusions or restore quarantined files: that is
  the user's decision. No helper may allocate memory in the game or start a remote thread
  (`VirtualAllocEx`, `CreateRemoteThread`): Defender flags it, and the command slot does the job.

## Stopping

Stop only processes you started. A background shell script that is stopped from outside can
leave its `sh.exe` running, which then starts the next test game. Give a batch a stop file it
checks between runs (`touch <out dir>/stop`), or stop the `sh.exe` processes first, then the
Python and game processes they started.

**Pressing items in a test:** `ghostlib.select` refuses labels and grey buttons. The game itself acts on the item's number only, so a wrong number once opened its old upload window (2026-12-31). Look which page is up before you press.
