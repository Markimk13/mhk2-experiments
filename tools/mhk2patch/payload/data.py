"""The data behind the code: tables, numbers and strings the routines read (by their labels)."""
import struct

from ..consts import *
from ..model import (challenge_flat, challenge_flat_short, challenge_pace_cum, challenge_pace_laps, challenge_pace_rows, challenge_sets,
                     limit_table, top_const, trophy_step)
from ..version import PATCH_VERSION
from .common import *
from .list_slots import LST_TAB


def emit_kart_data(a, factors, pulls):
    """The classes' factor and pull tables, the computer karts' numbers, the top speed model's
    constants, single floats."""
    # -- data (kept behind the code) -------------------------------------------
    a.label("class_factor_table")
    a.data(struct.pack("<5f", 0.9, 1.1, 1.3, *factors), "float 0.9, 1.1, 1.3, %g, %g" % tuple(factors))
    a.label("class_pull_table")
    a.data(struct.pack("<5f", 1.0, 1.0, 1.0, *pulls), "float 1, 1, 1, %g, %g" % tuple(pulls))
    a.label("ai_item_rate")
    a.data(struct.pack("<f", AI_ITEM_UPDATES / 60.0), "float %g: the game's 800 updates, in seconds at 60 FPS" % (AI_ITEM_UPDATES / 60.0))
    a.label("opp_class_tempo")
    a.data(struct.pack("<6b", *OPP_CLASS_TEMPO) + b"\0\0",
           "\"Tempo\" of the computer karts at \"Standard\", per class in percent: %d, %d, %d, %d, %d, %d" % OPP_CLASS_TEMPO)
    # The throttle sense (ai_thr): the marker, then three switches and five floats; test tools
    # (thr_params.py) find them by the marker and change them while a game runs
    a.data(b"THRO", "data marker \"THRO\"")
    for name, value in (("thr_on", THR_ON), ("thr_air", THR_AIR), ("thr_wheelie", THR_WHEELIE),
                        ("thr_flip", THR_FLIP)):
        a.label(name)
        a.data(struct.pack("<i", value), "%s %d" % (name, value))
    for name, value in (("thr_vf", THR_VF), ("thr_t0", THR_T0), ("thr_pz", THR_PZ), ("thr_pw", THR_PZ - THR_PS),
                        ("thr_vslope", THR_VSLOPE), ("thr_uy", THR_UY), ("thr_tu", THR_TU), ("thr_pmin", THR_PMIN)):
        a.label(name)
        a.data(struct.pack("<f", value), "float %s %g" % (name, value))
    a.label("runout_m")
    a.data(struct.pack("<f", RUNOUT_M), "float %g: metres a finished kart drives on before it brakes (runout)" % RUNOUT_M)
    a.label("opp_speed_k")
    a.data(struct.pack("<f", OPP_SPEED_K / 100.0), "float: OPP_SPEED_K / 100 (top speed of the computer karts per percent of Tempo above 100)")
    a.label("hundredth")
    a.data(struct.pack("<f", 0.01), "float 0.01")
    a.label("turbo_nose")
    a.data(struct.pack("<f", TURBO_NOSE), "float %g: the power-ups' factor of the drive force whose torque counts (drive_grip)" % TURBO_NOSE)
    a.label("stock_gravity")
    a.data(struct.pack("<f", STOCK_GRAVITY_Y), "float %g: the world's gravity" % STOCK_GRAVITY_Y)
    a.label("downforce_speed")
    a.data(struct.pack("<2f", DOWNFORCE_SPEED, DOWNFORCE_SPEED_AIR),
           "float %g, %g: where the downforce of the tuning class stops growing, on the ground and in the air" % (DOWNFORCE_SPEED, DOWNFORCE_SPEED_AIR))
    a.label("top_consts")
    a.data(struct.pack("<%df" % len(TOP_CONSTS), *(top_const(n) for n in TOP_CONSTS)),
           "top speed: " + ", ".join("%s %g" % (n, top_const(n)) for n in TOP_CONSTS))
    a.label("hud_speed_y")
    a.data(struct.pack("<2f", *HUD_SPEED_Y), "float %g, %g: y of the speed in the race without / with the position" % HUD_SPEED_Y)
    a.label("ch_band")
    a.data(struct.pack("<f", CH_BAND), "float %g: challenge, finish band on the minimap" % CH_BAND)
    a.label("ch_one")
    a.data(struct.pack("<f", 1.0), "float 1")
    a.label("item_k_max")
    a.data(struct.pack("<f", ITEM_K_MAX), "float %g: the items' speed factor at most (issue #42)" % ITEM_K_MAX)
    a.label("eq_class_vals")                      # 50 cc .. 250 cc as dwords, for chars_equal; item_vals the last three
    for name, vals in TUNE_PRESETS[0:2]:
        a.data(struct.pack("<8i", *vals), "dword %s: %s" % (", ".join(map(str, vals)), name))
    a.label("item_vals")                          # 150 cc, 200 cc, 250 cc as dwords, for tune_top
    for name, vals in TUNE_PRESETS[2:5]:
        a.data(struct.pack("<8i", *vals), "dword %s: %s" % (", ".join(map(str, vals)), name))
    a.label("eq_wall")
    a.data(struct.pack("<f", EQ_WALL), "float %g: Gleich schnell, how near a kart's top speed at the most tempo counts as reached (chars_equal)" % EQ_WALL)
    a.label("ch_half")
    a.data(struct.pack("<f", 0.5), "float 0.5")
    a.label("ch_mhalf")
    a.data(struct.pack("<f", -0.5), "float -0.5")
    a.label("ch_no_file")
    a.data(b"\0", "empty string: the ghost of a random challenge")


