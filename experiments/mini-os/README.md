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

`G` is `J`, the Eval word `[J{]` of idioms.md: it runs the text at XXXX as a word. The text is B8Script that ends with a
NUL byte (store it with `:` and a last `00`, or load it with `L`). While it runs, its words and variables replace
B8SMON's wherever they use the same letters, and when its NUL comes the run ends. A text that ends with `]` instead
goes back to the monitor, if it left B8SMON's letters alone.

## The files

| File | What it is |
|---|---|
| `B8SMON.TXT` | For a card in the memory map (6502, 6809): the card's registers are read with `,` and written with `.` |
| `B8SMONP.TXT` | For a card on I/O ports (Z80, 8080): the same program with the two gateways of 8080 code of `CFAPORT.TXT` |
| `*.B8S` | Each stripped by `b8strip.py` (the test makes them afresh each run) |
| `test_mini.py` | The tests, on the card model of `../cf-storage/cfmodel.py`, with the pieces of `../cf-storage/test_cf.py` |

The two programs are the same text but for `T` and `C` (the register words), `G` and `P` (their 512-byte loops, which call
the gateways), a spare cell in `E`, the card's base (`d`), and what the gateways need: the guard, and the variables `g`
and `o`. Each says so at its top.

## Size

Stripped bytes of each `.B8S`; the run adds the NUL.

| Program | Stripped | With the NUL | Pages of 256 |
|---|---|---|---|
| `B8SMON` | 1,019 | 1,020 | 4 |
| `B8SMONP` | 1,142 | 1,143 | 5 |

For comparison, the pieces alone: MON 501, HEXLOAD 248 and CFAMEM 225, 974 bytes; B8SMON is 45 more, with the four new
commands and the sharing below.

`B8SMON` is four pages. `B8SMONP` is 123 bytes more, 119 over four pages, and the port machinery is all of it: the guard
that stops it on the wrong CPU is 53 bytes (without it, 1,089), the two gateways and their loading 42, and `T`, `C`, `E`,
`G` and `P` 31 more than their memory-mapped forms (less 3 for the shorter base, `16d!`). The gateways also take 16 bytes
of heap for their code.

What the sharing gave: `K` (one hex digit) serves MON's numbers and HEXLOAD's bytes; `S` (store a byte at `s`) serves `:`,
`L` and a sector read; `F` and `U` hold what `G`, `P` and `E` have in common (the ERR check, the command, the wait for
DRQ); `W` skips the blanks of both the typed line and a HEX file, and with it HEXLOAD's own search for the `:` went (a
record must now start its line); `V` prints a card error at the start and after `<` and `>`; HEXLOAD's end flag `f` went,
and `L` restores `s` where the loader's own `s!` would have needed a test.

## The letters

Chosen so that no two meanings share a letter at once. Variables that serve one command at a time (`n` `i` `z` `b` in the
display, `k` `c` `y` in a HEX record) are in the table with that command.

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
| `Z` | `( n cmd -- status )` | run a command for sector n and wait while BSY | CF kit |
| `U` | `( status -- err )` | the error register if ERR is set, else 0 | the kit's repeated `1&:( ; 1T 0)` |
| `E` | `( -- err )` | set 8-bit mode | CF kit |
| `F` | `( buf n cmd -- err )` | start a sector command; set `s` to buf and `e` 512 on once the card has data | the kit's common part of `G` and `P` |
| `G` `P` | `( buf n -- err )` | read, write a sector | CF kit |
| `I` | `( -- )` | load Intel HEX | HEXLOAD |

| Variable | Meaning |
|---|---|
| `a` | the address shown next |
| `e` | the end of a range, or of a sector buffer |
| `s` | where the next byte is stored: `:` goes on from it, a sector read or write leaves it past the sector, `L` leaves it as it was |
| `t` | the place in the typed line (and in a HEX line) |
| `v` `h` | the number `X` read, and its digit count |
| `f` | set to quit |
| `n` `i` `z` `b` | MON's display: bytes on a line, a counter, a remainder, a byte |
| `k` `c` `y` | a HEX record's checksum, the bytes left in it, and its type |
| `r` `m` | HEX records read, and the ones with a bad checksum |
| `d` | the card's base (an address, or a port): register r is at d+r |
| `p` | scratch of `Z` |
| `g` `o` | the In and Out gateways (`B8SMONP` only) |

