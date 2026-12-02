# Changelog

Saves (`settings.dat`) keep their format through all versions; records and phantoms of earlier
versions stay.

## 1.13

### New

- Challenges: at the finish line the race shows the medal you won, big and in its colour
  (*Gold!!!*, *Silber!!!*, *Bronze!!!*), like *Gewinner!!!* in two-player races. Without a medal
  it shows nothing.

### Changed

- English texts: the two-player mode *Duell* is called *Duel*. The English game's own texts
  call it *Challenge*, the same name as the patch's challenges.

## 1.12

### New

- Menu: the main menu shows the button *Update auf … verfügbar* (update available) when the
  releases page has a newer version. The button opens that page in your browser.
  → [Good to know](docs/good-to-know.md#limits)
- Menu: the game asks GitHub for the newest version once at each start. The switch
  *Einstellungen → Nach Updates suchen* (check for updates) turns this off. The default is *An* (on).
- Challenges: *Speichern* (save) on the challenge page and on the result page saves a challenge
  with your best time and its phantom. There is no limit. → [Challenges](docs/challenges.md#saved-challenges)
- Challenges: *Gespeicherte* (saved ones) lists your saved challenges, newest first, and scrolls
  with ↑ and ↓. Enter on a challenge selects *Spielen* (play), and a second Enter starts it.
  *Löschen* (delete) removes it.
  → [Challenges](docs/challenges.md#saved-challenges)
- Challenges: *Seed eingeben* (enter seed) draws the random challenge of a seed. The challenge
  page shows the seed of a random challenge, so friends can drive the same one.
- Challenges: a random challenge has a best time and a phantom too, until you draw the next one.
- Challenges: *Gespeicherte* shows your best time beside each challenge, in the colour of its
  medal: gold, silver or bronze. → [Challenges](docs/challenges.md#saved-challenges)
- Menu: *Bestzeiten → Statistik* (stats) shows your race time, distance, top speed, best average,
  wins, mean place, championships, medals, daily streak, power-ups, your hits and crashes.
  → [Stats and achievements](docs/stats.md)
- Menu: *Statistik → Erfolge* lists 35 achievements, for example *Meister 250 cc*, *500 km/h*,
  *Eine Woche* and *Formel 1*. Select one to see how to earn it and how far you are. A line
  below the list, for example *9 von 35*, shows where you are in the list.
- Menu: after each race, the result shows a line with that race: your top speed, your average
  speed and your crashes. A race with computer karts adds your power-ups and hits.
  → [Stats and achievements](docs/stats.md#after-a-race)
- Achievements: 8 of them are for power-up hits, for example *Jeder kriegt was* (hit every other
  kart in one race) and *Entkommen* (a *Lenkrakete* explodes next to you and misses). A line at
  the bottom left of the race shows a new achievement.

### Changed

- Computer karts: *Tempo* above 100 % also raises their top speed, by 15 % at 200 %. In 250 cc
  they now reach about 250 km/h, you 220 km/h. → [Gegner](docs/opponents.md#tempo)
- Challenges: the challenge page has the buttons *Zufall*, *Täglich* and *Gespeicherte* side by
  side, and *Speichern* next to *Weiter*.
- Menu: the pages *Einstellungen* (settings), *Kart*, *Welt* and *Gegner* show the names on the
  left and the values on the right. The name of the selected line turns orange too.
- Challenges: with a silver or bronze medal, the result also shows the time of the next better
  medal. → [Challenges](docs/challenges.md)
- Challenges: the medals are harder. Gold needs 10 % less than the computer karts' time
  (was 5 %), silver their time (was 5 % more), bronze 12 % more (was 20 %). A best time keeps its
  run, but it can now show a lower medal. → [Challenges](docs/challenges.md#medals)
- Challenges and stats: the medal colours are stronger. Silver is blue-grey instead of almost
  white, gold is a darker metallic gold apart from the orange of a selected line, bronze is darker.
- Menu: on a button, ← and → move the selection like ↑ and ↓. This helps where buttons stand
  side by side, for example *Zufall*, *Täglich* and *Gespeicherte*. On a line with ◀ ▶, they
  still change the value.
- Menu: hold an arrow key to move on. After 0.4 seconds, the selection moves 10 times per second.
  On a line with ◀ ▶, the value changes the same way.
- Challenges: *Zufall* draws a seed from the whole range. Before, two draws in a row had seeds
  close together.
- Menu: the lists *Erfolge* and *Gespeicherte* work as if all entries were visible. ↑ on the
  first entry goes to *Zurück*, ↑ once more to the last entry. ↓ on *Zurück* goes to the first
  entry.
- Menu: *Einstellungen → Auflösung* (resolution) has the button *Wählen* (choose). While a change
  of *V1.1-Daten* waits for a restart, the line says *(Neustart)*.
- Menu: *Löschen* (delete) asks first, for a saved challenge and for a filled slot of *Eigene
  Vorlagen*. *Speichern* (save) on a filled slot asks too. *Abbrechen* (cancel) is preselected.
- Menu: with the data of the English game, *Einstellungen → V1.1-Daten* says *An (Spieldaten)*
  (on, game data) in grey and cannot be switched off. That data has the V1.1 tracks built in.
  → [Good to know](docs/good-to-know.md#limits)
- English texts: the buttons on the patch's pages say *Next* and *Back*. Before, they said
  *Weiter* and *Zurück*.
- Menu: the patch's buttons click like the game's own when you select them. Before, they made
  no sound.
- Challenges: a seed keeps its challenge in all later versions of the patch, also when new
  tuning values or tracks come. Your saved challenges keep theirs too.
  → [Challenges](docs/challenges.md#saved-challenges)
- Challenges: *Seed eingeben* takes only digits. A number that is no seed empties the field.

### For developers

- `settings.dat`: the marker `NOUP` at offset 0x2DA0 switches the update check off. The check
  runs in its own thread and uses the game's WinINet imports.
  → [How it works](docs/how-it-works.md#update-check)
- Challenges: the draw has a version (now 1). The 64 tuning sets are a fixed table in the
  patcher. `challenges.dat` keeps the version in bits 8 to 15 of the character field.
  → [How it works](docs/how-it-works.md#challenges)
- Challenges: the saved challenges are in `data\Phantom\challenges.dat`, 32 bytes each. The list
  is menu page 23h. The question before *Löschen* and before *Speichern* on a filled slot is
  page 26h.
- `settings.dat`: the stats are at offset 0x7D0 (50 cc, track 9), with the marker `STA2`. The
  stats page is menu page 24h, the achievements 25h. The patch section `.mod200` grew to 44 KB.
  → [How it works](docs/how-it-works.md#stats-and-achievements)
- Result overlay: the line with the race comes from a hook at 0x4233B5, the common end of
  page 0Eh. It is not shown in duels and two-player races. → [How it works](docs/how-it-works.md#stats-and-achievements)
- Power-ups: the patch notes who fired each power-up and hooks the five places where one hits a
  kart. → [How it works](docs/how-it-works.md#stats-and-achievements)
- Menu sounds: a hook in `SoundManager::Find` (0x488CB8) counts the menu's click and toggle
  sounds. When "menu select" takes a button and the page's input played neither, the patch plays
  `MENU_click`.

## 1.11

### New

- Menu: *Rennmodus → Herausforderung* (challenge) is a short time trial over one stretch of a
  track. The game draws the track, the stretch, your driver and hard tuning values. The kart is
  at least as fast as in 150 cc. → [Challenges](docs/challenges.md)
- Challenges: *Täglich* (daily) gives the same challenge to all players on one day. The page
  shows your best time of the day, and your best run of the day races with you as the phantom.
- Challenges: the race shows the metres to the finish, and the minimap shows the stretch in
  colour. The pause page shows the challenge: the date or the seed, the values, the track and
  your driver. The result shows your time and, in a daily challenge, your best time of the day,
  also at the top right during the race. No highscore list follows the result.
- Challenges: every challenge race gives you one power can. Choose the best place to fire it.
- Challenges: every challenge has a gold, silver and bronze time. The result shows the medal
  that you won. Your driver cheers only with a medal. → [Challenges](docs/challenges.md#medals)
- Challenges: your best time of the day has the colour of the medal that it reaches.
- Challenges: the medal times come from races of computer karts with every set of tuning values
  on every track. A challenge never gives a set that the computer karts drive badly on its track.
- Menu: the zip has the track data of the official V1.1 update (`data\mhk2-01.dat`). The switch
  *Einstellungen → V1.1-Daten* turns it on. It works after a restart of the game. The default
  is *Aus* (off). → [Good to know](docs/good-to-know.md#limits)

### Changed

- Pause page: *Lautstärke Musik* (music volume) and *Lautstärke Effekte* (effects volume) are
  one line each, with the value behind the name. This makes room for the lines of the challenge.
- Options menu: one white line for each setting, with the value behind the name. Two orange
  headings group them: *Ton und Bild* (sound and graphics) and *Spiel* (game).
- V1.1 data: the game uses a `data\mhk2-01.dat` that is already in your game folder only with the
  switch *V1.1-Daten* on. Did you play with the V1.1 update? Switch it on to keep the V1.1 data.

### Fixed

- Races: fewer sudden stops with nothing in sight on fast karts (issue #32). Where two road
  pieces meet, the side face of one piece hid under the road, and the kart's body caught on it.
- Races: a kart that misses the start line once, for example by flying over it, no longer stops
  the lap count for the rest of the race (issue #34). The next lap counts, with the time of both
  laps.
- Tuning class: a high *Haftung* (grip) is no longer slower after the start (issue #25). The
  extra grip lifted the front wheels. Now *Haftung* 400 % is faster than 100 % from the start
  on. The front wheels lift as much as with 100 %.
- Pause page: with *60-FPS-Fahrphysik* off, the top speed is now the one at 200 FPS. Before, it
  showed the top speed with the switch on, about 30 % too high.

### For developers

- Before each race, a pass removes from level.bsp the steep faces whose front the road covers
  (hook 0x408DBF, in front of the game's edge flags; the count goes to 0x885404). Source:
  `.claude/sandbox/tools/hide_faces.asm`.
- Lap count: at 0x43068E, `jne` became `jl`. A lap counts when the wrap counter car+230h has
  reached the expected value or passed it (before: only when equal).
- Drive force (hook 0x43FB71, in place of the call of AddForceAtPosition): in the tuning class
  with *Haftung* above 100 %, the force turns the kart as if it were cut at the traction of
  100 %. The push stays the same.
- New menu page 22h, texts 105 and 150 to 176, and the best time of the day in an unused
  highscore entry (offset 0x2BAC, marker `DAYC`). Details:
  [How it works](docs/how-it-works.md#challenges).
- The patch section `.mod200` has 36 KB now (24 KB before).
- The switch *V1.1-Daten*: marker `V11D` at `settings.dat` offset 0x2D9C, read from the file
  before the game mounts its data files (hook 0x46F7E7). New command
  `--v11-data on|off`. `make_release.py` takes the V1.1 `mhk2-01.dat` as its second argument.
- Options menu: the stock texts 211 to 220 changed, new texts 177 to 184. Texts 221 and 288 are
  no longer used.

## 1.10

### New

- Computer karts: a new page [*Gegner*](docs/opponents.md) sets the computer karts of every
  class. Open it with the button *Gegner* on the page *Meisterschaft wählen*. The button is there
  after you unlock the tuning class.
- Computer karts: *Verbesserte Gegner* (0 to 6) sets how many computer karts use a better
  driver. These karts follow the line and the speed of a player's time trials.
- Computer karts: an improved kart brakes and steers around a slow kart in front of it. In tests,
  pile-ups of 3 or more karts went from 30 to 12.
- Computer karts: a computer kart that makes no progress for 5 seconds goes back to the middle of
  the road. This holds in 200 cc, 250 cc and the tuning class. In 50 cc to 150 cc, it holds after
  you change a value on the page *Gegner*.
- Options: the switch [*Alles freigeschaltet*](docs/engine-classes.md#alles-freigeschaltet)
  opens every class, championship and track. Switch it off, and your own progress is back.
- Command: `--lock` locks 200 cc, 250 cc and the tuning class again. Records, phantoms and tuning
  values stay.

### Changed

- Computer karts: *Tempo* is now on the page *Gegner* and holds in every class. Its new first
  step *Standard* is the pace of the class. It is the default.
- Tuning class: *Tempo* is no longer a part of the presets. The line *Am Limit* does not count it.
  The preset *Hetzjagd* keeps its kart values. Set *Tempo* to 200 % yourself for its old
  behaviour.
- Menu: the page *Meisterschaft wählen* has two columns when it has the button *Gegner*. The
  picture is on the left, the four tracks are on the right.
- Pause page: in a race with computer karts, it shows the two values of the page *Gegner*.
- Version numbers: a test build between two releases is now called, for example, 1.10-pre8.
- Saves: a save from 1.9 or older starts with *Tempo* at *Standard* and *Verbesserte Gegner* at 0.
  The old *Tempo* of the tuning class is not taken over.
- Docs: the documents have a new structure. Pages for players, the numbers in a section
  *Details*, and two pages for developers.

### For developers

- New markers in `settings.dat`: `NEWG` (*Verbesserte Gegner*), `STDG` (the two values of
  *Gegner* hold for every class) and `FREI` (*Alles freigeschaltet*). 1.10 no longer reads the
  1.9 table `OPPS`. See [How it works](docs/how-it-works.md#save-file).
- A hook on the championship page adds the button *Gegner* and moves the rows into two columns.

## 1.9

- The tuning class is unlocked by winning Meisterschaft 2 in 250 cc; until then it is not shown
  in the class menu. (Up to 1.8 it was always open; on such a save it is hidden again until that
  win, or use `--unlock-tuning`.)
- Faster computer karts: in 200 cc they lose half of the game's handicap, in 250 cc all of it
  (full throttle all the time, like you).
- Tuning class: a third page *Gegner* with *Tempo* (−100 to 200 %): how fast the computer karts
  drive, from walking pace through 150 cc (0 %) to full throttle (100 %); above that they get
  more engine power than you. Part of the presets: the class copies have their class's pace,
  own slots keep it.
- Computer karts fire their power-ups as often at 200 FPS as at 60 FPS (the stock game counted
  the chance per frame, so at 200 FPS they fired nearly twice as many and stood frozen after
  hits far more often).
- Tuning page: each group's values (*Kart*, *Welt*, *Gegner*) now sit under its button.
- The detail pages explain the selected row; warnings only show on the pages that hold one of
  their values.
- `--unlock` also opens Meisterschaft 2 and tracks 5–8 in 50 cc to 250 cc; new
  `--unlock-tuning` opens the tuning class as well.
- The name page shows the name typed last (also after a championship); an empty name takes it.
- The main menu shows the patch version. Releases have two digits; builds in between a third one
  that counts the changes since the last release.
- The release zips contain `tools\patch_200cc.py`, so the commands work straight from the
  game folder.
- Tuning class: the *Am Limit* line replaces the three yellow warnings. Every value gives
  challenge and risk points; the line says whether the values are extreme but still race well
  (green), close to the limit (bright green), too risky (orange) or neither (grey). The risk
  points are a fit to about 1250 races of the computer karts.
- Tuning class: a *Top speed* line on every tuning page and on the pause page, in km/h, for the
  character chosen last (fitted to about 420 runs on an endless straight; most sets within 5 %).
- Presets: *Rakete*, *Formel 1*, *Rallye*, *Glatteis*, *Schwergewicht* and *Wahnsinn* have new
  values that race better; *Dragster* is gone; new are *Bremsversagen*, *Federleicht*,
  *Hetzjagd* and *Mondrakete*. Own slots stay, and a saved "last preset" is moved along.
- The pause page shows what the race runs with: class, the 60 FPS switch, in the tuning class
  the preset and all values, and the top speed.
- The race shows the kart's speed in km/h below lap and position (for each player in the
  two-player game).

## 1.8 – first public release

- The tuning page lists all values under the *Vorlage* row, grouped *Kart* and *Welt*; the page
  of own presets shows a slot's values the same way.
- English menu texts as a second download (`--lang en` in the patcher). The exe is the same.

## 1.7

- The tuning page leads to two pages: *Kart* (the seven kart values) and *Welt* (gravity,
  25–300 %).
- New presets *Mondfahrt* (25 % gravity) and *Jupiter* (250 %); own presets store the gravity too.
  Saves from 1.6 are converted once.
- A yellow warning on the tuning pages for three combinations that leave the computer karts
  stuck.

## 1.6

- Own presets for the tuning class: eight slots with *Laden*, *Speichern*, *Umbenennen*,
  *Löschen*; filled slots also appear in the *Vorlage* row.

## 1.5

- *Vorlage* row on the tuning page: copies one of the five classes or nine ready-made presets
  into the values.

## 1.4

- 200 cc and 250 cc pull harder (thrust and traction 1.5 and 2 times); gearing 1.468 / 1.545
  keeps the top speeds of 150 cc with the siren and with the power can.
- Sixth class *Tuning* with seven kart values, its own records and phantoms, always open.
- Downforce limits for the tuning class, so extreme values no longer throw karts off the track.

## 1.3

- 200 cc at factor 1.52 and a new class 250 cc at 1.64, unlocked by winning championship 2 in
  200 cc.

## 1.2

- Own phantom karts without a helper program: the game races against runs from the same PC,
  replaces the phantom when it is beaten, and writes the data version and the player name into
  new phantom files.

## 1.0 – 1.1

- 200 cc class (factor 1.5), unlocked by winning championship 2 in 150 cc.
- Switch *60-FPS-Fahrphysik* in the options: the kart drives at any frame rate as it does at
  60 FPS.
