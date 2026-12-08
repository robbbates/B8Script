"""Tests for the programs in programs/ that are not Tiny BASIC: SIEVE, PI, MANDEL, MON, B8SCALC.

usage: test_programs.py            check them on ref.py
       test_programs.py OUT        and on every build in OUT (as built by build.sh)

ref.py's output is checked against models written here in Python: SIEVE's text,
from Gilbreath's sieve, PI's digits (themselves checked against Machin's formula), MANDEL's picture
with the same 16-bit arithmetic, MON's lines, and B8SCALC's screen and saved text
after scripted keys (on a checked build, the .TXT too). Then every build must print what
ref.py prints. MON's start-up line names the heap top, which differs between
builds, so its first line is left out; its R command runs one RET of the build's
CPU, which ref.py can't, so that part is checked by the build alone."""
import re, sys, os, glob
here = os.path.dirname(os.path.abspath(__file__))
PROGS = os.path.normpath(os.path.join(here, '..', '..', 'programs'))
sys.path.insert(0, here)
from ref import Ref


def tdiv(a, b):                         # '/' truncates toward zero
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def sieve_count():
    """Gilbreath's sieve, as SIEVE.TXT does it: 1899."""
    size = 8190
    flags = [True] * (size + 1)
    count = 0
    for i in range(size + 1):
        if flags[i]:
            prime = i + i + 3
            k = i + prime
            while k <= size:
                flags[k] = False
                k += prime
            count += 1
    return count


def sieve_text(n):
    """SIEVE's output after n is typed."""
    return (b'SIEVE: the BYTE benchmark. Iterations? %d\r\n%d iterations\r\n\r\n%d primes\r\n'
            % (n, n, sieve_count() if n else 0))


def pi_digits(n):
    """The spigot of Rabinowitz and Wagon, as PI.TXT does it."""
    L = n * 10 // 3 + 1
    a = [2] * L
    out = []; nines = 0; pre = -1
    for _ in range(n):
        q = 0
        for i in range(L, 0, -1):
            x = 10 * a[i - 1] + q * i
            assert x < 32768                # it must fit in a cell
            a[i - 1] = x % (2 * i - 1)
            q = x // (2 * i - 1)
        a[0] = q % 10; q //= 10
        if q == 9:
            nines += 1
        elif q == 10:
            out.append(pre + 1); out += [0] * nines; pre = 0; nines = 0
        else:
            if pre >= 0:
                out.append(pre)
            pre = q
            out += [9] * nines; nines = 0
    out.append(pre)
    return ''.join(map(str, out))


def machin(n):
    s = 10 ** (n + 10)
    def at(x):
        t = s // x; r = t; k = 1; sg = -1
        while t:
            t //= x * x; r += sg * (t // (2 * k + 1)); sg = -sg; k += 1
        return r
    return str(4 * (4 * at(5) - at(239)))[:n]


def pi_text(n):
    d = pi_digits(n + 5)[:n]
    assert d == machin(n)
    out = ''
    for c, ch in enumerate(d):
        if c > 1 and (c - 1) % 10 == 0:
            out += '\r\n  ' if (c - 1) % 50 == 0 else ' '
        out += ch + ('.' if c == 0 else '')
    return (out + '\r\n').encode()


def mandel_text():
    shades = '  .,:;-~=+*xo%#&@'
    out = ''
    for r in range(22):
        v = r * 7 - 77
        for c in range(78):
            u = tdiv(c * 5, 2) - 141
            x = y = k = 0
            while True:
                if ((x + 128) & 32767) >= 257 or ((y + 128) & 32767) >= 257:
                    break
                a = tdiv(x * x, 64); b = tdiv(y * y, 64)
                if a + b > 256:
                    break
                y = tdiv(x * y, 32) + v; x = a - b + u; k += 1
                if k >= 16:
                    break
            out += shades[k]
        out += '\r\n'
    return out.encode()


# MON: bytes stored, shown, a range of them last (a key stops a range, so nothing
# may follow it), all at C000h, which is free memory on every build.
MON_IN = (b'C000: 48 49 0D ff 7e 41 00 01 02 03 04 05\r'
          b': 06 07 08 09 0A 0B 0C 0D 0E 0F 10 11\r: 20 21 22 23 24 25 26 27 28 29 2A 2B\r'
          b'C000\r\r?\rc002.c005\rC000.C021\r')
