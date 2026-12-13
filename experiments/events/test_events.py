"""Tests for the events trial: the cases on ref_events.py, then on the
interpreter copies, then the existing suite on the copies.

usage: test_events.py [OUTDIR] [-v] [--nosuite] [--only=TEXT]

OUTDIR holds z80/ and 6502/ folders of builds of the copies (see README.md:
build_ev.sh puts them in B8Script-interpreters/testing/out-ev). Without it,
only ref_events.py is tested.

1. Every case runs on ref_events.py; where a case gives the output it must
   print, ref_events.py's is checked against it.
2. Every case runs on every build of the copies (checked cases only on the
   checked builds, [0 being a checked build's), and must print what
   ref_events.py prints. A break report's stack lines depend on when the
   break was seen, so a B report is compared by its shape.
3. Unless --nosuite: run_tests.check() on every copy (the whole suite, Tiny
   BASIC and the break-key tests, all against ref.py: they define no
   events). One unchecked case, 'brack', used "[1" as an anonymous block;
   "[1" is an event now, so it runs with "[5" there instead.
--only=TEXT runs only the builds whose names contain TEXT (it may be given
more than once).
"""
import os, re, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.normpath(os.path.join(HERE, '..', '..', 'B8Script-interpreters', 'testing'))
sys.path.insert(0, HERE)
sys.path.insert(0, T)
from ref_events import RefEv

CC = b'\x03'
LOOP = b'0i! 1( i@1+:i! 3000<) '       # busy for 3000 loop-backs: a dozen break polls
OFF = b'1 @OFF. '                       # the break key off (@OFF: the break-off cell's address)

