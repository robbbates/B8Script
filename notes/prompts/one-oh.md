# Stage: the interpreters for 1.0

Read `CLAUDE.md` first. End with a pull request into `main`. Every part below touches every interpreter, so they are
one stage with one full run. The decisions are Robb's (2026-12-14), listed under "Decided, not built" in
`notes/ROADMAP.md`; put each into the spec, `docs/b8script.md`, as it is built, and take it out of that list.

## 1. The version-and-flags cell

At the start of every run, beside the heap limit (the first heap cell), every build writes a second cell: `0_2+@`
reads it, and the heap top doesn't move. `4_` keeps both cells, as `2_` keeps the limit.

| Bits | Field | Values |
|---|---|---|
| 8–15 | Version | A count from 0; 1.0 is 0. The docs keep the table of numbers |
| 4–7 | CPU | 1 Z80, 2 8080, 3 6502, 4 6809, 5 x86, 6 C host; $F means the ID is in the next heap cell, `0_4+@` (written only then; no build uses it yet) |
| 1–3 | Sub ID, per CPU | Z80 and 8080: 0 generic, 1 CP/M. x86: 0 generic, 1 Windows. The others: 0 |
| 0 | Checked | 1 in a checked build |

- The spec: the cell, its fields, the rule that a program checks "version at least n", and "1.x only adds" (new
  meanings only for characters the spec calls unsafe now). The table of version numbers goes in the spec too, with one
  row: 0, 1.0.
- `ref.py` and the web player (`web/build.py`, then rebuild) write it too. `ref.py`'s CPU is 0 unless a test asks for
  one; say in the handoff what you chose.
- Every interpreter: Z80, 8080 (generic and CP/M), 6502 (both stack layouts), 6809, Windows, C. Every tier, checked
  and unchecked, and the editor builds.

## 2. The break-off cell goes

`[1` handles the break key. Remove the cell from every build, the spec, `implementing.md`'s appendices, `ref.py`, the
web player and any test. Keep the wait for a second Ctrl-C that `[1` uses. No program uses the cell.

## 3. Fresh heap memory is undefined

One sentence in the spec's Heap paragraph: memory past the program and the two system cells holds anything at the
start; a program clears what it reads. (RPS's fix is the corpus stage's, not this one's.)

## 4. The events' guard band

Starting a body pushes three return entries before the next stack check (`implementing.md`, "Two things the events
change elsewhere"). Check every checked build: a full return stack plus three entries must stay inside the guard band
and be caught as `R` at the next check. Add a test that fills the return stack and sets off each event. Fix any build
that fails.

## 5. The 6502 small checked builds fit 2,048 bytes

Every 6502 small checked build, `ANSI = 0` and `ANSI = 1`, both stack layouts, must fit 2,048 bytes after parts 1 and
2 (today 2,039, 2,045, 2,082 and 2,093). Find the bytes without slowing them: say what each saving is. If they
can't fit without slowing them, stop that part, leave the speed as it is, and lay it out in the handoff (the fallback
is naming them as an exception). Every other checked small and base build must still fit 2,048 bytes (the 6502 base
builds excepted), and say in the handoff if a Windows file crosses a 512-byte step.

## Tests

The full run in `B8Script-interpreters/testing/README.md`: every CPU, every game, and the layout and branch checks,
plus `run_c.py`. Add a test of the new cell on every build (its value, checked and unchecked) and the guard-band test.

## Docs

The spec (as above), `implementing.md` (each appendix: the cell, no break-off cell), the interpreters README's sizes,
`docs/idioms.md` (reading the cell: `0_2+@256/%` for the version, `240&16/` for the CPU, `14&2/` for the sub ID, `1&`
for checked; check the arithmetic against the spec's `/`), and the README's 2K exceptions if they change.

## Handoff

CLAUDE.md rule 6: the bytes each part cost on each build, the savings found on the 6502, what was run, and anything in
the spec found unclear.
