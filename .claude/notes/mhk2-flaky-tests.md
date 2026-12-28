# Flaky and outdated tests

The list of tests that fail without a fault in the patch. User, 2026-12-27: "dass wir regelmässig flaky tests
fixen sollten, ohne dass sie den normalen ablauf stören". So a session that meets one names it in its report
and goes on; the orchestrator collects them here, and a session of its own repairs them between two packages.
Remove an entry in the commit that repairs it.

An entry says: tool and check, what it saw, how often, the suspected cause.

## Flaky (fails now and then)

- **A test game quits at its start** ("game did not reach the menu" after about 3 s; also `SystemExit`): seen in
  several tools, among them `tune:fast and light` in `jobs.py` (1 of 15 with six games, 2026-12-27), once in package 4,
  once in `challenge_next.py saved` (entry 2 -> 3, there in a running game). Windows logs no crash. Cause unknown;
  it could be a real fault of the game or of the patch, so find the cause before a retry hides it.
- **`hotkeys_test.py`, R on the preset row of *Fahrer* or *Items***: left afterwards sometimes does not bring back the
  own values. Twice in one run on 2026-12-26 (package "one layout", eaf8f05), clean in the second run with the same build. Told
  to the user that night, 0:28, as open: not clear whether the game or the test is at fault. If it is the game, the player's own
  values are lost for the page, so look at this one early.
- **`classtest.py tt250`**: "back in the main menu: False", then `read 0xf failed: 299` (the process was gone).
  Once with three games, 2026-12-27; two runs without it.
- **`challenge_driver.py`**, a mouse check on *Zufall*: once, then two good runs (2026-12-27).

- **`challenge_tabs.py`**, "a click on Gespeicherte: the list page": stayed on page 22h, once of two runs (package 5); again once of three runs (package 6b).
- **`challenge_next.py finish`**, "level 2 -> 3 by a click": the click started no race, once of three runs (package 6c); the parts after it are missing then, so repeat them.
- **Any test**: do not change the patcher's sources while test games run. The tools take the addresses (`F.labels`) from the current sources, not from the build, so checks fail that have no fault (package 6b).
- **Any test**: `labels.json` of a build folder counts as fresh by its date. `cp -r` gives the copy a new date, so a stale one is taken and the game can crash
  (`challenge_two.py rule`, four times, package 7). Copy with `cp -rp`, or delete it after a build.
- **The test game is gone in the middle** (like the first entry, no crash in the Windows log): `challenge_next.py finish` while the next race loaded, once of four runs,
  and `challenge_traps.py second` at the result pages, once (both package 7, 2026-12-28).
- **`challenge_two.py mouse`**, "the mouse on an offer, a click": the offer was not taken, once of three runs (package 5).
- **`grey_focus.py held`**, "level: a click on it": the mouse on *Gespeichert* selected nothing (-1), once of two runs with six games (package 10).
- **`challenge_week.py ach`**: hung once at the start with no picture for 5 minutes and was stopped, then three good runs (package 10). Cause unknown.
- **`e2e_race.py`** with a challenge: the game's computer driver stays stuck on Winter at about 0.91 of the lap, on *Täglich* (28.12.2026) and on *Zufall* 341720 alike (package 10). The tool, not the patch: try another seed.
- **`mouse_pages.py <out> ways 30`**, "Level (30h): every arrow key goes that way": `(13, 'down', 15)`, every time (package 5). Not the game: with real key presses down
  from every tab goes to *Fahrer*. The tool opens the page directly, without choosing its tab, and forces the selection onto a tab that is not open.

## Outdated (fails every time, the test is behind the patch)

- **`classtest.py`**, 6 checks: the line with the tuning values now leaves out the values at their default
  ("Standardwerte"), the checks still expect all of them: tuning page, cursor on the presets, own preset, *Geändert*,
  pause page 0Bh, "the last line is 'Gegner'" (seen 2026-12-27, both with three and with six games).
