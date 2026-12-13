# Events, a trial

Four numbered events, built into copies of the Z80 and 6502 interpreters and into a copy of the reference interpreter,
measured, and tried in five programs. Nothing outside this folder changes: the spec, the interpreters, `ref.py` and
the programs are as they were. Whether B8Script takes events is Robb's decision; this is the evidence.

## What is here

| File | What it is |
|---|---|
| `ref_events.py` | The oracle: `ref.py` with the events, built on it (it imports `Ref` and overrides what changes) |
| `b8s-z80-ev.asm` | The Z80 interpreter with the events: small and base, checked and unchecked, generic ROM and CP/M |
| `b8s-6502-ev.asm`, `b8s-6502-zp-ev.asm` | The two 6502 interpreters with the events: small and base, checked and unchecked |
| `build_ev.sh` | Assembles all 16 builds with the repository's `build.sh`, into `B8Script-interpreters/testing/out-ev` |
| `test_events.py` | The event tests on `ref_events.py` and every build, then the whole existing suite on every build |
| `test_programs_ev.py` | The five rewritten programs on `ref_events.py`, against the originals |
| `bench.py`, `report.py` | The eight speed runs on any builds, and the tables of `checked-unchecked.md` |
| `checked-unchecked.md`, `.json` | Checked against unchecked, every CPU and tier, on the existing builds |
| `programs/` | TINYBAS, TETRIS, LIFE, MASTER and IDOL rewritten with events (`.TXT` and the stripped `.B8S`) |

To run it all:

```bash
experiments/events/build_ev.sh
```

```bash
cd experiments/events && python3 test_events.py ../../B8Script-interpreters/testing/out-ev
```

```bash
cd experiments/events && python3 test_programs_ev.py
```

## The design as built

`[` and a digit 0–3 gives the rest of the block, up to its `]`, to that event: `[2 "/|"$]`. `[d]` with nothing in it
clears the event. The skipper needed nothing: it counts `[` and `]` and never looks at the digit (tested, including
`[` and a digit inside skipped text).

