# Stage: the corpus, brought up to 1.0

Read `CLAUDE.md` and `docs/new-program.md` first. End with a pull request into `main`. This stage changes programs
only: no interpreter, no spec. Each change is Robb's (2026-12-14) and listed under Next in `notes/ROADMAP.md`.

The corpus is every program in `games/` (tweets included) and `programs/`. Work through it one program at a time, and
commit each program on its own.

## What changes

1. **`/;`, the newline escape**, wherever it saves bytes (about 188 bytes in all, measured before). Never where it
   costs.
2. **The events where they help:** idle in the Random kit's K (the seed stirs while the program waits for a key), and
   the cursor put back in `[2` by any program that hides it (`/`` in a string). Use `[0` and `[1` only where they make
   a program simpler or kinder; say which in the handoff.
3. **The events trial's five rewrites**, `experiments/events/programs/` (IDOL, LIFE, MASTER, TETRIS, TINYBAS): bring
   what each rewrite does into the real program, checked against today's version of that program (it may have
   changed since the trial). Then delete `experiments/events/programs/`, and make `experiments/events/README.md`
   stop pointing at it.
4. **The kits in their current form.** Every program carries the kit code it uses, written out in its own `.TXT`:
   only the parts it uses, in the form that suits it, following the kits in `docs/idioms.md` as they are now. Where a
   program has an old or home-made version of a kit word, use the kit's. Where a program's own version is better,
   don't change the program: list it in the handoff so Robb can decide whether the kit should change. `b8strip.py`
   only strips; it adds nothing.
5. **The system cells.**
   - RPS reads its table without clearing it. Fresh heap memory is undefined now, so it clears the table first. Its
     scripted keys in `test_tweets.py` (now `333233`) go back to whatever its cleared table gives.
   - HEXDUMP and LEDIT (`programs/cpm/`) test the version-and-flags cell, not the jumps at addresses 0 and 5: CPU 1
     or 2 (`0_2+@240&16/;`) and sub ID 1 (`0_2+@14&2/;`). Keep their message.
   - Any program that reads the heap limit with `0_@` and allocates afterwards keeps working. Change it only if
     `2_@` makes it shorter or clearer.
6. Tweets must stay within 140 or 280 characters.

## Tests

CLAUDE.md rule 3, for each changed program: `ref.py` and its own scripted tests, then `gamecheck.py` on the Z80 and
Windows builds for that program alone. Regenerate each `.B8S` with `b8strip.py`, and rebuild the web player
(`web/build.py`) once at the end. Re-measure the peak stack depths (`stackdepth.py`) of every changed program that
`docs/benchmarks.md` lists, and update its sizes there and in the READMEs.

## Handoff

CLAUDE.md rule 6, plus a table: each program, what changed (the items above by number), and its size before and
after. List any kit word where a program's own version looked better, and any place where an event was considered
and left out, with why.
