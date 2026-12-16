"""Scripted play tests for the games in games/ (at the root of the repository), run on the reference interpreter.

usage: test_games.py [NAME...]      (run by hand, like the other test scripts)

Every test runs on both versions of the game, the stripped NAME.B8S and the
commented NAME.TXT (where there is one), and the two must print exactly the same.
A NAME.TXT in DOCS_ONLY is documentation only and need not run (it may not fit in
memory), so only its NAME.B8S is run. For every game the NAME.B8S must be the
NAME.TXT stripped (b8strip.py --same), which is checked first.

Each test types a fixed key sequence at a game and checks that what it prints
holds the messages expected: a win, a loss or some other known message. The
games seed their random numbers from how long a key took to come. In ref.py a
key is there at once, so every run is the same; a NUL in the keys is a key
that hasn't come yet (n? returns 0): it stirs the seed by one, and in a
real-time game it is a frame with no key. The run ends when the keys do.

Each test runs on a checked reference build, so a stack or bracket mistake
stops it with a report, and must end without one.
"""
import sys, os, re, random
here = os.path.dirname(os.path.abspath(__file__))
GAMES = os.path.normpath(os.path.join(here, '..', '..', 'games'))   # games/ at the root of the repository
sys.path.insert(0, here)
from ref import Ref, NeedKey
from b8strip import strip

DOCS_ONLY = {'IDOL.TXT'}


class Play(Ref):
    """ref.py, but a ? with no keys left ends the run (in ref.py a timed ?
    returns 0 for ever, so a game waiting in a loop of 1? would never end)."""
    def step(self):
        if self.m[self.ip] == ord('?') and not self.inp:
            raise NeedKey
        super().step()


TESTS = []     # (game, what it shows, keys, texts that must all be printed)


def waited(keys):
    """Each key after a NUL: every wait for a key stirs the seed once before it comes."""
    return b''.join(b'\0' + bytes([k]) for k in keys)


# Hunt the Wumpus. Each test's seed is the count of NULs before n; the cave it
# makes is given as you, the Wumpus, the pits and the bats
TESTS += [
    # Seed 39: 10, 4, 16 12, 1 19
    ('WUMPUS', 'shoot it from room 3', b'\0' * 39 + b'nm2\rm3\rs1\r4\rq',
     [b'I smell a Wumpus!', b'Aha! You got the Wumpus!', b"Hee hee hee - the Wumpus'll\r\ngetcha next time!!", b'Bye.']),
    # Seed 58: 6, 13, 5 9, 4 18
    ('WUMPUS', 'a pit', b'\0' * 58 + b'nm5\rq', [b'I feel a draft!', b'fell in a pit!', b'Ha ha ha - you lose!']),
    # Seed 77: 3, 4, 15 6, 16 1
    ('WUMPUS', 'walk into it, it moves off', b'\0' * 77 + b'nm2\rm3\rm4\rq', [b'Bumped a Wumpus!', b'You are in room 4']),
    # Seed 44: 9, 19, 3 1, 6 2
    ('WUMPUS', 'bats, crooked arrows', b'\0' * 44 + b'nm8\rm7\rm6\rs3\r2\r3\r2\r',
     [b'Bats nearby!', b'Super bat snatch!', b"Arrows aren't that crooked"]),
    # Seed 0: 15, 12, 2 8, 1 4
    ('WUMPUS', 'five misses', b'n' + b's1\r8\r' * 5 + b'q',
     [b'Missed.', b'You have no arrows left.', b'you lose!']),
    ('WUMPUS', 'not a tunnel', b'\0nm7\r', [b'Not possible - ']),
    # The instructions: two pages, a key after each, then a clear screen before the game
    ('WUMPUS', 'instructions in pages', b'y  ',
     [b'where you are, he eats you.\r\n\r\nPress a key.\x1b[H\x1b[JEach turn you move',
      b'  bats    Bats nearby!\r\n\r\nPress a key.\x1b[H\x1b[J\r\nHunt the Wumpus!']),
    # Seed 81: 3, 1, 18 9, 6 20
    ('WUMPUS', 'walk into it, eaten', b'\0' * 81 + b'nm2\rm1\rq', [b'Bumped a Wumpus!', b'Tsk tsk tsk - Wumpus got you!']),
]


# Robots. Waiting and teleporting clears the first wave (seed 1); standing still
# is fatal (seed 13, where two robots collide on the way)
TESTS += [
    ('ROBOTS', 'wave 2', b'\0x' + b' t' * 40 + b'Qn', [b'Wave   2', b'Robots 20', b'Bye.']),
    ('ROBOTS', 'caught', b'\0' * 13 + b'x' + b's' * 13 + b'n', [b'Score  20', b'AARRrrgghhhh....  Score 20, wave 1.', b'Bye.']),
]


# 2048: a winning game on seed 6, found by a beam search (300 boards wide) in Python
# on a model of the game that draws the same random numbers, so it knows every tile
# to come. It stops at the move that makes the 2048
WIN2048 = (
    b'asddsssssdawswwaaswaaaaawaaawswdwdawwwwwwdwwaawdawwwawawawdwdwdwwawwwawwaw'
    b'dwwwawwaawawadwwdawadwwadwawawwdwadwwdwdwdaawwwwwaaawawwawwwdwwwdaaawwdwad'
    b'wawaaawaawwdwwawdwwwdwwdwadawwwwwaaawawdwdwwddwwwwaddwwwaawwdwaawdwwwddwww'
    b'wwawwawawwawwwwdwwddawaawdwadwdwwwwwwwaawwwwwwdwaddwwadwawwwwdddwwadwwaadw'
    b'wddaawaadaddwddadwdwaaaaaawawddwadwdwaddwdddadaaaadddaaddddawaawwwawwdwwaw'
    b'ddwwwwwddwwdddwdawwawwwwwwwdwwawadaawwawdwdwdwdwawwdawawaawawadwdwadwawwww'
    b'wwwddwawawdwdwddwwwdadwdwdawaaawddwwdddwdwawaddwdawadawwdwawaddwddwdawawaw'
    b'waawaawawadwddwdwwawwdwaaawwdwadddwawwdwdawddwwdwwwawaaddwdwaaaaaawadddaaa'
    b'aawaaaaaddwdadawaaaadawaaaaaaaaaaawawwwdwwwadwawaawaaadwdwdddwwawdwwaadada'
    b'awadwawawwdwddaddwadadddaaaawawwdaadwddadwaaaaaaaaaaawadwawwaawawdwddwdddd'
    b'dadwaadwdwdddwawaaaaaaaaaaaaadwaaaaaaaaaaaaaawadadawwawdadwdaawdawaaawddaa'
    b'aaaawdaaawaaawdaaaaaaaaadwddwawdadadawadadaawadwddwwddwdwwaddwwdadawdddaaw'
    b'awwwaddaaawadadaaaaaaadwdadaddaaawddawawdddddddwdwwdawawdddwddaaddddwwawdd'
    b'dwdwddwdawwaawaadwawaawawawwdaaaaawadawwawdwwawadadaawdwaawdwdwadaaaawadda'
    b'wawawaawwdawdwadadddwawaadddddddawaawdaaadwaadaaddwawawddwwawdddwwdadwdwaa'
    b'wddawdaawawwaddwaaaaaawaaaaaaaaaawaaaddwawdddddddddaaawdadwdddaaaaaaaaaadw'
    b'aadaddwddwdddddddddddwdwdwawawddawdawaawaadawawa'
)

