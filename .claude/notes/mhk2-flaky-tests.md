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

## Outdated (fails every time, the test is behind the patch)

- **`classtest.py`**, 6 checks: the line with the tuning values now leaves out the values at their default
  ("Standardwerte"), the checks still expect all of them: tuning page, cursor on the presets, own preset, *Geändert*,
  pause page 0Bh, "the last line is 'Gegner'" (seen 2026-12-27, both with three and with six games).
