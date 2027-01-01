"""The patch sites: every change of the original exe's own bytes, most of them a call or a
jump into the new code.
"""
import struct

from .asm import _le
from .consts import *
from .geo_driver import GEO_HOOK, GEO_HOOK_ORIG, GEO_LINE_HOOK, GEO_LINE_ORIG


def _le_float(value):
    """The bytes of a float as spaced hex."""
    return struct.pack("<f", value).hex(" ")


def site_patches(labels):
    """(va, original bytes, new bytes, description) for everything outside the new section."""
    L = labels
    P = []

    def rel(op, va, target):
        return bytes([op]) + struct.pack("<i", target - (va + 5))

    def call(va, orig_hex, label, what):
        orig = bytes.fromhex(orig_hex)
        new = rel(0xE8, va, L[label]) + b"\x90" * (len(orig) - 5)
        P.append((va, orig, new, what))

    def jump(va, orig_hex, label, what):
        orig = bytes.fromhex(orig_hex)
        new = rel(0xE9, va, L[label]) + b"\x90" * (len(orig) - 5)
        P.append((va, orig, new, what))

    def retarget(va, old_target, label, what):
        P.append((va, rel(0xE8, va, old_target), rel(0xE8, va, L[label]), what))

    def data(va, orig_hex, new_hex, what):
        P.append((va, bytes.fromhex(orig_hex), bytes.fromhex(new_hex), what))

    retarget(LOADPIC_CALL, LOADPIC_ORIG, "load_pic", "loading picture of the menu: the next challenge's track")
    for (va, name), old in zip(GREY_CALLS, (ADD_BUTTON, MENU_NAVIGATE)):
        retarget(va, old, name, "a locked championship's or track's start button takes no focus")
    jump(UPLOAD_SITE, UPLOAD_ORIG, "chres_click", "result list, item 1: no upload window; saves a challenge")
    for site in UPLOAD_DEAD:
        data(*site)
    call(PAUSE_SEL_HOOK, PAUSE_SEL_ORIG, "pause_sel", "pause page: the button for the next challenge")
    # record table slots
    call(0x004099A4, "C1 E7 06 03 FD", "hs_edi_ebp", "race start: phantom header slot")
    call(0x00412C59, "89 94 B7 A0 00 00 00", "hsv_tt_store", "time trial highscore: the version with the character")
    call(0x00412E8F, "8B 44 BB 58 89 44 B5 78", "hsv_ch_store", "championship highscore: the version with the character")
    call(0x0041C99D, "8B 84 8A D4 02 00 00", "hsv_char_browser", "highscore browser: best lap's character, byte 0")
    call(0x004209A5, "8B 8C B8 D4 02 00 00", "hsv_char_rows", "highscore rows: the character, byte 0")
    call(0x00423D36, "8B 94 8D D4 02 00 00", "hsv_char_result", "result list: best lap's character, byte 0")
    call(0x00420F4D, "8B 57 64 8B 4C 24 14", "hsv_char_champ", "championship rows: the character, byte 0")
    retarget(0x004208F1, 0x00494E70, "hsv_tt_name", "highscore rows: the name, with the version (HSV_LISTS)")
    retarget(0x00420E68, 0x00494E70, "hsv_ch_name", "championship rows: the name, with the version (HSV_LISTS)")
    call(0x00420A11, "8B 4C 24 14 38 9C 39 98 01 00 00", "hsv_tt_grey", "highscore rows: an old entry in grey (HSV_LISTS)")
    call(0x00420FAA, "8B 44 24 10 8B 4C 24 18", "hsv_ch_grey", "championship rows: an old entry in grey (HSV_LISTS)")
    retarget(RL_ROWS_CALL, TT_ROWS, "rl_rows", "result list: the row of the driver chosen in green")
    call(RL_STEP_HOOK, RL_STEP_ORIG, "rl_step", "result list: seven rows stand closer")
    jump(RL_OWN_HOOK, RL_OWN_ORIG, "rl_own", "result list: the seventh row, the driver's best time")
    retarget(0x00412F74, STR_FORMAT, "ph_scan_fmt", "phantom scan: the presets' file names")
    retarget(0x0040C41B, STR_FORMAT, "ph_import_fmt", "phantom import: a preset's phantom to its file")
    call(0x00412A9E, "C1 E2 06 03 D6", "hs_edx_esi", "time trial: is new highscore")
    call(0x00412B0B, "C1 E1 06 03 D1", "hs_ecx_into_edx", "time trial: insert highscore")
    call(0x0041C788, "C1 E1 06 03 CA", "hs_ecx_edx", "highscore browser: best lap")
    call(0x0041C816, "C1 E2 06 03 D1", "hs_edx_ecx", "highscore browser: best lap holder")
    call(0x0041C976, "C1 E1 06 03 CA", "hs_ecx_edx", "highscore browser: character")
    call(0x00420817, "C1 E2 06 8D 3C 02", "hs_edx_eax_to_edi", "time trial highscore rows")
    call(0x00423B2F, "C1 E2 06 03 D0", "hs_edx_eax", "result page: best lap")
    call(0x00423BCE, "C1 E0 06 03 C1", "hs_eax_ecx", "result page: best lap holder")
    call(0x00423D2C, "C1 E1 06 03 CA", "hs_ecx_edx", "result page: character")
    call(0x00412D0F, "8D 04 80 8D 0C 81", "champ_index_ecx", "championship: is new highscore")
    call(0x00412D9B, "69 C9 8C 00 00 00", "champ_offset_ecx", "championship: insert highscore")
    call(0x00420DDA, "69 D2 8C 00 00 00", "champ_offset_edx", "championship highscore rows")

    # AI tables / engine sound / physics
    retarget(0x0043A504, LS_GET, "ai_class_clamp", "AI speed factors: clamp class")
    retarget(0x0043A5BB, LS_GET, "ai_class_clamp", "AI target ranking: clamp class")
    call(0x0043A5CA, "D8 4C 90 54 8B 46 10", "ai_throttle", "AI throttle: 200 cc, 250 cc and 'Gegner' catch up")
    call(0x0043AB69, "D9 44 24 20 D8 B6 BC 00 00 00", "ai_out", "AI throttle sense: no wheelies, no gas in the air; a finished kart's run-out")
    # a finished kart drives on RUNOUT_M metres before the stock brake: call runout, je to the brake
    P.append((RUNOUT_SITE, bytes.fromhex("83 F8 03 74 43 83 F8 04 74 3E"),
              rel(0xE8, RUNOUT_SITE, L["runout"]) + b"\x74" + bytes([RUNOUT_BRAKE - (RUNOUT_SITE + 7)]) + b"\x90" * 3,
              "AI: a finished kart drives on before it brakes (run-out)"))
    call(0x0043A5E5, "68 20 03 00 00 E8 E1 7C 05 00 83 C4 04", "ai_item_chance",
         "AI fires its power-up with the same chance per second at any frame rate")
    jump(GEO_HOOK, GEO_HOOK_ORIG, "geo_ai", "AI: corner speed from the track's centre line (geometric driver)")
    jump(GEO_LINE_HOOK, GEO_LINE_ORIG, "geo_line", "AI path planner: a line to the inside of the bends")
    jump(CHAMP_RECT_HOOK, CHAMP_RECT_ORIG, "champ_rect", "championship page: the picture on the left while the page has 'Gegner'")
    jump(0x0043996A, "D9 5C 24 54 D9 44 24 50", "geo_obst",
         "AI path planner: a larger obstacle box for a slow kart ahead (learned driver; off by default)")
    jump(0x0043A708, "8B 4E 10 8B 81 D0 02 00 00", "geo_watch",
         "AI: a kart without progress for 5 s goes back to the road (200 cc, 250 cc, tuning class)")
    # the two places that make one: a computer kart at the race start, the player's kart at the finish
    for size, ctor in ((0x0040976D, 0x004097A7), (0x00406CD7, 0x00406D0F)):
        data(size, "68 C0 00 00 00", "68 E0 00 00 00", "AI controller: 32 bytes more (the watch's place and time, the time on its back, the route)")
        retarget(ctor, 0x0043ABE0, "route_ctor", "AI controller: the added fields of the routes start at 0")
    retarget(0x00439F08, 0x00439E50, "route_nodes", "AI path planner: the nodes of a kart on a shortcut (off by default)")
    jump(0x0042FC14, "8B 44 BC 18 53", "engine_sound", "engine sample selection")
    jump(0x00437724, "8B 40 10 3B C3", "class_factor", "class factor table")
    call(0x0043F7F4, "D8 8F 68 02 00 00", "pull_mul", "drive torque: pull of the class")
    call(0x0043FAFF, "D8 8F 68 02 00 00", "pull_mul", "traction limit: pull of the class")
    call(0x0043F7A1, "D8 B7 6C 02 00 00", "speed_div", "engine speed: Tempo above 100 % raises the computer karts' top speed")
    call(0x0043FCE0, "D9 87 64 02 00 00", "downforce_cap", "downforce: limited in the tuning class")

    # phantom header scan
    jump(0x0041304E, "83 F8 40 C7 44 24 34 0F 00 00 00", "phantom_inner_limit", "phantom scan: slots per class")
    jump(0x0041306B, "83 F9 03 8B D7 0F 8C E2 FE FF FF", "phantom_outer_next", "phantom scan: fourth to sixth class")

    # engine class menu: two more entries, so the rows move closer to the top
    def push_imm(va, old, new, what):
        data(va, "68 " + _le(old), "68 " + _le(new), "engine menu: " + what)

    jump(0x0041B3F4, "53 8D 84 24 E8 08 00 00", "engine_menu_item", "engine menu: add the 200 cc, 250 cc and tuning entries")
    push_imm(0x0041B3FC, 0x14F, TXT_BACK, "'Zurück' comes from the patch's text %d (335 is '200 cc' now)" % TXT_BACK)
    push_imm(0x0041B448, 0x150, TXT_HINT, "the hint comes from text 342 (336 and 337 are class names now)")
    push_imm(0x0041B0ED, 200, MENU_Y_HEADING, "heading")
    push_imm(0x0041B48D, 240, MENU_Y_TOP_LINE, "upper separator")
    push_imm(0x0041B13C, 260, MENU_Y_CLASSES[0], "50 cc")
    push_imm(0x0041B19C, 300, MENU_Y_CLASSES[1], "100 cc")
    push_imm(0x0041B255, 300, MENU_Y_CLASSES[1], "100 cc, locked")
    push_imm(0x0041B2DC, 340, MENU_Y_CLASSES[2], "150 cc")
    push_imm(0x0041B395, 340, MENU_Y_CLASSES[2], "150 cc, locked")
    push_imm(0x0041B49A, 400, MENU_Y_LINE, "lower separator")
    push_imm(0x0041B45A, 430, MENU_Y_HINT, "hint text")
    push_imm(0x0041B40E, 520, MENU_Y_BACK, "'Zurück'")
    data(0x0041E1EF, "83 F8 03", "83 F8 06", "engine menu: items 1..6 select a class")
    data(0x0041E1F4, "83 F8 04", "83 F8 07", "engine menu: item 7 is 'back'")

    # tuning class: its own page between the class menu and the character menu, and the kart values
    retarget(0x0041E233, PAGE_SET, "class_selected", "engine menu: 'Tuning' opens the tuning page")
    retarget(0x00413E20, PAGE_BUILD_LAST, "page_build", "menu: builder of the tuning page")
    jump(INPUT_READ, "51 53 55 56 57", "read_hook", "input: held menu arrow keys repeat")
    retarget(KB_UPDATE_CALL, KB_UPDATE, "kb_sync", "input: no key press from the loading (first frames)")
    retarget(SHOT_SITE, CAMERA_SHOW, "shot_show", "every picture on its way to the screen: the key F12 (screenshot), its note")
    retarget(MOUSE_UPDATE_CALL, MOUSE_UPDATE, "mouse_sync", "input: no mouse click from the loading (first frames)")
    jump(SND_HOOK, SND_ORIG, "snd_hook", "sound: count the menu's click and toggle sounds")
    retarget(0x004149B2, OPTIONS_UPDATE, "nav_first", "menu: left / right on buttons, read before every page input")
    retarget(0x004149EA, PAGE_UPDATE_MAIN, "nav_wrap", "menu: input of the tuning page and the own presets, left / right on buttons")
    retarget(0x004149CC, RESULT_UPDATE, "result_update", "menu: the name page renames an own preset")
    retarget(0x00421DA7, STRCHR, "name_char", "menu: the name page takes only digits for a seed")
    retarget(0x00437772, CAR_REBUILD, "tune_apply", "kart values of the tuning class")
    retarget(0x00409048, PHYS_INIT, "world_gravity", "race start: gravity of the tuning class")

    # winning championship 2 in 150 cc unlocks 200 cc, in 200 cc 250 cc, in 250 cc the tuning class
    data(0x00414571, "83 FF 02", "83 FF 05", "unlock chain: 200 cc, 250 cc and the tuning class")
    call(0x0041457A, "81 C7 48 02 00 00", "unlock_class_text", "unlock message for the tuning class")
    call(0x00414540, "81 C7 44 02 00 00", "unlock_text", "unlock message for championship 2 in 250 cc")
    # "Alles freigeschaltet": the class menu and the track lock (Meisterschaft 2, tracks 5-8) read
    # the progress through the switch; the unlock chain above keeps the real one
    call(0x0041B173, "8B 88 08 FD 00 00", "unlock_level", "class menu: 100 cc row reads the switch")
    call(0x0041B2B9, "83 B8 08 FD 00 00 02", "unlock_cmp2", "class menu: 150 cc row reads the switch")
    call(0x00413110, "85 90 0C FD 00 00", "unlock_test", "track lock: open while the switch is on")

    # highscore browser: the class row steps through the time trial lists (the presets' lists of
    # the tuning class included) or the championship lists, without the tuning class while locked
    NEXT = "8B 86 AC 01 00 00 40 99 B9 03 00 00 00 F7 F9 89 96 AC 01 00 00"       # class + 1 mod 3
    PREV = "8B 86 AC 01 00 00 83 C0 02 99 B9 03 00 00 00 F7 F9 89 96 AC 01 00 00"  # class + 2 mod 3
    jump(0x0041ED40, NEXT, "hsb_tt_click_next", "highscore browser: click on the class row's right arrow")
    jump(0x0041ED88, "8B 86 AC 01 00 00 83 C0 02 EB B4", "hsb_tt_click_prev",
         "highscore browser: click on the class row's left arrow")
    jump(0x0041EEAF, PREV, "hsb_tt_left", "highscore browser: left on the class row")
    jump(0x0041EF68, NEXT, "hsb_tt_right", "highscore browser: right on the class row")
    jump(0x0041F09C, NEXT, "hsb_ch_click_next", "championship lists: click on the class row's right arrow")
    jump(0x0041F0D4, PREV, "hsb_ch_click_prev", "championship lists: click on the class row's left arrow")
    jump(0x0041F1D2, PREV, "hsb_ch_left", "championship lists: left on the class row")
    jump(0x0041F28B, "8B 86 AC 01 00 00 40 99 B9 03 00 00 00 F7 F9 6A 1A 8B CE 89 96 AC 01 00 00",
         "hsb_ch_right", "championship lists: right on the class row")
    for va, _, _, _, orig in HSB_CLICKS:
        jump(va, orig, "hsb_click_%X" % va, "highscore pages: a click on an arrow, the class stops at its ends")
    for va, _, _, _, orig in HSB_SIDES:
        jump(va, orig, "hsb_side_%X" % va, "highscore pages: left or right, the class stops at its ends")
    # its row "Rangliste" / "Pro Fahrer" in place of the dead button "Lade Phantom Kart" (item 2; payload/driver_list.py)
    jump(0x0041C146, "53 8D 84 24 EC 07 00 00", "hsb_view_item", "highscore browser: the row of the view in place of 'Lade Phantom Kart'")
    jump(0x0041C291, "68 73 01 00 00", "hsb_view_head", "highscore browser: the head of the names")
    jump(0x0041C32B, "53 8D 84 24 3C 09 00 00", "hsb_view_char", "highscore browser: the head of the characters")
    jump(0x0041C3D0, "8D 94 24 D8 0B 00 00 89 54 24 14", "hsb_view_table", "highscore browser: the rows of the drivers")
    jump(0x0041ED93, "6A 06 E8 76 21 FF FF", "hsb_view_click", "highscore browser: click on the view's row (was: open the server's page)")
    P.append((0x0041C0B7, bytes.fromhex("8B 86 AC 01 00 00 33 DB 53 05 4C 01 00 00"),
              rel(0xE8, 0x0041C0B7, L["hsb_tt_title"]) + bytes.fromhex("33 DB 53") + b"\x90" * 6,
              "highscore browser: the class row's text (the presets' lists, the hidden tuning class)"))
    P.append((0x0041CBE8, bytes.fromhex("8B 8E AC 01 00 00 53 81 C1 4C 01 00 00"),
              rel(0xE8, 0x0041CBE8, L["hsb_ch_title"]) + bytes.fromhex("53") + b"\x90" * 7,
              "championship lists: the class row's text (the hidden tuning class)"))
    # the class line of the championship result pages: the tuning class's preset, own "Gegner"
    # settings, right-aligned to the end of the line under it
    for va in RES_CLASS_SITES:
        retarget(va, STR_FORMAT, "res_class", "result pages: the class line (preset, own Gegner settings)")
    for va, x in zip(RES_CLASS_X_SITES, RES_CLASS_X_ORIG):
        data(va, "68 " + _le(x), "68 " + _le(RES_CLASS_RIGHT - 800), "result pages: the class line right-aligned")
    for va in RES_CLASS_LABEL_SITES:
        retarget(va, ADD_LABEL_XY, "res_class_label", "result pages: the class line, one line higher with two")
    # the game's bug: "Rennen wiederholen" after a new highscore kept the highscore music
    retarget(0x00421A3A, MUSIC_HIGHSCORE, "hs_music_on", "result pages: the highscore music, noted")
    jump(0x00421A0D, "C7 44 24 0C 03 00 00 00", "hs_retry", "result pages: a restart brings the track's music back")
    # the game's bug: a crash when the music changed while its timer was refilling it
    jump(MUSIC_FREE_SITE, "8B 46 40 83 C4 04", "music_free", "music: the timer stops before its buffer goes")

    # hidden side faces of the level (issue #32): a pass before the edge flags are built
    retarget(0x00408DBF, 0x004D1BE0, "road_flags", "race setup: remove the hidden side faces of level.bsp, the edge flags, one more edge off")
    # the points that hide_faces leaves of the faces are no triangles for the contacts any more (issue #32)
    jump(0x004D74A6, "8D 04 D2 8B 1E", "removed_skip", "contacts: a removed side face is not listed")
    # the seam between two road pieces does not push (issue #32): a contact at a switched-off edge gets
    # the triangle's own normal also when the axis was near the triangle's normal (seam_normal.asm)
    jump(0x004F5AFE, "66 C7 46 54 03 00 66 C7 46 56 00 00", "seam_mask", "contacts: which edge starts at each corner")
    jump(0x004EF9CC, "83 7C 24 10 02 75 78", "seam_a", "contacts: the edge the contact lies at, first shape")
    jump(0x004EFA2A, "83 7C 24 14 02 75 1A", "seam_b", "contacts: the edge the contact lies at, second shape")

    # issue #25: Haftung above 100 % does not lift the nose more than 100 % would
    retarget(0x0043FB71, 0x004D6A00, "drive_grip", "drive force: more grip does not lift the nose more")

    # lap count (issue #34): the start box counts a lap when the kart passed path progress 0 at
    # least once since the last lap (stock: exactly once), so a missed start box costs one lap,
    # not the rest of the race; the lap code then re-syncs the expected count
    data(0x0043068E, "0F 85 C6 00 00 00", "0F 8C C6 00 00 00", "lap count: jne -> jl")

    # the language of the texts: the loop over text-01.csv to text-99.csv loads the language files instead
    retarget(0x00491A96, STR_FORMAT, "lang_name", "texts: the name of a pass's language file")
    retarget(0x00491B0F, TEXT_PARSE, "lang_parse", "texts: drop what of a language file does not count")
    retarget(FONT_SCAN_CALL, FONT_SCAN, "font_scan", "fonts: add the letters with accents that they lack")
    retarget(FONT_PACK_CALL, FONT_PACK, "font_pack", "fonts: the space stays as wide as with the game's own letters")
    for site in FONT_FIND_CALLS:
        retarget(site, FONT_FIND, "font_find", "fonts: in Japanese a byte from 80h on is a kana, with a mark behind it another one")
    for site in FONT_WIDTH_CALLS:
        retarget(site, FONT_WIDTH, "font_width", "fonts: the mark behind a kana takes no room of its own")
    data(0x00491C7E, "83 F8 64", "83 F8 %02X" % (LANG_PASSES + 1), "texts: %d passes" % LANG_PASSES)

    # "60 FPS physics" switch
    jump(0x0043FB88, "D8 8C 24 E8 00 00 00", "suspension", "wheel spring/damper: optional 60 FPS reference step")
    data(0x0040318C, "88 5E 4C", "89 5E 4C", "new settings: clear the padding bytes that hold the switch")
    data(0x004206CD, "45 83 FD 08", "45 83 FD 07", "options menu: the stock loop stops after 'quality'")
    jump(0x004206F0, "53 8D 8C 24 A0 01 00 00", "options_items", "options menu: add the language, the switches and 'Zurück'")
    for row, (old, new) in enumerate(zip(OPTIONS_Y_STOCK, OPTIONS_Y)):
        slot = "C7 44 24 %02X " % (0x48 + 4 * row)
        data(0x00420328 + 8 * row, slot + _le(old), slot + _le(new), "options menu: row %d moves up to make room" % row)
    call(0x0041FB88, "8B 86 48 01 00 00", "options_select", "options menu: select on the new items")
    call(0x0041FD71, "8B 86 48 01 00 00", "options_left", "options menu: left flips the switch")
    call(0x0041FE2D, "8B B6 48 01 00 00", "options_right", "options menu: right flips the switch")

    # pause page: class, switch, tuning preset and values above the stock items, which move down
    jump(0x004142FC, "C7 86 44 01 00 00 FF FF FF FF", "pause_info", "pause page: class, switch, tuning values")
    call(HUD_X_SITE, HUD_X_ORIG, "hud_x", "race: lap, position and speed further right, clear of the large item icon")
    jump(HUD_SPEED_HOOK, "57 8D 4C 24 28", "hud_speed", "race: the speed below lap and position")
    jump(CH_GRID_HOOK, "8B 40 50 89 44 24 18", "ch_grid", "challenge: the grid at the challenge's start")
    for va, kind in PU_CREATE_CALLS:
        retarget(va, OBJ_CREATE, "pu_create%d" % kind, "power-ups: who fired it (kind %d)" % kind)
    for va, end, kind, orig, obj, car in PU_HIT_SITES:
        window = "50 " + " ".join(h for h, _ in orig) + " E8 ?? 8B C8 E8 ??"
        raw = bytes.fromhex("50" + "".join(h.replace(" ", "") for h, _ in orig)) \
            + rel(0xE8, va + 1 + sum(len(bytes.fromhex(h)) for h, _ in orig), MSG_NAME) + b"\x8B\xC8"
        raw += rel(0xE8, va + len(raw), MSG_SEND)
        assert va + len(raw) == end, (hex(va), window)
        jump(va, raw.hex(" "), "pu_hit%d" % kind, "power-ups: a hit for the stats (kind %d)" % kind)
    for va, label in zip(MSL_END_CALLS, ("pu_rocket_near", "pu_rocket_end")):
        retarget(va, GAME_ELEMENTS, label, "power-ups: a rocket ends (Entkommen)")
    jump(BOX_HOOK, "83 EC 24 56 57 8B F9", "pu_box", "power-ups: a fake box next to an item box")
    jump(ITEM_ROCKET_HOOK, ITEM_ROCKET_ORIG, "item_rocket", "items above 150 cc: the rocket's speed (#42)")
    jump(ITEM_ARM_HOOK, ITEM_ARM_ORIG, "item_arm", "items above 150 cc: the rocket's arm delay (#42)")
    data(HOLE_THROW_SITE, HOLE_THROW_ORIG, "68 " + struct.pack("<f", HOLE_THROW).hex(" ").upper(),
         "Wurfloch: thrown forward at %g (the game: 60), plus the kart's speed (hole_vel)" % HOLE_THROW)
    jump(HOLE_VEL_HOOK, HOLE_VEL_ORIG, "hole_vel", "Wurfloch: plus the thrower's velocity")
    jump(ITEM_BALL_HOOK, ITEM_BALL_ORIG, "item_ball", "items above 150 cc: the Glibberkugel's speed (#42)")
    jump(BOX_TAKE, "8B 48 24 89 4F 6C C6 47 68 00", "box_take", "Geschenkesammler: player 1 took an item box")
    # the page "Items" (#43, payload/items.py)
    call(ITEM_DRAW_STORE, ITEM_DRAW_STORE_ORIG, "item_got", "item draw: the item, then its variant (Items)")
    jump(ITEM_ACTIVATE, ITEM_ACTIVATE_ORIG, "item_act", "ActivatePowerUp: the held item's variant is in use now (Items)")
    call(ITEM_KEY_SITE, ITEM_KEY_ORIG, "fire_key", "the key that uses the item: up once between two uses of one item (Items, Anzahl)")
    call(ITEM_TAKE_SITE, ITEM_TAKE_ORIG, "item_gone", "an item is used: the kart keeps it while uses are left (Items, Anzahl)")
    for va, orig, kind, size in ITEM_ALLOCS:
        new = orig[:-2] + "%02X" % (size + ITEM_GROW) if orig.startswith("6A") else "68 " + _le(size + ITEM_GROW)
        data(va, orig, new, "item element (kind %d): %Xh bytes, + variant, owner and birth time (Items)" % (kind, size + ITEM_GROW))
    for va, label, what in SPEC_GS_CALLS:
        retarget(va, GS_GET, label, what + " of the item's variant (Items)")
    retarget(LOGO_READ_CALL, IMAGE_READ, "logo_read", "pictures: the word EXPERIMENTS on the logo of the main menu and the loading screens")
    for va, height, what in LOGO_CROPS:
        data(va, "68 " + _le_float(height), "68 " + _le_float(height * LOGO_CROP), "logo of the %s: without the word (rectangle)" % what)
    for va in LOGO_CROP_UV:
        data(va, "68 " + _le_float(1.0), "68 " + _le_float(LOGO_CROP / 2), "logo without the word (picture part)")
    retarget(LOGO_UV_CALL, RECT_SET, "logo_uv", "logo of the main menu: the copy with the word")
    retarget(MENU_ITEMS_CALL, MENU_ITEMS_DRAW, "menu_pics", "menu: the pictures of a page over its items")
    retarget(HUD_ICON_CALL, SPRITE_DRAW, "glow_icon", "HUD item icon: the mark of the item's variant (Items)")
    retarget(HUD_NUM_CALL, HUD_NUM_ORIG, "hud_num", "HUD item icon: how many times the item can be used (Items, Anzahl)")
    jump(GS_READ_END, GS_READ_END_ORIG, "items_gs_read", "karts.txt [PowerUpInfo] read: the strengths per item again (Items)")
    for va, kind, t in ITEM_HIT_SITES:                  # #43 point 3: "Treffer"
        call(va, ITEM_HIT_STORE + " " + _le(struct.unpack("<I", struct.pack("<f", t))[0]), "hit_t%d" % kind,
             "hit by item %d: the hit time of this race (Items, Treffer)" % kind)
    retarget(SPIN_STEP, ANIM_STEP, "spin_step", "the spin of a hit kart: longer or shorter (Items, Treffer)")
    retarget(HOLE_STEP, ANIM_STEP, "hole_step", "the drop into a Wurfloch: longer or shorter (Items, Treffer)")
    call(HOLE_SND_SITE, HOLE_SND_ORIG, "hole_snd", "the Wurfloch's hit sound: noted to start later when the drop is shorter (Treffer)")
    call(SND_VOICE_SITE, SND_VOICE_ORIG, "snd_skip", "sound engine, a voice played: the Wurfloch's hit sound from later in its sample")
    call(FALL_STORE, FALL_STORE_ORIG, "fall_t", "the drop off the track keeps the game's time (Items, Treffer)")
    call(BORDER_SITE, BORDER_ORIG, "border_drop", "a touch of the reset plane: not at once while a longer drop runs")
    call(KEY_SITE, KEY_ORIG, "key_reset", "the reset key: the kart drops first when it has a wait (Gegner, Reset-Taste)")
    call(XFIELD_FLAG_SITE, XFIELD_FLAG_ORIG, "xfield_flag", "an X-Feld's brake: not during a longer or shorter hit or fall")
    for va in HOLD_Y_SITES:
        call(va, HOLD_Y_ORIG, "hold_y", "a kart hit in a jump falls during a longer hit (Items, Treffer)")
    for kind, va, orig, back in LIFE_HOOKS:              # #43 point 4: "Liegezeit"
        jump(va, " ".join(h for h, _ in orig), "life_%d" % kind,
             "item %d's update: taken away when older than its Liegezeit (Items)" % kind)
    for va, kind, stock, special in SPEC_DROP:          # #43: a special item put farther back
        jump(va, "68 " + struct.pack("<f", stock).hex(" ").upper(), "spec_drop_%X" % va,
             "the drop of item %d: a special one farther back (Items)" % kind)
    jump(BALL_AHEAD_SITE, "68 " + struct.pack("<f", BALL_AHEAD).hex(" ").upper(), "ball_ahead",
         "a Glibberkugel thrown forward: farther before a big kart (Fahrer, Größe)")
    retarget(GRID_POINT_SITE, PATH_POINT, "grid_point", "a kart on the grid: the right way round at the lap line of a challenge")
    retarget(FIN_SITE, WORLD_RENDER, "finish_world", "behind the track: the finish line of a challenge")
    call(HOLE_GROW, HOLE_GROW_ORIG, "hole_box", "Wurfloch: the box of its drawing grows with it")
    call(HOLE_FACE, HOLE_FACE_ORIG, "hole_face", "Wurfloch: no walls in its drawing")
    call(HOLE_ABOVE, HOLE_ABOVE_ORIG, "hole_above", "Wurfloch: its drawing goes uphill too")
    jump(BALL_ROOM_HOOK, BALL_ROOM_ORIG, "ball_room", "Glibberkugel: only with a free body slot in the physics world")
    jump(ROCKET_UPDATE, ROCKET_UPDATE_ORIG, "rocket_step", "Lenkrakete's update: in short steps when it is faster or smaller (Items, Tempo)")
    call(ROCKET_LOCK_SITE, ROCKET_LOCK_ORIG, "rocket_lock", "Lenkrakete: with a target not slower than before")
    call(ROCKET_POS_SITE, ROCKET_POS_ORIG, "rocket_y", "Lenkrakete: a larger one drawn higher")
    retarget(ROCKET_AIM_SITE, VEC_LENGTH, "rocket_aim", "Lenkrakete: a larger one ends at its target, a smaller one nearer to its point")
    call(BALL_POS_SITE, BALL_POS_ORIG, "ball_y", "Glibberkugel: the drawn ball of every size on the road")
    data(BODY_SLOTS_SITE, "6A 64", "6A %02X" % BODY_SLOTS, "RwPhysics::Init: body slots %d (Glibberkugeln)" % BODY_SLOTS)
    data(BALL_FRONT_JE, BALL_FRONT_ORIG, "74 %02X" % (BALL_ROOM_HOOK - BALL_FRONT_JE - 2),
         "Glibberkugel: the front ball through ball_room too")
    jump(TROPHY_END_HOOK, "C7 86 48 01 00 00 9C FF FF FF", "trophy_end", "trophy page: the achievements a championship gave")
    jump(CH_FINISH_HOOK, "83 BE 64 02 00 00 03 0F 8C 71 02 00 00", "ch_finish",
         "challenge: finished after the challenge's stretch instead of 3 laps")
    jump(CH_LAPID_HOOK, "6A 64 52 89 78 34", "ch_lapid", "challenge: metres left instead of the lap (text)")
    jump(CH_LAPNUM_HOOK, "8B 54 8E 20 42", "ch_lapnum", "challenge: metres left instead of the lap (number)")
    call(CH_GHOSTCHAR_HOOK, CH_GHOSTCHAR_ORIG, "ch_ghostchar", "challenge: the phantom drives with who drove the best time")
    call(CH_GHOSTCAR_HOOK, CH_GHOSTCAR_ORIG, "ch_ghostcar", "challenge: ... after a restart too")
    jump(CH_RESULT_HOOK, CH_RESULT_ORIG, "ch_result", "challenge: the result overlay shows the time and the best of the day")
    jump(LAPS_TWO_HOOK, LAPS_TWO_ORIG, "laps_two", "result overlay of two players: the lines of another number of laps")
    jump(RS_HOOK, RS_ORIG, "rs_line", "result overlay: a line with this race (top speed, average, crashes, power-ups)")
    jump(CH_LIST_HOOK, CH_LIST_ORIG, "ch_list", "challenge: the result list without the highscore table")
    jump(CH_HUDBEST_HOOK, CH_HUDBEST_ORIG, "ch_hudbest", "challenge: the HUD's best time is the best of the day")
    jump(CH_HUDLAP_HOOK, CH_HUDLAP_ORIG, "ch_hudlap", "challenge: the next medal top right in place of the lap time, with gold no such line")
    jump(CH_HUDMED_HOOK, CH_HUDMED_ORIG, "ch_hudmed", "challenge: the next medal's time top right")
    retarget(CH_HUDTIME_CALL, HUD_TIME_TEXT, "ch_hudtime", "challenge: the next medal's time as the menu writes it")
    jump(CH_HUDBEAT_HOOK, CH_HUDBEAT_ORIG, "ch_hudbeat", "two players: the time to beat top right, or no such line")
    jump(DR_HUD_HOOK, DR_HUD_ORIG, "dr_hud", "challenge: the own best time of the driver top right when the best one is another driver's")
    for va, target, label in PH2_CALLS:
        retarget(va, target, label, "the second phantom's recorder beside the first one's")
    call(PH2_SHOWN_HOOK, PH2_SHOWN_ORIG, "ph2_shown", "the second phantom is drawn only with a recording")
    call(PH2_DOT_HOOK, PH2_DOT_ORIG, "ph2_dot", "... and has its dot on the minimap only then")
    jump(PH2_CAR_HOOK, PH2_CAR_ORIG, "ph2_car", "race start: a second phantom's car")
    call(TRAP_BOX_SITE, TRAP_BOX_ORIG, "trap_boxes", "challenge of two with traps: the first player has item boxes")
    jump(RACE_TICK_HOOK, RACE_TICK_ORIG, "race_tick", "the rear view in the countdown; challenge: the button behind the finish line, two players' clock")
    jump(FINISH_AI_HOOK, FINISH_AI_ORIG, "finish_ai", "the computer takes the kart at the finish line after a repeat too")
    jump(REAR_CAM_HOOK, REAR_CAM_ORIG, "rear_cam", "countdown: the rear view only, no other camera")
    jump(REAR_PLAYER_HOOK, REAR_PLAYER_ORIG, "rear_player", "split screen: no rear view for who has finished")
    jump(CH_HUDROW_HOOK, CH_HUDROW_ORIG, "ch_hudrow", "challenge: with gold the best time top right in the lap time's line")
    jump(CH_HUDLABEL_HOOK, CH_HUDLABEL_ORIG, "ch_hudlabel", "two players: the labels of the times top right further left, clear of the times")
    jump(CH_MAP_HOOK, "C7 44 01 F4 C0 C0 C0 FF", "ch_mapcol", "challenge: the stretch in colour on the minimap")
    for va in TOP_FIVE_CALLS:
        retarget(va, TOP_FIVE, "ch_top5", "challenge: no highscore entry")
    for k, (va, orig, _) in enumerate(CH_GHOST_HOOKS):
        jump(va, orig, "ch_ghost%d" % k, "challenge: no phantom of the track (daily: the phantom of the day)")
    for k, va in enumerate(CH_SAVE_HOOKS):
        jump(va, CH_SAVE_ORIG, "ch_save%d" % k, "challenge: settings.dat gets the player's own settings")
    for row, (y, new) in enumerate(zip(PAUSE_Y_STOCK[:5], PAUSE_Y_NEW)):
        slot = "C7 44 24 %02X " % (0x30 + 4 * row)
        data(0x00413E92 + 8 * row, slot + _le(y), slot + _le(new), "pause page: item %d moves" % row)
    for va, y, new in ((0x00413FE1, PAUSE_Y_STOCK[5], PAUSE_Y_NEW[5]), (0x0041405B, PAUSE_Y_STOCK[5], PAUSE_Y_NEW[5]),
                       (0x004140D2, PAUSE_Y_STOCK[6], PAUSE_Y_NEW[6])):
        data(va, "68 " + _le(y), "68 " + _le(new), "pause page: button at %d moves" % y)

    # phantom karts
    # The stock game compares the id in a phantom file with its own and skips the file
    # if they are equal: it never shows a ghost that was recorded on the same PC.
    data(0x00409BAF, "74 1E", "90 90", "race start: load the phantom even if it is from this PC")
    data(0x0040736E, "74 1E", "90 90", "race restart: load the phantom even if it is from this PC")
    data(0x0040C406, "0F 84 C1 00 00 00", "90 90 90 90 90 90", "phantom import (MHK2-XXL.exe file.mhk2): accept own files")
    # The replay's spline ran one recorded frame (about 0.2 s) behind (PHANTOM_SPLINE_FIRST)
    data(PHANTOM_SPLINE_VA, "BF " + _le(PHANTOM_SPLINE_FIRST_STOCK & 0xFFFFFFFF),
         "BF " + _le(PHANTOM_SPLINE_FIRST & 0xFFFFFFFF), "phantom replay: the spline from frame i to i+1, not i-1 to i")
    jump(PHANTOM_RUN_ON_VA, PHANTOM_RUN_ON_ORIG, "ph_run_on", "phantom replay: drives on across the line after its last frame")
    jump(PHANTOM_REFLECT_VA, PHANTOM_REFLECT_ORIG, "ph_reflect", "phantom replay: the point behind the last frame continues the path")
    jump(0x00406C69, "8B 45 00 6A 6C", "phantom_stamp", "time trial finish: clean header, player name")
    retarget(0x00406C91, FILE_CLOSE, "phantom_promote", "time trial finish: a faster run becomes the phantom")
    retarget(0x00422340, HIGHSCORE_INSERT, "name_confirm", "name entry: remember the name, add it to this run's phantom")
    retarget(0x00420B70, STR_ASSIGN, "phantom_row_name", "highscore lists: name of the phantom's driver")
    retarget(0x0046F857, SETTINGS_LOAD, "version_detect", "startup: new phantoms say V1.1 with the V1.1 data")
    jump(V11_MOUNT_HOOK, "8D 4C 24 28 8B D8", "v11_mount", "startup: mount mhk2-01.dat only with the switch 'V1.1-Daten'")
    more_karts_sites(L, P, rel)
    kart_size_sites(L, P, rel)
    return P


