# Moorhuhn Kart 2 – patch project

Loaded at the start of every Claude session in this repository. Details are in the linked
notes; read the ones the task touches. This repository is **public**.

## What is where

| Path | Content |
| --- | --- |
| `tools/patch_200cc.py`, `tools/mhk2patch/` | The patcher. Builds a patched `MHK2-XXL.exe` and `text-20.csv` from the original exe, with every feature of the patch (the list: `README.md`). Pure Python, no dependencies. `patch_200cc.py` is the command line; the code is the package `mhk2patch`, one module per part: the constants in `consts/`, the new code in `payload/` (one module per feature, called in order by `build_payload`), texts, patch sites, the exe file. The map is `tools/mhk2patch/__init__.py`; how to work in it: [.claude/rules/patcher.md](.claude/rules/patcher.md). |
| `tests/` | Unit tests of the patcher, no game run needed: `py -m unittest discover -s tests` (about a second). Run them after every patcher change; the build tests need the original exe from `local.json` and are skipped without it. |
| `tools/make_release.py` | Builds the release zips (German and English texts) into `dist/`. |
| `tools/race_recorder.py`, `race_recorder.pyw`, `procaudio.py` | The race recorder for players (in the release zip and the deployed game folders: `recordings/`, where it records into its own folder): data, video, sound of the running game, read only; the `.pyw` is its window, built from `SETTINGS` in `race_recorder.py`. Docs: `docs/recording.md`. |
| `README.md`, `docs/`, `CHANGELOG.md` | Documentation of the patch: `README.md` is the overview, `docs/` the details for players and developers, `CHANGELOG.md` one section per release. Structure and style: skill [public-docs](.claude/skills/public-docs/SKILL.md). |
| `TODO.md` | Technical details of the open points; the points themselves are GitHub issues of this repository (see [Public release](.claude/notes/mhk2-public-release.md)). |
| `screenshots/` | Pictures used by the README. |
| `.claude/` | Claude's notes (`notes/`), rules for parts of the project (`rules/`), skills (`skills/`) and the sandbox (`sandbox/`: test tools and fixtures in git; the game copy, disassembly, builds and test results there are ignored by git), see [.claude/README.md](.claude/README.md). |
| `.githooks/` | Git hooks: `post-commit` copies each build on `main` into the user's games. On once per clone: `py .claude\sandbox\tools\deploy_build.py --install`. |
| `output/`, `dist/` | Generated (patcher output, release zips); ignored by git. |

No game files are in this repository. `.claude/sandbox/local.json` (ignored by git) names the
original exe and the game data on this PC; `.claude/sandbox/tools/paths.py` reads it. On the
user's PC those files sit in `mhk2-originals/` (ignored by git), a copy taken from their game
folders; the game folders themselves hold real records and phantoms.

The manager program (`mhk2_manager`, github.com/Markimk13/mhk2_manager) is the user's own tool.

## Rules

- Never change the user's game folders or `mhk2-originals/`: the game folders are real installs
  with real records. Test in the sandbox, `.claude/sandbox/game` (a copy that git ignores;
  `py .claude\sandbox\tools\setup_sandbox.py` rebuilds it). One exception the user set up: the
  post-commit hook (`.githooks/post-commit` -> `.claude/sandbox/tools/deploy_build.py`) copies each new build on `main` into
  the game folders that `local.json` names under `"deploy"` (exe and `text-20.csv` only). Never
  run that script or the hook by hand (`git hook run` included); a commit on `main` runs it.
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
  only game-derived files in git are the test fixtures (the game's original phantoms and a
  save). Check screenshots for player names. See [Public release](.claude/notes/mhk2-public-release.md).
- The user works on this PC while tests run. A test may not take the keyboard focus, send keys
  or move the mouse. Start test games only through the sandbox tools (`gameslot.spawn`): up to
  three test games at once, each in its own game folder, never while the user's real game runs.
  Stop only processes you started. How: skill [game-test](.claude/skills/game-test/SKILL.md).
- Nothing that can record or read along outside this project (keys, mouse, screen, windows, other
  programs, system-wide) without an explicit yes from the user before it starts. The question says what
  is read, for how long and where it is stored, so the user can keep sensitive things away meanwhile.
  This also holds for read-only tools and for watching the user's real game.
- The game is the German version: texts are German, text files are cp1252.
- Patcher conventions and the menu layout: [.claude/rules/patcher.md](.claude/rules/patcher.md),
  loaded when a session works on the patcher.
