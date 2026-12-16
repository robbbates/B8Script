# How the bigger programs work

Each program's `.TXT` explains it word by word. For the longer or cleverer ones, the documents here give the view
from above: the idea, how the parts fit together, and the tricks that make it work, so the comments make sense
when you get to them.

| Program | What it explains |
|---|---|
| [B8SCALC](B8SCALC.md) | The spreadsheet: cells, recalculation kept in variables, one guard per formula, recovery from errors with `[0` |
| [BATTLE](BATTLE.md) | One byte per cell for ship, border and shot, placing by a fit test, and the computer's aim: finish a line, try the neighbours, hunt on a checkerboard |
| [CHESS](CHESS.md) | The 0x88 board and piece lists, an alpha-beta search with captures to the end, thinking on your time, and how a key stops the search |
| [EVENTS](EVENTS.md) | The tour of the four events, stop by stop |
| [FORM](FORM.md) | A settings dialog written with the Objects idiom: kinds, messages, sharing by copy |
| [IDOL](IDOL.md) | Fitting a big game into 26 letters with numbered routines, a galaxy grown from a seed, prices, money in two cells, and the save code |
| [INVADERS](INVADERS.md) | The formation stepping a row at a time, drawn so that nothing needs clearing, and shots and bombs that ask the tables instead of the screen |
| [MAZE3D](MAZE3D.md) | A maze carved without a stack, loops added, the exit found by a search on the heap, and the wireframe view drawn from five steps of the grid |
| [NIBBLE](NIBBLE.md) | The board as one table, four ghosts with their own targets and states, one mover per frame, and how a ghost picks its turn |
| [REVERSI](REVERSI.md) | A search cut into ticks on the heap, run while you choose your move |
| [SUPERTRK](SUPERTRK.md) | A galaxy kept as one number per quadrant, with only the quadrant you are in built in full, and the commands and their damage |
| [TINYBAS](TINYBAS.md) | Lines crunched to tokens, a table of characters that drives the expression reader, the statements, errors and Ctrl-C |

A change to one of these programs updates its document in the same pull request.
