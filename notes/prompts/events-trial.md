# Stage: events, a trial

Read `CLAUDE.md` first. End with a pull request into `main`.

Robb wants to see what events would do to B8Script **before committing to anything**. The stage runs in two phases:

- **Phase A, the trial (parts 1–3 below):** build the events in copies, measure, try them in programs, and report.
  **Nothing in `docs/b8script.md`, `B8Script-interpreters/z80/`, `6502/` or any other interpreter, `ref.py`, the web
  player or the programs changes.** Everything new goes in `experiments/events/`.
- **Then stop.** Give Robb the results in the chat: the size tables against 2 KB, the speed figures, the checked and
  unchecked figures, the program rewrites, the tweet check, and anything awkward. Push phase A and open the pull
  request, marked not ready to merge. **Wait for his answer.**
- **Phase B, only if Robb says so:** make the events permanent (see "Phase B" below).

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

## Phase A report

`experiments/events/README.md`: the design as built, the size tables, the speed figures, the checked and unchecked
figures, the program rewrites with sizes, the corpus and tweet estimates, and anything in the design that turned out
awkward. Add a row to `experiments/README.md`.

## Phase B: make it permanent (only on Robb's word)

**Robb's decisions after phase A (2026-12-13).** Build exactly this:

1. **Events: adopted**, as built in phase A, with two changes:
   - **`[0` stays registered after it fires**, so a handler that recovers by calling back into the program is still
     armed for the next error. (The re-entry rule still stops an error inside `[0` from looping.) `[2` stays one-shot.
   - **`b8strip.py` knows that `[` takes one digit**, so it keeps no space after `[3` when the body starts with a digit.

   The trial's other choices stand (cells in the letter page's gaps, the NUL return stub, `[1` using the 250 ms second
   press, both stacks cleared before `[2`, `[4`–`[9` giving W on a checked build). Make the stub page a build check, as
   phase A suggested.
2. **A newline escape, `/;`**, prints CR LF. Every other escape stays as it is: the five console escapes keep their
   characters, and nothing else is added (no repeat, no number escapes, no new console controls).
3. **The heap limit in the first heap cell.** At the start of every run (every run from an editor too), the interpreter
   writes the heap limit at the heap top without moving it, so `0_@` reads it. The heap limit is **the first address
   the heap may not reach**. The spec says: read it before the first allocation, and kits that allocate when loaded
   (the Stack kit) come after. Free memory is "bytes left": the limit minus `0_`, and can pass 32767 (compare
   unsigned).
   - **TINYBAS, TBSPEED and TBSIZE** read their limit from it instead of the hand-set word (`A`, or `T` in TBSIZE)
     with its `!` note; the `.TXT` explains it. `test_tinybas.py` must still pass for all three.
4. **The unchecked builds all stay.** Every unchecked build is faster than its checked twin, and the small ones serve
   the tiniest machines.
5. **2 KB.** The checked small and base runners stay at or under 2,048 bytes. Exceptions: the fast builds, Windows,
   the editor builds (the Z80 CP/M editor build was over before events) and the 6502 base builds (Robb accepted them).
   **The 6502 small builds:** squeeze them to fit. If they truly can't, report how far over they are; Robb accepts
   that as an exception.

Then:

- **The spec** (`docs/b8script.md`): the `[`-digit form, the events, the safe-moment and re-entry rules, what an
  unchecked build has, `/;`, and the heap-limit cell. `docs/implementing.md`: how each CPU does it, and the new sizes
  in its appendix.
- **`ref.py`**, and the web player's interpreter.
- **Every interpreter:** Z80, 8080, 6502 (both), 6809 and Windows, every tier, checked and unchecked, CP/M and editor
  builds included. Rebuild the release images with `mkrel.py`.
- **Tests:** move `test_events.py` into `B8Script-interpreters/testing/` against the real builds, add `/;` and the
  heap cell to the tests, then CLAUDE.md rule 3 for an interpreter change: the full run in the testing README, every
  CPU, every game, the layout and branch checks.
- **Appendix F, the family** (`docs/b8script.md`): add rows to "Where B8Script improves" for events, error recovery
  and clean exits on every ending, worded "as far as the members' published documentation shows" (MINT's README
  documents no interrupt, error, break, idle or startup hooks). Note under "Where B8Script lacks" that MINT offers
  more system values (carry, heap pointer, loop indexes, remainder, stack depth) where B8Script has the heap-limit
  cell. A fair comparison, no bragging.
- **Docs:** cheat sheet, tutorial if it fits, `docs/idioms.md` (the Random kit's K with idle, the cursor restored in
  `[2`, reading the heap limit), `notes/overrides.md` (events decided) and `notes/system.md` (error recovery by `[0`,
  the heap-limit cell decided; the rest still open).
- **The interpreter copies in `experiments/events/` go** (a replaced change leaves no trace). Its README becomes a short
  record of the trial's figures.
- **Other programs stay as they are.** Using `/;` and the events across the corpus is a later stage.

## Handoff

Follow CLAUDE.md rule 6, at the end of each phase. After phase A, list what Robb needs to decide: adopt the events or
not (and any change to the design), the 2 KB picture, and drop unchecked or not.
