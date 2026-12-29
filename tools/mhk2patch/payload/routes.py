"""What the shortcuts of the computer karts (geo_driver.asm, "Routes") ask the patch for: the switch, a kart's place
and the track's movable things."""
from ..consts import *
from .common import *
from .ops import ins


def emit_routes(a):
    # routes_on: do the computer karts take shortcuts in this race? eax = 1 or 0; keeps the other registers. "Gegner" says
    # it (ROUTES_VALUE); a value that the walkthrough hides has no effect, and a challenge is the same for everybody.
    a.label("routes_on")
    ins(a, "push ebp; call tune_base")
    t_mov(a, "eax", GP_POINTER)
    ins(a, f"cmp [eax+{ROUTES_MARK}],{ROUTES_MAGIC}; jne routes_on_not; cmp [eax+{ROUTES_VALUE}],0; je routes_on_not; xor eax,eax")
    t_active(a)
    ins(a, "jne routes_on_done")
    t_tour(a, TOUR_KARTS)
    ins(a, "jb routes_on_done; mov eax,1; jmp routes_on_done; routes_on_not:; xor eax,eax; routes_on_done:; pop ebp; ret")

    # route_place: eax = a kart's number -> edx = the championship points of the first place, eax = edx - 2 * those of the
    # kart's place now: -edx for the first, edx for all places without points (model.route_chance). Keeps the other registers.
    a.label("route_place")
    ins(a, "push ebp; push ecx; call tune_base")
    t_mov(a, "ecx", CAR_MANAGER)
    ins(a, "push eax")
    a.call(RACE_PLACE_OF)
    ins(a, "xor ecx,ecx; push eax; call kart_points; mov edx,eax; pop ecx; call kart_points; add eax,eax; neg eax; add eax,edx; pop ecx; pop ebp; ret")

    # route_gravity: eax = where the physics world holds its gravity (y, negative). Keeps the other registers.
    a.label("route_gravity")
    ins(a, "push ebp; call tune_base")
    t_mov(a, "eax", PHYS_MANAGER)
    ins(a, f"mov eax,[eax+4]; mov eax,[eax+4]; add eax,{WORLD_GRAVITY_Y}; pop ebp; ret")

    # route_things: the elements of the world: eax = the first, edx = the end, ecx = the vtable of the movable things
    # (RigidBodyElement; the place at +10h follows the body).
    a.label("route_things")
    ins(a, "push ebp; call tune_base")
    t_mov(a, "ecx", MAIN_PROGRAM)
    ins(a, f"mov ecx,[ecx+4]; mov eax,[ecx+{ELEMENTS + 4}]; mov edx,[ecx+{ELEMENTS + 8}]")
    t_lea(a, "ecx", RIGID_VTABLE)
    ins(a, "pop ebp; ret")
