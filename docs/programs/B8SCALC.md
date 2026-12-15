# How B8SCALC works

[`programs/B8SCALC.TXT`](../../programs/B8SCALC.TXT) has the words; this is the view from above.

B8SCALC is a spreadsheet whose formulas are B8Script, run in place. A bad formula shows `ERR` with its error's letter,
and the rest of the sheet carries on. It needs a checked build, because that recovery runs through the error event
`[0`.

## The sheet

160 cells, A1 to H20, numbered row by row: A1 is 0, B1 is 1, H20 is 159. Each cell has:

- **a 32-byte text slot in t:** its length, up to 30 characters, and a `]` after them, so the formula at t+1 runs as
  code with the eval idiom `[X{]`;
- **a value in v;**
- **a state byte in s:** the kind (0 empty, 1 label, 2 value, 3 ERR), plus 4 when it changed in the last pass (the
  `*` mark), 8 when it must be drawn, and 16 when Ctrl-C stopped it. The 160 bytes after the state bytes hold each
  ERR cell's letter.

## Recalculation keeps its place in variables

This is the decision everything else rests on. p is the pass (11 asks for a recalculation, 10 means none is
running), i the next cell, c the cells changed in this pass. Editing a cell doesn't recalculate; it sets p to 11. The
main loop Y sees that and runs every cell in order with U, starting a new pass after H20 until a pass changes
nothing, at most 10. Because the place is in variables, **Y can be entered again from anywhere and carries on at cell
i.** That is what makes recovery possible.

## One formula, one guard

U pushes the address of t as a guard, runs the formula, and pops its result into a. Then `t-(:1)` checks the guard
is on top again:

- a formula that left **two values** leaves something else there, and `(:1)` duplicates it until the data stack is
  full: error S;
- a formula that took **too much** underflows: error s.

Either way the bad formula becomes an ordinary checked error. That one guard replaced a 70-byte counting loop.

## Recovery with `[0`

When an error happens, a checked build clears both stacks, pushes the place and the error's letter, and runs `[0`.
B8SCALC's `[0` looks at u, the cell whose formula is running (160 when none is):

- **below 160:** it stores the letter for the cell, makes it ERR worth 0, sets u back to 160, moves i to the next
  cell and **calls Y again**. The stacks were cleared, so nothing piles up however many cells fail;
- **160:** the error is B8SCALC's own. It prints the build's usual short report and lets the program end, so its
  own bugs are never hidden.

`[0` stays set after it runs, so the next bad formula is caught too.

## Ctrl-C in a formula

`[1 u@160<( 1d! 0:/ 0) 0]`: inside a formula it sets d and divides by zero on purpose, so the stop goes down the
error path, and `[0` records B instead of Z. Outside a formula its 0 ends B8SCALC, as Ctrl-C does anywhere. Y defines
`[1` again each time it starts: `[1` is switched off while it runs, and a handler that leaves through `[0` never
reaches the `]` that would switch it back on.

## A1 references

The columns are words, `[A0L]` to `[H7L]`. Each pushes its number and calls L. L drops A's own return address and
takes the one under it, which points into the formula just after the `A`. Digits there are the row; L reads them and
pushes the address past them as its own return, so `A12+` carries on at the `+`. With no digit, the row comes from
the stack, which is why `3A` and sheets saved row-first still work.

## Saving and loading

Save prints a line per cell (`B3 A1 A2+`), a line per column format (`#B 2`) and `END` with the sum of every byte
before it. Load first takes the whole paste into a 6 KB block with the tightest loop it can, since a serial line
holds only one character, then parses it and checks the sum. Spaces a terminal adds at the ends of copied lines are
ignored, and a cell never ends with a space, so the sum still holds.

## The skip cache

The faster builds remember where each skip ended, by the low 6 bits of its address. An edited formula could then be
skipped by its old brackets. So before each recalculation Y runs q: 64 empty `0()` skips, 3 bytes apart, which start
at every value of the low 6 bits and so replace every entry.
