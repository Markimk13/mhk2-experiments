---
name: mhk2-items
description: The items (power-ups) of Moorhuhn Kart 2 for issue #43: every value behind them (karts.txt [PowerUpInfo] in GameSettings, immediates, shared .rdata constants), the item box respawn (3 s), the item draw, the hit times per kind, the element objects (sizes, fields, how long they stay), where placed items are kept, where a per-instance "special" flag fits, what the patch already changes there, and the plan for the page *Items*.
---

Research of 2026-12-14 (#43 point 1) on the original V1.0 exe and build 1.14-pre (HEAD f38605a).
Item numbers (car+270h held, car+274h active, jump table 0x42D534 of ActivatePowerUp 0x42D320):
0 Lenkrakete, 1 Glibberkugel, 2 Blaulicht, 3 Schutzschild, 4 Wurfloch, 5 Fakebox, 6 X-Feld,
7 Turbodose. Earlier findings: [[mhk2-menu-extras]] (power-up hits, #42 faster items, Wurfloch),
[[mhk2-kart-parameters]] (item reach by kart size), [[mhk2-powerups-and-class-factors]] (the
two speed power-ups), [[mhk2-more-opponents]] (the draw by place with 50 karts).

## GameSettings [PowerUpInfo]

`karts.txt` (in mhk2-00.dat), block `[PowerUpInfo] "power up"`, read into the GameSettings
singleton [0x5E8588] (accessor fn 0x40B7B0, no argument, returns GS). Every value has exactly
the readers in the table (all 25 calls of 0x40B7B0 checked); nothing else reads them, so a
patch can write GS once per race (race start) and every reader follows.

| GS+ | karts.txt name | value | read at | use |
| --- | --- | --- | --- | --- |
| 24h | respawn delay | 3.0 | 0x45889D (box update, the take) | box timer +6Ch = it |
| 28h | homing missile speed | 70 | 0x457970 | rocket+78h (patch: × ITEM_K at 0x457CF4, × *Tempo* since 1.14-pre220) |
| 2Ch | homing missile arm delay | 2.0 | 0x457982 | rocket+80h (patch: / ITEM_K, / *Tempo*; see "the Lenkrakete's Tempo and size") |
| 30h | homing missile life time | 15 | 0x457990 | rocket+84h, the rocket ends at 0 |
| 34h | homing missile activation distance | 100 | 0x457BFF | × 1 / path length: a target within 100 units ahead / behind on the path sets the direction rocket+7Ch |
| 38h | homing missile lock distance | 20 | 0x457E28 | lock rocket+6Ch onto a car within 20 units |
| 3Ch | homing missile locked speed | 90 | 0x457E8D | speed once locked |
| 40h | glibber ball move time | 5.0 | 0x4571D7, 0x457255 | damping × 0.95 per frame while age < 5 s; at 5 + 3 s its physics link +54h is dropped |
| 44h | glibber ball timeout | 20 | 0x457293 | deleted at age 20 s |
| 48h | blue light time | 8.0 | 0x42D3B8 | car+278h at activation |
| 4Ch | blue light accel factor | 2.5 | 0x43386B | vehicle+268h every frame |
| 50h | blue light max. speed factor | 1.1 | 0x433879 | vehicle+26Ch every frame |
| 54h | shield time | 15 | 0x42D409, **0x433602** | car+278h at activation; 0x433602: the shield's grow-in uses GS+54h − car+278h (time since the start) |
| 58h | black hole throwingTimer | 5.0 | 0x455A89 | hole+4Ch at creation: the longest flight |
| 5Ch | black hole gravity | 40 | 0x4557DD | flight |
| 60h | black hole size | 2.5 | 0x4556C5, 0x455848, 0x45586A, 0x455879 | the hole's look only: +5Ch grows by 10/s up to it, written to the model's +54h; the last 0.25 s of closing shrink it |
| 64h | turbo can time | 5.0 | 0x42D4BF | car+278h at activation |
| 68h | turbo can accel factor | 5.0 | 0x43346C | vehicle+268h every frame |
| 6Ch | turbo can max. speed factor | 1.15 | 0x43347D | vehicle+26Ch every frame |

The vehicle is [car+44h]. Car update 0x4332A1 sets vehicle+268h / +26Ch to 1.0 every frame (1.5 /
1.1 while car+29Ch = 11, the turbo start), then the active power-up's pair. +268h multiplies the
drive torque (0x43F7F4) and the traction limit (0x43FAFF), +26Ch divides the engine speed
(0x43F7A1), see [[mhk2-powerups-and-class-factors]]. The Turbodose only pushes above 15 units/s
(car+27Ch).

## Item box respawn

Box update 0x4586D0 (PowerUpElement, vtable 0x59B41C, object 70h bytes, ctor 0x4589A0 from the
allocator at 0x458C36): +68h 1 = there; when a car (any car, whatever it holds; not while
car+2ACh) comes within 1.0 (0x45882A, the shared float 1.0 at 0x595EA0) it sends "powerup" to
the race with the kart index (0x463BA0 at 0x458893), then **+6Ch = GS+24h (3.0 s) at
0x45889D**, +68h = 0. While +68h is 0, +6Ch −= dt each frame; at ≤ 0 "PU_respawn" and +68h = 1.
One value for all boxes and tracks, in seconds of race time (dt), so the same at 60 and 200 FPS.
The patch's `box_take` already sits on 0x45889D (BOX_TAKE, the 10 bytes `mov ecx,[eax+24h]; mov
[edi+6Ch],ecx; mov byte [edi+68h],0`, payload/powerups.py), so an own respawn time is one store
there. Measured: see "Measured".

## The item draw

The race's message handler fn 0x437BE0 (ebx = the race state; [ebx+0Ch] the car list, [ebx+44h]
the places by kart index) on "powerup" (kart index = 2nd arg): `rand(100)` (0x4922D0 = rand() %
n) < 7 × place + 29 → one of {2 Blaulicht, 7 Turbodose, 0 Lenkrakete, 1 Glibberkugel} (rand(4)),
else one of {5 Fakebox, 3 Schutzschild, 6 X-Feld, 4 Wurfloch}; stores car+270h at 0x437CDA
(overwrites a held item). Both sets are dwords on the stack (immediates 0x437C6B..0x437CA3), the
29 and 7 are immediates (0x437CAB `add esi,1Dh`, `imul esi,esi,7`). Place 0 (first): 29 %
attack set; place 6 (seventh): 71 %. The patch's `kart_item` (KARTS, 0x437C61) scales the place
to 0..6 for n ≠ 7 karts (`model.item_place`). Players and computer karts go through the same
draw. **Where own shares go:** one hook over 0x437C61..0x437CDA (the place read, the two sets,
both rand calls; `kart_item` is in it already): with own shares a weighted draw over the 8 items
(rand(sum of shares), a table of 8 shares), else the stock draw with `kart_item`; the special
draw (rand(100) < special %) right there, into a per-kart byte.

The computer karts fire a held item when rand(800) == 0 per frame (0x43A5E5, see
[[mhk2-computer-kart-ai]]); the item they fire is whatever the draw gave them.

## The hit

All five hit messages end in the car's message handler (in fn 0x4305F0, esi = car+2Ch, so
[esi+X] = car+2Ch+X): refused while car+274h is 2 (Blaulicht) or 3 (shield) or car+29Ch is 20
(respawn, **also the start animation of the first 0..3 s of a race**); a refused hit still uses
the item up. Otherwise each kind stores a hit time into **car+268h** (an immediate, 10 bytes
`C7 86 3C 02 00 00 <float>`):

| Kind | store | car+268h | animation | what the time does |
| --- | --- | --- | --- | --- |
| Fakebox | 0x431161 | 1.0 | 24 (spin, 0x43118C) | velocities zeroed |
| Lenkrakete | 0x431391 | 1.0 | 24 (0x4313BC) | velocities zeroed |
| Glibberkugel | 0x4315B5 | 1.0 | 24 (0x4315E0) | velocities zeroed |
| X-Feld | 0x4316E9 | 2.0 | none ("PXF_scratch"), car+26Ch = 1 (0x4316F3) | both velocity vectors × 0.96 per frame (0x431CFA..0x431DC4, f64 0x5983A0: per frame, so stronger at 200 FPS) |
| Wurfloch | 0x43181A | 1.0 | 15 (drop, 0x431879) | velocities zeroed |

The car update (0x431C13..0x431E7A) counts car+268h down while it is > 0 or the animation is 15
/ 24: with car+26Ch it damps × 0.96, else it holds the velocities at 0 (and car+35Ch = 0.2);
at 0 it zeroes them once more. While the animation is 24 the car update also skips its drive
part (0x432D3C: 24, 20 or phase 5 → 0x432EE7), so a spun kart cannot drive until the spin
animation ends (fn 0x42D6C0 skips its chooser while the model still plays). The falling-off drop
(0x431B97) uses the same car+268h = 1.0 with animation 15.

**What ends a hit** is the animation, not car+268h (2026-12-18): at its end (the calls of the step fn
0x42C120 at 0x42E1B1 for 24 and 0x42E0EC for 15, the latter with dt x 1.25) the game posts "reset
car": the kart is set back on the track 1.64 units above the road, animation 20, falls for 0.42 s and
drives (faster than 5 u/s about 0.7 s after the reset). Only the X-Feld's hit ends with car+268h
(then the same reset). Seconds from the hit to the reset, per character 0 (Moorhuhn) .. 6, from the
model's length `[[[model+9Ch]+8 x animation]+0Ch]`:

| Hit | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Lenkrakete, Glibberkugel, Fakebox (24) | 3.0 | 3.0 | 2.8 | 2.8 | 1.8 | 2.0 | 2.8 |
| Wurfloch (15, its length / 1.25) | 1.28 | 1.28 | 1.12 | 1.28 | 1.44 | 1.28 | 1.12 |
| X-Feld (car+268h) | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 |

Animation 24: flight 0..0.5 s, from about 0.7 s the burned driver sits on the road. 15: nothing is
left to see from 1.22 s on (Moorhuhn). The game's own oddities: a kart hit in a jump hangs in the air
for the whole hit (the velocities are zeroed in every frame); a hit during an X-Feld's brake ends
after 1.0 s, because car+26Ch is still set and the timer then decides; a computer kart that faces the
wrong way for 1.5 s is set back even during a hit (0x438807..0x43883A).

## The elements

Created by fn 0x4022C0 (the world's message handler: "create homing missile" etc., esi = the
car) through the class factory fn 0x40E7D0 (ecx = the world), which pushes the new element into
the world's element vector at [world+44h] with fn 0x413370 (std::vector push_back; full → grow
through 0x4044B0). Deleted by the message "delete game element" (0x463BA0 to [0x401780()+4]).

| Item | class, vtable | size (allocator) | update (vfunc +30h) | hit test | stays |
| --- | --- | --- | --- | --- | --- |
| Lenkrakete | HomingMissile 0x59B324 | 8Ch (`68 8C 00 00 00` at 0x458216) | 0x457B30 | 2.0 to its locked car (0x457F43, y × 0.25; since 1.14-pre220 more or less with *Reichweite*) | life GS+30h 15 s, or until it reaches its point |
| Glibberkugel | GlibberBall 0x59B2BC | 5Ch (`6A 5C` at 0x457756) | 0x457160 | 1.3 (0x457466, y × 0.25) | GS+44h 20 s, or a hit |
| Wurfloch | BlackHole 0x59AFBC | 6Ch (`6A 6C` at 0x455BB6) | 0x4555B0 | 1.6 (0x45594B, f64 0x59AFA0, only reader) | until hit; then closes 2 s (+48h = 2.0, shrinks the last 0.25 s) and is deleted. Lands on a slope (normal y < 0.85, f64 0x59AFA8): +4Ch = −99, not armed, deleted after +48h |
| Fakebox | FakePowerUp 0x59B0A4 | 54h (`6A 54` at 0x456786) | 0x456220 | 1.0 (0x456357, shared 0x595EA0) | until hit (deleted at 0x4563E0) |
| X-Feld | XField 0x59B704 | 50h (`6A 50` at 0x45C776) | 0x45C320 | 2.0 (0x45C409, shared f32 0x597310, 20+ readers) | until hit (deleted at 0x45C4AF; "PXF_dissolve" if the car was shielded) |

Fields seen: +10h position, +44h armed (byte; the Wurfloch on landing), Wurfloch +48h close
timer, +4Ch flight timer (GS+58h), +50h velocity, +5Ch size, +60h model, +68h sound flag;
Glibberkugel +48h age, +50h / +54h physics, +58h sound flag; X-Feld +48h its model, +4Ch sound
flag; Fakebox +50h sound flag; rocket +6Ch locked car, +78h speed, +7Ch direction, +80h arm,
+84h life. The patch's `item_len_*` hooks (kart size) sit on all five hit tests and on the box.

Drop places (0x4022C0, car-local): Fakebox (−2, 0, 0) and X-Feld (−3, −0.2, 0), both put on the
ground by a ray 15 down (0x402000 / 0x4923C0); Wurfloch thrown (HOLE_THROW, 10, 0) + the car's
velocity (patch `hole_vel`) or dropped (0, −10, 0) at (−3, 0.5, 0); Glibberkugel (±80, 1, 0)
(patch × ITEM_K), rear at (−3, 1, 0).

### Placed items: where, how many

No fixed array: every element is in the world's std::vector, which grows. Fakebox, X-Feld and
Wurfloch have no timer once they lie: they stay until a kart drives into them, for the whole
race. Each one costs an update per frame with a loop over all cars (distance test), so 500
items × 50 karts = 25 000 tests a frame: no problem. The one table with a limit that a moving
element uses is the physics world's table of active objects (#16, PHYS_OBJECTS = 100 since
1.14): the Glibberkugel takes a slot while it moves. Measured with many placed items: see
"Measured". The patch's PU_TAB (12 entries, an entry is free again after PU_AGE 40 s) only
serves the achievements: with many items the old entries are reused (a full table: the oldest), nothing breaks.
With 50 karts (point 4, `items_life.py many` / `flood`): see "Built: *Liegezeit*".

## What has a value in the game (the issue's settings)

| Setting | Lenkrakete | Glibberkugel | Wurfloch | Fakebox | X-Feld | Blaulicht | Schutzschild | Turbodose |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| *Größe* | – | hit 1.3 (look: none) | hit 1.6 + look GS+60h 2.5 | hit 1.0 (look: none) | hit 2.0 (look: none) | – | – | – |
| *Dauer* | – | – | – | – | – | GS+48h 8 s | GS+54h 15 s | GS+64h 5 s |
| *Schub* | – | – | – | – | – | GS+4Ch 2.5, GS+50h 1.1 | – | GS+68h 5.0, GS+6Ch 1.15 |
| *Treffer* | 1.0 s hold (0x431391) + spin 3 s | 1.0 s (0x4315B5) + spin 3 s | 1.0 s hold (0x43181A) + drop anim | 1.0 s (0x431161) + spin 3 s | 2.0 s × 0.96 per frame (0x4316E9) | – | – | – |
| *Reichweite* | GS+30h life 15 s, GS+34h search 100 | GS+40h move time 5 s (speed 80 × ITEM_K) | forward push HOLE_THROW (patch) | – | – | – | – | – |
| *Liegezeit* | – | GS+44h 20 s | none (until hit) | none | none | – | – | – |

- **No value in the game:** *Liegezeit* of Wurfloch, Fakebox, X-Feld (they stay until hit: *Liegezeit* can only be
  shorter times and *Nie* = stock); the look of Fakebox, X-Feld and Glibberkugel (only their hit
  radius has a value; growing the model needs RwFrameScale on the element's frame every frame,
  as the kart size does for karts).
- The Glibberkugel has a *Liegezeit* (20 s) the issue does not list.
- *Treffer* has a value per kind (car+268h, above), but for the three spinning items the spin
  animation (3 s, no drive) is longer than the 1 s hold: scaling the hold alone changes their
  stop only above 3 s. A *Treffer* factor for them = hold × f and the spin kept (f ≤ 3 changes
  nothing visible) unless the patch ends animation 24 early or holds after it.
- *Schub* has two values per item (acceleration factor and top speed factor); one setting can
  scale both factors' part above 1 (factor f: 1 + (v − 1) × f).
- Hit radii are reaches from the kart's centre (`item_len_*`, [[mhk2-kart-parameters]]); a
  *Größe* factor multiplies the item's part of the reach (the 1.0 / 1.3 / 1.6 / 2.0), not the
  kart's.

## Scaling per race and per instance

- **Per race (all karts):** write the GS values at the race start (with ITEM_K in the hook
  `world_gravity` / `item_factor`): keep the stock values once (first race start copies GS+24h..
  +6Ch, 19 dwords, into patch memory), then GS = stock × the setting. Covers respawn, *Dauer*
  (3), *Schub* (4), rocket life / search, ball move time / timeout, Wurfloch look. Hit radii:
  the `item_len_*` routines take a factor per kind. Wurfloch push: HOLE_THROW × factor in
  `hole_vel` / the push site. Respawn: `box_take` stores the own time instead of GS+24h.
- **Per instance (special item):** the elements keep no owner except the rocket. Give each
  element class one more dword: the allocator's size + 4 (`6A 6C` → `6A 70` etc., five byte
  patches), the new dword at the old size = the element's factor (0 = stock), set in
  `pu_create` (the patch's hook on the five create calls in 0x4022C0 has the car and the new
  element). The flag comes from a byte per kart (KARTS_MAX bytes, by car+304h) set by the draw
  and taken (cleared) in ActivatePowerUp 0x42D320 ([esp+0Ch] = the item, ecx = the car).
  Readers: the `item_len_*` hooks (reach × factor), the rocket's life (+84h × 3 after
  0x457993) and search (hook 0x457BFF), the ball's move time / timeout (hooks 0x4571D7,
  0x457255, 0x457293: GS + 40h / 44h × factor), the Wurfloch's size (hooks on the four GS+60h
  reads). Placed items' look: RwFrameScale per frame, only if the look should grow too.
- **Per kart (Blaulicht, Schutzschild, Turbodose):** car+278h × 3 right after the stores at
  0x42D3C2 / 0x42D413 / 0x42D4C9; the shield also needs **0x433602** (it computes the time since
  the start as GS+54h − car+278h; with 45 s left that is negative and the grow-in scale at
  0x43360B..0x43363A goes wrong): a per-kart byte "special" (or the start duration) read there.
  *Schub* per kart: hooks on 0x43346C..0x433480 and 0x43386B..0x43387F (esi = car).

## Measured

`items_probe.py` (2026-12-14, build of HEAD f38605a, 60 FPS test build, track 3, championship
of 2 karts, 150 cc, player 1 standing; runs `runs\items43c` .. `items43f`):

- **Respawn: 3.0 s** (6 boxes in two runs: timer 3.000 right after the take, the box back after
  3.015 s of race clock, one frame more).
- **Hit** (two of each, every one in a new race, full throttle from the hit on):

  | Kind | hit state | 5 units/s again after |
  | --- | --- | --- |
  | Fakebox | animation 24 for 3.01 s | 3.73 s |
  | X-Feld | timer car+268h 2.0 → 2.02 s, animation stays 6 | 2.73 s |
  | Wurfloch | animation 15, timer 0.98 → 1.27 s | 1.98 s |

  Lenkrakete and Glibberkugel run the Fakebox's code (1.0 + animation 24), not measured.
- **Lying:** lifted 50 units out of the computer kart's way, a Fakebox still hit after 67 s, an
  X-Feld after 78 s (no +44h loss during the 60 s); a Wurfloch left beside the track still hit
  after 64 s. Items left near the track were taken by the computer kart (kart 1) during its laps.
  One lifted Wurfloch was used up between the end of the wait and its hit test (not explained;
  it was armed for the whole 60 s).
- **Many:** 35 items lying at once (12 Fakebox, 12 X-Feld, 11 Wurfloch, lifted 50 units; run
  `items43f`): the physics world's table of active objects stayed at 2 of 100 (the two karts),
  so placed items take no physics slot. Of the first and last of each kind, 4 of 6 still hit;
  the other two (a Fakebox, a Wurfloch) were used up at the hit step without a hit state (the
  same unexplained case as the lying Wurfloch: the item is consumed while the kart shows
  animation 7). The cap of about 12 per kind is the test's: `drop()` finds a new item through the
  patch's PU_TAB (12 entries, free again after 40 s), not a limit of the game.
- **Test pitfalls:** a race's first 0..3 s are animation 20, which refuses hits but uses the item
  up (wait for the animation to change); after one hit and a full-throttle run, later hits of
  the same race failed (start every hit in a new race); the X-Feld and the Wurfloch are not
  animation 24 (test car+268h and animation 15 too); an item left within reach of the track is
  taken by the computer kart.

## The HUD's item icon (special marker)

- Textures: `<PP>\Misc\Hud\<TP>\pu_%d.png`, %d = 0..8, loaded by the HUD's init (0x419E25,
  loop to 9 at 0x419EAF) into Hud+C8h..+E8h. Texture = Hud+CCh + 4 × the shown item, so pu_(item + 1); the shown item −1 gives pu_0 = none (the
  crossed-out icon), pu_1..pu_8 = items 0..7.
- Drawn in Hud::Draw (fn 0x418EF0, esi = Hud, [Hud+4] = the player of this view) at **0x41902F
  `call 0x47BB50`**, cdecl, the caller pops 20h at 0x419034. Arguments: the raster (0x478630 of
  [Hud + 4 × [Hud+38h + 4 × player] + CCh]), the UV rectangle (0, 0)..(1, 1) (first 0x50A800 at
  0x418F82), the screen rectangle (10, 10)..(80, 80) × the HUD scale (second 0x50A800 at
  0x418FC8, scales [esp+10h] / [esp+2Ch], doubled at 0x418F55 for the split screens), and a
  colour struct of 5 dwords copied on the stack. The colour comes from **four `push 3F800000h`
  at 0x418FCD..0x418FDC** into fn 0x491DD0: struct +0 R, +4 G, +8 B, +0Ch A (the first float
  argument is R, so the last push; +10h = 1 "set"). fn 0x47B9A0 packs it into the vertex
  colour as ARGB (A × 255 << 24 | R << 16 | G << 8 | B). Hud+38h+4 × player is the HUD's own
  copy of the shown item. There is no roulette: `hudprobe` (items_special.py) logged it -1 and
  then the new item within 11 ms (one frame) after a box take, for 4 s.
- fn 0x47BB50 (the 2D sprite draw of the HUD and the menus): 4 vertices from the two
  rectangles and the colour (0x47B8A0, 0x47B940, 0x47B9A0), then, when byte [0x5C5197] is set
  (set to 1 at 0x477B6B, the 2D pass), the render states through 0x47CDB0: texture = the raster,
  blend 5 / 6 (source alpha, inverse source alpha) and **alpha blending on only when the
  colour's alpha ≠ 1.0** (0x47BC00..0x47BC21); draws with [0x87CB40]->vfunc+34h. The vertex
  colour multiplies the texture, so a colour below 1.0 tints the icon.
- **Frame or glow for a special item: the glow.** (User 2026-12-14: "prefer the frame or glow
  on the icon".)
  - **Glow (chosen):** a second call of fn 0x47BB50 with the same raster and UV rectangle, the
    screen rectangle grown by about 6 units × scale on each side ((4, 4)..(86, 86)), and a gold
    colour with alpha below 1 (for example R 1.0, G 0.8, B 0.2, A 0.55), drawn **before** the
    icon, so the icon sits on a gold, soft copy of its own shape. The alpha can pulse with the
    race clock (for example 0.35..0.75, 1.5 Hz) to catch the eye. It needs no new texture, uses
    only the draw call the icon already uses and the alpha path that fn 0x47BB50 already has,
    and touches no game data. Hook: replace the call at 0x41902F with `call glow_icon`; the
    stub reads its arguments from [esp+4..], and when the player's car (race list [Hud+4]) has
    its special byte set and the shown item [Hud+38h + 4 × player] equals car+270h (so the
    roulette's changing icons stay plain), it pushes a copy with the grown rectangle and the
    gold colour, calls 0x47BB50, pops 20h, then jumps to 0x47BB50 with the original arguments
    (the caller still pops them). esi = Hud is still valid there.
  - **Frame (not chosen):** needs a frame-shaped or a plain white texture. The HUD loads none:
    trackline.png and trackIcons.png (Hud+C4h, 16 px cells) are drawn shapes, and a new
    texture is game data that cannot ship with the patch unless the patcher writes it at
    install (a new file next to the game's). Four thin quads from a sub-rectangle of an
    existing texture would work only where it has a flat-coloured area, which was not found.
    More code, more risk, and a hard square frame fits the game's round, cartoon icons worse
    than a soft glow.
  - A tint of the icon itself (the four pushes) is the fallback if the glow looks blurred; the
    text "x3" and a pickup sound stay optional (not planned; decide after pictures).
- Risk: the glow relies on [0x5C5197] = 1 during the HUD (otherwise the alpha state is not set
  per draw); seen in the code only, check on a picture.
- **Built (1.14, point 2): a gold tile, not a gold copy of the icon.** The copy of the icon came
  out dark olive, not gold (pictures 2026-12-14): the colour multiplies the texture, and the
  icons are mostly dark (the ball, the rocket's body). `glow_icon` now draws the white middle
  of the HUD's own texture **trackline.png** (Hud+C0h, raster = [texture+10h], UV (0.4, 0, 0.2,
  1): `GLOW_UV`) tinted gold (R 1, G 0.8, B 0.2), as large as the icon's rectangle grown by 6
  units × scale on each side, alpha 0.35..0.75 at 1.5 Hz. The gold shows through the icon's
  transparent parts and as a 6-unit border: a pulsing gold square behind the icon. The alpha
  path works ([0x5C5197] is set during the HUD). trackIcons.png (Hud+C4h) holds only coloured
  dots (red, blue, green), no white. Pictures: 1P, the split screen (each player's own icon),
  and none while only a computer kart holds a special item.
- **Since 77adb8e: larger and steady.** (User 2026-12-14: "the HUD should show it somehow, e.g.
  larger, the blinking can be removed", "1.5x is fine, keep the gold square without blinking".)
  `glow_icon` grows the icon's own rectangle in place (a stack local of Hud::Draw, built anew
  each frame): w, h x ICON_SPECIAL 1.5, x and y moved by (1.5 - 1) x ICON_LEFT 0.235 x w, so
  only a quarter of the growth goes left and up and the icon is not cut at the screen's corner
  (grown about its middle it was). The rectangle is 10, 10, 80, 80 units (x / 800 x W, y / 600
  x H; 0x596D3C = 10, 0x59733C = 80). The tile now fits the icon's black box, which fills
  GLOW_BOX (0.02, 0.115, 0.85, 0.955) of the rectangle (measured on pictures: x 11.6..77.9,
  y 19.3..86.4), grown by GLOW_GROW 0.035 (4 units) on each side, so it shows as a gold frame.
  The alpha is a steady 0.9 (no pulse). The grown box spans about 3..103 units; the texts start
  at 103.5. In `[esp+28h]` inside glow_icon (after its pushad) is the rectangle's pointer.
  Pictures `results/items43h/hud4_de`, `hud4_en`: 1P, 2P (each player's own), no frame for a
  stock item, none with km_spec 1 and no item held.
- **Since af3f74f: a gold layer over the icon too.** (User 2026-12-18: "can you show an about 20%
  opacity Golden foreground for them?") `glow_icon` draws the tile (`glow_quad`, alpha
  GLOW_ALPHA 0.9), then the icon (a copy of the caller's eight argument dwords), then the same
  tile again with GOLD_ALPHA 0.2, and returns; the caller pops its arguments. Without a special
  item it still jumps to 0x47BB50. The layer has the tile's rectangle, not GLOW_BOX alone: that
  left a thin black line between the layer and the frame. The parts of an icon that reach over
  the tile (the rocket's tip, the Fakebox's edge) have no tint there. Compared 0 / 0.15 / 0.2 /
  0.25 / 0.3: black turns dark olive, white cream; 0.2 is clear to see and every icon stays
  readable. Test: `items_special.py` steps `gold` (GOLD_PUSH for other alphas) and `gold2p`,
  pictures `results/items43g`. Writing car+270h, Hud+38h + 4 x player and km_spec is enough to
  show any item in the HUD, no box needed.

## The menu

- The championship page (0Ch) has the button *Gegner* (CHAMP_ITEM_OPP 9) at y 356 and its values
  line at 388 (`champ_build`, payload/opponents.py), the game's line at 505, *Starte* at 510. A
  button *Items* at about y 420 with its line at about 452 fits above the line (≥ 20 units).
  The button appears only where *Gegner* does (tuning class unlocked, `unlock_level` ≥ 5).
- Free page numbers: 28h, 29h (used: 1Dh tuning, 1Eh own presets, 1Fh kart, 20h *Fahrer* list,
  21h *Gegner*, 22h challenge, 23h challenge list, 24h stats, 25h achievements, 26h question,
  27h *Fahrer* details). *Items* = 28h (main page with *Pro Item*, respawn, special, presets),
  the list per item = 29h, like PAGE_FIGL / PAGE_CHARS (`figl_build` / `figl_update`,
  `chars_choose` / `chars_edit`, CHAR_PRESETS).
- Storage in settings.dat: highscore entries the game never reaches. Free (not in HS_USED or
  HS_BASES) at that time: entries 10..15 (since 1.14-pre202 the names of the variants) and 48..57; 57 (2A48h) sits next to CHARS_BASE (58). One entry is 45
  dwords: marker, respawn, special, *Pro Item*, chosen preset, then per item share, special and
  up to four strengths as bytes (8 × 6 = 48 bytes), the own values behind them as with
  CHARS_OWN2. Own slots need one more entry (56).
- Highscores: `ch_custom` (fn on 0x412D0F / 0x412D9B, mirror `model.opp_custom`) decides "own
  settings"; it gets one more OR: the item settings are not the stock ones. No new lists.

## Built: the page *Items* (1.14, point 2)

Code: `payload/items.py` (`emit_items_texts`, `emit_items_race`, `emit_items_special`,
`emit_items_glow`), constants in `consts/extras.py` (from "The page "Items" in the race"),
`consts/tuning.py` (rows 43, 44, PAGE_ITEMS 28h), `consts/presets.py` (entry 57), text ids
920..928 (`consts/menu.py`; point 3 uses 930..992, point 4 adds 993 *Nie*, the grid's follow-up 994..997 and reuses 945..951; since 1.14-pre139 969..974 and the list's texts behind all other ids, see "Built: the presets of *Fallen*"). Tests: `tests/test_items.py`.

- **Page and storage:** page 28h, built by `sub_build` like *Gegner* (rows `ROW_ITEM_RESPAWN` 43,
  `ROW_ITEM_SPECIAL` 44, then *Zurück*); the button *Items* (CHAMP_ITEM_ITEMS 11) at y 420 and
  its line (`items_text`) at 452 on the championship page, shown where *Gegner* shows. Leaving
  the page goes back to the championship page. Highscore entry 57 (2A48h): marker `ITEM`, then
  *Neue Box* in tenths (10..50, step 5, default 30), *Spezial-Items* in % (0..100, step 10),
  then point 3's values (see "Built: *Pro Item*"). `tune_defaults` clears the entry and writes
  the stock values when the marker is missing.
- **Where it counts:** `items_on` (called by `kart_char` at every race start) sets km_respawn
  (float s) and km_special only in championships (GP+1Ch 1 or 3) with the marker; elsewhere the
  stock 3 s and 0 %. `ch_custom` (and `model.opp_custom`, `ach_hundred`) count items other than
  stock as own settings; *Hundert gegen 49* needs stock items. The labels of the custom lists
  say "eigene Einstellungen" / "custom settings".
- **Respawn:** `box_respawn` in `box_take` (km_respawn, or GS+24h when 0). Measured 1.016 s and
  5.014 s from the take to the box back (two each).
- **Special flag:** the draw's store (0x437CDA, `item_got`) draws rand(100) < km_special into
  km_spec[car+304h] (no rand call at 0 % and 100 %, so 0 % draws as the game does);
  ActivatePowerUp (0x42D320, `item_act`) moves it to km_spact and clears km_spec. Measured at 50 %:
  3 of 6 takes special.
- **Elements:** the five allocators are ITEM_GROW = 12 bytes larger: at the old size the factor
  (3.0 or 1.0), +4 the owner (the car that fired, written by `spec_mark` in `pu_create`), +8 a
  birth time for point 4 (not written). The readers compare the factor with exactly 3.0f.
- **Owner:** a special item hits its owner only from the stock reach (`spec_len*`: the extra
  reach needs the hit car ≠ the owner). Without that, the first build's special X-Feld, Fakebox
  and Glibberkugel hit the kart that dropped them about 0.3 s after the drop: the game keeps an
  item away from its own kart only by the distance it drops it at, which lies inside 3x reach.
- **GameSettings x3:** the calls of GS_GET in SPEC_GS_CALLS return `km_gs3`, a copy of
  [PowerUpInfo] x 3, for a special item: Blaulicht, Schutzschild, Turbodose time and the
  shield's grow-in (by km_spact of the car esi), the rocket's life and search and the
  Wurfloch's size (by the element's factor, esi). Measured car+278h right after the fire:
  Schutzschild 14.88 → 44.88, Turbodose 4.88 → 14.88, Blaulicht 7.88 → 23.88; the rocket's
  +84h 14.98 → 45.00 (speed 70 both). The special shield looks right for all 45 s (it grows in,
  stays, shrinks at the end).
- **Bug found in the test, fixed:** `spec_gs_rocket` fell through into `spec_gs_hole`'s check
  with ebp pushed; for a special rocket that jumped to GS_GET with the stack one dword off, and
  the game died at the rocket's init (crash log: ebx = the rocket's vtable 59B324h, the return
  address 0x457990). Every crash of the first runs (the timers race, the 50-kart race) was this.
- **Reach** (kart 1 driving, the item held at a distance every 0.02 s, so ±0.3 units of lag):
  stock hits at 0.5× its reach, not at 2×; special hits at 2× (X-Feld also 2.8×), not at 3.3×;
  the owner is not hit at 2×.
- **Look (the user, 2026-12-14: "make the special Fakebox, X-Feld etc look bigger too"):** each
  element has its own model (the ctor clones the kind's model through vfunc +40h, copy ctor
  0x476880, which copies the scale), and the model's update (vfunc +30h, fn 0x475F30) builds its
  root frame from its position +10h and rotation +1Ch every frame and then scales it by the
  model's vector +2Ch (RwFrameScale, preconcat). So `spec_mark` multiplies +2Ch of a special
  Fakebox's, X-Feld's (element +48h) or Glibberkugel's (+4Ch) model by 3 once, when the element
  is made (`ITEM_MODEL`, `MODEL_SCALE`); nothing writes it again. No per-frame hook was needed.
  Measured: Fakebox scale 1 → 3, X-Feld 3 (the game's own) → 9. Pictures (`ahead`): the special
  X-Feld lies flat on the road, three times as wide; the special Fakebox stands where the stock
  one does, three times as large, its bottom at the road surface (the stock box hovers a little,
  the special one reaches down to the road; it is translucent, so the touch does not show);
  stock items unchanged. Kart 1 drove into a special Fakebox 5 units to its side of the road
  and was hit as soon as it touched the box. The special Wurfloch is three times as wide (GS+60h,
  already in the first commit); the special Glibberkugel is larger in flight. Dropped behind the
  kart, a special Fakebox or X-Feld fills the camera's view for a moment (the camera is inside
  it) until the kart drives on.
- **Rocket backwards:** in one race each, player 1's stock rocket turned back (+7Ch = −1) for
  kart 1 56 units behind and hit it; the special rocket flew forward for its whole life and did
  not turn back. No sign that the x3 search makes it worse; not tested on many tracks.
- **Custom list:** a 150 cc championship (4 races, karts_champ.py) with *Gegner* stock and only
  *Neue Box* 1 s put player 1's entry into the custom list (entry 44 = championship 2, custom),
  not the usual one; the result page says "150 cc, eigene Einstellungen" (`items_custom.py`).
- **50 karts, 100 % special, 1 s respawn:** 90 s of a championship race on track 0 with player 1
  driven by the computer driver, no crash; up to 42 karts had a special item in use at once.

## Built: *Pro Item* (1.14, point 3)

Code: `payload/items_list.py` (list and grid pages, `items_choose` / `items_edit`),
`payload/items.py` (`items_peritem`, `items_custom`, the draw in `item_got`, `emit_items_strengths`:
`items_fx`, `items_gs_read`, `hit_t<kind>`), `payload/chars_list.py` (`list_build` / `list_input`
now shared by *Fahrer* and *Items*, `preset_text`), constants in `consts/tuning.py` (rows,
ITEM_CELLS, ITEM_PRESETS, pages 29h / 2Ah, layout), `consts/presets.py` (storage),
`consts/extras.py` (ITEM_FX, ITEM_HIT_SITES, GS_READ_END), `consts/menu.py` (texts 930..992).
Model: `model.items_choose`, `items_edit`, `item_draw`, `item_fx`, `opp_custom(peritem, cells)`.

- **Rows and pages:** *Items* (28h) has *Neue Box* (43), *Pro Item* (45, Aus/An),
  *Spezial-Items* (44), and since 2026-12-30 *Größe*, *Treffer*, *Dauer* (ITEMS_ALL_ROWS, see the last section) in that order
  (ITEMS_ITEM_ROWS); with *Pro Item* on, all but the first two are hidden
  (`opp_hidden`) and the button *Items: <entry>* (ITEMS_ITEM_LIST 6) sits in the place of *Spezial-Items*. A change
  of *Pro Item* builds the page anew with the cursor on it. The button opens the list (29h, the
  *Fahrer* list's code with ITML_LIST: *Eigene* | *Standard*, *Alle gleich*, *Nur Angriff*, *Nur
  Tempo* | *Starke Items*, *Schwache Items*, *Chaos* | since 1.14-pre139 *Große Fallen*, *Lang gestoppt*,
  *Kurz gestoppt*, *Fallen-Chaos*, see "Built: the presets of *Fallen*"; point 5's *Zufall* under *Eigene*, see
  "Built: *Zufall*").
  *Bearbeiten* opens the grid (2Ah, `itemd_build`; since the follow-up below only *Anteil*,
  *Spezial* and a button per item): 33 arrow cells (rows 46..78, column by
  column: share 8, special 8, then only where the item has the effect: *Größe* 1,4,5,6, *Dauer*
  2,3,7, *Schub* 2,7, *Treffer* 0,1,4,5,6, *Reichweite* 0,1,4), names right-aligned at 188
  (scale 0.7), columns at x 222, 288, 355, 424, 493, 557, 637 and 730 for point 4's *Liegezeit*
  (scale 0.5 headings at y 134, values at scale 0.6, rows from y 176, 30 apart; point 3 had 200
  and 252 .. 758: a selected *Nie* had its right arrow cut at the screen edge, and the German
  headings *Treffer*, *Reichweite*, *Liegezeit* touched). Back: grid →
  list (cursor on *Bearbeiten*) → *Items* (cursor on the button) → the championship page. A change
  of a cell on a built-in entry makes it *Eigene* (as *Fahrer*).
- **Storage (entry 57):** +0Ch *Pro Item*, +10h the cells as dwords (33 in point 3; since point 4
  the three *Liegezeit* cells at +94h..+9Fh), +A8h the chosen entry, +ACh the marker (`ITM3` in
  point 3, `ITM4` since point 4, `ITM6` since *Dauer* is in seconds, see "Built: *Dauer* in seconds"). The own cells in entry 56 (2994h; settings.dat 0x2990, file =
  gp − 4). A save without either marker (point 2's) gets *Pro Item* off, the cells and the own
  ones as *Standard*, entry *Standard*.
- **Values:** shares 0..100 step 5 (weights; all 0 = the game's draw by place, shown as
  *Platz*), *Spezial* 0..100 step 10, strengths 0..400 % step 25 (*Dauer* in seconds
  since 2026-12-19).
- **Where it counts:** `items_on` sets km_peritem only in championships with `ITM3` and *Pro Item*
  on. `ch_custom` with *Pro Item* on: any cell other than *Standard* (`items_custom`) instead of
  *Spezial-Items*; the cell *Spezial* of an item with own variants does not count.
- **Draw:** `item_got` (the store at 0x437CDA): with km_peritem and a share sum > 0, rand(sum)
  over the 8 shares replaces the game's item; the special chance is then the item's *Spezial*
  cell. Measured, 60 takes at 10 / 0 / 30 / 0 / 0 / 0 / 0 / 60 with *Spezial* 100 % for the
  Turbodose only: 8 / 0 / 17 / 0 / 0 / 0 / 0 / 35 (expected 6 / 18 / 36), all 35 Turbodosen
  special, the others never.
- **Strengths:** `items_fx` copies [PowerUpInfo] once (km_gs0, as the game loaded it) and writes
  every entry of ITEM_FX from its cell's factor (1.0 without *Pro Item*): GS times × f, the speed
  items' accel and top speed factors 1 + (v − 1) × f, the rocket's life and search × f, the
  Wurfloch's size × f; the patch's floats km_ballk / km_holek (the throw's x and z in
  `item_ball` / `hole_vel`), km_hit per kind, km_lenx / km_lensx (the extra hit reach of a stock
  / special element in `spec_len`), km_look (the model's scale in `spec_mark`, ball, Fakebox,
  X-Feld). The special x3 (`km_gs3`) copies the written GS, so a special item is 3 × (game × f).
  **The game reads [PowerUpInfo] from karts.txt again while a race loads, after kart 0's
  `items_on`**: the first test showed every GS value at the game's while the patch's floats were
  right. So `items_gs_read` sits on the end of that reader (fn 0x417A90, GS_READ_END 0x417BE0,
  `pop edi; pop esi; ret 8`) and calls `items_fx` again (only once the singleton [0x5E8588]
  exists). Measured (`fx`): all 28 values as `model.item_fx` in a championship, the game's with
  *Pro Item* off and in a time trial.
- **Treffer:** the five stores of car+268h (ITEM_HIT_SITES) call `hit_t<kind>`, which stores
  km_hit[kind]. Since 2026-12-18 the hit itself is longer or shorter, see "Built: *Treffer* changes
  the hit's animation" (before, a spun kart was held in the air after the reset).
- **Dauer / Schub / Reichweite / Größe measured:** car+278h right after the fire at 100 / 200 %:
  Turbodose 4.93 / 9.93, Blaulicht 7.95 / 15.93, Schutzschild 14.93 / 29.93. *Schub* 300 %:
  Turbodose accel 5 → 13, top factor 1.15 → 1.45, top speed in 5 s from a standing start 60.7 →
  103.6 u/s (150 cc, track 3). *Reichweite* 200 %: rocket life 14.98 → 29.98, the Glibberkugel
  twice as fast after the throw. *Größe* 200 % Fakebox (reach 1): stock misses at 1.3×, 200 % hits
  at 1.3× and misses at 2.6×, model scale 2; special on top: hits at 4.5×, misses at 6.5×, scale 6.
- **Extreme:** *Schub* 400 % and *Dauer* 200 % for Turbodose and Blaulicht, full throttle 10 s:
  250 cc and the tuning class with *Maximale Energie*: no blow-up, the game alive, the kart
  upright (in 250 cc it ran off the road onto the dunes of track 3, y up to 33 there).
- **Not checked in the game:** the Wurfloch's and the Glibberkugel's look and the Wurfloch's throw at
  other factors (values only), two players. A championship with *Pro Item* and the custom list:
  see "Built: *Dauer* in seconds".

## Built: the slim grid and the page of strengths (1.14, the grid's follow-up)

The user found the grid of 36 cells "too full" (2026-12-14). Of three drawn proposals (A: two
pages; B: a page per item; C: an overview plus a details page) the user picked C.

- **Grid (2Ah, `itemd_build`):** names right-aligned at x −508 (−490 until 54e503e, where the ◀ of "100  (100 %)" touched them) (`TXT_ITEMD_NAME_FMT`, scale 0.8),
  three columns at x 0 / 140 / 290 (ITEMD_X_COLS), heads at y 116 (scale 0.6), rows from y 148,
  30 apart. Cells: *Anteil* (rows 46..53, `20  (22 %)`: the share and its part of the sum,
  rounded, `tune_text_item_share`; all 0 → *Platz*) and *Spezial* (54..61). Column 3: nine buttons
  (items 16..24, ITEMD_ITEM_STR0), *wie im Spiel* (grey 160) or *geändert* (`item_changed`:
  any strength cell other than ITEM_STD); the ninth is *Alle Items*. The explanation label
  (y 432, TUNE_LIMIT_ITEM itemd = 26) shows, on a button, `itemd_line`: "<name>: <the changed
  strengths, without colons, ", " between them, `<br>` after three>" + the hint, or
  *alle Stärken wie im Spiel*; on a cell the row's explanation as before.
- **Strengths (2Bh, PAGE_ITEMX, `itemx_build`):** opened by Enter or a click on a button
  (`tune_sub_button`: ITEMX_SEL = item − 16). Six slots, rows 88..93 (ROW_ITEMX0); `opp_item_map`
  maps slot k to `itemx_tab[ITEMX_SEL*8 + k]` (0 → none, an empty label). The rows and
  explanations are those of the grid's old cells; title "Stärken: <name>". *Zurück* / Esc
  (`tune_sub_back`): the grid, the cursor on the item's button ([esi+148h] = ITEMX_SEL + 16).
- **ITEMX_SEL** = 0x8850C0 (CLK + 1Ch, runtime memory, not saved): the item of the page, 8 =
  *Alle Items*.
- **Alle Items:** rows 82..87 (ROW_ITEM_ALL0..ROW_VALUE_LAST), one per strength column
  (ITEM_STR_COLS 2..7). No cell of their own: `tune_row_ptr` points them at the column's first
  cell (`item_all_first`); `tune_text` shows that value, or *verschieden* when the column differs
  (`item_col_eq`). A step goes from the first item's value; `items_edit` then writes it to every
  cell of the column (and the entry becomes *Eigene*). Since 2026-12-19 all of it in % of each
  item's own time for *Dauer*. Model: `items_all_value`, `items_set_all`.
- **Storage:** unchanged (`ITM4`, the 36 cells); saves and presets of point 3 / 4 stay valid.
- **Texts:** 945..947 the three heads, 948 / 949 *wie im Spiel* / *geändert*, 950 *verschieden*,
  951 the empty line; 952 free; 994 *Alle Items*, 995 the name format, 996 the title, 997 the line.
  The item names 930.. are plain now (the format adds the tags). English: "Duration" → "Time".
- **Measured** (`items_gridc_look.py`, German and English, `RESULT ok` both): *Fakebox Anteil
  10 → 0* 7 keys (5 ↓, 2 ←); *Fakebox Treffer 50 → 200 %* 13 keys (5 ↑ to the button, Enter,
  1 ↓, 6 →), then Esc on the button; every strength 200 % with the shares kept: 27 keys (2 ↑ to
  *Alle Items*, Enter, 4 →, four times 1 ↓ + 4 →), 17 cells, *Liegezeit* stays *Nie*; a preset 2
  (unchanged list). A → on a *verschieden* row sets one value for all (75 from the first's 50).
  Mouse: shares, specials and buttons hover, the cells with both arrows; a click on a button
  opens its page, on an arrow steps (+25), on *Zurück* goes back.

## Built: *Liegezeit* (1.14, point 4)

Code: `payload/items.py` (`emit_items_life`: `item_born`, `life_check`, `life_unlist`, the hooks
`life_<kind>`; `items_on` fills km_life; `items_custom` counts the column), `payload/powerups.py`
(`pu_create` calls `item_born` after `spec_mark`), `payload/presets.py` (`tune_text_item_fmt`:
0 → text 993 *Nie*; `tune_defaults`: ITM3 → ITM4), `sites.py` (the three hooks), constants in
`consts/tuning.py` (ITEM_COL_LIFE 7, ITEM_COL_ITEMS (4, 5, 6), LIFE_ROW (0, 60, 5, 0), ITEM_STD,
the layout), `consts/presets.py` (ITEMS3_MAGIC `ITM4`, ITEMS3_OLD `ITM3`), `consts/extras.py`
(ITEM_BIRTH, ITEM_ARMED, HOLE_CLOSE, LIFE_HOLE_CLOSE, STR_DELETE_ELEMENT, MSG_ID, LIFE_HOOKS),
`consts/menu.py` (TXT_ITEMD_NEVER 993, km_life). Tests: `tests/test_items.py` (`test_life`,
`test_life_hooks`, the grid and texts tests).

- **Column:** *Liegezeit* (grid column 7, cells 33..35 for Wurfloch, Fakebox, X-Feld; rows 79..81,
  ROW_ITEM_LAST 81). Values 0 (*Nie*, the game's) and 5..60 s in steps of 5. Every built-in preset
  is *Nie*. A value other than *Nie* makes the settings own (`items_custom`, `model.opp_custom`).
  Only with *Pro Item* on: `items_on` writes km_life[kind] (float s) from the cells, else 0.
- **Storage:** the three cells at entry 57 +94h (point 3's room), the own ones in entry 56 behind
  the other own cells. ITM3 builds never wrote the own three (garbage possible), so the marker
  went to `ITM4`: `tune_defaults` clears the six dwords of a save with `ITM3` once and sets
  `ITM4` (`items_life_look.py`: 77 in all six → 0, every other cell kept, *Pro Item* and the
  entry kept).
- **Birth:** ITEM_GROW (12 bytes) behind each element: factor, owner, and now the birth at +8
  (ITEM_BIRTH): `item_born` writes the race clock ([CarManager 0x5E8520]+20h, 0 outside a race).
  The race clock stands still in the pause (measured), so a pause does not age an item.
- **Removal:** a hook at the start of each update (0x4555B0 Wurfloch, 0x456220 Fakebox, 0x45C320
  X-Feld; LIFE_HOOKS, the original 6 bytes `sub esp,N; push; mov` replayed): `life_check` with the
  element armed (+44h) and km_life > 0: clock − birth ≥ km_life → old. Fakebox / X-Feld: drop the
  PU_TAB entry (`life_unlist`, so `pu_box` never reads a freed element), post "delete game
  element" (0x596748 through MSG_NAME / MSG_ID / MSG_SEND to [GAME_ELEMENTS()+4]) as the game does
  after a hit, +44h = 0, `ret 4`. Wurfloch: drop the entry, +44h = 0 and +48h = 0.25 (the close
  timer), then its own update: it shrinks in 0.25 s and deletes itself, as after a hit.
- **Measured** (`items_life.py`, 60 FPS test build, track 3, 2 karts, `runs/life43`): Wurfloch
  closes at age 5.014 / 10.011 s, leaves the vector at 5.264 / 10.261 (size 2.333 → 0 in 0.25 s;
  pictures `close_1..5`, `close_strip.png`); Fakebox and X-Feld leave the vector at 5.014 / 10.011
  (+44h 0 never seen: the same frame); the PU_TAB entry gone each time. *Nie*: each kind armed and
  in the vector at 20 s, and each still hits player 1 (one race per kind: a Fakebox hit after a
  Wurfloch hit in the same race fails, the known pitfall). Pause: a 5 s Fakebox paused at age
  2.02 for 10 s of wall time: the clock 4.764 → 4.764, the item armed and in the vector.
- **Many** (50 karts, track 0 *Moorhuhn X*, 150 cc, *Nie*, *Neue Box* 1 s, shares only on
  Wurfloch / Fakebox / X-Feld, `runs/life43_m.log`): the whole race (player 1 driven, 3:44.48),
  at most 53 items at once (48 Wurfloch, 3 X-Feld, 3 Fakebox; 67 elements exist without items),
  physics 50 of 100, 60 frames/s, longest frame 16.7 ms. `flood` (`runs/life43_f.log`): 10
  rounds of 50 drops in 28 s, 203 items (95 Fakebox, 47 X-Feld, 61 Wurfloch), 270 elements, still
  60 frames/s 30 s later.
- **Glibberkugeln and the physics world (a limit of #16's 50 karts, not of point 4).** `ballrace`
  (50 karts, only the Glibberkugel, *Neue Box* 1 s, a whole race, `runs/life43_br_no.log`): at
  most 23 balls in the air, physics peak 63 of 100, no crash. But `balls` with every kart firing
  twice or three times 1 s apart (25 to 45 balls in the air, physics 71..93 of 100) crashed about
  every second run: C0000005 at 0x4D31F7, from 0x457776 (factory 0x457740) → 0x4575FB (ctor
  0x457550) → 0x468DE3 (0x468DB0): the ball's body has no world (body +24h = 0), and 0x468DB0
  adds it with world = null. The same crash as from 99 karts (mhk2-more-opponents). Tried in
  test builds, not shipped:
  - PHYS_OBJECTS 127: crashed at 71..78 of 127, so the active table is not the limit (when it is
    full at 100, its add refuses cleanly: seen at 100 of 100 without a crash).
  - 0x468DB7 `je` → the `ret` (no add without a world): the crash moved to 0x4D3313 (from
    0x469ABE, the sphere body 0x469A40, and 0x468FAC).
  - World sizes (RwPhysics::Init 0x468E30: defaults 0x4D6D70 into a struct at [esp+38h], then
    0x43EB00(struct, 100, 50) adds +4 += 1, +8 += 100, +10/+14 += 50, +1C/+20 += 250; defaults
    +0 −1, +4 3, +1C/+20/+34 100, +24 10, +28/+2C 400, +30/+38 1000, +3C 40; then 0x4D1320
    makes the world): +34 → 200 crashed; +3C 200, +24 64 and +8 127 together passed twice
    (68 and 59 balls, the active table full); +3C with +8, +3C with +24, +24 alone (64 and 20),
    +8 alone and +24 with +8 all crashed. With a crash about every second run, two passes prove
    little. `scratch_pool.py` (sandbox root, test only) writes these fields into a copy of an exe.
  **Found and fixed (1.14, `ball_room`, 2026-12-14):** the pool is the physics world's table of
  bodies, not the active table: world = [[PHYS_MANAGER]+4], its table at +0 (made by 0x4D1D80
  from the size block: +44h the slots = block +8 (104 read in every race: 100 from 0x43EB00,
  `push 64h` at 0x468EA7, and 4 from elsewhere, not traced),
  +4 the slot-bit dwords, +58h the slot bits; +48h / +4Ch are the enabled bodies, block +10h, 50,
  the karts' limit of #16). The sphere body (0x469A40) gets its slot in 0x468F80 → 0x4D23B0, which
  takes the first 0 bit and fails (returns 0, body +24h stays 0) when there is none below +44h;
  then 0x468DB0 adds it with world 0. Raising block +8 would only move the limit (the test fires 150 balls; not tried again).
  The fix: `ball_room` (payload/items.py, BALL_* / BODY_TAB_* in consts/extras.py) at 0x40234B
  (the rear ball's `cmp ebx,eax; jne 0x40247E`; the front ball's `je 0x402353` at 0x402338 now
  goes there too) finds the first free slot the same way; without one it goes on at 0x40247E (the
  next message), so the kart's item is used up and no ball is made. `balls` with VOLLEYS 3,
  VOLLEY_GAP 1, MANY_S 45 (`runs/ballroom`, 3 games at once): 12 of 12 runs alive, each with a peak
  of exactly 43 balls (104 slots − 61 used by the 50 karts and 11 props, read with `body_slots.py`),
  physics count 92..93. Slots per track, the items, and the oldest ball instead of no ball: see
  "Body slots per track" below. Other bodies made during a race (the 99-kart track prop of
  mhk2-more-opponents) have no guard.
- **Body slots per track (`body_slots.py`, 2026-12-14, build of 812fa2c, 150 cc, `runs/bodyslots`):**
  the table has **104** slots on every track, with 8 or 50 karts. Each kart takes 1 slot (8 and 50
  karts differ by exactly 42 everywhere); "props" = used − karts at race clock 1 s.

  | Track | Props | Used, 8 karts | Free, 8 karts | Used, 50 karts | Free, 50 karts |
  | --- | --- | --- | --- | --- | --- |
  | 0 Moorhuhn X | 11 | 19 | 85 | 61 | 43 |
  | 1 Winter | 9 | 17 | 87 | 59 | 45 |
  | 2 Insel | 10 | 18 | 86 | 60 | 44 |
  | 3 Ägypten | 5 | 13 | 91 | 55 | 49 |
  | 4 Fabrik | 34 | 42 | 62 | 84 | 20 |
  | 5 Bergwerk | 5 | 13 | 91 | 55 | 49 |
  | 6 Burg | 6 | 14 | 90 | 56 | 48 |
  | 7 Sumpf | 10 | 18 | 86 | 60 | 44 |

  - All props are made at the load: with 8 karts the count did not move in 30 s; with 50 it rose
    by 1..3 (the computer karts' own balls). No reverse / mirror variants exist yet.
  - Items (8 karts, track 3, used before → 0.3 s → 2 s): only the Glibberkugel takes a slot (+1
    each, rear and special too). Lenkrakete (special too), Wurfloch (thrown, dropped), Fakebox,
    X-Feld, Blaulicht, Schutzschild, Turbodose: none. From the code, only three places insert a
    body: the car load (0x42C690 → 0x4D23B0), the track's `RigidBodyElement` (0x459080 →
    0x468F80) and the ball's ctor (0x457550 → 0x468F80).
  - How a ball goes: at its life's end (GS+44h, 20 s × *Reichweite*) or on a hit, its update posts
    "delete game element" (0x457343 / 0x4574E9) and clears +44h. The world's handler 0x40E1A0 only
    queues it (world +B8h); the world update 0x40CBF0 deletes the queue at its end (0x40CE00 →
    0x40C500), and the dtor 0x457650 takes the body out (0x468FC0 → 0x4D2650, which clears the
    slot bit at once and sets body +20h = FFFFh, +24h = 0). So a slot frees only after that
    frame's world update. At 8 s (move time + 3) the body is only disabled (0x468DF0) and keeps
    its slot.
  - Order: the world's element vector (+44h) is push_back order, the ball's age at +48h; the first
    GlibberBall (vtable 0x59B2BC) with +44h ≠ 0 is the oldest live one.
  - The oldest ball instead of no ball: built, see "Built: the reserve" below.
  - More slots: built (BODY_SLOTS 127 at 0x468EA6, the table then has 131), see below.
  - Race conditions (can the last slot be used twice?): no. The exe starts no threads (no
    CreateThread, _beginthread(ex), CreateTimerQueueTimer, QueueUserWorkItem); its `timeSetEvent`
    (0x48937D, 100 ms, callback 0x4890E0) only refills the streamed music; `SetTimer` (0x473628)
    has no callback. ball_room leads straight to 0x402353 → 0x457740 → 0x457550 → 0x469A40 →
    0x468F80 → 0x4D23B0 without a return to the game loop; the messages are handled one after the
    other (0x463BA0 calls the handler directly). `onefree` (`runs/bodyslots/of1..of4`): table at
    103 of 104, then 10 or 20 karts fire in one frame: 19 rounds, no crash, never more than 104
    used, the table consistent, new bodies never more than 1 + the ones gone meanwhile (a lower
    bound when the allocator reuses an address).
- **Not checked:** two players, *Liegezeit* together with *Spezial* (a special item's birth is
  written the same way), the Wurfloch's close sound, a placed item in a time trial (km_life is
  0 there: no change by construction).
- **Pictures:** `items_life_look.py` in German and English (`runs/life43_look_de`, `_en`); the
  English ones are `screenshots/27-items.png`, `28-item-presets.png`, `29-item-grid.png`.
- **`P.ITEMS3_MAGIC`** is the marker of today's cells, whatever its name says (today `ITMA`, *Anzahl* below): `ITM6` since
  2026-12-19. ITEMS3_OLD is `ITM3`, ITEMS4_OLD `ITM4`, ITEMS5_OLD `ITM5`.

## Built: the reserve and 131 body slots (1.14, after point 4, 2026-12-14)

The user: "yes, build it. also check for 127 (or maybe 120 if it makes problems). and does that
removal also result in the disappear-animation when usually the Liegezeit is over? it should be".
Code: `emit_ball_room` (payload/items.py), constants BALL_RESERVE, BALL_VTABLE, BALL_AGE,
BALL_GONE_AGE, ELEMENTS, BODY_SLOTS(_SITE) in consts/extras.py, PHYS_OBJECTS in consts/menu.py;
tests `test_ball_room`, `test_body_slots` (tests/test_items.py).

- **The ball's end of life (0x457160):** age +48h += dt every update. Age ≥ GS+40h (move time, 5 s)
  stops the damping; age > move time + 3 disables the body (0x468DF0) and drops the sound +54h;
  age ≥ GS+44h (life, 20 s × *Reichweite*): particles from [0x5E87FC] at the ball (the green slime
  burst), "PGB_fail" if the sound is on, "delete game element", +44h = 0, and the update returns
  (0x45736D) before the hit test. The hit test (0x4573C3) runs only with +44h ≠ 0; a hit: "PGB_hit",
  "glibber ball powerup" to the car, delete, +44h = 0. The ctor sets +44h = 1 at once (0x457582).
- **The reserve (ball_room):** counts the used slots below +44h (bt over the bits); none free → no
  ball (as before); BALL_RESERVE (8) or fewer free → walks the world's element vector (edi = the
  world in fn 0x4022C0, vector at +44h: begin +48h, end +4Ch, push_back order) for the first
  GlibberBall (vtable 0x59B2BC, compared through tune_T) with +44h ≠ 0 and age < BALL_GONE_AGE,
  and writes BALL_GONE_AGE (1e9) into its age. Its next update ends it on the life path above:
  the same burst and sound as at 20 s, no second delete (the life path returns before the hit
  test, and +44h = 0 after it), and a later ball skips it (age ≥ 1e9). The slot frees when the
  world update deletes it (end of that frame or the next), so the reserve keeps 8 slots for
  the balls of those frames; ball_room's "no ball" stays the last guard for a bigger burst.
  PU_TAB: the removed ball goes the way of its normal end (the patch does nothing for a ball's
  end either; entries are reused after PU_AGE), so `life_unlist` is not needed.
- **131 slots:** BODY_SLOTS 127 (`push 7Fh` at 0x468EA6, 64h in the game; imm8, so 127 is the most
  without a hook); the table then has 131 (the game's 104 = 100 + 4). PHYS_OBJECTS (the moving
  bodies, +48h / +4Ch, 0x468EA0) 100 → 127 too: with 131 slots, `balls` on Moorhuhn X reached
  100 of 100 moving bodies (50 karts and 50 balls in flight), and the add 0x4D31C0 refuses a body
  then (cleanly: the ball would hang where it was made); at 127 the peak was 108..112.
- **Measured (60 FPS test build, 150 cc, `runs/reserve`):**
  - Free slots at the start with 50 karts (`tracks`, build with the reserve): 0 Moorhuhn X 70,
    1 Winter 72, 2 Insel 71, 3 Ägypten 76, 4 Fabrik 47, 5 Bergwerk 76, 6 Burg 75, 7 Sumpf 71 (each
    the 104-slot number + 27); with the reserve 8 of them stay free.
  - `balls` (VOLLEYS 3, VOLLEY_GAP 1, MANY_S 45), with PHYS_OBJECTS 100: Moorhuhn X 6 of 6 alive
    (peak 60..63 balls, moving 100 of 100), Fabrik 6 of 6 (28..39 balls); with PHYS_OBJECTS 127
    (the commit): Moorhuhn X 6 of 6 (58..62 balls, moving 108..112 of 127), Fabrik 4 of 4
    (26..39): 10 in a row. Frames at least 55..60 per second, longest frame up to 50 ms (three
    games at once on the user's PC).
  - `ballrace` (a whole race): Fabrik 19 balls at most, Moorhuhn X 30 and 26 (two builds).
  - `onefree` FREE 9, BURST 20: Fabrik 5 rounds and Moorhuhn X 5 rounds; 18..20 of 20 fired, new
    bodies 4..15, never more than the 9 free + the ones gone, the table consistent, no crash.
  - `endlook` (`runs/reserve/look3`): a ball held 3 units in front of player 1. At its life: age
    19.989 in `end_life_06`, gone in `_07`; a ball the reserve ended (fire 9 of the fill, at 123
    of 131 used, 8 free): age 1e9 in `end_reserve_00`, gone in `_01`. Both show the same green
    slime burst over the camera for about 0.3 s (`life_strip.png`, `reserve_strip.png`: the area
    around the ball, before and after).
- **Not checked:** two players; the sound by ear (the same code path plays "PGB_fail"); a ball of a
  long *Reichweite* cut short in a real race (only when the table is almost full).

## Built: own slots in the lists of *Fahrer* and *Items* (1.14, 2026-12-19)

The user: "make tuning, gegner and items settings more similar. can we add the 8 slows from tuning for
the other 2 too. and the "Zufall" button should be at the same place for all too" ("yes, I meant the 8 slots").

- **Code:** `payload/list_slots.py`, emitted once per list (`SLOT_LISTS`, prefix `figl_` / `itml_`):
  `_ptr` (an entry's values, "equal" for an empty slot), `_equal`, `_copy`, `_choose`, `_match`, `_name`, `_base`,
  `_own`, `_free`, `_store`, `_clear`, `_reset`, `_title`, `_preset_text`. The edit pages' buttons, the question page
  and the name page call `lst_*`, which dispatch on OWN_LIST (0 tuning `own_*`, 1 *Fahrer*, 2 *Items*; table
  `lst_tab`). `nav_target` (common.py) is the key routine of all three lists. The mirrors: `model.list_match`,
  `list_base`, `list_migrate`.
- **Entry numbers:** 0 *Geändert*, 1.. the built-in presets (unchanged, so *Profis*, *David* and *Gleich schnell*
  work as before), 20h..27h the own slots (LIST_OWN0: a later preset moves no slot). *Standard* of *Fahrer* is
  new (`cp_std`, CHARS_STD 10, shown on top of its column): the base of *Standardwerte* and what a new save has.
- **Choice:** the preset value is the entry the rows equal now (`lists_changed` after every step: the one
  copied last, the built-in ones, the slots, else 0); FIGL_LAST / ITML_LAST, as TUNE_LAST, is the base for
  "(geändert)", *Speichern* and *Standardwerte*. A step back to the preset's value makes it the preset again. A slot
  saved from *Gleich schnell* has its fixed *Tempo* values, no "Auto".
- **Storage:** entries 48..55 (LIST_BASE 23F4h): 2 x 8 slots of 5Ah bytes (36 words, name 16, filled). In entry 56
  behind the old own cells: LIST_MARK `LOT8` (2A24h), FIGL_LAST, ITML_LAST, OWN_LIST. Without the mark
  (`lists_defaults`, once): slots emptied, the old *Eigene* values other than *Standard* become slot 1, unnamed
  ("Eigene 1"), and a chosen *Eigene* is that slot. The size of settings.dat is the same.
- **Layout:** the places of the tuning page for all three (columns, y, the texts under the list, the buttons:
  *Zufall* −270, *Bearbeiten* −90, *Zurück* 270; asserts in consts/presets.py). The edit pages have the tuning page's
  five buttons at y 510 / 548 and only the preset's name as title. *Zurück* from an edit page puts the cursor on
  the chosen entry.
- **What still differs:** *Weiter* only on the tuning page, so Enter on an entry goes to *Bearbeiten* in the other two (1.14-pre156; *Zurück* before);
  the question page shows the slot's values only for the tuning class (29 and 36 values are too many); the page of
  an item's strengths has only *Zurück*; the tuning page has its own builder (`pick_build`, values and *Am
  Limit* lines), the two lists share `list_build`.
- **Wide names:** 15 W are 235 pixels, a column is 172. `name_wide` adds up `name_widths` (`name_width` in
  consts/tuning.py); above NAME_WIDE (178) the lists use TXT_PICK_SMALL (scale 0.38), the titles
  TXT_EDIT_TITLE_SMALL / TXT_EDIT_CHANGED_SMALL (0.7). Also on the tuning page, which had the same fault. Such an entry reacts to the mouse only over its smaller text (12 px instead of 18).
- **Grid:** more than three strengths are two lines, then without "Enter oder Klick" (TXT_ITEMD_LINE2): three lines
  came within 14 units of the buttons. Up from the first cell reaches *Alle Items* in 4 presses (2 before).
- **Tests:** tests/test_own_slots.py; `own_slots.py` (the game), `menu_markers.py` with the slots.

## Built: *Zufall* (1.14, point 5)

(Until 2026-12-19 it was an entry under *Eigene* in the lists of *Fahrer* and *Items*, FIGL_RANDOM and ITML_RANDOM; now the
button FIGL_ITEM_RANDOM / ITML_ITEM_RANDOM, text 751.)

The user (2026-12-14): "allow to pick a random preset (should be added to all 3 places: tuning,
Gegner, Items)", "like the Zufall Meisterschaft, so it just selects a random one", "not when the
race starts. right after selecting Zufall it jumps to the randomly chosen one".

- **Where:** a button at the left end of the row on all three pages, not an entry: the own column holds up to nine
  entries (eight slots and *Geändert*), a tenth would sit at y 358 on the values line at 372. The row of the tuning page is *Zufall*,
  *Bearbeiten*, *Weiter*, *Zurück* at x −270, −90, 90, 270 (at ±300 a selected end button's » «
  came within 8 px of the screen's edge). Texts: 751 the button (`t["random"]`, *Zufall* /
  *Random*); the lists' names and descriptions at NAME0 / INFO0 + the *Zufall* entry.
- **An item, never a value:** FIGL_N / ITML_N still count the entries a choice can hold (*Eigene*
  and the presets: the save's checks, the preset tables, `chars_convert`). FIGL_RANDOM = FIGL_N
  and ITML_RANDOM = ITML_N are the numbers of *Zufall* in figl_tab / itml_tab, FIGL_ITEMS /
  ITML_ITEMS the items (`list_build` / `list_input` count these: L.N). PICK_ITEM_RANDOM =
  PICK_ITEM_BACK + 1 (last in item order, first in the row; PICK_ITEM_HEADS and on moved up one,
  PICK_NAV_N + 1). The texts of *Fahrer* moved: names 880..890, descriptions 891..901, the line
  902..910, headings 911..914, title 915, button 916 (was 890.., 900.., 909..).
- **The draw:** `random_preset` (payload/chars_list.py, `emit_random_preset`; model.random_preset):
  eax = n built-in presets, edx = the one chosen now; rand(n − 1) (RAND_MOD 0x4922D0), and from the
  chosen one on +1; rand(n) when none is chosen (*Eigene*, an own slot, −1). The lists pass
  entry − 1 and add 1 back; the tuning page passes `tune_match` (n = 20).
- **What Enter does:** lists: `list_input` checks the entry for L.RANDOM before `L.choose`, then
  `chars_choose` / `items_choose` with the preset drawn, the click, the page anew; without a
  `select_item` the build's own search puts the cursor on the chosen entry. Tuning:
  `pick_update_random` → `tune_preset_ptr`, `TUNE_LAST`, `preset_load`, the click, the page anew
  (`tune_match` prefers `TUNE_LAST`, so the cursor lands on the one drawn even if another preset
  had the same values). The same code as Enter on the preset: achievements (*Profis*,
  *David gegen Goliath*), the highscore lists of own settings and of the presets, the preset
  phantoms see only the preset drawn.
- **Measured** (`zufall_test.py`, runs/zufall_de, zufall_en; 6 to 9 draws per list): never the
  same one twice in a row, the cursor on it, green, its description or values line; *Eigene*
  after the draws brings the own values back. Races: tuning *Federleicht* gravity −29.43, *Wahnsinn*
  −58.86, *Mondrakete* −9.81 (as the preset); *Fahrer* *Chaos* and *David gegen Goliath*: every
  kart's km_size as the preset (yours: *Du*); *Items* *Chaos* and *Schwache Items*: all 28 ITEM_FX
  values as `model.item_fx`. No game took the focus.
- **Pictures:** `screenshots/08-tuning-page.png` (pick_test.py's `pick_rakete.png`, English),
  `26-character-presets.png` and `28-item-presets.png` (zufall_test's `figl_on_zufall.png`,
  `itml_on_zufall.png`, English).

## Built: the line of *Items* on the pause page (1.14, follow-up, 2026-12-18)

(Until 1.14-pre180. Since then the pause page has the lines of *Erweitert*, only what is changed: `erw_lines`, see
[[mhk2-menu-extras]]. `items_text`, `opp_text` and texts 917, 918, 921, 992 are gone.)

User: "add items in the pause menu too and swap the order in the description to "Eigene, Neue
Box: 1s" (same order as Gegner)".

- **One text builder:** `items_text` (payload/items.py; was `items_line`) writes the line without
  tags into a buffer of OPP_TEXT_BUF bytes, like `opp_text`: *Pro Item* on "Eigene, Neue Box: 1 s"
  (text 992), off "Spezial: 0 %, Neue Box: 3 s" (921). An entry's name may have up to 1Fh
  characters (buffer, asserts in texts.py). Without the marker `ITEM` it shows 0 % and 3 s, as
  `items_on` takes it. The championship page prints both lines with `champ_line`
  (opponents.py, text 319).
- **Pause page:** `pause_opp` (hud.py) takes the two formats in eax and edx (TXT_PAUSE_OPP,
  TXT_PAUSE_ITEMS 917 / 918: "<br>Items: %s" in orange, scale 0.5 in the tuning class, 0.6 else) and
  adds both lines, only with GP+1Ch other than 0 and 2, the same races as `items_on`. Challenges
  go to `pause_ch` before that.
- **Layout:** the new line touched *Lautstärke Musik* in the tuning class, and lay on it in
  English, where the longest line of *Gegner* wraps. So `pause_opp` also moves every item from
  y 262 on down by PAUSE_Y_CHAMP (48): volumes 310 / 346, buttons 418 / 458 / 498. Time trial,
  duel and challenge keep 262..450. The mouse follows (it reads the items' y).
- **Tests:** `items_pause_look.py` (texts, rows and pictures: class, tuning, two players, time
  trial, duel, championship page; `MHK2_LANG=en`), `classtest.py` pause and gegner,
  `tests/test_items.py` test_line. Pictures `results/items43p`. Step `doc` makes
  `screenshots/15-pause-info.png`; `champ_own.png` is `17-championship-page.png`.

## Built: *Treffer* changes the hit's animation (1.14, follow-up, 2026-12-18, 01afb43)

The user: "when an item increases the time being slowed down, we fly the additional time in the air,
but the burned animation should be longer instead. (or not visible if hole)". The cause: a car+268h
that still ran after the animation held the kart where the reset had put it, 1.64 units up.

- **How:** km_hit of the four items with an animation (HIT_ANIM) is now at most the game's 1.0 s;
  km_hitadd[kind] = f - 1 goes into km_hitleft[kart] at the hit, in lengths of the animation.
  `spin_step` (24): above 100 % the animation runs slower from SPIN_BURNED = 1.0 s on, so the burned
  driver sits on the road for the added time; below, it ends at length x f. `hole_step` (15): above,
  it stays at its empty end; below, it runs faster. The length is read from the model, so it fits
  every character. `model.hit_seconds` / `hit_step` mirror it. The X-Feld needed nothing (2.0 s x f).
- **`fall_t`** sets km_hitleft to 0 at a drop off the track, so that keeps the game's time. Since 1.14 (the tuning
  value *Runterfall-Zeit*, since 2026-12-22 the resets of *Gegner* in every class, [[mhk2-more-opponents]]) it set (FALL_VALUE − 100) × 0.01 there in class 5 outside a
  challenge.
- **The Turbodose at *Schub* 400 % turned *Formel 1* over** (2026-12-20, the user: "kann man bei 400% turbo
  schub bei z.b. formel 1 was machen? weil man überschlägt sich sonst immer sofort (ausser ich glaub wenn man
  schon schnell genug ist)"). Cause: vehicle+268h multiplies the drive force (17.0 at 400 %, 5.0 the game's),
  which acts at the rear wheels below the centre of mass along the forward axis. *Formel 1* drives with its nose
  up (forward y 0.7 at 48 u/s on the grid straight of track 3), and the 17-fold force turned it past vertical in
  one frame (up y 0.71 -> -0.76, vy +16). Fix in `drive_grip` (0x43FB71, every class): above TURBO_NOSE 5.0,
  r = 5 / a, the point moves towards the centre of mass by 1 - r (min with the Haftung r), so the torque is the
  game's Turbodose's; the force is unchanged. `turbo_flip.py`, 3 runs each, *Schub* 400 %: fired at 60 u/s
  before flip at 0.03 s 3/3, after none 3/3, 50 units in 0.43 s against 0.53, 132 u/s at 0.25 s against 96 (the
  kart now keeps its speed); at 30 u/s before 1 flip of 3, after none, 50 units in 0.62 against 0.82..0.87.
  *Schub* 100 % identical before and after. From a standstill both builds flip (0.05 / 0.08 s) as the game's own
  100 % Turbodose does (0.08 s): that is the game's, left. Still there: the big force along the raised forward
  axis throws the kart up (vy +17, 5 units high), it lands on its wheels. Not tried: the extra force
  horizontal (would stop the jump, but changes the push on slopes). The top speed factor (+26Ch) is untouched;
  no long straight to measure it.
- **The drawn Glibberkugel on the road** (2026-12-20, the user: "grüne kugel in der strecke (insel ...
  steckt sie halb in der strecke drin)"). Its body is a sphere of radius 0.5 (0x469A40(0.5, 5) in the ctor
  0x457550), the update copies the body's centre into the model (0x4573A4, model vfunc +18h = 0x440C20:
  model+10h), and `spec_mark` scales the model around that centre (km_look, x3 special). So a ball of
  scale s sank (s - 1) x 0.5 into the road (1.5 units at 400 %) and floated below 100 %. `ball_y` lifts
  model+14h by (model+2Ch - 1) x 0.5 after the copy. The hit (1.3 from the body's centre, y x 0.25, plus
  `spec_len`) is unchanged, so the drawn centre is that much above the hit's centre. `ball_look.py`
  (Insel, 50/100/200/400 %): old 0 above the body, new -0.25 / 0 / 0.5 / 1.5 = want; pictures
  `work/items46/bl.png` (top old: the 400 % ball cut flat at the road; bottom new: whole, on the road).
- **The small Glibberkugel that does not hit** (2026-12-21; the user, video 2026-12-20 22-38-53 at 7:33: "the small
  glibberball is touched by me, but I'm not burnt"; race 20261220_224739_c4_t0, Größe 0 % set at video 1:00).
  - Seen: a small ball lies ahead, the kart drives up at 13 km/h and the ball stays just in front of it, pushed
    along. The race data shows no Glibberkugel hit on the player in that race. The 5 hits fit a rocket, a Fakebox and the like.
  - Cause: the body stayed a sphere of 0.5 at every *Größe*. The reach is 0.79 + 0.51 s (1.3 at 100 %).
    A kart meets the sphere at about 0.64 + 0.5 = 1.14 from the front. So below about 69 % (0.92 at 25 %, 1.05
    at 50 %), the kart's body pushed the ball away before the hit.
  - The sphere's radius is its geometry's +4Ch (0x4D4230(geom, r)). From the ball: [[[[ball+50h]]+4]] = the
    geometry, 0.5 there. Written while the race runs, the body sinks to the new radius.
  - `ball_y` (every update): s = model+2Ch. Above 1: the lift as before. At or below 1: the radius 0.5 x s, no lift.
    At 0: the radius BALL_R_MIN 0.01 and age BALL_GONE_AGE, so the game removes it on its next update.
  - The mass (5) and the inertia of 0.5 stay.
  - `ball_touch.py` (Moorhuhn X, *Reichweite* 0 % so the ball lies near the kart; quarter throttle, steered at it), 25 and 50 %:
    - Before: 0 of 10 runs hit, nearest 1.03..1.36, the ball moved up to 26 units while the kart was within 2 of it.
    - After: 6 of 10 hit at 0.89..1.13, the ball moved at most 0.4 before. The 4 misses: the kart went 1.3..1.7 to the
      side or never came near (steering), the ball was not pushed.
    - 100 %: radius 0.5 on both builds, hits at 1.13..1.43 (misses: the ball rolled away).
  - In the user's video the ball looked a fifth of the normal size. A 0 % ball draws nothing in the sandbox (pictures
    `work/ball0/b0_*.png`), so that race's ball was probably above 0 % (not found out; the video is black from
    1:22 to 5:10).
  - Other items at 0 %: the Fakebox and the X-Feld are scale 0 (nothing drawn) and ITEM_NEVER (no hit), with no body.
  - The Wurfloch at 0 %: the disc's size is 0, nothing drawn, no garbage from the draw's -0.5 / size, no crash, and
    a kart drives over it without falling (`work/balltouch/hole0.py`).
  - `ball_look.py` now wants a lift of max(s - 1, 0) x 0.5: 25 / 50 / 100 / 200 % ok on Insel.
- **The Blaulicht at a high *Schub*** (2026-12-21, the user: "power dose is ok that no nose lift, was the same done for
  siren too?").
  - `drive_grip` reads vehicle+268h for every power-up, so the Blaulicht (2.5, 7.0 at 400 %) is limited the same way
    as the Turbodose above 5.
  - `ITEM=2 turbo_flip.py`, *Formel 1*, track 3, 3 runs each, old (9f746d7^) and new build:
    - Fired at 30 u/s: no flip at 100 % or 400 %, on either build.
    - Fired at 60 u/s: flips after 0.17 s in about 2 of 3 runs at 100 %, at 400 % and with *Schub* 0 % (no extra
      push at all), on both builds. That comes from *Formel 1* at 60 u/s on that stretch, not from the Blaulicht.
  - Nothing changed.
- **A set-back during an X-Feld's brake** (2026-12-20, the user: "komischer start mit doppel reset", race
  20261220_160453 farm: X-Feld at 210 km/h at t 63.62, off the road, crawling at 2 u/s with full throttle
  under the brake of *Treffer* 400 % (8 s), the respawn helper's reset (the reset key probably) at 70.22,
  fall at 2.3 u/s at most, second set-back at 71.76 = the brake's end). The handler of "reset car" (0x431046,
  esi = car+2Ch) left car+268h and car+26Ch: the car update damps x 0.96 per frame, the chooser skips a kart
  in animation 20 while car+268h > 0 (0x42D886, so no landing and no `land_air`), and with 26Ch and car+268h
  <= 0 it posts "reset car" (0x42E24B). The game's own 2 s do the same. `back_end` sets both to 0 at the
  set-back, in every mode. `xfield_back.py` (track 3, reset posted 1 s after the hit): old 2 set-backs and
  7.36 s / 1.37 s in animation 20 at 400 % / 100 %; new 1 set-back, out of animation 20 after 0.40 s
  (also 50 %). Pictures `work/items46/xb.png`: old the kart hangs above the road, new it stands on it.
- **The hole's sound** (2026-12-20, the user: "sound loch zu spät"): the hit plays `PBH_hit` at once
  (0x431849, 3D at the kart), but `sfx\pu\pbh_hit.wav` (22050 Hz mono, 2.907 s) is silent for its first
  0.783 s (sample 17262). At *Treffer* 25 % the drop lasts 0.32 s: back on the road before it sounds.
  The sound engine: AudioEvent instance (0x488CA0 makes it; vfunc +28h only sets +14h "to play"),
  0x489540 gives it a voice (+38h, vtable 0x59F8F4) and plays it at 0x489594 if its volume +24h > 0;
  the voice's play 0x484620 = Stop, SetCurrentPosition(0), Play on its IDirectSoundBuffer (voice+40h;
  every sample is its own static buffer, only the music streams, 0x489280). `hole_snd` (0x43186B,
  after the play) notes the instance (km_sndi), 0.783 x (1 - f) / 2.907 (km_sndk) and the clock;
  `snd_skip` (0x489594) after the voice's play: GetCaps, SetCurrentPosition(bytes x km_sndk, & ~3)
  (km_sndp for tests), within 0.5 s of the hit. 0x48959C was the first site, but 0x4895A0 inside it is
  a jump target: the game crashed at the race start (patch-check does not see jump targets).
  `hole_sound.py`: Treffer 0 / 25 / 50 / 75 / 100 / 200 %: drop 0.02 / 0.33 / 0.65 / 0.97 / 1.28 / 2.55 s,
  the sound from 0.00 / 0.20 / 0.39 / 0.59 / 0.78 / 0.78 s after the hit (position 34524 / 25892 / 17260 /
  8628 / 0 / 0 bytes). Test games' sfx volume 0 still plays the voice. Not heard by ear.
- **`hold_y`:** above 100 % a kart hit in a jump falls to the road; at 100 % and below it hangs as in
  the game.
- **The X-Feld's flag:** away from 100 % `hit_t<kind>` clears car+26Ch, or a Fakebox during an
  X-Feld's brake would end after 1.0 s at any *Treffer*. At 100 % that stays as in the game.
  While the flag is set the game does not run the step of the animation (`hole_step`, `spin_step`) at all: clearing it there
  came too late (tried 2026-12-21). So `fall_t` clears it too (*Runterfall-Zeit*), and `xfield_flag` (XFIELD_FLAG_SITE 0x4316F3)
  does not set it for an X-Feld that hits during a longer or shorter hit or fall: before, a Fakebox at 400 % ended after
  8.65 s instead of 12.0 s, a Wurfloch lasted 8.65 instead of 5.1 s (`combos_brake.py`).
- **A hit during a fall** (user, 2026-12-21: "Longer time wins"): the kart is set back at the later of the fall's end
  (*Runterfall-Zeit*) and the hit's (*Treffer*, from the hit). `fall_t` writes km_fall: 2 (FALL_OWN) when *Wasser / Abgrund* (then *Runterfall-Zeit*) is not the game's or
  any variant with a chance of the five items that stop a kart has another *Treffer* than 100 %, else 1; a hit outside of a fall
  writes 0, so a drop into a Wurfloch stays a hit.
  - km_fall 1: the handler runs as in the game (there the hit always ends later: 1.8..3.0 s, the hole 1.12..1.44 s
    anew, the X-Feld 2.0 s, against a fall of 1.12..1.44 s).
  - km_fall 2: `hit_fall`: the hit's length on the drop's clock (`fall_hit_len` per character x (1 + km_hitadd), the X-Feld km_hit; x 1.25)
    against the rest of the drop; km_hitleft gets what makes animation 15 end at the later one (below 0 when that is before the
    animation's end). It ends the power-up (0x42CEB0), clears the item (car+270h/274h/278h = -1, -1, 0), and returns behind the
    handler's hit (HIT_FALL_ENDS 0x4312C5, 0x4314E9, 0x43169A, 0x431755, 0x4318AB): no animation 24, no second drop, no
    particles, no burned driver, no sound. The model: `model.fall_hit`.
  - A kart with a Schutzschild or Blaulicht in the water takes no hit, as on the road (the handler's test of car+274h).
  - **The other order, a fall during a hit** (user, 2026-12-21: "Yes, same rule"): `fall_t` (at the start of the fall, the kart still in the
    hit's animation) takes what is left of the hit (`hit_rest`): the X-Feld's timer car+268h while its flag is on, else in animation 24 its length x
    (1 + km_hitleft) - its time. In a race of FALL_OWN km_hitleft of the drop becomes the larger one of the fall's and rest / drop length - 1
    (`model.hit_then_fall`), the X-Feld's flag goes off. `fall_own` says whether the race has its own times.
    - km_fall 3 (FALL_HIT): a fall with a hit in it, in either order. While it runs `border_drop` keeps the border (kind 4) from ending it.
    - The border set a hit kart back at once. Now `border_drop` turns it into a fall (edi = 3, km_fall 4 = FALL_BORDER until `fall_t`)
      that lasts until the hit is over; the game plays the sound of a fall there.
    - A kart in a Wurfloch's drop does not fall (0x431B81 asks for animation 15): that hit keeps its own time.
    - With everything at 100 % a fall still cuts a hit short, as in the game; an X-Feld's brake ends such a fall after 1.0 s.
    - Measured (`hit_fall_test.py`, 36 races on Sumpf and Ägypten, falls 0/100/200/400 % x *Treffer* 50/100/400 %, falls early and late in
      the hit, variants of 25/100/300 %, from the air, onto the border, one and two players, other classes): 2,406 hits with a fall (Fakebox
      1,011, X-Feld 997, Glibberkugel 306, Lenkrakete 92; 124 of players; 349 hit again in the fall; 365 at the border; in 1,372 the hit
      ended later). All at the later end within 0.05 s; two of them (X-Feld, Sumpf) sank onto the border and came
      back at the hit's end, as meant there. The first order again (`fall_hit_test.py`): still right.
  - Why the whole race decides and not the single item: a first cut let a 100 % item in a 100 % fall run as in the game. Then the
    kart was in the hit's animation, out of the fall, and a second hit with *Treffer* 25 % ended it early (`--variants 1` found it).
  - Measured (`fall_hit_test.py`, 31 races on Sumpf and Ägypten, falls 0/100/200/400 % x *Treffer* 50/100/400 %, early and late hits, two
    hits, variants of 25/100/300 %, one and two players, other classes): 2,364 falls, 1,441 of them hit (Fakebox 441, X-Feld 413, Wurfloch 346,
    Glibberkugel 122, Lenkrakete 119; 78 on players). All at the later end to 0.03 s, but for 73 that the game's own reset plane
    ended (unhit falls at 100 %, and races with everything at 100 %; 15 of 91 hit falls there, 18 of 96 in the build before).
    The build before at 400 % / 100 %: 16 of 19 hit falls wrong in time or with a second animation (a Wurfloch: 2.53 s instead of 5.12).
  - At 0 % the fall is over in one frame and a kart that is being set back takes no hit: nothing to measure.
- **A Lenkrakete that hits its own thrower is the game's** (seen in `combos_matrix.py`, 2026-12-21): without a target the missile always asks for the
  kart in first place ([0x5E8520]+38h, entry 0) and locks onto it when that is up to GS+38h ahead of it on the track (0x457DAB..0x457E93); it never
  asks who fired it. So the leader's own missile comes round to it, fired forwards or backwards. `own_missile.py`, 60 s each: 150 cc
  forwards, backwards, Mondrakete forwards: 9, 10, 14 hits on the thrower now, 5, 8, 14 on b8ed893. Not changed; the matrix no longer
  calls it a failure ("own").
- **The reset plane during a longer drop:** `border_drop` (BORDER_SITE 0x431B43): while animation 15 runs longer than the
  game's, a contact with a surface of kind 4 (collision_border) does not set the kart back at once.
- **Measured** (`items_hit.py`, 60 and 200 FPS the same within a frame), until the reset, Moorhuhn:
  Fakebox 50 / 100 / 200 / 400 % 1.5 / 3.0 / 6.0 / 12.0 s, Wurfloch 0.64 / 1.28 / 2.56 / 5.12 s;
  Lenkrakete and Glibberkugel 100 / 200 % 3.0 / 6.0 s; X-Feld 50 / 200 % 1.0 / 4.0 s. 0 %: 0.02 s.
  Characters 1..6 at 200 %: 2 x their own length. Never more than the reset's 0.33 s above the road.
  Also right: the computer kart, player 2, a special item, a second hit (its time starts anew), a hit
  while driving, in a jump, right before the race end.
- **Long races** at 400 %, five attack items only, *Neue Box* 1 s, 55 to 75 s: 50 karts on tracks 0,
  2, 5, 11, 30 on track 8: no crash, no stuck kart (standing in traffic at most 5.4 s, at 100 %
  5.9 s), every hit within 0.03 s of `hit_seconds`, but for two: one ended by the X-Feld's flag (then
  fixed), one Wurfloch hit of a computer kart after 2.07 instead of 4.48 s, most likely the
  wrong-way reset (0x438807), seen once in about 240 hits and left as it is. Tracks 0 and 8 ran on the build before the flag fix.
- **The seconds on the page:** *Treffer* stays in %, its explanation has the range: see the next section.
- **Not checked:** slopes on purpose (only as they come up in the long races), a finished 3-lap race
  at 400 %, 50 karts at 200 FPS.

## Built: *Dauer* in seconds, *Treffer*'s range (1.14, follow-up, 2026-12-18 / 19, 4cacc50 and 26db4b1)

The user: "change the values for items from relative to absolute. is this possible for all values?", "Dauer+Liegezeit
should be seconds [...] Grösse, Schub stays in %.", "keep Alle Items in %". 4cacc50 had *Treffer* in seconds too
(Moorhuhn's, the others in proportion). After hearing that the times differ per character: "then we should keep
percentage for it and show a short description about the 100% time in there (not all characters in detail, just the
range". So only *Dauer* (and *Liegezeit*) is in seconds.

- **The cells of *Dauer* hold hundredths of a second** (`ITEM_SECS_STD` in `consts/tuning.py`): Blaulicht 800,
  Schutzschild 1500, Turbodose 500. Every 25 % is a whole number, so % → cell (`item_from_pct`) → % (`item_pct`)
  never rounds. The page shows tenths (`secs_text`, `model.item_secs`): the Turbodose of *Chaos* "7,5 s".
- **Range and steps:** 0 .. 4 x the game's time, 1 s. `tempo_add_item` (`model.item_step`) steps every cell and row of
  *Alle Items* to the next multiple of its step.
- **tune_rows** has each cell's range, step and game's value (`item_cell_table`); `cell_std(a)` gives the offset.
  `item_std` and `item_100` are gone. `items_fx`: f = cell / the row's default (`fidiv`), exactly 1.0 at the game's value.
- **Alle Items** is in %: `item_pct_of`, `item_col_eq` and `items_edit` (each cell = its own time x the %).
- ***Treffer*'s explanation** names 100 % as a range over the characters: "100 %: wie im Spiel, 1,8 bis 3 s, je nach
  Fahrer." (Wurfloch 1,1 bis 1,4 s, X-Feld 2 s, *Alle Items* 1,1 bis 3 s, "je nach Item und Fahrer"). `hit_range` takes it
  from `hit_time` (HIT_ANIM_LEN, HIT_XFIELD_S), which `model.hit_seconds` uses too.
- **Save:** `ITM6`. `tune_defaults` converts the cells and the own ones once: `ITM3` gets *Nie* in *Liegezeit*, then as
  `ITM4`: *Dauer* from %; `ITM5` (only the build of 4cacc50, which the hook put into the user's games): *Treffer* from
  hundredths to the nearest 25 % (`item_unsecs`, ITEM5_HIT_STD). Presets are in % (`item_preset_values` converts).
- **Size:** 36 cells in one block, dwords: 144 bytes, twice (entry 57 +10h, own copy in entry 56). No value is above
  6000, so a slot needs 36 words = 72 bytes.
- **Texts:** 998 the format "Dauer: %s", 999 free again, 736..743 the explanation per item of *Dauer* and *Treffer*
  (`TXT_ITEMD_TIME_INFO`); `TXT_ITEMD_INFO0` + column is *Alle Items*' for these two.
- **Measured** (60 FPS test build): car+278h right after the fire at half / the game's / twice: Turbodose
  2.43 / 4.93 / 9.93, Blaulicht 3.93 / 7.93 / 15.93, Schutzschild 7.43 / 14.93 / 29.93. Hits until the reset at 50 / 100 /
  200 %: Fakebox 1.52 / 3.01 / 6.01, Wurfloch 0.65 / 1.28 / 2.55, X-Feld 1.02 / 2.02 / 4.01, at 100 % the same as with
  *Pro Item* off. `fx`: every value as `model.item_fx`.
- **Checked without a race:** the pages in German and English, the steps to both ends, the presets, *Alle Items*, saves
  written by 18b1d61 (`ITM4`) and 4cacc50 (`ITM5`) (`items_secs_save.py`), one of `ITM3`.
- **Highscore lists:** `items_custom.py` with `--peritem` (150 cc championships of 4 races, run on the build of 4cacc50, `items_custom` did not change since): the Wurfloch's *Treffer* away from the game's put the 10 points into the custom list (44). At *Standard* the custom list stayed empty (10 points do not enter the usual list, full with 40 each in the fixture).
- **Not checked:** two players, 200 FPS (the effects behind f did not change).

## Built: the blink, the owner, the Wurfloch's disc (1.14, follow-up of point 2, 2026-12-14)

The user, 2026-12-14: "use a more prominent way, maybe to glow special items themselves. the
current way is not obvios enough. also it still blinked when no item was there sometimes" and
"larger hole should also get a larger hitbox, same for other items. maybe the position to put
it much be changed that I'm not hit immediately by putting my own item".

- **The blink.** km_spec is left at 1 when the finish clears the held item: SetPhase(5)
  (fn 0x42D230) writes car+270h / +274h = -1 without ActivatePowerUp (0x42D320), which would
  clear it. With Hud+38h (shown) = car+270h = -1, `glow_icon` drew the tile. It now also needs
  car+270h >= 0. Checked with `blink`: km_spec 1 and car+270h -1: no tile; with a Fakebox: the tile.
- **The bubble (built in 9c02799, removed in 77adb8e).** The user, 2026-12-14: "for special
  items, I just meant the HUD, not how they look like on the track". It was the Schutzschild's
  model around every special element and around a kart with a special Schutzschild. Its
  findings stay useful for a model drawn on the track. The model class: ctor 0x4767A0, size 94h,
  vtable 0x59E524. Its fields: +10h position, +1Ch rotation, +2Ch scale (3 floats), +70h the
  clump. Its vfuncs: +18h set position, +20h set rotation, +28h distance to the camera, +2Ch
  draw, +30h update (ret 4), +40h clone, +0 delete. Prototypes: [0x5E8800] Sheild3.dff,
  [0x5E8804] FlashingLight.dff, [0x5E8808] the UV matrix. They are made at the race load and
  freed at the race end (fn 0x42BFA0, called at 0x403999). See-through models go into the
  renderer's queue through fn 0x47C650. The elements' draws: hole 0x455480, Fakebox 0x456120,
  ball 0x456EC0, X-Feld and rocket 0x4577C0. The code was `mark_draw` with a pool of 32 clones
  (km_mark, km_mproto, km_mpool) and `mark_free_all` at 0x403999. It is all gone; the call at
  0x403999 is the game's again. The step `mark` of items_special.py is gone too (2026-12-21).
- **Tried, not taken** (pictures in `sandbox/results/items43s/mark` and `mark2`):
  particles of the race's particle systems ([0x5E87F8] "explosion1", [0x5E87F4]
  "explosion2", [0x5E87FC] "slime"; the game's emit pattern of 0x4311DE: system vfunc +40h ->
  emitter, PS_NEW 0x4671F0 -> particle or 0 when full, particle vfunc +1Ch offset, +18h place)
  at 12 a second from the updates: small and short, hardly visible at race speed. The
  Blaulicht's light [0x5E8804] the same way as the bubble: not drawn. A bubble around a kart
  with a special Turbodose or Blaulicht: works, but looks like a Schutzschild; left out.
- **The hit (measured with `edge`, units beside kart 1's centre, the item put there):**
  Fakebox 0.31..0.5 stock, 2.4..3.0 special (look: 0.35 and 1.05 half a side + about 0.6 of the
  kart); X-Feld 1.5..2.0 stock, 5.25..6.0 special (look 1.38 and 4.14); Wurfloch 0.9..1.4 stock,
  3.9..4.8 special (the game's 1.6 in 3D on the element's +10h, 0.56 above the kart's centre;
  since 77adb8e the hole's disc, see below). The special reach is the stock one plus reach x (3f-1)
  (km_lensx): already larger than the look, no change. The race has items of the computer
  karts too, so a try can miss by chance (one run gave 1.31..1.5 for the special Fakebox, a
  repeat 2.44..2.62); repeat a bisection before trusting it. The Glibberkugel's edge cannot be
  measured this way (the ball rolls away from the spot).
- **The owner.** spec_len: a special element does not hit its owner while the race clock
  minus its birth (+8 behind the factor) is below OWNER_GRACE 1.5 s (the distance + 10000);
  after that the owner gets the special reach like every kart. A stock element keeps the
  game's rule (the owner with the stock reach). Special drops behind go farther back
  (SPEC_DROP: the x of the offset pushed in fn 0x4022C0: ball rear 0x4023CD -3 -> -8, Fakebox
  0x4024BE -2 -> -7, X-Feld 0x402607 -3 -> -8, hole rear 0x4028C6 -3 -> -10; the kart's x is
  its forward axis). At -7 the special hole still held the camera (about
  5 behind, 2 up): the lower third of the picture black; at -10 it is clear.
- **Measured (`owner`, `grace`):** no own hit from any special item, standing or at 40 u/s
  (closest: Fakebox 6.9, X-Feld 7.9, hole dropped 9.9, ball rear 8.1; a special hole thrown
  forward at speed: driven through at 0.6 units, no fall). `grace`: special Fakebox, X-Feld,
  Wurfloch put on their owner 0.5 s after the drop: no hit; 2.0 s: hit. Stock: hit both times.
- **A Glibberkugel thrown forward** started 3 units ahead of the kart, inside the reach of a 400 % kart: hit after 0.00 s. `ball_ahead` (0x4023D4, `model.ball_ahead`)
  adds 0.8 x (size - 2) above 200 % (2026-12-30; 200, 250, 300, 350, 400 % checked: no hit). Reach of a standing kart, 25 / 400 %: item box 0.4 / 2.7, Fakebox 0.4 / 2.7.
- **Open (not changed, the game's or 1.14's):** a stock Wurfloch thrown forward at 40 u/s hits
  its owner (closest 1.8; the owner drives into it). Once (of three runs) a stock Wurfloch
  dropped behind at 40 u/s hit its owner too (closest 1.85) - possibly the thrower's speed of
  1.14 (HOLE_FWD_K) also given to the rear drop; not traced.
- **The Wurfloch's disc (77adb8e).** The user: "as soon as the center of my kart touches it, I'd
  fall into it in normal physics. so it should be here too". The drawn hole is not the 0.45
  sphere blackhole.dff (that is hole+64h, a small model in the middle, scale 1, constant). It
  is hole+60h, a **ProjectedTexture** (vtable 0x59EA2C, ctor 0x47A860, size 60h, draw 0x47A600,
  set-up 0x47A300), which projects hole.bmp (alpha hole_alpha.bmp, 128 px, a disc of radius
  60..62 px, so 0.95 of the half width) onto the road. Its fields: +2Ch the texture, +30h = 1,
  +31h 0 = rebuild the frame (the game writes it at 0x45588B), +44h 1.0, +48h 15, +4Ch 50,
  +50h 10, +54h the size. The texture matrix at 0x47A40F scales x and z by -0.5 / size, plus
  0.5, so the square spans +-size and the disc's radius is 0.95 x size. The size is hole+5Ch,
  written to +60h's +54h. It grows 10 a second up to GS+60h: 2.5 stock; x 3 special; x *Größe*
  through the GameSettings copy. The hit (0x455946, spec_len4 -> item_len_edi) now zeroes the y
  of the vector hole - kart (built anew per kart, unused after the compare) and compares its
  length with HOLE_RADIUS 0.95 x hole+5Ch (`hole_r`, the label `spec_len4_stock` for both),
  in place of 1.6 / km_lensx. The owner of a special hole keeps the 1.5 s grace; a stock owner
  has none, as in the game.
  - Measured with `holeedge`. The hole is moved beside player 1 after it has grown and after
    the grace: its +10h, and +10h of both models with +31h = 0. Then the distance is halved
    (EDGE_TRIES 6).

    | Case | Falls up to | No fall from | Disc radius |
    | --- | --- | --- | --- |
    | Stock | 2.34 | 2.43 | 2.38 |
    | Special | 6.91 | 7.15 | 7.12 |
    | *Größe* 50 % | 1.16 | 1.21 | 1.19 |
    | *Größe* 200 % | 4.59 | 4.76 | 4.75 |

    The fall picture `hole_200_stock_player_fall_4.59.png` shows the kart's centre on the disc's
    edge. `holeside` + `disc_ratio.py` (a special hole beside the kart, size 2.25 and 3.0): the
    black runs give R = 0.94..0.97 x size. At small sizes the disc is cut off by the kart in
    the picture (R/d too low), so use 30 % and up.
  - **The drop (hole_drop, in place of SPEC_DROP's push at 0x4028C6):** x = -max(3 stock /
    10 special, HOLE_RADIUS x GS+60h x (3 if special) + HOLE_DROP_GAP 0.6). With *Größe* 200 %
    a stock hole (radius 4.75) at the game's 3 swallowed its own kart at once, because a stock
    item has no grace. The stock hole at 100 % keeps the game's 3 (2.375 + 0.6 < 3).
    `holedrop`, player 1 standing, each case "no fall":

    | *Größe* | Stock | Special |
    | --- | --- | --- |
    | 100 % | 2.88 back | 9.92 back |
    | 200 % | 11.32 back (radius 4.75) | 14.94 back (radius 14.25) |
    | 400 % | 10.04 back (radius 9.5) | 29.19 back (radius 24.21) |

    The distances are larger than the drop's x because the hole rolls on after the drop.
  - **Changed for the stock game too:** the original reach is 1.6 in 3D, about 1.5 on the
    road. The new one is 2.38. Computer karts that cross a hole fall in more often. In the
    `holeedge` runs with 18 karts, kart 1 behind player 1 on the grid fell into the dropped
    stock hole: the hole closed, and the tool's write failed. Hence `holeedge` races alone
    (karts 1, which the game takes as its own count).
  - Not checked: other tracks, slopes (the height is ignored; on a slope the projected disc and
    the flat test may differ a little), the 2P split screen with a hole.

## Two bugs of large special items (the user's race of 2026-12-19, fixed 2026-12-20)

The user drove with *Größe* 400 % and special items at 70 %: "400% special glibberball hittet mich
selbst", "loch nicht mehr gross genug gerendert?". Both came back in the sandbox on the build before the fix.

- **The ball hit its owner in the same frame.** `item_born` wrote the birth time only for the kinds
  of `LIFE_HOOKS` (Wurfloch, Fakebox, X-Feld). The Glibberkugel's +5Ch+8 held whatever the heap held
  there (measured 88 to 258). `spec_len1` reads it for the owner's 1.5 s: garbage above the race clock
  protected the owner for too long, garbage below clock - 1.5 not at all. At 400 % special the reach is 15.6
  and the ball starts 3 ahead, so the hit came at 0.000 s. Clock set to 150 s: 6 of 6 shots hit
  the owner before, 0 of 8 after. Now `item_born` writes it for all five kinds. **Why the tests missed it:**
  they fired early in a race, where the garbage was above the clock.
- **The hole's drawing.** The ProjectedTexture collects its triangles in a box of +-10 (+50h; +4Ch 50 more
  along the axis) and paints only those. Size 30 needs +-30. It also drops every triangle whose three corners
  are above the hole (0x479FE6), so nothing uphill was black, and it keeps walls (normal x axis = 0), so a
  fence in the disc was black from top to bottom. Fix: `hole_box`, `hole_face`, `hole_above`
  (consts/extras.py, HOLE_HIGH). `item_geo.py`, size 30, 20 places per track on all 8 tracks: 0.0 % of the
  ground the hole hits is undrawn, no walls (before, Moorhuhn X: 94 % at worst, all 20 places bad).
  Up to 4879 triangles at once (the draw's limit is 65536 vertices).
- **The height.** The hit ignored it, so a hole also swallowed karts that jumped over it or drove on
  another level. Now at most HOLE_HIGH 1.6 + HOLE_SLOPE 0.5 x the flat distance; a triangle with no corner in
  there is not drawn. `item_holehit.py`: 8 of 8 places right, size 2.5 and 30 (before: 3 of 8 wrong).
- Remaining: a triangle that has one corner in that height is drawn whole. On Burg, with its levels, a part
  of the ground above or below the reach is black but does not hit.
- `item_geo.py` first reported 0 % missing while the uphill part was not drawn, because its truth went through
  the same filters. Its truth now switches them off.

**The reach of a large item** (2026-12-20, second commit). The whole reach grew with *Größe* and for a special item,
the look only with its drawn half. Decision: only the drawn half grows (`ITEM_HALF`: Fakebox 0.35,
X-Feld 1.38, Glibberkugel 0.51 at 100 %), the rest of the game's reach (0.6 to 0.8, the kart's part) stays:
`FX_KM_LEN`, `model.item_reach`. `item_reach.py`, first hit from the side, kart 100 %, before -> after:

| | normal 100 % | special 100 % | special 400 % |
| --- | --- | --- | --- |
| Fakebox | 0.93 -> 0.93 | 2.92 -> 1.67 | 11.9 -> 4.67 (drawn 4.2 to each side) |
| X-Feld | 2.0 -> 2.0 | 5.83 -> 4.75 | 23.8 -> 17.1 (drawn 16.6) |

- *Größe* 0 %: `ITEM_NEVER`, no hit at all (before: the kart's part was gone too, the same).
- The owner of a normal item has at most the game's reach (a smaller item: the smaller one).
- The drop behind (`emit_drop`, `model.drop_distance`): a special one lands its reach + 0.6 back, at least the 7 to 10
  from before (X-Feld 400 %: 17.8). A kart above 100 % drops every item 0.6 (s - 1) farther back: at 200 % a Fakebox
  came 2 behind with a reach of 1.6, and a kart that rolled back drove into it after 0.07 s.
- **Thrown slower than the kart.** With *Reichweite* below 100 % the owner drove into the own normal Glibberkugel 0.05 s after the
  throw (19 times in a 60 s race at 0 %; now 0). `ITEM_SPEED`: such a normal ball or Wurfloch has the 1.5 s too.

**The matrix** (`item_matrix.py`, 2026-12-20): 613 races of about 36 s, 66,000 items fired, 25,600 hits, at 60 and
200 FPS, some with the race clock from 150 s. 15 axes: track, 7 / 31 / 50 karts, one or two players, the player's and the
others' size, special %, each strength, Liegezeit, *Neue Box*, improved driver, 9 tunings. Every pair of
values at least once (77 cases per list: round 2 at 60 and almost all at 200 FPS, round 4 on the final build), the rest
random. No crash, no NaN, no item that stayed too long, at most 116 elements and 79 of 131 body slots.
On the build before the fixes it reports the own hit, the hits far outside and the undrawn hole; each other check
but `slots` was seen to fail with `--fault`. What it found:

- The own ball with *Reichweite* below 100 % (above).
- **A kart set back stayed untouchable.** Animation 20 refuses hits and ends with the landing (7), if the kart was more
  than 0.3 s in the air (car+2B0h, 0x42DAE9). The fall of 1.64 units takes 0.42 s; at *Schwerkraft* 300 % 0.25 s, for
  a 200 % kart on a slope less than 0.3 s too. Then 20 stayed until another animation came: steering above 3 u/s, or
  the idle one after seconds (3.6 and 5.5 s measured). `land_air` adds 0.25 s in animation 20 of a running race: 0.25 s now,
  all other cases as before (0.42 / 0.38 / 0.45 s at 100 / 200 / 50 %).

Seen and left as it is:

- A **normal** item of one's own still hits at the throw when the kart tumbles (nose up or backwards): the place 3
  ahead or 2 behind turns with the kart. The game's rule, no exemption there for normal items (about 1 of 1600 throws).
- Karts that **jump out of the track's world** fall on, up to 1800 u/s with much *Anpressdruck*, until the game sets them
  back, 10 s and more later. Tuning and track only, also without items, known from the challenges. Counted as "fell".
- Player 1, driven by the test's driver with *Motorkraft* or *Gewicht* 25 %, sometimes stands at a wall ("still"): the game's stuck check is
  only for computer karts. Two of these cases run again did not repeat it.
- The first large Wurfloch of a race costs one frame of about 25 ms when it lands; its growing costs nothing.
- On Bergwerk the black also climbs the rocks beside the road: whole triangles.
- Not measured alone: the reach of the Glibberkugel in flight (the matrix checks it against its look).

**Touch and set-back** (2026-12-20, the user's race of 13:09; "fakeitem etwas zu wenig reach", "item weg wenn drauf
zurückgesetzt").

*The touch.* A reach around the middle is a circle, the Fakebox (`box.dff`, a cube of half side 0.35 that turns) and the X-Feld
(`x_field.dff`, 0.46 x its scale 3 = 1.38) are squares: a corner is 1.41 x as far. `cube_len` measures to the square
(the element's quaternion x y z w at +1Ch, inverted, through the game's 0x50AEE0), `model.cube_gap` is the same in
Python. Hit within `CUBE_KART` 0.8 x the kart's size (front 0.64, side 0.55, corner 0.85). The height counts like
a side: the square is a cube. The Glibberkugel (a ball) and the Wurfloch (the disc) stay.
`item_touch.py`: how far the item still comes between the touch of the outlines and the hit, worst of five
sides and of kart 50 / 100 / 200 % (+ late, - early), 1.14-pre113 -> now:

| | normal 400 % | special 100 % | special 400 % |
| --- | --- | --- | --- |
| Fakebox | +0.69 -> +0.15 | +0.69 -> +0.03 | +2.37 -> +0.04 |
| X-Feld | +3.42 -> -0.08 | +2.51 -> -0.08 | +11.39 -> -0.02 |

- At most 0.82 early (a 200 % kart beside a corner of the X-Feld 0.78).
- An item of 100 % and a kart of 100 % keep the game's reach: late by up to 0.27 (Fakebox) and 0.78 (X-Feld, at its corner).
- A normal item above 100 % hits its owner like any kart after 1.5 s (before: only from the game's reach, so deep inside
  the drawn box). So a normal Fakebox or X-Feld above 100 % lands its reach + 0.6 behind the kart too.

*The set-back.* The message handler refuses a hit in animation 20 (0x4310C9 and the four others), but the element
posts its delete (or closes, the Wurfloch) whatever the answer. That is also the "used up at the hit step without a hit state" of
point 1. In the video of 2026-12-20 (race time): the kart is set back into a large Wurfloch at 5:13.13, and the hole shrinks
from 5:14.90 and is gone at 5:14.94, so it closed from the first step of the set-back (2 s, the last 0.25 s shrinking);
at the next set-back to the same place (5:20.94) there is no hole. An X-Feld, in view until 4:08.95, is missing from the
first picture of the set-back at 4:11.15. Now
`spec_len<kind>` puts a kart in animation 20 out of reach. Decision for after the landing: the three placed kinds
spare the kart until it has touched none of them for `BACK_GAP` 0.1 s (`km_backt`, `back_fresh`). One time per kart, not per
item: a kart that drives from one item straight into an overlapping one is spared there too.
`item_backon.py`: before X-Feld, Wurfloch, Fakebox used up (also 400 % special, kart 200 %, 200 FPS), now kept, and
they hit after the kart was away; `--drive`: out of a 400 % special Wurfloch (radius 28.5) in 2.4 s, no hit on the way.
- The shield and the siren (states 2 and 3) still use items up: the game's rule.
- The Lenkrakete still dissolves at a kart in animation 20: else it would wait at the kart and hit it at the landing.
- `item_matrix.py` has the checks "gone" and "late"; on 1.14-pre113 both fail ("late" with `--fault corner`).
- The matrix on the new build: 124 races (all 77 of the pair list at 60 FPS, at 60 with the clock from 150 s or at 200 FPS, then random ones),
  13408 items fired, 5148 hits: no "gone", "late", "own" or "far"; left are the known "own0" and "still".
- Pitfall: +2ACh (`ghosts`) also stops the states of a hit, so a kart stayed in animation 24 until the flag was off, and was
  then set back somewhere else.

## Built: the presets of *Fallen* (1.14-pre139, 2026-12-21)

The user: "mehr item presets: nur grosse fallen, lange/kurz in fallen gestoppt; kombi mit gross und kurz gestoppt
mit 70% special".

- **Entries** (ITEM_PRESETS, at the end, because the numbers are in the saves): 8 *Große Fallen* (*Größe* 200 %), 9 *Lang
  gestoppt* (*Treffer* 200 %), 10 *Kurz gestoppt* (*Treffer* 50 %), 11 *Fallen-Chaos* (*Größe* 200 %, *Treffer* 50 %,
  *Spezial* 70 % for the three). Share 10 each for Wurfloch, Fakebox, X-Feld (ITEM_TRAPS), 0 for the rest. Since 1.14-pre219 (245e35b)
  9 and 10 also give the Lenkrakete and the Glibberkugel and stand in the column *Stärke* (`ITM7`; measured below: the traps only). *Größe* and
  *Treffer* are set for the whole column (as in *Chaos*), so also for the Lenkrakete and the Glibberkugel, which are never drawn.
  The strength dict of a preset names only the columns that are not 100 %.
- **Page:** a fourth column *Fallen* / *Traps*, ITML_X (-300, -105, 90, 285): at 300, the arrows of a selected *Lang gestoppt*
  ended 8 pixels from the screen's edge.
- **Texts:** the block 969..991 was full, so the names, descriptions and headings of the list (TXT_ITML_NAME0, _INFO0, _HEAD0) stand
  behind TXT_CHG_ITEM_DUR_ALL now, room for 20 (ITML_ROOM). TXT_ITEMS_LINE_PRESET and the ones behind it moved down
  to 969..974; 975..997 are free.
- **Measured** (`items_presets.py`, 150 cc, 20 to 50 computer karts, 40 to 50 s): only the three drawn in every race (44 to 100
  items each); specials of *Fallen-Chaos* 144 of 199 (72 %), none in the others. The model scale of a dropped Fakebox / X-Feld at *Größe* 200 %: 2 / 6
  (the game 1 / 3), special 6 / 18. Median time of a hit: *Lang gestoppt* Fakebox 4.00 s, Wurfloch 2.56 s (one hit), X-Feld
  4.00 s; *Kurz gestoppt* 1.40, 0.65, 1.00 s; *Fallen-Chaos* 1.40, 0.65, 1.00 s; *Große Fallen* (100 %) 2.8, 1.28, 2.00 s. Each hit is
  within 0.03 s of `model.hit_seconds`. A character's hit has its own length, so compare with the model, not the medians.
- **Pitfall:** read a kart's special flag (km_spec) one look after its item changed; read before it, the flag is the old item's (53 % then).
- **Tests:** tests/test_items.py (`test_numbers_stay`, `test_traps`).

## Built: the variants (1.14-pre141, 2026-12-21, in place of the special items)

The user: "mehrere varianten für dasselbe item, was dann zufall entscheidet (wahrscheinlichkeit pro variante einstellbar,
max. 5 varianten: HUD normal/blau/gold und klein/normal/gross, dass man es weiss, was man hat), ersetzt special
(gold+gross) als neue stufe zum freischalten"; all strengths per variant; ranges up to 1200 % so that *Spezial* at 400 % is covered.
Older sections above say "special", "factor", km_gs3, km_lensx, km_ballk, km_holek: that is the state before.

- **Model:** variant 0 *Normal* = the cells of the grid. An item whose variants the player never changed has two, derived:
  *Normal* and *Spezial* (*Größe*, *Dauer*, *Reichweite* of the Lenkrakete x 3, gold + groß, chance = the cell *Spezial*, without
  *Pro Item* the row *Spezial-Items*). So presets, own slots and old saves needed no conversion: a block of zeros is them.
  Editing makes them explicit; when they equal the derived two again, `var_save` stores zeros again. `model.var_load`,
  `var_save`, `var_add`, `var_delete`, `var_draw`; since 1.14-pre185 shares in place of chances, see *The variants' table* below.
- **Storage:** championship tables gp+8934h (60 of 8Ch), ids 6..11 of each ten (the game uses 4 per class, the patch's lists others:
  test_variants): VAR_RUNS, 2 blocks of 336 bytes per run, block 0 = now, 1..8 = own slots. 42 bytes per item. "VARI" (VAR_MARK).
- **Race:** `vars_race` -> km_var (80h per item: count, then 18h per variant: chance, look, 4 strengths); `items_fx` per variant:
  km_gsv (a [PowerUpInfo] per variant), km_hit / km_hitadd / km_lenx / km_look / km_throw / km_life at [variant * 8 + item].
  km_spec (held) -> km_spact (last used) and km_vact [kart * 8 + item] (a Blaulicht runs on while the next item is used).
  The element's dword at ITEM_FACTOR is the variant now (was the float 1.0 / 3.0). Every variant but *Normal* keeps the rules of
  the special items: the owner's grace, the drop farther behind.
- **Hit:** `pu_hit<kind>` calls `hit_var` before the message: km_hitv of the hit kart, read by `hit_t<kind>`. **Pitfall:** at the
  sites of the Wurfloch and the Glibberkugel the game's `add edi,2Ch` is inside the replaced bytes, so before it edi is the
  car itself; with edi - 2Ch each such hit had the *Treffer* of *Normal* (found by `variants_race.py hole`).
- **HUD:** ICON_SIZES 0.7 / 1 / 1.5, MARK_RGB (none, blue 0.2 0.55 1.0, gold); each size grows or shrinks by the same parts. Since f5e04c3 (2026-12-31) only up and down with `ICON_UP` (= the old ICON_LEFT rule). On x `ICON_SHIFT`: the black boxes of all sizes have the middle 52.8 of 800 (before: small 40.0, normal 44.8), also the empty  icon and the one of a normal item (`glow_icon_plain`). `HUD_TEXT_X` stays 126. Looked at with `items_number.py <build> <out> lines` in time trial, race, duel, two players.
- **Page** 2Eh (`payload/variants_page.py`): a row per variant (first built as a column per variant), see *The variants' table* below. Above 400 % steps of 100 %, *Dauer* 5 s
  (`str_step`, `model.item_step`). *Alle Items* still opens the old page 2Bh and changes *Normal*.
- **Own settings:** a changed variant other than *Normal* with a share > 0 (`vars_custom`).
- **The variants' table** (1.14-pre185, 2026-12-23, user: "varianten tabelle umkehren (spalten und zeilen tauschen) möglich? ggf. auch zu
  grösse/farbe das als bild anzeigen mit dem entsprechenden icon" and "varianten anteile gleich wie bei items anteile (also absolutwert
  auswählen, und prozentwert berechnen)"): rows = variants, columns *Symbol*, *Anteil* (since 1.14-pre213 in this order, user: "symbol sollte vor anteil sein"), the strengths, *Löschen* (`VARS_COL_*`, item =
  row * 16 + column since *Anzahl* (`VARS_SHIFT` 4, 8 before), `vars_x(item)` the x of the columns: the Wurfloch's four strengths just fit). *Symbol* is one cell with the nine looks
  (`VAR_LOOKS`), drawn as the item's icon (`vars_pics`, `payload/pics.py`: see *Pictures on a page of the menu* in the menu extras).
- **Shares:** 0..100, step 5, each its own; `var_pct` the percentage shown, `item_got` draws rand(sum). All 0: always the first variant, "0 (100 %)".
  *Normal*'s share sits in the upper five bits of byte 0 of the item's block (`VAR_SHARE_SHIFT`): 0 = 100 - the others (every save up to
  pre184, and still written when the sum is 100, so such bytes stay equal), else share / 5 + 1. A new variant has share 10; adding or
  deleting one changes no other. Tests: `variants_page.py`, `variants_race.py draw draw2`, `variants_shares_save.py`, `menu_pics.py`.
- **Names of the variants** (1.14-pre202, 2026-12-23, user: "varianten umbennen können, wenn man auf den namen geht?"). The name is a
  button in the first column (`VARS_COL_NAME` = 6, left of the icon; *Normal* too since 1.14-pre213, user: "kann man "Normal" auch bearbeiten? sollte man können"): Enter or a click -> `vars_rename` opens PAGE_NAME
  with OWN_FLAG = 3, `vname_update` stores it. 8 characters (`name_char` refuses the ninth, ebp = menu there), the page's own characters, so
  no markup. Empty = the usual name (`vname_usual`: *Normal* in the first row, *Spezial* with look 22h, else *Variante N*). Wider than `VARS_NAME_WIDE` (96 of
  `name_width`) -> scale 0.38 in place of 0.5. Shown only in the table and on the name page: nothing else names a variant.
  - Room: 9 sets of 256 bytes (`vname_item(set, item)`, set 0 = the values now, k = own slot k): highscore entries 10..15, championship
    tables 56..59 and 0, 1, and the 128 free bytes behind the first four runs of blocks; marker `VNAM` right behind `VARI` (GP+8F20h).
    `vars_defaults` empties them once.
  - The names go wherever the blocks go: `vars_choose` / `vars_store` / `vars_clear` / `vars_equal`, `km_keep_itml` (`ITEM_BLOCKS` in tabs.py).
    **`vars_base` lets the preset stand in for the values and must save the names too** (the hint calls it on every cell; without that the
    names vanished as soon as a cell was selected). New code that calls `itml_choose` for a moment needs the same.
  - Another name makes the preset *Geändert*, but no own setting of the highscore lists (`vars_custom` does not look at names).
  - The name of the first variant (*Normal*) has a room of its own: 9 sets of 64 bytes (`vname0_item(set, item)`), 0..6 behind block 8 in the last
    run of `VAR_RUNS`, 7 and 8 in halves behind the names in the first four runs. No marker: `vars_defaults` has zeroed the whole runs since the first
    build with `VARI` (`63f02dc`). `vname_at` with edx = 0 leads there, so `vname_text` / `vname_std` need nothing special. It also stands in the
    line of the grid (`itemd_line`, "Wurfloch, <name>: ...", `vname_text_item` with the item in ecx: ITEMX_SEL is the page opened last) and in the
    explanation of the share ("Alle 0: immer <name>.").
  - Tests: `variants_names.py keys slots slots0 save before old typing mouse look`. `before` needs `ghost_old.exe` and `ghost_old.csv` (build and
    text-20.csv of 1.14-pre212 with `prep_class5.py`) in the game folder. An old exe with a new text-20.csv crashes on the page: the text ids move. `variants_page.cursor` selects like the mouse and opens a cell:
    for left / right between cells go there with `grid_test.goto`.
- **`payload/ops.py`:** a small assembler: `ins(a, "mov eax,[ebp+...]; jne label", ...)`; `x.` = near jump, `at(a, label, off)`.
- **Measured** (`variants_race.py`): 1,803 draws of 35/25/20/15/5 % in 11 races gave 34.6/27.1/20.7/12.5/5.0 % (chi^2 11.1, 4 degrees of freedom; the
  1,194 of the later races alone 3.5); the same calls with the game's rand (0x56133B, Microsoft's) in Python, 600,000 draws: 34.9/25.0/20.0/15.0/5.0 %; five variants of Fakebox, X-Feld, Wurfloch:
  drawn size exact, hits just inside and not outside the model's reach, hit time within 0.02 s of `model.hit_seconds`;
  Lenkrakete hits too, and 119 hits of the Glibberkugel in two races of 30 karts (`balls`); *Dauer* within 0.05 s, *Liegezeit* 5/10/15/20 s within 0.01 s; rocket life 7.5 to 180 s;
  ball speed 20 to 240 units/s. 50 karts, five random variants of each item, about 200 fires in 50 s: at most 58 of 127 bodies.
  A pre140 save (`variants_save.py`): every strength of *Normal* and *Spezial* equal to what the old build raced with.
- **Tool pitfalls:** `item_log.py` put its ring 1000h behind .mod200d's start; the section is 2000h now, so the ring overwrote km_var.
  A race's settings (`settings()` of `item_base.py`) hold the block too: a tool that writes a block of its own must set `s["block"]`, or
  the race has the default variants (`flying` and `balls` missed for that reason).
  In a race with a computer kart as the target it drives off while the item is moved: use mode 3 (two players, both stand).
- **Built-in presets with variants** (2026-12-22, user: "paar neue presets für item varianten finden"): *Wundertüte*, *Jackpot*,
  *Turbo-Lotto*, *Fallen-Mix*, entries 12..15 (`ITEM_PRESET_VARS`, `ITEMS_VAR0`). `item_preset_block(k)` builds their block, the
  payload has them in the table `item_preset_vars`, `vars_ptr` returns a pointer into it, so choosing, comparing and the list of
  changes work as for an own slot. *Wundertüte* and *Jackpot* have the cells of *Standard*: only cells and block together name
  an entry. While the variants are not open (`vars_on`), `itml_ptr` says "no such entry": the list hides them, ← / → skip them,
  and *Zufall* draws from `itml_n` entries. A further preset with variants goes to the end; one without some would have to
  stand before `ITEMS_VAR0`, which the saves forbid, so it needs that rule changed.
  An item that lost the variants its preset has is listed as "2 Varianten". Tests: `items_var_presets.py`.
- **More of them, three with other values** (128e82b, 2026-12-29). *Starke Items*: all 400 %, *Treffer* 200 %. *Schwache Items*: 25 %. *Große Fallen*: *Größe* 400 %.
  New at the end: 16 *Glibberschlacht*, 17 *Raketenhagel* (80 / 20 Lenkrakete / normal Schutzschild), 18 *Nur Löcher* (50 to 400 %, 20 % each), 19 *Klein, aber oho*
  (blue small: *Größe* 50, *Treffer* 400; gold large: 300 / 25; the Lenkrakete's size is its *Reichweite*). `ITEM_PRESET_VARS` can name variants per item, a strength dict a single cell `(col, item)`.
  Marker `ITM9`: `ITM8` saves only choose their built-in preset again, *Tempo* stays (`items_again.py 5 6 7 8 changed own own9` with the build cba0c5f). The names stand at 1460..1519 now (`TXT_ITML_NAME0`, `ITML_ROOM` 28).
  Highscores of championships with own settings do not name the preset, so old times with the old values stay in the list, unmarked.
- **Order in a column** is the order of the numbers: a wide name beside a wide one touches with its » «. That is why 16 / 17 (and *Hühner-Duell* 13 / *Halb und halb* 14 of *Fahrer*) stand this way.
- **Measured:** 50 karts, *Neue Box* 1 s, each new one 20 to 60 s twice: no crash, at most 60 of 127 bodies (*Glibberschlacht*).
- **A description wraps** to a third line above about 850 units of `text_widths.width`. A "&" is drawn as a blank although `FONT_CHARS` has it: do not use it.

## Built: *Anzahl*, how many times (1.14, 2026-12-29)

The user: "pro variante kann man noch die anzahl 1-5 mitgeben, wie oft man das item bekommen soll" ... "im HUD müsste bei >1 dann eine
anzahl erscheinen"; the column "lieber nach dem anteil"; a new box replaces what is left; a time starts anew, never adds.

- **Saved** without a new layout: number - 1 in the free bits (`NUM_BITS` 0xCC) of a look's byte (`look_pack` / `look_unpack`); 0 in every older save =
  once. In memory (`km_var`, the model) a look is look | (number - 1) << 8: `look_num`, `var_num`; compare looks with `& 0xFF`.
  An item without variants of its own (count 0) has the numbers of *Normal* and *Spezial* in the bytes 1 and 3 of its block, so *Chaos* and
  *Fallen-Chaos* need no variants and stay on the list while the variants are closed; their numbers count then too.
- **In the race:** `item_got` sets `km_more` (per kart: the uses behind the next one), `item_act` counts it down and sets `MORE_USED` once one of several
  is done, `item_gone` (in place of the store that takes the item, 0x433129) leaves the item while it is set. `fire_key` (0x433113): the key must be
  up once between two uses of one item (`km_fkey`), else a held key fires all in five frames. The statistics count every use (`st_frame`, `RT_MORE`).
- **Only a hit takes the held item** (the stores of -1 to car+270h: the five hits 0x43117A, 0x4313AA, 0x4315CE, 0x431739, 0x43182C), and what is left of
  it goes too. **A fall into the water, the border and the reset key leave item, variant and number** as they were, with the game's times and with
  own ones, for the player and the computer karts (the user 2026-12-29: "beim reset / ins wasser fallen, bleiben die items aber da. nur bei treffer
  sind sie weg. war zumindets im original so und sollte so bleiben"). A hit during a fall takes them. Checked in the game 2026-12-30
  (not seen there: Lenkrakete and Glibberkugel on the player's falling kart; on computer karts they do). After a hit
  `km_more` keeps its value; nobody reads it without a held item, and the next box sets it anew. (An earlier version of this note said that a fall takes
  them: in that test the kart had probably driven into a Fakebox, its own.)
- **Computer karts:** the first use as ever, then 2 to 4 s after each other (`AI_NEXT`, `km_next`, `ai_item_chance`).
- **HUD:** `glow_icon` notes the number and the icon's rectangle, `hud_num` (0x41907E, the first text of the HUD: font and scale are set) draws it
  at the lower right of the black box (`NUM_AT`).
- **The lines beside the icon** (lap, position, km/h) stand at x 126 of 800 instead of 100, always and in every mode (the user 2026-12-29: "den Runde
  3/3 text etc. etwas weiter nach rechts, dass mit grossem item genauso viel abstand wie jetzt mit mittlerem, betrifft alle modi"): `HUD_TEXT_X`,
  `hud_x` at 0x4190D6 (the game's fmul before it is a relocated operand, so the next instruction is hooked). All three lines reuse that x. The
  achievement popup and the debug display keep x 100. *Zeit um* (two players, middle, same height as the lap line) is smaller in es, fr, it, sv.
  Test: `items_number.py ... lines [--res 512x384 | 852x480]`.
- **Always 1:** without *Pro Item*, in time trials, duels, challenges and their traps (`vars_custom`: *Normal*'s number above 1 is an own setting).
- **Presets:** `ITEM_PRESET_NUMS` (*Wundertüte* mixed by hand), *Dreierpack* = entry 20, at the end and closed with the variants. `ITEM_BLOCKS`: the entries that have a
  block. Marker `ITMA`: `ITM9` saves choose their built-in preset again.
- **List of changes:** `CHG_NUM`, "Anzahl 3"; for an own variant only when it is the furthest from the game.
- **Tests:** `items_number.py` (its test build reads the key from the controller's byte +23h, which the game never sets: it starts with garbage), `ai_item_use.py`,
  `items_again.py` with d728c7b's build.
- **Measured:** 50 karts with 5 each, used as fast as the key allows and handed out again at once (`balls`, `holes`): Glibberkugeln at most 65 at once, 112 of 127
  bodies, 44 FPS; Wurflöcher have no limit, 6,568 to 7,475 at once at 42 and 33 FPS. Used the computer's way: 60 FPS. No crash.

## Built: the Lenkrakete's *Tempo* and size (1.14-pre220, df52510, 2026-12-24)

The user: "rakete bekommt tempo, ich hab auch schon die ganze zeit wegen ihrer grösse überlegt, würde da kein eigenes setting machen
(höchstens in beschreibung erwähnen), sondern das Reichweite setting für die grösse nehmen".

- **Cells:** 37 now; the last one is (ITEM_COL_SPEED, PU_MISSILE), `ITEM_CELLS_36` = the ones before. Marker `ITM8`; `ITM7` and older get 100 %.
  *Alle Items* has it as its seventh row, so the explanation of the page of strengths stands at y 405 (372 before).
- **Own slots are full with 36 words** (`LIST_VALUES`; LIST_MARK may not move): the 37th is a word per slot at `ITML_MORE`, XOR 100, in room that
  `VARI` has zeroed, so an old slot reads 100 %. `itml_ptr` joins the 37 words in `km_itmlown`. The same trick in a variant's third strength
  (`VAR_XOR`). A tool that reads or writes a slot of *Items* must do both parts: one that packs 37 words into it overwrites the name.
- **Speed:** *Tempo* scales GS+28h and +3Ch in each variant's `km_gsv`. Since 2026-12-28 a minimum on top: "Never slower than the karts" below. The arm delay (+2Ch) is divided by the real speed / 70 (`item_arm`), so a fast missile looks for
  its target after the same way. For its own thrower the game's delay stays (`rocket_owner`): the leader's own one came back after 0.2 s otherwise.
- **Short steps** (`rocket_step` on the update 0x457B30): at 1200 % it flies up to 22 units per frame, and it ends only within 1 of its point.
  At most 1.5 units per step, 0.75 for a small one; the game's one step at the game's values.
- **Size:** the model's scale = *Reichweite*, `rocket_hit` adds the growth of the drawn half (`ITEM_HALF` 1.94; below 100 % the reach goes from 2.0
  down to the kart's 0.64), `rocket_aim` ends a large one once its target is in its reach, `rocket_y` lifts it by (s - 1) x 0.6.
  `model.rocket_reach`, `model.rocket_steps`.
- **Presets:** *Starke* 200, *Schwache* 50, *Chaos* 150 (decided here), *Wundertüte* and *Jackpot* as their other strengths.
- **Measured** (`rocket_race.py`, `track=6`): 100 %: 70 / 90 units/s in 150 cc, 86 / 110 in 250 cc, as pre219. 50, 200, 400, 1200 % in proportion;
  7 or 8 of 8 hit at 1200 % at 60 and 200 FPS, none flew through a kart. *Tempo* 0 stood until its life ended (until the minimum of 2026-12-28). Shield: 10 of 10 stopped.
- **Consequences:** GS+34h (search) grows with *Reichweite* since before: a missile past the leader turns later (measured: at 300 % about 600 units until it has a target, at 1200 % about 2400).
  From about 770 % its reach is above 15 m, so *Entkommen* is not possible with it.
- Tests: `rocket_values.py`, `rocket_race.py`, `rocket_escape.py`, `rocket_look.py`, `rocket_page_look.py`, saves of pre219: `items_again.py`.

## Built: the Lenkrakete is never slower than the karts (1.14, 2026-12-28)

The user: "langsamere raketen sind langsamer als die karts selbst, das macht keinen sinn. sie sollten mind. gleich schnell sein".

- **The minimum** (`rocket_floor`, called by `item_arm` at the missile's start): its speed +78h x ITEM_K is at least the top speed of the fastest kart
  of the race (`tune_top_v`: class or tuning, character, a computer kart's *Tempo* above 100 %) and the thrower's speed at the throw. Not the *Größe* or
  *Stärke* of the karts, no Blaulicht or Turbodose of others, no hill. `rocket_lock` (0x457E8D): with a target not slower than before.
- **Up to 150 cc** a missile of 70 or more skips it: exactly the game's. Above, a normal one is lifted only where karts are faster (*Formel 1* with
  opponents of *Tempo* 200 %: 124 -> 131).
- **Decided here:** *Tempo* 0 % has the minimum too (it stood still before and could hit nothing). The life stays what *Reichweite* says, so a slow
  missile gets as far as a normal one at most. Its own thrower can still be hit when it leads, as in the game.
- `rocket_step` and `rocket_owner` compare +78h with the game's 70 / 90 instead of the variant's value. `class_vals`: the class's values, shared with `chars_equal`.
  `model.rocket_speed` is the same in Python.
- **Measured** (`rocket_race.py`, units/s without / with a target, *Tempo* 50, 100, 200 %; in brackets the karts' 95 %): 150 cc 50/50, 70/90, 140/180 (49);
  250 cc 61/61, 86/110, 171/220 (60); 300 cc 67/67, 88/113, 176/226 (69); 160/200 (the user's race) 63/63, 88/113, 176/226 (61); Rakete 91/91, 126/163, 253/325 (87).

## Built: *Größe*, *Treffer*, *Dauer* for all items on the page *Items* (1.14-pre426, 0b32707, 2026-12-30)

The user: "ohne item varianten würden glaub doch grösse und treffer sinn machen", "ok, passt dann die 3 neuen zeilen für die items".

- **Rows** 96..98 (`ITEMS_ALL_ROWS`), 0..400 % step 25, only while *Pro Item* is off. *Größe*: Glibberkugel, Wurfloch, Fakebox, X-Feld. *Treffer*:
  the five attack items. *Dauer* in %: Blaulicht, Schutzschild, Turbodose. *Spezial* is on top: × 3 for *Größe* and *Dauer*, not for *Treffer*.
- **Sub rows:** the items of the page are `ROW_ITEMSX0` + n now, because the rows are not one behind the other. `items_item_rows` must stand
  right before `opp_item_rows` (`opp_item_map` reads both as one table). `ROW_CHARSX0` is 127: the next row has no room below 80h, so `ROW_CHARSX0`
  has to stay the last one and compared as imm32.
- **Saved** at GP+A57Ch (3 dwords, marker `ITMC` at GP+A588h), behind `ITML_MORE` in the last run of `VAR_RUNS`. 24 bytes are free there.
- **Race:** `items_on` sets `km_varstd` 2 in a championship without *Pro Item*, and `var_load` multiplies the game's cells with `items_all`
  (1: the game's cells, 0: the own ones). No new `km_` field: `KART_MEM` is full. `model.items_all`, `model.items_all_cells`.
- **Walkthrough:** they open with *Bearbeiten* (`TOUR_EVERYTHING`). `items_all_custom` is for `ch_custom`, so *Hundert gegen 49* too.
- **Zufall** and *R* draw 50 to 200 %.
- **Too wide lines:** `erw_wide` (tags do not count) chooses the smaller texts `TXT_CHAMP_OPP_SMALL` (0.5, above 74 characters) and
  `TXT_PAUSE_LINES_SMALL` (0.45, above 62).
- **Tests:** `variants_race.py all` (every value of the race against the model, the drawn size, a hit, the Turbodose, no effect with *Pro Item* on, in a
  time trial and without the marker), `items_page_look.py`, `hidden_rows.py`. A Wurfloch that a test puts under a kart misses it now and then
  (2 of 10 with own variants, 0 of 10 with the rows, once in the first run): the test's placing, so `all` tries up to three times.
