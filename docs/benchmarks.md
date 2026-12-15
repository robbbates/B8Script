# B8Script Benchmarks

Dec 8, 2026 · @ROB8S

How fast and how big the interpreters' three tiers are, and the C interpreter, and how that was measured. What each tier does is under [Speed tiers](implementing.md#speed-tiers) in implementing.md; the interpreters README has every run on every CPU.

**Contents**

- [How they were measured](#how-they-were-measured)
- [Where the time goes](#where-the-time-goes)
- [The Z80's tiers](#the-z80s-tiers)
- [What each idea is worth](#what-each-idea-is-worth)
- [Every CPU](#every-cpu)
- [Wall-clock times](#wall-clock-times)
- [C](#c)
- [Stack depth](#stack-depth)

## How they were measured

- **In an emulator,** with `bench.py` and the harnesses in `B8Script-interpreters/testing/`: clock cycles on the Z80, 8080, 6502 and 6809, and instructions on Windows (x86, run in the Unicorn emulator).
- **On the unchecked generic builds** (on Windows, the unchecked runner), each tier against the small build of the same CPU.
- **The same eight runs** on every CPU, `run_c.py`'s list: SIEVE for one iteration, PI for 100 digits, MANDEL, Tiny BASIC running a short program, and scripted play of Robots, Reversi, Qubic and Tetris. No game's keys start with a NUL, so the random seed stays 0 and every build plays the same game.
- **The same output in every case:** a run counts only if it printed exactly what `ref.py` did.
- **What each idea is worth** was estimated by counting how often each pattern occurs on the runs above, and the measurements agree with the estimates.

[↑ Back to top](#b8script-benchmarks)

## Where the time goes

On the Z80, `+` takes about 160 clock cycles, but its own work is three instructions, about 21. The rest is the inner loop: getting back to it, sorting the character by range, and the jump through the table. `*` and `/` take about 900 and 1,500 cycles, as each always runs 16 rounds, and a skip reads every character it passes, about 100 cycles each. So a faster interpreter makes each dispatch cheaper, does fewer dispatches, makes the slow commands faster, or skips less.

[↑ Back to top](#b8script-benchmarks)

## The Z80's tiers

Measured in Z80 clock cycles on the unchecked generic builds, against the small build (the same output as `ref.py` in every case):

| Program | Small | Base | Fast |
|---|---|---|---|
| SIEVE, 1 iteration | 109.4 M | 1.19× | 2.49× |
| PI, 100 digits | 310.9 M | 1.21× | 2.09× |
| MANDEL | 162.3 M | 1.36× | 2.54× |
| Tiny BASIC, a short program | 59.0 M | 1.36× | 2.54× |
| Robots, scripted play | 594.8 M | 1.63× | 3.10× |
| Reversi, scripted play | 686.4 M | 1.91× | 3.55× |
| Qubic, scripted play | 247.4 M | 1.23× | 2.42× |
| Tetris, scripted play | 37.6 M | 1.46× | 2.62× |

The games gain most, Reversi and Robots above all: they skip many blocks, which the skip cache makes one lookup each. PI gains least in the fast build.

[↑ Back to top](#b8script-benchmarks)

## What each idea is worth

On the Z80, counting how often each pattern occurs on the runs gives these estimates. They were made on an earlier version of the interpreters and programs, so they are a guide; the tier tables above are current.

| Idea | Time saved on the Z80 | Cost on the Z80 |
|---|---|---|
| A skip cache, and a faster skip | Up to 1.5× on programs full of skipped blocks | About 100 bytes, and a page of RAM |
| A variable then `@`, `!` or `^` in one step | 7–17% | About 30 bytes |
| `*` in 8 rounds when an operand is below 256 | Up to 9% (PI) | About 40 bytes, out of line |
| `/` by a power of two as a shift | Up to 8% (fixed point) | About 50 bytes |
| Reading the loop's address in place at a true `)` | Under 2% | About 20 bytes |
| Dispatch through a full table, with the dispatcher inline | 15–25% more | 512 bytes of table, and the dispatcher's 12 to 15 bytes at every entry |

[↑ Back to top](#b8script-benchmarks)

## Every CPU

Against the small build of the same CPU, on the same eight runs (in clock cycles; on Windows, in instructions):

| CPU | Base costs | Base | Fast | Fast size |
|---|---|---|---|---|
| Z80 | 185–237 bytes | 1.19–1.91× | 2.09–3.55× | 4,864–5,120 bytes |
| 8080 | 160–210 bytes | 1.15–1.97× | 2.01–3.73× | 4,864–5,120 bytes |
| 6502, stack in pages 2–3 | 254–336 bytes | 1.18–1.94× | 1.87–3.52× | 5,698–7,872 bytes |
| 6502, stack in zero page | 248–336 bytes | 1.18–1.97× | 1.84–3.57× | 5,331–7,543 bytes |
| 6809 | 123–162 bytes | 1.13–1.82× | 1.94–3.55× | 4,495–5,634 bytes |
| Windows (x86) | 148–210 bytes of code | 1.12–2.20× | 3.40–6.28× | 8,192–10,240-byte files |

The [interpreters README](../B8Script-interpreters/README.md#speed) has every run on every CPU, and the small builds' own counts.

[↑ Back to top](#b8script-benchmarks)

## Wall-clock times

Times in seconds on a real machine's clock (a 7.3728 MHz Z80, the small generic build) for SIEVE, PI and MANDEL are under [The benchmarks](../programs/README.md#the-benchmarks) in the programs README.

[↑ Back to top](#b8script-benchmarks)

## C

The C interpreter ([Appendix G](implementing.md#appendix-g-c)) on the same eight runs, measured with `run_c.py --bench` on an x86-64 machine (an Intel Xeon reported as 2.3 GHz, running at about 3.6). The times are the best of five, inside the interpreter (its `b8s_steps()` calls), with gcc 13 `-O2`; the instructions are x86-64 ones in `b8s_steps()`, counted by valgrind. Every run printed exactly what `ref.py` did. **These are host figures:** they aren't comparable with the 8-bit builds' clock cycles, or with the Windows build's emulated instructions.

| Program | `ref.py` | C, unchecked | Instructions | C, checked | Instructions |
|---|---|---|---|---|---|
| SIEVE, 1 iteration | 0.41 s | 1.01 ms | 19.9 M | 1.17 ms | 22.9 M |
| PI, 100 digits | 0.60 s | 1.98 ms | 35.8 M | 2.35 ms | 40.4 M |
| MANDEL | 0.51 s | 1.44 ms | 26.0 M | 1.75 ms | 29.6 M |
| Tiny BASIC, a short program | 0.16 s | 0.55 ms | 8.3 M | 0.63 ms | 9.5 M |
| Robots, scripted play | 1.54 s | 4.20 ms | 71.0 M | 4.69 ms | 80.8 M |
| Reversi, scripted play | 1.67 s | 4.22 ms | 66.9 M | 4.81 ms | 76.2 M |
| Qubic, scripted play | 0.85 s | 2.35 ms | 38.3 M | 2.82 ms | 43.9 M |
| Tetris, scripted play | 0.16 s | 0.37 ms | 4.9 M | 0.37 ms | 5.6 M |

The times vary by up to about 30% from one session to the next; the instruction counts don't.

**The dispatch.** A `switch` on the character against a table of 37 handler functions, on the unchecked build without the skip cache: the switch took 0.90 to 1.03 times the table's time (the median of 30 runs each), though the table ran about 2% fewer instructions. The switch was kept.

**The skip cache** (256 entries, outside the 64 KB), in instructions, on the unchecked build:

| Program | Without | With | Gain |
|---|---|---|---|
| SIEVE, 1 iteration | 20.26 M | 19.90 M | 1.02× |
| PI, 100 digits | 35.91 M | 35.81 M | 1.00× |
| MANDEL | 26.40 M | 25.96 M | 1.02× |
| Tiny BASIC, a short program | 9.49 M | 8.31 M | 1.14× |
| Robots, scripted play | 94.86 M | 71.02 M | 1.34× |
| Reversi, scripted play | 101.29 M | 66.93 M | 1.51× |
| Qubic, scripted play | 41.43 M | 38.33 M | 1.08× |
| Tetris, scripted play | 5.54 M | 4.95 M | 1.12× |

The time gained was about the same, 1.0 to 1.62× (best of seven runs each; PI's 0.97× is within the noise).

**Size.** The core alone (`b8s.c`, code and constant data; the 64 KB and the stacks are in the host's `b8s` struct):

| Target | Unchecked | Checked |
|---|---|---|
| x86-64, gcc `-O2` | 10,134 bytes | 12,320 bytes |
| x86-64, gcc `-Os` | 6,795 bytes | 7,856 bytes |
| ARM Cortex-M0+, `arm-none-eabi-gcc -Os -mthumb` | 4,980 bytes | 5,712 bytes |

[↑ Back to top](#b8script-benchmarks)

## Stack depth

How deep each program's two stacks go, in cells (on the return stack, entries). `B8Script-interpreters/testing/stackdepth.py` measures them: it runs each program's scripted play from `test_tweets.py`, `test_games.py`, `test_programs.py`, `test_chess.py` and `test_b8scalc.py` (and Tiny BASIC's from `run_tests.py`) on `ref.py`, and records the deepest each stack gets. `stackdepth.py NAME` measures one program.

Every build holds at least 64 cells on each stack (see [Execution model](b8script.md#execution-model) in the spec), so everything here runs on every build. The table matters for a build with less RAM, such as a microcontroller. The figures are peaks under the tests' key sequences, not proven worst cases: a longer game or another position can go a little deeper, so leave some margin.

- **The return stack** grows by one entry for each word called, each open block (a `(` keeps its start there until its `)`), and each value parked with `{`. Recursion is what drives it up: Tic-tac-toe's search holds four entries per level, and Chess's search is the other deep one. Reversi's search goes as deep with no recursion: it runs from the idle event, on top of the game's wait for a key.
- **The data stack** grows with what a program keeps stacked while it works. Tetris goes deepest. B8SCALC's shows `full`: a formula that leaves more than one value is made to fill the data stack on purpose, so that the error event `[0` catches it. Its own work goes 7 deep.

| Program | Data stack | Return stack |
|---|---|---|
| `programs/B8SCALC` | full (7) | 15 |
| `games/TETRIS` | 30 | 13 |
| `games/tweet280/TICTAC` | 26 | 30 |
| `games/CHESS` | 23 | 27 |
| `games/REVERSI` | 8 | 28 |
| `games/NIBBLE` | 25 | 18 |
| `programs/FORM` | 19 | 8 |
| `games/IDOL` | 11 | 17 |
| `programs/TINYBAS` | 7 | 16 |
| `games/ROBOTS` | 15 | 12 |
| `games/BATTLE` | 7 | 14 |
| `games/CONNECT4` | 4 | 13 |
| `games/G2048` | 5 | 13 |
| `programs/MON` | 13 | 10 |
| `games/KLONDIKE` | 9 | 12 |
| `games/MAZE3D` | 7 | 11 |
| `games/BREAKOUT` | 9 | 10 |
| `games/LIGHTS` | 6 | 10 |
| `games/SUPERTRK` | 6 | 10 |
| `games/WUMPUS` | 5 | 10 |
| `games/tweet280/CHOMP` | 10 | 7 |
| `programs/PI` | 4 | 10 |
| `games/DUNGEON` | 7 | 9 |
| `games/GREED` | 5 | 9 |
| `games/MINES` | 6 | 9 |
| `games/QUBIC` | 5 | 9 |
| `games/FIFTEEN` | 5 | 8 |
| `games/HANGMAN` | 4 | 8 |
| `games/LIFE` | 5 | 8 |
| `games/MERCHANT` | 4 | 8 |
| `games/tweet280/MASTER28` | 8 | 4 |
| `programs/EVENTS` | 5 | 8 |
| `games/MASTER` | 4 | 7 |
| `games/tweet280/HOPPER` | 7 | 5 |
| `games/tweet280/INVADERS` | 7 | 5 |
| `games/tweet140/LIGHTS14` | 6 | 3 |
| `games/tweet140/SIMON` | 6 | 3 |
| `games/tweet140/SKI` | 6 | 3 |
| `games/tweet280/BLACKJCK` | 6 | 6 |
| `games/tweet280/NIM357` | 6 | 5 |
| `programs/MANDEL` | 6 | 4 |
| `programs/SIEVE` | 6 | 6 |
| `games/tweet140/HILO` | 5 | 3 |
| `games/tweet140/LIGHTK` | 5 | 3 |
| `games/tweet140/LIGHTR14` | 5 | 3 |
| `games/tweet140/REFLEX` | 4 | 5 |
| `games/tweet140/TRON` | 5 | 2 |
| `games/tweet280/BRKOUT28` | 5 | 3 |
| `games/tweet280/MAZE` | 5 | 2 |
| `games/tweet280/REVERSE` | 5 | 4 |
| `games/tweet280/SNAKE` | 5 | 5 |
| `games/tweet280/WORDY` | 5 | 5 |
| `games/tweet140/NIM` | 4 | 2 |
| `games/tweet140/PIG` | 4 | 2 |
| `games/tweet140/RPS` | 4 | 1 |
| `games/tweet280/COPTER` | 4 | 3 |
| `games/tweet280/DUEL` | 4 | 4 |
| `games/tweet280/HANGMN28` | 4 | 3 |
| `games/tweet280/KINGDOM` | 4 | 3 |
| `games/tweet140/HURKLE` | 3 | 2 |
| `games/tweet140/LANDER` | 3 | 1 |

[↑ Back to top](#b8script-benchmarks)
