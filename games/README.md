# B8Script games

Fifty games for B8Script: twenty-five full-size ones, and twenty-five tiny ones that each fit in a tweet. Programs that aren't games, such as Tiny BASIC, a memory monitor and benchmarks, are in [`programs/`](../programs/).

## Running a game

Every `.B8S` file is a complete program. Run it with any B8Script runner:

| On | Command |
|---|---|
| Windows (command shell) | `B8S BREAKOUT.B8S` (`B8S.EXE` from `win32/base/`) |
| CP/M, Z80 | `B8S BREAKOUT.B8S` (`B8S.COM` from `z80/base/`) |
| CP/M, 8080 | `B8S BREAKOUT.B8S` (`B8S.COM` from `8080/base/`) |
| A web browser, on a computer or a phone | Open [`web/b8script.html`](../web/b8script.html) and pick the game from its menu |

The interpreters are in [`B8Script-interpreters/`](../B8Script-interpreters/), and its README covers every build, including the 6502 and 6809 ROMs.

- **The screen.** Most games draw on a screen of 80 × 24, with the console escapes of `$` (`/{` clears it, `/~` places the cursor). The CP/M and Windows builds send them as ANSI (VT100) sequences: on CP/M use an ANSI terminal or emulator, and the Windows builds switch the console into ANSI mode themselves. A generic ROM built with `ANSI = 0` draws through the machine's own screen routines instead.
- **Ctrl-C** stops any game.
- **Random numbers** come from how long you take to press a key. That's why many games say "Key" or "Press a key to start": your timing picks the game.
- **`.TXT` files.** Each game, the tiny ones too, also has a `NAME.TXT` with comments that explain how it works. It runs the same as the `.B8S`; the `.B8S` is just that file with the comments and spaces stripped out. In the web player, **Source** shows it.

## Full-size games

