---
name: mhk2-walkthrough
description: "The walkthrough (1.14, built 2026-12-19, `payload/tour.py`): the settings of Erweitert and the tuning class open step by step by winning championships; the state in settings.dat, `tour_open` and every place that asks it, the page in place of the main menu (Menu::SetPage reads the page number again), the short tuning page, hidden rows, old saves, what the tests need (`restore(tour=True)`), `tour_test.py`"
---

## The idea (user, 2026-12-19)

"the main goal is to have more like a walkthrough to introduce all new features of the patch (not sure
about Herausforderungen and other things)"; "if he sees the tuning page the first time, these are a lot of
new things at once". So: each step opens after a championship won with something of the step before.
Any changed value counts, easier ones too. *Herausforderungen*, stats and phantoms are never locked; two tips
(first achievement, first record) point to them. The player table is in `docs/walkthrough.md`, the
code in `docs/how-it-works.md` (Walkthrough).

## State

- Fields behind *Startplatz*: `TOUR_MARK` gp+0x2DB8 "TOUR", `TOUR_STEP` 0..6, `TOUR_DONE`, `TOUR_PEND`
  (bit n = page n: 1..6 steps, 7 tuning class, 8 its whole page, 9 first achievement, 10 first record).
  One free dword is left (0x2DC8) in front of the tuning values' block.
- No marker (`model.tour_start`): level >= 5 -> all open; a championship 1 won (mask & 1Fh; bit 5 comes
  from the tuning values) -> step 1; else 0. `tour_init` writes the marker at the first main menu.
- `tour_open(n)`: "below" = locked, keeps every register, argument on the stack (`t_tour(a, n)` in
  common.py, 7 bytes). `FREI` (*Alles freigeschaltet*) opens everything. Step 7 follows the level only,
  step 8 the done bit only.
- A locked setting races at the game's value, the save keeps its value. A new setting of *Gegner* or
  *Items* needs `t_tour` in its reader in the race, in its row (`opp_hidden`), `ch_custom` and the line
  under *Erweitert*.

## Traps

- `Menu::SetPage` (0x413DE0) gets the page number in a variable, calls its three builders (0x41A5A0,
  0x41FFF0, 0x422420 = our `page_build`) and then reads the variable **again** (0x413E25). So a
  builder can write another page number there: `tour_build` shows page 2Dh in place of page 0.
- The game drops an empty line of a text, also one with a space. `<br><color 0 0 0 0>.</color><br>` keeps it
  (`orange()` in texts.py).
- "not equal" without a register: `test esp,esp` (`opp_perchar`, `items_peritem` while locked).
- *Pro Figur* opens with *Gleich schnell*, *Pro Item* with *Alle gleich* chosen (only when *Standard* was), because with
  *Standard* nothing would change. Both stay off until the player switches them on.
- The short tuning page: 250 cc (the default) becomes *300 cc* at the first visit. Values that none of
  the five presets has mean that the player knows the whole page (*Alles freigeschaltet*): it opens for good.

## Tests

- `ghosttest.restore()` writes the walkthrough as **complete** into the test save; without that every
  older test of *Gegner*, *Items* and the tuning page would find its rows hidden. `restore(tour=False)` is the
  fixture as it is (step 1: its mask has championships won).
- `tour_test.py <out dir> [steps] [later] [tuning] [race] [tips] [saves]`: the way of a new player with pictures, the keys,
  what counts in a race, old saves, the save after a restart. A win is made with `classtest.trophy_page`
  after `RT_TROPHY` is cleared. `menu_markers.py` has the pages, `menu_shots.py` walk and tunefirst the docs' pictures.
