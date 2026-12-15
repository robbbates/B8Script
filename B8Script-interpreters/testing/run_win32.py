"""Run every Windows build in a folder (from build_win32.sh) through the suite.

usage: run_win32.py [DIR] [-v] [--nogames]     (DIR defaults to out/win32)

The runners (B8S, B8SU and their small and fast versions) go through
run_tests.check(): the whole suite, the machine-code tests below, LOOSE or
CHK, Tiny BASIC, ERRS and the break-key tests with the count of looks. The
editor builds (B8SE, B8SUE and theirs) are typed at by test_editor.py's
sessions, plus a session of their own for the arrow keys as Windows sends
them. Then a few things only Windows has: the report goes to the standard
error handle and the program's output to standard output, the console's
input mode is put back at the end, input that is not a console is read with
ReadFile, and a program on the command line in quotes, or no program at all.
"""
import sys, os, glob, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness_win32 import Run, plat, symbols, HIN, HOUT
import tests
from run_tests import check
import test_editor

# Machine-code tests: x86 code, entered by CALL with the cells above the
# return address, a dword each (see h_grave in the source). The loader
# writes the RET (C3h).
#   mcdouble: POP EDX / POP EAX / ADD EAX,EAX / PUSH EAX / PUSH EDX: doubles
#             the top cell.
#   mcpush:   POP EDX / PUSH 7 / PUSH EDX: pushes 7.
#   mcarena:  POP EDX / MOV EAX,EBX / MOV AX,016Eh / MOV AX,[EAX] / PUSH EAX
#             / PUSH EDX: EBX's high word is the arena's, so this fetches
#             variable x (at 016Eh).
#   mcjunk:   POP EDX / PUSH 0FFFF016Eh / PUSH EDX: a cell with a high word
#             of junk becomes x's address all the same (only the low word
#             counts).
tests.MC['win32'] = [
    ('mcdouble', b'8_:d! `5A5801C05052 ; 21 d@` #', b'', b'42'),
    ('mcpush', b'8_:d! `5A6A0752 ; 5 d@` # #', b'', b'75'),
    ('mcarena', b'1234x! 16_:d! `5A89D866B86E01668B005052 ; d@` #', b'', b'1234'),
    ('mcjunk', b'99x! 16_:d! `5A686E01FFFF52 ; 3 d@` @# #', b'', b'993'),
]