| File | Game | How to play |
|---|---|---|
| `BATTLE.B8S` | **Battleship** against the computer: five ships each on a 10 × 10 sea. [How it works](../docs/programs/BATTLE.md). | Place ships with w a s d, t to turn, space to set, r for random. Fire with w a s d and space, or type a cell such as `c5`. q gives up. |
| `BREAKOUT.B8S` | **Breakout**: knock out the wall with the ball. Three balls; where the ball hits the paddle sets its angle. | `,` and `.` move the paddle, space serves, q quits. |
| `CHESS.B8S` | **Chess** against the machine, with the full rules: castling, en passant, promotion (always to a queen), check, mate and stalemate. Level 1 to 3 is how many moves it looks ahead, then captures; a move takes seconds at level 1 and minutes at level 3 on a 4 MHz Z80. It thinks while you choose your move, up to two moves deeper than its level: a line under the board shows how deep it has got, and if you play the move it expected, it answers at once. [How it works](../docs/programs/CHESS.md). | Choose White or Black and the level, then type a move as its two squares (`e2e4`) and Return; Backspace corrects; castle by moving the king two squares. q gives up. |
| `CONNECT4.B8S` | **Connect Four**: you are X and move first. The machine takes a win when it sees one and blocks yours. | 1–7 drops a piece into that column. y plays again. |
| `DUNGEON.B8S` | **Dungeon**, a small roguelike: find the stairs `>` and go deeper. Gold `$`, potions `!`, a sword and armour `]`. | w a s d move; walk into a monster to fight it. p drinks a potion, q quits. y plays again. |
| `FIFTEEN.B8S` | **The 15-puzzle** (and the 8-puzzle on 3 × 3): slide the tiles back into order. Every puzzle can be solved. | w a s d slide a tile into the gap; the key is the way the tile moves. q gives up. |
| `G2048.B8S` | **2048**: slide the tiles, and equal tiles merge. Make 2048, then keep going if you like. | w a s d slide, q quits. |
| `GREED.B8S` | **Greed**: move across a field of digits. Each move eats as many cells as the digit you step on. | 3 or 7 picks a field 30 or 70 wide at the start (30 fits a 32-column screen). q w e / a d / z x c move in eight directions, h shows the legal ones, Q quits. |
| `HANGMAN.B8S` | **Hangman**: guess the word a letter at a time; six misses and you hang. A hundred 7-letter words, hidden in the program text so reading it doesn't spoil them; a dozen more lists are in [`docs/hangman-lists.md`](../docs/hangman-lists.md). | a–z guess; y or n at the end. |
| `IDOL.B8S` | **Idol: Space Trader**: trade among 64 star systems, fight or flee, take contracts, upgrade your ship, and find the six parts of an ancient idol. Games can be saved as a code. [How it works](../docs/programs/IDOL.md). | Docked: c chart, m market, y shipyard, k contract, l pay the loan, f refuel, r repair, t trade for an idol part, v save code, ? help, q quit. In lists: w s move, Return jumps, b buys, x sells. y plays again. |
| `INVADERS.B8S` | **Invaders**: five rows of eleven march across and down, faster as they thin out, and drop bombs. Shields wear away from shots and bombs; a saucer crosses the top now and then. Three lives; a new wave starts lower. [How it works](../docs/programs/INVADERS.md). | 1 (slow) to 5 (fast) picks the speed at the start, and 3 or 6 a field 32 or 64 columns wide. `,` and `.` move, space fires (one shot at a time). After the game, any key plays again. |
| `KLONDIKE.B8S` | **Klondike** solitaire: build the four foundations up by suit, ace to king. Draw one or three. | d draws. A move is a source (w the waste, or 1–7 a pile) and then a destination (1–7 a pile, or f the foundation). h shows the keys, q quits. |
| `LIFE.B8S` | **Conway's Life** on a 32 × 16 grid. A demo, not a game. | Any key stops it. |
| `LIGHTS.B8S` | **Lights Out**: pressing a light switches it and its neighbours; put them all out. Levels grow harder. | w a s d move, space presses, n gives a new puzzle, q quits. |
| `MASTER.B8S` | **Mastermind**: break a code of four digits 1–6 in ten tries. | Type four digits per guess; y or n at the end. |
| `MAZE3D.B8S` | **Maze 3D**: find your way out of a maze, seen in first person, in wireframe. A new maze every game, with a few loops, so keeping a hand on one wall need not get you out. [How it works](../docs/programs/MAZE3D.md). | 1 (small) to 5 (large) picks the size at the start. i steps forward, k steps back, j turns left, l turns right, q quits. |
| `MERCHANT.B8S` | **Merchant**: buy low, sail, sell high, among five ports from Lisbon to Smyrna in 40 days. Food, spices and luxuries; watch for pirates. | b buy, s sell, f stores, t travel, q quit. y plays again. |
| `MINES.B8S` | **Minesweeper**: 15 × 16 cells, 38 mines. The first cell you open is always safe. | w a s d move, space opens, f flags, q quits. |
| `NIBBLE.B8S` | **Nibble**, a maze chase: eat every dot while four ghosts hunt you. A pill turns them blue for a while, and then you can eat them. Three lives, and one more at 10,000. [How it works](../docs/programs/NIBBLE.md). | 1 (slow) to 5 (fast) picks the speed at the start, and 1 or 2 the columns a cell takes (1 fits a 32-column screen). i j k l move (a turn can be pressed early and is taken when the way opens), q quits. |
| `QUBIC.B8S` | **Qubic**: four in a row on a 4 × 4 × 4 cube, against a machine that blocks, forks and scores lines. | Type layer, row and column (1–4 each), then Return. |
| `REVERSI.B8S` | **Reversi** (Othello) on 8 × 8, against the computer, which thinks while you choose your move: the longer you think, the deeper it looks (up to five moves), and a line under the board shows how deep it has got. [How it works](../docs/programs/REVERSI.md). | w a s d and space, or type a cell such as `d3`. m marks your legal moves, q resigns. |
| `ROBOTS.B8S` | **Robots**: the robots step towards you each turn. Make them crash into each other. | q w e / a d / z x c move, s stays, space waits, t teleports, Q quits. |
| `SUPERTRK.B8S` | **Super Star Trek**: 8 × 8 quadrants; destroy every Klingon before the stardates run out. [How it works](../docs/programs/SUPERTRK.md). | m move, j warp, l long-range scan, g map, p phasers, t torpedo, z shields, h help, q quit. y plays again. |
| `TETRIS.B8S` | **Tetris**: a well 10 wide and 20 deep, level and lines on the top line, the keys under the well. Every 10 lines a level, and the pieces fall faster. | a d move, w rotates, s moves down, space drops, q quits. |
| `WUMPUS.B8S` | **Hunt the Wumpus**, after the 1973 original: 20 rooms on a dodecahedron. | m moves, s shoots, then type room numbers and press Return. |

