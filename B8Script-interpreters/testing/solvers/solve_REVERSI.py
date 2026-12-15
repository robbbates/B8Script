"""Solver for the REVERSI tests: a small minimax player in Python that reads the board
from the game's memory, and prints the keys of the game it plays.
usage: solve_REVERSI.py y|n DEPTH disc|weight [test|bench [IDLE]]
  y: you play X, n: you play O; DEPTH: how many moves it looks ahead (3 found the benchmark's win);
  disc counts discs, weight scores the cells by weight and the moves each side has;
  test starts as test_games.py does (NUL x NUL, seed 2), bench as run_c.py's BENCH does (x, seed 0);
  IDLE NULs go before each move (each one call of the idle event: the game thinks on your time)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                      # testing/
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))  # the repository
import test_games as T

PATH = os.path.join(ROOT, 'games/REVERSI.B8S')
DIRS = (-11, -10, -9, -1, 1, 9, 10, 11)
CELLS = [(i // 8 + 1) * 10 + i % 8 + 1 for i in range(64)]


def flips(b, c, p):
    out = []
    for d in DIRS:
        t, run = c + d, []
        while b[t] == 3 - p:
            run.append(t)
            t += d
        if b[t] == p and run:
            out += run
    return out


def moves(b, p):
    return [c for c in CELLS if b[c] == 0 and flips(b, c, p)]


def play_move(b, c, p):
    b = list(b)
    for t in flips(b, c, p):
        b[t] = p
    b[c] = p
    return b


W = {}
for c in CELLS:
    r, k = c // 10, c % 10
    w = 1
    if r in (1, 8) and k in (1, 8): w = 50
    elif (r in (1, 8) or k in (1, 8)): w = 3
    if r in (2, 7) and k in (2, 7): w = -8
    W[c] = w


def ev(b, me, mode):
    if mode == 'disc':
        return sum((b[c] == me) - (b[c] == 3 - me) for c in CELLS)
    s = sum(W[c] * ((b[c] == me) - (b[c] == 3 - me)) for c in CELLS)
    return s + 2 * (len(moves(b, me)) - len(moves(b, 3 - me)))


def search(b, p, me, depth, mode):
    ms = moves(b, p)
    if depth == 0:
        return ev(b, me, mode), None
    if not ms:
        if not moves(b, 3 - p):
            return 100 * sum((b[c] == me) - (b[c] == 3 - me) for c in CELLS), None
        return search(b, 3 - p, me, depth - 1, mode)[0], None
    best = None
    for c in ms:
        v = search(play_move(b, c, p), 3 - p, me, depth - 1, mode)[0]
        if best is None or ((v > best[0]) if p == me else (v < best[0])):
            best = (v, c)
    return best


def name(c):
    return 'abcdefgh'[c % 10 - 1] + str(c // 10)


def game(first, depth, mode, prefix=b'\0x\0', idle=0):
    """first 'y' (you X) or 'n'. Returns (keys, output)."""
    keys = prefix + first.encode()
    me = 1 if first == 'y' else 2
    while True:
        r, out = T.play(PATH, keys, 100_000_000)
        assert r.error is None
        cell = lambda ch: r.r(r.let + 2 * (ord(ch) - 0x41))
        if b'Play again' in out[out.rfind(b'\x1b[2J') if b'\x1b[2J' in out else 0:] and cell('x'):
            return keys, out
        b0 = cell('b')
        b = [r.m[b0 + i] for i in range(100)]
        if cell('p') != me:
            raise RuntimeError('not my turn')
        c = search(b, me, me, depth, mode)[1]
        keys += b'\0' * idle + name(c).encode()


if __name__ == '__main__':
    first, depth, mode = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    start = b'x' if len(sys.argv) > 4 and sys.argv[4] == 'bench' else b'\0x\0'
    keys, out = game(first, depth, mode, start, int(sys.argv[5]) if len(sys.argv) > 5 else 0)
    import re
    if len(sys.argv) > 5:
        print('the moves, each after IDLE NULs:', keys[len(start) + 1:].replace(b'\0', b''))
    else:
        print(keys + b'n')
    print(re.findall(rb'(?:You win|I win|A draw)[^.]*\.', out)[-1:])
