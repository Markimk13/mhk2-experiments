; Hidden side faces of a track's level.bsp (issue #32, "invisible pixels"). Assembled by asm2py.py
; into the table HIDE_FACES of tools/mhk2patch/hide_faces.py; never edit that table by hand.
;
; The kart's chassis box rides on the road at high downforce. Where a road piece ends and the next
; one lies at the same height or a little lower, the side face of the first piece stands under the
; road: nobody sees it, but the box runs into its top edge (level07 x -212.5 z 61: 5 of 6 computer
; karts went onto the nose there). This pass removes such faces from the collision of the level
; before the race: a steep triangle (|ny| < 0.5) whose front side looks into the road, i.e. at
; three points along its top edge (0.1, 0.5 and 0.9 of the way) there is ground (a triangle with
; ny > 0.2) 0.3 units in front of it (along its horizontal normal) between 0.1 below and 0.3 above
; the edge. The same rule as .claude/sandbox/tools/bsp_hidden_faces.py. The triangle's second and
; third vertex index become its first: zero area, so no collision and nothing drawn (the road
; covers it anyway). Vertices and the other triangles stay.
;
; Hooked at 0x408DBF in the race setup (fn 0x408540), in place of `call 0x4D1BE0` (the build of the
; world's edge flags, which follows here with the same argument: [esp+4] = the level's RpWorld).
; Calls: 0x5283B0 RpWorldForAllWorldSectors(world, callback, data); 0x5133B0
; RpCollisionWorldForAllIntersections(world, intersection, callback, data) with a line (type 1).
; World sector: triangles at +4 (8 bytes: three vertex indices, material), vertices at +8 (12 bytes),
; triangle count (word) at +84h. RpCollisionTriangle: normal, point, index, vertex pointers at +1Ch.
; The number of removed triangles goes to 0x885404 (for the tests).
;
; data magic: HIDE (four one-byte instructions to dumpbin, so its listing of the code behind stays in step)


.686
.model flat
.code
EXTERN X_5283B0:NEAR, X_5133B0:NEAR, X_4D1BE0:NEAR

COUNTER equ 885404h

; the context (on the stack of hide_faces; the callbacks get its address)
C_WORLD equ 0
C_BASE  equ 4
C_COUNT equ 8
C_FOUND equ 0Ch
C_LINE  equ 10h               ; RpIntersection: start (3 floats), end (3 floats), type at +18h
C_PA    equ 2Ch               ; the two upper corners of the face
C_PB    equ 30h
C_HX    equ 34h               ; the face's horizontal normal, unit length
C_HZ    equ 38h
C_K     equ 3Ch               ; sample counter
C_U     equ 40h               ; hf_cross: edge vectors, normal and its length
C_W     equ 4Ch
C_NX    equ 58h
C_NY    equ 5Ch
C_NZ    equ 60h
C_LEN   equ 64h
C_T     equ 68h               ; a float to load
C_P     equ 6Ch               ; the triangle's three corners
LOC     equ 80h

hide_faces PROC
    pushad
    sub     esp, LOC
    call    hf_pc
hf_pc:
    pop     ebx
    mov     eax, [esp+LOC+24h]                ; the world (behind the locals, pushad and the return)
    mov     [esp+C_WORLD], eax
    mov     [esp+C_BASE], ebx
    mov     dword ptr [esp+C_COUNT], 0
    mov     ecx, esp
    push    ecx
    lea     edx, [ebx+(hf_sector-hf_pc)]
    push    edx
    push    eax
    call    X_5283B0
    add     esp, 0Ch
    mov     eax, [esp+C_COUNT]
    mov     dword ptr ds:[COUNTER], eax
    add     esp, LOC
    popad
    jmp     X_4D1BE0                          ; the stock call, same argument

; RpWorldForAllWorldSectors callback: (sector, context) -> sector
hf_sector:
    push    ebp
    push    esi
    push    edi
    push    ebx
    mov     esi, [esp+14h]
    mov     ebp, [esp+18h]
    xor     ebx, ebx
