"""MINES: the mine layout of seed 1 after the first cell (7,7) is opened, read from the machine."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                      # testing/
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))  # the repository
import test_games as tg

def rows():
    prog = open(tg.GAMES + '/MINES.B8S', 'rb').read()
    r = tg.Play(prog, b'\0x ' + b'w' * 7 + b'a' * 7, checked=True); r.run(20_000_000)
    m = r.r(r.let + 2 * (ord('m') - 0x41))
    return [''.join('*' if r.m[m + (y + 1) * 18 + x + 1] > 15 else '.' for x in range(16)) for y in range(16)]

if __name__ == '__main__':
    R = rows(); print(R, sum(s.count('*') for s in R))