# (name, program, input, timed, which builds, expected output or None)
#   which: 'u' unchecked only, 'c' checked only, 'b' both
CASES = [
    # [d and the skipper
    ('skip_false', b'0( [1 "no"$ 1] [3 "no"$] "no"$ 0)( "ok"$ 0)', b'', [], 'b', b'ok'),
    ('skip_word', b'[A [2 "no"$] [0 "no"$]] "x"$', b'', [], 'b', b'x'),
    ('skip_str', b'"[3 ("$ [2 "E"$] "x"$', b'', [], 'b', b'[3 (xE'),
    ('clear', b'[2 "end"$] [2] "x"$', b'', [], 'b', b'x'),
    ('redefine', b'[2 "a"$] [2 "b"$] "x"$', b'', [], 'b', b'xb'),
    ('reserved_u', b'[5 "no"$] ; [9 ] ; "x"$', b'', [], 'u', b'x'),
    ('reserved_c', b'[5 1]', b'', [], 'c', None),
    ('reserved_c0', b'[0 # 32\' #] [7 1]', b'', [], 'c', None),
    ('space_after', b'[2 "E"$ ] [3 ] "x"$', b'', [], 'b', b'xE'),
    # [2, every ending
    ('end_nul', b'[2 "/Mbye"$] "hi"$', b'', [], 'b', b'hi\rbye'),
    ('end_top', b'[2 "E"$] "a"$ 1\\ "no"$', b'', [], 'b', b'aE'),
    ('end_inword', b'[2 "E"$] [A "a"$ 1\\ "no"$] A "b"$', b'', [], 'b', b'abE'),
    ('end_inblock', b'[2 "E"$] 1( "a"$ 1\\ "no"$ 0) "b"$', b'', [], 'b', b'abE'),
    ('end_noclose', b'[2 "E"$] "a"$ 1( 1\\ "no"$', b'', [], 'b', b'aE'),
    ('end_stacks', b'[2 + #] 5 6', b'', [], 'c', None),
    ('end_error', b'[2 "E"$] 1 0/', b'', [], 'c', None),
    ('end_errinend', b'[2 "E"$ 1 0/ "no"$] "a"$', b'', [], 'c', None),
    ('end_ctlc', b'[2 "E"$] 1( 1)', b'', [(0, CC)], 'b', None),
    ('end_cursor', b'[2 "/|"$] "/`"$ 1( 1)', b'', [(0, CC)], 'b', None),
    ('end_ctlcinend', b'[1 "no"$ 1] [2 "E"$ 1( 1)] "a"$', b'', [(2, CC)], 'b', None),
    ('end_offinend', OFF + b'[2 "E"$ 1( 1)] "a"$', b'', [(2, CC)], 'b', None),
    ('end_once', b'[2 "E"$ "/M"$] "a"$', b'', [], 'b', b'aE\r'),
    ('end_hidden', b'[2 "/|"$] "/`"$ 1( 50?; 1)', b'', [(6, CC)], 'b', None),
    # [1, break
    ('brk_go', b'[1 "B"$ 1] ' + LOOP + b'"done"$', b'', [(0, CC)], 'b', b'Bdone'),
    ('brk_flag', b'[1 "B"$ 5] ' + LOOP + b'"done"$', b'', [(0, CC)], 'b', b'Bdone'),
    ('brk_stop', b'[1 "B"$ 0] [2 "E"$] 1( 1)', b'', [(0, CC)], 'b', b'BE'),
    ('brk_twice', b'[1 "no"$ 1] [2 "E"$] 1( 1)', b'', [(0, CC + CC)], 'b', None),
    ('brk_held', b'[1 "B"$ 1] ' + LOOP + b'0?#', b'', [(0, CC + b'A')], 'b', b'B65'),
    ('brk_stack', b'7 8 [1 "B"$ 1] ' + LOOP + b'# #', b'', [(0, CC)], 'b', b'B87'),
    ('brk_calls', b'[1 "B"$ 1] [W 1n^;] 0n! 1( W W W n@ 3000<) "x"$', b'', [(0, CC)], 'b', b'Bx'),
    ('brk_again', b'[1 "B"$ 1] 0i! 1( i@1+:i! 9000<) "done"$', b'', [(0, CC), (1, CC)], 'b', b'BBdone'),
    ('brk_inbody', b'[1 "B"$ 1( 1)] [2 "E"$] 1( 1)', b'', [(0, CC), (1, CC)], 'b', None),
    ('brk_wait', b'[1 "B"$ 1] 0?#', b'', [(0, CC), (1, b'y')], 'b', b'B121'),
    ('brk_waittyped', b'[1 "B"$ 1] 0?#', b'x', [(0, CC)], 'b', b'B120'),
    ('brk_waitn', b'[1 "B"$ 1] 30000?# "x"$', b'', [(0, CC), (1, b'k')], 'b', b'B107x'),
    ('brk_waitstop', b'[1 "B"$ 0] [2 "E"$] 0?# "no"$', b'', [(0, CC)], 'b', b'BE'),
    ('brk_line', b'[1 "B"$ 1] 9~?:,# 1+,#', b'ab', [(2, CC), (3, b'cd\r')], 'b', b'abBcd99100'),
    ('brk_off', OFF + b'[1 "no"$ 1] ' + LOOP + b'0?#', b'', [(0, CC)], 'b', b'3'),
    ('brk_offwait', OFF + b'[1 "no"$ 1] 0?# 0?#', b'', [(0, CC + b'A')], 'b', b'365'),
    ('brk_clear', b'[1 "no"$ 1] [1] [2 "E"$] 1( 1)', b'', [(0, CC)], 'b', None),
    # [3, idle
    ('idle_fire', b'[3 "."$] 0?#', b'', [(3, b'k')], 'b', b'...107'),
    ('idle_count', b'0r! [3 1r^ 5=( "!"$ 0)] 0?; r@#', b'', [(1, b'k')], 'b', b'!5'),
    ('idle_typed', b'0r! [3 1r^;] 0?# r@#', b'k', [], 'b', b'1070'),
    ('idle_n', b'[3 "no"$] 5?# 1~?:,#', b'', [(1, b'z\r')], 'b', b'0z122'),
    ('idle_stack', b'7 [3 "."$] 0?# #', b'', [(2, b'k')], 'b', b'..1077'),
    ('idle_reentry', b'[3 "."$ 0?#] 0?#', b'', [(1, b'a'), (3, b'b')], 'b', b'.9798'),
    ('idle_clear', b'[3 "."$] [3] 0?#', b'k', [], 'b', b'107'),
    ('idle_selfclear', b'[3 "."$ [3]] 0?#', b'', [(3, b'k')], 'b', b'...107'),
    ('idle_brk', b'[1 "B"$ 1] [3 "."$] 0?#', b'', [(2, CC), (3, b'k')], 'b', b'..B107'),
    ('idle_inword', b'[3 "."$] [K 0?] K#', b'', [(2, b'k')], 'b', b'..107'),
    # [0, error (checked builds)
    ('err_z', b'[0 # 32\' #] 1 0/', b'', [], 'c', None),
    ('err_u', b'[0 # 32\' #] 5 X', b'', [], 'c', None),
    ('err_s', b'[0 ;; 7 #] 1 ;; "no"$', b'', [], 'c', b'7'),   # (an overrun is seen up to a character late)
    ('err_r', b'[0 # 32\' #] }', b'', [], 'c', None),
    ('err_o', b'[0 # 32\' #] 1 2!', b'', [], 'c', None),
    ('err_q', b'[0 #] "abc', b'', [], 'c', None),
    ('err_n', b'[0 #] 0( 1 2', b'', [], 'c', None),
    ('err_end', b'[0 ;; "H"$] [2 "E"$] 1 0/', b'', [], 'c', b'HE'),
    ('err_inhandler', b'[0 ;; "H"$ 1 0/] 1 0/', b'', [], 'c', None),
    ('err_once', b'[0 ;; "R"$ M] [M "x"$ 1 0/] M', b'', [], 'c', None),
    ('err_rearm', b'[H ;; "R"$ 1c^ 3<( M 0)] [M [0 H] "x"$ 1 0/] 0c! M', b'', [], 'c', b'xRxRxR'),
    ('err_brk', b'[0 "no"$] [2 "E"$] 1( 1)', b'', [(0, CC)], 'c', None),
    ('err_unchecked', b'[0 "no"$] "x"$', b'', [], 'u', b'x'),
    ('err_depth', b'[0 ;; "/M"$ 0 0 1 0/] [A 1( 1 2 3 A] A', b'', [], 'c', None),
]

