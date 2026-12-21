# B8S Lite (experimental)

**B8S Lite is experimental**: a 512-byte interpreter for a subset of B8Script, for the Z80 under CP/M 2.2.
**Rule: every B8S Lite program runs unchanged on B8Script (not the other way round).**
So Lite may leave a command out, but a command it keeps must do what the spec says, for every value a Lite program
may give it. Lite shows how small an interpreter can be when it checks nothing and leaves out everything a program can
write another way.
It is not one of the five B8Script builds: it is not part of the full interpreter test run, and the spec doesn't cover
it beyond the rule above. Its programs are in the top-level [`lite/`](../../../lite/).
Proper code is assumed: nothing is checked.

Run on CP/M: `LITE NAME.B8S`

## Commands

| | | | |
|---|---|---|---|
| `0`-`9` number | `a`-`z` variable's address | `A`-`Z` call word | `[X ... ]` define word X (`[x` stores the body's address in variable x) |
| `+ - * & \|` | `< = >` signed, true is -1 | `: ; %` dup, drop, swap | `{ }` to / from the return stack |
| `@ !` fetch, store a cell | `, .` fetch (0-255), store a byte | `( )` enter if true, repeat if true | `)(` else |
| `"..."` push the text's address | `$` print it (escapes below) | `#` print signed | `'` print the character c ( c -- ) |
| `/` divide ( a b -- q r ), operands 0 to 32767 only | `1?` ( 1 -- key 1 ) or ( 1 -- 0 0 ), never waits | `` ` `` call machine code ( addr -- ) | |

**`/` takes operands 0 to 32767 only.** Lite's divide is unsigned and B8Script's is signed; they agree only when
neither operand is negative. The remainder is left on top. Dividing by 0 is unsafe, as in B8Script.

To divide negative numbers, use this word, `D` ( a b -- q r ). It matches B8Script's `/` (truncates toward zero,
the remainder takes a's sign) except for −32768, which proper code doesn't divide. It uses variables a, b, s and t.

    [D b!a! a@0<s! b@0<t! s@(0a@-a! 0) t@(0b@-b! 0) a@b@/ s@(0%- 0) % s@t@=0=(0%- 0) %]

## What Lite leaves out

What a Lite program writes in place of each B8Script command that Lite lacks:

| B8Script | In Lite |
|---|---|
| `x~` | `0 x-` |
| `n a^` | `:{@+:}!`, or `a@n+a!` when the sum is dropped |
| `f\` | the rest of the block goes into `f0=( ... 0)( ... 0)`, each branch leaving the loop's flag |
| `0?` | the word K: define `[K0 1(;1?;:0=)]` and write `K` ( -- key ) |
| `[` and a space | `[x ... ]` then `x@`, with a variable x that is free. A letter must follow every `[` |
| `/;` and `/a` to `/z` in a string | `/M/J`, and the string split around `x@#` |
| `n_` | `h@%h@+h!`, over a space the program sets aside: a string run once at the top level, or the memory past the end of its text (CORPUS.md shows both) |
| `n~?` | a word that reads a line a key at a time into such a space |
| `/` with a negative operand | the word D, above |

Lite has no events, no console escapes, no hex load and no timed key read; a program that needs one of them can't be
written for Lite.

## Its limits

A Lite program keeps to these, as nothing checks them.

**Escapes.** In a string, `/` + c prints c with bit 6 cleared. Use only `/@` to `/_` (00h to 1Fh: `/M/J` is a
new line, `/[` is ESC), `//` (a slash) and `/"` (a quote). Every other `/` form runs differently on B8Script:
`/;` is a new line there, `/a` to `/z` print a variable, and `` /{ /} /| /` /~ `` are console escapes.

**Don't print FEh or FFh** with `'` or `$`: Lite prints with BDOS 6, which reads them as key calls, as B8Script's
CP/M builds do. On CP/M 2.2 only FFh is a key call; CP/M 3 also takes FDh and FEh.

**The return stack holds 64 entries.** A block entered, a word call and a value parked with `{` take one each.
Nothing checks it: entries past the 64th run down into the variables, z first.

Ctrl-C ends a program, but only where it calls `1?`: nothing else looks at the keyboard.
`?` takes 1 only.
Follow `` ` `` with a space: in B8Script a hex digit after it loads hex.

## Files

- `lite.asm` the source (asm80 syntax); `build.sh` assembles it to `LITE.COM` and
  checks the two layout rules (the dispatch table's two pieces are at 20Ah and 2F1h, where the
  dispatch loop looks for them; every handler they point to starts in that same page).
- `run.py` a small CP/M model on the `z80` emulator package; `tests.py` the tests, each run on
  `ref.py` too, which must give the same (known differences are listed at the end of its output).
- `cpmtest.py` runs a few programs on real CP/M 2.2 in z80pack's cpmsim (see `cpmsim.py`).
- `corpus.py` counts what each program in `games/` and `programs/` uses that Lite lacks; `CORPUS.md` has the result.
  The programs rewritten for Lite are in the top-level [`lite/`](../../../lite/), at the same paths as their originals;
  `corpus.py --run` checks each against its original on `ref.py`.

Setup: `npm i -g asm80` and `pip install z80` (add `--break-system-packages` if pip asks).
Then: `bash build.sh && python3 tests.py` (prints `bad: 0` when all pass; `-v` lists them).

## Size

`LITE.COM` is 512 bytes, the hard limit, and 508 of them are used: 486 of code and 22 of dispatch table. 4 bytes are
spare, as two gaps inside the file: the table's last piece must be its last 15 bytes, so nothing is spare at the end.

Memory: the letters' cells are in 300h-3FFh, the return stack is 400h-47Fh, and the program text starts at 480h.
