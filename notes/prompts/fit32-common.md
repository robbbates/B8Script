# Fitting to 32 columns: what every fitting stage shares

Each fitting stage's prompt names its programs and points here. Read `CLAUDE.md`, `docs/new-program.md` and
`experiments/small-screens/README.md` (its "Decisions so far" and each program's row) first.

## The target

Robb, 2026-12-15: before 1.0, these programs fit a screen 32 columns wide and 24 rows tall. Every line a program
prints, its opening text and help included, is within 32 columns, and a screen it draws is within 24 rows. A program
is changed in place (it loses nothing on an 80-column screen); say so in the handoff if one would lose something.
Keep each game playing the same unless its row in the README or the stage prompt says otherwise. Plain code, every
trick explained in the `.TXT` ("If you don't understand the code, you don't own it").

A tweet stays within its limit (140 or 280 characters of `.B8S`); cut title or text before game.

## Proof and tests (CLAUDE.md, rule 3, for each changed program)

- `experiments/small-screens/survey.py NAME`: widest column 32 or less, lowest row 24 or less. Give the numbers.
- `ref.py` and its own scripted tests (`test_games.py NAME`, `test_tweets.py`, `test_programs.py` as it applies),
  with expectations updated for the new layout; `b8strip.py --same`; then `gamecheck.py` on the Z80 and Windows
  builds for those programs alone.
- `stackdepth.py NAME` into `docs/benchmarks.md` where it changes.
- `web/build.py`, and `test_web.py` if keys or the menu changed.
- The program's row in `experiments/small-screens/README.md`: its new width and rows, 40 and 32 "yes", ease "none",
  and the Counts table; `snapshots.txt` regenerated for it (`snapshot.py`, which keeps only programs wider than 32).
- The docs that describe what changed: tweets.md's listing and size, the READMEs, `docs/programs/` if the program
  has an overview there.

## Handoff

CLAUDE.md, rule 6: per program, what changed, the size before and after, its widest column and rows after, and what
to try. Paste the new screen of each program that draws one. Then a plain line on whether the pull request is ready
to merge.

## Running side by side

The fitting stages run at the same time, so each touches only what is its own:

- its program's files, its own entries in the test scripts, its row in `experiments/small-screens/README.md`, its
  line in `docs/benchmarks.md`, and its own docs (its README row, `docs/programs/` overview, tweets.md entry);
- **not** `web/b8script.html` (don't run `web/build.py`), the survey README's Counts table, or `snapshots.txt`. The
  coordinator rebuilds and regenerates those once the fitting PRs are in. Say in the handoff if the web player's keys
  or menu need a change.

## Three ways to fit

Decided (Robb, 2026-12-15): a program that loses nothing at 32 columns is changed in place; one that would lose
something on an 80-column screen keeps its original and gets a small copy (`games/small/`, `programs/small/`). A
third way, used by GREED, NIBBLE and INVADERS, is a size asked at the start, in place. Each stage prompt says which.
