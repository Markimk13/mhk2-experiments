---
name: mhk2-more-opponents
description: "Issue #16, more than six computer karts: where the game fixes the field at 7 karts (arrays of 7 in the game parameters and GameMK2), what is already dynamic (the car list, the ranking), the row "Karts" of "Gegner" (7..50, 1.14; the game's physics holds 50 karts; FPS 200 at 25 karts, 179 at 49), the hooks, the championship of all karts (grid, points tables, result pages with paging, trophy place), the achievements' arrays, and how duplicated karts could look different (the game's own per-kart texture swap, extra textures in an added archive, hats as extra geometry), the column "An" of "Fahrer" (characters on / off, km_char, #41), the list of "Fahrer" (Eigene and nine presets, a details page; CHARS_PRESET_VALUE, CHARS_OWN_VALUES / CHARS_OWN2, chars_choose / chars_edit), the championship highscore lists of own Gegner settings (ch_custom, #41)"
---

Traced on 2026-12-06 from the disassembly (`dis.py`); test builds with up to 25 karts raced the
same day (section "Test builds" at the end: the physics holds 50 karts, the chosen limit). User's idea:
every computer kart races 2, 3 or 4 times (13, 19, 25 karts with one player), each copy group
with a theme; other numbers are fine too. User's comment on #16 (2026-11-24): a copy is its own
character for the settings ("Schneemann 2" with its own *Gegner* values).

**How a race gets its karts** (race setup fn 0x408540)
- 0x409443: `esi = 7` when the race has computer karts (race object [0x5E8520]+1Ch set), else the
  number of human players. Loop 0x4094B0..0x4098FC, i = 0..count-1: `new Car` (0x360 bytes, ctor
  0x42F430), car+304h = i (the kart number; 0 = player 1), name "Player Kart" or
  "Computer Kart %d", character = gp+58h[i] (gp = game parameters, getter 0x403790, 0xFD10 bytes)
  into the name table moorhuhn .. hank, Car load 0x4343E0(character, name), then `karts.txt`.
- Computer kart (0x4096FF..0x40981D): planner 0x439F20 (0x4C bytes) stored in
  [race state + E8h + i*4], AI controller 0x43ABE0 (0xC0 bytes) set into the car (0x42C240), the
  car pushed onto the car list.
- **The car list is a growing vector** (race object +10h begin, +14h end, push via 0x4044B0), and
  the ranking arrays the race object keeps are pointers too (+38h rank -> car, +48h, getters
  0x437A80 / 0x437A90). The homing missile (fn 0x457B30) asks the ranking, no fixed count.
- 2 players (0x409679): kart 1 is the second human (controller 0x43B270).

**Arrays of exactly 7** (all must grow or move before a race has an 8th kart)
- Game parameters, filled in the ctor 0x403070 (loop to 7 at 0x403246): +58h character per slot,
  +74h race time per rank, +90h lap times [7][3], +E4h driver name strings (0x1C each, "N/A"),
  +1A8h place, +1C4h, +1E0h, +1FCh (= i), +218h strength rank per slot (to 0x234h; dealt in
  0x412457..0x412583 with `rand(7 - humans)`, read by the AI at 0x43A48E and 0x43A5AC). Right
  behind them, from +234h, the highscore tables, so they cannot grow in place.
- Race state (edi in fn 0x4067B0): +E8h planners [7]; the update loop 0x406F8C..0x406FB9 runs
  planner i only when (frame counter [0x5E854C] xor i) is even, i < 7.
- End of race (0x40757E, 0x40760B..0x40765C): times and places for 7 ranks into gp+74h..,
  gp+1A8h ("on rank %d" log).
- Other loops to 7 in game code, not yet read: 0x41AAAA (fn 0x41A5A0), menu pages 0x4205B1,
  0x4211D3, 0x4218B0 (entries 0x8Ch apart: probably the character pages or the result list),
  0x4130C5 (a check 1..7). The result page and the championship table show 7 rows; with more
  karts they need two columns or fewer rows (the patch has two-column pages, [[mhk2-menu-extras]]).
- Reference counts by offset (rough, `dis.py grep`): +218h 3 real uses, the planner array about
  8; the gp result arrays a few dozen, mostly in the menu and result code. Way: move the arrays
  to free memory (0x885000, [[mhk2-menu-extras]]) with a larger capacity and patch every
  reference, or keep slots 0..6 as they are and give the copies their own arrays (then every
  place that walks 7 slots must also walk the copies).

**No hard limit found yet**: the car list and ranking are dynamic, the planner work is spread over
two frames. Not checked: the replay recorder ("replay", 0x409AE8) and its buffers, engine sounds
per car (voice count), the minimap icons (`misc\hud\trackicons.png`, probably one per character),
the frame rate with 25 high-poly karts (each character also has a `_lod.dff`), whether a kart
number above 6 breaks something that indexes by car+304h (the geo driver's sets are per kart
number 0..6, `geo_var` 7 tables).

**The grid** (fn 0x4061E0, [[mhk2-challenges]]): kart i at `start spline offset - 3 * i / path
length`, alternating "start left" / "start right". 25 karts = 72 units behind the line; check each
track's start for a bend within that. A kart behind the start box has the lap logic quirk noted
in [[mhk2-challenges]] (car+234h stays -1 until it crosses).

