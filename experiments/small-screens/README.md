# Small screens

A survey of how the programs in `games/` and `programs/` fit screens narrower than 80 columns, such as the Commodore 64 (40 × 25) and the 32-column machines (ZX Spectrum, MC-10 and the like). Nothing here changes a program: it is the measurements, the proposed fixes and the decisions so far, kept for when the reformatting is taken up.

## The tools

Run from the root of the repository. Both use the reference interpreter (`B8Script-interpreters/testing/ref.py`) and the same six key scripts for every program, and play the output on an ANSI screen model.

| File | What it does |
|---|---|
| `survey.py [NAME...]` | For each program, the widest column and lowest row it draws, whether it places the cursor (`/~`), and the C64 problem characters it prints. About 10 minutes for all |
| `snapshot.py NAME...` | The program's screen as it was when it first drew its widest column |
| `screen.py` | What the two share: the key scripts, the runs and the screen model |
| `snapshots.txt` | The snapshots of every program wider than 32 columns (but the running text of HILO, KINGDOM and TINYBAS) |

The widths are what the key scripts reached: a screen they never got to could be wider. A few programs have key scripts of their own as well, and a few run on a checked build (`screen.py`, `EXTRA` and `CHECKED`). GREED, NIBBLE and INVADERS ask for the size of their screen at the start: every key script picks the small one first (`SMALL`), so they are measured at the size that fits 32 columns. A row count of 30 means the program scrolls (the model caps at 30).

## Decisions so far

