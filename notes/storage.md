# Storage: a CompactFlash kit

A design (Robb, 2026-12-18), built and tested in [experiments/cf-storage](../experiments/cf-storage/README.md). The aim is a minimal system for the smallest machines: the interpreter,
MON in two pages, and storage, so that programs and data last between power-ups. Storage is the one part missing.

## The card

A CompactFlash card in 8-bit IDE mode is the simplest storage there is: eight registers and 512-byte sectors.

| Register | Read | Write |
|---|---|---|
| base+0 | data | data |
| base+1 | error | features |
| base+2 | sector count | sector count |
| base+3, +4, +5 | LBA bits 0–7, 8–15, 16–23 | the same |
| base+6 | | LBA bits 24–27, with E0h: LBA mode, drive 0 |
| base+7 | status: BSY 80h, DRDY 40h, DRQ 08h, ERR 01h | command |

- **Once at the start:** features 01h, command EFh: 8-bit mode.
- **Read a sector:** wait while BSY; set the LBA and a count of 1; command 20h; wait while BSY, then for DRQ; read 512 bytes
  from the data register.
- **Write a sector:** the same with command 30h, writing the 512 bytes, then wait while BSY.
- ERR set after a command: the error register says why.

Where the registers are is the porter's: I/O ports on the Z80 and 8080 (base 10h on an RC2014-style CF module, say),
memory addresses on the 6502 and 6809. A kit has one base to set.

## The words

Like Forth's `BLOCK`, a program never sees the card, only numbered sectors. A sector is 512 bytes, two 256-byte pages.

| Word (letters to choose) | Effect | Does |
|---|---|---|
| Init | `( -- err )` | 8-bit mode; 0, or the error register |
| Read | `( buf n -- err )` | Sector n into the 512 bytes at buf |
| Write | `( buf n -- err )` | The 512 bytes at buf into sector n |

n is one cell: sectors 0 to 65535, 32 MB (LBA bits 16–27 are 0). Enough for a small machine; two cells would come with
the Double kit if ever wanted.

## Two ways to build it

**A. A B8Script kit with the hex loader** (Robb's question: if it is small, it goes in idioms.md, by
[Files under CP/M](../docs/idioms.md#files-under-cpm)). The loops and the protocol are B8Script; only the register access
differs by CPU:

- **6502, 6809 (memory-mapped):** no machine code at all. A register is read with `,` and written with `.` at base+r.
- **Z80, 8080 (ports):** two gateways in 8080 code (one copy serves both CPUs, as in the CP/M kit). The 8080 has only a
  fixed port in `IN` and `OUT`, so the kit stores the port into the instruction's second byte with `.` before each
  call: the kit lives in RAM, so the code can be changed.

| Gateway | Bytes | Effect |
|---|---|---|
| In | `DB pp D1 6F 26 00 E5 D5` (+ the loader's C9) | `( -- byte )`: IN pp, the byte becomes TOS. The port is byte 1 |
| Out | `E1 D1 7B D3 pp E9` (+ C9, unused) | `( byte -- )`: OUT pp; PCHL returns. The port is byte 4 |

Both keep BC, as the contract asks. The 512-byte loop is B8Script: slow (each byte is several commands and a call),
but a sector is still a fraction of a second.

**B. Machine code for the whole sector**, for speed:

- **Z80:** `INIR` / `OTIR` twice (256 bytes each): no jumps, so it can be loaded anywhere.
- **8080:** a counted loop needs absolute jumps; the kit loads the code, then stores the loop's address into the
  jump with `!` (the base is known once it is loaded).
- **6502, 6809:** relative branches, so a plain loop loads anywhere.

The stage builds both, A first, and measures each: kit size, and the time for a sector on the Z80 (clock cycles).

## A boot sector, perhaps

MON is 501 bytes, so it fits in one sector with its NUL. A small loader could read sector 0 into the heap and run it
(the eval idiom, `[X{]`), making MON the first thing a machine with a card runs. An idea for after the kit works.

## Testing

A Python model of the card: its registers, BSY and DRQ, the three commands, and an image of sectors. It is used:

- on `ref.py`, through a subclass that sends `,` and `.` at the register addresses to the model (kit A, memory-mapped);
- in `harness_z80.py`, through the `z80` module's `set_input_callback` and `set_output_callback` (kit A's gateways
  and kit B, on the Z80 and the 8080);
- in the 6502 and 6809 harnesses, through their memory hooks.

Each kit writes sectors, reads them back, and checks the image; a read of a sector that was never written gives the
model's fill; an error (a sector past the end) comes back as a non-zero err.

## Open for Robb

- The three words' letters.
- Whether kit B is worth carrying once A's speed is known.
- The boot sector.
