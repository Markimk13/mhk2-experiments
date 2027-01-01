"""Addresses inside the original executable: functions, objects, strings, import slots; the
held arrow keys and the input of the first frames; the phantom file format; the
"60-FPS-Fahrphysik" switch.
"""
from .extras import *

# --- addresses inside the original executable -------------------------------
GP_GET = 0x00403790        # GameParameters* GameParameters::Instance()   (clobbers eax, ecx)
GP_POINTER = 0x005E84EC    # where Instance() keeps the object once it exists
MAIN_PROGRAM = 0x005E851C  # the main program; +4 = the current game state (the main menu while in the menus)
RACE_POINTER = 0x005E8520  # the race object (getter 0x4017F0); +10h: the human players' cars,
                           # [0] player 1, [4] player 2 (taking part while its byte +308h is set);
                           # a car's vehicle is [car+44h]
LS_GET = 0x00401940        # LevelSettings*  LevelSettings::Instance()
TRACK_NOW = 0x005E84A4     # the track of the race (list index; 8 = Sumpf, whose path starts half a lap off)
FLOAT_ONE = 0x00595EA0     # float 1.0 in the game's constants
FLOAT_HALF = 0x00596000    # float 0.5 in the game's constants
# Long grids (issue #16), see .claude/notes/mhk2-more-opponents.md, "A grid across the line":
# The animation of a kart that was just set back (20, no item hits it) ends with the landing (7), but only
# after more than 0.3 s in the air (CAR_AIR, loaded at LAND_AIR_SITE for the compare). The fall of 1.64 units
# takes 0.42 s; a kart of 200 % or Schwerkraft 300 % lands sooner and stayed in 20 until its driver
# steered (2026-12-20). land_air adds LAND_AIR_ADD to its time while the race clock runs: 0.05 s are enough.
LAND_AIR_SITE, LAND_AIR_ADD = 0x0042DAE9, 0.25
CAR_AIR = 0x2B0
# "reset car" (the message handler at 0x431046, esi = car+2Ch, sets the animation ANIM_BACK) did not end an X-Feld's brake
# (car+268h counting down with the flag car+26Ch): the brake damped the fall of the kart set back (0.96 per frame,
# 2.3 units/s at most), the chooser 0x42D6C0 skipped the kart's landing while it ran (0x42D886), and its end
# posted "reset car" once more (0x42E24B): a second set-back (the user 2026-12-20, X-Feld at Treffer 400 % and
# the reset key, "doppel reset"; the game's 2 s too). back_end ends both with the set-back. The other hits' 1.0 s
# at car+268h is over then, since their animations are longer.
BACK_END_SITE, BACK_END_ORIG = 0x00431046, "C7 86 70 02 00 00 14 00 00 00"   # mov dword [esi+270h],14h
CAR_HIT_T, CAR_XFIELD_FLAG = 0x268, 0x26C
# A small kart can slip through the road and the water of Sumpf, whose planes have no thickness, and fell without end.
# fall_tick ends the fall: a kart that falls faster than FALL_SPEED (70 units deep) gets the end of an X-Feld's brake, so the
# game posts "reset car" itself.
FALL_SPEED = 90.0
# The power-ups multiply the drive force by the vehicle's +268h (the Turbodose 5.0, the Blaulicht 2.5, x the
# factor of *Schub* above 100 %: 17.0 at 400 %). The force acts at the driven wheels below the centre of mass and
# along the kart's forward axis, so it also turns the nose up. A *Formel 1* kart already drives with its nose up,
# and at 17.0 the Turbodose turned it over within one frame (the user 2026-12-20: "bei 400% turbo schub bei z.b.
# formel 1 ... überschlägt sich sonst immer sofort"). drive_grip gives the torque of at most TURBO_NOSE x the force
# without power-up (the game's Turbodose), so everything up to the game's factors is unchanged, and the push stays.
TURBO_NOSE = 5.0
VEH_ACCEL = 0x268
ANIM_BACK = 20
ANIM_BUSY_SITE = 0x0042D6F0    # the driver animation chooser (fn 0x42D6C0, esi = car): "call [eax+60h];
                               # test al,al" = the model still blends, which skips the chooser
LAP_PROG_SITE = 0x00433052     # car update (esi = car): "fstp [esi+220h]", the progress = wraps (car+230h)
                               # + path position; st1 = the path position (0..1, from the start line)
