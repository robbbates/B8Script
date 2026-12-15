# Stage: Space Invaders, Nine Men's Morris and Chomp in a tweet, then a word game

Read `CLAUDE.md` first, then `docs/new-program.md`: its whole checklist applies to every game here. Everything goes
on one branch and into one pull request into `main`. That way the shared files (the READMEs, `docs/tweets.md`,
`test_tweets.py`, `web/build.py`) are edited in one place.

Build the games in this order: **INVADERS, MORRIS, CHOMP**, then **the word game** last, if it works out.

## Before writing code

Post all four designs to Robb in **one message**, each one short: the data layout, the words, the keys, the screen,
an estimate of its size, and any rule it has to drop to fit. Put the open questions below in that same message,
each with its options and a line starting "Recommendation:". Then wait for his OK. After that, build all four
without stopping, unless something comes up that changes a design he approved.

## The games

### INVADERS (`games/tweet280/`, at most 280 characters)

Space Invaders. Copilot tried one in PR 104. That PR was closed and nothing from it is kept. Look at it only to see
what not to do: shooting any invader won the game, and there were only three invaders. This one should feel like
the real game:

- **A formation of many invaders.** A row (or two) can be the bits of a cell, the way HOPPER keeps its lanes (see
  "Hopper" in `docs/tweets.md`). A shot clears only the invader in its column, and the game is won when every one
  is gone.
- **The march.** The formation moves sideways and steps down a row at each edge. The player loses when it reaches
  the ship's row. If it fits, the march speeds up as invaders are lost.
- **Invaders shoot back** if there is room. Otherwise, reaching the ship's row is the only way to lose.
- **Keys:** j and l move the ship, space fires, as in Ski and Breakout. The key pressed at the start seeds the
  random numbers (the Random kit).
- The shot can be instant (a laser) or travel up the screen. Choose by what fits, and say which you chose.

### MORRIS (`games/tweet280/`, at most 280 characters)

Nine Men's Morris: 24 points and 9 men a side. First the men are placed. Then they move along the lines to a
neighbouring point. Three in a line is a mill, and a mill removes one of the other side's men. A side loses when it
is down to 2 men, or when it can't move. With 3 men left, a side may fly to any empty point.

- **Two players at one keyboard is fine.** A computer opponent only if it fits.
- **The points are the letters a to x.** That is exactly 24. Draw the board with the letters on it, so the board
  shows the keys to press.
- **No table if possible.** Number each point by ring r (0 to 2) and position p (0 to 7, clockwise, corners even).
  Then the mills are each ring's four sides (p even, p+1, p+2 mod 8: 12 mills) plus the four cross lines (odd p,
  all three rings: 4 mills). The neighbours are p±1 mod 8 on the same ring, and r±1 at an odd p. All of that is
  arithmetic, not a string of 48 letters. Choose the letter order so the arithmetic comes out short.
- **If the full rules don't fit in 280,** the design message says what would have to go (flying, the rule that men
  in a mill can't be taken while others can, the no-move loss) and the size each choice saves. Robb picks.

### CHOMP (`games/tweet140/` if it fits in 140, else `games/tweet280/`)

Chomp, also called Poison. A bar of cookies with the top-left one poisoned. A move picks a cookie and eats it along
with every cookie to its right and below it. Whoever has to eat the poison loses. The player plays the computer.

- **A board of about 4 × 7.** The board is always a staircase, so it is just the length of each row, never
  increasing down the rows. A 4 × 7 board has only 330 positions.
- **A perfect computer is within reach.** Solve every position at the start (a win/loss flag for each one, in the
  heap, filled from the empty board up), then always move to a losing position when there is one. The first player
  wins on every rectangle, so the player moves first and can win only with perfect play, like NIM357. If perfect
  play doesn't fit in 280, a computer that only avoids the poison and takes a win it sees will do: say which in
  the design.
- **Keys:** a cookie as two digits (row, column) with no Return, like Hurkle.
- **If the computer claims to be perfect, prove it.** Add a check to `test_tweets.py --all` against a Python solver,
  as Tic-tac-toe has.

### The word game (last, if possible)

Wordle: guess a 5-letter word in six tries. After each guess, every letter is marked as right (in the right place),
present (in the word but somewhere else) or absent. Repeated letters are marked as the real game marks them, with
the right-place letters taken first.

- **The word list is a string in the program text**, read with `+,`. The program picks a word from it with the
  Random kit, seeded by the key timing.
- **The words are hidden from a reader.** Store each letter with an easy shift: add or subtract a constant, or
  rotate within a to z. Then reading the source doesn't spoil the answers. Every stored character must be printable
  ASCII (32 to 126) and must not be `"` or `/`. Choose whichever shift is shortest in code that meets this.
- **The words are chained to save space.** Each word overlaps the next one: either the last letter of one word is
  the first letter of the next (4 bytes per word, word n starts at 4n), or the last two letters overlap the next
  word's first two (3 bytes per word, word n starts at 3n). Keep one fixed overlap so indexing stays a multiply.
  Finding the chain is a graph problem. Each word is an edge from its first letter (or two) to its last letter (or
  two), so a chain that uses each word once is a trail through that graph, an Eulerian trail on a subgraph. Write a
  small script that picks the longest chain from a list of common, family-friendly 5-letter words that you choose
  yourself. Don't copy any published answer list. The script, with its plain word list, goes in
  `B8Script-interpreters/testing/`: it is where the encoded string comes from, and the script is also how the tests
  know the words. The game's `.TXT` explains the encoding but does not list the words in plain text.
- **Marking without colour.** The console has no colour or inverse video. Use the letter case and a mark line, for
  example the guess in capitals where right, lower case where present, and `.` where absent. Choose what reads best,
  and keep it within 32 columns if that costs nothing.
- **Open questions for the design message:**
  1. **Tweet or full size?** Find out how many words fit in a 280-character tweet with each overlap, after the code.
     If that is enough to be fun, it's a tweet game. If not, it's a full-size game in `games/` with a longer list.
     Give the word counts for both overlaps.
  2. **Which guesses are accepted:** any 5 letters (no dictionary), or only words in the list?
  3. **The name.** At most 8 characters, and not any name already in the repository.

## Tests

CLAUDE.md, rule 3, for each game alone. Run `ref.py` and the game's own scripted tests in `test_tweets.py` (or
`test_games.py` if the word game is full size): a win, a loss and a few key situations. Then run `gamecheck.py` on
the Z80 and Windows builds for each game. Run `stackdepth.py` for each game and add its rows to `docs/benchmarks.md`
(rule 4). Then run `test_web.py`.

Wire each game into everything `docs/new-program.md` lists: its row in `games/README.md`, its write-up in
`docs/tweets.md` (the code must match the file exactly, with its size), its KEYS in `web/build.py`, and a rebuilt web
player. Update the game counts in the READMEs and in `docs/tweets.md` ("Fifty games", "twenty-six", "thirteen") to
match.

## Handoff

CLAUDE.md, rule 6. Also, for each game, include **a walk-through for Robb**: how it works, its main words, and the
tricks that made it fit. He wants to understand what was built, not only to have it.