TESTS += [
    # Seed 278 starts with 2s in the top left and bottom right cells. Each key must
    # move them its own way (upper case too); the cell rubbed out shows which way
    ('G2048', 'W slides up', b'\0' * 278 + b'xW', [b'\x1b[5;23H  2   ', b'\x1b[17;23H      ']),
    ('G2048', 's slides down', b'\0' * 278 + b'xs', [b'\x1b[17;2H  2   ', b'\x1b[5;2H      ']),
    ('G2048', 'a slides left', b'\0' * 278 + b'xa', [b'\x1b[17;2H  2   ', b'\x1b[17;23H      ']),
    ('G2048', 'd slides right', b'\0' * 278 + b'xd', [b'\x1b[5;23H  2   ', b'\x1b[5;2H      ']),
    # seed 1: the keys s a d w over and over leave no move after 40 rounds
    ('G2048', 'no more moves', b'\0x' + b'sadw' * 40 + b'n', [b'No more moves. Score 1416.\x1b[K\r\nPlay again?', b'Bye.']),
    ('G2048', 'make 2048', b'\0' * 6 + b'x' + WIN2048 + b'qn',
     [b'You made 2048! Keep going.', b' 2048 ', b'Score 24200.\x1b[K\r\nPlay again?', b'Bye.']),
]


# Minesweeper, seed 1 (the NUL first), first cell (7,7): visit every cell row by row from the
# top left and open each one that has no mine, as laid out by that seed (read from the game)
MINES_ROWS = [
    '.....*.*.......', '.**........*.*.', '..*...........*', '..*............',
    '*.*......**....', '....**.........', '...............', '......*.....*..',
    '...*........*..', '...........*..*', '.***..*.....**.', '*....*.*...*...',
    '...............', '...*...*..*....', '...........*..*', '*.......*......']


def sweep():
    keys, x = b'\0x ' + b'w' * 7 + b'a' * 7, 0
    for y, row in enumerate(MINES_ROWS):
        if y:
            keys += b's'
        for xx in (range(15) if y % 2 == 0 else range(14, -1, -1)):
            keys += b'd' * (xx - x) + b'a' * (x - xx)
            x = xx
            keys += b' ' if row[xx] == '.' else b''
    return keys


TESTS += [
    ('MINES', 'clear the field', sweep() + b'n', [b'You cleared the field!', b'Bye.']),
    # seed 0 (no NUL first), with a mine where the last cell is opened
    ('MINES', 'flags, then a mine', b'x ' + b'w' * 7 + b'a' * 5 + b'f af' + b'd' * 11 + b'ffa n',
     [b'Mines 37', b'Mines 36', b'Mines 35', b'BOOM! You hit a mine.', b"\x1b[4;6H'", b'\x1b[4;4HX', b'Bye.']),
]


# Breakout, seed 1 (the NUL first): a whole wall cleared, as played by a bot that read the ball, the
# bricks and the paddle from memory every frame: it follows the ball's flight on a
# model of T, and puts the paddle where the ball will land, at the end of the paddle that sends it
# on to bricks. No ball is lost. A number is that many frames with no key (NULs)
BREAKOUT_WIN = (
    '\0x .....93,,,,84,,,93......82,,86,,,,84......90,183.83,,,,,,98.......105'
    ',,,,,99,83......66,326,,,,107,71,77.77,,82..82,,,42.44...233,,,53........'
    '52,,,,,,,,66........126,,,,,,46.....71.49,,,,,,,,,,38.....17.21....70,47.'
    '47,,,49.25..72,,,,,,,67....44.47..72,,,,,,,,66,,72......112.47'
)


def frames(s):
    return b''.join(b'\0' * int(n) if n else k.encode() for n, k in re.findall(r'(\d+)|(\D)', s))


def steady(keys):
    """Frames for a steady frame, n? in a loop until no time is left: each key byte
    becomes the key and a look that finds none, so it still takes one frame."""
    return b''.join(bytes([k]) + b'\0' if k else b'\0' for k in keys)


TESTS += [
    ('BREAKOUT', 'clear the wall', b'\0x' + steady(frames(BREAKOUT_WIN)[2:] + b'\0') + b'n',
     [b'Score 252', b'Balls 3', b'You cleared the wall!  Score 252. Play again?', b'Bye.']),
    ('BREAKOUT', 'out of balls', b'\0x' + steady((b' ' + b'\0' * 150) * 3 + b'\0') + b'n',
     [b'Balls 2', b'Balls 1', b'Balls 0', b'Out of balls.  Score ', b'Bye.']),
]


# Nibble: a pill eaten and then a frightened ghost (drawn blue), as played by a small
# bot that read the board every frame. Written as for frames(): a number is that many
# frames with no key. The pill takes the score to 500, the ghost to 700
NIBBLE_GHOST = 'x8i11j11i41j5i11l11i11j5l17i11j23k11j11i11j29k11l41i9'

def nibble(s, width=b'2'):
    """A key sequence for Nibble written in frames, as for frames(), turned into
    waits: a NUL (the wait for the speed key stirs the seed once), the speed key 3, the
    width of a cell (2 unless given), one NUL for READY's pause, then each frame as
    a steady frame (a key and a NUL, or a NUL)."""
    return b'\0' b'3' + width + b'\0' + steady(frames(s))


TESTS += [
    ('NIBBLE', 'eat dots', nibble('39q') + b'n', [b'\x1b[17;27H\x1b[33mC', b'SCORE 60', b'Bye.']),
    ('NIBBLE', 'eat dots, one column a cell', nibble('39q', b'1') + b'n',
     [b'\x1b[17;14H\x1b[33mC', b'SCORE 60', b'GAME OVER  Play again? (y/n)', b'Bye.']),
    ('NIBBLE', 'eat a frightened ghost', nibble('7' + NIBBLE_GHOST[2:] + 'q') + b'n',
     [b'\x1b[34m"', b'SCORE 500', b'SCORE 700', b'Bye.']),
    # seed 13
    ('NIBBLE', 'caught three times', b'\0' * 13 + b'32' + b'\0' * 5000 + b'n',
     [b'LIVES 2', b'LIVES 1', b'LIVES 0', b'GAME OVER', b'Play again? (y/n)', b'Bye.']),
    ('NIBBLE', 'q quits', nibble('2q') + b'n', [b'Play again? (y/n)', b'Bye.']),
    ('NIBBLE', 'speed key must be 1 to 5, width 1 or 2', waited(b'x9') + b'\0\0' b'3' + waited(b'x3') + b'\0\0' b'1\0' + b'\0' * 8 + b'q\0\0\0n',
     [b'Speed 1 (slow) to 5 (fast)?', b'Cells 1 or 2 wide? (1/2)', b'Play again? (y/n)', b'Bye.']),
]



