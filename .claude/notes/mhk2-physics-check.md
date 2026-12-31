# Physics compared with the original and v1.8 (2026-12-31)

`sandbox/tools/phys_check.py` compares a build with a reference: whole races place by place, and placed drives (same start state,
same steering, each also 1 cm beside as the yardstick). Results of the first run: `sandbox/runs/phys1231/`.

- **Found and fixed (550bce0, #32):** `hide_faces` folds a removed face into a point (three equal indices). The triangle list of a
  leaf (0x4D72C0, case 0x4D73A4) took it unchecked, and a chassis on the road hit it: 12 to 16 km/h lost in 3 to 4 steps, builds 1.11
  to 1.14-pre464. `removed_skip` (`payload/water.py`, jump at 0x4D74A6) leaves out triangles with three equal indices.
- **Intended differences to v1.8:** the grip fix (`drive_grip`, 0x43FB71) and the seam fix (`seam_normal`). A build without these and
  the removed faces drives like v1.8.
- **60 against 200 FPS:** the switch evens out the springs, not the chassis rubbing on the road. *Federleicht* is 5 to 25 km/h slower at
  200 FPS, in v1.8 too. A fix would change all driving: left alone
  (user, 2026-12-31). The plan for fixed 60 steps per second and why it is not built: [Fixed 60 steps](mhk2-fixed-60-steps.md).
- **Reading the results:** whole races are noisy (one race per side shows only large changes). A place flagged by `drives` is a lead:
  repeat it alone with `"at": [steps], "reps": 3`. Ten places in a row on Burg were such an artefact.
- **A new check must be tried on a build that has the fault.** The first short plan missed it. The fixed starts in
  `sandbox/fixtures/phys/` cover Burg and Winter with *Formel 1* only.
