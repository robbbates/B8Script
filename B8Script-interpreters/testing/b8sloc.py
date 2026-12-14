"""Where a short error report's place is in a program's commented source.

usage: b8sloc.py NAME OFFSET

The short report gives the place as a byte offset into the program text the
interpreter ran: its letter and then the offset, as in Z6535. NAME is the
program that ran: a path to its .B8S (or .TXT), or just its name, which is
looked for in games/, programs/ and their folders. If NAME.TXT is beside the
.B8S and the .B8S is that file stripped (b8strip.py), this prints the .TXT's
line and column of the character at that offset, both counted from 1, with
the line itself; otherwise the .B8S's own line and column. An offset past the
program's end (a CP/M file's ^Z padding) is said to be so.

The offset of a place in a line read by n~? and then run counts from that
line's first byte, not from the program: such a place isn't in the file.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b8strip import strip_map

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
FOLDERS = ['games', 'games/tweet140', 'games/tweet280', 'programs', 'programs/cpm',
           'experiments/b8scalc']


def find(name):
    """The .B8S and the .TXT (either may be None) for a path or a name."""
    base, ext = os.path.splitext(name)
    if ext.upper() in ('.B8S', '.TXT') and os.path.exists(name):
        cands = [base]
    else:
        cands = [name] + [os.path.join(ROOT, d, name.upper()) for d in FOLDERS]
    for b in cands:
        b8s = next((b + e for e in ('.B8S', '.b8s') if os.path.exists(b + e)), None)
        txt = next((b + e for e in ('.TXT', '.txt') if os.path.exists(b + e)), None)
        if b8s or txt:
            return b8s, txt
    raise SystemExit(f'b8sloc: no {name}.B8S or {name}.TXT found')


def linecol(text, i):
    """Line and column of text[i], both from 1, and the line's text."""
    start = text.rfind(b'\n', 0, i) + 1
    end = text.find(b'\n', i)
    end = len(text) if end < 0 else end
    return text.count(b'\n', 0, i) + 1, i - start + 1, text[start:end].rstrip(b'\r')


def locate(b8s, txt, offset):
    """(file, line, column, line text), or a message as a string."""
    prog = open(b8s or txt, 'rb').read()
    if offset >= len(prog) or prog[offset] == 0x1A:
        return f'offset {offset} is past the end of {os.path.basename(b8s or txt)} ({len(prog)} bytes)'
    if b8s and txt:
        src = open(txt, 'rb').read()
        code, where = strip_map(src)
        if code == prog.rstrip(b'\x1a'):
            return (txt,) + linecol(src, where[offset])
        print(f'b8sloc: {os.path.basename(b8s)} is not {os.path.basename(txt)} stripped:'
              ' the place in the .B8S itself', file=sys.stderr)
    return (b8s or txt,) + linecol(prog, offset)


def main(argv):
    if len(argv) != 2 or not argv[1].isdigit():
        raise SystemExit(__doc__.strip().split('\n\n')[1])
    b8s, txt = find(argv[0])
    r = locate(b8s, txt, int(argv[1]))
    if isinstance(r, str):
        print(r)
        return 1
    f, line, col, text = r
    print(f'{os.path.relpath(f)}:{line}:{col}')
    shown = text.decode('latin-1').expandtabs(1)
    print('  ' + shown)
    print('  ' + ' ' * (col - 1) + '^')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
