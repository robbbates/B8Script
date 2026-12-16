# Stage: BRKOUT28 clears, SNAKE and DUEL at 32 or 64, `,` and `.` keys, the INVADERS tweet retired

Read `CLAUDE.md`, `docs/new-program.md` and `notes/prompts/fit32-common.md` first (its proof, tests and docs apply to
each changed program). End with a pull request into `main`. Plain code, every trick explained in the `.TXT`. Each
tweet stays within 280 characters of `.B8S`; cut text before game.

## 1. BRKOUT28 can never be cleared

Robb, 2026-12-16: a perfect game leaves a checkerboard of bricks. The ball always steps ±1 in x and ±1 in y, so x + y
keeps its parity for the whole game (a bounce off a wall, a brick or the paddle only flips a sign): the ball can only
ever reach the cells of one colour of a checkerboard. Rework it so every brick can be reached, keeping it a fair
breakout that fits 32 columns. The fix, in Robb's order (2026-12-16):

1. **Preferred, as in the real game:** the paddle's outer ends send the ball two columns across a step (d = ±2),
   its inner part one (d = ±1). A step of 2 across and 1 up changes x + y by an odd amount, so the ball changes
   colour. Mind the walls: a ball two columns from a wall must still bounce cleanly and never pass into it.
2. **If that can't fit in 280:** Robb's own fix: at a bounce off the right wall, the ball moves straight up or down
   for that one step (x unchanged, y moves), then carries on reflected. x + y changes by 1, so the ball swaps colour
   at every right-wall bounce.

Say which you used, and if it is the second, how many bytes short the first was. The key change in 4 frees bytes
toward the first.

Prove it: in the `.TXT` explain why every brick is now reachable, and add a scripted test (or a model checked against
`ref.py`) that clears the whole wall or shows each cell is reachable. Say in the handoff which way you chose and why.

## 2. SNAKE and DUEL: a field 32 or 64 wide

Robb, 2026-12-16: if they can fit, a choice at the start between a field 32 wide (as now) and 64 wide (as before
PR 134), with the field's width (and its size, where the code needs it) held in variables rather than written into
the code as constants. Each line the game prints at 32 must still fit 32 columns. If one of them can't fit the
choice in 280, leave it at 32 and say how many bytes short it was.

## 3. The INVADERS tweet is retired

Robb, 2026-12-16: it doesn't play well. Delete `games/tweet280/INVADERS.TXT` and `.B8S` and every mention: tweets.md
(its section, its table row, the counts, tricks that name it), the READMEs and their counts, `docs/idioms.md` (where
it is an example, name another program or drop the example), `docs/benchmarks.md`, the web player's pad and menu,
the tests, `experiments/small-screens/` (its row, the Counts, `screen.py` if it names it). `grep -rn INVADERS` must
find nothing outside git history. A full-size Invaders game comes later in its own stage; don't start it.

## 4. `,` and `.` for left and right, where they help

Robb, 2026-12-16: `,` (44) and `.` (46) are the left and right keys of a game that only moves left and right, but
only where they don't break a trick built on the old keys (j and l centred on 107 for -1 and +1 shared with i and
k, say) and where they save space (`45-` is a digit shorter than `107-`). Otherwise the game keeps its keys.

- Look at **BRKOUT28** and **SKI** (j and l) and **BREAKOUT** (a and d; space and q stay). Change each one that
  passes that test, with its help, tweets.md, the READMEs, idioms.md where it quotes them, the web player's pads and
  the tests. For each, give the size before and after, or why it kept its keys.
- Write the rule into `docs/new-program.md` (and `docs/style.md` if it has a section on keys): `,` and `.` for a
  game that only moves left and right, where they save space and break no trick; i j k l for four ways, as now.

## Handoff

CLAUDE.md, rule 6: per program, what changed, the size before and after, its widest column and rows, and what to try;
BRKOUT28's chosen fix and its proof. Then a plain line on whether the pull request is ready to merge.
Model: Opus, medium.
