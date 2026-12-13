# Stage: events, a trial

Read `CLAUDE.md` first. End with a pull request into `main`.

Robb wants to see what events would do to B8Script **before committing to anything**. This is an experiment: build
them in copies, measure, try them in programs, and report. **Nothing in `docs/b8script.md`,
`B8Script-interpreters/z80/`, `6502/` or any other interpreter, `ref.py`, the web player or the programs changes.**
Everything new goes in `experiments/events/`.

## The design (decided for the trial)

`[` followed by a digit gives a routine to a numbered event; today `[` + digit is an error. `[n]`, empty, clears it.

| Event | Fires | Gets | When its `]` is reached |
|---|---|---|---|
| `[0` error | A checked build detects an error. The stacks are cleared, then the place and the code pushed | `( addr code -- )`, the code on top | The program ends (running `[2`). To recover, the handler calls back into the program, whose stacks are now clean |
| `[1` break | Ctrl-C, at the break poll | nothing; leaves a flag `( -- f )` | f = 0: the program ends (running `[2`); otherwise it carries on where it was. Two quick Ctrl-C presses still stop it |
| `[2` end | **Every ending**: the end of the text, `\` at the top level, a stop by Ctrl-C, a stop by an error | nothing | The program ends |
| `[3` idle | Repeatedly while `0?` waits with no key. **Only `0?`**: not `n?` (real-time games time frames with it) and not `n~?` | nothing | Goes back to waiting |
| `[4`–`[9` | Reserved: machine-specific (timers, interrupts) | | |

Rules:

- **Safe moments only.** An event body runs between commands, never inside a native routine. Break rides on the
  existing break poll. Idle is done by leaving a return to a small stub that runs `?` again, then jumping to the body,
  so nothing is called from inside `?`.
- **Re-entry:** while an event's body runs, that same event behaves as if unset. A Ctrl-C during `[2` stops at once.
- **The skipper** needs nothing: a digit after `[` isn't structural. Check this.
- An unchecked build has `[1`, `[2` and `[3`; `[0` needs a checked build.

## Part 1: build it

- **`ref.py`'s version:** `experiments/events/ref_events.py`, built on `ref.py` (import and extend it; don't copy it
  if you can avoid it). It is the oracle for the trial.
- **Interpreters:** copies with the events added, in `experiments/events/`:
  - the Z80, small and base, checked and unchecked, generic ROM and CP/M runner;
  - the 6502, both interpreters, small and base, checked and unchecked. The base builds are the ones nearest 2 KB.

  Don't do the 8080, 6809, Windows or the fast tier. Estimate them from the Z80 and 6502 figures and say they are
  estimates.
- **Tests:** `experiments/events/test_events.py`, covering every event on `ref_events.py` and on the copies: the error
  event's code and place, the break flag both ways, `[2` on each kind of ending, idle firing during `0?` and not during
  `n?`, re-entry, clearing with `[n]`, and `[` + digit inside skipped text. Every existing program must still give the
  same output on the copies: they define no events. Run `gamecheck.py`-style comparisons on the Z80 copies for that.

## Part 2: measure

- **Size:** every copy against its original, in bytes, against Robb's goal of 2,048 bytes for the checked small and
  base runners (fast, Windows and the editor builds are exempt).
- **Speed:** the cost to programs that define no events, on the Z80 small and base: the existing benchmark runs.
- **Checked against unchecked** (measurement only, on the existing builds, unchanged): the speed cost of checking on
  the small and base tiers, and what the unchecked fast builds' fused variables buy over the checked fast builds, on
  every CPU the harnesses run. Robb is weighing dropping the unchecked builds, and these numbers decide it.

## Part 3: try it in programs

In `experiments/events/programs/`, rewrite copies (the originals stay as they are) to use the events:

- **TINYBAS:** Ctrl-C stops a BASIC program and returns to the prompt through `[1`, replacing Ctrl-B and its `K`
  setting. Two quick presses still leave.
- **TETRIS** (or another of the 11 that hide the cursor): the cursor shown again in `[2`, so Ctrl-C no longer leaves
  the terminal without one.
- **LIFE:** generations run in `[3` while waiting for a key.
- **One Random-kit program**, such as MASTER: `K`'s counting loop becomes `[3 1r^;]` and a plain `0?`.
- **IDOL:** `[1` offers a save code before quitting.

For each, give the size before and after, and test it on `ref_events.py`.

**Across the corpus,** estimate without rewriting: the bytes saved if all 23 Random-kit programs and the 14 with
their own count-until-key loops used idle. **Tweets:** they stay as they are, but say for each tweet with such a loop
whether the idle version would still fit its 140 or 280 limit (compute the size as `test_tweets.py` counts it; don't
edit the tweet).

## Report

`experiments/events/README.md`: the design as built, the size tables, the speed figures, the checked and unchecked
figures, the program rewrites with sizes, the corpus and tweet estimates, and anything in the design that turned out
awkward. Add a row to `experiments/README.md`.

## Handoff

Follow CLAUDE.md rule 6. List what Robb needs to decide: adopt the events or not, the 2 KB picture, and drop unchecked
or not.
