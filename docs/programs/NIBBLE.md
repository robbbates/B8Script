# How NIBBLE works

[`games/NIBBLE.TXT`](../../games/NIBBLE.TXT) has the words; this is the view from above.

NIBBLE is a maze chase in real time. Nibble eats the dots in a 28 × 21 maze while four ghosts hunt him; a pill turns
them blue for a while, and then he can eat them. There are five speeds, and each cell is 1 or 2 columns wide, so the
game fits a 32 × 24 screen or fills an 80 × 24 one.

The hard part is making four ghosts with personalities, in real time, on an 8-bit machine with no clock and no
spare memory. Three ideas carry it: the board's bytes are its own picture, a ghost's choice is a few bit operations on
tables made once, and only one thing moves per frame.

## The board

The board is 28 × 21 bytes on the heap: cell (x, y) is at b + 28y + x. Each byte is the character the cell shows:

| Byte | Shows |
|---|---|
| 32 | space (eaten) |
| 45 | `-` a dot |
| 42 | `*` a pill |
| 61 | `=` the ghost house's door |
| 88 | a wall (drawn as `#`) |

So a ghost leaving a cell redraws it by printing its byte, with no test. The door and the wall are the two highest
codes, so for Nibble a cell is open when its byte is below 61. A ghost sees the door as open or shut by which exit
table it uses (below).

`B` builds the board from 21 strings, the left half of each row; each cell goes to column x and to its mirror 27 − x.

After the board come four tables of 588 bytes, one byte a cell, made once while the title shows:

| At | Holds |
|---|---|
| b + 588 | the cell's exits with the door shut: 1 right, 2 up, 4 left, 8 down |
| b + 1176 | the same with the door open |
| b + 1764 | the cell's row |
| b + 2352 | the cell's column |

The row and column tables mean `P` puts the cursor on a cell with no division:

```
[P:1764+,:y!%2352+,:x!n@*Y]
```

Only `P` and `D` (the board drawn) know the cell width `n`. With two columns a cell, the column between two cells is a
`#` when both are walls: their bytes add to 176, and `176=3&32+` gives 35 (`#`) or 32 (space). Nothing that moves
ever draws there.

Before the board are the ghost records, 8 bytes each from b − 32: state, cell, direction and ghost number. The states
are 0 out, 1 frightened, 2 eyes going home, 3 waiting in the house, 4 leaving it.

## Directions

Directions are 0 right, 1 up, 2 left, 3 down: the low two bits of the keys l i j k, so a key is a direction with
`3&`. The reverse of d is d + 2, `3&`. The step on the board for each comes from a string, less 80:

```
[F"Q4Ol"+,80-]
```

`Q` is 81, so 81 − 80 = 1; `4` is 52, so −28; and so on. A string is a table that costs nothing to set up.

## How a ghost chooses

A ghost at a junction takes the exit closest to a target cell, counting across plus down. Each step changes that
distance by exactly 1, so the exits that head toward the target all tie, and the rest tie. The choice is then: the
first exit that heads toward the target, in the order up, left, down, right; failing that, the first exit.

Everything is bits:

- `E` reads the cell's exits from the ghost's table and takes out the way back (the `"DHAB"` string, less 64, gives
  each direction's reverse bit).
- `Q` turns a target row and column into the good directions as bits: right if the target is to the right, and so on.
- `W` ands the two. If no exit is good, it keeps all the exits. Then a 16-character string gives the first set bit in
  the order up, left, down, right:

```
[W h@3>(4~h^; a@w@+,"ABDH"h@+,64-&0=:(h@2+3&h! 0)\ 0)(
   E:1-{:}%&(:Z&:(%;0)(;0) 0) "0011221133112211"+,48-h! 0)]
```

`m AND (m − 1)` is 0 when only one bit is set, so in a corridor no target is made at all. That saves most of the work,
because most of a ghost's steps are in corridors.

When a ghost must turn back (at a change of mode or a fright), its direction is set to the reverse plus 4. `W` takes
that turn at its next step if the way is open. If it isn't (at the tunnel's ends the way back is a wall), the ghost
keeps its old heading, and the `\` hands over to the usual choice, the block after `)(`.

## The four targets

`Z` gives the target, as `Q`'s bits:

| Ghost or state | Target |
|---|---|
| frightened | a random cell, so a random exit |
| eyes going home | the house, row 9 |
| leaving the house | the cell above the door, row 7 (both rows are 11 less the state) |
| scatter mode | its own corner (from `"@@TT"` and `"[@[@"`, less 64) |
| Blinky, chasing | Nibble's cell |
| Pinky | 4 cells ahead of Nibble (`"4048"` and `"8404"`, less 52) |
| Inky | Nibble's cell half the time, else a random cell |
| Clyde | Nibble's cell, but his corner when he is closer than 9 cells |

`T` runs once a cycle. It counts the fright down and sets the mode: scatter is the first 40 cycles of every
160 + 40 × level, so the chases grow longer with the level. When the mode changes, every ghost that is out turns back.

## The flow: one mover per frame

Each frame is a steady m ms, from 100 at speed 1 to 20 at speed 5. `n?` waits for a key and leaves it with the time
left, and the loop goes on while time is left, so a key never shortens the frame and holding one doesn't speed the
game up:

```
1( m@ 1( ? % :( :32| :113=(3g! 0) 3&t! 0) ; : ) ;
   o@:(:5<(:+:+:+b@+40-G 0)(;0) 0)(;N 0) 1o^q@<0=(0o! T 0)
   g@0=c@&)
```

Only one thing moves per frame, in a cycle of q frames: Nibble on frame 0, ghosts 0 to 3 on frames 1 to 4, nothing on
the rest. So the same work comes between each of Nibble's steps, and he moves evenly even where a ghost's choice is
slow. q is 6 at levels 1 and 2, then 5, so the game speeds up.

`G` runs one ghost's turn by state: one step out, a step on even cycles only when frightened (half speed), two steps
as eyes (double speed), and a ghost waiting in the house leaves when the cycle count passes 20 times its number.

`N` is Nibble's step. A key is held as his next turn `t`, taken as soon as that way opens; otherwise he runs on until a
wall stops him. He eats what is there: a dot scores 10, a pill 50 and frightens every ghost that is out. Ghosts eaten
in one fright score 200, 400, 800 and 1600. Then he meets each ghost (`X`).

The score is kept in tens, so `S` prints `/s0`: the 0 after it makes it whole.

## Tricks

- **The tunnel** is one place. Its two ends are the only open cells in columns 0 and 27, so `U` moves anything that
  arrives at column 0 to 27 and the other way, still going the same way.
- **Nibble's mouth.** He is drawn as `C` or `O` by turns, as his column plus row is even or odd: `u@v@+1&12*67+'`.
- **A flashing ghost.** A frightened ghost is a blue `"`. In the last 9 cycles of a fright it is drawn as `@` on odd
  cycles, so it flashes.
- **The ghosts' start cells** come from the string `"9qot"` plus 152: four cells in four characters.

## Things to know when reading it

- There is no clock, so a slow machine's own work adds to each frame. A slow machine wants a faster setting.
- The words that run on every frame or every step have no comments inside them; their notes are just before them.
- `C` and `L` set and reset the colour; delete the colour line for a terminal without colour.
