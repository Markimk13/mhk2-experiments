# Moorhuhn Kart 2 – 200 cc, 250 cc, a tuning class, better computer karts, item settings, daily challenges, own phantoms, achievements

A fan patch for **Moorhuhn Kart 2 XXL**, the German version V1.0 from March 2004. It adds:

- **200 cc and 250 cc**: two faster classes after 50, 100 and 150 cc.
- **Tuning**: a sixth class. You set the kart and the gravity yourself in the game.
- **Opponents** (*Gegner*): a page that sets the pace of the computer karts in every class. It
  also gives them a better way to drive, and races you against up to 49 of them.
- **Items**: a page for the items of your championships. It sets how soon item boxes come back,
  the share and strength of each item, and up to five variants of it.
- **Challenge** (*Herausforderung*): a short race over one stretch of a track, with a preset and a driver of your choice.
  48 levels get harder one by one. You can save challenges and share their seed. Two players can drive against each other on one PC.
  The daily challenge is the same for all players on the same day.
- **Own phantoms**: the game races you against your own best time trial. You need no helper
  program.
- **Stats and achievements**: race time, distance, wins and medals, 43 achievements, and a popup
  in the race when you earn one.

It also has a few switches for convenience:

- *60 FPS driving physics* (*60-FPS-Fahrphysik*): the kart drives at 200 FPS as it does at 60 FPS.
- *Everything unlocked* (*Alles freigeschaltet*): every class, championship and track is open.
- *V1.1 data* (*V1.1-Daten*): the game uses the track data of the official V1.1 update. The zip contains it.
- *Check for updates* (*Nach Updates suchen*): the main menu tells you when a newer version of the patch is out.

