"""Tests for the programs in programs/ that are not Tiny BASIC: SIEVE, PI, MANDEL, MON, HEXLOAD, EVENTS, FORM,
and their small-screen copies in programs/small/: MANDEL31 and MON30.

usage: test_programs.py            check them on ref.py
       test_programs.py OUT        and on every build in OUT (as built by build.sh, and
                                   run_c.py for out/c)

ref.py's output is checked against models written here in Python: SIEVE's text,
from Gilbreath's sieve, PI's digits (themselves checked against Machin's formula), MANDEL's picture
with the same 16-bit arithmetic (MANDEL31's too), and MON's and MON30's lines. Then
every build must print what ref.py prints. MON's start-up line names the heap top,
which differs between builds, so it is left out (MON30's too); MON's R command runs one RET of the build's
CPU, which ref.py can't, so that part is checked by the build alone.

EVENTS is played through its stops (EVENTS_CASES), each on a checked and an
unchecked ref.py (or only the kind the case is for), and checked for the
messages it must print; its .TXT and .B8S must print the same. On the builds,
each case runs on checked and unchecked builds alike and is compared with a
ref.py of the same kind, since EVENTS takes another road on a checked build.
Ctrl-C is typed as a key, as the keyboard sends it; a break report is compared
by its shape, as test_events.py does."""
import re, sys, os, glob
here = os.path.dirname(os.path.abspath(__file__))
PROGS = os.path.normpath(os.path.join(here, '..', '..', 'programs'))
sys.path.insert(0, here)
from ref import Ref
from test_events import norm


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
    return (b'SIEVE: the BYTE benchmark.\r\nIterations? %d\r\n%d iterations\r\n\r\n%d primes\r\n'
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
            out += '\r\n  ' if (c - 1) % 20 == 0 else ' '
        out += ch + ('.' if c == 0 else '')
    return (out + '\r\n').encode()


def mandel_text(rows=22, cols=78, du=5, dv=7, v0=77):
    """MANDEL's picture; MANDEL31's is mandel_text(11, 31, 13, 15, 75): u goes up
    du/2 a column (truncated), v dv a row from -v0."""
    shades = '  .,:;-~=+*xo%#&@'
    out = ''
    for r in range(rows):
        v = r * dv - v0
        for c in range(cols):
            u = tdiv(c * du, 2) - 141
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
           b'*?', b'XXXX .YYYY :hh R Q',
           b'*c002.c005', b'C002: 0D FF 7E 41                                      ..~A',
           b'*C000.C021', b'C000: 48 49 0D FF 7E 41 00 01 02 03 04 05 06 07 08 09  HI..~A..........',
           b'C010: 0A 0B 0C 0D 0E 0F 10 11 20 21 22 23 24 25 26 27  ........ !"#$%&\'',
           b'C020: 28 29                                            ()', b'*']

# MON30: the same, 8 bytes a line and no text column (and it reads a line of 30 at most)
MON30_IN = (b'C000: 48 49 0D ff 7e 41 00 01\r: 02 03 04 05 06 07 08 09 0A\r'
            b'C000\r\r?\rc002.c005\rC000.C010\r')
MON30_OUT = [b'*C000: 48 49 0D ff 7e 41 00 01', b'*: 02 03 04 05 06 07 08 09 0A', b'*C000',
             b'C000: 48 49 0D FF 7E 41 00 01 ', b'*', b'C008: 02 03 04 05 06 07 08 09 ',
             b'*?', b'XXXX .YYYY :hh R Q',
             b'*c002.c005', b'C002: 0D FF 7E 41 ',
             b'*C000.C010', b'C000: 48 49 0D FF 7E 41 00 01 ', b'C008: 02 03 04 05 06 07 08 09 ',
             b'C010: 0A ', b'*']

# HEXLOAD: an Intel HEX file with CR LF line ends: data at two places, a type 04
# record (passed over), a record in lower case, one with a bad checksum (stored,
# and counted), then the end record.
def hexrec(addr, typ, data, bad=False):
    b = [len(data), addr >> 8, addr & 255, typ] + list(data)
    return (':' + ''.join('%02X' % x for x in b + [((-sum(b)) & 255) ^ bad])).encode()


