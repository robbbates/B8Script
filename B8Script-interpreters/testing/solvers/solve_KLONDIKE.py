"""Search for a win of KLONDIKE (draw one) on a model of the game, from the deal the game makes for a seed.
usage: solve_KLONDIKE.py [seed [draw]]   prints the key string (d, or source+destination)."""
import os, sys, heapq, itertools
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                      # testing/
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))  # the repository
import test_games as T


def deal(seed, draw=b'1'):
    path=os.path.join(ROOT, 'games/KLONDIKE.B8S')
    r,out=T.play(path, b'\0'*seed+draw)
    cell=lambda c:r.r(r.let+2*(ord(c)-0x41))
    t,u,v,k=cell('t'),cell('u'),cell('v'),cell('k')
    piles=[list(r.m[t+20*p:t+20*p+p+1]) for p in range(7)]
    stock=list(r.m[k:k+24])
    return piles,stock,r,out

def red(c): return c // 13 in (1, 2)
def rank(c): return c % 13
def suit(c): return c // 13

def fits(c, pile):                       # F: may card c go on this pile
    if not pile: return rank(c) == 12
    t = pile[-1]
    return rank(c) + 1 == rank(t) and red(c) != red(t)

def moves(st, m):
    piles, v, stock, waste, f = st
    out = []
    # d
    if stock or waste:
        if not stock:
            ns = (piles, v, tuple(reversed(waste)), (), f); out.append(('d', ns))
        else:
            k = min(m, len(stock))
            ns = (piles, v, stock[:-k], waste + tuple(reversed(stock[-k:])), f)
            out.append(('d', ns))
    # sources: 0-6 piles, 7 waste; dest 0-6 or 8
    for p in range(8):
        if p == 7:
            if not waste: continue
            a = b = len(waste) - 1; src = waste
        else:
            src = piles[p]
            if not src: continue
            a, b = v[p], len(src) - 1
        for q in range(7):
            if q == p: continue
            j = -1
            for i in range(a, b + 1):
                if fits(src[i], piles[q]): j = i; break
            # the game keeps the last i that fits (deepest = smallest i): it breaks at the first
            if j < 0: continue
            if p < 7 and j == 0 and not piles[q]: continue     # a king from the bottom to an empty pile: pointless
            cards = src[j:]
            np_ = list(piles); nv = list(v)
            nw = waste
            if p == 7: nw = waste[:-1]
            else:
                np_[p] = src[:j]
                if len(np_[p]) == nv[p] and nv[p] > 0: nv[p] -= 1
            np_[q] = piles[q] + tuple(cards)
            out.append((str(p + 1 if p < 7 else 'w') + str(q + 1), (tuple(np_), tuple(nv), stock, nw, f)))
        # foundation
        top = src[b] if p < 7 or True else None
        c = src[-1]
        if p < 7: a = b = len(src) - 1
        if rank(c) == f[suit(c)]:
            nf = list(f); nf[suit(c)] += 1
            np_ = list(piles); nv = list(v); nw = waste
            if p == 7: nw = waste[:-1]
            else:
                np_[p] = src[:-1]
                if len(np_[p]) == nv[p] and nv[p] > 0: nv[p] -= 1
            out.append((('w' if p == 7 else str(p + 1)) + 'f', (tuple(np_), tuple(nv), stock, nw, tuple(nf))))
    return out

def h(st):
    piles, v, stock, waste, f = st
    return -(sum(f) * 10 + sum(7 - x for x in v) * 3 ) + len(stock) * 0.1

def solve(piles0, stock0, m, limit=3_000_000):
    st = (tuple(tuple(p) for p in piles0), tuple(range(7)), tuple(stock0), (), (0, 0, 0, 0))
    st = (tuple(tuple(p) for p in piles0), (0, 1, 2, 3, 4, 5, 6), tuple(stock0), (), (0, 0, 0, 0))
    # face down: pile p has p cards face down
    st = (st[0], (0, 1, 2, 3, 4, 5, 6), st[2], (), st[4])
    cnt = itertools.count()
    heap = [(h(st), next(cnt), st, '')]
    seen = {st}
    n = 0
    while heap and n < limit:
        _, _, s, path = heapq.heappop(heap); n += 1
        if sum(s[4]) == 52: return path
        for mv, ns in moves(s, m):
            if ns in seen: continue
            seen.add(ns)
            heapq.heappush(heap, (h(ns), next(cnt), ns, path + mv))
    return None

if __name__ == '__main__':
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    draw = sys.argv[2].encode() if len(sys.argv) > 2 else b'1'
    piles, stock, r, out = deal(seed, draw)
    path = solve(piles, stock, int(draw))
    print(path)
