# Roadmap

The work ahead. The coordinator keeps it current: a line moves when a stage lands or is planned, or an idea is decided
or closed.

## Running now

Nothing.

## To play-test

Robb wants to try every program the Duet stages build (2026-12-15). The coordinator adds each one here when it lands,
reminds him, and takes it off when he has played it.

Nothing: Robb played FORT (2026-12-20).

## To review with Robb

The walk-throughs of PRs 107 to 113 were done with Robb on 2026-12-15 (now in `docs/programs/` where the program is
big enough). Nothing open.

## Next

- [fuse6809](prompts/fuse6809.md): the 6809 fast builds' fused `^` measured, with options (Known).
- [speed-ratios](prompts/speed-ratios.md): re-measure the speed ratios (Known).
- [safe-save](prompts/safe-save.md): a failed ^W keeps the old file (Robb, 2026-12-22), then Lite's layout tricks
  applied to the Z80 source, at least enough to pay for it (Robb, 2026-12-23).

## Later

- **A general CP/M machine on the web player** (deferred, Robb, 2026-12-22): grow web-lite's Z80 and tiny CP/M
  into a full Z80 core, the whole CP/M 2.2 BDOS, a CCP and disk images, so other `.COM` files (B8Script's CP/M
  builds among them) run on the page.
- **Small screens, the larger programs: on hold** (Robb, 2026-12-22: not worth it now; he may come back to it).
  BATTLE, ROBOTS, B8SCALC, BREAKOUT, DUNGEON, MAZE3D and IDOL stay 80 columns. The method is
  [prompts/fit32-common.md](prompts/fit32-common.md); the survey's proposals are in `experiments/small-screens/README.md`.
- **The skip cache's shape, in the spec** (2026-12-21): at most 64 entries by the start's low 6 bits, so 64 skips
  forget the cache portably. Robb started the stage, stopped it, and is leaving it alone for now.
- **B8SMON, what next** (`experiments/mini-os/`, 2026-12-18): the DRQ wait has no limit (a card that never raises
  DRQ, or a bus reading 00h, hangs it: a dozen bytes to fix); sectors go through `T` and `C`, 0.72 s a read on a
  4 MHz Z80 (a loop of their own costs about 17 bytes in B8SMONP, a fifth page); the boot sector
  (`0000<0000`, then `0000G`), not tried.
- **The mini-OS packaged** (2026-12-18): one Intel HEX file per CPU with the interpreter and B8SMON. B8Script runs its
  program from RAM, so a ROM image needs a build option that copies the embedded program to PROG at reset. A native
  monitor under it was discussed; for now B8SMON is the monitor.
- **B8SMON, what's open** (`experiments/mini-os/`, 2026-12-18): B8SMONP's guard (53 bytes; without it 1,089, still
  five pages); a timeout for a machine with no card (`E` waits for ever, after the banner); the boot sector
  (`0000<0000`, then `0000G`), not tried.
- **The CompactFlash kit, what next** (`experiments/cf-storage/`, 2026-12-18): the letters (`E` init, `G` read, `P`
  write); whether kit B (machine-code loops, 24 times as fast on the Z80) is worth carrying; idioms.md (kit A is 225
  bytes memory-mapped, 362 with ports); the boot sector; memory-mapped registers above the heap limit on checked
  builds. Toward a minimal system for the smallest machines: the interpreter, MON in two pages, and storage.
- **For 2.0: reverse video, bold and colour** (Robb, 2026-12-18): not in 1.x, because many homebrew computers can't
  show them (they need special fonts or graphics). Ideas kept for 2.0: reverse on and off, colours on the digit
  escapes `/0`-`/7` with `/9` to reset, and clear to the end of the screen.
