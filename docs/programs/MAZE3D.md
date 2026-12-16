# How MAZE3D works

[`games/MAZE3D.TXT`](../../games/MAZE3D.TXT) has the words; this is the view from above.

MAZE3D drops you in a maze and shows it through your own eyes, in text: walls slope away from you as `\_` and `_/`,
and you see up to five cells ahead. You turn 90 degrees at a time and walk until you find the cell marked EXIT. There
are five sizes, from 8 × 5 cells to 39 × 11. It needs an 80 × 24 ANSI screen.

The program has three parts: making the maze, choosing the exit, and drawing the view. Each has one idea worth
knowing.

## The grid

The maze is a block of bytes on the heap, `w` bytes to a row. Cells sit at even rows and columns; the byte between two
cells is the wall between them; the bytes at odd rows and odd columns are posts, always wall. Around the outer wall is
a ring of 0s.

| Byte | Means |
|---|---|
| 1 | solid: a wall, or a cell the maze hasn't reached yet |
| 0 | an opened wall (and the ring outside) |
| 2 to 5 | while making: a cell, holding the way back to the cell it was reached from, plus 2 |
| 6 | while making: the start cell |
| 7 | once made: a cell |

`S` is the test for solid: `[S,1=]`.

Directions are 0 right, 1 up, 2 left, 3 down. Turning left adds 1, right adds 3, back adds 2, and only the low two bits
count, so a turn needs no wrap test. The four steps on the grid (+1, −w, −1, +w) are in a table of cells at `t`:

```
[D3&2*t@+@]
```

A cell's neighbour is two steps away (`2*`), and the wall to it is one step.

The sizes are in a string, two characters a size, each 48 more than the number: `"85<7B9J:W;"` gives 8 × 5, 12 × 7,
18 × 9, 26 × 10 and 39 × 11.

## Making the maze: a backtracker with no stack

The maker starts in the top left cell. From the cell it is at, it picks at random a neighbour it hasn't reached,
opens the wall between, and goes there (`C`). With no such neighbour left, it goes back the way it came. Every cell is
reached once, so there is exactly one way between any two cells.

The usual backtracker keeps a stack of the cells it came through. This one doesn't need one, because each cell's byte
already holds the way back. `C` marks the new cell with the direction it came from, turned round, plus 2:

```
[C:D:a@+0%.2*a^;2+3&2+a@.]
```

The main loop counts the open neighbours (`N`), and either picks one at random (`R`, then `P` finds it) or reads the
cell's byte to step back. It stops when the byte is 6, the start:

```
1(N:(RPC1 0)(;a@,:6-(2-D2*a^;1 0)(;0 0)0))
```

The ring of 0s outside the outer wall is what keeps the maker in. Two steps off the edge is a 0, which isn't 1, so it
never counts as a cell to reach.

A maze with one path everywhere can always be solved by keeping a hand on one wall. So after making it, the program
opens u × v ÷ 12 + 1 more walls at random, each to the right or below a random cell, if a cell is there. That adds a
few loops.

## Choosing the exit: a breadth-first search on the heap

The exit is the cell farthest from the start along the maze's paths. A breadth-first search from the start finds it:
it reaches cells in order of distance, so the last cell it reaches is the farthest.

The search marks each cell 7 as it reaches it, and keeps its queue on the heap. `2_!` adds a cell to the end of the
queue by allocating two bytes and storing it; `h` is the next cell to look from. The queue is empty when `h` reaches
the heap's top:

```
1(h@@a!2h^;4 1(1-:D:a@+S0=%2*a@+:,7=0=%{&}%(:7%.2_!0)(;0):);h@0_-)
```

When it ends, `a` holds the last cell taken from the queue, and that is the exit `x`. At the next game, `j@0_-_;`
gives the grid and the queue back to the heap in one go, because `j` was the heap's top before them.

## Drawing the view

The view is drawn into a buffer of 21 rows of 48 bytes (46 columns, then CR and LF) and printed at the top left in
one pass, so it changes without a flicker. `E` clears it, two spaces (8224) at a time.

The near side of the cell at depth d is a frame: a rectangle 2H + 1 rows high and 4H + 3 columns wide, centred on row
10 and column 22, where H is 10, 6, 3, 2, 1 and 0 for d = 0 to 5:

```
[H":63210"+,48-]
```

The first character is `:`, which is 58 − 48 = 10.

`V` walks forward from your cell, one depth at a time. At each depth:

1. A side wall that is solid is a sloping line from frame d to frame d + 1 (`L` on the left, `A` on the right).
2. A side that is open shows the wall facing you across the side passage, if that is solid (`F`, `G`).
3. Where a side wall starts or ends there is a post, a vertical line (`I`, `U`). It is left out when there is a wall
   both before and after the frame.
4. If this cell is the exit, EXIT is written on its floor (`T`).
5. If the wall ahead is solid, it is the next frame's rectangle (`J`), and the view ends. Otherwise go on to the next
   cell, up to depth 4.

A sloping wall is a slash and an underscore to a row, so it climbs 2 columns a row. On a screen whose characters are
twice as tall as they are wide, that looks like 45 degrees. Each pair is stored as one cell: 24412 is `\_` and 12127
is `_/`, low byte first. `Q` stores a cell n times, `y` apart, so one call draws a whole line:

```
[Q%1({q@%:y@+{!}}1-:);;]
```

The buffer is printed four bytes a pass with `'`, not with `$`, because `$` would take its slashes as escapes.

## The flow

1. Ask for a size, make the grid, the maze, the loops and the exit.
2. Face right, or down if the wall to the right is solid.
3. Each turn: draw the view (`V`) and the panel (`W`, the way you face and your steps), and read a key. i steps
   forward, k steps back still facing the same way, j and l turn, q quits.
4. Stop at the exit, or on q, and ask whether to play again.

## Things to know when reading it

- The words that run on every frame or every step of the maze's making have no comments inside them; their notes are
  just before them.
- The random numbers are seeded by your timing: the idle event counts while `0?` waits for a key.
- `Y` and `Z` set the walls' colour and the normal one; delete the colour line for a terminal without colour.
- `[2`, the end event, shows the cursor again however the program ends.
