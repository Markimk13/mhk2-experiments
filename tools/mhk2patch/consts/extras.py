"""What 1.12 and 1.13 added (see .claude/notes/mhk2-menu-extras.md): stats and achievements, the
runtime blocks of a race, the highscore music, the debug display (dbg_lines), power-up hits,
left / right and the click of buttons, the computer karts' throttle sense, faster items, the
highscore lists and phantoms per preset, the version in each highscore, Geschenkesammler's
item box groups, the trophy, own presets and pause pages.
"""
import re

from .presets import *
from .presets import _PRESET_NO

# Stats and achievements (patch 1.12, user 2026-11-30). The numbers live in a highscore entry that
# the game never reaches (50 cc, track 9; the patch's other entries are tracks 60..64), with the
# marker STATS_MAGIC: ST_FIELDS, dwords (f: floats). Achievements are bits of "ach"; an earned
# one goes into a queue (ST_POP_Q), and the race HUD (or the trophy page) shows it for
# ST_POP_MS milliseconds, bottom left.
STATS = 0x234 + 8 * 0xB4            # 7D4h
STATS_MAGIC = 0x32415453            # "STA2" (1.12-pre5: two dwords of achievements; older blocks start new)
ST_FIELDS = ("mark", "time f", "dist f", "top f", "avg f", "avg_track", "races", "opp_races", "wins", "places",
             "champs", "ch", "gold", "silver", "bronze", "nomedal", "streak", "lastday", "beststreak", "used",
             "records", "dgold", "dgold_day", "champ_bits", "preset_bits", "ach", "ach2", "hits", "crashes",
             "hits_given", "presets_n",
             # the achievements' own counters (1.13): the thresholds read these, so the stats and the
             # achievements can be reset apart. They grow with the stats, the same numbers.
             "a_mark", "a_top f", "a_dist f", "a_time f", "a_used", "a_beats", "a_ch", "a_streak", "a_lastday",
             # (a_week, up to 1.14-pre300 the longest streak: the days of this week without a gap, each driven on its day; st_week)
             "a_week",
             # 1.13 (user, 2026-12-02): a_top counts only until a Turbodose in the race ("500 km/h
             # without the can"), a_beats the records that beat an own one ("Phantomjäger"). Up to
             # 2026-12-06 the bits of rec_bits (class * 8 + track - 1) marked the tracks with a
             # record set in this save; since then REC_BITS does (per list), and st_init reads
             # rec_bits once
             "rec_bits", "rec_bits2",
             # 1.13 (user, 2026-12-03: Power-up-Meister counts hits, 500): the hits given, from the
             # stats' hits_given once (st_init)
             "a_hits")
ST = {name.split()[0]: STATS + 4 * k for k, name in enumerate(ST_FIELDS)}
assert ST["ach2"] == ST["ach"] + 4                  # bt / bts take the achievements as one bit string
assert ST["rec_bits2"] == ST["rec_bits"] + 4 and ST[ST_FIELDS[-1].split()[0]] + 4 <= STATS + 0xB4
assert [ST[k] - ST["streak"] for k in ("lastday", "beststreak")] == [4, 8]      # st_streak takes the three
assert [ST[k] - ST["a_streak"] for k in ("a_lastday", "a_week")] == [4, 8]
# A save of 1.12 has no a_* fields yet (the dwords hold the highscore entry's defaults): st_init
# copies them from the stats once. A save of 1.12 or of the 1.13 work before the new list (marker
# ACH_MAGIC_V2) gets the new list's bits (ach_remap), and a_top, a_beats, rec_bits start at zero;
# a save of the 1.13 work up to 2026-12-03 (ACH_MAGIC_V3) keeps its bits but Power-up-Meister's
# (ach_remap3). All of them start a_hits from hits_given; then the marker ACH_MAGIC. A save of
# 1.13 up to 1.14-pre (ACH_MAGIC_V4) keeps its counters and its bits but that of the old *Tempo
# 200 %* (ach_remap4: the slot now holds *Kopf an Kopf*, which starts unearned; #41 point 6).
ACH_MAGIC_V2 = 0x32484341           # "ACH2"
ACH_MAGIC_V3 = 0x33484341           # "ACH3"
ACH_MAGIC_V4 = 0x34484341           # "ACH4"
ACH_MAGIC = 0x35484341              # "ACH5"
ST_A_COPY = (("dist", "a_dist"), ("time", "a_time"), ("used", "a_used"),
             ("ch", "a_ch"), ("streak", "a_streak"), ("lastday", "a_lastday"), ("beststreak", "a_week"))
ST_A_NEW = ("a_top", "a_beats", "rec_bits", "rec_bits2")   # zero after the conversion
# Phantomjäger per highscore list (1.13, user 2026-12-06: the first record of Maximale
# Energie on Moorhuhn X counted, because an earlier record of another preset had set the tuning
# class's bit): one bit per slot of the record table (hs_row(class) + track - 1, 0..191), so each
# preset's list has its own. They live in an entry the game never reaches (50 cc, track 10),
# behind the marker REC_MAGIC. A save without it gets zeros, then the bits of rec_bits for the
# classes 0..4 (rec_slot); the tuning class's old bits are dropped (they do not say which list).
REC = 0x234 + 9 * 0xB4              # 888h
REC_MAGIC = 0x31434552              # "REC1"
REC_BITS = REC + 4
REC_DWORDS = 192 // 32


def rec_slot(cls, track):
    """The bit of REC_BITS for a record of class 0..4 on track 1..8: the slot of the record table."""
    row = cls << 6
    if row >= 0xC0:
        row = 0x160 - row
    return row + track - 1


# What each reset button clears (user, 2026-12-02: "add a button for each (with confirmation) to
# reset each (separately)"). "Statistik zurücksetzen": the numbers of the stats page (avg_track
# back to -1). "Erfolge zurücksetzen": the earned bits and everything the achievements count.
ST_RESET_STATS = ("time", "dist", "top", "avg", "races", "opp_races", "wins", "places", "champs", "ch", "gold",
                  "silver", "bronze", "nomedal", "streak", "lastday", "beststreak", "used", "records", "hits",
                  "crashes", "hits_given")
ST_RESET_ACH = ("ach", "ach2", "dgold", "dgold_day", "champ_bits", "preset_bits", "presets_n", "a_top", "a_dist",
                "a_time", "a_used", "a_beats", "a_ch", "a_streak", "a_lastday", "a_week", "rec_bits", "rec_bits2",
                "a_hits")
assert not set(ST_RESET_STATS) & set(ST_RESET_ACH)
assert set(ST_RESET_STATS) | set(ST_RESET_ACH) | {"mark", "a_mark", "avg_track"} == {f.split()[0] for f in ST_FIELDS}
# runtime, behind the saved challenges' block
RT_LAST, RT_DIST, RT_TIME, RT_FLAGS, RT_HELD, RT_ANIM, RT_STATE, ST_POP_CUR, ST_POP_T, RT_CAR, RT_FREE, RT_TROPHY = (
    CH_DATA + 0xB0 + 4 * k for k in range(12))
assert RT_TROPHY + 4 <= CH_DATA + 0x100
# This race of player 1, for the line on the result overlay (user 2026-12-01): crashes, top speed
# (units/s), power-ups fired, hits given, hits taken. Cleared with the other RT_* at a new race.
RT_N_CRASH, RT_TOP, RT_N_USED, RT_N_GIVEN, RT_N_HIT = (CH_DATA + 0xE0 + 4 * k for k in range(5))
assert RT_N_HIT + 4 <= CH_DATA + 0x100
# When the counters of this race last went up (1.13, for the debug display and the race recorder):
# the race clock of the last crash and the driver's animation before and after it (20 = a reset),
# of the last power-up fired and which one, of the last hit taken and its power-up, of the last hit
# given (its power-up, distance and flight time are RT_LAST_TYPE, RT_LAST_DIST, RT_LAST_DT).
# Cleared with the other RT_* at a new race.
DBG = 0x00885410
DBG_CRASH_T, DBG_CRASH_ANIM, DBG_CRASH_PREV, DBG_USED_T, DBG_USED_ITEM, DBG_HIT_T, DBG_HIT_TYPE, DBG_GIVEN_T = (
    DBG + 4 * k for k in range(8))
assert DBG_GIVEN_T + 4 <= 0x00885500        # UPD_BUF
# The achievements of one race (1.13): player 1's laps of the last frame (Aufholjagd), and for
# Platz da! per kart of the race the race clock when player 1 touched it with the Blaulicht on
# and its animation of the last frame (km_ram_t, km_ram_anim in KART_MEM). Cleared at a new race.
RT_LAPS = 0x00885430
# Turbofinish (1.13): the race clock of the last frame in which player 1 was not first, and of the
# last frame with the Turbodose on. Cleared at a new race (0: never).
RT_BEHIND_T, RT_CAN_T = 0x00885468, 0x0088546C      # (0x885450..0x885467 are free)
# Geschenkesammler (1.13): the groups of item boxes of player 1's track (a mask of all), those taken in
# the lap BOX_LAP, and the laps with all of them (BOX_FAIL once a lap missed one). Set at a new race.
# The uses that player 1's item had left in the last frame, once one of several was done (km_more; st_frame: every use counts)
RT_MORE = 0x00885440
BOX_FULL, BOX_MASK, BOX_LAP, BOX_OK = (RT_CAN_T + 4 + 4 * k for k in range(4))
BOX_FAIL = 0x80000000
# The top speeds (stats, this race, 250 km/h, 500 km/h) take player 1's speed over the ground through
# a limit on its rise (1.13, user 2026-12-04: "Yes, fix it"): RT_VTOP = min(speed, max(last RT_VTOP +
# TOP_RISE * step, the held speed)). A landing from a fall or a crash turns the falling speed into speed over the
# ground for a frame or two (Winter, Rakete, no power-up: 358 -> 384 km/h in one frame; a race of
# two ended with 504 km/h for Rakete, whose top speed is 324); a top speed that holds is reached
# in full. Units/s per second.
# The held speed (1.14, user 2026-12-30: "spitze nicht über 400 km/h?"; fast karts gain up to 80 units/s per second, and a
# short straight ended below their speed): the lowest speed of this window of TOP_HOLD seconds and the one before, so a speed
# counts at once when it lasts for one to two windows, and a jolt shorter than TOP_HOLD never. RT_LOW0 / RT_LOW1 = the lowest of the last / this window,
# RT_LOW_T = how long this one runs.
RT_VTOP = BOX_OK + 4
TOP_RISE, TOP_HOLD = 15.0, 0.1
RT_LOW0, RT_LOW1, RT_LOW_T = RT_MORE + 4, RT_MORE + 8, RT_MORE + 12
# The game's bug of the highscore music (1.13, user 2026-12-04): a time trial with a new highscore
# plays MHK2Highscore.ogg on the result pages (fn 0x420780 from the overlay's "Weiter"), and
# "Rennen wiederholen" kept it for the next race. HS_MUSIC = the music object it started (0: none);
# the restart starts the track's music again while that one still plays.
HS_MUSIC = RT_VTOP + 4
# The cheer of an achievement (1.14, #41 point 5): when a popup shows in the race HUD, the voice of
# player 1's character (not in a menu: the menu's sound set has no character sounds). The game's
# "C??_win" events have no sample in any track's misc.txt (silent), so it is the character's
# shout, its one voice sample (the game plays it at the driver's animations 22 / 23). SND_SHOUT0: "CMH_shout" in the game's
# table of sound names (0x5C3380); character k (car+330h) at + k * 14h.
# CHEER_N counts the cheers played, CHEER_OBJ is the last sound object, CHEER_SKIP counts the
# cheers left out because player 1's kart shouted itself (tests).
CHEER_N, CHEER_OBJ, CHEER_SKIP = HS_MUSIC + 4, HS_MUSIC + 8, HS_MUSIC + 0x0C
assert DBG_GIVEN_T + 4 <= RT_LAPS and CHEER_SKIP + 4 <= 0x008854A0
SND_SHOUT0, SND_CHAR_STEP = 0x005C3434, 0x14     # the game's sound names: 5 per character, from "CMH_horn"
CAR_CHAR, CAR_ANIM = 0x330, 0x29C                # Car: the character, the driver's animation
ANIM_SHOUT = (22, 23)                            # shoutleft / shoutright: the game plays the shout
assert SND_CHAR_STEP == 5 * 4                    # st_cheer_race: lea eax,[eax+eax*4], then [edx+eax*4]
MUSIC_CUR = 0x005E857C          # the music object playing now
MUSIC_HIGHSCORE = 0x00420780    # stops it and plays MHK2Highscore.ogg
MUSIC_STOP = 0x00487260         # SoundManager::(stop and drop)(Sound*), thiscall
MUSIC_LOAD = 0x00487E30         # SoundManager::(load music)(const char* path), thiscall; returns the Sound*
# The game's crash at a change of the music (1.14, user 2026-12-28 at a race start): a timer (100 ms, a thread of its own, 0x4890E0) refills the
# music's buffer; the release of the music (fn 0x488FD0) gave the buffer back first and stopped the timer behind that.
MUSIC_FREE_SITE = 0x00488FDD    # there, in front of the release of the buffer; esi = the music
MUSIC_BUFFER, MUSIC_LOCK, MUSIC_TIMER, MUSIC_HAS_TIMER = 0x40, 0x58, 0x5C, 0x60      # its fields; the lock: 1 while the timer refills
MUSIC_WAIT = 2000               # ms at most for a refill to end
IMP_TIMEKILLEVENT, IMP_TIMEENDPERIOD, IMP_EXCHANGE, IMP_SLEEP = 0x005955B8, 0x005955C4, 0x005951A4, 0x005952C8
STR_TRACK_MUSIC = 0x005962A8    # "<LP>\Music\music.ogg", the race setup's track music (0x408D8E)
# The lines of the debug display: fields (text with one %s for the number, base, offset, type,
# decimals, factor). Bases: the car of player 1, an address of the runtime memory, GameParameters,
# the car's vehicle (physics) object, that object's frame (rotation matrix), the race object.
DBG_K_CAR, DBG_K_T, DBG_K_GP, DBG_K_VEH, DBG_K_FRAME, DBG_K_RACE = range(6)
DBG_INT, DBG_HEX, DBG_FLOAT, DBG_HYPOT, DBG_TEXT = range(5)   # HYPOT: length of the floats at +0 and +8 (x and z);
                                                               # TEXT: the text alone (a heading)
DBG_HEAD = "<color 255 210 60 255>%s</color>"         # the colour of the popup's "Erfolg:"
DBG_EOL, DBG_END = 0xFE, 0xFF
DBG_FIELD = 0x14                # bytes per field in dbg_table
DBG_LINE_BUF = 0x200
DBG_SCALE = 0.42
DBG_Y0, DBG_DY = 118.0, 18.0                          # the first line's y and the step (times the HUD's y scale)
DBG_CHAR_W = 7.0                # about the widest character at DBG_SCALE (units of 800 x 600); sets the columns