def kart_size_sites(L, P, rel):
    """The size of a kart (#41 point 4, "Größe" of "Fahrer"; payload/kart_size.py)."""
    P.append((GRID_LEN_SITE, rel(0xE8, GRID_LEN_SITE, TRACK_LEN), rel(0xE8, GRID_LEN_SITE, L["kart_grid_len"]),
              "start grid: more room for large karts (kart_grid_len)"))
    for va in KSIZE_FRAME_SITES:
        P.append((va, rel(0xE8, va, RW_FRAME_ROTATE), rel(0xE8, va, L["kart_frame"]),
                  "car update: the model's root frame turned, then scaled to the kart's size (kart_frame)"))
    P.append((KSIZE_LOD_SITE, rel(0xE8, KSIZE_LOD_SITE, FRAME_COPY), rel(0xE8, KSIZE_LOD_SITE, L["kart_lod"]),
              "car update: the LOD model's root frame placed, then scaled to the kart's size (kart_lod)"))
    P.append((KSIZE_MASS_SITE, rel(0xE8, KSIZE_MASS_SITE, BODY_MASS), rel(0xE8, KSIZE_MASS_SITE, L["kart_box"]),
              "Car load: mass and inertia, then the inertia of the kart's size (kart_box)"))
    orig = bytes.fromhex(KSIZE_DRAG_BYTES)
    P.append((KSIZE_DRAG_SITE, orig, rel(0xE8, KSIZE_DRAG_SITE, L["kart_drag"]) + b"\x90" * (len(orig) - 5),
              "kart forces: the surface's drag times the kart's size (kart_drag)"))
    P.append((KSTEER_SITE, bytes.fromhex(KSTEER_BYTES), rel(0xE8, KSTEER_SITE, L["kart_steer"]) + b"\x90",
              "kart steering: the tangent of the wheel angle times the kart's size (kart_steer)"))
    for va, old, label, what in ((KCAM_FOCUS_SITE, VEC_ADD, "cam_focus", "the focus point"),
                                 (KCAM_OFFSET_SITE, VEC_COPY, "cam_offset", "the offset behind the kart"),
                                 (KCAM_LENGTH_SITE, VEC_LENGTH, "cam_length", "the longest distance")):
        P.append((va, rel(0xE8, va, old), rel(0xE8, va, L[label]),
                  "driver camera: %s times the size of the followed kart (%s)" % (what, label)))
    P.append((KCAM_BALL_SITE, rel(0xE8, KCAM_BALL_SITE, CAM_BALL), rel(0xE8, KCAM_BALL_SITE, L["cam_ball"]),
              "driver camera: the ball that keeps it near, smaller for a small kart (cam_ball)"))
    P.append((KCAM_GROW_SITE, bytes.fromhex(KCAM_GROW_BYTES), rel(0xE8, KCAM_GROW_SITE, L["cam_grow"]) + b"\x90",
              "driver camera: the way back after a wall times the size of a big kart (cam_grow)"))
    P.append((KCAM_NEAR_SITE, bytes.fromhex(KCAM_NEAR_BYTES), rel(0xE9, KCAM_NEAR_SITE, L["cam_near"]) + b"\x90",
              "driver camera: how near a wall brings it, times the size of a big kart (cam_near)"))
    P.append((UPRIGHT_SITE, bytes.fromhex(UPRIGHT_BYTES), rel(0xE8, UPRIGHT_SITE, L["upright_roll"]), "a kart below 50 %: more torque against rolling over (upright_roll)"))
    for va in CONTACT_SITES:
        P.append((va, bytes.fromhex(CONTACT_BYTES), rel(0xE8, va, L["contact_deep"]) + b"\x90",
                  "contacts of a kart: no water far below a big kart (contact_deep)"))
    for va in FILE_OPEN_CALLS:
        P.append((va, rel(0xE8, va, FILE_OPEN), rel(0xE8, va, L["track_file"]), "files of a track: as its variant wants them (track_file)"))
    P.append((MEMORY_SEEK_SITE, bytes.fromhex(MEMORY_SEEK_ORIG), b"\x90" * 4, "file in memory: a seek from the end stays at the end"))
    P.append((PATH_TURN_SITE, rel(0xE8, PATH_TURN_SITE, PATH_PAIR), rel(0xE8, PATH_TURN_SITE, L["track_turn"]), "track path: the other way or in the mirror (track_turn)"))
    P.append((WATER_SITE, rel(0xE8, WATER_SITE, EDGE_FLAGS), rel(0xE8, WATER_SITE, L["water_low"]),
              "track load: the invisible water of Sumpf and Ägypten lower (water_low)"))
    P.append((FINISH_SITE, rel(0xE8, FINISH_SITE, FINISH_TIMES), rel(0xE8, FINISH_SITE, L["finish_times"]),
              "race end: the times of the karts still on the road from their distance and pace (finish_times)"))
    P.append((PLANE_SITE, rel(0xE8, PLANE_SITE, EDGE_FLAGS), rel(0xE8, PLANE_SITE, L["plane_low"]),
              "track load: the catch plane of Sumpf lower under the low bridge, as the water (plane_low)"))
    spec = {va: kind for kind, va in SPEC_LEN_SITES.items()}
    for va, label, what in KITEM_LEN_SITES:
        if va == ROCKET_HIT_SITE:
            label, what = "rocket_hit", what + ", as large as the item's variant"
        if va in spec:                      # "Items" (#43): spec_len calls item_len_*, then the special reach
            label = "spec_len%d" % spec[va]
            what += ", as large as the item's variant"
        P.append((va, rel(0xE8, va, VEC_LENGTH), rel(0xE8, va, L[label]),
                  "%s, times the size of the kart (%s)" % (what, label)))
    for va, what in KITEM_ADD_SITES:
        P.append((va, rel(0xE8, va, VEC_ADD), rel(0xE8, va, L["kart_add"]),
                  "%s on a kart: its offset times the kart's size (kart_add)" % what))
    P.append((KITEM_SCALE_SITE, rel(0xE8, KITEM_SCALE_SITE, VEC_COPY), rel(0xE8, KITEM_SCALE_SITE, L["kart_copy"]),
              "the shield's scale times the kart's size (kart_copy)"))
    P.append((KITEM_LIGHT_SITE, bytes.fromhex(KITEM_LIGHT_BYTES),
              rel(0xE8, KITEM_LIGHT_SITE, L["kart_light"]) + b"\x90",
              "the siren's light of a car: its scale times the kart's size (kart_light)"))
    P.append((KSHADOW_SITE, bytes.fromhex(KSHADOW_BYTES), rel(0xE8, KSHADOW_SITE, L["kart_shadow"]) + b"\x90",
              "car update: the radius of the kart's shadow times its size (kart_shadow)"))
    P.append((KOBST_SITE, bytes.fromhex(KOBST_BYTES), rel(0xE8, KOBST_SITE, L["kart_obst"]) + b"\x90" * 3,
              "computer karts' planner: the box round another kart times its size (kart_obst)"))
    P.append((PLAN_ROOM_SITE, bytes.fromhex(PLAN_ROOM_BYTES), rel(0xE9, PLAN_ROOM_SITE, L["plan_room"]) + b"\x90" * 3,
              "computer karts' planner: a big kart keeps clear of the timber frames of Bergwerk (plan_room)"))


