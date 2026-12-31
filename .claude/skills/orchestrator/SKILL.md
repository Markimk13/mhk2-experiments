---
name: orchestrator
description: Work through a list of points the user gives (features, fixes, follow-ups from a test video), each in its own sub-session that builds, tests and commits it on main, one after another, while this session coordinates: briefs, hand-overs of .claude files, questions, reports. Use when the user gives several points and asks for sub-sessions ("mach N sub-sessions", "each point in its own session"), or sends follow-ups to points already done.
---

# Orchestrator: points in sub-sessions

The user collects points (often after a test with the race recorder) and wants each one built
in its own sub-session. This session is the orchestrator: it writes the briefs, starts the
sessions one by one, applies what they cannot write, checks and reports. It does not build the
points itself.

**Name:** the orchestrator session's title contains "Orchestrator" (for example
"Orchestrator: Gegner settings"), so the user finds it among the sub-sessions in the sidebar. Set
it with `set_session_title` when the skill starts, if the title doesn't have it yet.

## Rules the user set

- **One sub-session per point**, started with `start_session` (`user_asked`, `fresh`,
  `use_worktree: false`, `wake_when_done: true`). **No worktree, never in parallel:** the next
  point starts only after the one before has committed, so every session has the checkout to
  itself.
- **Each sub-session commits its point on `main`** (the user authorized these commits when they
  asked for the sub-sessions). **Nothing is pushed.** The post-commit hook deploys each build.
- **Open questions:** a sub-session does not stop to ask. It takes the recommended option and
  lists the decision in its report. The orchestrator collects the decisions for the user.
- **Order and waits:** keep the user's order. When the user says "wait before point N" or "let
  session X take its turn first", hold the next start until they say go.
- **No question between points.** The user's list is the go for every point on it. When the app refuses
  `start_session` for a point on the list ("Start sessions only on the user's own words"; user,
  2026-12-24):
  - a small point: build it in this session, with the same steps as a brief asks for;
  - a larger point that no later point needs: skip it, offer it as a card (`own_initiative`), and go on
    with the later points in the same way (the app refuses their start too, until the user writes);
  - a larger point that later points need: offer the card, send one `PushNotification` and wait.
  The report names what was built here and what was skipped.
- **Follow-ups to a point already done** go to the session that built it (`SendMessage` with its
  `local_…` id), not to a new one. Several follow-ups in a row may be queued to the same session.

## Overlap, tests, health (agreed with the user 2026-12-27)

- **The next point reads while the one before tests.** Start it in the user's own turn with a brief that waits
  for a signal file (`sandbox/<topic>/GO.txt`, see *Waiting for another orchestrator*); it reads and plans until then.
  A session that waits counts as working, so the app does not wake the orchestrator when another one ends: start
  a watcher on that one's hand-over file and transcript.
- **Worktree: a trial with one package** (traps, package 8 of the challenges list). Only for a point that touches
  other files than the one beside it. Its `sandbox/local.json` has absolute paths and no `deploy`; it commits on
  its branch, the orchestrator merges when `main` is quiet and has it tested again. The test games of all
  checkouts share the PC's limit; the point on `main` gets the larger part.
- **Per commit only the tests that the change touches** (user, 2026-12-28), once with the final build; the table is in the skill
  [game-test](../game-test/SKILL.md), section 2. The orchestrator runs the whole row once at the end of a round and before a release.
- **Archive finished sub-sessions** (user, 2026-12-28, a standing yes): from about 10 on, by itself, those that are finished for
  sure: on `main`, notes applied, no follow-up to expect. Archive, never delete, and name them in the report. Their worktree and
  branch go with them, only when the branch is wholly in `main`, `git status` is clean and the ignored files (`.claude/issues/`,
  notes, results) hold nothing that the main folder does not have.
- **Flaky tests** go into the report and from there into `.claude/notes/mhk2-flaky-tests.md`. A session of its own
  repairs them between two points, never inside one.
- **Health check** (decided 2026-12-27: "passt, fix so hinterlegen"): before each release and after each large round,
  about every 100 to 150 commits, not more often; the orchestrator starts it by itself. Last one: 39b14f6, 2026-12-27.
  Small part: a unit test that reports new unused constants and texts in every test run (to be built in the cleanup
  after the challenges packages). The large one is read only, with a report to the user; what it finds
  is cleaned up in a commit of its own: changes that do not belong to a commit's purpose, code, texts and tools
  nobody needs any more, notes that no longer fit the code, the same thing built in two ways (the list in
  `.claude/rules/menu-rules.md` too: unified where it makes sense, user 2026-12-28).
  Physics, when the driving or collision code changed since the last health check: `phys_check.py plan long` against v1.8 and the
  original (several hours on three lanes, can be stopped and continued), user 2026-12-31.
- **Who decides** (user, 2026-12-28): the rule in `CLAUDE.md` ("What does not change the game is Claude's decision"). So the
  user gets no question about code, tests, tools or notes, only a line on what changed.

## Before the first brief