**Looks of the copies**
- Models: RenderWare 3.6 clumps (`karts\<name>\<name>.dff`, plain, not encrypted): about 60 frames
  with HAnim data, 4 wheel geometries and one body geometry (driver and kart, about 190 KB),
  textures by name `CART_sheet` and `<NAME>_sheet` (bmp in `karts\textures8bit\`).
- **The game already swaps textures per kart**: fn 0x42FF30 (called from the Car load at
  0x436CAD) loads `<PP>\karts\<TP>\CART_sheet%d.bmp` with car+304h + 1 for every kart number > 0
  and puts it on every material named `cart_sheet` (RpMaterialSetTexture 0x524370; texture kept
  at car+2DCh). The archive has CART_sheet2..7, so kart numbers 1..6 have their own kart colour;
  for 7 and up the file is missing and the kart keeps the plain sheet. Fn 0x430160 swaps
  `<name>_sheet` for `<name>_sheet2.bmp` and back while the car flag car+34Dh changes (called from
  the car update 0x4305F0: a second face, probably for shouting or hits; character in car+330h).
- So a theme per copy group can be pure textures: CART_sheet8..25 plus a themed character sheet
  (and its sheet2), loaded by a hook next to 0x42FF30 / 0x430160. New files go into an added
  archive `data\mhk2-NN.dat` (mounted newest first, later replace earlier,
  [[mhk2-tracks-and-championships]]); the patcher would have to make the recoloured textures from
  the player's own game files at build time, since game files never go into git.
- A hat needs geometry: a small new .dff (or an item model such as `Items\Trophy_gold.dff`)
  attached to the head bone. The body is skinned with HAnim, so the bone's matrix may only exist
  in the hierarchy's matrix array, not in an RwFrame: the hat would have to be placed every frame.
  Harder than textures; not traced.

**The row "Karts" of "Gegner"** (1.14; first as test builds `--karts N`, 2026-12-06, user: "Yes,
build it", then "can we add an opponent setting (below speed) to use 7-50"). N from 7 to
KARTS_MAX = 50 (the physics world's vehicle pool, below; user 2026-12-06: "keep it at 50, it's
enough"). Row 11 (KARTS_ROW, its dword KARTS_VALUE = gp+2E74h right behind row 10, marker
KARTS_MARK "KRTS", default 7 set once by tune_defaults). The page shows it as item 1, below
"Tempo": `tune_item_row` and `sub_build` swap rows 10 and 11 (OPP_ITEM_ROWS; row 12 stays). Row 12
(1.14-pre5, user 2026-12-06: "Immer als Letzter starten ... to have to overtake everyone again",
"maybe find a better name"): *Startplatz* (en *Starting position*) with *nach Wertung* (0, default) / *ganz
hinten* (1), STARTPOS_VALUE = gp+2E78h (the last free dword before TUNE_MARK), marker
STARTPOS_MARK "BACK", texts 834 / 835 (one per value, `tune_text`: 834 + value) and 836 (the
explanation). With 1, `kart_grid` gives the human players (kart numbers below km_humans) the last
places of every championship race, in the order of their standings, and the computer karts move
up in theirs (`model.champ_grid`); race 1 is the same as before. Not in the line under the
championship page's button. With four rows the items of "Gegner" are: rows 0..3, Zurück 4, the
"Am Limit" label 5 (y 302), the explanation 6 (y 306). The
line under the championship page's button (until 1.14-pre180 `opp_text`, now `erw_opp` with only the changed values) had it:
"Tempo Standard, Computer-Karts 6, verbessert 0". The row and that line show the computer karts
(`kart_shown`: the value minus 1, minus 2 in mode 3; user 2026-12-06: "should be from 6-49, resp.
5-48 in 2-player mode"); the save keeps the karts of the race (7..50). The page is reached from the championship page once the
tuning class is unlocked (or with *Alles freigeschaltet*), as before. Code: `payload/karts.py`
(in every build, in front of the data), `more_karts_sites()` in `sites.py`, `model.kart_slot`,
`tests/test_karts.py`. What it changes:
- Race start 0x409443 (`kart_count`, in place of mov esi,7): esi = the row's value (`kart_setting`:
  7 without the marker, clamped to 7..50), kept in `km_n` for the result pages and the points. `kart_slot`: kart number k >= 7 drives as slot
  h + (k - h) % (7 - h), h = human players (GameMK2+3Ch, kept in KART_HUMANS at the race start):
  with one player karts 7..12 copy slots 1..6, 13..18 again. A copy takes its slot's character
  (0x409833, `kart_char`), strength (0x43A488 / 0x43A5A6, `kart_strength`) and kart sheet
  (0x42FF65, `kart_sheet`: CART_sheet2..7 exist, no more). car+304h stays the unique kart number
  (the game names its objects "car %d", "car anim %d", "car powerup %d" by it).
- GameMK2's planners [7] at +E8h moved to `km_planners`, in a writable section of its own behind
  the code (`.mod200d`, 4 KB, in every build since 1.14; labels `km_*` from KART_MEM, set in
  `build_payload`; patch_200cc.py prints the address for E2E_PLANNERS, 0x8CF000 now): all 11 sites
  (`pl_*` routines; init 0x4092EA, exit 0x40399E / 0x4039A4, update loop 0x406F8C / 0x406FB6,
  setup 0x40977A / 0x40979D / 0x409815, the takeover at the finish 0x406C9F..0x406D3C).
- The players' input object ([0x5E8528], 0xF0 bytes) has a byte per kart at +48h and strings
  from +4Ch: 0x431F89 wrote it for every kart (`kart_flag`: only for numbers 0..6).
- **Fewer than 7 karts** (1.14-pre16, user 2026-12-12: "also allow only 1-5 opponents"): the
  row goes down to KARTS_MIN = 2 (one computer kart; KARTS_MIN_2P = 3 in mode 3, `kart_min`, used
  by `kart_setting` and by `tempo_add` for the menu step). Kart numbers below N keep their slots.
  The championship race end read the times of karts 0..6 (0x40757E, `mov ecx,7`, fn 0x4378D0 on
  the car list without a bound): `kart_ends` gives min(km_n, 7). `kart_champ` fills km_order
  places N..6 with karts N..6, so gp+1FCh holds no stale kart of an earlier championship.
  `kart_item` scales the place for every n > 1 (n = 7 unchanged), so the last of 2 draws as the
  seventh. Raced 2026-12-12 (`runs/karts/few2`, `few3p`): 0 problems apart from the tool's old
  7-entry check of the gp arrays (fixed in `karts_champ.py`).
- **Zufall** (1.14-pre18): row value KARTS_RANDOM = 1. `kart_setting` returns 1 for it;
  `kart_count` draws kart_min + rand(KARTS_MAX - kart_min + 1) into km_rand, and a championship
  (modes 1 / 3, GP_CHAMP_RACE > 0) takes km_rand again ("Rennen wiederholen" of race 1 draws anew,
  as kart_champ resets the standings there too). The row and the Gegner lines print the karts as a
  string (`kart_text` into km_kstr: TXT_KARTS_NUM "%d" or TXT_KARTS_RANDOM). `karts_champ.py ... 1`
  tests it.
- **Last place boos** (`fin_place`, FIN_PLACE_SITE 0x406B4B): the game cheers places 0..2 (state
  3, `winner.anm`, RACE_finish) and boos the others (state 4, RACE_failure); the last of a race of
  2+ karts now counts as 3.
- **Characters of a championship** (fn 0x4122E0): rand(7), and when taken the next free one, so
  the one after a taken character came twice as often. CHAR_DRAW_SITE 0x412360 (`inc eax ; cdq`
  -> `jmp 0x412334`) draws again.
- **Crash after "Rennen wiederholen" (user 2026-12-12, deployed 8e29cfd, fault 0x8C8C3A in
  `pu_box`)**: PU_TAB kept player 1's fake boxes of the race before (pu_clear runs only at the
  first HUD frame), and the item boxes of the new race read their freed objects. `pl_clear`
  (race setup 0x4092EA) clears PU_TAB too. Found with the Windows event log (Application, id
  1000: the fault offset) and a rebuild of that commit (`work/build_at.py`).
- **The championship grid** (fn 0x4061E0, 0x40650D, `kart_grid`): place p gets the kart
  `km_order[p]` in modes 1 / 3 (place 7 used to read the strength array and the game closed
  without a word, found with `kart_veh`, below). Race 1 (gp+48h = 0): `kart_char` calls
  `kart_champ`, which clears `km_pts` / `km_tot` and sets km_order[p] = N-1-p, so player 1 starts
  last as in the stock game (fn 0x4122E0 does the same for the 7 slots). From race 2 on the order
  of the standings of all karts. A long grid reaches behind the start / finish line (Ägypten,
  40 karts: the last 22 of 117 units): the race counts those karts as at the end of a lap, so
  ahead (HUD "Position 17" for place 35), until they cross the line; then the places are right
  (the lap quirk of [[mhk2-challenges]]). Seen 2026-12-06 in `runs/karts/s40`, race 4. Fixed 2026-12-12 ("A grid across the line").
- **Points** (`kart_points`, table `kart_points_tab`, CHAMP_POINTS_TABLES; user 2026-12-06, the
  limits 2026-12-19): up to 11 karts the game's 10 8 6 4 2 1; 12 to 23 karts 15 12 10 8 7 6 5 4 3 2 1
  (with 12 karts only the last place has 0); 24 to 49 karts 20 17 15 13..1; only 50 karts
  25 22 20 18..1; other places 0. The level goes by all karts: with two players 48 computer karts are
  50 karts. Also the "+ n" of the race page. Up to 1.14-pre92 the limits were 12, 24 and 36 karts.
  Run 2026-12-19 (`runs/champ_points`, `champ_one_race.py`, 250 cc, one player, the first race with 11, 12, 23, 24,
  49 and 50 karts): the points equal `model.champ_points`. Not raced: two players.
- **Standings of all karts** (in `.mod200d`): `km_pts` / `km_tot` (points, total time per kart
  number), `km_order` (kart per place), `km_rank` / `km_time` (this race's kart per rank, race
  time per kart). End of race (0x40760B, `kart_ranks`): km_rank from the race's places, km_time
  from 0x4378D0(kart, -1); gp+1A8h gets the first 7 kart numbers below 7. Points (the call
  0x421C04 of fn 0x421220 -> `kres_points`): 10 8 6 4 2 1 0 by rank (table 0x597050), places 8
  and lower 0, as the stock game's 7th; insertion sort by points, then total time; slots 0..6 of
  the arrays go back into gp+1E0h / +1C4h, the first 7 of the order into gp+1FCh; then the
  game's own settings.dat save (jmp 0x421664). `model.champ_points` / `champ_order` mirror it.
- **Result pages** (builder fn 0x422420, update fn 0x421970; pages 10h race result, 11h / 12h
  standings and final standings). The row fillers 0x421000 (call 0x424196) and 0x4216F0 (call
  0x424977) are replaced by `kres_race` / `kres_stand`: 7 rows (5 strings each, 0x8C apart) for
  page `km_page`. Rows of a page (`model.result_rows`): every human player, plus the next 7 - h
  computer karts in rank order; P = (N + 6 - 2h) / (7 - h) pages. Humans in green (`RES_HL`).
  A copy is named "<character> <group>", group = (k - h) // (7 - h) + 1 ("Hank 2").
  `kres_build` (0x413E20) adds the page number "p / P" (y 425, text 787) as an arrow item (kind 3,
  like the values of *Gegner*; `km_btn` = its item index), since 28ad4dc for the mouse only (menu rule 30). `kres_update` (0x4149CC): "menu left" /
  "menu right" anywhere on the page, or a click with the mouse on one of its arrows ([menu+14Ch] 1 / 2), turn km_page by one, not past the first
  or the last page (user 2026-12-12: no wrap from 3 / 3 to 1 / 3), play the toggle sound and rebuild the same page. After the game's own input the
  selection goes back to its button (`km_resbtn`; `km_sel` carries it over the rebuild). `km_reshover` = 1: the mouse is on the number. Then the game gets the number as the selection
  before its next `Menu::Navigate`, or it would play the hover sound in every frame and lose the arrow clicked (+19Dh). Up from the first button came to the number: on to the last button. The result pages are in NAV_NOT_PAGES, or nav_pre
  (left / right on a button, 1.12) took the key on *Weiter* first and moved the selection. Up to 1.14-pre17 there were two buttons "Seite zurück"
  / "Seite vor" (texts 785 / 786, now unused) that turned the pages around. The text is
  the one of the pager of the levels (scale 0.6, both arrows in `CH_ROW_ORANGE`): the font draws "[" / "]" as the arrow
  items' ◀ ▶ (the menu's fn 0x411300 adds "[ " / " ]" to the selected arrow item, "&gt; " / " &lt;",
  » «, to a button), and the menu's own pair goes into the tiny <marker> tags. The font has no « ».
  Without a race: `result_pages_look.py <build> <out>` (keys, mouse, Enter, under a minute). The game's own read of "menu select" on these pages is a one-shot in the test builds: put the call at 0x421BDB back for a real Enter. Text 788: the trophy
  place (789 / 790: the row *Karts* and its explanation).
  With 7 karts the pages look as in the game (one page, no page number) except the green row.
  The place column has room for one digit, and `<scale>` has no effect in a cell (tried
  2026-12-06: "13." stayed full size; `<color>` works). So from 10 karts on every name cell
  gets RES_NAME_PAD (two spaces) in front (`kres_cell_name`).
- **Finish message** in the split screen (mode 3 only, 0x419C2A: text 140 + place, "Du bist
  Siebter geworden!"; 147 is "Gewinner!!!"): `kart_finish` gives places 8..50 the texts
  TXT_FINISH_PLACE = 791..833 ("Du bist 8. geworden!"). Without it the game logged "Could not
  find Text #148" every frame.
- **Found by the user with 50 karts (2026-12-06) and fixed:**
  - Boxes in Moorhuhn X's shortcut and the Glibberball did not move: cars and moving props share
    the physics world's table of active objects ([obj+24h] = the world, +48h size, +4Ch count;
    add 0x4D31C0 refuses when full). Its size is RwPhysics::Init's vehicle count (push 32h at
    0x468EA0), so 50 karts filled it. Now PHYS_OBJECTS = 100 (127 since 1.14-pre71: 50 balls in
    flight filled 100, see [[mhk2-items]] "Built: the reserve"). Measured with 50 karts: up to 53
    objects in a race (Moorhuhn X and Insel).
  - Items: a kart taking a box (0x437C61, fn 0x437BE0) draws the first set {2, 7, 0, 1} with
    7 * place + 29 % (rand(100), 0x4922D0), else {5, 3, 6, 4} (Wurfloch, X-Feld, Fakebox among
    them). Behind the seventh place that is 100 % or more. `kart_item` scales the place to 0..6
    (round(place * 6 / (n - 1)), n from the race's car list; `model.item_place`).
  - The player's engine went quiet: each sample has the original DirectSound buffer and 6
    duplicates (loop counter at 0x4864B8, fn 0x4862C0). A voice without a buffer asks the sample
    for one every frame (0x487430 -> 0x484CF0), and when all are playing it stops the first one
    and takes it, so 50 engines (car+2E8h, one sample per sound quality) took the 7 buffers
    from each other. Now KARTS_MAX - 1 duplicates, but only for the three engine samples
    (`snd_copies` at 0x4864B8: the name, edi, contains "ENGINE"; CAL_ENGINE50 / 100 / 150); all
    other 236 samples keep the game's 6. The first fix gave all 239 samples 49 copies at the
    start: 4.9 s instead of 1.7 s to the main menu (2026-12-12, user: "EXE braucht etwas länger
    zum schliessen/öffnen"; `startclose_time.py`, bisected to 2db5018). Measured (`karts_check.py`): the player's
    engine voice has a buffer in 92..94 % of the samples. The user also heard the engine drop
    for about a second after a reset in 1.13 with 7 karts; whether this fixes that is not
    checked.
  - The race recorder skipped races with more than 16 cars (`MAX_CARS` = 64 now). With 50 karts it
    wrote 93 % of the frames (8895 in 64 s, game at 149 FPS), about 90 MB of csv per minute.
- **Load time with 50 karts: 24 s, now 1.5 s** (`karts_check.py --profile`, Moorhuhn X). Every
  kart loads its model and LOD twice (the car load, then the race scene's cast), 200 models. The
  profile (main thread's eip every 5 ms, the first return address into the exe when it is in a
  system DLL) showed 90 % in the archive reader fn 0x450470: before every read, even of 12
  bytes, fseek(stream, entry start + pos) (0x450492), then fread (0x4504A3); fseek empties the C
  runtime's buffer (and sets it to 0x200 bytes), so every read was a new ReadFile. First fix:
  skip the fseek when ftell (0x562307) already gives the offset: 9.8 s, but ftell's lseek is a
  system call per read. Now `kart_fread` notes the stream, the position after the read and the
  stream's _ptr / _cnt (FILE+0 / +4), and `kart_seek` skips the seek only while all four hold;
  any other use of the stream through the C runtime (the archive's own seek fn 0x4504D0, its
  fgets fn 0x450560, fn 0x451850) moves _ptr or empties _cnt. 1.5 s with 50 karts. The game's
  "RenderWare::LoadWorld: failed to load all textures" on level01 was there before.
  The Windows key reacted late in the load because the load pumps no messages; with 1.5 s that
  matters less.
- **Trophy page** (0x41431C): the place is the best place of the humans in km_order
  (`kart_place`, `km_place`). Texts 0x230 + place / 0x23A + place exist for places 0..6, so
  `kart_place_title` uses text 788 ("Du belegst den %d. Platz!") from place 8 on and
  `kart_place_comment` the comment of place 7.
- Achievements: *Platz da!* (`km_ram_t` / `km_ram_anim`, `st_race_kart`) and *Erzfeind*
  (`km_lapmask`) use arrays of KARTS_MAX in every build (the old arrays of 8, RAM_T / RAM_ANIM /
  RT_HITMASK / RT_LAPMASK, are unused; RT_HITMASK still gets bits 0..31 for the debug display).
  *Jeder kriegt was* (`km_hitmask`): up to JEDER_KARTS = 8 karts every other kart as before;
  above, one kart of every other character (user 2026-12-06: "every character once is enough"):
  `km_charmask` gets the hit kart's character (gp+58h of its slot), done when it holds the
  characters of slots 1..6 without player 1's own.
  The geo driver maps kart numbers above 6 to set 0 (with *Verbesserte Fahrer* N >= 1 the
  copies drive the learned way; ignored for now, user 2026-12-06).
- Test aid `kart_veh` (only with `--crash-log`): a vectored exception handler (AddVectoredExceptionHandler through
  GetProcAddress, installed at the first race start) writes the first 6 system exceptions to
  log.txt ("KARTS exception <code> at <eip> addr ... esp", then 16 stack dwords). The game has no
  crash report of its own and Windows logged none. Release builds have no `--crash-log`.
- Tools: `karts_check.py <build> <out> <karts> [--track N] [--seconds S] [--recorder] [--profile
  [--crt]] [--shots 3,12]` (one ai_race.py race with N karts, `ai_race.py --karts N`: the load
  time from log.txt with time stamps, the physics world's object table, the player's engine
  voice, optionally the race recorder, a profile of the main thread during the load, pictures),
  `karts_mem.py <exe name>` (read only: every car's physics object and its world in a
  running race), `karts_world.py <exe name>` (read only: RwPhysics during the load),
  `karts_probe.py <out> <ai_race.py args>` (watches the load, pictures of its own game
  window at 1, 4, 10 s after the load, found by exe name; `harness.shot` copies the screen and
  caught other windows, never use it for this), `karts_summary.py <csv>` (per kart: laps driven,
  speeds, put-backs, FPS). `e2e_race.py` with `E2E_PLANNERS=<address the build prints>` for these builds (its
  takeover writes the planner slot; every build prints the address). `--crash-log` builds the
  exception logger (`kart_veh`) in, for test builds only.
- Raced (`runs/karts`, ai_race.py, player standing, 200 FPS + switch):
  13 karts, 150 cc, Moorhuhn X, 30 s: all 12 drive, 1 put-back, copies as fast as the originals
  (0.47..0.55 laps each), 200 FPS. 25 karts, 150 cc, Moorhuhn X, 45 s: 0.72 laps each, 3 put-backs,
  200 FPS; Ägypten 60 s: 0.54 laps each, 7 put-backs, 182 FPS (the only drop seen). 19 karts,
  250 cc, Insel, 60 s: 0.90 laps each, 17 put-backs (about one per kart and minute, normal for
  250 cc), 196 FPS. The HUD counts all karts ("Position 7" at the start with copies behind).
- 13-kart championship (e2e_race.py 1:2:0,1,2,3, player 1 by the computer): all 4 races, the
  result pages, the final standings and the trophy page ("vierter Platz"), 0 problems.
- FPS sweep (`runs/karts/sweep`, Ägypten, 150 cc, 45 s, one game at a time, the user working on the
  PC): 25 karts 200 FPS, 37 karts 197, 49 karts 179. At the back of a long grid some karts never
  moved on Ägypten (2 of 36, 1 of 48; full throttle, speed 0): a failed start out of view, fixed 2026-12-12 ("A grid across the line").
- **Limits** (bisected on Moorhuhn X, the same on Ägypten):
  - **50 karts in the stock game: the physics world's vehicle pool.** `RwPhysics::Init` (0x468E30,
    object at [0x5E84FC], called from the race setup 0x409048) fills a size block (defaults
    0x4D6D70: +4 3 types, +1C/+20 100, +24 10, +28/+2C 400, +30/+38 1000, +34 100, +3C 40) and adds
    the vehicle type with 0x43EB00(block, 100, 50): +4 += 1, +8 += 100, +10/+14 += 50 vehicles,
    +1C/+20 += 5 per vehicle (body and 4 wheels). The object that holds the vehicles ([car+44h]+24h,
    car+44h = the car's physics object, 0x2C0 bytes, 0x43F6B0 / 0x43ED20) has its size at +48h
    and its count at +4Ch; the add function 0x4D31C0 refuses an object when the count is full
    (flag 0x87C380) and car 51's object stays empty: C0000005 at 0x430E60 in the car update
    (`[[car+44h]+10h]+4` null). Found by reading the cars' physics objects in a running 49-kart
    race (`karts_mem.py`): +48h = 0x32, +4Ch = 0x31. Tried and removed again: `push 32h` at
    0x468EA0 -> `push N` raced 61, 85 and 98 karts for 30 s. The user chose 50, because a shared
    pool (next point) might fill during a race above 50 and was never measured.
  - **98 karts with that change: a physics prop of the track.** From 99 karts an object of a
    registered type (factory 0x457740 in the table 0x5922C0, ctor 0x457550, sphere body 0x469A40)
    never joins a world, and 0x468DB0 adds it again with world = null: C0000005 at 0x4D31F7. Which
    size runs out is not found; raising the 100 of 0x43EB00 (0x468EA6) as well did not help.
    `karts_world.py` (watches RwPhysics during the load; the world is [[phys+4]+0]) is the
    start for the next look.
  - **The same crash with 50 karts and many Glibberkugeln (#43 point 4, 2026-12-14):** about
    25 to 45 balls fired within 1..2 s (the test `items_life.py balls`) crash about every second
    run; a real race of 50 karts with only Glibberkugeln reached 23 in the air without a crash.
    What was tried (PHYS_OBJECTS 127, a guard at 0x468DB7, the world sizes of 0x4D6D70 /
    0x43EB00): [[mhk2-items]] "Built: *Liegezeit*".
    Found: the physics world's body table (100 slots) is full; fixed for the Glibberkugel by
    `ball_room` (no ball without a free slot), same section. The 99-kart prop crashes the same way, most likely the same table (not checked).
  - Not found from these: the replay channels (a map by name, 0x43E0A0), our planner array and
    the grid room are not limits.
- FPS with more karts (with the removed pool change; Moorhuhn X, 150 cc, 30 s): 61 karts 138 FPS (a test game was still
  closing), 85 karts 107, 98 karts 92; at least 140 FPS up to about 60 karts. Pictures:
  `runs/karts/sweep2/e98`.
- `karts_champ.py <build dir> <out> <N> <planners hex>`: e2e_race.py's championship plus checks
  of the grid, km_rank, the points, the order and the gp fields after each race, and pictures of
  every page of each result page (turned with the one-shot "menu right" / "menu left", MENU_INJ + 12 / + 8;
  up to 1.14-pre17 "menu select" on the buttons).
  Run 2026-12-06 (`runs/karts/champ1`, 13 karts, 150 cc, Meisterschaft 1, player 1 by the
  computer): 0 problems; grid race 1 player last, races 2..4 the standings (player 5th, HUD
  "Position 5"); both pages of 10h / 11h / 12h; trophy "sechsten Platz". Not raced: a final
  place of 8 or lower (text 788) and two players.
- State 2026-12-06 (user): per-copy *Gegner* values moved to #41; two players with more karts
  and a final place of 8 or lower tested by the user, fine; themes for the copy groups wait.
  The user saw on Insel the last 5 karts of a long grid wait about one lap before they drove
  (as on Ägypten above); fixed 2026-12-12, see "A grid across the line" below. Docs (README,
  opponents.md, how-it-works.md) written the same day.

## A grid across the line (fixed 2026-12-12, 1.14-pre12)

The user's Egypt race with 50 karts (2026-12-12): the HUD place wrong all race (32 karts behind
the line), in an earlier race 1st at the finish while the HUD showed 28th and the "lost" animation
played; and the last kart of the grid stood at the line for ~8 s.

- **Progress.** The car update (0x432F44..0x433058) keeps car+220h = wraps (car+230h) +
  frac(path position car+224h + s), s = 0.5 on Sumpf (track 8, [0x5E84A4]). The wraps count only
  in race phase 2 (car+2D0h): from > 0.8 to < 0.2 +1, back -1. A kart standing behind the line
  starts at 0.97 with 0 wraps, so after the line it is at 1.0x: a lap ahead of the front, which
  started at 0.015, for the whole race (in `runs/failstart` the back karts finished at progress
  4.0, the front at 3.0). The laps (car+264h, from car+234h) were right. The place (fn 0x437A90,
  the ranking at 0x43784A..0x4381CA) reads car+220h, so the HUD, the finish place and the
  animation were wrong. The challenge note's "lap quirk" is the same thing.
- **Fix `lap_prog`** (LAP_PROG_SITE 0x433052, the `fstp [esi+220h]`): before the start (phase
  0 / 1) each kart stores in `km_lapfix` -1 when its frac(path + s) is more than half a lap above
  the front's (`km_front`, the grid's start value that `ch_grid` stores every race, also in a
  challenge), +1 when more than half a lap below, else 0; from phase 2 on the byte is added to the
  progress. A stock grid (all karts on one side of the line) gets 0 everywhere. Checked: 50 karts,
  Ägypten, 250 cc (`runs/failstart/laps_fix.txt`, `work/lap_probe.py`): back karts start at -0.03,
  every finisher has laps 3 and progress 3.017, whether it had 3 or 4 wraps.
- **Stuck start animation.** The animation chooser fn 0x42D6C0 starts with `call [eax+60h]` on
  the driver model (car+1C0h, vtable 0x59E37C, +60h = 0x474FE0: `mov al,[ecx+0C8h]`, the blend
  flag) and skips everything while it is set. The play function 0x474D20 starts a 0.2 s blend at
  each state change; the blend runs on in fn 0x474BA0, which only runs for a model that is drawn.
  So a kart out of view kept a failed start (state 10: held at speed 0 with full throttle, and the
  stuck check skips state 10 at 0x43A71E) or a turbo start (11: the boost) until the player came
  near. `runs/failstart/eg50.csv`: 7 karts in 10 and 6 in 11 up to the end of 14 s.

## The run-out after the finish (2026-12-12, 1.14-pre16)

User, 2026-12-12: with 49 opponents all finishers stood right behind the finish line, and the
last places could not finish without a crash.

- **Stock:** at the finish the race update (0x406D58 / 0x406D72) sets car state (car+2D0h) 3 for
  places 1..3, else 4 (fn 0x42D230). The computer driver (fn 0x43A5E0, esi = controller, ecx =
  car) checks those at 0x43AAFE and goes to 0x43AB46: brake (+18h) 0.2 while the speed (fn
  0x42CE50) is above 0, no throttle. It still steers along the path, so every finisher stops on
  the racing line a few metres behind the line (the human's kart too: the finish takeover
  0x406C9F gives it a controller).
- **Fix `runout` / `ai_out`** (user: "keep driving slowly for about 100m, then set the brake to
  0.2"): `runout` at RUNOUT_SITE (call + `je 0x43AB46`) lets a finished kart take the racing
  branch until `km_run[kart]` (metres since the finish: |velocity| x the frame time [esp+8Ch]
  of the driver) reaches RUNOUT_M = 100, then the stock brake. `ai_out` (in place of ai_thr's
  call at 0x43AB69, then on into ai_thr) caps the throttle of state 3 / 4 at RUNOUT_THR = 0.4.
  `lap_prog` clears km_run before each start.
- **Checked** (`runs/runout`, 50 karts, 250 cc, Moorhuhn X, player standing, `runout_check.py
  <csv> <ai_race output>`): all 49 computer karts finished (176..200 s); each braked at 100 m
  and stood 159..183 m past the line; 135..168 km/h between 30 and 90 m of the run-out (from
  ~250 km/h at the line, so the 0.4 throttle slows them only gradually at 250 cc). Not compared
  with a stock run; not checked on other tracks or with the human kart's takeover.
- **Fix `anim_busy`** (ANIM_BUSY_SITE 0x42D6F0, 5 bytes): in states 10 and 11 the chooser runs
  on while the model blends. `eg50_fix.csv`: every 10 / 11 over by 1.8 s. Other states (24 after
  a hit) are left as they were.
- Page *Gegner* details (user 2026-12-12, #41): a row of two values (*Startplatz*, *Pro Fahrer*,
  the seven *Verbessert* of *Fahrer*; max - min = step in `tune_rows`) turns around
  (`tune_wrap2` in `tune_step`). The button *Fahrer* exists only while *Pro Fahrer* is on, at the
  y of the hidden *Tempo* (`sub_y` of item OPP_ITEM_PERCHAR + 1); off, an empty label keeps
  item 5, so *Zurück* stays item 6. Back from *Gegner* selects CHAMP_ITEM_START. The line under
  the button *Gegner* with *Pro Fahrer* (until 1.14-pre180: `opp_text`, texts 850..852, `opp_chars_sum`): the tempo range of the
  characters no human drives (*Standard* as the class's OPP_CLASS_TEMPO; all *Standard*: "Tempo
  Standard") and how many of them drive improved, `opp_chars_sum` = `model.opp_chars_summary`;
  its buffer OPP_TEXT_BUF (60h) on the championship page and the pause page.

## Characters on / off: the column "An" of "Fahrer" (1.14-pre22, #41 point 1)

User 2026-12-13 (via the session that split #41 into four): a column *An* per character; with
*Pro Fahrer* on the computer karts take only characters that are on, the player's own too (a
second Moorhuhn), copies fill the grid; at least one stays on; *Pro Fahrer* off changes nothing;
default all on. Later sessions of #41: the *Pro Fahrer* row as presets, six championship lists for
custom *Gegner*, a column *Größe* and a row *Du* (#19).
- **Storage:** rows 28..34 (ROW_CHAR_ON, ON_ROW (0, 1, 1, 1)), dwords CHAR_ON_VALUES right behind
  *Verbessert* in the FIGR entry; marker CHARS_ON_MARK "FGON" in the entry's **last** dword
  (CHARS_BASE + 0xB0), so later rows can follow CHARS_END (0x5C of 0xB4 used; the presets keep 1Ch bytes at +94h, see below). tune_defaults
  sets all on once; chars_add treats every character as on while the marker is missing.
- **Page:** items 0..20 = CHARS_ITEM_ROWS (columns CHARS_COLS: An, Tempo, Verbessert; 7 each),
  21 Zurück; sub_rows of PAGE_CHARS still count ROW_CHAR_TEMPO + item, and `opp_item_map` maps
  rows 9..34 through one table (`opp_item_rows` = OPP_ITEM_ROWS + CHARS_ITEM_ROWS). `char_of`
  (common.py) = item / row offset mod CHARS. Columns at CHARS_X_COLS (-60, 105, 280), names
  right edge 800 - 560: "◀ Nein ▶" (~135 units) touched the names at -540. Headings
  TXT_CHARS_HEADS (855 "An", 848, 849), explanation 856 (three lines at y 400). The values show
  TXT_CHAR_SMART ("Ja" / "Nein"). `chars_keep_one` (tune_step before the store) keeps the last one
  on. For a column *Größe*: names would have to go further left or the values get smaller; the
  widest value is *Tempo*'s "◀ Standard ▶" (~200 units). A row *Du* at y 383 pushes the
  explanation to ~430 (Zurück 526).
- **Race start:** `kart_char` (0x409833) at kart 0 calls `chars_list` (model.char_order: slots
  h..6 that are on, in slot order = the championship's draw, then the humans' slots that are on;
  none on: slots h..6) into km_clist / km_cn; per kart `kart_pick` (model.kart_char) writes
  `km_char[k]` (bytes in `.mod200d`) and ORs km_omask for k >= 1: humans and *Pro Fahrer* off take
  their slot's character (kart_slot), computer karts with it km_clist[(k - h) % km_cn]. Strength and
  kart sheet stay per slot. All on: karts 1..6 as before, kart 7 is the player's character.
- **Readers of km_char:** `opp_car_char` (Tempo / Verbessert per car, also the geo driver),
  `kart_name` (result pages: the name of the slot that has the character + its count among karts
  with a lower number, model.char_group; equals the old group rule without *Pro Fahrer*),
  *Jeder kriegt was* above 8 karts (needed = km_omask, was slots 1..6 minus player 1's),
  `ach_gegner` (*Kopf an Kopf*; it also reads km_size / km_szon for *David gegen Goliath*; the
  old `opp_all200` of tempo200 is gone, 1.14). The line of *Gegner* (`opp_chars_sum`, gone since 1.14-pre181) took
  `opp_chars_mask` = model.opp_chars: the first max(computer karts, non-human on) of the list
  ("Zufall": all); it rewrites km_clist (harmless after the start).
- **Tested 2026-12-13** (`runs/an`, `ai_race.py --chars-on`): 13 karts with 0010101 → `0 2 6 4 2 6
  4 ...`; all on 13 karts → `0 3 1 2 5 4 6 0 3 1 2 5 4`; only Moorhuhn, 5 karts → all 0; mode 3 with
  1000100 → `0 2 | 4 0 4 0 ...`; *Pro Fahrer* off 13 karts → slots 1..6 repeated, mode 3 off →
  slots 2..6 repeated. Careful: ai_race.py keeps the save of the run before (the game saves at the
  race start), so an "off" run needs `--chars-on off`. `classtest.py gegner` checks the page,
  `chars_page_look.py` takes its pictures.

## The list of "Fahrer" (1.14, #41 point 2; reworked 2026-12-13)

The page, the row and the texts said *Figur* / *Figuren* (*character*) up to 1.14-pre221, *Fahrer* (*driver*) since 1.14-pre222 (user
2026-12-24: "ja, fahrer"), as the challenges did already. The code keeps its names (`km_char`, `chars_*`, `figl_*`). In running text
of the notes, "character" is still the one of the game (car+330h).

1.14-pre24..pre40 had the presets in the row *Pro Fahrer* (Aus / Eigene / Gleich schnell / Rivale /
Umgekehrt / Profis). User 2026-12-13: "doch nur mit An/Aus machen und die Figuren page sollte
gleich aufgebaut sein wie die Tuning pages (eine Liste, eine Details-Seite)", with more presets
(size, one character on, combinations, *David gegen Goliath*). **Since 2026-12-19 the list has eight own
slots, *Geändert*, *Standard* and the button *Zufall*; what that changed of the points below is in
"Own slots in the lists of *Fahrer* and *Items*" in [[mhk2-items]]** (the single *Eigene*,
`chars_choose`, `chars_edit`, CHARS_OWN_VALUES and CHARS_OWN2 in use are the state up to 1.14-pre90). Now:

- **Gegner:** *Pro Fahrer* is *Aus* / *An* again (PERCHAR_ROW (0, 1, 1, 0); a row of two values
  toggles on left and right, like *Startplatz*). With *An* the button under it reads
  "Fahrer: <the chosen entry>" (TXT_CHARS_BUTTON_PRESET 914, `chars_preset_text` +
  `item_setstr(OPP_ITEM_CHARS)` in `page_build`) and opens the list.
- **The list (PAGE_FIGL 0x20,** the former PAGE_WORLD, unused): built like the tuning pick page
  (`figl_build` / `figl_update`, payload/chars_list.py). Four columns with orange headings
  (FIGL_X, y FIGL_Y_HEAD 116; *Tempo*, *Größe*, *Fahrer* and, on the right, *Eigene* with the eight own slots and
  *Geändert*), the entries under them (FIGL_ENTRIES: entry, column, y 142 + 24 r), the chosen one green, a description of
  the entry under the cursor below the columns (TXT_FIGL_INFO0, up to three lines at scale 0.7), and the buttons
  *Zufall*, *Bearbeiten*, *Zurück* at y 525. Keys from `figl_nav()` (like `pick_nav`).
  Enter on an entry: `chars_choose`, the click sound, the page anew with the cursor on *Bearbeiten*;
  on *Zufall*: a preset at random (`random_preset`), the cursor on it ([[mhk2-items]] "Built: *Zufall*").
  *Bearbeiten* -> PAGE_CHARS; *Zurück* / menu back -> *Gegner* on the button *Fahrer*. The title
  is "Vorlagen pro Fahrer" (TXT_CHARS_TITLE; "Gegner pro Fahrer" until 2026-12-28), that of the items "Vorlagen pro Item".
- **The details page** is the old *Fahrer* page (An, Tempo, Verbessert, Größe, row *Du*); its
  title is "Fahrer: <the chosen entry>" (TXT_CHARS_TITLE_PRESET 913, item CHARS_ITEM_TITLE, set
  again in `tune_refresh` after each step). Back -> the list with the cursor on *Bearbeiten*.
- **Storage:** CHARS_PRESET_VALUE = CHARS_END (CHARS_BASE + 7Ch, a dword: 0 *Eigene*, k = built-in
  preset k, 1..FIGL_N-1); CHARS_OWN2 = + 80h, 15 bytes (the own *An* 7, *Größe* 7, *Du* 1) next to
  the 14 words of CHARS_OWN_VALUES (+ 94h, own *Tempo* and *Verbessert*). Both in front of FGSZ
  (+ 90h) / FGON. No new marker: an old save is told by PERCHAR_VALUE.
- **The rows always hold what a race uses.** `chars_choose` (model.chars_choose): from *Eigene*
  onto a preset the 29 values (rows ROW_CHAR_TEMPO..ROW_LAST) are kept as the own ones
  (`chars_keep_own`), the preset's 29 values go into the rows (`chars_load`, table
  `chars_presets`, 29 words per preset); preset to preset: the new preset's values; back on
  *Eigene*: the kept ones return (`chars_own_back`). Every preset sets every column now (*An*,
  *Größe* and *Du* too). `chars_edit` (in `tune_step`, model.chars_edit): any value of *Fahrer*
  that changes while a preset is chosen makes the choice *Eigene* with the rows as they are; the
  own values kept before are dropped (as *Geändert* on the tuning page). A press that changes
  nothing (the last character that is on, a size at 200) keeps the preset.
- **Presets** (CHAR_PRESETS in consts/tuning.py: key, column, tempos, smart, on, sizes, *Du*):
  *Gleich schnell*, *Rivale*, *Umgekehrt*, *Profis* (column *Tempo*, values as before, sizes 100,
  all on); *Riesen* (computer karts 400 %, 150 until 1.14-pre400), *Zwerge* (25 %, before 50; a save with one of the two chosen gets the values of now: `lists_defaults_check`, `model.list_again`, `classtest.py oldsave`), *David gegen Goliath* (computer karts
  200 %, *Du* 50: the achievement's sizes; CHARS_DAVID asserts that) (column *Größe*);
  *Schneemänner* (only Schneemann on), *Chaos* (each character its own size and tempo) (column
  *Fahrer*). Every built-in preset has *Verbessert* on for all seven (user 2026-12-13: "all
  presets should be with Verbesserte Gegner"; 1.14-pre49), *Rivale* and the old presets
  included, so an old save with *Rivale* in *Pro Fahrer* now loads it all improved. Names
  TXT_FIGL_NAME0 880..895 (0 = *Eigene*). Since 128e82b (2026-12-29) the table has *Stärke* as its last field (`_STR8`: all *wie Größe*), `CHARS_STD` = 10 is a
  constant, and there are 11 *Goliath* (computer karts 50, *Du* 200), 12 *Rempler* (50 with *Stärke* 200, *Du* 100 with 50), 13 *Hühner-Duell* (only Moorhuhn, Lesshuhn),
  14 *Halb und halb* (Moorhuhn, Moorfrosch, Schneemann, Hank improved, *Tempo* and *Größe* 120, *Stärke* 100; the only one besides *Standard* with karts that are not improved),
  15 *Maus und Elefant* (*Tempo* of *Umgekehrt*, *Größe* 200/170/60/80/100/50/90). Test: `driver_presets.py`.
- **Old saves** (`tune_defaults`, model.chars_convert): PERCHAR_VALUE 2..5 (CHARS_OLD_PRESET0..)
  becomes *An* with preset value - 1 chosen; the rows' *An* and *Größe* go into CHARS_OWN2 (the
  old presets left them to the player), CHARS_OWN_VALUES already held the old *Eigene* tempo and
  smart, then `chars_load` writes the preset. PERCHAR_VALUE >= 6 or < 0 -> *Aus*;
  CHARS_PRESET_VALUE outside 0..FIGL_N-1 -> *Eigene*.
- **Profis:** the achievement needs CHARS_PRESET_VALUE = CHARS_PROS (4) with *Pro Fahrer* on
  (`gegner_ach`, model.ach_pros); an own slot with the same values does not count.
- **Texts:** 857..864 are free (the old row values and lines). 900..908 the line of *Gegner* with a
  preset ("Gleich schnell, Computer-Karts 12", `opp_text`, TXT_OPP_VALUES_PRESET + k - 1;
  *Eigene* keeps the tempo range line). The row's explanation (839) has three lines.
- **Values of the old four** (measurements in [[mhk2-computer-kart-ai]], "Pace per character"):
  Gleich schnell 100/100/150/120/100/180/110 in its rows (closest computed top speed in 150..250
  cc; since 2026-12-13 a race takes km_eqt of chars_equal while it is chosen, per class and
  tuning, and the column shows "Auto"), Rivale Schneemann 200 %
  (all improved since 1.14-pre49), others Standard, Umgekehrt 50/70/170/140/100/200/120 (the race order turned around in
  150 cc), Profis 150 % all improved.
- **Profis and the rubber band:** at *Tempo* >= 100 % `ai_throttle` gives t + (1 - t) * g >= 1, and
  the game caps the throttle at 1, so the rubber band (factor by the distance to the player) and the
  random strength per kart have no effect at all: Profis (150 %) needs no switch of its own.
- **Columns of "Gegner":** OPP_X_NAMES / OPP_X_VALUES (-455 / 162 since 1.14-pre169, for all four tabs) leave room for the longest built-in name in large letters.
- **Tests:** tests/test_per_char.py `FiguresList` (storage, presets, layout and keys, choose, edit,
  old saves, texts); tests/test_gegner_ach.py (Profis needs the preset); `figl_test.py` (the game:
  both pages, keys, Enter, edit -> Eigene, own values kept, the championship line, an old save;
  German and English pictures, `look` for every description); `classtest.py gegner` (the walk
  through the list); `gegner_ach_test.py rival pros`. Pictures of 2026-12-13:
  `sandbox/figlist/` (de, de_look, en).

**Championship highscores of own settings** (#41 point 3, 1.14): a championship whose *Gegner*
settings differ from the stock race (more or fewer karts, Zufall, *Tempo*, per-character *Tempo*
or a character off with *Pro Fahrer*) puts its result into a list of its own per class and
championship; *Startplatz* and *Verbessert* count as stock. One check, `ch_custom`
(payload/highscores.py) with the mirror `model.opp_custom`; point 4 (size per character and *Du*)
adds one condition to each (size != 100 % -> custom). Storage, browser rows and tests:
[[mhk2-engine-classes]], bullet "Championship lists of own *Gegner* settings".

## The start grid of big karts (1.14, #41, 2026-12-30)

`kart_grid_len` (0x4065B9, `model.grid_ways`): two neighbours stand max(3, GRID_ROOM 2.2 x their mean size) units apart, so up to 136 % the game's grid.
Checked with `combos_grid.py` on all 8 tracks, 7 and 50 karts at 100, 300, 400 % and mixed: boxes in each other in 5 of 48 grids (one or two pairs of
50 karts; Burg with 7 at 300 %), no kart moves before the start.

## Column "Größe" and row "Du" of "Fahrer" (1.14, #41 point 4)

User 2026-12-13 (brief of the session that split #41): one size per character (computer karts
and their copies) and a row *Du* for the human karts (both in two-player mode), 50..200 % step 10 (25..400 % since 1.14-pre401, as codes: [[mhk2-kart-parameters]], "25 to 400 %"),
default 100; only with *Pro Fahrer* on and only in races with computer karts; the presets of 1.14-pre24..pre40 never
touched the sizes (the list of 2026-12-13 sets them); a size != 100 makes the championship custom. Physics: [[mhk2-kart-parameters]],
"Kart size".

- **Storage:** rows 35..41 (ROW_CHAR_SIZE, SIZE_ROW (50, 200, 10, 100)) and 42 (ROW_SIZE_DU =
  ROW_LAST) as dwords CHAR_SIZE_VALUES (CHARS_BASE + 5Ch) and SIZE_DU_VALUE (+78h); CHARS_END +7Ch;
  marker CHARS_SIZE_MARK "FGSZ" at CHARS_BASE + 90h (right in front of CHARS_OWN_VALUES);
  CHARS_ROOM now 5 dwords. `tune_defaults` writes 100 to the eight and the marker when it is
  missing. Model: `model.kart_size`, `model.kart_scaled`, `model.kart_steer`, `model.kart_inertia`, `model.kart_camera`, `model.opp_custom(..., sizes)`; tests
  `tests/test_per_char.py` KartSize.
- **Page:** items 0..27 the four columns (CHARS_COLS: An, Tempo, Verbessert, Größe; 7 each), item
  28 (CHARS_ITEM_DU) *Größe* of *Du*, 29 Zurück; 8 name labels (CHARS_NAMES, the 8th "Du",
  TXT_SIZE_DU_NAME 875). `char_of` maps offset 28 to index 7 (the line below the seven). Values as
  plain numbers ("%s: %d", TXT_CHAR_SIZE 872; the explanation says percent): "100 %" ran past the
  right edge. Headings at scale 0.6 (0.7 left 8 units between "Verbessert" and "Größe"), heading
  TXT_CHARS_HEAD_SIZE 871. Columns CHARS_X_COLS (−98, 60, 218, 333), names at −580 (right
  aligned). Explanation at y 428 (TUNE_Y_INFO / TUNE_Y_LIMIT "chars"): TXT_CHAR_SIZE_INFO 873,
  TXT_SIZE_DU_INFO 874 (two lines each). `chars_keep_one` covers only the column *An* (rows
  ROW_CHAR_ON..+6). Since 2026-12-13 `chars_edit` reacts to every column: a size change on
  a preset makes it *Eigene*.
- **Race start:** `kart_char` at kart 0 calls `kart_size_on` (km_szon), then for each kart
  `kart_size_pick` (eax = kart, edx = its character from `kart_pick`) writes `km_size[k]`. The
  Car load runs after it (0x409847), so `kart_scale` and `kart_box` see the size. The reset / rebuild Car loads
  (0x436E70, 0x437080) read the same byte by car+304h.
- **ch_custom:** inside the *Pro Fahrer* branch, with the marker FGSZ: any of the eight sizes != 100
  -> custom. `classtest.py champ` cases *Riese* (Pumpkin 200), *Klein* (*Du* 50), *GrAus* (sizes
  with *Pro Fahrer* off -> stock).
- **Pictures:** `chars_size_look.py` (German; MHK2_GAME=game_en for English).

Tests 2026-12-13: classtest gegner 102 ok and champ ok with the diff in the shared notes; page pictures in German and English (`screenshots/25-characters.png` is the English one).

## The row "Größe" of "Gegner" (1.14, #41, 2026-12-30)

User: "ich glaub, dass wenn pro Gegner aus ist, dass man dann die grösse (aller karts) nicht auswählen kann, sollte dort noch als weitere option existieren."
One size for every kart, the players' too, 25..400 % (SIZE_ROW), default 100, only while *Pro Fahrer* is off; the strength follows the size.

- **Row** ROW_SIZE_ALL (95), last in OPP_ITEM_ROWS (OPP_ROWS 7) and in OPP_HIDDEN_ROWS. It stands before ROW_CHAR_STR, so the checks `>= ROW_CHAR_STR` stay right; the rows behind it moved up by one (ROW_CHAR_STR 96).
- **Saved** at gp+0x2C00 (SIZE_ALL_VALUE, the code of `size_code`) with the marker "SIZA" at gp+0x2C04. Without it 100 %. No field in KART_MEM.
- **`size_all`** (`payload/kart_size.py`, eax = GameParameters -> ecx = the code that counts): 100 with *Pro Fahrer* on, before the walkthrough step of *Pro Fahrer*, without the marker, for a broken value.
  Every reader asks it: `kart_size_on`, `kart_size_pick`, `ch_custom`, `opp_changed`, `erw_opp`. Python: `model.size_all`, `model.opp_custom(size=)`.
- **Zufall** draws 50, 80, 100, 120, 150, 200 %. The race recorder writes `gegner_size` (percent) when the marker is there.
- **Page:** the explanation went to y 410 (379 while the walkthrough hides *Pro Fahrer*), no other row moved. The longest line of the text buffers needed CHAMP_LINE_BUF 0x1A0.
- **Tests:** `kart_size_test.py --all` (the row, with *Fahrer* at 150 % to show that it does not count), `classtest.py gegner champ`, `hidden_rows.py`, `erw_page.py draws`, `combos_save.py`.

## The times of the karts still on the road at the race end (1.14, 2026-12-20, #41)

- **Seen by the user** (video 2026-12-20 16-51-50, 30:42, race 20261220_171855): three karts 1.58 laps back got 3:30.11, 3:34.16 and 3:34.22 against the player's 3:30.05.
- **Cause**, the game's own: fn 0x437920 (called at 0x406E7D when no human kart is in state 2 any more; ecx = the race object, +38h = car numbers in race order) gives each lap a kart has not finished the mean of its finished laps (90 s without one) + random -4..4, the lap it is in too. The distance left and the time gone do not count. While the total is not above the one of the kart in front, it adds random 0..1 s to lap 3. So a kart that was slow at the end comes out before the player and is then pushed just behind it.
- **Fix** `finish_times` (`payload/finish_times.py`, Python `model.finish_times`): T = the longest total of the karts that are through (that one has just come in), its progress car+220h = the line. r = what is left of a kart's lap = line - progress - (2 - laps), not below 0 (a missed start line) and not above 1. D = laps + 1 - r = laps driven. Pace = T / max(D, 1). The lap it is in = T - finished laps + r x pace, each further lap = the pace. Total = 3 T / D, so the order of the distances is the order of the times by itself; a place order that says otherwise (equal progress) gets 0.01 s behind the kart in front (`FINISH_GAP`). The game's random push of 0..1 s was no good there: in a close field of 50 karts one push moved the 30 karts behind it by up to 2.3 s. A finished lap keeps its time. D below 1 counts as 1 in the pace (at most 3 x the winner's mean lap), or a kart that stands still would never arrive.
- **The order first**: the sort of the places (fn 0x438090, every frame just before the estimate) puts karts with state > 2 in their final place (+54h counts them) and the others behind. The estimate set the others to state 4, so their final places came a frame later, and the times of two karts side by side could be the wrong way round (3 pairs of 200 places in the first championship test). `finish_times` sets the states and calls the sort itself before it works out the times. That alone was not enough: the karts drive on until the result page, and at the start line the message "start" (0x4306D8) writes the real time over the lap while car+264h < 3. So `finish_times` sets car+264h = 3 for them too.
- **The order of the karts through** (follow-up, user's video 2026-12-20 22-10-15, race 20261220_221455_c5_t6, Burg, 50 karts): 14. the player 2:59.94, 15. Moorhuhn 8 (kart 49) 2:59.93. Both crossed in the same frame (recorder: kart 49 lap 3 at 179.9494, the player's progress 3.9563 ahead of its 3.9558, so the sort put the player first). Cause: the lap code (0x4306E3) stores each lap cut to hundredths (×100, _ftol, ×0.01), and the total is the sum of the three, so it can lose up to 0.03 s; two karts in the same frame (or the next, 0.01 s later at 100 FPS) can be 0.01..0.02 s the wrong way round. The sort keeps the karts through in the order they crossed (+38h[0..+54h) is never sorted again; +48h is written from it each frame), so a swap there stays. Fix `emit_finish_order` (in `finish_times`, after the sort, before the estimates; Python `model.finish_order`): over the karts with laps ≥ 3 at the head of the order, a computer kart FINISH_SLACK (0.005) or more below the one in front gets the difference + FINISH_LIFT (0.001) on lap 3 (so the same shown time); a human kart (byte car+308h) keeps its laps and swaps forward past each kart with a longer total. Then the sort again for +48h. Tested (`finish_test.py live --force`, Burg, 50 karts, tuning class; build 1.14-pre129): two players, a computer kart put through just after player 1 with 0.05 s less got player 1's 4:15.01 (place 6, behind it); one put through just before player 1 with a time 7 s longer fell behind player 1 (player 1 moved up, its laps unchanged); one player, nothing forced: 0 errors, the estimates within 0.02 s of the model. The player's time is never changed, so the highscores stay as measured; a player may get a place more than the HUD showed at the line; one less only when the other player, with a shorter time, moves past it.
- The line must come from the kart that came in last: with two players the first one drives on, and its progress starts again without a wrap counted (3.14 instead of 3.99 on track 4).
- **Who reads the times**: the result page, `km_time` / `km_tot` (the standings' second key after the points) and the save's last-race block. The places and points come from the race order, the highscores take the players' own times, which do not change.
- **Measured** (`finish_test.py`): 
  - `pace` (player 1 stands on the grid, the others drive to the end; 25 karts): estimate minus the time really reached, for the karts not through when the 1st, 6th and 12th kart is: median of the absolute error 0.8 to 2.0 s, the game's 2.8 to 10.9 s; median error -0.3 to +1.6 s against +2.6 to +10.9 s (150 cc track 0, 250 cc track 2, Formel 1 at 200 % on Sumpf).
  - `live`, every kart against the model within 0.05 s, the order right: 7 karts (track 0), 50 karts (Sumpf, two of them held on the grid: 0 laps, 12:17 and 12:26 at 3:04.81), two players and 10 karts, the user's setting with three karts held on the grid (10:09 to 10:13 at 2:33.52). The old build in the same 50-kart race gave the two on the grid 4:34.
  - Championship of four races with 50 karts (`karts_champ.py`, last build): 0 problems in the grid, places, points, total times, result pages and trophy page. On the 200 places no estimated time is before the one in front; one pair of karts that were through before the player differs by 0.01 s (they crossed the line in the same frame, the game rounds each lap). A championship of two players and a challenge (`e2e_race.py`): 0 problems. Two karts got times over 1.5 x the winner's; both were really about a lap or more back (progress 2.92 and 1.03).

## Column "Stärke" of "Fahrer" (1.14, #41)

- **Storage:** no new field. The dword (word in a slot) of *Größe* holds the size in its low byte and n in the next: 0 *wie Größe*, 1..16 = (n + 4) x 10 % (`char_size_pack`, `char_size_split`). So old saves, own slots, presets, `figl_match` and `ch_custom` needed no change; a number equal to the size still makes the championship an own one.
- **Rows:** ROW_CHAR_STR 96..102, ROW_STR_DU 103; ROW_ITEMX0 104, ROW_OPPX0 111, ROW_CHARSX0 118 (past 7Fh: compares need imm32). `size_join` keeps the other half of the dword on a step.
- **Page:** items 0..6 An, 7..13 Tempo, 14..20 Verbessert, 21..27 Größe, 28 Du, 29..35 Stärke, 36 Du (CHARS_ITEM_STR_DU), buttons from CHARS_ITEM_SAVE = 37. Names at scale 0.8, values at 0.7 with two `<marker>`, CHARS_X_COLS. The arrows of *wie Größe* are the widest cell: 673 of 688 pixels.
- The explanations of the column and of *Du* say that 100 % is the character's own weight in the original game (user 2026-12-23, asked whether the values are absolute: "Ja, ergänzen"); three lines each, the room there is above the buttons.
- `kart_size_pick` fills `km_size` and `km_str`; `changes_chars` names it on *Erweitert*. *Zufall* picks built-in presets, so it never sets one. The achievement David looks at the sizes only.
- The page reads the text of *An* by its value: 21 there (an old test did that) ran into a text with %s and crashed the game. The game itself stores only 0 and 1.
- `kart_size_test.py` takes the address of `.mod200d` from the build since 2026-12-21 (it had an old one and failed with 50 karts).

## Open points of the combination tests (2026-12-21, not fixed)

1. **Karts fall into the void for up to 15 s.** Older than these four features (b8ed893 does the same). Sumpf, tuning class with
   *Maximale Energie*, 50 karts, *Größe* 50 %: 27 falls in two races of 45 s (a kart jumps out of the track's world at about 100
   units/s, then falls with much *Anpressdruck* at up to 1,700 units/s down to y -9,000 until the game sets it back). With *Größe* 200 % none.
   Repeat: `combos_jump.py <build> <out> 2 --karts 50 --size 50 --str 0 --secs 45 --preset "Maximale Energie"` (the lines "fast:"). Idea: set a kart
   back once it is far below the track's lowest point (some 60 units). Design choice: how far, and whether challenges and records keep the game's rule.
2. At 100 % the plane under Sumpf still ends 1 of 10 falls early, as in the original (6 of 55 falls in a race of 50 karts).
3. **With many karts, a few do not start exactly on their place of the grid.** Older than these four features (b8ed893 does the same). Two cases:
   - *Glatteis* on Insel's hill, 31 karts at 100 %: during the countdown the karts slide back into each other (nearest pair 1.4 units at the start instead of 3.6).
     `PRESET=Glatteis combos_grid.py <build> <out> 2:31:100`.
   - Winter, 31 karts of different *Größe*: the karts of grid places 8, 16 and 23 (in and before the bend) stand 0.6 to 5.7 units off, the more the larger they
     are; *Stärke* makes no difference (190/190 and 190/50 alike). `combos_grid.py <build> <out> 1:31:100 1:31:50,80,130,160,50,70,190 1:31:190`.
   Effect: neighbours swap places in the first moment; the order of the grid itself (`km_order`) is right. No crash. Not traced further.
4. `combos_side.py` at 60 units/s says FAIL "height" (over 6 units up) for 50:200 against 200:50 (9.1), and for two stock karts too (6.5): the limit of the tool is too low for that speed.
5. **Burg, 400 %, 50 karts: 1 of 21 falls ended 0.30 s early** (4.18 s instead of 4.48; `combos_early.py <build> <out> 2,6 --secs 50`): cause unknown, seen once.

## The number of laps (1.14, #41; user 2026-12-22: "den reset tab nach Strecke umbenennen und als 1. punkt die Rundenzahl mit werten 1-5 erlauben", later "rundenzahl 4 und 5 nur einbauen, falls möglich")

`ROW_LAPS`, the first row of the tab *Strecke* (until 1.14-pre207 *Reset*; the names `PAGE_RESET`, `TAB_RESET` stay), `LAPS_VALUE` (gp+2D8Ch), 1 to 5, default 3.
- The counter is virtual (`payload/laps.py`): CAR_LAPS starts at 3 - N (`km_lap0`, set by `laps_on` at the race start, written by `lap_prog`
  while the phase is below 2) and the race ends at the game's 3. So all of the game's own tests stay (0x406B5A, the lap timer 0x432604,
  the HUD feed 0x4382C0, the sort). A new reader of CAR_LAPS subtracts `km_lap0` when it wants the lap of the race; "the last lap" is always 2.
- 4 and 5 laps: the only write to a slot by the counter is 0x430702 (`fstp [car+258h+4*laps]`); below 0 it would hit the best lap (+254h) and the
  lap timer (+250h). `lap_store` adds those laps to slot 0, so the three slots always add up; `km_lapx` keeps each for the result overlay.
- `laps_lines` writes the overlay for N other than 3 (one player: `ch_result`; two: hook 0x422BE5); four and five laps at scale 0.8.
- `finish_times`: laps driven = counter + 1 - lap0 - r. `model.finish_times(karts, race_laps)`.
- Achievements: see the wins below. Aufholjagd: at least two laps (user, 2026-12-23; with one, the start of the last lap is the grid). Erzfeind and Geschenkesammler: every lap of the race, 1 to 5 (since 1.14-pre262; before, of at least three). Never add `km_lap0` to `BOX_OK`:
  `BOX_FAIL` (80000000h) plus a negative number is a large positive one (found by `laps_ach.py`).
- The save's marker is `RSE2` now; `RSET` keeps its resets and gets 3 laps; a value outside 1..5 becomes 3 (`tune_defaults`).
- The game's progress at the line is N + 0.02 .. 0.98 by track, and the counter goes on to 4 after the finish: both as in the game.
- **Wins with 1 or 2 laps count for achievements** (user 2026-12-23: "in der regel machen es 1/2 runden nicht unbedingt einfacher zu gewinnen, vor allem wenn man als letzter startet"; until pre209 they did not). Since 1.14-pre262 *Perfektes Rennen*,
  *Geschenkesammler* and *Erzfeind* count from one lap too (user 2026-12-26: "1-2 runden soll auch zählen für achievements"; before, they needed at least three).
  Still tied to the laps: *Aufholjagd* (at least two) and *Hundert gegen 49* (stock settings, so three).
- Tests: `tests/test_laps.py`, `laps_race.py` (races: clock against slots, overlay, order), `laps_ach.py`, `finish_test.py --laps`.

## The three resets (1.14, #41; user 2026-12-22: "herunterfallen setting aufsplitten in wasser, strecke reset und manueller reset? der reset insg. nicht mehr in tuning?", then "Tab Gegner")

Three rows on the tab *Strecke* below *Runden* (PAGE_RESET 2Fh; the tab was called *Reset* until 1.14-pre207, `TAB_RESET`; until 1.14-pre168 at the end of *Gegner*;
user 2026-12-22: "können die reset zeiten ein eigenes tab sein?"), in every class, in tenths of a second (step 5, up to 100 = 10 s): `ROW_FALL`
(-5 *Standard* = the game's 1.1 to 1.4 s, 0 *sofort*), `ROW_BORDER`, `ROW_KEY` (0 *sofort* = the game).
- Storage: `RESET_VALUES` = 1.9's `OWN_OPP`, three dwords, marker `RSE2` (until 1.14-pre207 `RSET`, without the laps) in the marker's place (before: `FALL`, `OPPS`).
  `tune_defaults` moves an old `FALL` value (`FALL_OLD`): `model.fall_convert`, nearest half second of % x 1.25 s, 100 % = *Standard*.
- They open with `TOUR_CHARS` (`opp_hidden`). A changed one makes the championship one of own settings (`reset_custom`,
  also `ch_opp_stock` of the achievement). *Zufall* on the tab *Strecke* draws them (`ERW_DRAWS`).
- Race: `reset_on` (from `items_on`) writes `km_reset` (floats in s; fall below 0 = the game's) in modes 1 and 3 only, so time
  trials, duels and challenges have the game's. `fall_t` / `fall_own` take the time by km_fall's kind (`FALL_BORDER` 4, `FALL_KEY` 5).
- Border: with a wait, `border_drop` turns surface kind 4 into 3, so the kart drops as in water. During a drop the border does nothing then.
- Key: `key_reset` in place of the test before "respawn car" (0x43B007; reached in every frame the key is down). With a wait
  `key_fall` starts the drop. Nothing in the animations `KEY_BUSY`. A key held on from its drop does not start the next
  (`km_key`, `KEY_HELD_S`): without that, holding the key repeated the drop after every set-back (found by `resets_race.py`).
- Not changed: the game's helper (wrong way, reset plane) and the stuck check of computer karts, both at once. In the tests they look
  like a set-back without a drop, 1 to 5 s after the kart was set down.
- Championship page: on the line of *Gegner*, behind it "Reset: Wasser 2 s" (`TXT_ERW_PART_RESET`; a fourth line has no room under
  the tracks). Pause page: a line *Reset* below *Gegner*, only when one is changed
  (`resets_text`).
- Measured 2026-12-22: key 0.5 / 1.5 / 3 s: 0.52 / 1.50 / 3.00 s (two players too); border 0.5 / 2 s: 0.50 / 1.98 s; water 0.5 / 2 / 5 s: 0.50 / 1.98 / as set;
  time trial with 5 s set: 1.27 s (the game's 1.28).
- `combos_phantom.py` says FAIL on Insel since a time trial's falls are 1.27 s, not 5 s: too few samples in the falls for its 99 % limit
  (3.9 units; the build before the split: 6.8). Median 0.00, lag 0.0000 s: the replay is right.
- Tests: `tests/test_fall.py`; `resets_look.py` (page, old values, walkthrough), `resets_race.py` (key, border), `combos_fall.py`,
  `fall_hit_test.py`, `hit_fall_test.py` (water, with hits; Insel and Sumpf have the places, Ägypten has none a kart comes near).
- Two things ended a fall early (both fixed 2026-12-21): an X-Feld's brake that ran at the fall (its timer set the kart back after
  1.00 s at any value, 0 % too), and on Sumpf the plane at y 0.80 under the whole track (collision_border): the velocities are
  zeroed in every frame, but a kart in the water still sinks (0.5 units in 2.5 s), and touching the plane is an instant reset. At 400 %
  9 of 88 falls in two races of 50 karts ended after 0.02 to 3.75 s; with `border_drop` 1 of 144, 0.16 s early (`combos_early.py`).
- An item that hits a kart during its fall: the later end counts (user, 2026-12-21: "Longer time wins"), see "A hit during a fall" in
  [[mhk2-items]].
- **Every way back to the road** (read in the code 2026-12-22):
  - Water, depth: surface kind 3 -> FALL_STORE 0x431B97, animation 15, 1.1 to 1.4 s, then "reset car" (0x42E0FB). *Wasser / Abgrund*.
  - The border of the track: surface kind 4 -> "reset car" at once (0x431B51, `border_drop`).
  - The reset key: input "respawn" (0x5982B4), read at 0x43AF6B -> "respawn car" (0x43B016), at once; its own handler at 0x430C4E.
  - The game's helper: car+5Ch, fn 0x438560 (read, not measured): 1.5 s of a condition that looks like "against the way", or a position out of range -> "reset car"; 0x43A7BF probably asks it for
    a kart that hardly moves with the throttle down.
  - The last three take 0 s in the game, so a % of the game's time says nothing for them: the rows are in seconds.
