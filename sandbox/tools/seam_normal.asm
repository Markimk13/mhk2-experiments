; The push at a seam between two road pieces (issue #32, "invisible pixels"). Assembled by asm2py.py
; into the table SEAM_NORMAL of tools/mhk2patch/seam_normal.py; never edit that table by hand.
;
; The game switches off the edges between two triangles that go on into each other (4 bits per
; triangle, 0x4D1BE0: bit 0 the face, bits 1..3 the edges v0-v1, v1-v2, v2-v0). Its contact code
; (0x4EF7C0) reads them: a contact at a switched-off edge gets the triangle's own normal. But it
; looks only at the edges that the support function 0x4F5800 names, and that one names none (mask 0)
; when the axis between the two shapes is within 45 degrees of the triangle's normal. So when a
; bottom corner of the chassis box is up to 1 cm over the road and up to a few mm in front of the
; next triangle, the nearest point of that triangle is on the seam, the contact keeps the direction
; from the seam to the corner, up to 45 degrees against the road, and the kart drives into it at full
; speed as into a ramp: it jumps up and loses its direction in one step.
;
; This code asks for the edges the contact really lies at, and then does what the game does: when
; one of them is switched off, the contact gets the triangle's own normal. An edge that is on (a
; real edge, a drop, a post) keeps its push. The face bit does not matter: the game switches it off at
; sharp folds and on pieces with a second side behind them (0x4D19B0), so on all of Insel's bridge decks;
; the first version of this code left such triangles alone, and the seams of the bridges still kicked.
; A face seen from behind (the underside of a bridge deck lies on its top side: both touch the box)
; gets its normal turned round, to the side the contact already pushes to: the game's own way would
; write the normal as it is, and that one pulls.
; Only for shapes with an edge or a face there (a box); the wheels and all other spheres stay.
;
; seam_mask  at 0x4F5AFE, where 0x4F5800 has written the triangle as the feature: each corner gets
;            in its unused 4th value the bit of the edge that starts there (the order of the
;            corners depends on the side the axis comes from)
; seam_a, seam_b  at 0x4EF9CC / 0x4EFA2A, where 0x4EF7C0 has found no switched-off edge in the mask
;            of the first / second shape: esi the pair (0x80 bytes per shape: +10h corners inline,
;            +50h pointer to the corners, +54h their number, +7Eh the bits), edi the new contact
;            (points at +0Ch, 28h each, their number at +ACh), ax the bits, [esp+10h] / [esp+14h]
;            what the contact lies at: 0 a corner, 1 an edge, 2 the face.
;
; data magic: SEAM (four one-byte instructions to dumpbin, so its listing of the code behind stays in step)

.686
.model flat
.code
EXTERN X_4F5B0A:NEAR, X_4EF9D3:NEAR, X_4EF9D7:NEAR, X_4EFA31:NEAR, X_4EFA35:NEAR, X_4EFA4B:NEAR

PUBLIC seam_a
PUBLIC seam_b

S_E     equ 0                 ; the edge (3 floats)
S_G     equ 0Ch               ; the triangle's normal in the order of its corners, any length
S_P     equ 18h               ; the contact's place
S_SIDE  equ 24h               ; above 0: the triangle's normal and the contact's point to the same side
S_LOC   equ 28h

seam_mask PROC
    mov     word ptr [esi+54h], 3             ; the two instructions this jump replaces
    mov     word ptr [esi+56h], 0
    mov     eax, 2                            ; corners v0 v1 v2: edges v0-v1, v1-v2, v2-v0
    mov     edx, 8
    mov     ecx, [edi+10h]                    ; the second corner written is v1?
    cmp     ecx, [ebx]
    jne     sm_back
    mov     ecx, [edi+14h]
    cmp     ecx, [ebx+4]
    jne     sm_back
    mov     ecx, [edi+18h]
    cmp     ecx, [ebx+8]
    je      sm_write