- **Prefix variables** (`experiments/prefix-vars/`, 2026-12-18): adopt or not, and which style (A `!x`, or B `x!`,
  the base builds' `lowq`). Adopted, it is 2.0, starting as a 2.0 beta: 1.0 stays (Robb). First build it into one Z80
  interpreter and measure the cycles, then the spec, every interpreter, the web player and every program.
- **A game built on objects** (Robb, 2026-12-15): many kinds of thing that each act their own way. The FORT trial
  (a micro Dwarf Fortress, PR 161) stays an experiment in `experiments/fort/`: Robb played it and won't make it a
  full game (2026-12-20). Its README keeps the numbers and the options for cheaper distance maps.
- **B8S Lite, what's open** (2026-12-19): two loader savings (a 2-byte
  NUL, a 4-byte FCB zeroing), not taken: they need checks on real CP/M first (cpmtest.py now runs there).
- **The next emergent game** (2026-12-17): Robb is choosing, and will bring it up. Options laid out: WIRE
  (Wireworld: draw circuits from 4 cell kinds; gates, clocks, a computer), SAND (a powder toy: sand, water, fire,
  plant, wall), BURN (a forest fire with firebreaks and a score), WALKERS (Lemmings-like crowds steered with a few
  tiles), ARENA (Core War-like programs fighting in one memory; the biggest). Coordinator's recommendation: WIRE, or
  BURN for a game with a score.
- **Emergent behaviour** (Robb, 2026-12-16): explore what simple B8Script parts can combine into: cellular automata,
  ecosystems, and the like. New games too.

## Known

Small items, none of them language changes.

| Item | Where it stands |
|---|---|
| **Speed ratios** | Not re-measured since PR 54 (`^`/`~`) and PR 53 (case ladder); [benchmarks.md](../docs/benchmarks.md) says so. Re-measure when convenient |
| **6809 fast build size** | Fusing `^` with each variable (PR 54) added about 702 bytes to the 6809 fast builds (the 6502 fast +260, the Windows fast .EXEs +512 to +1024). Decide whether the fusion is worth it there, or fuse less |
| **Editor builds for the 8080, 6502 and 6809** | Only the Z80 and Windows have them. For later, if there's call |
| **IDOL save codes** | Codes saved before PR 54 no longer load: the save scrambling changed from XOR to `r − v` (both undo themselves) |
| **A fast XOR in machine code** | For XOR-heavy programs (XOR sprites, xorshift, CRCs), the Math kit's `X` word costs about 10 dispatches. On the Z80 and 8080 the same job is 11 bytes of machine code, checked in a Z80 emulator, not yet inside the interpreter: `12_:x! `D1E1C17DA96F7CA867E5D5 ;  [Xx@`]` (pop the return address, pop b and a, XOR the bytes, push the result, push the return address). Other CPUs need their own bytes |

## Decided, not built

- **No storage hooks in the generic editor** (Robb, 2026-12-22): a porter edits `cread` and `cwrite`, as
  implementing.md's Program storage says; no fixed addresses like `KEY` and `CONOUT`. Nothing to build.

## Ideas

Under discussion, nothing decided unless the note says so:

- [rethink.md](rethink.md): what B8Script lacks, gap by gap.
- [system.md](system.md): system values and error recovery. Decided: no table; the version-and-flags cell is in the spec.
- [overrides.md](overrides.md): overridable commands and events, `[` + punctuation.
- [ports.md](ports.md): where B8Script could go next.

## Landed

- 2026-12-23: PR 191, **61 of the 63 programs on B8S Lite** (a stage): Lite versions of 31 more, TINYBAS first
  (Esc stops a running BASIC program), B8SCALC (no error event: errors found by what a formula leaves), IDOL and
  every full-size game; HEXDUMP and LEDIT with their machine code from hex strings. Left out: CHESS (no free word or
  variable), EVENTS (a tour of the events). `corpus.py --depth` measures stacks. Open: the web player's tiny CP/M
  lacks BDOS 23, 33 and 35, so HEXDUMP and LEDIT don't work in the page yet.
