# B8Script rethink

December 2026. A review of the whole language and its documents, to clean out the patchwork of changes made one at a time and to fill the gaps the rest of the family (MINT above all) doesn't have. Nothing here is decided until it says so.

**Closed.** Everything below is now decided: what was done is marked Done, and the rest is **left as is, by decision**, to avoid feature creep and keep the interpreters small. The analysis stays for reference.

The numbers come from `notes/corpus_stats.py` (run from the repository root) and the scans described under [Method](#method).

**Contents**

- [Status](#status)
- [The corpus at a glance](#the-corpus-at-a-glance)
- [Proposals](#proposals)
  - [Add to a variable and keep the result: `^`](#add-to-a-variable-and-keep-the-result-)
  - [XOR without `^`](#xor-without-)
  - [Negate with `~`, no negative prefix](#negate-with--no-negative-prefix)
  - [Free string escapes, hex and character literals](#free-string-escapes-hex-and-character-literals)
  - [Over](#over)
  - [`\` leaving the word](#-leaving-the-word)
  - [`` ` `` and `_`](#-and-_)
  - [Arrays](#arrays)
  - [Unsigned compare and printing](#unsigned-compare-and-printing)
  - [Counted loops](#counted-loops)
  - [The case ladder](#the-case-ladder)
- [Documents](#documents)
- [Follow-ups](#follow-ups)
- [Data](#data)
- [Method](#method)

## Status

| Item | Status |
|---|---|
| Else, `flag( then 0)( else 0)` | **Done** (PR 51) |
| Case ladder (`\` hands over to the next adjacent block) | **Done** (PR 53) |
| Counted loop that keeps the outside stack clear, `n 1( { body } 1-: );` | **Done**: an idiom in [idioms.md](../docs/idioms.md#control-flow) |
| The small build under VTL-2's 768 bytes | **Given up.** Builds stay as small as they can be |
| `^` becomes "add to a cell and fetch"; XOR becomes a word | **Done** (see below) |
| `~` negates, and `-` always subtracts | **Done** (see below) |
| Free string escapes, `#` as a hex literal, character literals | **Left as is**, by decision (feature creep and size) |
| String compare | **Left as is**, by decision: a word in the [Strings kit](../docs/idioms.md#strings-kit) |
| `` ` `` and `_` | **Left as is**, by decision; the decimal fill word is in the [Tables kit](../docs/idioms.md#tables-kit) |
| Arrays | **Left as is**, by decision |
| System values (heap limit, free memory, break-off cell) | **Left as is**, by decision: per build, in each CPU's appendix in [implementing.md](../docs/implementing.md) |
| Over | **Left as is**, by decision |
| `\` leaving the word | **Left as is**, by decision |
| Unsigned compare and printing | **Left as is**, by decision: an idiom |
| Clearer idioms, a style guide, the documents split | **Done** (see [Documents](#documents)) |

## The corpus at a glance

52 programs (games, the tweet games, programs, CP/M programs): 47,683 characters of code with each string counted as one character. Full tables under [Data](#data).

- **Core and heavily used:** digits (27%), variables (13%), `@` (10%), word calls, `!`, `+`, `:`, `(` `)`.
- **Rarely used:** `^` (58 uses, 12 files), `~` (80, 10 files), `#` (95), `?` (96, but it is the only input), `{` `}` (98 each), and the grave (15 uses, 4 files).
- **The heaviest idioms:** `0=` as logical not (479), dup-store `:x!` (473), character codes written as numbers (444), increment-and-store (347 for +1 alone), dropping one result of `/` (147), forced spaces after a subtracting `-` (107), countdowns `1-:` (98).
- **The 26 variables are B8Script's stack shuffle.** Over is written out only 30 times, but about 90 places park a value in a throwaway variable instead.

## Proposals

### Add to a variable and keep the result: `^`

**Problem.** Changing a variable and using the new value is the commonest multi-character idiom in the corpus:

| Pattern | Uses | Files |
|---|---|---|
| `x@1+:x!` increment, keep | 210 | 28 |
| `x@1+x!` increment | 137 | 32 |
| `x@1-:x!`, `x@1-x!` decrement | 48 | 19 |
| `x@N+…x!` add a constant | 27 | 9 |
| `x@N-…x!` subtract a constant | 16 | 7 |
| `x@y@+…x!` add a variable | 18 | 10 |

**Two forms considered** (◆ is the character):

| Form | Effect | `x@1+:x!` becomes | Saving across the corpus |
|---|---|---|---|
| A. Increment and fetch | `( addr -- n+1 )` | `x◆` | About 1,460 bytes. Covers +1 only |
| B. Add to a cell and fetch | `( n addr -- new )` | `1x◆` | About 1,330 bytes. Also covers −1 (`-1x◆`), ±N and +variable (`y@x◆`) |

Either is about 3% of all code, and a speed gain where it matters most: `x@1+:x!` is five or six dispatches, the new form two. Most sites are loop counters. A statement that doesn't need the value drops it: `1x◆;`.

**Cost.** About 10 bytes on the Z80 for A and 12 for B (load the cell, add, store, leave the result as TOS), similar on the other CPUs, plus the `O` range check on the store in checked builds.

**Leaning:** form B on `^`, read as "x up by 1": `1x^`.

**Done.** `^` is ( n addr -- new ), form B, on any cell. The corpus has 467 `^` sites: `1x^` or `1x^;` 347, `1~x^` 48, another constant 43, `y@x^` 21, `:x^;` 8. Code went from 47,683 to 46,321 characters (−1,362, 2.9%), and the `.B8S` files from 67,853 to 66,459 bytes. Interpreters: +4 to +15 bytes in the small and base builds of the Z80 and 8080, +7 to +32 on the 6502 and 6809. The fast builds fuse `^` after a variable as they fuse `@` and `!`, which costs most where each variable has its own handlers: about +310 on the 6502 and +727 on the 6809; the Z80 and 8080 fast images grew one 256-byte step, and two of the Windows fast files one or two 512-byte steps.

### XOR without `^`

Taking `^` means XOR goes. Its 58 uses, sorted by what they are doing:

| Use | Sites | Programs | Replacement | Cost |
|---|---|---|---|---|
| Flip the sign bit for an unsigned compare, `32768^` | 12 | LEDIT 8, MON 2, TINYBAS 2 | `32768+` | None: identical |
| Toggle a 0/1 byte, `1^` | 3 | LIGHTK, LIGHTR14, LIGHTS14 | `1%-` (1 − v) | +1 character. LIGHTK and LIGHTR14 are exactly 140 characters, but each also has `:z@+z!`, which becomes `:z^;` (−2), so they still fit |
| Clear a bit known to be set (undo a move), `m@^m!` | 1 | TICTAC | `m@%-m!` | +1 (277 of 280), if the bit is always set there (to check) |
| Toggle the side, 0 or 8, `c@8^c!` | 6 | CHESS | `8c@-c!` | None, if c is only ever 0 or 8 |
| Opposite direction, `l@2^` | 1 | FIFTEEN | `l@2+3&` | +2, if the directions are 0–3 (to check) |
| Mix a random number, `64R^` | 1 | IDOL | `64R+` | None, though the random sequence changes |
| Colour test, `8^8>` (piece 1–7) | 20 | CHESS | A word, or a different board encoding | See below |
| Genuine XOR: light patterns, nim-sum, the rest of CHESS's colour arithmetic | 14 | LIGHTS 4, NIM357 2, CHESS 8 | The XOR word below | About 15 bytes per program, and slower |

So **24 of the 58 go with no XOR at all**, and 34 need the word or a rework. CHESS holds 28 of those 34 and was written for speed, so it wants a different board encoding rather than a slower XOR word.

**Done.** CHESS needed no rework after all: its colour test `8^8>(` is `:8<&(` (nonzero for white pieces 1–6 only), and every other XOR there flips bit 3 of a value whose bit 3 is known, so it is a subtract (`c@8^` is `8c@-`). FIFTEEN's opposite direction is `2+3&`, IDOL's save-code scramble is `64R%- 63&` (r − v mod 64, which undoes itself; old save codes no longer load), and only LIGHTS (4 sites) and NIM357 (2) use the XOR word. NIM357 was golfed back to 278 of 280 characters. NIM357 is 273 of 280 characters; the word would push it over unless its other changes (`y@+y!` to `y^;`, and so on) win the room back.

**The XOR word:** `[X{:}%{:}%&{|}-]`, called as `X`, the same one character `^` costs today. Walking through 12 XOR 10:

| Step | Stack | Return stack | Why |
|---|---|---|---|
| | 12 10 | | |
| `{:}%` `{:}%` (over twice) | 12 10 12 10 | | a and b twice |
| `&` | 12 10 8 | | 1100 AND 1010 = 1000: bits in both |
| `{` | 12 10 | 8 | |
| `\|` | 14 | 8 | 1100 OR 1010 = 1110: bits in either |
| `}` | 14 8 | | |
| `-` | 6 | | 1110 − 1000 = 0110: bits in exactly one |

Every bit of a AND b is also in a OR b, so the subtraction never borrows: it only clears bits. It holds for all 16 bits, signs included (checked against 300 random pairs in ref.py).

**Why `32768+` equals `32768^`, and only for bit 15.** Adding a power of two to a value flips that bit only when the bit is clear; when it is set, the carry runs on into the bits above it. Bit 15 is the exception, because its carry falls off the top of the cell. So:

| To flip bit k | Works when |
|---|---|
| `x 32768+` | Always (bit 15 only) |
| `x 2^k +` | Bit k is known to be 0 |
| `x 2^k -` | Bit k is known to be 1 |
| `m x -` | x is only ever 0 or m (the 0/1 and 0/8 toggles above) |
| `x:m&:+-m+` (x − 2·(x AND m) + m) | Always, any single bit m |

### Negate with `~`, no negative prefix

**Problem.** `-` before a digit starts a negative number, so subtracting a number needs a space: `5- 3`. That forced space appears 107 times and is the commonest trap in the tips. Negating is `-1*` or `0%-` (26 uses). Of the 134 negative literals, 96 are `-1`.

**Proposal.** `~` negates; `-` always subtracts. `-5` becomes `5~`, the same length.

| | Bytes |
|---|---|
| Saved: the 107 forced spaces | −107 |
| Saved: `-1*` and `0%-` become `~` | about −50 |
| Lost: bitwise NOT becomes `~1-` (the 50 uses that aren't `~(`) | about +100 |
| The 30 `~(` else-by-NOT become `)(` | 0 or less |

About even in bytes; it removes the worst trap and the `-` look-ahead from every interpreter. A negative literal costs one more dispatch when it runs.

**Done.** All 107 forced spaces are gone, and the 26 `-1*` and `0%-` are `~`. The NOT sites were 87 in all (the 80 counted above, plus 7 inside TINYBAS's keyword handlers, which are code kept in strings), and far fewer were NOT of a value than counted above:

| What the NOT did | Sites | Now |
|---|---|---|
| Not equal, `=~(` `=~)` `=~\` | 27 | `-(` `-)` `-\` |
| Else by NOT, `:( a 0)~( b 0)` | 16 | `( a 0)( b 0)`; 6 of them across a line or a comment, by hand |
| NOT of a flag that is only tested | 18 | `0=` |
| None of several, `a=~ b=~&` | 14 | `a= b=\| 0=` (De Morgan) |
| Not equal ANDed with a −1/0 flag, `=~&` | 6 | `-&`: −1 AND d is d |
| `0=~`, nonzero as a flag, where only nonzero matters | 3 | Dropped |
| `0>~` | 1 | `1<` |
| NOT of a value | 2 | `~1-` (IDOL) |

Code went from 46,321 to 46,215 characters (−106) and the `.B8S` files from 66,459 to 66,225 bytes (−234). Across both changes: 47,683 to 46,215 characters of code (−1,468, 3.1%), 67,853 to 66,225 bytes. The interpreters lost the look-ahead: −12 to −19 bytes in the small and base builds (−7 in the 6809's unchecked ones; the Z80's base editor build, checked, stays at 1,944), and −25 to −52 in the 6502 and 6809 fast builds; the 8080's checked fast image and `B8SFE.EXE` each dropped back one step. Every program prints what it printed before, except IDOL's save codes and MON's "free memory starts at" line, which moves with the program's length.

### Free string escapes, hex and character literals

**Left as is**, by decision (feature creep and size). The analysis below is kept for reference.

**Finding.** After `/` in a string, every punctuation character from 21h to 3Fh except `/` and `"` is defined as "that character". `/#` prints `#`, which a string could hold anyway. **No program uses any of them.** That gives about 20 free escapes, and printing is where most of the gaps are.

| Escape (proposal) | Prints |
|---|---|
| `/#` | TOS as signed decimal (taken from the stack, as `/~` takes its row and column) |
| `/$` | TOS in hex |
| `/%` | TOS unsigned |

That frees `#` (95 uses, which become `"/#"$` or merge into the strings next to them) for a **hex literal**, `#1F3A`, as in MINT. A **character literal** can then be part of the literal syntax, `#'A`: a look-ahead like `-5`, not a new command. Character codes written as numbers appear 444 times.

### Over

**Left as is**, by decision (feature creep and size). The analysis below is kept for reference.

30 uses written out as `{:}%`, plus about 90 throwaway variables that over could replace. A native over saves about 2 characters at each variable site and 3 at each `{:}%`, about 260 bytes in all, and it needs a character. **The data is against it** unless clarity outweighs size. Note that `^` is no longer free.

### `\` leaving the word

**Left as is**, by decision (feature creep and size). The analysis below is kept for reference.

Where the `\` uses sit (block depth inside a word, or at the top level):

| | Depth 0 | 1 | 2 | 3+ |
|---|---|---|---|---|
| Inside a word | 131 | 48 | 8 | 68 |
| Top level | 5 | 10 | 26 | 1 |

The 131 at depth 0 already leave the word. The 161 deeper ones are loop breaks that would be lost. Leaving a whole word from inside blocks is emulated twice in the corpus (`x@\`). **The data is against changing it.** If a word exit is wanted, it has to come alongside the loop break, not instead of it.

### `` ` `` and `_`

**Left as is**, by decision (feature creep and size). The analysis below is kept for reference.

Today every load is `n_:x! `hex ;`: count the bytes by hand, add 1 for the RET, allocate, save the address, load, drop the end address.

| Option | Idea | Gain | Cost |
|---|---|---|---|
| Keep | As now | Nothing changes | The hand count and the +1 |
| Append loader | `` ` ``hex appends at the heap top, allocates the bytes and the RET, and pushes the start | No `_`, no count. Forth's HERE and `,` | Loading at a fixed address needs the heap top moved there first (`t@0_-_;`); one routine per load |
| Convert when loading | Loading the program turns `` ` ``hex into a length byte and binary, in place | The code sits where it is written; no heap | The skipper must step over binary by its length; the program text changes, which matters to editors and listings |
| Grave only executes | Bytes go in through a hex literal and `.` | One job per character | Machine code gets bulky |

A decimal cell table needs no language change: `[F:2*_%:2*{%}+%1({2-:{!}}1-:);]`, then `100 300 320 500 900 5F v!` (tested in ref.py). That is CHESS's 100-character fill in about 25. The count is still given by hand, and the data stack limits it to about 60 values.

### Arrays

**Left as is**, by decision (feature creep and size). The analysis below is kept for reference.

What building one by hand takes today, against MINT:

| Job | B8Script | MINT |
|---|---|---|
| Create and fill cells | `12_v!` then a store per cell; CHESS: `100v@2+!300v@4+!…` | `[100 300 320 500 900] v!` |
| Read cell i | `v@i@:++@` | `v i ?` (its variables push values) |
| Write cell i | `x v@i@:++!` | No operator documented; address arithmetic |
| Byte table | A string, or the hex loader | `\[1 2 3]`, `\?` |
| Size | Your own constant | `v /S` |
| Table of code | Anonymous blocks in cells, run with the eval word | `[:@ … ; …]`, `/G` |

The gap is creating and filling a cell table. `[` plus a non-letter is an error today, so it is free, but `[` means a definition, and a data form has to fit that meaning. Not for now.

### Unsigned compare and printing

**Left as is**, by decision (feature creep and size). The analysis below is kept for reference.

`32768^` (soon `32768+`) on both sides of `<` appears 12 times, in 3 programs. No character is free for an unsigned compare, so it stays an idiom; unsigned printing can be the `/%` escape above.

### Counted loops

**Done**: in [idioms.md](../docs/idioms.md#control-flow).

The countdown `n 1( … 1-: );` keeps the count on the data stack, which gets in the way of values the body wants from outside. A variable is bloated. Parking the count on the return stack keeps the outside stack clear:

```text
n 1( {  body  } 1-: );        index inside the body: }:{
100 3 1( { :# "-"$ }:{# " "$ } 1-: );"| "$#   →   100-3 100-2 100-1 | 100
```

The `{` and `}` read as brackets around the body, so the body must keep its own `{` `}` balanced. Like every `1(` loop it runs once for n = 0; wrap it in `:( … 0)` when n may be 0.

### The case ladder

**Done** (PR 53).

The stage changes `\` at `)(`: a block that completes skips the blocks after it; one that doesn't (a false flag, or `\`) hands over to the next.

```text
k@ :121=( ; yes 0)( :110-\ ; no 0)( :113-\ ; quit 0)( ; other 0)
```

| | Switch idiom today | Case ladder |
|---|---|---|
| Per case | `:110=( … 0)` | `( :110-\ ; … 0)`, 2 more |
| Tests made | Every case | Until the first match |
| Default | A flag of your own | The last block |
| Selector | Dropped afterwards; bodies must leave the stack alone | Dropped by the case that runs |

Second thoughts: the existing switch already works, and `\` inside a then-part now runs the else.

## Documents

**Done.** The spec kept its name, `b8script.md`, because other files and repositories link to it.

| File | Holds |
|---|---|
| b8script.md | Required behaviour only |
| tutorial.md | A short, straightforward tutorial |
| implementing.md | Techniques and the per-CPU appendices |
| benchmarks.md | Speed tables and how they were measured |
| idioms.md | Clearer, grouped by job |
| style.md | A style guide |
| cheatsheet.md | One page |

## Follow-ups

Small items left open after the rethink, none of them language changes.

| Item | Where it stands |
|---|---|
| **Speed ratios** | Not re-measured since PR 54 (`^`/`~`) and PR 53 (case ladder); [benchmarks.md](../docs/benchmarks.md) says so. Re-measure when convenient |
| **6809 fast build size** | Fusing `^` with each variable (PR 54) added about 702 bytes to the 6809 fast builds (the 6502 fast +260, the Windows fast .EXEs +512 to +1024). Decide whether the fusion is worth it there, or fuse less |
| **8080 fast checked build, `ANSI = 0`** | One page bigger (4,608 → 4,864) since the case ladder: the ladder's separate drop (`fs_brk`, 12 bytes) overshoots the table's page boundary by 4. Either share the drop with the false `)` again (costs that build's false `)` a `JM`) or find 4 bytes elsewhere |
| **IDOL save codes** | Codes saved before PR 54 no longer load: the save scrambling changed from XOR to `r − v` (both undo themselves) |
| **B8SIC's B8SCRIPT.COM** | Lives in the B8SIC repository and still runs the language from before the `)(` else, the case ladder, `^` and `~`. It needs a stage there, through the B8SIC coordinator, as do B8SIC's own `.b8a` scripts |
| **A fast XOR in machine code** | For XOR-heavy programs (XOR sprites, xorshift, CRCs), the Math kit's `X` word costs about 10 dispatches. On the Z80 and 8080 the same job is 11 bytes of machine code, checked in a Z80 emulator, not yet inside the interpreter: `12_:x! `D1E1C17DA96F7CA867E5D5 ;  [Xx@`]` (pop the return address, pop b and a, XOR the bytes, push the result, push the return address). Other CPUs need their own bytes |

## Data

### Commands

| Command | Uses | % | Files |
|---|---|---|---|
| digits | 12,954 | 27.2 | 52 |
| `a`–`z` | 6,335 | 13.3 | 51 |
| `@` | 4,741 | 9.9 | 51 |
| `A`–`Z` call | 3,043 | 6.4 | 46 |
| `!` | 2,366 | 5.0 | 51 |
| `+` | 2,359 | 4.9 | 52 |
| `:` | 1,961 | 4.1 | 52 |
| `(` `)` | 1,883 each | 3.9 | 52 |
| `=` | 1,070 | 2.2 | 49 |
| `"` | 938 | 2.0 | 52 |
| `-` subtract | 747 | 1.6 | 51 |
| `;` | 734 | 1.5 | 52 |
| `$` | 707 | 1.5 | 51 |
| `,` | 636 | 1.3 | 40 |
| `]` | 559 | 1.2 | 46 |
| `<` | 532 | 1.1 | 47 |
| `[X` define | 482 | 1.0 | 46 |
| `%` | 474 | 1.0 | 50 |
| `&` | 433 | 0.9 | 50 |
| `*` | 382 | 0.8 | 45 |
| `>` | 363 | 0.8 | 39 |
| `\` | 297 | 0.6 | 35 |
| `.` | 284 | 0.6 | 37 |
| `'` | 251 | 0.5 | 46 |
| `/` | 202 | 0.4 | 43 |
| `_` | 169 | 0.4 | 39 |
| `\|` | 149 | 0.3 | 29 |
| `-` negative | 134 | 0.3 | 31 |
| `{` `}` | 98 / 96 | 0.2 | 20 |
| `?` | 96 | 0.2 | 51 |
| `#` | 95 | 0.2 | 32 |
| `~` | 80 | 0.2 | 10 |
| `[ ` anonymous | 77 | 0.2 | 1 (IDOL) |
| `^` | 58 | 0.1 | 12 |
| `` ` `` load / execute | 10 / 5 | 0.0 | 2 / 3 |

### Idioms

| Idiom | Uses | Files |
|---|---|---|
| `0=` logical not | 479 | 47 |
| `:x!` dup-store | 473 | 48 |
| Character code compared (`NN=` `NN<` `NN>`) | 366 | 36 |
| `x@1+:x!` | 210 | 28 |
| `x@1+x!` | 137 | 32 |
| `/;` quotient only | 114 | 36 |
| `- ` + digit (forced space) | 107 | 34 |
| `1-:` countdown | 98 | 38 |
| `-1` literal | 96 | 24 |
| Character code emitted (`NN'`) | 78 | 27 |
| `256/;` / `255&` byte split | 59 | 30 |
| `x@1-…x!` decrement | 48 | 19 |
| `/%;` remainder only | 33 | 28 |
| `{:}%` over | 30 | 9 |
| `x@N+…x!` add a constant | 27 | 9 |
| `-1*` / `0%-` negate | 26 | 10 |
| `[M/%;]` mod word defined | 20 | 20 |
| `x@y@+…x!` add a variable | 18 | 10 |
| `x@N-…x!` subtract a constant | 16 | 7 |
| `32768^` unsigned flip | 12 | 3 |
| `[H` / `[D` hex print words | 9 | 7 |
| `n_` then a load | 6 | 2 |

## Method

- Files: `games/*.B8S`, `games/tweet*/*.B8S`, `programs/*.B8S`, `programs/cpm/*.B8S` (the .TXT files are excluded; they are for reading).
- Strings are reduced to one `"` and hex loads to one `` ` `` before counting, so their contents never count as commands. Whitespace is not counted.
- Pattern counts are regular expressions over that text (listed in `corpus_stats.py`); they are close, not exact. A number between 32 and 126 before `'`, `=`, `<` or `>` is counted as a character code, which catches a few plain numbers too.
- The `\` depths, the throwaway-variable scan and the XOR sites were separate one-off scans; the XOR sites were sorted by reading each one.
- Byte savings assume one character per replaced site and ignore whitespace a rewrite might add or remove.