# Invaders: the start is a NUL (the wait for the speed key stirs the seed once), the
# speed key 3 and the width 3 (32 columns) or 6 (64); then each frame is a steady frame.
# INVADERS_WAVE is wave 1 cleared at 64 columns, as played by a small bot that read the
# formation every frame and fired under the nearest invader (written as for frames())
INVADERS_WAVE = (
    ' 11 7.10 7 13 6,11 7 11 7.10 9 13 4,13 7 12.5 9 13,4 7 8 11 12 14. 10 12 14. 14. 1 1 2 2 8 14. 1 1 2'
    ' 6 8 10 7,10 12 3,2 14. 8 12,6 12,5 10 11 13.. 4.13 5.12 1 1 2 . 13 4.13 7 15, 7 9 11 10.7 13 15, 7 '
    '9 11.6 11 10,7 7 8 10 12 14. 12 14... 1 1 2 2 8 10. 1 1 2 2 6 8 11,6 10 11,6 1 1 2 2 12,5 12 6,11 7,'
    '10 8.9 5 7 9 11 3,10.. 6.11 7.10 8.9 9.8 10.7 11.6 12.5 13... 1 1 2 2 4 6 8 10 4.13 1 1 1,16 2,15 1 '
    '1, 4 6 6,11 7,10 8,9 9,8 10,7 8 9 11, 11,,,,,,,,,,,, 3 5 6.5 3,2 5,6 2.9.5 3.9.4 1 1 .1 1 1 2 .9.8 1'
    '.9.6 2.9.5 3.9.4 4.9.3 5.9.2 3 2.9.5 4 6 3,3 3,4 2.5,7,1 2. 6 1,3,3,3,3, 2,3,3,3,3, 2,3,3,3,4, 2,3,3'
    ',3,3 1 1 1.3.3.3.3. 2.3.3.3.3. 2.3.3.3.3. 2.3.3.3.3. 2.3.3.3.3. 6 1,3,3,3,3, 2,3,3,3,3, 2,3,3,3,2 ,3'
    ',3,3,3,1 1,3,3,3,3, 2,9.3.1 1.3.3.3.3. 2.3.3.3.3. 2.3.3.3.3. 2.3.3.3.3. 2.3.3.7 1,3,3,3,3, 2,3,3,3,3'
    ', 2,3,3,3,3, 2,3,3,3,3, 2,3,3,3,3, 5,, 1 . . .1.1.1.1.1.1.1.1.1. .1.1.1.1.1.1.1.1.1. .1.1.1.1.4,1,1,'
    ' ,1,1,1,1,1,1,1,1, ,1,1,1,1,1,1,1,1,1, ,1,1,1,1,1,1,4. .1.1.1.1.1.1.1.1.1. .1.1.1.1.1.1.1.1.1. .1.1.'
    '1.1.1.1.1.3 '
)

def invaders(s, width=b'3'):
    """Keys for Invaders written in frames, as for frames(), after the start."""
    return b'\0' b'3' + width + steady(frames(s))


TESTS += [
    ('INVADERS', 'start, 32 columns', invaders('2'),
     [b'SCORE 0  LIVES 3  WAVE 1', b'\x1b[4;4H Y Y Y Y Y Y Y Y Y Y Y', b'\x1b[17;1H   ###     ###', b'\x1b[21;16H=A=',
      b', . move   space fires']),
    ('INVADERS', 'start, 64 columns', invaders('2', b'6'),
     [b'SCORE 0  LIVES 3  WAVE 1', b'\x1b[4;8H <Y> <Y> <Y>', b'[M] [M]', b'\x1b[21;32H=A=', b', . move   space fires']),
    ('INVADERS', 'a shot that hits an invader', invaders(' 25'),
     [b'\x1b[20;17H!', b'\x1b[19;17H!', b'SCORE 20']),
    ('INVADERS', 'a shot wears a shield', invaders(',,,, 10'), [b'\x1b[20;13H!', b'\x1b[18;13H+']),
    ('INVADERS', 'a life lost, then the game', invaders('5000') + b'x' + b'\0' * 5,
     [b'###', b'LIVES 2', b'LIVES 1', b'LIVES 0', b'GAME OVER - a key plays again\x1b[H\x1b[J', b'SCORE 0  LIVES 3  WAVE 1']),
    ('INVADERS', 'a wave cleared, 64 columns', invaders(INVADERS_WAVE + '20', b'6'),
     [b'WAVE CLEARED', b'WAVE 2', b'\x1b[5;8H <Y> <Y>']),
]


# MAZE3D: two mazes walked out by the shortest way (found by a search on the maze read
# from the reference machine: i, j and l only, the fewest steps), and a walk into walls: after i,
# the cell ahead is a wall, and so is the one behind the start, so only two of the four moves are made
MAZE3D_1 = 'iilijilijiliijiiijiiiijiijiijilili'
MAZE3D_3 = 'iilijilijiliijilijijiijiliijililiilijiiiliijiliiilijiijijiliijiijiliiiliiilijilijilijijiiijiilijiiiiilijiii'

TESTS += [
    ('MAZE3D', 'size 1 walked out', b'\0' b'1' + MAZE3D_1.encode() + b'n',
     [b'Size 1: 8 by 5', b'You found the exit in 22 steps!', b'Bye.']),
    ('MAZE3D', 'size 3 walked out', b'\0' b'3' + MAZE3D_3.encode() + b'n',
     [b'Size 3: 18 by 9', b'You found the exit in 67 steps!', b'Bye.']),
    # seed 2
    ('MAZE3D', 'walls hold', b'\0\0' b'1iikkqn', [b'Steps 2\x1b[K\x1b[23;1H', b'Play again? (y/n)', b'Bye.']),
    ('MAZE3D', 'size key must be 1 to 5', waited(b'x9') + b'\0\0' b'1qn',
     [b'Size 1 (small) to 5 (large)?', b'Size 1: 8 by 5', b'Play again? (y/n)', b'Bye.']),
]

# Qubic: two games against a simple player that takes a win, blocks a line of
# three, and otherwise plays where it has most of its own lines; it loses on seed 1
# and wins on seed 55
QUBIC_LOST = '411 322 222 332 133 333 113 142'
QUBIC_WON = '322 333 231 232 211 121 341 221 222 332 223 342 142 122 124 123'


def typed(moves):
    return b''.join(m.encode() + b'\r' for m in moves.split())


TESTS += [
    ('QUBIC', 'it wins', b'\0y' + typed(QUBIC_LOST) + b'n',
     [b'I play ', b'\x1b[11;16HI win!', b'\x1b[24;1HPlay again?', b'Bye.']),
    ('QUBIC', 'you win', b'\0' * 55 + b'n' + typed(QUBIC_WON) + b'n', [b'I play ', b'You win!', b'Bye.']),
    ('QUBIC', 'bad moves', b'\0y1 2 3\r12\r9 9 9\r123\r1x1x1\rqn',
     [b'Three digits 1-4', b'Cell is taken.', b'I play ']),
]


# Klondike, seed 1, draw one: a win found by a search on a model of the deal
# in Python (the same shuffle). Each move is d, or a source and a destination
KLONDIKE_WIN = (
    '23dddddddddddddwfdwfdddwfdddwfdwfdddw3w6166161ddddddwf6fddddddwfdddw2w161'
    'w656ddw6dddddddddw373dd26w2dddddddw5ddddw545424fw45441w4645675757437d6536'
    'dddddw2dw2727f7f1f1f2f5f4f5f4fwf1f2f151f1f242f2f515f2f5f1f1f4f1f4f1f4f1f1'
    'f1f4f4f4f3fwf2f1f2f1f2fwf4f4f6f'
)

