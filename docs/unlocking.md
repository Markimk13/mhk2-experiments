[← Overview](../README.md) · [All documents](README.md)

# Unlocking: what opens when

The patch has many new things. A new player does not get all of them at once. Wins and medals open
them step by step, and short pages in the game explain them. One switch opens everything at once.

## Everything unlocked

*Everything unlocked* (*Alles freigeschaltet*) is a switch in the settings:

1. Open *Main Menu → Settings* (*Hauptmenü → Einstellungen*).
2. Select *Everything unlocked*.
3. Press ← or →, or click an arrow, to set it to *On* (*An*).

![options menu with the switch on](../screenshots/17-options-unlock.png)

While the switch is on, all six classes, tracks, championships, settings and challenges are open. No page explains
the steps.

The switch does not change your progress. Set it to *Off* (*Aus*), and everything that you did not
win is locked again. Wins and medals count as usual while the switch is on.

## Where to find it

You do not have to start anything. After a win that opens something, the game shows its page in
place of the main menu. *Next* (*Weiter*) leads to the main menu.

![a page about a new setting](../screenshots/32-walkthrough.png)

The page *Select Championship* (*Meisterschaft wählen*) shows your next goal in orange, such as
*Next goal: change something about the items and win.* The [challenge page](challenges.md) shows its next goal above the tabs.

## What opens when

The map shows every step. The text in each box says what opens. The line in italics says what you
have to win for it.

```mermaid
flowchart TB
    S["<b>Open from the start</b><br>50 cc, time trial,<br>stats and achievements"]

    A1["<b>1. Advanced: Opponents</b><br>Pace, Improved drivers<br><i>Win any championship</i>"]
    A2["<b>2. More karts</b><br>Computer karts, Starting position,<br>Shortcuts<br><i>Win with a faster Pace than the default<br>or with Improved drivers</i>"]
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

    D1["<b>Challenges</b><br>Levels 1.1 to 1.8, 2 players<br><i>Win Championship 2 in 150 cc</i>"]
    D2["<b>Daily</b> and levels 2.1 to 2.8<br><i>Bronze in level 1.8</i>"]
    D3["<b>Saved list, Save</b> and levels 3.1 to 3.8<br><i>Bronze in level 2.8</i>"]
    D4["<b>Random</b> and levels 4.1 to 4.8<br><i>Bronze in level 3.8</i>"]
    D5["<b>Enter seed</b> and levels 5.1 to 5.8<br><i>Bronze in level 4.8</i>"]
    D6["<b>Month, Last month</b> and levels 6.1 to 6.8<br><i>Bronze in level 5.8</i>"]

    S --> A1 --> A2 --> A3 --> A4 --> A5 --> A6 --> A7
    S --> B1 --> B2 --> B3 --> B4 --> B5 --> B6 --> B7
    B2 --> D1 --> D2 --> D3 --> D4 --> D5 --> D6
    A7 ~~~ C
    B7 ~~~ C
```

- **Settings:** the page [*Advanced*](advanced.md) (*Erweitert*) with [*Opponents*](opponents.md)
  (*Gegner*) and [*Items*](items.md), the boxes with a number.
