---
name: mhk2-walkthrough
description: "The walkthrough (1.14, built 2026-12-19, `payload/tour.py`): the settings of Erweitert and the tuning class open step by step by winning championships; the state in settings.dat, `tour_open` and every place that asks it, the page in place of the main menu (Menu::SetPage reads the page number again), the three steps of the tuning class, hidden rows, old saves, what the tests need (`restore(tour=True)`), `tour_test.py`"
---

## The idea (user, 2026-12-19)

"the main goal is to have more like a walkthrough to introduce all new features of the patch (not sure
about Herausforderungen and other things)"; "if he sees the tuning page the first time, these are a lot of
new things at once". So: each step opens after a championship won with something of the step before.
Any changed value counts, easier ones too, except
*Tempo* in step 1: it has to be faster than the class's own (user, 2026-12-20: "left side 2nd node should be
with faster pace (not just changed pace)"). Stats and phantoms are never locked; two tips
(first achievement, first record) point to them. *Herausforderungen* open step by step too since 2026-12-31 (below). The player map (mermaid) is in `docs/unlocking.md`, the
code in `docs/how-it-works.md` (Unlocking).

## The order (user, 2026-12-20: "first all Gegner, then Items, so editing Gegner also unlocks one step earlier")

1 *Tempo*, *Verbesserte Fahrer*; 2 *Computer-Karts*, *Startplatz*, *Abkürzungen*; 3 *Pro Fahrer*, *Größe*; 4 *Items* and
*Bearbeiten* of *Fahrer* (`TOUR_CHARS_EDIT`); 5 *Pro Item*; 6 *Bearbeiten* of *Items* with *Größe*, *Treffer*, *Dauer* of the page *Items*; then the variants of the items
(`TOUR_VARS`, 12: a bit of `TOUR_DONE`, `TOUR_STEP` stays 6), by a win with *Pro Item* and own values (no built-in preset, `tour_win_vars`).
A save of up to 1.14-pre140 ("TOU2") gets them with their page when step 6 and the whole tuning page were open (`tour_convert2`).
1.14-pre98 to pre105 had *Items* as 3, *Pro Fahrer* as 4 and *Bearbeiten* of *Fahrer* in 5 (marker "TOUR", now
"TOU2"). `tour_convert`: old step 3 becomes 4, everything else keeps its number, the waiting pages 3 and 4
change places. Checked for each old step: nothing open gets locked, a second start converts nothing
(`tour_test.py old`). The code may go when nobody has such a save any more (it was never in a release).

## The tuning class in three steps (user, 2026-12-20: "can we unlock the tuning class in 2 steps too?", "Build it")

`TOUR_TUNE` (7) five presets; `TOUR_TUNE_MORE` (11) all built-in presets and *Bearbeiten* with the first
`TOUR_EDIT_ROWS` rows (*Übersetzung*, *Motorkraft*), by a win with a built-in preset; `TOUR_TUNE_ALL` (8) the
rest and the own presets, by a win with values of no built-in preset. 11 came later and took the next free bit,
so the old bit 8 still means everything and no save needs a conversion (`tour_open(11)` = bit 11 or 8).
- A new reader asks `TOUR_TUNE_MORE` for "all presets" (the draw, *Am Limit*, `pick_details`, *Alles
  Standard*, the achievements f1 and presets) and `TOUR_TUNE_ALL` for the other rows and own presets.
- The tab *Strecke* (*Runden* and the resets) opens with *Pro Fahrer* (`TOUR_CHARS`; `opp_hidden`, `reset_custom`, which `laps_on` asks too).
- Second step: "Geändert" stands alone in the own column (item `OWN_SLOTS`, y of the first line); while it is
  not shown, the column goes and the other three move by `TOUR_PICK_SHIFT`.
- `tour_tune_page` opens the whole page for good only for an own preset or six other values that are no
  built-in preset's (`model.tour_keeps_values`), never for the two rows the player edits.

## The line under *Erweitert* (user, 2026-12-20: "it shows Gegner: Geändert but should show the stats")

Every reader did ask `opp_perchar` / `items_peritem`, so a locked *Pro Fahrer* was off everywhere. The line was
wrong for another reason: `erw_opp` and `erw_items` turned **any** changed row into "Geändert". They list the
changed values now (`model.erw_parts`, `erw_line`); "Geändert" (with the base since 2026-12-28: "Riesen (geändert)") is left for own values of *Fahrer* / *Items* with
*Pro Fahrer* / *Pro Item* on and open. One line per open part since the same day ([Menu extras](mhk2-menu-extras.md), "The page Erweitert").
*Zufall* and *Standardwerte* on the tab *Tuning* ask step 7 too: with class 5 still chosen but locked, the tuning values stay.

## State

- Fields behind *Startplatz*: `TOUR_MARK` gp+0x2DB8 "TOU3" ("TOU2" up to pre140), `TOUR_STEP` 0..6, `TOUR_DONE`, `TOUR_PEND`
  (bit n = page n: 1..6 steps, 7 tuning class, 8 its whole page, 9 first achievement, 10 first record, 11 its second step).
  One free dword is left (0x2DC8) in front of the tuning values' block.
- No marker (`model.tour_start`): level >= 5 -> all open; a championship 1 won (mask & 1Fh; bit 5 comes
  from the tuning values) -> step 1; else 0. `tour_init` writes the marker at the first main menu.
- `tour_open(n)`: "below" = locked, keeps every register, argument on the stack (`t_tour(a, n)` in
  common.py, 7 bytes). `FREI` (*Alles freigeschaltet*) opens everything. Step 7 follows the level only,
  step 8 the done bit only, 11 bit 11 or 8.
