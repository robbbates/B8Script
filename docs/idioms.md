# B8Script Idioms, Tips and Tricks

**Contents**

- [How to read this](#how-to-read-this)
- [Kits](#kits)
  - [Kit letters](#kit-letters)
  - [Math kit](#math-kit)
  - [Random kit](#random-kit)
  - [Console kit](#console-kit)
  - [Strings kit](#strings-kit)
  - [Tables kit](#tables-kit)
  - [Stack kit](#stack-kit)
  - [Locals kit](#locals-kit)
  - [Double kit](#double-kit)
  - [Files under CP/M](#files-under-cpm)
- [Stack](#stack)
- [Arithmetic, comparisons and flags](#arithmetic-comparisons-and-flags)
- [Bits, bytes and hex](#bits-bytes-and-hex)
- [Control flow](#control-flow)
- [Words and code as data](#words-and-code-as-data)
  - [Objects](#objects)
- [Memory and data layout](#memory-and-data-layout)
- [Strings and output](#strings-and-output)
- [Input](#input)
- [Screen](#screen)
- [Random numbers](#random-numbers)
- [Game and real-time patterns](#game-and-real-time-patterns)
- [Machine code and the hex loader](#machine-code-and-the-hex-loader)
- [Making programs small and fast](#making-programs-small-and-fast)
- [Gotchas](#gotchas)
- [Debugging](#debugging)
- [Exercises](#exercises)
- [Sources](#sources)

## How to read this

This is a working collection of B8Script idioms, tips and tricks, grouped by the job they do. It gathers what were the spec's Idioms and Tips, the old tutorial's extras, and the tricks found in the tweet games and the commented game sources. The source file is named for each idea that came from a program. The language itself is defined in [b8script.md](b8script.md); [tutorial.md](tutorial.md) teaches it from the start, [style.md](style.md) says how to lay it out, and [cheatsheet.md](cheatsheet.md) fits the essentials on one page.

**Start with the [kits](#kits):** ready-to-paste words for modulo, random numbers, printing, strings and tables, each with a standard letter.

- **Stack effects** are written `( before -- after )`, top of the stack on the right; `R:` marks the return stack.
- **Letters are examples.** Word and variable letters in an idiom are only what its source used; rename freely. The [kits](#kits) are the exception: their letters are a standard, so that programs that use them read alike.
- **Flags** are −1 for true and 0 for false from comparisons, but `(`, `)` and `\` treat any nonzero value as true.
- **Hex** is written with an h (F000h); B8Script itself reads only decimal, so programs write 61440 or −4096.

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Kits

A kit is a set of words that many programs need, ready to paste at the top of a program. Each block is written as the commented `.TXT` sources are: a dropped string with the word's stack effect, then the definition. Paste only the kits you need; the comments cost nothing once the definitions have run, and a stripper takes them out.

### Kit letters

Every kit word has a standard letter, the one most programs already give it, so a reader who knows the kits knows what `M`, `R` or `L` does in any program. A letter means one thing in each kit, and the Loads with column below says which kits share none: the Double kit takes letters from the CP/M, Strings and Tables kits, and any other kits can be loaded together.

| Letter | Kit | Word | Effect |
| --- | --- | --- | --- |
| `A` | Math | Absolute value | `( n -- |n| )` |
| `B` | CP/M files | Call the BDOS | `( arg fn -- hl )` |
| `B` | Console | Print a byte in hex | `( n -- )` |
| `C` | CP/M files | One part of a file name (used by P) | `( dst n -- )` |
| `C` | Double | Negate a double | `( l h -- nl nh )` |
| `D` | Console | Print a hex digit | `( n -- )` |
| `F` | Tables | Fill a table of cells | `( v1 … vn n -- addr )` |
| `F` | Double | Scaled multiply, a×b÷c | `( a b c -- n )` |
| `H` | Console | Print a cell in hex | `( n -- )` |
| `I` | Math | Minimum | `( a b -- min )` |
| `J` | Math | Maximum | `( a b -- max )` |
| `K` | Random | Wait for a key, stirring the seed | `( -- key )` |
| `L` | Console | New line | `( -- )` |
| `M` | Math | Modulo | `( n d -- r )` |
| `N` | Console | Read a number | `( -- n )` |
| `O` | Stack | Pop from the heap stack | `( -- v )` |
| `P` | CP/M files | Put a file name into an FCB | `( text fcb -- )` |
| `P` | Double | Add two doubles | `( al ah bl bh -- sl sh )` |
| `Q` | Strings | Compare two texts | `( a b -- flag )` |
| `Q` | Double | Divide a double by a cell | `( l h d -- q r )` |
| `R` | Random | Random number below n | `( n -- r )` |
| `S` | Console | Print n spaces | `( n -- )` |
| `T` | CP/M files | The file name on the command line | `( -- text )` |
| `T` | Double | Multiply two cells into a double | `( a b -- l h )` |
| `U` | Stack | Push onto the heap stack | `( v -- )` |
| `V` | Locals | Make a variable local to the calling word | `( addr -- )` |
| `W` | Strings | Where a character is in a list | `( c list -- i )` |
| `W` | Double | Print a double | `( l h -- )` |
| `X` | Math | Bitwise XOR | `( a b -- a^b )` |
| `Y` | Console | Cursor to a row and column | `( row col -- )` |

`E`, `G` and `Z` belong to no kit.

| Kit | Letters | Variables | Needs | Loads with |
| --- | --- | --- | --- | --- |
| [Math](#math-kit) | `M` `A` `I` `J` `X` | none | nothing | every kit |
| [Random](#random-kit) | `K` `R` | `r` | `M` from Math | every kit |
| [Console](#console-kit) | `L` `Y` `S` `N` `D` `B` `H` | none | nothing (`B` needs `D`, `H` needs `B`) | every kit but CP/M files |
| [Strings](#strings-kit) | `Q` `W` | none | nothing | every kit but Double |
| [Tables](#tables-kit) | `F` | none | nothing | every kit but Double |
| [Stack](#stack-kit) | `U` `O` | `u` | nothing | every kit |
| [Locals](#locals-kit) | `V` | none | nothing | every kit |
| [Double](#double-kit) | `P` `C` `T` `Q` `W` `F` | none | nothing (`T` needs `P` and `C`, `Q` and `W` need `C`, `F` needs `T` and `Q`) | Math, Random, Console, Stack, Locals |
| [CP/M files](#files-under-cpm) | `B` `C` `P` `T` | `b`, and `t` and `c` as scratch | a CP/M build on a Z80 or 8080 | every kit but Double and Console |

**Letters left for the program.** A typical game loads Random, `M` and Console's `L` and `Y`: five letters, leaving 21. Math, Random, Console, Strings, Tables, Stack and Locals together take 20. Console's `B` is the CP/M kit's too, so a CP/M program that wants both renames one (HEXDUMP and LEDIT have their own hex printers). The Double kit's six letters are three of CP/M's, both of Strings' and Tables' one, so it loads with Math, Random, Console, Stack and Locals, 23 letters in all; a game that keeps a score past 32767 needs only its P, C and W. Take only the words you use: each kit's words stand alone, except where the table says one needs another.

**Where the letters came from.** `M` is modulo in 20 programs, `R` random and `K` the seeding key wait in 19, `L` a new line in 19, and `Y` the cursor word in 12. `A` is absolute value in 4 programs, `I` minimum in IDOL, `X` XOR in LIGHTS, `D`, `B` and `H` the hex printers in MON and HEXDUMP, `S` spaces in SKI and COPTER, `B` and `C` the CP/M gateway and name helper in HEXDUMP and LEDIT, and `N` a number reader in 7 programs. The rest are new. HEXDUMP and LEDIT call the CP/M kit's `T` and `P` `A` and `N`, which clashed with absolute value and the number reader; the programs keep their own letters, and the kit has new ones.

**The kits are not the language.** A kit letter is a convention, not a reserved name: a program that loads no kit, or that needs a letter a kit uses, is free to use it for anything.

### Math kit

```text
"Math kit: M A I J X. Needs nothing.";
"M: ( n d -- r )  the remainder of n / d, with n's sign";
[M/%;]
"A: ( n -- |n| )  absolute value";
[A:0<(~0)]
"I: ( a b -- min )  the smaller";
[I{:}%{:}%>(%0);]
"J: ( a b -- max )  the larger";
[J{:}%{:}%<(%0);]
"X: ( a b -- a^b )  bitwise XOR: (a OR b) - (a AND b)";
[X{:}%{:}%&{|}-]
```

- **M** is the quotient's remainder, so it takes the dividend's sign: `7~ 3M` is −1. For a result of 0 to d−1 when n may be negative, add d first: `n d+ dM` (see *Positive modulo* under [Arithmetic, comparisons and flags](#arithmetic-comparisons-and-flags)).
- **I and J** copy both values with over twice, compare, swap when needed and drop the top one. `5~ 2I` is −5, `5~ 2J` is 2.
- **X** works because every bit of a AND b is also set in a OR b, so the subtract never borrows. It is slow next to a command: where the bits are known, an add or a subtract does the job (see *XOR and toggles* under [Bits, bytes and hex](#bits-bytes-and-hex)).

### Random kit

```text
"Random kit: R, seeded by the idle event or by K. Needs M (Math kit). Uses r.";
0r!
"[3: the idle event: count in r while any 0? waits: the player's timing seeds the generator";
[3 1r^;]
"R: ( n -- r )  a random number from 0 to n-1 (n from 1 to 256)";
[Rr@25173*13849+:r!256/;255&%M]
"K: ( -- key )  in place of [3, for a program whose [3 does something else: wait for a";
"   key, counting in r";
[K0 1(;1r^;1?;:0=)]
```

- **Seed with the idle event.** `[3 1r^;]` counts in r while any `0?` waits, so every plain `0?` stirs the seed, and the program needs no word for it.
- **Or seed with K,** where `[3` does something else (a program that animates while it waits, say). K counts in r as it waits; call it wherever the program waits for a key, and each wait stirs the seed again. Paste one of the two, not both.
- **Wait for a key before the first R,** on a title screen's "press a key": without one, the numbers come out the same every run.
- **R uses the high byte** of a linear congruential generator, `r × 25173 + 13849`, because its low bits repeat quickly. n must be 1 to 256; never 0 (a divide by zero).
- **It goes through every one of the 65,536 states in one cycle,** whatever the seed. A step `r × a + c` on a 16-bit cell does that when c is odd and a − 1 divides by 4: 13849 is odd and 25172 is 4 × 6293. So a loop that runs until chance finishes it, such as a random walk, can't go round a short cycle for ever.

### Console kit

```text
"Console kit: L Y S N D B H. Needs nothing.";
"L: ( -- )  new line";
[L"/;"$]
"Y: ( row col -- )  cursor to a row and column, both from 0";
[Y"/~"$]
"S: ( n -- )  print n spaces; nothing for 0 or less";
[S1(:1<\32'1-1);]
"N: ( -- n )  read a number from the keys, echoing the digits; any other key ends it";
[N0 1(0?:48<{:57>}|\:'48-%10*+1);]
"D: ( n -- )  print 0-15 as one hex digit";
[D:9>7&+48+']
"B: ( n -- )  print n's low byte as two hex digits. Needs D";
[B255&:16/;15&D15&D]
"H: ( n -- )  print a cell as four hex digits. Needs B";
[H:256~&256/;BB]
```

- **Y** is one character shorter at each place than writing the escape, `5 10Y"Hi"$` against `5 10"/~Hi"$`, so its eight characters pay off after about eight places. A program with only a few places can write the escape and skip Y.
- **N** keeps the total on the stack and takes no variable. It has no Backspace; for a number the player can correct, read a line with `n~?` and walk it (see *Number from a typed line* under [Input](#input)).
- **D has no branch:** `9>` is all ones for 10–15, so `7&` adds the 7 that separates `9` from `A` in ASCII. **B** takes the low byte first (`255&`), so its divide by 16 is right for any cell, a negative one too. **H** prints the high byte, then the low one: `256~&` keeps the high byte's bits (FF00h), so the divide by 256 is exact even on a negative cell, where `/` (which truncates toward zero) would round the wrong way. B and H together are 36 bytes, where the older H alone, which masked and divided each nibble, was 45 (MON, 2026-12-18).

### Strings kit

A text ends at a `"` or at any byte below 32, so a string in the program (which ends at its quote) and a line typed with `n~?` (which ends at CR) can be compared and searched alike.

```text
"Strings kit: Q W. Needs nothing.";
"Q: ( a b -- flag )  true if the texts at a and b are the same up to their ends";
[Q1({:}%{:}%,:32<{:34=}|0=&%,:32<{:34=}|0=&:{=}{:}%&0=\;1+%1+%1){;;}]
"W: ( c list -- i )  where character c is in the list string, from 0, or -1";
[W:{%1(%:,{%:}:32<{:34=}|{=}{:}%{:}%|\;;%1+%1);%;%}-%0=(;1~0)]
```

| Call | Gives |
| --- | --- |
| `"abc""abc"Q` | −1 |
| `"abc""ab"Q` | 0 |
| `40~?"quit"Q` | −1 if the player typed quit |
| `0?"wasd"W` | 0 to 3 for w, a, s or d; −1 for any other key |

- **How Q works.** Each pass fetches a byte from each text and turns an end (`:32<{:34=}|0=&`: below 32, or a quote) into 0. It leaves the loop when the bytes differ or both are 0, with the `=` flag as the answer: −1 if they ended together, 0 if they differed.
- **How W works.** It parks the list's start on the return stack, walks the list, and leaves the loop at a match or the end. The place is the walk's address less the start.
- **Both compare raw bytes,** so `/` escapes in a string count as two characters, and capitals differ from small letters: fold a key first with `32|` (see *Fold a key* under [Bits, bytes and hex](#bits-bytes-and-hex)).
- **A list of longer names** goes in fixed-width records, `"Sol     Vega    Rigel   "`, and the n-th is `%8*+` from its address (see *Fixed-width records in a string* under [Memory and data layout](#memory-and-data-layout)).

### Tables kit

```text
"Tables kit: F. Needs nothing.";
"F: ( v1 ... vn n -- addr )  allocate n cells on the heap, store the values in order";
"   (v1 in cell 0) and leave the table's address. The values ride on the data stack,";
"   so one call takes no more than it holds: about 60, fewer inside words and blocks";
[F:2*_%:2*{%}+%1({2-:{!}}1-:);]
```

`100 300 320 500 900 5F v!` makes a table of five cells at v, and `v@i@:++@` reads cell i. CHESS fills its 16 piece values this way, with F's body written in place, since CHESS gives every letter a word of its own. For bytes, or any data with no arithmetic to do, a string or the hex loader holds it in the program text instead (see [Memory and data layout](#memory-and-data-layout)).

### Stack kit

```text
"Stack kit: U O. Needs nothing. Uses u.";
"Set up: allocate n bytes for n/2 cells; u points at the top cell, so it starts";
"  one cell below the block. 64_2-u! makes a stack of 32 cells.";
64_2-u!
"U: ( v -- )  push v onto the heap stack: one cell up, then store";
[U2u^!]
"O: ( -- v )  pop the top cell off the heap stack: fetch, then one cell down";
[Ou@@2~u^;]
```

A third stack, as deep as the heap allows, for programs that need more room than the two built-in stacks give. `^` (add to a cell and fetch) does the pointer work, so push is `2u^!` and pop is `u@@2~u^;`; written in place, without the words, they cost no return entry at all. `u@@` reads the top without popping.

What it can and can't move:

- **Values parked across a call.** A `{ … }` that holds a value while a word recurses keeps it on the return stack for the whole call, at every level. `U … O` keeps it on the heap: TICTAC's `v@{TN;v@~T}v!` would be `v@UTN;v@~TOv!`, seven return entries fewer at its deepest.
- **Not calls or blocks.** Every word call and every open block still takes a return entry: the kit can't deepen recursion as such. For that, turn the recursion into a loop with its own stack, as below.

**Recursion as a loop with its own stack.** Push the first job, then loop: pop a job, do it, and push the jobs it leads to. A 0 pushed first marks the bottom, so the loop ends when it pops it and needs no depth count. A flood fill, counting the open cells (`.`) around cell 11 of a 10-wide map, with walls (`#`) all round:

```text
200_2-u!
"###########..#.....##..#.##..##.....#..###########"g!
0c! 0U g@11+U
1( O:(
     :,46=( :35%. 1c^;
            :1+U :1-U :10+U 10-U 0)(
          ; 0)
   1 0)
)
c@#
```

It prints 19. Each popped cell that is still open is marked as a wall (so it is counted once), counted, and its four neighbours pushed; a cell that isn't open is dropped. However big the region, the built-in stacks never go past 4 cells each: the depth is all on the heap stack. Written as a recursive word, the same fill would take several return entries for every cell of the longest path.

- **Size the block for the worst case.** There is no check: a push past the end writes over whatever follows on the heap. A fill can push up to four cells for every cell it opens, less the ones it pops, so give it room. Allocate the stack last, or release it with `_` when done.
- **One stack, one variable.** For two at once, give the second its own variable and copy the words with that letter.

### Locals kit

```text
"Locals kit: V. Needs nothing.";
"V: ( addr -- )  make that variable local to the word that calls V. Its value";
"  now is put back when the word returns, whichever way it leaves: its ], a \";
"  at its own level, or E. Call V first in the body: [F nV n! ... ]";
[V}%:@{{[ }}%!]{{]
```

The 26 variables are global, so a word that uses one as scratch breaks any caller that still needs it, and a recursive word overwrites its own value at every level. `xV` at the start of a word fixes both: x keeps its caller's value however the word ends. Each local costs two characters, and there's no restore code to write and no exit to miss.

```text
[F nV n! n@1>( n@1-F n@* 0)( 1 0)]
7F#
```

That prints 5040: each F has its own n, so `n@*` after the recursive call still sees this level's value. Several locals are made one after another, `[K iVjV ... ]`, and are put back in reverse order.

**How it works.** `]` jumps to whatever address is on top of the return stack, so V leaves its word a different address to return to. Inside V, with the variable's address on the data stack:

| Step | Data stack | Return stack (top on the right) |
| --- | --- | --- |
| Called by `xV` in word W | `x` | `C B` (C: W's caller, B: the text after `xV`) |
| `}%` | `B x` | `C` |
| `:@{` | `B x` | `C old` |
| `{` | `B` | `C old x` |
| `[ }}%!]` pushes the address S of `}}%!]` | `B S` | `C old x` |
| `{{` | | `C old x S B` |
| `]` jumps to B | | `C old x S` |

W runs on. When W's `]` returns, it jumps to S, where `}}%!` stores the old value back into x and `]` jumps to C, the real caller. With two locals the first restore returns into the second, so the chain unwinds by itself. V needs no variable of its own: the anonymous block holds the restore code, and pushes its address as V runs.

**What it does and doesn't do.**

- **Every way out restores.** W's own `]`, a `\` at W's own level, and the [exit idioms](#words-and-code-as-data) `[E};]` and `[E};1(}};{1-:);]` all end with a `]` that lands on the restore code.
- **It's dynamic scope, not private names.** A word that W calls sees W's value of x, and can change it, until W returns. Every word that uses x as scratch should make it local itself. The value is put back when W returns, not when a callee does.
- **It doesn't give more than 26 names.** A word that needs many cells can make one variable local and point it at a block, with numbered cells as in `[G:+g@+]` (IDOL).
- **Call V before parking anything.** V sits on the return stack under the word's `{ }` values and block starts, which is fine as long as they balance, as they must anyway. A value parked before `xV` is buried under the restore entries.
- **The word's own return address is no longer on top.** A word that reads it with `}` (to take inline data after its call, say) gets the restore address instead. Don't use V in such a word.
- **Three return entries per local, for as long as the word runs.** Every build guarantees 64. A recursive word with two locals takes seven entries per level (two locals and its own return address), more inside blocks, so deep recursion runs out sooner.
- **It costs speed.** Each local runs about 17 characters per call: the call to V, V's body and the restore. A hand-written `x@{ … }x!` runs about 4, but misses any exit that skips its `}x!`. In a hot inner word, prefer the stack.
- **The restore code is in V's text.** Don't redefine V while a word that used it is still running.

### Double kit

A double is a number in two cells, low cell under high cell, high on top: `( l h )` holds h×65536 + l, from −2,147,483,648 to 2,147,483,647 in two's complement. It is for scores, money, counts and timers past 32767, and for a product that would overflow a cell.

```text
"Double kit: P C T Q W F. Needs nothing. A double is ( l h ), high cell on top.";
"P: ( al ah bl bh -- sl sh )  add two doubles, signed or unsigned alike";
[P{%{32768+:{+:}<{32768+}}%-}+]
"C: ( l h -- nl nh )  negate a double";
[C%:~{0={~1-}-}%]
"T: ( a b -- l h )  multiply two signed cells into a signed double. Needs P and C";
[T:0<:{(~0)%:0<:{(~0)0%16 1({:0<{:+%:0<{:+}{%}-}({{:0}}P0)}1-:);{%;}}}-(C0)]
"Q: ( l h d -- q r )  divide a signed double by a signed cell, truncating toward";
"  zero as division does: r has the double's sign. q must fit in a cell, and d";
"  must not be 0. Needs C";
[Q:0<:{(~0){:0<:{(C0)}}%{32768+16 1({{:+%:0<{:+}{%}-32768+}{:}%{:}%<0=(:{-%1+%}0)}1-:);;32767&}(~%~%0)}(%~%0)]
"W: ( l h -- )  print a signed double in decimal. Needs C";
[W:0<(45'C0)0%{%}1(0 2 1({%:255&%256/0<+255&{%}%256*+10/%{256*+10/%}256*+%{%}}1-:);48+%{%}{:}%{:}%|);;:(':);]
"F: ( a b c -- n )  a times b divided by c, truncating toward zero; a times b may";
"  overflow a cell, the answer must not. Needs T and Q";
[F{T}Q;]
```

Every word is signed except P, which is the same for both. Each word stands alone except where its comment names another, so a game that only adds to a score and prints it loads P, C and W. Four more jobs need no word:

| Job | Code | Effect |
| --- | --- | --- |
| Subtract | `CP` | `( al ah bl bh -- dl dh )`: negate the second, then add |
| A signed cell to a double | `:0<` | `( n -- n h )`: the high cell is −1 for a negative n, else 0 |
| An unsigned cell to a double | `0` | `( u -- u 0 )` |
| A double back to a cell | `;` | `( l h -- l )`: right when the value fits in a cell |

A score past 32767: `s@ t@ 10 0P t!s!` adds 10 to the double in s and t, and `s@t@W` prints it.

**The cost of each word.** Dispatches are the characters run per call on `ref.py`, as an average over random arguments; the time is a rough figure for the Z80 at 7.3728 MHz, from about 160 cycles a dispatch plus `*` and `/` at about 900 and 1,500 (see [benchmarks.md](benchmarks.md)). The stacks are the deepest each word goes, beyond its arguments on the data stack and from the call on the return stack (its own call included).

| Word | Size | Dispatches | Z80 time | Data stack | Return stack |
| --- | --- | --- | --- | --- | --- |
| P add | 28 | 20 | 0.4 ms | +0 | 4 |
| C negate | 14 | 16 | 0.4 ms | +1 | 3 |
| `CP` subtract | | 36 | 0.8 ms | +1 | 4 |
| T multiply | 73 | 680 | 15 ms | +3 | 10 |
| T multiply, fast (below) | 143 | 119 | 4 ms | +5 | 6 |
| Q divide | 107 | 680 | 15 ms | +2 | 8 |
| W print | 106 | 1,090 | 40 ms | +14 | 5 |
| F scaled multiply | 5 | 1,390 | 30 ms | +2 | 12 |

Sizes count the body, from the letter to the `]`. W's time grows with the number of digits; the others hardly vary. A test, `B8Script-interpreters/testing/test_double.py`, runs every word here on `ref.py` against Python's own integers, over edge and random values; `--measure` prints the sizes, dispatches and stack depths, and the `*` and `/` each call runs, from which the times are reckoned.

**The fast multiply** is twice the size and about four times faster: it takes the low cell straight from `*`, which keeps the low 16 bits of any product, and builds the high cell from the products of the bytes. It needs nothing else, so it also saves loading P and C for T:

```text
"T: ( a b -- l h )  multiply two signed cells into a signed double: the fast one";
[T{:}%{:}%*{{:}%256/0<+{:}%:255&%256/0<+{{:}%*%}*%:255&{256/0<++}{{%255&%:255&%256/0<+{{:}%*%}*}}{%}%:255&{256/0<+{%}+%}+{%}%256/0<+255&+256/;+}%]
```

**How the carry works.** B8Script compares signed, but a carry is an unsigned question: the low cells carry exactly when their sum, taken as unsigned, is smaller than either of them. Flipping the top bit of both sides with `32768+` turns an unsigned compare into a signed one, so P flips bl, adds al to it (which gives the flipped sum), and compares the flipped sum with the flipped bl: the flag is −1 on a carry. Flipping the sum back and subtracting the flag from ah adds the carry; then bh is added. C uses the same rule: a double is negated by inverting both cells and adding 1, and that 1 carries into the high cell only when the low cell was 0. So the low cell becomes `~` of itself, and the high cell its inverse (`~1-`), plus 1 when the low cell was 0.

**How the multiply works.** T makes both cells positive, keeping their signs on the return stack, and does shift-and-add: the multiplier goes in the high half of a double with 0 below it, and the multiplicand waits under it. Sixteen times, the double shifts left one bit, and when the bit that falls off the top was 1, the multiplicand is added in with P. The multiplier's bits leave from the top as the product's bits fill in from the bottom, so after the sixteenth shift the double is the product. The shift is `:+` on the low cell, and `:+` on the high cell less the bit carried out of the low one: `:0<` reads that bit as −1 before the low cell doubles. If the signs differed, C negates the product. Products of 32768 (from −32768) work, as the shifts treat the cells as unsigned.

**How the divide works.** Q is the same machine run backwards, a restoring division. It makes the double and the divisor positive, keeping the signs. The remainder lives in the high cell and the quotient in the low cell. Sixteen times, the double shifts left, and if the high cell is now at least the divisor (an unsigned compare, made with `32768+` as in P), the divisor is taken off the high cell and 1 is added to the low cell, the quotient bit just made room for. The divisor is at most 32768, so the remainder never needs a seventeenth bit. Then the quotient takes the sign of the double times the divisor's, and the remainder the sign of the double, as `/` gives them. A quotient that doesn't fit in a cell comes out wrong without a warning, as does a divisor of 0.

**How the print works.** W prints a minus sign and negates a negative double, then divides it by 10 again and again, a byte at a time from the top: each step divides the remainder so far times 256 plus the next byte, which is below 2,560 and fits in a cell. Each remainder is a digit, kept on the data stack above a 0 until the double is 0; then the digits come off in order. That is why W's data stack goes 14 deep at 10 digits.

- **Letters shared with other kits.** P, C and T are the CP/M kit's letters too, Q and W the Strings kit's, and F the Tables kit's. A program that needs one of those kits with this one gives one side's word a free letter (`E`, `G` or `Z`) in its own copy, and changes the calls that use it.
- **A double in variables** is two cells: `s@t@` fetches it as `( l h )`, and `t!s!` stores it back. In a block at a, `a@@ a@2+@` fetches one and `a@2+! a@!` stores it.
- **Compare two doubles** by subtracting. `CP|0=` is true when they are equal, always. `CP%;0<` is true when the first is smaller, as long as their difference fits in a double: values within about two billion of each other.

### Files under CP/M

B8Script has no file commands. On a CP/M build the grave is the way in: one machine-code routine calls the BDOS, and everything else (the FCB, the record buffer, the file's name) is B8Script. The routine is 8080 code, so one copy serves the Z80 and the 8080 builds. HEXDUMP, a file viewer, and LEDIT, a line editor, carry the kit; they call the kit's `T` and `P` `A` and `N`.

```text
"CP/M file kit: B C P T. Needs a CP/M build on a Z80 or 8080. Uses b, and t and c as scratch.";
"The guard: the version-and-flags cell names a Z80 (18) or an 8080 (34) under CP/M, with 254& dropping the version and the checked bit";
0_2+@254& :18= %34= | 0=:("Needs CP//M on a Z80 or 8080./;"$0)\
"B: ( arg fn -- hl )  call BDOS function fn with arg in DE; its result in HL";
14_:b! `E1D1E3C54BEBCD0500C1D1E5D5 ;
[B b@` ]
"C: ( dst n -- )  for P: copy one part of the name from t, in capitals, up to n characters";
[C 1( t@,:33<{:}%46=|:{(;0)}\ :96>{:}%123<&32&- %:0>:{(1-{{:}%.1+}0)}0=(%;0) 1t^; 1);;]
"P: ( text fcb -- )  put the file name at text into the 36-byte FCB at fcb";
[P c! t!
  36 1(1-:c@+0%.:);
  11 1(:c@+32%.1-:);
  t@1+,58=( t@,95&64-c@. 2t^; 0)
  c@1+ 8C
  t@,46=( 1t^; c@9+ 3C 0)]
"T: ( -- text )  the first name after the program's own on the command line, or 0";
[T 129 1(:,32=:(%1+%0)) 1(:,32>:(%1+%0)) 1(:,32=:(%1+%0)) :,33<(;0 0)]
```

**The guard** comes first, before any machine code is loaded. It reads the [version-and-flags cell](b8script.md#memory-heap-and-machine-code) before anything is allocated over it, and passes only on a CP/M runner on a Z80 or an 8080: CPU 1 or 2, sub ID 1. `254&` keeps the CPU and sub ID fields, so 18 and 34 are the two values that pass. Anywhere else the program says so and ends.

**The gateway** B is 13 bytes of position-independent code and the loader's RET:

| Bytes | Instruction | Does |
| --- | --- | --- |
| `E1` | `POP HL` | The return address |
| `D1` | `POP DE` | fn |
| `E3` | `EX (SP),HL` | arg into HL, the return address back on the stack |
| `C5` | `PUSH BC` | Keep the reading position, as the contract asks |
| `4B` | `LD C,E` | The function number |
| `EB` | `EX DE,HL` | arg into DE |
| `CD0500` | `CALL 0005h` | The BDOS, which returns its result in HL (and A) |
| `C1` | `POP BC` | |
| `D1` | `POP DE` | The return address |
| `E5` `D5` | `PUSH HL`, `PUSH DE` | The result becomes TOS |
| `C9` | `RET` | Written by the loader |

A function that returns a byte gives it in L, and H need not be zero: mask the result with `255&` where it is tested.

| Word | Effect | Does |
| --- | --- | --- |
| P | `( text fcb -- )` | Name to FCB: all 36 bytes zeroed, an optional `d:` drive, up to 8 and 3 characters in capitals, blank-padded, extra characters dropped. The name ends at any character at or below space |
| C | `( dst n -- )` | For P: copies one part of the name from t, in capitals, up to n characters, and stops at a dot or the name's end |
| T | `( -- text )` | The first name after the program's own in the command tail, or 0 if there is none |

With no name on the command line, ask for one: `T :0=( ; "File: "$ 14~? "/;"$ 0) f@P`. By convention f holds the FCB (36 bytes) and d the record buffer, both on the heap.

**The calls the programs make**, each one line (f is the file's FCB, g LEDIT's temporary one):

| Call | Code | Does | Source |
| --- | --- | --- | --- |
| Set the DMA (26) | `26B;` | With the buffer's address under it | both |
| Open (15) | `f@15B255&255=` | True if there is no such file | both |
| The size (35) | `f@35B; f@33+@s!` | The size in records, at FCB+33 | HEXDUMP |
| Read a random record (33) | `[R f@33+! 26B; f@33B;]` | `( buf rec -- )`: the record number is a cell at FCB+33, and FCB+35 stays zero. HEXDUMP calls it R; give it a free letter (`G`) in a program with the Random kit | HEXDUMP |
| Read the next record (20) | `e@26B; f@20B255&\` | Into the text at e, the DMA set first; anything but 0 is the end of the file, and leaves the loop | LEDIT |
| Delete (19) | `g@19B;` | The result (255 if there was no such file) is dropped | LEDIT |
| Make (22) | `g@22B255&255=` | True if the file can't be made | LEDIT |
| Write the next record (21) | `:26B; g@21B255&z!` | From the address under it; anything but 0 (a full disk) is kept in z | LEDIT |
| Close (16) | `g@16B255&255=` | True if it failed: until a written file is closed, the directory doesn't hold it | LEDIT |
| Rename (23) | `f@ g@16+ 12 M` then `g@23B255&255=` | The new name goes at FCB+16 (M is LEDIT's move, below) | LEDIT |

**Code that jumps.** A routine with a loop can't be position-independent on the 8080, which has no relative jumps. So after the load the program stores the jumps' targets into the code, and stores the arguments into it at each call, in place of the zeros it was loaded with. Such a routine takes nothing from the data stack. LEDIT's move, `( src dst n -- )`, is 24 bytes; when the blocks overlap upward it is given the ends, and its two INCs are stored over with DECs (2Bh, 1Bh). LEDIT calls it M and the scanner below S, the letters of the Math kit's modulo and the Console kit's spaces: a program that loads those kits gives them free letters, such as U and V.

```text
25_:m! `C5210000110000010000 `78B1CA00007E1223130BC30000C1 ;
m@23+ m@13+! m@10+ m@21+!
[M m@8+! {:}%{:}%32768+%32768+>:{( m@8+@1-:{+%}+% 0)} 8&:35+m@17+. 19+m@18+. m@5+! m@2+! m@` ]
```

Its scanner, `( start limit c k -- p left )`, finds the k-th byte c before limit: a line by its number, the ^Z that ends a text, the CR that ends a typed line. Machine code moves or scans a byte in about 60 clock cycles, where a loop in B8Script takes about 2,600.

```text
43_:s! `C5210000110000010000 `78B1CA00007DBBC200007CBACA0000 `7E23FE00C200000BC30000 `D1E3C5E5424B ;
s@36+ :s@13+! s@23+! s@25+ s@18+! s@10+ :s@30+! s@34+!
[S s@8+! s@28+. s@5+! s@2+! s@` ]
```

- **The FCB and the buffer go on the heap.** A checked build stops with `O` on any `!` or `.` below the letter page, so 005Ch and 0080h may be read but not written.
- **Set the DMA before the first read.** The runner's loader leaves it just past the program text, where the heap starts.
- **Take the name from the command tail.** The loader's open of the program file overwrites the second FCB at 006Ch, so a name given on the command line is parsed from 0080h: a length byte, then the text, ending in NUL. `B8S HEXDUMP.B8S FILE.COM` leaves ` HEXDUMP.B8S FILE.COM` there.
- **The code must keep BC,** which the gateway does; the grave restores IX and IY after the call.
- **Memory ends at the BDOS.** The jump at 0005h names it, so `6@256~&` is the page where the heap ends. A checked build lets a program store anywhere from the heap top up to that page without allocating it, so LEDIT keeps its text there, and reads and writes the records straight into and out of it.
- **Write a new file, then rename it.** LEDIT writes NAME.$$$, closes it, deletes NAME and renames NAME.$$$ to NAME, so a write that fails (a full disk) leaves the old file as it was. The last record is padded with ^Z, CP/M's end of a text file.

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Stack

B8Script has only dup, drop and swap, so every other shuffle is built from those plus the return stack: park a value with `{`, work under it, bring it back with `}`.

| Name | Code | Effect |
| --- | --- | --- |
| over | `{:}%` | `( a b -- a b a )` |
| rot | `{%}%` | `( a b c -- b c a )` |
| -rot | `%{%}` | `( a b c -- c a b )` |
| nip | `%;` | `( a b -- b )` |
| tuck | `:{%}` | `( a b -- b a b )` |
| 2dup | `{:}%{:}%` | `( a b -- a b a b )` |
| 2drop | `;;` | `( a b -- )` |
| Copy the parked value | `}:{` | Like Forth's R@ |

**From the programs**

| Name | Code | What it does |
| --- | --- | --- |
| Read-modify-write a cell | `:@ 10+ %!` | Keeps the address under the value; `%!` brings it back on top to store (SUPERTRK, LIGHTS) |
| Change a byte in place | `:,1+%.` | `( addr -- )` adds 1 to a byte (KLONDIKE, BATTLE) |
| Update and keep the new value | `:@ f@- :{ %! }` | Parks a copy of the result across the store (SUPERTRK) |
| Read and mark | `:,%1%.` | `( addr -- old )` leaves the old byte and sets it to 1 (DUEL) |
| Store with the value pushed last | `1%.` | Address first, then value, then swap (LIFE, GREED) |
| Store and keep | `:x!` | `( n -- n )` stores n in x and leaves it for what comes next, as `i@1+:i!` did before `^` (the commonest pair in the corpus) |
| One value into two variables | `11:y!x!` | Dup, then two stores: the ball starts at 11, 11 (BRKOUT28) |
| Value and flag in one | `4:( ... 1-:)` | A nonzero count is already true, so `:` makes the loop flag (TICTAC) |
| Count up, print after | `0 1( ... 1+1)#` | The score sits under the loop; a `\` inside ends it (SKI) |
| Fold results under a loop | `0 0i! 1( ... \| 1i^ 16<)` | Start at 0 and OR each test in; start at −1 and AND for "all hold" (G2048, BATTLE, LIGHTS) |
| Dummy value for a retry loop | `0 1( ; try test)` | Each pass drops the last try; the accepted one is left (ROBOTS, the K word) |
| Park a copy across a call | `:{ ... S }` | One copy is used now, the parked one after S (G2048) |
| Fill a table from the stack | `27i! 1( i@2*t@+! 1~i^ 1~>)` | Push all the constants, then store them counting down (TETRIS) |
| Accumulate under an index | `6 1(:G@{%}+%1+:14<);` | The sum rides under the index; `{%}` swaps it up past the index to add, and `%` puts the index back on top (IDOL) |

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Arithmetic, comparisons and flags

True is all ones (−1), so a flag can be used as a mask, added, or multiplied without a branch.

| Name | Code | Effect |
| --- | --- | --- |
| Negate | `~` | Two's complement; a negative number is written this way: `5~` is −5 |
| Absolute value | `:0<(~0)` |  |
| Sign | `:0<%0>-` | −1, 0 or 1 |
| Min | `{:}%{:}%>(%0);` | `( a b -- min )` |
| Max | `{:}%{:}%<(%0);` | `( a b -- max )` |
| Quotient | `/;` | `( a b -- q )` |
| Remainder | `/%;` | `( a b -- r )`, with a's sign |
| Modulo word | `[M/%;]` | `( n d -- n mod d )` |
| Square, cube | `:*`, `::**` | Copies, then multiplies (tutorial) |
| Double | `:+` | Faster than `2*` everywhere |
| Halve, toward zero | `2/;` | Fast everywhere |
| Add to a variable | `1x^` | Adds 1 to x and leaves the new value; see below |
| Flag to 1 or 0 | `0=1+` |  |
| Branchless select | `flag n&` | n if true, else 0 |
| Logical not | `0=` | Right for a flag or any value |
| Not equal, in a test | `-(`, `-)`, `-\` | a−b is nonzero exactly when a ≠ b; use `=0=` when you need a real flag |
| Both results of a divide | `i@40/ x! y!` | One division gives column and row |

Min and max work by copying both values, comparing, swapping when needed, and dropping the top one.

**NOT and negate.** `~` negates. There is no NOT command: what to write depends on what the NOT was for.

| Job | Code | Why |
| --- | --- | --- |
| Logical NOT of a flag | `0=` | True for 0, false for anything else, so it also works on a value |
| Bitwise NOT of a value | `~1-` | NOT x is −x − 1 (IDOL) |
| Not equal, in a test | `-(`, `-)`, `-\` | Not `=0=(`: the difference is already nonzero exactly when the two differ (most games) |
| Not equal, ANDed with a −1/0 flag | `h@0> c@113-&` | −1 AND d is d, so the result is nonzero exactly when both hold (DUNGEON, TINYBAS) |
| None of several | `a@32=a@58=\|0=` | NOT a AND NOT b is NOT (a OR b): one `0=` for all of them (TINYBAS, DUNGEON, WUMPUS) |
| Not above | `1<` for NOT `0>` | On whole numbers, x ≤ 0 is x < 1 (TINYBAS) |
| Else | `flag( then 0)( else 0)` | Not `:( then 0)0=( else 0)`: `)(` needs no second flag (DUNGEON, SUPERTRK, TETRIS, TINYBAS, HEXDUMP) |
| Clear bits | `:m&-` | x − (x AND m) can't borrow; `m~1-&` does the same with NOT |

**Store true as 1 when it is only tested.** `(`, `)`, `\` and `0=` take any nonzero value as true, so a flag that is only ever tested can be stored as 1: `1o!` is a byte shorter than `1~o!`, and `1f@-f!` toggles it. Keep −1 where the flag is masked (`flag n&`), compared with `=`, added, or used as a number, and wherever a sign is tested: a −1 that means "none" or a direction of −1 is a number, not a flag.

**Adding to a cell with `^`.** `^` ( n addr -- new ) adds n to the cell at addr, stores the sum and leaves it. It replaces the fetch, add and store of the long forms, and the new value it leaves is often just what comes next: a loop's test, or a print. When nothing needs it, drop it with `;`.

| Long form | With `^` | Effect |
| --- | --- | --- |
| `x@1+:x!` | `1x^` | Count x up and keep the new count (a loop's `1x^ 11<)`) |
| `x@1+x!` | `1x^;` | Count x up |
| `x@1-:x!` | `1~x^` | Count down |
| `x@N+:x!` | `Nx^` | Add any constant, such as `10s^` or `16~f^` |
| `x@y@+:x!` | `y@x^` | Add another variable |
| `:x@+x!` | `:x^;` | Add a value and keep it on the stack |
| `x@+:x!` | `x^` | Add the value on the stack and keep the sum |
| `a@i@:++:@1+%!` | `1a@i@:++^;` | Any cell: `^` takes an address, not only a variable's |

`^` works on cells. For a byte, fetch, add and store as before: `:,1+%.`.

**From the programs**

| Name | Code | What it does |
| --- | --- | --- |
| Cap or floor in place | `:120>(;120 0)`, `:0<(;0 0)`, `:1<(;1 0)` | If past the limit, drop the value and push the limit; the second number closes the block (IDOL, KLONDIKE, LANDER) |
| Default, then override | `1~ z@48> z@56<&( ; z@49-0) z@119=( ; 7 0)` | Push the default; each matching test drops it and pushes its own value (KLONDIKE, SUPERTRK) |
| Count digits with flags | `1 z@9>- z@99>- z@999>- z@9999>-` | Each true flag is −1, so subtracting it adds one (G2048) |
| Count matches | `0 0i! 1( ... a@= -1i^ 64<)` | The same subtract-the-flag trick tallies a loop (REVERSI) |
| Count down on a match | `:,93=z^;` | Adds the flag, −1 or 0, to z: a walk that stops when z reaches 0 has passed z `]` characters (TBSIZE) |
| Case number from flags | `16 c@13=3*- c@58=-` | Start from the default and subtract each test's flag times its offset: 19 for a CR, 17 for a colon, else 16, with no branch. The number picks a handler (TBSIZE) |
| Clamp at 0 from above | `:0<&` | A value ANDed with its own sign flag: itself when negative, else 0 (TBSIZE) |
| Weighted score, no branches | `z@64/;7&1>4096&+ z@512/;1>2048&+` | `flag n&` gives n or 0 to add or subtract (QUBIC) |
| Random tie-break | `8* 8R+` | Equal scores are ordered by chance; unequal ones never swap (QUBIC) |
| Keys to −1, 0, +1 | `:106=%108=-` | j gives −1, l gives +1, anything else 0 (HOPPER); `:44=%46=-` gives −1 for `,` and +1 for `.`, to turn one way or the other (SNAKE, DUEL) |
| `,` and `.` to −1, +1 | `45-::*1=&` | Less 45, `,` and `.` are −1 and 1, the only keys whose square is 1; every other key gives 0. Two characters shorter than the two tests (SKI, BRKOUT28) |
| Bump 0 to 1 | `:0=-` | Adds 1 only when the value is 0 (NIM) |
| Positive modulo | `c@-3+3/%;` | Add the modulus before the remainder so the dividend is positive (RPS) |
| Mod 3 compare to a score | `:1=%2=-` | 0, 1, 2 become 0, +1, −1 (RPS) |
| Wrap by mask | `j@1+63&j!`, `d@%-3&:d!` | Power-of-two rings need no division, and negatives wrap too (IDOL) |
| The other side | `3z@-` | With sides 1 and 2 (REVERSI); `2f@+` turns a flag into player 1 or 2 (QUBIC) |
| Toggle a flag | `f@0=f!`, or `1f@-f!` for a flag stored as 1 | (QUBIC, TINYBAS) |
| Two-way range test | `c@47> c@58<&` | True for the digits 48–57 (most games) |
| One-test range | `32767&29<` | Masking makes a negative large, so one compare checks 0–28 (BRKOUT28) |
| One-test range by wrapping | `32767+3~>` | True outside 1–32766: adding 32767 wraps 1–32766 onto −32768 to −3, and every other value onto −2 and up (TBSIZE) |
| Unsigned compare | `32768+` on both sides, then `<` | Flipping both sign bits turns the signed compare unsigned (TINYBAS). Adding 32768 flips bit 15 as XOR would: its carry falls off the top |
| Numbers past 32767 | `y@9999>( 10000~y^; 1x^; 0)` | Keep x×10000+y in two cells and carry (G2048, IDOL money); for full 32-bit numbers, the [Double kit](#double-kit) |
| Percentage in 16 bits | `s@10* w@2-5/; /;` | s×1000/(20(w−2)) reduced to s×10/((w−2)/5), so it never overflows: tenths of a percent of a field of 1400 or 600 cells (GREED) |
| Fixed-point multiply without overflow | `[T :0<{%:0<}-m! :0<(~0)% :0<(~0) 100/n!k! 100/ :k@* % n@*100/; + % :n@* % k@*100* ++ m@(~0)]` | `( a b -- a*b/100 )` for values in hundredths. With a = 100aq+ar and b = 100bq+br, the product over 100 is 100·aq·bq + aq·br + ar·bq + ar·br/100, and no part overflows unless the answer does; m keeps the sign, truncating toward zero (B8SCALC) |
| Fixed-point divide without overflow | `[Q :0<{%:0<}-m! :0<(~0)% :0<(~0)k! k@/n! 2 1( { 0 0 10 1( { :k@n@-<0=( k@n@-- %1+% 0)( n@+ 0) } 1-:); n! %10*+ } 1-:); m@(~0)]` | `( a b -- a*100/b )`: the whole quotient, then two digits by long division. 10 × the remainder can overflow, so the remainder is added ten times modulo the divisor (as acc − (d − r) once acc ≥ d − r), counting the wraps (B8SCALC) |
| Random pick that skips the current one | `63R:5G@<0=-` | Adds 1 to any roll at or above the current value (IDOL) |

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Bits, bytes and hex

There are no shift commands and no hex literals; these idioms make them from `:+`, `/` and masks.

| Name | Code | Effect |
| --- | --- | --- |
| Bitwise NOT | `~1-` | `~` alone negates: NOT x is −x − 1 |
| Set, clear, test bits | `m\|`, `:m&-`, `m&` | Clearing takes off only the bits that are set |
| Shift left | `:+` | Repeat for more places |
| Arithmetic shift right | `2/:0<&+` | Rounds down: −7 gives −4 |
| Logical shift right | `2/:0<&+32767&` | FFFFh gives 7FFFh, 8000h gives 4000h |
| Rotate left | `::0<-+` | 2v minus the sign flag: bit 15 comes round to bit 0. 8001h gives 0003h |
| Rotate left n times | `[R:(%::0<-+%1-:);]` | `( v n -- v' )`. Left 15 is right 1, so this one word rotates both ways |
| Low byte, high byte | `255&`, `256/;255&` |  |
| Hex digit | `[D:9>7&+48+']` | Prints a value of 0–15 as one digit |
| Print a byte in hex | `[B255&:16/;15&D15&D]` | Uses D; the low byte of any cell, always two digits |
| Print a cell in hex | `[H:256~&256/;BB]` | Uses B; always four digits |
| Hex constant from text | `[P0%1(:,32\|48-:9>(39-0):16~&\{%}%:+:+:+:++%1+1);;]` | `"F000"P` pushes F000h |
| Hex from the keyboard | `8~?P` | Uses P |
| Hex constant by bytes | `3_h!` once, then ``h@:`3412;@`` | Pushes 1234h with no parsing |

- **Why the shifts work.** `/` leaves the remainder with the dividend's sign, so adding a negative remainder turns truncation into rounding down.
- **Why the rotate works.** `0<` is −1 when bit 15 is set, and subtracting −1 from 2v sets bit 0, which `:+` left clear, so nothing carries. A direct rotate right is about three times as long; for a fixed amount, rotate left by 16 minus it.
- **Why D has no branch.** `9>` is all ones for A–F, so `7&` adds exactly the 7 that separates `9` from `A` in ASCII.
- **H's top nibble** divides to −8…−1 on negative cells, which is why it is masked again with `15&`.
- **P** folds case with `32|`, subtracts 39 more for `a`–`f`, and stops at the first value with a bit outside 0–15 (`16~&`). Parsing is slow, so keep the result in a variable inside loops.
- **The by-bytes form** writes bytes little-endian; the third byte takes the hex loader's RET, so any bit pattern is reachable, such as 8000h (`` `0080 ``).

**XOR and toggles.** There is no XOR command. Most programs that XOR know something about the bits involved, and then an add or a subtract does the same job for less. For a real XOR, of two values with any bits, define a word:

| Job | Code | When it works |
| --- | --- | --- |
| Flip the sign bit, for an unsigned compare | `32768+` | Always: bit 15's carry falls off the top, so this is XOR 32768 |
| Toggle a value that is only ever 0 or m | `m x -`, as in `8c@-c!` or `:,1%-%.` | x is 0 or m (CHESS's side, LIGHTS14's lights) |
| Flip a bit known to be clear | `+` the bit: `8+` | The add can't carry |
| Flip a bit known to be set | `-` the bit: `8-` | The subtract can't borrow |
| XOR of any two values | `[X{:}%{:}%&{\|}-]` | Always. ( a b -- a^b ) |

- **Why the word is exact.** a XOR b is (a OR b) − (a AND b): every bit of a AND b is also set in a OR b, so the subtract never borrows. `{:}%{:}%` copies the pair (over, twice), `&` makes the AND, and `{\|}-` makes the OR under it and subtracts. It is slower than a command was, so where the bits are known, the rows above are better. LIGHTS and NIM357 use the word.

**From the programs**

| Name | Code | What it does |
| --- | --- | --- |
| Toggle a 0/1 byte | `[F:,1%-%.]` | Fetch, take it from 1, swap, store (LIGHTS14) |
| Count and flag in one byte | `16+` to mark; `,15>` and `,15&` to read | A mine adds 16; the low bits hold the neighbour count (MINES) |
| Fields in one byte | `5G@K3&`, `5G@K4/;3&` | Mask the low field; shift a higher one down with `4/;` first (IDOL) |
| Decimal-packed record | `k@100/;`, `k@10/;10M`, `k@10M` | One cell holds three digits of data (SUPERTRK) |
| Stored value plus 1 | `:1+` to store, `:1-` to print | Lets 0 mean "not yet known" (SUPERTRK) |
| Fold a key to lower or upper case | `0? 32\|`, `0?95&` | Set or clear bit 5 (KLONDIKE, HANGMN28) |
| Fold letters only | `0? :64>( 32\| 0)` | Leaves Return and the digits alone (BATTLE) |
| Digit key to its value | `0?:'15&` | The low nibble of 0–9 is the value; `:'` echoes the key first (LANDER) |
| Any key to 1–3 | `0?:'3&:0=-` | Low two bits, with 0 bumped to 1 (NIM) |
| Opposite of a 0–3 direction | `2+3&` | Adding 2, mod 4, swaps up and down, left and right (FIFTEEN) |
| Step from a 0–3 heading | `:1&31*1+%2&1%-*` | +1, +32, −1 or −32 on a 32-wide grid, with no table (SNAKE, DUEL) |
| Test bit 15 − x | `x@R0<`; `x@R1~>` for "clear" | Rotate the cell left by x, with R above, and read the sign: no `1<<x` loop. On a row drawn with bit 15 at the left, x is the column (HOPPER) |
| A bit and its neighbours | `b@7* 2/; 31&` | Three adjacent bits centred on b; the edges fall off by themselves (LIGHTS) |
| What changed | new old `X` | XOR (the word X, above) with the last drawn copy leaves only the bits to redraw (LIGHTS) |
| Bit values from a string | ``"ABDHP`"+,64-`` | 1, 2, 4, 8, 16, 32 stored as printable letters (IDOL) |
| All bits of a mask set? | `[V:w@&=\|]` | `( flag mask -- flag' )` ORs in "every bit of mask is in w" (TICTAC) |
| Self-inverse scramble | `64R%-63&`: each 6-bit value v becomes r − v, mod 64, for r from a seeded random stream | Running it again restores the data, as r − (r − v) is v (IDOL save codes) |
| Rolling checksum | `0 0i! 1( 3* h@1032+i@+,+63& 1i^ 47<)` | c = 3c + byte, mod 64; any changed byte shows (IDOL) |
| A six-digit offset | `n@1-H i@16*X` | With 256-byte pages, the page in four hex digits and the row's offset in two make the offset in the file (HEXDUMP) |

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Control flow

One pair of round brackets makes every structure: the flag before `(` decides whether to enter, the flag before `)` whether to go round again, and `\` leaves early when true. A `(` written hard against a `)` is the next block, `)(`: it takes no flag. A block that completes (a false `)`) skips the rest; a block that doesn't complete (a false `(`, or `\`) hands over to the next (see *Else* under Control flow in [the spec](b8script.md#control-flow)).

| Structure | Code |
| --- | --- |
| If | `flag( body 0)` |
| Do-while | `1( body flag)` |
| While, test in the middle | `1( test 0=\ body 1)` |
| If-else | `flag( then 0)( else 0)` |
| If not zero, using the value up either way | `v:( uses v 0)()` |
| Else-if | `a( A 0)( b( B 0)( C 0) 0)` |
| Case ladder | `v :1=( ; one 0)( :2-\ ; two 0)( ; other 0)` |
| Loop, else if it never ran or was left | `n@( body n@)( none 0)` |
| Guard clause | `[W cond\ rest]` |
| Halt | `1\` at the top level |
| Countdown on the stack | `10 1( :# 1-: );` |
| Counted loop, outside stack clear | `n 1( { body } 1-: );` |
| Quit on a key | `1( 1?;113=\ ...frame... 1)` |

**If-else.** The else is the second block, written right after the first one's `)`:

```text
k@32=( "space"$ 0)( "other"$ 0)
```

A false flag skips the first block and enters the second; a true one runs the first, and its `0)` passes over the second. A `\` in the first block gives up on it and runs the second: `\` means "not this branch", not "past the whole if". Each arm starts from the same stack, so arms may take and leave values: `v@0<( 1~ 0)( 1 0)` leaves −1 or 1. The space matters: `0) (` ends one block and starts an ordinary one, which takes a flag.

**If not zero, using the value up either way.** A `)` takes a flag, so an empty block can drop a value: when the value is 0, it is a false loop flag, and the block ends with nothing left behind. That makes an if on a value that eats the value whether or not the body runs, with no `;` and no second copy:

```text
r@:( 0<5~*78+' 0)()
```

Here r holds a difference, d. If d is not 0, the first block runs and turns it into S or N (here −1 × −5 + 78 is 83, `S`, and 0 + 78 is 78, `N`); its `0)` completes the block and passes over the empty one. If d is 0, the first block is skipped with that 0 still on the stack, the empty else runs, and its `)` takes the 0 as its loop flag. Either way d is gone. Without the trick it takes a drop that runs only on the zero path, `:( ... 0)(; 0)`, 2 bytes longer. Written the other way round, `:0=()( ... 0)`, it works the same and is also 2 bytes longer (GitHub Copilot found that form for HURKLE, which now uses the shorter one). Only a value of exactly 0 is dropped this way, since a nonzero flag at `)` would go round again.

*The way before `)(`.* Programs written before the else keep the flag for a second test, which still works anywhere:

| Old form | Code | Cost |
| --- | --- | --- |
| Flag parked on the return stack | `:{( then 0)}0=( else 0)` | Five bytes more than `)(`, and the then-part may use the stack freely |
| Flag copied on the data stack | `:( then 0)0=( else 0)` | Three bytes more; the then-part must leave the stack as it found it |

**Else-if by nesting.** Nest the next test inside the else. Each level adds one `0)` at the end:

```text
k@1=( "one"$ 0)( k@2=( "two"$ 0)( k@3=( "three"$ 0)( "many"$ 0) 0) 0)
```

Nesting tests each case in turn and stops at the first that holds. The case ladder below does the same job flat.

**Case ladder.** A chain of blocks, `)( )( )(`, where each case that doesn't match leaves with `\` and so hands over to the next one, and the case that matches completes and skips the rest. The selector stays on the stack until a case takes it:

```text
[K :121=( ; "yes"$  0)(
     :110-\ ; "no"$   0)(
     :113-\ ; "quit"$ 0)(
            ; "other"$ 0)]
```

`121K` prints yes, `110K` no, `113K` quit, anything else other, and each leaves the stack as it found it. How it works:

- The first case opens with an ordinary test, `:121=(`.
- Every later case is `( :n-\ ; body 0)`. Its `(` takes no flag; `:n-` is nonzero exactly when the selector is not n, so `-` serves as not-equal and `\` hands over to the next case.
- The case that runs drops the selector with `;` first, so its body has the stack to itself, and its `0)` completes the block, which skips every case after it.
- The last block has no test: it is the default, and it drops the selector too. Leave it out, and a selector that matches nothing is still on the stack at the end.
- Write each `)(` hard together. A line break after `0)(` is fine; one between `)` and `(` breaks the chain.

Compared with *Switch, short* and *Switch, fast* below: the short switch tests every case, even after one has matched, so its bodies must leave the stack alone (the selector is still under them), and it has no default. The fast switch stops at the first match, but each case spends `:` and `%;` to juggle flag and selector, and leaves with `\` from a block of its own around the cases. The ladder tests only up to the match, gives every body a clean stack, and has a default for free.

**Loop with an else.** A loop whose test comes first, `n@( body n@)`, ends at a false `)`, which completes it and passes over an else. So the else runs when the loop never did, or when a `\` left it:

```text
c@( ... 1~c^ )( "nothing to do"$ 0)
```

That is the opposite of Python's `for ... else`, whose else runs when the loop was *not* left with `break`. Here the else is a "didn't finish" branch: `0i! 1( i@ 2= \ i@# 1i^; 1)( "left"$ 0)` prints 01left.

**Counted loop that keeps the outside stack clear.** The countdown `n 1( :# 1-: );` keeps its counter on top of the data stack, in the body's way. Park it on the return stack for the body instead:

```text
n 1( {  body  } 1-: );        index inside the body: }:{
```

Inside the body the stack is the one from outside the loop, and `}:{` copies the counter (n down to 1) onto it. `100 3 1( { :# "-"$ }:{# " "$ } 1-: );"| "$#` prints `100-3 100-2 100-1 | 100`: each pass sees the 100 that was there before the loop. Two things to know:

- `{` and `}` act as brackets around the body, so the body must keep its own `{` `}` balanced (and a `\` between them would pop the counter as if it were the block start: test and leave outside the `{ }`).
- Like every `1(` loop, it runs the body before the first test, so n = 0 does not mean zero passes: the body runs, the count goes to −1, and the loop goes round 65,536 times. When n may be 0, wrap it: `n :( 1( { body } 1-: ) 0);`.

**Continue.** `skip\` ends this pass early and the outer loop goes on:

```text
1(
  1( part  skip\  rest 0)
cond)
```

**Return from inside a loop.** Record the flag as you break, then test it after the closer:

```text
[W 0q!
   1( ...  cond:q!\  ... 1)
   q@\
   ...after the loop...
]
```

**Switch, short.** Every case is tested, so bodies must leave the stack alone (the *Case ladder* above avoids both):

```text
v :1=( one   0)
  :2=( two   0)
  :3=( three 0)
;
```

**Switch, fast, with a default.** A match drops the value, runs its body, then breaks past the rest without testing them:

```text
v 1(
  :1=:( %; one   0)\
  :2=:( %; two   0)\
  :3=:( %; three 0)\
  ;        other
0)
```

**From the programs**

| Name | Code | What it does |
| --- | --- | --- |
| Guard with an action | `p@0=:( "You have no potions."s! 0)\` | `:` makes two flags: `(` uses one to act, `\` the other to leave the word (DUNGEON, MERCHANT, IDOL) |
| Guard that returns a value | `:a!,13=:(n@%0)\` | Puts the result under the flag inside the block, then leaves (IDOL) |
| Message, then leave the loop | `1<:(" you lose"$0)\` | The same shape at the top level (NIM) |
| Priority ladder | `q@1~>:( q@m! 0)\ k@1~>:( k@m! 0)\` | Take a win, else a block, else fall through (QUBIC) |
| If-else on a copied flag | `:( then 0)0=( else 0)` | The way before `)(`: the flag stays on the data stack, so the then-part must leave the stack as it found it (KLONDIKE, LIGHTS). Now `( then 0)( else 0)` |
| Choose, then act once | `" CRASH"v@5<(;" LANDED"0)$` | Push one string; if the test holds, drop it and push the other; print once (LANDER) |
| Choose one of three, print once | `" WIN"p@(;" LOSE"0)q@p@&(;" DRAW"0)$` | Each test that holds drops the message on the stack and pushes its own; one `$` prints what is left (DUEL in tweet280) |
| Last case takes the selector | `:1=( ... 0) :2=( ... 0) 5=( ... 0)` | Every case copies but the last, so nothing is left to drop (BATTLE, QUBIC) |
| Fast switch with its own break | `:16=:(;;+ 1 0)\` | The body drops flag and selector, works, and pushes 1 for the `\` (TINYBAS) |
| While, tested at both ends | `n@( body n@)` | Runs zero or more times with no break (TINYBAS) |
| Zero-or-more with a count | `1( :( body 0) 1-: 0>)` | The copied count is the if-flag (SUPERTRK) |
| The data is the loop flag | `1( 8R 8R C :a!, )` | Repeat while the fetched byte is nonzero (SUPERTRK, CONNECT4) |
| Search, record, break | `1~j! ... 1( ... G:( i@j! 0)\ ... 1)` | j stays −1 if nothing is found (KLONDIKE) |
| Why the loop ended | `0q! 1( ... q@0=) q@1=( ... 0) q@2=( ... 0)` | One variable is both the loop test and the reason (IDOL, LIGHTS) |
| Check everything, decide at the end | `1~n@1(%0?:'D=&%1-:);` | Each test is ANDed into one flag under the counter (SIMON) |
| Error code, not unwinding | `(2x!0) x@\` | Set a code, keep the stack balanced, and leave at the next `x@\` (TINYBAS) |
| Sort a command, then leave | `1( test:( act 0)\ test:( act 0)\ ... 0)` | A block run once: each test that holds acts, and its `\` leaves the block, so later tests aren't made (LEDIT) |
| A break flag | `[1 r@k! 1]`, then `k@(0k!3x!0)` where it may stop | `[1` sets a flag and goes on; the program stops at a place of its own choosing. `r@` makes it only while something runs; a second quick Ctrl-C still ends the program (TINYBAS) |
| Ask before the work is lost | `[1 Q q@0=]` | Ctrl-C runs the quit command, which asks whether to save first; the flag ends the program only if Q chose to quit, so any other answer carries on (LEDIT) |
| Carry on after an error | `[0 u@160<( %; :s@u@+160+. ... Y 0)( report 0)]` | When the error came from code the program ran for the user (a formula), the handler records it and calls the main loop again. The stacks are empty, so nothing piles up. Any other error is the program's own: it reports it, and the handler's `]` ends the program (B8SCALC) |
| Re-arm `[1` from the main loop | `[Y [1 u@160<( 1d! 0:/ 0) 0] ... ]` | `[1` is restored only at its `]`, and a handler that leaves through `[0` never gets there. Defining it at the top of the loop the error handler calls puts it back every time (B8SCALC) |
| Ctrl-C as an error | `[1 u@160<( 1d! 0:/ 0) 0]` | While user code runs, the break handler sets a flag and divides by zero, so the stop goes down the same path as any other error; `[0` sees the flag and records B in place of Z. At any other time the 0 ends the program (B8SCALC) |
| Neighbourhood scan | `y@1-j! 1( x@1-i! 1( ... 1i^ x@2+<) 1j^ y@2+<)` | The 3×3 around x, y with no offset table (SUPERTRK) |

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Words and code as data

Executing `]` pops whatever address is on the return stack and jumps there, so code addresses can be stored, passed and run like any other value.

| Word | Code | Use |
| --- | --- | --- |
| Eval | `[X{]` | `"1 2+#]"X` runs a string that ends with `]` |
| Function in a variable | `[f 7#]` then `f@X` | The body's address goes straight into f |
| Anonymous block | `[ 7#]X` | Pushes code to hand to a word |
| Function from a string | `"7#]"f!` then `f@X` | Code built or chosen at run time |
| Recursion | `[F :1>( :1-F* 0)] 7F#` | Prints 5040: each F calls F on one less, until 1, and the products multiply back up. Each call takes a return-stack entry, and so does each block it is inside |
| Here | `[L}:{]` | Pushes the address just after `L` |
| Goto | `[G};{]` | `L x! ... x@:G` loops back to the `x!` |
| Tail call | `f@G` | Jumps to f without returning here |
| Continue | `}:{G` | Restarts the current block |
| Exit the caller | `[E};]` | Returns from the word that called E |
| Exit the caller from inside blocks | `[E};1(}};{1-:);]` | `cond( nE 0)` returns from the word, n blocks deep (see below) |
| Run a typed line | `[X{] 72~?:{1(:,13=\1+1)93%.}X` | Writes `]` over the CR, then runs the line |

- **Know your depth.** Inside a block the top of the return stack is the block's start, not a return address.
- **Exit the caller from inside blocks.** `\` leaves only the innermost block, so a word can't return from deep inside its loops with `\` alone. E does it: it drops its own return address, then loops n times taking the entry under its own loop's start (`}};{`), so the block starts above the word's return address are gone, and its `]` returns to the word's caller. n counts every return-stack entry above that address: each block entered, including the `(` that E is called in, and each value parked with `{`. E needs n of at least 1, so call it inside a block; directly in the word's body, `\` or `[E};]` already does the job.

  ```text
  [E};1(}};{1-:);]
  [W 1(  ...  1(  ...  k@27=( 3E 0)  ... 1) ... 1) ...rest of W...]
  ```

  Here Esc returns from W out of two loops: the if-block and the two loops make 3. The count is written by hand, so check it whenever the nesting around a call changes. A wrong count is unsafe: too low and `]` jumps to a block start, too high and it takes the caller's entries. Compare *Return from inside a loop* under [Control flow](#control-flow), which needs a variable and a test after every closer but no count.
- **Strings hide brackets.** An eval string may hold brackets that look unbalanced, because the skipper steps over strings whole; it must still end with `]` and leave the return stack as its caller expects.

### Objects

When a program has many kinds of thing that each act in their own way, a table of methods per kind can replace a case ladder in every word. An **object** is a heap block: cell 0 is its **kind**, the rest are its **properties**. A **kind** is a table of anonymous blocks, one **method** per message, in a fixed order. Two words do the rest:

```text
"G: ( args obj n -- results )  send message n to obj: s becomes obj (self), and its kind's";
"   method n runs in G's place, so the method's own ] returns to G's caller";
[G%:s!@%:++@{]
"P: ( n -- addr )  the address of property n of self";
[P:+s@+]
```

```text
[ draw] [ key] [ show] 3F n!       a kind: three methods, messages 0 1 2 (F is the Tables kit's)
n@ 4 4"Level  "3 1 9 0 8F o!       an object of that kind: its kind, then 7 properties
o@ 1G                              send message 1 (key) to it
4P@   1 4P^                        inside a method: read property 4 of self, add 1 to it
```

- **Sharing by copy.** A kind can borrow another kind's method by building its table from it: `n@2+@` is kind n's method 1. Give the kinds the same properties in the same cells and the borrowed method works unchanged. Nothing is searched at run time, and the table says which method runs. An inheritance chain, where the send climbs to a parent kind, costs a 45-byte send and more time per level, and pays only when kinds borrow most of their methods or change while the program runs.
- **When it pays.** Many kinds, more to come, or many messages: a new kind is added in one place without editing an existing word, and from about three cases a send is faster than a ladder. With two or three kinds, a ladder reads better. Each kind takes a variable for its table, a send costs 17 characters run, and `4P@` about 10 where a plain record's cell costs about 6. A method that sends to another object must keep s safe (the [Locals kit](#locals-kit)'s V), at about twice the cost.
- **Name the numbers in comments.** Properties and messages are bare numbers, so list them where each kind is made.
- `programs/FORM` is a settings dialog written with objects, and `experiments/objects/FORMP` the same dialog written plainly: the same size, the object one about 5% slower, and a new kind of widget added to it without touching an old word. The experiment's README measures every choice above.

**From the programs**

| Name | Code | What it does |
| --- | --- | --- |
| More than 26 words | `[Z:+z@+@{]`, `[P:+z@+!]`, then `[ body] nP` and `nZ` | A table of anonymous blocks: P files routine n, Z runs it, and the routine's own `]` returns to Z's caller (IDOL, about 80 routines) |
| Dispatch through a table | `[S B 4*z@+2+@{]` | Fetches a handler address and `{` it, so S's `]` jumps there (TINYBAS) |
| Handlers as strings | `"1t^; P]"128 4*z@+2+!` | A code string ending in `]` is stored in a table slot; `:` lets two slots share one (TINYBAS) |
| Code strings in one list | `[Zz!z@(:,93=z^;1+z@)]`, `[R "+]-]*]"%Z{]` | Z walks past n `]` characters; R runs entry n of the list, so `5 3 1R` leaves 2. No table to fill; an unused number is an empty entry, `]` (TBSIZE) |
| Names and code in one list | `"ADD +]SUB -]MUL *]"w!`, `[Y w@%Z 1(:,32-%1+%){]` | Each entry is a name, a blank and its code. Y steps past the blank of entry n and jumps in, so `7 2 1Y` leaves 5; a matcher compares the same names up to their blank (TBSIZE keeps every statement handler after its keyword) |
| A chain of tail calls | `"... t@,::+o@+@{]"` | Each handler ends by jumping to the handler for the next character, so its `]` returns to whoever started the chain: no loop and no test between steps (TBSPEED's expression evaluator) |
| A state block instead of variables | `[G:+g@+]`, then `3G@` and `3G!` | Cell n of one block; saves letters and can be saved or cleared in a loop (IDOL) |
| Message as an address | `[Z 3 11Y $ E]`, `""Z` to clear | A word takes a string's address and prints it in a fixed place (KLONDIKE) |
| Pending message | `s@( s@$ 0) "/}"$ 0s!` | s holds a message address or 0; the draw prints it once (DUNGEON) |
| Output to screen or buffer | `[E o@0=:(%'0)\ o@. 1o^;]` | o is 0 for the screen, or the address of the next byte (IDOL) |
| Save a variable around recursion | `v@{TN;0v@-T}v!` | The caller's value waits on the return stack (TICTAC). The [Locals kit](#locals-kit) does it for a whole word, on every way out |
| Save the random state | `[Q r@{ ... }r!]` | A deterministic draw inside leaves the game's sequence untouched (IDOL) |
| Neighbour chain | `[T:F:1-F:1+F:6-F6+F]` | Copy the base before each call; the last call consumes it (LIGHTS14) |
| One mover for two players | `[S{D+511&:32/"/~"$}':g@+:,%1%.]` | Both players share every line but the steering (DUEL) |
| Eval that must leave one value | `t a@X v! t-(:1)` with `[0` set | An address goes under the code. Afterwards the top is the result and the address must be next. Code that took too much underflows at `v!` or `t-` (error s); code that left too much finds something else there, and `(:1)` fills the data stack (error S). Either way `[0` gets it. It catches mistakes, not malice: an extra value equal to the address passes (B8SCALC) |
| A word that reads digits after it | `[L m!};}:n!,48-32767&10<( 0 1( n@,48-:32767&10<0=\ %10*+ 1n^; 1); 0) n@{ m@V]`, `[A0L]` | `A` calls L; L drops A's return and takes A's caller's, which points just after the `A` in the code. It reads the digits there as a number and pushes the address past them as its own return, so `A12` reads row 12 and goes on after the 2. With no digit it takes the number from the stack, so `3A` works too (B8SCALC) |
| Flush the skip cache | `193_:q! 64 1( { 48{:}%. 1+ 40{:}%. 1+ 41{:}%. 1+ } 1-:); 93%.`, then `q@X` | The base and fast builds of the Z80, 8080, 6502 and 6809 remember where each skip ended, by the low 6 bits of its start address, for code in the heap too. Code rewritten in place can then be skipped by its old brackets. 64 empty `0()` skips 3 bytes apart start at every value of the low 6 bits, so running them evicts every entry (B8SCALC) |

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Memory and data layout

The 26 variables hold one cell each; anything bigger lives on the heap, reached through an address kept in a variable.

| Name | Code |
| --- | --- |
| Allocate n bytes | `n_a!` |
| Mark the heap | `0_m!` |
| Release to the mark | `m@0_-_;` |
| Clear n bytes at a | `0i! 1( 0a@i@+. 1i^ n@<)` |
| Address of cell i | `a@i@:++` then `@` or `!` |

- **Releasing works** because the mark minus the current top is negative, and `_` with a negative count moves the top down.
- **A block over 32767 bytes** takes two `_` calls.
- **Store before you read.** Variables start with garbage on unchecked builds.

**From the programs**

| Name | Code | What it does |
| --- | --- | --- |
| Border ring | `100_b!` for an 8×8 board in 10×10 | Neighbours are fixed offsets and walks stop at the border, with no edge tests (REVERSI, MINES, BATTLE, LIFE, GREED, DUNGEON) |
| A spare column | 9 columns for 7 cells | A step off the right edge lands on a dead cell, never the next row (CONNECT4) |
| Torus by mask | `511&` after each step | A 32×16 grid that wraps with one AND (DUEL; SNAKE keeps the 511 in a variable) |
| Index to row and column | `[P w@/Y]` with `[Y"/~"$]` | One `/` by the row length w gives row and column in the order `/~` takes them, so a board drawn at the top left, one screen column a cell, needs no arithmetic at all (GREED; ROBOTS and BATTLE add offsets first) |
| Neighbour offsets as text | `"456EGVWX"+,70-` | The offsets stored as characters plus a bias (MINES) |
| Allocate and clear in one loop | `0_g!512 1(0 1_.1-:);` | Takes the heap a byte at a time, storing 0 (SNAKE, DUEL) |
| Two bytes in one store | `2573 2_!` | Allocates and stores CR and LF as one cell, 13 + 256 × 10, low byte first: the end of each row of a text buffer (MAZE in tweet280) |
| Fixed-width records in a string | `"Lisbon  Tunis   Genoa   "u!` and `%8*+` | The data stays in the program text (MERCHANT, IDOL) |
| Hidden, chained words in a string | a letter is `w@i@+,49+`; word n at `n 6* l@+` | Each letter is stored 49 below its code, a to z as `0` to `I`, so a reader of the source doesn't see the answers, and none is a quote or a slash. Each word starts with the last letter of the one before, so a word of k letters costs k − 1 bytes and word n starts at n(k − 1). Only lower-case a to z may go in: a capital S would come out as a quote. `testing/wordy.py` and `hangman.py` make and check the strings (WORDY, HANGMAN) |
| Several tables in one block | `996_v!`, then `v@356+`, `v@990+@` | One allocation for everything, addressed as v plus a constant (TINYBAS, IDOL) |
| Use the heap top without allocating | `0_:p!e!` | Memory above the top still belongs to the program (TINYBAS; LEDIT keeps a whole text file there, with `0_:d!e!`) |
| The heap limit | `0_@m!` at the very start, or `2_@m!` to keep the cell | The interpreter puts the heap limit in the first heap cell before the program runs: read it before the first `_` (and before a kit that allocates, such as Stack). `2_` reserves that cell and pushes its address, so `2_@` reads the limit and the cell stays; `2_x!` keeps the cell's address instead, to read it any time. The bytes free are `m@0_-`, which can pass 32767, so compare it unsigned (TINYBAS, TBSPEED, TBSIZE) |
| The version and the build | `0_2+@v!` at the very start; then `v@256/;` (the version), `v@240&16/;` (the CPU), `v@14&2/;` (the sub ID) and `v@1&` (1 in a checked build) | The second heap cell holds the [version-and-flags cell](b8script.md#memory-heap-and-machine-code) at the start of a run, so read it with the limit, before the first `_`; `4_` keeps both cells. `/` leaves the remainder on top, and `;` drops it. Test the version with `<` or `>`, never `=`: a later 1.x only adds, so "at least" is what a program needs: `v@256/; 1<( "Needs 1.1"$ 0)( ... 0)` |
| A small table in the variables | `[Q5/%6*+a+6+]` | The cells of `a` to `y` are 50 bytes in a row in every interpreter here: a grid with no allocation and no address to keep. The spec doesn't promise the layout (LIGHTS14) |
| Stack in the heap | push `d@z@p@+! 2p^;`, pop `2~p^ z@+@:c!` | A flood fill with no recursion (MINES); TINYBAS keeps a byte stack the same way |
| Swap two buffers | `g@h@g!h!` | Double-buffering for Life (LIFE) |
| Shadow copy | Keep what the screen shows; draw only the cells that differ | Start it at an impossible value to force a full first draw (G2048, REVERSI, IDOL) |
| Compact in place | Read index i, write index k, with k never ahead of i | Packs and merges a row with no second buffer (G2048) |
| One routine, four directions | Rotate the board, slide one way, rotate back | (G2048) |
| Store the exponent | Tile 2048 is the byte 11 | Never overflows; the value is made only to print (G2048) |
| The body is its own list | Each cell the snake leaves holds the direction it left by | The tail follows the arrows; no history buffer (SNAKE) |
| Records with a length byte | `[Q h!p@ :@h@<( :2+,+ :@h@<)]` | Hop from record to record; a last line numbered 32767 ends every search (TINYBAS) |
| Overlap-safe move | Copy up when the destination is below the source, down otherwise | (TINYBAS U) |
| −1 means gone | `a@0<\` | Dead entries are skipped without a separate flag (ROBOTS, DUNGEON) |

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Strings and output

A string stays where it is in the program text: `"` pushes its address and `$` prints it, decoding `/` escapes: control codes, variables and the console escapes.

| Name | Code | Effect |
| --- | --- | --- |
| Print a string | `"Hi"$` |  |
| Comment | `"any text";` | A string whose address is dropped |
| New line | `"Done./;"$` | CR LF at the end of the text: the shortest, where the line ends in a string you print anyway |
| New line after a number | `#L`, with the Console kit's `[L"/;"$]` | One character at each place, for a program that ends many lines outside strings |
| New line with no word | `13'10'` | CR and LF as codes: for one or two places in a program that doesn't load L |
| CR or LF alone | `/M` or `/J` in a string | `/M/J` is `/;` spelled out. `/M` alone goes back to the start of the line, to write over it (SIMON's `/M/}`) |
| A slash | `//` | `"n/s/e/w"` would print n, then the variables s, e and w |
| A quote inside a string | `/"` |  |
| A variable inside the text | `"Day /d of /t./;"$` | Prints d and t as `#` would, read when the string is printed |
| ESC | `/[` | For a terminal's own sequences, beyond the console escapes |
| Print a number | `#` | Signed, with no space after |
| Trace a value | `:#" "$` | Prints the top, leaves it |

- **What a slash does.** Before a small letter it prints that variable; before `{` `}` `|` `` ` `` `~` it is a console escape (see Screen); before anything else it prints the character with bit 6 cleared: `/@` to `/_` give the control codes 00h–1Fh, and `//` and `/"` give themselves. The others below 40h (but `/;`) are reserved for later versions: they print themselves today, but write the character without the slash.
- **The variable escape is for plain variables.** `/x` prints the cell of x when the string is printed. An expression, an array cell or a value on the stack still needs `#` between two strings, and a string that is copied somewhere and printed later shows the value at that later time (IDOL keeps its message buffers free of escapes for this reason).
- **A string ending in a slash** must write `//`, or the slash escapes the closing quote. This applies to comments too.
- **Addresses print signed.** Anything above 7FFFh prints negative: F000h prints as −4096.

**From the programs**

| Name | Code | What it does |
| --- | --- | --- |
| One character | `32'` | Three bytes against four for `" "$` (PIG, SNAKE) |
| Glyph by value | `".XO?+"w@+,'` | Index a string with `+,` and print (REVERSI, CONNECT4, LIFE, SUPERTRK) |
| Two-character glyphs | `2* " .[]##"+ :,' 1+,'` | A doubled index picks a pair (TETRIS) |
| Card faces | `"A23456789TJQK"+,'` | (KLONDIKE, BLACKJCK) |
| n spaces | `[S1(:1<\32'1- 1);]` | `( n -- )`, safe for 0 (SKI, COPTER, G2048) |
| n of any character | `[ %1(%:'%1-:);;]` | `( n c -- )` for borders and rules (IDOL) |
| Leading zeros | `y@:1000<("0"$0):100<("0"$0):10<("0"$0)#` | One zero for each power of ten the value is below (G2048, IDOL) |
| Right-aligned in four columns | `[U :1000<(32'0):100<(32'0):10<(32'0)#32']` | A space for each power of ten the number is below, then a space after: line numbers in a listing (LEDIT) |
| Exactly three digits | `[U :100/;48+' :10/;10M48+' 10M48+']` | No loop (SUPERTRK) |
| Right-aligned | `[A 1-%:{:9>%:99>%:999>%9999>++++ 6%-"      "+$ }#]` | `( n w -- )` counts digits with flags and prints the tail of a string of six spaces (IDOL) |
| Digits without a buffer | `[N 1~% 1(10/ 48+% :0=0=); 1(E :0<0=);]` | Stacks the digits above a −1 marker, then prints them back (IDOL) |
| Unsigned decimal | `h@0<( h@32767& 10/ 8+ 10/ { + 3276+ # } # 0)( h@# 0)` | Prints 0–65535. Past 32767 the value is (h & 32767) + 32768, which is 3276 tens and 8, so the 8 goes into the last digit and the carry into the tens (B8SCALC) |
| Wipe old digits | `s@# " "$`, or `/}` after the number | A shorter number leaves nothing behind (KLONDIKE, BREAKOUT) |
| A live template | `"v/x;"g!`, then `1x! g@$ 2x! g@$` | The string's address is kept, and each `g@$` prints x as it is then: `v1;` and then `v2;`. The other side of the stored-message gotcha (tests.py) |
| Status line in one string | `"/~DUNGEON  Level /l  HP /h//20  Gold /g  Potions /p  Sword "$` | Placed, with four variables, in one `$`; `/h//20` prints h, then a slash (DUNGEON) |
| A buffer as a string | `34b@6+.`, then `b@$` | Store a quote after the text and `$` prints it (HANGMN28, MAZE, IDOL) |
| Rub out the last character | `8'32'8'` | BS, space, BS (TINYBAS) |
| Messages a fixed distance apart | `[ "WHAT?""SORRY""BREAK""HOW?"]x@7*6-+$` | Prints message x, 1 to 4: `[ ` pushes the address of the first quote, and each message takes 7 bytes with its quotes, so the shortest goes last. 21 bytes fewer than four tests (TBSIZE) |
| Grid lines by parity | `j@2M( cell line 0) j@2M0=( border line 0)` | One modulo picks the line (FIFTEEN, G2048) |

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Input

`?` does every kind of input, chosen by its argument: 0 waits for a key, a positive n waits up to about n ms and leaves the key and the time left, and a negative n reads a line.

| Name | Code | Effect |
| --- | --- | --- |
| Wait for a key | `0?` | No echo |
| Look for a key | `1?;` | 0 if none came; the `;` drops the time left |
| Wait up to n ms | `n?` | `( -- key rest )`: the key or 0, and about the ms left, 0 if no key came. `n?;` keeps just the key, `n?%;` just the time left |
| Read a number | `[N0v!1(0?:48<\48-:#v@10*+v!1);v@]` | Echoes digits; ends at any key below 0, such as CR. The [Console kit](#console-kit)'s N does the same with no variable, and ends at any non-digit |
| Read a line | `72~?a!` | The text at a ends with CR (13) |
| One character, confirmed | `1~?` | Typed, then CR |
| Quit on q | `1?;113=\` | Inside a loop |
| Filter: copy the input to the end | `0?:('0?:);` | With redirected input, `?` gives 0 at its end and the loop stops; the `;` drops that 0 |
| Filter by lines | `1( 72~?:a!( ... 1 0)( 0 0) )` | `n~?` gives address 0 at the input's end, and doesn't echo redirected input. In place of `...`, work on the line at a, leaving the stack as it found it |

- **Use `0?` for keys and `n~?` for typed text**, which echoes and handles Backspace for you.
- **i j k l are the arrow keys.** On a keyboard they sit like the arrows (or like w a s d), and their codes, 105 to 108, run in a row, so arithmetic on the key can stand in for four tests. Their low two bits are 1, 2, 3 and 0, all different, so `3&` turns i, j, k, l into 1, 2, 3, 0, and a four-character string indexed with `+,` gives each one's step, stored as a printable character with a bias: in Maze `"R0Pr"` less 81 is +1 for l, −33 (a row up, on a grid 33 wide) for i, −1 for j and +33 for k. Every other key also lands on one of the four, which Maze can allow because a wall stops a wrong step; mask or test the key first where a stray step would matter.
- **`1?` is a quick look, not a clock.** Each look can cost up to a millisecond, so in long computations look every few hundred steps.

**How the number reader works.** `[N0v!1(0?:48<\48-:#v@10*+v!1);v@]`, a piece at a time (from the tutorial):

| Piece | Meaning |
| --- | --- |
| `0v!` | The number so far, v, starts at 0 |
| `1(` | Loop: |
| `0?` | wait for a key |
| `:48<\` | if its code is below 48 (the code for 0), leave the loop: Return is 13 |
| `48-` | turn the digit's code into its value: 0 is code 48, 1 is 49 |
| `:#` | show the digit on screen |
| `v@10*+v!` | v becomes v × 10 + the digit |
| `1)` | and go round again |
| `;v@` | Throw away the key that ended it, and leave the number on the stack |

**From the programs**

| Name | Code | What it does |
| --- | --- | --- |
| Number reader with no variable | `[N0 1(0?:13=\:'48-%10*+1);]` | The total rides on the stack; Return ends it (HILO) |
| Number reader that ignores other keys | `[N 0n! 1( K :c!47> c@58<&( c@' n@10*c@48-+n! 0) c@13-) n@]` | Only digits echo; K stirs the random seed while waiting (MERCHANT, SUPERTRK) |
| Number from a typed line | `[N 3~?a! 0n! 1( a@,48- :d! 1~> d@10<& :( n@10*d@+n! 1a^; 0) ) L n@]` | Walks the line until a non-digit (WUMPUS) |
| A number, then a command letter | `t@,48- 32767&10<:h!( V n! 0)` then `t@,95&c! t@1+,13=x!` | h: a number came; c: the next character, in capitals; x: the line ends after it, so `5L` is a command and `5Lunch` isn't (LEDIT) |
| Digits at a place in the text | `[V 0 1( t@,48-:32767&10<0=:{(;0)}\ %10*+ 1t^; 1)]` | `( -- n )`, leaving t just after the digits (LEDIT) |
| Key to a number by position | `"wasd"i@+, c@=` in a loop | The index where the key matches is the command (G2048, ROBOTS, FIFTEEN) |
| Keypad to a step | `v@1- 3/ 1-d! 1-o!` | Position 0–8 to dy and dx of −1…+1 (ROBOTS) |
| i j k l as arrow keys | `0?3&"R0Pr"+,81-` | The step for a 33-wide grid: +1, −33, −1 or +33. MAZE in tweet280 keeps it as a word, `[D3&"R0Pr"+,81-]`, which its maze generator also calls with random bits. See below |
| j k l as −1, 0, +1 | `0?107-` | k is the middle letter, so subtracting its code leaves −1, 0 or +1; check the range (`:1+32767&3<`) unless every key may move. No game uses it yet: HOPPER uses the two-test form above |
| Ask until valid | `1( K 48- :c!0> c@8<&:( ; c@F 0) 0= )` | A bad key leaves the false flag, so the loop asks again (CONNECT4, KLONDIKE) |
| Echo printable keys only | `:32>(:' 0)` | (KLONDIKE, WUMPUS, QUBIC) |
| Letter, then digit | Remember a letter key in l; a digit after it fires | Two-key commands like B7 (BATTLE) |
| A pause | `999?;;` | About a second, cut short by a key; drops the key and the time left (SIMON) |
| Take a paste as fast as it comes | `1( 0?:p@. 31> 1p^ e@<&)` inside the line loop | The inner loop stores every byte and runs while they are printable and the buffer has room, with no skip, so a character costs as little as it can (about 3,500 Z80 cycles on the base build). The control character that ends it is at p−1 for the outer loop to look at. Parse once the whole paste is in (B8SCALC) |
| A check sum for pasted text | `:h^;'` when printing, `:,m^;` when reading | Add every byte as it is printed and print the sum last; reading back, add the same bytes and compare. A lost character shows (B8SCALC) |
| A random pause that spots a jumped start | `t@2047&999+?` | A key back means too early (REFLEX) |

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Screen

B8Script's screen commands are five escapes inside the strings that `$` prints. Each build turns them into ANSI sequences or the machine's own screen routines, so a program's screen code runs unchanged on every console.

| Name | Code | Effect |
| --- | --- | --- |
| Clear the screen | `"/{"$` | Clears it and homes the cursor (row 0, column 0) |
| Clear to the end of the line | `"/}"$` | The cursor stays put |
| Cursor to row, column | `r c"/~"$` | `( row col -- )`, both counted from 0 |
| Home the cursor | `0 0"/~"$` | Draw over the old picture without clearing it |
| Print at a place | `5 10"/~Hello"$` | The escape and the text in one string |
| A status line | `0 0"/~Score /s  Lives /l/}"$` | Writes over the last one: `/}` clears what is left of it |
| Several places in one string | `3 0 1 0"/~Top/~Next"$` | Each `/~` takes the next pair, the first nearest the string |
| Hide the cursor | ``"/`"$`` | At the start of a game that redraws |
| Show the cursor | `"/\|"$` | Before the program ends |
| Show the cursor on every ending | `[2 "/\|"$]` | Once, at the top: the end event shows the cursor however the program ends, at the end of its text, by `\`, by Ctrl-C or by an error |
| Cursor word | `[Y"/~"$]` | `( row col -- )`; `5 10Y"Hi"$` is one character shorter than `5 10"/~Hi"$`, so the word's 8 characters pay off after about eight places |

- **Counted from 0.** Row 0 is the top line and column 0 the left edge; on an 80 × 24 screen the last cell is row 23, column 79.
- **Order of the pairs.** `/~` takes the column from just under the string's address and the row from under that; a second `/~` takes the pair below those. So push the pairs for a string's places last first.
- **A program that hides the cursor must show it again** before it ends. `[2 "/|"$]` at the top does it on every ending, including a stop by Ctrl-C or an error.
- **Draw to the edge with care.** What happens after the last column is implementation-defined; place the cursor yourself.
- **More than the escapes.** Colours and the like need a terminal's own sequences, sent with `/[` or `27'`; they work only on that kind of terminal.

**From the programs**

| Name | Code | What it does |
| --- | --- | --- |
| Home, don't clear | `0 0"/~"$` at the top of the draw | Overwrites the old picture in place, with no flicker (LIFE; TETRIS starts at line 1, under its top line) |
| A page drawn in place | `0 0"/~"$`, the rows, `"/}"$` for a row with nothing in it, and a status line that ends in `/}` | Clear once at the start; every page after overwrites the last, and nothing scrolls (HEXDUMP) |
| Index straight to the cursor | `[P32/"/~"$]` | `/` leaves the quotient (the row) under the remainder (the column): the order `/~` takes them in (SNAKE, DUEL, DUNGEON) |
| Cell to screen place | `[Q2*5+%4*29+Y]` | Scale and offset each half for Y (LIGHTS, BATTLE, G2048) |
| Clear, then draw | `"/{IDOL/;/;..."$` | The clear and the first text in one string (IDOL) |
| Clear and place in one string | `1 0"/{/~+"$` | Clears, then puts the frame's first corner at row 1 (IDOL) |
| Cursor back after drawing | `[Z p@P 64' p@P]` | Printing moves the cursor, so place it again (ROBOTS) |
| Redraw only what changed | Compare with a shadow copy, or XOR rows | After a move most of the screen is not sent again (IDOL, G2048, LIGHTS) |
| Erase, move, redraw | Rub everything out, move it all, draw it all | Movers never overwrite each other's new places (ROBOTS) |
| Sprites over a map | Draw the map, then place each live entity with the cursor | (DUNGEON) |
| Paddle that erases its trail | `19p@19 0"/~/}/~===="$` | Go to the start of the paddle's row, clear it with `/}`, then draw the bar at its place: nothing is left behind, and no blank runs past the right edge (BRKOUT28) |
| Overwrite a line | `"/M/}"$` | CR then clear to the end of the line hides what was shown (SIMON) |
| Clear a panel | Print a row of spaces on each line | Clears part of the screen, not all of it (IDOL) |
| Status at the bottom | `17 0"/~score /l"$` | Place, label and value in one string (SNAKE) |
| Rows before the divide | `[P34+17/:+1-Y]`, `[P40+40/"/~"$]` | Adding k widths to an index before `/` adds k to the quotient (the row) and leaves the remainder (the column) alone, so a row offset costs nothing extra (MINES, DUNGEON, BATTLE, ROBOTS, REVERSI) |
| One row, two places | `i@4+:42%2"/~/i  . . . ./~/i  . . . ."$` | `:42%2` turns row r into `r 42 r 2`: column 2 for the first `/~`, column 42 for the second (BATTLE) |
| Both walls in one string | `j@49j@0"/~\|/~\|"$` | The left and right bars of a frame row with one `$` (BREAKOUT, ROBOTS) |
| Clear the line, put the border back | `%79"/}/~\|"$` | `/}` also erases the frame's right-hand bar, so a second `/~` in the same string redraws it (IDOL) |
| Clear a line and step in | `0 0Y"/} "$` | To the start of the line, clear it, and a space: the text starts at column 1 on a clean line (IDOL) |
| Mark the map and draw from one index | `192:(1-:32+:g@+1%.32/"/~#"$:);` | The bricks lie one map row down, so the same index marks the map byte and, through `32/`, gives the screen row and column (BRKOUT28) |

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Random numbers

B8Script has no random command; the games carry the [Random kit](#random-kit): the idle event (or K) seeds from how long the player takes to press a key, and R draws numbers from a linear congruential generator.

| Name | Code | Effect |
| --- | --- | --- |
| Seed from every key wait | `0r! [3 1r^;]` | The idle event counts in r while any `0?` waits, so every `0?` stirs the seed |
| Seed from key timing | `0r! [K0 1(;1r^;1?;:0=)]` | `( -- key )`: counts in r until a key comes. For a program whose `[3` does something else |
| Random 0 to n−1 | `[Rr@25173*13849+:r!256/;255&%M]` | `( n -- r )`; needs M (BATTLE, MINES, MERCHANT and most games) |
| Random, remainder inline | `[Rr@25173*13849+:r!256/;255&%/%;]` | The same, with the modulo written in, for a program with no other use for M (IDOL, NIBBLE) |
| A die | `6R1+` | 1 to 6 |

- **Use the high byte.** The low bits of a 16-bit LCG repeat quickly, so R takes `256/;255&` before the modulo.
- **Wait for a key before the first R:** `0?` with the idle event counting, or K. A title screen's "press a key" is the natural place; without a key wait the numbers come out the same every run.
- **Good enough for games only:** there are just 65,536 states.

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Game and real-time patterns

The games share a few shapes: a frame is a steady timed key wait, end conditions fold into the loop flag, and the computer player tries a move, tests it and takes it back.

| Name | Code | What it does |
| --- | --- | --- |
| Steady frame | `20 1( ? % :( ...handle the key... 0) ; : ) ;` | One frame of 20 ms that every key in it acts within: n? leaves the time left on top, and the loop waits again for just that, so a burst of keys never shortens the frame and a held key doesn't speed the game up. It never calls `0?` (n is above 0 every pass) and goes on only while time is left. The handler keeps the key for the `;` after the block, which also drops the 0 of no key; the last `;` drops the loop's 0 (BREAKOUT, NIBBLE, every real-time game). See *Time with the wait* below |
| Frame loop | `1( 20 1( ? % :( :c! E 0) ; d@0=& : ) ; 1n^ s@>( 0n! G 0) d@0=)` | A steady frame, then gravity every s+1 frames. `d@0=&` ends the frame at once when the game is over, so no key acts after that (TETRIS) |
| Frames per second | `99` for about 10 steps a second, `20` for 50 | The steady frame's length is also how long the game waits for input (README, all real-time games) |
| Speed from what's left | `b@24/;2+v!` | Fewer bricks, fewer frames per ball step (BREAKOUT) |
| All end conditions in the flag | `1( D K c! ... V h@0> c@113-& )` | Go on while alive and the key wasn't q (DUNGEON) |
| Try, then commit | `[T X0=:( e@x! f@y! g@o! 0)]` | Test a candidate position, keep it only if it fits (TETRIS) |
| Hard drop | `1( x@e! y@1+f! o@g! U )` | Repeat the one-row move while it works (TETRIS) |
| Look again after a clear | `F( ... 0)( 1~u^; 0)` | Step up a row only when the row wasn't full (TETRIS) |
| Keep the best so far | `:j@>( :j! i@m! 0);` | Store the score and the move together (QUBIC) |
| Computer player | Place, test, take back; try for self, then for the opponent, else random | (CONNECT4, QUBIC) |
| Negamax | Swap players with T and call N; save shared variables on the return stack | About 110 characters for perfect tic-tac-toe (TICTAC) |
| Predict the player | `i@3*p@+9/%;` | Indexes what the player did last time after the same two moves (RPS) |
| A puzzle by playing it | Shuffle from solved with legal moves | Always solvable (FIFTEEN, LIGHTS); LIGHTS14 presses every 8th cell, mod 25, until a key comes: `1(8+25/%;:QT1?;0=)` |
| The key as the seed | `0?1(:25/%;QT1-:)` | The key's code picks the start, so the same key always gives the same puzzle, and a player can name one: in Lights Out, pressing as many cells as the code gives 50 boards from the printable keys |
| Walk to a sentinel | `c@d@+ 1( d@+ :,o@= )` | Border bytes match nothing, so the walk stops at the edge (REVERSI) |
| Bounce | `d@~d!`, or `[Z:@~%!]` then `dZ` | Negate a velocity (BREAKOUT, BRKOUT28) |
| Many speeds from one counter | `1t^%/%;0=` for row c | Row c moves when t is a multiple of c; t goes up once per row, 7 a frame, and 7 shares no factor with 2 to 6, so each row moves exactly every c frames (HOPPER) |
| A lane in a cell | A set bit is a car; R moves it; drawing tests the top bit and doubles | Traffic both ways from one rotate word, and the collision test is the same rotate (HOPPER) |
| Smooth motion | `x@4/;` | Positions in quarter cells, drawn in whole ones (COPTER) |
| Capped gravity | `v@1+:3>(;3 0)` | Falling speeds up to a limit (COPTER) |
| Flood fill without recursion | Sweep until nothing changes, or keep an explicit stack | Recursion can pass the 64 return-stack entries every build guarantees (MINES) |
| A maze by random walk | Step two cells at a time at random; on a cell never visited, open the wall crossed; stop when every cell is visited | Aldous–Broder: a perfect maze with no bias, in one loop with no stack, about 80 characters. Slow, as the walk wanders to find the last cells (MAZE in tweet280) |
| Closest exit, no distances | `E:Z&:(%;0)(;0) "0011221133112211"+,48-` | On a grid every step changes the across-plus-down distance by one, so the exit closest to a target is the first one, in the tie order, that heads toward it. E gives the open exits as bits, Z the ways toward the target; AND them, fall back to all exits if none is left, and a 16-character string gives each mask's first bit (NIBBLE) |
| Tables instead of a division | `:1764+,:y!%2352+,:x!` | The row and column of every cell, kept in tables a fixed distance past the board: two fetches in place of a division by the row length on every move (NIBBLE) |
| One mover per frame | Frame 0 of a cycle moves the player, frames 1 to 4 the ghosts | Every step of the player has the same work between, so it moves evenly even where the work is slow (NIBBLE) |
| Catch up on arrival | Update a place from the day you last saw it | Nothing runs for places you aren't at (IDOL) |
| Play again | `K 121=)` | The outer loop's flag is whether the key was y (all) |

**Time with the wait, not with a count of tiny waits.** Make each frame a steady frame with n about the frame you want (20 for 50 frames a second), act on each key that comes, and count frames for slower events such as gravity. A frame then lasts about n ms on every machine, whatever keys come in it. A loop of `1?` with a large count to make a second runs at a different speed on every machine: each pass also costs the time its own code takes, which differs from machine to machine, and on some hosts the shortest wait is far longer than 1 ms (15.6 ms on Windows without a high-resolution timer). Keep each frame's work short. A plain `n?` frame is not steady: a key ends the wait early, so frames with keys in them are shorter and a held key speeds the game up; the steady frame waits out what the key left. The machine's own work still adds to every frame, and it differs from machine to machine, so a game whose pace matters can let the player choose the speed (NIBBLE).

**From the programs**

| Name | Code | What it does |
| --- | --- | --- |
| Chances | `100R90>`, `4R0=`, `2R(` | 9 in 100, 1 in 4, a coin flip as its own flag (SUPERTRK, IDOL, DUNGEON) |
| −1 or +1 | `2R2*1-` | (BREAKOUT); `1 10R0=-` gives 1, or 2 one time in ten (G2048) |
| Wobble by a percentage | `21R10- *100/;+` | A value moves by −10 to +10 percent (IDOL) |
| 1 to n, other constants | `[Z s@25173*13849+:s! 16/;4095& %/%; 1+]` | Twelve bits from the middle of the state (TINYBAS) |
| Shuffle | `51i! 1( i@1+R j! i@d@+, j@d@+, i@d@+. j@d@+. 1~i^ 0>)` | Fisher–Yates, swapping by fetching both bytes first (KLONDIKE) |
| Random empty cell | Count the empties, draw below the count, count down to it | Never loops forever on a full board (G2048, BATTLE) |
| Retry until empty | `1( 8R 8R C :a!, )` | Simplest when the board is mostly empty (SUPERTRK) |
| Seed from one wait | `32767?%;` | `( -- seed )`: the ms left when the player pressed a key, up to about 32 seconds after the prompt, so the seed is their timing (HILO, HURKLE, NIM, SIMON, BLACKJCK, HANGMN28, MASTER28, MAZE, WORDY). If no key comes, the seed is 0 and the game starts by itself: it plays as an attract mode, or the player restarts it, and a fixed seed after half a minute's wait costs little. Use it once a game, not in a loop inside it: each pass would wait up to 32 seconds. As the first wait of a loop round the whole game, it is the key that starts the next game too (HILO, NIM, SIMON and the others). Other ways, where the bytes allow: count in the idle event `[3` while `0?` waits (REVERSE), or work until a key comes (LIGHTS14 scrambles its board until then) |
| Seed on the stack | `32767?%;7&20+` | The time left is the seed, masked into range (NIM, HILO) |
| Stir in the player | `?%:r^;` in a steady frame, `N:r^;` | Each key, or each number typed, goes into the state (SKI, KINGDOM) |
| Replay a sequence | `s@r!`, then the same draws | Store only the seed (SIMON) |
| A world from a seed | `[H 0G@+ 25173*13849+ r! 1R;]` | Names, prices and maps are drawn again from seed and place, not stored (IDOL) |
| Cheap sizes | `7&`, `31&`, `3&` on R's byte | Masks for power-of-two ranges skip the modulo (SIMON, BLACKJCK) |
| A shorter step that reaches every state | `r@5*1+:r!4096/;` | Any multiplier one more than a multiple of 4 with an odd increment goes through all 65,536 states, as the kit's R does; `5*1+` is the shortest. That matters when a loop runs until chance finishes it: a random walk driven by a short cycle can go round the same cells for ever. `4096/;` brings the top bits down for a `3&`; the division is signed, so the sign bit takes part too (MAZE in tweet280) |

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Machine code and the hex loader

The grave does two jobs: followed by a hex digit it loads bytes, followed by anything else it calls the code at the address on top.

| Name | Code | Effect |
| --- | --- | --- |
| Load (Z80, 8080) | ``8_:d! `D1E129E5D5 ;`` | Code that doubles TOS, kept at d |
| Call it | ``21 d@` #`` | Prints 42 |
| Build code over several lines | ``16_:x! `3E2A `3C ;`` | Each load overwrites the last RET |
| Binary data, zero bytes included | `3_h!` then ``h@:`3412;@`` | Strings hold text; the loader holds everything else |
| Write a record | ``p@`FF7F040D;`` | Stores the cell 32767 and the bytes 4 and 13 at p, low byte first: 12 bytes against 21 for `32767p@!4p@2+.13p@3+.`. The RET byte the loader adds lands after them, so leave room (TBSIZE) |

- **Allocate one byte more than the code,** for the RET the loader writes after it.
- **Save the start first** with `:` or `{` before the first load, and drop the final address with `;`.
- **Space after a load** when a digit or A–F, a–f comes next, or the load swallows it; likewise a grave that should call must not be followed by a hex character (``x@` b@``).
- **Never checked.** The loader and the code it runs are the programmer's responsibility, even on checked builds; each CPU's appendix gives the calling contract.

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Making programs small and fast

Every character costs a byte of memory and a dispatch each time it runs, so the same choices make a program both smaller and faster.

| Tip | Example |
| --- | --- |
| Keep a counter on the stack | `1-` is 2 bytes; `1~t^;` is 5 (HILO, REFLEX) |
| Subtract rather than add a negative | `5-`, not `5~+`: a negative number is a number and a negate, one more dispatch each time it runs |
| Print one character with `'` | `32'` is 3 bytes; `" "$` is 4 |
| Put variables in the text | `"Day /d"$` is 9 bytes; `"Day "$d@#` is 10, and each further number saves 4 more (most games) |
| Place text with the escape, for a few places | `5 10"/~Hi"$` needs no word; past about eight places a cursor word `[Y"/~"$]` is shorter overall (IDOL keeps Y; MAZE and DUEL write the escape) |
| Let the value be the flag | `4:(` pushes a count and enters the loop (TICTAC) |
| Use `)(` for an else | `( then 0)( else 0)` is 3 bytes shorter than `:( then 0)0=( else 0)` and 5 shorter than `:{( then 0)}0=( else 0)` |
| Double with `:+`, halve with `2/;` | Both are fast; other multiplies and divides run the full routine |
| Take both results of `/` | One division gives row and column |
| Keep hot constants in variables | A literal is read digit by digit each time it runs; `m@` is one fetch |
| Keep comments out of hot code | A comment is a string that is skipped each pass; put notes before the word (all games) |
| Strip finished programs | Keep only the spaces that separate: `12 34`, `5 3~`, `0 1(`, `1 1_.`, `0) (`, a load before a hex character (`b8strip.py`). Spaces and line breaks are read and dispatched each time they run, like any command |
| Keep a note in a stripped program | `b8strip.py` keeps a comment whose text starts with `!`: `"! K tests Break key.";`. Only for a setting a user may need to change for their own machine, in one short line |
| Tables beat if-chains | One multiply and fetch decide a character's class (TINYBAS) |
| Jump through a table of handlers | `t@,::+h@+@Y` finds the handler for a character and calls it: no tests at all, and nothing skipped (TBSPEED, about 3 times as fast as TINYBAS) |
| Move a rare branch into a word | Every byte of a skipped block costs time. `f@10-@u@-(D 0)` skips 3 bytes when the branch isn't taken, where the same loop written inline skipped 25 (TBSPEED) |
| Inline a word used once | A definition costs `[X`, `]` and a call: 4 bytes more than writing the body where it is used (TBSIZE) |
| Store data as biased text | `"BCDLNVWX"+,77-` is shorter than code that builds the table |
| Derive, don't store | Names, prices and maps redrawn from a seed shrink both memory and save codes (IDOL) |
| Fast path first | Print to the screen with one `$`; copy a byte at a time only into a buffer (IDOL) |
| Spend letters on the hot words | Rarely used routines go in a numbered table (IDOL) |
| Push the identity before a fold | Start at 0 for OR or −1 for AND under the loop, so no result variable is needed (G2048, LIGHTS) |
| Hot byte loops in machine code | On a CP/M build, LEDIT's move and scanner take about 60 clock cycles a byte, against about 2,600 for the same loop in B8Script (LEDIT) |

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Gotchas

These are the slips that bite most, especially in the small games.

| Gotcha | What to do |
| --- | --- |
| `53~` is −53 | Two numbers in a row need a space: `5 3~` pushes 5 and −3 |
| `~` is not NOT | `~` negates: NOT a flag with `0=`, NOT a value with `~1-` (see *NOT and negate*) |
| `0) (` is not an else | Only `)(`, with nothing between, is an else; with a space the `(` takes a flag. A stripper must keep that space (`b8strip.py` does) |
| A data string followed by `;` | `b8strip.py` takes a string whose address is dropped at once for a comment and removes it, even when code counts on its bytes being there. Hold such strings in an anonymous block, `[ "WHAT?""HOW?"]` (TBSIZE) |
| A copied flag under the body | In `test :( body 0)` the copy of the flag sits on the stack while the body runs, so a body that takes values from below takes the flag instead. Keep the flag in a variable: `test :l!( body 0)l@` (TBSIZE) |
| `\` in a then-part runs the else | In `a( x\ ... 0)( else 0)`, `\` hands over to the else, as a false flag would. To leave the then-part without the else, put the part that leaves in a block of its own: `a( 1( x\ ... 0) 0)( else 0)` |
| Variables start with garbage | Store before you read; a checked build hides this by zeroing them |
| `x#` prints an address | You meant `x@#` (tutorial) |
| `{` and `}` unpaired inside a block | `)` jumps to whatever is on top of the return stack |
| Deep recursion | Every build holds 64 return-stack entries and 64 data cells; most hold more, but don't count on it. Loop or tail-call with G instead (TICTAC's perfect play peaks at 43 entries) |
| A slash in a string or comment | Write `//`: `"y//n"` prints y/n, where `"y/n"` would print y and then variable n (IDOL, QUBIC) |
| A variable escape in a stored message | `/x` reads x when the string is printed, so text copied into a buffer and shown later prints the later value; keep `#` for numbers there (IDOL) |
| `&` and `\|` don't short-circuit | Both sides always run, so the second must be safe when the first is false (BATTLE) |
| Do-while runs at least once | Test first, or use the copied-count form, when zero passes is possible (SUPERTRK) |
| Words sharing scratch variables | Note which word uses which letter; prefer the stack inside reusable words (BATTLE, REVERSI, TINYBAS). A word that reuses a variable its caller still needs breaks the caller quietly: a key kept in z is lost if the number reader also uses z. A word that makes its scratch local with the [Locals kit](#locals-kit)'s `V` can't do that |
| Divide by zero still runs on an unchecked build | Guard it yourself; never call R with 0 (TINYBAS, G2048) |
| Values past 32767 wrap | Cap them, or keep two cells (KINGDOM, G2048) |
| R's byte is one higher when the state is negative | Truncation toward zero; harmless, the result is still 0–255 (all games) |
| A key ends a wait early | A plain `n?` frame with a key in it is shorter, so a game speeds up while keys are held. Loop on the time `n?` leaves: the steady frame (README) |
| Counting polls is not a clock | `1?` lasts 15.6 ms on Windows without a high-resolution timer. To time a key, count in the idle event: `[3 1t^;]`, then `0t!0?;` leaves the milliseconds in t (REFLEX) |
| The last cell of the last row | Writing it can scroll some terminals; stop one column short (IDOL) |
| A digit at the start of an editor line | It's taken as a line number; start the line with a space (tutorial) |
| Stray keys as indexes | Mask them into range, or they write outside a table (LIGHTS14) |
| System values differ by build | The addresses in each CPU's appendix in [implementing.md](implementing.md) tie a program that uses them to that build. The heap limit and the version-and-flags cell do not: read them with `0_@` and `0_2+@` at the start (under [Memory and data layout](#memory-and-data-layout)) |
| A kit letter used for something else | The [kit letters](#kit-letters) are a convention: a program that loads a kit must not define the same letter again |
| Code rewritten in place runs wrongly on a fast build | The base and fast builds cache where skips end, by address, heap included; run the skip-cache flush (under [Words and code as data](#words-and-code-as-data)) after changing code and before running it (B8SCALC) |

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Debugging

Develop on a checked build, which stops with an error code, the line and column, and both stacks; then test once on an unchecked build too.

| Name | Code |
| --- | --- |
| Stack-leak sentinel | `12345` first, then `12345=0=("Stack leak"$0)` last |
| Trace a value | `:#" "$` |
| Mark a place | `"@3"$` |
| Test machine code by itself | A scrap program that loads it, calls it with known values and prints what it leaves, before the program relies on it (LEDIT's move and scanner) |
| Read a stripped program | `b8pretty.py NAME.B8S` lists it as infix pseudo-code with the source beside each line, and works out each word's stack effect; a names file (`NAME.SYM`) names the letters |

- **Take the sentinel out** before the program goes into a pipe, since it prints.
- **A checked run is not proof.** Checked builds zero the variables, so a program that reads before it stores can work there and fail unchecked.
- **Ctrl-C breaks every build,** and a checked build reports `B` with the place, which shows where an endless loop was spinning.

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Exercises

Practice problems from the old tutorial, with one answer each. There is usually more than one right answer; if yours prints the right thing, it's right.

| Problem | One answer |
| --- | --- |
| Print (7 + 5) × (10 − 6) | `7 5+10 6-*#` prints 48: each bracket leaves its answer, and `*` multiplies the two |
| Print `3 + 4 = 7`, letting B8Script work out the 7, then `Easy!` on the next line | `"3 + 4 = "$ 3 4+# "/;Easy!"$` |
| Print the cube of 6 with `:` and no variables | `6::**#` prints 216: two copies make three 6s, then two multiplies |
| Is 100 divisible by 7? | `100 7/%;#` prints 2, the remainder, so no |
| A 12 × 7 rectangle: print `Area: 84` from variables w and h, then `12 by 7` | `12w! 7h! "Area: "$ w@h@*# "/;/w by /h"$`: the area is worked out on the stack, so it needs `#`; w and h are plain variables, so the escape prints them |
| Print `Freezing!` below 0, else `Not freezing` | `10t! t@0<( "Freezing!"$ 0)( "Not freezing"$ 0)`; try `5~t!` too |
| The five times table to 50 | `1i! 1( i@5*# " "$ 1i^ 11<)` |
| The even numbers from 2 to 20 | `1i! 1( i@2/%;0=( i@# " "$ 0) 1i^ 21<)`, or count in twos: `2i! 1( i@# " "$ 2i^ 21<)` |
| A word C that cubes with S (square), and L for a new line | `[S:*] [C:S*] [L"/;"$] 2C# L 3C#` prints 8 and 27 |
| Add two numbers read with N, and say so if the total is over 100 | `"First: "$ N "/;Second: "$ N + :t! "/;Total: "$ # t@100>( "/;Wow, that's a lot!"$ 0)`: `:t!` keeps a copy of the total to test after `#` has printed it |

**Guess the number, made yours.** The game at the end of the [tutorial](tutorial.md) picks 1 to 99. For 1 to 999, change the three numbers that set the range. To give up after seven guesses, end the loop when the guess is right *or* the seventh guess is used, and let an if-else pick the message:

```text
   g@s@= t@7= | 0=)
g@s@=( "Got it in /t tries!/;"$ 0)(
   "Out of guesses! It was /s/;"$ 0)
```

[↑ Back to top](#b8script-idioms-tips-and-tricks)

## Sources

- [b8script.md](b8script.md): the spec's Idioms and Tips and gotchas sections, before the documents were split (December 2026); the traps stayed in the spec
- The old tutorial (tutorial.md before the split): its challenges, the number reader taken apart, and the patterns it taught; and [tweets.md](tweets.md)
- [programs/cpm/](../programs/cpm/): HEXDUMP and LEDIT, the sources of Files under CP/M
- The kits: the words the programs already shared, with the Strings kit's Q and W, the Console kit's N and the Math kit's J written for this collection and tested in the reference interpreter
- [games/](../games/): the commented .TXT sources of the 23 full-size games, their README, and the tweet-size games in tweet140 and tweet280
- [experiments/tinybas-opt/](../experiments/tinybas-opt/): TBSPEED and TBSIZE, TINYBAS rewritten for speed and for size

Code quoted from a program was checked against its source; rows that describe a pattern in words have no code to check.

[↑ Back to top](#b8script-idioms-tips-and-tricks)
