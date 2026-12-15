# Stage: CHESS thinks on your time

Read `CLAUDE.md` first, then `docs/new-program.md` (most of its checklist applies to a reworked game), and
CHESS's own notes at the top of `games/CHESS.TXT`. Start only after the `n?` stage (`wait-rest.md`) has landed,
since this work leans on how `n?` behaves. End with a pull request into `main`.

## The idea (decided, Robb 2026-12-15)

REVERSI thinks while you choose your move, but it does that with a search rewritten as frames on the heap, one tick
per idle call. CHESS doesn't do it that way. Its recursive search N stays exactly as it is, and it gets interrupted
by a key instead:

- **The predicted reply.** When the computer picks its move, its search already holds its best line, and that line
  includes the reply it expects from you. Keep that move (the child's best at the root's best move).
- **Pondering.** While you type your move, the computer plays your predicted reply on a copy of the position, as far
  as needed, and searches its own answer to it with iterative deepening: depth 1, 2, 3 and on, past the level's
  own depth. It keeps the best move of the last depth it finished.
- **A key interrupts it.** Every few hundred nodes N polls the keyboard with a short timed wait. If a key came, it
  keeps the key in a variable and sets a flag, and every level of N returns at once (treat the flag as a cut-off).
  An unfinished depth is thrown away. The poll costs N about 1% when it isn't pondering, and must cost nothing
  that changes the moves it plays.
- **Input.** `5~?` becomes a small key loop: echo, Backspace, Return, the same five characters at most. Between
  keys it runs the pondering, and it takes any key the search kept first. No events, so it works on unchecked
  builds too. It must feel exactly like typing a move today.
- **A ponder hit.** If your move is the predicted one and the pondering finished at least the level's depth, the
  computer plays its answer at once. Otherwise it searches as it does now.
- **Show it, as REVERSI does:** a line in the notes, "Thinking: depth n", then "Ready." once the pondering has
  gone as deep as it is allowed to, with the cursor going back to the move prompt.

## Before writing code

Post a short design to Robb, and wait for his OK:

- where the predicted reply is kept;
- how deep pondering may go;
- the poll interval, in nodes;
- the keyboard loop;
- anything that would change what CHESS plays now.

## Rules

- Speed comes before size in CHESS (Robb): never slow the normal search for the sake of pondering.
- The moves CHESS plays at each level with no pondering must be the same as now. The tests prove it.
- `CHESS.TXT` (17.7 KB) is close to `ref.py`'s room. Tighten comments if needed rather than drop any; say what you
  trimmed.

## Tests

CLAUDE.md, rule 3, for CHESS alone:

- its scripted tests in `test_chess.py` and `test_games.py`, and `perft` as it stands;
- new tests: a ponder hit plays at once, a ponder miss searches as now, a key interrupts the search without being
  lost, and Backspace and Return in the new input loop;
- `gamecheck.py` on the Z80 and Windows builds;
- `stackdepth.py CHESS`, with its row in `docs/benchmarks.md`.

## Handoff

CLAUDE.md, rule 6, with the size before and after, the speed of the normal search before and after, and **a
walk-through for Robb**: how the predicted reply is found, how a key unwinds the search, and how a hit is used.
Model: Opus, high.
