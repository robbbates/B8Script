# Working on the B8Script repository

Every Claude Code session in this repository reads this file first.

## What this is

B8Script is Robb Bates's postfix stack language for 64 KB 8-bit computers: every instruction is one ASCII character,
and the source text runs in place. This repository holds the spec, the interpreters for five targets (Z80, 8080, 6502,
6809, Windows), the reference interpreter and tests, the web player, and the games and programs. The README's
"Where things are" table says where each lives.

## Where the truth is

- **The spec, `docs/b8script.md`, is the only source for the language.** Every interpreter, program and doc follows
  it. If something disagrees with the spec, the spec wins; say so in the pull request rather than quietly picking one.
- **The reference interpreter**, `B8Script-interpreters/testing/ref.py`, is what every build's output is compared with.
- **The work ahead** is `notes/ROADMAP.md`. Ideas under discussion are the other notes in `notes/`; nothing in them is
  decided unless it says so.

## Rules

1. **The language changes only with Robb's approval.** A change to what a character does, or a new one, is laid out
   for him first (the problem, the options with gain and cost, a recommendation), then goes into the spec, then the
   interpreters.
2. **Generated files are not edited by hand.** A `.B8S` comes from its `.TXT` (`b8strip.py`); `web/b8script.html` from
   `web/build.py`; the release images from `mkrel.py`.
3. **Test what the change reaches, no more** (Robb, 2026-12-08):
   - a new or changed program: only that program, on `ref.py` and its own scripted tests, then `gamecheck.py` on the
     Z80 and Windows builds for that program alone;
   - a change to an interpreter: the full run in `B8Script-interpreters/testing/README.md`, every CPU, every game, and
     the layout and branch checks;
   - a docs-only change: nothing to run.
4. **Every new program gets its peak stack depths measured** (`stackdepth.py NAME`) and listed in
   `docs/benchmarks.md` (Robb, 2026-12-11).
5. **Work on the branch the session is given** (a `claude/...` branch), commit in small steps with plain messages, and open a pull request into
   `main` at the end, with what was run and its results.
6. **Keep a handoff** in the pull request's body: what is done, what is not, choices made, and open questions. The
   next session starts with no memory of this one.

`docs/new-program.md` covers writing a game or program in full; follow it.

## Keeping it clean

- Docs describe what is, not how it got there. History lives in git.
- This repository is public. It describes B8Script on its own and doesn't depend on any other project.
- A change that is replaced leaves no trace: its code, tests and docs go with it.

## How Robb likes things

- Start from what is fundamentally necessary, settle that, then look at options.
- **The cost of a rewrite or rebuild is never a reason to avoid a change** that improves B8Script: rewriting
  programs, regenerating files or rebuilding every interpreter is part of the job (Robb, 2026-12-13).
- When there is a choice, explain the problem first, then the options with their trade-offs (a table works well), then
  a recommendation labelled "Recommendation:". Don't make his decisions for him. He is open to unconventional ideas.
- Short, plain sentences. He wants to understand the reasoning, not just get the result.
- When he asks a question, answer it; don't treat it as a request to build something.

## The coordinator

The chat that plans and reviews stages starts from `notes/COORDINATOR.md`. Stage prompts are in `notes/prompts/`.
