[← Overview](../README.md) · [All documents](README.md)

# Items

The page *Items* changes the items (power-ups) of your championships. You set how soon an item
box comes back, how often an item is a special one, three times as strong, and how long placed
items stay on the track. With *Per item* (*Pro Item*), each item gets its own share and
strengths. The settings hold for you and for the computer karts.

## Where to find it

1. Go to the page *Select Championship* (*Meisterschaft wählen*), in any class.
2. Select the button *Items*, below *Opponents* (*Gegner*). The line below the button shows
   *Special items* and *Box respawn*, such as *Special: 0 %, Box respawn: 3 s*. With
   [*Per item*](#per-item) on, it shows the chosen preset or *Custom* (*Eigene*) first, such as
   *Custom, Box respawn: 1 s*.
3. Change the values. *Back* (*Zurück*) or Esc takes you back to the championship page.

The button is there when the button *Opponents* is there: after you unlock the tuning class, or
while the switch *Everything unlocked* is on (see
[Unlocking](engine-classes.md#unlocking-every-class)).

![page Items](../screenshots/27-items.png)

## The settings

| Setting | Values | Default | What it does |
| --- | --- | --- | --- |
| *Box respawn* (*Neue Box*) | 1 s to 5 s in steps of 0.5 s | 3 s (as in the game) | How soon an item box comes back after a kart took it |
| *Per item* (*Pro Item*) | *Off* (*Aus*), *On* (*An*) | *Off* | *On*: each item has its own settings. A button *Items* replaces *Special items*. |
| *Special items* (*Spezial-Items*) | 0 % to 100 % in steps of 10 % | 0 % (as in the game) | How often an item that a kart gets is a special one |

Press ← or →, or click an arrow, to change a value. The values hold in both championships of
every class.

### Special items

A special item is three times as strong as the normal item:

- The black hole (*Wurfloch*), the X-field (*X-Feld*), the fake box (*Fakebox*) and the slime
  ball (*Glibberkugel*) look three times as large and hit from three times as far.
- The shield (*Schutzschild*), the power can (*Turbodose*) and the siren (*Blaulicht*) last three
  times as long.
- The homing missile (*Lenkrakete*) flies three times as long and looks for a kart from three
  times as far.

While you hold a special item, its icon at the top left is 1.5 times as large. It sits on a gold
square and has a light gold tint. On the track, a special item looks as the normal one, three times
as large.

Your own special item cannot hit you in its first 1.5 s, so you can drive through the black hole
you just threw. After that it hits you like every other kart. A special item that you drop
behind you lands farther back: 7 to 10 units instead of 2 to 3, out of its reach and behind the
camera. A normal item works as in the game.

### Per item

With *Per item* on, the button *Items: Standard* takes the place of *Special items*. It opens a
list of presets and your own values (*Custom*, *Eigene*):

![list of item presets](../screenshots/28-item-presets.png)

| Preset | What it does |
| --- | --- |
| *Standard* | The items as in the game: drawn by place, every strength 100 % |
| *All equal* (*Alle gleich*) | Every item equally often, on any place |
| *Attack only* (*Nur Angriff*) | Only homing missile, slime ball, black hole, fake box and X-field |
| *Speed only* (*Nur Tempo*) | Only siren and power can |
| *Strong items* (*Starke Items*) | Every strength 200 %, the items by place |
| *Weak items* (*Schwache Items*) | Every strength 50 %, the items by place |
| *Chaos* | Every item equally often, 30 % special items, large items that reach far and last long, short hits |

*Random* (*Zufall*), under *Custom*, picks one of the presets at random, never the one that you
have now. The list jumps right to it, and it is your choice as if you had selected it. Select
*Random* again for another one.

Select a preset to use it. Select *Edit* (*Bearbeiten*) to see and change the values in a grid
with one row for each item. A change to a preset makes it *Custom*, with the values that you
see. Your own values stay while you try a preset: select *Custom* to get them back.

![grid of the items](../screenshots/29-item-grid.png)

The grid has three columns:

| Column | Values | Default | What it does |
| --- | --- | --- | --- |
| *Share* (*Anteil*) | 0 to 100 in steps of 5 | 0 | How often a kart gets this item. The shares count against each other: 10 and 30 give the second item three times as often. The % behind the share is the item's part of all items. With all shares 0, the game draws the item by your place, and the column shows *rank* (*Platz*). |
| *Special* (*Spezial*) | 0 % to 100 % in steps of 10 % | 0 % | How often this item is a special one. It takes the place of *Special items*. |
| *Strengths* (*Stärken*) | *as in the game* (*wie im Spiel*), *changed* (*geändert*) | *as in the game* | A button: Enter or a click opens the item's strengths. |

The line under the grid names the strengths of the selected item that differ from the game's,
such as *Fake box: Size 200 %, Hit 1.5 s*.

#### Strengths

The page of an item's strengths has one row for each strength that fits the item, and explains
the selected one below the rows. *Back* or Esc takes you back to the grid, on the same item.

![strengths of an item](../screenshots/30-item-strengths.png)

| Strength | Values | Default | What it does | Items |
| --- | --- | --- | --- | --- |
| *Size* (*Größe*) | 0 % to 400 % in steps of 25 % | 100 % | How far the hit reaches and how large the item looks | Slime ball, black hole, fake box, X-field |
| *Time* (*Dauer*) | Seconds, in steps of 1 s, see the next table | As in the game | How long the item works for your kart | Siren, shield, power can |
| *Push* (*Schub*) | 0 % to 400 % | 100 % | How much faster the item makes your kart | Siren, power can |
| *Hit* (*Treffer*) | Seconds, in steps of 0.5 s, see the next table | As in the game | How long a hit stops a kart, see [Hit](#hit). | Homing missile, slime ball, black hole, fake box, X-field |
| *Reach* (*Reichweite*) | 0 % to 400 % | 100 % | How far the item flies or looks for a kart | Homing missile, slime ball, black hole |
| *Lying* (*Liegezeit*) | *Never* (*Nie*), 5 s to 60 s in steps of 5 s | *Never* (as in the game) | How long a placed item stays on the track. *Never*: until a kart drives into it. | Black hole, fake box, X-field |

Each item has its own time in the game. You can set it from 0 s to four times that time:

| Item | Strength | As in the game | Longest |
| --- | --- | --- | --- |
| Siren | *Time* | 8 s | 32 s |
| Shield | *Time* | 15 s | 60 s |
| Power can | *Time* | 5 s | 20 s |
| Homing missile, slime ball, fake box | *Hit* | 3 s | 12 s |
| Black hole | *Hit* | 1.3 s | 5.1 s |
| X-field | *Hit* | 2 s | 8 s |

The last row of the grid, *All items* (*Alle Items*), opens the same page for all items at once.
A change there sets the strength of every item that has it. *Time* and *Hit* are in % there,
0 % to 400 % in steps of 25 %, because each item has its own time. With *Time* 200 %, the siren
works for 16 s and the shield for 30 s. Where the items differ, the row shows *mixed*
(*verschieden*), and the first ← or → gives all of them the same %.

A special item is three times as strong as its strengths. With *Size* 200 %, a special fake box
hits from six times as far as the game's.

A black hole swallows a kart once the kart's centre is on its black disc, at every size: normal,
special, and any *Size*. A black hole that you drop behind you lands outside its own disc, so a
large one does not swallow you at once.

### Hit

*Hit* is the time from the hit until the game puts the kart back on the track:

- **Homing missile, slime ball, fake box.** The kart flies up as in the game. With more than 3 s, it
  stays on the road for longer, with the burned driver in it. With less, it drives on sooner.
- **Black hole.** With more than 1.3 s, the kart stays away for longer before it comes back. With
  less, it falls in faster.
- **X-field.** The kart brakes for a longer or shorter time.

The seconds are the time for Moorhuhn. In the game, some characters have a shorter or longer time
for the homing missile, the slime ball, the fake box and the black hole. Each character keeps its
proportion. With 6 s instead of 3 s, every character's hit takes twice as long as in the game.

After each hit, the game puts the kart back on the track, as always. When a second item hits a
kart during a hit, the time starts again with the second hit.

### Lying

In the game, a black hole, a fake box or an X-field stays on the track until a kart drives into
it. With a time in *Lying*, it goes away after that time:

- The fake box and the X-field disappear, as after a hit.
- The black hole closes, as after a hit: it shrinks and makes its sound.

The time counts from the moment the item is placed. It stands still while the game is paused.

### Where the settings count

The settings count only in championships, for one player and for two players. Time trials,
duels and challenges have the game's items.

In a championship race, the pause page (Esc) shows the settings in the line *Items*, below the
line *Opponents* (*Gegner*).

A championship with item settings other than the game's goes into the highscore lists of your
own settings, the same lists as your own settings of *Opponents* (see
[Highscores](opponents.md#highscores)). The game's values are *Box respawn* 3 s and *Special
items* 0 %. With *Per item* on, *Special items* does not count, and every cell of the grid must
have its default.

## Good to know

- **Many items on the track.** With *Lying* on *Never*, many karts and a short *Box respawn*,
  200 items and more can lie on the track. The game has room for all of them.
- **Many slime balls.** Slime balls (*Glibberkugel*) are different: each one takes room in the
  game's physics, and so do the karts and some parts of the track. With 50 karts, about 60 to 70
  balls fit at once, and about 40 on *Factory* (*Fabrik*). When the room is almost full, the oldest
  ball bursts, as at the end of its life, to make room for the new one.
- **Achievements.** *A hundred against 49* (*Hundert gegen 49*) needs the game's items. See
  [Stats and achievements](stats.md).

## Details

This section is for players who want the numbers.

The tests ran in a test build at 60 FPS, on the flat track *Egypt* (*Ägypten*), in championships
of 2 karts.

| What | Measured |
| --- | --- |
| *Box respawn* of the game | 3.0 s (6 boxes) |
| *Box respawn* 1 s and 5 s | 1.02 s and 5.01 s |
| *Lying* 5 s and 10 s | 5.01 s and 10.01 s for the black hole, the fake box and the X-field; the black hole then shrinks for 0.25 s |
| *Lying* during a pause | 10 s of pause: the item 0 s older |
| *Time* at half, one and two times the game's time, right after the start of the item | 2.4 s, 4.9 s and 9.9 s left for the power can; 3.9 s, 7.9 s and 15.9 s for the siren; 7.4 s, 14.9 s and 29.9 s for the shield |
| A special shield, power can, siren | 45 s, 15 s, 24 s instead of 15 s, 5 s, 8 s |
| How far beside a kart's centre an item hits it, normal and special | About 0.4 and 2.5 units for the fake box, 1.8 and 5.5 for the X-field |
| How far beside a black hole's middle a kart falls in, and the radius of its black disc | 2.34 and 2.38 normal, 6.91 and 7.12 special, 1.16 and 1.19 with *Size* 50 %, 4.59 and 4.75 with *Size* 200 % |
| A black hole dropped behind you, standing | 2.9 units back normal, 9.9 special; with *Size* 200 % and 400 % 10 to 29 units back; you do not fall in |
| Your own special item on your kart | No hit 0.5 s after the drop, a hit after 2 s (fake box, X-field, black hole) |
| A hit by the homing missile, the slime ball or the fake box, until the game puts the kart back | 3.0 s for Moorhuhn; 1.8 s to 3.0 s for the others, because each character has its own animation |
| A hit by the black hole, until the game puts the kart back | 1.3 s for Moorhuhn; 1.1 s to 1.4 s for the others |
| A hit by the X-field, until the game puts the kart back | 2.0 s |
| *Hit* at half, twice and four times the game's time for Moorhuhn | 1.5 s, 6.0 s and 12.0 s for the fake box; 0.6 s, 2.6 s and 5.1 s for the black hole |
| After the game puts the kart back, until it drives faster than 18 km/h | 0.7 s, at every *Hit* |
| *Push* 300 % for the power can | 373 km/h instead of 219 km/h after 5 s from a standing start, in 150 cc |

A championship race of 50 karts on *Moorhuhn X* (150 cc), with only black holes, fake boxes and
X-fields (*Share* 10 each), *Lying* on *Never* and *Box respawn* 1 s: up to 53 items lay on the
track at once, the race ran its three laps (3:44) at 60 FPS, the longest frame 16.7 ms. With 50
karts each dropping an item about every 3 s for 30 s, 203 items lay on the track, still at 60 FPS.

How the patch does it: [How it works](how-it-works.md#items).