TESTS += [
    ('KLONDIKE', 'all 52 home', b'\0' b'1' + KLONDIKE_WIN.encode() + b'n',
     [b'\x1b[3;22HKS\x1b[3;25HKh\x1b[3;28HKd\x1b[3;31HKC', b'All 52 are home. You win!\x1b[6;1HPlay again?', b'Bye.']),
    ('KLONDIKE', 'bad moves', waited(b'x1') + b'73w3wf1f1xqn',
     [b'KLONDIKE  draw 1', b"That doesn't go there", b'The waste is empty', b'Bye.']),
    ('KLONDIKE', 'the keys on h, and back', waited(b'x1') + b'hxqn',
     [b'KLONDIKE keys', b'So w 3, or 2 f, or 7 1.', b'Press a key.\x1b[H\x1b[JKLONDIKE  draw 1', b'Bye.']),
    ('KLONDIKE', 'draw three, turn the waste over', b'\0' b'3' + b'd' * 9 + b'qn',
     [b'TS Qd 6C', b'\x1b[3;1H  \x1b[3;4H0 ', b'Bye.']),
]


# Lights Out, seed 4 (four NULs first; seed 1 gives three levels of 3 presses each): three levels solved
# with the fewest presses (the chase down from the top row, with the best of the 32 first rows),
# read from the game, then q. And a new puzzle, then q
LIGHTS_WIN = b'\0' * 4 + b'xddww aaas ds \0ydw as aass ddd d \0yaaww d d ds s d aaaas '

TESTS += [
    ('LIGHTS', 'three levels', LIGHTS_WIN + b'n',
     [b'Made with 3 presses.', b'Level 2', b'Made with 5 presses.', b'Level 3', b'Made with 7 presses.',
      b'All out in 7 moves!\x1b[22;5HNext level?', b'Bye.']),
    ('LIGHTS', 'a new puzzle, then quit', b'\0x  n q',
     [b'Level 1    Moves 2', b'Level 1    Moves 0', b'Bye.']),
]


# Fifteen, seed 1: the 8-puzzle solved by a breadth-first search (the fewest moves), and the
# 15-puzzle by a weighted A* search (weight 3, so not the fewest moves), on the board read
# from the game. Then giving up
TESTS += [
    ('FIFTEEN', 'the 8-puzzle', waited(b'x3') + b'awdwasdsawawddsaasddwasawwn',
     [b'Moves 26', b'Solved in 26 moves!\r\nPlay again?', b'Bye.']),
    ('FIFTEEN', 'the 15-puzzle', waited(b'xy') + b'assddwwwasddwaaasdddsawdssawdwasaasdwwasdwwasssdwdwdsawasddwasawawn',
     [b'Moves 66', b'Solved in 66 moves!\r\nPlay again?', b'Bye.']),
    ('FIFTEEN', 'three slides down, the rest blocked, give up', waited(b'xy') + b'wwwwwwddddddqn',
     [b'Moves 3', b'Play again?', b'Bye.']),
]


# Greed, seed 1: a whole game on the wide field (7) and one on the narrow (3), as
# played by a bot on a model of the field read from the game (solvers/solve_GREED.py),
# taking the move that leaves it most moves next (the first of q w e a d z x c on a
# tie). On the wide field you start on row 10, column 13, where all eight directions
# are open
TESTS += [
    ('GREED', 'no moves left', b'\0' b'7' b'aqzawqecdxeddddddxaaaxzqazzaqecedwdczzaqqaaaqwewedzaccdcewdxdecwwedzcddxqzzawzqaqqdn',
     [b'Score 305  21.7%', b'No moves. Play again?', b'Bye.']),
    ('GREED', 'the narrow field', b'\0' b'3' b'zaxazddzaqeecwqdcwaqwddddcxaaazwcwcxeaaweqwzxzawwdn',
     [b'\x1b[22;1H+------------------------------+', b'Score 163  27.1%', b'No moves. Play again?', b'Bye.']),
    # Seed 211: you start where only d x c are open
    ('GREED', 'the moves shown, a blocked one, quit', b'\0' * 211 + b'x7hwQn',
     [b'You can go: d x c ', b"You can't go that way.", b'Score 0  0.0%', b'Play again?', b'Bye.']),
]


# Reversi. With no NULs between the moves the computer has no time to think on yours,
# and looks one move deep on its own: solve_REVERSI.py's player (three moves deep, by
# weight) beats it as X and as O. With 1000 NULs before each move (each one call of
# the idle event, a tick of its search) it thinks on your time, and beats a player
# that takes the most discs (solve_REVERSI.py y 1 disc test 1000)
RV_GREEDY = b'd3b6f5d1h7a5e2c2f2e7f4h5f3c3f1b1d8h2g4g2f6f8c7b7g7b8c4b4b3b2'
TESTS += [
    ('REVERSI', 'you win as X', b'\0x\0yd3e6c2c3d1b1c4d6f1e2c6a3a1a4g2h1a5a6b6d8b8e8f4a8f8f5g8h8g4h4g5h6n',
     [b'You are X, I am O.', b'I play ', b'You win 53 to 11.', b'Bye.']),
    ('REVERSI', 'you win as O', b'\0x\0nd6f3c6c4b4e6e3a4g8e2f1b5g1f8d8b3c8f6g4b1e1h6b2h8a8b7a2h2h5g2n',
     [b'You are O, I am X.', b'You win 57 to 5.', b'Bye.']),
    ('REVERSI', 'it thinks on your time, and wins',
     b'\0x\0y' + b''.join(b'\0' * 1000 + RV_GREEDY[k:k + 2] for k in range(0, len(RV_GREEDY), 2)) + b'n',
     [b'I win 54 to 10.', b'Bye.']),
    ('REVERSI', 'marks, a bad cell, the cursor, resign', b'\0x\0ymd4a1 d3qn',
     [b'\x1b[6;9H+', b"You can't play there.", b'I play ', b'X 4   O 1', b'You resign.', b'Bye.']),
]


# Chess: whole games, your moves chosen by python-chess (a greedy player taking the
# biggest capture, or a three-ply search). The machine has no random numbers, so it
# plays the same moves every time. Level 2 mates the greedy player; level 1 cannot
# see a mate coming, so the search player beats it, and it can stalemate you
CHESS_MATED_W = (
    'e2e3 f2f3 c2c3 f1c4 e1f1 d2d3 e3e4 e4d5 c3c4 c4d5 g2g4 f3g4 d1c2 c2c5 f1f2 c1e3 '
    'f2f1')
CHESS_MATED_B = (
    'e7e6 d8e7 b8c6 e6d5 e7e4 g8e7 a8b8 b8a8 h8g8 g7g6 a7a6 g6f5 g8g1 e7f5 c6a5 c7c5 '
    'a8b8 e8e7 b7b5 b5c4 f8h6 d7d6 e7f6 f6g6 g6f5 f7f6 f5g6 g6h7 h7g6 f6f5')
CHESS_WIN_B = (
    'g8f6 b8c6 a8b8 g7g6 f8h6 c6a5 h6f8 a5c6 f6g8 c6a5 e7e6 f8b4 b8a8 b7b6 c8b7 b4d2 '
    'f7f5 g8h6 a8c8 h6f7 h7h5 c8b8 a5c4 d7d5 c7d6 d6d5 d5e4 f7e5 b7e4 h8g8 d8c7 c7c3 '
    'c3a1 b8c8 a1b2 c8c3')
