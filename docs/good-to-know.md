[← Overview](../README.md) · [All documents](README.md)

# Good to know

Short answers about the patch. The pages of the features have more.

## Limits

- **Speed while racing.** In every class, the race shows the speed of your kart in km/h below
  *Round* (*Runde*) and *Position*. In the two-player game, each player sees the speed of their own
  kart.

  ![speed in the race](../screenshots/16-race-speed.png)
- **Screenshots.** Press *F12* to save a picture of the game. It works in the menus, in a race and on the
  pause page, but not on a loading screen. The picture is a PNG file in the folder `screenshots` of the
  game folder. Its name is the date and time. A note at the bottom left tells you that the file is saved.
  The note is never in a picture. A picture in Full HD has 6 MB.
- **Laps after a jump over the start line.** The game counts a lap only when your kart drives
  through the start line. If your kart flies over it, that lap does not count. The next pass
  through the line counts one lap, with the time of both laps. So the jump costs you one lap.
  Only the tuning class with a high *Gearing* (*Übersetzung*) and a power-up is fast enough for
  this jump.
- **Language.** *Settings → Language* (*Einstellungen → Sprache*) sets the language of all texts: German,
  English, Spanish, French, Italian, Swedish or Japanese. It works at once, with the German and with the English game. The voices of the drivers
  stay as they are in your game. You can add a language: [Languages](translating.md).
- **Menu layout.** The options menu has one line for each setting. The names stand on the left,
  the values on the right. Two headings group the lines: *Sound and graphics* (*Ton und Bild*) and
  *Game* (*Spiel*). The tuning pages and *Opponents* (*Gegner*) use the same two columns. On the pause page, each
  volume is one line, and the items are lower. This makes room for the class and the values.
- **Grey buttons.** A grey button does nothing now, but it can work again later. The arrow keys pass over it, and you cannot click it. For example, *Start race*
  (*Rennen starten*) is grey on a locked track. A button that turns grey while it is selected, such as *Save* (*Speichern*) for a
  challenge, stays selected until you leave it. You can still select locked [levels](challenges.md#levels) and
  [achievements](stats.md) that you do not have yet, because the page shows what to do for them.
- **Files the game needs.** The patched game runs with four files: `MHK2-XXL.exe`,
  `text-en.csv` and the text file of your language in `data\MK2`, and `data\mhk2-00.dat`. The last one comes from
  your game, the others from the zip. `data\mhk2-01.dat` is optional (see the next point).
- **V1.1 data.** The zip has `data\mhk2-01.dat`, the track data of the official V1.1 update. It
  changes walls and placed objects on seven tracks. The game uses it only with the switch
  *Settings → V1.1 data* (*Einstellungen → V1.1-Daten*) on. Restart the game after you change the switch. Until then, the
  line says *(restart)* (*(Neustart)*). The default is *Off* (*Aus*). The English game has the V1.1
  track data in its `data\mhk2-00.dat` already. There the line says *On (game data)*
  (*An (Spieldaten)*) in grey, and you cannot switch it off.

  ![options menu](../screenshots/17-options-unlock.png)
- **Update check.** At each start, the game asks GitHub for the number of the newest release.
  It sends nothing about you or your game. If the release is newer than your patch, the main
  menu shows the button *Update to … available* (*Update auf … verfügbar*). The button opens the
  releases page in your browser. Without internet, the game shows no button.
- **No update check.** Switch *Settings → Check for updates* (*Nach Updates suchen*) to
  *Off*. Then the game never asks GitHub. The default is *On* (*An*).
- **V1.1 data and records.** With *V1.1 data* (*V1.1-Daten*) on, new phantom files start with `V1.1`. The
  medal times of the challenges come from races with the data of V1.0.
- **Menu keys.** On a button, ← and → work like ↑ and ↓. On a line with ◀ ▶, they change the
  value. The pause page keeps ← and → for its volumes only. Hold an arrow key to move on: after
  0.4 seconds, 10 steps per second. The patch's buttons click like the game's own.

## Not tested

- Two-player games in the new classes, or with the switch *60 FPS driving physics* (*60-FPS-Fahrphysik*) on.
- Full races with the V1.1 data. A test drove 8 seconds on each track in 250 cc.
- Improved computer karts in 100 cc and 200 cc (see [Opponents](opponents.md)).

## Problems and reports

- **How the patch was tested.** The patch was played by hand in fullscreen, in the new classes
  and against own phantoms. The measurements come from test copies of the game in a window, with
  simulated input. Reports from your races help.
- **Report a problem with a recording.** Record the race with the
  [race recorder](recording.md#report-a-problem-with-a-recording) and attach the video to the
  issue. A video shows what happened better than a description.
- **Open points and reports** are [GitHub issues](https://github.com/Markimk13/mhk2-experiments/issues).