hf_tri:
    movzx   eax, word ptr [esi+84h]
    cmp     ebx, eax
    jae     hf_sector_done
    mov     edi, [esi+4]
    lea     edi, [edi+ebx*8]                  ; the triangle
    mov     ecx, [esi+8]                      ; the vertices
    movzx   eax, word ptr [edi]
    lea     eax, [eax+eax*2]
    lea     eax, [ecx+eax*4]
    mov     [ebp+C_P], eax
    movzx   edx, word ptr [edi+2]
    lea     edx, [edx+edx*2]
    lea     edx, [ecx+edx*4]
    mov     [ebp+C_P+4], edx
    movzx   eax, word ptr [edi+4]
    lea     eax, [eax+eax*2]
    lea     ecx, [ecx+eax*4]
    mov     [ebp+C_P+8], ecx
    mov     eax, [ebp+C_P]
    call    hf_cross                          ; normal of P0 P1 P2
    ; steep: 0.5 * |n| > |ny|, and not degenerate
    fld     dword ptr [ebp+C_LEN]
    mov     dword ptr [ebp+C_T], 3089705Fh    ; 1e-9
    fld     dword ptr [ebp+C_T]
    fcomip  st, st(1)
    fstp    st
    jae     hf_next                           ; |n| <= 1e-9
    fld     dword ptr [ebp+C_NY]
    fabs
    fld     dword ptr [ebp+C_LEN]
    mov     dword ptr [ebp+C_T], 3F000000h    ; 0.5
    fmul    dword ptr [ebp+C_T]
    fcomip  st, st(1)
    fstp    st
    jbe     hf_next                           ; |ny| >= 0.5 |n|
    ; horizontal normal: (nx, nz) / h, h = sqrt(nx^2 + nz^2) at least 1e-6 |n|
    fld     dword ptr [ebp+C_NX]
    fmul    st, st
    fld     dword ptr [ebp+C_NZ]
    fmul    st, st
    faddp   st(1), st
    fsqrt                                     ; h
    fld     dword ptr [ebp+C_LEN]
    mov     dword ptr [ebp+C_T], 358637BDh    ; 1e-6
    fmul    dword ptr [ebp+C_T]
    fcomip  st, st(1)
    jae     hf_pop_next                       ; h <= 1e-6 |n|
    fld     dword ptr [ebp+C_NX]
    fdiv    st, st(1)
    fstp    dword ptr [ebp+C_HX]
    fld     dword ptr [ebp+C_NZ]
    fdiv    st, st(1)
    fstp    dword ptr [ebp+C_HZ]
    fstp    st
    ; the two upper corners: all but the lowest (the last lowest one, as a stable sort by -y)
    mov     eax, [ebp+C_P]
    mov     edx, [ebp+C_P+4]
    mov     ecx, [ebp+C_P+8]
    fld     dword ptr [ecx+4]                 ; y2
    fld     dword ptr [edx+4]                 ; y1, y2
    fcomip  st, st(1)
    jb      hf_low_1                          ; y1 < y2: P1 lower than P2
    ; P2 is at most as high as P1
    fld     dword ptr [eax+4]                 ; y0, y2
    fcomip  st, st(1)
    fstp    st
    jb      hf_low_0                          ; y0 < y2: P0 lowest
    mov     [ebp+C_PA], eax                   ; P2 lowest: P0, P1
    mov     [ebp+C_PB], edx
    jmp     hf_pair
hf_low_1:
    fstp    st
    fld     dword ptr [edx+4]                 ; y1
    fld     dword ptr [eax+4]                 ; y0, y1
    fcomip  st, st(1)
    fstp    st
    jb      hf_low_0                          ; y0 < y1: P0 lowest
    mov     [ebp+C_PA], eax                   ; P1 lowest: P0, P2
    mov     [ebp+C_PB], ecx
    jmp     hf_pair
