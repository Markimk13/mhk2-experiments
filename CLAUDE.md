# Moorhuhn Kart 2 – patch project

Loaded at the start of every Claude session in this repository. Details are in the linked
notes; read the ones the task touches. This repository is **public**.

## What is where

| Path | Content |
| --- | --- |
| `tools/patch_200cc.py`, `tools/mhk2patch/` | The patcher. Builds a patched `MHK2-XXL.exe` and the language files (`text-de.csv`, `text-en.csv` and one each for Spanish, French, Italian, Swedish, Japanese) from the original exe, with every feature of the patch (the list: `README.md`). Pure Python, no dependencies. `patch_200cc.py` is the command line; the code is the package `mhk2patch`, one module per part: the constants in `consts/`, the new code in `payload/` (one module per feature, called in order by `build_payload`), texts, patch sites, the exe file. The map is `tools/mhk2patch/__init__.py`; how to work in it: [.claude/rules/patcher.md](.claude/rules/patcher.md). |
| `tests/` | Unit tests of the patcher, no game run needed: `py -m unittest discover -s tests` (about a second). Run them after every patcher change; the build tests need the original exe from `local.json` and are skipped without it. |
| `tools/make_release.py` | Builds the release zip (one for all languages) into `dist/`. |
| `tools/race_recorder.py`, `race_recorder.pyw`, `procaudio.py` | The race recorder for players (in the release zip and the deployed game folders: `recordings/`, where it records into its own folder): data, video, sound of the running game, read only; the `.pyw` is its window, built from `SETTINGS` in `race_recorder.py`. Docs: `docs/recording.md`. |
| `tools/track_editor.html` | The track editor for players: one offline page, reads the player's own game data in the browser and writes track files (in the release zip). Docs: `docs/tracks.md`. |
| `README.md`, `docs/`, `CHANGELOG.md` | Documentation of the patch: `README.md` is the overview, `docs/` the details for players and developers, `CHANGELOG.md` one section per release. Structure and style: skill [public-docs](.claude/skills/public-docs/SKILL.md). |
| `TODO.md` | Technical details of the open points; the points themselves are GitHub issues of this repository (see [Public release](.claude/notes/mhk2-public-release.md)). |
| `screenshots/` | Pictures used by the README. |
| `.claude/` | Claude's notes (`notes/`), rules for parts of the project (`rules/`) and skills (`skills/`), see [.claude/README.md](.claude/README.md). |
| `sandbox/` | Claude's test tools (`tools/`) and fixtures (`fixtures/`) in git; the game copies, disassembly, builds and test results there are ignored by git. See [sandbox/README.md](sandbox/README.md). |
| `.githooks/` | Git hooks: `post-commit` copies each build on `main` into the user's games. On once per clone: `py sandbox\tools\deploy_build.py --install`. |
| `output/`, `dist/` | Generated (patcher output, release zips); ignored by git. |

No game files are in this repository. `sandbox/local.json` (ignored by git) names the
original exe and the game data on this PC; `sandbox/tools/paths.py` reads it. On the
user's PC those files sit in `mhk2-originals/` (ignored by git), a copy taken from their game
folders; the game folders themselves hold real records and phantoms.

## Rules

- Never change the user's game folders or `mhk2-originals/`: the game folders are real installs
  with real records. Test in the sandbox, `sandbox/game` (a copy that git ignores;
  `py sandbox\tools\setup_sandbox.py` rebuilds it). One exception the user set up: the
  post-commit hook (`.githooks/post-commit` -> `sandbox/tools/deploy_build.py`) copies each new build on `main` into
  the game folders that `local.json` names under `"deploy"` (exe and the language files `text-??.csv` only); a commit that
  changes nothing under `tools/` (notes, docs, tests) makes no build. Never
  run that script or the hook by hand (`git hook run` included); a commit on `main` runs it.
- What does not change the game is Claude's decision (code structure, clean-up, tests, tools, notes): decide it and only
  tell the user what changed. The user decides what the player sees and how the game behaves. Ask first also about
  privacy, security and law, and about saving something in a way the patch does not use yet (a new file, a new format, a
  changed layout of old data: hard to change later). A new setting that is saved like the ones beside it needs no
  question: save it (user, 2026-12-28 and 2026-12-29).
