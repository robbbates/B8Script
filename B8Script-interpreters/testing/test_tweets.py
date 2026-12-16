"""Scripted play tests for the tiny games, games/tweet140/ and games/tweet280/
(140 and 280 characters), on ref.py.

usage: test_tweets.py [--all] [NAME...]

Every game must fit its folder's limit, and its commented NAME.TXT must hold the
same code as the NAME.B8S (b8strip.py --same). Each test types a fixed key sequence at
a checked reference build, as test_games.py does (a NUL is a key that hasn't
come yet), and checks that the run prints the expected texts and stops without
an error report, on both versions, which must print exactly the same. A test
marked 'end' must also reach the end of the game,
not just run out of keys, and leave the data stack empty. A game that starts again
on a key ends at that key's wait, with only the wait's count on the stack: its
first ? (a title that waits for a key, inside the game's loop), or the last ?
when its code ends with ?) (a key after the end goes round again). --all adds the slow
checks: that Tic-tac-toe never loses (it plays every legal line against it), and
that Chomp's table matches a Python solver on all 330 positions.
See docs/tweets.md for the games themselves.
"""
import sys, os, random, re
here = os.path.dirname(os.path.abspath(__file__))
GAMES = os.path.normpath(os.path.join(here, '..', '..', 'games'))   # games/ at the root of the repository
sys.path.insert(0, here)
from ref import Ref, NeedKey
from b8strip import strip

LIMITS = {'tweet140': 140, 'tweet280': 280}


class Play(Ref):
    """ref.py, but a ? with no keys left ends the run, and says so."""
    waiting = False

    def step(self):
        if self.m[self.ip] == ord('?') and not self.inp:
            self.waiting = True
            raise NeedKey
        super().step()


def at_restart(r, src):
    """The run stopped at the wait for the key that starts the game again, with
    only that ?'s count on the stack: the code's first ? after its leading words
    (a title's wait, such as 32767?), or a ? at the end of the code: the 0? whose
    key repeats the games' loop, or the 99? before it that lets keys settle."""
    code, at = strip(src), r.ip - r.prog_at
    start = 0
    while code[start:start + 1] == b'[':
        start = code.index(b']', start) + 1
    count = re.search(rb'\d+$', code[:at])
    return (r.waiting and count is not None and r.ds == [int(count.group())] and
            (at == first_key_wait(code, start) or code[at:] in (b'?)', b'?;)0?)')))


def first_key_wait(code, start):
    """The place of the first ? at or after start that is code, not a character
    inside a string (HURKLE's prompt string is a ?). In a string, / escapes the
    character after it, so /" doesn't end the string."""
    i, in_string = start, False
    while i < len(code):
        c = code[i:i + 1]
        if in_string and c == b'/':
            i += 2
            continue
        if c == b'"':
            in_string = not in_string
        elif c == b'?' and not in_string:
            return i
        i += 1
    return -1


def path(folder, game, ext='.B8S'):
    return os.path.join(GAMES, folder, game + ext)


def play(folder, game, keys, steps=200_000_000, ext='.B8S'):
    """keys are bytes, typed (a NUL is a look that finds no key), or Timed keys."""
    at = ()
    if isinstance(keys, Timed):
        keys, at = keys.keys, keys.at
    r = Play(open(path(folder, game, ext), 'rb').read(), keys, checked=True, keys_at=at)
    return r, r.run(steps)


class Timed:
    """Keys with times, for programs whose n? waits leave the time that was left.
    Each part is bytes, typed (each byte found by one look, taking no time; a NUL is
    a look that finds none), or (key, rest, n): an n? that finds no key at first and
    then gets key when rest ms of its n are left (key b'' lets it run out: rest 0).
    Timed keys add with + (bytes too)."""
    def __init__(self, *parts):
        self.keys, self.at, clock = b'', [], 0
        for p in parts:
            if isinstance(p, Timed):
                self.keys += p.keys
                self.at += [(t + clock, k) for t, k in p.at]
                clock += p.clock
                continue
            if isinstance(p, bytes):
                self.keys += p
                continue
            key, rest, n = p
            self.keys += b'\0'
            clock += n - rest
            if key:
                self.at.append((clock, key))
        self.clock = clock

    def __add__(self, more):
        return Timed(self, more)


