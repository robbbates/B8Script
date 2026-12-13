# Checked against unchecked

How much slower is a checked build than an unchecked one? A cell is the checked count divided by the unchecked count, on the same run. 1.18× means the checked build takes 18% longer.

## How it was measured

- The builds are the generic ones (not CP/M, no editor), built unchanged from the repository with `build.sh` and `build_win32.sh`.
- `bench.py` runs the eight standard runs on each build: SIEVE for one iteration (`1`), PI for 100 digits, MANDEL, the Tiny BASIC session from `run_tests.py`, and scripted play of ROBOTS ("wave 2"), REVERSI ("you win as X"), QUBIC ("you win") and TETRIS ("two pieces, quit"). The key sequences are the ones in `test_games.py`.
- The counts are clock ticks on the Z80 and 8080, cycles from py65 on the 6502 (both builds), cycles from the harness's datasheet counter on the 6809, and instructions in Unicorn on Windows. The Windows count moves in steps of 10,000 instructions, which is under 0.1% of the shortest run.
- Every run's output was compared with `ref.py`'s, byte for byte, and each run ended by exiting. All 288 runs matched. Raw counts are in `checked-unchecked.json`.
- The harness's own trapped routines (key, console, exit) cost nothing in the count. This is the same for checked and unchecked builds.
- Windows: B8SS, B8S, B8SF are checked (small, base, fast); B8SUS, B8SU, B8SUF are unchecked.
- The game counts are larger than the stale Z80 column of `docs/benchmarks.md` (ROBOTS 527 million ticks here against 8.2 million there): these runs play the whole of each `test_games.py` sequence, and the doc's sequences aren't recorded. SIEVE, PI and MANDEL agree with the doc. Ratios don't depend on it.
- Sizes are the bytes in the image (the hex file's span; the .EXE's file size on Windows).

## Cost of checking

### Small tier: checked / unchecked

| Run | Z80 | 8080 | 6502 | 6502 zp | 6809 | Windows |
|---|---|---|---|---|---|---|
| SIEVE | 1.60× | 1.65× | 1.22× | 1.26× | 1.42× | 1.61× |
| PI | 1.38× | 1.42× | 1.14× | 1.16× | 1.31× | 1.58× |
| MANDEL | 1.54× | 1.56× | 1.19× | 1.23× | 1.43× | 1.62× |
| TINYBAS | 1.45× | 1.49× | 1.17× | 1.20× | 1.35× | 1.44× |
| ROBOTS | 1.39× | 1.42× | 1.15× | 1.17× | 1.30× | 1.39× |
| REVERSI | 1.43× | 1.46× | 1.16× | 1.19× | 1.33× | 1.45× |
| QUBIC | 1.51× | 1.55× | 1.19× | 1.22× | 1.38× | 1.51× |
| TETRIS | 1.40× | 1.46× | 1.15× | 1.19× | 1.33× | 1.46× |

### Base tier: checked / unchecked

| Run | Z80 | 8080 | 6502 | 6502 zp | 6809 | Windows |
|---|---|---|---|---|---|---|
| SIEVE | 1.84× | 1.92× | 1.40× | 1.45× | 1.67× | 1.83× |
| PI | 1.55× | 1.58× | 1.26× | 1.29× | 1.46× | 1.78× |
| MANDEL | 1.93× | 2.00× | 1.51× | 1.54× | 1.88× | 1.94× |
| TINYBAS | 1.73× | 1.80× | 1.34× | 1.39× | 1.61× | 1.74× |
| ROBOTS | 1.68× | 1.72× | 1.34× | 1.38× | 1.58× | 1.69× |
| REVERSI | 1.79× | 1.86× | 1.40× | 1.45× | 1.68× | 1.79× |
| QUBIC | 1.73× | 1.80× | 1.36× | 1.40× | 1.61× | 1.72× |
| TETRIS | 1.71× | 1.80× | 1.36× | 1.41× | 1.64× | 1.75× |

### Fast tier: checked / unchecked