- Commit and push only when the user says so.
- A commit that worked on a GitHub issue names it in the message, on its
  own line at the end of the body, before the `Co-Authored-By` line: `Refs #12`. Several
  issues: `Refs #12, #15`. Use a closing keyword (`Fixes #12`) only when the user says the
  commit finishes the issue, because GitHub closes it when the commit reaches `main`.
- Version: a release has two digits and raises the second
  (1.9 -> 1.10); every commit in between carries the next release with a `-preN` suffix
  (1.10-pre2), counted by the patcher itself (`patch_version()`: commits since tag
  `v<PATCH_RELEASE>` + 1).
- Docs during the work, in the structure and style of the skill
  [public-docs](.claude/skills/public-docs/SKILL.md):
  - `CHANGELOG.md`: every commit with a player-visible change adds its bullet to the section of
    the next release (the release after `PATCH_RELEASE`; create the section with the first
    bullet), in the same commit. A bullet of a change for a GitHub issue ends with a link to it,
    `([#32](<issue URL>))`. No *In short* line during the work: it comes at the release.
  - `README.md` and `docs/*.md`: update them in the commit that finishes a feature or an issue,
    not in the steps before it, because names and settings still change during the work.
- At a release: follow the skill [release](.claude/skills/release/SKILL.md).
- Public repository: never commit game files (exe, `.dat`, extracted texts, disassembly), the
  user's records or phantoms, absolute paths with the user's name, or other personal data. The
  only game-derived files in git are the test fixtures (recorded kart states, the game's original phantoms and a
  save). Check screenshots for player names. See [Public release](.claude/notes/mhk2-public-release.md).
- The user works on this PC while tests run. A test may not take the keyboard focus, send keys
  or move the mouse. Start test games only through the sandbox tools (`gameslot.spawn`): up to
  six test games at once (three when speeds or times are measured), each in its own game folder, never while the user's real game runs.
  Stop only processes you started. How: skill [game-test](.claude/skills/game-test/SKILL.md).
- Nothing that can record or read along outside this project (keys, mouse, screen, windows, other
  programs, system-wide) without an explicit yes from the user before it starts. The question says what
  is read, for how long and where it is stored, so the user can keep sensitive things away meanwhile.
  This also holds for read-only tools and for watching the user's real game.
- The game is the German version: texts are German, text files are cp1252.
- Patcher conventions and the menu layout: [.claude/rules/patcher.md](.claude/rules/patcher.md),
  loaded when a session works on the patcher.
- Knowledge about this project belongs in `.claude/notes/` (plus a line below), not in
  Claude's private memory, and reusable helper scripts in `sandbox/tools/`. Working
  files (builds to check, test results, pictures) go into `sandbox/` too, not into a
  temp folder; what can be rebuilt is ignored by git.
- Write GitHub issues, PR descriptions and docs in the style of
  [.claude/writing-style.md](.claude/writing-style.md). Read it before you
  write one. For `README.md`, `CHANGELOG.md` and `docs/*.md`, use the skill
  [public-docs](.claude/skills/public-docs/SKILL.md): which reader each text is for, where it
  goes, the structure of each file.

## Notes

