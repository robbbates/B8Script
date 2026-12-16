# How SUPERTRK works

[`games/SUPERTRK.TXT`](../../games/SUPERTRK.TXT) has the words; this is the view from above.

SUPERTRK is the 1970s Star Trek game on a 64 KB budget: a galaxy of 8 × 8 quadrants, each of 8 × 8 sectors. You hunt
the Klingons before the stardates run out, and dock beside a starbase to refuel. Every command is one key, and
courses and amounts are typed as numbers.

## The main idea: only one quadrant exists

A full galaxy of sectors would be 64 × 64 = 4,096 squares, and the game needs almost none of it at once. So the
galaxy is kept as 64 numbers, one a quadrant, and only the quadrant you are in exists in detail. Entering a quadrant
builds its sectors from its number; leaving throws them away. A Klingon you kill is taken out of the number, so the
quadrant is rebuilt without it next time.

The cost is that a quadrant isn't the same twice: its stars and Klingons go to new random sectors each time you come
in. The original game did the same.

## The data

| Name | Size | Holds |
|---|---|---|
| `g` | 64 cells | the galaxy: Klingons × 100 + bases × 10 + stars, so 213 is 2 Klingons, 1 base, 3 stars |
| `o` | 64 cells | your record of it: the `g` value + 1 where you have scanned, 0 where you haven't |
| `s` | 64 bytes | this quadrant's sectors: 0 empty, 1 star, 2 Klingon, 3 base, 4 you |
| `w` | 64 cells | each Klingon's energy, at the same index as `s` (200 to 299 when made) |

Quadrant (u, v) is cell v × 8 + u of `g` and `o`; sector (x, y) is byte y × 8 + x of `s`, which `C` finds:

```
[C8*+s@+]
```

The `+ 1` in `o` is what lets 0 mean "never scanned": a quadrant with nothing in it is 0 in `g` but 1 in `o`. The
scans and the map subtract the 1 again to print.

The sector byte doubles as the character to show: `S` prints `i@j@C, ".*KBE"+,'`, so 0 to 4 pick `.` `*` `K` `B`
`E` with no test.

## Building a quadrant

`E` clears the 64 sector bytes, copies the galaxy number into the record, and then places things with `P`, which
tries random sectors until it finds an empty one and leaves its address in `a`:

```
[P f! 1( 8R 8R C :a! , ) f@a@.]
```

The ship goes first; then `k@100/;` Klingons, each with 200 + 0..99 energy in `w`; then the tens digit's bases and
the units digit's stars. Each count runs a loop of the shape `1( :( body 0) 1-: 0>)`, which runs the body n times
and zero times for n = 0.

`Y` changes the galaxy number when a Klingon dies, and the total `c` with it, and brings the record up to date.

## The flow

The main program makes the galaxy: each quadrant gets 0 to 3 Klingons (`100R` above 82, 92 and 97), a base about one
time in ten, and 1 to 8 stars. One more base goes in a random quadrant, and if no Klingon was made, two are. Then you
start in a random quadrant with 3,000 energy, 10 torpedoes and 30 + c stardates.

Each turn: show the short-range scan with the status beside it (`S`), dock if a base is next to you (`W`), read a key,
run its word, and let the Klingons here fire (`F`) if the command was a move, phasers or a torpedo:

```
Q m@109= m@112=| m@116=| &( F 0)
```

The game goes on while there are Klingons, energy and stardates: `c@1< e@1<| d@1<| 0=`.

| Key | Word | Does |
|---|---|---|
| m | `V` | impulse: a course, then 1 to 7 sectors, 10 energy each; stars and bases block |
| j | `J` | warp: a course, then 1 to 7 quadrants, 100 energy each and 1 stardate; `E` builds the new quadrant |
| l | `O` | long-range scan of the 3 × 3 quadrants around you, which also fills in the record |
| g | `G` | the map of every quadrant in the record |
| p | `H` | phasers: the energy is shared among the Klingons here, less with distance |
| t | `T` | a torpedo along a course; it stops at the first thing it meets |
| z | `Z` | shields: they take hits before the energy does |
| h | `X` | help |

## Tricks

**Courses from two strings.** A course is a key from 1 to 8, starting east and going round anticlockwise. `D` turns
it into a step in x and y by reading one digit from each of two eight-character strings:

```
"22100012" z@1-+, 49- p!  "10001222" z@1-+, 49- q!
```

Subtracting 49 from `0`, `1`, `2` gives −1, 0, +1. A table in a string costs nothing to set up, because the string
is already in the program text.

**Damage by distance.** A phaser hit on each Klingon is k ÷ Q × 3 ÷ (|dx| + |dy| + 2), where k is the energy you gave
and Q the Klingons still alive here. A Klingon's own shot is its energy ÷ (|dx| + |dy| + 2). The `+ 2` keeps the
divisor above 1 even next to you.

**The random numbers.** `R` is a linear congruential generator that gives the middle byte, then takes it modulo the
range. The idle event stirs it, so the galaxy depends on how long you take to press keys:

```
[R r@25173*13849+:r! 256/;255& %M]
[3 1r^;]
```

## Things to know when reading it

- North is towards smaller y, because the scan prints y downwards.
- The game checks energy only where a command can't run without it. Warping on too little energy is allowed, and
  the game ends at the next check.
- A torpedo that hits a base clears the sector but not the galaxy number, so the base is back when you return.
- After each command the program waits for a key, so you can read the result before the screen clears.
