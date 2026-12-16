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

The widths are what the key scripts reached: a screen they never got to could be wider. A few programs have key scripts of their own as well, and a few run on a checked build (`screen.py`, `EXTRA` and `CHECKED`). A row count of 30 means the program scrolls (the model caps at 30).

## Decisions so far

- **Where the small versions go.** A program that loses nothing at the small width is changed in place. One that would lose something on an 80-column screen keeps its original, and its small copy goes in a small-screens folder (`games/small/`, and `programs/small/` if needed).
- **The width:** 32 columns for every small program, so the 32-column machines are covered as well as the 40-column ones. No narrower versions (the VIC-20's 22): its users can do their own fitting.
- **Characters:** B8Script is ASCII, and programs don't avoid symbols for the C64's sake. A note about the C64 goes in the docs. The C64 has no glyph for `\ ^ _ ` { | } ~` (it shows its own symbols, such as £ ↑ ←, or graphics). Whether a C64 interpreter swaps letter case (which plain ASCII needs in its lowercase mode) is still to confirm.

### Decided on 2026-12-15

- **Before and after 1.0.** Fitting to 32 is part of 1.0 for the easy programs, plus GREED, QUBIC and NIBBLE. The other moderate ones and IDOL come after 1.0.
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

### Layouts drafted

These were worked out in a chat on 2026-12-12 and are drafts, not final.

**KLONDIKE** (in place; 80 to 32 × 24)
- Header `KLONDIKE  draw 1  h help  q quit`, its right edge at column 32 (the 7th pile's right edge).
- `Stock  Waste` at the left; `Foundations` and `-- -- -- --` right-aligned to column 32.
- `Move: w 3  That doesn't go there` on one line under the stock line. Messages lose their periods (`That doesn't go there`, `The waste is empty`, `That pile is empty`). The win message goes on the Move line alone.
- The help moves to an h screen: the old help text, with "A move is a source, then a destination:" split over two lines. Any key returns.
- The opening question becomes `Draw 1 or 3 at a time? (1/3)`. The rules text is wrapped at 32.
- Smallest possible: 20 columns (piles 3 apart), but it needs 24 rows whatever the width.

**FIFTEEN** (in place; 79 to 25)
- Keep the box (it uses `|`, which the C64 shows as a graphic: accepted).
- The board goes at the left, not centred. Header `FIFTEEN`, help `w a s d slide  q gives up`, and `Moves n` under the board. The rules text is wrapped at 32.
- "Solved in n moves! Play again? (y/n)" (39) goes on two lines.

**G2048** (in place; 76 to 30)
- Cells 7 columns wide (6 inside, room for 16384), 3 rows tall as now; the board at the left with no indent.
- Header `2048   w a s d slide   q quits`. `You made 2048! Keep going.` `No more moves. Score n.` and `Play again? (y/n)` on separate lines. The rules text is wrapped at 32. Keeps `|`.

**MINES** (in place; 76 to 31). The field is 15 × 16, decided above: the spaces between cells and the box kept, no space between each side wall and the outermost cells. The header splits into `MINESWEEPER  f flags  q quits` and `w a s d move  space opens`.

## The programs

Measured on 2026-12-16. Width is the widest column now, rows the lowest row. **40** and **32** say whether it fits each. **Ease** is the work to bring it to 32: *none*, *easy* (moving or rewording text), *moderate* (constants or drawing code), *hard* (the game itself changes), or *kept* (it stays as it is, and a copy in a small-screens folder fits 32). **1.0** marks the programs fitted to 32 before 1.0, as decided above. Where an opening text is wider than the game's own screen, both are named.

### Programs that draw a screen

| Program | Width | Rows | 40 | 32 | What is wide | Proposed fix | Ease | 1.0 | C64 |
|---|---|---|---|---|---|---|---|---|---|
| IDOL | 80 | 24 | no | no | A 56-wide star map, a 21-wide panel, an 80-wide status line | The map smaller, the panel and status below. Every jump range and distance is in map units, so the balance of the game changes: a design chat first | hard | after | `\|` |
| KLONDIKE | 80 | 24 | no | no | The help column at 41–80 | Drafted above | easy | yes | |
| BATTLE | 79 | 23 | no | no | Two 10 × 10 boards side by side, two columns per cell | Cells one column wide (`ABCDEFGHIJ`): two boards in 28 | moderate | after | |
| FIFTEEN | 79 | 17 | no | no | The help line; the board centred at 29 | Drafted above | easy | yes | `\|` |
| GREED | 79 | 24 | no | no | A 70 × 20 grid | Decided above: a choice of size at the start, the text squeezed to the left | moderate | yes | `\|` |
| ROBOTS | 79 | 24 | no | no | A 60 × 20 arena and a side panel | A 30 × 20 arena, the panel on the bottom lines | moderate | after | `\|` |
| G2048 | 76 | 24 | no | no | Cells 8 wide; message lines | Drafted above | easy | yes | `\|` |
| MINES | 76 | 24 | no | no | The header (65); the box is 35 | Decided above: a 15 × 16 field, 31 wide; the header on two lines | easy | yes | `\|` |
| QUBIC | 76 | 15 | no | no | Four 4 × 4 layers side by side (64) | Decided above: the layers stacked down the screen, each 4 columns right of the one above (about 23 rows) | moderate | yes | |
| B8SCALC | 75 | 24 | no | no | The sheet: 8 columns of 9 (71), and the help page (75). Made for 80 × 24 | A small copy: 3 columns on screen that follow the cursor, the help rewrapped | moderate | after | |
| BREAKOUT | 74 | 24 | no | no | 12 bricks 4 wide, and a side panel | 7 bricks (30 wide), the panel on the top line | moderate | after | `\|` |
| LIGHTS | 73 | 18 | no | no | The opening text (73); the help line (69); the board centred at 26 | Recentre, split the help, rewrap the text (the board is 23) | easy | yes | `\|` |
| REVERSI | 72 | 19 | no | no | The opening text (72); the side panel at 29–65 | Decided above: no gap after the row numbers, the help and messages under the board (22) | easy | yes | |
| NIBBLE | 71 | 24 | no | no | The maze in two-column cells (55), a side panel | Decided above: a choice of 2 columns a cell or 1, the text under the maze | moderate | yes | |
| CHESS | 69 | 16 | no | no | The opening text (69); the messages at 33–57 beside the framed board (31) | Decided above: no gap after the row numbers, the messages under the board | easy | yes | `\|` |
| DUNGEON | 69 | 21 | no | no | The status line (69); the map is exactly 40 | Two status lines; at 32 the map itself must shrink | moderate | after | |
| MAZE3D | 64 | 21 | no | no | The 3D view (46) and a side panel | The view scaled to 30, the panel below | moderate | after | `\ _ \|` |
| TETRIS | 50 | 23 | no | no | The well (24) and its panel beside it | Level and lines on the top line, the keys on a help screen or under the well | moderate | after | |
| SNAKE | 32 | 18 | yes | yes | | | none | yes | |
| DUEL | 32 | 18 | yes | yes | | | none | yes | |
| BRKOUT28 | 32 | 22 | yes | yes | | | none | yes | |
| LIFE | 32 | 17 | yes | yes | | | none | | |
| EVENTS | 32 | 19 | yes | yes | | | none | yes | |
| MAZE | 31 | 24 | yes | yes | | | none | yes | |
| FORM | 31 | 14 | yes | yes | | | none | yes | |
| CONNECT4 | 29 | 15 | yes | yes | | | none | | |
| HEXDUMP (cpm) | 28 | 1 | yes | yes | | | none | | |
| HOPPER, CHOMP, LIGHTS14 | 16 or less | 8 | yes | yes | | | none | | |

KLONDIKE measures 30 rows because one key script repeats its first question until the screen scrolls; its game screen is 24. DUEL's arena is 32 wide; its key script turns back at column 27. MAZE's key script doesn't walk out, so it measures 23 rows; "Out in n keys" is on the 24th. LIFE draws only while no key is waiting, so it has a key script of its own with no keys; B8SCALC and EVENTS are run on a checked build (`screen.py`).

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
| Fit already | 41 | 41 |
| Kept, with a small copy | 2 (MANDEL, MON) | 2 (MANDEL, MON) |
| Need work | 18 | 18 |
| of which easy | 7 | 7 |
| of which moderate | 10 | 10 |
| of which hard | 1 (IDOL) | 1 (IDOL) |
| Fitted before 1.0 | | 28: 16 done (SNAKE, DUEL, MAZE, BRKOUT28, NIM357, MASTER28, BLACKJCK, WUMPUS, SUPERTRK, MASTER, MERCHANT, HANGMAN, SIEVE, PI, EVENTS, FORM), MANDEL and MON kept with their copies, the 7 easy left (KLONDIKE, FIFTEEN, G2048, MINES, LIGHTS, REVERSI, CHESS), GREED, QUBIC, NIBBLE |
| After 1.0 | | 8 (BATTLE, ROBOTS, B8SCALC, BREAKOUT, DUNGEON, MAZE3D, TETRIS, IDOL) |
