# B8Script programs

Programs for B8Script that aren't games: a BASIC interpreter, a spreadsheet, a memory monitor, an Intel HEX loader, a benchmark, two classic demonstrations of arithmetic, a tour of the events, a settings dialog built with objects, in [`small/`](small/) copies of MANDEL and MON for a 32-column screen, and in [`cpm/`](cpm/) a file viewer and a line editor for CP/M files. The games are in [`games/`](../games/).

Every `.B8S` file is a complete program. Run it with any B8Script runner, the same way as a game (`B8S PI.B8S`, on Windows or CP/M; see [`games/README.md`](../games/README.md#running-a-game)). Each one also has a `NAME.TXT` with comments that explain how it works. It runs the same as the `.B8S`, which is that file with the comments and spaces stripped out.

| File | Program | How to use it |
|---|---|---|
| `TINYBAS.B8S` | **Tiny BASIC**: a BASIC interpreter written in B8Script, with PRINT, IF, FOR, GOSUB, INPUT and RND. [How it works](../docs/programs/TINYBAS.md). | Type BASIC lines, then `RUN`. Ctrl-C stops a running program (BREAK); `BYE`, or Ctrl-C twice quickly, leaves. |
| `B8SCALC.B8S` | **B8SCALC**, a spreadsheet whose formulas are B8Script: 8 columns by 20 rows on an 80 × 24 ANSI terminal, recalculated until it settles. A bad formula shows `ERR` and the rest of the sheet carries on. Needs a checked build. [How it works](../docs/programs/B8SCALC.md). | i j k l move, Return edits the cell, `/H` shows the help, `/Q` quits. See [below](#b8scalc). |
| `MON.B8S` | **MON**, a memory monitor in the manner of the Apple 1's Wozmon: look at memory, change it, run machine code. | See below. |
| `HEXLOAD.B8S` | **HEXLOAD**, an Intel HEX loader: send a `.hex` file from a PC over the serial line, and its bytes go into memory at the addresses it gives. 248 bytes. | Send the file as text, with a delay after each line: about 0.1 s on a 4 MHz Z80, 0.35 s at 1 MHz. It prints a `.` for each record, `?` for a bad one, then the counts. See [below](#hexload). |
| `SIEVE.B8S` | **The BYTE sieve**, the benchmark from *BYTE* magazine (1981): find the primes with the Sieve of Eratosthenes, over 8,191 flags. | Type how many iterations to make. As the original does, it prints `10 iterations` (for 10), then the count when they're done, `1899 primes`. Time it with a watch to compare machines. |
| `PI.B8S` | **The digits of pi**, by the spigot of Rabinowitz and Wagon, which needs nothing bigger than a 16-bit cell. | Type how many digits, 1 to 250. They come out in groups of ten, twenty to a line. 250 digits take a while on an 8-bit machine. |
| `MANDEL.B8S` | **The Mandelbrot set**, drawn in characters, 78 × 22, with 16-bit fixed-point arithmetic. | Just run it. Denser characters mean the point took longer to escape; `@` is inside the set. |
| `EVENTS.B8S` | **EVENTS**, a guided tour of the four events: idle `[3`, break `[1`, error `[0` and end `[2`, one screen each. Its `EVENTS.TXT` is written to be read: each event's routine is explained where it is defined. [How it works](../docs/programs/EVENTS.md). | Press a key at each stop. At stop 2, press Ctrl-C and answer y or n; Ctrl-C twice quickly stops it. Stop 3 runs its mistakes only on a checked build (in the web player, turn on Checked). |
| `FORM.B8S` | **FORM**, a settings dialog of six kinds of widget (a name, a number, a choice, checkboxes, a slider and buttons), written with the [Objects idiom](../docs/idioms.md#objects): each kind carries its own draw and key code. A plain version and a comparison are in [`experiments/objects/`](../experiments/objects/). Fits a 32 × 24 screen. [How it works](../docs/programs/FORM.md). | Tab moves to the next widget. In the name, type letters; Backspace deletes. On the others, l and j change the value and Space steps it round. Space or Return presses a button; Esc cancels. |

## Small screens

MANDEL and MON are 78 and 73 columns wide, too wide for a 32-column screen, and making them smaller would change what they are: MANDEL is a benchmark whose picture and times are compared, and MON's text column is half its use. So they stay as they are, and [`small/`](small/) has a copy of each for a screen 32 columns wide. Each `.TXT` says what it changes; the rest is the original's, explained there.

| File | Program | How to use it |
|---|---|---|
| `MANDEL31.B8S` | **MANDEL31**: the Mandelbrot set, 31 × 11, with MANDEL's arithmetic and table over the same span. | Just run it. |
| `MON30.B8S` | **MON30**: MON with 8 bytes a line and no text column, 30 columns wide. | MON's commands; Return shows the next 8. |

## CP/M file programs

The programs in [`cpm/`](cpm/) read and write files through the CP/M BDOS, with a little machine code (see [Files under CP/M](../docs/idioms.md#files-under-cpm) in idioms.md). They need a CP/M build on a Z80 or an 8080; on any other build they say so and end. They are not in the web player.

| File | Program | How to use it |
|---|---|---|
| `cpm/HEXDUMP.B8S` | **HEXDUMP**: shows any file in hex and as text, a page of 256 bytes at a time, in MON's row format. | `B8S HEXDUMP.B8S FILE.COM`, or with no name it asks for one. Space or Return shows the next page, b the one before, q quits. |
| `cpm/LEDIT.B8S` | **LEDIT**: a small line editor for text files. Lines are counted, not numbered, as in the line editor the spec suggests, and the whole file is held in memory. | `B8S LEDIT.B8S FILE.TXT`, or with no name it asks for one. At the `*` prompt: `n text` puts the text in as line n, `n` takes line n out, `nI` (or `I`) types lines in from line n (or at the end) until an empty one, `nL` (or `L`) lists 20 lines, `W` writes the file, `Q` quits after asking whether to save. Ctrl-C asks the same, so the text is never lost by mistake. |

## The benchmarks

How fast the interpreters' tiers run these, in clock cycles, is in [benchmarks.md](../docs/benchmarks.md). SIEVE is Gilbreath's program step for step, as BYTE published it: every flag is set, tested and cleared by a step of its own, and nothing is unrolled or left out, so its times compare with the published times of other languages. PI and MANDEL are written for speed, each step measured on the Z80 build. PI keeps its published algorithm unchanged, so its times compare too; MANDEL's arithmetic gives the same result as the plain way for every point, with its squares from a table. Each `.TXT` says how. Times on a Z80 at 7.3728 MHz (an RC2014), with the small generic Z80 build, measured in an emulator with the output not counted:

| Run | Time |
|---|---|
| SIEVE, 10 iterations | 147.7 s |
| PI, 100 digits | 42.9 s |
| PI, 250 digits | 251.8 s |
| MANDEL | 22.1 s |

The time printing takes depends on the terminal: MANDEL prints 1,760 bytes, 1.8 s at 9600 baud, though on a serial line most of that overlaps the computing. MANDEL also needs 2 KB of heap for its table.

## HEXLOAD

HEXLOAD reads an Intel HEX file line by line with the build's own line reader, `n~?`, and stores each data record's bytes at its address. Type 00 records are data and type 01 is the end. The others (02 and 04, for addresses past 64 KB) are read and passed over. Anything before a line's `:` is skipped, so CR LF line ends and blank lines do no harm, and lower-case hex is fine.

**Pacing.** The line reader keeps up with the serial line, but the parsing happens after each line's CR. Anything that arrives meanwhile is lost, since a UART holds a byte at most. So set the terminal program's delay per line: 16-byte records take 350,000 clock cycles each on the Z80 base build (88 ms at 4 MHz), so 0.1 s a line at 4 MHz, or 0.35 s at 1 MHz. Every record carries a checksum, so a delay that's too short shows up as `?` marks: raise it and send the file again. A delay per character isn't needed unless the echo can't keep up, and then 1 ms is plenty.

**Where the bytes go** is up to the file. The program, the interpreter and the stacks are memory too, so a file aimed at them will overwrite them. On a checked build, `.` stops with `O` for an address outside the program's space (above the heap limit); load there with an unchecked build.

## MON

MON is small enough for the smallest machines: 501 bytes, so with its ending NUL it fits in two 256-byte pages (MON30 is 433). It starts where free memory starts, at the heap top, and says that address. At its `*` prompt, addresses and bytes are typed in hex (upper or lower case):

| Command | What it does |
|---|---|
| `XXXX` | Shows 16 bytes from `XXXX`, in hex and as text. |
| Return | Shows the next 16. |
| `XXXX.YYYY` | Shows `XXXX` to `YYYY`. A key stops it. |
| `XXXX: hh hh …` | Stores bytes from `XXXX`. |
| `: hh hh …` | Stores more bytes, going on from where the last line stopped. |
| `XXXXR` | Runs the machine code at `XXXX`. |
| `?` | Shows a one-line reminder: `XXXX .YYYY :hh R Q` (what may follow an address, and Q). |
| `Q` | Quits. |

`R` calls the code with B8Script's grave (see the CPU's appendix in [implementing.md](../docs/implementing.md)). The code must end with its CPU's return, or MON won't get control back:

| CPU | Return |
|---|---|
| Z80, 8080 | `C9` |
| 6502 | `60` |
| 6809 | `39` |
| Windows (x86) | `C3` |

So `C000: C9` and then `C000R` runs a routine that does nothing and comes straight back, on a Z80.

Which addresses are safe to change depends on the machine. The program, the interpreter and the stacks are memory too, and changing them can crash B8Script.

## B8SCALC

B8SCALC is a spreadsheet of 8 columns, A to H, by 20 rows, on an 80 × 24 ANSI terminal. Its formulas are B8Script. It needs a checked build, because it catches a bad formula with the error event `[0`; on an unchecked build it says so and ends. In the web player, keep **Checked** on.

| Key | What it does |
|---|---|
| i j k l, or the arrows | Move. |
| Return or `=` | Edit the cell on the bottom line. Backspace rubs out, Return stores, Esc or an empty line keeps the cell as it was. |
| `/F` | Decimal places of the column: 0, 1 or 2. |
| `/C` | Clear the cell. |
| `/Z` | Clear the whole sheet. |
| `/S` | Save: print the sheet as text, to copy from the terminal. |
| `/L` | Load: paste that text back. |
| `/H` | The help, one page. |
| `/Q` | Quit, after asking. |

**Cells.** A cell holds up to 30 characters. One that starts with `"` is a label, shown as text. Anything else is a formula: B8Script that leaves one value. A plain number is a formula too: `42` pushes 42.

**References.** The columns A to H are words. A digit after the letter is the row: `A1 A2+` is A1 plus A2, `B3 2*` is twice B3, and rows go to 20 (`H20`). With no digits after it, the letter takes the row from the stack: `3A` is A3, and `i A` is row i of column A, for a formula that works out which row it wants. Sheets saved with the older row-first form (`1A 2A+`) still load and work.

**Helpers.** I to Z and the variables belong to the sheet; these are the ones for formulas:

| Helper | What it gives |
|---|---|
| `r1 r2 c S` | The sum of rows r1 to r2 of column c, 0 (A) to 7 (H): `1 5 0 S` adds A1 to A5. |
| `a b T` | a times b in hundredths, a × b / 100, without overflow unless the answer overflows. |
| `a b Q` | a × 100 / b, in hundredths the same way. |
| `a b I`, `a b J` | The smaller, the larger. |
| `r c V` | Row r, column c (0 to 7); 0 outside the sheet. |

**Numbers** are 16-bit integers, −32768 to 32767. `/F` only formats them: with 2 places, 1250 shows as 12.50, so a 2-place column holds −327.68 to 327.67. Typed into a 2-place column, 12.5 is stored as 1250 and −3 as `300~`, so formulas see the integers.

**Recalculation.** After every change the sheet recalculates in passes, A1, B1 … H20, until a pass changes nothing, at most 10. If it still changes after 10, a message says so and `*` marks the cells that changed in the last pass.

**Errors.** A formula that goes wrong shows `ERR` and the error's letter, is worth 0, and the rest of the sheet carries on. The top line shows the letter for the cell under the cursor (`B3   1 0/  = ERR Z`). The common ones:

| Letter | The formula |
|---|---|
| `s` | took more from the stack than it pushed (`+` alone, `;`) |
| `S` | left more than one value |
| `Z` | divided by zero |
| `U` | used a word that isn't defined |
| `B` | was stopped with Ctrl-C |

A formula that never ends can be stopped with Ctrl-C. Its cell shows `ERR B` and isn't run again until it is edited. Ctrl-C at any other time ends B8SCALC.

**Saving and loading.** `/S` prints a line per cell (`B3 A1 A2+`), a line per column format (`#B 2`) and `END` with a check sum, to copy from the terminal. `/L` takes that text back and replaces the sheet; Esc cancels it. It reads the whole paste first and makes sense of it after. Spaces a terminal adds at the ends of copied lines are ignored (a cell never ends with a space: they are dropped when it is stored). Only one character can wait to be read on a serial line, so set the terminal to wait 20 to 50 ms after each line it sends, and, faster than 9600 baud, 1 ms after each character too (Tera Term and minicom have both settings). A lost character makes the sum wrong, and the load says so. In the web player, pasting loads a sheet; the screen can't be selected, so a save can't be copied from it.

## Short programs

Short programs, once the spec's examples, to type in or paste into the web player's **Edit**. Every one runs as shown in the reference interpreter. Programs that need modulo start by defining `M`, as in the [Math kit](../docs/idioms.md#math-kit).

| Program | Chars | Code |
|---|---|---|
| Hello | 18 | `"Hello, world!/;"$` |
| 1 to 10 | 24 | `1i! 1( i@# " "$ 1i^ 11<)` |
| Factorial of 7 | 21 | `[F :1>( :1-F* 0)] 7F#` |
| Fibonacci to 28657 | 39 | `0a!1b!1(a@#" "$b@20000>\b@:a@+b!a!1)b@#` |
| Sierpinski, 32 × 32 | 55 | `0y!1(0x!1(x@y@&0=("*"$0)x@y@&(" "$0)1x^32<)"/;"$1y^32<)` |
| Collatz from 27 | 59 | `[M/%;]27n!1(n@#" "$n@2M:{(n@3*1+n!0)}0=(n@2/;n!0)n@1=0=)n@#` |
| 10 × 10 times table | 62 | `1r!1(1c!1(r@c@*:10<(" "$0):100<(" "$0)#" "$1c^11<)"/;"$1r^11<)` |
| Primes under 1000 | 67 | `[M/%;]2n!1(1p!2d!1(d@:*n@>\n@d@M0=(0p!0)1d^;1)p@(n@#" "$0)1n^1000<)` |
| FizzBuzz 1–100 | 74 | `[M/%;]1i!1(0f!i@3M0=("Fizz"$1f!0)i@5M0=("Buzz"$1f!0)f@0=(i@#0)" "$1i^101<)` |

**Guess the number.** The computer picks 1–99 and answers higher or lower. The [tutorial](../docs/tutorial.md#10-a-game-guess-the-number) builds a version of it from the kits.

```plain
[M/%;]
0r! [3 r@1+ 100M r!]
[N 0v! 1( 0? :48<\ 48- :# v@10*+v! 1) ; v@]
"Guess my number from 1 to 99. Press a key to start./;"$ 0?;
r@99M1+s! 0t!
1( "/;Your guess: "$ N g! 1t^;
   g@s@<( "  higher"$ 0)
   g@s@>( "  lower"$ 0)
   g@s@=0=)
"/;Got it in /t tries!/;"$
```

**Machine code with the grave** (Z80 and 8080; not in the web player). Load once, call as often as needed. Each load needs one byte more than its code, for the RET.

Double TOS: `pop de` (the return address), `pop hl`, `add hl,hl`, `push hl`, `push de`. Prints 42:

```text
8_:d! `D1E129E5D5 ;
21 d@` #
```

The grave right after `d@` is followed by a space, so it executes.
