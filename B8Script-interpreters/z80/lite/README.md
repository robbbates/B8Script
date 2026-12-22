# B8S Lite (experimental)

**B8S Lite is experimental**: a very small interpreter for a subset of B8Script, with a line editor, for the Z80
under CP/M 2.2.
**Rule: every B8S Lite program runs unchanged on B8Script (not the other way round).**
So Lite may leave a command out, but a command it keeps must do what the spec says, for every value a Lite program
may give it. Lite shows how small an interpreter can be when it checks nothing and leaves out everything a program can
write another way.
It is not one of the five B8Script builds: it is not part of the full interpreter test run, and the spec doesn't cover
it beyond the rule above. Its programs are in the top-level [`lite/`](../../../lite/).
Proper code is assumed: nothing is checked.

Run on CP/M: `LITE NAME.B8S`, then ^G and Return. Lite starts in [its editor](#the-editor) with the file as the program.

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

## The editor

Lite starts in the editor, and a program that ends comes back to it. There is no prompt. It is the
[line editor of B8Script's Z80 builds](../../README.md#the-z80-line-editor-editor--1), with the line typed through
CP/M's own line input (BDOS 10). Type a line and press Return:

| You type | What happens |
|---|---|
| `n text` | The text goes in as line n, and the lines from n on move down. A number past the end, or 0, adds the line at the end |
| `n` | Line n is taken out |
| anything else | It runs at once. Start such a line with a space if it would begin with a digit |

A line that ends with a command key is a command. Press Return after the key: BDOS 10 hands over nothing before that.
It shows the key as `^G`.

| Line | What it does |
|---|---|
| ^G | Runs the program |
| `n`^L | Lists from line n, or all of it with no number, each line with its number. Any key holds the list until the next key; Ctrl-C ends it |
| ^O, `name`^O | Reads the file of that name, or the same file as last time |
| ^W, `name`^W | Writes to that file, or the same file as last time |
| ^N | New: no program |
| Ctrl-C, as the first key of a line | Leaves, to CP/M |

- **The keys differ from B8Script's editor where BDOS 10 keeps a key for itself.** It uses ^R (types the line again), ^X
  and ^U (drop the line), ^E, ^H and ^P, so reading is ^O here, and leaving is BDOS 10's own Ctrl-C. Nothing asks
  first: a Ctrl-C on an empty line loses a program that was not written. Backspace and DEL take out the last
  character. There are no arrow keys in the line and no ^E to change a line: take the line out and type it again.
- Lines are counted, not numbered, as in B8Script's editor. A typed line holds 124 characters, the line number
  included. The one character after the line number is not stored, whatever it is: type a space there.
- The file named on the command line is the program to start with, and the name ^O and ^W use until another is
  typed. With no such file there is no program. A name is up to 8 characters, a dot and up to 3 more, on the drive the
  command line named, and is put in capitals. Nothing checks it: a longer name breaks the file commands.
- The text ends at the file's first ^Z, and a last line with no CR LF is given one. ^W pads the last record with ^Z.
- **^W keeps the old file when the write fails.** It writes `NAME.$$$`, and only when every write and the close went
  well does it delete the old file and give `NAME.$$$` its name. If the disk or the directory is full it prints `?`,
  deletes `NAME.$$$`, and the old file and the text in memory stay as they were. So the disk needs room for the old
  file and the new one together.
- **What lasts from line to line:** the program, the words, the variables and the data stack. The return stack starts
  empty for every line. A Ctrl-C that stops a program empties the data stack. A word's address points into the
  program text, so run the program again after editing it.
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

Ctrl-C stops a program and comes back to the editor, but only where the program calls `1?`: nothing else looks at
the keyboard.
A `^Z` can't be in a program's file: the text ends there.
`?` takes 1 only.
Follow `` ` `` with a space: in B8Script a hex digit after it loads hex.

## Files

- `lite.asm` the source (asm80 syntax); `build.sh` assembles it to `LITE.COM` and
  checks the layout rules (the dispatch table's two pieces are at 0Ah and F1h of the file's last page, where the
  dispatch loop looks for them; every handler they point to starts in that same page).
- `run.py` a small CP/M model on the `z80` emulator package, with a disk of files and BDOS 10; `tests.py` the
  interpreter's tests, each run on `ref.py` too, which must give the same (known differences are listed at the end of
  its output); `edtests.py` the editor's tests.
- `cpmtest.py` runs a few programs on real CP/M 2.2 in z80pack's cpmsim (see `cpmsim.py`).
- `corpus.py` counts what each program in `games/` and `programs/` uses that Lite lacks; `CORPUS.md` has the result.
  The programs rewritten for Lite are in the top-level [`lite/`](../../../lite/), at the same paths as their originals;
  `corpus.py --run` checks each against its original on `ref.py`.

Setup: `npm i -g asm80` and `pip install z80` (add `--break-system-packages` if pip asks).
Then: `bash build.sh && python3 tests.py && python3 edtests.py` (each prints `bad: 0` when all pass; `-v` lists them).

## Size

`LITE.COM` is 1,024 bytes, and 881 of them are used: 859 of code and 22 of dispatch table. 143 bytes are spare: 142
in one gap ahead of the interpreter, and 1 before the table's last piece, which must be the file's last 15 bytes.
About 373 of the 881 are the editor and its file commands. **The limit set for Lite is 768 bytes, and this is 113 over it.**

Memory: the letters' cells are in 500h-5FFh, the typed line is in 600h-67Fh, the return stack is 680h-6FFh, and the
program text starts at 700h. The working copy of the file's FCB is at 0080h.
