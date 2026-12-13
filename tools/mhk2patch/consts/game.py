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
# "Kart size"): the look and the chassis box, nothing else.
# - Look: the car update (fn 0x4305F0, esi = car, the frame time pushed) calls its model's update
#   (car+1C0h, or the LOD model car+1C4h while car+34Ch is set; vfunc +30h), which builds the
#   model's root frame from the body's position and rotation (fn 0x475F30). The model's own origin
#   lies on the ground under the kart (its wheels end at z 0), so RwFrameScale with "preconcat"
#   right behind that update grows the kart and its driver upwards, the wheels on the road.
# - Box: the Car load (fn 0x4343E0, esi = car, edi = the rigid body, ebp = the collision
#   aggregate of 5 primitives: the 4 wheel spheres and the chassis box, built by fn 0x42C5C0) gives
#   the body its mass and inertia from that geometry (fn 0x4D5A40 -> 0x4D3AF0). The box is enlarged
#   right after it, so the inertia stays the stock one; then the aggregate's cached bound
#   (fn 0x4D36A0) is computed again.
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
AGG_BOUND = 0x004D36A0         # cdecl (aggregate): its bound, cached in the aggregate
RW_FRAME_SCALE = 0x0053B6C0    # RwFrame* RwFrameScale(RwFrame*, const RwV3d*, combine) (cdecl; RwMatrixScale 0x53A620,
                               # combine 1 = preconcat; 0x53B760 is RwFrameTransform, 0x53B620 RwFrameTranslate)
CAR_MODEL, CAR_MODEL_LOD, CAR_LOD_FLAG = 0x1C0, 0x1C4, 0x34C
MODEL_CLUMP = 0x70             # the model's RpClump (its root frame at clump+4)
CAR_CHASSIS_SIZE, CAR_CHASSIS_POS = 0x64, 0x84     # half extents and centre of the box (karts.txt)
AGG_BOX = 4 * 0x60             # the box: primitive 4 of the aggregate, 60h bytes each
PRIM_POS, PRIM_DIMS = 0x30, 0x40   # a primitive: its matrix' position, the box's half extents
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
RESULT_UPDATE = 0x00421970     # int Menu::UpdateResultPages(float dt): result pages 0Eh..15h, the name entry among them
STRCHR = 0x00561270            # char* strchr(const char*, int) (cdecl); the name page tests a typed character with it
MENU_NAVIGATE = 0x004117D0     # void Menu::Navigate(float dt): mouse and up / down, sets the selected item
ITEMS_CLEAR = 0x004077E0       # clears the menu's item list (this = menu + 130h)
SET_TITLE = 0x00413CE0         # MenuItem* Menu::SetTitle(const char* text)
INPUT_GET = 0x004016A0         # InputController* InputController::Instance()
INPUT_READ = 0x0045C890        # float InputController::Read(const char* action): not zero = pressed
CAR_REBUILD = 0x0042BFF0       # Car: drops the physics objects before they are built again from the values
STR_MENU_BACK = 0x00597570     # "menu back"
STR_MENU_SELECT = 0x00595F1C   # "menu select"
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
# mhk2_manager keeps the player's name in bytes 8..19 and its checksum in 20..31.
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
PHANTOM_FRAMES = 0x80
PHANTOM_FRAME_SIZE = 22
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
V11_FILE_SIZE = 29772          # 42004 in V1.0 (the manager's TODO.txt names the same file)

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
