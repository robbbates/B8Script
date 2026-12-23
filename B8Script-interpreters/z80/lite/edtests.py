"""B8S Lite editor tests: python3 edtests.py  (-v prints every case)

Each case types lines at LITE.COM's menu on run.py's model of CP/M and checks
what is printed and what is on the disk. The model prints only the CR that
BDOS 10 ends a line with, so every line typed shows as CR LF (Lite adds the
LF), written NL here.
"""
import os
import sys
from run import session, Disk, LiteRef

NL = '\r\n'
bad = cases = 0


def ed(lines, **kw):
    return session([x if isinstance(x, bytes) else x.encode('latin1') for x in lines], **kw)


def chk(what, got, want):
    global bad, cases
    cases += 1
    if got != want:
        bad += 1
        print('BAD', what, '\n   got ', repr(got)[:600], '\n   want', repr(want)[:600])
    elif '-v' in sys.argv:
        print('ok ', what)


def lst(*text, first=1):
    """What L prints for these lines (with the CR LF of the L line itself)."""
    return NL + ''.join('%d %s\r\n' % (first + i, t) for i, t in enumerate(text))


def prog(lines, **kw):
    """The text in memory after the lines, as W saves it."""
    d = kw.pop('disk', None) or Disk()
    out, how, end = ed(list(lines) + ['W'], disk=d, **kw)
    chk('ends at the menu: %r' % (lines,), how, 'end')
    return d.text('PROG.B8S')


# ---- I: putting lines in -------------------------------------------------------
chk('I: lines go in at the end, until an empty line', prog(['I', 'A', 'B', 'C', '']), 'A\r\nB\r\nC\r\n')
chk('I again adds more', prog(['I', 'A', '', 'I', 'B', 'C', '']), 'A\r\nB\r\nC\r\n')
chk('In: before line n, one after the other', prog(['I', 'A', 'D', '', 'I2', 'B', 'C', '']), 'A\r\nB\r\nC\r\nD\r\n')
chk('I1: at the top', prog(['I', 'C', '', 'I1', 'A', 'B', '']), 'A\r\nB\r\nC\r\n')
chk('a number past the end: at the end', prog(['I', 'A', '', 'I9', 'B', '', 'I65535', 'C', '']), 'A\r\nB\r\nC\r\n')
chk('I and an empty line at once: nothing', prog(['I', 'A', '', 'I1', '', 'I', '']), 'A\r\n')
chk('a line is all text: digits, spaces, letters of the menu', prog(['I', '12 3+#', ' 5#', 'D1', 'W', 'G', 'I', 'N', 'L', '']),
    '12 3+#\r\n 5#\r\nD1\r\nW\r\nG\r\nI\r\nN\r\nL\r\n')
chk('a line of one space', prog(['I', 'A', ' ', 'B', '']), 'A\r\n \r\nB\r\n')
long = 'x' * 200
chk('a long line', prog(['I', long, 'A', '', 'I1', long[:124], '']), long[:124] + '\r\n' + long + '\r\nA\r\n')

# ---- D: taking lines out -------------------------------------------------------
abc = ['I', 'A', 'B', 'C', '']
chk('Dn takes line n out', prog(abc + ['D2']), 'A\r\nC\r\n')
chk('the first and the last out', prog(abc + ['D1', 'D2']), 'B\r\n')
chk('no such line, and no number: nothing goes', prog(abc + ['D4', 'D0', 'D', 'D65535']), 'A\r\nB\r\nC\r\n')
chk('the last line out: none left', prog(['I', 'A', '', 'D1']), '')

# ---- L: the list ---------------------------------------------------------------
d = Disk({'PROG.B8S': 'A\r\nB\r\nC\r\nD\r\n'})
out, how, end = ed(['L'], disk=d)
chk('L with no number lists nothing', out, NL)
out, how, end = ed(['L3'], disk=d)
chk('Ln lists from line n', out, lst('C', 'D', first=3))
out, how, end = ed(['L1'], disk=d)
chk('L1 lists all', out, lst('A', 'B', 'C', 'D'))
out, how, end = ed(['L9'], disk=d)
chk('Ln past the end: nothing', out, NL)
out, how, end = ed(['L1', 'L3'], disk=d, keys=b'\0\0x')
chk('a key ends the list', out, NL + '1 A\r\n2 B\r\n' + lst('C', 'D', first=3))
out, how, end = ed(['L1', 'L1'], disk=d, keys=b'\0\0\x03')
chk('Ctrl-C ends the list', out, NL + '1 A\r\n2 B\r\n' + lst('A', 'B', 'C', 'D'))
out, how, end = ed(['L1'], disk=Disk({'PROG.B8S': ''.join('%d#\r\n' % i for i in range(300))}))
chk('a list of 300 lines', out, lst(*['%d#' % i for i in range(300)]))
out, how, end = ed(['L299'], disk=Disk({'PROG.B8S': ''.join('%d#\r\n' % i for i in range(300))}))
chk('... and from line 299', out, lst('298#', '299#', first=299))
out, how, end = ed(['L1'], disk=Disk())
chk('no program: L1 prints nothing', out, NL)

