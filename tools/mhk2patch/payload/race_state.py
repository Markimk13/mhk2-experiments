"""The race state's own rules (1.14, #45): the rear view during the countdown, no control behind the finish line, and in a
challenge "Rennen wiederholen" in place of the wait there; with two players also the clock of the turn.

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
    m = lambda name, off=0: at(a, name, off)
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


def emit_race_tick(a):
    m = lambda name, off=0: at(a, name, off)
    # Every frame of the race state but the paused ones (RACE_TICK_HOOK; edi = the state, ebp = 2, [esp+0D4h] = the frame time).
    near(a, f"race_tick:; pushad; call tune_base; cmp [edi+{RACE_PHASE}],1; jne race_tick_ch; push [esp+{FRAME_TIME}]; mov ecx,edi")
    a.call(REAR_POLL)
    a.label("race_tick_ch")
    t_active(a)
    near(a, f"je race_tick_out; mov [ebp+{m('km_tprace')}],edi; mov eax,[edi+{RACE_PHASE}]; cmp [ebp+{m('km_tp')}],0; jne race_tick_two; cmp eax,4; jne race_tick_out; call race_press; jne race_tick_out",
         "race_tick_again:; popad")                                         # as "Rennen wiederholen" of the pause page
    a.jmp(RACE_REPEAT)
    # Two players: the clock. The time is up before the green light: no new try, the turn ends (RACE_LEAVE).
    near(a, f"race_tick_two:; cmp eax,3; je race_tick_out; cmp eax,2; jae race_tick_add; cmp [ebp+{m('km_tptaken')}],0; je race_tick_out",
         f"race_tick_add:; fld [ebp+{m('km_tptaken')}]; fadd [esp+{FRAME_TIME}]; fstp [ebp+{m('km_tptaken')}]",
         "cmp eax,2; jae race_tick_road; call tp_left; test eax,eax; jne race_tick_out", "race_tick_leave:; popad; mov esi,0x3F800000")
    a.jmp(RACE_LEAVE)
    # behind the finish line: the next try, or the end of the wait ("Fertig"); when the round is decided, the way out follows it
    near(a, f"race_tick_road:; cmp eax,4; jne race_tick_page; call race_press; jne race_tick_won; call race_again; jne race_tick_again; mov [edi+{RACE_FINISH_WAIT}],{f32(0.001)}",
         f"race_tick_won:; cmp [ebp+{m('km_tpwon')}],0; je race_tick_out; mov eax,[edi+{RACE_FINISH_WAIT}]; cmp eax,[esp+{FRAME_TIME}]; jle race_tick_leave; jmp race_tick_out",
         "race_tick_page:; cmp eax,5; jne race_tick_out; call tp_page_left",
         "race_tick_out:; popad; cmp [edi+0x118],ebp")                       # displaced
    a.jmp(RACE_TICK_BACK)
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

    # The race's HUD in a challenge (from st_hud; ecx = its y scale, a float): with two players the time left in the middle at the top, behind the
    # finish line the button in the middle at the bottom. Keeps every register.
    a.label("race_hud")
    t_active(a)
    near(a, f"je race_hud_out; pushad; sub esp,0x80; mov ebx,ecx; cmp [ebp+{m('km_tp')}],0; je race_hud_button",
         f"call tp_left; test eax,eax; je race_hud_up; call tp_left_ms; push edx; push eax; push {TXT_TP_HUD_LEFT}; lea eax,[esp+12]; push eax; call tune_printf; add esp,16; jmp race_hud_draw",
         f"race_hud_up:; push {TXT_TP_HUD_LAST}; lea eax,[esp+4]; push eax; call tune_printf; add esp,8", f"race_hud_draw:; mov eax,esp; mov edx,[ebp+{m('tp_hud_y')}]; call race_hud_text",
         f"race_hud_button:; mov edi,[ebp+{m('km_tprace')}]; test edi,edi; je race_hud_done; cmp [edi+{RACE_PHASE}],4; jne race_hud_done; call race_button; je race_hud_done",
         f"mov ecx,{TXT_RACE_AGAIN}; call race_again; jne race_hud_marks; mov ecx,{TXT_RACE_DONE}", "race_hud_marks:")
    for mark in (STR_MARK_RIGHT, STR_MARK_LEFT):
        t_lea(a, "eax", mark)
        ins(a, "push eax")
    near(a, f"push ecx; lea eax,[esp+12]; push eax; call tune_printf; add esp,16; mov eax,esp; mov edx,[ebp+{m('race_btn_y')}]; call race_hud_text",
         "race_hud_done:; add esp,0x80; popad", "race_hud_out:; ret")
    # eax = a text, edx = its y (a float of 600), ebx = the y scale: drawn in the middle. Clobbers eax, ecx, edx, esi, edi.
    ins(a, "race_hud_text:; push eax; push ebx; fld [esp]; push edx; fmul [esp]; pop edx; fstp [esp]")
    a.call(HUD_FONT)
    ins(a, "mov ecx,eax; mov edi,eax; pop edx; pop eax; mov esi,[edi+0x34]; mov [edi+0x34],2; push edx; push 0; push eax")         # +34h: 2 in the middle
    a.call(HUD_DRAW_TEXT)
    ins(a, "mov [edi+0x34],esi; ret")
