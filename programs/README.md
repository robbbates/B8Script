# B8Script programs

Programs for B8Script that aren't games: a BASIC interpreter, a memory monitor, a spreadsheet, a benchmark, two classic demonstrations of arithmetic, and in [`cpm/`](cpm/) a file viewer and a line editor for CP/M files. The games are in [`games/`](../games/).

Every `.B8S` file is a complete program. Run it with any B8Script runner, the same way as a game (`B8S PI.B8S`, on Windows or CP/M; see [`games/README.md`](../games/README.md#running-a-game)). Each one also has a `NAME.TXT` with comments that explain how it works. It runs the same as the `.B8S`, which is that file with the comments and spaces stripped out.

| File | Program | How to use it |
|---|---|---|
| `TINYBAS.B8S` | **Tiny BASIC**: a BASIC interpreter written in B8Script, with PRINT, IF, FOR, GOSUB, INPUT and RND. | Type BASIC lines, then `RUN`. Ctrl-B stops a running program (BREAK); `BYE` or Ctrl-C leaves. |
| `MON.B8S` | **MON**, a memory monitor in the manner of the Apple 1's Wozmon: look at memory, change it, run machine code. | See below. |
| `B8SCALC.B8S` | **B8SCALC**, a spreadsheet whose formulas are B8Script: 8 columns by 20 rows on an 80 × 24 ANSI terminal, recalculated until it settles. | A cell starting with `"` is a label; anything else is a formula that must leave one value, else it shows ERR. The columns are words `( row -- value )`: `1A 2A+` is A1 + A2. Numbers are 16-bit integers, shown with 0, 1 or 2 decimal places per column (`/F`), so ±327.67 at 2. Helpers: `r1 r2 c S` sums rows of column c (0–7), `a b T` and `a b Q` multiply and divide hundredths, `I` and `J` are min and max. i j k l or the arrows move, Return or `=` edits; `/F` format, `/C` clear, `/Z` clear all, `/S` save, `/L` load (paste with 20–50 ms after each line), `/H` help, `/Q` quit. |
| `SIEVE.B8S` | **The BYTE sieve**, the benchmark from *BYTE* magazine (1981): find the primes with the Sieve of Eratosthenes, over 8,191 flags. | Type how many iterations to make. As the original does, it prints `10 iterations` (for 10), then the count when they're done, `1899 primes`. Time it with a watch to compare machines. |
| `PI.B8S` | **The digits of pi**, by the spigot of Rabinowitz and Wagon, which needs nothing bigger than a 16-bit cell. | Type how many digits, 1 to 250. They come out in groups of ten, fifty to a line. 250 digits take a while on an 8-bit machine. |
| `MANDEL.B8S` | **The Mandelbrot set**, drawn in characters, 78 × 22, with 16-bit fixed-point arithmetic. | Just run it. Denser characters mean the point took longer to escape; `@` is inside the set. |

## CP/M file programs

The programs in [`cpm/`](cpm/) read and write files through the CP/M BDOS, with a little machine code (see [Files under CP/M](../docs/idioms.md#files-under-cpm) in idioms.md). They need a CP/M build on a Z80 or an 8080; on any other build they say so and end. They are not in the web player.

| File | Program | How to use it |
|---|---|---|
| `cpm/HEXDUMP.B8S` | **HEXDUMP**: shows any file in hex and as text, a page of 256 bytes at a time, in MON's row format. | `B8S HEXDUMP.B8S FILE.COM`, or with no name it asks for one. Space or Return shows the next page, b the one before, q quits. |
| `cpm/LEDIT.B8S` | **LEDIT**: a small line editor for text files. Lines are counted, not numbered, as in the line editor the spec suggests, and the whole file is held in memory. | `B8S LEDIT.B8S FILE.TXT`, or with no name it asks for one. At the `*` prompt: `n text` puts the text in as line n, `n` takes line n out, `nI` (or `I`) types lines in from line n (or at the end) until an empty one, `nL` (or `L`) lists 20 lines, `W` writes the file, `Q` quits after asking whether to save. |

## The benchmarks

How fast the interpreters' tiers run these, in clock cycles, is in [benchmarks.md](../docs/benchmarks.md). SIEVE is Gilbreath's program step for step, as BYTE published it: every flag is set, tested and cleared by a step of its own, and nothing is unrolled or left out, so its times compare with the published times of other languages. PI and MANDEL are written for speed, each step measured on the Z80 build. PI keeps its published algorithm unchanged, so its times compare too; MANDEL's arithmetic gives the same result as the plain way for every point, with its squares from a table. Each `.TXT` says how. Times on a Z80 at 7.3728 MHz (an RC2014), with the small generic Z80 build, measured in an emulator with the output not counted:

| Run | Time |
|---|---|
| SIEVE, 10 iterations | 147.7 s |
| PI, 100 digits | 42.9 s |
| PI, 250 digits | 251.8 s |
| MANDEL | 22.1 s |

The time printing takes depends on the terminal: MANDEL prints 1,760 bytes, 1.8 s at 9600 baud, though on a serial line most of that overlaps the computing. MANDEL also needs 2 KB of heap for its table.

## MON

MON starts where free memory starts, at the heap top, and says that address. At its `*` prompt, addresses and bytes are typed in hex (upper or lower case):

| Command | What it does |
|---|---|
| `XXXX` | Shows 16 bytes from `XXXX`, in hex and as text. |
| Return | Shows the next 16. |
| `XXXX.YYYY` | Shows `XXXX` to `YYYY`. A key stops it. |
| `XXXX: hh hh …` | Stores bytes from `XXXX`. |
| `: hh hh …` | Stores more bytes, going on from where the last line stopped. |
| `XXXXR` | Runs the machine code at `XXXX`. |
| `?` | Shows a short help. |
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

## Short programs

Short programs, once the spec's examples, to type in or paste into the web player's **Edit**. Every one runs as shown in the reference interpreter. Programs that need modulo start by defining `M`, as in the [Math kit](../docs/idioms.md#math-kit).

| Program | Chars | Code |
|---|---|---|
| Hello | 20 | `"Hello, world!/M/J"$` |
| 1 to 10 | 24 | `1i! 1( i@# " "$ 1i^ 11<)` |
| Factorial of 7 | 21 | `[F :1>( :1-F* 0)] 7F#` |
| Fibonacci to 28657 | 39 | `0a!1b!1(a@#" "$b@20000>\b@:a@+b!a!1)b@#` |
| Sierpinski, 32 × 32 | 57 | `0y!1(0x!1(x@y@&0=("*"$0)x@y@&(" "$0)1x^32<)"/M/J"$1y^32<)` |
| Collatz from 27 | 59 | `[M/%;]27n!1(n@#" "$n@2M:{(n@3*1+n!0)}0=(n@2/;n!0)n@1=0=)n@#` |
| 10 × 10 times table | 64 | `1r!1(1c!1(r@c@*:10<(" "$0):100<(" "$0)#" "$1c^11<)"/M/J"$1r^11<)` |
| Primes under 1000 | 67 | `[M/%;]2n!1(1p!2d!1(d@:*n@>\n@d@M0=(0p!0)1d^;1)p@(n@#" "$0)1n^1000<)` |
| FizzBuzz 1–100 | 74 | `[M/%;]1i!1(0f!i@3M0=("Fizz"$1f!0)i@5M0=("Buzz"$1f!0)f@0=(i@#0)" "$1i^101<)` |

**Guess the number.** The computer picks 1–99 and answers higher or lower. The [tutorial](../docs/tutorial.md#10-a-game-guess-the-number) builds a version of it from the kits.

```plain
[M/%;]
0r! [K 0 1( ; r@1+ 100M r! 1? :0=)]
[N 0v! 1( K :48<\ 48- :# v@10*+v! 1) ; v@]
"Guess my number from 1 to 99. Press a key to start./M/J"$ K;
r@99M1+s! 0t!
1( "/M/JYour guess: "$ N g! 1t^;
   g@s@<( "  higher"$ 0)
   g@s@>( "  lower"$ 0)
   g@s@=0=)
"/M/JGot it in /t tries!/M/J"$
```

**Machine code with the grave** (Z80 and 8080; not in the web player). Load once, call as often as needed. Each load needs one byte more than its code, for the RET.

Double TOS: `pop de` (the return address), `pop hl`, `add hl,hl`, `push hl`, `push de`. Prints 42:

```text
8_:d! `D1E129E5D5 ;
21 d@` #
```

The grave right after `d@` is followed by a space, so it executes.
