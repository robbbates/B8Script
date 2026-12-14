# Stage: after the corpus

Read `CLAUDE.md` and `docs/new-program.md` first. End with a pull request into `main`. Robb's decisions of
2026-12-14, after the corpus stage (PR 101). Programs and docs only: no interpreter, no spec.

## 1. The kits

- **L:** `[L13'10']` becomes `[L"/;"$]` in `docs/idioms.md`, and in every program that carries it (CONNECT4, DUNGEON,
  HANGMAN, KLONDIKE, MASTER, MERCHANT, SUPERTRK, TETRIS, WUMPUS; check for others).
- **R, the Random kit:** IDOL's full-period generator replaces `r × 75 + 74`: `[Rr@25173*13849+:r!256/;255&%M]`
  (6 bytes more; every one of the 65,536 states in one cycle). Update the kit's notes (the "31 cycles" note goes;
  say why it reaches every state: the step is odd and the multiplier less 1 divides by 4), and every program that
  carries the kit's R (the games with `r@75*74+`). The tweets take it only where they still fit 140 or 280; SNAKE is
  at 280 and keeps its own. A game's scripted tests may need new keys where the new numbers change play: keep each
  test testing what it tested, and say in the handoff which tests changed.
- **F, the Tables kit:** CHESS's value-table fill uses the kit's F. F's comment line in the kit says that the values
  ride on the data stack, so one call takes no more than the stack holds (about 60, fewer inside words and blocks).

## 2. Two kinder programs

- **REFLEX** (tweet140) times the reaction through `[3`, so the score is in milliseconds on every machine, not loop
  passes. It must stay within 140.
- **LEDIT** (`programs/cpm/`): Ctrl-C through `[1` asks "Save first?" before the text is lost; yes saves as its save
  command does, then ends.

## 3. The docs teach the options

`docs/tutorial.md` and `docs/idioms.md` still teach the old K loop and `/M/J` (the corpus PR lists the places). Don't
just delete them: Robb wants the docs to show what options there are and different ways of doing a thing. Where a
doc shows one way, show the current way first, then the others as alternatives, each with when it suits: for a new
line, `/;` in a string, `L` (the kit word), `13'10'`, and `/M/J`; for seeding, `[3 1r^;]` with plain `0?`, and K's
counting loop for a program whose `[3` does something else. Keep each to a line or two. `experiments/b8scalc` is the
B8SCALC stage's.

## 4. Benchmarks

Measure `docs/benchmarks.md`'s tables again (the eight runs and anything else the changed programs reach), with the
tools that made them, and update the tables. Say what moved.

## Tests

CLAUDE.md rule 3, for each changed program: `ref.py` and its own scripted tests, then `gamecheck.py` on the Z80 and
Windows builds for that program alone. Regenerate each `.B8S` with `b8strip.py`; rebuild the web player once at the
end. `stackdepth.py` for each changed program listed in `docs/benchmarks.md`.

## Handoff

CLAUDE.md rule 6, with each program's size before and after.
