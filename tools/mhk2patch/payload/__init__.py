"""The new code of the section .mod200: build_payload calls the parts in the order of their addresses.

Each part is a function emit_...(a) of one of the modules here: it writes its routines and
labels into the Asm it is given. The routines call each other by label, across the modules, and
the two passes of build_payload resolve labels that are defined further down (a.later, tdisp).

    common               helpers that more than one module uses; tune_base
    highscores           the highscore lists of the new classes and of the presets, the version in each entry
    phantoms             phantom files, own phantoms, the player's name in them, the data version
    classes              the engine class menu, the unlock chain
    opponents            the computer karts: Tempo, throttle sense, item boxes, the championship page's "Gegner"
    physics              class factor and pull, the tuning values in the kart, the 60 FPS physics
    powerups             faster items, power-up hits, the item boxes of Geschenkesammler
    presets              the tuning class's values, built-in and own presets, their texts
    tuning_pages         the tuning page, the edit page and "Gegner" as the menu builds them
    tuning_input         the input of those pages
    list_slots           the entries and own slots of the lists of "Fahrer" and "Items"
    chars_list           the two lists' page and input, the draw of "Zufall"
    limit                "Am Limit" and the top speed of a set of values
    routes               what the shortcuts of the computer karts ask: the switch, a kart's place, the movable things
    hud                  the speed in the race, the pause page's line
    menu                 the main menu, the name page, the result pages; text routines of all pages
    grid                 the tables: the cursor from cell to cell, open and closed cells, more steps at once
    hotkeys              the keys R and Entf: the selected value or the whole tab at random, as by default
    menu_input           held keys, no input from the loading, left / right on buttons, the click
    options              the settings page and its switches
    advanced             the page "Erweitert": "Tuning", "Gegner", "Items" with their values, all at random, all standard
    changes              ... the text of each of its rows: the other settings, the preset, what it does or changes
    own_names            the name page of an own preset: no name twice in one kind
    question_page        the question before a delete, an overwrite or a reset
    challenges           a challenge in the race: the stretch, HUD, result, pause page, phantom
    challenge_pages      the draw, the medal times, the challenge page
    challenge_list       the file of the saved challenges, a typed seed
    challenge_saved      ... one place per seed in their list, the row of the preset there
    challenge_list_page  the page of the saved challenges
    stats                the counters of a race, the achievements, the popup
    stats_finish         the end of a race for the stats
    stats_pages          the stats page, the page of achievements, the trophy page
    tabs                 the tabs "Tuning", "Gegner", "Items" behind "Erweitert"
    debug_hud            the debug display
    karts                more than 7 karts in a race (the row "Karts" of "Gegner"), the championship of all karts
    gegner_ach           the achievements of the settings of "Gegner" (1.14)
    kart_size            the size of a kart ("Größe" of "Fahrer"): its model, physics and camera
    items                the page "Items" in the race: respawn time, the draw of the variants, the HUD icon's mark,
                         the settings per item (draw, strengths, hit times), "Liegezeit" of placed items
    variants             the variants of each item: their storage, their values in the race, their steps
    pics                 pictures on the menu's pages
    tab_look             the places of a page's tabs, the lines between and below them
    themes               the symbols and colours of the level packs and the months (1.14)
    finish_line          the finish line of a challenge on the road (1.14)
    challenge_unlock     how far the challenges are open: the tabs, the seed, saving, the presets of two players
    challenge_levels     the levels and the levels of the month: their times, which are open
    challenge_level_page the tab Level
    challenge_week       the tab Täglich: the days of this week and of the last one, their times
    challenge_drivers    the best time of each driver in a challenge
    driver_trial         the best time and phantom of each driver in the time trial
    ach_lists            the achievements that follow from saved times and from the Mix presets (1.14)
    driver_list          ... their times in the highscores
    result_own           the driver chosen in the result list of the time trial
    second_phantom       the own best run of the driver chosen as a second phantom
    challenge_list_keys  the input that the tabs Level, Täglich and Gespeicherte have in common
    challenge_rows       the rows of their lists
    challenge_result     the lines of its result pages, for one player and for two
    challenge_two        two players one after the other: the round, its clock, the points
    traps                the first player's traps in a challenge of two players
    challenge_two_page   the page of a challenge of two players
    challenge_rules_page  its page "Regeln"
    challenge_map        the track's minimap on the challenge pages
    variants_page        the page of an item's variants
    items_list           the settings per item of "Items": its list of presets, the grid
    tour                 the walkthrough: the settings open step by step, its pages, the short tuning page
    water                the invisible water of Sumpf and the catch plane under its low bridge, lower in races
    finish_times         the times of the karts still on the road when the race ends
    update_check         the update check and its button
    laps                 the number of laps of a championship race
    language             the language of the texts: which files the game loads, the row "Sprache"
    font_letters         the letters with accents that the game's fonts lack, and the kana
    logo                 the word EXPERIMENTS on the main menu's logo and the loading screens
    screenshot           the key F12: the picture as a PNG file, the note, the hint on the start page (1.14)
    data                 the tables, numbers and strings behind the code
"""
from . import (
    ach_lists, advanced, changes, challenge_drivers, challenge_level_page, challenge_levels, challenge_list, challenge_list_keys, challenge_list_page, challenge_map, challenge_pages, challenge_result, challenge_rows, challenge_saved, challenge_rules_page, challenge_two, challenge_two_page, challenge_unlock, challenge_week, challenges, chars_list, classes, common, data,
    debug_hud, driver_list, driver_trial, finish_line, finish_times, font_letters, gegner_ach, highscores, hud, items, items_list, kart_size, language, laps, limit, list_slots, logo, menu,
    grid, hotkeys, menu_input, opponents, options, own_names, phantoms, physics, pics, powerups, presets, question_page, race_state, result_own, routes, screenshot, second_phantom, stats, tab_look,
    stats_finish, stats_pages, tabs, themes, tour, track_page, track_variants, traps, tuning_input, tuning_pages, update_check, variants, variants_page, water)