def emit_stats_data(a):
    """Tables and numbers of the stats, the achievements and the power-up hits."""
    a.label("st_table")
    tab = b""
    for k, (key, thr) in enumerate(ACHIEVEMENTS):
        if thr:
            field, value = thr
            is_float = "%s f" % field in ST_FIELDS
            tab += struct.pack("<II", k, ST[field]) + (struct.pack("<f", value) if is_float else struct.pack("<i", value)) \
                + struct.pack("<I", 1 if is_float else 0)
    a.data(tab + struct.pack("<i", -1), "stats: achievement, field, threshold, float? (the achievements with a threshold)")
    for label, value, what in (("pu_age", PU_AGE, "a PU_TAB entry is free again after"),
                               ("pu_sniper", PU_SNIPER_M, "Scharfschütze: metres the ball flew"),
                               ("pu_escape", PU_ESCAPE_M, "Entkommen: metres from player 1"),
                               ("rep_delay", REP_DELAY, "held arrow keys: the first repeat after (s)"),
                               ("rep_rate", REP_RATE, "held arrow keys: then every (s)"),
                               ("rep_fast_after", REP_FAST_AFTER, "left / right on a value: faster after (s)"),
                               ("rep_fast", REP_FAST, "... then every (s)"),
                               ("pu_xfield_s", PU_XFIELD_S, "Rückspiegel: seconds"),
                               ("pu_hole_s", PU_HOLE_S, "Volltreffer: seconds"),
                               ("pu_fake_m2", PU_FAKE_M ** 2, "Täuschung: square of the metres"),
                               ("box_aim_ahead", BOX_AIM_AHEAD, "item boxes: a node this many units before a box"),
                               ("box_aim_behind", -BOX_AIM_BEHIND, "... to this many behind it"),
                               ("box_aim_lat", BOX_AIM_LAT, "... and the box at most this many road widths beside the line")):
        a.label(label)
        a.data(struct.pack("<f", value), "float %g: %s" % (value, what))
    a.label("ach_order")
    a.data(bytes(ACH[key] for key in ACH_ORDER), "the page of achievements: the achievement of each position (ACH_ORDER)")
    a.label("ach_remap")
    a.data(ACH_REMAP, "achievements: the bit of a 1.12 save each one keeps (FFh: none)")
    a.label("box_first")
    firsts = [sum(len(g) for g in BOX_GROUPS[:t]) for t in range(len(BOX_GROUPS))]
    a.data(bytes(firsts), "Geschenkesammler: the first group of each track in box_tab")
    a.label("box_counts")
    a.data(bytes(len(g) for g in BOX_GROUPS), "Geschenkesammler: the groups of each track")
    a.label("box_tab")
    a.data(b"".join(struct.pack("<3f", x, z, r * r) for g in BOX_GROUPS for x, z, r in g),
           "Geschenkesammler: x, z, radius squared of each group of item boxes (BOX_GROUPS)")
    a.label("ach_remap3")
    a.data(ACH_REMAP3, "achievements: the bit of a save of the 1.13 work up to 2026-12-03 each one keeps (FFh: none)")
    a.label("ach_remap4")
    a.data(ACH_REMAP4, "achievements: the bit of a save of 1.13 up to 1.14-pre (ACH4) each one keeps (FFh: none)")
    for label, value, what in (("st_kmh250", 250 / 3.6, "250 km/h: units/s"),
                               ("st_rise", TOP_RISE, "top speeds: the most they rise per second (RT_VTOP)"),
                               ("ram_m2", RAM_M ** 2, "Platz da!: square of the metres"),
                               ("ram_s", RAM_S, "Platz da!: seconds from the touch"),
                               ("photo_s", PHOTO_S, "Turbofinish: seconds before the finish")):
        a.label(label)
        a.data(struct.pack("<f", value), "float %g: %s" % (value, what))
    a.label("ach_prog")
    tab = b""
    for key, thr in ACHIEVEMENTS:
        if thr:
            field, value = thr
            is_float = "%s f" % field in ST_FIELDS
            factor, unit = ACH_PROGRESS.get(field, (1.0, 0))
            tab += struct.pack("<IfiI", ST[field] | (1 << 31 if is_float else 0), factor,
                               int(round(value * factor)), TXT_ACH_PROG0 + unit)
        else:
            tab += bytes(16)
    a.data(tab, "achievements: field (bit 31: float), factor, target, text of the progress (0: none)")
    a.label("st_quarter")
    a.data(struct.pack("<f", 0.25), "float 0.25: the longest step the stats take")
    a.label("st_ten")
    a.data(struct.pack("<f", 10.0), "float 10: the shortest race with a mean speed")
    a.label("st_pop_y")
    a.data(struct.pack("<f", ST_POP_Y), "float %g: the y of the popup (times the HUD's y scale)" % ST_POP_Y)
    a.label("st_pop_y2")
    a.data(struct.pack("<f", ST_POP_Y_2P), "float %g: ... in a two-player race" % ST_POP_Y_2P)
    a.label("trophy_y_pop")
    a.data(struct.pack("<f", TROPHY_Y_POP), "float %g: the trophy page's first achievement label" % TROPHY_Y_POP)
    a.label("trophy_rows")
    a.data(b"".join(struct.pack("<2f", *trophy_step(n)) for n in range(1, TROPHY_N + 1)),
           "the trophy page with 1..%d labels: float step, float Weiter's y (model.trophy_step)" % TROPHY_N)


