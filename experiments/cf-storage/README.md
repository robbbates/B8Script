# CompactFlash storage

The kit designed in [notes/storage.md](../../notes/storage.md), built and tested: numbered 512-byte sectors on a CF card
in 8-bit IDE mode, as three words. An experiment until Robb decides where it goes.

| Word | Effect | Does |
|---|---|---|
| `E` Init | `( -- err )` | 8-bit mode (features 01h, command EFh); 0, or the error register |
| `G` Read | `( buf n -- err )` | Sector n into the 512 bytes at buf (command 20h) |
| `P` Write | `( buf n -- err )` | The 512 bytes at buf into sector n (command 30h) |

n is read unsigned, 0 to 65535. err is 0 or the card's error register: 10h (ID not found) for a sector past the end,
04h (aborted) for a command it refused.

## The files

| File | What it is |
|---|---|
| `CFAMEM.TXT` | Kit A, memory-mapped (6502, 6809): all B8Script, the registers read with `,` and written with `.` |
| `CFAPORT.TXT` | Kit A, I/O ports (Z80, 8080): the same, through the two 8080-code gateways of the design |
| `CFBZ80.TXT`, `CFB8080.TXT` | Kit B: CFAPORT with the 512-byte loops in machine code (`INIR`/`OTIR`; a loop whose jumps are stored after loading) |
| `CFB6502.TXT`, `CFB6809.TXT` | Kit B: CFAMEM with the loops in machine code (relative branches) |
| `*.B8S` | Each kit stripped, made by `b8strip.py` (the test makes them afresh each run) |
| `cfmodel.py` | The card: eight registers, BSY, DRQ, ERR, the three commands, and an image of sectors. `python3 cfmodel.py` checks it by hand |
| `test_cf.py` | The tests and the measurements |

## The letters

`E` `G` `P` are the three words; `T` (read a register), `C` (write one) and `Z` (run a command) are helpers. Variables:
`b` the base; `p` scratch, and `e` in kit A; `i` and `o` the port gateways; `x` and `y` kit B's code.

They were chosen to load beside the common kits and MON: `E`, `G` and `Z` belong to no kit, and `C`, `P` and `T` are the
CP/M kit's (a CP/M machine reaches its card through the BDOS, so the two never meet). MON uses `B D H L Q W X Y`, none
of them. The only clash is with the Double kit (`P`, `C`, `T`). Every letter is open: change them all together.

## How the kits work

