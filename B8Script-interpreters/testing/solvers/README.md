# Solvers for the scripted tests

A scripted test plays a game with a fixed key sequence, and the game deals from its random seed. When the generator or
a game changes, the deal changes, and a test's keys no longer tell the same story. These scripts find new keys.

Each one reads the game's state from `ref.py`'s memory (through `test_games.py`'s player), or plays a model of the game
that draws the same random numbers. It prints keys to paste into the test. A test's seed is the number of NULs before
its first key: each NUL during a `0?` runs the idle event once. Run them from anywhere with `python3`; they find
`testing/` and the games themselves.

Paste the keys, then run the test (`python3 test_games.py NAME`) and read the game it plays: a test should still test
what its description says.

## Seed searches

When the moves after the NULs can stay as they are, a new seed is enough.

| Script | What it does | Run |
|---|---|---|
| `seeds.py` | Tries 1, 2, 3 ... NULs before a test's keys until every expected text appears | `seeds.py games MASTER cracked 6000` (`games` or `tweets`, the game, part of the test's description, the most NULs to try) |
| `story.py` | The same for MERCHANT and SUPERTRK, with patterns that check the story, not just the texts | `story.py MERCHANT` |

## Solvers

When the game needs new moves:

| Script | Game, and the tests it serves | Run, and what it prints |
|---|---|---|
| `solve_BATTLE.py` | BATTLE, "you win": fires at the computer's ships, read from memory, until one of yours goes before its last | `solve_BATTLE.py`: the keys, then the hits and sinkings |
| `solve_BREAKOUT.py` | BREAKOUT, "clear the wall": a bot that reads the ball and bricks each frame and places the paddle | `solve_BREAKOUT.py`: `BREAKOUT_WIN` (a number is that many frames with no key) |
| `solve_FIFTEEN.py` | FIFTEEN, the 3×3 and 4×4 wins: breadth-first search, and weighted A* | `solve_FIFTEEN.py`: each board, its keys and their number |
| `solve_G2048.py` | G2048, "make 2048": a model of the game that knows every tile to come | `solve_G2048.py SEED [DEPTH]` (lookahead), or `solve_G2048.py SEED DEPTH WIDTH`: a beam search that keeps WIDTH boards (the test's win: `solve_G2048.py 6 2 300`) |
| `solve_GREED.py` | GREED, "no moves left" and "the narrow field": takes the move that leaves the most moves next | `solve_GREED.py [3\|7]`: the keys, the score and the percentage, on the narrow field (3) or the wide one (7, the default) |
| `solve_KLONDIKE.py` | KLONDIKE, "all 52 home" (draw one): a search on a model of the deal | `solve_KLONDIKE.py [SEED [DRAW]]`: `KLONDIKE_WIN` |
| `solve_LIGHTS.py` | LIGHTS, "three levels": the fewest presses for each level | `solve_LIGHTS.py [SEED]` (the test uses 4): `LIGHTS_WIN` |
| `solve_MAZE3D.py` | MAZE3D, sizes 1 and 3 walked out: the shortest way out, forward and turns only | `solve_MAZE3D.py`: `MAZE3D_1` and `MAZE3D_3`, steps and keys |
| `solve_MINES.py` | MINES, "clear the field": where the mines are once the first cell is opened | `solve_MINES.py`: `MINES_ROWS` and the mine count |
| `solve_QUBIC.py` | QUBIC, the benchmark's win (`run_c.py`'s BENCH, seed 0): wins, blocks a three, else plays where it has most lines | `solve_QUBIC.py y\|n`: the moves, and who won |
| `solve_REVERSI.py` | REVERSI, the tests' games and the benchmark's win: a minimax player | `solve_REVERSI.py y\|n DEPTH disc\|weight [test\|bench [IDLE]]`: the keys, and who won (with IDLE, the moves, each played after IDLE NULs, the game's idle calls) |
