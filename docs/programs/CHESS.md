# How CHESS works

[`games/CHESS.TXT`](../../games/CHESS.TXT) has the words; this is the view from above.

CHESS plays the full rules against you: castling, en passant, promotion (always to a queen), check, mate and
stalemate. It doesn't know the 50-move rule or repetition draws. Level n searches n moves deep, then follows the
captures up to 6 plies further. It also thinks while you choose your move.

## The board

The board is 0x88: square s = rank × 16 + file, so a1 is 0, h1 is 7 and a8 is 112. Files 8 to 15 of each rank, and
48 bytes below and above, hold 8, a border. Both sides take 8 for one of their own pieces, so a ray stops there with no
separate edge test.

A piece is a type from 1 to 6 (P N B R Q K), plus 8 for Black. The side to move, c, is 0 or 8. An enemy byte is above
8 for White and below 8 for Black, which is why there are two generators, one for each side.

## Moves and lists

A move is one cell, from × 256 + to. `,` on its address reads the to-square, and `1+,` reads the from-square.

Rather than scanning 64 squares for pieces, each side keeps lists of where its pieces are: the king, then the queens,
rooks, bishops, knights and pawns, each list ended by 0. Each square has a record of two cells (its own address as
a move, and a base k), so the generator walks a list and reads targets with one fetch each. x+s gives the list
offset of the piece on s, so a capture can take that piece out of its list (D) and an unmake can put it back (I).

The generator for White is H, for Black J. A slider's ray pushes empty squares and stops at the first other byte,
taking it if it is an enemy. Captures are kept sorted by victim, biggest first, and quiet moves go after them.
K and G pick captures only or every move for side c; A and B are the captures-only generators.

## The score

e is the score from the side to move's view: material (100, 300, 320, 500, 900), plus a bonus for each square
(2 a step from the edge, half for a king), plus pawn advance (4 a rank). Making a move changes e by the bonus change
and the victim, and flips its sign for the other side. Nothing ever counts the board again.

## Frames

Each ply of the search has a frame of 16 bytes at f. Make (M) saves e, the castling rights r, the en passant square
p, the victim and the mover there, and unmake (U) puts them back. The search uses the rest: the list start, the
depth, alpha and beta. A parent fills its child's frame at f+16 before going down.

Illegal moves are found by trying them. If the reply can take the king, the move was illegal, and the search gives
it 30000 so it is never chosen. Castling out of or through check uses the same test: after castling, p holds a
"ghost" code, and E puts kings on the squares the king left and crossed, so a reply that takes one of them makes
the castling illegal.

## The search

N is an alpha-beta search of frame f for side c:

- **Depth 0 or less is the capture search.** If e is already at least beta, return it. Otherwise only captures are
  tried, alpha starts at e, and it stops at depth −6.
- **The loop** makes each move, searches a frame down, unmakes, and negates the score. A score above alpha raises
  alpha; beta or more cuts the frame short.
- **No legal move** leaves the best at −30000: then it is mate (−29000, less the depth, so a quicker mate scores
  higher) if the other side could take the king, else stalemate, 0.

Four tricks make it cheaper, and none changes the score the search finds (among moves of equal score, the first
found is played, so the order can pick between them):

- **The stop rule.** Near the leaves (depth 1 or less), once a legal move is known, a move gains at most its victim
  + 28. If e + victim + 30 is under alpha, that move and every one after it (smaller victims, then quiet moves) can't
  reach alpha, so the loop ends. A pawn onto the last rank and en passant can still gain more, so they are tried.
- **Passing over hopeless quiet moves.** At depth 1, a quiet move gains only its bonus change (at most 8 for a pawn
  step, 30 for the king). If that can't reach alpha, the move isn't even made.
- **Killers.** A quiet move that caused a cut at a depth is tried first among the quiet moves the next time that depth
  is searched.
- **The order of the lists.** Among equal moves, the centre files come first.

No letter is free, so four rarely-run routines are blocks with no name, kept at v+32 to v+38 and run by `Z`.

## Thinking on your time

The search notes which reply it expects, as it goes, with no extra search:

- When a move raises alpha one ply below the root, it is filed at a−6: the best reply so far to the root move on
  trial.
- When a root move raises alpha, its address goes in a−2 and a−6 is copied to a−4. So when the search ends, a−2 is
  my move and a−4 is the reply I expect from you.

At your turn, while your line is empty, the main program loops: make the move expected, search my answer at the
level's depth and then one deeper each time up to level + 2, take the move back, and keep the answer unless a key
broke in. A line under the board says "Thinking: depth n", then "Ready.". At level 1, or before the first search,
there is no expected reply, so a short search of your side guesses one ("Thinking: guessing your move").

When you play, your move is compared with the one expected. On a hit, and if the thinking reached at least the
level's depth, the answer is played at once, with no "Thinking...". On a miss, the normal search runs as before.

## How a key stops the search

h is 0 in a normal search. While thinking, it holds the address of a small block of cells, and N's loop calls X.
X counts down and looks at the keyboard with `1?` every pass on an 8-bit CPU, or every 256 passes on a fast host
(told apart by the version-and-flags cell). A key is kept in the block, never dropped.

With a key kept, X leaves `0 0` and true, so `\` leaves the loop and N returns 0. The N above unmakes its move as
usual, comes back to X, and does the same. So every level returns within one pass, each taking its own move back,
and the board is whole again. The unfinished depth is thrown away; the last finished one is kept.

Your line is then read with `0?`, starting with the kept key: Backspace takes a character back, Return ends the
line. Thinking starts again if the line becomes empty, and after "That is not a legal move.".

## The screen

P draws the board from your side, framed, with the file letters above and below and the ranks at both sides. Each
square is three characters: `[` or a space, the piece's letter or a space, then `]` or a space. (file + rank) & 1 is
0 on a dark square, and that bit picks the bracket from the strings `"[ "` and `"] "`. Since the piece table starts
with a space, an empty square needs no special case. The board fits in 28 columns: the frame stands right against
the squares, with the rank digits outside it. Your side and the level go on the top line, beside the name; the last
move, check, thinking, your move and "That is not a legal move." go on lines of their own under the board, at
column 0, so the screen is 32 × 24.

## How fast

A move takes seconds at level 1 and minutes at level 3 on a 4 MHz Z80; in the web player it is quick. If you take
your time, thinking lets it search up to two moves deeper than its level, and a move it expected is answered at
once.
