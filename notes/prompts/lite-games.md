# B8S Lite: as many of the hard programs as will go, TINYBAS included

Opus high. Lite only: it stays outside every B8Script test and check (Lite's README). Read Lite's README,
`CORPUS.md` and `lite/README.md` first: PR 186 set out how a rewrite is done, and this stage does more of the same.

**The aim** (Robb, 2026-12-22): Lite versions of as many of the 41 hard programs as will go. A full-size game, and
above all TINYBAS, on a 768-byte interpreter is the point. Each is written from its original, changing only what
Lite lacks, and passes `corpus.py --run` as the 30 there do.

**Stand-ins, as before:** ANSI codes for the console escapes (an ANSI terminal assumed, Robb), and the waiting word
K for an idle event `[3` that only counts the time. Hex load can be written as numbers stored with `.`; do that
where a program needs it (TINYBAS, HEXDUMP, LEDIT).

**The other events** (Robb):

- `[1` (break) and `[2` (end) used only to ask "are you sure?" or "save first?", or to put the screen back: drop
  them. Say in `lite/README.md`, for each program, what the Lite version no longer does.
- `[1` or `[2` that the program needs to work (TINYBAS stopping a running BASIC program, for one): find a way
  round, if there is a fair one (for example a key the program polls with `1?`), and say what it is.
- `[0` (an error): probably can't be done, as Lite checks nothing. Try to find a way round (a program that can avoid
  the error by testing first, say); if there's none, leave the program out and say why.

**Order:** TINYBAS first, then MINES, REVERSI, WUMPUS, then the rest of the 15 whose only event is the idle count
(BATTLE, CONNECT4, G2048, GREED, HANGMAN, KLONDIKE, LIGHTS, MASTER, MERCHANT, QUBIC, ROBOTS, SUPERTRK), then
the others. Commit each one as it passes, so a stage that runs out of time leaves finished work. CHESS stays out (all
26 words and variables used).

Memory: Lite's program text starts at 680h and the TPA ends below the BDOS; say which programs come near the top,
with their heap and stacks.

**Testing:** `corpus.py --run` for each (Lite and `ref.py`, the same keys: the B8Script test suites' keys and a few
more); `cpmtest.py` on CP/M 2.2 for TINYBAS and two or three of the games. Lite's `lite.asm` doesn't change; if a
program shows a Lite bug, stop that program, report it, and go on with the others.

**Leave the web player alone** (`web/`): another stage may be working there, and the coordinator adds the new
programs to it afterwards. Update `lite/README.md` and `CORPUS.md`'s notes.

Handoff as CLAUDE.md, rule 6: each program done (its size and what changed beyond the emulations), each left out and
why, and a plain line on whether the pull request is ready to merge.
