# B8Script rethink: what it lacks

December 2026. What B8Script doesn't have, gap by gap: how a program gets by today, what has been decided, and what could still be done. Nothing here is decided unless it says so.

What the rethink already added or settled (the `)(` else, the case ladder, `^` as add-and-fetch, `~` as negate, the counted-loop idiom, the documents split) is no longer listed: see PRs 51, 53 and 54 and the git history of this file. Maintenance items left over from it are in [ROADMAP.md](ROADMAP.md), under Known.

The numbers come from `notes/corpus_stats.py` (run from the repository root) and the scans described under [Method](#method).

**Contents**

- [The gaps at a glance](#the-gaps-at-a-glance)
- [Literals and printing](#literals-and-printing)
  - [Hex literals and printing](#hex-literals-and-printing)
  - [Character literals](#character-literals)
  - [Unsigned compare and printing](#unsigned-compare-and-printing)
  - [Negative literals](#negative-literals)
  - [The free string escapes](#the-free-string-escapes)
- [Stack](#stack)
  - [Over, rot and pick](#over-rot-and-pick)
  - [Stack depth](#stack-depth)
- [Bits](#bits)
  - [Multi-cell arithmetic](#multi-cell-arithmetic)
- [Data](#data)
  - [Arrays](#arrays)
  - [More than 26 names](#more-than-26-names)
- [Words](#words)
  - [Locals and parameters](#locals-and-parameters)
  - [Leaving a word from inside blocks](#leaving-a-word-from-inside-blocks)
  - [Code as values](#code-as-values)
- [Errors](#errors)
- [Machine and system](#machine-and-system)
  - [`` ` `` and `_`](#-and-_)
  - [I/O ports, system values, storage, floating point](#io-ports-system-values-storage-floating-point)
- [Corpus data](#corpus-data)
- [Method](#method)

## The gaps at a glance

Every printable character already has a job, so a gap closes in one of three ways: an idiom or kit word (no interpreter change), a new meaning for something that is unused today (an escape, or `[` followed by punctuation), or giving a character a new job.

| Gap | How programs get by today | Decision so far |
|---|---|---|
| Hex literals | Decimal (`61440`, `4096~`) | Left as is |
| Hex printing | Console kit `H` and `D` | Left as is: a kit |
| Character literals | The code (`65`) | Left as is |
| Unsigned compare and printing | `32768+` on both sides; no unsigned print | Left as is: an idiom |
| Negative literals | `5~`, one more dispatch when it runs | Settled by the `~` change |
| Over, rot, pick | `{:}%`, or a throwaway variable | Left as is |
| Stack depth | None; a sentinel value | Left as is: `[0` catches overruns |
| XOR | Math kit `X`, or a known-bit add or subtract | Settled: a word |
| NOT | `~1-`, or `0=` for a flag | Settled by the `~` change |
| Shifts | `:+` left; `/` by a power of two right | Left as is: idioms |
| Multi-cell (carry) arithmetic | Base-10000 cells with a decimal carry (IDOL, G2048) | Decided: a Double kit, to build |
| Arrays | Tables kit `F`; `v@i@:++@` | Left as is |
| String compare | Strings kit `Q` | Left as is: a kit |
| More than 26 names | Heap blocks, numbered cells | Left as is |
| A variable that fetches by default (`x` the value, `!x` store, `@x` address) | `x@` and `x!` | Left as is (2026-12-16) |
| Locals | Locals kit `V` (dynamic scope) | Done as a kit (PR 84) |
| Parameters | The stack, or `nV n!` | Left as is |
| Leaving a word from inside blocks | The `E` idiom | Left as is: an idiom |
| Code as values | Anonymous blocks and the eval word; the Objects idiom | Left as is: no hole (PR 108) |
| Error catching and recovery | The error event `[0` | Settled (PR 93) |
| Hex loads need a hand count | `n_:x! `hex ;` | Left as is |
| I/O ports | Machine code | Left as is |
| System values | The heap limit and the version-and-flags cell, the first two heap cells | Settled: no table (PR 100) |
| Storage | CP/M kit, or machine code | Left as is: a kit |
| Floating point | None | Not planned |

## Literals and printing

### Hex literals and printing

**Lacks:** a way to write `F000` in hex, and to print in hex. MINT has both (`#1F3A`).

**Today:** decimal constants, often written negative above 32767 (`4096~` for F000h); the Console kit's `H` prints a cell in hex. Hex print words were defined in 7 programs before the kit.

**Decided:** left as is (feature creep and size). One way it could have been done is under [The free string escapes](#the-free-string-escapes).

### Character literals

**Lacks:** `'A` (Mouse, FALSE). **Today:** the code. Codes compared with `=` `<` `>` appear 370 times in 39 files, codes emitted with `'` 83 times: the commonest unreadable thing in the corpus.

**Decided:** left as is. A literal form would be a look-ahead after some character, like the old negative prefix that `~` removed.

### Unsigned compare and printing

**Lacks:** an unsigned `<` and an unsigned print. **Today:** `32768+` on both sides of `<` (13 uses in 4 programs: LEDIT, MON, TINYBAS). No program prints unsigned; addresses are printed in hex instead.

**Decided:** left as is, an idiom.

### Negative literals

**Lacks:** a literal of its own. `5~` is a number then a negate: one more dispatch where it runs. 203 negative literals in the corpus (143 of them `1~`). **Settled** when `~` replaced the negative prefix, which removed 107 forced spaces and the look-ahead from every interpreter.

### The free string escapes

**Unused, not lacking**, but the one cheap place left for printing features. After `/` in a string, every punctuation character from 21h to 3Fh except `/` and `"` means "that character": `/#` prints `#`, which a string can hold anyway. No program prints any of them, so 19 escapes are free (`/;` took one). **Reserved** (Robb, 2026-12-14): the spec says not to rely on them, so a 1.x can give them a meaning.

| Escape (an idea) | Would print |
|---|---|
| `/#` | A cell from the stack in signed decimal (taken as `/~` takes its row and column) |
| `/$` | A cell in hex |
| `/%` | A cell unsigned |

That would also free `#` (98 uses) for a hex literal, `#1F3A`, with a character literal `#'A` as part of the same look-ahead. **Left as is**, by decision, with the literals.

**Left out of 1.x** (Robb, 2026-12-18), after a trial on the 6502 (branch `claude/num-escapes`): `/%` and `/#` cost
about 21 and 30 bytes, all three about 64, and the 6502 ANSI base checked builds have 1 and 4 bytes left under 2K,
already squeezed. If one is ever added, unsigned is `/%` (with `#` and `$` it keeps 23h-25h one range test).

## Stack

### Over, rot and pick

**Lacks:** over (STABLE, MINT), rot and pick (FALSE). **Today:** over is `{:}%`, written out 35 times in 12 files; about 90 places park a value in a throwaway variable instead. The 26 variables are B8Script's stack shuffle.

A native over would save about 2 characters at each variable site and 3 at each `{:}%`, about 260 bytes in all, and it needs a character. **Left as is**: the data is against it unless clarity outweighs size.

### Stack depth

**Lacks:** any way to read how deep either stack is. **Today:** a sentinel pushed first (`12345` … `12345=0=`) catches leaks while debugging; IDOL's digit printer stacks digits above a −1 marker. Depth is option C in [overrides.md](overrides.md); B8SCALC wanted it to count a formula's results. **Left as is** (Robb, 2026-12-14): the error event `[0` now catches an overrun, B8SCALC included.

## Bits

**XOR** is the Math kit's word `X`, `[X{:}%{:}%&{|}-]`, used by LIGHTS and NIM357; where a bit is known, an add or a subtract does the job (idioms.md, *Bits, bytes and hex*). A fast XOR in machine code is in [ROADMAP.md](ROADMAP.md), under Known. **NOT** of a value is `~1-` (2 uses), of a flag `0=` (528 uses). **Shifts:** left is `:+`, right is `/` by a power of two (`2/;` is fast in every build). All **settled** as idioms or kit words.

### Multi-cell arithmetic

**Lacks:** a carry, a high word, anything past 16 bits. **Today:** two cells in base 10,000 with a decimal carry (IDOL's money, G2048), which prints easily but can't multiply or divide across cells. Options weighed (2026-12-14): a kit in B8Script; machine-code kit words per CPU; `*` leaving both halves `( a b -- lo hi )` as `/` leaves `( q r )`, a language change; or the idiom as is. **Decided** (Robb, 2026-12-14): **a Double kit**, functional though slow: two-cell numbers (low, high), add, subtract, a 16 × 16 → 32 multiply, a 32 ÷ 16 divide, a print, and a scaled multiply `a b c → a×b÷c` through 32 bits. The carry of an add is an unsigned compare: the low sum is below an input. To build (ROADMAP.md).

## Data

### Arrays

**Lacks:** array literals, indexing and a size, all of which MINT has.

| Job | B8Script | MINT |
|---|---|---|
| Create and fill cells | Tables kit: `100 300 320 500 900 5F v!` | `[100 300 320 500 900] v!` |
| Read cell i | `v@i@:++@` | `v i ?` (its variables push values) |
| Write cell i | `x v@i@:++!` | No operator documented; address arithmetic |
| Byte table | A string, or the hex loader | `\[1 2 3]`, `\?` |
| Size | Your own constant | `v /S` |
| Table of code | Anonymous blocks in cells, run with the eval word | `[:@ … ; …]`, `/G` |

The Tables kit closed the worst of it (creating and filling). `[` followed by a non-letter is unused, so a data form could live there, but `[` means a routine and a data form has to fit that meaning. **Left as is.**

### More than 26 names

**Lacks:** names beyond 26 variables and 26 words; the whole family shares the limit. 9 of the 29 games and main programs use 25 or 26 variables: BATTLE, CHESS, IDOL, KLONDIKE, MAZE3D, NIBBLE, REVERSI, SUPERTRK and TINYBAS. **Today:** a block on the heap with numbered cells (IDOL's state block, `[G:+g@+]`, then `3G@`), and the Locals kit's `V`, which lets every word reuse the same few scratch letters safely, so fewer letters are spent on scratch. **Left as is** (Robb, 2026-12-14).

### A variable that fetches by default

**Considered:** `x` pushing x's value, `!x` and `^x` storing to it and adding to it, `@x` its address, with `!` `@`
`^` keeping their meanings when no letter follows. The corpus has 5,039 fetches, 2,031 stores, 655 adds and about 10
plain address uses, so programs would be about 5.7% smaller and fetches one dispatch faster, and `x y+` reads better
than `x@y@+`. Against: a prefix form against the postfix rule, a store through a computed address followed by a
variable needing a space, the 6502 base builds near 2K, and a rewrite of everything before 1.0. **Left as is** (Robb,
2026-12-16).

## Words

### Locals and parameters

**Locals: done as a kit.** The Locals kit's `V` (PR 84) makes a variable local to the word that calls it: the old value is put back however the word leaves. It is dynamic scope (callees see the value), costs three return entries per local and about 17 characters run per local per call. See *Locals kit* in [idioms.md](../docs/idioms.md#locals-kit).

**Parameters: open.** Mouse passes parameters to macros. Today a word takes its arguments from the stack, or names one with `nV n!`. A kit word that makes the local and stores the argument in one step would save the `n!`. **Left as is** (Robb, 2026-12-14).

### Leaving a word from inside blocks

**Lacks:** a `\` that leaves the word rather than the innermost block. **Today:** the `E` idiom, `[E};1(}};{1-:);]`, called as `nE` from n entries deep. It works with the Locals kit.

Where the `\` uses sat when this was looked at (block depth inside a word, or at the top level):

| | Depth 0 | 1 | 2 | 3+ |
|---|---|---|---|---|
| Inside a word | 131 | 48 | 8 | 68 |
| Top level | 5 | 10 | 26 | 1 |

The 131 at depth 0 already leave the word; the 161 deeper ones are loop breaks that a word-leaving `\` would lose. **Left as is**: a word exit would have to come alongside the loop break, not instead of it.

### Code as values

**Lacks:** control flow built on code values (FALSE builds everything from lambdas). **Today:** anonymous blocks `[ body]` push an address, and the eval word `[X{]` runs one; IDOL uses them for a table of event routines, and TINYBAS uses one to find its messages, which sit a fixed distance apart. Nothing in the kits takes a block as an argument. **Left as is** (Robb, 2026-12-15): the Objects experiment (PR 108) built objects from anonymous blocks with a 22-byte idiom and found no hole; see *Objects* in idioms.md.

## Errors

**Lacks:** any way for a program to catch an error or recover from one. A checked build stops with a report; an unchecked build may crash. B8SCALC showed the cost: a formula that eats the stack below it, or divides by zero, ends the program. The options (an error-handler cell, a floor on the stacks, a depth value, CATCH and THROW, checking code before running it) and the `[` + punctuation override idea are in [overrides.md](overrides.md). **Settled:** the error event `[0` (PR 93): the stacks are cleared, the place and the code pushed, and a program recovers by calling back into itself. The brainstorm is in [system.md](system.md).

## Machine and system

### `` ` `` and `_`

**Lacks:** a hex load that sizes itself. Every load is `n_:x! `hex ;`: count the bytes by hand, add 1 for the RET, allocate, save the address, load, drop the end address.

| Option | Idea | Gain | Cost |
|---|---|---|---|
| Keep | As now | Nothing changes | The hand count and the +1 |
| Append loader | `` ` ``hex appends at the heap top, allocates the bytes and the RET, and pushes the start | No `_`, no count. Forth's HERE and `,` | Loading at a fixed address needs the heap top moved there first; one routine per load |
| Convert when loading | Loading the program turns `` ` ``hex into a length byte and binary, in place | The code sits where it is written; no heap | The skipper must step over binary by its length; the program text changes |
| Grave only executes | Bytes go in through a hex literal and `.` | One job per character | Machine code gets bulky |

Only 10 loads in 2 files use it. **Left as is.**

### I/O ports, system values, storage, floating point

- **I/O ports** (MINT reads and writes them): machine code, or a kit word per CPU. Left as is.
- **System values** (heap limit, free memory, the break-off cell): per build, in each CPU's appendix in [implementing.md](../docs/implementing.md). **Settled:** no table; the heap limit and the version-and-flags cell are the first two heap cells (`0_@`, `0_2+@`), and the break-off cell is gone. See [system.md](system.md).
- **Storage** (STABLE saves blocks): the CP/M files kit; elsewhere machine code or the OS. Left as is.
- **Floating point** (STABLE, as an option): none; fixed point in hundredths is an idiom (B8SCALC). Not planned.

## Corpus data

From `notes/corpus_stats.py`, 13 December 2026: 57 files, 50,341 characters of code with each string counted as one character, 71,649 bytes.

### Commands

| Command | Uses | % | Files |
|---|---|---|---|
| digits | 14,107 | 28.0 | 57 |
| `a`–`z` | 6,328 | 12.6 | 56 |
| `@` | 4,576 | 9.1 | 56 |
| `A`–`Z` call | 3,280 | 6.5 | 50 |
| `+` | 2,141 | 4.3 | 57 |
| `(` `)` | 2,051 each | 4.1 | 57 |
| `!` | 2,042 | 4.1 | 56 |
| `:` | 1,902 | 3.8 | 57 |
| `=` | 1,125 | 2.2 | 54 |
| `;` | 1,102 | 2.2 | 57 |
| `"` | 1,023 | 2.0 | 57 |
| `-` | 839 | 1.7 | 56 |
| `$` | 753 | 1.5 | 56 |
| `,` | 682 | 1.4 | 43 |
| `]` | 624 | 1.2 | 50 |
| `<` | 587 | 1.2 | 52 |
| `[X` define | 546 | 1.1 | 50 |
| `%` | 531 | 1.1 | 55 |
| `^` | 530 | 1.1 | 48 |
| `&` | 498 | 1.0 | 54 |
| `*` | 439 | 0.9 | 50 |
| `>` | 355 | 0.7 | 43 |
| `\` | 315 | 0.6 | 39 |
| `.` | 301 | 0.6 | 40 |
| `'` | 277 | 0.6 | 51 |
| `/` | 217 | 0.4 | 48 |
| `~` after a number | 203 | 0.4 | 38 |
| `_` | 185 | 0.4 | 43 |
| `\|` | 165 | 0.3 | 33 |
| `{` `}` | 117 / 115 | 0.2 | 25 |
| `?` | 110 | 0.2 | 56 |
| `#` | 98 | 0.2 | 34 |
| `[ ` anonymous | 78 | 0.2 | 2 (IDOL, TINYBAS) |
| `~` negate | 32 | 0.1 | 13 |
| `` ` `` load / execute | 11 / 5 | 0.0 | 3 / 3 |

### Idioms that stand in for a missing feature

| Idiom | Stands in for | Uses | Files |
|---|---|---|---|
| `0=` | NOT of a flag | 529 | 52 |
| Character code compared (`NN=` `NN<` `NN>`) | Character literals | 370 | 39 |
| `N~` (143 of them `1~`) | Negative literals | 203 | 38 |
| `/;` quotient only | Divide without the remainder | 121 | 40 |
| `1-:` | Counted loops | 99 | 37 |
| Character code emitted (`NN'`) | Character literals | 83 | 29 |
| `256/;` / `255&` | Byte split, shifts | 65 | 33 |
| `/%;` remainder only | Mod | 39 | 33 |
| `{:}%` | Over | 35 | 12 |
| `[M/%;]` mod word defined | Mod | 22 | 22 |
| `32768+` | Unsigned compare | 13 | 4 |
| `[H` / `[D` | Hex printing | 9 | 7 |
| `n_` then a load | A self-sizing load | 6 | 2 |
| the XOR word | XOR | 2 | 2 |

## Method

- Files: `games/*.B8S`, `games/tweet*/*.B8S`, `programs/*.B8S`, `programs/cpm/*.B8S` (the .TXT files are excluded; they are for reading).
- Strings are reduced to one `"` and hex loads to one `` ` `` before counting, so their contents never count as commands. Whitespace is not counted.
- Pattern counts are regular expressions over that text (listed in `corpus_stats.py`); they are close, not exact. A number between 32 and 126 before `'`, `=`, `<` or `>` is counted as a character code, which catches a few plain numbers too.
- The `\` depths and the throwaway-variable scan were one-off scans made before the `^` and `~` changes; the variable counts per program were a one-off scan on 12 December 2026.
