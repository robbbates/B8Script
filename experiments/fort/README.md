# FORT: a micro fort, a trial

**The question:** can B8Script carry a game where the player never steers anyone, and every creature decides for
itself each tick? What does it cost in bytes, in heap and in time on a 4 MHz Z80, and what would a fuller game cost?

**The short answer:** the program is 2,855 bytes and its heap 10,848 bytes at 64 wide (5,728 at 32). The creatures
are affordable: a tick of a dwarf costs about 60,000 clock cycles on the Z80 base build (15 ms), a rat about 47,500,
so about 11 creatures fit in a 200 ms frame (9 on the small build, 22 on the fast). **The distance maps are the
problem.** A rebuild costs about 25,600 cycles (6.4 ms) for each cell it reaches, whatever the width. At the start the
maps reach a few dozen cells and a rebuild takes a third of a second; on a map dug wide open (1,116 cells at 64 wide)
one rebuild takes 7 seconds, and the mushrooms alone ask for one every 5 ticks or so. The Objects kit did its job: a
third kind went in without touching any existing word. It costs about 18% of a creature's time.

**Contents**

- [How to play](#how-to-play)
- [How FORT works](#how-fort-works)
- [Size](#size)
- [Heap](#heap)
- [Time on the Z80](#time-on-the-z80)
- [The fuller game: an estimate](#the-fuller-game-an-estimate)
- [The Objects kit](#the-objects-kit)
- [What got in the way](#what-got-in-the-way)
- [Making the maps cheaper](#making-the-maps-cheaper)
- [Known limits](#known-limits)
- [Files and tests](#files-and-tests)

## How to play

Run `FORT.B8S` on an 80 × 24 screen. `i j k l` move the cursor, `m` marks the rock under it to dig (or unmarks it),
Space pauses and goes on, `q` quits. Dwarves `@` dig marked rock `*` when they aren't hungry, and eat when they are;
rats `r` eat and breed; a dwarf next to a rat may squash it. Food is piles `1`-`9` and mushrooms `%` that regrow on
bare patches `,`. The rules and their numbers are at the top of `FORT.TXT`.

## How FORT works

**The world** is a map of w × 20 bytes (w is 64, one number in the source: `64w!`), a byte a cell, holding the
character the screen shows. Cell i is row i/w, column i mod w, and its neighbours are i−1, i+1, i−w and i+w. A ring of
`+` round the edge means no creature and no search ever steps off.

**Two distance maps**, food (`f`) and dig (`g`), the same shape. Each cell holds the number of steps from it to the
nearest goal: food for `f`, a marked rock for `g`. 255 is a cell no one can enter, 254 an open cell no goal can be
reached from. A creature looks at its four neighbours and steps to the lowest, if it is lower than its own cell
(`J`, with `T` and `Q`). Dwarves and rats share the food map. A map is rebuilt only when its goals or walls change,
which is noted in `v` (1 food, 2 dig): the food map when a cell's last unit is eaten or a mushroom ripens, the dig map
when a rock is marked or unmarked, both when a rock is dug. `W` does the rebuilds once a frame.

**A rebuild** is a breadth-first search. `B` clears the map; `I` puts each goal on a list with 0 steps; `L` takes
cells off the front of the list, and `N` gives each open, unreached neighbour one step more and puts it on the end.
The list stays after the map, and the cell before the map holds where it ended, so the next `B` resets only the cells
the last search reached, not the whole map.

**The creatures** are objects (the Objects idiom). A creature is 4 cells: kind, place, hunger, work. They live in a
pool of 32 slots of 8 bytes, packed from slot 1; slot 0 holds where they end. A birth (`V`) goes on the end; a death
(`X`) moves the last creature into the freed slot. An occupancy map (`o`) holds, for each cell, the pool offset of the
creature that came there last, so a dwarf can find a rat next to it.

**A kind** is a table of 5 cells: three methods (messages 0 act, 1 draw, 2 hit), then its count and its name. The
kinds are listed in `y`, which the status line reads. The dwarf's act: hunger up by 1, death above 300; hungry (above
60), `E` goes for food (steps down the food map, eats a unit on arrival); otherwise it steps down the dig map, and
next to a marked rock works on it (`O`) for 5 ticks until it becomes floor. Then it sends "hit" to whatever is in the
four cells around (`K`). The rat's act: hunger as the dwarf's (hungry above 25, dead above 100); hungry, it goes for
food, and after a meal breeds 1 time in 2; not hungry, it takes a random step. A rat that is hit is squashed 1 time
in 4. A dwarf that is hit doesn't mind.

**A tick** (`U`): every creature acts, one bare patch may ripen (one of the first 40 food cells, picked at random),
every creature is drawn, then the status line. **The game loop** is a steady frame of 200 ms: keys act within it, then
comes the tick (unless paused), `W` and the cursor. A tick that takes longer than 200 ms stretches its frame.

**The start** is a picture of 20 × 8 cells in the main program: 3 dwarves, 2 rats, 3 piles of 5, 5 mushroom patches
(3 ripe) and 6 marked rocks. A loader turns each character into the world, the creatures and the lists.

## Size

`FORT.B8S` is **2,855 bytes**. By part (each part of `FORT.TXT` stripped on its own; the parts add up to the file):

| Part | Bytes |
|---|---|
| Kits: F (tables), Y (cursor), R (random), G P (objects) | 94 |
| Screen words: C D Z S | 109 |
| Distance maps: B I N L H W | 318 |
| Shared creature words: T Q J M A E O K X V | 485 |
| The tick: U | 111 |
| Dwarf: three methods and its table | 132 |
| Rat: three methods, its table, and the kinds list | 169 |
| Set-up: world, maps, pool, lists | 219 |
| Title and seed | 235 |
| Start picture and its loader | 340 |
| Maps from the world, first rebuild | 59 |
| First screen | 283 |
| Game loop: the frame and the tick, 50; the keys, 251 | 301 |
| **FORT.B8S** | **2,855** |

The Objects kit itself is 22 bytes (`G` 14, `P` 8). The game's logic (maps, creature words, tick, two kinds) is
1,215 bytes; the screen, the set-up and the start picture take about as much again.

## Heap

| | 64 wide | 32 wide |
|---|---|---|
| World | 1,280 | 640 |
| Food map: where its list ends, the map, its list (2 bytes a cell) | 3,842 | 1,922 |
| Dig map: the same | 3,842 | 1,922 |
| Occupancy map | 1,280 | 640 |
| Pool, 32 slots of 8 | 256 | 256 |
| Marked rocks, 128 | 256 | 256 |
| Food cells, 32 | 66 | 66 |
| The kinds: two tables and the list | 26 | 26 |
| **Heap used** | **10,848** | **5,728** |

A distance map costs 3 bytes a cell: one for the map, two for its search list. Keeping the list is what lets a
rebuild reset only the cells it reached last time. In the Z80 build's layout (the program from 8300h, the heap up
to F000h) there are 27,904 bytes for the program and its heap together.

## Time on the Z80

Measured with `python3 test_fort.py measure` on the generic Z80 builds, in clock cycles (T-states) and milliseconds
at 4 MHz. The run is 300 ticks from FORT's start, then the whole map opened to floor for the full-map rebuilds. Each
figure is a mean over every time it ran. The cost of the marker bytes put round each method to time it is taken off.

### One tick per creature

| Build | Dwarf act | Dwarf draw | Rat act | Rat draw | A creature in a tick, all in (*) |
|---|---|---|---|---|---|
| small | 63,575 | 6,919 | 49,616 | 7,035 | 76,500 (19.1 ms) |
| base | 54,485 | 5,510 | 41,880 | 5,629 | 66,200 (16.5 ms) |
| fast | 28,591 | 3,096 | 23,159 | 3,210 | 34,700 (8.7 ms) |

(*) The tick's mean, less a tick with no creature, divided by the creatures alive (9 on average): this adds the sends,
the passes over the pool, and the hits to act and draw.

A dwarf's act ranges from 45,000 to 176,000 cycles on base, a rat's from 22,000 to 70,000. The width makes no
difference to a creature: the figures at 32 wide are the same to within 1%.

### The parts that don't depend on the creatures

| | small | base | fast |
|---|---|---|---|
| A tick with no creature, and `W` with nothing to rebuild | 74,047 | 51,879 | 32,935 |
| `W` with nothing to rebuild (in the line above) | 17,197 | 2,349 | 1,427 |
| A whole tick at the start, 9 creatures (mean) | 798,900 | 696,871 | 369,853 |

`W` leaves at once with nothing to do, but on the small build `\` finds the end of the block by reading forward
through it (about 250 characters), which costs 17,000 cycles a frame.

### Map rebuilds

| | small | base | fast |
|---|---|---|---|
| Food map at the start (59 times in 300 ticks) | 1,643,114 (411 ms) | 1,339,249 (335 ms) | 700,469 (175 ms) |
| Both maps at the start (6 times) | 3,527,287 (882 ms) | 2,863,945 (716 ms) | 1,493,610 (373 ms) |
| Food map, whole map open, 64 wide (1,116 cells) | 35,125,160 (8.8 s) | 28,526,413 (7.1 s) | 14,885,344 (3.7 s) |
| Food map, whole map open, 32 wide (540 cells) | 17,051,744 (4.3 s) | 13,849,669 (3.5 s) | 7,227,160 (1.8 s) |
| Dig map with one goal, whole map open, 64 wide | 35,068,306 (8.8 s) | 28,465,025 (7.1 s) | 14,852,751 (3.7 s) |
| Dig map with one goal, whole map open, 32 wide | 16,994,855 (4.2 s) | 13,788,246 (3.4 s) | 7,194,532 (1.8 s) |
| **Per cell reached** | **31,500** | **25,600** | **13,350** |

A rebuild's cost is the cells it reaches, not the width: per cell it is the same at 64 and at 32 wide. Narrowing the
map only halves the worst case.

### How many creatures fit in a steady frame

A frame of 200 ms is 800,000 cycles at 4 MHz. Less the fixed part (a tick with no creature, and `W`), divided by the
cost of a creature:

| Build | Creatures in a frame, no rebuild | With the start's rebuilds spread over the ticks | The start's tick, rebuilds included |
|---|---|---|---|
| small | 9 | 4 | 1,206,000 cycles, 302 ms |
| base | 11 | 6 | 1,019,000 cycles, 255 ms |
| fast | 22 | 17 | 539,000 cycles, 135 ms |

So on the small and base builds the start already runs slower than 5 ticks a second on average, because of the food
map: it is rebuilt every 5 ticks or so (a mushroom ripens, a pile or mushroom is eaten up), and each rebuild is about
two creatures' worth of time even when it reaches only the start's few dozen cells. A frame with a rebuild in it
stretches to 300-900 ms. Once the dwarves have dug a large area, a rebuild is seconds long and the game stops for it.

## The fuller game: an estimate

**This is an estimate**, from the numbers above, not a measurement. Bytes are for the code; heap at 64 / 32 wide.

| Feature | What it needs | Bytes | Heap | Time |
|---|---|---|---|---|
| Sleep and beds | A tiredness property (a record of 5 cells, so 16-byte slots: the pool doubles to 512 bytes); a bed map (beds built with a key, as marks); a tired dwarf walks to a bed and sleeps some ticks | 150-250 | +4,100 / +2,200 | A few thousand cycles a dwarf a tick. The bed map changes only when a bed is built or taken: rare rebuilds |
| Stockpile and hauling | Digging leaves a stone; a stockpile zone marked with a key; a carrying property; two maps, loose stones and free stockpile cells; pick up and put down | 400-600 | +7,700 / +3,800 | Every pick-up and every put-down changes a map. At the start's scale that is a third of a second each on base; on an opened map, 7 seconds each. **The dearest feature by far** |
| A workshop | A building placed with a key; a job (fetch a stone from the stockpile, work some ticks, make an item), which also needs a way for a dwarf to choose among jobs | 300-500 | +3,800 / +1,900 | Its map changes only when a workshop is built; it adds hauling trips, so more of the rebuilds above |
| A threat: raids | A goblin kind. A wanderer that hits costs about 117 bytes (the cat below). One that hunts dwarves can't use a map of dwarves, which would change every tick: it steps toward the nearest dwarf by row and column instead. Dwarves need health and a fight | 250-400 | +0 | About as a rat, per goblin: each one takes a place a rat could have had |
| A threat: water | Water spreads each tick over its neighbours. Each water cell's update looks at 4 cells, much as a search's cell: about 25,000 cycles on base | 200-300 | +1,300 / +700 | A flood of 30 cells costs a whole frame, and it changes walls, so both maps want rebuilding every tick. **Not affordable** as it stands |

**All four (with raids, not water):** about 4,000-4,800 bytes of program; heap about 26,000 at 64 wide, 13,000 at
32. At 64 wide that does not fit in 27,904 bytes with the program, unless the maps share one search list (which then
costs a full reset of each map before its search). At 32 wide it fits. In time, the creatures stay affordable
(a dwarf with more choices perhaps 75,000 cycles a tick on base, about 9 creatures a frame); the map rebuilds do not,
and hauling multiplies them. A fuller game needs cheaper maps first (below).

Every word letter A-Z is taken already, and so is every variable a-z. The fuller game's code would have to go in
tables of anonymous blocks (as the kinds' methods are) or reuse letters, and its state in the creatures' records and
heap blocks rather than variables.

## The Objects kit

**Did it earn its place? Yes, for structure; it costs speed.**

**A third kind** needed no edit to any existing word. To check, a cat was added (a random step, as a rat's, then a
hit on the cells around, as a dwarf's; draw `c`; hit does nothing):

```text
[ 4R:1&( w@ 0)( 1 0)%2&(~0) 1P@+ :f@+,255-( M 0)( ; 0)
  1P@o@+ :1+K :1-K :w@+K w@-K]
[ 1P@C 99']
[ ]
0"Cats"5F
```

That is 117 bytes. Every word before the main program stayed as it was, and the status line counted cats by itself.
The main program did need three small edits: the kinds count (2 to 3, and `3F y!` to `4F y!`), the cat's letter in
the start picture, and a case for it in the picture's loader (`:99-\ ; y@6+@d@V 46k! 0)(`). A picture letter in each
kind's table would make the loader take any kind with no edit; the legend at the right of the screen would still
need a line. The cat's methods reuse the shared words (`M`, `K`, the rat's step), which is where most of a kind's
behaviour lives.

**The cost.** Measured on the base build with a loop of 1,000: a send (`o@0G`) costs 3,554 cycles where a direct
word call costs 617, and a property (`2P@`) 2,064 where `s@4+@` costs 1,095 (small 3,805/617 and 2,201/1,232; fast
1,625/304 and 906/458). In 300 ticks FORT makes 5,661 sends and 16,935 property uses: about 12,000 cycles a creature
a tick on base, or 18% of its 66,200. A plain version would not save all of it, since it would still need to choose
the kind's code (a case ladder on the kind), but most.

The kit is 22 bytes; FORT uses `P` 28 times and `G` 6.

## What got in the way

- **The distance maps cost 25,600 cycles a cell on base.** Each cell taken from the list calls `N` four times, and
  each `N` reads the cell, compares, stores and appends: about 35 characters run per neighbour. This is the main
  result of the trial.
- **26 letters for words, 26 for variables: all used.** FORT names 26 words and 26 variables. Several variables do
  two jobs (`d`, `i`, `k`, `x`), noted at the top of `FORT.TXT`. A bigger game has to keep its code in tables.
- **Compares are signed, and the heap is above 32767 on the Z80.** A pass over the pool can't test `address <
  end` directly: `U` tests the difference instead (`:p@@-0<0=\`), which also copes with the end coming down past
  the pass when a creature dies.
- **Properties and messages are bare numbers** (`2P@` is hunger, `0G` is act), as the Objects study found. The list
  at the top of the source is what keeps them readable.
- **Leaving a block with `\` reads forward on the small build**, which has no skip cache: `W` with nothing to do
  still costs 17,000 cycles there, against 2,300 on base.

None of these needs a language change to finish the trial. The first is the one a fuller game can't get round in
B8Script as it is; see below.

## Making the maps cheaper

The problem: a rebuild visits every cell it reaches at 25,600 cycles each, and the food map is rebuilt every few
ticks. The options, none tried yet:

| Option | Gain | Cost |
|---|---|---|
| A. A tighter search: `N` written into `L`, fewer characters per neighbour | Every rebuild faster, the design unchanged; how much is not measured | Less plain code; the cost stays per cell, so an open map is still seconds |
| B. Spread a rebuild over frames: `L` stops after so many cells a frame, and resumes | Steady frames whatever the map's size | Creatures use a stale map while it finishes; a second map, or care with the half-built one |
| C. A new goal added in place: a search from it alone, which stops where it improves no cell | A ripening mushroom or a new mark costs only the cells that got nearer: few | Removing a goal (food eaten, rock dug) still needs a full rebuild, or a creature that finds its goal gone and flags it |
| D. A cap on the steps (say 30): a cell further away is "not reached" and the creature wanders | Bounds every rebuild | Creatures far from food don't find it |
| E. Fewer triggers: mushrooms ripen in batches every N ticks | Fewer rebuilds, easy | Doesn't help hauling, where the triggers are the game |
| F. A built-in search, in machine code | Likely tens of times faster (a guess) | A language change, for Robb to decide, and on every interpreter |

**Recommendation:** try A and B together next, as a measurement: A shows how far plain B8Script can go, and B keeps
the frames steady whatever is left. C is worth adding for the food map's ripening mushrooms. F only if those leave
the fuller game out of reach.

## Known limits

- Creatures can share a cell: the occupancy map keeps only the one that came last, so a dwarf can't hit the others,
  and only the last one drawn shows.
- A creature moved into a freed slot during the acts, before its own act, misses that tick's act.
- A search spreads no further than 253 steps; at most 31 creatures, 128 marked rocks, 32 food cells.
- `FORT.TXT` with its comments needs about 25 KB with its heap: more than `ref.py`'s usual room, so the tests run it
  in the Z80 build's layout.

## Files and tests

| File | What it is |
|---|---|
| `FORT.TXT` | The program, with its comments: the rules, the screen, the maps, the variables and properties are listed at the top |
| `FORT.B8S` | Made from `FORT.TXT` by `b8strip.py`; don't edit it |
| `test_fort.py` | The scenarios on `ref.py`, the build comparison, and the stack depths |
| `measure_fort.py` | The sizes, the heap and the Z80 timings in this README |

```text
python3 test_fort.py               the scenarios, on ref.py
python3 test_fort.py OUT           the scenarios, then each Z80 and Windows build in OUT (gamecheck.compare)
python3 test_fort.py depth         the peak stack depths over the scenarios
python3 test_fort.py measure [OUT] the sizes, the heap and the Z80 timings
```

OUT is `B8Script-interpreters/testing/out` once the builds are made. The scenarios run with a fixed seed, both
`FORT.B8S` and `FORT.TXT`, at 64 and at 32 wide, and the outputs must match:

- a hungry dwarf reaches food and eats;
- a marked rock gets dug, and the food map sees the new floor; then the dwarf eats from the pile it dug through to;
- rats eat, and breed;
- a rat gets squashed;
- a dwarf starves when the food is gone (at tick 360-370);
- the keys: the cursor, a mark, marking floor (nothing), a mark taken back, pause, quit;
- FORT's own start, 300 ticks.

`gamecheck.compare` then runs `FORT.B8S` and `FORT.TXT` on every Z80 build (small, base, fast; checked and not) and
every Windows build, with 20 times the usual run, and compares each with `ref.py`: all match.

**Peak stack depths** over the scenarios (`stackdepth.py`'s measure): data 11, return 14.
