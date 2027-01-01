[← Overview](../README.md) · [All documents](README.md)

# Opponents: the computer karts

The page *Opponents* (*Gegner*) sets the computer karts of your championships. *Pace* (*Tempo*) sets how
fast they drive. *Computer karts* (*Computer-Karts*) sets how many race with you, from 1 to 49 or at random.
*Improved drivers* (*Verbesserte Fahrer*) gives them a racing line that a player drove.
*Starting position* (*Startplatz*) lets you start every race from the last place.
*Shortcuts* (*Abkürzungen*) lets the computer karts take shortcuts too. *Per
driver* (*Pro Fahrer*) gives each driver its own pace, kart size and strength in crashes.
*Size* (*Größe*) makes all karts bigger or smaller, yours too.
The values hold in every class.

## Where to find it

1. Go to the page *Select Championship* (*Meisterschaft wählen*), in any class.
2. Select the button [*Advanced*](advanced.md) (*Erweitert*), then the tab *Opponents*.
3. Change the values. *Next* (*Weiter*) or Esc takes you back to the championship page.

The button *Advanced* is there after you win your first championship. The settings behind it
open step by step (see [Unlocking](unlocking.md)). The switch *Everything unlocked* opens
all of them at once.

## The settings

![page Opponents](../screenshots/13-opponents.png)

| Setting | Values | Default | What it does |
| --- | --- | --- | --- |
| *Pace* | *default* (*Standard*), −50 % to 200 % in steps of 10 % | *default* | How fast the computer karts drive |
| *Computer karts* | *Random* (*Zufall*), 1 to 49 (two players: 1 to 48) | 6 | How many computer karts race with you |
| *Improved drivers* | 0 to 6 | 0 | How many of the six computer karts use the better line |
| *Starting position* | *by rank* (*nach Wertung*), *at the back* (*ganz hinten*) | *by rank* | Where you start in the races of a championship |
| *Shortcuts* | *Only you* (*Nur Du*), *Opponents too* (*Auch Gegner*) | *Only you* | Whether the computer karts take shortcuts |
| *Per driver* | *Off* (*Aus*), 15 presets, your own presets | *Off* | *Off*: *Pace*, *Improved drivers* and *Size* count for all karts. With a preset, each driver has its own values. |
| *Size* | 25 % to 400 % | 100 % | How big all karts are, yours too |

Press ← or →, or click an arrow, to change a value. The values hold in both championships of
every class. In a time trial, they have no effect.

### Pace

The game holds the computer karts back. Near you, they drive with part throttle. Each kart also
has its own strength. When they are in front of you, they slow down more. *Pace* sets how much
of this handicap stays:

| Pace | The computer karts |
| --- | --- |
| *default* | Drive with the pace of the class, see the next table |
| −50 % | Drive with half the throttle of 0 % |
| 0 % | Have the game's full handicap, as in the original game |
| 50 % | Have half of the handicap |
| 100 % | Have no handicap. They drive with full throttle, like you. |
| 150 % | Have full throttle, 1.5 times your engine power and a 7.5 % higher top speed |
| 200 % | Have full throttle, two times your engine power and a 15 % higher top speed |

The value *default* is different in each class:

| Class | *default* is |
| --- | --- |
| 50 cc, 100 cc, 150 cc | 0 % (the original game) |
| 200 cc | 50 % |
| 250 cc, Tuning | 100 % |

Above 100 %, the computer karts are faster out of corners and on straights. Your kart reaches
220 km/h in 250 cc.

### Computer karts

The game races with six computer karts, one of each driver. With fewer, the drivers are
drawn at random from those six at the start of a championship. With more, copies of these six
karts join the race. They have the names *Hank 2*, *Snowman 2* (*Schneemann 2*), *Hank 3* and
so on. A copy drives like its original: it has the same driver, strength and kart colour. With two
players, the game has five computer karts, and the copies repeat these five.

With *Random* (*Zufall*), every race draws a new number of computer karts, from 1 to 49 (two
players: 1 to 48). A championship keeps the number of its first race for all its races.

In a championship with more karts, every kart counts:

- The first race starts you from the last place, as in the game. From the second race on, the
  grid follows the standings of all karts.
- More places get points:

  | Karts in the race | Places with points | Points |
  | --- | --- | --- |
  | Up to 11 | 1 to 6 | 10, 8, 6, 4, 2, 1 (as in the game) |
  | 12 to 23 | 1 to 11 | 15, 12, 10, 8, 7, 6, 5, 4, 3, 2, 1 |
  | 24 to 49 | 1 to 16 | 20, 17, 15, 13, then 12 down to 1 |
  | 50 | 1 to 21 | 25, 22, 20, 18, then 17 down to 1 |

- The result pages show you and 6 computer karts at a time. ← and →, or a click on the orange arrows beside the page
  number, turn the pages. *Next* (*Weiter*) stays selected.

