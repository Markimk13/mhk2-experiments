"""The race state's own rules (1.14, #45): the rear view during the countdown, no control behind the finish line, and in a
challenge "Rennen wiederholen" (with "Nächstes Level" or "Fertig") in place of the wait there; with two players also the clock of the turn.

Phases of the race state (+118h): 0 the camera before the countdown, 1 the countdown, 2 the race, 3 the way out, 4 behind the
finish, 5 the result pages.
"""
from ..consts import *
from .challenge_levels import near
from .common import *
from .items_list import f32
from .ops import at, ins

FRAME_TIME = 0xD4 + 0x20                         # [esp+0D4h] of the race update, behind a pushad


def emit_views(a):
    # The finish of a kart (FINISH_AI_HOOK; ebx = its number, esi = the kart, edi = the state, eax = its planner or 0, ebp = 2): the game gives
    # it to the computer only when it has no planner yet. "Rennen wiederholen" gives it back to the player and leaves the planner, so
    # from the second try on the player kept the control. Now the controller decides. It does not look back any more either.
    near(a, f"finish_ai:; mov byte [esi+{CAR_LOOKS_BACK}],0; test eax,eax; je finish_ai_new; mov ecx,[esi+{CAR_CONTROLLER}]; test ecx,ecx; je finish_ai_not; push eax; push ebp; call tune_base")
    t_lea(a, "eax", HUMAN_VT)
    near(a, "pop ebp; cmp eax,[ecx]; pop eax; jne finish_ai_not")
    a.jmp(FINISH_AI_HAVE)
    a.label("finish_ai_new")
    a.jmp(FINISH_AI_NEW)
    a.label("finish_ai_not")
    a.jmp(FINISH_AI_NOT)
    # The keys of the views (fn REAR_POLL; edi = the state), which race_tick asks in the countdown too: there only the rear view, the
    # camera stays the one behind the kart.
    ins(a, f"rear_cam:; cmp [edi+{RACE_PHASE}],1; je. rear_cam_not; mov eax,[esi]; mov ecx,[edi+0x28]")
    a.jmp(REAR_CAM_BACK)
    a.label("rear_cam_not")
    a.jmp(REAR_CAM_SKIP)
    # A player of the split screen who has finished (ebp = 0, 1): no view to choose any more. Clobbers eax, ecx.
    ins(a, "rear_player:; push ebp; mov ecx,ebp; call tune_base")
    t_mov(a, "eax", CAR_MANAGER)
    near(a, f"pop ebp; test eax,eax; je rear_player_on; mov eax,[eax+0x10]; mov eax,[eax+ecx*4]; mov eax,[eax+{CAR_STATE}]; cmp eax,3; jb rear_player_on; cmp eax,4; ja rear_player_on")
    a.jmp(REAR_PLAYER_SKIP)
    ins(a, "rear_player_on:; push ebp; lea eax,[esp+0x24]")                 # displaced
    a.jmp(REAR_PLAYER_BACK)


def emit_fall_tick(a):
    # race_tick, in a race where the sizes count: a kart that falls faster than FALL_SPEED (the bits of a negative float grow with
    # its amount) and is not set back already is. Clobbers eax, ebx, ecx, edx.
    ins(a, f"fall_tick:; cmp [ebp+{at(a, 'km_szon')}],0; je fall_tick_out")
    t_mov(a, "eax", CAR_MANAGER)
    ins(a, "test eax,eax; je fall_tick_out; mov ebx,[eax+0x10]; mov ecx,[eax+0x14]",
        f"fall_tick_next:; cmp ebx,ecx; jae fall_tick_out; mov eax,[ebx]; add ebx,4; cmp [eax+{CAR_VELOCITY + 4}],{f32(-FALL_SPEED)}; jbe fall_tick_next",
        f"cmp [eax+{CAR_ANIM}],{ANIM_BACK}; je fall_tick_next; mov byte [eax+{CAR_XFIELD_FLAG}],1; mov [eax+{CAR_HIT_T}],0; jmp fall_tick_next",
        "fall_tick_out:; ret")