- **Classes:** from 50 cc to the [tuning class](tuning-class.md).
- **Challenges:** the [levels](challenges.md#levels) and the other kinds of [challenges](challenges.md).
- Settings and classes do not depend on each other. One win can count for both. The challenges start after a win in 150 cc.

## Classes, championships and tracks

Each class opens when you win *Championship 2* (*Meisterschaft 2*) in the class before it. The game
shows *You have unlocked the tuning class!* after *Championship 2* in 250 cc. Until then, *Highscore*
(*Bestzeiten*) leaves out the lists of the tuning class.

![tuning class unlocked](../screenshots/14-unlock-tuning.png)

*Championship 2* and tracks 5 to 8 open when you win *Championship 1* in that class. The tuning class
has all 8 tracks and both championships from the start.

## Opponents and items

One win opens at most one step. You can win in any class, and in *Championship 1* or
*Championship 2*. Some wins need more than the map says:

- **Step 2:** *Pace* (*Tempo*) has to be faster than the default of the class that you drive: above
  0 % up to 150 cc, above 50 % in 200 cc, above 100 % in 250 cc and *Tuning*. A slower *Pace* does
  not count. For *Improved drivers* (*Verbesserte Fahrer*), one kart is enough. *Per driver* has to
  be off, because it hides both rows.
- **Steps 4 and 6:** press → on the row *Per driver* (*Pro Fahrer*) or *Per item* (*Pro Item*) to switch it on. Win
  with another preset than *Standard*. When they open, *Equal pace* (*Gleich schnell*) and *All equal*
  (*Alle gleich*) are already chosen, so one press is enough.
- **Step 7:** switch on *Per item*, change a value under *Edit* (*Bearbeiten*) or choose a preset of
  your own. A built-in preset does not count.

In step 3 and step 5, every change counts, also one that makes the race easier.

## The tuning class

The five presets of *Tuning* are *300 cc*, *Rocket*, *Black Ice*, *Moon Ride* and *Snail*.
At your first visit, *300 cc* is already chosen and the cursor is on *Next*. You can drive at once.

![the first tuning page](../screenshots/33-tuning-first.png)

When all presets are open, *Edit* (*Bearbeiten*) changes *Gearing* (*Übersetzung*) and *Engine power*
(*Motorkraft*) of the preset that you chose. The other six values stay those of the preset. A win
counts when your values match no built-in preset, also when the kart is slower. Your changed values
stay when you leave the page or the game.

## Challenges

The button *Challenge* (*Herausforderung*) on *Race Mode* (*Rennmodus*) is grey until you win *Championship 2* in 150 cc. Then
the tab *Levels* (*Level*) and the challenge for *2 players* (*2 Spieler*) open. A bronze medal or better opens the next level. The first
level of a new group opens one more part:

| Open level | New |
| --- | --- |
| 2.1 | The tab *Daily* (*Täglich*) |
| 3.1 | The tab *Saved list* (*Gespeicherte*) and the button *Save* (*Speichern*) |
| 4.1 | The tab *Random* (*Zufall*) |
| 5.1 | The button *Enter seed* (*Seed eingeben*) |
| 6.1 | The levels of the month and of the month before |

What is not open yet is grey. The line above the tabs says which level needs bronze next. After
you open a part, this line names it in green until you use it.

[Two players](challenges.md#two-players) get more with the same levels:

| Open level | Stretches | Presets |
| --- | --- | --- |
| 1.1 | Levels 1.1 to 2.8 | *50 cc* to *250 cc* and the five first presets of *Tuning* |
| 2.1 to 3.1 | The open groups and the next one | All presets with a name, without *Maximum Energy* (*Maximale Energie*) |
| 4.1 to 5.1 | The open groups and the next one | *Maximum Energy* and each *Mix* too |
| 6.1 | All levels, also those of the month and of the month before | The same |

## Tips

Two more pages come once: after your first achievement, and after your first time trial record.
The first one shows where the [stats and achievements](stats.md) are. The second one explains
that your record is now the phantom that you race against.

## Hidden achievements

These [achievements](stats.md) show as *?* until you can earn them:

| Opens | Achievement |
| --- | --- |
| Step 2 | *A hundred against 49* (*Hundert gegen 49*), *Head to head* (*Kopf an Kopf*) |
| Step 3 | *Pros* (*Profis*), *David and Goliath* (*David gegen Goliath*) |
| *Tuning* | *Tuning champion* (*Tuning-Meister*), *500 km/h* |
| *Tuning*, all presets | *Formula 1* (*Formel 1*), *All presets* (*Alle Vorlagen*) |
| Challenges | *Gold!*, *All levels done* (*Alle Level geschafft*), *Gold collector* (*Goldsammler*), *Challenger* (*Herausforderer*) |
| *Daily* | *Golden days* (*Goldene Tage*), *One week* (*Eine Woche*) |
| *Random* | *Well mixed* (*Gut gemixt*) |
| Levels of the month | *Golden month* (*Goldener Monat*) |

## Saves from before

Your values, presets, records, medals, saved challenges and achievements stay.

- **A save from before 1.14.** With the tuning class open, all of *Advanced* and of the tuning class stays open. With a
  *Championship 1* won in any class, you start at step 1.
- **A save of a 1.14 test version.** When all of *Advanced* and the tuning class were open, the
  variants open too. Otherwise you win them with step 7.
- **Challenges.** They open by your medals and championships, as for a new player. When you have driven challenges
  before, the page *Challenge* stays open. *Saved list* and *Save* stay open while you have saved challenges.

## Good to know

- **Settings that are not open yet.** They do not count in the race or for the highscore lists. The game then uses its own
  values. A value that your save already has comes back with its step.
- **Commands.** `--unlock` opens the classes up to 250 cc. `--unlock-tuning` also opens the tuning class, all settings
  and all kinds of challenges. The locked levels still need their medals. Both commands write the progress into `settings.dat`, so the switch cannot undo them.
- **Start again.** The command `--lock` locks the new classes and starts all steps again. The challenges stay open when you have driven one before.
  See [the commands](../README.md#commands-build-the-exe-unlock-the-classes).

How the patch does it: [How it works](how-it-works.md#unlocking).
