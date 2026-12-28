[← Overview](../README.md) · [All documents](README.md)

# Phantom karts

A phantom is a recorded run that drives with you in a time trial. The original game never shows
your own runs as phantoms. With the patch, the game races you against your own best run, and you
need no helper program.

## Where to find it

Start a time trial in any class. The phantom of the track and the class drives with you. The
game keeps the phantoms in the folder `data\Phantom`.

![result list with the phantom's name](../screenshots/07-phantom-name.png)

## How to use it

- **Your own phantoms.** The game loads phantom files from your PC like all other phantom files.
- **Your best run becomes the phantom.** When you finish a time trial faster than the phantom,
  your run replaces the phantom. A slower run changes nothing.
- **The first run** on a track without a phantom file creates the file. At first, this is every
  track in 200 cc, 250 cc and Tuning.
- **Your name.** When you get a new highscore, the game asks for your name. The game writes this
  name into every new phantom file. The highscore lists show the name instead of
  "PHANTOM KART". The next time, the name page already shows your name. Press Enter to keep it.
- **Downloaded phantoms.** Drag a phantom file onto `MHK2-XXL.exe` to install it, as in the
  original game. This now also works for files from your PC.

You can set the name without a new highscore. It can have 12 characters:

```powershell
py tools\patch_200cc.py --player-name "Name" settings.dat
```

## A phantom for each driver

Each driver keeps their own best run on every track and in every class, beside the phantom of the track.

- **Two phantoms.** When another driver has the phantom of the track and your driver has a best run too, both drive with you. In all other
  cases there is one phantom.
- **Which runs count.** Only your own runs become the best run of a driver. A phantom of another player does not. A phantom that you drove
  before this version counts for its driver.
- **Files.** The runs are in `data\Phantom` as `own-3-NN-D.mhk2`: 3 is the class as in the names of the phantoms, NN the track and D the driver from 0 to 6.
  Delete a file to remove the best run of that driver.

## The times of your drivers

*Highscore* (*Bestzeiten*) → *Time Trial* (*Zeitfahren*) has two views. Change them in the row under the class.

- ***Ranking*** (*Rangliste*) is the list of the game: your five best runs, the phantom and the best lap.
- ***Per driver*** (*Pro Fahrer*) shows the best time of each driver for the whole race, the fastest on top. Drivers without a time are grey.
  The line *Best Lap* below the table is the same in both views.
- **Rows.** ← and → stop at the first and the last track and class, on the page of the championships too. The row of the two views changes with each press.
- **Presets.** Each preset of the tuning class from *Rocket* (*Rakete*) on has its own times. *Tuning: other values* (*Tuning: andere Werte*) shows the best runs with all
  other values together, so these times can come from different settings.
- **Start.** The view starts with the runs since version 1.14. An older best run counts too when it is your own and still the phantom of the track.

## Good to know

- **The phantom is in step with its run.** At every moment it stands where the run stood at
  that time, and it crosses the finish line at the run's time. The original game showed it
  about 0.2 s behind, and at the end it stopped short of the line and jumped back to the
  start. The patch changes only how the game plays a phantom: the files stay as they are, so
  this works for every phantom, the challenges' phantoms too. A phantom recorded at 200 FPS and
  played at 60 FPS, or the other way round, is about 0.02 s off.
- **A replaced phantom is gone**, when it is an imported phantom or a phantom of the original game. Your own runs stay as the best run of
  their driver.
  Keep copies of the phantoms that you want to race again. `mhk2_manager` keeps the original
  phantoms in `data\Phantom\source`.
- **mhk2_manager** does not accept the phantom files of the game as its own custom phantoms,
  because they have no checksum of the manager. The manager and the patched game together are
  not tested.
- **The original game** on the same PC still does not load these files.
- **Online buttons.** *Transfer Phantom Kart* (*Phantom Kart übertragen*) after a time trial is grey, and *Load Phantom Kart* (*Lade Phantom Kart*) in
  *Highscore* (*Bestzeiten*) is gone. They needed the game's online server, which no longer exists. To share a phantom, copy its file from `data\Phantom`.
- **The name** changes only when the game asks for it, or with `--player-name`. The game asks
  when a time trial gets into the top five.
- **File names** of the new classes: `phantom-4-NN.mhk2` (200 cc), `phantom-5-NN.mhk2`
  (250 cc) and `phantom-6-NN.mhk2` (Tuning). NN is the track, 01 to 08. Until the first run,
  the highscore list shows a placeholder phantom with 10:39:99.
- **Presets of the tuning class.** The presets from *Rocket* (*Rakete*) to *Maximum Energy* (*Maximale Energie*) each have their own
  phantoms, as they have their own highscore lists: `phantom-6-rakete-NN.mhk2`, `formel1`,
  `rallye`, `glatteis`, `bremsversagen`, `schwergewicht`, `federgewicht`, `federleicht`,
  `300cc`, `schnecke`, `wahnsinn`, `mondfahrt`, `mondrakete`, `jupiter` and `maxenergie`. A time trial uses
  the phantom of the preset that your values equal. All other values use `phantom-6-NN.mhk2`.
  When you drag such a file onto `MHK2-XXL.exe`, it goes to its preset's file again.
- **mhk2_manager and the presets.** The manager knows only the class of a phantom. With its
  option for best times, it can copy a faster run of a preset into `phantom-6-NN.mhk2` too.
- **Version.** New phantom files start with `V1.1` when the game uses the data of the V1.1
  update (the switch *Settings → V1.1 data*, German *Einstellungen → V1.1-Daten*, see [Good to know](good-to-know.md#limits)).
  Otherwise they start with `V1.0`. The original game always writes `V1.0`.

How the patch does it: [How it works](how-it-works.md#phantom-karts).
