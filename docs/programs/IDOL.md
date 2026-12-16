# How IDOL works

[`games/IDOL.TXT`](../../games/IDOL.TXT) has the words; this is the view from above.

IDOL is a space trading game on an 80 × 24 screen. You start in debt with a small ship, trade between the 64 systems
of a generated galaxy, smuggle when it pays, fight or flee, take contracts, upgrade your ship, and track down the six
parts of an ancient idol, which can only be bartered for. You win by holding all six with the loan repaid; the score is
the days it took. A save code of 48 characters lets you stop and go on later.

It is the largest B8Script program, about 13.6 KB stripped. The commented `.TXT` is about 62 KB, too big to load on a
small machine, so it is the documentation and `IDOL.B8S` is what runs.

## The main problem: a big program in 26 letters

B8Script has 26 words and 26 variables. IDOL needs about 80 routines and about 50 cells of state, so most of it can't
have a letter. Three blocks on the heap get round that.

**Numbered routines.** A table `z` has 80 slots of a cell each. A routine is an anonymous block stored in its slot, and
`n Z` calls it:

```
[Z:+z@+@{]
[P:+z@+!]
[ 5G@p! 21G@:*:+:+ l! ... ] 24P
```

`Z` fetches the slot's address and puts it on the return stack with `{`; its own `]` then jumps there, as if `Z` had
been called from there, and the routine's `]` returns to whoever called `Z`. Letters are kept for the small words that
run most: printing, the random numbers, the distance, the price.

**Numbered state.** The game's state is 50 cells in block `g`, and `n G` gives cell n's address:

```
[G:+g@+]
```

Cells 0 to 33 are the player's state, in the order the save code packs them: the seed, the day, the cash, the debt,
where you are, the cargo, the ship and its upgrades, the wanted days, the idol parts held and known, and a contract.
Cells 34 to 41 are a duel, and 42 to 48 an offer being looked at.

**The galaxy block.** `h` is 1,088 bytes: each system's x, y and kind byte (type, safety and a visited bit), the stock
of its 8 goods, the day its stock was last brought up to date, where the six idol parts lie, the chart's keys and
characters, and the save code being made or read.

| Name | Holds |
|---|---|
| `g` | the state, 50 cells by number |
| `h` | the galaxy, 1,088 bytes |
| `m` | the message buffer: three lines of 80 bytes and the newest's number |
| `z` | the routine table, 80 cells |
| `o` | where printed characters go: 0 the screen, else the next byte of a message |

## The galaxy is grown, and most of it is never stored

`20` makes the galaxy from the seed, so the same seed always gives the same galaxy. Home is at the centre. Each new
system grows from one already placed: a random offset within the starting ship's range, which must land on the chart
and at least 2 cells from every other system. A grid of 58 × 18 bytes (the chart with a border) is taken from the heap
to test that, and given back at the end. Since each system is in range of one before it, all can be reached with the
starting tank.

Each system gets a random type, and a safety from its distance from home: policed, frontier or lawless. The six idol
parts go to six systems, mostly off the policed ones.

Only the stock levels are stored. Everything else that looks like data is worked out when it is needed, from the seed
and a number. `H` starts the random state from the seed plus n:

```
[H 0G@+ 25173*13849+ r! 1R;]
```

A system's name is `1000 + i`, a price is the system, the good and the day, an offer or a rumour is the day and the
system. So they come out the same every time they are worked out, and in a loaded game too, and none of them is
saved. Each such word keeps the random state on the return stack and puts it back (`r@{ ... }r!`), so printing a name
never upsets the dice of a duel.

A name is 2 or 3 syllables from a table of 32 two-letter syllables in one string; the first letter is masked with 223
to make it a capital.

## Prices and stock

A good's normal stock N in a system is 100 where it is produced, 20 where it is consumed and 60 otherwise, from a
string of 24 digits, six for each type. The two contraband goods go by safety instead. The price to buy is the base
price × (180 − stock) ÷ 120, so it runs from one and a half times the base at stock 0 down to half at 120. Then a
wobble of up to 10% either way, drawn by `H`, so nothing is stored:

```
[Q r@{ 180%- %:{"ABCFHOLN"+,64- *12/; }5G@8*+1G@509*+H :21R10- *100/;+ }r!]
```

The bases are multiples of 10, kept as letters (64 plus base ÷ 10), so the price is that × (180 − s) ÷ 12.

A large trade goes at the price halfway through it (`28`, `29`), so buying a lot raises your own price. Selling gets
seven eighths of the buying price there, so buying and selling in one place loses money. Because the price moves with
the quantity, the most you can buy isn't a division: `27` finds it by binary search.