# The run-out after the finish (issue #16): the computer driver (fn 0x43A5E0, esi = the
# controller, ecx = the car, eax = car+2D0h) brakes a finished kart (state 3 / 4) with 0.2 to a
# stop right behind the line (0x43AB46), so 50 karts made a wall there. Now it drives on with the
# throttle at most RUNOUT_THR for RUNOUT_M metres (speed x frame time, km_run), then brakes.
RUNOUT_SITE = 0x0043AAFE       # "cmp eax,3; je 0x43AB46; cmp eax,4; je 0x43AB46"
RUNOUT_BRAKE = 0x0043AB46      # the stock branch of a finished kart: brake 0.2 while it moves
RUNOUT_M = 100.0
RUNOUT_THR = 0.4
CAR_PHASE = 0x2D0         # car: the race phase (0, 1 = before the start, 2 = racing, 3.. = finished)
CAR_ANIM = 0x29C           # car: the driver animation state (10 = failed start, 11 = turbo start)
CAR_KART = 0x304           # car: its kart number
# The size of a kart (#41 point 4, a first step of #19; see .claude/notes/mhk2-kart-parameters.md,
# "Kart size"): the look, the physics (KSIZE_SCALED) and the player's camera (KCAM_*).
# - Look: the car update (fn 0x4305F0, esi = car, the frame time pushed) calls its model's update
#   (car+1C0h, or the LOD model car+1C4h while car+34Ch is set; vfunc +30h), which builds the
#   model's root frame from the body's position and rotation (fn 0x475F30). The model's own origin
#   lies on the ground under the kart (its wheels end at z 0), so RwFrameScale with "preconcat"
#   right behind that update grows the kart and its driver upwards, the wheels on the road.
# - Physics: before the Car load builds the kart's physics objects from its values (tune_apply,
#   in place of CAR_REBUILD at 0x437772, esi = car), kart_scale multiplies the values of
#   KSIZE_SCALED by its factors, s = size / 100 and m = Stärke / 100: the geometry (chassis box, centre of mass, the wheels' places
#   and radius), so the kart stands on wheels of its size; the
#   diff ratio, so the engine turns as fast at a speed as at 100 % and the drive grows with the
#   mass; the mass and the downforce, so a big kart is heavier and as quick. The Car load (fn 0x4343E0, esi = car,
#   edi = the rigid body, ebp = the collision aggregate of 5 primitives: the 4 wheel spheres and
#   the chassis box, built by fn 0x42C5C0) then gives the body its mass and inertia from that
#   geometry (fn 0x4D5A40 -> 0x4D3AF0): mass x m times length squared x s^2 (m: "Stärke", or s). kart_box
#   divides the inertia (body+14h..1Ch) by s, so it is the stock one x m x s: the tyres' forces (x m,
#   at distances x s) turn every kart as fast as at 100 %.
# The car update (fn 0x4305F0, esi = car; not for a phantom) places the models' root frames after
# the model's own update (0x432046): both get the car's frame (FRAME_COPY at 0x432828 for the
# high model, KSIZE_LOD_SITE for the LOD model), the high model's is turned by -90 degrees about x
# (KSIZE_FRAME_SITES[0]); then, in most frames, the high model's is built again from the car's
# position and a tilted rotation and turned again (0x432BE9, KSIZE_FRAME_SITES[1]).
KSIZE_FRAME_SITES = (0x00432874, 0x00432C13)   # "call 0x53B800" (RwFrameRotate: frame, axis, angle, combine)
KSIZE_LOD_SITE = 0x00432840    # "call 0x491EF0" (FRAME_COPY: the LOD model's root frame, the car's frame)
RW_FRAME_ROTATE = 0x0053B800
FRAME_COPY = 0x00491EF0        # cdecl (frame, from): the modelling matrix copied, RwFrameUpdateObjects
KSIZE_MASS_SITE = 0x00436D94   # Car load: "call 0x4D5A40" (mass and inertia from the geometry)
BODY_MASS = 0x004D5A40         # cdecl (body, mass, 1): mass properties from the body's geometry
# (0x4D36A0, cdecl (aggregate): its bound, cached in the aggregate)
RW_FRAME_SCALE = 0x0053B6C0    # RwFrame* RwFrameScale(RwFrame*, const RwV3d*, combine) (cdecl; RwMatrixScale 0x53A620,
                               # combine 1 = preconcat; 0x53B760 is RwFrameTransform, 0x53B620 RwFrameTranslate)
CAR_MODEL, CAR_MODEL_LOD, CAR_LOD_FLAG = 0x1C0, 0x1C4, 0x34C
MODEL_CLUMP = 0x70             # the model's RpClump (its root frame at clump+4)
# The Car values times the kart's factors (offset, number of floats, factors;
# .claude/notes/mhk2-kart-parameters.md has the table of the Car object). S: size / 100, DIV_S: divided
# by it, M: the mass, "Stärke" / 100 (1.14; km_str, the size while "Stärke" says "wie Größe", so then M = S). What
# follows the mass (all forces and torques but the drive's, the springs' and the brakes', which the game multiplies
# with the mass itself, fn 0x42C276..) goes with M: alone on the track a kart drives the same at any mass.
KSIZE_S, KSIZE_DIV_S, KSIZE_M = 0, 1, 2
KSIZE_SCALED = ((0x60, 1, (KSIZE_M,)),     # mass
                (0x64, 3, (KSIZE_S,)),     # chassis size (half extents of the box)
                (0x70, 3, (KSIZE_S,)),     # center of mass
                (0x84, 3, (KSIZE_S,)),     # chassis coll offset (centre of the box)
                (0x90, 2, (KSIZE_S,)),     # wheels radius front, rear
                (0xA8, 4, (KSIZE_DIV_S,)),  # wheels stiffness, damping front / rear (per mass: the spring
                                  # sags by load / (stiffness x mass), so s times as far)
                (0xE0, 12, (KSIZE_S,)),    # wheels 0..3 coll offset
                (0x13C, 1, (KSIZE_S,)),    # diff ratio: the engine speed goes with speed x diff ratio / radius,
                                  # the drive force with mass x torque x diff ratio / radius (measured: a
                                  # kart at 50 % with the torque also x s started 25 % slower), so the
                                  # torque curve stays and the force grows with the mass
                (0x180, 1, (KSIZE_M,)),    # downforce coefficient
                (0x1A8, 2, (KSIZE_S, KSIZE_M)),    # extra steering torque, its impulse (torques on the body as
                (0x1B0, 1, (KSIZE_S, KSIZE_M)))    # they are), upright torque factor: as the inertia (kart_box)
