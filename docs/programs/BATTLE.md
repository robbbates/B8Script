# How BATTLE works

[`games/BATTLE.TXT`](../../games/BATTLE.TXT) has the words; this is the view from above.

BATTLE is Battleship against the computer. Each side has a 10 × 10 sea and five ships: a carrier (5 cells), a
battleship (4), a cruiser (3), a submarine (3) and a destroyer (2). You place yours with the keys, or at random, and
then take turns to fire. The screen must be 80 × 24: your sea is on the left, the computer's on the right.

## The main idea: one byte says everything

A cell has to say three things: is there a ship, which one, and has it been fired at. One byte does all three:

| Byte | Means |
|---|---|
| 0 | water |
| 1 to 5 | ship 1 to 5 (carrier, battleship, cruiser, submarine, destroyer) |
| 6 | the border |
| +8 | fired at: 8 is a miss, 9 to 13 a hit on ship 1 to 5 |

So every test is a compare. Below 6 is a cell not fired at yet; 8 is a miss; above 8 is a hit, on ship byte − 8.
Firing is one addition, and the cell's ship is still there to read after the shot.

## The data

Each sea is 12 × 12 bytes: the 10 × 10 cells inside a ring of border bytes. Cell (x, y) is byte (y + 1) × 12 + x + 1,
so the real cells are 13 to 130 and a cell's neighbours are 1 and 12 away.

The border does two jobs. A walk along a row or column stops at it with no edge test, and since it isn't 0, the test
that a ship fits (`O`) also keeps it inside the sea:

```
[O 1~ 0j! 1( a@j@z@*+b@+,0= & 1j^ l@<)]
```

`O` starts from true and ands in "this cell is water" for each of the ship's `l` cells, from first cell `a` in steps
of `z` (1 across, 12 down). A cell off the edge is 6, so the ship doesn't fit.

Each side also has a table of 6 bytes: byte 0 holds the cells left in all (17 at the start), and bytes 1 to 5 the
cells left of each ship. A ship is sunk when its count reaches 0, and the game ends when byte 0 does. The lengths come
from the string `"054332"`, one digit per ship (the 0 fills place 0).

| Name | Holds |
|---|---|
| `u` `e` | your sea and your table |
| `v` `f` | the computer's sea and table |
| `b` `h` | the sea and table the words work on, set by `Q` |

## One set of words for both seas

`Q` picks a side, and the words that draw and fire then work on that side:

```
[Q :w! :( v@b! f@h! 0)0=( u@b! e@h! 0)]
```

`P` turns a cell number into a screen position, and needs no multiply. (cell + 36) ÷ 12 gives the row 4 + y as the
quotient and x + 1 as the remainder, which `:+3+` turns into the column 2x + 5. The computer's sea is 40 columns on:

```
[P 36+12/ :+3+ w@40*+ Y]
```

`D` draws one cell. On the computer's sea it masks the byte with `:7>&`, so a ship you haven't hit shows as water.
`G` picks the character: `.` and the ship letters `ABCSD` for cells not fired at, `o` for a miss, and for a hit `X`,
or `#` once its ship has sunk.

`F` fires at a cell: add 8 to its byte, draw it, and if it was a ship, count down that ship and the total. When the
ship's count reaches 0, every cell holding that ship's hit byte is drawn again, now as `#`.

Only the cells that change are drawn: the one fired at, and a ship when it sinks.

## The flow

The main program clears both seas and fills the tables, draws the screen, and places the computer's ships at random
(`Z`). Then you place yours (`U`): w a s d move the ship, t turns it, space or Return sets it, r places the rest at
random.

Each round, you fire (with w a s d and space, or a letter and a digit, as `c5`), and then the computer fires with
`0Q T g@F`. The game ends when a table's total reaches 0 or you press q. Unless you won, the computer's ship cells you
didn't hit are shown at the end.

## How the computer aims

`T` works out its shot afresh each turn from your sea, so it keeps no plan between turns. It looks in this order:

1. **A line.** Two live hits side by side, across or down: `B` follows the line both ways and aims at the first
   untried cell past either end.
2. **A neighbour.** A live hit with an untried cell beside it: `A` tries the four.
3. **The hunt.** A random untried cell on one colour of a checkerboard. Every ship is at least 2 long, so it covers a
   cell of each colour, and half the sea is enough to find them all. When that colour is used up, any untried cell.

A live hit is a hit whose ship is still afloat:

```
[H u@+, :8> % 8- e@+, 0> &]
```

The computer reads your sea's bytes, but it uses only what you can see: whether a cell was fired at, and whether a
hit's ship has sunk (which the screen shows with `#`). It never looks at a cell's ship before firing at it.

The hunt counts and picks in one word. `W` walks the cells and counts the ones that qualify; when the count reaches
n it puts that cell in `g`. Called with −1 it never matches, so it returns the count. So `T` counts, picks a random
number below the count, and calls `W` again with it:

```
1q! 1~W 0=( 0q! 0) 1~W R W;
```

The first call counts the checkerboard cells; if there are none, `q` is cleared and any untried cell counts.

## Things to know when reading it

- `l` has two jobs: the length of a ship being placed, and, when firing, the column letter typed (plus 1) waiting
  for its digit.
- Keys are folded to lower case with `:64>( 32| 0)` before they are tested.
- Random numbers are the usual `R`, stirred by the idle event while the program waits for keys.
