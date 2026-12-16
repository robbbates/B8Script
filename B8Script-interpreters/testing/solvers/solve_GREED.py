"""Play a whole game of GREED on seed 1 (one NUL before the size key): read the field and your
start cell from the game's memory, then take the move that leaves the most moves next
(ties: the first of q w e a d z x c). usage: solve_GREED.py [3|7]  -> prints keys and the final
score, on the narrow field (3, 30 wide) or the wide one (7, the default, 70 wide)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                      # testing/
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))  # the repository
import test_games as t

KEYS = 'qweadzxc'

def cell(r, c): return r.r(r.let + 2 * (ord(c) - 0x41))

def start(path, size, nuls=1):
    """The field, your cell and the row length w (the width and its border)."""
    r, out = t.play(path, b'\0' * nuls + size.encode())
    g, p, w = cell(r, 'g'), cell(r, 'p'), cell(r, 'w')
    return list(r.m[g:g + 22 * w]), p, w

def length(g, p, o):
    n = g[p + o]
    t_ = p
    for _ in range(n):
        t_ += o
        if g[t_] == 0: return 0
    return n

def apply(g, p, o):
    n = length(g, p, o)
    g = g[:]
    for _ in range(n):
        p += o; g[p] = 0
    return g, p, n

def solve(size='7', path=os.path.join(ROOT, 'games/GREED.B8S')):
    g, p, w = start(path, size)
    step = [-w - 1, -w, -w + 1, -1, 1, w - 1, w, w + 1]     # q w e a d z x c
    moves = lambda g, p: [k for k in range(8) if length(g, p, step[k])]
    keys = ''; score = 0
    while True:
        best = None
        for k in moves(g, p):
            g2, p2, n = apply(g, p, step[k])
            c = len(moves(g2, p2))
            if best is None or c > best[0]: best = (c, k, g2, p2, n)
        if best is None: return keys, score, 20 * (w - 2)
        _, k, g, p, n = best
        keys += KEYS[k]; score += n

if __name__ == '__main__':
    k, s, cells = solve(sys.argv[1] if len(sys.argv) > 1 else '7')
    print(k, s, '%d.%d%%' % divmod(s * 1000 // cells, 10), len(k))