def dbg_lines():
    """The debug display, line by line: (text, base, offset, type, decimals, factor, x) per field.
    Each field is a label and one number, drawn at its own x: the x of the field before plus the
    widest text that field can have (its label and DBG_W characters for the number), so a number
    that grows never moves the next field (user 2026-12-02). Units belong to the labels."""
    car, t, gp, veh, frm, race = DBG_K_CAR, DBG_K_T, DBG_K_GP, DBG_K_VEH, DBG_K_FRAME, DBG_K_RACE
    I, H, F, HY, TX = DBG_INT, DBG_HEX, DBG_FLOAT, DBG_HYPOT, DBG_TEXT

    def f(label, base, off, typ, dec=0, factor=1.0, w=None):
        if w is None:                                  # characters of the widest number
            w = {I: 4, H: 4, TX: 0}.get(typ, 6 + dec)
        return [label, base, off, typ, dec, factor, w]

    def head(text):
        return [f(DBG_HEAD % text, car, 0, TX)]

    def wheels(label, field, typ, dec=0, w=None):     # four wheels of 84h bytes from vehicle+34h
        return [f(label if k == 0 else "", veh, 0x34 + 0x84 * k + field, typ, dec, w=w) for k in range(4)]

    def last(n_label, n, t_at, *more):                 # a counter of this race, the clock of its last step
        return [f(n_label, t, n, I, w=11 - len(n_label)), f("last at", t, t_at, F, 2)] + list(more)   # columns in line
    # two parts (user 2026-12-02): the kart now, then what the stats have counted (this race, in total)
    lines = [
        head("Kart now"),
        [f("t", race, 0x20, F, 3), f("phase", car, CAR_STATE, I, w=2), f("lap", car, CAR_LAPS, I, w=2),
         f("prog", car, 0x220, F, 4), f("path", car, 0x224, F, 4), f("lat", car, 0x22C, F, 3)],
        [f("pos", car, 0x10, F, 2), f("", car, 0x14, F, 2), f("", car, 0x18, F, 2),
         f("vel", car, CAR_VELOCITY, F, 2), f("", car, CAR_VELOCITY + 4, F, 2), f("", car, CAR_VELOCITY + 8, F, 2),
         f("km/h", car, CAR_VELOCITY, HY, 1, TOP_KMH)],
        [f("anim", car, CAR_ANIM, I, w=3), f("timer", car, 0x2D4, F, 2), f("item", car, CAR_HELD_POWERUP, I, w=3),
         f("active", car, 0x274, I, w=3)],
        wheels("surf", 0x14, I, w=3) + wheels("contact", 0x18, I, w=2),
        wheels("load", 0x40, F, 1),
        [f("up", frm, 0x20, F, 3), f("", frm, 0x24, F, 3), f("", frm, 0x28, F, 3),
         f("fwd", frm, 0x30, F, 3), f("", frm, 0x34, F, 3), f("", frm, 0x38, F, 3)],
        [],
        head("Counted: this race, total"),
        last("crashes", RT_N_CRASH, DBG_CRASH_T, f("anim", t, DBG_CRASH_ANIM, I, w=3), f("from", t, DBG_CRASH_PREV, I, w=3)),
        last("used", RT_N_USED, DBG_USED_T, f("item", t, DBG_USED_ITEM, I, w=3)),
        last("hit by", RT_N_HIT, DBG_HIT_T, f("item", t, DBG_HIT_TYPE, I, w=3)),
        last("hits", RT_N_GIVEN, DBG_GIVEN_T, f("item", t, RT_LAST_TYPE, I, w=3), f("m", t, RT_LAST_DIST, F, 1),
             f("s", t, RT_LAST_DT, F, 2)),
        [f("top km/h", t, RT_TOP, F, 1, TOP_KMH), f("dist m", t, RT_DIST, F, 1, w=8), f("time s", t, RT_TIME, F, 2),
         f("flags", t, RT_FLAGS, H, w=2), f("held", t, RT_HELD, I, w=3), f("karts hit", t, RT_HITMASK, H, w=3)],
        [f("total: crashes", gp, ST["crashes"], I, w=5), f("used", gp, ST["used"], I, w=5),
         f("hit by", gp, ST["hits"], I, w=5), f("hits", gp, ST["hits_given"], I, w=5),
         f("races", gp, ST["races"], I, w=5), f("wins", gp, ST["wins"], I, w=5)],
        [f("total: top km/h", gp, ST["top"], F, 1, TOP_KMH), f("dist km", gp, ST["dist"], F, 2, 0.001, w=9),
         f("time min", gp, ST["time"], F, 1, 1 / 60.0, w=8)],
    ]
    out = []
    for line in lines:
        x, fields = 0.0, []
        for label, base, off, typ, dec, factor, w in line:
            text = (label + " %s") if label and typ != TX else (label or "%s")
            fields.append((text, base, off, typ, dec, factor, x))
            x += (len(label) + 1 + w + 2) * DBG_CHAR_W if label else (w + 1) * DBG_CHAR_W
        assert x <= 720, (line[0][0], x)                # fits the screen from the left edge of "Runde"
        out.append(fields)
    return out
# The line: below "Gesamt" (y 310), or below a challenge's lines (at up to 332); a time
# trial (mode 0) without power-ups. The overlay's common end (0x4233B5, the title) is
# reached by every race; duel and two players (modes 2, 3) have their own layout and no line.
RS_HOOK, RS_ORIG, RS_BACK = 0x004233B5, "53 8D 8C 24 64 07 00 00", 0x004233BD
RS_Y, RS_Y_CH = 375, 392
TXT_RS_TT, TXT_RS_RACE = 117, 118
# Power-up hits (1.12): who fired what. PU_TAB holds the power-ups the player fired (and the
# computer karts' rockets): object, type, race clock and place of the shot, flags. The five
# places where a power-up hits a kart look the object up there.
HT = 0x00885220                     # up to 0x8853FF (the hide_faces counter is at 0x885404)
ST_POP_Q = HT                       # 8 bytes: the popups waiting, one bit per achievement
RT_HITMASK = HT + 0x08              # the karts the player hit in this race, one bit per kart index (0..31, for the debug display; all: km_hitmask)
KEY_SEEN = HT + 0x0C                # not 0: the menu took a key in this frame (nav_pre, tune_pressed), so a resting mouse lets go (nav_wrap)
MOUSE_LET = HT + 0x10               # 1: a key other than up / down made the shown mouse let go: a click before the next move still hits the item under it (nav_pre)
MSL_HITOBJ = HT + 0x14              # the last rocket that reached the player (hit or blocked)
RT_LAST_TYPE, RT_LAST_DIST, RT_LAST_DT = HT + 0x18, HT + 0x1C, HT + 0x20   # the player's last hit (for tests)
ACH_TOP, ACH_SEL, ACH_PREV = HT + 0x24, HT + 0x28, HT + 0x2C          # the page of achievements
# Left / right on a button (1.12): -1 / +1 read before the page's input (NAV_PEND), with the page and
# item then; the move happens after it (nav_wrap), or in the lists' own input
NAV_PEND, NAV_PAGE, NAV_ITEM, NAV_MENU = HT + 0x30, HT + 0x34, HT + 0x38, HT + 0x3C
STR_MENU_PRESELECT = 0x0059562C   # "MENU_preselect": Menu::Navigate's sound of a move
SOUND_GET, SOUND_START = 0x00401390, 0x00488CA0
OPTIONS_UPDATE = 0x0041F7B0       # the settings page's input; Menu::Update calls it first (0x4149B2) in every frame
NAV_NOT_PAGES = (0x0A, 0x0B, 0x13, 0x10, 0x11, 0x12)   # no left / right on buttons: the pause pages (their volumes
                                     # take left / right after Menu::UpdateMainPages, so a move there would also change
                                     # one), the name page, the result pages (left / right turn their pages, kres_update)
# The click of a button (1.12): the game's handlers play "MENU_click" themselves when "menu select"
# takes a button; the patch's handlers did not. SoundManager::Find counts every find of
# "MENU_click" or "MENU_toggle" (CLK_N); nav_pre notes "menu select" on a button (CLK_PEND, CLK_N
# then in CLK_BASE), and nav_wrap plays the click after the page's input if no menu sound came
# meanwhile (CLK_OWN counts those clicks, for tests). CLK_NOT_PAGES take their input after
# nav_wrap: the pause pages, the name page, the championship trophy page (1Bh).
CLK = 0x008850A4
CLK_N, CLK_BASE, CLK_PEND, CLK_OWN = CLK, CLK + 4, CLK + 8, CLK + 0x0C
CLK_NOT_PAGES = NAV_NOT_PAGES + (0x1B,)
PICK_LAST = CLK + 0x10          # the tuning page: the entry selected last (up / down from the buttons)
assert PICK_LAST + 4 <= CH_DATA
STR_MENU_CLICK = 0x00595614     # "MENU_click": the game's sound of a button
SND_HOOK, SND_ORIG, SND_BACK = 0x00488CB8, "55 8B 6C 24 50", 0x00488CBD   # in SoundManager::Find: push ebp ; mov ebp,[esp+50h] (the name)
PU_TAB, PU_N, PU_SIZE = HT + 0x40, 12, 0x20
assert PU_TAB + PU_N * PU_SIZE <= 0x00885400
PU_MINE, PU_NEARBOX, PU_REAR, PU_RESET = 1, 2, 4, 8     # PU_TAB flags (+14h)
PU_SIREN, PU_SHIELD = 2, 3          # the Blaulicht and the Schutzschild (car+274h: the active power-up)
PU_MISSILE, PU_BALL, PU_HOLE, PU_FAKE, PU_XFIELD = 0, 1, 4, 5, 6       # = the power-up numbers of car+270h (jump table 0x42D534)
OPP_SPEED_K = 0.15                  # Tempo 200 %: the computer karts' top speed factor 1.15 (as the Turbodose)
# The computer karts' throttle sense (ai_thr, 1.13): the throttle is cut while the kart has no
# wheel down (THR_AIR), stands on its rear wheels (THR_WHEELIE), lifts its nose (forward axis y
# against the road from THR_PS to THR_PZ: full gas to none) or is below THR_VF units/s
# (cap THR_T0 at standstill, 1 at THR_VF; THR_T0 = 1: no speed part). The road's slope is taken
# from the velocity above THR_VSLOPE units/s. Values: see the AI note.
THR_ON, THR_AIR, THR_WHEELIE = 1, 1, 1
THR_VF, THR_T0, THR_PS, THR_PZ, THR_VSLOPE = 60.0, 1.0, 0.20, 0.40, 3.0
# A computer kart whose up axis' y stays below THR_UY for THR_TU seconds goes back to the road
# ([car+5Ch]+8 = 1, as the watch does); it needs 4 more bytes in the controller (+0C8h, the time).
THR_FLIP, THR_UY, THR_TU = 1, 0.0, 1.0
THR_PMIN = 0.10                 # the air and wheelie cuts only while the nose is up this much (about 6 degrees)
# Item boxes for the improved computer karts (1.14, user 2026-12-12: "opponents should aim for item
# boxes (without breaking). they miss them too often. only if Verbesserte Gegner"). box_reg (from
# pu_box, the box update) puts every item box of the race into km_boxes once: the box, its path
# progress (TrackPath fn PATH_PROG, as car+224h) and lateral (PATH_LAT, as car+22Ch). box_aim runs
# in the planner's node loop behind geo_line, for the karts that drive the learned way: for a kart
# that holds no power-up (car+270h < 0), the boxes that lie BOX_AIM_BEHIND units behind to
# BOX_AIM_AHEAD units before a node and at most BOX_AIM_LAT road widths beside its line are the
# candidates (a row of boxes, up to BOX_AIM_PICK). The kart picks the one at its own place across
# the road: the candidate whose rank by lateral is the kart number (car+304h) mod their count, so
# karts that arrive together spread over the row (user 2026-12-12, "all improved Gegner always aim
# for the same item box spot or always in between them"). If that box is taken (+68h 0), the
# nearest candidate that is there. The node goes onto that box's lateral. The speed is not
# touched; the nodes behind the box go back to the line as geo_line moves them.
BOX_AIM_N = 64                      # boxes per race (the tracks have 26..44)
assert BOX_AIM_N < 0x80
BOX_AIM_AHEAD, BOX_AIM_BEHIND, BOX_AIM_LAT = 25.0, 20.0, 0.4    # BEHIND: hold the line past the box (3: 30 % of the
                                                                  # passes took a box, 20: 49 %, 35: 50 %, off: 25 %)
# The two timber gates in the tunnel of Bergwerk (#41, user 2026-12-30: "die 400% frösche kamen glaub bei bergwerk nicht ins ziel"):
# about 6.3 units between the posts, a kart of 400 % is 4.4 wide. The learned line runs beside the inner posts (lateral 0.12), so
# such a kart hit one, was put back in front of the gate and hit it again, for up to 180 s. A computer kart above SIZE_FINE percent
# takes the middle there instead. More timber frames stand along the lap, 9 to 11 units wide (the first at 0.269): such karts dodged
# each other into the posts, and up to 40 of them jammed there. So plan_room moves the planner's nodes of these karts on level
# GATE_LEVEL, after the dodging and whoever drives (the learned way or the game's): along PLAN_ROOMS (progress, lateral; a straight line
# to the next point; lateral -1: free from there on), and elsewhere it keeps them from lateral ROOM_LAT[0] to [1].
# The middles, measured in the track's mesh: the frame 0.60, the first gate 0.555 at 0.8492, the second 0.425 at 0.851.
GATE_LEVEL, ROOM_LAT = 6, (0.30, 0.62)
PLAN_ROOMS = ((0.250, 0.50), (0.262, 0.58), (0.269, 0.60), (0.276, 0.58), (0.280, -1.0),
              (0.828, 0.50), (0.8445, 0.60), (0.8492, 0.555), (0.8510, 0.425), (0.860, 0.36), (0.862, -1.0))
PLAN_ROOM_SITE, PLAN_ROOM_NEXT = 0x00439665, 0x0043966D     # the planner's node, behind the obstacles: [esp+10h] its lateral, [esp+14h] its progress
PLAN_ROOM_BYTES = "8B 54 24 10 8B 7C 24 14"
BOX_AIM_PICK = 8                    # candidates kept per node (the rows have up to 4 boxes)
PATH_PROG = 0x00443D00              # TrackPath (thiscall, ecx = [race+1Ch]): (position) -> st0 = progress 0..1
PATH_LAT = 0x004439E0               # TrackPath: (position, progress) -> st0 = lateral (0..1 across the road)
PLAN_NODE_BACK = 0x004395A0         # the planner's node loop behind geo_line (the obstacles)
CAR_POWERUP = 0x270                 # the power-up a car holds (-1: none)
PU_AGE = 40.0                       # seconds: an entry older than this is free again
PU_SNIPER_M = 100.0                 # Scharfschütze: a Glibberkugel hits a kart after flying this far from where it was
                                    # fired (it keeps ~78 m/s until a wall, up to ~6 s; ball_flight.py)
