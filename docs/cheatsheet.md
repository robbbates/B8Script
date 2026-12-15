# B8Script Cheat Sheet

`( before -- after )`, top of the stack on the right; `R:` the return stack. Cells are 16 bits; 0 is false, anything else true; comparisons give −1 or 0. Full rules: [b8script.md](b8script.md).

| Char | Does | Effect | | Char | Does | Effect |
|---|---|---|---|---|---|---|
| `0`–`9` | Decimal number | `( -- n )` | | `a`–`z` | Variable's address | `( -- addr )` |
| `+` `-` `*` | Add, subtract, multiply | `( a b -- n )` | | `@` `!` | Fetch, store a cell | `( addr -- n )` `( n addr -- )` |
| `/` | Divide: quotient, remainder on top | `( a b -- q r )` | | `,` `.` | Fetch (0–255), store a byte | `( addr -- c )` `( c addr -- )` |
| `&` `\|` | AND, OR | `( a b -- n )` | | `^` | Add to a cell, leave the sum | `( n addr -- new )` |
| `~` | Negate (`5~` is −5) | `( n -- -n )` | | `_` | Move heap top by n, leave the old top | `( n -- addr )` |
| `<` `=` `>` | Signed compare | `( a b -- flag )` | | `"` | Address of the inline string | `( -- addr )` |
| `:` | Dup | `( a -- a a )` | | `$` | Print a string, with escapes | `( addr -- )` |
| `;` | Drop | `( a -- )` | | `'` | Print a character | `( c -- )` |
| `%` | Swap | `( a b -- b a )` | | `#` | Print signed decimal | `( n -- )` |
| `{` | To the return stack | `( a -- )` R:`( -- a )` | | `?` | n>0: key in ≤n ms, or 0, and the ms left (0 if no key). 0: wait for a key `( 0 -- c )`. 0 at a redirected input's end | `( n -- c rest )` |
| `}` | From the return stack | `( -- a )` R:`( a -- )` | | `n~?` | Read a line (ends in CR); 0 at the input's end | `( -n -- addr )` |
| `(` | Enter if true, else skip | `( flag -- )` | | `[X` `]` | Define word X; return | |
| `)` | Repeat if true | `( flag -- )` | | `[x` | Body's address into variable x | |
| `)(` | Else / next case: runs if the block before didn't complete | `( -- )` | | `[ ` | Push the body's address | `( -- addr )` |
| `\` | Leave block or word if true | `( flag -- )` | | `A`–`Z` | Call a word | |
| `` ` ``hex | Load bytes, write RET | `( addr -- addr' )` | | `` ` `` | Run machine code | `( addr -- )` |

Space, control characters and DEL are ignored; NUL ends the program. Two numbers need a space: `5 3~`. `) (` with a space is **not** an else.

**Events** ([all the rules](b8script.md#events)): `[0 …]` runs on an error `( addr code -- )` (checked builds); `[1 …]` on Ctrl-C, and leaves a flag (0 ends the program); `[2 …]` at every ending; `[3 …]` over and over while `0?` waits. `[2]` clears one. **The heap limit** is in the first heap cell at the start of a run: `0_@`.

**String escapes** (inside `"…"`, decoded by `$`)

| Escape | Gives | | Escape | Gives |
|---|---|---|---|---|
| `/;` | New line (CR LF, as `/M/J`) | | `/{` | Clear the screen, cursor home |
| `//` `/"` | A slash, a quote | | `/}` | Clear to the end of the line |
| `/@`–`/_` | Control codes 00h–1Fh (`/[` ESC) | | `/~` | Cursor to row, col: `r c"/~"$` |
| `/a`–`/z` | That variable, as `#` prints it | | `/\|` `` /` `` | Show, hide the cursor |

**Error letters** (checked builds: `X` and the place as a byte offset, as `X1234`, or in full, `Err X @ line,col` then the stacks; `b8sloc.py NAME 1234` finds the offset's line)

| | | | | | |
|---|---|---|---|---|---|
| `S` `s` | Data stack over, underflow | `H` | Heap past its limit | `W` | `[` not before a letter, space or 0–3 |
| `R` `r` | Return stack over, underflow | `O` | Store outside the program | `X` | Byte 80h–FFh outside a string |
| `U` | Undefined word | `Q` | Missing closing quote | `Z` | Divide by zero |
| `N` | Brackets unbalanced or mismatched | `B` | Break key (Ctrl-C) | | |

**Ten common idioms** (more, and ready-to-paste kits, in [idioms.md](idioms.md))

| Job | Code | | Job | Code |
|---|---|---|---|---|
| If-else | `flag( then 0)( else 0)` | | Add 1 to i | `1i^;` (`1i^` keeps the new value) |
| Count 1 to 10 | `1i! 1( i@# 1i^ 11<)` | | Store and keep | `:x!` |
| Count down n to 1 | `n 1( :# 1-: );` | | Not equal, in a test | `a@b@-(` |
| Case ladder | `v :1=( ; one 0)(`<br>`   :2-\ ; two 0)(`<br>`   ; other 0)` | | NOT a flag | `0=` |
| Quotient, remainder | `/;` and `/%;` | | Over, rot | `{:}%`, `{%}%` |

Comment: `"text";`. Kit letters: `M` mod, `R` random, `K` key and seed, `L` new line, `Y` cursor ([all of them](idioms.md#kit-letters)).
