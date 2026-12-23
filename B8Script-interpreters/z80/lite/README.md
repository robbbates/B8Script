# B8S Lite (experimental)

**B8S Lite is experimental**: a 768-byte interpreter for a subset of B8Script, with a line editor, for the Z80
under CP/M 2.2.
**Rule: every B8S Lite program runs unchanged on B8Script (not the other way round).**
So Lite may leave a command out, but a command it keeps must do what the spec says, for every value a Lite program
may give it. Lite shows how small an interpreter can be when it checks nothing and leaves out everything a program can
write another way.
It is not one of the five B8Script builds: it is not part of the full interpreter test run, and the spec doesn't cover
it beyond the rule above. Its programs are in the top-level [`lite/`](../../../lite/).
Proper code is assumed: nothing is checked.

Run on CP/M: `LITE NAME.B8S`, then G and Return. Lite starts in [its editor](#the-editor) with the file as the program.

## Commands

| | | | |
|---|---|---|---|
| `0`-`9` number | `a`-`z` variable's address | `A`-`Z` call word | `[X ... ]` define word X (`[x` stores the body's address in variable x) |
| `+ - * & \|`, `~` negate | `< = >` signed, true is -1 | `: ; %` dup, drop, swap | `{ }` to / from the return stack |
| `@ !` fetch, store a cell; `^` add to a cell ( n addr -- new ) | `, .` fetch (0-255), store a byte | `( )` enter if true, repeat if true | `)(` else |
| `"..."` push the text's address | `$` print it (escapes below) | `#` print signed | `'` print the character c ( c -- ) |
| `/` divide ( a b -- q r ), operands 0 to 32767 only | `n?` wait up to n ms for a key ( n -- key rest ), or ( n -- 0 0 ) if none came; `0?` wait for a key ( 0 -- key ) | `n?` with n below 0: read a line ( n -- addr ) | `` ` `` call machine code ( addr -- ) |

**`/` takes operands 0 to 32767 only.** Lite's divide is unsigned and B8Script's is signed; they agree only when
neither operand is negative. The remainder is left on top. Dividing by 0 is unsafe, as in B8Script.

To divide negative numbers, use this word, `D` ( a b -- q r ). It matches B8Script's `/` (truncates toward zero,
the remainder takes a's sign) except for −32768, which proper code doesn't divide. It uses variables a, b, s and t.

    [D b!a! a@0<s! b@0<t! s@(a@~a! 0) t@(b@~b! 0) a@b@/ s@(~ 0) % s@t@=0=(~ 0) %]

## The editor

Lite starts in the editor, and a program that ends comes back to it. The editor is a menu: a line typed at it is one
letter, with a line number after it where one is wanted, and Return. There is no prompt. Nothing typed at the menu is
B8Script: a program is put in with `I` and run as a whole with `G`.

| Line | What it does |
|---|---|
| `I`n | Puts lines in before line n; `I` alone, or a number past the end, adds them at the end. Every line typed from then on goes in, each after the last, until an empty line, which goes back to the menu |
| `D`n | Takes line n out; `D` alone does nothing |
| `L`n | Lists from line n, each line with its number: `L1` lists it all, and `L` alone lists nothing. Any key ends the list |
| `G` | Runs the program |
| `W` | Writes the file. Prints `?` if it can't |
| Ctrl-C, as the first key of a line | Leaves, to CP/M |

- The letter may be small or a capital. Any other line does nothing.
- **The file is the one named on the command line.** It is the program to start with, and `W` writes to it. With no
  such file there is no program, and `W` makes the file. To work on another file, or to start a new program, start
  Lite again with its name.
- **`W` deletes the old file first.** If the directory or the disk is full it prints `?`: the text is still in memory,
  but the file is gone or short. Take lines out until it fits, and write again.
- Every line is typed through CP/M's own line input (BDOS 10), so its keys work: Backspace and DEL take out the last
  character, ^U and ^X drop the line, ^R types it again. A Ctrl-C as the first key of a line goes back to CP/M from
  inside BDOS 10, at the menu and while lines are being put in. Nothing asks first: a program that was not written
  is lost.
- Lines are counted, not numbered: the text holds no line numbers, and the list shows each line's place. To change a
  line, take it out and put it in again.
- A typed line holds 232 characters (`build.sh` prints the number: it comes from a byte of the file, to save three).
  A program line can be all text, and may start with a digit or a letter of the menu.
- The text ends at the file's first ^Z, and a last line with no CR LF is given one.
- `W` ends the text with a ^Z, as a CP/M text file ends, and a NUL after it, where B8Script stops (it takes a ^Z as a
  space). What follows them in the file's last record is whatever was in memory. It is not part of the text.
- Every `G` starts with both stacks empty. The words and the variables are as the last run left them.
- A Ctrl-C while a program runs comes back to the menu, but only where the program waits in `n?`.
- Putting a line in is slow in a long program: every character moves the rest of the text up one place. A
  100-character line takes about a second for each 1,000 characters after it (4 MHz). Adding at the end, taking a
  line out and listing are quick.
- The lines of a program are stored with CR LF between them. The interpreter steps over them as B8Script does: a
  number ends at a line end, a block or a word may run over several lines, and `)` then `(` on the next line is not
  an else.