CHESS_STALE = (
    'h2h3 a2a4 b1c3 c3d5 a1a2 b2b4 d2d4 d1d4 d4b4 c1d2 d2b4 g1f3 h1h2 f3g5 h3h4 h2h3 '
    'e2e4 f1b5 b5d7 g5e4 g2h3 e1d1 d1e2 e2d1 d1e2 e2e1 e1e2 f2f4 e2f3 f3f2 f2e1 e1f2 '
    'f2f1 f1f2 f2g1 g1f1')
TESTS += [
    ('CHESS', 'it mates you, you play White', b'y2' + typed(CHESS_MATED_W) + b'n',
     [b'You play White, level 2.', b'I play ', b'Check!', b'Checkmate: I win.', b'Play again?', b'Bye.']),
    ('CHESS', 'it mates you, you play Black', b'n2' + typed(CHESS_MATED_B) + b'n',
     [b'You play Black, level 2.', b'Check!', b'Checkmate: I win.', b'Bye.']),
    ('CHESS', 'you mate it, as Black at level 1', b'n1' + typed(CHESS_WIN_B) + b'n',
     [b'You play Black, level 1.', b'Checkmate: you win.', b'Bye.']),
    ('CHESS', 'it stalemates you, at level 1', b'y1' + typed(CHESS_STALE) + b'n',
     [b'Stalemate: a draw.', b'Bye.']),
    ('CHESS', 'bad moves, a legal one, give up', b'y1e2e5\rzz\re2\rE2E4\re1e2\rq\rn',
     [b'That is not a legal move.', b'I play ', b'Play again?', b'Bye.']),
]

# Chess thinks on your time. A NUL is one look at the keys that finds none, so NULs before
# a move are time to think. On ref.py the thinking search looks every 256 moves tried, and
# at level 3 from the start it is done ("Ready.", which waits for a key a NUL cannot be)
# after 40 looks: these tests give it 6 or fewer, and only while the line is empty
TESTS += [
    ('CHESS', 'it thinks on your time: a move it expected, then one it did not',
     b'y3' + b'\0' * 6 + b'd2d4\r' + b'\0' * 6 + b'c2c4\rq\rn',
     [b'Thinking: guessing your move', b'Thinking: depth 3', b'Thinking: depth 4', b'I play d7d5.',
      b'Thinking...', b'I play d5c4.', b'Bye.']),
    ('CHESS', 'it thinks again after Backspace and after a bad move',
     b'y3' + b'\0' * 3 + b'e\x08' + b'\0' * 3 + b'e2e5\r' + b'\0' * 3 + b'e2e4\rq\rn',
     [b'Thinking: depth 4', b'That is not a legal move.', b'Thinking...', b'I play d7d5.', b'Bye.']),
]


def chess_thinking(path):
    """Thinking on your time, on ref: a move it expected is answered with no search; any
    other move, and a line taken back with Backspace, get the answer of a game with no
    time to think."""
    def game(keys):
        r, out = play(path, b'y3' + keys + b'q\rn', STEPS['CHESS'])
        return r.error, re.findall(rb'I play (\w+)\.', out), b'Thinking...' in out
    bad, idle = 0, b'\0' * 6
    for what, ok in (
            ('a move it expected is answered at once, with no search',
             game(idle + b'd2d4\r')[1:] == ([b'd7d5'], False)),
            ('a move it did not expect gets the answer of a game with no time to think',
             game(idle + b'a2a3\r') == game(b'a2a3\r') and game(b'a2a3\r')[2]),
            ('a line taken back with Backspace: the same',
             game(idle + b'd2\x08\x08' + idle + b'e2e4\r') == game(b'e2e4\r'))):
        bad += not ok
        print(f'{"PASS" if ok else "FAIL"}  CHESS     {what}')
    return bad


# Battleship, seed 1: firing at my ships row by row (read from the game: the five spaces
# set the ships where they start), all hits, which lets it sink the whole fleet. And placing,
# firing twice at a cell, and giving up
BATTLE_MISS = (b'a0b0c0d0e0f0g0h0i0j0a1b1c1d1e1f1g1h1i1j1a2b2c2f2g2h2i2j2a3b3c3d3e3f3g3h3i3j3'
               b'a4g4h4i4j4a5b5c5d5e5g5h5i5a6b6c6e6g6h6i6a7b7c7e7g7h7i7a8b8c8e8g8h8i8j8a9b9c9d9e9f9g9h9i9j9')

TESTS += [
    ('BATTLE', 'you win', b'\0x     f2g2b3c3d3e3j3j4e5i5j5e6i6e7i7i8i9n',
     [b'You fire at F2: a hit.', b'You sank my destroyer!', b'I sank your carrier!',
      b'You sank my whole fleet. You win!', b'Bye.']),
    ('BATTLE', 'it wins', b'\0xr' + BATTLE_MISS + b'n',
     [b'You fire at A0: a miss.', b'I sank your carrier!', b'I sank your destroyer!',
      b'I sank your whole fleet. I win!', b'Bye.']),
    ('BATTLE', 'placing, a cell twice, give up', b'\0x ww ss ra0a0qn',
     [b'Place your battleship (4 cells).', b"Ships can't overlap.", b'You fire at A0: a miss.',
      b'You already fired at A0.', b'You give up.', b'Bye.']),
]


