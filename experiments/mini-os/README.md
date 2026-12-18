# B8SMON, a minimal OS in B8Script

One monitor for the smallest machines, made of three tested pieces: `programs/MON` (the memory monitor),
`programs/HEXLOAD` (the Intel HEX loader) and the CompactFlash kit A of [`../cf-storage/`](../cf-storage/). A bare
machine with a serial line and a card can load a file, keep it in a numbered sector, read it back, and run it. An
experiment (Robb, 2026-12-18), so it is here and not in `programs/`; MON stays as it is.

| Command | Does |
|---|---|
| `XXXX`, `XXXX.YYYY`, Return, `XXXX: hh hh`, `: hh`, `XXXXR`, `?`, `Q` | As MON |
| `L` | Load Intel HEX until the end record, as HEXLOAD (it leaves `s` as it was) |
| `XXXX<nnnn` | Read sector nnnn (hex) into the 512 bytes at XXXX |
| `XXXX>nnnn` | Write the 512 bytes at XXXX to sector nnnn |
| `XXXXG` | Run the B8Script text at XXXX |

A card error prints its error register, in hex: `Card error 10` is a sector past the card's end (ID not found), `04` a
command it refused. The card is set to 8-bit mode once, at the start, and a refusal is printed the same way. A sector
number is 0 to FFFF.

**No card, or a stuck one.** The waits for BSY give up. `M` reads the status at most 3,200 times (it counts reads, not
time: about 5 seconds on a 4 MHz Z80, more on a slower machine); then the command goes on as failed. With nothing at the
card's addresses and a bus that reads FFh, the error is `Card error FF`; with a card that never leaves BSY it is
`Card error 80`. Either way it is printed at the start and after each `<` and `>`, each after two waits, and the monitor
still answers. A machine whose bus reads 00h with no card never sees BSY, so there is nothing to give up; the
command goes on as if it had worked, and `F` then waits for DRQ for ever (see Open).

`G` is `J`, the Eval word `[J{]` of idioms.md: it runs the text at XXXX as a word. The text is B8Script that ends with a
NUL byte (store it with `:` and a last `00`, or load it with `L`). While it runs, its words and variables replace
B8SMON's wherever they use the same letters, and when its NUL comes the run ends. A text that ends with `]` instead
goes back to the monitor, if it left B8SMON's letters alone.

## The files

| File | What it is |
|---|---|
| `B8SMON.TXT` | For a card in the memory map (6502, 6809): the card's registers are read with `,` and written with `.` |
| `B8SMONP.TXT` | For a card on I/O ports (Z80, 8080): the same text, with the two gateways of 8080 code of `CFAPORT.TXT` |
| `*.B8S` | Each stripped by `b8strip.py` (the test makes them afresh each run) |
| `test_mini.py` | The tests, on the card model of `../cf-storage/cfmodel.py`, with the pieces of `../cf-storage/test_cf.py` |

The two programs are the same text but for the card's base (`d`: D000h or port 10h), `T` and `C` (the register words,
which in `B8SMONP` go through the gateways, the variables `g` and `o`), and one spare cell in the start-up command, which the
Out gateway needs under the last byte it writes. Each says so at its top. `B8SMONP` has no guard against the wrong CPU
(Robb, 2026-12-18): loaded on a CPU that is not a Z80 or 8080, its gateways run as nonsense.

## Size

Stripped bytes of each `.B8S`; the run adds the NUL.

| Program | Stripped | With the NUL | Pages of 256 |
|---|---|---|---|
| `B8SMON` | 965 | 966 | 4 |
| `B8SMONP` | 1,020 | 1,021 | 4 |

For comparison, the pieces alone: MON 501, HEXLOAD 248 and CFAMEM 225, 974 bytes. B8SMON has the four new commands, the
timeout and one more card error, and is smaller: the sharing below pays for them. `B8SMONP` is 55 bytes more than
`B8SMON`, 42 of them the gateways and their loading; it also takes 16 bytes of heap for the gateways' code.

What the sharing and the tidying gave:
- `K` (one hex digit) serves MON's numbers and HEXLOAD's bytes; `S` (store a byte at `s`) serves `:`, `L` and a sector read.
- `F` and `U` hold what `G`, `P` and the start-up command have in common (the ERR check, the command, the wait for DRQ);
  `M` is the wait for BSY, used three times.
- `W` skips the blanks of both the typed line and a HEX file, and with it HEXLOAD's own search for the `:` went (a record
  must now start its line).
