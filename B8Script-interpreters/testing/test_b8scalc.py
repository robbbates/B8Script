"""Tests for B8SCALC, the spreadsheet in programs/, on ref.py only.

usage: test_b8scalc.py

Scripted keys on a checked build, with the generic Z80 build's memory layout
(the .TXT needs a real build's room), for the .B8S and the .TXT; and the .B8S
must be the .TXT stripped. Ctrl-C is pressed during a formula by a timed key:
the formula prints dots, so the key comes once the output passes the point
where they start. An unchecked build gets only the message."""
import os, re, sys
here = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.normpath(os.path.join(here, '..', '..', 'programs'))
sys.path.insert(0, here)
from ref import Ref


def prog(name):
    return open(os.path.join(EXP, name), 'rb').read()


def screen(out):
    """What an 80 x 24 ANSI terminal shows after out: 24 lines."""
    scr = [[' '] * 80 for _ in range(24)]
    row = col = 0
    i = 0
    while i < len(out):
        m = re.match(rb'\x1b\[(\d+);(\d+)H|\x1b\[H\x1b\[J|\x1b\[K|\x1b\[\?25[hl]', out[i:])
        if m:
            t = m.group(0)
            if m.group(1):
                row, col = int(m.group(1)) - 1, int(m.group(2)) - 1
            elif t == b'\x1b[H\x1b[J':
                scr = [[' '] * 80 for _ in range(24)]
                row = col = 0
            elif t == b'\x1b[K':
                scr[row][col:] = [' '] * (80 - col)
            i += len(t)
            continue
        c = out[i]
        if c == 13:
            col = 0
        elif c == 10:
            row += 1
            if row > 23:
                scr = scr[1:] + [[' '] * 80]
                row = 23
        elif c == 8:
            col = max(0, col - 1)
        elif col < 80:
            scr[row][col] = chr(c)
            col += 1
        else:
            col += 1
        i += 1
    return [''.join(l) for l in scr]


Z80 = dict(prog_at=0x8300, let=0x8200, linebuf=0x8280, heaplim=0xF000)   # the generic Z80 build's layout


def calc(keys, f='B8SCALC.B8S', timed=()):
    """B8SCALC on a checked build after keys: (output, error, screen)."""
    r = Ref(prog(f), keys, checked=True, timed=timed, **Z80)       # the .TXT needs a real build's room
    o = r.run(400_000_000)
    return o, r.error, screen(o)



def cells(scr, *names):
    """The text shown in each named cell (B3: row 3, column B), stripped."""
    out = []
    for n in names:
        c, row = ord(n[0]) - 65, int(n[1:])
        out.append(scr[row + 1][4 + 9 * c:11 + 9 * c].strip())
    return out


def saved(o):
    """The text the last /S printed: the lines up to END, and END."""
    t = o[o.rindex(b'\x1b[H\x1b[J') + 6:]
    return t[:t.index(b'END')] + t[t.index(b'END'):].split(b'\r\n')[0] + b'\r\n'


def ed(text):
    """Edit the cell: Return, rub out what is there, type text, Return."""
    return b'\r' + b'\x08' * 30 + text + b'\r'


DOTS = ed(b"1( 46' 1)")         # a formula that never ends, printing dots


def ctlc_at(f):
    """How much output there is once DOTS is running: a timed Ctrl-C there comes
    during the formula."""
    r = Ref(prog(f), DOTS, checked=True, **Z80)
    try:
        r.run(300_000)
    except Exception:
        pass
    assert r.out.endswith(b'.' * 20)
    return [(len(r.out), 3)]


CALC_SHEET = (b'/f2' + ed(b'12.5') + b'k' + ed(b'-3') + b'k' + ed(b'A1 A2 T') + b'k' + ed(b'A1 A2 Q') +
              b'l' + ed(b'"Total') + b'k' + ed(b'1 3 0S') + b'k' + ed(b'"a/b /x') + b'iiiiil' +
              ed(b'B3 1+') + b'/f1')
CALC_SAVED = (b'A1 1250\r\nC1 B3 1+\r\nA2 300~\r\nA3 A1 A2 T\r\nA4 A1 A2 Q\r\nB4 "Total\r\n'
              b'B5 1 3 0S\r\nB6 "a/b /x\r\n#A 2\r\n#C 1\r\nEND %d\r\n')
CALC_SAVED %= sum(sum(l) for l in CALC_SAVED.split(b'\r\n')[:-2]) & 0xFFFF


