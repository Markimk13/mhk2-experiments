[← Overview](../README.md) · [All documents](README.md)

# Tuning class

The tuning class is a sixth class. You set the values of the kart, the gravity and the fall time yourself.
Start from one of 20 presets, or save up to 8 sets of your own. A line tells you if your values
are extreme but still give a good race.

## Where to find it

*Select Power Class → Tuning*. Win *Championship 2* in 250 cc to
unlock the class (see [Unlocking](engine-classes.md#unlocking-every-class)). The class has all 8
tracks and both championships.

The tuning page opens in three steps (see [Walkthrough](walkthrough.md)):

1. At first, it shows five presets and no *Edit* (*Bearbeiten*).
2. Win a championship in the class with a preset. Then it shows all built-in presets, and *Edit*
   with *Gearing* (*Übersetzung*) and *Engine power* (*Motorkraft*).
3. Win a championship in the class with one of these two values changed. Then *Edit* shows all nine
   values, and you can save own presets.

The tuning page comes before the character menu. The whole page shows every preset at once, in four
columns: *Own* (*Eigene*), *Fast* (*Schnell*), *Different* (*Anders fahren*) and
*Classes* (*Klassen*). The preset that your values match is green.

![tuning page](../screenshots/08-tuning-page.png)

1. Move the cursor to a preset. The lines below show its values and its *Pushing the limits* (*Am Limit*) line.
2. Press Enter, or click it, to load it. The cursor goes to *Next* (*Weiter*).
3. Press *Next* to go on to the character menu.

When your values match no preset, the column *Own* shows *Changed* (*Geändert*).

*Random* (*Zufall*), left of *Edit*, loads one of the 20 built-in presets at random, never the one
that your values match. The cursor jumps to it, and the lines below show its values. Press
*Random* again for another one, or *Next* to drive it.

You can also change the tuning later, on the tab *Tuning* of the page [*Advanced*](advanced.md)
(*Erweitert*). Press ← or → there to choose a preset, and Enter to open its values. *All presets* (*Alle
Vorlagen*) opens the tuning page.

*Edit* (*Bearbeiten*) opens the page with all nine values:

1. Press ↑ or ↓ to select a row. A short text below the rows explains it.
2. Press ← or →, or click an arrow, to change the value. Hold the key to go faster. Page Up and Page
   Down change the value by 5 steps, Home and End go to the lowest and the highest value. These keys
   also work on the pages [Opponents](opponents.md) and [Items](items.md).
3. Press *Back* (*Zurück*) or Esc to go back to the tuning page.

![edit page](../screenshots/09-tuning-edit.png)

The title names the preset that you started from. It adds *(changed)* (*(geändert)*) when you change a value.

The buttons are at the bottom of the page. *Rename* and *Delete* show only for an own preset.

| Button | What it does |
| --- | --- |
| *Save* (*Speichern*) | Saves your values as an own preset. With an own preset, the button is *Save a copy* (*Kopie speichern*). See [Own presets](#own-presets). |
| *Rename* (*Umbenennen*) | Renames your own preset. |
| *Delete* (*Löschen*) | Deletes your own preset. The game asks first. |
| *Reset* (*Zurücksetzen*) | Sets all values back to the preset that you started from. For an own preset, these are the values from before you opened the page. |

The computer karts of the tuning class have their settings on the page [Opponents](opponents.md),
like in every class.

## The settings

| Setting | Values | Default | What it does |
| --- | --- | --- | --- |
| *Gearing* (*Übersetzung*) | 0.50 to 4.00 | 1.55 | A higher value gives a higher top speed. 150 cc has 1.30. |
| *Engine power* (*Motorkraft*) | 25 to 1000 % | 200 % | Pull of the engine, and how much of it the tyres put on the road |
| *Grip* (*Haftung*) | 25 to 400 % | 100 % | Grip of the tyres, to the side and forward |
| *Weight* (*Gewicht*) | 25 to 400 % | 100 % | Weight of the kart |
| *Brakes* (*Bremsen*) | 25 to 400 % | 100 % | Force of the brakes |
| *Steering* (*Lenkung*) | 25 to 200 % | 100 % | How far the front wheels turn |
| *Downforce* (*Anpressdruck*) | 0 to 800 % | 100 % | Force that presses the kart onto the road at speed |
| *Gravity* (*Schwerkraft*) | 25 to 300 % | 100 % | Gravity for the whole race: all karts and all loose objects |
| *Fall time* (*Runterfall-Zeit*) | 0 to 400 % | 100 % | How long a kart that fell into water or off the track waits until the game sets it back on the road. 100 % is the game's time, 1.1 to 1.4 s by character. 0 % sets it back at once. When an item hits the kart before or during the fall, the later end counts, see [Hit](items.md#hit). |

- The defaults are the 250 cc kart.
- The percent values change the values of your character. So the characters keep their
  differences. For example, Moorhuhn has more grip, and Hank brakes harder.
- The values hold for **every kart in the race**, also for the computer karts.
- The presets have the *Fall time* 100 %. With another *Fall time*, your values equal no built-in
  preset: the tuning page shows *Changed* (*Geändert*), and your times go to the list of other values.
  An own preset saves its *Fall time*.
- A challenge in the tuning class always uses the *Fall time* 100 %.

### Presets

Enter on the tuning page copies a preset into all values. After that, you can change each
value on the page *Edit*.

| Preset | Gearing | Engine | Grip | Weight | Brakes | Steering | Downforce | Gravity | Top speed (km/h) | Idea |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 50 cc | 0.90 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 130 | The class |
| 100 cc | 1.10 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 156 | The class |
| 150 cc | 1.30 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 180 | The class |
| 200 cc | 1.47 | 150 | 100 | 100 | 100 | 100 | 100 | 100 | 206 | The class |
| 250 cc | 1.55 | 200 | 100 | 100 | 100 | 100 | 100 | 100 | 220 | The class, and the defaults |
| Rocket | 3.45 | 325 | 250 | 100 | 400 | 200 | 250 | 100 | 325 | Much faster, with grip, brakes and steering to match |
| Formula 1 | 3.60 | 300 | 200 | 100 | 400 | 200 | 350 | 100 | 318 | Long gearing, much downforce, big brakes |
| Rally | 1.80 | 325 | 50 | 75 | 100 | 125 | 100 | 100 | 196 | A strong, light kart on half the grip, with quick steering |
| Black Ice | 1.55 | 200 | 50 | 100 | 75 | 125 | 75 | 100 | 220 | Everything slides |
| Brake Failure | 2.65 | 250 | 100 | 100 | 25 | 100 | 325 | 100 | 223 | Fast, and the brakes are almost gone. Brake early. |
| Heavyweight | 1.55 | 250 | 100 | 250 | 250 | 100 | 200 | 100 | 222 | Two and a half times the weight |
| Featherweight | 1.55 | 100 | 100 | 50 | 100 | 100 | 100 | 100 | 160 | Half the weight, half the engine |
| Feather Light | 2.90 | 325 | 175 | 25 | 100 | 100 | 175 | 150 | 244 | A quarter of the weight on a fast kart, more gravity to hold it down |
| 300 cc | 2.15 | 275 | 125 | 100 | 100 | 100 | 100 | 100 | 226 | The next step after 250 cc: longer gearing, more engine, a little more grip. Faster than 250 cc where the kart runs downhill. Until 1.12, this slot was *Hetzjagd* (1.75, 275, grip 150). |
| Snail | 0.50 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 74 | Very slow, to learn a track |
| Madness | 3.15 | 350 | 50 | 25 | 25 | 100 | 275 | 300 | 277 | Everything extreme: long gearing, little grip, very light, no brakes, three times the gravity |
| Moon Ride | 1.55 | 200 | 100 | 100 | 100 | 100 | 100 | 25 | 220 | 250 cc on a quarter of the gravity: long jumps |
| Moon Rocket | 3.60 | 325 | 175 | 100 | 100 | 200 | 350 | 50 | 336 | A very fast kart on half the gravity, held down by downforce |
| Jupiter | 1.55 | 200 | 100 | 100 | 100 | 100 | 100 | 250 | 188 | 250 cc on Jupiter (2.5 times the gravity) |
| Maximum Energy | 4.00 | 1000 | 400 | 400 | 400 | 200 | 800 | 100 | 500 | Every kart value at its maximum. Below about 200 km/h, full gas lifts the nose: give gas carefully until the kart is fast. |

The presets do not change the page *Opponents* (*Gegner*). A copy of a class has the kart of that class. For
the computer karts of that class, set *Pace* (*Tempo*) yourself: 0 % for 50 cc to 150 cc, 50 % for
200 cc.

### Own presets

You can keep 8 presets of your own. They are in the column *Own* of the tuning page, with
their names.

![own preset](../screenshots/10-own-preset.png)

To save your own preset:

1. Load a preset on the tuning page.
2. Select *Edit* and change the values.
3. Select *Save*. The values go into the first free slot, and the name page opens.
4. Type the name. It can have 15 characters: letters, digits and `- . !`.
5. Press *Next* to keep the name, or Esc to keep the default name, *Custom N* (*Eigene N*).

A name with many wide letters is drawn smaller, so it fits into the column and the title.

When all 8 slots are full, *Save* shows a message. Delete an own preset first.

An own preset saves itself: change its values with *Edit* and leave the page. Until you leave it,
*Reset* takes your changes back. *Save a copy* (*Kopie speichern*) saves the values as another own
preset. *Rename* opens the name page, and *Delete* empties the slot.

The lists of [Characters](opponents.md#per-character) and [Items](items.md#per-item) have 8 own presets
each, saved in the same way.

### The line Pushing the limits

Many extreme values do not give a good race. The computer karts get stuck, the game must put
them back again and again, or they drive on their tails. The line *Pushing the limits*
helps you find extreme values that still work. It is on the tuning page and on the page
*Edit*. The picture of [Own presets](#own-presets) shows it.

Each value gives *challenge* (*Anspruch*) points and *risk* (*Risiko*) points. The line shows both:

| The line shows | Color | Meaning |
| --- | --- | --- |
| *Pushing the limits: still raceable* | Green | The race is clearly harder, and it still works as well as with the defaults |
| *Right at the limit: only just raceable* | Bright green | The race is clearly harder, and close to the point where races stop working |
| *Challenge … (pushing the limits from 24)* | Grey | The values are near the defaults, or they make the race only easier or slower |
| *too risky (raceable up to 23)* | Orange | Too risky: races with these values often do not work |

The line changes with each step of a value. So you can raise a value until the line changes
from *Pushing the limits* to *Right at the limit* (*Hart am Limit*), and then to *too risky* (*zu riskant*). The line judges the computer karts.
It does not judge how the kart feels for you.

### The line Top speed

Below the line *Pushing the limits*, each tuning page shows the top speed of your values, for example
*Top speed: about 220 km/h* for the defaults. The number is for the character that you chose last,
on flat ground, without power-ups. The siren and the power can go faster.

### The pause page

During a race, press Esc. The pause page shows:

- the class and the switch *60 FPS driving physics* (*60-FPS-Fahrphysik*),
- in the tuning class: the preset that your values match, all 8 kart and gravity values, the
  *Fall time* when it is not 100 %, and the top speed,
- in a race with computer karts: the values of the pages *Opponents* and [*Items*](items.md).

![pause page in the tuning class](../screenshots/15-pause-info.png)

## Good to know

- **Extreme values are allowed**, and you can combine all of them. Expect wheelies at the start,
  and karts that bounce off walls and off each other.
- **High frame rates:** switch *60 FPS driving physics* on for this class. Without it, much
  downforce presses the body of the kart onto the road (see
  [60 FPS physics switch](60fps-physics.md)).
- **Records:** each built-in preset from *Rocket* (*Rakete*) to *Maximum Energy* (*Maximale Energie*) has its own highscore list on
  each track. A time trial counts in the list of the preset that your values equal. All other
  values share the class's own list: the presets *50 cc* to *250 cc*, your own presets and
  changed values. *Highscore* (*Bestzeiten*) shows the lists after 250 cc, as *Tuning: <preset>*:
  first *300 cc*, then the fast presets and the presets that drive differently, in the order of
  the tuning page, and last *Tuning: other values* (*Tuning: andere Werte*). The phantoms follow the same
  rule: each of these presets has its own phantom on each track, and all other values share the
  class's phantom (see [Phantom karts](phantom-karts.md)).
- **Championship results:** the result pages of a championship name the preset that your
  values equal, such as *Tuning: Rocket* (*Tuning: Rakete*), the name of your own preset, or
  *Tuning: Changed* (*Tuning: Geändert*) when they equal none. With your own settings of
  *Opponents* or *Items*, a second line says *custom settings* (*eigene Einstellungen*).
- **Thrown power-ups:** the homing rocket (*Lenkrakete*) and the slime ball
  (*Glibberkugel*) get faster with
  the top speed of your values, compared with 150 cc: 1.26 times as fast in *300 cc*, about
  1.8 times in *Rocket*, at most 2 times. Values that are not faster than 150 cc keep the speeds
  of the game.
- **Old saves:** your values and own presets stay when you update the patch. A save from patch
  1.6 or older gets the gravity 100 % the first time that you open the class. A save from
  before 1.14 gets the *Fall time* 100 %, also in your own presets.

## Details

This section is for players who want the numbers.

**One value at a time.** The tests used Moorhuhn from a standing start on a flat straight at
60 FPS. The other values were at their defaults. Speeds are in game units per second (1 unit/s
= 3.6 km/h).

| Setting | After 0.5 s | After 1 s | After 2 s | |
| --- | --- | --- | --- | --- |
| Defaults | 16.9 | 31.9 | 49.8 | Like 250 cc |
| Gearing 0.50 | 15.4 | 19.7 | 20.7 | Top speed 20.8 |
| Gearing 4.00 | 17.3 | 34.8 | 63.9 | Still faster at the end of the straight |
| Engine power 25 % | 2.7 | 5.4 | 11.2 | |
| Engine power 1000 % | 22.9 | 37.4 | 62.6 | |
| Grip 25 % | 5.6 | 11.4 | 25.7 | The wheels spin |
| Grip 400 % | 21.9 | 36.4 | 51.7 | Grip 200 % is nearly the same |
| Weight 25 % | 24.2 | 33.5 | 32.7 | Top speed 34 |
| Weight 400 % | 15.2 | 17.8 | 28.5 | 47.7 after 3 s |
| Downforce 0 % | 15.3 | 26.5 | 42.0 | 53.8 after 3 s, still faster |
| Downforce 800 % | 28.0 | 29.8 | 30.6 | Top speed 31 |

- **Weight** changes more than the start. Thrust, brakes and the resistance at speed are forces.
  A light kart reacts more to all three. It starts quickly but has a low top speed.
- **Downforce** grows with the square of the speed. It gives the tyres more grip. It also holds
  the kart back.
- *Brakes* and *Steering* have no effect on a straight. The tests checked them only in the kart's
  values.
- **Extreme values.** The computer karts raced the most extreme sets for 45 s each on the first
  track, at 60 and at 200 FPS: all values at the maximum, with the weight at 400 %, 50 % and
  25 %. No kart flew away. With the weight at 50 %, their mean speed was 83 units/s, almost two
  times the speed with the defaults (43). At 400 %, a kart was stuck most of the time (29).
- **Gravity.** Races with the computer karts on the first track, 45 s, 60 FPS, mean speed of the
  six karts:

  | Gravity | 25 % | 50 % | 100 % | 200 % | 250 % (Jupiter) | 300 % |
  | --- | --- | --- | --- | --- | --- | --- |
  | 250 cc values | 40.5 | 44.3 | 43.8 | 44.8 | 43.1 | 40.8 |
  | *Madness* (*Wahnsinn*) values up to 1.8 | 79.2 | | 82.9 | | | 81.5 |

  No kart flew away at any gravity, also not at 200 FPS with and without the switch. Nobody has
  tested yet how the gravity feels when you drive yourself.

**Pushing the limits.** The challenge points are set by hand. The risk points come from about 1250 races
of 45 s with six computer karts on all 8 tracks at 60 FPS. Each race got a badness value. It
compares three things with the defaults on the same track: how long the karts stood still, how
often the game put them back, and how long they had no wheel on the ground. Badness 0 is a race like with the
defaults. Badness 1 is a race where the karts were clearly stuck, put back or in the air.

| Line | Races | Mean badness | Clearly bad races |
| --- | --- | --- | --- |
| *Pushing the limits* | 215 | 0.26 | 7 % |
| *Right at the limit* | 304 | 0.42 | 15 % |
| *too risky* | 367 | 1.50 | 62 % |
| The defaults | 18 | 0.01 | 0 % |

- Green: challenge 24 or more, risk below 12. Bright green: challenge 24 or more, risk 12 to
  23. Orange: risk 24 or more. The line shows points below 0 as 0.
- Two pairs of values also give points together: engine power and weight against downforce,
  and gearing against downforce.
- One value alone (the others at the defaults): *Gearing* 2.60 to 2.70 gives *Pushing the limits*,
  2.75 to 3.50 *Right at the limit*. *Engine power* 575 % gives *Right at the limit*. *Grip* 50 % gives *Pushing the limits*, 25 %
  *Right at the limit*. *Brakes* 25 % gives *Pushing the limits*. *Steering* 50 % gives *Right at the limit*. *Gravity* 300 % gives
  *Pushing the limits*, 25 % *Right at the limit*.
- Single races are very different from track to track. So the line tells what works on average.
- The presets were also raced at 200 FPS with *60 FPS driving physics* on. They did as well.
- Up to 1.9, *Pace* of the computer karts also counted. Up to 1.8, the class had yellow
  warnings for three bad combinations instead of the line.

| Preset | Challenge | Risk | Line |
| --- | --- | --- | --- |
| Rocket | 24 | 17 | Right at the limit |
| Formula 1 | 24 | 16 | Right at the limit |
| Rally | 50 | 8 | Pushing the limits |
| Black Ice | 41 | 10 | Pushing the limits |
| Brake Failure | 55 | 4 | Pushing the limits |
| Heavyweight | 12 | 23 | Grey |
| Feather Light | 56 | 10 | Pushing the limits |
| 300 cc | 19 | 6 | Grey |
| Madness | 145 | 23 | Right at the limit |
| Moon Ride | 32 | 15 | Right at the limit |
| Moon Rocket | 44 | 14 | Right at the limit |
| Jupiter | 21 | 3 | Grey |
| Maximum Energy | 60 | 105 | Too risky |

The class copies, *Featherweight* (*Federgewicht*) and *Snail* (*Schnecke*) have 0 and 0.

**Top speed.** The characters differ in weight and gearing. With the defaults: Moorhuhn and
Lesshuhn 220 km/h, Moorfrosch 203, Pumpkin 211, Schneemann 218, Kröt 193, Hank 214. The formula
comes from about 420 runs on an endless straight: the kart jumped back 39 units each time it
reached the end of the start straight of Egypt. The runs had values from all rows and all
seven characters. Half of the runs are within 1.8 % of the line, 9 in 10 within 7 %, every
preset within 2.5 %. The number is for 60 FPS physics (the switch on, or the game at 60 FPS).

From about 220 km/h, the downforce and the weight press the kart down harder than its wheels
can carry. Then the body of the kart rubs on the road. So *Gearing* alone soon stops giving
more speed. Measured: 2.00 gives 223 km/h, 3.00 gives 230 km/h. The line shows 226 for both.
More *Engine power*, more *Weight*, less *Downforce* or less *Gravity* move this limit
higher. *Grip*, *Brakes* and *Steering* have no effect on a straight.

**The presets.** The class copies drive like the classes, to the third decimal of the gearing.
The copies of 200 cc and 250 cc are 0.07 and 0.18 units/s faster at top speed. The computer
karts of the tuning class use the rules of 150 cc. So with *Pace* 0 %, they only come close to
those of 50 cc and 100 cc. The other presets were tested with the computer karts only.

Version 1.9 changed *Rocket*, *Formula 1* (*Formel 1*), *Rally* (*Rallye*), *Black Ice* (*Glatteis*), *Heavyweight* (*Schwergewicht*) and *Madness*.
With their old values, the computer karts were stuck, put back or on their tails in many races
(badness 0.4 to 1.4). The new values were found with the *Pushing the limits* points and raced on all 8
tracks (14 races each: badness 0.15 to 0.7, as fast or faster). Version 1.9 removed *Dragster*:
no variant of its idea worked (badness 1.6 to 3). It added *Brake Failure* (*Bremsversagen*), *Feather Light* (*Federleicht*),
*Hetzjagd* (*Hot Pursuit*, the old name) and *Moon Rocket* (*Mondrakete*), found in the same way (14 races each: badness 0.08 to 0.57).
Version 1.13 turned *Hetzjagd* into *300 cc*. Without its *Pace* 200 %, it was only a little
faster than 250 cc. On a flat straight, every set below *Gearing* 2.50 stops near 226 km/h,
because the chassis then rubs on the road (see *Top speed* above). Downhill, the longer gearing
counts: a first try with 2.50 reached 270 km/h in a race, too fast for a class step. In test races
of the computer karts (6 karts, 90 seconds, Moorhuhn X, Egypt and Swamp, 2 races each), they
drove 8 % more laps with *300 cc* than with 250 cc (old *Hetzjagd*: 7 %, the try with 2.50: 1 %).
The highscore list of *Hetzjagd* became that of *300 cc*. Its entries driven with the values of
*Hetzjagd* are grey in *Highscore*, so they are not mixed up with the times of *300 cc*.

**Downforce rules.** The game pushes the kart along its own "down" direction. This force grows
with the square of the speed and also acts in the air. Far above the original classes, this
does not work. The springs start to hammer, and a kart that turns over in the air speeds itself
up until it is gone. So the tuning class has three rules:

1. The downforce stops growing at the value that a normal kart has at 120 units/s. This is 3.8
   times the downforce of a 250 cc kart at top speed.
2. While no wheel touches the ground, the limit is the value at 75 units/s.
3. A kart that is tilted more than 60° gets no downforce. On its back, the downforce would push
   it into the sky. On its tail in a wheelie, it would push it forward faster than its engine
   can.

With the defaults, rules 1 and 2 have no effect: the gearing of a 250 cc kart ends at 65
units/s, with the power can at 74. So the default tuning kart drives like the 250 cc kart.
It is different only when it lies on its side or back.

How the patch does it: [How it works](how-it-works.md#tuning-class).
