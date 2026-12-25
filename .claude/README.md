# .claude – notes, rules and skills

What Claude learned about this project, and how it works in it. It is kept
here, next to the project, instead of in Claude's private memory folder and in temp folders.
[CLAUDE.md](../CLAUDE.md) in the repository root links to it.

| Folder | Loaded | Content |
| --- | --- | --- |
| `notes/` | When a task needs a note | What Claude found out about the game and the patch: addresses, file formats, measurements, decisions. The index is the list *Notes* in `CLAUDE.md`. |
| `rules/` | Automatically, when a session works on the files a rule names (`paths:`) | Rules for one part of the project, for example `patcher.md` for the patcher (`tools/patch_200cc.py`, `tools/mhk2patch/`) |
| `skills/` | When a task matches a skill's description | Procedures: `game-test`, `patch-check`, `showcase-video`, `public-docs`, `release`, `orchestrator` |

## notes/

One Markdown file per topic. The `name` and `description` at the top say what the note
covers. When a note is added or renamed, change its line in the list *Notes* in `CLAUDE.md`.
Claude's private memory holds no copies: the notes here are the only ones.

## The sandbox

The test tools, the fixtures and the test games are in [sandbox/](../sandbox/README.md) at the top of the repository
(until 2026-12-25 in `.claude/sandbox/`). Sub-sessions can write there, but not in `.claude/`.
