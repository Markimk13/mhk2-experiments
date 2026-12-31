# physik60: the game at a fixed 60 steps per second, the picture smoothed in between (plan, 2026-12-31)

**Decided 2026-12-31: NOT built.** The user first wanted it as the last step before 1.14 (*Federleicht* is slower at 200 FPS than at 60), then dropped it when the plan showed more hard hits
at 60 steps: "ah, dann lassen wir es. ich kann mich erinnern, dass 60 FPS mit RTSS bei hohen speeds andauernd nicht vorhandene kollisionen gemessen haben." So steps 0 to 8 below are open work only if
somebody asks for it again; the hard hits (section 4) are the question to answer first. For players: `docs/60fps-physics.md`.

Only read, nothing built, no game started. **[read]** = seen in the disassembly or our code; **[to trace]** = assumed, first job of the step that needs it.

## In short

- **Do not fix only the physics, fix the whole game update.** The frame loop calls the update (0x463730) and the drawing (0x463260) one after the other [read]. So: run the update in steps of 1/60 s, as many as are due, and draw as often as today.
  Everything inside then behaves as in the original at 60 FPS, without a change to items, computer karts, rules or our own hooks.
- **Picture:** between the last two steps (interpolation). Costs a constant 16.7 ms.
- **Setting:** a third value in the row *60-FPS-Fahrphysik*, in the bytes it already has. Before and after in one build.
- **What speaks against it, to be known before building:** at 60 steps the fast presets have **more** hard hits than at 200 FPS, not fewer; the camera follows later; steering answers about 20 ms later. The user plays at 200 FPS, so all three are changes for them.
- **First trial costs nothing:** drive today's build limited to 60 FPS. The driving is then the one of the plan; only the picture is less smooth.

## 1. Where the step is made

Frame loop 0x472D40 [read]: time since the last frame; under 5 ms it returns; above 0.3 s it is cut to 0.3; then input (keyboard 0x45FF30, mouse 0x4603D0, gamepad 0x45CE00, actions 0x45C850), update 0x463730(dt), drawing 0x463260.
The race's update is 0x4067B0, its drawing 0x405670. `RwPhysics::Update` (0x469060) is called at one place, 0x406F7F, inside the race's update.

**The change:** behind the time measurement, add dt to a store; while 1/60 s is in it, run input and update with dt = 1/60; then draw. Only while the race state runs (its pause page included). Menus stay as they are.
No step due: input is not read either, so a key press is never seen twice or lost between steps.

**Why not only `RwPhysics::Update`** (game at 200, physics at 60; `prep_fps.py` builds this as `auto_phys60.exe`): the kart's position stands still for 2 to 3 updates, and everything that compares two updates goes wrong or must be rewritten: crash sound (speed change since the last update), lap test, water and border, driver animation. It also leaves items and computer karts dependent on the frame rate.

