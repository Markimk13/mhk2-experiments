---
name: mhk2-track-variants
description: "Track variants and track files (2.0, branch tracks-2.0, issues #28, #29, #31): the hook at the game's file opening, the C code that changes a track in memory (track_mod.c), what each file needs, the other way round (edges, start, respawn, ramps), the page Strecken-Varianten, the editor tools/track_editor.html, the tests, what is open."
---

User, 2027-01-01: "each of the 8 original tracks can be replaced by new track variants that can either directly defined in the
settings or can be added by inserting a new track file in a certain sub-folder ... the track file is then created by the editor".
Built on the branch `tracks-2.0` (main stays at 1.14). Nothing of the game is stored or shipped: the exe changes the files while it
reads them. Basics of the tracks: [[mhk2-tracks-and-championships]].

## How it works
- `payload/track_variants.py`: six calls of FileManager::Open (0x451850, FILE_OPEN_CALLS) go through `track_file` -> `track_open`.
  A file of `levelNN` with a variant is read whole, changed and given back as the game's file in memory (class 0x59AA60).
- `sandbox/tools/track_mod.c` does the work; `track_mod.sh` -> `c2py.py` turns it into `tools/mhk2patch/track_mod.py` (never edit that
  by hand). `track_host.py` compiles the same source as a library: tests without the game, `track_check_all.sh` checks every file of
  every track (bounds, normals, order of the collision triangles, writes behind a block).
- RenderWare skips a chunk in a memory file as a seek from the END: it landed before the start, *Fabrik* crashed at 0x450698.
  MEMORY_SEEK_SITE makes the seek from the end stay at the end.
- The collision search (0x5145F0) wants the triangles of a leaf in the order of the leaves (`leaves()`).
- Saved: TRACK_VAR_VALUES (8 ints in GameParameters; 0..7 built in, else the hash of the file's name) with the marker "TVAR". Counts
  only in championships (modes 1 and 3), with the tab open in the walkthrough. Computer karts take no shortcuts on a variant.

## The other way round
- **The edges of the road.** TrackPath::Load thins both edges out to pairs of points that lie opposite each other (fn 0x444A10, call at
  0x445A51). First I reversed the edges before that: then the game pairs them walking backwards, and in *Bergwerk*'s hairpin it takes
  the wrong leg (pairs up to 196 units apart). The middle of the road and with it grid, setting back, and the aim of the computer karts
  were beside the road there. Now `track_turn` lets the game pair them its own way and turns the finished pairs round (vectors at
  path+68h and +78h). `track_tool.py pairs` shows the distances: the same as on the original on every track (at most 30 units).
- **Start.** `start spline offset` is a share of those pairs, so it was computed from them (`track_tool.py starts`, at least 8 units
  before the lap line): `other_way()`. A grid on the line costs a lap ([[mhk2-tracks-and-championships]], lap counting).
- **Respawn boxes**: `"parameters" "x y z heading"`, heading in degrees from +x towards -z: + 180 reversed, 180 - a mirrored.
- **Ramps** (`other_way_ramps`, the same table in the editor, compared by `tests/test_track_editor.py`): the road drops at eleven places,
  a wall from the other side. A ramp lifts ground below the line that falls from an edge. A negative length lifts one side only
  (*Sumpf*'s gap at (-231, -90): a ramp on both sides lifts the landing too, and the karts never got over). collision_drop and
  collision_border keep their height (F_DROP).
- **Posts** (`other_way_posts`): *Winter*'s tunnel has posts on the road's edge at (149.4, 166.0) and (141.1, 158.3). Karts from the other
  side ran into them in every race (45 to 310 kart seconds). The level gets two avoid points there ("Obstacle", as *Ägypten*'s columns).
  They help, but a kart that comes down the bank can still get stuck behind a post.
- **The watch** (`geo_watch`, [[mhk2-computer-kart-ai]]) sets a hanging computer kart back after 5 s, but only from 200 cc on. In the slower
  classes a kart stood at the post until the end of the race. A track with a variant now has the watch in every class (`track_varied`).
- `track_var_live.py` drives 150 cc without `--cls` (2; 4 = 250 cc): my races up to 2027-01-01 07:40 were all 150 cc.
- Result with all this, 130 s, six computer karts, 250 cc on all eight reversed tracks and 150 cc on 2, 6 and 8 (*Winter* also mirrored):
  every kart gets round, its laps count. The most standing time at one spot, all karts of a race together: 22 s (*Winter* (-100, 75)).
  Most set back: *Sumpf* (75, 300), 11 times. The original tracks in the races before: below 10 s.

## Track files
- **Values of `set`.** The game reads as many numbers as it expects for a value, and behind the command's numbers came the next line:
  `set "Fog" "color" 1.0 0.5 0.25` (three of four numbers) crashed at 0x5642F0. Now `merged()` puts the command's numbers into the
  game's own value one by one; what is missing or no number stays. `number()` ends at a million, otherwise places became NaN.
  `track_fuzz.py` throws broken files at the code (2027-01-01: 1771 files, no write outside, every number finite).
- **Kinds of `body`** (seen in the game): 0 red box, 1 wooden crate, 2 barrel, 3 cone, 4 red drum.
- The file is UTF-8 (the editor writes it so), the name in the menu is turned into Windows-1252.
- Checked in the race: a file with every command, and the same file with `mirror` (an exact mirror image), gravity 60 %.

## The page and the editor
- Page PAGE_TV (34h, `payload/track_page.py`) behind the button on the tab *Strecke*. *Zufall* draws for each track another built-in
  variant; the buttons of the tab *Strecke* include the variants.
- `tools/track_editor.html`: one page without any outside resource (CSP). It opens the player's `mhk2-00.dat` in the browser, decrypts
  the track's files and draws them with WebGL. `shapePoint` must stay equal to `point()` of the C code: compare them with
  `track_editor_serve.py` (`/points`, from a file `sandbox/work/cmp.json` of points and wanted places).

## Tests
- `track_var_live.py <out> [--secs S] <level>:<variant> ...`: races. It sets the marker itself; without it all tracks are originals, and
  early runs "passed" that way. TRACK_GRID=1 prints the grid and writes the edges, TRACK_TRACE=1 writes every kart's way (then
  `track_tool.py hangs`), TRACK_WHERE=1 prints where the karts are at the end.
- `track_fuzz.py [seconds] [seed]` (see above, no game). The race test takes its track file out of `data\tracks` again: files left there made
  the page test fail, which counts them.
- `track_var_page.py <out>` the page (MHK2_LANG), `tests/test_track_editor.py`.

## Open
- New road, a free warp, a ninth track (#30): not built. The ground moves only at the corners of its triangles.