PU_XFIELD_S = 1.0                   # Rückspiegel: the X-field hits within this time
PU_HOLE_S = 2.5                     # Volltreffer: the black hole thrown forward hits within this time
PU_ESCAPE_M = 15.0                  # Entkommen: a rocket locked onto player 1 explodes (missed: more than 8 m) this close
PU_FAKE_M = 4.0                     # Täuschung: the fake lies this close to an item box
# Faster items above 150 cc (1.13, issue #42): the Lenkrakete (70 / 90 m/s from karts.txt, used per
# second at 0x457CF4), the Wurfloch (thrown forward at 60 m/s: push at 0x402975) and the
# Glibberkugel (+-80 m/s: its world velocity at 0x402476) were made for 150 cc. (Since 1.14 the
# Wurfloch takes the thrower's speed instead, see HOLE_THROW.) At every race start
# item_factor sets ITEM_K = the top speed of the class / of 150 cc (tune_top, player 1's character),
# clamped to ITEM_K_MAX; 0 up to 150 cc and when it is not above 1: the hooks then change nothing.
# All three items get the same factor (user 2026-12-05, after tries with half the extra speed: "still
# full until factor 2, but also cap at factor 2" for the rocket, then "use the same factors for hole
# and ball too").
# The rocket's arm delay (2 s, set at 0x457982) is divided by ITEM_K, so it arms after the same 140 m.
ITEM_K = CLK + 0x14
assert ITEM_K + 4 <= CH_DATA
# The details page of "Items" (PAGE_ITEMX): the item whose strengths it shows (0..7, ITEMX_ALL "Alle
# Items"), set by the grid's button "Stärken" (runtime only; behind INPUT_SYNC at CLK + 18h)
ITEMX_SEL = CLK + 0x1C
assert ITEMX_SEL + 4 <= CH_DATA
ITEM_K_MAX = 2.0
ITEM_ROCKET_HOOK, ITEM_ROCKET_ORIG, ITEM_ROCKET_BACK = 0x00457CF4, "8B 4E 78 8B 44 24 60", 0x00457CFB
ITEM_ARM_HOOK, ITEM_ARM_ORIG, ITEM_ARM_BACK = 0x00457982, "8B 48 2C 89 8E 80 00 00 00", 0x0045798B
# The Wurfloch (1.14): thrown forward it flies with the thrower's velocity plus (HOLE_THROW, 10, 0)
# in the kart's frame (user 2026-12-12: "the hole should rather have my current speed + some
# constant"; after 60 and 40 in 250 cc: "still too fast. use the unit/s value that is the Loch's
# speed - 150 cc max. speed of the original game", and "throwing backward should be as it's in
# original, throwing right behind myself"). The game threw it forward at a fixed (60, 10, 0) and
# dropped it behind at (0, -10, 0), whatever the speed. The patch writes HOLE_THROW into the forward
# push (HOLE_THROW_SITE); hole_vel adds the car's world velocity (car+2B4h) to the rotated vector
# before the hole's vfunc +40h takes it, but only when its y is not negative: the drop (y -10)
# stays the game's.
# HOLE_FWD_K scales the forward push (user 2026-12-13: "Loch etwas schneller/weiter fliegen, also nur
# bei nach vorne, mach mal doppelt so schnell/weit wie jetzt, muss noch feinjustiert werden"). The
# flight time stays (the up push 10 and the gravity decide it: 0.57 s on the flat), so the hole lands
# HOLE_FWD_K times as far ahead of the kart, about 0.6 units per unit/s of push: 6 units ahead at
# HOLE_FWD_K 1 (push 9.5), 12 at 2 (push 19), in every class (measured 2026-12-13, hole_throw.py).
# The drop behind does not change.
HOLE_GAME, HOLE_TOP_150 = 60.0, 50.5   # the game's forward throw; the top speed of 150 cc on the flat (measured)
HOLE_FWD_K = 2.0                       # the forward push in units of (HOLE_GAME - HOLE_TOP_150); 1.0 = the first 1.14 builds
HOLE_THROW = (HOLE_GAME - HOLE_TOP_150) * HOLE_FWD_K
HOLE_THROW_SITE, HOLE_THROW_ORIG = 0x00402975, "68 00 00 70 42"     # push 60.0 (x of the forward throw)
HOLE_VEL_HOOK, HOLE_VEL_ORIG, HOLE_VEL_BACK = 0x00402996, "8B CD 50 FF 53 40", 0x0040299C
ITEM_BALL_HOOK, ITEM_BALL_ORIG, ITEM_BALL_BACK = 0x00402476, "8B 4C 24 38 50 FF 55 40", 0x0040247E
# A Glibberkugel needs a free slot in the physics world's table of bodies (the world at [[PHYS_MANAGER]+4],
# its table at +0: the slot bits at BODY_TAB_BITS, the slots BODY_TAB_MAX). Each kart
# and each prop of the track takes one (5 to 34 props, Fabrik the most), each flying ball one. When none
# is free, the insert 0x4D23B0 fails, the ball's body keeps world 0 and the game adds it anyway: C0000005
# at 0x4D31F7 (many balls at once with 50 karts, #16 / #43). ball_room counts the free slots: none, no
# ball is made; BALL_RESERVE or fewer, the oldest live ball (the first GlibberBall in the world's element
# vector, ELEMENTS +4 / +8, that is armed and not ending yet) gets BALL_GONE_AGE as its age (+48h), so its
# next update ends it the game's way, as at its life's end (GS+44h: sparks, "PGB_fail", delete, +44h = 0;
# that path returns before the hit test). Its slot is free once the world update deletes it.
# Both "create glibber ball" messages of fn 0x4022C0 (edi = the world) reach it: the front one's
# `je BALL_MAKE` (BALL_FRONT_JE, a short jump) goes to BALL_ROOM_HOOK, which repeats the rear one's compare.
# The table's size: 0x43EB00's slot count (BODY_SLOTS_SITE, 100 in the game; the table has 4 more).
BALL_FRONT_JE, BALL_FRONT_ORIG = 0x00402338, "74 19"        # je 0x402353
BALL_ROOM_HOOK, BALL_ROOM_ORIG = 0x0040234B, "3B D8 0F 85 2B 01 00 00"     # cmp ebx,eax; jne 0x40247E
BALL_MAKE, BALL_NONE = 0x00402353, 0x0040247E               # the ball's creation; the next message
BODY_TAB_MAX, BODY_TAB_BITS = 0x44, 0x58
BALL_RESERVE = 8
BALL_VTABLE, BALL_AGE, BALL_GONE_AGE = 0x0059B2BC, 0x48, 1e9
RIGID_VTABLE = 0x0059B4E4           # RigidBodyElement: a movable thing of the track (boxes, barrels); +10h its place, from the body each frame
ELEMENTS = 0x44                                             # the world's element vector (begin +4, end +8)
BODY_SLOTS_SITE, BODY_SLOTS = 0x00468EA6, 127               # push 64h -> push 7Fh (imm8)
assert 0 < BALL_RESERVE < 0x80 and BODY_SLOTS < 0x80
PU_CREATE_CALLS = ((0x00402301, PU_MISSILE), (0x0040235E, PU_BALL), (0x004024A2, PU_FAKE),
                   (0x004025E8, PU_XFIELD), (0x00402880, PU_HOLE))      # fn 0x4022C0: new element (esi = the car)
OBJ_CREATE = 0x0040E7D0
# The page "Items" in the race (issue #43, payload/items.py; .claude/notes/mhk2-items.md). Respawn:
# box_take stores km_respawn in place of GameSettings +24h. The variants (VAR_MAX): the draw (ITEM_DRAW_STORE,
# the store of the drawn item into car+270h; ecx = the car) draws one by the chances in km_var into a byte
# per kart (km_spec, by car+304h; 0 "Normal"); ActivatePowerUp (ITEM_ACTIVATE, ecx = the car) moves it to
# km_spact and km_vact and clears it. Every element of the five placed or flying items is ITEM_GROW bytes longer
# (the allocators' sizes, ITEM_ALLOCS): at its old size its variant (a dword; pu_create
# writes it from km_spact of the car that fired), behind it that car (ITEM_OWNER), then a birth
# time for #43 point 4 (ITEM_BIRTH, see LIFE_HOOKS). The readers: the hit reach (item_len_* plus SPEC_LEN: the
# item's part of the reach x its size, but not for the car that fired it: the game keeps an item
# away from its own kart only by the distance it drops or fires it at, within the stock reach),
# and the calls of GameSettings (GS_GET) that read a strength
# (SPEC_GS_CALLS: a copy of the [PowerUpInfo] block per variant, km_gsv): the rocket's life and search,
# the Wurfloch's look, Blaulicht, Schutzschild and Turbodose and the shield's grow-in.
# In the comments and names here a "special" item is one of any variant but "Normal".
GS_GET = 0x0040B7B0
GS_ITEMS_FIRST, GS_ITEMS_END = 0x24, 0x70          # GameSettings: the block [PowerUpInfo]
ITEM_DRAW_STORE, ITEM_DRAW_STORE_ORIG = 0x00437CDA, "89 81 70 02 00 00"
ITEM_ACTIVATE, ITEM_ACTIVATE_ORIG, ITEM_ACTIVATE_BACK = 0x0042D320, "56 57 8B F1 E8 87 FB FF FF", 0x0042D329
ITEM_ACTIVATE_CALL = 0x0042CEB0                     # the call inside those bytes
# "Anzahl" of a variant (user 2026-12-29): km_more counts the uses that are left (item_got, item_act). The two places in Car::Update: the
# read of the key "use the item" (its controller +22h; fire_key: up once between two uses) and the store that takes the item
# after ActivatePowerUp (item_gone: only when none is left). A computer kart waits AI_NEXT s (from, up to) before each further use.
ITEM_KEY_SITE, ITEM_KEY_ORIG = 0x00433113, "8A 48 22 84 C9"
ITEM_TAKE_SITE, ITEM_TAKE_ORIG = 0x00433129, "89 AE 70 02 00 00"
MORE_USED = 0x80
AI_NEXT = (2.0, 4.0)
ITEM_GROW = 12                                      # the variant, the owner, the birth time
ITEM_OWNER = 4                                      # the owner: behind the variant
ITEM_ALLOCS = ((0x00458216, "68 8C 00 00 00", PU_MISSILE, 0x8C), (0x00457756, "6A 5C", PU_BALL, 0x5C),
               (0x00455BB6, "6A 6C", PU_HOLE, 0x6C), (0x00456786, "6A 54", PU_FAKE, 0x54),
               (0x0045C776, "6A 50", PU_XFIELD, 0x50))
ITEM_FACTOR = {kind: size for _, _, kind, size in ITEM_ALLOCS}   # where an element's variant is
# The look of a larger Fakebox, X-Feld and Glibberkugel, km_look of its variant (the user, 2026-12-14: "make the
# special Fakebox, X-Feld etc look bigger too"). Each element has its own model (the ctor clones
# the kind's model with its copy ctor 0x476880, which copies the scale), and the model's update
# (vfunc +30h, fn 0x475F30) builds its root frame from the position and rotation every frame and
# then scales it by the model's vector +2Ch (RwFrameScale, preconcat). So spec_mark multiplies
# that vector once, when the element is made. The Wurfloch grows through GS+60h (spec_gs_hole).
ITEM_MODEL = {PU_MISSILE: 0x48, PU_FAKE: 0x48, PU_XFIELD: 0x48, PU_BALL: 0x4C}     # element -> its model
MODEL_SCALE = 0x2C                                                # model: its scale (3 floats)
# The Glibberkugel's body is a sphere of radius BALL_RADIUS (0x469A40(0.5, 5) in its ctor) on the road, and its
# model is drawn at the body's centre (the update copies it at BALL_POS_SITE, vfunc +18h: model+10h). A ball of
# Größe s was drawn s x as large around that centre: half in the road above 100 % (the user 2026-12-20, Insel:
# "steckt sie halb in der strecke drin"), above it below. ball_y lifts the drawn ball by (scale - 1) x
# BALL_RADIUS (the model's x scale, 1.0 at 100 %); its hit stays at the body's centre.
# Below 100 % the body shrinks with the look instead (the user 2026-12-20, video 7:33: "the small glibberball is
# touched by me, but I'm not burnt"): a ball of 25 % has a reach of 0.92, but the kart's body met the sphere of 0.5
# at 1.14 and pushed it ahead. ball_y sets the sphere's radius (its geometry +BALL_GEOM_RADIUS, reached through
# the ball's +BALL_BODY: body -> [0] -> [+4] -> [0]) to BALL_RADIUS x the scale, so the kart meets it at 0.64 +
# 0.5 s, inside the reach 0.79 + 0.51 s, as in the game at 100 %. At 0 % (no look, no hit) the ball leaves on its next
# update (BALL_GONE_AGE, as ball_room's), its sphere BALL_R_MIN until then: no invisible ball in the way.
BALL_POS_SITE, BALL_POS_ORIG = 0x004573A4, "8B 4E 4C 8B 11 53 FF 52 18"   # mov ecx,[esi+4Ch]; mov edx,[ecx]; push ebx; call [edx+18h]
BALL_RADIUS = 0.5
BALL_BODY, BALL_GEOM_RADIUS, BALL_R_MIN = 0x50, 0x4C, 0.01
MODEL_POS = 0x10
assert all(size + ITEM_GROW < 0x80 or kind == PU_MISSILE for _, _, kind, size in ITEM_ALLOCS)
# "Liegezeit" (#43 point 4): a placed Wurfloch, Fakebox or X-Feld goes away once it is km_life seconds
# old (0: "Nie", the game's: it stays until a kart drives into it). pu_create writes the race clock
# (CarManager +20h; it stands while the game is paused) into the element's third dword (ITEM_BIRTH);
# a jump on the first bytes of each kind's update (LIFE_HOOKS: the vfunc +30h, ecx = the element,
# [esp+4] = dt) compares the age while the element is armed (+44h, ITEM_ARMED): the Fakebox and the
# X-Feld post "delete game element" (STR_DELETE_ELEMENT) and clear +44h, as their own hit does
# (0x4563E0, 0x45C4AF); the Wurfloch closes the game's way: +44h = 0 and its close timer +48h =
# LIFE_HOLE_CLOSE, the last part of the 2 s it closes after a hit (the sound, the shrink, then its
# own delete). The element's PU_TAB entry goes (pu_box reads a Fakebox of player 1 there).
ITEM_BIRTH = 8                                      # behind the variant and the owner
ITEM_ARMED = 0x44
HOLE_CLOSE = 0x48
LIFE_HOLE_CLOSE = 0.25
STR_DELETE_ELEMENT = 0x00596748                     # "delete game element"
MSG_ID = 0x00465380                                 # (ecx = MSG_NAME(), the name) -> the message's id
LIFE_HOOKS = ((PU_HOLE, 0x004555B0, (("83 EC 34", "sub         esp,34h"), ("56", "push        esi"),
                                     ("8B F1", "mov         esi,ecx")), 0x004555B6),
              (PU_FAKE, 0x00456220, (("83 EC 24", "sub         esp,24h"), ("57", "push        edi"),
                                     ("8B F9", "mov         edi,ecx")), 0x00456226),
              (PU_XFIELD, 0x0045C320, (("83 EC 18", "sub         esp,18h"), ("53", "push        ebx"),
                                       ("8B D9", "mov         ebx,ecx")), 0x0045C326))