- 2026-12-23: PR 189, **The web player's Lite mode** (a stage): a Lite button opens a mode of its own, with its own
  list (whatever is in `lite/`), running the real `LITE.COM` on a Z80 and tiny CP/M in JavaScript (`web/lite.js`,
  ported from `run.py`, 7.3728 MHz held to real time) with a disk in memory; `W`, Save file, Open, New program. It
  says plainly it is not a full Z80 or CP/M. Checked against `run.py` and the `z80` package; Robb ran it on Android.
- 2026-12-22: **B8S Lite on real hardware** (Robb): `LITE.COM` ran FORM on his RC2014 under CP/M, as expected.
- 2026-12-22: PR 186, **B8S Lite on real CP/M, and its corpus again** (a stage): run in z80pack's cpmsim, it
  behaved as the model says but for one bug (a failed `W` left its file open, so a later `W` kept failing; now
  closed, still 768 bytes; the model fixed too). The corpus is now 0 as is, 22 easy, 41 hard (was 0/12/51). `lite/`
  holds 30 programs, each rewritten from its original: the 22 easy ones and 8 hard ones with stand-ins (ANSI codes
  for escapes, a waiting word K for the idle event). `cpmtest.py` runs on CP/M 2.2.
- 2026-12-22: PRs 182-183, **B8S Lite at 768 bytes** (built with Robb): a menu line editor (`I`n `D`n `L`n `G` `W`,
  through BDOS 10), timed `n?` with any count, `0?`, the line read (a count below 0), `~` and `^`; every byte used.
  Its `W` deletes the old file first (the safe save didn't fit) and ends the text with ^Z and NUL. 547 tests and 121
  editor tests against `ref.py`; not yet run on a real CP/M. The corpus and `lite/` are behind: lite-corpus.
- 2026-12-22: PR 180, **Program storage in implementing.md** (a stage): what each build does to load and save, paste
  and printing in the generic Z80 editor, what optional storage routines must do and how ^R and ^W use them, and a
  program's own storage (the CompactFlash kit as the example). Found: the CP/M and Windows editors don't notice a
  failed ^W; the Z80 source has no storage hook like `KEY` and `CONOUT` (a question for Robb).
- 2026-12-21: PR 175, **implementing.md as a how-to** (a stage): what an interpreter needs, how a program flows, the
  skipper (with the skip cache; the Mermaid flowchart gone), a plain build in prose and pseudocode, 28 command entries
  with requirements linked to the spec, then the tricks, builds and environments; appendices kept. The Lite section
  moved to Lite's README.
- 2026-12-20: PR 173, **the old if/else idiom to `)(`** (a stage): the copied-flag and parked-flag forms, 50 sites in
  22 programs (195 bytes), and then the if/elses that computed their test twice, 37 sites (188 bytes); a site was
  converted only where a `\` or the then-part's own writes couldn't change what runs. Left: one CHESS site (a byte
  longer as `)(`) and IDOL's X (Robb). REVERSI.TXT, too big for a checked `ref.py` since Dec 16, trimmed to 18,961
  bytes and held to 19,250 in style.md. Four stack peaks went down (benchmarks.md).
- 2026-12-20: PRs 169-170, **B8S Lite has `|`** (still 512 bytes, 469 tests). Its memory map moved: the return
  stack at 400h-47Fh, program text from 480h, so a program has 128 bytes less, and an overflowing return stack runs
  into the variables rather than Lite's code. The `lite/` programs use `|`.
- 2026-12-19: PRs 162-167, **B8S Lite (experimental)**, built outside the coordinator (Robb): a 508-byte Z80 CP/M
  interpreter for a subset of B8Script, in `B8Script-interpreters/z80/lite/`, with 379 tests against `ref.py`, a CP/M
  model and `cpmtest.py`. The rule: every Lite program runs unchanged on B8Script, not the other way round; nothing
  is checked. Lite has `0-9 a-z A-Z [X ] + - * / & < = > : ; % { } @ ! , . ( ) )( 1? ' " $ #` and `` ` ``, Ctrl-C at
  `?`; it leaves out `~ | ^ \ _ 0?`, `[` + space, `n?` above 1, `n~?`, hex loads, events and the escapes beyond the
  bit-6 clears, each with an emulation in its README. `/` is unsigned (0-32767; a signed `D` in the README); 64
  return-stack entries; `1?` never waits. 23 corpus programs in `lite/` (the originals untouched), with `corpus.py --run`
  as Lite's own check; a section in implementing.md, README mentions, a web player menu group. Decided: Lite stays
  experimental and stands alone, outside every B8Script test and check (Robb). The spec (Robb): changing program text is unsafe only for text run or skipped later, so a string at
  the top level, run once, is a safe buffer; no interpreter changed; a dated note under the spec's Versions (Robb).
  The web player shows "Running" while a program polls `1?`: left as built (Robb).
- 2026-12-19: PR 161, **FORT, a micro fort trial** (`experiments/fort/`): dwarves and rats on the Objects kit,
  distance maps, 80 × 24, real time. 2,855 bytes; heap 10,848 at 64 wide, 5,728 at 32. A creature's tick about
  66,000 cycles on the Z80 base build; a map rebuild 25,600 a cell reached. A third kind (a cat, 117 bytes) went in
  with no edit to an existing word; the kit costs about 18% of a creature's time. Stacks: data 11, return 14.
- 2026-12-18: PR 158, **B8SMON**, a minimal OS in B8Script (an experiment, a stage): MON, HEXLOAD and the CF kit in
  one monitor, with `L`, `XXXX<nnnn`, `XXXX>nnnn` and `XXXXG`. 965 bytes (card in the memory map) and 1,020 (on
  ports), four pages each. `test_mini.py`, 108 runs on ref.py and the Z80, 8080, 6502 and 6809 builds, all passing.
- 2026-12-18: PR 157, **the Console kit's byte printer** `B` (`[B255&:16/;15&D15&D]`), and `H` by bytes
  (`[H:256~&256/;BB]`): 36 bytes for both against 45 for the old H. Console and the CP/M kit now share `B` (Robb).
- 2026-12-18: PR 156, **HEXLOAD**, an Intel HEX loader in 248 bytes: a line at a time through `n~?`, with a delay per
  line of about 0.1 s on a 4 MHz Z80.
- 2026-12-18: PR 155, **the CompactFlash kit** (a stage, from notes/storage.md): a Python model of the card; kit A
  (B8Script: memory-mapped 225 bytes, ports 346 + 16 bytes of 8080 code) and kit B (machine-code loops) for every
  CPU; `test_cf.py`, 22 runs on ref.py and the Z80, 8080, 6502 and 6809 builds, all passing. A sector on the Z80 at
  4 MHz: 0.32 s with kit A, 13 ms with kit B.
- 2026-12-18: PR 154, **MON and MON30 in two pages** (501 and 433 bytes, from 635 and 573: `H` by bytes, bit-mask
  compares, a one-line reminder), a note that real-hardware feedback is wanted, and the storage design.
- 2026-12-18: PR 153, reverse video, bold and colour flagged for 2.0; the number escapes left out of 1.x (6502 room).
- 2026-12-18: PR 151, **prefix variables, an experiment** (Robb): `x` the value, `!x` store, `^x` add, `@x` the
  address (A), or `x!` `x^` `x@` (B). TINYBAS about 8% smaller and 19% fewer commands, the corpus 5.6% to 5.7%
  smaller, everything printing the same. Kept as an experiment in `experiments/prefix-vars/`; `@X` and `!X` on words set aside.
- 2026-12-17: PR 150, **`b8strip.py --wrap`** (Robb): a copy of a stripped program in lines for an editor that
  can't take a long one: a line end after each top-level word, and where a line would pass the width; `--width W`
  (79 if not given), `--lf` or `--cr` (CR LF if not given). Every `.B8S` stays one line, and new programs too (Robb).
  `test_b8strip.py`. Strings and hex loads can't be broken, so their lines stay long; `--wrap` lists them, with
  where each starts in the source, so the user can split them (Robb). SUPERTRK's help split into strings of at most
  79 bytes (3,856 bytes, `.TXT` 19,885: its header points to the help rather than listing the keys).
- 2026-12-17: PR 149, **the web player's Log** (Robb chose it over a selectable screen, which can't reach a save
  longer than 24 lines): Record keeps what programs print as plain text to copy, edit or save; B8SCALC's save comes
  out whole. `test_page.js` checks it, and counts `programs/small` in the menu. The menu taglines approved (Robb).