HEX_DATA = {0xC000: bytes(range(16)), 0xC010: bytes(range(0xF0, 0x100)), 0xC020: b'Hi!'}
HEX_LINES = [hexrec(0xC000, 0, HEX_DATA[0xC000]), hexrec(0xC010, 0, HEX_DATA[0xC010]),
             hexrec(0, 4, b'\0\0'), hexrec(0xC020, 0, HEX_DATA[0xC020]).lower(),
             hexrec(0xC030, 0, b'\x55\xAA', bad=True), hexrec(0, 1, b'')]
HEX_IN = b'\r\n'.join(HEX_LINES) + b'\r\n'

RUNS = [('SIEVE.B8S', b'1\r'), ('PI.B8S', b'60\r'), ('MANDEL.B8S', b''), ('MON.B8S', MON_IN),
        ('small/MANDEL31.B8S', b''), ('small/MON30.B8S', MON30_IN),
        ('HEXLOAD.B8S', HEX_IN), ('FORM.B8S', b'Robb\tllllllllllljj\t \t \t \tlllllll\t\r')]


def prog(name):
    return open(os.path.join(PROGS, name), 'rb').read()


# ---- EVENTS ----
CC = b'\x03'
BYE = b'\x1b[?25h\r\n\r\nGoodbye from EVENTS, at stop %d.\r\n'
NEXT = b'Press a key for the next one.'


def letter(c, at):
    """What [0 prints for an error: its letter, and the character its place points at."""
    return (b'[0 got the letter \x1b[K%s\x1b[16;1Hand the place, the address of\x1b[K\x1b[17;1H'
            b'the character that failed. It\x1b[K\x1b[18;1Hpoints at \x1b[K%s' % (c, at))


# (name, input, timed keys, which builds: 'c' checked, 'u' unchecked, 'b' both,
#  check(output, checked): True if the output is right)
EVENTS_CASES = [
    ('Ctrl-C at the title: no [1 yet, so it ends at once', CC, [], 'b',
     lambda o, c: o.endswith(BYE % 0) and (b'\r\nErr B @ ' in o) == c and b'Stop 1' not in o),
    ('stop 1: [3 counts while 0? waits', b'a', [(1000, b'k')], 'b',
     lambda o, c: idle_count(o)),
    ('stop 1: a key typed before the wait: [3 never runs', b'ab', [], 'b',
     lambda o, c: b'Count: 0\x1b[11;1H[3 ran 0 times' in o),
    ('stop 2: Ctrl-C answered y, then Y: it carries on', b'abc' + CC + b'y' + CC + b'Yd', [], 'b',
     lambda o, c: b'Ctrl-Cs so far: 1' in o and b'Ctrl-Cs so far: 2' in o and b'Stop 3 of 4' in o),
    ('stop 2: other keys are read again until y', b'abc' + CC + b'q y' + b'd', [], 'b',
     lambda o, c: o.count(b'Continue?') == 2 and b'Ctrl-Cs so far: 1' in o and b'Stop 3 of 4' in o),
    ('stop 2: Ctrl-C answered n: the tour ends', b'abc' + CC + b'n', [], 'b',
     lambda o, c: o.endswith(b'Continue? (y/n)\x1b[K' + BYE % 2) and b'Err' not in o),
    ('stop 2: two quick Ctrl-Cs stop it, whatever [1 would say', b'abc' + CC + CC, [], 'b',
     lambda o, c: o.endswith(BYE % 2) and b'Continue?\x1b' not in o and (b'\r\nErr B @ ' in o) == c),
    ('stop 3, checked: three mistakes, each caught by [0', b'abcdxyzwv', [], 'c',
     lambda o, c: (letter(b'Z', b'/') in o and letter(b's', b';') in o and letter(b'U', b'Q') in o
                   and o.count(NEXT) == 2 and b'Stop 4 of 4' in o and o.endswith(BYE % 4) and b'Err' not in o)),
    ('stop 3, checked: Ctrl-C in [0\'s wait, answered y', b'abcdx' + CC + b'yyzwv', [], 'c',
     lambda o, c: b'Ctrl-Cs so far: 1' in o and letter(b'U', b'Q') in o and o.endswith(BYE % 4)),
    ('stop 3, unchecked: [0 never runs, so the mistakes are skipped', b'abcdef', [], 'u',
     lambda o, c: (b'This build is unchecked' in o and b'Mistake' not in o and b'Stop 4 of 4' in o
                   and o.endswith(BYE % 4))),
    ('stop 4: the whole tour, and [2 says goodbye', b'abcdxyzwv', [], 'b',
     lambda o, c: o.endswith(b'Press a key to end the tour.' + BYE % 4)),
]


