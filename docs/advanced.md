[← Overview](../README.md) · [All documents](README.md)

# Advanced: all settings of a championship

The page *Advanced* (*Erweitert*) has all settings of your championship on four tabs: the kart (only in
the tuning class), the opponents, the items and the track. Each tab can also draw its settings at random, or set
everything back.

## Where to find it

1. Go to the page *Select Championship* (*Meisterschaft wählen*), in any class.
2. Select the button *Advanced*. The lines below the button name what you changed: *Opponents* (*Gegner*),
   *Items* and *Track* (*Strecke*). A part that is as in the game has no line. In the tuning class, the line *Tuning* with
   the preset is always there. A line shows the settings that you changed and then
   the preset, such as *Opponents: karts 20, Giants*. Without a preset, it shows only the changed
   settings, such as *Opponents: Pace 120 %, karts 20* or *Track: laps 5, water 2 s*. The pause page (Esc in the race)
   shows the same lines, without *Tuning*.

A grey line below these lines tells you about the [highscore lists](opponents.md#highscores):

| Grey line | Meaning |
| --- | --- |
| *No custom settings* (*Keine eigenen Einstellungen*) | You changed nothing on *Opponents*, *Items* and *Track*. The result goes into the usual list. |
| *Counts as default in the highscore lists* (*Zählt in den Bestenlisten als Standard*) | You changed only settings that count as the game's race, such as *Starting position* or *Shortcuts*. The result goes into the usual list. |
| No grey line | The result goes into the list of your own settings. |

![championship page](../screenshots/17-championship-page.png)

The button is there after you win your first championship. The other tabs come later
(see [Unlocking](unlocking.md)). The switch *Everything unlocked* opens all of them at once.

A setting that you do not see has no effect. This is true for a row that *Per driver* (*Pro Fahrer*) or *Per item*
(*Pro Item*) hides, and for a setting that is not open yet. It does not count in the race, for the highscore lists or for
achievements. The game keeps its value, and the value counts again when you see the row again.

## How to use it

![page Advanced](../screenshots/31-advanced.png)

At the top are the tabs. The yellow one is open. The page starts on *Opponents*. A text on each tab says what its settings do.

| Tab | Content |
| --- | --- |
| *Tuning* | Only in the tuning class. The preset of your kart, see [Tuning class](tuning-class.md) |
| *Opponents* (*Gegner*) | The settings of the computer karts, see [Opponents](opponents.md) |
| *Items* | The settings of the items, see [Items](items.md) |
| *Track* (*Strecke*) | The number of laps, the gravity, and how long a kart waits until it is back on the road, see [The tab *Track*](#the-tab-track) |

- On a tab, press ← or → to open the next one. *Q* and *E* do the same from everywhere on the page.
- *Random*, *Defaults* and *Next* stay selected when you press *Q* or *E*. From a row, the selection moves to the new tab.
- Press ↓ or Enter to go to the settings of the tab. Enter on a value goes on to the next one, and from the last one to *Next*.
- Esc or *Next* (*Weiter*) takes you to the championship page.

Two buttons are below every tab. They change only the tab that is open:

| Button | What it does |
| --- | --- |
| *Random* (*Zufall*) | Draws the settings that you see on the tab (see below). |
| *Defaults* (*Standardwerte*) | Sets the tab as in the game. On *Tuning*, it sets the kart of 250 cc. |

### The keys R and Delete

Two keys change only what you selected. They work on all tabs, on the pages with the values of a
preset and in the lists of all presets. A small line below the title says what they do for the selected item. It names
only the keys that do something there.

| The line says | *Delete* brings back |
| --- | --- |
| *Del: Default* (*Entf: Standard*) | The game's value |
| *Del: as in preset* (*Entf: wie Vorlage*) | The value of the built-in preset that you opened |
| *Del: as saved* (*Entf: wie gespeichert*) | The value that you saved in your own preset |

| Selected | *R* | *Delete* (*Entf*) |
| --- | --- | --- |
| A row or a cell of a table | A random value, never the one it has now | The default value |
| The row of a preset | A random built-in preset | *250 cc* on *Tuning*, *Off* on the other tabs |
| A tab, or a button below it | The same as the button *Random* | The same as the button *Defaults* |
| A list of all presets | The same as its button *Random* | *250 cc* or *Standard* |
| A button on a page with values | Nothing | The same as the button *Reset* (*Zurücksetzen*) of that page |
| The button *Strengths* or *Variants* of an item | Nothing | The values of this item |

- On the page of a preset, *Delete* and the button *Reset* go back to the same values.
- A variant that the preset does not have goes back to the values of a new variant. The line says *Del: Default* there.
- A random value stays away from the extremes. For example, a size is between 50 % and 200 %, and a strength
  of an item is between 50 % and 400 % of the game's value.
- In the table of the variants, *R* never adds or deletes a variant. *Delete* on *New variant* (*Neue Variante*) or
  *Back* restores all variants of the item.
- On the name of a variant, *R* does nothing. *Delete* restores the name from the preset.
- Hold the key, and it still counts once. Press it again for another value.
- The keys do nothing while you type a name or while the game asks a question.

### The key C: one value for a whole column

*C* works in the tables: [*Drivers*](opponents.md#per-driver) (*Fahrer*), the [items](items.md) and their
[variants](items.md#variants). It gives the value of the selected cell to all cells of its column.

An example: you want all karts to have the size 150 %, but *Hank* 200 %.

1. Set the *Size* (*Größe*) of any driver to 150.
2. Press *C*. All sizes are now 150, also that of *You* (*Du*).
3. Set the size of *Hank* to 200.

- The line below the title shows *C: for all* (*C: für alle*) where the key works.
- It does not work on *No* in the column *On* (*An*), because at least one driver stays on.
- It does not work on *Auto*, the pace of the preset *Equal pace* (*Gleich schnell*).
- It does not work on the icon, the name or a single variant.
- *Reset* (*Zurücksetzen*) on the page of a preset brings all values of the preset back.

### Choose a preset

The first three tabs each have one row for a preset: *Preset* (*Vorlage*) on *Tuning*, *Per driver* (*Pro Fahrer*) on
*Opponents* and *Per item* (*Pro Item*) on *Items*.

- Press ← or → to choose another preset. The order is that of the list of all presets, with your own presets last. Behind the last one comes the first one again.
- *Per driver* and *Per item* start at *Off* (*Aus*). → switches them on. *Off* stands between the last preset and
  the first one.
- Press Enter to open the values of the preset. The line *Enter: Edit* (*Enter: Bearbeiten*) above the text reminds you. Esc takes
  you back to the tab.
- *All presets* (*Alle Vorlagen*) opens the list of all presets, with a text about each one.

When you changed the values of a preset and did not save them, the row shows the name of the preset
with *(changed)*, such as *Giants (changed)*. The lines under the button *Advanced*, the pause page and the result pages of a
championship show the same name. When you started from the game's values, it is only *Changed* (*Geändert*). ← and → move on from there too. The tab keeps your values, right after the preset that they came
from: press ← or → until you see them again.

- The tab keeps one set of values. When you change another preset and move on, the new values replace the old ones.
- The values are gone when you close the game while another preset is chosen. Save them as your own preset to keep them.

### The text of a tab

The text says what the chosen preset does. For example: *Computer karts at size 50 %, your kart as always*. The
name of the preset and the other settings are in the rows above. While *Per driver* or *Per item* is *Off*, the
text says what you can set on the tab. You see it while the cursor is on the tab, on the row of the preset or on a button. On other rows, a text explains the row.

- For *Tuning*, the text is only the gearing and every value that is not 100 %. The top speed is in the line below.
- For your own presets, it lists what differs from the game. First it says who takes part, such as *Without
  Hank* or *Only traps* (*Nur Fallen*: hole, fake box and X field). Then come the values of each driver or item:
  *Pumpkin: size 200 %, pace 150 %*. On *Items*, each item has its own line. Items with the same values share one.
- For values that you changed, it lists only your changes. The row names the preset you started from, such as
  *Giants (changed)*.
- For an item with your own variants, each variant shows its chance and its strongest change:
  *Fake box: 70 % Size 50 %, 25 % Size 200 %*.

The largest change comes first. Half as much counts the same as twice as much. When there is not enough
room, the text ends with the number of values that are missing, such as *+ 5 more*.

### The tab *Track*

The first two rows set how many laps each race of a championship has, and its gravity. The three rows below set how long a kart waits
until the game puts it back on the road. All of them hold in every class and for all karts. Only the *Reset key* is
for the players alone.

![tab Track](../screenshots/35-track.png)

| Setting | Values | Default | What it does |
| --- | --- | --- | --- |
| *Laps* (*Runden*) | 1 to 5 | 3 | How many laps a race has |
| *Gravity* (*Schwerkraft*) | *default* (*Standard*), 25 % to 300 % | *default* | How strongly everything on the track is pulled down |
| *Water / abyss* (*Wasser / Abgrund*) | *default* (*Standard*), *at once* (*sofort*), 0.5 s to 10 s | *default* | How long a kart waits after a fall into water or off the track |
| *Track border* (*Streckenrand*) | *at once* (*sofort*), 0.5 s to 10 s | *at once* | How long a kart waits after it touches the border of the track |
| *Reset key* (*Reset-Taste*) | *at once* (*sofort*), 0.5 s to 10 s | *at once* | How long your kart waits after you press the reset key |

- ***Laps*:** the race ends when you finish the last lap. The display in the race and the result page show all laps. The
  points stay the same.
- ***Laps* and achievements:** a win counts with any number of laps, from 1 to 5. *Comeback* needs a race of at
  least 2 laps, *Arch enemy* one of at least 3 laps. *Gift collector* and *Arch enemy* need every lap of the race. *A hundred against 49* needs the default of 3 laps ([Stats](stats.md#the-achievements)).
- ***Gravity*:** it holds for every kart and every loose object. *default* is the gravity of the game. In the tuning class, *default*
  is the value of your preset, and every other value replaces it ([Tuning class](tuning-class.md)). The preset itself does not change.
- ***Water / abyss*:** *default* is the time of the game, 1.1 to 1.4 s, depending on the driver.
- ***Track border*:** in the game, a kart that touches the border is back at once. With a time, it
  falls out of sight first, as in water.
- ***Reset key*:** with a time, your kart falls out of sight after the key press, and then it is
  back on the road. Press the key once. If you hold it, nothing more happens. The key does nothing
  while your kart falls or an item holds it.

When an item hits the kart before or during a fall, the later end counts, see [Hit](items.md#hit).
Time trials, duels and challenges always use the times of the game and ignore *Gravity* of this tab. In the tuning class, they use the gravity of the preset or the challenge. Time trials and duels always have three laps.

### Random

*Random* picks among the built-in presets, never the one you have now. The row and the text of the tab show at
once what you got. Press it again for another draw.

*Random* changes only what you see. When *Per driver* (*Pro Fahrer*) or *Per item* (*Pro Item*) is *Off*, it stays off and its preset stays
as it is.

It also draws the settings that no preset holds. Each value is as likely as the others:

| Tab | Setting | Drawn from |
| --- | --- | --- |
| *Opponents* | *Computer karts* (*Computer-Karts*) | 3, 4, 5, 6, 8, 10, 12, 15, 20 |
| *Opponents* | *Starting position* (*Startplatz*) | *by rank* (*nach Wertung*), *at the back* (*ganz hinten*) |
| *Opponents* | *Shortcuts* (*Abkürzungen*) | *Only you* (*Nur Du*), *Opponents too* (*Auch Gegner*) |
| *Opponents* | *Size* (*Größe*) | 50, 80, 100, 120, 150 or 200 % |
| *Opponents* | *Pace* (*Tempo*) | *default* (*Standard*), 80 % to 120 % in steps of 10 % |
| *Opponents* | *Improved drivers* (*Verbesserte Fahrer*) | 0 to 6 |
| *Track* | *Laps* (*Runden*) | 1, 2, 3, 4, 5 |
| *Track* | *Gravity* (*Schwerkraft*) | *default* (*Standard*), 50, 75, 125, 150 or 200 % |
| *Track* | *Water / abyss* (*Wasser / Abgrund*) | *default* (*Standard*), *at once* (*sofort*), 1 s, 2 s, 3 s |
| *Track* | *Track border* (*Streckenrand*), *Reset key* (*Reset-Taste*) | *at once* (*sofort*), 1 s, 2 s, 3 s |
| *Items* | *Box respawn* (*Neue Box*) | 1 s to 5 s in steps of 0.5 s |
| *Items* | *Special items* (*Spezial-Items*) | 0 % to 50 % in steps of 10 % |
| *Items* | *Size* (*Größe*), *Hit* (*Treffer*), *Time* (*Dauer*) | 50, 75, 100, 125, 150 or 200 % |

*Pace*, *Improved drivers* and *Size* of *Opponents* are drawn only while *Per driver* is *Off*. *Special items*, *Size*, *Hit*
and *Time* of *Items* are drawn only while *Per item* is *Off*. The tab hides them otherwise. The class stays as it is.

## Good to know

- Values that you changed and did not save as a preset would be lost. In that case the game asks
  first. It does not ask for the settings in the table above, because you can set each of them
  again with one row.
- The button *Defaults* only switches *Per driver* or *Per item* off. The values on their pages stay
  for the next time that you switch them on. A setting that is not open yet keeps its value too.
- Your own presets never change.

How the patch does it: [How it works](how-it-works.md#tuning-class).
