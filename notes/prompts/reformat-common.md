# The `.TXT` reformat: what both stages share

Each reformat stage's prompt names its files and points here. Read `CLAUDE.md`, `docs/style.md` (the target
layout; it is a draft, so where a program shows a rule is wrong or missing, say so in the handoff rather than
bending the program) and `docs/new-program.md` first. End with a pull request into `main`.

## The goal

Robb, 2026-12-13: every `.TXT` laid out for reading, in the style guide's layout: indentation that shows the
nesting, one construct per line where that helps (a case ladder or an else-if one item per line, `)(` at the end of
the line), each word opened by its stack effect and a line on what it does, a Variables block, sections, and
comments added where a reader would trip, saying why rather than what. "If you don't understand the code, you don't
own it": after this, someone new should be able to follow each program from its `.TXT` alone (with its overview in
`docs/programs/`, where there is one).

## The one test

**Every `.B8S` comes out byte for byte the same.** Run `B8Script-interpreters/testing/b8strip.py --same` on every
file you touch; a reformat that changes the stripped code is wrong. Nothing else needs running for a file that
passes, with these exceptions, whose `.TXT` must still fit where it is run whole:

- **CHESS.TXT must not grow** (`ref.py` leaves about 690 bytes for move lists; depth 5 needs 562). Run
  `test_chess.py`. Reformat by moving and rewording, not adding.
- **SUPERTRK.TXT** ran a checked `ref.py` out of heap at 20,194 bytes: keep it under 19,900 and run its tests on a
  checked `ref.py`.
- **TINYBAS.TXT**: run `test_tinybas.py` (a checked `ref.py`).
- **B8SCALC.TXT**: run `test_b8scalc.py` (the `.TXT` must fit a real build's room).

For these four, give the size before and after. `web/build.py` (it carries the `.TXT` files), then
`web/build.py --check`.

## Order

Comments first stay true: if a comment is wrong about the code, fix the comment and list it in the handoff. Don't
change code, even a byte the strip would keep; if you see a bug, list it instead.

## Handoff

CLAUDE.md, rule 6: the files done, the four sizes, any comment that was wrong, any style rule you'd change, any bug
seen. Then a plain line on whether the pull request is ready to merge.