## What Lite leaves out

What a Lite program writes in place of each B8Script command that Lite lacks:

| B8Script | In Lite |
|---|---|
| `( ... f\ rest flag)` | `( ... f( 0 0)( rest flag 0))`: the rest of the block is an else, and both branches leave the loop's flag. After a `)`, write `) (`, with a space, as `)(` is an else |
| `[` and a space | `[x ... ]` then `x@`, with a variable x that is free. A letter must follow every `[` |
| `/;` and `/a` to `/z` in a string | `/M/J`, and the string split around `x@#` |
| `n_` | `h@%h^;`, with h in the memory past the end of the program's text: put the main program in a word, M, and end the text with `""160+h! M` |
| `/` with a negative operand | the word D, above |
| `r@256/;` with r below 0 | `r1+, r,( r@0<- 0)`: the cell's second byte, plus one when r is below 0 and its low byte isn't 0, as B8Script's `/` truncates toward zero |

**Why 160 past the end.** `""` is an empty string at the end of the text. A CP/M file is loaded in records of 128
bytes, so up to 127 more bytes can follow the text, and 160 clears them. Don't keep data in a string of the program:
the text ends at the first NUL in it, so `L` would stop there and `W` would write a file cut short, and a quote
stored there would end the string early at the next `G`.

Lite has no events, no console escapes and no hex load. On an ANSI terminal a program can send the terminal's codes
itself (`"/[[H/[[J"$` clears the screen; `/[` is ESC), and a word that waits with `1?` can count the time as an idle
event would. [`CORPUS.md`](CORPUS.md) shows both, and every program written for Lite uses the forms above.

## Its limits

A Lite program keeps to these, as nothing checks them.

**Escapes.** In a string, `/` + c prints c with bit 6 cleared. Use only `/@` to `/_` (00h to 1Fh: `/M/J` is a
new line, `/[` is ESC), `//` (a slash) and `/"` (a quote). Every other `/` form runs differently on B8Script:
`/;` is a new line there, `/a` to `/z` print a variable, and `` /{ /} /| /` /~ `` are console escapes.

**Don't print FEh or FFh** with `'` or `$`: Lite prints with BDOS 6, which reads them as key calls, as B8Script's
CP/M builds do. On CP/M 2.2 only FFh is a key call; CP/M 3 also takes FDh and FEh.

**The return stack holds 64 entries.** A block entered, a word call and a value parked with `{` take one each.
Nothing checks it: entries past the 64th run down into the variables, z first.

**`?` has B8Script's three forms, with these differences.**

- **Above 0**, `n?` waits up to about n ms. Each ms is one look at the keyboard and a fixed delay, which with the
  BDOS call comes to about a ms on a 7.4 MHz Z80 and nearly twice that at 4 MHz. So `1?` looks once and waits a ms
  if there is no key.
- **`0?`** waits with no limit, looking once a ms.
- **Below 0**, it reads a line with CP/M's line input, as the editor does, and leaves the line's address; the text
  ends with a CR. The count is not used: a line holds up to 232 characters, where B8Script stops at the count (and
  at 127), so a program must not count on the line being short. What follows the CR in memory is left over from
  earlier lines, on both, and differs. Return moves the cursor to a new line, so a program that prints one of its own
  after the line, as B8Script needs, leaves an empty line on Lite. A Ctrl-C as the line's first key leaves to CP/M, as
  it does in the editor. The line is kept until the next line read.

Ctrl-C stops a program and comes back to the editor, but only where the program waits in `?`: nothing else looks
at the keyboard.
A `^Z` can't be in a program's file: the text ends there.
Follow `` ` `` with a space: in B8Script a hex digit after it loads hex.

## Files

- `lite.asm` the source (asm80 syntax); `build.sh` assembles it to `LITE.COM` and
  checks the layout rules (the dispatch table's two pieces are at 0Ah and F1h of the file's last page, where the
  dispatch loop looks for them; every handler they point to starts in that same page).
- `run.py` a small CP/M model on the `z80` emulator package, with a disk of files and BDOS 10; `tests.py` the
  interpreter's tests, each run on `ref.py` too, which must give the same (known differences are listed at the end of
  its output); `edtests.py` the editor's tests.
- `cpmtest.py` runs the editor, `?`'s forms and some of the programs in `lite/` on real CP/M 2.2, in z80pack's cpmsim
  (see `cpmsim.py`), and compares them with `run.py`'s model.
- `corpus.py` counts what each program in `games/` and `programs/` uses that Lite lacks; `CORPUS.md` has the result.
  The programs rewritten for Lite are in the top-level [`lite/`](../../../lite/), at the same paths as their originals;
  `corpus.py --run` checks each against its original on `ref.py`, and `--depth` measures their stacks and memory.

Setup: `npm i -g asm80` and `pip install z80` (add `--break-system-packages` if pip asks).
Then: `bash build.sh && python3 tests.py && python3 edtests.py` (each prints `bad: 0` when all pass; `-v` lists them).

## Size

`LITE.COM` is 768 bytes, the hard limit, and every one is used: 746 of code and 22 of dispatch table.

Memory: the typed line is in 400h-4FFh, the letters' cells are in 500h-5FFh, the return stack is 600h-67Fh, and the
program text starts at 680h.