| Part | Today | In the plan | What changes against 200 FPS |
|---|---|---|---|
| Kart forces 0x43F700, contacts, solver | per physics step, 5 ms at 200 FPS | step 16.7 ms | the aim: the same at every frame rate. Chassis friction as at 60 FPS |
| Springs (`suspension`) | 60 FPS values by the switch | dt = 1/60, so both formulas agree | nothing to do |
| Wheel spin in the air (x 0.995 per step) | per step | per step | decays 3.3 times slower, as at 60 FPS |
| Player's steering 0x42C8E0 | x dt | per step | same speed, read every 16.7 ms |
| Computer karts' controllers 0x439EF0 | every other update: 100 per s | 30 per s | they steer less often; as at 60 FPS |
| Their power-ups (`ai_item_chance`) | scaled by dt | unchanged | none (exactly 800 at 1/60) |
| Crash sound and animation 0x4322A5 | fixed limits per update | per step | **about 3 times as many scratches in fast curves** (user noticed it at 60 FPS on 2026-12-03). Needs a decision, section 6 |
| X-Feld (x 0.96), Glibberkugel (x 0.95) per update | 200 times per s | 60 | they brake more softly: after 0.5 s 29 % of the speed left in place of 2 % (X-Feld) |
| Rocket (`rocket_step`), other items, timers | x dt | per step | longer steps, 3.3 times; hits as at 60 FPS |
| Triggers, traps, water, borders, reset | per update | per step | a kart moves up to about 1.2 units between two tests (0.35 at 200) |
| Lap test 0x432F44, race clock, lap times | per update | per step + correction, section 3 | |
| Phantom recorder and replay 0x43B3D0 | clock + dt, a frame every 0.2 s | per step | recording always at the same rate: the 23 ms offset between frame rates goes |
| Camera 0x42A450 | direction smoothed by a fixed share **per update**, no dt [read] | per step, then smoothed | follows about 3.3 times later than at 200 FPS, as at 60 |
| `race_tick`, `km_run`, traps, `ch_finish` | dt of the race update | per step | none |
| `st_frame` (stats, top speed) | runs in the HUD's drawing, step = race clock difference [read] | per picture | pictures without a step give step 0. Must be checked for a division and for `RT_VTOP` |
| `race_hud`, HUD, minimap | per picture | per picture | none (minimap at 60 per s) |
| View distance in the drawing (0.95 / 0.05 per picture) | per picture | per picture | none |
| Particles, sound | update | per step | particles move 60 times per s, not smoothed |
| Race recorder (tool) | reads every frame | the same | sees 60 states per s; its smoothness is that of the steps |

A frame longer than 1/60 s makes several full updates in place of one update with several physics steps. Limit: 5 steps per picture; below 12 FPS the race runs slower than real time. Whether the update of 50 karts is cheap enough must be measured (the loop already times both parts: 0x87B0D8 update, 0x87B0D4 drawing).

## 2. The picture between two steps

| | Interpolate (last two steps) | Extrapolate (last step + speed) |
|---|---|---|
| Lag of the picture | 16.7 ms, constant | 0 |
| Errors | none, only places the kart was at | at a hit, a landing or a wall up to 0.5 units too far, then a jump back |
| Verdict | **recommended** | no: shows jerks exactly where the user is sensitive to them |

Reading the keys adds 8 ms on average (at most 16.7), today 2.5 ms at 200 FPS. In all about **22 ms later than now at 200 FPS**, 17 ms later than now at 60 FPS.

**How:** after each step keep the pose (place, rotation) of every smoothed thing, the last two each. Before the drawing write the mixed pose into its frame, after the drawing put the true one back. The physics, the rules and the recorder never see a mixed value.

| Thing | How |
|---|---|
| Karts, both models (car+1C0h / +1C4h) | root frame; place linear, rotation as a quaternion. The driver hangs below it and follows [to trace]; its animation stays at 60 per s |
| Wheels | the update turns their frames (0x4320B7..0x432185) [read]. Steering angle can be mixed; the rolling angle only by the shorter way round, or not at all |
| Camera, one per player | mixed like a kart, from its final place, so walls stay respected. Kart and camera must come from the same moment, else the kart trembles in the picture |
| Shadow (car+1DCh) | placed in the update (0x433947..) [read]: mixed with the kart, else it trembles below it |
| Shield, siren, marks, flames | as the kart [to trace, each] |
| Rockets, Glibberkugeln, crates and barrels | the same list of poses |
| Phantoms | the same; or replay at the picture's time, which their spline allows |
| Particles | not smoothed. Most stand still in the world |
| Split screen | both cameras; the mix is made once per picture, before the first half |

**No smoothing** over a jump: when a thing moved more than 3 units in a step (the fastest karts make about 1.2) or its state says reset / respawn, at the race start, after a camera change and rear view, at the first picture of a new element. A slot that is used again must not mix with its old owner.

