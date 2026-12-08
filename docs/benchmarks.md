# B8Script Benchmarks

Dec 8, 2026 · @ROB8S

How fast and how big the interpreters' three tiers are, and how that was measured. What each tier does is under [Speed tiers](implementing.md#speed-tiers) in implementing.md; the interpreters README has every run on every CPU.

**Contents**

- [How they were measured](#how-they-were-measured)
- [Where the time goes](#where-the-time-goes)
- [The Z80's tiers](#the-z80s-tiers)
- [What each idea is worth](#what-each-idea-is-worth)
- [Every CPU](#every-cpu)
- [Wall-clock times](#wall-clock-times)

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
