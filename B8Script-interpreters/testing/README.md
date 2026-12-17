# Testing the interpreters

Everything here runs from this folder.

## Setup

- `npm install -g asm80@1.11.14`. Or set `ASM80=/path/to/asm80.js`. Version 0.9.x does not work: it assembles the inside of a false `IF`.
- `pip install z80 py65 MC6809`. The `z80` package includes an 8080 machine.
- For the Windows builds: NASM 2.16 (`apt-get install nasm`) and `pip install unicorn`.
- For the C interpreter: gcc. `run_c.py --bench` also uses valgrind for the instruction counts and `arm-none-eabi-gcc` for the Cortex-M0+ size, if they are installed.

## Build and test

```
./build.sh Z80   ../z80/b8s-z80.asm   out/z80       # the four base variants (b8s-z80-base-...)
VARIANTS=$'0 0 1\n0 1 1\n1 0 1\n1 1 1' ./build.sh Z80 ../z80/b8s-z80.asm out/z80   # and the four base editor builds
SPEED=0 ./build.sh Z80 ../z80/b8s-z80.asm out/z80 # the same four small (b8s-z80-small-...), and
SPEED=0 VARIANTS=$'0 0 1\n0 1 1\n1 0 1\n1 1 1' ./build.sh Z80 ../z80/b8s-z80.asm out/z80   # the small editor ones
SPEED=2 ./build.sh Z80 ../z80/b8s-z80.asm out/z80 # the four fast builds (b8s-z80-fast-...; no editor)
SPEED=0 ./build.sh I8080 ../8080/b8s-8080.asm out/8080   # SPEED=0 and SPEED=2 go with every CPU's build.sh line below
python3 run_z80.py z80 out/z80                     # PASS/FAIL per variant
ANSI=1 VARIANTS=$'0 0\n0 1\n0 0 1\n0 1 1' ./build.sh Z80 ../z80/b8s-z80.asm out/z80a   # the generic ones with ANSI = 1
python3 run_z80.py z80 out/z80a                    # (do the same for each CPU)
./build.sh I8080 ../8080/b8s-8080.asm out/8080
python3 run_8080.py out/8080
VARIANTS=$'0 0\n0 1' ./build.sh C6502 ../6502/b8s-6502.asm out/6502
VARIANTS=$'0 0\n0 1' ./build.sh C6502 ../6502/b8s-6502-zp.asm out/6502
python3 run_6502.py out/6502                       # --nogames skips Tiny BASIC
VARIANTS=$'0 0\n0 1' ./build.sh M6809 ../6809/b8s-6809.asm out/6809
python3 run_6809.py out/6809                       # -nogames skips Tiny BASIC

./build_win32.sh                                   # the twelve Windows .EXE files (NASM), then chkpe.py
python3 run_win32.py out/win32                     # --nogames skips Tiny BASIC

python3 run_c.py                                   # builds the C interpreter into out/c and runs everything on it; --nogames, --bench

python3 chktab.py out/z80/*.lst out/8080/*.lst     # layout rules (see ../README.md)
python3 chktab09.py out/6809/*.lst
python3 chktab6502.py out/6502/*.lst
python3 chkbr6502.py out/6502/*.lst                # asm80 misses some bad 6502 branches
python3 gamecheck.py out                           # every game on every build, briefly (out/c too)
python3 test_games.py                              # scripted games played to an end on ref.py
python3 test_chess.py                              # the chess engine: perft and searches, on ref.py
python3 test_wait.py                               # n?'s time left and the steady frame, on ref.py's clock
python3 test_programs.py out                       # SIEVE, PI, MANDEL, MON, MANDEL31 and MON30 on ref.py and every build
python3 test_cpm.py out                            # HEXDUMP and LEDIT on every Z80 and 8080 CP/M runner, their guards on ref.py and the generic builds
python3 test_web.py                                # the web player's interpreter against ref.py
node test_page.js                                  # the web player's page, in Chromium
python3 b8strip.py ../../games/NAME.TXT ../../games/NAME.B8S    # after editing a game's commented version
python3 b8strip.py --wrap ../../games/NAME.B8S NAME.WRP          # a copy in lines of 79 for an editor (--width W, --lf, --cr)
python3 test_b8strip.py                            # every .B8S is its .TXT stripped and one line; wrapping changes nothing
python3 b8pretty.py ../../games/MASTER.B8S ../../games/MASTER.SYM   # a program as an infix listing (the names file is optional)
python3 b8sloc.py MASTER 242                       # a short report's offset (Z242, say) as a line and column of MASTER.TXT
python3 test_b8sloc.py                             # b8sloc.py on every program, and on faults put in
python3 test_pretty.py                             # b8pretty.py on every program
python3 sizes.py out/z80                           # bytes per variant
python3 stackdepth.py [NAME...]                    # how deep each program's stacks go (the table in docs/benchmarks.md)
python3 bench.py out/z80/b8s-z80-small-gen ...      # the speed runs on each build named: clock cycles (docs/benchmarks.md)
python3 mkrel.py                                   # copy out/ to the .bin, .COM and .lst files
```