def windows_only(exe, checked, editor, verbose):
    """Return the number of failures."""
    fails = 0

    def ok(cond, what, r=None):
        nonlocal fails
        if not cond:
            fails += 1
            print(f'  FAIL {what}' + (f': ended={r.ended} out={bytes(r.out)[-120:]!r}' if r else ''))
        elif verbose:
            print('  ok  ', what)

    mode = 'editor' if editor else 'runner'
    if not editor:
        # a file must leave room below the heap limit for its NUL and the two
        # system cells: MAXFILE bytes load, one more is refused (no text)
        mx = symbols(exe[:-4] + '.map')['MAXFILE']
        for n, want in ((mx, b'7'), (mx + 1, b'')):
            r = Run(exe, b'7#' + b' ' * (n - 2), b'')
            o = r.run()
            ok(o == want and r.ended == 'exit', f'a file of {n} bytes: {"loads" if want else "refused"}', r)
        # output to standard output, the report to standard error
        r = Run(exe, b'"abc"$ 1 0/', b'')
        o = r.run()
        k = o.find(b'\r\nErr') if checked else len(o)
        ok(o.startswith(b'abc') and r.handles[:k] == ['out'] * k and r.handles[k:] == ['err'] * (len(o) - k)
           and (k < len(o)) == checked, 'the program writes to stdout, the report to stderr', r)
        # the console's mode is put back at the end, also after a break
        for p, timed in ((b'1 2+#', ()), (b'1(1)', [(0, b'\x03')])):
            r = Run(exe, p, b'', timed=timed)
            r.run()
            ok(r.modes[0] == (HIN, 0) and r.modes[-1] == (HIN, 0x1F7) and r.ended == 'exit',
               f'the input mode is raw, then put back ({p!r})', r)
        # ANSI sequences: virtual terminal processing is turned on for the
        # output, once, at the start (a redirected output just fails the call)
        for oc in (True, False):
            r = Run(exe, b'"/[[2J/[[Hhi"$', b'', outcon=oc)
            o = r.run()
            ok(o == b'\x1b[2J\x1b[Hhi' and [x for x in r.modes if x[0] == HOUT] == [(HOUT, 7)]
               and r.modes[0] == (HIN, 0) and r.ended == 'exit',
               f'VT processing asked for on the output (output a console: {oc})', r)
        # timed waits: the high-resolution timer, set once per wait, so 51
        # waits of 20 ms take about 1 s. Without it (Windows before 10 1803)
        # plain waits end on the 15.625 ms tick: about 31 ms each, 1.6 s.
        # A key ends the wait at once either way
        for hires in (True, False):
            r = Run(exe, b'20?;# 1 1( 20?;; 1+:51<); 7#', b'', hires=hires)
            o = r.run()
            ms = r.waited
            ok(o == b'07' and ((1000 <= ms <= 1060) if hires else (1550 <= ms <= 1650))
               and (r.timerwaits >= 51) == hires
               and (r.calls.get('SetWaitableTimer', 0) >= 51) == hires,
               f'51 waits of 20 ms (timer: {hires}, waited {ms} ms)', r)
            r = Run(exe, b'1000?#" "$#', b'', timed=[(0, b'k')], hires=hires)
            o = r.run()
            ok(o == b'1000 107' and r.waited < 5, f'a key ends a timed wait at once (timer: {hires})', r)
        # input that is not a console: bytes from ReadFile; the break check
        # does not read it. At its end, and after it, 0? and n? give 0 at
        # once and n~? gives address 0; a last line with no CR is a line
        r = Run(exe, b'0?# 0i! 1( i@1+:i! 3000<) 0?# 9~?; 0?# 0?# 0?# 500?;# "no"$', b'AB12\rC', console=False)
        o = r.run()
        ok(o == b'656667000no' and r.ended == 'exit' and r.waited < 5, 'input from a pipe, to its end', r)
        r = Run(exe, b'9~?:,#1+,# 9~?:,#:1+,#2+,# 9~?# 9~?#', b'ab\rcd', console=False)
        o = r.run()
        ok(o == b'9798991001300' and r.ended == 'exit', 'n~? at the end: a last line with no CR, then 0', r)
        # a 00h byte is the end of the input, for good: every read after it
        # gives 0 too, for 0?, n? and n~? alike
        for prog in (b'0?# 0?# 0?#', b'500?;# 500?;# 500?;#', b'9~?:,# 9~?# 9~?#'):
            r = Run(exe, prog, b'A\x00B', console=False)
            o = r.run()
            ok(o == b'6500' and r.ended == 'exit', f'a 00h ends a pipe for good: {prog.decode()}', r)
        # n? on a pipe leaves rest 0, with a byte or at the end, so a
        # steady frame never waits on it
        r = Run(exe, b'500?#" "$#" "$ 500?#" "$#" "$ 500?#" "$#', b'AB', console=False)
        o = r.run()
        ok(o == b'0 65 0 66 0 0' and r.ended == 'exit' and r.waited < 5, 'n? on a pipe: rest 0', r)
        r = Run(exe, b'20 1( ? % :( :\' 0) ; : ) ; "."$ 20 1( ? % :( :\' 0) ; : ) ; "."$', b'ab', console=False)
        o = r.run()
        ok(o == b'a.b.' and r.ended == 'exit' and r.waited < 5, 'a steady frame on a pipe', r)
        # a 03h in a pipe is data, not the break (Ctrl-C at the console
        # still breaks: the tests above)
        r = Run(exe, b'0?# 0?# 0?# "ok"$', b'A\x03B', console=False)
        o = r.run()
        ok(o == b'65366ok' and r.ended == 'exit', 'a 03h in a pipe is data', r)
        # n~? doesn't echo redirected input: a line filter prints each line once
        r = Run(exe, b'1( 72~?:a!( a@,\' 1 0)( 0 0) ) "!"$', b'ab\rcd\ref', console=False)
        o = r.run()
        ok(o == b'ace!' and r.ended == 'exit', 'n~? does not echo a pipe', r)
        # a filter: copy the input to the output, to its end
        r = Run(exe, b'0?:(\'0?:);"."$', b'hi\x03\r\nyo', console=False)
        o = r.run()
        ok(o == b'hi\x03\r\nyo.' and r.ended == 'exit', 'a filter copies a pipe to its end', r)
        # the file named in quotes, and no file at all
        r = Run(exe, b'"q"$', b'', cmdline=b'"C:\\B8 dir\\B8S.EXE"  "PROG.B8S"')
        ok(r.run() == b'q' and r.ended == 'exit', 'a quoted command line', r)
        r = Run(exe, b'"q"$', b'', cmdline=b'B8S.EXE')
        ok(r.run() == b'' and r.ended == 'exit', 'no file named', r)
        r = Run(exe, b'"q"$', b'', cmdline=b'B8S.EXE NOSUCH.B8S')
        ok(r.run() == b'' and r.ended == 'exit', 'no such file', r)
    else:
        # the arrow keys as Windows sends them (key events with no
        # character): left 91h, right 93h in the harness's input
        steps = [b'1 "ac"$\x91\x91\x91b\x93\x93\x93\r', b'\x0c', b'\x07']
        r = Run(exe, b'', steps, mode='editor', files={})
        o = r.run()
        ok(o.endswith(b'1 "abc"$\r\n\r\nabc') and r.ended == 'needkey', 'the arrow keys (virtual keys)', r)
        # the console's mode is put back when the editor is left
        r = Run(exe, b'', [b'\x18'], mode='editor', files={})
        r.run()
        ok(r.modes[0] == (HIN, 0) and r.modes[-1] == (HIN, 0x1F7) and (HOUT, 7) in r.modes
           and r.ended == 'exit', 'the input mode is put back at ^X; VT output on', r)
        if checked:
            r = Run(exe, b'', [b' "abc"$ 1 0/\r'], mode='editor', files={})
            o = r.run()
            k = o.find(b'\r\nErr')
            j = o.find(b'R:0\r\n') + 5
            ok(k > 0 and set(r.handles[k:j]) == {'err'} and set(r.handles[:k]) == {'out'},
               'the editor\'s report goes to stderr, the echo to stdout', r)
    return fails


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    d = args[0] if args else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out/win32')
    verbose = '-v' in sys.argv
    games = '--nogames' not in sys.argv
    total = 0
    for exe in sorted(glob.glob(d + '/*.EXE')):
        name = os.path.basename(exe)[:-4]
        mapf = exe[:-4] + '.map'
        checked = not name.startswith('B8SU')          # B8SU... is unchecked
        editor = bool(re.fullmatch(r'B8SU?[SF]?E', name))
        if editor:
            total += test_editor.check_editor(exe[:-4], verbose=verbose, target=test_editor.win32_target(exe))
        else:
            def runner(p, i, timed=None, exe=exe):
                r = Run(exe, p, i, timed=timed or ())
                o = r.run()
                runner.last = r
                return o, r.ended
            total += check(runner, name, 'win32', False, checked, 0xC3, games=games,
                           verbose=verbose, plat=plat(mapf))
        f = windows_only(exe, checked, editor, verbose)
        print(f'{name}: Windows: {"PASS" if not f else str(f) + " FAILED"}')
        total += f
    sys.exit(1 if total else 0)


if __name__ == '__main__':
    main()
