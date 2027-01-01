---
name: mhk2-menu-extras
description: "Main menu and runtime-memory extras of patch 1.12: the update check (thread, WinINet, GitHub API, button, switch, test builds without it), the free runtime memory of the _rwdseg page and who uses which part, how tests fake a newer release and stub ShellExecuteA; the plan for saved challenges and for stats / achievements with an in-race popup (user, 2026-11-30)"
---

## Update check (user, 2026-11-30; built as the first of three 1.12 features)

User: "an 'update available' button on the start page that links to the github page and shows if
e.g. 1.12 is available on the releases page". Asked: every start + an options switch, default on
(the user chose it over "no switch" and "only on a button"). Later: "add a space between beenden
and the update button" -> button at y 515, version line 540 -> 552.

- The exe already imports WinINet (InternetOpenA 0x5955AC, InternetConnectA 0x5955B0,
  HttpOpenRequestA 0x595598, HttpSendRequestA 0x59559C, InternetReadFile 0x5955A0,
  InternetCloseHandle 0x5955A8), ShellExecuteA 0x595334, LoadLibraryA 0x5952F8, GetProcAddress
  0x5952FC. No CreateThread import: found with GetProcAddress(kernel32).
- `upd_start` runs from `main_build` (main menu object only); `upd_thread` GETs
  `api.github.com/repos/Markimk13/mhk2-experiments/releases/latest`, `upd_parse` finds
  `"tag_name":"v` (at about byte 1450 of the answer), compares major.minor with the patch's own
  release (PATCH_VERSION's two numbers; a -preN build counts as its coming release).
  UPD_STATE 0x885200: 0 idle, 1 asking, 2 not newer, 3 newer, 4 failed, 5 switch off, 6 test build.
- `main_update` (page_update dispatch for page 0, main menu object only) rebuilds page 0 once
  state 3 arrives (selection kept) and catches "menu select" on the button (UPD_ITEM).
- Switch: settings marker `NOUP` at gp+UPD_MARK (gp 0x2DA4, file 0x2DA0) means off. Options items
  now 7 unlock, 8 phys, 9 V1.1, 10 update, 11 Zurück (y 438 / 490). Texts 185 on, 186 off, 187 button.
- **Test builds never ask GitHub**: `pu_noinst.apply` zeroes the byte behind `MHK2UPD` in
  .mod200 (`update_check(d, on)`); jobs would otherwise send ~60 requests per run (GitHub allows
  60 per hour without a token).
- `classtest.py update`: fakes state 3 + tag "1.99", checks the button, "menu down" reaches it,
  "menu select" calls a ShellExecuteA stub (since 2026-12-25 in unused zero bytes behind the code, `UPD_STUB`, no memory taken in the game; the IAT page made
  writable with VirtualProtectEx; never open a browser in a test: it takes the focus), then one
  real request with `upd_net.exe` (tag 1.11 on 2026-11-30, state 2) and the switch off / on.
  Use `ctypes.WinDLL("kernel32")` for VirtualProtectEx: harness's kernel32 argtypes break it.

## Free runtime memory, _rwdseg page 0x885000..0x885FFF

| Range | User |
| --- | --- |
| 0x884D04..0x884FFF | test builds' slots (.data tail) |
| 0x885080..0x88509F | held arrow keys (1.12): REP_FIRE, REP_INJ (tests), REP_T (4 floats), REP_COUNT |
| 0x8850A0 | CONF_KIND: what the question page 26h asks (1.12, issue #22) |
| 0x8850A4..0x8850B3 | button click (1.12): CLK_N, CLK_BASE, CLK_PEND, CLK_OWN (tests) |
| 0x8850B4 | PICK_LAST: the tuning page's entry selected last |
| 0x8850B8 | ITEM_K (1.13, #42): speed factor of the thrown power-ups for this race (top speed of the class / of 150 cc, at most 2), 0 = stock |
| 0x8850BC | INPUT_SYNC (1.13): frames since the frame loop started, up to INPUT_SYNC_FRAMES (no input from the loading) |
| 0x8850C0 | ITEMX_SEL (1.14, #43): the item of the page of strengths 2Bh, 8 = *Alle Items* |
| 0x8850C4..0x8850FB | SHOT (1.14): the key F12: held, note, its time, count and duration (tests), the rest only while a picture is taken |
| 0x885100..0x8851FF | challenge block CH_DATA (1.12: +90h..+ACh saved challenges, +B0h..+DCh stats runtime RT_*, ST_POP_*, +E0h..+F0h this race for the result line RT_N_CRASH, RT_TOP, RT_N_USED, RT_N_GIVEN, RT_N_HIT; 1.14: +F4h CH_PRESET, +F8h CH_BESTCHAR) |
| 0x885200..0x88521F | update check |
| 0x885220..0x8853DF | power-up hits HT (1.12): +0 popup queue (64 bits), +8 karts hit (0..31, debug display), +0Ch KEY_SEEN (1.14: a key the menu took this frame; before: laps per kart, now `km_lapmask`), +10h MOUSE_LET (1.14), +14h rocket that reached the player, +18h..+20h last hit (tests), +24h..+2Ch page of achievements, +30h..+3Ch left / right on buttons (NAV_PEND, NAV_PAGE, NAV_ITEM, NAV_MENU), +40h PU_TAB (12 x 20h) |
| 0x885404 | hide_faces counter (tests) |
| 0x885410..0x88542F | debug display (1.13): DBG_CRASH_T, _ANIM, _PREV, DBG_USED_T, _ITEM, DBG_HIT_T, _TYPE, DBG_GIVEN_T (race clocks of the last counted event; the race recorder reads them) |
| 0x885430..0x88547F | achievements of one race (1.13): RT_LAPS, RAM_T and RAM_ANIM (unused since 1.14: `km_ram_t`, `km_ram_anim`), RT_BEHIND_T, RT_CAN_T, Geschenkesammler BOX_FULL, BOX_MASK, BOX_LAP, BOX_OK; 0x885444..0x88544F the held top speed (1.14: RT_LOW0, RT_LOW1, RT_LOW_T); 0x885450 FIN_RASTER, the picture of a challenge's finish line (1.14); free: 0x885454..0x885467 (`finish_line.py` uses 0x885458..0x885463 as scratch) |
| 0x885480 | RT_VTOP (1.13): player 1's speed for the top speeds, its rise limited (TOP_RISE) |
| 0x885484 | HS_MUSIC (1.13): the highscore music object the result pages started (the restart fix) |
| 0x885488..0x885493 | the cheer of an achievement (1.14, #41 point 5): CHEER_N (cheers played), CHEER_OBJ (the last sound object), CHEER_SKIP (left out: player 1's kart shouted itself); tests |
| 0x8854A0..0x8854FF | HSV_BUF (1.13): a highscore row's name with the version, then each grey string of an old row |
| 0x885500..0x885FFF | update check: GitHub's answer (used once at startup) |

The rest is free. Check this table before taking memory for saved challenges or stats.

## Next (user, 2026-11-30, one commit each, in this order)

2. **Done (see [[mhk2-challenges]], "Saved challenges").** Save / delete challenges (random and daily), load one by seed; unlimited saves, each with best
   time and phantom; keep the current random one's best and phantom so it can be saved after the
   race; a scrollable list page like the settings page with the details of the selected one below.
3. **Done (1.12, see "Stats and achievements" below).** Stats (playing time, wins, average place, medals) and achievements (championship wins per
   class, over 500 km/h, ...), plus a popup in the race when one is earned. The user wants the
   list proposed first, before code. The HUD speed hook (HUD_SPEED_HOOK) can draw the popup.
   Approved list (2026-11-30): stats as proposed plus the highest average speed with its track;
   achievements as proposed plus items used with success, harder ones (a race without hitting a
   wall, without using or being hit by an item, ...) and winning with the preset Formel 1 (or
   other presets). Popup not in the middle of the screen.

## Stats and achievements (built 2026-11-30, third 1.12 feature; test `stats_test.py`, 29 checks)

- **Save**: 30 dwords (`ST_FIELDS`) in the highscore entry 50 cc track 9 (gp+7D4h, file 7D0h),
  marker `STA2` since 1.12-pre5 (`STAT` blocks of pre4 start new; `st_init` zeroes the block
  once). `ach` + `ach2` are one bit string: bt / bts with a register index reach bit 63. Slots 8..31 of class 0 are unused by the game
  and the patch (records use 0..7, tuning 32.., own presets / daily / name 59..63).
- **Per frame** `st_hud` from the HUD speed hook (player 1, after the speed line; eax = x of
  "Runde", ecx = y scale): `st_frame` (race clock step <= 0.25 s, horizontal speed, crash = car+29Ch
  turning into 16..19 (from anything but 16..19/21, so grinding a wall counts once) or into 20
  (respawn: fell off the track or set back; user 2026-12-01: "don't count scratches as Unfall,
  but falling off the track should count"; the scratch 21 alone is no crash; test
  `crash_reset_test.py` posts "reset car" through the command slot), power-up used = car+270h >= 0 -> -1 unless car+29Ch = 24 (a hit clears
  it too); hits on the player come from `pu_hit` (the pre4 check "car state 24" was wrong: car+2D0h
  is the race phase 0..5, so pre4 counted no hits and *Unberührbar* could not fail);
  a new race = another car pointer or the clock going back), then the popup (`st_pop`: queue
  bits at ST_POP_Q, 4 s by GetTickCount, `HUD_DRAW_TEXT` at y 430 x yscale, bottom left).
- **Finish** `st_finish` from `ch_finish` (stock path: after laps >= 3, ebx = 0; challenge path
  after the setne). Place = [[RACE_GET()+48h]+0]. Mean speed only outside challenges and with
  >= 10 s. `st_challenge` from `ch_promote` (medal, streak, gold days; a daily only when the run began on its day, `km_runday`).
  `st_record` from `phantom_promote` after the copy (ebp is promote_pc there: it calls tune_base).
- **Trophy page**: `trophy_build` (page_build, page 1Bh) counts a win once per race (RT_TROPHY,
  cleared by a new race); the game's own trophy code in SetPage clears the items after
  page_build, so the labels come from the hook at its end 0x4146CC (`trophy_end`).
- **Pages**: 16h item 3 "Zurück" -> "Statistik" (y 400; item 2 "Meisterschaft" 365 -> 360, so the
  three buttons are 40 apart and "Statistik" clears the line: the user found 410 "still too close"),
  the game's line item 5 420 -> 445 (at 420 it crossed "Statistik", the user saw it in pre4), a new
  "Zurück" item 7 (y 475);
  `hs_update` catches select on 3 and 7. Stats page 24h: two columns (user 2026-11-30, "too
  much text", centred lines): **the text tag `<halign left|right>` aligns to an edge that the
  item's x moves: left edge = x, right edge = 800 + x** (tags of the renderer at 0x5A01B8:
  valign top/bottom/center, halign left/right, center, font, color, scale, br). Names
  `<halign right>` at x -410, values `<halign left>` at x 410, three label pairs (tune_printf
  takes at most 10 numbers), rows 26 apart at scale 0.6. Achievements 25h: 8 buttons at full size (with `<scale 0.6>` the
  menu's » « sat as if the text were full size) that scroll like the saved challenges (ACH_TOP / ACH_SEL / ACH_PREV, `ach_update`), the selected
  one's position "n von 35" at y 400 (ACH_Y_COUNT, the saved list's TXT_CHL_COUNT; user 2026-12-01: "the achievements
  should also get it"), the explanation moved 410 -> 440 (three lines still clear Zurück at 540; checked
  de / en with `doc_shots.py --only-ach` on escape and presets), earlier: explanation at y 410 and its state at 444 ("Erreicht!" or "Stand: n von m" from the
  table `ach_prog`). Texts from 600 names, from 1520 explanations (`TXT_ACH_DESC0`, before 640), 680..698.
- **Trap: `fpu_flags` (fnstsw ax) clobbers eax.** `st_check` reloads the achievement id after
  the compare; the first build unlocked nothing for float thresholds.
- 2-player mode counts player 1 only, for the stats and the achievements alike (see below).

## Achievements from saved times and Mix presets (1.14, 2026-12-29, package D, #45)

- **The four** (one player only, the user's choice): `lv48` *Goldsammler* (gold in all 48 levels), `lvmonth` *Goldener Monat* (gold in the 24 levels of one month),
  `drivers7` *Alle am Steuer* (a time with all 7 drivers in one highscore list), `mix10` *Gut gemixt* (10 different Mix presets finished). Code `payload/ach_lists.py`,
  goals `ACH_LISTS` (`consts/extras.py`). None needs a step of the walkthrough. 43 in all.
- **Nothing saved for the first three.** `ach_golds` counts with `lv_scan` and puts the drawn challenge and the race's settings back; it runs at the end of `ch_promote`, only after a run
  with gold. `ach_drivers` counts by the rule of *Pro Fahrer*, at the end of `tt_run`. `ach_first`: one look at old times per save, in the main menu. Months: only this one and the one
  before can be looked at, because older ones are not in the level file's lists.
- **Saved for *Gut gemixt*** (the user allowed 64 bits, "ja merken"): `ACH_MIX` = gp+0x2BEC (file 0x2BE8) behind `LANG_MARK`: `MIX0` = the look at old times is still to come, `MIX1` = done; then 64 bits,
  bit n = Mix preset n (`CH_SET`), to gp+0x2BF8. An older build ignores the block, but counts all earned bits in its "n von 39".
- **"Finished"** = `st_challenge`: any challenge of one player over the finish line, a day with a Mix too. Two players never.
- **Reset:** *Erfolge zurücksetzen* clears the 64 bits, the marker stays `MIX1`. The achievements of the levels (`lv48`, `lvall`, `lvmonth`) come back as soon as ONE level or level of a month is driven to its end, with any time, from any tab (`ach_level_run`; user, 2026-12-31: "dann reicht es vermutlich, nochmal eines dieser level zu fahren, weil die zeiten würde ich nicht mit resetten"). Not from opening a page (`lv_look` counts the medals but gives none), a level given up or a daily challenge. *Alle am Steuer* comes back with the next time trial in a complete list. Test: `ach_lists_test.py first`.
- **Test** `ach_lists_test.py <build> <out> [levels month first short drivers mix daily two older:<build before> look]`; unit tests `tests/test_ach_lists.py`. Text ids 1520..1583 are the explanations' now (names 600..663).

## Two-player races and the resets (built 2026-12-02, 1.13; user: "check for inconsistencies ...
especially the two player game modes? also, the two player game mode should only count to the
achievements, not for the stats. and for stats and achivements, add a button for each (with
confirmation) to reset each (separately)")

- **What the audit found** (`twop_probe.py`: a duel and a championship of two, stats before and
  after, the popup in the split screen; `pause_look.py --mode 2`): a duel has 2 karts and no
  computer karts, yet it counted as "race against computer karts", as a win, and gave *Unberührbar*
  / *Ohne Hilfe*; *Jeder kriegt was* was one hit in a duel; the popup at y 430 x y scale sat in
  player 2's half and player 2's picture covered it (the HUD's y scale is the same in modes 2 / 3,
  each half is 300 units); the duel's pause page showed "Gegner: Tempo ..." (`pause_opp` only
  skipped mode 0). Also English: "Races ... 120 of them against computer karts" ran off the right
  edge (pre-existing) -> "%d, %d against computer karts".
- **Decision (user, 2026-12-02, after two versions that gated 2P races: "the stats should match
  the achievement's intermediate state", "also player 1 in a two-player mode should count for
  stats+number achievements", "make sure that both numbers like total km are matched if both are
  reset at the same time"; asked whether player 2 earns single-race achievements: "Player 1
  only"):** player 1 counts for everything in every mode (stats, a_*, all achievements), player 2
  for nothing. The only 2P difference left: a duel is no race against computer karts. The
  thresholds have counters of their own for the resets: `a_top f`, `a_dist f`, `a_time f`, `a_used`,
  `a_records`, `a_ch`, `a_streak`, `a_lastday`, `a_week` (the days for *Eine Woche*, `st_week`; before package 10 `a_beststreak`, the longest streak) behind `presets_n`, marker
  `a_mark` = "ACH2". `st_init` copies them from the stats once (`ST_A_COPY`) for a 1.12 save
  (its dwords there hold the highscore entry's defaults, not zeros). The same counters make the
  two resets independent: without them a reset of the achievements would re-earn them from the
  stats in the next frame. Every place that adds to a stat adds to its a_* too, so the pairs stay
  equal after a reset of both (`a_ch` sits after `st_challenge_new`, as `ch` does).
- **`st_two`** (flags jbe = mode 2 or 3) is only used for the popup's y now. `st_finish`: a duel
  (mode 2) stops before the place (no opp_races / places / wins / win achievements); mode 3
  counts like a championship. `st_challenge` runs the streak twice through `st_streak` (edi = the
  three dwords). A faster run of a challenge whose old medal's count is 0 (stats reset since its
  best) counts it as new on the stats instead of going below zero.
- **Resets**: `ST_RESET_STATS` / `ST_RESET_ACH` (an assert says every field is in one of them or
  is a marker / avg_track); `st_reset_ach` also clears ST_POP_Q and ST_POP_CUR. Question page
  26h with CONF_KIND 4 / 5: "Ja, zurücksetzen" at 290, "Abbrechen" 330, a line of what goes at
  y 184 (texts 717..723); back to the button that asked on yes, no and Esc.
- **Layout**: stats page buttons 0 Erfolge 475, 1 Statistik zurücksetzen 515, 2 Zurück 555 (the
  label pairs are items 3..8 now). Page of achievements: 7 rows (ACH_ROWS 7), count 366,
  explanation 406 (three lines end about 470), item 7 "Erfolge zurücksetzen" 495, item 8 Zurück
  540. Up on item 7 -> the last entry; down on Zurück -> the top. Checked on screenshots de / en
  (`doc_shots.py`, also `--only-ach escape`; it now also shoots conf-stats.png / conf-ach.png).
- Popup in 2P: `st_pop_y2` = 215 (player 1's half, bottom left).
- `.mod200` grew to 52 KB (0xD000).
- Tests: `stats_test.py` parts 7 (resets, 1.12 save, the pairs equal after both resets) and 8
  (duel, championship of two: player 1 counts, the pairs stay equal; trophy page in mode 3), `nav_test.py` (the list's wrap passes the reset button).

## Power-up hits (traced and built 2026-11-30; user: "yes, for 2 achievements ... also add 1
achievement for each item"; names from the user: the Moorhuhn wiki's German names)

- **Numbers** (car+270h held, car+274h active; jump table 0x42D534 of ActivatePowerUp
  0x42D320): 0 Lenkrakete, 1 Glibberkugel, 2 Blaulicht, 3 Schutzschild, 4 Wurfloch, 5 Fakebox,
  6 X-Feld, 7 Turbodose. car+31Dh = fire backwards (ball, hole "rear"); car+24Ch picks the
  rocket path.
- **Creation**: ActivatePowerUp posts "create homing missile" etc. with the car; fn 0x4022C0
  creates the element through 0x40E7D0 (thiscall, 3 args, ret 0Ch; esi = the car): calls
  0x402301 rocket, 0x40235E ball, 0x4024A2 fake, 0x4025E8 X-field, 0x402880 hole. Elements keep
  no owner, except the rocket (init 0x4578A0 with the car). The patch retargets the five calls
  (`pu_create`) and keeps PU_TAB: the player's power-ups and every rocket of the others. With all 12 entries taken, the new one takes the place of
  the oldest (1.14, 2026-12-30; before, it was left out and its hit never counted). An item that a hit takes (Wurfloch, X-Feld) is not "used":
  `pu_hit_me` sets RT_HELD to -1 (before, *Power-up-Profi* counted it).
- **Hits**: each element sends "<kind> powerup" with 0x463BA0 (synchronous; answer 1 = held
  off) to car+2Ch: ball 0x4574BE (esi ball, edi car, hit when the distance x 0.25 <= 1.3, i.e.
  5.2 m), fake 0x456379 (edi fake, esi car+2Ch, 1 m), X-field 0x45C42B (ebx field, esi car+2Ch,
  2 m), hole 0x455959 (esi hole, edi car, 1.6), rocket 0x457F95 (esi rocket, its target
  [rocket+6Ch]). The car's message fn 0x4305F0 (ecx = car+2Ch) refuses with car+274h 2 or 3
  (blue light, shield) or car+29Ch 20 (respawn); else car+29Ch = 24 (the hit animation),
  car+270h = car+274h = -1. `pu_hit` replaces the five sends (14 or 17 bytes, rel calls only).
- **Rocket**: life rocket+84h (15 s), lock: rocket+6Ch = the car (0 before; set at 0x457E7C
  when the car is within the lock distance 20 ahead on the path). Ends: 0x457FE2 (hit, or near
  its point and missed) and 0x45807B (life over), both `call 0x401780` -> `pu_rocket_end`.
- **Glibberkugel**: velocity 80 forward; the update (fn 0x457160) multiplies one component of
  two vectors by 0.95 per frame for 5 s ("move time", 0x4571FB..0x45723A), then it lies until
  20 s. That was first read as "flies ~27 m at 60 FPS, ~8 m at 200 FPS" -- **wrong**: measured
  (`ball_flight.py`, 2026-11-30) the ball keeps about 78 m/s at 60 and at 200 FPS alike, flies
  until it hits a wall (track 0: about 120 m, then it bounced back) and stops after about 6 s.
  A brake hook "per time" was built and dropped again: nothing to fix. Up to then *Scharfschütze*
  counted the distance between the hit kart and the player
  (100 m, about Ägypten's start straight; first 200 m, the user found it too much), not the flight. Measured on the grid: the ball hits the kart 3 m behind at once.
- **Item boxes**: update 0x4586D0 (ecx box, +10h position, +68h 1 = there, +6Ch respawn timer =
  GS+24h, 3 s, see [[mhk2-items]]); `pu_box` at its entry marks the player's Fakebox within 4 m.
  No list of boxes in memory.
- **Achievement rules** (my choices, the user named the ideas): Jeder kriegt was = every other
  kart index hit in one race; Erzfeind = one kart hit in laps 0, 1 and 2 (player's car+264h);
  Entkommen (first version; since 2026-11-30 a near miss, see the section below) = a rocket locked onto the player ends without reaching it and without a player
  reset (animation 20) since it was fired; Scharfschütze = the ball flew 100 m (from the PU_TAB entry's firing point to ball+10h at the hit; user 2026-11-30: "the ball must have been flying", 100 m chosen after the measurement; before: 100 m between the hit kart and the player); Rückspiegel = X-field hit
  within 1.0 s; Täuschung = Fakebox near a box; Volltreffer = forward Wurfloch hit within 2.5 s
  (measured: 1.35 s from a standstill on the grid).
- **Tests** (`stats_test.py` part 6): a ball on the grid hits; a Fakebox moved onto box
  positions from `work\lNN\objects.txt` gets the flag; kart 1 fires a rocket (its controller's
  fire byte ctl+22h works for computer karts too), the test sets the lock and the life:
  Entkommen; with only the lock set the rocket reaches the player: a hit. A natural lock did not
  happen with the player standing on the grid (the rocket flies along the path past it).
- **The three failures of 1.14** (Blaulicht touch, *Platz da!*, Glibberkugel on the grid; found
  2026-12-19): the patch was right, the test read the arrays of 8 (RAM_T, RT_LAPMASK) that nothing
  writes since the karts of issue #16. It reads `km_ram_t`, `km_hitmask`, `km_lapmask` now
  (`classtest.km_field(name, exe)`). Which kart the grid ball hits varies (kart 1 or 2, 3 to 10 m):
  the nearest in its way, and the start animations are random; 1.13 and 1.14 hit kart 1 alike in
  three traced races each. The test's parts run on their own since then, each from the restored
  save (before, the Tempo of 200 % of step 3 stayed in the save for the steps after it).
- User additions (2026-11-30): highest average speed with its track; achievements for items, a
  race without wall hits, without using / being hit by items; win with Formel 1 or every preset.

## Faster items above 150 cc (built 2026-12-05, 1.13, issue #42; test `item_speed.py`)

User: "I'd not change the item speeds until 150 cc as it's the base game, but with larger speed,
the items ... should get also faster"; factor by top speed and the hole scaled like the others
(answers to the plan); then "the scaling of the rocket is ok, but the other 2 items need a lower
cap, maybe scale only half, so additional speed factor of 2 gives only 1.5, and 3 gives 2";
after the first commit: "for rockets, also the 1.5, and 2 times cap (like the other 2 items) is
enough" (e067983); then "rocket speed is fine for Max. Energie, but too slow for 300 cc" and "still
full until factor 2, but also cap at factor 2" (fedad4f, own factor ITEM_KR); then "use the same
factors for hole and ball too". So the end result: one factor ITEM_K, at most 2, for all three.
History: ba5e1fe full ITEM_K up to 3 for the rocket and half for ball / hole; e067983 half for all;
fedad4f rocket full up to 2.

- **Where the speeds come from:**
  - The rocket's speed comes from `karts.txt` (`[PowerUpInfo] "power up"`, the GameSettings
    singleton `[0x5E8588]`, accessor 0x40B7B0):
    - speed GS+28h = 70 (stored at rocket+78h, 0x457970), locked speed GS+3Ch = 90 (0x457E8D);
    - arm delay GS+2Ch = 2 s (rocket+80h, 0x457982), life 15 s, lock window 20 m, aim point
      10 m ahead (shared float 0x596D3C: do not touch).
  - The rocket moves per second, `pos += normalize(point - pos) * dt * [esi+78h]` (0x457CDE..).
  - The hole's forward throw is (60, 10, 0) from immediates in fn 0x4022C0 (60 pushed at
    0x402975; 0x402970 is a jump target). Its rear drop is (0, -10, 0). Flight: gravity GS+5Ch = 40
    until it lands, about 0.5 s.
  - The ball: (±80, 1, 0), immediates at 0x40244E / 0x402455 (the jne target). The world vector is
    passed at 0x40247B `call [ebp+40h]` (eax).
  - The fake box and the X field do not move.
- **Patch:**
  - `item_factor` runs in the race start hook `world_gravity`. ITEM_K = tune_top(class values) /
    tune_top(150 cc), player 1's character, at most ITEM_K_MAX = 3.
    - Classes 3 / 4 use `item_vals` (presets 150 / 200 / 250 cc as dwords). Class 5 uses
      gp+TUNE_VALUES.
    - ITEM_K is 0 when it is not above 1.
  - Hooks (`jump`):
    - `item_rocket` 0x457CF4: the speed × ITEM_K. The field +78h stays 70 / 90.
    - `item_arm` 0x457982: the arm delay / ITEM_K, so the rocket arms after the same 140 m.
    - `item_hole` 0x402975 and `item_ball` 0x402476: × ITEM_K.
  - Each hook does nothing while ITEM_K is 0, so up to 150 cc the result is bit-identical to stock.
- **Wurfloch since 1.14** (user 2026-12-12: "the hole should rather have my current speed + some
  constant (resp. minus if thrown backwards)", the constant "about 60 ... the current value for
  150 cc"): `item_hole` and ITEM_K for the hole are gone. `hole_vel` (0x402996, `mov ecx,ebp;
  push eax; call [ebx+40h]`; eax = the vector already rotated into the world by the car's vfunc
  +24h, esi = the car, ebp = the hole) adds car+2B4h. First version (7784a58): 60 forward and a
  rear throw (-60, 10, 0) (`hole_rear` at 0x402952). User after trying it in 250 cc: "throwing to
  the front throws it too far, should maybe be 40 instead of 60 ... throwing backward should be as
  it's in original, throwing right behind myself"; then, after 40: "still too fast. use the
  unit/s value that is the Loch's speed - 150 cc max. speed of the original game". So now: the
  push at 0x402975 carries 60 - 50.5 = 9.5, the rear branch is the game's again, and `hole_vel`
  adds the velocity only when the vector's y is not negative (forward (x, 10, 0), drop (0, -10,
  0); a length test cannot tell 9.5 / 10 from the drop's 10). Measured (`hole_box_test.py
  hole`): with 40, forward hole - kart = 40.0 along the kart's way; with 9.5 standing 9.5;
  backwards the hole moves at 0.0..1.4 u/s, y -7..-10.7, as in the game. **Own hole**: the hole
  stops where it lands (about 0.5 s), so with +9.5 it lies about 5 units ahead and the kart
  drives into it unless it steers (`hole_selfhit.py`: 1 of 3 throws, animation 15, speed 33 ->
  0). The game itself does the same at 150 cc top speed (60 against 50.5). `hole_box_test.py`
  often reports "no hole found" while driving (its PU_TAB lookup), `hole_selfhit.py` sees them.
- **Wurfloch forward ×2** (user 2026-12-13: "Loch etwas schneller/weiter fliegen, also nur bei
  nach vorne, mach mal doppelt so schnell/weit wie jetzt, muss noch feinjustiert werden"): the
  push is `(HOLE_GAME - HOLE_TOP_150) * HOLE_FWD_K` (`consts/extras.py`), HOLE_FWD_K = 2.0, so
  19 units/s. Only x changes: the up push 10 and the gravity keep the flight time, so twice the
  push gives twice the distance ahead of the kart. The drop behind is untouched (its push site
  is a different branch). Measured with `hole_throw.py <build> 2,4 5` (60 FPS, track 2, time trial
  alone, player 1 driven by the computer; "ahead" = the hole against the kart where the hole
  last moved):

  | | push | flight (flat) | lands ahead of the kart | from the throw point (kart 40..55 u/s) | thrower hit |
  | --- | --- | --- | --- | --- | --- |
  | before, 150 cc | 9.5 | 0.57 s | 5.7 standing, 6.0..6.5 driving | 28..31 | 2 of 5 driving throws |
  | before, 250 cc | 9.5 | 0.57 s | 5.7 standing, 7.4..8.4 driving | 37..52 | 0 of 4 |
  | after, 150 cc | 19 | 0.55..0.57 s | 11.1 standing, 11.6..12.0 driving | 34..37 | 0 of 4 |
  | after, 250 cc | 19 | 0.55..0.60 s | 11.1 standing, 12.3 driving | 40 | 0 of 4 |

  A throw from a slope flies longer (1.0..1.1 s, both builds: 68..79 units from the throw
  point, 13..18 ahead). About 0.6 units ahead per unit/s of push: HOLE_FWD_K 1.5 gives ~9,
  2.5 ~15, 3 ~18. `hole_selfhit.py` on the new build: 1 of 3 throws still hit the
  thrower (at 34..38 u/s, after 0.9 s: the kart reaches the still hole 12 units ahead when it
  does not steer). That is the same rate as with 9.5. `hole_box_test.py hole`: forward hole - kart = 19.0
  along the kart's way (standing and at 43.8 u/s), backwards 0.0..0.1 u/s and y -10.7 as in the
  game. The computer karts throw through the same code (fn 0x4022C0, esi = their car) and get
  the same push. `box_aim` does not touch the hole.
- **Factors** (character 0, from `top_speed()`):

  | Class or preset | Top speed / 150 cc | ITEM_K |
  | --- | --- | --- |
  | 200 cc | 1.14 | 1.14 |
  | 250 cc | 1.22 | 1.22 |
  | *300 cc* | 1.25 | 1.25 |
  | *Rakete* | 1.81 | 1.81 |
  | *Formel 1* | 1.77 | 1.77 |
  | *Mondrakete* | 1.86 | 1.86 |
  | *Maximale Energie* | 2.78 | 2 (cap) |
  | *Schnecke*, *Federgewicht* | 1 or less | 0 |

  The factors differ by up to 0.15 between characters (the 300 cc preset: 1.25 to 1.35).
- **Measured** (`item_speed.py`, 60 FPS, track 2, time trial alone; the speed along the path):

  | | Ball | Hole throw | Rocket | Locked rocket |
  | --- | --- | --- | --- | --- |
  | 150 cc | 79.9 | 60.0 | 70.0 | |
  | 250 cc | 97.6 | 73.3 | 85.5 | hit after 1.7 s |
  | *300 cc* | 100 | 75.3 | 87.9 | hit after 1.6 s |
  | *Rakete* | 144 | 108 | 126 | hit after 1.2 s |
  | *Maximale Energie* | 160 | 120 | 140 | hit after 1.5 s |

  The rocket is measured before its arm delay ends. Alone on the track, it then locks onto the
  player's own kart, flies back and ends at it. The stock game does the same after 2 s
  (`rocket_trace.py`, frame by frame). A first version of the test measured until 1.0 s, so in
  *Maximale Energie* (arm delay then 0.7 s, with the full ITEM_K) it read 140 m/s instead of 194.
- **Test pitfalls:**
  - The first tuning race on the sandbox save writes the default values over the test's,
    because the save has no marker yet. `item_speed.py` takes that race with the 250 cc values.
  - With computer karts on the grid, the ball hits a kart at once. The test then reads a freed
    object.
  - Measure the speed along the path, not the distance from the shot.

## The line after a race (user 2026-12-01: "after a race, is there some place to show an interesting part of the stats like Unfälle, max/avg speed, powerups", then "yes" to one line on the result overlay)

- **Counters**: `st_frame` keeps this race in RT_N_CRASH, RT_TOP (units/s), RT_N_USED, and
  `pu_hit` RT_N_GIVEN / RT_N_HIT (`rt_inc` next to each `st_inc`); the new-race reset clears
  them with the other RT_*. Average = RT_DIST / RT_TIME (racing state only) x 3.6.
- **Hook** `rs_line` at 0x4233B5 (`push ebx / lea ecx,[esp+764h]`, the common end of the result
  overlay 0Eh before its title; the stock laps, the 2P / duel loop and `ch_result_ch` all reach
  it). Modes 2 / 3 (duel, two players) skip it. Text 117 (time trial: Spitze, Schnitt, Unfälle)
  or 118 (+ `<br>` Power-ups: n eingesetzt, n Treffer, n-mal getroffen), names in TXT_GROUP
  orange, scale 0.6, buffer 200h. y: 375 below *Gesamt* (310); challenge 380 after gold (best
  at 320), else 430 (best at 370 below a two-line medal text). The first y (360 / 370 /
  420) left only about 20 units to the line above on the screenshots; 10 more on all.
- **Tests**: `stats_test.py` steps 2 and 3 (`race_line`: text equals the RT_* counters; power-ups
  only with mode != 0), `challenge_flow.py` (line in the challenge, no power-ups). The rocket and
  Glibberkugel checks of `stats_test.py` part 6 fail now and then (real flights; 2 of 6 runs on
  2026-12-01, with and without this change).

## Challenges in the stats: best run only (user, 2026-11-30: "the herausforderungen stats should only count the best run of each seed, not all")

`st_challenge` runs from `ch_promote` before CH_BEST changes, so CH_BEST is the challenge's best
before this run (0: none). No best: "ch" + 1 and the run's medal + 1. A faster run: its old
medal - 1, the new one + 1 (`st_medal`: st0 = time -> ecx 0..3). A slower run: nothing. Limit:
CH_BEST of a random challenge lives until the next draw (`chl_find` finds it again only for a
saved one), so a random seed drawn again by *Seed eingeben* without saving counts again. Counts
of pre9 and older (every run) stay. Test: `challenge_flow.py` (the repeated run adds nothing).
The result pages of a challenge: `CH_R_*` ([challenges](mhk2-challenges.md), "Result lines").

## The <marker> tag (found 2026-11-30; user: "the arrows >><< for the saved challenges are too large")

The menu's draw loop (fn 0x412620) gives the selected item's text to fn 0x411300, which adds the
markers into the text itself: without a `<marker>` tag in the text, "&gt; " + text + " &lt;" for
a button (type 1; the font shows » «) and other characters for an arrow item (type 3, ◀ ▶); with
the tag, the first `<marker>` becomes "&gt;" and the next one "&lt;". Unselected items show the
tag as nothing. So a scaled button gets markers of its own size: `<scale 0.6><marker> %s
<marker></scale>` (saved challenges' rows, the main menu's update button). The achievement rows
went full size before this was known; with the tag they could be scaled again.

- **It holds for arrow items (type 3, ◀ ▶) as for buttons (type 1).** The cells of the *Items* grid
  (936 *Anteil*, 937 *Spezial*, 944 *Platz*) had `<scale 0.7>` without the tags until 54e503e
  (2026-12-19; user: "the arrows in the anteil column do not fit the size of the text. this error
  happened already the 3rd or 4th time, so how to avoid it in future?"). The rule and the tests had
  named only buttons.
- **Text of a value cell:** `Anteil: <scale 0.7><marker> %d  (%d %%) <marker></scale>`. The name and
  its colon stay in front of the scale (`tune_cut_value`). The tags add 18 characters to the
  row's buffer of 40h.
- **Unit test for all texts** (`test_scaled_markers` in `tests/test_texts_and_menu.py`): a text with a
  `<scale>` has both tags inside it, or stands in NOT_SELECTABLE (headings, explanations, race, pause).
  A new scaled text in neither fails the test. An id in the list that is no scaled text
  without tags fails it too. TXT_RES_PAGE is the one special case.
- **In the game** (`menu_markers.py`): it reads every item of 51 page states and names each button or arrow
  item with a `<scale>` without the tags. With the texts before the fix: 32 faults, the 16 cells in two states;
  since the fix: none. The game's own text cursor on the name page (`<scale 0.5 1.0>I`) is a button without
  tags, and the tool leaves it out.

## The click of a button (built 2026-12-01; user: "the new added buttons of this whole patch don't have the same sound effect of clicking the original buttons, can you add it for all buttons?")

- **The game's sounds** (names at 0x595614 "MENU_click", 0x595620 "MENU_toggle", 0x59562C
  "MENU_preselect"): every handler of the game plays them itself, `push 1 ; push name ; call
  0x401390 (SoundManager::Instance) ; mov ecx,eax ; call 0x488CA0 (Find) ; call [vtbl+28h]`.
  "menu select" on a button: MENU_click (35 places); on an arrow item and left / right: MENU_toggle;
  Navigate's move: MENU_preselect. "menu back" (Esc) plays nothing. The patch's handlers played no
  click, so its buttons were silent.
- **One place for all buttons** instead of each handler: `snd_hook` (jump at 0x488CB8 in Find,
  `push ebp ; mov ebp,[esp+50h]` displaced, eax / edx free) counts every find of MENU_click or
  MENU_toggle in CLK_N. `nav_pre` (before every page input) notes "menu select" on a button
  (type 1), outside CLK_NOT_PAGES, in CLK_PEND with CLK_N in CLK_BASE; `nav_wrap` (after the
  input) plays MENU_click if CLK_N did not move (CLK_OWN + 1). So the game's buttons keep their
  one click, the patch's get one, an arrow item keeps its toggle.
- **CLK_NOT_PAGES** = pause pages 0Ah / 0Bh, name page 13h, championship trophy page 1Bh: Menu::Update
  (0x414A09, table 0x415100 / 0x415110 for pages 9..1Bh) handles their input after nav_wrap, so
  their own click would come too late to be seen.
- **Limits**: nav_wrap runs only if the settings input (0x41F7B0) and 0x421970 left the page as it
  was; otherwise the game's own handler took the key and clicked. With the mouse, a click in the
  same frame as the move onto a button sees the old selection (no added click).
- **The look reads "menu select" straight** (INPUT_GET / INPUT_READ), not through `tune_pressed`:
  a test build serves tune_pressed from one-shot keys, and the look would take the key from the
  page. `prep_class5.select_peek` sends this one read (found by its bytes `8B C8 E8 .. D9 EE DA E9
  DF E0 F6 C4 40 75`, unique) to a stub at 0x593CA0 that reads MENU_INJ+4 without clearing it.
- Test: `click_test.py` (tuning page *Kart*, Esc on *Kart*, challenge page *Zufall*, settings
  *Wählen*, the switch *Alles freigeschaltet*); `nav_test.py` still passes.

## Left / right on buttons, wrapping lists (built 2026-11-30; user: "when selecting buttons, right does the same as bottom. and left the same as up ... the scroll list should restart at the 1st element ... going up after opening the page: it should jump to last")

- **Order in Menu::Update (fn 0x414930)**: 0x4149B2 call 0x41F7B0 (settings page input, every
  frame), 0x4149CC call 0x421970, 0x4149EA call 0x41D400 (UpdateMainPages, retargeted to the
  patch since 1.6). `nav_first` (in place of 0x4149B2) runs `nav_pre`: with a button (type 1)
  selected and the page not 0Ah / 0Bh (pause) / 13h (name), "menu left" / "menu right" ->
  NAV_PEND -1 / +1, with NAV_PAGE / NAV_ITEM / NAV_MENU. `nav_wrap` (in place of 0x4149EA) calls
  `page_update`, then moves the selection (`nav_move`, like Navigate: skips types 0 and 2, wraps,
  sound "MENU_preselect" 0x59562C) if page and item are unchanged.
- **Why after**: every game handler of left / right (0x41DC53 page 6, 0x41E084 page 7, 0x41E66B
  championship, 0x41EE5B / 0x41F17E browsers, 0x41FD4D settings, 0x414D64 pause) acts only on
  type 3 items (checked with a page scan); moving before them would hand the key to the item the
  move selected. The pause handler 0x414D64 runs after 0x4149EA, hence no pause pages. 0x45DB70
  only binds keys.
- **Test builds**: `prep_opt.py`'s command hook also sits at 0x4149B2; since 1.12 it chains to
  whatever the call targets (nav_first). The injected left / right (MENU_INJ) are one-shot, so
  `nav_pre`'s `tune_pressed` takes them first in a test build. Navigate's own up / down call sites
  (0x411835, 0x4118E8) belong to the test builds (NAV_INJ), so the patch does not touch them.
- **Lists**: `ach_update` / `chl_update` take NAV_PEND after their Menu::Navigate (`list_side`:
  the move and the down / up bit for their scrolling) and clear it, so nav_wrap does not move
  again. Down with the previous item "Zurück" -> top 0, sel 0 (rebuild / reload; on the saved
  challenges since 1.14: down on the tab row, which "Zurück" leads to); up on the
  first row at top 0 -> the last entry (achievements: top N-8, sel N-1; saved: top
  max(0, count-6), sel count-1).
- Tests: `nav_test.py` (challenge page, settings, tuning page, achievements), `challenge_saved.py`
  part 5a.
- **Lists as if all entries were visible** (user, same day: "just think of as they would not
  scroll and all items would be visible ... one up key first lands on Zurück. a 2nd up key then
  on the 35th entry"): up on the first entry is the game's own wrap to the last item; up with
  the previous item the first button below the rows (achievements: Zurück, 8; saved: Spielen,
  6) -> the last entry; down on Zurück -> the top. (The first version jumped from the first
  entry straight to the last.)
- **Held keys** (user: "when holding the arrow buttons, they should move on. what is a good
  speed"; chosen 0.4 s, then 0.1 s): the keyboard object (singleton, fn 0x401A20 / 0x5E8534; the
  keyboard device's Read 0x45DB70 takes it at 0x45DC0B) has a map of held keys at +10h
  (fn 0x45FEF0(vk)), filled from the window's key messages (only GetKeyState for
  the shift keys, 0x595534), and one of this frame's presses at +1Ch (cleared in 0x45FF30). The
  device's Read for "menu up" etc. looks at the presses only (vk 26h, 28h, 25h, 27h), so holding
  did nothing. `rep_update` (from `nav_first`, every menu frame, [esp+4] = the frame time) reads
  the held map while GetActiveWindow() is not 0 (so a focus lost with a key down cannot repeat
  forever), ORs REP_INJ, keeps REP_T per key, and sets REP_FIRE bits (REP_COUNT counts them).
  **Trap (1.12-pre17 crashed at the first menu frame, the user saw it):** pre17 called
  0x45FEF0 on the keyboard *device* (found by its vtable) instead of this object; only the real
  game ran that path, because test builds are never the active window. Since then REP_INJ bit 31
  makes a test build read the real keyboard too (`nav_test.py`).
  `read_hook` (jump at 0x45C890, its five pushes displaced) returns fld1 for an arrow action
  with its bit set; `nav_wrap` clears REP_FIRE behind the page input. Test builds read the
  arrow keys through their stubs, not Read, so `nav_test.py` checks the timing through
  REP_INJ / REP_COUNT (1.05 s held: 7 repeats; 0.3 s: none) and the rest of the regression the
  hook's pass-through; the fld1 answer itself has no test of its own.

## Spacing (rule in CLAUDE.md, user 2026-11-30: "thats maybe worth a rule for the spacing")

Measured on screenshots (688 x 528 of 800 x 600, so 1 px = about 1.16 x 1.14 units):
- An item's y (item+28h) is the top of its text. A full-size text is about 28 units high; the
  next line of a `<br>` text starts about 50 units lower. `<scale 0.6>` rows fit 26 apart (stats).
- The game's own pages: buttons 40..45 apart (*Bestzeiten*: 320 / 365 stock); a line (type 2
  item) about 20 units above the text below it and 20 below the text above it.
- Cases the user caught: the *Bestzeiten* line at 420 crossed *Statistik* (410), then 445 was
  "still too close" -> *Statistik* 400; the challenge result's two-line medal text ran into
  *Bestzeit* and, on the result list, towards *Rennen wiederholen* (465) -> lines up by 50,
  *Bestzeit* 60 below the medal line when that has two lines.

## Two columns on the settings and tuning pages (built 2026-11-30; user: "can we use the same layout for the tuning details page too? maybe also for the settings", then "yes")

- **The arrows ◀ ▶ (and » «) sit around the item's text centred at its x**, so a value item keeps
  centred text and moves with its x (float at item+24h, from the middle); only the names, plain
  labels, use `<halign right>`. The selected item turns orange by itself; its name label is
  recoloured by code (texts with `TXT_GROUP`'s orange).
- **Tuning pages 1Fh, 20h, 21h:** rows are arrow items with the value only (`tune_cut_value`
  cuts "Name: value" behind the first ": ", in `sub_build` and `tune_settext`), x +115; behind
  the explanation one label per row (item `TUNE_LIMIT_ITEM[page] + 2 + row index`), x −425,
  text 699 `<halign right>%s` / 700 orange; `tune_names` (called from `tune_info`, which runs
  when the selection changes) fills them from `tune_text` cut at ':'. Test tools that read row
  texts now see the value only; the names are the labels.
- **Settings page 1:** the texts are value-only again (212 / 214 `%d %%` as in the stock game,
  218..220, 177..186; 215 "Wählen"; restart note "(Neustart)", "(nach Neustart)" was too wide);
  values x +155 (`OPTIONS_X_VALUES`), labels items 12..19 at x −410 (texts 701..708, orange
  709..716). `opt_update` (page 1 in `page_update`) calls `opt_names` when the selection differs
  from gp+INFO_SHOWN (the tuning pages' scratch dword; `options_items` sets it to −1).
- Widths: "Verbesserte Fahrer" and English "60 FPS driving physics" are the longest names (the
  English one starts about 6 px from the left edge at x −410); "An (Neustart)" the widest value.
- `.mod200` grew to 48 KB (0xC000) for this.

## Entkommen, Abgeprallt, Power-up-Meister (user, 2026-11-30: "with Entkommen, I meant that the rocket should explode right next to me. also without shield (or maybe split into 2 achievement...). maybe add an achievement with 1000 power-up uses too")

- **Rocket end** (fn around 0x457E97): a locked rocket counts rocket+80h down (2 s at the lock);
  when it is <= 0 and the rocket is within 4 m of its point rocket+54h (the point follows the
  target), it ends: within 8 m of the target (distance x 0.25 <= 2) it sends "homing missile
  powerup" (PSR_hit), else PSR_fail (a miss). Both reach `call 0x401780` at 0x457FE2
  (`pu_rocket_near`); 0x45807B is the life (rocket+84h) running out (`pu_rocket_end`).
  *Entkommen* = near miss: locked onto player 1, not reached (MSL_HITOBJ), no reset flag,
  rocket+10h within PU_ESCAPE_M = 15 m of the player, player's car+274h not 2 / 3.
- **Refused hits (a 1.12 bug found here)**: the kart's handler (0x4305F0, esi = car+2Ch) refuses
  each of the five power-up messages while car+274h is 2 (Blaulicht) or 3 (Schutzschild) or
  car+29Ch is 20 (respawn), but its answer was 0 then too, so `pu_hit` counted a hit. Now
  `pu_hit` reads the kart after the message: 274h 2 / 3 or 29Ch 20 = held off. A real hit sets
  29Ch = 24 and 274h = -1. *Abgeprallt* = a rocket's message to player 1 held off with
  274h = 3.
- Two achievements appended (bits 33 shield, 34 used1000; 35 in all), so earned bits stay.
- **List order** (user: "put abgeprallt above entkommen and power up meister below profi"):
  `ACH_ORDER` / byte table `ach_order` maps a list position to the achievement; ACH_TOP / ACH_SEL
  are positions, `ach_build` maps them (names, explanation, bit, `ach_prog`). Tests use `ACH_POS`.
- **Alle Vorlagen** (user: "should just need those differing the default classes and have a
  counter like 3 von 14"): ST field `presets_n` (after hits_given) = bits of `preset_bits` in
  PRESETS_OWN_MASK (presets 5..18, the names without " cc"), counted at the start of `st_check`
  (every frame, so old saves show their count at once); threshold ("presets_n", 14) in
  ACHIEVEMENTS, so the page shows "Stand: n von 14".
- **Page of achievements**: the explanation and the state are one label now ("%s<br>Erreicht!" /
  "%s<br>Stand: ..." in texts 693, 695..698; ACH_Y_STATE is gone): a long explanation wraps by
  itself (the renderer wraps a label) and the state follows it.
- **What a test cannot fake** (stats_test.py, part 6): rocket+10h and ball+10h are copies of the
  physics body's position (writes do nothing); +1Ch neither. A test-made explosion point with
  the countdown at 0 made the rocket stand, then turn back into the player. Writing 3 into the
  player's car+274h without a real shield crashed the game (all builds). A real dodge at full
  throttle hit twice and missed by 339 m once. So *Entkommen*'s near miss has no automatic test;
  the test checks the time-out (no Entkommen), a hit (no Abgeprallt), a real Schutzschild fired
  by the player (`fire(cars[0], PU_SHIELD)`) and a rocket: Abgeprallt and no hit. Rockets and
  the sniper ball are real flights: those steps retry up to three times.

## The new list of achievements (built 2026-12-02, 1.13; 35 in all)

- **User's choices** (2026-12-02, after a talk about Minecraft's advancements: "a mixture of just
  collecting/reaching certain stages or doing certain things, but also some more specific and
  harder ones ... about the same count"; then "only change exactly those things, nothing else for
  now"): gone *300 km/h*, *400 km/h*, *Fehlerfrei*, *Unberührbar*, *Marathon*; new *250 km/h*
  (in 250 cc), *Aufholjagd* (user: "being last on the start of the last lap"), *Platz da!* (user:
  "ramming an opponent that it drives outside the track or crashes" with the Blaulicht),
  *Stehaufmännchen* (user: "winning a race in spite of 15 crashes in at least 150 ccm"; 25 since 2026-12-04, user: "raise Stehaufmännchen to 25 crashes", because
  the computer winners on Ägypten / Insel are slow enough for 15); harder
  *500 km/h* ("without turbo can"), *Phantomjäger* ("beat your own phantom 10 times"),
  *Perfektes Rennen* ("from 150 cc"), *Ohne Hilfe* ("without even collecting one item, and still
  winning"). Names *Platz da!* and *Stehaufmännchen* and all texts were my choice.
- **My decisions** (open for the user): "ab 150 cc" = the classes 150 / 200 / 250 cc
  (`WIN_CLASSES`), not the tuning class; *500 km/h* counts the top speed of a race only until a
  Turbodose was on in it (car+274h = 7 sets RT_CAN; a_top then stops; a challenge puts a can in
  the hand on its first frame, and only firing it stops the count); *Phantomjäger* counts a record in a list and
  on a track where this save set a record before (`REC_BITS` since 2026-12-06: bit = slot of the
  record table, hs_row(class) + track - 1, so each preset's list has its own; block `REC` =
  GameParameters + 89Ch, entry 50 cc track 10, marker `REC1`; set by `st_record`, cleared by
  *Erfolge zurücksetzen*. Before, `rec_bits` had one bit per class x 8 + track - 1, so the first
  record of *Maximale Energie* on Moorhuhn X counted after an older record of another preset
  there (user 2026-12-06). `st_init` carries the old bits of classes 0..4 over and drops the
  tuning class's): the 24 original phantoms of the game and imported ones are not "own", and an
  own phantom can carry a developer id (files from outside the game), so the machine id could not tell.
- **Bits and conversion**: ACHIEVEMENTS is the bit order of a save again, free to change, with
  `ACH_V12` (the 35 bits of 1.12) and `ach_remap` (one byte per new bit: its old bit or FFh).
  `st_init` converts when a_mark is not `ACH3`: from no marker it copies ST_A_COPY first (a 1.12
  save), from `ACH2` (1.13 builds before the new list) not; then a_top, a_beats, rec_bits zero and
  the bits remapped. Dropped too: the earned bits of the four harder ones (`ACH_HARDER`).
  `a_records` became `a_beats`; ("top", "a_top") left ST_A_COPY (they differ by the can now).
- **Where they are checked**: `st_frame` (RT_CAN before the a_top compare; 250 km/h with class
  gp+10h = 4 after it), `st_race` (new, every racing frame: RT_PICKED while car+270h >= 0;
  RT_LASTLAP when car+264h turns 2 with place = karts - 1 and at least 3 karts; Platz da!),
  `st_finish` (win: Ohne Hilfe, Aufholjagd; in WIN_CLASSES Perfektes Rennen and RT_N_CRASH >= 15),
  `st_record` (rec_bits, a_beats).
- **Platz da!**: per kart `km_ram_t` (up to 1.13 RAM_T; race clock when player 1 had the Blaulicht on, car+274h = 2,
  and the centres were within RAM_M 3.5 m) and `km_ram_anim` (its animation of the last frame); a kart
  whose animation turns into 16..20 from something else within RAM_S 4 s of its stamp earns it.
- **Turbofinish** (named Fotofinish until the user renamed it, 2026-12-04, because the rule asks for the Turbodose, not a close finish; user, 2026-12-03: "space for one more. maybe one where you overtook the win in
  the last second using a power can or so"; name, 3 s and the rule my choice): `st_race` keeps the
  race clock of the last frame with player 1 not first (RT_BEHIND_T, at least 3 karts) and of the
  last frame with car+274h = 7 (RT_CAN_T); a win with both within PHOTO_S 3 s of RT_LAST earns it.
- **Order** (user, 2026-12-03, "yes regroup"): ACH_ORDER in groups, championships, speed and
  distance, time trial, challenges, race wins, the tuning class, power-ups (counters first).
- **Alle Vorlagen names the missing presets** (user, 2026-12-03: "do I see which ones are still
  needed? maybe we should improve that"): `ach_build_presets` (when the selected one is not
  earned) loops over PRESETS_OWN (5..18, contiguous), writes each name not in preset_bits with
  `tune_preset_name` into a buffer at frame +ACH_NAMES (the frame grew to 0x350) and counts
  them itself (presets_n is only counted in races). Text 724 TXT_ACH_PRESETS replaces explanation
  and "Stand": "Gewinne noch mit jeder dieser %d Vorlagen ein Rennen: %s." at scale 0.55, three
  lines with all 14 (explanation plus a list at 0.6 took four and touched *Erfolge
  zurücksetzen*). `.mod200` grew to 56 KB (0xE000) for it.
- Runtime memory: RT_LAPS 0x885430, RAM_T 0x885440 (8 floats) and RAM_ANIM 0x885460 (8 bytes; both
  unused since 1.14, see [[mhk2-more-opponents]]),
  RT_BEHIND_T 0x885468, RT_CAN_T 0x88546C.

## Geschenkesammler and Power-up-Meister (built 2026-12-03, 1.13; 36 achievements)

- **User** (2026-12-03): "add a new achievement after the no items one: Geschenkesammler >>
  collect every possible item box in a race (of course it's enough to collect one of each group
  per lap)"; then "the achievement about 1000 power-ups should be rewritten to Treffer, then 500
  is enough". Texts and the rule details are my choice: no win needed, every race with computer
  karts (not time trial, not duel), all three laps (1.14: every lap of the race, 1 to 5).
- **Item boxes**: the box update 0x4586D0 loops over all cars; a car within reach takes the box
  whatever it holds (the message 0x463BA0 at 0x458893, then +6Ch = respawn time, +68h = 0 at
  0x45889D..0x4588A6). PowerUpElement vtable 0x59B41C (update = vfunc +30h). The box's x / z are
  +10h / +18h (writable: the test moves boxes).
- **Groups**: no list of boxes in memory, so the patcher has a table `BOX_GROUPS` (x, z, radius
  per group and track) from `tools/box_groups.py` (single link at 12 units over objects.txt,
  radius = farthest box + 1). Rows of four, one of three (level04), and single boxes, most off
  the racing line (level01 one 29 units off, level03 21 off; level04 has three singles in a
  row along the road). Row diameters up to 25 units (level07), the closest two groups 16.5
  (level04's singles), so no single radius around a first box would split them right; hence the
  table. V1.1's objects.txt has the same boxes (5 levels checked).
- **The track of a race is gp+50h** (level index 0..7, set by the race start 0x40881B; [0x5E84A4]
  = level number 1..8). gp+20h is the menu position: in a championship race (modes 1, 3) the
  track comes from gp+28h[gp+48h] through the list gp+FB78h. The first test raced level05 with
  gp+20h = 3. **Other patch code that reads gp+20h** (checked 2026-12-03): st_finish's
  `avg_track` ran in championship races too and named the menu's track; fixed to gp+50h (step 10
  checks it: level 4, menu 3). The rest is challenge code (the patch sets gp+20h for the draw,
  and the race start turns it into gp+50h), the challenge part of the pause page, and the
  geometric driver (GEO_DRIVER takes gp+28h[gp+48h] in modes 1 and 3 itself). The menu position
  equals the level index while the track list holds the eight stock tracks.
- **Code**: `box_init` (from st_frame_new: BOX_FULL = (1 << groups) - 1, BOX_LAP = car+264h),
  `box_lap` (from st_race, box_take, st_finish: on a higher car+264h the old mask must be
  BOX_FULL, else BOX_OK = 80000000h for good), `box_take` (hook BOX_TAKE 0x45889D, 10 bytes;
  edi = box, ebp = the kart's index in the car list; player 1 = RT_CAR), check in st_finish
  after the duel exit (BOX_OK + 1 if the last mask is full and car+264h did not move on yet,
  >= RACE_LAPS - `km_lap0`, the laps of the race, BOX_FULL != 0).
- **Power-up-Meister**: `hits500`, threshold `a_hits` >= HITS_N 500; `a_hits` is a new dword
  behind rec_bits2 (stats block 44 dwords of 45), counted with hits_given in pu_hit. Marker
  `ACH4`: every older save copies hits_given into a_hits; an `ACH3` save (1.13 builds before
  this) keeps its bits through `ach_remap3` (ACH_V13 = the list before), all but used1000; older
  saves go through `ach_remap` as before (used1000 was in ACH_V12 but has no new key: dropped).
- **Test** `stats_test.py ... boxes` (step 10, two test games): finds the boxes by scanning the
  game's private memory for the vtable at the positions of objects.txt, makes .mod200's page
  writable (VirtualProtectEx) and points one group's entry of box_tab at the grid, moves a box
  onto the kart until taken, puts both back; laps by writing car+264h. 11 checks, 0 failed
  (2026-12-03). Steps 7 (ACH3 conversion) and 6 (500 hits) changed with it.

## Debug display (user 2026-12-02: "a debug display that can only be activated by the python script ... the goal is that I see exactly when e.g. a crash is counted")

- **Switch**: `patch_200cc.py --debug-hud on|off <settings.dat>` writes `DBGH` at gp+DBG_MARK
  (0x2DA8, file 0x2DA4, after UPD_MARK). No menu item. The game reads settings.dat at its start
  and writes it at its end: switch it while the game is closed.
- **Drawing**: `st_hud` calls `dbg_hud` after `st_frame` (eax = x of "Runde", ecx = y scale,
  edx = car). `dbg_hud` walks the table `dbg_table` (16 bytes per field: text offset from
  tune_T, base kind, type, decimals, offset, float factor; EOL / END entries), formats each number
  with wsprintf (floats as sign + whole + decimals, wsprintf has no %f) and draws each line with
  `HUD_DRAW_TEXT` in `<scale 0.42>`, y 118 + 18 per line (x HUD y scale). Each field is drawn on
  its own at the x of "Runde" + its column x (x HUD y scale; 20 bytes per field, +10h the x):
  the user asked that a number with more digits never moves other text (2026-12-02). The
  columns come from `dbg_lines()`: label length + the widest number, DBG_CHAR_W 7 units per
  character. Units are in the labels, no text follows a number. Two parts (user 2026-12-02):
  heading *Kart now* (state), a blank line, heading *Counted: this race, total*; headings are
  type DBG_TEXT in the popup's gold. The font draws `>` as `»`. Bases: car, runtime
  address (ebp-relative), GameParameters, vehicle (car+44h), its frame ([vehicle+30h]: +20h up,
  +30h forward), race object (CarManager). The lines are `dbg_lines()` in the patcher: the race
  recorder's columns for player 1, then this race's counters with their DBG_* clocks, then totals.
- **Stamps**: `st_frame` (both crash kinds, a power-up fired) and `pu_hit` (hit taken / given)
  copy RT_LAST (the race clock of the last HUD frame) into DBG_*; the new-race clear zeroes them.
  The clear list grew past a short jump: `st_frame_have` is a near jump now.
- **Race recorder** (same day): columns `phase,lap,active` for every kart and, for kart 0,
  `ncrash,crash_t,crash_anim,nused,used_t,nhit,hit_t,ngiven,given_t,rflags,rtop`.
- **Found with it (2026-12-02, fixed the same day)**: a race that starts with the kart's animation
  20 counts a crash at race clock 0. The new-race clear sets RT_ANIM to 0; the car is already
  in phase 2 with animation 20 while the clock still stands at 0, so `st_frame` sees 0 -> 20.
  The harness's races (START_RACE from the main menu) always start so (`race_start_probe.py`);
  of the user's recorded races, a restart on the same track did (20261128_004731, anim 20 at
  0.05 s), the normal starts show animation 11 first. Fix: the new-race clear takes RT_ANIM from
  the car (`debug_hud_test.py` checks: no crash at the start).
- **Test**: `debug_hud_test.py <build> <out>` (10 checks; pictures off.png, on.png, reset.png).

## Robustness run of 2026-12-04 (1.13-pre23..25, `runs/e2e`, `e2e_race.py`)

- Six hours of end-to-end races with player 1 (and 2) driven by the computer, every mode (time trial,
  championship, duel, championship of two, random and daily challenge), EN and DE texts, switch
  combinations (`MHK2_SWITCHES`), caps 60 / 200 FPS, presets Rakete, Formel 1, Wahnsinn, Mondfahrt.
  No patch fault found; the failures were the computer driver (stuck at Insel path 0.44 in challenges
  that start past it, at Bergwerk's wooden posts at path 0.845, circling) and harness bugs (fixed).
- **`a_top` takes crash spikes.** On a crash with a fall (anim 12/13, vy down 70..120 km/h) the speed
  over the ground jumps by up to 30 km/h in one frame (Winter, Rakete, no power-up: 358 -> 384).
  A championship of two with Rakete (physics60, cap 60) ended with `a_top` 504 km/h and *500 km/h*
  earned without a Turbodose; Rakete's model top speed is 90 m/s (324 km/h), the highest without
  a power-up working in speed_spike runs 321 km/h on Insel. **Fixed the same day** (user: "Yes, fix
  it"): the spike comes one frame before the crash animation, so the animation cannot filter it.
  `st_frame` feeds every top speed (stats `top`, `a_top`, RT_TOP of the result line, 250 km/h)
  with RT_VTOP = min(v, RT_VTOP + TOP_RISE * step), TOP_RISE 15 units/s per s; distance keeps
  the raw v. Check (`runs/topfix_*.log`, Rakete, physics60): Winter raw 305.7, RT_TOP 304.3;
  Insel two players raw 409 (crash with the can), RT_TOP 313; `stats_test.py` 89/89.
  - **The held speed** (2026-12-30, user: "spitze nicht über 400 km/h?"): RT_VTOP = min(v, max(RT_VTOP + 15 x step, held)), held = the lowest speed of the
    current window of `TOP_HOLD` 0.1 s and the one before (`RT_LOW0`, `RT_LOW1`, `RT_LOW_T` at 0x885444..0x88544F; `model.counted_speed`).
    The user's races, real / old / new: 461 / 358 / 457, 363 / 268 / 354, 376 / 310 / 374, 364 / 320 / 364, 471 / 415 / 471. Mean of 719 recordings: 52 -> 5 km/h below the
    real one. A higher TOP_RISE alone (60) lets short pushes add to the top speed. Jolts in the user's recordings: median 0.07 s, 90 % under 0.17 s; one that lasts longer than
    0.1 s can count. Check: `speed_spike.py`, every frame equals the model (about 18,900 frames, 60 and 200 FPS); 250 cc on track 3: raw 360 in a crash, counted 218.
- One game exit while a duel loaded (100 cc, Bergwerk, V1.1 data, 200 FPS, after a 200 cc
  championship in the same process; R3a). No WER report, log overwritten; not seen again in 11
  later duel / 2P loads of the same setup. `e2e_race.py` now keeps the log (`<nn>_crash_log.txt`).
- `Failed to read clump` for level05 `skydome.dff` / `Baeume.dff` (the menu background) comes from
  the stock game: the original exe logs the same two errors.

## Tuning class hidden, highscore music (built 2026-12-04, 1.13)

- **User** (2026-12-04): "as tuning is a hidden feature until unlocked, these entries should
  also be hidden in Bestzeiten. if possible, also hide the achivements for tuning ones by
  showing a "?" and the explanation on selection (and the 500 km/h one which is not possible
  without + say so on unlocking tuning). also there's a bug in time trials from the original
  game that the highscore music is played after 1st race and not switched back to the normal
  music when retrying".
- **Achievements** (`ACH_TUNING`): mtune, kmh500, f1, presets, and since 1.14 the four of *Gegner*
  (rival200, the bit of the old tempo200, see "Achievements of Gegner" below; *Gegner* opens with
  the tuning class). *Großmeister* stays visible (its text names no class). `ach_hidden`
  ("below" = hidden: in the mask, not earned, `unlock_level` < 5, so *Alles freigeschaltet*
  shows them); name text 727 "?", explanation 728 (a hint how to unlock, two lines; I read
  "the explanation on selection" as a hint, not the real explanation, which would name the
  class). Text 589 now "Du hast die Tuning-Klasse<br>und 5 versteckte Erfolge freigeschaltet!".
- **Trophy page** (fixed 2026-12-13, 1.14-pre37): `model.trophy_layout(n, msg_lines)` /
  `trophy_step(n)`. Measured (688 x 528 picture, y px / 0.88 = units): the title (scale 2)
  has glyphs from 119, the place line at 300 glyphs 310..331, a 0.75 label y+8..y+26, a full
  line y+10..y+31, a `<br>` line 50 lower, *Weiter* (item 0, type 1) y+11..y+30. The cup is a
  3D model that flies in for about 2 s; at rest its foot reaches about y 395 (a picture at
  1.2 s can show it lower, mid-flight). The stock message at 400 already sits on the foot,
  so below the cup there is no free band: the labels stay at `TROPHY_Y_POP` 400, 30 apart,
  and *Weiter* goes to max(500, last label + 35) (n = 4: 525); from 5 labels the step shrinks
  so *Weiter* stays at or above 540 (table `trophy_rows`, rows 1..`TROPHY_N` 8: float step,
  float y). With labels and the game's message (the page's last game item, a label at y 400)
  the message moves above the title: last line at `TROPHY_Y_MSG_LAST` 64, so y 64 for one
  line, y 14 when the text has a `<br>` (`trophy_end` scans the std::string at item+8 for
  "<br>"). Every message of the game has two lines (580..589, stock 584 too); a one-line
  message was tested with text 584 replaced in the test folder. No labels: the page as the
  game builds it. Before 1.14-pre37 the labels sat at 355 above the message and three of
  them crossed its first line (seen in the real championship of Hundert gegen 49,
  `sandbox/h49/win/00_m1_c4_t0-1-2-3_r4_r04_p1B.png`). Pictures:
  `sandbox/trophy_fix/` (before_*, after_*). Tool: `trophy_look.py`.
- **Music**: [0x5E857C] is the music object; fn 0x420780 stops it (0x487260) and starts
  MHK2Highscore.ogg (load 0x487E30, play [vt+0Ch]); the race setup loads `<LP>\Music\music.ogg`
  (0x408D8E). The restart (result page return value 3, set at 0x421A0D) reuses the level and
  loads no music. `hs_music_on` (retargets 0x421A3A) notes the object in HS_MUSIC; `hs_retry`
  (jump at 0x421A0D) stops it while it is still [0x5E857C] and loads the track music. The test
  sees a new object after the restart (volume 0: not heard).
- **Crash at a race start (the game's own bug, fixed in 1.14, `music_free`, MUSIC_FREE_SITE 0x488FDD):** the timer thread of the music (0x4890E0,
  every 100 ms) could fill the buffer that fn 0x488FD0 had just freed (crash at 0x489218). Now the timer is stopped first, then the refill lock is waited for.
  Test: `music_change_test.py`: the build before crashed at the first start, 2 of 2; with it 24 starts passed.
- Test: `hs_presets_test.py <build> <out> [look]` (46 checks + 3 in `look`; `HS_LANG=en`).

## No input from the loading (built 2026-12-06; user: "when opening the game, it already automatically clicks enter once, so the Rennmodus is already opened", 2 of 3 starts, also when started with Enter in Explorer)

- **Cause** (`load_input_probe.py`): the game loads (window at ~0.4 s, loading bar until ~1.8 s)
  before its frame loop starts; the keyboard object (0x5E8534) only exists from the first frame.
  The window procedure 0x472670 keeps the held keys in a map (WM_KEYDOWN 0x4601F0, WM_KEYUP
  0x460210, keyboard +10h); the frame loop's keyboard update 0x45FF30 (call at 0x472F2B) makes the
  presses (+1Ch) = held now and not in the last frame's map (+4), then copies the map to +4. The
  mouse: WM_*BUTTON* -> 0x460440 sets the buttons (+4); the update 0x4603D0 (call at 0x472F38) moves
  them to +30h and the old +30h to +2Ch; a press is +30h and not +2Ch (0x4603B0). A key or button
  that is down when the loop starts is therefore a press in the first frames, and the main menu
  (which fades in with *Rennmodus* selected) took it as "menu select". Likely source: Enter that
  started the game, its key-up lost while the game's developer dialogs (see
  [[mhk2-windowed-test-recipe]]) hold the focus at the start. Also in the original game.
- **Fix:** `kb_sync` / `mouse_sync` replace those two calls. During the first INPUT_SYNC_FRAMES (10)
  frames, after the game's update, `kb_sync` clears the presses set again (the same code as
  0x45FF37..0x45FF5B: 0x45F4E0 frees the nodes, the head points to itself, size 0) and
  `mouse_sync` sets +2Ch = +30h; `mouse_sync` counts INPUT_SYNC. A key held from the loading sits
  in the last frame's map, so it never becomes a press; it counts again after a key-up.
- **Test:** `load_input_test.py <build dir> ... [--mouse]`: has the game call its own WM_KEYDOWN
  handler for Enter (or set the left button) through the command slot as soon as the keyboard
  exists, then checks the main menu (page 0) after 3 s and that a later press opens *Rennmodus*
  (page 4). 1.13 without the fix: page 4 at once, with both.

## The race recorder with the game (built 2026-12-13, 1.14; user: "the recorder is started by the German exe when it opens"; test `rec_with_game_test.py`)

- First try (1.14-pre20, commit 6b2ec48): `deploy_build.py` put a launcher into the Windows
  startup folder that opened the window with `--autostart`. It only ran after the next logon,
  so the user's first game was not recorded; replaced the next commit.
- Now the exe starts it. `rec_start` (payload/update_check.py) runs once per game run, from
  `upd_start` while UPD_STATE is still 0 (the first main menu, update switch on or off, test
  builds too). It opens `recordings\autostart.txt` with CreateFileA (no access, OPEN_EXISTING;
  GetFileAttributesA is not imported) and, if it is there, calls ShellExecuteA("open",
  "race_recorder.pyw", "--with-game", "recordings", SW_SHOWMINNOACTIVE). Relative to the game's
  current folder, the one it loads `data\` from. The file gate matters: without Python, opening
  a `.pyw` would show Windows' "open with" dialog.
- `race_recorder.pyw --with-game`: no Tk window at all (a minimized Tk window could still
  activate itself or the next window and drop a fullscreen game). One-recorder mutex: ends at
  once when another recorder runs. `Recorder(game_dir=own_game_dir())`: attaches only to an
  MHK2-XXL.exe in the folder above `recordings\` (`find_pid(name, folder)`,
  QueryFullProcessImageNameW), so sandbox test games and the other language's folder are not
  recorded. repeat=False: ends after the game; ends after 60 s without the game. Log:
  `recordings\with-game.log` (overwritten each run).
- The window's box *Mit dem Spiel starten* writes or deletes `autostart.txt` (disabled when the
  folder above has no MHK2-XXL.exe). `local.json` `"recorder_autostart": "de"` makes
  `deploy_build.py` write the file in that deploy folder (never deletes it: the box owns it) and
  remove the old startup launcher.
- Test (2026-12-13): `rec_with_game_test.py game3`: the test build copied to `MHK2-XXL.exe`
  starts the recorder at the menu, it attaches, saves and ends when the game is killed; without
  the file nothing starts. The game never took the focus.

## The race recorder pauses while tabbed out (built 2026-12-20, 1.14; user: "keep the pause menu in the video, only pause the video when tabbed out", later "with tabbing out I meant pressing the Windows key"; tests `rec_pause_test.py`, `rec_tab_test.py`)

- **What the game does.** WM_KILLFOCUS (0x4728F2) clears the byte 0x5C4F94, WM_SETFOCUS (0x4728A9)
  sets it. At 0 the frame loop 0x472D40 returns at once: no picture, no race clock, no physics. The
  same event opens the pause page (0x403650, only in the race state +118h <= 2, 2 = racing, not after the
  finish). Measured in modes 0, 1, 2, 3: the race clock stands still within one frame, the page is
  open on return. So a race never goes on while tabbed out. The messages go to the window in
  0x87B0C8, a child of the frame window. Minimizing the frame window alone (no WM_KILLFOCUS, only
  possible in a test) does not stop the game.
- **The Windows key (fixed the same day):** the user's real recordings (2026-12-20 16-03-54, 16-51-50,
  fullscreen) filmed 52.9 s and 20.8 s of a still game with no pause: the Start menu takes the
  activation, not the focus. The frame loop 0x472D40 runs only if `!IsIconic(0x87B0C8's window)`,
  `IsWindowVisible(it)`, 0x5C4F94 != 0 and 0x87B0DE != 0. 0x87B0DE is set by WM_ACTIVATE (0x472939:
  WA_INACTIVE 0, else 1, both then fire the same events as the focus messages); the loop sets it to 1
  at each call when `[[0x5E84F4]+0Ch]` is 0 (windowed), so only fullscreen stops on it. Fullscreen
  untested by a test (it would take the focus); `rec_tab_test.py` patches 0x472D4D `75 07` -> `EB 07`
  so a windowed test game checks it too, and posts WM_ACTIVATE inactive (the return: the byte set to 1
  and WM_SETFOCUS posted, not WA_ACTIVE, whose DefWindowProc calls SetFocus).
- **The stuck capture (fixed 2026-12-21):** the user's video 2026-12-20 22-38-53 froze at 82.7 s (the
  second pause, Windows key in fullscreen) on a strip of a picture at the top, black below (about
  160x26, the size of a minimized window, scaled in), until 309.1 s, the next pause: 226 s, through a
  whole race the game drew. The 9.1 ffmpeg's gfxcapture has no `dup_frames` (newer ones repeat the last
  picture by default): Windows' capture sent nothing, and when a picture came at last, `-fps_mode cfr`
  filled the gap with the one before. The video 22-10-15 (Windows key at 8:33) has no frozen stretch
  over 2 s, so it is not every time. Not reproduced windowed (`rec_restore_test.py`: minimized, shrunk to
  160x26, in seven orders with the focus messages: the picture moves again 0 to 1 frames after each
  resume; before the fix a minimized frame window with the game drawing gave 2.6 s frozen and one order
  11 frames). The cause inside Windows' capture is not known. The fix: `VideoCapture.watch_stall` ends
  the file when ffmpeg's out_time has not grown for `STALL` = 3 s while the game is in front (not before
  the first picture, not in a pause nor the second after it), killed after 2 s and repaired; `run()`
  starts a new file with a new capture. `no_repeats()` adds `:dup_frames=0` when the ffmpeg has the
  option. Tested by suspending the test game 4 s (`rec_restore_test.py` case S): stall seen after 3 s,
  new file, no frozen stretch in it. A race running then keeps its `video` and `video_t` of the old file.
  `tabbed_out` also pauses when the frame window (GetAncestor GA_ROOT) is minimized: the game draws on
  then (only possible in a test) and the capture gets nothing.
- **Detection:** `tabbed_out` asks what the frame loop asks (window minimized or hidden, either byte
  0), every 50 ms (`FrontWatch`); 0.3 s of it start a pause. Windowed, 0x87B0DE is 0 at most until
  the next frame, below the 0.3 s, so no check of the screen mode is needed. `Pauses` holds the stretches, `Pauses.clock(wall)` = wall clock without them; video, sound
  and race data all use it, so they cannot drift apart.
- **Picture:** one ffmpeg goes on, its key command `c` sets the expression of `setpts` (0 while
  paused: `-fps_mode cfr` drops those frames; then PTS minus the pauses). Trap: a tabbed-out game
  gives the capture no frame at all, and a filter graph that has gfxcapture in it then waits and
  takes no command (the frozen picture came into the file and the same length after the return was
  lost). So gfxcapture is an input of its own (`-f lavfi`). For the same reason ffmpeg ignores `q`
  while tabbed out, the normal case when *Stopp* is clicked: killed after 2 s, repaired by
  stream copy, small clusters (`-cluster_time_limit 200`), 0.2 to 0.5 s before the pause are lost.
- **Sync errors found with it:** the start of the video was taken from `out_time`, 25 (AMF) to 140 ms
  (NVENC) late; now `setpts` prints RTCTIME - T of the first 60 frames into the .log (7 ms late).
  `empty_moov` lost the AAC start padding (sound 21 ms late), now `delay_moov`.
- **Race data:** `video_t` as before, plus `"shifts"` [[race time, s], ...] in the race's .json
  (`ClockShifts`: from samples of race clock against recording clock, so the pause page, a tab-out
  and a hitch over 40 ms all count); `media_time(meta, t)` does the sum.
- **Measured** (`rec_tab_test.py`, 150 cc championship race, NVENC): race clock in the picture against
  the mapped one at 15 places, after the pause page, two losses of the focus and a minimized window:
  at most 20 ms; with the Windows key step (focus 1, 0x87B0DE 0, race clock still, paused 4.72 s of 5)
  18 places, still at most 20 ms. `rec_pause_test.py`: picture within 1 ms (median per stretch), tones within 20 ms
  between the stretches, lengths of picture and sound equal to 0.1 s.
- **Not tested for real:** Alt+Tab and the Windows key in fullscreen (a test may not take the focus;
  the messages were posted). The user's video 2026-12-20 13-09-11 has a second frozen stretch, 1304.2-1308.9 s, 2 s after
  the return, still in the finish picture before the results: it looks like a second loss of the
  focus. Not proven.

## The cheer of an achievement (built 2026-12-13, 1.14, #41 point 5; user: the win cheer of the player's own character when an achievement is earned)

- **The game's `C??_win` sounds are silent.** The names (one per character, in the table of
  sound names at 0x5C3380, which the race setup 0x408D68 preloads) are AudioEvents of each
  track's `settings\misc\misc.txt` (`[SoundEngine]` / `[AudioEvents]`, encrypted,
  `mhk2crypt.py`). In all 8 tracks `CLH_win`, `CMF_win`, `CML_win`, `CPK_win`, `CSM_win`,
  `CTL_win` have `"sample name" ""`, and `CMH_win` names `CMH_WIN`, which is none of the 55..60
  samples (`"sample N"`) and has no wav in `mhk2-00.dat` or `mhk2-01.dat` (`sfx\kart` holds only
  `cal_*` and `c??_shout.wav`). No code of the exe plays a `_win` name. So the cheer is the
  character's **shout**, its only voice sample. Decision of the session (no time to ask; user
  rule "take the recommended option"): shout instead of a silent win.
- **The game's shout**: fn 0x42D6C0 at 0x42E390: when the driver's animation (car+29Ch) turns 22
  or 23 (shoutleft / shoutright, chosen in a loop over the other karts at 0x42DDDC) and byte
  0x5C3E30 (kart sounds on, set at the race setup) is set: `push 1 ; push name[car+330h] ; call
  0x401390 ; call 0x488CA0 (Find)`, then vfunc +4Ch(car+10h) (the 3D place) and vfunc +28h
  (play). Its local name table is in character order 0 moorhuhn CMH, 1 lesshuhn CLH,
  2 moorfrosch CMF, 3 pumpkin CPK, 4 snowman CSM, 5 turtle **CML**, 6 hank **CTL** (car+330h
  comes from GameParameters +58h + 4 x kart, 0x409838; the race setup's name table 0x40945E has
  this order). The same names in the global table: `CMH_shout` at 0x5C3434, + 14h per
  character (5 names each: horn, idle, shout, win, loose). The shout events: 3D, not looping,
  maxDistance 50, soundGroup 1 (effects).
- **AudioEvent / sound object**: event +10h sample name (std::string), +2Ch is 3d, +2Dh looping,
  +30h.. volume, pitch, priority, distances, +48h group. Find (0x488CA0) gives a sound object
  (class 0x4897C0, vtable 0x59FF0C, 4Ch bytes): +14h playing (set by +28h, cleared at the end),
  +30h the event, +38h the voice, +3Ch the 3D place (vfunc +4Ch copies a vector there).
  "AudioEvent %s not found" goes to the log for an unknown name.
- **Where it plays**: `st_pop` (race HUD of player 1) calls `st_cheer_race` when it takes a new
  popup from the queue: one shout per popup shown, so several achievements at once give one
  now and one per later popup (4 s apart). `st_cheer_race` takes player 1's kart (the first of
  the car list, as `st_hud`): character car+330h, place car+10h; with car+29Ch = 22 / 23 it
  plays nothing (CHEER_SKIP + 1), because the kart's own shout (the same sample) is playing.
- **No cheer in a menu (the trophy page)**: the first build also shouted on the trophy page
  (character of GameParameters +58h). The test showed "AudioEvent CSM_shout not found" in
  log.txt: the menu (fn 0x415E70, built anew after a race) loads its own sound set
  (`<PP>\level%02d\settings\misc\` with the menu's level [menu+64h], plus a preload list at
  0x4175D0), which has no character sounds. The trophy page (1Bh) is a menu page, so it got no
  sound and only a log line (`e2e_race.py` checks log.txt for errors). Removed: the trophy page
  lists the popups silently. Achievements earned in a menu wait in the queue for the next race's
  HUD, as their popup does; the shout comes with the popup there.
- **Collision with the finish**: the game's finish plays `RACE_finish` (or `RACE_failure`) and
  the animation 25 `winner.anm` (state 3), not a shout. An achievement of the finish shows its
  popup in the next HUD frame, so `RACE_finish` and the shout play together: different sounds,
  accepted (task: "if both play at the finish, that is acceptable").
- **Two players**: player 1 earns every achievement (1.13 rule), so it is player 1's character.
- **Not verified by ear**: test games run with volume 0. `cheer_test.py` reads the state
  instead (CHEER_N, the object's event sample `C??_SHOUT`, +14h = 1, +3Ch = the kart's place).
- Test: `cheer_test.py <build> <out>` (7 characters, two at once, the skip, the quiet trophy
  page without a log line).

## The achievements of *Gegner* (built 2026-12-13, 1.14, #41 point 6; user: new achievements for the Gegner settings, at the end of the list)

- **The four** (keys, page group "Gegner" at the end of ACH_ORDER; hidden "?" with the tuning
  class locked, ACH_TUNING, because the page *Gegner* opens with it; 589 now says 8):
  - *Hundert gegen 49* (`hundred49`, new bit 36): a 250 cc championship (ACH_CLASS 4) of one
    player (kart_h 1) and 50 karts (km_n) that ends with HUNDRED_POINTS 100 for kart 0 (km_pts[0];
    4 races x 25, which only 50 karts give). The rest of *Gegner* stock: `ch_opp_stock`, the second entry of
    `ch_custom` (payload/highscores.py) behind the karts compare. *Startplatz*, *Verbessert* free,
    and a Zufall that drew 50 counts (km_n). Checked in `ach_hundred` from `trophy_build` right
    after `st_inc champs` (once per championship won: RT_TROPHY, kart 0 first in gp+1FCh).
  - *Kopf an Kopf* (`rival200`, the bit of the old `tempo200`): a race won (st_finish, place 0)
    with km_n - kart_h = 1. With *Pro Fahrer* on (opp_perchar) km_char[humans]'s
    CHAR_TEMPO_VALUES = TEMPO_MAX and CHAR_SMART_VALUES != 0; else STD_MARK, OPP_VALUE = TEMPO_MAX
    and NEW_VALUE >= 1 (opp_smart: the one computer kart is computer slot 1). Any class, also
    the championship of two (km_n 3).
  - *Profis* (`pros`, bit 37): a race won, class 4, km_n - kart_h = 49 (so one player), Pro Fahrer
    on and CHARS_PRESET_VALUE = CHARS_PROS (4, the list of *Fahrer*). An edit on *Fahrer* makes the choice *Geändert*: no longer
    Profis. Sizes, *An* free.
  - *David gegen Goliath* (`david`, bit 38): a race won, km_szon 1 (sizes count: championship,
    *Pro Fahrer* on, FGSZ), km_n - kart_h >= DAVID_MIN 6 (my choice in the brief), km_size[0] = 50,
    km_size[k] = 200 for k = kart_h .. km_n - 1 (a never-set byte 0 fails, as wanted).
  Routines `ach_gegner` (from st_finish in place of the old `opp_all200`, which is gone; km_omask
  stays for *Jeder kriegt was*) and `ach_hundred`, module `payload/gegner_ach.py`. Mirrors
  `model.ach_hundred / ach_rival / ach_pros / ach_david`, tests `tests/test_gegner_ach.py`.
- **The reset of *Tempo 200 %*** (user: "players who have the old Tempo 200 % lose it"): the bit
  stays (slot 14) for *Kopf an Kopf*; marker ACH_MAGIC is `ACH5` now. `st_init`: an `ACH4` save
  goes straight to `st_init_bits` with `ach_remap4` (ACH_V14 = the list before, tempo200 -> FFh),
  without the a_hits copy, so the counters stay; older saves as before (tempo200 is in neither
  new key list, so ach_remap / ach_remap3 drop it too). Runs once: the marker is ACH5 afterwards.
- **Texts** 636..638 names / 676..678 explanations (600 + bit, 640 + bit; 40 slots, 39 used).
  German: *Hundert gegen 49*, *Kopf an Kopf*, *Profis*, *David gegen Goliath*; English *A hundred
  against 49*, *Head to head*, *Pros*, *David and Goliath*. The explanations take two lines at
  scale 0.6 on the page (pictures in `runs/gach/look_de`, `look_en`).
- **Tests** `gegner_ach_test.py <build> <out> [rival pros david hundred reset look]`: races with
  the places written and the finish forced (as stats_test step 3), each case its own game;
  Hundert gegen 49 on the trophy page with km_n / km_pts written (as stats_test step 4). km_pts of kart 0 are what `kres_points` writes
  ([[mhk2-more-opponents]], "Standings of all karts"). A real championship (2026-12-13, `h49_champ.py`, runs in `sandbox/h49/`; 250 cc, tracks 0..3, 50 karts, *Gegner* stock, build 1.14-pre34): three runs with player 1 first in all four races, each with *Hundert gegen 49* on the trophy page next to *Meister 250 cc* and one power-up achievement, 100 points, trophy place 1, the entry "Robo" with 100 points in the custom 250 cc list (entry 34 = champ_index(4, 2, True)); every result page paged (9 pages), points and km_order checked by karts_champ.py. Negative: player 1 held at 5 units/s for 45 s of race 2 placed 45th there, then won 1, 3, 4: not earned, *Meister 250 cc* still earned. The help for player 1 (speed limit car+33Ch of the computer karts at 15) is not needed for every race: without it the computer driver of player 1 won race 2 (Fabrik) against the 49 stock karts. One run had a grid "problem" in race 4: two neighbouring karts (13 and 12 points) swapped, read 0.20 s after the start (the check reads the live places); a timing artefact of the check, not of the grid.

## The word EXPERIMENTS on the logo (built 2026-12-19, 1.14)
- User: "in the main page, or if easy in all moorhuhn kart 2 logos, can we add the addition
  'Experiments'", then "loading screens too, but can it be below the white 2?", then "I only
  thought about the main menu, not all sub-menus too". So: main menu and loading screens, **not**
  the small logo of the sub-menus.
- **EXP on the small logo: tried and dropped (2026-12-20/21).** b8ed893 drew "EXP" under the small
  logo (four copies in a 512 x 1024 texture, the case at 0x41114A); five pages (1Dh, 20h, 27h, 29h,
  2Ah) have column heads at y 116 right where EXP sits and kept the plain logo. User: "EXP then not
  needed anywhere", so it was reverted; see b8ed893 for the code if it comes back.
- Where the logo comes from: `logo.png` (512 x 256, the ink ends at row 222) for every menu page,
  drawn by fn 0x411080 with one of three rectangles by page (byte table 0x411238): pages 0 and 3
  (quit question) 512 x 256 at 144, 10; page 2 (credits) 700 x 350 at opacity 0.5; all others
  256 x 128 at 524, 10; page 1Bh none. The loading screens (`title.bmp` at the start,
  `loading_menu.bmp` after a race, `loading_01..08.bmp`; 800 x 600, 24 bit, drawn as a raster copy
  by fn 0x40BBF0) have the logo painted in, pixel for pixel `logo.png`, at 119, 99 / 127, 97 / 145, 97.
  The first ones show before the fonts are loaded, so text was no option there.
- Built: `logo_read` (`payload/logo.py`) in place of the image reader's call at 0x53741C, the
  table LOGO_PICTURES. RwImage: width +4, height
  +8, depth +0Ch, stride +10h, pixels +14h. Sub-menus and credits show the upper 224 rows of the
  logo (LOGO_CROPS, LOGO_CROP_UV), so their logo is as before.
- First version (2df5e1f): level, 15 px letters, at 354, 227 (17 px came within a few px of *Hauptmenü*).
- **Slanted (2026-12-20**, user: "the experiments should be parallel to the bottom of the "2" and
  start at the current position of the "X""). The 2's lower edge on `logo.png`: y = 264.14 -
  0.1243 x (fit over x 375..447, worst 0.21 px; 7.09 degrees up to the right). The E starts at x 368.95, 3 px
  below the edge; 13.75 px letters (15 would end at about 524, the picture is 512 wide).
  The word's box is 143 x 36 at 366, 204, so it reaches above row 224 and the crop alone no
  longer hid it: `logo_double` makes `logo.png` 512 x 512 (RwImageCreate 0x5384D0, alloc 0x538590,
  destroy 0x538530), only the lower copy gets the word, `logo_uv` points pages 0 and 3 at it.
  A `logo.png` that is not 256 high and 32 bit would show wrong (the picture parts are fixed).
- Checked (`logo_look.py`, `page_tour.py` German and English): all ten loading screens, pages 0
  and 3; the small logo of 11 sub-menu pages against the build before: 8581 solid pixels each,
  differences at most 1 of 255.

## The page Erweitert (built 2026-12-19, 1.14)
- User: "another point would be a randomizer that does it for all 3 things together ... maybe in
  settings as a new button Erweiterte and in there we see all 3 things with the currently selected
  details". The button *Erweitert* replaces *Gegner* and *Items* on the championship page (item 9,
  its lines item 10). Planned on top of it: the walkthrough that opens the settings step by step.
- Page 2Ch, `payload/advanced.py`; items ERW_ITEM_*: the row *Tuning* (0, 1) is two empty labels
  outside the tuning class. Texts from 1000: ids above 999 work in the text files.
- `km_erw` = 1 while the tuning page was opened from there (*Weiter* / *Zurück* come back);
  `class_selected` clears it, so the way over the class menu stays as it was.
- The lines under the button (user, 2026-12-20: "same order as everywhere else (tuning, gegner, items) and each in
  a separate line with orange captions"): `erw_text`, `model.erw_line`. Since 2026-12-23
  *Gegner* and *Items* have a line only when something is changed there, as *Reset* before (user: "falls Gegner/Items: Standard,
  würde ich das ganz weglassen. ist bei tuning ja auch so"); *Tuning* always has its line in the tuning class. `erw_opp`, `erw_items` and
  `resets_text` return eax = 0 without a change. `km_erwn` = the lines (1..4, on the pause page 0..3), `CHAMP_Y_ERW_UP[n]` moves the button up.
  There is always a text (user, 2026-12-23: "so steht dann auf jeden Fall immer ein Text drunter"; "passt, aber lieber noch erwähnen, dass es um die
  Bestenlisten geht"): `erw_text` asks `ch_custom` and adds a grey last line (`TXT_ERW_NONE`, `TXT_ERW_NO_COUNT`, texts 1240, 1241, `erw_line(custom=)`):
  *Keine eigenen Einstellungen*, or below a changed line that does not count (*Startplatz*, improved, a look of the variants) *Zählt in den
  Bestenlisten als Standard* (user, 2026-12-23; up to 1.14-pre212 *nicht als eigene Einstellungen*). A third one (1242, 1.14-pre191 to pre203) went away with the hidden rows ([[mhk2-walkthrough]],
  "Hidden rows"): own settings always have a line now. Never more than four lines: the grey one never comes with *Reset*. For three lines and the goal the picture,
  the tracks and the championship row moved up by 8.
- The rows of the page (user, same day: "a generated description of the changes only (for Geändert possibly still an
  option? ...) but the existing description texts are also fine, then just change the order to "other setting,
  Preset name: Preset description" (also relevant for other locations ... but cut the description if no space)"):
  `payload/changes.py`, `model.erw_row`. Built-in presets of *Fahrer* / *Items*: the lists' texts (`figl_info`,
  `itml_info`) without `<br>` (`TXT_ERW_D_*`, through tune_printf, so `%%`). Tuning: no texts of its own, always the list
  `chg_tune` (the gearing, and what is not 100 %: 250 cc is the default, but "Motorkraft 200 %" says more than
  nothing). *Geändert* and own ones: `chg_chars`, `chg_items`, since step 4 below as groups.
- Widths there (`erw_width`): one line up to 72 characters, W and M count twice, two lines of 82 at most (8.1 pixels a
  character at scale 0.55); the list has room for 148 with the settings, *Maximale Energie* needs just that.
- The same order without a description (no room): the lines under the button (`erw_opp`: "Karts 49, Riesen"), the pause
  page (the same lines without *Tuning* since 2026-12-23: `erw_lines`, `TXT_PAUSE_LINES`; and *Vorlage* last in its first line, its values below).
  Not touched: result and highscore titles ("Tuning: Mondfahrt, eigene Einstellungen": the class's name, not a
  list of settings), the buttons *Fahrer: Riesen* / *Items: Chaos* (no other setting), the challenges (no preset).
- Positions: a window picture of 688 x 528 shows the 800 x 600 units at 0.86 / 0.88. A button's letters go from
  y + 8 to y + 35, a small line's from y + 5 to y + 21; a line of scale 0.6 is 27 high, of 0.5 25.
- The pause page has half a line between *Top speed* and *Gegner* (`PAUSE_GAP`), and its volumes and buttons do not move (2026-12-28, menu rule 25;
  test: `items_pause_look.py`).
- *Zufall* (until 1.14-pre172 *Alles Zufall*, for all tabs at once): the lists' own draws (`tune_random`, `random_preset`); since 2026-12-21 (user: "should also
  draw the Gegner/Item settings that are not in presets (except the ProFigure/Item switch itself)") the rows
  *Computer-Karts*, *Startplatz*, *Tempo*, *Verbesserte Fahrer*, *Größe* (all karts, 2026-12-30), *Neue Box* and *Spezial-Items* too, each a value of
  `ERW_DRAWS` (consts/menu.py: 3..20 computer karts, no *Zufall*; *Tempo* Standard or 80..120 %; *Spezial* up to 50 %),
  a word table `erw_draws` behind the code (data.py: a table right behind `erw_random`'s `ret` made dumpbin lose the
  instruction start, 5 mismatches). The class stays. The question still comes only for the three lists' and the
  tuning values, not for these rows. Test: `erw_page.py draws` (40 draws, counts, pictures). Since the own slots a list does not keep the values of *Geändert*,
  so it asks first when the tab's list is *Geändert* without being saved. *Standardwerte* leaves the
  rows of *Fahrer* and *Items* alone (it only switches them off), so it asks only for tuning values.
- Tests: `erw_page.py` (all ok, German and English), classtest gegner, tunemouse, unlockall, `menu_markers.py`.

## The tables and faster values (built 2026-12-22, 1.14; user 2026-12-21: "next/prev. selection in tables are too many values to select when you only wanna reach a certain one")

- **The plan (user agreed 2026-12-21), each step its own commit:** 1 the decimal point in the German texts, 2 free
  movement in tables and faster values, 3 own presets (steps 1 to 4 are built): Enter on an entry moves to *Bearbeiten* (only the
  tuning page before the characters keeps *Weiter*), an own preset saves itself when its page is left (*Standardwerte*
  brings back the slot until then), *Speichern* becomes *Kopie speichern* ("Als Kopie speichern" is too wide), only *Löschen* asks; built-in ones keep
  *Geändert*. 4 generated descriptions: the largest deviation first (as a ratio), grouped per character / item,
  *Nur ...* first, variants with chance and largest deviation, *(geändert)* only against its base preset. 5 tabs
  *Tuning | Gegner | Items* in place of *Erweitert*, details of the chosen tab only, *Alles Zufall* / *Alles Standard*
  below every tab, *Pro Fahrer* / *Pro Item* gone (a preset switches them on).
- **`payload/grid.py`**, pages GRID_PAGES (*Fahrer*, the items' grid, the variants). `grid_nav` stands in place of
  the call of Menu::Navigate in `page_update_go` and `vars_update`. `grid_target` (model.grid_target) finds the next item
  from the items' own x / y, so no table per page: up / down the next row and there the item nearest to `km_gx`, the
  column kept over rows without it; left / right in the row; round at the edges.
- **Closed or open is the item's type:** the selected closed cell gets type 1 (drawn » «, and `nav_pre` hands left /
  right over as NAV_PEND), an open one type 3 (◀ ▶). When the selection moves, the old cell gets 3 back
  (`grid_adopt`). So a tool that reads the types sees 1 on the selected cell.
- **A key wins over the resting mouse (#45, 224f9e6):** for 3 s after a move (menu+150h) Navigate selects the item under the mouse
  again in every frame. In the game only up / down end that time. Now every key that the menu takes does: `nav_pre` (Q, E, R, Entf,
  Bild auf / ab, Pos1, Ende, "menu back", Enter on a button) and `tune_pressed` note it in KEY_SEEN, and `nav_wrap` calls the game's own
  0x411040 (time to 0, pointer hidden) at the end of the frame, unless `ch_click` says it was a click. A click before the next move
  (MOUSE_LET) shows the mouse again in `nav_pre`, so it hits the item under it. After up / down a click is for the item selected, as in
  the game. A new page needs nothing of its own; the older `mov [esi+0x150],0x358637BD` in single pages do the same within their frame.
  `nav_pre` may hold only one look at a key with a `jne` behind it: `prep_class5.py` finds the one at "menu select" by it.
  Test: `mouse_pages.py <out> rest` and `rest_more`.
- **The mouse** opens the cell it moves onto: any selection that no key made counts as the mouse, also one that a test
  writes to menu+148h. So the older tests, which write the item and press left / right, still change values. While the
  mouse is shown (menu+150h, 3 s after a move) Navigate sets the selection anew in every frame; after left / right
  `grid_nav` sets that time to 1e-6 s, as up / down end it in the game.
- **Rows of two values** (`tune_two`) turn around with Enter and never open; they take one step from any key.
- **More steps at once:** `key_hold` (from `rep_update`) reads Bild auf / ab, Pos1, Ende from the map of held keys, REP_INJ
  bits 4..7 in tests; `km_steps` makes `tune_step` / `vars_change` loop before they draw the page again. Left / right on a value: after
  REP_FAST_AFTER 1 s every REP_FAST 0.04 s (`km_lrrate`).
- Tests: `tests/test_grid.py`, `grid_test.py` (chars, items, vars, keys, mouse).
- For older tools: `classtest.press` with left / right on a given item opens its cell first (selection -1 in between);
  `classtest.leave` is Esc until the page is left (the first Esc closes an open cell); `grid_test.goto` walks to an item
  by arrow keys. A page opens with its first cell closed: left / right there move.

## Own presets save themselves (step 3, built 2026-12-22, 1.14-pre156)

- **`edit_leave`** (from `tune_sub_back` for the pages 1Fh, *Fahrer*, the items' grid): the base is an own slot -> the
  values go into it. The pages of an item's strengths / variants and the name and question pages are no leaving. A game
  closed on the edit page: the values are in settings.dat with the slot as their base, but not in the slot.
- **`<list>_detach`** runs before every *Bearbeiten*: the chosen entry becomes the base. Changed values whose base is an own
  slot (that case, or a save of an older patch) get *Standard* / 250 cc as base, so leaving does not overwrite the slot.
- **The title** always names an own slot by its own name, also when the values equal a built-in preset: `_base` and not
  `_match` decides (for the title, the buttons, `edit_leave`).
- **The cursor** after Enter on an entry: *Bearbeiten*, on the tuning page only with `km_erw` (opened from
  *Erweitert*). In the walkthrough, where *Bearbeiten* is hidden, *Zurück* / *Weiter*.
- Question kinds left: 1 challenge, 2 delete slot, 4 / 5 the resets of statistics / achievements, 7 / 8 *Erweitert*.
- Tests: `pick_test.py`, `own_slots.py` (figl, itml, the mouse), `tour_test.py`.

## The generated descriptions (step 4, built 2026-12-22, 1.14)

- User: "zuerst die werte die am stärksten abweichen zur norm", for *Gegner*, *Items* and the variants. `model.chg_list`,
  `changes_tune / _chars / _items`; the game: `payload/changes.py`, the table `km_chgm` (9 subjects x 13 properties, words
  score and value; the last subject is "Alle").
- **Score:** the ratio in % (`chg_ratio`, at most 1200); *Tempo* 100 + the distance (Standard counts as 100 %), *verbessert*
  150, *Liegezeit* from or to *Nie* 300, *Spezial* 3 x the difference, a variant chance x ratio (so 70 % at 50 % comes
  before 5 % at 1000 %), the gearing always first. *Stärke* against the size when one is *wie Größe*.
- **Who takes part** first: "Nur Hank" (at most half), "Ohne Hank", "Nur Fallen", "Alle Fahrer" only when the base had
  fewer. Values of a character that is off or an item with share 0 are not listed.
- **The base:** the game's values; for *Geändert* the built-in preset it started from, named "Riesen (geändert)"
  (`figl_row_name`, `itml_row_name`, `tune_row_name`), since 2026-12-28 also in the lines on the championship page, on the pause page
  and the result pages. With *Standard* as the base it is only *Geändert*. `text_check.py` checks the buffers with the longest names.
- Items' shares are shown as the part of the draw in %, "gleich oft", "nach Platz" (all 0).
- Tests: `tests/test_erw.py`, `erw_page.py fuzz` (SEED: 60 random settings with variants, game against model; three
  seeds ok).

## The four tabs (step 5, built 2026-12-22, 1.14; *Reset* since 1.14-pre169, called *Strecke* / *Track* since the row *Runden*)

- **`payload/tabs.py`**: PAGE_ERW (*Tuning*), PAGE_OPP, PAGE_ITEMS and PAGE_RESET (2Fh) are four pages; `tabs_build` adds the tab row and
  the two buttons behind each page's own items (`TAB_ITEM0[page]` + TAB_TUNE .. TAB_STD), so the page's own item
  numbers stay. In tests: `classtest.tab_item(g, tab)`, `tab_text`, `open_opp(g, tab)`.
- **While a page is built, menu+140h still has the number of the page before.** The first version asked it in
  `tabs_build` (`tab_of`) and coloured and placed the wrong items. `tab_built` reads `km_tabpage`.
- **The page *Erweitert* with its three buttons and lines is gone.** The text of a tab (`erw_row_*`, up to five lines) is the
  explanation while the cursor is on a tab, a button or the row of a preset that is on (`tab_info`).
- **The row of a preset** (`tab_step`): off, the built-in ones, the own slots, round (47ce6e7; from the last one right to off, which chooses the first one for the next step). Several steps at once (`km_steps`: Bild auf / ab, Pos1, Ende; not on the tab *Tuning*, which does not read them) stop at the ends. Switching on keeps the entry
  chosen (the walkthrough chooses *Gleich schnell* / *Alle gleich* before), only *Standard* of *Fahrer*, the last built-in
  one, becomes the first. *Geändert* (since 2026-12-22,
  user: "pro figur sollte weiterblättern"): a step away keeps the values in memory (`km_keep_tune` / `_figl` / `_itml`: the base + 1, the values, for
  *Items* the variants), and they stand right behind their base preset; `keep_<list>`, `keep_back_<list>`, `step_loop`,
  model `preset_steps`. One set per list, not in the save; choosing in the list, *Zufall* and *Standardwerte* do not keep.
- **`.mod200d` is 0x3000** since then (the kept values took it over 0x2000).
- **The hint** *Enter: Bearbeiten* (`TXT_ERW_ROW_HINT` in place of `TXT_ERW_ROW_LABEL`): only on the row of a preset that is on and whose table is open.
- **Gegner:** the explanation stands right below *Alle Vorlagen* (`OPP_Y_INFO_ON`; off: below the fifth row). All four tabs: 16 units below the last
  row or button (`TUNE_Y_INFO`), room for five lines.
- **Groups of a tab are apart** by `OPP_Y_GAP` (user: "generell bei allen tabs hier schauen, dass eigene gruppen durch spaces getrennt sind"): above *Pro Fahrer*,
  above *Pro Item* (once the walkthrough has it), above the three resets (`sub_y`). *Tuning* is one group.
- **Strecke** (*Reset*) has no preset: `TABS` has None there, its text is TXT_RESET_TAB. The tabs are 160 apart (200 put *Reset* into the logo's "2").
- **Zufall and Standardwerte (until pre174 *Standard*, until pre180 *Originalwerte*) change only the open tab** (user 2026-12-22: "glaub besser, wenn Zufall und auch Standard nur ihren eigenen Tab jeweils
  beeinflussen"): `km_tab`, `ERW_DRAW_ROWS`, `erw_unsaved` asks only for the tab's own values. *Zufall* is there with the tab's presets
  (*Gegner*, *Reset*: `TOUR_CHARS`, *Items*: `TOUR_PERITEM`, *Tuning*: always), no longer with step 6.
- ***Erweitert* starts on *Gegner***, in the tuning class too (user, same day: the tuning preset was chosen just before).
- **No value twice** (user 2026-12-22, first for *Tuning*, then "Ja, kürzen" for *Gegner* and *Items*): a tab's text has only what the preset does, not its
  name, the top speed or the other rows' values. *Pro Fahrer* / *Pro Item* off: what the tab sets (`TXT_OPP_TAB`, `TXT_ITEMS_TAB`, like `TXT_RESET_TAB`);
  an own preset with the game's values: the text of *Standard*. `ERW_WRAP_EARLY` is 7, so "Für den Erfolg" of *David gegen Goliath* starts a line.
- **Enter** on the row opens the table (`tab_enter`, `km_tabedit` = 1: Esc leads to the row). The list is behind *Alle
  Vorlagen*; its *Bearbeiten* clears `km_tabedit`. Choosing in the list switches *Pro Fahrer* / *Pro Item* on.
- **A row's text can be long now:** `tune_text_named` writes a name wider than 178 with TXT_PICK's scale, about 90 bytes. The
  row builder had 64 on the stack: the game died on "Gleich schnell (geändert)". A caller of `tune_text` for rows 0,
  *Pro Fahrer*, *Pro Item* needs 128 bytes.
- Tests: `erw_page.py` (plain, draws, tuning, steps (steps0..2: one tab each, two minutes), desc, desc2, fuzz with SEED, look), `tour_test.py`, classtest gegner.
- **Names on the row of a preset:** full size up to NAME_WIDE (178), so for every built-in name; a wider one (own names, "(geändert)") in scale 0.55
  (`TXT_ROW_NAME_SMALL`). The columns OPP_X_* (-455 / 162) of all four tabs make the room. Until pre168 the limit was 112, from the narrow columns
  of *Items* (user: "z.b. Schneemänner ... kleiner als normal, wieso?").
- **Smaller text in the middle of its row** (user 2026-12-22): the renderer puts a glyph by `<valign top|bottom|center>` into the height of its
  line, which is that of the line's largest glyph, a space too. So `<valign center> <scale 0.55>...</scale> ` with a space of normal size on
  each side; `</valign>` is not needed. Also in the lists (TXT_PICK_SMALL, with spaces of 0.6). Read at 0x48F57F (enum 3 top, 4 bottom, 2 center).
- **Test pitfall:** `classtest.items(g)` joins two-column rows, so its indexes are not the menu's behind them; a loop over item numbers
  needs `items(g, raw=True)` (tunemouse found no tab on *Items* for that reason).

## Where "down" leads from the last row to the buttons (user 2026-12-22: the same button from every column)

- Lists of presets: *Bearbeiten* (`pick_nav`, `list_nav`; before, columns 3 and 4 led to *Weiter* / *Zurück*). "Up" from the first entry: *Zurück*.
- Pages with values (`GRID_BACK`: *Fahrer*, *Items*, variants, *Tuning* > *Bearbeiten*): *Zurück*, down and up, because own presets
  save themselves. `page_target` (model.page_target) wraps `grid_target`. Between the buttons nothing changed: with an own preset, down from
  *Zurück* goes to the lower line, then to the first value.
- *Tuning* > *Bearbeiten* (`grid_nav_kart`) is no table: left and right still change the values, only up and down go by the places of
  the items. So left / right along the buttons reach *Speichern* there now.
- Tabs of *Erweitert*: as before, *Zufall* (without it *Standardwerte*), then *Zurück*. Short tuning page: *Weiter*.
- The button *Standard* of the tabs is called *Standardwerte* / *Defaults* (until pre180 *Originalwerte*; user, 2026-12-23: "besser doch
  "Standardwerte" ... weil es wird ja oft auch Standard bezeichnet"): it sets the game's values. The edit pages' button is *Zurücksetzen* / *Reset*
  (from pre181 to pre193 *Standardwerte* there too, since *Zurücksetzen* right above *Zurück* was easy to mix up; they stand diagonally now). Code names stay `TAB_STD`, `erw_std`.
- Check: `grid_test.py <out> down`.

## Feedback round of 2026-12-22, evening (eleven points on the menus, built after 1.14-pre176)

- **Buttons in their direction** (`grid_target`, `model.grid_target`): among the buttons (y from GRID_Y_BUTTONS on) up / down go by the button's own
  x, not by the column kept; left / right stay in the row, round its ends (user, same day: "links und rechts nicht mehr die zeile ändern"; since
  2026-12-23 a button alone in its row leads to another one, see the next point). The edit page of *Tuning* stepped by item number there and zigzagged between the rows of an own
  preset's five buttons, until `grid_nav_kart` took left / right too (`mouse_pages.py <out> own`: the three edit pages with an own preset). The
  challenge pages use it too (`button_way`). Check: `mouse_pages.py <out> ways [page hex ...]`, every page, every key.
- **Left / right from a button alone in its line** (user 2026-12-23: "wenn in einer zeile nur 1 button existiert und ich gehe nach links/rechts, dann
  sollte es trotzdem nach oben/unten gehen"; "bei 3 oder mehr buttons oben kann es ja trotzdem auf den 1. bei links und letzten bei rechts
  springen"; with lines on both sides "links immer nach oben links und rechts immer nach unten rechts"): `model.lone_target`, in the exe the end of
  `grid_target` (`grid_line`). ← to the first button of the line above, → to the last one of the line below; when that line is missing, of the
  one on the other side. Only the next line on a side counts, only from GRID_Y_BUTTONS down, only with two or more buttons (items of type 1; not the
  user's words: plain vertical menus stay as they are). Pages: the four tabs (*Weiter*), the three edit pages with a built-in preset
  (*Zurücksetzen*), the challenges 22h and 23h (*Zurück*, below two or three buttons). Lines above and below: on no page, only in
  `tests/test_grid.py`. Unchanged: the button that opens the presets on the tabs *Tuning*, *Gegner*, *Items* (between values, y 185..267), and
  *Einstellungen*, *Meisterschaft*, *Statistik*, *Erfolge*, *Klassen*, *Stärken*, *Frage*, *Name* (single buttons below each other).
  Check: `mouse_pages.py <out> ways` (`next_line`), `button_lines.py <out>` prints every page's lines of buttons.
- **Lists of presets:** the own column is on the right (`LIST_X_COLS`), its item numbers are still the first ones. The walkthrough hides it and
  moves the others by `LIST_SHIFT`. A tab's row steps in the order that the page reads (`TUNE_ORDER`, `FIGL_ORDER`, `ITML_ORDER` as byte tables
  `step_order_*`). From *Aus* it is the entry chosen: after a step to *Aus* that is the first one of the page; the
  walkthrough's *Gleich schnell* / *Alle gleich* and what was chosen before *Standardwerte* stay.
- **No *Weiter*** on the tuning page while `km_erw` (`pick_erw`): it did the same as *Zurück*. *Bearbeiten* in the middle.
- **The edit pages' *Standardwerte* is called *Zurücksetzen*** (user 2026-12-23: "ja zu rücksetzen dort dann besser, wenn es auf gespeicherte/Vorlage zurücksetzt"; also on the walkthrough's short page), because it goes back to the preset or the saved slot. Older lines here still say *Standardwerte* for it. The tabs keep *Standardwerte* (`erw_std`): the game's values.
- ***Kopie speichern*** on every edit page. ***Zurück* says *Speichern*** while an own preset differs from its slot (`edit_back`), for a
  built-in one leaving keeps *Geändert* and saves nothing, so *Zurück* stays.
- ***Weiter* on the tabs** in place of *Zurück*: it leads on to *Starte Meisterschaft*, not back.
- ***Zufall* changes only what the player sees** ("Falls Aus, es immer aus lassen"): the switches stay, off: no preset is drawn, on: *Tempo*,
  *Verbesserte Fahrer* and *Spezial-Items* are not (`draw_rows` asks `opp_hidden`). So the button is there from the first step.
- **The order is Tuning, Gegner, Items, Strecke everywhere:** the resets are last under *Erweitert* and on the pause page. Under *Erweitert* they have a line of their
  own when changed (user, same day); four lines (tuning class) make the track picture smaller (`CHAMP_PICTURE_SMALL`), so the walkthrough's goal still fits below (`resets_look.py`).
- ***Enter: Bearbeiten* above the text**, with an empty line in its place while the cursor is elsewhere (`TXT_ERW_ROW_GAP`), so nothing jumps.
- **Items: a line per item** (`ERW_ITEM_LINES`, `ERW_ITEM_WIDTH`, `model.erw_item_lines`), up to four names with the same values in one. *Gegner* stays one
  text: seven characters and *Du* with four values each do not fit.
- **Q and E switch the tab** (user: "was machen dort andere spiele?": Q / E on a keyboard, LB / RB on a pad): `TAB_KEYS`, `km_tabkey` for one frame, tests with
  REP_INJ bits 8 and 9. The label *Q / E* is the last item of its page: on page 22h it stood behind the tabs first and moved the
  numbers of *Speichern* and the rest. It stands 100 units in front of the middle of *Tuning* and 130 in front of the others
  (`TAB_X_KEYS`), because *Opponents* with the cursor's arrows reached it. Since 2026-12-27 `tab_place` measures the tabs and puts it 60 in front of the first one's left end.
- **Q and E keep the button** (user 2026-12-23): on *Zufall*, *Standardwerte* or *Weiter* the cursor stays on it (`tab_nav`, ebx = the button;
  `TAB_NEXT` = the item of *Weiter* per page, `tab_next`), on *Weiter* when the new tab lacks it. No state of the walkthrough hides one of
  them today; that branch was tested by changing the type it compares with in the game's memory. The challenge tabs: `ch_keep`, [[mhk2-challenges]].
- **R and Entf** (user 2026-12-22, `payload/hotkeys.py`, `hotkeys_test.py`): a value at random, its default, in place of excluding values from
  *Zufall* ("aber wird vermutlich in der selektion zu kompliziert"). `HOT_KEYS`, `km_hotkey` for one frame, tests with REP_INJ bits 10 and 11.
  A page has to ask for the key behind its explanation (`hot_go` tabs and tables, `hot_list` lists of presets, `vars_hot` variants);
  a page that does not ask does not know it. What R draws from: `consts.hot_values(row)`, a new row needs values there (a unit test asks).
  Never the value it has, so a row of two values turns round. The default of a cell is that of the preset the values came from
  (`hot_default`, `vars_base`: the preset stands in for the values for a moment). `vars_hot` works on variant and column (`vars_cell`, item ->
  eax variant, ecx column); *Anteil* `HOT_SHARE` 5..100, *Symbol* `HOT_LOOK` one of nine. *Löschen* in the table is no value: nothing.
  On a tab or a button the keys jump to `tab_button_all`; `km_hotsel` = the item + 1 for the way back from the question.
  The hint under the title is the **last item** of its pages (`hot_hint`), the title the one before it. It follows the cursor (user
  2026-12-23: "Entf macht manchmal den Originalwert und manchmal den zuletzt gespeicherten Wert. kann man das pro Page anzeigen"):
  `hot_show` runs in every frame of a page and writes only when the selected item differs from `km_hotat`; `hot_what` returns `HOT_BACK`
  (nothing, the game's value, the preset's, the saved one) + `HOT_R`; text `TXT_HOT0` + that. The base: `hot_from`. A new row with
  `hot_values` needs nothing more. A new cell of the variants: `vars_what` (a name cell with only Entf returns `HOT_GAME`).
  Tabs and lists: the game's. Edit pages: the base, as *Zurücksetzen*. Exception: a variant that the base does not have (*Standard*: 10 %, usual look, strengths of *Normal*).
- **C: the value for the whole column** (user 2027-01-01: "wenn man z.b. alle oder die meisten kart grössen auf denselben wert setzen will, braucht
  es zurzeit viele klicks"; "taste C finde ich gut", simpler than selecting the cells first). Proposed by the user as an alternative and not taken:
  C copies and V pastes. REP_INJ bit 13 (12 is F12), `km_hotkey` = `HOT_COL` 8; the keys count only alone (`rep_update`).
  `hot_take` returns 0 for it, so a page that only knows R and Entf ignores it; `hot_go` and `vars_hot` look at `km_hotkey` before.
  Columns: `HOT_COLS` (*Größe* and *Stärke* with *Du*); in each of them all rows have the same range, so no value needs to be fitted (unit test). The strengths
  of different items are never in one table: for those there is *Alle Items*. Not on *Aus* in *An*, *Auto*, a look, a name, a single variant.
  Hint: `TXT_HOT_COL0` (1204..1206), `hint_col` in the test. Test: `hotkeys_test.py <out> column`.
- **Pictures on a page of the menu** (2026-12-23, `payload/pics.py`; first use: the icons on the variants' page): `pic_tex` (eax = path such
  as `<PP>\Misc\Hud\<TP>\pu_1.png` -> eax = raster or 0) when the page is built, `pic_draw(raster, rect, part, colour, alpha)` (esi = menu,
  units of 800 x 600) from `menu_pics`, which stands in place of the call at 0x41553F and runs after the menu's items. The game's own
  lookup (0x480780) never finds a loaded texture, so a load by path makes a second one each time: `pic_tex` searches the manager's
  list ([0x5E84E4] +18h, name at +18h) itself. All textures of the menu go on the change to a race and back; a page is built anew after
  it, so ask again there. An item's text keeps room with spaces (`VARS_LOOK_ROOM`), its arrows then stand beside the picture.
  The menu's own pictures need no `pic_tex`: `ch_pics` (the challenge tabs, [[mhk2-challenges]]) takes the textures from the menu's pointers.
  Files loaded in the menu: `<PP>\Menu\<TP>\character_*.png` (moorhuhn, lesshuhn, moorfrosch, pumpkin, snowman, turtle, hank; menu +F4h),
  `track_01.png`.. `track_08.png` (menu +114h) and `track_01_lock.png`.. (menu +124h), all 256 x 256; 0x4130B0(track, class) = open.

- **The mouse and names that came late:** a page opened with the mouse has no item selected (-1), and the pages set `INFO_SHOWN` to -1 = "nothing shown yet"
  as well, so `tune_info` saw no change until the mouse met a row. A new page writes `INFO_NEW` (-2) now. Check: `mouse_pages.py <out> mouse`.

## Grey buttons take no focus (1.14, 2026-12-25)

User: "ausgegraute buttons sollten generell keinen focus bekommen", "ausnahme sind die noch nicht geschafften achievements, dort will man ja sehen, was man schaffen muss". Commit 49f827e.

- A grey button is a **label (type 0)**: Menu::Navigate, the hover and `nav_move` skip it. Most were labels already (locked classes, *Gesperrt*, V1.1 data).
- Three were not: *Rennen starten* on a locked track (page 7; `track_nav` in place of Navigate at 0x41DF10 sets the type each frame), *Starte Meisterschaft* (page 0Ch;
  `champ_start` in place of AddButton at 0x41BD53), *Gespeichert* on the result page (`ch_save_text`).
  `grey_text` knows the game's grey by the start of the text (`<color 128 128 128 255>`, 0x597520).
- **`sel_fix`** (end of `nav_wrap`, every page of the main menu): a selection on a label goes to the next item above that takes it, else below. So a page never opens with one,
  and a test can no longer select a hidden row by writing menu+148h.
- **Keep the focus**: achievements not earned (what to do), locked levels (what opens it), the locked tracks of an own championship (type 3: left / right choose another one),
  tabs that are not active and the grey *wie im Spiel* cells of *Pro Item* (not locked).
- **Just turned grey** (user: "wenn der button grad grau wird, soll er noch ausgewählt bleiben, nur danach nicht mehr. und ausgegraute sollten generell gleich gross sein wie normale";
  commit b3ed2ad): the selected button stays selected, drawn with orange » « (the menu tints the grey text dark orange), until the selection leaves it. `sel_fix` keeps item, page and menu of the last frame
  (`km_gritem`, `km_gpage`, `km_gmenu`, `km_greal`): a grey label where a button was selected becomes a button again (type 1, `km_gheld`), and a label once it is left.
  While held, "menu select" is not read (`tune_pressed`, `read_hook`), also not a test's injected one: clear MENU_INJ+4 before the selection moves on. A page's builder must
  select the item itself after `open_page` (*Speichern* on Level, Täglich, Zufall). In a test, select a frame before Enter: both in one frame is no button that was selected before.
  The saves call `sel_keep` (a mouse that reaches the button and clicks in one frame).
  A normal text again: a button that works at once. No key turns *Rennen starten* or *Starte Meisterschaft* grey while selected; written into the memory, they stay selected too.
- **Grey in its place** (user, 2026-12-28: "sollte der "Neue Variante" button nicht verschwinden, sondern grau sein"; menu rule 27, 71fefda): `grey_item` (eax = the item) and `grey_last` (the last one added)
  make a button a label with its own text in grey (`TXT_GREY` around it), also for the game's texts such as *Neustart*. Used by *Neue Variante* with five, *Löschen* / *Weiter* of an empty *Gespeicherte*,
  *Seed eingeben* in the second player's turn, *Rennen wiederholen* / *Neustart* with the time up. Looked through all pages for others: *Speichern* on *Zufall* is empty only without a challenge drawn, which the page
  never shows; *Umbenennen* / *Löschen* of built-in presets, *Tuning* before the walkthrough opens it and the row that *Fahrer* / *Items* replace follow the rule. Test for all pages: `grey_focus.py`, also for a button alone in its row and off the middle (`lone`).
- **Size**: grey buttons have the full size (*Gespeichert*, *Nächstes Level* locked, *Gesperrt* in place of *Weiter*). Smaller ones left: rows, cells, tabs, hints.
- **Two traps found**: a field name used twice in `KART_MEM` gives both features one address (a unit test checks it now, `test_no_field_twice`). With nothing selected (-1, the mouse
  beside the items), a click on *Level* or the two players' page took "offer -1" and drew another preset (`ch_offer_input` checks it now). `real_press` looks up an address in
  `C.MOUSE_EXE`: set it to the exe that runs.
- **Check**: `grey_focus.py` (every page; `KEEP` = the exceptions; a new grey button that takes the focus fails it).

## The key F12: a picture of the game (1.14, user 2026-12-31)

- **What:** *F12* saves the game's picture as `screenshots\YYYY-MM-DD HH-MM-SS.png` in the game folder (menus, race, pause, two players). Then "Screenshot gespeichert" at the
  bottom left for 2.5 s; "Screenshot nicht gespeichert" when it fails. The start page has the grey hint "F12: Screenshot". Neither is ever in a file. Not on loading screens (no messages are read there).
- **Code:** `payload/screenshot.py`, constants `SHOT_*` in `consts/extras.py`, texts 1175..1177 (key `shot`). Hook: the one call of App::Show (0x47CED0) at 0x47CF4A, which every picture of the game takes:
  first the picture, then the line, then ShowRaster. Where App::Show was called from tells the menu's frame (0x415CF3) from the race's (0x405F6F).
- **PNG without compression** (about 6 MB in Full HD): the exe only reads PNG, deflate is not linked in; crc32 (0x4FEEF0) and adler32 (0x506A60) are.
- **No jump:** the time taken is added to the frame loop's clock 0x87B110. 6 to 15 ms in windows up to 900 x 528; larger test windows do not start, so Full HD is not measured.
- **Font trap:** the text renderer has no default font of the menu. A text drawn outside a page needs `<font 30px_white>`, else it comes in `debug.bmp`: thin, and without kana. Its scale is +4Ch / +50h.
- **Tests press it** with bit 12 of `REP_INJ`; bit 31 = read the game's map of keys without the focus. Nothing in the exe uses F12, and keys cannot be assigned in the game.
- **Test:** `screenshot_test.py`.
