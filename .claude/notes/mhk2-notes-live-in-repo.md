---
name: mhk2-notes-live-in-repo
description: "The user wants Claude's project knowledge, helper scripts and the test sandbox kept in the repo (.claude/ and sandbox/, rebuildable parts ignored by git), linked from CLAUDE.md"
---

The user wants what Claude knows and makes for the project to be visible and versioned with
the project, not hidden in the user profile or lost with a temp folder (a reboot can clear a
temp scratchpad). They asked for it in their first repository: the notes and helper scripts
on 2026-11-18, the sandbox on 2026-11-19. The sandbox was in `.claude/sandbox/` until 2026-12-25. It moved to `sandbox/`
(user's yes) because sub-sessions cannot write under `.claude/`: they copied the tools folder and edited the copy, and auto
mode often blocked those commands. Older texts and commits name the old place.

**How to apply:**

- Knowledge goes into a note in `.claude/notes/`, with a line in the list *Notes* in
  `CLAUDE.md`. Keep no copy in Claude's private memory: the note here is the only one.
- Rules for one part of the project go into `.claude/rules/` with a `paths:` list; procedures
  go into a skill in `.claude/skills/`.
- Write helper scripts straight into `sandbox/tools/` and run tests in
  `sandbox/`. Builds to check go under `builds/`, results under `runs/`. Do not start a
  work folder in a temp directory.
- Git keeps `sandbox/tools/` and `sandbox/fixtures/`; everything else in the sandbox is
  ignored, so a new kind of generated file needs no ignore rule. A new fixture the tests depend
  on goes into `fixtures/`.
- Repo changes are committed only when the user says so.

Related: [[mhk2-windowed-test-recipe]], [[mhk2-user-context]].
