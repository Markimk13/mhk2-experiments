[← Overview](../README.md) · [All documents](README.md)

# 60 FPS physics switch

At high frame rates, the original game makes the kart slower and slippery, and it hops at
random. The switch *60 FPS driving physics* (*60-FPS-Fahrphysik*) makes the kart drive at every
frame rate as it does at 60 FPS.

## Where to find it

1. Open *Main Menu → Settings* (*Hauptmenü → Einstellungen*).
2. Select *60 FPS driving physics*.
3. Press Enter, ← or →, or click an arrow, to set it to *On* (*An*) or *Off* (*Aus*).

![options menu](../screenshots/06-options-60fps-physics.png)

The game saves the switch in `settings.dat` with its other settings. The default is *On*.

## The settings

| Setting | What it does |
| --- | --- |
| *Off* | The original game. At high frame rates, the kart drives worse. |
| *On* | The kart drives at every frame rate as it does at 60 FPS |

**When to switch it on.** Switch it on when your game runs faster than about 100 FPS. The game
runs at up to 200 FPS. At 60 FPS, the switch changes nothing.

**Why the game drives differently.** The springs of the wheels get softer when the frame rate
gets higher. At 200 FPS, the kart sits lower. At speed, the downforce presses the body of the
kart onto the road. Then the tyres carry less weight and have less grip. You feel this as slow,
slippery driving, "like ice", and as random hops.

You can also set the switch with the game closed:

```powershell
py tools\patch_200cc.py --physics60 on settings.dat
```

## Good to know

- **Power-ups of the computer karts.** Without the patch, the computer karts fire their
  power-ups almost two times as often at 200 FPS as at 60 FPS. The patch corrects this at every
  frame rate, also with the switch off.
- **What the switch does not change.** At 200 FPS, the game reads your controls more often than
  at 60 FPS. Two small effects also stay: the computer karts steer only in every second frame,
  and a wheel in the air slows its turning by 0.5 % in each frame.
- **Light karts with much downforce.** With the preset *Featherweight* (*Federleicht*), the body
  of the kart touches the road often, also with the switch on. At 200 FPS, this makes the kart
  about 5 to 25 km/h slower than at 60 FPS. The normal classes differ by about 2 km/h at most.
- **Tuning class:** switch it on at high frame rates. Much downforce makes the problem stronger.
- **Use the switch, not a 60 FPS limit.** A frame limiter (for example RivaTuner) can hold the
  game at 60 FPS. Then strong tuning values like the preset *Formula 1* (*Formel 1*) cause crash sounds in
  almost every curve. The driver shakes, and the stats count more *Crashes* (*Unfälle*). Let the
  game run at up to 200 FPS and switch *60 FPS driving physics* on instead.
- **Top speed on the pause page.** With the switch off, the pause page shows the top speed at
  200 FPS. That is about 0.77 of the top speed with the switch on. At lower frame rates, the kart
  is faster than this number. At 60 FPS, it is as fast as with the switch on.

## Details

This section is for players who want the numbers.

The game runs one physics step in each frame when a frame is shorter than 1/60 s. The springs
depend on the length of that step. At 200 FPS, they are 3.3 times softer and about 6 times less
damped than at 60 FPS. The problem starts at about 100 to 120 FPS. At 200 FPS, the body of the
kart touches the road from about 60 % of the top speed.

Tests in the patched game: 150 cc time trial, first track, the same scripted inputs, game units.

| | 60 FPS | 200 FPS, *Off* | 200 FPS, *On* |
| --- | --- | --- | --- |
| Height of the kart on the grid | 3.450 | 3.416 | 3.449 |
| Speed 2.5 s after a standing start | 37.5 | 32.8 | 37.8 |
| Weight not carried by the wheels, on the straight | ≈ 0 % | 20 % | 2 % |
| Sideways acceleration in a full turn | 54 | 36 | 55 |

With the switch on at 200 FPS, the speed curve is the curve of 60 FPS, about 0.05 s earlier.
After a shift of 0.05 s, the two curves agree within 0.1 %.

**Top speed with the switch off.** The tests used Moorhuhn on an endless straight at 200 FPS.

| Class | Switch on | Switch off, 200 FPS |
| --- | --- | --- |
| 50 cc | 130 km/h | 99 km/h |
| 100 cc | 156 km/h | 119 km/h |
| 150 cc | 180 km/h | 132 km/h |
| 200 cc | 206 km/h | 167 km/h |
| 250 cc | 220 km/h | 171 km/h |

The share is 0.73 to 0.81. The pause page uses 0.77 for every class and tuning value.

**Power-ups.** The original game lets a computer kart fire its power-up with a chance of 1 in
800 in each frame. At 60 FPS, this is after 13 s on average. At 200 FPS, it is after 4 s. On
the first track, the karts fired 21 to 23 power-ups per minute at 200 FPS, against 12 at
60 FPS. They hit each other much more often, stood frozen after hits, and the game put them
back on the track. The patch counts the chance for each second, not for each frame.

**Crash sounds at 60 FPS.** The game compares the change of the kart's speed in one frame with
a fixed limit. A frame at 60 FPS is 3.3 times longer than at 200 FPS. So the same force in a
curve gives a 3.3 times larger change. With the strong tuning values of the tuning class, this
change passes the limit in most curves. In two races on the first track at 60 FPS, the game
played about 30 crash sounds per minute for the player. In races with the same tuning values
at 200 FPS, it played 1 to 2. The original classes are slower and cause these sounds rarely.

**The body on the road.** The switch corrects the springs, not the contact of the body with the
road. At 60 FPS, a light kart hops off the road between two contacts. At 200 FPS, its body stays
on the road and slows the kart. On the climb of *Castle* (*Burg*), *Featherweight* reaches 247 km/h
at 60 FPS and 199 km/h at 200 FPS, 2 s after the same start. Physics with 60 fixed steps per second
would remove this difference. The patch does not use them, because fast karts then get more hard
hits. With *Formula 1* on *Castle*, a race had 34 hard hits at 60 FPS and 14.5 at 200 FPS.

How the patch does it: [How it works](how-it-works.md#60-fps-physics-switch).