# Idol, seed 1 (a NUL first stirs the seed once, as the title's wait does, then n starts a new game): home is Xeva (Industry, policed). The chart chooses the nearest
# system in range; s steps to the next farther, Return jumps. Xeva makes
# machinery (cheap) and Talo, the eighth system out, is agricultural and wants it
TESTS += [
    ('IDOL', 'fly: step, jump, refuel', b'\0nss\rf',
     [b'Docked at Xeva.', b'Docked at Kaxe.', b'Day 2', b'Fuel 4/7', b'Debt 5050',
      b'Refuelled 3 units for 60.', b'Cr 940']),
    ('IDOL', 'a profitable trade', b'\0nmsssb\rcsssssss\rmsssx\r',
     [b'Buy Machinery: how many (Return for 20)? ', b'Bought 20 t of Machinery for 980.',
      b'Docked at Talo.', b'Sold 20 t of Machinery for 1400.', b'Cr 1420']),
    ('IDOL', 'an upgrade, then too little money', b'\0nysbsbr',
     [b'Shield\x1b[5;17H0 of 2\x1b[5;46H  1000', b'Bought: Shield.',
      b'Courier L1 S1 M0', b'Cr 0\x1b', b"You can't pay for that.", b'The hull needs no repair.']),
    ('IDOL', 'ships at a high-tech system, at the trade-in price', b'\0nsss\rysssssssb',
     [b'Docked at Orelma.', b'Freighter\x1b[12;17H50 t, tank 8, hull 50\x1b[12;46H  6500',
      b'Clipper\x1b[14;17H70 t, tank 10, hull 80\x1b[14;46H 27500', b'You fly one already.']),
    # two missiles bought at home win against the level 0 pirate at Bequon
    ('IDOL', 'a duel won with missiles', b'\0nyssbbc' + b's' * 11 + b'\rmm',
     [b'Bought: Missile.', b'Duel: pirate ship, level 0', b'Your missile hits for 15.',
      b'You win. A bounty of 250.', b'You salvage 3 t of Ore.', b'Docked at Bequon.']),
    ('IDOL', 'a duel lost: game over', b'\0n' + b's' * 16 + b'\rc' + b'l' * 30 + b'x',
     [b'Duel: pirate ship, level 1', b'You close in.', b'The pirate hits you for ',
      b'Your ship is destroyed, and you with it. Game over.', b'Play again? (y/n) ', b'Bye.']),
    ('IDOL', 'play again', b'\0n' + b's' * 16 + b'\rc' + b'l' * 4 + b'y\0nqn',
     [b'Game over.', b'Play again? (y/n) ', b'Save code: ', b'Bye.']),
    # the police scan you on the way back home on day 3
    ('IDOL', 'a police scan: submit', b'\0nmssssssb5\rc\r\rs',
     [b'Bought 5 t of Narcotics for 730.', b'The police find 5 t of contraband. s submits, r resists.',
      b'They take it and fine you 600.', b'Docked at Xeva.', b'Cr 0\x1b', b'Debt 5430']),
    ('IDOL', 'a police scan: resist', b'\0nmssssssb5\rc\r\rrf',
     [b'You resist the police!', b'Duel: police ship, level 3', b'Wanted 20']),
    ('IDOL', 'pay the loan', b'\0nl500\rl\rl',
     [b'Pay how much (Return for 1000)? ', b'You pay 500 off the loan.', b'Debt 4500',
      b'Debt 4000', b'You have no cash.']),
    # the Heart of the idol lies at Usis, the 14th system out
    ('IDOL', 'an idol part found, its price, then known', b'\0n' + b's' * 13 + b'\rtct\rt',
     [b'Docked at Usis.', b"The Idol's Heart is here: 18 t of Medicine and 19 t of Textiles (t trades).",
      b"The Idol's Heart wants 18 t of Medicine and 19 t of Textiles.",
      b"The Idol's Heart lies at Usis: 18 t of Medicine and 19 t of Textiles."]),
    # offers and rumours on docking; the second offer at Kaxe goes to Qucelo, by way of Rasoar
    ('IDOL', 'offers and a rumour', b'\0n\rk\r',
     [b'Docked at Xeva.', b"Rumour: the Idol's RHand lies at Damige.", b'Docked at Orbuso.',
      b"Rumour: the Idol's LHand lies at Suelne.", b'Offer 1: 9 t of Food to Tixeta, by day 7, pay 880.',
      b'Take which? ']),
    ('IDOL', 'a contract delivered', b'\0nss\rk2fcsssssssssssss\rfcssssssssssssssssssssssssssss\r',
     [b'Offer 2: 5 t of Ore to Qucelo, by day 9, pay 900.', b'Contract taken.', b'5 t Ore',
      b'to Qucelo by day 9', b'Docked at Qucelo.', b'You deliver: 900.', b'Cr 840']),
    ('IDOL', 'sealed cargo sold', b'\0nss\rk2mssssssssx',
     [b'Sealed Ore', b'You sell the sealed cargo for 180. You are wanted, and owe more.',
      b'Debt 5200', b'Wanted 20']),
    # a save code made, loaded back, and played on: the state cells and the stock
    # here are checked by idol_save() below; here the messages
    ('IDOL', 'a save code', b'\0nmsssb\rcss\rv',
     [b'Save code: cEIV9yvD-B9XmPXvydvjNOXj4as2fnBMuX4lS-7BseUuV8aE']),
    ('IDOL', 'a mistyped save code refused, then the right one', b'\0lcEIV9yvD-B9XmPXvydvjNOXj4as2fnBMuX4lS-7BseUuV9aE\rlcEIV9yvD-B9XmPXvydvjNOXj4as2fnBMuX4lS-7BseUuV8aE\r',
     [b'That code is not right.', b'Docked at Kaxe.', b'Cr 20\x1b', b'Debt 5050', b'Fuel 4/7', b'Cargo 20/20']),
]


# Idol's save code must load back to exactly the state it was made from, and the
# game must play on the same: (keys that end with v, keys to play on). The state
# cells 0 to 33 and the stock where you are are compared, after loading and
# again after playing on.
IDOL_SAVES = [
    (b'\0nmsssb\rcss\rv', b'mb\rcs\r'),
    (b'\0nss\rk2mssssssssbcs\rv', b'\rf\r'),
    (b'\0n' + b's' * 13 + b'\rtv', b'sss\rf'),
]


# Idol's save code, made in Python from the format in IDOL.TXT (the notes before
# routine 70), so that a test can start from a state set up for it: the cells 0
# to 33 at their widths, the stock where you are, a salt, the obfuscation (r - v), the check
IDOL_WIDTHS = [16, 10, 10, 14, 15, 6] + [7] * 8 + [2, 3, 3, 3, 2, 2, 7, 4, 1, 1, 5, 6, 6, 2, 6, 3, 7, 10, 15, 1]
IDOL_ALPHA = b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'


def idol_code(cells, stock, salt=5):
    bits = '0001' + ''.join(format(v & (1 << w) - 1, f'0{w}b') for v, w in zip(cells, IDOL_WIDTHS))
    bits += ''.join(format(v, '07b') for v in stock)
    vals = [salt] + [int(bits[i:i + 6], 2) for i in range(0, len(bits), 6)]
    r = (salt * 97 + 12345) & 0xFFFF
    for i in range(1, len(vals)):
        r = (r * 25173 + 13849) & 0xFFFF            # R, as in the program
        q = int((r - 65536 if r > 32767 else r) / 256)
        vals[i] = ((q & 255) % 64 - vals[i]) & 63   # r - v, mod 64: undoes itself
    c = 0
    for v in vals:
        c = (c * 3 + v) & 63
    return bytes(IDOL_ALPHA[v] for v in vals + [c])


def idol_cells(**kw):
    """the state of a new game on seed 1 (day 1, home, a new Courier), changed by kw"""
    names = ('seed day cashhi cashlo debt pos c0 c1 c2 c3 c4 c5 c6 c7 cls laser shield missiles pods '
             'tankup hull fuel escape hidden wanted held known ckind cdest cgood ctonnes cdead cpay cpass').split()
    cells = dict.fromkeys(names, 0)
    cells.update(seed=1, day=1, cashlo=1000, debt=5000, laser=1, hull=30, fuel=7)
    cells.update(kw)
    return [cells[n] for n in names]


# seed 1: the Base of the idol (part 5) lies at system 43 and wants 26 t of
# Medicine and 13 t of Machinery
IDOL_BASE = dict(pos=43, c4=26, c3=13, pods=2, cashlo=3000, day=50)
TESTS += [
    ('IDOL', 'an idol part traded', b'\0l' + idol_code(idol_cells(**IDOL_BASE), [60] * 8) + b'\rt',
     [b"The Idol's Base is here: 26 t of Medicine and 13 t of Machinery (t trades).",
      b"You trade for the Idol's Base: 1 of 6.", b'Idol 1/6', b'Cargo 0/40']),
    ('IDOL', 'the win', b'\0l' + idol_code(idol_cells(held=31, debt=0, **IDOL_BASE), [60] * 8) + b'\rt\r',
     [b"You trade for the Idol's Base: 6 of 6.", b' is whole and the loan is paid. You win in 50 days!',
      b'Play again? (y/n) ', b'Bye.']),
    ('IDOL', 'the end at day 999', b'\0l' + idol_code(idol_cells(day=998, held=5), [60] * 8) + b'\r\r\r',
     [b'Day 999', b'Day 999: the end. You held 2 of the six parts of the Idol of ', b'Bye.']),
    # a hull of 2 loses the first duel out (the 16th system): with an escape pod,
    # and without one
    ('IDOL', 'a duel lost with an escape pod', b'\0l' + idol_code(idol_cells(hull=2, escape=1, c0=10), [60] * 8)
     + b'\r' + b's' * 16 + b'\rcl',
     [b'Duel: pirate ship', b'Your ship is lost. The escape pod takes you home to a new Courier.',
      b'Docked at Xeva.', b'Debt 10050', b'Cargo 0/20']),
]


