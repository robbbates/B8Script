# The corpus on B8S Lite

What B8S Lite lacks, for every `.B8S` in `games/` and `programs/`. The tables are `corpus.py`'s output.
The top-level [`lite/`](../../../lite/) holds the programs that can work on Lite, rewritten for it, at the same paths
as their originals.

- **as is**: none of the forms Lite lacks; it should run on Lite unchanged.
- **easy**: only forms with a direct emulation in Lite (below).
- **hard**: a form with none: a console escape, an event, a hex load. Most of these are rewritten too, with stand-ins
  (The hard ones, below).

The counts are of uses in the text, read as the interpreter reads it (strings are stepped over; only their escapes
count). A `/` with an operand below 0 is missing from Lite too, but the text can't show it: Dividing, below, says
which programs have one.

## The emulations

| B8Script | In Lite |
|---|---|
| `( ... f\ rest flag)` | `( ... f( 0 0)( rest flag 0))`: the rest of the block is the else, and both branches leave the loop's flag |
| `/;` in a string | `/M/J` |
| `"... /x ..."$` | `"... "$ x@# " ..."$` |
| `n_` | `h@%h^;`, with h the first free byte past the end of the text (below) |
| `[ ... ]` (`[` and a space) | `[x ... ] x@`, with a variable x that is free |
| `x 256/;` with x below 0 | the high byte, from a cell in memory (Dividing, below) |

In the first, `( 0 0)( ... 0)` leaves two values: the flag that ends the loop, and the 0 that the if's own `)`
takes. Where it follows a `)`, it is written `) (`, with a space, as `)(` would make it an else.

**Space for `_`.** Lite has no heap. A program takes its space from the memory past the end of its text, which is
free on Lite, and on B8Script is the program's own (the spec counts memory above the heap top, up to the limit, as
the program's). The main program is a word, M, and the text ends with

    ""160+h! M

`""` is an empty string, so its address is the end of the text, give or take the few characters after it. The 160
clears what follows: those characters, and the rest of a CP/M file's last 128-byte record, which is loaded with the
text. The main program is a word so that it runs after h is set, with nothing but its call at the end. Lite can't read
the memory's limit (`0_@`), so the program assumes the space is there.

A string in the text is no place for data. The editor would find the text's end at the first NUL stored there, so
`L` would stop at it and `W` would write a file cut short; and a quote stored there would end the string early the
next time `G` runs the program.

**Dividing.** Lite's `/` takes operands 0 to 32767 only. Most of the programs never divide a number below 0. Those
that do each need less than the README's D word:

- **A random state's high byte**, `r@256/;`, in BLACKJCK, MASTER28, KINGDOM, SKI, COPTER, SIMON and REVERSE, and
  `r@4096/;` in MAZE. The state is below 0 half the time. `r1+,` reads its high byte from memory. B8Script's `/`
  truncates toward 0, which gives one more than that byte when the state is below 0 and its low byte is not 0, so
  `r1+, r,( r@0<- 0)` adds the one, and the cards, the code and the walls come out as the original's.
- **An address's high byte**, in MON and MON30, which mask the low byte off first: `w! w1+,` alone.
- **MANDEL and MANDEL31** divide a product by 64: `:0<( ~64/;~ 0)( 64/; 0)`. The product is never −32768.
- **KINGDOM** divides the grain fed by 20. A number typed past 32767 wraps below 0; `:0>( 20/; 0)` leaves it as it
  is there, and below 0 is Overthrown either way. (The original lets −19 to −1 pass when one person is left.)
- **The same high byte** in 23 of the larger games (their word R), written as in the first point, and in SNAKE, where a
  divide by 64 of the low 15 bits is corrected the same way.
- **REVERSI, IDOL, TINYBAS and B8SCALC** divide numbers of either sign: they divide the sizes and work out the sign, as
  the README's D word does. In B8SCALC that is the word R, which notes a divisor of 0 too, and every `/` of a formula
  is run as R.
- **HOPPER** divides its frame count, which passes 32767 in time, by its low 15 bits.
- **TICTAC** halves a power of 2 that is −32768 for the key `?`: `:32767&2/; % 0< 49152& +` halves the low 15 bits
  with `/` and puts the −16384 back.