def emit_debug_data(a):
    """The texts and the table of the debug display (dbg_table)."""
    # the debug display (dbg_hud)
    dbg_texts = {}
    for line in dbg_lines():
        for f in line:
            if f[0] not in dbg_texts:
                dbg_texts[f[0]] = "dbg_s%d" % len(dbg_texts)
                a.label(dbg_texts[f[0]])
                a.data(f[0].encode("ascii") + b"\0", "debug display: " + f[0])
    a.label("dbg_prefix")
    a.data(b"<scale %g>\0" % DBG_SCALE, "debug display: start of a line")
    a.label("dbg_suffix")
    a.data(b"</scale>\0", "debug display: end of a line")
    a.label("dbg_plus")
    a.data(b"\0", "debug display: no sign")
    a.label("dbg_minus")
    a.data(b"-\0", "debug display: sign")
    a.label("dbg_fmt_int")
    a.data(b"%d\0\0%X\0\0", "debug display: an integer (4 bytes per type)")
    a.label("dbg_fmt_dec")
    for dec in range(5):
        a.data((b"%s%d" + (b".%%0%dd" % dec if dec else b"")).ljust(16, b"\0"), "debug display: a float with %d decimals" % dec)
    a.label("dbg_pow_f")
    a.data(struct.pack("<5f", 1, 10, 100, 1000, 10000), "float 1, 10, 100, 1000, 10000")
    a.label("dbg_pow_i")
    a.data(struct.pack("<5I", 1, 10, 100, 1000, 10000), "dword 1, 10, 100, 1000, 10000")
    a.label("dbg_y0")
    a.data(struct.pack("<f", DBG_Y0), "float %g: the y of the debug display's first line" % DBG_Y0)
    a.label("dbg_dy")
    a.data(struct.pack("<f", DBG_DY), "float %g: the step between its lines" % DBG_DY)
    a.label("dbg_table")
    tab = b""
    for line in dbg_lines():
        for text, kind, off, typ, dec, factor, x in line:
            if kind == DBG_K_T:
                off = tdisp(a, off)
            tab += struct.pack("<IBBBxIff", tdisp(a, dbg_texts[text]), kind, typ, dec, off & 0xFFFFFFFF, factor, x)
        tab += struct.pack("<IBBBxIff", 0, DBG_EOL, 0, 0, 0, 0.0, 0.0)
    tab += struct.pack("<IBBBxIff", 0, DBG_END, 0, 0, 0, 0.0, 0.0)
    assert len(tab) % DBG_FIELD == 0
    a.data(tab, "debug display: text, base, type, decimals, offset, factor, x (%d bytes per field)" % DBG_FIELD)