# ---- G, N, and lines that are no command --------------------------------------
d = Disk({'PROG.B8S': '"one"$\r\n5 a!\r\n[S 2*]\r\n" two"$ a@S#'})
out, how, end = ed(['G'], disk=d)
chk('G runs the program', out, NL + 'one two10')
out, how, end = ed(['G', 'G'], disk=d)
chk('G again', out, (NL + 'one two10') * 2)
out, how, end = ed(['I', '"A"$', '"B"$', '', 'G', 'D1', 'G', 'I1', '"C"$', '', 'G'])
chk('edit, run, edit, run', out, NL * 5 + 'AB' + NL * 2 + 'B' + NL * 4 + 'CB')
out, how, end = ed(['N1', 'G', 'L1', 'I', '5#', '', 'G', 'L1'], disk=d)
chk('N1: no program; then lines go in', out, NL * 6 + NL + '5' + lst('5#'))
five = 'A\r\nB\r\nC\r\nD\r\nE\r\n'
chk('N with no number does nothing', prog(['N'], disk=Disk({'PROG.B8S': five})), five)
chk('N3 takes line 3 and all after it out', prog(['N3'], disk=Disk({'PROG.B8S': five})), 'A\r\nB\r\n')
chk('N5 takes the last line out', prog(['N5'], disk=Disk({'PROG.B8S': five})), 'A\r\nB\r\nC\r\nD\r\n')
chk('N past the last line does nothing', prog(['N6', 'N299'], disk=Disk({'PROG.B8S': five})), five)
chk('after N3, lines go in at the end', prog(['N3', 'I', 'X', ''], disk=Disk({'PROG.B8S': five})), 'A\r\nB\r\nX\r\n')
out, how, end = ed(['L1'], disk=Disk({'PROG.B8S': 'A\r\nB'}))
chk('a last line with no line end is given one, and nothing is printed for it', out, lst('A', 'B'))
out, how, end = ed(['', 'X', '5#', ' G', 'x', '?', 'G'], disk=d)
chk('a line that is no command does nothing', out, NL * 6 + NL + 'one two10')
echo = "1(1?;:('0)(;0)1)"                              # prints each key, for ever
out, how, end = ed(['I', echo, '', 'G', 'L1'], keys=b'a\0b\x03')
chk('Ctrl-C at 1? comes back to the menu, the program kept', out, NL * 4 + 'ab' + lst(echo))
sp_menu = ed(['G'])[2].m.sp
out, how, end = ed(['I', '1 2 3 1(1?;;1)', '', 'G', 'G', 'G'], keys=b'\0\0\x03\x03\x03')
chk('... and the stack starts afresh every time', (how, end.m.sp), ('end', sp_menu))
out, how, end = ed(['I', '7 8 9', '', 'G'])
chk('a program ends with its stack as it left it', (end.tos, end.nos), (9, 8))


# ---- CR LF between lines -------------------------------------------------------
def runs(text, want):
    """The program gives this output, on Lite and on ref.py (B8Script)."""
    out, how, end = ed(['G'], disk=Disk({'PROG.B8S': text}))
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
out, how, end = ed(['I', '12', '34+#', '1(', '"a"$', '0)', '', 'G'])
chk('typed in over several lines, it runs the same', out, NL * 8 + '46a')


# ---- the file ------------------------------------------------------------------
def load(data, **kw):
    """Load a file of these bytes and save it again: the file as saved."""
    d = Disk()
    d.files[Disk.key('PROG.B8S')] = bytearray(data)
    out, how, end = ed(['W'], disk=d, **kw)
    chk('ends at the menu', how, 'end')
    return shape(d.get('PROG.B8S'))


