"""B8S Lite editor tests: python3 edtests.py  (-v prints every case)

Each case types lines at LITE.COM's editor on run.py's model of CP/M and
checks what is printed and what is on the disk. In `lines`, a command key is
the control character that ends the line (G: ^G, L: ^L, N: ^N, O: ^O, W: ^W).
The model prints only the CR that BDOS 10 ends a line with, so every line
typed shows as CR LF (Lite adds the LF), written NL here.
"""
import sys
from run import session, Disk, LiteRef

G, L, N, O, W = b'\x07', b'\x0c', b'\x0e', b'\x0f', b'\x17'
NL = '\r\n'
bad = cases = 0


def ed(lines, **kw):
    lines = [x if isinstance(x, bytes) else x.encode('latin1') for x in lines]
    return session(lines, **kw)


def chk(what, got, want):
    global bad, cases
    cases += 1
    if got != want:
        bad += 1
        print('BAD', what, '\n   got ', repr(got), '\n   want', repr(want))
    elif '-v' in sys.argv:
        print('ok ', what)


def lst(*text):
    """What ^L prints for these lines (with the CR LF of the ^L line itself)."""
    return NL + ''.join('%d %s\r\n' % (i + 1, t) for i, t in enumerate(text))


# ---- putting lines in, taking them out, the list -----------------------------
def prog(lines, **kw):
    """The text in memory after the lines, as ^W saves it."""
    d = kw.pop('disk', None) or Disk()
    out, how, end = ed(list(lines) + [W], disk=d, **kw)
    chk('ends at the editor: %r' % (lines,), how, 'end')
    return d.text('PROG.B8S')


chk('lines go in at the end', prog(['1 A', '2 B', '3 C']), 'A\r\nB\r\nC\r\n')
chk('a line goes in before', prog(['1 A', '1 B', '2 C']), 'B\r\nC\r\nA\r\n')
chk('past the end, and 0: at the end', prog(['9 A', '0 B', '7 C']), 'A\r\nB\r\nC\r\n')
chk('a number alone takes the line out', prog(['1 A', '2 B', '3 C', '2']), 'A\r\nC\r\n')
chk('the first and the last out', prog(['1 A', '2 B', '3 C', '1', '2']), 'B\r\n')
chk('no such line: nothing goes', prog(['1 A', '2 B', '5', '0']), 'A\r\nB\r\n')
chk('the last line out: none left', prog(['1 A', '1']), '')
chk('the character after the number is not stored', prog(['1x5#', '2 5#', '3  5#']), '5#\r\n5#\r\n 5#\r\n')
chk('a number and one character: an empty line', prog(['1 A', '1 ']), '\r\nA\r\n')
chk('a big line number', prog(['1 A', '65535 B', '2']), 'A\r\n')
long = 'x' * 122                         # 124 characters with "1 "
chk('the longest line', prog(['1 ' + long, '1 A']), 'A\r\n' + long + '\r\n')
chk('a line cut at 124 characters', prog(['1 ' + long + 'yz']), long + '\r\n')

d = Disk({'PROG.B8S': 'A\r\nB\r\nC\r\nD\r\n'})
out, how, end = ed([L], disk=d)
chk('^L lists all', out, lst('A', 'B', 'C', 'D'))
out, how, end = ed([b'3' + L], disk=d)
chk('n^L lists from line n', out, NL + '3 C\r\n4 D\r\n')
out, how, end = ed([b'9' + L], disk=d)
chk('n^L past the end: nothing', out, NL)
out, how, end = ed([L], disk=d, keys=b'\0\0x\0\0\0y')
chk('a key holds the list, the next carries on', out, lst('A', 'B', 'C', 'D'))
out, how, end = ed([L, L], disk=d, keys=b'\0\0\x03')
chk('Ctrl-C ends the list', out, NL + '1 A\r\n2 B\r\n' + lst('A', 'B', 'C', 'D'))
out, how, end = ed([L, L], disk=d, keys=b'\0x\0\0\x03')
chk('Ctrl-C ends a held list', out, NL + '1 A\r\n' + lst('A', 'B', 'C', 'D'))
out, how, end = ed([L], disk=Disk({'PROG.B8S': ''.join('%d#\r\n' % i for i in range(300))}))
chk('a list of 300 lines', out, lst(*['%d#' % i for i in range(300)]))

