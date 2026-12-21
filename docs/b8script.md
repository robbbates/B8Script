# B8Script Spec

Version 1.0 · Dec 16, 2026 · @ROB8S

B8Script is a postfix stack language for 64 KB 8-bit computers. Every instruction is one ASCII character, and the source text runs directly, with no compile step.

This spec says what every implementation must do. The other documents:

| Document | What it is |
|---|---|
| [tutorial.md](tutorial.md) | A short tutorial for someone who has never seen B8Script |
| [cheatsheet.md](cheatsheet.md) | One printable page: every character, the escapes, the error letters, the common idioms |
| [idioms.md](idioms.md) | Idioms, tips and ready-to-paste kits of words, grouped by job |
| [style.md](style.md) | How to lay out B8Script so it reads well |
| [implementing.md](implementing.md) | How to write an interpreter: what it needs, the skipper, what each command must do, the tricks for size and speed, and an appendix per CPU |
| [benchmarks.md](benchmarks.md) | The interpreters' speed and size, and how they were measured |

**Contents**

- [Execution model](#execution-model)
- [Literals](#literals)
- [Character reference](#character-reference)
- [Control flow](#control-flow)
- [Memory, heap and machine code](#memory-heap-and-machine-code)
- [Errors and checked builds](#errors-and-checked-builds)
- [The break key](#the-break-key)
- [Events](#events)
- [The console](#the-console)
- [Versions](#versions)
- [Traps](#traps)
- [Appendix F: The family](#appendix-f-the-family)
- [Moved from this spec](#moved-from-this-spec)

## Execution model

A program is a byte string read left to right until a NUL byte. Each character acts at once on the stacks or the reading position.

| Item | Rule |
|---|---|
| Cell | 16 bits. Cells are untyped bit patterns: the same cell is a signed number (−32768 to 32767), an unsigned number or an address, depending on what reads it. Arithmetic wraps |
| Truth | 0 is false, anything else true. Comparisons return −1 or 0 |
| Memory | Byte-addressed 64 KB. Cells in memory are little-endian, unaligned |
| Data stack | Operands and results. TOS is the top, NOS the one below. It holds at least 64 cells |
| Return stack | Return addresses, block starts and values parked with `{`, one entry each. It holds at least 64 entries |
| Ignored | Control characters (01h–1Fh), space and DEL (7Fh) |
| Reserved | 80h–FFh outside strings. Programs must not use them there. Unchecked builds ignore them; checked builds stop with `X`. Inside strings they are allowed and printed as they are; what they look like is up to the terminal |
| End | NUL. The end of a loaded file counts as NUL |

Operands follow written order: `a b -` is a − b. Effects are written `( before -- after )`, top on the right; `R:` marks the return stack.

**Addresses point into the loaded program.** The interpreter loads the source text into memory and runs it in place, so the reading position is an ordinary memory address. String addresses from `"`, word addresses, block starts and return addresses all point into that loaded text. A program can read its own text with `@` and `,`, and even rewrite it with `!` and `.`, as long as the text it changes is never run or skipped again (see [How skipping works](#how-skipping-works)).

**A program behaves the same everywhere.** The same program gives the same results on every implementation and in every [environment](implementing.md#environments) (runner, prompt or editor), except where this spec says a value is undefined or implementation-defined. The things a program must not rely on are collected under [Don't rely on](#dont-rely-on).

[↑ Back to top](#b8script-spec)

## Literals

**Numbers** are decimal. A digit starts a number, and the interpreter reads digits until a non-digit, then pushes the value: `12 34` is two numbers, `12+` adds 12. Values beyond 16 bits wrap: 40000 reads as −25536, and 61440 is the same cell as −4096 (F000h).

**Negative numbers** have no literal of their own: write the number and negate it with `~`, so −5 is `5~` and −1 is `1~`. `-` always subtracts: `5-3` is 2.

**Characters** have no literal; push the code (`65` for A).

**Hex** has no literal either: see [Bits, bytes and hex](idioms.md#bits-bytes-and-hex) in idioms.md for ways to write hex constants.

**Strings.** `"` pushes the address of the text after it and skips to the closing `"`. The text stays inline and nothing is copied. `$` prints it: `"Hi"$`.

Inside a string, `/` and the character after it are an escape. Escapes are decoded only when `$` prints the string.

| Escape | Gives | Examples |
|---|---|---|
| `/@` to `/_` | Control codes 00h–1Fh: the character with bit 6 cleared | `/M` CR, `/J` LF, `/[` ESC |
| `/` before 00h–1Fh, `/` or `"` | That character | `/"` = `"`, `//` = `/` |
| `/` before 20h–3Fh, but `/`, `"` and `;` | Reserved: see below | |
| `/;` | A newline: CR LF, as `/M/J` | `"Done./;"$` |
| `/DEL` | `?` (DEL with bit 6 cleared) | |
| `/a` to `/z` | That variable's value, printed as `#` prints it: signed decimal, no space. It is read when the string is printed | `"Score: /s"$` |
| `/{` | Clear the screen; the cursor goes to the top left | |
| `/}` | Clear from the cursor to the end of the line | |
| `/\|` | Show the cursor | |
| `` /` `` | Hide the cursor | |
| `/~` | Move the cursor to a row and column, both counted from 0: `( row col -- )`, taken from the top of the data stack when `$` reaches it. `$` has already taken the string's address, so `r c"/~*"$` needs `row col addr` on the stack beforehand | `5 10"/~*"$` |
| `/` before 80h–FFh | That character with bit 6 cleared | |

**Reserved escapes.** `/` before a space, a digit or the punctuation from 20h to 3Fh (all but `/`, `"` and `;`) prints that character in this version, but a later 1.x may give it a meaning, so don't rely on it: write the character without the slash. In a comment, which is never printed, they do no harm.

Each `/~` in a string takes two more cells, in order: `1 2 3 4"/~a/~b"$` prints `a` at row 3, column 4, and `b` at row 1, column 2. The console escapes (`/{` `/}` `/|` `` /` `` `/~`) are described under [The console](#the-console).

A skip steps over `/` and the character after it, so `/"` puts a quote in a string without ending it. The same rule means a `/` just before the closing quote escapes the quote: a string that ends in `/` must write it as `//`. This applies to comments too, since a comment is a string.

[↑ Back to top](#b8script-spec)

## Character reference

Characters marked **†** have a catch, explained under *Marked characters* below the tables.

**Arithmetic and logic**

| Char | Meaning | Effect |
|---|---|---|
| `0`–`9` | Decimal number | `( -- n )` |
| `+` `-` `*` | Add, subtract, multiply | `( a b -- n )` |
| `/` **†** | Divide, truncating toward zero, and leave the remainder on top (it takes a's sign). Dividing by 2 or −2 must be fast | `( a b -- q r )` |
| `&` `\|` | Bitwise AND, OR | `( a b -- n )` |
| `~` | Negate (two's complement) | `( n -- -n )` |
| `<` `=` `>` | Signed compare | `( a b -- flag )` |

**Stack**

| Char | Meaning | Effect |
|---|---|---|
| `:` | Dup | `( a -- a a )` |
| `;` | Drop | `( a -- )` |
| `%` | Swap | `( a b -- b a )` |
| `{` **†** | Data to return stack | `( a -- )` R:`( -- a )` |
| `}` **†** | Return stack to data | `( -- a )` R:`( a -- )` |

**Storage**

| Char | Meaning | Effect |
|---|---|---|
| `a`–`z` **†** | Address of that variable | `( -- addr )` |
| `@` `!` | Fetch, store cell | `( addr -- n )` `( n addr -- )` |
| `^` | Add to a cell and fetch: add n to the cell at addr, store the sum there and push it. It wraps at 16 bits, as `+` does | `( n addr -- new )` |
| `,` `.` | Fetch (0–255), store byte | `( addr -- c )` `( c addr -- )` |
| `_` **†** | Move the heap top by n (signed) and push the old top | `( n -- addr )` |

**Flow control**

| Char | Meaning | Effect |
|---|---|---|
| `(` `)` | Block start, block end | `( flag -- )` |
| `)(` **†** | Else, next case: a `(` written directly after `)` | `( -- )` |
| `\` **†** | Break if true | `( flag -- )` |
| `[` **†** | Define: `[X` a word, `[x` a variable, `[ ` an anonymous block, `[0` to `[3` an event | `[ `: `( -- addr )` |
| `]` **†** | Return |  |
| `A`–`Z` **†** | Call that word |  |

**Console**

| Char | Meaning | Effect |
|---|---|---|
| `"` **†** | Address of the inline string | `( -- addr )` |
| `$` **†** | Print string, decoding escapes | `( addr -- )` |
| `'` | Emit a character (the low byte) | `( c -- )` |
| `#` | Print signed decimal, with no space after | `( n -- )` |
| `?` **†** | n > 0: wait up to about n ms for a key; leave it, or 0 if none came, and on top the ms that were left. 0: wait until a key arrives. No echo. Negative: read a line (see `?` below) | `( n -- key rest )`, `( 0 -- c )` or `( -n -- addr )` |

**Machine code**

| Char | Meaning | Effect |
|---|---|---|
| `` ` `` + hex digit **†** | Hex loader | `( addr -- addr' )` |
| `` ` `` + other **†** | Execute machine code | `( addr -- )` |

### Marked characters

- `/` **Truncates toward zero and leaves the remainder.** `7~ 2/` leaves −3 and −1: the quotient (not −4), then the remainder on top with the dividend's sign. Dividing by 0 is unsafe: an unchecked build leaves two cells of no meaning (the stack stays balanced), a checked build stops with `Z`. Dividing by 2 or −2 must be fast (a shift inside the interpreter), but it is still division, with these rules, not a shift right.
- `{` `}` **Share the return stack with blocks.** Inside a block, the top entry is the block's start, so keep them paired unless you mean a trick.
- `a`–`z` **Start undefined.** Store before you read.
- `_` **Signed, and it does not negate.** A positive count allocates, a negative count releases, and `0_` just reads the heap top. One call moves the top by at most 32767 bytes; allocate more with two calls. Negate with `~`. See [Memory, heap and machine code](#memory-heap-and-machine-code).
- `)(` **Takes no flag.** A `(` with nothing between it and the `)` before it is the next block: it runs only when the block before it did not complete (it was skipped, or left with `\`). With a space, `) (`, the `(` is an ordinary block start that takes a flag. See *Else* under [Control flow](#control-flow).
- `\` **Exits the innermost block or word.** At `)` it continues after the block, and a block written directly after it, `)(`, runs: `\` gives up on this block and hands over to the next. At `]` it returns. Outside any block or word, it ends the program.
- `[` **Looks at the next character.** An uppercase letter defines that word; a lowercase letter stores the body's address in that variable; a space pushes the body's address (an anonymous block); a digit 0 to 3 gives the body to that event (see [Events](#events)). Either way it then skips to the matching `]`. Any other character is unsafe, the digits 4 to 9 included (they are kept for machine events): a checked build stops with `W`. Executing `]` jumps to whatever address is on top of the return stack.
- `A`–`Z` **Start undefined.** Calling a word that was never defined is unsafe: a checked build stops with `U`.
- `"` **The address points into the program text.** An unclosed string runs on into memory (a checked build stops with `Q`).
- `$` **Can take more than the address.** `$` is `( addr -- )`, and each `/~` in the string takes two more cells, a row and a column, from the top of the stack as `$` reaches it. So `r c"/~text"$` needs `row col addr` on the stack beforehand. With too few cells that is a data stack underflow (a checked build stops with `s`). The `/a` to `/z` escapes read their variables as the string is printed, not when it was written.
- `?` **Takes a count.** n? (n > 0) waits up to about n ms for a key and returns as soon as one comes. It leaves two values, `( key rest )`: the key, or 0 if none came, and on top of it about how many of the n milliseconds were left, 0 if the time ran out. rest is as approximate as the wait itself, but it is never above n, and it is 0 whenever key is 0. So `1?;` is a quick check for real-time programs, and a loop can wait out the rest of a frame (see *A key ends a wait early* under [Traps](#traps)). Like `/`, which leaves `( q r )`, `n?` is one of the few commands that leave two values. `0?` leaves one, the key: it waits with no limit, so it has no time to give back. `n~?` leaves one too, an address. The timing need only be approximate. `n~?` (a negative count) reads a line of at most n characters with echo (from the keyboard; redirected input is not echoed, see below) and returns its address. Every implementation guarantees:
  - the text ends with CR (13), which is stored;
  - at most n characters are stored before the CR; an implementation may cap n, but at no less than 127;
  - Backspace removes the last character;
  - CR ends the line;
  - the line lasts until the next `n~?`.

  The rest is implementation-defined, so that a platform's own line reader (a monitor's routine, say) can be used, as long as a key held by the break check comes first in the line (see [The break key](#the-break-key)): how Backspace is echoed, what Delete and other control keys do, whether a full line ends by itself, and whether the CR is echoed. `1~?` reads one character confirmed with CR. A key that arrives while no ? is running may be lost on machines without a UART; a one-byte UART keeps only the newest.
- `?` **Ends redirected input with 0.** Where a build can take its input from a file or a pipe (its appendix says which do), `?` reads that input's bytes in place of keys. Every byte is data, 03h too: the break comes only from the keyboard or terminal (see [The break key](#the-break-key)). At the end of the input, and on every read after it, `0?` and `n?` give 0 at once (`n?`'s rest too), and `n~?` gives 0 in place of an address. `n?` doesn't wait for redirected input: it gives the next byte at once, and its rest is always 0, so a loop that waits out the rest of a frame never spins on redirected input. `n~?` doesn't echo redirected input, so a line filter's output holds only what it prints. A last line with no CR is still a line: `n~?` gives it, ended with CR as usual, and gives 0 on the next call. Neither 0 can come from a key or a line, so a filter's loop stops on it: `0?:('0?:);` copies its input to its output. A 00h byte in the input is the end of it: every read after it gives 0 too. A program can't tell redirected input from keys, and doesn't need to.
- `` ` `` **Two jobs, chosen by the next character.** A hex digit (`0`–`9`, `A`–`F` or `a`–`f`) loads bytes; anything else executes. Words `A`–`F` and variables `a`–`f` right after a grave count as hex, so to execute when one follows, put a space after the grave: `` x@` b@ ``.

Besides digits, three characters look at the text after them: `"`, `[` and `` ` ``. And a false `(`, a false `)` and a true `\` look at the character after the `)` they end at, for an else.

[↑ Back to top](#b8script-spec)

## Control flow

One pair of round brackets gives every structure. The flag before `(` decides whether the block is entered; the flag before `)` decides whether it repeats.

| Char | True | False |
|---|---|---|
| `(` | Push the address after `(` to the return stack, enter | Skip to the matching `)`. If a `(` follows it directly, step past that `(`, push the address after it and enter: the else runs |
| `)` | Jump to the address on top of the return stack, keep it | Pop it, continue. While a `(` follows directly, step past it and skip that block: the block completed, so the rest are not run |
| `\` | Skip to the next `)` or `]` at this level: `)` pops the block start, and if a `(` follows directly, steps past it, pushes the address after it and enters, as a false `(` does; `]` returns. With no closer, the program ends | Nothing |

The usual forms (if, if-else, loops, the case ladder) are under [Control flow](idioms.md#control-flow) in idioms.md.

**Else.** A `(` written directly after a `)`, with nothing between them, is an else: `flag( then 0)( else 0)`. It takes no flag. What it does depends only on the way the program reached the `)(`; nothing is stored anywhere. The rule is one line:

**A block that completes skips the rest; a block that doesn't complete (a false flag or `\`) hands over to the next.**

- A block **completes** at a false `)`: it pops its start, finds the `(` after it, and skips that block and every block written directly after it.
- A block **doesn't complete** when its `(` is false, or when a true `\` leaves it at its `)`. Either way the IP ends up just after the `)`, and a `(` there is entered, as a true `(` enters one (the `(` is stepped past and the address after it pushed). A false `(` has nothing to pop; `\` pops its block's start first.
- A true `)` jumps back as always and never looks past itself.
- `\` that finds `]` returns, and never looks past it.
- The space matters, as in `12 34` and `1234`: in `) (` the `(` is an ordinary block start and takes a flag.

What follows from that:

- **If-else.** In `flag( then 0)( else 0)`, then completes and skips else; a false flag hands over to else.
- **`\` in a then-part runs the else.** `1( "x"$ 1\ "no"$ 0)( "E"$ 0)` prints xE: `\` gives up on the branch, and the next block takes over, as if the flag had been false all along.
- **Chains.** In `A( a 0)( b 0)( c 0)`, a block that doesn't complete hands over along the chain, and the first one that completes ends it. Every block after the first takes its flag from `\`: `v :1=( ; one 0)( :2-\ ; two 0)( ; other 0)` runs one, two or other.
- **A loop with an else.** In `n@( body n@)( none 0)`, none runs when the body never ran, or when a `\` left the loop. A loop that runs to its end finishes at a false `)`, which completes it and passes over the else.
- **The else is a block like any other.** It holds its start on the return stack while it runs: a true `)` at its end jumps back to its start, a false one completes it (and passes over any block written directly after it), and `\` hands over to the next.
- **Only `)` makes an else.** `[` never looks past its `]`, so a `(` after `]` is an ordinary block start.

**Definitions.** `[X body]` stores the address after `X` in word X's cell, then skips to the matching `]`. `X` pushes the address after the letter onto the return stack and jumps to the body; executing `]` pops an address and jumps to it. A definition must run before its word is called, and running it again redefines the word. Recursion works.

`[x body]` does the same, but stores the address in variable x. `[ body]` pushes the address instead. `[0 body]` to `[3 body]` give it to an event, and `[0]` to `[3]`, with nothing in them, clear it: see [Events](#events). Either address can be run by pushing it onto the return stack and executing `]`, as the eval word `[X{]` does: `x@X` (see [Words and code as data](idioms.md#words-and-code-as-data) in idioms.md).

### How skipping works

Four things skip text without running it: a false `(`, a `[` (after reading the character that follows it), a true `\`, and an else that is passed over (after a block completes: see *Else* above). All four use the same routine, the **skipper**; an else is skipped from just after its `(`, exactly as a false `(` skips. It reads forward from where it was called and stops at the first closer that belongs to the level it started at. It does not run anything, and it looks at only five characters: `(` `[` `)` `]` `"`.

1. Start with a depth of 0.
2. Read the next character.
3. If it is `"`, step over the whole string: read on to the closing `"`, stepping over `/` and the character after it each time. Go to 2.
4. If it is `(` or `[`, add 1 to the depth. Go to 2.
5. If it is `)` or `]`:
   - at depth 0, this is the closer: stop, just after it;
   - otherwise subtract 1 from the depth and go to 2.
6. If it is NUL, the text has run out: stop (see below).
7. Anything else is passed over. Go to 2.

What the caller does with the closer:

| Called by | Closer found at depth 0 | Then |
|---|---|---|
| False `(` | `)` | Carry on after it. If a `(` follows directly, step past it, push the address after it and enter: the else |
| `[` | `]` | Carry on after it (the body has been passed over, its address stored or pushed). It does not look for an else |
| True `\` | `)` | Pop the block start, carry on after it: the block is left without completing. If a `(` follows directly, step past it, push the address after it and enter, as a false `(` does: the next block runs |
| True `\` | `]` | Return: pop an address and jump to it |
| A passed-over else (after a false `)`) | `)` | Carry on after it. If another `(` follows directly, step past it and skip that block too |
| False `(`, `[` or a passed-over else | the other kind, or NUL | Unsafe: a checked build stops with `N` (for an else, at its `(`) |
| True `\` | NUL | The program ends (this is how `1\` halts at the top level) |

Two consequences are worth remembering:

- **The two kinds are counted together.** For the skipper `(` and `[` are both "open", and `)` and `]` both "close". It never checks that they pair up by kind; that is the programmer's job (see the next paragraph).
- **Only brackets and quotes matter.** Numbers, letters, other punctuation, and the digits read by the hex loader are passed over, and a hex load never contains a bracket or quote, so the skipper can never be misled by them. Brackets inside strings never count, which is why `"("` and `")"` are safe in skipped code. A `/` just before the closing quote escapes it, so the string goes on: write `//` to end a string with a slash.

Pseudocode for the skipper, its traps and two worked examples are under [The skipper, step by step](implementing.md#the-skipper-step-by-step) in implementing.md.

**Brackets must balance.** Any text that may be skipped must balance by the skipper's count, and each opener must close with its own kind: `(` with `)`, `[` with `]`. Mixed kinds are unsafe. They balance for the skipper but run differently, and nothing useful comes of it. A checked build stops with `N` when a skip from `(` or `[` reaches NUL or reaches a closer of the wrong kind at its own level; an else that is passed over counts as a skip from its own `(`. A `\` that finds no closer still ends the program, as `1\` does.

**A skip may be remembered.** Text that is run or skipped doesn't change, so an implementation may remember where a skip from each place ended, and the next time skip there at once (the base and fast builds of the interpreters here do: see [The skip cache](implementing.md#the-skip-cache)). A program that changes text that is run or skipped later may then be skipped by the old text: that is unsafe. Text that is never run or skipped again may be changed. So a string at the top level, run once, can serve as a buffer: once its `"` has run, the program may store into the bytes between its quotes.

The digit after `[` is passed over like any other character: an event's definition is skipped as a word's is.

**The return stack is exposed.** It holds plain 16-bit addresses and values. `{` and `}` need not be balanced: `)` and `]` act on whatever is on top. That makes goto, eval and tail calls possible (see [Words and code as data](idioms.md#words-and-code-as-data) in idioms.md).

[↑ Back to top](#b8script-spec)

## Memory, heap and machine code

**Variables.** `a`–`z` are one cell each: `5x!` stores, `x@` fetches. Their starting values are undefined.

**Heap.** `_` moves the heap top by a signed count and pushes the old top. The heap starts just past the program text. `n_` allocates n bytes and leaves the block's address; `0_` reads the heap top; a negative count releases. One call moves the top by at most 32767 bytes. Growing the heap past its limit, or releasing it below the program's end, is a heap collision: unsafe, and a checked build stops with `H`. The limit is implementation-defined (see the appendices in [implementing.md](implementing.md)), and a program can read it. Memory past the program and its system cells (below) holds anything at the start of a run, as variables do: a program clears what it reads.

**The heap limit is in the first heap cell.** At the start of every run (a run from a prompt or an editor too), the interpreter writes the heap limit in the cell at the heap top, without moving the top, so `0_@` reads it. The limit is the first address the heap may not reach. Read it before the first allocation, which may overwrite it: a kit that allocates as it loads (the Stack kit) comes after. To keep it, allocate the cell first: `2_` pushes its address, so `2_@` reads the limit and nothing overwrites it. The memory left is the limit minus `0_`, in bytes; it can pass 32767, so compare it unsigned. Marking and releasing are under [Memory and data](idioms.md#memory-and-data-layout) in idioms.md.

**The version-and-flags cell is the second heap cell.** It is written at the same time as the limit, beside it, so `0_2+@` reads it, and the heap top doesn't move. `4_` keeps both cells, as `2_` keeps the limit. It says which version of this spec the build follows and what the build is:

| Bits | Field | Values |
|---|---|---|
| 8–15 | Version | A count from 0: see [Versions](#versions) |
| 4–7 | CPU | 1 Z80, 2 8080, 3 6502, 4 6809, 5 x86, 6 the C interpreter on any host. 0 in the reference interpreter and the web player, which run on no CPU of their own. Fh means the ID is a cell of its own, the third heap cell (`0_4+@`), a third system cell, written only then (`6_` keeps all three). No build uses Fh yet |
| 1–3 | Sub ID | Its meaning is per CPU. Z80 and 8080: 0 generic, 1 CP/M. x86: 0 generic, 1 Windows. The others: 0 |
| 0 | Checked | 1 in a checked build, 0 in an unchecked one |

Reading the fields is under [Memory and data](idioms.md#memory-and-data-layout) in idioms.md. Only a program that reads the third cell needs to keep it; for every other program `4_` is enough. A program that needs a CPU, an environment or a checked build tests for it here; a program that needs a version tests that the version is at least the one it needs, never that it is equal.

**A program and its system cells fit below the heap limit.** The program text, its NUL and the two system cells must all lie below the limit (three cells in a build whose CPU field is Fh). A loader that checks a program's size refuses one that doesn't leave that room.

**The grave (`` ` ``)** does two jobs, chosen by the next character.

| Next character | Action | Effect |
|---|---|---|
| `0`–`9`, `A`–`F` or `a`–`f` | **Hex loader.** Reads digit pairs (mixed case freely) until any other character and stores them as bytes from addr. Then it writes the platform's RET byte and leaves the address of that RET. An odd last digit is consumed and dropped: `41A` stores 41h, and the A never runs as a word call. On a platform that cannot run machine code, this is still the way to put binary data, zero bytes included, into a program: strings hold text, the hex loader holds everything else | `( addr -- addr' )` |
| Anything else | **Execute.** Calls the machine code at addr as a subroutine. Consumes nothing after the grave | `( addr -- )` |

A load leaves the address of its RET, so the next load overwrites it. A load never contains `(`, `)`, `[`, `]` or `"`, so skips pass over it safely.

**The hex loader and machine code are never checked.** The grave is how a program extends itself, including patching the OS or the interpreter, so a checked build does not range-check the loader's stores or what the code does. Making machine code behave is entirely the programmer's job.

**Machine-code contract.** Every platform defines, in its appendix in [implementing.md](implementing.md): how the code is entered and returns, the RET byte the loader writes, how the code reaches the data stack, which registers and memory it must keep, and any interpreter routines it may call.

[↑ Back to top](#b8script-spec)

## Errors and checked builds

B8Script comes in two kinds of build. An **unchecked** build checks nothing, for the smallest size and best speed on tiny machines; the programmer is responsible for correct code. A **checked** build is for writing and testing programs: it catches the mistakes below and reports them. A correct program runs the same on both.

| Category | Includes |
|---|---|
| Required | Everything in this spec, for programs that stay inside it |
| Implementation-defined | Stack sizes beyond the 64 data cells and 64 return-stack entries every build has, heap start and limit, memory layout, starting values of variables and words, how often the break key is polled, the `n~?` details listed under `?`, system addresses, the machine-code contract, and which environments a build offers |
| Unsafe (anything may happen in an unchecked build) | Data or return stack underflow or overflow, heap collision, stores outside the program's space, changing program text that is run or skipped later, calling an undefined word, unclosed strings, printing an address with no closing quote, `[` not followed by a letter, a space or a digit 0 to 3, reserved bytes outside strings, dividing by zero, unbalanced or mismatched brackets, and anything machine code does |

### What a checked build adds

**At startup:**
- Every word cell points at an internal stop, so calling an undefined word reports `U`.
- Every variable is set to 0.
- Both stacks start empty.

**It stops with an error on:** every item in the Unsafe row above except machine code, using the codes below.

**It never checks:** the hex loader and machine code, reads with `@` and `,` (reading anywhere is harmless on these machines, and programs read ROM and I/O), arithmetic overflow (cells are untyped, so neither signed nor unsigned overflow can be flagged without breaking address arithmetic and the wraps programs rely on), and deliberately unbalanced `{` `}`.

**What it costs:** a bigger, slower interpreter. Stack overruns are tested once per character, so they are caught up to one character late, and the place reported can be one character past the cause. A block end that underflows a stack and then passes over an else (`)(`) may be caught only after the else, as that same character's work.

### Error codes

| Code | Meaning |
|---|---|
| `S` / `s` | Data stack overflow / underflow |
| `R` / `r` | Return stack overflow / underflow |
| `H` | Heap past its limit, or released below the program's end |
| `O` | Store with `!`, `^` or `.` outside the program's space |
| `U` | Undefined word |
| `Q` | Missing closing quote: an unclosed string, or `$` running into NUL |
| `W` | `[` not followed by a letter, a space or a digit 0 to 3 |
| `X` | Reserved byte (80h–FFh) outside a string |
| `Z` | Divide by zero |
| `N` | Unbalanced or mismatched brackets |
| `B` | Break key |

"The program's space" is implementation-defined. It must include the program text, the heap, and the word and variable cells, up to the heap limit, and exclude the interpreter's code and stacks. Memory above the heap top but below the limit counts as the program's, because programs such as Tiny BASIC keep data there without allocating it.

### The error report

A checked build reports an error in one of two forms. The short form is what every checked build must give at the least; a build with room may give the full form instead. Which form each build gives is in its appendix in [implementing.md](implementing.md).

**The short form:**

```
Z6535
```

- It starts with CR LF, so it never lands in the middle of the program's output.
- Then the code, and the place as a **byte offset**: how far the character that failed is from the first byte of the program text, counted from 0, in unsigned decimal. Nothing else follows.
- A place below the program text is in a line typed at a prompt, or read by `n~?` and then run: it is counted from that line's first byte.
- To turn an offset into a line and column of a program's commented `.TXT`, run `b8sloc.py NAME OFFSET` (in `B8Script-interpreters/testing/`) on its `.B8S`.

**The full form:**

```
Err X @ 4,16
D:3: 1 2 42
R:1
```

- It starts with CR LF too.
- **Line 1:** `Err`, the code, `@`, then the line and column of the character that failed, both counted from 1. A line typed at a prompt or editor, or read by `n~?` and then run, is line 0. Values up to 32767 are guaranteed; a build may print up to 65535.
- **Line 2:** the data stack as it was when the error hit: `D:`, the depth and a colon, then up to the top 8 values, each after a space, bottom to top, so the top is last. More than 8 are shown as `…` and the top 8. For a `Q` from `$` the top is the string's address as `$` got it, not how far it had printed, over whatever cells its `/~` escapes left.
- **Line 3:** `R:` and the return stack's depth, and CR LF.

**In both forms** the place is the same character: for `U` it is the call; for `N` it is the opener where the skip started; for `Q` the opening quote, or the `$` that ran into a NUL; for `W` the character after the `[`. The report goes to the console, or the platform's error channel where it has one, never into a program's redirected output.

**After an error or a break,** the end event `[2` runs if it is set (and a checked build's error first runs the error event `[0` if it is set: see [Events](#events)). Then a one-shot build returns to the OS or monitor. A build with a prompt or editor returns there, with both stacks cleared and words and variables kept.

**No report at a normal end.** A program that ends normally prints nothing extra, so its output can be piped.

[↑ Back to top](#b8script-spec)

## The break key

Every build, checked or not, stops a running program on Ctrl-C (03h).

- The key is polled at the true `)` loop-back and at every word call, and read by `?` while it waits, which catches every endless loop, including [the goto idiom](idioms.md#words-and-code-as-data) (a word call). Endless recursion overflows the return stack anyway. An implementation may poll only every so often, for speed, as long as it polls at least once every 256 of those points.
- A poll that reads a key other than Ctrl-C holds it for the next `?`, and a newer key replaces the held one. A program never sees Ctrl-C.
- Only the keyboard or terminal breaks. When the input is a file or a pipe, its 03h bytes are data, which `?` gives the program like any other byte (see `?` under [Marked characters](#marked-characters)), and the break check never reads that input.
- A checked build reports `B` with the place, which shows where an endless loop was spinning. What an unchecked build prints is implementation-defined.
- A program can take the break key for itself with the break event `[1` (see [Events](#events)). Even then, Ctrl-C pressed twice in quick succession always breaks.

How an interpreter keeps the host's stack safe across a stop is under [Host stacks](implementing.md#host-stacks) in implementing.md.

[↑ Back to top](#b8script-spec)

## Events

An event is a routine the interpreter runs when something happens: an error, the break key, the program ending, or a wait for a key. `[` and a digit gives it its routine, as `[` and a letter defines a word: `[2 "/|"$]` gives the end event a body that shows the cursor. `[2]`, with nothing in it, clears it. Running a definition again replaces the routine.

| Event | Runs when | Gets | When its `]` is reached |
|---|---|---|---|
| `[0` error | A checked build finds an error, other than `B`. Both stacks are cleared, then the place and the code are pushed | `( addr code -- )`: the address of the character that failed, and the error's letter on top | The program ends (running `[2`). To recover, the routine calls back into the program, whose stacks are now clean |
| `[1` break | Ctrl-C, at the break poll or while `?` waits | nothing; it leaves `( -- f )` | f = 0: the program ends (running `[2`). Otherwise it carries on where it was |
| `[2` end | Every ending: the end of the text, `\` at the top level, a stop by Ctrl-C, a stop by an error (after its report). Both stacks are cleared first | nothing | The program ends |
| `[3` idle | Over and over while `0?` waits with no key. Only `0?`: not `n?`, which times real-time games, and not `n~?` | nothing | It goes back to waiting |

`[4` to `[9` are kept for events a machine may add (timers, interrupts); a checked build stops with `W` on them.

**Safe moments.** An event's routine runs between commands, never in the middle of one. The break event comes at the break poll (see [The break key](#the-break-key)) or while `?` waits; a `?` it interrupts runs again from the start, with the same count, when the routine carries on (a line being read starts again, empty). The idle event runs as if `?` had stopped waiting for a moment and then started again.

**Re-entry.** While `[1` or `[3` runs, that same event behaves as if it were unset: a Ctrl-C in the break routine stops the program, and `0?` in the idle routine just waits. The routine is put back when its `]` is reached. `[2` is cleared when it runs, and so is `[1`, so a Ctrl-C during `[2` stops at once. `[0` stays set when it runs, so a program that recovers by calling back into itself is still covered for the next error; but an error in `[0`'s own text, from its first character to its `]`, doesn't run it again: the error is reported and the program ends.

**The break key with `[1` set:** the interpreter waits a moment (about a quarter of a second) for a second key. A second Ctrl-C stops the program, so a runaway program can always be stopped; any other key is held for the next `?`. Then `[1` runs.

**Unchecked builds** have `[1`, `[2` and `[3`. They accept `[0` but never run it, as they find no errors. On `[4` to `[9` they do what they do on any other character after `[`.

A routine can use the stacks as any code can, but it starts with what was there: `[3` with the count of the `?` it interrupted on top, `[1` with whatever the program had when the key was seen. It must leave them as it found them (and `[1` its flag on top).

[↑ Back to top](#b8script-spec)

## The console

Output is a stream of bytes: `'`, `$` and `#` write to it, and a line ends with CR LF (`13'10'`, or `/;` in a string). Input is raw bytes from `?`. What special keys (arrows, function keys) send is implementation-defined; on an ANSI terminal the arrows send ESC `[` and a letter.

**Control codes.** These act on the cursor rather than print:

| Code | Does |
|---|---|
| CR (0Dh) | Cursor to the start of the line |
| LF (0Ah) | Cursor down one line; on the bottom line the screen scrolls up |
| BS (08h) | Cursor left one place, without erasing |
| BEL (07h) | A beep, or nothing |

What the other control codes do (TAB and ESC among them) is implementation-defined: a machine may show them as glyphs. So is what happens after a character is written in the last column: the cursor may wrap to the next line or stay. Programs that draw to the edge of the screen should place the cursor themselves.

**Screen control** is done with the console escapes of `$`:

| Escape | Does |
|---|---|
| `/{` | Clear the screen and put the cursor at the top left, row 0, column 0 |
| `/}` | Clear from the cursor to the end of its line. The cursor stays where it is |
| `/~` | `( row col -- )` Move the cursor to that row and column, counted from 0, taken from the top of the stack when `$` reaches it |
| `/\|` | Show the cursor |
| `` /` `` | Hide the cursor |

For example, `"/{"$ 2 0"/~Score: /s/}"$` clears the screen, then writes the score at the start of row 2 and clears the rest of that line.

- **Hiding the cursor.** A program that hides the cursor must show it again before it ends, or the cursor stays hidden after it. The end event can do it however the program ends, a break or an error included: `[2 "/|"$]`. A program that doesn't, can't after a break or an error, so an environment that goes back to a prompt or editor should show the cursor again itself.
- **Rows and columns** run from 0 to one less than the screen's height and width. The cursor's place after `/~` with a row or column off the screen is undefined.
- **How a build does it** is up to the build, and its appendix in [implementing.md](implementing.md) says (ANSI sequences, or the machine's own routines: see [Build options](implementing.md#build-options)).
- **Screen size** is implementation-defined and given in the appendix; 80 × 24 is the usual. Programs that assume a size should say so.
- **More than this** (colours, reverse video, scrolling regions) has no escape. A program can still send a terminal's own sequences, with `/[` or `27'`, but they then work only on that kind of terminal. Keep them optional.

Because a program's screen control is in the escapes and not in a terminal's codes, the same program draws the same screen on every console that a build supports.

[↑ Back to top](#b8script-spec)

## Versions

The version is the high byte of the [version-and-flags cell](#memory-heap-and-machine-code), a count from 0:

| Version | Spec |
|---|---|
| 0 | 1.0 |

This spec is version 1.0, and it is frozen.

- Dec 19, 2026: changing program text is unsafe only for text that is run or skipped later, so a string at the top level, run once, may serve as a buffer. This only allows more programs; no interpreter changed, and the version byte stays 0.

**A 1.x only adds.** A later 1.x gives new meanings only to what this spec calls unsafe (a reserved byte, a reserved escape, `[` and a character it doesn't take, an event digit kept for later), so a program written for any earlier 1.x still runs on it. Anything that would change what a correct program does waits for 2.0. A program that needs a later 1.x checks that the version is at least the one it needs: `0_2+@256/; 1<( "Needs 1.1"$ 0)( ... 0)` runs the program in the second block only from version 1 on.

[↑ Back to top](#b8script-spec)

## Traps

<a id="tips-and-gotchas"></a>Behaviour the rules above imply, which surprises people. Advice on writing good B8Script is in [idioms.md](idioms.md) and [style.md](style.md).

- **A negative number is a number and a negate.** `5~` pushes 5 and negates it, one more dispatch than `5`. Two numbers in a row still need a space between them: `5 3~` is 5 and −3, `53~` is −53.
- **`~` is not NOT.** It negates. NOT of a flag is `0=`, NOT of a value `~1-`.
- **`)(` is an else; `) (` is not.** A space or a line break between `)` and `(` makes an ordinary block start, which takes a flag. A program that strips spaces must keep that one.
- **`\` in a then-part runs the else.** `\` leaves the block without completing it, so the block after `)(` runs, as it would for a false flag.
- **`&` and `|` don't short-circuit.** Both sides are always worked out.
- **Variables and words start undefined.** Store before you read; define before you call.
- **`{` and `}` share the return stack with blocks.** Inside a block the top entry is the block's start, and `)` jumps to whatever is on top, so keep them paired inside a block unless you mean a return-stack trick.
- **The stacks are small.** A portable program stays within 64 return-stack entries and 64 data cells, the least every build holds: a word call, a block entered and a value parked with `{` each take an entry, so deep recursion can overflow.
- **`#` prints signed.** An address above 7FFFh prints as a negative number: F000h prints as −4096. A decimal literal wraps, so `61440` and `4096~` are the same address.
- **A slash in a string is an escape.** Write `//` for a slash. A slash before a lowercase letter prints a variable, so `"Again (y/n)? "` prints `y` and then variable n's value: write `"Again (y//n)? "`. A string or comment that ends in a slash must end in `//`, or the slash escapes the closing quote.
- **The variable escape is for plain variables, read when printed.** `/x` prints the cell of variable x at the moment the string is printed, the same as `x@#`. It can't print an expression, a cell of an array or a value on the stack. A string printed later than it is built, or copied elsewhere and printed from there, prints the variable's value at that later time.
- **Several `/~` in one string** each take a row and a column from the top of the stack as `$` reaches them: the first `/~` takes the top pair, the next the pair below.
- **A key ends a wait early.** `n?` returns as soon as a key comes, so a loop timed by a single `n?` runs faster while keys are pressed. For a steady pace, wait again for the rest that `n?` leaves, until it is 0: see *A steady frame* in [the idioms](idioms.md).
- **System addresses live in the appendices.** They are per build (see [implementing.md](implementing.md)), and a program that uses them is tied to that build. Two values are on every build, in the first two heap cells at the start of a run: the heap limit (`0_@`) and the version-and-flags cell (`0_2+@`).
- **A checked run is not proof.** A checked build zeros variables, and an unchecked build does not. A program that reads a variable before storing to it can work on one and fail on the other. Test once on an unchecked build too.

### Don't rely on

These differ between builds or environments, so a portable program must not depend on them:

- the starting values of variables and words (a checked build zeros variables and makes undefined words stop; an unchecked build leaves whatever was in memory);
- the data stack carrying over from one prompt line to the next;
- keys typed while a program runs, other than through the held key;
- how `n~?` echoes and treats keys other than Backspace and CR;
- the result of dividing by 0;
- what happens after the last column, what control codes other than CR, LF, BS and BEL do, the screen's size, where the cursor goes for a row or column off the screen, and what a terminal's own sequences (sent with `/[` or `27'`) do;
- memory layout, the heap limit's value (read it with `0_@`), and either stack holding more than 64 (data cells, or return-stack entries: a word call, a block entered and a value parked with `{` take one each).

[↑ Back to top](#b8script-spec)

## Appendix F: The family

B8Script belongs to a small family of stack languages in which every command is one printable character and the interpreter reads the source text as it runs.

**How B8Script came to be.** B8Script was inspired by VTL (Very Tiny Language), whose single-character variables and commands fit an interpreter into a few hundred bytes. It was designed without knowledge of the languages below; its author learned of them only after B8Script was well developed. So the likenesses are not borrowings. They are a case of form following function: put a language on a small 8-bit machine, read its source one character at a time, and the same answers keep turning up (single-letter names, a stack, brackets that the interpreter skips over), because the constraints point to them. Good ideas tend to converge.

Appendices A to E, one per CPU, and G, for C, are in [implementing.md](implementing.md).

Most of B8Script's core ideas had appeared in earlier members. This appendix sets out where B8Script differs from them, for better and for worse. It was written from each language's published documentation in December 2026; implementations of the older languages vary, and later versions may have changed.

| Language | Year | By | Built for |
|---|---|---|---|
| Mouse | 1979 | Peter Grogono | Microcomputers. Described in BYTE, then in a 1983 book with interpreters in Z80 assembly and Pascal |
| FALSE | 1993 | Wouter van Oortmerssen | The Amiga. A 1024-byte compiler in 68000 assembly; an esoteric language |
| Txtzyme | 2010 | Ward Cunningham | Driving a microcontroller's I/O from a serial line |
| SIMPL | 2013 | Ken Boak | Arduino and other microcontrollers. Txtzyme plus user words A–Z |
| STABLE | 2016 | Sandor Schneider | A minimal virtual machine in C |
| MINT | 2021 | Ken Boak, John Hardy, Craig Jones | Small Z80 systems (TEC-1, RC2014). About 2K |

Forth is the family's common ancestor in spirit: postfix order, a data stack and a return stack. It is a much larger system and isn't compared here.

### What the family shares

- One character per command, with digits for decimal numbers.
- Single-letter names: most members have 26 variables, and most add 26 words or macros in the other case.
- The source text is the program. Members that interpret it (Mouse, Txtzyme, SIMPL, STABLE, MINT, B8Script) skip false branches by reading forward through the text.
- Integers only, as standard.

### Where B8Script improves on the family

| Area | B8Script | The family |
|---|---|---|
| A specification | One spec, with required, implementation-defined and unsafe behaviour separated, for Z80, 8080, 6502, 6809 and x86 builds that must print the same results | Mouse's book came closest. The others are defined by one implementation and its README |
| Error checking | Checked builds stop with a code, the line and column, and both stacks | Mouse and STABLE have a trace. The others document no checks |
| The break key | Every build stops on Ctrl-C, polled at loops and calls | Not specified in most members |
| Events | Routines a program gives to four events: an error, the break key, the program ending and the wait for a key, each with `[` and a digit | As far as the members' published documentation shows, none has them: MINT's README documents no interrupt, error, break, idle or startup hooks |
| Error recovery | In a checked build, the error event gets the place and the code with both stacks cleared, and can carry on by calling back into the program | As far as the members' documentation shows, an error stops the program, where any check exists |
| Clean exits | The end event runs on every ending, a break or an error included, so a program can always show the cursor again or tidy the screen | As far as the members' documentation shows, nothing runs when a program stops |
| The console | Escapes for clear, clear to end of line, cursor on and off and cursor placement; variables printed inside strings; timed key waits; a line reader | Text out and one key in, with screen control left to terminal codes |
| Control flow | One bracket pair gives if, else, do-while and while, with a flag tested at each end, and `\` leaves early. The else, `)(`, costs no character and no state: it is the same brackets written together | Mouse loops with `( )` and leaves with `^`; STABLE has separate `( )` for if and `[ ]` for while; FALSE uses lambdas with `?` and `#` |
| Arithmetic | Full 16-bit multiply, and divide that leaves the remainder too | MINT multiplies 8 by 8 bits and divides 16 by 8. FALSE divides without a remainder |
| The return stack | Open to programs with `{` and `}`, so eval, goto and tail calls are idioms | Hidden in Mouse, FALSE and STABLE |
| Strings | A string is an address that can be stored, passed and printed later | Mouse, FALSE and STABLE print a string where it stands |
| Binary data | The hex loader stores any bytes, zeros included, and can run them | MINT and FALSE can run machine code; few members can hold binary data in a program |
| Speed | Three build tiers per CPU, a skip cache and measured benchmarks | Rarely measured or documented |

### Where B8Script lacks

| Area | B8Script | Who has it |
|---|---|---|
| Hex | No hex literals and no hex printing; both are idioms | MINT (`#1F3A`, and hex printing) |
| Character literals | Write the code (`65`) | Mouse and FALSE (`'A`) |
| Counted loops | Keep the count yourself | MINT (`n( )`, with the loop index available) |
| Arrays | Built by hand on the heap | MINT has array literals, indexing and a size |
| Shifts | `:+` and `/` by a power of two | MINT has shift left and right |
| I/O ports | Machine code only | MINT reads and writes ports directly |
| Bitwise XOR | None: XOR is the word `[X{:}%{:}%&{\|}-]`, or, where the bits are known, a cheaper add or subtract (see *Bits, bytes and hex* in [idioms.md](idioms.md#bits-bytes-and-hex)) | MINT (`^`) |
| Bitwise NOT | None: `~` negates. NOT of a value is `~1-`, of a flag `0=` (see *NOT and negate* in [idioms.md](idioms.md#arithmetic-comparisons-and-flags)) | FALSE (`~`) |
| Negative literals | None: a negative number is a number and a negate, `5~`, one more dispatch when it runs | Forth, outside the family (`-5`) |
| Stack shuffles | Dup, drop and swap; over and rot go through the return stack | FALSE has rot and pick; STABLE and MINT have over |
| Parameters and locals | None: words share the 26 variables, and clobbering is the programmer's to avoid | Mouse passes parameters to macros |
| Code as values | Anonymous blocks exist, but control flow doesn't use them | FALSE builds all its control flow on lambdas |
| Leaving a word from inside a block | `\` leaves only the innermost block; see *Exit the caller from inside blocks* in [idioms.md](idioms.md#words-and-code-as-data) | Not checked for the other members |
| System values | The heap-limit cell and the version-and-flags cell, read with `0_@` and `0_2+@` at the start of a run (the heap top and the remainder come from `0_` and `/` themselves) | MINT has more system variables: the carry, the heap pointer, loop indexes, the remainder and the stack depth |
| Floating point | None | STABLE, as an option |
| Storage | None of its own; machine code or the OS | STABLE saves blocks to a file |
| Names | 26 words and 26 variables | The same limit across the family. Only Forth, outside it, has open-ended names |

B8Script's gains are mostly in its definition and its implementations: one spec across CPUs, checked builds, the console and the measured speed. Its gaps are mostly conveniences that other members spend characters on, and the one-character rule leaves B8Script no characters to spend: every printable character already has a job. (The else is the exception that proves it: it got no character of its own, only a meaning for two brackets written together, `)(`, which MINT spends a character on.)

[↑ Back to top](#b8script-spec)

## Moved from this spec

<a id="idioms"></a><a id="examples"></a><a id="implementing-b8script"></a><a id="fixed-requirements"></a><a id="techniques"></a><a id="speed"></a><a id="build-options"></a><a id="environments"></a><a id="the-line-editor-suggested-standard"></a><a id="programs"></a><a id="appendix-a-z80"></a><a id="appendix-b-8080"></a><a id="appendix-c-6502"></a><a id="appendix-d-6809"></a><a id="appendix-e-windows-32-bit-x86"></a>These sections were once part of this spec. Links to them land here; this is where they went.

| Section | Now in |
|---|---|
| Idioms, and the advice from Tips and gotchas | [idioms.md](idioms.md) |
| Examples | [Short programs](../programs/README.md#short-programs) in the programs README |
| Implementing B8Script: fixed requirements, techniques, build options | [implementing.md](implementing.md) |
| Speed: the tiers | [Speed tiers](implementing.md#speed-tiers) in implementing.md |
| Speed: the measurements | [benchmarks.md](benchmarks.md) |
| Environments, and the line editor's suggested standard | [Environments](implementing.md#environments) in implementing.md |
| Programs: Conway's Life and Star Trek | [Two games to read](../games/README.md#two-games-to-read) in the games README |
| Appendices A to E and G: Z80, 8080, 6502, 6809, Windows, C | [implementing.md](implementing.md#appendix-a-z80) |

[↑ Back to top](#b8script-spec)
