# How REVERSI works

[`games/REVERSI.TXT`](../../games/REVERSI.TXT) has the words; this is the view from above.

REVERSI plays Othello against you, and it thinks while you choose your move. The longer you take, the deeper it
looks, up to five moves. Line 5 of the notes beside the board shows how far it has got: "Thinking: depth n", then
"Ready.".

## The problem

A search wants recursion: try a move, search the reply, take it back. But the thinking happens in the idle event
`[3`, which runs over and over while `0?` waits for your key and must return quickly every time, or your keys feel
slow. Nothing can stay on the stacks between two calls.

## Frames on the heap

Each ply of the search is a frame of 18 bytes in the block e. A frame holds:

- the side to move and the next cell to try;
- alpha and beta;
- the best score and move so far, and how many moves it tried;
- the board's score E and disc difference N;
- the undo top on entry, the plies left below it, and a phase.

The variable i says which frame is working. Going down a ply pushes a frame (M: i goes up by 18). Coming back is J,
which takes the child's move back and scores it. So the search is a loop over "do the next piece of work for frame
i", and it can stop after any piece.

## One tick

One call of `[3` runs one tick (T), a short piece of work for frame i:

- **phase 0:** find the next cell in the try order (corners, then edges, then inside, with the cells next to a
  corner last) that is a legal move, and count its flips in each direction;
- **phases 1 to 8:** flip one direction's discs, so no tick flips more than one direction;
- **phase 9:** put the disc down, then push the child frame for the other side.

A leaf scores the board in one tick and hands the score back in the next. Each frame's E and N come from its
parent's as moves are made, so a leaf never counts the board again; it only checks the four corners. On a 4 MHz Z80
a tick takes 9 to 59 ms, depending on the build.

## Where the state lives between ticks

All of it is in e: the frames, the search's own copy of the board, the undo list (each flipped disc's address, then
the cell played), the frame number i and undo top w, the mode, the depth D, and the answers. A slice (S) loads i and
w from e, runs its tick with b pointing at the search's board, and stores i and w back. While the game waits for
your key, only b, p and o stay on the return stack; every other variable the search uses is set again before it is
read.

## How it chooses a move

While you think (mode 1), the root of the search is your side. It plays each of your legal moves in turn, and under
each one its own side searches D plies. When that frame finishes, its best move is the answer to your move, kept in
a table R by your cell. When all your moves are done, D goes up by 1 and they are all searched again, deeper, up to
5. The root never prunes, so every answer is searched in full.

When you play, W looks up your cell in R. If an answer is there, that is the move, at once. If not (you were quick,
or the search hadn't reached that move yet), it searches one ply on its own time (mode 3) and plays the best.

Within a frame, J keeps the higher score or, in the computer's own move, an equal one if a coin says so. A score
that reaches beta ends the frame early: the other side would never allow that line.

## The score

The weights of X's discs less O's (corner 100, edge 10, inside 1), less 60 for each of X's discs next to an empty
corner and plus 60 for O's, from the view of the side to move. When neither side can move, it is the exact disc
count, far above any weight score.

## How strong

With no thinking time it beats the old rule-based player about two games to one. With time to think it wins nearly
every game. On a real Z80 the base build does about 60 ticks a second, and depth 1 to 2 needs around 1,000 ticks, so
there the deep thinking needs you to think for a while first; in the web player it reaches depth 5 quickly.
