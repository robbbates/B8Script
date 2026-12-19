# Stage: FORT, a micro fort trial with objects

Read `CLAUDE.md`, `docs/new-program.md`, and the Objects idiom in `docs/idioms.md` (with `experiments/objects/`).
Build FORT (a working name) in `experiments/fort/`: a trial, not a game in `games/` yet. Robb (2026-12-19) wants to
see whether a tiny Dwarf Fortress-like game fits B8Script before deciding to build one. **The trial's main result is
its numbers**: bytes, time, and what the full game would cost.

## The idea

The player never steers a dwarf. They mark rock to dig; each creature decides for itself what to do each tick, from
its needs and the jobs open. Simple rules on a few kinds of thing should collide into stories no one wrote. This
trial has two kinds:

- **Dwarves** (3): a hunger counter that rises each tick. Hungry: walk to the nearest food and eat one unit. Not
  hungry: walk to the nearest marked rock and dig it (a few ticks), and it becomes floor. A dwarf that stays starving
  too long dies.
- **Rats** (2 at the start): walk to the nearest food and eat it. A rat that eats may breed (a small chance); a dwarf
  next to a rat may squash it. So dwarves go hungry when rats get there first, and rats boom when food is left lying.

Food: a few piles at the start, and a few mushroom cells that grow back a unit slowly, so the fort can run
indefinitely.

## Settled (Robb, 2026-12-19)

- **The Objects kit** (`G`, `P`): dwarf and rat are two kinds, each with its own methods (at least: act each tick,
  draw). Adding a third kind should need no edit to an existing word; say in the PR whether that held.
- **80 × 24**: a map of about 64 × 20, with a status line (tick, food, dwarves, rats). Make the map width one number
  in the source, so the trial can also be measured at 32 wide.
- **Real time**, with steady frames (idioms.md), and Space to pause. Keyboard only.
- **Pathfinding by distance maps**, not a search per creature: one map per goal (food; marked rock), each cell holding
  its steps to the nearest goal of that kind, one byte a cell on the heap. A creature steps to its lowest neighbour.
  Rebuild a map only when its goals or the walls change (food eaten or grown, rock dug or marked), not every tick.
  Dwarves and rats share the food map.
- The rest of the design (keys for the cursor and marking, characters on screen, the numbers for hunger, breeding
  and growth, the start layout) is the stage's to choose: choose it plainly and list it at the top of `FORT.TXT`.

## Code

Plain and explained, so Robb can follow every word: list the words, variables, properties and messages at the top
(the idiom's "name the numbers in comments"). Size matters less than clarity here; this is a measurement.

## Measure and report

In `experiments/fort/README.md` and the PR:

- the size of `FORT.B8S`, and how much of it each part takes (kit, map rebuild, dwarf, rat, screen, input);
- on the Z80 at 4 MHz (cycle counts from the test builds): the cost of one tick per dwarf and per rat, a map
  rebuild at 64 and at 32 wide, and so how many creatures fit in a steady frame;
- the heap used (maps, objects), at both widths;
- what the fuller game would likely cost, from those numbers: sleep and beds, a stockpile and hauling, a workshop, a
  threat (raids or water). An estimate, marked as one;
- whether the Objects kit earned its place here, and anything in B8Script that got in the way.

## Tests

`experiments/fort/test_fort.py`, on `ref.py` with a fixed seed: a hungry dwarf reaches food and eats; a marked rock
gets dug and the food map sees the new floor; rats eat; a rat gets squashed; a dwarf starves when the food is gone.
Then `gamecheck.py` on the Z80 and Windows builds for FORT alone. Peak stack depths (`stackdepth.py`) in the README.
No interpreter changes, so no full run (`CLAUDE.md`, rule 3).

The pull request also gives a walk-through of how FORT works (Robb reads it to understand the program), what was
run, and anything left open.
