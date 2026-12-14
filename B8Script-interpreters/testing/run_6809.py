"""Run the full B8Script test suite on the 6809 builds in a directory.
usage: run_6809.py DIR [-v] [-nogames]"""
import sys, os, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tests
from run_tests import check
from harness_6809 import Run
from harness_z80 import symbols

# machine-code test: double the top data cell. Entered by JSR with U at the
# top cell (big-endian): PULU D; ASLB; ROLA; PSHU D; RTS (the loader's RTS)
tests.MC['6809'] = [
    ('mcdouble', b'8_:d! `370658493606 ; 21 d@` #', b'', b'42'),
    # push a constant: LDD #7; PSHU D; RTS
    ('mcpush', b'8_:d! `CC00073606 ; d@` #', b'', b'7'),
]

d = sys.argv[1]
verbose = '-v' in sys.argv
games = '-nogames' not in sys.argv
only = [a for a in sys.argv[2:] if not a.startswith('-')]
total = 0
for hexf in sorted(glob.glob(d + '/*.hex')):
    base = hexf[:-4]
    if only and not any(o in base for o in only):
        continue
    checked = base.endswith('-chk')
    def runner(p, i, timed=None, base=base):
        r = Run(base + '.hex', base + '.lst', p, i, timed=timed or ())
        o = r.run()
        runner.last = r         # check() reads its looks
        return o, r.ended
    # the build's own addresses, so that ref.py can reproduce a checked
    # build's error reports exactly (places, the heap limit, addresses)
    sy = symbols(base + '.lst')
    plat = dict(prog_at=sy['PROG'], let=sy['LET'], linebuf=sy['LINEBUF'],
                heaplim=sy['HEAPLIM'] << 8, vcell=sy.get('VFLAGS'),
                short=bool(sy.get('SHORTR')))
    total += check(runner, os.path.basename(base), '6809', False, checked, 0x39,
                   games=games, verbose=verbose, plat=plat)
sys.exit(1 if total else 0)
