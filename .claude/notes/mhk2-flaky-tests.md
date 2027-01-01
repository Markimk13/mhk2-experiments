# Flaky and outdated tests

The list of tests that fail without a fault in the patch. User, 2026-12-27: "dass wir regelmässig flaky tests
fixen sollten, ohne dass sie den normalen ablauf stören". So a session that meets one names it in its report
and goes on; the orchestrator collects them here, and a session of its own repairs them between two packages.
Remove an entry in the commit that repairs it.

An entry says: tool and check, what it saw, how often, the suspected cause.

## Flaky (fails now and then)

**Watch:** a test game that ends without a test stopping it ("game did not reach the menu" after about 3 s, "the process was gone").
Seen a few times until 2026-12-28 and never again since the exit log exists (242 starts; none in the 508 of the whole row on 2026-12-30, where only challenge_two.py closed six games on purpose). Two faults of the tools that could do
it are repaired (below), but none was caught in the act. If it comes back, `sandbox/gameexits.log` says how the game ended: stopped by
a test (7E57), by itself, or a crash with its address. Look there first, before a retry.

**Limit of a tool:** in a challenge, the game's computer driver that `e2e_race.py` gives player 1 gets stuck or drives backwards (Winter, and
others, in 3 of 3 challenges tried). Not traced further. The tool cuts the stretch there after 60 s and says so (`NOTE`), because it checks the pages.

## Outdated (fails every time, the test is behind the patch)

None known since 2026-12-28 (`jobs.py classtest`: 19 scenarios, 0 failed).

## Causes found (2026-12-28), so that new tests do not repeat them

- **A value that a test writes into the challenge drawn** (`CH_LEN`, `CH_MEDALS`) must outlive the finish: `ach_golds` drew the challenge again after a gold medal, so the next
  try had its full stretch and five test groups ended with "not finished". It puts every value back since dd5bc67 (2026-12-29).
- **A test that is no check or needs a build of its own**: `hs_version_test.py all` needs one of `build_check.sh <name> --hs-version-all`; `text_test.py` prints texts of a game that runs already.
  Games that "quit by themselves" with exit code 0 are those of `challenge_two.py` (WM_CLOSE, as the player closes the game).

- **The first simulated click of a game was lost** (`challenge_tabs`, `challenge_two mouse`, `challenge_next finish`): the game never
  initialises the buttons of its mouse object ([0x87A154]+4), it holds what lay in that memory. With bit 0 set, the button counted as held. A real
  mouse overwrites it with its first message, so players do not see it. `real_press` lets go of the button for a frame first.
  With the bit set by hand: 12 of 12 clicks lost before, 0 of 12 after.
- **`ghostlib.select` pressed twice** (`tt250`: "back in the main menu: False", then `read 0xf failed: 299`): the second try came 0.7 s after the
  first, and with a standstill in that moment it fell on the next page, on *Rennen wiederholen*. The race started again and the addresses of the
  menu were wrong; the game was alive. Now it waits until the game has read the key and has drawn five frames (`Game.pressed`, `Game.frames`).
  With a forced standstill: 2 of 2 pressed twice before, 0 of 3 after.
- **`read ... failed: 299` does not mean that the game is gone.** It also comes for a wrong address in a living game. `harness.read` says which.
- **`F.labels` built the exe again in the build folder** while another test copied it: empty or half files. It never writes the exe now, and
  `labels.json` holds the exe's hash, so its date does not matter. A build that is not from the current sources is refused ("Build it anew").
- **Stops by pid file** could hit another test's game (default `game\game.pid`, Windows gives pids again soon). A tool stops only the game it started (`H.stop_game`).
- **A test that waited for a free place held the launch mutex** (a likely cause of `challenge_week.py ach` "hung with no picture"): one with `MHK2_MAX_GAMES=3` kept
  every start back. The mutex is taken only for the start itself.