from ..asm import Asm, emit_table
from ..consts import HSV_ALL, KART_MEM, section_size
from .karts import emit_long_grid, emit_more_karts
from ..geo_driver import GEO_DRIVER
from ..hide_faces import HIDE_FACES
from ..seam_normal import SEAM_NORMAL
from ..track_mod import TRACK_MOD


def build_payload(base, factors, pulls, known=None, version=None, hsv_all=HSV_ALL, crash_log=False):
    """Assemble the new code. Returns (bytes, listing, labels).

    `factors` are the class factors of 200 cc and 250 cc, `pulls` their pull factors, `hsv_all`
    is for test builds (--hs-version-all), so is `crash_log` (--crash-log). The parts are emitted in this order, one behind the
    other; a new part can go anywhere, but moving one changes every address behind it.
    The code refers to data that is emitted behind it. `known` holds the label
    addresses of a first pass, so the second pass can fill those references in.
    """
    a = Asm(base, known)
    common.emit_tune_base(a)
    highscores.emit_rows(a)
    highscores.emit_versions(a, version)
    highscores.emit_browser(a)
    highscores.emit_result_class(a)
    highscores.emit_music(a)
    highscores.emit_champ_tables(a)
    opponents.emit_tempo(a)
    opponents.emit_per_char(a)
    opponents.emit_chars_equal(a)
    opponents.emit_throttle_sense(a)
    opponents.emit_item_rate(a)
    opponents.emit_box_aim(a)
    opponents.emit_plan_room(a)
    routes.emit_routes(a)
    emit_table(a, "geo_ai", GEO_DRIVER)             # the computer karts' geometric driver
    emit_table(a, "hide_faces", HIDE_FACES)         # removes the covered side faces of level.bsp
    emit_table(a, "seam_mask", SEAM_NORMAL)         # no push from the seam between two road pieces (#32)
    emit_table(a, "track_mod", TRACK_MOD)           # the track variants: changes a track's files as they are read
    track_variants.emit_track_variants(a)
    track_page.emit_track_page(a)
    track_page.emit_track_input(a)
    physics.emit_engine_sound(a)
    physics.emit_class_factor(a)
    powerups.emit_faster_items(a)
    physics.emit_pull(a)
    physics.emit_grip(a)
    physics.emit_downforce(a)
    phantoms.emit_header_scan(a)
    classes.emit_class_menu(a)
    classes.emit_unlock_messages(a)
    presets.emit_own_presets(a)
    presets.emit_preset_names(a)
    presets.emit_value_texts(a)
    menu.emit_text_helpers(a)
    tuning_pages.emit_page_builder(a)
    classes.emit_class_page(a)
    opponents.emit_champ_page(a)
    menu.emit_main_page(a)
    menu.emit_name_page(a)
    own_names.emit_own_names(a)
    tuning_pages.emit_edit_page(a)
    tuning_pages.emit_chars_page(a)
    chars_list.emit_figl_page(a)
    hud.emit_pause_info(a)
    menu.emit_action_pressed(a)
    limit.emit_limit(a)
    limit.emit_top_speed_text(a)
    limit.emit_top_speed(a)
    hud.emit_speed(a)
    challenges.emit_race(a)
    challenges.emit_hud(a)
    challenges.emit_result(a)
    challenges.emit_date(a)
    challenges.emit_pause(a)
    challenges.emit_pause_next(a)
    challenges.emit_ghost_and_swap(a)
    challenge_list.emit_file(a)
    challenge_list.emit_save_delete(a)
    challenge_saved.emit_saved(a)
    challenge_saved.emit_saved_best(a)
    challenge_saved.emit_saved_mix(a)
    challenge_list.emit_seed(a)
    challenge_list_page.emit_list_page(a)
    challenge_list_keys.emit_list_keys(a)
    question_page.emit_question_page(a)
    challenge_list_page.emit_list_input(a)
    challenge_list_page.emit_seed_page(a)
    stats.emit_counters(a)
    stats.emit_frame(a)
    stats.emit_race_achievements(a)
    stats.emit_popup(a)
    debug_hud.emit_debug_hud(a)
    stats_finish.emit_finish(a)
    gegner_ach.emit_gegner_ach(a)
    stats_pages.emit_trophy_and_highscore_pages(a)
    powerups.emit_fired(a)
    powerups.emit_hit(a)
    powerups.emit_rocket_and_boxes(a)
    powerups.emit_rocket(a)
    powerups.emit_rocket_floor(a)
    stats_pages.emit_stats_page(a)
    stats_pages.emit_ach_page(a)
    stats_pages.emit_input(a)
    challenge_pages.emit_draw(a)
    challenge_pages.emit_pages(a)
    challenge_pages.emit_mode_tab(a)
    challenge_pages.emit_rows(a)
    challenge_pages.emit_offers(a)
    challenge_pages.emit_input(a)
    challenge_map.emit_map(a)
    challenge_levels.emit_levels(a)
    challenge_levels.emit_level_file(a)
    challenge_levels.emit_level_scan(a)
    ach_lists.emit_ach_lists(a)
    challenge_unlock.emit_unlock(a)
    challenge_rows.emit_rows_of_list(a)
    challenge_level_page.emit_level_page(a)
    challenge_level_page.emit_level_input(a)
    challenge_week.emit_week(a)
    challenge_week.emit_week_page(a)
    challenge_week.emit_week_input(a)
    challenge_drivers.emit_drivers(a)
    challenge_drivers.emit_driver_store(a)
    second_phantom.emit_second(a)
    driver_trial.emit_trial(a)
    driver_list.emit_driver_list(a)
    result_own.emit_result_own(a)
    challenge_two.emit_two_names(a)
    challenge_two.emit_two(a)
    challenge_two.emit_two_file(a)
    challenge_two.emit_two_race(a)
    challenge_result.emit_result_lines(a)
    race_state.emit_views(a)
    race_state.emit_fall_tick(a)
    race_state.emit_race_tick(a)
    traps.emit_traps(a)
    traps.emit_trap_file(a)
    challenge_two_page.emit_two_page(a)
    challenge_two_page.emit_two_input(a)
    challenge_rules_page.emit_rules_page(a)
    challenge_rules_page.emit_rules_input(a)
    update_check.emit_update_check(a, version)
    tuning_input.emit_rows_refresh(a)
    tuning_input.emit_chars_names(a)
    tuning_input.emit_chars_keep(a)
    for lst in list_slots.SLOT_LISTS:
        list_slots.emit_list_slots(a, lst)
    list_slots.emit_builtin_n(a)
    list_slots.emit_lists_changed(a)
    list_slots.emit_lists_defaults(a)
    presets.emit_own_slots(a)
    laps.emit_laps(a)
    list_slots.emit_slot_dispatch(a)
    chars_list.emit_random_preset(a)
    tuning_input.emit_tune_wrap(a)
    menu_input.emit_nav_wrap(a)
    menu_input.emit_grey(a)
    menu_input.emit_held_keys(a)
    menu_input.emit_load_input(a)
    menu_input.emit_read_and_click(a)
    tuning_input.emit_pick_input(a)
    tuning_input.emit_pick_values(a)
    chars_list.emit_figl_input(a)
    tuning_input.emit_pages_input(a)
    tuning_input.emit_edit_buttons(a)
    hotkeys.emit_hot_values(a)
    hotkeys.emit_hot_hint(a)
    hotkeys.emit_hot_input(a)
    opponents.emit_champ_input(a)
    advanced.emit_erw_texts(a)
    advanced.emit_erw_line(a)
    changes.emit_change_tools(a)
    changes.emit_change_lists(a)
    changes.emit_change_items(a)
    changes.emit_change_texts(a)
    changes.emit_change_emit(a)
    changes.emit_row_names(a)
    changes.emit_erw_rows(a)
    changes.emit_erw_wrap(a)
    advanced.emit_erw_all(a)
    tabs.emit_tabs_page(a)
    tabs.emit_tabs_input(a)
    advanced.emit_erw_question(a)
    tour.emit_tour_state(a)
    tour.emit_tour_win(a)
    tour.emit_tour_page(a)
    tour.emit_tour_tuning(a)
    menu.emit_result_input(a)
    physics.emit_phys60(a)
    options.emit_options_page(a)
    language.emit_lang_load(a)
    language.emit_lang_pick(a)
    font_letters.emit_font_letters(a)
    font_letters.emit_kana(a)
    phantoms.emit_stamp_promote(a)
    phantoms.emit_names(a)
    phantoms.emit_data_version(a)
    phantoms.emit_replay(a)
    emit_long_grid(a)
    kart_size.emit_kart_size(a)
    kart_size.emit_kart_camera(a)
    water.emit_water(a)
    water.emit_road_flags(a)
    water.emit_removed_skip(a)
    finish_times.emit_finish_times(a)
    items.emit_items_texts(a)
    items.emit_items_race(a)
    items.emit_items_special(a)
    items.emit_items_glow(a)
    items.emit_items_strengths(a)
    items.emit_items_hit(a)
    items.emit_items_life(a)
    items.emit_hole_look(a)
    items.emit_ball_room(a)
    items.emit_ball_y(a)
    variants.emit_vars_store(a)
    variants.emit_vnames(a)
    variants.emit_var_load(a)
    variants.emit_vars_race(a)
    variants.emit_var_steps(a)
    grid.emit_grid(a)
    grid.emit_key_step(a)
    pics.emit_pics(a)
    tab_look.emit_tab_place(a)
    tab_look.emit_tab_lines(a)
    themes.emit_themes(a)
    finish_line.emit_finish_line(a)
    variants_page.emit_vars_page(a)
    variants_page.emit_vars_input(a)
    variants_page.emit_vars_rename(a)
    variants_page.emit_vars_hot(a)
    items_list.emit_items_cells(a)
    items_list.emit_itml_page(a)
    items_list.emit_itml_input(a)
    items_list.emit_itemd_page(a)
    items_list.emit_itemx_page(a)
    logo.emit_logo(a)
    screenshot.emit_screenshot(a)
    screenshot.emit_shot_take(a)
    emit_more_karts(a, crash_log)                   # in front of the data, behind all other code
    data.emit_kart_data(a, factors, pulls)
    data.emit_stats_data(a)
    data.emit_debug_data(a)
    data.emit_challenge_data(a)
    data.emit_menu_data(a, version, hsv_all)
    language.emit_lang_data(a)
    font_letters.emit_font_data(a)
    tab_look.emit_data(a)
    tour.emit_tour_data(a)
    logo.emit_logo_data(a)
    themes.emit_data(a)
    finish_line.emit_data(a)
    screenshot.emit_data(a)
    # the writable section behind the code (KART_SECTION, added by patch_exe)
    mem = base + section_size(len(a.buf))
    for name, size in KART_MEM:
        a.labels[name] = mem
        mem += size
    code, listing = a.finish()
    if a.labels != a.known:
        # second pass: forward references are known now
        return build_payload(base, factors, pulls, dict(a.labels), version, hsv_all, crash_log)
    return code, listing, a.labels