Item boxes give a kart the items of its place in a race of 7 karts. The last place of a large
field gets the items of the seventh place.

### Improved drivers

The game's computer karts drive along the middle of the road. They take each corner at a speed
that suits 150 cc. In the fast classes, they slide wide and the game must put them back on the
track.

An improved kart drives differently:

- It follows the line and the speed of a player's 250 cc time trials on that track.
- It brakes when it is faster than the player was at the same place.
- It stays on the road at the player's large shortcuts, unless you change [*Shortcuts*](#shortcuts).
- It brakes and steers around a slow kart in front of it.
- Without a power-up, it steers through an item box near its line (up to 0.4 road widths away)
  and does not brake for it. In a row of boxes, each kart has its own box, so karts that arrive
  together spread over the row.

Example: with 3, three karts use the better line, and three drive as in the game. 0 is the
original game.

The improved karts help most in 200 cc, 250 cc and the tuning class. In 50 cc and 150 cc, they
are about as fast as the game's karts. But the game must put them back on the track less often.

With more than six computer karts, the value still counts the six original karts. With 1 or more,
the copies also use the better line.

### Starting position

- *by rank*: the game's grid. You start the first race of a championship from the last place.
  From the second race on, the leader of the standings starts first.
- *at the back*: you start every race from the last place, also when you lead the standings.
  You must overtake the whole field again in each race. The computer karts start in the order of
  their standings.

With two players, both start at the back, in the order of their standings.

### Shortcuts

- *Only you*: the computer karts stay on the road, as in the game. You can take every shortcut.
- *Opponents too*: the computer karts also take shortcuts, on all eight tracks.

A computer kart does not take a shortcut each time:

- Each shortcut has its own chance. A safe one gets more karts than a narrow one.
- The place of the kart counts only at the end of the race. In the last lap, the first place takes a risky
  shortcut least often, and all places without points take it most often. In the lap before the last one, the
  place counts half. In earlier laps, all places have the same chance. A race of one lap is a last lap.
