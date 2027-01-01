[← Overview](../README.md) · [All documents](README.md)

# How it works

This page is for developers. Players find everything they need on the other pages.

The patch makes about 370 small patches in the original code. It adds about 247 000 bytes of new code
and data in a new section, `.mod200`.

## 200 cc, 250 cc and unlocking

- **Pull.** The game multiplies the engine's torque and the traction limit by a factor. Only its
  power-ups set this factor. The patch also multiplies both by the pull of the class.
- **Texts.** The class names are the texts 332 + class. The unlock messages are also numbered
  by class. Other original texts use some of the numbers that the new classes need: 336 (the
  hint in the class menu) and 584. So the patch moves the hint to 342. 250 cc and the tuning
  class get their own message numbers, 588 and 589.
- **Thrown power-ups** (1.13, [#42](https://github.com/Markimk13/mhk2-experiments/issues/42)).
  At each race start, the hook on `RwPhysics::Init` (0x409048) computes k = the top speed of
  the class / the top speed of 150 cc, from the patch's top speed model (`tune_top`, player 1's
  character), at most 2. Up to 150 cc and when k is not above 1, the hooks below change
  nothing. The rocket's speed (70 and, when it locks, 90 from `karts.txt`) is multiplied by k
  where its step uses it (0x457CF4). Its arm delay (2 s, 0x457982) is divided by k. The slime
  ball's world velocity (±80, 0x402476) is multiplied by k. The game starts a ball thrown forward 3
  units in front of the kart. For a kart above 200 %, `ball_ahead` (0x4023D4) adds 0.8 × (size − 2), so that the ball does not hit its own kart. The fake box and the X field do not
  move.
- **The black hole's throw** (1.14). The game throws it forward at (60, 10, 0) in the kart's
  frame and drops it behind at (0, -10, 0), whatever the kart's speed (fn 0x4022C0). The patch
  writes 19 into the forward throw (0x402975): twice the difference of 60 and the top speed of
  150 cc (50.5); the factor is `HOLE_FWD_K` in `consts/extras.py`. It adds
  the kart's world velocity (car+2B4h) to the rotated vector before the hole takes it
  (0x402996), unless the vector points down. So the forward throw flies at the kart's speed plus
  19 units/s, in every class, and the drop behind stays the game's. The up push (10) and the
  gravity keep the flight at about 0.57 s, so the hole lands about 12 units ahead of the kart
  (6 with 9.5).
- **Item boxes for the improved karts** (1.14). The item box's update (0x4586D0) puts each box of
  the race into a table once, with its place on the track: path progress and lateral from the
  track path's own functions (0x443D00, 0x4439E0), as the game computes them for a kart. For a
  kart that drives the learned way and holds no power-up, the planner's node loop (behind the
  learned line at 0x439596) collects the boxes that lie from 20 units behind to 25 units before
  a node and at most 0.4 road widths beside its line. The kart takes the one whose rank across
  the road is its kart number mod their count, or the nearest one still there if that box is
  taken, and the node goes onto that box's lateral. The speed stays as the table says. The game
  gives a box only within about 1 unit of its centre (0x45882A), so the line must stay on the
  box until the kart is through: with 3 units behind the box, 30 % of the passes took a box,
  with 20 units 49 % (25 % without aiming).
- **The timber frames of Bergwerk** (1.14). Two gates in the tunnel leave about 6 units between the posts, and other frames 9 to
  11 units. A kart of 400 % is 4.4 units wide, and the learned line or the dodging took it into the posts. `plan_room` (0x439665)
  changes the planner's nodes after the dodging, for every computer kart above 200 %. From 0.250 to 0.280 and from 0.828 to 0.862
  of the lap, the nodes lie on the middle of the frames. On the rest of the lap, they stay within the lateral 0.30 to 0.62.
- **Class menu.** The tuning row is a label with an empty text until the class is unlocked. So
  the rows keep their numbers.
- **Alles freigeschaltet** (1.10) is the marker `FREI` at `settings.dat` offset 0x2D98, behind
  `STDG`. Any other value means off. The progress stays where the original game keeps it: the
  highest unlocked class at 0xFD04, and one bit for each class for Meisterschaft 2 at 0xFD08.
  Only the places that read the progress check the switch:
  - the class menu: the 100 cc and 150 cc rows of the game, the 200 cc, 250 cc and Tuning rows
    of the patch,
  - the track lock, which also locks Meisterschaft 2,
  - the *Erweitert* button of the championship page.

  The code that records a won championship reads the real progress.

## Tuning class

- **Kart values.** The game applies a class at the end of loading a kart's values. Then it
  builds the kart's physics from them. The tuning class scales seven of these values at that
  point.
- **Gravity.** The game builds a new physics world at every race start with the gravity
  (0, −19.62, 0). In the tuning class, a hook right behind that scales it.
- **Pages.** The tuning pages are new menu pages with their own builder and input handling:
  1Dh (pick a preset), 1Fh (edit the values), 21h (*Gegner*) and 2Ch (the tab *Tuning* of *Erweitert*, 1.14). The game's own pages end at
  1Ch. Up to 1.12, 1Eh held the own presets and 20h the gravity.
- **Pick page** (1.13). Page 1Dh has one button per preset, in four columns, from a table
  behind the code. Hidden entries (empty own slots, *Geändert* while the values equal a preset)
  are empty labels. The arrow keys follow a table of four bytes per item (up, down, left, right)
  that the patcher builds; the code skips hidden entries. Moving the cursor only redraws the
  values line and the *Am Limit* line for that entry. Enter copies the preset.
- **Two columns** (1.12). On 1Fh and 21h, each row is an arrow item with the value only,
  centred 115 units right of the middle. The patch cuts the row text (*Haftung: 100 %*) behind
  its first ": ". Behind the explanation, one label per row holds the name with
  `<halign right>` at x −425 (text 699, or 700 in orange for the selected row). The labels
  follow the selection with the explanation.
