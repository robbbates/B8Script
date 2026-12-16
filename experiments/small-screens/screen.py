"""Shared by the small-screen survey: run a program on the reference
interpreter (B8Script-interpreters/testing/ref.py) with a few key scripts, and
play its output on an ANSI screen model."""
import os, sys, glob, signal
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'B8Script-interpreters', 'testing'))
from ref import Ref

# The same keys for every program: enough to get most games past their start
KEYS = [b'y12345 nswe\rabc\r3\r7\r' * 20,
        b'ijkl' * 200 + b'\r' * 20,
        b'1\r2\r3\r4\r5\r6\r7\r8\r9\r10\r' * 20,
        b' \r' * 300,
        b'nsew' * 100 + b'q\r' * 20,
        b'12\r24\rh\rs\r' * 50]
BAD = set(b'\\^_`{|}~')          # ASCII symbols the C64 has no glyph for

# Key scripts for the programs the six above don't reach, run after them, by name.
#   LIFE runs until a key comes, so it needs a run with no keys at all.
#   B8SCALC: a label, two numbers and their sum down column A, two places, then the help.
EXTRA = {'LIFE': [b''],
         'B8SCALC': [b'="Total\rk=1250\rk=300\rk=A2 A3+\r/F2/H']}

# The programs that ask for the size of their screen at the start, and the keys that
# pick the small one: they are typed before every key script, so the survey measures the
# small screen (the large one is for 80 columns). GREED: a field 30 wide. NIBBLE: speed 3,
# and cells one column wide. INVADERS: speed 3, and the field 32 columns wide.
SMALL = {'GREED': b'3', 'NIBBLE': b'31', 'INVADERS': b'33'}

# The programs that need a checked build (B8SCALC), or show more on one (EVENTS's
# third stop shows its mistakes only on a checked build). Their runs are all checked.
CHECKED = {'B8SCALC', 'EVENTS'}

def programs():
    return sorted(glob.glob(f'{ROOT}/games/*.B8S') + glob.glob(f'{ROOT}/games/tweet*/*.B8S') +
                  glob.glob(f'{ROOT}/programs/*.B8S') + glob.glob(f'{ROOT}/programs/cpm/*.B8S') +
                  glob.glob(f'{ROOT}/programs/small/*.B8S'))

class _Timeout(Exception):
    pass

def _alarm(*a):
    raise _Timeout

def runs(path, steps=4_000_000, seconds=30):
    """The output of each key script (cut off after steps, or seconds)."""
    signal.signal(signal.SIGALRM, _alarm)
    prog = open(path, 'rb').read()
    name = os.path.splitext(os.path.basename(path))[0].upper()
    for k in KEYS + EXTRA.get(name, []):
        r = Ref(prog, SMALL.get(name, b'') + k, cpm='/cpm/' in path.replace('\\', '/'), checked=name in CHECKED)
        signal.alarm(seconds)
        try:
            r.run(steps)
        except Exception:
            pass
        signal.alarm(0)
        yield bytes(r.out)

def play(out, height=30):
    """Play output on a screen model. Returns (grid, widest column, lowest row),
    the grid being {(row, col): char} as it was when the widest column was
    first written; columns and rows count from 1."""
    g = {}; r = c = 0; maxc = maxr = 0; snap = {}; i = 0; n = len(out)
    while i < n:
        b = out[i]
        if b == 27 and i + 1 < n and out[i + 1] == 0x5B:
            j = i + 2
            while j < n and not (0x40 <= out[j] <= 0x7E):
                j += 1
            if j >= n:
                break
            fin = chr(out[j]); ps = out[i + 2:j].decode('latin1')
            nums = [int(x) if x.isdigit() else 0 for x in ps.lstrip('?').split(';')] if ps else []
            arg = lambda k, d=1: nums[k] if k < len(nums) and nums[k] else d
            if fin in 'Hf': r, c = arg(0) - 1, arg(1) - 1
            elif fin == 'A': r = max(0, r - arg(0))
            elif fin == 'B': r += arg(0)
            elif fin == 'C': c += arg(0)
            elif fin == 'D': c = max(0, c - arg(0))
            elif fin == 'G': c = arg(0) - 1
            elif fin == 'J': g = {}
            elif fin == 'K': g = {k: v for k, v in g.items() if not (k[0] == r and k[1] >= c)}
            i = j + 1
            continue
        if b == 13:
            c = 0
        elif b == 10:
            r += 1
            if r >= height:          # scroll the model, but count every row written
                g = {(a - 1, k): v for (a, k), v in g.items() if a > 0}; r = height - 1
        elif b == 8:
            c = max(0, c - 1)
        elif b >= 32:
            g[(r, c)] = chr(b) if b < 127 else '?'
            if b != 32:
                maxr = max(maxr, r + 1)
                if c + 1 > maxc:
                    maxc = c + 1; snap = dict(g)
            c += 1
        i += 1
    return snap, maxc, maxr

def show(g, width=100):
    rows = max([k[0] for k in g] + [0]) + 1
    lines = [''.join(g.get((r, c), ' ') for c in range(width)).rstrip() for r in range(rows)]
    while lines and not lines[-1]:
        lines.pop()
    return '\n'.join(lines)