## Tiny games

Twenty-five games, each one complete in a tweet. [`docs/tweets.md`](../docs/tweets.md) shows the code of each and explains how it fits. Four of them share a name with a full-size game, so their file names carry their size instead: `LIGHTS14.B8S`, `BRKOUT28.B8S`, `MASTER28.B8S` and `HANGMN28.B8S`. After a game, a key starts the next one in all of them but Ski, Lights Out, Snake, Duel, Tic-tac-toe, Maze, Hopper and Chomp, which have no room for it.

### `tweet140/`: 140 characters, the classic tweet

| File | Game | How to play |
|---|---|---|
| `HILO.B8S` | **Hi-Lo**: guess a number from 0 to 127 in seven tries. Each guess gets `<` (too low), `>` (too high) or `=`. A perfect binary search always wins. | Press a key, then type guesses and press Return. |
| `HURKLE.B8S` | **Hurkle**: find it on a 10 × 10 grid in five guesses. Each miss points toward it; after the fifth, it shows where the Hurkle was. | Press a key, then type each guess as two digits, column then row (x, y), with no Return: `00` is the top left corner and `99` the bottom right, so `90` is the top right. |
| `LANDER.B8S` | **Lunar Lander**, turn by turn, with tight fuel. Touch down slower than 5. | 0–9 burns that much fuel each turn. |
| `NIM.B8S` | **Nim**: take 1–3 sticks, and whoever takes the last loses. The computer plays perfectly. | Press a key, then 1–3 each turn. |
| `REFLEX.B8S` | **Reflex**: five rounds; hit a key the moment it says GO. Lowest total wins, and pressing early costs 999. | Press a key to start, then any key at GO. |
| `SKI.B8S` | **Ski**: a slalom course scrolls past; stay between the poles. The score is the number of lines you last. | `,` left, `.` right. |
| `RPS.B8S` | **Rock Paper Scissors** against an AI that learns your habits. First to +5 or −5. | 1 rock, 2 paper, 3 scissors. |
| `SIMON.B8S` | **Simon**: repeat a growing string of digits after it vanishes. It all stays on one line. | Press a key, then type the digits. |
| `PIG.B8S` | **Pig**, the dice game: reach 100 in as few turns as you can. A 1 loses the turn's points. | Any key rolls, h banks the points. |
| `LIGHTS14.B8S` | **Lights Out**, the classic 5 × 5 puzzle. The board is stirred until you press a key, so each game starts differently, and every start can be won. Upper case is on, lower case is off. | Any key starts; then a–y press that cell. |

### `tweet280/`: 280 characters, a tweet since 2017

