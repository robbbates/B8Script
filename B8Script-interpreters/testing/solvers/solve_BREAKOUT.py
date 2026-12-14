"""Play BREAKOUT (seed 1) with a bot that reads the ball, the bricks and the paddle from the reference
machine's memory every frame, and writes the frames it typed as a BREAKOUT_WIN string.
usage: solve_BREAKOUT.py [path-to-BREAKOUT.B8S]     prints the string (a number is that many frames with no key)"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                      # testing/
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))  # the repository
import test_games as T

PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'games/BREAKOUT.B8S')


def sgn(v): return v - 65536 if v > 32767 else v


def flight(x, y, d, e, p, bricks):
    """The ball from (x, y) going (d, e) with a paddle at p (None: it is not there):
    the model of T. Returns (steps, bricks hit, column, d, e, bricks) at the step that reaches row 19
    (the paddle row), or None if it never does within the limit."""
    bricks = list(bricks)
    hit = 0
    for n in range(1, 400):
        i = x + d
        if i < 0 or i > 47:
            d = -d; i = x + d
        j = y + e
        if j < 0:
            e = -e; j = y + e
        if 1 < j < 8:
            a = (j - 2) * 12 + i // 4
            if bricks[a]:
                bricks[a] = 0; hit += 1; e = -e; i = x; j = y
        if j == 19 and e == 1:
            return n, hit, i, d, e, bricks, y
        x, y = i, j
    return None


def options(res):
    """The paddle positions (and the slope each gives) that catch a ball landing at column i."""
    n, hit, i, d, e, bricks, y = res
    out = []
    for p in range(0, 41, 4):
        if p <= i <= p + 7:
            out.append((p, "ABDE"[(i - p) // 2].encode()[0] - 67))
    return out


def value(x, y, d, e, bricks, depth):
    """Best (bricks knocked out) over the next `depth` landings, trying every paddle position that catches."""
    res = flight(x, y, d, e, None, bricks)
    if res is None: return 0, None
    n, hit, i, dd, ee, nb, yy = res
    best = (-1, None)
    for p, nd in options(res):
        v = hit
        if depth > 1:
            v += value(i, yy, nd, -1, nb, depth - 1)[0]
        v = v * 100 - (0 if True else 0)
        if v > best[0]: best = (v, (p, nd, n))
    return best


def play(path, depth=3, limit=40000):
    prog = open(path, 'rb').read()
    r = T.Play(prog, b'\0x', checked=True)
    r.run(20_000_000)
    cell = lambda c: sgn(r.r(r.let + 2 * (ord(c) - 0x41)))
    kk = cell('k') & 0xFFFF
    frames = []
    for fr in range(limit):
        g = cell('g')
        if g:
            break
        f, p = cell('f'), cell('p')
        x, y, d, e = cell('x'), cell('y'), cell('d'), cell('e')
        key = 0
        if not f:
            key = 32
        else:
            bricks = list(r.m[kk:kk + 72])
            for dp in range(1, 11):
                best = value(x, y, d, e, bricks, dp)
                if best[0] > 0: break
            if best[1] is not None:
                tp, nd, n = best[1]
                if tp > p: key = 100
                elif tp < p: key = 97
        frames.append(key)
        r.inp.append(key)
        r.run(20_000_000)
    return r, frames


def encode(frames):
    s, z = '', 0
    for k in frames:
        if k == 0: z += 1
        else:
            if z: s += str(z); z = 0
            s += chr(k)
    if z: s += str(z)
    return s


if __name__ == '__main__':
    t = time.time()
    r, frames = play(PATH)
    cell = lambda c: sgn(r.r(r.let + 2 * (ord(c) - 0x41)))
    print('g', cell('g'), 'score', cell('s'), 'balls', cell('l'), 'frames', len(frames), 'time', time.time() - t, file=sys.stderr)
    print(encode(frames))