- A variant line for `build.sh` is `CPM CHECKED`, then `EDITOR` for the Z80. `SPEED=0`, `1` (the default) or `2` picks the tier: small, base or fast. A build is named after its source, plus the tier, plus `-gen` or `-cpm` (with the editor: `-ed` or `-cpm-ed`), plus `-chk` if checked: `b8s-z80-base-cpm-chk`.
- `ANSI=1 ./build.sh ...` builds with `ANSI = 1` (the console escapes send ANSI sequences); the default is `ANSI = 0`, where they call the machine's routines. The CP/M builds send ANSI either way. Build the generic variants both ways, into two folders, and test both: in an `ANSI = 0` build the harness traps the four routines (`CONCLS`, `CONEOL`, `CONCUR`, `CONAT`) and records the ANSI bytes each stands for, so the output compares with `ref.py`'s just the same.
- `run_z80.py` tests the editor builds by typing at them (`test_editor.py`, which can also be run by itself: `python3 test_editor.py out/z80`).
- Run the layout and branch checks after every change. They catch mistakes the assembler lets through and the tests may not reach.
- Each CPU's full run takes a few minutes at most.

## The files

| File | What it does |
|---|---|
| `ref.py` | Reference interpreter written from the spec. It produces the expected output for every test. With `checked=True` it is a checked build: it stops on every error in the spec's table and prints the full report, or with `short=True` too the short one. From the shell, `ref.py [--checked] [--short] PROG [INPUT]` |
| `tests.py` | The suite: `SUITE` (program, input), `MC` (machine-code tests per CPU), `LOOSE` (unchecked builds only), `CHK` (checked builds only), `ERRS` (checked-build errors: the whole output is compared with `ref.py`'s, or with a pattern for the stack overruns, in the form of report the build gives) |
| `run_tests.py` | `check()` runs one build against everything, including Tiny BASIC, the break-key tests (`break_tests()`, for unchecked and checked builds alike), the version-and-flags cell (`check_vcell()`, against the value for the build's CPU, sub ID and checking: the harness's `vcell` or the source's `VFLAGS`), the cases of `test_events.py` and, on checked builds, its guard-band test (`check_guard()`) |
| `test_events.py` | The events (`[0` to `[3`, `[4` to `[9` reserved), the `/;` escape, the two system cells, and the guard band (a full return stack and each event, on checked builds): cases with their timed keys, each marked for unchecked builds, checked ones or both. `check()` runs them on every build and compares each with `ref.py` (a break report by its shape); `python3 test_events.py` runs them on `ref.py` alone, against their expected outputs |
| `harness_z80.py` | Z80/8080 emulator wrapper. In generic builds it traps KEY/CONOUT/EXIT; in CP/M builds it emulates BDOS 6, 15, 16, 19 to 23, 26, 33 (read a random record) and 35 (the size in records) (any other call stops the run), with a small disk of files (the program is the file PROG.B8S, and a file's last record reads padded with ^Z) and a command tail at 0080h (a length byte, the text and a NUL; ` PROG.B8S` unless a run gives another, as the CCP leaves it). Its editor modes type the input a chunk at a time |
| `harness_6502.py`, `harness_6809.py` | The same wrapper for py65 and MC6809 |
| `run_z80.py`, `run_8080.py`, `run_6502.py`, `run_6809.py` | Run every build in a folder through `check()`. `run_6502.py` holds the two 6502 machine-code tests, one per interpreter. On every CP/M runner and editor, `run_z80.py` and `run_8080.py` also try the loader's size check (`cpm_size()` in `harness_z80.py`): the longest file that leaves room below the BDOS runs, and one record more loads as no program |
| `test_editor.py` | Types sessions at the Z80 and Windows editor builds, each step when the editor is waiting for it, and compares the output byte for byte with a model of the editor (which follows the source key for key, and uses `ref.py` for whatever a line runs). Generic builds get paste and print sessions, CP/M builds file ones (the disk is compared too), checked builds error ones; event sessions check `[0`, `[1`, `[2` and `[3`, `/;` and the two system cells in runs started from the editor (each run starts with no event set); a few sessions with keys pressed while a program is busy are compared with patterns |
| `build_win32.sh` | Builds the twelve Windows programs, four in each tier (`B8S.EXE`, `B8SU.EXE`, `B8SE.EXE`, `B8SUE.EXE`, and the same with S or F after `B8S`), into `out/win32` (each with a listing and a map file of its symbols), then runs `chkpe.py` |
| `harness_win32.py` | Runs a Windows .EXE in the Unicorn emulator: maps the file as Windows would, models the `kernel32` calls it makes, gives it a command line, a console (or redirected input) and a few files. Same interface as the others |
| `run_win32.py` | Runs every Windows build through `check()`, the editor builds through `test_editor.py`, and all of them through a few Windows-only tests |
| `harness_c.c`, `harness_c.py` | The C interpreter's test host: the core with callbacks that take the program and its keys (typed, timed and pressed, or redirected) and return the output. Same interface as the others |
| `run_c.py` | Builds the C interpreter with gcc (`-std=c99 -Wall -Wextra -pedantic`, no warnings), checked and unchecked, and runs `check()` on each, with the console escapes as ANSI and through the callbacks; then the C-only cases (the grave with no host code, redirected input to its end, Ctrl-C with redirected input), the runner `b8s` as a process (a pipe, a file, the report, Ctrl-C as a signal, and a pseudo-terminal), `gamecheck.py`'s comparison, `test_programs.py` and `test_tinybas.py`'s sessions. It also checks that the Arduino example's `program.h` is up to date. `--bench` measures the benchmark set and the core's size instead |
| `chkpe.py` | Checks a Windows .EXE's header against the rules: alignments, sizes, the section, the entry point, the import table |
| `gamecheck.py` | Runs every full-size game in `games/`, and every program in `programs/` and `programs/small/` but MON and MON30, both `.B8S` and `.TXT` (IDOL's `.TXT` is documentation only, so it is left out), on every build for a short while and compares the output with `ref.py`. LIFE is given no keys: its generations run while it waits for one. Checked builds are compared with a checked `ref.py`, since a program may catch errors with `[0`; B8SCALC's `.TXT` runs in a real build's layout and gets a longer run |
| `test_web.py` | Runs the suite, Tiny BASIC, the programs, the scripted games and the cases of `test_events.py` (with their timed keys) on the web player's interpreter (`../../web/b8s.js`) under Node, through `web_run.js`, and checks every run against `ref.py`, byte for byte. It also checks that `../../web/b8script.html` is up to date |
| `test_page.js` | Drives the web player in Chromium (Playwright), as a computer and as phones: the screen, typing, a phone's keyboard, the pad, `n?`'s clock, the break key, checked reports, and Edit and Source. `node test_page.js DIR` also saves screenshots in DIR |
| `test_programs.py` | Checks SIEVE, PI, MANDEL and MON, and their small copies MANDEL31 and MON30, on `ref.py` against models written in Python (PI's digits are themselves checked against Machin's formula), then, given `out`, runs each on every build and compares the output with `ref.py`'s. MON's R runs one return instruction of the build's CPU |
| `test_b8scalc.py` | Checks B8SCALC, the spreadsheet in `programs/`, on a checked `ref.py`: scripted keys on the `.B8S` and the `.TXT` (Ctrl-C as a timed key, while a formula runs and while none does), the `ERR` cells and recovery, save and load, and that the `.B8S` is the `.TXT` stripped and that an unchecked run prints its one line. `ref.py` only |
| `test_double.py` | Checks the Double kit in `docs/idioms.md`: takes its words from the doc, runs each on a checked `ref.py` over edge and random values, and compares every answer with Python's integers. `--measure` prints each word's size, dispatches per call, `*` and `/` per call, and stack depths. `ref.py` only |
| `test_cpm.py` | Checks the CP/M file programs in `programs/cpm/` (HEXDUMP and LEDIT). On `ref.py`, which can't run machine code, a checked run must print the guard's line and end; given `out`, both `.B8S` and `.TXT` run on every Z80 and 8080 CP/M runner (small, base and fast, checked and unchecked) with files on the harness's disk and the name in the command tail or typed at the prompt, and the output and the disk afterwards are compared byte for byte with models written in Python. LEDIT's cases at the limits of memory work out its room from the build's `PROG`. On the generic builds the guards must hold |
| `test_games.py` | Types a fixed key sequence at a game on a checked `ref.py` and checks for the messages it should reach: a win, a loss or another known message. It runs both versions, which must print the same, and checks that every `.B8S` in `games/`, `programs/` and `programs/cpm/` holds the code of its `.TXT`. `test_games.py NAME` runs one game's tests |
| `test_wait.py` | Checks what `n?` leaves on `ref.py`, whose clock only `n?` moves, with keys pressed at set times in the middle of a wait (a build's harness gives a key at a wait's first look, so there the time left is always n, which `tests.py` and `test_events.py` check): the time left when the key came, never above n, and 0 with no key; the seed `32767?%;`; Ctrl-C in a wait; and the steady frame, which runs the same number of frames over a set time however many keys come, where a plain `n?` frame runs faster. `ref.py` only |
| `test_chess.py` | Checks the engine of `games/CHESS.TXT` on a checked `ref.py`: perft (the count of the move tree) of five standard positions to depth 2 or 3, against the known counts with promotion to a queen only, then mates in one and two, free and guarded pieces, stalemate and mate. The perft word is in the test itself, which adds it to `CHESS.B8S` cut before its main program |
| `chktab.py`, `chktab09.py`, `chktab6502.py` | Check the dispatch-table layout rules on Z80/8080, 6809 and zero-page 6502 listings, and on every listing that the event stubs are consecutive and in one page (three of them, or the four of `b8s-6502.asm`, where the address past the last must be in the page too); `chktab6502.py` also checks that the zero-page 6502's dispatch (`step`, what it branches to and the table) is in the image's first page, that the table of `b8s-6502.asm` is in one page, and that a 6502 image ends below the machine's routines at FF00h |
| `chkbr6502.py` | Checks every 6502 branch against its target |
| `test_tweets.py` | Plays the tiny games in `games/tweet140/` and `games/tweet280/` the same way, and checks each against its folder's limit: 140 or 280 characters (see `docs/tweets.md`). Each `.TXT` must hold the code of its `.B8S`, and both are played and must print the same. `test_tweets.py NAME` runs one game's tests; `--all` adds the slow check that Tic-tac-toe never loses |
| `../../games/` | The games, at the root of the repository (its README says how to play each one). The programs are each in two files: `NAME.TXT`, with comments that explain how it works, and `NAME.B8S`, the same code stripped of comments and white space. `games/tweet140/` and `games/tweet280/` hold the tiny games: the `.B8S` already stripped, with a commented `.TXT` beside it |
| `../../programs/` | Programs that aren't games, in the same two files: Tiny BASIC (`TINYBAS.B8S` is part of the suite), B8SCALC, MON, SIEVE, PI and MANDEL, in `small/` MANDEL31 and MON30 (copies for a 32-column screen), and in `cpm/` HEXDUMP and LEDIT, which need a CP/M build |
| `b8strip.py` | Strips a program of comments and white space (but keeps a comment that starts with `!`, a note kept only to mark a setting a user may need to change for their own machine), keeping a space only where B8Script needs one (`b8strip.py ../../games/NAME.TXT ../../games/NAME.B8S` after editing a game). `--same A B` checks that two files hold the same code. The stripped program is one line, and every `.B8S` here stays that way (Robb, 2026-12-17). For an editor that can't take a long line, `--wrap` writes it in lines of at most 79 columns with CR LF: a line end after each word defined at the top level, where it runs only once, and where else a line would pass the width; `--width W` sets the width and `--lf` or `--cr` the line end (each turns `--wrap` on). A long string or hex load can't be broken, so its line stays long: `b8strip.py` lists each such line, its length, and the line and column in SRC where the string or hex load starts, so it can be split there. Stripping a wrapped program gives the one-line program back |
| `test_b8strip.py` | Checks `b8strip.py`: every `.B8S` is its `.TXT` stripped and has no line end; every program wrapped at four widths with each line end strips back to itself, a line longer than the width is held by a string or a hex load, every top-level word ends its line, and the wrapped program prints the same on a checked `ref.py` (but MON and MON30, which show their own text). About 25 seconds |
| `b8sloc.py` | Where a short report's place is: `b8sloc.py NAME OFFSET` prints the line and column, in the program's `.TXT`, of the character at that offset of its `.B8S`, with the line and a mark under the place. NAME is a path or a program's name (looked for in `games/` and `programs/`). It uses `b8strip.py`'s map of where each stripped byte came from, and checks that the `.B8S` is the `.TXT` stripped; with no `.TXT`, the place is in the `.B8S` |
| `test_b8sloc.py` | Checks `b8sloc.py`: every program's map, byte by byte, and faults put into five programs' `.TXT`, run on `ref.py` with the short report, mapped back to the character that failed. A second or two |
| `b8pretty.py` | The stripper in reverse: lists a program (`.B8S` or `.TXT`) as infix pseudo-code, one statement a line, with the source each line came from beside it, so the source column read top to bottom is the whole program. It works the program through symbolically, with expressions on the stack, and counts each word's stack effect. An optional names file (`NAME.SYM`, beside the program) names the variables and words, and can give a word's stack effect where the count goes wrong; `games/MASTER.SYM` is an example. Its header says how it works and what it can't follow |
| `test_pretty.py` | Checks that `b8pretty.py`'s listing of every program covers it exactly, and that each names file names only letters its program uses. As notes, it compares the counted stack effects with the ones the `.TXT` comments give, and counts the places it shows as `?` (`-v` lists them). Under a second |
| `bench.py` | Runs the benchmark set (`run_c.py`'s list: SIEVE, PI, MANDEL, Tiny BASIC and four games' scripted play) on each build named, generic 8-bit builds or Windows .EXEs, and prints the clock cycles (instructions on Windows) of each run. A run counts only if it printed exactly what `ref.py` did. The tiers' ratios in docs/benchmarks.md and the README's Speed section come from it. `--json FILE` writes the counts, `--runs` picks runs, `-j` runs that many at once |
| `solvers/` | Scripts that find new keys for the scripted tests when a game's deal changes: seed searches, and solvers for BATTLE, BREAKOUT, FIFTEEN, G2048, GREED, KLONDIKE, LIGHTS, MAZE3D, MINES, QUBIC and REVERSI. Its README says which test each one serves and how to run it |
| `stackdepth.py` | Runs every program's scripted play (the tweet, game, program and chess tests, and Tiny BASIC's, and B8SCALC's) on `ref.py` and prints, as a Markdown table, the deepest each program's data and return stacks get; `full` means the stack reached its limit, as B8SCALC's does on purpose. The table is under Stack depth in docs/benchmarks.md. With NAMEs, only those programs; the whole corpus takes about three minutes |
| `mkrel.py` | Copies the builds in `out/` to the `.bin`, `.COM`, `.EXE` and `.lst` files in each CPU's `small/`, `base/` and `fast/` folders, under the names `../README.md` gives (`B8S.COM`, `b8s-z80-base-rom-0000.bin` and so on) |
| `patchinfo.py` | Where n?'s timing count sits in each CP/M .COM, to patch it for a machine whose BDOS is faster or slower (see `../TIMING.B8S`) |
| `cpmsim.py` | Runs the CP/M builds under real CP/M 2.2 (Digital Research's BDOS and CCP) in z80pack's `cpmsim`: `cpmsim.py suite out B8S B8SU` runs the suite's programs and compares each output with `ref.py`'s; `cpmsim.py files out B8S B8SU` puts HEXDUMP, LEDIT and each of `test_cpm.py`'s files in turn on drive C and runs its cases (but those at the limits of memory), comparing the output and the file left on the disk with the same models; `cpmsim.py type out STEP...` types at CP/M, for the editors. `-8` runs on an 8080 instead of the Z80 (which traps undocumented opcodes). Needs z80pack, with its `srctools` built too (set `Z80PACK`), and cpmtools; see its header. Not part of the usual run: it takes about ten minutes a build |

Notes on the harnesses:
- **Keys are typed as a person types them:** a key from the input is given only when the program is waiting for one, which the harness takes to be two looks at the keyboard close together (`GAP`: clock ticks on the Z80 and 8080, instructions on the others). Every build looks at the keyboard now and then for the break key, and holds only the newest key it finds, so a queue of keys handed over at every look would mostly be lost.
- Keys that must arrive while a program is busy are given with `timed`, a list of (n, keys): they are pressed, at once, when n characters have been printed. The break-key tests use it.
- Each harness counts its looks at the keyboard (`looks`); the break-key tests check that a busy loop asks only once in 256 times.
- A runner is `runner(program, input, timed=None)`, returns (output, how it ended), and keeps its harness in `runner.last`. The runners hand `check()` the build's own addresses (`plat`), so `ref.py` can reproduce a checked build's report exactly; `plat`'s `short` says which form the build gives (the listing's `SHORTR`).
- A run that only polls for a key, with no input left, is stopped as "waiting for input". Tiny BASIC's test ends that way, which is why the suites are quick.
- The MC6809 emulator's SEX instruction is wrong (it never sets A to FFh). `harness_6809.py` replaces it.
- The MC6809 emulator's cycle counter is wrong too: it runs 1.3 to 2 times high. `harness_6809.Run(..., cycles=True)` counts the datasheet's cycles instead, into `cycles`; the speed tables' 6809 column is counted that way. The other CPUs' counts are right as they are: `now` (Z80 and 8080 clock ticks), `m.processorCycles` (6502) and `icount` (Windows instructions, to the nearest 10,000).
- KEY is modelled as the contract says: A = the key or 0, with the zero flag to match.

A harness finds `PROG`, `KEY`, `CONOUT`, `EXIT` and (6502, 6809) `START` in the assembler listing (`.lst`), so a source must keep those symbol names. The runners also read `LET`, `LINEBUF`, `HEAPLIM` and `SHORTR` (the build gives the short report), and the editor tests `LEAVE`.
