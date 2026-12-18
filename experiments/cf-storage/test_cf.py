"""Test the CompactFlash kits against the card model (cfmodel.py).

    python3 test_cf.py [ref] [z80] [8080] [6502] [6809] [time]

With no names it runs them all but `time`. The builds come from
B8Script-interpreters/testing/out/, made first with build.sh (the base tier,
generic, checked and unchecked: see README.md here). Each kit's .B8S is made
from its .TXT with b8strip.py before the runs, so the two always match.

Every run is the kit followed by TEST: Init, five sectors written (0, 1, 7, 300
and 40000, so that both bytes of n and its sign bit are used) and read back,
a sector never written, and a read and a write past the card's end. The
output must be EXPECT, the card's image must hold exactly the five patterns,
and the model must have seen no protocol fault.

`time` measures, on the unchecked Z80 base build, the clock cycles of one
sector read and one written, for kit A and kit B (the card answering at once,
so that only the kit's own work is counted), and the kits' sizes.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TESTING = os.path.join(HERE, '..', '..', 'B8Script-interpreters', 'testing')
OUT = os.path.join(TESTING, 'out')
sys.path.insert(0, TESTING)
sys.path.insert(0, HERE)

import b8strip
import ref
from cfmodel import Card

MEMBASE = 0xD000     # the memory-mapped kits' base (b in CFAMEM, CFB6502, CFB6809)
PORTBASE = 0x10      # the port kits' base (b in CFAPORT, CFBZ80, CFB8080)
SECTORS = 50000      # the card's size: 40000 is on it, 60000 past its end
FILL = 0xE5          # what a sector never written reads as (229)

# The test, run after the kit. Two buffers: u is written from, v read into.
#   F ( n -- )   fill u with sector n's pattern: byte i is 3i+n
#   D ( -- k )   how many bytes of u and v differ
#   H ( -- k )   how many bytes of v hold the fill (229)
#   O ( err -- ) print err and a space
TEST = (b'1024_u! u@512+v!'
        b'[F s! 0 1( ::3*s@+%u@+. 1+:512< );]'
        b'[D 0 0k! 1( k@u@+, k@v@+, =0=- 1k^512< )]'
        b'[H 0 0k! 1( k@v@+, 229=- 1k^512< )]'
        b'[O #32\']'
        b'E O'
        b'0F u@0P O 1F u@1P O 7F u@7P O 300F u@300P O 40000F u@40000P O'
        b'v@0G O 0F D O v@1G O 1F D O v@7G O 7F D O v@300G O 300F D O v@40000G O 40000F D O'
        b'v@5G O H O'
        b'v@60000G O u@60000P O')
EXPECT = (b'0 '
          b'0 0 0 0 0 '
          b'0 0 0 0 0 0 0 0 0 0 '
          b'0 512 '
          b'16 16 ')
WRITTEN = (0, 1, 7, 300, 40000)


def pattern(n):
    return bytes((3 * i + n) & 255 for i in range(512))


def strip(name):
    """Make NAME.B8S from NAME.TXT and return it."""
    src = open(os.path.join(HERE, name + '.TXT'), 'rb').read()
    out = b8strip.strip(src)
    with open(os.path.join(HERE, name + '.B8S'), 'wb') as f:
        f.write(out)
    return out


def verdict(what, out, card, ended=None):
    """Compare a run with what it should give. Returns 0 or 1."""
    bad = []
    if out != EXPECT:
        bad.append('output %r, not %r' % (out, EXPECT))
    if ended not in (None, 'exit'):
        bad.append('ended %r' % ended)
    want = {n: pattern(n) for n in WRITTEN}
    if card.image != want:
        bad.append('image holds sectors %s' % sorted(card.image))
    if card.faults:
        bad.append('protocol faults: %s' % card.faults[:5])
    print(('  ok   ' if not bad else '  FAIL ') + what)
    for b in bad:
        print('         ' + b)
    return 1 if bad else 0


# ---- ref.py: , and . at the register addresses go to the card ---------------

class RefCF(ref.Ref):
    """ref.py with a memory-mapped card: ',' and '.' at base..base+7 read and
    write its registers. A checked run still range-checks '.' first."""
    def __init__(self, prog, card, base=MEMBASE, **kw):
        super().__init__(prog, **kw)
        self.card, self.base = card, base

    def command(self):
        c = self.m[self.ip]
        if c in (0x2C, 0x2E) and self.ds:
            a = self.ds[-1]
            if self.base <= a < self.base + 8:
                if c == 0x2C:                       # ,  ( addr -- c )
                    self.at = self.ip; self.ip += 1
                    self.ds[-1] = self.card.read(a - self.base)
                    return
                if len(self.ds) > 1:                # .  ( c addr -- )
                    if not self.store_ok(a, 1):
                        return super().command()    # the checked build's O
                    self.at = self.ip; self.ip += 1
                    self.ds.pop()
                    self.card.write(a - self.base, self.ds.pop())
                    return
        return super().command()


def test_ref():
    kit = strip('CFAMEM')
    fails = 0
    for checked in (False, True):
        card = Card(sectors=SECTORS, fill=FILL)
        out = RefCF(kit + TEST, card, checked=checked).run(maxsteps=50_000_000)
        fails += verdict('ref.py%s, CFAMEM' % (' checked' if checked else ''), out, card)
    return fails


# ---- Z80 and 8080: IN and OUT at the card's ports go to the card -------------

def port_run(build, prog, cpu, card, base=PORTBASE, inp=b''):
    """Run prog on a Z80 or 8080 build (a path without .hex) with the card on
    ports base..base+7. The z80 module gives the whole 16-bit port address
    (the Z80 puts A or B on the high half): only the low byte is decoded, as
    on an RC2014-style module. Returns the run and its output."""
    import harness_z80
    r = harness_z80.Run(build + '.hex', build + '.lst', prog, inp, cpu=cpu)

    def inp(port):
        port &= 0xFF
        return card.read(port - base) if base <= port < base + 8 else 0xFF

    def outp(port, v):
        port &= 0xFF
        if base <= port < base + 8:
            card.write(port - base, v)
    r.m.set_input_callback(inp)
    r.m.set_output_callback(outp)
    out = r.run()
    return r, out


# ---- 6502 and 6809: reads and writes at the card's addresses go to the card ----

def mem_run(build, prog, cpu, card, base=MEMBASE, inp=b''):
    """Run prog on a 6502 or 6809 build with the card at base..base+7, typing inp."""
    if cpu == '6502':
        import harness_6502
        from py65.memory import ObservableMemory
        r = harness_6502.Run(build + '.hex', build + '.lst', prog, inp)
        mem = ObservableMemory(subject=r.m.memory)
        rng = range(base, base + 8)
        mem.subscribe_to_read(rng, lambda a: card.read(a - base))
        mem.subscribe_to_write(rng, lambda a, v: card.write(a - base, v))
        r.m.memory = mem            # the MPU reads and writes through it
    else:
        import harness_6809
        r = harness_6809.Run(build + '.hex', build + '.lst', prog, inp)
        r.mem.add_read_byte_callback(lambda cyc, op, a: card.read(a - base), base, base + 7)
        r.mem.add_write_byte_callback(lambda cyc, op, a, v: card.write(a - base, v), base, base + 7)
    out = r.run()
    return r, out


def test_mem(cpu, kits):
    fails = 0
    for kit in kits:
        prog = strip(kit) + TEST
        for b in builds(cpu):
            card = Card(sectors=SECTORS, fill=FILL)
            r, out = mem_run(b, prog, cpu, card)
            fails += verdict('%s, %s' % (os.path.basename(b), kit), out, card, r.ended)
    return fails


def builds(cpu):
    d = {'z80': 'z80', '8080': '8080', '6502': '6502', '6809': '6809'}[cpu]
    stem = {'z80': 'b8s-z80', '8080': 'b8s-8080', '6502': 'b8s-6502', '6809': 'b8s-6809'}[cpu]
    names = [stem + '-base-gen', stem + '-base-gen-chk']
    if cpu == '6502':
        names += ['b8s-6502-zp-base-gen', 'b8s-6502-zp-base-gen-chk']
    found = []
    for n in names:
        b = os.path.join(OUT, d, n)
        if os.path.exists(b + '.hex'):
            found.append(b)
        else:
            print('  MISSING ' + n + ' (build it first: see README.md)')
    return found


def test_ports(cpu, kits):
    fails = 0
    for kit in kits:
        prog = strip(kit) + TEST
        for b in builds(cpu):
            card = Card(sectors=SECTORS, fill=FILL)
            r, out = port_run(b, prog, cpu, card)
            fails += verdict('%s, %s' % (os.path.basename(b), kit), out, card, r.ended)
    return fails


# ---- the guards and the allocations ---------------------------------------------

GUARD = {'CFAPORT': b'Needs a Z80 or an 8080.', 'CFBZ80': b'Needs a Z80.', 'CFB8080': b'Needs an 8080.',
         'CFB6502': b'Needs a 6502.', 'CFB6809': b'Needs a 6809.'}


def test_static():
    """Each allocation for code holds its bytes and the loader's RET; each
    guard stops the kit on ref.py (CPU 0) with its message, and the Z80 and
    8080 kits B on each other's build."""
    import re
    fails = 0
    for kit in ('CFAPORT', 'CFBZ80', 'CFB8080', 'CFB6502', 'CFB6809'):
        txt = open(os.path.join(HERE, kit + '.TXT')).read()
        for n, var, hexs in re.findall(r'(\d+)_:(\w)! `([0-9A-F]+) ;', txt):
            if int(n) != len(hexs) // 2 + 1:
                print('  FAIL %s: %s_ for %s, which needs %d' % (kit, n, var, len(hexs) // 2 + 1)); fails += 1
        out = ref.Ref(strip(kit) + b'"no"$').run()
        if out != GUARD[kit] + b'\r\n':
            print('  FAIL %s guard on ref.py: %r' % (kit, out)); fails += 1
    for kit, cpu in (('CFBZ80', '8080'), ('CFB8080', 'z80')):
        for b in builds(cpu)[:1]:
            r, out = port_run(b, strip(kit) + b'"no"$', cpu, Card())
            if out != GUARD[kit] + b'\r\n':
                print('  FAIL %s guard on %s: %r' % (kit, cpu, out)); fails += 1
    print(('  ok   ' if not fails else '  FAIL ') + 'the allocations and the guards')
    return fails


# ---- the measurements ------------------------------------------------------------

def heap_bytes(kit):
    """The bytes a kit allocates for its code (each with its RET)."""
    import re
    txt = open(os.path.join(HERE, kit + '.TXT')).read()
    return sum(int(n) for n in re.findall(r'(\d+)_:\w! `', txt))


def ticks(build, cpu, prog):
    card = Card(sectors=SECTORS, fill=FILL, busy=0)
    r, out = port_run(build, prog, cpu, card)
    assert r.ended == 'exit' and not card.faults, (r.ended, out, card.faults)
    return r.now


def measure():
    """Sizes of every kit, and on the unchecked Z80 and 8080 base builds the
    clock cycles of one sector read and one written: a run that does it, less
    one that puts the same two cells on the stack and drops them. The card
    answers at once (busy=0), so each wait reads the status once."""
    print('  kit        stripped  code on the heap  total')
    for kit in ('CFAMEM', 'CFAPORT', 'CFBZ80', 'CFB8080', 'CFB6502', 'CFB6809'):
        n, h = len(strip(kit)), heap_bytes(kit)
        print('  %-9s  %8d  %16d  %5d' % (kit, n, h, n + h))
    for cpu, kits in (('z80', ('CFAPORT', 'CFBZ80')), ('8080', ('CFAPORT', 'CFB8080'))):
        b = os.path.join(OUT, cpu, 'b8s-%s-base-gen' % cpu)
        for kit in kits:
            k = strip(kit) + b'1024_u! E; u@5P; '
            none = ticks(b, cpu, k + b'u@5;;')
            rd = ticks(b, cpu, k + b'u@5G;') - none
            wr = ticks(b, cpu, k + b'u@5P;') - none
            print('  %s %-8s read %9d cycles  write %9d cycles' % (cpu, kit, rd, wr))


if __name__ == '__main__':
    args = sys.argv[1:] or ['ref', 'z80', '8080', '6502', '6809']
    fails = 0
    if 'time' in args:
        measure()
    if 'ref' in args:
        fails += test_ref()
        fails += test_static()
    for cpu, kitb in (('z80', 'CFBZ80'), ('8080', 'CFB8080')):
        if cpu in args:
            fails += test_ports(cpu, ['CFAPORT', kitb])
    for cpu, kitb in (('6502', 'CFB6502'), ('6809', 'CFB6809')):
        if cpu in args:
            fails += test_mem(cpu, ['CFAMEM', kitb])
    sys.exit(1 if fails else 0)