def more_karts_sites(L, P, rel):
    """More karts in a race (issue #16, the row "Karts" of "Gegner"; payload/karts.py)."""
    def call(va, orig_hex, label, what):
        orig = bytes.fromhex(orig_hex)
        P.append((va, orig, rel(0xE8, va, L[label]) + b"\x90" * (len(orig) - 5), what))

    call(LAP_PROG_SITE, "D9 9E 20 02 00 00", "lap_prog", "car update: karts behind the start line a lap less, the laps of the race")
    call(LAP_STORE_SITE, "D9 9C BE 2C 02 00 00", "lap_store", "car update: the time of a lap, also of a race of four or five")
    call(START_BOX_SITE, START_BOX_ORIG, "start_box", "box areas: the start box has no top, a kart over the line passes it too")
    call(ANIM_BUSY_SITE, "FF 50 60 84 C0", "anim_busy", "driver animation: a start animation ends far from the camera")
    call(LAND_AIR_SITE, "D9 86 B0 02 00 00", "land_air", "driver animation: a kart set back is free again when it lands")
    call(BACK_END_SITE, BACK_END_ORIG, "back_end", "reset car: the set-back ends the hit's time and an X-Feld's brake")
    call(0x00409443, "BE 07 00 00 00", "kart_count", "race start: the number of karts with computer karts (esi)")
    call(0x00450492, "E8 40 1F 11 00", "kart_seek", "archive read: no fseek when the file is already there")
    call(0x004504A3, "E8 1E 23 11 00", "kart_fread", "archive read: note where the read left the file")
    call(0x00437C61, "8B 34 38 03 C7 6B F6 07", "kart_item", "item box: the place scaled to 0..6 for the item sets")
    call(0x0040757E, "B9 07 00 00 00", "kart_ends", "championship race end: the times of at most km_n karts")
    call(FIN_PLACE_SITE, "E8 40 0F 03 00", "fin_place", "finish: the last place of a race boos, also in a small field")
    # the championship's characters (fn 0x4122E0): rand(7), and when that character is taken the
    # next free one in the list, so the one after a taken character came twice as often (with one
    # computer kart: the one after yours). Now it draws again (jmp back to push 7 / rand).
    P.append((CHAR_DRAW_SITE, bytes.fromhex("40 99"), bytes.fromhex("EB D2"),
              "championship characters: draw again when taken, every free character equally likely"))
    # the physics world's table of active objects holds the karts and the moving props (boxes,
    # the Glibberball): its size is RwPhysics::Init's vehicle count, 50 in the game. With 50 karts
    # nothing else could join, so room for KARTS_MAX karts and the game's 43 more.
    P.append((0x00468EA0, bytes.fromhex("6A 32"), bytes([0x6A, PHYS_OBJECTS]),
              "RwPhysics::Init: vehicles and active objects %d" % PHYS_OBJECTS))
    # every sample has the original sound buffer and 6 copies, one per kart: with more karts the
    # engine sounds took the 7 buffers from each other every frame and the player's went quiet.
    # Only the engine samples get one copy per kart: copies of all samples cost 3 s at the start.
    call(0x004864B8, "C7 44 24 14 06 00 00 00", "snd_copies", "SampleManager: copies of a sound buffer, one per kart for the engines")
    call(0x00419C2A, "81 C2 8C 00 00 00", "kart_finish", "finish message: a text for the places from 8 on")
    call(0x00409833, "E8 58 9F FF FF 8B 44 B8 58", "kart_char", "race start: a copy drives its slot's character")
    call(0x0043A488, "8B 91 04 03 00 00", "kart_strength", "computer kart: a copy has its slot's strength")
    call(0x0043A5A6, "8B 91 04 03 00 00", "kart_strength", "computer kart: a copy has its slot's strength (throttle)")
    call(0x00431F89, "8B BE 04 03 00 00 E8 3C F9 FC FF C6 44 38 48 00", "kart_flag",
         "car update: the players' byte per kart only for kart numbers 0..6")
    call(0x0040650D, "8B 4C 24 10 8B 34 08", "kart_grid", "championship grid: the standings of all karts")
    # kart sheet: call kart_sheet; test eax,eax; jle 0x42FFC7; nop
    P.append((0x0042FF65, bytes.fromhex("8B 86 04 03 00 00 3B C5 7E 58"),
              rel(0xE8, 0x0042FF65, L["kart_sheet"]) + bytes.fromhex("85 C0 7E 59 90"),
              "car load: a copy has its slot's kart sheet"))
    # GameMK2's planners [7] at +E8h -> km_planners (a section of its own)
    call(0x0040977A, "89 84 BE E8 00 00 00", "pl_set_edi_eax", "race start: planner of a computer kart")
    call(0x0040979D, "8B 94 B9 E8 00 00 00", "pl_get_edi_edx", "race start: planner of a computer kart")
    call(0x00409815, "8B 8C 88 E8 00 00 00", "pl_get_ecx_ecx", "race start: planner of a computer kart")
    call(0x00406C9F, "8B 84 9F E8 00 00 00", "pl_get_ebx_eax", "finish: planner of the player's kart")
    call(0x00406CE7, "89 84 9F E8 00 00 00", "pl_set_ebx_eax", "finish: planner of the player's kart")
    call(0x00406D05, "8B 8C 9F E8 00 00 00", "pl_get_ebx_ecx", "finish: planner of the player's kart")
    call(0x00406D3C, "8B 8C 9F E8 00 00 00", "pl_get_ebx_ecx", "finish: planner of the player's kart")
    call(0x00406F8C, "8D 9F E8 00 00 00", "pl_base_ebx", "race update: the planners")
    P.append((0x00406FB6, bytes.fromhex("83 FE 07"), bytes([0x83, 0xFE, KARTS_MAX]), "race update: all planners"))
    call(0x0040399E, "8D BE E8 00 00 00", "pl_base_edi", "race exit: the planners")
    P.append((0x004039A4, bytes.fromhex("BD 07 00 00 00"), b"\xBD" + struct.pack("<I", KARTS_MAX),
              "race exit: all planners"))
    call(0x004092EA, " ".join("89 8D %s" % _le(0xE8 + 4 * k) for k in range(7)), "pl_clear",
         "race start: no planners yet")
    P.append((0x0040760B, bytes.fromhex("33 F6 8D 59 74"), rel(0xE9, 0x0040760B, L["kart_ranks"]),
              "championship race end: every kart's place and time"))

    def retarget(va, old_target, label, what):
        P.append((va, rel(0xE8, va, old_target), rel(0xE8, va, L[label]), what))

    def rewire(va, label, what):            # a call that site_patches() already sends into the patch
        k = next(i for i, p in enumerate(P) if p[0] == va)
        P[k] = (va, P[k][1], rel(0xE8, va, L[label]), P[k][3] + "; " + what)

    # the championship of all karts and its result pages
    retarget(0x00421C04, 0x00421220, "kres_points", "result page 'Weiter': the points of all karts")
    retarget(0x00424196, 0x00421000, "kres_race", "race result page: the rows of a page of all karts")
    retarget(0x00424977, 0x004216F0, "kres_stand", "standings pages: the rows of a page of all karts")
    rewire(0x00413E20, "kres_build", "the result pages' buttons to page")
    rewire(0x004149CC, "kres_update", "the result pages' buttons to page")
    # the trophy page: the place among all karts (call kart_place; mov [esp+10h],eax; jmp 0x414371)
    va = 0x0041431C
    P.append((va, bytes.fromhex("33 ED BF FC 01 00 00 E8 68 F4 FE FF"),
              rel(0xE8, va, L["kart_place"]) + bytes.fromhex("89 44 24 10")
              + bytes([0xEB, 0x00414371 - (va + 11)]) + b"\x90", "trophy page: the place among all karts"))
    call(0x004143DA, "8D 87 30 02 00 00", "kart_place_title", "trophy page: a text from the eighth place on")
    call(0x0041444F, "8D 87 3A 02 00 00", "kart_place_comment", "trophy page: the comment from the eighth place on")
    retarget(0x00414409, GET_TEXT, "kart_place_text", "trophy page: the number of the place")