assert all(va + sum(len(bytes.fromhex(h)) for h, _ in orig) == back for _, va, orig, back in LIFE_HOOKS)
assert ITEM_OWNER + 4 == ITEM_BIRTH and ITEM_BIRTH + 4 == ITEM_GROW
# (call site of GS_GET, the routine, what) with esi = the car or the element
SPEC_GS_CALLS = ((0x0042D3B3, "spec_gs_car2", "Blaulicht: its time (GS+48h)"),
                 (0x00433863, "spec_gs_car2", "Blaulicht: the acceleration (GS+4Ch)"),
                 (0x00433874, "spec_gs_car2", "Blaulicht: the top speed (GS+50h)"),
                 (0x00433464, "spec_gs_car7", "Turbodose: the acceleration (GS+68h)"),
                 (0x00433475, "spec_gs_car7", "Turbodose: the top speed (GS+6Ch)"),
                 (0x0042D404, "spec_gs_car3", "Schutzschild: its time (GS+54h)"),
                 (0x0042D4BA, "spec_gs_car7", "Turbodose: its time (GS+64h)"),
                 (0x004335FD, "spec_gs_car3", "Schutzschild: the grow-in, the time since its start (GS+54h)"),
                 (0x0045796B, "spec_gs_rocket", "Lenkrakete: its speed (GS+28h)"),
                 (0x00457E88, "spec_gs_rocket", "Lenkrakete: its speed once it has a target (GS+3Ch)"),
                 (0x0045798B, "spec_gs_rocket", "Lenkrakete: its life (GS+30h)"),
                 (0x00457BF6, "spec_gs_rocket", "Lenkrakete: its search for a target ahead (GS+34h)"),
                 (0x004556C0, "spec_gs_hole", "Wurfloch: its size while it closes (GS+60h)"),
                 (0x00455840, "spec_gs_hole", "Wurfloch: its size grows (GS+60h)"),
                 (0x00455862, "spec_gs_hole", "Wurfloch: its size grows (GS+60h)"),
                 (0x00455874, "spec_gs_hole", "Wurfloch: its full size (GS+60h)"))
# The hit reach of the four items with a "Größe" (KITEM_LEN_SITES): the element's register, the
# hit car's register and the item's part of the reach (the game's constants 1.3, 1.0, 2.0, 1.6)
SPEC_LEN = {PU_BALL: ("esi", "edi", 1.3), PU_FAKE: ("edi", "esi", 1.0), PU_XFIELD: ("ebx", "esi", 2.0),
            PU_HOLE: ("esi", "edi", 1.6)}
# The kart's part of those reaches: about the chassis box's half length 0.625 and width 0.555.
KITEM_KART = 0.6
# The owner and its special item (#43, the user 2026-12-14: "maybe the position to put it must be
# changed that I'm not hit immediately by putting my own item"): a special element cannot hit the
# kart that fired it in its first OWNER_GRACE s (spec_len: the distance + OWNER_FAR), after that
# it hits it with the special reach like every kart; a normal element keeps the game's rule (its
# owner with the game's reach, kept away only by the distance it is put at). And a special item
# that is put behind goes SPEC_DROP farther back (in place of the push of the x of its offset in
# the drop code fn 0x4022C0, esi = the car; the kart's x is its forward axis): out of its special
# reach when the kart stands, and the camera (about 5 behind) not inside it. A large one goes farther
# still, its reach + HOLE_DROP_GAP, and every item CUBE_KART x (s - 1) farther behind a kart of size s
# above 1, which is hit from that much farther (model.drop_distance).
OWNER_GRACE, OWNER_FAR = 1.5, 10000.0
# A normal Glibberkugel or Wurfloch thrown with "Reichweite" below 100 % (these factors below 1) gets the
# grace too: it is slower than the kart, which drove into its own ball 0.05 s after the throw (2026-12-20).
ITEM_SPEED = (PU_BALL, PU_HOLE)
SPEC_DROP = ((0x004023CD, PU_BALL, -3.0, -8.0),        # Glibberkugel rear
             (0x004024BE, PU_FAKE, -2.0, -7.0),        # Fakebox
             (0x00402607, PU_XFIELD, -3.0, -8.0),      # X-Feld
             (0x004028C6, PU_HOLE, -3.0, -10.0))       # Wurfloch rear: at least these, see HOLE_DROP_GAP
# A Glibberkugel thrown forward starts BALL_AHEAD before the kart, inside its own reach for a kart of 400 %, which it hit at once:
# above SIZE_FINE percent it starts CUBE_KART x the rest of the size farther on (ball_ahead, model.ball_ahead).
BALL_AHEAD_SITE, BALL_AHEAD = 0x004023D4, 3.0          # "push 40400000h"
# The Wurfloch's reach (#43, the user 2026-12-14: "as soon as the center of my kart touches it, I'd
# fall into it in normal physics. so it should be here too"): its look is the texture hole.bmp
# (alpha hole_alpha.bmp, 128 px, a disc of radius 60..62 px) projected onto the road from above by
# the ProjectedTexture of hole+60h (vtable 0x59EA2C; draw 0x47A600, texture matrix at 0x47A40F:
# x and z times -0.5 / its +54h, + 0.5, so the texture spans its +54h on each side). Its +54h is
# the hole's size (hole+5Ch: GS+60h 2.5, x "Größe" of its variant by the copy of GameSettings),
# so the black disc has a radius of HOLE_RADIUS x the size, flat on the road. (The sphere of
# blackhole.dff, radius 0.45, is the other model +64h, scale 1, in its middle.) spec_len4 zeroes the
# height of the vector kart - hole and compares its length with that radius, in place of the
# game's 1.6 in 3D and of km_lenx. So a kart falls once its centre is over the disc,
# also while the hole grows.
HOLE_SIZE, HOLE_RADIUS = 0x5C, 0.95
# What the Wurfloch draws (the user 2026-12-20, "loch nicht mehr gross genug gerendert?"): the
# ProjectedTexture collects the track's triangles once in a box of +-PT_BOX (10, its ctor 0x47A860)
# around it, PT_DEPTH (50) longer along its axis, and paints the texture over those triangles only.
# Enough for the game's size 2.5, but a special one of "Groesse" 400 % has the size 30: only the
# triangles near its middle turned black, while the whole disc swallowed the karts. hole_box (the
# store of the growing size, HOLE_GROW) sets the box to the size + HOLE_HIGH in every direction, no
# longer along the axis, so it holds everything the hole can hit and nothing far above or below.
# The triangle callback 0x479F20 drops the faces that look away from the axis (their normal x the
# axis > 0), but a wall (0) inside the disc was painted from top to bottom: hole_face drops those
# steeper than HOLE_STEEP too, for a texture that keeps its triangles (PT_KEEP: the Wurfloch; the
# karts' shadows do not).
# And it drops the triangles that lie higher than the hole (the depth of all three corners < 0):
# hole_above keeps them, so the disc goes uphill too.
# The height: spec_len4 hits a kart only within HOLE_HIGH + HOLE_SLOPE x its flat distance above or
# below the hole (the game's 1.6 at the middle; farther out a slope of about 27 degrees), and
# hole_face drops the triangles with no corner in there. So a hole on a bridge does not take the
# karts far below it, nor one on the road those that jump over it.
HOLE_HIGH, HOLE_SLOPE = 1.6, 0.5
HOLE_STEEP = 0.35                                   # the part of the normal along the axis: about 70 degrees
PT_POS, PT_KEEP, PT_DEPTH, PT_BOX, PT_SIZE = 0x10, 0x30, 0x4C, 0x50, 0x54
HOLE_GROW, HOLE_GROW_ORIG = 0x00455882, "8B 46 5C 89 42 54"     # mov eax,[esi+5Ch] ; mov [edx+54h],eax
HOLE_FACE, HOLE_FACE_ORIG = 0x00479F52, "DF E0 F6 C4 41"        # fnstsw ax ; test ah,41h (then je: drop the face)
HOLE_ABOVE, HOLE_ABOVE_ORIG = 0x00479FE6, "DF E0 F6 C4 05"      # fnstsw ax ; test ah,5 (then jnp: all three above)
RPC_VERTS = 0x1C                                    # RpCollisionTriangle: the pointers to its three corners
HOLE_FACE_CTX = 0x58                                # the callback's data (edi): the ProjectedTexture
# A Wurfloch dropped behind lands at least its radius + HOLE_DROP_GAP back (hole_drop, in place of
# SPEC_DROP's fixed x): with "Größe" 200 % a normal one (radius 4.75) at the game's 3 swallowed
# its own kart at once (a normal item has no grace).
HOLE_DROP_GAP = 0.6                                  # about the kart's half length; the normal hole keeps the game's 3
SPEC_LEN_SITES = {PU_BALL: 0x00457466, PU_FAKE: 0x00456357, PU_XFIELD: 0x0045C409, PU_HOLE: 0x00455946}
# #43 point 3, the strengths per item (payload/items.py). "Treffer": the five stores of the hit time
# into car+268h (car message handler, esi = car+2Ch; the 10 bytes "mov dword ptr [esi+23Ch],<float>")
# call hit_t<kind>, which stores km_hit[kind] (items_on). Only the X-Feld's hit ends with that time
# (then the game sets the kart back on the track). A hit by the other four ends with its animation
# (HIT_ANIM: 24 for Lenkrakete, Glibberkugel, Fakebox: a flight of about 0.5 s, then the burned driver
# in the kart on the road; 15 for the Wurfloch: the driver and the kart drop, nothing is left to see
# from 1.22 s on), then the kart is set back too, 1.6 units above the road; a time car+268h that still
# runs then holds it up there (1.14-pre85 and before: "we fly the additional time in the air"). So
# their km_hit is the game's, shorter below 100 % and never longer, and "Treffer" changes the
# animation: km_hitadd[kind] = f - 1, which hit_t<kind> gives the hit kart (km_hitleft, in lengths of
# the animation; 0: the game's animation), read by the two steps of these animations (SPIN_STEP,
# HOLE_STEP: calls of ANIM_STEP, thiscall (dt), al = 1 at the end). The length is the character's
# own (HIT_ANIM_LEN), so every kart is stopped f x as long as in the game:
# spin_step  above 100 %: from SPIN_BURNED on (the kart sits on the road) the animation runs slower,
#            just so much that the rest takes the added time too; below: it ends that much earlier.
# hole_step  above: it stays at its end, with nothing to see, for the added time; below: it runs faster.
# An X-Feld's brake sets the byte CAR_XFIELD; while it is set the time car+268h ends every hit, so in the
# game a Fakebox during the brake stops the kart for 1 s, not 3. Away from 100 % hit_t<kind> and fall_t clear
# it, and an X-Feld that hits during such a hit or fall does not set it (xfield_flag at XFIELD_FLAG_SITE).
# The contact with a surface of kind 4 (collision_border, such as the plane under the whole of Sumpf) sets a kart back
# at once, also in the middle of a drop: about 1 of 10 falls of 5 s on Sumpf ended early (a longer
# drop has more time to touch it). While a longer drop runs, or one with a hit in it (FALL_HIT), border_drop (BORDER_SITE) leaves the end to it.
# The game's own drop off the track (FALL_STORE, animation 15 too) sets km_hitleft (fall_t).
# An item that hits a kart during its fall (user, 2026-12-21: "Longer time wins"): the kart is set back at the later of
# the two ends. In the game that is always the hit's (a hit takes longer than a fall), so with the fall and "Treffer" of
# every item of the race at 100 % (FALL_GAME, fall_t) nothing changes. Else (FALL_OWN) hit_t<kind> only makes the running fall
# longer (hit_fall: km_hitleft; the model: model.fall_hit), takes the held item as the game's hit does and leaves the
# handler at HIT_FALL_ENDS: no animation, sound or particles of its own, the kart stays out of sight. (A 100 % item of a race with
# others counts too: after the game's hit the kart is no longer in the fall's animation, and a weaker second hit would end it early.)
# The other order (user, 2026-12-21: "Yes, same rule"): a kart that falls while a hit holds it. The game's fall replaces the hit's
# animation or brake, so in a race of FALL_OWN fall_t takes what is left of it (hit_rest) and lets the drop end at the later
# end (model.hit_then_fall). The border (kind 4) set such a kart back at once: there it falls until the hit is over.
# During both animations the car update zeroes the kart's velocities in every frame, so a kart hit in a
# jump hangs there for the whole hit. While km_hitleft > 0 in animation 24 hold_y keeps a downward
# velocity (HOLD_Y_SITES: the write of y = 0), so it falls to the road.
# The game reads [PowerUpInfo] of karts.txt anew while a race loads, after kart 0's race start
# (items_on): the end of that reader (fn 0x417A90, `pop edi; pop esi; ret 8`) applies the factors
# again (items_gs_read -> items_fx), so the last write of a race is always the patch's.
# The read also runs while the singleton is built (GS_SINGLETON still 0): then nothing.
GS_READ_END, GS_READ_END_ORIG = 0x00417BE0, "5F 5E C2 08 00"
GS_SINGLETON = 0x005E8588
ITEM_HIT_SITES = ((0x00431161, PU_FAKE, 1.0), (0x00431391, PU_MISSILE, 1.0), (0x004315B5, PU_BALL, 1.0),
                  (0x004316E9, PU_XFIELD, 2.0), (0x0043181A, PU_HOLE, 1.0))
ITEM_HIT_STORE = "C7 86 3C 02 00 00"
# km_fall: a fall with the game's times, one of a race with others, one of these with a hit in it, and (from border_drop to
# fall_t) the border of the track in place of a surface to fall into
# FALL_KEY the reset key (key_fall to fall_t)
FALL_GAME, FALL_OWN, FALL_HIT, FALL_BORDER, FALL_KEY = 1, 2, 3, 4, 5
# The reset key of a player (the only sender of "respawn car", 0x43B016): esi+10h = the car or 0, ebx = 0. With a wait
# (ROW_KEY) key_reset lets the kart drop as in water instead (key_fall); the game refuses the message in the animations
# KEY_BUSY's first four, a kart that was just set back (20) blinks. A key held on from a drop it began does not begin the next
# one: it counts as held while the game reads it again within KEY_HELD_S (km_key).
KEY_SITE, KEY_ORIG, KEY_SEND, KEY_DONE = 0x0043B007, "8B 46 10 3B C3", 0x0043B00C, 0x0043B035
KEY_BUSY, KEY_HELD_S = (0x0F, 0x0A, 0x0B, 0x18, 0x14), 0.15
SND_ON, SND_NAMES, SND_FIND, SND_DROP = 0x005C3E30, 0x00401390, 0x00488CA0, 0x00595A20      # "CAL_drop"
# where the car's message handler goes on behind a hit (the test of the next message, for the last one the end)
HIT_FALL_ENDS = {PU_FAKE: 0x004312C5, PU_MISSILE: 0x004314E9, PU_BALL: 0x0043169A, PU_XFIELD: 0x00431755, PU_HOLE: 0x004318AB}
CAR_POWER_END = 0x0042CEB0          # thiscall: ends the running power-up; then the hit clears the item (CAR_HIT_ITEM: -1, -1, 0)
CAR_HIT_ITEM = 0x270
ITEM_SPINNERS = (PU_MISSILE, PU_BALL, PU_FAKE)
HIT_ANIM = {PU_MISSILE: 24, PU_BALL: 24, PU_FAKE: 24, PU_HOLE: 15}
# the lengths in s per character (0 Moorhuhn .. 6; measured: [[[model+9Ch]+8 x animation]+0Ch]); 15
# runs HOLE_ANIM_RATE x as fast
HIT_ANIM_LEN = {24: (3.0, 3.0, 2.8, 2.8, 1.8, 2.0, 2.8), 15: (1.6, 1.6, 1.4, 1.6, 1.8, 1.6, 1.4)}
HOLE_ANIM_RATE = 1.25
HIT_XFIELD_S = 2.0              # the X-Feld's brake (car+268h), for every character


