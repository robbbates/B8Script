"""Checks b8strip.py: the stripped programs, and wrapping.

- Every .B8S is its .TXT stripped (IDOL's .TXT is documentation only, so it is
  left out), and every .B8S is one line: no CR or LF anywhere in it (Robb,
  2026-12-17: the programs keep no line breaks; --wrap is for whoever needs them).
- Wrapping changes nothing: every program, wrapped at several widths with each
  line end, strips back to the same program. A line end in the wrong place (in
  a number, between ) and (, after [ or a grave, in a hex load) would make the
  stripper put a space back there, and the check would fail.
- A wrapped line is longer than the width only where a string or a hex load
  runs past it, and each word defined at the top level ends its line.
- A wrapped program runs the same: on a checked ref.py, with a few keys
  (redirected input, so it ends), each program's output wrapped and not wrapped
  agree as far as both runs got (the line ends cost steps, so the wrapped run
  may get less far in the same number of steps). MON and MON30 are left out:
  they show memory, the program's own text with it, which wrapping changes.
A few seconds.
"""
import os, re, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b8strip import strip, wrap, wrap_points
from ref import Ref

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
DIRS = ('games', 'games/tweet140', 'games/tweet280', 'programs', 'programs/cpm', 'programs/small')
UNBREAKABLE = re.compile(rb'"(?:/.|[^"])*"|`[0-9A-Fa-f]+')     # a string, a hex load
fails = 0


def ok(what, cond):
    global fails
    if not cond:
        fails += 1
        print('FAIL', what)


programs = [f for d in DIRS for f in sorted(glob.glob(os.path.join(ROOT, d, '*.B8S')))]

for b8s in programs:
    name = os.path.relpath(b8s, ROOT)
    s = open(b8s, 'rb').read()
    ok(f'{name} is one line', b'\r' not in s and b'\n' not in s)
    txt = b8s[:-4] + '.TXT'
    if os.path.exists(txt) and not name.endswith('IDOL.B8S'):
        ok(f'{name} is its .TXT stripped', strip(open(txt, 'rb').read()) == s)

    for width in (10, 40, 79, 119):
        for eol in (b'\r\n', b'\n', b'\r'):
            w = wrap(s, width, eol)
            ok(f'{name} wrapped at {width}, {eol!r}, strips back', strip(w) == s)
            for line in w.split(eol):
                if len(line) > width:
                    # a string or a hex load must run past the width
                    ok(f'{name} at {width}: a long line is held by a string or a hex load',
                       any(m.start() <= width < m.end() for m in UNBREAKABLE.finditer(line)))

    # each word defined at the top level ends its line
    w = wrap(s)
    ends = {i for i, _, word in wrap_points(s) if word}
    at, cuts = 0, set()
    for line in w.split(b'\r\n')[:-1]:
        at += len(line)
        if at < len(s) and s[at] == 32:
            at += 1          # the line end took a kept space's place
        cuts.add(at)
    ok(f'{name}: every word at the top level ends its line', ends <= cuts)

    # it runs the same
    if os.path.basename(b8s) in ('MON.B8S', 'MON30.B8S'):
        continue
    keys = b'1\r' * 40
    a = Ref(s, keys, checked=True).run(300_000)
    b = Ref(wrap(s), keys, checked=True).run(300_000)
    n = min(len(a), len(b))
    ok(f'{name} wrapped prints the same', a[:n] == b[:n])

print(f'b8strip: {len(programs)} programs,', f'{fails} FAILED' if fails else 'all pass')
sys.exit(1 if fails else 0)
