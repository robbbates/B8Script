# Stage: REVERSI thinks on the player's time

Read `CLAUDE.md` first, then `docs/new-program.md` (most of its checklist applies to a reworked game). End with a
pull request into `main`.

## The idea

`games/REVERSI` plays from a heuristic: corners first, stay off the cells next to an empty corner, like the edges,
otherwise flip the most discs. It looks at one move only. The idle event `[3` runs again and again while `0?`
waits for a key (spec, "Events"), which is most of a game, since the player spends most of it thinking. Use that
time for a real search, so the computer plays stronger without making the player wait longer.

## The hard part: a search in slices

`[3` must return quickly every time, or the keys feel slow. A single slice should finish in well under a tenth of a
second on a 4 MHz Z80. So the search has to stop and resume, keeping its state in variables and the heap rather
than on the return stack. Some ways to do it:

- **Guess the reply.** While the player thinks, work through the player's legal moves one slice at a time. For each
  one, find and store the computer's best answer, with a search a few moves deep. When the player moves, the answer
  is often already waiting.
- **Iterative deepening:** a search one move deep, then two, then three, each finished in slices, keeping the best
  move found so far.
- **An explicit stack of positions in the heap**, so a depth-first search can stop after any node.

Choose by what is simplest to make correct, and explain the choice. Moving the cursor doesn't change the board, so
pondering carries on across the w a s d presses.

## Before writing code

Post a short design to Robb with the open questions below, each with its options and a line starting
"Recommendation:", and wait for his OK.

## Open questions for the design

1. **When the player moves before the search is done:** play the best move found so far, finish the search on the
   computer's own time, or a mix (a short time limit)?
2. **Strength:** one stronger computer only, or a level choice at the start (the old heuristic as level 1)?
3. **On a fast machine** (the web player, Windows), the search finishes almost at once. Should it then go deeper,
   up to a cap, so it is stronger there? Is it all right for its strength to depend on the machine?
4. **What it evaluates:** the current heuristic as the score at the leaves, or something better (mobility, stable
   discs), if it fits.

## Rules

- The game must stay as it plays now in every way but strength: the same keys, the same screen and the same rules.
- `[3` already stirs the random state in the Random kit (`docs/idioms.md`). Keep that, inside the new routine.
- Unchecked builds have `[3` too, so pondering works on every build.
- Watch the stacks: 64 entries of each is all a build is sure to have.

## Tests

CLAUDE.md, rule 3, for REVERSI alone: `ref.py` and its scripted tests in `test_games.py`. Scripted keys arrive at
once, so give a test that needs pondering some idle time first, and say how. Add a test that the computer never
plays an illegal move over many random games, and one that shows the new computer beating the old heuristic over a
few dozen games. Then run `gamecheck.py` on the Z80 and Windows builds for REVERSI, and `stackdepth.py REVERSI`
with its row in `docs/benchmarks.md`. Update REVERSI's row in `games/README.md` and its `.TXT` notes.

## Handoff

CLAUDE.md, rule 6, with the size before and after and the strength results. Include **a walk-through for Robb**: how
the search is cut into slices, where its state lives between them, and how it chooses a move.
