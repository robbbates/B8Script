# Stage: B8SCALC, reworked with events and released

Read `CLAUDE.md` first, then `docs/new-program.md`. Its whole checklist applies, because B8SCALC is leaving
`experiments/` and becoming a real program in `programs/`. End with a pull request into `main`.

## Why

B8SCALC is a spreadsheet whose formulas are B8Script (`experiments/b8scalc/`, 6,952 bytes stripped). It was kept as
an experiment for two reasons. It was too big, and it was fragile: a formula that takes more off the stack than it
pushes (`+` alone, `;`) eats the guard values under it. That stops a checked build and can crash an unchecked one.
Events now exist (spec, "Events"; `[0` is the error event), so a bad formula can be caught instead.

## Before writing code

Read B8SCALC's `.TXT` and its tests (`test_b8scalc.py`), and the spec's sections "Errors and checked builds",
"Events" and "Memory, heap and machine code". Then post a short plan to Robb with the open questions below, each
with its options and a line starting "Recommendation:", and wait for his OK.

## What changes

- **A bad formula shows `ERR`, and the sheet carries on.** Formulas run while a variable says "a formula is
  running", holding the cell's number. `[0` gets `( addr code -- )` with both stacks already cleared. If a formula
  was running, it marks that cell `ERR` and calls back into the recalculation at the next cell; the stacks are
  clean, so any state the recalculation needs must be in variables. If no formula was running, the error is in
  B8SCALC itself: `[0` must not hide it. Let the program end, so the report shows. `[0` stays set after it runs
  (spec), so the next bad formula is caught as well. Every error but `B` comes through `[0`: `s`, `S`, `r`, `R`,
  `Z`, `U`, `O`, `N`, `Q`, `W`, `X`, `H`.
- **It needs a checked build, and says so.** Unchecked builds never run `[0`. At startup, read bit 0 of the
  version-and-flags cell (`0_2+@1&`) *before the first allocation*, since that can overwrite the cell (or keep it
  with `4_`). On an unchecked build, print one line saying B8SCALC needs a checked build, and end.
- **Measure what the guards are still worth.** Today each formula runs with two guard values under it plus a count.
  Find out how much of that `[0` makes unnecessary. If formulas run with nothing of B8SCALC's on the data stack, an
  underflow stops with `s` and `[0` catches it. A formula that leaves no value or two values still needs a check.
  Keep only what is needed, and report the bytes saved.
- **`/;` for new lines.** The help still uses `/M/J`.
- **Smaller if you can.** Its size was one reason it stayed an experiment. Take what's free; don't drop features
  without asking. Report the size before and after.
- **Released:** the files move to `programs/` (`git mv`). The row moves from `experiments/README.md` to
  `programs/README.md`, the `experiments/b8scalc/` folder goes, and `test_b8scalc.py` and `b8sloc.py` follow the
  move. Add it to the web player if it works there, and say whether loading by paste works in the web player.

## Also in this stage: LEDIT

`programs/cpm/LEDIT`: in insert mode, after a Ctrl-C that is cancelled, show the line number prompt again, as the
command prompt shows `*` again (PR 103 did that part). Test it with `test_cpm.py`.

## Open questions for the plan

1. **Cell references as `A1`, not `1A`.** Robb would like the usual spreadsheet form, though he isn't set on it.
   `1A` works today because column A is a word ( row -- value ), so it is plain postfix and costs nothing. The save
   format already names cells letter first (`B3 1A 2A+`). Ways to get `A1`:
   - Store the text as typed, and before running a formula, copy it into a buffer with each A to H plus its digits
     turned into digits plus the letter. One routine, one direction, nothing changes on screen, but it costs time
     on every formula in every pass.
   - Turn it around when the cell is stored, and back when it is shown, edited or saved. Nothing extra at run time,
     but two routines.
   - Some other way you find.

   Give each one's cost in bytes and in recalculation time. Also cover the edge cases: `A12`, a letter A to H with
   no digits after it, a digit in a string. Robb decides.
2. **The help:** two pages of text are a large share of the bytes. Keep them as they are, shorten them, or keep one
   page in the program and the rest in `programs/README.md`?
3. **ERR's detail:** show only `ERR`, or the error's letter too (`ERR Z`), at a few bytes' cost?
4. Anything else the rework turns up.

## Tests

CLAUDE.md, rule 3, for B8SCALC and LEDIT alone. Run `test_b8scalc.py`, with new tests for:

- an `ERR` from each kind of bad formula (at least `s`, `Z`, `U`, and a formula that leaves two values);
- the sheet still working after an `ERR`, with the next bad formula caught too;
- the unchecked build's message (`ref.py`'s unchecked mode).

Run `gamecheck.py` on the Z80 and Windows builds for B8SCALC, and `stackdepth.py B8SCALC` with its row in
`docs/benchmarks.md`. Run `test_web.py` if it goes in the web player.

## Handoff

CLAUDE.md, rule 6, with the sizes before and after, and **a walk-through for Robb**: how the recalculation, the
`[0` recovery and the save/load work, and the tricks in it.