def check_calc(ok, f):
    """B8SCALC's scripted tests, on f (the .B8S or the .TXT)."""
    t = f'CALC   {f}:'
    o, e, s = calc(ed(b'12') + b'k' + ed(b'30') + b'k' + ed(b'"Total amount') + b'l' + ed(b'A1 A2+'), f)
    ok(f'{t} numbers, a label, a formula', e is None and cells(s, 'A1', 'A2', 'A3', 'B3') ==
       ['12', '30', 'Total a', '42'] and s[0].startswith('B3   A1 A2+  =     42'))
    o, e, s = calc(ed(b'12') + b'k' + ed(b'30') + b'l' + ed(b'1A 2A+') + b'k' + ed(b'2 A 2 B+') + b'k' +
                   ed(b'A12 1+') + b'k' + ed(b'H20 C1 G7+ +'), f)
    ok(f'{t} rows from the stack (2A, 2 B), rows past 9, columns past A', e is None and
       cells(s, 'B2', 'B3', 'B4', 'B5') == ['42', '72', '1', '0'])
    o, e, s = calc(ed(b'B2 2*') + b'lk' + ed(b'21'), f)
    ok(f'{t} a forward reference', e is None and cells(s, 'A1', 'B2') == ['42', '21'])
    o, e, s = calc(ed(b'B1 2/; 10+') + b'l' + ed(b'A1'), f)
    ok(f'{t} a circular reference that settles', e is None and cells(s, 'A1', 'B1') == ['19', '19']
       and 'not settled' not in s[0] and s[2][3] == ' ')
    o, e, s = calc(ed(b'A1 1+') + b'l' + ed(b'A1') + b'k' + ed(b'7'), f)
    ok(f'{t} one that never settles', e is None and cells(s, 'A1', 'B1', 'B2') == ['30', '30', '7']
       and '(not settled)' in s[0] and s[2][3] == '*' and s[2][12] == '*' and s[3][12] == '['
       and s[22].startswith('Not settled after 10 passes'))
    o, e, s = calc(ed(b'5') + b'k' + ed(b'6') + b'k' + ed(b'7') + b'k' + ed(b'1 3 0S') + b'l' + ed(b'4 2 0S'), f)
    ok(f'{t} the range sum', e is None and cells(s, 'A4', 'B4') == ['18', '0'])
    o, e, s = calc(CALC_SHEET, f)
    ok(f'{t} the fixed-point helpers, formats, labels', e is None and
       cells(s, 'A1', 'A2', 'A3', 'A4', 'B4', 'B5', 'B6', 'C1') ==
       ['12.50', '-3.00', '-37.50', '-4.16', 'Total', '-2800', 'a/b /x', '0.1'])
    o, e, s = calc(ed(b'1 2') + b'k' + ed(b'1;') + b'k' + ed(b'') + b'k' + ed(b'4') + b'iii', f)
    ok(f'{t} two values and none are ERR, with the letter', e is None and cells(s, 'A1', 'A2', 'A3', 'A4') ==
       ['ERR S', 'ERR s', '', '4'] and s[0].startswith('A1   1 2  = ERR S'))
    o, e, s = calc(ed(b'+') + b'k' + ed(b'1 0/') + b'k' + ed(b'5 R') + b'k' + ed(b';') + b'k' +
                   ed(b'1 2 3') + b'iiiil' + ed(b'A1 A3 6+ +') + b'k' + ed(b'B1 2*') + b'k' + ed(b'1 0/') + b'k' +
                   ed(b'B2 1+'), f)
    ok(f'{t} each kind of bad formula is ERR, and the sheet goes on', e is None and
       cells(s, 'A1', 'A2', 'A3', 'A4', 'A5', 'B1', 'B2', 'B3', 'B4') ==
       ['ERR s', 'ERR Z', 'ERR U', 'ERR s', 'ERR S', '6', '12', 'ERR Z', '13'])
    o, e, s = calc(ed(b'A2 1+') + b'k' + ed(b'1 0/') + b'k' + ed(b'4') + b'i' + ed(b'1') + b'ik', f)
    ok(f'{t} an ERR cell is worth 0, and mending it mends the sheet', e is None and
       cells(s, 'A1', 'A2', 'A3') == ['2', '1', '4'])
    at = ctlc_at(f)
    o, e, s = calc(DOTS + b'k' + ed(b'A1 1+') + b'k' + ed(b'3') + b'k', f, at)
    ok(f'{t} Ctrl-C stops a formula: ERR B, and it isn\'t run again', e is None and
       cells(s, 'A1', 'A2', 'A3') == ['ERR B', '1', '3'])
    o, e, s = calc(DOTS + b'k' + ed(b'5') + b'i' + ed(b'7'), f, at)
    ok(f'{t} editing a stopped cell runs it again', e is None and cells(s, 'A1', 'A2') == ['7', '5'])
    o, e, s = calc(b'kkkk', f, [(len(calc(b'k', f)[0]), 3)])
    ok(f'{t} Ctrl-C outside a formula ends B8SCALC', e is None and o == calc(b'k', f)[0])
    o, e, s = calc(ed(b'200u! 1 0/') + b'k', f)
    ok(f'{t} B8SCALC\'s own error: the short report, and the end', e is None and
       re.search(rb'200u! 1 0/\r\nZ\d+$', o) is not None)
    o, e, s = calc(b'/f2' + ed(b'12.5') + b'\r', f)
    ok(f'{t} editing shows the text in the column\'s form', e is None and s[23].startswith('A1: 12.50'))
    o, e, s = calc(b'/f2' + ed(b'12.5') + b'\r\x08\x0875\r' + b'=\x1b' + b'\r' + b'\x08' * 9 + b'\r', f)
    ok(f'{t} editing a cell; Esc and an empty line keep it', e is None and cells(s, 'A1') == ['12.75'] and
       s[0].startswith('A1   1275  =  12.75'))
    o, e, s = calc(b'/f2' + ed(b'400') + ed(b'1.239'), f)
    ok(f'{t} too big for the column; extra places dropped', e is None and cells(s, 'A1') == ['1.23'])
    o, e, s = calc(ed(b'5') + b'l' + ed(b'1A') + b'/cn/cy', f)
    ok(f'{t} clearing a cell', e is None and cells(s, 'A1', 'B1') == ['5', ''] and s[0].startswith('B1   '))
    o, e, s = calc(ed(b'5') + b'l' + ed(b'1A') + b'/f2/zy', f)
    ok(f'{t} clearing the sheet', e is None and cells(s, 'A1', 'B1') == ['', ''] and
       all(c == '' for c in cells(s, *[ch + str(r) for ch in 'ABCDEFGH' for r in range(1, 21)])))
    o, e, s = calc(CALC_SHEET + b'/s', f)
    ok(f'{t} saving: the exact text', e is None and saved(o) == CALC_SAVED)
    for what, text in [('CR LF', CALC_SAVED), ('LF', CALC_SAVED.replace(b'\r\n', b'\n')),
                       ('CR, blank lines', CALC_SAVED.replace(b'\r\n', b'\r\r\r'))]:
        o, e, s = calc(ed(b'99') + b'/l' + text + b'x /s', f)
        ok(f'{t} loading it back ({what})', e is None and b'Read 8 cells. The sum is right.' in o and
           saved(o) == CALC_SAVED)
    padded = b'\r\n'.join(l.ljust(80) if l else l for l in CALC_SAVED.split(b'\r\n'))
    o, e, s = calc(ed(b'99') + b'/l' + padded + b'x /s', f)
    ok(f'{t} loading lines a terminal padded with spaces', e is None and
       b'Read 8 cells. The sum is right.' in o and saved(o) == CALC_SAVED)
    o, e, s = calc(ed(b'A2 1+   ') + b'/s', f)
    ok(f'{t} spaces at the end of a cell are dropped', e is None and b'A1 A2 1+\r\n' in o and
       b'A1 A2 1+ ' not in o)
    o, e, s = calc(CALC_SHEET + b'/l' + CALC_SAVED + b'x ', f)
    ok(f'{t} the loaded sheet shows as it did', e is None and s[1:22] == calc(CALC_SHEET, f)[2][1:22])
    o, e, s = calc(b'/l' + CALC_SAVED.replace(b'A1 A2 T', b'A1 2 T') + b'x ', f)
    ok(f'{t} a load with a character dropped', e is None and
       b'The sum is wrong: a character was lost. The sheet may be incomplete.' in o)
    o, e, s = calc(b'/l' + CALC_SAVED.replace(b'B6 "a/b', b'K6 "a/b') + b'x ', f)
    ok(f'{t} a load with a bad line', e is None and b'Lines not understood: 1.' in o)
    o, e, s = calc(ed(b'7') + b'/lA1 5\r\n\x1b', f)
    ok(f'{t} Esc cancels a load', e is None and b'Cancelled: the sheet is as it was.' in o)
    o, e, s = calc(b'\x1b[B\x1b[C\x1b[C\x1b[A\x1b[Dkkkkkkkkkkkkkkkkkkkkkkkkllllllllll' + ed(b'1') + b'/h', f)
    ok(f'{t} the arrows, the edges, the help', e is None and
       s[0].startswith('B8SCALC: a spreadsheet whose formulas are B8Script') and
       s[16].startswith('Press a key.') and b'H20  1  =      1' in o)
    o, e, s = calc(b'/h ', f)
    ok(f'{t} a key after the help shows the sheet again', e is None and s[1].strip().startswith('A        B'))
    o, e, s = calc(b'/qn/qy', f)
    ok(f'{t} quit', e is None and o.endswith(b'Quit? (y/n) \x1b[K\x1b[H\x1b[J'))


if __name__ == '__main__':
    bad = 0
    def ok(what, cond):
        global bad
        bad += not cond
        print(f'{"PASS" if cond else "FAIL"}  {what}')
    import b8strip
    ok('CALC   B8SCALC.B8S is B8SCALC.TXT stripped', b8strip.strip(prog('B8SCALC.TXT')) == prog('B8SCALC.B8S'))
    for f in ('B8SCALC.B8S', 'B8SCALC.TXT'):
        check_calc(ok, f)
    r = Ref(prog('B8SCALC.B8S'), b'', checked=False, **Z80)
    ok('CALC   an unchecked build: the message, and the end',
       r.run(1_000_000) == b'B8SCALC needs a checked build: it uses the error event.\r\n')
    print('all passed' if not bad else f'{bad} failed')
    sys.exit(bad > 0)
