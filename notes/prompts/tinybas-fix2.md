# Stage: Tiny BASIC fixes, round 2

Read `CLAUDE.md` first. End with a pull request into `main`.

PR 89 fixed the first set of bugs that TINYBAS, TBSPEED and TBSIZE share, and found three more. Robb has decided as
follows. Part 2 goes into all three programs: `programs/TINYBAS` and `experiments/tinybas-opt/` TBSPEED and TBSIZE.

## 1. Stripped programs keep no comments

Robb: stripped versions shouldn't have comments. Today `b8strip.py` keeps any comment whose text starts with `!`. That
ends, everywhere:

- **`b8strip.py`** drops every comment, `!` or not. Update its docstring, and `b8pretty.py` where it treats `!`
  comments specially.
- **Re-strip** every `.B8S` that kept a note: `programs/TINYBAS` (K and the memory limit), TBSPEED and TBSIZE (the
  same two), and `games/CHESS` (`"! Main program";`). In each `.TXT` the note stays as an ordinary comment. The
  memory limit's carries the full explanation: keep it below the heap limit, below the BDOS under CP/M, and lower it
  on a smaller machine. The experiments README says the same.
- **`test_chess.py`** splits CHESS at `"! Main program";` to add its test words. Find the split another way that
  holds when CHESS changes, for example the end of the last word definition.
- **Docs:** `docs/style.md` says instead that a stripped program keeps no comments: every note lives in the `.TXT`.
  Remove the `!` note from `docs/idioms.md` ("Keep a note in a stripped program") and the
  testing README's `b8strip.py` row.

## 2. Fix the three bugs PR 89 found

- **`GOTO 32767`**, and GOSUB, `IF … THEN 32767` and `RUN 32767`, find the end-of-program sentinel and run on past it.
  A jump to line 32767 gives HOW?, as a jump to any missing line does.
- **The stale line through FOR.** `FOR I=1 TO 3:GOTO 100` typed at the prompt, with `100 NEXT I`, sends NEXT back
  into the typed line with the running flag set. Empty the FOR stack at every prompt, as the GOSUB stack already is.
  A `NEXT` typed after a program stops then gives HOW?. Update the `for` session in `test_tinybas.py` to match.
- **Ctrl-B can't stop a loop that never ends a line**, such as `10 GOTO 10`. Check for Break on GOTO too (and so on
  GOSUB, THEN and RUN, if they share the code), using the same 1-in-16 counter as the line end, so BREAK can stop any
  loop.

In TBSPEED, keep the cost out of the statement loop where you can. In TBSIZE, take the fewest bytes.

## Testing

CLAUDE.md, rule 3, for a changed program:

- **`test_tinybas.py`:** add sessions for each fix in part 2. Break needs a typed Ctrl-B during a `10 GOTO 10` run, as
  the existing Break session does for a line-ending loop. TINYBAS is the oracle. All three versions (`.B8S` and
  `.TXT`) must pass, unchecked and on a checked `ref.py`.
- **On the builds:** TINYBAS on the Z80 and Windows builds (`gamecheck.py TINYBAS`, and `test_tinybas.py --z80`).
  TBSPEED and TBSIZE on the Z80 only. No full suite.
- **CHESS:** its `.B8S` changes only by the dropped comment. Run `test_chess.py` and `gamecheck.py CHESS` on the
  Z80 and Windows builds; `b8strip.py --same` shows the code is otherwise unchanged.
- **`stackdepth.py TINYBAS`**, and update its row in `docs/benchmarks.md` if it changes.
- **Experiments README:** rerun `measure.py` and update the table and the notes on the fixes.
- **Rebuild the web player last** (`python3 web/build.py`, then `--check`), after the final edit to `TINYBAS.TXT`,
  because the player embeds the `.TXT`.
- **Sizes:** give each program's `.B8S` size before and after in the handoff.

## Handoff

Follow CLAUDE.md rule 6.