def idle_count(o):
    """[3 ran some times, showed each count in turn, and the screen says how many."""
    m = re.search(rb'\[3 ran (\d+) times', o)
    n = int(m.group(1)) if m else 0
    shown = [int(x) for x in re.findall(rb'Count: (\d+)', o)]
    return n > 0 and shown == list(range(n + 1))


def events_kinds(which):
    return {'c': (True,), 'u': (False,), 'b': (False, True)}[which]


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
        ok(f'PI     {n} digits', o.split(b'\r\n', 2)[2] == pi_text(n))
    o = Ref(prog('PI.B8S'), b'999\r').run(400_000_000)
    ok('PI     999 is taken as 250', o.split(b'\r\n', 2)[2] == pi_text(250))
    ok('MANDEL the picture', Ref(prog('MANDEL.B8S'), b'').run(100_000_000) == mandel_text())
    o = Ref(prog('MON.B8S'), MON_IN).run(50_000_000).split(b'\r\n')
    ok('MON    store, show, help, ranges', o[2:] == MON_OUT)
    o = Ref(prog('MON.B8S'), b'q\r').run(5_000_000)
    ok('MON    Q quits', o.endswith(b'*q\r\n'))
    for f in ('HEXLOAD.B8S', 'HEXLOAD.TXT'):
        r = Ref(prog(f), HEX_IN, checked=True)
        o = r.run(50_000_000)
        ok(f'HEXLOAD {f}: the data stored, the counts', all(bytes(r.m[a:a + len(d)]) == d for a, d in HEX_DATA.items())
           and bytes(r.m[0xC030:0xC032]) == b'\x55\xAA' and o.endswith(b'Records: 6, bad: 1\r\n') and r.error is None)
    for f in ('MANDEL31.B8S', 'MANDEL31.TXT'):
        ok(f'MANDEL31 {f}: the picture', Ref(prog('small/' + f), b'').run(100_000_000) == mandel_text(11, 31, 13, 15, 75))
    for f in ('MON30.B8S', 'MON30.TXT'):
        o = Ref(prog('small/' + f), MON30_IN).run(50_000_000).split(b'\r\n')
        ok(f'MON30  {f}: store, show, help, ranges', o[0].startswith(b'MON30 ') and o[2:] == MON30_OUT)
        o = Ref(prog('small/' + f), b'q\r').run(5_000_000)
        ok(f'MON30  {f}: Q quits', o.endswith(b'*q\r\n'))
    # FORM: every widget changed, then OK (experiments/objects/test_objects.py has the rest)
    keys = b'Robb\tllllllllllljj\t \t \t \tlllllll\t\r'
    want = b'Name   Robb\r\nLevel  7\r\nColour Blue \r\nSound  off\r\nHints  on \r\nVolume 8\r\n'
    for f in ('FORM.B8S', 'FORM.TXT'):
        r = Ref(prog(f), keys, checked=True)
        o = r.run(20_000_000)
        ok(f'FORM   {f}: every widget, then OK', r.error is None and o.endswith(want))
    for name, inp, timed, which, good in EVENTS_CASES:
        for checked in events_kinds(which):
            outs = []
            for f in ('EVENTS.B8S', 'EVENTS.TXT'):
                r = Ref(prog(f), inp, timed=timed, checked=checked)
                outs.append(r.run(20_000_000))
            kind = 'checked' if checked else 'unchecked'
            ok(f'EVENTS {name} ({kind})', good(outs[0], checked) and norm(outs[0]) == norm(outs[1]))
    return bad


