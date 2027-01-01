"""What the game computes with the patch's code, the same in Python: "Am Limit" and the top
speed of a set of tuning values, a challenge's draw, its medal times, seeds and dates.
The tests compare the game with these; the patcher takes its tables from them.
"""
import functools
import math
import re
import struct

from .consts import *
from .texts import text_overrides


def limit_x(k, v):
    """log2 distance of value v of row k from its default (see LIMIT_POINTS)."""
    d = TUNE_ROWS[k][3]
    shift = 25 if k == 6 else 0
    return math.log2((v + shift) / (d + shift))


def limit_table():
    """Points of every channel for every grid step of every row: [row][step] -> tuple."""
    tab = []
    for k, (lo, hi, step, _) in enumerate(TUNE_ROWS[:PRESET_VALUES]):
        rows = []
        for v in range(lo, hi + 1, step):
            x = limit_x(k, v)
            pts = []
            for ch in LIMIT_CHANNELS:
                terms = LIMIT_POINTS[k].get(ch, ())
                p = int(round(LIMIT_SCALE * sum(slope * max(0.0, side * x - knot) for side, knot, slope in terms)))
                pts.append(max(-128, min(127, p)))
            rows.append(tuple(pts))
        tab.append(rows)
    return tab


def tune_limit(values):
    """What the game computes: (level 0 / 1 / 2, risk, push) for the eight values (more are
    ignored); mirrors tune_limit."""
    tab = limit_table()
    ch = [0] * len(LIMIT_CHANNELS)
    for k, (lo, hi, step, _) in enumerate(TUNE_ROWS[:PRESET_VALUES]):
        idx = min(max(0, values[k] - lo) // step, (hi - lo) // step)
        for c, p in enumerate(tab[k][idx]):
            ch[c] += p
    for a, b, shift in LIMIT_PAIRS:
        pa, pb = ch[LIMIT_CHANNELS.index(a)], ch[LIMIT_CHANNELS.index(b)]
        if pa > 0:
            ch[0] += (pa * pb) >> shift
    risk, push = ch[0], ch[1]
    level = 0 if push < LIMIT_PUSH_MIN or risk >= LIMIT_RISK_MAX else 2 if risk >= LIMIT_RISK_HARD else 1
    return level, risk, push


def challenge_sets():
    """The CH_SET_COUNT sets of tuning values a challenge picks from (draw version 1)."""
    return list(CH_SETS_V1)


def challenge_mix(h):
    """MurmurHash3's finalizer on 32 bits, a bijection (mirrors ch_mix)."""
    for k, shift in enumerate(CH_MIX_SHIFT):
        h ^= h >> shift
        if k < len(CH_MIX_MUL):
            h = (h * CH_MIX_MUL[k]) & 0xFFFFFFFF
    return h


def challenge_stretch(seed):
    """(track, number of the start 0..399, number of the length 0..249) of a seed; each triple belongs to one
    of the 800000 seeds."""
    t, r = divmod(seed, CH_TRACK_SEEDS)
    k, j = divmod((r * CH_R_MUL + CH_R_ADD) % CH_TRACK_SEEDS, CH_LENGTHS)
    j = (j + k * k) % CH_LENGTHS
    k = (k + j * j) % CH_STARTS
    return t - 1 & 7, k, j


def challenge_short(seed):
    """The number 0..37 of the length of a short stretch, None for the other seeds (mirrors ch_split)."""
    m = (challenge_stretch(seed)[2] * CH_SHORT_MUL + CH_SHORT_ADD) % CH_LENGTHS
    return m if m < CH_SHORT else None


def challenge_seed_version(seed):
    """The draw version that the times of a seed have (mirrors seed_ver)."""
    return CH_DRAW_VERSION if challenge_short(seed) is None else CH_SHORT_VERSION


def _xorshift(state):
    """The numbers of ch_next from CH_SEED = state on."""
    while True:
        state ^= (state << 13) & 0xFFFFFFFF
        state ^= state >> 17
        state ^= (state << 5) & 0xFFFFFFFF
        yield state


def challenge_roll_mix(track, numbers):
    """A Mix (its preset number) that the track (0..7) allows (mirrors mix_any)."""
    while True:
        s = next(numbers) % CH_SET_COUNT
        if not CH_PAIR_OUT[track] >> s & 1:
            return CH_PRESET_MIX + s


def challenge_roll_offers(track, chance, state, stage=len(CH_STAGES)):
    """The three presets that Zufall and two players offer, in the order of the page: chance 0..4 of a Mix, `state` where ch_next begins (mirrors
    offers_make); stage: how far the challenges are open (challenge_stage), which offers_roll makes a chance of 0 of before Zufall is open."""
    numbers, taken, out = _xorshift(state), CH_PRESET_OUT[track] | challenge_presets_out(stage), []
    for _ in range(CH_CHANCE_CAP[chance]):
        if next(numbers) % (CH_CHANCES - 1) < chance:
            mix = challenge_roll_mix(track, numbers)
            while mix in out:
                mix = challenge_roll_mix(track, numbers)
            out.append(mix)
    while len(out) < CH_N_OFFERS:
        k = next(numbers) % CH_N_PRESETS
        if not taken >> k & 1:
            taken |= 1 << k
            out.append(k)
    for n in range(CH_N_OFFERS - 1, 0, -1):
        k = next(numbers) % (n + 1)
        out[n], out[k] = out[k], out[n]
    return tuple(out)


def challenge_day_tuning(day, track):
    """(character, column) of the daily challenge of a day on its track (mirrors ch_draw): the column of the pace tables
    (CH_SET), 0..63 a tuning set, CH_SET_COUNT + k the preset k."""
    nxt = _xorshift(challenge_mix(day | CH_DAY_KEY)).__next__
    char = nxt() % 7
    while CH_CHAR_OUT[track] >> char & 1:
        char = nxt() % 7
    if (challenge_mix(day >> 1 | CH_PAIR_KEY) ^ day) & 1:
        n = nxt() % CH_DAY_SLOTS
        while n >= len(CH_DAY_PRESETS) or CH_PRESET_OUT[track] >> CH_DAY_PRESETS[n] & 1:
            n = nxt() % CH_DAY_SLOTS
        return char, CH_SET_COUNT + CH_DAY_PRESETS[n]
    s = nxt() % CH_SET_COUNT
    while CH_PAIR_OUT[track] >> s & 1:   # a set the computer karts drive badly on this track
        s = nxt() % CH_SET_COUNT
    return char, s


def challenge_values(col):
    """The eight tuning values of a column of the pace tables: a set or a preset."""
    return challenge_sets()[col] if col < CH_SET_COUNT else TUNE_PRESETS[col - CH_SET_COUNT][1]


def challenge_draw(seed, day=0, preset=TUNE_PRESET_DEFAULT, char=0):
    """What the game draws for a seed (mirrors ch_draw): track, start, length (share of the path),
    character, the eight tuning values. day: of a daily challenge (its character and values come from
    the day), 0 for a random one (they are the player's choice: preset, char)."""
    track, k, j = challenge_stretch(seed)
    short = challenge_short(seed)
    lo, step = CH_LEN_TAB[track]
    if short is not None:
        j, (lo, step) = short, CH_LEN_TAB[len(CH_PATHS) + track]
    share = _f32(_f32(j * _f32(step)) + _f32(lo))
    char, col = challenge_day_tuning(day, track) if day else (char, preset ^ CH_PRESET_MIX)
    return track, _f32(k / CH_STARTS), share, char, challenge_values(col)


def challenge_percent(start):
    """The start in percent as the pages show it (fistp of the float32 product: a half goes to the even number)."""
    return round(_f32(start * 100))


def challenge_pace_cum():
    """The table ch_cum_tab: the 65 points of the cumulative lap time over the path (0 at progress 0, 1 at progress 1) as
    float32, per track from CH_PACE_SHAPE, then per pair of CH_PACE_OWN in the order of the dictionary."""
    out = []
    for shape in CH_PACE_SHAPE + tuple(CH_PACE_OWN.values()):
        total, run, cum = sum(shape), 0, []
        for j in range(65):
            cum.append(_f32(run / total))
            if j < 64:
                run += shape[j]
        out.append(cum)
    return out


def challenge_pace_laps(track):
    """The row of a track in the table ch_pace_pair: the lap time that the medals start from, per set, then per preset (the
    measured one times CH_PACE_REACH; 0: no medals)."""
    return CH_PACE_PAIR[track] + tuple(lap * reach for lap, reach in zip(CH_PACE_PRESET[track], CH_PACE_REACH[track]))


def challenge_pace_rows():
    """The table ch_cum_row: per track and column of the pace tables the row of challenge_pace_cum(): the track's, or the
    pair's own (CH_PACE_OWN)."""
    own = {key: len(CH_PACE_SHAPE) + n for n, key in enumerate(CH_PACE_OWN)}
    return [[own.get((track, col - CH_SET_COUNT), track) for col in range(CH_PACE_COLS)] for track in range(len(CH_PATHS))]


@functools.lru_cache(None)
def _col_top(col, char):
    return top_speed(challenge_values(col), char)


def challenge_flat(col, char=0):
    """The medals' full-throttle limit (CH_FLAT_MARGIN) of a column of the pace tables and a driver: the seconds per metre and the
    seconds that do not depend on the length, on the scale of the reference (gold is CH_MEDAL_FACTORS[0] of it)."""
    k, s = CH_FLAT_MARGIN / CH_MEDAL_FACTORS[0], col - CH_SET_COUNT
    laps = [CH_PACE_PAIR[track][col] if s < 0 else CH_PACE_PRESET[track][s] for track in range(len(CH_PATHS))]
    best = max([_col_top(col, 0)] + [path / (CH_FLAT_KARTS * lap) for path, lap in zip(CH_PATHS, laps) if lap])
    return _f32(k / (best * min(1.0, _col_top(col, char) / _col_top(col, 0)))), _f32(k * CH_FLAT_START[col])


def challenge_flat_short(col, char=0):
    """The second limit of a short stretch: there the start and the Turbodose do not fit into a constant (CH_FLAT_SHORT)."""
    k, (pace, start) = CH_FLAT_MARGIN / CH_MEDAL_FACTORS[0], CH_FLAT_SHORT[col]
    long = challenge_flat(col, char)[0] / k * _col_top(col, 0)          # how much slower the driver is, and faster the karts than the model
    return _f32(k * pace * long), _f32(k * start)


def _f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


def challenge_medals(seed, day=0, preset=TUNE_PRESET_DEFAULT):
    """The gold, silver and bronze times of a draw (mirrors ch_medals): each medal a factor on
    the reference time (challenge_ref), rounded to hundredths, plus CH_MEDAL_UP hundredths. (0, 0, 0) with a preset that is
    not measured on the track: no medals."""
    track, start, share, char, _ = challenge_draw(seed, day, preset)
    ref = challenge_ref(track, start, share, char if day else None, _draw_set(seed, day, preset))
    if not ref:
        return 0.0, 0.0, 0.0
    return tuple((round(ref * f * 100) + CH_MEDAL_UP) / 100 for f in CH_MEDAL_FACTORS)


def challenge_ref(track, start, share, char, s):
    """The computer karts' time over a stretch: (lap time of set s on the track * share of the
    lap time over the stretch + standing loss of the set) * factor of the character (None: 1, the player's choice). At least the
    full-throttle limit (challenge_flat) of the driver, None: of the Moorhuhn.
    s: a column of the pace tables (challenge_day_tuning); 0 when it is not measured (Maximale Energie has no column)."""
    laps, loss = challenge_pace_laps(track), CH_PACE_LOSS + CH_PACE_PRESET_LOSS
    if s >= CH_PACE_COLS or not laps[s]:
        return 0.0
    cum = challenge_pace_cum()[challenge_pace_rows()[track][s]]

    def c(p):
        j = min(max(int(p * 64), 0), 63)
        return cum[j] + (p * 64 - j) * (cum[j + 1] - cum[j])
    e = _f32(start + share)
    part = c(e - 1.0) + 1.0 if e >= 1.0 else c(e)
    short = _f32(share) < _f32(CH_LEN_TAB[track][0])
    ref = ((part - c(start)) * laps[s] + (CH_PACE_SHORT_LOSS if short else loss)[s]) * (1.0 if char is None else CH_PACE_CHAR[char])
    limits = [challenge_flat(s, char or 0)] + [challenge_flat_short(s, char or 0)] * short
    return max([ref] + [share * CH_PATHS[track] * pace + begin for pace, begin in limits])


def _draw_set(seed, day=0, preset=TUNE_PRESET_DEFAULT):
    """The column of the pace tables of a draw (CH_SET in the game): its tuning set, or CH_SET_COUNT + its preset."""
    return challenge_day_tuning(day, challenge_stretch(seed)[0])[1] if day else preset ^ CH_PRESET_MIX


def challenge_parse_seed(text):
    """A typed seed (mirrors ch_parse): (version, seed), or None when it is no seed. Spaces do not count; the
    rest must be exactly six digits, the first one 1..8. Longer texts are kept for later draw versions."""
    digits = text.replace(" ", "")
    if len(digits) != CH_SEED_DIGITS or not all("0" <= c <= "9" for c in digits):
        return None
    seed = int(digits)
    return (CH_DRAW_VERSION, seed) if CH_SEED_FIRST <= seed < CH_SEED_FIRST + CH_SEED_COUNT else None


def challenge_seed_text(seed):
    """The seed as the pages show it: two blocks of three digits."""
    return "%d %03d" % divmod(seed, 1000)


def challenge_daily_seed(day):
    """The seed of *Täglich* (mirrors ch_daily_seed): another track every day, no seed twice in 100000 days."""
    h = ((day >> 3) * CH_DAILY_MUL & 0xFFFFFFFF) >> 16
    track = (h & 6) + (day & 7) * ((h >> 3 & 3) * 2 + 1) & 7
    return (track + 1) * CH_TRACK_SEEDS + day * CH_DAY_MUL % CH_TRACK_SEEDS


def challenge_month(day):
    """The number of the month of a day (mirrors lv_now): year * 12 + month - 1."""
    _, month, year = challenge_date(day)
    return year * 12 + month - 1


def challenge_month_seed(month, k):
    """The seed of level k (0..LV_MONTHLY - 1) of a month (mirrors lv_of): packs of 8 with the tracks in the order of the game."""
    return (k % 8 + 1) * CH_TRACK_SEEDS + (month * 32 + k) * CH_DAY_MUL % CH_TRACK_SEEDS


def challenge_month_presets(month):
    """The presets of the 24 levels of a month (mirrors lv_preset): a place in CH_DAY_PRESETS per level, then the next one that the track allows, that was not there
    yet, and that neither the level before nor one on the same track has. When none is left, all count as new."""
    if 0 <= month - LV_MONTH_FIRST < len(LV_MONTH_SET):
        return LV_MONTH_SET[month - LV_MONTH_FIRST]
    out, used = [], 0
    for k in range(LV_MONTHLY):
        first = challenge_mix(month << 5 | k | LV_PRESET_KEY) % len(CH_DAY_PRESETS)
        around = {out[k - back] for back in (1, 8, 16) if k >= back}
        while True:
            free = [p for n in range(len(CH_DAY_PRESETS)) for p in [CH_DAY_PRESETS[(first + n) % len(CH_DAY_PRESETS)]]
                    if not (CH_PRESET_OUT[k & 7] | used) >> p & 1 and p not in around]
            if free:
                break
            used = 0
        out.append(free[0])
        used |= 1 << free[0]
    return tuple(out)


def challenge_month_slot(month, k):
    """The number of the phantom file of level k of a month (mirrors lv_want), 0..141: month-<slot // 3 + 1>-1."""
    return ((month & 1) * LV_MONTHLY + k) * LV_MONTH_FILES


def challenge_month_entry(rows, month, k):
    """Where a new time of a month's level goes in levels1.dat (mirrors lv_match): the index of its entry, of the one whose number it takes, or
    None for a new entry at the end. rows: (day, seed, preset, slot, ...) per entry."""
    seed = challenge_month_seed(month, k)
    key = (LV_MONTH_BIT | month, seed, challenge_month_presets(month)[k])
    have = [n for n, r in enumerate(rows) if tuple(r[:3]) == key]
    same = [n for n, r in enumerate(rows) if r[0] & 0x80000000 and r[3] == challenge_month_slot(month, k)]
    return have[0] if have else same[-1] if same else None


def challenge_level_id(n, month):
    """The id of number n (1..LV_ALL) of all levels in a month (mirrors lv_all): the 48 levels, the 24 of the month, the 24 of the month
    before. The id is what CH_LEVEL holds: 1..48, or month << 8 | 1..24."""
    if n <= LV_LEVELS:
        return n
    n -= LV_LEVELS
    return month << LV_MONTH_ID | n if n <= LV_MONTHLY else month - 1 << LV_MONTH_ID | n - LV_MONTHLY


def challenge_theme(level):
    """The theme (THEMES) of an id: its pack's or its month's (mirrors theme_of); -1 without a level."""
    if level < 1 << LV_MONTH_ID:
        return (level - 1) // CHL_ROWS if level else -1
    return THEME_MONTH0 + (level >> LV_MONTH_ID) % 12


def challenge_group(place, count, step):
    """The place that left (step -1) or right (1) on a row of a challenge list leads to (mirrors ch_group): the same row of the group of CHL_ROWS
    before or behind, in a shorter group its last row. Two groups turn over, more stop at both ends."""
    groups = (count + CHL_ROWS - 1) // CHL_ROWS
    group = place // CHL_ROWS + step
    if not 0 <= group < groups:
        if groups != 2:
            return place
        group %= 2
    return min(group * CHL_ROWS + place % CHL_ROWS, count - 1)


def challenge_level_of(level):
    """(seed, preset) of an id (mirrors lv_of)."""
    if level < 1 << LV_MONTH_ID:
        return CH_LEVEL_KEYS[level - 1]
    month, k = level >> LV_MONTH_ID, (level & 255) - 1
    return challenge_month_seed(month, k), challenge_month_presets(month)[k]


def challenge_levels_open(medals, all_open=False):
    """Which levels are open (mirrors lv_scan), from the medal of each one (0 none): the first, those with a medal, the one behind a
    medal, with "Alles freigeschaltet" every one."""
    return [all_open or not k or bool(m) or bool(medals[k - 1]) for k, m in enumerate(medals)]


def two_player_cents(t):
    """The hundredths of a second of a time, as the game shows it: cut, not rounded, in single precision (mirrors tp_cents, TIME_TEXT)."""
    single = lambda x: struct.unpack("<f", struct.pack("<f", x))[0]
    t = single(t)
    secs = int(t)
    return secs * 100 + int(single(single(t * 100) - secs * 100))


def two_player_settings(block):
    """(three offers instead of all presets, chance of a Mix 0..4, traps) of the settings block of the two players (mirrors tp_set_fit); a block with
    a value that cannot be gives the defaults."""
    offers, chance, traps, magic = (block >> k & 255 for k in (0, 8, 16, 24))
    if offers > 1 or chance >= CH_CHANCES or traps > 1 or magic != TP_SET_MAGIC:
        return two_player_settings(TP_SET_DEFAULT)
    return bool(offers), chance, bool(traps)


def two_player_round(first, second):
    """A round of two players (mirrors tp_score): (who won, the points of both) from the best times of player 1 and 2, 0 for none."""
    a, b = (two_player_cents(t) if t else None for t in (first, second))
    if a == b:
        return TP_NOBODY if a is None else TP_TIE, (0, 0)
    return (TP_P1, (1, 0)) if b is None or a is not None and a < b else (TP_P2, (0, 1))


def two_player_finish(time, own, other, second):
    """A try of two players at the finish (mirrors tp_finish): (applause, not the boo; the round ends). own: the best time of this turn so
    far, other: the other player's, 0 for none; second: the second player's turn. The same hundredth is not faster."""
    beat = other if second else own
    good = not beat or two_player_cents(time) < two_player_cents(beat)
    return good, good and second


def two_player_reopen(file, points, start):
    """What the page of two players opens with after a start of the game (mirrors tp_enter, tp_load, tp_return): "new" for a new round,
    "second" when the second player is next, "result" when the round is decided now. file: the open round (TPR_FIELDS as a dict) or None,
    points and start: from settings.dat, which has those of a decided round only once it was written after it."""
    if not file or file["magic"] != TPR_MAGIC or not file["seed"] or file["version"] != challenge_seed_version(file["seed"]) or file["state"] > TPR_TURN:
        return "new"
    if (file["points1"], file["points2"], file["start"]) != (*points, start):         # booked, or the points of another save
        return "new"
    if file["state"] == TPR_WAITS:
        return "second"
    return "second" if file["phase"] == TP_FIRST else "result"


def challenge_week(day):
    """The Monday of the week of a day (mirrors wk_monday): day 0 was one."""
    return day - day % WK_DAYS


def challenge_week_open(day, today):
    """May the daily challenge of `day` be driven for the week on the day `today` (mirrors wk_open)? This week's, up to today."""
    return challenge_week(today) <= day <= today


def challenge_week_sum(block):
    """The checksum of the week file's block (bytes), its last dword aside (mirrors wk_sum)."""
    h = TRAP_SUM_START
    for w in struct.unpack("<%dI" % (WK_BYTES // 4 - 1), block[:WK_BYTES - 4]):
        h = (h ^ w) * TRAP_SUM_MUL & 0xFFFFFFFF
    return h


def challenge_week_tag(day):
    """The day as its slot has it (mirrors wk_tag)."""
    return day | WK_SHORT if challenge_seed_version(challenge_daily_seed(day)) == CH_SHORT_VERSION else day


def challenge_week_file(times, shown=0):
    """The bytes of the week file (STR_WK_FILE) for {day: time}."""
    slots = [(0, 0.0)] * WK_SLOTS
    for day, time in times.items():
        slots[day % WK_SLOTS] = (challenge_week_tag(day), time)
    block = struct.pack("<III", WK_MAGIC, CH_DRAW_VERSION, shown) + b"".join(struct.pack("<If", *s) for s in slots) + bytes(4)
    return block[:-4] + struct.pack("<I", challenge_week_sum(block))


def challenge_week_times(data):
    """{day: time} of the week file (mirrors wk_read); a damaged one is empty."""
    if len(data) < WK_BYTES or struct.unpack_from("<II", data) != (WK_MAGIC, CH_DRAW_VERSION) or challenge_week_sum(data) != struct.unpack_from("<I", data, WK_BYTES - 4)[0]:
        return {}
    slots = [(day & ~WK_SHORT, day, time) for day, time in struct.iter_unpack("<If", data[WK_HEAD:WK_HEAD + 8 * WK_SLOTS]) if time]
    return {day: time for day, tagged, time in slots if tagged == challenge_week_tag(day)}


def challenge_week_total(times):
    """(how many days have a time, the sum of the times in hundredths as they are shown) (mirrors wk_build)."""
    return len(times), sum(map(two_player_cents, times))


def challenge_week_days(streak, lastday, today):
    """How far "Eine Woche" is on the day `today` (mirrors st_week): the days of this week from Monday on, each driven on its day, 0 with a gap."""
    monday = challenge_week(today)
    if not monday <= lastday <= today or lastday + 1 < today or streak < lastday - monday + 1:
        return 0
    return lastday - monday + 1


def trap_sum(block):
    """The checksum of a block of traps (bytes), with 0 in the place of the sum (mirrors trap_sum)."""
    words = list(struct.unpack("<%dI" % (TRAP_BLOCK // 4), block))
    words[TRAP_HEAD.index("sum")] = 0
    h = TRAP_SUM_START
    for w in words:
        h = (h ^ w) * TRAP_SUM_MUL & 0xFFFFFFFF
    return h


def trap_block(on, time, traps):
    """The block of the file for traps [(kind, (x, y, z), (qx, qy, qz, qw)) or None] of the best time (float)."""
    table = b"".join(struct.pack("<I7f", t[0], *t[1], *t[2]) if t else bytes(TRAP_SIZE) for t in traps).ljust(TRAPS_N * TRAP_SIZE, b"\0")
    head = [TRAP_MAGIC, TRAP_VERSION, on, struct.unpack("<I", struct.pack("<f", time))[0], sum(1 for t in traps if t), 0]
    head[-1] = trap_sum(struct.pack("<6I", *head) + table)
    return struct.pack("<6I", *head) + table


def trap_reopen(block, time):
    """What the game takes from the block (mirrors trap_load): (on, the table's bytes), None when it is missing, damaged or of another time than
    the first player's (float): then the round goes on without traps."""
    if len(block) != TRAP_BLOCK:
        return None
    head = dict(zip(TRAP_HEAD, struct.unpack_from("<6I", block)))
    kinds = struct.unpack("<%dI" % (TRAPS_N * TRAP_SIZE // 4), block[4 * len(TRAP_HEAD):])[::TRAP_SIZE // 4]
    if (head["magic"], head["version"], head["sum"]) != (TRAP_MAGIC, TRAP_VERSION, trap_sum(block)) or head["on"] > 1:
        return None
    if head["time"] != struct.unpack("<I", struct.pack("<f", time))[0] or head["count"] != sum(1 for k in kinds if k) or not set(kinds) <= {0, *ITEM_TRAPS}:
        return None
    return head["on"], block[4 * len(TRAP_HEAD):]


def challenge_random_seed(ticks):
    """The seed of *Zufall* from GetTickCount (mirror of `ch_update_random`)."""
    return CH_SEED_FIRST + challenge_mix(ticks & 0xFFFFFFFF) % CH_SEED_COUNT


def challenge_date(day):
    """(day, month, year) of a day number (days since 1601-01-01), as `ch_date` computes it
    (H. Hinnant's civil_from_days, unsigned 32-bit divisions)."""
    z = day + CH_DAYS_1601_TO_0
    era, doe = divmod(z, 146097)
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1
    m = mp + 3 if mp < 10 else mp - 9
    return d, m, yoe + era * 400 + (m <= 2)


def limit_line(values, lang="de", char=0):
    """The line the tuning pages show for the eight values (with its tags, and the top speed for the
    character), as the game prints it."""
    level, risk, push = tune_limit(values)
    texts = dict(text_overrides(lang, "x"))
    tid = (TXT_LIMIT_OVER if risk >= LIMIT_RISK_MAX else TXT_LIMIT_LOW if push < LIMIT_PUSH_MIN
           else TXT_LIMIT[level - 1])
    return texts[tid] % (max(0, push), max(0, risk)) + texts[TXT_TOP] % top_kmh(values, char)
def top_speed(values, char=0):
    """Top speed in units/s for the values (gearing in hundredths, the rest in percent) and a
    character; mirrors tune_top (which computes in single precision)."""
    mass, gd = TOP_CHARS[char if 0 <= char < len(TOP_CHARS) else 0]
    k = TOP_K * gd
    s, pull, w, d, g = (values[n] * 0.01 for n in (0, 1, 3, 6, 7))
    m = mass * w
    kv = k / s
    drive = TOP_DRIVE * k * pull
    drive_cap = min(TOP_TRACTION * pull, TOP_DRIVE_MAX)
    vcl = DOWNFORCE_SPEED * math.sqrt(values[3] / values[6]) if values[6] > 0 else 1e9
    base = m * -STOCK_GRAVITY_Y * (TOP_LOAD_G * g - TOP_CAP)
    rub = TOP_RUB + TOP_RUB_LIGHT / w + TOP_RUB_G * m * g
    lo, hi = 0.0, 6000.0 / kv
    for _ in range(TOP_STEPS):
        v = (lo + hi) * 0.5
        rpm = kv * v
        t = 1.4 - 0.0002 * rpm if rpm < 4000 else 1.8 - 0.0003 * rpm
        th = min(drive * t, drive_cap)
        vd = min(v, vcl)
        over = 0.005 * values[6] * vd * vd + base
        res = TOP_AIR * v * v + (TOP_RUB_LOAD * over + rub if over > 0 else 0.0)
        if res < th:
            lo = v
        else:
            hi = v
    return lo
def equal_values(values, tempo):
    """The values a computer kart at `tempo` percent drives with, for its top speed (chars_eq_vals):
    the gearing times 1 + OPP_SPEED_K (tempo - 100) / 100, rounded to a hundredth (fistp, to the
    even one at .5), the pull times tempo / 100, cut to a whole percent."""
    values = list(values)
    values[0] = round(values[0] * (1 + OPP_SPEED_K * (tempo - 100) / 100))
    values[1] = values[1] * tempo // 100
    return values


def class_values(cls, tune_values=None):
    """The eight values top_speed takes for a class: 50..250 cc those of TUNE_PRESETS, the tuning
    class (5) its own values (chars_equal; a class above 5 counts as 250 cc)."""
    if cls == 5 and tune_values is not None:
        return list(tune_values[:8])
    return list(TUNE_PRESETS[cls if 0 <= cls < 5 else 4][1])


def equal_tempos(values):
    """"Gleich schnell" for a class or tuning values (chars_equal): the tempo of each character.
    Target: the highest top speed of the seven at 100 %. Each character the lowest tempo from
    EQ_TEMPO_MIN in steps of 1 whose top speed reaches the target or comes within EQ_WALL of its own
    top speed at TEMPO_MAX (the speed wall); TEMPO_MAX at most."""
    target = max(top_speed(values, c) for c in range(CHARS))
    out = []
    for c in range(CHARS):
        goal = min(target, top_speed(equal_values(values, TEMPO_MAX), c) - EQ_WALL)
        out.append(next((t for t in range(EQ_TEMPO_MIN, TEMPO_MAX)
                         if top_speed(equal_values(values, t), c) >= goal), TEMPO_MAX))
    return out


def top_const(name):
    return {"hundredth": 0.01, "rpm_max": 6000.0, "drive": TOP_DRIVE, "traction": TOP_TRACTION,
            "drive_max": TOP_DRIVE_MAX, "no_limit": 1e9, "downforce_speed": DOWNFORCE_SPEED,
            "load_g": TOP_LOAD_G, "cap": TOP_CAP, "gravity": -STOCK_GRAVITY_Y, "rub_g": TOP_RUB_G,
            "rub_light": TOP_RUB_LIGHT, "rub": TOP_RUB, "downforce": 0.005, "half": 0.5,
            "rpm_mid": 4000.0, "torque_slope1": 0.0002, "torque_at0": 1.4, "torque_slope2": 0.0003,
            "torque_at0_2": 1.8, "rub_load": TOP_RUB_LOAD, "air": TOP_AIR, "kmh": TOP_KMH}[name]


def top_kmh(values, char=0):
    return int(round(top_speed(values, char) * TOP_KMH))


def top_kmh_pause(values, char=0, phys60=True):
    """The top speed on the pause page: with the switch off, TOP_OFF_PCT percent (top_text_pause)."""
    kmh = top_kmh(values, char)
    return kmh if phys60 else (kmh * TOP_OFF_PCT + 50) // 100


def kart_slot(kart, humans):
    """The slot of the game (0..6) a kart number drives as (issue #16, races of more than 7
    karts): kart numbers 0..6 are the game's own slots; above, the computer karts' slots repeat
    in their order, so with one player karts 7..12 are copies of slots 1..6."""
    if kart < 7:
        return kart
    humans = humans if humans in (1, 2) else 1
    return humans + (kart - humans) % (7 - humans)


def route_chance(chance, caution, place, karts, laps_left=1):
    """A kart's chance (of 256) to take a shortcut (geo_driver.asm, rt_chance; #47): the route's `chance`, in the kart's last lap
    (`laps_left` 1) less by the championship points of its place (0 = first): the first place by the share `caution` (of 256), a
    place without points not at all. In the lap before half of that, earlier the place does not count (user, 2026-12-30)."""
    twice = max(0, 3 - laps_left) * champ_points(place, karts)
    return chance - twice * chance * caution // (256 * 2 * champ_points(0, karts))


def route_fits(size, largest=SIZE_STEPS[-1], smallest=0):
    """May a kart of `size` percent take a shortcut for karts from `smallest` to `largest` (route_fits)?"""
    return smallest <= size <= largest


# The jumps on the shortcuts (sandbox/tools/geo_jumps.inc): the ramp's slope as (sine, cosine), the speed gained up to the edge from
# the check (5 to 15 units from the entry, where the way still runs on the road), (way, height) from the edge where the kart must be
# at least so high, and where at most so high, and the least (gravity + downforce) / speed ^ 2 that holds a kart on the bumps before
# the edge. Fitted to about 1000 jumps, 150 of them with other tuning values (2026-12-29).
ROUTE_JUMPS = (
    (0.245, 0.969523, -3, 10, 0, 30, 2, 0.02),   # Bergwerk 0.08
    (0.555, 0.83185, -1.8, 24, 2.2, 45, 5, 0),   # Bergwerk 0.13
    (0.2, 0.979796, -4.5, 14, -7, 38, 0, 0.031),   # Sumpf 0.55
)


def route_jump(row, speed, mass, downforce=0.5, gravity=-STOCK_GRAVITY_Y):
    """Does a kart get over a jump (geo_driver.asm, rt_fly; #47)? In the air it falls with the gravity and its downforce (along
    its own down axis, which stays that of the ramp), so the flight is a parabola. `downforce` is the coefficient of the car."""
    sine, cosine, gain, near, near_y, far, far_y, hold = ROUTE_JUMPS[row]
    v = speed + gain
    push = min(v * v, DOWNFORCE_SPEED_AIR ** 2) * downforce / mass
    vx, vy, ax, ay = v * cosine, v * sine, push * sine, -push * cosine - gravity

    def height(way):
        t = 2 * way / (vx + math.sqrt(vx * vx + 2 * ax * way))
        return vy * t + ay * t * t / 2
    return push + gravity >= hold * v * v and height(near) >= near_y and height(far) <= far_y


def opp_smart(kart, humans, new_value, char_smart=None, char=0):
    """Does a computer kart drive the learned way (opp_smart, issue #41)? With "Pro Fahrer"
    (`char_smart`: the seven values of the page "Fahrer") the value of its character, else
    "Verbesserte Fahrer" `new_value` counts the computer slots: slot - humans + 1 <= N (at least
    1; a copy counts as its slot, so with one player and 7 karts kart numbers 1..N)."""
    if char_smart is not None:
        return bool(char_smart[char])
    humans = humans if humans in (1, 2) else 1
    return max(1, kart_slot(kart, humans) - humans + 1) <= new_value


def opp_tempo(char_tempo, char, row_tempo, class_tempo, equal=None):
    """The "Tempo" of a computer kart (opp_tempo_car): with "Pro Fahrer" (`char_tempo`: the seven
    values of "Fahrer") its character's, "Standard" (OPP_STANDARD) the class's own; else the row
    of "Gegner" (`row_tempo`, already resolved by opp_tempo). `equal`: the seven tempos of
    equal_tempos while "Gleich schnell" is chosen (km_eqt), they count in place of `char_tempo`."""
    if char_tempo is None:
        return row_tempo
    if equal is not None:
        return equal[char]
    return class_tempo if char_tempo[char] == OPP_STANDARD else char_tempo[char]


def list_entry(entry, presets, slots):
    """The values of entry `entry` of a list of presets ("Fahrer", "Items": figl_ptr, itml_ptr): built-in preset
    k (1..) of `presets`, an own slot (LIST_OWN0.., `slots` with None for an empty one), or None."""
    if 1 <= entry <= len(presets):
        return list(presets[entry - 1])
    if 0 <= entry - LIST_OWN0 < LIST_SLOTS and slots[entry - LIST_OWN0] is not None:
        return list(slots[entry - LIST_OWN0])
    return None


def list_match(values, last, presets, slots):
    """Which entry do the values equal (figl_match, itml_match): the one copied last (`last`) if it still
    does, else the first built-in one, else the first own slot, else 0 ("Geändert")."""
    for entry in (last, *range(1, len(presets) + 1), *range(LIST_OWN0, LIST_ALL)):
        if list_entry(entry, presets, slots) == list(values):
            return entry
    return 0


def grid_target(items, item, way, x=None):
    """Where a way (0 up, 1 down, 2 left, 3 right) leads in a table from an item (grid_target). items: (type, x, y) of
    the page's items, x: the column that up and down keep (default: the item's own). Labels and lines (types 0, 2)
    are left out; at an edge it goes on at the opposite one. Left and right from a button alone in its line: lone_target."""
    own, y0 = items[item][1], items[item][2]
    best, found = 0x7FFFFFFF, item
    for n, (kind, xn, yn) in enumerate(items):
        buttons = min(round(yn), round(y0)) >= GRID_Y_BUTTONS
        dx, dy = round(xn) - round(own if x is None or way > 1 or buttons else x), round(yn) - round(y0)
        same = abs(dy) <= GRID_ROW_TOL
        if kind in (0, 2) or same != (way > 1) or same and not dx:
            continue
        if same:
            score = dx if way == 3 else -dx
            score += GRID_WRAP_X if score < 0 else 0
        else:
            dy = dy if way else -dy
            score = ((dy + GRID_WRAP_Y if dy < 0 else dy) << 12) + abs(dx)
        if score < best:
            best, found = score, n
    return lone_target(items, item, way) if way > 1 and found == item else found


def lone_target(items, item, way):
    """Left (2) and right (3) from a button at the bottom that stands alone in its line (user, 2026-12-23): left to the first
    button of the line above, right to the last one of the line below; without that line, of the one on the other side.
    Only the next line on a side counts, and only with two or more buttons (single ones below each other: nothing)."""
    y0 = round(items[item][2])
    if y0 >= GRID_Y_BUTTONS:
        for side in (-1, 1) if way == 2 else (1, -1):
            off = [(side * (round(y) - y0), round(x), n) for n, (kind, x, y) in enumerate(items) if kind == 1 and round(y) >= GRID_Y_BUTTONS]
            off = [e for e in off if e[0] > GRID_ROW_TOL]
            line = [(x, n) for dy, x, n in off if dy <= min(off)[0] + GRID_ROW_TOL]
            if len(line) > 1:
                return (min if way == 2 else max)(line)[1]
    return item


def page_target(page, items, item, way, x=None):
    """grid_target on a page of GRID_BACK: up and down from a value to the buttons always lead to "Zurück"."""
    first, back = GRID_BACK[page]
    found = grid_target(items, item, way, x)
    return back if way < 2 and item < first <= found else found


def erw_parts(on, preset, std, rows, more):
    """What stands for the whole page "Gegner" or "Items" in the line under the button "Erweitert" (erw_opp,
    erw_items). on: "Pro Fahrer" / "Pro Item" is on and open; preset: the chosen entry. rows, more: the texts of
    the changed values that "on" hides, and of the page's other ones (None: not changed). Returns the list
    of the texts (user, 2026-12-20: the values, not "Geändert"), an entry's number for its name, last (0 "Geändert"; the game names the preset the values come from too, figl_row_name); empty when nothing is
    changed (user, 2026-12-23: no "Standard")."""
    parts = [t for t in (() if on else tuple(rows)) + tuple(more) if t is not None]
    return parts + [preset] if on and preset != std else parts


def erw_line(texts, opp=(), items=(), tune=None, resets=(), custom=None):
    """The lines under the button "Erweitert" (erw_text), and without "Tuning" on the pause page (erw_lines): "Tuning",
    "Gegner", "Items", "Strecke". texts: id -> text; opp, items: what erw_parts returns; tune: the name of the tuning
    values' preset in the tuning class; resets: the texts of the changed rows of "Strecke". Without a changed value: no line.
    custom: opp_custom of the settings, for the grey last line of the championship page (None: the pause page, none);
    own settings always have a line, because hidden rows do not count."""
    opp, items = (", ".join(t if isinstance(t, str) else texts[name0 + t] for t in part)
                  for part, name0 in ((opp, TXT_FIGL_NAME0), (items, TXT_ITML_NAME0)))
    lines = [texts[TXT_ERW_PART0 + k] % part for k, part in enumerate((tune, opp, items)) if part]
    lines += [texts[TXT_ERW_PART_RESET] % ", ".join(resets)] if resets else []
    changed = len(lines) - bool(tune)
    if custom is False:
        lines.append(texts[TXT_ERW_NO_COUNT if changed else TXT_ERW_NONE])
    return "<br>".join(lines)


def erw_width(text):
    """How wide a text on the page "Erweitert" counts (erw_width): its characters without tags, W and M twice."""
    return sum(2 if c in "WM" else 1 for c in re.sub("<[^>]*>", "", text))


def erw_wide(text, chars):
    """Has a line of the text more than `chars` characters without its tags (erw_wide)? Then the page writes the lines smaller."""
    return any(len(re.sub("<[^>]*>", "", line)) > chars for line in text.split("<br>"))


def erw_wrap(text):
    """The text on lines of about the same width when it is too wide for one (erw_wrap): each ends at the first space
    from near its share on that has no "%" and no digit behind it."""
    width = erw_width(text)
    if width <= ERW_LINE_WIDTH:
        return text
    step = width // -(-width // ERW_WRAP_LINE)
    out, start, end = "", 0, step - ERW_WRAP_EARLY
    for m in re.finditer(" (?![^<>]*>)(?![%0-9])", text):
        if erw_width(text[:m.end()]) >= end:
            out, start, end = out + text[start:m.start()] + "<br>", m.end(), end + step
            if end + ERW_WRAP_EARLY + step > width:
                break
    return out + text[start:]


def erw_row(texts, desc="", changes=(), room=ERW_ROW_WIDTH):
    """A tab's text with a preset (erw_row_*): the preset's description, else the pieces
    of the list of changed values (changes_*, each with what separates it): as many as fit into the width, then "+ 5 weitere"."""
    if changes:
        if sum(map(len, changes)) > room:
            room -= ERW_MORE_WIDTH
        n = 0
        while n < len(changes) and len(changes[n]) <= room:
            room -= len(changes[n])
            n += 1
        desc = "".join(changes[:n])
        if n < len(changes):
            desc += (", " if n else "") + texts[TXT_CHG_MORE] % (len(changes) - n)
    return erw_wrap(texts[TXT_ERW_ROW_PLAIN] % desc if desc else "")


def erw_item_lines(texts, changes):
    """The text of the tab "Items" with changed values (erw_row_items): a line per item (the pieces of changes_items,
    each line's first starts with <br>) as wide as ERW_ITEM_WIDTH, at most ERW_ITEM_LINES, then "+ 5 weitere"."""
    for again in (0, 1):
        out, more, room, left = "", 0, ERW_ITEM_WIDTH, ERW_ITEM_LINES - again
        for piece in changes:
            if piece.startswith("<br>"):
                left -= 1
                room = ERW_ITEM_WIDTH + 4 if left > 0 else -1
            if len(piece) <= room:
                out, room = out + piece, room - len(piece)
            else:
                more, room = more + 1, -1
        if not more:
            break
    return texts[TXT_ERW_ROW_PLAIN] % (out + (("<br>" if out else "") + texts[TXT_CHG_MORE] % more if more else ""))


def challenge_saved_order(medals, saved=(), new=None):
    """The presets of an entry of Gespeicherte in the order of its picker (sv_mixes): the driven ones, gold, silver, bronze and
    those without a medal, then the others; each group in the usual order, a Mix behind the presets with a name. medals: preset ->
    its medal (3 gold .. 0 none) for the driven ones; saved: the presets saved without a time (of these only a Mix has a place of its
    own); new: the Mix at the end. The first one is what the row shows when it has a time (sv_best)."""
    everyone = CH_PRESET_ORDER[:-1] + tuple(range(CH_PRESET_MIX, CH_PRESET_MIX + CH_SET_COUNT))
    driven = sorted((p for p in everyone if p in medals), key=lambda p: -medals[p])      # (stable: the usual order stays)
    rest = [p for p in everyone if p not in medals and (p < CH_PRESET_MIX or p in saved)]
    return (*driven, *rest, *(() if new is None else (new,)))


def preset_steps(entries, at, kept, way):
    """One press of left (-1) or right (+1) on the row of a preset (tab_step's loop). entries: the numbers there are, in
    order (0 first for a list: off); at: (entry, "Geändert" now); kept: the entry behind which kept values stand, or None.
    The row goes round. Returns the new (at, kept)."""
    entry, changed = at
    places = [p for e in entries for p in ((e, False), (e, True)) if p == at or not p[1] or (e == kept and not changed)]
    k = (places.index(at) + way) % len(places)
    return places[k], (entry if changed else None if places[k][1] else kept)


CHG_ALL = CHG_SUBJECTS - 1      # the row "Alle"


def chg_ratio(v, base):
    """How far a value is from its base, as a ratio in %: 50 and 200 of 100 both give 200, 0 when they are equal, at
    most CHG_FAR (chg_ratio)."""
    if v == base:
        return 0
    lo, hi = min(v, base), max(v, base)
    return max(101, min(CHG_FAR, hi * 100 // lo)) if lo > 0 else CHG_FAR


def chg_fact(texts, kind, prop, val):
    """One changed value as a text without its name (chg_fact)."""
    if kind == CHG_TUNE:
        return texts[TXT_CHG_TUNE0 + prop] % (divmod(val, 100) if not prop else val)
    if kind == CHG_CHARS:
        n, args = ((TXT_CHG_TEMPO_STD, ()) if val == OPP_STANDARD else (TXT_CHG_CHAR0, val),
                   (TXT_CHG_CHAR0 + 1 if val else TXT_CHG_SMART_NO, ()), (TXT_CHG_CHAR0 + 2, val),
                   (TXT_CHG_CHAR0 + 3, val) if val else (TXT_CHG_STR_SIZE, ()))[prop]
        return texts[n] % args
    if prop == ITEM_COL_SHARE and val < 0:
        return texts[TXT_CHG_SHARE_EQUAL if val == CHG_EQUAL else TXT_CHG_SHARE_PLACE]
    if prop == ITEM_COL_DUR:
        if val < 0:                                     # "Alle": in %
            return texts[TXT_CHG_DUR_PCT] % ~val
        whole, tenth = divmod((val + 5) // 10, 10)
        val = texts[TXT_ITEMS_SECS + 1] % (whole, tenth) if tenth else texts[TXT_ITEMS_SECS] % whole
    if prop == ITEM_COL_LIFE and not val:
        return texts[TXT_CHG_LIFE_NEVER]
    return texts[TXT_CHG_ITEM0 + prop] % val


def chg_all(rows, alive, props, key):
    """What all subjects that count and have a property share goes to the row "Alle" (chg_all). key(subject, prop):
    what must be the same, None when it cannot be."""
    for p, have in enumerate(props):
        who = [s for s in alive if s in have]
        if not who or len(who) == 1 < len(alive) or not all(rows[s][p] for s in who):
            continue
        keys = {key(s, p) for s in who}
        if len(keys) == 1 and None not in keys:
            rows[CHG_ALL][p] = (max(rows[s][p][0] for s in who), keys.pop())
            for s in who:
                rows[s][p] = None


def chg_list(kind, rows, only, names, fact, alive=()):
    """The pieces of a description, the strongest deviation first (chg_emit): only: what
    chg_only returns; rows: per subject its changed values (score, value) or None. Subjects with the same ones share an entry. alive: who
    takes part ("Nur Hank: Größe 200 %")."""
    alone = [CHG_ALL] + list(alive if len(alive) == 1 else ())
    out, nur = ([only[0]] if only[0] else []), only[1]
    while True:
        best = max((f[0] for row in rows for f in row if f), default=0)
        if not best:
            return out
        s = next(k for k, row in enumerate(rows) if any(f and f[0] == best for f in row))
        row = rows[s]
        same = [k for k in range(s, len(rows)) if rows[k] == row][:ERW_ITEM_NAMES if kind == CHG_ITEMS else None]
        head = "" if kind == CHG_TUNE else ": " if nur and len(out) == 1 and s in alone else (
            ("<br>" if kind == CHG_ITEMS else "; ") if out else "") + ", ".join(names[k] for k in same) + ": "
        for f in sorted((p for p, f in enumerate(row) if f), key=lambda p: (-row[p][0], p)):
            out.append(head + fact(f, row[f][1]) if head else (", " if out else "") + fact(f, row[f][1]))
            head = ""
        for k in same:
            rows[k] = [None] * len(row)


def chg_only(texts, kind, alive, before, count, names):
    """Who takes part, when that changed (chg_only): "Nur Hank", "Ohne Hank" or "Alle Fahrer", and does
    it name those who do?"""
    if alive == before:
        return "", False
    if len(alive) == count:
        return texts[TXT_CHG_EVERY0 + kind - CHG_CHARS], True
    if kind == CHG_ITEMS and tuple(alive) == ITEM_TRAPS:
        return texts[TXT_CHG_ONLY] % texts[TXT_CHG_TRAPS], True
    few = 2 * len(alive) <= count
    return texts[TXT_CHG_ONLY if few else TXT_CHG_WITHOUT] % ", ".join(
        names[s] for s in range(count) if (s in alive) == few), few


def values_list(vals, frame, lang="de"):
    """A list of tuning values (values_text_id; frame: VALUES_...): those that are not the default, in the text around them."""
    texts = dict(text_overrides(lang, "1.14"))
    std = TUNE_PRESETS[TUNE_PRESET_DEFAULT][1]
    parts = [texts[TXT_CHG_TUNE0 + k] % (v if k else divmod(v, 100)) for k, v in enumerate(vals) if v != std[k]]
    per_line, more = frame >> 16 & 0x7FFF, frame >= VALUES_MORE
    out = ""
    for k, part in enumerate(parts + [""] * more):
        out += ("" if not k else "," + (" " if k % per_line else "<br>")) + part
    if not parts:
        out = texts[TXT_VALUES_NONE] + (", " if more else "")
    return texts[frame & 0xFFFF] % out


def changes_tune(texts, values, base=None):
    """The changed tuning values (chg_tune), the strongest deviation first: from a character's own (100 %), the gearing
    always; base: the preset that "(geändert)" started from, then only what differs from it."""
    facts = [(chg_ratio(v, base[k]) if base else chg_ratio(v, 100) if k else CHG_FIRST, v) for k, v in enumerate(values)]
    return chg_list(CHG_TUNE, [[f if f[0] else None for f in facts]], ("", False), (), lambda p, v: chg_fact(texts, CHG_TUNE, p, v))


def changes_chars(texts, values, base=None):
    """The changed values of "Fahrer" (chg_chars) against those of `base` (None: the game's): who takes part, then per
    character "Hank: Größe 200 %, Tempo 150 %", the strongest first."""
    base = base or char_preset_values(CHARS_STD)
    on = lambda v: [c for c in range(CHARS) if v[ROW_CHAR_ON - ROW_CHAR_TEMPO + c]]
    alive, rows = on(values), [[None] * CHG_PROPS for _ in range(CHG_SUBJECTS)]
    for s in alive + [CHARS]:                           # (CHARS: "Dein Kart")
        if s < CHARS:
            t, b = values[s], base[s]
            if t != b:
                rows[s][0] = (max(101, 100 + abs((100 if t == OPP_STANDARD else t) - (100 if b == OPP_STANDARD else b))), t)
            if values[CHARS + s] != base[CHARS + s]:
                rows[s][1] = (CHG_SMART, values[CHARS + s])
        k = ROW_CHAR_SIZE - ROW_CHAR_TEMPO + s
        (size, strength), (size0, strength0) = char_size_split(values[k]), char_size_split(base[k])
        if size != size0:
            rows[s][2] = (chg_ratio(size, size0), size)
        if strength != strength0:
            rows[s][3] = (max(101, chg_ratio(strength or size, strength0 or size)), strength)
    chg_all(rows, alive, [range(CHARS)] * 4, lambda s, p: rows[s][p][1])
    names = [texts[TXT_CH_CHAR0 + c] for c in range(CHARS)] + [texts[TXT_CHG_DU], texts[TXT_CHG_ALL]]
    return chg_list(CHG_CHARS, rows, chg_only(texts, CHG_CHARS, alive, on(base), CHARS, names), names,
                    lambda p, v: chg_fact(texts, CHG_CHARS, p, v), alive)


def chg_item_ratio(cell, v, base):
    """chg_ratio of a cell of the items' grid; "Liegezeit" from or to "Nie" is CHG_NEVER (chg_item_ratio)."""
    return CHG_NEVER if cell[0] == ITEM_COL_LIFE and v != base and not v * base else chg_ratio(v, base)


def chg_variant(variants, item, v):
    """The strength of variant v that is furthest from the game's, or its number when that is further from 1: (score with its
    part of the shares, column, value), None when all are the game's or it never comes (chg_variant)."""
    chance = var_pct([c for c, _, _ in variants], v)
    facts = [(chg_ratio(var_num(variants[v][1]), 1), CHG_NUM, var_num(variants[v][1]))] + [
        (chg_item_ratio(ITEM_CELLS[k], s, item_cell_table(ITEM_CELLS[k])[3]), ITEM_CELLS[k][0], s) for k, s in zip(var_cells(item), variants[v][2])]
    best = max(facts, key=lambda f: f[0])                   # (the first one of the highest)
    return (max(1, chance * best[0] // 100), *best[1:]) if chance * best[0] else None


def changes_items(texts, values, block=bytes(VAR_BLOCK), base=None, base_block=bytes(VAR_BLOCK)):
    """The changed settings of the items (chg_items) against those of `base` (None: the game's): which items come, then per
    item its values, the strongest deviation first; of an item with variants of the player's own each variant with its
    part of the shares and the strength that is furthest from the game's ("70 % Größe 50 %")."""
    base = base or item_std_values()
    cell = lambda c, i: ITEM_CELLS.index((c, i))
    share, share0 = values[:ITEMS_N], base[:ITEMS_N]
    come = lambda s: [i for i in range(ITEMS_N) if s[i] or not any(s)]
    alive, rows = come(share), [[None] * CHG_PROPS for _ in range(CHG_SUBJECTS)]
    total = sum(share)
    if len(alive) > 1:
        if not total:
            if any(share0):
                rows[CHG_ALL][0] = (101, CHG_PLACE)
        elif any(share[i] != share0[i] for i in alive):
            if len({share[i] for i in alive}) == 1:
                rows[CHG_ALL][0] = (101, CHG_EQUAL)
            else:
                for i in alive:
                    score = chg_ratio(share[i], share0[i]) if any(share0) else chg_ratio(share[i] * len(alive), total)
                    rows[i][0] = (score, share_pct(share, i)) if score else None
    for i in alive:
        part = slice(VAR_ITEM * i, VAR_ITEM * (i + 1))
        cells = [cell(c, i) for c in ITEM_STR_COLS if i in ITEM_COL_ITEMS[c]]
        if 1 <= block[part][0] & VAR_COUNT_MASK <= VAR_MAX or base_block[part][0] or (block[part][3] != base_block[part][3] and values[cell(ITEM_COL_SPECIAL, i)]):
            if block[part] != base_block[part] or any(values[k] != base[k] for k in cells):
                variants = var_load(values, block, i)
                for v in range(len(variants)):
                    f = chg_variant(variants, i, v)
                    rows[i][CHG_VAR0 + v] = f and (f[0], CHG_VAR_VAL * i + v)
                if not any(rows[i][CHG_VAR0:]):
                    rows[i][CHG_VAR0] = (101, -1 - CHG_VAR_VAL * i - len(variants))
            continue
        num, num0 = (var_num(var_load(values, b, i)[0][1]) for b in (block, base_block))
        if num != num0:
            rows[i][CHG_NUM] = (chg_ratio(num, num0), num)
        k = cell(ITEM_COL_SPECIAL, i)
        if values[k] != base[k]:
            rows[i][ITEM_COL_SPECIAL] = (3 * abs(values[k] - base[k]), values[k])
        for k in cells:
            if values[k] != base[k]:
                rows[i][ITEM_CELLS[k][0]] = (chg_item_ratio(ITEM_CELLS[k], values[k], base[k]), values[k])

    def key(i, c):
        v = rows[i][c][1]
        if c in (ITEM_COL_SPECIAL, ITEM_COL_LIFE, CHG_NUM):
            return v
        pct = item_pct((c, i), v)
        return None if item_from_pct((c, i), pct) != v else ~pct if c == ITEM_COL_DUR else pct

    chg_all(rows, alive, [()] + list(ITEM_COL_ITEMS[1:]) + [range(ITEMS_N)], key)

    def fact(p, v):
        if p < CHG_VAR0:
            return chg_fact(texts, CHG_ITEMS, p, v)
        if v < 0:
            return texts[TXT_CHG_VARS] % ((-1 - v) % CHG_VAR_VAL)
        i, n = divmod(v, CHG_VAR_VAL)
        variants = var_load(values, block, i)
        _, col, value = chg_variant(variants, i, n)
        text = chg_fact(texts, CHG_ITEMS, col, value)
        pct = var_pct([c for c, _, _ in variants], n)
        return text if pct == 100 else texts[TXT_CHG_VARIANT] % (pct, text)

    names = [texts[TXT_ITEM_NAME0 + i] for i in range(ITEMS_N)] + [texts[TXT_CHG_ALL]]
    return chg_list(CHG_ITEMS, rows, chg_only(texts, CHG_ITEMS, alive, come(share0), ITEMS_N, names), names, fact, alive)


def tour_start(level, mask):
    """Where a save from before the walkthrough starts (tour_state): (step, done bits). level: the highest
    unlocked class, mask: a bit per class whose championship 1 was won. With the tuning class everything
    stays open."""
    if level >= 5:
        return TOUR_STEPS, TOUR_DONE_START
    return int(bool(mask & 0x1F)), 0


def tour_convert(step, pend):
    """A save with the first order of the steps (TOUR_MAGIC_OLD: 3 "Items", 4 "Pro Fahrer"; tour_init): (step,
    waiting pages). Step 3 becomes 4, where "Items" is now; the page of "Pro Fahrer", which opens with that,
    comes. The pages of the two steps that still wait change their numbers."""
    items, chars = pend >> TOUR_OLD_ITEMS & 1, pend >> TOUR_OLD_CHARS & 1
    pend &= ~(1 << TOUR_OLD_ITEMS | 1 << TOUR_OLD_CHARS)
    chars |= step == TOUR_OLD_ITEMS
    return step + (step == TOUR_OLD_ITEMS), pend | items << TOUR_ITEMS | chars << TOUR_CHARS


def tour_open(n, step, done, level, free=False, levels=(0,)):
    """Is step n of the walkthrough open (tour_open)? free: "Alles freigeschaltet" is on; levels: the levels that are open (0..47)."""
    if free:
        return True
    if n <= TOUR_STEPS:
        return step >= n
    if n == TOUR_TUNE:
        return level >= 5
    if n == TOUR_CH:
        return level >= TOUR_CH_LEVEL or bool(done >> n & 1)
    if n > TOUR_CH:
        return challenge_stage(levels, done) >= n - TOUR_CH
    return bool(done >> n & 1) or (n == TOUR_TUNE_MORE and bool(done >> TOUR_TUNE_ALL & 1))


def challenge_stage(levels, done=0, free=False):
    """How many of CH_STAGES are open (ch_stage): stage s with the first level of group s + 1 or of a later one, or with its bit or a later one's
    in TOUR_DONE. levels: the open ones (0..47)."""
    if free:
        return len(CH_STAGES)
    return max([0, *(k // 8 for k in levels if k % 8 == 0), *(s for s, n in enumerate(CH_STAGES, 1) if done >> n & 1)])


def challenge_two_levels(stage):
    """From how many levels, in the order of challenge_level_id, two players draw (tp_levels): the open groups and the next one, then all with the
    months."""
    return LV_ALL if stage >= len(CH_STAGES) else min(LV_LEVELS, 8 * (stage + 2))


def challenge_presets_out(stage):
    """The presets that two players cannot choose yet, a bit each, CH_LIM_MIX a Mix (preset_lim)."""
    return CH_LIM_FIRST if stage < 1 else CH_LIM_NAMED if stage < TOUR_CH_RANDOM - TOUR_CH else 0


def tour_convert2(step, done, pend):
    """A save with TOUR_MAGIC2 (before TOUR_VARS; tour_init): (done bits, waiting pages). One that has everything open
    gets the variants too, with their page."""
    if step >= TOUR_STEPS and done & TOUR_DONE_OLD == TOUR_DONE_OLD:
        return done | 1 << TOUR_VARS, pend | 1 << TOUR_VARS
    return done, pend


def tour_win_vars(step, done, peritem, preset):
    """The done bits after a championship won with "Pro Item" on (peritem) and the values of entry `preset` of its list
    (tour_win): with every step open own values, no built-in preset, open TOUR_VARS."""
    if step >= TOUR_STEPS and peritem and (preset == ITEMS_CHANGED or preset >= LIST_OWN0):
        return done | 1 << TOUR_VARS
    return done


def tour_win_tune(done, builtin):
    """The done bits after a championship won in the tuning class (tour_win). builtin: its values equal a
    built-in preset. One opens TOUR_TUNE_MORE, then values that equal none open TOUR_TUNE_ALL."""
    if done >> TOUR_TUNE_ALL & 1:
        return done
    if not done >> TOUR_TUNE_MORE & 1:
        return done | builtin << TOUR_TUNE_MORE
    return done | (not builtin) << TOUR_TUNE_ALL


def tour_keeps_values(values):
    """The second step of the tuning class: may these values stay on the page with two rows
    (tour_tune_two)? Only when the other six are those of a built-in preset; else the whole page opens."""
    return any(tuple(values[TOUR_EDIT_ROWS:]) == tuple(p[TOUR_EDIT_ROWS:]) for _, p in TUNE_PRESETS)


def tour_win(step, changed):
    """The step after a championship won by player 1 (tour_win); changed: the settings step `step` opened
    were not all at their default (a preset other than "Standard" for "Pro Fahrer", "Pro Item"; "Tempo"
    counts only above the class's own, tour_faster; a row hidden by "Pro Fahrer" or "Pro Item" does not count)."""
    return step + 1 if step == 0 or (step < TOUR_STEPS and changed) else step


def tour_faster(tempo, cls):
    """Is "Tempo" faster than "Standard" in this class (tour_win in step 1; user, 2026-12-20)?"""
    return tempo != OPP_STANDARD and tempo > OPP_CLASS_TEMPO[cls]


def tour_goal(step, done, level, cls, free=False):
    """The text id of the line with the next goal on the championship page (tour_goal)."""
    if cls == 5 and not tour_open(TOUR_TUNE_ALL, step, done, level, free):
        return TXT_TOUR_GOAL_TUNE + tour_open(TOUR_TUNE_MORE, step, done, level, free)
    if tour_open(TOUR_VARS, step, done, level, free):
        return TXT_TUNING_HIDDEN
    if tour_open(TOUR_STEPS, step, done, level, free):
        return TXT_TOUR_GOAL_VARS
    return TXT_TOUR_GOAL0 + step


def list_base(last, std, presets, slots):
    """The entry the values came from (figl_base, itml_base): the base of "(geändert)", "Speichern" and
    "Zurücksetzen". Gone (a deleted slot): "Standard"."""
    return std if list_entry(last, presets, slots) is None else last


def list_migrate(preset, values, kept, std, std_values):
    """A save from before the own slots (lists_defaults): `preset` the chosen entry (0 the old "Eigene"),
    `values` the rows, `kept` the own values that waited while a preset was chosen. Returns (chosen
    entry, the one copied last, the values of slot 1 or None)."""
    own = list(values if preset == 0 else kept)
    slot = None if own == list(std_values) else own
    chosen = preset or (std if slot is None else LIST_OWN0)
    return chosen, chosen, slot


def list_again(chosen, values, presets):
    """The values of "Fahrer" when a save is read (lists_defaults_check): "Riesen" and "Zwerge" chosen by a build with other
    sizes get those of now; every other entry keeps what the save holds."""
    return list(presets[chosen - 1]) if chosen in (CHARS_GIANTS, CHARS_DWARFS) else list(values)


def random_preset(n, chosen, rand_mod):
    """The draw of "Zufall" (random_preset, #43 point 5): one of n built-in presets (0..n-1), never
    `chosen` when it is one of them and n >= 2. rand_mod(m) is the game's rand() % m. The lists of
    "Fahrer" and "Items" number their presets from 1 (chosen = entry - 1; "Geändert" and an own slot: none); the
    tuning page passes the preset the values equal (tune_match; an own slot or -1: none)."""
    if 0 <= chosen < n and n >= 2:
        r = rand_mod(n - 1)
        return r + 1 if r >= chosen else r
    return rand_mod(n)


def share_pct(shares, item):
    """The part of item `item` in the sum of the shares in %, rounded, as the grid shows it beside the
    share ("10  (9 %)"; tune_text_item_share); None while every share is 0 ("Platz")."""
    total = sum(shares)
    return None if total == 0 else (shares[item] * 100 + total // 2) // total


def items_all_value(values, col):
    """What a row of "Alle Items" shows (the grid's follow-up): the value of column `col` in % of each
    item's own ("Liegezeit": in s) if it is the same for every item that has it, else None
    ("verschieden"). `values` = the cells."""
    cells = [(cell, v) for cell, v in zip(ITEM_CELLS, values) if cell[0] == col]
    pct = item_pct(*cells[0])
    return pct if all(v == item_from_pct(cell, pct) for cell, v in cells) else None


def item_step(row, values, way, locked=False):
    """The new value of row `row` (a cell, or a row of "Alle Items") after right (way 1) or left (-1)
    (tempo_add_item, the limits in tune_step): the next multiple of the row's step, within minimum
    and maximum. A row of "Alle Items" steps from the % of its first item. `values` = the cells.
    Above ITEM_LOCKED times the game's value the steps are larger; `locked` (the variants are not open): it ends there."""
    cell = ITEM_CELLS[(item_all_first(row) if row >= ROW_ITEM_ALL0 else row) - ROW_ITEM_CELL0]
    lo, hi, step, _ = item_cell_table(cell)
    v = values[ITEM_CELLS.index(cell)]
    if row >= ROW_ITEM_ALL0:
        v = item_pct(cell, v)
        lo, hi, step, _ = LIFE_ROW if cell[0] == ITEM_COL_LIFE else FACTOR_ROW
    border, step2 = item_steps(row)
    if border and (v >= border if way > 0 else v > border):
        if locked:
            return border
        lo, step = border, step2
    new = (v // step + 1) * step if way > 0 else ((v + step - 1) // step - 1) * step
    return max(lo, min(hi, new))


def item_secs(value):
    """A cell in hundredths of a second as the page shows it: (seconds, tenths), rounded."""
    return divmod((value + 5) // 10, 10)


def items_convert(cells, mark=ITEMS4_OLD):
    """The cells of a save with an old marker as they are now (tune_defaults): ITEMS4_OLD had "Dauer" in
    %, ITEMS5_OLD "Treffer" in hundredths of a second (to the nearest step of 25 %); ITEMS6_OLD and ITEMS7_OLD had no
    "Tempo" (the last cell): the game's. ITEMS8_OLD had the cells of now. (A chosen built-in preset is chosen again after it.)"""
    if mark == ITEMS8_OLD:
        return list(cells)
    if mark in (ITEMS6_OLD, ITEMS7_OLD):
        return list(cells[:ITEM_CELLS_36]) + [100]
    if mark == ITEMS5_OLD:
        return [25 * ((8 * v + ITEM5_HIT_STD[item]) // (2 * ITEM5_HIT_STD[item])) if col == ITEM_COL_HIT else v
                for (col, item), v in zip(ITEM_CELLS, cells)]
    return [item_from_pct(cell, v) for cell, v in zip(ITEM_CELLS, cells)]


def items_set_all(values, col, value):
    """A step on a row of "Alle Items" (items_edit): every cell of column `col` gets `value`, in % of
    the item's own one (item_from_pct). Returns the cells."""
    return [item_from_pct(cell, value) if cell[0] == col else v for cell, v in zip(ITEM_CELLS, values)]


def item_changed(values, item):
    """Has item `item` (0..7, or ITEMX_ALL) a strength other than the game's (the grid's button
    "Stärken": "geändert", else "wie im Spiel")? `values` = the cells."""
    return any(v != item_cell_table(cell)[3] for cell, v in zip(ITEM_CELLS, values)
               if cell[0] in ITEM_STR_COLS and item in (cell[1], ITEMX_ALL))


def item_draw(shares, r):
    """The item a kart draws with own shares (item_got, #43 point 3): `shares` per item 0..7 (weights),
    `r` = rand(sum of the shares). The first item whose running sum passes r."""
    for item, share in enumerate(shares):
        if r < share:
            return item
        r -= share
    raise ValueError("r beyond the sum of the shares")


def var_default(cells, item, special=None, nums=(1, 1)):
    """The two variants an item has while the player has not changed them (var_load): "Normal" with the values of the
    cells and "Spezial". A variant: (share, look with its number (look_num), strengths). special: its share (None: the cell
    "Spezial"); nums: how many times each can be used."""
    if special is None:
        special = cells[ITEM_CELLS.index((ITEM_COL_SPECIAL, item))]
    normal = tuple(cells[k] for k in var_cells(item))
    strong = tuple(min(cells[k] * var_mult(ITEM_CELLS[k]), item_cell_table(ITEM_CELLS[k])[1]) for k in var_cells(item))
    return [(100 - special, look_num(VAR_LOOK_STD, nums[0]), normal), (special, look_num(VAR_LOOK_SPECIAL, nums[1]), strong)]


def items_all(values, peritem=0, opened=True, marked=True):
    """The strengths in % that "Größe", "Treffer" and "Dauer" of "Items" give (items_all in payload/items.py): `values` as stored;
    100 while "Pro Item" is on, the walkthrough has the rows closed (`opened`), without the marker (`marked`) and for a value
    outside ITEMS_ALL_ROW."""
    lo, hi, _, std = ITEMS_ALL_ROW
    return tuple(v if not peritem and opened and marked and lo <= v <= hi else std for v in values)


def items_all_cells(values):
    """The cells of a championship race without "Pro Item" (var_load with km_varstd 2): the game's strengths times items_all."""
    pct = dict(zip(ITEMS_ALL_COLS, values))
    return [std * pct.get(col, 100) // 100 for (col, _), std in zip(ITEM_CELLS, item_std_values())]


def var_words(item, strengths):
    """A variant's strengths as they are in a save, or back (VAR_XOR)."""
    return tuple(v ^ VAR_XOR.get((item, s), 0) for s, v in enumerate(strengths))


def var_load(cells, block, item, locked=False):
    """The variants of an item (var_load): from the cells and a block of VAR_BLOCK bytes. locked (TOUR_VARS): the two
    of var_default (with the numbers of a preset), no strength above ITEM_LOCKED times the game's."""
    if locked:
        cells = [min(v, item_steps(ROW_ITEM_CELL0 + k)[0] or v) for k, v in enumerate(cells)]
    data = block[VAR_ITEM * item:VAR_ITEM * (item + 1)]
    n, share = data[0] & VAR_COUNT_MASK, data[0] >> VAR_SHARE_SHIFT
    if locked or not 1 <= n <= VAR_MAX:
        return var_default(cells, item, nums=(1, 1) if n else tuple(var_num(look_unpack(data[k] & NUM_BITS)) for k in (1, 3)))
    out = []
    for v in range(1, n):
        rec = data[2 + VAR_REC * (v - 1):2 + VAR_REC * v]
        out.append((rec[0], look_unpack(rec[1]), var_words(item, struct.unpack_from("<%dH" % len(var_cells(item)), rec, 2))))
    share = (share - 1) * SHARE_ROW[2] if share else 100 - sum(c for c, _, _ in out)
    return [(share, look_unpack(data[1]), tuple(cells[k] for k in var_cells(item)))] + out


def var_save(cells, block, item, variants):
    """Write an item's variants back (var_save): (cells, block). The two of var_default are stored as they always
    were: zeros in the block (but for their numbers) and the share in the cell "Spezial" (else 0 there); so is the share of "Normal" while it is
    what the others leave of 100."""
    cells = list(cells)
    for k, s in zip(var_cells(item), variants[0][2]):
        cells[k] = s
    special = ITEM_CELLS.index((ITEM_COL_SPECIAL, item))
    if len(variants) == 2 and list(variants) == var_default(cells, item, variants[1][0], [var_num(look) for _, look, _ in variants]):
        data, cells[special] = bytes((0, look_pack(variants[0][1]) & NUM_BITS, 0, look_pack(variants[1][1]) & NUM_BITS)), variants[1][0]
    else:
        share = variants[0][0]
        code = 0 if sum(c for c, _, _ in variants) == 100 else share // SHARE_ROW[2] + 1
        data, cells[special] = bytes([len(variants) | code << VAR_SHARE_SHIFT, look_pack(variants[0][1])]), 0
        for share, look, strengths in variants[1:]:
            strengths = var_words(item, strengths)
            data += struct.pack("<BB%dH" % VAR_STRENGTHS, share, look_pack(look), *(tuple(strengths) + (0,) * VAR_STRENGTHS)[:VAR_STRENGTHS])
    return cells, block[:VAR_ITEM * item] + data.ljust(VAR_ITEM, b"\0") + block[VAR_ITEM * (item + 1):]


def var_share_step(share, way):
    """The share of a variant after a step on its page: as a share of the grid (str_step)."""
    lo, hi, step, _ = SHARE_ROW
    return max(lo, min(hi, (share // step + 1 if way > 0 else -(-share // step) - 1) * step))


def var_pct(shares, v):
    """The part of variant v in the sum of the shares in %, rounded (var_pct): how often it comes. While every share is 0,
    "Normal" always does."""
    return share_pct(shares, v) if any(shares) else 0 if v else 100


def var_add(variants):
    """A further variant behind the last (var_add): a copy of it, its number too, with a mark that none has yet and the share VAR_SHARE_NEW."""
    looks = {look & 0xFF for _, look, _ in variants}
    look = look_num(next(k for k in VAR_NEW_LOOKS if k not in looks), var_num(variants[-1][1]))
    return list(variants) + [(VAR_SHARE_NEW, look, variants[-1][2])]


def var_delete(variants, v):
    """Variant v (1..) goes (var_delete)."""
    return [x for k, x in enumerate(variants) if k != v]


def var_draw(shares, rand_mod):
    """Which variant a kart gets (item_got): 0 without a draw when no other has a share, one that has the whole sum without
    a draw, else rand(sum) against the shares of variants 1.. in turn. rand_mod(m) is the game's rand() % m."""
    total = sum(shares)
    if not sum(shares[1:]):
        return 0
    if total in shares[1:]:
        return shares.index(total, 1)
    r = rand_mod(total)
    for v, c in enumerate(shares[1:], 1):
        if r < c:
            return v
        r -= c
    return 0


def vars_custom(block):
    """Do the variants make a race one of own settings (items_custom)? An item with changed variants of which one other
    than "Normal" has a share, or whose "Normal" can be used more than once. (The two of var_default count by the cell "Spezial".)"""
    items = [block[VAR_ITEM * i:VAR_ITEM * (i + 1)] for i in range(ITEMS_N)]
    return any(d[1] & NUM_BITS or any(d[2 + VAR_REC * (v - 1)] for v in range(1, d[0] & VAR_COUNT_MASK)) for d in items)


def item_fx(mode, f, game=0.0, a=0.0, b=0.0):
    """The value items_on writes for an entry of ITEM_FX at factor f (a cell / the game's value of
    item_cell_table, or 1.0): `game` the game's value in GameSettings, a and b the entry's constants."""
    if mode == FX_GS_MUL:
        return game * f
    if mode == FX_GS_PUSH:
        return 1 + (game - 1) * f
    if mode == FX_KM_MIN:
        f = min(f, 1.0)
    if mode == FX_KM_LEN and not f:
        return ITEM_NEVER
    return a * f + b


def cube_gap(d, h, size=SIZE_STD):
    """cube_len: d = the place of a kart of `size` percent seen from the item, in the item's own axes; how far
    the kart is from touching the cube of half side h (< 0: it touches it)."""
    y = d[1] - KITEM_CENTRE_H * (size / SIZE_STD - 1)
    return math.hypot(*(max(abs(v) - h, 0.0) for v in (d[0], y, d[2]))) - CUBE_KART * size / SIZE_STD


def item_reach(kind, f, special=False, size=SIZE_STD, corner=False):
    """How near a Glibberkugel, Fakebox or X-Feld of "Groesse" f must come to a kart of `size` percent to hit it
    (spec_len): the game's reach for an item and a kart of 100 %. Else the drawn half of the item, x f (x SPECIAL_K
    for a special one), and the kart's part: for the Fakebox and the X-Feld CUBE_KART x its size, towards a side of the
    square or (corner) towards its corner, for the Glibberkugel what the game's reach has, KITEM_KART of it x the size.
    (Its owner: none from a special one and at most the game's reach from a normal one for OWNER_GRACE s.)"""
    reach = SPEC_LEN[kind][2]
    k = f * (SPECIAL_K if special else 1)
    if not f:
        return 0.0
    if kind in ITEM_CUBE and (k != 1 or size != SIZE_STD):
        return ITEM_HALF[kind] * k * (math.sqrt(2) if corner else 1) + CUBE_KART * size / SIZE_STD
    return reach + ITEM_HALF[kind] * (k - 1) + KITEM_KART * (size / SIZE_STD - 1)


def rocket_reach(f, size=SIZE_STD):
    """How near the Lenkrakete of "Reichweite" f must come to its target, a kart of `size` percent (rocket_hit): the game's 2.0
    and what its nose is longer, for a smaller one down to the kart's own half."""
    grow = ITEM_HALF[PU_MISSILE] * (f - 1)
    return ROCKET_REACH + grow * (ROCKET_SMALL if grow < 0 else 1) + KITEM_KART * (size / SIZE_STD - 1)


def rocket_speed(values, cls, tempo, karts=((0, 100),), thrower=0.0, locked=False):
    """The speed of a Lenkrakete of "Tempo" `tempo` (1.0: the game's) in units/s (rocket_floor, rocket_lock). `values`: the
    class's (class_values), `karts`: (character, "Tempo" in %) of every kart (a player's is 100), `thrower`: its speed at the
    throw. Never slower than the fastest of the karts and the thrower; up to 150 cc one of the game's speed or more is the game's."""
    k = 1.0
    if cls > 2:
        k = min(max(top_kmh(values, karts[0][0]) / top_kmh(TUNE_PRESETS[2][1], karts[0][0]), 1.0), ITEM_K_MAX)
    free = ROCKET_SPEED * tempo * k
    if cls > 2 or tempo < 1:
        free = max(free, thrower, *(top_speed(equal_values(values, max(100, t)), c) for c, t in karts))
    return max(free, ROCKET_SPEED_LOCKED * tempo * k) if locked else free


def rocket_steps(speed, dt, tempo, f):
    """In how many steps the update of a Lenkrakete flies `speed` units/s for dt s (rocket_step); tempo: its speed / the
    game's (above 100 % "Tempo", or lifted by rocket_floor)."""
    if tempo <= 1 and f >= 1:
        return 1
    n = round(speed * dt / (ROCKET_STEP_SMALL if f < 1 else ROCKET_STEP)) + 1
    return min(n, ROCKET_STEPS_MAX)


def ball_ahead(size):
    """How far before its kart of `size` percent a Glibberkugel thrown forward starts (ball_ahead)."""
    return BALL_AHEAD + CUBE_KART * max(0, size - SIZE_FINE) / SIZE_STD


def drop_distance(kind, f, special=False, size=SIZE_STD):
    """How far behind its kart of `size` percent an item of "Groesse" f is dropped (emit_drop)."""
    _, _, stock, spec = next(d for d in SPEC_DROP if d[1] == kind)
    k = SPECIAL_K if special else 1
    if kind == PU_HOLE:
        need = HOLE_RADIUS * 2.5 * f * k + HOLE_DROP_GAP
    elif kind in ITEM_CUBE:
        need = ITEM_HALF[kind] * f * k * ITEM_CORNER[kind] + CUBE_KART + HOLE_DROP_GAP
    else:
        need = item_reach(kind, f, True) + HOLE_DROP_GAP if special else 0.0
    return max(-spec if special else -stock, need) + CUBE_KART * max(0, size / SIZE_STD - 1)


def hit_seconds(kind, f, char=0):
    """How long a hit by item kind lasts at "Treffer" f (1.0: the game's time), in s from the hit until the
    game sets the kart back on the track (it then drops 0.4 s to the road and drives on): the length
    of the hit's animation of the kart's character, for the X-Feld the time of its brake."""
    return hit_time(kind, char) * f


def hole_sound_start(f):
    """When the Wurfloch's hit sound is heard at "Treffer" f, in s after the hit: the sample's silence of
    HOLE_SND_SILENT, of which hole_snd / snd_skip skip the part (1 - f) below 100 %."""
    return HOLE_SND_SILENT * min(f, 1.0)


def hit_step(kind, length, t, left, dt):
    """One frame of a hit's animation (spin_step, hole_step): length its length, t its time, left =
    km_hitleft of the kart, dt the frame's time (x HOLE_ANIM_RATE for the Wurfloch, as the game passes
    it). Returns (t, left, done)."""
    def game(t, dt):                                # ANIM_STEP
        t += dt
        return (length - 1e-5, True) if t >= length else (t, False)
    if kind == PU_HOLE:
        if left < 0:
            if 1 + left <= 0.01:
                return t, left, True
            dt /= 1 + left
        t, done = game(t, dt)
        if done and left > 0:
            left -= dt / length
            done = left <= 0
        return t, left, done
    if left > 0 and t >= SPIN_BURNED:
        rest = length - t
        part = dt * rest / (rest + left * length)
        left, dt = left - (dt - part) / length, part
    t, done = game(t, dt)
    return t, left, done or (left < 0 and t >= length * (1 + left))


def fall_hit(kind, f, char, length, t, left):
    """An item that hits a kart during its fall off the track (hit_fall): length and t of the running drop, left = its
    km_hitleft; f = "Treffer" of the item (1.0: the game's time). Returns the new km_hitleft: the drop then ends at the
    later one of its own end and the hit's."""
    hit = hit_time(kind, char) * f * HOLE_ANIM_RATE
    rest = length - t
    end = max(hit, rest + left * length if left >= 0 else rest * (1 + left))
    return (end - rest) / length if end >= rest else end / rest - 1


def hit_rest(char, t, left, brake=None):
    """What is left of a hit that holds a kart, in s (hit_rest): of the animation 24 at time t with km_hitleft left, or of an
    X-Feld's brake (car+268h) while one runs."""
    return brake if brake is not None else HIT_ANIM_LEN[24][char] * (1 + left) - t


def fall_left(wait, char):
    """km_hitleft of a drop that sets the kart back after wait seconds (fall_own); None: the game's time."""
    return 0.0 if wait is None else wait / hit_time(PU_HOLE, char) - 1


def fall_convert(percent):
    """The time after a fall (tenths of a second) from "Runterfall-Zeit" of 1.14-pre134 to pre163, in % of the game's time
    (about 1.25 s), to the nearest half second (tune_defaults)."""
    return RESET_STD if percent == FALL_OLD_STD or percent > 4 * FALL_OLD_STD else 5 * ((percent + 20) // 40)


def reset_text(texts, tenths):
    """A reset's time as the menu shows it (reset_text)."""
    if tenths <= 0:
        return texts[TXT_RESET_STD if tenths < 0 else TXT_RESET_NOW]
    whole, rest = divmod(tenths, 10)
    return texts[TXT_ITEMS_SECS + 1] % (whole, rest) if rest else texts[TXT_ITEMS_SECS] % whole


def hit_then_fall(wait, rest, char):
    """A kart falls off the track while a hit holds it for rest more s (fall_t): wait as in fall_left (at the border of the
    track 0 s, "sofort"). Returns km_hitleft of the drop: it ends at the later one of the two ends."""
    left = fall_left(wait, char)
    return max(left, rest / hit_time(PU_HOLE, char) - 1) if rest > 0 else left


def chars_convert(perchar, preset):
    """A save's "Pro Fahrer" and chosen entry of "Fahrer" after tune_defaults (2026-12-13): up to
    1.14-pre40 the row "Pro Fahrer" held the preset (CHARS_OLD_PRESET0.., the first four of
    CHAR_PRESETS) and nothing was chosen here; that becomes "An" with the preset chosen (tune_defaults
    then keeps "An" and "Größe" of the rows as the own ones and loads the preset's values). A row value
    beyond those presets becomes "Aus". Returns (perchar, preset)."""
    if CHARS_OLD_PRESET0 <= perchar < CHARS_OLD_PRESET0 + 4:
        perchar, preset = PERCHAR_ON, perchar - CHARS_OLD_PRESET0 + 1
    elif not 0 <= perchar < CHARS_OLD_PRESET0:
        perchar = PERCHAR_OFF
    return perchar, preset


def opp_custom(karts=KARTS_STOCK, tempo=OPP_STANDARD, perchar=PERCHAR_OFF, char_tempo=None, char_on=None,
               sizes=None, respawn=RESPAWN_STD, special=0, peritem=0, cells=None, resets=RESET_DEFAULTS,
               block=None, laps=LAPS_STD, size=SIZE_STD, items=(100,) * len(ITEMS_ALL_ROWS), gravity=TRACK_GRAV_STD):
    """Do the "Gegner" settings of a championship differ from the stock race (ch_custom, issue #41
    point 3)? Then its result goes into the class's list of own settings (champ_index, custom).
    `karts` the row "Karts" (KARTS_RANDOM: "Zufall"), `tempo` the row "Tempo", `perchar` the row
    "Pro Fahrer", `char_tempo` / `char_on` the columns "Tempo" and "An" of "Fahrer" (None: all
    "Standard" / all on), `sizes` the column "Größe" and the row "Du" (#41 point 4; None: all
    100 %), as stored: with "Stärke" (char_size_pack), so a set "Stärke" makes it custom too. "Startplatz" and "Verbessert" (the row and the column) count as stock. With "Pro Fahrer"
    on, the row "Tempo" is hidden and does not count, only a character's "Tempo" other than "Standard", a character switched off or a size other
    than 100 % makes it custom: any choice of "Fahrer" with every "Tempo" on "Standard", every
    character on and every size 100 % races as the stock game. Since #43 the page "Items" counts
    too: `respawn` (tenths of a second) other than RESPAWN_STD or `special` (%) other than 0; with
    "Pro Item" on (`peritem`, #43 point 3) not "Spezial-Items" but the grid's cells (`cells`, in the
    order of ITEM_CELLS; None: the game's): any cell other than the game's value, and the variants (`block`,
    vars_custom), which stand in for their item's cell "Spezial". A row that the page hides counts for nothing. `resets`: the three
    resets, `laps` the number of laps, `gravity` "Schwerkraft" of "Strecke" (reset_custom). `size`: the row "Größe", which "Pro Fahrer" hides, in percent.
    `items`: "Größe", "Treffer" and "Dauer" of "Items", which "Pro Item" hides."""
    if tuple(resets) != RESET_DEFAULTS or laps != LAPS_STD or gravity != TRACK_GRAV_STD:
        return True
    if karts != KARTS_STOCK or respawn != RESPAWN_STD or (perchar == PERCHAR_OFF and (tempo != OPP_STANDARD or size != SIZE_STD)):
        return True
    if peritem:
        own = [i for i in range(ITEMS_N) if block is not None and block[VAR_ITEM * i] & VAR_COUNT_MASK]
        if cells is not None and any(v != std and cell not in [(ITEM_COL_SPECIAL, i) for i in own]
                                     for cell, v, std in zip(ITEM_CELLS, cells, item_std_values())):
            return True
        if block is not None and vars_custom(block):
            return True
    elif special or any(x != ITEMS_ALL_ROW[3] for x in items):
        return True
    if perchar == PERCHAR_OFF:
        return False
    return (any(t != OPP_STANDARD for t in (char_tempo or ()))
            or any(not on for on in (char_on if char_on is not None else ()))
            or any(size != SIZE_STD for size in (sizes or ())))


def world_gravity(mode, cls, track=TRACK_GRAV_STD, tune=100, opened=True, marked=True):
    """The gravity of a race in % of the game's (world_gravity): "Schwerkraft" of "Strecke" (`track`) in a championship (modes 1 and 3) of any
    class, once the walkthrough has opened the tab; else, and with "Standard", the value of the tuning class (`tune`), 100 in the others."""
    lo, hi = TRACK_GRAV_ROW[:2]
    if mode in (1, 3) and opened and marked and lo < track <= hi:
        return track
    return tune if cls == 5 else 100


def ach_hundred(cls, humans, karts, points, tempo=OPP_STANDARD, perchar=PERCHAR_OFF, char_tempo=None,
                char_on=None, sizes=None, respawn=RESPAWN_STD, special=0, peritem=0, cells=None,
                resets=RESET_DEFAULTS, laps=LAPS_STD, items=(100,) * len(ITEMS_ALL_ROWS)):
    """Hundert gegen 49 (1.14, #41 point 6; ach_hundred at the trophy page): a championship of
    250 cc (`cls`) with one player (`humans`) and 49 computer karts (`karts` of the race, km_n)
    that ends with HUNDRED_POINTS for player 1 (`points`, km_pts of kart 0). The other settings
    of "Gegner" must be stock as for the highscores (opp_custom without the karts): "Startplatz"
    and "Verbessert" may be anything."""
    return (cls == ACH_CLASS and humans == 1 and karts == ACH_OPP + 1 and points >= HUNDRED_POINTS
            and not opp_custom(KARTS_STOCK, tempo, perchar, char_tempo, char_on, sizes, respawn, special, peritem, cells, resets, laps=laps, items=items))


def ach_rival(place, humans, karts, tempo=OPP_STANDARD, new_value=0, perchar=PERCHAR_OFF, char=0,
              char_tempo=None, char_smart=None):
    """Kopf an Kopf (1.14, #41 point 6; ach_rival at the finish): player 1 won (`place` 0) a race of
    `karts` karts with exactly one computer kart (kart number `humans`) at "Tempo" TEMPO_MAX that
    drives improved. With "Pro Fahrer" on (`perchar`) the values of its character `char` count
    (`char_tempo`, `char_smart`: the columns of "Fahrer"), else the rows "Tempo" (`tempo`) and
    "Verbesserte Fahrer" (`new_value`; the one computer kart is the first, so 1 is enough)."""
    if place != 0 or karts - humans != 1:
        return False
    if perchar != PERCHAR_OFF:
        return char_tempo[char] == TEMPO_MAX and bool(char_smart[char])
    return tempo == TEMPO_MAX and opp_smart(humans, humans, new_value)


def ach_pros(place, cls, humans, karts, perchar, preset):
    """Profis (1.14, #41 point 6; ach_pros at the finish): player 1 won a race of 250 cc against 49
    computer karts with "Pro Fahrer" on (`perchar`) and the preset "Profis" of "Fahrer" chosen
    (`preset` = CHARS_PROS)."""
    return (place == 0 and cls == ACH_CLASS and karts - humans == ACH_OPP and perchar != PERCHAR_OFF
            and preset == CHARS_PROS)


def ach_david(place, humans, sizes):
    """David gegen Goliath (1.14, #41 point 6; ach_david at the finish): player 1 won with its kart at
    DAVID_DU while each of at least DAVID_MIN computer karts was at DAVID_OPP. `sizes`: the size of
    every kart of the race by kart number (km_size; all SIZE_STD when the sizes do not count, see
    kart_size), the human players first."""
    opp = sizes[humans:]
    return place == 0 and sizes[0] == DAVID_DU and len(opp) >= DAVID_MIN and all(s == DAVID_OPP for s in opp)


def size_all(value, perchar=PERCHAR_OFF, opened=True, marked=True):
    """The size in percent that the row "Größe" of "Gegner" gives every kart (size_all in payload/kart_size.py): `value` as
    stored; SIZE_STD while "Pro Fahrer" is on, the walkthrough has the row closed (`opened`), without its marker
    (`marked`) and for a value outside SIZE_ROW. The strength follows it."""
    counts = perchar == PERCHAR_OFF and opened and marked and SIZE_ROW[0] <= value <= SIZE_ROW[1]
    return size_pct(value) if counts else SIZE_STD


def kart_size(kart, humans, chars, sizes, du, counts=True):
    """The size of kart number `kart` in percent (kart_size_pick at the race start, #41 point 4):
    SIZE_STD unless the sizes count (`counts`: "Pro Fahrer" on and a race with computer karts,
    kart_size_on); then a human player's kart (kart < humans, both in a split screen) has `du`
    (the row "Du"), a computer kart the "Größe" of its character (`chars`: the character per kart,
    as km_char; `sizes`: the column of the seven characters), both as stored (char_size_pack). A
    value outside SIZE_ROW (a broken save) counts as SIZE_STD."""
    if not counts:
        return SIZE_STD
    humans = humans if humans in (1, 2) else 1
    size, _ = char_size_split(du if kart < humans else sizes[chars[kart]])
    return size if SIZE_STEPS[0] <= size <= SIZE_STEPS[-1] else SIZE_STD


def kart_strength(kart, humans, chars, sizes, du, counts=True):
    """The mass of kart number `kart` in percent of its character's (km_str, kart_size_pick): "Stärke", or the
    kart's size while that says "wie Größe" (STR_FOLLOW). The arguments as in kart_size."""
    size = kart_size(kart, humans, chars, sizes, du, counts)
    if not counts:
        return size
    humans = humans if humans in (1, 2) else 1
    _, strength = char_size_split(du if kart < humans else sizes[chars[kart]])
    return strength or size


def finish_times(karts, race_laps=LAPS_STD):
    """The lap times at the race end (payload/finish_times.py). `karts` in race order: (laps,
    progress, times of its finished laps). The one through with the longest time T has just come in;
    a kart on the road drives on at T / (laps driven), at most T per lap, and stays behind the kart
    in front, by FINISH_GAP where the estimate would not. In a race of `race_laps` laps the counter `laps` starts at
    3 - race_laps, and the first of the three slots has the sum of the laps up to its own (lap_store)."""
    T, line = max((sum(t), p) for laps, p, t in karts if laps >= 3)
    out, front = [], 0.0
    for laps, p, done in karts:
        t = list(done[:3])
        if laps < 3:
            r = min(max(line - p - (2 - laps), 0.0), 1.0)
            pace = T / max(laps + 1 - (LAPS_STD - race_laps) - r, 1.0)
            slot = max(laps, 0)
            t = t[:slot] + [T - sum(t[:slot]) + (r + slot - laps) * pace] + [pace] * (2 - slot)
            if sum(t) <= front:
                t[2] += front - sum(t) + FINISH_GAP
        front = sum(t)
        out.append(t)
    return out


def counted_speed(samples):
    """(step in seconds, speed over the ground) per frame -> the speed that the top speeds take in each frame (RT_VTOP, st_frame):
    the speed itself, but it rises only by TOP_RISE per second or to the held speed, the lowest one of
    this window of TOP_HOLD seconds and the one before."""
    top = low0 = low1 = run = 0.0
    out = []
    for step, v in samples:
        run += step
        if run >= TOP_HOLD:
            low0, low1, run = low1, v, 0.0
        low1 = min(low1, v)
        top = min(v, max(top + TOP_RISE * step, min(low0, low1)))
        out.append(top)
    return out


def finish_order(karts):
    """The karts that are through, at the race end (payload/finish_times.py, before the estimate).
    `karts` in race order: (human, times of its three laps). The game cuts each lap to hundredths,
    so two karts over the line in the same frame (or the next) can have totals 0.01..0.03 s the
    wrong way round. A computer kart that is FINISH_SLACK or more below the kart in front gets the
    difference and FINISH_LIFT on its last lap; a human kart keeps its time and moves up past every
    kart with a longer one. Returns the new order (indices into `karts`) and the lap times."""
    order, t = list(range(len(karts))), [list(x[1]) for x in karts]
    i = 1
    while i < len(order):
        front, back = order[i - 1], order[i]
        diff = sum(t[front]) - sum(t[back])
        if diff <= FINISH_SLACK:
            i += 1
        elif not karts[back][0]:
            t[back][2] += diff + FINISH_LIFT
            i += 1
        else:
            order[i - 1], order[i] = back, front
            i = max(i - 1, 1)
    return order, t


def water_low(level):
    """How far the invisible water of this level lies lower, in every mode and class (water_on at the
    track's load, payload/water.py): WATER_LOW on Sumpf, with the catch plane under the low bridge,
    and on Ägypten, Bergwerk and Winter (only the water)."""
    return WATER_LOW if level in WATER_LEVELS else 0.0


def kart_scaled(size, car, strength=None):
    """The Car values of a kart of `size` percent (kart_scale, before the Car load builds its physics
    objects): `car` maps an offset in the Car object to its float, as karts.txt and the class gave
    it; every float of KSIZE_SCALED times its factors: s = size / 100 for the geometry and the diff ratio,
    m = strength / 100 (None: "wie Größe", the size) for the mass and the downforce, both for the torques on
    the body (as the inertia); the springs and dampers (per mass) divided by s, in float32 as the
    game does; the box's half height corrected by KSIZE_MARGIN. At 100 % nothing changes."""
    strength = size if strength is None else strength
    if size == strength == SIZE_STD:
        return dict(car)
    f32 = lambda x: struct.unpack("<f", struct.pack("<f", x))[0]
    s, m = f32(size / SIZE_STD), f32(strength / SIZE_STD)
    out = dict(car)
    for off, n, factors in KSIZE_SCALED:
        for k in range(n):
            at = off + 4 * k
            if at in out:
                for f in factors:                           # one pass per factor, as kart_scale
                    out[at] = f32(out[at] / s if f == KSIZE_DIV_S else out[at] * (m if f == KSIZE_M else s))
    if KSIZE_HALF_Y in out:                                 # the solver's contact margin stays the same
        out[KSIZE_HALF_Y] = f32(out[KSIZE_HALF_Y] - KSIZE_MARGIN * (1 - s))
    return out


def kart_steer(size, angle):
    """The steering of a kart of `size` percent (kart_steer): the tangent that the front wheels get for a
    wheel angle in degrees (after the game made it smaller at speed): s x tan(angle). Divided by the
    wheelbase, s times as long, it is the curvature of the path, the same at every size."""
    return math.tan(math.radians(angle)) * (size / SIZE_STD)


def grid_ways(sizes):
    """How far behind the first place each place of the start grid stands (kart_grid_len), in units: `sizes` the karts'
    in percent, from the first place on. Two neighbours are GRID_GAP apart as in the game, or GRID_ROOM x their mean size."""
    out = [0]
    for a, b in zip(sizes, sizes[1:]):
        out.append(out[-1] + max(round(100 * GRID_GAP), (a + b) * round(50 * GRID_ROOM) // 100))
    return [w / 100 for w in out[:len(sizes)]]


def kart_reach(size, reach):
    """How near (from the centre a kart of normal size would have) an item or an item box must
    come to a kart of `size` percent to hit or be taken (item_len_*): the item's part of `reach`
    stays, the kart's part KITEM_KART grows with the size (for an item box from SIZE_BOX_MIN on)."""
    return reach + KITEM_KART * (size / SIZE_STD - 1)


def kart_obst(size, start, length, left, width):
    """The computer karts' box round another kart of `size` percent (kart_obst): s times as long
    and as wide, round the same middle. Returns (start, length, left, width)."""
    if size == SIZE_STD:
        return start, length, left, width
    s = size / SIZE_STD
    return (start - (length * s - length) / 2, length * s, left - (width * s - width) / 2, width * s)


def kart_inertia(size, inertia):
    """The body's inertia of a kart of `size` percent (kart_box): the game computes it from the
    scaled geometry and mass (x s^3); kart_box divides it by s, so it is the stock one x s^2 and the
    tyres' forces (x s at distances x s: torques x s^2) turn the kart as fast as at 100 %."""
    if size == SIZE_STD:
        return tuple(inertia)
    s = size / SIZE_STD
    return tuple(i * s ** 3 / s for i in inertia)


def kart_camera(size, offset, focus):
    """The player's camera behind a kart of `size` percent (cam_size, cam_offset, cam_focus,
    cam_length): the offset behind the kart, the focus point above it and the longest distance,
    times s for a bigger kart and times the root of s for a smaller one (cam_size rounds
    100 x sqrt(s) to a whole percent: 50 % -> 0.71)."""
    if size < SIZE_STD:
        size = round(math.sqrt(size * SIZE_STD))
    s = size / SIZE_STD
    off = tuple(x * s for x in offset)
    return off, tuple(x * s for x in focus), math.sqrt(sum(x * x for x in off))


def upright_roll(size, factor, forward, up):
    """The torque that upright_roll adds for a kart of `size` percent: the part of the game's upright torque
    factor x (-up.z, 0, up.x) round the kart's forward axis, (KSIZE_LIGHT / size)^3 - 1 times."""
    if size >= KSIZE_LIGHT:
        return 0.0, 0.0, 0.0
    k = ((KSIZE_LIGHT / size) ** 3 - 1) * factor * (up[0] * forward[2] - up[2] * forward[0])
    return tuple(k * x for x in forward)


def contact_deep(size, above):
    """Does the water or the border not count for a kart of `size` percent whose middle is `above` units over the contact
    (contact_deep)? The wheels of a big kart reach through the road."""
    return size > SIZE_FINE and above > DEEP_ROOM * size / SIZE_STD


def kart_camera_back(size, ball=0.6, speed=4.0, near=0.5):
    """The camera behind a kart of `size` percent after a wall pulled it in (cam_ball, cam_grow, cam_near):
    the radius of the ball that must touch nothing before it goes back, its speed back and how near it was at most."""
    cam = round(math.sqrt(size * SIZE_STD)) if size < SIZE_STD else size
    big = max(cam, SIZE_STD) / SIZE_STD
    return ball * min(cam, SIZE_STD) / SIZE_STD, speed * big, near * big


def size_step(value, d, strength=False):
    """One press of left (d = -1) or right (+1) on a row of "Größe" or (`strength`) "Stärke" (size_next), in
    percent: the next of SIZE_STEPS, the ends stop; "wie Größe" (STR_FOLLOW) stands in front of the first."""
    steps = ((STR_FOLLOW,) if strength else ()) + SIZE_STEPS
    if d > 0:
        return next((s for s in steps if s > value), steps[-1])
    return next((s for s in reversed(steps) if s < value), steps[0])


def tempo_step(value, d):
    """One press of left (d = -1) or right (+1) on a "Tempo" row (tempo_add): the next value of
    TEMPO_STEPS below or above `value`, or the first / last one when there is none."""
    if d > 0:
        return next((v for v in TEMPO_STEPS if v > value), TEMPO_STEPS[-1])
    return next((v for v in reversed(TEMPO_STEPS) if v < value), TEMPO_STEPS[0])


def kart_group(kart, humans):
    """A copy's number in its name ("Hank 2"): 2 for the first copies, 3 for the next ...; the
    game's own karts (0..6) have none (1)."""
    humans = humans if humans in (1, 2) else 1
    return 1 if kart < 7 else (kart - humans) // (7 - humans) + 1


def char_order(slot_chars, humans, on):
    """The characters the computer karts take in turn with "Pro Fahrer" (chars_list; issue #41, the
    column "An" of "Fahrer"): first those that are on and that no human player drives, in the
    order of their slots (the championship's draw), then the human players' that are on. With
    every character on, a race of 7 karts has the 6 others, as without "Pro Fahrer". None on (only
    a broken save): the slots of the computer karts, as without "Pro Fahrer"."""
    humans = humans if humans in (1, 2) else 1
    first = [slot_chars[s] for s in range(humans, KARTS_STOCK) if on[slot_chars[s]]]
    then = [slot_chars[s] for s in range(humans) if on[slot_chars[s]]]
    return first + then or list(slot_chars[humans:KARTS_STOCK])


def kart_char(kart, slot_chars, humans, on=None):
    """The character of kart number `kart` (kart_pick at the race start): the human players and,
    without "Pro Fahrer" (`on` None), every kart its slot's (kart_slot); with "Pro Fahrer" computer
    kart k takes char_order[(k - humans) % its length], so copies of the characters that are on
    fill the grid."""
    humans = humans if humans in (1, 2) else 1
    if on is None or kart < humans:
        return slot_chars[kart_slot(kart, humans)]
    order = char_order(slot_chars, humans, on)
    return order[(kart - humans) % len(order)]


def char_group(chars, kart):
    """The number in a computer kart's name on the result pages ("Hank 2", kres_rows): 1 + the karts
    with a lower number that drive its character (`chars`: the character per kart), shown from 2."""
    return 1 + sum(1 for c in chars[:kart] if c == chars[kart])


def item_place(place, karts=KARTS_STOCK):
    """The place an item box draws with (kart_item, 0x437C61): the game's chance of the first
    item set is 7 * place + 29 %, made for places 0..6; with more karts the place is scaled to
    0..6, rounded; with fewer karts too (1.14-pre16), so the last of 3 draws as the seventh."""
    if karts <= 1:
        return place
    return (place * 6 + (karts - 1) // 2) // (karts - 1)


def plan_room(size, level, progress, lateral):
    """The lateral of a planner's node behind the obstacles (plan_room in payload/opponents.py): above SIZE_FINE percent on GATE_LEVEL on
    the line of PLAN_ROOMS, where it has none within ROOM_LAT; all others keep theirs."""
    if size <= SIZE_FINE or level != GATE_LEVEL:
        return lateral
    ahead = PLAN_ROOMS[1:] + ((9.0, -1.0),)
    for (p, lat), (p2, lat2) in reversed(list(zip(PLAN_ROOMS, ahead))):
        if progress >= p:
            if lat < 0:
                break
            return lat + (progress - p) * (lat2 - lat) / (p2 - p) if lat2 >= 0 else lat
    return min(max(lateral, ROOM_LAT[0]), ROOM_LAT[1])


def champ_grid(order, humans, back):
    """The karts of a championship race's grid by place, the last place at the back (kart_grid):
    the standings of all karts (order, the leader first; race 1 the reverse of the kart numbers).
    With "Startplatz: ganz hinten" (back) the human players (kart numbers 0..humans-1) take the
    last places, in the order of their standings, and the computer karts move up in theirs."""
    if not back:
        return list(order)
    return [k for k in order if k >= humans] + [k for k in order if k < humans]


def champ_points(place, karts=KARTS_STOCK):
    """The championship points of a place (0 = first) in a race of `karts` karts (kart_points):
    up to 11 karts the game's 10 8 6 4 2 1, with more karts more places score
    (CHAMP_POINTS_TABLES); the other places 0."""
    points = next(p for most, p in CHAMP_POINTS_TABLES if karts <= most)
    return points[place] if place < len(points) else 0


def champ_order(points, times):
    """The standings of all karts (kres_points): by points, then the shorter total time, equal
    karts in the order of their numbers."""
    return sorted(range(len(points)), key=lambda k: (-points[k], times[k], k))


def result_pages(karts, humans):
    """The pages of a result page with more karts: 7 - humans computer karts on each."""
    humans = humans if humans in (1, 2) else 1
    return (karts - humans + 6 - humans) // (7 - humans)


def result_rows(order, humans, page):
    """The rows of a result page (kres_rows): (place, kart) of every human player (kart numbers
    below `humans`) and of the computer karts page * (7 - humans) .. + 7 - humans in `order`
    (the karts by place), at most 7."""
    humans = humans if humans in (1, 2) else 1
    lo, rows, c = page * (7 - humans), [], 0
    for place, kart in enumerate(order):
        if kart >= humans:
            c += 1
            if not lo <= c - 1 < lo + 7 - humans:
                continue
        if len(rows) < 7:
            rows.append((place, kart))
    return rows


def catmull_rom(t, a, b, c, d):
    """fn 0x492010: the Catmull-Rom spline through a, b, c, d; t = 0 gives b, t = 1 gives c."""
    return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                  + (3 * b - a - 3 * c + d) * t * t * t)


def phantom_replay_pos(frames, clock, first=PHANTOM_SPLINE_FIRST, patched=True):
    """Where the phantom kart stands at the replay clock (None: the replay has ended and the
    kart stands on frame 0); frames = [(clock, x, y, z)] of the file.
    Frame i is the last one at or before the clock (fn 0x43B8E0), t = (clock - t[i]) / (t[i+1] -
    t[i]), the spline through frames i+first .. i+first+3, indices clamped to the recording
    (fn 0x43B760). The stock game (patched=False, first=PHANTOM_SPLINE_FIRST_STOCK) ends the
    replay at the last frame; the patch drives on for PHANTOM_RUN_ON s from frame n-2
    (ph_run_on) and puts 2 p[n-1] - p[n-2] behind the end (ph_reflect)."""
    n = len(frames)
    i = 0
    while i + 1 < n and frames[i + 1][0] <= clock:
        i += 1
    if i == n - 1 and clock != 0:
        if not patched or n < 2 or frames[-1][0] + _f32(PHANTOM_RUN_ON) <= clock:
            return None
        i = n - 2
    j = min(i + 1, n - 1)
    span = frames[j][0] - frames[i][0]
    t = (clock - frames[i][0]) / span if span > 0 else 0.0
    ks = range(i + first, i + first + 4)
    pts = [frames[min(max(k, 0), n - 1)] for k in ks]
    if patched and i + 2 >= n:
        pts[3] = tuple(2 * c - b for b, c in zip(pts[1], pts[2]))
    return tuple(catmull_rom(t, *(p[c] for p in pts)) for c in (1, 2, 3))


def trophy_step(n):
    """The trophy page with n achievement labels (trophy_rows): (the labels' step, Weiter's y).
    The labels stay TROPHY_POP_STEP apart while Weiter, below them, stays at TROPHY_Y_BACK_MAX or
    higher; more labels come closer together."""
    step = TROPHY_POP_STEP
    if n > 1:
        step = min(step, (TROPHY_Y_BACK_MAX - TROPHY_BACK_BELOW - TROPHY_Y_POP) // (n - 1))
    back = TROPHY_Y_BACK
    if n:
        back = max(back, TROPHY_Y_POP + step * (n - 1) + TROPHY_BACK_BELOW)
    return step, back


def trophy_layout(n, msg_lines=0):
    """The championship trophy page (1Bh, trophy_end) with n achievement labels and the game's
    message of an unlock of msg_lines lines (0: none): (the labels' y, the message's y or None,
    Weiter's y). The labels sit below the cup (TROPHY_Y_POP), Weiter below them; with labels the
    message moves above the title, its last line at TROPHY_Y_MSG_LAST (the game's messages have
    one or two lines; more count as two)."""
    step, back = trophy_step(min(n, TROPHY_N))
    ys = [TROPHY_Y_POP + k * step for k in range(n)]
    msg = None
    if msg_lines:
        msg = TROPHY_Y_MSG if not n else TROPHY_Y_MSG_LAST - TROPHY_MSG_LINE * (min(msg_lines, 2) - 1)
    return ys, msg, back


def own_name_fold(name):
    """A preset's name as it is compared (own_same in payload/own_names.py): no blanks at the ends, no case for the letters that a player
    can type."""
    return "".join(chr(ord(c) + 0x20) if "A" <= c <= "Z" or c in "ÄÖÜ" else c for c in name.strip(" "))


def own_name_taken(name, slot, names, built_in, default):
    """Has another preset of the kind the name that is typed for own slot `slot` (own_taken, rename_store)? names: per own slot None (empty),
    "" (saved, never named: it shows default % its number) or its name; built_in: the names of the built-in ones and "Geändert". The
    slot's present name is always free; an empty field is default % (slot + 1)."""
    shown = [default % (k + 1) if not n else n for k, n in enumerate(names)]
    fold = own_name_fold(name) or own_name_fold(default % (slot + 1))
    if names[slot] is not None and fold == own_name_fold(shown[slot]):
        return False
    return fold in map(own_name_fold, [*built_in, *(n for k, n in enumerate(shown) if k != slot),
                                       *(default % (k + 1) for k in range(len(names)) if k != slot)])


def own_name_free(slot, names, built_in, default):
    """The name that a preset gets when it is saved into empty slot `slot` (own_save_name): "" (it shows default % its number), or the first
    free number behind the slots' when another preset was given that one."""
    others = [None if k == slot else n for k, n in enumerate(names)]
    for number in (slot, *range(len(names), 2 * len(names))):
        if not own_name_taken(default % (number + 1), slot, others, built_in, default):
            return "" if number == slot else default % (number + 1)
    return ""