Every kit has the same B8Script protocol. `Z ( n cmd -- status )` waits while BSY, writes features 01h, a count of 1,
the LBA (n's two bytes, then 0, then E0h for LBA mode and drive 0) and the command, and waits while BSY again. `G` and
`P` check ERR, wait for DRQ, move the 512 bytes, and `P` waits while BSY once more as the card writes.

- **n's high byte** is read from memory (`:p!` then `p1+,`), so 40000 is sector 40000 and not a negative number.
- **Features 01h goes with every command**, not only EFh, so `E` needs no code of its own. A card reads the features
  register only for commands that take it; 20h and 30h don't.
- **The Out gateway needs a cell under the byte.** It pops the byte, and on return the interpreter pops the next cell as
  TOS, so a byte alone on the stack is an underflow (a checked build stops with `s`). The kit always leaves one: `n` or
  the cell under it in `Z`, a spare `0` in `E` and before `P`'s loop. The design's table gives the effect as
  `( byte -- )`, which is right only with that cell.
- **Kit B's code takes what fits each CPU.** The Z80 and 8080 code take buf and leave buf+512, with the data port stored
  into the code once, at load. The 6502 code takes nothing from the data stack, since the two 6502 interpreters keep it
  differently: `G` and `P` store buf and buf+256 into the code before each call, and the data register's address is
  stored once at load. The 6809 code takes buf and the data register from the stack.
- **A checked build and memory-mapped registers.** `.` stops with `O` outside the program's space, which ends at the
  heap limit. The tests put the card at D000h, below every build's limit. On a machine whose I/O is above the limit,
  kit A runs only on an unchecked build. Kit B's loops are machine code, never checked, but `T`'s writes are still `.`.

## Tests

```
python3 test_cf.py           # every kit on ref.py and on the Z80, 8080, 6502 and 6809 builds (about 2 minutes)
python3 test_cf.py ref z80   # only some: ref, z80, 8080, 6502, 6809
python3 test_cf.py time      # the sizes and the Z80 and 8080 timings
```

The builds come from `B8Script-interpreters/testing` (`out/`), base tier, generic, checked and unchecked:

```
cd B8Script-interpreters/testing
VARIANTS=$'0 0\n0 1' ./build.sh Z80 ../z80/b8s-z80.asm out/z80
VARIANTS=$'0 0\n0 1' ./build.sh I8080 ../8080/b8s-8080.asm out/8080
VARIANTS=$'0 0\n0 1' ./build.sh C6502 ../6502/b8s-6502.asm out/6502
VARIANTS=$'0 0\n0 1' ./build.sh C6502 ../6502/b8s-6502-zp.asm out/6502
VARIANTS=$'0 0\n0 1' ./build.sh M6809 ../6809/b8s-6809.asm out/6809
```

Each run is the kit and then the same test: Init; sectors 0, 1, 7, 300 and 40000 written with a pattern (byte i of
sector n is 3i+n) and read back, each compared in B8Script; sector 5, never written, read as the fill (E5h); and a read
and a write of sector 60000, past the card's 50000. The output must match, the card's image must hold exactly the five
patterns, and the model must have seen no protocol fault: no register touched while BSY, no data moved without DRQ or
before 8-bit mode, a count of 1, LBA mode. The card starts busy, as after power-up, and stays busy for two status reads
after each command.

| Where | How the card is reached | Kits | Builds |
|---|---|---|---|
| `ref.py` | A subclass sends `,` and `.` at D000h–D007h to the model | CFAMEM | unchecked, checked |
| Z80, 8080 | `set_input_callback` and `set_output_callback` at ports 10h–17h | CFAPORT, CFBZ80 or CFB8080 | base, generic, unchecked and checked |
| 6502 | py65's `ObservableMemory` at D000h–D007h | CFAMEM, CFB6502 | both interpreters, unchecked and checked |
| 6809 | The MC6809 memory's byte callbacks at D000h–D007h | CFAMEM, CFB6809 | unchecked, checked |

All 22 runs pass. Also checked: every code allocation holds its bytes and the loader's RET, and each guard stops its kit
on the wrong CPU with its message (on `ref.py`, and the Z80 and 8080 kits B on each other's build).

**Stack depth** (ref.py, CFAMEM, the test above): at most 6 data cells and 5 return-stack entries, 4 data cells above
`G`'s and `P`'s two arguments.

## Size

Stripped bytes of each `.B8S`, and the bytes it allocates for code, each with its RET:

| Kit | Stripped | Code on the heap | Total |
|---|---|---|---|
| CFAMEM (A) | 225 | 0 | 225 |
| CFAPORT (A) | 346 | 16 | 362 |
| CFBZ80 (B) | 355 | 44 | 399 |
| CFB8080 (B) | 423 | 60 | 483 |
| CFB6502 (B) | 380 | 42 | 422 |
| CFB6809 (B) | 338 | 50 | 388 |

Every kit but CFAMEM starts with a guard that stops it on the wrong CPU: 53 bytes in CFAPORT, 36 to 38 in kits B.
Comments cost nothing once stripped.

## Speed

Clock cycles for one sector, on the unchecked base builds, measured as a run that calls `G` or `P` less one that
pushes and drops the same two cells. The card answers at once, so each wait reads the status once; a real card's
busy time comes on top.

| CPU | Kit | Read | Write | Read at 4 MHz | At 7.3728 MHz |
|---|---|---|---|---|---|
| Z80 | A (CFAPORT) | 1,292,229 | 1,300,112 | 0.32 s | 0.18 s |
| Z80 | B (CFBZ80) | 53,477 | 58,366 | 13 ms | 7 ms |
| 8080 | A (CFAPORT) | 1,295,102 | 1,302,460 | 0.32 s | |
| 8080 | B (CFB8080) | 62,512 | 67,379 | 16 ms | |

Kit B is 24 times as fast as kit A on the Z80. Kit A's loop costs about 2,440 cycles a byte; INIR costs 21. In kit B
the loops are now the small part: `INIR` takes about 10,700 cycles of the 53,477, and the rest, about 43,000, is the
protocol in B8Script, seven register writes and a few status reads, each through a gateway. The 6502 and 6809 loops
are 14 and 15 cycles a byte by the datasheets (`LDA`, `STA`, the count, the branch).

## Open for Robb

- The letters (above).
- Whether kit B is worth carrying: 37 bytes more than kit A on the Z80 (121 on the 8080; 163 and 197 on the 6809 and
  6502, guard included), for a sector in 13 ms rather than 0.32 s at 4 MHz.
- Whether to speed up the protocol too: in kit B it is four fifths of a sector's time.
- Memory-mapped registers above the heap limit, on a checked build (above).
- The boot sector (in the design): not tried.
