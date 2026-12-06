---
name: mhk2-more-opponents
description: "Issue #16, more than six computer karts: where the game fixes the field at 7 karts (arrays of 7 in the game parameters and GameMK2), what is already dynamic (the car list, the ranking), the test builds with --karts N (the game's physics holds 50 karts, the chosen limit; FPS 200 at 25 karts, 179 at 49), the hooks they need, and how duplicated karts could look different (the game's own per-kart texture swap, extra textures in an added archive, hats as extra geometry)"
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

**Test builds: `patch_200cc.py --karts N`** (2026-12-06, user: "Yes, build it"). N from 8 to
KARTS_MAX = 50 (the physics world's vehicle pool, below; user 2026-12-06: "keep it at 50, it's
enough"); 7 (the default) builds the same bytes as before (`build_identical.py`). Code:
`payload/karts.py` (emitted only with --karts, in front of the data), `more_karts_sites()` in
`sites.py`, `model.kart_slot`, `tests/test_karts.py`. What it changes:
- Race start 0x409443: N karts. `kart_slot`: kart number k >= 7 drives as slot
  h + (k - h) % (7 - h), h = human players (GameMK2+3Ch, kept in KART_HUMANS at the race start):
  with one player karts 7..12 copy slots 1..6, 13..18 again. A copy takes its slot's character
  (0x409833, `kart_char`), strength (0x43A488 / 0x43A5A6, `kart_strength`) and kart sheet
  (0x42FF65, `kart_sheet`: CART_sheet2..7 exist, no more). car+304h stays the unique kart number
  (the game names its objects "car %d", "car anim %d", "car powerup %d" by it).
- GameMK2's planners [7] at +E8h moved to `km_planners`, in a writable section of its own behind
  the code (`.mod200d`, 4 KB, only in --karts builds; labels `km_*` from KART_MEM, set in
  `build_payload`; patch_200cc.py prints the address for E2E_PLANNERS, 0x8CF000 now): all 11 sites
  (`pl_*` routines; init 0x4092EA, exit 0x40399E / 0x4039A4, update loop 0x406F8C / 0x406FB6,
  setup 0x40977A / 0x40979D / 0x409815, the takeover at the finish 0x406C9F..0x406D3C).
- The players' input object ([0x5E8528], 0xF0 bytes) has a byte per kart at +48h and strings
  from +4Ch: 0x431F89 wrote it for every kart (`kart_flag`: only for numbers 0..6).
- **The championship grid** (fn 0x4061E0, 0x40650D) takes the kart of place i from
  GameParameters+1FCh [7] (the order of the standings); place 7 read the strength array and the
  game closed without a word (found with `kart_veh`, below). `kart_grid`: places 7 and up get
  the copies in the order of their numbers, behind the game's 7.
- Championship end (0x40760B, `kart_ranks`): GameParameters+1A8h [7] gets the karts of the race
  in their order, copies left out, so the result and standings pages, the points and the sort
  (fn 0x421220, which adds the points by kart number) stay the game's 7. Copies score nothing.
- The patch's own per-kart code already skips races of more than 8 karts: *Platz da!*
  (RAM_T / RAM_ANIM, `st_race_kart`) and the hit masks (RT_HITMASK / RT_LAPMASK, `pu_hit_index`):
  those achievements cannot be earned there. The geo driver maps kart numbers above 6 to set 0
  (with *Verbesserte Gegner* N >= 1 the copies drive the learned way).
- Test aid `kart_veh`: a vectored exception handler (AddVectoredExceptionHandler through
  GetProcAddress, installed at the first race start) writes the first 6 system exceptions to
  log.txt ("KARTS exception <code> at <eip> addr ... esp", then 16 stack dwords). The game has no
  crash report of its own and Windows logged none. Keep it out of a release.
- Tools: `karts_mem.py <exe name>` (read only: every car's physics object and its world in a
  running race), `karts_world.py <exe name>` (read only: RwPhysics during the load),
  `karts_probe.py <out> <ai_race.py args>` (watches the load, pictures of its own game
  window at 1, 4, 10 s after the load, found by exe name; `harness.shot` copies the screen and
  caught other windows, never use it for this), `karts_summary.py <csv>` (per kart: laps driven,
  speeds, put-backs, FPS). `e2e_race.py` with `E2E_PLANNERS=<address the build prints>` for these builds (its
  takeover writes the planner slot). `build_check.sh <name> --karts N` checks such a build.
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
  moved on Ägypten (2 of 36, 1 of 48; full throttle, speed 0): probably stuck behind the start.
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
  - Not found from these: the replay channels (a map by name, 0x43E0A0), our planner array and
    the grid room are not limits.
- FPS with more karts (with the removed pool change; Moorhuhn X, 150 cc, 30 s): 61 karts 138 FPS (a test game was still
  closing), 85 karts 107, 98 karts 92; at least 140 FPS up to about 60 karts. Pictures:
  `runs/karts/sweep2/e98`.
- Open for a real feature: own memory for the planners; the result page with all karts (now the
  game's 7 only) and points for copies; the player's grid place (stock: last; now 7th with the
  copies behind); a setting for N; names ("Schneemann 2") and per-copy *Gegner* values; themes.
