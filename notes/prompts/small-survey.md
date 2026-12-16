# Stage: the small-screen survey measured again

Read `CLAUDE.md` first, then `experiments/small-screens/README.md`. End with a pull request into `main`. No program
changes in this stage: it measures and records.

## Why

The survey was made on 2026-12-12. Since then six programs are new (INVADERS, CHOMP, WORDY, EVENTS, FORM, B8SCALC),
several changed (CHESS's framed board, REVERSI's "Thinking", PIG's labels, BRKOUT28, SIMON, the restart keys of PR
130, HOPPER, HURKLE), and TRON, MORRIS, LIGHTR14 and LIGHTK are gone. Robb is deciding which programs to fit to 32
columns before 1.0, from these numbers.

## The job

1. Run `experiments/small-screens/survey.py` on every program (about 10 minutes). Add key scripts for the new
   programs where the six shared ones don't reach their screens, in `screen.py`, the same way as the others.
2. Rewrite the README's tables from the results: width, rows, fits 40, fits 32, what is wide, the proposed fix, the
   ease (none, easy, moderate, hard), the C64 characters. Drop the retired programs. Keep the proposed fixes that still
   hold; give the new programs theirs.
3. Regenerate `snapshots.txt` (`snapshot.py`) for every program wider than 32 that draws a screen.
4. Under "Decisions so far", add Robb's decisions of 2026-12-15, at exactly this scope:
   - Fitting to 32 is part of 1.0 for the easy programs, plus GREED, QUBIC and NIBBLE; the other moderate ones and
     IDOL come after 1.0.
   - BLACKJCK: the computer's ("Me") hand goes on the next line; a line with many small cards may wrap, and that's
     fine.
   - MAZE: 31 wide and 23 tall, with "Out in n keys" on the line right under the maze.
   - REVERSI and CHESS: the extra gap after the row numbers on the left removed; help and messages under the board.
   - GREED: a choice of screen size; its text squeezed to the left.
   - QUBIC: the layers stacked down the screen from the top left, "Layer n" to the right of each, a blank line
     between, each layer 4 columns further right than the one above (a 3D look, about 23 rows); help at the top
     right, the entry to the right of the layers. If that costs much more code than a plain vertical stack, a plain
     stack (Robb left it to the coordinator).
   - NIBBLE: a choice of 2 columns a cell or 1, with the text under the maze, the layout worked out from the cell
     width (the maze is already stored one byte a cell).
   - GREED's and NIBBLE's size is a question at the start, like NIBBLE's speed choice.
   - MINES: a 15 × 16 field (15 columns, 16 rows), keeping the spaces between cells and the box, but no space
     between each side wall and the outermost cells: 31 wide. It plays much the same.
5. The Counts table, at 40 and at 32.

## Handoff

CLAUDE.md, rule 6, and in the PR body: the full table of every program (width, fits 40, fits 32, ease) so the
coordinator can lay out the fitting stages. Then a plain line on whether the pull request is ready to merge.
Model: Sonnet, medium.
