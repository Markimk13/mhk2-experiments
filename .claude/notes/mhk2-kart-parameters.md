---
name: mhk2-kart-parameters
description: "The kart parameters Moorhuhn Kart 2 reads from karts.txt, where they sit in the Car object, how the seven characters differ, what an engine class changes (two numbers), and the measured standing start of all five classes"
---

Worked out on 2026-11-18 from MHK2-XXL.exe V1.0 and the game's `karts.txt` (inside `mhk2-00.dat`, encrypted; `mhk2crypt.py` decodes it).

**Loading**
- `karts.txt` has one `[Car] "<character>"` object per character: moorhuhn, lesshuhn, moorfrosch, pumpkin, snowman, turtle, hank. Function 0x437080 (a Car method; car in edi, the reader object in esi) reads every value by name into the Car object.
- At its end (0x437719, only when the reader is loading: `call [vtbl+8]`) it applies the engine class, then throws the kart's physics objects away and builds them again from the values (0x42BFF0, then 0x4343E0). So a value changed at that point takes full effect. Every kart in a race goes through this, computer karts included.

**What an engine class changes: two things, by one factor f** (0.9 / 1.1 / 1.3 stock; the patch adds 1.468 and 1.545, up to patch 1.3 they were 1.52 and 1.64)
- `diff ratio` (car+0x13C) is divided by f.
- The four `torque` values (car+0x154..0x160) are multiplied by f.
- Nothing else. Wheel thrust at a given engine speed is therefore the same in every class; the kart just covers f times more ground per engine turn. Engine speed = 47.75 * v * gear * diff ratio (wheel radius 0.2), gear change at `change up rpm` 4000.
- Since patch 1.4 the added classes have a second number, the pull (1.5 for 200 cc, 2.0 for 250 cc): it multiplies the drive torque and the traction limit where the game's power-ups do it, see [[mhk2-powerups-and-class-factors]]. The tuning class scales seven values, see [[mhk2-tuning-class]].

**Where the values sit in the Car object**
| Offset | Value (karts.txt name) | moorhuhn |
| --- | --- | --- |
| +0x60 | mass | 20 |
| +0x64, +0x70 | chassis size, center of mass (3 floats each) | |
| +0x7C, +0x80 | chassis bounce, chassis slide | 0.1, 0.5 |
| +0x90, +0x94 | wheels radius front / rear | 0.2 |
| +0x98..+0xA4 | steer base front / rear, steer track front / rear | 4.135, 0, 0, 1.6 |
| +0xA8..+0xB4 | wheels stiffness front / rear, wheels damping front / rear | 20000, 200 |
| +0xB8, +0xBC | lateral friction coeff front / rear | 2.2 |
| +0xC0, +0xC4 | roll friction coeff front / rear | 4.4, 2.2 |
| +0xC8, +0xCC | roll friction coeff locked front / rear | 1.0, 0.5 |
| +0xD0..+0xDC | wheels bounce, wheels slide front / rear | 0.1, 0 |
| +0x110, +0x114 | brake coefficient front / rear | 1.0 |
| +0x118, +0x11C | max. brake front / rear | 1.0 |
| +0x120, +0x124 | torque coefficient front / rear (which axle drives) | 0, 1 |
| +0x128..+0x134 | gear 1..4 | 1.0, 1.0, 0.75, 0.5 |
| +0x138, +0x13C | gear reverse, diff ratio | 3.0, 6.0 |
| +0x140 | change up rpm | 4000 |
| +0x144..+0x150 | rpm position 1..4 | 0, 2000, 4000, 6000 |
| +0x154..+0x160 | torque 1..4 | 1.4, 1.0, 0.6, 0 |
| +0x164..+0x170 | e braking 1..4 | 0, 0, 0.2, 2.0 |
| +0x174, +0x178 | steering washout, steering washout power | 0.03, 1.6 |
| +0x17C, +0x180 | drag coefficient, downforce coefficient | 0, 0.5 |
| +0x184, +0x188 | steering speed, steering rest speed | 170, 600 |
| +0x18C | max steering angle | 40 |
| +0x190, +0x194 | brake speed, acceleration speed | 100, 10 |
| +0x198 | friction equalizer | 0.8 |
| +0x19C..+0x1A4 | angular vel. damping, collision limit, collision damping | 2, 2, 12 |
| +0x1A8, +0x1AC | extra steering torque, extra steering torque impulse | 3, 0 |
| +0x1B0 | upright torque factor | 100 |

**How the characters differ** (everything else is the same for all seven)
| | moorhuhn | lesshuhn | moorfrosch | pumpkin | snowman | turtle | hank |
| --- | --- | --- | --- | --- | --- | --- | --- |
| mass | 20 | 20 | 17 | 18 | 23 | 17 | 21 |
| lateral friction | 2.2 | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 |
| roll friction front / rear | 4.4 / 2.2 | 4 / 2 | 4 / 2 | 4 / 2 | 4 / 2 | 4 / 2 | 4 / 2 |
| brake coefficient | 1.0 | 1.3 | 1.0 | 1.0 | 0.7 | 1.0 | 2.0 |
| max. brake | 1.0 | 1.2 | 1.0 | 1.0 | 0.7 | 1.0 | 2.0 |
| gear 1 / 3 / 4 | 1 / 0.75 / 0.5 | same | 1.5 / 0.75 / 0.55 | 1 / 0.7 / 0.45 | 1 / 0.75 / 0.55 | 1 / 0.75 / 0.52 | 0.5 / 0.75 / 0.5 |
| diff ratio | 6.0 | 6.0 | 6.0 | 7.0 | 5.5 | 6.7 | 6.2 |
| steering speed / rest speed | 170 / 600 | 100 / 300 | 150 / 500 | 100 / 400 | 80 / 300 | 150 / 400 | 150 / 500 |
Also the centre of mass (x 0.043..0.08) and, for the turtle, steering washout power 1.57. All top speeds measured so far are for moorhuhn (character 0).

