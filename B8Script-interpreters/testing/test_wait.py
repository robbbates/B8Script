"""n?'s rest, on ref.py's clock: the cases a build's harness can't time.

    python3 test_wait.py [-v]

A harness gives a key at the first looks of a wait, so on a build a key
always comes in the wait's first millisecond and rest is n (tests.py and
test_events.py check that on every build). ref.py has a clock that only n?
moves, and keys_at presses keys at a time on it, so here a key can come in
the middle of a wait:

- rest is the time that was left when the key came, never above n, and 0
  when no key came;
- the seed idiom 32767?%; keeps the time that was left;
- Ctrl-C in a wait runs [1, and the ? runs again with its whole count;
- the steady frame: over a fixed time, a burst of keys doesn't change how
  many frames there are, where a plain n? frame runs faster.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref import Ref

CC = b'\x03'

# a steady frame of 20 ms that prints a dot, and the plain frame it replaces
STEADY = b'1( 20 1( ? % :( 1k^; 0) ; : ) ; "."$ 1)'
PLAIN = b'1( 20? ; :( 1k^; 0) ; "."$ 1)'


def burst(start, end, every):
    """A key every `every` ms from start to end."""
    return [(t, b'k') for t in range(start, end, every)]


# (name, program, keys_at, until, expected output)
CASES = [
    ('rest_none', b'500?#" "$#', [], None, b'0 0'),
    ('rest_mid', b'500?#" "$#', [(123, b'x')], None, b'377 120'),
    ('rest_late', b'500?#" "$#', [(499, b'x')], None, b'1 120'),
    ('rest_after', b'500?#" "$# " "$ 500?#" "$#', [(700, b'y')], None, b'0 0 300 121'),
    ('rest_atonce', b'500?#" "$#', [(0, b'x')], None, b'500 120'),
    ('seed', b'32767?%;#', [(5000, b'a')], None, b'27767'),
    ('seed_none', b'32767?%;#', [], None, b'0'),
    ('brk_rerun', b'[1 "B"$ 1] 500?#" "$#', [(100, CC), (200, b'k')], None, b'B400 107'),
    # 1000 ms of 20 ms frames: 49 dots, the 50th frame cut off by the time
    ('steady_quiet', STEADY, [], 1000, b'.' * 49),
    ('steady_burst', STEADY, burst(5, 600, 3), 1000, b'.' * 49),
    ('plain_quiet', PLAIN, [], 1000, b'.' * 49),
]


def check(verbose=False):
    fails = 0
    for n, p, keys, until, exp in CASES:
        r = Ref(p, keys_at=keys, until=until)
        out = r.run(20_000_000)
        if out != exp:
            fails += 1
            print(f'  FAIL {n}: got {out!r} exp {exp!r}')
        elif verbose:
            print(f'  ok {n}: {out!r}')
    # a burst shortens the plain frames: more of them in the same time
    r = Ref(PLAIN, keys_at=burst(5, 600, 3), until=1000)
    out = r.run(20_000_000)
    if not (out.count(b'.') > 100 and out.strip(b'.') == b''):
        fails += 1
        print(f'  FAIL plain_burst: {len(out)} frames, expected well over 49')
    elif verbose:
        print(f'  ok plain_burst: {len(out)} frames')
    print(f'test_wait: {len(CASES) + 1} cases,', 'PASS' if not fails else f'{fails} FAILED')
    return fails


if __name__ == '__main__':
    sys.exit(1 if check('-v' in sys.argv) else 0)
