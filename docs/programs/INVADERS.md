# How INVADERS works

[`games/INVADERS.TXT`](../../games/INVADERS.TXT) has the words; this is the view from above.

INVADERS is the arcade game in text: five rows of eleven invaders march across and down, faster as they thin out,
and drop bombs. Four shields wear away under bombs and shots alike, a UFO crosses the top now and then, and you have
three lives. A cleared wave starts the next one a line lower.

## The screen

The field is 32 or 64 columns wide (asked at the start, kept in w) and 24 lines high. Everything is laid out from
w: c, the width of an invader's cell, is w/16 (2 or 4 columns), the formation starts at column w/8, and shield s is
centred on column w(2s+1)/8. An invader is c-1 columns wide (`M`, or `[M]` at 64) and a space follows it.

| Line | What |
|---|---|
| 0 | `SCORE`, `LIVES`, `WAVE` |
| 1 | the UFO, `<O>` |
| 3 to 11 | the formation at the start of wave 1, a row every other line; each wave starts a line lower, up to 3 lines |
| 16, 17 | the shields |
| 20 | your ship, `=A=` |
| 22 | the keys |
| 23 | `WAVE CLEARED` or `GAME OVER - a key plays again` |

At 32 columns, partway through wave 1 (a bomb falling, your shot inside the left shield, the UFO on its way):

```
SCORE 70  LIVES 2  WAVE 1
   <O>


     Y Y Y Y Y Y Y Y Y Y Y

    X X X X X X X X X X X

      X X X X X   X X X X

    M M M M M M M M M M M

          M M M M M M M M

          *

   ##              ###     ++#
   ##!             ###     ###


    =A=

, . move   space fires

```

At 64 columns:

```
SCORE 260  LIVES 2  WAVE 1
                     <O>


                <Y> <Y> <Y>     <Y> <Y> <Y> <Y> <Y> <Y> <Y>

                (X) (X) (X)                 (X) (X) (X) (X)

                (X) (X) (X)                 (X) (X) (X) (X)

                [M] [M] [M]             [M] [M] [M] [M] [M]
                                  !
               [M] [M] [M]                 [M] [M] [M] [M]



      #####           ###++           ##+##           #####
      #####           #####           #####           #####


                                 =A=

, . move   space fires

```

## The data

| Name | What |
|---|---|
| a | the formation, 55 bytes, row by row: an invader's kind plus 1 (1 top, 2 middle, 3 bottom), 0 once shot |
| x | 5 cells, one per row: the column where the row's cell 0 is drawn (below 0 once the left columns are shot out) |
| y, z | 5 bytes each, one per row: its line, and how many are left in it |
| e, k | the leftmost and rightmost columns of a that still hold an invader |
| o, f, d, q | the row that marched last, frames since, the direction (1 or -1), and the march's phase: 0 marching, 1 an edge reached, 2 dropping |
| h | the shields, 2w bytes: line 16, then line 17, one byte a column: 2 whole, 1 worn, 0 gone |
| b | three bombs, 2 bytes each: the column, and the line in half lines (0: no bomb) |
| t | your shot: 256 × line + column, 0 when there is none |
| u | the UFO: its column in half columns, 0 when there is none |
| g | the four strings of a cell, c columns each: bottom, middle and top invader, and blanks |
| p, s, l, v, n, m | your ship's middle column, score, lives, wave, invaders left, ms per frame |

The heap holds 217 bytes: `55_a! 10_x! 5_y! 5_z! 6_b! 8_g! 128_h!`. The program is 2.2 KB stripped.

## The frame loop

```
1( m@1(?%:(:J 0);:); S D O L 1f^n@16/;>n@&(0f! N M 0) l@0=n@0=|0=)
```

Each frame:

1. **The keys, in a steady frame of m ms** (100 at speed 1 down to 20 at 5). `n?` waits up to n ms and leaves the
   key with the time left on top; the inner loop calls it again with that time until none is left, so a key acts at
   once but never shortens the frame. Each key goes to J: space fires, `,` and `.` move the ship c/2 columns.
2. **S, your shot**, one line up a frame.
3. **D, the bombs**, one line every second frame.
4. **O, the UFO**, one column every second frame, now and then.
5. **L, maybe a new bomb**: a chance of 1 in 20.
6. **The march**: when f, the frames since the last step, is above n/16, one row steps (N picks it, M moves it).
   That is every 4th frame with 55 left, every frame with fewer than 16.

The loop goes on while you have lives and there are invaders.

## The formation

The rows march one at a time, the bottom row first, as in the arcade: N picks the next row with invaders left (so a
thin formation has fewer rows to step and goes faster), and M moves it one column in direction
d. Each row keeps its own column (x) and line (y), so a row that has stepped and one that hasn't can
differ by a column for a moment, which is what makes the march ripple.

W draws a row in one sweep: a space at the column before its leftmost cell, then each cell from e to k as one of the
strings in g. Every string ends in a space, so a step of one column either way leaves nothing behind, and a shot-out
invader is drawn as blanks. The screen is never cleared during a wave.

When a stepping row reaches an edge (the space before it at column 0, or its last cell at column w-1), q becomes 1;
the rows not yet stepped in this pass catch up, the next pass drops every row a line (q 2), and then d turns round.
A row that drops onto line 16 or 17 tramples that line of shields; one that drops onto line 20 has landed, and the
game ends.

## Asking the tables, not the screen

A shot or a bomb never reads the screen: it asks the tables what is at its line and column.

- **F** (and A, which says whether the invader is alive) goes through the rows whose line matches and asks **G** for
  the cell: the column less the row's column, divided by c, gives the cell, and the remainder says whether the place
  is on the invader or on the space after it. A row that is shot out gets line 0, which nothing asks about.
- **H** finds the shield byte at line 16 or 17, if anything is left there; **X** wears it by one and draws it again
  from the string ` +#`.

## Shots, bombs and the UFO

- **C** checks the shot's place, in order: a shield (worn), a live invader (**K**: score 40-10v, the byte to 0, the
  cell blanked, the counts, e and k found again by **B**), the UFO (50 to 200). S runs C before the shot moves, in
  case an invader stepped onto it, and again after.
- A bomb's line is kept in half lines, so it falls every second frame. It starts under the lowest live invader of a
  random column. **Q** says what it meets on its new line: a shield (worn), your ship (**E**: `###`, a life gone, a
  pause), or the bottom; otherwise it is drawn, unless an invader is in the way. Bombs rub out and draw only where no
  live invader is, so they never mark one.
- The UFO starts with a chance of 1 in 400 a frame and crosses line 1 in half columns: drawn ` <O>` from the column
  before, whose space rubs out where it was.

## Speed

FRAMETIME

## Tests and measures

- `test_games.py INVADERS`: the start at each width, a shot that hits, a shield hit, a life lost, the end and the
  restart, and a wave cleared at 64 columns (played by a small bot).
- `experiments/small-screens/survey.py INVADERS`: 31 columns and 24 rows at 32, 63 and 24 at 64; no character a C64
  lacks.
- `stackdepth.py INVADERS`: 11 cells on the data stack, 17 on the return stack.