| File | Game | How to play |
|---|---|---|
| `SNAKE.B8S` | **Snake**: eat the `*` and grow, and don't bite yourself. The edges wrap round. | `,` turns left, `.` turns right. |
| `MASTER28.B8S` | **Mastermind**, full black and white pegs: four digits 1–6, ten tries. | Press a key, then type four digits and press Return. |
| `NIM357.B8S` | **Nim 3-5-7**: three heaps, and whoever takes the last stick wins. The computer plays perfectly; you can win only with perfect play from the first move. | A heap (1–3), then how many to take. |
| `DUEL.B8S` | **Duel**: light cycles against the computer. Last one moving wins. | `,` turns left, `.` turns right. |
| `KINGDOM.B8S` | **Kingdom** (Hamurabi): rule for ten years. Each person eats 20 bushels and can plant 10, on at most 999 acres. Feed fewer than half and you are overthrown. | Type how much grain to feed each year, then Return. |
| `TICTAC.B8S` | **Tic-tac-toe** against an unbeatable opponent. A draw is the best you can do. | 1–9, row by row from the top left. |
| `BLACKJCK.B8S` | **Blackjack**: $100, betting $10 a hand. The dealer draws to 17. | Press a key, then h to hit, any other key to stand. |
| `COPTER.B8S` | **Copter**: fly down a narrowing cave. Gravity pulls you right; you have inertia. | Any key pushes left. |
| `BRKOUT28.B8S` | **Breakout**: 192 bricks, six rows of 32; keep the ball in play. The half of the paddle that the ball meets sends it that way, and its ends send it out steeper. The score is the bricks broken. | `,` left, `.` right. |
| `HANGMN28.B8S` | **Hangman**: twelve six-letter computer words, hidden in the program text, six misses allowed. | Press a key, then guess letters. |
| `MAZE.B8S` | **Maze**: a new maze every game, made by a random walk. Start in the top right cell and get out through the gap at the bottom left. Making the maze takes a while on an 8-bit machine. | Press a key and wait, then i up, j left, k down, l right. |
| `REVERSE.B8S` | **Reverse**: put 1–9 in order by reversing prefixes. It never starts solved, and the move count is shown. | Any key starts; then 2–9 reverses that many digits. |
| `HOPPER.B8S` | **Hopper**: get across five lanes of traffic, from the bottom row to the top. Each crossing scores 1 and speeds the traffic up; a car on you ends the game. The sides wrap. | Press a key, then i up, j left, k down, l right. |
| `CHOMP.B8S` | **Chomp**: bite a 4 × 7 bar of chocolate, and whoever eats the poisoned square loses. The computer plays perfectly; it says wait while it works out every position. | A row (1–4), then a column (1–7). |
| `WORDY.B8S` | **Wordy**: guess the 5-letter word in six tries. A capital is right, a small letter is in the word elsewhere, a dot is not in it. For new words, themed or mixed, paste in a list from [`docs/wordy-lists.md`](../docs/wordy-lists.md). | Press a key, then type five letters per guess. |

### Speed of the real-time tiny games

Ski, Snake, Duel and Copter move one step per frame of 99 ms (`99 1(` in their code), so about ten steps a second. Breakout's frame is 200 ms, five steps a second, which keeps it playable but still a challenge. Hopper's frame is 256 / (score + 4) ms, 64 at the start and shorter after every crossing, and each lane moves once every 2 to 6 frames. To change the speed, change that number: bigger is slower. Up to 99 it costs nothing; a three-digit frame costs one character, which may not fit the limit. Every frame is steady: a key acts at once, and the frame then waits out the time it had left, so pressing keys doesn't speed a game up.

## Two games to read

Two games, once the spec's examples, that are short enough to read in one sitting. Comments are strings dropped with `;`, so they cost time only where they run: keep them outside loops and words.

**Conway's Life** is [`LIFE.TXT`](LIFE.TXT), above with the full-size games. Each grid has a border of dead cells, so the eight neighbours are at fixed offsets and need no edge tests. About 3.6 seconds per generation on a 4 MHz Z80. Any key stops it.

**Star Trek.** A short version of the classic: one quadrant of 8 × 8 sectors, Klingons to destroy, a starbase to dock at. Save it as a `.B8S` file to play it. [`SUPERTRK.B8S`](SUPERTRK.B8S) is the full game.

