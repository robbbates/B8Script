# The corpus on B8S Lite

What B8S Lite lacks, for every `.B8S` in `games/` and `programs/`. The tables are `corpus.py`'s output.

- **as is**: none of the forms Lite lacks; it should run on Lite unchanged.
- **easy**: only forms with a direct, local emulation in Lite: `~` (`0 x-`), `|` (a+b-(a&b)), `^`, `\`
  (wrap the rest of the block in a `(`), `/;` (`/M/J`) and `/a` to `/z` (`"..."$ x@# "..."$`).
- **hard**: a form with none: `/` (divide), a timed or line key read, a console escape, an event, `_`, a hex load.

`\` counts as easy because the README lists it as emulated, but its rewrite is the least local: the rest of the block
moves inside a new one.

The counts are of uses in the text, read as the interpreter reads it (strings are stepped over; only their escapes
count). "`?` count not a literal" is a `?` whose count comes from the stack: in this corpus, always a frame loop that
passes the time left from one wait to the next.

| Program | Bytes | Class | `~` | `\|` | `^` | `\` | `/;` | `/a`-`/z` | `/` | `n?` n>1 | `?` count not a literal | `n~?` | `` /{ /} /\| /` /~ `` | `_` | events `[0`-`[3` | hex load |
|---|--:|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| games/tweet140/LANDER.B8S | 137 | easy |  |  |  |  | 1 | 4 |  |  |  |  |  |  |  |  |
| games/BATTLE.B8S | 2853 | hard | 7 | 5 | 27 | 2 | 8 | 3 | 8 |  |  |  | 12 | 4 | 1 |  |
| games/BREAKOUT.B8S | 1190 | hard | 7 | 3 | 7 | 2 | 6 | 3 | 6 |  | 1 |  | 18 | 1 | 2 |  |
| games/CHESS.B8S | 9595 | hard | 24 | 39 | 33 | 116 | 12 |  | 10 |  |  |  | 40 | 79 |  |  |
| games/CONNECT4.B8S | 744 | hard | 1 |  | 11 |  | 4 | 1 | 2 |  |  |  | 1 | 1 | 1 |  |
| games/DUNGEON.B8S | 1922 | hard | 7 | 5 | 14 | 6 | 8 | 6 | 7 |  |  |  | 12 | 3 | 2 |  |
| games/FIFTEEN.B8S | 961 | hard | 3 | 1 | 7 |  | 13 | 2 | 4 |  |  |  | 9 | 1 | 2 |  |
| games/G2048.B8S | 1418 | hard | 5 | 2 | 23 | 6 | 10 |  | 5 |  |  |  | 6 | 3 | 1 |  |
| games/GREED.B8S | 1127 | hard |  | 2 | 10 | 1 | 14 | 1 | 6 |  |  |  | 5 | 1 | 1 |  |
| games/HANGMAN.B8S | 1219 | hard |  | 1 | 8 |  | 8 | 1 | 2 |  |  |  | 2 | 1 | 1 |  |
| games/IDOL.B8S | 13607 | hard | 41 | 14 | 43 | 74 | 7 | 1 | 27 |  |  | 2 | 11 | 7 | 4 |  |
| games/INVADERS.B8S | 2369 | hard | 8 | 4 | 28 | 12 | 5 | 3 | 25 | 3 | 1 |  | 26 | 7 | 2 |  |
| games/KLONDIKE.B8S | 2275 | hard | 7 | 4 | 18 | 11 | 26 | 2 | 6 |  |  |  | 10 | 8 | 1 |  |
| games/LIFE.B8S | 325 | hard |  | 1 | 6 |  | 1 | 1 |  |  |  |  | 4 | 2 | 2 |  |
| games/LIGHTS.B8S | 1124 | hard | 2 | 3 | 13 | 1 | 13 | 4 | 3 |  |  |  | 10 | 2 | 1 |  |
| games/MASTER.B8S | 594 | hard |  |  | 11 |  | 9 | 3 | 2 |  |  |  | 1 | 2 | 1 |  |
| games/MAZE3D.B8S | 2208 | hard | 5 | 3 | 11 | 6 | 9 | 7 | 3 |  |  |  | 23 | 11 | 2 |  |
| games/MERCHANT.B8S | 1826 | hard | 7 | 4 | 16 | 7 | 7 | 4 | 6 |  |  |  | 3 | 4 | 1 |  |
| games/MINES.B8S | 1293 | hard | 4 | 5 | 15 | 3 | 14 |  | 3 |  |  |  | 5 | 3 | 1 |  |
| games/NIBBLE.B8S | 2520 | hard | 9 | 3 | 22 | 10 | 4 | 3 | 5 | 3 | 1 |  | 16 | 1 | 2 |  |
| games/QUBIC.B8S | 1673 | hard | 6 | 6 | 17 | 2 | 13 |  | 9 |  |  | 1 | 9 | 3 | 1 |  |
| games/REVERSI.B8S | 3720 | hard | 22 | 7 | 32 |  | 9 | 5 | 7 |  |  |  | 14 | 3 | 1 |  |
| games/ROBOTS.B8S | 1464 | hard | 13 | 2 | 14 | 4 | 7 | 5 | 7 |  |  |  | 19 | 2 | 1 |  |
| games/SUPERTRK.B8S | 3856 | hard | 13 | 7 | 25 | 10 | 40 | 7 | 11 |  |  |  | 4 | 4 | 1 |  |
| games/TETRIS.B8S | 1274 | hard | 5 | 2 | 15 |  | 7 | 2 | 7 |  | 1 |  | 10 | 2 | 2 |  |
| games/WUMPUS.B8S | 2498 | hard | 6 | 10 | 9 | 1 | 41 |  | 2 |  |  | 1 | 3 | 2 | 1 |  |
| games/tweet140/HILO.B8S | 140 | hard |  |  |  | 1 | 2 | 1 |  | 1 |  |  |  |  |  |  |
| games/tweet140/HURKLE.B8S | 140 | hard | 2 | 1 |  | 1 | 3 | 2 | 2 | 1 |  |  |  |  |  |  |
| games/tweet140/LIGHTS14.B8S | 138 | hard |  |  | 1 | 1 |  |  | 3 |  |  |  | 2 |  |  |  |
| games/tweet140/NIM.B8S | 137 | hard |  |  |  | 1 | 2 |  | 1 | 1 |  |  |  |  |  |  |
| games/tweet140/PIG.B8S | 140 | hard |  | 1 | 2 |  | 2 | 2 | 1 | 1 |  |  |  |  |  |  |
| games/tweet140/REFLEX.B8S | 140 | hard |  |  | 2 |  | 2 | 1 |  |  | 1 |  |  |  | 1 |  |
| games/tweet140/RPS.B8S | 138 | hard | 1 |  | 1 |  | 1 |  | 3 |  |  |  |  | 2 |  |  |
| games/tweet140/SIMON.B8S | 139 | hard | 1 |  | 1 |  | 1 |  | 1 | 2 |  |  | 2 |  |  |  |
| games/tweet140/SKI.B8S | 135 | hard | 2 |  | 4 | 2 | 1 |  | 1 |  | 1 |  |  |  |  |  |
| games/tweet280/BLACKJCK.B8S | 280 | hard | 1 | 1 | 1 |  | 4 | 1 | 2 | 2 |  |  |  |  |  |  |
| games/tweet280/BRKOUT28.B8S | 279 | hard | 4 |  | 2 |  |  | 1 | 2 | 1 | 1 |  | 8 | 2 |  |  |
| games/tweet280/CHOMP.B8S | 277 | hard | 1 | 2 | 2 | 1 | 1 |  | 5 |  |  |  | 2 | 1 |  |  |
| games/tweet280/COPTER.B8S | 260 | hard | 1 |  | 4 | 2 | 3 | 1 | 5 | 1 | 1 |  |  |  |  |  |
| games/tweet280/DUEL.B8S | 272 | hard |  | 1 | 3 |  |  |  | 1 |  | 1 |  | 7 | 2 | 1 |  |
| games/tweet280/HANGMN28.B8S | 277 | hard | 1 |  | 2 |  | 3 | 1 | 1 | 1 |  |  |  | 1 |  |  |
| games/tweet280/HOPPER.B8S | 280 | hard | 1 |  | 5 |  |  |  | 2 | 1 | 1 |  | 6 | 3 | 1 |  |
| games/tweet280/KINGDOM.B8S | 270 | hard |  |  | 4 | 2 | 2 | 4 | 4 |  |  |  |  |  |  |  |
| games/tweet280/MASTER28.B8S | 279 | hard |  |  |  | 1 | 3 | 1 | 2 | 1 |  | 1 |  | 2 |  |  |
| games/tweet280/MAZE.B8S | 271 | hard |  |  | 1 |  |  |  | 3 | 1 |  |  | 4 | 4 |  |  |
| games/tweet280/NIM357.B8S | 276 | hard |  | 1 | 1 | 2 | 2 |  |  |  |  |  |  | 1 |  |  |
| games/tweet280/REVERSE.B8S | 275 | hard | 1 |  | 6 | 1 | 2 |  | 3 |  |  |  |  | 1 | 1 |  |
| games/tweet280/SNAKE.B8S | 271 | hard |  |  | 2 | 1 |  | 1 | 2 |  | 1 |  | 5 | 2 | 1 |  |
| games/tweet280/TICTAC.B8S | 277 | hard | 3 | 5 |  | 1 | 1 |  | 1 |  |  |  |  |  |  |  |
| games/tweet280/WORDY.B8S | 278 | hard | 1 | 1 | 6 |  | 2 |  | 1 | 1 |  |  |  | 1 |  |  |
| programs/B8SCALC.B8S | 5732 | hard | 16 | 12 | 54 | 33 | 24 | 2 | 15 | 2 |  |  | 27 | 10 | 2 |  |
| programs/EVENTS.B8S | 2397 | hard |  | 2 | 4 | 1 | 74 | 4 | 1 |  |  |  | 28 | 1 | 6 |  |
| programs/FORM.B8S | 1049 | hard | 2 | 1 | 5 | 5 | 1 |  |  |  |  |  | 3 | 2 |  |  |
| programs/HEXLOAD.B8S | 248 | hard |  | 2 | 6 |  | 3 | 2 |  |  |  | 1 |  |  |  |  |
| programs/MANDEL.B8S | 290 | hard | 1 |  | 3 | 1 | 1 |  | 2 |  |  |  |  | 1 |  |  |
| programs/MON.B8S | 501 | hard | 5 | 4 | 9 | 1 | 4 |  | 2 |  |  | 1 |  | 1 |  |  |
| programs/PI.B8S | 649 | hard | 10 | 1 | 12 | 1 | 4 |  | 12 |  |  |  |  | 1 |  |  |
| programs/SIEVE.B8S | 227 | hard | 1 | 1 | 1 | 1 | 5 | 1 |  |  |  |  |  | 1 |  |  |
| programs/TINYBAS.B8S | 3772 | hard | 17 | 19 | 62 | 15 | 5 |  | 3 |  |  |  |  | 4 | 1 | 1 |
| programs/cpm/HEXDUMP.B8S | 890 | hard | 2 | 7 | 6 | 4 | 6 | 2 | 5 |  |  | 1 | 5 | 4 |  | 1 |
| programs/cpm/LEDIT.B8S | 1954 | hard | 3 | 3 | 8 | 20 | 14 |  |  |  |  | 3 |  | 7 | 1 | 7 |
| programs/small/MANDEL31.B8S | 294 | hard | 1 |  | 3 | 1 | 1 |  | 2 |  |  |  |  | 1 |  |  |
| programs/small/MON30.B8S | 433 | hard | 5 | 3 | 8 | 1 | 4 |  | 2 |  |  | 1 |  | 1 |  |  |

63 programs: 0 as is, 1 easy, 62 hard.

| Hard form | Programs using it | Hard only because of it |
|---|--:|---|
| `/` | 54 | KINGDOM, TICTAC |
| `n?` n>1 | 16 | HILO |
| `?` count not a literal | 11 |  |
| `n~?` | 9 | HEXLOAD |
| `` /{ /} /\| /` /~ `` | 37 |  |
| `_` | 49 | NIM357, SIEVE |
| events `[0`-`[3` | 33 |  |
| hex load | 3 |  |

## Confirmed

No program runs as is. LANDER, the one easy program, was rewritten (152 bytes, up from 137: it no longer fits its
140-byte tweet) and run on Lite with three key sequences, its original on `ref.py` with the same keys: the outputs are
the same. `python3 corpus.py --run` repeats this.

## The hard ones

Six programs are hard because of one form alone: KINGDOM and TICTAC (`/`), NIM357 and SIEVE (`_`), HILO (`n?`) and
HEXLOAD (`n~?`). Twelve hit two, and the other 44 three to six.

- **`_` (49 programs).** The heap is where arrays live. Lite has no other memory that a program may also use on
  B8Script: the letter cells give 26 cells, and writing into the program's own text works on Lite but is unsafe on
  B8Script (the spec's "changing the program's own text"). So every array, board or buffer needs `_`. This is the
  main wall. `n~?` (a line buffer) and hex loads (somewhere to put the code) hit it too.
- **`/` (54 programs).** Mostly a remainder for random ranges, and digits. A divide word written in Lite (shift and
  subtract) could stand in, at a cost in bytes and speed, but no one-line idiom does it.
- **Console escapes (37 programs).** On an ANSI terminal Lite can send the same bytes itself (`"/[[H/[[J"$` for
  `/{`; `/~` with `#` for the numbers), but that runs the same on B8Script only where its console is ANSI; a build
  that calls the machine's own routines would print the codes as text.
- **Events (33 programs).** Mostly `[3` (idle, 29 uses: animation while `0?` waits), then `[2` (end: put the screen
  back, 12), `[1` (break, 6) and `[0` (error, 3). The `[3` games could poll with `1?` in a loop instead; the others
  have no equivalent.
- **Timed keys: `n?` with n > 1, and a count from the stack (22 programs).** Frame timing and random seeds (HILO's
  `32767?` keeps the time left as its seed). Lite's `1?` never waits, so a loop's speed would depend on the CPU.
- **`n~?` (9 programs).** The reading is a small `0?` loop, but it needs a buffer: the `_` wall.
- **Hex loads (3 programs).** CPU-specific machine code; Lite can call it with `` ` `` but has nowhere to put it.
