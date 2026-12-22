# Implementing B8Script

Dec 22, 2026 · @ROB8S

This is a how-to for writing a B8Script interpreter. The [spec](b8script.md) says what a program sees; this document says how to build something that gives it. It goes in the order you would build one: what an interpreter needs, how a program flows through it, the skipper, a plain interpreter, the requirements of each command, then the tricks the existing interpreters use for size and speed, the builds and environments around them, and an appendix per CPU and one for the portable C interpreter. The speed measurements are in [benchmarks.md](benchmarks.md).

The spec is the only description of the language. This document doesn't restate what a character means: each command's entry links to the spec for that, and says what an implementation must do to get it right. None of the tricks are required: an implementation may get there any way it likes.

The pseudocode follows the C interpreter, `B8Script-interpreters/c/src/b8s.c` ([Appendix G](#appendix-g-c)), the plainest real one.

**Contents**

- [What an interpreter needs](#what-an-interpreter-needs)
  - [The parts](#the-parts) · [Fixed requirements](#fixed-requirements) · [What a build chooses](#what-a-build-chooses)
- [How a program flows](#how-a-program-flows)
  - [Loading](#loading) · [Start-up](#start-up) · [The main loop](#the-main-loop) · [Word calls and returns](#word-calls-and-returns) · [Blocks and the else](#blocks-and-the-else) · [When the skipper runs](#when-the-skipper-runs) · [Events](#events-in-the-flow) · [The end](#the-end)
- [The skipper, step by step](#the-skipper-step-by-step)
  - [What it must do](#what-it-must-do) · [Its callers](#its-callers) · [Two traces](#two-traces) · [Traps](#traps) · [The skip cache](#the-skip-cache)
- [Building it plainly](#building-it-plainly)
  - [Notation](#notation) · [The loop](#the-loop) · [Stack checks](#stack-checks) · [The break poll](#the-break-poll) · [Events](#events) · [Endings and errors](#endings-and-errors)
- [The commands](#the-commands)
  - [Text, numbers and letters](#text-numbers-and-letters) · [Arithmetic and logic](#arithmetic-and-logic) · [Stack](#stack) · [Storage](#storage) · [Flow control](#flow-control) · [Console](#console) · [Machine code](#machine-code)
- [Tricks for size and speed](#tricks-for-size-and-speed)
  - [The inner loop](#the-inner-loop) · [Dispatch tables](#dispatch-tables) · [Handlers](#handlers) · [The escapes](#the-escapes) · [Checked builds, cheaply](#checked-builds-cheaply) · [Small speed-ups](#small-speed-ups) · [Host stacks](#host-stacks) · [Speed tiers](#speed-tiers)
- [Builds and environments](#builds-and-environments)
  - [Build options](#build-options) · [Checked builds](#checked-builds) · [Environments](#environments) · [Program storage](#program-storage) · [B8S Lite](#b8s-lite)
- [Appendix A: Z80](#appendix-a-z80)
- [Appendix B: 8080](#appendix-b-8080)
- [Appendix C: 6502](#appendix-c-6502)
- [Appendix D: 6809](#appendix-d-6809)
- [Appendix E: Windows (32-bit x86)](#appendix-e-windows-32-bit-x86)
- [Appendix G: C](#appendix-g-c)

## What an interpreter needs

### The parts

An interpreter is a loop that reads one character at a time from memory and acts on it, with a little state around it. This is all of it:

| Part | What it is | Fixed, or the build's choice |
|---|---|---|
| Memory | 64 KB, byte-addressed. Cells are 16 bits, little-endian, unaligned | Fixed. Where each part sits is the build's |
| The program text | Loaded into memory and run in place, ending in a NUL. The end of a loaded file counts as NUL, so the loader writes one after it. Every address a program sees (a string from `"`, a word's body, a block start, a return address) points into this text | Fixed |
| The IP | The address of the next character to read. It is an ordinary memory address | Fixed. A register or a variable |
| The data stack | Operands and results: at least 64 cells | 64 is fixed; more is the build's |
| The return stack | Return addresses, block starts and values parked with `{`, one entry each: at least 64 entries. They are plain 16-bit values, since a program reads and writes them with `{` and `}` | 64 is fixed; more is the build's |
| The letter page | 26 word cells (`A`–`Z`) and 26 variable cells (`a`–`z`). They must lie in the program's space, since a program stores into them | Where they are is the build's. The builds here put A–Z at +00h and a–z at +40h of one page, with the interpreter's own cells in the gaps |
| The event cells | Four cells, one each for `[0` to `[3`, holding a body's address or nothing | Fixed in number. Where they are is the build's |
| The heap pointer | The heap top. It starts just after the program's NUL and moves with `_` | Fixed |
| The heap limit | The first address the heap may not reach | The build's |
| The system cells | Two cells written at the heap top at the start of every run: the heap limit, then the version-and-flags cell | Fixed |
| The held key | One byte: a key that the break poll read and that wasn't Ctrl-C, kept for the next `?` | Fixed |
| The line buffer | Where `n~?` keeps its line: at least 127 characters and the CR. A line lasts until the next `n~?` | 127 is the least; more is the build's |
| The console | A byte stream out, raw keys in, four control codes and five console escapes | Fixed. How the escapes reach the screen is the build's |
| The break-poll count | Counts the poll points, so that the keyboard is looked at only one time in 256 | The build's: it may look every time |
| A checked build's extras | The address of the character being run (the place an error reports), and the program's end (for `H`) | Only in checked builds |
| The skip cache | Where recent skips ended | Optional: see [The skip cache](#the-skip-cache) |

### Fixed requirements

Every interpreter must do all of these. Each links to where this document says how.

- **Characters.** Every character in the spec's [Character reference](b8script.md#character-reference), with exactly the effects given, including the look-ahead of `"`, `[` and `` ` ``. See [The commands](#the-commands).
- **Else.** A `(` directly after `)`, as under *Else* in [Control flow](b8script.md#control-flow): a false `(` that skips to `)(`, and a true `\` that finds `)` (after popping the block start), enter the block after it; a false `)` passes over every block written directly after it; a true `)` never looks ahead. Nothing is stored: the way the IP reached the `)(` decides. See [Blocks and the else](#blocks-and-the-else).
- **Cells.** 16-bit, little-endian in memory, unaligned; arithmetic wraps.
- **Numbers.** Decimal only, wrapping at 16 bits. There is no negative literal: `5~` is a number and a negate. See [`0`–`9`](#0-9).
- **Strings.** The `/` escape is decoded only by `$`; skips step over `/` and the next character, whatever it is. See [`"`](#quote) and [`$`](#dollar).
- **Skipping.** The skipper as described under [How skipping works](b8script.md#how-skipping-works): both bracket kinds counted together, strings stepped over whole. See [The skipper, step by step](#the-skipper-step-by-step).
- **`/`.** Truncates toward zero, remainder on top with the dividend's sign; fast for 2 and −2. See [`/`](#slash).
- **`_`.** Signed count; `0_` reads the top. See [`_`](#underscore).
- **`?`.** The guarantees listed under `?` in the [marked characters](b8script.md#marked-characters), and an `n~?` cap of at least 127. See [`?`](#question).
- **The hex loader.** Mixed case, an odd last digit dropped, the platform's RET byte written, its address left. See [`` ` ``](#grave).
- **The break key.** Ctrl-C stops every build, polled as described under [The break key](b8script.md#the-break-key). See [The break poll](#the-break-poll).
- **Events.** `[0` to `[3` as under [Events](b8script.md#events) in the spec. See [Events](#events).
- **Reserved bytes.** Ignored by unchecked builds, `X` in checked builds.
- **The console.** The control codes CR, LF, BS and BEL, and the five console escapes, in every environment (see [The console](b8script.md#the-console)). An appendix says how its build does the escapes, and gives the screen size.
- **The system cells.** The heap limit and the version-and-flags cell, written at the heap top at the start of every run. See [Start-up](#start-up).
- **Checked builds.** The startup state, the error codes, the report (the short form at least) and the behaviour after an error, as in [Errors and checked builds](b8script.md#errors-and-checked-builds). See [Checked builds](#checked-builds).
- **Stacks.** A data stack of at least 64 cells and a return stack of at least 64 entries. More is allowed; a program can't count on it.
- **An appendix.** Each implementation documents its memory map, stack sizes, heap limit, machine-code contract, RET byte, system addresses (in hex, unsigned and signed decimal) and build options; and also which form of error report it gives, how it does the console escapes, its screen size, and whether its input can be redirected.

### What a build chooses

The spec leaves these to the build (its *Implementation-defined* row, under [Errors and checked builds](b8script.md#errors-and-checked-builds)):

- stack sizes beyond 64 data cells and 64 return-stack entries;
- the memory layout, the heap's start and its limit, and the system addresses;
- the starting values of variables and words in an unchecked build;
- how often the break key is polled, as long as it is at least once every 256 poll points;
- the details of `n~?` that the spec leaves open (how Backspace is echoed, what other control keys do, whether a full line ends by itself, whether the CR is echoed);
- the machine-code contract;
- which environments a build offers;
- the error report's form (the short form at least), how the console escapes reach the screen, and the screen size.

[↑ Back to top](#implementing-b8script)

## How a program flows

### Loading

The text must sit in memory, ending in NUL, before it runs; the heap starts after the NUL. How it gets there is up to the build: a runner loads a file named on the command line, a ROM build expects a monitor or loader to place it, and an editor build keeps it in its edit buffer. See [Environments](#environments) and [Program storage](#program-storage).

The program, its NUL and the two system cells must fit below the heap limit, so a loader that checks a program's size leaves 4 bytes for the cells: the C core's `b8s_load` refuses a longer text, and the Windows builds refuse a longer file as if there were none. The CP/M loaders (the runners' and the editors') read a record at a time; once a record ends in the BDOS's page or above, there is no room left for the NUL and the cells (and an editor's CR LF), and the file loads as no program. A record starts at 00h or 80h in its page, so the test is only that the next record would start below the BDOS's page. The generic editors' ^R paste has no check.

### Start-up

At the start of every run (a run from a prompt or an editor too):

1. The heap pointer is set to the first byte after the NUL.
2. The two system cells are written there, without moving the heap pointer: the heap limit in the first, and the [version-and-flags cell](b8script.md#memory-heap-and-machine-code) in the second. The second is a constant of the build, `VFLAGS` in each assembly source: the version in its high byte, then the CPU in bits 4–7, the sub ID in bits 1–3, and bit 0 set in a checked build. Under CP/M the limit is the BDOS page, read from 0007h.
3. The four event cells are cleared: a run starts with no event set. An editor clears them before every run it starts.
4. The skip cache, if there is one, is emptied.
5. A checked build points every word cell at an internal stop (so calling an undefined word reports `U`), sets every variable to 0, and starts both stacks empty.
6. The IP is set to the program's first byte.

```text
start():
    heap = progend                       -- the first byte after the NUL
    wr(heap, HEAPLIM)                    -- the first system cell
    wr(heap + 2, VFLAGS)                 -- the second
    clear the four event cells
    empty the skip cache
    if checked: every word cell -> the U stop; every variable = 0; both stacks empty
    ip = PROG
```

### The main loop

The loop does three things, over and over: fetch the character at the IP and step the IP past it, dispatch on the character, and run its command. A command may move the IP (a call, a block, a skip, a string) or leave it where the fetch put it.

```text
   ┌──────────────────────────────────────────────────────┐
   ▼                                                      │
 fetch c = m[ip], ip = ip + 1 ──▶ dispatch on c ──▶ run its command
                                       │
                                       └── NUL ──▶ the end
```

Most commands are one fetch. A number reads all its digits in its one step, and a few commands read on past themselves: `"` steps over its string, `[` reads the next character, `` ` `` reads hex digits, and a skip reads on to its closer. Control characters, space and DEL do nothing, and so, in an unchecked build, do the reserved bytes 80h–FFh.

A trace of `3:( :# 1- :)`, which prints 321. L is the address just after the `(`:

| Character | What it does | Data stack | Return stack |
|---|---|---|---|
| `3` | Pushes 3 | 3 | |
| `:` | Dup | 3 3 | |
| `(` | Pops 3: true. Pushes L and enters | 3 | L |
| `:` `#` | Prints 3 | 3 | L |
| `1` `-` | 3 − 1 | 2 | L |
| `:` | Dup | 2 2 | L |
| `)` | Pops 2: true. Jumps to L, keeping it | 2 | L |
| … | Prints 2, then 1 | 0 0 | L |
| `)` | Pops 0: false. Pops L and carries on after the `)` | 0 | |
| NUL | The end | | |

### Word calls and returns

`[D :+]` stores the address just after the `D` in word D's cell, then skips to the matching `]`. A call `D` pushes the address just after the letter onto the return stack and sets the IP to the cell's value. `]` pops an address and jumps to it. That is all: `]` doesn't know whether it ends a word, an event's body or an eval, so `x@{]` runs whatever address x holds.

A trace of `[D :+] 5D#`, which prints 10. B is D's body, the address just after the `D` of `[D`, and K is the address just after the call `D`:

| Character | What it does | Data stack | Return stack |
|---|---|---|---|
| `[` | Reads `D`: stores B in D's cell, skips past `]` | | |
| `5` | Pushes 5 | 5 | |
| `D` | Pushes K, jumps to B | 5 | K |
| `:` `+` | 5 + 5 | 10 | K |
| `]` | Pops K, jumps there | 10 | |
| `#` | Prints 10 | | |

A word call is a break poll point (see [The break poll](#the-break-poll)).

### Blocks and the else

A true `(` pushes the address just after itself and enters. A true `)` jumps to the address on top of the return stack and keeps it there; a false `)` pops it and carries on. A false `(` skips to its `)`. The else, `)(`, needs nothing stored: what happens at a `)(` depends only on how the IP got there.

Two runs of `f( "A"$ 0)( "B"$ 0)`:

| f | What happens | Prints |
|---|---|---|
| 1 | `(` is true: it pushes and enters. `"A"$` prints A. `0)` is false: it pops, and the block has completed. A `(` follows directly, so that block is skipped too, from just after its `(` to its `)`. No `(` follows that one: carry on | A |
| 0 | `(` is false: it skips to the `)`. A `(` follows directly: step past it, push the address after it, enter. `"B"$` prints B. `0)` pops; nothing follows | B |

A true `\` leaves its block at the `)` it finds, as a false `(` arrives there: it pops the block start, and enters a `(` that follows directly. At a `]` it returns. With no closer at all, the program ends.

### When the skipper runs

Four things skip text without running it, and all four call the one skipper:

- a false `(`, from just after itself to its `)`;
- a `[`, from just after the character it reads, to its `]`;
- a true `\`, to the next `)` or `]` at its level;
- an else passed over after a block completes, from just after its `(` to its `)`.

See [The skipper, step by step](#the-skipper-step-by-step).

### Events in the flow

An event's body runs between commands, never in the middle of one: at a break poll, when a waiting `?` is abandoned, or at an ending. The interpreter starts a body by pushing return entries and setting the IP to it; the body's `]` then returns to a stub, a NUL byte that the interpreter recognises by its address. See [Events](#events).

### The end

Every ending reaches one routine: the NUL at the end of the text, `\` at the top level, a stop by Ctrl-C, and a checked build's error. In a checked build an error first runs `[0` if it may, or gives the report. Then, if `[2` is set, the routine runs it, with both stacks cleared. When `[2` comes back, or if it wasn't set, a one-shot build returns to the OS or monitor, and a build with a prompt or an editor returns there, with both stacks cleared and words and variables kept. A program that ends normally prints nothing extra. See [Endings and errors](#endings-and-errors).

A build that uses the CPU's own stack for a B8Script stack restores the host's stack pointer on the way out: see [Host stacks](#host-stacks).

[↑ Back to top](#implementing-b8script)

## The skipper, step by step

The spec defines the skipper under [How skipping works](b8script.md#how-skipping-works). It is the trickiest part to get right, and every bracket, every definition and every else depends on it.

### What it must do

The skipper reads forward from where it was called and stops just after the first closer at the level it started at. It runs nothing, and it looks at only five characters, and the NUL:

- `(` and `[` are both "open": one level deeper;
- `)` and `]` are both "close": at depth 0 this is the closer, otherwise one level back up;
- `"` starts a string, which is stepped over whole: read on to the closing `"`, stepping over `/` and the character after it each time;
- NUL means the text has run out.

Everything else is passed over. It gives back which closer it found, or that the text ran out, and leaves the IP just after the closer.

```text
skipstr(p):                          -- p is just after an opening quote
    loop:
        c = m[p]; p = p + 1
        if c == '/':
            c = m[p]; p = p + 1      -- the escaped character, whatever it is,
            if c != NUL: continue    --   but never a NUL
        if c == NUL: return RAN_OUT
        if c == '"': return FOUND    -- p is just after the closing quote

skipscan(p):                         -- p is just after the opener
    depth = 0
    loop:
        c = m[p]; p = p + 1
        if c == '"':
            if skipstr(p) == RAN_OUT: return RAN_OUT
        elif c == '(' or c == '[':
            depth = depth + 1
        elif c == ')' or c == ']':
            if depth == 0: return c  -- p is just after the closer
            depth = depth - 1
        elif c == NUL:
            return RAN_OUT
```

### Its callers

What each caller does with the result is the spec's table under [How skipping works](b8script.md#how-skipping-works). In pseudocode, `skip()` is `skipscan()` behind the [skip cache](#the-skip-cache), where a build has one, and `at` is the address of the character being run:

```text
skipto(closer):                      -- a skip from the opener at `at`, which must end at closer
    c = skip(ip)
    if c == RAN_OUT:
        checked: stop with N, the place `at`
        unchecked: the program ends
    if c != closer:
        checked: stop with N, the place `at`     -- an unchecked build doesn't look

false (:
    skipto(')')
    if m[ip] == '(':                 -- ")(": the else runs
        ip = ip + 1; rpush(ip)

false ):
    rpop()
    skipelse()

skipelse():                          -- the block completed: pass over every else after it
    while m[ip] == '(':
        at = ip; ip = ip + 1         -- an N is reported at this (
        skipto(')')

true \:
    c = skip(ip)
    if c == RAN_OUT: the program ends            -- this is how 1\ halts at the top level
    if c == ')':
        rpop()                       -- leave the block without completing it
        if m[ip] == '(': ip = ip + 1; rpush(ip)
    else:                            -- ']'
        ip = rpop()

[ (after reading the character that follows it, and storing or pushing):
    skipto(']')
```

### Two traces

A false `(` skips from just after itself:

```text
0( "(" [A 1#] 2# ")/"" ) 3#
```

| Text | What the skipper does | Depth |
|---|---|---|
| `"("` | Steps over the string; the `(` inside doesn't count | 0 |
| `[` | Opener | 1 |
| `A 1#` | Passed over | 1 |
| `]` | Closer, not at depth 0 | 0 |
| `2#` | Passed over | 0 |
| `")/""` | Steps over the string; `/"` is an escaped quote, so the string ends at the second `"` | 0 |
| `)` | Closer at depth 0: stop | — |

Then `3#` runs and prints 3. Nothing else printed, and word A was never defined, because a skip runs nothing.

A block that completes passes over two elses:

```text
1( "A"$ 0)( "B"$ 0)( "(C)"$ 0) "D"$
```

| Where | What happens |
|---|---|
| `1(` | True: enters |
| `"A"$` | Prints A |
| `0)` | False: pops the block start. The block completed |
| `(` after it | An else: step past it, skip from there. The skipper passes over `"B"$ 0` and stops after the `)` at depth 0 |
| `(` after that | Another else: skip it too. The `(` and `)` inside the string `"(C)"` don't count |
| ` "D"$` | A space, not a `(`: the passing over stops. Prints D |

It prints AD.

### Traps

- **Strings.** Forget to step over strings, and `"("` in a skipped block throws the count out.
- **The escape before the closing quote.** Don't test "is the character before this quote a `/`": `"a//"` ends at its last quote, because `//` is one escape. Step over `/` and the next character as a pair, as the pseudocode does. A comment is a string, so the same holds for comments.
- **A NUL after `/`.** The escape steps over the next character, but never over a NUL. A checked build must stop there, to report `Q` or `N`. An unchecked build needn't test (an unclosed string is unsafe), and the Z80's doesn't.
- **The character after `[`.** The skipper doesn't look at it: `[A`, `[x`, `[ ` and `[0` are all just an opener. An event's definition is skipped as a word's is.
- **`\` is nothing to the skipper.** Only a running `\` skips; a skipped one is passed over.
- **Hex loads.** A load never holds a bracket or a quote, so its digits are passed over like any other characters.
- **The else is the caller's.** The skipper stops just after the `)` and never looks past it. The caller looks at the very next byte: `)(` is an else, `) (` is not.
- **Where an else's skip starts.** A passed-over else is skipped from just after its `(`, exactly as a false `(` skips, and an `N` from it is reported at that `(`.
- **Running out.** A true `\` with no closer ends the program, which is how `1\` halts at the top level. For every other caller it is `N` in a checked build.
- **The wrong kind.** A checked build tests the kind of the closer only at the skip's own level: a skip from `(` that ends at `]`, or from `[` that ends at `)`, is `N`. Inside, the two kinds are counted together and never matched, as the spec says. `\` takes either closer.
- **The opener for a report.** Keep the address where the skip started, so that `N` reports the opener, not the closer it tripped on.
- **A skip that runs out leaves no trace** in the skip cache (below).

### The skip cache

Nearly every skip has happened before: a loop skips the same false block on every pass, and a word with an if-else is called again and again. So the base and fast builds of every assembly interpreter, and the C interpreter, remember where a skip ended, and the next skip from the same place is one lookup. The spec allows it, under *A skip may be remembered* in [How skipping works](b8script.md#how-skipping-works).

**What an entry holds.** A skip's start (the address just after the opener) and its end (just after the closer), and so which closer it found. The Z80's entries are 4 bytes, the start and the end, and the closer is read back from the byte before the end; the C interpreter's hold the closer too.

**How an entry is found and replaced.** The cache is direct-mapped: the start picks one entry, and a hit needs the whole start to match. On a miss the skipper scans, and the new skip overwrites whatever that entry held; there is no search and no choice of what to throw out.

| Build | Entries | Found by | Where |
|---|---|---|---|
| Z80, 8080, 6502, 6809 and Windows, base and fast | 64, each a start and an end (both 6502 interpreters keep the closer's address in place of the end) | The start's low byte, times 4: its low 6 bits pick the entry | One page of RAM, at the heap limit in most builds (each appendix says); Windows keeps its 512 bytes outside the 64 KB |
| C | 256, each a start, an end and the closer | The start's two bytes XORed together | In the `b8s` struct, outside the 64 KB |

```text
skip(p):                             -- p is just after the opener
    from = p
    e = the entry for from
    if from is in the program text and e.from == from:
        p = e.to; return e.closer   -- a hit
    c = skipscan(p)
    if c != RAN_OUT and from is in the program text:
        e.from = from; e.to = p; e.closer = c
    return c
```

**When it is used, and when it isn't.**

- Every skip goes through it: a false `(`, a `[`, a true `\` and a passed-over else.
- Only skips that start in the program text are kept. Text typed at a prompt, or read by `n~?` and then run, sits in the line buffer, which changes from line to line. The Z80 keeps every skip that starts at or above the program text's page; the C interpreter only those that start inside the program text.
- A skip that runs out is never kept: a program may carry on after `[0` or `[2` and skip from the same place again. The Z80 and the C interpreter write an entry only after a scan succeeds. The 6502 builds write the start into its entry on a miss, before the scan, so they clear it when the scan fails; the 6809 builds clear the key too.
- The closer's kind. In the Z80's checked builds an entry is stored only after the scan has passed the test of the closer's kind, and a start fixes its opener (the byte before it), so a hit needs no test. The C interpreter stores every skip that finds a closer, of either kind, and `skipto()` tests the kind after the lookup, hit or miss, so a wrong-kind skip gives `N` both times.
- The cache is emptied whenever a run starts, since an editor may have changed the text.
- A checked build's `[0` test finds the end of `[0`'s own text by a skip from the body's start: the assembly base and fast builds usually find it in the cache, where the definition's own skip left it.

**Why a program that changes its own text doesn't break it.** The spec makes it unsafe to change text that is run or skipped later (see [How skipping works](b8script.md#how-skipping-works)). So text the cache knows is text that never changes, and an entry stays true. Text that is never run or skipped again may be changed: a string at the top level, run once, can serve as a buffer after its `"` has run, and no skip will start in it again.

**What it gains.** On the Z80 the cache and a faster scan together give up to 1.5 times the speed on programs full of skipped blocks, for about 100 bytes and a page of RAM. In the C interpreter it runs 1.00 to 1.51 times fewer instructions on the benchmark set: most on the games (Reversi 1.51, Robots 1.34), nothing on PI. See [benchmarks.md](benchmarks.md#c).

[↑ Back to top](#implementing-b8script)

## Building it plainly

This section builds the straightforward interpreter: simple and correct, with no tricks. The tricks come [later](#tricks-for-size-and-speed).

### Notation

The pseudocode works on 16-bit values, and all arithmetic on them wraps.

| Name | Means |
|---|---|
| `m[a]` | The byte at address a. Addresses wrap at 64 KB |
| `rd(a)`, `wr(a, v)` | The cell at a: `m[a]` is its low byte, `m[a + 1]` its high byte |
| `ip`, `at` | The IP, and the address of the character being run |
| `push(v)`, `pop()`, `TOS`, `NOS` | The data stack: its top and the cell below |
| `rpush(v)`, `rpop()`, `rtop` | The return stack |
| `signed(v)` | v read as −32768 to 32767 |
| `cell(c)` | The address of letter c's cell |
| `PROG`, `progend` | The program text's first byte, and the first byte after its NUL |
| `need(n)` | In a checked build: stop with `s` unless the data stack holds n cells. Nothing in an unchecked build |
| `rneed()` | In a checked build: stop with `r` if the return stack is empty |

### The loop

```text
run():
    start()
    loop:
        r = step()
        if checked and r == OK:
            if the data stack is past its limit:   r = 'S', the place `at`
            if the return stack is past its limit: r = 'R', the place `at`
        if r != OK: finish(r); if the program is over: return

step():
    at = ip
    c = m[ip]; ip = ip + 1
    switch c:
        ...                          -- one case per command: see The commands
        default:                     -- control characters, space, DEL, 80h–FFh
            if checked and c >= 80h: return 'X'
            return OK
```

The C interpreter's dispatch is a `switch` on the character, which gcc makes into a jump table. The assembly builds sort the character by range and jump through a table (see [The inner loop](#the-inner-loop)).

### Stack checks

A checked build tests underflow in each command, before it uses its operands: `need(2)` before `+`, `rneed()` before `]`. Where a command has an error of its own that depends on an operand (`Z` for `/`, `O` for a store, `H` for `_`), the C interpreter tests it only when the operand is there, so a missing operand gives `s`.

Overflow is tested once per character, after the command, as in the loop above. So a stack needs spare room past its limit for what one command can push before the test sees it: a cell or two on the data stack, and on the return stack an entry, plus the three that starting an event's body pushes. The spec allows the place to be one character late for this. The ways to make the test cheap are under [Checked builds, cheaply](#checked-builds-cheaply).

### The break poll

The break key is polled at every word call and true `)`, the points the spec names. Most builds here poll at a block entered (a true `(`, or an else entered) and at `{` too; each appendix says where its build polls. A build may look at the keyboard only one time in 256 poll points.

```text
poll():
    count = count - 1                -- a byte: it wraps every 256
    if count != 0: return
    k = key()                        -- a key, or 0; never waits
    if k == 03h: seenbreak()
    elif k != 0: held = k            -- a newer key replaces an older one

seenbreak():
    if [1 is not set: stop the program: a break
    wait up to about 250 ms for a second key:
        another Ctrl-C: stop the program: a break
        any other key: held = k
        none: (the Ctrl-C goes)
    start [1's body, coming back to ip
```

The assembly builds see Ctrl-C as a 03h from the keyboard. The C core leaves the key to its host, which calls `b8s_break()` from wherever the key arrives; the core checks for it at every poll point, and still looks at the keyboard one time in 256 for a key to hold ([Appendix G](#appendix-g-c)).

`?` reads the keyboard itself while it waits, so Ctrl-C there goes to `seenbreak()` too, and a `?` it interrupts runs again (see [`?`](#question)). The break check never reads redirected input: when the input is a file or a pipe, the break comes only from the terminal. A checked build reports `B` with the place; what an unchecked build prints is the build's choice (the builds here print nothing).

### Events

Every interpreter here does the [events](b8script.md#events) the same way. Each appendix says where its cells are.

**The cells.** Four 16-bit cells, one per event, in the gaps of the letter page. A body never starts in page zero, so a cell is set when its high byte isn't 0, and clearing it can clear that byte alone.

**`[` and a digit.** The definition code already looks at the character after `[`. A digit 0 to 3 stores the body's address in that event's cell (0 for `[d]`, with nothing in it) and skips to the `]` as any definition does. A checked build stops with `W` on 4 to 9; an unchecked one takes them as `[` and a space. The skipper needs nothing: it never looks at the character after `[`.

**How a body is run.** Three NUL bytes in the image are the stubs: one for break, one for idle, one for error and end. They are consecutive and in one page, and the layout checks see to it. (`b8s-6502.asm` has four, one for each event number: see [Appendix C](#appendix-c-6502). The C interpreter uses three addresses in the unused bottom of its 64 KB.) A body that comes back (`[1`, `[3`) is started with three entries on the return stack:

1. where to carry on;
2. the body, to put back in its cell;
3. a stub, on top.

The body's `]` returns to the stub. The inner loop reads the NUL there and goes to the end routine, as for any NUL, and the end routine tells a stub from the real end by the IP. The break stub puts `[1` back and takes the flag (0 ends the program); the idle stub puts `[3` back. Both then carry on. `[0` and `[2` push only the end stub: they never come back. While `[1` or `[3` runs, its cell is clear, which is all the re-entry rule needs.

```text
callevent(n, resume, stub):          -- [1 or [3
    body = rd(cell of n); wr(cell of n, 0)
    rpush(resume); rpush(body); rpush(stub)
    ip = body

at a NUL, where at == the break or idle stub:
    rneed(); wr(cell of [1 or [3, rpop())      -- put the body back
    if it is the break stub:
        need(1); if pop() == 0: the program ends
    rneed(); ip = rpop()                        -- carry on
```

**Only from the inner loop.** A body starts only where the inner loop would read the next character: at the break poll (the same poll as the break key, one time in 256), at an ending, or after a `?` has been abandoned. When Ctrl-C or the idle event comes while `?` waits, the native routine is left first: the IP goes back onto the `?`, and the count it started with is put back on the stack (saved at the start of `?` where the routine counts in place), so the `?` runs again from the start when the body returns. Nothing is called from inside a native routine.

**The break key.** Ctrl-C with `[1` set waits about 250 ms for a second key. A second Ctrl-C stops the program; any other key is held, and with none the Ctrl-C a poll held goes. Then `[1` runs. The routine that finds the key tells a poll from a `?` by its return address.

**Every ending goes to one routine.** The NUL at the end, `\` at the top, a stop by Ctrl-C, and the end of an error report all reach it. If `[2` is set, it clears `[2` and `[1`, empties both stacks, and runs `[2` with the end stub. When that returns, `[2` is clear, and the program ends.

**`[0`, in checked builds.** The test sits at the head of the error routine: the error is not `B`, `[0` is set, and the place lies outside `[0`'s own text. To find the end of that text, the routine runs the skipper from the body's start (in base and fast builds the skip cache usually has it). If all three hold, it empties both stacks, pushes the place and the letter, and runs `[0` with the end stub. `[0` stays set.

**Two things the events change elsewhere.**

- A program can now carry on after an error. So a skip that fails must leave nothing in the skip cache that could match: the program may skip from the same place again.
- Starting a body pushes three return entries before the next stack check. The guard band below the return stack must take them: a full return stack, plus what a handler pushes, plus those 3, must stay inside it and be caught as `R` at the next check. Where the return stack fills its page (the Z80 and the 8080), the guard is the page's bottom bytes: a checked build reports `R` once fewer than 8 bytes are left. The guard test in `test_events.py` fills the return stack and sets off each event.

**Adding an event.** `[4` to `[9` are for events a machine adds, such as a timer, a frame, a byte on a serial port or a hardware line. A build that adds one:

- takes the next free digit from 4, and gives it a cell like the others, in the letter page's gaps or beside them;
- stops giving `W` on that digit, and stores the body as `[` and a digit does for 0 to 3;
- never runs the body from an interrupt or a native routine. The hardware or the host sets a flag, and the body starts at the next break poll, or when a waiting `?` is abandoned, as `[1` and `[3` do. A body that comes back uses a stub like `[3`'s, which puts its cell back; one that ends the program uses the end stub, like `[0`;
- keeps the re-entry rule: its cell is clear while its body runs;
- says in its appendix the event's digit, when it fires, what its body gets and must leave on the stack, how any setting is given (a timer's period, for example), and whether it comes back.

Its three return entries are covered by the guard band, as for every event.

### Endings and errors

A step gives back OK, an ending (the NUL, `\` with no closer, `[1` leaving 0), a break, or an error's letter. All but OK go to one routine:

```text
finish(r):
    if r is an error's letter:                  -- checked builds only
        if fireerror(r): return                 -- [0 runs; the program goes on
        report r and its place
    elif r is a break:
        checked: report B, the place `at`
    if [2 is set:                               -- every ending
        clear [1 and [2; empty both stacks
        rpush(the end stub); ip = [2's body
        return                                  -- the program goes on, in [2
    the program is over

fireerror(r):
    body = [0's cell
    if body == 0: return no
    end = body
    if skipscan(end) != ']': return no          -- the end of [0's own text
    if body <= the place < end: return no
    empty both stacks; push(the place); push(r)
    rpush(the end stub); ip = body
    return yes
```

When `[0` or `[2` reaches its `]`, it returns to the end stub, whose NUL is an ending like any other, so `[2` runs after `[0`, and after `[2` (now clear) the program is over. What a report holds, and where each error's place is, is under [Checked builds](#checked-builds).

[↑ Back to top](#implementing-b8script)

## The commands

One entry per command, or per family where they share everything. Each gives what an implementation must do: the state it reads and changes, its edge cases, what a checked build stops with, and any speed duty. What the command means is in the spec, linked from each entry. In a checked build, every command that takes cells stops with `s` when they aren't there, and every command that pushes may be caught as `S` or `R` at the end of its character (see [Stack checks](#stack-checks)); the entries don't repeat it.

### Text, numbers and letters

#### NUL

**Spec:** [Execution model](b8script.md#execution-model).

- The end of the program: go to the ending routine (see [Endings and errors](#endings-and-errors)).
- Unless the IP is at an event stub: then a body is returning (see [Events](#events)).

#### Ignored and reserved bytes

**Spec:** [Execution model](b8script.md#execution-model).

- Control characters (01h–1Fh), space and DEL (7Fh) do nothing.
- 80h–FFh do nothing in an unchecked build, and stop a checked build with `X`. Inside a string they are only text, and `$` prints them as they are.

<a id="0-9"></a>
#### `0`–`9`

**Spec:** [Literals](b8script.md#literals).

- Read the digit and every digit after it, then push the value. Leave the IP on the first non-digit.
- The value wraps at 16 bits: multiply by 10 and add, keeping the low 16 bits each time. 40000 gives −25536.
- Read the whole number in one step. A reader that took one digit per dispatch would need state that survives between characters.

```text
case '0'..'9':
    v = c - '0'
    while m[ip] is a digit:
        v = v * 10 + (m[ip] - '0'); ip = ip + 1
    push(v)
```

#### `a`–`z`

**Spec:** [Storage](b8script.md#character-reference), [Memory, heap and machine code](b8script.md#memory-heap-and-machine-code).

- Push the address of that variable's cell.
- The cells start undefined in an unchecked build, and 0 in a checked one.

#### `A`–`Z`

**Spec:** [Flow control](b8script.md#character-reference), *Definitions* under [Control flow](b8script.md#control-flow).

- Push the address just after the letter onto the return stack, and set the IP to the address in the word's cell.
- A break poll point.
- Checked: `U`, with the call letter as the place, for a word never defined. The C interpreter tests the cell for 0 at the call; the assembly builds point every word cell at an internal stop at start-up (see [Default word cells](#checked-builds-cheaply)).

```text
case 'A'..'Z':
    a = rd(cell(c))
    if checked and a is the U stop: stop with U, the place `at`
    rpush(ip); ip = a
    poll()
```

### Arithmetic and logic

#### `+` `-` `*` `&` `|`

**Spec:** [Arithmetic and logic](b8script.md#character-reference).

- Pop b, then replace the top, a, with a op b, in 16 bits. `-` is a − b: the cell below minus the top.
- `*` keeps the low 16 bits of the product, which are the same for signed and unsigned operands.

#### `~`

**Spec:** [Arithmetic and logic](b8script.md#character-reference).

- Replace the top with its two's complement, 0 − n. It is not a bitwise NOT. −32768 stays −32768.

#### `<` `=` `>`

**Spec:** [Arithmetic and logic](b8script.md#character-reference).

- Pop b, then replace a with −1 (FFFFh) if the test holds, else 0.
- `<` and `>` compare signed: 8000h is below 7FFFh.

<a id="slash"></a>
#### `/`

**Spec:** [Arithmetic and logic](b8script.md#character-reference), and `/` under [Marked characters](b8script.md#marked-characters).

- Replace a and b with the quotient and the remainder, the remainder on top.
- The quotient truncates toward zero; the remainder takes the dividend's sign. `7~ 2/` leaves −3 and −1.
- **Speed duty:** dividing by 2 or −2 must be fast, a shift inside the interpreter, with these sign rules still holding (a plain arithmetic shift right rounds −7 to −4, not −3).
- Dividing by 0: an unchecked build leaves two cells of no meaning, with the stack balanced. Checked: `Z`.

```text
case '/':
    if checked and the stack holds 2 cells and TOS == 0: stop with Z
    need(2)
    y = signed(TOS); x = signed(NOS)
    q = (y != 0) ? x / y : 0        -- truncating toward zero
    NOS = q
    TOS = x - q * y                  -- the remainder, with x's sign
```

### Stack

#### `:` `;` `%`

**Spec:** [Stack](b8script.md#character-reference).

- Dup, drop and swap, on the data stack.

#### `{` `}`

**Spec:** [Stack](b8script.md#character-reference), and `{` `}` under [Marked characters](b8script.md#marked-characters).

- `{` pops the data stack and pushes the value onto the return stack; `}` does the reverse.
- The return stack holds plain values: nothing marks an entry as a block start or a return address, and `{` and `}` need not be balanced.
- The Z80, 8080, Windows and C builds poll the break key at `{` too (it is not one of the spec's points).
- Checked: `}` with the return stack empty stops with `r`.

### Storage

#### `@` `,`

**Spec:** [Storage](b8script.md#character-reference).

- `@` replaces the address with the cell there, little-endian and unaligned; the second byte's address wraps at 64 KB. `,` replaces it with the byte, 0 to 255.
- Never checked, even in a checked build: programs read ROM and I/O.

#### `!` `.`

**Spec:** [Storage](b8script.md#character-reference).

- `( n addr -- )`: the address is on top. `!` writes the cell little-endian; `.` writes the low byte.
- Checked: `O` if the bytes written fall outside the program's space (see [Error codes](b8script.md#error-codes)). The C interpreter allows from the letter page up to the heap limit.

#### `^`

**Spec:** [Storage](b8script.md#character-reference).

- `( n addr -- new )`: add n to the cell at addr, wrapping, store the sum there and leave it.
- Checked: `O`, as for `!`.

<a id="underscore"></a>
#### `_`

**Spec:** [Storage](b8script.md#character-reference), and `_` under [Marked characters](b8script.md#marked-characters), and *Heap* under [Memory, heap and machine code](b8script.md#memory-heap-and-machine-code).

- Add the count to the heap pointer, signed, and replace the count with the old top. `0_` reads the top.
- The count is signed, so one call moves the top by at most 32767 bytes. Nothing negates it.
- Checked: `H` if the new top would be below the program's end (the first byte after its NUL) or at or above the heap limit.

```text
case '_':
    h = heap
    if checked and the stack holds a cell:
        t = h + signed(TOS)          -- not wrapped
        if t < progend or t >= HEAPLIM: stop with H
    need(1)
    heap = h + TOS
    TOS = h
```

### Flow control

#### `(`

**Spec:** [Control flow](b8script.md#control-flow).

- Pop the flag. True: push the address just after the `(` and enter.
- False: skip to the matching `)`. If a `(` follows directly, step past it, push the address after it and enter: the else.
- Every build here but the 6809's polls the break key when it enters a block (it is not one of the spec's points).
- Checked: `N` from the skip, at the `(`.

```text
case '(':
    need(1)
    if pop(): rpush(ip); poll(); return
    skipto(')')
    if m[ip] == '(': ip = ip + 1; rpush(ip); poll()
```

#### `)`

**Spec:** [Control flow](b8script.md#control-flow).

- Pop the flag. True: set the IP to the address on top of the return stack, and keep it there. It never looks past itself. A break poll point.
- False: pop the return stack, then pass over every block written directly after: `skipelse()` (see [Its callers](#its-callers)).
- Checked: `r` if the return stack is empty; `N` from a passed-over else, at its `(`.

#### `\`

**Spec:** [Control flow](b8script.md#control-flow), and `\` under [Marked characters](b8script.md#marked-characters).

- Pop the flag. False: nothing.
- True: skip to the next `)` or `]` at this level. At `)`: pop the block start, and if a `(` follows directly, step past it, push the address after it and enter. At `]`: pop an address and jump to it. With no closer: the program ends.
- Checked: `r` if a closer is found with the return stack empty.

#### `[`

**Spec:** *Definitions* under [Control flow](b8script.md#control-flow), and `[` under [Marked characters](b8script.md#marked-characters), and [Events](b8script.md#events).

- Read the next character and step past it:
  - a letter: store the address after it in that letter's cell (a word or a variable);
  - a space: push the address after it;
  - a digit 0 to 3: store the address after it in that event's cell, or 0 if `]` follows directly (`[2]` clears the end event);
  - anything else: unsafe. Checked: `W`, with the character after the `[` as the place. The builds here take any other character as a space when unchecked.
- Then skip to the matching `]`. It never looks past that `]` for an else.
- Checked: `N` from the skip, at the `[`.

```text
case '[':
    c = m[ip]; ip = ip + 1
    if c is a letter:          wr(cell(c), ip)
    elif c is '0'..'3':        wr(event cell of c, m[ip] == ']' ? 0 : ip)
    elif c == ' ' or not checked: push(ip)
    else: stop with W, the place ip - 1
    skipto(']')
```

#### `]`

**Spec:** *Definitions* under [Control flow](b8script.md#control-flow).

- Pop the return stack and set the IP to it. Nothing else: the same `]` ends a word, an event's body and an eval.
- Checked: `r` if the return stack is empty.

### Console

<a id="quote"></a>
#### `"`

**Spec:** *Strings* under [Literals](b8script.md#literals).

- Push the address just after the `"`, then step over the string to just after its closing quote, as the skipper does (`skipstr()` under [What it must do](#what-it-must-do)). Nothing is copied.
- Checked: `Q`, with the opening quote as the place, if the text runs out first.

<a id="dollar"></a>
#### `$`

**Spec:** *Strings* under [Literals](b8script.md#literals), [The console](b8script.md#the-console), and `$` under [Marked characters](b8script.md#marked-characters).

- Print from the address on top to the closing quote, decoding escapes, then drop the address.
- After a `/`, a character from 60h to 7Eh is one of the escapes in the spec's table: `/a` to `/z` print that variable as `#` does, reading it then; the five console escapes do as [The console](b8script.md#the-console) says, `/~` taking its two cells. `/;` prints CR and then LF; it costs 9 to 11 bytes in the existing builds. Any other character after the `/` (below 60h, DEL, or 80h–FFh) is printed with bit 6 cleared (AND BFh), with no further tests, so `//` and `/"` give themselves because they have no bit 6.
- `$` takes the address off the stack first. Each `/~` then takes a column (the top cell) and a row (the one under it) from the top of the stack as it is reached; the first `/~` takes the top pair. One string can hold many.
- Checked: `Q`, with the `$` as the place, if it runs into a NUL; `s` if a `/~` finds its two cells missing. Test before each `/~`, not once per character: a string can hold many.

```text
case '$':
    need(1)
    a = TOS
    loop:
        c = m[a]; a = a + 1
        if c == '"': break
        if c == '/':
            c = m[a]; a = a + 1
            if 60h <= c <= 7Eh:
                if c is 'a'..'z': print rd(cell(c)) as # does
                elif c == '~':
                    need(3)
                    col = NOS; row = the cell below NOS
                    remove those two cells, keeping the address on top
                    cursor to row, col
                elif c == '{': clear the screen
                elif c == '}': clear to the end of the line
                else: show the cursor for '|', hide it for '`'
                continue
            if c == ';': print CR; c = LF
            c = c AND BFh
        elif checked and c == NUL: stop with Q, the place `at`
        print c
    pop()
```

#### `'`

**Spec:** [Console](b8script.md#character-reference).

- Pop a cell and print its low byte.

#### `#`

**Spec:** [Console](b8script.md#character-reference).

- Pop a cell and print it in signed decimal, with no space after it.
- −32768 too: its negation doesn't fit in a signed cell, so print the magnitude as unsigned.

<a id="question"></a>
#### `?`

**Spec:** [Console](b8script.md#character-reference), `?` under [Marked characters](b8script.md#marked-characters) (both entries), and [The break key](b8script.md#the-break-key).

- Pop the count, keep it and the place of the `?`, so that the `?` can run again.
- Every read takes the held key first, and clears it.
- **n > 0.** Wait up to about n ms for a key, returning as soon as one comes. Push the key, or 0, and then the rest: about how many of the n ms were left, never above n, and 0 whenever the key is 0.
- **0.** Wait with no limit. Push the key alone. While it waits with no key, run `[3` if it is set (not for `n?` or `n~?`): with the count put back on the stack, coming back to the `?` itself.
- **n < 0.** Read a line of at most −n characters, capped at no less than 127, with echo. Backspace removes the last character; CR ends the line and is stored after it. Push the line's address. The line lasts until the next `n~?`. A held key comes first in the line.
- **Ctrl-C while it waits** goes to `seenbreak()` (see [The break poll](#the-break-poll)). With `[1` set, the `?` is left first: the IP goes back onto the `?` and the count back on the stack, so that it runs again from the start (a line starts again, empty) when the body comes back.
- **Redirected input**, in a build that offers it (its appendix says): `?` reads the input's bytes, every one data, 03h too. At its end, and on every read after it, `0?` and `n?` give 0 (`n?`'s rest too) and `n~?` gives 0 in place of an address. A 00h byte is the end. `n?` doesn't wait: it gives the next byte at once with a rest of 0. `n~?` doesn't echo, and a last line with no CR is still a line. `[3` never runs in the builds here, since `0?` never waits.
- The timing need only be approximate.

```text
case '?':
    count = pop(); n = signed(count); qat = at
    if n < 0:                                    -- n~?: a line
        len = 0; max = min(-n, 127)
        loop:
            k = nextkey()                        -- the held key first; waits
            if k == CR: break
            if k == BS: if len > 0: len = len - 1; echo BS
            elif len < max: buf[len] = k; len = len + 1; echo k
        buf[len] = CR
        push(address of buf)
    elif n == 0:                                 -- 0?: no limit
        loop:
            k = nextkey(1 ms)
            if k != 0: push(k); break
            if [3 is set: push(count); callevent(3, qat, the idle stub); break
    else:                                        -- n?: up to about n ms
        t0 = now()
        loop:
            k = nextkey(1 ms)
            if k != 0: push(k); push(max(n - (now() - t0), 0)); break
            if now() - t0 >= n: push(0); push(0); break
```

The C interpreter makes the wait a state of the interpreter, with each look at the keyboard one step, so that a host with its own main loop keeps control while a program waits (see [Appendix G](#appendix-g-c)). The assembly builds loop inside `?`.

### Machine code

<a id="grave"></a>
#### `` ` ``

**Spec:** [Memory, heap and machine code](b8script.md#memory-heap-and-machine-code), and `` ` `` under [Marked characters](b8script.md#marked-characters).

- Look at the next character. A hex digit (`0`–`9`, `A`–`F`, `a`–`f`) loads; anything else executes, and consumes nothing after the grave.
- **Load.** Read digit pairs, mixed case freely, until a non-hex character, storing them as bytes from the address on top. An odd last digit is consumed and dropped. Then write the platform's RET byte and replace the address with the RET's address, so the next load overwrites it.
- **Execute.** Pop the address and call it as a subroutine, as the build's machine-code contract says (its appendix).
- Never checked: not the loader's stores, nor what the code does.

```text
case '`':
    if m[ip] is a hex digit:
        need(1); a = TOS
        while m[ip] is a hex digit:
            h = m[ip]; ip = ip + 1
            if m[ip] is not a hex digit: break   -- an odd last digit is dropped
            m[a] = h * 16 + m[ip]; ip = ip + 1; a = a + 1
        m[a] = RET
        TOS = a
    else:
        need(1); call the code at pop()
```

[↑ Back to top](#implementing-b8script)

## Tricks for size and speed

These are the tricks the Z80, 8080, 6502 and 6809 interpreters use, and some of the Windows ones. They are collected here so that a new interpreter can pick the ones that suit its CPU. What each tier is worth, measured, is in [benchmarks.md](benchmarks.md).

### The inner loop

- **Sort by range, not by table.** Subtract the start of each range in turn from the character: below 21h is control (zero is NUL), 21h–2Fh punctuation, 30h–39h digits, and so on. Each test is a compare and a branch, and the remainder left over is already the index the next stage needs. Letters fall out as 0–25 with no further work.
- **Group the punctuation.** The 32 punctuation characters sit in four ranges (21h–2Fh, 3Ah–40h, 5Bh–60h, 7Bh–7Eh). Subtracting a different constant for each range packs them into one table index of 0–31 with no gaps.
- **Ignore cheaply.** Control characters, space, DEL and high bytes all go back to the top of the loop through one branch. NUL is the only control character that needs its own test.
- **Keep TOS in a register.** On the Z80 and 8080 HL holds TOS, so `+` is `pop de` / `add hl,de`. Machine code never sees it there, because the code's own address was TOS and is consumed by the call.
- **Walk with the IP.** The 6809's `$` parks the IP on the return stack and moves the string's address into the IP register, so the loop reads with the same post-increment addressing as the inner loop and one pull restores the IP and returns.
- **Read a digit twice rather than save it.** The 6809's number reader adds the ASCII digit straight from the text and takes the `'0'` off at 16 bits, so the digit needs no register or stack slot of its own.
- **Make "next" one byte.** On the Z80 and 8080, `RST` routines in page zero give one-byte calls for "next character", "drop, then next", "pop the return stack", "negate" and "print A". A handler ends in one byte instead of three. This is for a build that owns page zero: under CP/M, page zero is the system's.
- **Without page zero, a register can hold "next".** The Z80 CP/M builds keep the address of the inner loop in IX for the whole run, so a handler ends with `JP (IX)`: two bytes, and faster than `JP`. Restore it after anything that may change it (the BDOS, machine code).
- **Tail calls.** A routine that ends by calling another and returning can jump to it instead (`CALL putc / RET` is `JP putc`), and a routine whose last act is a call can be placed so that it falls into it.
- **Use an index register for the return stack.** The Z80 keeps the return-stack pointer in IY. The data stack is the CPU stack, which is what the machine-code contract wants anyway.
- **Leave the alternate registers alone.** Interrupt routines often use the Z80's alternate registers as their own, without saving them. An interpreter that keeps state in them can be corrupted at any moment on such a machine.

### Dispatch tables

- **One byte per handler.** Instead of a 64-byte table of addresses, keep only each handler's low byte (32 bytes) and work out the high byte from the character's place in the table. On the Z80 and 8080 the handlers of the first NPG1 characters (in table order) start in the image's second 256 bytes and the rest in its first; the assembler works NPG1 out from where four handlers landed, so the split moves by itself as code grows. The 6809 uses two 256-byte ranges after the table, and the zero-page 6502 three pages, with a fixed split, after a first page that holds the dispatch itself. A checker script on the listing must enforce the layout, because the assembler can't.
- **Order handlers by size and reach.** Put handlers in table order so that each page boundary falls where it should, and so that short handlers fall into one another or reach a shared routine with a short relative jump.
- **Packed letter cells.** One page holds both: A–Z at +00h, a–z at +40h, so a word's cell is always 64 bytes below its variable's, and folding case is one AND. The gaps between hold interpreter variables, and the top half of the page holds the n~? line buffer, so a byte offset in L alone is the place in the line.
- **Put the cells over startup code.** A one-shot build (CP/M, or anything that loads one program and runs it) can place the word and variable cells on top of its own loader and startup code, which is finished before any B8Script runs. That saves up to 104 bytes; the cells then start holding leftover bytes, which the spec allows. A checked one-shot build can still do it, by putting its cell-filling loop outside that area, so that the loop overwrites the loader after the loader has run. Builds that run more than once (a prompt, an editor) can't.

### Handlers

- **Share tails.** `,` is the last few instructions of `?`: both end by putting a byte into TOS. A `CP n` opcode byte can step over the one-byte entry of the next handler, so two entry points share code.
- **Hide entries.** The checked builds' error entries each load their letter and then hide the next entry inside a 3-byte `LD HL,nn`, so all of them fall through to one error routine. On the 6502 the byte 24h (`BIT zp`) hides a one-byte instruction and 2Ch (`BIT abs`) a two-byte one; on the x86, 3Ch (`CMP AL,n`) hides one byte.
- **Branchless compare.** Flip both sign bits, then `sbc hl,de` / `sbc hl,hl` gives −1 or 0 straight from the carry.
- **Division by 2 as a shift.** Test for 2 and −2 before the 16-round loop, then shift and fix up the sign.
- **Use addresses where they lie.** The zero-page 6502 uses a cell on the data stack as the pointer itself (`(0,X)`), so `@` and `!` need no copying, and a drop is two `INX`.
- **One routine, called twice.** The zero-page 6502 does 16-bit operations a byte at a time through one short routine called for each half. To run a routine twice in a row, call it and then fall into it: `JSR nip` with `nip:` right after it drops two cells for one extra call.
- **Push the return target before dispatching.** When every case of a dispatch ends by going to the same place, push that place first and each case ends in a plain return, or in a jump to its last routine, which then returns there. The Windows editor's commands all return to the editor's loop this way, and the escapes of `$` to the print loop.
- **Pack a short sequence in a constant.** The Windows builds keep each console escape's tail in a 32-bit constant, low byte first, and print bytes while shifting right until nothing is left: one constant and a three-instruction loop instead of a string and its pointer.

### The escapes

- **One range test.** After the `/`, compare with 60h and 7Fh: in between is an escape, and everything else falls through to the AND BFh (after the one test for `;`). Inside, subtracting 7Bh leaves `{` `|` `}` `~` as 0 to 3, a borrow for `` ` `` and the letters, and a further add of 1Ah splits those two apart and leaves the letters as 0–25.
- **Reuse the number printer.** `/a` to `/z` are `#` on the variable's cell, and the ANSI `/~` prints its row and column with the same routine.
- **Let each escape return into the loop.** Push the loop's address once, and each escape can end in a plain return or a tail jump into its last routine (such as "ESC [ and A").
- **Restart rather than return through frames.** When a routine called inside a loop must also change the stack under its caller's return address (as `/~` does inside the checked build's `$`), throw the return address away, do the work, and jump to a point that calls the routine again: nothing has to reach past a frame.
- **Keep `/~` away from return addresses.** Where `$` is a subroutine (in a checked build it shares its loop with the error report's texts), the two cells sit under the routine's return address. Throw that address away, take the cells, and call the loop again, rather than reach past it; and keep the string's original address (for a full `Q` report) in a RAM cell rather than on the data stack.
- **Check each `/~` in a checked build.** One string can hold many `/~`, so a once-per-character stack test is not enough: look before each one that the cells are there, and report `s` if not, so that nothing is ever written past the stack's spare bytes.
- **Share the start of the sequences.** In an ANSI build every console escape starts with ESC `[`: one routine sends it, and another sends it followed by one more character.

### Checked builds, cheaply

- **Test the stacks once per character, not in every handler.** Give each stack its own page, so an overrun is simply the pointer's high byte leaving that page, and put a guard band below each stack to absorb the cell or two before the test runs.
- **The short report keeps nothing for later.** It needs only the letter and the place, so a build that gives it keeps no copy of the stack pointers or of the address `$` started from, restores nothing on top of the stack before it reports, and needn't drop a routine's return address first: the end clears both stacks anyway. On the 8-bit CPUs that, the line count and the stack lines come to 140 to 245 bytes.
- **A small difference from the low bytes.** When two addresses are known to be less than 256 apart, the difference of their low bytes is the whole difference, even across a page: the Z80's full report works out the return stack's depth that way.
- **Two stacks in one page, tested by bit 7.** With the 64 cells and 64 entries the spec asks for, both stacks fit in one 256-byte page, one in each half. A pointer that leaves its half, in either direction, flips bit 7 of its low byte, so one bit test per stack finds an overflow and an underflow alike. What spills into the other half does no harm, since an error clears both stacks anyway. Two catches. A stack that is the CPU's own (the Z80's and 8080's data stack, the 6809's return stack) takes calls and interrupts below its lowest point even when it is used correctly, so it needs free bytes there that the other stack never holds: a page can't give it those and still hold 64 of each, so such a stack wants room of its own below. And the page's two outer edges still need a few spare bytes, for what a character pushes or a call writes before the test sees it.
- **Report the place cheaply.** Count lines and columns only when an error happens, by scanning from the program's start to the failing address; nothing is counted while the program runs.
- **Save the opener for `N`.** The skip routine keeps the address where it started, so a bracket error reports the opener, not the closer it tripped on.
- **Default word cells.** Point every word cell at one internal byte that stops with `U` and reports the return address on top of the return stack as the place. An unchecked build that wants a safe default can point them at a hidden `]` instead.

### Small speed-ups

- Keep the hot path (fetch, sort, dispatch) free of calls.
- Make the number reader step back onto the digit and read the whole number at once; no number state survives between characters.
- Poll the break key every 256 loop-backs and calls rather than every time, especially where a key check is an OS call (BDOS 6 under CP/M is slow).

### Host stacks

Where a B8Script stack is the CPU's own stack (the data stack on the Z80 and 8080, page 1 on the 6502), the interpreter saves the host's stack pointer on entry and restores it on every stop (normal end, error or break) before returning, or leaves by a path that doesn't need it, such as CP/M's warm boot. Polls and checks happen between characters, so a stop never cuts into an OS or monitor call. Interrupt handlers that push onto the same stack need headroom below the deepest point the data stack can reach; the guard band used by the stack checks provides it.

### Speed tiers

**Where the time goes.** On the Z80, `+` takes about 160 clock cycles, but its own work is three instructions, about 21. The rest is the inner loop: getting back to it, sorting the character by range, and the jump through the table. `*` and `/` take about 900 and 1,500 cycles, as each always runs 16 rounds, and a skip reads every character it passes, about 100 cycles each. So a faster interpreter makes each dispatch cheaper, does fewer dispatches, makes the slow commands faster, or skips less.

**What the Z80 does.** Its builds come in three tiers, set by the switch `SPEED` (the other CPUs have them too, below). **Small** (`SPEED = 0`) is tuned for size; **base** (`SPEED = 1`, the default) and **fast** (`SPEED = 2`) add speed:

- **Base** adds the speed-ups that cost 180 to 240 bytes, to any of the eight builds:
  - **A skip cache.** Nearly every skip has happened before: a loop skips the same false block on every pass. So the end of each skip is remembered, in a 256-byte page of 64 entries found by the start's low byte, and the next skip from there is one lookup. See [The skip cache](#the-skip-cache).
  - **A faster skip.** Two range tests rule out most characters (`*` to `Z`, and `^` and up) before the six that matter are tested.
  - **`*` in 8 rounds** when either operand is below 256, which most multiplications have.
  - **`/` by any power of two** as a shift, with the same sign rules: `256/` for a high byte, and the 32 or 64 of fixed point.
  - **A true `)`** reads the block start where it is, instead of popping it and pushing it back.
  - **A variable then `@`, `!` or `^`** in one step, in the unchecked builds. A checked build checks the stacks between the two, so it keeps them apart.
- **Fast** (in `B8Script-interpreters/z80/fast/`) takes everything, with no size limit. It is built for running benchmarks:
  - **Dispatch through a full table.** 256 entries, the handlers' low bytes in one page and their high bytes in the next: read the character, two loads, and `JP (HL)`.
  - **The dispatcher inline** at the end of every entry of the fast build's own, so there is no jump back to the loop.
  - **One entry per letter and digit,** each knowing its cell or its value already: a variable is `LD HL,cell`, a word call reads its own cell, and a one-digit number needs no loop.
  - **The commonest punctuation written for the table** (`+ - : ; % @ , < = > & | ^ ~ * ( ) ]`, and `!` and `.` unchecked), the rest reached through a two-instruction thunk.
  - **`*` and `/` unrolled,** besides everything base has.

**The other CPUs** have the same three tiers, with each idea fitted to the CPU, or left out where it doesn't apply:

- the 8080 multiplies a small operand as a byte;
- the 6809 already multiplies with MUL;
- x86 has IMUL;
- the 6809's and x86's small `)` already reads its block start in place;
- each CPU has a table of its own form: two pages of low and high bytes on the Z80, 8080 and 6502, and whole addresses on the 6809 and x86.

The C interpreter (Appendix G) has one tier: a `switch` for its dispatch, which gcc makes into a jump table, and a skip cache.

What each of these is worth, measured, is in [benchmarks.md](benchmarks.md).

[↑ Back to top](#implementing-b8script)

## Builds and environments

### Build options

An implementation may offer its variants as assembly switches. The existing sources use `CPM` (a CP/M .COM file or a generic ROM image), `CHECKED`, `EDITOR`, `ANSI` (how the console escapes reach the screen; see [The console](b8script.md#the-console)), and `SPEED` (small, base or fast; see [Speed tiers](#speed-tiers)). Which environments a build offers is up to the implementation; the smallest builds for vintage and homebrew machines are typically unchecked runners, with the loader left to the machine.

**The console escapes.** How a build sends them is up to the build, and its appendix says. The existing interpreters have a build switch, `ANSI`:

- `ANSI = 1` sends ANSI (VT100) sequences: ESC `[H` ESC `[J` for `/{`, ESC `[K` for `/}`, ESC `[?25h` and ESC `[?25l` for `/|` and `` /` ``, and ESC `[` row+1 `;` col+1 `H` for `/~`.
- `ANSI = 0` calls four routines of the machine's own instead: clear the screen, clear to the end of the line, cursor on or off, and cursor to a row and column. Each appendix gives their interface.
- The generic builds default to `ANSI = 0`; the CP/M builds always send ANSI; the Windows builds send ANSI, which the console understands in the mode they set (Appendix E).
- The C interpreter has no `ANSI` switch: it sends ANSI unless the host gives it the four routines as callbacks (Appendix G). Its one compile-time switch is `CHECKED`.

### Checked builds

What a checked build adds is in the spec, under [Errors and checked builds](b8script.md#errors-and-checked-builds): the startup state (see [Start-up](#start-up)), an error code for every unsafe case but machine code, the report, and what happens after an error. Each command's entry above says which codes it can stop with. The rest:

- **What it never checks:** the hex loader and machine code, reads with `@` and `,`, arithmetic overflow, and deliberately unbalanced `{` `}`.
- **The place.** Every error reports a place, the address of one character. For `S`, `R`, `s` and `r` it is the character being run (`at`), which can be one character past the cause. For `U` it is the call; for `N` the opener where the skip started; for `Q` the opening quote, or the `$` that ran into a NUL; for `W` the character after the `[`. A place below the program text is in the line buffer: a line typed at a prompt or read by `n~?` and then run.
- **The report.** Every checked build gives at least the short form (CR LF, the letter, and the place as an unsigned byte offset from the program's first byte, or from the line's first byte for a place in the line buffer). A build with room may give the full form instead: the line and column, counted from 1 (line 0 for the line buffer), then the data stack's depth and up to its top 8 values, then the return stack's depth. For a `Q` from `$` the top shown is the string's address as `$` got it. The report goes to the console, or the platform's error channel where it has one, never into a program's redirected output. Each appendix says which form its builds give.
- **After an error or a break:** `[0` first if it may run (see [Events](#events)), then `[2` if it is set, then back to the OS or monitor, or to the prompt or editor with both stacks cleared and words and variables kept. A build with a prompt or editor shows the cursor again, in case the program hid it.

The cheap ways to do all this are under [Checked builds, cheaply](#checked-builds-cheaply).

### Environments

An environment is what surrounds the interpreter: how a program gets in, how it is run and what happens when it ends. Environments are not part of the language. The rule that ties them to it: **a program behaves the same in every environment,** except for the items under [Don't rely on](b8script.md#dont-rely-on).

| Kind | What it is |
|---|---|
| Runner | Loads one program, runs it and exits: `B8S PROG.B8S` |
| Prompt | Runs each typed line at once. Words, variables and the data stack carry over from line to line |
| Line editor | A prompt plus stored, counted lines |
| Screen editor | Full-screen editing on an ANSI terminal |

An environment that runs a program more than once (a prompt or an editor) does the [start-up](#start-up) before every run, so each run starts with the system cells written, no event set and an empty skip cache.

#### The line editor: suggested standard

This section is a suggestion, so that line editors on different machines feel alike. An implementation may differ.

**Lines.** Lines are counted, not numbered: the text holds no line numbers, and a listing shows each line's place. The text is stored as typed, with CR LF line ends, and runs in place.

| You type, then Return | What happens |
|---|---|
| `n text` | The text goes in as line n, and the lines from n on move down. A number past the end adds the line at the end. The one character after the number separates it from the text and is not stored |
| `n` | Line n is taken out |
| Anything else | It runs at once, as B8Script. Start such a line with a space if it would begin with a digit |

**Commands.** A command key ends the line, like Return, and acts on whatever was typed before it as its argument.

| Key | Mnemonic | Action |
|---|---|---|
| ^G | Go | Run the program |
| `n`^L | List | List from line n, or all of it with no number. Any key holds the listing until the next key; Ctrl-C ends it |
| `n`^E | Edit | Put line n in the input line to edit; Return replaces it |
| ^R, `name`^R | Read | Load. With [storage](#storage-routines), from the named file. Without, by paste: raw text until ^Z or ^@ replaces the program |
| ^W, `name`^W | Write | Save. With [storage](#storage-routines), to the current or named file. Without, print the raw text for the terminal to capture |
| ^N | New | Clear the program |
| ^X | eXit | Leave to the OS or monitor |
| Esc (^[) | — | Cancel the line being typed |
| ← → | — | Move the cursor in the line, with insert and delete mid-line |
| Backspace, Delete | — | Delete the character before the cursor |
| ^C | — | Break a running program |

- **Esc and arrow keys.** A lone Esc cancels. Arrow keys send Esc `[` and a letter, so after Esc the editor waits about 5 ms for another key; if `[` follows, it reads the sequence, acts on right and left, and ignores the rest.
- **Keys to avoid.** ^S and ^Q are XON/XOFF flow control on many serial links and may never reach the program. ^Z is CP/M's end of file. ^I is Tab, which programs may use for indentation. ^H, ^J and ^M are Backspace, LF and CR.
- **Its own line reader.** The editor reads keys itself, rather than through an OS line reader such as CP/M's BDOS 10, which would swallow the command keys.
- **After a run, an error or a break,** the editor comes back with words and variables kept. After an error or break both stacks are cleared, and the cursor is shown, in case the program had hidden it.

#### The screen editor

A screen editor is free to use the WordStar keys CP/M users know: ^E ^X ^S ^D to move, ^G to delete, and so on. It should keep ^C for break and the same file and run commands where they don't collide. Before relying on ^S, check that the serial link doesn't use XON/XOFF.

### Program storage

Getting a program's text in and out is the environment's job, not the language's. A console is enough for both: the text comes in as keys, by paste, and goes out by printing, for the terminal to capture. Files are an extra that a porter may add. The text is the same either way: the raw characters, with no header, length or line numbers, so a program can go from one build to another as it is.

What each build does today:

| Build | How a program gets in | How it is saved |
|---|---|---|
| Generic runners (Z80, 8080, 6502, 6809) | The machine's own monitor or loader puts the text and its NUL at `PROG`. The build has no loader | It isn't: a runner only runs it, and the original stays where it came from |
| CP/M, Windows and C runners | The file named on the command line | It isn't: the file is still there |
| The C core | The host passes the text to `b8s_load()` | The host's own business |
| Generic Z80 with the line editor | ^R, by paste | ^W, by printing |
| CP/M (Z80) and Windows with the line editor | The file named on the command line, or ^R, from a file | ^W, to a file |
| The web player | From its menu, with **Open**, by dropping a file on the page, or by paste into **New** or **Edit** | **Save**, in **Edit**, downloads the text. **Log** keeps what a program prints, to copy or save |

#### By paste and by printing

This needs only `KEY` and `CONOUT`, so an editor build can do it on any machine. The generic Z80 editor does it like this:

- **^R** replaces the program with every key that comes, until ^Z. It echoes nothing, and turns CR LF, CR or LF line ends into CR LF. With LF alone, empty lines are lost.
- **^W** prints the text as it is. ^L is no substitute: it prints line numbers, which would come back as part of the program.
- **What ^W prints, ^R reads back unchanged,** if the terminal keeps the CR LF line ends. The person at the terminal types the ^Z.
- **Nothing paces the paste,** so `KEY` has to keep up with the terminal, or the terminal has to wait between characters. Nothing checks that the text fits, either.

#### Storage routines

A machine with a disk or a card can give the editor two routines, one for ^R and one for ^W. They are optional.

| Routine | What it must do |
|---|---|
| Read | Open the file by name, put its raw text at `PROG`, and end it with a NUL. Refuse a text that doesn't fit (see [Loading](#loading)). Report a missing file |
| Write | Write the raw text, from `PROG` up to its NUL but without it, to the file of that name. Make the file if there is none, and replace it if there is |

How ^R and ^W use them, as the CP/M and Windows builds do:

- **`name`^R and `name`^W** use the file of that name, and it becomes the current name. ^R and ^W alone use the current name, which starts as the file named on the command line.
- **The form of a name is the system's.** Under CP/M it is up to 8 characters, a dot and up to 3 more, put in capitals, on the current drive. On Windows it is a path, as typed.
- **A missing file leaves an empty program,** and so does one that is too long. That is the whole report: these builds print nothing. A new build may print a message as well, but shouldn't leave the old program there under the new name.
- **A failed write is not noticed** by these builds: with a full disk, the file is short or missing. A new build would do well to say so.
- **The end of the text.** CP/M counts a file in records of 128 bytes, so ^W fills the last one with ^Z, and the editors stop reading at the first ^Z. The runners don't look for it: a ^Z after the program is [a control character, which does nothing](b8script.md#execution-model).
- **The last line** is given a CR LF if it has none, since the editor's line commands look for one.

**Adding them to the Z80 editor.** The source has no switch for storage other than CP/M's. A porter replaces the generic build's two routines, `cread` (^R) and `cwrite` (^W). What was typed before the key is at `LINEBUF`, ending in CR, so a CR in its first byte means that no name was given. Each routine leaves SP as it found it, since the data stack is there, and ends with a jump to `edit`.

#### A program's own storage

What a program keeps for itself, such as a saved game or a sheet, is outside the language (see *Storage* in [The family](b8script.md#appendix-f-the-family)). An interpreter owes it nothing but the console and [machine code](#machine-code). There are three ways to do it:

- **Print it, and read it back as keys.** This works on every build. B8SCALC saves its sheet as text to copy and paste back, and IDOL saves a game as a code to type.
- **Ask the OS, through machine code.** The kit under [Files under CP/M](idioms.md#files-under-cpm) calls the BDOS.
- **Drive the hardware.** The worked example is the CompactFlash kit in [`experiments/cf-storage/`](../experiments/cf-storage/README.md), an experiment. It gives a program three words, to start the card and to read and write a numbered 512-byte sector, and needs no change to any interpreter.
  - Where the card's registers are memory (6502, 6809), `,` and `.` reach them, with no machine code at all. Where they are I/O ports (Z80, 8080), two short machine-code routines do.
  - With the 512-byte loop in machine code too, a read on a 4 MHz Z80 takes 13 ms instead of 0.32 s.
  - A checked build stops a `.` at or above the heap limit with `O`. The memory-mapped kits write the registers with `.`, so on a machine whose card is up there they need an unchecked build.

### B8S Lite

B8S Lite, an experimental 768-byte interpreter for a subset of B8Script with a line editor, stands apart from these builds: see [its README](../B8Script-interpreters/z80/lite/README.md).

[↑ Back to top](#implementing-b8script)

## Appendix A: Z80

Source: `B8Script-interpreters/z80/b8s-z80.asm`. Switches: `CPM`, `CHECKED`, `EDITOR`, `ANSI`, and for speed `SPEED`: 0 small, 1 base (the default), 2 fast (see [Speed](#speed-tiers)).

**Builds**

Each build comes in the three tiers, in `B8Script-interpreters/z80/small/`, `base/` and `fast/`. The table names the base files:

| Build | File | Bytes: small, base, fast | Notes |
|---|---|---|---|
| Generic ROM, checked | `b8s-z80-base-rom-0000.bin` | 1,373, 1,559, 4,864 | Starts at 0000h (reset); owns page zero. `ANSI = 0`; with `ANSI = 1`, 1,426, 1,612, 4,864 |
| Generic ROM, unchecked | `b8s-z80-base-rom-unchecked-0000.bin` | 1,099, 1,318, 4,864 | With `ANSI = 1`, 1,150, 1,369, 4,864 |
| CP/M runner, checked | `B8S.COM` | 1,587, 1,772, 5,120 | `B8S PROG.B8S` |
| CP/M runner, unchecked | `B8SU.COM` | 1,290, 1,527, 4,864 |  |
| Generic ROM with the line editor, checked | `b8s-z80-base-rom-editor-0000.bin` | 2,082, 2,268, none | The suggested standard under [Environments](#environments); see the interpreters README |
| The same, unchecked | `b8s-z80-base-rom-editor-unchecked-0000.bin` | 1,634, 1,858, none |  |
| CP/M with the line editor, checked | `B8SE.COM` | 2,406, 2,591, none | `B8SE PROG.B8S`, or with no file |
| The same, unchecked | `B8SUE.COM` | 1,935, 2,160, none |  |

A small file has `small` in place of `base` (`b8s-z80-small-rom-0000.bin`) or an S after `B8S` and any U (`B8SS.COM`, `B8SUSE.COM`); a fast one has `fast` or an F (`b8s-z80-fast-rom-0000.bin`, `B8SF.COM`, `B8SUF.COM`). Base is 185 to 240 bytes bigger than small and 1.2 to 1.6 times as fast; fast is 2.1 to 3.1 times as fast as small, and has no editor (one can be added if there's enough interest). See [Speed tiers](#speed-tiers), [benchmarks.md](benchmarks.md) and the interpreters README.

**Registers.** BC is the reading position, HL is TOS, SP is the data stack ((SP) is NOS), IY is the return-stack pointer. A and DE are scratch. In the CP/M builds and the fast builds IX holds the inner loop's address, so a handler ends with `JP (IX)`. The alternate registers are not used, so an interrupt routine may use them.

**Memory map (generic build)**

| Item | Hex | Unsigned | Signed |
|---|---|---|---|
| Return stack page (108 entries in a checked build) | 8000h | 32768 | −32768 |
| Data stack page (127 cells) | 8100h | 33024 | −32512 |
| Letter page: A–Z at +00h, a–z at +40h | 8200h | 33280 | −32256 |
| `n~?` line buffer (127 characters and CR) | 8280h | 33408 | −32128 |
| Program text (`PROG`) | 8300h | 33536 | −32000 |
| Heap limit (default `HEAPLIM`) | F000h | 61440 | −4096 |
| Skip cache (base and fast builds): the page at the heap limit | F000h | 61440 | −4096 |
| Heap pointer cell | 827Ch | 33404 | −32132 |
| Held key | 827Ah | 33402 | −32134 |
| Error event cell (`[0`) | 823Eh | 33342 | −32194 |
| Break, end and idle event cells (`[1`, `[2`, `[3`) | 8274h, 8276h, 8278h | 33396, 33398, 33400 | −32140, −32138, −32136 |
| Count `?` started with (`KCNT`) | 8234h | 33332 | −32204 |
| Editor: a run stopped on an error or a break (`ENDERR`) | 827Eh | 33406 | −32130 |

Under CP/M the pages sit after the image and the heap limit is the BDOS. The base and fast builds have the skip cache's page first, before the return stack. The letter page is always the page below the program text, so its address moves when the image changes size.

**The break key.** The keyboard is looked at on every word call, block entry, true `)` and `{`, one time in 256. With `[1` set, Ctrl-C waits about 250 ms for a second one, which stops the program. An unchecked build prints nothing when it is stopped.

**The error report** (checked builds). The small and base runners, generic and CP/M, give the spec's short report: CR LF, the letter and the place as a byte offset from `PROG` (from the line buffer for a place below it). The editors and the fast builds give the full report, with the line, the column and both stacks.

**The return stack's guard band** (checked builds). The return stack fills its own page, and the page below it is another's (the generic builds' 7Fxx, or under CP/M the skip cache or the image). So the guard is inside the page: a checked build reports `R` once fewer than 8 bytes are left (`RSGUARD`), which leaves 108 entries. A full stack, the entry a handler pushes and an event body's 3 stay in the page until the next check catches them.

**Events.** The event cells are in the letter page's gaps (see the map): `[0` at 823Eh, `[1` to `[3` at 8274h to 8278h. `KCNT` is the cell that also holds the saved return-stack pointer (`RSAVE`, and in a checked build with the full report the address `$` prints from): while a `?` waits it keeps the count the `?` started with, so a `?` that Ctrl-C or the idle event leaves can run again. The three stubs are `EVSTB`, `EVSTI` and `EVSTE`; the assembler stops if they are not in one page. In an editor build `ENDERR` is set when a run stops on an error or a break, so that after `[2` has run the editor still goes back to its prompt as it did before, with both stacks cleared; the editor also clears the four cells and the flag before every run. The two system cells are written at the start of every run: the heap limit (F000h in a generic build, the BDOS page in a CP/M build), and the version-and-flags cell, 0010h in a generic build and 0012h in a CP/M build, plus 1 when checked.

**Console interface (generic build).** `KEY` returns a waiting key in A, or A = 0 if none is waiting, with the zero flag matching A. `CONOUT` prints A. Both must keep BC, DE, HL and IY. `EXIT` is jumped to when the program ends; in a build with the editor a program that ends goes back to the editor, and `LEAVE` is where ^X goes. `MSLOOP` sets the loop passes per millisecond for `n?`. The CP/M builds have no clock: they count 4 BDOS 6 calls a millisecond, which suits an RC2014 with RomWBW and ZPM3; on another machine, run `TIMING.B8S` and patch the count (see the interpreters README). `KEY` is also called while a program runs, for the break key, so it must not wait.

**The console escapes.** Switch `ANSI`. With `ANSI = 1` they send the ANSI sequences through `CONOUT`; the CP/M builds always do. With `ANSI = 0` (the generic builds' default) they call four routines, at addresses set by equates:

| Routine | Escape | Does | Gets | May change |
|---|---|---|---|---|
| `CONCLS` (FF0Ch) | `/{` | Clear the screen, cursor to the top left | | A, DE |
| `CONEOL` (FF0Fh) | `/}` | Clear from the cursor to the end of the line | | A, DE |
| `CONCUR` (FF12h) | `/\|`, `` /` `` | Show the cursor, or hide it | A = 0 to hide, anything else to show | A, DE |
| `CONAT` (FF15h) | `/~` | Cursor to a row and column, both from 0 | HL = the row, DE = the column (whole cells) | A, DE, HL |

All four must keep BC and IY, and all but `CONAT` also HL. The flags may change.

**Screen size.** Whatever the terminal or the machine's routines give: the interpreter doesn't know it.

**Machine-code contract.** Entered by CALL, with the return address on top of the stack and the data cells above it. The code must keep BC. A, DE, HL, IX, IY and the alternate registers may change; the interpreter restores IX and IY itself. It returns with RET (C9h), which the loader writes. On return, the cell on top of the stack becomes the new TOS. A generic build owns page zero: the code must leave it intact, and `RST 28h` prints the character in A, keeping BC, DE, HL and IY. A CP/M build doesn't use page zero, which is the system's: there, print through the BDOS. A routine that calls the BDOS from B8Script, with a kit for reading and writing files, is under [Files under CP/M](idioms.md#files-under-cpm) in idioms.md.

[↑ Back to top](#implementing-b8script)

## Appendix B: 8080

Source: `B8Script-interpreters/8080/b8s-8080.asm`. Switches: `CPM`, `CHECKED`, `ANSI`, and for speed `SPEED`, as on the Z80 (see [Speed](#speed-tiers)). Builds, in `B8Script-interpreters/8080/small/`, `base/` and `fast/`, with the bytes of small, base and fast: the generic ROM, `b8s-8080-base-rom-unchecked-0000.bin` (1,149, 1,359 and 4,864; with `ANSI = 1`, 1,203, 1,413 and 4,864), and checked, `b8s-8080-base-rom-0000.bin` (1,451, 1,617 and 5,120; 1,505, 1,671 and 5,120), with `small` or `fast` in place of `base` in the other tiers; the CP/M runner, `B8SUS.COM`, `B8SU.COM` and `B8SUF.COM` (1,371, 1,579 and 4,864), and checked, `B8SS.COM`, `B8S.COM` and `B8SF.COM` (1,701, 1,861 and 5,120). The checked small and base builds give the short error report, the fast ones the full report, as on the Z80.

The memory map, the break key, the console interface, the console escapes (switch `ANSI`, the same four routines at the same addresses, the same registers, without IY), the return stack's guard band and the contract are the Z80's (the skip cache is where the Z80's is), with these differences: the routines keep BC (and HL where the Z80's do); the return-stack pointer is a RAM cell; and the generic image's one-byte calls are `RST 1`, `3`, `4`, `5` and `6` (08h, 18h, 20h, 28h and 30h), where `RST 5` (28h) prints A and keeps BC, DE and HL. The CP/M builds don't use page zero: there the same routines are CALLs and JMPs. The RET byte is C9h.

The letter page differs from the Z80's in the gaps:

| Item | Hex | Unsigned | Signed |
|---|---|---|---|
| Event cells `[0`, `[1`, `[2`, `[3` | 8238h, 823Ah, 823Ch, 823Eh | 33336, 33338, 33340, 33342 | −32200, −32198, −32196, −32194 |
| Minus the program's end, for `_` (`NPEND`, checked build) | 8274h | 33396 | −32140 |
| Where `$` prints from, for a full report (`PSAVE`, the checked fast build) | 8276h | 33398 | −32138 |
| Count `?` started with (`KCNT`) | 8278h | 33400 | −32136 |

**Events.** The four cells are in a row, so the cell of `[d` is 8238h + 2d; only a cell's high byte is looked at. `NPEND` and `PSAVE` moved up from 8238h and 823Ah to make room. `h_key` saves the count `?` started with in `KCNT`, so that a `?` left by Ctrl-C or the idle event runs again with it, even a count above 127 from `n~?`. In the small and base builds `evbrk` tells the three places it can be called from by the low bytes of their return addresses, and the assembler stops if two share one; the fast build compares whole addresses, and in its unchecked build, where a word call polls with TOS in DE, `evbrk` first moves it onto the stack. The two system cells are written at the heap top at start-up: the heap limit (F000h in a generic build, the BDOS page in a CP/M build), and the version-and-flags cell, 0020h in a generic build and 0022h in a CP/M build, plus 1 when checked.

[↑ Back to top](#implementing-b8script)

## Appendix C: 6502

Two interpreters. `b8s-6502.asm` keeps the data stack in pages 2 and 3; `b8s-6502-zp.asm` is smaller and keeps it in zero page. Switches: `CHECKED`, `ANSI`, and for speed `SPEED`, as on the Z80 (see [Speed](#speed-tiers)). The image starts at E000h; point the reset vector at label `start`. In the fast builds the dispatch table fills E000h–E1FFh, and `start` is at E200h. The builds are in `B8Script-interpreters/6502/small/`, `base/` and `fast/`: `b8s-6502-base-rom-E000.bin` (checked) and `b8s-6502-base-rom-unchecked-E000.bin`, `-rom-zp-` for the zero-page interpreter (`b8s-6502-base-rom-zp-E000.bin`), and `small` or `fast` in place of `base` in the other tiers.

| | `b8s-6502.asm` | `b8s-6502-zp.asm` |
|---|---|---|
| Bytes, small (unchecked, checked), `ANSI = 0` | 1,446 and 1,739 | 1,443 and 1,740 |
| The same, `ANSI = 1` | 1,503 and 1,790 | 1,505 and 1,799 |
| Base, `ANSI = 0` | 1,782 and 1,993 | 1,779 and 1,988 |
| The same, `ANSI = 1` | 1,839 and 2,044 | 1,841 and 2,047 |
| Fast, `ANSI = 0` | 7,815 and 5,698 | 7,481 and 5,331 |
| Data stack | Pages 2 and 3, 252 cells, low and high bytes in separate pages; TOS at $02/$03 | Zero page $10–$EF, 112 cells, each cell two bytes side by side |
| Return stack | Page 1 (the hardware stack), about 110 entries. A checked build reports `R` when S is below $20 between characters: the 32 bytes under it take what a handler pushes and an event body's 3 entries | Same |
| Letter page | $0400 | $0400 |
| Program text | $0500 | $0500 |
| Heap limit | DF00h (57088, −8448) in base and fast; E000h (57344, −8192) in small | E000h (57344, −8192) in every build |
| Skip cache (base and fast builds) | DF00h, the page at the heap limit | $0200, page 2, which this interpreter doesn't otherwise use |
| Heap pointer cell | $10 in zero page | $047C |
| Held key | $07 in zero page (unchecked), $14 in zero page (checked) | $047A (1146) |
| Event cells `[0` to `[3` | Two planes, indexed by the event number: low bytes $043A–$043D (1082–1085), high bytes $0474–$0477 (1140–1143) | Four cells of two bytes, low byte first: $0438, $043A, $043C, $043E (1080, 1082, 1084, 1086) |
| Program end for `_` (`PEND`, checked build) | $12 in zero page | $047E (1150) |
| Error report | Short in the checked small and base builds, full in the fast ones | Same |

**The break key.** The keyboard is looked at on every word call, block entry and true `)`, one time in 256. Ctrl-C with `[1` set works as on the Z80. An unchecked build prints nothing when it is stopped.

**Page boundaries.** On a 6502 a taken branch, or an indexed read of a table, that crosses a page costs a cycle. `b8s-6502-zp.asm` keeps `step`, the routines it branches to and its table in the image's first page, right after startup, so the dispatch never pays it; its handlers start in the three pages after that. In `b8s-6502.asm` the 64-byte table must be all in one page, and the cold blocks (the grave, the keyboard, `/` and `_`) come last, which leaves the loops before them clear of the boundaries. `chktab6502.py` checks the first page and the table.

**Undefined words.** The checked small and base builds test the word cell's high byte at the call, while the place is still the call letter. The checked fast builds find it at the NUL the call reads at 0000h (the text pointer's own low byte), and take the call back off the return stack.

**Events.** An event is set when its cell's high byte isn't 0; the unchecked startup clears the high bytes of `[1` to `[3`, the checked one the whole letter page (and, in the same loop, the skip cache). `evbrk` tells the break poll from a `?` by the return address on the hardware stack (`b8s-6502.asm` by its page; the zero-page small and base builds by its low byte, and the assembler stops if two of the three places share one). `b8s-6502.asm` has one stub for each event number, four NULs from `evst`: the stub pushed is `evst` plus the event, and the end routine gets the event back from the IP (1 and 3 are bodies returning, 0 and 2 the end). The `?` saves its count where it already keeps it: on the data stack, with `n?` counting down a copy (in D0/D1 in `b8s-6502.asm`, under the top cell in the zero-page one) and `n~?` negating its count back. The base and fast builds' skip cache is cleared on a failed scan: 0 goes over the high byte of the entry's start (and over the low byte of entry 1's start for a skip below the program text, which has no entry: a value that entry's starts never have). The two system cells are copied from a table of 4 bytes (`SYSC`) to the first bytes after the program's NUL, before the heap pointer is set there: the heap limit, 00h and then `HEAPLIM` (`0_@` gives DF00h in base and fast or E000h in small in `b8s-6502.asm`, E000h in the zero-page one), and the version-and-flags cell, 0030h, plus 1 when checked. The unchecked fast `b8s-6502.asm` image ends close to FF00h, where the machine's routines are (FED3h with `ANSI = 1`, FE9Ah with `ANSI = 0`); `chktab6502.py` checks that every 6502 image ends below them.

**The console escapes.** Switch `ANSI`: with `ANSI = 1` they send the ANSI sequences through `CONOUT`; with `ANSI = 0` (the default) they call four routines, by JSR, at addresses set by equates. All four must keep X, and may change A, Y and the flags.

| Routine | Escape | Does | Gets |
|---|---|---|---|
| `CONCLS` (FF0Ch) | `/{` | Clear the screen, cursor to the top left | |
| `CONEOL` (FF0Fh) | `/}` | Clear from the cursor to the end of the line | |
| `CONCUR` (FF12h) | `/\|`, `` /` `` | Show the cursor, or hide it | The carry set to show, clear to hide |
| `CONAT` (FF15h) | `/~` | Cursor to a row and column, both from 0 | A = the row, Y = the column (the low bytes of the cells) |

**Screen size.** Whatever the terminal or the machine's routines give: the interpreter doesn't know it.

**Machine-code contract.** Entered as a subroutine (`JMP (T0)`, with a return address on the stack), ending in RTS (60h, written by the loader). The address has been dropped. The code must keep the reading position at $00/$01 and leave the hardware stack balanced.

- **`b8s-6502.asm`:** X is the data-stack index; NOS is $0200,X (low) and $0300,X (high). To push: DEX, store TOS there, then set TOS. To drop: load TOS from there, then INX. The code may change A, X (consistently), Y, $04–$06 and $08–$09; $0A–$0F are free for its own use.
- **`b8s-6502-zp.asm`:** X is the data-stack pointer. TOS is at 0,X (low) and 1,X (high), NOS at 2,X and 3,X. To push: DEX, DEX, then store. To drop: INX, INX. The code may change A, Y and X (consistently); $02, $03, $07 and $0A–$0D are free for its own use. $0C–$0D keep their values only while the code runs: a `$` that prints a variable escape with the data stack full writes there.

[↑ Back to top](#implementing-b8script)

## Appendix D: 6809

Source: `B8Script-interpreters/6809/b8s-6809.asm`. Switches: `CHECKED`, `ANSI`, and for speed `SPEED`, as on the Z80 (see [Speed](#speed-tiers)). Builds, in `B8Script-interpreters/6809/small/`, `base/` and `fast/` (bytes with `ANSI = 0`, then with `ANSI = 1`): base, `b8s-6809-base-rom-F000.bin` (checked, 1,506; 1,555) and `b8s-6809-base-rom-unchecked-F000.bin` (1,255; 1,316); small, `b8s-6809-small-rom-F000.bin` (checked, 1,383; 1,432) and `b8s-6809-small-rom-unchecked-F000.bin` (1,093; 1,154); fast, `b8s-6809-fast-rom-E000.bin` (checked, 4,495; 4,544) and `b8s-6809-fast-rom-unchecked-E000.bin` (5,573; 5,634). The image starts at F000h (E000h in fast), with label `start`: point the reset vector at it. The checked small and base builds give the short error report, the fast ones the full report.

| Item | Hex | Unsigned | Signed |
|---|---|---|---|
| Return stack (S, 127 entries; 96 in the checked build) | 8000h page | 32768 | −32768 |
| Data stack (U, 127 cells; 125 in the checked build) | 8100h page | 33024 | −32512 |
| Letter page (DP) | 8200h | 33280 | −32256 |
| Program text | 8300h | 33536 | −32000 |
| Heap limit and skip cache, base builds | EF00h | 61184 | −4352 |
| Heap limit, small builds | F000h | 61440 | −4096 |
| Heap limit and skip cache, fast builds | DF00h | 57088 | −8448 |
| Heap pointer cell (little-endian) | 827Ch | 33404 | −32132 |
| Held key | 8234h | 33332 | −32204 |
| Error event cell (`[0`), big-endian | 823Eh | 33342 | −32194 |
| Break, end and idle event cells (`[1`, `[2`, `[3`), big-endian | 8274h, 8276h, 8278h | 33396, 33398, 33400 | −32140, −32138, −32136 |

**The return stack's guard band** (checked build). S is the hardware stack, so the 64 bytes between 8000h and the lowest allowed S, 8040h, take what a handler, the console routines and interrupts push while the return stack is full. An event body's 3 entries (6 bytes) fit in it too. The deepest point is inside the escapes of `$`: with all 96 entries in use, S at `CONOUT`'s entry can be as low as 802Ah (an ANSI `/~` printing a five-digit number), 802Ch (a variable escape) or 8030h (`#`). That leaves 42 bytes for `CONOUT` itself and any interrupts, more than three IRQ frames. A machine that needs more raises `RSLIM`, two bytes for each entry given up; the unchecked build has no guard band at all, since its return stack may use the whole page.

**The break key.** The keyboard is looked at on every word call and true `)`, one time in 256. Ctrl-C with `[1` set works as on the Z80. The unchecked build prints nothing when it is stopped.

**Events.** The cells hold the body's address big-endian, as only the interpreter reads them; the checked startup clears them with the letter page, the unchecked one the three high bytes it uses (`[0` is stored there but never read). A body is started by setting Y to it and jumping to the inner loop with S as it was when the character began, so the native routine that found the event is left; the fast build starts it at `fnext`, and its word entries and `)` call `pk1`. The skip cache's key is cleared when a skip fails, which the base and fast builds pay 2 or 3 bytes for, since the program may go on after `[0` or `[2` and skip from there again. The two system cells are stored at the first heap byte as little-endian cells (`STD ,X` and `STD 2,X`), without moving the heap top: the heap limit, F000h in the small builds, EF00h in base, DF00h in fast; and the version-and-flags cell, 0040h, plus 1 when checked. In the unchecked small and base builds the event code sits ahead of the dispatch table, where the two 256-byte ranges keep their rules (17 bytes to spare in the second range in base, 5 in small).

**The console escapes.** Switch `ANSI`: with `ANSI = 1` they send the ANSI sequences through `CONOUT`; with `ANSI = 0` (the default) they call four routines, by JSR, at addresses set by equates. All four may change A, B, X and CC, and must keep Y, U and DP.

| Routine | Escape | Does | Gets |
|---|---|---|---|
| `CONCLS` (FF0Ch) | `/{` | Clear the screen, cursor to the top left | |
| `CONEOL` (FF0Fh) | `/}` | Clear from the cursor to the end of the line | |
| `CONCUR` (FF12h) | `/\|`, `` /` `` | Show the cursor, or hide it | A = 0 to hide, anything else to show |
| `CONAT` (FF15h) | `/~` | Cursor to a row and column, both from 0 | X = the row, D = the column (whole cells) |

**Screen size.** Whatever the terminal or the machine's routines give: the interpreter doesn't know it.

**Machine-code contract.** Entered by a jump, with the dispatcher's return address on S, so the code ends in RTS (39h, written by the loader). U points at the top data cell, which becomes TOS on return. Cells on the data stack are big-endian (6809 order); cells in memory stay little-endian, as the spec says. The code may change A, B, X, CC and U (consistently). It must keep Y (the reading position) and DP, and leave S balanced.

[↑ Back to top](#implementing-b8script)

## Appendix E: Windows (32-bit x86)

Source: `B8Script-interpreters/win32/b8s-win32.asm` (NASM). Switches: `CHECKED`, `EDITOR`, and for speed `SPEED`, as on the Z80 (see [Speed](#speed-tiers)). These programs run in the Windows command shell; a program is a file named on the command line. They are tested in an emulator and have not yet been run on Windows itself.

**Builds**

Each comes in the three tiers. The table names the base files, in `B8Script-interpreters/win32/base/`:

| Build | File | Bytes: small, base, fast | Notes |
|---|---|---|---|
| Runner, checked | `B8S.EXE` | 3,584, 3,584, 8,192 | `B8S PROG.B8S` |
| Runner, unchecked | `B8SU.EXE` | 3,072, 3,072, 9,216 |  |
| With the line editor, checked | `B8SE.EXE` | 4,608, 4,608, 9,216 | `B8SE PROG.B8S`, or with no file. The suggested standard under [Environments](#environments) |
| The same, unchecked | `B8SUE.EXE` | 3,584, 4,096, 10,240 |  |

The small ones, in `win32/small/`, have an S after `B8S` (`B8SS.EXE`, `B8SUS.EXE`, `B8SSE.EXE`, `B8SUSE.EXE`), and the fast ones, in `win32/fast/`, an F (`B8SF.EXE`, `B8SUF.EXE`, `B8SFE.EXE`, `B8SUFE.EXE`). The skip cache of base and fast is outside the 64 KB, so the memory map is the same in every tier.

**Memory map.** The machine is the 64 KB one of this spec, held in the last 64 KB of the program's image (at 00410000h). A B8Script address is an offset into it.

| Item | Hex | Unsigned | Signed |
|---|---|---|---|
| Unused, all zero (undefined words point here) | 0000h | 0 | 0 |
| Letter page: A–Z at +00h, a–z at +40h | 0100h | 256 | 256 |
| Held key | 017Ah | 378 | 378 |
| Heap pointer cell | 017Ch | 380 | 380 |
| Error event cell (`[0`) | 013Eh | 318 | 318 |
| Break, end and idle event cells (`[1`, `[2`, `[3`) | 0174h, 0176h, 0178h | 372, 374, 376 | 372, 374, 376 |
| `n~?` line buffer (127 characters and CR) | 0180h | 384 | 384 |
| Program text | 0200h | 512 | 512 |
| Heap limit | FF00h | 65280 | −256 |

The stacks are outside the 64 KB. The data stack is the program's own Windows stack, one 32-bit slot per cell: 127 cells in a checked build, as much as Windows gives (1 MB) in an unchecked one. The return stack holds 112 entries in a checked build; below it is the file name's buffer, used only before a run, so a full stack plus an event body's 3 entries harms nothing. Memory starts as zeros in every build.

**Console.** Output goes to standard output, and a checked build's report (the full one, in every build) to standard error. Keys come from the console unechoed, Ctrl-C among them; when input is redirected, bytes are read from it instead, by `?`, `n~?` and the editor only, as the spec's redirected input (every byte data, 03h too; no echo from `n~?`; 0 at the end, and address 0 from `n~?`). A 00h byte is the end too, for good: the input handle is set to 0 then, so every read after it fails and gives 0. `n?` gives the next byte at once, whatever n is. The editor ends at the end of its input. Whether the input is the console is asked once, at startup (GetConsoleMode). `n~?` is the plain line read of the generic builds. At startup the output's console mode is set to 7 (processed output, wrap at the end of a line, and virtual terminal processing), so the ANSI sequences that the console escapes send (and any others a program sends) work in the Windows 10 and later console as on a terminal. On older Windows, or when the output is redirected, the call fails and the bytes go out unchanged. The screen size is the console window's. The mode is left on at the end, which does no harm.

**The break key.** The keyboard is looked at on every word call, block entry, true `)` and `{`, one time in 256. Ctrl-C with `[1` set works as on the Z80. An unchecked build prints nothing when it is stopped.

**Events.** Every build has `[1`, `[2` and `[3`, and the checked ones `[0`. The three stubs, `evstb`, `evsti` and `evste`, share a page, and the build fails if they don't (a `TIMES` with a negative count). Only a cell's high byte is looked at. `[3` runs only at a console: `0?` waits 1 ms at a time on the high-resolution timer (a plain wait to the tick on older Windows) and runs `[3` each time no key came, but on input that isn't a console `0?` reads a byte, or 0 at the end, and never waits, so there is no idle. A checked build sets its output back to standard output before `[2` runs, since the report switched it to standard error. In an editor build `V_EVBAD` records that a run stopped on an error or a break, so that after `[2` the editor shows the cursor and clears both stacks as before. At the start of every run (the runner's one, and each run the editor starts) the heap limit, FF00h, is written in the heap's first cell and the version-and-flags cell in its second (0052h, plus 1 when checked), so `0_@` and `0_2+@` read them; an editor also clears the four event cells and `V_EVBAD` then, since a runner's memory starts as zeros.

**Time.** A plain timed wait on Windows ends only on the system's tick, every 15.6 ms. So `n?` uses a high-resolution waitable timer (Windows 10 1803 and later), set once for the whole wait, which ends on a key or when the timer is due, to about a millisecond. On older Windows the waits are plain ones, to the tick. The time left when a key ends the wait is measured on the performance counter. The builds start on Windows Vista and later.

**Machine-code contract.** The code is 32-bit x86, entered by CALL: the return address is on top of the stack, and the data cells are above it, one 32-bit slot each with the cell in the low 16 bits. EBX holds the code's own address (00410000h plus its B8Script address). The code may change EAX, EBX, ECX, EDX and the flags, and may push and pop. It must keep ESI, EDI and EBP, and leave the direction flag clear. It returns with RET (C3h), which the loader writes; the slot then on top of the stack becomes the new TOS. Only the low 16 bits of a slot count: the interpreter sets the rest itself after the call.

[↑ Back to top](#implementing-b8script)

## Appendix G: C

Source: `B8Script-interpreters/c/`. The core is `src/b8s.c` and `src/b8s.h`, in C99, with no dynamic allocation and nothing from the C library but `<stdint.h>`, `<stddef.h>` and `<string.h>` (it calls `memcpy` and `memset`). The host supplies the console through callbacks, so the same core runs in the command-line runner, `main.c`, and on a microcontroller. It is lettered G because F is the spec's own appendix, [The family](b8script.md#appendix-f-the-family). It is tested on Linux; the Windows runner and the microcontroller example are compiled but haven't been run (see below).

**Builds**

| Build | File | Notes |
|---|---|---|
| Runner, checked | `b8s` (`b8s.exe` on Windows) | `b8s PROG.B8S`. For POSIX terminals (Linux, macOS, the BSDs) and the Windows console |
| Runner, unchecked | `b8su` |  |
| The core | `src/b8s.c`, `src/b8s.h` | To build into a program of one's own; see *Embedding* below |
| Arduino example | `examples/B8SSerial/` | Tiny BASIC over the serial port, for the Raspberry Pi Pico or the ESP32 |

`make` in `c/` builds the two runners with `cc`; on Windows, MinGW's gcc builds them from the same files. The folder is also an Arduino library (`library.properties`): the Arduino tools compile only `src/`.

**Switches.** One, set when `b8s.c` is compiled: `CHECKED` (`-DCHECKED=1`, the default, or `0`). A checked build stops on every error in the spec's table with the full report; an unchecked one has no checks. There is one speed tier. Its dispatch is a `switch` on the character, which measured as fast as a table of 37 handler functions (0.90 to 1.03 times the table's time on the benchmark set), and it has a skip cache, which pays: 1.00 to 1.51 times fewer instructions (figures in [benchmarks.md](benchmarks.md#c)). The cache has 256 entries, found by the skip's start address (its two bytes XORed together), and is in the `b8s` struct, outside the 64 KB. Only skips that start in the program text are kept, so the line buffer never needs it emptied.

**Memory map.** The machine is the 64 KB one of this spec, the array `m` in the `b8s` struct; a B8Script address is an index into it. The map is the Windows build's (Appendix E), with the constants in `b8s.h`:

| Item | Hex | Unsigned | Signed |
|---|---|---|---|
| Unused, all zero (undefined words point here) | 0000h | 0 | 0 |
| The events' three return points | 0010h, 0011h, 0012h | 16, 17, 18 | 16, 17, 18 |
| Letter page: A–Z at +00h, a–z at +40h | 0100h | 256 | 256 |
| Error event cell (`[0`) | 013Eh | 318 | 318 |
| Break, end and idle event cells (`[1`, `[2`, `[3`) | 0174h, 0176h, 0178h | 372, 374, 376 | 372, 374, 376 |
| Held key | 017Ah | 378 | 378 |
| Heap pointer cell | 017Ch | 380 | 380 |
| `n~?` line buffer (127 characters and CR) | 0180h | 384 | 384 |
| Program text | 0200h | 512 | 512 |
| Heap limit | FF00h | 65280 | −256 |

The three return points are addresses, not code: when the interpreter reaches one (a body of `[1`, `[3` or `[2` returning), it does what the assembly builds' stubs do. The memory at them stays zero. A program can be up to 64,763 bytes, which leaves room for its NUL and the two system cells. An undefined word's cell holds 0: a checked build stops with `U` at the call, an unchecked one goes to address 0, reads its NUL and ends.

**Stacks.** Both are outside the 64 KB, in the struct: 256 cells of data stack and 256 entries of return stack. A checked build stops with `S` or `R` past 250 and with `s` or `r` on an underflow; in an unchecked build the stack pointers are bytes, so a stack that overruns wraps round inside its own array, and nothing outside the struct is touched.

**The host's callbacks** are a `b8s_host` struct, given to `b8s_init()`. Each gets the host's own `ctx` pointer.

| Callback | Required | What it does |
|---|---|---|
| `emit(ctx, c)` | Yes | Prints a byte |
| `key(ctx, why)` | Yes | A key without waiting: 1 to 255, 0 for none, or `B8S_EOF` (−1) at the end of redirected input, and for a 00h byte in it. After `B8S_EOF` the core doesn't call `key` for a read again: every read after the end gives the end too, as the spec says, whatever the host would give. `why` says what the look is for (below) |
| `ms(ctx)` | No | The time in milliseconds, for `n?` and the wait after Ctrl-C. It may wrap. With none, each look at the keyboard counts as a millisecond |
| `errc(ctx, c)` | No | Prints a byte of the error report. With none, the report goes through `emit` |
| `cls`, `eol`, `cursor(ctx, show)`, `at(ctx, row, col)` | No | The console escapes, for a screen without ANSI, as the `ANSI = 0` builds have: clear the screen, clear to the end of the line, cursor on (1) or off (0), and cursor to a row and column (cells from 0). With none, each sends its ANSI sequence through `emit` |
| `mcode(s, addr)` | No | `` ` `` executing: the host's own code for the address (below) |
| `redirected` | (a flag) | 1 when the input is a file or a pipe, so `n~?` doesn't echo it |

`why` is one of:

| `why` | When | What the host does |
|---|---|---|
| `B8S_POLL` (0) | The break poll, while the program is busy | Returns a waiting key or 0 at once. With redirected input, returns 0: the poll never reads that input |
| `B8S_SECOND` (1) | The wait of about 250 ms for a second key after Ctrl-C | The same. It may sleep a millisecond |
| `B8S_TIMED` (2) | `n?`, or `0?` with `[3` set | A key, or 0. It may wait up to a millisecond for one |
| `B8S_BLOCK` (3) | `0?` and `n~?` | A key, or 0. It may wait longer (the runner waits up to 50 ms), as the interpreter will only ask again |

The callbacks never wait for long: a `?` that waits is a state of the interpreter, and each look at the keyboard is one step. So a host that runs a few steps at a time keeps control while the program waits for a key.

**The interface.**

| Function | What it does |
|---|---|
| `b8s_init(s, host)` | Clears the machine and keeps the callbacks |
| `b8s_load(s, text, len)` | Clears the memory, the stacks and the events, copies the text to 0200h with a NUL after it, starts the heap after the NUL and writes the heap limit in its first cell and the version-and-flags cell (0060h, plus 1 when checked) in its second. Returns 0, or −1 if the text doesn't fit |
| `b8s_run(s)` | Runs until the program ends (`B8S_END`) or the host stops it (`B8S_STOPPED`) |
| `b8s_steps(s, n)` | Runs at most n steps (a command, or one look while `?` waits) and returns `B8S_MORE` if there is more to do |
| `b8s_break(s)` | The break key was pressed. Safe from a signal or an interrupt handler, and from the key callback |
| `b8s_stop(s)` | Makes `b8s_run()` or `b8s_steps()` return `B8S_STOPPED` at the next step, with nothing run: no report, no `[2`. Calling again carries on |
| `b8s_push(s, v)`, `b8s_pop(s)` | The data stack, for the host's own code |

After the end, `s->err` holds the error's letter, `B` for a break, or 0.

**Embedding.** Allocate a `b8s` (66,824 bytes on x86-64; usually static), fill in a `b8s_host`, then `b8s_init()` and `b8s_load()`. A host with its own main loop calls `b8s_steps()` with a few thousand steps each time round, as the Arduino example does; a host with nothing else to do calls `b8s_run()`. `b8s.h` can be included from C++.

**The break key.** The core never takes a 03h from `key` as the break key: the host calls `b8s_break()` for it, from wherever the key arrives (a signal, a console event, a 03h on a serial port). That sets a flag, which the core checks at every word call, block entry, true `)` and `{`; at one of those in 256 it also calls `key` with `B8S_POLL`, and holds a key other than Ctrl-C, as the assembly builds do. The second key and `[1` work as the spec says. An unchecked build prints nothing when it is stopped.

**Events.** Every build has `[1`, `[2` and `[3`, and the checked one `[0`. `[0` doesn't run for an error inside its own text (from its first character to its `]`). `[3` runs whenever `0?` finds no key and the cell is set; with redirected input that is never, since `0?` reads the next byte, or 0 at the end. Unlike the Windows build, `[3` doesn't depend on the input being a console: a host that never returns 0 for a waiting look never runs it.

**The runner.** `b8s PROG.B8S` reads the file, runs it and exits: 0 at the end, 1 if the program was stopped by an error or a break, 2 if there is no file name or the file can't be read or doesn't fit. At a terminal the keys are read raw and unechoed (termios on POSIX, the console in virtual-terminal input mode on Windows), and Ctrl-C is one of them: it calls `b8s_break()`. When the input is a file or a pipe, `?` and `n~?` read its bytes instead, as the spec's redirected input: every byte data, 03h too; no echo from `n~?`; 0 at the end, and address 0 from `n~?`. A 00h byte in the input is the end of it too, for good: the runner gives `B8S_EOF` for it, and the core then asks for no more input. Ctrl-C at the terminal still breaks then, as a signal (SIGINT, or the console's Ctrl-C event). The output is buffered and written out whenever the program looks at the keyboard; a checked build's report goes to standard error. On Windows the output's console mode is set to 7, as in Appendix E, and `n?` waits on a high-resolution timer. The terminal's settings are put back at the end.

**The Arduino example,** `examples/B8SSerial/B8SSerial.ino`, runs a program held in flash over the serial port, at 115200 baud: Tiny BASIC, in `program.h`, which `b8s2h.py` makes from a `.B8S` (`python3 b8s2h.py PROG.B8S examples/B8SSerial/program.h`). A 03h from the port calls `b8s_break()`; `loop()` runs 2,000 steps each time; when the program ends, a key runs it again. It needs a board with about 70 KB of RAM free: the Pico (264 KB) or the ESP32. It builds with the arduino-pico core for the Pico (77 KB of RAM used, 63 KB of flash) and hasn't been run on a board or built for the ESP32.

**Machine-code contract.** The core can't run machine code: its 64 KB is an array, not the CPU's memory. So `` ` `` means the host's own code. If the host gives an `mcode` callback, `` ` `` pops the address and calls it with it; the callback may use `b8s_push()` and `b8s_pop()`, and read and write `s->m`. What an address means is up to the host: it can look at `s->m[addr]`, the bytes the hex loader stored there (with C9h after them, as in Appendix E and the web player). With no callback, a checked build stops with `U` at the `` ` ``, with the address left on the stack, and an unchecked build drops the address. The runner and the Arduino example give none.

**Limits.**

- It needs the exact-width types `uint8_t`, `uint16_t` and `uint32_t`, which C99 makes optional but every compiler for these targets has.
- The `b8s` struct holds the whole 64 KB, so parts with less RAM (the ATmega328P's 2 KB) can't run it.
- There is only the runner: no prompt, line editor or screen editor.

**Speed and size.** The eight runs of [benchmarks.md](benchmarks.md#c) take 0.3 to 5.4 ms on an x86-64 machine, 300 to 360 times as fast as `ref.py`; checked is 1.0 to 1.2 times slower. The core is 6,795 bytes of code unchecked and 7,856 checked for x86-64 at `-Os` (10,134 and 12,320 at `-O2`), and 4,980 and 5,712 for the ARM Cortex-M0+ (`arm-none-eabi-gcc -Os -mthumb`). These are host measurements, not comparable with the 8-bit builds' cycle counts.

[↑ Back to top](#implementing-b8script)