**Per frame rate:** 200 FPS: 3 to 4 pictures per step. 144: 2 to 3. 75: 1 or 2. 60: mostly 1, now and then 0 or 2 because no display runs at exactly 60; the mix hides that, at the price of the 16.7 ms. Uneven frames: the picture shows the state of exactly 16.7 ms ago, so motion stays even.
I advise against "one picture = one step" at about 60 FPS: the race clock would no longer be real time.

## 3. Times to 1/100 s

Today a lap ends at the first update behind the line and is cut to hundredths, so up to 5 ms late at 200 FPS and 16.7 ms at 60. With fixed steps **without a correction** times would come in jumps of 16.7 ms.

**Correction:** the progress just before and just behind the line gives the share f of the step at which the kart crossed. Lap time = clock - (1 - f) / 60, and the next lap's clock starts with the rest, not with 0 (the lap code stores the time at 0x4306E3 and sets the clock to 0 at 0x430718 [read]). The error left is far below 1 ms.
The same share is needed for: the finish of a challenge's stretch, its start behind the green light, the order of two karts in one step (then really exact; `finish_order` stays as a net), the split times, a phantom's total time. **Not** for a jump over the line by a reset.

## 4. What it means for the player

| | Still valid? |
|---|---|
| Files, highscores, best times | stay, nothing is converted. But a time driven at 200 FPS and one at fixed 60 are not the same driving |
| Phantoms | replay as before (recorded places, own spline) |
| Speed, most presets | median after 1 s within 2 km/h between 60 and 200 FPS (11 combinations, Burg and Winter); whole races of 50 to 150 cc and 300 cc within 2 km/h |
| *Federleicht* | 5 to 25 km/h faster than now at 200 FPS: old times are easy to beat |
| Medals (`CH_PACE_*`, presets, *Am Limit*, top speeds) | **must be measured again**: paces come from the computer karts, which steer less often and crash differently at 60. Until then the medals count only in today's mode |
| Computer karts, item chances | as at 60 FPS; the shortcuts' computed jumps and speed limits were tuned at 200: check |

**Hard hits, the main risk** (existing measurements, *Formel 1*, switch on, after the removal of the side faces): Burg 34 per race at 60 FPS against 14.5 at 200 (`runs/i32o`). Tonight's placed drives, km/h lost in jerks per place, 60 / 200 FPS: Burg *Formel 1* 43 / 35, *Federleicht* 19 / 13, 250 cc 9.4 / 4.3; Winter *Federleicht* 30 / 12, *Formel 1* 22 / 20; but Winter *Rakete* 39 / 48 and *Schwergewicht* 27 / 32. Part of it is the steering replayed blind.
The user asked for this whole comparison because of such small jerks. A fixed 60 may trade the slow *Federleicht* for more of them.

**The other way round, for comparison: fixed 200 steps.** Also the same at every frame rate, exact times, no lag, medals and times stay valid, nothing to smooth at 200 FPS. But *Federleicht* stays slow, and players at 60 FPS get the driving of 200. It does not do what the user asked for; worth one sentence to them.

## 5. The setting

The row has two values today, in 3 bytes at gp+4Dh: "60F" (on; anything but "OFF" counts as on since 1.14) and "OFF".

- Third value, bytes `36 30 53` "60S": *60-FPS-Fahrphysik: Aus / An / Fester Takt* (name to be chosen by the user).
- **Old versions:** 1.14 builds before it read "60S" as *An*, 1.13 and older as *Aus* (they want exactly "60F"). Harmless.
- No new block, no changed layout. `phys_flag` stays "not OFF"; `suspension`, `limit.py`, the pause page and `CH_SWAP` read the same dword and must be looked at for the third value.
- Read at the race start and held for the race, so no change in the middle of one.
- **Challenges** force the switch *An* today. They keep that until the medals are measured, then force the third value.
- Highscores: today no list keeps the switch apart. Recommendation: leave it so while it is a trial.
- Comparing: the same phantom of the player in both modes, one after the other, in one game.

I see no better way: two builds side by side would need two installs and mix up the saves.

## 6. Risks