# run_6502.py's machine-code tests (it is a script, so they are copied here)
MC6502 = {
    False: [('mcdouble', b'8_:d! `06022603 ; 21 d@` #', b'', b'42'),
            ('mcpush', b'20_:d! `CAA5029D0002A5039D0003A9078502A9008503 ; 5 d@` # #', b'', b'75')],
    True: [('mcdouble', b'8_:d! `16003601 ; 21 d@` #', b'', b'42'),
           ('mcpush', b'20_:d! `CACAA9079500A9009501 ; 5 d@` # #', b'', b'75')],
}

BREP = re.compile(rb'\r\nErr B @ \d+,\d+\r\nD:\d+:[ \-\d.]*\r\nR:\d+\r\n')


def norm(out):
    """A B report's stack lines depend on when the break was seen."""
    return BREP.sub(b'<B>', out)


def ref_run(prog, inp, timed, checked, plat=None, cpm=False):
    prog = with_off(prog, (plat or {}).get('let', 0x8000))
    return RefEv(prog, inp, timed=timed, checked=checked, cpm=cpm, **(plat or {})).run(20_000_000)


def with_off(prog, let):
    return prog.replace(b'@OFF', b'%d' % (let + 0x7B))


def check_ref(verbose):
    fails = 0
    for n, p, i, t, which, exp in CASES:
        for checked in ((False,) if which == 'u' else (True,) if which == 'c' else (False, True)):
            out = ref_run(p, i, t, checked)
            if exp is not None and out != exp:
                fails += 1
                print(f'  FAIL ref {n} checked={checked}: got {out!r} exp {exp!r}')
            elif verbose:
                print(f'  ok ref {n} checked={checked}: {out!r}')
    print('ref_events.py:', 'PASS' if not fails else f'{fails} FAILED')
    return fails


def builds(outdir):
    for cpu in ('z80', '6502'):
        for hexf in sorted(glob.glob(f'{outdir}/{cpu}/*.hex')):
            yield cpu, hexf[:-4]


def make_runner(cpu, base):
    import harness_z80, harness_6502
    cpm = '-cpm' in os.path.basename(base)
    if cpu == 'z80':
        def runner(p, i, timed=None):
            r = harness_z80.Run(base + '.hex', base + '.lst', p, i, mode='cpm' if cpm else 'generic',
                                timed=timed or (), maxticks=2_000_000_000)
            o = r.run()
            runner.last = r
            return o, r.ended
        plat = harness_z80.plat(base + '.lst', cpm)
    else:
        def runner(p, i, timed=None):
            r = harness_6502.Run(base + '.hex', base + '.lst', p, i, timed=timed or (), maxsteps=400_000_000)
            o = r.run()
            runner.last = r
            return o, r.ended
        sy = harness_z80.symbols(base + '.lst')
        plat = dict(prog_at=sy['PROG'], let=sy['LET'], linebuf=sy['LINEBUF'], heaplim=sy['HEAPLIM'] << 8)
    return runner, plat, cpm


def check_build(cpu, base, verbose):
    runner, plat, cpm = make_runner(cpu, base)
    checked = base.endswith('-chk')
    fails = 0
    for n, p, i, t, which, exp in CASES:
        if (which == 'u' and checked) or (which == 'c' and not checked):
            continue
        want = norm(ref_run(p, i, t, checked, plat, cpm))
        out, ended = runner(with_off(p, plat['let']), i, timed=t)
        got = norm(out)
        if got != want:
            fails += 1
            print(f'  FAIL {n}: ended={ended}\n    got {got[-160:]!r}\n    exp {want[-160:]!r}')
        elif verbose:
            print(f'  ok {n}: {got[-60:]!r} ({ended})')
    print(f'{os.path.basename(base)}: events {"PASS" if not fails else str(fails) + " FAILED"}')
    return fails


def check_suite(cpu, base, verbose):
    import tests, run_tests
    tests.LOOSE[:] = [(n, p.replace(b'[1 0#]', b'[5 0#]'), i) if n == 'brack' else (n, p, i)
                      for n, p, i in tests.LOOSE]
    runner, plat, cpm = make_runner(cpu, base)
    checked = base.endswith('-chk')
    if cpu == '6502':
        tests.MC['6502'] = MC6502['-zp' in os.path.basename(base)]
    return run_tests.check(runner, os.path.basename(base), cpu, cpm, checked,
                           0xC9 if cpu == 'z80' else 0x60, verbose=verbose, plat=plat)


if __name__ == '__main__':
    verbose = '-v' in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    total = check_ref(verbose)
    if args:
        only = [a[7:] for a in sys.argv if a.startswith('--only=')]
        for cpu, base in builds(args[0]):
            if only and not any(o in os.path.basename(base) for o in only):
                continue
            total += check_build(cpu, base, verbose)
            if '--nosuite' not in sys.argv:
                total += check_suite(cpu, base, verbose)
    sys.exit(1 if total else 0)