Stock drifts back toward N by an eighth of the gap a day, for at most 8 days. It is worked out only for the system you
arrive at (`33`), from the day it was last brought up to date, so the other 63 cost nothing.

## Money past 32767

Cash goes far past the largest cell, so it is two cells, high × 10,000 + low, with low always 0 to 9,999. `C` adds an
amount (which is always below 32767) with one division, then one carry or borrow. `W` gives the cash, or 30000 when
there is more; every price is below 30000, so that is all a purchase needs to compare with.

## Distance and fuel

`D` is four times the squared distance between two systems, with x counted at half, because a screen cell is about
twice as tall as it is wide. Ranges are compared on that, with no square root. The fuel a jump costs is the root,
which `J` finds by taking away 8c + 4 (the step from 4c² to 4(c + 1)²) until nothing is left:

```
[J 0% 1(:0>0=\ %:8*4+{%}- %1+% 1);]
```

## The screen and the messages

The screen is drawn once (`3`), then only what changes: the status line (`S`), the side panel (`12`), the main area
(chart, market, shipyard, duel or help) and the three message lines.

The chart (`24`) keeps the character it last showed for each system and prints only those that change, so a jump
sends little to the terminal. It also gives each system in range a key, 64 × D + i − 32768 (nearer first, then
the lower number), so that the w and s keys (`14`) can step to the next nearer or farther system in range by comparing keys.

Messages scroll through three slots of 80 bytes; a new one goes in the oldest slot, so nothing is copied. While a
message is being written, `o` points into its slot, and `E`, `T` and `N` write there instead of to the screen. A
message's bytes are copied raw and decoded only when `F` prints the slots, later and with `F`'s cells on the stack.
So no message uses an escape: a variable's would print the value it has then, and the cursor's would take `F`'s
cells. Numbers in messages go through `N`.

## The flow

1. **The title.** While it waits for a key, the idle event counts `r` up, so the player's timing seeds the galaxy. n
   starts a game; l reads a save code (`73`).
2. **The start.** A new game (`21`), the galaxy (`20`), every system's stock marked as never worked out (`22`). Then
   the screen, and you arrive at home (`19`).
3. **The main loop.** Put the cursor on the choice, read a key, and run it, with a fast switch where each case drops
   the key, runs and breaks past the rest. The keys: c chart, m market, y shipyard, k take a contract, l pay the loan,
   f refuel, r repair, t trade for an idol part, v the save code, ? help, q quit; in the views, w and s move, Return
   jumps, b buys and x sells.
4. **A jump** (`18`) costs fuel and a day, adds 1% to the debt and counts the wanted days down. Then the random state
   starts from the day and the system, so the same jump on the same day always goes the same way. An encounter may
   follow (`42`): pirates, police or debt collectors, by the system's safety and your record. Then you arrive (`19`):
   the stock is brought up to date, an idol part here becomes known, a carry contract is paid, and the day's rumour and
   offers are shown.
5. **A duel** (`45`) goes turn by turn: laser (close only), missile, close in, pull back, flee (far only), or pay. A
   lost duel uses the escape pod, or without one ends the game.
6. **The end**, when q tells why: you quit (the save code is shown), were destroyed, won, or day 999 came.

Ctrl-C during a game shows the save code and asks whether to quit: the break event `[1` does it.

## The save code

The code is 48 characters: a salt, 46 characters of data and a check. The data is a format version, the state cells 0
to 33, each at its own bit width, and the stock of the 8 goods where you are docked: 276 bits, 6 to a character. The
widths are one string, a letter each:

```
"PJJNOFGGGGGGGGBCCCBBGDAAEFFBFCGJOA"
```

`P` is 16 bits for the seed, `J` 10 for the day, and so on. `70` packs a value's bits, top first, by doubling it and
taking the sign; `71` unpacks them the same way.

The data values are then hidden with r − v, masked to 6 bits, for draws r started from a fixed key and the salt, so two
close saves look different and the code can't simply be edited. Doing it twice undoes it, since r − (r − v) is v. The
check is c = 3c + value, mod 64, over the salt and the data, so any one changed character changes it. The alphabet is
A to Z, a to z, 0 to 9, `-` and `_`, with no slash, which a string would need to escape.

What isn't saved is worked out again: the visited marks are lost, the stock elsewhere is set to normal on arrival, and
each jump starts its own random state from the seed.

## Things to know when reading it

- Every routine's note gives its number, its stack effect and the scratch variables it uses. Since the scratch letters
  are shared, the notes are how to tell which routines may call which.
- A slash in a comment is an escape, as in any string, so divisions are written out in words.
- Where a note names a number (the tank, the normal stock N, and so on), it is one of the game's rules.
