[← Overview](../README.md) · [All documents](README.md)

# Items

The page *Items* changes the items (power-ups) of your championships. You set how soon an item
box comes back and how often an item is a special one, three times as strong. You also set how
large the items are and how long they work. With *Per item*
(*Pro Item*), each item gets its own share and strengths, and up to five [variants](#variants).
The settings hold for you and for the computer karts.

## Where to find it

1. Go to the page *Select Championship* (*Meisterschaft wählen*), in any class.
2. Select the button [*Advanced*](advanced.md) (*Erweitert*), then the tab *Items*.
3. Change the values. *Next* (*Weiter*) or Esc takes you back to the championship page.

The button *Advanced* is there after you win your first championship. The settings behind it
open step by step (see [Unlocking](unlocking.md)). The switch *Everything unlocked* opens
all of them at once.

![page Items](../screenshots/27-items.png)

## The settings

| Setting | Values | Default | What it does |
| --- | --- | --- | --- |
| *Box respawn* (*Neue Box*) | 1 s to 5 s in steps of 0.5 s | 3 s (as in the game) | How soon an item box comes back after a kart took it |
| *Per item* (*Pro Item*) | *Off* (*Aus*), 20 presets, your own presets | *Off* | With a preset, each item has its own settings, and the rows below are hidden. |
| *Special items* (*Spezial-Items*) | 0 % to 100 % in steps of 10 % | 0 % (as in the game) | How often an item that a kart gets is a special one |
| *Size* (*Größe*) | 0 % to 400 % in steps of 25 % | 100 % (as in the game) | How large the slime ball, the black hole, the fake box and the X-field are |
| *Hit* (*Treffer*) | 0 % to 400 % in steps of 25 % | 100 % (as in the game) | How long a hit of an attack item stops a kart |
| *Time* (*Dauer*) | 0 % to 400 % in steps of 25 % | 100 % (as in the game) | How long the siren, the shield and the power can work |

Press ← or →, or click an arrow, to change a value. The values hold in both championships of
every class.

### Special items

A special item is three times as strong as the normal item:

- The black hole (*Wurfloch*), the X-field (*X-Feld*), the fake box (*Fakebox*) and the slime
  ball (*Glibberkugel*) are three times as large. They hit a kart that touches what you see.
- The shield (*Schutzschild*), the power can (*Turbodose*) and the siren (*Blaulicht*) last three
  times as long.
- The homing missile (*Lenkrakete*) flies three times as long and looks for a kart from three
  times as far. It is also three times as large and hits from farther away.

While you hold a special item, its icon at the top left is 1.5 times as large. It sits on a gold
square and has a light gold tint. On the track, a special item looks as the normal one, three times
as large.

Your own special item cannot hit you in its first 1.5 s, so you can drive through the black hole
you just threw. After that it hits you like every other kart. A special item that you drop
behind you lands farther back: 7 to 10 units instead of 2 to 3, and more when it is larger than that. So
it lies out of its reach and behind the camera. A normal item works as in the game, but a fake box or an X-field
of a larger *Size* lands farther back too, and in its first 1.5 s it hits you only from as near as in the game. A normal slime ball
or black hole with *Reach* below 100 % spares you for 1.5 s too, because your kart can overtake it.

While the game sets a kart back on the track, no item can hit it. An item that lies there stays where it is,
and it spares the kart until the kart has driven off it. So you can get out of a large black
hole that lies where you are set back.

### Size, Hit and Time

These three rows change every item that has the value. They are there while *Per item* is *Off*.

- *Size* sets how large an item looks and how far it hits. The homing missile has no *Size*.
- *Hit* counts for the homing missile, the slime ball, the black hole, the fake box and the X-field.
  With 200 %, a hit stops a kart twice as long. The section [Hit](#hit) shows it for each item.
- *Time* is in %, because each item has its own time. At 100 %, the siren works for 8 s, the shield
  for 15 s and the power can for 5 s.

A special item is three times as large and works three times as long as these rows say. Its hit is as
long as the hit of a normal item. So with *Size* 200 %, a special fake box is six times as large as in the game.

With *Per item* on, each item has its own values, and these three rows have no effect.

### Per item

Press ← or → on the row *Per item* to choose a preset, and Enter to change its values. The button
*All presets* (*Alle Vorlagen*) below the row opens the list, with your own presets in the column *Own* (*Eigene*):

![list of item presets](../screenshots/28-item-presets.png)

| Preset | What it does |
| --- | --- |
| *Standard* | The items as in the game: drawn by place, every strength 100 % |
| *All equal* (*Alle gleich*) | Every item equally often, on any place |
| *Attack only* (*Nur Angriff*) | Only homing missile, slime ball, black hole, fake box and X-field |
| *Speed only* (*Nur Tempo*) | Only siren and power can |
| *Strong items* (*Starke Items*) | Every strength 400 %, but *Hit* 200 %, the items by place |
| *Weak items* (*Schwache Items*) | Every strength 25 %, the items by place |
| *Chaos* | More attack items, each three times, on any place, 30 % special items (once), large items that last long, homing missiles 1.5 times as fast, short hits |
| *Long stop* (*Lang gestoppt*) | Only homing missile, slime ball, black hole, fake box and X-field, a hit stops a kart twice as long |
| *Short stop* (*Kurz gestoppt*) | The same five items, a hit stops a kart only half as long |
| *Big traps* (*Große Fallen*) | Only traps, four times as large |
| *Trap chaos* (*Fallen-Chaos*) | Only traps, three times each and twice as large, 70 % special items (once), hits half as long |
| *Lucky bag* (*Wundertüte*) | Three variants of every item: 50 % normal, 25 % half as strong (blue icon), 25 % twice as strong (gold icon). You can use each variant one to five times. |
| *Jackpot* | The items as in the game, but one in ten is four times as strong (gold icon) |
| *Turbo lottery* (*Turbo-Lotto*) | Only siren and power can, in four variants: half as strong, normal, twice and four times as strong |
| *Trap mix* (*Fallen-Mix*) | Only traps: normal ones, small ones with hits twice as long and large ones with hits half as long |
| *Missile storm* (*Raketenhagel*) | 80 % homing missiles in five variants, 20 % normal shields. You get the small, fast missile three times. One missile in ten is huge and very fast (gold icon). |
| *Slime fight* (*Glibberschlacht*) | Only slime balls, in five variants: small and fast ones (five times), normal ones, and large ones up to eight times the size |
| *Holes only* (*Nur Löcher*) | Only black holes, in five sizes: 50, 100, 200, 300 and 400 %. Each size comes equally often. You get the smallest five times and the 200 % one three times. |
| *Small but mighty* (*Klein, aber oho*) | The five attack items. Small ones stop a kart four times as long (blue icon), large ones only a quarter as long (gold icon). |
| *Triple pack* (*Dreierpack*) | The items as in the game, by place, but you can use each one three times |

The traps are the black hole, the fake box and the X-field. The presets with only traps give all three
equally often, on any place. *Long stop* and *Short stop* do the same with their five items.

The last nine presets use [variants](#variants). The list shows
them when the variants open.

*Random* (*Zufall*), left of *Edit*, picks one of the built-in presets at random, never the one that you
have now. The list jumps right to it, and it is your choice as if you had selected it. Select
*Random* again for another one.

Select a preset to use it. Select *Edit* (*Bearbeiten*) to see and change the values in a grid
with one row for each item. The title shows the preset, and *(changed)* (*(geändert)*) behind it when
you change a value.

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

![grid of the items](../screenshots/29-item-grid.png)

The grid has three columns:

| Column | Values | Default | What it does |
| --- | --- | --- | --- |
| *Share* (*Anteil*) | 0 to 100 in steps of 5 | 0 | How often a kart gets this item. The shares count against each other: 10 and 30 give the second item three times as often. The % behind the share is the item's part of all items. With all shares 0, the game draws the item by your place, and the column shows *rank* (*Platz*). |
| *Special* (*Spezial*) | 0 % to 100 % in steps of 10 % | 0 % | How often this item is a special one. It takes the place of *Special items*. The column goes away when the [variants](#variants) open. |
| *Strengths* (*Stärken*), later *Variants* (*Varianten*) | *Strengths*: *as in the game* (*wie im Spiel*), *changed* (*geändert*). *Variants*: *as in the game*, or the chance of each variant | *as in the game* | A button: Enter or a click opens the item's strengths, or its variants. |

You move and change values here and on the page of the variants as on the page
[*Drivers*](opponents.md#per-driver): the arrow keys move, Enter opens a cell.
[*R* and *Delete*](advanced.md#the-keys-r-and-delete) give a cell a random value or its default.
[*C*](advanced.md#the-key-c-one-value-for-a-whole-column) gives its value to the whole column.

The line under the grid names the strengths of the selected item that differ from the game's,
such as *Fake box, Normal: Size 200 %, Hit 50 %*. Once the [variants](#variants) are open, these are the strengths of the
first variant, with its name.

#### Variants

Each item can have up to five variants. When a kart gets the item, chance decides which variant it
is. Each variant has its own strengths and its own icon in the race. The variants are the last
step of the [unlocking](unlocking.md). Until then, the grid has the columns *Special* and
*Strengths*.

![variants of an item](../screenshots/34-item-variants.png)

Every item starts with two variants. *Normal* has the game's strengths. *Special* (*Spezial*) is
three times as strong, as described in [Special items](#special-items). A built-in preset sets
their strengths and the chance of *Special*, or brings variants of its own.

The page has one row for each variant. These are its columns:

| Column | Values | What it does |
| --- | --- | --- |
| The name | A button | Enter or a click lets you type a name of your own, with up to 8 characters. |
| *Icon* (*Symbol*) | Nine icons: *no color* (*ohne Farbe*), *blue* (*blau*) or *gold*, each *small* (*klein*), *normal size* (*normal groß*) or *large* (*groß*) | The icon that you see in the race when you hold this variant. Small is 0.7 times the game's size, large 1.5 times. |
| *Share* (*Anteil*) | 0 to 100 in steps of 5 | How often the item is this variant. The shares count against each other, like the shares of the items. They do not have to add up to 100. The % behind the share is the chance of the variant. With all shares 0, the item is always the first variant, *Normal*. |
| *Number* (*Anzahl*) | 1 to 5 | How many times you can use the item from one box. See [Several uses](#several-uses). |
| *Size*, *Time*, ... | See [Strengths](#strengths) | The strengths that fit the item |
| *Delete* (*Löschen*) | A button | Removes the variant. The other shares stay as they are. You cannot delete the first variant, *Normal*. |

- To change an icon, press Enter on it. Then ← and → go through the nine icons. With the mouse,
  click the arrows beside the icon. The text under the table names the icon.
- *New variant* (*Neue Variante*) adds a variant. It starts as a copy of the last one, with the
  share 10 and another icon. With five variants, the button is grey.
- To remove a name of your own, leave the name empty. The variant is then called *Normal*, *Special* or
  *Variant 2* (*Variante 2*) again.
- The names belong to your values. Your own presets save them too. The game shows them on this page. The line under
  the grid shows only the name of the first variant.

An example: a fake box with the shares 70, 25 and 5. It is small and harmless in 70 % of all cases,
large in 25 % and huge in 5 %. The small blue icon, the normal one and the large gold one tell you which one you hold.

#### Several uses

With a *Number* above 1, you get the item several times from one box.

- Each press of the key uses one. Release the key before you use the next one.
- The icon in the race shows how many you still have. At 1, it shows no number, as in the game.
- All of them belong to the same variant, so they have the same strengths and the same icon.
- A new item box replaces what is left. A hit also takes the rest. After a fall into the water or a reset, you still have them.
- The siren, the shield and the power can start their time again with each use. The time does not add up.
- The computer karts use the first one as always, and the others 2 s to 4 s after each other.

#### Strengths

Before the variants open, a page of its own has one row for each strength that fits the item. After
that, the strengths are columns of the page [*Variants*](#variants). Both pages explain the selected
strength below the values. *Back* or Esc takes you back to the grid, on the same item.

The table shows the values up to four times the game's. With the variants open, the strengths go
on up to twelve times the game's value. Above 400 %, the steps are 100 %. *Time* goes on in steps
of 5 s, up to 96 s for the siren, 180 s for the shield and 60 s for the power can.

![strengths of an item](../screenshots/30-item-strengths.png)

| Strength | Values | Default | What it does | Items |
| --- | --- | --- | --- | --- |
| *Size* (*Größe*) | 0 % to 400 % in steps of 25 % | 100 % | How large the item is: its look, and how far it hits | Slime ball, black hole, fake box, X-field |
| *Time* (*Dauer*) | Seconds, in steps of 1 s: siren 0 s to 32 s, shield 0 s to 60 s, power can 0 s to 20 s | Siren 8 s, shield 15 s, power can 5 s (as in the game) | How long the item works for your kart | Siren, shield, power can |
| *Push* (*Schub*) | 0 % to 400 % | 100 % | How much faster the item makes your kart | Siren, power can |
| *Hit* (*Treffer*) | 0 % to 400 % | 100 % | How long a hit stops a kart, see [Hit](#hit). 100 % is 1.8 s to 3 s for the homing missile, the slime ball and the fake box, 1.1 s to 1.4 s for the black hole, depending on the driver, and 2 s for the X-field. | Homing missile, slime ball, black hole, fake box, X-field |
| *Reach* (*Reichweite*) | 0 % to 400 % | 100 % | How far the item flies or looks for a kart. It also sets how large the homing missile is. | Homing missile, slime ball, black hole |
| *Lying* (*Liegezeit*) | *Never* (*Nie*), 5 s to 60 s in steps of 5 s | *Never* (as in the game) | How long a placed item stays on the track. *Never*: until a kart drives into it. | Black hole, fake box, X-field |
| *Speed* (*Tempo*) | 0 % to 400 % | 100 % | How fast the item flies, but never slower than the karts. | Homing missile |

The last row of the grid, *All items* (*Alle Items*), opens the same page for all items at once.
A change there sets the strength of every item that has it. With the variants open, it changes only
*Normal*. *Time* is in % there, 0 % to 400 % in steps of 25 %, because each item has its own time. With *Time* 200 %, the siren works for
16 s and the shield for 30 s. Where the items differ, the row shows *mixed* (*verschieden*), and the
first ← or → gives all of them the same value.

As long as you do not change the variants, a special item is three times as strong as its strengths.
With *Size* 200 %, a special fake box is six times as large as the game's. An item of any size hits a kart as soon as the kart touches what you see, and with
*Size* 0 % it hits no kart. This holds for karts of every size.

A black hole swallows a kart once the kart's centre is on its black disc, at every size: normal,
special, and any *Size*. A kart that jumps over it or drives far above or below it, such as under a
bridge, does not fall in. A black hole that you drop behind you lands outside its own disc, so a
large one does not swallow you at once.

The homing missile has no *Size*. Its *Reach* does that too: with *Reach* 200 % it is twice as large, and it hits
from as far as you see it. A larger missile also flies higher above the road. With *Reach* 0 % it is gone at once.

A homing missile hunts the kart in first place. If you are in first place, your own missile can hit you, as in the
game. A faster missile does not do that sooner than in the game.

A homing missile is never slower than the karts. It flies at least at the top speed of the fastest kart in the race.
If you fire it while you drive faster than that, it keeps your speed. So a *Speed* of 50 % makes the missile about as
fast as a kart at full speed. Up to 150 cc, a missile with *Speed* 100 % flies exactly as in the game.
A slow missile flies as long as a normal one, so it does not get farther.

### Hit

With *Hit* 200 %, a hit stops the kart twice as long as in the game, and with 50 % half as long:

- **Homing missile, slime ball, fake box.** The kart flies up as in the game. Then it stays on the
  road for longer, with the burned driver in it. Below 100 %, it drives on sooner.
- **Black hole.** The kart stays away for longer before it comes back. Below 100 %, it falls in
  faster, and its sound starts sooner, so you hear it while the kart falls.
- **X-field.** The kart brakes for a longer or shorter time.

In the game, the time depends on the driver, except for the X-field. The page of each item shows
the shortest and the longest time at 100 %.

After each hit, the game puts the kart back on the track, as always. When a second item hits a
kart during a hit, the time starts again with the second hit. When a kart falls into water or off the
track during a hit, or an item hits it during the fall, the longer time counts: the kart comes back
when both the fall and the hit are over. When every *Hit* is 100 % and
[*Water / abyss*](advanced.md#the-tab-track) is *default*, a fall ends the hit, as in the game.

### Lying

In the game, a black hole, a fake box or an X-field stays on the track until a kart drives into
it. With a time in *Lying*, it goes away after that time:

- The fake box and the X-field disappear, as after a hit.
- The black hole closes, as after a hit: it shrinks and makes its sound.

The time counts from the moment the item is placed. It stands still while the game is paused.

### Where the settings count

The settings count only in championships, for one player and for two players. Time trials,
duels and challenges have the game's items.

In a championship race, the pause page (Esc) shows the changed settings in the line *Items*. Without a
change, the line is not there.

A championship with item settings other than the game's goes into the highscore lists of your
own settings, the same lists as your own settings of *Opponents* (see
[Highscores](opponents.md#highscores)). The game's values are *Box respawn* 3 s and *Special
items* 0 %, and *Size*, *Hit* and *Time* 100 %. With *Per item* on, *Special items*, *Size*, *Hit* and *Time* do not count, and every cell of the grid must
have its default. Variants with the share 0 do not count. A value that you set in the column *Special* does not count for
an item with its own variants.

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
| How far from a kart's centre the middle of an item hits it, normal and special | 0.9 and 1.7 units for the fake box, 2.0 and 4.8 for the X-field; with *Size* 400 % 1.9 and 4.7, 6.0 and 17.1 |
| How far beside a black hole's middle a kart falls in, and the radius of its black disc | 2.34 and 2.38 normal, 6.91 and 7.12 special, 1.16 and 1.19 with *Size* 50 %, 4.59 and 4.75 with *Size* 200 % |
| A black hole dropped behind you, standing | 2.9 units back normal, 9.9 special; with *Size* 200 % and 400 % 10 to 29 units back; you do not fall in |
| Your own special item on your kart | No hit 0.5 s after the drop, a hit after 2 s (fake box, X-field, black hole) |
| Five variants of the fake box with 35, 25, 20, 15 and 5 %, 1,803 items drawn in 11 races | 35, 27, 21, 13 and 5 % |
| Variants with *Size* 50 %, 200 %, 300 % and 600 % | The fake box, the X-field and the black hole are drawn at exactly that size |
| Variants with *Hit* 25 %, 50 %, 200 % and 300 % | The hit lasts as long as set, within 0.02 s |
| A siren, a shield and a power can with *Time* 0.5 s to 6 s in five variants | Each works as long as set, within 0.05 s |
| A homing missile with *Reach* 1200 % | It flies for 180 s instead of 15 s |
| A homing missile with *Speed* 50 %, 100 %, 200 %, 400 % and 1200 %, in 150 cc | 50 (lifted to the karts' top speed), 70, 140, 280 and 840 units/s; with a target 50, 90, 180, 360 and 1080 units/s |
| A homing missile with *Speed* 100 % in 250 cc | 86 units/s, with a target 110 units/s |
| A homing missile with *Speed* 50 %, and the top speed of the karts | 61 units/s for both in 250 cc, 67 in *300 cc*, 91 with *Rocket* |
| A homing missile with *Speed* 1200 %, fired at a kart 8 times | 7 or 8 hits, at 60 and at 200 FPS |
| How large a homing missile with *Reach* 50 %, 300 % and 1200 % looks | 0.5, 3 and 12 times the game's size |
| A hit by the homing missile, the slime ball or the fake box, until the game puts the kart back | 3.0 s for Moorhuhn; 1.8 s to 3.0 s for the others, because each driver has its own animation |
| A hit by the black hole, until the game puts the kart back | 1.3 s for Moorhuhn; 1.1 s to 1.4 s for the others |
| A hit by the X-field, until the game puts the kart back | 2.0 s |
| *Hit* 50 %, 200 % and 400 % for Moorhuhn | 1.5 s, 6.0 s and 12.0 s for the fake box; 0.6 s, 2.6 s and 5.1 s for the black hole |
| After the game puts the kart back, until it drives faster than 18 km/h | 0.7 s, at every *Hit* |
| *Push* 300 % for the power can | 373 km/h instead of 219 km/h after 5 s from a standing start, in 150 cc |

A championship race of 50 karts on *Moorhuhn X* (150 cc), with only black holes, fake boxes and
X-fields (*Share* 10 each), *Lying* on *Never* and *Box respawn* 1 s: up to 53 items lay on the
track at once, the race ran its three laps (3:44) at 60 FPS, the longest frame 16.7 ms. With 50
karts each dropping an item about every 3 s for 30 s, 203 items lay on the track, still at 60 FPS.

Two races of 50 karts, on *Moorhuhn X* and *Island* (*Insel*), used five random variants of every
item with sizes up to 1200 %. In 50 s, the karts used about 200 items in each race. The game ran at
its normal speed.

A race of 50 karts, on *Moorhuhn X*, got five black holes at a time and used them as fast as the key allows. After 20 s, about
6,500 holes lay on the track, at 42 FPS. With slime balls, 65 were on the track at most, at 44 FPS. Used the computer karts' way, five
at a time stayed at 60 FPS.

How the patch does it: [How it works](how-it-works.md#items).
