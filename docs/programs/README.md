# How the bigger programs work

Each program's `.TXT` explains it word by word. For the longer or cleverer ones, the documents here give the view
from above: the idea, how the parts fit together, and the tricks that make it work, so the comments make sense
when you get to them.

| Program | What it explains |
|---|---|
| [B8SCALC](B8SCALC.md) | The spreadsheet: cells, recalculation kept in variables, one guard per formula, recovery from errors with `[0` |
| [CHESS](CHESS.md) | The 0x88 board and piece lists, an alpha-beta search with captures to the end, thinking on your time, and how a key stops the search |
| [EVENTS](EVENTS.md) | The tour of the four events, stop by stop |
| [FORM](FORM.md) | A settings dialog written with the Objects idiom: kinds, messages, sharing by copy |
| [INVADERS](INVADERS.md) | The formation stepping a row at a time, drawn so that nothing needs clearing, and shots and bombs that ask the tables instead of the screen |
| [REVERSI](REVERSI.md) | A search cut into ticks on the heap, run while you choose your move |

A change to one of these programs updates its document in the same pull request.
