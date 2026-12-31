"""A flat run at full throttle with one Turbodose, from the patcher's force model (sandbox, no game run).

usage: can_model.py            per preset: top speed, what the standing start costs, what one Turbodose saves
       can_model.py --tables   the patcher's line CH_FLAT_START (per set, then per preset: the start's cost minus one Turbodose)
       can_model.py --short    the patcher's table CH_FLAT_SHORT (the second line, for short stretches)
flat_time(values, metres, fire, char): seconds from a standing start over a flat road without a bend, the Turbodose at `fire` seconds
(None: none). The forces are those of model.top_speed (thrust, air, the wheels' load), the gears those of class_model.py. A Turbodose
gives 5 s of 5 times the pull and, above 15 units/s, 1.15 times the gearing (karts.txt [PowerUpInfo]).
"""
import functools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from mhk2patch import consts as c, model

GEARS = (1.0, 1.0, 0.75, 0.5)
CAN_S, CAN_PULL, CAN_SPEED, CAN_FROM = 5.0, 5.0, 1.15, 15.0
DT = 0.004


def force(values, v, gear, can, char=0):
    """(acceleration in units/s2, engine speed)"""
    mass, gd = c.TOP_CHARS[char]
    s, pull, w, d, g = (values[n] * 0.01 for n in (0, 1, 3, 6, 7))
    if can:
        pull *= CAN_PULL
        s *= CAN_SPEED if v > CAN_FROM else 1.0
    ratio = GEARS[gear] / 0.5
    m = mass * w
    rpm = c.TOP_K * gd / s * v * ratio
    t = 1.4 - 0.0002 * rpm if rpm < 4000 else max(0.0, 1.8 - 0.0003 * rpm)
    thrust = min(c.TOP_DRIVE * c.TOP_K * gd * pull * ratio * t, c.TOP_TRACTION * pull, c.TOP_DRIVE_MAX)
    base = m * -c.STOCK_GRAVITY_Y * (c.TOP_LOAD_G * g - c.TOP_CAP)
    vcl = c.DOWNFORCE_SPEED * (values[3] / values[6]) ** 0.5 if values[6] > 0 else 1e9
    over = 0.005 * values[6] * min(v, vcl) ** 2 + base
    res = c.TOP_AIR * v * v + (c.TOP_RUB_LOAD * over + c.TOP_RUB + c.TOP_RUB_LIGHT / w + c.TOP_RUB_G * m * g if over > 0 else 0.0)
    return (thrust - res) / m, rpm


@functools.lru_cache(None)
def flat_time(values, metres, fire=None, char=0, speed=0.0):
    v, x, t, gear = speed, 0.0, 0.0, 3 if speed else 0
    while x < metres and t < 400:
        can = fire is not None and fire <= t < fire + CAN_S
        a, rpm = force(values, v, gear, can, char)
        if rpm > 4000 and gear < 3:
            gear += 1
            continue
        v = max(0.0, v + a * DT)
        x += v * DT
        t += DT
    return t


def best_can(values, metres, char=0, speed=0.0):
    """(seconds saved, when) for the best moment of the Turbodose"""
    none = flat_time(values, metres, None, char, speed)
    return max((none - flat_time(values, metres, f, char, speed), f) for f in (0.0, 0.3, 0.6, 1.0, 1.5, 2.5, 4.0, 6.0, 9.0) if f < none)


def flat_start(col, metres=1200):
    """What a full-throttle run takes longer than the same way at top speed: the standing start minus one Turbodose fired at a good
    moment, from 0.7 s on (earlier the karts jump: the user crashed at 0.3 and 0.4 s, and drove the best run with 0.7 s)."""
    values = tuple(model.challenge_values(col)[:8])
    return min(flat_time(values, metres, f) for f in (0.7, 1.5, 3.0, 5.0)) - metres / model.top_speed(values, 0)


def short_line(col):
    """(seconds per metre, seconds, largest error) of the line through the first metres of a full-throttle run with a Turbodose (CH_FLAT_SHORT): of the
    lines through the first 3, 4... of these lengths the one that is best together with the line of flat_start (the longer one counts)."""
    values, lengths = tuple(model.challenge_values(col)[:8]), (350, 400, 450, 500, 550, 600, 700, 800, 900, 1000)
    times = [min(flat_time(values, m, f) for f in (0.7, 1.5, 3.0, 5.0)) for m in lengths]
    other = [m / model.top_speed(values, 0) + c.CH_FLAT_START[col] for m in lengths]
    best = None
    for n in range(3, len(lengths) + 1):
        x, y = sum(lengths[:n]) / n, sum(times[:n]) / n
        pace = sum((a - x) * (b - y) for a, b in zip(lengths[:n], times)) / sum((a - x) ** 2 for a in lengths[:n])
        error = max(abs(max(pace * m + y - pace * x, o) - t) for m, t, o in zip(lengths, times, other))
        if best is None or error < best[2]:
            best = pace, y - pace * x, error
    return best


def start_cost(col):
    """Seconds that a standing start without a Turbodose loses until the karts' average speed on the tracks (CH_PACE_SHORT_MODEL)."""
    values = tuple(model.challenge_values(col)[:8])
    speeds = [path / laps[col] for path, laps in ((c.CH_PATHS[t], model.challenge_pace_laps(t)) for t in range(8)) if laps[col]]
    average, v, t, x, gear = sum(speeds) / len(speeds), 0.0, 0.0, 0.0, 0
    while v < 0.97 * average and t < 40:
        a, rpm = force(values, v, gear, False, 0)
        if rpm > 4000 and gear < 3:
            gear += 1
            continue
        v = max(0.0, v + a * DT)
        x += v * DT
        t += DT
    return t - x / average


def main():
    if "--short" in sys.argv:
        lines = [short_line(col) for col in range(c.CH_PACE_COLS)]
        cells = ["(%.5f, %.2f)" % one[:2] for one in lines]
        print("CH_FLAT_SHORT = (\n%s\n)" % "\n".join("    %s," % ", ".join(cells[i:i + 6]) for i in range(0, len(cells), 6)))
        cells = ["%.2f" % start_cost(col) for col in range(c.CH_PACE_COLS)]
        print("CH_PACE_SHORT_MODEL = (\n%s\n)" % "\n".join("    %s," % ", ".join(cells[i:i + 16]) for i in range(0, len(cells), 16)))
        print("at most %.2f s off" % max(one[2] for one in lines))
        return
    if "--tables" in sys.argv:
        cells = ["%.2f" % flat_start(col) for col in range(c.CH_PACE_COLS)]
        print("CH_FLAT_START = (\n%s\n)" % "\n".join("    %s," % ", ".join(cells[i:i + 16]) for i in range(0, len(cells), 16)))
        return
    print("preset             top km/h  start costs  Turbodose saves: best over 1200 m from the start (at), flying")
    for k, (name, values) in enumerate(c.TUNE_PRESETS[:c.CH_N_PRESETS]):
        values = tuple(values)
        top = model.top_speed(values, 0)
        save, at = best_can(values, 1200)
        fly = flat_time(values, 1200, None, 0, top) - flat_time(values, 1200, 1.0, 0, top)
        print("%-18s %5.0f    %5.2f s     %5.2f s (%.1f)   %5.2f s" % (name, top * 3.6, flat_time(values, 1200) - 1200 / top, save, at, fly))


if __name__ == "__main__":
    main()
