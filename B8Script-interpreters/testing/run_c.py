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


CC = b'\x03'
BRPT = rb'\r\nErr B @ \d+,\d+\r\nD:\d+:[ \-\d.]*\r\nR:\d+\r\n'

# Input from a file or a pipe, to its end (the spec, under ?): every byte is
# data, 03h too; at the end 0? and n? give 0 at once and n~? gives 0; a last
# line with no CR is a line; n~? doesn't echo; a 00h byte reads as the end
# (as the Windows builds read it, the bytes after it are read on); 0? never
# waits, so [3 never runs. (program, input, output)
PIPE = [
    (b'0?# 0i! 1( i@1+:i! 3000<) 0?# 9~?; 0?# 0?# 0?# 500?# "no"$', b'AB12\rC', b'656667000no'),
    (b'9~?:,#1+,# 9~?:,#:1+,#2+,# 9~?# 9~?#', b'ab\rcd', b'9798991001300'),
    (b'0?# 0?# 0?# "ok"$', b'A\x03B', b'65366ok'),
    (b'1( 72~?:a!( a@,\' 1 0)( 0 0) ) "!"$', b'ab\rcd\ref', b'ace!'),
    (b'0?:(\'0?:);"."$', b'hi\x03\r\nyo', b'hi\x03\r\nyo.'),
    (b'9~?:,#', b'a\x08b\r', b'98'),
    (b'0?# 0?# 0?# 0?#', b'A\x00B', b'650660'),
    (b'[3 "no"$] 0?# 0?#', b'A', b'650'),
]


def c_only(checked, verbose):
    """The cases only the C build has. Returns the number that failed."""
    exe = os.path.join(OUT, 'harness-chk' if checked else 'harness')
    fails = 0

    def ok(cond, what, got=None):
        nonlocal fails
        if not cond:
            fails += 1
            print(f'  FAIL {what}: got {got!r}')
        elif verbose:
            print('  ok', what)

    # the grave with no host code: a checked build stops with U at the grave
    # (with [0 set, [0 gets its place and code), an unchecked one drops the address
    o = Run(exe, b'1 2 "x"$ 5` #', mcode=False).run()
    ok(o == (b'x\r\nErr U @ 1,11\r\nD:3: 1 2 5\r\nR:0\r\n' if checked else b'x2'), 'the grave, no host code', o)
    if checked:
        o = Run(exe, b"[0 # 32' #] 7` ", mcode=False).run()
        ok(o == b'85 525', 'the grave, no host code, [0', o)
    for p, i, exp in PIPE:
        r = Run(exe, p, i, redirected=True)
        o = r.run()
        ok(o == exp and r.ended == 'exit', f'redirected input {p!r}', o)
    # with redirected input Ctrl-C (at the terminal) still breaks
    r = Run(exe, b'"go"$ 1( 1)', b'abc', timed=[(2, CC)], redirected=True)
    o = r.run()
    ok(re.fullmatch(b'go' + BRPT if checked else b'go', o) and r.ended == 'exit', 'Ctrl-C, input redirected', o)
    return fails


def tinybas(checked, verbose):
    """test_tinybas.py's sessions, compared with ref.py given the C build's layout."""
    import test_tinybas
    exe = os.path.join(OUT, 'harness-chk' if checked else 'harness')
    prog = open(test_tinybas.ORIG, 'rb').read()
    bad = 0
    for name, keys in test_tinybas.SESSIONS:
        exp = Ref(prog, keys, checked=checked, **PLAT).run(test_tinybas.STEPS)
        got = Run(exe, prog, keys).run()
        if got != exp:
            bad += 1
            d = next((i for i in range(min(len(got), len(exp))) if got[i] != exp[i]), min(len(got), len(exp)))
            print(f'  FAIL tinybas {name} at {d}:\n    got {got[max(0, d - 40):d + 40]!r}\n    exp {exp[max(0, d - 40):d + 40]!r}')
        elif verbose:
            print('  ok tinybas', name)
    print(f'{os.path.basename(exe):24} Tiny BASIC: {len(test_tinybas.SESSIONS)} sessions, {"PASS" if not bad else str(bad) + " FAILED"}')
    return bad


