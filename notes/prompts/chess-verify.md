# Stage: verify CHESS after its pondering and speed work

Read `CLAUDE.md` first. The CHESS pondering stage (`chess-ponder.md`, on Fable) ran only the quick tests it needed
while it worked, to save its usage, and left the long ones for this stage (Robb, 2026-12-15). Its pull request lists
what it ran, what it left, and which of its speed tweaks change the moves. Start from that pull request's branch, and
push your results and any fixes onto it (don't open a new pull request), unless Robb has already merged it: then open
your own into `main`.

## What to run

Everything the CHESS stage left, at least:

- **Legality:**
  - `perft` at full depth, with the same counts as before: 20, 400, 8,902 from the start, and the deeper counts the
    test has;
  - a long run of random games, checking every move is legal, on `ref.py`.
- **Strength:** a match of the new CHESS against the old (from `main` before the CHESS stage) at each level, with
  pondering off for both. Play enough games, both colours, that a real difference would show. The prompt's rule is
  that the new must win at least as many as it loses. Report wins, draws and losses at each level. If the CHESS stage
  says no tweak changes the moves, prove that instead: the same moves at every level over many positions.
- **Pondering:**
  - a ponder hit plays at once;
  - a miss searches as before;
  - a key during pondering is never lost;
  - Backspace and Return work in the input loop.
  Check these at length, beyond the scripted cases.
- **Speed:** the normal search's speed before and after, by the benchmarks' method, so the claimed gains are measured
  once more, independently. Update `docs/benchmarks.md` if CHESS's numbers there change.
- **Builds:** `gamecheck.py` for CHESS on every Z80 and Windows build.
- **Stacks:** `stackdepth.py CHESS`, with its row in `docs/benchmarks.md`.

## If something fails

Fix it if the fix is plain, and explain it. If the fix would undo a speed tweak or change how pondering works, stop
and put it to Robb first, with what failed and the options.

## Handoff

CLAUDE.md, rule 6, with every result: the numbers, not just "passed". Then a plain line on whether the CHESS
pull request is ready to merge.
Model: Opus, high.