- 2026-12-16: **B8Script 1.0 released** (tag `v1.0` on PR 146's merge commit; one zip per CPU, no listings). The
  B8SIC coordinator told; its sync is under way. Robb play-tested every program: all fine.
- 2026-12-16: PR 146, **the 1.0 freeze**: the spec "Version 1.0 · Dec 16, 2026", the README's note (a 1.x only adds;
  breaking changes wait for 2.0), the style guide no longer a draft, the README's counts (fifty games, twenty-five
  tweets) and its size line dropped (Robb); every release image confirmed current (`mkrel.py`); release notes in the
  PR body.
- 2026-12-16: PR 145, the tweets' and programs' `.TXT` laid out to the style guide (34 of 35; every `.B8S`
  unchanged; B8SCALC.TXT left as it is, 6 bytes from its load limit, and named in style.md beside CHESS and SUPERTRK).
  Robb weighed a fetch-by-default variable syntax and left it as is (rethink.md).
- 2026-12-16: PR 144, all 25 games' `.TXT` laid out to the style guide (no `.B8S` changed but TETRIS's; about 20
  wrong comments fixed; CHESS.TXT a byte smaller, SUPERTRK.TXT 19,893); style.md settled on long printed strings,
  slashes in comments (doubled only before the closing quote) and the CHESS and SUPERTRK exceptions (Robb). TETRIS
  fitted to 32 × 24 (Robb).
