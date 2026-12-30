"""No two presets of one kind with the same name (user 2026-12-30: "2x derselbe name (also vom selben typ) sollte das spiel nicht
erlauben, würde nur verwirren"): the check of the name page while it renames an own slot of the tuning class, of "Fahrer" or of
"Items" (own_taken, model.own_name_taken), its message, and the free name of a slot that has just been saved (own_save_name,
model.own_name_free). A save with two equal names stays as it is.
"""
from ..consts import *
from .common import *
from .ops import at, ins

BUF = 32                    # a name: a built-in one takes up to 31 characters


def emit_own_names(a):
    """own_typed, own_taken, own_save_name and the message on the name page. ebx = GameParameters, ebp = tune_T everywhere."""
    refused = at(a, "km_vname")                       # (the name page of a variant has its own use for it, never at the same time)
    # The text in the name field without blanks at its ends -> edx (BUF bytes). "Equal" when nothing is left. esi = menu. Keeps every register.
    ins(a, "own_typed:; pushad; mov edi,edx; lea ecx,[esi+0x17C]")
    a.call(STR_CSTR)
    ins(a, "own_typed_lead:; cmp byte [eax],0x20; jne own_typed_start; inc eax; jmp own_typed_lead",
        "own_typed_start:; xor ecx,ecx; xor edx,edx",                 # edx: the length up to the last character that is no blank
        f"own_typed_next:; movzx ebx,byte [eax+ecx]; test ebx,ebx; je own_typed_end; mov byte [edi+ecx],bl; inc ecx; cmp ebx,0x20; je own_typed_blank; mov edx,ecx",
        f"own_typed_blank:; cmp ecx,{BUF - 1}; jb own_typed_next",
        "own_typed_end:; mov byte [edi+edx],0; test edx,edx; popad; ret")

    # Is the name at esi (no blanks at its ends) the one at edx? Without case, without blanks at the ends of the other one. "Equal" if it is.
    # Clobbers eax, ecx, edx. The letters that a player can type: A to Z, Ä, Ö, Ü (in Japanese too: kana.KEPT).
    ins(a, "own_same:; push esi", "own_same_lead:; cmp byte [edx],0x20; jne own_same_next; inc edx; jmp own_same_lead",
        "own_same_next:; movzx eax,byte [esi]; call own_fold; mov ecx,eax; movzx eax,byte [edx]; call own_fold; test ecx,ecx; je own_same_end",
        "inc esi; inc edx; cmp eax,ecx; je own_same_next; pop esi; ret",
        "own_same_end:; test eax,eax; je own_same_out; cmp eax,0x20; jne own_same_out; inc edx; movzx eax,byte [edx]; jmp own_same_end",
        "own_same_out:; pop esi; ret",
        "own_fold:; cmp eax,0x41; jb own_fold_out; cmp eax,0x5A; jbe own_fold_low; cmp eax,0xC4; je own_fold_low; cmp eax,0xD6; je own_fold_low",
        "cmp eax,0xDC; jne own_fold_out", "own_fold_low:; add eax,0x20", "own_fold_out:; ret")

    # Has another preset of the kind OWN_LIST the name at edx (no blanks at its ends)? "Equal" if so. The built-in ones and "Geändert" in the
    # language chosen; the other own slots (not OWN_CUR) with the name they show and with "Eigene N", which an empty one gets when it is
    # saved. Keeps every register.
    ins(a, f"own_taken:; pushad; mov esi,edx; sub esp,{BUF}; xor edi,edi",
        f"own_taken_entry:; mov eax,edi; mov edx,esp; cmp [ebx+{OWN_LIST}],{OWN_LIST_FIGL}; je own_taken_figl; ja own_taken_itml",
        f"cmp eax,{len(TUNE_PRESETS)}; ja own_taken_slots; je own_taken_changed; call tune_preset_name; jmp own_taken_have",
        f"own_taken_changed:; push {TXT_PICK_CHANGED}; push edx; call tune_printf; add esp,8; jmp own_taken_have",
        f"own_taken_figl:; cmp eax,{FIGL_N}; jae own_taken_slots; call figl_name; jmp own_taken_have",      # (entry 0 is "Geändert")
        f"own_taken_itml:; cmp eax,{ITML_N}; jae own_taken_slots; call itml_name",
        "own_taken_have:; mov edx,esp; call own_same; je own_taken_yes; inc edi; jmp own_taken_entry",
        "own_taken_slots:; xor edi,edi",
        f"own_taken_slot:; mov eax,[ebx+{OWN_CUR}]; and eax,7; cmp eax,edi; je own_taken_next",
        "mov eax,edi; mov edx,esp; call own_name_default; mov edx,esp; call own_same; je own_taken_yes",
        # (an empty slot of the tuning class can still have the name of a preset that an older patch deleted)
        f"cmp [ebx+{OWN_LIST}],0; jne own_taken_named; mov ecx,edi; shl ecx,5; cmp word [ebx+ecx+{OWN_BASE + OWN_FILLED}],0; je own_taken_next; own_taken_named:",
        "mov eax,edi; mov edx,esp; call lst_slot_name; mov edx,esp; call own_same; je own_taken_yes",
        f"own_taken_next:; inc edi; cmp edi,{OWN_SLOTS}; jb own_taken_slot; test esp,esp; jmp own_taken_out",
        "own_taken_yes:; xor eax,eax", f"own_taken_out:; lea esp,[esp+{BUF}]; popad; ret")

    # Slot OWN_CUR has just been saved and has no name: "Eigene N" with its number, but the first free number behind the slots' when another
    # one was given that name (an older save). Keeps every register.
    ins(a, f"own_save_name:; pushad; sub esp,{BUF}; mov edi,{OWN_SLOTS - 1}; mov eax,[ebx+{OWN_CUR}]; and eax,7",
        "own_save_name_next:; mov edx,esp; call own_name_default; mov edx,esp; call own_taken; jne own_save_name_free; inc edi; mov eax,edi",
        f"cmp edi,{2 * OWN_SLOTS}; jb own_save_name_next; jmp own_save_name_out",               # (only when a language file has no %d in it)
        f"own_save_name_free:; cmp edi,{OWN_SLOTS}; jb own_save_name_out; mov edx,esp; call own_set_name",
        f"own_save_name_out:; add esp,{BUF}; popad; ret")

    # The name at edx into slot OWN_CUR. Clobbers eax, ecx, edx.
    ins(a, f"own_set_name:; mov eax,[ebx+{OWN_CUR}]; and eax,7; call lst_name_ptr; push 16; push edx; push ecx")
    t_call_import(a, IMP_LSTRCPYN)
    ins(a, "ret")

    # "Weiter" on the name page of an own slot (from result_update; esi = menu): stores the name, or says that it is taken and stays. The
    # slot's present name is always allowed; an empty field is "Eigene N".
    ins(a, f"rename_store:; sub esp,{2 * BUF}; mov edx,esp; call own_typed; jne rename_store_have",
        f"mov eax,[ebx+{OWN_CUR}]; and eax,7; call own_name_default",
        f"rename_store_have:; mov eax,[ebx+{OWN_CUR}]; and eax,7; lea edx,[esp+{BUF}]; call lst_slot_name",
        f"push esi; lea esi,[esp+4]; lea edx,[esp+{BUF + 4}]; call own_same; pop esi; je rename_store_put",
        f"mov edx,esp; call own_taken; je rename_store_taken",
        f"rename_store_put:; mov edx,esp; call own_typed; call own_set_name; add esp,{2 * BUF}; jmp. rename_done",
        f"rename_store_taken:; add esp,{2 * BUF}; call own_typed_sum; mov [ebp+{refused}],eax; push {TXT_OWN_TAKEN}; call own_prompt; jmp. tune_out")

    # The message goes when the name is not the refused one any more (each frame). Clobbers eax, ecx, edx.
    ins(a, f"own_taken_check:; cmp [ebp+{refused}],0; je own_taken_check_out; call own_typed_sum; cmp eax,[ebp+{refused}]; je own_taken_check_out",
        f"mov [ebp+{refused}],0; push {TXT_OWN_RENAME}; call own_prompt", "own_taken_check_out:; ret")
    # eax = a number for the text in the field, never 0. Clobbers ecx, edx.
    ins(a, "own_typed_sum:; push esi; lea ecx,[esi+0x17C]")
    a.call(STR_CSTR)
    ins(a, "mov esi,eax; xor eax,eax", "own_typed_sum_next:; movzx ecx,byte [esi]; inc esi; imul eax,eax,33; add eax,ecx; test ecx,ecx; jne own_typed_sum_next",
        "or eax,0x80000000; pop esi; ret")

    # The name page's prompt: the text [esp+4] (removed) with the slot's number. esi = menu. Clobbers eax, ecx, edx.
    ins(a, f"own_prompt:; mov ecx,[esp+4]; sub esp,256; mov edx,esp; mov eax,[ebx+{OWN_CUR}]; and eax,7; inc eax; push eax; push ecx; push edx; call tune_printf; add esp,12",
        "mov eax,2; mov edx,esp; call item_setstr; add esp,256; pop eax; pop ecx; push eax; ret")