| Program | Bytes | Class | `\` | `/;` | `/a`-`/z` | `_` | `[` and a space | `` /{ /} /\| /` /~ `` | events `[0`-`[3` | hex load |
|---|--:|---|--:|--:|--:|--:|--:|--:|--:|--:|
| games/tweet140/HILO.B8S | 137 | easy | 1 | 2 | 1 |  |  |  |  |  |
| games/tweet140/HURKLE.B8S | 140 | easy | 1 | 3 | 2 |  |  |  |  |  |
| games/tweet140/LANDER.B8S | 137 | easy |  | 1 | 4 |  |  |  |  |  |
| games/tweet140/NIM.B8S | 137 | easy | 1 | 2 |  |  |  |  |  |  |
| games/tweet140/PIG.B8S | 135 | easy |  | 2 | 2 |  |  |  |  |  |
| games/tweet140/RPS.B8S | 138 | easy |  | 1 |  | 2 |  |  |  |  |
| games/tweet140/SKI.B8S | 135 | easy | 2 | 1 |  |  |  |  |  |  |
| games/tweet280/BLACKJCK.B8S | 280 | easy |  | 4 | 1 |  |  |  |  |  |
| games/tweet280/COPTER.B8S | 260 | easy | 2 | 3 | 1 |  |  |  |  |  |
| games/tweet280/HANGMN28.B8S | 277 | easy |  | 3 | 1 | 1 |  |  |  |  |
| games/tweet280/KINGDOM.B8S | 270 | easy | 2 | 2 | 4 |  |  |  |  |  |
| games/tweet280/MASTER28.B8S | 279 | easy | 1 | 3 | 1 | 2 |  |  |  |  |
| games/tweet280/NIM357.B8S | 276 | easy | 2 | 2 |  | 1 |  |  |  |  |
| games/tweet280/TICTAC.B8S | 277 | easy | 1 | 1 |  |  |  |  |  |  |
| games/tweet280/WORDY.B8S | 278 | easy |  | 2 |  | 1 |  |  |  |  |
| programs/HEXLOAD.B8S | 248 | easy |  | 3 | 2 |  |  |  |  |  |
| programs/MANDEL.B8S | 290 | easy | 1 | 1 |  | 1 |  |  |  |  |
| programs/MON.B8S | 491 | easy | 1 | 4 |  | 1 |  |  |  |  |
| programs/PI.B8S | 637 | easy | 1 | 4 |  | 1 |  |  |  |  |
| programs/SIEVE.B8S | 227 | easy | 1 | 5 | 1 | 1 |  |  |  |  |
| programs/small/MANDEL31.B8S | 294 | easy | 1 | 1 |  | 1 |  |  |  |  |
| programs/small/MON30.B8S | 428 | easy | 1 | 4 |  | 1 |  |  |  |  |
| games/BATTLE.B8S | 2822 | hard | 2 | 8 | 3 | 4 |  | 12 | 1 |  |
| games/BREAKOUT.B8S | 1190 | hard | 2 | 6 | 3 | 1 |  | 18 | 2 |  |
| games/CHESS.B8S | 9523 | hard | 116 | 12 |  | 79 | 4 | 40 |  |  |
| games/CONNECT4.B8S | 744 | hard |  | 4 | 1 | 1 |  | 1 | 1 |  |
| games/DUNGEON.B8S | 1914 | hard | 6 | 8 | 6 | 3 |  | 12 | 2 |  |
| games/FIFTEEN.B8S | 955 | hard |  | 13 | 2 | 1 |  | 9 | 2 |  |
| games/G2048.B8S | 1401 | hard | 6 | 10 |  | 3 |  | 6 | 1 |  |
| games/GREED.B8S | 1124 | hard | 1 | 14 | 1 | 1 |  | 5 | 1 |  |
| games/HANGMAN.B8S | 1212 | hard |  | 8 | 1 | 1 |  | 2 | 1 |  |
| games/IDOL.B8S | 13503 | hard | 74 | 7 | 1 | 7 | 77 | 11 | 4 |  |
| games/INVADERS.B8S | 2369 | hard | 12 | 5 | 3 | 7 |  | 26 | 2 |  |
| games/KLONDIKE.B8S | 2261 | hard | 11 | 26 | 2 | 8 |  | 10 | 1 |  |
| games/LIFE.B8S | 325 | hard |  | 1 | 1 | 2 |  | 4 | 2 |  |
| games/LIGHTS.B8S | 1115 | hard | 1 | 13 | 4 | 2 |  | 10 | 1 |  |
| games/MASTER.B8S | 594 | hard |  | 9 | 3 | 2 |  | 1 | 1 |  |
| games/MAZE3D.B8S | 2202 | hard | 6 | 9 | 7 | 11 |  | 23 | 2 |  |
| games/MERCHANT.B8S | 1826 | hard | 7 | 7 | 4 | 4 |  | 3 | 1 |  |
| games/MINES.B8S | 1293 | hard | 3 | 14 |  | 3 |  | 5 | 1 |  |
| games/NIBBLE.B8S | 2520 | hard | 10 | 4 | 3 | 1 |  | 16 | 2 |  |
| games/QUBIC.B8S | 1670 | hard | 2 | 13 |  | 3 |  | 9 | 1 |  |
| games/REVERSI.B8S | 3693 | hard |  | 9 | 5 | 3 |  | 14 | 1 |  |
| games/ROBOTS.B8S | 1464 | hard | 4 | 7 | 5 | 2 |  | 19 | 1 |  |
| games/SUPERTRK.B8S | 3848 | hard | 10 | 40 | 7 | 4 |  | 4 | 1 |  |
| games/TETRIS.B8S | 1274 | hard |  | 7 | 2 | 2 |  | 10 | 2 |  |
| games/WUMPUS.B8S | 2495 | hard | 1 | 41 |  | 2 |  | 3 | 1 |  |
| games/tweet140/LIGHTS14.B8S | 138 | hard | 1 |  |  |  |  | 2 |  |  |
| games/tweet140/REFLEX.B8S | 135 | hard |  | 2 | 1 |  |  |  | 1 |  |
| games/tweet140/SIMON.B8S | 139 | hard |  | 1 |  |  |  | 2 |  |  |
| games/tweet280/BRKOUT28.B8S | 279 | hard |  |  | 1 | 2 |  | 8 |  |  |
| games/tweet280/CHOMP.B8S | 277 | hard | 1 | 1 |  | 1 |  | 2 |  |  |
| games/tweet280/DUEL.B8S | 272 | hard |  |  |  | 2 |  | 7 | 1 |  |
| games/tweet280/HOPPER.B8S | 280 | hard |  |  |  | 3 |  | 6 | 1 |  |
| games/tweet280/MAZE.B8S | 271 | hard |  |  |  | 4 |  | 4 |  |  |
| games/tweet280/REVERSE.B8S | 275 | hard | 1 | 2 |  | 1 |  |  | 1 |  |
| games/tweet280/SNAKE.B8S | 268 | hard | 1 |  | 1 | 2 |  | 5 | 1 |  |
| programs/B8SCALC.B8S | 5732 | hard | 33 | 24 | 2 | 10 |  | 27 | 2 |  |
| programs/EVENTS.B8S | 2397 | hard | 1 | 74 | 4 | 1 |  | 28 | 6 |  |
| programs/FORM.B8S | 1049 | hard | 5 | 1 |  | 2 | 14 | 3 |  |  |
| programs/TINYBAS.B8S | 3760 | hard | 15 | 5 |  | 4 | 1 |  | 1 | 1 |
| programs/cpm/HEXDUMP.B8S | 885 | hard | 4 | 6 | 2 | 4 |  | 5 |  | 1 |
| programs/cpm/LEDIT.B8S | 1949 | hard | 20 | 14 |  | 7 |  |  | 1 | 7 |

63 programs: 0 as is, 22 easy, 41 hard, by the forms they use. Of the hard ones, 39 are rewritten anyway (see The
rewrites), so 61 of the 63 run on Lite: all but CHESS and EVENTS.

| Hard form | Programs using it | Hard only because of it |
|---|--:|---|
| `` /{ /} /\| /` /~ `` | 37 | CHESS, LIGHTS14, SIMON, BRKOUT28, CHOMP, MAZE, FORM |
| events `[0`-`[3` | 33 | REFLEX, REVERSE |
| hex load | 3 |  |

## The rewrites

[`lite/`](../../../lite/) holds 61 programs rewritten for Lite: the 22 easy ones and 39 of the hard ones. Each `.TXT`
is its original with only what Lite lacks changed, and each `.B8S` is made from it with `b8strip.py`.

`python3 corpus.py --run` checks them. A rewrite must have none of the forms Lite lacks, and print what the original
prints on `ref.py` with the same keys (the B8Script test suites' keys, and a few more), both run on Lite and run on
`ref.py` itself, so that it runs on B8Script too. All do, but for three that are checked another way:

- **HEXDUMP and LEDIT** call the BDOS with machine code, which `ref.py` can't run. They are run on Lite and on the three
  Z80 CP/M runners, and what they print and the file they leave are compared with `test_cpm.py`'s model of each.
- **TINYBAS** is stopped by Esc and the original by Ctrl-C, so each gets its own key there.

What a rewrite no longer does as its original did, program by program, is in
[`lite/README.md`](../../../lite/README.md#where-a-lite-version-differs). The keys leave those things out: B8SCALC's
help, a formula that names R and one that never ends, a Ctrl-C at a wait, a typed line longer than the original takes.

`cpmtest.py` runs TINYBAS, MINES, WUMPUS, MERCHANT, CONNECT4, HEXDUMP, LEDIT and 13 of the small ones on CP/M 2.2 as
well.

**Programs that depend on time** (every one with an `n?`: a seed, a pause, a frame) are compared by looks at the
keyboard, not by the clock. On Lite each ms of an `n?` is one look, so `ref.py` is run here with the same rule
(`run.py`'s `LiteRef`): the same key at the same look leaves the same count, and so the same seed, on both. The
original's idle event in REFLEX and REVERSE runs once a look, as K's count does. How long a ms is, is Lite's own
matter (its README).

MON and MON30 first print where free memory starts, which differs from build to build, so their comparison starts
after that line, as B8Script's own test of them does.

`\`, `/;`, `/a`-`/z`, `_` and `[` and a space are written as in The emulations. The table lists them, and anything
else that changed.

| Program | Bytes | What changed |
|---|---|---|
| HILO, HURKLE | 137 → 150, 140 → 155 | `\`, `/;`, `/a`-`/z` |
| LANDER, PIG | 137 → 152, 135 → 147 | `/;`, `/a`-`/z` |
| NIM | 137 → 149 | `\`, `/;` |
| RPS | 138 → 150 | `/;`, `_` |
| SKI | 135 → 160 | `\`, `/;`, the state's high byte |
| COPTER | 260 → 293 | `\`, `/;`, `/a`-`/z`, the state's high byte |
| BLACKJCK | 280 → 300 | `/;`, `/a`-`/z`, the state's high byte |
| HANGMN28 | 277 → 295 | `/;`, `/a`-`/z`, `_` |
| WORDY | 278 → 289 | `/;`, `_` |
| MASTER28 | 279 → 313 | `\`, `/;`, `/a`-`/z`, `_`, the state's high byte |
| NIM357 | 276 → 303 | `\`, `/;`, `_` |
| KINGDOM | 270 → 316 | `\`, `/;`, `/a`-`/z`, the state's high byte, the divides of a number that can wrap below 0 |
| TICTAC | 277 → 303 | `\`, `/;`, the halving of −32768 |
| HEXLOAD | 248 → 262 | `/;`, `/a`-`/z` |
| MANDEL, MANDEL31 | 290 → 319, 294 → 323 | `\`, `/;`, `_`, the signed divide by 64 |
| MON, MON30 | 491 → 511, 428 → 448 | `\`, `/;`, `_`, the address's high byte |
| PI, SIEVE | 637 → 659, 227 → 257 | `\`, `/;`, `_` (and `/n` in SIEVE) |
| LIGHTS14, SIMON | 138 → 168, 139 → 153 | the console escapes as ANSI codes; `\` (LIGHTS14); `/;` and the state's high byte (SIMON) |
| BRKOUT28, CHOMP, MAZE | 279 → 322, 277 → 296, 271 → 335 | the console escapes as ANSI codes; `_`; `/s` (BRKOUT28); `\` and `/;` (CHOMP); the state's top four bits (MAZE) |
| FORM | 1049 → 1139 | the console escapes as ANSI codes; `\`, `/;`, `_`, 14 blocks with `[` and a space |
| CONNECT4, HANGMAN, MASTER | 744 → 791, 1212 → 1272, 594 → 658 | the console escapes as ANSI codes; the idle event as the word K; `/;`, `/a`-`/z`, `_` and the state's high byte |
| BATTLE, G2048, GREED | 2822 → 2936, 1401 → 1530, 1124 → 1221 | the same, and `\` |
| KLONDIKE, LIGHTS, MERCHANT | 2261 → 2473, 1115 → 1234, 1826 → 1926 | the same, and `\` |
| MINES, QUBIC, ROBOTS | 1293 → 1396, 1670 → 1779, 1464 → 1585 | the same, and `\` |
| SUPERTRK, WUMPUS | 3848 → 4019, 2495 → 2633 | the same, and `\` |
| BREAKOUT, DUNGEON | 1190 → 1305, 1914 → 2035 | the same, and `\`; the end event's work done when the program ends |
| FIFTEEN, TETRIS | 955 → 1067, 1274 → 1366 | as BREAKOUT, with no `\` |
| MAZE3D, NIBBLE | 2202 → 2330, 2520 → 2636 | as BREAKOUT; words written out where they were used, to free their letters: the two colours in MAZE3D, one in NIBBLE |
| INVADERS | 2369 → 2470 | as BREAKOUT, and a key, q, that ends the game and the program |
| REVERSI | 3693 → 3818 | as CONNECT4; the waiting word runs the search too; two words written out; the divide of two scores by their sizes |
| LIFE | 325 → 386 | the console escapes; the idle event, which runs the generations, as the word K; the end event; `/;`, `/k`, `_` |
| DUEL, HOPPER, SNAKE | 272 → 318, 280 → 337, 268 → 338 | the console escapes; the end event; `_`; HOPPER's frame count; `\`, `/l` and the state's high byte (SNAKE) |
| IDOL | 13503 → 13941 | the console escapes; 77 blocks with `[` and a space; 74 of `\`; the count while the title waits; the signed divides; no break event |
| TINYBAS | 3760 → 3856 | the break event as a look for Esc; the hex load as two stores; the signed divide; the memory limit as a number; `\`, `/;`, `_` |
| B8SCALC | 5732 → 6088 | the console escapes; errors found by what a formula leaves (below); no break event; the signed divides; `\`, `/;`, `_` |
| HEXDUMP, LEDIT | 885 → 937, 1949 → 1959 | the hex loads as strings of hex digits that the word O stores; the check for CP/M gone; the console escapes (HEXDUMP); no break event (LEDIT); `\`, `/;`, `_` |
| REFLEX, REVERSE | 135 → 148, 275 → 318 | the idle event as the word K; `/;` and `/s` (REFLEX); `\`, `/;`, `_` and the state's high byte (REVERSE) |

**Speed.** Lite's dispatch is faster than B8Script's small Z80 build. SIEVE, one iteration, takes 75.4 M Z80 cycles on
Lite against 109.4 M; PI, 100 digits, 244.0 M against 310.9 M; and MANDEL 153.1 M against 162.3 M, its signed divide
taking back most of the gain.

## The hard ones

- **Console escapes (37 programs).** On an ANSI terminal a program can send the same codes itself: `/[` is ESC in
  both languages, so `"/[[H/[[J"$` clears the screen as `/{` does, `/[[K` clears to the end of the line as `/}`
  does, and the word `[Y "/[["$ % 1+# ";"$ 1+# "H"$ ]` ( row col -- ) moves the cursor as `/~` does. The same text
  works on B8Script only where its console is ANSI: a build that calls the machine's own routines prints the
  codes as text.
- **The idle event, `[3`**, runs while `0?` waits. Where it only counts the time, a word that waits with `1?` and
  counts for itself does its work: `[K 0 1(; 1?; :0=:( 1r^; 0))]`. What else it did can go in the same word: LIFE's next
  generation, REVERSI's search on your time.
- **The end event, `[2`**, puts the screen back however the program ends. The rewrite does it when it ends by itself. A
  Ctrl-C leaves a Lite program where it is, so then it isn't done.
- **The break event, `[1`.** Where Ctrl-C only asks "are you sure?" (IDOL) or "save first?" (LEDIT), that is gone.
  TINYBAS needs it, to stop a running BASIC program: there the program looks for a key itself, with `1?`, where the
  original looks at the flag that the event sets. Esc is the key, as Ctrl-C would end the program. It costs a ms a look,
  and any other key typed meanwhile.
- **The error event, `[0`.** B8SCALC is the one program that needs it: a cell's formula is code that you type, and an
  error in it runs `[0`, which marks the cell. Lite notices no error, so the rewrite lets the formula run and looks at
  what it left. Under it lie 96 numbers that the program knows: more than one number above them is ERR s, and any of
  them taken is ERR S. A divide by 0 is noticed by the word R, which stands in for `/`. What can't be done is a formula
  that never ends.
- **Hex loads (3 programs).** CPU-specific machine code, in B8Script's text as hex digits. Lite can call it with
  `` ` `` and store its bytes with `.`. In HEXDUMP and LEDIT the digits stay, as a string, and a word turns them into
  bytes; TINYBAS's load is data, of a few bytes, and is stored as numbers.
- **The two that are left.** CHESS uses all 26 words and all 26 variables, so no cell is left for the heap top that
  its `_` needs. EVENTS is a tour of the events themselves, and with stand-ins there would be nothing to show.

## Memory and stacks

`corpus.py --depth` measures the peaks of both stacks, and how far above 680h the memory that isn't 0 goes, on
`ref.py` with the same keys. They are peaks under those keys, not proven worst cases.

- **The return stack** holds 64 entries. The deepest are TICTAC at 34, REVERSI at 29, TINYBAS at 26, and IDOL and
  B8SCALC at 23. LEDIT is at 19 and HEXDUMP at 11, measured on Lite itself.
- **The data stack** is under the BDOS and grows down. B8SCALC's peak is 102 cells, 96 of them the numbers under a
  formula; TETRIS's is 30, TICTAC's 29, NIBBLE's 25, and the others' at most 19.
- **Near the top of memory** are only TINYBAS and LEDIT, by design. TINYBAS's program space ends at its number A,
  C000h: with the BDOS at E406h, as in a 64 KB CP/M, about 9 KB is left above it for the stack. LEDIT's text goes up to
  256 bytes below the BDOS, and the data stack is in those 256 bytes.
- **The rest** end far below. B8SCALC is the largest: 6,088 bytes of text and 17,289 of data, to about 6270h, so it
  needs a CP/M of 32 KB or more. IDOL ends at about 4800h, HEXLOAD and MON where the user puts bytes, SIEVE at 2816h,
  and every other below 2000h.

The larger programs and the last of the small ones; the memory column is the last byte that isn't 0, so
B8SCALC's and TINYBAS's go further with a full sheet or a longer BASIC program. HEXDUMP and LEDIT
aren't here, as `ref.py` can't run them.

| Program | Data stack, cells | Return stack, entries | Memory to |
|---|---|---|---|
| BATTLE | 7 | 15 | 13BBh |
| BREAKOUT | 9 | 13 | 0C78h |
| CONNECT4 | 4 | 14 | 0A6Ch |
| DUNGEON | 7 | 13 | 1151h |
| FIFTEEN | 5 | 9 | 0B52h |
| G2048 | 5 | 15 | 0D41h |
| GREED | 5 | 10 | 11C3h |
| HANGMAN | 4 | 9 | 0C24h |
| IDOL | 11 | 23 | 47F9h |
| INVADERS | 8 | 16 | 12C0h |
| KLONDIKE | 7 | 16 | 11C9h |
| LIFE | 4 | 9 | 0D3Bh |
| LIGHTS | 7 | 12 | 0C02h |
| MASTER | 4 | 8 | 09B1h |
| MAZE3D | 6 | 12 | 18A0h |
| MERCHANT | 4 | 11 | 0EB8h |
| MINES | 6 | 12 | 0F1Ah |
| NIBBLE | 25 | 22 | 1CFEh |
| QUBIC | 9 | 11 | 0F61h |
| REVERSI | 9 | 29 | 1A3Ah |
| ROBOTS | 15 | 13 | 1248h |
| SUPERTRK | 6 | 14 | 1827h |
| TETRIS | 30 | 14 | 0DA1h |
| WUMPUS | 5 | 11 | 1172h |
| DUEL | 4 | 5 | 0A44h |
| HOPPER | 7 | 6 | 0874h |
| SNAKE | 5 | 8 | 0A47h |
| B8SCALC | 102 | 23 | 4DEDh |
| TINYBAS | 8 | 26 | 1F3Eh |