def hit_time(kind, char):
    """How long a hit by item kind lasts in the game for a character, in s until the kart is set back on
    the track: the length of its animation, for the X-Feld the time of its brake."""
    if kind not in HIT_ANIM:
        return HIT_XFIELD_S
    return HIT_ANIM_LEN[HIT_ANIM[kind]][char] / (HOLE_ANIM_RATE if kind == PU_HOLE else 1.0)


def hit_range(kinds):
    """The shortest and the longest hit_time of these items over the characters, in hundredths of a
    second (the explanations of "Treffer")."""
    times = [round(100 * hit_time(kind, char)) for kind in kinds for char in range(CHARS)]
    return min(times), max(times)


SPIN_BURNED = 1.0
# The Wurfloch's hit sound (PBH_hit, played at the hit at 0x43186B, edi = the sound instance): its sample
# (sfx\pu\pbh_hit.wav, 64107 samples at 22050 Hz) is silent for its first HOLE_SND_SILENT s, so at the game's
# hit of 1.28 s it sounds while the kart falls. With "Treffer" below 100 % the hole's animation is shorter
# (f x its length) and the kart was set back before the sound began (the user 2026-12-20: "sound loch zu
# spät"). hole_snd notes the instance and the part of the sample to skip, HOLE_SND_SILENT x (1 - f) / its
# length; when the sound engine gives the instance its voice and plays it (0x489540, at SND_VOICE_SITE: esi =
# the instance, [+SND_VOICE] the voice, [voice+VOICE_DSB] its IDirectSoundBuffer, played from 0 by 0x484620;
# only when the sound's volume is above 0),
# snd_skip sets the buffer's position there: the sound then starts at f x 0.78 s, while the kart falls.
# At 100 % and above nothing changes.
HOLE_SND_SITE, HOLE_SND_ORIG = 0x0043186B, "8B 17 8B CF FF 52 28"   # mov edx,[edi] ; mov ecx,edi ; call [edx+28h]
# (0x48959C would be the shorter site, but 0x4895A0 inside it is a jump target)
SND_VOICE_SITE, SND_VOICE_ORIG = 0x00489594, "8B 4E 38 8B 01 FF 50 04"  # mov ecx,[esi+38h] ; mov eax,[ecx] ; call [eax+4]
SND_VOICE, VOICE_DSB = 0x38, 0x40
DSB_GETCAPS, DSB_SETPOS, DSBCAPS_SIZE, DSBCAPS_BYTES = 0x0C, 0x34, 0x14, 0x08
HOLE_SND_SILENT, HOLE_SND_LEN = 17262 / 22050, 64107 / 22050
HOLE_SND_LATE = 0.5                 # the voice must come within this time of the hit (s of the race clock)
ANIM_STEP, SPIN_STEP, HOLE_STEP = 0x0042C120, 0x0042E1B1, 0x0042E0EC
FALL_STORE, FALL_STORE_ORIG = 0x00431B97, "C7 86 68 02 00 00 00 00 80 3F"
HOLD_Y_SITES, HOLD_Y_ORIG = (0x00431C95, 0x00431E38), "89 50 04 C7 44 24 34 00 00 00 00"
CAR_ANIM_T, CAR_INDEX, CAR_XFIELD = 0x2A0, 0x304, 0x26C
BORDER_SITE, BORDER_ORIG = 0x00431B43, "C7 81 BC 02 00 00 00 00 00 00"
XFIELD_FLAG_SITE, XFIELD_FLAG_ORIG = 0x004316F3, "C6 86 40 02 00 00 01"
PU_BLUE, PU_SHIELD, PU_TURBO = 2, 3, 7
# At every race start items_on writes, per entry of ITEM_FX, a value from the factor f of a cell of
# the grid (the cell / the game's value, % or seconds, while "Pro Item" counts, else 1.0): FX_GS_MUL GameSettings + target = the
# game's value (km_gs0) x f; FX_GS_PUSH: 1 + (the game's value - 1) x f ("Schub": the part above 1);
# FX_KM: the float km_<name>[item] = a x f + b; FX_KM_MIN: the same with f at most 1; FX_KM_LEN: ITEM_NEVER at
# f = 0 (an item of no size hits nobody).
FX_GS_MUL, FX_GS_PUSH, FX_KM, FX_KM_MIN, FX_KM_LEN = range(5)
# The reach of the items with a "Größe" (2026-12-20): only the drawn half of the item ITEM_HALF grows, as its
# look does; the rest of the game's 1.0, 2.0 and 1.3 (0.6 to 0.8, about the kart's half length) stays.
# Before, all of it grew, and a special Fakebox of 400 % (drawn 4.2 to each side) hit from 12 away.
# (The Wurfloch's are not read: spec_len4 takes its disc.)
ITEM_HALF = {PU_MISSILE: 1.94, PU_BALL: 0.51, PU_FAKE: 0.35, PU_XFIELD: 1.38, PU_HOLE: 1.0}
# The Lenkrakete (user 2026-12-24): "Reichweite" is its size too, "Tempo" its speed. Its model missile.dff (at the scale
# 0.5) has its nose ITEM_HALF ahead of its middle, a body of the radius ROCKET_RADIUS and fins of 1.27. The game flies it to a
# point on the road beside its target; within 1 of that it ends, and the kart is hit when it is within ROCKET_REACH then.
# - rocket_hit: that reach + ITEM_HALF x (s - 1), so the nose of a larger one is as deep in the kart as the game's. For a smaller
#   one it goes down to the kart's own half ROCKET_KART (at 1.94 x s a rocket of 25 % could not hit any more).
# - rocket_aim: a larger one ends as soon as the kart is in its reach, a smaller one within 0.5 of its point.
# - rocket_step: the update in shorter steps for a faster or a smaller rocket, or it would jump over its point (at 1200 % it
#   flies 18 to 36 units per frame): no step longer than ROCKET_STEP, for a smaller one ROCKET_STEP_SMALL.
# - rocket_y: a larger one is drawn higher, its body as far above the road as the game's.
# - item_arm: it takes a target after the same 140 units of flight at every speed.
# - rocket_floor: it is never slower than the karts (user 2026-12-28: "langsamere raketen sind langsamer als die karts
#   selbst, das macht keinen sinn"): at least the top speed of the fastest kart of the race, and its thrower's speed at the
#   throw. rocket_lock (ROCKET_LOCK_SITE): with a target not slower than before. Its life stays what "Reichweite" says.
# - rocket_owner: but it takes its own thrower not before the game's 2 s, or a leader's own rocket would be back at once.
# Nothing of this changes anything at 100 % (above 150 cc only rocket_floor, for karts or a thrower faster than the missile).
ROCKET_REACH, ROCKET_KART, ROCKET_RADIUS = 2.0, 0.64, 0.6
ROCKET_SMALL = (ROCKET_REACH - ROCKET_KART) / ITEM_HALF[PU_MISSILE]
ROCKET_STEP, ROCKET_STEP_SMALL, ROCKET_STEPS_MAX = 1.5, 0.75, 100
ROCKET_LOCK_SITE, ROCKET_LOCK_ORIG = 0x00457E8D, "8B 50 3C 89 56 78"     # mov edx,[eax+3Ch]; mov [esi+78h],edx
ROCKET_UPDATE, ROCKET_UPDATE_ORIG, ROCKET_UPDATE_BACK = 0x00457B30, "83 EC 4C 56 8B F1", 0x00457B36
ROCKET_POS_SITE, ROCKET_POS_ORIG = 0x00457D2D, "8B 4E 48 8B 01 55 FF 50 18"     # mov ecx,[esi+48h]; mov eax,[ecx]; push ebp; call [eax+18h]
ROCKET_AIM_SITE, ROCKET_HIT_SITE = 0x00457F06, 0x00457F43       # call VEC_LENGTH: to its point, to its target (KITEM_LEN_SITES)
GS_ROCKET_SPEED, GS_ROCKET_ARM, GS_ROCKET_LOCKED = 0x28, 0x2C, 0x3C
ROCKET_SPEED, ROCKET_SPEED_LOCKED = 70.0, 90.0      # what GameSettings has there (for the model)
ROCKET_HOLD = 0.2                                   # rocket_owner: longer than any frame
ITEM_NEVER = -1000.0
# The touch (the user 2026-12-20: "fakeitem etwas zu wenig reach"): the Fakebox is a cube that turns (its corner
# is 1.41 x its half side away) and the X-Feld a square, but a reach around their middle is a ball: a kart stood
# in the corner of a large box for seconds. cube_len gives the distance of the kart's middle to the drawn cube
# (half side ITEM_HALF x its size, turned by the element's rotation +ITEM_QUAT), and the kart is hit within
# CUBE_KART x its size of it: between its half length 0.64 and its corner 0.85. The game's own reach stays for an
# item of the game's size and a kart of 100 % (ITEM_CUBE: the kinds).
ITEM_CUBE, ITEM_QUAT, CUBE_KART = (PU_FAKE, PU_XFIELD), 0x1C, 0.8
QUAT_ROTATE = 0x0050AEE0                            # (ecx = quaternion x y z w; out, vector)
ITEM_CORNER = {PU_FAKE: 2 ** 0.5, PU_XFIELD: 1.0}   # how far it can reach towards its owner: the X-Feld lies straight behind
# A kart set back on the track (animation ANIM_BACK) takes no hit (message handler, 0x4310C9 ff.), but the element that
# touched it deleted itself all the same. spec_len<kind>: such a kart is OWNER_FAR away from a Wurfloch, Fakebox,
# X-Feld and Glibberkugel. And after the landing the three placed kinds spare it until it has touched none of
# them for BACK_GAP s (km_backt, race clock): set back into a large hole, it could never get out.
BACK_GAP = 0.1
ITEM_FX = (
    (FX_GS_MUL, 0x48, (ITEM_COL_DUR, PU_BLUE), 0.0, 0.0),        # Blaulicht: its time
    (FX_GS_MUL, 0x54, (ITEM_COL_DUR, PU_SHIELD), 0.0, 0.0),      # Schutzschild: its time (and the grow-in)
    (FX_GS_MUL, 0x64, (ITEM_COL_DUR, PU_TURBO), 0.0, 0.0),       # Turbodose: its time
    (FX_GS_PUSH, 0x4C, (ITEM_COL_PUSH, PU_BLUE), 0.0, 0.0),      # Blaulicht: accel factor
    (FX_GS_PUSH, 0x50, (ITEM_COL_PUSH, PU_BLUE), 0.0, 0.0),      # ... top speed factor
    (FX_GS_PUSH, 0x68, (ITEM_COL_PUSH, PU_TURBO), 0.0, 0.0),     # Turbodose: accel factor
    (FX_GS_PUSH, 0x6C, (ITEM_COL_PUSH, PU_TURBO), 0.0, 0.0),     # ... top speed factor
    (FX_GS_MUL, 0x30, (ITEM_COL_REACH, PU_MISSILE), 0.0, 0.0),   # Lenkrakete: its life
    (FX_GS_MUL, 0x34, (ITEM_COL_REACH, PU_MISSILE), 0.0, 0.0),   # ... its search ahead
    (FX_GS_MUL, GS_ROCKET_SPEED, (ITEM_COL_SPEED, PU_MISSILE), 0.0, 0.0),    # ... its speed
    (FX_GS_MUL, GS_ROCKET_LOCKED, (ITEM_COL_SPEED, PU_MISSILE), 0.0, 0.0),   # ... with a target
    (FX_KM_LEN, ("km_lenx", PU_MISSILE), (ITEM_COL_REACH, PU_MISSILE), ITEM_HALF[PU_MISSILE], -ITEM_HALF[PU_MISSILE]),
    (FX_KM, ("km_look", PU_MISSILE), (ITEM_COL_REACH, PU_MISSILE), 1.0, 0.0),
    (FX_GS_MUL, 0x60, (ITEM_COL_SIZE, PU_HOLE), 0.0, 0.0),       # Wurfloch: its look
    (FX_KM, ("km_throw", PU_BALL), (ITEM_COL_REACH, PU_BALL), 1.0, 0.0),
    (FX_KM, ("km_throw", PU_HOLE), (ITEM_COL_REACH, PU_HOLE), 1.0, 0.0),
) + tuple((FX_KM_MIN if kind in HIT_ANIM else FX_KM, ("km_hit", kind), (ITEM_COL_HIT, kind), t, 0.0)
          for _, kind, t in ITEM_HIT_SITES) \
  + tuple((FX_KM, ("km_hitadd", kind), (ITEM_COL_HIT, kind), 1.0, -1.0) for kind in sorted(HIT_ANIM)) \
  + tuple((FX_KM_LEN, ("km_lenx", kind), (ITEM_COL_SIZE, kind), ITEM_HALF[kind], -ITEM_HALF[kind]) for kind in sorted(SPEC_LEN)) \
  + tuple((FX_KM, ("km_look", kind), (ITEM_COL_SIZE, kind), 1.0, 0.0) for kind in (PU_BALL, PU_FAKE, PU_XFIELD))
