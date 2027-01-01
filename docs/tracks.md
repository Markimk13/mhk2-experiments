[← Overview](../README.md) · [All documents](README.md)

# Track variants and the track editor

Each of the eight tracks can have a variant: driven the other way, mirrored, with higher or
lower hills, or changed by a track file. You make a track file with the track editor, which
shows the landscape of every track in your browser.

## Where to find it

1. Go to the page *Select Championship* (*Meisterschaft wählen*), in any class.
2. Select the button [*Advanced*](advanced.md) (*Erweitert*), then the tab *Track* (*Strecke*).
3. Select the button *Track variants* (*Strecken-Varianten*).
4. Press ← or → in the row of a track to choose its variant.

The variants open together with the tab *Track* (see [Unlocking](unlocking.md)). They hold in the
championships of every class. A time trial and a challenge always use the original tracks.

## The variants

| Variant | What it does |
| --- | --- |
| *Original* | The track as it is in the game |
| *Reversed* (*Umgekehrt*) | You drive the track the other way |
| *Mirrored* (*Gespiegelt*) | Left and right change places |
| *Reversed + mirrored* | Both |
| *Height* (*Höhe*) 50, 150, 200 or 300 % | All hills are half as high, or up to three times as high |
| A track file | The name of the file, see below |

R sets the row back to *Original*, on a button all rows. *Random* (*Zufall*) draws a variant for every
track, *Defaults* (*Standardwerte*) sets all to *Original*.

Some roads have a step that you drop down from. Driven the other way, it would be a wall, so the
reversed tracks have ramps there.

A championship with a variant counts as one with your own settings: its result goes into the
highscore list of your own settings, not into the usual one.

## The track editor

1. Open `tools\track_editor.html` in Edge, Chrome or Firefox.
2. Click *Choose mhk2-00.dat* and choose the file from the folder `data` of your game. The page
   reads it on your PC and sends nothing anywhere.
3. Choose a track under *Based on*. Drag with the mouse to look around, fly with W A S D, or
   click *Ride along*.
4. Change the track, see the next table.
5. Click *Save*, and put the file into the folder `data\tracks` of your game. Make the folder if
   it is not there.
6. Start the game and choose the file in the row of its track.

| In the editor | What it does |
| --- | --- |
| *Drive it the other way*, *Mirror it* | As the variants in the game |
| *Height* | All hills from 25 % to 400 % |
| *Gravity* | From 25 % to 300 %. It holds only while *Gravity* on the tab *Track* is on *default*. |
| *Hill* | Raises the ground around a point. With a negative height, it makes a valley. |
| *Ramp* | A slope up to an edge. Click both ends of the edge, then the foot of the slope. |
| *Item box* | A new item box |
| *Object* | A thing that karts knock over: red box, wooden crate, barrel, cone or red drum |
| *Avoid point* | The computer karts drive round this point. You do not see it in the game. |
| *Remove* | Takes an item box or an object of the original track away |
| *Light and fog* | The colors and strengths of the sun, the base light and the fog |

## Good to know

- The editor changes the tracks that are there. It cannot build a new road.
- The ground moves only at the corners of its triangles. A very small hill may not show where the
  triangles are large.
- A track file holds only your changes, no data of the game. You can pass it on.
- If the game does not find a chosen file any more, the row says *File is missing* (*Datei fehlt*) and you drive the original.
- The computer karts take no shortcuts on a track with a variant.
- Up to 64 hills and 32 ramps per file count.

## Details

A track file is a text file (`.txt`), one command per line. Lines with other words are ignored.
Places are in game units; *y* is the height. The editor shows them for everything you place.

| Command | Example | What it does |
| --- | --- | --- |
| `mhk2 track 1` | | Must be the first line |
| `track` n | `track 1` | The track: 1 Moorhuhn X, 2 Winter, 3 Island, 4 Egypt, 5 Factory, 6 Mine, 7 Castle, 8 Swamp |
| `name` text | `name Farm` | The name in the menu; without it, the name of the file |
| `reverse`, `mirror` | | The other way, mirrored |
| `height` percent | `height 150` | 25 to 400 |
| `gravity` percent | `gravity 70` | 25 to 300 |
| `hill` x z radius height | `hill 40 120 60 6` | A round hill |
| `ramp` x1 y1 z1 x2 y2 z2 length fall depth | `ramp 50 5 299 50 5 287 24 7 12` | The edge from point 1 to point 2. At the distance *length*, the slope is lower by *fall*. Ground that lies deeper than *depth* below the slope stays. With a negative length, there is a slope on one side of the edge only. |
| `box` x y z turn | `box 40 5 120` | An item box |
| `body` kind x y z turn | `body 1 40 4 120 90` | An object: 0 red box, 1 wooden crate, 2 barrel, 3 cone, 4 red drum |
| `obstacle` x y z radius | `obstacle 40 4 120 5` | An avoid point |
| `remove` "name" | `remove "PowerUpElement_2"` | Takes an object away |
| `set` "object" "value" ... | `set "Fog" "density" 0.004` | Sets a number of the track's own settings. Numbers that you leave out stay as they are. A wrong number can crash the game. |

A mirrored track uses the places of the original one: the game mirrors everything you placed.