MON_OUT = [b'*C000: 48 49 0D ff 7e 41 00 01 02 03 04 05', b'*: 06 07 08 09 0A 0B 0C 0D 0E 0F 10 11',
           b'*: 20 21 22 23 24 25 26 27 28 29 2A 2B', b'*C000',
           b'C000: 48 49 0D FF 7E 41 00 01 02 03 04 05 06 07 08 09  HI..~A..........',
           b'*', b'C010: 0A 0B 0C 0D 0E 0F 10 11 20 21 22 23 24 25 26 27  ........ !"#$%&\'',
           b'*?', b'  XXXX  XXXX.YYYY  XXXX: hh hh  : hh  XXXXR  Return: next 16  Q: quit',
           b'*c002.c005', b'C002: 0D FF 7E 41                                      ..~A',
           b'*C000.C021', b'C000: 48 49 0D FF 7E 41 00 01 02 03 04 05 06 07 08 09  HI..~A..........',
           b'C010: 0A 0B 0C 0D 0E 0F 10 11 20 21 22 23 24 25 26 27  ........ !"#$%&\'',
           b'C020: 28 29                                            ()', b'*']

# B8SCALC on every build: formulas with brackets edited in place (the base and fast
# builds' skip cache would skip a new formula by the old one's brackets if the
# program didn't flush it), a format, a sum, a circular reference, then a save.
CALC_IN = (b'\r0( 11111 0)( 3 0)\r\r' + b'\x08' * 20 + b'0( 1 0)( 4 0)\r'
           b'l\r1A 2* 1 1 0S+\rk/f2\r12.5\rj\r1A 1+\r/s')

RUNS = [('SIEVE.B8S', b'1\r'), ('PI.B8S', b'60\r'), ('MANDEL.B8S', b''), ('MON.B8S', MON_IN),
        ('B8SCALC.B8S', CALC_IN)]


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


def calc(keys, f='B8SCALC.B8S'):
    """B8SCALC on a checked build after keys: (output, error, screen)."""
    r = Ref(prog(f), keys, checked=True, **Z80)       # the .TXT needs a real build's room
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


CALC_SHEET = (b'/f2' + ed(b'12.5') + b'k' + ed(b'-3') + b'k' + ed(b'1A 2A T') + b'k' + ed(b'1A 2A Q') +
              b'l' + ed(b'"Total') + b'k' + ed(b'1 3 0S') + b'k' + ed(b'"a/b /x') + b'iiiiil' +
              ed(b'3B 1+') + b'/f1')
CALC_SAVED = (b'A1 1250\r\nC1 3B 1+\r\nA2 300~\r\nA3 1A 2A T\r\nA4 1A 2A Q\r\nB4 "Total\r\n'
              b'B5 1 3 0S\r\nB6 "a/b /x\r\n#A 2\r\n#C 1\r\nEND %d\r\n')
CALC_SAVED %= sum(sum(l) for l in CALC_SAVED.split(b'\r\n')[:-2]) & 0xFFFF


def check_calc(ok, f):
    """B8SCALC's scripted tests, on f (the .B8S or the .TXT)."""
    t = f'CALC   {f}:'
    o, e, s = calc(ed(b'12') + b'k' + ed(b'30') + b'k' + ed(b'"Total amount') + b'l' + ed(b'1A 2A+'), f)
    ok(f'{t} numbers, a label, a formula', e is None and cells(s, 'A1', 'A2', 'A3', 'B3') ==
       ['12', '30', 'Total a', '42'] and s[0].startswith('B3   1A 2A+  =     42'))
    o, e, s = calc(ed(b'2B 2*') + b'lk' + ed(b'21'), f)
    ok(f'{t} a forward reference', e is None and cells(s, 'A1', 'B2') == ['42', '21'])
    o, e, s = calc(ed(b'1B 2/; 10+') + b'l' + ed(b'1A'), f)
    ok(f'{t} a circular reference that settles', e is None and cells(s, 'A1', 'B1') == ['19', '19']
       and 'not settled' not in s[0] and s[2][3] == ' ')
    o, e, s = calc(ed(b'1A 1+') + b'l' + ed(b'1A') + b'k' + ed(b'7'), f)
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
    ok(f'{t} two values and none are ERR', e is None and cells(s, 'A1', 'A2', 'A3', 'A4') ==
       ['ERR', 'ERR', '', '4'] and s[0].startswith('A1   1 2  = ERR'))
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
    o, e, s = calc(CALC_SHEET + b'/l' + CALC_SAVED + b'x ', f)
    ok(f'{t} the loaded sheet shows as it did', e is None and s[1:22] == calc(CALC_SHEET, f)[2][1:22])
    o, e, s = calc(b'/l' + CALC_SAVED.replace(b'1A 2A T', b'1A 2 T') + b'x ', f)
    ok(f'{t} a load with a character dropped', e is None and
       b'The sum is wrong: a character was lost. The sheet may be incomplete.' in o)
    o, e, s = calc(b'/l' + CALC_SAVED.replace(b'B6 "a/b', b'K6 "a/b') + b'x ', f)
    ok(f'{t} a load with a bad line', e is None and b'Lines not understood: 1.' in o)
    o, e, s = calc(ed(b'7') + b'/lA1 5\r\n\x1b', f)
    ok(f'{t} Esc cancels a load', e is None and b'Cancelled: the sheet is as it was.' in o)
    o, e, s = calc(b'\x1b[B\x1b[C\x1b[C\x1b[A\x1b[Dkkkkkkkkkkkkkkkkkkkkkkkkllllllllll' + ed(b'1') + b'/h ', f)
    ok(f'{t} the arrows, the edges, the help', e is None and s[0].startswith('Keys') and
       b'H20  1  =      1' in o)
    o, e, s = calc(b'/qn/qy', f)
    ok(f'{t} quit', e is None and o.endswith(b'Quit? (y/n) \x1b[K\x1b[H\x1b[J'))