assert all(cell in ITEM_CELLS for _, _, cell, _, _ in ITEM_FX)
assert {cell for _, _, cell, _, _ in ITEM_FX} == {cell for cell in ITEM_CELLS if cell[0] in ITEM_FACTOR_COLS}
# The HUD's item icon (Hud::Draw 0x418EF0, esi = the Hud, [Hud+4] = its player): the call of the
# sprite draw (cdecl: raster, screen rectangle x y w h, UV rectangle, colour R G B A flag) gets a
# gold tile behind it while the player holds a special item (glow_icon): the icon at ICON_SIZES
# times its size, ICON_LEFT of the growth to the left and up (the user 2026-12-14: "the HUD should
# show it somehow, e.g. larger"; about its middle it was cut by the screen's corner, and the texts
# start right of it), and behind it the white middle of the HUD's own texture trackline.png, tinted gold,
# a little larger than the grown icon, steady. (A gold copy of the icon itself came out dark: the
# colour multiplies the texture, and the icons are mostly dark.)
HUD_ICON_CALL, SPRITE_DRAW = 0x0041902F, 0x0047BB50
# The number at the icon ("Anzahl", from 2 on; hud_num): drawn behind the icon, when Hud::Draw has set the texts' font and scale (its frame:
# +1Ch the x scale, +10h the y scale). From the icon's black box: its right and bottom edge + NUM_AT, in units of 800 x 600.
HUD_NUM_CALL, HUD_NUM_ORIG = 0x0041907E, 0x00401710
NUM_AT = (-28.0, -29.0)
HUD_PLAYER, HUD_SHOWN = 0x04, 0x38                  # Hud: its player; the item shown per player (+4 each)
HUD_LINE_TEX, TEX_RASTER = 0xC0, 0x10               # Hud: the texture trackline.png (the minimap's line); a texture's raster
GLOW_UV = (0.4, 0.0, 0.2, 1.0)                      # its white middle (u, v, width, height): a plain white quad
# The icon's rectangle is 10, 10, 80, 80 in units of 800 x 600 (Hud::Draw: x W/800, y H/600), its
# black box GLOW_BOX of it (u0, v0, u1, v1; measured: 11.6..77.9, 19.3..86.4), the texts start at
# x 103.5 in the game (HUD_TEXT_X). Grown 1.5 x with ICON_LEFT 0.235 the box spans about 3..103 and 14..115.
GLOW_BOX = (0.02, 0.115, 0.85, 0.955)
GLOW_GROW = 0.035                                   # the tile: the box + 3.5 % of the grown icon (4 units) on each side
GLOW_RGB = (1.0, 0.8, 0.2)
GLOW_ALPHA = 0.9
GOLD_ALPHA = 0.2                                    # the same tile once more over the icon (the user 2026-12-18: "about 20% opacity")
# The marks of the variants (1.14, VAR_COLORS x VAR_SIZES): the tile and the layer in the variant's colour, none for
# "normal", and the icon at ICON_SIZES times its size; "Spezial" (gold, large) is the look of the special items above.
MARK_RGB = ((1.0, 1.0, 1.0), (0.2, 0.55, 1.0), GLOW_RGB)        # (the first is not drawn)
ICON_SIZES, ICON_LEFT = (0.7, 1.0, 1.5), 0.235
# How far each goes to the left and up, in parts of its rectangle. Up: ICON_LEFT of what it grows by. To the left: so that the black boxes of all sizes have
# their middle where that of the large one is (52.8 of 800; user, 2026-12-31), the icon without a variant and the empty one too, so nothing jumps.
ICON_UP = tuple((k - 1) * ICON_LEFT for k in ICON_SIZES)
ICON_SHIFT = tuple(ICON_UP[-1] - (max(ICON_SIZES) - k) * (GLOW_BOX[0] + GLOW_BOX[2]) / 2 for k in ICON_SIZES)
# The three lines beside the icon (lap, position, speed) stand further right than in the game (the user 2026-12-29), always and in every mode: the
# gap from the large icon's tile to them is what it was from the normal one's. The achievement popup and the debug display, which are not beside
# the icon, keep the game's x. Units of 800 (HUD_X_SITE: push of the lap line's y, store of
# its x, st(0) = the x scale times 100.0). The game takes the same x once more, from the right edge, for the times top right (0x4193BA):
# hud_speed puts HUD_X_GAME back when the three lines are drawn.
HUD_X_SITE, HUD_X_ORIG, HUD_X_GAME = 0x004190D6, "55 D9 5C 24 24", 100.0
HUD_TEXT_X = HUD_X_GAME + 80.0 * (max(ICON_SIZES) - 1.0) * (GLOW_BOX[2] + GLOW_GROW - ICON_LEFT)
# Pictures on the menu's pages (payload/pics.py). The game's textures: their manager (a vector of the loaded ones at
# TEX_LIST), its loader (thiscall: path, mask 0, 0 -> the texture or 0); a texture's name (std::string, the file's name
# without its folders). <PP> and <TP> in a path are the game's data folder and the folder of the texture quality.
TEX_MANAGER_GET, TEX_LOAD = 0x004082B0, 0x00480AA0
TEX_LIST, TEX_NAME = 0x18, 0x18
MENU_ITEMS_CALL, MENU_ITEMS_DRAW = 0x0041553F, 0x00412620        # Menu::Draw: the call that draws the items and all texts
MENU_SCALE_X, MENU_SCALE_Y = 0x158, 0x15C                        # menu: the screen's width / 800, its height / 600, written in each frame
SCREEN_GET, SCREEN_CAMERA = 0x401320, 0x47CF60                   # () -> eax, (ecx = that) -> eax: its virtual functions +24h, +28h give the width and the height (st0)
SCREEN_PER_X, SCREEN_PER_Y = 0x5965E4, 0x5965E0                  # 1 / 800, 1 / 600
MENU_DRIVER_PICS, MENU_TRACK_PICS = 0xF4, 0x114                  # menu: the pictures of the 7 drivers (textures); the address of the 8 tracks'
PIC_HUD, PIC_NAME = "<PP>\\Misc\\Hud\\<TP>\\%s.png", 40       # the HUD's pictures; the bytes per path in pic_items
PIC_SIZE, PIC_DOWN = 36.0, 11.0                                  # the icon of a variant of normal size; its middle below the cell's y
MSG_NAME, MSG_SEND = 0x004012B0, 0x00463BA0
# the hit messages: (va, end, type, the original instructions, object register, car)
_PUSH_ESI, _PUSH_EDI = ("56", "push        esi"), ("57", "push        edi")
_ADD_EDI = ("83 C7 2C", "add         edi,2Ch")
PU_HIT_SITES = (
    (0x0045638D, 0x0045639B, PU_FAKE, (_PUSH_ESI,), "edi", "esi-2C"),
    (0x0045C43F, 0x0045C44D, PU_XFIELD, (_PUSH_ESI,), "ebx", "esi-2C"),
    (0x004574CF, 0x004574E0, PU_BALL, (_ADD_EDI, _PUSH_EDI), "esi", "edi-2C"),
    (0x0045596A, 0x0045597B, PU_HOLE, (_ADD_EDI, _PUSH_EDI), "esi", "edi-2C"),
    (0x00457FA6, 0x00457FB4, PU_MISSILE, (_PUSH_EDI,), "esi", "esi+6C"),
)
MSL_END_CALLS = (0x00457FE2, 0x0045807B)        # the rocket is deleted (it exploded at its point: hit or missed / its time is up)
GAME_ELEMENTS = 0x00401780
BOX_HOOK, BOX_BACK = 0x004586D0, 0x004586D7     # the item box's update (ecx = box; +68h: 1 = there)
BOX_TAKE, BOX_TAKE_BACK = 0x0045889D, 0x004588A7  # ... a kart took it (edi = box, ebp = the kart's index in the car list)
CAR_LAPS = 0x264
# The times of the karts still on the road at the race end (payload/finish_times.py)
FINISH_SITE = 0x00406E7D            # race update: call FINISH_TIMES (ecx = the race object, +10h / +14h cars, +38h race order)
FINISH_TIMES = 0x00437920
CAR_LAP_TIMES = 0x258               # three floats, the finished laps
CAR_PROGRESS = 0x220                # laps driven, from the start of the path (lap_prog)
RACE_SORT = 0x00438090              # thiscall: the places (+38h order, +48h place of each kart; +54h karts in their final place)
FINISH_GAP = 0.01                   # seconds behind the kart in front where the estimate would not be behind it
CAR_HUMAN = 0x308                   # byte: a player drives this kart
FINISH_SLACK = 0.005                # a finished kart's total this much below the one in front: the order is wrong
FINISH_LIFT = 0.001                 # what a computer kart gets on top, so its total is not below by a float step
CAR_ANIM_DROP, CAR_ANIM_HIT, CAR_ANIM_RESPAWN = 15, 24, 20
RT_CRASH, RT_HIT, RT_USED = 1, 2, 4  # RT_FLAGS: this race had a crash / a power-up hit the player / the player fired one
RT_PICKED, RT_CAN, RT_LASTLAP = 8, 0x10, 0x20   # ... picked one up / a Turbodose was on / last at the start of the last lap
ST_POP_MS = 4000
ST_POP_Y = 430.0                    # the HUD's y of the popup (the speed line is at 50 / 80)
ST_POP_Y_2P = 215.0                 # ... in a two-player race: player 1's half (player 2's picture covers 300..600)
CAR_ANIM = 0x29C                    # 16..19: the game's crash animations by direction (21, a scratch, is no crash)
CAR_STATE = 0x2D0
RACE_GET = 0x004017F0               # the race object; [+48h] = the places, one dword per car (0 = first)
PAGE_HS, PAGE_STATS, PAGE_ACH = 0x16, 0x24, 0x25
PAGE_HSB, PAGE_HSB_LAST = 0x17, 0x1A         # the game's two lists of the highscores: the time trial (17h opened, 18h after a step), the championship (19h, 1Ah)
HS_ITEM_STATS, HS_ITEM_BACK, HS_Y_STATS, HS_Y_BACK = 3, 7, 400, 475
HS_ITEM_CHAMP, HS_Y_CHAMP = 2, 360   # "Meisterschaft" (stock 365): the three buttons 40 apart, "Statistik" clear of the line
HS_ITEM_LINE, HS_Y_LINE = 5, 445     # the game's line under the buttons (420 crossed "Statistik")
ST_Y0, ST_ROW_DY = 100, 26         # the stats page: rows of two columns (names right-aligned, values left)
ST_BLOCKS = (6, 4, 4)               # rows per label pair (tune_printf takes at most 10 numbers)
ST_TEXT_BUF = 0x180                 # stp_build's text buffer
ST_Y0_ROWS = tuple(ST_Y0 + ST_ROW_DY * sum(ST_BLOCKS[:k]) for k in range(len(ST_BLOCKS)))
ST_X_NAMES, ST_X_VALUES = -410.0, 410.0         # <halign right>: right edge 800 + x; <halign left>: left edge x
ST_ITEM_ACH, ST_ITEM_RESET, ST_ITEM_BACK = 0, 1, 2   # the stats page's buttons ("Erfolge: n von m", ...)
ST_Y_BUTTONS = (475, 515, 555)      # 40 apart, the first one 20 below the last row (ends at about 455)
ACH_ROWS, ACH_Y0, ACH_DY = 7, 112, 34           # the page of achievements: a list of names (full size: the
ACH_Y_DESC, ACH_Y_RESET, ACH_Y_BACK = 406, 495, 540   # menu's » « fit only unscaled text), below the logo;
ACH_Y_COUNT = 366                                 # 7 rows since 1.13 make room for "Erfolge zurücksetzen";
                                                  # "n von m" below the rows, as on the saved challenges
ACH_ITEM_RESET, ACH_ITEM_BACK = ACH_ROWS, ACH_ROWS + 1
# ach_build's frame: +0 a std::string, +40h the text of a label (up to ACH_NAMES), then the names of
# the presets still to win for Alle Vorlagen (1.13)
ACH_NAMES, ACH_NAMES_SIZE = 0x250, 0x100
ACH_FRAME = ACH_NAMES + ACH_NAMES_SIZE
ACH_FRAME_TEXT = ACH_NAMES - 0x40
HITS_N = 500                        # Power-up-Meister: hits given (user, 2026-12-03)
ACHIEVEMENTS = (    # (key, threshold for the table st_table: (field, value) or None); the bits of a save
    ("m50", None), ("m100", None), ("m150", None), ("m200", None), ("m250", None), ("mtune", None),
    ("grand", None),
    ("kmh500", ("a_top", 500 / 3.6)),
    ("km100", ("a_dist", 100000.0)), ("km1000", ("a_dist", 1000000.0)),
    ("gold", None), ("dgold10", ("dgold", 10)), ("week", ("a_week", WK_DAYS)), ("records10", ("a_beats", 10)),
    ("rival200", None), ("used100", ("a_used", 100)), ("noitems", None),
    ("f1", None), ("presets", ("presets_n", 15)), ("ch50", ("a_ch", 50)),
    ("perfect", None),
    ("allhit", None), ("lapshit", None), ("escape", None), ("sniper", None), ("xfield", None), ("fake", None),
    ("hole", None), ("shield", None), ("hits500", ("a_hits", HITS_N)),
    # 1.13 (user, 2026-12-02)
    ("kmh250", None), ("comeback", None), ("ram", None), ("crashes15", None), ("photo", None),
    # 1.13 (user, 2026-12-03)
    ("boxes", None),
    # 1.14 (#41 point 6, user 2026-12-13): the settings of "Gegner". "rival200" (Kopf an Kopf) took
    # the bit of "tempo200" (Tempo 200 %, every computer kart at 200 %), which no save keeps
    ("hundred49", None), ("pros", None), ("david", None),
    # 1.14 (#45, user 2026-12-28), one player only: payload/ach_lists.py. The first three follow from the times that are
    # saved anyway, the last one has its own bits (ACH_MIX)
    ("lv48", None), ("lvmonth", None), ("drivers7", None), ("mix10", None),
    # 1.14 (user 2026-12-31): a medal in every level
    ("lvall", None),
)
# ... what each of them needs: gold in every level, in every level of one month, a time of every driver in one list of the time
# trial, so many different Mix presets, a medal in every level
ACH_LISTS = {"lv48": LV_LEVELS, "lvmonth": LV_MONTHLY, "drivers7": 7, "mix10": 10, "lvall": LV_LEVELS}
assert [key for key, _ in ACHIEVEMENTS[-len(ACH_LISTS):]] == list(ACH_LISTS)
# In settings.dat behind LANG_MARK: a marker, then a bit per Mix preset (CH_SET 0..63) with which player 1 has finished a challenge.
# Without a marker all bits are 0. ACH_MIX_NEW: the look at the times that were there before this version (ach_first) is still to come.
ACH_MIX = TP_SET + 8
ACH_MIX_BITS = ACH_MIX + 4
ACH_MIX_NEW, ACH_MIX_MAGIC = 0x3058494D, 0x3158494D     # "MIX0", "MIX1"
assert ACH_MIX_BITS + CH_PRESET_MIX // 8 == ROUTES_VALUE
assert all(thr[0] in ST_RESET_ACH for _, thr in ACHIEVEMENTS if thr)    # a reset of the stats keeps them
ACH = {key: k for k, (key, _) in enumerate(ACHIEVEMENTS)}
# The bits of a save of 1.12 (and of the 1.13 work before 2026-12-02). The conversion (st_init,
# table ach_remap) keeps an earned achievement whose rule stayed the same; it drops the five that
# went (300 km/h, 400 km/h, Fehlerfrei, Unberührbar, Marathon) and the four with a harder rule
# (ACH_HARDER).
ACH_V12 = ("m50", "m100", "m150", "m200", "m250", "mtune", "grand", "kmh300", "kmh400", "kmh500", "km100", "km1000",
           "gold", "dgold10", "week", "records10", "tempo200", "used100", "clean", "untouched", "noitems", "f1",
           "presets", "marathon", "ch50", "perfect", "allhit", "lapshit", "escape", "sniper", "xfield", "fake",
           "hole", "shield", "used1000")
ACH_HARDER = ("kmh500", "records10", "perfect", "noitems")
ACH_REMAP = bytes(ACH_V12.index(key) if key in ACH_V12 and key not in ACH_HARDER else 0xFF for key, _ in ACHIEVEMENTS)
# The bits of a save of the 1.13 work up to 2026-12-03 (marker ACH_MAGIC_V3): the same list with
# Power-up-Meister as 1000 power-ups used (now 500 hits: dropped, re-earned from a_hits) and
# without Geschenkesammler.
ACH_V13 = ("m50", "m100", "m150", "m200", "m250", "mtune", "grand", "kmh500", "km100", "km1000", "gold", "dgold10",
           "week", "records10", "tempo200", "used100", "noitems", "f1", "presets", "ch50", "perfect", "allhit",
           "lapshit", "escape", "sniper", "xfield", "fake", "hole", "shield", "used1000", "kmh250", "comeback", "ram",
           "crashes15", "photo")
ACH_REMAP3 = bytes(ACH_V13.index(key) if key in ACH_V13 else 0xFF for key, _ in ACHIEVEMENTS)
# The bits of a save of 1.13 up to 1.14-pre (marker ACH_MAGIC_V4): the list before #41 point 6, with
# "Tempo 200 %" (tempo200) where "Kopf an Kopf" (rival200) is now. Its bit is dropped (user
# 2026-12-13: "players who have the old Tempo 200 % achievement lose it"), all others stay.
ACH_V14 = ("m50", "m100", "m150", "m200", "m250", "mtune", "grand", "kmh500", "km100", "km1000", "gold", "dgold10",
           "week", "records10", "tempo200", "used100", "noitems", "f1", "presets", "ch50", "perfect", "allhit",
           "lapshit", "escape", "sniper", "xfield", "fake", "hole", "shield", "hits500", "kmh250", "comeback", "ram",
           "crashes15", "photo", "boxes")