- [User context](.claude/notes/mhk2-user-context.md) – who the user is in this project: serious time trial player, two game copies; new features go into the patch.
- [Unattended test recipe](.claude/notes/mhk2-windowed-test-recipe.md) – how to run the real game in a window without keyboard, focus or mouse, and the addresses that makes possible.
- [FPS physics root cause](.claude/notes/mhk2-fps-physics-root-cause.md) – why the game drives differently at 200 FPS (suspension stiffness follows the physics step) and how the switch fixes it.
- [Phantom karts](.claude/notes/mhk2-phantom-internals.md) – phantom file format, how the game loads, blocks and imports ghosts, the replay in step with its run (1.14: the spline one frame late, the run-on across the line, `phantom_timing.py`), the best run of each driver in the time trial (1.14, `own-*.mhk2`, `payload/driver_trial.py`, `driver_trial.py`) and their times in the highscores (*Pro Fahrer*, `payload/driver_list.py`, `driver_scores.py`), hook addresses.
- [Power-ups and class factors](.claude/notes/mhk2-powerups-and-class-factors.md) – how the siren and the power can work, measured top speeds, class factors that match them, the single-instance lock and how test builds skip it.
- [Kart parameters](.claude/notes/mhk2-kart-parameters.md) – the values in karts.txt and where they sit in the Car object, how the characters differ, what a class changes, the downforce and drag code, measured standing starts, the kart size (#41 point 4: the model frames, the physics scaled with the size (geometry, springs, mass, inertia, drag, steering lock, items, shield, siren, shadow and the computer karts' dodge box) and the camera, `kart_size_test.py`, `size_start.py`, `size_steer.py`, `size_items.py`, `size_items2.py`, `size_probe.py`), *Stärke* (the mass apart from the size, `km_str`, `strength_test.py`, #41), both from 25 to 400 % (codes in one byte, `upright_roll`, `cam_near`, `fall_tick`).
- [Engine classes](.claude/notes/mhk2-engine-classes.md) – every place in the exe that depends on the number of classes, the slots and text ids the added classes use, the unlock chain (the tuning class after Meisterschaft 2 in 250 cc), the switch *Alles freigeschaltet* (1.10), the highscore lists and phantoms per preset, the browser's class row (1.13, #7), the version in each highscore and grey old entries (1.13), the championship lists of own *Gegner* settings (`ch_custom`, #41), how to test it.
- [Tuning class](.claude/notes/mhk2-tuning-class.md) – the sixth class: its values, the pick and edit pages (1.13), the preset *Maximale Energie* and the PE20 renumbering, *Hetzjagd* → *300 cc* (1.13), the rules against downforce blow-ups, presets and own slots, the 1.6 → 1.7 save conversion, the *Am Limit* and *Top speed* fits; *Gegner* left the class in 1.10; *Runterfall-Zeit* left the class (1.14, now three rows of *Gegner*).
- [Computer kart AI](.claude/notes/mhk2-computer-kart-ai.md) – how the opponents are held back (throttle cap, random strength, rubber band), the 200 cc / 250 cc catch-up, the learned driver of *Verbesserte Fahrer* (1.10), the top speed above 100 % (#15), the throttle sense against wheelies and flips (1.13, `ai_thr`), item boxes for the improved karts (1.14, `box_aim`, `hole_box_test.py`), the race pace per character and what *Tempo* changes of it (`char_pace.py`, #41), the shortcuts of the computer karts (1.14, #47, `payload/routes.py`, `geo_routes.inc`, `geo_jumps.inc`: chances, speed limits, computed jumps), *Gleich schnell* computed per class and tuning at the race start (`chars_equal`, `km_eqt`).
- [Tracks and championships](.claude/notes/mhk2-tracks-and-championships.md) – tracks and championships from text ids, the track files and the archive format, lap counting (#34), the Insel bridges and hard hits (#32, `hide_faces.asm`, `hit_tris.py`, the downforce cap test on *Maximale Energie*, the reset walls of V1.1 at the bridges, `reset_walls.py`), the water and the catch plane under the road on Sumpf and Ägypten (`payload/water.py`, `water_test.py`, `road_gaps.py`), track variants (reverse, mirror, amplified, distorted) as files or as a setting applied at load (1.15 idea, setting preferred), the plan.
- [Track variants](.claude/notes/mhk2-track-variants.md) – the page *Strecken-Varianten* and track files in `data\tracks` (2.0, #28, #29, #31): the files of a track changed in memory while the game reads them (`track_mod.c`, `c2py.py`, `track_host.py`), reversed tracks (pairs of the road edges, start, respawn, ramps), the editor `tools/track_editor.html`, tests (`track_var_live.py`, `track_var_page.py`).
- [Challenges](.claude/notes/mhk2-challenges.md) – everything on the page *Challenge* (#35, #44, #45): the stretch race, the draw from the seed with its Python mirror, the settings swap, the preset and the driver, *Mix*, the offers, the medals and their limits, the 48 levels and those of the month, the week of *Täglich*, the saved ones, the best time and phantom per driver, the second phantom, the page layout and keys (one behaviour for all tabs), the look of the tabs, the symbols and colours of the level packs and the months (`payload/themes.py`, `pack_symbols.py`, `challenge_themes.py`), the buttons behind the finish line and on the result page, two players on one PC with points, traps and the page *Regeln*, the short pause page, all save files and blocks, the tests (`challenge_*.py`). Read the section of the part you change; the newest state is in the later sections.
- [Items](.claude/notes/mhk2-items.md) – issue #43: every item value and its place in the exe, the box respawn, the item draw, the hit and its length, the element objects, the HUD icon; the pages *Items* and *Pro Item* (shares, special items, strengths, *Liegezeit*, variants, their names and *Anzahl* (how many times)), presets, own slots of the lists *Fahrer* and *Items*, *Zufall*, how the settings are saved and converted, the physics slots and the crash with many Glibberkugeln, large and small items (drawn against hitting size), set-back karts, *Größe*, *Treffer* and *Dauer* for all items without *Pro Item* (`items_all`), the tests of all combinations (`combos_*.py`, `items_*.py`, `variants_*.py`).
- [Menu extras](.claude/notes/mhk2-menu-extras.md) – menu and small features: the update check, stats and achievements (from saved times and Mix presets: `ach_lists.py`, `ACH_MIX`), the tabs of *Erweitert*, tables and faster values, mouse, Q / E, R and Entf on every page, grey buttons, pictures on a page, two-column pages, spacing; the free runtime memory at 0x885000, the 2P audit, the debug display, faster items above 150 cc (#42), the Wurfloch's throw, the race recorder's start and pauses, crash spikes in the top speed, no key press from the loading, the screenshot key F12.
- [Walkthrough](.claude/notes/mhk2-walkthrough.md) – the settings open step by step by winning championships, the challenges by the medals of the levels (1.14, `payload/challenge_unlock.py`, `challenge_unlock.py`): the state (`TOUR`), `tour_open` and who must ask it (a new setting too), the page in place of the main menu, the three steps of the tuning class, the variants of the items as the last step (`TOUR_VARS`), old saves, test saves with the walkthrough complete (`restore(tour=True)`), `tour_test.py`.
- [Languages](.claude/notes/mhk2-languages.md) – one text file per language with every text of the game (1.14): the text loader and its three passes (`payload/language.py`), the game's own texts in own words (`game_texts.py`), the original ones where the data is in the language, the row *Sprache* (`LANG_MARK`), the fonts' characters, `--check-text`, `MHK2_LANG` for the tests, `gametexts.py`, `language_test.py`, Japanese in kana (`kana.py`, `kana_font.py`, the glyphs in the exe), Spanish, French, Italian and Swedish (`lang/`, a missing text falls back to English), the letters with accents put together in the game (`font_letters.py`, `font_accents.py`), the widths (`text_widths.py`), the check for kana.
- [More opponents](.claude/notes/mhk2-more-opponents.md) – issues #16 and #41: 7 to 50 karts (arrays, grid, points, result pages, achievements, a grid across the start line), *Startplatz*, the row *Größe* for all karts (`size_all`), the list and page of *Fahrer* (on / off, *Tempo*, *Größe*, *Stärke*, presets), the championship highscores of own settings, the times of karts still on the road, the number of laps, the three resets (water, border, reset key) and every way back to the road.
- [Public release](.claude/notes/mhk2-public-release.md) – how the project became public (2026-11-22 to 2026-11-26), what never goes in, the game paths in `local.json`, the fixtures, the release zip, privacy checks before a commit.
- [Notes live in the repo](.claude/notes/mhk2-notes-live-in-repo.md) – why this folder exists and how to keep it current.
- [Exe physics constants](.claude/notes/exe-physics-constants.md) – gravity, time step and frame limit traced from the exe (older note, with corrections).
- [Physics check](.claude/notes/mhk2-physics-check.md) – today's build against the original and v1.8, place by place (`phys_check.py`): the sudden loss of speed on removed side faces (1.11 to 1.14-pre464, fixed), the intended differences, 60 against 200 FPS, how to read the results; the plan for [fixed 60 steps](.claude/notes/mhk2-fixed-60-steps.md), dropped.
- [Flaky and outdated tests](.claude/notes/mhk2-flaky-tests.md) – tests that fail without a fault in the patch: what is open, the causes found so far (clicks, waits, stops by pid file), `sandbox/gameexits.log` for a game that is gone.
- [Sandbox and working tools](sandbox/README.md) – what is in `sandbox/`, how to rebuild it, the scripts, how to check new patcher code.
