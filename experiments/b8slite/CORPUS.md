# The corpus on B8S Lite

What B8S Lite lacks, for every `.B8S` in `games/` and `programs/`. The tables are `corpus.py`'s output.
`corpus/` holds a copy of both folders, with the programs that can work on Lite rewritten for it.

- **as is**: none of the forms Lite lacks; it should run on Lite unchanged.
- **easy**: only forms with a direct emulation in Lite (below).
- **hard**: a form with none: a timed key read, a console escape, an event, a hex load.

The counts are of uses in the text, read as the interpreter reads it (strings are stepped over; only their escapes
count). "`?` count not a literal" is a `?` whose count comes from the stack: in this corpus, always a frame loop that
passes the time left from one wait to the next.

## The emulations

| B8Script | In Lite |
|---|---|
| `x~` | `0 x-` |
| `a b\|` | `a+b-(a&b)`: `[O{:}%{:}%&{+}-]`, or `+0=` for "neither" of two flags |
| `n a^` | `:{@+:}!`, or `a@n+a!` when the sum is dropped |
| `f\` | the rest of the block moves into `f0=( ... 0)( ... 0)`, each branch leaving the loop's flag |
| `/;` | `/M/J` |
| `"... /x ..."$` | `"... "$ x@# " ..."$` |
| `n_` | `h@%h@+h!`, with h the top of a space the program sets aside (below) |
| `n~?` | a word that reads the line into a string with `0?` (HEXLOAD's `L`) |
| `a b/` | `a bD`, with the divide kit below |

**Space for `_` and `n~?`.** Lite has no heap, so a program sets space aside in one of two ways.

- **A string**, as long as the space: `"....."b!` at the top level, so it runs once and is never read as code again.
  Writing into it is then safe on B8Script too: the spec's warning against a program changing its own text is about
  a build that remembers its skips, and nothing skips this string again. Its text is the space's starting contents.
  It costs its length in the file.
- **The memory past the end of the program's text**, for a large space: free on Lite, and on B8Script the program's
  own (the spec counts memory above the heap top, up to the limit, as the program's). The program ends with
  `""160+f! M`: the last string's address plus 160 clears the rest of the text, CP/M's `^Z` padding and the closing
  NUL, and the main program is a word, M, run last. It costs nothing in the file, but Lite can't read the limit
  (`0_@`), so the program assumes the space is there.

**The divide kit.** Two words, 132 bytes, using no variables; each program names them with two letters it has free:

```
[S :+%:0<{:+%}- {%:{%}}%{:32768+}32768+< 0=( {%:{%}}%- %1+% 0)]
[D %:0<{ %:0<}:{ =0={ :0<(0%-0) %:0<(0%-0) 0SSSSSSSSSSSSSSSS {%;} }(%0%-%0) }(0%-0)]
```

D is `/` exactly: `( a b -- q r )`, the quotient rounded toward 0 and the remainder, with a's sign, on top;
−32768 / −1 wraps to −32768. It takes the signs off, runs an unsigned divide, and puts them back. The unsigned divide
is long division, a bit a step: S, called 16 times, on `( d q r )`. Lite has no shift, so a doubling is `:+`. Its
compares are signed, so an unsigned compare adds 32768 to both sides, which flips their top bits. On 992 pairs,
−32768 and −1 among them, D gave what `ref.py`'s `/` gives. It takes about 136,000 Z80 cycles, against about 1,500
for B8Script's own `/`.

| Program | Bytes | Class | `~` | `\|` | `^` | `\` | `/;` | `/a`-`/z` | `_` | `n~?` | `/` | `n?` n>1 | `?` count not a literal | `` /{ /} /\| /` /~ `` | events `[0`-`[3` | hex load |
|---|--:|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| games/tweet140/LANDER.B8S | 137 | easy |  |  |  |  | 1 | 4 |  |  |  |  |  |  |  |  |
| games/tweet140/RPS.B8S | 138 | easy | 1 |  | 1 |  | 1 |  | 2 |  | 3 |  |  |  |  |  |
| games/tweet280/KINGDOM.B8S | 270 | easy |  |  | 4 | 2 | 2 | 4 |  |  | 4 |  |  |  |  |  |
| games/tweet280/NIM357.B8S | 276 | easy |  | 1 | 1 | 2 | 2 |  | 1 |  |  |  |  |  |  |  |
| games/tweet280/TICTAC.B8S | 277 | easy | 3 | 5 |  | 1 | 1 |  |  |  | 1 |  |  |  |  |  |
| programs/HEXLOAD.B8S | 248 | easy |  | 2 | 6 |  | 3 | 2 |  | 1 |  |  |  |  |  |  |
| programs/MANDEL.B8S | 290 | easy | 1 |  | 3 | 1 | 1 |  | 1 |  | 2 |  |  |  |  |  |
| programs/MON.B8S | 501 | easy | 5 | 4 | 9 | 1 | 4 |  | 1 | 1 | 2 |  |  |  |  |  |
| programs/PI.B8S | 649 | easy | 10 | 1 | 12 | 1 | 4 |  | 1 |  | 12 |  |  |  |  |  |
| programs/SIEVE.B8S | 227 | easy | 1 | 1 | 1 | 1 | 5 | 1 | 1 |  |  |  |  |  |  |  |
| programs/small/MANDEL31.B8S | 294 | easy | 1 |  | 3 | 1 | 1 |  | 1 |  | 2 |  |  |  |  |  |
| programs/small/MON30.B8S | 433 | easy | 5 | 3 | 8 | 1 | 4 |  | 1 | 1 | 2 |  |  |  |  |  |
| games/BATTLE.B8S | 2853 | hard | 7 | 5 | 27 | 2 | 8 | 3 | 4 |  | 8 |  |  | 12 | 1 |  |
| games/BREAKOUT.B8S | 1190 | hard | 7 | 3 | 7 | 2 | 6 | 3 | 1 |  | 6 |  | 1 | 18 | 2 |  |
| games/CHESS.B8S | 9595 | hard | 24 | 39 | 33 | 116 | 12 |  | 79 |  | 10 |  |  | 40 |  |  |
| games/CONNECT4.B8S | 744 | hard | 1 |  | 11 |  | 4 | 1 | 1 |  | 2 |  |  | 1 | 1 |  |
| games/DUNGEON.B8S | 1922 | hard | 7 | 5 | 14 | 6 | 8 | 6 | 3 |  | 7 |  |  | 12 | 2 |  |
| games/FIFTEEN.B8S | 961 | hard | 3 | 1 | 7 |  | 13 | 2 | 1 |  | 4 |  |  | 9 | 2 |  |
| games/G2048.B8S | 1418 | hard | 5 | 2 | 23 | 6 | 10 |  | 3 |  | 5 |  |  | 6 | 1 |  |
| games/GREED.B8S | 1127 | hard |  | 2 | 10 | 1 | 14 | 1 | 1 |  | 6 |  |  | 5 | 1 |  |
| games/HANGMAN.B8S | 1219 | hard |  | 1 | 8 |  | 8 | 1 | 1 |  | 2 |  |  | 2 | 1 |  |
| games/IDOL.B8S | 13607 | hard | 41 | 14 | 43 | 74 | 7 | 1 | 7 | 2 | 27 |  |  | 11 | 4 |  |
| games/INVADERS.B8S | 2369 | hard | 8 | 4 | 28 | 12 | 5 | 3 | 7 |  | 25 | 3 | 1 | 26 | 2 |  |
| games/KLONDIKE.B8S | 2275 | hard | 7 | 4 | 18 | 11 | 26 | 2 | 8 |  | 6 |  |  | 10 | 1 |  |
| games/LIFE.B8S | 325 | hard |  | 1 | 6 |  | 1 | 1 | 2 |  |  |  |  | 4 | 2 |  |
| games/LIGHTS.B8S | 1124 | hard | 2 | 3 | 13 | 1 | 13 | 4 | 2 |  | 3 |  |  | 10 | 1 |  |
| games/MASTER.B8S | 594 | hard |  |  | 11 |  | 9 | 3 | 2 |  | 2 |  |  | 1 | 1 |  |
| games/MAZE3D.B8S | 2208 | hard | 5 | 3 | 11 | 6 | 9 | 7 | 11 |  | 3 |  |  | 23 | 2 |  |
| games/MERCHANT.B8S | 1826 | hard | 7 | 4 | 16 | 7 | 7 | 4 | 4 |  | 6 |  |  | 3 | 1 |  |
| games/MINES.B8S | 1293 | hard | 4 | 5 | 15 | 3 | 14 |  | 3 |  | 3 |  |  | 5 | 1 |  |
| games/NIBBLE.B8S | 2520 | hard | 9 | 3 | 22 | 10 | 4 | 3 | 1 |  | 5 | 3 | 1 | 16 | 2 |  |
| games/QUBIC.B8S | 1673 | hard | 6 | 6 | 17 | 2 | 13 |  | 3 | 1 | 9 |  |  | 9 | 1 |  |
| games/REVERSI.B8S | 3720 | hard | 22 | 7 | 32 |  | 9 | 5 | 3 |  | 7 |  |  | 14 | 1 |  |
| games/ROBOTS.B8S | 1464 | hard | 13 | 2 | 14 | 4 | 7 | 5 | 2 |  | 7 |  |  | 19 | 1 |  |
| games/SUPERTRK.B8S | 3856 | hard | 13 | 7 | 25 | 10 | 40 | 7 | 4 |  | 11 |  |  | 4 | 1 |  |
| games/TETRIS.B8S | 1274 | hard | 5 | 2 | 15 |  | 7 | 2 | 2 |  | 7 |  | 1 | 10 | 2 |  |
| games/WUMPUS.B8S | 2498 | hard | 6 | 10 | 9 | 1 | 41 |  | 2 | 1 | 2 |  |  | 3 | 1 |  |
| games/tweet140/HILO.B8S | 140 | hard |  |  |  | 1 | 2 | 1 |  |  |  | 1 |  |  |  |  |
| games/tweet140/HURKLE.B8S | 140 | hard | 2 | 1 |  | 1 | 3 | 2 |  |  | 2 | 1 |  |  |  |  |
| games/tweet140/LIGHTS14.B8S | 138 | hard |  |  | 1 | 1 |  |  |  |  | 3 |  |  | 2 |  |  |
| games/tweet140/NIM.B8S | 137 | hard |  |  |  | 1 | 2 |  |  |  | 1 | 1 |  |  |  |  |
| games/tweet140/PIG.B8S | 140 | hard |  | 1 | 2 |  | 2 | 2 |  |  | 1 | 1 |  |  |  |  |
| games/tweet140/REFLEX.B8S | 140 | hard |  |  | 2 |  | 2 | 1 |  |  |  |  | 1 |  | 1 |  |
| games/tweet140/SIMON.B8S | 139 | hard | 1 |  | 1 |  | 1 |  |  |  | 1 | 2 |  | 2 |  |  |
| games/tweet140/SKI.B8S | 135 | hard | 2 |  | 4 | 2 | 1 |  |  |  | 1 |  | 1 |  |  |  |
| games/tweet280/BLACKJCK.B8S | 280 | hard | 1 | 1 | 1 |  | 4 | 1 |  |  | 2 | 2 |  |  |  |  |
| games/tweet280/BRKOUT28.B8S | 279 | hard | 4 |  | 2 |  |  | 1 | 2 |  | 2 | 1 | 1 | 8 |  |  |
| games/tweet280/CHOMP.B8S | 277 | hard | 1 | 2 | 2 | 1 | 1 |  | 1 |  | 5 |  |  | 2 |  |  |
| games/tweet280/COPTER.B8S | 260 | hard | 1 |  | 4 | 2 | 3 | 1 |  |  | 5 | 1 | 1 |  |  |  |
| games/tweet280/DUEL.B8S | 272 | hard |  | 1 | 3 |  |  |  | 2 |  | 1 |  | 1 | 7 | 1 |  |
| games/tweet280/HANGMN28.B8S | 277 | hard | 1 |  | 2 |  | 3 | 1 | 1 |  | 1 | 1 |  |  |  |  |
| games/tweet280/HOPPER.B8S | 280 | hard | 1 |  | 5 |  |  |  | 3 |  | 2 | 1 | 1 | 6 | 1 |  |
| games/tweet280/MASTER28.B8S | 279 | hard |  |  |  | 1 | 3 | 1 | 2 | 1 | 2 | 1 |  |  |  |  |
| games/tweet280/MAZE.B8S | 271 | hard |  |  | 1 |  |  |  | 4 |  | 3 | 1 |  | 4 |  |  |
| games/tweet280/REVERSE.B8S | 275 | hard | 1 |  | 6 | 1 | 2 |  | 1 |  | 3 |  |  |  | 1 |  |
| games/tweet280/SNAKE.B8S | 271 | hard |  |  | 2 | 1 |  | 1 | 2 |  | 2 |  | 1 | 5 | 1 |  |
| games/tweet280/WORDY.B8S | 278 | hard | 1 | 1 | 6 |  | 2 |  | 1 |  | 1 | 1 |  |  |  |  |
| programs/B8SCALC.B8S | 5732 | hard | 16 | 12 | 54 | 33 | 24 | 2 | 10 |  | 15 | 2 |  | 27 | 2 |  |
| programs/EVENTS.B8S | 2397 | hard |  | 2 | 4 | 1 | 74 | 4 | 1 |  | 1 |  |  | 28 | 6 |  |
| programs/FORM.B8S | 1049 | hard | 2 | 1 | 5 | 5 | 1 |  | 2 |  |  |  |  | 3 |  |  |
| programs/TINYBAS.B8S | 3772 | hard | 17 | 19 | 62 | 15 | 5 |  | 4 |  | 3 |  |  |  | 1 | 1 |
| programs/cpm/HEXDUMP.B8S | 890 | hard | 2 | 7 | 6 | 4 | 6 | 2 | 4 | 1 | 5 |  |  | 5 |  | 1 |
| programs/cpm/LEDIT.B8S | 1954 | hard | 3 | 3 | 8 | 20 | 14 |  | 7 | 3 |  |  |  |  | 1 | 7 |

63 programs: 0 as is, 12 easy, 51 hard, by the forms they use. Of the hard ones, 11 are rewritten anyway (see The
rewrites), so 23 of the 63 run on Lite.

| Hard form | Programs using it | Hard only because of it |
|---|--:|---|
| `n?` n>1 | 16 | HILO, HURKLE, NIM, PIG, BLACKJCK, HANGMN28, MASTER28, WORDY |
| `?` count not a literal | 11 | SKI |
| `` /{ /} /\| /` /~ `` | 37 | CHESS, LIGHTS14, CHOMP, FORM |
| events `[0`-`[3` | 33 | REVERSE |
| hex load | 3 |  |

## The rewrites

`corpus/` holds 23 programs rewritten for Lite: the 12 easy ones and 11 of the hard ones. Each `.TXT` is by hand, each
`.B8S` from it with `b8strip.py`. `python3 corpus.py --run` checks them: a rewrite must have none of the forms Lite
lacks and, run on Lite, print what the original prints on `ref.py` with the same keys (the B8Script test suites' keys,
and a few more). All 23 do. The eight seeded tweets can't match plain `ref.py`, as their seed differs: there `ref.py`'s
`32767?` is given Lite's count as its rest (`SeedRef`), and everything else is compared exactly. MON and MON30 first print
where free memory starts, which differs from build to build, so their comparison starts after that line, as B8Script's
own test of them does.

| Program | Bytes | What changed |
|---|---|---|
| LANDER | 137 → 152 | `/;` and `/h /v /f`. It no longer fits its 140-byte tweet |
| RPS | 138 → 289 | `/` as D (mod 3 and 9); the 9-byte table as a string; `^`, `~` |
| KINGDOM | 270 → 448 | `/` as D; N and the year loop without `\`; `^`; escapes |
| NIM357 | 276 → 306 | XOR without `\|`; the two `\` exits as flags; the 4-byte heap as a string |
| TICTAC | 277 → 443 | `\|` as O, exact for a cell taken twice; `~`; the win's `\` as the loop's flag; `/` as Q |
| HEXLOAD | 248 → 459 | `80~?` as the word L over an 81-byte string; `\|` as O and as a flag sum; `^`; escapes |
| SIEVE | 227 → 262 | the 8191 flags past the end of the text, the main program as M; N without `\|` and `\` |
| MANDEL, MANDEL31 | 290 → 459, 294 → 452 | `/` as D; the 2048-byte table past the end of the text, the main program as M; `\` |
| MON, MON30 | 501 → 869, 433 → 755 | `72~?`/`30~?` as K over a string; free memory past the end of the text; `/` as G; `\|` as O |
| PI | 649 → 832 | `/` as D, 12 places; the array past the end of the text, the main program as P; `\|`, `\` in N |
| HILO, HURKLE, NIM, PIG | 140 → 156, 140 → 183, 137 → 148, 140 → 182 | the `32767?` seed as a count of `1?` looks until a key; small divides as loops (HURKLE), modulo 6 counted directly (PIG) |
| BLACKJCK, HANGMN28, MASTER28, WORDY | 280 → 448, 277 → 311, 279 → 552, 278 → 323 | the same seed; BLACKJCK's `999?;;` pause as a count of 5600 then `1?;;`; `/` as the kit in BLACKJCK (as Q and W) and MASTER28; modulo 12 counted directly (HANGMN28) |
| LIGHTS14, CHOMP, FORM | 138 → 198, 277 → 376, 1049 → 1155 | the console escapes as the ANSI bytes B8Script's ANSI builds send (`/[` is ESC); small divides as loops |

**Speed.** Lite's dispatch is faster than B8Script's, so a program without divides runs faster: SIEVE, one
iteration, takes 74.5 M Z80 cycles on Lite against 109.4 M on B8Script's small Z80 build. D is about 90 times slower
than B8Script's `/`, so the programs that divide often are slower: PI, 100 digits, 4,911 M (15.8 times; about 20
minutes at 4 MHz), and MANDEL 1,556 M (9.6 times; about 6.5 minutes).

## The hard ones

With `/` easy, one form alone keeps 14 programs off Lite (the table above).

- **Timed keys: `n?` with n > 1, and a count from the stack (22 programs).** Frame timing and random seeds. Lite's
  `1?` never waits, so a loop's speed would depend on the CPU. Eight tweets need only `n?`, and all use it to seed
  their random numbers with the time a key took (`32767?`); BLACKJCK also pauses with `999?;;`. All eight are
  rewritten. On Lite the seed's wait never times out, where B8Script's gives up after about 32 seconds.
- **Console escapes (37 programs).** On an ANSI terminal Lite can send the same bytes itself (`"/[[H/[[J"$` for
  `/{`; `/~` with `#` for the numbers), but that runs the same on B8Script only where its console is ANSI; a build
  that calls the machine's own routines would print the codes as text. CHESS, LIGHTS14, CHOMP and FORM need only
  these. LIGHTS14, CHOMP and FORM are rewritten this way. CHESS can't be: it uses all 26 words and all 26 variables,
  so no cell is left for the heap top its `_` needs.
- **Events (33 programs).** Mostly `[3` (idle, 29 uses: animation while `0?` waits), then `[2` (end: put the screen
  back, 12), `[1` (break, 6) and `[0` (error, 3). The `[3` games could poll with `1?` in a loop instead; the others
  have no equivalent. REVERSE needs only events.
- **Hex loads (3 programs).** CPU-specific machine code. Lite can call it with `` ` `` and store its bytes with `.`
  into a space set aside, but it can't load hex.