ACH_REMAP4 = bytes(ACH_V14.index(key) if key in ACH_V14 else 0xFF for key, _ in ACHIEVEMENTS)
assert ACH_V14.index("tempo200") == [k for k, _ in ACHIEVEMENTS].index("rival200")
# The page of achievements lists them in this order
ACH_ORDER = ("m50", "m100", "m150", "m200", "m250", "mtune", "grand",          # championships
             "kmh250", "kmh500", "km100", "km1000",                              # speed and distance
             "records10", "drivers7",                                            # time trial
             "gold", "lvall", "lv48", "lvmonth", "dgold10", "week", "ch50", "mix10",      # challenges
             "noitems", "boxes", "perfect", "comeback", "photo", "crashes15",    # races
             "f1", "presets",                                                    # the tuning class
             "used100", "hits500", "allhit", "lapshit", "ram", "shield", "escape", "sniper", "xfield",
             "fake", "hole",                                                     # power-ups
             "hundred49", "rival200", "pros", "david")                           # Gegner (1.14, #41)
assert sorted(ACH_ORDER) == sorted(ACH)
ACH_POS = {key: k for k, key in enumerate(ACH_ORDER)}
PRESETS_OWN = list(range(TUNE_PRESET_DEFAULT + 1, len(TUNE_PRESETS)))   # Alle Vorlagen: no class (300 cc counts)
PRESETS_OWN_MASK = sum(1 << k for k in PRESETS_OWN)
assert len(PRESETS_OWN) == dict(ACHIEVEMENTS)["presets"][1]
assert len(ACHIEVEMENTS) <= 64
PRESET_F1 = [name for name, _ in TUNE_PRESETS].index("Formel 1")
# The achievements that need something the player has not opened yet (1.13, user 2026-12-04: the tuning
# class; since the walkthrough of 1.14 each its step): hidden ("?") on the page of achievements until
# that step is open, unless earned. 500 km/h is out of reach without the tuning class.
ACH_TUNING = ("mtune", "kmh500", "f1", "presets", "hundred49", "rival200", "pros", "david")
ACH_NEED = {"mtune": TOUR_TUNE, "kmh500": TOUR_TUNE, "f1": TOUR_TUNE_MORE, "presets": TOUR_TUNE_MORE,
            "hundred49": TOUR_KARTS, "rival200": TOUR_KARTS, "pros": TOUR_CHARS, "david": TOUR_CHARS,
            "gold": TOUR_CH, "lvall": TOUR_CH, "lv48": TOUR_CH, "ch50": TOUR_CH, "dgold10": TOUR_CH_DAILY, "week": TOUR_CH_DAILY,
            "mix10": TOUR_CH_RANDOM, "lvmonth": TOUR_CH_MONTHS}
ACH_CHALLENGES = ("gold", "lvall", "lv48", "lvmonth", "dgold10", "week", "ch50", "mix10")
assert set(ACH_NEED) == {*ACH_TUNING, *ACH_CHALLENGES}
# One highscore list per built-in preset from Rakete on (1.13, issue #7): the tuning class's
# races use the list of the preset whose values equal its eight values; any other values (the
# classes' presets, own presets, changed values) keep the class's own list (row 20h). The lists
# live in highscore entries the game never reaches: eight tracks from each base below. The
# highscore browser shows them as classes 6.. (preset = class - 1), behind 250 cc and before the
# class's own list, which it shows as class HS_OTHER (class 5 would be a race: the list of the
# current values); the championship lists keep class 5 for the tuning class.
HS_PRESETS = PRESETS_OWN            # Rakete .. Maximale Energie
HS_BASES = (72, 80, 88, 104, 112, 120, 136, 144, 152, 168, 176, 184, 16, 24, 40)
HS_OTHER = 6 + len(HS_PRESETS)      # 21
# The browser's order (user 2026-12-05): 50 cc .. 250 cc, the other classes (300 cc), then the
# columns "Schnell" and "Anders fahren" of the tuning page in its order, then the other values.
_PICK = dict(PICK_COLUMNS)
HS_ORDER = (tuple(range(TUNE_PRESET_DEFAULT + 1))
            + tuple(p + 1 for p in _PICK["classes"] if p > TUNE_PRESET_DEFAULT)
            + tuple(p + 1 for p in _PICK["fast"] + _PICK["feel"]) + (HS_OTHER,))
assert sorted(HS_ORDER) == [0, 1, 2, 3, 4] + list(range(6, HS_OTHER + 1))
# The version of the patch that set a highscore (1.13): bytes 1..3 of its character's dword
# (time trial entry +A0h + 4 * rank, championship entry +78h + 4 * rank; the game uses only
# byte 0, the patch masks its four reads): major, minor, pre (0 in a release); 0 = older
# than 1.13. HSV_LISTS names the lists of a class whose values (or new settings that are not
# at their defaults) a version changed, with that version: an entry set before it is no longer
# comparable. Such an entry is grey (rank, name, time, character) and, when it has a version,
# shows it after the name, small and in brackets; an entry set from that version on looks as
# in any other list (user 2026-12-05: "pre 1.13 is gray without tag. current is white without
# tag"). List ids: time trial classes 0..4, the presets' lists 6..20, the tuning class's own
# list HS_OTHER (a race of the tuning class is mapped like the browser); the championship
# lists 0..4 share the ids of the time trial classes, 5 is the tuning class's.
HSV_LISTS = {
    # Hetzjagd's list became that of 300 cc in 1.13-pre40 (b3b57ef), whose values were set to
    # 2.15 / 275 / 125 in 1.13-pre41 (5097ad7; the deployed builds carry their commit's number)
    1 + _PRESET_NO["300 cc"]: "1.13-pre41",
}
HSV_ALL = False                     # the default of build_payload's hsv_all. Test builds
                                    # (--hs-version-all) pass True: every entry of every list is old
HSV_BUF = 0x008854A0                # 60h bytes of runtime memory: the row's name with the version,
                                    # then each grey string of a row
HSV_GREY = "<color 160 160 160 255>%s</color>"   # no button: as CH_TAB_GREY
HSV_GREEN = "<color 120 230 120 255>%s</color>"  # the row of the driver chosen (result_own.py), as long as HSV_GREY


HSV_PRE_MAX = 254                   # one byte, FFh is a release: every later pre version is stored as this one, so
                                    # HSV_LISTS cannot name one above it (1.14 came to pre256 on 2026-12-25)


def hsv_parts(version):
    """(major, minor, pre) as a highscore stores them; pre: 0 in a release, at most HSV_PRE_MAX."""
    major, minor, pre = (int(x or 0) for x in re.match(r"(\d+)\.(\d+)(?:-pre(\d+))?$", version).groups())
    assert 0 < major < 256 and minor < 256
    return major, minor, min(pre, HSV_PRE_MAX)


def hsv_key(version):
    """The order of two versions in the exe: major << 16 | minor << 8 | pre (FFh: a release)."""
    major, minor, pre = hsv_parts(version)
    return major << 16 | minor << 8 | (pre or 0xFF)


assert all(int((v.split("-pre") + ["0"])[1]) <= HSV_PRE_MAX for v in HSV_LISTS.values())


HSV_SCALE = 0.4                     # absolute: the rows' own text is about 0.5
HSV_FMT_REL = "%%s<scale %g> (%%d.%%d)</scale>" % HSV_SCALE
HSV_FMT_PRE = "%%s<scale %g> (%%d.%%d-pre%%d)</scale>" % HSV_SCALE
assert len(HSV_GREY) - 2 + len(HSV_FMT_PRE) - 8 + 15 + 3 + 3 + 3 < 0x60   # a grey name with the version
HS_ORDER_LOCKED = 5                 # the classes the browser shows while the tuning class is locked
# The championship lists of races with own "Gegner" settings (issue #41 point 3, user 2026-12-13):
# one list per class and championship for every setting that differs from the stock race
# (model.opp_custom, ch_custom; "Startplatz" and "Verbessert" count as stock). The championship
# tables are [3 classes][20 ids], index class * 20 + id, of which the game uses ids 2 and 3
# (Meisterschaft 1, 2) and the patch folds classes 3..5 onto ids 10..19 of the stock rows
# (champ_fold). A custom result takes id + 2 (4, 5) in the same block of its class, an index no
# list uses (CH_USED). The browser shows these lists as classes CH_CUSTOM0 + class (behind
# HS_OTHER, so no time trial class has that number), after the six stock lists.
CH_CUSTOM0 = 22
CH_CUSTOM_ID = 2                    # added to the championship id (2, 3 -> 4, 5)
CH_CLASSES = 6
CH_ORDER = tuple(range(CH_CLASSES)) + tuple(CH_CUSTOM0 + c for c in range(CH_CLASSES))   # the championship lists
CH_ORDER_LOCKED = 5                 # ... while the tuning class is locked: 50 cc to 250 cc (the page
                                    # "Gegner" opens with the tuning class too)
assert CH_CUSTOM0 > HS_OTHER


def champ_fold(index):
    """The game's championship table index (class * 20 + id) after the patch's folding of
    classes 3..5 onto unused ids of the stock rows (champ_fold in payload/highscores.py)."""
    for limit, sub in ((60, 10), (70, 40), (50, 40)):     # each step only while not below its limit
        if index < limit:
            break
        index -= sub
    return index


def champ_index(cls, champ, custom=False):
    """The table entry (0..59) of championship `champ` (2, 3) of class `cls` (0..5); `custom`:
    the list of own "Gegner" settings (CH_CUSTOM_ID)."""
    return champ_fold(cls * 20 + champ + (CH_CUSTOM_ID if custom else 0))


CH_USED = {champ_index(c, m) for c in range(CH_CLASSES) for m in (2, 3)}
CH_CUSTOM_USED = {champ_index(c, m, True) for c in range(CH_CLASSES) for m in (2, 3)}
assert len(CH_USED) == len(CH_CUSTOM_USED) == 12 and not CH_USED & CH_CUSTOM_USED
assert all(0 <= i < 60 for i in CH_USED | CH_CUSTOM_USED)
# in the browser (champ_offset_edx): class CH_CUSTOM0 + c, id m -> the index of (c, m, custom)
CH_BROWSER_SUB = CH_CUSTOM0 * 20 - CH_CUSTOM_ID
assert all(champ_fold((CH_CUSTOM0 + c) * 20 + m - CH_BROWSER_SUB) == champ_index(c, m, True)
           for c in range(CH_CLASSES) for m in (2, 3))