def emit_challenge_data(a):
    """File names, colour tags and the medal tables of the challenges; the presets' phantom names."""
    a.label("ch_fin_y")
    a.data(struct.pack("<f", CH_FIN_Y), "float %g: the y of the medal at the finish (times the HUD's y scale)" % CH_FIN_Y)
    for label, colour in (("st_gold", "255 210 60 255"), ("st_grey", "130 130 130 255")):
        a.label(label)
        a.data(colour.encode() + b"\0", "colour " + colour)
    a.label("chl_file")
    a.data(STR_CHL_FILE.encode() + b"\0", "the list of saved challenges")
    a.label("ch_chal_fmt")
    a.data(STR_CHAL_FMT.encode() + b"\0", "the phantom of a saved random challenge")
    for name, text, what in (("lv_file", STR_LV_FILE, "the best times of the levels, also of the months"), ("wk_file", STR_WK_FILE, "the best times of the days of two weeks"), ("lv_fmt", STR_LV_FMT, "the phantom of a level"),
                             ("lv_fmt_month", STR_LV_FMT_MONTH, "the phantom of a level of a month"), ("tt_own_fmt", TT_OWN_FMT, "a driver's own phantom in the time trial"), ("tt_own_preset_fmt", TT_OWN_PRESET_FMT, "... of a preset"), ("hsb_rank_fmt", "%02d", "the rank of a driver in the highscores"), ("hsb_none", "--", "... without a time"),
                             ("hsb_cell", "<font 30px_redoutline><scale 0.5>%s</scale></font>", "the look of a cell of that table (text 381)"),
                             ("hsb_cell_grey", "<font 30px_redoutline><scale 0.5>" + HSV_GREY + "</scale></font>", "... of a driver without a time"), ("rl_look", "<font 30px_redoutline><scale 0.5>" + HSV_GREEN + "</scale></font>", "a cell of the driver's own row in the result list"), ("hsv_fmt_green", HSV_GREEN, "the driver's row in the result list"), ("ph2_name", STR_PH2, "the recorder of the second phantom"), ("dr_file", STR_DR_FILE, "the best times of the drivers"), ("dr_fmt", STR_DR_FMT, "a driver's phantom"), ("dr_fmt_cur", STR_DR_CUR, "... of the random challenge that is not saved"),
                             ("tp_fmt", STR_TP_FMT, "the best run of a round of player 1, 2"), ("tp_file", STR_TPR_FILE, "the open round of two players"), ("lv_tag_grey", "<color %s>" % CH_TAB_GREY, "the colour tag of no medal"), ("lv_tag_on", "<color 120 230 120 255>", "... of the row chosen")):
        a.label(name)
        a.data(text.encode() + b"\0", what)
    a.label("dr_row")
    a.data(struct.pack("<f", DR_ROW), "float %g: the y of the driver's own time top right" % DR_ROW)
    for name, text, what in (("trap_fmt", STR_TRAP_FMT, "the number of traps top right"), ("trap_time", STR_TRAP_TIME, "... ends where a time ends")):
        a.label(name)
        a.data(text.encode() + b"\0", what)
    a.label("tp_hud_label_x")
    a.data(struct.pack("<f", TP_HUD_LABEL_X), "float %g: the labels top right start so far from the right edge" % TP_HUD_LABEL_X)
    a.label("tp_limit")
    a.data(struct.pack("<f", TP_LIMIT), "float %g: the seconds that each of two players may drive" % TP_LIMIT)
    a.label("tp_ceil")
    a.data(struct.pack("<f", 0.99), "float 0.99: the time left in seconds, rounded up")
    a.label("tp_hud_y")
    a.data(struct.pack("<f", TP_HUD_Y), "float %g: the y of the time left (times the HUD's y scale)" % TP_HUD_Y)
    for name, text in (("row_white", "255 255 255 "), ("row_orange", CH_ROW_ORANGE)):
        a.label(name)
        a.data(text.encode(), "a colour as text (ch_rows_look)")
    a.label("mix_caps")
    a.data(bytes(CH_CHANCE_CAP), "how many of the offers can be a Mix, per chance")
    a.label("lv_months")
    a.data(b"".join(map(bytes, LV_MONTH_SET)), "the presets of the months from LV_MONTH_FIRST on")
    a.label("lv_levels")
    a.data(struct.pack("<%dI" % LV_LEVELS, *(seed | preset << LV_KEY_SHIFT for seed, preset in CH_LEVEL_KEYS)), "the levels: the seed, from bit %d the preset" % LV_KEY_SHIFT)
    a.label("ch_car_names")
    a.data(b"".join(n.encode().ljust(16, b"\0") for n in CH_CAR_NAMES), "the folders of the seven karts, 16 bytes each")
    a.label("ch_day_presets")
    a.data(bytes(CH_DAY_PRESETS), "the presets that a daily challenge can have")
    a.label("ch_preset_out")
    a.data(struct.pack("<8I", *CH_PRESET_OUT), "the presets that a daily challenge and the offers skip, 32 bits per track (bit = preset)")
    a.label("ch_char_out")
    a.data(bytes(CH_CHAR_OUT), "the drivers that a daily challenge skips, 8 bits per track (bit = driver)")
    a.label("ch_offer_xs")
    a.data(struct.pack("<3f", *CH_X_OFFERS), "float: the x of the three offers")
    a.label("ch_chal_cur")
    a.data(STR_CHAL_CUR.encode() + b"\0", "the phantom of the random challenge drawn last")
    a.label("chl_delete_file")
    a.data(b"DeleteFileA\0", "DeleteFileA")
    a.label("ph_preset_fmt")
    a.data(PH_PRESET_FMT.encode() + bytes(1), "the phantom of a preset: " + PH_PRESET_FMT.replace("\\", "\\\\"))
    a.label("ph_slugs")
    a.data(b"".join(x.encode().ljust(PH_SLUG_LEN, bytes(1)) for x in PH_SLUGS), "the presets' names in their phantom files")
    a.label("ch_daily_fmt")
    a.data(STR_DAILY_FMT.encode() + b"\0", "the phantom of the day: " + STR_DAILY_FMT.replace("\\", "\\\\"))
    a.label("ch_starts")
    a.data(struct.pack("<f", CH_STARTS), "float %d: the starts of a challenge on the path" % CH_STARTS)
    a.label("ch_hundred")
    a.data(struct.pack("<f", 100.0), "float 100")
    a.label("ch_len_tab")
    a.data(b"".join(struct.pack("<2f", *row) for row in CH_LEN_TAB), "float: per track the shortest stretch (share of the path), the step to the next; then those of the short ones")
    a.label("ch_paths")
    a.data(struct.pack("<8f", *CH_PATHS), "float: path length of the eight tracks")
    a.label("ch_sets")
    a.data(b"".join(struct.pack("<8H", *vals) for vals in challenge_sets()),
           "the %d sets of tuning values of the challenges, 8 words each" % CH_SET_COUNT)
    a.label("ch_n64")
    a.data(struct.pack("<f", 64.0), "float 64")
    a.label("ch_medal_up")
    a.data(struct.pack("<f", CH_MEDAL_UP), "float %g: a medal of n hundredths is n.99, see CH_MEDAL_UP" % CH_MEDAL_UP)
    for k, c in enumerate(CH_MEDAL_COLORS):
        a.label("ch_tag%d" % k)
        a.data(("<color %s>" % c).encode() + b"\0", "the colour tag of %s" % ("gold", "silver", "bronze")[k])
        a.label("ch_tag_end%d" % k)
        a.data((medal_stars(k) + "</color>").encode() + b"\0", "its stars and the closing tag")
    a.label("ch_tag_close")
    a.data(b"</color>\0", "the closing colour tag")
    a.label("ch_tag_none")
    a.data(b"\0", "no tag")
    a.label("ch_medal_factors")
    a.data(struct.pack("<3f", *CH_MEDAL_FACTORS), "float %g, %g, %g: gold, silver, bronze on the reference time" % CH_MEDAL_FACTORS)
    a.label("ch_pace_pair")
    a.data(b"".join(struct.pack("<%df" % CH_PACE_COLS, *challenge_pace_laps(track)) for track in range(len(CH_PATHS))),
           "float: medals, lap time per track and tuning set, then preset (0: not measured), %d per track" % CH_PACE_COLS)
    a.label("ch_pair_out")
    a.data(struct.pack("<8Q", *CH_PAIR_OUT), "the sets the draw skips, 64 bits per track (bit = set)")
    a.label("ch_pace_loss")
    a.data(struct.pack("<%df" % (2 * CH_PACE_COLS), *CH_PACE_LOSS, *CH_PACE_PRESET_LOSS, *CH_PACE_SHORT_LOSS), "float: medals, standing start per tuning set, then preset; the same for a short stretch")
    a.label("ch_pace_char")
    a.data(struct.pack("<7f", *CH_PACE_CHAR), "float: medals, factor per character")
    a.label("ch_flat_pace")
    a.data(b"".join(struct.pack("<7f", *(flat(col, char)[0] for char in range(CHARS))) for flat in (challenge_flat, challenge_flat_short) for col in range(CH_PACE_COLS)),
           "float: medals, seconds per metre at full throttle, 7 drivers per tuning set, then preset; the same for a short stretch")
    a.label("ch_flat_start")
    a.data(struct.pack("<%df" % (2 * CH_PACE_COLS), *(flat(col)[1] for flat in (challenge_flat, challenge_flat_short) for col in range(CH_PACE_COLS))),
           "float: medals, standing start minus one Turbodose, per column; the same for a short stretch")
    a.label("ch_cum_tab")
    a.data(b"".join(struct.pack("<65f", *cum) for cum in challenge_pace_cum()),
           "float: medals, share of the lap time up to each 1/64 of the path, 65 per track, then per pair of CH_PACE_OWN")
    a.label("ch_cum_row")
    a.data(b"".join(map(bytes, challenge_pace_rows())), "medals: the row of ch_cum_tab per track and column of ch_pace_pair")