# The games with no play test above: a short run each, mostly to check what the
# variable escapes of $ (/t, /m ...) print, against the numbers the same run
# printed with # before the games used them.
TESTS += [
    # Mastermind, seed 64 (each NUL stirs it once): the code is 1234
    ('MASTER', 'cracked', b'\0' * 64 + b'x1111222233334444555566661234n',
     [b' 1: 1111   1 black, 0 white', b' 5: 5555   0 black, 0 white', b' 7: 1234   4 black, 0 white',
      b'Cracked in 7 tries!', b'Bye.']),
    ('MASTER', 'out of tries', b'\0' * 64 + b'x' + b'4321' * 10 + b'n',
     [b' 9: 4321   0 black, 4 white', b'10: 4321   0 black, 4 white', b'Out of tries. The code was 1234', b'Bye.']),
    # Hangman, seed 90: the word is heading (hangman.py lists them)
    ('HANGMAN', 'hanged', b'\0' * 90 + b'xtorslun', [b'Misses: 1 of 6\r\nTried: t', b'Misses: 6 of 6', b'Hanged! The word was heading', b'Bye.']),
    ('HANGMAN', 'guessed', b'\0' * 90 + b'xtheadingn', [b'Misses: 1 of 6\r\nTried: adeghint', b'You got it!', b'Bye.']),
    # seed 4
    ('CONNECT4', 'it wins', b'\0' * 3 + waited(b'x111111122n'), [b'I played 1. Your move (1-7): ', b'I played 6.', b'I win!', b'Bye.']),
    # Merchant, seed 2: food at Lisbon, sold at Tunis
    ('MERCHANT', 'a trade, more stores', b'\0' + waited(b'xb130\rt2s130\rfq'),
     [b'Day 1 of 40', b'Ducats  260   Stores 17/20\r\nHold    30/30', b'Day 3 of 40', b'Stores filled.',
      b'Ducats  875   Stores 20/20\r\nHold    0/30', b'GAME OVER on day 3', b'Final ducats: 875',
      b'Your profit is 375 ducats.']),
    ('MERCHANT', 'play again', b'\0' + waited(b'xb130\rt2s130\rfq') + b'yxqn',
     [b'Your profit is 375 ducats.\r\n\r\nPlay again? (y/n) y', b'GAME OVER on day 1',
      b'Final ducats: 500', b'Play again? (y/n) n']),
    # Super Star Trek, seed 11: one warp north-west finds a Klingon, which fires back
    ('SUPERTRK', 'phasers, shields', b'\0' * 10 + waited(b'xj41\rxp50\rxz500\rxq'),
     [b'Stardates 40', b'Energy    3000', b'Klingons  10', b'Condition RED', b'Klingon at 7,2 hit for 50.',
      b'Klingon at 7,2 fires: 73 units.', b'Shields   500', b'Time is up. The Klingons win.']),
    ('SUPERTRK', 'play again', b'\0' * 10 + waited(b'xj41\rxp50\rxz500\rxq') + b'yxqn',
     [b'Time is up. The Klingons win.\r\n\r\nPlay again? (y/n) y', b'SUPER STAR TREK',
      b'Play again? (y/n) n']),
    ('DUNGEON', 'the monsters win', waited(b'xddddddddssssssssaaaaaaaawwwwwwwwq'),
     [b'DUNGEON  Level 1  HP 20/20  Gold 0  Potions 0  Sword none  Armor none', b'A monster hits you!',
      b'DUNGEON  Level 1  HP 9/20  Gold 0  Potions 0  Sword none  Armor none',
      b'You died on level 1 with 0 gold.']),
    ('DUNGEON', 'play again', waited(b'xddddddddssssssssaaaaaaaawwwww') + b'yxqn',
     [b'You died on level 1 with 0 gold.\r\n\r\nPlay again? (y/n) y', b'You left on level 1 with 0 gold.',
      b'Play again? (y/n) n']),
    ('LIFE', 'ten generations, then a key', b'\0' * 11 + b'x', [b'Generation 0', b'Generation 10']),
    ('TETRIS', 'two pieces, quit', b'\0x' + steady(b'\0' * 30 + b'a' + b'\0' * 20 + b' ' + b'\0' * 10 + b'ddddd \0' + b'\0' * 9 + b'q') + b'n',
     [b'TETRIS   Level 0   Lines 0', b'a d move  w rotate  s down', b'space drop  q quit',
      b'GAME OVER', b'Play again? (y/n) ']),
]


def idol_state(r):
    """The saved part of Idol's state, read from the reference machine."""
    cell = lambda c: r.r(r.let + 2 * (ord(c) - 0x41))
    g, h = cell('g'), cell('h')
    pos = r.r(g + 10)
    return [r.r(g + 2 * n) for n in range(34)] + list(r.m[h + 192 + 8 * pos:h + 200 + 8 * pos])


def idol_saves(path):
    bad = 0
    for keys, more in IDOL_SAVES:
        r, out = play(path, keys)
        code = re.findall(rb'Save code: ([A-Za-z0-9_-]{48})', out)[-1]
        for tail in (b'', more):
            a, _ = play(path, keys + tail)
            b, _ = play(path, b'\0l' + code + b'\r' + tail)
            ok = idol_state(a) == idol_state(b) and a.error is None and b.error is None
            bad += not ok
            print(f'{"PASS" if ok else "FAIL"}  IDOL      save code {code.decode()} loads back'
                  + (' and plays on the same' if tail else ''))
    return bad


# Reversi: whole games against the computer, played here on a copy of the board kept
# from the moves typed and the moves the game prints. Every move the computer makes
# must be legal, it must pass only when it has no move, the end must count the discs
# as the copy does, and it must beat the old computer's rule (rv_old)
RV_DIRS = (-11, -10, -9, -1, 1, 9, 10, 11)
RV_CELLS = [r * 10 + c for r in range(1, 9) for c in range(1, 9)]


def rv_flips(b, c, p):
    """The discs side p (1 X, 2 O) flips by playing at c, on a board of 100 bytes as the game's."""
    out = []
    if b[c] == 0:
        for d in RV_DIRS:
            t, line = c + d, []
            while b[t] == 3 - p:
                line.append(t)
                t += d
            if b[t] == p:
                out += line
    return out


def rv_moves(b, p):
    return [c for c in RV_CELLS if rv_flips(b, c, p)]