def prog(name):
    return open(os.path.join(PROGS, name), 'rb').read()


def check_ref():
    bad = 0
    def ok(what, cond):
        nonlocal bad
        bad += not cond
        print(f'{"PASS" if cond else "FAIL"}  {what}')
    ok('SIEVE  the model counts 1899 primes', sieve_count() == 1899)
    for f in ('SIEVE.B8S', 'SIEVE.TXT'):
        for n in (0, 1, 2):
            r = Ref(prog(f), b'%d\r' % n, checked=True)
            ok(f'SIEVE  {f}, {n} iterations', r.run(100_000_000) == sieve_text(n) and r.error is None)
    for n in (1, 7, 50, 250):
        o = Ref(prog('PI.B8S'), b'%d\r' % n).run(400_000_000)
        ok(f'PI     {n} digits', o.split(b'\r\n', 1)[1] == pi_text(n))
    o = Ref(prog('PI.B8S'), b'999\r').run(400_000_000)
    ok('PI     999 is taken as 250', o.split(b'\r\n', 1)[1] == pi_text(250))
    ok('MANDEL the picture', Ref(prog('MANDEL.B8S'), b'').run(100_000_000) == mandel_text())
    o = Ref(prog('MON.B8S'), MON_IN).run(50_000_000).split(b'\r\n')
    ok('MON    store, show, help, ranges', o[2:] == MON_OUT)
    o = Ref(prog('MON.B8S'), b'q\r').run(5_000_000)
    ok('MON    Q quits', o.endswith(b'*q\r\n'))
    import b8strip
    ok('CALC   B8SCALC.B8S is B8SCALC.TXT stripped', b8strip.strip(prog('B8SCALC.TXT')) == prog('B8SCALC.B8S'))
    for f in ('B8SCALC.B8S', 'B8SCALC.TXT'):
        check_calc(ok, f)
    return bad


def runner(cpu, base, cpm):
    ret = {'6502': 0x60, '6809': 0x39, 'win32': 0xC3}.get(cpu, 0xC9)
    def run(p, inp):
        if cpu in ('z80', '8080'):
            r = harness_z80.Run(base + '.hex', base + '.lst', p, inp, cpu=cpu, mode='cpm' if cpm else 'generic',
                                maxticks=20_000_000_000)
        elif cpu == '6502':
            r = harness_6502.Run(base + '.hex', base + '.lst', p, inp, maxsteps=400_000_000)
        elif cpu == '6809':
            r = harness_6809.Run(base + '.hex', base + '.lst', p, inp, maxops=400_000_000)
        else:
            r = harness_win32.Run(base + '.EXE', p, inp, maxinstr=4_000_000_000)
        return r.run()
    return run, ret


def check_builds(out):
    global harness_z80, harness_6502, harness_6809, harness_win32
    import harness_z80, harness_6502, harness_6809, harness_win32
    bad = 0
    for cpu in ('z80', '8080', '6502', '6809', 'win32'):
        for f in sorted(glob.glob(f'{out}/{cpu}/*.hex') + glob.glob(f'{out}/{cpu}/*.EXE')):
            base, name = f[:-4], os.path.basename(f[:-4])
            if '-ed' in name or re.fullmatch(r'B8SU?[SF]?E', name):      # the editors run no file
                continue
            cpm = '-cpm' in name
            run, ret = runner(cpu, base, cpm)
            fails = []
            for p, inp in RUNS:
                exp = Ref(prog(p), inp, cpm=cpm).run(400_000_000)
                got = run(prog(p), inp)
                if p == 'MON.B8S':
                    exp, got = exp.split(b'\r\n', 1)[1], got.split(b'\r\n', 1)[1]
                if got != exp:
                    fails.append(p)
            # R: one RET, then the monitor goes on
            got = run(prog('MON.B8S'), b'C000: %02X\rC000R\rC000\r' % ret)
            if b'*C000R\r\n*C000\r\nC000: %02X' % ret not in got:
                fails.append('MON R')
            bad += len(fails)
            print(f'{name:24} {"PASS" if not fails else "FAIL: " + ", ".join(fails)}', flush=True)
    return bad


if __name__ == '__main__':
    bad = check_ref()
    if len(sys.argv) > 1:
        bad += check_builds(sys.argv[1])
    print('programs:', 'all pass' if not bad else f'{bad} FAILED')
    sys.exit(1 if bad else 0)
