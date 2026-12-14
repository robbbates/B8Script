"""MAZE3D: the shortest way out (forward and turns only: fewest steps, then fewest keys), by a search on the maze read from the machine."""
import os, sys, heapq
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                      # testing/
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))  # the repository
import test_games as tg

def solve(size):
    prog = open(tg.GAMES + '/MAZE3D.B8S', 'rb').read()
    r = tg.Play(prog, b'\0' + str(size).encode(), checked=True); r.run(20_000_000)
    c = lambda ch: r.r(r.let + 2 * (ord(ch) - 0x41))
    w, p, x, f, t = c('w'), c('p'), c('x'), c('f'), c('t')
    step = [r.r(t + 2 * i) for i in range(4)]
    step = [s - 65536 if s > 32767 else s for s in step]
    solid = lambda a: r.m[a] == 1
    start = (p, f & 3)
    best = {start: (0, 0)}; pq = [((0, 0), start, '')]
    while pq:
        cost, (pp, ff), ks = heapq.heappop(pq)
        if best[(pp, ff)] != cost: continue
        if pp == x: return ks, cost[0]
        for key, d in (('i', ff),):
            d &= 3
            if not solid(pp + step[d]):
                s = ((pp + 2 * step[d]), ff); nc = (cost[0] + 1, cost[1] + 1)
                if nc < best.get(s, (1e9, 0)): best[s] = nc; heapq.heappush(pq, (nc, s, ks + key))
        for key, nf in (('j', (ff + 1) & 3), ('l', (ff + 3) & 3)):
            s = (pp, nf); nc = (cost[0], cost[1] + 1)
            if nc < best.get(s, (1e9, 0)): best[s] = nc; heapq.heappush(pq, (nc, s, ks + key))

if __name__ == '__main__':
    for z in (1, 3):
        k, n = solve(z); print(z, repr(k), n, len(k))