```text
"STAR TREK for B8Script. One quadrant, 8 x 8 sectors.";
"Grid cells: 0 empty, 1 star, 2 Klingon, 3 starbase, 4 Enterprise.";

"Variables";
"  g  address of the 64-byte grid (row-major, cell = y*8+x)";
"  x y  Enterprise position, 0-7";
"  e  energy; the ship is lost when it drops below 1";
"  t  photon torpedoes left";
"  k  Klingons left";
"  d  stardates left";
"  q  quit flag; the main loop ends when it is nonzero";
"  m  command key typed this turn";
"  r  random number state";
"  u o  direction step in x and y (-1, 0 or 1), set by D";
"  a b  target sector x and y, used by P, V, I and T";
"  c  contents of the target sector";
"  f  torpedo is still inside the quadrant (flag)";
"  v  value P places in the grid";
"  i j  loop counters: cell index, or column and row in S";

"Routines";

"M: n d -- n mod d";
[M/%;]

"R: n -- random 0..n-1, from a linear congruential generator in r";
[R r@25173*13849+:r! 256/;255& %M]

"[3: the idle event, stirring r while 0? waits for a key";
[3 1r^;]

"L: new line";
[L"/;"$]

"B: absolute value";
[B:0<(~0)]

"C: x y -- address of that grid cell";
[C8*+g@+]

"P: v -- put v in a random empty cell";
[P v! 1( 8R 8R C a! a@, ) v@a@.]

"D: key -- set direction u,o from n s e w";
[D 0u!0o!
   :110=( 1~o! 0)
   :115=(  1o! 0)
   :101=(  1u! 0)
    119=( 1~u! 0)]

"I: -- flag, is a,b inside the quadrant";
[I a@8<a@1~>& b@8<& b@1~>&]

"S: short-range scan";
[S L 0j! 1( 0i! 1( 32' i@j@C, ".*KBE"+,' 1i^ 8<) L 1j^ 8<)]

"V: move one sector in direction u,o";
[V x@u@+a! y@o@+b!
   I0=:( "Can't leave the quadrant."$ L 0)\
   a@b@C,c!
   c@3=:( 3000e! 5t! "Docked: energy and torpedoes restored."$ L 0)\
   c@:( "Blocked."$ L 0)\
   0x@y@C. a@x! b@y! 4x@y@C. 10~e^;]

"H: phasers. Each Klingon is hit if a roll of 0-11 beats its distance";
[H 150~e^; "Phasers fire!"$ L
   0i! 1( g@i@+,2=(
            i@8M x@-B i@8/; y@-B+ 12R%>(
              "Klingon destroyed!"$ L 0g@i@+. 1~k^; 0)
          0)
   1i^ 64<)]

"T: photon torpedo, flies in a straight line until it hits something";
[T t@1<:( "No torpedoes left."$ L 0)\ 1~t^;
   "Direction (n//s//e//w)? "$ 0?:' L D x@a! y@b!
   1( u@a^; o@b^; 0c! I f!
      f@( a@b@C,c! 0)
      f@0=( "Torpedo missed."$ L 0)
      c@2=( "Klingon destroyed!"$ L 0a@b@C. 1~k^; 0)
      c@1=( "A star absorbs the torpedo."$ L 0)
      c@3=( "You hit the starbase!"$ L 0)
   f@c@0=&)]

"F: every Klingon fires at the Enterprise";
[F 0i! 1( g@i@+,2=(
            100R20+ "Klingon fires: "$ :# " units."$ L e@%-e!
          0)
   1i^ 64<)]

"Main program";

"Clear the random state and the quit flag";
0r! 0q!

"Print the instructions; the key wait seeds the random state";
"STAR TREK/;/;Destroy the Klingons before your energy or stardates run out./;Dock at a starbase (B) to refuel. Press any key to begin./;"$ 0?;

"Allocate the grid and clear it";
64_g! 0i! 1( 0g@i@+. 1i^ 64<)

"Place the Enterprise at a random sector";
8R x! 8R y! 4x@y@C.

"Place 3 Klingons, 8 stars and a starbase in empty sectors";
3k! 3 1( 2P 1-: );
8 1( 1P 1-: );
3P

"Starting energy, torpedoes and stardates";
3000e! 5t! 25d!

"Each turn: scan, show status, read a command and run it,";
"let the Klingons fire, use up a stardate, then check for the end";
1( S
   "Energy /e  Torpedoes /t  Klingons /k  Stardates /d"$ L
   "Command: n s e w move, p phasers, t torpedo, q quit? "$ 0?:' L m!
   m@112=( H 0)
   m@116=( T 0)
   m@113=( 1q! 0)
   m@110= m@115=| m@101=| m@119=|( m@D V 0)
   k@( F 0)
   1~d^;
   k@0=( L "All Klingons destroyed. The Federation is saved!"$ L 1q! 0)
   e@1<( L "The Enterprise has been destroyed."$ L 1q! 0)
   d@1<( L "Out of time. The Klingons have won."$ L 1q! 0)
q@0=)
```
