"""Test B8SMON and B8SMONP against the card model (cf-storage/cfmodel.py).

    python3 test_mini.py [ref] [z80] [8080] [6502] [6809] [depth]

With no names it runs them all. B8SMON.TXT (a card in the memory map) runs on
ref.py and the 6502 and 6809 builds, B8SMONP.TXT (a card on I/O ports) on the
Z80 and 8080 builds, each base, generic, checked and unchecked: the builds come
from B8Script-interpreters/testing/out/ (see cf-storage/README.md for how to
make them). Each .B8S is made from its .TXT first. The card is reached as
cf-storage/test_cf.py reaches it, and its pieces are used from there.

Every build gets the same sessions, typed at the monitor:
  MON    MON's own command test (test_programs.py: MON_IN and MON_OUT), with
         B8SMON's reminder line in place of MON's, and no card error at start;
  HEX    L loads HEXLOAD's test file (HEX_IN): the memory, the counts;
  SECT   a 512-byte pattern loaded with L and written to sectors 0, 300 and
         40000 with >, read back elsewhere with <, and compared in memory and
         in the card's image; a sector never written; a sector past the end,
         read and written, each printing the card's error (10). The model must
         have seen no protocol fault;
  G      a B8Script text stored with : and run with G, and another loaded with
         L and run (a word it defines, and one that uses the monitor's own);
  INIT   a card that refuses 8-bit mode: the start says so.

`depth` runs the sessions of B8SMON on ref.py (unchecked) and prints how deep
the data stack and the return stack went in each, the way stackdepth.py
measures a program (that script takes only programs it finds in games/ and
programs/).
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TESTING = os.path.join(HERE, '..', '..', 'B8Script-interpreters', 'testing')
CF = os.path.join(HERE, '..', 'cf-storage')
sys.path.insert(0, TESTING)
sys.path.insert(0, CF)

import b8strip
import test_cf
import test_programs as tp
from cfmodel import Card, ABRT

REMINDER = b'XXXX .YYYY :hh R G <n >n L Q'      # B8SMON's, in place of MON's
BUF = 0xC000                                           # free memory on every build


def strip(name):
    """Make NAME.B8S from NAME.TXT and return it."""
    out = b8strip.strip(open(os.path.join(HERE, name + '.TXT'), 'rb').read())
    with open(os.path.join(HERE, name + '.B8S'), 'wb') as f:
        f.write(out)
    return out


def ihex(addr, data, width=16):
    """An Intel HEX file for data at addr, width bytes a record, CR LF line ends."""
    lines = [tp.hexrec(addr + i, 0, data[i:i + width]) for i in range(0, len(data), width)]
    return b'\r\n'.join(lines) + b'\r\n'


END = tp.hexrec(0, 1, b'') + b'\r\n'


def hexpairs(s):
    return ' '.join('%02X' % b for b in s).encode()


# ---- the sessions ---------------------------------------------------------------

def pat(n, k=0):
    """512 bytes unlike any other (n tells the sectors apart, k the buffers)."""
    return bytes((7 * i + 11 * n + k) & 255 for i in range(512))


A, B = pat(1), pat(2)
SECT_IN = (b'L\r' + ihex(BUF, A) + ihex(BUF + 0x400, B) + END
           + b'C000>0000\r'                  # A to sector 0
           + b'C400>012C\r'                  # B to sector 300
           + b'C000>9C40\r'                  # A to sector 40000
           + b'C800<0000\rCA00<012C\rCC00<9C40\r'   # back, elsewhere
           + b'CE00<0005\r'                  # sector 5 never written: the fill
           + b'C000<EA60\r'                  # past the end (60000): read ...
           + b'C000>EA60\r'                  # ... and write
           + b'CE00.CE0F\r')                 # one line, so no key look follows


def sect_check(out, peek, card, ended):
    bad = []
    for n, want in ((0, A), (300, B), (40000, A)):
        if card.image.get(n) != want:
            bad.append('sector %d of the image is wrong' % n)
    if sorted(card.image) != [0, 300, 40000]:
        bad.append('image holds sectors %s' % sorted(card.image))
    for at, want, what in ((0xC800, A, 'sector 0'), (0xCA00, B, 'sector 300'), (0xCC00, A, 'sector 40000'),
                           (0xCE00, bytes([test_cf.FILL]) * 512, 'sector 5')):
        if bytes(peek(at + i) for i in range(512)) != want:
            bad.append('%s read back wrong' % what)
    if out.count(b'Card error 10\r\n') != 2 or out.count(b'Card error') != 2:
        bad.append('the errors: %r' % out[-120:])
    if b'65 records, 0 bad' not in out:
        bad.append('the HEX counts: %r' % out[:120])
    if card.faults:
        bad.append('protocol faults: %s' % card.faults[:5])
    return bad


TEXT1 = b'"HI"$'                               # prints HI
TEXT2 = b'[W"ok"$]W 65\''                      # a word of its own, then a letter
TEXT3 = b'4096H"/;"$'                          # the monitor's H, which is still there
G_IN = (b'C100: ' + hexpairs(TEXT1 + b'\0') + b'\r' + b'C100G\r')
G2_IN = (b'L\r' + ihex(0xC200, TEXT2 + b'\0') + END + b'C200G\r')
G3_IN = b'C300: ' + hexpairs(TEXT3 + b'\0') + b'\rC300G\r'
NOCARD_IN = b'C000: 00 01 02\rC000<0000\rC000>0000\rC000.C00F\r'
G4_IN = b'C400: ' + hexpairs(b'"x"$]\0') + b'\rC400G\rC400\r'


def cases(port):
    """(name, input, card options, check) for each session."""
    def mon(out, peek, card, ended):
        o = out.split(b'\r\n')
        want = [REMINDER if x == b'XXXX .YYYY :hh R Q' else x for x in tp.MON_OUT]
        bad = []
        if o[1] != REMINDER or o[2:] != want:
            bad.append('MON lines: %r' % o[:4])
        if card.faults:
            bad.append('protocol faults: %s' % card.faults[:5])
        return bad

    def hexl(out, peek, card, ended):
        bad = []
        for a, d in tp.HEX_DATA.items():
            if bytes(peek(a + i) for i in range(len(d))) != d:
                bad.append('HEX data at %04X' % a)
        if (peek(0xC030), peek(0xC031)) != (0x55, 0xAA):
            bad.append('HEX bad record not stored')
        if b'6 records, 1 bad\r\n' not in out:
            bad.append('HEX counts: %r' % out[-60:])
        return bad

    def gcase(want, ends=False):
        def chk(out, peek, card, ended):
            bad = []
            if not out.endswith(want):
                bad.append('output ends %r, not %r' % (out[-40:], want))
            if ended not in (None, 'exit') and not ends:
                bad.append('ended %r' % ended)
            return bad
        return chk

    def nocard(code):
        """The start and a read and a write each print the error (the wait for BSY
        gave up), and the monitor still answers."""
        def chk(out, peek, card, ended):
            err = b'Card error ' + code + b'\r\n'
            bad = []
            if out.count(err) != 3 or not out.split(b'\r\n')[1].startswith(b'XXXX'):
                bad.append('errors: %r' % out[:200])
            if b'C000: 00 01' not in out or ended not in (None, 'exit', 'needkey'):
                bad.append('the monitor did not go on: %r %r' % (out[-80:], ended))
            return bad
        return chk

    def init(out, peek, card, ended):
        return [] if b'Card error 04\r\n' in out else ['init: %r' % out[:80]]

    return [('MON', tp.MON_IN, {}, mon),
            ('HEX', b'L\r' + tp.HEX_IN, {}, hexl),
            ('SECT', SECT_IN, {}, sect_check),
            ('G stored', G_IN, {}, gcase(b'HI')),
            ('G loaded', G2_IN, {}, gcase(b'ok' + b'A')),
            ('G uses H', G3_IN, {}, gcase(b'1000\r\n')),
            ('G returns', G4_IN, {}, gcase(b'x*C400\r\nC400: 22 78 22 24 5D 00 00 00 00 00 00 00 00 00 00 00  "x"$]...........\r\n*', ends=True)),
            ('INIT', b'', {'refuse': True}, init),
            ('NO CARD', NOCARD_IN, {'absent': True}, nocard(b'FF')),
            ('STUCK', NOCARD_IN, {'stuck': True}, nocard(b'80'))]


class Absent(Card):
    """No card: nothing answers, so every read gives FFh (a bus with pull-ups)."""
    def read(self, r):
        return 0xFF

    def write(self, r, v):
        pass


class Stuck(Card):
    """A card that never leaves BSY."""
    def read_status(self):
        return 0x80


class Refuser(Card):
    """A card that refuses 8-bit mode (what the host asks for with features 01h)."""
    def command(self, c):
        if c == 0xEF:
            self.regs[1] = 0
        super().command(c)


def new_card(opts):
    kind = {'refuse': Refuser, 'absent': Absent, 'stuck': Stuck}
    cls = next((kind[k] for k in kind if opts.get(k)), Card)
    return cls(sectors=test_cf.SECTORS, fill=test_cf.FILL)


# ---- the targets -----------------------------------------------------------------

def peeker(cpu, r):
    if cpu in ('z80', '8080'):
        return lambda a: r.m.memory[a]
    if cpu == '6502':
        return lambda a: r.m.memory[a]
    return lambda a: r.mem.read_byte(a)


def target_runs(kind):
    """Yield (label, run) where run(prog, inp, card) -> (out, peek, ended)."""
    if kind == 'ref':
        for checked in (False, True):
            def run(prog, inp, card, checked=checked):
                r = test_cf.RefCF(prog, card, inp=inp, checked=checked)
                out = r.run(maxsteps=400_000_000)
                return out, (lambda a: r.m[a]), (r.error and 'error %s' % r.error)
            yield 'ref.py%s' % (' checked' if checked else ''), run
    else:
        for b in test_cf.builds(kind):
            def run(prog, inp, card, b=b):
                if kind in ('z80', '8080'):
                    r, out = test_cf.port_run(b, prog, kind, card, inp=inp)
                else:
                    r, out = test_cf.mem_run(b, prog, kind, card, inp=inp)
                return out, peeker(kind, r), r.ended
            yield os.path.basename(b), run


SLOW = ('NO CARD', 'STUCK')      # on a CPU build, only the first build (unchecked) plays these


def test(kind):
    port = kind in ('z80', '8080')
    name = 'B8SMONP' if port else 'B8SMON'
    prog = strip(name)
    fails = 0
    for n, (label, run) in enumerate(target_runs(kind)):
        for case, inp, opts, check in cases(port):
            if case in SLOW and kind != 'ref' and n:      # the waits that give up take minutes in an emulator
                continue
            card = new_card(opts)
            out, peek, ended = run(prog, inp, card)
            bad = check(out, peek, card, ended)
            print(('  ok   ' if not bad else '  FAIL ') + '%s, %s, %s' % (label, name, case))
            for b in bad:
                print('         ' + b)
            fails += 1 if bad else 0
    return fails


def depth():
    """Peak stack depths of B8SMON in each session, on ref.py (data, return)."""
    import ref
    peak = [0, 0]
    step = ref.Ref.step

    def counting(self):
        step(self)
        peak[0] = max(peak[0], len(self.ds))
        peak[1] = max(peak[1], len(self.rs))
    ref.Ref.step = counting
    prog = strip('B8SMON')
    worst = [0, 0]
    for case, inp, opts, check in cases(False):
        peak[:] = [0, 0]
        test_cf.RefCF(prog, new_card(opts), inp=inp).run(maxsteps=400_000_000)
        print('  %-9s data %2d  return %2d' % (case, peak[0], peak[1]))
        worst = [max(worst[0], peak[0]), max(worst[1], peak[1])]
    ref.Ref.step = step
    print('  %-9s data %2d  return %2d' % ('deepest', worst[0], worst[1]))


if __name__ == '__main__':
    args = sys.argv[1:] or ['ref', '6502', '6809', 'z80', '8080']
    fails = 0
    if 'depth' in args:
        depth()
    for k in args:
        if k != 'depth':
            fails += test(k)
    sys.exit(1 if fails else 0)
