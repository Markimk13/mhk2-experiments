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

## What opens when

The map shows every step. The text in each box says what opens, and the line with *Win* says which
win opens it. *Everything unlocked* (*Alles freigeschaltet*) opens all of it while it is on.

```mermaid
flowchart TB
    S["<b>Open from the start</b><br>50 cc, time trial, challenges,<br>stats and achievements"]

    A1["<b>1. Advanced: Opponents</b><br>Pace, Improved opponents<br><i>Win any championship</i>"]
    A2["<b>2. More karts</b><br>Computer karts, Starting position,<br>Shortcuts<br><i>Win with a faster Pace than the default<br>or with Improved opponents</i>"]
    A3["<b>3. Per driver</b><br>with its presets, Size, the tab Track<br><i>Win with Computer karts, Starting<br>position or Shortcuts changed</i>"]
    A4["<b>4. Items</b><br>Box respawn, Special items<br>Drivers: Edit and own presets<br><i>Win with a preset of Drivers</i>"]
    A5["<b>5. Per item</b><br>with its presets<br><i>Win with Box respawn or<br>Special items changed</i>"]
    A6["<b>6. Edit items</b><br>Items: Edit and own presets,<br>Size, Hit, Time<br><i>Win with a preset of Items</i>"]
    A7["<b>7. Variants</b><br>Up to five variants of each item<br><i>Win with your own values of Per item</i>"]

    B1["<b>100 cc</b><br><i>Win Championship 2 in 50 cc</i>"]
    B2["<b>150 cc</b><br><i>Win Championship 2 in 100 cc</i>"]
    B3["<b>200 cc</b><br><i>Win Championship 2 in 150 cc</i>"]
    B4["<b>250 cc</b><br><i>Win Championship 2 in 200 cc</i>"]
    B5["<b>Tuning</b><br>with five presets<br><i>Win Championship 2 in 250 cc</i>"]
    B6["<b>Tuning: all presets</b><br>Edit with Gearing and Engine power<br><i>Win a championship in Tuning<br>with a built-in preset</i>"]
    B7["<b>Tuning: the whole page</b><br>Edit with all eight values, own presets<br><i>Win a championship in Tuning with<br>Gearing or Engine power changed</i>"]

    C["<b>In each class from 50 cc to 250 cc</b><br>Championship 2 and tracks 5 to 8<br><i>Win Championship 1 in that class</i>"]

    S --> A1 --> A2 --> A3 --> A4 --> A5 --> A6 --> A7
    S --> B1 --> B2 --> B3 --> B4 --> B5 --> B6 --> B7
    A7 ~~~ C
    B7 ~~~ C
```

- **Left:** the page [*Advanced*](advanced.md) (*Erweitert*) with [*Opponents*](opponents.md)
  (*Gegner*) and [*Items*](items.md). One win opens at most one step here. You can win in any
  class, and in *Championship 1* or *Championship 2*.
- **Right:** the [classes](engine-classes.md#unlocking-every-class), up to the
  [tuning class](tuning-class.md).
- The two sides do not depend on each other. One win can count for both.

Some wins need more than the map says:

- **Step 2:** *Pace* (*Tempo*) has to be faster than the default of the class that you drive: above
  0 % up to 150 cc, above 50 % in 200 cc, above 100 % in 250 cc and *Tuning*. A slower *Pace* does
  not count. For *Improved opponents* (*Verbesserte Gegner*), one kart is enough. *Per driver* has to
  be off, because it hides both rows.
- **Steps 4 and 6:** press → on the row *Per driver* (*Pro Fahrer*) or *Per item* (*Pro Item*) to switch it on. Win
  with another preset than *Standard*. When they open, *Equal pace* (*Gleich schnell*) and *All equal*
  (*Alle gleich*) are already chosen, so one press is enough.
- **Step 7:** switch on *Per item*, change a value under *Edit* (*Bearbeiten*) or choose a preset of
  your own. A built-in preset does not count.

In step 3 and step 5, every change counts, also one that makes the race easier.

The five presets of *Tuning* are *300 cc*, *Rocket*, *Black Ice*, *Moon Ride* and *Snail*.
At your first visit, *300 cc* is already chosen and the cursor is on *Next*. You can drive at once.

![the first tuning page](../screenshots/33-tuning-first.png)

When all presets are open, *Edit* (*Bearbeiten*) changes *Gearing* (*Übersetzung*) and *Engine power*
(*Motorkraft*) of the preset that you chose. The other six values stay those of the preset. A win
counts when your values match no built-in preset, also when the kart is slower. Your changed values
stay when you leave the page or the game.

## Tips

Two more pages come once: after your first achievement, and after your first time trial record.
The first one shows where the [stats and achievements](stats.md) are. The second one explains
that your record is now the phantom that you race against.

## Hidden achievements

Eight [achievements](stats.md) show as *?* until you can earn them:

| Opens | Achievement |
| --- | --- |
| Step 2 | *A hundred against 49* (*Hundert gegen 49*), *Head to head* (*Kopf an Kopf*) |
| Step 3 | *Pros* (*Profis*), *David and Goliath* (*David gegen Goliath*) |
| *Tuning* | *Tuning champion* (*Tuning-Meister*), *500 km/h* |
| *Tuning*, all presets | *Formula 1* (*Formel 1*), *All presets* (*Alle Vorlagen*) |

## Good to know

- **Skip the walkthrough.** Switch on *Everything unlocked* (*Alles freigeschaltet*) in the
  settings. Every setting is open while the switch is on, and no page of the walkthrough comes.
  Your wins still count for the steps.
- **A save of a 1.14 test version.** When all of *Advanced* and the tuning class were open, the
  variants open too. Otherwise you win them with step 7.
- **A save from before 1.14.** With the tuning class open, everything stays open. With a
  *Championship 1* won in any class, you start at step 1. Your values, presets, records and
  achievements stay.
- **Settings that are not open yet.** They do not count in the race or for the highscore lists. The game then uses its own
  values. A value that your save already has comes back with its step.
- **Challenges, stats and the other new pages** are open from the start.
- **Start again.** The command `--lock` locks the new classes and starts the walkthrough again.
  See [the commands](../README.md#commands-build-the-exe-unlock-the-classes).

How the patch does it: [How it works](how-it-works.md#walkthrough).
