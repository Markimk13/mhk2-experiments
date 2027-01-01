# Physics compared with the original and v1.8 (2026-12-31)

`sandbox/tools/phys_check.py` compares a build with a reference: whole races place by place, and placed drives (same start state,
same steering, each also 1 cm beside as the yardstick). Results of the first run: `sandbox/runs/phys1231/`.

- **Found and fixed (550bce0, #32):** `hide_faces` folds a removed face into a point (three equal indices). The triangle list of a
  leaf (0x4D72C0, case 0x4D73A4) took it unchecked, and a chassis on the road hit it: 12 to 16 km/h lost in 3 to 4 steps, builds 1.11
  to 1.14-pre464. `removed_skip` (`payload/water.py`, jump at 0x4D74A6) leaves out triangles with three equal indices.
- **Found and fixed (a102f9d, #32): Insel's jump ramp, the landing at (39, -246).** With *Formel 1* at 200 FPS a kart lost 61 km/h in jerks
  instead of 40, builds 32e61b9 to 1.14-pre489. The cause sits before the jump: the crest of the ramp deck, see *A box flat on a crest* in
  [Tracks and championships](mhk2-tracks-and-championships.md). The same fault at the hop at (45, 26): 32 instead of 6 km/h. Not measurable at 60 FPS, in
  150 cc and with *300 cc*. A single drive there loses 0 to 96 in every build: compare 40 or more.
- **Intended differences to v1.8:** the grip fix (`drive_grip`, 0x43FB71) and the seam fix (`seam_normal`). A build without these and
  the removed faces drives like v1.8.
- **60 against 200 FPS:** the switch evens out the springs, not the chassis rubbing on the road. *Federleicht* is 5 to 25 km/h slower at
  200 FPS, in v1.8 too. A fix would change all driving: left alone
  (user, 2026-12-31). The plan for fixed 60 steps per second and why it is not built: [Fixed 60 steps](mhk2-fixed-60-steps.md).
- **Reading the results:** whole races are noisy (one race per side shows only large changes). A place flagged by `drives` is a lead:
  repeat it alone with `"at": [steps], "reps": 3`. Ten places in a row on Burg were such an artefact.
- **A new check must be tried on a build that has the fault.** The first short plan missed it. The fixed starts in
  `sandbox/fixtures/phys/` cover Burg, Winter and Insel's landing (a038cbd) with *Formel 1* only. The landing is judged by the mean of 80 drives
  per build: flagged from 10 km/h more than the reference and z 2.5 on. Against v1.8: 32e61b9 +18.7 (z 5.0) and 513d4c1 +20.1 (z 5.4) flagged,
  a102f9d -0.6 (z -0.1) not.
- **Second look at a102f9d by another session:** landing, 80 drives per build, km/h in jerks: parent 39.6, before 63.0, a102f9d 38.6, without the
  seam fix 41.1, v1.8 41.0 (standard error 2.9, before 1.3). Short plan against v1.8: no place flagged in both starts.
- **Open lead, not the seam or grip fix:** Insel's hill at (-347, 178), *Formel 1*, 200 FPS, computer karts of the check (full pace). Crash, fall
  or reset there: 28 of 84 karts in v1.8 (33 %), 17 of 36 (a102f9d), 21 of 36 (513d4c1), 19 of 36 (629c917), 24 of 48 without the grip fix, 24 of 48
  without the seam fix and edge flags. Laps driven are the same (0.963 against 0.961 in 62 s). Cause not looked for.

### The landing on Insel, measured (a102f9d; km/h lost in jerks, mean)

| Place | n per build | parent 629c917 | before the fix | a102f9d | without the seam fix |
| --- | --- | --- | --- | --- | --- |
| Landing, Formel 1, 200 FPS | 80 | 41.9 | 60.9 | 40.2 | 38.9 |
| Landing, Formel 1, 60 FPS | 40 | 16.9 | 19.2 | 21.3 (+-4.5 each) | 17.8 |
| Landing, 300 cc, 0.9 s | 40 | 8.7 | 9.1 | 9.4 | - |
| Landing, 150 cc, 0.9 s, start 148 km/h | 40 | 4.0 | 3.7 | 4.9 (+-0.5 each) | - |
| Insel, whole lap, Formel 1 | 178 places x 3 | 6.42 | 6.99 | 6.53 | - |
| Insel, whole lap, 300 cc | 138 x 3 | 6.19 | 6.30 | 6.33 | - |
| Burg, whole lap, Formel 1 / 300 cc | 153 / 191 x 3 | 18.82 / 3.01 | 18.70 / 2.93 | 18.94 / 2.97 | - |
| Sumpf, whole lap, Formel 1 / 300 cc | 129 / 174 x 3 | 13.05 / 3.00 | 12.71 / 2.60 | 12.85 / 2.65 | - |
| Over Sumpf's low bridge, 300 cc | 70 | 7.3 | 7.2 | 7.5 | 7.7 |

The lap runs stopped at their time limit, so some places have 2 drives instead of 3.

- Two builds with one rule off each, landing, 80 drives: without the edge rule 41.8, without the face rule 40.5, both on 63.3.
- Sumpf 39:02 in the game (`seam_drop.py`, t 7.8467): jumps 14 of 39 (parent), 2 of 40 (before), 0 of 37 (now). Offline, false contacts of 400
  placements at 38:49 / 39:02 / 223725: parent 75 / 319 / 76, before and now 0 / 1 / 0.
- Burg's climb (`climb_test.py`, Kroet, Federleicht, 8 runs), lowest speed: parent 179 to 194, before 185 to 197, now 184 to 197.
- `phys_check.py` short against v1.8 / the original: three leads, repeated 45 times each with five builds. Winter (-119, -3) and Insel (73, 235): the same in all builds.
  Insel (212, -26): 5 km/h against 2.5 in v1.8, also in the parent, gone without the grip fix: the known difference.
- `contact_host.py` tracks 01..08: 0 unexpected; all edges on: 0 changed. patch-check: 39789 instructions, 0 mismatches. 522 unit tests.
- `climb_test.py` cannot do Sumpf's bridge with the recordings at hand: they start in the middle of the lap or hold a reset. `phys_race.py` places with `"follow": true` and `"at"` can.
- `at_prog` of a places job counts `prog`, not `pathprog`: on Sumpf the two differ, so the start was at another place.
