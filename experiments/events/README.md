# Events, a trial

Four numbered events (`[0` error, `[1` break, `[2` end, `[3` idle) were built into copies of the Z80 and 6502
interpreters and of `ref.py`, measured, and tried in five programs. Robb adopted them (2026-12-13). They are now in
the spec ([Events](../../docs/b8script.md#events)), in every interpreter, and in `ref.py`. The copies are gone; this is
the record of what the trial found.

What changed between the trial and the adopted design: `[0` stays set after it runs (an error in `[0`'s own text
doesn't run it again); `b8strip.py` knows `[` takes one digit, so it writes `[31r^;]`; a `?` that `[1` interrupts runs
again with the count it started with; the stubs' page is a build check; and the fast tiers and the editor builds have
the events too.

## Size

Bytes, `ANSI = 0`, the trial's copies against the builds of the time. The goal was 2,048 bytes for the checked small
and base runners.

| CPU | Tier | Unchecked | With events | Checked | With events |
|---|---|---|---|---|---|
| Z80 | small | 850 | 1,104 (+254) | 1,223 | 1,513 (+290) |
| Z80 | base | 1,069 | 1,323 (+254) | 1,409 | 1,699 (+290) |
| Z80 CP/M | small | 1,014 | 1,279 (+265) | 1,409 | 1,711 (+302) |
| Z80 CP/M | base | 1,251 | 1,516 (+265) | 1,594 | 1,896 (+302) |
| 6502, stack in pages 2-3 | small | 1,237 | 1,485 (+248) | 1,757 | 2,041 (+284) |
| 6502, stack in pages 2-3 | base | 1,574 | 1,819 (+245) | 2,018 | 2,302 (+284) |
| 6502, stack in zero page | small | 1,201 | 1,442 (+241) | 1,736 | 2,012 (+276) |
| 6502, stack in zero page | base | 1,532 | 1,773 (+241) | 1,997 | 2,273 (+276) |

On the Z80 the events block was 277 bytes checked and 237 unchecked, and the hooks in the existing code 13 and 17;
the 6502s were alike. The sizes of the adopted builds are in `B8Script-interpreters/README.md`.

## Speed

A program that defines no events pays a fixed handful of clock ticks a run, not a percentage: on the Z80 small and
base builds, 132 ticks unchecked and 57 checked over each of the eight standard runs (232 and 157 for the Tiny BASIC
session). Nothing was added to the inner loop or to any command.

## Checked against unchecked

The eight standard runs on every CPU, tier, checked and unchecked: 288 runs, every one equal to `ref.py`'s output.
The tables are in [checked-unchecked.md](checked-unchecked.md). How much longer a checked build takes:

| Tier | Z80 | 8080 | 6502 | 6502 zp | 6809 | Windows |
|---|---|---|---|---|---|---|
| small | 1.38–1.60× | 1.42–1.65× | 1.14–1.22× | 1.16–1.26× | 1.30–1.43× | 1.39–1.62× |
| base | 1.55–1.93× | 1.58–2.00× | 1.26–1.51× | 1.29–1.54× | 1.46–1.88× | 1.68–1.94× |
| fast | 1.83–2.55× | 1.91–2.79× | 1.36–1.72× | 1.41–1.85× | 2.05–2.93× | 2.70–3.28× |

The unchecked base and fast builds also fuse a variable with the `@`, `!` or `^` after it. On the Z80, scratch
builds without the fusion split the two: checking alone is 1.38–1.60× (small), 1.42–1.64× (base) and 1.78–2.42×
(fast); the fusion buys 1.09–1.20× on base and 1.03–1.09× on fast. Nearly all of the gap is the checking itself.

## The programs

`programs/` holds the five rewrites, as the trial made them (TINYBAS's still sets its memory limit by hand). The
programs in `games/` and `programs/` stay as they were.

| Program | What changed | Stripped size, before → after |
|---|---|---|
| TINYBAS | Ctrl-C stops a BASIC program and returns to the prompt through `[1`; Ctrl-B and its poll are gone | 3,833 → 3,800 (−33) |
| TETRIS | The cursor is shown again in `[2 "/|"$]`, however the game ends | 1,273 → 1,276 (+3) |
| LIFE | The generations run in `[3` while a plain `0?;` waits | 322 → 323 (+1) |
| MASTER | K's counting loop is `[3 1r^;]`, and each K is a plain `0?` | 598 → 590 (−8) |
| IDOL | Ctrl-C in a game shows the save code and asks whether to quit | 13,568 → 13,607 (+39) |

Each printed what the original prints, keystroke for keystroke, where the change allows (the exceptions: when a break
is seen, and idle counting waits rather than looks).

**Across the corpus (estimated).** The Random kit's K becomes `[3 1r^;]`: about 7–8 bytes saved a program, 174 over
the 23 programs that carry it. Twelve tweets count in a loop until a key comes; with idle every one still fits, 4
bytes smaller in all. The idle version wins where the count goes straight into a variable, and costs a byte or two
where it is used on the stack, since a body can't leave anything there.

## Points the trial raised

- A body starts with the stacks as they were and must leave them so: state kept on the stack (a tweet's counter) must
  move to a variable to use idle.
- Idle counts time (about once a millisecond of waiting), not looks; a key typed before the wait is taken at once and
  idle never runs.
- A line read interrupted by `[1` starts again empty, but what was echoed stays on the screen.
- Ctrl-C with `[1` set waits about 250 ms for a second press before the body runs, as the break-off cell does.
