"""The standard eight speed runs on one or more builds: clock counts.

usage: bench.py BUILD [BUILD...] [--json FILE] [-j N] [--runs NAME,NAME]

BUILD is a build path without extension, as build.sh makes it
(B8Script-interpreters/testing/out/z80/b8s-z80-small-gen), or a Windows .EXE.
The CPU comes from the folder (z80, 8080, 6502, 6809, win32); a name with -zp
is the 6502 zero-page build. Use the generic builds (not -cpm, not -ed).

The eight runs (docs/benchmarks.md, "How they were measured"): SIEVE for one
iteration, PI for 100 digits, MANDEL, Tiny BASIC's session from run_tests.py,
and scripted play of ROBOTS, REVERSI, QUBIC and TETRIS (the key sequences of
test_games.py). The count is clock ticks on the Z80 and 8080 (harness_z80,
`now`), cycles on the 6502 (py65's processorCycles) and the 6809 (the
harness's datasheet `cycles`), and instructions on Windows (harness_win32's
`icount`, which the harness advances 10,000 at a time). A run counts only if
the output equals ref.py's byte for byte; otherwise it is reported as
MISMATCH and its count is null in the JSON.
"""
import sys, os, re, json, argparse, multiprocessing

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
TEST = os.path.join(ROOT, 'B8Script-interpreters', 'testing')
sys.path.insert(0, TEST)

import harness_z80, harness_6502, harness_6809, harness_win32
from ref import Ref

# ---- the inputs ----
TINY = (b'10 FOR I=1 TO 5\r20 PRINT I*I;" ";\r30 NEXT I\r40 PRINT\r50 IF 3>2 THEN PRINT "YES"\r'
        b'60 GOSUB 100\r70 END\r100 PRINT "SUB",RND(1),ABS(-7)\r110 RETURN\rLIST\rRUN\r'
        b'200 LET A=7*(3+4)/2\r210 PRINT A,A-50,-A\rRUN 200\rBYE\r')           # run_tests.py check()
ROBOTS = b'x' + b' t' * 40 + b'Qn'                                           # test_games.py 'wave 2'
REVERSI = b'xyd3b6c2d1f5f3a5b1h3c7a3e1g6f1e2a4h5h7f6f8a7c4d7h1d8b8b2h2b7g7n'  # 'you win as X'
QUBIC_WON = '322 333 231 232 211 121 341 221 222 332 223 342 142 122 124 123'
QUBIC = b'n' + b''.join(m.encode() + b'\r' for m in QUBIC_WON.split()) + b'n'  # 'you win'
TETRIS = b'x' + b'\0' * 30 + b'a' + b'\0' * 20 + b' ' + b'\0' * 10 + b'ddddd \0' + b'\0' * 9 + b'qn'  # 'two pieces, quit'

RUNS = [  # name, file, input
    ('SIEVE', 'programs/SIEVE.B8S', b'1\r'),
    ('PI', 'programs/PI.B8S', b'100\r'),
    ('MANDEL', 'programs/MANDEL.B8S', b''),
    ('TINYBAS', 'programs/TINYBAS.B8S', TINY),
    ('ROBOTS', 'games/ROBOTS.B8S', ROBOTS),
    ('REVERSI', 'games/REVERSI.B8S', REVERSI),
    ('QUBIC', 'games/QUBIC.B8S', QUBIC),
    ('TETRIS', 'games/TETRIS.B8S', TETRIS),
]
NAMES = [r[0] for r in RUNS]
RET = {'6502': 0x60, '6809': 0x39, 'win32': 0xC3}


def identify(build):
    """(cpu, base path without extension) for a build argument."""
    b = os.path.abspath(build)
    if b.upper().endswith('.EXE'):
        return 'win32', b[:-4]
    cpu = os.path.basename(os.path.dirname(b))
    if cpu not in ('z80', '8080', '6502', '6809', 'win32'):
        raise SystemExit(f'{build}: cannot tell the CPU from the folder name')
    return cpu, b