- **Test video:** when the user says "see video of 17:22" or "my latest video", find it in the
  game folder's `recordings/video/` (the newest `.mkv`, or the one named by the time). The JSON
  next to each race in `recordings/data/` gives class, track, karts, tuning and `video_t` (with a pause in the race also `shifts`, see `media_time()` in `tools/race_recorder.py`), the
  second in the video. Make contact sheets into `sandbox/video_<time>/` (ffmpeg, one frame
  per 15..20 s, `tile=4x4`, 320x240) and look at them, so each brief can name the right seconds.
  The video and the data are read only.
- Give each point's brief the video path, the seconds of its scenes and the data files.

## The brief

`prompt` (the task) and `background` (at least 80 characters) of `start_session`:

- The user's words, quoted (they are often German), and what they mean in the patch.
- What is known: the notes and tools that cover the area (see the note list in `CLAUDE.md`).
- What done means: patcher change, unit tests, the skill patch-check (0 mismatches), a sandbox
  test with the skill game-test (pictures it looked at, measurements with numbers), the
  `CHANGELOG.md` bullet of the next release, `README.md` / `docs/` when the point finishes a
  feature, then the commit on `main` with `Refs #N` (the issue of the point; `Refs #41, #19` and
  so on).
- The rules: read `CLAUDE.md` and `.claude/rules/patcher.md`; never touch the user's game folders
  or `mhk2-originals/`; test games only through `gameslot.spawn`, at most six on the PC (three when it measures), never take
  focus, keys or the mouse; stop only its own processes; never run `deploy_build.py` or the hook
  by hand; open questions take the recommended option.
- Which commits landed on `main` since the area was last touched, so it reads the current state.
- **Tools** go straight into `sandbox/tools/`, with their line in `sandbox/README.md`, and into the
  sub-session's own commit. No copy of the tools folder.
- **Waiting for test runs:** wait inside the turn, with foreground loops of just under 10 minutes, not by ending the
  turn after each start (every end of turn sends the user a note). In each loop check that the job still runs and its
  files grow; when it is gone, find out why and start it again. End the turn only when the point is done or needs the user.
- **The hand-over:** a sub-session cannot write under `.claude/`. It puts every edit meant for
  `.claude/` (notes, skills) and the `CLAUDE.md` note line into
  the orchestrator's shared notes folder (the app's `side-session-notes/<orchestrator session id>/`
  folder, whose path the orchestrator gives in the brief) with a hand-over file named after the
  point (`<point>-handover.md`): where each file goes, and the exact old and new text of each
  note edit.

## Waiting for another orchestrator

When another orchestrator still works in the checkout and the user will be away (done this way in the
night to 2026-12-24; the start on the signal worked, the message to the other orchestrator cost five
hours, see below):

- The app refuses `start_session` in a turn that another session's message began. So do not let the
  other session wake this one: start the first sub-session at once, in the user's own turn, with a
  brief that begins with waiting.
- **The signal is a file**, `sandbox/<topic>/GO.txt` (ignored by git). The other orchestrator
  creates it when ALL its points are done, its notes are committed, the tree is clean and none of its
  sessions runs. It sends no message here.
- **The user passes the request on, never `SendMessage`.** Give the user a short text to paste into the
  other orchestrator while they are still there. The app lets an orchestrator start the next
  sub-session only in a turn that follows the user's own turn, or a chain of wake-ups after one. A
  message from another session starts a turn in between and breaks the chain: on 2026-12-24 the other
  orchestrator's next `start_session` was refused at 01:59, it could only offer a card, and it waited
  for the user until 07:04. Afterwards read `list_events` to see that it agreed.
- **The sub-session waits inside its first turn**: a foreground Bash loop of just under 10 minutes,
  repeated, with an upper limit (14 hours). It must not end its turn, else nothing starts it
  again. Until then it only reads. After the signal it checks `git status` and `git log`, and it
  reads the files again before it changes them.
- Its end of turn wakes this session, which then starts the next point as usual.
- Until then this session changes nothing in the checkout either: a dirty tree holds up both.
- The user's order "wait for the other orchestrator" means all its points, not the sub-session it runs
  just now.

## When a sub-session reports

1. `git log` / `git status`: the commit is there, the tree is clean.
2. Read the hand-over file. Apply the note edits with a small Python script in `sandbox/work/`
   (deleted after use):
   - read and write UTF-8 with `newline=""` and keep each file's line ending (CRLF or LF);
   - take the new text from the hand-over's fenced blocks with a line-based parser (fences may be
     indented or carry a language: a regex over the whole file mismatches them);
   - assert that each old text occurs exactly once before replacing; when it fails, look at the
     file (the text is often wrapped differently) and fix the anchor, not the assert.
3. `py -m unittest discover -s tests`, then commit the `.claude/` files (and `CLAUDE.md`) with a
   short message and the same `Refs`. The hook makes no build when nothing under `tools/` changed. While another
   session has uncommitted work on `main`, commit only your own files (`git commit -- <paths>`).
