"""A Qubic player for seed 0 (no NUL before the first key), for the bench:
takes a win, blocks a line of three, otherwise plays where it has most of its
own lines (lines it alone holds), first such cell on a tie. Reads the cube from
the game's memory after each of its replies. usage: solve_QUBIC.py y|n"""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                      # testing/
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))  # the repository
import test_games as T
PATH = os.path.join(ROOT, 'games/QUBIC.B8S')

LINES = []
for a in range(64):
    for d in [(dl, dr, dc) for dl in (-1, 0, 1) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if (dl, dr, dc) != (0, 0, 0)]:
        l, r, c = a // 16, a // 4 % 4, a % 4
        cells = [((l + k * d[0]) * 16 + (r + k * d[1]) * 4 + c + k * d[2]) for k in range(4)
                 if 0 <= l + k * d[0] < 4 and 0 <= r + k * d[1] < 4 and 0 <= c + k * d[2] < 4]
        if len(cells) == 4 and tuple(sorted(cells)) not in LINES:
            LINES.append(tuple(sorted(cells)))
assert len(LINES) == 76


def pick(b, me):
    you = 3 - me
    empty = [i for i in range(64) if b[i] == 0]
    for who in (me, you):                               # a win, then a block
        for ln in LINES:
            v = [b[i] for i in ln]
            if v.count(who) == 3 and v.count(0) == 1:
                return ln[v.index(0)]
    return max(empty, key=lambda i: sum(1 for ln in LINES if i in ln and all(b[j] in (0, me) for j in ln)))


def cellname(i):
    return '%d%d%d' % (i // 16 + 1, i // 4 % 4 + 1, i % 4 + 1)


def game(first):
    keys = first.encode()
    while True:
        r, out = T.play(PATH, keys)
        assert r.error is None
        if b'Play again' in out:
            return keys + b'n', out
        b0 = r.r(r.let + 2 * (ord('b') - 0x41))
        b = [r.m[b0 + i] for i in range(64)]
        keys += cellname(pick(b, 1)).encode() + b'\r'


if __name__ == '__main__':
    keys, out = game(sys.argv[1] if len(sys.argv) > 1 else 'n')
    print(keys)
    print(re.findall(rb'You win!|I win!|draw', out)[-1:], len(re.findall(rb'taken', out)))