sm_back:
    xchg    eax, edx                          ; corners v0 v2 v1: edges v0-v2, v2-v1, v1-v0
sm_write:
    mov     [edi+0Ch], eax
    mov     dword ptr [edi+1Ch], 4
    mov     [edi+2Ch], edx
    jmp     X_4F5B0A

seam_a::
    cmp     dword ptr [esp+10h], 2
    je      sa_face
    mov     ecx, esi
    mov     dx, [esi+0D4h]
    mov     ebp, 80000000h                    ; the first shape's normal goes in with the other sign
    call    seam_edge
    jz      s_keep
    test    ecx, ecx
    jle     sa_back
    jmp     X_4EF9D7
sa_back:
    lea     edx, [esi+60h]
    xor     ebp, ebp
    jmp     s_back
sa_face:
    jmp     X_4EF9D3

seam_b::
    cmp     dword ptr [esp+14h], 2
    je      sb_face
    lea     ecx, [esi+80h]
    mov     dx, [esi+54h]
    xor     ebp, ebp
    call    seam_edge
    jz      s_keep
    test    ecx, ecx
    jle     sb_back
    jmp     X_4EFA35
sb_back:
    lea     edx, [esi+0E0h]
    mov     ebp, 80000000h
    jmp     s_back
sb_face:
    jmp     X_4EFA31

; the face from behind: the triangle's normal (edx) with the sign (ebp) the game does not give it
s_back:
    mov     eax, [edx]
    xor     eax, ebp
    mov     [edi], eax
    mov     eax, [edx+4]
    xor     eax, ebp
    mov     [edi+4], eax
    mov     eax, [edx+8]
    xor     eax, ebp
    mov     [edi+8], eax
s_keep:
    jmp     X_4EFA4B

; ecx the triangle's half of the pair, dx the corners of the other shape's feature, ax the bits,
; ebp the sign of the triangle's normal (+60h) as the contact's.
; Back: NZ when the contact lies at a switched-off edge; then ecx is above 0 when the triangle's
; normal points to the contact's side, below 0 when the box is behind it. Changes eax, ebx, ecx, edx, ebp.
seam_edge:
    cmp     dx, 2                             ; a sphere or a box's corner alone
    jb      se_no
    cmp     word ptr [ecx+54h], 3
    jne     se_no
    ; which side: the triangle's normal times the contact's
    fld     dword ptr [ecx+60h]
    fmul    dword ptr [edi]
    fld     dword ptr [ecx+64h]
    fmul    dword ptr [edi+4]
    faddp   st(1), st
    fld     dword ptr [ecx+68h]
    fmul    dword ptr [edi+8]
    faddp   st(1), st
    push    ebx
    fstp    dword ptr [esp]
    pop     ebx
    test    ebx, 7FFFFFFFh                    ; at right angles: no side
    jz      se_no
    xor     ebx, ebp
    sub     esp, S_LOC
    mov     [esp+S_SIDE], ebx
    mov     edx, [ecx+50h]                    ; the corners
    ; the place: the first point, or the middle of the first two
    fld     dword ptr [edi+0Ch]
    fld     dword ptr [edi+10h]
    fld     dword ptr [edi+14h]
    cmp     dword ptr [edi+0ACh], 2
    jb      se_place
    push    3F000000h                         ; 0.5
    fadd    dword ptr [edi+3Ch]
    fmul    dword ptr [esp]
    fxch    st(1)
    fadd    dword ptr [edi+38h]
    fmul    dword ptr [esp]
    fxch    st(1)
    fxch    st(2)
    fadd    dword ptr [edi+34h]
    fmul    dword ptr [esp]
    fxch    st(2)
    pop     ebx
