"""LIGHTS: three levels, each solved with the fewest presses (best of the 4 solutions the chase gives:
the first row has 32 choices, the chase down the rows keeps those that end dark), read from the machine.
usage: solve_LIGHTS.py [SEED]   (the number of NULs before the title key; the test uses 4)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                      # testing/
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))  # the repository
import test_games as tg

def grid(keys):
    prog = open(tg.GAMES + '/LIGHTS.B8S', 'rb').read()
    r = tg.Play(prog, keys, checked=True); r.run(20_000_000)
    g = r.r(r.let + 2 * (ord('g') - 0x41))
    return [r.r(g + 2 * j) for j in range(1, 6)], r

def press(rows, x, y):
    for yy, m in ((y - 1, 1 << x), (y + 1, 1 << x), (y, 7 << x >> 1 & 31)):
        if 0 <= yy < 5: rows[yy] ^= m

def best(rows):
    sols = []
    for first in range(32):
        rs = list(rows); pr = []
        for x in range(5):
            if first >> x & 1: press(rs, x, 0); pr.append((x, 0))
        for y in range(1, 5):
            for x in range(5):
                if rs[y - 1] >> x & 1: press(rs, x, y); pr.append((x, y))
        if not any(rs): sols.append(pr)
    return min(sols, key=len)

def path(pr):
    cx, cy, k = 2, 2, ''
    for x, y in sorted(pr, key=lambda p: (p[1], p[0] if p[1] % 2 == 0 else -p[0])):
        k += 'd' * (x - cx) + 'a' * (cx - x) + 's' * (y - cy) + 'w' * (cy - y)
        cx, cy = x, y
        k += ' '
    return k

if __name__ == '__main__':
    keys = b'\0' * (int(sys.argv[1]) if len(sys.argv) > 1 else 4) + b'x'
    for lv in (1, 2, 3):
        rows, r = grid(keys)
        pr = best(rows); print(lv, rows, len(pr), path(pr))
        keys += path(pr).encode()
        if lv < 3: keys += b'\0y'
    print(keys)
    rows, r = grid(keys); print(rows, r.error)
