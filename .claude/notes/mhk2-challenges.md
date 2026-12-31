---
name: mhk2-challenges
description: "Challenges (issue #35, built 2026-11-27): the menu page, the draw, the daily best and phantom, the settings swap and its traps; the idea of async challenges (a seed gives a ~20 s stretch of a track, tuning values and character; players send each other the seed and their phantom; a daily seed from the date) and what the exe offers for it (a moved start tested, works without exe change): where the race-start grid is placed, how a finish on path progress could replace the lap count, why segment phantoms need no change; tools datpack.py and startpos_test.py"
---

## The idea (user, 2026-11-26/27; GitHub issue #35 "Daily challenge")

Online races came up first. The user prefers **async races** (like the BikeRace multiplayer) to live
ghosts: a **seed** picks a time trial track, a random start, an end 30..70 % of the track later
(about 20 s), random but challenging tuning values and a random character. A player sends the seed
and their phantom to another player as a challenge. A **daily seed** from the date gives a daily
challenge (#35, the offline part); only a global ranking of it needs online storage (a free serverless tier would do; the
server cannot replay a phantom, so a ranking rests on trust). Everything goes into the patch
(see [[mhk2-user-context]]).

My suggestions so far, not decided: measure the length in expected seconds, not in share of the track;
draw tuning values below the *Am Limit* line and inside the downforce rules ([[mhk2-tuning-class]]);
force the 60 FPS physics switch ([[mhk2-fps-physics-root-cause]]) and store patch and data version
(V1.0 / V1.1 collision borders differ) in the challenge; give the seed generator a version.

## What the exe offers (traced 2026-11-27 from the original exe)

- **Path progress** car+224h is a fraction 0..1 of the track's path; the lap logic is in
  [[mhk2-tracks-and-championships]] (wraps car+230h, start box). Path length: fn 0x4437F0 with
  ecx = TrackPath = [[0x5E8520]+1Ch].
- **The grid** (race-state init, fn 0x4061E0): at 0x40647C it reads `start spline offset` from
  LevelSettings+50h (singleton [0x5E852C], getter 0x401940; objects.txt's serializer writes it at
  0x41A058). For every kart i (cars in [0x5E8520]+10h, in championships in their grid order) it sets
  car+224h = offset - 3 * i / path length (0x4065B6..0x4065D6) and sends the car the message
  `"start left"` (even i) or `"start right"` (odd i), which places it on the path. So **one float
  moves the whole grid anywhere on the track**, facing along the path. Patch options: replace
  `mov eax,[eax+50h]` at 0x406481 with the challenge's start, or write LevelSettings+50h after the
  level is loaded and before this init.
- **A reset to any path position**: 0x406EA0..0x406F15, behind a check of `"lap"` (fn 0x45F350, likely
  a debug key or console command; not traced), sets car+230h = laps + 1, car+224h = offset - 0.01
  and sends `"reset car"`. The same message works for any progress value.
- **Race end**: 0x406B5A `cmp dword ptr [esi+264h],3` / `jl 0x406DD8` (13 bytes) in the race update
  fn 0x4067B0, inside the loop over all cars with car state [car+2D0h] == 2. A finish on progress
  would replace this test: done = car+230h + frac(car+224h + s) - frac(start + s) >= length
  (s = 0.5 on Sumpf, see the lap note). The finish code after it (phantom save, times, result
  pages) then runs as for a lap finish. Not built; records and phantom slots of a challenge must
  stay apart from the normal time trial ones.
- **Phantoms**: the recording ("phantom record", sample "car" every 0.2 s, 0x432AB3) runs while the
  car state is 2, from race start, in world positions ([[mhk2-phantom-internals]]). A
  segment phantom therefore needs no change; the header would carry the seed so that a ghost plays
  only in its own challenge.

## Showing the finish (user, 2026-11-27: the lap text and the minimap together, metres not percent)

Plan: "Runde 1/3" becomes "Noch 340 m"; the minimap shows the challenge stretch bright, the rest
dim, plus a mark at the finish. No world marker for now (the start line is painted into the ground
texture `Boden_Start_UV` of level.bsp; there is no object to move).

- **Lap text**: Hud::Draw (fn 0x418EF0) 0x419073..0x41909C: text 100 ("Runde %d/3") via 0x401710 /
  0x490C70, lap number = [Hud+20h+4*[Hud+4]] + 1, formatted by 0x4946D0 / 0x494EB0, drawn at
  0x4190EF (x 100, since 1.14 x 126: `HUD_TEXT_X`; y 20, scaled). The patch's speed line hooks 0x41920D (`HUD_SPEED_HOOK` in the
  patcher) and draws with `HUD_DRAW_TEXT` 0x490820; a challenge branch swaps text id and number at
  the lap text the same way. Text 102 at 0x419212 is the next line: *Zeit*, first of the times top right.
  **Trap: one x for both sides.** Hud::Draw keeps the x of the lap line at [esp+20h] and uses it again for the times top right:
  0x4193BA, x of a time = the screen's width - it. `hud_x` moved it to 126 (e700fe6), so all times stood 26 units too far left and ran into
  "Best Time". Since ada111a `hud_speed` writes the game's 100 back when the three lines are drawn (test_hud_times_keep_their_place).