- **Where the small versions go.** A program that loses nothing at the small width is changed in place. One that would lose something on an 80-column screen keeps its original, and its small copy goes in a small-screens folder (`games/small/`, and `programs/small/` if needed).
- **The width:** 32 columns for every small program, so the 32-column machines are covered as well as the 40-column ones. No narrower versions (the VIC-20's 22): its users can do their own fitting.
- **Characters:** B8Script is ASCII, and programs don't avoid symbols for the C64's sake. A note about the C64 goes in the docs. The C64 has no glyph for `\ ^ _ ` { | } ~` (it shows its own symbols, such as £ ↑ ←, or graphics). Whether a C64 interpreter swaps letter case (which plain ASCII needs in its lowercase mode) is still to confirm.

### Decided on 2026-12-15

- **Before and after 1.0.** Fitting to 32 is part of 1.0 for the easy programs, plus GREED, QUBIC and NIBBLE. The other moderate ones and IDOL are on hold (Robb, 2026-12-22): they stay 80 columns for now.
- **BLACKJCK:** the computer's ("Me") hand goes on the next line. A line with many small cards may wrap, and that's fine.
- **MAZE:** 31 wide and 23 tall, with "Out in n keys" on the line right under the maze.
- **REVERSI and CHESS:** the extra gap after the row numbers on the left removed; the help and the messages under the board.
- **GREED:** a choice of screen size; its text squeezed to the left.
- **QUBIC:** the layers stacked down the screen from the top left, "Layer n" to the right of each, a blank line between, each layer 4 columns further right than the one above (a 3D look, about 23 rows). The help at the top right, the entry to the right of the layers. If that costs much more code than a plain vertical stack, a plain stack (left to the coordinator).
- **NIBBLE:** a choice of 2 columns a cell or 1, with the text under the maze, the layout worked out from the cell width (the maze is already stored one byte a cell).
- **GREED's and NIBBLE's size** is a question at the start, like NIBBLE's speed choice.
- **MINES:** a 15 × 16 field (15 columns, 16 rows), keeping the spaces between cells and the box, but no space between each side wall and the outermost cells: 31 wide. It plays much the same.

### Decided on 2026-12-16

- **MANDEL and MON** stay as they are: MANDEL is a benchmark whose picture and times are compared, and MON's text column is half its use. Their copies for 32 columns are in `programs/small/`: MANDEL31 (31 × 11, the same span and arithmetic) and MON30 (8 bytes a line, no text column, a typed line of 30 at most).
- **SUPERTRK's galaxy map** has its rows lettered A to H, each letter right against the first cell, and the status names the quadrant the same way (E1: row E, column 1).

### The easy seven, as built (2026-12-16)

The layouts drafted in a chat on 2026-12-12, built with the changes noted.

- **KLONDIKE:** the header `KLONDIKE  draw 1  h help  q quit`, `Stock  Waste` and `Foundations` on line 1, and the stock, waste and foundations on line 2, the last foundation ending at column 32. `Move:` on line 3 echoes the source and the destination, and the message follows at column 11, without its period. The help is an h screen, and any key returns. The opening question, `Draw 1 or 3 at a time? (1/3)`, is asked once and ignores other keys. On a win the board is empty, so `All 52 are home. You win!` and `Play again?` take lines 3 and 5.
- **FIFTEEN:** the box at the left, the header `FIFTEEN` and the help `w a s d slide  q gives up`, `Moves n` under the board, and `Solved in n moves!` and `Play again? (y/n)` on two lines.
- **G2048:** cells 7 columns wide (6 inside, room for 131072), the board at column 0, the header `2048   w a s d slide   q quits` on line 0, and the score and the messages under the board.
- **MINES:** the 15 × 16 field decided above, 31 wide, and 38 mines (40 on 256 cells is 37.5 on 240). The header on two lines, the field's box under it, the messages under the box.
- **LIGHTS:** the board at column 4, the help on two lines, the opening text wrapped at 32.
- **REVERSI:** the row digits right against the board (columns 0 and 18), the title and the sides on line 0, then under the board the counts or how deep it has thought, its move, and the keys on four lines.
- **CHESS:** the frame right against the squares, with the rank digits outside it (28 columns), the name, your side and the level on line 0, and under the board the last move, check, thinking, your move and "That is not a legal move.". CHESS.TXT went from 18,211 bytes to 18,176.

### GREED, QUBIC and NIBBLE, as built (2026-12-16)

- **GREED:** `Field 30 or 70 wide? (3/7)` at the start, asked once; other keys are ignored. The 30 × 20 field with its frame is 32 wide, the 70 × 20 one 72. The same code draws both: everything that depends on the width works from the length of a row with its border. Under the field, from column 0: the score on line 22, and on line 23 the keys (`qweadzxc move  h hints  Q quits`), which a message replaces until the next move. A game ends with `No moves. Play again? (y/n)`.
- **QUBIC:** the staggered stack as decided: it cost 4 bytes more than a plain stack would (in P). Each layer is six rows: `1 2 3 4  Layer n`, its four rows, a blank. Layer n starts 4 columns right of the one above. The title and how to type a move are at the top right (rows 1 to 4, column 11); right of layer 2 (rows 7 to 10, column 15) are the machine's move, `Move:` with your typing, a complaint (`Three digits 1-4`, `Cell is taken.`) and the result. `Play again?` is on row 23. Its widest column, 32, is the `y` you type after `Do you want to go first? (y/n)`.
- **NIBBLE:** `Cells 1 or 2 wide? (1/2)` after the speed, asked once. A cell's screen column is its maze column times that width; with two, the column between two walls is still drawn. The maze is on lines 0 to 20 (28 wide at 1, 55 at 2), and under it, from column 0: the score, lives and level on line 21, the name and the keys on line 22, and `READY!` or `GAME OVER  Play again? (y/n)` on line 23. It plays the same at both widths.

### TETRIS, as built (2026-12-16)

- **TETRIS** is fitted before 1.0 (Robb, 2026-12-16). The well is as it was, 24 wide, now on lines 1 to 21. Line 0 holds `TETRIS   Level n   Lines n`, and the keys go under the well on lines 22 and 23 (`a d move  w rotate  s down`, `space drop  q quit`). At the end, `GAME OVER` and `Play again? (y/n)` take those two lines. The title's text is wrapped at 32. It plays the same.

## The programs

Measured on 2026-12-16. Width is the widest column now, rows the lowest row. **40** and **32** say whether it fits each. **Ease** is the work to bring it to 32: *none*, *easy* (moving or rewording text), *moderate* (constants or drawing code), *hard* (the game itself changes), or *kept* (it stays as it is, and a copy in a small-screens folder fits 32). **1.0** marks the programs fitted to 32 before 1.0, as decided above. Where an opening text is wider than the game's own screen, both are named.

### Programs that draw a screen

| Program | Width | Rows | 40 | 32 | What is wide | Proposed fix | Ease | 1.0 | C64 |
|---|---|---|---|---|---|---|---|---|---|
| IDOL | 80 | 24 | no | no | A 56-wide star map, a 21-wide panel, an 80-wide status line | The map smaller, the panel and status below. Every jump range and distance is in map units, so the balance of the game changes: a design chat first | hard | after | `\|` |
| BATTLE | 79 | 23 | no | no | Two 10 × 10 boards side by side, two columns per cell | Cells one column wide (`ABCDEFGHIJ`): two boards in 28 | moderate | after | |
| ROBOTS | 79 | 24 | no | no | A 60 × 20 arena and a side panel | A 30 × 20 arena, the panel on the bottom lines | moderate | after | `\|` |
| B8SCALC | 75 | 24 | no | no | The sheet: 8 columns of 9 (71), and the help page (75). Made for 80 × 24 | A small copy: 3 columns on screen that follow the cursor, the help rewrapped | moderate | after | |
| BREAKOUT | 74 | 24 | no | no | 12 bricks 4 wide, and a side panel | 7 bricks (30 wide), the panel on the top line | moderate | after | `\|` |
| DUNGEON | 69 | 21 | no | no | The status line (69); the map is exactly 40 | Two status lines; at 32 the map itself must shrink | moderate | after | |
| MAZE3D | 64 | 21 | no | no | The 3D view (46) and a side panel | The view scaled to 30, the panel below | moderate | after | `\ _ \|` |
| SNAKE | 32 | 18 | yes | yes | | | none | yes | |
| DUEL | 32 | 18 | yes | yes | | | none | yes | |
| BRKOUT28 | 32 | 22 | yes | yes | | | none | yes | |
| LIFE | 32 | 17 | yes | yes | | | none | | |
| EVENTS | 32 | 19 | yes | yes | | | none | yes | |
| KLONDIKE | 32 | 15 | yes | yes | | | none | yes | |
| GREED | 32 | 24 | yes | yes | | | none | yes | `\|` |
| QUBIC | 32 | 23 | yes | yes | | | none | yes | |
| MAZE | 31 | 24 | yes | yes | | | none | yes | |
| INVADERS | 31 | 24 | yes | yes | | | none | | |
| FORM | 31 | 14 | yes | yes | | | none | yes | |
| FIFTEEN | 31 | 17 | yes | yes | | | none | yes | `\|` |
| MINES | 31 | 24 | yes | yes | | | none | yes | `\|` |
| LIGHTS | 31 | 19 | yes | yes | | | none | yes | `\|` |
| REVERSI | 31 | 24 | yes | yes | | | none | yes | |
| CHESS | 31 | 23 | yes | yes | | | none | yes | `\|` |
| G2048 | 30 | 24 | yes | yes | | | none | yes | `\|` |
| NIBBLE | 30 | 24 | yes | yes | | | none | yes | |
| CONNECT4 | 29 | 15 | yes | yes | | | none | | |
| HEXDUMP (cpm) | 28 | 1 | yes | yes | | | none | | |
| TETRIS | 27 | 24 | yes | yes | | | none | yes | |
| HOPPER, CHOMP, LIGHTS14 | 16 or less | 8 | yes | yes | | | none | | |

KLONDIKE's key scripts reach row 15; a long pile can reach row 23. GREED, NIBBLE and INVADERS are measured with the small choice; the large one is for wider screens (GREED's wide field is 72 wide, NIBBLE's maze 55 at two columns a cell, INVADERS's 64-column field reaches column 63). DUEL's arena is 32 wide; its key script turns back at column 27. MAZE's key script doesn't walk out, so it measures 23 rows; "Out in n keys" is on the 24th. LIFE draws only while no key is waiting, so it has a key script of its own with no keys; B8SCALC and EVENTS are run on a checked build (`screen.py`).

### Programs that scroll text

Long lines wrap at the screen's edge. Prose survives that; tables and pictures don't.

| Program | Width | 40 | 32 | What is wide | Proposed fix | Ease | 1.0 | C64 |
|---|---|---|---|---|---|---|---|---|
| MANDEL | 78 | no | no | The picture | Kept as it is, as decided above; MANDEL31 is its copy | kept | yes | `~` |
| MON | 73 | no | no | 16 bytes a line | Kept as it is, as decided above; MON30 is its copy | kept | yes | |
| TINYBAS | 73 | yes | yes | Only the player's own typing, echoed | | none | | |
| HILO, KINGDOM | long | yes | yes | Running text with no line ends: it wraps harmlessly | | none | | |
| SUPERTRK | 32 | yes | yes | | | none | yes | |
| WUMPUS | 32 | yes | yes | | | none | yes | |
| MASTER | 31 | yes | yes | | | none | yes | |
| MERCHANT | 31 | yes | yes | | | none | yes | |
| MANDEL31 (small) | 31 | yes | yes | | | none | yes | `~` |
| MON30 (small) | 31 | yes | yes | Only the player's own typing, echoed: a line of 30 at most | | none | yes | |
| HANGMAN | 30 | yes | yes | | | none | yes | `\ _ \|` |
| SIEVE | 26 | yes | yes | | | none | yes | |
| MASTER28 | 25 | yes | yes | | | none | yes | |
| NIM357 | 24 | yes | yes | | | none | yes | |
| PI | 20 | yes | yes | | | none | yes | |
| BLACKJCK | 19 | yes | yes | | | none | yes | |
| COPTER, PIG, LEDIT (cpm), LANDER, NIM, SKI, REFLEX, REVERSE, WORDY, RPS, SIMON, HURKLE, TICTAC, HANGMN28 | 32 or less | yes | yes | | | none | | COPTER, SKI `\|`; HANGMN28 `_` |

## Counts

| | At 40 | At 32 |
|---|---|---|
| Fit already | 52 | 52 |
| Kept, with a small copy | 2 (MANDEL, MON) | 2 (MANDEL, MON) |
| Need work | 7 | 7 |
| of which moderate | 6 | 6 |
| of which hard | 1 (IDOL) | 1 (IDOL) |
| Fitted before 1.0 | | 29, all done: 27 fitted (SNAKE, DUEL, MAZE, BRKOUT28, NIM357, MASTER28, BLACKJCK, WUMPUS, SUPERTRK, MASTER, MERCHANT, HANGMAN, SIEVE, PI, EVENTS, FORM, KLONDIKE, FIFTEEN, G2048, MINES, LIGHTS, REVERSI, CHESS, GREED, QUBIC, NIBBLE, TETRIS), MANDEL and MON kept with their copies |
| On hold | | 7 (BATTLE, ROBOTS, B8SCALC, BREAKOUT, DUNGEON, MAZE3D, IDOL) |