4. Start the next point, then tell the user: what the point changed, the numbers measured, the
   decisions taken, what was not checked, the commits, the deployed build, nothing pushed.

A note that a session "finished a turn" is not the end of its point: it may be waiting for test
races. Say so in a line and wait for the next note.

## When a sub-session stands still

On 2026-12-31 a measurement died at 19:58, right after its session had ended the turn. Nothing woke anybody, and the
orchestrator told the user that all was fine without a look; it was found at 22:40, because the user asked. So:

- While a sub-session runs tests, keep a watcher on it with `run_in_background`:
  `py -u .claude/skills/orchestrator/stall_watch.py <its transcript>`. It costs nothing while it waits, and its end wakes the
  orchestrator: after 15 minutes without a new line and without a running test, or after 75 minutes with one. Start it
  again after each end, stop it (`TaskStop`) when the final report is there. It sees the tests of every session of this
  project, so tests of another one can delay it up to the 75 minutes.
- The transcript is a `.jsonl` in the project's folder under `~/.claude/projects/`: the one that holds a sentence of the
  session's last message (`list_events`).
- When it ends: look at the processes and the newest files, then ask the session with `SendMessage` to go on.
- Before you tell the user that something runs, look at the processes or the newest files. A note of the session is no proof.

## When the app holds back a note

When the user wrote in the sub-session, the app holds back the note for the turn they started (2026-12-24: the push of a
whole point was missing). So whenever the user has answered in one, start a watcher with `run_in_background` on its
hand-over file and the age of its transcript; its end wakes the orchestrator. Limits: 5 min quiet with the hand-over there,
15 min quiet without. The longest normal pause was 12 min; measuring runs took up to 68 min, so give those more.

## When a sub-session waits for the user

A sub-session that needs the user (a blocked command, a permission, a decision) holds up every
point after it, and only its own row shows "needs input". The user watches the orchestrator and
gets no notice (2026-12-23: missed twice). The user often runs the round from the phone, where
only the orchestrator session is within reach, not the sub-sessions. So pass it on each time, in
the same turn:

1. Send one `PushNotification`: which point waits, and for what.
2. End the turn with `wrap_up` and `blocked: true`, so this session shows "needs input" too. Its
   `ask` is the orchestrator's own question, whether the user has answered in that session (for
   example "Hast Du in der Tasten-Session geantwortet?"), with a button such as "Ist beantwortet".
   Do not repeat the sub-session's question as one to approve here.
3. In the closing message: everything the user needs to decide without opening the sub-session
   (what it wants to do, on which files or programs, why, what happens otherwise), a link to the
   session, and that an answer here is passed on. Send pictures it is about with `SendUserFile`.
4. When the user answers here, pass their words on verbatim with `SendMessage`, only for what they
   answered.
   A step that auto mode blocked is different: a yes passed on does not count in the sub-session
   (2026-12-24). The user answers in that session, or allows this session, in words that name the
   step, to run it here; then run exactly that step and let the sub-session go on.

Never approve it for the user, and do not work around the block.

## Phone notification when the points are done

The user often leaves the PC while the points run (another room) and wants to know on the phone
when everything is ready to test (2026-12-20). When the orchestrator starts:

- Turn on Remote Control for the orchestrator session (`set_remote_control`, `"self"`,
  `enabled: true`): `PushNotification` reaches the phone only with it; without it, the notice
  shows on the PC alone. The app asks the user to approve once. It also needs
  `"agentPushNotifEnabled": true` in the user's `~/.claude.json` (set on this PC 2026-12-20;
  without it the tool answers "mobile push is disabled in /config"). The tool skips the push
  while the user is active in the app, so a test only works while they are away. On the phone,
  the Claude app's notification setting "Updates zu Claude Code Sitzungen" was on when the first
  push arrived (2026-12-20); with it off, an earlier push did not arrive.
- Keep the PC awake: `request_keep_awake` with `until: "session_idle"`. It lets go after about
  5 minutes in which this session has no turn, so while the orchestrator waits, the
  sub-sessions' own turns keep the PC awake (the app does that for every turn). It does not stop
  a closed lid or a manual sleep.
- When the last point is in and checked (the steps under *When a sub-session reports*), send one
  `PushNotification` (under 200 characters): ready to test, the deployed build, how many points,
  anything that failed. Not one per point. The only others are for a sub-session that waits for
  the user (*When a sub-session waits for the user*), one each time.

## Sandbox slots

Leftover test games of a finished sub-session block the slots. When a sub-session asks,
check the process (`Get-CimInstance Win32_Process`: path under `sandbox\game*`, started
by a session of this orchestrator) and stop it by its pid only then. Never stop the user's game.

## At the end

Run `py sandbox\tools\sandbox_cleanup.py --delete` at the end of each round and in each health check (worktrees
are included), and look at the size of `sandbox/runs` in each worktree: a sub-session's raw data goes with its round.

When all points are in, list per point: the commits, the decisions taken, and what is left (not
measured, known limits). The user tests the deployed build and sends follow-ups, which go back
to the session of that point.