# The physics engine takes two shapes as touching from 0.01 apart (its contact margin, [world]+C014h), at every
# size. So the chassis of a 50 % kart touched the road earlier under downforce than that of a 100 % kart, and
# dragged: 250 cc topped out at 60.3 / 63.4 / 66.1 (50 / 100 / 200 %). kart_scale takes KSIZE_MARGIN x (1 - s)
# off the box's half height: then all three reach 63.5.
KSIZE_MARGIN = 0.01
KSIZE_HALF_Y = 0x68            # the box's half height (y of the chassis size)
# Every bump of the road is large for a kart below KSIZE_LIGHT percent, so it turned over often. It gets more of the game's
# torque that keeps a kart upright, (KSIZE_LIGHT / size)^3 times as much (upright_roll, behind the force function's own torques),
# but only round its long axis: round the other one it held the nose down, and the kart started faster than one of 100 %.
KSIZE_LIGHT = 50
UPRIGHT_SITE = 0x0043F945      # "mov [edx+8],eax; fstp st(0)" (edi = the vehicle, esi = its values, edx = the body's torque)
UPRIGHT_BYTES = "89 42 08 DD D8"
VEH_UPRIGHT, VEH_FRAME = 0x1E4, 0x30    # in the values: the upright torque factor (from the car's +1B0h); in the vehicle: its RwFrame
# Not the chassis display offset (+1F8h, the model's origin 0.28 under the body): it lies inside
# the root frame that kart_frame / kart_lod scale, so it grows with the model already (scaled here
# too, the wheels sank half their height into the road).
# The steering: the vehicle's steering function (fn 0x43EE70: vehicle, angle in degrees; for the player
# and the computer karts) divides the angle by 1 + a x speed^b and builds both front wheels from its
# tangent. kart_steer takes s x the tangent there, so the path is as curved as at 100 % at every
# angle and speed. (Up to 1.14-pre141 the max steering angle was scaled: right only at full lock at a
# standstill, a 200 % kart in "Formel 1" turned half as far per key press.)
KSTEER_SITE = 0x0043EEBE
KSTEER_BYTES = "D9 F2 DD D8 D9 C0"      # fptan; fstp st(0); fld st(0)
# The grid (fn 0x4061E0): place p stands GRID_GAP x p behind the first, left and right in turn. Two large karts beside
# each other stood in each other, so two neighbours are at least GRID_ROOM x their mean size apart (kart_grid_len, in place
# of the call for the track's length L that turns the way into a share of the lap; ebx = the place, esi = its car).
GRID_LEN_SITE = 0x004065B9     # "call 0x4437F0" (ecx = the track's path)
TRACK_LEN = 0x004437F0         # its length -> st0
GRID_GAP = 3.0
GRID_ROOM = 2.2                # a kart is 1.5 long, its wheels included; on Sumpf the first two stand 2 nearer than they should
BODY_INERTIA = 0x14            # rigid body: the inertia's diagonal (3 floats, mass included)
# The force function (fn 0x43F700, edi = the vehicle, car+44h) drags the kart by
# (drag factor x drag coefficient + X) x |v|^2, X the track surface's "material resistance" under
# its wheels: a force that does not grow with the mass. At KSIZE_DRAG_SITE (fld, fmul: |v|^2,
# fmul X) kart_drag takes X x m (km_str), so a kart of m times the mass rolls as far.
KSIZE_DRAG_SITE = 0x0043FD4E
KSIZE_DRAG_BYTES = "D9 44 24 24 D8 4C 24 24 D8 4C 24 38"
CAR_VEHICLE = 0x44
# The invisible meshes of Sumpf that put a kart back (payload/water.py): the track's load
# (fn 0x4428E0) builds a collision object for every atomic of collision_drop.dff (the water) and
# collision_border.dff (a flat catch plane at y 0.8 under the whole track, and walls); at WATER_SITE
# and PLANE_SITE it first calls EDGE_FLAGS(atomic) (cdecl). The water goes WATER_LOW down. Its ponds
# are shallow in places (0.4 near the shortcut): much lower, and a small kart would stand on the
# bed without touching the water. The plane goes down only at the six corners of its grid (61 x 49
# units) round the low bridge, whose deck is 0.18 above it: elsewhere the road is higher, and
# 1500 places of ground lie just under the plane, where a kart must still be put back.
WATER_SITE = 0x00442D45
PLANE_SITE = 0x00442B65
EDGE_FLAGS = 0x00469FA0
# Track variants (2.0, payload/track_variants.py): the calls of FileManager::Open that read a track's files: the configuration texts, a file's
# length, the four of RenderWare's file functions; the end of TrackPath::Load; the function that turns an edge of the road round
FILE_OPEN = 0x00451850
FILE_OPEN_CALLS = (0x00450B54, 0x00453575, 0x00451B8F, 0x00451BAF, 0x00451BCF, 0x00451BEF)
PATH_TURN_SITE, PATH_PAIR = 0x00445A51, 0x00444A10       # call of the function that finds the points of both edges that lie opposite each other
# A file in memory, seek from the end: "sub eax,[esp+4]". RenderWare's "skip this chunk" comes here as a seek from the end (its modes 1 to 3 go through as 0 to 2).
# In a file of the archive that is behind the end, and the game goes without the rest (Fabrik's sky); in memory it was before the end, so it read nonsense.
MEMORY_SEEK_SITE, MEMORY_SEEK_ORIG = 0x004506E2, "2B 44 24 04"
LEVEL_NUMBER = 0x005E84A4      # the number of the level that loads or runs (level01 = 1)
LEVEL_SUMPF = 8
# The edge between two road triangles at the west end of Sumpf's low bridge: (x, z) of its corners. The road folds there by
# 14.3 degrees, more than the 11.5 up to which the game switches an edge off, so a kart's box ran into it (issue #32).
FOLD_EDGE = ((-252.51759338378906, -90.3666000366211), (-253.8538055419922, -94.5436019897461))
SECTOR_FLAGS = 0x005D4360      # the offset of a world sector's pointer to its edge flags (+8: 4 bits per triangle)
ALL_SECTORS = 0x005283B0       # RpWorldForAllWorldSectors(world, callback, data)
LEVEL_EGYPT = 4                # its collision_drop: 16 triangles over the pits, 0.27 under the road at (-25..30, -1.43, 293)
LEVEL_WINTER = 2               # 0 to 0.4 under the road round the pond at (-168, 7, 4)
LEVEL_MINE = 6                 # 0.19 under the foot of the wooden ramp (191, 0.18, -64), 0.1 to 0.4 at eleven other places
WATER_LEVELS = (LEVEL_SUMPF, LEVEL_EGYPT, LEVEL_MINE, LEVEL_WINTER)    # the water goes WATER_LOW down
WATER_LOW = 0.25
# At 300 or 400 % the wheels reach deeper than that: karts were put back on the low bridge of Sumpf again and again. So the
# lists of what a kart touches (fn 0x43F2D0: esi = its vehicle, ebp = the contacts of one pair, [esp+10h] = what it touches) leave out the
# water and the border (kind WATER_KIND and above) while the middle of a kart above SIZE_FINE percent is more than DEEP_ROOM x
# its size above the contact (contact_deep). On the road the middle is at least 0.23 x the size above the deck, in the water less.
CONTACT_SITES = (0x0043F351, 0x0043F50F)   # "mov eax,[esi+2BCh]" = how many the list has
CONTACT_BYTES = "8B 86 BC 02 00 00"
CONTACT_MAX = 10
MESH_KIND, TRACK_OBJECT, WATER_KIND = 0x00441150, 0x00401470, 3
CONTACT_Y = 0x10               # y of the first contact point of a pair
DEEP_ROOM = 0.29               # not less: at 0.2 a kart of 400 % stood in Sumpf's open water without a fall
PLANE_Y = 0x3F4CCCCD           # 0.8, the height of every vertex of the plane (float bits)
PLANE_X, PLANE_Z = (-390.0, -320.0), (-85.0, 25.0)     # its corners round the bridge: x -384.9, -324.0, z -79.2, -29.9, 19.3
# The player's camera (class DriverCameraControl, vtable 0x597BFC; its update fn 0x42A450, esi =
# the camera, [esi+A4h] = the car it follows): the focus point (+80h, added to the car's position
# by fn 0x50A470 at KCAM_FOCUS_SITE) and the offset behind the kart (+58h, copied at
# KCAM_OFFSET_SITE; its length, the longest distance before a wall pulls the camera in, at
# KCAM_LENGTH_SITE into +A8h and +ACh) are taken times the size of that car.
KCAM_FOCUS_SITE = 0x0042A478   # "call 0x50A470" (vector add: ecx = a, args out, b; ret 8)
KCAM_OFFSET_SITE = 0x0042A4FA  # "call 0x50A450" (vector copy: ecx = destination, arg source; ret 4)
KCAM_LENGTH_SITE = 0x0042A810  # "call 0x50A660" (vector length: ecx = vector, st(0) = length)
# When a wall stands between (fn 0x42A830), the camera goes to 0.5 from the kart at most; it moves back
# at 4 units/s, but only 0.2 s after a ball of radius 0.6 at its place (fn 0x42A330: position,
# push out or not, radius) last touched something. For a small kart that ball touched the road
# itself, so the camera stayed in the driver's head: the ball goes with the camera's size below
# 100 % (cam_ball), the speed back with the size above 100 % (cam_grow).
KCAM_BALL_SITE = 0x0042A86D    # "call 0x42A330" (esi = ecx = the camera; three arguments, ret 0Ch)
CAM_BALL = 0x0042A330
KCAM_GROW_SITE = 0x0042A4CD    # "fadd [esi+ACh]": st(0) = the way back of this frame
KCAM_GROW_BYTES = "D8 86 AC 00 00 00"
# Those 0.5 lie inside the model of a big kart, and its driver's head filled the picture (in the tunnel of Fabrik for
# seconds): cam_near takes 0.5 x the size there, in place of the game's own comparison.
KCAM_NEAR_SITE = 0x0042A94A    # "fld [esi+ACh]", before the comparison with 0.5
KCAM_NEAR_BYTES = "D9 86 AC 00 00 00"
KCAM_NEAR_NEXT = 0x0042A971    # after it
VEC_ADD, VEC_COPY, VEC_LENGTH = 0x0050A470, 0x0050A450, 0x0050A660
CAR_VTABLE = 0x0059809C        # class Car
# Items and the kart's size (kart_size.py, #41 point 4): every test of an item or an item box
# against a kart is VEC_LENGTH of the vector between them, then a compare with a fixed reach;
# the hooks divide the length by the hit kart's size (the reach times s).
KITEM_LEN_SITES = ((0x00458825, "item_len_box", "item box: a kart takes it within 1"),
                   (0x00457466, "item_len_edi_q", "Glibberkugel: hits within 1.3 (height x 0.25)"),
                   (0x00456357, "item_len_esi", "Fakebox: hits within 1"),
                   (0x0045C409, "item_len_esi", "X-Feld: hits within 2"),
                   (0x00455946, "item_len_edi", "Wurfloch: hits within 1.6"),
                   (0x00457F43, "item_len_rocket", "Lenkrakete: reaches its target within 2 (height x 0.25)"))
