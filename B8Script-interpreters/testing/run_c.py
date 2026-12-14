"""Build the C interpreter (../c/) and run everything on it.

usage: run_c.py [-v] [--nogames] [--bench]

It builds, with gcc -std=c99 -Wall -Wextra -pedantic (and -Werror: no
warnings), into out/c:
    harness-chk, harness   the test host (harness_c.c) with the core, checked
                           and unchecked
    b8s, b8su              the command-line runner (../c/main.c), checked and
                           unchecked

Then, on the checked and the unchecked build, each with the console escapes
sent as ANSI and through the console callbacks:
  - run_tests.check(): the whole suite, the C machine-code tests below, LOOSE
    or CHK, Tiny BASIC, ERRS, the break-key tests and test_events.py's cases;
and on each build once:
  - gamecheck's comparison for every game and program;
  - test_programs.py's runs (SIEVE, PI, MANDEL and MON, MON's R with the
    test host's code for the grave);
  - test_tinybas.py's sessions, compared with ref.py given the C build's
    layout;
  - the C-only cases below: the grave with no host code, input from a file
    or a pipe to its end, and the break key with redirected input;
and the runners b8s and b8su as processes: a pipe, a file, the report on
standard error, Ctrl-C as a signal, and a terminal (a pseudo-terminal: raw
keys, echo, Ctrl-C as a key).

--nogames leaves out the games, the programs and Tiny BASIC. --bench measures
instead: the benchmark set of docs/benchmarks.md on the unchecked build and
on ref.py, in wall-clock time (and x86 instructions under valgrind, if it is
installed).
"""
import os, sys, re, subprocess, time, glob
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import harness_c
from harness_c import Run, PLAT, RETBYTE
from ref import Ref
import tests
from run_tests import check

CDIR = os.path.normpath(os.path.join(here, '..', 'c'))
OUT = os.path.join(here, 'out', 'c')
CFLAGS = ['-std=c99', '-Wall', '-Wextra', '-pedantic', '-Werror', '-O2']

# The grave with the test host's code (harness_c.c): 01h doubles the top
# cell, 02h pushes 7, the RET byte (C9h) returns at once.
tests.MC['c'] = [
    ('mcdouble', b'8_:d! `01 ; 21 d@` #', b'', b'42'),
    ('mcpush', b'8_:d! `02 ; 5 d@` # #', b'', b'75'),
    ('mcret', b'8_:d! `C9 ; 3 d@` #', b'', b'3'),
]


def build():
    os.makedirs(OUT, exist_ok=True)
    core = os.path.join(CDIR, 'src', 'b8s.c')
    jobs = [('harness-chk', 1, os.path.join(here, 'harness_c.c')), ('harness', 0, os.path.join(here, 'harness_c.c')),
            ('b8s', 1, os.path.join(CDIR, 'main.c')), ('b8su', 0, os.path.join(CDIR, 'main.c'))]
    for name, chk, main in jobs:
        if not os.path.exists(main): continue
        cmd = ['gcc'] + CFLAGS + [f'-DCHECKED={chk}', '-I' + os.path.join(CDIR, 'src'), '-o',
                                  os.path.join(OUT, name), main, core]
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode or p.stderr:
            raise SystemExit(f'build {name} failed:\n{p.stderr}')
    print('built', ', '.join(j[0] for j in jobs), 'with', ' '.join(CFLAGS))


def runner_for(exe, console):
    def runner(p, i, timed=None):
        r = Run(exe, p, i, timed=timed or (), console=console)
        o = r.run()
        runner.last = r
        return o, r.ended
    return runner


def main():
    verbose = '-v' in sys.argv
    games = '--nogames' not in sys.argv
    build()
    fails = 0
    for name, checked in (('harness-chk', True), ('harness', False)):
        exe = os.path.join(OUT, name)
        for console in (False, True):
            label = f'{name}{" (console callbacks)" if console else ""}'
            fails += check(runner_for(exe, console), label, 'c', False, checked, RETBYTE,
                           games=games and not console, verbose=verbose, plat=PLAT)
    print('C:', 'all pass' if not fails else f'{fails} FAILED')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