def shape(data):
    """The text of a file that W wrote, if the file has the right form: whole
    records, the last one with the text's end, a ^Z, and a NUL after it if
    the record has room for one. (What follows is not looked at.)"""
    i = data.find(b'\x1a')
    ok = i >= 0 and len(data) == (i // 128 + 1) * 128 and (i % 128 == 127 or data[i + 1] == 0)
    return data[:i].decode('latin1') if ok else data


def padded(t):
    """A text file as B8Script's editor writes it: ^Z to the end of the record."""
    t = t.encode('latin1') + b'\x1a'
    return t + b'\x1a' * (-len(t) % 128)


chk('a last line with no line end gets one', load(padded('5#')[:128]), '5#\r\n')
chk('a last line with one keeps it', load(padded('5#\r\n')), '5#\r\n')
chk('the text ends at the first ^Z', load(b'5#\r\n\x1a6#\r\n' + b'\0' * 118), '5#\r\n')
t = ('x' * 62 + '\r\n') * 2                            # 128 characters: a full record, no ^Z
chk('a file that fills its records', load(t.encode()), t)
chk('... two records', load((t + t).encode()), t + t)
t = 'y' * 128
chk('... with no line end', load(t.encode()), t + '\r\n')
t = ('x' * 62 + '\r\n') * 2 + 'z' * 126                # CR LF would start a new record
chk('a line end that starts a new record', load(padded(t)), t + '\r\n')
t = ''.join('%d#" "$\r\n' % i for i in range(1500))     # more than one extent (16K)
chk('a long file', load(padded(t)) == t, True)
out, how, end = ed(['G'], disk=Disk({'PROG.B8S': t}), limit=200_000_000)
chk('... runs', out, NL + ''.join('%d ' % i for i in range(1500)))
chk('junk in memory: the text still ends right', load(padded('5#'), fill=0xE5), '5#\r\n')
chk('... and with LF everywhere', load(padded('5#'), fill=10), '5#\r\n')
out, how, end = ed(['G', 'L1'], disk=Disk(), fill=0xE5)
chk('no file: no program', (out, how), (NL * 2, 'end'))
out, how, end = ed(['I', '5#', '', 'G', 'L1', 'W'], disk=(d := Disk()), fill=0xE5)
chk('... lines go in, and W makes the file', (out, d.names(), shape(d.get('PROG.B8S'))), (NL * 4 + '5' + lst('5#') + NL, ['PROG.B8S'], '5#\r\n'))
d = Disk({'PROG.B8S': 'P\r\n', 'OTHER.B8S': 'O\r\n'})
out, how, end = ed(['I1', 'A', '', 'W', 'I1', 'B', '', 'W', 'I1', 'C', '', 'W'], disk=d)
chk('W again and again', (d.names(), shape(d.get('PROG.B8S')), d.text('OTHER.B8S')), (['OTHER.B8S', 'PROG.B8S'], 'C\r\nB\r\nA\r\nP\r\n', 'O\r\n'))
d = Disk({'OTHER.B8S': 'O\r\n'})
out, how, end = ed(['L1', 'I', 'x', '', 'W'], disk=d, name='OTHER.B8S')
chk('the file is the one on the command line', (out, d.names(), d.text('OTHER.B8S')), (lst('O') + NL * 4, ['OTHER.B8S'], 'O\r\nx\r\n'))
t = ('x' * 62 + '\r\n') * 40                           # 20 records, written over a longer and a shorter file
for n in (60, 2):
    d = Disk({'PROG.B8S': 'y\r\n' * 43 * n})
    out, how, end = ed(['N1', 'I'] + ['x' * 62] * 40 + ['', 'W'], disk=d, limit=200_000_000)
    chk('W over a file of another length', shape(d.get('PROG.B8S')), t)
out, how, end = ed(['N1', 'W', 'L1'], disk=(d := Disk({'PROG.B8S': 'P\r\n'})))
chk('N1, W: an empty file', (shape(d.get('PROG.B8S')), len(d.get('PROG.B8S')), how), ('', 128, 'end'))
d = Disk({'PROG.B8S': 'A\r\nB\r\nC\r\n'})
out, how, end = ed(['W2', 'L1'], disk=d)
chk('W with a line number does nothing', (out, d.text('PROG.B8S')), (NL + lst('A', 'B', 'C'), 'A\r\nB\r\nC\r\n'))

# ---- W when the disk or the directory is full ---------------------------------
d = Disk(maxfiles=0)
out, how, end = ed(['I', 'A', '', 'W', 'L1'], disk=d)
chk('the directory is full: "?", nothing is written, the text stays', (how, d.names(), out), ('end', [], NL * 4 + '?' + lst('A')))
d = Disk({'PROG.B8S': 'old\r\n' * 100}, maxrecs=4)   # 4 records, and room for no more
out, how, end = ed(['I'] + ['n' * 100] * 8 + ['', 'W', 'L1'], disk=d, limit=200_000_000)
chk('the disk is full: "?", the file is short, the text stays',
    (how, out[:len(NL) * 11 + 1], out.count('n' * 100), out.count('old'), len(d.get('PROG.B8S')) // 128), ('end', NL * 11 + '?', 8, 100, 4))
d = Disk({'PROG.B8S': 'old\r\n' * 100}, maxrecs=4)
out, how, end = ed(['I'] + ['n' * 100] * 8 + ['', 'W'] + ['D101'] * 8 + ['W'], disk=d, limit=200_000_000)
chk('... and when the text is made to fit, W writes it', (out[len(NL) * 11:], d.names(), d.text('PROG.B8S')), ('?' + NL * 9, ['PROG.B8S'], 'old\r\n' * 100))
out, how, end = ed(['i', '5#', '', 'l1', 'g', 'd1', 'l1', 'i', '6#', '', 'w', 'n1', 'l1'], disk=(d := Disk()))
chk('the letter may be small', (out, d.text('PROG.B8S')), (NL * 3 + lst('5#') + NL + '5' + NL * 6 + NL * 2, '6#\r\n'))

# ---- a file that W wrote, on B8Script ---------------------------------------------
out, how, end = ed(['N1', 'I', '"one"$', '5 a!', '[S 2*]', '" two"$ a@S#', '', 'W'], disk=(d := Disk()), fill=0xE5)
data = d.get('PROG.B8S')
t = b'"one"$\r\n5 a!\r\n[S 2*]\r\n" two"$ a@S#\r\n\x1a\0'
chk('the file: the text, a ^Z, a NUL, then whatever was in memory', data, t + b'\xe5' * (128 - len(t)))
chk('ref.py runs the file as it is, and stops at the NUL', LiteRef(data, b'').run().decode('latin1'), 'one two10')

# ---- n?: the time it takes ------------------------------------------------------
import run as runmod                                    # noqa: E402
t1 = (ed(['G'], disk=Disk({'PROG.B8S': '1?'})), runmod.LAST['ticks'])[1]
t101 = (ed(['G'], disk=Disk({'PROG.B8S': '101?'})), runmod.LAST['ticks'])[1]
chk('n? with no key: each ms is 256 turns of 22 cycles and the look (about 190, and the BDOS call)',
    5632 + 150 <= (t101 - t1) / 100 <= 5632 + 230, True)

# ---- n~?: a line read by the program ------------------------------------------
LINE = 0x401
show = '1(:,:13=(;;0 0)(\'1+1 0))'                      # prints the text at TOS, up to its CR
out, how, end = ed(['G', 'hello'], disk=Disk({'PROG.B8S': '0 9-? ' + show}))
chk('n~? reads a line: its text, then a CR', (out, how), (NL * 2 + 'hello', 'end'))
chk('... and ref.py runs the same program (it echoes the keys)',
    LiteRef(('0 9-? ' + show).encode(), b'hello\r').run().decode('latin1'), 'hellohello')
out, how, end = ed(['G', 'abc'], disk=Disk({'PROG.B8S': '0 1-?'}))
chk('the address is the line\'s; the count is not used', (end.tos, bytes(end.m.memory[LINE:LINE + 4])), (LINE, b'abc\r'))
out, how, end = ed(['G', ''], disk=Disk({'PROG.B8S': '7 0 5-? ,'}))
chk('an empty line is the CR alone; what is under the count stays', (end.tos, end.nos), (13, 7))
out, how, end = ed(['G', 'one', 'two'], disk=Disk({'PROG.B8S': '0 9-?; 0 9-? ' + show}))
chk('the next line takes the place of the last', out, NL * 3 + 'two')
most = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'LITE.COM'), 'rb').read()[-1]
out, how, end = ed(['G', 'x' * most], disk=Disk({'PROG.B8S': '0 9-? ' + show}))
chk('a line as long as a line may be (the file\'s last byte: %d)' % most, out, NL * 2 + 'x' * most)
out, how, end = ed(['G', 'in', 'G', 'again', 'L1'], disk=Disk({'PROG.B8S': '[R 0 5-?] "a"$ R ' + show + ' "b"$'}))
chk('in a word, and the program goes on; the menu still works after', out,
    NL + 'a' + NL + 'inb' + NL + 'a' + NL + 'againb' + lst('[R 0 5-?] "a"$ R ' + show + ' "b"$'))
out, how, end = ed(['G', 'L1', 'D1', 'L1'], disk=Disk({'PROG.B8S': '0 9-? ' + show + '\r\n"z"$'}))
chk('a line that looks like a command is only text to the program', out, NL * 2 + 'L1z' + NL + lst('"z"$'))
out, how, end = ed(['G', b'\x03'], disk=Disk({'PROG.B8S': '"a"$ 0 9-?'}))
chk('Ctrl-C as the first key of the line leaves to CP/M (BDOS 10 does it)', (out, how), (NL + 'a', 'boot'))

# ---- leaving ---------------------------------------------------------------------
out, how, end = ed(['I', 'A', '', b'\x03', 'never'])
chk('Ctrl-C on an empty line leaves (BDOS 10 does it)', how, 'boot')

print('editor cases: %d  bad: %d' % (cases, bad))
sys.exit(1 if bad else 0)