- **Presets.** The presets are a table behind the patch's code. Their names are the texts 250
  to 265 and 766 to 769 in the [text files](#texts).
- **Highscore lists of the presets** (1.13, issue #7). The game finds a highscore list with
  `(class << 6) + track` at nine places (insert, "is it a highscore", the rows, best lap,
  character). The patch's thunk at each of them calls `hs_row`: in class 5 it compares the eight
  values with the presets *Rakete* to *Maximale Energie* and takes that preset's row from a table of
  first entries (`HS_BASES`, unused entries 16 to 31, 40 to 47 and 72 to 191 of the three rows); with any
  other values it keeps row 20h. The phantom headers use the same rows (see
  [Phantom karts](#phantom-karts)). The highscore browser shows the lists as classes 6 to 20 (preset =
  class − 1, names in texts 770 to 784) and the class's own list as class 21 (text 729): for
  class 5, `hs_row` takes the list of the current values, as in a race. Its class row steps through
  the table `hs_order` and leaves out the tuning class while it is locked (`unlock_level`).
- **Version in each highscore** (1.13). A new highscore keeps the patch version that set it,
  in bytes 1 to 3 of its character's dword (time trial entry +A0h, championship entry +78h;
  major, minor, pre): the game uses only byte 0, and the patch masks its four reads (0x41C99D,
  0x4209A5, 0x423D36, 0x420F4D). The insert's shift moves the whole dword, so the version stays
  with its time. The lists show it small in brackets after the name, only for the classes in
  `HSV_LISTS`: those whose values a later version changes. That list is empty, so no list shows
  it yet. A build with `--hs-version-all` shows it in every list (for tests).
- **Renaming.** Renaming a slot uses the game's name page. A hook in front of the input handler
  of the result pages takes *Weiter* and Esc while a slot is renamed. The game does the typing.
- **Downforce rules.** The force function computes the downforce as coefficient ×
  (velocity · forward axis)² along the chassis' up axis. A hook in front of it limits that
  speed to 120 × √(Gewicht / Anpressdruck). While none of the four wheels reported ground
  contact in this step, the limit is 75 × √(…). While the vertical part of the up axis is below
  0.5 (a tilt of 60°), the limit is zero. In every other class, the hook changes nothing.
- **Drive force and Haftung** (1.11, issue #25). The drive is a force along the forward axis
  at each driven wheel (0x43FB71, the call of AddForceAtPosition 0x4D6A00). Its point lies below
  the centre of mass, so the force also lifts the nose. The game cuts the force at the traction
  T, and *Haftung* h raises T. The hook replaces the call. In the tuning class with h above
  100 %, it moves the point up towards the centre of mass by 1 − r of its height, with
  r = min(1, T · 100 / (h · |force|)). So the force turns the kart like a force cut at the
  traction of 100 %. The push stays the same. In every other case, the hook makes the original
  call.
- **Drive force and Push.** The siren and the power can multiply the drive force by the vehicle's
  +268h: 5.0 for the power can, 17.0 with *Push* 400 %. In every class, above 5.0 the same hook
  takes r = 5.0 / +268h (with *Haftung*, the smaller r), so the force turns the kart at most like the
  game's power can. A *Formel 1* kart drives with its nose up, and at 17.0 the force turned it over
  within one frame. The push stays the same; up to the game's own factors nothing changes.

## Gegner: the computer karts

- **Throttle.** The throttle of each computer kart is the game's factor for the class × its
  rubber band × its random strength. 200 cc, 250 cc and Tuning use the values of 150 cc. A hook
  right behind that multiplication turns the throttle *t* into *t* + (1 − *t*) · *g*, with
  *g* = *Tempo* / 100. Below 0, it is *t* · (1 + *g*). At *Standard*, *g* is 0 up to 150 cc, 0.5
  in 200 cc, and 1 in 250 cc and the tuning class.
- **Pull above 100 %.** The pull hook (see *Pull* above) multiplies the pull by *Tempo* / 100
  for every vehicle that is not a human player's. The race object keeps the players' cars, and
  each car points to its vehicle.
- **Top speed above 100 %** (1.12). The force function divides the engine speed by the vehicle's
  top speed factor (vehicle + 26Ch, at 0x43F7A1; the power-ups set it to 1.1 and 1.15). The
  hook `speed_div` divides once more by 1 + 0.15 · (*Tempo* − 100) / 100 for the same vehicles.
- **Driver.** Steering, braking and the racing line are the game's own in every class. The
  exception is the karts that *Verbesserte Fahrer* switches to the learned driver.
- **Throttle sense** (1.13). The hook `ai_thr` replaces the steering's `fld [esp+20h]` and
  `fdiv [esi+0BCh]` at 0x43AB69, where the controller's throttle paths meet (the stock code
  gives full throttle below 10 units/s). It acts for every computer kart in every class (not
  while byte car + 308h, a human driver, is set). The pitch *p* is the y of the forward axis
  (frame + 14h) minus velocity y / speed with a wheel down; in the air it is the y alone. Below 3 units/s it is 0 with
  a front wheel down, so that a kart that stopped on a slope gets gas again. With
  the front wheels off (vehicle + 4Ch, + D0h) and *p* above 0.1, the throttle is 0. Else it is at
  most clamp((0.4 − *p*) / 0.2, 0, 1). A kart whose up axis y (frame + 24h) stays below 0 for
  1 second gets the game's reset to the road ([car + 5Ch] + 8 = 1, byte car + 24Ch = 1), as the
  watch does. The time is in controller + C8h, so the controller is 0CCh bytes (0x40976D). The
  values sit behind the data marker `THRO`, where test tools change them.
- **Championship page.** The game builds the championship page (0Ch) again in every frame. A
  hook behind its builder moves the championship row and the four track rows, and adds the
  button and its line of values. A hook in the menu's drawing moves the picture. The game steps
  through the items of a page by their number. So a hook in front of the page's input handler
  puts the button, the tenth item, between the tracks and *Starte Meisterschaft* for ↑ and ↓.
- **The look of the tabs** (1.14, `payload/tab_look.py`). The table `TAB_LOOK` has one row for each page with tabs: *Rennmodus*, the four pages of
  *Erweitert* and the three of the challenges. The open tab has the game's font `30px_redoutline`, the others are grey (`TAB_ON`, `TAB_OFF` in `texts.py`).
  `tab_place` runs when a page is built. It measures the texts with the game's text renderer (`0x4908F0`) and
  puts the tabs side by side around the middle, with the gap `TAB_GAP` between any two. So the gaps are the same in every language. It also adds *Q / E*.
  `tab_lines` runs in each frame behind the items. It draws the game's `line.png` (menu +ECh), turned by a quarter, in the middle of
  each gap. On *Rennmodus* it also draws the two long lines.
- **Erweitert** (1.14, `payload/tabs.py`). The four tabs are four menu pages: 2Ch *Tuning*, 21h *Gegner*,
  28h *Items* and 2Fh *Strecke*. `sub_build` builds each one, and `tabs_build` adds the same seven items behind
  the page's own: the four tabs, *Zufall*, *Standardwerte* (`TAB_ITEM0`) and the labels *Q / E* and the hint of *R* and *Entf*. A tab that is not open is
  an empty label, which the keys skip. `tab_nav` takes the place of the game's `Menu::Navigate` on these
  pages. It finds the next item from the places of the items, like in the tables. `rep_update` reads Q and E and notes a new press in `km_tabkey` (`TAB_KEYS`).
  `tab_nav` and, for the challenges, `tab_side` go to the next tab then. `tab_nav` keeps the selection on *Zufall*,
  *Standardwerte* or *Weiter* (`TAB_NEXT`), and takes *Weiter* when the new tab does not have the button. `tab_step` changes the
  preset of a row, in the order of the list's columns (`step_order_*`). One step goes round at the ends, for *Pro Fahrer* and *Pro Item* through *Aus*; *Bild auf / ab*, *Pos1* and *Ende* (`km_steps`) stop there. When it leaves changed values, it keeps them in `km_keep_*`, behind the preset they came
  from (`model.preset_steps`). `tab_enter` opens its table. `km_tabedit` notes that a tab opened the table, so
  Esc leads back to the row and not to the list. `km_erw` does the same for the tuning page. A preset's name
  wider than `NAME_WIDE` is drawn smaller. The tag `<valign center>` and a space of the normal size put it in the middle of
  its row.
- **The keys R and Entf** (1.14, `payload/hotkeys.py`). `rep_update` reads them like Q and E and notes a new press in
  `km_hotkey` (`HOT_KEYS`). Each page asks for it in its own input code: the tabs and tables in `hot_go`, the lists in
  `hot_list`, the variants in `vars_hot`. A page that does not ask ignores the keys, such as the name page. `hot_draw` takes a
  value of the row's list in `hot_values`, never the current one. The lists come from the draws of *Zufall*
  (`ERW_DRAWS`) or from the range of the built-in presets. `hot_default` reads the preset that the values came from. The
  new value then goes through the same steps as after ← and →. On a tab or a button, the keys jump to the code of the
  buttons. `km_hotsel` keeps the selected item for the way back from the question. `hot_show` writes the hint under the
  title when the selection moves. `hot_what` finds out which keys do something on the item and what *Entf* brings back: the
  game's value, that of a built-in preset or that of an own one (`HOT_BACK`, `hot_from`). For the variants, `vars_what` does it.
- ***Zufall* and *Standardwerte* of a tab** (1.14, `payload/advanced.py`). They change the tab in `km_tab`, the open one.
  *Zufall* leaves the switches *Pro Fahrer* and *Pro Item* and every hidden row alone (`opp_hidden`). *Zufall* uses the draws of the three lists' own *Zufall*. The
  other rows of *Gegner*, *Items* and *Strecke* each take a value of a table (`ERW_DRAWS`, the game's `rand() % n`).
- **More karts** (1.14). The race setup (fn 0x408540) makes 7 cars when a race has computer
  karts (`mov esi, 7` at 0x409443). The hook `kart_count` takes the value of *Computer-Karts*
  plus 1 instead, clamped to 2..50 (3..50 with two players). The car list and the ranking of the race object are already
  vectors. A kart number k ≥ 7 drives as slot h + (k − h) mod (7 − h), with h human players: it
  takes that slot's character (0x409833), strength (0x43A488, 0x43A5A6) and kart sheet
  (0x42FF65). The car keeps its own kart number at car + 304h.
- **Arrays of 7.** The game parameters keep 7 slots per field, and the highscore tables follow
  right behind them. So the patch moves what must grow into a new writable section, `.mod200d`
  (16 KB): the race state's planners (11 sites, from +E8h), and the points, total times, standings
  and race ranks of every kart. Slots 0..6 go back into the game parameters after each race, so
  the game's own code and save stay as they are.
- **Championship.** `kart_grid` (fn 0x4061E0) puts the kart of the standings' place p on grid
  place p. Race 1 starts kart N − 1 − p there, so player 1 starts last. With *Startplatz* at
  *ganz hinten*, the human players take the last places in the order of their standings. Points
  come from four tables (up to 11, 23, 49 and 50 karts). The result pages (10h, 11h, 12h) show
  every human and the next 7 − h computer karts per page. `kres_build` (in place of the builder 0x413E20) adds the page number between two
  orange arrows, an arrow item for the mouse only. `kres_update` turns the pages with *left* and *right* or a click on an arrow, and gives
  the selection back to the button that had it (`km_resbtn`) after each frame's input. The mouse on the number is noted in `km_reshover`.
- **Shortcuts** (1.14). `sandbox/tools/geo_driver.asm`, "Routes", holds the code and the format. The
  ways are a table in the code section (`geo_routes.inc`, about 5 KB): points every 5 units with an
  absolute place and a speed. Path progress and lateral are of no use beside the road.
  - The table also holds one piece of the learned way: the cave entry of Ägypten, 15 to 23 % of the
    lap. Its byte `RH_WHO` is 1: improved karts take it in every race, also with *Nur Du*. In the
    tuning class, *Haftung* · *Schwerkraft* must be at least 75 %. Its speeds go with the fourth
    root of the gearing. The shortcut at the same place has 2 there: it is for the other karts only.
    Below 155 % gearing, the speeds on every route are those of 155 %: a short gearing holds the bends as well.
  - Both drivers, the game's and the learned one, steer along the planner's ten nodes. The hook at
    0x439F08 puts the nodes of a kart on a shortcut onto the points of the table. The speed limit
    of the kart (car+33Ch) becomes the speed of the table.
  - A kart decides once for each pass, when its progress crosses the entry. It must be within 14
    units of the first point and between the least and the highest entry speed. The chance is
    c · (1 − w · v · P / P1), with the chance c and the caution v of the shortcut (`route_chance` in
    `model.py`). P are the championship points of the kart's place in a race of that many karts, P1 those of the
    first place. The weight w is 1 in the kart's last lap, 0.5 in the lap before it and 0 earlier. So a race of one
    lap has the full weight. The one in *Fabrik* has a second pair of values for a free way: at most two movable
    things within 1.5 units of the line.
    The least entry speed in *Fabrik* holds only while things stand in the way, because a slow kart cannot push
    the barrels away.
  - Each shortcut has the smallest and the largest kart size that take it (`route_fits`).
  - A point can hold a check: the kart must have at least, or at most, a certain speed there. If
    not, it goes on along the road. The checks stand 5 to 15 units after the entry, where the way still runs on
    the road. At the big jump in *Bergwerk*, the way starts 25 units earlier, on the road, so that the karts are
    already on the line at the check. The road has a hairpin there, and a later kart cannot brake in time. A kart that loses its speed in a crowd after the check can still fall.
  - Before the three jumps (two in *Bergwerk*, one in *Sumpf*), the check is a computed flight (`rt_fly`, mirror:
    `route_jump` in `model.py`). It uses the kart's present speed, its mass, its downforce and the gravity. In
    the air, these give a constant acceleration, so the flight is a parabola. The kart must be high enough at the
    landing edge and down again at the end of the landing area. Another number is the speed at which the kart
    lifts off on the bumps before the edge. The table `geo_jumps.inc` holds only the shape of each jump, so one
    row fits all classes and tuning values.
  - A kart gives up when it falls, is set back, is more than 14 units beside the way or does not get
    on for 5 seconds. A slow kart has all the time it needs. Then it takes no shortcut for a tenth of a lap. A kart that stands uses the game's own reset.
  - With *Auch Gegner*, the rule of 5 seconds without progress holds in every class.
  - The state is 20 bytes behind the controller of the kart. The game creates controllers at two
    places, at the start (0x40976D) and for a human kart at the finish (0x406CD7). Both now ask for 0E0h bytes.
- **Times of the karts still on the road** (1.14). When the last human kart is through, the race
  update calls fn 0x437920 (at 0x406E7D). For each missing lap, the game writes the mean of the
  kart's finished laps, or 90 s without one, and then adds up to 1 s until the kart is behind the
  one in front. The distance left did not count, so karts 1.6 laps back got 0.06 s. `finish_times`
  takes its place: T is the time of the kart that has just come in, N the laps of the race, D the laps a kart has
  driven (its progress car+220h against the one of that kart). Its time is T + (N − D) × T / D,
  with D at least 1 in the pace. Finished laps keep their times. Before that, it
  sets the karts to "done" and calls the sort of the places (fn 0x438090), which fixes the final
  order. The game did that one frame later, so two karts side by side could change places after
  the estimate. It also sets the lap counter of each kart to 3. The karts drive on, and the game
  would write the real time over the estimate when one crosses the line. A kart never gets a time before the one in front of it.
  The karts that are through keep the order in which they crossed the line, but the game cuts
  each lap to hundredths, so a kart over the line in the same frame or the next could show a
  total 0.01 s below the one in front. Before the estimate, a computer kart that is 0.005 s or more
  below the kart in front gets the difference and 0.001 s on its last lap; a human kart keeps its
  time and moves up past every kart with a longer one. The points use the places,
  the total times of a championship these times.
- **Limits of the game for 50 karts.** The physics world's table of active objects holds
  RwPhysics::Init's vehicle count (push 32h at 0x468EA0). It also holds the moving props, so the
  patch raises it to 100. Each sound sample gets 49 DirectSound duplicates instead of 6
  (0x4864B8), so the engines do not take the voices from each other. Item boxes (0x437C61) see
  the place scaled to 0..6. The game's physics pool of 50 vehicles sets the limit.
- **Loading** (1.14). The archive reader (fn 0x450470) called fseek before every read, which
  empties the C runtime's buffer. `kart_seek` skips the fseek while the stream's position,
  `_ptr` and `_cnt` are those of the last read (`kart_fread`). A race with 50 karts loads in 1.5 s
  instead of 24 s.
- **Pro Fahrer** (1.14, issue #41). The row's value is 0 *Aus* or 1 *An*. With *An*,
  `opp_perchar` makes the race read the rows of *Fahrer*: *Tempo* and *Verbessert* per character
  instead of the two rows of *Gegner*. The button *Alle Vorlagen* opens a list (menu page 0x20,
  `figl_build` / `figl_update`) of 15 built-in presets and eight own slots, built like the tuning
  page. Its *Bearbeiten* opens the page with the values. The race reads only the rows.
- **Größe of Gegner** (1.14, issue #41). One size for every kart, the players' too, while *Pro Fahrer* is off. `size_all`
  returns its code. It returns 100 while *Pro Fahrer* is on, while the walkthrough has the row closed (it opens with
  *Pro Fahrer*), without the marker `SIZA` and for a value out of range. `kart_size_on`, `kart_size_pick`, `ch_custom`,
  `opp_changed` and `erw_opp` ask it. The strength follows the size. The Python mirror is `model.size_all`.
- **Own slots of the lists** (1.14, issue #43). The lists of *Fahrer* and *Items* work alike
  (`payload/list_slots.py`, emitted once per list with the prefix `figl_` or `itml_`). Entry 0 is
  *Geändert*, 1.. the built-in presets, 0x20 to 0x27 the own slots, so a later preset moves no slot.
  `_choose` copies an entry's values (29 of *Fahrer*, 37 of *Items*) into the rows and notes it as the
  one copied last. After each step `lists_changed` looks up which entry the rows equal now: the one
  copied last, then the built-in ones, then the slots, else 0. The edit pages, the question page and
  the name page of the tuning class serve all three lists: `OWN_LIST` (0 tuning, 1 *Fahrer*, 2
  *Items*) picks the routines (`lst_tab`). The Python mirrors are `model.list_match`, `list_base` and
  `list_migrate`.
- **Wide names.** `name_wide` adds up the widths of a name's characters (`name_widths`). Above 178 the
  lists, the rows of the tabs and the titles of the edit pages take a text with a smaller scale.
- **Zufall** (1.14, issue #43). The tuning page and the lists of *Fahrer* and *Items* have a button
  *Zufall* at the left end of the button row. Enter on it calls `random_preset`: rand(n − 1) over the n built-in presets,
  stepping over the one chosen now (rand(n) when an own slot or nothing is chosen;
  `rand` is the game's 0x4922D0). The preset drawn goes through the same code as Enter on it
  (`preset_load` with `TUNE_LAST`, `figl_choose`, `itml_choose`), and the page is built anew with
  the cursor on it. Nothing is drawn at the race start.
- **Characters per kart.** At the race start, `kart_char` (0x409833, before the Car load at
  0x409847) gives each kart number its character: humans and *Pro Fahrer* off take their slot's
  character, computer karts take the characters that are on (*An*) in turn. The result is the
  byte `km_char[k]` in `.mod200d`. *Tempo*, *Verbessert* and the result pages' names read it.
- **Kart size** (1.14, issues #41 and #19). At the race start `kart_size_pick` writes each kart's
  size as a code into the byte `km_size[k]` (up to 200 the percent, 201..208 for 225..400 %, `size_pct`): 100 unless the race has computer karts, *Pro Fahrer*
  is on and the save has the sizes, or *Pro Fahrer* is off and `size_all` gives another size (`km_szon`). With *Pro Fahrer*
  off every kart gets that one. Else humans get the row *Du*, computer karts the
  *Größe* of their character. *Stärke* goes into `km_str[k]`, the kart's mass, as the same code: the size
  when *Stärke* says *wie Größe*.
  - Look: the car update places the models' root frames (the copy of the car's frame at
    0x432840, the turns by −90° at 0x432874 and 0x432C13). Behind each of these calls,
    RwFrameScale (0x53B6C0, preconcat) scales the frame. The model's origin is on the ground
    under the kart, 0.28 under the body (the display offset, inside the scaled frame), so it
    scales with the kart and the wheels stay on the road of the scaled physics.
  - Physics: `tune_apply` (in place of the call 0x42BFF0 at 0x437772, right before the Car load
    builds the physics objects from the kart's values) calls `kart_scale`. For a size or
    a *Stärke* other than 100 % it multiplies these Car values by s = size / 100 and m = *Stärke* / 100
    (m = s with *wie Größe*). By s: chassis size (+64h),
    centre of mass (+70h), chassis coll offset (+84h), wheel radius (+90h), the four wheel
    offsets (+E0h) and diff ratio (+13Ch). By m: mass (+60h) and downforce (+180h). The extra steering torque, its impulse and the upright torque factor (+1A8h, +1ACh,
    +1B0h: torques the force function puts on the body as they are) by m × s. Below 50 %, `upright_roll`
    (0x43F945) makes the upright torque around the kart's long axis (50 / size)³ times as strong, because every bump of
    the road is large for such a kart. The part around the other axis stays: it would hold the nose down and make the start faster. `kart_scale` divides the wheel
    stiffness and damping (+A8h..+B4h, per mass) by s. So the kart stands on wheels of its size
    and its springs sag s times as far. The engine speed goes with speed × diff ratio / radius
    and the drive force with mass × torque × diff ratio, so the engine turns as fast at a speed as at
    100 % and the drive grows with the mass. One length does not grow with the kart: the physics
    engine takes two bodies as touching from 0.01 apart (its contact margin, world +C014h). Under
    downforce the springs give way until the chassis drags on the road, and with the same margin a
    small kart dragged sooner and a big one later. So `kart_scale` takes 0.01 × (1 − s) off the
    chassis' half height (+68h). Then the Car load computes mass and inertia from the
    scaled geometry (0x4D5A40 at 0x436D94, inertia × m × s²); `kart_box` divides the inertia (body
    +14h..+1Ch) by s, so it is the stock one × m × s. The tyres' forces (× m, at distances × s)
    then turn every kart as fast as at 100 %. The steering: at the same wheel angle a
    kart s times as long drives a path 1/s as curved. The vehicle's steering function (0x43EE70,
    for the player and the computer karts) makes the angle smaller at speed and builds both front
    wheels from its tangent. At 0x43EEBE `kart_steer` takes that tangent × s, so every size drives
    the same path at every angle and speed. The wheel angle in the car (+1E4h), the full lock
    (+18Ch) and the steering speeds stay as they are at 100 %. The track's surface drag (*material resistance* ×
    |v|², 0x43FD4E) is a force that does not grow with the mass: `kart_drag` takes it × m, for
    the car whose vehicle (car+44h) the force function has.
  - The water of *Sumpf*: two invisible meshes put a kart back on the road. The water
    (`collision_drop.dff`) lies only 0.1 under the deck of the low bridge, 0.1 under the road in
    the shortcut and 0.2 near the start. A flat plane (part of `collision_border.dff`, height
    0.8) lies under the whole track, 0.18 under the deck of that bridge. When the springs give way,
    the kart's chassis rests on the road and its wheels reach 0.1 × the size below it, more on a
    landing. So a 200 % kart touched both, and at 100 % a kart with a lot of downforce, weight,
    gravity or speed did. The track's load (fn 0x4428E0) calls 0x469FA0 for each part of the two
    meshes (0x442D45 and 0x442B65), before the collision object is built. There `water_low` moves
    the water 0.25 down, and `plane_low` the plane's six corners round the bridge, in memory only.
    This happens in every mode and class, so a kart of normal size has the same track in a
    championship and in a time trial. The game reads the meshes from its archive for every race, so
    nothing adds up. Less than 1 % of the water, at
    its banks, is shallower than 0.25, so a kart of 50 % is still put back. The plane stays where
    it is elsewhere, because ground beside the road lies just under it. The wheels of a kart above 200 % still reach
    both. So `contact_deep` (0x43F351, 0x43F50F) drops a contact of such a kart with one of these meshes when the contact
    lies more than 0.29 × the size below the middle of the kart. On *Ägypten* (level 4),
    the water over the pits lies 0.27 under one piece of road, and `water_low` lowers it as well. So it does on
    *Bergwerk* (level 6), where the water lies 0.19 under the foot of the wooden ramp, and on *Winter* (level 2), where
    the pond lies 0 to 0.4 under the road round it.
  - Camera: the driver cameras (class `DriverCameraControl`, update 0x42A450, `[camera+A4h]` = the
    car) take their focus point (0x42A478), their offset behind the kart (0x42A4FA) and its
    length, the longest distance before a wall pulls the camera in (0x42A810), × the size of the
    car they follow (`cam_size`, `cam_focus`, `cam_offset`, `cam_length`), and for a kart smaller
    than 100 % × the root of its size (0.71 at 50 %): × s put the camera so low that a rise of
    the road hid the track ahead. Both players' cameras follow their own car.
  - Camera after a wall or a crash: fn 0x42A830 brings the camera to 0.5 from the focus point or
    nearer. It goes back at 4 units/s (0x42A4CD), but only 0.2 s after a ball of radius 0.6 at its
    place last touched the track (0x42A86D, fn 0x42A330). Near the driver, the camera of a 50 %
    kart is only 0.57 to 0.64 above the road. The ball touched the road, and the camera stayed in
    the driver's head. `cam_ball` takes the radius × the camera's size below 100 %. `cam_grow`
    takes the speed × the size above 100 %, because the way is longer. The 0.5 lie inside a big kart, so `cam_near` (0x42A94A) takes
    0.5 × the size there. Above 200 % it keeps the distance that the wall allows, because in a tunnel each touch
    put the camera into the driver's back. At 100 % all three are the game's.
  - The start grid: fn 0x4061E0 puts place p 3 × p units behind the first place. `kart_grid_len` (0x4065B9) puts two
    neighbours 2.2 × their mean size apart when that is more. A grid of karts up to 136 % is the game's.
  - A fall without end: a small kart can slip through the road or the water, which have no thickness. `fall_tick` sets a kart
    back that falls faster than 90 units/s. It ends an X-Feld's brake, so the game posts "reset car" itself.
  - Items and item boxes: every test of an item against a kart is the length of the vector
    between them (0x50A660), compared with a fixed reach: item box 1 (0x458825), Glibberkugel 1.3
    (0x457466, height × 0.25), Fakebox 1 (0x456357), X-Feld 2 (0x45C409), Wurfloch 1.6
    (0x455946), Lenkrakete 2 to its target (0x457F43, height × 0.25). The reach is the item's
    part plus the kart's part, and the kart's centre sits 0.285 × s above the road. So
    `item_len_*` takes the length to the centre at the height of a kart of normal size (the
    vector's height − 0.285 (s − 1), × 0.25 where the game weights it), minus 0.6 (s − 1): the
    reach + 0.6 (s − 1), about the half length of the chassis box. A first version took the
    whole reach × s: a kart at 50 % could not reach most boxes and items floating above its
    centre, and one at 200 % was hit by the Fakebox and X-Feld it dropped itself, which the game
    puts 2 and 3 units behind the kart.
  - Shield and siren light: each car has its own copy of `Sheild3.dff` (car+310h) and
    `FlashingLight.dff` (car+314h). The car update places them at the car plus a rotated offset
    (0x4336B2, 0x4338B7) and writes the shield's scale every frame (0x43370F); `kart_add` and
    `kart_copy` take the offset and the scale × s, `kart_light` the light's scale once at the
    Car load (0x436D1A).
  - Shadow: the car update gives the projected shadow (car+1DCh) the bounding sphere of the
    model; its centre goes through the scaled frame, but its radius, which sets the area the
    shadow covers, did not, so the shadow of a big kart was cut off. `kart_shadow` (0x433A35)
    takes the radius × s.
  - Computer karts: the planner (fn 0x439740) puts a box 3 units long and 0.3 road widths wide
    round every other kart and steers round it; `kart_obst` (0x439962) makes it s times as long
    and wide for a kart of size s, round the same middle.
  - Not scaled: the lock-on distance of the Lenkrakete (20 units ahead on the path, an aiming
    range), the place and lap counting (progress along the track), the stuck and reset checks
    (distance moved per second), sparks and dust (they come from the wheels, which already sit
    at the kart's size).
- **The number of laps** (1.14: *Runden*, `payload/laps.py`). The game counts the laps of a kart at car+264h and compares them
  with 3 in many places: the end of the race, the lap timer, the HUD, the sort of the places. The patch does not change these
  tests. In a race of N laps, every counter starts at 3 − N instead (`km_lap0`, written by `lap_prog` until the start), so
  the race still ends at 3. `laps_on` sets it at the race start, in modes 1 and 3 only.
  - *Lap times*: the car has three slots at +258h, and the game writes a lap to slot *counter*. With four or five laps, the counter
    starts below 0, and the slot would be the best lap or the lap timer. The hook `lap_store` (0x430702) adds these laps to the
    first slot. The three slots always add up to the race time. `km_lapx` keeps each of these laps for the human players.
  - *Display*: the HUD subtracts `km_lap0` and takes the text with the correct total. `laps_lines` writes the result page.
  - *Achievements*: a win counts with any number of laps. *Aufholjagd* needs `km_lap0` below 2, so at least two laps.
    *Erzfeind* and *Geschenkesammler* need all 3 − `km_lap0` laps of the race. *Erzfeind* also needs `km_lap0` at 0 or below, so at least three laps.
- **Gravity of a championship** (1.14: *Schwerkraft* of the tab *Strecke*). `world_gravity` runs right after the game makes the
  physics world at a race start. In modes 1 and 3 it takes the value of the tab (`track_grav`), in every class. With *Standard*, and in all
  other modes, it takes *Schwerkraft* of the tuning class, which is also where a challenge puts its own value.
- **The waits before a reset** (1.14: *Wasser / Abgrund*, *Streckenrand*, *Reset-Taste*). At the race start,
  `items_on` writes them into `km_reset`, three floats in seconds. They count in modes 1 and 3 only. In time
  trials and challenges they stay below 0, 0 and 0: the game's times.
  - *Water / abyss*: when a kart falls into water or off the track, the game starts the fall animation 15
    (0x431B97) and sets the kart back when it ends. The patch sets the kart's hit time so that the animation
    ends after the wait: it runs faster, or the kart waits at its end. A wait also ends the brake of an X-field
    that the kart fell with, because the game sets the kart back when that brake's time is up. The plane under the
    whole of Sumpf does not end a longer fall early (0x431B43). With a hit before or during the fall, the later
    end counts (see **Hit and fall** in [Items](#items)).
  - *Track border*: a contact with a surface of kind 4 sends "reset car" at once. With a wait, `border_drop`
    makes it kind 3, the surface of a fall, and `fall_t` takes the border's wait.
  - *Reset key*: 0x43B007 reads the key and sends "respawn car". With a wait, `key_reset` starts the drop itself
    (`key_fall`: the animation, the sound, `fall_t`). It does nothing in the animations 10, 11, 15, 20 and 24. A key
    that is still held after its drop does not start the next one: `km_key` keeps the race time at which it was last read.
- **Highscore lists of own settings** (1.14, issue #41). `ch_custom` decides from the live
  settings whether a championship is custom: karts other than 7, with *Pro Fahrer* off a *Tempo* other than
  *Standard* or a *Größe* other than 100 %, and with *Pro Fahrer* on a character's *Tempo* other than *Standard*, a character off or a size
  other than 100 or a *Stärke* other than *wie Größe*. The tab *Strecke* counts too (`reset_custom`: laps, gravity and waits), and so do
  the [Items](#items). A custom championship adds 2 to its championship index before the game folds
  it into the class's block, so it uses free entries of the championship tables. The highscore
  browser shows these lists as classes 22 to 27.
- **Hidden rows have no effect** (1.14, issue #41). `opp_hidden` says which rows a tab hides: *Tempo*, *Verbesserte
  Gegner* and *Größe* while *Pro Fahrer* is on, *Spezial-Items*, *Größe*, *Treffer*
  and *Dauer* while *Pro Item* is on, and what the walkthrough has not opened. Each
  reader of a row asks the same questions first (`opp_perchar`, `items_peritem`, `vars_on`, `tour_open`): the race, `ch_custom`,
  `ch_opp_stock`, `tour_win` and the lines. The cell *Spezial* of an item with own variants does not count either
  (`items_custom`). `erw_std` and `erw_random` leave the hidden rows alone. The values stay in the save.
- **The class line of the result pages** (1.14). The championship result pages 10h, 11h and 12h
  show text 393 with the class's name (332 + class), formatted by STR_FORMAT at 0x4240D7 and
  0x4248B8 and placed by AddLabel(text, x, y) 0x413B10 at x 580 / 620, y 180. `res_class` builds
  the name instead: in the tuning class *Tuning: <preset>* (the preset the values equal, as the
  tuning page's *Vorlage* row, or *<base> (geändert)*: `tune_row_name`), with own settings (`ch_custom`) *, eigene Einstellungen*,
  in the tuning class as a second line. The text starts with `<halign right>` and the label's x is
  678 − 800, so it ends at the line under it. With two lines, `res_class_label` (at the two
  AddLabel calls) puts the label 22 units higher, so the second line stays in the row of the
  track's name. Texts 876 to 879.

## Items

The page *Items* (1.14, issue #43) is menu page 28h, the list of presets 29h, the grid 2Ah and
the strengths of one item 2Bh, the variants of one item 2Eh. The grid shows the cells of *Anteil* and,
until the variants are open, *Spezial* (rows 46..61), and a button per item; the strengths page shows the item's cells in up to seven slots (rows
103..109, mapped through `itemx_tab` by the chosen item, a dword at 0x8850C0). Its row *Alle
Items* (rows 83..89) has no cell of its own: it shows the items' common value or *verschieden*,
and a step writes every cell of the column. The page's
values are in `settings.dat` (see [Save file](#save-file)). `items_on` (at the race start, from
`kart_char`) reads them only in championships (GameParameters +1Ch 1 or 3) and writes this
race's values into the patch's memory (`km_*` in `.mod200d`). Elsewhere every value is the game's.

- **Box respawn.** The item box's update stores GameSettings +24h (3.0 s, `karts.txt`
  [PowerUpInfo]) as its timer when a kart takes it (0x45889D). `box_respawn` stores the race's
  time there instead.
- **The draw and special items.** The draw's store of the item into car+270h (0x437CDA, race
  message handler fn 0x437BE0) calls `item_got`. With *Pro Item* and a share sum above 0, it draws
  rand(sum) over the eight shares instead of the game's draw by place. Then rand(sum) over
  the shares of the item's variants picks one (all shares 0: *Normal*), a byte per kart (`km_spec`; 0 *Normal*). ActivatePowerUp
  (0x42D320) moves the byte to the item in use (`km_spact`), and to `km_vact` per kart and item, because
  a siren still runs while the kart uses the next item.
- **Variants** (`payload/variants.py`, `payload/variants_page.py`). At the race start, `vars_race`
  expands the variants of all items into `km_var`. The built-in presets with variants have them in a table of
  the payload (`item_preset_vars`), in the same form as an own preset in `settings.dat`. An item that the player did not change has two,
  derived from its cells: *Normal*, and *Spezial* with *Größe*, *Dauer* and the *Reichweite* of the
  Lenkrakete × 3. With *Pro Item* off, *Spezial* has the percentage of *Spezial-Items*, and the cells are the game's, times the
  rows of the next point. `items_fx` then
  computes every strength for each variant: a copy of [PowerUpInfo] per variant (`km_gsv`) and one float
  per variant and item (`km_hit`, `km_hitadd`, `km_lenx`, `km_look`, `km_throw`, `km_life`). The hit
  messages first call `hit_var`, which writes down the variant for the kart that is hit (`km_hitv`).
  `model.py` has the same rules: `var_load`, `var_save`, `var_draw`, `var_pct`, `var_share_step`, `var_add` and
  `var_delete`.
- **Größe, Treffer and Dauer of Items** (1.14, issue #43). One strength in % for every item that has the column, while *Pro
  Item* is off. `items_all` returns it. It returns 100 while *Pro Item* is on, while the walkthrough has the rows closed (they
  open with *Bearbeiten*), without the marker `ITMC` and for a value out of range. `var_load` multiplies the cells with it when
  `items_on` found a championship (`km_varstd` 2), before *Spezial* takes its × 3. `ch_custom` and `erw_items` ask it too. The
  Python mirror is `model.items_all`.
- **How many times** (*Anzahl*). `item_got` puts the uses behind the first one into `km_more`, a byte per kart. The game takes the
  item after its use (0x433129), and `item_gone` leaves it while `km_more` has uses left. `item_act` counts down and sets bit 7: one of
  several uses is done. `fire_key` (in place of the read of the key, 0x433113) needs the key up once between two uses of one item.
  A computer kart uses the first one by the game's chance and the next ones at `km_next`, 2 s to 4 s later (`ai_item_chance`). `hud_num`
  draws the number at the lower right corner of the icon (0x41907E).
- **Names of the variants** (`emit_vnames`, `emit_vars_rename`). `vname_text` gives a row its own name. Without one, the
  first row is *Normal*, one with the large gold icon *Spezial*, another *Variante N*. The line of the grid (`itemd_line`) takes
  the name of the first variant from there too (`vname_text_item`). A name wider than `VARS_NAME_WIDE` is drawn smaller. `vars_rename` opens the
  game's name page (13h) with `OWN_FLAG` = 3. `vname_update` handles its input, and `name_char` takes no ninth
  character. The names follow the values: `vars_choose`, `vars_store`, `vars_clear` and `vars_equal` do the same
  with them as with the blocks. So a preset with another name counts as *Geändert*. It does not count as own
  settings in the highscore lists.
- **Pictures on a menu page** (`payload/pics.py`). `pic_tex` gives the raster of a texture file. It looks for the
  file's name in the texture manager's list (0x4082B0, +18h) and calls the game's loader (0x480AA0) only when
  it is not there. `menu_pics` takes the place of the call that draws the menu's items (0x41553F). After the items, it lets the
  page draw its pictures with `pic_draw`: raster, rectangle in units of 800 x 600, part of the texture, color, alpha.
  The game drops all textures on the change between the menu and a race. A page asks for them each time it is built.
  `vars_pics` draws the icon of each variant with the numbers of `glow_icon`. `ch_pics` draws the track and the driver of
  a challenge ([Challenges](#challenges)).
- **Elements.** The allocators of the five thrown or placed items allocate 12 bytes more. At the
  old size: the number of its variant, the car that fired it, and its
  birth time (the race clock, CarManager +20h). `pu_create` (the five create calls in fn
  0x4022C0) writes them. The hit reach (`item_len_*`), the GameSettings reads of the items
  (the variant's copy of [PowerUpInfo]) and the model's scale (+2Ch, once) read the variant.
- **The slime ball's height.** Its body is a sphere of radius 0.5, and its model is drawn around the
  body's centre, so a larger model sank into the road. `ball_y` (0x4573A4, where the update copies the
  centre into the model) lifts the model by (scale − 1) × 0.5. The hit stays at the body's centre.
  Below 100 % the body shrinks instead: `ball_y` sets the sphere's radius to 0.5 × the scale, so a kart
  reaches the small ball's hit before its body meets the sphere. Before, a 25 % ball (reach 0.92) was
  pushed ahead from 1.14 away. At 0 % the ball gets the age of a ball that is going, and the game
  removes it on its next update.
- **The reach of a large item.** The game's reach is a fixed distance from the middle of the kart to the middle
  of the item: 1.0 for the Fakebox, 2.0 for the X-Feld, 1.3 for the Glibberkugel. Part of it is the item's drawn
  half (0.35, 1.38 and 0.51), the rest is about half a kart. Only the drawn half grows with *Größe* and
  (`km_lenx`). Until 1.14-pre108 the whole reach grew, and a special Fakebox with
  *Größe* 400 %, drawn 4.2 units to each side, hit from 12 units away. At 0 %, the item never hits.
- **The touch.** The Fakebox is a cube that turns and the X-Feld a square, so a corner reaches 1.41 times as
  far as a side. `cube_len` turns the vector between kart and item into the item's axes (its rotation is at +1Ch)
  and takes the distance to the square. The kart is hit within 0.8 × its size of it: its front is 0.64 ahead of
  its middle, its corner 0.85. The game's own reach stays for an item of the game's size and a kart of 100 %.
  Before, a 50 % kart drove up to 2.3 units into a special Fakebox with *Größe* 400 %, and up to 11 units over a corner
  of such an X-Feld. The Glibberkugel is round and keeps its distance.
- **Strengths.** `items_fx` writes every value of [PowerUpInfo] from the game's value and the
  factor of its cell, at the race start and again at the end of the game's read of `karts.txt`
  (0x417BE0), which a race runs after `items_on`.
- **The homing missile's speed.** The cell of *Tempo* scales GameSettings +28h (70 units/s) and +3Ch (90, with a
  target) in each variant's copy. `item_arm` divides the time until it looks for a target (+2Ch, 2 s) by the same
  factor (its real speed / 70), so it flies as far as in the game before. `rocket_owner` keeps the game's time for the kart that
  fired it. Otherwise a fast missile of the kart in first place came back after 0.2 s.
  The missile ends within 1 unit of its point beside the target, and at 1200 % it flies up to 22 units per frame.
  So `rocket_step` (the update, 0x457B30) splits the frame into steps of at most 1.5 units, or 0.75 for a small missile.
  A missile of the game's speed and size takes the game's one step.
- **The homing missile is never slower than the karts.** When a missile starts, `rocket_floor` raises its speed
  (+78h) to the top speed of the fastest kart, if it is lower. `tune_top_v` computes that speed from the class, the
  driver and, for a computer kart, its *Tempo* above 100 %. The speed of the thrower at the throw is a second
  minimum. `rocket_lock` keeps the speed when the missile finds its target. The time until it looks for a target
  follows the real speed, so it flies 140 units first. The life time does not change. Up to 150 cc, a missile of
  the game's speed or more skips all this.
- **The homing missile's size.** *Reichweite* scales its life (+30h) and its search (+34h), and now also its model
  (+2Ch) and its hit reach. The game hits within 2.0 of the target, and the missile's drawn half is 1.94.
  `rocket_hit` adds the growth of that half. A smaller missile goes down to 0.64, the half of a kart. `rocket_aim`
  ends a large missile as soon as its target is in its reach. `rocket_y` lifts the model of a large one by
  (scale − 1) × 0.6, so it stays above the road.
- **Seconds.** The cells of *Dauer* hold hundredths of a second. Every 25 % of each item's time in
  the game is a whole number of them, so the way between % and seconds never rounds (presets, *Alle
  Items*, old saves). The page shows tenths. `tune_rows` has the range, the step and the game's value
  of each cell. The factor of every strength is the cell divided by the game's value, exactly 1.0 at
  that value. `tempo_add_item` steps to the next multiple of the step. *Alle Items* compares and
  writes the cells in % of the game's values (`item_pct_of`, `item_from_pct`).
- **Hit.** The five hit stores of car+268h (0x431161 and four more) take the hit time of the race.
  Only the X-field's hit ends with that time. The other four end with the animation of the hit
  (car+29Ch: 24 for the homing missile, the slime ball and the fake box, 15 for the black hole),
  whose length depends on the character (`HIT_ANIM_LEN`, also the source of the range in the
  explanation of *Treffer*). The stores also write `km_hitleft`: how many more
  lengths of the animation the kart has to wait, the factor minus 1. `spin_step` and `hole_step`
  replace the calls that advance these two animations (0x42E1B1, 0x42E0EC). Above 100 %,
  `spin_step` slows the animation down from 1.0 s on, when the kart sits on the road, and
  `hole_step` holds it at its end. Below 100 %, `spin_step` ends it earlier and `hole_step` runs
  it faster. At 100 %, both run as in the game.
- **Hit and fall.** `fall_t` (0x431B97) notes in `km_fall` that animation 15 is a fall off the track
  and not a drop into a black hole, and whether *Wasser / Abgrund* or *Treffer* of any item in the race
  differs from the game's. In the game a hit always takes longer than a fall, so with everything as in the game the hit
  runs as it always did. Otherwise, `hit_fall` compares the rest of
  the fall with the length of the hit and sets `km_hitleft` so that the running animation ends at the later
  one. The kart loses its item, and the message handler goes on behind the hit: no second animation, sound or
  particles, and the kart stays out of sight.
  The other order: the game's fall replaces the animation or the brake of a hit that still runs. `fall_t` first
  takes what is left of it (`hit_rest`: from the hit's animation, or from the timer of an X-field's brake) and
  sets `km_hitleft` to the longer one. The border of the track (surface kind 4) sets a kart back at once.
  `border_drop` lets a hit kart fall there instead, until the hit is over.
- **The black hole's sound below 100 %.** The game plays `PBH_hit` at the hit, but its sample
  begins with 0.78 s of silence, so with *Treffer* 25 % the kart was back on the road before it
  sounded. `hole_snd` (0x43186B) notes the sound instance and a part of 0.78 s × (1 − f) to skip.
  When the sound engine plays the instance's voice (0x489594), `snd_skip` sets its DirectSound
  buffer there (`SetCurrentPosition`), so the sound starts f × 0.78 s after the hit.
- **A hit in the air.** The car update sets the velocities of a hit kart to 0 in every frame, so a
  kart hit in a jump hangs in the air until the hit ends. Above 100 %, `hold_y` (0x431C95,
  0x431E38) lets it fall to the road.
- **Set back.** A kart that the game sets back on the track is in animation 20, and no item hits it. It
  ends with the landing, but only after more than 0.3 s in the air (car+2B0h). The fall takes 0.42 s.
  With *Schwerkraft* 300 %, or for a 200 % kart on a slope, it is shorter, and the animation stayed for
  seconds, until the driver steered. `land_air` (0x42DAE9) adds 0.25 s to that time for animation 20, so 0.05 s
  in the air are enough.
- **Set back during an X-field's brake.** The brake (car+268h with the flag car+26Ch) went on after a
  set-back: it damped the fall, the driver animation's chooser skips a kart in animation 20 while
  car+268h runs, and the brake's end posted "reset car" once more. `back_end` (0x431046, where the
  handler of "reset car" sets animation 20) sets both to 0. The other hits' 1.0 s at car+268h is over
  by then, because their animations last longer.
- **Set back onto an item.** The items' updates send their hit to the kart and delete themselves, whatever it
  answers, so an item under a kart in animation 20 was gone without a hit. Now such a kart is out of reach
  in `spec_len` for the Wurfloch, Fakebox, X-Feld and Glibberkugel. After the landing, the first three spare it until it has
  touched none of them for 0.1 s (`back_fresh`, `km_backt`), so a kart set back into a large hole can drive
  out. The shield and the siren still use items up, and the Lenkrakete still dissolves at a
  kart being set back, as in the game.
- **Lying.** A jump on the first bytes of the updates of the black hole (0x4555B0), the fake box
  (0x456220) and the X-field (0x45C320) compares the race clock minus the birth time with the
  race's time of the kind, while the element is armed (+44h). An old fake box or X-field posts
  "delete game element" and clears +44h, as its own hit does (0x4563E0, 0x45C4AF). An old black
  hole gets +44h 0 and its close timer +48h 0.25: the last 0.25 s of the game's close after a hit
  (sound, shrink, delete). The element's entry in the table of fired items (`PU_TAB`, for the
  achievements) goes too. The race clock stands while the game is paused.
- **No limit.** The race keeps its elements in a `std::vector` (race state +44h), which grows.
  Placed items take no slot in the physics world's table of active objects (100 since 1.14). A
  slime ball takes one while it moves.
- **The icon of a variant.** The HUD draws the item icon with fn 0x47BB50 (0x41902F). `glow_icon`
  scales the icon's screen rectangle (the caller's, built anew each frame) by 0.7, 1 or 1.5 for the
  variant that the kart holds. A larger icon grows a quarter up and the rest down, a smaller one shrinks by the same parts.
  From left to right, the black boxes of all sizes have the same middle (52.8 of 800), also the icon without a variant and the empty one.
  So the large icon stays on the screen and left of the texts, and nothing jumps. For blue and gold it
  draws the white middle of the HUD's texture `trackline.png` in that color behind the icon, 4 units
  around its black box, with a steady alpha of 0.9. After the icon it draws the same square again
  over it, with an alpha of 0.2.
- **The black hole's reach.** The black disc is the texture `hole.bmp` (alpha `hole_alpha.bmp`, a
  disc of 0.95 of the texture's half width) projected onto the road by the hole's
  ProjectedTexture (+60h, vtable 0x59EA2C), over its size (+5Ch: 2.5, times the
  *Size* of its variant) on each side. Its hit test (0x455946) zeroes the height of the vector from the hole
  to the kart and compares its length with 0.95 times the size, in place of the game's 1.6 in 3D.
  In height it reaches 1.6 plus half that distance, so a hole on a bridge leaves the karts below alone.
- **The black hole's drawing.** The ProjectedTexture paints only over the track's triangles that it
  collects in a box of ±10 around the hole. A special one with *Size* 400 % has the size 30, so only a
  part near its middle turned black. `hole_box` (0x455882) lets the box grow with the hole: its size
  + 1.6 on every side (+50h, and +4Ch 0). The callback for the triangles (0x479F20) also got two
  new rules for the hole. `hole_face` (0x479F52) leaves out walls steeper than about 70 degrees, such as
  fences, and triangles with no corner in the height that the hole reaches. `hole_above` (0x479FE6)
  keeps the triangles above the hole, so the disc goes uphill too. The shadows of the karts use the
  same class and stay as in the game.
  A hole dropped behind lands at least its radius + 0.6 back (the push at 0x4028C6): 3 for the
  normal one, as in the game; 10 for a special one.
- **The owner.** "Special" means any variant but *Normal* here. In the hit reach, a special element ignores the kart that fired it while the race
  clock minus its birth time is below 1.5 s. `item_born` writes the race clock into each of the five
  items when a kart fires it. An item dropped behind takes its x in the offset in fn 0x4022C0
  from `emit_drop` (the pushes at 0x4023CD, 0x4024BE, 0x402607, 0x4028C6): a special one lands at least
  its reach + 0.6 back, as does a normal Fakebox or X-Feld above *Größe* 100 %, and a kart of size s above
  100 % drops every item 0.8 (s − 1) farther back. A normal Fakebox, X-Feld or Glibberkugel above 100 % hits
  its owner from at most the game's reach in the first 1.5 s.
  With *Reichweite* below 100 %, a normal Glibberkugel or Wurfloch has the 1.5 s too: it is thrown slower
  than in the game, and the kart drove into it 0.05 s after the throw.
- **Highscores.** `ch_custom` counts *Neue Box* other than 3 s, *Spezial-Items* other than
  0 % and *Größe*, *Treffer* or *Dauer* other than 100 %, or with *Pro Item* on any cell other than *Standard*, as own settings. So does a changed variant with
  a share above 0 (`vars_custom`).

## Unlocking

Players find the steps in [Unlocking](unlocking.md). The code calls them the walkthrough: `payload/tour.py` (1.14). `model.py` has the same rules as `tour_start`, `tour_open`, `tour_win`,
`tour_win_tune`, `tour_keeps_values` and `tour_goal`.

- **State.** Four fields in `settings.dat` behind *Startplatz*: `TOUR_MARK` (GameParameters +
  2DB8h, "TOU3"), `TOUR_STEP` (0 to 6), `TOUR_DONE` and `TOUR_PEND`. Bit *n* of the last two is page
  *n*: 1 to 6 the steps, 7 the tuning class, 8 its whole page, 9 and 10 the tips, 11 its
  second step (all presets, two rows of *Bearbeiten*), 12 the variants of the items, 13 the challenges. Bits 14 to 18
  have no page: a part of the challenges that the player has used. A save without the
  marker gets its start from the unlocked class and the won championships (`tour_state`,
  `tour_init`).
- **The first order.** 1.14-pre98 to pre105 had *Items* as step 3 and *Pro Fahrer* as step 4 (marker
  "TOUR"). `tour_init` converts such a save once (`tour_convert` in `model.py`): step 3 becomes
  4, the other steps keep their number. So nothing that was open is locked again. Step 3 gets
  *Pro Fahrer* on top, with its page.
- **The variants.** Bit 12 is the last step of *Erweitert* without a number of its own: step 6 stays
  the highest. `tour_win_vars` sets it for a championship won with *Pro Item* and own values. A save with the marker
  "TOU2" (1.14-pre) converts once: with step 6 and the whole tuning page open, it gets bit 12 and its page
  (`tour_convert2`).
- **Is a step open?** `tour_open(n)` returns "below" when it is not. It keeps every register. The
  pages ask it, and so does every place that reads a setting for the race, the highscore list, the
  pause page or an achievement (`opp_tempo`, `opp_smart`, `kart_setting`, `kart_grid`, `items_on`,
  `opp_perchar`, `items_peritem`, `ch_custom`). A locked setting counts as the game's, and its value
  stays in the save.
- **A win.** `trophy_build` calls `tour_win` once for each championship that player 1 wins. It
  compares the settings of the current step with their defaults. *Tempo* has to be above the
  default of the class (`opp_class_tempo`). For the tuning class it asks
  `tune_match`: a built-in preset opens page 11, then values that match none open page 8. One win
  opens one of them.
- **The challenges.** `payload/challenge_unlock.py`, in `model.py` `challenge_stage`, `challenge_two_levels` and
  `challenge_presets_out`. Step 13 is open from class 3 (200 cc) on. Steps 14 to 18 (*Täglich*, *Gespeicherte*, *Zufall*,
  *Seed eingeben*, the months) follow from the medals: step 13 + *s* is open while level *s* + 1.1 or the first level of a
  later group is open. The bits only add to that, so a part that was used never closes. `lv_look` reads the medals when a page
  is built, not in the race. A preset that is still locked counts as taken in `offers_make`. So the same seed and the same state give the
  same offers, and with everything open they are those of before. `tour_due` waits for the page 13 only when the
  save has no challenge yet.
- **The tuning class.** Bit 8 also opens the second step (`tour_open`), so a save of 1.14-pre98 to
  pre106 with the whole page keeps it. In the second step, `opp_hidden` hides the rows behind
  *Motorkraft*, `edit_short` the buttons of the own presets, and `tour_pick_mid` the own column
  of the tuning page. Values that come from the whole page (under *Alles freigeschaltet*) open it
  for good: an own preset, or six other values that no built-in preset has (`tour_tune_two`).
- **The page.** `main_build` asks `tour_due` before it builds the main menu. If a page waits, it
  writes page 2Dh into the page number that `Menu::SetPage` (0x413DE0) reads again after its
  builders. One page comes for each visit; `items_on` allows the next one at a race start.
- **The lines under *Erweitert*.** `erw_opp` and `erw_items` write the changed values. When *Pro Fahrer*
  or *Pro Item* is on and open, the name of the chosen preset follows them (`erw_parts` in `model.py`).
  They return 0 when nothing is changed or the walkthrough has the part closed. `erw_text` writes one line each for
  *Tuning* (in the tuning class, always), *Gegner*, *Items* and the resets (only what is changed). Then it asks
  `ch_custom`, the check of the highscore lists. When that says "stock", a grey line follows: `TXT_ERW_NONE`, or `TXT_ERW_NO_COUNT`
  below a changed line. Own settings always have a line, because a hidden row does not count. `erw_lines` (the pause page) has no grey line. `km_erwn` counts the lines. From the second on, each puts the button higher (`CHAMP_Y_ERW_UP`). With four lines, `champ_rect` draws the picture smaller (`CHAMP_PICTURE_SMALL`).
- **The texts of the tabs** (`payload/changes.py`). `erw_row_tune`, `erw_row_opp` and
  `erw_row_items` write what the preset does, without its name and the other settings, which the rows show. A built-in preset of
  *Fahrer* or *Items* has the text of its list. For all others, `chg_tune`, `chg_chars` and
  `chg_items` fill a table with a score and a value per subject (character or item) and property. The
  score is the ratio to the base value in %, so 50 % and 200 % both count 200. The base is the game's
  value, or for changed values the preset they started from. `chg_all` moves what all subjects share to
  the row *Alle*. `chg_emit` writes the subject with the highest score first, together with the subjects
  that have the same values. For items, each subject starts a new line (`ERW_ITEM_LINES`).
  `chg_put` takes whole entries while there is room and counts the rest. `erw_wrap` breaks a long text into lines of about the same width,
  but never in front of a number. `erw_row` and `changes_*` in `model.py` do the same in Python.
- **Hidden rows.** `tour_hide` turns an item into an empty label, so the items keep their numbers
  and the keys skip it. `list_short` does this for the own column of *Fahrer* and *Items*,
  `tour_pick_build` and `tour_pick_mid` for the tuning page.

## Challenges

- **Menu.** The page *Rennmodus* (menu page 4) is built by the game from a table. After that, the
  patch changes its two labels (`mode_build`). Item 0, *Ein Spieler*, becomes the tab *1 Spieler*, and item 3, *Zwei Spieler*,
  the button *Herausforderung*. The tab *2 Spieler* is a new item behind the game's own, item 11. The two buttons of the other tab become empty labels: items 4 and 5, or 1 and 2. So the item
  numbers of the game's buttons stay the same, and its own input code still starts them. *Zurück* moves up, below the options. The game's two lines are hidden, and `tab_lines` draws both as wide as the tabs. `km_mode2` holds the open tab and `km_modeit` the
  item chosen last. Both live only in memory. The button opens the new menu page 30h, the tab *Level*, or page 31h for two players. Its
  texts are 150 to 176 in the [text files](#texts).
- **The stretch.** A seed is T × 100000 + r with T = 1 to 8 (1.14). T − 1 is the track. 0 is no seed, and 9 is
  kept for a ninth track. The 100000 values of r are the pairs of 400 starts and 250 lengths, each pair once:
  `p = (r * 27183 + 31416) % 100000; k = p / 250; j = p % 250; j = (j + k * k) % 250;
  k = (k + j * j) % 400`. Every step can be undone. The squares keep the stretches of neighbouring seeds apart.
  The start is k / 400 of the path. The length is `lo + j * step` (`CH_LEN_TAB`): 250 equal steps from
  min(1000 m, 40 % of the path) to min(1600 m, 70 % of the path).
- **Short stretches** (1.14). `ch_split` computes `m = (j * 97 + 22) % 250`. When m is below 38, the stretch is short. Its length
  is `lo + m * step` with the rows 8 to 15 of `CH_LEN_TAB`: 38 equal steps from 450 m (Fabrik 350 m) to just below the shortest normal length.
  So every seed is still a stretch of its own, and the other 212 lengths did not change. The constants 97 and 22 were chosen so that
  7 of the 48 levels are short, with medals that fit the runs of computer karts.
- **The finish line on the road** (1.14). `finish_world` (`payload/finish_line.py`) takes the place of the call that draws the track (0x481698, once per camera).
  In a race with `CH_ACTIVE`, it then draws two rows of 8 squares at the path place `CH_START + CH_LEN`: the game's own projector for shadows (0x47A300) with a
  `ProjectedTexture` on the stack. Nothing is made or freed in a race, only the picture is loaded at its start (`finish_load`; the patch makes its pixels, no file is changed).
  Three rays down (0x4923C0) find the height of the road, because the path is up to 4 units away from it on *Burg*.
- **The grid at the lap line** (1.14). The path of *Moorhuhn X* and *Sumpf* turns back on itself for a few units there, and the kart took its direction from that spot.
  `grid_point` (`payload/challenges.py`) takes the place of the call for a kart's point on the path (0x430D50). In a challenge, a direction against the road
  gives way to the one from 0.5 % of the path before the start to 0.5 % after it. This changes one start: number 399 of 400 on *Moorhuhn X*.
- **Preset and driver** (1.14). A random challenge takes them from `CH_PICK` in the save (`ch_pick`): the preset 0 to 19, or 64 for a Mix, and the
  driver, or 255 for the player's own one. `CH_PRESET` (0x8851F4) holds the preset of the challenge drawn. The two rows are the
  arrow items 8 and 9 of page 22h (`ch_row_add`, `ch_row_input`). They go round, as the presets of an entry (`sv_step`) do; the chance of a Mix stops at its ends. A change draws the same seed again and looks for its
  entry in the list (`chl_find`). On the list page the preset is item `CHL_ITEM_PRESET`, and `km_svsel` keeps it while the entry stays selected, not `CH_PICK`.
- **The presets of the challenges** (1.14). `CH_PRESETS` in the patcher is the list for the levels, the days and the offers: the presets 0 to 18, without
  *Maximale Energie* (19). A random challenge can have 19 too, without medals, and 64 to 127: the tuning set `preset − 64` of the daily challenge, shown as
  *Mix 1* to *Mix 64* (`ch_known`, `ch_preset_name`). `CH_SET`, the column of the pace tables, is `CH_PRESET ^ 64`. So a Mix has the medals of its set.
  Any other number in the save or in the list file counts as 250 cc (`ch_pick`, `ch_draw`). The list page shows such
  an entry without its time (`chl_build`), and `chl_find` does not find it. *Löschen* deletes it with its phantom.
- **The Mix of a stretch** (1.14). `mix_roll` draws the Mix behind *Mix ?* (`km_mix`) when a stretch is drawn or a seed typed (`ch_pick_new`), and again on *R*: random numbers of
  `ch_next` until one is a set that the track allows (`CH_PAIR_OUT`) and not the one before. `roll_new` starts `ch_next` from the mixed tick count. The seed has no part in it.
- **Three offers of *Zufall*** (1.14). `offers_roll` draws them at the same moments and when the chance of a Mix changes, into `km_offers`. The chance is 0 to 4 quarters (`mix_chance`), in
  `CH_MIX_SAVE` behind the round of two players in the save, with a marker. Only `CH_CHANCE_CAP` = 0, 1, 2, 3, 3 places can have a Mix. For each of them a random number & 3
  below the chance gives one (`mix_any`). The other places get presets of `CH_PRESETS` that the track allows (`CH_PRESET_OUT`). All three are different. Then they are shuffled.
  `challenge_roll_offers()` in the patcher does the same in Python, from the same start of `ch_next`. Nothing of it is in the save, for after a start of the game *Zufall* draws a new stretch.
- **What the lists know of a seed** (1.14). `ch_best_line` goes to `known_line` for a random challenge. With a best time, `ch_names` gives the name in front of it. Without one, `seed_known`
  looks through `challenges4.dat`, the open levels (`km_lvopen`, written by `lv_scan`) and both months for the same seed. It draws nothing: it only sets `CH_PRESET` and lets `chl_find` read the time.
  `known_line` then draws the challenge with the preset found, for the medal's colour, and draws the chosen one again.
- **The colours of the chosen row** (1.14). `ch_rows_look` runs before each picture of the menu and writes the colour into the texts of the row's cells: orange with the cursor on it, green without.
  The name has white in place of orange, for the menu tints the selected item itself. The arrows of the pager get their colour there too: orange while the cursor is on a row, because left and right change the group then.
- **The medals above a list** (1.14). `ch_counts` draws three numbers. For the levels they come from `lv_scan` (`km_lvcnt`), for *Gespeicherte* from `chl_counts` (`km_svcnt`): each row with
  the preset it shows (`sv_shown`), over the whole list. It takes the times from the entries and from `levels1.dat`, both in memory.
- **The choice on *Zufall*** (1.14). The mode is `CH_MODE` in the save (`ch_mode`). The save does not hold the offer chosen: `ch_offer_cur` finds `CH_PRESET` in the offers. Another seed or a change of the
  mode sets `CH_PRESET` again (`ch_pick_preset`): to the first offer, or to the preset in `CH_PICK`. The row of the mode is item 10 of page 22h, the chance of a Mix item 11, the
  offers are the buttons 12 to 14 (`ch_offer_row`, `ch_offer_input`). Item 8 is an empty label then. `ch_offer_row` keeps its first item in `km_choff`, so the page of two players uses it too.
- **Levels** (1.14). `CH_LEVELS` in `consts/levels.py` is the table: a seed and a preset per line, in the order of the levels. `lv_levels` in the
  exe holds both in one dword (the preset from bit 20). Level k (0 to 23) of a month is on track k mod 8 + 1, and the other five digits
  of its seed are those of the day month * 32 + k, with month = year * 12 + month − 1 (UTC, `lv_now`). No real day has such a number.
  Its preset comes from `lv_preset`: the random place `ch_mix(10000000h | month << 5 | k) % 15` in the list of the daily challenge (`CH_DAY_PRESETS`), then the next preset that the track allows and that was not in the month yet. When all were there, it starts again,
  but not with the preset of the level before or of the same track. November and December 2026 have a table (`LV_MONTH_SET`) with the first of the three offers that their levels had before. `challenge_month_presets()` in the patcher does the same in Python.
  `CH_LEVEL` (0x8851FC) says what is drawn: 0 no level, 1 to 48 the level, or month << 8 | 1 to 24. `lv_id` turns a row into this number, `lv_of`
  gives its seed and preset, `lv_name` its name for the pause page. The player sees the number as group and track, 1.1 to 6.8: `lv_nums` turns it into
  both (`challenge_level_number()` in the patcher). The seeds, the save and the files keep 1 to 48.
- **The times of the levels** (1.14). `data\Phantom\levels1.dat` has the entries of the list file. The day is 0 for a level and C0000000h | month for
  a level of a month. In place of the track stands the number of the phantom file: ((month & 1) * 24 + k) * 3. (Until 1.14-pre295, a level of a month had three offers, and + 1 and + 2 were the other two. No new time gets these numbers now.) `lv_put` writes a new best time and
  copies the phantom. So a month and the month before have their own numbers. A new time takes the entry and the file with the same number, which is two
  months old or older, and there are never more than 48 of each. `lv_find` runs
  at the end of `chl_find` and takes the faster one of both files. `km_lvsrc` then says that the phantom is a level's file (`ch_phantom_src`).
- **The best time of each driver** (1.14, `payload/challenge_drivers.py`). `data\Phantom\drivers1.dat` has entries of the same kind, with the day 0: one per seed,
  preset and driver. `dr_load` runs at the end of `chl_find` and reads the times of the challenge drawn into `km_drv`. `dr_run` runs at the finish before
  `ch_promote`. It stores a faster time of the driver and copies the run. When another driver's best time is not in the file yet, it goes there first.
  So files of earlier builds need no conversion.
- **What leaves the file.** `dr_drop` removes the entries and phantoms of a challenge that `challenges4.dat` and `levels1.dat` no longer have. It runs after *Delete*
  and when a month writes over an old entry. A random challenge that is not saved has its times in memory (`km_cudrv`) and in at most
  seven files `driver-current-<driver>.mhk2`. *Save* moves them into the file.
- **Open levels** (1.14). `lv_scan` reads both files when the tab opens, draws every level for its medal times and fills `km_lvmed` (0 to 3 the medal,
  4 locked). A level is open when it is the first, has a medal, or the one before has a medal. A challenge of another tab only changes an entry that is
  there. So a typed seed never opens a level. `challenge_levels_open()` in the patcher is the same rule in Python.
- **The page of the levels** (page 30h, `lv_build`, `lv_update`). Its items 0 to 16 are those of page 23h. 17 is the choice of the list, 18 the pager
  for the mouse, 19 is the preset, a label.
- **One layout for all challenge pages** (1.14). The heights are one set of constants in `consts/challenges.py`: the tabs `CH_Y_TABS`, the preset or the offers
  `CH_Y_PRESET`, the driver `CH_Y_DRIVER`, the values `CH_Y_VALUES`, the head of the list `CH_Y_HEAD`, the seed or the date
  above the track's picture (`CH_Y_SEED`, `CH_X_SEED`), the medals of the list `CH_Y_STATUS`, the rows `CH_Y_ROW0` and the medals `CH_Y_MEDALS`. The pages with a list have the least room, so they set them.
  `ch_lines` draws the seed, values and medals for every page. For a locked level (`km_lvlock`), the reason stands in place of the medals (`TXT_LV_WHY`). `ch_best_line` adds the best time (`CH_Y_BEST`) on the pages without a list. A preset or driver that the player cannot change is a label (`ch_row_label`).
- **Keys of both lists** (1.14). `list_input` in `payload/challenge_list_keys.py` writes the same input for the pages 23h and 30h: up and down by one
  entry, left and right by `CHL_ROWS` (8). The list shows fixed groups of 8. A jump keeps the row and goes to the last row of a shorter group.
  Up on the first row shown and down on the last row shown leave the list, in every group.
  A jump stops at the first and the last group, only two groups turn over (`ch_group`, `challenge_group()` in the patcher). From top to bottom: the tab, the preset (only on *Gespeicherte*), the driver, the head of the list, the rows, the buttons.
- **Rows of both lists** (1.14, `payload/challenge_rows.py`). Each page fills one record per row in `km_rows`: the name, the track, the preset, the time and a colour
  tag. `ch_rows` makes the rows from them. An item is the name with 30 letters of no opacity behind it (`CHL_ROW_FILL`), so the mouse finds the whole row. The other columns are
  labels. The row chosen has the green tag. `ch_rows_look` turns it to white while the row is selected, because the menu's orange would darken it.
- **The stars behind a best time** (1.14). `lv_tag` gives the colour tag of a medal and its closing tag. The stars are part of the closing tag (`ch_tag_end0..2`, `medal_stars()`), so they stand behind every time that has the colour of its medal.
  In a list, `ch_row_time` takes them out of the closing tag into the row's record (`R_STARS`), and `ch_row_cells` draws them in a column of their own (`CHL_X_STARS`), because the digits are not all as wide.
- **Two players** (1.14, page 31h, `payload/challenge_two.py` and `challenge_two_page.py`). A round is a random challenge that belongs to nobody:
  while `km_tp` is set, `ch_promote` goes to `tp_promote`. That keeps the best time of the turn in `km_tptime` and copies the run to
  `data\Phantom\two-1.mhk2` or `two-2.mhk2`. It writes no list, no level, no daily entry and no medal. `km_tpphase` is 0 for the first turn, 1 for the second
  and 2 for the result.
- **The level of a round** (1.14). `tp_new` takes a random one of the 96 numbers of `lv_all` and only the seed from `lv_of`, and the next one when that is the stretch of now. `tp_level` finds the level of a seed again (`km_tplevel`,
  0: none), so a typed seed and an open round from the file have it too. `tp_name` gives the name for the page, the pause page and the start of the race.
- **The preset of a round** (1.14). `tp_round` draws the offers and the Mix as *Zufall* does (`ch_pick_new`). `tp_keep` copies the preset, the offers and the Mix into the round's own fields after each change, and
  `tp_draw` copies them back, because *Zufall* uses the same ones. With *Drei Angebote*, each draw of offers sets `km_tpask`. While it is set, no offer is green, *Weiter* selects the first offer (`tp_ask`), and only a choice clears it.
  It is not in a file: a round that has not begun is drawn anew after a start of the game. The offers and the driver are those of *Zufall* (`ch_row_input`).
- **The page *Regeln*** (1.14, page 33h, `payload/challenge_rules_page.py`). It has the settings of two players and the reset of the points. Its rows are those of *Zufall* too. After the first phase
  they are grey labels (`ch_row_label`). The page of two players has its button (`TP_Y_BUTTON`) and one line about them below it, one text for each mode and state of the traps (`TXT_TP_SUM`).
- **The settings of two players** (1.14). *Auswahl*, *Mix-Chance* and *Fallen* are one block of 4 bytes in the save (`TP_SET`), apart from those of *Zufall* and from the round. `tp_set_get` reads it, and only `tp_set` writes it.
  A block with an impossible value gives the defaults (`two_player_settings()` in the patcher is the same rule in Python). `ch_mode` and `mix_chance` take their value from it while `km_tp` is set.
  *Fallen* also goes into `km_trapon` until the first race of the round. From then on the round keeps its own, also in its file.
- **The clock of a turn** (1.14). `race_tick` hooks the update of the race state at 0x406ADA. The paused frames leave before it. It adds the frame time
  to `km_tptaken` from the first green light on (phase [state + 118h] = 2), then also in later countdowns. The game limits a frame to 0.3 s, so loading adds almost nothing.
  A game that is minimized, or not in front in full screen, runs no frames. Then the clock stands. `tp_left` is 90 s minus `km_tptaken`. When nothing is left before the green light, the hook jumps to the game's own way out of the race (0x406A5D). In phase 5, `tp_page_left` writes the time left into the result page once a second.
- **The result pages of a challenge** (1.14, `payload/challenge_result.py`). One player and two have the same layout (`CH_R_*`). `ch_result_lines` writes the medal, the times and the gap to the next medal, in hundredths as
  they are shown. `ch_won` runs in `ch_promote`, before the old best time is overwritten, and keeps in `km_chwon` if the medal is better than that of the old time, and which level it opens (the next of the 48, when it was locked). `ch_won_text`
  makes the green line of it, for `race_hud` too. `tp_result_lines` writes `TXT_TP_NEXT` and the time left. `tp_verdict` says if the player who drives has won, lost or tied, or if it is still open. The times stand in two columns
  (`ch_result_row`: the names `TXT_CH_R_NAME`, as on the race's display, left-aligned, the times right-aligned) and one line. The order of the times of two players is that of the display (`tp_row_won`).
- **The button behind the finish line** (1.14, every challenge, `payload/race_state.py`). In phase 4 the state waits 4 s ([state + 138h]). `race_hud` draws
  *Rennen wiederholen* then, and `race_tick` reads "menu select" (Enter, Space, the left mouse button). A press jumps to the restart of
  the pause page (0x406A39). The frame of the finish has already booked everything. In the first 0.5 s nothing happens, because Space also fires a power-up.
  `race_again` says if two players have another try. If not, the button is grey (`TXT_RACE_OFF`), and *Fertig* beside it only ends the wait. The game's fade of 2 s follows.
  With one player, `race_pick` asks `ch_after` in that first 0.5 s for the next one of the list. When there is one, *Nächstes Level* shows too (`km_racenext`, `km_racesel`), grey when it is not open (`km_racenext` = -1). "menu left" and
  "menu right" choose. The game reports them only in the frame of the press, for a gamepad's stick too, so a direction that you still hold does nothing. The press calls `ch_after_press`,
  as the result page does, and leaves the race (0x406A5D).
- **The traps of the first player** (1.14, `payload/traps.py`). The game makes no item boxes while the race mode is 0 (time trial, challenge). A hook in its object factory (0x40EA9A, `trap_boxes`)
  allows them in the race of the first player. `trap_item` replaces the item that the game draws with one of the three that lie on the road. When the first player has a new best time, `trap_store` keeps the kind,
  place and rotation of up to 32 traps on the road, the new ones and those of the tries before. `trap_tick` makes them again in the first frame of every later try. It drops a trap when its object is gone or no longer armed. The phantom touches none: the game's
  hit tests skip it. `trap_hud` writes the number of traps below the times. `traps_set` makes the text *3 Fallen gesetzt* for `race_hud` (phase 4) and for the result
  pages, after a new best time only. It takes the number of the new ones, which `trap_store` counts (`km_trapnew`). The traps, their number, the option and a checksum stand in `two-round.dat` behind the best time they belong to, written together with it at each new best time and each
  hit. A block that is missing, damaged or of another time counts as no traps; the round goes on.
- **An open round** (1.14). A turn that has begun counts. `tp_return` ends it after every way out of the race and after *Aufgeben*. `tp_store` writes the
  round to `data\Phantom\two-round.dat` (13 dwords, `TPR_FIELDS`) at each start of a race, after a better time and at the end of a turn. `tp_load`
  reads it when the page opens for the first time after a start of the game. A turn that still ran is over then.
- **No points twice** (1.14). The file holds the points and the starter from before the round. The game writes `settings.dat` only when it leaves the menu or closes.
  Each decided round changes the starter. So the round is still open only while both files have the same points and starter. `two_player_reopen()` in the
  patcher is the same rule in Python.
- **The display of a race of two** (1.14). `race_hud` draws the time left with the game's own HUD font, in the middle at the top. The second and the third row at the top
  right show the other player's time and the own best time (`tp_row_first`, `tp_row_second`, hook at 0x4195D2).
  A missing time is -1.0, which the game writes as `--:--:--`. When the own time is faster, behind the finish line, it stands first.
- **The name at the start** (1.14, every challenge). `ch_start` starts every race of a challenge from its page and sets `km_chintro` to 2. `ch_intro`, called with the grid of each start and restart, counts it down.
  At 1 it writes the name (`ch_start_name`) and the preset into `km_chintxt`, and `race_hud` draws both through the whole countdown (phase 1, 4 s) and the 2 s after it.
  In these 2 s the game's countdown (+13Ch of the race state) goes on from 0 to -2, and the *GO* has the opacity (countdown + 2) / 2 (0x419954). Both texts get the same one, so a pause stops their fade too. The game draws no display while the camera waits before the countdown.
- **The finish of a race of two** (1.14). `ch_finish` calls `tp_finish`. It compares the time with the best one of the turn, or in the second turn with the
  other player's. A faster time gives the game's car state 3 with the sound `RACE_finish`, any other one state 4 with `RACE_failure`. The game has no animation for state 4.
  In the second turn a faster time also sets `km_tpwon`. Then `race_tick` takes the way out of the race after the wait, in place of the result pages.
  `two_player_finish()` in the patcher is the same rule in Python.
- **The points of a round** (1.14). `tp_score` compares the times in hundredths, cut as the game shows them. The same time changes only the starter, not the points. `two_player_round()` in the patcher is the same rule in Python.
- **The draw of a day.** `ch_draw` reads `CH_DAY`. The driver and the tuning values of a daily challenge come from an
  xorshift32 generator: `x ^= x << 13; x ^= x >> 17; x ^= x << 5`. It starts from the day with bit 31 set, through
  MurmurHash3's finalizer (`ch_mix`). The first number gives the character (% 7). Of the days 2n and 2n + 1, one has a
  preset: bit 0 of (`ch_mix(n | 40000000h)` xor day) is 1. The next number % 16 chooses one of the 15 presets in `CH_DAY_PRESETS` (again for 15), else one of
  64 sets of tuning values. Then `CH_PRESET` is −1, and the pages show the name of the set's Mix (`ch_set_name`). The set number repeats
  while the set is out on the track: `CH_PAIR_OUT` holds 64 bits per track (bit s = set s), and
  the draw tests it with `bt`. 53 of the 512 pairs are out. `challenge_draw()` in the patcher does
  the same in Python.
- **Seeds.** *Zufall* takes `GetTickCount` through `ch_mix`, % 800000 + 100000, so two draws in a row are far
  apart. *Täglich* takes the day d, the days since 1601 from `GetSystemTimeAsFileTime` (UTC). Its r is
  d × 40503 % 100000, so no seed comes twice within 100000 days. Every block of eight days (d / 8) has all eight tracks once:
  day i of the block has the track (o + i × s) % 8, with an even o and an odd s from the block's number
  (× 9E3779B1h). So two days in a row never have the same track (`ch_daily_seed`). The patch divides the
  FILETIME with integers (a shift by 14, then two 32-bit divisions by 52734375): the game runs
  the x87 in single precision, and a float division moved the day change by up to 20 minutes.
- **Tuning sets.** The 64 sets are a fixed table, `CH_SETS_V1`. A generator with a fixed seed
  drew them once. It kept a set when `tune_limit()` gave it the line *Am Limit* or *Hart am
  Limit* and when `top_speed()` was at least that of the preset *150 cc* for every character.
  The gravity stays in 50 % to 200 %.
- **Draw versions.** Version 1 was changed in place for the six-digit seeds (1.14), before other players
  used it. The 32-bit seeds of 1.11 to 1.13 are gone. Everything the draw reads belongs to the version: the
  formulas above, 8 tracks with `CH_PATHS`, 7 characters, `CH_SETS_V1`, `CH_PAIR_OUT`, `CH_DAY_PRESETS`,
  `CH_PRESET_OUT`, `CH_CHAR_OUT` and the values of the presets. A later change of
  any of them needs a new draw version. Version 2 belongs to the short stretches: their seeds had a longer stretch before 1.14-pre478. `seed_ver` gives
  the version of a seed, 2 for a short one and 1 for all others. `chl_fix` looks at each entry of `challenges4.dat`, `levels1.dat` and `drivers1.dat` that the game reads. An
  entry of version 1 with a short seed loses its best time and gets version 2, so its phantom does not drive either. The other files:
  `week1.dat` has bit 30 (`WK_SHORT`) in the day of a slot with a short stretch, `two-round.dat` has the version of its seed. Longer texts of a seed are free for it. The medal tables (`CH_PACE_*`) are
  not part of it. They change only the medal times. `CH_VER` (0x8851AC) holds the version of
  the challenge drawn.
- **Path lengths.** The page shows the length in metres before the track is loaded. So the
  patcher holds the path length of each track, measured in the game with the path length
  function (0x4437F0): 2222, 1799, 2860, 3401, 1260, 2641, 2906 and 2435 units. 1 unit is 1 m.
- **Settings.** A draw puts class 5, time trial, the track, player 1's character, the eight
  tuning values and the 60 FPS switch into the settings object. The player's own values go to
  a block in the free rest of the `_rwdseg` page (0x885100). They come back when the page
  *Rennmodus* is built. Both writes of `settings.dat` (0x4122BB, 0x403B72) swap
  the player's values in for the write, so the file never holds a challenge.
- **The way back** (1.14). The game builds the main menu (page 0) after a race. While a challenge is on, `main_build` puts the page into its
  place that started the race (`km_chpage`: 22h, 23h or 30h, `ch_return`). The settings object holds the player's own values again at that
  point, so `ch_return` draws the challenge again first. The buttons of the pages 0Ah, 0Bh and 0Fh get text 1285 (`ch_return_text`).
- **The next one** (1.14). `ch_after` finds the place below the challenge just driven, on the pages 23h and 30h only. The result list (page 0Fh)
  then has the new button as item 2 and the way out as item 4. Item 3 is the game's line. The pause page has the button in place of its way out
  (item 5 of page 0Ah, 6 of page 0Bh). The way out is two items behind it. A locked level makes the button a grey label (type 0), and so does the last one of a list.
  The button has the same text in all three lists (1314, grey 1318).
- **The jump** (1.14). `km_chnextk` holds the place. The button copies it to `km_chnext` (`ch_after_press`) and leaves the race to the main menu.
  On the pause page, `pause_sel` (0x414BD8) does this. `ch_return` then selects that place (`ch_after_take`),
  and the first frame of the page starts the race (`ch_after_go`). A month that is no longer in the lists clears `km_chnext`. The menu loads with `loading_menu.bmp`.
  After the button, `load_pic` (the call at 0x4161B9) gives it the picture of the next track instead, `loading_%02d.bmp`.
- **The map** (1.14). The menu has no track loaded. `ch_map_load` creates the game's own path object (0x445D90), loads the edges of the
  road from the track's folder (0x445290), and deletes it again. It keeps 128 pieces of the road in `km_chmapp`, stretched to the box of
  the edges as in Hud::DisplayTrack (0x418790). `ch_map_draw` draws them as one triangle strip with `trackline.png`. The start is
  the green dot of `trackIcons.png`.
- **The symbols of the groups and the months** (1.14, `payload/themes.py`). `THEMES` has their colours, `pack_symbols.py` the opacity of each pixel of the 18 symbols and
  a band. No file is added to the game. A page asks for the texture `mhkpacks.png`. The image reader (`logo_read`) knows this name, and `theme_image` makes the picture from the runs
  in the patch. The game keeps and drops it like its own textures. `theme_head` draws the band behind the choice of the list, `theme_band` the band at the race start. Both measure
  their texts, so the symbols stand beside them in every language.
- **The order of the presets** (1.14). The row steps through the table `step_order_chal` (`CH_PRESET_ORDER`), the order of the tuning page.
- **Start.** The race start reads the track's `start spline offset` at 0x406481. A challenge
  gives its own start there. The game places the grid along the path from this one value.
- **Finish.** The race update tests "3 laps" at 0x406B5A. In a challenge, it adds up the path
  progress of player 1 instead (each step taken into −0.5 to 0.5, so the wrap at 0 counts
  right). The race ends at the challenge's length. The lap timer becomes lap 1, because the
  game takes the time from the sum of the three lap times. The lap counter becomes 3: at the
  race end, every kart with fewer laps gets estimated lap times (`finish_times`).
- **Result.** The result overlay (page 0Eh) adds the lines *Runde 1* to *Runde 3* and *Gesamt*
  from 0x422643 on. In a challenge, the patch adds its own lines instead (texts 168 to 170) and
  continues at 0x4233B5: the run's time and, in a daily challenge, the best time of the day or
  *Neue Bestzeit!*. The copy of a faster daily run sets a flag for that. The result list (page
  0Fh) adds its three buttons, then the highscore table from 0x42351F on. In a challenge, it
  adds the same lines and the title *Herausforderung* instead, and jumps to the page's end
  (0x424658).
- **Power can.** The held power-up of a car is car+270h (-1 = none, 7 = power can). In a
  challenge, the finish hook sets it to 7 on the first frame of the race, once per race. The car
  fires it on the power-up key (0x4330FA). The car reset at the start and the restart clears it
  (0x436F21). The phantom recording stores the held power-up, so a phantom fires it too.
- **HUD best time.** The HUD reads the best lap at 0x41965C (Hud + player × 4 + 18h). In a
  challenge with a best time, it reads that time instead (`CH_BEST`, 0x885190).
- **HUD times.** The HUD draws three lines at the top right: the total time (y 20), the lap time
  (y 40) and the best time (y 60). A challenge counts no lap, so its lap time is the total time.
  In a challenge, the lap line shows the next better medal than `CH_BEST` (`ch_next_medal`): its name (texts 1267
  to 1269) in place of text 103, and its time in place of the lap time (0x419484). The HUD's function for a time
  (0x418090) rounds differently from the menu's (0x411FA0). The medal's time uses the menu's function, so it is
  the same text as on the challenge page and the pause page. With gold, the patch skips the code of the lap line
  (0x4193FA to 0x4195D2) and draws the best time at y 40 (0x4195E6).
- **The second phantom** (1.14, `payload/second_phantom.py`). The game replays one recording, *phantom replay*, in one car whose byte +2ACh is 1. The patch
  makes a second recorder, *phantom replay 2*, and a second car with 2 in that byte. The game only asks whether the byte is 0, so this car has no body, no sound and no place in the standings either.
  Every call of the game that makes, resets, advances, starts or deletes the first recorder does the same with the second one (`PH2_CALLS`). The car is made at
  the race start when the best time is another driver's, because the first run of a driver may come in this race. It is drawn only with a recording (`km_ph2on`).
- **HUD line of the driver.** `dr_hud` (0x4197A4) runs the code of the best time's line once more when `dr_own` gives a time: the chosen driver has one and
  `CH_BESTCHAR` is another driver. `km_drhud` holds the time meanwhile. The label is one of the texts 1348 to 1354, the height y 80, with gold y 60.
- **HUD.** The lap line (text 100 at 0x419078) becomes text 105 with the metres:
  (length − progress) × path length. The minimap gives each vertex of its track line its colour
  at 0x418C28. A challenge colours the stretch magenta, the finish white and the rest dim.
- **Pause page.** In a challenge, `pause_ch` writes the lines. The first one has the name (`ch_names`, `ch_daily_name`, `tp_name`) or the seed, and the preset.
  The second one has the top speed. Below a gap of half a line (`PAUSE_GAP`, a small line with an invisible dot) stand the best time (`ch_tags` gives its colour) and the medal times,
  or the player and the time left. The date comes from the day number with H. Hinnant's `civil_from_days` (`challenge_date()` in the
  patcher).
- **Records and phantoms.** In a challenge, the result pages' "top five" test (0x412A90) says no,
  and the best-run copy skips the track's phantom. Since 1.12 every challenge has a best time
  (`CH_BEST`, 0 = none) and a phantom file: `daily-<day>.mhk2` for *Täglich*, `chal-<seed>-<preset>.mhk2`
  for a saved random challenge, `chal-current.mhk2` for the random challenge drawn last. Both
  phantom loads (race start, restart) get that name once there is a best time, else an empty
  name. A faster run is copied to the file. A run of a day also goes to the file of
  the weeks (`wk_put`), a saved challenge's time also to its entry in the list file. The race start takes the phantom's character from the
  header of the track's phantom file (0x4099B1). In a challenge, it takes `CH_BESTCHAR`
  (0x8851F8) instead: the driver of the best time (`ch_ghostchar`). *Rennen wiederholen* builds the cars' models again without a load
  (0x437048). There the phantom takes `CH_BESTCHAR` too, because the last run can have another driver (`ch_ghostcar`).
- **Medals.** The draw also computes the three medal times and keeps them at 0x885180. The
  reference time is ((C_t(start + share) − C_t(start)) × LAP[t][s] + LOSS[s]) × CHAR[c], but at least FLAT (below). The column s (`CH_SET`) is a set
  (0 to 63) or 64 + a preset. CHAR counts only for a daily challenge: on *Zufall* the medals are the same for every driver. A
  preset's LAP is `CH_PACE_PRESET` × `CH_PACE_REACH` (1.00 to 1.22, so that gold stays in reach). LAP = 0 stands for a pair without
  a measured time. No pair has it now. It gives three medal times of 0, and then every page, the HUD and the result leave the medals out.
  C_t is the cumulative share of the lap time at 65 points of the path (`CH_PACE_SHAPE`), linear
  between them, with C(e − 1) + 1 behind the wrap. 28 pairs of track and preset have their own C (`CH_PACE_OWN`). The byte
  table `ch_cum_row` gives the row of `ch_cum_tab` for each track and column. Each medal is the reference × 0.90, 1.00 and
  1.12, rounded to hundredths n. The patch stores (n + 0.99) / 100, because the game's time text
  cuts the hundredths: a float a hair below n would show n − 1. A run wins a medal exactly when
  its own time shows n or less. `challenge_medals()` in the patcher does the same in Python. FLAT = metres × `ch_flat_pace`[s][c] +
  `ch_flat_start`[s] is a full-throttle run of the driver c (0 on *Zufall*), times 1.035 / 0.90 (`CH_FLAT_MARGIN`): gold is at least 1.035 of
  that run. The speed is `top_speed()`, or the karts' fastest lap average / 0.97 where that is higher. `CH_FLAT_START` is the standing start
  minus one Powerdose, from the force model (`can_model.py --tables` in the sandbox tools). A short stretch has a second line of this kind as well
  (`CH_FLAT_SHORT`), because the start and the Powerdose are not a constant there. Its LOSS is `CH_PACE_SHORT_LOSS`, the higher one of the table's start and the force model's. The longest of the three times counts. The
  result compares the run's time with each medal (time ≤ medal wins) and shows text 173 to 175,
  or text 176 with the bronze time.
- **Cheering.** At the finish, the game sets a flag when the player's place is under 3 (0x406B55).
  With the flag, the car gets state 3 (`winner.anm`, sound `RACE_finish`), else state 4 (sound
  `RACE_failure`). In a challenge, the finish hook sets the flag when the run's time reaches
  bronze, or when the challenge has no medals.
- **Best time in colour.** The texts of the best time of the day (155, 157, 169) take three
  strings: an opening colour tag, the time, a closing tag. `ch_tags` picks the tags of the best
  medal that the time reaches, or two empty strings.
- **Medal tables.** The tables come from one race of computer karts for each of the 512 pairs
  of set and track: class 5 with the set's values, *Tempo* 100 %, 6 improved karts, the 60 FPS
  switch, each kart's path progress per 1/64 lap. LAP[t][s] is the sum of the 30 % quantile of
  every 1/64 over all karts and laps. The shape C_t is the mean over the pairs in the draw. LOSS
  is the cleanest start of each run: the time at 8/64 behind the grid minus the flying time over
  the same part, the median over the set's pairs. The presets have the same tables from their own races.
- **What a daily challenge skips.** `ch_draw_daily` draws the driver, the preset or the set again while its bit is set in
  `CH_CHAR_OUT`, `CH_PRESET_OUT` or `CH_PAIR_OUT` of the track.
- **Saved challenges** (1.12). The list file `data\Phantom\challenges4.dat` (up to 1.13 `challenges.dat`, with the old seeds) holds 32 bytes per
  seed and preset, oldest first: day (0 = random), seed, best time (float, 0 = none), track, three unused fields (metres, start and speed, 0 since 1.14),
  character. The character is the driver of the best time. Bits 8 to 15 of its field hold the
  draw version, bits 16 to 23 the preset + 1 (0 = a set). Every draw looks for its day, seed,
  version and preset in the
  file (`chl_find`) and sets `CH_SAVED` (the place in the list, −1 = not saved), `km_svrec` (the entry, −1 = none with this preset) and `CH_BEST`. *Speichern*
  appends an entry (`sv_append`). `chl_drop` moves the later entries up by one, cuts the file with
  `SetEndOfFile` and deletes the phantom with `DeleteFileA` (found with `GetProcAddress`).
- **One place per seed** (1.14). `sv_read` reads the whole file into memory and gives each entry its place: the random ones of one seed share the place of the oldest
  of them, each daily one has its own. So the file did not change, and older lists need no conversion. `sv_best` gives the preset that a place shows: the one driven best (gold, silver,
  bronze, a time without a medal; the first in the usual order among equal ones), else that of its newest entry. `sv_fill` finds the medal of each preset, also from `levels1.dat`.
  For the selected row, `sv_shown` gives the preset chosen there (`km_svsel`). `chl_load` sets it to the best one again. A new best time of a saved seed gets an entry of its own when its preset has none (`chl_set_best`). *Löschen* (`chl_delete`) drops all
  entries of a place, the newest first. *Speichern* first saves the runs of `chal-current` when they had another preset of the same seed.
- **The presets of a place** (1.14). `sv_mixes` writes the row *Vorlage* of a place into `km_svlist`: the driven presets with the best first, the other named ones, the Mixes with an entry but
  without a time, and one new Mix (`km_mix`). `sv_step` goes through this list. `challenge_saved_order()` in the patcher does the same in Python.
- **Question page** (menu page 26h, `conf_build` / `conf_update`). *Löschen* on the list page and
  on an own preset sets `CONF_KIND` (0x8850A0: 1 challenge, 2 delete slot) and opens it. An own
  preset is not asked about otherwise: `edit_leave` stores it when its edit page is left. Item 0 is *Ja, …*, item 1
  *Abbrechen* (selected). Then come the challenge's lines or the slot and its values, and the
  question as the title. *Abbrechen* and *menu back* return with the asking button selected.
- **Best-time column.** For each row with a best time, the list page draws the row's seed
  with its day (`ch_draw` only computes) and takes the tag of its medal (`ch_tags`). After the rows, it draws
  the challenge that was drawn before once more.
- **List page** (menu page 23h). Items 0 to 7 are the rows (buttons, or empty labels behind the
  last entry), 8 *Seed eingeben*, 9 *Löschen*, 10 *Weiter*, 11 *Zurück*, 12 to 15 the tab row, 16 the driver, 18 the pager for the mouse
  (`ch_pager`; the levels have their own text there), 19 the preset (a label). The number of a row is its place in the file + 1. A
  row that gets the selection draws its challenge, and the page is built again with that
  challenge's lines.
- **The week** (1.14). Page 32h is the tab *Täglich*, built like 23h (`payload/challenge_week.py`). Seven rows are the days, the eighth row counts the times and adds them. A day to come and the eighth row are
  labels (`R_LABEL`). A day to come is never drawn. A week is the days 7n to 7n + 6, because day 0 (1601-01-01) was a Monday.
- **The file of the weeks** (1.14). `data\Phantom\week1.dat` has 128 bytes: a marker, the draw version, the last Monday on which the tab showed the week before,
  14 slots (day and best time as a float) and a checksum. A day with a short stretch has bit 30 set (`wk_tag`). A day has the slot day % 14, so a wrong clock deletes nothing before a race. A damaged file counts as empty. `wk_read` also takes the time
  from the entry `DAY4` in `settings.dat`, which builds before the file wrote.
- **What a daily run counts for** (1.14). `ch_grid` keeps the day on which the run began (`km_runday`), at each start and restart. The best time counts when the challenge's day is
  in the same week and not later (`wk_open`). The streak, the days with gold and *Eine Woche* count only when both are the same day. `st_week` counts the days for *Eine Woche*: from Monday to the last day driven, 0 when the streak does not reach back to that Monday.
  `challenge_week_open()` and `challenge_week_days()` in the patcher do the same in Python.
- **Tabs** (1.14). The pages 30h, 32h, 22h and 23h look like one page with four tabs (`ch_tabs`, texts 1287
  to 1294: grey, and the font of the headings for the active tab, at y 116; `tab_place` sets the x). Page 22h has these
  items: the tabs *Level*, *Täglich*, *Zufall*, *Gespeicherte*, then *Seed eingeben*, *Speichern* (a label once saved),
  *Weiter*, *Zurück*, the rows of the preset and the driver, the row of the choice and the three offers. The four buttons have the same places on all pages (`CH_X_BOTTOM`, `CH_Y_BOTTOM`, `CH_Y_BACK`). On 23h, 30h and 32h the tabs follow *Zurück*, so the rows keep their item numbers.
  Left or right on a tab, and Q or E everywhere, choose the next tab, round the row (`tab_side`). A click
  chooses the tab under the selection (`ch_tab_go`), also the active one. Enter does the same on another tab. On the active tab,
  Enter does what *menu down* does. It does the same on every row with arrows (*Enter leads on* under [Menu keys](#menu-keys)). *menu select* is Enter, Space, the left mouse button or a gamepad button.
  `ch_click` tells a click by the mouse's own press in this frame (mouse +30h and not +2Ch). After `Menu::Navigate`, down from a
  tab goes to the preset or the offer chosen, the choice of the week (*Täglich*) or the driver, up goes to *Zurück*, and a key move from below onto the tab
  row lands on the active tab. Q and E keep a selected button: `tab_side` notes it in `km_chbtn`, and `ch_keep` selects it on the
  new page. *Weiter* replaces *Speichern* and *Löschen* there. On an empty list, *Seed eingeben* replaces *Weiter*. *Zurück* on 23h leaves to page 4, like *Zurück* on 22h.
- **Pictures** (1.14). `ch_lines` writes the lines of the challenge. It also keeps the rasters of the track's and the driver's
  picture in `km_chpics`. Both are textures that the menu has loaded for its own pages: the drivers at menu +F4h, the
  tracks at [menu +114h]. So the patch loads nothing. It always takes the unlocked picture, because a challenge can
  use every track. `ch_pics` draws them at `CH_PICS` on the pages 22h, 23h, 26h, 30h, 31h and 32h, always at the same place. `page_build` clears `km_chpics` for
  every new page, so a page without the lines shows no pictures. The values have their own texts (195 and 763), in
  three lines that fit between the pictures.
- **Seed entry.** *Seed eingeben* opens the game's name page (13h) with `OWN_FLAG` = 2 and an
  empty field. `km_chseed` keeps the page it came from, so *menu back* returns there. The game tests each typed character with `strchr` at 0x421DA7. The patch calls
  `name_char` there, which takes only digits and spaces while `OWN_FLAG` = 2. Space is *menu select* too, which goes from the field to
  *Weiter*. So `seed_update` selects the field again when the text grew in this frame. On *Weiter*, `ch_parse`
  reads the text without its spaces. Six digits from 100000 to 899999 are a seed. For every other text, the
  prompt says so in orange and the text stays. Otherwise the handler draws that
  random challenge. The result list (0Fh) of a challenge says *Speichern* on item 1, the game's
  *Phantom Kart übertragen*, and the same handler saves the challenge on *menu select*.
- **Pairs out of the draw.** A pair is out when its computer karts reach less than 0.8 of the
  track's median share of the top speed, or when a stretch of its own run differs from the
  track's shape by more than 20 %, or when the run lacks a time for some 1/64. Grip alone does not
  predict these pairs. Steering, mass and gearing matter as much. Up to 1.11-pre17, the patch
  used LAP[t] × SET[s], which was off by up to 54 % on a lap.

## 60 FPS physics switch

- **Suspension.** The game has a "wheels stiffness" *k* and a "wheels damping" *c*. For every
  wheel and physics step, it turns them into the solver's contact parameters
  `1 / (dt·(c + k·dt))` and `k·dt / (c + k·dt)`. The solver's effective spring is then `k·dt`, and its damper
  `dt·(c + k·dt)`. Both shrink with the step `dt`. With the switch on, the patch computes
  `1 / (h·(c + k·h))` and `k·dt / (c + k·h)` with a fixed `h` = 1/60 s. This gives the spring
  and the damper of 60 FPS for any `dt`.
- **Lists of values** (1.14). `values_text_id` writes only the values that differ from the preset *250 cc*, three or four in a line
  (`VALUES_CH`, `VALUES_OWN`). Without one, it writes text 1286. `values_list()` in the patcher does the same in Python.
- **Top speed on the pause page** (1.11). The top speed model is fitted to runs with the switch
  on. With the switch off, the pause page shows `(km/h · 77 + 50) / 100` in integers, the share
  measured at 200 FPS (`TOP_OFF_PCT`). The tuning pages and the challenge page keep the model's
  number.

## Phantom karts

- **Own phantoms.** Three small patches remove the check "is this file from my own PC": at race
  start, at race restart and at import.
- **Best run.** At the finish, the patch first cleans the header of the new phantom. The
  original game leaves bytes 5 to 31 of the phantom that it loaded in there. After the file is
  closed, the patch copies it over the track's phantom file if its time is lower.
- **Phantoms of the presets** (1.13, issue #7). The phantom headers in `settings.dat` use the
  rows of the highscore lists (`hs_row`, at race start and in the patch's own code), so each
  preset from *Rakete* to *Maximale Energie* has its own phantom on each track. Its file is
  `phantom-6-<name>-NN.mhk2`. The header keeps class 5, the class of the
  tuning class. Bytes 5 and 6 mark the preset (`P` and its number). The menu init reads the headers of
  the files with 15 more passes of eight tracks. At race start and restart, the ghost's file
  name changes to the preset's file. The best run goes to that file, and the import sends a
  marked file to it.
- **The best run of each driver** (1.14, `payload/driver_trial.py`). The file `own-<class>-<track>-<driver>.mhk2`, or `own-6-<preset>-<track>-<driver>.mhk2`, is a copy of
  the driver's fastest run. The names do not begin with `phantom-`, the prefix of the tracks' own phantoms. `tt_run` writes it at the finish, before the best run goes to the
  track's file. When a run beats the phantom of another driver, that phantom first goes to its driver's file, if it is the player's own run: the header has
  the id of this PC, or the player's name. `tt_load` reads the time from the header at the race start, for the second phantom (`dr_own`). The race does not
  show this time.
- **View of the drivers in the highscores** (1.14, `payload/driver_list.py`). Item 2 of the time trial's page (18h) is a row with two views (`km_hsview`) in place of
  the button *Lade Phantom Kart*. In the view of the drivers, `hsb_view_table` (0x41C3D0) writes seven rows in place of the game's six. The times come from the headers
  of the `own-` files. When the track's phantom is the player's own run and faster than its driver's file, its time counts, because a build before may have left it. The game builds the page anew when
  the track, the class or the view changes, so the files are read only then.
- **Ends of the highscore rows** (1.14). The game counts the track and the class modulo their number. Only the class stops now. `HSB_CLICKS` and `HSB_SIDES` are the seven branches that lead to a step, and
  `hsb_end_*` skips it at the first and the last class, before the sound. The championship's own row has two entries and still turns over.
- **Online buttons** (1.13). The game's *Phantom Kart übertragen* (result list, item 1) and
  *Lade Phantom Kart* (time trial highscore browser) needed the game's server. The second one only opened
  a web address with the track and the class (text 556, fn 0x496C50), and the view of the drivers has its place now.
  The first one is a grey label (text 377). Outside a challenge, `ch_list` sets the type of the result list's
  item 1 to 0 (label), so the keys skip it.
- **No upload** (1.14). In a challenge, item 1 is *Speichern*. The game's page moves the selection to the mouse and then looks at the click. A click in the same frame therefore reached
  the game's own code for item 1, the upload window. `chres_click` takes that place (0x421ACF) and saves the challenge. The window (0x4991C0), the upload (0x497EE0) and
  `HttpConnection::Connect` (0x496430) return at once (`UPLOAD_DEAD`).
- **Replay in step** (1.14). A phantom file holds a frame about every 0.2 s: the recorder's
  clock, the position and three angles. The replay finds frame i, the last one at or before its
  clock, and draws the position with a Catmull-Rom spline through four frames (fn 0x492010).
  Such a spline runs from its second point to its third, but the game handed it frames i-2 to
  i+1, so the kart showed frame i-1 when it should show frame i: one frame, about 0.2 s, behind
  its own clock. The patch hands it frames i-1 to i+2 (one byte at 0x43D2A6). The angles were
  right before. When the clock passes the last frame, which lies up to 0.2 s before the finish
  line, the game ended the replay and put the kart back on frame 0. The patch lets the replay go
  on for 0.25 s along the spline (`ph_run_on`), with the point behind the last frame continued
  as 2 p[n-1] - p[n-2] (`ph_reflect`), so the kart keeps its speed across the line. Measured in
  the sandbox against the recorded run: the lag fell from 0.20 to 0.22 s to below 1 ms, and the
  kart passes the finish within 2 ms of the run, at 60 and 200 FPS, with the switch *60 FPS
  driving physics* on or off. Recorder and replay both run one game frame behind the race
  clock, so a phantom played at another frame rate than it was recorded is off by about 0.02 s
  (200 FPS and 60 FPS).
- **Name.** The name goes into bytes 8 to 19 of every new phantom file.
- **Data version.** At startup, the patch finds the data version from the size of
  `data\mk2\level01\objects\collision_border.dff` (29 772 bytes in V1.1). It looks the file up
  the way the game does, the newest `mhk2-NN.dat` first.
- **V1.1-Daten** (1.11). The game mounts `data\mhk2-00.dat` to `mhk2-99.dat` at startup
  (0x46F791), before it loads `settings.dat`. So the patch hooks the loop at 0x46F7E7: for
  number 1, it reads the dword at offset 0x2D9C of `settings.dat` with `CreateFileA` and
  `ReadFile`. Without the marker `V11D`, or without the file, it skips `mhk2-01.dat`. The options
  line adds *(Neustart)* while the switch differs from the data version found at startup.
  When `mhk2-00.dat` itself has the V1.1 size of that file (the English game), `v11_builtin`
  says so: the patch mounts `mhk2-01.dat` anyway, the options line becomes a grey label
  *An (Spieldaten)* (text 126) without arrows, and the switch does nothing.

## Races

- **Hidden side faces** (1.11, issue #32). Each track's `level.bsp` has steep faces at the
  joins of road pieces. The road covers many of them from the front. On fast karts, the
  chassis box caught on these faces, and the kart stopped with nothing in sight. Before each
  race, a pass removes the steep faces whose front the road covers. The hook is at 0x408DBF, in
  front of the game's edge flags. The pass writes the count of removed faces to 0x885404.
  A removed face stays in the file's lists as a point (three times the same corner). Since 1.14,
  `removed_skip` (0x4D74A6) leaves these points out when the game lists the triangles for the
  contacts. Before, a chassis box that rode on the road could brake on such a point.
- **Seams between road pieces** (1.14, issue #32). The game switches off the edges between
  triangles that continue each other. A contact at such an edge gets the direction of the
  triangle. The contact code (0x4EF7C0) did not see this when the kart's body was almost flat
  above the road, because the support function 0x4F5800 named no edge. The contact then pointed
  from the seam to the corner of the body, up to 45° against the road. At high speed, the kart
  hit it like a ramp. Now each corner of the triangle carries the bit of its edge (0x4F5AFE).
  At 0x4EF9CC and 0x4EFA2A, the patch finds the edge at which the contact lies. If the game has
  switched this edge off, the contact gets the direction of the triangle. The decks of
  *Insel*'s bridges have a top side and an underside in the same place. For such triangles, the
  game also switches off the face bit (0x4D19B0). The patch corrects the contacts of these
  triangles too. The place of a contact is the middle of its first two points. This place can lie
  inside the triangle while another point lies on the edge. So the patch also checks the edge over
  which the contact leans most. That edge counts when it is off and a contact point lies less than
  1 mm inside it, or outside. A contact with a whole triangle whose face bit is off changes only
  when it leans by more than 6°. It also stays when it points along a side of the kart's box
  (up to 2.5° off). Then the box lies flat on a real crest, for example at the end of *Insel*'s
  jump ramp. If the triangle faces away from the kart, as an underside does, the patch turns the
  direction around. So the contact still pushes the kart up. Real edges, walls, posts and the
  wheels keep their contacts. The patch does this in every race, also in time trials. In front of the low bridge on
  *Sumpf*, the road folds by 14.3°. The game switches an edge off only up to 11.5°. After the game
  has built the edge flags (0x408DBF), `road_flags` in `payload/water.py` also switches off this one
  edge (`FOLD_EDGE`).
- **Lap count** (1.11, issue #34). The game counts a lap when the kart passes the start box
  and its wrap counter car+230h has the expected value. A kart that flew over the start box
  never had this value again. So the lap count stopped for the rest of the race. At 0x43068E,
  `jne` became `jl`. Now a lap counts when the counter has reached the value or passed it. The
  lap code then sets the expected value again. That flight still cost one lap, and at the start of a race
  too: the first pass of the box starts the count. Since 1.14 the start box has no top (0x45A58D,
  `start_box` in `payload/laps.py`), so a kart passes it at any height.
- **Highscore music** (1.13, a bug of the original game). A new time trial highscore starts
  `MHK2Highscore.ogg` on the result pages (fn 0x420780, called at 0x421A3A). *Rennen
  wiederholen* restarts the race in the same level, which loads no music, so the highscore
  music went on. The patch notes the music object (0x5E857C) it started; the restart (0x421A0D,
  return value 3) stops it while it still plays and loads `<LP>\Music\music.ogg` as the race
  setup does.

- **Rear view in the countdown** (1.14, `payload/race_state.py`). The game asks for the keys of the views (0x4032B0) only in phase 2, the race.
  `race_tick` also calls this function in phase 1, the countdown. There `rear_cam` (0x40338B) skips the camera key. `rear_player`
  (0x40330F) skips a player of the split screen who has finished.
- **No control behind the finish line** (1.14). At the finish (0x406C9F) the game gives the kart a computer driver, but only when the kart has no planner
  yet ([state + E8h + 4 × kart]). *Rennen wiederholen* gives the kart back to the player and keeps the planner. So from the second
  try on, the player kept the control. `finish_ai` (0x406CA6) looks at the controller of the kart instead ([car + 1F4h], vtable 0x598D50 for a player)
  and takes the planner that is there. It also clears the kart's flag for the rear view (car + 31Dh).

## Track variants

The exe changes the files of a track while the game reads them. Nothing is written to disk, and no data of the game is in the patch.

- **Files** (`payload/track_variants.py`). Six calls of the game's open function (0x451850) go through `track_file`. A file of a
  level whose track has a variant is read whole, changed, and given back as the game's own file in memory (class 0x59AA60). RenderWare
  skips the rest of a chunk in such a file as a seek from the end. That landed before the start of the file, so the patch makes this
  seek stay at the end (0x4506E2).
- **Changes** (`sandbox/tools/track_mod.c`, compiled into the table `track_mod.py`). One function moves every point: ramps, hills,
  height, mirror. It changes the landscape (`level.bsp`) with its bounding boxes and normals, the collision models, the other models,
  the animations, the edges of the road, and the places in `objects.txt`, `display.txt` and `misc.txt`. In the mirror, the corners of
  each triangle change their order.
- **The other way** (`track_turn` at 0x445A51). The game pairs the points of the two road edges (0x444A10). The patch turns the finished
  pairs round. If it turned the edges before, the game would take the wrong part of the road in a hairpin. The start, the respawn
  places and the parts without respawn change too. Ramps lead up to the steps of the road (`other_way_ramps`), and the computer karts
  drive round two posts on *Winter* (`other_way_posts`).
- **Karts that get stuck** (`track_varied`). On a track with a variant, a computer kart that does not get on for 5 seconds is set back to
  the road in every class. On the original tracks this holds from 200 cc on.
- **Which variant** (`track_value`). The page *Strecken-Varianten* keeps one number for each track: 0 to 7 for the built-in variants, else a hash
  of the file name. The commands of a track file are in [Track variants](tracks.md#details).
- **The editor** (`tools/track_editor.html`) is one page without a server. It contains the same function for the points, and
  `tests/test_track_editor.py` compares the tables of both.

## Update check

- **When.** The first build of the main menu (page 0) calls `upd_start`. Without the marker
  `NOUP` in the save, it starts a thread with `CreateThread` (found with `LoadLibraryA` and
  `GetProcAddress`). Patch 1.12 added it.
- **Request.** The thread uses the game's WinINet imports: `InternetOpenA` (agent `MHK2-Patch`),
  `InternetConnectA` to `api.github.com:443`, and a GET of
  `/repos/Markimk13/mhk2-experiments/releases/latest` over HTTPS. It reads up to 2.8 KB.
- **Answer.** The patch looks for `"tag_name":"v`, then reads two numbers. A tag newer than the
  patch's own release sets state 3. The state is a dword at 0x885200 (0 not asked, 1 asking,
  2 not newer, 3 newer, 4 failed, 5 switched off, 6 test build). The tag is at 0x885210.
- **Button.** The main menu's handler builds the page again when state 3 comes. It keeps the
  selected item. The button stands behind the game's items at y 515. *menu select* on it calls
  `ShellExecuteA` with `https://github.com/Markimk13/mhk2-experiments/releases/latest`.
- **Test builds.** The byte behind `MHK2UPD` in `.mod200` switches the check off.
  `pu_noinst.apply` sets it to 0 in every test build.

## Screenshots

- **Where.** `payload/screenshot.py` (1.14). Every picture goes to the screen through App::Show (0x47CED0).
  Its call at 0x47CF4A goes to `shot_show`, which saves the picture, draws the note and then shows the
  picture. So the note and the hint on the start page are never in a file.
- **Key.** The patch asks the game's own map of held keys (0x5E8534), and only while the game's window is
  active. The game's keys are fixed in the exe, and none of them is *F12*. The map does not change on a
  loading screen, so the key does nothing there.
- **Picture.** `GetRenderTarget`, `CreateImageSurface` and `CopyRects` of Direct3D 8 copy the back buffer.
  Only formats with 32 bits per pixel work. The game always takes the highest color depth. With another
  format, the note says that nothing was saved.
- **File.** The exe reads PNG files but cannot write them. The patch writes the pixels uncompressed, in one
  stored deflate block per row. The check sums come from the exe's zlib (0x4FEEF0, 0x506A60). `CREATE_NEW`
  never overwrites a file: more pictures in one second get ` (2)`, ` (3)` and so on.
- **Time.** A picture took 6 to 15 ms in test windows of up to 900 x 528. The patch adds this time to the
  frame loop's clock (0x87B110). So the next physics step is as long as any other, and the race clock
  stands still meanwhile.

## Stats and achievements

- **Where.** The stats are 44 dwords in the highscore entry of 50 cc, track 9 (offset 0x7D0 of
  `settings.dat`, GameParameters + 7D4h), with the marker `STA2` first. A save without the
  marker gets zeros. The fields and their order are `ST_FIELDS` in the patcher. Achievements are
  the bits of the fields `ach` and `ach2`, one bit string of 64 bits.
- **The achievements' own counters (1.13).** Since 1.13 the thresholds read their own fields
  `a_top` … `a_hits` (marker `ACH4` in `a_mark`). A save of 1.12 copies them once from the
  stats (`st_init`); `a_hits` (hits given, *Power-up-Meister*) comes from `hits_given` in every
  save without `ACH4`. They grow together with the stats, so the two resets are independent.
  `a_top` stops in a race once a *Turbodose* is on (car + 274h = 7). `a_beats` counts records in
  a highscore list and on a track where an earlier record of this save is. The bits for this,
  one per slot of the record table (the list's row + track − 1, 192 bits), are in a block of
  their own: GameParameters + 888h (the entry of 50 cc, track 10), the marker `REC1`, then
  `REC_BITS`. A save without the marker gets the bits of `rec_bits` (bit class × 8 + track − 1,
  1.13 builds before 2026-12-06) for 50 cc to 250 cc; the tuning class's old bits are dropped, because they do
  not say which preset's list.
- **The new list (1.13).** `ACHIEVEMENTS` gives the bit of each achievement. A save of 1.12 or of
  an earlier 1.13 build has no marker or `ACH2`. It gets the new bits through the byte table
  `ach_remap`: one byte for each new bit, the old bit or FFh. The five achievements that went and
  the four with a harder rule (`ACH_HARDER`) lose their bit. `a_top`, `a_beats` and `rec_bits`
  start at zero. A save of a 1.13 build before 2026-12-04 (`ACH3`) keeps its bits through
  `ach_remap3`, all but *Power-up-Meister* (then 1000 power-ups used, now 500 hits).
- **The achievements of *Gegner* (1.14).** *Kopf an Kopf* took the bit of *Tempo 200 %*. The
  marker is `ACH5` now: a save with `ACH4` (1.13 and the 1.14 builds before) keeps its bits and
  counters through `ach_remap4`, all but that bit, so *Tempo 200 %* is not carried over. Three new
  bits follow at the end (*Hundert gegen 49*, *Profis*, *David gegen Goliath*). `ach_gegner`
  checks a race won (from `st_finish`): the karts of the race (`km_n`) minus the human players,
  for *Kopf an Kopf* the one computer kart's *Tempo* and *Verbessert* (with *Pro Fahrer* those of
  its character in `km_char`), for *Profis* the class, *Pro Fahrer* on and the preset *Profis* chosen, for
  *David gegen Goliath* the sizes of every kart in `km_size` (only when `km_szon` is 1).
  `ach_hundred` runs on the trophy page, once per championship: 250 cc, one player, 50 karts,
  `km_pts` of kart 0 at 100, and `ch_opp_stock` (the check of the highscore lists of own
  settings, `ch_custom`, without the karts). The Python mirrors are `model.ach_hundred`,
  `ach_rival`, `ach_pros` and `ach_david`.
- **From saved times (1.14).** *Goldsammler*, *Goldener Monat* and *Alle am Steuer* have no counter of their own
  (`payload/ach_lists.py`). `ach_golds` counts the gold medals of the 48 levels, of this month and of the month before with
  `lv_scan`, then draws the challenge of the race again. It runs after a challenge with gold (at the end of `ch_promote`).
  `ach_drivers` counts the drivers with a time in one list, by the rule of *Pro Fahrer* in the highscores; it runs after each
  time trial (at the end of `tt_run`). `ach_first` looks at all of them once per save, in the main menu.
- ***Gut gemixt* (1.14).** `st_challenge` sets a bit for the tuning set of each finished challenge (`CH_SET` below 64): 64 bits
  in the [save file](#save-file).
- ***Geschenkesammler* (1.13).** The table `BOX_GROUPS` holds the item boxes of each track in
  groups (x, z and radius of each row or single box; made from the tracks' `objects.txt` by
  `sandbox/tools/box_groups.py`). A hook where a kart takes a box (0x45889D) puts the
  box's group into a mask when the kart is player 1. Each new lap of player 1 checks the mask
  of the lap before; the finish checks the last lap. The achievement needs every group in every lap of the race.
- **Two-player races (1.13).** In modes 2 (duel) and 3 (championship of two), player 1 counts
  for the stats, the `a_*` and the achievements as in a race of one player. Player 2 counts for
  nothing. A duel has no computer karts: `st_finish` skips `opp_races`, places, wins and the win
  achievements there, and *Jeder kriegt was* needs at least three karts.
- **Resets (1.13).** The stats page (24h) has the buttons 0 *Erfolge*, 1 *Statistik
  zurücksetzen*, 2 *Zurück*; the page of achievements (25h, now 7 rows) has *Erfolge
  zurücksetzen* as item 7 before *Zurück*. Each opens the question page 26h (`CONF_KIND` 4 or 5).
  `st_reset_stats` zeroes the fields of `ST_RESET_STATS`, `st_reset_ach` those of
  `ST_RESET_ACH` and the popup queue.
- **Every frame.** The HUD hook of the speed line (0x41920D) calls `st_hud` for player 1. While
  the car state is 2, it adds the step of the race clock (CarManager + 20h, at most 0.25 s) to
  the race time, and speed × step to the distance. The speed is the horizontal velocity
  (car + 2B4h, + 2BCh). A crash is a change of the driver's animation (car + 29Ch) into 16..19
  (not from 16..19 or 21, the scratch, which is no crash), or into 20, the respawn after a fall
  from the track. A new race takes the animation the kart has then as its start, so the
  respawn 20 that a restart begins with is no crash (1.13). A power-up used is the held power-up (car + 270h) turning from ≥ 0 to −1, unless the
  animation is 24 (a hit: the hit clears the held power-up too).
- **The finish.** The finish hook (0x406B5A) calls `st_finish` for car 0. The place is
  [[race + 48h] + 0] (0 = first), the same table that fn 0x437A90 reads. A race of at least
  10 s gives a mean speed. A win checks *Tempo* (GameParameters + 2E6Ch with the marker `STDG`),
  the race's flags and, in the tuning class, `tune_match`.
- **The line after a race.** `st_frame` also keeps this race of player 1: crashes, top speed,
  power-ups used, hits given and taken (`RT_N_CRASH` and the next four dwords at 0x8851E0). A new race
  clears them. `rs_line` replaces the first two instructions at 0x4233B5, where every result
  overlay (page 0Eh) ends before its title. It adds a label with texts 117 (time trial: top
  speed, average, crashes) or 118 (with the power-ups) at y 375. In a challenge the label is at y 380
  after gold, else 430. Race modes 2 and 3 (duel, two players) get no label. The average is
  the race's distance / race time × 3.6. All top speeds take the speed over the ground through a filter (`RT_VTOP`), because a
  crash or a landing raises it for a frame or two. The filtered speed is never above the real one. It rises by 15 units/s per
  second, or at once to the held speed: the lowest speed of the current window of 0.1 s and of the window before.
- **The cheer (1.14).** When `st_pop` takes a new popup from the queue, `st_cheer_race` plays
  the shout of player 1's character (car + 330h) through the game's sound path
  (SoundManager::Find 0x488CA0, the sound's place vfunc +4Ch = the kart + 10h, play vfunc +28h),
  as the game does for its own shout at the driver's animations 22 / 23. While player 1's kart
  is in one of these, it plays nothing (the same sample would sound twice). The trophy page
  plays nothing: the menu (rebuilt after a race, fn 0x415E70) loads its own sound set without
  the character sounds, and Find would only log "AudioEvent … not found". The names come from the game's table at 0x5C3380 (`CMH_shout` at 0x5C3434, + 14h per
  character). The game also names `C??_win` events, but their sample is empty (or `CMH_WIN`,
  which no track's `misc.txt` lists), so they are silent.
- **Challenges.** `ch_promote` calls `st_challenge` at each challenge finish: the medal of the
  run's time, the daily streak and the days with gold (only a run that began on the day of its challenge).
- **Championships.** The trophy page (1Bh) counts a win when kart 0 is first in GameParameters +
  1FCh, once per race. The class gives the achievement 0..5, class × 4 + (championship & 3) a
  bit of `champ_bits`. Twelve bits give *Großmeister*.
- **Records.** `phantom_promote` calls `st_record` when it copies a faster time trial run.
- **One race (1.13).** `st_race` runs in every racing frame of player 1. It sets a flag of the
  race when car + 270h ≥ 0 (a power-up picked up, *Ohne Hilfe*). It sets another one when
  car + 264h turns 2 while player 1 is last of at least three karts (*Aufholjagd*). For *Turbofinish* it
  keeps two race clocks: the last frame with player 1 not first, and the last frame with a
  *Turbodose* on. Both must lie within 3 s of the finish. For *Platz da!* it keeps a race clock
  for each kart: the last touch while player 1's blue light was on (car + 274h = 2). A touch means
  that the karts' centres were within 3.5 m. A kart whose animation then turns into 16..20 within 4 s gives the achievement.
  The fields are at 0x885430..0x88546F. `st_finish` checks the flags at a win; *Perfektes
  Rennen* and *Stehaufmännchen* (25 crashes) need class 2..4.
- **Power-ups.** The numbers of car + 270h: 0 *Lenkrakete*, 1 *Glibberkugel*, 2 *Blaulicht*,
  3 *Schutzschild*, 4 *Wurfloch*, 5 *Fakebox*, 6 *X-Feld*, 7 *Turbodose* (jump table 0x42D534 of
  `ActivatePowerUp` 0x42D320). It posts "create …" messages, and fn 0x4022C0 creates the element
  (call 0x40E7D0, esi = the kart). The patch retargets the five calls to `pu_create`. It keeps a
  table of 12 entries at 0x885260: the player's power-ups and the others' rockets, with the race
  clock, the kart's place and flags.
- **Hits.** Each power-up sends "… powerup" to the kart it hits (fn 0x463BA0). The kart's
  message fn 0x4305F0 refuses it while the blue light or the shield is on (car + 274h 2 or 3)
  or during a respawn (car + 29Ch 20). Else it sets car + 29Ch to 24 (the hit animation) and
  car + 274h to −1. Its answer does not tell the two apart, so `pu_hit` reads these fields after
  the message. The patch replaces
  the five sends (0x45638D, 0x45C43F, 0x4574CF, 0x45596A, 0x457FA6) with `pu_hit`. It counts
  hits on player 1 and hits by player 1, and keeps per race the karts hit (a bit each) and the
  laps of the hits (a byte per kart).
- **Power-up achievements.** *Entkommen*: the two deletes of a rocket (calls of 0x401780) go to
  `pu_rocket_near` (0x457FE2: it exploded at its point) and `pu_rocket_end` (0x45807B: its time
  ran out). A locked rocket explodes when its countdown (rocket + 80h) has run out near its point
  (rocket + 54h, which follows the target). Within 8 m of the target it sends the hit, else it
  misses. *Entkommen* takes a miss within 15 m of the player, without the player's blue light or
  shield. The rocket's target is rocket + 6Ch, set when it locks on. A reset of the player marks
  every rocket in the air. *Abgeprallt*: a rocket's message to the player, refused while the
  shield is on. *Täuschung*: the item box's
  update 0x4586D0 (box + 68h = 1 while it is there) marks a *Fakebox* of the player within 4 m.
  *Volltreffer*: car + 31Dh tells a hole thrown backwards. The *Glibberkugel* hits a kart within
  5.2 m. It keeps about 78 m/s at 60 and 200 FPS until it hits a wall, for up to about 6 s.
  *Scharfschütze* measures from the firing kart's position (the PU_TAB entry) to the ball's
  position (object + 10h) at the hit.
- **Thresholds.** `st_table` holds achievement, field, threshold and type for the achievements
  with a number. *Alle Vorlagen* takes the number of preset bits from *Rakete* on (a field that
  `st_check` counts each time). The page of achievements shows them in the order of a table
  (`ach_order`); the bits keep their numbers. `st_check` runs after each frame and each finish.
  As long as *Alle Vorlagen* is not earned, the page shows text 724 in its place. Text 724 names
  the missing presets (`tune_preset_name`) and has no progress line.
- **Popup.** An earned achievement sets its bit in a queue at 0x885220 (64 bits). `st_hud` draws the first
  one for 4 s with `HUD_DRAW_TEXT` at the x of the lap line and y 430 × the HUD's y scale
  (y 215 in modes 2 and 3: player 2's picture covers the lower half and hid it up to 1.12). The
  trophy page adds the queue as labels at its end (hook 0x4146CC).
- **Pages.** Page 16h (*Bestzeiten*) is built by the game. The patch turns its item 3
  (*Zurück*) into *Statistik* at y 400 (and *Meisterschaft* to y 360), moves the game's line (item 5) to y 445 and adds *Zurück*
  again as item 7 at y 475. The stats page is 24h:
  three pairs of labels, the names with `<halign right>` at x −410, the values with
  `<halign left>` at x 410 (the item's x moves the edge that the text aligns to). The
  achievements are page 25h: 7 rows at full size that scroll (the menu's » « fit only unscaled text), *Zurück*, the explanation and the progress.
  The texts are 600 on (names), 1520 on (explanations) and 680..698.
- **Hidden achievements (1.13).** `ach_hidden` says whether an achievement of `ACH_TUNING`
  (*Tuning-Meister*, *500 km/h*, *Formel 1*, *Alle Vorlagen*, and since 1.14 the four of *Gegner* and `ACH_CHALLENGES`) is hidden: not
  earned, and its step of the [walkthrough](#unlocking) (`ACH_NEED`) not open. The page then shows text 727 (*?*) as its name and 728 as
  its explanation, without progress.
- **Trophy page labels (1.13, 1.14).** The labels of new achievements start at y 400 below the
  cup, 30 apart; `trophy_end` places them and *Weiter* by `model.trophy_layout` (from five
  labels on they come closer, *Weiter* at most at y 540). The game puts its unlock message at
  y 400 too. When the page's last item is a label at y 400 and there are labels, `trophy_end`
  moves that message above the title: its last line at y 64, so y 14 when the text has a `<br>`.
- **Debug display (1.13).** `patch_200cc.py --debug-hud on settings.dat` writes the marker
  `DBGH` at GameParameters + 2DA8h (file offset 0x2DA4). No menu sets it. With the marker,
  `st_hud` calls `dbg_hud` after `st_frame`, so the numbers include the current frame.
  `dbg_hud` draws two parts of small lines on the left, below the speed. *Kart now* shows what
  the race recorder records for player 1: race clock, phase (car + 2D0h), laps, path progress,
  position, velocity, animation, power-ups, the four wheels and the kart's axes. *Counted* shows
  the counters of this race and the totals of the stats. Each field (a label and one number) has
  its own x, so a number with more digits does not move the next field. Since 1.13, `st_frame` and `pu_hit` also keep the race
  clock of the last crash (with the animation before and after it), of the last power-up used,
  of the last hit taken and of the last hit given (`DBG_*` at 0x885410). A new race clears
  them. The table `dbg_lines()` in the patcher lists the fields.

## Menu keys

- **Left and right on buttons** (1.12). `Menu::Update` (fn 0x414930) calls the settings page's
  input first (0x4149B2), then `Menu::UpdateMainPages` (0x4149EA). The patch reads "menu left" and
  "menu right" in front of the first call, while a button (item type 1) is selected, on every page
  but the pause pages and the name page. Behind the second call it moves the selection as
  `Menu::Navigate` (fn 0x4117D0) does: it skips labels (type 0) and lines (type 2), wraps at the
  ends and plays "MENU_preselect". The game's handlers act on left and right only for items with
  arrows (type 3), so they ignore the key on a button. The pause pages are left out: their
  handler (0x414D64) comes later and would change a volume on the item the move selected.
  Since 1.14, a button alone in its row leads to the next row of two or more (`lone_target` in `model.py`):
  ← to the first button of the row above, → to the last one of the row below. When only one of these rows is
  there, both keys go to it. This holds for the tabs, the edit pages and the challenge pages.
- **Enter leads on** (1.14, issue #45). On an item with arrows that has no action of its own for "menu select", a key does what *menu down* does,
  and from the last such item it goes to *Weiter* or *Zurück*, past the buttons between them (*Zufall* on *Erweitert*, *Regeln*, the reset of the points).
  A click beside the arrows still does nothing. `ch_tab_key` tells the two apart. The tabs of *Erweitert* use `tab_row_enter`, the challenge pages their own way
  of the keys, the settings page (volumes, *Qualität*) and the highscore pages `enter_key`, the page *Regeln* `enter_next`. Own actions stay: a switch, the
  language, the row of a preset on *Erweitert*, a cell of a table, *Zufall* of a championship (new tracks).
- **Grey buttons** (1.14). A grey button is a label (type 0), so the keys, the mouse and a click pass over it. The game had two that kept the
  selection. *Rennen starten* on the track page changes its type with its text (`track_nav`, 0x41DF10). *Starte Meisterschaft* is added as
  a label (`champ_start`, 0x41BD53). Both look at the start of the text, the game's own grey colour (`grey_text`). *Gespeichert* on the
  result page becomes a label in `ch_save_text`. After each input of a page, `sel_fix` moves the
  selection from a label to the next item above that takes it, else below. Locked levels and achievements stay buttons.
  `grey_item` makes a button of a page such a label and puts the grey colour around its own text (`TXT_GREY`), so no button needs a second text.

  A button that turns grey while it is selected keeps the selection. `sel_fix` remembers the item, page and menu of the last frame. When
  the item there was a button and is a grey label now, it makes it a button again (`km_gheld`). *Speichern* notes itself (`sel_keep`), for a
  mouse that reaches it and clicks in one frame. So the menu draws it as selected (» «, the text in dark orange),
  and the keys lead on from it. "menu select" is not read in this state (`tune_pressed`, `read_hook`), so Enter and a click do nothing. When
  the selection leaves the item, it becomes a label.
- **Lists.** The page of achievements (25h) takes left and right as up and down in its own input. The two lists of challenges
  jump by eight entries instead (see *Keys of both lists* under [Challenges](#challenges)). The list of achievements acts as if all entries were visible, the lists of challenges only within a group: ↑ on the first entry
  goes to the page's last item (*Zurück*; on 23h and 30h, since 1.14, to the row above first), ↑ on a
  button below the list goes to the last entry, and ↓ on *Zurück* starts the list at its
  top. On 23h, 30h and 32h, the list keeps the chosen entry.
- **Held keys.** The keyboard object (fn 0x401A20, which the keyboard device's Read 0x45DB70
  also takes) keeps a map of held keys (fn 0x45FEF0). In each menu frame the patch adds the frame time to a timer per arrow key
  while it is held and the game's window is active. At 0.4 s the key fires, then every 0.1 s.
  A hook at the start of `InputController::Read` (0x45C890) answers 1 for that action in that
  frame, so every reader takes it: `Menu::Navigate`, the lists and the ◀ ▶ items.
- **Click sound** (1.12). The game's handlers play `MENU_click` themselves, the patch's did not.
  A hook in `SoundManager::Find` (0x488CB8) counts the menu's click and toggle sounds. When
  "menu select" takes a button and the page's input played neither, the patch plays
  `MENU_click`. The game's buttons keep their one click, the ◀ ▶ items their toggle.

## Logo

The word *Experiments* under the 2 is a picture of the patch's own (143 x 36 pixels, in
`tools/mhk2patch/logo_word.py`), parallel to the lower edge of the 2 (7.09 degrees). No picture of the game is replaced or shipped.

- **The word goes into the pictures when the game reads them.** The game's texture reader calls
  RenderWare's image reader at 0x53741C. The patch's `logo_read` takes this call. It compares the
  file name and the height with a table of four rows: `logo.png`, `title.bmp`, `loading_menu.bmp`
  and the eight `loading_0N.bmp`. For these, it blends the word into the pixels.
- **The main menu has its own copy of the logo.** All menu pages draw the same `logo.png`
  (0x411080). `logo_read` makes this picture twice as high: the upper half is the logo as it
  is, the lower half is the logo with the word. The main menu and the quit question show the
  lower half (`logo_uv`, the call at 0x411100). The small logo and the faint one of the credits
  show the upper 224 rows, in a rectangle that is as much lower. The logo itself ends at row 222.

## Texts

**One file for each language** (1.14, `payload/language.py`, `game_texts.py`). `data\MK2\text-de.csv`,
`text-en.csv` and the others have all texts: those of the patch, and the game's own ones in new words. German and English are in `texts.py`
and `game_texts.py`, each other language in a module of `lang/`. A text that a module lacks is English in its file, and `test_language.py` names it. The game's text
loader (0x4918C0) reads `text.csv` from the archive and then merges `text-01.csv` to `text-99.csv` over it. The
patch changes this loop. It has three passes now, and it reads no numbered file:

1. The chosen language, only to compare text 203 with the archive's. The same word means that the archive has the
   chosen language too (`km_langkeep`).
2. `text-en.csv`, so that a text missing in the chosen language is English.
3. The chosen language. After the parser, `lang_filter` drops a text that English does not have, and one with other
   placeholders (`lang_sig`), because `printf` would read wrong arguments.

If the archive has the chosen language, the game's own texts stay the original ones (`LANG_OWN`, a bit for each
id). The game loads its texts at each change between the menu and a race.

**The choice.** `lang_pick` reads the language from `settings.dat` ([Save file](#save-file)). Without one, or if its file is
gone, it takes the language of Windows (GetLocaleInfoA), or else English. The row *Sprache* (`lang_step`) finds the files with
FindFirstFileA (`text-??.csv`, two letters). It sorts them by a key (`lang_key`): German, English, then the others by their own names,
which is text 1399 of each file, last the names that start with two bytes from 0x80 on (another script). It takes the next one, round the row, loads the texts again and builds the page anew.

**The letters with accents** (1.14, `payload/font_letters.py`). The game's fonts have 111 characters. Letters such as `á`, `ì`, `Ñ` and `¿` are
not there. A font is one picture with all characters in a row, and the game finds them by the empty columns between them (0x48B1F0).
`font_scan` replaces this call. It makes the picture wider, puts each new letter together out of two characters of the same
picture, and searches again. For example, `á` is `a` and the accent of `é`. The table `font_letters.py` has only the places of the parts. `sandbox/tools/font_accents.py --table` writes it. So the
patch contains no picture of the font. The width of a space is the mean width of all characters. `font_pack` computes it
from the first 111 only, so German and English look the same as before.

**The kana** (1.14, `kana.py`, `kana_glyphs.py`). The game's text code knows one byte for each character.
- **The bytes.** `text-ja.csv` is Shift-JIS. After the parser, `kana_pack` makes one byte of each kana: 0x82 and up, but not the bytes of `ä ö ü Ä Ö Ü ß é è`, which
  typed names can have. A kana with ゛ or ゜ is two bytes, the plain kana and the mark (0x80, 0x81). `font_find` finds one glyph for
  both, and the mark itself has no width.
- **The glyphs** come from the font *Dela Gothic One* (SIL Open Font License, `OFL.txt`), as packed pictures in the exe (about 50 KB).
  They have no color, only how much outline, letter and shadow a pixel has. `kana_draw` takes the colors from the `H` of the same game font.
  So they look like the game's letters in each of its four menu fonts. `sandbox/tools/kana_font.py` writes the table.
- **When.** `font_scan` adds the kana in every language, because the fonts stay loaded when the player changes the language. They count only while the language is
  Japanese (`km_lang`). The pictures of the fonts are 1024 x 512 pixels instead of 512 x 512.
- **The star** of the medals is one more such glyph (`star_glyph.py`, drawn by `sandbox/tools/star_font.py`). It is the character `*`, in every language.

The menu adds » « to the selected button inside its text (fn 0x411300): around the text, or at
two `<marker>` tags when the text has them. The rows of the saved challenges and the update
button are scaled, so their texts carry the tags: then the markers take the row's scale.

The pause page shows the volumes as one line each (1.11): the headings (texts 131 and 133) are
empty, and the value texts 132 and 134 carry the names, as in *Lautstärke Musik: 50 %*. The patch
moves the pause items to the new rows (the y values at 0x413E92 and the three buttons). In a
championship, `pause_opp` adds the lines under the button *Erweitert* without *Tuning* (`erw_lines`, 1.14),
below the same gap as in a challenge (`PAUSE_GAP`).

The patch's lines are one label at `PAUSE_Y_HEAD`, all in the same size (`pause_info`, 1.14). There are at most five, and five end above the volumes. So
the volumes and the buttons have the same places in every mode.

The options menu (1.11) keeps the game's items 0 to 6 and changes their texts: 211 and 216
(the headings of the music volume and the quality) become the group headings *Ton und Bild* and
*Spiel*, and 213 is empty. The y values at 0x420328 move them; the heading *Spiel* stands below
the quality line. The patch adds items 7 to 9 (*Alles freigeschaltet*, *60-FPS-Fahrphysik*,
*V1.1-Daten*, texts 177 to 184: off, on, and for *V1.1-Daten* off and on with *(Neustart)*),
10 (*Nach Updates suchen*, 1.12, texts 185 on and 186 off) and 11 (*Zurück*). The main menu's
update button is text 187, with the tag at `%s`.

Since 1.12 the options menu has two columns. The items show the values only (212 and 214
`%d %%`, 215 *Wählen*, 218 to 220 the quality, 177 to 186), centred 155 units right of the
middle. Items 12 to 19 are labels with the names, `<halign right>` at x −410: texts 701 to 708,
and 709 to 716 in orange. A hook in front of the main pages' input handler sets them again when
the selection moves.

## Save file

The patch keeps the file layout of `settings.dat`. So a save from an earlier version of the
patch keeps its records.

- **Records.** The save file has fixed tables for 3 classes × 64 tracks and 3 × 20
  championships. The game uses only 8 tracks and 4 championships. The new records are in unused
  slots (tracks 33 to 64 and championships 11 to 20): the 150 cc rows for 200 cc, the 100 cc
  rows for 250 cc, and the 50 cc rows for the tuning class. The lists of the presets *Rakete* to
  *Maximale Energie* are eight entries each from 72, 80, 88, 104, 112, 120, 136, 144, 152, 168,
  176, 184, 16, 24 and 40 (`class × 64 + track`). A save from before holds the game's default
  entries there.
- **60 FPS switch.** Three unused padding bytes of the settings object, offset 0x49. The bytes
  `4F 46 46` (`OFF`) mean off, anything else on, so a new save starts with the switch on. The
  patch writes `36 30 46` (`60F`) for on, which versions before 1.14 also read as on. The
  original game saves and loads these bytes but never reads them.
- **Tuning values.** The eight values, and behind them the four values of *Gegner*, are in a
  highscore entry that the game never reaches: 50 cc, track 63, offset 0x2E48, with the marker
  `TUNE` at 0x2E78.
- **Own presets.** Two more unused highscore entries: 50 cc, tracks 61 and 62, offset 0x2C60,
  32 bytes for each slot. A slot holds eight values and the name. The gravity is never 0, so it
  marks a filled slot. The marker `OWNP` is at 0x2D60.
- **No name twice** (1.14). On the name page of an own slot, `own_taken` compares the typed name with the other names of the list
  (`OWN_LIST`): the built-in presets and *Geändert* in the language chosen, and for each other slot its shown name and *Eigene N*.
  It ignores blanks at the ends and the case of A to Z, Ä, Ö and Ü. `own_save_name` gives a new preset the first free number
  from *Eigene 9* on when an older save already uses its *Eigene N*. A save with two equal names stays as it is.
- **Markers behind the own presets:**

  | Offset | Content |
  | --- | --- |
  | 0x2D6C | `WELT`: this save has eight values |
  | 0x2D70 | The number of the preset copied last. Up to 1.6, the gravity was here. |
  | 0x2D74 | `GEGN` (1.9): this save has *Tempo*, the ninth value at 0x2E68 |
  | 0x2D7C | 1.9 only: *Tempo* of the own slots, eight words, with the marker `OPPS` at 0x2D8C. 1.10 does not read it. Since 1.14: *Wasser / Abgrund*, *Streckenrand* and *Reset-Taste*, three dwords in tenths of a second (−5 *Standard*), then *Runden* at 0x2D88 (1 to 5), with the marker `RSE2` at 0x2D8C. A save with `RSET` (1.14-pre164 to pre207) keeps its three times and gets 3 laps. Without a marker, the game sets −5, 0, 0 and 3. |
  | 0x2D90 | `NEWG` (1.10): *Verbesserte Fahrer* is the dword at 0x2E6C, behind the nine values |
  | 0x2D94 | `STDG` (1.10): the two values of *Gegner* hold for every class. Without it, the game takes *Standard* and 0, and the first page that shows them saves these. |
  | 0x2D98 | `FREI` (1.10): *Alles freigeschaltet* is on |
  | 0x2D9C | `V11D` (1.11): *V1.1-Daten* is on |
  | 0x2DA0 | `NOUP` (1.12): *Nach Updates suchen* is off |
  | 0x2DA8 | `PE20` (1.13): the number of the preset loaded last counts 20 built-in presets. Without it, an own slot's number (19 to 26) moves up by one. |
  | 0x2DAC | `KRTS` (1.14): *Computer-Karts* is the dword at 0x2E70: the karts of the race, 2 to 50, or 1 for *Zufall* (the page shows it minus the human players). Without it, 7. |
  | 0x2DB0 | `BACK` (1.14): *Startplatz* is the dword at 0x2E74: 0 *nach Wertung*, 1 *ganz hinten*. Without it, 0. |
  | 0x2BF8 | `ROUT` (1.14): *Abkürzungen* is the dword at 0x2BF4, behind the bits of *Gut gemixt*: 0 *Nur Du*, 1 *Auch Gegner*. Without it, 0. |
  | 0x2C00 | `SIZA` (1.14): *Größe* of the page *Gegner* is the dword at 0x2BFC: up to 200 the percent, 201 to 208 for 225 to 400 %. Without it, 100. |
  | 0x2C08 | `GRAV` (1.14): *Schwerkraft* of the page *Strecke* is the dword at 0x2C04: 0 *Standard*, else the percent, 25 to 300. Without it, 0. |
  | 0x2C2C | `TVAR` (2.0): the eight dwords at 0x2C0C are the variants of the tracks: 0 *Original*, 1 to 7 the built-in ones, else the hash of the name of a track file. Without it, all 0. |
  | 0x2DB4 | `TOU3` (1.14): the [walkthrough](#unlocking): the step at 0x2DB8, the pages done at 0x2DBC, the pages that wait at 0x2DC0. Without it, the game takes the start from the won championships. |
  | 0x2DC4 | Only builds 1.14-pre134 to pre163: *Runterfall-Zeit*, 0 to 400 %, with the marker `FALL` at 0x2D8C. The game turns it once into *Wasser / Abgrund*, 1.25 s for 100 % rounded to half a second (100 % is *Standard*). |
- **Mix presets of *Gut gemixt*** (1.14). In the entry of 50 cc, track 60, behind the settings of the challenges and the language: at
  0x2BE8 the marker, `MIX0` while the look at older times (`ach_first`) is still to come, then `MIX1`. The 64 bits follow at
  0x2BEC. Without a marker, all bits are 0. *Erfolge zurücksetzen* clears them. Older versions do not read them.
- **Pro Fahrer and Fahrer** (1.14). A highscore entry that the game never reaches: 50 cc, track
  58, offset 0x2AF8, 0xB4 bytes:

  | Offset | Content |
  | --- | --- |
  | 0x2AF8 | `FIGR`: this save has the rows below. Without it, *Pro Fahrer* is off, every *Tempo* *Standard*, every *Verbessert* off. |
  | 0x2AFC | *Pro Fahrer*: 0 *Aus*, 1 *An*. Up to 1.14-pre40, 2..5 were the four presets: the game converts them once to *An* with that preset chosen. |
  | 0x2B00 | *Tempo* of the seven characters (dwords, *Standard* = −125) |
  | 0x2B1C | *Verbessert* of the seven characters (0 or 1) |
  | 0x2B38 | *An* of the seven characters (0 or 1) |
  | 0x2B54 | *Größe* of the seven characters, then *Du* at 0x2B70. The low byte is the size: up to 200 the percent, 201..208 for 225..400 % in steps of 25. The next one is *Stärke*: 0 *wie Größe*, 1..16 for 50..200 % in steps of 10, 17..24 for 225..400 % in steps of 25, 25..27 for 25, 30 and 40 %. So a save without *Stärke* reads as *wie Größe*. |
  | 0x2B74 | The chosen entry of the list *Fahrer*: 0 *Geändert*, 1..15 the presets, 0x20..0x27 the own slots |
  | 0x2B78 | Not used any more. Up to 1.14-pre90: *An*, *Größe* and *Du* of the single *Eigene* while a preset is chosen (15 bytes) |
  | 0x2B88 | `FGSZ`: this save has the sizes. Without it, every size is 100. |
  | 0x2B8C | Not used any more. Up to 1.14-pre90: *Tempo* and *Verbessert* of the single *Eigene* (14 words) |
  | 0x2BA8 | `FGON`: this save has *An*. Without it, every character is on. |
- **Items** (1.14). A highscore entry that the game never reaches: 50 cc, track 57, offset
  0x2A44, 0xB4 bytes:

  | Offset | Content |
  | --- | --- |
  | 0x2A44 | `ITEM`: this save has the rows below. Without it, the game's values. |
  | 0x2A48 | *Neue Box* in tenths of a second (10..50) |
  | 0x2A4C | *Spezial-Items* in % (0..100) |
  | 0x2A50 | *Pro Item*: 0 *Aus*, 1 *An* |
  | 0x2A54 | The 37 cells of the grid as dwords, column by column: *Anteil* and *Spezial* of the eight items, then *Größe*, *Dauer*, *Schub*, *Treffer*, *Reichweite* of the items that have them (*Dauer* in hundredths of a second, the others in %), then *Liegezeit* in s (0 *Nie*) of Wurfloch, Fakebox and X-Feld at 0x2AD8 and *Tempo* of the Lenkrakete in % at 0x2AE4 |
  | 0x2AEC | The chosen entry of the list: 0 *Geändert*, 1..20 the presets, 0x20..0x27 the own slots |
  | 0x2AF0 | `ITMA`: this save has the cells. With `ITM9` or `ITM8` (1.14-pre), some built-in presets had other values or no *Anzahl*: a chosen one is chosen again, so the save gets its values of now. *Geändert* and the own slots keep theirs. With `ITM7` or an older marker (1.14-pre), *Tempo* becomes 100 %. With `ITM6` (1.14-pre), a chosen built-in preset is chosen again too. With `ITM5` (1.14-pre), *Treffer* is in hundredths of a second and becomes %, to the nearest 25 %. With `ITM4` (1.14-pre), *Dauer* is in % and becomes hundredths of a second. Both happen once, in both copies of the cells. With `ITM3` (1.14-pre), the three cells of *Liegezeit* become *Nie* first. Without any of them, *Pro Item* is off and *Standard* chosen. |

  Up to 1.14-pre90 the cells of the single *Eigene* were in the free highscore entry 56, offset
  0x2990, in the same order.
- **Variants of the items** (1.14). Championship tables that the game never uses: numbers 6 to 11 of each
  ten, five runs of 840 bytes at 0x8C78, 0x91F0, 0x9768, 0x9CE0 and 0xA258. Each run holds two blocks of
  336 bytes: block 0 for the values now, 1 to 8 for the own slots of *Items*. `VARI` at 0x8F18 marks a save
  that has them; without it, all blocks become zeros. A block has 42 bytes per item:

  | Bytes | Content |
  | --- | --- |
  | 0 | Bits 0..2: how many variants (1..5). 0: not changed, *Normal* and *Spezial* derived from the cells. Bits 3..7: the share of *Normal*, 0 for 100 minus the other shares, else share / 5 + 1 |
  | 1 | The icon of *Normal*: the color (0 normal, 1 blue, 2 gold) + 16 × the size (0 small, 1 normal, 2 large). The bits 2, 3, 6 and 7 are the number of uses minus 1, in every icon byte. Older saves have 0 there |
  | 2..41 | Up to four further variants, 10 bytes each: the share (0..100), the icon, up to four strengths as words, in the units of the grid's cells. When byte 0 has no count, only the icon byte of the first is in use: the number of *Spezial*. *Tempo* of the Lenkrakete is stored XOR 100, so the zeros of an older save mean 100 % |

  The strengths of *Normal* are the grid's cells. Up to 1.14-pre184 the shares were percentages with the sum 100. Such a
  save has 0 in the bits 3..7 and keeps its odds.
- **Names of the variants** (1.14). A set has 256 bytes: for each of the eight items four names of 8 bytes, padded with
  zeros, for the variants behind *Normal*. An empty name means the usual one. Set 0 belongs to the values now, 1 to 8 to the own
  slots of *Items*. `VNAM` at 0x8F1C marks a save that has them. Without it, all names become empty once.

  | Offset | Sets |
  | --- | --- |
  | 0x938 | 0 to 3, in the highscore entries 10 to 15, which the game never uses |
  | 0xA7D0 | 4 and 5, in the championship tables 56 to 59 |
  | 0x8930 | 6, in the championship tables 0 and 1 |
  | 0x8F20, 0x9498 | 7, in two halves of four items, behind the first two runs of variants |
  | 0x9A10, 0x9F88 | 8, in two halves, behind the third and the fourth run |

  The names of the first variants (*Normal*) have a set of 64 bytes: 8 bytes per item. They have no marker, because `VARI` has
  already filled their room with zeros:

  | Offset | Sets |
  | --- | --- |
  | 0xA3A8 | 0 to 6, behind block 8 in the last run of variants |
  | 0x8FA0, 0x9518 | 7, in two halves of four items, behind the names in the first two runs |
  | 0x9A90, 0xA008 | 8, in two halves, behind the names in the third and the fourth run |
- **Own presets of Fahrer and Items** (1.14). The free highscore entries 48 to 55, offset 0x23F0:
  eight slots of *Fahrer*, then eight of *Items* at 0x26C0, 90 bytes each: the values as 36 words (*Fahrer*
  uses 29), the name (16 bytes, empty: *Eigene N*) and a word that is 1 in a filled slot.
  The 37th value of *Items*, *Tempo* of the Lenkrakete, is apart: a word per slot at 0xA568, behind the names of the first variants, stored
  XOR 100. Behind these words are *Größe*, *Treffer* and *Dauer* of the page *Items*, a dword each in %, at 0xA57C, with the marker
  `ITMC` at 0xA588 (without it: 100). In entry 56:

  | Offset | Content |
  | --- | --- |
  | 0x2A20 | `LOT8`: this save has the slots. Without it, the slots are emptied once, and the values of the single *Eigene* of 1.14-pre become slot 1, unless they equal *Standard*. A chosen *Eigene* stays chosen as that slot. |
  | 0x2A24 | The entry of *Fahrer* copied last |
  | 0x2A28 | The entry of *Items* copied last |
  | 0x2A2C | The list whose slot the question page or the name page is for: 0 tuning, 1 *Fahrer*, 2 *Items* |
- **Stats** (1.12). The highscore entry of 50 cc, track 9, offset 0x7D0, marker `STA2`. See
  [Stats and achievements](#stats-and-achievements).

  *Standard* is saved as −125, one step below −50 % (1.14; up to 1.13 below −100 %).
- **Player name.** A highscore entry that the game never reaches: 50 cc, track 64, rank 5,
  offset 0x2F0C, with the marker `NAME` at 0x2F2C.
- **Best time of the day.** A highscore entry that the game never reaches: 50 cc, track 60,
  offset 0x2BAC. It holds the marker `DAY4` (up to 1.13 `DAYC`, for the old draw), the day (days since 1601, UTC) and the best time
  of that day (float, seconds). The patch only reads this entry since `week1.dat`. At + 10h (file offset 0x2BBC) is the choice for random challenges (1.14): the preset, the driver (255 = the
  player's own one) and `PC` in the upper 16 bits. At + 14h (file offset 0x2BC0) is `OFR3` while *Zufall* shows three offers. Any other value means
  all presets. From + 18h (file offset 0x2BC4) are the values of the challenge of two players: the marker `2PL1`, the points of both players, the player who starts (0 or 1) and
  each player's preset and driver, in the form of the choice for random challenges. Behind them are the chance of a Mix on *Zufall* (`CH_MIX_SAVE`)
  and the settings of two players (`TP_SET`): one byte each for *Auswahl* (1 = three offers), the chance of a Mix (0 to 4) and *Fallen*, then the marker 0x53.
  Behind them (0x2BE4) is the language (1.14): the two letters of its file as a word (`en` is 0x656E), then the marker `LG`. Without
  the marker, the game takes the language of Windows.