def plat_of(cpu, base):
    if cpu in ('z80', '8080'):
        return harness_z80.plat(base + '.lst')
    if cpu == 'win32':
        return harness_win32.plat(base + '.map')
    sy = harness_z80.symbols(base + '.lst')
    return dict(prog_at=sy['PROG'], let=sy['LET'], linebuf=sy['LINEBUF'], heaplim=sy['HEAPLIM'] << 8)


_refs = {}


def reference(cpu, plat, name, prog, inp):
    key = (name, RET.get(cpu, 0xC9), tuple(sorted(plat.items())))
    if key not in _refs:
        _refs[key] = Ref(prog, inp, retbyte=RET.get(cpu, 0xC9), **plat).run(4_000_000_000)
    return _refs[key]


def measure(cpu, base, prog, inp):
    """(output, count, ended)"""
    if cpu in ('z80', '8080'):
        r = harness_z80.Run(base + '.hex', base + '.lst', prog, inp, cpu=cpu, maxticks=400_000_000_000)
        o = r.run()
        return o, r.now, r.ended
    if cpu == '6502':
        r = harness_6502.Run(base + '.hex', base + '.lst', prog, inp, maxsteps=8_000_000_000)
        o = r.run()
        return o, r.m.processorCycles, r.ended
    if cpu == '6809':
        r = harness_6809.Run(base + '.hex', base + '.lst', prog, inp, maxops=8_000_000_000, cycles=True)
        o = r.run()
        return o, r.cycles, r.ended
    r = harness_win32.Run(base + '.EXE', prog, inp, maxinstr=40_000_000_000)
    o = r.run()
    return o, r.icount, r.ended


def job(a):
    build, cpu, base, name, path, inp = a
    prog = open(os.path.join(ROOT, path), 'rb').read()
    plat = plat_of(cpu, base)
    exp = reference(cpu, plat, name, prog, inp)
    got, count, ended = measure(cpu, base, prog, inp)
    ok = got == exp and ended == 'exit'
    why = ''
    if not ok:
        d = next((i for i in range(min(len(got), len(exp))) if got[i] != exp[i]), min(len(got), len(exp)))
        why = f'ended={ended}, output differs at byte {d} of {len(exp)} (got {len(got)})'
    return build, name, count, ok, why


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('builds', nargs='+')
    ap.add_argument('--json', help='write {build: {run: count}} here')
    ap.add_argument('-j', type=int, default=4, help='parallel processes (default 4)')
    ap.add_argument('--runs', help='comma-separated subset of ' + ','.join(NAMES))
    a = ap.parse_args()
    want = a.runs.split(',') if a.runs else NAMES
    jobs = []
    for b in a.builds:
        cpu, base = identify(b)
        if '-cpm' in base or re.search(r'-ed(-chk)?$', base) or re.fullmatch(r'B8SU?[SF]?E', os.path.basename(base)):
            raise SystemExit(f'{b}: use generic runner builds only')
        for name, path, inp in RUNS:
            if name in want:
                jobs.append((b, cpu, base, name, path, inp))
    jobs.sort(key=lambda j: (j[3] != 'PI', j[3] != 'MANDEL'))      # the long runs first
    res = {b: {} for b in a.builds}
    bad = 0
    with multiprocessing.Pool(a.j) as pool:
        for build, name, count, ok, why in pool.imap_unordered(job, jobs):
            if ok:
                res[build][name] = count
                print(f'{build}  {name:8} {count:>16,}', flush=True)
            else:
                bad += 1
                res[build][name] = None
                print(f'*** MISMATCH *** {build}  {name:8} {count:>16,}  not counted: {why}', flush=True)
    if a.json:
        out = {b: {n: res[b].get(n) for n in NAMES if n in res[b]} for b in a.builds}
        json.dump(out, open(a.json, 'w'), indent=1)
    if bad:
        print(f'*** {bad} RUN(S) DID NOT MATCH ref.py ***')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