# The kart's part of those reaches, the part that grows with its size, is KITEM_KART (extras.py); its
# centre's height above the road at 100 % (measured: 0.285 at 100 %, 0.142 at 50 %, 0.570 at 200 %):
KITEM_CENTRE_H = 0.285
ROCKET_TARGET = 0x6C       # the rocket's locked car
RACE_CARS = 0x10           # the race object's car list (begin; +14h end)
# The siren's flashing light (car +314h) and the shield (car +310h): each car has its copy of the
# model, placed every frame by the car update (esi = car) at the car's position plus a rotated
# offset (VEC_ADD); the shield's scale (1.1, pulsing) is written to model +2Ch every frame
# (VEC_COPY), the light keeps the one of its model.
KITEM_ADD_SITES = ((0x004336B2, "the shield's place"), (0x004338B7, "the siren's light's place"))
KITEM_SCALE_SITE = 0x0043370F
KITEM_LIGHT_SITE = 0x00436D1A      # mov [esi+314h],eax (6 bytes) at the Car load
KITEM_LIGHT_BYTES = "89 86 14 03 00 00"
CAR_LIGHT = 0x314
# A kart below SIZE_BOX_MIN percent takes an item box as far away as one of that size: the box hangs so high that a kart of 25 %
# would have to pass it within 0.28 to the side.
SIZE_BOX_MIN = 50
# The shadow: the car update gives the projected shadow (car +1DCh) the model's bounding sphere;
# its radius, at [esp+5Ch] (x 1.2, or x 3.5 while the kart respawns), was not scaled.
KSHADOW_SITE = 0x00433A35
# The planner's box round another kart (fn 0x439740, before the patch's geo_obst at 0x43996A):
# kart_obst in place of mov dword ptr [esp+5Ch],0.3 (8 bytes).
KOBST_SITE = 0x00439962
KOBST_WIDTH_BITS = 0x3E99999A
KOBST_BYTES = "C7 44 24 5C 9A 99 99 3E"
KSHADOW_BYTES = "8B 44 24 5C 8B CF"
MODEL_SCALE = 0x2C
CAM_TARGET = 0xA4
RAND_MOD = 0x004922D0      # int rand_mod(int n) = rand() % n  (cdecl)
TEXTMGR_GET = 0x00401710   # TextManager*    TextManager::Instance()
GET_TEXT = 0x00490C70      # std::string* TextManager::GetText(std::string* out, int id, int line)
STR_CSTR = 0x004946D0      # const char* std::string::c_str()
STR_DTOR = 0x0048CA70      # std::string::~string()  (leaves a valid empty string behind)
STR_ASSIGN = 0x004954D0    # std::string::assign(const std::string&)
ADD_LABEL = 0x00413A30     # MenuItem* Menu::AddLabel(const char* text, int y)   (not selectable)
ADD_LABEL_XY = 0x00413B10  # MenuItem* Menu::AddLabel(const char* text, int x, int y)   (not selectable)
ADD_BUTTON = 0x00413C00    # MenuItem* Menu::AddButton(const char* text, int y)
SOUNDMGR_GET = 0x00401390  # SoundManager* SoundManager::Instance()
FIND_SOUND = 0x00488CA0    # Sound* SoundManager::Find(const char* name, int)
STR_MENU_TOGGLE = 0x00595620   # "MENU_toggle"
STR_CTOR = 0x00494E70      # std::string::string(const char*)
FILEMGR_GET = 0x00401550   # FileManager* FileManager::Instance()
FILE_CLOSE = 0x00450F20    # void FileManager::Close(File*)
ARCHIVE_COUNT = 0x00410F70     # number of mounted mhk2-NN.dat files (ecx = FileManager + 4)
ARCHIVE_FIND = 0x00451360      # Entry* FileManager::Find(Archive*, const char* name); size at Entry+6Ch
SETTINGS_LOAD = 0x004136F0     # GameParameters::Load(const char* file)
V11_MOUNT_HOOK = 0x0046F7E7    # startup, the mount loop: lea ecx,[esp+28h] / mov ebx,eax before the mount
V11_SKIP = 0x0046F814          # ... the end of the loop body (frees the name, next number)
HIGHSCORE_INSERT = 0x00412AE0  # Menu::InsertTimeTrialHighscore(int kart): the name is the std::string at Menu+17Ch
PAGE_SET = 0x00413DD0          # void Menu::SetPage(int page): builds the page's items
PAUSE_PAGE_DONE = 0x004146D6  # SetPage's common end (the pause pages jump there when built)
PAGE_BUILD_LAST = 0x00422420   # the last of the three page builders SetPage calls (result pages)
PAGE_UPDATE_MAIN = 0x0041D400  # int Menu::UpdateMainPages(float dt): input of the main menu pages
UPLOAD_SITE, UPLOAD_ORIG, UPLOAD_BACK = 0x00421ACF, "84 C0 0F 85 FB 08 00 00", 0x004223D2    # ... item 1 of the result list ("Phantom Kart übertragen"), and its end
# The game's upload of a phantom, dead for good (its server is gone): the window (it loads a web page of its own accord), the login and upload it calls, and
# HttpConnection::Connect, the only way of the game to a server. (address, old bytes, new bytes, what)
UPLOAD_DEAD = (
    (0x004991C0, "56", "C3", "upload window: never opens"),
    (0x00497EE0, "55 8B EC", "33 C0 C3", "upload of a phantom: does nothing, not done"),
    (0x00496430, "8B 44 24 0C 56", "33 C0 C2 10 00", "HttpConnection::Connect: no connection"),
)
RESULT_UPDATE = 0x00421970     # int Menu::UpdateResultPages(float dt): result pages 0Eh..15h, the name entry among them
STRCHR = 0x00561270            # char* strchr(const char*, int) (cdecl); the name page tests a typed character with it
GREY_CALLS = ((0x0041BD53, "champ_start"), (0x0041DF10, "track_nav"))     # "Starte Meisterschaft", the track page's input: Navigate
GREY_TAG = tuple(int.from_bytes(b"<color 128 128"[k:k + 4], "little") for k in (0, 7))      # the start of a grey button's text (BUTTON_GREY)
BUTTON_GREY = "128 128 128 255"      # the game's: only a button that cannot be selected; everything else grey: CH_TAB_GREY
TXT_GREY = 1394                      # a button's own text in that grey (grey_item)
MENU_NAVIGATE = 0x004117D0     # void Menu::Navigate(float dt): mouse and up / down, sets the selected item
ITEMS_CLEAR = 0x004077E0       # clears the menu's item list (this = menu + 130h)
SET_TITLE = 0x00413CE0         # MenuItem* Menu::SetTitle(const char* text)
INPUT_GET = 0x004016A0         # InputController* InputController::Instance()
INPUT_READ = 0x0045C890        # float InputController::Read(const char* action): not zero = pressed
CAR_REBUILD = 0x0042BFF0       # Car: drops the physics objects before they are built again from the values
MENU_MOUSE_OFF = 0x00411040     # void Menu::HideMouse(): ends the time that the mouse is shown (+150h) and hides it, as up / down do in Navigate
MOUSE_TIME = 0x40400000         # 3.0 s: menu+150h after a move of the mouse
MOUSE_SHOWN, IMP_SHOWCURSOR = 0x005C3B95, 0x00595580      # a byte: the pointer is visible; Navigate calls ShowCursor only when it changes
STR_MENU_BACK = 0x00597570     # "menu back"
STR_MENU_SELECT = 0x00595F1C   # "menu select"
STR_MARK_LEFT, STR_MARK_RIGHT = 0x00596AE8, 0x00596AF0     # "&gt; ", " &lt;": the » « of a selected button (a text of the CSV cannot hold a ";")
STR_MENU_LEFT = 0x00596D4C     # "menu left"
STR_MENU_RIGHT = 0x00596D40    # "menu right"
STR_MENU_UP = 0x00596B44       # "menu up"
STR_MENU_DOWN = 0x00596B38     # "menu down"
# Held arrow keys repeat (1.12): after REP_DELAY seconds, then every REP_RATE seconds. Read from the
# keyboard's map of held keys (fn 0x45FEF0 on the object of fn 0x401A20), only while
# the game's window is active; REP_INJ is for tests (bits like REP_FIRE; bit 31: read the keyboard
# even while the window is not active). InputController::Read
# (0x45C890) answers "pressed" for an action whose REP_FIRE bit is set in this frame.
REP = 0x00885080
REP_FIRE, REP_INJ, REP_T = REP, REP + 4, REP + 8      # REP_T: four floats, the time each key is held
REP_COUNT = REP + 0x18          # the number of repeats so far (for tests)
REP_KEYS = ((0x26, STR_MENU_UP), (0x28, STR_MENU_DOWN), (0x25, STR_MENU_LEFT), (0x27, STR_MENU_RIGHT))
REP_DELAY, REP_RATE = 0.4, 0.1
# On the pages with values (VALUE_PAGES in consts/tuning.py; 1.14): left / right held for REP_FAST_AFTER seconds on
# a value repeat every REP_FAST seconds. More keys there (key_step), read like the arrows from the map of held
# keys: bit in km_keys and REP_INJ -> (key, steps); Bild auf / ab repeat like an arrow, Pos1 / Ende do not.
REP_FAST_AFTER, REP_FAST = 1.0, 0.04
# Q and E: the tab before and the next one (user 2026-12-22; as other games have it), bits 8 and 9 of REP_INJ.
TAB_KEYS = {8: 0x51, 9: 0x45}
# R and Entf on the pages of the settings (user 2026-12-22): a value at random, the default one (payload/hotkeys.py), bits 10
# and 11 of REP_INJ. Read as Q and E: a held key counts once, both together do nothing.
HOT_KEYS = {10: 0x52, 11: 0x2E}
HOT_RANDOM, HOT_STD = 1, 2          # km_hotkey
KEY_STEPS = {4: (0x21, 5), 5: (0x22, -5), 6: (0x24, -100), 7: (0x23, 100)}    # Bild auf, Bild ab, Pos1, Ende
KB_INSTANCE, KB_HELD = 0x00401A20, 0x0045FEF0   # the keyboard's key maps (singleton at 0x5E8534; the keyboard
                                                 # device's Read 0x45DB70 takes it so), the held key