def emit_menu_data(a, version, hsv_all):
    """The tuning class's tables (rows, presets, the tuning page, Am Limit), the highscore lists'
    tables, the update check's strings and the signature with the version."""
    a.label("top_chars")
    a.data(b"".join(struct.pack("<2f", m, TOP_K * gd) for m, gd in TOP_CHARS),
           "top speed: mass and rpm per unit/s in top gear of the seven characters")
    a.label("erw_draws")
    a.data(b"".join(struct.pack("<%dh" % len(v), *v) for _, _, v in ERW_DRAWS),
           "Zufall: the values each row draws from (ERW_DRAWS)")
    a.label("hot_values")
    a.data(b"".join(struct.pack("<%dh" % len(v), *v) for v in HOT_LISTS), "R: the values a row draws from (hot_values)")
    a.label("hot_rows")
    a.data(b"".join(struct.pack("<2H", *row) for row in HOT_ROWS), "R: per row its first value there and how many")
    a.label("hot_cols")
    a.data(bytes(x for col in HOT_COLS for x in col), "C: the first and the last row of each column of the tables (HOT_COLS)")
    a.label("tune_rows")
    rows = (TUNE_ROWS + (NEW_ROW, KARTS_ROW, STARTPOS_ROW, PERCHAR_ROW) + (TUNE_ROWS[ROW_OPP - 1],) * CHARS
            + (SMART_ROW,) * CHARS + (ON_ROW,) * CHARS + (SIZE_ROW,) * (CHARS + 1) + (RESPAWN_ROW, SPECIAL_ROW)
            + (PERITEM_ROW,) + tuple(item_cell_table(cell) for cell in ITEM_CELLS)
            + tuple(LIFE_ROW if c == ITEM_COL_LIFE else FACTOR_ROW for c in ITEM_STR_COLS) + (LAPS_ROW, TRACK_GRAV_ROW) + RESET_TABLE + (ROUTES_ROW, SIZE_ROW) + (ITEMS_ALL_ROW,) * len(ITEMS_ALL_ROWS)
            + (STR_ROW,) * (CHARS + 1))
    assert len(rows) == ROW_ROWS
    a.data(b"".join(struct.pack("<4h", *row) for row in rows),
           "tuning rows: minimum, maximum, step, default (rows 9..13 of Gegner, 14..42 of Fahrer, 43..%d of Items, "
           "%d..%d of Alle Items, then the laps and the gravity, %d..%d the resets, %d..%d Stärke)" % (ROW_ITEM_LAST, ROW_ITEM_ALL0, ROW_VALUE_LAST, ROW_FALL, ROW_KEY,
                                                                          ROW_CHAR_STR, ROW_STR_DU))
    a.label("lst_tab")
    a.data(b"".join(struct.pack("<4B", *row, 0) for row in LST_TAB),
           "own slots: per list (tuning class, Fahrer, Items) the edit page, its first button's item, the list")
    a.label("chars_presets")
    a.data(b"".join(struct.pack("<%dh" % CHARS_PRESET_ROWS, *char_preset_values(k)) for k in range(1, FIGL_N)),
           "Fahrer: the 29 values of each built-in preset (figl_choose), rows 14..42: "
           + ", ".join(p[0] for p in CHAR_PRESETS))
    a.label("figl_tab")
    a.data(b"".join(struct.pack("<BBH", e, c, y) for e, c, y in FIGL_ENTRIES),
           "Fahrer list: per item its entry (0 Geändert, k preset k, 20h.. the own slots), column and y")
    a.label("figl_x")
    a.data(struct.pack("<%df" % len(FIGL_X), *FIGL_X), "Fahrer list: the columns' x")
    a.label("figl_nav")
    a.data(figl_nav(), "Fahrer list: the item up, down, left, right of each item (FEh: the entry selected last)")
    # "Items" (#43 point 3)
    a.label("item_presets")
    a.data(b"".join(struct.pack("<%dh" % ITEM_PRESET_ROWS, *item_preset_values(k)) for k in range(1, ITML_N)),
           "Items: the values of the grid's cells of each built-in preset (itml_choose), rows %d..%d: %s"
           % (ROW_ITEM_CELL0, ROW_ITEM_LAST, ", ".join(p[0] for p in ITEM_PRESETS)))
    a.label("item_preset_vars")
    a.data(b"".join(item_preset_block(k) for k in ITEM_BLOCKS),
           "Items: the variants of the built-in presets that have some, or a number (vars_ptr): %s" % ", ".join(ITEM_PRESETS[k - 1][0] for k in ITEM_BLOCKS))
    a.label("item_blocks")
    a.data(bytes(ITEM_BLOCKS.index(k) + 1 if k in ITEM_BLOCKS else 0 for k in range(ITML_N)), "Items: per entry which of these blocks it has (1.., 0: none)")
    a.label("itml_tab")
    a.data(b"".join(struct.pack("<BBH", e, c, y) for e, c, y in ITML_ENTRIES),
           "Items list: per item its entry (0 Geändert, k preset k, 20h.. the own slots), column and y")
    a.label("itml_x")
    a.data(struct.pack("<%df" % len(ITML_X), *ITML_X), "Items list: the columns' x")
    a.label("itml_nav")
    a.data(itml_nav(), "Items list: the item up, down, left, right of each item (FEh: the entry selected last)")
    a.label("itemd_cells")
    a.data(b"".join(struct.pack("<BB", c, item) for c, item in ITEM_CELLS)
           + b"".join(struct.pack("<BB", c, ITEMX_ALL) for c in ITEM_STR_COLS),
           "Items grid: per cell its column and item, then the rows of Alle Items (item %d)" % ITEMX_ALL)
    a.label("itemd_x")
    a.data(struct.pack("<%df" % len(ITEMD_X_COLS), *ITEMD_X_COLS), "Items grid: the columns' x")
    a.label("itemx_tab")
    a.data(b"".join(bytes(itemx_rows(i)).ljust(ITEMX_STRIDE, b"\0") for i in range(ITEMD_ROWS)),
           "Items: the rows of the details page of each item and of Alle Items, 0-terminated (opp_item_map)")
    a.label("item_fx")
    fx = b""
    for mode, target, cell, fa, fb in ITEM_FX:
        if mode in (FX_KM, FX_KM_MIN, FX_KM_LEN):
            target = tdisp(a, a.later(target[0]) + 4 * target[1])
        fx += struct.pack("<IHBBff", target, var_field(cell[1], ITEM_CELLS.index(cell)), mode, item_cell_row(*cell), fa, fb)
    a.data(fx, "Items: per strength its target (GameSettings offset or km_*), its strength in km_var, mode, row, a, b (items_on, ITEM_FX)")
    a.label("chg_cells")                          # per column of the items' grid and item its cell, FFh: none (chg_key)
    a.data(bytes(ITEM_CELLS.index((c, i)) if (c, i) in ITEM_CELLS else 0xFF for c in range(len(ITEM_COLS)) for i in range(ITEMS_N)),
           "; chg_cells: 8 cells per column")
    a.label("var_cells")
    a.data(b"".join(bytes(var_cells(i)).ljust(VAR_STRENGTHS, b"\xff") for i in range(ITEMS_N)),
           "Items: the cells of each item's strengths (FFh none)")
    a.label("var_mult")
    a.data(bytes(var_mult(cell) for cell in ITEM_CELLS), "Items: per cell how many times as strong Spezial is")
    a.label("item_steps")
    a.data(b"".join(struct.pack("<2H", *item_steps(r)) for r in range(ROW_ITEM_CELL0, ROW_VALUE_LAST + 1)),
           "Items: per row the value where the larger steps begin, and those")
    a.label("vars_x_cols")
    a.data(b"".join(struct.pack("<%df" % VARS_COLS, *vars_x_row(i)) for i in range(ITEMS_N)),
           "Items variants: per item x of its columns")
    a.label("vname0_tab")
    a.data(b"".join(struct.pack("<H", vname0_item(k, i)) for k in range(1 + LIST_SLOTS) for i in range(ITEMS_N)),
           "the names of the first variants: where that of an item is in GameParameters, per set (words)")
    a.label("vname_tab")
    a.data(b"".join(struct.pack("<H", vname_item(k, i)) for k in range(1 + LIST_SLOTS) for i in range(ITEMS_N)),
           "Items variants: where the names of an item are in GameParameters, eight items per set")
    a.label("var_looks")
    a.data(bytes(VAR_LOOKS), "Items: the marks in the order of left and right")
    a.label("pic_items")
    a.data(b"".join((PIC_HUD % ("pu_%d" % (i + 1))).encode().ljust(PIC_NAME, b"\0") for i in range(ITEMS_N)),
           "pictures: the items' icons")
    a.label("pic_tile")
    a.data((PIC_HUD % "trackline").encode().ljust(PIC_NAME, b"\0"), "pictures: the white tile (GLOW_UV of it)")
    a.label("pic_dots")
    a.data((PIC_HUD % "trackIcons").encode().ljust(PIC_NAME, b"\0"), "pictures: the dots of the race's minimap")
    a.label("pic_full")
    a.data(struct.pack("<4f", 0.0, 0.0, 1.0, 1.0), "pictures: all of it (u, v, width, height)")
    a.label("ch_pic_rects")
    a.data(b"".join(struct.pack("<4f", *r) for r in CH_PICS), "pictures: the track and the driver of a challenge")
    a.label("ch_map_rect")
    a.data(struct.pack("<4f", *CH_MAP_RECT), "the challenge pages' minimap")
    a.label("ch_map_dot")
    a.data(struct.pack("<3f", *(v - CH_MAP_DOT / 2 for v in CH_MAP_RECT[:2]), CH_MAP_DOT), "... its dot: the place at 0, the size")
    a.label("ch_map_uv")
    a.data(struct.pack("<4f", *CH_MAP_DOT_UV), "... the dot's part of trackIcons.png")
    a.label("ch_map_c")
    a.data(struct.pack("<4f", 1 / CH_MAP_N, CH_MAP_BAND, -CH_MAP_BAND, CH_MAP_N), "... the share of a piece, the finish band, the pieces")
    a.label("ch_map_path")
    a.data(STR_CH_MAP_PATH.encode() + bytes(1), "the folder of a track's edges")
    a.label("pic_box")
    a.data(struct.pack("<2f", -(GLOW_BOX[0] + GLOW_BOX[2]) / 2, -(GLOW_BOX[1] + GLOW_BOX[3]) / 2),
           "pictures: the middle of an icon's black box in the icon")
    a.label("var_new_looks")
    a.data(bytes(VAR_NEW_LOOKS), "Items: the marks a new variant takes")
    a.label("mark_rgb")
    a.data(b"".join(struct.pack("<3f", *rgb) for rgb in MARK_RGB), "HUD: the colours of the marks (normal, blue, gold)")
    a.label("num_edge")
    a.data(struct.pack("<2f", GLOW_BOX[2], GLOW_BOX[3]), "HUD: the right and the bottom edge of the icon's black box in the icon")
    a.label("num_at")
    a.data(struct.pack("<2f", *NUM_AT), "HUD: ... from there to the number of the held item")
    a.label("ai_next")
    a.data(struct.pack("<2f", (AI_NEXT[1] - AI_NEXT[0]) / 1000, AI_NEXT[0]), "computer karts: until the next use of an item with a number (s: random part / 1000, the least)")
    a.label("icon_k")
    a.data(struct.pack("<%df" % len(ICON_SIZES), *ICON_SIZES), "HUD: the sizes of the item icon")
    a.label("icon_shift")
    a.data(struct.pack("<%df" % len(ICON_SIZES), *ICON_SHIFT), "HUD: ... how far it goes to the left")
    a.label("icon_up")
    a.data(struct.pack("<%df" % len(ICON_SIZES), *ICON_UP), "HUD: ... and up")
    a.label("tempo_steps")
    a.data(struct.pack("<%dh" % len(TEMPO_STEPS), *TEMPO_STEPS), "the steps of Tempo (tempo_add): " + ", ".join(map(str, TEMPO_STEPS)))
    a.label("size_steps")
    a.data(bytes((STR_FOLLOW,) + SIZE_CODES), "the steps of Stärke as codes, from the second on those of Größe (tempo_add_size)")
    a.label("str_codes")
    a.data(bytes(STR_CODES), "Stärke: the code of each stored value (str_code)")
    a.label("items_item_rows")
    a.data(bytes(ITEMS_ITEM_ROWS), "the rows of the items of Items (opp_item_map; those of Gegner have to follow)")
    a.label("opp_item_rows")
    a.data(bytes(OPP_ITEM_ROWS), "the rows of the items of Gegner (opp_item_map)")
    a.label("plan_rooms")
    for (p, lat), (p2, lat2) in zip(PLAN_ROOMS, PLAN_ROOMS[1:] + ((9.0, -1.0),)):
        a.data(struct.pack("<3f", p, lat, (lat2 - lat) / (p2 - p) if min(lat, lat2) >= 0 else 0.0), "plan_room: from progress %g lateral %g" % (p, lat))
    a.label("chars_item_rows")
    a.data(bytes(CHARS_ITEM_ROWS), "the rows of the items of Fahrer (opp_item_map)")
    a.label("hs_bases")
    a.data(bytes(HS_BASES), "highscore lists of the presets from Rakete on: the first entry (class * 64 + track)")
    a.label("hsv_since")
    a.data(b"".join(struct.pack("<I", 0xFFFFFF if hsv_all else hsv_key(HSV_LISTS[k]) if k in HSV_LISTS else 0)
                    for k in range(HS_OTHER + 1)),
           "highscore lists: an entry set before this version is old (HSV_LISTS, hsv_key; 0 = never)")
    a.label("hsv_fmt_grey")
    a.data(HSV_GREY.encode() + bytes(1), "an old entry's strings")
    a.label("hsv_fmt_rel")
    a.data(HSV_FMT_REL.encode() + bytes(1), "a row's name with the version of a release")
    a.label("hsv_fmt_pre")
    a.data(HSV_FMT_PRE.encode() + bytes(1), "... of a pre version")
    a.label("hs_order")
    a.data(bytes(HS_ORDER), "highscore browser: the order of the time trial lists (classes 6..: presets)")
    a.label("ch_order")
    a.data(bytes(CH_ORDER), "highscore browser: the order of the championship lists")
    a.label("pick_tab")
    a.data(b"".join(struct.pack("<BBH", p, c, y if c else 0) for p, c, y in PICK_ENTRIES),
           "tuning page: per entry its preset (FFh Geändert), column and y (the own column counts)")
    a.label("pick_x")
    a.data(struct.pack("<%df" % len(PICK_X), *PICK_X), "tuning page: the columns' x")
    for p, order in (("tune", TUNE_ORDER), ("figl", FIGL_ORDER), ("itml", ITML_ORDER), ("chal", CH_PRESET_ORDER)):
        a.label("step_order_" + p)
        a.data(bytes((0xFF, *order, 0xFF)), "the order of its presets, left and right on the tab's row")
    a.label("name_widths")
    a.data(bytes([0] + [name_width(bytes([c]).decode("cp1252", "replace")) for c in range(1, 256)]),
           "lists of presets: the width of each character of a name")
    a.label("pick_nav")
    a.data(pick_nav(), "tuning page: the item up, down, left, right of each item (FEh: the entry selected last)")
    a.label("tune_presets")
    a.data(b"".join(struct.pack("<%dh" % PRESET_VALUES, *vals) for _, vals in TUNE_PRESETS),
           "tuning presets: the eight values of " + ", ".join(name for name, _ in TUNE_PRESETS))
    tab = limit_table()
    a.label("tune_limit_rows")
    rows, off = b"", 0
    for steps in tab:
        rows += struct.pack("<2H", len(steps) - 1, off)
        off += len(steps) * len(LIMIT_CHANNELS)
    a.data(rows, "Am Limit: per row the last grid step and the offset of its block in tune_limit_tab")
    a.label("tune_limit_tab")
    a.data(b"".join(struct.pack("<%db" % len(LIMIT_CHANNELS), *pts) for steps in tab for pts in steps),
           "Am Limit: points of %s per grid step of every row" % ", ".join(LIMIT_CHANNELS))
    for label, value in (("glow_x0", GLOW_BOX[0] - GLOW_GROW), ("glow_xw", GLOW_BOX[2] - GLOW_BOX[0] + 2 * GLOW_GROW),
                         ("glow_y0", GLOW_BOX[1] - GLOW_GROW), ("glow_yw", GLOW_BOX[3] - GLOW_BOX[1] + 2 * GLOW_GROW),
                         ("hole_r", HOLE_RADIUS), ("hole_reach", SPEC_LEN[PU_HOLE][2]), ("hole_high", HOLE_HIGH), ("hole_slope", HOLE_SLOPE), ("hole_gap", HOLE_DROP_GAP),
                         ("drop_kart", CUBE_KART / SIZE_STD), ("item_never", ITEM_NEVER),
                         ("item_pct", 0.01), ("spin_burned", SPIN_BURNED), ("hole_rate", HOLE_ANIM_RATE), ("item_one", 1.0), ("deep_room", DEEP_ROOM),
                         ("owner_grace", OWNER_GRACE), ("owner_far", OWNER_FAR),
                         ("pic_size", PIC_SIZE), ("pic_mid", 400.0), ("pic_down", PIC_DOWN),
                         ("cube_kart", CUBE_KART), ("cube_h", KITEM_CENTRE_H), ("back_gap", BACK_GAP),
                         ("hole_snd_k", HOLE_SND_SILENT / HOLE_SND_LEN), ("hole_snd_late", HOLE_SND_LATE),
                         ("rocket_small", ROCKET_SMALL), ("rocket_radius", ROCKET_RADIUS), ("rocket_reach", ROCKET_REACH), ("rocket_flat", 0.25),
                         ("cube_corner5", ITEM_CORNER[PU_FAKE]), ("cube_corner6", ITEM_CORNER[PU_XFIELD])) \
            + tuple(("reach%d" % kind, SPEC_LEN[kind][2]) for kind in sorted(SPEC_LEN) if kind != PU_BALL) \
            + tuple(("cube_half%d" % kind, ITEM_HALF[kind]) for kind in ITEM_CUBE):
        a.label(label)
        a.data(struct.pack("<f", value), "Items (#43): %s %g" % (label, value))
    a.label("fall_hit_len")
    a.data(struct.pack("<%df" % (2 * CHARS), *(HOLE_ANIM_RATE * hit_time(kind, c) for kind in (PU_FAKE, PU_HOLE) for c in range(CHARS))),
           "a hit during a fall: the spin and the Wurfloch's drop per character, on the clock of the drop")
    a.label("glow_uv")
    a.data(struct.pack("<4f", *GLOW_UV), "Items (#43): the glow's UV rectangle (the white middle of the minimap line)")
    a.label("tune_info_texts")
    a.data(struct.pack("<%dH" % len(TXT_INFO), *TXT_INFO), "text ids of the explanations of rows 1..%d" % len(TXT_INFO))
    a.label("tune_apply_table")
    a.data(b"".join(struct.pack("<BH", n, off) for n, off in TUNE_APPLY) + b"\0",
           "tuning: value number and the car field it scales")
    a.label("kart_scale_table")
    a.data(b"".join(struct.pack("<HBB", off, n, f) for off, n, fs in KSIZE_SCALED for f in fs) + b"\0\0",
           "kart size: the car values and their factors (offset, floats, 0 = x size, 1 = / size, 2 = x Stärke)")
    for label, text in (("upd_kernel32", "kernel32.dll"), ("upd_create_thread", "CreateThread"),
                        ("upd_agent", UPD_AGENT), ("upd_host", UPD_HOST), ("upd_get", "GET"),
                        ("upd_path", UPD_PATH), ("upd_pattern", UPD_PATTERN), ("upd_open", "open"),
                        ("upd_url", UPD_URL)):
        a.label(label)
        a.data(text.encode() + b"\0", "update check: " + text)
    for label, text in (("rec_marker", REC_MARKER), ("rec_file", REC_FILE), ("rec_args", REC_ARGS),
                        ("rec_dir", REC_DIR)):
        a.label(label)
        a.data(text.encode() + b"\0", "race recorder with the game: " + text)
    a.data(UPD_TEST_MARK, "update check: the mark of the switch below (test builds set it to 0)")
    a.label("upd_enabled")
    a.data(b"\1", "update check: 1 = ask GitHub")
    signature = SIGNATURE_PREFIX + b" " + (version or PATCH_VERSION).encode() + b"\0"
    a.data(signature, "signature")
    a.label("v11_file")
    a.data(V11_FILE, "a file that differs between the data versions")
