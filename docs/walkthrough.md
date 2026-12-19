[← Overview](../README.md) · [All documents](README.md)

# Walkthrough: the new settings step by step

The patch has many new settings. A new player does not get all of them at once. Each won
championship opens the next few, and a page in the game explains them.

## Where to find it

You do not have to start anything. After you win a championship, the game shows the page of the
next step in place of the main menu. *Next* (*Weiter*) leads to the main menu.

![a page of the walkthrough](../screenshots/32-walkthrough.png)

The page *Select Championship* (*Meisterschaft wählen*) shows your next goal in orange, such as
*Next goal: change something about the items and win.*

## The steps

You can win in any class, and in *Championship 1* or *Championship 2*. Each championship opens at
most one step. A changed value always counts, also one that makes the race easier.

| Step | What opens | How to open it |
| --- | --- | --- |
| 1 | The button [*Advanced*](advanced.md) (*Erweitert*) with [*Opponents*](opponents.md) (*Gegner*): *Pace* and *Improved opponents* | Win a championship. |
| 2 | *Computer karts* and *Starting position* | Win with *Pace* or *Improved opponents* changed. |
| 3 | [*Items*](items.md): *Box respawn* and *Special items* | Win with *Computer karts* or *Starting position* changed. |
| 4 | *Per character* (*Pro Figur*) with its presets | Win with *Box respawn* or *Special items* changed. |
| 5 | *Per item* (*Pro Item*) with its presets. For *Characters* (*Figuren*): *Edit* and own presets | Win with *Per character* on and a preset other than *Standard*. |
| 6 | For *Items*: *Edit* and own presets. The button *Randomize all* (*Alles zufällig*) | Win with *Per item* on and a preset other than *Standard*. |

The [tuning class](tuning-class.md) has two steps of its own. They do not depend on the steps
above.

| What opens | How to open it |
| --- | --- |
| The tuning class with five presets: *300 cc*, *Rocket*, *Black Ice*, *Moon Ride* and *Snail* | Win *Championship 2* in 250 cc. |
| All presets, *Edit* and own presets | Win a championship in the tuning class with any built-in preset. |

At your first visit, *300 cc* is already chosen and the cursor is on *Next*. You can drive at once.

![the first tuning page](../screenshots/33-tuning-first.png)

## Tips

Two more pages come once: after your first achievement, and after your first time trial record.
The first one shows where the [stats and achievements](stats.md) are. The second one explains
that your record is now the phantom that you race against.

## Good to know

- **Skip the walkthrough.** Switch on *Everything unlocked* (*Alles freigeschaltet*) in the
  settings. Every setting is open while the switch is on, and no page of the walkthrough comes.
  Your wins still count for the steps.
- **A save from before 1.14.** With the tuning class open, everything stays open. With a
  *Championship 1* won in any class, you start at step 1. Your values, presets, records and
  achievements stay.
- **Settings that are not open yet.** They do not count in the race. The game then uses its own
  values. A value that your save already has comes back with its step.
- **Challenges, stats and the other new pages** are open from the start.
- **Start again.** The command `--lock` locks the new classes and starts the walkthrough again.
  See [the commands](../README.md#commands-build-the-exe-unlock-the-classes).

How the patch does it: [How it works](how-it-works.md#walkthrough).