def runner(cpu, base, cpm):
    ret = {'6502': 0x60, '6809': 0x39, 'win32': 0xC3}.get(cpu, 0xC9)
    def run(p, inp, timed=()):
        if cpu in ('z80', '8080'):
            r = harness_z80.Run(base + '.hex', base + '.lst', p, inp, cpu=cpu, mode='cpm' if cpm else 'generic',
                                maxticks=20_000_000_000, timed=timed)
        elif cpu == '6502':
            r = harness_6502.Run(base + '.hex', base + '.lst', p, inp, maxsteps=400_000_000, timed=timed)
        elif cpu == '6809':
            r = harness_6809.Run(base + '.hex', base + '.lst', p, inp, maxops=400_000_000, timed=timed)
        elif cpu == 'c':                # its ` runs the test host's code: C9h returns
            r = harness_c.Run(base, p, inp, timed=timed)
        else:
            r = harness_win32.Run(base + '.EXE', p, inp, maxinstr=4_000_000_000, timed=timed)
        return r.run()
    return run, ret


def is_checked(cpu, name):
    """Is this build a checked one? Its name says: -chk on the 8-bit CPUs, harness-chk
    for the C interpreter, and on Windows every runner but B8SU..."""
    if cpu == 'win32':
        return not name.startswith('B8SU')
    return name.endswith('-chk')


def check_builds(out, cpus=('z80', '8080', '6502', '6809', 'win32', 'c')):
    global harness_z80, harness_6502, harness_6809, harness_win32, harness_c
    import importlib
    bad = 0
    for cpu in cpus:
        if cpu == 'c':
            builds = sorted(glob.glob(f'{out}/c/harness*'))
        else:
            builds = sorted(glob.glob(f'{out}/{cpu}/*.hex') + glob.glob(f'{out}/{cpu}/*.EXE'))
        if builds:                      # (the harness of a CPU that was built)
            m = 'harness_' + {'8080': 'z80'}.get(cpu, cpu)
            globals()[m] = importlib.import_module(m)
        for f in builds:
            base, name = (f, os.path.basename(f)) if cpu == 'c' else (f[:-4], os.path.basename(f[:-4]))
            if '-ed' in name or re.fullmatch(r'B8SU?[SF]?E', name):      # the editors run no file
                continue
            cpm = '-cpm' in name
            run, ret = runner(cpu, base, cpm)
            fails = []
            for p, inp in RUNS:
                exp = Ref(prog(p), inp, cpm=cpm).run(400_000_000)
                got = run(prog(p), inp)
                if p in ('MON.B8S', 'small/MON30.B8S'):        # (from the line after the heap top's)
                    k = 1
                    exp, got = exp.split(b'\r\n', k)[k], got.split(b'\r\n', k)[k]
                if got != exp:
                    fails.append(p)
            # R: one RET, then the monitor goes on
            got = run(prog('MON.B8S'), b'C000: %02X\rC000R\rC000\r' % ret)
            if b'*C000R\r\n*C000\r\nC000: %02X' % ret not in got:
                fails.append('MON R')
            checked = is_checked(cpu, name)
            for n, (case, inp, timed, which, _) in enumerate(EVENTS_CASES):
                if checked not in events_kinds(which):
                    continue
                for f in ('EVENTS.B8S', 'EVENTS.TXT'):
                    exp = Ref(prog(f), inp, timed=timed, checked=checked, cpm=cpm).run(20_000_000)
                    if norm(run(prog(f), inp, timed)) != norm(exp):
                        fails.append(f'EVENTS {f[-3:]} case {n + 1}')
            bad += len(fails)
            print(f'{name:24} {"PASS" if not fails else "FAIL: " + ", ".join(fails)}', flush=True)
    return bad


if __name__ == '__main__':
    bad = check_ref()
    if len(sys.argv) > 1:
        bad += check_builds(sys.argv[1])
    print('programs:', 'all pass' if not bad else f'{bad} FAILED')
    sys.exit(1 if bad else 0)