hf_low_0:
    mov     [ebp+C_PA], edx                   ; P0 lowest: P1, P2
    mov     [ebp+C_PB], ecx
hf_pair:
    ; the upper edge at least 0.05 long
    mov     eax, [ebp+C_PA]
    mov     edx, [ebp+C_PB]
    fld     dword ptr [edx]
    fsub    dword ptr [eax]
    fmul    st, st
    fld     dword ptr [edx+4]
    fsub    dword ptr [eax+4]
    fmul    st, st
    faddp   st(1), st
    fld     dword ptr [edx+8]
    fsub    dword ptr [eax+8]
    fmul    st, st
    faddp   st(1), st                         ; squared length
    mov     dword ptr [ebp+C_T], 3B23D70Ah    ; 0.0025 = 0.05^2
    fld     dword ptr [ebp+C_T]
    fcomip  st, st(1)
    fstp    st
    ja      hf_next
    ; three samples: f = 0.1, 0.5, 0.9
    mov     dword ptr [ebp+C_K], 0
hf_sample:
    mov     eax, [ebp+C_K]
    cmp     eax, 3
    jae     hf_hide
    mov     ecx, 3DCCCCCDh                    ; 0.1
    test    eax, eax
    jz      hf_f
    mov     ecx, 3F000000h                    ; 0.5
    cmp     eax, 1
    je      hf_f
    mov     ecx, 3F666666h                    ; 0.9
hf_f:
    mov     [ebp+C_T], ecx
    mov     eax, [ebp+C_PA]
    mov     edx, [ebp+C_PB]
    ; q = A + f (B - A); start = (qx + 0.3 hx, qy + 0.3, qz + 0.3 hz), end = (.., qy - 0.1, ..)
    fld     dword ptr [edx]
    fsub    dword ptr [eax]
    fmul    dword ptr [ebp+C_T]
    fadd    dword ptr [eax]                   ; qx
    fld     dword ptr [edx+4]
    fsub    dword ptr [eax+4]
    fmul    dword ptr [ebp+C_T]
    fadd    dword ptr [eax+4]                 ; qy, qx
    fld     dword ptr [edx+8]
    fsub    dword ptr [eax+8]
    fmul    dword ptr [ebp+C_T]
    fadd    dword ptr [eax+8]                 ; qz, qy, qx
    mov     dword ptr [ebp+C_T], 3E99999Ah    ; 0.3
    fld     dword ptr [ebp+C_T]
    fmul    dword ptr [ebp+C_HZ]
    faddp   st(1), st                         ; z, qy, qx
    fst     dword ptr [ebp+C_LINE+8]
    fstp    dword ptr [ebp+C_LINE+20]
    fld     st                                ; qy, qy, qx
    fadd    dword ptr [ebp+C_T]
    fstp    dword ptr [ebp+C_LINE+4]
    mov     dword ptr [ebp+C_T], 3DCCCCCDh    ; 0.1
    fsub    dword ptr [ebp+C_T]
    fstp    dword ptr [ebp+C_LINE+16]         ; qx
    mov     dword ptr [ebp+C_T], 3E99999Ah    ; 0.3
    fld     dword ptr [ebp+C_T]
    fmul    dword ptr [ebp+C_HX]
    faddp   st(1), st
    fst     dword ptr [ebp+C_LINE]
    fstp    dword ptr [ebp+C_LINE+12]
    mov     dword ptr [ebp+C_LINE+18h], 1     ; rpINTERSECTLINE
    mov     dword ptr [ebp+C_FOUND], 0
    push    ebp
    mov     eax, [ebp+C_BASE]
    lea     eax, [eax+(hf_line-hf_pc)]
    push    eax
    lea     eax, [ebp+C_LINE]
    push    eax
    push    dword ptr [ebp+C_WORLD]
    call    X_5133B0
    add     esp, 10h
    cmp     dword ptr [ebp+C_FOUND], 0
    je      hf_next                           ; no road in front of this point
    inc     dword ptr [ebp+C_K]
    jmp     hf_sample
