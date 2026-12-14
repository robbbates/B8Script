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

> **Not re-measured since PR 54.** The ratios below were measured before `^` became "add to a cell and fetch" and `~` became negate (PR 54), and before the case ladder (PR 53). The interpreters and the programs measured have both changed since, so the ratios are a guide, not a current measurement. The byte counts in the [Every CPU](#every-cpu) table are from the same run; each CPU's current sizes are in its appendix in [implementing.md](implementing.md).

## How they were measured

- **In an emulator,** with the harnesses in `B8Script-interpreters/testing/`: clock cycles on the Z80, 8080, 6502 and 6809, and instructions on Windows (x86, run in the Unicorn emulator).
- **On the generic builds** (on Windows, the runner), each tier against the small build of the same CPU.
- **The same eight runs** on every CPU: SIEVE for one iteration, PI for 100 digits, MANDEL, Tiny BASIC running a short program, and scripted play of Robots, Reversi, Qubic and Tetris.
- **The same output in every case:** a run counts only if every tier printed exactly what the small build did.
- **What each idea is worth** was estimated by counting how often each pattern occurs on the runs above, and the measurements agree with the estimates.

[↑ Back to top](#b8script-benchmarks)

## Where the time goes

On the Z80, `+` takes about 160 clock cycles, but its own work is three instructions, about 21. The rest is the inner loop: getting back to it, sorting the character by range, and the jump through the table. `*` and `/` take about 900 and 1,500 cycles, as each always runs 16 rounds, and a skip reads every character it passes, about 100 cycles each. So a faster interpreter makes each dispatch cheaper, does fewer dispatches, makes the slow commands faster, or skips less.

[↑ Back to top](#b8script-benchmarks)

## The Z80's tiers

Measured in Z80 clock cycles on the generic builds, against the small build (same output in every case):

| Program | Small | Base | Fast |
|---|---|---|---|
| SIEVE, 1 iteration | 108.9 M | 1.19× | 2.49× |
| PI, 100 digits | 316.2 M | 1.21× | 2.05× |
| MANDEL | 163.2 M | 1.36× | 2.53× |
| Tiny BASIC, a short program | 114.0 M | 1.42× | 2.56× |
| Robots, scripted play | 8.2 M | 1.18× | 2.10× |
| Reversi, scripted play | 43.9 M | 1.47× | 2.56× |
| Qubic, scripted play | 61.4 M | 1.26× | 2.35× |
| Tetris, scripted play | 10.9 M | 1.13× | 1.69× |

Tetris gains least because much of its time is spent in `n?` waits, which are timed and rightly don't get shorter.

[↑ Back to top](#b8script-benchmarks)

## What each idea is worth

On the Z80, counting how often each pattern occurs on the runs above gives these estimates, and the measurements agree:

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
| Z80 | 185–237 bytes | 1.13–1.47× | 1.69–2.56× | 4,608–4,864 bytes |
| 8080 | 160–210 bytes | 1.12–1.49× | 1.76–2.69× | 4,608–4,864 bytes |
| 6502, stack in pages 2–3 | 261–337 bytes | 1.16–1.49× | 1.78–2.71× | 5,516–7,736 bytes |
| 6502, stack in zero page | 261–331 bytes | 1.16–1.51× | 1.76–2.74× | 5,089–7,250 bytes |
| 6809 | 120–162 bytes | 1.14–1.52× | 1.94–2.95× | 4,266–5,389 bytes |
| Windows (x86) | 148–206 bytes of code | 1.10–1.57× | 2.68–4.61× | 7,680–9,728-byte files |

The [interpreters README](../B8Script-interpreters/README.md#speed) has every run on every CPU, and the small builds' own counts.

[↑ Back to top](#b8script-benchmarks)

## Wall-clock times

Times in seconds on a real machine's clock (a 7.3728 MHz Z80, the small generic build) for SIEVE, PI and MANDEL are under [The benchmarks](../programs/README.md#the-benchmarks) in the programs README.

[↑ Back to top](#b8script-benchmarks)

## C

The C interpreter ([Appendix G](implementing.md#appendix-g-c)) on the same eight runs, measured with `run_c.py --bench` on an x86-64 machine (an Intel Xeon reported as 2.3 GHz, running at about 3.6). The times are the best of five, inside the interpreter (its `b8s_steps()` calls), with gcc 13 `-O2`; the instructions are x86-64 ones in `b8s_steps()`, counted by valgrind. Every run printed exactly what `ref.py` did. **These are host figures:** they aren't comparable with the 8-bit builds' clock cycles, or with the Windows build's emulated instructions.

| Program | `ref.py` | C, unchecked | Instructions | C, checked | Instructions |
|---|---|---|---|---|---|
| SIEVE, 1 iteration | 0.41 s | 1.13 ms | 19.9 M | 1.15 ms | 22.3 M |
| PI, 100 digits | 0.65 s | 2.01 ms | 35.8 M | 2.41 ms | 39.4 M |
| MANDEL | 0.53 s | 1.49 ms | 26.0 M | 1.65 ms | 28.8 M |
| Tiny BASIC, a short program | 0.16 s | 0.52 ms | 8.1 M | 0.61 ms | 9.0 M |
| Robots, scripted play | 1.35 s | 4.16 ms | 69.9 M | 4.60 ms | 77.5 M |
| Reversi, scripted play | 1.85 s | 5.37 ms | 89.6 M | 5.58 ms | 98.9 M |
| Qubic, scripted play | 0.73 s | 2.10 ms | 34.6 M | 2.42 ms | 38.8 M |
| Tetris, scripted play | 0.09 s | 0.29 ms | 5.0 M | 0.32 ms | 5.5 M |

The times vary by up to about 30% from one session to the next; the instruction counts don't.

**The dispatch.** A `switch` on the character against a table of 37 handler functions, on the unchecked build without the skip cache: the switch took 0.90 to 1.03 times the table's time (the median of 30 runs each), though the table ran about 2% fewer instructions. The switch was kept.

**The skip cache** (256 entries, outside the 64 KB), in instructions, on the unchecked build:

| Program | Without | With | Gain |
|---|---|---|---|
| SIEVE, 1 iteration | 20.24 M | 19.88 M | 1.02× |
| PI, 100 digits | 35.93 M | 35.84 M | 1.00× |
| MANDEL | 26.40 M | 25.96 M | 1.02× |
| Tiny BASIC, a short program | 9.26 M | 8.09 M | 1.14× |
| Robots, scripted play | 85.01 M | 69.94 M | 1.22× |
| Reversi, scripted play | 105.75 M | 89.56 M | 1.18× |
| Qubic, scripted play | 37.36 M | 34.59 M | 1.08× |
| Tetris, scripted play | 5.55 M | 4.96 M | 1.12× |

The time gained was about the same, 1.0 to 1.23×.

**Size.** The core alone (`b8s.c`, code and constant data; the 64 KB and the stacks are in the host's `b8s` struct):

| Target | Unchecked | Checked |
|---|---|---|
| x86-64, gcc `-O2` | 10,134 bytes | 12,320 bytes |
| x86-64, gcc `-Os` | 6,795 bytes | 7,856 bytes |
| ARM Cortex-M0+, `arm-none-eabi-gcc -Os -mthumb` | 4,980 bytes | 5,712 bytes |

[↑ Back to top](#b8script-benchmarks)

## Stack depth

How deep each program's two stacks go, in cells (on the return stack, entries). `B8Script-interpreters/testing/stackdepth.py` measures them: it runs each program's scripted play from `test_tweets.py`, `test_games.py`, `test_programs.py` and `test_chess.py` (and Tiny BASIC's from `run_tests.py`) on `ref.py`, and records the deepest each stack gets. `stackdepth.py NAME` measures one program.

Every build holds at least 64 cells on each stack (see [Execution model](b8script.md#execution-model) in the spec), so everything here runs on every build. The table matters for a build with less RAM, such as a microcontroller. The figures are peaks under the tests' key sequences, not proven worst cases: a longer game or another position can go a little deeper, so leave some margin.

- **The return stack** grows by one entry for each word called, each open block (a `(` keeps its start there until its `)`), and each value parked with `{`. Recursion is what drives it up: Tic-tac-toe's search holds four entries per level, and Chess's search is the other deep one.
- **The data stack** grows with what a program keeps stacked while it works. Tetris goes deepest.

| Program | Data stack | Return stack |
|---|---|---|
| `games/TETRIS` | 30 | 12 |
| `games/tweet280/TICTAC` | 26 | 30 |
| `games/CHESS` | 23 | 27 |
| `games/NIBBLE` | 25 | 18 |
| `games/IDOL` | 11 | 17 |
| `programs/TINYBAS` | 7 | 16 |
| `games/ROBOTS` | 15 | 12 |
| `games/BATTLE` | 7 | 14 |
| `games/CONNECT4` | 4 | 13 |
| `games/G2048` | 5 | 13 |
| `games/REVERSI` | 8 | 13 |
| `programs/MON` | 13 | 10 |
| `games/KLONDIKE` | 9 | 12 |
| `games/MAZE3D` | 7 | 11 |
| `games/LIGHTS` | 6 | 10 |
| `games/SUPERTRK` | 6 | 10 |
| `games/WUMPUS` | 5 | 10 |
| `programs/PI` | 4 | 10 |
| `games/BREAKOUT` | 9 | 9 |
| `games/DUNGEON` | 7 | 9 |
| `games/GREED` | 5 | 9 |
| `games/MINES` | 6 | 9 |
| `games/QUBIC` | 5 | 9 |
| `games/FIFTEEN` | 5 | 8 |
| `games/HANGMAN` | 4 | 8 |
| `games/tweet280/MASTER28` | 8 | 4 |
| `games/MASTER` | 4 | 7 |
| `games/MERCHANT` | 4 | 7 |
| `games/tweet280/HOPPER` | 7 | 5 |
| `games/tweet140/LIGHTS14` | 6 | 3 |
| `games/tweet140/SIMON` | 6 | 3 |
| `games/tweet280/BLACKJCK` | 6 | 6 |
| `games/tweet280/NIM357` | 6 | 5 |
| `programs/MANDEL` | 6 | 4 |
| `programs/SIEVE` | 6 | 6 |
| `games/LIFE` | 5 | 8 |
| `games/tweet140/HILO` | 5 | 3 |
| `games/tweet140/LIGHTK` | 5 | 3 |
| `games/tweet140/LIGHTR14` | 5 | 3 |
| `games/tweet140/PIG` | 5 | 3 |
| `games/tweet140/SKI` | 5 | 3 |
| `games/tweet140/TRON` | 5 | 1 |
| `games/tweet280/BRKOUT28` | 5 | 3 |
| `games/tweet280/MAZE` | 5 | 2 |
| `games/tweet280/SNAKE` | 5 | 5 |
| `games/tweet280/REVERSE` | 5 | 4 |
| `games/tweet140/NIM` | 4 | 2 |
| `games/tweet140/REFLEX` | 4 | 4 |
| `games/tweet140/RPS` | 4 | 1 |
| `games/tweet280/DUEL` | 4 | 4 |
| `games/tweet280/HANGMN28` | 4 | 3 |
| `games/tweet280/KINGDOM` | 4 | 3 |
| `games/tweet140/HURKLE` | 3 | 2 |
| `games/tweet140/LANDER` | 3 | 1 |
| `games/tweet280/COPTER` | 3 | 3 |

[↑ Back to top](#b8script-benchmarks)
