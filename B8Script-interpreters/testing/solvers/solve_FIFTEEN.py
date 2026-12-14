"""Solve FIFTEEN boards read from the reference machine: BFS for the 8-puzzle, weighted A* for the 15-puzzle."""
import os, sys, heapq
from collections import deque
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                      # testing/
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))  # the repository
import test_games as tg

def board(prefix):
    prog = open(tg.GAMES + '/FIFTEEN.B8S', 'rb').read()
    r = tg.Play(prog, prefix, checked=True); r.run(20_000_000)
    cell = lambda c: r.r(r.let + 2 * (ord(c) - 0x41))
    n, b = cell('n'), cell('b')
    return n, tuple(r.m[b:b + n * n])

def moves(n, z):
    # key letter, gap step
    out = []
    v, u = divmod(z, n)
    if v < n - 1: out.append(('w', n))
    if u < n - 1: out.append(('a', 1))
    if v > 0: out.append(('s', -n))
    if u > 0: out.append(('d', -1))
    return out

def goal(n): return tuple(list(range(1, n * n)) + [0])

def bfs(n, s):
    g = goal(n); seen = {s: ''}; q = deque([s])
    while q:
        c = q.popleft()
        if c == g: return seen[c]
        z = c.index(0)
        for k, d in moves(n, z):
            l = list(c); l[z], l[z + d] = l[z + d], 0; t = tuple(l)
            if t not in seen: seen[t] = seen[c] + k; q.append(t)

def h(n, c):
    t = 0
    for i, v in enumerate(c):
        if v: t += abs((v - 1) // n - i // n) + abs((v - 1) % n - i % n)
    return t

def wastar(n, s, w=3):
    g = goal(n); seen = {s: ''}; pq = [(w * h(n, s), 0, s)]; cnt = 0
    best = {s: 0}
    while pq:
        f, gg, c = heapq.heappop(pq)
        if c == g: return seen[c]
        if gg > best.get(c, 1e9): continue
        z = c.index(0)
        for k, d in moves(n, z):
            l = list(c); l[z], l[z + d] = l[z + d], 0; t = tuple(l)
            if gg + 1 < best.get(t, 1e9):
                best[t] = gg + 1; seen[t] = seen[c] + k
                heapq.heappush(pq, (gg + 1 + w * h(n, t), gg + 1, t))

if __name__ == '__main__':
    n, s = board(tg.waited(b'x3')); print(n, s)
    k8 = bfs(n, s); print(k8, len(k8))
    n, s = board(tg.waited(b'xy')); print(n, s)
    k15 = wastar(n, s); print(k15, len(k15))