- Knowledge about this project belongs in `.claude/notes/` (plus a line below), not in
  Claude's private memory, and reusable helper scripts in `.claude/sandbox/tools/`. Working
  files (builds to check, test results, pictures) go into `.claude/sandbox/` too, not into a
  temp folder; what can be rebuilt is ignored by git.
- Write GitHub issues, PR descriptions and docs in the style of
  [.claude/writing-style.md](.claude/writing-style.md). Read it before you
  write one. For `README.md`, `CHANGELOG.md` and `docs/*.md`, use the skill
  [public-docs](.claude/skills/public-docs/SKILL.md): which reader each text is for, where it
  goes, the structure of each file.

## Notes

- [User context](.claude/notes/mhk2-user-context.md) – who the user is in this project: author of mhk2_manager, serious time trial player; new features go into the patch, never into the manager.
- [Unattended test recipe](.claude/notes/mhk2-windowed-test-recipe.md) – how to run the real game in a window without keyboard, focus or mouse, and the addresses that makes possible.
- [FPS physics root cause](.claude/notes/mhk2-fps-physics-root-cause.md) – why the game drives differently at 200 FPS (suspension stiffness follows the physics step) and how the switch fixes it.
- [Phantom karts and the manager](.claude/notes/mhk2-phantom-and-manager-internals.md) – phantom file format, how the game loads, blocks and imports ghosts, the replay in step with its run (1.14: the spline one frame late, the run-on across the line, `phantom_timing.py`), mhk2_manager's file formats and checksum, hook addresses.
- [Power-ups and class factors](.claude/notes/mhk2-powerups-and-class-factors.md) – how the siren and the power can work, measured top speeds, class factors that match them, the single-instance lock and how test builds skip it.
- [Kart parameters](.claude/notes/mhk2-kart-parameters.md) – the values in karts.txt and where they sit in the Car object, how the characters differ, what a class changes, the downforce and drag code, measured standing starts, the kart size (#41 point 4: the model frames, the physics scaled with the size (geometry, springs, mass, inertia, drag, steering lock, items, shield, siren, shadow and the computer karts' dodge box) and the camera, `kart_size_test.py`, `size_start.py`, `size_steer.py`, `size_items.py`, `size_items2.py`, `size_probe.py`), *Stärke* (the mass apart from the size, `km_str`, `strength_test.py`, #41).
- [Engine classes](.claude/notes/mhk2-engine-classes.md) – every place in the exe that depends on the number of classes, the slots and text ids the added classes use, the unlock chain (the tuning class after Meisterschaft 2 in 250 cc), the switch *Alles freigeschaltet* (1.10), the highscore lists and phantoms per preset, the browser's class row (1.13, #7), the version in each highscore and grey old entries (1.13), the championship lists of own *Gegner* settings (`ch_custom`, #41), how to test it.
- [Tuning class](.claude/notes/mhk2-tuning-class.md) – the sixth class: its values, the pick and edit pages (1.13), the preset *Maximale Energie* and the PE20 renumbering, *Hetzjagd* → *300 cc* (1.13), the rules against downforce blow-ups, presets and own slots, the 1.6 → 1.7 save conversion, the *Am Limit* and *Top speed* fits; *Gegner* left the class in 1.10; *Runterfall-Zeit* left the class (1.14, now three rows of *Gegner*).
- [Computer kart AI](.claude/notes/mhk2-computer-kart-ai.md) – how the opponents are held back (throttle cap, random strength, rubber band), the 200 cc / 250 cc catch-up, the learned driver of *Verbesserte Gegner* (1.10), the top speed above 100 % (#15), the throttle sense against wheelies and flips (1.13, `ai_thr`), item boxes for the improved karts (1.14, `box_aim`, `hole_box_test.py`), the race pace per character and what *Tempo* changes of it (`char_pace.py`, #41), *Gleich schnell* computed per class and tuning at the race start (`chars_equal`, `km_eqt`).
- [Tracks and championships](.claude/notes/mhk2-tracks-and-championships.md) – tracks and championships from text ids, the track files and the archive format, lap counting (#34), the Insel bridges and hard hits (#32, `hide_faces.asm`, `hit_tris.py`, the downforce cap test on *Maximale Energie*, the reset walls of V1.1 at the bridges, `reset_walls.py`), the water and the catch plane under the road on Sumpf and Ägypten (`payload/water.py`, `water_test.py`, `road_gaps.py`), track variants (reverse, mirror, amplified, distorted) as files or as a setting applied at load (1.15 idea, setting preferred), the plan.
- [Challenges](.claude/notes/mhk2-challenges.md) – the challenges of issue #35: the stretch race, the draw and its Python mirror, the settings swap, the daily phantom, the medals and their tools, the draw versions, the six-digit seeds (1.14, the draw as built, `ch_mix`, `push_seed`, `challenge_seeds.py`: all 800000 seeds in the game against Python), the preset and the driver as the player's choice (1.14, `CH_PICK`, `CH_PRESET`, one entry = seed + preset, the phantom's driver `CH_BESTCHAR`, no medals until `CH_PACE_PRESET` is filled, `challenge_presets.py`), the tab row *Täglich* | *Zufall* | *Gespeicherte* (1.14, `ch_tabs`, `tab_side`, `challenge_tabs.py`) and its four buttons in the same places, kept by Q / E (`ch_keep`), the pictures of the track and the driver (1.14, `ch_pics`, `challenge_pics.py`), the times top right without the lap, with the next medal (1.14, `ch_hudlap`, `ch_next_medal`, `challenge_times.py`), Enter on the active tab as down and how a click differs from a key (1.14, `ch_tab_key`), tests.
- [Items](.claude/notes/mhk2-items.md) – issue #43: every item value (karts.txt [PowerUpInfo] in GameSettings, immediates, shared constants), the box respawn (3 s, GS+24h), the item draw (fn 0x437BE0), the hit (car+268h per kind: 1 s hold, the X-Feld's 2 s damping; the 3 s spin), the element objects and how long they stay (placed items until hit, in a growing vector, no physics slot), the HUD icon, the plan; built in 1.14 (point 2): the page *Items* (*Neue Box*, *Spezial-Items*), the special flag per kart and per element (factor, owner), the GameSettings copy x3, the look x3 (the model's scale +2Ch), the owner's stock reach, the gold tile behind the icon, since 77adb8e a 1.5x icon on a steady gold frame, since af3f74f with a gold layer of 20 % over it (`items_probe.py`, `items_special.py`, `items_page_look.py`, `items_custom.py`), its line on the championship page and the pause page (`items_text`, `items_pause_look.py`), the Wurfloch's drawn disc as its hit (a ProjectedTexture, 0.95 x the size, flat) and its drop outside the disc (`holeedge`, `holedrop`, `disc_ratio.py`); point 3: *Pro Item*, the list of entries and the grid per item (shares, *Spezial*, five strengths), the game's re-read of [PowerUpInfo] after the race start (GS_READ_END), the hit time per kind (`items_peritem.py`, `items_peritem_look.py`), *Treffer* as the length of the hit's own animation, per character (km_hitleft, `spin_step`, `hole_step`, `items_hit.py`), *Dauer* in seconds (hundredths in the cells, `ITM6`, *Alle Items* in %) and the range of *Treffer*'s 100 % in its explanation (`hit_range`, `items_secs_look.py`, `items_secs_save.py`); the grid's follow-up: the slim grid (*Anteil* with %, *Spezial*, a button *Stärken*), the page of strengths per item (2Bh, ITEMX_SEL) and *Alle Items* (`items_gridc_look.py`); point 4: *Liegezeit* (the birth at +8, the update hooks, delete like a hit, the Wurfloch's close, ITM4), 50 karts with many items, the crash with many Glibberkugeln and its fix (the body table of the physics world, 131 slots since the reserve (104 in the game), the slots per track, `ball_room` and its reserve: the oldest ball bursts the game's way; `items_life.py`, `body_slots.py`, `items_life_look.py`); point 5: *Zufall* in the three preset lists (tuning, *Fahrer*, *Items*: `random_preset`, `zufall_test.py`); eight own slots in the lists of *Fahrer* and *Items* as on the tuning page (`list_slots.py`, entries 20h.., `LOT8`, the old *Eigene* as slot 1, names wider than a column smaller, `own_slots.py`; large items: the owner's grace, the drawn and the hitting size, the matrix of all settings (`item_matrix.py`), a set-back kart's landing (`land_air`)); the column *Fallen* with four presets of only placed items (entries 8..11, `items_presets.py`); the variants in place of the special items (1.14-pre141: up to five per item, chance, HUD mark, all strengths up to 1200 %; `payload/variants.py`, `variants_page.py`, page 2Eh, `VARI`, `km_var`, `hit_var`; the table with a row per variant, shares and the icon as a picture since 1.14-pre185; `variants_race.py`, `variants_page.py`, `variants_save.py`, `variants_shares_save.py`, `menu_pics.py`; their names, 1.14-pre202, *Normal* too since pre213, `VNAM`, `vname_item`, `vname0_item`, `variants_names.py`); the Lenkrakete's *Tempo* and its size from *Reichweite* (1.14-pre220: the 37th cell, `ITM8`, `ITML_MORE`, `rocket_step`, `rocket_race.py`); the combinations of all settings (`combos_*.py`: random races, saves, clicks), the reset plane and the X-Feld's flag during a longer fall or hit (`border_drop`, `xfield_flag`).
- [Menu extras](.claude/notes/mhk2-menu-extras.md) – the update check, stats and achievements (1.12; the 1.13 list of 36, Geschenkesammler's item box groups), power-up hits, two-column pages, button clicks, the free runtime memory at 0x885000, the 2P audit, the debug display (`--debug-hud`), the robustness run of 2026-12-04 (crash spikes in the top speed), the hidden tuning achievements and the highscore music fix (1.13), faster items above 150 cc (#42, `item_speed.py`), the Wurfloch with the thrower's speed and its forward push ×2 (1.14, `HOLE_FWD_K`, `hole_throw.py`), no key press or click from the loading (1.13, `load_input_test.py`), the game starting the race recorder (1.14, `rec_with_game_test.py`), the recorder's pause while tabbed out (also the Windows key) and race time to video time, a new file when the capture gets stuck (1.14, `shifts`, `rec_pause_test.py`, `rec_tab_test.py`, `rec_restore_test.py`), the cheer of an achievement (1.14, #41 point 5: the shout; `C??_win` is silent, `cheer_test.py`), the achievements of *Gegner* (1.14, #41 point 6: *Hundert gegen 49*, *Kopf an Kopf* in place of *Tempo 200 %* with the reset `ACH5`, *Profis*, *David gegen Goliath*; `gegner_ach_test.py`), the four tabs *Tuning* | *Gegner* | *Items* | *Strecke* in place of the page *Erweitert*, with *Zufall* and *Standardwerte* per tab (1.14, `payload/tabs.py`, `payload/advanced.py`, `erw_page.py`), the tables' cursor and faster values (1.14, `payload/grid.py`, `grid_test.py`), pictures on a page of the menu (1.14, `payload/pics.py`: `pic_tex`, `pic_draw`, the drivers' and tracks' files), every page with the mouse, Q / E for the tabs, R and Entf for a random or default value (1.14, `payload/hotkeys.py`, `hotkeys_test.py`), the arrow keys in their direction (1.14, `mouse_pages.py`) and the plan for the simpler menus.
- [Walkthrough](.claude/notes/mhk2-walkthrough.md) – the settings open step by step by winning championships (1.14): the state (`TOUR`), `tour_open` and who must ask it (a new setting too), the page in place of the main menu, the three steps of the tuning class, the variants of the items as the last step (`TOUR_VARS`), old saves, test saves with the walkthrough complete (`restore(tour=True)`), `tour_test.py`.
- [More opponents](.claude/notes/mhk2-more-opponents.md) – issue #16: the row *Karts* of *Gegner* (7..50, 1.14) and *Startplatz* (players at the back of the grid), the arrays of 7 karts in the game parameters and race state, the championship of all karts (grid, points tables, result pages with paging), the achievements' arrays, the per-kart texture swap (CART_sheet%d), how copy groups could get themes, a grid across the start line (progress `lap_prog`, the stuck start animation `anim_busy`, 1.14), characters on / off in the column *An* of *Fahrer* (`km_char`, `chars_list`, #41), the list of *Fahrer* with its presets and details page (`chars_choose`, `chars_edit`, `CHARS_PRESET_VALUE`, `figl_test.py`, #41), the championship highscores of own settings (#41), the column *Größe* and the row *Du* (`km_size`, #41 point 4), the column *Stärke* (packed into the dword of *Größe*, `strength_look.py`, #41), the times of the karts still on the road at the race end (`finish_times`, `finish_test.py`), the number of laps (1.14, `payload/laps.py`, `km_lap0`, `laps_race.py`, `laps_ach.py`), the three resets (water, border, reset key: `RESET_VALUES`, `km_reset`, `key_reset`, `resets_look.py`, `resets_race.py`, every way back to the road, what ended a fall early: `combos_early.py`, #41).
- [Public release](.claude/notes/mhk2-public-release.md) – how the project became public (2026-11-22 to 2026-11-26), what never goes in, the game paths in `local.json`, the fixtures, the release zips (German / English texts), privacy checks before a commit.
- [Notes live in the repo](.claude/notes/mhk2-notes-live-in-repo.md) – why this folder exists and how to keep it current.
- [Exe physics constants](.claude/notes/exe-physics-constants.md) – gravity, time step and frame limit traced from the exe (older note, with corrections).
- [Sandbox and working tools](.claude/README.md) – what is in `.claude/sandbox/`, how to rebuild it, the scripts, how to check new patcher code.