se_place:
    fstp    dword ptr [esp+S_P+8]
    fstp    dword ptr [esp+S_P+4]
    fstp    dword ptr [esp+S_P]
    ; G = (c1 - c0) x (c2 - c0)
    fld     dword ptr [edx+14h]
    fsub    dword ptr [edx+4]
    fld     dword ptr [edx+28h]
    fsub    dword ptr [edx+8]
    fmulp   st(1), st
    fld     dword ptr [edx+18h]
    fsub    dword ptr [edx+8]
    fld     dword ptr [edx+24h]
    fsub    dword ptr [edx+4]
    fmulp   st(1), st
    fsubp   st(1), st
    fstp    dword ptr [esp+S_G]
    fld     dword ptr [edx+18h]
    fsub    dword ptr [edx+8]
    fld     dword ptr [edx+20h]
    fsub    dword ptr [edx]
    fmulp   st(1), st
    fld     dword ptr [edx+10h]
    fsub    dword ptr [edx]
    fld     dword ptr [edx+28h]
    fsub    dword ptr [edx+8]
    fmulp   st(1), st
    fsubp   st(1), st
    fstp    dword ptr [esp+S_G+4]
    fld     dword ptr [edx+10h]
    fsub    dword ptr [edx]
    fld     dword ptr [edx+24h]
    fsub    dword ptr [edx+4]
    fmulp   st(1), st
    fld     dword ptr [edx+14h]
    fsub    dword ptr [edx+4]
    fld     dword ptr [edx+20h]
    fsub    dword ptr [edx]
    fmulp   st(1), st
    fsubp   st(1), st
    fstp    dword ptr [esp+S_G+8]
    not     eax
    movzx   ebx, ax                           ; the switched-off edges
    xor     ebp, ebp                          ; the edges the place lies outside of
    mov     ecx, edx                          ; corner a
    lea     eax, [edx+10h]                    ; corner b
se_edge:
    fld     dword ptr [eax]
    fsub    dword ptr [ecx]
    fstp    dword ptr [esp+S_E]
    fld     dword ptr [eax+4]
    fsub    dword ptr [ecx+4]
    fstp    dword ptr [esp+S_E+4]
    fld     dword ptr [eax+8]
    fsub    dword ptr [ecx+8]
    fstp    dword ptr [esp+S_E+8]
    ; (P - a) . (E x G) > 0: outside
    fld     dword ptr [esp+S_E+4]
    fmul    dword ptr [esp+S_G+8]
    fld     dword ptr [esp+S_E+8]
    fmul    dword ptr [esp+S_G+4]
    fsubp   st(1), st
    fld     dword ptr [esp+S_P]
    fsub    dword ptr [ecx]
    fmulp   st(1), st
    fld     dword ptr [esp+S_E+8]
    fmul    dword ptr [esp+S_G]
    fld     dword ptr [esp+S_E]
    fmul    dword ptr [esp+S_G+8]
    fsubp   st(1), st
    fld     dword ptr [esp+S_P+4]
    fsub    dword ptr [ecx+4]
    fmulp   st(1), st
    faddp   st(1), st
    fld     dword ptr [esp+S_E]
    fmul    dword ptr [esp+S_G+4]
    fld     dword ptr [esp+S_E+4]
    fmul    dword ptr [esp+S_G]
    fsubp   st(1), st
    fld     dword ptr [esp+S_P+8]
    fsub    dword ptr [ecx+8]
    fmulp   st(1), st
    faddp   st(1), st
    fldz
    fcomip  st, st(1)
    fstp    st
    jae     se_next
    or      ebp, [ecx+0Ch]
se_next:
    cmp     eax, edx                          ; the third edge is done: back at the first corner
    je      se_done
    mov     ecx, eax
    add     eax, 10h
    push    edx
    add     edx, 30h
    cmp     eax, edx
    pop     edx
    jb      se_edge
    mov     eax, edx
    jmp     se_edge
se_done:
    mov     ecx, [esp+S_SIDE]
    add     esp, S_LOC
    test    ebx, ebp
    ret
se_no:
    xor     eax, eax                          ; Z
    ret
seam_mask ENDP
db "SEAM"
END
