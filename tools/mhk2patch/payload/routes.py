"""What the shortcuts of the computer karts (geo_driver.asm, "Routes") ask the patch for: the switch, a kart's place,
lap and size, and the track's movable things."""
from ..consts import *
from .common import *
from .ops import at, ins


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

    # route_place: eax = a car -> edx = twice the championship points of the first place, eax = those of the car's place now,
    # twice in its last lap, once in the lap before, else 0 (model.route_chance). CAR_LAPS runs up to LAPS_STD in a race of any
    # number of laps (laps.py). Keeps the other registers.
    a.label("route_place")
    ins(a, f"push ebp; push ecx; push [eax+{CAR_LAPS}]; mov eax,[eax+{CAR_KART}]; call tune_base")
    t_mov(a, "ecx", CAR_MANAGER)
    ins(a, "push eax")
    a.call(RACE_PLACE_OF)
    ins(a, "xor ecx,ecx; push eax; call kart_points; lea edx,[eax+eax*1]; pop ecx; call kart_points",
        "pop ecx; test ecx,ecx; jns route_place_late; xor ecx,ecx; route_place_late:; imul eax,ecx; pop ecx; pop ebp; ret")

    # route_fits: eax = a car, ecx = four bytes of a route: the largest size as a code of km_size (0: any), 1: never for the
    # first third of the field, the smallest size (0: any), unused -> eax = 1 when the car may take it, else 0 (model.route_fits). Keeps the other registers.
    a.label("route_fits")
    ins(a, f"push ebp; push ecx; push edx; mov eax,[eax+{CAR_KART}]; call tune_base; movzx edx,byte [ebp+eax*1+{at(a, 'km_size')}]",
        "test cl,cl; je route_fits_size; cmp dl,cl; ja route_fits_not; route_fits_size:; push ecx; shr ecx,16; cmp dl,cl; pop ecx; jb route_fits_not; test ch,ch; je route_fits_yes")
    t_mov(a, "ecx", CAR_MANAGER)
    ins(a, "push eax")
    a.call(RACE_PLACE_OF)
    ins(a, f"lea eax,[eax+eax*2]; cmp eax,[ebp+{at(a, 'km_n')}]; jl route_fits_not; route_fits_yes:; mov eax,1; jmp route_fits_out; route_fits_not:; xor eax,eax; route_fits_out:; pop edx; pop ecx; pop ebp; ret")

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