- Some shortcuts need a certain speed. A kart that is too slow or too fast stays on the road.
- Some shortcuts are too narrow or too steep for very large or very small karts. These karts stay on the road
  ([the sizes](#shortcuts-of-the-computer-karts)).
- *Mine* (*Bergwerk*) has a long shortcut, from about 20 % to 50 % of the lap. Most karts get through, but
  on average it saves them no time. A kart there can stand in your way.
- On *Egypt* (*Ägypten*), improved karts drive through the first shortcut in any case. It is part of their
  racing line. There, the setting changes only the other karts. Improved karts stay on the road there when they
  have very little grip, as in *Black Ice* (*Glatteis*), *Rally* (*Rallye*) and *Moon Ride*, or are larger than 150 %.
- Before a jump, the kart computes its own flight from its speed, weight, downforce and gravity. If it would
  not land safely, it stays on the road. This also covers extreme tuning values. A kart that is pushed
  after that can still fall.
- On *Factory* (*Fabrik*), the chance is lower while boxes and other movable things stand in the way. Slow
  karts then stay on the road.

A shortcut can go wrong for a computer kart, as for you. The kart then goes back to the road and
loses a few seconds. The setting holds for all drivers, also with *Per driver* on.

### Size

*Size* sets one size for every kart in the race: the computer karts and yours. With two players, it counts
for both of you. It goes in steps of 10 from 30 to 200 %, and in steps of 25 above it.

The weight of a kart follows its size. A kart of any size drives as fast as a normal one. What the size
changes in the race is described under [Per driver](#per-driver), at *Size*.

The row is there only while *Per driver* is *Off*. With *Per driver* on, each driver has its own size, and
the size of this row has no effect. In time trials and challenges, every kart has its normal size.

### Per driver

*Per driver* gives each driver its own values:

1. Move to the row *Per driver* and press → until you see the preset that you want.
2. Press Enter if you want to change its values. Esc takes you back.

The button *All presets* (*Alle Vorlagen*) below the row opens the list of all presets. Enter chooses one and
switches *Per driver* on.

![list of presets](../screenshots/26-character-presets.png)

The list has four columns: the presets by what they change (*Pace*, *Size* and *Drivers*), then *Own* (*Eigene*) with
your own presets. Your choice is green. Below the list, a text describes the entry under the cursor.

*Random* (*Zufall*), left of *Edit*, picks one of the built-in presets at random, never the one that you
have now. The list jumps right to it, and it is your choice as if you had selected it. Select
*Random* again for another one.

*Edit* (*Bearbeiten*) opens the page with the values of each driver. Its title shows the chosen preset, and
*(changed)* (*(geändert)*) behind it when you change a value.

![page Drivers](../screenshots/25-characters.png)

The page has one row for each driver and five columns:

| Column | Values | Default | What it does |
| --- | --- | --- | --- |
| *On* (*An*) | *Yes* (*Ja*), *No* (*Nein*) | *Yes* | Whether this driver races as a computer kart. One driver always stays on. |
| *Pace* (*Tempo*) | as *Pace* above | *default* | How fast this driver is |
| *Improved* (*Verbessert*) | *Yes*, *No* | *No* | Whether this driver uses the better line of *Improved drivers* |
| *Size* (*Größe*) | 25 to 400 (percent) | 100 | How big the kart of this driver is |
| *Strength* (*Stärke*) | *as Size* (*wie Größe*), 25 to 400 (percent) | *as Size* | How heavy this driver's kart is in a crash |

*Size* and *Strength* go in steps of 10 from 30 to 200 %, and in steps of 25 above it.

To change a value:

1. Move to its cell with the arrow keys.
2. Press Enter. The cell opens and shows arrows (◀ ▶). *Yes* and *No* change at once.
3. Press ← or → to change the value, then Enter or Esc to close the cell.

With the mouse, click an arrow of the cell. Page Up, Page Down, Home and End change a value
without opening its cell (see [Tuning class](tuning-class.md#where-to-find-it)). [*R* and *Delete*](advanced.md#the-keys-r-and-delete) give the
cell a random value or its default. [*C*](advanced.md#the-key-c-one-value-for-a-whole-column) gives its value to the whole column.

The last row, *You* (*Du*), has only *Size* and *Strength*. It sets them for your own kart. With two
players, it sets them for both players' karts.

While *Per driver* is on, the page *Opponents* hides *Pace* and *Improved drivers*. The text
of the tab then shows the computer karts, the preset and what it does (see
[Advanced](advanced.md#the-text-of-a-tab)). The hidden rows have no effect. Their values are back when you switch
*Per driver* off. The pause page shows the name behind the other changed settings, for example *Opponents: karts 49, Pros*.
Copies of a driver drive with its values.

With *On*, the computer karts have only the drivers that are on. Your own driver counts
too. Copies of these drivers fill the rest of the grid. For example, with only *Moorfrosch*,
*Snowman* and *Hank* on, a race of 13 karts has four karts of each. With all drivers on, a
race of 7 karts has the 6 other drivers, as in the game. From the 8th kart, your own
driver also joins, as *Moorhuhn 2*.

**Presets.** A preset sets all values of the page: *On*, *Pace*, *Improved*, *Size*, *Strength* and *You*.

| Preset | What it sets |
| --- | --- |
| *Standard* | The opponents as in the game. *Improved* is off. |
| *Equal pace* (*Gleich schnell*) | Each driver gets the *Pace* that brings its top speed to that of the fastest one. The game computes it at the start of every race, for the class or the tuning values of that race, so it fits every class and every tuning. The column *Pace* shows *Auto*. In 250 cc the light karts reach the speed wall first and stay up to 6 % apart. |
| *Rival* (*Rivale*) | *Snowman* drives at 200 %, the others at *default* |
| *Reversed* (*Umgekehrt*) | The slow drivers are fast, the fast ones slow: *Kröt* at 200 %, down to *Moorhuhn* at 50 % |
| *Pros* (*Profis*) | All drivers are at 150 %. This preset is a condition of the achievement *Pros*. |
| *Giants* (*Riesen*) | All computer karts at size 400 %. Your kart stays at 100 %. |
| *Dwarfs* (*Zwerge*) | All computer karts at size 25 %. Your kart stays at 100 %. |
| *David and Goliath* (*David gegen Goliath*) | All computer karts at size 200 %, your kart at 50 %: the sizes of the achievement of the same name |
| *Snowmen* (*Schneemänner*) | Only *Snowman* is on. All computer karts are snowmen. |
| *Chaos* | Each driver has its own size and *Pace*. |
| *Goliath* | Your kart at size 200 %, all computer karts at size 50 %: the opposite of *David and Goliath* |
| *Bullies* (*Rempler*) | All computer karts at size 50 % with *Strength* 200. Your kart has size 100 % and *Strength* 50. |
| *Half and half* (*Halb und halb*) | *Moorhuhn*, *Moorfrosch*, *Snowman* and *Hank* are improved, with *Pace* and size 120 % and *Strength* 100. The other three are as in the game. |
| *Chicken duel* (*Hühner-Duell*) | Only *Moorhuhn* and *Lesshuhn* are on. |
| *Mouse + elephant* (*Maus und Elefant*) | The *Pace* of *Reversed*. The fast drivers are small and the slow ones large: *Moorhuhn* has size 200 %, *Kröt* 50 %. |

The presets set every driver on, improved, at *default* and at size 100 %, unless the table says
otherwise. *Strength* is *as Size*, unless the table says otherwise. When you change a value of *Equal pace*, the *Pace* values are then fixed: 100, 100, 150,
120, 100, 180 and 110 % (*Moorhuhn* to *Hank*), a fit for 150 to 250 cc.

Until you save your changes, the column *Own* shows them as *Changed* (*Geändert*). They count in
the race too, but they are gone when you choose another preset.

**Own presets.** You can keep 8 presets of your own in the column *Own* (*Eigene*), as in the
[tuning class](tuning-class.md#own-presets):

1. Choose a preset, select *Edit* and change the values.
2. Select *Save a copy* (*Kopie speichern*). The values go into the first free slot, and the name page opens.
3. Type a name of up to 15 characters and press *Next*, or press Esc to keep *Custom N* (*Eigene N*).

Two presets of this list cannot have the same name ([which names are taken](tuning-class.md#own-presets)).

An own preset saves itself when you leave its page. Until then, *Reset* (*Zurücksetzen*) takes your
changes back. The button *Back* is called *Save* (*Speichern*) as long as
there are changes. *Save a copy* saves the values as another own preset, *Rename*
(*Umbenennen*) changes the name, and *Delete* (*Löschen*) empties the slot after a question. When all
8 slots are full, *Save a copy* tells you to delete one first.

**Size.** *Size* makes the whole kart bigger or smaller: the kart and its driver, the wheels and
springs, the box with which it hits walls and other karts, and its weight. A kart at 200 % is
twice as long, wide and high, stands on wheels twice as big and weighs twice as much. Its engine
is twice as strong too, so it accelerates and reaches the same top speed as a kart of normal
size, in every class and tuning. In a crash it pushes lighter karts aside (*Strength* can change this, see below). A kart at 50 % is half as
big and half as heavy. Every size steers like a kart of normal size: a short or a long
press of the key turns a small, a normal and a big kart by about the same angle, in every class and
tuning. The camera behind a bigger kart moves back and up with its size, so your kart fills as
much of the picture as at 100 %. Behind a smaller kart, the camera comes down and closer less
than the kart shrinks, so you still see the road ahead: at 50 %, it is at 71 % of its height
and distance. A wall or a crash can bring the camera close to the driver. It then goes back to
its place in about a second, at every size. Above 200 %, it comes only as close as the wall needs, for
example in the tunnel of *Mine* (*Bergwerk*).
Items hit a kart, and a kart takes item boxes, at a distance that grows with its size: the
item's own part of that distance stays, the kart's part changes with the size. A kart of any
size can take every item box and is hit by every item, and a big kart is not hit by the items
it drops itself. The shield and the siren's light on a kart
and its shadow have its size too. Computer karts steer round a big kart from farther away.
At the start of a race, big karts stand farther apart, so that they do not stand in each other.
On *Sumpf*, the water lies close under the road at the low bridge, in the shortcut and near the
start, and on *Ägypten* under one piece of road. The patch makes it count as a little deeper on
both tracks, in every mode and class. So karts
that press hard on the road are not put back while they drive on it: big karts, and karts with a
lot of downforce, weight or gravity. A kart that leaves the road still goes into the water. The
sizes of this page count only in championships, while
*Per driver* is on. In time trials and challenges, every kart has its normal size.

**Strength.** *Strength* sets how heavy a kart is when it hits another one, without a change of its
size. A strong kart keeps more of its speed in a crash and pushes the other one farther away. A
weak kart is pushed away itself. With *as Size*, a kart at size 200 % is twice as heavy, and one at
50 % half as heavy. With a number, the size no longer matters for the weight: a small kart at
*Strength* 200 is as heavy as a big one. The value is a percentage of the weight that the driver's kart has in the
original game. The karts are not equally heavy there. The lightest one weighs
about a quarter less than the heaviest, so two karts at 100 can still differ.

A kart alone on the road drives the same at every *Strength*: it accelerates, steers and brakes as
before and reaches the same top speed. *Strength* counts in the same races as *Size*.

### Highscores

A championship with your own settings of *Opponents* gets its own highscore lists. There is one
list for each class and championship, for example *250 cc: custom settings* (*250 cc: eigene
Einstellungen*) in the highscore browser, after the six classes. Your own settings are:

- a number of *Computer karts* other than 6,
- with *Per driver* off: a *Pace* other than *default*, or a *Size* other than 100 %,
- with *Per driver* on: a driver with its own *Pace*, a driver that is off, a
  *Size* other than 100, or a *Strength* other than *as Size*,
- another number of laps, another gravity or another time on the tab [*Track*](advanced.md#the-tab-track) than the game's,
- item settings other than the game's (see [Items](items.md#where-the-settings-count)).

*Starting position*, *Shortcuts* and *Improved drivers* count as the game's race. Those results go into the
usual lists, as do all records from earlier versions. The grey line below the button
[*Advanced*](advanced.md#where-to-find-it) tells you so before the race.

The result pages of such a championship say so next to the class, such as *250 cc, custom
settings* (*250 cc, eigene Einstellungen*).

## Good to know

- **Stuck karts.** In 200 cc, 250 cc and the tuning class, a computer kart that makes no progress
  for 5 seconds goes back to the middle of the road. In 50 cc, 100 cc and 150 cc, this rule
  holds only after you change *Pace* or *Improved drivers*, or with *Shortcuts* at *Opponents too*. For your own kart, only the game's rule
  holds: the game puts your kart back after about 4 seconds without movement.
- **Gas.** In every class, a computer kart gives less gas while its nose lifts, and none while
  its front wheels are off the ground with the nose up. A computer kart that lies on its back for
  1 second goes back to the road. This matters with strong presets like *Maximum Energy* (*Maximale Energie*). In
  the classes, the karts drive as before.
- **Pause page.** In a championship race, the pause page (Esc) shows what you changed on the tabs, with the
  same lines as below the button [*Advanced*](advanced.md#where-to-find-it). When everything is as in the game,
  it has no line about them.
- **Tuning presets** do not change the values of *Opponents*.
- **Achievements.** Four achievements belong to this page: *A hundred against 49* (*Hundert gegen
  49*), *Head to head* (*Kopf an Kopf*), *Pros* (*Profis*) and *David and Goliath* (*David gegen
  Goliath*). What each one asks for: [Stats and achievements](stats.md).
- **A long grid.** With many karts, the back of the grid can stand behind the start line, for
  example on Egypt (*Ägypten*). The race counts these karts from behind the
  line, so the positions are right from the start. Before 1.14 the race counted them as one lap ahead, and
  some karts at the very back waited about one lap before they drove.
- **Times on the result page.** The race ends when the last player is through. The game then
  works out a time for each computer kart that is still on the road: it drives the rest at the
  mean pace it had so far. So a kart that is a lap back gets a time about a lap later. Before 1.14
  such a kart could be shown less than a second behind you. A kart that has driven less than one
  lap gets a time as if it drove at a third of the winner's pace.
- **Frame rate.** More karts need more of your PC. On the test PC, the game ran at 200 FPS with
  25 karts and at 179 FPS with 49 karts (see *Details*).
- **Not tested:** improved karts in 100 cc and 200 cc, and in the tuning class with values other
  than those of 250 cc.
- **Old saves:** a save from patch 1.9 or older starts with *default* and 0.
- **Small karts roll over more.** In 250 cc, 7 karts all at 50 % rolled over 20 times in four
  races of a minute, against 4 at 100 %: a small kart feels the bumps of the road more.
- **Very small and very big karts are slower with *Formula 1*.** That tuning drives on its rear wheels, and
  karts of 25 % and 400 % keep their nose lower. In 250 cc, they are as fast as a kart of 100 %.

## Details

This section is for players who want the numbers.

**Computer karts.** Test races on Egypt in 150 cc, 45 seconds each, on one PC: 200 FPS with 25
karts, 197 FPS with 37 karts and 179 FPS with 49 karts. A race with 50 karts loaded in 1.5
seconds. The game's physics holds at most 50 karts. So the limit is 49 computer karts and you.

**Pace.** Below 0 %, the karts get less throttle: half at −50 %. Above 100 %, they get more
pull, two times at 200 %, on top of the pull of the class and of power-ups. Up to version 1.13
*Pace* went down to −100 %; there the karts had no throttle and crept at walking pace.
Races with those versions on the first track (250 cc, mean speed of the six computer karts,
units per second):

| Pace | −100 % | −50 % | 0 % | 50 % | 100 % | 150 % | 200 % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Speed | 10.2 | 38.3 | 43.6 | 46.7 | 49.0 – 49.8 | 51.1 | 51.1 |

In 150 cc, *Pace* 100 % made the six karts 6 % faster than *default*.

**Top speed above 100 %.** Since 1.12, *Pace* above 100 % also raises the top speed of the
computer karts: by 7.5 % at 150 % and by 15 % at 200 %, as much as the turbo can (*Turbodose*). Races in
250 cc on three tracks (0, 3, 7), 90 s each, 200 FPS with the 60 FPS switch, speed over the
ground (99th percentile of each kart):

| Pace 200 %, 250 cc | 1.11 | 1.12 |
| --- | --- | --- |
| Speed of the game's computer karts | 225 km/h | 250 km/h |
| Speed of six improved karts | 222 km/h | 233 km/h |
| Laps of six improved karts in 90 s, tracks 0 / 3 / 7 | 2.17 / 1.11 / 1.66 | 2.30 / 1.16 / 1.63 |

A kart that is not improved crashes more at this speed. It gains no laps. The improved karts brake
before corners and gain up to 6 %.

**The tables of the improved karts.** For each track, a table holds the player's speed and place
across the road at 256 places of the lap. An improved kart brakes when it is faster than 110 %
of the player's speed. In the tuning class, this limit changes with *Gearing* (*Übersetzung*).

- First test: 250 cc at 200 FPS with *60 FPS driving physics* (*60-FPS-Fahrphysik*), all 8 tracks, 60 seconds each. The
  improved karts drove 3 to 5 % farther than the game's karts. The game put them back on the
  track less often.
- Races of improved karts against each other then corrected the tables at 5 places on 4 tracks
  (Moorhuhn X, Egypt, Factory, Swamp). There, a kart now takes another line or a lower speed
  than the player. At 2 places (Factory, Swamp), it ignores a speed limit that the game sets for
  its own karts.
- 12 races for each track, new tables against old tables: 5 % farther on Egypt, 9 % farther
  on Swamp. On Moorhuhn X and Factory, only the corrected places got faster.
- 50 cc and 150 cc: 3 improved karts against 3 of the game's, 3 tracks, 90 seconds, 18 kart
  races for each side. Distance: +0.6 % in 50 cc, +3.7 % in 150 cc. Both are inside the
  differences between races. The game put an improved kart back 0.6 times for each race in
  50 cc (game's karts: 1.0), and 0.8 times in 150 cc (game's karts: 1.2).

**A slow kart in front.** When a kart in front drives at less than half the speed, an improved
kart brakes. It arrives at most 15 units/s faster than the slow kart. Its path also moves 0.4
road widths to the side. It starts this 20 units before a slow kart of normal size, 5 units
before one of 25 % and 80 units before one of 400 %. The game's karts move only 0.15 road widths
to the side, from 1.5 units before, and do not brake. Without this rule, an item
that stopped one kart also stopped the karts behind it. Test: 33 races with the rule and 33
without it (250 cc, six improved karts, all 8 tracks, 120 seconds each). Pile-ups of 3 or more
karts went from 30 to 12. Stops for each kart went from 2.7 to 2.3. The distance did not change
measurably. No test had a player in the race.

**Stuck karts.** The game's own rule puts a kart back only when it moves less than 1 unit in 1
second. A kart that pushed against an obstacle could stay there for a minute or longer. Some
tracks also have side areas with their own place to put a kart back. A computer kart did not
find the way out of these areas. On Factory, under the bridge, one kart drove into the same pit
every 3 seconds until the race ended. Now the patch always puts a computer kart back on the
road. Test races on Factory (250 cc, 120 seconds): the longest time without progress went from
82 to 21 seconds. The time that a kart stood still went from 17 to 10 seconds. On the other
tracks, the rule changes little.

**Strength** (1.14). A kart drives straight into the back of a standing one at 24 units per second,
250 cc, both at size 100 %, the mean of 2 or 3 crashes:

| *Strength* of the moving kart | *Strength* of the standing kart | The moving kart loses | The standing kart gains |
| --- | --- | --- | --- |
| 100 | 100 | 10.7 | 11.9 |
| 200 | 100 | 7.7 | 15.6 |
| 200 | 50 | 4.9 | 18.5 |
| 50 | 100 | 13.9 | 8.0 |
| 50 | 200 | 16.5 | 5.6 |

Alone on the road, karts at *Strength* 50, 100 and 200 reach 14.1 to 15.2 units per second after 0.5
seconds, 27.5 to 29.3 after 1 second, 48.1 to 48.8 after 2 seconds and 54.6 to 54.7 after 90 units
of road. One and the same kart differs as much from start to start.

**Size** (1.14). A kart of size s (2 at 200 %) has s times the length, wheel size and weight.
The diff ratio is s times as long too, so the engine turns as fast at a given speed and the drive
grows with the weight; the springs sag s times as far, and the kart turns about its axes as fast
as at 100 %. Test races of 60 seconds with 7 karts, all at one size, every kart driven by the
computer, on Moorhuhn X, Winter, Island (*Insel*) and Egypt, at 60 FPS. Laps per kart, the
mean of the four tracks:

| Class | 50 % | 100 % | 200 % |
| --- | --- | --- | --- |
| 150 cc | 0.84 | 0.84 | 0.82 |
| 250 cc | 0.96 | 1.01 | 1.00 |

The 150 cc row is from a test version with the same lock at every size; in 250 cc, that version
gave 0.99, 1.05 and 0.92: the karts at 200 % lost time in the bends. In 250 cc, the karts at
50 % rolled over 20 times in the four races, against 4 at 100 % and 1 at 200 %. The karts were
put back on the track 36, 31 and 36 times.

On a standing start in 250 cc (Egypt), the three sizes had the same speed after 0.5, 1, 1.5 and
2 seconds within 3 units/s, about as much as two starts at 100 % differ, and they lifted the
nose as often. Before the final version, a kart
at 200 % stood its nose up much more, and a kart at 50 % reached only 54 instead of 61 units/s,
because its smaller springs let the chassis drag on the road. With *Maximum Energy*, karts of
every size flip and crash a lot, as at 100 %.

The speed on a level road, 1.2 seconds after 40 units/s at full throttle. *Before* is
the version in which the chassis of a small kart dragged on the road sooner and that of a big one
later. A dash was not measured:

| Tuning | 50 % before | 50 % | 100 % | 200 % before | 200 % |
| --- | --- | --- | --- | --- | --- |
| *250 cc* | – | 54.7 | 54.7 | – | 54.7 |
| *300 cc* | 60.5 | 63.6 | 63.6 | 66.0 | 63.9 |
| *Formula 1* | 69.3 | 67.5 | 66.3 | 65.0 | 65.5 |

A kart that rides on its rear wheels is the exception: how long a wheelie lasts depends a little on
the size, and on chance. So standing starts with *Formula 1* can differ. A big kart is also wider:
computer karts at 200 % hit the walls in narrow bends more often. In *300 cc* on Egypt that cost
them about a fifth of their laps, although they drove as fast in between.

The sizes from 25 to 400 % came later (1.14). Speeds after a standing start on Egypt, 1.5 and 2.5
seconds after the start in 250 cc, and 60 units after the start with *Formula 1* (units/s):

| | 25 % | 100 % | 300 % | 400 % |
| --- | --- | --- | --- | --- |
| *250 cc*, after 1.5 s | 35.1 | 36.5 | 37.5 | 34.6 |
| *250 cc*, after 2.5 s | 63.5 | 64.0 | 64.1 | 63.2 |
| *Formula 1*, after 60 units | 75.5 | 88.1 | 89.9 | 76.4 |

The steering, measured on the start of Moorhuhn X with the tuning *Formula 1* at 45 units/s: how
far the kart turned after a short press of the key, and 0.5 seconds into a long one (degrees).
*Before* is the first version, which gave each size another full lock (atan(s × tan(lock))). It
fitted only at full lock and low speed:

| Press | 50 % before | 50 % | 100 % | 200 % before | 200 % |
| --- | --- | --- | --- | --- | --- |
| 0.1 s | 6.2 | 3.6 | 3.6 | 1.9 | 3.6 |
| 0.2 s | 23.4 | 13.4 | 13.4 | 7.1 | 13.4 |
| Held, after 0.5 s | 73 | 59 | 59 | 32 | 48 |

In 250 cc at 35 units/s, a held key turned the kart at 100 % by 44 degrees in 0.5 seconds. At 200 %
it was 34 before and is 44 now.

How near (from the kart's centre, along the road, in steps of 0.1 units) an item box or an item
must come to a kart standing on the grid of Egypt, at the height where each lies in the game. In
front of the kart and beside it gave the same distance, ±0.1. *Own* means that the kart was hit
by the item it dropped itself:

| | 50 % | 100 % | 200 % |
| --- | --- | --- | --- |
| Item box: normal reach | 0.7 | 0.8 | 0.9 |
| Item box: reach × size | never | 0.8 | 1.9 |
| Item box: now | 0.5 | 0.8 | 1.5 |
| Fakebox: normal reach | 0.7 | 0.8 | 0.9 |
| Fakebox: reach × size | never | 0.8 | own |
| Fakebox: now | 0.4 | 0.8 | 1.5 |
| X-Feld: normal reach | 1.9 | 1.9 | 1.9 |
| X-Feld: reach × size | 0.9 | 1.9 | own |
| X-Feld: now | 1.6 | 1.9 | 2.5 |
| Wurfloch: normal reach | 1.5 | 1.5 | 1.5 |
| Wurfloch: reach × size | 0.5 | 1.5 | own |
| Wurfloch: now | 1.2 | 1.5 | 2.1 |

*Reach × size* was the first version (1.14-pre52 and 53). Driving at 27 units/s, no kart was hit
by its own Fakebox, X-Feld, or the Wurfloch or Glibberkugel thrown back, at any size; the
first version's kart at 200 % was hit by its own X-Feld after 2 seconds. A Wurfloch thrown
forward lands in front of the kart, which drives into it after 0.8 seconds at every size, as
at 100 %.

**Gas** (1.13). With *Maximum Energy*, the game's computer karts gave full gas from the start.
Below 60 units/s (216 km/h), their nose was up in 50 % to 90 % of the time, and most flips were
over the tail. The test races: 90 seconds, six computer karts, 200 FPS with
*60 FPS driving physics*, on Moorhuhn X, Egypt and Swamp, one to three races for each track and
side. Laps for each kart and race, without → with the rule:

| Preset, karts | Moorhuhn X | Egypt | Swamp | All three |
| --- | --- | --- | --- | --- |
| *Maximum Energy*, game's karts | 2.73 → 3.06 | 0.54 → 1.21 | 0.66 → 1.75 | +88 % |
| *Maximum Energy*, six improved karts | 1.60 → 2.94 | 0.52 → 1.15 | 0.61 → 1.75 | +126 % |
| *Formula 1* (*Formel 1*), game's karts | 2.63 → 2.61 | 1.37 → 1.33 | 1.65 → 1.62 | −2 % |
| *Madness* (*Wahnsinn*), game's karts | 2.08 → 2.12 | 1.18 → 1.09 | 1.52 → 1.68 | +2 % |
| 250 cc, game's karts | 2.00 → 2.00 | 0.99 → 1.02 | 1.64 → 1.61 | 0 % |

The flips of the game's karts with *Maximum Energy* went from 12 to 6 per kart and minute on
Egypt and from 14 to 4 on Swamp. Most flips that are left happen in fast bends, over the side.
Three races of *Formula 1* without the rule differed by up to 2 %, so the results for *Formula 1*,
*Madness* and 250 cc are inside the differences between races. The rows of the improved karts,
*Madness* and 250 cc come from a first version of the rule, which also cut the gas in every
jump. *Madness* had one race for each track and side.

### Shortcuts of the computer karts

The table comes from test races in 250 cc with *Opponents too* (170 seconds, 200 FPS with
*60 FPS driving physics*): 8 races with 50 karts and 20 with 7 karts for all tracks except Mine, and
17 races on Mine (the long shortcut: 8 races). All shares count every kart that passes the entry. *Meant* is the mean chance by the
lap and the place. *Takes it* is the share that turned in. *Gets through* is the share that
came to the end of the shortcut. *Sizes* are the kart sizes that take it.

| Shortcut (place in the lap) | Sizes | 50 karts: meant, takes it, gets through | 7 karts: meant, takes it, gets through | Main reason to stay on the road |
| --- | --- | --- | --- | --- |
| Moorhuhn X, 52 % | up to 130 % | 46 %, 46 %, 36 % | 40 %, 47 %, 42 % | |
| Winter, 7 % | up to 250 % | 61 %, 48 %, 47 % | 55 %, 46 %, 44 % | too slow (8 %) |
| Island (*Insel*), 2 % | up to 130 % | 60 %, 53 %, 42 % | 56 %, 48 %, 46 % | too fast (9 %), too slow (8 %) |
| Island, 90 % | up to 200 % | 36 %, 29 %, 18 % | 34 %, 15 %, 12 % | too slow (12 %) |
| Egypt (*Ägypten*), 15 % | all | 55 %, 56 %, 54 % | 54 %, 51 %, 49 % | |
| Egypt, 23 % | up to 160 % | 54 %, 57 %, 47 % | 50 %, 42 %, 42 % | |
| Factory (*Fabrik*), 14 % | up to 100 % | 27 %, 43 %, 24 % | 21 %, 18 %, 14 % | too slow while things stand in the way (29 %) |
| Mine (*Bergwerk*), 8 % | all | 56 %, 50 %, 47 % | 53 %, 47 %, 47 % | too slow (9 %) |
| Mine, 12 % | 50 to 200 % | 62 %, 60 %, 44 % | 57 %, 58 %, 48 % | no safe jump (8 %) |
| Mine, 19 %, the long one | up to 150 % | 46 %, 33 %, 19 % | 40 %, 37 %, 31 % | a failed try just before (20 %) |
| Castle (*Burg*), 57 % | 50 to 130 % | 60 %, 52 %, 47 % | 56 %, 67 %, 61 % | |
| Swamp (*Sumpf*), 55 % | all | 40 %, 35 %, 31 % | 35 %, 43 %, 41 % | |
| Swamp, 21 % | all | 61 %, 56 %, 45 % | 56 %, 61 %, 52 % | too slow (3 %) |

- The share on Factory is above the meant one because the chance rises when the way is free.
- The share on Mine at 12 % counts a kart as turned in when it starts to line up for the jump on the road.
- The row of Egypt at 15 % is from before the improved karts had a line of their own there.

**Sizes.** Each shortcut had races with 50 karts of 25, 50, 70, 100, 200, 300 and 400 %, without
contact between the karts. Where 200 % did not work, 130 and 160 % followed. A size may take
a shortcut when at least half of the karts get through and the average loss is at most
2 seconds. The jump on Mine at 12 % is different: only half of the karts of 100 % get over it. There, a size may
take it when it saves time on average. The long one on Mine
may cost more than 2 seconds. It had more races of its own, also
with contact between the karts: at 150 %, 59 % of the tries got through, at 170 % 45 %, from 250 % none.

How the patch does it: [How it works](how-it-works.md#gegner-the-computer-karts).