- `V` prints a card error at the start and after `<` and `>`.
- HEXLOAD's end flag `f` went (the loop ends on the type), and `L` restores `s` where a test would have been needed.
- A number is kept on the stack, not in a variable; `16*` in place of four doublings; `B` skips a mask that was never
  needed; if-else (`)(`) in place of a flag tested twice; `L`'s text column needs no byte variable; the start-up command is
  not a word of its own.
- `G` and `P` read and write the data register through `T` and `C` (`0T`, `0C`), as every other register, so the two
  programs need no loop of their own for the ports. That costs speed (below).

Text trimmed to keep both programs at four pages with the timeout in: the prompt `Send./;` (HEXLOAD's said `send the
file.`), the reminder's `<n >n` (not `<nnnn >nnnn`), and the HEX counts `65 records, 0 bad` (not `Records: 65, bad: 0`).
Together 17 bytes; each can go back at its own cost.

**Speed.** Clock cycles for one sector on the unchecked Z80 and 8080 base builds, as `../cf-storage/README.md` measures
it (the card answering at once): read 2.89 million, write 2.34 million on the Z80 (kit A alone: 1.29 and 1.30 million), which
is 0.72 s and 0.58 s at 4 MHz; 2.95 and 2.37 million on the 8080. The cost is `T` and `C` called for every byte, with the
port stored into the gateway each time. Kit B (machine code, 13 ms) is not used here.

## The letters

Chosen so that no two meanings share a letter at once. Variables that serve one command at a time (`n` `i` `z` in the
display, `k` `c` `y` in a HEX record) are in the table with that command; `c` is also the count of `M`, which is never
running while a HEX record is read.

| Word | ( stack ) | Does | From |
|---|---|---|---|
| `D` | `( n -- )` | print one hex digit | MON |
| `H` | `( n -- )` | print a cell in 4 hex digits | MON |
| `B` | `( n -- )` | print a byte in 2 hex digits | MON |
| `W` | `( -- )` | skip blanks, and a LF | MON, and a LF |
| `K` | `( -- n )` | read one hex digit at `t`, and move `t` on; 16 or more (or negative) if it is not one | HEXLOAD's `D`, MON's `X` |
| `X` | `( -- v )` | read a hex number (`h` digits); `t` stops at the first character that is not a digit | MON |
| `N` | `( -- byte )` | read two hex digits of a HEX record, and add them to the checksum `k` | HEXLOAD |
| `S` | `( byte -- )` | store a byte at `s` and move `s` on | new |
| `L` | `( -- )` | show one line of a range | MON |
| `Y` | `( -- )` | show `a` to `e` | MON |
| `Q` | `( -- )` | print the reminder | MON |
| `V` | `( err -- )` | print a card error, if there is one | new |
| `J` | `( addr -- )` | run the B8Script text at addr | new |
| `T` `C` | `( r -- byte )` `( byte r -- )` | read, write a card register | CF kit |
| `M` | `( cell -- status )` | wait while BSY, at most 3,200 reads | the kit's two waits, with a limit |
| `Z` | `( n cmd -- status )` | run a command for sector n and wait | CF kit |
| `U` | `( status -- err )` | the error register if ERR is set; 80h if BSY is still set; else 0 | the kit's repeated ERR check |
| `F` | `( buf n cmd -- err )` | start a sector command; set `s` to buf and `e` 512 on once the card has data | the kit's common part of `G` and `P` |
| `G` `P` | `( buf n -- err )` | read, write a sector | CF kit |
| `I` | `( -- )` | load Intel HEX | HEXLOAD |

| Variable | Meaning |
|---|---|
| `a` | the address shown next |
| `e` | the end of a range, or of a sector buffer |
| `s` | where the next byte is stored: `:` goes on from it, a sector read or write leaves it past the sector, `L` leaves it as it was |
| `t` | the place in the typed line (and in a HEX line) |
| `h` | the digit count of the number `X` read |
| `f` | 1 until `Q` clears it |
| `n` `i` `z` | MON's display: bytes on a line, a counter, a remainder |
| `k` `c` `y` | a HEX record's checksum, the bytes left in it, and its type |
| `r` `m` | HEX records read, and the ones with a bad checksum |
| `d` | the card's base (an address, or a port): register r is at d+r |
| `p` | scratch of `Z` |
| `g` `o` | the In and Out gateways (`B8SMONP` only) |

Letters that clashed, and what was done. HEXLOAD's `D` reads a digit where MON's prints one: HEXLOAD's became `K`. The kit's `b`
(base) and `e` (end) met MON's `b` (a byte) and `e` (a range's end): the base became `d`, and MON's `b` is gone with its
byte variable; the two `e`s mean the same ("the end") and never live at once. HEXLOAD's `a` (its address) became `s`, which
holds the next byte's place in MON too, and its `s` (the checksum) became `k`. HEXLOAD's `f` (until the end record) went: the
loop ends on the type, `y@1-)`. The gateways' `i` and `o` met MON's `i`: the In gateway became `g`. The kit's `p` stays (it
is `Z`'s own). Every letter is open: change them all together.

## How B8SMON works

1. **The words are defined, then the start.** Nothing runs until the definitions are read. `d!` sets the card's base. The
   main program reads the heap top (`0_`) into `a` and `s`, prints `B8SMON` and the heap top, then the reminder (`Q`), then
   sets the card to 8-bit mode (`0 239Z U V`: command EFh for sector 0, ERR turned into the error register, printed if there
   is one). The banner comes first so that a machine with no card shows something while it waits for the card.
2. **The main loop** prints `*`, reads a line with `72~?` (the build's own line reader; `t` is its address) and does one
   command a pass, until `f` is cleared by `Q`. First comes an address, if the line starts with one: `W` skips blanks, `X`
   reads digits and counts them in `h`, and `h@( a! 0)( ; 0)` makes the number the shown address if there were any (and drops
   it if not). Then the command character is looked at.
3. **Reading hex.** `K` takes the character at `t`, makes it lower case (`32|`), takes 48 off, and takes 39 more off if that
   is over 9 (so `a`–`f` give 10–15). Anything else gives 16 or more, or a negative number, so `16~&` (the bits above 15)
   is not zero: that ends `X`'s loop, and `X` steps `t` back onto the character that ended it. `X` keeps its value on the
   stack, times 16 plus the digit each time round. `N` is two `K`s, the first times 16, added to the checksum. Both HEXLOAD
   and MON read this way.
4. **The command ladder.** The character stays on the stack while a column of blocks `:46=( ... 0)` asks each in turn
   whether it is that character; the one that is runs, and its `0)` completes the block. This is MON's, with four more:
   `<` (60) and `>` (62) read the sector number with `W X` and call `G` or `P` with the buffer `a@`; `L`
   calls `I` with `s` saved and restored (`s@ I s!`); `G` runs the text with `J` (and, like `R`, only when an
   address was typed).
5. **Storing, `:`.** Each byte read goes through `S`, which stores it at `s` and adds 1 to `s`. A line that starts with `:`
   goes on from `s`, because `s` stays between lines.
6. **`L`, HEX.** `I` prints a prompt, then one line a pass: `80~?` reads it, `W` skips blanks and a LF (the one a sender with
   CR LF line ends leaves in front of the next line), and a line that starts with `:` is a record. The record is read with
   `N` (the count into `c`, the address into `s`, the type into `y`). A data record's bytes go through `S`, so they land at
   the record's address; any other type's bytes are read and dropped. The last byte, the record's checksum, is added in too,
   and the low byte of `k` must then be 0. A good record prints `.`, a bad one `?` (and is counted in `m`, and still
   stored). Type 01 ends the loop, and `I` prints the counts. Nothing is read between lines, so a sender must wait after each
   line, as HEXLOAD says (its header has the figures).
7. **The card.** `T` reads a register and `C` writes one. `M` waits while BSY: it reads the status (register 7) until bit 80h
   is clear, and gives up after 3,200 reads; `c` counts them, and the loop goes on while `80h * 25` (3,200 if BSY, else
   0) is more than `c`. `Z` waits (`M`), writes the features register (1), the sector count (1), the sector number's two
   bytes (the high one read from memory, so 40000 is not negative), 0, and E0h (LBA mode), then the command, and waits
   again. `U` turns the status into an error: the error register if ERR is set, 80h if BSY is still set (only a timeout
   leaves it), else 0. `F` is the part of `G` and `P` that is the same: it runs the command (20h or 30h), returns the error
   if there is one (and drops the buffer address), or waits for DRQ and sets `s` to the buffer and `e` 512 bytes past it.
   `G` then reads 512 bytes from register 0 (`0T`) through `S`; `P` writes 512 bytes from `s` to register 0 (`0C`), then waits
   for BSY to clear (`M`) and asks `U` for the error. Both leave 0 or the error; `V` prints it as `Card error nn`.
8. **`B8SMONP`** reaches a register through a gateway, a few bytes of 8080 code that the program stores in the heap at load:
   the In gateway takes a port from the code's second byte, and so does the Out gateway's fifth. `T` and `C` store the port
   and call, so every other word is the same as in `B8SMON`. The Out gateway needs a cell under the byte it writes: `F`'s
   0 is the cell for `P`, a sector number or buffer is under every write in `Z`, and the start-up command pushes one for the
   last write (the command byte).
9. **`G`, run.** `J` is the Eval word `[J{]`. Called, it has put its own return address on the return stack; `{` puts the
   address under it too, and `]` jumps to it. So the text runs as a word, and a NUL in it ends the run, as it does at the end
   of any program. A `]` in the text returns here.

## Tests

`python3 test_mini.py` (about 100 seconds: the 6502 and 6809 emulators take most) runs every session
on every build, each base, generic, checked and unchecked. The builds are the ones of `../cf-storage/README.md`: `B8SMON`
on `ref.py` and the two 6502 interpreters and the 6809 (a card in the memory map), `B8SMONP` on the Z80 and 8080 (ports).

| Session | What it types, and what must happen |
|---|---|
| MON | MON's own test (`MON_IN` and `MON_OUT` of `test_programs.py`): the same lines, but for B8SMON's reminder; no card error at the start |
| HEX | `L` and HEXLOAD's test file (`HEX_IN`): the data, the bad record stored, `6 records, 1 bad` |
| SECT | A 512-byte pattern loaded with `L` at C000h and another at C400h, written with `>` to sectors 0, 300 and 40000, read back with `<` into other memory, compared (memory and the card's image); sector 5, never written, reads as the fill; sector 60000, past the card's 50000, read and written, prints `Card error 10` each time; the model saw no protocol fault |
| G | A text stored with `:`, run with `G` (`"HI"$`); another loaded with `L` that defines a word of its own (`W`) and prints; one that calls the monitor's `H`; one that ends with `]` and goes back to the `*` |
| INIT | A card that refuses 8-bit mode: `Card error 04` at the start |
| NO CARD | Nothing at the card (every read FFh): `Card error FF` at the start and after a `<` and a `>`, and the monitor still stores and shows memory |
| STUCK | A card that never leaves BSY: the same, with `Card error 80` |

NO CARD and STUCK wait out their timeouts six times each, so on a CPU build they run on the first build (unchecked) only.
All 108 runs pass: `ref.py` unchecked and checked, 10 sessions each; the Z80 and 8080 base builds, the two 6502
interpreters and the 6809, each unchecked and checked, 8 sessions each, and NO CARD and STUCK on the first build of each. No
interpreter changed, so there is no full run (CLAUDE.md, rule 3).

`python3 test_mini.py depth` prints the peak stack depths of `B8SMON` on `ref.py` in each session. The deepest: **7 data cells and
10 return-stack entries**, in the HEX and SECT sessions (a HEX record in a line in the ladder; a sector command in the
ladder). `B8SMONP` cannot run on `ref.py` (it needs ports); it follows the same paths, with the gateways in place of `,` and
`.`, and the start-up command holds one more cell, where the stacks are shallow. Both stacks hold at least 64 on every build.

## Open for Robb

- **Speed, decided (Robb, 2026-12-18):** `G` and `P` keep going through `T` and `C`, so the two programs differ only in `T`,
  `C` and the base, and both are four pages. A sector takes 0.7 s to read and 0.6 s to write at 4 MHz on a Z80, where kit A
  alone takes 0.3 s. A loop of its own for the data register would be about 17 bytes more in `B8SMONP` (five pages).
- **The DRQ wait has no limit.** After the card has answered a command and cleared BSY, `F` waits for DRQ. A card that did
  that and never raised DRQ would hang the monitor; none of the failures above reach it (a missing card ends at the first
  wait). A limit like `M`'s would cost a dozen bytes or more in each program (`B8SMONP` has 2 to spare).
- **The trimmed text** (above): 17 bytes, put back at the same price.
- **`L` and pacing.** As HEXLOAD says: the sender must wait after each line. `L` prints `Send.` first, so that a sender started
  by hand begins after it.
- **A text's end.** `G`'s text must end with a NUL, or with `]` to come back. A text with neither runs on into whatever
  follows it in memory.
- **The boot sector** (in the design of `notes/storage.md`): not tried. `B8SMON` has the parts: `0000<0000` then `0000G`.
