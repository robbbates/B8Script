# Stage: Tiny BASIC, one version built for speed and one for size

Read `CLAUDE.md` first. Work on the branch `tinybas-opt` (it already holds this prompt) and end with a pull request
into `main`.

## The goal

`programs/TINYBAS.TXT` (3,793 bytes stripped) is a Palo Alto-style Tiny BASIC written in B8Script. Robb wants to see
how far it can go each way, so write two new versions of it from the same starting point and compare them:

- **TBSPEED**: built entirely for speed. Size doesn't matter at all: bigger tables, unrolled or duplicated code,
  anything that makes BASIC programs run faster.
- **TBSIZE**: built entirely for size. Speed doesn't matter at all: the fewest bytes in the stripped `.B8S`.

Neither replaces `programs/TINYBAS`. Robb will compare them and decide what, if anything, goes back into it.

## Where the bytes and the time go now

These are the coordinator's counts on the stripped file. They are a starting point, not a plan.

- **Variable traffic:** 534 fetches, stores and `^` on a–z, about 1,070 bytes. The text pointer alone is `t@,` 15
  times and `1t^`/`1t^;` 28 times. B8Script has no registers, so every working value round-trips through a cell.
- **Startup table building:** about 640 bytes of code (outside the handler strings) that fills `z` one entry at a
  time, such as `16 43 4*z@+.`. `4*z@+` appears 48 times in the program.
- **Crunching and listing:** `T` 315 bytes and `L` 221.
- **The words that run on every statement:** `X S E F B N V`, and `E` (320 bytes) is the expression evaluator.

## Settled

- **Behaviour stays identical**: same statements, functions, messages, limits and output, keystroke for keystroke,
  including errors, `LIST`, Ctrl-B and line editing. If a version would gain a lot from a change in behaviour, don't
  make it. List it as an open question with what it would save.
- **Crunching is each version's own choice.** Keep, change or drop it, but `LIST` must print the same as now.
- **The language doesn't change.** Use only what `docs/b8script.md` defines, and nothing in "Don't rely on". Both
  versions must run clean on a checked build.
- **Memory for BASIC programs** may shrink in TBSPEED. Report how much it shrinks.

## Files

- `experiments/tinybas-opt/`: `TBSPEED.TXT`/`.B8S`, `TBSIZE.TXT`/`.B8S` (stripped with `b8strip.py`), and a
  `README.md` with the comparison. Add a row to `experiments/README.md`.
- Commented `.TXT` sources in the house style (`docs/style.md`), so a reader can follow each trick.
- Leave `programs/TINYBAS.*`, the web player and the interpreters alone.

## Testing

1. **Build a conformance check first**, `B8Script-interpreters/testing/test_tinybas.py`. The original TINYBAS on
   `ref.py` is the oracle. Feed the same typed sessions to the original and to each version and require identical
   output. The sessions must cover every statement and function, every error message (WHAT?, HOW?, SORRY, BREAK, and
   " IN n" when running), line insert, replace and delete, `LIST` and `LIST n`, `RUN n`, nested and unwinding FOR/NEXT,
   negative STEP, GOSUB to its depth limit, `@()`, INPUT, several statements per line, backspace, lowercase, and
   out-of-memory. Keep the existing `run_tests.py` session in it too. Run it on the checked `ref.py` as well.
2. **Then, for each version:** run the check on `ref.py`, then run `gamecheck.py`-style comparisons on the Z80 and
   Windows builds for that file alone (CLAUDE.md, rule 3: no full suite). Measure its stack depths the way
   `stackdepth.py` does and give them in the README. Don't add the versions to the benchmarks table: they aren't in
   `programs/`.

## Measuring

Measure the original, TBSPEED and TBSIZE the same way, on the Z80 small and fast generic builds (clock cycles, from
the harness):

- **A compute-heavy BASIC program**, the main speed number. Use a prime sieve over `@()` with nested FOR, plus a
  GOSUB loop and arithmetic. Count cycles from `RUN` to the prompt.
- **The `run_tests.py` session**, end to end.
- **Startup**, to the first prompt, and **entering lines**, the crunching cost.
- **Size**: `.B8S` bytes, heap allocated at startup, and the bytes left for BASIC programs.

Put a table in the README with all three versions side by side, and a short account of which changes gave the most in
each version.

## Recording the tricks

Learning tricks is half the point of this stage. Keep a list as you go, not at the end.

- **In the README**, a "Tricks" section: each trick in a line or two, with a before-and-after snippet and what it saved
  (bytes, or cycles on the compute-heavy run). Include tricks that were tried and didn't pay, and say why.
- **In `docs/idioms.md`**, add each trick that would help other programs, under the right heading in that file's
  style, with TBSPEED or TBSIZE as its source. Leave out tricks that only make sense inside a BASIC interpreter.

## Handoff

Follow CLAUDE.md rule 6. List the open questions: behaviour changes that would pay off, and any trick that should flow
back into `TINYBAS`.
