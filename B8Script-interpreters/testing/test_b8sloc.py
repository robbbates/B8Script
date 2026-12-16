"""Checks b8sloc.py: that the map b8strip.py keeps sends every byte of every
program's .B8S back to the same byte of its .TXT, and that a short report's
offset leads back to the character that failed.

The error cases put a fault into a program's .TXT (a division by zero, a
call of a word that was never defined, an unclosed block), strip it, run it
on a checked ref.py with the short report, and check that b8sloc.py's line
and column for the offset are where the fault was put. Under a second or so.
"""
import os, re, sys, glob, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b8strip import strip_map
from b8sloc import locate, linecol
from ref import Ref

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')


def programs():
    for d in ('games', 'games/tweet140', 'games/tweet280', 'programs', 'programs/cpm', 'programs/small'):
        for txt in sorted(glob.glob(os.path.join(ROOT, d, '*.TXT'))):
            b8s = txt[:-4] + '.B8S'
            if os.path.exists(b8s):
                yield b8s, txt


def check_maps():
    fails = n = 0
    for b8s, txt in programs():
        src = open(txt, 'rb').read()
        code, where = strip_map(src)
        if code != open(b8s, 'rb').read():
            continue                    # not this .TXT stripped (IDOL's is documentation)
        n += 1
        bad = [k for k, c in enumerate(code)
               if not (src[where[k]] == c or (c == 32 and src[where[k]] in b' \t\r\n;'))]
        if len(where) != len(code) or bad:
            fails += 1
            print(f'  FAIL map {os.path.basename(txt)}: byte {bad[:1]}')
    print(f'maps: {n} programs,', 'PASS' if not fails else f'{fails} FAILED')
    return fails


# (program, the text put in, the text it goes after, the letter, the
# character in the text put in where the place must be, the input): each
# fault goes where the program runs it, at the top level.
FAULTS = [
    ('games/MASTER', ' 7 0/ ', b'4_s! 4_g!', 'Z', '/', b''),
    ('games/HANGMAN', ' 1 2 Q ', b'"Main program";', 'U', 'Q', b''),
    ('games/CHESS', ' 0( "x"$ ', b'"Main program";', 'N', '(', b''),
    ('programs/SIEVE', ' 5 0! ', b'" primes/;"$', 'O', '!', b'0\r'),
    ('games/tweet140/LANDER', ' 1 ] ', b'1000h! 0v! 99f!', 'r', ']', b''),
]


def check_faults():
    fails = 0
    for name, put, after, code, ch, inp in FAULTS:
        txt = os.path.join(ROOT, name + '.TXT')
        src = open(txt, 'rb').read()
        at = src.index(after) + len(after)
        bad = src[:at] + b'\r\n' + put.encode() + b'\r\n' + src[at:]
        want = at + 2 + put.index(ch)
        code_, _ = strip_map(bad)
        with tempfile.TemporaryDirectory() as d:
            t = os.path.join(d, 'P.TXT')
            open(t, 'wb').write(bad)
            open(os.path.join(d, 'P.B8S'), 'wb').write(code_)
            out = Ref(code_, inp, checked=True, short=True).run(2_000_000)
            m = re.search(rb'\r\n([A-Za-z])(\d+)$', out)
            got = locate(os.path.join(d, 'P.B8S'), t, int(m.group(2))) if m else None
        exp = linecol(bad, want)
        if not m or m.group(1).decode() != code or got is None or got[1:] != exp:
            fails += 1
            print(f'  FAIL {name}: report {out[-20:]!r}, got {got and got[1:3]}, exp {exp[:2]}')
        else:
            print(f'  ok {name}: {m.group(0)[2:].decode()} is line {exp[0]}, column {exp[1]}')
    print('faults:', 'PASS' if not fails else f'{fails} FAILED')
    return fails


if __name__ == '__main__':
    sys.exit(1 if check_maps() + check_faults() else 0)