# ---- running -------------------------------------------------------------------
d = Disk({'PROG.B8S': '"one"$\r\n5 a!\r\n[S 2*]\r\n" two"$'})
out, how, end = ed([G], disk=d)
chk('^G runs the program', out, NL + 'one two')
out, how, end = ed([G, ' a@#', ' 4S#', G], disk=d)
chk('variables and words last from line to line', out, NL + 'one two' + NL + '5' + NL + '8' + NL + 'one two')
out, how, end = ed([' 5', ' 6', '+#'], disk=d)
chk('the data stack lasts from line to line', out, NL * 3 + '11')
out, how, end = ed(['"hi"$', '', '   ', '"yo"$'])
chk('a line runs at once; an empty line does nothing', out, NL + 'hi' + NL * 3 + 'yo')
out, how, end = ed(['1 "A"$', '2 "B"$', G, '1', G])
chk('edit, run, edit, run', out, NL * 3 + 'AB' + NL * 2 + 'B')
out, how, end = ed(['1 1(1?;:(\';)1)', G, '"x"$', L], keys=b'ab\x03')
chk('Ctrl-C at 1? comes back to the editor, the program kept', out, NL * 2 + 'ab' + NL + 'x' + NL + "1 1(1?;:(';)1)\r\n")
out, how, end = ed([' 7 8', ' 1(1?;;1)', ' 9'], keys=b'\0\0\x03')
chk('... with the data stack empty', (how, end.tos), ('end', 9))
sp_empty = ed([])[2].m.sp
out, how, end = ed([' 7 8', ' 1(1?;;1)'], keys=b'\0\0\x03')
chk('... (the stack pointer is where it started)', end.m.sp, sp_empty)
out, how, end = ed([' 1 2 3', ';;;'] * 50)
chk('the stack pointer comes back after balanced lines', end.m.sp, sp_empty)

# ---- CR LF between lines -------------------------------------------------------
def runs(text, want):
    """The program gives this output, on Lite and on ref.py (B8Script)."""
    out, how, end = ed([G], disk=Disk({'PROG.B8S': text}))
    chk('runs %r' % text, (out, how), (NL + want, 'end'))
    chk('ref.py runs %r' % text, LiteRef(text.encode('latin1'), b'').run().decode('latin1'), want)


runs('12\r\n34+#', '46')                               # a number ends at the CR
runs('1(\r\n"a"$\r\n0)\r\n"b"$', 'ab')                 # a block over lines
runs('0(\r\n"a"$\r\n)\r\n"b"$', 'b')                   # a skipped block over lines
runs('0("a"$0)("b"$\r\n0)"c"$', 'bc')                  # an else
runs('1 0("a"$0)\r\n("b"$0)"c"$', 'bc')                # )( over a line end is no else: the second
runs('0 0("a"$0)\r\n("b"$0)"c"$', 'c')                 #   block is a new one, with its own flag
runs('1 1("a"$0)\r\n("b"$0)"c"$', 'abc')               #   (the same on B8Script)
runs('0 1("a"$0)\r\n("b"$0)"c"$', 'ac')
runs('[A\r\n"a"$\r\n]\r\nAA', 'aa')                    # a word over lines
runs('[A 1(\r\n"x"$0)]\r\n[B\r\nA A]\r\nB', 'xx')
runs('"a\r\nb"$', 'a\r\nb')                            # a line end in a string is text
runs('5\r\n\r\n\r\n#', '5')
runs('3 4\r\n*\r\n#', '12')
runs('10 1(:#1-:)\r\n;"."$', '10987654321.')

# ---- files ---------------------------------------------------------------------
def load(data, **kw):
    """Load a file of these bytes and save it again: the text as saved."""
    d = Disk()
    d.files[Disk.key('PROG.B8S')] = bytearray(data)
    out, how, end = ed([W], disk=d, **kw)
    chk('ends at the editor', how, 'end')
    return d.get('PROG.B8S')


def padded(t):
    t = t.encode('latin1') + b'\x1a'
    return t + b'\x1a' * (-len(t) % 128)


chk('a last line with no line end gets one', load(padded('5#')[:128]), padded('5#\r\n'))
chk('a last line with one keeps it', load(padded('5#\r\n')), padded('5#\r\n'))
chk('the text ends at the first ^Z', load(b'5#\r\n\x1a6#\r\n' + b'\0' * 118), padded('5#\r\n'))
t = ('x' * 62 + '\r\n') * 2                            # 128 characters: a full record, no ^Z
chk('a file that fills its records', load(t.encode()), padded(t))
chk('... two records', load((t + t).encode()), padded(t + t))
t = 'y' * 128
chk('... with no line end', load(t.encode()), padded(t + '\r\n'))
t = ('x' * 62 + '\r\n') * 2 + 'z' * 126                # CR LF would start a new record
chk('a line end that starts a new record', load(padded(t)), padded(t + '\r\n'))
t = ''.join('%d#" "$\r\n' % i for i in range(1500))     # more than one extent (16K)
chk('a long file', load(padded(t)) == padded(t), True)
out, how, end = ed([G], disk=Disk({'PROG.B8S': t}), limit=200_000_000)
chk('... runs', out, NL + ''.join('%d ' % i for i in range(1500)))
chk('junk in memory: the text still ends right', load(padded('5#'), fill=0xE5), padded('5#\r\n'))
chk('... and with LF everywhere', load(padded('5#'), fill=10), padded('5#\r\n'))
out, how, end = ed([G, L], disk=Disk(), fill=0xE5)
chk('no file: no program', (out, how), (NL * 2, 'end'))
out, how, end = ed(['1 5#', G, L], disk=Disk(), fill=0xE5)
chk('... and lines go in', out, NL * 2 + '5' + NL + '1 5#\r\n')

