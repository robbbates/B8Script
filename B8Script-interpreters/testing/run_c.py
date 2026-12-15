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

It also checks that the Arduino example's program.h is what b8s2h.py makes
from programs/TINYBAS.B8S.

--nogames leaves out the games, the programs and Tiny BASIC. --bench measures
instead: the benchmark set of docs/benchmarks.md on the unchecked build and
on ref.py, in wall-clock time (and the x86 instructions spent in
b8s_steps() under valgrind, if it is installed); then the size of the core,
for x86-64 and, if arm-none-eabi-gcc is installed, for the Cortex-M0+.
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
# line with no CR is a line; n~? doesn't echo; a 00h byte is the end of the
# input, for good: every read after it gives 0 too, for 0?, n? and n~?
# alike; 0? never waits, so [3 never runs; n?'s rest is always 0, so a
# steady frame never waits on a pipe. (program, input, output)
PIPE = [
    (b'0?# 0i! 1( i@1+:i! 3000<) 0?# 9~?; 0?# 0?# 0?# 500?;# "no"$', b'AB12\rC', b'656667000no'),
    (b'500?#" "$#" "$ 500?#" "$#" "$ 500?#" "$#', b'AB', b'0 65 0 66 0 0'),
    (b'20 1( ? % :( :\' 0) ; : ) ; "."$ 20 1( ? % :( :\' 0) ; : ) ; "."$', b'ab', b'a.b.'),
    (b'9~?:,#1+,# 9~?:,#:1+,#2+,# 9~?# 9~?#', b'ab\rcd', b'9798991001300'),
    (b'0?# 0?# 0?# "ok"$', b'A\x03B', b'65366ok'),
    (b'1( 72~?:a!( a@,\' 1 0)( 0 0) ) "!"$', b'ab\rcd\ref', b'ace!'),
    (b'0?:(\'0?:);"."$', b'hi\x03\r\nyo', b'hi\x03\r\nyo.'),
    (b'9~?:,#', b'a\x08b\r', b'98'),
    (b'0?# 0?# 0?#', b'A\x00B', b'6500'),
    (b'500?;# 500?;# 500?;#', b'A\x00B', b'6500'),
    (b'9~?:,# 9~?# 9~?#', b'A\x00B', b'6500'),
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


# The benchmark set (docs/benchmarks.md, "How they were measured"): SIEVE for
# one iteration, PI for 100 digits, MANDEL, Tiny BASIC's session from
# run_tests.py, and scripted play of four games. The games' keys have no NUL
# before a 0?, so the seed stays 0 and every build plays the same game as ref.py:
# an emulator gives a waiting key at once, where ref.py counts an idle run for
# each NUL. ROBOTS's and TETRIS's are test_games.py's with the first NUL left
# out; REVERSI's and QUBIC's are wins found at seed 0 (a minimax player three
# moves deep, and a player that takes a win, blocks a three and otherwise
# weights its own lines), as the tests' wins are for their seeds.
TINY = (b'10 FOR I=1 TO 5\r20 PRINT I*I;" ";\r30 NEXT I\r40 PRINT\r50 IF 3>2 THEN PRINT "YES"\r'
        b'60 GOSUB 100\r70 END\r100 PRINT "SUB",RND(1),ABS(-7)\r110 RETURN\rLIST\rRUN\r'
        b'200 LET A=7*(3+4)/2\r210 PRINT A,A-50,-A\rRUN 200\rBYE\r')
QUBIC_WON = '144 124 441 111 233 312 122 121 141 143 323 414 412 222 241 211 221 231'
BENCH = [
    ('SIEVE, 1 iteration', 'programs/SIEVE.B8S', b'1\r'),
    ('PI, 100 digits', 'programs/PI.B8S', b'100\r'),
    ('MANDEL', 'programs/MANDEL.B8S', b''),
    ('Tiny BASIC, a short program', 'programs/TINYBAS.B8S', TINY),
    ('Robots, scripted play', 'games/ROBOTS.B8S', b'x' + b' t' * 40 + b'Qn'),
    ('Reversi, scripted play', 'games/REVERSI.B8S', b'xyd3f3f5f4h5h7f6g6h4h2g3f8h8d6e8b1h1f1c3a1a3b6d1c6d8a4a5a7c8b8a8n'),
    ('Qubic, scripted play', 'games/QUBIC.B8S', b'n' + b''.join(m.encode() + b'\r' for m in QUBIC_WON.split()) + b'n'),
    ('Tetris, scripted play', 'games/TETRIS.B8S',
     b'x' + b'\0' * 30 + b'a' + b'\0' * 20 + b' ' + b'\0' * 10 + b'ddddd \0' + b'\0' * 9 + b'qn'),
]


def bench(exes):
    """Each run on ref.py and on each test host: the time, the best of five;
    and with valgrind, the x86 instructions spent in b8s_steps(), which is
    the interpreter without the test host's loading and output."""
    import shutil
    root = os.path.normpath(os.path.join(here, '..', '..'))
    vg = shutil.which('valgrind')
    rows = []
    for title, path, inp in BENCH:
        prog = open(os.path.join(root, path), 'rb').read()
        t0 = time.perf_counter()
        exp = Ref(prog, inp, **PLAT).run(4_000_000_000)
        tref = time.perf_counter() - t0
        row = [title, tref]
        for exe in exes:
            best = None
            for _ in range(5):
                r = Run(exe, prog, inp, mcode=False)
                if r.run() != exp:
                    raise SystemExit(f'{title}: {exe} differs from ref.py')
                best = r.ns if best is None else min(best, r.ns)
            ins = None
            if vg:
                parts = [b'0 4000000000 0\n', b'%d %d\n' % (len(prog), len(inp)), prog, inp]
                p = subprocess.run([vg, '--tool=callgrind', '--callgrind-out-file=/dev/null',
                                    '--toggle-collect=b8s_steps', exe],
                                   input=b''.join(parts), capture_output=True)
                m = re.search(rb'Collected : (\d+)', p.stderr)
                ins = int(m.group(1)) if m else None
            row += [best / 1e9, ins]
        rows.append(row)
        print(f'{title:30} ref.py {tref:8.2f} s' + ''.join(
            f'  {os.path.basename(e)} {row[2 + 2 * k] * 1000:8.2f} ms'
            + (f' {row[3 + 2 * k] / 1e6:8.1f} M instr' if row[3 + 2 * k] else '')
            for k, e in enumerate(exes)), flush=True)
    return rows


def sizes():
    """The core's code and constant data (text) and its data (bss is the
    b8s struct, which the host allocates), for each compiler and switch."""
    import shutil, tempfile
    core = os.path.join(CDIR, 'src', 'b8s.c')
    targets = [('x86-64', 'gcc', 'size', ['-O2']), ('x86-64', 'gcc', 'size', ['-Os']),
               ('Cortex-M0+', 'arm-none-eabi-gcc', 'arm-none-eabi-size', ['-Os', '-mcpu=cortex-m0plus', '-mthumb'])]
    with tempfile.TemporaryDirectory() as d:
        for name, cc, size, flags in targets:
            if not shutil.which(cc):
                print(f'{name}: {cc} is not installed')
                continue
            got = []
            for chk in (0, 1):
                o = os.path.join(d, 'b8s.o')
                subprocess.run([cc, '-std=c99', '-fno-stack-protector', f'-DCHECKED={chk}'] + flags
                               + ['-c', '-o', o, core], check=True)
                text = int(subprocess.run([size, o], capture_output=True, text=True, check=True)
                           .stdout.splitlines()[1].split()[0])
                got.append(text)
            print(f'{name:11} {" ".join(flags):30} unchecked {got[0]:6,} bytes, checked {got[1]:6,} bytes')


def program_h():
    """The Arduino example's program.h is b8s2h.py's output for TINYBAS.B8S."""
    sys.path.insert(0, CDIR)
    import b8s2h
    src = os.path.normpath(os.path.join(here, '..', '..', 'programs', 'TINYBAS.B8S'))
    want = b8s2h.header('TINYBAS.B8S', open(src, 'rb').read())
    got = open(os.path.join(CDIR, 'examples', 'B8SSerial', 'program.h'), newline='').read()
    ok = got == want
    print(f'{"program.h":24} {"PASS" if ok else "FAILED: run b8s2h.py again (see its usage)"}')
    return 0 if ok else 1


def main():
    if '--bench' in sys.argv:
        build()
        bench([os.path.join(OUT, 'harness')] + [a for a in sys.argv[1:] if not a.startswith('-')])
        sizes()
        return
    verbose = '-v' in sys.argv
    games = '--nogames' not in sys.argv
    build()
    fails = program_h()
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

            def run(p, i, x, exe=exe):
                r = Run(exe, p, i, maxsteps=3_000_000 * x)
                return r.run(), r.ended
            fails += gamecheck.compare(name, run, gamecheck.programs_for(set()), False, RETBYTE,
                                       checked=name == 'harness-chk')
        fails += test_programs.check_builds(os.path.dirname(OUT), cpus=('c',))
        for checked in (True, False):
            fails += tinybas(checked, verbose)
    print('C:', 'all pass' if not fails else f'{fails} FAILED')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
