# Roadmap

The work ahead. The coordinator keeps it current: a line moves when a stage lands or is planned, or an idea is decided
or closed.

## Running now

Nothing.

## Next

- **Events, a trial** ([prompts/events-trial.md](prompts/events-trial.md)): `[0` error, `[1` break, `[2` end, `[3` idle,
  built in copies of the Z80 and 6502 interpreters in `experiments/events/`, measured against the 2 KB goal, tried in
  five programs; plus the speed cost of checking. The stage stops with the results; only on Robb's word does it make
  the events permanent (spec, every interpreter, full test run). Opus, high.

## Known

Small items, none of them language changes.

| Item | Where it stands |
|---|---|
| **Speed ratios** | Not re-measured since PR 54 (`^`/`~`) and PR 53 (case ladder); [benchmarks.md](../docs/benchmarks.md) says so. Re-measure when convenient |
| **6809 fast build size** | Fusing `^` with each variable (PR 54) added about 702 bytes to the 6809 fast builds (the 6502 fast +260, the Windows fast .EXEs +512 to +1024). Decide whether the fusion is worth it there, or fuse less |
| **8080 fast checked build, `ANSI = 0`** | One page bigger (4,608 → 4,864) since the case ladder: the ladder's separate drop (`fs_brk`, 12 bytes) overshoots the table's page boundary by 4. Either share the drop with the false `)` again (costs that build's false `)` a `JM`) or find 4 bytes elsewhere |
| **IDOL save codes** | Codes saved before PR 54 no longer load: the save scrambling changed from XOR to `r − v` (both undo themselves) |
| **A fast XOR in machine code** | For XOR-heavy programs (XOR sprites, xorshift, CRCs), the Math kit's `X` word costs about 10 dispatches. On the Z80 and 8080 the same job is 11 bytes of machine code, checked in a Z80 emulator, not yet inside the interpreter: `12_:x! `D1E1C17DA96F7CA867E5D5 ;  [Xx@`]` (pop the return address, pop b and a, XOR the bytes, push the result, push the return address). Other CPUs need their own bytes |

## Decided, not built

Nothing.

## Ideas

Under discussion, nothing decided unless the note says so:

- [rethink.md](rethink.md): what B8Script lacks, gap by gap.
- [system.md](system.md): system values and error recovery.
- [overrides.md](overrides.md): overridable commands and events, `[` + punctuation.

## Landed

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