> **Kurz auf Deutsch:** Ein Fan-Patch für Moorhuhn Kart 2 XXL: die Klassen 200 cc und 250 cc,
> eine Tuning-Klasse, unter *Meisterschaft wählen → Erweitert* die Seiten *Gegner* (bis zu 49
> Computer-Karts) und *Items* (Anteil und Stärke jedes Items, bis zu fünf Varianten davon), kurze Rennen unter *Rennmodus → Herausforderung* (auch täglich),
> eigene Phantom-Karts sowie Statistik und 43 Erfolge unter *Bestzeiten → Statistik*.
> Dazu kleine Schalter für die Bequemlichkeit: *60-FPS-Fahrphysik*, *Alles freigeschaltet*,
> *V1.1-Daten* (die Streckendaten des Updates V1.1 liegen im ZIP) und *Nach Updates suchen*
> (der Knopf *Update auf … verfügbar* im Hauptmenü).
> Installation: das ZIP `mhk2-patch-….zip` aus den [Releases](../../releases) in den Spielordner
> entpacken. Vorher `MHK2-XXL.exe` sichern. Alle Klassen öffnet der Schalter
> *Einstellungen → Alles freigeschaltet*. Der Patch ist für die deutsche V1.0 von der
> *10 Jahre Moorhuhn*-CD. Andere exe-Versionen: siehe
> [Other versions of the exe](docs/building.md#other-versions-of-the-exe).
> Die Sprache des ganzen Spiels (Deutsch, Englisch, Spanisch, Französisch, Italienisch, Schwedisch, Japanisch) wählt *Einstellungen → Sprache*.
> Die Beschreibung unten ist auf Englisch.

## Install

You need an installed **Moorhuhn Kart 2 XXL**. The patch does not contain the game's data.

1. Make a copy of `MHK2-XXL.exe` in your game folder. You need it to go back to the original
   game.
2. Download a zip from the [Releases](../../releases) page.
3. Unpack the zip into the game folder (the folder with `MHK2-XXL.exe`). Replace the files that
   are there.
4. Start the game. The main menu shows the patch version below its buttons.

| File | What it is |
| --- | --- |
| `MHK2-XXL.exe` | The patched game |
| `data\MK2\text-de.csv`, `text-en.csv`, `text-es.csv`, `text-fr.csv`, `text-it.csv`, `text-sv.csv`, `text-ja.csv` | All texts of the game and of the patch, one file for each language. Without `text-en.csv`, menu items can show `**TEXT*NOT*FOUND***`. |
| `data\mhk2-01.dat` | The track data of the official V1.1 update. The game uses it only with the switch *V1.1 data* on. |
| `tools\patch_200cc.py`, `tools\mhk2patch\` | The patcher, for the [commands](#commands-build-the-exe-unlock-the-classes) below. It needs Python 3. The script needs the folder `mhk2patch` next to it. |
| `tools\track_editor.html` | The [track editor](docs/tracks.md#the-track-editor). Open it in your browser. |
| `recordings\race_recorder.pyw` | The [race recorder](docs/recording.md), with `race_recorder.py` and `procaudio.py`. It needs Python 3. Your recordings go into the same folder. |

The patched game needs only four files:

- `MHK2-XXL.exe` from the zip,
- `data\MK2\text-en.csv` and the text file of your language from the zip,
- `data\mhk2-00.dat` from your game (144 MB). It holds the tracks, the karts and the sounds.

`data\mhk2-01.dat` is optional. It comes from the official V1.1 update of the game, and the zip
has a copy. The game reads it only with the switch *V1.1 data* on.

**Language.** The game is in German, English, Spanish, French, Italian, Swedish or Japanese (kana only). One zip is for the German and
the English game. At the first start, the game takes the language of Windows, or else English.
*Settings → Language* (*Einstellungen → Sprache*) changes it at any time. More: [Languages](docs/translating.md).

The screenshots and the menu names in these documents are English. Each page gives the
German menu name the first time that it uses a name.

**Version numbers.** A release has two numbers, for example 1.10. A test build between two
releases has the number of the next release and `-pre`, for example 1.10-pre8.

**Update from an earlier version of the patch.** Unpack the new zip in the same way. The
game no longer reads the old `data\MK2\text-20.csv`, so you can delete it. Your save
file `settings.dat` keeps your records, phantoms, tuning values and own presets. More about
old saves: [Changelog](CHANGELOG.md).

**Did you play with the V1.1 update?** From 1.11 on, the game uses the V1.1 data only with the
switch *Settings → V1.1 data* (*Einstellungen → V1.1-Daten*) on. Switch it on, then restart the game.

## Commands: build the exe, unlock the classes

Build the patched exe yourself from your original exe, for example from your copy:

```powershell
py tools\patch_200cc.py "<original MHK2-XXL.exe>" out
```

The command needs [Python 3](https://www.python.org/downloads/).
It writes `out\MHK2-XXL.exe` and the text files in `out\data\MK2`. Copy the content of `out` into the game folder.
More: [Building it yourself](docs/building.md#building-it-yourself).

You do not need any commands to play. The switch *Everything unlocked* in the settings
opens everything without a command (see [Unlocking](docs/unlocking.md#everything-unlocked)).

The commands below need Python 3. Run them in the game folder.
Close the game first, because the game writes `settings.dat` while it runs.

Open 50 cc to 250 cc, each with *Championship 2* and tracks 5 to 8:

```powershell
py tools\patch_200cc.py --unlock settings.dat
```

Do the same and also open the tuning class:

```powershell
py tools\patch_200cc.py --unlock-tuning settings.dat
```

Lock 200 cc, 250 cc and the tuning class again, and start all steps of the
[unlocking](docs/unlocking.md) again. Your records, phantoms and values stay:

```powershell
py tools\patch_200cc.py --lock settings.dat
```

Switch the 60 FPS physics on (or `off`):

```powershell
py tools\patch_200cc.py --physics60 on settings.dat
```

Switch the V1.1 data on (or `off`). The game uses them from its next start:

```powershell
py tools\patch_200cc.py --v11-data on settings.dat
```

Set the name for new phantom files (12 characters at most):

```powershell
py tools\patch_200cc.py --player-name "Name" settings.dat
```

## What the patch does

**200 cc and 250 cc.** Two classes after 150 cc. 200 cc is as fast as 150 cc with the siren.
250 cc is as fast as 150 cc with the power can. Win *Championship 2* in the class before to
unlock the next class. → [200 cc and 250 cc](docs/engine-classes.md), [Unlocking](docs/unlocking.md)

![class menu](screenshots/01-engine-menu.png)

**Tuning class.** A sixth class. You set gearing, engine power, grip, weight, brakes, steering,
downforce and gravity. There are 20 ready presets and 8 slots for your own. The presets from
*Rocket* (*Rakete*) on have their own highscore lists and phantoms. A line tells you if your values are
extreme but still race well. → [Tuning class](docs/tuning-class.md)

![tuning page](screenshots/08-tuning-page.png)

**Advanced.** The button *Advanced* (*Erweitert*) on the page *Select Championship* has all settings
of your championship on four tabs: tuning, opponents, items and the track (the number of laps and the wait before a kart is back on the road). On each tab, *Random* (*Zufall*) draws
a preset and the other settings, and *Defaults* (*Standardwerte*) goes back to the original game.
The new settings open step by step: each championship that you win opens the next ones, and a page
in the game explains them.
→ [Advanced](docs/advanced.md), [Unlocking](docs/unlocking.md)

**Track variants.** In a championship, you can drive each of the eight tracks the other way, mirrored or
with higher hills. The track editor shows the landscapes in your browser. There you add hills, ramps and
item boxes and save your own track file for the game. → [Track variants](docs/tracks.md)

![page Advanced](screenshots/31-advanced.png)

**Opponents.** *Select Championship → Advanced → Opponents* sets the computer karts of every class.
*Pace* (*Tempo*) sets how fast they drive. *Computer karts* (*Computer-Karts*) sets how many
race, from 1 to 49 or at random. *Improved drivers* (*Verbesserte Fahrer*) sets how many drive a racing line that a
player drove. With *Shortcuts* (*Abkürzungen*), the computer karts take shortcuts too. *Per driver* (*Pro Fahrer*) gives each driver its own pace, kart size and strength in crashes, from a list of presets or 8 of your own. *Size* (*Größe*) sets one size for all karts, yours too. You also
set how long a kart waits after a fall, at the track border and after the reset key. → [Opponents](docs/opponents.md)

![page Opponents](screenshots/13-opponents.png)

**Items.** *Select Championship → Advanced → Items* sets the items of your championships. *Box respawn*
(*Neue Box*) sets how soon an item box comes back. *Special items* (*Spezial-Items*) makes items
three times as strong, and a gold icon shows that you hold one. *Size* (*Größe*), *Hit* (*Treffer*) and *Time* (*Dauer*) change all items at once. *Per item* (*Pro Item*) gives
each item its own share, strengths and lying time, from presets or 8 of your own. Each item can also
have up to five *variants* (*Varianten*), each with its own share, number of uses, strengths and icon. → [Items](docs/items.md)

![grid of the items](screenshots/29-item-grid.png)

**Challenges.** *Race Mode → Challenge* (*Rennmodus → Herausforderung*) draws a short race
over a stretch of a track. You choose a driver and a preset of the tuning class, from all presets or from three offers. *Levels* (*Level*) has
48 fixed challenges, and a bronze medal opens the next one. It also has 24 levels that are new each month. *Daily* (*Täglich*) gives the same challenge to
all players on one day, and lists the seven days of the week. Your best run becomes the phantom. *Save* (*Speichern*)
keeps a challenge to play it
again later. On the tab *2 players* (*2 Spieler*) of *Race Mode*, two players drive the same stretch one after the other for points. → [Challenges](docs/challenges.md)

![challenge page](screenshots/18-challenge-page.png)

**Phantom karts.** The game races you against your own best time trial. When you beat it, your
new run becomes the phantom. → [Phantom karts](docs/phantom-karts.md)

**Stats and achievements.** *Highscore → Stats* (*Bestzeiten → Statistik*) shows your race
time, distance, top speed, wins and medals. *Achievements* (*Erfolge*) lists 43 achievements, from simple goals to special moments in a race. When you
earn one in a race, a line at the bottom left tells you, and your driver shouts. → [Stats and achievements](docs/stats.md)

![stats page](screenshots/21-stats.png)

### For convenience

*60 FPS driving physics*: *Settings → 60 FPS driving physics*. At high frame rates,
the original game makes the kart slow and slippery. With the switch on, the kart drives at every
frame rate as it does at 60 FPS. → [60 FPS physics switch](docs/60fps-physics.md)

*Everything unlocked*: *Settings → Everything unlocked*. With the
switch on, every class, championship and track is open.
→ [Everything unlocked](docs/unlocking.md#everything-unlocked)

*V1.1 data*: *Settings → V1.1 data*. The zip has the track data of the
official V1.1 update. With the switch on, the game uses them after a restart. They change walls
and objects on seven tracks. → [Good to know](docs/good-to-know.md#limits)

*Check for updates*: when the releases page has a newer version, the main
menu shows the button *Update to … available* (*Update auf … verfügbar*). It opens the releases page.
The switch is on by default. → [Good to know](docs/good-to-know.md#limits)

![options menu](screenshots/06-options-60fps-physics.png)

*Race recorder*: double-click `recordings\race_recorder.pyw` in the game folder. A small window records
your races as a video with sound, and the data of every kart if you want. A recording is the
best way to report a problem. → [Race recorder](docs/recording.md)

**Smaller things.** The race shows your speed in km/h. *F12* saves a screenshot in the folder
`screenshots` of the game folder. The name page remembers the last name
that you typed. → [Good to know](docs/good-to-know.md)

## Documentation

**For players**

| Document | Content |
| --- | --- |
| [200 cc and 250 cc](docs/engine-classes.md) | What 200 cc and 250 cc change |
| [Tuning class](docs/tuning-class.md) | The tuning pages, every value, the presets, your own presets, the lines *Pushing the limits* and *Top speed* |
| [Unlocking](docs/unlocking.md) | What opens when: classes, settings, challenges and hidden achievements, and the switch *Everything unlocked* |
| [Advanced](docs/advanced.md) | The page *Advanced*: all settings of a championship on four tabs, the wait before a kart is back on the road, *Random*, *Defaults* |
| [Track variants](docs/tracks.md) | Tracks driven the other way, mirrored or with higher hills, your own track files, the track editor in the browser |
| [Opponents](docs/opponents.md) | The computer karts in every class: *Pace*, up to 49 computer karts, *Improved drivers*, *Starting position*, *Shortcuts*, pace, kart size and strength per driver with 15 presets and 8 of your own, the highscore lists of your own settings, karts that are stuck |
| [Items](docs/items.md) | The page *Items*: how soon item boxes come back, special items three times as strong, settings for each item with 20 presets and 8 of your own, up to five variants of each item, how long placed items stay |
| [Challenges](docs/challenges.md) | The page *Challenge*: the 48 levels, the levels of the month, random and daily challenges, the week, the race over a stretch, the phantom of the day, saved challenges and seeds, two players on one PC |
| [Phantom karts](docs/phantom-karts.md) | Your best run as the phantom, the name in phantom files |
| [Stats and achievements](docs/stats.md) | The page *Stats*: race time, distance, wins, medals; the 43 achievements in eight groups, from championships to the settings of Opponents, and the popup in the race |
| [60 FPS physics switch](docs/60fps-physics.md) | Why the game drives differently at 200 FPS, and what the switch changes |
| [Race recorder](docs/recording.md) | The window that records your races as video with sound, and the data of every kart; how to report a problem with a recording |
| [Languages](docs/translating.md) | How to choose the language of the game, and how to translate it into a new one |
| [Good to know](docs/good-to-know.md) | Speed display, screenshots, limits, the V1.1 data, things not tested, where to report problems |
| [Changelog](CHANGELOG.md) | What changed in each version |

**For developers**

| Document | Content |
| --- | --- |
| [Building it yourself](docs/building.md) | Other versions of the exe, the patcher, the release zips |
| [How it works](docs/how-it-works.md) | What the patch changes in the exe, and where it keeps its data in `settings.dat` |

## How this was made

The patch was made with **Claude**, Anthropic's AI model, working in Claude Code; Marki13 chose
the features, made the decisions and played the results. There is no source code of the game;
everything comes from the exe:

- Claude disassembled the original exe, traced the code it needed (classes, kart physics,
  menus, save file, phantom files) and wrote down what it found.
- Claude wrote the patcher, including the new x86 machine code it adds to the exe. Each new
  instruction was compared with a disassembler's reading of the built exe before it was used.
- Claude tested every version in a separate copy of the game, run in a window with simulated
  input, and took the measurements and screenshots in this README.

So the exe in the releases was edited by an AI, not by hand. It was tested, but report anything
odd.

## Related projects

Moorhuhn Kart projects by **SKevo**. This patch uses no code or data from them; they are
worth a look if you like this one:

- [idlemod](https://github.com/SKevo18/idlemod) – a command-line tool that unpacks, patches and
  repacks the data files of Moorhuhn Kart 1–4 and related games, with ready-made mods. Its
  `cheat_engine` folder has Cheat Engine tables (and a standalone trainer for Moorhuhn Kart 2)
  that change the running game: endless items, no falling off the track, respawn tweaks and more.
- [Moorhuhn Kart: Open Source](https://github.com/mhk-os/mhk-os) – a remake of the game with
  mod support; Moorhuhn Kart 2, 3, Extra and Thunder are converted into it as mods.

## Rights

Moorhuhn Kart 2 and everything in it belong to their rights holders. This is an unofficial fan
project, not connected to them. The release zips contain a modified copy of the game's exe and
the data file of the official V1.1 update. They are of no use without an installed game. If a rights holder objects, the files will be taken
down. The patcher script and the texts written for this project are under the MIT license
([LICENSE](LICENSE)). The Japanese characters come from the font *Dela Gothic One* (Copyright 2020 The Dela Gothic Project Authors),
which is under the SIL Open Font License ([OFL.txt](tools/mhk2patch/OFL.txt)).