| Run | Z80 | 8080 | 6502 | 6502 zp | 6809 | Windows |
|---|---|---|---|---|---|---|
| SIEVE | 2.55× | 2.79× | 1.72× | 1.85× | 2.93× | 3.23× |
| PI | 1.83× | 1.91× | 1.36× | 1.41× | 2.05× | 3.15× |
| MANDEL | 2.48× | 2.67× | 1.71× | 1.84× | 2.93× | 3.28× |
| TINYBAS | 2.21× | 2.39× | 1.60× | 1.70× | 2.66× | 2.85× |
| ROBOTS | 2.14× | 2.34× | 1.60× | 1.70× | 2.57× | 2.70× |
| REVERSI | 2.28× | 2.47× | 1.64× | 1.77× | 2.72× | 2.96× |
| QUBIC | 2.27× | 2.50× | 1.68× | 1.81× | 2.76× | 3.02× |
| TETRIS | 2.11× | 2.30× | 1.55× | 1.65× | 2.53× | 2.72× |

### Sizes in bytes (checked / unchecked)

| Tier | Z80 | 8080 | 6502 | 6502 zp | 6809 | Windows |
|---|---|---|---|---|---|---|
| small | 1,223 / 850 | 1,360 / 940 | 1,757 / 1,237 | 1,736 / 1,201 | 1,299 / 909 | 3,072 / 2,560 |
| base | 1,409 / 1,069 | 1,526 / 1,150 | 2,018 / 1,574 | 1,997 / 1,532 | 1,419 / 1,071 | 3,072 / 2,560 |
| fast | 4,608 / 4,608 | 4,864 / 4,608 | 5,516 / 7,736 | 5,089 / 7,250 | 4,266 / 5,389 | 7,680 / 8,704 |

## Checking and fused variables, apart (Z80)

The unchecked **base** and **fast** builds both fuse a variable with the `@`, `!` or `^` after it into one step
(`SBASEU` and the fast tier's own variable entries); a checked build can't, as it tests the stacks between the two.
So on those tiers the tables above are checking and fusion together. Only the small tier, which has no fusion, gives
the cost of checking alone.

To separate them on the Z80, two scratch builds of the repository's source were made with the fusion taken out (base
with `SBASEU EQU 0`; fast with the seven fusing instructions removed from each of the 26 unchecked variable entries)
and run the same way. All 16 runs matched `ref.py`. "Checking" is checked / unchecked without fusion; "fusion" is
unchecked without fusion / unchecked with it.

| Run | small: checking | base: checking | base: fusion | fast: checking | fast: fusion |
|---|---|---|---|---|---|
| SIEVE | 1.60× | 1.64× | 1.12× | 2.42× | 1.06× |
| PI | 1.38× | 1.42× | 1.09× | 1.78× | 1.03× |
| MANDEL | 1.54× | 1.61× | 1.20× | 2.28× | 1.09× |
| TINYBAS | 1.45× | 1.55× | 1.12× | 2.13× | 1.04× |
| ROBOTS | 1.39× | 1.53× | 1.10× | 2.07× | 1.04× |
| REVERSI | 1.43× | 1.56× | 1.14× | 2.15× | 1.06× |
| QUBIC | 1.51× | 1.56× | 1.10× | 2.18× | 1.04× |
| TETRIS | 1.40× | 1.52× | 1.13× | 2.01× | 1.05× |

- **Checking costs 1.4–1.6× on the small and base tiers and 1.8–2.4× on the fast tier.** The fast tier's commands
  are so short that the per-character stack test is a large part of each.
- **Fusion buys 9–20% on the base tier and 3–9% on the fast tier.** It costs 38 bytes on the base tier (1,069
  against 1,031 without it); the fast builds are padded to a whole page, so the cost there doesn't show in the size.
- The other CPUs weren't split. Their small-tier column is checking alone; on base and fast, the Z80's split suggests
  most of the gap is checking there too.

The fast unchecked builds are larger than the fast checked ones on the 6502, 6809 and Windows, because of the fused
entries. On the Z80 the two fill the same space (4,608 bytes), and on the 8080 the unchecked one is smaller.
