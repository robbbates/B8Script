"""The events, the newline escape /; and the two system cells (the heap limit
and the version-and-flags cell): cases for every build, and for ref.py.

    python3 test_events.py [-v]      the cases on ref.py (and their expected outputs)

run_tests.check() runs every case on each build (the checked cases on checked
builds only: [0 is a checked build's) and compares its output with ref.py's.
A break report's stack lines depend on when the break was seen, so a B
report is compared by its shape.

check_guard() runs the events on a full return stack: at the 64 entries
every build holds, each event runs as usual (compared with ref.py); on a
checked build filled to its own limit, the three entries a body starts with
must be caught as R at the next check, and the program's words must survive.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref import Ref

CC = b'\x03'
LOOP = b'0i! 1( i@1+:i! 3000<) '       # busy for 3000 loop-backs: a dozen break polls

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
    ('end_once', b'[2 "E"$ "/M"$] "a"$', b'', [], 'b', b'aE\r'),
    ('end_hidden', b'[2 "/|"$] "/`"$ 1( 50?;; 1)', b'', [(6, CC)], 'b', None),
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
    ('brk_waitn', b'[1 "B"$ 1] 30000?#" "$# "x"$', b'', [(0, CC), (1, b'k')], 'b', b'B30000 107x'),
    # n?'s rest: a held key comes at once, so the whole count is left
    ('rest_held', LOOP + b'500?#" "$#', b'', [(0, b'A')], 'b', b'500 65'),
    ('rest_pressed', b'"x"$ 25000?#" "$# 0?#', b'', [(1, b'pq')], 'b', b'x25000 112113'),
    ('brk_waitstop', b'[1 "B"$ 0] [2 "E"$] 0?# "no"$', b'', [(0, CC)], 'b', b'BE'),
    ('brk_line', b'[1 "B"$ 1] 9~?:,# 1+,#', b'ab', [(2, CC), (3, b'cd\r')], 'b', b'abBcd99100'),
    ('brk_clear', b'[1 "no"$ 1] [1] [2 "E"$] 1( 1)', b'', [(0, CC)], 'b', None),
    # [3, idle
    ('idle_fire', b'[3 "."$] 0?#', b'', [(3, b'k')], 'b', b'...107'),
    ('idle_count', b'0r! [3 1r^ 5=( "!"$ 0)] 0?; r@#', b'', [(1, b'k')], 'b', b'!5'),
    ('idle_typed', b'0r! [3 1r^;] 0?# r@#', b'k', [], 'b', b'1070'),
    ('idle_n', b'[3 "no"$] 5?;# 1~?:,#', b'', [(1, b'z\r')], 'b', b'0z122'),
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
    ('err_stays', b'[0 ;; "R"$ 1c^ 3<( M 0)] [M "x"$ 1 0/] 0c! M', b'', [], 'c', b'xRxRxR'),
    ('err_inword', b'[0 ;; "H"$ 1c^ 3<( W 0)] [W 1 0/] 0c! W', b'', [], 'c', b'HHH'),
    ('err_redefine', b'[H ;; "R"$ 1c^ 3<( M 0)] [M [0 H] "x"$ 1 0/] 0c! M', b'', [], 'c', b'xRxRxR'),
    ('err_clear', b'[0 ;; "R"$ [0] M] [M "x"$ 1 0/] M', b'', [], 'c', None),
    ('err_brk', b'[0 "no"$] [2 "E"$] 1( 1)', b'', [(0, CC)], 'c', None),
    ('err_lastchar', b'[0 ;; "H"$ 1 0 /] 1 0/', b'', [], 'c', None),
    ('err_unchecked', b'[0 "no"$] "x"$', b'', [], 'u', b'x'),
    # a skip that failed, skipped again after [0 (base and fast builds cache skips)
    ('err_skipagain', b'[G a@{] [0 ;; "E"$ 1c^ 3<( G 0)] 0c! "x"7+a! 0( 1 2', b'', [], 'c', b'EEE'),
    ('err_skipagain2', b'[G a@{] [0 ;; "E"$ 1c^ 3<( G 0)] 0c! "x"7+a! 0( 1 ] 2)', b'', [], 'c', b'EEE'),
    ('err_skipagain3', b'[G a@{] [0 ;; "E"$ 1c^ 3<( G 0)] 0c! "x"7+a! 0[ 1 ) 2]', b'', [], 'c', b'EEE'),
    ('err_depth', b'[0 ;; "/M"$ 0 0 1 0/] [A 1( 1 2 3 A] A', b'', [], 'c', None),
    # the newline escape
    ('newline', b'"a/;b/;"$ "/;"$', b'', [], 'b', b'a\r\nb\r\n\r\n'),
    ('newline_mix', b'"/;//;/;/"/M/J"$', b'', [], 'b', b'\r\n/;\r\n"\r\n'),
    ('newline_skip', b'0( "/;)" 0)( "x/;"$ 0)', b'', [], 'b', b'x\r\n'),
    # the heap limit in the first heap cell: the limit, and the bytes left
    ('heapcell', b'0_@#', b'', [], 'b', None),
    ('heapcell_left', b'0_@ 0_ - #', b'', [], 'b', None),
    ('heapcell_word', b'[L 0_@] L #', b'', [], 'b', None),
    # the version-and-flags cell beside it (its value is the build's: see run_tests.vcell)
    ('vcell', b'0_2+@#', b'', [], 'b', None),
    ('vcell_keep', b'0_@l! 0_2+@v! 4_ 20_; :@ l@=# 2+@ v@=#', b'', [], 'b', b'-1-1'),
    ('vcell_word', b'[L 0_2+@] 1_; L #', b'', [], 'b', None),
    # at the 64 return-stack entries every build holds, each event runs as usual
    ('full_brk', b'[1 "B"$ 1] ' + b'1{' * 63 + b'"x"$ ' + LOOP + b'"done"$', b'', [(1, CC)], 'b', b'xBdone'),
    ('full_idle', b'[3 "."$] ' + b'1{' * 64 + b'0?#', b'', [(3, b'k')], 'b', b'...107'),
    ('full_end', b'[2 "E"$] ' + b'1{' * 64 + b'"x"$', b'', [], 'b', b'xE'),
    ('full_err', b'[0 ;; "H"$] ' + b'1{' * 64 + b'1 0/', b'', [], 'c', b'H'),
]

BREP = re.compile(rb'\r\nErr B @ \d+,\d+\r\nD:\d+:[ \-\d.]*\r\nR:\d+\r\n|\r\nB\d+')


def norm(out):
    """A B report's place and stack lines depend on when the break was seen
    (either form)."""
    return BREP.sub(b'<B>', out)


def ref_run(prog, inp, timed, checked, plat=None, cpm=False, retbyte=0xC9):
    plat = plat or {}
    return Ref(prog, inp, timed=timed, checked=checked, cpm=cpm, retbyte=retbyte, **plat).run(20_000_000)


def check_events(runner, checked, plat=None, cpm=False, retbyte=0xC9, verbose=False):
    """Every case on one build. Returns the number that failed."""
    plat = plat or {}
    fails = 0
    for n, p, i, t, which, exp in CASES:
        if (which == 'u' and checked) or (which == 'c' and not checked):
            continue
        want = norm(ref_run(p, i, t, checked, plat, cpm, retbyte))
        out, ended = runner(p, i, timed=t)
        got = norm(out)
        if got != want or ended != 'exit':
            fails += 1
            print(f'  FAIL {n}: ended={ended}\n    got {got[-160:]!r}\n    exp {want[-160:]!r}')
        elif verbose:
            print(f'  ok {n}: {got[-60:]!r}')
    return fails


# R on a full return stack, caught by [0, which prints the letter and calls
# a word defined before the stack was filled (the body may print its first
# character, if a build checks after it).
RREP = rb'x[BI]?Rw'


def guard_cases(cap):
    """(name, program, timed, expected pattern) for a checked build whose
    return stack holds cap entries: filled to the top, then each event."""
    fill = b'[W "w"$] [0 \' ; W] '
    return [
        ('guard_fits', fill + b'1{' * cap + b'"x"$', [], rb'x'),
        ('guard_brk', fill + b'[1 "B"$ 1] ' + b'1{' * (cap - 1) + b'"x"$ ' + LOOP + b'"no"$', [(1, CC)], RREP),
        ('guard_idle', fill + b'[3 "I"$] ' + b'1{' * cap + b'"x"$ 0?#', [], RREP),
        ('guard_err', b'[0 ;; "H"$] ' + b'1{' * cap + b'1 0/', [], rb'H'),
        ('guard_end', b'[2 "E"$] ' + b'1{' * cap + b'"x"$', [], rb'xE'),
    ]


def check_guard(runner, verbose=False):
    """A checked build: find how many entries its return stack holds (the
    depth at which a word calling itself is stopped with R), then fill it to
    exactly that (guard_fits fails if that is one too many) and set off each
    event."""
    out, ended = runner(b'0d! [0 ;; d@#] [D 1d^; D] D', b'')
    if not out.isdigit():
        print(f'  FAIL guard_probe: ended={ended} got {out[-80:]!r}')
        return 1
    cap = int(out)              # d calls made; the error came with the next entry
    fails = 0
    for n, p, t, pat in guard_cases(cap):
        out, ended = runner(p, b'', timed=t)
        if re.fullmatch(pat, out, re.S) is None or ended != 'exit':
            fails += 1
            print(f'  FAIL {n} (cap {cap}): ended={ended}\n    got {out[-160:]!r}\n    exp {pat!r}')
        elif verbose:
            print(f'  ok {n} (cap {cap}): {out[-60:]!r}')
    return fails


def check_ref(verbose=False):
    fails = 0
    for n, p, i, t, which, exp in CASES:
        for checked in ((False,) if which == 'u' else (True,) if which == 'c' else (False, True)):
            out = ref_run(p, i, t, checked)
            if exp is not None and out != exp:
                fails += 1
                print(f'  FAIL ref {n} checked={checked}: got {out!r} exp {exp!r}')
            elif verbose:
                print(f'  ok ref {n} checked={checked}: {out!r}')
    print(f'ref.py: {len(CASES)} cases,', 'PASS' if not fails else f'{fails} FAILED')
    return fails


if __name__ == '__main__':
    sys.exit(1 if check_ref('-v' in sys.argv) else 0)