1. More hard hits with fast presets (section 4). If only this fails: finer physics **inside** the fixed step (4 substeps per 1/60 s). Tested in 2026-11 at 60 FPS: hits with nothing near 24 -> 8, but hits on faces flush with the road 11 -> 17..20, 6 to 13 % less way for the computer karts, and it drives like 200 FPS again. So it is no way out for *Federleicht*.
2. Crash sound in curves. Proposal: compare with the change of the step before, so only a sudden one counts. Alters the rule 0x4322A5, only in the new mode.
3. Camera later than the user is used to. Could be brought to the feel of 200 FPS by adjusting the share per step (1 - (1 - s)^3.33), only in the new mode. User's decision after driving.
4. 22 ms more delay: noticeable for some at 200 FPS.
5. Something trembles against the kart because it was forgotten in the list. Found by eye and by pictures; every item, variant, mark and size has to be seen once.
6. A hook of ours that changes state in the drawing, or counts pictures. To be listed completely in step 2; known: `st_frame`, the HUD hooks, `screenshot`.
7. High downforce: the limit `limit.py` holds was made for a 1/60 s step, so it fits; *Maximale Energie* must be driven all the same.
8. 50 karts below 60 FPS: several updates per picture can start a spiral; hence the limit of 5.

## 7. Steps, each with its stop

| Step | What | Stop when |
|---|---|---|
| **0. The user drives** | today's build limited to 60 FPS (their limiter, the switch *An*): *Federleicht*, *Formel 1*, one class without tuning, Burg and Winter. Nothing to build | the driving, the camera or the jerks are not better than at 200 FPS. Then the plan is over: smoothing changes only the picture |
| **1. Measure** | hard hits per lap at 60 and 200 FPS with today's build, all presets, 3 races per side on Burg, Winter, Insel (`phys_check`, builds exist) | clearly more hits with presets the user drives, and they do not want to pay that |
| **2. Smallest build** | steps in the frame loop, a test switch, smoothing only for player 1's kart, wheels, shadow and camera; one track, one player, no items, no computer karts | picture trembles or the delay disturbs the user at 200 FPS |
| **3. Proof of the same driving** | placed drives: new mode at 60, 144, 200 and 1000 FPS against today's build at 60. Expected: equal within 0.1 km/h, since the steps are the same | they differ: something still depends on the picture. Find it before anything else |
| **4. Times** | the share of the step at laps, finish, challenge; tested against a recording at 1000 FPS | error above 2 ms |
| **5. Everything drawn** | computer karts, items, props, phantoms, split screen, resets, rear view, sizes 25 to 400 % | |
| **6. Setting and texts** | third value, all languages, docs, old saves | |
| **7. The user compares** | both modes in one build; decides what is the default and whether *An* stays | |
| **8. Medals** | paces of all presets and sets, *Am Limit*, top speeds, shortcuts in the new mode. Only if it becomes the default or the challenges use it. The largest test part: the first measurement of the sets alone was 512 races | |

**Tests at the end:** `phys_check.py` long plan in the new mode at 60 against 200 FPS (placed drives must agree to 0.1 km/h, *Federleicht* on Burg's climb about 247 km/h after 2 s at both) and new mode against the original at 60 FPS up to 150 cc; `phantom_timing.py`; `finish_test.py`; `challenge_times.py`; `items_*`, `variants_*`; `kart_size_test.py`; the whole row of `jobs.py` with the switch in both modes, since *An* must stay byte for byte the same driving.
The long plan needs one addition: it fixes the build and the frame rate per job, not yet the switch's value.

## 8. Questions for the user

1. **Step 0 first?** Recommended: yes, before anything is built. It answers the main question in ten minutes.
2. Camera in the new mode: as in the original at 60 FPS, or as now at 200? Recommended: as now.
3. Crash sound in curves: as the original at 60, or only for sudden hits? Recommended: only sudden hits.
4. Should the new mode become the default? Recommended: no, not before step 8.
