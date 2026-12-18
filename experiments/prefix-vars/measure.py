"""Convert programs to prefix variables and check that they run the same.

usage: measure.py [A|B] [--tinybas]
  the tweets in both styles (a couple of minutes), or in the one named;
  --tinybas also runs TINYBAS's 21 typed sessions (about 15 minutes a style on two cores)

Each program is converted with conv.py (and written to converted/A/ or
converted/B/), run on ref.py as it is and on refp.py (RefP for A, RefB for B),
with the same keys, and the two outputs are compared. A tweet runs with three sets of keys, checked and unchecked, for a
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
from refp import RefP, RefB
from conv import convert

OUT = os.path.join(HERE, 'converted')


class TinyP(T.Tiny, RefP):
    """test_tinybas.py's typed keys, on refp.py, style A."""


class TinyB(T.Tiny, RefB):
    """And style B."""


NEW = {'A': (RefP, TinyP), 'B': (RefB, TinyB)}


def tinybas_session(job):
    """Run session k on both; return (name, same, commands old, commands new)."""
    k, style = job
    name, keys = T.SESSIONS[k]
    old = open(os.path.join(ROOT, 'programs', 'TINYBAS.B8S'), 'rb').read()
    new = convert(old, style)
    base_new, tiny_new = NEW[style]
    top, lim = T.TOPS.get(name, T.TOP), T.LOW if name.endswith('_low') else T.LIMIT
    runs = []
    for cls, base, prog in ((T.Tiny, Ref, old), (tiny_new, base_new, new)):
        # load it where its heap top at the first prompt is top, as test_tinybas.py does
        r = base(prog, b'', prog_at=0x2000, let=T.LET, linebuf=T.LB, heaplim=lim)
        r.run(T.STEPS)
        at = 0x2000 + top - r.r(r.heapcell)
        r = cls(prog, keys, prog_at=at, let=T.LET, linebuf=T.LB, heaplim=lim)
        out = r.run(T.STEPS)
        runs.append((out, r.error, T.STEPS - r.left))
    (a, ea, na), (b, eb, nb) = runs
    return name, a == b and ea == eb, na, nb


def tweets(style):
    fails = 0
    base_new = NEW[style][0]
    for d in ('tweet140', 'tweet280'):
        size_old = size_new = 0
        for f in sorted(glob.glob(os.path.join(ROOT, 'games', d, '*.B8S'))):
            old = open(f, 'rb').read()
            new = convert(old, style)
            open(os.path.join(OUT, style, os.path.basename(f)), 'wb').write(new)
            size_old += len(old)
            size_new += len(new)
            same = True
            for keys in (INP, b'5\r3\r' * 30 + b'q' * 20, b'y\r1\r2\r' * 30):
                for checked in (False, True):
                    a = Ref(old, keys, checked=checked).run(2_000_000)
                    b = base_new(new, keys, checked=checked).run(2_000_000)
                    k = min(len(a), len(b))
                    same = same and a[:k] == b[:k]
            fails += not same
            print(f'  {style} {d}/{os.path.basename(f)[:-4]:9} {len(old):4} -> {len(new):4} bytes'
                  f'  {"same" if same else "DIFFERS"}')
        print(f'{style} {d}: {size_old} -> {size_new} bytes ({100 * (size_new - size_old) / size_old:+.1f}%)')
    return fails


def tinybas(style):
    old = open(os.path.join(ROOT, 'programs', 'TINYBAS.B8S'), 'rb').read()
    new = convert(old, style)
    open(os.path.join(OUT, style, 'TINYBAS.B8S'), 'wb').write(new)
    print(f'{style} TINYBAS: {len(old)} -> {len(new)} bytes ({100 * (len(new) - len(old)) / len(old):+.1f}%)')
    fails = total_old = total_new = 0
    with Pool(2) as pool:
        for name, same, na, nb in pool.imap(tinybas_session, [(k, style) for k in range(len(T.SESSIONS))]):
            fails += not same
            total_old += na
            total_new += nb
            print(f'  {name:11} {"same" if same else "DIFFERS"}  {na:>9,} -> {nb:>9,} commands', flush=True)
    print(f'{style} TINYBAS: {total_old:,} -> {total_new:,} commands ({100 * (total_new - total_old) / total_old:+.1f}%)')
    return fails


if __name__ == '__main__':
    styles = [a for a in sys.argv[1:] if a in ('A', 'B')] or ['A', 'B']
    fails = 0
    for style in styles:
        os.makedirs(os.path.join(OUT, style), exist_ok=True)
        fails += tweets(style)
        if '--tinybas' in sys.argv:
            fails += tinybas(style)
    print('all the same' if not fails else f'{fails} DIFFER')
    sys.exit(1 if fails else 0)