hf_hide:
    mov     ax, [edi]
    mov     [edi+2], ax
    mov     [edi+4], ax
    inc     dword ptr [ebp+C_COUNT]
    jmp     hf_next
hf_pop_next:
    fstp    st
hf_next:
    inc     ebx
    jmp     hf_tri
hf_sector_done:
    mov     eax, esi
    pop     ebx
    pop     edi
    pop     esi
    pop     ebp
    ret

; RpCollisionWorldForAllIntersections callback: (intersection, sector, triangle, distance,
; context) -> triangle, or 0 to stop. Stops at the first triangle with ny > 0.2 (ground).
hf_line:
    push    ebp
    mov     ebp, [esp+18h]
    mov     ecx, [esp+10h]
    push    ecx
    mov     eax, [ecx+1Ch]
    mov     edx, [ecx+20h]
    mov     ecx, [ecx+24h]
    call    hf_cross
    pop     eax                               ; the triangle
    fld     dword ptr [ebp+C_LEN]
    mov     dword ptr [ebp+C_T], 3E4CCCCDh    ; 0.2
    fmul    dword ptr [ebp+C_T]
    fld     dword ptr [ebp+C_NY]              ; ny, 0.2 |n|
    fcomip  st, st(1)
    fstp    st
    jbe     hf_line_go                        ; ny <= 0.2 |n| (also |n| = 0)
    mov     dword ptr [ebp+C_FOUND], 1
    xor     eax, eax
hf_line_go:
    pop     ebp
    ret

; n = (P1 - P0) x (P2 - P0) for eax = P0, edx = P1, ecx = P2 into C_NX..C_NZ, |n| into C_LEN
hf_cross:
    fld     dword ptr [edx]
    fsub    dword ptr [eax]
    fstp    dword ptr [ebp+C_U]
    fld     dword ptr [edx+4]
    fsub    dword ptr [eax+4]
    fstp    dword ptr [ebp+C_U+4]
    fld     dword ptr [edx+8]
    fsub    dword ptr [eax+8]
    fstp    dword ptr [ebp+C_U+8]
    fld     dword ptr [ecx]
    fsub    dword ptr [eax]
    fstp    dword ptr [ebp+C_W]
    fld     dword ptr [ecx+4]
    fsub    dword ptr [eax+4]
    fstp    dword ptr [ebp+C_W+4]
    fld     dword ptr [ecx+8]
    fsub    dword ptr [eax+8]
    fstp    dword ptr [ebp+C_W+8]
    fld     dword ptr [ebp+C_U+4]             ; nx = uy wz - uz wy
    fmul    dword ptr [ebp+C_W+8]
    fld     dword ptr [ebp+C_U+8]
    fmul    dword ptr [ebp+C_W+4]
    fsubp   st(1), st
    fstp    dword ptr [ebp+C_NX]
    fld     dword ptr [ebp+C_U+8]             ; ny = uz wx - ux wz
    fmul    dword ptr [ebp+C_W]
    fld     dword ptr [ebp+C_U]
    fmul    dword ptr [ebp+C_W+8]
    fsubp   st(1), st
    fstp    dword ptr [ebp+C_NY]
    fld     dword ptr [ebp+C_U]               ; nz = ux wy - uy wx
    fmul    dword ptr [ebp+C_W+4]
    fld     dword ptr [ebp+C_U+4]
    fmul    dword ptr [ebp+C_W]
    fsubp   st(1), st
    fstp    dword ptr [ebp+C_NZ]
    fld     dword ptr [ebp+C_NX]
    fmul    st, st
    fld     dword ptr [ebp+C_NY]
    fmul    st, st
    faddp   st(1), st
    fld     dword ptr [ebp+C_NZ]
    fmul    st, st
    faddp   st(1), st
    fsqrt
    fstp    dword ptr [ebp+C_LEN]
    ret

hf_data:
    db      "HIDE"
hide_faces ENDP
END