def rv_old(b, p, rnd):
    """The old computer's rule, before it searched: for each move the discs it flips,
    plus 100 on an edge and 3000 more on a corner, less 2000 next to an empty corner,
    times 8, plus a random 0 to 7; the first cell with the best score, row by row."""
    best, m = -32000, 0
    for c in RV_CELLS:
        a = len(rv_flips(b, c, p))
        if a:
            r, k = divmod(c, 10)
            edge, corner = r in (1, 8) or k in (1, 8), r in (1, 8) and k in (1, 8)
            near = any(b[c + d] == 0 and (c + d) // 10 in (1, 8) and (c + d) % 10 in (1, 8) for d in RV_DIRS)
            v = (a + 100 * edge + 3000 * corner - 2000 * near) * 8 + rnd.randrange(8)
            if v > best:
                best, m = v, c
    return m


def rv_game(path, you, chooser, idle, rnd, steps=50_000_000):
    """One game of REVERSI on ref, you 1 (X) or 2 (O). chooser(board, you, rnd) picks
    each of your moves; idle(rnd) NULs come before it, each one call of the idle event
    (time the computer thinks on). Returns (your discs, mine, problems, the keys)."""
    keys = b'\0x\0' + (b'y' if you == 1 else b'n')
    r = Play(open(path, 'rb').read(), keys, checked=True)
    out, pos, typed, me, bad = r.run(steps), 0, None, 3 - you, []
    b = [3] * 100
    for c in RV_CELLS:
        b[c] = 0
    b[44] = b[55] = 2
    b[45] = b[54] = 1
    while True:
        if typed:
            for t in rv_flips(b, typed, you) + [typed]:
                b[t] = you
        new, pos, typed = out[pos:], len(out), None
        end = re.search(rb'You win (\d+) to (\d+)|I win (\d+) to (\d+)|A draw, (\d+) each', new)
        for e in re.finditer(rb'I play ([A-H])([1-8])\.|I have no move|You have no move', new):
            if e.group(1):
                c = (e.group(2)[0] - 48) * 10 + e.group(1)[0] - 64
                if c not in rv_moves(b, me):
                    bad.append(f'it played {e.group(1).decode()}{e.group(2).decode()}, not a legal move')
                    break
                for t in rv_flips(b, c, me) + [c]:
                    b[t] = me
            elif rv_moves(b, me if e.group(0)[0] == 73 else you):
                bad.append(f'{e.group(0).decode()}, but there is one')
        if r.error or bad or end:
            break
        if not (r.m[r.ip] == ord('?') and not r.inp):
            bad.append('it ran out of steps')
            break
        if not rv_moves(b, you):
            bad.append('it asks for your move, and you have none')
            break
        typed = chooser(b, you, rnd)
        k = b'\0' * idle(rnd) + b'abcdefgh'[typed % 10 - 1:typed % 10] + b'%d' % (typed // 10)
        keys += k
        r.inp += list(k)
        out = r.run(steps)
    if r.error:
        bad.append('error ' + out[out.rfind(b'Err'):].decode('latin-1'))
    yours, mine = sum(b[c] == you for c in RV_CELLS), sum(b[c] == me for c in RV_CELLS)
    if end and not bad:
        g = [int(x) for x in end.groups() if x]
        said = (g[0], g[1]) if end.group(1) else (g[1], g[0]) if end.group(3) else (g[0], g[0])
        if said != (yours, mine):
            bad.append(f'it says {said}, the board has {yours} and {mine}')
    return yours, mine, bad, keys + b'n'


def reversi_games(path):
    bad = 0
    # legal moves: random games, your sides alternating, with a random idle time
    # before each of your moves (none, a little, a lot), so the computer's answers
    # come from every stage of its search
    rnd, probs = random.Random(1), []
    for g in range(16):
        probs += rv_game(path, 1 + g % 2, lambda b, y, q: q.choice(rv_moves(b, y)),
                         lambda q: q.choice((0, 0, 1, 3, 20, 100, 400, 2000)), rnd)[2]
    bad += bool(probs)
    print(f'{"PASS" if not probs else "FAIL"}  REVERSI   16 random games: every move legal, the counts right')
    for p in probs[:5]:
        print('     ', p)
    # strength: the old rule (rv_old) against the computer, 24 games with no time to
    # think on yours (it looks one move deep on its own: it must win more than it
    # loses) and 24 with 2000 idle calls before each of your moves (it looks two or
    # three moves deep: it must win at least four times as many as it loses)
    for idle in (0, 2000):
        rnd, w, d, l, probs = random.Random(2), 0, 0, 0, []
        for g in range(24):
            y, m, p, _ = rv_game(path, 1 + g % 2, rv_old, lambda q: idle, rnd)
            probs += p
            w, d, l = w + (m > y), d + (m == y), l + (m < y)
        ok = not probs and (w > l if idle == 0 else w >= 4 * l)
        bad += not ok
        print(f'{"PASS" if ok else "FAIL"}  REVERSI   against the old rule, {idle} idle calls a move: '
              f'it wins {w}, draws {d}, loses {l}')
        for p in probs[:5]:
            print('     ', p)
    return bad


STEPS = {'CHESS': 400_000_000, 'REVERSI': 60_000_000}    # the step budget of a run, where a game needs more


def play(path, keys, steps=20_000_000):
    r = Play(open(path, 'rb').read(), keys, checked=True)
    out = r.run(steps)
    return r, out


if __name__ == '__main__':
    want = [a.upper() for a in sys.argv[1:]]
    bad = 0
    # the stripped NAME.B8S of every game, and of every program in programs/,
    # programs/cpm/ and programs/small/, must hold the same code as its NAME.TXT
    PROGS = os.path.normpath(os.path.join(here, '..', '..', 'programs'))
    for d, txt in sorted((d, t) for d in (GAMES, PROGS, os.path.join(PROGS, 'cpm'), os.path.join(PROGS, 'small')) for t in os.listdir(d)):
        name, ext = os.path.splitext(txt)
        if ext != '.TXT' or (want and name not in want):
            continue
        a, b = (strip(open(os.path.join(d, name + e), 'rb').read()) for e in ('.TXT', '.B8S'))
        ok = a == b
        bad += not ok
        print(f'{"PASS" if ok else "FAIL"}  {name:9} {name}.B8S is {name}.TXT stripped')
    for game, what, keys, texts in TESTS:
        if want and game not in want:
            continue
        # both versions: the stripped NAME.B8S and the commented NAME.TXT. They
        # hold the same code, so they must print exactly the same
        paths = [os.path.join(GAMES, game + ext) for ext in ('.B8S', '.TXT')
                 if game + ext not in DOCS_ONLY]
        runs = [play(p, keys, STEPS.get(game, 20_000_000)) for p in paths if os.path.exists(p)]
        (r, out), (r2, out2) = runs[0], runs[-1]
        miss = [t for t in texts if t not in out]
        ok = not miss and r.error is None and r2.error is None and out == out2
        bad += not ok
        print(f'{"PASS" if ok else "FAIL"}  {game:9} {what}')
        for x, o, ext in ((r, out, 'B8S'), (r2, out2, 'TXT')):
            if x.error:
                print(f'      {ext} error report:', o[o.rfind(b'Err'):].decode('latin-1'))
        if out != out2:
            d = next((i for i in range(min(len(out), len(out2))) if out[i] != out2[i]), min(len(out), len(out2)))
            print(f'      B8S and TXT differ at byte {d}: {out[d-20:d+20]!r} {out2[d-20:d+20]!r}')
        for t in miss:
            print('      missing:', t.decode('latin-1'))
    if not want or 'IDOL' in want:
        bad += idol_saves(os.path.join(GAMES, 'IDOL.B8S'))
    if not want or 'CHESS' in want:
        bad += chess_thinking(os.path.join(GAMES, 'CHESS.B8S'))
    if not want or 'REVERSI' in want:
        bad += reversi_games(os.path.join(GAMES, 'REVERSI.B8S'))
    print('games:', 'all pass' if not bad else f'{bad} FAILED')
    sys.exit(1 if bad else 0)