assert len(HS_BASES) == len(HS_PRESETS) and HS_PRESETS == list(range(HS_PRESETS[0], HS_PRESETS[0] + len(HS_PRESETS)))
assert HS_PRESETS[0] == 5           # browser class c = preset c - 1
HS_USED = ({c * 64 + t for c in range(3) for t in range(8)} | {0x160 - (c << 6) + t for c in (3, 4, 5) for t in range(8)}
           | {(e - 0x234) // 0xB4 for e in (STATS, REC, DAILY_ENTRY, OWN_BASE, OWN_BASE + 0xB4, TUNE_VALUES, 0x2F10,
                                             CHARS_BASE, ITEMS_BASE, ITEM_OWN_VALUES)}   # 2F10h: NAME_OFFSET
           | {(e - 0x234) // 0xB4 for e in range(LIST_BASE, LIST_END, 0xB4)} | set(HS_VNAMES))
assert all(b + t < 192 and b + t not in HS_USED for b in HS_BASES for t in range(8)) and len(set(HS_BASES)) == len(HS_BASES)
# The phantoms of these presets (1.13, #7): data\Phantom\phantom-6-<slug>-<track>.mhk2, header class 5
# (the tuning class), bytes 5, 6 = "P" and the preset (for the import). The
# menu init reads their headers into the phantom table at the rows of the lists.
PH_SLUGS = ("rakete", "formel1", "rallye", "glatteis", "bremsversagen", "schwergewicht", "federgewicht",
            "federleicht", "300cc", "schnecke", "wahnsinn", "mondfahrt", "mondrakete", "jupiter", "maxenergie")
PH_SLUG_LEN = 16                    # shl 4 in ph_fmt and ph_fmt_slug
PH_PRESET_FMT = "data\\Phantom\\phantom-6-%s-%02d.mhk2"
PH_MARK = 0x50                      # header byte 5 of a preset phantom; byte 6 = the preset
assert len(PH_SLUGS) == len(HS_PRESETS) and all(len(x) < PH_SLUG_LEN for x in PH_SLUGS)
PH_CLASS0 = 7                       # the menu init's passes for the presets: "classes" 7.. (file numbers)
KMH250_CLASS = 4                    # "250 km/h": in 250 cc
WIN_CLASSES = (2, 3, 4)             # Perfektes Rennen, Stehaufmännchen: 150 cc to 250 cc (not the tuning class)
CRASHES_N = 25                      # Stehaufmännchen: crashes in a race won (15 up to 2026-12-04: easy on Ägypten)
COMEBACK_LAP = 2                    # Aufholjagd: car+264h at the start of the last lap (the race ends at 3)
RAM_M = 3.5                         # Platz da!: player 1 touches a kart (centres this close) with the Blaulicht on
RAM_S = 4.0                         # ... and it crashes or is set back within this time
PHOTO_S = 3.0                       # Turbofinish: behind and with the Turbodose on within this time before the finish
# Geschenkesammler (user, 2026-12-03: "collect every possible item box in a race (of course it's
# enough to collect one of each group per lap)"): the item boxes of each track (levelNN - 1: gp+50h,
# which the race start sets; gp+20h is the menu's position, not the track of a championship race) in
# groups, a row across the road or a single box (most of those off the racing line), as (x, z,
# radius) of the group's middle. Made by sandbox/tools/box_groups.py from the tracks'
# objects.txt (V1.0 and V1.1 have the same boxes). A box player 1 takes counts for the group whose
# circle holds it (box_take); each lap of the race needs every group of the track.
BOX_GROUPS = (
    ((-266.4, -1.2, 7), (-245.3, -110.5, 6), (-238.3, -39.6, 1), (-216.4, 222.6, 6), (-172.9, 75.1, 6), (-125.8, -75.5, 6),
     (12.4, -75.7, 6), (76.8, 124.8, 6), (134.0, 184.8, 3), (194.0, 97.9, 5)),
    ((-253.5, -4.8, 7), (-161.9, 4.4, 1), (-80.9, -1.2, 8), (-40.6, 112.4, 6), (-17.6, -144.5, 6), (15.1, 181.0, 7),
     (88.7, -9.5, 7), (93.7, 124.1, 8), (167.5, 75.0, 8)),
    ((-358.7, 172.5, 7), (-251.0, -24.6, 6), (-197.3, 49.6, 6), (-4.7, -255.3, 6), (125.3, -148.1, 5), (132.6, -44.5, 6),
     (199.6, 226.3, 5), (223.3, -45.9, 5), (232.8, 176.4, 1), (279.3, 77.9, 6), (349.7, -142.4, 6)),
    ((-313.7, -20.2, 5), (-258.2, -213.5, 1), (-243.8, -205.4, 1), (-208.5, -217.1, 1), (-121.9, 308.2, 11), (-101.2, 3.0, 5),
     (115.3, -180.3, 4), (131.2, -31.3, 6), (159.7, 121.5, 7)),
    ((-169.5, -25.3, 5), (-121.2, 38.4, 5), (-78.1, 130.4, 4), (-60.8, -121.4, 6), (83.5, -26.5, 1), (104.0, -80.9, 8),
     (123.1, 114.7, 5), (146.5, 15.7, 4)),
    ((-308.4, 60.8, 7), (-276.6, -10.1, 9), (-247.5, -102.9, 6), (-113.5, -207.7, 6), (-45.4, 156.7, 5), (0.5, -206.2, 5),
     (71.5, -14.1, 7), (88.1, -186.3, 8), (120.4, 164.6, 7), (224.8, 183.3, 7), (270.8, 99.8, 6)),
    ((-346.3, 149.7, 6), (-108.0, 74.2, 15), (-105.6, 257.0, 12), (-8.6, -175.9, 9), (116.1, 59.9, 5), (118.0, -168.6, 6),
     (127.9, -239.4, 6), (133.0, 205.1, 13), (192.9, 264.2, 6), (238.5, 169.5, 10)),
    ((-340.6, -61.8, 4), (-258.1, 95.3, 6), (-231.2, -88.1, 5), (-61.3, 148.6, 6), (-56.3, -172.5, 7), (37.0, 235.5, 7),
     (71.8, -125.0, 6), (178.8, 10.2, 5), (188.7, 237.2, 5), (233.7, -133.3, 5)),
)
assert all(0 < len(g) < 32 for g in BOX_GROUPS)
RACE_LAPS = LAPS_STD                # the race ends at car+264h = 3; a race has RACE_LAPS - km_lap0 laps (Geschenkesammler and Erzfeind need every one, Erzfeind of a race of at least RACE_LAPS)
TXT_ACH_NAME0, TXT_ACH_DESC0 = 600, 1520            # (64 of each: the names up to 663, the explanations up to 1583)
TXT_ST_POPUP, TXT_ACH_ROW, TXT_ST_BUTTON, TXT_ST_TITLE, TXT_ACH_TITLE, TXT_ST_ACH, TXT_ST_L1, TXT_ST_L2, TXT_ST_L3, \
    TXT_ST_NONE = range(680, 690)
TXT_ST_N1, TXT_ST_N2, TXT_ST_N3, TXT_ACH_DONE, TXT_ACH_DESCF = range(690, 695)
TXT_ACH_PROG0 = 695                 # "Stand: %d von %d" with the units of ACH_UNITS
TXT_TUNE_NAME = 699                 # 699, 700: a row's name on the pages Kart, Welt, Gegner (700: selected)
ACH_UNITS = ("", "km", "km/h", "h")
# the page of achievements shows the progress of these: (field, factor, unit) for the threshold
ACH_PROGRESS = {"a_top": (3.6, 2), "a_dist": (0.001, 1), "a_time": (1 / 3600.0, 3)}
# The trophy page (1Bh), 800 x 600 menu units (model.trophy_layout). The game's items: the title
# at 100 (scale 2, glyphs from 119), the place at 300, the cup below it (down to about 383),
# "Weiter" at 500 (glyphs 511..530). A 0.75 label's glyphs are y+8..y+26, a full line's y+10..y+31.
TROPHY_Y_POP = 400                  # the achievements a championship gave, as labels below the cup
TROPHY_POP_STEP = 30                # ... this far apart (st_pop_labels adds 1Eh)
TROPHY_Y_MSG = 400                  # where the game puts its message of an unlock (push 190h at 0x4145BF)
TROPHY_Y_BACK = 500                 # "Weiter" (item 0), the game's place
TROPHY_Y_BACK_MAX = 540             # ... moved down for more labels at most to here
TROPHY_BACK_BELOW = 35              # ... its y below the last label's y (20 units between the glyphs)
TROPHY_Y_MSG_LAST = 64              # with labels the message goes above the title: its last line's y
TROPHY_MSG_LINE = 50                # (glyphs to 95, 24 above the title's); the step of a <br> line
TROPHY_N = 8                        # rows of the table trophy_rows (n labels 1..8; more use row 8)
TROPHY_END_HOOK, TROPHY_END_BACK = 0x004146CC, 0x004146D6     # Menu::SetPage, the end of the trophy page
PAGE_NAME = 0x13                # the game's name entry page; renames a slot while OWN_FLAG is set
OWN_Y_SLOT, OWN_Y_VALUES = 130, 184
# The pause page (0Ah, 0Bh: without / with "Neustart") shows a few lines above its stock items, which move down for them (patch 1.9; shorter since
# 1.14, user 2026-12-28): what is driven, the top speed, then the medals, who drives, or what is changed in the championship.
PAUSE_Y_STOCK = (180, 220, 270, 310, 390, 430, 470)   # music, value, effects, value, continue, 430, 470
# Since the medals (user, 2026-11-27) the two volumes are one white line each: the headings
# (texts 131, 133) are empty and stand on their value lines, the values (132, 134) carry the name.
PAUSE_Y_NEW = (294, 294, 330, 330, 394, 434, 474)
PAUSE_Y_HEAD = 121                      # the first line, clear of the logo (its "2" ends at 120)
TXT_PAUSE_MUSIC = 131      # 131..134: heading and value of the music volume, then of the effects
# All of them have the same size and distance, in one label. The first two are the same in every mode: the class or the preset (a challenge: its
# name too), the top speed. Then half a line of room and what the mode adds, up to PAUSE_LINES ("Gegner", "Items", "Strecke" of a championship).
# The volumes have their place below five lines in every mode, 20 units between the letters.
PAUSE_Y_LINE, PAUSE_LINES = 30.5, 3                 # (the font's step at scale 0.6)
PAUSE_GAP, PAUSE_Y_GAP = "<scale 0.3><br><color 0 0 0 0>.</color></scale>", PAUSE_Y_LINE / 2      # (the game drops an empty line: a dot that is not seen)
assert PAUSE_Y_HEAD + 25 + (1 + PAUSE_LINES) * PAUSE_Y_LINE + PAUSE_Y_GAP + 20 <= PAUSE_Y_NEW[0] + 10

# The word EXPERIMENTS under the 2 of the logo (1.14, user 2026-12-19; since 2026-12-20 parallel to
# the 2's lower edge), on the main menu and the loading screens only. The texture reader (0x5372C0)
# calls the image reader at LOGO_READ_CALL; logo_read blends the word (logo_word.py) into the
# pictures of LOGO_PICTURES: the first 9 bytes of the name, the height, and where the 512 x 256 logo
# picture sits in it (measured: the logo painted into each loading picture is logo.png pixel for pixel).
IMAGE_READ, LOGO_READ_CALL = 0x005392A0, 0x0053741C     # RwImage* (const char* name, const char* mask), cdecl
IMAGE_CREATE, IMAGE_ALLOC, IMAGE_DESTROY = 0x005384D0, 0x00538590, 0x00538530   # (w, h, depth), (image), (image), cdecl
IMAGE_WIDTH, IMAGE_HEIGHT, IMAGE_DEPTH, IMAGE_STRIDE, IMAGE_PIXELS = 0x04, 0x08, 0x0C, 0x10, 0x14      # RwImage
# Every menu page draws logo.png (fn 0x411080): the main menu and the quit question 512 x 256, the
# credits 700 x 350 and faint, all others 256 x 128. The slanted word reaches up beside the 2, so it
# cannot be cut off there. logo_read makes the picture twice as high: above the logo as it is, for
# the credits and the sub-menus (they show LOGO_CROP of it, the logo ends at row 222), below it the
# logo with the word, for the main menu (logo_uv, in place of the call that sets its picture part).
LOGO_PNG_H = 256
LOGO_PICTURES = ((b"logo.png", LOGO_PNG_H, 0, LOGO_PNG_H), (b"title.bmp", 600, 119, 99), (b"loading_m", 600, 127, 97),
                 (b"loading_0", 600, 145, 97))
LOGO_CROP = 224 / 256
LOGO_CROPS = ((0x0041110B, 350.0, "credits"), (0x0041114A, 128.0, "sub-menus"))   # push height (float)
LOGO_CROP_UV = (0x00411128, 0x00411167)                                             # push 1.0: the height in the picture
LOGO_UV_CALL, RECT_SET = 0x00411100, 0x0050A800     # the main menu's picture part; Rect::Rect(x, y, w, h), thiscall

# The finish line of a challenge (1.14, #35, user 2026-12-31: "ziellinie reicht glaub ich"; payload/finish_line.py): FIN_ROWS x FIN_COLS squares across
# the road at the place of the path where the clock stops, drawn behind the track in every frame (FIN_SITE) the way the game draws a kart's shadow.
# The clock stops when the kart's own point is FIN_LEN on, and the game takes the nearest point of the road's middle line for it (0x443D00, in steps of
# 0.67 units), so the line is straight across that middle line. The picture has an empty edge, because the game stretches the edge of a picture over the rest of a triangle.
FIN_SITE, WORLD_RENDER = 0x00481698, 0x00527E30         # World::Draw's call of RpWorldRender (cdecl: the world)
PATH_POINT, FIN_PATH = 0x004438D0, 0x1C                 # TrackPath::Point (thiscall: out, place 0..1 (any float), across 0 left .. 1 right, tangent or 0); the path in CarManager
GROUND_RAY = 0x004923C0                                 # (from, to, hit), callee pops: al = 1 and hit = point, normal, part of the way
PT_PAINT = 0x0047A300                                   # ProjectedTexture: (matrix, box, fade distance), thiscall
PT_RASTER, PT_ALPHA, PT_BLEND = 0x2C, 0x44, 0x58        # ... its picture, its opacity, the blend of source and target
BLEND_ALPHA, BOX_KIND = 5, 4                            # rwBLENDSRCALPHA (the next one is its inverse), rpINTERSECTBOX
D3D_STATE, D3D_ZBIAS = 0x0053E960, 0x2F                 # (state, value), cdecl: a little nearer than the road, as the shadows
RACE_STATE_VT = 0x00595D44                              # the vtable of the race among the game states (MAIN_PROGRAM +4)
FIN_RASTER = 0x00885450                                 # the picture's raster (finish_load)
FIN_PICTURE = "mhkline"
FIN_W, FIN_H, FIN_COLS, FIN_ROWS, FIN_CELL = 128, 32, 8, 2, 8      # the picture, its squares, the pixels of a square
FIN_X, FIN_Y = (FIN_W - FIN_COLS * FIN_CELL) // 2, (FIN_H - FIN_ROWS * FIN_CELL) // 2
FIN_LIGHT, FIN_DARK, FIN_EMPTY = 0xE0F0F0F0, 0xE0101010, 0x00808080         # A R G B
FIN_STEP, FIN_NEAR, FIN_STEP_MAX = 0.0004, 0.5, 0.05    # so far before and behind the line two points of the path give its direction, twice as far while they are nearer than FIN_NEAR to each other
FIN_DEEP_MIN = 0.7                                      # half its depth on a narrow road (else the squares are square)
FIN_UP, FIN_DOWN = 3.0, 15.0                            # the ray down to the road: from so far above the path, so long (from 5 it hits roads above; from 3 the right road at 99 % of all places)
FIN_SIDE, FIN_SIDE_MAX, FIN_ROOM = 0.6, 2.5, 0.8        # the rays beside the middle, how far from its height they count; room above and below the ground
# The grid of a challenge (1.14, #35, user 2026-12-31: "Ja, beheben"; grid_point in payload/challenges.py): at the lap line of Moorhuhn X and Sumpf the
# path turns back on itself for a few units, and the kart at the start (k = 399 of CH_STARTS) stood the wrong way round. The message "start left" / "start
# right" (0x4305F0) reads place and direction with one call; a direction against the road from GRID_NEAR of the path before the place to as much behind it
# gives way to that one. No other start of a player changes: the game's direction is off by 65 degrees at most there, in the hairpins of the fourth track (level04).
GRID_POINT_SITE, GRID_NEAR = 0x00430D50, 0.005
assert FIN_X % (2 * FIN_CELL) == 0 and FIN_Y % FIN_CELL == 0

# The key F12 (1.14, user 2026-12-31): a picture of the game as a PNG file (payload/screenshot.py). App::Show (0x47CED0) is the one way
# every picture takes to the screen, its call at SHOT_SITE the one of the function around RwCameraShowRaster (thiscall, the camera).
SHOT_SITE, CAMERA_SHOW = 0x0047CF4A, 0x0042B1C0
SHOT_FROM_MENU, SHOT_FROM_RACE = 0x00415CF3, 0x00405F6F     # where App::Show returns to: the menu's frame, the race's (the pause page too)
CAMERA_WIDTH, CAMERA_HEIGHT, CAMERA_BEGIN, CAMERA_END = 0x24, 0x28, 0x30, 0x34      # the camera's functions: floats; BeginUpdate (al = 0: no picture), EndUpdate
HUD_AREA = 0x3C                     # of the text renderer (HUD_FONT): x, y, width, height of the part of the screen it writes to, then its scale (x, y)
VK_F12, KB_POINTER = 0x7B, 0x005E8534          # (KB_POINTER: the keyboard, 0 before the first frame)
SHOT_BIT = 12                       # of REP_INJ: F12 for the tests
D3D_DEVICE = 0x0087CBD0             # IDirect3DDevice8*, and the functions used of it, of its surfaces and of every COM object
D3D_CREATEIMAGE, D3D_COPYRECTS, D3D_GETTARGET = 0x6C, 0x70, 0x80
SURF_GETDESC, SURF_LOCK, SURF_UNLOCK, COM_RELEASE = 0x20, 0x24, 0x28, 0x08
D3DFMT_A8R8G8B8 = 21                # (22: X8R8G8B8)
ZLIB_CRC32, ZLIB_ADLER32 = 0x004FEEF0, 0x00506A60           # cdecl (sum, bytes, length)
FRAME_CLOCK = 0x0087B110            # the frame loop's time of the last frame (QueryPerformanceCounter, 8 bytes)
IMP_QPC, IMP_VIRTUALALLOC, IMP_VIRTUALFREE = 0x005951A0, 0x00595134, 0x0059515C
IMP_LASTERROR, IMP_GETMODULEHANDLE, ERROR_FILE_EXISTS = 0x00595224, 0x00595264, 80
SHOT_DIR = "screenshots"
SHOT_SAME_MAX = 99                  # pictures of one second: "... (2).png" and so on
SHOT_IDAT, SHOT_ROWS, SHOT_HEAD = 33, 43, 44                # in the file: the length of IDAT, the first row; the head as whole dwords
SHOT_EXTRA = 63                     # the file's bytes beside its rows
SHOT_NOTE_MS = 2500
SHOT_X, SHOT_Y = 16.0, 572.0        # the note and the hint (800 x 600), below and left of every button
TXT_SHOT_HINT, TXT_SHOT_SAVED, TXT_SHOT_FAILED = 1197, 1198, 1199
# Its fields in the free part of the runtime page: the key in the last frame, the note's text (0: none) and its time, for the tests the number
# of pictures and the time of the last one (ticks of the performance counter); the rest only while a picture is taken.
SHOT = {name: 0x008850C4 + 4 * k for k, name in enumerate(("held", "note", "t", "n", "ticks", "surf", "img", "buf", "size", "t0", "t0_high", "pitch", "bits", "adler"))}
assert max(SHOT.values()) < 0x00885100
