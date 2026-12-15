"""Scripted play tests for the tiny games, games/tweet140/ and games/tweet280/
(140 and 280 characters), on ref.py.

usage: test_tweets.py [--all] [NAME...]

Every game must fit its folder's limit, and its commented NAME.TXT must hold the
same code as the NAME.B8S (b8strip.py --same). Each test types a fixed key sequence at
a checked reference build, as test_games.py does (a NUL is a key that hasn't
come yet), and checks that the run prints the expected texts and stops without
an error report, on both versions, which must print exactly the same. A test
marked 'end' must also reach the end of the program,
not just run out of keys, and leave the data stack empty. --all adds the slow
checks: that Tic-tac-toe never loses (it plays every legal line against it), and
that Chomp's table matches a Python solver on all 330 positions.
See docs/tweets.md for the games themselves.
"""
import sys, os, random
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


def path(folder, game, ext='.B8S'):
    return os.path.join(GAMES, folder, game + ext)


def play(folder, game, keys, steps=200_000_000, ext='.B8S'):
    r = Play(open(path(folder, game, ext), 'rb').read(), keys, checked=True)
    return r, r.run(steps)


def simon(seed, rounds):
    """Keys for Simon: the seed key after seed-1 empty looks, then each round's
    digits (worked out with the game's own generator), then a wrong round."""
    keys, r = b'\0' * (seed - 1) + b'k', seed
    for n in range(1, rounds + 1):
        r, digits = seed, b''
        for _ in range(n):
            r = (r * 25173 + 13849) & 0xFFFF
            sr = r - 65536 if r > 32767 else r
            digits += bytes([(int(sr / 256) & 7) + 49])
        keys += b'\0' + digits
    return keys + b'\0' + b'9' * (rounds + 1)


def lights(cells):
    """Lights Out from a board that starts all on and has these cells pressed, as
    LIGHTR14 and LIGHTK stir it. Returns a solution found by chasing the lights,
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
    """LIGHTR14: the key that starts it comes after k-1 empty looks, so the stir
    makes k presses, every 8th cell mod 25, from cell 8."""
    return (N * (k - 1) + b's',) + lights([8 * i % 25 for i in range(1, k + 1)])


def lightk(key):
    """LIGHTK: the key's code c presses c cells, c, c-1 ... 1, mod 25."""
    return (bytes([key]),) + lights([c % 25 for c in range(key, 0, -1)])


def kingdom(extra):
    """Keys for Kingdom: each year feed 20 a head, plus a share of what is left
    over, reading the state from what the game printed."""
    keys = b''
    for year in range(10):
        r, out = play('tweet280', 'KINGDOM', keys)
        if not r.waiting:
            break
        words = out.split(b'\r\n')[-1].split()
        pop, grain = int(words[2]), int(words[4])
        need = pop * 20
        keys += str(need + int((grain - need) * extra) if grain > need else grain).encode() + b'\r'
    return keys


def maze(seed, bumps=b''):
    """Keys for Maze: the seed key, any bumps (keys that hit a wall), then the
    shortest way out from place 78, found by a breadth-first search of the maze as
    the game printed it. Returns the keys and the message the game should end with."""
    from collections import deque
    r, out = play('tweet280', 'MAZE', seed)
    top = out.index(b'\x1b[H\x1b[J') + 6
    m = out[top:top + 19 * 41]
    prev, todo = {78: None}, deque([78])
    while todo:
        a = todo.popleft()
        for step, key in ((1, b'l'), (-1, b'j'), (41, b'k'), (-41, b'i')):
            b = a + step
            if 0 <= b < len(m) and m[b] == 32 and b not in prev:
                prev[b] = (a, key)
                todo.append(b)
    keys, a = b'', 697
    while prev[a]:
        a, key = prev[a]
        keys = key + keys
    return seed + bumps + keys, b'\x1b[21;1HOut in %d keys' % (len(bumps) + len(keys))


def mash(seed, keys, n):
    rnd = random.Random(seed)
    return bytes(rnd.choice(keys) for _ in range(n))


def wordy_words():
    """WORDY's 16 words, decoded from its string by wordy.py."""
    from wordy import decode
    return decode(open(path('tweet280', 'WORDY'), 'rb').read().split(b'"')[1].decode())


