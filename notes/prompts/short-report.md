# Stage: the short error report

Read `CLAUDE.md` first. End with a pull request into `main`. Robb's decision (2026-12-14), a language change he
approved: put it into the spec first, then `ref.py`, then the interpreters.

## The rule

Every checked build reports an error with at least: a new line (CR LF, as now, so it never lands mid-output), the
error letter, and the place as a **byte offset**: the failing character's distance from the first byte of the program
text, counted from 0, in unsigned decimal. For example `Z6535`. Nothing else. The place keeps today's meaning: for `U`
the call, for `N` the opener where the skip started. A line typed at a prompt is counted from that line's first byte.

A build with room may give the full report instead (today's three lines, with line and column). Which build gives
which:

| Report | Builds |
|---|---|
| Short | The small and base runners on the Z80, 8080 (generic and CP/M), 6502 (both layouts) and 6809 |
| Full | The fast tiers, the Z80 editors, every Windows build, C, `ref.py` and the web player |

The spec says the short form is the minimum, the full one is allowed, and each build's appendix in `implementing.md`
says which it gives. The error event `[0`, the end event `[2` and what follows an error don't change.

## Work

1. **The spec**, `docs/b8script.md`, "The error report": the rule above, both forms with an example of each.
2. **`ref.py`**: keeps the full report, and gains a way to give the short one (a flag), so the tests can compare the
   8-bit runners' reports byte for byte.
3. **The interpreters**: the short report in every build in the table's first row, removing what it no longer needs
   (counting lines, the stack dump, `R:`, the fixed text). Keep every saving; measure each build's size before and
   after. Don't change the full-report builds beyond what sharing code needs.
4. **`b8sloc.py NAME OFFSET`**, beside `b8strip.py`: prints the `.TXT` line and column (both from 1) of the
   character at that offset of `NAME.B8S`, using what `b8strip.py` knows of how each `.B8S` byte came from the
   `.TXT`. Test it on a few programs and error cases.
5. **Tests**: the ERRS checks compare each build with `ref.py` in the form that build gives.

## Also

- **LEDIT** (`programs/cpm/`): after Ctrl-C and a key that goes back to editing, show the `*` prompt again (Robb,
  2026-12-14). Test it in `test_cpm.py`, and follow CLAUDE.md rule 3 for the program.

## Tests

This changes interpreters: the full run in `B8Script-interpreters/testing/README.md`, every CPU, every game, the
layout and branch checks, and `run_c.py`.

## Docs

The spec; `implementing.md` (each appendix: which report); the interpreters README's sizes; the tutorial and any doc
that shows a report (show both forms, and how to find the place with `b8sloc.py`).

## Handoff

CLAUDE.md rule 6: each build's size before and after (`ANSI = 0` and `1`), and the 6502 base checked builds' sizes
called out: the next stage brings them under 2,048.
