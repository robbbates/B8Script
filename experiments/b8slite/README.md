# B8S Lite

A tiny interpreter for a subset of B8Script, for the Z80 under CP/M 2.2.
**Rule: every B8S Lite program runs unchanged on B8Script (not the other way round).**
Proper code is assumed: nothing is checked.

Run on CP/M: `LITE NAME.B8S`

## Commands

| | | | |
|---|---|---|---|
| `0`-`9` number | `a`-`z` variable's address | `A`-`Z` call word | `[X ... ]` define word X (`[x` stores the body's address in variable x) |
| `+ - &` | `< = >` signed, true is -1 | `: ; %` dup, drop, swap | `{ }` to / from the return stack |
| `@ !` fetch, store a cell | `( )` enter if true, repeat if true | `)(` else | `#` print signed |
| `"..."` push the text's address | `$` print it (`/` + c prints c with bit 6 cleared: `/M/J` is a new line) | `1?` ( 1 -- key 1 ) or ( 1 -- 0 0 ), never waits | `` ` `` call machine code ( addr -- ) |

Not in Lite, and emulated instead: `0?` (loop on `1?`), `|` (a+b-(a&b)), `~` (`0 x-`),
`,` (`@255&`), `'` (overwrite a one-character string with c+8704 and `$` it), `^`, `\`.
Follow `` ` `` with a space: in B8Script a hex digit after it loads hex.

## Files

- `lite.asm` the source (asm80 syntax); `build.sh` assembles it to `LITE.COM` and
  checks the two layout rules (every handler TABLE points to starts in one page;
  TABLE does not cross a page).
- `run.py` a small CP/M model on the `z80` emulator package; `tests.py` the tests.

Setup: `npm i -g asm80` and `pip install z80` (add `--break-system-packages` if pip asks).
Then: `bash build.sh && python3 tests.py` (prints `bad: 0` when all pass; `-v` lists them).

## Size

528 bytes as handed over. The goal is **512 or less** (a hard limit).
