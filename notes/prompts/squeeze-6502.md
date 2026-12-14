# Stage: the 6502 base checked builds under 2 KB

Read `CLAUDE.md` first. End with a pull request into `main`. Runs after the short error report has landed.

## The goal

Every 6502 base checked build fits 2,048 bytes: `b8s-6502.asm` (stack in pages 2-3) and `b8s-6502-zp.asm` (zero
page), `ANSI = 0` and `ANSI = 1`. The interpreters README has their sizes. Every other build must stay correct; any
that shrinks too is welcome.

## The rules

- **No slower.** Don't add cycles to `next`, the handlers, the skip and skip cache, or the print loops. Cold code
  (startup, the Ctrl-C path, event dispatch, the error report, rare cases) is fair game. If a saving costs speed
  anywhere, measure it with `bench.py` and leave it out unless Robb approves; list it in the handoff.
- The 6502 has been squeezed several times (the small builds most recently, PR 100: read its handoff for what was
  already taken). Look for what's left: shared tails, fall-throughs, a routine that two callers could share, a table
  instead of code, zero-page use, page-crossing layout.
- `chkbr6502.py` and `chktab6502.py` must pass; the assembler's own layout checks must hold.
- Keep the `\*` marks in the interpreters README's size tables current: a size over 2,048 has one, and one that
  comes under loses it (and the key's note on the 6502 goes once all four fit).
- The short report (PR 103) left them at 2,050 and 2,104 (pages 2-3) and 2,022 and 2,081 (zero page), `ANSI = 0`
  and `1`: 2 to 56 bytes over, the zero-page `ANSI = 0` one already under. PR 103's handoff lists what it took.
- If a build can't fit without slowing it, stop there, and lay out for Robb what's left: the bytes still over, the
  candidates with their cost in cycles, and a recommendation.

## Tests

The full 6502 run in `B8Script-interpreters/testing/README.md` (`run_6502.py`, every build, every game), the layout
and branch checks, and `gamecheck.py` on the 6502 builds.

## Handoff

CLAUDE.md rule 6: each saving, its bytes and where, the sizes before and after of every 6502 build, and what was
run.