def runner_tests(checked, verbose):
    """The runner as a process: b8s or b8su."""
    import signal, tempfile, pty, termios, select
    exe = os.path.join(OUT, 'b8s' if checked else 'b8su')
    fails = 0
    tmp = tempfile.mkdtemp()

    def ok(cond, what, got=None):
        nonlocal fails
        if not cond:
            fails += 1
            print(f'  FAIL {os.path.basename(exe)}: {what}: got {got!r}')
        elif verbose:
            print('  ok', what)

    def prog(text):
        f = os.path.join(tmp, 'PROG.B8S')
        open(f, 'wb').write(text)
        return f

    # a pipe, and a file
    for p, i, exp in PIPE:
        r = subprocess.run([exe, prog(p)], input=i, capture_output=True, timeout=10)
        ok((r.stdout, r.stderr, r.returncode) == (exp, b'', 0), f'a pipe: {p!r}', (r.stdout, r.stderr))
        inf = os.path.join(tmp, 'IN')
        open(inf, 'wb').write(i)
        with open(inf, 'rb') as fi:
            r = subprocess.run([exe, prog(p)], stdin=fi, capture_output=True, timeout=10)
        ok((r.stdout, r.returncode) == (exp, 0), f'a file: {p!r}', r.stdout)
    # the program's output to standard output, the report to standard error
    r = subprocess.run([exe, prog(b'"abc"$ 1 0/')], input=b'', capture_output=True, timeout=10)
    rep = b'\r\nErr Z @ 1,11\r\nD:2: 1 0\r\nR:0\r\n'
    ok((r.stdout, r.stderr, r.returncode) == ((b'abc', rep, 1) if checked else (b'abc', b'', 0)),
       'the report on standard error', (r.stdout, r.stderr, r.returncode))
    # no file, and no such file
    r = subprocess.run([exe], capture_output=True, timeout=10)
    ok(r.returncode == 2 and r.stdout == b'' and b'usage' in r.stderr, 'no file named', r.stderr)
    r = subprocess.run([exe, os.path.join(tmp, 'NOSUCH.B8S')], capture_output=True, timeout=10)
    ok(r.returncode == 2 and r.stdout == b'', 'no such file', r.stderr)

    # Ctrl-C as a signal (the input a pipe): a loop, a wait for a key, and [1
    for p, exp, code in ((b'"go"$ 1( 1)', b'go', 1), (b'"go"$ 0?# "no"$', b'go', 1),
                         (b'[1 "B"$ 0] [2 "E"$] "go"$ 1( 1)', b'goBE', 0)):
        q = subprocess.Popen([exe, prog(p)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        o = q.stdout.read(2)
        q.send_signal(signal.SIGINT)
        out, err = q.communicate(timeout=10)
        o += out
        rep_ok = re.fullmatch(BRPT, err) if checked and code else err == b''
        ok(o == exp and rep_ok and q.returncode == code, f'Ctrl-C as a signal: {p!r}', (o, err, q.returncode))

    # a terminal: raw keys, n~?'s echo, CR as 13, LF printed as it is, Ctrl-C
    # as a key, and the terminal's settings put back at the end
    m, sl = os.openpty()
    before = termios.tcgetattr(sl)
    q = subprocess.Popen([exe, prog(b'"?/J"$ 9~?; "/;"$ 0?# 1( 1)')], stdin=sl, stdout=sl, stderr=subprocess.PIPE)

    def read_until(want, secs=5):
        got = b''
        end = time.time() + secs
        while not got.endswith(want) and time.time() < end:
            if select.select([m], [], [], 0.05)[0]:
                got += os.read(m, 1024)
        return got

    o = read_until(b'?\n')
    os.write(m, b'ab\x08c\r')
    o += read_until(b'\r\n')
    os.write(m, b'\r')
    o += read_until(b'13')
    time.sleep(0.1)
    os.write(m, CC)
    err = q.communicate(timeout=10)[1]
    after = termios.tcgetattr(sl)
    os.close(m)
    os.close(sl)
    ok(o == b'?\nab\x08c\r\n13' and (re.fullmatch(BRPT, err) if checked else err == b'') and q.returncode == 1,
       'a terminal: keys, echo, Ctrl-C', (o, err, q.returncode))
    ok(after == before, "a terminal: its settings put back", (before, after))
    print(f'{os.path.basename(exe):24} the runner: {"PASS" if not fails else str(fails) + " FAILED"}')
    return fails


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
        f = c_only(checked, verbose)
        print(f'{name:24} C only: {"PASS" if not f else str(f) + " FAILED"}')
        fails += f
        fails += runner_tests(checked, verbose)
    if games:
        import gamecheck, test_programs
        for name in ('harness-chk', 'harness'):
            exe = os.path.join(OUT, name)
            fails += gamecheck.compare(name, lambda p, i, x, exe=exe: Run(exe, p, i, maxsteps=3_000_000 * x).run(),
                                       gamecheck.programs_for(set()), False, RETBYTE)
        fails += test_programs.check_builds(os.path.dirname(OUT), cpus=('c',))
        for checked in (True, False):
            fails += tinybas(checked, verbose)
    print('C:', 'all pass' if not fails else f'{fails} FAILED')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