# names
d = Disk({'PROG.B8S': 'P\r\n', 'OTHER.B8S': 'O\r\n', 'X.Y': 'XY\r\n', 'LONGNAME.TXT': 'L\r\n', 'NOTYPE': 'NT\r\n'})
out, how, end = ed([L, b'other.b8s' + O, L, b'X.Y' + O, L, b'LONGNAME.TXT' + O, L, b'notype' + O, L, O, L], disk=d)
chk('name^O reads that file; ^O alone the same file again', out,
    NL + '1 P\r\n' + NL * 2 + '1 O\r\n' + NL * 2 + '1 XY\r\n' + NL * 2 + '1 L\r\n' + NL * 2 + '1 NT\r\n' + NL * 2 + '1 NT\r\n')
d = Disk({'PROG.B8S': 'P\r\n'})
out, how, end = ed([b'new.b8s' + W, '1 Q', W, b'third' + W, 'PROG.B8S' + O.decode(), L, 'nosuch.b8s' + O.decode(), L, W], disk=d)
chk('name^W writes that file, and ^W after it', (d.names(), d.text('PROG.B8S'), d.text('NEW.B8S'), d.text('THIRD'), d.text('NOSUCH.B8S')),
    (['NEW.B8S', 'NOSUCH.B8S', 'PROG.B8S', 'THIRD.'], 'P\r\n', 'Q\r\nP\r\n', 'Q\r\nP\r\n', ''))
chk('... and no such file: no program', out, NL * 6 + '1 P\r\n' + NL * 3)
d = Disk({'PROG.B8S': 'P\r\n'})
out, how, end = ed(['1 A', W, '1 B', W, '1 C', W, O, L], disk=d)
chk('^W again and again, then ^O', (out, d.names(), d.get('PROG.B8S')), (NL * 8 + '1 C\r\n2 B\r\n3 A\r\n4 P\r\n', ['PROG.B8S'], padded('C\r\nB\r\nA\r\nP\r\n')))
d = Disk({'PROG.B8S': 'P\r\n', 'PROG.$$$': 'left behind\r\n'})
out, how, end = ed(['1 A', W], disk=d)
chk('a PROG.$$$ left behind is no trouble', (d.names(), d.text('PROG.B8S')), (['PROG.B8S'], 'A\r\nP\r\n'))
out, how, end = ed([N, W, O, L], disk=(d := Disk({'PROG.B8S': 'P\r\n'})))
chk('^N, ^W: an empty file', (d.get('PROG.B8S'), how), (b'\x1a' * 128, 'end'))

# ---- ^W keeps the old file when the write fails ---------------------------------
old = 'old\r\n' * 100                                  # 4 records
new = ['1 ' + 'n' * 100] * 8                           # the new text needs 11
for what, kw in (('the disk is full', dict(maxrecs=9)), ('the disk is full at once', dict(maxrecs=4)),
                 ('the directory is full', dict(maxfiles=1)), ('the close fails', dict(badclose=True))):
    d = Disk({'PROG.B8S': old}, **kw)
    out, how, end = ed(new + [W, L], disk=d, limit=200_000_000)
    chk('%s: "?", the old file whole, no PROG.$$$, the text still in memory' % what,
        (how, d.names(), d.text('PROG.B8S'), out[:len(NL) * 9 + 1], out.count('n' * 100), out.count('old')),
        ('end', ['PROG.B8S'], old, NL * 9 + '?', 8, 100))
d = Disk({'PROG.B8S': old}, maxrecs=10)                 # (the old file and the new must both fit: 4 + 6 records)
out, how, end = ed(new + [W, '1', '1', '1', '1', '1', '1', W], disk=d, limit=200_000_000)
chk('... and a smaller text can then be saved', (d.names(), d.text('PROG.B8S')), (['PROG.B8S'], ('n' * 100 + '\r\n') * 2 + old))
d = Disk(maxfiles=0)
out, how, end = ed(['1 A', b'other' + W], disk=d)
chk('no room for a new file: "?"', (out, d.names()), (NL * 2 + '?', []))

# ---- leaving ---------------------------------------------------------------------
out, how, end = ed(['1 A', b'\x03', 'never'])
chk('Ctrl-C on an empty line leaves (BDOS 10 does it)', how, 'boot')

print('editor cases: %d  bad: %d' % (cases, bad))
sys.exit(1 if bad else 0)
