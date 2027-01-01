# Changelog

Saves (`settings.dat`) keep their format through all versions; records and phantoms of earlier
versions stay.

## 2.0

### New

- **Tracks:** a new page *Strecken-Varianten* behind the tab *Strecke* (*Meisterschaft wählen → Erweitert*). In a
  championship, each of the eight tracks can be driven the other way, mirrored, or both, or have hills from half
  to three times as high. Reversed tracks have ramps where the road has a step. ([#29](https://github.com/Markimk13/mhk2-experiments/issues/29), [#31](https://github.com/Markimk13/mhk2-experiments/issues/31))
  → [Track variants](docs/tracks.md)
- **Tracks:** the game reads your own track files from the folder `data\tracks`. A file changes one of the
  eight tracks: direction, mirror, height, gravity, hills, ramps, item boxes, objects, light and fog.
  ([#28](https://github.com/Markimk13/mhk2-experiments/issues/28), [#31](https://github.com/Markimk13/mhk2-experiments/issues/31)) → [Track variants](docs/tracks.md#the-track-editor)
- **Track editor:** the page `tools\track_editor.html` shows the landscape of every track in your browser and
  makes these files. It reads the game data on your PC and sends nothing anywhere. ([#28](https://github.com/Markimk13/mhk2-experiments/issues/28))
  → [Track editor](docs/tracks.md#the-track-editor)

## 1.14

### New

- **Computer karts:** a new row *Computer-Karts* on the page *Gegner* sets how many computer
  karts race with you: from 1 to 49 (the game has 6), with two players from 1 to 48, or
  *Zufall*: a new number for every race, kept for all races of a championship. Beyond the
  game's six, copies of the computer karts join in, with the names *Hank 2*, *Schneemann 2* and
  so on. Item boxes give the back of a large or small field the same items as the last places of
  a race with 7 karts. ([#16](https://github.com/Markimk13/mhk2-experiments/issues/16))
  → [Opponents](docs/opponents.md#computer-karts)
- **Championship:** with more karts, the championship counts every kart. You start last in the
  first race, and from the second race on the grid follows the standings. The result pages show
  you and 6 computer karts at a time; ← and →, or a click on the orange arrows beside the page number, turn the pages
  while the selection stays on *Weiter*. Your row is green. ([#16](https://github.com/Markimk13/mhk2-experiments/issues/16))
- **Championship:** with more karts, more places get points: up to 11 karts the first 6 places
  (10 to 1, as in the game), from 12 karts the first 11 (15 to 1), from 24 karts the first 16
  (20 to 1), and with 50 karts the first 21 (25 to 1).
  ([#16](https://github.com/Markimk13/mhk2-experiments/issues/16))
- **Championship:** a new row *Startplatz* on the page *Gegner*. With *ganz hinten*, you start
  every race of a championship from the last place, even when you lead the standings, and have
  to overtake the whole field again. The default *nach Wertung* keeps the game's grid.
  ([#16](https://github.com/Markimk13/mhk2-experiments/issues/16))
- **Computer karts:** a new row *Abkürzungen* (shortcuts) on the page *Gegner*. With *Auch Gegner*, the
  computer karts take the shortcuts of all eight tracks too, each one as often as it works for them.
  In the last two laps, the leaders are more careful. Karts that are too large or too small for a
  shortcut stay on the road.
  With the default *Nur Du*, they stay on the road as in the game. ([#47](https://github.com/Markimk13/mhk2-experiments/issues/47))
  → [Opponents](docs/opponents.md#shortcuts)
- **Computer karts:** each driver can have its own *Tempo* and drive improved or not. Switch
  on the new row *Pro Fahrer* on the page *Gegner* with →, then set the values on the new page
  *Fahrer* (Enter on the row). Copies of a driver drive with its
  values. With *Pro Fahrer* on, the rows *Tempo*, *Verbesserte Fahrer* and *Größe* of *Gegner* are hidden;
  with it off (the default) they count for all.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41))
- **Computer karts:** the page *Fahrer* has a new column *An*. With *Pro Fahrer* on, the
  computer karts have only the drivers that are on, your own driver too; copies of them
  fill the rest of the grid, such as four karts each of *Moorfrosch*, *Schneemann* and *Hank*
  in a race of 13. At least one driver stays on. By default all are on: a race of 7 karts
  then has the 6 other drivers as before, and from the 8th kart on your driver joins in
  as *Moorhuhn 2*. With *Pro Fahrer* off, nothing changes.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41))
- **Computer karts:** *Pro Fahrer* has a list of presets (button *Alle Vorlagen*), built like the tuning page:
  *Standard* (as in the game), *Gleich schnell*, *Rivale*, *Umgekehrt*, *Profis* (*Tempo*),
  *Riesen*, *Zwerge*, *David gegen Goliath*, *Goliath*, *Rempler* (sizes), *Schneemänner*, *Chaos*, *Halb und halb*,
  *Hühner-Duell* and *Maus und Elefant*. Every preset except *Standard* and *Halb und halb* drives with *Verbessert* on for all drivers. Enter chooses one, and
  *Bearbeiten* shows its values. You can save 8 presets of your own there, with names, as in the
  tuning class. The row and the line under *Erweitert* show the preset, such as
  *Gegner: Karts 20, Profis*.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41)) → [Opponents](docs/opponents.md#per-driver)
- **Computer karts:** the preset *Gleich schnell* of *Fahrer* sets the *Tempo* of each
  driver at the start of every race, for the class or the tuning values of that race. Each
  driver gets the *Tempo* that brings its top speed to that of the fastest one. In 50 to
  200 cc and in most tuning presets the top speeds are then within 1 %. In 250 cc the light karts
  reach the speed wall first, so they stay up to 6 % apart. While *Gleich schnell* is chosen, the
  column *Tempo* shows *Auto*. ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41))
- **Computer karts:** the page *Fahrer* has a new column *Größe* (25 to 400 %) and a row *Du*
  for your own kart. A kart of another size is bigger or smaller in everything: its look, its
  wheels and springs, the box with which it hits walls and other karts, its weight, its shadow,
  and the shield and siren light on it. It sits on the road at every size and is as quick as a
  kart of normal size; a big kart is heavier and pushes small ones aside. Every size steers like
  a kart of normal size. Items hit a big kart from a little farther away and a small one only
  from a little closer, and item boxes are taken at a distance that fits the kart; computer karts steer round
  a big kart from farther away. Big karts stand farther apart at the start. The camera behind a bigger kart moves back and up with its size,
  so your kart fills as much of the picture as at 100 %; behind a smaller kart it comes down
  less, so you still see the road ahead. When a wall or a crash brings the camera close, it goes
  back as quickly as at 100 %. Above 200 %, it comes only as close as the wall needs. The size counts in
  championships with *Pro Fahrer* on, and a size other than 100 % gives the championship its own
  highscore lists.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41), [#19](https://github.com/Markimk13/mhk2-experiments/issues/19))
  → [Opponents](docs/opponents.md#per-driver)
- **Computer karts:** a new row *Größe* on the page *Gegner* sets one size for all karts, yours too, from
  25 to 400 %. It is there while *Pro Fahrer* is off, and other sizes than 100 % go into the highscore
  lists of own settings. ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41))
  → [Opponents](docs/opponents.md#size)
- **Computer karts:** the page *Fahrer* has a new column *Stärke* (25 to 400 %), also for your own
  kart: a strong kart pushes others away in a crash and drives as fast as before. The default *wie
  Größe* keeps the weight that comes with the size. 100 is the weight of the driver's kart in the original game.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41))
- **Highscores:** a championship with your own *Gegner* settings gets its own highscore lists,
  one per class and championship, such as *250 cc: eigene Einstellungen* in the highscore
  browser (after the six classes). Own settings are any number of computer karts other than 6, a
  *Tempo* other than *Standard* or a *Größe* other than 100 % (with *Pro Fahrer* off), with *Pro Fahrer* on a driver with its own *Tempo*, *Größe* or
  *Stärke* or switched off, values on the tab *Strecke* other than the game's, and *Items* other than the game's. *Startplatz*,
  *Abkürzungen* and *Verbesserte Fahrer* still count as the game's race, so those results go into the usual lists, as do all records you
  already have.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41))
- **Championship:** the result pages name the tuning preset next to the class, such as *Tuning:
  Rakete*, or the name of your own preset. When you changed values, they name the preset you started from: *Tuning: Rakete
  (geändert)*.
  Before, they showed only *Tuning*. A championship with your own *Gegner* settings shows
  *eigene Einstellungen* there too, such as *250 cc, eigene Einstellungen*.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41))
- **Achievements:** when the line of a new achievement shows in a race, your driver shouts,
  with the voice it has in the race. Several achievements at once give one shout, and each later
  line its own. The game's win cheers have no sound in the game data, so the shout takes their
  place. The trophy page of a championship stays quiet, because the menu has no voices.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41))
- **Achievements:** three new ones for the settings of *Gegner*, at the end of the list: *Hundert gegen 49* (100 points in a 250 cc championship against 49 computer karts, the
  other settings as in the game), *Profis* (win a 250 cc race against 49 computer karts with
  the preset *Profis* of *Fahrer*) and *David gegen Goliath* (win a championship race with your kart at
  50 % against at least 6 computer karts that are all at 200 %). Like *Kopf an Kopf*,
  they show as *?* until the settings that they need are open.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41))
- **Achievements:** five new ones for challenges and time trials (44 in all): *Goldsammler* (gold in all 48 levels), *Alle Level geschafft* (a medal in all of them), *Goldener
  Monat* (gold in all 24 levels of one month), *Alle am Steuer* (a time trial with each of the 7 drivers on the same track, in the
  same class) and *Gut gemixt* (challenges with 10 different *Mix* presets). For the first four, your earlier times and medals
  count. ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Stats](docs/stats.md#the-achievements)
- **Items:** a new page *Items*, a tab of the page *Erweitert*, sets
  the items of your championships: how soon an item box comes back (*Neue Box*, 1 s to 5 s, the
  game has 3 s) and how often an item is a special one, three times as large, long or far
  (*Spezial-Items*: while you hold one, its icon is large and gold; your own special item
  cannot hit you in its first 1.5 s).
  A *Wurfloch* of any size swallows a kart
  once the kart's centre is on its black disc, and one dropped behind lands outside its own disc.
  The whole disc is drawn at every size, uphill and downhill too, and no longer on fences and walls
  in it. A kart that jumps over the hole or drives far below it does not fall in.
  A large *Fakebox*, *X-Feld* or *Glibberkugel* hits a kart as soon as it touches what you see, at the corners
  of the turning *Fakebox* too and at every kart size, and one dropped behind lands out of its own reach. A slow *Glibberkugel* or *Wurfloch* of your own
  (*Reichweite* below 100 %) does not hit you in its first 1.5 s either.
  With *Pro Item* on,
  each item gets its own share and strengths (*Größe*, *Dauer*, *Schub*,
  *Treffer*, *Reichweite*, *Tempo* of the *Lenkrakete*, and *Liegezeit*: how long a placed *Wurfloch*, *Fakebox*
  or *X-Feld* stays before it goes away), from 20 presets or 8 of your own, saved with names as in the
  tuning class: a grid with the share of each item and a button for its strengths, and *Alle Items* for
  all of them at once. *Dauer* is in seconds, such as 8 s for the *Blaulicht* as in the game, and
  in % for *Alle Items*. With more *Reichweite*, the *Lenkrakete* is larger too, and hits from as far as you see it.
  A slow *Lenkrakete* (*Tempo* below 100 %) is never slower than the karts.
  With *Treffer* above 100 %, a hit kart sits burned on the road for longer,
  or stays away for longer in the *Wurfloch*. Below 100 %, the *Wurfloch*'s sound comes sooner too,
  while the kart still falls. The page says how long 100 % is. When a kart falls into the water during a hit, or an
  item hits it during the fall, the longer time counts. The line under the
  button and the pause page of a championship show changed settings, such as *Neue Box 1 s, Starke Items*.
  The settings count in championships, and values other than the game's put the result into the
  lists of own settings.
  ([#43](https://github.com/Markimk13/mhk2-experiments/issues/43)) → [Items](docs/items.md)
- **Items:** three new rows on the page *Items* change all items at once, from 0 to 400 %: *Größe* (*Glibberkugel*,
  *Wurfloch*, *Fakebox*, *X-Feld*), *Treffer* (how long a hit stops a kart) and *Dauer* (*Blaulicht*, *Schutzschild*,
  *Turbodose*). They are there while *Pro Item* is off, and other values than 100 % go into the highscore lists of own
  settings. ([#43](https://github.com/Markimk13/mhk2-experiments/issues/43))
  → [Items](docs/items.md#size-hit-and-time)
- **Items:** with *Pro Item*, each item can have up to five variants, and chance decides which one a kart
  gets. Each variant is a row with a name that you can change, its icon in the race (nine looks), its share and its
  strengths (up to 1200 %). Every item starts with *Normal* and *Spezial*, three times as strong; the variants
  open as the last step of the walkthrough.
  ([#43](https://github.com/Markimk13/mhk2-experiments/issues/43),
  [#41](https://github.com/Markimk13/mhk2-experiments/issues/41)) → [Items](docs/items.md#variants)
- **Items:** each variant has an *Anzahl* (number) from 1 to 5: how many times a kart can use the item from one box. Each
  press uses one, and the icon in the race shows how many are left. The lap, the position and the speed stand a little
  further right in every race, clear of a large icon. The small, the normal and the large icon have the same middle, so nothing jumps to the side. A new box replaces the rest. The computer karts use
  them one after the other. Six presets of *Pro Item* use it, and the new preset *Dreierpack* gives every item of the game
  three times. ([#43](https://github.com/Markimk13/mhk2-experiments/issues/43)) → [Items](docs/items.md#several-uses)
- **Items:** the list of *Pro Item* has a column *Fallen* with presets that give only *Wurfloch*,
  *Fakebox* and *X-Feld*, such as *Große Fallen* (four times as large) and *Fallen-Chaos* (twice as large, hits half as
  long, 70 % special items). *Lang gestoppt* (a hit stops a kart twice as long) and *Kurz gestoppt* (half as long) give
  all five items that stop a kart. ([#43](https://github.com/Markimk13/mhk2-experiments/issues/43)) → [Items](docs/items.md#per-item)
- **Items:** eight presets of *Pro Item* use the variants: *Wundertüte* (each item weak, normal or strong), *Jackpot* (one
  item in ten is four times as strong), *Turbo-Lotto* (only *Blaulicht* and *Turbodose* in four strengths),
  *Fallen-Mix* (small and large traps), *Raketenhagel* (mostly *Lenkraketen*), *Glibberschlacht* (only *Glibberkugeln*),
  *Nur Löcher* (*Wurflöcher* in five sizes) and *Klein, aber oho* (small items stop a kart for long, large ones only briefly). They are on the list once the variants are open. ([#43](https://github.com/Markimk13/mhk2-experiments/issues/43)) → [Items](docs/items.md#per-item)
- **Walkthrough:** the new settings of a championship open step by step: first all of *Gegner*, then
  *Items*. Each championship that you win with a setting of the last step opens the next ones, and
  a page explains them. The page *Meisterschaft wählen* shows the next goal. Saves with the tuning
  class open keep everything open, and *Alles freigeschaltet* skips the walkthrough. A map shows
  what opens when. → [Unlocking](docs/unlocking.md)
- **Tuning class:** it starts with five presets in one list, *300 cc* already chosen, and a sentence
  about each. A championship that you win there with a preset opens all built-in presets, and
  *Bearbeiten* with *Übersetzung* and *Motorkraft*. The next win, with one of these two changed,
  opens the other seven values and the own presets.
  → [Unlocking](docs/unlocking.md)
- **Tuning class:** the page of *Bearbeiten* has its buttons in two lines. With a built-in preset, *Kopie
  speichern* and *Zurück* are left and right, and *Zurücksetzen* is in the middle below them. With an own
  preset, *Umbenennen* and *Löschen* join them. The pages of *Fahrer* and *Items* look the same.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41)) → [Tuning class](docs/tuning-class.md#where-to-find-it)
- **Championship:** the row *Runden* on the tab *Strecke* of *Erweitert* sets how many laps each race of a championship has,
  from 1 to 5. The default is 3, as in the game. Achievements for a won race count with any number of laps, only *Aufholjagd* needs at least 2 and *Erzfeind* (arch enemy) at least 3.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41)) → [Advanced](docs/advanced.md#the-tab-track)
- **Championship:** the row *Schwerkraft* on the tab *Strecke* of *Erweitert* sets the gravity of all races of a championship, in every
  class, from 25 to 300 %. With *Standard*, the tuning class keeps the gravity of its preset. Time trials and challenges do not change.
  ([#20](https://github.com/Markimk13/mhk2-experiments/issues/20)) → [Advanced](docs/advanced.md#the-tab-track)
- **Championship:** three more rows of the tab *Strecke* set how long a kart waits until it is back on the road:
  *Wasser / Abgrund* after a fall, *Streckenrand* at the border of the track, and *Reset-Taste* after your own
  reset key. Each goes up to 10 s, in every class. ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41)) → [Advanced](docs/advanced.md#the-tab-track)
- **Championship:** a new page *Erweitert*, with its button on the championship page, has the settings
  of your championship on four tabs: *Gegner*, *Items*, *Strecke* and, in the tuning class, *Tuning*. ← and → switch the
  tab, and *Q* and *E* do so from everywhere on the page. On the row *Vorlage*, *Pro Fahrer* or *Pro Item*, ← and → choose a preset at once, and Enter opens its
  values. Changed values stay in the row when you move on. The lines
  under the button show the settings that you changed and then the preset, such as *Gegner: Karts 20,
  Riesen*. *Gegner*, *Items* and *Strecke* have a line only when you changed something there. Without a change,
  the text is *Keine eigenen Einstellungen*. When your changes do not count for the highscore lists of own settings, such as
  only *Startplatz*, a grey line says *Zählt in den Bestenlisten als Standard*. The pause page of a championship shows
  the same lines without the grey one. The tab says what its preset does. For your own presets, it lists what differs from the
  game, the largest change first: *Ohne Hank; Pumpkin: Größe 200 %, Tempo 150 %*. For changed values, the
  row names the preset you started from, such as *Riesen (geändert)*, and the text lists only your changes. The lines under the button and
  on the pause page use the same name.
  On each tab, *Zufall* draws the settings that you see there, such as the preset and the number of computer karts,
  and *Standardwerte* goes back to the original game. If values that you did not save would be lost, the game asks first.
  → [Advanced](docs/advanced.md)
- **Championship:** a setting that its tab hides has no effect. *Pro Fahrer* hides *Tempo* and *Verbesserte Fahrer*, and
  *Pro Item* hides *Spezial-Items*, *Größe*, *Treffer* and *Dauer*. A hidden *Tempo* no longer puts a championship into the lists of own settings, and it
  no longer blocks *Hundert gegen 49*. The value is back when you see the row again. Entries that you already have stay in
  their lists. ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41)) → [Advanced](docs/advanced.md#where-to-find-it)
- **Menu:** two keys work on every page with settings. *R* gives the selected row or cell a random value,
  and *Entf* (Delete) gives it its default. On a tab or a button, they act like *Zufall* and *Standardwerte*.
  A small line under the title says what the keys do for the selected item, and whether *Entf* brings back
  the game's value (*Standard*), that of the preset (*wie Vorlage*) or the one you saved (*wie gespeichert*).
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41)) → [Advanced](docs/advanced.md#the-keys-r-and-delete)
- **Presets:** the button *Zufall* picks a preset at random in the three lists of presets: the
  tuning page, *Fahrer* and *Items*. The list
  jumps right to the preset drawn, which is then your choice as if you had picked it, so you see
  it before the race. It draws among the built-in presets, never the one you have now. Select
  *Zufall* again for another one. ([#43](https://github.com/Markimk13/mhk2-experiments/issues/43))
- **Main menu and loading screens:** the logo has the word *Experiments* under its 2, at the same
  slant as the lower edge of the 2. The logo of the other menu pages stays as it was.
- **Settings:** the new row *Sprache* sets the language of the whole game at once: German, English, Spanish, French,
  Italian, Swedish or Japanese. Japanese is in kana only, without kanji and with spaces between the words, so it is good for learning.
  There is one zip for all languages, and you can add one with a text file of your own. No native speaker has read
  the last five yet, so corrections are welcome. ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Languages](docs/translating.md)
- **Screenshots:** *F12* saves a picture of the game in the menus, in a race and on the pause page. The picture
  is a PNG file in the new folder `screenshots` in the game folder.
  → [Good to know](docs/good-to-know.md#limits)

### Changed

- **Menu:** own presets of *Tuning*, *Fahrer* and *Items* save themselves when you leave their
  edit page. *Zurücksetzen* takes back the changes until then, without a question. *Kopie speichern*
  (before: *Speichern*) saves the values as a new own preset. With changes in an own preset, *Zurück* is called *Speichern*. Only *Löschen* still
  asks. → [Tuning class](docs/tuning-class.md#own-presets)
- **Menu:** two presets of one list cannot have the same name any more. The name page says *Diesen Namen gibt es schon* and stays
  open. ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41), [#43](https://github.com/Markimk13/mhk2-experiments/issues/43))
  → [Tuning class](docs/tuning-class.md#own-presets)
- **Menu:** after you choose a preset on *Fahrer* or *Items*, the cursor is on *Bearbeiten*, so
  Enter opens its values. On the tuning page this is so when you come from *Erweitert*; before the
  character choice it stays on *Weiter*.
- **Menu:** in the tables (*Fahrer*, *Items*, the variants of an item), the arrow keys now move
  from cell to cell in all four directions. Enter opens a cell (◀ ▶), ← and → change its value, and
  Enter or Esc closes it. *Ja* and *Nein* change at once with Enter. Before, ← and → changed the
  value, and only ↑ and ↓ moved, down one column after the other. The mouse works as before.
  From the values, ↓ always leads to *Zurück*, whatever the column. In the lists of presets, it always
  leads to *Bearbeiten*.
  → [Opponents](docs/opponents.md#per-driver)
- **Menu:** the column *Eigene* of the lists of presets is on the right now, behind the built-in presets.
- **Menu:** with buttons in two rows, ← and → stay in the row, and ↑ and ↓ switch to the other one.
  From a button alone in its row, ← goes to the first button of the other row and → to the last one.
- **Menu:** Enter leads on. On a row with arrows, such as *Fahrer*, *Vorlage*, the choice of the levels or a volume, Enter goes to the next row.
  From the last one it goes to *Weiter*, or to *Zurück* where there is no *Weiter*. Rows on which Enter does something, such as a switch, stay as they were.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45))
- **Menu:** the rows of the driver, the track, the preset and the language go round: behind the last entry comes the first one. On *Erweitert*, *Aus* is
  part of the round. Rows with an order, such as classes, levels, numbers and percent values, stop at their ends.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45))
- **Menu:** values change faster on the pages *Tuning*, *Gegner* and *Items*. Hold ← or → for more
  than a second to speed up. Page Up and Page Down change a value by 5 steps, Home and End go to its
  first and last value. → [Tuning class](docs/tuning-class.md#where-to-find-it)
- **Menu:** the German texts write seconds with a point too (*2.5 s*), as all other numbers of the
  patch. Before, it was a comma, which also separates the settings in a line.
  The explanations of the tuning values say *Fahrer* now, not *Figur*, as the challenges do.
- **Challenges:** the challenge page has tabs at the top: *Level*, *Täglich* (daily), *Zufall*
  (random) and *Gespeicherte* (saved list). ← and →, or *Q* and *E*, switch to the next tab, and a click on a tab works too. *Zufall* draws a new
  challenge each time you choose it. On the open tab, Enter goes down like ↓. The saved challenges are the last tab, not a page of their own. *Zurück* goes back to *Rennmodus* from every
  tab. ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35))
  → [Challenges](docs/challenges.md#how-to-use-it)
- **Challenges:** the lists of the levels and of the saved challenges show 8 rows at a time: levels 1.1-1.8, 2.1-2.8 and so on, saved ones 1-8, 9-16 and so on. ← and → go to the next 8 and stay in
  the same row, as the arrows of *2.1-2.8 (2 von 6)* above the list show. The arrows are orange while ← and → work on them. The chosen row is orange, with its track and preset, and green while you are elsewhere on the page.
  ↑ on the first row that you see and ↓ on the last one leave the list, in every group.
  Above the list are your gold, silver and bronze medals, and above them the preset and the driver.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#levels)
- **Challenges:** *Gespeicherte* shows each seed once, and you can choose every preset for it. Each preset keeps its own best time and phantom. A race with
  another preset is kept without saving again. ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#saved-challenges)
- **Challenges:** each row of *Gespeicherte* shows the preset that you drove best: gold, silver, bronze, then a time without a medal. The row *Vorlage*
  (preset) starts with the presets that you drove, in the same order. When you go to another challenge, its best preset is chosen again.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#saved-challenges)
- **Presets per item and per driver:** the lists of the presets have the titles *Vorlagen pro Item* and *Vorlagen pro Fahrer* now.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45))
- **Challenges:** the saved challenges have numbers, *Nr. 1* (no. 1) is the oldest one. The pause page shows the number too, and for a saved
  level both names. A saved daily one shows its date behind the preset: *200 cc (24.12.26)*. ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#saved-challenges)
- **Challenges:** all tabs and the page of two players have the same things in the same places: preset, driver, seed or date, tuning values,
  medals, best time, pictures and buttons. *Seed eingeben* is on every tab now, and *Weiter* replaces *Spielen* on *Gespeicherte*.
  ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35), [#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#challenges-with-friends)
- **Challenges:** all tabs show a picture of the track on the left and of the driver on the right. The tuning
  values stand between them in three shorter grey lines. The seed or the date is above the picture of the track.
  ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35)) → [Challenges](docs/challenges.md#how-to-use-it)
- **Challenges:** the top right of the race shows the time of the next medal between *Zeit* (time) and *Bestzeit* (best
  time): bronze, silver or gold, until you have gold. It replaces *Runde* (lap), which always had the same time as *Zeit*.
  ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35)) → [Challenges](docs/challenges.md#the-race)
- **Challenges:** a seed has exactly six digits now, in two blocks: *341 720*. The first digit is the track
  (1 to 8). All 800 000 seeds give different stretches. You can type the space or leave it out. Old
  seeds do not work any more. The list of saved challenges starts empty, and today's best time is gone once.
  ([#44](https://github.com/Markimk13/mhk2-experiments/issues/44)) → [Challenges](docs/challenges.md#challenges-with-friends)
- **Challenges:** on *Zufall* (random) you choose the driver and one of the 20 presets. *Maximale Energie* has no medals. The seed gives only
  the stretch. Your best time counts for the seed and the preset, with every driver, and the phantom shows who drove it.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#preset-and-driver)
- **Challenges:** the last entry of *Vorlage* (preset) on *Zufall* is a *Mix*: one of 64 sets of values, *Mix 1* to *Mix 64*, with medals. *R* gives
  another one at random. *Täglich* (daily) shows these names too, on the days without a preset.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#mix)
- **Challenges:** with the new row *Auswahl* (choice) on *Zufall*, you can choose from *Drei Angebote* (three offers): three random
  presets, drawn anew with each stretch. *Mix-Chance* (0 to 100 %) sets how often a *Mix* is among them.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#three-offers)
- **Challenges:** *Zufall* knows a seed of an open level, a level of the month or a saved challenge: it shows the name and your best time, also when
  you drove it with another preset. ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#a-seed-that-you-know)
- **Challenges:** a preset or driver that you cannot change is grey.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#preset-and-driver)
- **Challenges:** *Täglich* has one of the presets every other day, and a *Mix* on the other days. Its driver
  is still the same for everybody.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#medals)
- **Challenges:** the medals of *Täglich* (daily) give five drivers more time: *Kröt* 3.8 %, *Moorfrosch* 2.9 %, *Lesshuhn*,
  *Pumpkin* and *Schneemann* about 1.8 %. No medal became harder, and your times of earlier days can have a better medal now.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#medals)
- **Challenges:** challenges with a preset have medals too, with their own times for each preset and track. No gold time is faster
  than a run at full speed with one *Powerdose* (power can). *Täglich* skips presets that do not work on its
  track, and the Schneemann on *Sumpf* (swamp).
  ([#44](https://github.com/Markimk13/mhk2-experiments/issues/44), [#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#medals)
- **Challenges:** on *Ägypten* (Egypt), the medal times of stretches with the way into the cave are about 1 to 1.5 s faster for most tuning values, because
  the improved computer karts are faster there. *Level 3.4* now needs 24.40 s for gold (before 25.78 s), *Level 5.4* 23.11 s (before 24.04 s).
  ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35)) → [Challenges](docs/challenges.md#medals)
- **Challenges:** they open step by step now. Win *Meisterschaft 2* in 150 cc to open *Level* and *2 Spieler*. Later levels open *Täglich*,
  *Gespeicherte*, *Zufall*, *Seed eingeben* and the levels of the month. Your medals and saved challenges stay, and *Alles freigeschaltet* opens everything.
  ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35), [#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Unlocking](docs/unlocking.md#challenges)
- **Challenges:** about one stretch in seven is short now: from 450 m on, on *Fabrik* (Factory) from 350 m on. The seeds of these stretches, among them 7 levels
  (*1.7, 2.3, 2.8, 3.7, 4.2, 6.1* and *6.6*), lose their best times and phantoms, because they are other stretches now. All other times stay.
  ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35), [#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#the-race)
- **Challenges:** the new first tab *Level* has 48 fixed challenges in 6 groups, *Level 1.1* to *Level 6.8*: the group, then the track. They get harder and faster, from
  *150 cc* to *Wahnsinn* (madness), and every group has each track once. At least bronze opens the next level. *Alles freigeschaltet* (everything unlocked) opens all of
  them. A locked level says which level needs bronze first. The driver is your choice.
  ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35), [#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#levels)
- **Challenges:** each group of 8 levels and each month has its own symbol and colour, for example a flask for 2.1-2.8 and a snowflake for January. You see them on the choice of the list
  and at the start of the race. ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#levels)
- **Challenges:** the tab *Level* also has 24 *levels of the month*: the same for all players, new ones every month. They open with *Level 6.1*.
  Each has a fixed preset, as the other levels do. The levels of the month before stay open too, in their own list (*Vormonat 11/2026*).
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#levels-of-the-month)
- **Challenges:** *Täglich* (daily) lists the challenges of this week, Monday to Sunday, with your times and their sum. You can drive a missed day until the
  week ends, and look at *Letzte Woche* (last week). The daily streak, *Goldene Tage* and *Eine Woche* only count a race on the day itself.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#the-week)
- **Achievements:** *Eine Woche* (one week) needs every daily challenge of one week, Monday to Sunday, each on its own day. If you have it, you keep it.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Stats](docs/stats.md#the-achievements)
- **Race mode:** *Rennmodus* (race mode) has two tabs at the top: *1 Spieler* and *2 Spieler* (1 or 2 players). The page shows only the
  buttons of the open tab. ← and →, *Q* and *E* or a click switch the tab. *Zurück* is right below these buttons now.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#where-to-find-it)
- **Challenges:** with *2 Spieler*, *Herausforderung* (challenge) is for two players on one PC, one after the other. Each has 1:30 minutes in one
  go for the same stretch, and the best time wins a point, which stays in the save. A tie gives nobody a point. The round ends as soon as the second player beats the first one.
  A turn that has begun always counts, also when you leave the race or close the game.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#two-players)
- **Challenges:** each round for two players takes the stretch of a random level: one of the 48 levels or of the levels of this month and the month before, also a
  locked one. The player who starts chooses the preset as on *Zufall*, from all of them or from three offers. Of the offers, none is chosen at the start of a round, so nobody takes the first one by mistake. The page and the pause page show the name of the level.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#two-players)
- **Challenges:** the settings of two players are on a page of their own, *Regeln* (rules): *Auswahl* (choice), *Mix-Chance* (Mix chance), *Fallen* (traps) and *Punkte zurücksetzen* (reset points).
  One grey line below the button sums them up. ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#the-rules)
- **Challenges:** in a challenge for two players, the first player can set traps for the second one. Switch on *Fallen* (traps) under *Regeln*. The first player then finds
  item boxes that give only the black hole, the fake box and the X-field, and what lies on the road at the end of the best try is there for the second player.
  *3 Fallen gesetzt* (3 traps set) counts the new ones after each best time.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#two-players)
- **Challenges:** in a challenge for two players, the second player sees the time of the first one above *Bestzeit* (best time) at the top right, so the faster time is on top.
  After the round, the page shows the winner's time in green.
  A missing time shows as *--:--:--*. *Auswahl* (choice) and *Mix-Chance* (Mix chance) of two players are settings of their own, apart from those of *Zufall* (random).
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#two-players)
- **Challenges:** in a challenge for two players, the result page between the tries says whose turn it is and how much time is left. The times stand below each other, and the second player sees how much is missing
  (*Es fehlen 0.97 s*, 0.97 s behind). With the same time, it says *Gleichstand, fahr schneller!* (tied, drive faster!). When the round is over, the second player sees
  *Gewonnen* (you win) or *Verloren* (you lose) at once.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#two-players)
- **Challenges:** the result page of one player has the same layout. The medal stands on top, below it your time, the time of the next medal and your best time.
  Your two times have the colour of their medal, with its stars behind them. The line below says how much is missing (*Es fehlen 0.33 s zu Gold*, 0.33 s short of gold).
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#medals)
- **Challenges:** a new medal has a green line of its own, also behind the finish line: *Neue Medaille* (new medal), with the level that it opens, for example
  *Neue Medaille, Level 1.8 freigeschaltet* (new medal, level 1.8 unlocked). Bronze has one star behind its name, silver two and gold three.
  The same stars stand behind your best time in every list of challenges, on the challenge page and on the pause page. In the lists, they have a column of their own.
  ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35), [#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#medals)
- **Challenges:** the countdown shows the name of the challenge and its preset, for example *Level 6.5* and *Glatteis*. Both fade out with the *GO*. After *Neustart* (restart), it does not come again.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#the-race)
- **Challenges:** behind the finish line, Enter or a click on *Rennen wiederholen* (repeat race) starts the race again at once. Your time, medal and
  phantom are already saved. *Nächstes Level* (next level) is beside it for a level or a saved challenge: choose with left and right.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#the-race)
- **Challenges:** each driver has a best time of their own in every challenge except *Täglich*. When another driver has the best time, the race shows the time
  of your driver below it, for example *Kröt*, and a second phantom drives your driver's best run. Medals still count the best time of all drivers.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#the-best-time-of-each-driver)
- **Time trial:** each driver keeps their own best run on every track and in every class. When another driver has the best run, your driver's best run drives
  with you as a second phantom.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Phantom karts](docs/phantom-karts.md#a-phantom-for-each-driver)
- **Time trial:** the list behind a race shows your driver in green. When the driver is not among the five best times, a row of its own below them
  has the driver's best time. ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Phantoms](docs/phantom-karts.md)
- **Highscores:** in the time trial, the new row *Rangliste* (ranking) switches to *Pro Fahrer* (per driver): the best time of each driver on the track, the fastest
  on top. It replaces the grey button *Lade Phantom Kart* (load phantom kart), which only opened a web page that no longer exists.
  The row of the class stops at its first and last entry now, also in the championships. Hold an arrow key to get there.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Phantom karts](docs/phantom-karts.md#the-times-of-your-drivers)
- **Challenges:** the result page and the pause page have the button *Nächstes Level* (next level). It starts the next level,
  level of the month or saved challenge at once. While the next level is locked, and after the last one of a list, it is grey.
  On *Täglich* (daily), the button is *Nächster Tag* (next day), grey while the next day is not open yet.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#the-race)
- **Challenges:** after a race, the last button of the result page and of the pause page is *Herausforderungen* (challenges). It leads back
  to the tab, and in a list the cursor is on the challenge that you drove last. Enter leads to *Weiter*, a second Enter starts it. Before, the button led to the main menu.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#the-race)
- **Challenges:** a small map of the track shows the stretch, its start and its finish. It is in place of the text with the length and
  the start. *Vorlage* (preset) goes through the presets in the order of the tuning page.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Challenges](docs/challenges.md#how-to-use-it)
- **Tuning values:** the challenge pages and the tuning page list only the values that differ from *250 cc*. A
  preset without such a value shows *Standardwerte* (default values).
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45))
- **Pause page:** it is shorter and has the same order in every mode: the class or the preset and the top speed, then a small gap, then the best time and the medal
  times or the changed settings of a championship. The tuning values, the track and the driver are gone, and *60-FPS-Fahrphysik* shows only when it is off. A challenge has the name
  that you see at the start of the race, or its seed. ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Tuning class](docs/tuning-class.md#the-pause-page)
- **Challenges:** a finish line of black and white squares lies on the road where the stretch ends. It is as wide as the road, and
  the clock stops when the middle of your kart is over it. ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35))
  → [Challenges](docs/challenges.md#the-race)
- **Challenges:** the length of a stretch changes on every track now. Before, *Fabrik* (factory) always had 882 m, and
  now it has 504 to 882 m. *Täglich* has another track every day. ([#44](https://github.com/Markimk13/mhk2-experiments/issues/44))
  → [Challenges](docs/challenges.md#the-race)
- **Menu:** grey buttons cannot be selected any more, for example *Rennen starten* (start race) on a locked track. A button that turns grey
  while it is selected, for example *Speichern* (save), stays selected until you leave it. Grey buttons are as large as the others,
  and darker than other grey texts.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Good to know](docs/good-to-know.md#limits)
- **Menu:** a button that you cannot use now is grey and stays in its place. It does not disappear any more, for example *Neue Variante* (new variant) when an
  item has five variants, and *Rennen wiederholen* (repeat race) when the time of two players is up. *Löschen* (delete) and *Weiter* (next) are grey while *Gespeicherte* is empty.
  ([#43](https://github.com/Markimk13/mhk2-experiments/issues/43), [#45](https://github.com/Markimk13/mhk2-experiments/issues/45)) → [Good to know](docs/good-to-know.md#limits)
- **Menu:** all tabs have the same look, in the style of the game. The open tab is yellow like the headings, the others are grey, and
  short red lines stand between them.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41), [#45](https://github.com/Markimk13/mhk2-experiments/issues/45))
- **Menu:** a button below the tabs of *Erweitert* and *Herausforderung* stays selected when *Q* or *E* switches the tab.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41), [#35](https://github.com/Markimk13/mhk2-experiments/issues/35))
- **Achievements:** *Kopf an Kopf* replaces *Tempo 200 %*: win a race against a single computer
  kart that drives at *Tempo* 200 % and improved (with *Pro Fahrer* on, the values of its
  driver count). Any class. It moved to the end of the list, next to the other achievements of
  *Gegner*. If you had *Tempo 200 %*, it is gone, and *Kopf an Kopf* starts unearned.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41))
- **Loading:** a race loads much faster, because the game no longer reads its archive anew for
  every few bytes. With 50 karts the load took 24 seconds, now 1.5.
  ([#16](https://github.com/Markimk13/mhk2-experiments/issues/16))
- **Achievements:** *Platz da!*, *Erzfeind* and *Jeder kriegt was* also count in races with more
  karts. With more than 8 karts, *Jeder kriegt was* needs a hit on one kart of every other
  driver. ([#16](https://github.com/Markimk13/mhk2-experiments/issues/16))
- **Computer karts:** the page *Gegner* has a new order: *Computer-Karts*, *Startplatz*, *Abkürzungen*, then
  *Pro Fahrer*, *Tempo* and *Verbesserte Fahrer*. *Verbesserte Fahrer* counts drivers now:
  with 2, the first two computer drivers and their copies drive improved. With two players it
  counts the computer karts, no longer kart numbers 1 and 2.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41))
- **Computer karts:** *Tempo* goes from −50 % to 200 % now, in steps of 10 % (before: −100 %
  to 200 % in steps of 25 %). Lower values made the karts crawl.
  A value of an older save outside these steps moves to the next one at the next press.
- **Computer karts:** the rows with two values on the pages *Gegner* and *Fahrer* (*Startplatz*,
  *Verbessert*) switch back and forth with the same arrow key, as the game's own
  switches do. Before, they stopped at the second value.
- **Computer karts:** improved computer karts (*Verbesserte Fahrer*) that hold no power-up
  steer through an item box near their line. In a row of boxes, each kart has its own box, so
  karts that arrive together spread over the row instead of all driving into the same box or
  the same gap. They do not brake for it, and they leave boxes far off their line alone. In test
  races they took a box at about half of the rows they passed, before at a quarter.
- **Computer karts:** on *Sumpf* (swamp), improved computer karts keep clear of the post at the low bridge, the
  stone in the bend and the boulder before the jump. Before, they often hit them and lost time.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41))
- **Computer karts:** on *Ägypten* (Egypt), improved computer karts take the two turns before the cave on a line of
  their own, at up to 115 km/h instead of 72 km/h in *250 cc*. They stay on the road there with very little grip.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41)) → [Opponents](docs/opponents.md#shortcuts)
- **Power-ups:** the *Wurfloch* thrown forward flies with the speed of the kart that throws it,
  plus 19 units/s (68 km/h), and lands about 12 m ahead of the kart, in every class. Before, it
  always flew at 60 units/s and got faster above 150 cc, so in the faster classes the kart drove
  into its own hole; thrown backwards, it still drops right behind the kart.
- **Championship:** the button *Gegner* of the championship page is a tab of the new page
  *Erweitert* now. Back from *Erweitert*, the cursor is on *Starte Meisterschaft*, the next thing you
  usually want.
- **Races:** you can look back during the countdown too, in every mode and for both players of the split screen.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45))
- **Finish:** the last place of a race always gets the animation and sound of a lost race,
  also in a field of 2 or 3 karts. Before, places 1 to 3 always cheered.
- **Championship:** every free driver is equally likely as a computer kart. Before, the
  driver after a taken one in the game's list came twice as often: with one computer kart,
  the one after yours.
- **Race recorder:** a new box *Mit dem Spiel starten* (start with the game) in the recorder's
  window. Ticked, the game starts the recorder itself when it opens: without a window, with your
  last choices, only for the game in its own folder. The recorder saves when the game ends and
  then closes. → [Race recorder](docs/recording.md#start-it-with-the-game)
- **Race recorder:** after a recording, the window lists the saved files in a box of 8 rows that
  scrolls. Before, a long game with many races made the list longer than the window, and the
  last files were cut off.
- **Race recorder:** it can delete old videos and their race data itself. Set the number of days in
  the new field *Aufnahmen löschen nach* (delete recordings after; 0, the default, keeps them all),
  and name the videos that must stay in `recorder.json`.
  → [Race recorder](docs/recording.md#delete-old-recordings)
- **Race recorder:** video and sound pause while you are in another program (Alt+Tab, the Windows
  key, the game minimized), and continue in the same file when you return. The game's pause menu
  stays in the video. If Windows stops sending pictures of the game, the recorder continues in a
  new video file after 3 seconds, so the video no longer shows a still picture for minutes.
  → [Race recorder](docs/recording.md#pauses)
- **60 FPS driving physics:** the switch is on by default now, because it is the setting to
  drive with. A save of an earlier version has it on after the update, also when you had
  switched it off; switch it off again in *Einstellungen* if you want the original physics.

### Fixed

- **Challenges:** a very fast click on *Speichern* (save) in the result list could open the old upload window for phantoms. Now it saves the challenge, and that window never opens.
- **Races:** the game no longer crashes now and then when the music changes, for example at the start of a race. The original game
  took the old music away while it was still loading the next piece of it.
- **Menu:** with the mouse, the names of the settings are there as soon as a page opens. Before, they
  could stay empty until the pointer touched a row.
- **Menu:** a key now always works, also while the mouse pointer rests on a button. Before, the button under the pointer
  took the selection back for three seconds after the last mouse move. A key hides the pointer, the next mouse move
  shows it again. ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45))
- **Menu:** the name of the track *Winter* has no space behind it any more, for example in *Winter, 250 cc*.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45))
- **Race recorder:** the sound fits the picture better. Before, it was 0.2 seconds early in a test
  with an NVIDIA graphics chip.
- **Races:** fast karts jump or turn away far less often on smooth road with nothing in sight.
  The kart's body hit the seam between two road pieces like a ramp. This works on every track,
  also in time trials, on the bridges of *Insel* and in front of the low bridge on *Sumpf*.
  Bumps and edges that are really in the road still shake the kart.
  ([#32](https://github.com/Markimk13/mhk2-experiments/issues/32))
- **Races:** a lap now also counts when your kart flies high over the start line. Before, such a jump cost
  you a lap, for example right at the start with *Maximale Energie*: the first lap did not count.
  ([#34](https://github.com/Markimk13/mhk2-experiments/issues/34))
- **Computer karts:** a computer kart that stops on a steep slope gets gas again. Since 1.13 it could
  stand there with no gas until it was put back on the road.
- **Races:** karts with much downforce no longer lose speed all at once on flat road with nothing in sight, for example
  up to 13 km/h in the curve before the climb on *Burg*. The removal of the hidden side faces (1.11) had left tiny
  points in the road.
  ([#32](https://github.com/Markimk13/mhk2-experiments/issues/32))
- **Races:** karts are no longer put back on the road while they drive over the low bridge on
  *Sumpf*, through the shortcut there, past its start, over one piece of road on *Ägypten*, past the
  foot of the wooden ramp in *Bergwerk*, or round the pond on *Winter*. The
  water that puts a kart back lay too close under the road there. It happened mostly to karts with a
  lot of speed, downforce, weight or gravity, and to big karts. This counts in every mode and class.
  A kart that leaves the road still goes into the water.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41))
- **Computer karts:** the result page shows a time that fits the distance for each kart that is
  still on the road when you finish. Before, a kart more than a lap back could be shown less
  than a second behind you. The places of the karts that are through also fit their times now: a
  kart that crossed the line together with you was sometimes shown 0.01 s faster behind you. If it
  is a computer kart, it gets your time; if your time is the shorter one, you get the place before
  it. Your own time never changes. Both bugs were in the original game.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41))
  → [Opponents](docs/opponents.md#good-to-know)
- **Phantom karts:** the phantom now drives exactly in step with the run it was recorded from,
  and it crosses the finish line at its recorded time. The original game showed every phantom
  about 0.2 s behind its run, and at the end the phantom stopped short of the line and jumped
  back to the start. This works for all phantom files, also the game's own phantoms and
  older files; the files stay as they are. So a phantom now runs about
  0.2 s further ahead than it used to look. Your times and the times of the phantoms do not
  change. The same goes for the phantoms of the challenges.
- **Power-ups:** the game no longer crashes when you repeat a race (*Rennen wiederholen*)
  after you dropped a fake box. The patch's list of your power-ups still held the boxes of the
  race before.
- **Races:** behind the finish line you no longer drive after a repeated race (*Rennen wiederholen*). From the second try on, the original game left the
  steering to you there, in every mode.
  ([#45](https://github.com/Markimk13/mhk2-experiments/issues/45))
- **Races:** after a kart is set back on the track, items hit it again as soon as it lands. With a high
  *Schwerkraft* or a large kart, it landed so early that the game missed it, and no item could
  hit it until its driver steered. A *Wurfloch*, *Fakebox* or *X-Feld* where a kart is set back stays
  there (before, it disappeared without a hit), and it spares the kart until the kart has driven off it.
  ([#43](https://github.com/Markimk13/mhk2-experiments/issues/43))
- **Races:** a kart that is set back on the track while an *X-Feld* still brakes it drives on
  right away. Before, the brake went on: the kart fell slowly, could not drive, and when the brake
  ended it was set back a second time. With *Treffer* 400 % that took 7 s. This bug was in the
  original game, with its 2 s, and is fixed in every mode.
  ([#43](https://github.com/Markimk13/mhk2-experiments/issues/43))
- **Items:** with *Schub* above 100 %, the *Turbodose* and the *Blaulicht* no longer turn a kart
  over that drives with its nose up, such as *Formel 1*. The extra push no longer lifts the nose
  more than the game's *Turbodose*. The push and the top speed are the same as before. From a
  standstill, *Formel 1* still turns over, as with the game's own *Turbodose*.
  ([#43](https://github.com/Markimk13/mhk2-experiments/issues/43))
- **Items:** a *Glibberkugel* of every *Größe* now sits on the road. Above 100 % it stuck half
  in the road, below 100 % it floated above it. Where it hits is unchanged.
  ([#43](https://github.com/Markimk13/mhk2-experiments/issues/43))
- **Items:** a *Glibberkugel* below 100 % *Größe* now hits a kart that drives into it. Before, the
  kart pushed the small ball ahead without being hit, because the ball's body kept its full size.
  At 0 % the ball now goes away at once, like a *Fakebox*, *X-Feld* or *Wurfloch* of 0 %, which
  show nothing and hit nobody. Before, an invisible ball was in the way.
  ([#43](https://github.com/Markimk13/mhk2-experiments/issues/43))
- **Computer karts:** on tracks where a long grid reaches behind the start line, such as
  *Ägypten*, the karts behind the line no longer count a lap ahead. Before, your position at the
  top of the screen was wrong all race, and at the finish the game could show a place far behind
  the real one and play the animation of a lost race.
  ([#16](https://github.com/Markimk13/mhk2-experiments/issues/16))
- **Computer karts:** a kart far behind you at the start no longer stays at the line after a
  failed start, and no longer keeps the boost of a turbo start. Before, such a kart waited until
  you came near, which on a long grid could be a whole lap.
  ([#16](https://github.com/Markimk13/mhk2-experiments/issues/16))
- **Computer karts:** after the finish, a kart drives on slowly for about 100 m before it brakes
  to a stop. Before, every kart stopped right behind the finish line, and with many karts the
  last ones crashed into that wall before they could finish.
  ([#16](https://github.com/Markimk13/mhk2-experiments/issues/16))
- **Computer karts:** the game no longer crashes when many karts fire a Glibberkugel at the same
  time, such as 40 balls within two seconds in a race of 50 karts. The game's physics has room
  for a fixed number of objects: each kart and some parts of the track take one, and so does
  each Glibberkugel. The patch makes that room larger, from 104 to 131, and when it gets almost
  full, the oldest Glibberkugel bursts as at the end of its life, to make room for the new one.
  With 50 karts, about 60 to 70 balls fit at once, and about 40 on *Fabrik*, whose parts take
  the most room.
  Before, the game crashed.
  ([#16](https://github.com/Markimk13/mhk2-experiments/issues/16),
  [#43](https://github.com/Markimk13/mhk2-experiments/issues/43))
- **Trophy page:** the achievements of a championship no longer cover the game's message of
  an unlock (*Du hast die zweite Meisterschaft … freigeschaltet!*). The achievements stay below
  the cup, and the message moves to the top of the page, above *Du belegst den … Platz!*. With
  four or more achievements, *Weiter* moves down a little.
  ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41))
- **Result page:** *Spitze* (top speed) shows the speed that a fast kart really reached. Before, it could be 100 km/h too low,
  because it rose too slowly for a short straight. The same counts for the page *Stats* and for *250 km/h* and *500 km/h*.
  A jolt of less than 0.1 seconds still does not count. ([#41](https://github.com/Markimk13/mhk2-experiments/issues/41))
- **Stats:** a power-up that you lose to a hit no longer counts as used, also for the achievement *Power-up-Profi*. And your hits
  all count when more than 12 of your power-ups lie on the track.

### For developers

- Challenges: draw version 1 is changed in place: track, start and length come from the seed's digits through a
  bijection. The driver and the values are the player's choice, or come from the day. The saved challenges are in the new file
  `data\Phantom\challenges4.dat`, their phantoms in `chal-<seed>-<preset>.mhk2`. The marker of the best time of the day in
  `settings.dat` is `DAY4`. The patch leaves the old `challenges.dat` alone.
  ([#44](https://github.com/Markimk13/mhk2-experiments/issues/44), [#45](https://github.com/Markimk13/mhk2-experiments/issues/45))
  → [How it works](docs/how-it-works.md#challenges)
- The contact code gives a contact at a switched-off edge the normal of its triangle, also when
  the body is almost flat above the road (0x4F5AFE, 0x4EF9CC, 0x4EFA2A). This includes
  triangles whose face bit is off, as on bridge decks with a second side below. The normal
  always points to the side to which the contact already pushes. Source:
  `sandbox/tools/seam_normal.asm`.
  ([#32](https://github.com/Markimk13/mhk2-experiments/issues/32))
- `settings.dat`: the row *Computer-Karts* holds the karts of the race (2 to 50, 1 is *Zufall*), a dword behind
  *Verbesserte Fahrer*, with the marker `KRTS`. The row *Startplatz* is the dword behind it, with
  the marker `BACK`. The row *Abkürzungen* is at 0x2BF4, with the marker `ROUT` behind it.
- `settings.dat`: the switch *60 FPS driving physics* is on unless the three bytes at offset
  0x49 are `4F 46 46` (`OFF`). Switched on, the patch still writes `36 30 46` (`60F`), which
  older versions also read as on.
  *Pro Fahrer* and the values of *Fahrer* (*Tempo*, then *Verbessert* of the seven drivers)
  are 15 dwords in highscore entry 58, behind the marker `FIGR`. The chosen entry of the list
  *Fahrer* is a dword behind the sizes (0x2B74).
  A save with a preset in *Pro Fahrer* (2 to 5, up to 1.14-pre40) becomes *An* with that preset.
  The patched exe has a second new section, `.mod200d` (16 KB, writable), for the data of every
  kart. The patcher's option `--crash-log` builds an exe that writes crashes into `log.txt`.
- `settings.dat`: the page *Items* is in highscore entry 57, behind the marker `ITEM`: *Neue
  Box* in tenths of a second, then *Spezial-Items* in %. Behind them *Pro Item* (0x2A50) and the
  37 values of the grid as dwords, column by column (0x2A54; *Dauer* in hundredths of a
  second, *Liegezeit* in s, 0 *Nie*, at 0x2AD8, *Tempo* of the *Lenkrakete* at 0x2AE4), the chosen entry of the
  list (0x2AEC) and the marker `ITMA` (0x2AF0). The patch converts the saves of 1.14-pre once: `ITM5` has *Treffer* in hundredths of a
  second too, `ITM4` has *Dauer* in %, and `ITM3` also gets *Nie* in *Liegezeit*.
  Each of them, `ITM6` and `ITM7` too, gets *Tempo* 100 %. With an older marker, `ITM8` and `ITM9` too, a chosen built-in preset is chosen again. A save without any
  of these markers gets *Pro Item* off and *Standard*.
- `settings.dat`: the variants of the items are in championship tables that the game never uses, five runs
  of 840 bytes from 0x8C78 on, with the marker `VARI`. The marker of the walkthrough is `TOU3` now. A save of
  1.14-pre converts once. The names of the variants are in highscore entries and championship tables that the game
  never uses, with the marker `VNAM`. Those of the first variants (*Normal*) are behind the variants, without a marker.
  ([#43](https://github.com/Markimk13/mhk2-experiments/issues/43)) → [How it works](docs/how-it-works.md#save-file)
- `settings.dat`: the own presets of *Fahrer* and *Items* are in the free highscore entries 48 to 55
  (0x23F0), eight slots of 90 bytes for each list, with the marker `LOT8` (0x2A20). A save of 1.14-pre
  without it: the values of the single *Eigene* become the own preset *Eigene 1*, once, in both lists.
  *Tempo* of the *Lenkrakete* of the own presets of *Items* is apart, a word per slot at 0xA568.
- Texts: one file for each language in `data\MK2` (`text-de.csv`, `text-en.csv` and so on) replaces `text-20.csv`, and the game reads no numbered text file. The patcher's
  option `--lang` is gone. The new option `--check-text FILE` checks the file of a language. The file can name another encoding
  than Windows-1252 (`# encoding: windows-1250`). `settings.dat` holds the
  language at 0x2BE4, with the marker `LG`. The game makes the letters with accents that its fonts lack out of its own
  letters when it loads a font. → [How it works](docs/how-it-works.md#texts)

## 1.13

**In short:** the tuning class gets new pages, the presets *Maximale Energie* and *300 cc*, and a
highscore list and phantom for each preset. Also new: a list of 36 achievements, faster power-ups
above 150 cc, computer karts that give less gas when the nose lifts, and a race recorder.

### New

- **Tuning class:** each built-in preset from *Rakete* on has its own highscore list on
  each track. A time trial counts in the list of the preset that your values equal. Other values
  keep the class's own list, which *Bestzeiten* now calls *Tuning: andere Werte* (other values).
  *Bestzeiten* shows the lists in this order: 50 cc to 250 cc, *300 cc*, the fast presets, the
  presets that drive differently, then *Tuning: andere Werte*. Each of these presets also has its
  own phantom on each track, in the files `phantom-6-<preset>-NN.mhk2`.
  → [Tuning class](docs/tuning-class.md) ([#7](https://github.com/Markimk13/mhk2-experiments/issues/7))
- **Tuning class:** a new preset, *Maximale Energie* (maximum energy), in the column *Schnell*.
  Every kart value is at its maximum, and the gravity is 100 %. Below about 200 km/h, full gas
  puts the kart on its rear wheels: give gas carefully until it is fast. It has its own highscore
  list and phantom, and *Alle Vorlagen* now needs 15 presets.
  → [Tuning class](docs/tuning-class.md#presets)
- **Computer karts:** they now feel how much gas they can give. While the nose of a computer kart
  lifts, it gives less gas, and none while its front wheels are off the ground. A computer kart
  that lies on its back for 1 second goes back to the road. With *Maximale Energie*, the computer
  karts now drive about 85 % more laps, and the improved karts more than twice as many. In the
  classes and in the presets that do not lift the nose, nothing changes.
  → [Gegner](docs/opponents.md#good-to-know)
- **Race recorder:** the zip has a small program that records your races: double-click
  `recordings\race_recorder.pyw`. It records a video with the game's sound in one file, and the
  data of every kart if you want. Its window speaks the language of the zip, German or English.
  → [Race recorder](docs/recording.md)
- **Stats:** *Statistik zurücksetzen* (reset stats) and *Erfolge zurücksetzen* (reset
  achievements) each ask first and reset only their own part.
  → [Stats and achievements](docs/stats.md#reset)
- **Challenges:** at the finish line, the race shows the medal you won, big and in its colour
  (*Gold!!!*, *Silber!!!*, *Bronze!!!*). Without a medal it shows nothing.
  → [Challenges](docs/challenges.md#medals)

### Changed

- **Tuning class, new pages:** the tuning page shows every preset at once, in four columns:
  *Eigene* (your own), *Schnell* (fast), *Anders fahren* (drives differently) and *Klassen*
  (classes). The cursor shows a preset's values, and Enter loads it. *Bearbeiten* (edit) opens
  one page with all eight values. There you save, rename, delete or reset a preset
  (*Zurücksetzen* asks first). *Speichern* (save) on a built-in preset stores a new own preset.
  The pages *Welt* and *Eigene Vorlagen* are gone.
- **Tuning class:** the preset *Hetzjagd* is now *300 cc*, in the column *Klassen* after
  250 cc: Übersetzung 2.15, Motorkraft 275, Haftung 125, the rest at 100. Without its *Tempo*
  200 %, *Hetzjagd* was only a little faster than 250 cc. The longer gearing of *300 cc* counts
  most where the kart runs downhill.
  Its highscore list stays: entries driven with the values of *Hetzjagd* are grey, entries
  driven with those of *300 cc* look as in any other list. Its phantom is now
  `phantom-6-300cc-NN.mhk2`.
  → [Tuning class](docs/tuning-class.md#presets)
- **Tuning class hidden until unlocked:** *Bestzeiten* leaves out its lists, and the page
  *Erfolge* shows *Tuning-Meister*, *500 km/h*, *Tempo 200 %*, *Formel 1* and *Alle Vorlagen*
  as *?*, with a hint how to unlock them. The message of the unlock names them. An achievement
  that you earned already stays visible.
- **Achievements:** a new list of 36. It has fewer achievements that come by themselves and
  more for special moments in a race.
  - New: *250 km/h* (in 250 cc), *Aufholjagd* (win after you were last at the start of the last
    lap), *Platz da!* (ram a kart with the *Blaulicht* so that it crashes or falls off the
    track), *Stehaufmännchen* (win in 150 cc to 250 cc with at least 25 crashes) and
    *Turbofinish* (overtake for the win in the last 3 seconds, with a *Turbodose* on) and
    *Geschenkesammler* (pick up every item box in each lap of a race, one of each row).
  - Harder: *500 km/h* counts only until you use a *Turbodose* in the race. *Phantomjäger* counts
    only a record that beats one you set before in the same highscore list. In the tuning
    class, each preset from *Rakete* on has its own list. *Perfektes Rennen* needs 150 cc to
    250 cc. *Ohne Hilfe* needs a win without picking up a power-up.
  - Changed: *Power-up-Meister* counts 500 hits with power-ups, not 1000 power-ups used.
  - Gone: *300 km/h*, *400 km/h*, *Fehlerfrei*, *Unberührbar* and *Marathon*.
  - Your save keeps the achievements you earned, except the gone ones, the four harder ones and
    *Power-up-Meister*. With 500 hits or more, *Power-up-Meister* comes back at once.
  - The page lists them in groups: championships, speed and distance, time trial, challenges,
    races, the tuning class, power-ups. It shows seven at a time, to make room for the new
    button *Erfolge zurücksetzen*.
  - *Alle Vorlagen* names the presets you still have to win with.
- **Power-ups:** in the classes above 150 cc, the *Lenkrakete* (homing rocket), the *Wurfloch*
  (black hole) and the *Glibberkugel* (slime ball) fly faster. They get faster by the same factor
  as your kart's top speed: 1.14 times as fast in 200 cc, 1.22 times in 250 cc. In the tuning
  class, your values decide: 1.26 times in *300 cc*, 1.8 times in *Rakete*, at most 2 times. The
  rocket still needs the same distance as before until it can lock onto a kart. Up to 150 cc,
  nothing changes. ([#42](https://github.com/Markimk13/mhk2-experiments/issues/42))
- **Duel:** a duel has no computer karts. It no longer counts as a race against them, and it
  gives no win. *Jeder kriegt was* needs at least two other karts.
- **Menu:** the page where you choose the class starts on the class you chose last, not always on
  *50 cc*. A class that is locked again (for example after you switched off *Alles
  freigeschaltet*) still starts on *50 cc*.
- **Menu:** the explanations of the values on the pages *Bearbeiten* (edit) and *Gegner*, and the
  count below the lists *Erfolge* and *Gespeicherte* (*1 von 36*), are grey, like the version on
  the main page. *Phantom Kart übertragen* (transfer phantom kart) after a race and *Lade Phantom
  Kart* (load phantom kart) in *Bestzeiten* are grey too. They needed the game's online server,
  so you cannot select them now.
- **Challenges:** the lines of a daily challenge show its date after the driver, where a random
  challenge shows its seed. *Seed eingeben* (enter seed) says when a number is no seed, in orange
  above the field, and keeps the digits you typed. Before, it emptied the field without a word.
- **English texts:** the two-player mode *Duell* is now *Duel*. The English game calls it
  *Challenge*, the same name as the patch's challenges. The line *Races* on the stats page fits
  the screen.

### Fixed

- **Main menu:** at the start, the game sometimes opened *Rennmodus* by itself, for example after
  you started it with Enter. A key or mouse button that is still down when the game has loaded
  no longer counts. This bug was in the original game.
- **Time trial:** after a new highscore, *Rennen wiederholen* (restart race) kept the highscore
  music for the next race. This bug was in the original game. Now the track's music plays
  again.
- **Stats and achievements:** a landing or a crash no longer counts as top speed. The kart's
  falling speed could add 30 km/h for a moment, enough for *500 km/h* with a fast preset. The top
  speed of the stats, of the result line and of *250 km/h* and *500 km/h* now rises at most
  54 km/h per second. A top speed you hold counts in full.
- **Stats:** a restart no longer counts a crash (*Unfall*) at the start of the race. *Bester
  Schnitt* (best average) names the right track after a championship race. Before, it named the
  track last chosen for a single race or time trial.
- **Trophy page:** the line of a new achievement no longer covers the message of an unlock.
- **Two-player races:** the line of a new achievement shows in player 1's half. Before, the
  lower half hid it. In a duel, the pause page no longer shows the values of *Gegner*
  (opponents), because a duel has no computer karts.
- **Challenges:** the line *Fahrer* (driver) uses the game's names of the characters: *Pumpkin*
  and *Kröt*, not *Kürbis* and *Schildkröte*. The English texts say *Kröt*, not *Turtle*.
- **English texts:** the achievements *Formula 1* and *Pace 200 %* use the names of the preset
  and the row, not *Formel 1* and *Tempo 200 %*. The list of saved challenges writes the date of
  a daily challenge as 04/12, like the other English dates. Before, it wrote 04.12.
- **Achievements:** the German texts write *Du*, *Dich*, *Dir* and *Dein* with a capital letter,
  like the game and the rest of the patch.

### For developers

- `settings.dat`: the stats block has 13 more dwords, the achievements' own counters with
  the marker `ACH4`. A save of 1.12 copies them from its stats once. A save of 1.12 or of an
  earlier 1.13 build gets the bits of the new list of achievements. *Phantomjäger* remembers
  your records per highscore list in a block of its own, with the marker `REC1`. The marker
  `PE20` says that the number of the preset loaded last counts 20 built-in presets. A save
  without it moves the number of an own preset up by one.
- **Debug display:** `patch_200cc.py --debug-hud on settings.dat` shows player 1's values and the
  counters of the stats in the race, in two parts: the kart now, and what the stats have counted.
  It also shows the race time of the last crash, power-up and hit. No menu has this switch. → [Building](docs/building.md)
- **Patcher:** `patch_200cc.py` stops with a short message for a missing file and for a player
  name with characters outside Windows-1252. `--factor`, `--pull` and their 250 cc forms take
  only 0.5 to 5.

## 1.12

**In short:** saved challenges, stats and achievements, and an update check. Harder medals, a
faster *Tempo* above 100 %, and settings pages in two columns.

### New

- **Challenges:** *Speichern* (save) keeps a challenge with your best time and its phantom, with
  no limit. *Gespeicherte* (saved ones) lists them, newest first, with your best time in the
  colour of its medal. ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35))
  → [Challenges](docs/challenges.md#saved-challenges)
- **Challenges:** *Seed eingeben* (enter seed) draws the challenge of a seed, so friends can drive
  the same one. A random challenge keeps a best time and a phantom until you draw the next one.
  ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35))
- **Stats:** *Bestzeiten → Statistik* (stats) shows your race time, distance, speeds, wins,
  places, medals, daily streak, power-ups, hits and crashes. After each race, the result shows
  your top speed, average speed and crashes. → [Stats and achievements](docs/stats.md)
- **Achievements:** *Statistik → Erfolge* lists 35 achievements, 8 of them for power-up hits.
  Select one to see how to earn it and how far you are. A line in the race shows a new one.
- **Update check:** the game asks GitHub for the newest version at each start. A newer version
  shows the button *Update auf … verfügbar* (update available) in the main menu. The switch
  *Einstellungen → Nach Updates suchen* (check for updates) turns the check off.
  → [Good to know](docs/good-to-know.md#limits)

### Changed

- **Computer karts:** *Tempo* above 100 % also raises their top speed, by 15 % at 200 %. In
  250 cc they reach about 250 km/h, you 220 km/h. ([#15](https://github.com/Markimk13/mhk2-experiments/issues/15))
  → [Gegner](docs/opponents.md#pace)
- **Challenges:** the medals are harder. Gold needs 10 % less than the computer karts' time
  (was 5 %), silver their time (was 5 % more), bronze 12 % more (was 20 %).
  → [Challenges](docs/challenges.md#medals)
- **Challenges:** with silver or bronze, the result also shows the time of the next better medal.
  The medal colours are stronger: blue-grey silver, a darker gold and a darker bronze.
- **Challenges:** a seed keeps its challenge in all later versions of the patch. *Zufall* draws
  from the whole range of seeds, and *Seed eingeben* takes only digits. ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35))
- **Challenges:** the challenge page has *Zufall*, *Täglich* and *Gespeicherte* side by side,
  and *Speichern* next to *Weiter*.
- **Menu:** the pages *Einstellungen* (settings), *Kart*, *Welt* and *Gegner* show the names on
  the left and the values on the right. *Einstellungen → Auflösung* (resolution) has the button
  *Wählen* (choose).
- **Menu:** ← and → move between buttons side by side. Hold an arrow key to move or to change a
  value 10 times per second. In the lists *Erfolge* and *Gespeicherte*, ↑ and ↓ go round.
  ([#23](https://github.com/Markimk13/mhk2-experiments/issues/23))
- **Menu:** *Löschen* (delete), and *Speichern* on a filled slot, ask first, with *Abbrechen*
  (cancel) preselected. The patch's buttons click like the game's own. ([#22](https://github.com/Markimk13/mhk2-experiments/issues/22))
- **V1.1 data:** with the English game's data, *V1.1-Daten* says *An (Spieldaten)* (on, game
  data) in grey. While a change waits for a restart, it says *(Neustart)*.
  → [Good to know](docs/good-to-know.md#limits)
- **English texts:** the buttons on the patch's pages say *Next* and *Back*, not *Weiter* and
  *Zurück*.

### For developers

- `settings.dat`: the marker `NOUP` at offset 0x2DA0 switches the update check off. The check
  runs in its own thread and uses the game's WinINet imports.
  → [How it works](docs/how-it-works.md#update-check)
- Challenges: the draw has a version (now 1). The 64 tuning sets are a fixed table in the
  patcher. `challenges.dat` keeps the version in bits 8 to 15 of the character field. ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35))
  → [How it works](docs/how-it-works.md#challenges)
- Challenges: the saved challenges are in `data\Phantom\challenges.dat`, 32 bytes each. The list
  is menu page 23h. The question before *Löschen* and before *Speichern* on a filled slot is
  page 26h. ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35), [#22](https://github.com/Markimk13/mhk2-experiments/issues/22))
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

**In short:** challenges, short time trials with drawn tuning values, a daily challenge and
medals. Fewer sudden stops on fast karts, and a switch for the V1.1 track data.

### New

- **Challenges:** *Rennmodus → Herausforderung* (challenge) is a short time trial over one
  stretch of a track. The game draws the track, the stretch, your driver and hard tuning values.
  ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35)) → [Challenges](docs/challenges.md)
- **Challenges:** *Täglich* (daily) gives all players the same challenge on one day. Your best
  run of the day races with you as the phantom. ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35))
- **Challenges:** every challenge has a gold, silver and bronze time from races of computer
  karts. The result shows your medal, and your best time of the day has its colour. ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35))
  → [Challenges](docs/challenges.md#medals)
- **Challenges:** the race shows the metres to the finish and the stretch on the minimap. You
  get one power can, and the pause page shows the challenge. ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35))
- **V1.1 data:** the zip has the track data of the official V1.1 update. The switch
  *Einstellungen → V1.1-Daten* turns it on after a restart. The default is *Aus* (off). ([#8](https://github.com/Markimk13/mhk2-experiments/issues/8))
  → [Good to know](docs/good-to-know.md#limits)

### Changed

- **Menu:** the options menu has one line for each setting, with the value behind the name,
  under the headings *Ton und Bild* (sound and graphics) and *Spiel* (game). The pause page
  shows the two volumes the same way.
- **V1.1 data:** the game uses a `data\mhk2-01.dat` in your game folder only with *V1.1-Daten*
  on. Did you play with the V1.1 update? Switch it on. ([#8](https://github.com/Markimk13/mhk2-experiments/issues/8))

### Fixed

- **Races:** fewer sudden stops with nothing in sight on fast karts. The kart's body caught on a
  hidden side face where two road pieces meet. ([#32](https://github.com/Markimk13/mhk2-experiments/issues/32))
- **Races:** a kart that misses the start line once, for example in a jump, no longer stops the
  lap count for the rest of the race. The next lap counts. ([#34](https://github.com/Markimk13/mhk2-experiments/issues/34))
- **Tuning class:** a high *Haftung* (grip) is no longer slower after the start. *Haftung* 400 %
  is now faster than 100 %. ([#25](https://github.com/Markimk13/mhk2-experiments/issues/25))
- **Pause page:** with *60-FPS-Fahrphysik* off, the top speed is the one at 200 FPS. Before, it
  was about 30 % too high.

### For developers

- Before each race, a pass removes from level.bsp the steep faces whose front the road covers
  (hook 0x408DBF, in front of the game's edge flags; the count goes to 0x885404). Source:
  `sandbox/tools/hide_faces.asm`. ([#32](https://github.com/Markimk13/mhk2-experiments/issues/32))
- Lap count: at 0x43068E, `jne` became `jl`. A lap counts when the wrap counter car+230h has
  reached the expected value or passed it (before: only when equal). ([#34](https://github.com/Markimk13/mhk2-experiments/issues/34))
- Drive force (hook 0x43FB71, in place of the call of AddForceAtPosition): in the tuning class
  with *Haftung* above 100 %, the force turns the kart as if it were cut at the traction of
  100 %. The push stays the same. ([#25](https://github.com/Markimk13/mhk2-experiments/issues/25))
- New menu page 22h, texts 105 and 150 to 176, and the best time of the day in an unused
  highscore entry (offset 0x2BAC, marker `DAYC`). Details:
  [How it works](docs/how-it-works.md#challenges). ([#35](https://github.com/Markimk13/mhk2-experiments/issues/35))
- The patch section `.mod200` has 36 KB now (24 KB before).
- The switch *V1.1-Daten*: marker `V11D` at `settings.dat` offset 0x2D9C, read from the file
  before the game mounts its data files (hook 0x46F7E7). New command
  `--v11-data on|off`. `make_release.py` takes the V1.1 `mhk2-01.dat` as its second argument.
  ([#8](https://github.com/Markimk13/mhk2-experiments/issues/8))
- Options menu: the stock texts 211 to 220 changed, new texts 177 to 184. Texts 221 and 288 are
  no longer used.

## 1.10

**In short:** the page *Gegner* (opponents) sets the pace of the computer karts and gives them a
better driver, in every class. The switch *Alles freigeschaltet* opens everything.

### New

- **Computer karts:** the page [*Gegner*](docs/opponents.md) sets the computer karts of every
  class. Its button is on *Meisterschaft wählen* after you unlock the tuning class.
- **Computer karts:** *Verbesserte Gegner* (0 to 6) gives that many karts a better driver. It
  follows the line and speed of a player's time trials and steers around slow karts. ([#13](https://github.com/Markimk13/mhk2-experiments/issues/13))
- **Computer karts:** a kart that makes no progress for 5 seconds goes back to the middle of the
  road. In 50 cc to 150 cc, this holds after you change a value on *Gegner*. ([#14](https://github.com/Markimk13/mhk2-experiments/issues/14))
- **Unlocking:** the switch [*Alles freigeschaltet*](docs/engine-classes.md#everything-unlocked)
  opens every class, championship and track. Switch it off, and your own progress is back.
- **Command:** `--lock` locks 200 cc, 250 cc and the tuning class again. Records, phantoms and
  tuning values stay.

### Changed

- **Computer karts:** *Tempo* is on the page *Gegner* and holds in every class. Its new default
  *Standard* is the pace of the class. Saves from 1.9 start at *Standard*.
- **Tuning class:** *Tempo* is no longer part of the presets or of *Am Limit*. For the old
  *Hetzjagd*, set *Tempo* to 200 % yourself.
- **Menu:** *Meisterschaft wählen* has two columns when it has the button *Gegner*. The pause
  page shows the two values of *Gegner*.
- **Other:** a test build between two releases is called, for example, 1.10-pre8. The docs have
  a new structure: pages for players and two pages for developers.

### For developers

- New markers in `settings.dat`: `NEWG` (*Verbesserte Gegner*), `STDG` (the two values of
  *Gegner* hold for every class) and `FREI` (*Alles freigeschaltet*). 1.10 no longer reads the
  1.9 table `OPPS`. See [How it works](docs/how-it-works.md#save-file).
- A hook on the championship page adds the button *Gegner* and moves the rows into two columns.

## 1.9

**In short:** faster computer karts in 200 cc and 250 cc, and a page *Gegner* for them in the
tuning class. The tuning class gets the lines *Am Limit* and *Top speed* and new presets, and
it opens after a win in 250 cc.

### New

- **Tuning class:** a third page *Gegner* (opponents) has *Tempo* (−100 to 200 %), the pace of
  the computer karts. 0 % is the pace of 150 cc, 100 % is full throttle, and above it they get
  more engine power than you.
- **Tuning class:** the line *Am Limit* replaces the three yellow warnings. It shows if the values
  are extreme and race well (green), close to the limit (bright green), too risky (orange) or
  neither (grey). → [Tuning class](docs/tuning-class.md)
- **Tuning class:** the line *Top speed* on every tuning page and on the pause page shows the top
  speed in km/h for the character you chose last.
- **Races:** the race shows the kart's speed in km/h below the lap and the position, in the
  two-player game for each player.
- **Pause page:** it shows what the race runs with: the class and the 60 FPS switch, and in the
  tuning class the preset, all values and the top speed.
- **Commands:** `--unlock` also opens Meisterschaft 2 and tracks 5 to 8 in 50 cc to 250 cc. The
  new `--unlock-tuning` also opens the tuning class.
- **Menu:** the main menu shows the patch version. Releases have two digits, and a build between
  two releases has a third one.
- **Zip:** the release zips contain `tools\patch_200cc.py`, so the commands work in the game
  folder.

### Changed

- **Tuning class:** win Meisterschaft 2 in 250 cc to unlock it. Up to 1.8 it was always open. On
  such a save, it is hidden again until that win, or until you run `--unlock-tuning`.
- **Computer karts:** in 200 cc they lose half of the game's handicap. In 250 cc they lose all of
  it and drive at full throttle all the time, like you.
- **Presets:** *Rakete*, *Formel 1*, *Rallye*, *Glatteis*, *Schwergewicht* and *Wahnsinn* have
  new values that race better. *Dragster* is gone, and *Bremsversagen*, *Federleicht*,
  *Hetzjagd* and *Mondrakete* are new. Own slots stay.
- **Tuning page:** the values of each group (*Kart*, *Welt*, *Gegner*) are under its button. The
  detail pages explain the selected row.
- **Menu:** the name page shows the name you typed last, also after a championship. An empty
  name takes it.

### Fixed

- **Computer karts:** they fire their power-ups as often at 200 FPS as at 60 FPS. Before, they
  fired nearly twice as many at 200 FPS and stood frozen after hits more often.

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