Letters that clashed, and what was done. HEXLOAD's `D` reads a digit where MON's prints one: HEXLOAD's became `K`. The kit's `b`
(base) and `e` (end) met MON's `b` (a byte) and `e` (a range's end): the base became `d`; the two `e`s mean the same ("the
end") and never live at once. HEXLOAD's `a` (its address) became `s`, which holds the next byte's place in MON too, and its `s`
(the checksum) became `k`. HEXLOAD's `f` (until the end record) went: the loop ends on the type, `y@1-)`. The gateways' `i`
and `o` met MON's `i`: the In gateway became `g`. The kit's `p` stays (it is `Z`'s own). Every letter is open: change them
all together.

## How B8SMON works

1. **The words are defined, then the start.** Nothing runs until the definitions are read. `d!` sets the card's base. The
   main program reads the heap top (`0_`) into `a` and `s`, prints `B8SMON` and the heap top, then the reminder (`Q`), then
   starts the card (`E V`). The banner comes first so that a machine with no card shows something before it waits for the
   card (see Open).
2. **The main loop** prints `*`, reads a line with `72~?` (the build's own line reader; `t` is its address) and does one
   command a pass, until `f` is set by `Q`. First comes an address, if the line starts with one: `W` skips blanks, `X`
   reads digits into `v` and counts them in `h`, and `h@( v@a! 0)` makes the number the shown address if there were any.
   Then the command character is looked at.
3. **Reading hex.** `K` takes the character at `t`, makes it lower case (`32|`), takes 48 off, and takes 39 more off if that
   is over 9 (so `a`–`f` give 10–15). Anything else gives 16 or more, or a negative number, so `16~&` (the bits above 15)
   is not zero: that ends `X`'s loop, and `X` steps `t` back onto the character that ended it. `N` is two `K`s, the first times
   16 (four doublings), added to the checksum. Both HEXLOAD and MON read this way.
4. **The command ladder.** The character stays on the stack while a column of blocks `:46=( ... 0)` asks each in turn
   whether it is that character; the one that is runs, and its `0)` completes the block. This is MON's, with four more:
   `<` (60) and `>` (62) read the sector number with `W X` and call `G` or `P` with the buffer `a@`; `L`
   calls `I` with `s` saved and restored around it (`s@ I s!`); `G` runs the text with `J` (and, like `R`, only when an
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
7. **The card.** `T` reads a register and `C` writes one. `Z` waits while BSY, writes the features register (1), the sector
   count (1), the sector number's two bytes (the high one read from memory, so 40000 is not negative), 0, and E0h (LBA mode),
   then the command, and waits while BSY again. `U` turns the status into the error register if ERR is set. `E` is `Z` with
   command EFh. `F` is the part of `G` and `P` that is the same: it runs the command (20h or 30h), returns the error if there
   is one (and drops the buffer address), or waits for DRQ and sets `s` to the buffer and `e` 512 bytes past it. `G` then reads
   512 bytes from register 0 through `S`; `P` writes 512 bytes from `s` to register 0, then waits for BSY to clear and asks
   `U` for the error. Both leave 0 or the error register; `V` prints it as `Card error nn`.
8. **`B8SMONP`** reaches a register through a gateway, a few bytes of 8080 code that the program stores in the heap at load:
   the In gateway takes a port from the code's second byte, and so does the Out gateway's fifth. `T` and `C` store the port
   and call. `G` and `P` store the data port once, then call the gateway 512 times. The Out gateway needs a cell under the
   byte: `F` leaves the 0 that `P` uses, and `E` pushes one.
9. **`G`, run.** `J` is the Eval word `[J{]`. Called, it has put its own return address on the return stack; `{` puts the
   address under it too, and `]` jumps to it. So the text runs as a word, and a NUL in it ends the run, as it does at the end
   of any program. A `]` in the text returns here.

## Tests

`python3 test_mini.py` (about a minute: the 6502 and 6809 runs take most) runs every session on every build, each
base, generic, checked and unchecked. The builds are the ones of `../cf-storage/README.md`: `B8SMON` on `ref.py` and
the two 6502 interpreters and the 6809 (a card in the memory map), `B8SMONP` on the Z80 and 8080 (ports).

| Session | What it types, and what must happen |
|---|---|
| MON | MON's own test (`MON_IN` and `MON_OUT` of `test_programs.py`): the same lines, but for B8SMON's reminder; no card error at the start |
| HEX | `L` and HEXLOAD's test file (`HEX_IN`): the data, the bad record stored, `Records: 6, bad: 1` |
| SECT | A 512-byte pattern loaded with `L` at C000h and another at C400h, written with `>` to sectors 0, 300 and 40000, read back with `<` into other memory, compared (memory and the card's image); sector 5, never written, reads as the fill; sector 60000, past the card's 50000, read and written, prints `Card error 10` each time; the model saw no protocol fault |
| G | A text stored with `:`, run with `G` (`"HI"$`); another loaded with `L` that defines a word of its own (`W`) and prints; one that calls the monitor's `H`; one that ends with `]` and goes back to the `*` |
| INIT | A card that refuses 8-bit mode: `Card error 04` at the start |

All 96 runs pass: eight sessions on each of 12 builds (`ref.py` unchecked and checked, the Z80 and 8080 base builds, the
two 6502 interpreters, and the 6809, each unchecked and checked). No interpreter changed, so there is no full run
(CLAUDE.md, rule 3).

`python3 test_mini.py depth` prints the peak stack depths of `B8SMON` on `ref.py` in each session. The deepest: **17 data
cells and 10 return-stack entries**, in SECT (17: the address and the sector number, the command character under them, and
the card words' own); MON's session goes to 14 and 10, as MON does in `docs/benchmarks.md`. `B8SMONP` cannot run on `ref.py`
(it needs ports); it follows the same paths with the gateways in place of `,` and `.`, and `E` keeps one more cell,
at the start, where the stacks are shallow. Both stacks hold at least 64 on every build.

## Open for Robb

- **Four pages for the port version.** `B8SMONP` is 1,142 bytes, five pages. The guard (53) is the one part that is not the
  program: dropping it gives 1,089. Nothing else in it is plain enough to cut 119 bytes. Which do you want: the guard in,
  five pages; or the guard out, and a program for a Z80 or 8080 only by being loaded on one?
- **A machine with no card.** With nothing at the card's addresses, `E` waits for BSY to clear for ever: the banner is on the
  screen, and then nothing. The kit has no timeout (a card that fails to answer is not a case it handles). A timeout would
  cost bytes.
- **`L` and pacing.** As HEXLOAD says: the sender must wait after each line. `L` prints `Send the file.` first, so that a
  sender started by hand begins after it.
- **A text's end.** `G`'s text must end with a NUL, or with `]` to come back. A text with neither runs on into whatever
  follows it in memory.
- **The boot sector** (in the design of `notes/storage.md`): not tried. `B8SMON` has the parts: `0000<0000` then `0000G`.
