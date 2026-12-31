"""The challenges open step by step (1.14, #35, #45; user, 2026-12-31). "Herausforderungen" opens with championship 2 of 150 cc (TOUR_CH), with the
tab Level and the challenge of two players. The rest opens with the first level of a group: Täglich with 2.1, Gespeicherte and "Speichern" with 3.1,
Zufall with 4.1, "Seed eingeben" with 5.1, the levels of the months with 6.1 (CH_STAGES).

tour_open answers for each part. It looks at the levels that were open at the last look (km_lvopen): lv_look looks from the menu, lv_scan with the page
of the levels, ch_won at a medal. In Python: model.tour_open, challenge_stage, challenge_two_levels, challenge_presets_out.
"""
from ..asm import _le as le
from ..consts import *
from .challenge_levels import near
from .common import *
from .items_list import f32
from .ops import at, ins


def emit_unlock(a):
    m = lambda name, off=0: at(a, name, off)
    # Which levels are open, and whether there are saved challenges (the last byte of km_lvopen: Gespeicherte stays open for who has some), from the
    # menu; with a challenge drawn nothing: then the page of the levels has looked. It gives no achievement: after "Erfolge
    # zurücksetzen" they come back with the next level driven to its end (ach_level_run). No file is made. ebp = tune_T.
    # Keeps every register.
    assert KM_SIZE["km_lvopen"] == 8 and LV_LEVELS <= 56
    near(a, f"lv_look:; pushad; cmp [ebp+{m(CH_ACTIVE)}],0; jne lv_look_out; mov [ebp+{m('km_lvopen')}],1; mov [ebp+{m('km_lvopen', 4)}],0",
         f"lea eax,[ebp+{m('chl_file')}]; mov edx,{OPEN_EXISTING}; call file_open; cmp eax,-1; je lv_look_levels; mov esi,eax; call chl_count; mov edi,eax; mov eax,esi; call chl_close",
         f"test edi,edi; je lv_look_levels; mov byte [ebp+{m('km_lvopen', 7)}],1", "lv_look_levels:")
    t_mov(a, "ebx", GP_POINTER)
    near(a, "test ebx,ebx; je lv_look_out; call ach_golds", "lv_look_out:; popad; ret")

    # eax = the stage 0..5: how many of CH_STAGES are open, each one with those before it (challenge_stage). Clobbers ecx.
    ins(a, f"ch_stage:; mov eax,{len(CH_STAGES)}", f"ch_stage_next:; lea ecx,[eax+{TOUR_CH}]; push ecx; call tour_open; jae ch_stage_out; dec eax; jne ch_stage_next", "ch_stage_out:; ret")

    # "Below" while it is locked: Gespeicherte and "Speichern" (sv_open), tab ecx of the challenges (ch_tab_open). Both keep every register.
    ins(a, f"sv_open:; push {TOUR_CH_SAVED}; call tour_open; jae sv_open_out; cmp byte [ebp+{m('km_lvopen', 7)}],1", "sv_open_out:; ret",
        f"ch_tab_open:; cmp ecx,{CH_TAB_LIST}; je sv_open; cmp ecx,{CH_TAB_DAILY}; je ch_tab_open_daily; cmp ecx,{CH_TAB_RANDOM}; je ch_tab_open_random; clc; ret",
        f"ch_tab_open_daily:; push {TOUR_CH_DAILY}; call tour_open; ret", f"ch_tab_open_random:; push {TOUR_CH_RANDOM}; call tour_open; ret")

    # The button "Seed eingeben" of a challenge page, grey while it is locked. esi = menu, ebp = tune_T. Clobbers eax, ecx, edx.
    ins(a, f"seed_button:; mov eax,{TXT_CHL_SEED}; mov edx,{CH_Y_BOTTOM}; call tune_button; push {TOUR_CH_SEED}; call tour_open; jae seed_button_out; call grey_last", "seed_button_out:; ret")

    # A part of the challenges is used (eax = its number, of CH_STAGES): it is not new any more, and stays open. Not while it is only open because of
    # "Alles freigeschaltet". Keeps every register.
    ins(a, "tour_seen:; pushad")
    t_mov(a, "ebx", GP_POINTER)
    near(a, f"cmp [ebx+{UNLOCK_MARK}],{UNLOCK_MAGIC}; je tour_seen_out; push eax; call tour_open; jb tour_seen_out")
    a.raw("0F AB 83 " + le(TOUR_DONE), "bts         dword ptr [ebx+%08Xh],eax" % TOUR_DONE)
    ins(a, "tour_seen_out:; popad; ret")
    # The same for all that is open now: a save with challenges from before. ebx = GameParameters, ebp = tune_T. Keeps every register.
    ins(a, f"ch_seen:; pushad; call lv_look; call ch_stage; mov ecx,eax; mov edx,1; shl edx,cl; dec edx; shl edx,{CH_STAGES[0]}; or [ebx+{TOUR_DONE}],edx; popad; ret")

    # The line above the tabs: what opened last, in green, until it is used; else what opens next and how. esi = menu, ebp = tune_T. Keeps every register.
    ins(a, "ch_news:; pushad")
    t_mov(a, "ebx", GP_POINTER)
    n = len(CH_STAGES)
    near(a, f"cmp [ebx+{UNLOCK_MARK}],{UNLOCK_MAGIC}; je ch_news_out; call ch_stage; mov edi,eax; test edi,edi; je ch_news_why; lea ecx,[edi+{TOUR_CH}]; mov edx,[ebx+{TOUR_DONE}]; shr edx,cl; test edx,1; jne ch_news_why; lea eax,[edi+{TXT_CHU_NEW0 - 1}]; call ch_news_add; jmp ch_news_out",
         f"ch_news_why:; cmp edi,{n}; jae ch_news_out; cmp edi,1; jne ch_news_next; test byte [ebp+{m('km_lvopen', 7)}],1; je ch_news_next; inc edi",      # (Gespeicherte is open already)
         f"ch_news_next:; lea eax,[edi+{TXT_CHU_WHY0}]", f"call ch_news_add", "ch_news_out:; popad; ret",
         f"ch_news_add:; mov edx,{CH_Y_NEWS}; call tune_label; mov eax,{f32(CH_X_NEWS)}; call st_last_x; ret")

    # What two players can draw and choose. ecx = the levels to draw from, in the order of lv_all (challenge_two_levels): the open groups and the
    # next one, with TOUR_CH_MONTHS those of the months too. Clobbers eax.
    near(a, f"tp_levels:; call ch_stage; mov ecx,{LV_ALL}; cmp eax,{n}; jae tp_levels_out; lea ecx,[eax+2]; shl ecx,{CHL_ROWS.bit_length() - 1}; cmp ecx,{LV_LEVELS}; jbe tp_levels_out; mov ecx,{LV_LEVELS}", "tp_levels_out:; ret")
    # edx = the presets that are still locked, a bit each (challenge_presets_out). Keeps the others.
    ins(a, f"preset_lim:; push {TOUR_CH_DAILY}; call tour_open; mov edx,{CH_LIM_FIRST}; jb preset_lim_out; push {TOUR_CH_RANDOM}; call tour_open; mov edx,{CH_LIM_NAMED}; jb preset_lim_out; xor edx,edx", "preset_lim_out:; ret")
    # eax = a preset or a Mix: "equal" when it is open. Keeps every register.
    ins(a, f"preset_ok:; push ecx; push edx; call preset_lim; mov ecx,eax; cmp ecx,{CH_LIM_MIX}; jb preset_ok_bit; mov ecx,{CH_LIM_MIX}", "preset_ok_bit:; shr edx,cl; test edx,1; pop edx; pop ecx; ret")