def emit_race_tick(a):
    m = lambda name, off=0: at(a, name, off)
    # Every frame of the race state but the paused ones (RACE_TICK_HOOK; edi = the state, ebp = 2, [esp+0D4h] = the frame time).
    near(a, f"race_tick:; pushad; call tune_base; cmp [edi+{RACE_PHASE}],1; jne race_tick_ch; push [esp+{FRAME_TIME}]; mov ecx,edi")
    a.call(REAR_POLL)
    a.label("race_tick_ch")
    a.call("fall_tick")
    t_active(a)
    near(a, f"je race_tick_out; mov [ebp+{m('km_tprace')}],edi; mov eax,[edi+{RACE_PHASE}]; cmp [ebp+{m('km_tp')}],0; jne race_tick_two; cmp eax,4; jne race_tick_out; call race_pick; call race_press; jne race_tick_out; cmp [ebp+{m('km_racesel')}],0; je race_tick_again",
         # "Nächstes Level", as on the result page: the way out of the race, the challenge page starts it
         f"mov eax,[ebp+{m('km_racenext')}]; mov [ebp+{m('km_chnextk')}],eax; call ch_after_press; jmp race_tick_leave",
         "race_tick_again:; popad")                                         # as "Rennen wiederholen" of the pause page
    a.jmp(RACE_REPEAT)
    # Two players: the clock. The time is up before the green light: no new try, the turn ends (RACE_LEAVE).
    near(a, f"race_tick_two:; call trap_tick; cmp eax,3; je race_tick_out; cmp eax,2; jae race_tick_add; cmp [ebp+{m('km_tptaken')}],0; je race_tick_out",
         f"race_tick_add:; fld [ebp+{m('km_tptaken')}]; fadd [esp+{FRAME_TIME}]; fstp [ebp+{m('km_tptaken')}]",
         "cmp eax,2; jae race_tick_road; call tp_left; test eax,eax; jne race_tick_out", "race_tick_leave:; popad; mov esi,0x3F800000")
    a.jmp(RACE_LEAVE)
    # behind the finish line: the next try, or the end of the wait ("Fertig"); when the round is decided, the way out follows it
    near(a, f"race_tick_road:; cmp eax,4; jne race_tick_page; call race_press; jne race_tick_won; call race_again; jne race_tick_again; mov [edi+{RACE_FINISH_WAIT}],{f32(0.001)}",
         f"race_tick_won:; cmp [ebp+{m('km_tpwon')}],0; je race_tick_out; mov eax,[edi+{RACE_FINISH_WAIT}]; cmp eax,[esp+{FRAME_TIME}]; jle race_tick_leave; jmp race_tick_out",
         "race_tick_page:; cmp eax,5; jne race_tick_out; call tp_page_left",
         "race_tick_out:; popad; cmp [edi+0x118],ebp")                       # displaced
    a.jmp(RACE_TICK_BACK)
    # One player behind the finish line (edi = the race state): is there a next one, and is it open (ch_after)? Asked until the buttons show, when
    # everything of the race is booked; "Rennen wiederholen" is selected then. After it "menu left" / "menu right" select: the game reads both
    # only in the frame of the press, the stick too, so a direction held since before the finish does nothing. Clobbers eax, ecx, edx.
    near(a, f"race_pick:; cmp [edi+{RACE_FINISH_WAIT}],{f32(RACE_FINISH_TIME - RACE_PRESS_GUARD)}; jle race_pick_keys; mov [ebp+{m('km_racesel')}],0; call ch_after; call ch_after_grey; jne race_pick_open",
         f"or eax,-1; race_pick_open:; mov [ebp+{m('km_racenext')}],eax; ret", f"race_pick_keys:; cmp [ebp+{m('km_racenext')}],0; jle race_pick_out; call race_button; je race_pick_out")
    for sel, name in enumerate((STR_MENU_LEFT, STR_MENU_RIGHT)):
        t_lea(a, "eax", name)
        near(a, f"call tune_pressed; jne race_pick_not{sel}; cmp [ebp+{m('km_racesel')}],{sel}; je race_pick_not{sel}; mov [ebp+{m('km_racesel')}],{sel}; call pick_sound", f"race_pick_not{sel}:")
    ins(a, "race_pick_out:; ret")
    # "Equal": the button behind the finish line is there (race_button) and Enter or a click presses it (edi = the race state). Keeps eax.
    near(a, "race_press:; push eax; call race_button; je race_press_no")
    t_lea(a, "eax", STR_MENU_SELECT)
    near(a, "call tune_pressed; pop eax; ret", "race_press_no:; pop eax; test esp,esp; ret")
    # "Not equal": it is there: not in the first RACE_PRESS_GUARD seconds, because the key of the items is one of "menu select". Clobbers eax.
    near(a, f"race_button:; mov eax,[edi+{RACE_FINISH_WAIT}]; cmp eax,{f32(RACE_FINISH_TIME - RACE_PRESS_GUARD)}; jg race_button_no; cmp eax,{f32(0.01)}; jle race_button_no; test esp,esp; ret",
         "race_button_no:; xor eax,eax; ret")
    # "Not equal": another try is possible: always for one player; with two while there is time and the round is open. Clobbers eax.
    near(a, f"race_again:; cmp [ebp+{m('km_tp')}],0; je race_again_yes; cmp [ebp+{m('km_tpwon')}],0; jne race_again_no; call tp_left; test eax,eax; ret",
         "race_again_yes:; test esp,esp; ret", "race_again_no:; xor eax,eax; ret")

    # A challenge's race starts or starts again (from ch_grid): the two names of its start (km_chintxt), once per ch_start. Keeps every register.
    near(a, f"ch_intro:; cmp [ebp+{m('km_chintro')}],0; je ch_intro_out; dec [ebp+{m('km_chintro')}]; je ch_intro_out; pushad; call ch_start_name; mov ecx,{CH_START_SIZE // 4}; mov esi,eax; lea edi,[ebp+{m('km_chintxt')}]; rep movsd",
         f"lea edx,[ebp+{m('km_chintxt', CH_START_SIZE)}]; call ch_preset_text; call theme_race; js ch_intro_done; call theme_load", "ch_intro_done:; popad", "ch_intro_out:; ret")
    # eax -> what the challenge drawn is called on the pause page, without its seed or date (km_lvname). Clobbers ecx, edx.
    near(a, f"ch_start_name:; cmp [ebp+{m('km_tp')}],0; jne tp_name; cmp [ebp+{m(CH_DAY)}],0; jne ch_daily_name; call ch_names; test eax,eax; jne ch_start_name_out; push {TXT_CH_RANDOM_NAME}; lea eax,[ebp+{m('km_lvname')}]; push eax; call tune_printf; add esp,8; lea eax,[ebp+{m('km_lvname')}]", "ch_start_name_out:; ret")
    # eax -> the name of the day's challenge, of a saved one with its number (km_lvname). Clobbers ecx, edx.
    ins(a, f"ch_daily_name:; mov ecx,[ebp+{m(CH_SAVED)}]; inc ecx; push ecx; mov eax,{TXT_CH_DAILY_NAME}; je ch_daily_name_print; mov eax,{TXT_CHL_NAME_DAILY}", f"ch_daily_name_print:; push eax; lea eax,[ebp+{m('km_lvname')}]; push eax; call tune_printf; add esp,12; lea eax,[ebp+{m('km_lvname')}]; ret")

    # The race's HUD in a challenge (from st_hud; ecx = its y scale, a float): with two players the time left in the middle at the top; at the
    # start the name and the preset (ch_intro); behind the finish line the button in the middle at the bottom. Keeps every register.
    a.label("race_hud")
    t_active(a)
    near(a, f"je race_hud_out; pushad; sub esp,0x80; mov ebx,ecx; cmp [ebp+{m('km_tp')}],0; je race_hud_button",
         f"call tp_left; test eax,eax; je race_hud_up; call tp_left_ms; push edx; push eax; push {TXT_TP_HUD_LEFT}; lea eax,[esp+12]; push eax; call tune_printf; add esp,16; jmp race_hud_draw",
         f"race_hud_up:; push {TXT_TP_HUD_LAST}; lea eax,[esp+4]; push eax; call tune_printf; add esp,8", f"race_hud_draw:; mov eax,esp; mov edx,[ebp+{m('tp_hud_y')}]; xor ecx,ecx; call race_hud_text",
         f"race_hud_button:; mov edi,[ebp+{m('km_tprace')}]; test edi,edi; je race_hud_done; cmp [ebp+{m('km_chintro')}],1; jne race_hud_road; mov eax,255; cmp [edi+{RACE_PHASE}],1; je race_hud_intro; cmp [edi+{RACE_PHASE}],2; jne race_hud_road",
         # ... fading with the GO: the game draws that (0x419954) while the countdown goes on from 0 to -2 s, with the opacity (countdown + 2) / 2
         f"push {f32(255 / CH_START_FADE)}; push {f32(CH_START_FADE)}; fld [edi+{RACE_COUNTDOWN}]; fadd [esp]; fmul [esp+4]; fistp [esp]; pop eax; pop ecx; cmp eax,0; jle race_hud_done",
         "race_hud_intro:; mov esi,eax; call theme_band", *(f"push esi; lea eax,[ebp+{m('km_chintxt', CH_START_SIZE * k)}]; push eax; push esi; push {TXT_CH_START[k]}; lea eax,[esp+16]; push eax; call tune_printf; add esp,16; lea eax,[esp+4]; xor ecx,ecx; mov edx,{f32(y)}; call race_hud_text; pop esi" for k, y in enumerate(CH_START_Y)), "jmp race_hud_done",
         f"race_hud_road:; cmp [edi+{RACE_PHASE}],4; jne race_hud_done; mov edx,esp; call traps_set; je race_hud_wait; mov eax,esp; push edi; xor ecx,ecx; mov edx,{f32(TRAPS_SET_Y)}; call race_hud_text; pop edi",
         # one player: a new medal, below its name; two: won or lost, as big as that name
         f"race_hud_wait:; push edi; cmp [ebp+{m('km_tp')}],0; jne race_hud_verdict; lea edx,[esp+4]; call ch_won_text; mov edx,{f32(CH_WON_Y)}; jne race_hud_won; jmp race_hud_said",
         f"race_hud_verdict:; call tp_verdict; test eax,eax; je race_hud_said; add eax,{TXT_TP_FIN_WON - 1}; push eax; lea eax,[esp+8]; push eax; call tune_printf; add esp,8; mov edx,{f32(CH_FIN_Y)}",
         "race_hud_won:; lea eax,[esp+4]; xor ecx,ecx; call race_hud_text", "race_hud_said:; pop edi; call race_button; je race_hud_done",
         f"cmp [ebp+{m('km_tp')}],0; jne race_hud_two; cmp [ebp+{m('km_racenext')}],0; jne race_hud_pair",
         f"race_hud_single:; mov ecx,{TXT_RACE_AGAIN}; xor esi,esi; mov edx,{f32(RACE_BTN_Y)}; call race_hud_btn; jmp race_hud_done",
         # two players without another try: the button grey, "Fertig" beside it
         "race_hud_two:; call race_again; jne race_hud_single", *(f"mov ecx,{text}; mov esi,{f32(x)}; mov edx,{f32(RACE_PAIR_Y)}; call race_hud_btn" for text, x in zip((TXT_RACE_OFF[0], TXT_RACE_DONE), RACE_PAIR_X)), "jmp race_hud_done",
         "race_hud_pair:")
    for sel, ((on, off), x) in enumerate(zip(TXT_RACE_PAIR, RACE_PAIR_X)):
        grey = f"mov ecx,{TXT_RACE_OFF[1]}; cmp [ebp+{m('km_racenext')}],0; jl race_hud_pair{sel}; " if sel else ""
        day = f"cmp [ebp+{m('km_chpage')}],{PAGE_WK}; jne race_hud_place{sel}; add ecx,{TXT_CH_NEXT_DAY}; race_hud_place{sel}:; " if sel else ""           # "Nächster Tag"
        near(a, f"{grey}mov ecx,{on}; cmp [ebp+{m('km_racesel')}],{sel}; je race_hud_pair{sel}; mov ecx,{off}", f"race_hud_pair{sel}:; {day}mov esi,{f32(x)}; mov edx,{f32(RACE_PAIR_Y)}; call race_hud_btn")
    ins(a, "race_hud_done:; add esp,0x80; popad", "race_hud_out:; ret")
    # The button with the text id ecx, its middle at esi, edx (floats of 800 x 600, x from the middle of the picture), ebx = the y scale. Clobbers
    # eax, ecx, edx, esi, edi.
    ins(a, "race_hud_btn:; sub esp,0x80; push edx")
    for mark in (STR_MARK_RIGHT, STR_MARK_LEFT):
        t_lea(a, "eax", mark)
        ins(a, "push eax")
    ins(a, "push ecx; lea eax,[esp+16]; push eax; call tune_printf; add esp,16; pop edx; mov ecx,esi; mov eax,esp; call race_hud_text; add esp,0x80; ret")
    # eax = a text, ecx, edx = its x from the middle and its y (floats of 800 x 600), ebx = the y scale. Clobbers eax, ecx, edx, esi, edi.
    ins(a, "race_hud_text:; push eax; push ebx; fld [esp]; push ecx; fmul [esp]; fstp [esp]; fld [esp+4]; push edx; fmul [esp]; pop edx; fstp [esp+4]")
    a.call(HUD_FONT)
    ins(a, "mov ecx,eax; mov edi,eax; pop esi; pop edx; pop eax; push [edi+0x34]; mov [edi+0x34],2; push edx; push esi; push eax")         # +34h: 2 in the middle
    a.call(HUD_DRAW_TEXT)
    ins(a, "pop eax; mov [edi+0x34],eax; ret")
