# Roadmap

The work ahead. The coordinator keeps it current: a line moves when a stage lands or is planned, or an idea is decided
or closed.

## Running now

Nothing.

## Next

No stage planned.

## Known

Small items, none of them language changes.

| Item | Where it stands |
|---|---|
| **Speed ratios** | Not re-measured since PR 54 (`^`/`~`) and PR 53 (case ladder); [benchmarks.md](../docs/benchmarks.md) says so. Re-measure when convenient |
| **6809 fast build size** | Fusing `^` with each variable (PR 54) added about 702 bytes to the 6809 fast builds (the 6502 fast +260, the Windows fast .EXEs +512 to +1024). Decide whether the fusion is worth it there, or fuse less |
| **8080 fast checked build, `ANSI = 0`** | One page bigger (4,608 → 4,864) since the case ladder: the ladder's separate drop (`fs_brk`, 12 bytes) overshoots the table's page boundary by 4. Either share the drop with the false `)` again (costs that build's false `)` a `JM`) or find 4 bytes elsewhere |
| **TINYBAS follow-ups** | From PR 88 (`experiments/tinybas-opt/`). Bugs it shares with TBSPEED and TBSIZE: its memory limit 65024 is past the Z80 heap limit F000h; RND(0) relies on dividing by 0; a direct-mode GOSUB/RETURN leaves the running flag set; `STEP 0` loops for ever; `RUN n` ignores n. The checked-clean fixes (divide, RND(0), FOR with no variable) and several byte savings could flow back without changing output. Robb to decide |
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

- 2026-12-13: PR 88, Tiny BASIC rewritten two ways in `experiments/tinybas-opt/`: TBSPEED (sieve 3.0× as fast, 4,584
  bytes less for BASIC) and TBSIZE (2,343 bytes, 38% smaller, about 22× as slow); `test_tinybas.py`; tricks in
  idioms.md.
- 2026-12-12: PR 85, the rethink notes split (rethink.md covers only the gaps; system.md added). PR 84, the Locals kit
  (V) in idioms.md. PR 83, TRADER becomes MERCHANT; Idol is the Space Trader.