# No input from the loading (1.13): the game loads before its frame loop starts, and window
# messages that arrive meanwhile wait. A key or mouse button that is held when the loop starts (a
# key-up lost to the developer dialogs that take the focus at the start, or Enter that started the
# game, still held) counts as a press in the first frame, so the main menu opened Rennmodus by
# itself. The frame loop's keyboard update (0x45FF30, call at 0x472F2B) and mouse update (0x4603D0,
# call at 0x472F38) are hooked: during the first INPUT_SYNC_FRAMES frames the keyboard's presses
# of the frame are dropped and the mouse's previous buttons are set to the current ones, so only a
# key or button that goes down after that is a press. INPUT_SYNC counts those frames.
KB_UPDATE, KB_UPDATE_CALL = 0x0045FF30, 0x00472F2B
KB_SET_CLEAR = 0x0045F4E0       # frees a std::set's nodes (this = the set, [esp+4] = its root)
MOUSE_UPDATE, MOUSE_UPDATE_CALL = 0x004603D0, 0x00472F38
MOUSE_INSTANCE = 0x0045D350     # the mouse (a singleton): +30h the buttons of this frame, +2Ch those of the last one. "menu select"
                                # (0x45ECF4) is Enter or Space, the left button's press (bit 0) or a gamepad's first button
