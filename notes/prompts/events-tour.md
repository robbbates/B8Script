# Stage: EVENTS, a tour of the four events

Read `CLAUDE.md` first, then `docs/new-program.md`: its whole checklist applies. End with a pull request into
`main`.

## The program

`programs/EVENTS`: a short guided tour that shows each event at work, one screen at a time, for someone learning
B8Script. It is written as much to be read as to be run, so its `.TXT` is a tutorial: every event's routine is
explained where it is defined. Read the spec's "Events", "The break key" and "Errors and checked builds" first, and
the uses already in the corpus (`[3` in the Random kit's K, `[1` in TINYBAS, IDOL and LEDIT, `[2` showing the
cursor).

Each stop of the tour says what the event is, then lets the player try it:

1. **`[3` idle:** a counter that runs while the program waits for a key, with nothing else going on. It shows the
   wait is busy.
2. **`[1` break:** press Ctrl-C and the program asks "Continue? (y/n)". y returns its flag and carries on, n ends.
   Show that two quick Ctrl-Cs always stop it.
3. **`[0` error:** run a few deliberate mistakes (divide by zero, a stack underflow, an undefined word). Show each
   error's letter and the place it pushed, then recover by calling back into the tour, as the spec describes. Read
   the checked flag (`0_2+@1&`, before the first allocation) first. On an unchecked build, say that `[0` never runs
   there, and skip this stop rather than run the mistakes.
4. **`[2` end:** a goodbye that prints however the program ends: the end of the tour, a "no" at Ctrl-C, or an error.
   It also shows the cursor again if the tour hid it.

Keep it short and plain: about one screen per stop, within 80 × 24, and within 40 columns if that costs nothing.
The name is `EVENTS` (it is not taken).

## Before writing code

Post a short design to Robb (the screens, the keys, and how `[0` recovers) and wait for his OK.

## Tests

CLAUDE.md, rule 3, for EVENTS alone. Run `ref.py`, both checked and unchecked, with scripted tests in
`test_programs.py`: each stop, Ctrl-C answered y and n, and the error stop on a checked build and skipped on an
unchecked one. Ctrl-C has to be sent by the test harness as the keyboard, not as redirected input (spec, "The break
key"): see how LEDIT's tests in `test_cpm.py` or the events trial (`experiments/events/`) do it. Then run
`gamecheck.py` on the Z80 and Windows builds for EVENTS, and `stackdepth.py EVENTS` with its row in
`docs/benchmarks.md`. Add a row to `programs/README.md`, add the program to the web player (check that Ctrl-C reaches
it there), and run `test_web.py`.

## Handoff

CLAUDE.md, rule 6, with **a walk-through for Robb** of each event's routine.
