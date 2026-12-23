# Programs for B8S Lite (experimental)

[B8S Lite](../B8Script-interpreters/z80/lite/README.md) is an experimental 768-byte interpreter for a subset of
B8Script, with a line editor, for the Z80 under CP/M. Every Lite program also runs unchanged on B8Script.

These are Lite versions of programs in [`games/`](../games/) and [`programs/`](../programs/), at the same paths as
their originals, which stay as they are. Each `.TXT` is its original with only what Lite lacks written another way,
and its `.B8S` is made from it with `b8strip.py`.
Each one prints what its original prints, with the same keys, on Lite and on B8Script, but for what
[Where a Lite version differs](#where-a-lite-version-differs) lists:
`python3 corpus.py --run`, in the interpreter's folder, checks them all. Its
[`CORPUS.md`](../B8Script-interpreters/z80/lite/CORPUS.md) says why these programs and not the others, and how each
missing command is written in Lite.

Run one on CP/M with `LITE NAME.B8S`, then G and Return. Some are in the web player too, under "B8S Lite
(experimental)".

Every program has its string escapes (`/;` for a new line, `/a` for a variable's value) and its `\` written out, where
it uses them. The table says that as "the escapes" and "`\`", and gives what else changed.

- **Memory past the text**: Lite has no heap (`_`), so the program uses the free memory past the end of its text, and
  its main program is a word, run last.
- **The high byte**: Lite's `/` takes no number below 0, so the high byte of a cell is read from memory.
- **ANSI codes**: Lite has no console escapes, so the program sends the codes that B8Script's ANSI builds send. It
  needs an ANSI terminal, on B8Script too.
- **A waiting word for the idle event**: Lite has no events. Where the original's idle event only counts the time, to
  seed its random numbers, a word (K, in most) waits for the key and counts.
- **No end event**: the original's shows the cursor again however the program ends. The Lite version shows it when it
  ends by itself, but a Ctrl-C at a wait leaves it hidden.

| Program | What changed for Lite |
|---|---|
| `games/BATTLE.B8S` | The escapes; `\`; ANSI codes; memory past the text; the high byte; a waiting word for the idle event. |
| `games/BREAKOUT.B8S` | The escapes; `\`; ANSI codes; memory past the text; the high byte; a waiting word for the idle event; no end event. |
| `games/CONNECT4.B8S` | The escapes; ANSI codes; memory past the text; the high byte; a waiting word for the idle event. |
| `games/DUNGEON.B8S` | The escapes; `\`; ANSI codes; memory past the text; the high byte; a waiting word for the idle event; no end event. |
| `games/FIFTEEN.B8S` | The escapes; ANSI codes; memory past the text; the high byte; a waiting word for the idle event; no end event. |
| `games/G2048.B8S` | The escapes; `\`; ANSI codes; memory past the text; the high byte; a waiting word for the idle event. |
| `games/GREED.B8S` | The escapes; `\`; ANSI codes; memory past the text; the high byte; a waiting word for the idle event. |
| `games/HANGMAN.B8S` | The escapes; ANSI codes; memory past the text; the high byte; a waiting word for the idle event. |
| `games/IDOL.B8S` | The escapes; `\`; ANSI codes; memory past the text; the 77 anonymous blocks as named ones; the title counts the time in its own loop; the divides of numbers below 0; no break event. |
| `games/INVADERS.B8S` | The escapes; `\`; ANSI codes; memory past the text; the high byte; a waiting word for the idle event; no end event, so there is a key to end it. |
| `games/KLONDIKE.B8S` | The escapes; `\`; ANSI codes; memory past the text; the high byte; a waiting word for the idle event. |
| `games/LIFE.B8S` | The escapes; ANSI codes; memory past the text; a waiting word for the idle event, which runs the generations; no end event. |
| `games/LIGHTS.B8S` | The escapes; `\`; ANSI codes; memory past the text; the high byte; a waiting word for the idle event. |
| `games/MASTER.B8S` | The escapes; ANSI codes; memory past the text; the high byte; a waiting word for the idle event. |
| `games/MAZE3D.B8S` | The escapes; `\`; ANSI codes; memory past the text; the high byte; a waiting word for the idle event; no end event; two words written out, to free their letters. |
| `games/MERCHANT.B8S` | The escapes; `\`; ANSI codes; memory past the text; the high byte; a waiting word for the idle event. |
| `games/MINES.B8S` | The escapes; `\`; ANSI codes; memory past the text; the high byte; a waiting word for the idle event. |
| `games/NIBBLE.B8S` | The escapes; `\`; ANSI codes; memory past the text; the high byte; a waiting word for the idle event; no end event; one word written out, to free its letter. |
| `games/QUBIC.B8S` | The escapes; `\`; ANSI codes; memory past the text; the high byte; a waiting word for the idle event. |
| `games/REVERSI.B8S` | The escapes; ANSI codes; memory past the text; the high byte; a waiting word for the idle event, which also runs the search on your time; the divides of numbers below 0; two words written out, to free their letters. |
| `games/ROBOTS.B8S` | The escapes; `\`; ANSI codes; memory past the text; the high byte; a waiting word for the idle event. |
| `games/SUPERTRK.B8S` | The escapes; `\`; ANSI codes; memory past the text; the high byte; a waiting word for the idle event. |
| `games/TETRIS.B8S` | The escapes; ANSI codes; memory past the text; the high byte; a waiting word for the idle event; no end event. |
| `games/WUMPUS.B8S` | The escapes; `\`; ANSI codes; memory past the text; the high byte; a waiting word for the idle event. |
| `games/tweet140/HILO.B8S` | The escapes; `\`. |
| `games/tweet140/HURKLE.B8S` | The escapes; `\`. |
| `games/tweet140/LANDER.B8S` | The escapes. |
| `games/tweet140/LIGHTS14.B8S` | ANSI codes; `\`. |
| `games/tweet140/NIM.B8S` | The escapes; `\`. |
| `games/tweet140/PIG.B8S` | The escapes. |
| `games/tweet140/REFLEX.B8S` | The escapes; the idle event that counts the ms as a word, K, that waits for the key and counts. |
| `games/tweet140/RPS.B8S` | The escapes; memory past the text. |
| `games/tweet140/SIMON.B8S` | The escapes; ANSI codes; the high byte. |
| `games/tweet140/SKI.B8S` | The escapes; `\`; the high byte. |
| `games/tweet280/BLACKJCK.B8S` | The escapes; the high byte. |
| `games/tweet280/BRKOUT28.B8S` | The escapes; ANSI codes; memory past the text. |
| `games/tweet280/CHOMP.B8S` | The escapes; `\`; ANSI codes; memory past the text. |
| `games/tweet280/COPTER.B8S` | The escapes; `\`; the high byte. |
| `games/tweet280/DUEL.B8S` | ANSI codes; memory past the text; no end event. |
| `games/tweet280/HANGMN28.B8S` | The escapes; memory past the text. |
| `games/tweet280/HOPPER.B8S` | ANSI codes; memory past the text; the frame count kept from going below 0 before its divide; no end event. |
| `games/tweet280/KINGDOM.B8S` | The escapes; `\`; the high byte; a number that wraps below 0 isn't divided. |
| `games/tweet280/MASTER28.B8S` | The escapes; `\`; memory past the text; the high byte. |
| `games/tweet280/MAZE.B8S` | ANSI codes; memory past the text; the state's top four bits from the high byte. |
| `games/tweet280/NIM357.B8S` | The escapes; `\`; memory past the text. |
| `games/tweet280/REVERSE.B8S` | The escapes; `\`; memory past the text; the high byte; the idle event that stirs the random numbers as a word, K, that waits for the key and counts. |
| `games/tweet280/SNAKE.B8S` | The escapes; `\`; ANSI codes; memory past the text; the high byte; no end event. |
| `games/tweet280/TICTAC.B8S` | The escapes; `\`; the halving of −32768 done by hand. |
| `games/tweet280/WORDY.B8S` | The escapes; memory past the text. |
| `programs/B8SCALC.B8S` | The escapes; `\`; ANSI codes; memory past the text; the divides of numbers below 0; errors found by looking at what a formula leaves, as there is no error event; no break event. |
| `programs/FORM.B8S` | The escapes; `\`; ANSI codes; memory past the text; the 14 anonymous blocks as named ones. |
| `programs/HEXLOAD.B8S` | The escapes. |
| `programs/MANDEL.B8S` | The escapes; `\`; memory past the text; the signed divide by 64 as a divide of the number's size, with its sign put back. |
| `programs/MON.B8S` | The escapes; `\`; memory past the text; the high byte. |
| `programs/PI.B8S` | The escapes; `\`; memory past the text. |
| `programs/SIEVE.B8S` | The escapes; `\`; memory past the text. |
| `programs/TINYBAS.B8S` | The escapes; `\`; memory past the text; the divides of numbers below 0; the hex load as two stores; a key looked for with `1?` in place of the break event. |
| `programs/cpm/HEXDUMP.B8S` | The escapes; `\`; ANSI codes; memory past the text; the machine code loaded from a string of hex digits. |
| `programs/cpm/LEDIT.B8S` | The escapes; `\`; memory past the text; the machine code loaded from strings of hex digits; no break event. |
| `programs/small/MANDEL31.B8S` | As MANDEL. |
| `programs/small/MON30.B8S` | As MON. |

## Where a Lite version differs

What each of these no longer does, or does another way. The rest play as their originals do.

- **All those with no end event** (BREAKOUT, DUNGEON, FIFTEEN, INVADERS, LIFE, MAZE3D, NIBBLE, TETRIS, DUEL, HOPPER,
  SNAKE): a Ctrl-C at a wait leaves the cursor hidden. NIBBLE may leave a colour set too.
- **INVADERS**: the original ends only with Ctrl-C. Here q ends a game, and q after a game ends the program.
- **HOPPER**: after some minutes the lanes may move out of step, once.
- **REVERSI**: on your time the computer thinks a little slower, as each look at the keyboard takes about a ms.
- **IDOL**: Ctrl-C stops the game at once. The original shows the save code and asks whether to quit; q still does both.
- **TINYBAS**: Esc stops a running BASIC program, not Ctrl-C. BASIC looks for it at the end of each line and at each
  GOTO, and any other key it finds there is lost, so a key can't be typed ahead of an INPUT. Ctrl-C at a wait goes back
  to Lite's editor. Lite can't read where its memory ends, so BASIC's is the number C000h (the word A, on the program's
  first line). That needs a CP/M of 56 KB or more; change the number for another.
- **B8SCALC**: Lite has no error event, so the program finds an error by what the formula leaves:
  - ERR S and ERR s come from 96 known numbers put under each formula; ERR Z from a divide word, R, that every `/` in a
    formula runs. So R is no longer free: a formula that names R divides, where the original shows ERR U.
  - **A formula that never ends can't be stopped.** There is no break event and so no ERR B; only a reset gets out of
    `1(1)`. Save the sheet before you try a loop.
- **HEXDUMP**, **LEDIT**: neither checks that it is on CP/M first, as Lite runs nowhere else. On B8Script, run them only
  with a CP/M runner.
- **LEDIT**: **a Ctrl-C at a prompt leaves, and the text is lost.** The original asks whether to save first. Write often,
  and leave with Q. A typed line can be longer than 127 characters.

Lite starts a new line itself after a line is typed, so some programs show an empty line there that the original
doesn't.

## The ones that aren't here

- **CHESS** uses all 26 words and all 26 variables, so none is left for what Lite needs in place of the heap.
- **EVENTS** is a tour of the events themselves, and Lite has none: with stand-ins there would be nothing to show.