- **A single read of the selection can be -1** (0.44 % of the reads: `Navigate` clears it and sets it again in each frame while the mouse counts;
  `grey_focus held`, `challenge_driver`): `C.sel` takes a value that stays the same for 0.06 s.
- **R on the preset row** (`hotkeys_test`): the test was wrong, no value is ever lost (89 of 89 came back). *Geändert* stands right of *Standard*, and R can draw
  *Standard* itself (9 of 89); then left never meets it. The test looks on the right side now and checks both ways.
- **`mouse_pages.py ways`** opened a challenge page without its tab. It opens it by the tab now (`open_page`).

- **`stats_test.py hits`**, open: *Scharfschütze* (a ball that flew 100 m) failed in 2 of 15 runs and "kart 1's Lenkrakete gets an entry" in 1 of 15, also with
  the build before the health check. "Reaches the player's shield" failed once: perhaps the new rocket got the address of the last one (`MSL_HITOBJ`; not seen
  directly). The test clears it now, 0 of 6 since then.
- **`combos_save.py`** failed at 93Eh..: the test had no marker for the variants' names (`VNAM`, highscore entries 10 to 15) and none for the laps, so the
  patch set the defaults once and the second file differed. The lists are in use: they hold the names (`VNAME_SPANS`).

- In Japanese (`MHK2_LANG=ja`), checks that compare a text of the page with `text-ja.csv` fail: the game's memory has the packed bytes (`kana_pack`). The pictures are right.
- **A kart "held" on a slope rolled away** (`challenge_levels.hold`, `challenge_next.over`; "level 1, no medal: finished", 2026-12-28 to 30): the
  test wrote 0 into the car's velocity (+2B4h), which is only a copy, so the kart rolled freely: on level 1 37 m back and to and fro for 30 s, 5 m to
  the side. Now and then it stood off the road at the end and never reached the finish. `hold` now stops the body in the physics (`topspeed.find_pos`,
  `find_vel`). The way after the wait is steady now (level 1: 1.9 s, before 3 to 5.5 s).
- **A daily challenge with something in the way** (`challenge_times.py saved`, red on 2026-12-30 with every build): the test does not steer and drove
  into a rock on that day's stretch. It now sets the day to 2026-12-29. A test that drives today's challenge can turn red with the date alone.
- **An item placed on a driving kart is one frame behind** (`items_fall.py hits`): the Lenkrakete and the Glibberkugel nearly always missed, or hit
  another kart. `aim` keeps the other karts from being hit, `reach` lets the two hit from 20 further away.
- **The phantom of a time trial has no controller** (`items_number.py closed`): the test wrote its key through a null pointer.
- **`items_number.py ai` counted too few uses** (34 gaps in 60 s, more than 40 wanted; every gap was within 1.95 to 4.3 s): it runs until it has enough, 200 s at most.
- **An element that lies on the road takes the item of the test's own kart** (`items_number.py box`, `each`; now and then): the test repeats that box.

- **A check behind the patch**: `ach_lists_test.py levels` wanted the next level selected after the first gold; since f83e1de the level driven stays selected.
- **Checks behind the patch, 2026-12-31:** `challenge_week.py next` started a race with one Enter on the row (two since 3a3024b); `ach_lists_test.py drivers` set a new highscore, whose name page `select` refuses since 7584846 (slower times now).
- **A script that imports `ghosttest` holds its game folder until it ends.** A wrapper that prepares a folder and then starts the test as a child waits for itself (an hour lost, 2026-12-31): prepare in a process that ends, or run the test in the same one (`runpy`).
- **The grid read 0.3 s after the start** (`karts_champ.py`, `route_champ.py`): two karts side by side had already changed places, `km_order` was right.
  Two neighbours swapped are a note now, no problem.
