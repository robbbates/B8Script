"""Convert programs to prefix variables and check that they run the same.

usage: measure.py            the tweets (a minute or so)
       measure.py --tinybas  also TINYBAS's 21 typed sessions (about 15 minutes on two cores)

Each program is converted with conv.py (and written to converted/), run on
ref.py as it is and on refp.py, with the same keys, and the two outputs are
compared. A tweet runs with three sets of keys, checked and unchecked, for a
fixed number of commands; since the converted program runs fewer commands, only
the output up to the shorter of the two is compared. TINYBAS runs every session
of test_tinybas.py, unchecked, to the end: the outputs must be equal, and the
commands each one ran are totalled.
"""
import os, sys, glob
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
TESTING = os.path.join(ROOT, 'B8Script-interpreters', 'testing')
sys.path.insert(0, TESTING)
sys.path.insert(0, HERE)
os.chdir(TESTING)
import test_tinybas as T
from ref import Ref
from gamecheck import INP
from refp import RefP
from conv import convert

OUT = os.path.join(HERE, 'converted')


class TinyP(T.Tiny, RefP):
    """test_tinybas.py's typed keys, on refp.py."""


def tinybas_session(k):
    """Run session k on both; return (name, same, commands old, commands new)."""
    name, keys = T.SESSIONS[k]
    old = open(os.path.join(ROOT, 'programs', 'TINYBAS.B8S'), 'rb').read()
    new = convert(old)
    top, lim = T.TOPS.get(name, T.TOP), T.LOW if name.endswith('_low') else T.LIMIT
    runs = []
    for cls, base, prog in ((T.Tiny, Ref, old), (TinyP, RefP, new)):
        # load it where its heap top at the first prompt is top, as test_tinybas.py does
        r = base(prog, b'', prog_at=0x2000, let=T.LET, linebuf=T.LB, heaplim=lim)
        r.run(T.STEPS)
        at = 0x2000 + top - r.r(r.heapcell)
        r = cls(prog, keys, prog_at=at, let=T.LET, linebuf=T.LB, heaplim=lim)
        out = r.run(T.STEPS)
        runs.append((out, r.error, T.STEPS - r.left))
    (a, ea, na), (b, eb, nb) = runs
    return name, a == b and ea == eb, na, nb


def tweets():
    fails = 0
    for d in ('tweet140', 'tweet280'):
        size_old = size_new = 0
        for f in sorted(glob.glob(os.path.join(ROOT, 'games', d, '*.B8S'))):
            old = open(f, 'rb').read()
            new = convert(old)
            open(os.path.join(OUT, os.path.basename(f)), 'wb').write(new)
            size_old += len(old)
            size_new += len(new)
            same = True
            for keys in (INP, b'5\r3\r' * 30 + b'q' * 20, b'y\r1\r2\r' * 30):
                for checked in (False, True):
                    a = Ref(old, keys, checked=checked).run(2_000_000)
                    b = RefP(new, keys, checked=checked).run(2_000_000)
                    k = min(len(a), len(b))
                    same = same and a[:k] == b[:k]
            fails += not same
            print(f'  {d}/{os.path.basename(f)[:-4]:9} {len(old):4} -> {len(new):4} bytes'
                  f'  {"same" if same else "DIFFERS"}')
        print(f'{d}: {size_old} -> {size_new} bytes ({100 * (size_new - size_old) / size_old:+.1f}%)')
    return fails


def tinybas():
    old = open(os.path.join(ROOT, 'programs', 'TINYBAS.B8S'), 'rb').read()
    new = convert(old)
    open(os.path.join(OUT, 'TINYBAS.B8S'), 'wb').write(new)
    print(f'TINYBAS: {len(old)} -> {len(new)} bytes ({100 * (len(new) - len(old)) / len(old):+.1f}%)')
    fails = total_old = total_new = 0
    with Pool(2) as pool:
        for name, same, na, nb in pool.imap(tinybas_session, range(len(T.SESSIONS))):
            fails += not same
            total_old += na
            total_new += nb
            print(f'  {name:11} {"same" if same else "DIFFERS"}  {na:>9,} -> {nb:>9,} commands', flush=True)
    print(f'TINYBAS: {total_old:,} -> {total_new:,} commands ({100 * (total_new - total_old) / total_old:+.1f}%)')
    return fails


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    fails = tweets()
    if '--tinybas' in sys.argv:
        fails += tinybas()
    print('all the same' if not fails else f'{fails} DIFFER')
    sys.exit(1 if fails else 0)