- 2026-12-16: PR 143, overviews for IDOL, TINYBAS, SUPERTRK, NIBBLE, MAZE3D and BATTLE in `docs/programs/`; every
  overview linked from its README row and the top of its `.TXT`; CHESS.md corrected on equal-score moves. WUMPUS,
  KLONDIKE and DUNGEON checked and left without one.
- 2026-12-16: PR 142, INVADERS as a full-size game (2,369 bytes): 32 or 64 columns, five rows of eleven in three
  kinds, shields, a UFO, bombs, the march speeding up, three lives, waves a line lower; one shot at a time; speed 1
  to 5. Walk-through in `docs/programs/INVADERS.md`. About 33 ms of work a frame on a 4 MHz Z80.
- 2026-12-16: PR 141, GREED (a 30 or 70 wide field, asked at the start), QUBIC (the layers staggered down the screen,
  4 bytes over a plain stack) and NIBBLE (1 or 2 columns a cell, asked at the start; the panel under the maze) at
  32 × 24. Every program decided for 1.0 now fits 32 columns.
- 2026-12-16: PR 140, the board games at 32 × 24: KLONDIKE (the drafted layout, an h help key), FIFTEEN, G2048,
  MINES (15 × 16, 38 mines, 31 wide), LIGHTS, REVERSI and CHESS (no gap after the row numbers, messages under the
  board; CHESS.TXT 35 bytes smaller, the search untouched).