| Event | Fires | Gets | Its `]` |
|---|---|---|---|
| `[0` error | A checked build's error, except B (a break). Both stacks are cleared, then the place and the code pushed | `( addr code -- )` | Ends the program, running `[2` |
| `[1` break | Ctrl-C at the break poll, or while `?` waits | nothing; leaves `( -- f )` | f = 0 ends the program, running `[2`; otherwise it carries on |
| `[2` end | Every ending: the NUL at the end of the text, `\` with no closer, a stop by Ctrl-C, a stop by an error (after its report) | nothing; both stacks are cleared | Ends the program |
| `[3` idle | Each pass of `0?`'s wait with no key (about once a millisecond on the builds). Not `n?`, not `n~?` | nothing | Goes back to the `?` |

`[4` to `[9` are reserved: a checked build stops with W, as `[` and a digit did before; an unchecked one takes them as
`[` and a space, an anonymous block, as before. An unchecked build accepts `[0` and never runs it.

**How a body is run.** Each event has a 16-bit cell in the letter page's gaps: on the Z80, `LET+3Eh` for `[0` and
`LET+74h` to `+79h` for the others; on the 6502 with its stack in pages 2-3, low bytes at `LET+3Ah`–`3Dh` and high
bytes at `LET+74h`–`77h`; on the zero-page 6502, `LET+38h` to `+3Fh` in a row (its checked build's PEND moves to
`LET+7Eh` to make room). A body is called with three entries on the return stack: where to carry on, the body, and the
address of a stub, one of three NUL bytes in the image. The body's `]` returns to the stub; the inner loop reaches the
NUL and goes to the ending routine, as for any NUL, and the ending routine tells the stubs apart by the IP. The break
and idle stubs put the body back in its cell and carry on; `[1`'s takes the flag first. `[0` and `[2` push only the
end stub: they never come back.

**Safe moments.** A body starts only between commands: at the break poll (the same 1-in-256 poll on a word call,
`{` and a true `)` as the break key, and at `?`), at an ending, or after `?` has been abandoned. When `[1` or `[3`
fires inside `?`, the native routine is left first: the IP goes back onto the `?` and its count is put back on the
stack, so the `?` runs again from the start when the body returns. Nothing is called from inside a native routine.

**Re-entry.** While a body runs, its own cell is clear, so that event behaves as unset: a Ctrl-C inside `[1`'s body
stops the program, `0?` inside `[3`'s body just waits. `[2` also clears `[1` and the break-off cell, so a Ctrl-C during
`[2` stops at once.

**Ctrl-C with `[1` set** works like Ctrl-C with the break-off cell set: the build waits about 250 ms for one more key.
A second Ctrl-C stops the program; any other key is kept for the next `?`; then `[1` runs. If the break-off cell is
also set, it wins: the program gets key 3, and `[1` doesn't run.

## Size

Bytes, `ANSI = 0`. The goal is 2,048 bytes for the checked small and base runners.

| CPU | Tier | Unchecked | With events | Checked | With events | Checked with events against 2,048 |
|---|---|---|---|---|---|---|
| Z80 | small | 850 | 1,104 (+254) | 1,223 | 1,513 (+290) | 535 under |
| Z80 | base | 1,069 | 1,323 (+254) | 1,409 | 1,699 (+290) | 349 under |
| Z80 CP/M | small | 1,014 | 1,279 (+265) | 1,409 | 1,711 (+302) | 337 under |
| Z80 CP/M | base | 1,251 | 1,516 (+265) | 1,594 | 1,896 (+302) | 152 under |
| 6502, stack in pages 2-3 | small | 1,237 | 1,485 (+248) | 1,757 | 2,041 (+284) | 7 under |
| 6502, stack in pages 2-3 | base | 1,574 | 1,819 (+245) | 2,018 | 2,302 (+284) | **254 over** |
| 6502, stack in zero page | small | 1,201 | 1,442 (+241) | 1,736 | 2,012 (+276) | 36 under |
| 6502, stack in zero page | base | 1,532 | 1,773 (+241) | 1,997 | 2,273 (+276) | **225 over** |

The events cost about 250 bytes unchecked and 285 checked on every CPU. Every checked small and base runner stays
under 2,048 except the 6502 base builds, which were already at 1,997 and 2,018: they go 225 and 254 over. The 6502
small checked builds keep 7 and 36 bytes. The CP/M sizes are the runner's code, as `sizes.py` counts it.

Where the bytes go, from the listings. On the Z80 the events block (the three stubs, the `[d` definition, the call,
the ending routine that tells the stubs apart, the end event, idle, the break from the poll and from inside `?`, and
in checked builds the error event) is 277 bytes checked and 237 unchecked; the hooks in the existing code (the
`[`-digit jump, the idle test in `?`, Ctrl-C's look at `[1`, the jump from the error report, the ending jumps, the
unchecked start-up's call to clear the cells) are 13 and 17. The 6502s are alike: a block of 257–259 bytes checked
and 216–230 unchecked, hooks of 19–25.

**8080, 6809, the fast tier (estimates, not built).** The 8080 code for the Z80's interpreter runs about 11% larger
(940 against 850 unchecked small, 1,360 against 1,223 checked small); the 6809's about 6% larger. Scaled from the Z80:

| Build | Today | Estimate with events | Under 2,048? |
|---|---|---|---|
| 8080 small, checked | 1,360 | about 1,680 | yes |
| 8080 base, checked | 1,526 | about 1,850 | yes |
| 6809 small, checked | 1,299 | about 1,610 | yes |
| 6809 base, checked | 1,419 | about 1,730 | yes |

The fast tiers would take about the same 250–300 bytes and have no size goal. Windows has none either; its x86 code
for the events would be about the same size again.

## Speed

What the events cost a program that defines none, on the Z80 small and base builds: the eight runs of
`docs/benchmarks.md` (`bench.py`, clock ticks, every output equal to `ref.py`'s), each original against its copy with
events.

| Run | small (original, events − original) | small, checked (original, events − original) | base (original, events − original) | base, checked (original, events − original) |
|---|---|---|---|---|
| SIEVE | 109,420,220 (+132) | 175,272,131 (+57) | 91,576,139 (+132) | 168,158,589 (+57) |
| PI | 310,951,371 (+132) | 429,110,352 (+57) | 257,077,968 (+132) | 397,507,487 (+57) |
| MANDEL | 162,346,751 (+132) | 250,224,946 (+57) | 119,542,228 (+132) | 231,167,918 (+57) |
| TINYBAS | 57,499,086 (+232) | 83,324,466 (+157) | 42,121,760 (+232) | 72,859,737 (+157) |
| ROBOTS | 527,183,863 (+132) | 732,065,777 (+57) | 354,595,395 (+132) | 595,327,447 (+57) |
| REVERSI | 666,046,611 (+132) | 953,161,072 (+57) | 445,883,541 (+132) | 796,116,708 (+57) |
| QUBIC | 224,393,057 (+132) | 338,668,489 (+57) | 181,244,250 (+132) | 312,721,117 (+57) |
| TETRIS | 37,648,299 (+132) | 52,705,951 (+57) | 25,791,819 (+132) | 44,083,129 (+57) |

The cost is a fixed handful of ticks a run, not a percentage: 132 on the unchecked builds (the start-up's clearing of
three cells, and the look at `[2` at the end) and 57 on the checked ones (whose start-up already clears the letter
page). Tiny BASIC's session pays 100 more, which I didn't trace further; it is 0.0002% of the run. Nothing was added to
the inner loop or to any command a program uses: the break poll, `?` and the endings are only reached through paths
that were already there. Command for command, a program that defines no events runs at the same speed.

## Checked against unchecked

Measured on the existing builds, unchanged, with `bench.py`: the eight runs on every CPU the harnesses run (Z80,
8080, both 6502s, 6809, Windows), small, base and fast, checked and unchecked: 288 runs, every one equal to
`ref.py`'s output. The tables are in `checked-unchecked.md`, the counts in `checked-unchecked.json`.

How much longer a checked build takes than an unchecked one, the range over the eight runs:

| Tier | Z80 | 8080 | 6502 | 6502 zp | 6809 | Windows |
|---|---|---|---|---|---|---|
| small | 1.38–1.60× | 1.42–1.65× | 1.14–1.22× | 1.16–1.26× | 1.30–1.43× | 1.39–1.62× |
| base | 1.55–1.93× | 1.58–2.00× | 1.26–1.51× | 1.29–1.54× | 1.46–1.88× | 1.68–1.94× |
| fast | 1.83–2.55× | 1.91–2.79× | 1.36–1.72× | 1.41–1.85× | 2.05–2.93× | 2.70–3.28× |

The small tier is the cost of checking alone. The unchecked base and fast builds also fuse a variable with the `@`,
`!` or `^` after it, which a checked build can't do, so those rows are both together. On the Z80 the two were taken
apart with scratch builds that leave the fusion out:

| Tier | Checking alone | What fusion buys |
|---|---|---|
| small | 1.38–1.60× | (none) |
| base | 1.42–1.64× | 1.09–1.20× |
| fast | 1.78–2.42× | 1.03–1.09× |

So the fused variables are a small part of what an unchecked build gains: 9–20% on base, 3–9% on fast. Nearly all of
the gap is the checking itself. The 6502s pay least for it (its checks are cheap against its slow commands), the fast
tiers most (their commands are so short that the per-character test is a large share of each).
## The programs

`programs/` holds the five rewrites. Each is tested on `ref_events.py` by `test_programs_ev.py`, beside the original.

| Program | What changed | Stripped size, before → after |
|---|---|---|
| TINYBAS | Ctrl-C stops a BASIC program and returns to the prompt through `[1 r@k! 1]` (k = r, 1 while a program runs); GOTO and the line ends look at k. Ctrl-B, the K word and its every-16th-line poll are gone. Two quick presses still end Tiny BASIC | 3,833 → 3,800 (−33) |
| TETRIS | The cursor is shown again in `[2 "/|"$]`, so it comes back however the game ends: q, Ctrl-C, an error | 1,273 → 1,276 (+3) |
| LIFE | The generations run in `[3 k@200<( P G 1k^; 0)]` while a plain `0?;` waits | 322 → 323 (+1) |
| MASTER | K's counting loop is `[3 1r^;]`, and each K is a plain `0?` | 598 → 591 (−7) |
| IDOL | Once a game is on, `[1 72Z 22 1Y "Quit? (y//n) "$ 0? 34Z 16Z 121-]`: Ctrl-C shows the save code and asks; y ends, anything else goes on | 13,568 → 13,608 (+40) |

What the tests check:

- **TINYBAS:** all of `test_tinybas.py`'s sessions, checked and unchecked. Those without Ctrl-B print exactly what the
  original prints. In those with Ctrl-B, Ctrl-C takes its place, pressed a little after RUN, and the output is the
  original's except the line a BREAK names and a number printed right after it (how far the loop got, which depends
  on when the key is seen). Then: Ctrl-C at the
  prompt does nothing; one Ctrl-C stops a loop and the prompt works; two end Tiny BASIC.
- **TETRIS:** `test_games.py`'s game prints exactly what the original prints; a Ctrl-C mid-game still ends with the
  cursor shown.
- **LIFE:** with n waits and a key, the rewrite prints what the original prints with n − 1 (the original runs a
  generation, then looks; the rewrite looks first).
- **MASTER:** `test_games.py`'s games, with a NUL before each key, print what the original prints: K counted one per
  look with no key, idle counts one per wait with no key. A longer wait gives another code.
- **IDOL:** `test_games.py`'s 19 games print exactly what the original prints; Ctrl-C in a game shows the same save
  code as v, n carries on, y ends; Ctrl-C on the title stops at once.

## What was run, and the results

| What | Result |
|---|---|
| `test_events.py` on `ref_events.py` (64 cases) | PASS |
| `test_events.py` on the 8 Z80 builds: the cases, then `run_tests.py`'s whole suite (Tiny BASIC and the break tests included) | PASS on all 8 |
| `test_events.py` on the 8 6502 builds (both interpreters), the same | PASS on all 8 |
| `gamecheck.py` on all 16 builds: 55 programs each, against `ref.py` | all match |
| `chktab.py` (Z80), `chktab6502.py`, `chkbr6502.py` | ok on every build; 0 bad branches |
| `build_ev.sh` again into a clean folder | all 16 images identical to the tested ones |
| `test_programs_ev.py`: the five rewrites against the originals | PASS (each program run on its own) |
| `bench.py` on the Z80 originals and copies (64 runs) and on every existing build (288 runs) | every output equal to `ref.py`'s |

### Across the corpus (estimated, not rewritten)

**The 23 Random-kit programs** (22 games and the tweet REVERSE). The kit's `[K0 1(;1r^;1?:0=)]` (18 bytes) becomes
`[3 1r^;]` (8 as `b8strip.py` writes it), and each call of K becomes `0?`, one byte more. MASTER, rewritten, came out
at the estimate.

| Program | Size | What it has | Bytes saved |
|---|---|---|---|
| BATTLE | 2872 | K def, 2 calls | 8 |
| BREAKOUT | 1198 | K def, 2 calls | 8 |
| CONNECT4 | 748 | K def, 2 calls | 8 |
| DUNGEON | 1893 | K def, 2 calls | 8 |
| FIFTEEN | 1028 | K def, 3 calls | 7 |
| G2048 | 1454 | K def, 2 calls | 8 |
| GREED | 1108 | K def, 2 calls | 8 |
| HANGMAN | 792 | K def, 3 calls | 7 |
| IDOL | 13568 | inline loop x1 | 5 |
| KLONDIKE | 2228 | K def, 2 calls | 8 |
| LIGHTS | 1136 | K def, 2 calls | 8 |
| MASTER | 598 | K def, 3 calls | 7 |
| MAZE3D | 2229 | K def, 2 calls | 8 |
| MERCHANT | 1807 | K def, 5 calls | 5 |
| MINES | 1328 | K def, 2 calls | 8 |
| NIBBLE | 2490 | K def, 2 calls | 8 |
| QUBIC | 1710 | K def, 2 calls | 8 |
| REVERSI | 1945 | K def, 3 calls | 7 |
| ROBOTS | 1481 | K def, 2 calls | 8 |
| SUPERTRK | 3959 | K def, 5 calls | 5 |
| TETRIS | 1273 | K def, 2 calls | 8 |
| WUMPUS | 2484 | K def, 1 calls | 9 |
| REVERSE | 275 | K def (drops key), 1 calls | 10 |
| **Total** | | | **174** |

About 7–8 bytes a program, 174 in all. IDOL has the loop written out once, not the kit; REVERSE's K drops the key, so its call becomes `0?;`. K calls were counted as the letter K outside strings, so a program that uses K some other way would be overcounted.

**The count-until-key loops.** Thirteen programs count in a loop of their own until a key comes: LIFE (rewritten
above, +1) and twelve tweets. The prompt counted 14; the 14th may be MON's stop-on-key test in its dump, which isn't a
wait and which idle can't replace. Tweets stay as they are; this is only whether the idle version would still fit,
the size counted as `test_tweets.py` counts it (the `.B8S` file's length). Each idle version was run on
`ref_events.py` with a few keys and runs without an error.

| Tweet | Limit | Loop today | Idle version | Size today → idle |
|---|---|---|---|---|
| HILO | 140 | `0 1(1+127&1?0=)s!` | `[3s@1+127&s!]0?;` | 138 → 137 |
| HURKLE | 140 | `1:(1+100/%;1?0=)` | `[31q^;]0?;q@100/%;` | 137 → 139 |
| LIGHTR14 | 140 | `1(8+25/%;:QT1?0=);` | `;[3q@8+25/%;:q!QT]0?;` | 137 → 140 |
| NIM | 140 | `0 1(1+1?0=)7&` | `[31q^;]0?;q@7&` | 136 → 137 |
| PIG | 140 | `0 0 1(;1+:5>(;0 0)1?:0=)104=%1+d!` | `[3q@1+:5>(;0 0)q!]0?104=q@1+d!` | 136 → 133 |
| REFLEX | 140 | `[W0 1(1+1?0=)]` | `[31q^;][W0q!0?;q@]` | 136 → 140 |
| SIMON | 140 | `0 1(1+1?0=)s!` | `[31s^;]0?;` | 136 → 133 |
| BLACKJCK | 280 | `0 1(1+1?0=)r!` | `[31r^;]0?;` | 268 → 265 |
| HANGMN28 | 280 | `0 1(1+1?0=)7&` | `[31q^;]0?;q@7&` | 267 → 268 |
| HOPPER | 280 | `0 1(1+1?0=)` | `[31q^;]0?;q@` | 273 → 274 |
| MASTER28 | 280 | `0 1(1+1?0=)r!` | `[31r^;]0?;` | 271 → 268 |
| MAZE | 280 | `0 1(1+1?0=)r!` | `[31r^;]0?;` | 274 → 271 |
| REVERSE (Random kit) | 280 | `[K0 1(;1r^;1?:0=);]` and `K` | `[31r^;]` and `0?;` | 275 → 265 |

Every one still fits. In total the twelve come out 4 bytes smaller. The idle version only wins where the count goes
straight into a variable (`0 1(1+1?0=)r!` → `[31r^;]0?;`, −3); where the count is used on the stack it costs a byte or
two, as the body can't leave anything on the stack.

## Awkward points

1. **A body can't use the stack below it.** `[3`'s body runs with `?`'s count on top of the stack, and `[1`'s with
   whatever the program had there when the key was seen. A loop that kept its state on the stack (LIGHTR14's lights,
   the tweets' counters) must move it to a variable to use idle.
2. **Idle counts time, not looks.** On the builds `[3` fires about once a millisecond of waiting, where K's loop
   counted every look (thousands a second). A seed from a human's press still varies over hundreds of values; REFLEX's
   score would change scale.
3. **A key typed before the wait** is taken at once and idle never runs: MASTER's r doesn't move if the key was already
   there. The original K counted one first. Tests feed a NUL to stand for a wait with no key.
4. **`[0` and `[2` stay cleared after they run** (they never return, so nothing puts them back). A program that
   recovers from an error by calling back into itself must give `[0` its body again. `test_events.py` checks both.
5. **A body that redefines its own event loses**: `[1` and `[3` put their body back when they return, over what the
   body gave. To change `[3` from inside `[3`, clear it with `[3]`... which is also undone. Defining another event's
   body works.
6. **Ctrl-C with `[1` set waits 250 ms** for a second press before the body runs, as the break-off cell does today.
7. **`[2` clears both stacks**, so a program's leftovers at a normal end are gone before `[2` runs, and the CP/M
   editor build's look at the stack after a run (Phase B) would need a decision.
8. **A line read interrupted by `[1`** (`n~?` while Ctrl-C is pressed) starts again empty, but the characters already
   echoed stay on the screen. Tiny BASIC's prompt shows this: Ctrl-C there drops what was typed.
9. **The existing `brack` test** in `run_tests.py` uses `[1 0#]` as an anonymous block in an unchecked build; with
   events that is a break event. `test_events.py` runs it with `[5` instead.
10. **`b8strip.py` keeps a space after `[3`** when the body starts with a digit (`[3 1r^;]`): it doesn't know that
    `[` takes one digit. Writing `[31r^;]` by hand works and saves the byte.
11. **LIFE's 200-generation limit** now means it stops changing after 200 and waits for a key, instead of ending.
12. **Tiny BASIC's BREAK is a little later** than with Ctrl-B: the key is seen at a break poll (1 in 256) and acted on
    at the next line end or GOTO, where Ctrl-B was looked for every 16th line. In use, both are instant.
13. **IDOL's `[1` can fire mid-draw** (the break poll can land inside a message being built). It shows the save code
    over whatever was half drawn, and the redraw after n is only the command line. Ctrl-C at the wait for a command,
    the usual case, is clean.
14. **A long line read broken by `[1`.** Both CPUs clamp `n~?`'s count to 127 in place, so after a break inside
    `200~?` the `?` runs again as `127~?`. Lines are at most 127 characters anyway.
15. **A `[1` body that leaves no flag** underflows: the checked builds report it, but the 6502 unchecked builds read a
    byte of zero page as the flag, as any underflow does there.
16. **The stubs must share a page**, as the ending routines check the page once for all three. They do in all 16 builds
    (checked in the listings), but nothing stops a later change from splitting them: the Z80 copy works out
    `EVPAGE` and no check reads it. Phase B should make it a build check, as `chktab.py` does for the page split.
17. **The fast tiers are untouched.** Their own ending (`fnul` on the 6502) still exits directly; Phase B would hook
    it the same way.
