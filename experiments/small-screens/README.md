# Small screens

A survey of how the programs in `games/` and `programs/` fit screens narrower than 80 columns, such as the Commodore 64 (40 × 25) and the 32-column machines (ZX Spectrum, MC-10 and the like). Nothing here changes a program: it is the measurements, the proposed fixes and the decisions so far, kept for when the reformatting is taken up.

## The tools

Run from the root of the repository. Both use the reference interpreter (`B8Script-interpreters/testing/ref.py`) and the same six key scripts for every program, and play the output on an ANSI screen model.

| File | What it does |
|---|---|
| `survey.py [NAME...]` | For each program, the widest column and lowest row it draws, whether it places the cursor (`/~`), and the C64 problem characters it prints. About 10 minutes for all |
| `snapshot.py NAME...` | The program's screen as it was when it first drew its widest column |
| `screen.py` | What the two share: the key scripts, the runs and the screen model |
| `snapshots.txt` | The snapshots of every program wider than 32 that draws a screen |

The widths are what the key scripts reached: a screen they never got to could be wider. A row count of 30 means the program scrolls (the model caps at 30).

## Decisions so far

- **Where the small versions go.** A program that loses nothing at the small width is changed in place. One that would lose something on an 80-column screen keeps its original, and its small copy goes in a small-screens folder (`games/small/`, and `programs/small/` if needed).
- **The width:** 32 columns for every small program, so the 32-column machines are covered as well as the 40-column ones. No narrower versions (the VIC-20's 22): its users can do their own fitting.
- **Characters:** B8Script is ASCII, and programs don't avoid symbols for the C64's sake. A note about the C64 goes in the docs. The C64 has no glyph for `\ ^ _ ` { | } ~` (it shows its own symbols, such as £ ↑ ←, or graphics). Whether a C64 interpreter swaps letter case (which plain ASCII needs in its lowercase mode) is still to confirm.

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

**MINES** (open). The field is 16 × 16 with a space between cells: with its side walls the box is 33, one over. The options were: A, no spaces between cells (18 wide, cramped); B, spaces kept and the side walls dropped (31 wide, which also drops `|`); C, a 14 × 14 field (changes the game). The header splits into `MINESWEEPER  f flags  q quits` and `w a s d move  space opens`.

## The programs

Width is the widest column now. **40** and **32** say whether it fits each. **Ease** is the work to bring it to 32: *none*, *easy* (moving or rewording text), *moderate* (constants or drawing code), *hard* (the game itself changes). The fixes are proposals, made before the 32-column decision where they say 40.

### Programs that draw a screen

| Program | Width | Rows | 40 | 32 | What is wide | Proposed fix | Ease | C64 |
|---|---|---|---|---|---|---|---|---|
| IDOL | 80 | 24 | no | no | A 56-wide star map, a 21-wide panel, an 80-wide status line | The map smaller, the panel and status below. Every jump range and distance is in map units, so the balance of the game changes: a design chat first | hard | `_ \|` |
| KLONDIKE | 80 | 24 | no | no | The help column at 41–80 | Drafted above | easy | |
| BATTLE | 79 | 23 | no | no | Two 10 × 10 boards side by side, two columns per cell | Cells one column wide (`ABCDEFGHIJ`): two boards in 28 | moderate | |
| FIFTEEN | 79 | 17 | no | no | The help line; the board centred at 29 | Drafted above | easy | `\|` |
| GREED | 79 | 24 | no | no | A 70 × 20 grid | A 30 × 20 grid (fewer numbers) | moderate | `\|` |
| ROBOTS | 79 | 24 | no | no | A 60 × 20 arena and a side panel | A 30 × 20 arena, the panel on the bottom lines | moderate | `\|` |
| G2048 | 76 | 24 | no | no | Cells 8 wide; message lines | Drafted above | easy | `\|` |
| MINES | 76 | 24 | no | no | The header (65); the box is 35 | Open, above | easy | `\|` |
| QUBIC | 76 | 15 | no | no | Four 4 × 4 layers side by side (64) | The layers 2 × 2 (32 wide, 12 rows) | moderate | |
| BREAKOUT | 74 | 24 | no | no | 12 bricks 4 wide, and a side panel | 7 bricks (30 wide), the panel on the top line | moderate | `\|` |
| LIGHTS | 73 | 22 | no | no | The help line; the board centred at 26 | Recentre, split the help (the board is 23) | easy | `\|` |
| REVERSI | 72 | 19 | no | no | The side panel at 29–72 | The panel under the board (26) | easy | |
| NIBBLE | 71 | 24 | no | no | The maze in two-column cells (55), a side panel | One-column cells (28), the panel above or below. Robb chose two-column cells on purpose | moderate | |
| CHESS | 69 | 16 | no | no | Messages at 32–69 | Messages under the board (27) | easy | |
| DUNGEON | 69 | 19 | no | no | The status line (69); the map is exactly 40 | Two status lines; at 32 the map itself must shrink | moderate | |
| MAZE3D | 64 | 21 | no | no | The 3D view (46) and a side panel | The view scaled to 30, the panel below | moderate | `\ _ \|` |
| TRON | 64 | 18 | no | no | A 64-wide arena (a tweet game) | The width constant to 32, inside the tweet's limit | easy if one constant | |
| SNAKE | 64 | 18 | no | no | A 64-wide arena (a tweet game) | The same | easy if one constant | |
| TETRIS | 50 | 23 | no | no | The well (24) and its panel beside it | Level and lines on the top line, the keys on a help screen or under the well | moderate | |
| DUEL | 44 | 18 | no | no | A 44-wide arena (a tweet game) | The width constant to 32 | easy if one constant | |
| MAZE | 39 | 19 | yes | no | The maze (a tweet game) | Its size constant | easy if one constant | |
| BRKOUT28 | 33 | 22 | yes | no | The playfield, one column over (a tweet game) | Its width constant | easy if one constant | |
| LIFE | 32 | 17 | yes | yes | | | none | |
| HURKLE | 32 | 7 | yes | yes | | | none | |
| CONNECT4 | 29 | 15 | yes | yes | | | none | |
| HOPPER, LIGHTK, LIGHTR14, LIGHTS14 | 16 or less | 9 | yes | yes | | | none | |
| HEXDUMP (cpm) | 28 | 1 | yes | yes | | | none | |

### Programs that scroll text

Long lines wrap at the screen's edge. Prose survives that; tables and pictures don't.

| Program | Width | 40 | 32 | What is wide | Proposed fix | Ease | C64 |
|---|---|---|---|---|---|---|---|
| SUPERTRK | 78 | no | no | The command line, the map | Split the command line; check the map | easy | |
| MANDEL | 78 | no | no | The picture | Its width constant to 31 | easy | `~` |
| MON | 73 | no | no | 16 bytes a line | 8 bytes without the character column (30), or 4 with it | easy | |
| WUMPUS | 72 | no | no | Text lines | Reword or split | easy | |
| MASTER | 57 | no | no | Text lines | Reword or split | easy | |
| MERCHANT | 53 | no | no | Text lines | Reword or split | easy | |
| NIM357 | 51 | no | no | Text lines (a tweet game) | Reword inside the tweet's limit | easy | |
| MASTER28 | 39 | yes | no | Text lines (a tweet game) | Reword | easy | |
| HANGMAN | 34 | yes | no | The status line under the gallows | Split it | easy | `\ _ \|` |
| BLACKJCK | 34 | yes | no | Text lines (a tweet game) | Reword | easy | |
| TINYBAS | 73 | yes | yes | Only the player's own typing, echoed | | none | |
| HILO, KINGDOM, PI, SIEVE | long | yes | yes | Running text with no line ends: it wraps harmlessly | | none | |
| COPTER, SKI, HANGMN28, LANDER, NIM, PIG, REFLEX, RPS, SIMON, TICTAC, REVERSE, LEDIT (cpm) | 27 or less | yes | yes | | | none | COPTER, SKI `\|`; HANGMN28 `_` |

## Counts

| | At 40 | At 32 |
|---|---|---|
| Fit already | 30 | 25 |
| Need work | 27 | 32 |
| of which hard | 1 (IDOL) | 1 (IDOL) |
