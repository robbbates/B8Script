# Stage: Tiny BASIC fixes

Read `CLAUDE.md` first. Work on a new branch `tinybas-fix` and end with a pull request into `main`.

PR 88 rewrote `programs/TINYBAS` two ways in `experiments/tinybas-opt/` (TBSPEED and TBSIZE) and found bugs that all
three share. Its README lists them, and also the tricks that could flow back. Robb has decided as follows.

## 1. Fix in all three: TINYBAS, TBSPEED and TBSIZE

- **The memory limit.** It is 65024 now, past the heap limit of the Z80 builds and others. Make it **57088 (DF00h)**,
  which is at or below every generic build's heap limit. Put it on its own line near the top, in a word like `K`,
  with a note that starts with `!` (so `b8strip.py` keeps it). The note says the limit must sit below the machine's
  heap limit, and under CP/M below the BDOS, and tells a user with a smaller machine to lower it.
- **RND(0)** gives HOW?, as dividing by 0 does, with no division done.
- **A direct-mode GOSUB or RETURN** no longer leaves the running flag set with a stale current line.
- **`RUN n`** starts at line n, as `GOTO n` would: HOW? if there is no line n. `RUN` alone starts at the first line.
- **`STEP 0` stays as it is** (it loops for ever, as in Palo Alto Tiny BASIC).

Say each change in the program's header comment, where it lists the errors and statements.

## 2. Into TINYBAS only: make it checked-clean, and take the free savings

No change in output beyond part 1.

- **Checked-clean.** Dividing by 0 gives HOW? without dividing, and FOR with no variable stores into a spare cell, not
  address 0, as TBSPEED and TBSIZE do. TINYBAS must then run clean on a checked build.
- **The free savings** listed in PR 88's handoff and in the README's Tricks section: the messages 7 bytes apart, NEW's
  sentinel by the hex loader, the shorter clear loop, the one-compare line-number test, and NEXT with `^` with its
  rare unwinding loop moved into a word. Take each one that still fits TINYBAS's design. Skip one that would slow the
  statement loop.
- **No other speed or size work.** TINYBAS stays the balanced version. Its design (crunching, the character table)
  stays as it is.

## Testing

CLAUDE.md, rule 3, for a changed program:

- **`test_tinybas.py`:** the fixed TINYBAS is the oracle now. Add sessions for each fix in part 1: RND(0), direct-mode
  GOSUB and RETURN then a statement, `RUN n` with and without line n, and memory full at the new limit. TINYBAS,
  TBSPEED and TBSIZE (`.B8S` and `.TXT`) must all pass, unchecked and on a checked `ref.py`.
- **On the builds:** TINYBAS alone, on the Z80 and Windows builds (`gamecheck.py`, and `test_tinybas.py --z80`).
  TBSPEED and TBSIZE on the Z80 only, as before. Not the full suite: no interpreter changes.
- **Stack depths:** run `stackdepth.py TINYBAS` and update its row in `docs/benchmarks.md`.
- **Experiments README:** rerun `measure.py`, update the table, and note the fixes.
- **Sizes:** give TINYBAS's `.B8S` size before and after in the handoff, and how much each saving gave.

## Handoff

Follow CLAUDE.md rule 6.