- A locked setting races at the game's value, the save keeps its value. A new setting of *Gegner* or
  *Items* needs `t_tour` in its reader in the race, in its row (`opp_hidden`), `ch_custom` and the line
  under *Erweitert* (`erw_opp`, `erw_items`, `model.erw_parts`). The grey line there follows `ch_custom` by itself.

## The challenges open step by step (1.14, #35, #45, 2026-12-31, `payload/challenge_unlock.py`)

- `TOUR_CH` (13): the button *Herausforderung*, *Level* and *2 Spieler*, from class level 3 (championship 2 of 150 cc; the tuning class is not needed). `CH_STAGES` 14 to 18: *Täglich* (level 2.1 open),
  *Gespeicherte* and *Speichern* (3.1), *Zufall* (4.1), *Seed eingeben* (5.1), the months (6.1).
- Nothing new is saved but bits 13 to 18 of `TOUR_DONE`: 13 the intro page was due, 14 to 18 "this part was used" (so it is not new any more, and it never closes again). The stage itself comes from the
  medals: `lv_look` fills `km_lvopen` when *Rennmodus*, a challenge page or *Statistik* is built, `tour_open(14..18)` reads it: open with the first level of its group or of a later one. Never ask it in a race for another purpose without that.
- `sv_open`: *Gespeicherte* and *Speichern* also stay open while there is a saved challenge (`km_lvopen` byte 7).
- The intro page is skipped when the save has driven a challenge (`ST["ch"]`); the open parts then count as used (`ch_seen`).
- Two players: `tp_levels` (the open groups and the next one, from 6.1 all with the months), `preset_lim` / `preset_ok` (before 2.1 the classes and `TOUR_PRESETS`; from 2.1 all with a name; from 4.1 *Maximale Energie* and *Mix*).
  `offers_make` ORs the locked ones into the presets already taken, so the draw is unchanged when all is open. Mirror: `challenge_stage`, `challenge_two_levels`, `challenge_presets_out`, `challenge_roll_offers(..., stage)`.
- A locked tab is a label with the text of a grey button (`TXT_CHU_TAB0`): `tab_place` counts it by its colour, `tab_side` goes past it. The line above the tabs (`ch_news`, left of the logo: x `CH_X_NEWS`): what is new, green until it was used, else what opens next.
- `ACH_CHALLENGES` in `ACH_NEED`: those achievements show *?* until their part is open. `lvall` (*Alle Level geschafft*) needs any medal in all 48 levels.
- `TOUR_DONE_ALL` has all bits (tests, `--unlock-tuning`), `TOUR_DONE_START` what an old save with the tuning class gets: no challenge bits.

## Hidden rows have no effect (1.14, user 2026-12-23: "ja, ausgeblendete sollten keine auswirkungen haben")

What a tab hides (`opp_hidden`: *Tempo*, *Verbesserte Fahrer*, *Größe* with *Pro Fahrer* on; *Spezial-Items*, *Größe*, *Treffer*, *Dauer* with *Pro Item* on; what the walkthrough
has not opened) counts nowhere, and its value stays in the save. Every reader of a row asks the question of its row first, with
`opp_perchar` / `items_peritem` (they ask the walkthrough too), never the raw switch `PERCHAR_VALUE` / `ITEM_PERITEM_VALUE`:
the race (`opp_tempo`, `opp_smart`, `km_special`), `ch_custom`, `ch_opp_stock`, `tour_win` (steps 1 and 4), the lines, `erw_random`,
`erw_unsaved`, `erw_std` (it switches *Pro Fahrer* / *Pro Item* off first, then sets the rows that show).
The cell *Spezial* of an item with own variants does not count either (`items_custom`; its variants stand in for it).
Not hidden in this sense: the tuning class's rows in its second step belong to the chosen preset. Test: `hidden_rows.py`.

## Traps

- `Menu::SetPage` (0x413DE0) gets the page number in a variable, calls its three builders (0x41A5A0,
  0x41FFF0, 0x422420 = our `page_build`) and then reads the variable **again** (0x413E25). So a
  builder can write another page number there: `tour_build` shows page 2Dh in place of page 0.
- The game drops an empty line of a text, also one with a space. `<br><color 0 0 0 0>.</color><br>` keeps it
  (`orange()` in texts.py).
- "not equal" without a register: `test esp,esp` (`opp_perchar`, `items_peritem` while locked).
- *Pro Fahrer* opens with *Gleich schnell*, *Pro Item* with *Alle gleich* chosen (only when *Standard* was), because with
  *Standard* nothing would change. Both stay off until the player switches them on.
- The short tuning page: 250 cc (the default) becomes *300 cc* at the first visit. Values that none of
  the five presets has mean that the player knows the whole page (*Alles freigeschaltet*): it opens for good.

## Tests

- `ghosttest.restore()` writes the walkthrough as **complete** into the test save; without that every
  older test of *Gegner*, *Items* and the tuning page would find its rows hidden. `restore(tour=False)` is the
  fixture as it is (step 1: its mask has championships won).
- `tour_test.py <out dir> [steps] [later] [tuning] [race] [tips] [saves] [line] [old] [random] [middle] [variants]`: the way of a new player with pictures, the keys,
  what counts in a race, old saves, the save after a restart (`middle`: the second tuning step in a save; a save that gets own presets needs `OWN_MARK` and cleared slots). A win is made with `classtest.trophy_page`
  after `RT_TROPHY` is cleared. `menu_markers.py` has the pages, `menu_shots.py` walk and tunefirst the docs' pictures.
