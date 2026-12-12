# Follow-ups

Small items left open after the December 2026 rethink, none of them language changes. Moved here from [rethink.md](rethink.md), which now covers only what B8Script lacks.

| Item | Where it stands |
|---|---|
| **Speed ratios** | Not re-measured since PR 54 (`^`/`~`) and PR 53 (case ladder); [benchmarks.md](../docs/benchmarks.md) says so. Re-measure when convenient |
| **6809 fast build size** | Fusing `^` with each variable (PR 54) added about 702 bytes to the 6809 fast builds (the 6502 fast +260, the Windows fast .EXEs +512 to +1024). Decide whether the fusion is worth it there, or fuse less |
| **8080 fast checked build, `ANSI = 0`** | One page bigger (4,608 → 4,864) since the case ladder: the ladder's separate drop (`fs_brk`, 12 bytes) overshoots the table's page boundary by 4. Either share the drop with the false `)` again (costs that build's false `)` a `JM`) or find 4 bytes elsewhere |
| **IDOL save codes** | Codes saved before PR 54 no longer load: the save scrambling changed from XOR to `r − v` (both undo themselves) |
| **B8SIC's B8SCRIPT.COM** | Lives in the B8SIC repository and still runs the language from before the `)(` else, the case ladder, `^` and `~`. It needs a stage there, through the B8SIC coordinator, as do B8SIC's own `.b8a` scripts |
| **A fast XOR in machine code** | For XOR-heavy programs (XOR sprites, xorshift, CRCs), the Math kit's `X` word costs about 10 dispatches. On the Z80 and 8080 the same job is 11 bytes of machine code, checked in a Z80 emulator, not yet inside the interpreter: `12_:x! `D1E1C17DA96F7CA867E5D5 ;  [Xx@`]` (pop the return address, pop b and a, XOR the bytes, push the result, push the return address). Other CPUs need their own bytes |