- **Metres**: path length = (length of the left + right edge spline) / 2, fn 0x4437F0 (ecx =
  TrackPath [[0x5E8520]+1Ch], spline length 0x493EC0). Progress is not exactly arc length, but in
  the three test runs the kart covered 1950..2250 units per unit of progress where it drove clean
  (track 1, path about 2220 units by the edge polylines). So metres left = (finish - progress) *
  path length, 1 unit = 1 m (the HUD's km/h is units/s * 3.6). Off by about +-10 % locally, fine
  for a countdown.
- **Minimap** = Hud::DisplayTrack fn 0x418790. Built once (flag Hud+ECh): the road edges of the path
  (left [path+6Ch], right [path+7Ch], 12-byte points), each pair pulled towards the middle, scaled to
  the bounding box (0x5C3C88..0x5C3C94), into Hud+90h; Hud+A0h (vector begin Hud+A4h) holds 2n+2
  screen vertices of 28 bytes (RwIm2DVertex: x, y, z, rhw, colour, u, v). Every frame
  (0x418B90..0x418C35) vertex k gets x, y, u = k & 1, v = (k / 2) / n and **colour 0xFFC0C0C0
  (ARGB) at 0x418C28** (`mov dword ptr [ecx+eax-0Ch],0FFC0C0C0h`, 8 bytes; ebx = k + 1 there,
  [esp+10h] = k / 2, edi = 2n); texture trackline.png (Hud+C0h); render states 0x0A = 5, 0x0B = 6
  (alpha blending on); drawn as a triangle strip (type 4) by [[0x87CB40]+30h]. A challenge hook at
  0x418C28 colours path point k / 2 by whether (k / 2) / n lies in the stretch (assumes progress ~
  point index / n; check on screen).
- **Kart dots**: list Hud+B4h..B8h, 16 bytes per entry (position at +0, icon index at +0Ch); icon
  cell = trackIcons.png (Hud+C4h, 64x64, a 4x4 atlas of 16 px cells: 0 red, 1 blue, 2 green, the
  rest empty), drawn 12 px wide (scaled) at 0x418E45..0x418EA4 with the RGBA tint pushed at
  0x418E4A..0x418E59 (all 1.0). A finish mark = one more icon at the finish point's path position,
  tinted (for example white or yellow), with no new picture; a checkered flag would need a changed
  trackIcons.png in an archive, which the release does not ship yet.

## First build (2026-11-27, patcher `CH_*`, test tool `challenge_test.py`)

- Runtime block `CH_DATA` = 0x885100 (the free, writable rest of the `_rwdseg` page; .data ends at
  0x884D04 and its free tail 0x884D04..0x884FFF is used by the test builds' slots): active, start,
  length, done, last progress, finish band low / high. For now a test tool writes active, start and
  length before the race; no menu, no seed yet. Off (0) = the stock game.
- Five hooks: grid (0x406481, the start instead of `start spline offset`; resets done / last and
  computes the band), finish (0x406B5A: car 0 sums its progress steps, each wrapped into
  -0.5..0.5, and finishes at `length`; other cars never finish), lap text id (0x419078, text 105
  "Noch %d m" / "%d m to go"), lap number (0x419094, (length - done) * path length via 0x4437F0),
  minimap vertex colour (0x418C28: rest 0x60C0C0C0, stretch 0xFFFFD040, finish band +-0.008 white;
  not red or green, because the kart dots are red, blue and green).
- dumpbin check: 0 mismatches. Under Git Bash dumpbin exits 157; run it from PowerShell.
- Results on track 1, 150 cc, full throttle without steering: start 0.985 length 0.05 (across the
  wrap at 0) finished at 4.38 s with done 0.0499; start 0.25 length 0.03 at 3.46 s. The HUD counted
  down ("Noch 102 m" ... "Noch 0 m"), then the game showed its finish camera. Start 0.5 length 0.4
  showed "Noch 866 m" (path about 2200 units) and the stretch in colour on the minimap.
- **A challenge finish wrote the normal record and phantom** (first build): the 4.4 s run became
  the 150 cc record of track 1 and the patch made it `phantom-3-01.mhk2`; the next run showed that
  ghost as a red, see-through band on the road. **Fixed** (second commit): `ch_top5` answers "no"
  for both calls of the top-five check 0x412A90 (0x421A2F, 0x422398), so "Weiter" leads to the
  result list (0Fh), not to the name entry; `phantom_promote` copies nothing in a challenge; both
  ghost loads (race start 0x409B44, restart 0x407304) format the file name again as an empty
  string, so no phantom loads (gp+54h stays 0). Tested: record and phantom file unchanged.
  Restore after tests that finish: `fixtures\settings.dat`, `fixtures\Phantom\`.
- Pictures with three games open catch whatever window is on top (the capture takes the screen
  area); take pictures with one game at a time.
- Short stretches are only a few path points on the minimap: 0.03 of track 1 is about 4 points.

## The menu and the daily challenge (2026-11-27, third commit; player page docs/challenges.md)

User's spec: a third button under *Ein Spieler*; on its page *Zufall* and *Täglich* show the draw
and (only *Täglich*) the best time of the day; *Weiter* races against the best-time ghost (only
*Täglich*); a phantom only for *Täglich*, one per day. Built as follows (patcher `CH_*`,
`mode_*`, `ch_*`):
- **Page 4** is built by the game from a table (texts 281..287, kinds 0 label / 1 button, y 160,
  220, 260, 340, 400, 440, 520). `mode_build` (page_build dispatch) turns item 3, the label "Zwei
  Spieler" (never selected), into a button (kind 1, y 300, text 150) and appends the label again
  (y 350). The game's item numbers stay; `mode_update` catches "select" on item 3, all else goes
  to the game's handler 0x41D400. Up / down steps by item number, so 1 -> 2 -> 3 -> 4 is right.
- **Page 22h** (`ch_build` / `ch_update`): items 0 Zufall, 1 Täglich, 2 Weiter, 3 Zurück, then the
  labels (track + metres + start + driver; the tuning values with `values_text_id` /
  `top_text` like the pause page; daily: best time via 0x411FA0 "mm:ss:hh" or "noch keine Zeit").
  Test builds route `tune_pressed` to MENU_INJ, so tests press keys on both pages.
- **The draw** (up to 1.14-pre; now see "Six-digit seeds" at the end) (`ch_draw`, Python mirror `challenge_draw()`): xorshift32; track % 8, start % 1000
  per mille, metres 1000 + % 601 -> share of `CH_PATHS` (measured: 2222, 1799, 2860, 3401, 1260,
  2641, 2906, 2435), kept in 0.3..0.7; character % 7; set % 64 of `challenge_sets()` (random grid
  values, gravity 50..200, kept when `tune_limit` level >= 1). Seeds: GetTickCount (IAT
  0x59514C) through MurmurHash3's fmix32 (since 1.12-pre22; before, the seed was the tick count
  itself and two draws in a row differed by the milliseconds between them, user 2026-12-01;
  Python mirror `challenge_random_seed`, a bijection, so every seed stays reachable); daily: day = FILETIME / 864e9 (GetSystemTimeAsFileTime, IAT 0x59511C, UTC) * 9E3779B1h
  xor 5EED35h.
- **Settings swap** (`CH_SWAP`: gp+10h class, 1Ch mode, 20h track, 4Ch switch dword, 58h
  character, the eight TUNE_VALUES; saved at CH_DATA+40h). `ch_arm` runs `tune_defaults` first
  (a save without the tuning marker would otherwise get the defaults over the challenge's
  values at race start) and swaps; `ch_disarm` swaps back on page 4 / the main menu (main menu
  object only, not the race overlay). Both writes of settings.dat (`File::Write` at 0x4122BB in
  the menu end fn 0x412100 = every race start, and 0x403B72 in GameMK2::Exit) are wrapped with a
  swap, so the file never holds a challenge.
- **Trap: gp+4Ch low byte.** It is the game's own bool. When it is 0, the race start (0x408777)
  takes a debug path: track from the config's "level", 150 cc, Moorhuhn. The first draw left it 0
  (the swap had put the empty save area there); `ch_draw` now keeps the player's byte.
- **Time:** the game's total time is the sum of the three lap times (fn 0x4378D0); a challenge
  counts no lap, so `ch_finish` writes the lap timer car+250h as lap 1.
- **Daily:** `ch_promote` (in `phantom_promote`) copies new-phantom.mhk2 to
  `data\Phantom\daily-<day>.mhk2` when faster than the day's best, and keeps marker `DAYC` (`DAY4` since the presets have medals), day,
  time at gp+`DAILY_ENTRY` (0x2BB0; file 0x2BAC; 50 cc "track 60", never reached; since package 10 only read, the times are in `week1.dat`, see "The week"). The ghost
  hooks load that file (random: an empty name). Old days' files stay.
- **Restart** ("Rennen wiederholen") runs the grid hook again: same start, done 0. Tested.
- Section `.mod200` grew to 0x7000.
- Test: `challenge_flow.py builds\ch <out> [--random] [--tuned]` (27 / 18 / 24 checks, all pass
  on 2026-11-27): page 4, page 22h, draw = Python mirror, settings.dat at race start, race,
  shortened stretch finish, no name entry, daily file and best time, restart, main menu swap
  back, best time line and ghost on the second daily race.

## Tools and test (2026-11-27)

- `datpack.py` writes an archive; `data\mhk2-02.dat` in a sandbox game replaces entries of
  mhk2-00/01. Round trip checked with datlist / datextract / mhk2crypt. Keep CRLF in edited
  objects.txt (Git Bash `sed` strips it; edit in Python).
- `startpos_test.py <game folder> <out.csv> --dat <archive>`: time trial (150 cc, track 1) with full
  throttle and no steering, records position, progress, wraps and laps per frame; removes the
  archive after the game has exited. Archives (ignored by git): `work\startpos\mhk2-02_50.dat` /
  `_25.dat` = track 1 with offset 0.5 / 0.25 (stock 0.982). Results in `runs\startpos\`.
- **Result: a moved start works without any exe change.** The kart stood at exactly the offset
  (progress 0.4999 at (-223.9, 3.05, 37.5); 0.2500 at (-11.0, 13.1, 114.0), on a raised part),
  standing still, facing along the path: progress rose from the first metre, and it drove off
  normally (23 units/s after 2 s, as from the stock grid). Without steering it then hit walls,
  as expected.
- Lap logic with a grid outside the start box: car+234h stays -1 and car+230h stays 0 until the kart
  first enters the box, laps stay 0. Harmless for a challenge, whose finish replaces the lap test.
  On the stock grid car+234h becomes 1 at once and car+230h counts the wrap at progress 0.
- Not yet checked: starts in a sharp bend, on a jump or a slope (only two places tried, one track);
  races with computer karts and the HUD (track line, lap display) from a moved start.

## The user's first look (2026-11-27) and the fixes (fourth commit)

- **Result overlay (page 0Eh)** listed laps 1..3 and *Gesamt* (texts 361..364, blocks from
  0x422643; duel / 2P use a second set from 0x422C1F). In a challenge `ch_result` replaces them
  (see "Result lines" below).
- **Total 4:32 for a 2.6 s run** (since 1.14 `finish_times` takes the place of this fn, [[mhk2-more-opponents]]): at the race end fn 0x437920 gives every kart with car+264h < 3
  estimated lap times (average of its laps, else 90 s, times a random factor) and sets car state
  4. `ch_finish` now also sets car+264h = 3. The phantom header (written at the finish) had been
  right all along.
- **Phantom driver:** the race start creates the phantom car (Car ctor 0x42F430, byte +2ACh = 1,
  in the car list) with the character [gp + slot * 6Ch + 0A9ECh] at 0x4099B1 = +54h of the
  header table (gp+0AA04h) entry of the normal phantom of that class and track, not of the file
  it loads. Character of a car: +330h (set by 0x4343E0). `ch_ghostchar`: player 1's character
  (gp+58h) in a challenge.
- **Minimap:** the stretch is magenta 0xFFE040FF now (yellow looked too much like the green dot).
- **Pause page:** `pause_ch` (from `pause_info`, frame grown to 380h): *Tägliche
  Herausforderung: dd.mm.yyyy, Bestzeit: …* or *Zufällige Herausforderung: Seed n* (CH_SEED0,
  the former CH_UNUSED, keeps the seed), then values, top speed and ", Strecke: …, n m ab p %,
  Fahrer: …" in one label. Date: `ch_date` (Hinnant's civil_from_days; mirror
  `challenge_date`, checked against datetime). Texts 157..159, 167. The 4 lines fit above the
  stock items (picture `runs\challenge\flow2\7_pause.png`).
- `challenge_flow.py` checks all of it (daily 33, random 26, tuned 33 checks).
- Not changed: the HUD's *Bestzeit* (top right) stays "--:--:--" in a daily race, and the result
  list (0Fh) after *Weiter* shows the tuning class's normal highscore list of the track.
- **Result lines (new layout 2026-12-28, abec909, `payload/challenge_result.py`; user: "ein spieler, lieber im gleichen format wie es jetzt neu auch
  im 2 spieler ist"):** both pages (0Eh, 0Fh), one player and two, one build. `ch_result_lines`: the medal of this try as the headline in its colour ("Keine Medaille" white; without
  medal times "Neue Bestzeit" in green when it is one, else no headline), then *Zeit* (gp+FB04h+58h) and from fast to slow the next medal and *Bestzeit* (in the colour of its medal, white without;
  a0ee981, user: "zudem sollte die bestzeit bei 1 spieler dort auch die medailenfarbe haben"), then one line: "Es fehlen 0.33 s zu Gold" (`TXT_CH_R_LACK`, one text per medal because of the grammar). Places `CH_R_Y_*`,
  `CH_R_X_*`; the line with the top speed always at `RS_Y_CH`. The gap is the difference of the hundredths shown (`tp_cents`); a medal is n.99, so it is 1 or more when the medal is missed, but for a
  time within 0.0001 s above the medal: there it says 0.01 s. Test: `F.result_lines(g, name)` in `challenge_flow.py` compares a page with the memory (called on every result page
  of `challenge_next.py`); `challenge_next.py lines` has all cases with pictures.
- **What was won (a0ee981, 2026-12-29; menu rule 28):** a green line below the headline: "Neue Medaille", with the level it opens "Neue Medaille, Level 1.8 freigeschaltet" (`TXT_CH_R_WON`), else "Neue Bestzeit". `ch_won` runs in
  `ch_promote` before CH_BEST is overwritten: `km_chwon` 0 none, 1 a better medal than that of the old best time, n >= 2 it also opens level n. A medal opens only the next of the 48 levels; the months are never locked, two players have no medals.
  Behind the finish line the same line at `CH_WON_Y` (240, below "Gold!!!"; at 212 it overlapped).
- **The result page of one player** (f83e1de, user 2026-12-30: "in der resultat seite bei den challenges würde ich bei allen 3 zeilen die zeiten in medaillenfarbe hinzufügen und die sterne dahinter als eigene spalte; nur bei 1 spieler, 2 spieler braucht es nicht"): *Zeit*, the limit and *Bestzeit* each have the colour of their
  medal (`ch_result_color`) and its stars in a column of their own (`TXT_CH_R_STARS`, `CH_R_X_STARS` 572); without a medal white, no stars. The names and times stay where the page of two players has them.
  Changed in fa9c827 (user, 2026-12-30: "nur dort die sterne hinter zeiten gezeichnet werden wo ich sie auch erreicht hab"): the limit has only its name in the medal's colour (`TXT_CH_R_MEDAL`), its time is white
  (`TXT_CH_R_TIME`) without stars, also when that medal is already won. When the row shows is as before.
- **Stars (a0ee981):** 1 / 2 / 3 behind the medal's name on the result pages (never on the pause page, whose line has all three medals: user, 2026-12-30, "weil dort alle 3 direkt nacheinander vorkommen, geben die keine neue info") and behind "Bronze!!!" .. "Gold!!!", in the medal's colour (`FONT_STAR`, see [languages](mhk2-languages.md)). Behind, not in front: the name stays the start of the line (compared in pictures).
  `ch_result` builds them and jumps to 0x4233B5, where all stock line blocks
  end. `ch_promote` sets CH_NEWBEST (CH_DATA+34h) when it copied a faster daily run (0 else), so
  a tie shows "Bestzeit".
- **Result list and HUD (user, 2026-11-27, sixth commit):** page 0Fh builds its buttons
  (0x413C00, items 0..2, y 440 / 490 / 550), a line (0x413980), then the table (string array
  0x560470 / 0x560410, rows 0x4207D0, labels 0x413B10) and the title "Highscore" (0x413CE0),
  ending at 0x424658 (selection = ebx, [menu+144h] = ebp = -1). `ch_list` (0x42351F) skips from
  the buttons to that end and adds `ch_result_lines` and the title *Herausforderung*. HUD best
  time: Hud::Draw formats [Hud + player*4 + 18h] (best lap) with 0x418090 at 0x41965C;
  `ch_hudbest` puts the day's best there (daily, marker and day match). Hud+8 / +0Ch are the total
  times of the two players, +10h / +14h the lap times. Flow tests: daily 36, random 28 checks.

## A power can in every challenge (user, 2026-11-27; built, see below)

The user wants it simple: every challenge gives one *Powerdose* (power can), no rule draw.
Traced so far (read only):
- **The held power-up** is car+270h (-1 none; 7 = turbo can, the values of car+274h). The car
  fires it in Car::Update (0x4330FA..0x433129): controller [car+1F4h] with byte +22h set (fire
  key), car state 2, car+270h >= 0 -> `ActivatePowerUp(car+270h)` 0x42D320, then car+270h = -1.
  Nothing there checks the race mode, so a time trial should fire it too.
- **The phantom replay** (0x433203..0x43325D) writes a word of each sample into car+270h and
  fires it the same way: a phantom shows where its run fired the can. Check that the recording
  stores it for the player too.

Steps:
1. Give the can: in `ch_finish` (it runs every frame for car 0 in car state 2), set car+270h = 7
   once, with a flag that `ch_grid` clears (race start and *Rennen wiederholen*). Writing it in
   the grid hook may be too early if the car reset clears car+270h after it; check where 0x42FAC4
   / 0x436EF0 (the lap resets) clear the power-up.
2. HUD: check that the icon top left shows the can (in a time trial it shows the crossed-out
   circle; find whether that is "no power-up" or "time trial").
3. Physics: fire the can on all 64 challenge sets on a straight (`pu_run.py`-like). The can's
   accel factor 5.0 stacks with the set's pull; with pull > 1 the stock classes overshot by 10
   units/s. No set may blow up (runaway check as in the races). Drop or change sets that do;
   that changes `challenge_sets()` and so every draw: give the draw a version then.
4. Texts: the challenge page and the pause page say that the race has a *Powerdose*; docs.
5. Tests: `challenge_flow.py` checks car+270h = 7 after the start and fires it (find a test
   input for the fire key, or call 0x42D320 remotely), then car+274h = 7 and car+270h = -1.

## Medals (bronze, silver, gold; plan below, built 2026-11-27, see the end)

Goal: a target time for every draw, also for random seeds (2^32 of them, so nothing can be
measured per seed). The patcher ships pace tables measured in the sandbox; the game adds up the
stretch from them at the draw.

1. **Pace tool** (`stretch_pace.py`): a computer kart with the learned driver (*Verbesserte
   Gegner*) drives with one challenge set on one track, alone, two laps. It records the race
   time at path progress k/64 on the flying lap. 64 sets x 8 tracks = 512 runs, about 3 h on
   three game folders.
2. **Standing start**: the stretch starts from standing. Measure per set the time lost against
   a flying pass (start at 3 places per track, compare with the table). One value per set.
3. **Table size**: full curves are 512 x 64 x 2 bytes = 64 KB. Smaller: one curve shape per
   track (64 points) and one lap time per track and set, about 2.2 KB. Use the small form if
   step 4 shows under 2 % error; else one shape per group of sets (by top speed).
4. **Check**: the computer kart drives 30 real challenges from their start (the challenge code,
   with the kart of player 1 given to the AI); compare with the estimate.
5. **The can**: the reference kart drives without it. Measure per set what one well-placed can
   saves (fire at the start of the longest straight of the stretch, or at the start), and make
   gold need it.
6. **Medal times**: gold / silver / bronze = factors on the reference (start: 0.97 / 1.0 / 1.1),
   set after the user drove some daily challenges. Python mirror `challenge_medals(seed)` for
   the tests.
7. **Display**: the challenge page and the pause page show the three times; the result shows the
   medal won; the daily best keeps its medal. Maybe a medal icon later (needs a picture in an
   archive).
- **Built (2026-11-27): the power can.** `ch_finish` sets car+270h = 7 on the first frame in car
  state 2 (flag CH_CAN = CH_DATA+38h, cleared by `ch_grid`, so the restart gives a new one). Not
  on the challenge page or the pause page (user: a static feature of the mode). Test: the flow
  writes the controller's fire byte [car+1F4h]+22h in a loop until car+274h = 7. Physics check:
  `ch_can_check.py` races the 64 sets (8 per track, 60 s, six computer karts that get a new can
  whenever they hold none; `ai_race.py --cans`, `tune_races.py --cans`). Results below.
- **Can races (2026-11-27, `runs\ch_can`):** 64 sets x 60 s, 833 cans fired: no blow-up on the
  ground (fastest 133 units/s, about 480 km/h, with can and slope). Two "runaways", both on Sumpf
  (sets 55 and 63), were karts falling out of the world, not physics: reruns of these two sets
  gave a fall in 3 of 5 races with cans, in 0 of 6 without. Set 63 crested a rise at x 30 z 240
  at 107..116 units/s and flew over the course's edge; set 55 (Motorkraft 525 %, Gewicht 25 %)
  flipped and drove off a ledge at x -275 z 135 at 40 units/s. The computer karts came back after
  7..9 s through the patch's watch (computer karts only). **A player who leaves the world falls
  until *Neustart*** (pause page): no reset for the player outside the drop boxes. Not changed;
  the tuning class has the same risk without a can. Options if it matters: a challenge reset when
  y drops 30 units below the road, or drop such sets.
- HUD: the icon top left shows the can while held (picture `runs\challenge\flow6_random\4_race.png`).
  Flow tests: daily 39, random 31, tuned 39 checks (the test fires the can in both runs: it does
  not steer, and a draw in a bend finished only with the can).

## Medals as built (2026-11-27, sixth commit)

- **Model** (`challenge_medals()` in the patcher, asm `ch_medals`, called at the end of
  `ch_draw`): ref = ((C_t(start+share) - C_t(start)) x CH_PACE_LAP[t] x CH_PACE_SET[s] +
  CH_PACE_LOSS[s]) x CH_PACE_CHAR[c]; C_t = cumulative share of CH_PACE_SHAPE[t] at 65 points
  (`ch_cum` builds float32 tables at build time), linear between, C(e-1)+1 behind the wrap. Medals
  = round(ref x (0.66, 0.74, 0.85) x 100) / 100 into CH_MEDALS = CH_DATA+80h (3 floats). CH_SET =
  CH_DATA+3Ch holds the drawn set (`_draw_set()` = the fifth xorshift number % 64).
  `CH_MEDAL_FACTORS` (first 0.97 / 1.0 / 1.1, "far too easy") are set from the user's first
  daily challenge (2026-11-27, Insel 1185 m, reference 29.0 s): 20.60 s without the can (0.71),
  18.12 s with it (0.62); the user chose gold 0.66 (needs the can), silver 0.74, bronze 0.85.
  One player, one draw: check again with more runs. The earlier Insel recordings gave 0.70.
- **Display**: page 22h, a line at CH_Y_LINES[2] (text 171, the best line moved to [3]); the
  pause page, a fourth line (text 172) behind track and driver; the result (texts 173..175 for
  gold..bronze, 176 "Keine Medaille (Bronze: %s)"), compared with fcom: time <= medal wins.
  Since 1.12 (user: "when winning a silver/bronze medal, also show the next better medal's
  time", then "show it in a separate line and color the Gold etc. also in the respective color") the next medal's time stands there too; since 1.14 as a row of its own
  (the result lines above).
  `challenge_flow.py --random` checks silver, the daily mode "Keine Medaille".
  Colours CH_MEDAL_COLORS (gold, silver grey, bronze), also used by the stats page (the former
  ST_MEDAL_COLOURS is merged into it). 2026-12-01 (user: the colours looked "not that much
  different from white depending on the background"): 215 175 40 / 150 175 215 / 205 110 40 (gold first 255 225 0, user: "still too bright"), was
  255 210 60 / 200 205 215 / 215 140 70. The menu tints white glyphs with a dark outline, so pale
  colours read as white; gold must stay apart from the orange of a selected item (255 170 0-ish).
  Checked with `doc_shots.py` (shots\medalcol).
- **Pause page compacted for room**: texts 131/133 (volume headings) empty, 132/134 carry the name
  ("Lautstärke Musik: %d %%"); PAUSE_Y_NEW moves all seven items (data patches at 0x413E92 +
  8 x row, buttons at 0x413FE1, 0x41405B, 0x4140D2). Empty texts are fine: the game shows
  nothing, no fallback. `classtest.py pause` expects the new stock list. (Since
  2026-12-28 nothing moves them: menu rule 25.)
- **Measurement** (`stretch_pace.py` -> `pace_sNN_tN.json` in `runs\medals\pace`):
  `ai_race.py` championship race, class 5 with the set's values, `--tempo 100 --improved 6
  --physics60 --char (s+t)%7`, `--seconds auto` = max(75, path/2222 x 100). Per kart the
  crossings of each 1/64 of progress (car+224h unwrapped). `pace_table.py`: the q30 quantile per
  segment over all karts and laps, 8 segments after the grid skipped; loss = time at the 8th
  crossing - flying time from p0 (the race clock starts at "go"), the minimum over the karts.
  Several crossings in one frame (a reset jump) give no segment time.
  `pace_fit.py <dir> --check`: alternating least squares on log lap = log T[t] + log F[s];
  partial runs (slow sets that cover no full lap) estimated from their segments against the
  track's mean shape; shape per track = mean of the runs' shares; loss per set = median;
  character = geometric mean of the karts' median ratio to the table. Prints the CH_PACE_ lines.
- **Runs**: tracks 0 and 4 with all 64 sets, tracks 1-3 and 5-7 with sets 0..7 (plus whatever the
  first pilots covered), about 160 runs on three game folders (about 4 min per run).
- **Results** (157 runs, `runs\medalsit.txt`): leave-one-out over tracks 1-3, 5-7 (45 runs):
  lap error mean +0.4 %, abs median 3.5 %, max 29 %; random stretches abs median 4.5 %, 90 % below
  16 %. Worst: set 2 (Lenkung 50 %, Schwerkraft 200 %, Anpressdruck 775 %: karts stuck, +-30 %)
  and set 4 on track 2. Set factors 0.67..2.18; lap times 33.7 s (Insel) .. 70.3 s; standing loss
  0..2.8 s; characters 0.986..1.022. Partial runs need 32 of 64 segments
  (set 7 on track 7 covered 16 with stuck karts and gave a 436 s lap that spoiled track 7).
  Shapes have spikes (up to 5x a segment) where the computer karts crash or slow in a bend.
- **Display rounding**: a medal of n hundredths is stored as (n + 0.99) / 100 (`CH_MEDAL_UP`);
  TIME_TEXT cuts hundredths, so 23.94 as float32 (23.93999) showed 23:93 before.
- **Flow test stretch**: 0.006 of the path (was 0.02): the test does not steer and a bend 22 m
  after the start of two random draws ended in a wall.
- **Not done**: step 4 (the computer kart driving real challenges from their start), step 5 (what
  the can saves; gold does not need the can yet), a medal kept with the daily best, an icon.
- **150 cc floor (2026-11-27, user: "the top speed should be not slower than 150 ccm (would be too
  boring otherwise)")**: `challenge_sets()` keeps a set only when `top_speed()` >= the preset
  *150 cc* for every character (`CH_MIN_TOP_PRESET`; 150 cc = 50.5 units/s, about 180 km/h for
  character 0, 160 for the slowest; the user had thought 130). 18 sets went (down to 45 km/h on
  the page; set 18 = 320/100/225/25/275/150/450/200 showed 45 km/h, the user drove about 80, so
  `top_speed` is wrong that far down). The kept sets keep their order (indices 0..45), the new
  ones are 46..63; every draw changed, including the daily of 2026-11-27 (the user's seed
  41853500 had set 18 and medals no one could reach: its lap on Moorhuhn X came from a partial run
  of stuck computer karts). Old runs in `runs\medals\pace_v1`, kept runs renamed into `pace`.
- **Refit with the new sets (2026-11-28)**: 36 runs of sets 46..63 on tracks 0 and 4; 160 runs:
  lap check abs median 2.6 %, stretches 4.2 %, 90 % below 14.9 %; set factors 0.75..1.76.
- **Top speed cap (CH_MEDAL_CAPS 0.93 / 0.82 / 0.72, 2026-11-28)**: the computer karts' average
  speed against `top_kmh` (character 0) per track, median: Moorhuhn X 0.91, Ägypten 0.98 (up to
  1.23), Insel 0.59, the rest 0.75..0.81. A human averaged 0.82 (no can) / 0.93 (can) on Insel.
  With the new tables the dailies of 11-28 and 11-29 had gold at 1.02 / 1.03 of the top speed, so
  each medal is now max(AI time x factor, metres / (km/h / 3.6) / cap) before the rounding;
  `ch_medals` calls `tune_top` (edx = the values, the character from gp+58h) first. Suspects for
  the fast computer karts: the item boxes of their championship races (power-ups), resets that
  move a kart forward. Not checked. A recording of the user's challenge runs (`race_recorder.py`
  stores the challenge since then: seed, set, start, length, medals) shows the human side.
- **The cap decides most draws**: in 1000 random seeds, 87 % (gold) to 88 % (silver, bronze) of
  the medal times are the cap's, not the computer karts'. So the medals are mostly "the stretch at
  93 / 82 / 72 % of the top speed", blind to bends and hills; the pace tables matter only where
  the computer karts are slow (Insel, slow sets). Next: the user's daily runs with the recorder;
  if bends make 82 % too hard on twisty stretches, a share per track or from the shape table.
- **The cap was wrong; factors from the user's runs (2026-11-28)**: the user recorded 13 challenges
  (`runs\user\20261128_0037..0100`, 1 to 18 tries each, all best runs with the can;
  `challenge_runs.py` lists them). Their average speed was 57..115 % of the top speed (fast sets
  57..78 %: the bends limit; slow sets 87..115 %: downhill and the can), so the cap set every
  silver and missed by x0.71..x1.63. Against the computer karts' time (no cap), per track index:
  0.87, 0.91 (1), 1.03, 1.05, 1.08, 1.29 (2 = Insel), 1.06, 1.20 (0 = Moorhuhn X), 1.09, 0.93,
  1.37 (3, 6, 7), 1.77 (5, a crashed run). The daily of 11-27 (Insel, set 24 now, Anpressdruck
  775 %) against the new tables: 0.65 with the can, 0.74 without; an outlier of set and track,
  not Insel (track 4 is Fabrik, not Insel: I mixed them up once and put a 0.65 factor on track 4,
  removed before the commit). The cap is gone; CH_MEDAL_FACTORS = 0.95 / 1.05 / 1.2. With them
  the 12 best runs give 3 gold, 2 silver, 3 bronze, 4 none (one 0.1 s off bronze). So "a good
  player is 30 % faster" came from that one outlier.
- **Day change fixed (2026-11-28)**: `ch_today` divided FILETIME by the day in x87; the game runs
  the FPU in 24-bit precision, so near midnight UTC the day was one off (a flow at 00:05 UTC got
  the day before). Now integers: shrd by 14, two `div` by 52734375 (DAY_100NS = 2^14 x that).
- **Cheering only with a medal (user, 2026-11-28)**: the race update (fn 0x4067B0) sets byte
  [esp+17h] when fn 0x437A90 (the place) gives < 3 (0x406B55), then at 0x406D56 car state 3 via
  0x42D230 (fn 0x42D6C0 plays animation 25 = `winner.anm` in state 3, with a random timer
  car+348h) and the sound `RACE_finish`; else state 4 (animation 0, sound `RACE_failure`).
  Animations are numbered in load order in fn 0x4343E0: ... 20 respawn, 21 shake, 22/23
  shoutleft/right, 24 shotdown, 25 winner. `ch_finish` (hook at 0x406B5A, ebp pushed, so the flag
  is [esp+1Bh]) sets it with `setne` from fcomp of car+258h against the bronze time. Soon after,
  the car goes to state 5 (0x42D230 resets the animation), so a test must watch car+2D0h while it
  waits for the overlay (`challenge_flow.py` `finish_state`).
- **The medal at the finish line (user, 2026-12-02, 1.13)**: "it first shows nothing, only after
  a few secs the result appears" (the user thought a championship shows "Du bist Erster
  geworden" there: checked with `result_look.py`, the one-player championship shows nothing; only
  the split screens of modes 2 / 3 do, in Hud::Draw fn 0x418ED0: duel "Gewinner!!!" (147) for
  place 0 at 0x419AF6, 2P championship 140 + place at 0x419BCE, each once the HUD's laps
  [esi+n*4+28h] >= 3 and its timer [esi+n*4+40h] > 1.5; font +34h / +38h = 2, x 0, y 75 x the y
  scale, which modes 2 / 3 double). `ch_hud_medal`, called from `st_hud` (player 1's HUD every
  frame, edx = car 0, ecx = y scale): in a challenge with car+264h = 3 (set by `ch_finish`) it
  draws TXT_CH_FIN_GOLD 127..129 ("<scale 2><color c>Gold!!!</color></scale>", from
  t["medals"]; 127..129 are free in both stock text.csv files) centred at CH_FIN_Y = 170 x the
  y scale, right from the finish frame; no medal: nothing. Pictures: `result_look.py ch:g ch:s
  ch:b ch:n` (shots\finmedal, finmedal_en).
- **Best time of the day in its medal's colour (user, 2026-11-28)**, on the result pages by `TXT_CH_R_TIME_MEDAL`: TXT_CH_BEST, TXT_CH_P_DAILY
  take "%s%s%s" (open tag, time, close tag); `ch_tags` (eax = the float) returns
  the gold / silver / bronze tag or two empty strings. Not in the HUD's *Bestzeit* top right.
- **Every pair measured, medals per pair, pairs out of the draw (2026-11-28)**: the user's seed
  50270500 (set 7 on the snow track, index 1) showed 208 km/h on the page, but the user drove
  68..70 km/h at full throttle on the snow (grip 0.3 / 0.35) and 105..135 km/h on full-grip ground;
  gold needed 190 km/h on average. The model had no run of set 7 there (stuck karts, 8 segments),
  so T[1] x F[7] guessed. Fix: `stretch_pace.py --exe pace60.exe` (a new option; prep_class5 of the
  1.11-pre17 output, with the issue 32 face removal) over all 64 x 8 pairs, 512 runs in about 5 h
  on three games, into `runs\medals\pace` (the old runs in `pace_v2`). No pair was stuck any more.
  `pace_pairs.py` lists per pair the lap and the share = average speed / page top speed (mean over
  the characters); medians per track 0.92, 0.77, 0.79, 0.78, 0.60 (Fabrik), 0.82, 0.95, 0.82.
  The product model was off by 3.4 % on a lap in the middle, up to 54 %; set 7 on track 1 x1.26.
  - **Grip is not the rule**: the share against grip x gravity / mass correlates +0.52 on the snow
    track and +0.42 on Ägypten, but about 0 on Insel, Fabrik and Sumpf; over all pairs the strongest
    values are pull (+0.37), mass (-0.33), gearing (-0.27), steering (+0.24); grip +0.07. So the
    user's "grip rule" became a measured rule: a pair is out (`CH_PAIR_OUT`, 64 bits per track)
    when its share is below 0.8 of the track's median, or a stretch (0.3..0.7, 50 starts) of its
    own run is off the track's shape by more than 20 %, or the run lacks a 1/64 (13 partial runs,
    some fast). 53 pairs out: per track 1, 8, 1, 4, 24, 9, 3, 3; set 13 (190/150/50/175/300/75/
    150/75) on all 8; set 7 on track 1 is out. With the pairs in, a stretch is off by 1.8 % in the
    middle (90 % within 5.9 %); the product model had 3.8 % / 12.2 %.
  - **Patcher**: `CH_PACE_PAIR[track][set]` (512 floats, `ch_pace_pair`) replaces CH_PACE_LAP x
    CH_PACE_SET; `ch_medals` indexes it with track x 64 + set. The draw repeats the set number
    while `bt [ch_pair_out + track x 8], set` is set (`ch_draw_set`; Python `challenge_draw`,
    `_draw_set` now takes the set from it). LOSS (median over the set's pairs in the draw), CHAR
    and SHAPE (mean over the pairs in the draw) come from `pace_pairs.py --tables`, not pace_fit.
    New `challenge_ref(track, start, share, char, set)`. `.mod200` grew to 36 KB. About 10 % of
    seeds skip a set, so their draws changed (50270500: now set 56, 22.69 / 25.08 / 28.66).
  - **Factors kept**: the user's best runs of 14 challenges against the new times (with the
    recorded set): 0.88..1.89, median 1.07; without the two pairs that are out now (set 10 on
    Sumpf 1.89, set 7 on the snow track 1.56) 0.88..1.38. 0.95 / 1.05 / 1.2 stay. The daily of
    11-27 (Insel, set 24) has a lap of 52.8 s now instead of 65.3 s, so about 0.77 with the can.
  - **Harder medals (user, 2026-12-01: "could be a little bit harder")**: the 7 saved challenges
    with a best time in the user's `challenges.dat` took 0.77, 0.84, 0.91, 0.92, 0.93 of the
    reference (all gold at 0.95) and 1.55 / 1.58 (seeds 2 and 5: track 5 set 37, track 2 set 26;
    either few tries or a pair whose reference is too fast, not checked). The user chose
    CH_MEDAL_FACTORS = 0.90 / 1.00 / 1.12 (2 gold, 3 silver, 2 none on those runs). First check
    (user, 2026-12-01, "it's fine"): seed 6 (gold 21.06) took 10 minutes of tries to 21.09, 0.03 s
    off gold, which is the intended "hard but in reach".
  - **Test**: `challenge_flow.py --random --draws 60` presses *Zufall* 60 more times and compares
    each draw, set and medals with Python; it needs at least one draw that skipped a set.

## Saved challenges (user, 2026-11-30; patch 1.12, second of three features)

User: "save/delete challenges (both random and daily) that they can be played again later. also
load a challenge by seed ... infinitely much ... save it for the current random one in case it's
saved at the end ... a list to select/scroll ... details of the selected challenge at bottom".
Row text agreed: "Insel, 1185 m ab 12 %, 180 km/h" (top speed, no gold time); a daily row has its
date in front. Built as follows (patcher `chl_*`, `ch_save`, `ch_lines`, `seed_update`,
`chres_update`; test `challenge_saved.py`, 45 checks; `challenge_flow.py` daily 48, random 42):

- **Best time for every challenge**: `CH_BEST` (CH_DATA+90h, 0 none) replaces the DAILY_ENTRY
  reads on the page, the result lines, the HUD best and the pause page. `chl_find` (after every
  draw) sets `CH_SAVED` (+94h, entry or -1) and CH_BEST from the list file, today's daily from
  DAILY_ENTRY. `ch_promote` copies a faster run to `ch_phantom_fmt`'s file (daily-<day>,
  chal-<seed> when saved, else chal-current), writes DAILY_ENTRY only for today's daily (an old
  saved daily must not overwrite today's best) and the list entry (`chl_set_best`). The ghost
  hooks load that file only when CH_BEST != 0.
- **List file** `data\Phantom\challenges.dat` (`challenges4.dat` since the presets have medals), 32 bytes, oldest first: day, seed (CH_SEED0, so a
  daily entry stores its derived seed), best, track, metres, start %, km/h (`tune_top`), char.
  Opened per use with OPEN_ALWAYS (creates an empty file). Delete shifts later entries,
  SetEndOfFile (imported, 0x5951E0), DeleteFileA via GetProcAddress for random phantoms.
- **Page 22h items since 1.12** (1.14: the tabs and other buttons, see "The tab row" below): 0 Zufall, 1 Täglich,
  2 Gespeicherte (y 140, x -220/0/220),
  3 Speichern (button; label "Gespeichert" once saved; empty label before a draw, so item numbers
  never change), 4 Weiter (y 480, x -150/150), 5 Zurück. Item x = MenuItem+24h, set after the
  buttons (`item_float`); hit-testing and the » « markers follow it.
- **Page 23h (list)** (8 rows since package 5, see "Lists in groups of 8" at the end; 1.14 before: 4 rows from y 156, count at 256, the tab row as items 8..10, the buttons in another order, *Spielen* is *Weiter*: see "The buttons of the tabs" below): rows
  0..5 (y 96 + 26k, scale 0.6), 6 Spielen, 7 Löschen, 8 Seed eingeben
  (y 510), 9 Zurück (550), then "n von m" (252), the challenge lines via `ch_lines` with
  `CH_LINES_DY` = 30, the title. CHL_TOP/SEL/COUNT/PREV at CH_DATA+98h..A4h. A row that gets the
  selection (keys or mouse) runs `chl_load` (arm + draw + chl_find) and rebuilds the page. Scroll:
  `tune_pressed` sees "menu down"/"menu up" *before* Menu::Navigate (test builds' NAV_SEEN rule);
  down on row 5 with more entries / up on row 0 with top > 0 move CHL_TOP. Up on row 0 at the top
  wraps to Zurück (game's Navigate). The » « markers of the scaled rows were full size and far
  out (the right one reached the logo) until the `<marker>` tag fixed it (2026-11-30, see
  [[mhk2-menu-extras]], "The <marker> tag").
  Enter on a row (`chl_update_row`, user 2026-12-01) only selects Spielen, the entry stays drawn;
  Enter on Spielen starts. Before, Enter on a row started the race, and the keyboard reached
  Löschen only with the newest or the oldest entry: every way from a row to the buttons passes
  the other rows, and each row draws its entry (user: "I cannot delete saved challenges 2-9 if
  there are 10"). `challenge_saved.py` step 5b deletes a middle entry this way.
- **Seed entry**: list item 8 opens the name page 13h with OWN_FLAG = 2 (page_build clears it, so
  set it after SetPage) and an empty field; `result_update` sends flag 2 to `seed_update`: "Weiter"
  parses the text (`ch_parse`), CH_DAY = 0, CH_VER, arm, draw, chl_find, page 22h; back or an
  empty field -> page 23h; no seed -> the page stays, the text stays and the prompt (item 2)
  becomes text 726 TXT_CHL_SEED_BAD in orange (since 2026-12-04, user: "show a message and keep
  the text"; before, the field was emptied without a word). Since 2026-12-01 (user:
  "the seed input also allows letters, but they are ignored") the field takes only digits: the
  game tests each typed character with strchr(allowed, c) at 0x421DA7 (allowed = 0x597650,
  letters, digits, äöüÄÖÜß-.!; the field keeps at most 15 characters); the patch retargets that
  call to `name_char`, which answers "digit" itself while OWN_FLAG = 2.
- **Draw versions (user 2026-12-01: "freeze the sets and add a draw version").** (Version 1 was changed in place in 1.14, and
  the 10-digit seeds with their long form are gone: "Six-digit seeds" at the end.) Before, the
  64 sets came from a generator run at build time (`random.Random(35)`, filtered by
  `tune_limit` and `top_speed`), so any change of TUNE_ROWS, LIMIT_POINTS, the top speed fit or
  a 9th tuning value changed every seed; a 9th track (% 9) would have changed the track of 8 of
  9 seeds. Now `CH_SETS_V1` is a literal table and version 1 freezes the order of the xorshift
  numbers, % 8 tracks with CH_PATHS, % 7 characters, CH_METRES_*, CH_LEN_*, CH_SETS_V1 and
  CH_PAIR_OUT (the medal tables CH_PACE_* stay free: they move only medal times).
  `CH_DRAW_VERSION` = 1 (a short stretch: 2, `CH_SHORT_VERSION`); `CH_VER` (CH_DATA+ACh) = the version of the challenge drawn (Zufall /
  Täglich: the newest; seed entry: from the text; list: from the entry). List entries keep the
  version in bits 8..15 of "char" (`CHL_VER_SHIFT`; 0 in older entries = 1); `chl_find`
  compares it too. Seed text (`challenge_parse_seed` / `challenge_seed_text`): up to 10 digits
  (leading zeros skipped) = version 1, so every old seed stays; longer = version + the seed in
  10 digits (20000012345 = v2, seed 12345); above 2^32 - 1 or unknown version = no seed.
  **For a version 2:** ch_draw branches on CH_VER and keeps the v1 code; chl_build must set
  CH_VER per row before its medal draw and restore it; the challenge page, pause page and list
  rows must show the long form for v >= 2 (today they print %u of CH_SEED0); the phantom name
  chal-<seed>.mhk2 needs the version for v >= 2. Check: `draw_snapshot.py check` (draws and
  medals of 4920 seeds against `work\chdraw\snapshot.json`, written before the freeze; draws
  must never change).
- **Date in the lines (user, 2026-12-03):** `ch_lines` shows a daily challenge with its date
  (`ch_date` of CH_DAY, text 725 TXT_CH_DRAW_DATE = ch_draw + ch_p_date) where a random one has
  "Seed n" (TXT_CH_DRAW_SEED); it always pushes three words after the driver (random: the seed
  and two unread). The driver waits in [esp+78h] (free until the medals). TXT_CH_DRAW is unused
  since. Text 110 is the game's own ("Falsche Richtung!").
- **Result list 0Fh**: item 1 ("Phantom Kart übertragen"; its upload window is dead since 1.14-pre459, `chres_click` saves instead) says Speichern/Gespeichert
  (`ch_save_text` from `ch_list`); `result_update` catches page 0Fh first (`chres_update`).
  Test: overlay menu +148h = 1 and MENU_INJ select (the patch reads it through tune_pressed).
- `.mod200` grew to 40 KB (0xA000).
- **Question before deleting (user 2026-12-01, issue #22; also own presets).** Page 26h
  (`conf_build` / `conf_update`, CONF_KIND at 0x8850A0: 1 challenge, 2 delete preset slot,
  3 overwrite preset slot). Items: 0 "Ja, löschen" / "Ja, überschreiben", 1 "Abbrechen"
  (selected), then ch_lines (buttons at 480 / 526, as on page 22h) or the slot and its values
  (`own_text` 0 / 1 at 130 / 184, buttons 290 / 330, as on page 1Eh), title texts 111..113.
  Only a filled slot asks (*Löschen* and *Speichern*); an empty slot acts at once. "Ja" on a
  challenge jumps into `chl_update`'s old delete code (`chl_delete_yes`); "Abbrechen" / back
  open the source page with the asking button selected (list page: also CHL_PREV, so
  chl_update does not reload). Texts 114..116. Tests: `challenge_saved.py` step 5,
  `pick_test.py` (the edit page's *Speichern* and *Löschen*, 1.13).
- **Best-time column in the medal's colour (user 2026-12-01).** `chl_build` draws each visible
  row's seed with a best time (`ch_draw` only computes; a daily entry stores its derived seed),
  takes `ch_tags` of the best, and after the rows draws CH_SEED0 from before again (only while a
  challenge is armed). First the whole row had the colour (TXT_CHL_ROW with tags); the user then
  wanted "only a part of it ... a 2nd column showing only your best time in that color", and
  "make left side right-aligned", "overlap with logo is ok here". Now: rows `<halign right>`
  (item x CHL_X_ROWS -210, right edge 590), per row best time / tags in the frame from
  CHL_F_BEST (+180h), and after `ch_lines` one label per row with a best time (text 119
  TXT_CHL_TIME `<halign left>`, x CHL_X_TIME 622; behind all items, so item numbers and tests
  stay). The selected row's « needs the gap: at x 605 it nearly touched the time. Checked de /
  en with `doc_shots.py`; `challenge_saved.py` reads the labels (`time_labels`).

## The tab row (user 2026-12-14; 1.14, issue #35 point 6)

User, after a drawn mock of a two-tab layout for the items page: "that's interesting for the 3
points in Täglich, Zufall, Saved challenges. so they should be 3 tabs, täglich first and
pre-selected, zufalls draws on every select again as before". Built as follows (patcher
`ch_tabs`, `ch_tab_active`, `ch_tab_select`, `ch_tab_go`, `nav_keys`, `tab_side`; test
`challenge_tabs.py`):

- **Since point 5 of the rework four tabs** (*Level* first, page 30h, preselected; texts 1287..1294; items on page 22h one higher): "The tab Level". Below: the three of the first build.
- **Since package 10 *Täglich* is page 32h**, and 22h is only *Zufall*: "The week" at the end. `ch_update_daily` is gone.
- **Two pages that look like one.** Page 22h shows the tabs *Täglich* and *Zufall*, page 23h
  *Gespeicherte*; both build the same tab row (`ch_tabs`, eax = the active tab): three buttons
  at y `CH_Y_TABS` 116, x -200/0/200 (since 2026-12-27 `tab_place` sets the x and the active one is a yellow heading), texts 730..732 (grey 160, `<scale 0.8>` with
  `<marker>`) and 733..735 (the active one, orange 255 170 0); the selection adds » « and the
  game's red-orange. Both pages have the title *Herausforderung* (TXT_CHL_TITLE is unused since).
  Why two pages and not one: the list's build and input (its item numbers, scrolling, CHL_PREV,
  the question page 26h and the seed page 13h returning to 23h) stay as they were; a merged page
  would branch into two different builds anyway. The room is the same either way: the tab row
  needs about 50 units above the rows.
- **Page 22h**: items 0 Täglich, 1 Zufall, 2 Gespeicherte (the tabs, CH_ITEM_DAILY/RANDOM/LIST
  renumbered: Täglich is 0 now), 3 Speichern, 4 Weiter, 5 Zurück. The active tab follows CH_DAY:
  a daily challenge drawn → Täglich, else Zufall (also after a seed typed in: decision, the seed
  page's challenge is a seed like Zufall's). `mode_update` ("Herausforderung" on page 4) jumps
  into `ch_update_daily`: the page opens with today's challenge drawn and armed, the tab
  selected. A tab chosen (`ch_tab_go`, ecx = tab) → Täglich `ch_update_daily`, Zufall
  `ch_update_random` (a new seed every time; Enter on the active tab since 2026-12-24: see "Enter on the active tab"), Gespeicherte
  `ch_update_list` (the newest entry, since package 5 the last of the list, drawn, page 23h, its tab selected). The
  selection stays on the tab after a switch (before 1.14 a draw selected *Weiter*); `ch_build`
  still selects *Weiter* when it is built with a challenge drawn (after *Speichern*, after a seed).
- **Page 23h** (old numbers: since package 5 rows 0..7, the rest 4 higher): rows 0..3 (`CHL_ROWS` 4, y 156 + 26k; 6 rows from y 96 before), 4 Spielen,
  5 Löschen, 6 Seed eingeben, 7 Zurück, 8..10 the tabs (`CHL_ITEM_TAB0`, behind Zurück so the rows
  keep their numbers), then the labels. "n von m" at 256, the lines with `CHL_LINES_DY` 30 as
  before. *Zurück* and Esc leave to page 4 like 22h (`chl_update_back` → `ch_update_back`:
  disarm, CH_FROM, page 4); before, they led to 22h.
- **Keys.** `nav_keys` reads down / up into edi before Menu::Navigate (both pages; 22h did not
  before). `tab_side` (after Navigate): a pending NAV_PEND with the item before this frame's input
  (CHL_PREV; 22h writes it before its Navigate) on a tab → the neighbour tab round the row, the
  toggle sound, `ch_tab_go`. Otherwise `list_side` (22h uses it too now): left / right on the
  other buttons move like up / down. Then the fix-ups: from a tab, down → the first item below
  (22h: Speichern, or Weiter when Speichern is a label; 23h: CHL_TOP = CHL_SEL = 0 and reload, or
  Spielen with no entry), up → Zurück; a key move from below onto any tab (22h: up from
  Speichern / Weiter, down from Zurück; 23h: up on row 0 at top 0, down from Zurück) → the active
  tab. The mouse is left alone: hovering a tab only selects it, a click chooses it. 23h's old
  "down on Zurück → top of the list" became "down on the tab"; since 1.14-pre258 down on the tab goes to the entry chosen.
- **The buttons of the tabs (2026-12-23, 1.14-pre187)**, which replaces the button numbers and "down from a tab" above. User: "falls man in den
  unteren 3 buttons steht ..., dann sollte man beim tab wechsel dort stehenbleiben ... gleiches auch bei den challenges tabs: dort zudem Seed
  eingeben links, sodass Spielen rechts und auch Weiter heisst. dann ist bei saved nur löschen neu". On both pages *Seed eingeben*, *Speichern* /
  *Löschen*, *Weiter* at `CH_X_BOTTOM` -245/14/245 (14 since 1.14-pre255), y `CH_Y_BOTTOM` 510, *Zurück* at `CH_Y_BACK` 550 (-230 let » « touch *Speichern*). The label *Gespeichert* is wider than *Speichern*: at x 0 and full size
  the « of *Seed eingeben* touches it, so the middle button is 14 to the right.
  `CH_BTN_*` 0..3 = the button's number behind `CH_ITEM_SEED` (3) on 22h and `CHL_ITEM_SEED` (4) on 23h, so *Zurück* is 6 / 7.
- **Q / E keep the button:** `tab_side` puts it + 1 into `km_chbtn` (*Löschen* counts as *Weiter*), `ch_keep` selects it at the end of the tab
  change: *Weiter* for *Speichern* that is a label or on the list, *Seed eingeben* for *Weiter* on an empty list (there *Weiter* and *Löschen* do
  nothing, as before). It lets the mouse go (menu+150h), else a mouse resting on *Speichern* would select *Löschen* one frame later.
  From a tab's name or a row: the new tab's name. A click on a tab, or Enter on another tab than the active one: always the tab.
- **Down** from a tab (22h) or the last row (23h): *Weiter*; on an empty list *Seed eingeben*. Up from *Zurück*: the button right above it (the middle one).
- **Seed page from every tab:** `km_chseed` = the page it was opened on; back or an empty field returns there on *Seed eingeben*, the challenge
  drawn stays. A seed leads to *Zufall*, on *Weiter*, as before.
- The text of the empty list stood at the rows' x and left the picture on the left (since the rows are right-aligned); its item is in the middle now.
- Tests: `challenge_tabs.py <build> <out>` (races, tabs), `... stay | pages | empty`, `challenge_saved.py`, `mouse_pages.py <out> keys`.
- **Pictures of the track and the driver (2026-12-23, 1.14-pre189).** User: "in den challenges die icons für fahrer und strecke anzeigen in den 3
  tabs? (bzw. zumindest in den ersten 2 ...)". On all three tabs and on the question before *Löschen*, in the same places: `CH_PICS`, the track
  left (x 22), the driver right (x 686), y 270, 92 x 92. `ch_lines` keeps the rasters in `km_chpics` with the lines it writes (so the pictures are
  always those of the text), `page_build` clears them for every page, `ch_pics` (pics.py) draws them on 22h, 23h, 26h. They are the menu's own
  textures ([menu +114h] + 4 x track, menu +F4h + 4 x driver, raster at +10h), so nothing is loaded; always the unlocked track, since a
  challenge ignores the locks. Tried and not taken: both side by side between the tabs and the lines (crowded, and no room for it on
  *Gespeicherte*).
- **The values have texts of their own now** (195 `TXT_CH_VALUES`, 763 `TXT_CH_TOP`; grey, `DESC_GREY`, since fa9c827, the label "Top speed:" orange): three lines with the top speed behind the last, about 545 units
  wide in German. The pause page's text (229: four values per line, about 600 wide) ran under the pictures. The third line lies below the pictures'
  lower edge, so its ends (x 128..675) may come near them.
- Test: `challenge_pics.py <build> <out> [look] [ways] [race] [empty]`.
- **The times top right without the lap (user, 2026-12-23: "dass zurzeit bei herausforderungen die zeit doppelt läuft oben rechts").** Hud::Draw
  (fn 0x418ED0) draws total (y 20), lap (y 40, 0x4193FA..0x4195D2) and best time (y 60, factor at 0x4195E6), each times the HUD's scale
  (height / 600, doubled in modes 2 / 3). In a challenge `ch_hudlap` jumps over the lap's code and `ch_hudrow` takes the game's 40.0 (0x59731C) in
  place of 60.0 (0x5965D8). The stack and the exception state are the same at both ends of the skipped code. Below them the game can draw a text at
  y 120 (Hud+4Ch, timer Hud+84h): no code that sets the timer was found, and it stayed 0 in all test races. Crossing the start line inside a
  stretch counts no lap (laps 0, best lap -1). The new best time stands there from the finish on. On the pause page the logo covers the times, as in
  every race. Challenges have one player only.
- **The next medal in that line (user, 2026-12-23: "im race oben rechts als neue 2. zeile die zeit der nächstbesten medaille anzeigen (bzgl. bestzeit)
  oder weglassen, wenn schon gold erreicht wurde").** Rows: total (y 20), the next better medal than CH_BEST (y 40), best time (y 60). `ch_next_medal`
  gives 0 gold, 1 silver, 2 bronze (also without a best time or with one slower than bronze), -1 with gold: then as before (`ch_hudlap` skips the
  line, `ch_hudrow` takes 40.0). Else the game's lap line runs with another label (1267..1269 `TXT_CH_HUD_MEDAL`, the name in its colour, `<scale 0.5>`
  as the game's 102..104; the time stays white) and another time (`ch_hudmed` at 0x419484). A best time equal to a medal's time counts as that medal,
  as in `ch_tags`. Both rows read CH_BEST in every frame, so they change together at the finish.
- **Trap: two functions write a time.** The HUD's 0x418090 computes (t - int t) x 100, the menu's TIME_TEXT 0x411FA0 t x 100 - int t x 100: they can differ by
  a hundredth. `ch_hudtime` (the call at 0x419497) takes TIME_TEXT in a challenge, so the medal's time is the text of the challenge page and the pause
  page. The best time and the total still use the HUD's.
- Test: `challenge_times.py <build> <out> [--res 512x384] [first] [medals] [saved] [line] [normal]`. Trap: its kart is not steered; on some random draws it stops at a
  tree or a rock and `... finished` fails: run it again.
- **Enter on the active tab = down (user, 2026-12-23: "wenn tab selektiert und enter gedrückt, soll es dasselbe machen wie die nach unten taste").** On
  22h and 23h (`ch_tab_key`): the item that down leads to (*Weiter*; the entry chosen; *Seed eingeben* on an empty list), the sound
  of down (`pick_sound`; CLK_PEND cleared, so no click), the mouse lets go (menu+150h), else one resting on the tab would select it again. A click keeps
  its meaning: the tab again, *Zufall* a new draw. Enter on another tab (under the mouse) opens it.
- **A click or a key:** "menu select" (0x45ECF4) is Space, Enter, the left button's press or a gamepad's first button. menu+14Ch does not tell them apart (0 also
  for Enter while a mouse rests on the item, for 3 s after its last move). The mouse object (0x45D350, `MOUSE_INSTANCE`) does: +30h and not +2Ch, bit 0, as the
  game's own read, in the same frame.
- Tests: `challenge_tabs.py <build> <out> enter | enter0` (an empty list). They press Enter, Space and the button through the game's own handlers (`real_press`: the
  patch's reads take InputController::Read again for that moment). In the other tools `challenge_flow.draw` chooses a tab so that it draws.
- **Enter on the driver = down (user, 2026-12-26: "beim fahrer auf enter sollte zum nächsten eintrag springen").** On Level, the month, Zufall, Gespeicherte and with two
  players: *Weiter* (*Zurück* on a locked level). Before, Enter did nothing there, but with the mouse resting on an arrow it changed the driver. `ch_click` is the question
  "click or key" alone (`ch_tab_key` = `ch_click` + the sound + the mouse lets go). `ch_row_input` leaves a key on the driver to the page's "menu select". A click is as before:
  an arrow changes the driver, the text does nothing. The rows *Auswahl* and *Vorlage* have not changed. Test: `challenge_driver.py`.
- **Trap found by patch-check:** `CHL_Y_ROW0` 156 no longer fits `add eax,imm8` (83 C0 9C is
  -100); the three adds are `05 imm32` now. A unit test keeps CHL_ITEM_TAB0 + 3 below 80h for the
  8-bit compares.
- Layout checked de / en (`doc_shots.py`): the tab *Gespeicherte* ends about 5 px below the logo's
  »KART2«; the gap tab row → first row is about 14 units.
- Tests (2026-12-14, build 1.14-pre79): `challenge_tabs.py` 45 checks de (game) and 45 en
  (game_en), `challenge_saved.py` 74, `challenge_flow.py` daily 53 and `--random` 46, `nav_test.py`
  24, `click_test.py` 5 (unchanged tool); all passed. Trap in the test: the simulated mouse
  moved off every item clears the selection each frame, so the keys find none; stop it with
  moved 0 (`MOUSE_INJ` 0, 0, 0) before keys.

## Fabrik always 882 m, and the daily of 2026-12-12 (analysis 2026-12-14; fixed with the six-digit seeds, #44)

- **882 m**: the draw's metres 1000..1600 / `CH_PATHS[t]`, clamped to `CH_LEN_MIN/MAX` 0.3..0.7
  (`model.py` challenge_draw). Fabrik's 1260 makes every share 0.7 = 882 m; the snow track (1799)
  sits at 1259 m in 342 of 601 metres values, Moorhuhn X at 1555 m in 46, Ägypten at the 0.3
  floor (1020 m) in 21. Frozen by draw version 1; the user wants the fix in a draw v2 for 2.0,
  together with the online challenges (#36, #37).
- **Daily 2026-12-12** (seed 1721586704, Sumpf, 1245 m, set 39, Schneemann; medals 16.80 / 18.67 /
  20.91): 44 tries in the user's recordings (`recordings\data\20261212_231550..232433`), 3
  finished (23.24, 21.00, 21.47, all with the can). The best 10 % pieces of all runs add up to
  about 18.8 s; the user was ahead of the reference for the first 30 % (without the can) and lost
  at a rock (x -260 z 121, 6 hits) and a respawn near the finish. Early ends: the wooden arrow
  sign at the inside of the first bend (x -173.7 z -64.6, a 0.8-unit post at lat about 1.1, 6
  hits at 230..245 km/h, visible in the video) and 17 falls into the slime (11 in the bend after
  the sign). User: the Schneemann on Sumpf (heaviest, weakest brakes, slowest steering) is the
  main problem, with set 39 slow on Sumpf anyway (#40). `CH_PACE_CHAR` is one factor per
  character for all tracks (Schneemann 0.983, the fastest). Not checked: the pace runs' items and
  resets on Sumpf. The user will label the "invisible pixel" timestamps of the video
  `2026-12-12 23-15-38.mkv` later; none of the repeated hits here was invisible.

## Six-digit seeds (1.14, point 1 of the challenge rework, #44 #45, 2026-12-24)

User (2026-12-23/24): "geht auch genau 6 stellen? also als 2 3er blöcke darstellen?", "oder nur 400 startpunkte und es geht nur
bis 800'000 und die 1. stelle legt direkt die strecke fest". Nobody else had downloaded the patch, so draw version 1 was changed in
place; the 32-bit seeds are gone. This section is the draw as built; the older sections describe what it replaced.

- **Seed** = T * 100000 + r, shown as two blocks of three ("341 720"; `push_seed` pushes seed % 1000 and seed / 1000 for "%u %03u").
  T = 1..8 is the track + 1; 0 is no seed, 9 stays free for a ninth track (#30). `ch_draw` takes T - 1 & 7, so a junk entry in the
  list file cannot crash.
- **Stretch**: p = (r * 27183 + 31416) % 100000, k = p / 250, j = p % 250, then j = (j + k * k) % 250 and k = (k + j * j) % 400
  (`challenge_stretch`). Each step can be undone, so 800000 seeds = 800000 different (track, start, length). A linear map alone gave
  neighbours only 8 different start distances; with the squares, neighbours are close in both values in 0.9 % (chance: 0.98 %).
  Start k / 400. Length lo + j * step (`CH_LEN_TAB`) from min(1000 m, 40 %) to min(1600 m, 70 %) of the path: Moorhuhn X 889..1555,
  Winter 720..1259, Fabrik 504..882, Sumpf 974..1600, the others 1000..1600 m. 15 % of the lengths are short since 2026-12-31: "Short stretches" below.
- **Driver and set** (only the daily since point 2, next section): xorshift32, started from fmix32 (`ch_mix`) of the seed (random) or of day | 80000000h (daily): character % 7,
  set % 64, again while it is in `CH_PAIR_OUT`. So the daily's driver and set do not hang on its seed: typing the seed of a daily
  challenge gives its stretch with another driver and set. **`ch_draw` reads CH_DAY**: who draws another challenge than the one
  shown sets CH_DAY too and sets it back (`chl_build`, frame +54h). In Python: `challenge_draw(seed, day)`, `challenge_medals(seed, day)`.
- **Daily** (`ch_daily_seed`, `challenge_daily_seed`): r = day * 40503 % 100000 (no repeat in 100000 days, 273 years); track
  (o + (day & 7) * s) & 7 with o even and s odd from the number of the block of eight days: all eight tracks per block, never the
  same track two days running. **Random**: 100000 + fmix32(GetTickCount) % 800000.
- **Typing**: `ch_parse` skips spaces, then wants exactly six digits 100000..899999; longer texts stay free for later versions.
  `name_char` also takes the space. Space is "menu select" too, which moves from the field to *Weiter*: `seed_update_field` runs the
  game's page update and puts the selection back on the field (item 1) when the text grew.
- **Old data**: the list is the new file `challenges2.dat` (`challenges4.dat` since point 3) (`STR_CHL_FILE`; the old `challenges.dat` is left alone), the marker of
  today's best is `DAY2` (`DAY4` since point 3). The ghost hooks load a phantom only when CH_BEST != 0, so an old `daily-<day>`, `chal-current` or
  `chal-<number>` file never shows.
- **Tests** (1.14-pre224): `challenge_seeds.py draws`: all 800000 seeds and 100000 days equal Python in every bit (track, start, length,
  driver, set), 800000 different stretches, 25 s. The medals are 1/100 s off for 433 of 800000 and 65 of 100000: the game adds 24-bit
  floats, Python 53 bits. `type` presses the real keys (`TB.real_press`) and needs `real_select`: a test build's name page reads
  "menu select" from `NAME_STUB`, not from the keys. `old`: "no phantom" is gp+54h = 0; `F.ghost_char` names a second car
  even without a phantom (same without any old file).
- **A bug the real keys showed**: the game passes `name_char` a word whose high byte is left over on its stack (ToAscii writes one byte),
  so `cmp eax,20h` failed in some frames; it reads the byte now (`movzx`).
- **Random parts of older tests, the same on the build before** (`times medals`, `pics race`): the test kart drives straight on and
  gets stuck on some draws (3 of 18 with the new build, 2 of 18 with the one before), and *Tanne_UV.bmp* / *snow.bmp* are in the menu's textures now and then after a race.

## Preset and driver leave the seed (1.14, point 2 of the challenge rework, #45, 2026-12-24)

User (2026-12-23/24): the about 20 standard presets, no own ones; the player chooses preset and driver; the 64 sets at most for the
daily; best time and medal per preset, not per driver; the daily keeps its given driver.

- **The choice**: `CH_PICK` = DAILY_ENTRY + 10h in settings.dat: bits 0..7 the preset, 8..15 the driver (FFh: the player's own one),
  16..31 the marker "PC"; without the marker 250 cc and the own driver. `ch_pick_get` reads it, `ch_pick` gives the driver,
  `ch_pick_preset` writes `CH_PRESET`. In a challenge the own driver is in `CH_SAVE`, not in GameParameters.
- **`ch_draw` reads CH_DAY and CH_PRESET** (0x8851F4). Random: the preset from CH_PRESET (a number that is none, from a damaged list file, becomes
  250 cc), the driver from the pick. Daily: both from the day, and CH_PRESET is set (−1 with a set). `chl_build` saves and
  restores CH_DAY and CH_PRESET around the rows it draws. `CH_SET` is the column of the pace tables: 0..63 a set, 64 + the preset.
- **Free places in CH_DATA**: +B0h..+F3h belong to the stats (`RT_*` in extras.py). The two new fields were there at first: every race wrote over
  them, and only the game showed it. `test_runtime_fields_apart` compares all names now. Free: +FCh.
- **Daily** (`challenge_day_tuning`): of the days 2n and 2n + 1 one has a preset (one of the 15 of `CH_DAY_PRESETS`, 16 up to pre231: without Maximale Energie, 50 cc, 100 cc, Federgewicht, Schnecke),
  the other one a set. 2026-12-24 is Rakete, 2026-12-25 a set.
- **An entry = seed + preset** (`challenges3.dat`, `challenges4.dat` since point 3): the last dword is driver | version << 8 | (preset + 1) << 16, 0 = a set. `chl_find`
  compares day, seed, version, preset and sets CH_BEST, CH_SAVED and `CH_BESTCHAR` (0x8851F8, who drove the best time).
  Phantoms: `chal-<seed>-<preset>.mhk2`. The marker of today's best is `DAY3` (`DAY4` since point 3).
- **The phantom's driver**: at the load `ch_ghostchar` (CH_BESTCHAR in place of the header of the track's phantom). "Rennen wiederholen" does not load:
  the car reset 0x437000.. builds each car's model again from its name (car +280h), so `ch_ghostcar` (0x437048) gives the phantom's car
  the driver and the folder name (`CH_CAR_NAMES`) of the best run. Looked at: Moorhuhn's phantom, Kröt drives and wins, then Kröt's phantom.
- **No medals** (until point 3, next section): `CH_PACE_PRESET` (track x preset, lap times) and `CH_PACE_PRESET_LOSS` in `consts/presets.py` were 0. Lap time 0 gives CH_MEDALS 0, 0, 0, and
  then the pages, the HUD's next medal, the pause page, the result and the colours leave the medals out; the driver cheers; the stats count
  a challenge without a medal. Point 3 only fills these two tables. The driver's factor counts for the daily only.
- **The rows** (point 4 added the choice and the offers, items 9..12; one higher each since the fourth tab): page 22h items 7 (preset) and 8 (driver), arrow items on Zufall, labels on Täglich (so the keys skip them); page 23h item 11 the driver
  below the list (a label while a daily entry is selected). Left / right / a click on an arrow, R, Entf (`ch_row_input`). A change draws the same seed again.
  Rows 152 + 25 * n, the driver 248, the count right of it at x 222 (left it lay behind the track's picture), the lines 32 lower than on 22h.
- **Tests**: `challenge_presets.py` (new). `F.pick`, `F.put_pick`, `F.python_draw` for the choice.
  The test kart does not steer: seed 341 720 (Insel, a straight start) in place of a random one.

## Medals per preset (1.14, point 3 of the challenge rework, #44 #45, 2026-12-24)

- **Measured**: 160 races (20 presets x 8 tracks, `stretch_pace.py --sets presets`, columns 64..83 of the pace tables), 68 more of the
  uncertain pairs. Old sets repeated came out at 0.98..1.02 of their table, so the table of the sets still holds.
- **Reference** = ((C(end) - C(start)) x `CH_PACE_PRESET` x `CH_PACE_REACH` + `CH_PACE_PRESET_LOSS`) x CHAR (daily only); 0.90 / 1.00 / 1.12.
  Since 2026-12-25 at least the full-throttle limit, section "The full-throttle limit of the medals".
  `CH_PACE_PRESET` stays the **pure measured lap** (points 4 and 5 want the pace), REACH is a factor of its own.
- **Shape**: the track's shape is 2.2 % off in the middle, 90 % within 5.4 % (pairs that are not out). 26 pairs whose worst tenth is off by more
  than 7 % have their own (`CH_PACE_OWN`): more rows of `ch_cum_tab` behind the 8 tracks, the byte table `ch_cum_row` (track x column) names the
  row. Repeated races, each foretold by the others of its pair: 2.6 % in the middle, 90 % within 10.6 %.
- **Gold in reach** (`pace_reach.py`): the slow presets drive at full speed nearly everywhere, the computer karts leave no 10 %. Without REACH 17 % of
  the stretches had a gold beyond the limit (Schnecke nearly all; 250 cc about half on several tracks). The limit is the faster one of the flat
  top speed (mean of the drivers) and the karts' best pieces (5 % quantile per 1/64). REACH is 1.00..1.22 (Schnecke on Insel), 0 % below it now.
- **The flat top speed is no limit by itself**: golds need up to 1.22 times it (300 cc on Sumpf and Moorhuhn X). Karts drove whole stretches in one
  go at 1.22 (300 cc, Moorhuhn X) and 1.33 times it (Federleicht, Burg): downhill, and through the inside of the bends against the
  measured path (one 1/64 on Burg and Sumpf is 1.7 to 2 times as fast for every kart). `pace_passes.py`: the 54 fastest golds are 0.948 of
  the best unbroken pass in the middle.
- **No medals** (0 in `CH_PACE_PRESET`; since 2026-12-26 every pair of the 19 presets has some, section "Medals for every pair"): Schwergewicht and Maximale Energie on Fabrik (one kart got through every part), Glatteis on Bergwerk and
  Maximale Energie on Winter (error of a foretold race 11 % and 10 %), Maximale Energie on Ägypten, Bergwerk, Burg, Sumpf (bronze 10, 34, 13, 14 %
  faster than the best unbroken pass of 18 to 24 karts, in the middle; `NONE_PASS`). Rather none than a wrong one. Laps below, marked **.
- **Out of the daily** (`CH_PRESET_OUT`, bit = preset, 14 pairs; 8 without Maximale Energie, which left the challenges in 1.14-pre232, next section): these 8, the pairs with a share of the top speed below 0.8 of the track's usual one
  (Glatteis on Moorhuhn X, Winter, Ägypten, Sumpf) and Mondfahrt on Winter and Bergwerk (repeated laps +-6 %). `Zufall` may still have them, with medals
  where they exist. Point 4 can use the same table for its offers.
- **Driver x track**: the Schneemann is 0.963..0.993 in clean pace on every track, the other drivers' factors vary by 1 to 2 % too; with falls and hits
  the Schneemann is 1.018, on Sumpf 1.02. So no factor per track explains the 44 tries of 2026-12-12: the computer karts do not see it (their
  Schneemann is among the fastest on Sumpf, with set 39 too). The case is solved by leaving it out: `CH_CHAR_OUT`, Schneemann not on Sumpf in the
  daily. That rests on the user's tries, not on the races. `CH_PACE_CHAR` counts for the daily only (new values 2026-12-31, section "Medals of the drivers and the symbols of the groups").
- **The daily draw** draws the driver, the preset or the set again while its bit is set (`ch_draw_driver`, `ch_draw_day_preset`; Python
  `challenge_day_tuning`). So other days have other challenges: marker `DAY4`, list `challenges4.dat`, no old best time or phantom shows.
- **The 64 sets** on Moorhuhn X and Burg, and the first races of the user with the presets: section "The full-throttle limit of the medals".
- **English builds**: `challenge_flow.py` and `challenge_saved.py` compared German words and failed there (until point 4, `F.use_words`).
- **Seen, not changed**: the pause page's line "Top speed, Strecke, Fahrer" (German, scale 0.5) is as wide as the screen with Schneemann.
- **Tests**: `test_medals_of_every_pair`, `test_gold_in_reach` (max 1.25, at most 10 % above 1.05 times the flat top speed; 17 % without REACH),
  `test_pace_rows`. `F.fake_pace` and `F.pace` are gone: `pace` would have hidden the real tables.

Pace: measured flying lap (s) / average km/h / share of the top speed (%); * not in the daily, ** no medals (0 in `CH_PACE_PRESET`).

| Preset | Moorhuhn X | Winter | Insel | Ägypten | Fabrik | Bergwerk | Burg | Sumpf |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 50 cc | 61.8 / 129 / 104 | 64.1 / 101 / 81 | 87.8 / 117 / 94 | 103.0 / 119 / 95 | 45.6 / 99 / 80 | 77.7 / 122 / 98 | 84.7 / 124 / 99 | 70.5 / 124 / 100 |
| 100 cc | 51.4 / 156 / 104 | 56.0 / 116 / 77 | 75.4 / 137 / 91 | 89.0 / 138 / 92 | 39.6 / 114 / 76 | 66.1 / 144 / 96 | 70.0 / 150 / 100 | 58.2 / 151 / 100 |
| 150 cc | 46.0 / 174 / 100 | 50.8 / 128 / 74 | 66.7 / 154 / 89 | 80.7 / 152 / 87 | 36.4 / 125 / 72 | 59.3 / 160 / 92 | 62.5 / 167 / 96 | 51.4 / 171 / 98 |
| 200 cc | 41.0 / 195 / 98 | 45.0 / 144 / 72 | 59.8 / 172 / 87 | 72.8 / 168 / 85 | 32.4 / 140 / 71 | 53.4 / 178 / 90 | 54.8 / 191 / 96 | 47.2 / 186 / 94 |
| 250 cc | 38.5 / 208 / 98 | 41.6 / 156 / 74 | 56.8 / 181 / 86 | 69.5 / 176 / 83 | 30.7 / 148 / 70 | 49.4 / 192 / 91 | 52.6 / 199 / 94 | 44.2 / 198 / 94 |
| Rakete | 28.4 / 282 / 88 | 26.8 / 242 / 75 | 44.6 / 231 / 72 | 53.0 / 231 / 72 | 25.3 / 179 / 56 | 40.7 / 234 / 73 | 36.2 / 289 / 90 | 36.2 / 242 / 75 |
| Formel 1 | 29.9 / 268 / 85 | 28.5 / 227 / 72 | 45.5 / 226 / 71 | 54.3 / 226 / 71 | 24.8 / 183 / 58 | 39.2 / 242 / 77 | 36.8 / 284 / 90 | 37.0 / 237 / 75 |
| Rallye | 42.9 / 187 / 97 | 40.1 / 161 / 84 | 56.3 / 183 / 95 | 77.9 / 157 / 81 | 31.4 / 145 / 75 | 51.2 / 186 / 96 | 50.7 / 206 / 107 | 45.5 / 193 / 100 |
| Glatteis | 55.6 / 144 / 68 * | 51.1 / 127 / 60 * | 65.2 / 158 / 75 | 109.2 / 112 / 53 * | 33.1 / 137 / 65 | 57.3 / 166 / 78 * | 55.0 / 190 / 90 | 70.1 / 125 / 59 * |
| Bremsversagen | 37.8 / 212 / 95 | 36.9 / 176 / 79 | 55.1 / 187 / 84 | 65.9 / 186 / 84 | 28.1 / 161 / 72 | 49.6 / 192 / 86 | 50.7 / 206 / 93 | 44.6 / 197 / 88 |
| Schwergewicht | 38.2 / 209 / 98 | 42.0 / 154 / 72 | 54.6 / 188 / 88 | 69.5 / 176 / 83 | 32.5 / 140 / 66 * | 49.9 / 190 / 89 | 53.2 / 197 / 92 | 46.0 / 191 / 89 |
| Federgewicht | 50.3 / 159 / 101 | 47.3 / 137 / 87 | 71.8 / 143 / 91 | 83.0 / 147 / 94 | 37.8 / 120 / 76 | 62.7 / 152 / 97 | 68.2 / 153 / 98 | 56.2 / 156 / 99 |
| Federleicht | 32.2 / 248 / 102 | 32.2 / 201 / 82 | 51.5 / 200 / 82 | 59.2 / 207 / 85 | 26.1 / 174 / 71 | 41.4 / 229 / 94 | 39.6 / 264 / 108 | 41.9 / 209 / 86 |
| 300 cc | 32.6 / 246 / 111 | 34.9 / 186 / 84 | 46.4 / 222 / 100 | 64.0 / 191 / 86 | 27.0 / 168 / 76 | 44.4 / 214 / 96 | 46.3 / 226 / 102 | 38.0 / 231 / 104 |
| Schnecke | 110.7 / 72 / 102 | 111.1 / 58 / 82 | 150.0 / 69 / 97 | 176.2 / 69 / 98 | 75.5 / 60 / 85 | 133.2 / 71 / 101 | 149.7 / 70 / 98 | 121.3 / 72 / 102 |
| Wahnsinn | 31.1 / 257 / 93 | 33.4 / 194 / 70 | 46.8 / 220 / 80 | 58.8 / 208 / 76 | 22.8 / 199 / 72 | 39.3 / 242 / 88 | 38.5 / 272 / 98 | 37.2 / 235 / 85 |
| Mondfahrt | 38.8 / 206 / 98 | 45.9 / 141 / 67 * | 68.6 / 150 / 71 | 80.5 / 152 / 72 | 37.0 / 123 / 58 | 54.6 / 174 / 82 * | 52.3 / 200 / 95 | 49.2 / 178 / 84 |
| Mondrakete | 28.3 / 283 / 85 | 27.6 / 235 / 71 | 43.1 / 239 / 72 | 52.3 / 234 / 70 | 23.8 / 190 / 57 | 37.4 / 254 / 76 | 34.7 / 301 / 91 | 35.1 / 249 / 75 |
| Jupiter | 42.4 / 189 / 102 | 41.3 / 157 / 85 | 62.2 / 166 / 90 | 71.3 / 172 / 93 | 31.2 / 145 / 79 | 52.5 / 181 / 98 | 58.5 / 179 / 97 | 47.1 / 186 / 101 |
| Maximale Energie | 18.9 / 424 / 88 | 22.2 / 292 / 60 ** | 32.7 / 315 / 65 | 49.4 / 248 / 51 ** | 37.8 / 120 / 25 ** | 32.4 / 294 / 61 ** | 28.3 / 369 / 76 ** | 27.2 / 322 / 67 ** |

## Free or three offers (1.14, point 4 of the challenge rework, #45, 2026-12-24)

- **Two modes on Zufall**: the row *Auswahl* (*Alle Vorlagen* / *Drei Angebote*, English *Choice*: *All presets* / *Three offers*), above the
  preset and the driver. Kept in `CH_MODE` = CH_PICK + 4 (settings.dat 0x2BC0): `CH_MODE_OFFERS` ("OFR3"), anything else = all presets, the default.
  `CH_PICK` keeps the free preset meanwhile. `ch_mode` gives 0 / 1.
- **The offers**: once a frozen table per seed (`CH_OFFERS`, `ch_offers`, `offer_tables.py`, `draw_snapshot.py offers`), gone since package 7. Zufall and two players draw theirs at random (`offers_roll`), see "Mix 1 to 64" at the end.
- **Maximale Energie is out of the challenges** (since package 6 the player may choose it on Zufall and Gespeicherte, without medals; still out of the levels, the daily and the offers) (user, 2026-12-24: "max. energie können wir komplett aus den challenges rausnehmen, das macht hier
  keinen sinn"; 1.14-pre232). `CH_PRESETS` (consts/presets.py) is **the one list of the presets a challenge may have**, 0..18, `CH_N_PRESETS` = 19;
  points 5 and 6 use it too. It must be the start of `TUNE_PRESETS` (asserted), because the code compares with the count and the pace tables have a column
  each: a new preset for the challenges behind number 19 needs a mask instead. No number changed; the tuning class keeps the preset.
- **What is left of it**: any number that is none of them counts as 250 cc: `ch_pick` (the kept choice; the stored number stays until another is chosen), `ch_draw`
  (an entry). The list's row says 250 cc without its time (`chl_build`); `chl_find` does not match it, so no best time, no phantom, and a run does not
  write into it. *Löschen* works on the raw entry and removes `chal-<seed>-19.mhk2` too.
- **The daily's draw** takes its number % `CH_DAY_SLOTS` (16) as before and again for place 15, which was Maximale Energie. So only the days that had it changed
  (182 of 20000, same driver), none from 40 days before to 60 days after 2026-12-24: `DAY4` and `challenges4.dat` stay.
- **Pace tables**: 19 columns, 25 own shapes, 2 pairs without medals (Schwergewicht on Fabrik, Glatteis on Bergwerk), 8 pairs out of the daily. Computed again from the
  runs without the preset: the same `CH_PRESET_OUT`, repeated races 2.2 % in the middle, 90 % within 9 % (laps within 0.7 % of the table, which stayed).
- **Which trios**: the presets of `CH_DAY_PRESETS` that are not in `CH_PRESET_OUT` and have a pace. Lap times within 10 %, up to 15 % for a preset that would
  come up in fewer than 3 trios. At most one step of the cc ladder (150, 200, 250, 300 cc) and not Rakete with Formel 1, unless a preset has no other
  partner. Rows chosen by a local search for even shares: 52 of 256 rows are above 10 %, the widest is 1.145.
  Each suitable preset is in 9 to 28 % of its track's rows, at each of the three places about equally often. 12 to 22 different trios per track.
- **Left out**: 150 cc on Winter (nearest trio 21 % apart).
- **The offer chosen is not stored**: `ch_offer_cur` looks for CH_PRESET among the offers of CH_SEED0. `ch_pick_preset` (eax = seed, keeps all registers) sets
  CH_PRESET for the next draw: the first offer, or the free preset. So a new seed (Zufall again, typed) and a change of the mode start at the first offer.
- **Entries, medals, phantoms**: untouched, seed + preset. An offer and the same preset freely chosen are one entry.
- **The page** (since the fourth tab each item is one higher): item 9 the mode (arrow item, on Zufall only), items 10..12 the offers (buttons, green = drawn, only in their mode; item 7 is an empty label
  then). Heights: see *One layout and one behaviour* below. Keys: tab, choice, preset or the offer drawn, driver, *Weiter*
  (`ch_row_way`, `ch_down`). On an offer left / right takes the next one at once, round; Enter or a click takes the selected one; Enter on the one drawn goes to the driver;
  R another one, Entf the first (`ch_offer_input`). In the row of the mode every key takes the other mode, Entf all presets.
- **For another page**: `ch_offer_row` (esi = menu; it takes the offers from `km_offers` and the preset from CH_PRESET)
  adds the three buttons behind the items so far, so it does not depend on the challenge drawn. `ch_offer_input` and `ch_offer_cur` are Zufall's: they use CH_SEED0 and the items
  from `CH_ITEM_OFFER0` on, so another page needs its own input (or these two with the first item as a parameter). Free text ids: from 1285 on (look for a gap in texts.py first).
- **A trap**: the first build showed "Auswahl:" as the page's title: the new text key `ch_mode` replaced the old one of that name in `TEXTS`, and Python says nothing.
  The pictures showed it, no check did. `test_no_key_twice` finds it now.
- **English builds**: `challenge_flow.py` and `challenge_saved.py` take their words from the build (`F.use_words(build)`, `F.w("Speichern")`): the German text and the build's
  text of the same id are cut into the same pieces. The game's own texts (*Rennen wiederholen*, *Hauptmenü*) stay German.
- **Tests**: `challenge_offers.py` (new), and until package 7 a fixture with the offers of 416 seeds.
  On 1.14-pre232, German / English builds, 0 failed unless named: `challenge_offers.py` keys 58 / 58, look + mouse + race 45 / 45, seeds: 256 seeds, one per row and
  track, each / each; `challenge_presets.py` keys 48 / 48, race 36 / 36, medals + nomedal 58 / 58, old 8 / 8, gone 22 / 22; `challenge_flow.py` 53 / 53, `--random --draws 60`
  48 / 48; `challenge_saved.py` 80 / 80; `menu_markers.py menu` ok / ok; German only: `challenge_presets.py days` (60 days in the list, 30 of them with the daily's new skip, as in Python), `challenge_tabs.py` 46, `stay` 64, `challenge_times.py` 74, `challenge_seeds.py type` 10, `old` 14,
  `challenge_pics.py` 94 with 1 failed: the known *snow.bmp* / *Tanne_UV.bmp* in the menu's textures after a race. On pre231 only: the other parts of `challenge_tabs.py` (`pages`, `empty`,
  `enter`, `enter0`), `click_test.py`, `mouse_pages.py`, `hotkeys_test.py` off and hint.
- **Not run**: `challenge_seeds.py draws` and `challenge_presets.py look` (both use VirtualAllocEx, forbidden for that session). Nobody has played the offers yet.
- **Traps of the tools**: `labels.json` of a build folder was used even when the exe was newer (`F.labels` writes it again now); the English `challenge_tabs.py` read the page in the
  frame of a click once, with three games running (it waits up to 1.5 s now).

## The challenge pages after the first try (1.14, before point 5 of the rework, #45, 2026-12-24)

User (2026-12-24): "nach dem race nicht ins hauptmenü sondern zurück zu den challenges wo man das race gestartet hat"; "in random vorlagen sind die nicht
richtig sortiert (wie in erweitert page)"; "tuning die werte unten nur geänderte Werte darstellen"; "bei der strecke noch die minimapp inkl. markierung statt
1255m ab 14% darstellen und sowieso das weglassen, was schon die bilder der strecke/fahrer anzeigen (werde aber später eh noch das UI überarbeiten)". Commit 304e0ac.

- **The way back**: the game builds page 0 after a race. With a challenge on, `main_build` puts the page of `km_chpage` in its place (22h, 23h, 30h: `ch_return`).
  GameParameters holds the player's own settings again at that point (the game writes them back), so the challenge is armed and drawn anew; CH_DAY, CH_PRESET, CH_VER,
  CH_SEED0 survive the race. The buttons of pages 0Ah, 0Bh, 0Fh get `TXT_CH_RETURN` (*Herausforderungen* / *Challenges*) in place of *Hauptmenü*.
- **Order**: `CH_PRESET_ORDER` (consts/presets.py) = the columns of the tuning page; `step_order_chal`. No number changed, the seed's offers keep their places.
- **Values**: `values_list()` in model.py / the pages: only those that differ from 250 cc, the top speed always; none: *Standardwerte* / *Default values*.
- **The map** (payload/challenge_map.py): the game's own path object loads the track's edges from the archive at run time (`ch_map_load`), 128 pieces, drawn with the race's
  textures. The largest difference to the race's minimap on the 8 tracks: 1.4 % of the map. The metres stay on the pause page and in the rows of *Gespeicherte*.
- **Left**: the pause page's line "Top speed, Strecke, Fahrer" reaches nearly to the edges of the screen with the longest names.

## The tab Level (1.14, point 5 of the challenge rework, #45, 2026-12-24)

- **Three lists on page 30h** (`payload/challenge_level_page.py`, `lv_build`, `lv_update`): the 48 levels, the 24 levels of the month and those of the month before (`km_lvlist` 0..2, since 1.14-pre267; before 50 levels and 30 stretches in two lists; kept while the game
  runs). Tabs *Level* | *Täglich* | *Zufall* | *Gespeicherte* (`CH_TAB_*` = 0..3, texts 1287..1294); the challenges open on *Level*, its tab selected. Items 0..16 as page
  23h (8 rows, buttons, tabs, driver), 17 the list (arrow item), 18 the pager (arrow item), 19 the preset, a label (until package 6c 19..21 the offers of a month's level).
- **The table** `CH_LEVELS` (consts/levels.py): one line per level, seed and preset name. To re-sort: move lines, run the unit tests, put the new number into `LEVELS_CRC`
  (test_challenges.py), look at `level_table.py`. The tests want: 48 different stretches, presets with sure medals on the track, no track twice in a row, 6 packs of 8 with each track once.
- **The packs** (1.14-pre267, `test_table_packs`): in every pack the tracks come as Moorhuhn X, Winter, Insel, Ägypten, Fabrik, Bergwerk, Burg, Sumpf. Level n of a track is its n-th by difficulty in the
  old table, with two swaps by hand: Insel, Schwergewicht (356716) before 250 cc (301416), because it is shorter; Bergwerk, Rallye (676142) before Schwergewicht (660037), because it is easier. Two went:
  441033 (250 cc, Ägypten, the user's wish) and 306290 (Jupiter on Insel: a slow preset late in the table and the loosest medals, bronze / best pass 1.35).
- **How they were picked**: by the recorded computer races (`runs/medals`): 90 % shape error of the pair at most 7.3 %, not in `CH_PRESET_OUT`, bronze at least 10 % slower than the
  best pass, silver 0.95 to 1.13 of the fastest tenth, at least 4 passes. Stretches get longer and faster with the number. 575846 (level 21, 30 in the first table) was chosen by hand. The table is below.
- **Open** (`lv_scan`; `challenge_levels_open()` in Python): the first, one with a medal, the one behind a medal, all with *Alles freigeschaltet*. So a level with a medal stays open after a
  re-sort. A locked one: grey, *Gesperrt* in place of the time and of *Weiter*, the reason in the place of *Speichern* (package 5).
- **The times** (`payload/challenge_levels.py`): `data\Phantom\levels1.dat`, the entry format of `challenges4.dat`: day 0 = a level, C0000000h | month = a month's level (80000000h before 1.14-pre267, so old entries never match); the field of the
  track = the number of the phantom file. Phantoms `level-<seed>-<preset>.mhk2` (one per level) and `month-<1..48>-1.mhk2`: its number is `challenge_month_slot` = ((month & 1) * 24 + k) * 3 (until package 6c + offer, so -2 and -3 too). Both belong to seed + preset, so a moved line keeps
  its time. `settings.dat`, `challenges4.dat` and `DAY4` are unchanged.
- **One best time everywhere**: `chl_find` ends with `lv_find`: the faster one of the saved entry and the level's entry, `km_lvsrc` says whose phantom (`ch_phantom_src`). Only a race
  from the tab makes a new entry in levels1.dat (`lv_put`; from other tabs it only improves one that is there). So a typed seed opens nothing. A faster time of a saved entry counts for a level
  that is open, and `lv_scan` copies it with its phantom, so deleting the entry changes no level.
- **The month**: number = year * 12 + month - 1 (UTC, `lv_now`, `challenge_month`); level k (0..23) = track k % 8 + 1 with the stretch of day `month * 32 + k` (`challenge_month_seed`), so three per track. Even and odd months have their own half of
  the 144 numbers, so a month writes over the one two months ago, entry by entry, and never over the month before. With the clock set back, a race can write over a newer month's entry with the same number. *Speichern* copies time and phantom to Gespeicherte.
- **Names 1.1 to 6.8** (#35, 2026-12-29; user: "statt 1-8, 9-16, 17-24 lieber 1.1-1.8,2.1-2.8,3.1-3.8 etc. dann könnte man später einfacher neue tracks hinzufügen"): group . track, of a month 1.1 to 3.8.
  Only the name: seeds, ids, medals, files and the recorder's json keep 1..48. `lv_nums` (eax = number -> eax = group, ecx = track; `challenge_level_number` in consts/challenges.py) goes before each text with a level:
  `lv_name`, a row of the list (its name is in the record now, `R_NAME`, as in the week, and has no space before the «: the French one touched the track), `TXT_LV_WHY`, `TXT_CH_R_WON` + 1. The pager of the levels has its own text, "2.1-2.8 (2 von 6)" (`TXT_LV_PAGER_LEVELS` 1299,
  `lv_build_pager`); `ch_pager` is only for *Gespeicherte* now ("Nr. 9", "9-16 von 50"). With a ninth track, a group has more than `CHL_ROWS` levels: then `lv_nums`, the pager and the seeds' first digit need a change.
- **CH_LEVEL** = 0x8851FC (0 none, 1..48, month << 8 | 1..24; `lv_id`, `lv_of`, `lv_name`): the pause page's head line and the recorder's json (`level`, or `month` and `month_stretch`).
- **After a race** (`lv_return`): the level driven stays selected, also after its first medal (until f83e1de the next one was), and its row has the selection, see *Back in the list* below. When the month ended meanwhile, its list is now the month before, with the same place, and *Nächstes Level* still
  starts the next one; only a month that is gone leads to this month's first level.
- **Layout**: since 1.14-pre258 the same as on all other tabs, see *One layout and one behaviour* below.
  The game's own text 401 is "Winter " with a space at its end, in both languages. Since 1.14-pre262 `text-20.csv` has it without the space, so it is
  right on every page (before, only `lv_build` cut it).
- **For point 6** (two players): `chl_find` + `lv_find` give best time, driver and phantom source of any seed + preset; a race for two should not go through `lv_put` / `ch_promote` unless
  its times are meant to count. `ch_offer_row` / `ch_offer_input` work on any page now (`km_choff` = the first offer's item). Free: text ids from 1310, page 31h; `CH_DATA` is full (0x8851FC was the last dword),
  the section .mod200d is 4000h long now with room left; the item block for a page like the lists is 0..12.
- **Tests of the packs and the two months** (1.14-pre267, 0 failed): 378 unit tests; patch-check 29814 instructions, 0 mismatches (German, English). `challenge_levels.py`: look + keys + mouse 57, month 36, old + year 46, race 27, open and saved without a failure, all 9 (English);
  `challenge_next.py`: month + last 31, pause 19, level 34, mouse + pause_saved 46, saved + others + saving 60; `challenge_tabs.py` 51, `challenge_back.py` 104, `challenge_driver.py` 115, `challenge_layout.py` 53. New parts: `year` (a race over the end of the year, a month
  skipped, the clock set back), `all` (seed, preset and name of all 96 against Python), `old:<build folder>` (files driven with a build from before pre267).
- **Trap, a slow time in a test**: level 1 (110478) starts on a slope. A kart that only waits there rolls off the road, and the race never ends. `L.drive` holds its velocity at 0 while it waits. The way itself takes 3.0 to 5.5 s of the time, and
  silver to bronze are only 3.1 s: the wait is the middle of both minus 4.4 s.
- **Trap, one build folder**: `F.labels` patches the build folder anew with the working tree. Two tools at once on the same folder write over each other's label file (JSONDecodeError), and an old build becomes a new one. Give each its own copy.
- **Month tracks**: the three stretches of a track in a month overlap as often as random pairs do (26 % against 28 % share more than 70 %).
- **Tests of the first build**: 357 unit tests; patch-check 27864 instructions, 0 mismatches (German, English). `challenge_levels.py`, 0 failed: race 18 / 18 (German / English), keys 38 / 38, month 23 / 23,
  saved 14 / 14, mouse 13 / 13, open 26 / 26. The others, 0 failed at the end: `challenge_back.py` back 48, order + modes + map0 26; `challenge_tabs.py` 51, stay 84, pages 52, empty 79, enter 57;
  `challenge_flow.py --tuned` 57, `--random --draws 40` 52; `challenge_saved.py` 80 / 80; `challenge_presets.py` old + gone + days 31, race + medals + nomedal 94, look + keys 89;
  `challenge_offers.py` keys 58, look + mouse 23, race + seeds0 25; `challenge_times.py` 74; `challenge_pics.py` 94 (the known *Tanne_UV.bmp* / *snow.bmp* failure did not come this time); `challenge_seeds.py` type + old 24;
  `menu_markers.py` ok; `nav_test.py` 25; `click_test.py` 6; `e2e_race.py` 4:0:341720 5:0:0 0 problems; `kart_size_test.py` 200 on Insel ok; `combos_fall.py` 7:40:7:4:0 three times ok (19 falls).
  After most of these, only the distance of "Q / E" on *Zufall* and *Gespeicherte* changed; keys (German) and `challenge_tabs.py pages` (English) ran again on that build. `challenge_seeds.py draws` (0 to 2) ran on part A's build.
- **Trap, the texts**: 304e0ac gave the text ids 109, 195, 229, 269 and 725 another format (`%s` where a number was). An exe from then on with a `text-20.csv` from before it crashes when the challenges open.
  Release zip and deploy hook always bring both. The sandbox's own text file is old: tools on `item_base.Sim` (`combos_fall.py`) put the build's there and the old one back (since 2026-12-25); for other tools put it there first, or the test game dies.
- **`combos_fall.py` in mode 4** can end without a fall: setting the kart down over water may carry it past the finish. Another `--seed` helps.
- **After a mouse move**, a page opens without a selection for up to 3 s, and left / right do nothing until up or down selects an item. It was so before the tab Level too.
- **Not checked**: nobody has driven the levels yet; the times rest on computer karts. The order from about the second pack on is a guess of the difficulty.
- **Tools**: `challenge_levels.py`, `level_table.py`, `challenge_back.py` (new). `classtest.km_field(name)` without an exe reads the section table of
  the game started last (`ghostlib.Game.last_exe`, since 2026-12-25), and only without a game that of `ghost_new.exe`, which may be an older build.

| Level | Seed | Preset | Track | Metres | Gold | Silver | Bronze | Bronze needs | Top speed | Bronze / best pass | Passes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 110478 | 150 cc | Moorhuhn X | 1159 | 23.46 | 26.07 | 29.19 | 143 km/h | 174 km/h | 1.21 | 6 |
| 2 | 279680 | 250 cc | Winter | 800 | 16.46 | 18.28 | 20.48 | 141 km/h | 211 km/h | 1.25 | 10 |
| 3 | 313537 | 150 cc | Insel | 1210 | 24.98 | 27.76 | 31.09 | 140 km/h | 174 km/h | 1.23 | 6 |
| 4 | 408024 | 200 cc | Ägypten | 1094 | 20.82 | 23.13 | 25.91 | 153 km/h | 198 km/h | 1.17 | 12 |
| 5 | 582488 | Jupiter | Fabrik | 610 | 13.72 | 15.25 | 17.08 | 129 km/h | 185 km/h | 1.19 | 8 |
| 6 | 606780 | Jupiter | Bergwerk | 1096 | 20.25 | 22.50 | 25.20 | 157 km/h | 185 km/h | 1.31 | 12 |
| 7 | 799437 | 150 cc | Burg | 1043 | 22.16 | 24.62 | 27.57 | 136 km/h | 174 km/h | 1.16 | 8 |
| 8 | 810866 | 150 cc | Sumpf | 1459 | 29.66 | 32.96 | 36.91 | 142 km/h | 174 km/h | 1.25 | 12 |
| 9 | 124928 | 200 cc | Moorhuhn X | 1306 | 24.67 | 27.41 | 30.70 | 153 km/h | 198 km/h | 1.25 | 12 |
| 10 | 257412 | 300 cc | Winter | 873 | 14.19 | 15.77 | 17.66 | 178 km/h | 222 km/h | 1.18 | 8 |
| 11 | 356716 | Schwergewicht | Insel | 1012 | 19.08 | 21.19 | 23.74 | 153 km/h | 213 km/h | 1.23 | 10 |
| 12 | 467148 | Bremsversagen | Ägypten | 1227 | 21.59 | 23.98 | 26.86 | 165 km/h | 223 km/h | 1.26 | 10 |
| 13 | 555586 | Federleicht | Fabrik | 592 | 12.14 | 13.49 | 15.11 | 141 km/h | 244 km/h | 1.16 | 8 |
| 14 | 676142 | Rallye | Bergwerk | 1027 | 18.39 | 20.43 | 22.88 | 162 km/h | 193 km/h | 1.21 | 9 |
| 15 | 727496 | 200 cc | Burg | 1202 | 22.69 | 25.21 | 28.24 | 153 km/h | 198 km/h | 1.20 | 9 |
| 16 | 846854 | 200 cc | Sumpf | 1512 | 27.59 | 30.65 | 34.33 | 159 km/h | 198 km/h | 1.25 | 12 |
| 17 (until 2026-12-31; now Formel 1, 15.81 / 17.57 / 19.68) | 187944 | Mondfahrt | Moorhuhn X | 1215 | 22.19 | 24.65 | 27.61 | 158 km/h | 211 km/h | 1.13 | 5 |
| 18 | 282477 | Bremsversagen | Winter | 1051 | 20.93 | 23.25 | 26.04 | 145 km/h | 223 km/h | 1.18 | 5 |
| 19 | 301416 | 250 cc | Insel | 1347 | 26.55 | 29.50 | 33.04 | 147 km/h | 211 km/h | 1.23 | 12 |
| 20 | 441878 | Schwergewicht | Ägypten | 1255 | 24.40 | 27.11 | 30.36 | 141 km/h | 213 km/h | 1.15 | 10 |
| 21 (until 2026-12-31; now Mondfahrt, 23.93 / 26.59 / 29.78) | 575846 | Formel 1 | Fabrik | 774 | 15.04 | 16.71 | 18.72 | 149 km/h | 317 km/h | 1.11 | 5 |
| 22 | 660037 | Schwergewicht | Bergwerk | 1147 | 20.54 | 22.82 | 25.56 | 162 km/h | 213 km/h | 1.19 | 9 |
| 23 | 752344 | Rallye | Burg | 1161 | 20.30 | 22.55 | 25.26 | 166 km/h | 193 km/h | 1.22 | 12 |
| 24 | 809474 | 250 cc | Sumpf | 1381 | 23.81 | 26.45 | 29.62 | 168 km/h | 211 km/h | 1.24 | 12 |
| 25 | 118457 | 300 cc | Moorhuhn X | 1320 | 18.78 | 20.86 | 23.37 | 203 km/h | 222 km/h | 1.23 | 11 |
| 26 | 205845 | Rallye | Winter | 1038 | 19.90 | 22.11 | 24.76 | 151 km/h | 193 km/h | 1.20 | 9 |
| 27 | 342803 | Bremsversagen | Insel | 1304 | 23.67 | 26.30 | 29.46 | 159 km/h | 223 km/h | 1.17 | 8 |
| 28 | 491049 | Formel 1 | Ägypten | 1260 | 18.03 | 20.03 | 22.43 | 201 km/h | 317 km/h | 1.29 | 14 |
| 29 | 510422 | Mondrakete | Fabrik | 568 | 10.79 | 11.99 | 13.43 | 152 km/h | 333 km/h | 1.14 | 6 |
| 30 | 657869 | Federleicht | Bergwerk | 1029 | 13.22 | 14.69 | 16.45 | 225 km/h | 244 km/h | 1.19 | 9 |
| 31 | 737004 | 300 cc | Burg | 1202 | 17.80 | 19.78 | 22.15 | 195 km/h | 222 km/h | 1.16 | 10 |
| 32 | 819895 | 300 cc | Sumpf | 1238 | 17.06 | 18.95 | 21.23 | 210 km/h | 222 km/h | 1.11 | 9 |
| 33 | 169591 | Bremsversagen | Moorhuhn X | 1304 | 21.09 | 23.44 | 26.25 | 179 km/h | 223 km/h | 1.17 | 10 |
| 34 | 200401 | Mondrakete | Winter | 1105 | 16.26 | 18.06 | 20.23 | 197 km/h | 333 km/h | 1.12 | 8 |
| 35 | 354742 | Rakete | Insel | 1424 | 21.83 | 24.25 | 27.16 | 189 km/h | 322 km/h | 1.15 | 11 |
| 36 | 462138 | Federleicht | Ägypten | 1400 | 23.11 | 25.67 | 28.75 | 169 km/h | 244 km/h | 1.11 | 11 |
| 37 | 520706 | Wahnsinn | Fabrik | 525 | 8.59 | 9.54 | 10.68 | 177 km/h | 276 km/h | 1.24 | 10 |
| 38 | 640680 | Rakete | Bergwerk | 1133 | 18.38 | 20.42 | 22.87 | 178 km/h | 322 km/h | 1.14 | 9 |
| 39 | 741034 | Mondfahrt | Burg | 1347 | 24.49 | 27.22 | 30.48 | 159 km/h | 211 km/h | 1.23 | 10 |
| 40 | 893868 | Formel 1 | Sumpf | 1027 | 15.93 | 17.70 | 19.83 | 186 km/h | 317 km/h | 1.15 | 12 |
| 41 | 186769 | Formel 1 | Moorhuhn X | 1309 | 17.12 | 19.02 | 21.30 | 221 km/h | 317 km/h | 1.19 | 9 |
| 42 | 292248 | Wahnsinn | Winter | 774 | 14.63 | 16.25 | 18.20 | 153 km/h | 276 km/h | 1.17 | 5 |
| 43 | 309943 | Formel 1 | Insel | 1467 | 22.76 | 25.29 | 28.32 | 187 km/h | 317 km/h | 1.17 | 8 |
| 44 | 405446 | Rakete | Ägypten | 1443 | 20.37 | 22.63 | 25.34 | 205 km/h | 322 km/h | 1.22 | 10 |
| 45 | 598183 | Glatteis | Fabrik | 786 | 16.88 | 18.75 | 21.00 | 135 km/h | 211 km/h | 1.17 | 15 |
| 46 (until 2026-12-31; now 690452. Also 7, 11, 16, 23, 26 and 41 are short now: "Short stretches") | 685685 | Mondrakete | Bergwerk | 1000 | 15.02 | 16.69 | 18.70 | 193 km/h | 333 km/h | 1.20 | 9 |
| 47 | 776554 | Glatteis | Burg | 1176 | 22.23 | 24.70 | 27.66 | 153 km/h | 211 km/h | 1.24 | 10 |
| 48 | 801588 | Wahnsinn | Sumpf | 1437 | 22.02 | 24.47 | 27.40 | 189 km/h | 276 km/h | 1.22 | 10 |

## Two players on one PC (1.14, #45 point 6)

- **Rules (user).** One after the other, 1:30 minutes each, the best time counts, a running try may be finished. The starter picks one of the three
  offers, the other drives the same preset against the starter's phantom. Drivers are free. The better time 1 point, the same time nobody (4c0e7a5; before: 1 each; user: "so wäre später first to 5 auch mit einem punkt abstand möglich"), no time none. The starter
  swaps each round. The points and the starter are in the save.
- **The page** 31h (`PAGE_TP`, opened by *Herausforderung* with *2 Spieler* since the second round below, no tab), items like page 23h: 0 points, 1 to 3 lines, 4 *Seed eingeben*, 5 *Neue Strecke* / *Aufgeben*, 6 *Weiter* /
  *Nächste Runde*, 7 *Zurück*, 8 to 11 empty labels (the tabs of the other pages), 12 driver, 13 *Punkte zurücksetzen*, 14 seed, 15 to 17 offers. Code: `payload/challenge_two.py`, `challenge_two_page.py`.
- **State** in KART_MEM: `km_tp` (a round's challenge is drawn), `km_tpoff` (offset from CH_PICK to the driver pick of the player on turn), `km_tpphase` (0, 1, 2 = result),
  `km_tpseed`, `km_tppreset`, `km_tptime`, `km_tpchar`, `km_tpwin`, `km_tptaken` (the clock), `km_tpghost`, `km_tpfile` (the open round as its file has it). `lv_off` clears `km_tp`, so every other
  tab is safe. Save: `TP_SAVE` = CH_PICK + 8 (marker `2PL1`, points, starter, two driver picks).
- **What a round changes:** the settings above, `two-1.mhk2`, `two-2.mhk2`, `two-round.dat` and the numbers of driving in the stats (races, km, crashes). `ch_promote` goes to `tp_promote`: no list,
  no level, no daily entry, no medal, no challenge counter, no streak.
- **Decisions (Claude, the user may change them).** A random seed per round, *Neue Strecke* or a typed one. (Until 1.14-pre264 the pause page's way out broke the
  round off and closing the game lost it; now a turn that has begun counts, see "Behind the finish line, giving up" below.)
- **What the first run found.** *Nächste Runde* crashed: `play_toggle` overwrites eax, and `tp_update_show` takes eax as the item to select. Reload eax after such a call
  (`TwoPlayersInput` in the tests looks at every way there). A seed that a tool writes into the name page needs its zero byte: behind a race old bytes lie in the field, and `ch_parse` refuses the text.
- **Looks.** The points are one line with `<valign center>`, the numbers at 1.1 beside names at 0.8. The buttons have full size since 1.14-pre258, only *Punkte zurücksetzen* is smaller.
  With the time up, the race shows *Zeit um* and no time. The result shows the top speeds of both drivers since 1.14-pre258 (`tp_top_text`).
- **Is there a phantom?** Ask gp+54h (set at 0x409BCB, once the phantom has loaded). The race start makes the car with +2ACh = 1 (0x409A20) in any case, so `F.ghost_char` names a driver without a phantom too. `tp_find` sets `km_tpghost` to 0
  when there is no time, so a stale `two-1` / `two-2` file is never used.
- **GameParameters below +234h** differ after any race: +54h the phantom flag, +5Ch the computer karts' drivers, +74h times, +E4h names, +1A8h places, +1C4h, +1E0h, +1FCh, +218h strengths dealt at each start. They are no settings. The highscores begin at +234h.
- **Equal** = the same hundredth as shown (`tp_cents`, `two_player_cents`).

Test: `challenge_two.py <build> <out> [look] [keys] [round] [clock] [ends] [save] [reset] [others] [mouse]`. Up to three processes at once, each in its own game folder; `prep` and `--prepared` keep the preparation apart. `menu_markers.py` has its pages in `menu` and the race's in `two`; `doc_shots.py --only-ch` makes 37-two-players.png.

- **gp+50h** is the track of the last race, not a setting: a level's race changes it too (0 -> 6), so the test leaves it out.
- **`e2e_race.py`** needs `E2E_PLANNERS` as the patcher prints it. Without it the test kart does not steer ("no progress"), and the game may end.

## The full-throttle limit of the medals (1.14, second round, #44 #45, 2026-12-25)

- **The report** (user, 1.14-pre240): "das gefühl, dass bei langsameren vorlagen man 90% der computer zeit schwerer erreichen kann und auch turbo
  weniger bringt, siehe level 2". True: level 2 (150 cc, Sumpf, 1459 m) had gold at 28.63 s = 183 km/h on average from a standing start, top speed 180.
  A perfect full-throttle run with one Turbodose at the start takes about 28.4 s, with it on the road 29.4; the user drove 29.40 after 7 finished runs.
- **Why**: `CH_PACE_REACH` compares with the flat top speed (mean of the drivers) and leaves out the start, "the can makes up for it". With 150 cc and
  a can on the road it does not (start 1.8 s, can 1.5 s).
- **The rule**: ref = max(the karts' time as before, metres x `ch_flat_pace`[col][driver] + `ch_flat_start`[col]); gold is so at least 1.035
  (`CH_FLAT_MARGIN`) of a full-throttle run. `CH_FLAT_START` (83 columns) = start minus one can fired from 0.7 s on, from the force model
  (`can_model.py --tables`; the tables hold margin / 0.90 already). Speed = `top_speed()`, or the karts' fastest lap average / 0.97 where that is higher (Rallye, 300 cc, Federleicht, Jupiter,
  a little 50 cc, 100 cc, Federgewicht, Wahnsinn: the flat model is too low for light karts with a strong engine). Python `challenge_flat(col, char)`.
- **Per stretch, not per pair**: a higher REACH would have eased every stretch of a pair by up to 8 %. The limit touches 6 % of the presets' stretches (Moorhuhn X,
  Sumpf, Bergwerk, Burg; up to x1.09), 10 % of the dailies (up to x1.21). **Nothing got harder**, the fast presets are unchanged.
- **Silver and bronze** move with gold (the limit is on the reference): the steps 10 % and 12 % stay, and on these stretches silver was as close to the limit as gold.
- **Drivers**: with 50 to 250 cc the Kröt needs 12 to 14 % longer than the Moorhuhn at full throttle, 7 to 8 % over a whole lap; Moorfrosch 8 and 5 to 7 %, Pumpkin 4 %. `CH_PACE_CHAR` (all
  sets) has 2.4 %. So the limit counts the driver in a daily; a free choice counts the Moorhuhn (no driver is faster by the model). Over bends the daily still has CH_PACE_CHAR only.
- **The 64 sets** were checked with the same limit: on Moorhuhn X 15 %, Burg 17 %, Bergwerk 9 % of the stretches with the Moorhuhn, 33, 42 and 20 % with the Kröt, had gold too close to it (up to x1.31), now none (open point of point 3, done).
- **Measured**: the user's runs, can in the middle: 150 cc saves about 1.2 s, 200 cc 0.9 s. Straight runs (`pu_run.py --boost 7`): the top speed with a can is the model's (Schnecke 24.0, 100 cc 52, 150 cc 59.6 units/s);
  fired at the start line the real launch is 0.1 to 0.3 s behind the model, so the reserve is about 3 % there. Computer karts with cans (`stretch_pace.py --cans 5`, `can_gain.py`, 27 races on Sumpf and Moorhuhn X)
  save less with slow presets (150 cc 0.9 s at best, 198 km/h where the user reaches 220): their driver lifts. No measure for a player.
- **The user's best runs / the full-throttle run**: levels 1 to 5: 1.06 1.03 1.05 1.00 1.06.
- **The levels**: changed 2 (28.63 -> 29.66), 4 (23.39 -> 23.46), 6 (19.19 -> 20.25), 11 (26.66 -> 27.59). The order was not touched.
- **Seen, not changed**: light and fast presets have more room: gold / full-throttle run 1.1 to 1.3 for Rallye, 300 cc, Bremsversagen, more on winding tracks. How much a player can use of it is not known.
- **Tools**: `medal_limit.py` (levels, a month, presets x tracks, dailies; without and with), `can_model.py`, `can_gain.py`. Tests: `test_flat_limit`, `test_flat_limit_of_the_driver`.

## Two players, second round: the picker, the display, the clock (1.14, #45, 2026-12-25)

- **User:** "auswahl zw. 1/2 spieler als picker und zu zweit soll dann dort bei 2 Spieler rein"; "restzeit in mitte, gegner zeit als 3. zeile"; "animationen dauern zu lange, und 1:30
  ist eher zu lange wenn pause zwischendrin (denke dass animationen mitzählen sollten, nur pause nicht)".
- **Page 4** (`mode_build`, `mode_update`): the game's item 0 (label "Ein Spieler") is the arrow item *1 Spieler* / *2 Spieler*, item 3 ("Zwei Spieler") the button *Herausforderung*. The pair of the other
  choice (1, 2 or 4, 5) are empty labels at the same places. The game's own handler (0x41D701 inside `PAGE_UPDATE_MAIN`) runs first and still starts 1, 2, 4, 5 by number: game mode gp+1Ch = 0..3, page 8. It ignores
  0 and 3. Up and down go by `grid_target`, because item 3 stands below 4 and 5. `km_mode2` (choice) and `km_modeit` (item) live only in memory.
- **The picker is yellow** (tabs in the same font since 2026-12-27, "The tabs in the style of the game"; user: "kann der 1/2 spieler picker trotzdem gelb bleiben, also so wie vorher?"): its texts 1310, 1311 stand in `<font 30px_redoutline>`, the font of the game's headings. The
  selection's orange tint does not reach that font, so the text stays yellow when selected. The two arrows, drawn in the menu's own font, show the selection.
- **`PAGE_UPDATE_MAIN` needs ecx = menu.** Without it the page moved the selection of nothing and lost keys; the first test run found it.
- **Race state** (update 0x4067B0; edi = state): phase +118h: 0 the camera before the countdown (Enter starts), 1 countdown, 2 race, 3 way out, 4 behind the finish (+138h = 4.0 s, then a fade of about 2 s), 5 result pages.
  +144h the menu, +148h paused. 0x406ADA runs in every frame that is not paused: `RACE_TICK_HOOK`. The frame time [esp+D4h] is limited to 0.3 s. 0x406A5D (`RACE_LEAVE`, esi = 1.0f) is the way out.
- **The clock** (`race_tick`): `km_tptaken` grows from the first phase 1 of a turn on (since the third round: from the first phase 2). The time up in phase 0 or 1 ends the turn like *Fertig* (the times so far count). In phase 2 the try may be finished. In
  phase 4 Enter starts the next try, or sets the wait to 0.001 s when there is none (*Fertig*). In phase 5 `tp_page_left` writes the time left into the label `km_tplab` once a second (`km_tpsec`) and makes *Rennen wiederholen* grey at 0 (`tp_no_try`; since 2026-12-28, before it went away). Selected at that moment, it stays selected (menu rule 12), so an Enter meant for
  another try does not end the turn; a page that opens with the time up has *Fertig* selected.
- **The display**: `race_hud` (from `st_hud`, in `payload/race_state.py`) draws *1:09* or *Zeit um* centred at y 16 of 600, above the countdown; text renderer +34h = 2 is centred with x = 0. Row 2 top right is the own best time, row 3 the other
  player's, named *Spieler 1* (`ch_hudbeat`, 0x4195D2). A row without a time is left out. The achievement popup is at the bottom left.
- **Decisions (Claude, the user may change them).** The picker is the game's item 0. The countdown and all animations count, only the pause page and the loading do not; the short camera before the
  first countdown neither. Time up in a countdown: no try, turn over. Only races of two have the Enter behind the finish line.
- **Tests:** `challenge_two.py ... mode` (picker, both choices, ways back; the game's own items need `TB.real_press`, the one-shot floats do not reach them) and `hud` (`--res 852x480`: wide). `F.players(g, n)`
  sets the picker, `F.open_two(g)` opens the page. A simulated mouse that moved before keeps hovering for 3 s: menu+150h = 1e-6 lets it go.

## The next one from the result page (1.14, #45, 2026-12-25)

User: "von level 1 auf 2 etc. direkt springen können, auch bei monat/gespeichert (wobei so wie jetzt ist auch schon ziemlich gut)". Commit cc8bf3b.

- **The button** (`TXT_CH_NEXT` 1314: *Nächstes Level* for all three lists since 1.14-pre262, user: "sollte immer nächstes Level heissen"; before, three texts) on the result list (page 0Fh). `ch_after` says which place comes next:
  the one below in the list of the page, 0 on Zufall and with two players; on Täglich the next day (*Nächster Tag*, see *The week*). A level only when it is open: `km_lvmed` of the next one, or a medal
  time in CH_BEST (this race has just opened it). `ch_after`: eax = the place, edx = the text; the grey text (`TXT_CH_NEXT_LOCKED`) for a locked level and, since 2026-12-28, behind the last one of a list (eax is not 0 then, so the page has its four buttons);
  eax = 0 only where there is never a next one: Zufall, two players. `ch_after_grey` ("equal") knows the grey texts.
- **Items of the page**: 0 *Rennen wiederholen*, 1 *Speichern*, 2 the next one (else the way out), **3 the game's red line (at y 540, no button)**, 4 the way out, added with
  `tune_button`. `RESULT_ITEM_NEXT`, `RESULT_ITEM_OUT`, `RESULT_Y_NEXT`. The lines of the result end at y 356, above the first of four buttons (410), so they stay in their places. Selected stays *Rennen wiederholen*.
- **The way**: `chres_update` copies `km_chnextk` to `km_chnext` and returns 1 (leave to the main menu); `main_build` -> `ch_return` -> `ch_after_take` selects and draws the place;
  the first frame of page 23h / 30h starts it (`ch_after_go`). So the race is the one that the page starts (compared: the same settings, seed, medals, phantom). 3.1 to 3.5 s
  from the button to the loading of the race, in the test window. In the pictures (every 0.35 s) there is a fade and two loading screens, never the page.
- **Month**: the next level of the month starts with its preset. When the month ends during the race, the next one of the same month still starts (since 1.14-pre267, from the list of the month before); only a month
  that is no longer in the lists clears `km_chnext`.
- *Herausforderungen* leads to the level driven, also after its first medal (f83e1de; before, to the next one).
- **Tests**: `challenge_next.py`. In the tools, `F.way_out(g)` is the way out's item (2 or 4) and `F.result_press` presses it: item 4 is a button of the patch and reads
  "menu select" itself (MENU_INJ), `Game.select` does not reach it.

## The tabs in the style of the game (1.14, #45, 2026-12-27)

- **User:** "ich sehe, dass 1/2 spieler jetzt ziemlich ähnlich zu tabs ist"; "ja als tabs, genau mir ging es drum den stil des originals beizubehalten, also ggf. trotzdem mit der linie unten und falls möglich
  auch linien zwischendrin". After test pictures: "option A, waagerechte linie nur bei 1/2 spieler, weil dort sie auch unten nochmal vorkommt. bei den anderen 2 pages kommt sie unten ja nicht vor und würde
  für mein gefühl auch die seite nicht verbessern".
- **One look for all rows of tabs** (`payload/tab_look.py`, table `TAB_LOOK` in `consts/menu.py`: *Rennmodus*, the four pages of *Erweitert*, 22h, 23h, 30h). Texts: `TAB_ON` (font `30px_redoutline`, yellow
  also when selected, only the » « show the selection) and `TAB_OFF` (grey 160) in `texts.py`.
- **`tab_place`** (eax = page, at the end of a page's build) measures the texts as the mouse does (`TEXT_RECT` 0x4908F0 with the font set by 0x48E760, the renderer's +34h = 2 for centred, put back to 0) and
  sets the x of the tabs: the same gap everywhere (`TAB_GAP` 65, `TAB_GAP_MODE` 84), around the middle, and "Q / E" 60 in front. There are no fixed x any more (`CH_X_TABS`, `TAB_X_STEP` are gone). The open
  font is a trace wider: the tabs move by up to 0.4 units from tab to tab, less than a pixel.
- **`tab_lines`** (from `menu_pics`, each frame): the game's `line.png` (menu +ECh, raster at +10h) turned by a quarter in the middle of each gap. On *Rennmodus* also the line below the tabs and the one above
  *Zurück*, both as wide as the tabs; the game's own two (items 7 and 9) are hidden (type 0).
- **Rennmodus:** item 0 is the tab *1 Spieler*, item 11 (added behind the game's title) *2 Spieler*. Left / right on a tab come from `NAV_PEND` (the nav hook has taken the key before `tune_pressed`); Q / E keep
  *Herausforderung* and *Zurück*; Enter on the open tab goes down. `km_modeit` 0 means none: the first button of the pair is selected (`mode_build_first`; item 0 is a button now, so its type no longer says so).
- **Tests:** `tabs_look.py` (pictures of each row, `gaps`), `challenge_two.py mode`, `menu_markers.py` (both tabs of *Rennmodus*). The test window has 688 x 528 pictures; `--res 800x600` does not start there.

## Two players, third round: the arrows, the green light, the boo, Überspringen, the end (1.14, #45, 2026-12-25)

- **User:** "können die pfeile dort immer da sein, dass man sieht, dass man was auswählen kann?"; "1:30 sollten erst beim ersten start beginnen, wenn man auch losfahren kann. falls keine neue bestzeit
  (bzw. spieler 2 noch nicht spieler 1 geschlagen), sollte booh statt klatschen am ende kommen"; "kann dafür auch ein Überspringen button angezeigt werden? sobald spieler 2 die zeit von spieler 1
  geschlagen hat, sollte direkt beendet sein".
- **The arrows** (gone since the tabs of 2026-12-27; `mode_arrows` and `km_modetx` do not exist any more): texts 1310, 1311 were `[ <font ...>1 Spieler</font> ]<scale 0.01><marker><marker></scale>`, as the page number of the result pages. The font draws "[" and "]" as ◀ ▶. The selection tints them
  orange. Not selected (user: "die pfeile bei 1/2 spieler sollten orange aber kleiner sein wenn nicht ausgewählt"), the row has the texts 1346, 1347 (`TXT_MODE_PLAYERS_OFF`): the arrows at 65 %, orange by a tag,
  between spaces of 0.57 that fill the width of a large one, so the yellow text stays in its place and the mouse finds the row at the same edges (within 3 pixels of 688). `mode_arrows` (from `mode_build` and in each frame from
  `mode_update`) changes the text when the state does (`km_modetx`). A click works in both states, because hovering selects the row first.
- ***Zurück* further up** (user: "in rennmodus, kann der zurück button und die trennlinie mit hoch zu den anderen optionen?"): item 9 (the lower line) 510 -> 381, item 6 520 -> 391 (`MODE_Y_LINE_BACK`, `MODE_Y_BACK`).
  The line is as far below the letters of the third option as the first option is below its line: 43 units (a row's letters have their middle at y + 22, a line at y + 4).
- **The clock** starts in phase 2 (the green light): `race_tick` leaves phases 0 and 1 out while `km_tptaken` is 0. The game does not open the pause page before phase 2.
- **Applause or boo** (`tp_finish`, from `ch_finish`; `model.two_player_finish`): in hundredths against the own best time of the turn, in the second turn against the other player's. No time to beat: applause.
  Car state 3 + `RACE_finish`, or state 4 + `RACE_failure`; state 4 has no animation of its own in the game.
- **The end**: applause in the second turn sets `km_tpwon`; when the wait behind the finish is over, `race_tick` jumps to `RACE_LEAVE` (phase 3) in place of the result pages (phase 5). `tp_grid` clears it.
- **The button behind the finish line** (texts 1317, 1329, y 536; was *Überspringen*, since package 2 *Rennen wiederholen*, with the time of two players up *Rennen wiederholen* in grey and *Fertig* beside it): drawn by `race_hud` in phase 4 while the wait is > 0.01 s; `km_tprace` = the race state.
  The race has no cursor. "menu select" holds the left mouse button, so a click anywhere presses it.
- **Trap: a text of the CSV ends at ";"**, so `&gt;` in a text cuts it ("gt" on the screen). The » « come as `%s` from the game's strings `STR_MARK_LEFT`, `STR_MARK_RIGHT`. A unit test looks for ";" now.
- **Trap in tests: 0x884FC0..CF is the test build's "menu up" / "menu down"** (`prep_class5.py` NAV_INJ). A log there pressed "up" on the next page.
- **Tests:** `challenge_two.py ... finish rule clock`. `listen(g)` notes the name of the sound that the finish starts: a stub in the test game at the call 0x406D8A.

## The next one from the pause page, its loading picture (1.14, #45, 2026-12-25)

User: "kann da direkt der von der nächsten strecke kommen?", "nächstes level sollte auch über pause möglich sein", "an beiden stellen jeweils ausgegraut, falls noch
nicht freigeschalten", "nein, immer auf wiederholen" (the first item of the result page, also after a new medal). Commit 6e7a49a.

- **Loading picture**: the menu still loads between the two races (the safer way: the race is the one the page starts). `load_pic` (call at 0x4161B9, `loading_menu.bmp`)
  gives it `loading_%02d.bmp` of the next track once (`km_chpic`, path in `km_chpicf`, set by `ch_after_press`). The bar fills twice, the menu's and the race's.
  Jump: 3.0 to 3.5 s to the race's loading, as before.
- **Pause page**: the button in place of the way out (item 5 of page 0Ah, which has no *Neustart*, 6 of 0Bh), the way out two items behind it (7, 8). `pause_sel` (0x414BD8)
  takes the press. Text and lock from `ch_after`, as on the result page. *Rennen fortsetzen* stays selected. In the tools: `F.pause_way(g, page)`.
- **Locked next level**: `ch_after` answers with TXT_CH_NEXT_LOCKED (1318), `ch_after_text` makes the item a label (type 0). This replaces "without bronze no button". No next one at all: no button.
- **Tests**: `challenge_next.py` parts `pause`, `pause_saved`, `saving`. Its check of the best time drives level 4 to a set time, not as fast as it can (0.1 s of chance before).

## One layout and one behaviour for all challenge pages (1.14, #45, 2026-12-26)

User: "dass die einzelnen elemente besser angeordnet sind und alle 4+1 tabs gleich funktionieren bei gleichen sachen", then "ja angleichen" to a table. Commit eaf8f05 (1.14-pre258).

- **Heights**: one set in `consts/challenges.py`: `CH_Y_TABS`, `CH_Y_HEAD` (choice of the list, pager), `CH_Y_STATUS`, `CH_Y_ROW0` / `CH_Y_ROW_STEP`, `CH_Y_CHOICE` (*Auswahl*, only Zufall), `CH_Y_PRESET`
  (preset or offers), `CH_Y_DRIVER`, `CH_Y_SEED` / `CH_X_SEED` (seed or date, small and grey above the picture of the track since package 6b), `CH_Y_VALUES`, `CH_Y_MEDALS`, `CH_Y_BEST`, `CH_PICS`, `CH_MAP_RECT`. *Level* has the least room and sets them (new order and numbers in package 5).
  Pages 22h, 23h, 26h, 30h, 31h take them; `ch_lines` has no offset any more. All `*_LINES_DY`, `CHL_Y_*`, `LV_Y_*`, `LV_PIC_DRIVER`, `LV_X_OFFERS`, `TP_Y_OFFERS` are gone. Unit test: `test_heights`.
- **Labels**: what cannot be changed is `ch_row_label` (no arrows, no focus): preset and driver on Täglich, the preset of a level and of a saved entry.
- **Lists**: `payload/challenge_list_keys.py`, `list_input(a, p, page, tab)` writes the input of 23h (`chl_`) and 30h (`lv_`) from ten small routines per page. Left / right go to the same row of the group before or behind (`ch_group`, package 5). Down from the tab and up from the driver lead to the entry chosen; the list no longer jumps to its top. Pager (item 18): `ch_pager`, "◀ 9-16 von 50 ▶", on 23h, "◀ 2.1-2.8 (2 von 6) ▶" on 30h.
  `lv_count` is `lv_total` now, `lv_arrow` is `ch_arrow`.
- **Back in the list** (f83e1de, user 2026-12-30: "wenn man in die herausforderungen liste zurückkommt, sollte das vorher gespielte listen element fokus haben, damit man mit einem nach unten und Enter auch direkt das nächste level spielen kann"):
  after a race (result page, pause page, also after *Nächstes Level*) the row of the challenge driven last has the selection on Level, Täglich and Gespeicherte (`ch_return_row`). Enter on a row then starts its race at once
  (`km_chback`, `ch_back_go`; both gone since 3a3024b, 2026-12-31: Enter always goes to *Weiter*), only by a key, until a tab opens or the page is left; from the menu it still leads to *Weiter* (rule 29). A locked level keeps its way. Down on the last row of a group still leaves the list (rule 23), so behind 1.8 it is right, not down. Zufall and the page of
  two players have no list: *Weiter*.
- **Kept different, with a reason**: down from the tab *Level* goes to the choice of the list first (Gespeicherte has none); Enter on a row goes to *Weiter* (on one of the month to its offers until package 6c);
  after *Löschen* the entry in its place is selected; two players have no tabs, so the page opens on the first thing to choose.
- **Two players**: full-size buttons; the longer texts are a little beside `CH_X_BOTTOM` (`TP_X_NEW`; *Aufgeben* is in the middle place, `TP_X_GIVEUP`). After a round *Seed eingeben* and *Neue Strecke* are grey beside *Weiter* (3ef8371); *Nächste Runde* is gone, it was too wide beside them in every language. *Punkte zurücksetzen* is on *Regeln* since 2026-12-28, at full size.
  The result shows the top speeds of both drivers, "ca. 182 / 180 km/h", one number if equal (`tp_top_text`, `TXT_CH_TOP_TWO` 1276; `tune_top_of` in `limit.py`: the speed for character ecx).
- **Test**: `challenge_layout.py` (pictures of every page, the heights read from the menu, a sheet). `--res 680x382` is a wide window that starts; 1280x720 and 1360x768 do not reach the menu.
- **Trap**: the menu picks its background at random after each race. With Winter the textures `snow.bmp` and `Tanne_UV.bmp` are loaded; `challenge_pics.py race` ignores them.
- Free text ids (1.14-pre270): 1209, 1221, 1222, 1239, 1242, 1261, 1319, from 1359 on. Taken since: 1306 (package 3), 1315, 1316, 1345 (`TXT_RACE_PAIR`).

## Lists in groups of 8, the saved ones with numbers (1.14, #45, 2026-12-27, package 5)

- **User:** "kann man auch die gespeicherten in 8er gruppen darstellen?", "daher immer 1-8, 9-16, 17-24 etc. zusammen anzeigen, bei rechts +8 bleibt es dann auf derselben zeile";
  "gespeichert sollte auch hochgezählt werden, sodass es wie bei den leveln dargestellt werden kann (challenge page und pause page), wenn ein normales level gespeichert wird, bekommt es im pause menu beide labels".
- **Layout** (all five pages): tabs 116, preset or offers 146, driver 174, values 204, head of the list 268, the seed 290 above the track's picture (310, the map 403), 8 rows from 294 step 22, medal times 476, buttons 508, *Zurück* 550. The driver's picture is
  right of the preset, the track's left of the list, the map below. The line of the best time (446) is only on Täglich, Zufall and the question before *Löschen*: a list has it in the row. *Auswahl* 290. Two players since package 7: the rows of Zufall in their places (290, 318), *Fallen* 346, points 378, status 412, reset 442, the rule 476; the times in the second turn and the result at 290 / 318.
- **Rows** (`payload/challenge_rows.py`): a page fills `km_rows` (`CHL_ROW_SIZE` bytes per row: number, track, colour tag, preset, time), `ch_rows` makes the buttons (items 0..7), `ch_row_cells` the other columns as labels. The button's text ends with invisible
  letters (`CHL_ROW_FILL`), so the mouse has the whole row; tools that read a row must take them out. `ch_rows_look` (from `menu_pics`) makes the chosen row's name green when the cursor is elsewhere, orange under it.
- **Groups** (`ch_group`; `challenge_group` in model.py): left / right go to the same row of the next group, in a shorter last one to its last row. Menu rule 16: two groups turn over, more stop at both ends. Up on the first row shown and down on the last row shown leave the list in every group (menu rule 23, 2026-12-28; before, they led into the next group). The choice of the list stops at both ends too (`lv_update_list`): no sound, no new page. *Vorlage* and *Fahrer* go round (47ce6e7, `ch_row_input`, `sv_step`).
- **Numbers**: *Gespeicherte* is in the order of the file, so 1 is the oldest, a new one is the last and the numbers close up after *Löschen*. Opening the tab selects the newest. `ch_names` makes the name for the pause page: "Level 2.1, Gespeichert 2", also when a saved
  one only has a level's seed and preset (`lv_which`); a saved day is "Gespeichert 3, Täglich: 30.11.2026".
- **Fault found on the way**: Enter on the chosen offer moved to the driver, and the page read the same press again there. `ch_offer_input` now answers "taken".
- **Enter on a row with arrows** goes to the next row on every page (menu rule 29, 1730501), a key only (`ch_tab_key`, `enter_next`, `ch_update_down`, `ch_arrow` gives 2); with two players *Fahrer* leads to *Weiter*, past *Regeln*. `enter_test.py` presses it on every such row and walks from each tab to *Weiter* with Enter alone. An injected "select" of the test builds is gone after the first read, so it needs `TB.real_press`.
- **Tests**: `challenge_layout.py` parts `lists` (0, 1, 8, 9, 128 entries, last groups, locked) and `pause` (the names). **Traps**: a test build's "menu select" is gone after the first read, so where a row and the page both read Enter only `TB.real_press` shows the
  truth. The tools patch their build folder from the source tree: do not change the patcher while one runs, and give each its own copy.

## Behind the finish line, giving up, looking back (1.14, #45, 2026-12-26, package 2)

- **User:** "zurückschauen sollte auch beim countsown schon möglich sein"; "nach ende sollte wiederum keine steuerung mehr mgl. sein (geht heute teils bei challenges)"; "endanimation: besser gleich
  "Rennen wiederholen" statt "überspringen", weil das will ich normalerweise. oder "Fertig" falls zeit rum. das auch bei 1 spieler anbieten."; "runde abbrechen: das spiel mitten im rennen beenden sollte
  immer als niederlage zählen bzw. nur die zeit geschafft, die bis dahin stand. also eigentlich das gleiche wie "Fertig"".
- **Code**: `payload/race_state.py` (views, hand-over, `race_tick`, the button, `race_hud`), `emit_two_file` in `challenge_two.py`.
- **Rear view in the countdown**: fn 0x4032B0 (ecx = state, frame time on the stack) asks "camera %d" and "rear view %d" per player, the game calls it in phase 2 only (0x4074AC). `race_tick` calls it in phase 1 too.
  `rear_cam` (0x40338B) leaves the camera key out there, `rear_player` (0x40330F) skips a split screen player in car state 3 or 4 (the game let them switch views while the other one still drove). Views: +34h / +38h, 1 and 7
  behind the kart, 4 and 10 back, 5 and 11 the finish. Car +31Dh "looks back" also sends items backwards. Keys: right Ctrl player 1, left Ctrl player 2; camera "-" and C; reset Entf and R.
- **Why the player kept the control** (a bug of the game, every mode, from the second try on): at the finish 0x406C9F makes a planner [state+E8h+4i] and a computer controller (0x43ABE0) only when that planner is 0.
  The restart (vtable +20h = 0x4061E0) gives the kart a new controller of a player (0x43B270, vtable 0x598D50) and leaves the planner. `finish_ai` (0x406CA6) asks for the controller instead. Measured (2.2 s behind the line,
  steering held left / right): old build first try -92 / -92 degrees, after a repeat +132 / -251 degrees and the player's controller; new build -92 / -92 in every try (time trial, duel, challenge).
- **The button in phase 4** jumps to 0x406A39, the pause page's restart (vtable call), so nothing else is needed: the frame of the finish has booked all (best time, file, phantom, medal, stats, achievements), phase 5 only copies
  times for the result page. No press in the first 0.5 s (`RACE_PRESS_GUARD`): Space is "menu select" and fires items for one player. The wait is 4 s, then a fade of 2 s in phase 4 with no button.
- ***Nächstes Level* beside it** (1.14-pre270, user: "bei 1 spieler sollte bei der end animation auch "Nächstes Level" möglich sein als 2. Option"). One player, a list with an open next one (`ch_after`: Level, both
  months, Gespeicherte); locked or the last one: the second button is grey (`TXT_RACE_OFF`, `km_racenext` = -1; since 2026-12-28); Täglich: *Nächster Tag*; Zufall: one button. `race_pick` asks `ch_after` in every frame of the guard (all is booked then, so a level that this race opens counts) and
  selects *Rennen wiederholen* (`km_racenext`, `km_racesel`). After the guard "menu left" / "menu right" select, without a wrap. No own look for a held key is needed: the game gives both only in the frame of the
  press (keyboard map +1Ch; the stick: +254h / +255h, over 500 now and not in the frame before). The press: `km_chnextk`, `ch_after_press`, then `RACE_LEAVE` as with two players; the rest is the result page's way.
- **The two are drawn** by `race_hud_btn` (texts `TXT_RACE_PAIR`, each one selected and not) at `RACE_PAIR_X`, `RACE_PAIR_Y` (560, below the map; one button stays at 536). The x of the text renderer with +34h = 2 is the
  distance of the middles, times the HUD's y scale.
- **Tests**: `challenge_next.py finish finish_held finish_many finish_month finish_month2 finish_saved`. `F.finish_state` waits for the result page; `over` there comes back at the line.
- **Giving up** (`tp_return`): every way out of the race and *Aufgeben* on the page end the turn; the best time so far counts. *Neue Strecke* is free before anybody has driven. `tp_broken`, `km_tprun`, `km_tpnote` are gone.
- **The open round on disk**: `data\Phantom\two-round.dat`, 13 dwords (`TPR_FIELDS`), written by `tp_store` at each start of a race, after a better time, at the end of a turn (state 0 the second player has not begun, 1 a turn runs or is
  not booked, 2 none: after the reset). `tp_load` from `tp_enter`, once per game start (`km_tpseed` = 0). **Booked once**: the file has points and starter from before the round; settings.dat is written at the menu's end and
  at the game's end only, and each decided round changes the starter. Both the same: not booked yet. `model.two_player_reopen`.
- **The phantom loads at the green light** (hook 0x407304 is in the update, not in 0x4061E0): gp+54h in the countdown is still that of the try before.
- **Tests**: `race_state_test.py` (`--old` only prints, for the build before), `challenge_two.py done give killed1 killed2`. The Ctrl keys come from GetKeyState, so the test game gets V and B (`keys_of`).
  Trap: a `timeout` around a test kills the game too, and the last lines then look like a crash of the game.
- **One exit of the game, cause unknown** (2026-12-26, `challenge_next.py saved`, entry 2 -> 3, 1.14-pre264): no word, log.txt ends in the game's own `SampleManager::RemoveAllSamples` (0x485930, it releases the menu's
  sound buffers) at the jump from the menu to the next race. Not seen again in 72 such jumps (48 with `--crash-log`, 24 with the build before). Like the exit of 2026-12-04 (`mhk2-menu-extras.md`).

## Medals for every pair, Mondfahrt on Winter (1.14, third round, #45, 2026-12-26)

- **User** (after all saved challenges on 1.14-pre259): "nein, so lassen, ist ok, wenn manche etwas einfacher sind. ich fand eher 211155 zu schwer [...] sind die 2 ohne mediallien
  die einzigen kombinationen? dann ja, gerne welche machen."
- **Measured**: 21 more races, 7 per pair with every driver as player 1 (`stretch_pace.py --pairs 74:4,72:5,80:1 --char N`), with the older ones 10 races and 60 karts per pair. `pace_spans.py` compares the
  sum of the clean parts (30 % quantile per 1/64) with whole passes of one kart.
- **Schwergewicht on Fabrik**: lap 32.48 (was 0; the old 40.2 was wrong). At the marks 51 to 56 most karts are put back on the road further on, so single parts have 4 to 7 clean times of 60. As one passage
  (62 passes, 7.29 s) the lap fits between 200 cc (32.4) and 250 cc (30.7). Own shape.
- **Glatteis on Bergwerk**: lap 57.34, REACH 1.01, own shape (the track's would do: 2.3 % off in the middle). The karts fall in many places, a whole pass takes much longer than the parts.
- **How sure**: one race foretells another within 9.5 % (Schwergewicht) and 7 % (Glatteis) in the middle, 90 % within 32 % and 18 %. Gold / best pass of 60 karts 0.92 and 0.85 in the middle, gold / gold of 250 cc 1.06
  and 1.08 (0.93 to 1.15 over all stretches). Both stay in `CH_PRESET_OUT`.
- **Mondfahrt on Winter**: only the narrow ice passage is off. Whole passes over the marks 0..8 and 4..12 take the karts 3.1 and 2.1 s longer than the parts, everywhere else at most 0.5 s. So `CH_PACE_ICE_SHAPE` =
  the track's shape plus 1.41 s over the marks 5 to 13, `CH_PACE_REACH_ICE` = 1.031 makes up for it: stretches outside keep their times to the hundredth, through it up to x1.065.
- **Medals** (gold / silver / bronze): 512345 Schwergewicht none -> 12.05 / 13.39 / 15.00, 620370 Glatteis none -> 25.18 / 27.98 / 31.34, 211155 Mondfahrt 25.98 / 28.87 / 32.33 -> 27.25 / 30.28 / 33.91.
  (The page cuts the hundredths and may show one less.)
- **Against the user**: 10.82, 21.71 (others 25.28 to 27.54) and 28.17. On Fabrik every run of the user cuts the bend at the marks 10 to 18 (about 50 m driven for 161 m of path), which the computer karts never do; the medals do not count
  on it, as with the other presets there. On Bergwerk a gold at 21.7 would be faster than 250 cc's (23.90) there.
- **Unchanged**, compared before and after: the draws, 2500 dailies, the offers, the 50 levels of that time, 36 months of stretches, every other pair. The mechanism for a pair without medals (lap 0) stays in the code;
  `challenge_presets.py nomedal` sets a 0 in the running game, `pairs` checks the three seeds.

## Best times and phantoms per driver, the second phantom (1.14, #45, 2026-12-27, package 4)

User: "wie aufwändig ist es, die bestzeiten und phantome pro fahrer zu speichern und dann, falls abweichend, 2 phantome anzuzeigen und oben rechts unter bestzeit noch die vom fahrer noch mit
anzuzeigen? nur bei challenges", then "mit aufnehmen"; later also for the time trial.

- **Rules.** The line and the second phantom are there only when the best time is another driver's and the chosen one has an own time. Medals and unlocking count the best time of all drivers. None in
  *Täglich* (fixed driver) and with two players. The best time of a file from before belongs to its driver (`CH_BESTCHAR`).
- **Store** (`payload/challenge_drivers.py`): `drivers1.dat`, entries of `CHL_FIELDS` (seed, preset, driver, time; `chl_key | driver`), phantoms `driver-<seed>-<preset>-<driver>.mhk2`. `dr_load` (end of
  `chl_find` / `lv_find`) -> `km_drv`; `dr_run` in `ch_promote` before the best time changes; the best time of another driver goes into the store only when it is about to be beaten. Times faster than
  `CH_BEST` are ignored (their list is gone).
- **Life.** `dr_drop` when *Löschen* or a month's place written over takes a challenge out of a list and neither `challenges4.dat` nor `levels1.dat` has it any more. Not saved random ones: `km_cudrv` in
  memory and `driver-current-<driver>.mhk2`, for the challenge that `chal-current` belongs to (`km_cuseed`, `km_cukey`); *Speichern* moves them (`dr_save`). New: such a challenge keeps its best time when
  the player changes the preset or draws another one and comes back, until a run of another challenge is finished.
- **Line** (`dr_hud`, 0x4197A4): the code of the best time's line runs once more with `km_drhud`; y 80, with gold 60; texts 1348..1354. "Schneemann" at scale 0.5 ran into the time: longer than 9 letters
  get 0.45. The challenge pages do not show the times per driver yet.
- **Second phantom** (`payload/second_phantom.py`): a second recorder ("phantom replay 2") and a second car with 2 in Car+2ACh (the first one has 1, the game only asks for 0). `PH2_CALLS` are all the
  game's calls for the first recorder. The race start runs the game's own code for the phantom's car (0x409910) once more when the best time is another driver's; without a recording (`km_ph2on` 0) the
  car is not drawn (0x42E60E) and has no dot (0x433FD2, the only place where the game reads gp+54h).
- **Tools:** `challenge_drivers.py`, `phantom_two.py` (**results, 1.14-pre275:** both cars 0.000 units off their recordings, one frame behind the clock as the single one, also after 3 restarts and across Nächstes Level; 30 races in one game: 0.29 / 0.31 / 0.34 MB a race with no / one / two phantoms, so the growth is the game's own; 1001 -> 974..993 FPS at the 1000 FPS cap. Time trial (1.14-pre276, `driver_trial.py`): both exact too, 15 races with a restart each 153 -> 167 MB, flat at the end).

## Traps for the second player (1.14, #45, 2026-12-27, package 8)

User, 2026-12-26: "noch eine idee für multiplayer: dort soll es item boxen geben (mit option zum ein/ausschalten), dass der 1. spieler dem 2. spieler fallen stellen kann. nur die fallen
items sind möglich. turbo am anfang bleibt, aber kann natürlich überschrieben werden. und spieler 1 kann auch selbst in eigene fallen reinfahren. spieler 2 hat keine item boxen"; a trap that was
hit: "nein, sobald einmal reingefahren, sind sie weg". Code: `payload/traps.py`, constants: `consts/traps.py`.

- **Switch:** `km_trapon`, a field in memory (0 off, 1 on), 0 at the start of the game; an open round brings its own back from its file. Off: nothing changes. A new round takes it from the row *Fallen* (`TP_SET`, package 7).
- **Boxes in a time trial:** the only thing in the way was the object factory (fn 0x40E7D0): no "PowerUpElement" while GameParameters+1Ch (the mode) is 0. `trap_boxes` at 0x40EA9A lets it through for
  the first player's race. The level's boxes are made at the loading, so the switch counts from the next loading on. 26 to 44 boxes per track; every random stretch has at least one row
  (4 boxes; 21,600 seeds computed), on average 10 (Ägypten) to 21.
- **The item:** `trap_item`, behind the draw in `item_got`: rand(3) + 4, so Wurfloch, Fakebox, X-Feld alike. It replaces the Turbodose in the hand, as the game does. Boxes come back after 3 s.
- **Which traps count:** at a new best time of the first player (`tp_promote`) `trap_store` copies what lies armed on the road from this try into `km_traps` (32 entries of 32 bytes: kind,
  position, rotation), the older ones that still stand too (user, 2026-12-28: "es sollen alle fallen stehen bleiben, die am ende der bestzeit stehen, nicht nur die neuen"; 2 become 4). The Turbodose that the first player loses with a box stays so ("erstmal so lassen"). A hole still in the air does not count. A slower try, one that is broken off, giving up: the traps of the best time stay; no time: no traps.
- **Laying:** `trap_tick` (from `race_tick`) in the first frame after each start (`tp_grid` clears `km_trapset`): factory, vfunc +18h position, +20h rotation, no owner, variant "Normal", no
  sound; the hole gets +4Ch = -10 (landed) and is armed. No body of the physics world. Then it looks every frame of phase 2 whether an element is gone or disarmed: hit, out of `km_traps` for the round.
  Behind the finish line the computer drives, its hits do not count.
- **The phantom** touches nothing: every hit test skips cars with Car+2ACh. **At the start** a kart is in animation 20 until it drives, so a trap there hits only then.
- **The game closed during a round** (user, 2026-12-27: "also wenn spieler 1 war, dann spiel beendet, und dann spieler 2, sollten die schon noch da sein. sollte ja möglich sein, wenn sie mit der bestzeit zusammen gespeichert werden. auch
  später relevant für online multiplayer"): the traps are in `two-round.dat`, directly behind its 13 dwords, in the same WriteFile, so time and traps always come from one try. The block (`TRAP_HEAD`, 24 bytes, then 32 x 32 bytes; 1048 in all) is
  complete in itself, to be sent with the time later: "TRP1", version, switch, the bits of the time, count, checksum (FNV-1a over dwords, `model.trap_sum`), then kind, position, rotation. `tp_store` writes it at each start, new best time,
  end of a turn and at each hit (`trap_tick`), so a hit trap stays gone when the game is killed in the race. `trap_load` takes it only with the right size, version, checksum, count, kinds and the first player's time; else no traps, and the
  round goes on (`model.trap_reopen` is the Python mirror). In memory `km_tpfile`, `km_traphead`, `km_traps` must stand in this order (asserted).
- **The line *Fallen* / *Traps*** top right (user: "würde dann oben rechts noch eine zeile "Fallen\t5" hinzufügen, wo bei spieler 1 nur die fallen gezählt werden, auch spieler 2 sicher bekommt. und bei spieler 2 alle noch vorhandenen"):
  `trap_hud`, called at the end of `dr_hud`; the entries of `km_traps`, so those of the best try, not those just laid. y 80 below the time to beat (second player), 60 without one (first player); text 1319. The most: three times and the
  number (user: at most four times, the number on top is fine). `--res 852x480` for a wide picture (1280x720 does not reach the menu).
- **Statistics:** items used and hits taken count as in every race; a trap laid again has no owner, so it gives no "hit" to anybody.
- **Test:** `challenge_traps.py`. Ten rounds in one game with 32 traps each: no body more (1 of 127), 1.0 race seconds per second, the game goes on. Traps at the same places to 0.001; each kind hit by the second player once, not there at the next try. `saved`: closed, killed, damaged and old files; `line`: pictures.

## Mix 1 to 64, Maximale Energie and random offers on Zufall (1.14, #45, 2026-12-27, package 6: 494f8c9, 1470aee)

User: "zufall und multiplayer sollte auch die 64 vorlagen ohne namen mit haben", "bei Auswahl soll einfach 1 option "Mix ?" sein, die dann bei auswahl zufällig 1-64 nimmt",
Maximale Energie "ok hier ohne medaillen", the offers "können ruhig komplett zufällig sein, nicht sich ähnlich". The first version (494f8c9) took Mix and offers from the seed, one seed in four with a Mix; the same day
the user wanted a setting for the chance, and both new with each stretch (1470aee). Levels, months and Täglich keep their presets, draw and medals (4920 challenges compared, none changed).

- **Numbers**: a Mix is `CH_PRESET_MIX` (64) + its set of `CH_SETS_V1`, so 64..127, named "Mix <set + 1>" (text 1275 `TXT_CH_MIX`). It stands in CH_PRESET, entries (+1), `chal-<seed>-<preset>`, the drivers' times.
  `CH_SET` (column of the pace tables) = preset ^ 64. 20..63 are no challenge's (own slots of the tuning class): `ch_known` ("below" = yes), else 250 cc. Draw version stays 1; old entries open unchanged.
- **The row *Vorlage***: `CH_PRESET_ORDER` = the 20 named ones, then one entry for the Mix. `CH_PICK` keeps 64 = "a Mix". The page shows its number at once, never "Mix ?".
- **When something new is drawn** (`ch_pick_new`: a new stretch, a typed seed, also the same seed typed again): `roll_new` starts `ch_next` from the mixed tick count, then `mix_roll` (the Mix behind the row, `km_mix`) and
  `offers_roll` (`km_offers`). R on a Mix takes another one; another preset or driver and back keeps it. Memory only: after a start of the game Zufall draws a new stretch anyway.
- **Mix-Chance** (page 22h item 11 `CH_ITEM_CHANCE`, only with *Drei Angebote*; offers are items 12..14): 0 / 25 / 50 / 75 / 100 %, default 25, stops at both ends. `CH_MIX_SAVE` in settings.dat behind the round of two
  players: low word the step 0..4, high word `CH_MIX_MAGIC`; `mix_chance` reads it. `CH_CHANCE_CAP` = 0, 1, 2, 3, 3 places may be a Mix, each with the chance (`ch_next & 3 < step`), then all three are shuffled and
  different. A new value draws new offers and chooses the first. The value names the cap: "25 % (max. 1)" (`mix_caps`, texts 1362..1367).
- **Measured** in the game, 120000 draws per value, equal to `challenge_roll_offers()`: 0 / 1 / 2 / 3 Mixes at 25 %: 75.0 / 25.0 / 0 / 0; 50 %: 25.3 / 49.7 / 25.0 / 0; 75 %: 1.6 / 13.9 / 42.1 / 42.4; the three places equally often.
- **Medals**: a Mix has those of its set (all 512 pairs measured for the daily). Maximale Energie has none: column >= `CH_PACE_COLS`. Set 13 (Mix 14) is out on every track, so it never comes.
- **Known seed on Zufall** (`ch_best_line` -> `known_line`, `seed_known`, `km_kn`): own preset with a time: "Level 1.2: 00:18:66"; else the fastest time of the seed with another preset, "Level 1.2, Bremsversagen: 00:18:66"; no
  time at all: "Level 1.2: noch keine Zeit". A locked level says nothing (`km_lvopen`, written by `lv_scan`; `lv_which` skips it too). `chl_find` looks for all of them, nothing is drawn but the preset found.
- **Chosen row** (menu rule 19): `ch_rows_look` before each picture (from `menu_pics`) writes the colours into the texts of the cells; the first cell of the columns is `km_rowcell`. The name is white under the cursor, for the menu
  tints the selected item. A time without a medal goes with its row; the grey *Gesperrt* stays grey.
- **Fixed rows grey** (`ch_row_label`, texts 1273 / 1274, `CH_TAB_GREY`).
- **Names**: `ch_preset_text` (the challenge drawn), `ch_preset_name` (eax = preset), `ch_set_name`. A daily with a set shows its Mix too. The offers' text is 0.6 (was 0.7) on all pages.
- **Tests**: `challenge_presets.py mix most`, `challenge_offers.py` (part `chance`), `challenge_seeds.py draws2`, `challenge_known.py` (`line`, `ghosts`, `rows`), class `RandomOffers`.

## One place per seed on Gespeicherte (1.14, #45, 2026-12-27, package 6b: 3570d47, ba7d5b1, a76342f)

User: "unter gespeichert sollte man mmN alles (vorlage+fahrer) auswählen können bzw. nix wenn es aus täglich kommt (dadurch halt möglich dass ein seed 1x normal und theoretisch noch 5x über täglich gespeichert ist)."

- **The file did not change its form**: `challenges4.dat` keeps one record per seed + preset, so no conversion and no lost time. `sv_read` (`payload/challenge_saved.py`) reads it whole (`km_svbuf`, grows, `km_svn` records, `km_svp`
  places) and gives each record a place: random ones of one seed share that of the oldest, each daily one has its own. `CHL_SEL`, `CHL_COUNT`, `CH_SAVED` are places; `km_svrec` is the record of the preset drawn or -1.
- **The preset shown**: the one driven best, see "The best preset on Gespeicherte" below (until 2026-12-28 the one chosen last, kept in the field `pick` of the oldest record).
  `metres`, `start` and `pick` are written as 0, nothing reads them (`CHL_UNUSED`).
- **The picker** is item `CHL_ITEM_PRESET` (= `LV_ITEM_LIST`): the driven ones first, then the other named ones and the Mixes with a record, a new one at the end (`km_svlist`; `sv_step`, `sv_mixes`, `sv_new`). R on a Mix: another one without a record. The choice does not touch
  `CH_PICK` of Zufall. The driver is still the one of all tabs.
- **Races**: a new best time of a saved seed with a preset without a record appends one (`chl_set_best`), from every tab. Zufall and the result say *Gespeichert* with every preset of a saved seed; Level and the months go by the
  exact record (`sv_saved`), so the time of a month can still be saved.
- **Speichern with another preset than the one driven**: `ch_save` first saves chal-current's challenge when it is the same seed, else its time would have been out of reach.
- **Löschen** drops all records of the place (`chl_delete` -> `chl_drop`, newest first), phantoms and drivers' times too; the question says "Alle 4 Vorlagen ..." (text 1372) from two on.
- **Rows**: "Nr. 77" (text `TXT_CHL_ROW`), columns 130, 270, 396, 634, 730 in all lists (left edges of 800; in the pictures 688 wide: 112, 232, 341, 545, 628): name, track, preset, time, stars (user, 2026-12-30: "können die in den tabellen ihre eigene spalte bekommen, damit sie (linksbündig) genau untereinander sind?"). The times always began at one x, but the digits are not as wide as each other (the 1), so the stars behind them did not. `CHL_X_STARS`: a time is up to 93 wide, three stars 48. `ch_row_time` takes the stars out of the closing tag of `lv_tag` into the record (`R_STARS`), `ch_row_cells` draws them behind the cells of all rows, because `ch_rows_look` counts three cells to a row. They keep the medal's colour in the chosen row, as the time does. The name and the track are 2 further apart since then, for the « of the French "Niveau 6.8". A saved daily one: "200 cc (24.12.26)" (`TXT_CHL_DAY`: preset, day, month, year - 2000), always with the year, the date at scale 0.45 (cb2e3ba) so that the widest, "Bremsversagen (17.01.26)", ends before the time (`challenge_places.py year`).
- **The stars behind a best time** (cb2e3ba): `lv_tag` (also behind `ch_tags`) gives as closing tag the stars and `</color>` (`ch_tag_end0..2`, `medal_stars(k)`), so every time in its medal's colour has them: lists (there in a column of their own, see *Rows*), best time and known line, pause page.
  The medal times on the pause page have them behind the medal's name. Not there: the medal times on the challenge page (the line would run into the picture of the track), the counts in the head, the times on the result page, the HUD, two players.
- **Old files**: written by the game of 1.14-pre282, all entries, times and choices right; `challenges.dat` of 1.13 stays untouched and is not read, as before.
- **Seed or date** (ba7d5b1; user: "der sollte schon bei der strecke stehen z.b. über dem bild der strecke"): `CH_Y_SEED` 286 (290 since 640a772, the picture and the map 4 lower too: clear of the band of `theme_head`), `CH_X_SEED` = the middle of the track's picture, on every page. For it the picture went from 292 to 306 and the map from 388 to 399:
  at the old height the seed would have touched the longest line of values and the head of the list. The seed reaches from 10 to 122 units, its letters begin about 6 below those of the head, so "◀ Vormonat 11/2026 ▶" (package 10) fits above it.
- **Locked level** (ba7d5b1): "Gesperrt: erst Bronze in Level 2.4" (`TXT_LV_WHY`, `CH_LEVEL` - 1: the level right before it, which is the rule) in the line of the medal times, drawn by `ch_lines` while `km_lvlock` is set. *Speichern* is a grey label (`TXT_LV_NOSAVE` 1373).
  The only reason there is: the levels of a month are locked only until level 6.1 is open (since 2026-12-31, [Walkthrough](mhk2-walkthrough.md)), and the walkthrough has no text there.
- **Head of the lists** (a76342f; menu rule 20; user: "orange nur wenn ein rechts/links druck grad diesen picker verändert"): the texts of the choice and the pager always have their arrows ("[", "]"). The pager's colour is written by `ch_rows_look` into
  its text before each picture: orange with the cursor on a row, else white. The choice of the list needs nothing: the menu draws the item selected orange, arrows too. One group: no arrows, as before.
- **Medals above every list** (a76342f; user: "kann glaub auch bei den monatlichen (statt "bis 31.12") und gespeichert angezeigt werden"): `ch_counts` (eax gold, ecx silver, edx bronze; esi = menu) draws them at `CH_Y_STATUS`, `LV_X_COUNTS`; from 100 on at `LV_X_COUNTS_WIDE`,
  32 to the left, only possible on Gespeicherte, where nothing stands there. Levels and months: `km_lvcnt` of `lv_scan`. Gespeicherte: `chl_counts` -> `km_svcnt`, every place with the preset that its row shows, by the same rules as the row (version,
  preset, a faster time of a level): 3 to 7 ms for 900 entries (measured before 2026-12-28; since then `levels1.dat` is in memory too, `sv_levels`). Gone: "Bis 31.12." (`lv_build_until`, `km_lvlast`, text 1299, which is the levels' pager now) and "Noch keine Zeit" of Gespeicherte (the line on Zufall and Täglich stays).
- **Room for package 10**: in units of 800, German: the choice "◀ Monat 12/2026 ▶" 91 to 281, the medals with three two-digit counts about 302 to 550 (one digit each: 319 to 535), the pager "◀ 17-24 von 24 ▶" from about 583. "Vormonat" is about 25 wider: too close to
  two-digit counts. (Done in 640a772: `LV_X_COUNTS` 12 to the right, `LV_X_LIST` 7 to the left.) Else put two blanks in place of three between the medals (`TXT_LV_STATUS`), 10 units.
- **Tests**: `challenge_places.py` (`head`: arrows by keys and page, the medals against the file, 900 entries).

## The best preset on Gespeicherte, leaving a list (1.14, #45, 2026-12-28, b0bfa7e)

- **User's rule:** another entry selected, or the tab opened: the preset jumps to the one driven best: gold, silver, bronze, a time without a medal, else the one it was saved with. The picker has the driven ones first, in this order.
- **Code** (`payload/challenge_saved.py`): `sv_fill` gives each preset of a place its rank in `km_svrank` (0 not there, 1 saved without a time, 2 a time, 3 / 4 / 5 bronze / silver / gold), from `challenges4.dat` and, as `lv_find`, from `levels1.dat`
  (`sv_levels`, in memory behind the places). `sv_best` = what a row shows, `sv_shown` = for the selected row the preset chosen there (`km_svsel`), `sv_mixes` writes the picker `km_svlist`. Python: `challenge_saved_order`.
- **Equal medals:** the usual order of the picker decides, not the time (times of different presets do not compare; decision of the session).
- **It stays** while the entry is selected, also after a race; `chl_load` (another entry, opening the tab) takes the best one. *Täglich* entries are fixed as before.
- **The driver** does not jump: he is one choice for all tabs (`CH_PICK`). The best driver per preset would come from `drivers1.dat`.
- **Leaving a list:** `list_input` (Level, months, *Täglich*, *Gespeicherte*) tests `place & 7`. No other page has groups: the achievements scroll by one row and act as one long list.
- **Tests:** `challenge_places.py` (`list`, `keys`, `head`, `race`), `challenge_levels.py keys`, `challenge_known.py rows`, `test_saved_order`.

## One preset per level of a month (1.14, #45, 2026-12-28, package 6c: 9e8a1b2)

The orchestrator proposed one fixed preset in place of three offers, the user: "Ja, eine feste". So the months look and work as the tab's 48 levels: row = track, preset, time in the medal's colour; *Vorlage* grey, Enter on a row goes to *Weiter*.

- **November and December 2026** have what was the first offer of each seed, so times, medals and phantoms stay: `LV_MONTH_SET`, 2 x 24 bytes (`lv_months`), so the months did not need the old table of offers. It can go when nobody can see December 2026 any more (from February 2027 on).
- **The first offers were spread badly**: November has Federleicht 6 times in 24 and 5 pairs of neighbours with the same preset, December Rakete 4 times and Glatteis twice on Insel; over 240 months the most frequent preset came 4.2 times on average, up to 8.
- **From January 2027 on** `lv_preset` / `challenge_month_presets()`: random place in `CH_DAY_PRESETS` (15) by `ch_mix(10000000h | month << 5 | k)`, then the next one that the track allows (`CH_PRESET_OUT`), that was not there yet, and that neither the level before nor
  one on the same track has; when none is left, all count as new. 1200 months: every preset at most twice, 98 % of the months have all 15, never neighbours or the same track twice, all with medals. A change of `CH_DAY_PRESETS` or `CH_PRESET_OUT` changes the months: `test_months_unchanged`.
- **Numbers**: `challenge_month_slot(month, k)` = ((month & 1) * 24 + k) * 3, as offer 1 had, so files are `month-<1..48>-1.mhk2`. Times and phantoms of the offers 2 and 3 stay on disk: nothing writes over them any more, for no new time has their numbers. At most 96 entries and files, only on PCs that drove
  1.14-pre builds. The months do not show or count them. While their month is one of the two, Zufall still finds such a time with the same seed and preset, without a name.
- **Gone**: the offers' row and keys on page 30h, the letters "G S -" (text 1305, `lv_letters`), `LV_KEYS` 72 -> 48 (`km_lvkey`, `km_lvbest`, `km_lvsav`, `km_lvmed` have a place per level).

## Two players on the levels, the row Fallen, the name at the start (1.14, #45, 2026-12-28, package 7: c57e312, ed47270)

User: "alle 96 sind dann über den multiplayer möglich", "also levels bleiben aber zufällig", "max. energie sollte bei zufall und multiplayer auch auswählbar sein", "multiplayer vom layout her nach wie vor gleich wie 1 spieler anordnen",
"im pause menü bei multiplayer auch anzeigen, welche level grad gespielt wird", "generell am anfang einmalig, wenn man ein level beginnt (nicht mehr bei neustart/wiederholen) die konfig zeigen, also nur z.B. "Level 22\n\nGlatteis"".

- **The stretch of a round:** `tp_new` takes a random one of the 96 (`lv_all`, locked or not), only its seed counts (`lv_of`); the same as now: the next one. `tp_level` looks a level up by the seed (`km_tplevel`, 0 none), so a typed seed
  and an open round from the file have the name too, and `two-round.dat` did not have to change. `tp_name`: the level's name, else "Herausforderung" (page, pause page, start of the race).
- **The preset:** `tp_round` draws offers and Mix like Zufall (`ch_pick_new`), *Auswahl* and *Mix-Chance* look the same but are settings of their own (`TP_SET`), the preset and driver are per player (`TP_PICKS`). Zufall uses the same
  `km_offers` / `km_mix`, so the round keeps copies: `tp_keep` after each change, `tp_draw` puts them back (`TP_KEPT`). A preset 64..127 in the file is a Mix (`ch_known` at `tp_load`). No medals with two players.
- **Items of page 31h** (17 and 21..23 until *Regeln*, see below): 16 driver, 17 reset, 18..20 the offers or the preset and two empty labels, 21 *Auswahl*, 22 *Mix-Chance*, 23 *Fallen* (`TP_ITEM_*`). Up and down go by the places (`grid_target`), onto the offers to the chosen one,
  from above onto the buttons to *Weiter*.
- **No offer chosen at first** (a0ee981, user: "sonst nimmt oft aus versehen immer die 1. option"): `ch_pick_offer` sets `km_tpask` at each draw of offers of two players (a new round, *Neue Strecke*, a typed seed, *Auswahl*, *Mix-Chance*). While it is set: no offer green,
  `TXT_TP_ASK` in place of the values, left / right only move, Enter, a click, R or Entf choose, *Weiter* goes to the first offer (`tp_first`, `tp_ask`). Only in memory: a round that has not begun is drawn anew after a start of the game. Tools: `choose(g)` in `challenge_two.py`; a test that presses *Weiter*
  without it starts no race.
- **The row *Fallen*:** row 4 of `ch_row_input` (`CH_ROW_TRAPS`), only the starter before the first race; the second player has a grey label. The setting is in `TP_SET`, default off;
  `tp_set` copies it into `km_trapon` of the round until its first race.
- **The settings of the mode** (user, 2026-12-27: an online mode fixes them at the start of a match): one block of 4 bytes in settings.dat behind `CH_MIX_SAVE`, `TP_SET`: *Auswahl* (1 = three offers), chance 0..4, *Fallen*, marker 0x53.
  `tp_set_get` reads (an impossible value: all defaults), `tp_set` (eax = the block) is the only writer, `tp_set_part` changes one byte. `ch_mode` / `mix_chance` answer from it while `km_tp` is set. Zufall's own stay as they are.
  Python: `two_player_settings()`.
- **The name at the start:** every challenge. `ch_start` (eax = page) is the one way into the race from a page (level, daily and Zufall, Gespeicherte, two) and sets `km_chintro` = 2; `ch_intro` in `ch_grid` counts down at each start and restart, at 1 it writes both names
  (`km_chintxt`), `race_hud` draws them through phase 1, the whole countdown (+13Ch, 4.0 down to 0), and they fade with the *GO* in the first 2 s of phase 2 (e937511): +13Ch goes on below 0, the game draws the numbers at 0x419954 from x = +13Ch + 1, f = x - trunc(x): scale 2 + f, opacity (1 + f) / 2, so the *GO* goes from 1 to 0 between 0 and -2 s. Both texts take that opacity in their colour tags. A pause stops +13Ch. Test: `challenge_two.py fade`, `series`. y 84 and 118, between the time left at the top and the numbers. **In phase 0** (the camera, the real game waits there for Enter) the game draws no display, so nothing can stand there without a new hook.
  The test builds skip phase 0 (`prep_fps.py`, 0x407081); its bytes written back live show it.
- **Room for the names top right** (f83e1de, user 2026-12-30: "die anzeige rechts oben überlappt bei Spieler 2 leicht mit der zeit"): the game's labels start 200 units left of the right edge, its times 100, so a name has 100 (it was 73 while the times stood too far left, see "Lap text"; that was the fault here). "Giocatore 2" is 104 wide, the Japanese "Player 2" 98. For two players all labels start at 220 (240 until ada111a)
  (`TP_HUD_LABEL_X`, `ch_hudlabel` at 0x419221), the same for both players and all languages. One player, the driver's own line: the names have 100 too. Widest: "Schneemann" 95, "Bonhomme" 93; the Japanese Moorfrosch was 112 and has the scale 0.4 (90).
- **The winner's time** on the page after a round is green (`TXT_TP_TIME_WIN`, `km_tpwin`); a tie: none (f83e1de, user 2026-12-30).
- **Top right for the second player** (menu rule 18): the first player's time, then the own best one (`tp_row_first`, `tp_row_second`), then *Fallen*. A missing time is -1.0 = "--:--:--", never a missing row (user, 2026-12-27). Behind the finish line a faster own time stands first; a tie keeps the order.
  The result pages of a turn (89fc016, `tp_result_lines` in `payload/challenge_result.py`, both pages): "Spieler 1 ist dran" in gold, the time left; two columns (`ch_result_row`) with *Zeit*, then the first player's time and *Bestzeit*
  from fast to slow (`tp_row_won`), a new best time green, for the second player only when it wins (a0ee981); one line: "Neue Bestzeit" (with traps ", 3 Fallen gesetzt") or, for the second player, "Es fehlen 0.97 s"; with the same time "Gleichstand, fahr schneller!", when the time is up only
  "Gleichstand" (fee2fe5, `TXT_TP_R_TIE`; `km_tptie` = the item of that line, `tp_page_left` changes it when the time ends on the open page). The second player never sees a win there:
  the round leaves the race before. So the verdict stands big behind the finish line (a0ee981, `race_hud`, `TXT_TP_FIN_WON`): "Gewonnen" green, "Verloren", "Gleichstand", from the view of the player who drives (user: "dass später auch beim multiplayer
  brauchbar"). `tp_verdict`: eax 1 won, 2 lost, 3 tie, 0 open. With time left a slower try is open: only "Es fehlen". Lost: "Verloren" is the headline (`km_tphead`), `tp_page_left` changes it when the time ends on the open page. The names have texts of their own (`TXT_CH_R_NAME`): the display's 102, 104 have a scale, and the inner scale counts in this game, nested ones do not multiply.
- **`ins` and shifts by cl:** `shl edx,cl` was assembled as `shl edx,1` without an error, and the patch-check cannot see that (listing and bytes agree). Now it is right, another register as the count is an error (`tests/test_asm.py`).
- **Tests:** `challenge_two.py` levels, traprow, settings, old, intro (new parts).

### The pause page is short, the page *Regeln*, the number of traps (1.14, #45, 2026-12-28: 90ad454, d3d4dc7, c495c99, 0dba6e2)

User: "im pause menü stehen zu viele infos", "die 2 spieler seite finde ich etwas voll/unübersichtlich", "neue seite regeln für 2 spieler ist ne gute idee".

- **Pause page:** all lines are one label (`pause_info`), scale 0.6, the first at `PAUSE_Y_HEAD` (121), 30.5 units each, below the second one a gap of half a line (`PAUSE_GAP`: a line of scale 0.3 with an invisible dot, in front of
  `TXT_PAUSE_LINES`, `TXT_CH_P_BEST`, `TXT_CH_P_BEST_NONE`, `TXT_TP_P_HEAD`). There is room for five and the gap in every mode, so the volumes and buttons do not
  move any more (`PAUSE_Y_NEW`: 294 / 330, 394 / 434 / 474, a fourth button `PAUSE_Y_WAY` 514). The best time beside the medals would leave the screen in French. `pause_ch_items` writes the challenge's lines, `pause_opp` those of a championship.
  Texts: `TXT_PAUSE_*`, `TXT_CH_P_*`. `pause_look.lines()` reads them for the tests, `gap_at()` says where the gap is.
- **Page 33h, *Regeln*** (`PAGE_TR`, `payload/challenge_rules_page.py`): items 0 *Auswahl*, 1 *Mix-Chance*, 2 *Fallen* (rows 2..4 of `ch_row_input`), 3 *Punkte zurücksetzen*, 4, 5 two lines, 6 *Zurück*. After
  `TP_FIRST` the rows are grey labels with "Änderbar vor dem Start der nächsten Runde"; no reset in `TP_SECOND`, as before. With all presets *Mix-Chance* is a grey label, so there is no hole.
- **Page 31h now:** 17 *Regeln* (`TP_ITEM_RULES`, at `TP_Y_BUTTON` above the line about the rules, as far as *Erweitert* above its lines; down from the driver, or Enter there, leads to it, then to
  *Weiter*; left and right stay on it), 18..20 the offers; the points, the status, the times and the line about the rules
  (`TXT_TP_SUM` + 2 x mode + traps) have the same places in every phase.
- **"3 Fallen gesetzt":** `traps_set` (traps.py) gives the text only to the first player after a new best time with traps. Behind the finish line (`race_hud`, y 84) and on the result pages in the line "Neue Bestzeit, 3 Fallen gesetzt", both green.
  It counts only the new ones (a0ee981, user): `trap_store` counts elements that are not in `km_trapel` into `km_trapnew`; 3 old, 1 hit, 2 new = "2 Fallen gesetzt"; none new = no line. The line *Fallen* top right counts all.
- **Tests:** `challenge_two.py` (`rules()`, `home()`, `sums()`), `challenge_traps.py lay` (the line and pictures), `menu_markers.py two`, `items_pause_look.py`, `challenge_layout.py pause`.
  Text ids 1418..1424 and 1425..1427 (`TXT_TP_SUM`), 1428, 1429 are taken; free: 1430 and up. Free page: 34h.

### For an online mode later (nothing is built)

User (2026-12-27): "später online sollen die multiplayers settings am anfang einmal festgelegt werden zw 2 spielern und danach muss ein spieler eine änderungaanfrage senden um es zu ändern".

- **Settings of a match:** the dword `TP_SET`, sent as a whole and set with `tp_set`, which checks it. Between rounds it may change at any time; an open round keeps its preset and `km_trapon`.
- **What a round sends:** the seed (`km_tpseed`; the level follows from it, but a level of a month only while both PCs have the same month, so send the level's name or month and number too if it has to show), the preset (`km_tppreset`, 0..18 or 64..127 = Mix 1..64),
  the draw version (`CH_DRAW_VERSION`) and the patch version, who starts; from each turn the driver and the best time (float, compared by `tp_cents`), the phantom of that run, and the traps (`TRAP_HEAD` + up to 32 entries).
  `two-round.dat` holds all of it but the phantom and the versions (`TPR_FIELDS`, then the block of the traps).
- **Not sent:** the offers and the chance's draw; only the starter's PC draws them, the other one gets the preset.

## The week: *Täglich* as a list (1.14-pre301, 658d681, #45, 2026-12-28, package 10)

- **User:** the proposal was answered with "ja, so bauen". 7 days Monday to Sunday and the sum in the 8th row, this week and the last one, missed days until the week ends, only the day itself counts for
  the streak and *Eine Woche*. The arrows of the picker are always there, "aber orange nur wenn ein rechts/links druck grad diesen picker verändert".
- **Page 32h** (`PAGE_WK`, `payload/challenge_week.py`), items as on 23h / 30h: rows 0..7, buttons 8..11, tabs 12..15, driver 16, the week 17 (`LV_ITEM_LIST`, two choices, turns over). `list_input(a, "wk", ...)` with the
  routines `wk_row`, `wk_total`, `wk_over`...; `challenge_rows.py` got `R_LABEL` (the row is a label) and `R_NAME` (its name as a text). Page 22h is only *Zufall* now.
- **A day to come** is never drawn: "???", grey, no focus. `wk_total` counts only up to today, so the keys stop there.
- **The file** `data\Phantom\week1.dat`, 128 bytes: `WK_MAGIC`, `CH_DRAW_VERSION`, the Monday on which the last week was shown first, 14 slots (day, best time) at day % 14, a checksum. Damaged or of another
  draw = empty. `wk_read` takes over a time of today in `DAY4` (`DAILY_ENTRY`) from a build before; the entry of 1.13 (`DAYC`) has another draw and is not taken. Old `daily-<day>.mhk2` files stay, as those of the months do.
- **What counts:** `ch_grid` writes `km_runday` at each start and restart (UTC day). Best time and phantom: when the challenge's day is in the same week as that day and not later (`wk_open`, `wk_run`). Streak, days with gold,
  *Eine Woche*: only when both are the same day (`st_challenge`). A made-up day counts as a challenge with its medal. A restart after the week's end counts nowhere, unless the day is saved. A saved day keeps counting under *Gespeicherte*.
- **Eine Woche:** `st_week` writes `a_week` (the field of `a_beststreak`): the days from Monday to the last one when the streak reaches back to that Monday, else 0. Whoever has the achievement keeps it.
- **Last week first:** once per week, only when it has a time. After a race over the week's end the way back shows the last week with the day selected, and counts as shown.
- ***Nächster Tag*** (f83e1de, user 2026-12-30: "bei täglich sollte man auch auf Nächster Tag springen können, falls schon freigeschaltet"): on the result page, the pause page and behind the finish line, in the place of *Nächstes Level* (its texts + `TXT_CH_NEXT_DAY` = 260).
  The day behind the one driven (`wk_after`), grey while it is not open; months and years do not matter (a day is a number). From Sunday it goes to the Monday of the new week once that is there (`wk_return` does not show the last week then). If the day is gone when the page opens (the clock was set), nothing starts.
  Test: `challenge_week.py next`.
- **The 8th row** has no name since 2026-12-28 (user: "im täglich tab braucht es das wort "Summe" glaub nicht"), only "1 von 7" and the time.
- **Level:** the picker says "Vormonat 11/2026" for the month before; the pause page and *Zufall* still say "Monat 11/2026, Level 1.7".
- **Tests:** `challenge_week.py`; Python: `challenge_week_*` in `model.py`, class `Week` in `tests/test_challenges.py`. A test sets the day by writing `ch_today` (`L.set_day`), never the PC's clock.
  The game writes `settings.dat` only when a race starts: a test of an older build must start a second race before it kills the game.
- **The tabs after a race** stood one over the other in the middle, on every challenge page (since the tabs in the game's style): `ch_return` builds the page before the menu's first frame, so
  the menu had no scale yet (`MENU_SCALE_X`, 0) and the text renderer still had the race's (`HUD_FONT` +4Ch, +50h). `ch_return` sets both now, as 0x41494F and 0x415B77 do. A page built before the menu's first frame needs that.
- **English weekdays** have two letters (Mo Tu We ...): with three, the marker « of a selected row touches the track.
- **1.13** has another challenge page (three buttons, *Täglich* is item 1, *Weiter* item 4): `challenge_week.py old:<build>` knows both.

## The challenge rework: agreed concept (user, 2026-12-23/24; #44, #45, #37)

Built point by point in sub-sessions; a point that is built has its own section. Online is only 2.0.

1. **Six-digit seeds and lengths**: built, section above.
2. **Preset and driver leave the seed**: built, section above. The seed fixes only the stretch; the player picks one of the 20 built-in presets or a Mix (package 6; no own
   slots) and one of the 7 drivers. A list entry = seed + preset, with one best time and one phantom; the driver does not split
   entries, but the phantom keeps its own. The daily keeps a fixed driver and tuning for everybody: half the days one of the
   64 sets, half a preset; the 64 sets are the Mixes of Zufall too (package 6).
3. **Medals per preset**: built, section above. 20 presets x 8 tracks measured; one medal time per seed + preset, the same for every driver (the daily
   keeps the driver's factor). Evaluate driver x track (Schneemann on Sumpf); bad pairs leave the daily and the offers.
4. **Free or 3 offers**: built, section above. The offers of Zufall are random since package 6, the months have none any more (6c); those of two players too (7).
   The sender picks one, the receiver drives the same preset, the driver is open.
5. **Tab "Level"** (first tab): built, section above. 50 fixed levels (seed + preset, driver free, harder with time); at least bronze opens the next,
   no skips; the user re-sorts them after driving, so the order is one simple table and medals belong to seed + preset. Second list:
   30 monthly stretches, all open at once (since 2026-12-31 they open with level 6.1).
6. **Two players on one PC**, one after the other, 1:30 per player, best time counts, a running try may be finished; the second
   player drives the same preset against the first one's phantom. A total score in the save, with a reset (question first); in the
   score line "3 : 2" is larger than "Spieler 1" and "Spieler 2".

## Medals of the drivers and the symbols of the groups (2026-12-31)

- **Drivers** (1635e95): `CH_PACE_CHAR` is (0.988, 1.010, 1.040, 1.020, 1.000, 1.050, 1.011), no longer the pure measurement (0.988, 0.992, 1.011, 1.003, 0.983, 1.012, 1.011;
  `pace_fit.py` and `pace_pairs.py --tables` still print that). Daily challenges only. Over 730 days gold is later by at most 3.8 % (Kröt), 2.9 % (Moorfrosch), 1.8 % (Lesshuhn),
  1.7 % (Pumpkin, Schneemann), 0 for Moorhuhn and Hank; never earlier. Medals of saved days are computed anew each time. The counts of the stats (`st_challenge`) are booked at the
  finish and stay.
- **Levels 3.1 and 3.5** (1178f0b) swapped their presets: 17 = 187944 Formel 1, 14 passes; 21 = 575846 Mondfahrt. `level_table.py` marks 21 with "!": no clean pass, most karts fall at 55/64
  of the lap. In two races with *Verbesserte Fahrer* all 24 passes got through, 23.3 to 42 s, median about 29 s with the falls. `LEVELS_CRC` 0x01C20D91.

- **Ägypten** (314ded1): Ägypten since 1.14-pre463: laps, shape and REACH are the old ones minus the gain of the improved karts' line into the cave (cells 10 to 15 of 64). Eight slippery sets and Rallye keep the old shape (`CH_PACE_ROAD`, `CH_PACE_ROAD_SETS`; a key (3, s - CH_SET_COUNT) is a set). `test_pace_road` holds this list against `RT_GRIP`. Rakete has a shape of its own (old shape minus its gain). The columns "Bronze / best pass" of the level table compare with karts on the old line.

**Themes** (6106b30):

- `THEMES` (consts/challenges.py): 6 packs, then January to December; `challenge_theme(id)` = `theme_of` (CH_LEVEL -> theme, -1 none); with two players `km_tplevel`.
- The picture: `pic_tex` asks for `<PP>\Misc\Hud\<TP>\mhkpacks.png`. There is no such file; `logo_read` sees "mhkp" and jumps to `theme_image`, which makes an RwImage 512 x 256 out of
  runs (`PACK_SYMBOLS`, 16.7 KB: white, opacity 0..15). So the game handles it like its own textures. Cells 64 x 64 and the same in 32 x 32; the band is a cell too.
- Loaded each time the level page is built (`theme_load` in `lv_build`) and at the race start (`ch_intro`), raster in `km_themes`. It works there: the race's textures are loaded by then.
- `theme_head` (640a772; user, 2026-12-31: "kann das symbol lieber beim level/monat picker stehen? sodass die farbe auch als hintergrund genutzt wird", "ja links ist besser"): on the tab *Level* a band in the
  colour of the group shown lies behind the choice of the list, the symbol on its left. It replaced the tile right of the pager. `menu_pics` calls it before the menu's items, so it lies under the text. It measures the
  text in every frame (no `km_*` byte is free). The band is drawn in three parts, so the fade is as wide in any language and the symbol has the full colour behind it. `THEME_HEAD_RIGHT` = True puts the symbol on the right.
  For its room: `LV_X_LIST` -222, `LV_X_COUNTS` 38, `LV_X_PAGER` 274. The widest case, Swedish "Förra månaden 12/2027" with 10, 10 and 4 medals, touches nothing. The choice itself is never grey: a locked month only has grey rows.
- `theme_band` (race_hud, before the texts, same fade): measures both texts (`TEXT_RECT`), at least THEME_HALF_MIN. A fixed place did not work: a month's name is 1.7 times as wide as a level's.
- `KART_MEM` is full to the byte again (`km_themes` took the 4 bytes of `km_chback`). The planners moved to 903000 (E2E_PLANNERS).
- Symbols: `sandbox/tools/pack_symbols.py [preview.png]`; test `challenge_themes.py`, passed in 7 languages; pictures of the list looked at in all but Italian (there only the race start). In Japanese its part `start` stops in the test's own `way_out_of` (it compares the kana as cp1252).

## Short stretches (1.14, #35 #45, 2026-12-31)

User: "auch ein paar kürzere abschnitte [...] etwa 15% kurz [...] für gold ruhig etwa mind. 5 sekunden [...] die levels, dessen seeds erwischt wurden [...] muss ich halt nochmal neu fahren".

- **Rule** (`CH_SHORT*` in `consts/challenges.py`, `model.challenge_short`, asm `ch_split`): m = (j * 97 + 22) % 250, short when m < 38 (15.2 %). Length: rows 8..15 of `CH_LEN_TAB`,
  450 m (Fabrik 350 m) + m equal steps to just below the track's shortest normal length. All other seeds keep stretch and medals (22,491 sample draws: 0 changes); the draw stays one-to-one. Least gold 5.3 s (Fabrik).
- **Old times**: `CH_SHORT_VERSION` = 2 is the draw version of a short seed (`seed_ver`), 1 stays for the others. `chl_fix` takes the best time from an entry of version 1 with a short seed
  (`chl_read`, `sv_read`, `sv_levels`: levels, saved, drivers). `week1.dat`: bit 30 of the day (`WK_SHORT`, `wk_tag`); `two-round.dat`: the version of its seed. No new file or format.
  **A made-up entry in a test needs `P.challenge_seed_version(seed)`**, or its time is dropped when the seed is short.
- **Levels hit** (gold / silver / bronze now). 6.6 also got another seed (before 685685: a standing start lost 2 to 3 s there, 7 of 8 runs missed bronze):

| Level | Seed | Preset | Metres | Medals |
| --- | --- | --- | --- | --- |
| 1.7 | 799437 | 150 cc | 711 | 16.29 / 18.10 / 20.27 |
| 2.3 | 356716 | Schwergewicht | 551 | 12.26 / 13.62 / 15.26 |
| 2.8 | 846854 | 200 cc | 864 | 15.87 / 17.63 / 19.75 |
| 3.7 | 752344 | Rallye | 754 | 12.82 / 14.24 / 15.95 |
| 4.2 | 205845 | Rallye | 670 | 13.47 / 14.97 / 16.76 |
| 6.1 | 186769 | Formel 1 | 462 | 6.01 / 6.68 / 7.48 |
| 6.6 | 690452 | Mondrakete | 653 | 10.35 / 11.49 / 12.87 |

- **Unlocking**: only the level right behind a hit one closes, and only without a medal of its own (1.8, 2.4, 3.1, 3.8, 4.3, 6.2, 6.7). A part of the challenges that opened with it stays open once it was used. A new medal opens both again.
- **Medals**: the normal tables, a second full-throttle line (`CH_FLAT_SHORT`) and a start loss that is never below the force model's (`CH_PACE_SHORT_LOSS`: Schwergewicht 0.69 -> 1.34 s, Formel 1 + 0.09, 26 of the 64 sets).
  8 standing starts per level (`short_runs.py`): 1.7 all gold, 2.3 six silver, 2.8 seven with bronze, 3.7 four silver and four without, 4.2 seven bronze, 6.1 two of eight (three never finished), 6.6 new five of eight.
- **Open**: Schwergewicht is hard for the computer driver on short stretches: 1 of 12 random ones reached bronze (it often loses 5 to 9 s at the start on Burg and Bergwerk). Normal level 3.4 has the same (1 of 8). Left so.
- **Real finish** (`challenge_short.py drive`): the clock stops -0.2 to +0.9 m from the line on 1.7, 2.3 and Fabrik (seed 500021). There the line lies right behind a crest of the grating: it can be seen only from a few metres.
- Tests: `challenge_short.py`, `short_runs.py`, `can_model.py --short`.

## The finish line on the road (1.14, #35, 2026-12-31, `payload/finish_line.py`)

User: "ziellinie reicht glaub ich" (no start line, no game files changed). Two rows of 8 squares, the clock stops at the seam between the rows.

- `finish_world` takes the place of the call RpWorldRender (0x527E30) in World::Draw (0x481698, its only caller, once per camera): so the line lies on the track and under shadows, items and karts.
- **The menu draws a world too** (0x415BCF), with the race's CarManager, path and rasters already freed: without the test for the game state (`RACE_STATE_VT` 0x595D44 at [[MAIN_PROGRAM]+4]) the game crashed at 0x4438E5 on the way back to the menu.
- It uses the game's projector (PT_PAINT 0x47A300 thiscall (matrix, box, fade), a ProjectedTexture of 0x60 bytes, here on the stack): collects the triangles of the track in the box, draws them again with the picture, `D3D_ZBIAS` 1 around it. Nothing is made or freed, so restart, pause, next level and two players need nothing.
  Picture: `finish_load` in `ch_grid` -> `pic_tex` -> `logo_read` sees "mhkl" -> `finish_image` (128 x 32, an empty edge: the projector clamps the edge over the rest of a triangle).
- Place: the path point fn 0x4438D0 (out, place, across, 0) at frac(CH_START + CH_LEN); straight across the middle line, because the clock takes the nearest point of that line. Measured: the clock stops 0.2 to 0.7 units behind the line (a frame's way plus the game's steps of 0.67).
- Height: three rays down (0x4923C0) from 3 units above the path; the path's own height is up to 4 units off on Burg. In a gap (jump) no ground, no line: Bergwerk 0.334, Ägypten 0.746, Fabrik 0.812, some others, under 1 % of the places.
- **The path has a kink at the lap line** of Moorhuhn X and Sumpf (place 0.9955 to 0.9995 stands almost still and runs back; weaker on Ägypten, Fabrik, Bergwerk): the direction there comes from points further off (`FIN_NEAR`). The GRID had the same fault (seed with k = 399, start 0.9975, on Moorhuhn X: the wrong way round), fixed in 1.14 by `grid_point` (`payload/challenges.py`, in place of the PATH_POINT call 0x430D50 in the car's message handler): in a challenge, for "start left" / "start right" (across 0.4 / 0.6, a set-back has 0.5), a tangent against the chord from 0.005 (`GRID_NEAR`) before to 0.005 behind the place gives way to that chord. Only k = 399 on Moorhuhn X changes. Not by an angle: hairpins (track 3, k = 275) are off by 65 degrees rightly. 0.9990 stays crooked, no challenge starts there.
  Left as it is (orchestrator): at k = 399 the distance shown drops by about 5 m at the start, because the path runs back on itself. On Sumpf (`[0x5E84A4]` = 8) the game itself keeps every grid place 20 units away from the lap line (0x430C9C), so k = 0..3 and 397..399 start up to 20 units off; that is why Sumpf was never wrong. The reset zones of a path ([path+A4h], fn 0x443FC0) move a start in one to its beginning too.
  Test: `challenge_grid.py` (all 3200 starts, 5 minutes for 8 tracks; k = 108 of track 3 varies by 0.6 units from run to run, before the change too).
- `hole_face` (items.py) also drops the walls for this projector (blend 5), not for the karts' shadows.
- The game's own painted line is part of the ground texture (`Boden_Start_UV` in level.bsp): it stays. It looks brown and worn, ours is black and white.
- Costs nothing measurable (2.17 ms per frame with it, 2.17 without). Test: `finish_line.py`.

## Tests of short stretches and old saves (1.14, 2026-12-31)

- `challenge_gaps.py <build> <out> [seed ...]` (new): short stretches with the recorder and with the shortcuts. *Abkürzungen* on: the computer's driver takes
  none in a challenge. Made to take one (car+308h, "a human drives", set to 0; `routes_on` answers yes), the race ends once with the clock's time.
  A line inside a shortcut (seed 137904, Moorhuhn X): the kart passes beside the line, the way stands at 0.544 and jumps to 0.615 where the kart
  comes back to the road; the race ends in that frame, 36 m behind the line. Slower than the road (14.1 s against 13.1 s).
- `old_save_open.py` with `old_save_make.py` (new): real saves of the build before the step-by-step opening.
- `challenge_tabs.where` does not know the active tab when tabs are locked (their grey is another one).