- **A page built anew every frame has no list of items for a moment** (`grey_focus.py locked`, "read 0x174 failed: 299", 1 of 6): `spot` reads again.
- **`ai_race.py` without `--karts` and `--chars-on` did not start** ("No module named 'patch_200cc'", since 95238a7): the path is set at the top now.
- **`E2E_PLANNERS` forgotten** (`items_fall.py`): every run stops at the start with an AssertionError in `write`. Not flaky, the call is wrong.
- **A failed check could end with exit code 0** (2026-12-31): 40 scripts printed `FAIL` and ended with 0. They end with 1 now (dea86aa).
  `repeat_test.py` always counted the FAIL lines too; a watcher that looks only at "rc" did not see them. Without any verdict, always 0,
  to be read or looked at: `finish_line.py`, `finish_test.py` ("order or time wrong: N"), `items_hit.py` ("NO HIT", "no item"), `hole_box_test.py`,
  `page_tour.py`, `logo_look.py`, `result_look.py`, `result_class_look.py`, `trophy_look.py`.
- **`zufall_test.py`, "figl race with Rempler: the sizes"**: the stored size of a driver has the strength in its second byte. Only red when
  *Zufall* draws Rempler, so now and then. Both are compared on their own now.
- **`ghosttest.py stock`** needs the phantom that `main` leaves; another scenario in between restores the fixtures. The script now runs it right
  behind `main`. **`ghosttest.py version`** did not switch *V1.1-Daten* on. `jobs.py` runs neither of the two, so nobody saw it.
- **`driver_trial.py imported`** made a new highscore on Winter; `select` refuses the name page since 7584846. Slower times now.
- **`driver_trial.py many`, the memory** (a038cbd): red in 2 of 5 runs at 0.5 MB a race. Each race there has a second try, so two starts, and the
  game itself takes about 0.3 MB a start with or without phantoms. The limit is 1.0 for both now; handles stay at about 890.
- **Builds for the challenge tests** must come from the working tree's patcher (an export without git has another version text: "its addresses are not
  known"), and `challenge_gaps.py` and `hs_version_test.py` want the patcher's output as `build.log` beside the exe.
- **`setup_sandbox.py --help`** has no help: it runs the whole setup.
- **`phantom_two.py timing`, phantom 2 after a restart**: one frame late (0.0167 s) is right, measured as 0.0193 to 0.0208 s, limit was 0.02. Now 0.025
  (two frames: 0.033).
- **`combos_save.py --old`** left *Größe / Treffer / Dauer* of all items in the old save but took the variants' marker out; the patch then clears the whole
  block, rightly. Taken out as well now.
- **`items_fall.py hits`**: 2 of 3 runs again without a computer kart's Glibberkugel, "0 wrong" in all.
- **`items_hit.py ball`**, open: `PU_TAB` has no ball of a computer kart any more ("no item ball"), and a throw without that check misses mostly.
  `variants_race.py` and `items_fall.py` measure the Glibberkugel.
- **A test in an exported tree** (`git archive`): `stats_test.py boxes` needs `sandbox/work/l01..l08`, `hs_version_test.py` a `build.log` beside the build.
- `language_test.py pages_*`: the page of two players shows "1124859904 : 1123024896" and seed 0, because the test opens it without a round. No fault.
- `old_save_open.py`: `challenge_flow.press` does nothing on the main menu; use `g.page(P.PAGE_MODE)`. The real Enter there: `load_input_test.py`.
- A waiting shell must not wait for text in a log that can stay empty (`phys_check.py run` prints nothing): two of mine waited for each other for 2 h 40 min.

`items_fall.py hits`, open: in 4 of 7 runs on 2026-12-30 a computer kart's case never came (mostly the Glibberkugel) before the 170 s (`FALL_SECS`) were over; "0 wrong" in all 7.
`hud_look.py --track`, open: it drives on Fabrik whatever the number (1, 3, 4 and 6 tried, 2026-12-30). For picture 16 it needs `--seconds 2.5` (at 4 s the kart hits a pillar).

Still not a pass or fail test: `items_fall.py hitsfall` and `hitsown` often miss cases (before and after this repair), "wrong" is what counts there.