def seeded(rest, after=b'', key=b'k'):
    """A program's first wait, 32767?, gets key when rest ms are left: its seed."""
    return Timed((key, rest, 32767), after)


def frames(keys):
    """Keys for a steady frame, n? in a loop until no time is left: each key byte
    becomes the key and a look that finds none, so it still takes one frame."""
    return b''.join(bytes([k]) + b'\0' if k else b'\0' for k in keys)


def simon(seed, rounds):
    """Keys for Simon: the seed key, timed to leave seed, then each round's digits
    (worked out with the game's own generator), then a wrong round."""
    keys, r = b'', seed
    for n in range(1, rounds + 1):
        r, digits = seed, b''
        for _ in range(n):
            r = (r * 25173 + 13849) & 0xFFFF
            sr = r - 65536 if r > 32767 else r
            digits += bytes([(int(sr / 256) & 7) + 49])
        keys += b'\0' + digits
    return seeded(seed, keys + b'\0' + b'9' * (rounds + 1))


def lights(cells):
    """Lights Out from a board that starts all on and has these cells pressed, as
    LIGHTS14 stirs it. Returns a solution found by chasing the lights,
    and the board as drawn first and as drawn at the end."""
    def press(b, c):
        r, q = divmod(c, 5)
        for rr, qq in ((r, q), (r - 1, q), (r + 1, q), (r, q - 1), (r, q + 1)):
            if 0 <= rr < 5 and 0 <= qq < 5:
                b[rr * 5 + qq] ^= 1
    board = [1] * 25
    for c in cells:
        press(board, c)
    for top in range(32):                   # the first row's presses, then chase
        b, presses = board[:], [i for i in range(5) if top >> i & 1]
        for i in presses:
            press(b, i)
        for i in range(5, 25):
            if b[i - 5]:
                press(b, i)
                presses.append(i)
        if not any(b):
            break
    draw = lambda b: b''.join(b'\x1b[%d;%dH%c' % (i // 5 + 1, i % 5 + 1, 97 + i - 32 * b[i]) for i in range(25))
    return bytes(97 + i for i in presses), draw(board), draw([0] * 25)


def lightr(k):
    """LIGHTS14: the key that starts it comes after k-1 empty looks, so the stir
    makes k presses, every 8th cell mod 25, from cell 8."""
    return (N * (k - 1) + b's',) + lights([8 * i % 25 for i in range(1, k + 1)])


def kingdom(extra):
    """Keys for Kingdom: each year feed 20 a head, plus a share of what is left
    over, reading the state from what the game printed."""
    keys = b''
    for year in range(10):
        r, out = play('tweet280', 'KINGDOM', keys)
        if not r.waiting or at_restart(r, open(path('tweet280', 'KINGDOM'), 'rb').read()):
            break
        words = out.split(b'\r\n')[-1].split()
        pop, grain = int(words[2]), int(words[4])
        need = pop * 20
        keys += str(need + int((grain - need) * extra) if grain > need else grain).encode() + b'\r'
    return keys


def blackjack(seed, plan):
    """Keys for Blackjack: the seed key, then a NUL for each pause before a hand is
    dealt (it waits out its second) and the next of plan's keys at each h?, until
    plan runs out."""
    code = open(path('tweet280', 'BLACKJCK'), 'rb').read()
    pause = code.index(b'999?') + 3
    keys = b''
    while True:
        r, out = play('tweet280', 'BLACKJCK', seeded(seed, keys))
        if not r.waiting:
            return seeded(seed, keys)
        if r.ip - r.prog_at == pause:
            keys += N
        elif plan:
            keys, plan = keys + plan[:1], plan[1:]
        else:
            return seeded(seed, keys)


def maze(seed, bumps=b''):
    """Keys for Maze: the seed key, any bumps (keys that hit a wall), then the
    shortest way out from place 62, found by a breadth-first search of the maze as
    the game printed it. Returns the keys and the message the game should end with."""
    from collections import deque
    r, out = play('tweet280', 'MAZE', seed)
    top = out.index(b'\x1b[H\x1b[J') + 6
    m = out[top:top + 23 * 33]
    prev, todo = {62: None}, deque([62])
    while todo:
        a = todo.popleft()
        for step, key in ((1, b'l'), (-1, b'j'), (33, b'k'), (-33, b'i')):
            b = a + step
            if 0 <= b < len(m) and m[b] == 32 and b not in prev:
                prev[b] = (a, key)
                todo.append(b)
    keys, a = b'', 693
    while prev[a]:
        a, key = prev[a]
        keys = key + keys
    return seed + bumps + keys, b'\x1b[24;1HOut in %d keys' % (len(bumps) + len(keys))


def mash(seed, keys, n):
    rnd = random.Random(seed)
    return bytes(rnd.choice(keys) for _ in range(n))


def breakout_clear():
    """Keys for a BRKOUT28 game that breaks all 96 bricks. A model of the game
    (the ball's walls, top, bricks and the paddle's four parts) searched for the
    paddle's place at each return of the ball; these are its 24 places and the
    frames from each return to the next. The ball first reaches the paddle's row
    in frame 24. In the frame after a return the paddle moves to its next place
    (, and . a column a key), and every other frame finds no key."""
    places = [26, 3, 4, 2, 28, 19, 13, 11, 21, 3, 28, 18, 6, 26, 0, 10, 22, 3, 7, 25, 0, 9, 15, 17]
    gaps = [24, 96, 36, 68, 36, 38, 36, 36, 36, 36, 36, 38, 36, 36, 36, 38, 36, 36, 38, 36, 36, 38, 36, 36]
    keys, p = b'', 0
    for q, n in zip(places, gaps):
        keys += (b'.' if q > p else b',') * abs(q - p) + b'\0' * n
        p = q
    return keys


def wordy_words():
    """WORDY's 16 words, decoded from its string by wordy.py."""
    from wordy import decode
    return decode(open(path('tweet280', 'WORDY'), 'rb').read().split(b'"')[1].decode())


N = b'\0'
# INVADERS: a win, each frame's keys (, and . move, space fires)
INVADE = [b' ', b', ', b', ', b', ', b',, ', b', ', b', ', b', ', b' ', b' ', b' ', b' ', b' ', b' ', b'. ', b'. ', b'. ', b' ', b' ', b' ', b' ', b' ', b', ', b', ', b',, ', b', ', b',, ', b' ', b' ', b'. ', b'.. ', b'.. ']
WW = wordy_words()
TESTS = {'tweet140': [
    # Hurkle: a key that leaves 23 ms puts the target at column 3, row 2
    ('HURKLE', 'find the Hurkle', seeded(23, b'32'), [b'32 WIN'], 'end'),
    ('HURKLE', 'a hit on the fifth guess wins', seeded(23, b'0009952232'),
     [b'22E\r\n32 WIN'], 'end'),
    ('HURKLE', 'five misses reveal its place', seeded(23, b'0009952233'),
     [b"00SE\r\n09NE\r\n95NW\r\n22E\r\n33N\r\nIt was 32"], 'end'),
    # Hurkle: a key at once leaves all 32767 ms (67: column 7, row 6); a wait that
    # runs out leaves 0, and it hides at 00
    ('HURKLE', 'a key at once', b'k76', [b'76 WIN'], 'end'),
    ('HURKLE', 'no key: the wait runs out', b'\x0000', [b'00 WIN'], 'end'),
    ('HURKLE', 'a key starts the next game', b'k76k76', [b'76 WIN\r\n?\r\n76 WIN'], 'end'),
    # Hi-Lo: a key that leaves 4 ms picks 4; binary search finds it
    ('HILO', 'binary search wins', seeded(4, b'64\r32\r16\r8\r4\r'), [b'64>', b'4= WIN'], 'end'),
    ('HILO', 'seven misses lose', seeded(1, b'100\r50\r25\r12\r6\r3\r2\r'), [b'2> was 1'], 'end'),
    ('HILO', 'a key at once picks 127', b'k127\r', [b'127= WIN'], 'end'),
    ('HILO', 'a key starts the next game', b'k127\rk127\r', [b'127= WIN\r\n0-127', b'127= WIN'], 'end'),
    # Lander: free fall, then a suicide burn (found by search over every burn)
    ('LANDER', 'suicide burn lands', b'0' * 21 + b'99998999996', [b'h1000 v0 f99 ?0', b'?6 v1 LANDED'], 'end'),
    ('LANDER', 'no burn crashes', b'0' * 26, [b'CRASH'], 'end'),
    ('LANDER', 'a key starts the next game', b'0' * 27 + b'9', [b'CRASH\r\nh1000 v0 f99 ?9'], None),
    # Nim: start 24. Taking 3 leaves 21 (1 mod 4), and the player keeps it there
    ('NIM', 'perfect play wins', seeded(4, b'333333'), [b'24 take 3, I 1', b'I lose'], 'end'),
    ('NIM', 'start 21 loses', seeded(1, b'333333'), [b'21 take 3', b'you lose'], 'end'),
    ('NIM', 'a key at once: 27', b'k3', [b'27 take 3'], None),
    ('NIM', 'a key starts the next game', Timed((b'k', 1, 32767), b'333333k3'), [b'you lose\r\nNIM', b'27 take 3'], None),
    ('REFLEX', 'early and on time', b'k' + N * 8 + b'x' + N * 6 + b'yzk' + N * 51 + b'a',
     [b'GO! 7', b'early', b'GO! 50', b'total 2060'], 'end'),
    ('REFLEX', 'a key starts the next game', b'k' + N * 8 + b'x' + N * 6 + b'yzk' + N * 51 + b'ak',
     [b'total 2060\r\nREFLEX', b'Key\r\nwait..'], None),
    # Ski: nobody steers, so the course drifts into the skier
    ('SKI', 'drift into a wall', N * 300, [b'|V       |\r\n87'], 'end'),
    ('SKI', 'j steers left', b'\0\0j\0\0', [b'          |   V    |\r\n          |  V     |'], None),
    # Rock paper scissors: the AI learns a cycle; beating its prediction wins. Its
    # table starts at 0, so it expects rock and plays paper until it learns
    ('RPS', 'it learns 1 2 3', b'123123123', [b' -5'], 'end'),
    ('RPS', 'beat its prediction', b'33323', [b'? SP 1', b'? SP 5'], 'end'),
    ('RPS', 'a key starts the next game', b'33323k3', [b'? SP 5\r\n? SP 1'], None),
    # Simon: each round's line is wiped before the flash and before the typing
    ('SIMON', 'eight rounds', simon(7, 8), [b'\r\x1b[K8854416\r\x1b[K88544163\r\x1b[K', b'999999999 score 8\r\nSIMON key'], 'end'),
    ('SIMON', 'a key starts the next game', simon(7, 2) + b'k\09', [b' score 2\r\nSIMON key', b'9 score 0\r\nSIMON key'], 'end'),
    # Pig: the roll is the key's timing, the ms left of 32767, mod 6, plus 1: a key
    # at once rolls a 2, a wait that runs out a 1, and one that leaves 32765 a 6
    ('PIG', 'pig, then hold at 102', Timed(b'r', (b'', 0, 32767), *[(b'r', 32765, 32767)] * 17, b'h'),
     [b'PIG to 100', b'bank 0 turn 2 roll 1', b'bank 0 turn 96 roll 6', b'bank 0 turn 102 roll 2 turns\r\nPIG to 100, h=hold\r\nbank 0 turn 0 roll '], None),
    # Lights Out: the board the stir leaves, solved; in upper case, with stray keys
    # (Space toggles nothing that shows; 0 is cell p, pressed twice)
    *(('LIGHTS14', f'a stir of {k}, solved', st + keys, [first, last], 'end')
      for k, (st, keys, first, last) in ((k, lightr(k)) for k in (1, 2, 37, 50))),
    ('LIGHTS14', 'upper case, stray keys', lightr(23)[0] + b' 0' + lightr(23)[1].upper() + b'0',
     [lightr(23)[2], lightr(23)[3]], 'end'),
], 'tweet280': [
    # Reverse: seed 1 shuffles to 695723418; these eight flips sort it
    ('REVERSE', 'solve seed 1', b'\0k29536286',
     [b'Moves 0 695723418', b'YOU WIN! Moves 8'], 'end'),
    ('REVERSE', 'a key starts the next game', b'\0k29536286k', [b'YOU WIN! Moves 8\r\nREVERSE 2-9. Key\r\nMoves 0 '], None),
    # Snake: the first food is next to the start, so it grows at once
    ('SNAKE', 'eat, grow, new food', frames(N * 8 + b'.' + N * 4 + b',' + N * 30),
     [b'\x1b[1;2H*', b'\x1b[14;32H*', b'\x1b[1;2HO\x1b[1;1H \x1b[1;3HO\x1b[1;2H '], None),
    ('SNAKE', 'random steering, then a crash', frames(mash(3, b'\0' * 6 + b',.', 20000)), [b'\x1b[18;1Hscore 3', b'\x1b[18;1Hscore 4\x1b[?25h'], 'end'),
    # Mastermind: seed 64 (the key with 64 ms of the wait left) picks 4321
    ('MASTER28', 'crack 4321', seeded(64, b'1122\r3344\r5566\r1234\r4321\r'),
     [b'1122 1B1W', b'5566 0B0W', b'1234 0B4W', b'4321 4B0W 4321'], 'end'),
    ('MASTER28', 'ten misses', seeded(64, b'1111\r' * 10), [b'1111 1B0W 4321'], 'end'),
    ('MASTER28', 'a key starts the next game', seeded(64, b'1111\r' * 10) + b'k',
     [b'1111 1B0W 4321\r\nMASTERMIND: 4 digits 1-6,\r\n10 tries. Key\r\n'], None),
    # Nim 3-5-7: the nim-sum line (found by a model of the game) beats it
    ('NIM357', 'perfect play wins', b'1121111121212121', [b'2 5 6 ?', b'you win'], 'end'),
    ('NIM357', 'a key starts the next game', b'1121111121212121k', [b'you win\r\n3 5 7 ?'], None),
    ('NIM357', 'it punishes a mistake', b'11' + b'31' * 6, [b'I win'], 'end'),
    ('DUEL', 'head on, the computer swerves', N * 40, [b'\x1b[18;1HO you, X me', b'\x1b[7;18HX', b'\x1b[K LOSE\x1b[?25h'], 'end'),
    ('DUEL', 'the computer crashes', frames(b',\0,\0\0\0\0,\0\0.\0\0\0\0\0,\0\0,\0\0\0\0\0\0\0.\0\0\0,\0\0\0\0\0\0,\0\0\0.\0\0'),
     [b' WIN'], 'end'),
    # Kingdom: steady feeding lasts ten years; greedy growth is overthrown
    ('KINGDOM', 'steady ruler', kingdom(0), [b'10: pop 99', b'\r\nscore 99'], 'end'),
    ('KINGDOM', 'greedy ruler', kingdom(0.5), [b'Overthrown'], 'end'),
    ('KINGDOM', 'starve them', b'500\r', [b'Overthrown\r\nscore 99'], 'end'),
    ('KINGDOM', 'a key starts the next game', b'500\rk', [b'Overthrown\r\nscore 99\r\n1: pop 99 grain 4999 feed? '], None),
    # Tic-tac-toe: it opens in the centre; --all checks every line
    ('TICTAC', 'it wins a sloppy game', b'1739', [b'\r\n.O.', b'OOO', b' I win'], 'end'),
    ('TICTAC', 'it blocks a fork', b'2938', [b' I win'], 'end'),
    ('BLACKJCK', 'eleven hands', blackjack(1, b'hs' * 8),
     [b'$100\r\nYou QA 21\r\nMe 4KA4 19', b'$90\r\nYou 5A 16 h?\r\nMe K59 24', b'$100\r\nYou K9 19 h?8 27'], None),
    ('BLACKJCK', 'broke, then a key deals again', blackjack(1, b'h' * 30),
     [b'$10\r\nYou 2J 12 h?2 14 h?5 19 h?4 23\r\nMe 2K6 18\r\nBLACKJACK key\r\n$100\r\nYou 62'], None),
    ('COPTER', 'flap and crash', frames(b'\0\0\0k' * 30), [b'COPTER', b'CRASH! score 10'], 'end'),
    ('COPTER', 'a key starts the next game', N * 13 + b'k' + N * 13,
     [b'CRASH! score 11\r\n          |   H       |'], 'end'),
    ('BRKOUT28', 'every brick broken', breakout_clear() + N * 60, [b'\x1b[22;1H96\x1b[21;8Ho'], 'end'),
    ('BRKOUT28', 'one brick, then the ball is lost', N * 200, [b'\x1b[4;31H#', b'\x1b[17;32Ho\x1b[16;32H ', b'\x1b[22;1H1', b'\x1b[21;28Ho'], 'end'),
    ('BRKOUT28', 'the right end sends it two right', b'.' * 25 + N * 60, [b'\x1b[20;29Ho', b'\x1b[20;26H====\x1b[22;1H1\x1b[19;31Ho', b'\x1b[18;32Ho'], None),
    ('BRKOUT28', 'the right half sends it right', b'.' * 26 + N * 60, [b'\x1b[20;29Ho', b'\x1b[20;27H====\x1b[22;1H1\x1b[19;30Ho'], None),
    ('BRKOUT28', 'the left half sends it left', b'.' * 27 + N * 60, [b'\x1b[20;29Ho', b'\x1b[20;28H====\x1b[22;1H1\x1b[19;28Ho'], None),
    ('BRKOUT28', 'the left end sends it two left', b'.' * 28 + N * 60, [b'\x1b[20;29Ho', b'\x1b[20;29H====\x1b[22;1H1\x1b[19;27Ho\x1b[20;29H \x1b[20;1H\x1b[K\x1b[20;29H====\x1b[22;1H1\x1b[18;25Ho'], None),
    ('BRKOUT28', 'a key starts the next game', N * 26 + b'k' + N * 27, [b'\x1b[21;28Ho', b'\x1b[H\x1b[J\x1b[4;32H#', b'\x1b[21;28Ho'], 'end'),
    # Hangman: seed 1 picks TOGGLE, word 1 of 12; a key at once (32767) picks word 7
    ('HANGMN28', 'guess it', seeded(1, b'toggle'), [b'T_____ 0/6 ?', b'TOGGLE won'], 'end'),
    ('HANGMN28', 'six misses', seeded(1, b'zqxjvw'), [b'______ 5/6 ?', b'TOGGLE lost'], 'end'),
    ('HANGMN28', 'a key starts the next game', seeded(1, b'toggle') + b'kTHREAD',
     [b'TOGGLE won\r\nHANGMAN key\r\n______ 0/6 ?', b'THREAD won\r\nHANGMAN key'], 'end'),
    # Maze: walls hold; the shortest way out gets out, each maze with its own length
    # (the first maze's is 65, the second's 77), on the line right under the maze; a bump counts
    ('MAZE', 'walls hold', seeded(1, b'iiiillll'), [b'###############################\r\n#', b'\x1b[2;30H@'], None),
    ('MAZE', 'walk out', maze(seeded(1))[0], [b'\x1b[24;1HOut in 65 keys'], 'end'),
    *(('MAZE', what, keys, [end], 'end') for what, (keys, end) in (
        ('another maze', maze(seeded(2))),
        ('bumps count', maze(seeded(10), b'iil')))),
    # Hopper: three crossings (found by a breadth-first search over a model of it), then
    # it steps into the bottom lane and waits there to be hit
    ('HOPPER', 'three crossings, then a car',
     seeded(1, frames(N * 2 + b'lliijiiiiiliiiiii' + N + b'jiiilii' + b'i' + N * 60), key=b'\x08'),
     [b'HOPPER ijkl', b'\x1b[9;1Hscore 3\x1b[?25h'], 'end'),
    ('HOPPER', 'straight up into a car', seeded(1, frames(b'iiiiii'), key=b'\x04'), [b'\x1b[7;9H@\x1b[9;1Hscore 0\x1b[?25h'], 'end'),
    ('HOPPER', 'k stops at the bottom, j wraps', seeded(1, frames(b'k' + b'j' * 9), key=b'\x04'), [b'\x1b[8;9H@', b'\x1b[8;16H@'], None),
    # Invaders: all 32 shot (keys found by a bot that searches a few frames ahead);
    # no keys, and the formation lands; one shot takes only the lowest invader
    ('INVADERS', 'shoot them all', b'\0'.join(INVADE) + b'\0', [b'\x1b[5;1H\x1b[K\r\n\x1b[K  \x1b[20;1H\x1b[K\r\n\x1b[K                A '], 'end'),
    ('INVADERS', 'they land', N * 400, [b'\x1b[19;1H\x1b[K\r\n\x1b[K  W W W W W W W W \x1b[18;1H'], 'end'),
    ('INVADERS', 'a bomb on the ship', b',,,' + N * 60, [b'\x1b[20;1H\x1b[K\r\n\x1b[K                        A \x1b[19;1H\x1b[K\r\n\x1b[K                        * '], 'end'),
    ('INVADERS', 'a bomb beside the ship', b',,,,' + N * 40, [b'\x1b[K                      A \x1b[19;1H\x1b[K\r\n\x1b[K                        * ', b'\x1b[20;1H\x1b[K\r\n\x1b[K                      A '], None),
    ('INVADERS', 'one shot, one invader', frames(b' '), [b'\x1b[5;1H\x1b[K\r\n\x1b[K              W W W W W W W \x1b[4;1H\x1b[K\r\n\x1b[K              W W W W W W W W '], None),
    ('INVADERS', '. wraps', frames(b'.'), [b'\x1b[20;1H\x1b[K\r\n\x1b[KA '], None),
    # Chomp: wait shows while the table is worked out; 34 leaves 7 7 3 3, a lost
    # position, so it gives up at once; after 21 it leaves only the poison; 10 is not a bite, so it waits for another
    ('CHOMP', 'the winning first bite', b'34', [b'wait\x1b[H\x1b[J', b'#######\r\n#######\r\n#######\r\n#######\x1b[2;1HP I lose'], 'end'),
    ('CHOMP', 'it leaves only the poison', b'2111', [b'\x1b[H\x1b[J\r\n#\x1b[2;1HP You lose'], 'end'),
    ('CHOMP', 'a bite that takes nothing', b'1027', [b'#######\r\n######\x1b[2;1HP'], None),
    # WORDY: the key after 15 empty looks picks word 0, the first key picks word 1.
    # Guesses typed in capitals count as small letters. In the loss, the first
    # guess has three of one letter, which the word holds twice
    ('WORDY', 'a win', seeded(16, WW[1].encode() + WW[0].upper().encode(), key=b'x'),
     [b'\r\n' + WW[0].encode() + b' ' + WW[0].upper().encode() + b' ' + WW[0].encode()], 'end'),
    ('WORDY', 'a loss, and repeated letters', seeded(1, b'sassyabcdeeeeeeqqqqqzzzzzrrrrr', key=b'x'),
     [b'sassy s..S.\r\nabcde ...de\r\neeeee ..E..', b'\r\nrrrrr .R... dress'], 'end'),
    ('WORDY', 'a key starts the next game', seeded(1, b'sassyabcdeeeeeeqqqqqzzzzzrrrrr', key=b'x') + b'k',
     [b'\r\nrrrrr .R... dress\r\nWORDY\r\n'], None),
]}


def tictac_all():
    """Every legal line for the human against Tic-tac-toe: it must never lose."""
    src = open(path('tweet280', 'TICTAC'), 'rb').read()
    ends, bad = {}, []

    def dfs(keys):
        r = Play(src, keys, checked=True)
        out = r.run(900_000_000)
        if r.error or not r.waiting and not (out.endswith(b' I win') or out.endswith(b' draw')):
            bad.append(keys)
        elif not r.waiting:
            end = out[-5:]
            ends[end] = ends.get(end, 0) + 1
        else:
            board = b''.join(out.split(b'\r\n')[-3:])
            for i, c in enumerate(board):
                if c == ord('.'):
                    dfs(keys + bytes([49 + i]))
    dfs(b'')
    print(f'{"PASS" if not bad else "FAIL"}  TICTAC   every line: {ends}')
    for k in bad[:5]:
        print('      lost or broke on', k)
    return len(bad) > 0


def chomp_all():
    """Chomp's table against a Python solver: every one of the 330 positions."""
    from functools import lru_cache

    @lru_cache(None)
    def wins(rows):                         # the player to move wins (the empty board: the other ate P)
        return not any(rows) or any(not wins(tuple(min(d, c) if j >= i else d for j, d in enumerate(rows)))
                                    for i in range(4) for c in range(rows[i]))
    r = Play(open(path('tweet280', 'CHOMP'), 'rb').read(), b'', checked=True)
    r.run(200_000_000)
    h = r.r(r.cell(ord('h')))
    rows = [(a, b, c, d) for a in range(8) for b in range(a + 1) for c in range(b + 1) for d in range(c + 1)]
    bad = [p for p in rows if (r.m[h + sum(d << 3 * j for j, d in enumerate(p))] == 0) != wins(p)]
    print(f'{"PASS" if not bad else "FAIL"}  CHOMP    every position: {len(rows) - len(bad)} of {len(rows)} right')
    return len(bad) > 0


if __name__ == '__main__':
    args = sys.argv[1:]
    full = '--all' in args
    want = [a.upper() for a in args if a != '--all']
    bad = 0
    for folder, limit in LIMITS.items():
        print(f'-- games/{folder}, {limit} characters')
        for f in sorted(os.listdir(os.path.join(GAMES, folder))):
            name = f[:-4]
            if not f.endswith('.B8S') or (want and name not in want):
                continue
            n = len(open(path(folder, name), 'rb').read())
            ok = n <= limit
            bad += not ok
            print(f'{"PASS" if ok else "FAIL"}  {name:8} {n} characters')
            t = path(folder, name, '.TXT')
            ok = os.path.exists(t) and strip(open(t, 'rb').read()) == strip(open(path(folder, name), 'rb').read())
            bad += not ok
            print(f'{"PASS" if ok else "FAIL"}  {name:8} {name}.B8S is {name}.TXT stripped')
        for game, what, keys, texts, end in TESTS[folder]:
            if want and game not in want:
                continue
            r, out = play(folder, game, keys)
            r2, out2 = play(folder, game, keys, ext='.TXT') if os.path.exists(path(folder, game, '.TXT')) else (r, out)
            miss = [t for t in texts if t not in out]
            ended = not r.waiting and not r.ds or at_restart(r, open(path(folder, game), 'rb').read())
            ok = not miss and r.error is None and (ended or end != 'end') and r2.error is None and out == out2
            if out != out2:
                print('      B8S and TXT differ')
            bad += not ok
            print(f'{"PASS" if ok else "FAIL"}  {game:8} {what}')
            if r.error:
                print('      error report:', out[out.rfind(b'Err'):].decode('latin-1'))
            for t in miss:
                print('      missing:', t)
            if end == 'end' and not ended:
                print('      did not end cleanly:', 'waiting for a key' if r.waiting else f'stack {r.ds}')
    if full and (not want or 'TICTAC' in want):
        bad += tictac_all()
    if full and (not want or 'CHOMP' in want):
        bad += chomp_all()
    print('tiny games:', 'all pass' if not bad else f'{bad} FAILED')
    sys.exit(1 if bad else 0)