N = b'\0'
WW = wordy_words()
TESTS = {'tweet140': [
    # Hurkle: after 21 empty looks the target is column 3, row 2
    ('HURKLE', 'find the Hurkle', N * 21 + b'k32', [b'32 WIN'], 'end'),
    ('HURKLE', 'a hit on the fifth guess wins', N * 21 + b'k0009952232',
     [b'22E\n32 WIN'], 'end'),
    ('HURKLE', 'five misses reveal its place', N * 21 + b'k0009952233',
     [b"00SE\n09NE\n95NW\n22E\n33N\nIt was 32"], 'end'),
    # Hurkle: a long wait (past 32767 looks) still hides it on the grid
    ('HURKLE', 'a long wait stays on the grid', N * 32790 + b'k0000000000',
     [b"00SE\n00SE\n00SE\n00SE\n00SE\nIt was 29"], 'end'),
    # Hi-Lo: the key after three empty looks picks 4; binary search finds it
    ('HILO', 'binary search wins', b'\0\0\0k64\r32\r16\r8\r4\r', [b'64>', b'4= WIN'], 'end'),
    ('HILO', 'seven misses lose', b'k100\r50\r25\r12\r6\r3\r2\r', [b'2> was 1'], 'end'),
    # Lander: free fall, then a suicide burn (found by search over every burn)
    ('LANDER', 'suicide burn lands', b'0' * 21 + b'99998999996', [b'h1000 v0 f99 ?0', b'?6 v1 LANDED'], 'end'),
    ('LANDER', 'no burn crashes', b'0' * 30, [b'CRASH'], 'end'),
    # Nim: start 24. Taking 3 leaves 21 (1 mod 4), and the player keeps it there
    ('NIM', 'perfect play wins', b'\0\0\0k3333333', [b'24 take 3, I 1', b'I lose'], 'end'),
    ('NIM', 'start 21 loses', b'k3333333333', [b'21 take 3', b'you lose'], 'end'),
    ('REFLEX', 'early and on time', b'k' + N * 8 + b'x' + N * 6 + b'yzk' + N * 51 + b'a',
     [b'GO! 7', b'early', b'GO! 50', b'total 2060'], 'end'),
    # Ski: nobody steers, so the course drifts into the skier
    ('SKI', 'drift into a wall', N * 300, [b'|V       |\r\n87'], 'end'),
    ('SKI', 'j steers left', b'\0\0j', [b'          |   V    |\r\n          |  V     |'], None),
    # Rock paper scissors: the AI learns a cycle; beating its prediction wins. Its
    # table starts at 0, so it expects rock and plays paper until it learns
    ('RPS', 'it learns 1 2 3', b'1231231231231231231231', [b' -5'], 'end'),
    ('RPS', 'beat its prediction', b'33323', [b'? SP 1', b'? SP 5'], 'end'),
    ('SIMON', 'eight rounds', simon(7, 8), [b'88544163', b'score 8'], 'end'),
    # Pig: the roll is the key's timing mod 6; five empty looks roll a 1
    ('PIG', 'pig, then hold at 102', b'r' + N * 5 + b'r' + (N * 4 + b'r') * 17 + b'h',
     [b'PIG to 100', b'0+2 1', b'0+96 6', b'2 turns'], 'end'),
    ('TRON', 'turn into its own trail', N * 5 + b'.' + N * 20 + b',' + N * 3 + b',' + N * 3 + b',' + N * 5,
     [b'\x1b[9;10HO', b'\x1b[1;14HO', b'\x1b[18;1Hscore 21\x1b[?25h'], 'end'),
    # Lights Out: the 15-press solution of the all-on board, in both cases
    ('LIGHTS14', 'solve it', b'abfgijmnoqrsvwy', [b'\x1b[1;1HA\x1b[1;2HB', b'\x1b[1;1Ha', b'\x1b[5;5Hy 15'], 'end'),
    ('LIGHTS14', 'upper case, stray keys', b' 0ABFGIJMNOQRSVWY0', [b'\x1b[5;5Hy 18'], 'end'),
    # LIGHTR14 and LIGHTK: the board their stir leaves, solved; in upper case, with
    # stray keys (Space toggles nothing that shows; 0 is cell p, pressed twice)
    *(('LIGHTR14', f'a stir of {k}, solved', st + keys, [first, last], 'end')
      for k, (st, keys, first, last) in ((k, lightr(k)) for k in (1, 2, 37, 50))),
    ('LIGHTR14', 'upper case, stray keys', lightr(23)[0] + b' 0' + lightr(23)[1].upper() + b'0',
     [lightr(23)[2], lightr(23)[3]], 'end'),
    *(('LIGHTK', f'key {chr(c)!r}, solved', st + keys, [first, last], 'end')
      for c, (st, keys, first, last) in ((c, lightk(c)) for c in b' 0Aaqz~')),
    ('LIGHTK', 'upper case, stray keys', lightk(113)[0] + b' 0' + lightk(113)[1].upper() + b'0',
     [lightk(113)[2], lightk(113)[3]], 'end'),
], 'tweet280': [
    # Reverse: seed 1 shuffles to 695723418; these eight flips sort it
    ('REVERSE', 'solve seed 1', b'\0k29536286',
     [b'Moves 0 695723418', b'YOU WIN! Moves 8'], 'end'),
    # Snake: the first food is next to the start, so it grows at once
    ('SNAKE', 'eat, grow, new food', N * 8 + b'.' + N * 4 + b',' + N * 30,
     [b'\x1b[1;2H*', b'\x1b[7;64H*', b'\x1b[1;2HO\x1b[1;1H \x1b[1;3HO\x1b[1;2H '], None),
    ('SNAKE', 'random steering, then a crash', mash(3, b'\0' * 6 + b',.', 20000), [b'\x1b[18;1Hscore 3', b'\x1b[18;1Hscore 4\x1b[?25h'], 'end'),
    # Mastermind: seed 64 (63 empty looks, then the key) picks 4321
    ('MASTER28', 'crack 4321', N * 63 + b'k1122\r3344\r5566\r1234\r4321\r',
     [b'1122 1B1W', b'5566 0B0W', b'1234 0B4W', b'4321 4B0W 4321'], 'end'),
    ('MASTER28', 'ten misses', N * 63 + b'k' + b'1111\r' * 10, [b'1111 1B0W 4321'], 'end'),
    # Nim 3-5-7: the nim-sum line (found by a model of the game) beats it
    ('NIM357', 'perfect play wins', b'1121111121212121', [b'2 5 6 ?', b'you win'], 'end'),
    ('NIM357', 'it punishes a mistake', b'11' + b'31' * 10, [b'I win'], 'end'),
    ('DUEL', 'head on, the computer swerves', N * 40, [b'\x1b[18;1HO you, X me', b'\x1b[7;28HX', b'\x1b[K LOSE\x1b[?25h'], 'end'),
    ('DUEL', 'the computer crashes', b',\0,\0\0\0\0,\0\0.\0\0\0\0\0,\0\0,\0\0\0\0\0\0\0.\0\0\0,\0\0\0\0\0\0,\0\0\0.\0\0',
     [b' WIN'], 'end'),
    # Kingdom: steady feeding lasts ten years; greedy growth is overthrown
    ('KINGDOM', 'steady ruler', kingdom(0), [b'10: pop 99', b'\r\nscore 99'], 'end'),
    ('KINGDOM', 'greedy ruler', kingdom(0.5), [b'Overthrown'], 'end'),
    ('KINGDOM', 'starve them', b'500\r', [b'Overthrown\r\nscore 99'], 'end'),
    # Tic-tac-toe: it opens in the centre; --all checks every line
    ('TICTAC', 'it wins a sloppy game', b'1739', [b'\r\n.O.', b'OOO', b' I win'], 'end'),
    ('TICTAC', 'it blocks a fork', b'2938', [b' I win'], 'end'),
    ('BLACKJCK', 'eleven hands', b'k' + b'hs' * 8,
     [b'$100 You QA 21 Me 4KA4 19', b'$90 You 5A 16 h? Me K59 24', b'$100 You K9 19 h?8 27'], None),
    ('COPTER', 'flap and crash', b'\0\0\0k' * 30, [b'COPTER', b'CRASH! score 10'], 'end'),
    ('BRKOUT28', 'one brick, then the ball is lost', N * 200, [b'\x1b[4;31H#', b'\x1b[21;', b'\x1b[22;1Hscore 1'], 'end'),
    ('HANGMN28', 'guess it', b'kbinary', [b'B_____ 0/6 ?', b'BINARY won'], 'end'),
    ('HANGMN28', 'six misses', b'kzqxjvw', [b'______ 5/6 ?', b'BINARY lost'], 'end'),
    # Maze: walls hold; the shortest way out gets out, each maze with its own length
    # (the first maze's is 113, where the binary tree's was always 53); a bump counts
    ('MAZE', 'walls hold', b'kiiiillll', [b'#######################################\r\n#', b'\x1b[2;38H@'], None),
    ('MAZE', 'walk out', maze(b'k')[0], [b'\x1b[21;1HOut in 113 keys'], 'end'),
    *(('MAZE', what, keys, [end], 'end') for what, (keys, end) in (
        ('another maze', maze(N * 5 + b'k')),
        ('bumps count', maze(N * 9 + b'k', b'iil')))),
    # Hopper: three crossings (found by a bot that looks two frames ahead), then
    # it steps into the bottom lane and waits there to be hit
    ('HOPPER', 'three crossings, then a car',
     N * 7 + b'ki' + N * 5 + b'iiiii' + N * 5 + b'i' + N * 4 + b'ii' + N * 2 + b'iiiii' + N * 6 + b'iiii' + b'i' + N * 60,
     [b'HOPPER ijkl', b'\x1b[9;1Hscore 3\x1b[?25h'], 'end'),
    ('HOPPER', 'straight up into a car', b'\0\0\0kiiiiii', [b'\x1b[7;9H@\x1b[9;1Hscore 0\x1b[?25h'], 'end'),
    ('HOPPER', 'k stops at the bottom, j wraps', b'\0\0\0kk' + b'j' * 9, [b'\x1b[8;9H@', b'\x1b[8;16H@'], None),
    # Invaders: all 32 shot (keys found by a bot that searches a few frames ahead);
    # no keys, and the formation lands; one shot takes only the lowest invader
    ('INVADERS', 'shoot them all', b'k' + b'          l                 l      jj       l ', [b'INVADERS jl', b'A 0 left\x1b[?25h'], 'end'),
    ('INVADERS', 'they land', b'k' + N * 200, [b'W W W W W W W W \x1b[20;1H', b'A 32 left\x1b[?25h'], 'end'),
    ('INVADERS', 'one shot, one invader', b'k ', [b'\x1b[5;1H\x1b[K\r\n\x1b[K      W W W   W W W W \x1b[4;1H\x1b[K\r\n\x1b[K      W W W W W W W W '], None),
    ('INVADERS', 'j wraps', b'k' + b'j' * 8, [b'\x1b[K                              A '], None),
    # Chomp: wait shows while the table is worked out; 34 leaves 7 7 3 3, a lost position, so it gives up at once; after 21
    # it leaves only the poison; 10 is not a bite, so it waits for another
    ('CHOMP', 'the winning first bite', b'34', [b'wait\x1b[H\x1b[J', b'#######\r\n#######\r\n#######\r\n#######\x1b[2;1HP I lose'], 'end'),
    ('CHOMP', 'it leaves only the poison', b'2111', [b'\x1b[H\x1b[J\r\n#\x1b[2;1HP You lose'], 'end'),
    ('CHOMP', 'a bite that takes nothing', b'1027', [b'#######\r\n######\x1b[2;1HP'], None),
    # WORDY: the key after 15 empty looks picks word 0, the first key picks word 1.
    # Guesses typed in capitals count as small letters. In the loss, the first
    # guess has three of one letter, which the word holds twice
    ('WORDY', 'a win', N * 15 + b'x' + WW[1].encode() + WW[0].upper().encode(),
     [b'\r\n' + WW[0].encode() + b' ' + WW[0].upper().encode() + b' ' + WW[0].encode()], 'end'),
    ('WORDY', 'a loss, and repeated letters', b'x' + b'sassyabcdeeeeeeqqqqqzzzzzrrrrr',
     [b'sassy s..S.\r\nabcde ...de\r\neeeee ..E..', b'\r\nrrrrr .R... dress'], 'end'),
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
            ended = not r.waiting and not r.ds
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
