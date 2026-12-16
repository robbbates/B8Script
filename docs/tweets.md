# Tweet games

Twenty-nine B8Script games, in two sizes:

- **Tweet 140**: the classic tweet. Thirteen games.
- **Tweet 280**: the tweet since 2017. Sixteen games that need the room.

Each one is a complete program, with no line breaks and nothing left out. Paste it into a runner and play.

The files are in `games/` (at the root of the repository): [`tweet140/`](../games/tweet140/) and [`tweet280/`](../games/tweet280/). Lights Out, Breakout, Mastermind and Hangman share their names with full-size games, so their files are `LIGHTS14.B8S`, `BRKOUT28.B8S`, `MASTER28.B8S` and `HANGMN28.B8S`. `test_tweets.py` in `testing/` checks each folder's limit and plays every game with scripted keys on the checked reference interpreter; `test_tweets.py --all` adds the check that Tic-tac-toe never loses, which plays all 201 legal games against it, and checks Chomp's table against a solver at all 330 positions. All of them were developed and tested on `ref.py`. `gamecheck.py`, which compares the CPU builds with it, runs a tweet game when it is given its name.

| Game | 140 | Kind | You press |
|---|---|---|---|
| [Hi-Lo](#hi-lo) | 140 | Guessing | Digits, Return |
| [Hurkle](#hurkle) | 140 | Guessing | Key, two digits (column, row) |
| [Lander](#lander) | 137 | Physics, turn by turn | 0–9 |
| [Nim](#nim) | 137 | Strategy against a perfect opponent | 1–3 |
| [Reflex](#reflex) | 140 | Reaction time | Any key |
| [Ski](#ski) | 137 | Real-time scroller | j, l |
| [Rock Paper Scissors](#rock-paper-scissors) | 138 | Against an AI that learns | 1–3 |
| [Simon](#simon) | 139 | Memory | Digits |
| [Pig](#pig) | 140 | Push your luck | h, any key |
| [Tron](#tron) | 140 | Real-time, 2D | `,` and `.` |
| [Lights Out](#lights-out) | 135 | Puzzle | a–y |
| [Lights Out, a random start](#lights-out-a-random-start) | 138 | Puzzle | Any key, then a–y |
| [Lights Out, the key's start](#lights-out-the-keys-start) | 137 | Puzzle | Any key, then a–y |

| Game | 280 | Kind | You press |
|---|---|---|---|
| [Snake](#snake) | 273 | Real-time, 2D | `,` and `.` |
| [Mastermind](#mastermind) | 278 | Deduction | Four digits, Return |
| [Nim 3-5-7](#nim-3-5-7) | 275 | Strategy against a perfect opponent | Heap, then count |
| [Duel](#duel) | 275 | Real-time, against the computer | `,` and `.` |
| [Kingdom](#kingdom) | 270 | Economic strategy | A number, Return |
| [Tic-tac-toe](#tic-tac-toe) | 277 | Against an unbeatable opponent | 1–9 |
| [Blackjack](#blackjack) | 280 | Cards | h, any key |
| [Copter](#copter) | 260 | Real-time, one key | Any key |
| [Breakout](#breakout) | 277 | Real-time arcade | j, l |
| [Hangman](#hangman) | 277 | Words | Letters |
| [Maze](#maze) | 271 | A new maze every game | i j k l |
| [Reverse](#reverse) | 275 | Puzzle | Any key, then 2–9 |
| [Hopper](#hopper) | 280 | Real-time, cross the traffic | i j k l |
| [Invaders](#invaders) | 279 | Real-time shooter | j, l, space |
| [Chomp](#chomp) | 277 | Strategy against a perfect opponent | Row 1–4, then column 1–7 |
| [Wordy](#wordy) | 278 | Words | Any key, then letters |

Ski, Tron, Snake, Duel, Copter, Breakout, Hopper and Invaders are real-time. Tron, Snake, Duel, Breakout, Maze, Hopper, Invaders and Chomp clear the screen with `/{` and draw with the cursor escape `/~`, Lights Out clears it once and draws each cell in its place with `/~`, and Simon clears its line with `/}`, so those need a console that does the screen escapes (see [The console](b8script.md#the-console)). The rest are plain teletype games.

After a game, a key starts the next one in every game that has the room: most print their title again and its wait for a key starts the next game, the rest wait for a key after the result. The real-time ones first wait until no key has come for 99 ms, so a key still held from the game doesn't start the next. Pig starts the next game at once, as its first key rolls. Ski, Tron, the three Lights Outs, Snake, Duel, Tic-tac-toe, Maze, Hopper, Invaders and Chomp have no room for it, and end.

## The tricks that make them fit

These come up again and again.

- **Randomness from the player.** No machine has a clock B8Script can read, but a person can't time a key to the millisecond. `32767?%;` waits up to about 32 seconds for a key and leaves the milliseconds that were left, and that is the seed. Pig rolls its die this way on every key (the time left, mod 6), so every roll is fresh. Reverse has the idle event count instead: `[31r^;]` adds 1 to r while `0?` waits for a key.
- **A steady frame.** `n?` leaves the key and the time that was left. `99 1(?%...:);` acts on each key and then waits again for just that time, so a frame lasts 99 ms whatever keys come in it, and holding a key doesn't speed the game up. Ski, Tron, Snake, Duel, Copter, Breakout, Hopper and Invaders all frame this way. Where the loop's last 0 can do a job, it does: Tron and Duel add it to the direction, Invaders stores it to clear a variable.
- **A generator you can replay.** `r@25173*13849+:r!256/;` is a linear congruential generator; its low bits repeat quickly, so the code always takes the high byte. Set `r` to the same seed and you get the same numbers again. Simon uses this to store nothing: it replays the sequence to show it, and again to check your answer.
- **The stack as a variable.** A counter that lives on the stack under a loop costs one character to update (`1-`), where a variable costs five (`1~t^;`). Hi-Lo's tries, Nim's sticks, Reflex's rounds, Ski's and Tron's scores, Pig's turns and Lights Out's presses all live there, and so do Maze's keys and Hopper's score.
- **Flags are −1.** A true flag is all ones, so it is arithmetic. `:106=%108=-` turns the keys j and l into −1 and +1 with no branch, and Hi-Lo's `:0<%0>-` turns a difference into its sign the same way. `flag 32&` is 32 or nothing; Lights Out gets the same from a cell that holds 0 or 1 with `32*`.
- **Numbers inside the string.** `/h` in a string prints the variable h as `#` would, so Lander's status line is one string, `"/;h/h v/v f/f ?"$`, with no `#` at all. It prints the value the variable has when the string is printed; a number worked out on the stack still needs `#`.
- **The cursor place comes off the stack.** `/~` takes a row and a column, both from 0, from under the string's address, and a map index divided by the map's width leaves just those two, quotient then remainder. So `:64/"/~O"$` draws Tron's bike at its place in a 64-wide map. Snake and Duel do the same, Breakout divides by 32, Maze by 41, and Lights Out by 5, to put each of its 25 cells in a 5 × 5 square.
- **Two places in one string.** Each `/~` in a string takes the next row and column, the first `/~` the pair nearest the string. Breakout draws its ball and its score with one `$`.
- **Pick the string, then print it.** `" CRASH"v@5<(;" LANDED"0)$` pushes one message, swaps in the other if the test holds, and prints whichever is left: an if-else with one `$`.
- **Padding instead of edge tests.** Lights Out's grid has a dead border, as [Conway's Life](../games/LIFE.TXT) does, so pressing a corner toggles border cells that are never shown. Tron goes the other way: its arena is a torus, so `1023&` is the only bounds check it needs.
- **`1:(` is a value and a true flag.** `(` needs a flag, and a nonzero count is one, so `4:(` starts a loop with 4 on the stack in three characters. Tic-tac-toe uses it three times.
- **Allocate and clear in one go.** `0_g!` notes the heap top, then `1024 1(0 1_.1-:)` allocates one byte at a time and stores a 0 in each. That is cheaper than allocating the block and clearing it with an index. Tron, Snake, Duel and Breakout use it, and Lights Out fills its grid with 1s the same way, `1 1_.`, so every light starts on.
- **An unsigned bounds test.** `32767&30<` is true only for 0–29: masking turns a negative number into a large positive one. Breakout clamps its paddle with it, one test instead of two.
- **Hide the cursor while drawing.** Tron, Snake, Duel and Hopper hide it with ``/` `` in their first string, so it doesn't sit beside the bike. The end event, `[2"/|"$]`, shows it again however the game ends, Ctrl-C included.
- **Rotate a cell.** There is no rotate, but `::0<-+` rotates left one bit in six characters: 2v minus the sign flag. The flag is −1 when the top bit is set, so subtracting it puts that bit into bit 0, and 2v is even, so it never carries. Rotating right costs about three times as much, but left 15 is right 1, so one word, `[R:(%::0<-+%1-:);]`, does both. Hopper keeps each lane of traffic in one cell and moves it with R, and Invaders does the same with each row of its formation.
- **Test a bit by rotating it to the top.** With no shift, `1<<x` is a loop. Rotating the cell left by x brings bit 15 − x to the sign instead, where `0<` reads it; `1~>` (above −1) is "the bit is clear" in three characters. Hopper's collision test is `y@:+g@+@x@R1~>`, the frog's lane rotated by its column.
- **Many speeds from one counter.** Hopper moves row c when its counter t is a multiple of c, and t goes up 1 for each of the 7 rows it draws, 7 a frame. 7 shares no factor with 2 to 6, so each row moves exactly every c frames, evenly, with no counter of its own.
- **A negative number costs a character.** `-` always subtracts, and a negative number is the number and `~`: `1~` is −1. Subtracting beats adding a negative (`3-`, not `3~+`), and a flag that is only tested can be stored as 1 rather than `1~`. Two numbers in a row still need a space, `5 3~`. The stripper (`b8strip.py`) keeps exactly the spaces B8Script needs, and every game here is already in its stripped form. Beside each one is a `NAME.TXT`: the same code laid out with comments, which strips back to it.

[↑ Back to top](#tweet-games)

## Tweet 140

Thirteen games of at most 140 characters. Each title is just a name and the keys; the rules are here.

### Hi-Lo

```text
[N0 1(0?:13=\:'48-%10*+1);]1("/;0-127, 7 tries. Key"$32767?%;127&s!7 1("/;"$N:g!s@-:0<%0>-61+'1-:0>g@s@-&);g@s@-:(" was /s"$0)0=(" WIN"$0)1)
```

Press a key to start, then type guesses and press Return. The number is 0–127 and you get 7 tries, and 2⁷ = 128, so a perfect binary search always wins and one wasted guess can lose. That makes it a game rather than a quiz. Each guess is answered with a symbol: `<` is too low, `>` too high and `=` right, so `64>` means 64 is more than the number. If you lose, it shows the number. Then the title comes back, and a key starts the next game.

- `N` reads a number from the keys, echoing digits but not the Return, so the answer lands on the same line.
- The seed, the time left when the key came, is masked with `127&`, so the secret is in range with no division.
- The tries counter lives on the stack; the loop runs while tries are left and the guess is wrong.
- **The answer is arithmetic, not a message.** `s@-:0<%0>-` is the sign of the guess minus the secret, −1, 0 or +1, and 61 more is the code of `<`, `=` or `>`. So the hint is printed with one `'` and no branch.

### Hurkle

```text
1("/;Key"$32767?%;100/%;10/x!y!5:(10'0?:'48-x@-c!0?:'48-y@-r!r@:(0<5~*78+'0)()c@:(0>18~*69+'0)()r@c@|0=\1-:) (" WIN"$0)("/;It was /x/y"$0)1)
```

Press a key to start; the wait seeds the Hurkle's place. Then enter each guess as two digit keys, column then row (x, y), with no Return: `00` is the top left corner and `99` the bottom right, so `90` is the top right. Each guess is echoed on a line of its own. A wrong guess gets N, S, E, W or a pair right after it; north is a lower row number. A hit prints WIN; after five misses, `It was` and the hidden column and row. Then a key starts the next game.

- The seed is the time left in the start wait, 0 to 32767, never negative, so one `100/%;` puts it on the grid. One more division splits it into its column and row.
- Each guess is kept only as its difference from the Hurkle, so the hint and the hit test reuse it. Each direction comes from the sign of its difference, and a difference of 0 prints nothing: it skips the letter and runs an empty else, whose `)` takes the 0 as a false loop flag (*If not zero, using the value up either way* in [idioms.md](idioms.md)).
- The loop breaks on a hit, so the guesses left are the win flag. The space in `) (` is the one that matters: written together, `)(` would be an else.
- `/x/y` in the losing string prints the two variables, cheaper than `x@#y@#`.

### Lander

```text
"LANDER burn 0-9, v<5"$1(1000h!0v!99f!1("/;h/h v/v f/f ?"$0?:'15&:f@>(;f@0):f@%-f!v@%-3+v!h@v@-:h!0>)" v/v"$" CRASH"v@5<(;" LANDED"0)$0?)
```

You start at height 1000 with no speed and 99 fuel. Each turn press 0–9 to burn that much fuel. Gravity adds 3 to your downward speed and a burn takes it off. Touch down at under 5 to land. The last line shows your speed at touchdown and whether you landed or crashed, and a key starts the next game.

The numbers are tuned so the classic trick, a **suicide burn**, is needed: the least fuel that can land at under 5 is 89, so 99 leaves almost no slack. Fall freely for about 20 turns, then burn hard and feather the last few turns. A search over every burn sequence found landings at speed 1.

- `0?:'15&` echoes the key and maps the digit keys to 0–9 with no subtraction (and space to 0).
- The burn is capped at the fuel left with `:f@>(;f@0)`.
- The status line and the speed at the end are strings with variables in them, `/h`, `/v` and `/f`, so the game has no `#`.

### Nim

```text
1("/;NIM 1-3, last loses. Key"$32767?%;7&20+1("/;"$:#" take "$0?:'3&:0=--:1<:(" you lose"$0)\", I "$:1-4/%;:0=-:#-:1<:(" I lose"$0)0=);1)
```

Press a key to start: there are 20 to 27 sticks. You and the computer take 1–3 in turn, and whoever takes the last stick loses. Each line shows the sticks left, the key you pressed, and what the computer took. The computer plays perfectly. It always tries to leave a number that is 1 more than a multiple of 4, so it takes (n − 1) mod 4, or 1 when that is 0. You can beat it only by finding that rule and getting there first, and on 2 starts in 8 (21 and 25) the position is already lost. After a game the title comes back, and a key starts the next.

- The stick count lives on the stack, with no variable.
- `3&:0=-` turns any key into 1–3: the low two bits, with 0 bumped to 1. The computer's move is the same bump on `4/%;`.
- `1<:( message 0)\` prints the message and leaves the main loop in one go.

### Reflex

```text
[31t^;]1("/;REFLEX: key at GO. Key"$0t!0?;0s!5 1("/;wait.."$t@2047&999+?;:{(" early"$999 0)}0=(" GO! "$0t!0?;t@:#0):t!s^;1-:);" total /s"$1)
```

Five rounds. After a random pause it says GO!, and you hit a key as fast as you can. Pressing during the pause costs 999. Lowest total wins. After the total the title comes back, and a key starts the next game.

- **The idle event is the clock.** `[31t^;]` adds 1 to t each millisecond that `0?` waits with no key, so `0t!0?;` leaves your time in t. It both times you and, at the start, seeds the first pause. Each pause is your last time, masked and offset, so it is different every round.
- The pause is one `n?`, a timed wait, during which the idle event doesn't run. `?;` keeps the key and drops the time left; a key means you jumped early.
- The score is in milliseconds on every build. The one exception is Windows older than 10 version 1803, which has no high-resolution timer: there each wait is a tick of 15.6 ms.

### Ski

```text
[S1(:1<\32'1-1);]5q!9p!0r!0 1(r@25173*13849+:r!:0<%256/;31&p@<%-:p^;99 1(?%:r^;:106=%108=-q^;:);~q^1-8~&\p@S"|"$q@1-S"V"$8q@-S"|/;"$1+1)#
```

A slalom course scrolls up past your skier, `V`. Steer with j and l to stay between the poles. There is no title: the course starts at once. The score, printed when you crash, is the number of lines you survive.

- The course wanders by −1, 0 or +1 a line. It is the difference of two random bits, one of them more likely to be set the further right the course is, so it drifts back toward the middle and never leaves the screen. No clamping code needed.
- The skier is kept as `q`, its place relative to the left pole, so a crash is just `q` outside 1–8 and a line is always three runs of spaces.
- Every key you press is added into the random state, so your steering changes the course to come.
- The score is a count on the stack, under the loop: `1+1)` adds a line and loops, and `#` prints it at the end.
- One frame is a steady 99 ms, about 10 lines a second, however many keys you press. Make the number bigger to slow it down, smaller to speed it up.

### Rock Paper Scissors

```text
"RPS 1 2 3 to +-5"$0_t!9:(0 1_.1-:)i!1(0s!1("/;? "$t@i@+:,1+3/%;c!0?1-3&:p!%."RPS":p@+,'c@+,'32'i@3*p@+9/%;i!p@c@-4+3/%;1-s^:#:5<%5~>&)0?)
```

Press 1, 2 or 3 for rock, paper or scissors. Each line shows your move, the computer's, and the score. First to +5 or −5. Then a key starts the next game, against the same computer: it keeps what it learned.

The computer learns. It keeps a 9-entry table indexed by your last two moves, holding what you played the last time that pair came up. It predicts you'll do it again and plays what beats that. People are bad at being random, so it catches patterns fast: it beats the cycle 1 2 3 by −5 after 9 rounds. To beat it, you have to model its model.

- The table is 9 bytes of heap, cleared as it is taken: `0_t!` notes where it starts, and `9:(0 1_.1-:)` takes each byte with a 0 in it. So its first guess is always rock.
- The history index is `(i·3 + p) mod 9`, an order-2 Markov context in eight characters.
- The result is `(p − c) mod 3`: 0 tie, 1 you win, 2 it wins. One more, mod 3, less 1 is the score change, 0, +1 or −1, with no branch: `p@c@-4+3/%;1-s^` adds it to the score and leaves the new score.

### Simon

```text
[Dr@25173*13849+:r!256/;7&49+]1("/;SIMON key"$32767?%;s!0n!1("/M/}"$s@r!1n^1(D'1-:);999?;;"/M/}"$s@r!1~n@1(%0?:'D=&%1-:);)" score "$n@1-#1)
```

A string of digits flashes for a second and is wiped, and you type it back on the same line, which is wiped again before the next flash. Each round adds a digit. One mistake and the game is over: it shows the score, the rounds you got right, and a key starts the next game.

It stores no sequence at all. The digits are generator output from a fixed seed, so resetting `r` to the seed replays them: once to show them, and again to check what you type. The sequence is unlimited and costs no memory.

- `"/M/}"` goes back to the start of the line and clears it: once to hide the digits, and once before each flash, so the whole game stays on one line.
- The check is an AND of all the comparisons, so a wrong digit doesn't stop you typing the rest; the round just fails at the end.

### Pig

```text
1("/;PIG to 100, h=hold"$0y!0s!0 1("/;bank /y turn /s roll "$32767?6/%;1+d!104=:0=(d@#0):s@&y^;d@1=|:(0s!%1+%0)0=(d@s^;0)y@100<)#" turns"$1)
```

The dice game Pig, solo: reach 100 in as few turns as you can. Each line shows your banked score and the points riding on this turn, then the roll, each with its label: `bank 20 turn 8 roll 2`. Any key rolls the die; a 1 loses the turn's points. Press h to bank them and end the turn. The number of turns is shown at the end, and the next game starts at once: its first key rolls. A common rule of thumb is to bank at about 20, but the end game is subtler.

- The die is the key wait itself: the time left when the key comes, mod 6, so each roll depends on your timing to the millisecond. Wait 32 seconds with no key and the roll is a 1.
- Holding banks the turn with `s@&`, a branchless "add s if h was pressed". Holding and rolling a 1 share one end-of-turn branch.
- The turn count lives on the stack, under the end-of-turn flag: `%1+%` adds one to it.

### Tron

```text
[2"/|"$]"/{/`"$0_g!1024:(0 1_.1-:):d!:i!1(:11/;99%-1(?%:44=%46=-d^;:)d@+:1&63*1+%2&1%-*i@+1023&:i!:64/"/~O"$g@+:,%1%.%1+%0=)17 0"/~score "$#
```

A light cycle that never stops, leaving a wall behind it. `,` turns left and `.` turns right. Run into the wall, anywhere along it, and you're done. The arena is 64 × 16 and wraps at the edges, so the danger is only ever the trail. Survive as long as you can: the score is the number of steps. It speeds up as you go: each step takes 99 ms less 1 ms for every 11 steps so far.

- The arena is a 1024-byte map in the heap, cleared as it is allocated. `1024:(` keeps the count on the stack as the loop's flag, and the loop's last 0 becomes the direction, the place (the top left corner) and the score. Position `i` is one number, so one `1023&` both wraps the edges and keeps the index in the map.
- The direction is the low two bits of `d`, and a turn is `d ± 1`, with no mask: only those two bits are read. The step comes from `d` with no table: `(d&1)·63 + 1` is 1 or 64, and `1 − (d&2)` gives the sign.
- Drawing is one string, `"/~O"`: one `64/` leaves the row and the column, and `/~` takes them.
- The crash test reads the cell and marks it in one go: `g@+:,%1%.` leaves the old value, nonzero if you had been there. The score is a count on the stack under it.
- **The score is the clock.** Each frame starts with `:11/;99%-`, 99 less the score divided by 11, so the frame shortens as the score grows, with no variable of its own.

### Lights Out

```text
[F:,1%-%.][T:F:1-F:1+F:6-F6+F][Q5/%6*+g@+6+]"/{"$0_g!50 1(1 1_.1-:);0 1(0s!0 1(:5/"/~"$::Q,:s^;32*-97+'1+:25<);32':#s@0=\0?1-31&QT1+1);
```

The classic 5 × 5 puzzle. Each cell is labelled with its key, a to y: an upper-case letter is a light that's on, lower case is off. Pressing a cell toggles it and its four neighbours. Turn every light off. It starts with all 25 on, the famous hard start, whose best solution takes 15 presses. Upper-case keys work too. The board is redrawn in place after every press, with the number of presses so far beside its bottom row.

This is the deepest game here. The puzzle is linear algebra over GF(2): the order of presses doesn't matter, pressing twice undoes a press, and the 5 × 5 board has 2 hidden null patterns, so only a quarter of all boards can be solved at all. The way most people learn to solve it is "chasing the lights": clear each row by pressing the cells below its lit ones, then the lights left on the bottom row tell you which top-row presses to start with.

- The board is a 7 × 6 byte grid: 5 × 5 cells with a dead column on the right and dead rows above and below. Every neighbour of a real cell is then just ±1 or ±6, with no edge tests. The column on the right does double duty as the left border of the next row.
- `F` flips one byte, as 1 − v (each is 0 or 1), `T` flips a cell and its four neighbours, and `Q` turns a cell number 0–24 into an address.
- The grid is 50 bytes of heap, each allocated and set to 1 in one loop, so every light starts on. The border starts on too, but it is never shown or counted.
- **Each cell is drawn at its place.** `:5/"/~"$` divides the cell number by 5, and `/~` takes the row and column that leaves. The screen is cleared once at the start, and every press draws the 25 letters over the last ones, so the board stays in one place.
- The case of each letter is `32*-`: the cell's 0 or 1 times 32, taken off the lower-case letter.
- A count of lit cells, made while drawing, is the win test. The press count lives on the stack and is printed after each drawing.
- `1-31&` keeps every key inside the grid's 50 bytes, so a stray key can never write over the program. Each key lands on one of 32 places. Most keys, digits and punctuation among them, land on a cell. z to `~`, Z to `^` and `:` to `>` land on the dead row below and toggle one bottom-row cell alone: a cheat, left in rather than spending characters to block it. Space, `@`, `` ` ``, `?`, `_` and DEL toggle nothing that shows, but count as presses.

[↑ Back to top](#tweet-games)

### Lights Out, a random start

```text
[F:,1%-%.][T:F:1-F:1+F:6-F6+F][Q5/%6*+a+6+]"/{"$50 1(1-:1%a+.:)1(8+25/%;:QT1?;0=);1(0:z!1(:5/"/~"$::Q,:z^;32*-97+'1+:25<);z@0=\0?1-31&QT1)
```

Lights Out as above, but from a board stirred until you press a key, so each game starts differently (`LIGHTR14.B8S`). To make room it drops the press count.

- **A stir that can always be won.** A random pattern of lights would be unsolvable three times in four. So the board starts all on, and until a key comes, `1(8+25/%;:QT1?0=)` presses every 8th cell, mod 25. Presses from a board that can be solved leave one that can be solved, and 8 and 25 share no factor, so the presses go through every cell. Which of the 50 boards it lands on depends on how long the key took. The fill loop counts down to 0 and leaves the 0 on the stack, where the stir takes it as its first cell.
- **The grid lives in the variables.** The 7 × 6 grid's 50 bytes are the cells of the variables `a` to `y`, from `a`'s address: `50 1(1-:1%a+.:)` fills them with 1s, and `Q` adds `a` where Lights Out fetches `g`. That saves allocating the grid and keeping its address. `z`, past the grid, counts the lit cells. It relies on the variables lying in one block, as they do in every interpreter here; the spec doesn't promise it (see [Don't rely on](b8script.md#dont-rely-on)).
- The draw starts its index and the count at once: `0:z!1(`.

[↑ Back to top](#tweet-games)

### Lights Out, the key's start

```text
[F:,1%-%.][T:F:1-F:1+F:6-F6+F][Q5/%6*+a+6+]"/{"$50 1(1-:1%a+.:);0?1(:25/%;QT1-:);1(0:z!1(:5/"/~"$::Q,:z^;32*-97+'1+:25<);z@0=\0?1-31&QT1)
```

Lights Out again, with the board picked by the key you press to start (`LIGHTK.B8S`), so the same key always gives the same puzzle: "try board q".

- **The key is the seed.** `0?1(:25/%;QT1-:)` takes the key's code c and presses c cells, c, c−1 and on down to 1, each mod 25. The board depends on c mod 50, so the 95 printable keys give all 50 boards this can make, a to z 26 of them, and keys 50 codes apart give the same one (`1` and `c`). As with the random start, presses from a solvable board keep it solvable.
- The grid in the variables and the draw are the random start's.

[↑ Back to top](#tweet-games)

## Tweet 280

Sixteen games that need more than 140 characters.

### Snake

```text
[2"/|"$]"/{/`"$0_g!1024 1(0 1_.1-:);1023m![P64/"/~"$][Rr@75*74+:r!64/;m@&][Q17 0"/~score /l"$][F0 1(;R:g@+,):g@+128%.P"*"$Q][D:1&63*1+%2&1%-*]0r!0i!0j!0d!0l!F1(99 1(?%:44=%46=-d^;:);R;d@3&1+i@g@+.d@Di@+m@&:i!g@+,:7&\:(1l^;F0)0=(j@:P32':g@+:,1-D%0%.+m@&j!0)i@:g@+1%.P79'1);Q
```

Steer with `,` and `.`, eat the `*`, and don't bite yourself. The board is 64 × 16 and wraps at the edges, like Tron's. The score, shown below the board, is how many you have eaten.

- **The tail follows a trail, not a history.** The usual snake keeps a list of every position so it knows where the tail is. This one stores, in each cell the head leaves, the direction it left by (1–4). The tail reads its own cell, clears it and steps the same way, so the body is its own linked list. That saves a 2 KB buffer and about 20 characters.
- Food is 128, so `7&` tests "body" (1–4) and leaves food (128) and empty (0) to the next test.
- The generator is stepped every frame (`R;`), so where the next food lands depends on when you ate.
- `F` places the food and prints the score, so the score changes only when it has to.

### Mastermind

```text
[Rr@25173*13849+:r!256/;255&]5_s!4_c!1("/;MASTERMIND: 4 digits 1-6, 10 tries. Key"$32767?%;r!4 1(1-:s@+R6/%;49+%.:);34s@4+.10 1("/;"$4~?a!s@@c@!s@2+@c@2+!0b!4 1(1-:s@+,{:}%a@+,=b@%-b!:);0w!4 1(1-:a@+,v!4 1(1-:c@+:,:v@=:w@%-w!:{0=&%.}\:);:);" /bB"$w@b@-#"W"$1-:0>b@4<&);" "$s@$1)
```

Type four digits from 1 to 6 and press Return. B is the number in the right place, W the number of right digits in the wrong place. Repeats are allowed in the code and in guesses. The code is shown at the end; then the title comes back, and a key starts the next game.

- Whites are the hard part. A copy of the code is taken with two cell moves (`s@@c@!s@2+@c@2+!`). Then each guess digit crosses off the first equal digit in the copy. Every match counts, and W is matches minus B.
- The crossing-off is branchless: the copy's byte is ANDed with "not equal", so a match writes 0, and the same flag breaks the inner loop.
- The code is stored with a `"` after it, so `s@$` prints it as a string.

### Nim 3-5-7

```text
[Z{:}%{:}%&{|}-][X0:x!y!3 1(:h@+,:x@Zx!y^;1-:);]"NIM 3-5-7: heap 1-3, then how many. Last wins"$4_h!1(1283h@1+!7h@3+.1("/;"$1 1(:h@+,#32'1+:4<);"? "$0?:'3&:0=-h@+:,0?:'15&:0=--:0<0=&%.Xy@0=:(" you win"$0)\X3 1(:h@+,:x@Zx@0=+:t!>t@0<-:{(:t@%h@+.0)}\1-:);Xy@:0=(" I win"$0))0?)
```

Three heaps of 3, 5 and 7. Press a heap (1–3), then how many to take. Whoever takes the last stick wins. The computer plays perfectly. 3 XOR 5 XOR 7 = 1, so you, moving first, can win, but only if every move you make leaves the XOR of the heaps at 0. One slip and it never gives the game back. After a game, a key starts the next.

- `Z` is XOR, as (a|b) − (a&b): B8Script has no XOR command, and this one is exact because the bits of a&b are all in a|b, so the subtract never borrows. `X` works out the XOR and the sum of the heaps in one loop.
- **The whole strategy is one expression.** For each heap, the target size is `(heap XOR x) + (x = 0)`. When x isn't 0, that is the classic winning reply. When x is 0 (a lost position), the flag adds −1, so it takes one stick and plays on. A move is legal when the target is below the heap and not negative: `>t@0<-` is the flag heap > t minus the flag t < 0, as t is negative only for an empty heap, where heap > t holds too.
- **Small savings paid for the XOR word.** The heaps 3 and 5 go in as one cell, `1283h@1+!` (5 × 256 + 3); `:0<0=&` floors the heap at 0 by ANDing it with the flag "not negative"; and the main loop's `)` tests the sum itself.

### Duel

```text
[2"/|"$]17 0"/{/`/~O you, X me: , left . right"$0_g!1024 1(0 1_.1-:);[D:1&63*1+%2&1%-*][S{D+1023&:64/"/~"$}':g@+:,%1%.][ADj@+1023&g@+,]520i!0d!556j!2e!1(99 1(?%:44=%46=-d^;:)d@+i@%79S%i!p!e@A(1e^;0)e@A(2e^;0)j@e@88S%j!q!p@q@|0=)17 0"/~/}"$" WIN"p@(;" LOSE"0)q@p@&(;" DRAW"0)$
```

Tron for two: you are `O`, the computer is `X`, and you start facing each other. Last one moving wins. The line below the arena says who is who and which keys turn, and at the end it shows the result.

- The computer looks one cell ahead. If it is blocked, it turns right, and if that is blocked too, it turns the other way. It never drives into a wall it can see, so you win by boxing it in. Against random keys it won 144 games in 150.
- `S` moves either bike, draws it and marks the map, so the two players share every line of code but the steering.
- The first string clears the screen, hides the cursor and places the key line with one `$`: `/{` homes the cursor, then `/~` takes row 17. The result goes on the same line, with `/}` to wipe the rest of it.

### Kingdom

```text
[N0 1(0?:13=\:'48-%10*+1);][M:g@>(;g@0)]"KINGDOM: eat 20, plant 10 each"$0r!1(99p!4999g!1y!1("/;/y: pop /p grain /g feed? "$N:r^;M:g@%-g!20/;:p@2/;<:q!\p@-:0>(2/;0)p^10*M:999>(;999 0)r@25173*13849+:r!256/;3&1+:" yield "$1+#*g^;1y^11<)q@(;" Overthrown"$0)"/;score /p"$0?)
```

Hamurabi in a tweet. Each year, type how much grain to feed your people. Each person needs 20. Whatever is left is planted: each person can plant 10, on at most 999 acres, and each planted bushel returns 2–5. If fewer than half are fed, you are overthrown. Food beyond 20 a head draws newcomers: half the surplus in people. The score, on a line of its own at the end, is your population. Then a key starts the next game.

The tension: people are labour, but the land caps the harvest at 999 acres, so more than about 100 people only eat. Feeding exactly 20 a head survives all ten years with a big stockpile; feeding extra from the start gets you overthrown by year 5. The winning plan is to hoard, then feed a surplus late for a population boom.

- The land cap is also what keeps grain under 32767, where a cell would wrap.
- Your typed numbers are mixed into the random state, so the harvests depend on how you rule.

### Tic-tac-toe

```text
[V:w@&=|][Ww!0 7V56V448V73V146V292V273V84V][Tm@e@m!e!][N2v!0 511m@e@|-:(::~&:{-}:m@|:m!W:0=(;v@{TN;v@~T}v!0)%:m@%-m!%:v@<(v!%{%;}0)(;;0):v@1~>&);v@:2<&v!][D1:(:73&("/;"$0)::m@&0>33&%e@&0>42&+46+':+:512<);]0e!16m!4:(D1 0?48-:(%:+%1-:);2/;e@|e!Nm@|:m!W\1-:)D" draw"%(;" I win"0)$
```

The computer can't be beaten. It is `O` and opens in the centre. You are `X`: press 1–9 for the cells, row by row from the top left. The best you can do is draw. Playing all 201 legal games against it gives 194 losses and 7 draws, and `test_tweets.py --all` checks that again.

- **A full game-tree search** (negamax) in about 110 characters. `N` tries every empty cell, and only those: the free cells are a 9-bit mask, and `::~&` (f and −f) takes the lowest one each time round. A move that wins on the spot scores −1, the win test's flag; lower is better. Otherwise it scores the negation of the opponent's best reply, found by swapping the two players (`T`) and calling `N` again. It stops searching a position as soon as it finds a winning move (a score of −1), which makes it about four times faster. The first reply takes up to about 20 seconds on a 4 MHz Z80.
- **The board is two 9-bit numbers**, one per player. A win is any of 8 line masks fully set, and `V` tests one mask, so the table is just `0 7V56V448V…`.
- The search's best move comes back on the stack, and its score in `v`. `v` is saved and restored around each recursive call, since a variable is shared by every level.
- **Stack depth.** Each level of the search holds four return cells (the call, the loop, the not-a-win block and the saved `v`) and about three data cells, so the deepest search, seven levels, peaks at 30 return cells and 26 data cells. Looping over the free-cell mask, instead of testing each of the nine cells in a block of its own, saves a return cell per level (it was 38), and visits fewer cells, so it is about a third faster.
- **There is no code for a human win.** Against a perfect opponent it can't happen, so the game only checks its own lines. Opening in the centre also means a draw is simply "four rounds passed".
- A cell you take twice is yours twice. The game doesn't stop you, and it doesn't help you either.

### Blackjack

```text
[Rr@25173*13849+:r!256/;255&13/%;][CR:"A23456789TJQK"+,'1+:10>(;10 0)][HC%{:1=}|{+}][V{:12<}&10&+][S{:}%{:}%V][D999?;;0 0HH]1("/;BLACKJACK key"$32767?%;r!100b!1("/;$/b You "$D1(S:32'#21<:(;" h?"$0?104=0):(;H1~0))V:21>(;1~0)" Me "$D1(S17<:(;H1~0))V:32'#:21>(;0 0)-:0<%0>-10*b^0>)1)
```

You start with $100 and bet $10 a hand. Press h to hit, any other key to stand. The dealer draws to 17. Ties push, and the game runs until you're broke; then a key starts the next game. Each side's cards come after a pause of about a second (a key ends it early), so you can see how the other side's turn went.

- **A hand is two numbers on the stack:** the sum, counting aces as 1, and a flag for "has an ace". `H` deals a card into it. `V` turns it into the best total by adding 10 when there is an ace and the sum is under 12. That one rule is all the soft-hand logic.
- **Busts fold into one comparison.** A player bust becomes −1 and a dealer bust becomes 0, so the sign of player minus dealer is the result in every case, double busts included.

### Copter

```text
"COPTER: any key pushes left/;"$[S1(:1<\32'1-1);]0r!1(9p!56x!0v!0t!1(r@25173*13849+:r!:0<%256/;31&p@<%-p^;12t@50/;-:5<(;5 0)w!99 1(?%:r^;(4~v!0):);v@1+:3>(;3 0):v!x^4/;p@-:0>%w@<&0=\p@S"|"$x@4/;p@-1-S"H"$p@w@+x@4/;-1-S"|/;"$1t^;1)"CRASH! score /t/;"$1(99?;)0?)
```

The one-key game. A cave scrolls past, and gravity pulls your craft, `H`, to the right. Any key gives a push left. It has inertia, so you feather it rather than steer it. The cave narrows from 12 to 5 as you go. When you hit a wall it says CRASH! and gives the number of lines you flew. Once no key has come for 99 ms, a key starts the next game.

- Position and speed are in quarter-columns, so the motion is smooth at whole-character resolution. Gravity adds 1 a frame up to 3, and a push sets the speed to −4.
- It is Ski's renderer and wandering course, with physics instead of steering. A simple pilot that pushes when it is right of centre and drifting right survives about 175 lines.

### Breakout

```text
[Z:@~%!]0_g!736 1(0 1_.1-:);1("/{"$96 1(1-:32+:g@+1%.32/1+"/~#"$:);11:y!x!1d!1~e!0s!0p!1(200 1(?%107-::*1=&p@+:32767&29<(:p!0);19p@"/~ ==== "$:);y@x@x@1=x@32=|(dZ0)y@0=(eZ0)d@x^;e@y^32*x@+1-g@+:,(:0%.eZ1s^;0);x@p@-3+4/%1=y@19=&(:2&1-d!eZ0);y@x@21 0"/~/s/~o/~ "$y@20<)1(99?;)0?)
```

Three rows of 32 bricks; j and l move the paddle a column a key. Keep the ball in play. Where the ball meets the paddle steers it: the left half sends it left, the right half right. The score, below the paddle, is the number of bricks broken. Once no key has come for 99 ms after the ball is lost, a key starts the next game.

- **The ball erases what it breaks.** A brick the ball hits isn't drawn over: the ball moves into its cell and reverses, and next frame the ball's old cell is wiped, brick and all.
- **The paddle erases its own trail.** It is drawn with a blank on each side, as `" ==== "`, inside the frame's key loop, so each key's move of one column is drawn at once and the blanks wipe the trail however many keys come.
- One unsigned test, `32767&29<`, clamps both ends of the paddle's place, 0 to 28: a step left from 0 gives −1, which the mask turns into a large number.
- **The bounce is a remainder.** Over the bar, x − p + 3 is 4 to 7, so `4/` leaves 1 under the remainder, 0 to 3. The remainder AND 2, less 1, is the ball's way across: −1 on the left half, 1 on the right. The quotient, 1, is the flag for "over the bar".
- `Z` negates a variable in place: `dZ` and `eZ` are the bounces.
- **The ball, its wipe and the score are one string.** `y@x@` notes the ball's place before it moves; at the end of the frame `y@x@21 0"/~/s/~o/~ "$` draws the score at row 21, the ball at its new place and a blank at its old one. Each `/~` takes the pair pushed last.
- The frame is a steady 200 ms.

### Hangman

```text
7_b!1("/;HANGMAN key"$32767?%;12/%;5*"?02:4C>66;4B20?4AA>AB2A8?CH?8=60364C7A4034;4C438C>A468>=D<14A"+w!6 1(1-:b@+95%.:);34b@6+.0m!6u!1("/;"$b@$" /m//6 ?"$0?95&c!0f!6 1(1-:w@+,17+c@=(:b@+:,95=u^;c@%.1~f!0):);f@0=(1m^;0)u@0>m@6<&)"/;"$w@6 1(%:,17+'1+%1-:);;" won"u@(;" lost"0)$1)
```

Guess the word a letter at a time; six misses and you lose. Each line shows the word so far and the misses out of 6. Twelve six-letter words, all from the machine room; the key you press to start picks one. At the end the word is shown, and a key starts the next game.

- **The words are one string, chained.** Each word's last letter is the next one's first, so 12 words take 61 bytes and word n starts at byte 5n: `5*` finds it, as Wordy does with its 4.
- **The answers don't show.** Each letter is stored 17 below its capital, A to Z as `0` to `I`, so reading the program doesn't give the words away. `17+` adds it back as each letter is compared. `hangman.py --six` in `testing/` makes a string from your own words.
- The word as guessed so far is a 6-byte buffer of `_` with a `"` after it, so `b@$` prints it.
- A letter you already found counts as found again, at no cost. A wrong letter costs a miss every time, so don't repeat it.
- `95&` folds lower case to upper.
- `//6` in the status string prints `/6`: a slash before a digit would just print the digit.

### Maze

```text
"ijkl. Key, wait"$32767?%;r!0_g!19:(39:(35 1_.1-:);2573 2_!1-:);34 1_.[D3&"Q'Oy"+,80-]32:g@697+.g@78+:i!.170:(r@5*1+:r!4096/;D:i@+:w!+:t!g@-:41>%735<&t@,&:31>(t@i!0)35=:(32:w@.t@.0)+:)"/{"$g@$78i!1(i@41/"/~@"$0?D:i@+g@+,32=&i@41/"/~ "$i^697-%1+%)20 0"/~Out in "$#" keys"$
```

A new 19 × 9 maze every game. You are `@`, in the top right cell; get out through the gap at the bottom left. i, j, k and l move up, left, down and right. When you get out it says how many keys you pressed. The shortest way out is different in every maze, 81 steps on average, from 53 to 153 over all 65,536 seeds.

- **Random-walk generation (Aldous–Broder).** A walker starts in the top right cell and steps two places at a time in random directions. When it lands on a cell it has never been in, it opens the wall it crossed. It stops when all 171 cells have been visited. A wall is opened only into a new cell, so the maze is perfect, every cell reachable by exactly one path, and every perfect maze is as likely as any other: no bias, no open top row, no staircase. It is a loop, not a recursion, so it needs no stack. The cells left to visit are counted down on the stack, and the 0 left at the end is the key count.
- **The catch: it is slow.** The walk finds the last few cells by wandering through finished maze, about 2,300 steps on average and 4,500 at most. Making a maze takes about 10 seconds on a 4 MHz Z80 and about 30 at 1 MHz on a 6502 or 6809, up to twice that for the slowest seeds, so the title says to wait.
- **The generator has to reach every state.** A generator with short cycles would let some seeds walk round the same few cells for ever. `r@5*1+` (a multiplier one more than a multiple of 4, an odd increment) goes through all 65,536 states, as the Random kit's step does, in 6 fewer characters, and every seed finishes. `4096/;` takes bits 12 and 13 for the direction.
- **The maze is a string.** It is built in a buffer of 41-byte rows: 39 maze characters, then CR and LF, with a `"` after the last row. So `g@$` prints the whole maze, and the same buffer is the wall map for moving: a step is allowed only onto a space.
- **Two loops fill the buffer.** Each row is 39 `#` and then `2573 2_!`, which stores CR and LF as one cell (13 + 256 × 10, low byte first). Each loop's count is its own entry flag, `19:(`.
- **Edges cost one test.** A step off the left or right edge lands on an LF or a CR, which the walk treats as a wall. A step off the top or bottom would leave the buffer, so the walk takes the cell's byte only when the place is in rows 1 to 17.
- **One table for the walk and the keys.** `D` takes the low two bits of a number and indexes the string `"Q'Oy"`, whose characters minus 80 are +1, −41, −1 and +41. The walk feeds it random bits for a half step; the game feeds it the key, as l, i, j and k have the low bits 0 to 3. A blocked move becomes a step of 0 (`32=&`), so moving and not moving are the same code, and a key that bumps a wall is counted like any other.
- The walk works on addresses and the game on places in the buffer: the walk's stores need no `g@+`, and the place divided by 41 is the cursor's row and column.

### Reverse

```text
[M/%;][31r^;][Rr@25173*13849+:r!256/;255&%M][V:g@+1-b!2/;g@a!1(a@,{b@,:a@.}b@.;1a^;1~b^;1-:);]0r!9_g!1("/;REVERSE 2-9. Key"$0?;0i!1(i@:g@+%1+%.1i^;i@9<)20 1(8R2+V1-:);g@@513=(2V0)0m!1("/;Moves "$m@#32'1 0i!1(g@i@+,:48+'i@1+=&1i^;i@9<)\0?50-7&2+V1m^;1)" YOU WIN! Moves "$m@#1)
```

Press any key to start; its timing seeds the shuffle. Each turn shows the move count and digits 1–9. Press 2–9 to reverse that many digits from the left; any other key acts as a harmless length from 2 to 9. The game ends when the digits are in order; then the title comes back, and a key starts the next game.

- The nine bytes on the heap start as 1–9. Twenty random reversals shuffle them, using the same `V` routine as the player's move. Twenty, not fewer, because n random flips can never leave the digits more than n flips from sorted: with 20, the hardest starts (9 or 10 flips) come up, and starts one or two moves from solved are rare.
- **It cannot start solved.** A solved list begins with bytes 1 and 2, which read as the little-endian cell 513. If that first cell matches, the game reverses those two.
- The list is checked while it is printed: each byte must equal its position plus 1. The count is incremented after each move.
- The idle event, `[31r^;]`, counts in r while `0?` waits for the start key, so its timing seeds the random generator; `R` draws from the high byte of its LCG state. `8R` gives a value from 0 to 7, so adding 2 makes each shuffle reversal 2–9.

### Hopper

```text
[R:(%::0<-+%1-:);][2"/|"$]"/{/`HOPPER ijkl"$32767?*0 2_:2-g!!5:(%75*74+:::+&2_!%1-:)&2_!7y!8x!0:t!1(:4+320%/;1(?%::106=%108=-x^15&x!:105=%107=-y^:8=y^;1=:6&y^;%{-}:);7:(:0"/~"$:::1&14*1+%1t^%/%;0=&%:+g@+:{@%R:}!16:(%:0<29&32+':+%1-:);;1-:);y@x@"/~@"$y@:+g@+@x@R1~>)8 0"/~score "$#
```

Get the `@` across five lanes of traffic, from the bottom row to the top: i up, j left, k down, l right. The sides wrap. Each crossing scores 1, puts you back on the bottom row in the same column, and speeds the traffic up. A car on your cell ends the game, and the score is printed below the road. The title stays above the road; the key you press to start seeds the traffic.

- **A lane is one cell.** A set bit is a car, and bit 15 is drawn at the left. The seven rows, from the goal to the start, are seven cells in the heap; the goal and start rows hold 0, so the same code draws them and moves them, and they stay empty.
- **The traffic moves by rotating.** `R` rotates a cell left n times with `::0<-+` (see [Rotate a cell](#the-tricks-that-make-them-fit)). Even rows rotate 1 left, odd rows 15 left, which is 1 right, so the traffic runs both ways and every row is drawn the same way. Mirroring the odd rows, so that only left rotates are needed, would take a second drawing loop and a second collision test, which cost more than R.
- **The collision is the same rotate.** Rotating the frog's lane left by its column puts its cell in the sign bit, so `R1~>` is "still alive", and the main loop's flag.
- **Each row moves at its own speed.** Row c moves on frames where the counter t is a multiple of c, and t goes up 7 a frame, one per row drawn: rows 2 to 6 move every 2 to 6 frames, fastest at the top. Each frame is `320 / (score + 4)` ms, 80 at the start, so every crossing speeds the traffic up, and the wait never reaches 0.
- **One pass per row.** The loop over the rows rotates each lane, stores it, keeps a copy and draws it at once, 16 cells, the top bit each time: cheaper than one loop to move and another to draw.
- **The lanes come from the seed on the stack.** The start key times the milliseconds left when it came, `32767?*`, is stepped with `75*74+` and never stored, and each lane is v AND 2v, so cars come in runs, about four to a lane. Bit 0 of 2v is always clear, so bit 0 of every lane is too: every lane starts with a gap.
- **Crossing is one flag.** `1=:6&y^;` is true on the goal row: ANDed with 6 it adds 6 to y, back to the start, and taken from the score under the time left, `%{-}`, it adds 1. It runs after every key, so a frame with two keys in it can't step past the goal row. A step down off the bottom row is taken back the same way, `:8=y^;`.
- Moving right off the edge comes back on the left, as the traffic does, with `15&`.
- A bot that looks two frames ahead crosses about every 15 frames at the start. A person has the frame time to react, and that shrinks with every crossing.

### Invaders

```text
[R:(%::0<-+%1-:);][De!0"/~/}/;/}"$1(:0<e@&32+'32':+:);]"/{"$0_g!19::(:15>255&2_!1-:):f!b!1:::y!z!m!c!1(1z^=:b@m@&&\(y@z!o@:~&b!0)b@z@10D19y@-4R:(?%::108=%106=-15&m@%Rm!32=(m@f!0):)o!4:(1-::+g@+:{@:f@&:~f^;-c@R:}!:o@|o!%:{y@+55D}:)f!o@c@R0<(1y^;16c@-c!0)19:m@%33D:y@-:+g@+@0=o@&);
```

Shoot all 32 invaders before they land, and dodge their bombs. j and l move your ship (`A`), space fires; the ship wraps at the sides. The laser is instant and takes the lowest invader in the ship's column. The formation of four rows of eight marches sideways, steps down a line at each edge and speeds up as it comes down. One bomb at a time, `*`, drops from the rightmost column that still has an invader, a line a frame. The game ends when you shoot the last invader, when a row that still has an invader reaches your line, or when a bomb reaches your ship. The bombs took the room of the title, the count of invaders left and the cursor hiding, so the board is the only display.

- **A row is one cell.** A set bit is an invader, bit 15 drawn at the left, as Hopper's lanes are. The march is the same rotate, `R`: c is 1 to go left and 15 to go right, and turning is `16c@-c!`.
- **The edge test is one rotate.** Every row is ORed into o as it is drawn. If o rotated once more would put a bit in bit 15, the formation is at an edge, so it steps down and turns.
- **The ship is a bit too.** m holds one set bit, moved with `R` by the key: `::108=%106=-15&` is 1 for j, 15 for l, and 0 for any other key. Space sets f to m, the shot's column.
- **The lowest hit is an AND.** The rows are worked from the bottom up. h, the row AND f, is the invader hit; it is taken from f, so the rows above see no shot, and from the row.
- **The bomb's column is another AND.** o, every row ORed, holds the columns that still have an invader, and `o@:~&` (o AND −o) keeps its lowest set bit: the rightmost one. A bomb is one bit, b, and the line above it, z. It hits when it reaches the ship's line and its bit is the ship's.
- **Rows past the formation are 0.** The formation sits in 4 cells followed by 15 empty ones. The cell 19 − y on from the top row is the row on the ship's line, or an empty one, so `:y@-:+g@+@0=` tests for the landing with no bounds check.
- **The speed is the height.** Each frame is a steady 16 ms for each line between the formation and the ship: `19y@-4R` rotates the gap left 4 times, ×16, so a frame is 288 ms at the start and gets shorter each time the formation steps down. Space anywhere in a frame sets f; the frame loop's last 0 clears o.
- **One number stays on the stack.** The ship's line, 19, is left by the ship's drawing; the end-of-frame test reads it, and the next frame's bomb compares it with z. Every line is kept as the line above it, the form `D` takes.
- One drawing word, `D`, clears a line and the next and draws a cell's bits with a character: the rows with `W` (55, less 32), the ship with `A` (33), the bomb with `*` (10).

### Chomp

```text
[Dx@8/%8/%8/%][AD0 3k!1(8*%:c@>k@r@<0=&(;c@0)+1~k^1+):y!x@-][E0z!0 1(:7/c!r!Ay@h@+,*(y@z!0)1+:28<z@0=&);z@]"wait"$4096_h!0h@.0x!1(1x^D{:}<%{%:}<%{|%}<|0=(E0=h@x@+.0)4095<)1("/{"$x@1("/;"$8/:(35'1-:);:);1 0"/~P"$1(0?49-r!0?49-7&c!A0=)y@:x!0=\E:x!:0=(" I lose"$0))(" You lose"$0)
```

A bar of chocolate, 4 rows of 7, with poison in the top left square (`P`). You take turns biting: type a row digit, 1–4, then a column digit, 1–7. That square goes, with every square right of it and below it. Whoever eats the poison loses. You go first, and the computer never makes a mistake: when it has no winning bite it eats the poison and says `I lose`. At the start it works out every position, about 730,000 steps, so it says `wait`.

- **A position is a number.** The 4 row lengths are 4 octal digits, row 1 the low one, so a position is a code from 0 to 4095 and the whole bar is 7777 octal, 4095. Only staircases (no row longer than the one above) can happen; there are 330.
- **The table is worked out from the bottom.** A bite always lowers the code, so going up from 1, every position a bite can reach is already in the table. A byte per code says the player to move loses. Code 0, the empty board, is a win: the other player ate the poison.
- **E finds a winning bite, and builds the table.** It tries the 28 bites until one takes something and leaves a losing position. The same word fills the table (a position is losing when E finds nothing) and plays the game.
- **A multiplies its way to a test.** A returns y − x, nonzero when the bite took something; times the table's byte for y (0 or 255), it is nonzero only when both are. 255 is odd, so the product can't wrap to 0.
- **The staircase test is three compares.** D pushes the four digits; `{:}<%{%:}<%{|%}<|` ORs the three tests, keeping a digit each time on the return stack.
- **The table loop's counter is its test.** `1x^` steps x and leaves it on the stack, so `4095<)` ends the loop with x on the whole bar, where the game starts.
- **The bar is drawn from the code.** Each `8/` leaves the next row's length, and `35'` prints a `#` for each square.
- **A bite that takes nothing is asked again.** The read loop runs until A is nonzero, so a key like column 8, or a square already eaten, just waits for the next pair. `7&` keeps the column in 0–7.

### Wordy

```text
[Pj@s@+][Sj@w@+,49+]"278;3A4BB2AD1;>F=4AE4@D0;D2:H>D=6A>E4G8BCA0B70E4=4E4A8E4A038>D67C"l!10_s!1("/;WORDY"$32767?%;16/%;4*l@+w!6t!1("/;"$0c!0j!1(0?32|:'P5+.S:P.P5+,=(0P.0)1j^5<)32'0j!1(P5+,:S=(32-1c^;0)(46%0k!1(:k@s@+,=(%;:0k@s@+.5k!0)1k^5<);0)'1j^5<)c@5<1~t^&)32'0j!1(S'1j^5<)1)
```

Guess the hidden 5-letter word in six tries. Press a key to start (its timing picks the word), then type five letters for a guess: no Enter, no rubout. Each guess is followed by its marks: a capital letter is in the right place, a small letter is in the word somewhere else, and `.` is not in it. A repeated letter is marked as often as the word holds it, right places first. At the end the word is shown, and a key starts the next game; the last one stays on the screen above it. Any five letters count as a guess.

- **The words are one string, chained.** Each word's last letter is the next one's first, so 16 words take 65 bytes and word n starts at byte 4n: `4*l@+` finds it.
- **The answers don't show.** Each letter is stored 49 below its code, a to z as `0` to `I`, so reading the program doesn't give the words away. `S` adds the 49 back.
- **Two passes, as the rules need.** A copy of the word goes in a 10-byte buffer beside the guess. The first pass crosses out each letter the guess has in its place; the second marks the rest, searching the copy and crossing out each letter that gives a mark, so a letter is never marked twice.
- **The mark is the letter.** A right letter is printed with `32-`, upper case; a present one is printed as it was typed, lower case; an absent one becomes `46`, a dot. Typed keys are made lower case with `32|`.
- **The tries count down by flag.** `c@5<1~t^&` adds −1 to t and ANDs the flag: the loop goes on while a letter was wrong and tries are left.

For a new set of words, themed or mixed, see [WORDY's word lists](wordy-lists.md): ready-made lists and how to put one in the program.

[↑ Back to top](#tweet-games)

## More ideas

Games that would suit a tweet and aren't here yet:

- **Minesweeper at 280,** with the flood fill that opens blank areas. The full-size game is `MINES.B8S`.
- **Bagels (Fermi/Pico).** Guess a 3-digit code and learn how many digits are in the right place. Simon's replay trick stores the code for free.
- **2048, Battleship, Sokoban.** Probably over 280 each, but untried.

[↑ Back to top](#tweet-games)
