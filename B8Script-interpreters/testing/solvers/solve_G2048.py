"""Find a winning key sequence for G2048 on a given seed (the number of NULs before the title key),
with a model of the game that draws the same random numbers: each move is chosen by an exact
lookahead (the model knows every tile that will come), scored by a corner-weighted board.
usage: solve_G2048.py SEED [DEPTH]  -> prints the keys (moves only) and the final score."""
import sys

def sgn(v): return v - 65536 if v >= 32768 else v
def rnd(r, n):
    r = (r * 25173 + 13849) & 0xFFFF
    s = sgn(r)
    b = int(s / 256) & 255
    return r, b % n

def slide_row(row):
    out = []; last = 0; sc = 0; win = False
    for v in row:
        if v:
            if v == last:
                out[-1] = v + 1; sc += 1 << (v + 1); win |= v + 1 == 11; last = 0
            else:
                out.append(v); last = v
    return out + [0] * (4 - len(out)), sc, win

def move(b, k):   # k: 0 a, 1 s, 2 d, 3 w ; returns (board, score, win) or None if unchanged
    rows = []
    for i in range(4):
        if k == 0: line = [b[i*4+j] for j in range(4)]
        elif k == 2: line = [b[i*4+3-j] for j in range(4)]
        elif k == 3: line = [b[j*4+i] for j in range(4)]
        else: line = [b[(3-j)*4+i] for j in range(4)]
        rows.append(slide_row(line))
    nb = [0] * 16
    for i, (row, _, _) in enumerate(rows):
        for j in range(4):
            if k == 0: nb[i*4+j] = row[j]
            elif k == 2: nb[i*4+3-j] = row[j]
            elif k == 3: nb[j*4+i] = row[j]
            else: nb[(3-j)*4+i] = row[j]
    if nb == b: return None
    return nb, sum(x[1] for x in rows), any(x[2] for x in rows)

def newtile(b, r):
    empt = [i for i in range(16) if not b[i]]
    r, m = rnd(r, len(empt))
    i = empt[m]
    r, t = rnd(r, 10)
    b = b[:]; b[i] = 2 if t == 0 else 1
    return b, r

W = [[15,14,13,12],[8,9,10,11],[7,6,5,4],[0,1,2,3]]
def heur(b):
    s = 0
    for i in range(16):
        if b[i]:
            s += (1 << b[i]) * (4 ** (W[i//4][i%4] / 4.0)) if False else (b[i] ** 3.5) * (1.0 + W[i//4][i%4] / 6.0)
    e = sum(1 for x in b if not x)
    mono = 0
    for i in range(4):
        for j in range(3):
            mono -= abs(b[i*4+j] - b[i*4+j+1]) + abs(b[j*4+i] - b[(j+1)*4+i])
    return s + 40 * e * 10 + 20 * mono * 10

def search(b, r, d):
    """best (value, move) by exact lookahead of d moves"""
    best = (-1e18, None)
    for k in range(4):
        m = move(b, k)
        if not m: continue
        nb, sc, win = m
        if win: return (1e18, k)
        nb, nr = newtile(nb, r)
        if d <= 1: v = heur(nb)
        else:
            v = search(nb, nr, d - 1)[0]
            if v <= -1e17: v = -1e17
        if v > best[0]: best = (v, k)
    if best[1] is None: return (-1e18, None)
    return best

def play(seed, depth, limit=4000):
    r = seed; b = [0] * 16
    for _ in range(2): b, r = newtile(b, r)
    keys = ''; score = 0
    for _ in range(limit):
        v, k = search(b, r, depth)
        if k is None: return None
        nb, sc, win = move(b, k)
        keys += 'asdw'[k]; score += sc
        if win: return keys, score
        b, r = newtile(nb, r)
    return None

if __name__ == '__main__':
    seed = int(sys.argv[1]); depth = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    res = play(seed, depth) if len(sys.argv) <= 3 else None
    if len(sys.argv) <= 3: print(res if res is None else (res[0], res[1], len(res[0])))


def beam(seed, width=300, limit=3000):
    """beam search over exact futures: keep the `width` best boards at each depth"""
    r = seed; b = [0] * 16
    for _ in range(2): b, r = newtile(b, r)
    states = [(b, r, '', 0)]
    for step in range(limit):
        cand = {}
        for b, r, keys, score in states:
            for k in range(4):
                m = move(b, k)
                if not m: continue
                nb, sc, win = m
                if win: return keys + 'asdw'[k], score + sc
                nb, nr = newtile(nb, r)
                key = (tuple(nb), nr)
                if key not in cand:
                    cand[key] = (heur(nb) + 0.1 * (score + sc), nb, nr, keys + 'asdw'[k], score + sc)
        if not cand: return None
        top = sorted(cand.values(), key=lambda x: -x[0])[:width]
        states = [(x[1], x[2], x[3], x[4]) for x in top]
    return None

if __name__ == '__main__' and len(sys.argv) > 3:
    print(beam(seed, int(sys.argv[3])))