INPUT_SYNC = 0x008850BC
INPUT_SYNC_FRAMES = 10
IMP_ACTIVEWINDOW = 0x0059539C   # GetActiveWindow
INPUT_READ_BODY = 0x0045C895
STR_PHANTOM_FMT = 0x00595EF8   # "data\Phantom\phantom-%d-%02d.mhk2"
STR_NEW_PHANTOM = 0x00595F3C   # "data\Phantom\new-phantom.mhk2"
VERSION_STRING = 0x005C38B8    # "V1.0": the first bytes of every phantom header (writable)
# import table slots
IMP_COPYFILE = 0x005951CC
IMP_LSTRCPYN = 0x00595278
IMP_SETFILEPOINTER = 0x00595280
IMP_WRITEFILE = 0x00595284
IMP_READFILE = 0x0059528C
IMP_CREATEFILE = 0x00595290
IMP_CLOSEHANDLE = 0x005952E4
IMP_WSPRINTF = 0x00595374

# --- phantom karts -------------------------------------------------------------
# A phantom file is a 6Ch byte header followed by the recording:
#   +00 char[20h] version ("V1.0")       +4C track (1..8)    +58 total time
#   +28 char[20h] id of the PC it is from   +50 class (0..4)    +5C three lap times
#                                           +54 character
# The player's name is in bytes 8..19; other programs can keep a checksum in 20..31.
PHANTOM_SIZE = 0x6C
PHANTOM_NAME = 8
PHANTOM_NAME_LEN = 12
PHANTOM_RUN = 0xFB04           # GameParameters: header of the run just driven
PHANTOM_TABLE = 0xAA04         # GameParameters: headers of all phantom files, [class * 64 + track - 1]
# The typed name has to survive until the next run is saved. It lives in a
# highscore entry the game never reaches (50 cc, track 64, rank 5), together with
# a marker, because the stock game leaves "-" and a character number there.
NAME_OFFSET = 0x2F10
NAME_MARK_OFFSET = 0x2F30
NAME_MARK = 0x454D414E         # "NAME"
# The recording: a 20 byte chunk header at 6Ch (1, 3, "car", 22, data size), then frames of
# 22 bytes from 80h: the recorder's clock (float, s since the green light), x, y, z (floats),
# three angles (words). The recorder takes a frame when 0.2 s have passed since the last one,
# so the frames lie 0.2 s plus up to one game frame apart.
# The replay finds frame i, the last one at or before its clock, and draws the position with a
# Catmull-Rom spline (fn 0x492010) through four frames, at t = (clock - t[i]) / (t[i+1] - t[i]).
# Such a spline runs from its second point to its third. The stock game (fn 0x43D0C0, mode 5)
# hands it frames i-2..i+1, so the kart showed frame i-1 at t = 0: one frame (about 0.2 s)
# behind its own clock. The patch starts the four at i-1 (PHANTOM_SPLINE_FIRST): i-1..i+2,
# from frame i to frame i+1. The angles were always right (linear from frame i to i+1).
# (The frames start at +80h of the file, 22 bytes each.)
PHANTOM_SPLINE_VA = 0x0043D2A5          # mov edi,<first frame of the four>
PHANTOM_SPLINE_FIRST_STOCK = -2
PHANTOM_SPLINE_FIRST = -1
# The recording stops at the finish, so its last frame lies up to one interval (0.2 s plus a
# game frame) before the line. When the replay clock passed it, the stock finder (fn 0x43B8E0)
# set the clock to 0 and the end flag (+32h): the kart jumped to frame 0 on the grid and never
# crossed the line. The patch lets it drive on for PHANTOM_RUN_ON s (ph_run_on, at 0x43B94A):
# the finder returns frame n-2, so t runs past 1, and the spline's point behind the last frame
# is the reflection 2 p[n-1] - p[n-2] (ph_reflect, at 0x43D300), not p[n-1] again; the kart
# keeps its speed to the end instead of slowing to half, and goes on past the line.
PHANTOM_RUN_ON = 0.25
PHANTOM_RUN_ON_VA = 0x0043B94A          # fxch st(1); fucompp; fnstsw ax (the clock is past the last frame)
PHANTOM_RUN_ON_ORIG = "D9 C9 DA E9 DF E0"
PHANTOM_FINDER_RET = 0x0043B96B         # pop edi ... ret 4, with eax = the frame
PHANTOM_FINDER_ZERO = 0x0043B950        # test ah,44h (the stock end: clock 0 or not)
PHANTOM_REFLECT_VA = 0x0043D300         # add ebp,0Ch; push 0 (the four points of mode 5 are read)
PHANTOM_REFLECT_ORIG = "83 C5 0C 6A 00"
V11_FILE = b"data\\mk2\\level01\\objects\\collision_border.dff\0"
V11_FILE_SIZE = 29772          # 42004 in V1.0

# --- "60 FPS physics" switch ---------------------------------------------------
# Stored in the three padding bytes behind the bool at GameParameters+4Ch, which
# the game writes to / reads from settings.dat with the rest of the object but
# never looks at. The switch is on by default (1.14): only PHYS_OFF_MAGIC means "off", so a new
# settings.dat and one of an older patch without it drive with the 60 FPS physics. "On" writes
# PHYS_MAGIC, which older patches (on only with exactly this value) read as on too.
PHYS_FLAG_OFFSET = 0x4C
PHYS_MAGIC = 0x463036           # bytes "60F" at +4Dh..+4Fh: on
PHYS_OFF_MAGIC = 0x46464F       # bytes "OFF" at +4Dh..+4Fh: off
REFERENCE_STEP = 0x3C888889     # float 1/60 s: the step the suspension was tuned for