**Standing start by gearing alone** (moorhuhn, track index 3, 60 FPS, full throttle; times from the moment the throttle opens; 200 cc and 250 cc as they were in patch 1.3, class factors 1.52 and 1.64 without pull. The numbers of patch 1.4 are in [[mhk2-powerups-and-class-factors]])
| | 50 cc | 100 cc | 150 cc | 200 cc | 250 cc |
| --- | --- | --- | --- | --- | --- |
| speed after 0.5 s | 11.0 | 11.0 | 11.0 | 11.0 | 11.0 |
| after 1 s | 18.6 | 20.1 | 21.2 | 22.1 | 22.7 |
| after 2 s | 27.9 | 30.8 | 32.9 | 35.1 | 36.2 |
| after 3 s | 32.4 | 36.9 | 40.6 | 43.9 | 45.4 |
| time to 30 units/s | 2.37 s | 1.92 s | 1.72 s | 1.55 s | 1.47 s |
| gear 2 -> 3 at | 13.0 | 16.3 | 18.7 | 21.6 | 23.3 |
| gear 3 -> 4 at | 16.8 | 20.6 | 24.4 | 28.3 | 30.7 |
| top speed | 36.2 (model) | 43.5 (model) | 50.5 | 57.6 | 61.15 |
The first 0.5 s are identical (22.2 units/s² in every class); the classes part as each one reaches its gear changes. Top speed model in [[mhk2-powerups-and-class-factors]].