- 2026-12-16: PR 139, the text programs at 32 columns: SUPERTRK (the command line on two lines, help on a screen
  of its own, the galaxy map's rows lettered A to H and the quadrant shown as E1), MASTER, MERCHANT, HANGMAN, SIEVE,
  PI (twenty digits a line), EVENTS and FORM (with FORMP); MANDEL and MON kept, with copies MANDEL31 (31 x 11) and
  MON30 (8 bytes a line) in the new `programs/small/`.
- 2026-12-16: PR 138, BRKOUT28 with 192 bricks (six rows of 32, rows 1 to 6; 279 bytes); a game of 5 paddle
  places clears them all.
- 2026-12-16: PR 136, the tweet rework: BRKOUT28 clearable (the paddle's ends send the ball 2 across, and the walls
  turn it on their outer edge, so every brick can be reached; 278 bytes), `,` and `.` for left and right in BRKOUT28,
  SKI (135) and BREAKOUT (1190), the INVADERS tweet retired; SNAKE and DUEL stay 32 wide (64 doesn't fit in 280).
- 2026-12-16: PR 134, the tweets at 32 columns: SNAKE and DUEL on 32 × 16, MAZE 31 × 23 with its count right under,
  BRKOUT28 32 wide, NIM357's and MASTER28's titles on two lines, BLACKJCK's "Me" hand on its own line, INVADERS on
  `,` and `.` (the cursor stays showing: hiding it needs 7 bytes, 3 were free).
- 2026-12-16: PR 133, the small-screen survey measured again (60 programs; 24 fit 32 already), Robb's decisions
  recorded. PR 132, WUMPUS's instructions in two pages and every line within 32 columns (2,498 bytes).
- 2026-12-15: PR 131, PR 129 brought up to date (it replaces 129, closed): HOPPER's 256 ms and `7267` traffic,
  LIGHTS14 the random start (the all-on start and LIGHTK gone), HURKLE's guesses on new lines with `?` as its prompt
  (140, keeps the restart), TRON retired (Robb). 50 games: 24 full-size, 26 tweets.
- 2026-12-15: PR 130, the game fixes from Robb's play-testing: SIMON on one line, BRKOUT28 without trails (200 ms,
  the paddle's half steers the ball), INVADERS with bombs (title and count gone for room), TRON speeding up (then retired
  by Robb), HANGMN28's twelve words hidden, BLACKJCK's pause, PIG's labelled line. A key restarts 21 games
  (tweets that had room, and "Play again?" in DUNGEON, IDOL, MERCHANT, SUPERTRK); no room in SKI, TRON, the Lights Out
  tweets, INVADERS, SNAKE, DUEL, TICTAC, MAZE, HOPPER, CHOMP.
- 2026-12-15: PR 126, CHESS verified: deep perft right, 8-4-0 against the old at level 3 (the same moves at levels 1
  and 2), 225 pondering moves with no key lost, the normal search 12-26% cheaper; stacks 29 and 36. It fixed the
  Windows `n?` (its two cells lacked the arena's high word: B8S crashed on CHESS), the C harness (a typed Ctrl-C is a
  break) and gamecheck (a run that faults fails; the C checked build against a checked `ref.py`), which closes the
  checked C harness item. CHESS's board is framed, with `[ ]` round each dark square (Robb): 9,628 bytes, and
  `CHESS.TXT` no bigger, to keep its room for move lists. `docs/programs/CHESS.md` written.
- 2026-12-15: PR 124, CHESS thinks on your time (Fable): it notes the reply it expects, searches its answer to it
  while your line is empty (up to level + 2), and a key unwinds the search at once; five speed tweaks and a bug fix.
  8,203 -> 9,622 bytes. Merged before its long tests; the verify stage runs them.
- 2026-12-15: PR 121, `n?` leaves `( key rest )` (a language change): spec, every interpreter, the web player, and
  every timed wait in the corpus. Steady frames in every real-time game, `32767?%;` seeds, every tweet within its
  limit. Every checked small and base runner still fits 2,048 (zero-page 6502 checked base 2,047); the pages 2-3
  6502 moved four cells into zero page. INVADERS's title lost " jl" for room.
- 2026-12-15: FORM (FORMO renamed) moved to `programs/` as the Objects idiom's demo, in the web player, with l and j
  in place of + and − (FORMP too); the web pad gained Tab and Esc. Plain B8Script stays the default; objects when there
  are many kinds that each act their own way (Robb, 2026-12-15).
- 2026-12-15: PR 113, REVERSI thinks on the player's time: an alpha-beta search in 18-byte frames on the heap,
  one tick per `[3` call, deepening its answer to each of the player's moves up to 5 plies; 1 ply on its own time
  if the answer isn't ready. 1,931 -> 3,631 bytes. Beats the old rule 16-8 with no idle time, about 22-2 with 2,000
  idle ticks a move.
- 2026-12-15: PR 114, review follow-ups (Robb): MORRIS removed (53 games); `wordy.py` refuses anything but a to z
  and has `--make`; the hidden-words trick in idioms.md; HANGMAN's words shifted and chained like WORDY's, 100 of
  them (`testing/hangman.py` holds them plain); B8SCALC ignores spaces at the ends of pasted lines and drops them
  from cells (5,730 bytes). The commented B8SCALC.TXT fits the Z80 test layout with only about 100 bytes to spare.
- 2026-12-15: PR 112, the Double kit in idioms.md: 32-bit signed numbers in two cells, P add, C negate, T multiply,
  Q divide, W print, F scaled multiply (`CP` subtracts); `test_double.py` checks 4,932 cases against Python.
- 2026-12-15: PR 111, B8SCALC released to `programs/` (5,672 bytes, from 6,952): a bad formula is an `ERR` cell
  with its letter and the sheet carries on (`[0` re-enters the main loop), one guard where two and a count were,
  A1 references (row-first still works), one page of help, checked builds only. `gamecheck.py` compares every
  checked build with a checked `ref.py`. LEDIT shows its line number again after a cancelled Ctrl-C.
- 2026-12-15: PR 110, EVENTS (`programs/`, 2,436 bytes, 40 columns): a tour with one stop per event, `[0` shown on
  three deliberate mistakes on a checked build (skipped on an unchecked one). `gamecheck.py`, `test_programs.py` and
  `test_web.py` compare EVENTS with a checked `ref.py`. PR 109, `docs/wordy-lists.md`: six themed WORDY lists and how
  to swap one in.
- 2026-12-15: PR 108, the Objects experiment (`experiments/objects/`): a settings dialog written plainly (FORMP) and
  with a 22-byte kit (FORMO: `G` sends, `P` reaches a property of self). Same size, about 5% slower, and a new kind
  of widget is added without editing an old word; sharing is by copy ("has the same properties as"). No language
  hole found. Written up as the Objects idiom in idioms.md (Robb); numbers stay bare, named in comments.
- 2026-12-15: PR 107, four new games: INVADERS (280: four rows of eight as rotating cells, no bombs), CHOMP
  (277: a perfect player from a 330-position table, checked against a Python solver), WORDY (277: 16 words chained
  4 bytes apart, letters shifted by 49; `testing/wordy.py` makes the string), and MORRIS (928, full size: two
  players, the full rules, no tables). Fifty-four games.
- 2026-12-14: the last rethink.md pass (Robb): stack depth, more than 26 names and parameters left as is; code as
  values waits for the Objects kit; the Double kit decided; the free string escapes reserved in the spec, so a 1.x
  may use them; the Errors and System values rows marked settled.
- 2026-12-14: PR 105, the 6502 squeeze: every checked small and base 6502 runner fits 2,048 bytes (base checked
  1,976 to 2,044), from cold code only; hot blocks laid out to stay inside a page, checked by `chktab6502.py`. The
  zero-page fast builds are up to 0.15% slower from page crossings (Robb accepted). PR 104 (Copilot's INVADERS)
  closed unmerged (Robb).
- 2026-12-14: PR 103, the short error report: every checked build gives at least the letter and the byte offset
  (`Z6535`); the small and base 8-bit runners give only that (142 to 244 bytes saved each), the rest keep the full
  report; `ref.py --short`; `b8sloc.py NAME OFFSET` finds the `.TXT` line and column. LEDIT shows `*` after a
  cancelled Ctrl-C. Sizes over 2,048 are marked in the interpreters README; implementing.md says how a machine adds
  an event.
- 2026-12-14: PR 102, after the corpus: the kits' L as `"/;"$` and R as IDOL's full-period generator in every program
  that carries them; CHESS on F; REFLEX in milliseconds; LEDIT asks on Ctrl-C; the docs show each way of doing a
  thing; the benchmarks measured again, with every build now playing the same game as `ref.py` (`bench.py` is back).
- 2026-12-14: PR 101, the corpus: `/;` for new lines, idle in the Random kit's K, the cursor shown again in `[2`,
  `[1` in TINYBAS and IDOL, the events trial's five rewrites (its programs folder gone), home-made kit words replaced,
  RPS clears its table, HEXDUMP and LEDIT test the version-and-flags cell. Most programs are smaller. TBSPEED and
  TBSIZE are retired from building and testing (Robb).
- 2026-12-14: PR 100, the 1.0 interpreters: the version-and-flags cell in every build (`0_2+@`; `ref.py` and the web
  player give CPU 0); the break-off cell gone; a program and its system cells fit below the heap limit, checked by
  every loader that checks a size; the Z80 and 8080 checked builds' return stack keeps 8 bytes of guard in its page
  (108 entries); the 6502 small checked builds all under 2,048 (1,999 to 2,047), from cold code only. Every checked
  small and base runner fits 2,048 but the 6502 base builds (until PR 105). The Cortex-M0+ size of the C core is still to re-measure.
- 2026-12-14: PR 98, the C interpreter in `B8Script-interpreters/c/`: a C99 core with no OS (`b8s.c`, `b8s.h`), the
  `b8s` runner for POSIX and Windows, and an Arduino example (Tiny BASIC over serial, built for the Pico, not run on a
  board); every result equals `ref.py`'s, checked and unchecked. Appendix G of implementing.md. The Windows runner and
  macOS are still to run. Robb chose `U` for `` ` `` with no callback (2026-12-14).
  The same PR: a 00h byte ends redirected input for good, in the Windows and C builds (as the spec says). PR 97, the `2_@` idiom; no table of system values.
- 2026-12-13: PR 93, events (`[0` error, `[1` break, `[2` end, `[3` idle), the `/;` newline escape and the heap limit
  in the first heap cell, in the spec, `ref.py`, the web player and every interpreter; every checked small and base
  runner fits 2,048 bytes (the 6502 base builds excepted). TINYBAS reads its limit (3,821 bytes). The trial's record is
  `experiments/events/README.md`.
- 2026-12-13: PR 92, the events trial's prompt. PR 91, the corpus rescanned in rethink.md.
- 2026-12-13: PR 90, Tiny BASIC fixes round 2 in all three versions: line 32767 is never a jump target, the FOR
  stack is emptied at each prompt, Break is checked on jumps (TINYBAS 3,833 bytes). `!` notes only for per-machine
  settings; CHESS's marker is an ordinary comment. Left as built (Robb): NEXT into a typed line within that line, and
  a one-line `STEP 0` loop that Break can't stop.
- 2026-12-13: PR 89, Tiny BASIC fixes in TINYBAS, TBSPEED and TBSIZE (memory limit 57088 in a word of its own,
  RND(0) is HOW?, direct GOSUB/RETURN, `RUN n`); TINYBAS runs clean on checked builds (3,793 → 3,904 bytes).
- 2026-12-13: PR 88, Tiny BASIC rewritten two ways in `experiments/tinybas-opt/`: TBSPEED (sieve 3.0× as fast, 4,584
  bytes less for BASIC) and TBSIZE (2,343 bytes, 38% smaller, about 22× as slow); `test_tinybas.py`; tricks in
  idioms.md.
- 2026-12-12: PR 85, the rethink notes split (rethink.md covers only the gaps; system.md added). PR 84, the Locals kit
  (V) in idioms.md. PR 83, TRADER becomes MERCHANT; Idol is the Space Trader.
