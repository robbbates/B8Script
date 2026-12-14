"""Play a whole game of GREED on seed 1 (one NUL before the title key): read the field and your
start cell from the game's memory, then take the move that leaves the most moves next
(ties: the first of q w e a d z x c). usage: solve_GREED.py  -> prints keys and the final score."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                      # testing/
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))  # the repository
import test_games as t

STEP = [-73, -72, -71, -1, 1, 71, 72, 73]     # q w e a d z x c
KEYS = 'qweadzxc'

def cell(r, c): return r.r(r.let + 2 * (ord(c) - 0x41))

def start(path, nuls=1):
    r, out = t.play(path, b'\0' * nuls + b'x')
    g, p = cell(r, 'g'), cell(r, 'p')
    return list(r.m[g:g + 1584]), p

def length(g, p, k):
    o = STEP[k]; n = g[p + o]
    t_ = p
    for _ in range(n):
        t_ += o
        if g[t_] == 0: return 0
    return n

def apply(g, p, k):
    n = length(g, p, k); o = STEP[k]
    g = g[:]
    for _ in range(n):
        p += o; g[p] = 0
    return g, p, n

def moves(g, p): return [k for k in range(8) if length(g, p, k)]

def solve(path=os.path.join(ROOT, 'games/GREED.B8S')):
    g, p = start(path)
    keys = ''; score = 0
    while True:
        best = None
        for k in moves(g, p):
            g2, p2, n = apply(g, p, k)
            c = len(moves(g2, p2))
            if best is None or c > best[0]: best = (c, k, g2, p2, n)
        if best is None: return keys, score
        _, k, g, p, n = best
        keys += KEYS[k]; score += n

if __name__ == '__main__':
    k, s = solve()
    print(k, s, '%d.%d%%' % divmod(s * 5 // 7, 10), len(k))