**Aerodynamics** (force function 0x43F700, after the wheel loop, 0x43FC42..0x43FDA3; traced on 2026-11-19. edi = vehicle object = [car+0x44], [edi+4] = the vehicle's parameter object, ebx = its rigid body)
- At its start the function turns two local axes into world vectors with the body's matrix: the forward axis (parameter object +0x54, kept at [esp+4Ch]) and the up axis (+0x6C, at [esp+34h]). In the recordings of `ai_race.py` the columns fx, fy, fz are the forward axis and sx, sy, sz the side axis; the up axis is not recorded.
- Downforce (0x43FCB4..0x43FD32): `[v+0x264] * [params+0x1E0] * (velocity · forward)²`, applied at the body's position against the up axis. [v+0x264] is one of five factors that start as the same value (0x43EE47..0x43EE5F; +0x268 and +0x26C are the power-ups' accel and speed factor). Read in a running 250 cc race: factor 1.0 and coefficient 0.5 (the kart file's `downforce coefficient`; `ai_race.py` prints them). So the acceleration is 0.5 * s² / mass: for mass 20, 94 units/s² at 61 units/s, 4.6 times gravity (20.4, from the wheel loads of a standing kart). A kart in the air with tuning values confirmed the size (about 0.026 * s²).
- It is a plain force along the kart's own down axis, whatever the kart is doing: in the air it pulls a level kart down faster, a kart on its back is lifted, and a kart standing on its tail is shoved forward. With stock values that hardly shows. The tuning class has rules for it, see [[mhk2-tuning-class]].
- Drag (0x43FD37..0x43FD9E): `([v+0x260] * [params+0x1DC] + X) * |velocity|²` against the velocity. X is the largest [surface+0x34] among the surfaces the wheels stand on (wheel loop 0x43FA29..0x43FA50; surface table from the object 0x401470 returns, at its +0x44, 0x7C bytes per surface). In the race the factor read 1.0 and the coefficient 0: `drag coefficient` is 0 for every kart.
  - The surface table (checked 2026-11-27, issue #32): singleton [0x5E8500], records from +0x44 to +0x48 (end), one per `MaterialProperty` of the track's `objects.txt` in its order; +0x2C `lat dir friction`, +0x30 `roll dir friction`, +0x34 `material resistance` (= X). A wheel's surface index is wheel+0x14 (negative: no ground; the loop skips it, 0x43F9C1). So X is the track's `material resistance`, the largest of the four wheels: one wheel on the edge ground gives the whole kart its drag. Values per track in [[mhk2-tracks-and-championships]]. `ai_race.py` records the four indices (`surf0..3`) and prints the table.
- The resistance a kart meets on the road (2.81 * (v / 57.57)² units/s² for a 250 cc kart) follows the downforce: with "Anpressdruck" 800 % a 250 cc kart tops out at 31 units/s, with 0 % it is still gaining after 3 s. It also is a force: a kart of a quarter of the mass tops out at 34. How much of it is the surface's X and how much the downforce pressing the kart onto the road was not separated. The summed wheel load stops growing at five to seven times the kart's weight while the downforce goes on growing, so beyond that the chassis must be carrying it (the same thing the 60 FPS switch is about, [[mhk2-fps-physics-root-cause]]); that is an inference from the recordings, not traced in code.
- Per wheel (struct of 0x84 bytes, the first at v+0x34): +0x18 "touched the ground in the last step" (copied from +0x1C and cleared at the end of the wheel loop), +0x40 load.

**Why:** the user asked on 2026-11-18 how the classes differ in acceleration and other properties, and floated a sixth class "not to take too serious for highscores" whose properties can be changed in the game.
**How to apply:** the tuning class (patch 1.4, [[mhk2-tuning-class]]) scales fields of this table right before the rebuild; more rows work the same way. A changed value only takes effect through the rebuild (0x42BFF0, then 0x4343E0) at the end of the loader. See [[mhk2-engine-classes]].
- **Drive force and the wheelie** (traced 2026-11-28): the drive is a force along the forward axis at each driven wheel, `AddForceAtPosition` 0x4D6A00 called at 0x43FB71 (cdecl: body {pool, index}, &force, &point; it adds the force to the body's accumulator +0..8 and (point - centre) x force to +10h..18h, 32 bytes per body at [[pool+10h]+30h]; the centre of mass is the body matrix +30h, matrices at [[pool+10h]] + index*40h). The wheel loop's +20h / +28h writes are friction, not drive. The point lies below the centre, so the force lifts the nose in proportion to it; the pull multiplies it. Measured with `wheelie.py` (60 FPS, Aegypten, first 3 s, share of frames with both front wheels off the ground): 50 / 150 cc 0, 200 cc 0.20, 250 cc 0.37, 150 cc + turbo start (car state 11 held) 0.20, 150 cc + power can 0.41, 250 cc + turbo 0.55, 250 cc + can 0.94. The wheelie holds 250 cc back: speed at 1 s 29.3 with it. A test fix (`drive_force`: the point moved towards the centre along the up axis by 1 - 1/pull, so the torque is the stock one times the power-ups' factor) gave 200 cc 0 % (speeds unchanged), 250 cc 7 % with 33.7 at 1 s, 250 cc + turbo 45 and + can 65 at 1 s (82 peak, then a crash on the straight). Committed 2026-11-28 (a36df6f) and **reverted the same day**: the user tested it in their own races and found the physics better without it ("physic's better without the nose-fix"). So 200 cc, 250 cc and the tuning class lift the nose again as before 1.11. The code is in git history (a36df6f) if it is wanted later; issue #25 got a narrower fix instead (see [[mhk2-tuning-class]]).

**Kart size** (1.14, #41 point 4, first step of #19; built 2026-12-13)

User: size 50..200 % per character (column *Größe* of *Fahrer*) and for the human karts (row
*Du*). First step (1.14-pre41): only the look and the collision box. The user's test of that
(2026-12-13, video 17:22): "große Karts hängen in der Strecke drin, sollten stärker sein, Kamera
muss weiter weg ...; genau das Gegenteilige für kleine Karts, sind z.B. in der Luft". Second
step (same day): the whole physics and the camera scale, see "Size physics" below.

- **Model space** (the dff of each kart, `dff_bounds` in the session scratchpad): z up, the wheel
  bottoms at z ≈ 0, the origin on the ground under the kart; moorhuhn's kart length ±0.93,
  width ±0.64, top 1.215. Kart and driver are one clump. So a uniform scale preconcat to the
  root frame keeps the wheels on the road. The shadow is separate and keeps its size.
- **Who places the root frames** (car update fn 0x4305F0, esi = car): first the model's own
  update (0x432046: vfunc +30h, high model 0x474BA0 -> 0x475F30, LOD 0x475F30 directly; it builds
  the frame from model+10h / +1Ch and scales it by model+2Ch through 0x53B6C0). For a car that is
  not a phantom (car+2ACh 0) the same update then overwrites both: 0x491EF0 (frame, from: copies
  the car frame [car+58h] modelling matrix, RwFrameUpdateObjects) at 0x432828 (high) and
  0x432840 (LOD), 0x492080 sets the position from car+1Ch, RwFrameRotate (0x53B800) −90° about x
  at 0x432874 (high only). In most frames 0x432BB6..0x432C1E builds the high frame again
  (0x492260 from car+10h / car+1Ch, a tilted rotation) and turns it at 0x432C13. The patch hooks
  0x432840, 0x432874 and 0x432C13 (`kart_lod`, `kart_frame`: the call, then RwFrameScale).
- **RenderWare addresses**: RwFrameScale 0x53B6C0 (RwMatrixScale 0x53A620; combine 0 replace,
  1 preconcat, 2 postconcat), RwFrameTranslate 0x53B620 (RwMatrixTranslate 0x53A7B0),
  RwFrameTransform 0x53B760 (RwMatrixTransform 0x53A900, takes a matrix: a first try passed a
  vector there and nothing scaled), RwFrameRotate 0x53B800, RwFrameUpdateObjects 0x53B220. Root
  frame of a model: [[model+70h]+4] (0x475F10). Modelling matrix at frame+10h, LTM at +50h.
- **Collision box**: the Car load 0x4343E0 builds the aggregate of 5 primitives (0x42C5C0; 0x60
  bytes each, [agg] = the array; 0..3 the wheel spheres, 4 the chassis box: half sizes +40h
  (0x4D4500), matrix +0, position +30h) from the Car values, which `kart_scale` has already
  scaled (see "Size physics"). Mass and inertia come from the geometry: 0x4D5A40(body, mass, 1)
  at 0x436D94 (-> 0x4D3AF0; body +4..+0Ch from the geometry, +10h mass, +14h..+1Ch the inertia's
  diagonal times the mass). `kart_box` calls it, then divides the inertia by s. At that site
  esi = car, edi = body, ebp = aggregate. Stock: half sizes 0.625 / 0.2 / 0.555 (car+64h),
  offset 0.0875 0 0 (car+84h), wheel spheres y −0.1 radius 0.2. (The first step scaled only the
  box after the mass call, keeping its bottom; gone.)
- **Items** hit by distance to the kart's centre, not by the box: the size does not change them.
- **Test** `kart_size_test.py <build> <out> [sizes] [tracks] [--secs N]` (size 0 = mixed: the
  seven characters 50, 80, 120, 150, 200, 70, 180, *Du* 130): km_szon, km_size, the model scale,
  boxes of each size in the game's memory (a scan for the three half sizes), per kart wheels down,
  flips, resets, hard hits, blow-ups, a picture after 12 s, then a time trial (must be 100 %). Since the second step
  also `--cls`, `--preset`, mass, wheel radius, the camera's longest distance, speed at 2 s / 4 s;
  `size_start.py` for standing starts.

**Physics check**

(First step, look and box only. Its claim "wheels on the road" was wrong: the model was 0.28·s
below the body with the body at stock height, so 200 % karts sank 0.28 into the road and 50 %
karts floated 0.14 above it, which is what the user saw. Fixed by the second step.)

Sandbox runs of 2026-12-13 (`kart_size_test.py`, test build of the final code, championship
races at 150 cc driven by the computer, player 1 too). Counts are for all karts of a race.

| Race | Flips | Resets | Hard hits | Blow-ups |
| --- | --- | --- | --- | --- |
| Insel, 7 karts, 90 s: 100 / 50 / 200 % | 2 / 1 / 0 | 11 / 12 / 9 | 8 / 2 / 0 | 0 / 0 / 0 |
| Ägypten, 7 karts, 90 s: 100 / 50 / 200 % | 6 / 10 / 1 | 14 / 19 / 29 | 6 / 9 / 13 | 0 / 0 / 0 |
| Ägypten, 2 karts, 90 s, twice: 100 / 200 % | 0+1 / 0+0 | 4+5 / 6+7 | 2+4 / 2+1 | 0 |
| Mixed sizes (50..200), Insel / Ägypten, 60 s | 0 / 3 | 3 / 12 | 4 / 4 | 0 |

- The model scale read back from each root frame is the kart's size; the pictures show small and
  big karts with the wheels on the road (no sinking, no floating). The shadow keeps its size.
- Each kart's chassis box in memory has its own size (mixed race: one box per size).
- No blow-ups (no speed sample above 150 u/s) at any size. Wheels down 71..95 % at every size,
  as at 100 %. No fall through the road, no scraping.
- Insel (#32 bridges, the reset walls): 200 % is as good as 100 % or better (fewer hard hits).
- Ägypten 200 % with 7 karts: about twice the resets of 100 %. With 2 karts only a little more:
  big karts block each other in the narrow parts. In the docs as a Good-to-know bullet.
- 50 %: a bit more flips on Ägypten (10 against 6), within the scatter of single runs.
- Time trial and challenge with sizes set: km_szon 0, all 100 %. The first version read the race
  object's +1Ch (as at 0x40943E), which is also set in a time trial: it now reads the game mode
  GP+1Ch (1 or 3). km_size is also set to 100 for all 50 karts at each race start, so no byte of an
  earlier race stays.
- `classtest_new` (= classtest.py with the diff): gegner 102 checks ok, champ all ok (Riese, Klein
  custom, GrAus stock).

**Size physics and camera** (1.14, #41 point 4 second step; built 2026-12-13)

s = size / 100. All in `payload/kart_size.py`, constants `KSIZE_*`, `KCAM_*` in `consts/game.py`,
Python mirror `model.kart_scaled`, `model.kart_inertia`, `model.kart_camera`.

- **kart_scale** (called from `tune_apply` at 0x437772 before CAR_REBUILD, after the tuning
  values; the Car load reads karts.txt again for every race, so values never stack). Table
  `KSIZE_SCALED` (offset, floats, power), as data `kart_scale_table` in data.py (inside the code
  it desynced dumpbin; a power 2 is two passes):
  - × s: mass +60h, chassis size +64h, centre of mass +70h, chassis coll offset +84h, wheel
    radius +90h/+94h, wheel offsets +E0h (4 × 3), diff ratio +13Ch, downforce +180h.
  - × s²: extra steering torque +1A8h, its impulse +1ACh, upright torque factor +1B0h (copied to
    params +1D4h, +1D8h, +1E4h at 0x42C594..0x42C5AC; the force fn adds them as torques: steering
    0x43F848, upright 0x43F8BA).
  - ÷ s: wheel stiffness, damping +A8h..+B4h (per mass: k = stiffness × mass, sag = load / k).
  - Not: torque +154h (see below), brakes (+110h.., they blend the roll friction coefficients
    0x43F9DD, ∝ load), angular velocity damping +19Ch (params +1C8h -> body +18h at 0x43F816, a
    damping of the body, not a torque), steering, the display offset +1F8h (it lies inside the
    root frame that kart_frame scales: scaled here too it sank the wheels half their height —
    the user saw it live in a Winter test race).
- **Measured why** (`size_start.py`, Ägypten start, 250 cc, player 1 by the computer; speed at
  0.5 / 1 / 1.5 / 2 s; 100 %: 13.8..14.7 / 27.9..29.1 / 40.8..41.5 / 48.6..49.1):
  - torque × s too: 50 % 12.9 / 23.7 / 30.8 / 36.3, 200 % jumped ahead. So the drive force goes
    with torque × diff ratio (not / radius), the engine speed with v × diff / radius; with the
    diff × s the drive grows with the mass and the torque stays.
  - inertia × s (first try): 200 % lifted the nose to up.y 0.40 (front wheels off 61 % of the
    first 3 s, 100 %: 36 %, 0.86). Tyre forces × s at levers × s are torques × s², so the inertia
    must be × s² (body ÷ s after BODY_MASS) and the absolute torques × s². Then 200 % / 50 % /
    100 %: 15.1 31.0 42.0 48.0 / 13.4 25.9 38.8 47.3 / 13.8 27.9 40.8 48.6, front wheels off
    32 / 34 / 36 %, up.y min 0.865 / 0.808 / 0.862.
  - springs stock (k per mass): a 50 % kart topped at ~41 u/s instead of 61 on Insel: the sag
    under downforce (absolute, ~7 cm at 60 u/s) ate its 0.05 clearance and the chassis dragged.
    ÷ s: 54, then with the rest ~60.
- **kart_drag** at 0x43FD4E (12 bytes: fld/fmul |v|², fmul X [esp+38h]): the track surface's
  *material resistance* X × |v|² is a force not ∝ mass, so × s. The force fn has only the vehicle
  (edi = car+44h; the vehicle has no pointer back to the car, `veh_probe.py`), so it looks the car
  up in CarManager's list (0x5E8520 +10h..14h); first `km_szon`, 0 = done (time trials).
- **Camera** (`DriverCameraControl`, vtable 0x597BFC, reader 0x429CD0: +28h Position, +58h
  Driver Offset, +64h Position Smoothing, +70h Orientation Smoothing, +80h Focus Point, +75h car
  visible; target [+A4h] = the Car itself (vtable 0x59809C), `cam_probe.py`). Update 0x42A450:
  focus = car+10h + focus point (0x50A470 vector add at 0x42A478), offset copied at 0x42A4FA
  (0x50A450), and at its end +A8h = +ACh = |offset| (0x50A660 at 0x42A810; +ACh shrinks when a
  wall is between, 0x42A830). `cam_focus`, `cam_offset`, `cam_length` multiply each by the
  followed car's size (`cam_size`: 100 unless the target has the Car vtable). Camera 1 of
  karts.txt: offset 0 0.5 −3.5, focus 0 0.6 0 -> longest distance 3.536, 7.071 at 200 %, 1.768
  at 50 %. All five driver cameras of a player (incl. cockpit, rear view, finish) follow the same
  car. The player's kart then fills the picture as at 100 % (pictures `size_phys/p8`).
- **Races** (`kart_size_test.py`, 7 karts all at one size, 60 s, 60 FPS, tracks 0..3; laps per
  kart, mean of the 4 tracks; build sizephys6 = final physics, display offset still scaled):
  150 cc 50 / 100 / 200 %: 0.84 / 0.84 / 0.82, flips 1 / 0 / 1, hard hits 1 / 1 / 0. 250 cc:
  0.99 / 1.05 / 0.92; resets 30 / 31 / 46 (big karts block each other), flips 21 / 8 / 3, no
  sample above 150 u/s. Mixed sizes 250 cc: laps 1.03, flips 7. Maximale Energie (class 5):
  chaotic at every size (flips 19..102 per race at 100 / 50 %, 14..82 at 200 %; samples above
  150 u/s 13 at 100 % Winter, 19 at 200 % Moorhuhn X): no new failure.
- 100 % stays bit-identical: kart_scale and kart_box do nothing at 100, kart_drag does the same
  three FPU instructions, the camera hooks make the same calls.
- **Steering** (third step, user 2026-12-13 23:37 video: "I'm not sure about the Lenkung, for
  me it's more sensitive than for normal-size karts"). The player's steering is digital
  (0x42C8E0: wheel angle car+1E4h moves at +184h degrees/s while the input is non-zero, to
  ±+18Ch; an injected 0.3 gives the same as 1.0); computer karts set −(+18Ch) × their analog
  steering (0x42CDA1); the driver animation divides +1E4h by +18Ch (0x42DF89). Karma contacts:
  per wheel the lateral friction coefficient (wheel +74h, from car +B8h/+BCh at 0x42C690, ×
  surface) goes into contact +20h, the roll friction into +28h × a load-like value: grip goes
  with the load, so at speed all sizes reach about the same turn rate (110..125 deg/s at
  30 u/s). The difference was the turn-in: same 40° wheel angle, wheelbase × s -> kinematic
  curvature / s, so a short kart reaches the grip limit while the wheel is still turning.
  Measured (`size_steer.py`, Moorhuhn X start, 250 cc, full lock at 30 u/s, turn rate in the
  first three 0.1 s): old 50 / 100 / 200 %: 48 108 117 / 25 87 116 / 12 45 69 (200 % stuck at
  ~72 until 0.6 s). Fix in `kart_scale` (after the table, st0 = s): +18Ch = atan(s·tan(angle))
  (22.76° at 50 %, 59.21° at 200 %), +184h and +188h × new / old angle (same time to the lock);
  skipped when the angle is 0. Then 28 92 110 / 25 87 116 / 18 66 125; at 15 u/s 50 % 3 119
  121 (old 5 170 113), 200 % 22 76 115 (old 15 53 80), 100 % 4 103 128. Model
  `model.kart_steer`. A variant with the lateral friction × s (build steer1) made small karts
  slide wide (radius 33 against 18 at 20 u/s): wrong, the friction already goes with the load.
  The Egypt start is too bumpy for this test (turn rate drops to ~0 for tenths of a second).
  **Replaced on 2026-12-21** by `kart_steer` at 0x43EEBE (see "Bergwerk in Formel 1" below).
- **Camera of small karts** (same video: "the camera of small karts is too low, I don't see
  much"). `cam_size` returns round(100·sqrt(size/100)) below 100 (50 -> 71, 70 -> 84), so
  focus, offset and longest distance go × sqrt(s) for small karts and × s for big ones
  (`model.kart_camera`). Compared by pictures at 50 / 70 % on Moorhuhn X (`size_cam/cmp50.jpg`,
  `cmp70.jpg`): × s hid the road ahead behind a rise; stock made the own kart tiny like a
  computer kart far ahead; sqrt in between, the road ahead visible and the kart still clear.
  Longest distance 2.51 at 50 %, 2.97 at 70 %, 7.07 at 200 %.
- **Everything that tests a kart's extent** (user 2026-12-14: "the sirene, shield should be
  resized to the real kart. also the reach when collecting an item", "also when items hit me",
  "so basically everything about the hitbox"; "the shadow in the winter race of double size
  looks wrong and also the shield was too small").
  - Items and boxes: all are VEC_LENGTH (0x50A660) of d = car − item (vfunc 1Ch = car+10h),
    then fcomp with a reach: box 0x458825 (1.0; car = race list [0x4017F0()+10h][ebp*4]),
    Glibberkugel 0x457466 (1.3, d.y × 0.25; edi), Fakebox 0x456357 (1.0; esi), X-Feld 0x45C409
    (2.0; esi), Wurfloch 0x455946 (1.6; edi), Lenkrakete 0x457F43 (2.0 to [esi+6Ch], y × 0.25).
    No owner exemption anywhere: only the item's +44h (armed; the Wurfloch arms on landing)
    and the car's +2ACh. Drop places (0x4022C0, car-local): Fakebox (−2, 0, 0), X-Feld
    (−3, −0.2, 0), Wurfloch rear (−3, 0.5, 0), Glibberkugel rear (−3, 1, 0); rest heights over
    the road: box 0.755, Fakebox 0.80, X-Feld 0.02, Wurfloch 0.70. Kart centre over the road
    0.285 × s (`size_probe.py`); computer karts take boxes with their centre 0.33..0.72 below the
    box (median 0.47).
  - First version (d87fa85, 1.14-pre52/53): length / s = reach × s. User 2026-12-14: "most
    items + fake box are not reachable for 50% size, also I cannot get hit by hole, it's harder
    to get hit by glibberball ... for 200% I get hit by my own X field immediately, the hole
    already hits me too early". Cause: the item's own part of the reach was scaled too, and
    the centre's height (box above a 50 % kart: 0.61 > 0.5) never came under the reach; at
    200 % reaches 2.0 / 3.2 / 4.0 passed the drop places 2 / 3.
  - Now `item_len_*`: d.y − 0.285 (s − 1) (× 0.25 at the Glibberkugel / rocket sites:
    `item_len_edi_q`, `item_len_rocket`), VEC_LENGTH, − 0.6 (s − 1) (KITEM_CENTRE_H,
    KITEM_KART in consts/game.py; model.kart_reach). Measured (`size_items2.py`, Ägypten grid,
    horizontal from the centre, front = side ±0.1), 50 / 100 / 200 %: box 0.5 / 0.8 / 1.5,
    Fakebox 0.4 / 0.8 / 1.5, X-Feld 1.6 / 1.9 / 2.5, Wurfloch 1.2 / 1.5 / 2.1; first version:
    box never / 0.8 / 1.9, Fakebox never / 0.8 / own hit, X-Feld 0.9 / 1.9 / own, Wurfloch
    0.5 / 1.5 / own. Driving at 27 u/s: no own hit at any size (first version: 200 % own X-Feld
    after 2 s); a Wurfloch thrown forward is driven into after 0.83 s at every size, 100 % too.
  - Shield `Items\Sheild3.dff` (global model [0x5E8800], per car a copy via vfunc +40h at
    car+310h, 0x436D07) and siren `Items\FlashingLight.dff` ([0x5E8804], car+314h, 0x436D1A;
    Spin.anm). Drawn at 0x42E6BD (car+274h 2 -> +314h, 3 -> +310h). Car update: shield place
    = VEC_ADD at 0x4336B2 (ecx = car position, b = offset rotated by car+1Ch), scale (1.1,
    pulsing) VEC_COPY to model+2Ch at 0x43370F every frame; light place VEC_ADD 0x4338B7 with
    (0, height, 0). Hooks `kart_add` (offset × s), `kart_copy` (scale × s), `kart_light` (the
    copy's +2Ch × s once at the Car load). Pictures `size_cam/ss.jpg` (Winter, 50/100/200).
    The shield has no hit radius: the car's message fn refuses hits while car+274h is 2 or 3.
  - Shadow: `ProjectedShadow` at car+1DCh (init 0x479870: camera view window 5 × 5, far clip
    10, raster 0x80). The car update (0x433947..0x433ACA) takes the model's bounding sphere,
    radius × 1.2 (× 3.5 while respawning, anim 20/15), transforms only the centre by the frame
    (0x53D270) and calls 0x479A50 with it; the radius stayed unscaled, so the 200 % shadow was
    cut into pieces with straight edges. `kart_shadow` (0x433A35, 6 bytes) takes it × s.
    Pictures `size_cam/shadow.jpg` (before / after, Winter and Moorhuhn X).
  - Planner box round other karts (fn 0x439740, esi = the other car): progress ± 1.5 units
    ([esp+18h] = [esp+58h] = 3 units in laps, start [esp+50h]), lateral − 0.15, width 0.3 at
    [esp+5Ch]. `kart_obst` in place of the width's mov at 0x439962 (before geo_obst at
    0x43996A) makes it s times as long and wide round the same middle (`model.kart_obst`).
    Encodings checked by dumpbin: D8 E0+i = fsub st,st(i) (st0 − st(i)), DE F9 = fdivp
    st(1),st (st1 / st0, as in the steering code).
  - Left as they are: rocket lock-on 20 units ahead on the path (aiming range), places / laps
    (progress), stuck and reset checks (distance per second), sparks and dust (at the wheels,
    already scaled), sounds, the achievement test Täuschung (Fakebox 4 m from a box), the
    camera's wall test (it uses the scaled offset already).

## Bergwerk: a small kart jerks and loses speed, not the size's fault (2026-12-19, no change)

- **Seen by the user** (video of 2026-12-17, 33:43, own kart 50 %, the others 200 %): "the camera moves to left and right a bit weird". In the recording (race time 53.55..53.80, x 226, z 91, path 0.673, about 85 FPS) the kart is at full lock at 47.6 units/s; the throttle goes off, and in the next 0.2 s the speed falls to 36 and the heading goes 132 -> 136 -> 125 degrees. The camera only follows the kart. No item hit, no brake, the nearest kart 3.2 units away at unchanged speed.
- **Suspicion**: small karts lose speed like this more often (above 40 units/s without brake, more than 20 u/s²: the player at 50 % 17.8 % of the samples, 200 % karts 1.8 %). That compared a human driver with computer drivers.
- **Test** (`size_jerk.py race`, Bergwerk, the user's tuning, Tempo 200 %, 7 karts all at one size, computer drivers only, 50 to 55 s; windows of 0.1 s above 40 units/s, no brake, no kart within 5 units; about 1300 to 1600 windows per run). Share with a loss of more than 4 units/s: 60 FPS 50 % 3.1 %, 100 % 2.8 %, 200 % 2.6 %; 85 FPS 50 % 2.4 %, 100 % 2.3 %. **The size makes no difference.** At the user's place 1 loss in 104 windows over all five runs.
- What does make the difference is **off the throttle at full lock**: 19 to 62 % of those windows lose more than 4 units/s at every size (few windows, 12 to 43 per run), with the throttle on and the wheel not at the lock 0.3 to 1.2 %.
- The same move on purpose (`size_jerk.py lift`, full lock at 47 units/s, off the throttle after 0.3 s; speed at the lift -> 0.5 s later, left / right): 50 % 52 -> 44 / 30, 100 % 54 -> 36 / 30, 200 % 54 -> 36 / 27. The small kart loses no more than the normal one. So the kart slides, as the game's kart does. This fits the recording, but the swing back of the heading by 11 degrees was not reproduced at 50 %, so the exact cause at that place is not proven.
- **Nothing was changed**: there is no effect of the size to take away, and a softer lift-off would change the handling of every kart.

## Bergwerk in Formel 1: a large kart answers the steering late (2026-12-21, fixed)

- **Seen by the user** (video 2026-12-20 22-10-15, races 20261220_221038_c5_t5 and 222559_c5_t5, *Formel 1*): "steering weird with large kart ... in the first half of the lap ... maybe when there are small hills". The own kart was about 200 % (wheel loads at rest).
- **Cause.** `kart_scale` turned the lock (+18Ch) into atan(s x tan(lock)) and scaled both steering speeds with it. The vehicle's steering function (fn 0x43EE70: vehicle, degrees) first divides the angle by 1 + [params+1A4h] x speed^[params+1A8h] and only then takes the tangent (0x43EEBE) for both front wheels. So the lock's change was right at full lock at a standstill only. With *Lenkung* 200 % the lock is 80 degrees already: 200 % got 85.0 (x 1.06), 50 % 70.6; at speed the path was about 1/s as curved, at the lock too.
- **Measured** (`size_tap.py tap`, Moorhuhn X, *Formel 1*, 45 units/s, 60-FPS switch, 2 runs each within 0.2 degrees for the taps). Turn of the kart after a tap of 0.1 s / 0.2 s, and 0.5 s into a full lock: 50 % 6.2 / 23.4 / 73; 100 % 3.6 / 13.4 / 58; 200 % 1.9 / 7.1 / 32 degrees. In 250 cc (lock 40 -> 59.2) the same effect is smaller: 18 against 25 deg/s in the first 0.1 s (*Steering* above).
- **The hills are not it** (`size_tap.py hills`, Bergwerk, 7 computer karts all at one size, 50 s, one race each). First half of the lap, 50 / 100 / 200 %: time with a wheel off the road 12.9 / 4.7 / 5.5 %, jumps of the turn rate per second 0.63 / 0.29 / 0.14. The user's own kart had a wheel off in 12 % of the time (other driver, other line).
- **Fix** (`kart_steer`, KSTEER_SITE 0x43EEBE, model.kart_steer): the tangent x s; +18Ch, +184h, +188h stay stock. It holds for player and computer karts, and the raw angle at vehicle +274h (extra steering torque) is the stock one again. `kart_of_vehicle` finds the car (shared with `kart_drag`). In front of the steering function a converted angle would be wrong: the speed's part comes after it.
- **After** (same test, build `steer`): 0.1 / 0.2 s taps 3.6 / 13.4 degrees at 50, 100 and 200 %; held, after 0.5 s 59 / 59 / 48. 250 cc, 35 units/s, held: 100 % 44, 200 % 44 (before 34). At 20 and 30 units/s in 250 cc the front wheels are still up after the start: no use for this test.
- **Computer karts** (`hills`, 50 s, mean laps of 7 karts per race, before -> after): *Formel 1* 200 % 0.85, 0.89 -> 0.90, 0.93; 50 % 0.85, 0.90 -> 0.86 (one kart stuck at 0.23); 250 cc 200 % 0.76 -> 0.83. Wheels off and turn jumps within the spread of single races.
- To put a kart somewhere by hand, also write car+350h (its last place): without it the game moved the kart back.

## The size changed how fast a kart is: the contact margin (2026-12-21, fixed)

- **The rule (user, 2026-12-21):** "it should be a general rule that no tuning values should be influenced by the size in terms of how fast/agile a kart is". A new value or force that acts on the kart must be checked at 50 and 200 % with `size_speed.py`.
- **Seen by the user** (video 2026-12-21 22-14-31, about 11:30, *Formel 1*, own kart 200 %): smaller karts are faster; with 50 % the own kart is. In that race the opponents also had *Tempo* 150 %.
- **Cause.** The physics engine takes two shapes as touching from 0.01 apart ([world]+C014h, written at 0x4EB3F1, read at 0x4DC8AA; read in a running game: 0.010000), at every size. The chassis box's clearance over the road grows with s, the margin does not: under downforce the chassis of a small kart drags sooner and that of a big one later. With the chassis friction set to 0 (primitive +54h) all sizes were equal in every tuning tried: the chassis on the road was the only part that depended on the size. *Stärke* alone changes nothing.
- **Fix** (`kart_scale`, KSIZE_MARGIN, KSIZE_HALF_Y, `model.kart_scaled`): the box's half height +68h less 0.01 x (1 - s). Nothing at 100 %.
- **Measured** (`size_speed.py`, test `flat`: full throttle from 40 units/s on level road, no wheelie). 250 cc values of `215,275,125,100,..`: top speed 50 / 100 / 200 % before 60.3 / 63.4 / 66.1, after 63.4 / 63.4 / 63.7.
  All 20 presets and four extreme own tunings, sizes 50 / 100 / 150 / 200 and 100/200, 200/50, 50/200 (*Größe*/*Stärke*), speed after the same time, 50 / 100 / 200 %: 50 cc 33.9 / 33.8 / 33.8, 150 cc 42.4 / 42.4 / 42.3, 250 cc 54.7 at every size, 300 cc 63.7 / 63.9 / 64.0, *Formel 1* 67.7 / 68.0 / 66.7, *Rakete* 69.3 / 68.7 / 68.5, *Schwergewicht* 57.3 / 57.4 / -, *Schnecke* 20.6 at every size, *Maximale Energie* 116 / 118 / 114. Up to 3 % is left in the light, strong ones (*Federleicht* 59.5 / 57.9 / 56.7, *Wahnsinn* 63.6 / 62.8 / 61.2). *Glatteis* 54.7 at every size.
  A larger correction is worse: with 0.015 and 0.02 the 300 cc tuning is wrong the other way round (50 % 65.3 / 67.3, 200 % 62.1), so 0.01 is the value and not a fit.
- Brakes and steering per size (tests `brake`, `turn`, level start at 45 units/s): *Formel 1* down to 11 units/s in 6.7 / 7.3 / 7.3 units (50 / 100 / 200 %), 300 cc 50.2 / 49.8 / 49.4, 250 cc 55.2 / 55.7 / 55.5. Full lock, turned after 0.25 / 0.5 s: *Formel 1* 15 / 59 degrees at 50 % and 15 / 58 at 100 and 200 %, 300 cc 15 / 42, 15 / 41, 15 / 40. After 0.5 s the kart hits the edge of the track (Moorhuhn X) and bounces: the later numbers of `turn` say nothing.
- Item hits stop a kart in these tests, too (a run at 200 % fell from 60 to 15 units/s: the other kart's X-Feld). It is no effect of the size.
- **Whole races** (`size_race.py`, 7 improved computer karts of 50 / 100 / 200 % mixed, *Stärke* 100 %, Bergwerk and Ägypten, 14 races each, laps against 100 %, before -> after): *Formel 1* 50 % 1.02 -> 0.96 (+- 0.04), 200 % 0.93 -> 0.99 (+- 0.03); 300 cc 50 % 0.99 -> 1.05 (+- 0.02), 200 % 0.89 -> 0.92 (+- 0.03).
- **Open: computer karts at 200 % on Ägypten in 300 cc** drive 0.82 of the laps, before and after. Not the pace: the 90 % speed is 65.8 against 66.1. They are below 15 units/s for 29 % of the time (100 %: 16 %). `--stops`: most of it at lap 0.103 (wall of the bend), 0.18..0.19 and 0.231 (up.y about 0: tipped over at the wall). The computer drivers' line leaves room for a kart of normal width. All karts at 200 %: 0.34 laps in 40 s against 0.47.
- The friction of a contact is min(chassis 0.5, road about 0.2) (0x4EF8E1..0x4EF900).
- **What stays different: wheelies.** A kart that pitches about its rear wheels has a part of s x s in its inertia, which no scaling of the body takes out (it would need a negative inertia at 200 %). Full-throttle standing starts in *Formel 1* are wheelies: 50 and 100 % alike, 200 % varies from start to start. With *Motor* 1000 % and little downforce a 50 % kart rode on its tail (nose straight up) at 67 units/s where the others came down and reached 82.
- Traps of the test: a 200 % kart touches the other kart on the grid (2.4 instead of 3.9 apart) and is then turned off the line; the line now prints this and hits by items. Leave such runs out.

## The camera stayed in a small kart's head after a crash (2026-12-20, fixed)

- **Seen by the user** (video 2026-12-20 13-09-11, 15:21, Winter, own kart 50 %): after a crash the camera sat in the driver's head for about 4 s, at up to 210 km/h, until the next crash.
- **Cause.** fn 0x42A830: when the ray focus -> camera or a ball of 0.3 hits the track, +ACh = min(distance, 0.5) and the hold timer +B0h = 0.2 s. The update 0x42A450 lets +ACh grow by 4 units/s only while +B0h <= 0. Each frame with +B0h <= 0 a ball of radius 0.6 at the camera's place (fn 0x42A330, no push) sets +B0h again when it touches anything. Height of the camera over the road when it is near: 0.285 s + 0.6 c + 0.14 x +ACh (c = the camera's size): 100 % 0.9 and more, 50 % 0.57 + 0.14 x +ACh. After a wall (+ACh 0.5) the 50 % kart clears the 0.6 by 0.04; after a crash +ACh can be 0.15 to 0.3, and the ball touches the road for good. Only a jump or the next crash freed it.
- **Fix**: `cam_ball` (KCAM_BALL_SITE, radius x camera size below 100 %), `cam_grow` (KCAM_GROW_SITE, growth x size above 100 %: the way is twice as long at 200 %). The small ball (0.3) is unchanged: it keeps the near plane out of the walls. Python: `model.kart_camera_back`.
- **Measured** (`cam_stuck.py --at 0.923`: the camera follows each kart that comes to the user's place on Winter and is pulled in to 0.15; the user's tuning, 25 karts, 60 FPS). Time until it is back, median, and passes over 1.5 s, before -> after: 50 % 2.58 s (3 of 5) -> 0.78 s (1 of 7); 70 % 0.90 (1 of 11) -> 0.90 (0 of 13); 100 % 1.03 (0 of 10) -> 1.03 (0 of 11); 200 % 1.87 (10 of 10) -> 1.05 (0 of 10). Pulled in to 0.5 only (as by a wall), the old build was back in 0.70 s at 50 %: the first tests missed the bug for that reason.
- `cam_replay.py <recording.csv> <level.bsp> <size> <from> <to>` computes the camera along a recording without a game: the crash at 158.8 s pulls it in there too, the ball then 0.57 to 0.67 above the road. The long stay after that crash did not come out of it (its +ACh ended at 0.5), only the same state after the second crash.

## 25 to 400 % (2026-12-30, #41, 1.14-pre401)

User, 2026-12-29: "ist es möglich die gegner grösse (und meine) auf 25-400 zu erweitern?"; only *Riesen* / *Zwerge* go to 400 / 25, *David gegen Goliath*
stays at 50 / 200. 400 was kept (300 was the way out): no kart falls, sticks or hits itself at 400, and the laps are those of 100 % within the noise.
- **Codes** (`size_code`, `size_pct`, `STR_CODES` in consts/tuning.py): one byte as before. *Größe*: the percent up to 200, then 201..208 = 225..400 in steps
  of 25. *Stärke*: 0 *wie Größe*, 1..16 = 50..200 %, 17..24 = 225..400, 25..27 = 25, 30, 40. Old values keep their meaning. km_size / km_str hold codes,
  `kart_size_of` / `kart_str_of` give percent. The key R still draws 50..200, *Zufall* of the list only picks a preset.
- **Upright below 50 %** (`upright_roll`, 0x43F945, edi = vehicle, esi = its values, edx = the body's torque): the game's upright torque F (values +1E4h) x
  (-up.z, 0, up.x), its part round the forward axis, ((50 / size)^3 - 1) times on top. Flips of 7 karts at 25 % in 26 s, 250 cc: Winter 10 -> 1..4,
  Fabrik 10..14 -> 2..4. The whole torque x (50 / size)^3 also held the nose down, so 25 % started faster than 100 % (50 against 36 units/s at 1.5 s).
- **Speed** (`size_speed.py`): 250 cc go at 1.5 / 2.5 s: 25 % 35.1 / 63.5, 100 % 36.5 / 64.0, 300 % 37.5 / 64.1, 400 % 34.6 / 63.2. *Formel 1* after 60 units:
  25 % 75.5, 30 % 77, 40 % 97, 100 % 88, 300 % 90, 400 % 76. **Open:** the ends are slower there, it depends on how long the wheelie lasts.
- **Camera at walls** (`cam_near`, 0x42A94A): the game's shortest distance 0.5 lies in the driver's head of a big kart; now 0.5 x size. Back in 1.05 s at 300 / 400 % as at 100 %. Ägypten 0.66..0.90 at 400 %: 1 jump nearer in 118 s (four drives, 2026-12-30); the 0.28 a second of one earlier drive did not come back.
  On contact the game sets the distance at once to that shortest one, not to the free one. Above 200 % it now keeps the free distance it measured (2026-12-30, user's video: Bergwerk's tunnel).
  At 400 %, one drive each before / after, share of the time nearer than 3 units and jumps nearer a second: Bergwerk place 0.66..0.90 19.0 -> 3.1 %, 0.61 -> 0.25; Burg 0..0.66
  2.0 -> 0.0 %, 0.09 -> 0.00; Ägypten 0..0.66 3.8 -> 0.0 %, 0.17 -> 0.08. **Mixed** on Ägypten 0.66..0.90: under 3 units 1.7 -> 0.7 %, but under 6 units 2.9 -> 7.8 %, jumps 0.06 -> 0.28.
  Longest share with the camera pulled in: Fabrik's tunnel, 400 % 11 %, 300 % 21 %; 25 %: 21..36 % of the time.
- **A fall without end** (`fall_tick`, in race_tick): a small kart can slip through road and water; faster than FALL_SPEED 90 down it gets the game's reset.
- Crashes (`combos_side.py`, 25 against 400, side / back / front at 25 units/s, *Stärke* as size and crossed): the hit kart leaves at 4 to 34 units/s, nobody flies up.
  A 100 % kart can get under a 400 % one from the side for a moment (in 3 of 3 longer runs apart again after about a second); a 50 % one under a 200 % one did the same before the
  change, once for 5 s until a reset. The tool's old FAIL "speed" and "hit True" were wrong: its first sample held the other kart's speed from before the test, and the
  own kart was sometimes never at the place. It now waits until both stand there and says "no hit" / "not placed".

## Stärke: the mass apart from the size (1.14, #41; user, 2026-12-21: "weight in crashes")

`kart_scale` has two factors now: s = *Größe* / 100, m = *Stärke* / 100 (m = s with *wie Größe*). Table: KSIZE_SCALED, model: `kart_scaled(size, car, strength)`.
- m: mass +60h, downforce +180h, the track's drag (`kart_drag`). s x m: extra steering torque, its impulse, the upright torque (absolute torques; the inertia is stock x m x s, `kart_box` still divides by s). s: geometry, wheels, diff ratio, steering lock. 1/s: springs and damping (the game multiplies them with the mass, as the drive and the brakes: fn 0x42C276..).
- 100 % is the character's own mass (they differ by -15..+15 % of 20).
- Not scaled, as before with *Größe*: an absolute force of -5000 at 0x43F2D0..0x43F443 (contact with a type-2 object).
- Alone (`strength_test.py`, Ägypten, 250 cc, *Größe* 100): *Stärke* 50 / 100 / 200 start alike (14.1..15.2 at 0.5 s, 27.5..29.3 at 1 s, 48.1..48.8 at 2 s, 54.6..54.7 after 90 units; the spread is that of one kart from start to start), turn 116 deg/s on a path of 24.2 at 30 units/s (the test sometimes loses its steering input: a run of 30 deg/s, in the old build too), and reach every point of the track at the same time until a random crash or reset (median laps in 45 s: 0.537 at 100, 0.535 at 200; 50: 0.488 with a reset in 4 of 6 runs, 0.541 without).
- Driven laps are noisy: item boxes (top 65..68 units/s with a Turbodose; `drive` empties the item) and resets of 3 to 5 s. Compare the times at each 0.02 laps, not the laps.
- Crashes: rear hit at 24 units/s, loss of the moving / gain of the standing kart: 100:100 10.7 / 11.9, 200:100 7.7 / 15.6, 200:50 4.9 / 18.5, 50:100 13.9 / 8.0, 50:200 16.5 / 5.6. The ratios follow the masses.
- *Größe* 200 with *wie Größe*: the scaled Car values are those of the build before (mass 40, chassis 1.25, stiffness 10000, diff ratio 7.767, downforce 1, torques 12 and 400), the start too.
