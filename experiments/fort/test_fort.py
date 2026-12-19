"""Tests and measures for FORT, the micro fort trial, experiments/fort/.

usage: python3 test_fort.py              the scenarios on ref.py
       python3 test_fort.py out          then gamecheck.py's comparison on the Z80 and
                                         Windows builds in out/ (B8Script-interpreters/
                                         testing/out, as its README builds them)
       python3 test_fort.py depth        the peak stack depths over the scenarios
       python3 test_fort.py measure out  the figures README.md gives: sizes, heap, and
                                         clock cycles on the Z80 builds in out/z80

The scenarios run on a checked ref.py, FORT.B8S and FORT.TXT both, at both widths
(64 and 32), and the two files must print the same. Each puts its own start picture
in place of FORT's (the 160-character string the set-up reads), so that one thing
happens in a small space, and checks what the screen and memory show after it. A
NUL in the keys is a frame with no key, so a tick; the first key starts the game.
The random numbers come from the title's key, which ref.py gives at once, so every
run is the same.

FORT.TXT, with its comments and its heap, needs about 25 KB: more than ref.py's
usual room, so it runs in the Z80 build's layout (as gamecheck.py runs B8SCALC.TXT).

gamecheck.py takes only the programs in games/ and programs/, so this file calls
its compare() with FORT's two files, on each Z80 and Windows build it finds.
stackdepth.py takes the same programs only, so depth measures as it does, here.
"""
import os, sys, re, glob, importlib
here = os.path.dirname(os.path.abspath(__file__))
TESTING = os.path.normpath(os.path.join(here, '..', '..', 'B8Script-interpreters', 'testing'))
sys.path.insert(0, TESTING)
from ref import Ref, NeedKey
from b8strip import strip

B8S = open(os.path.join(here, 'FORT.B8S'), 'rb').read()
TXT = open(os.path.join(here, 'FORT.TXT'), 'rb').read()
ROOM = dict(prog_at=0x8300, let=0x8200, linebuf=0x8280, heaplim=0xF000)   # the Z80 build's
PICTURE = re.search(rb'"([^"]{160})"i!', B8S).group(1)                    # FORT's own start
assert len(PICTURE) == 160
ROW, COL = 5, 3                     # where the picture goes on the map


class Play(Ref):
    """ref.py, but a ? with no keys left ends the run (a NUL is a frame with no
    key; without this, ref.py would run frames with no key for ever)."""
    peak = [0, 0]

    def step(self):
        if self.m[self.ip] == ord('?') and not self.inp:
            raise NeedKey
        super().step()
        if len(self.ds) > Play.peak[0]:
            Play.peak[0] = len(self.ds)
        if len(self.rs) > Play.peak[1]:
            Play.peak[1] = len(self.rs)


def variant(prog, picture=None, width=64):
    """FORT with another start picture (20 x 8) and width."""
    if picture is not None:
        pic = ''.join(picture).encode()
        assert len(pic) == 160, len(pic)
        assert prog.count(PICTURE) == 1
        prog = prog.replace(PICTURE, pic)
    if width != 64:
        assert prog.count(b'64w!') == 1
        prog = prog.replace(b'64w!', b'%dw!' % width)
    return prog


class Game:
    """A run of FORT on a checked ref.py, and what it left: the screen, the world,
    the maps and the creatures."""
    def __init__(self, prog, keys, room=None):
        self.r = Play(prog, keys, checked=True, **(room or {}))
        self.out = self.r.run(50_000_000)
        assert self.r.error is None, (self.r.error, self.out[-200:])
        self.w = self.var('w')

    def var(self, c):
        return self.r.r(self.r.cell(ord(c)))

    def cell(self, pr, pc):
        """The map cell of the picture's row pr, column pc."""
        return (pr + ROW) * self.w + pc + COL

    def world(self, i):
        return chr(self.r.m[self.var('a') + i])

    def food_map(self, i):
        return self.r.m[self.var('f') + i]

    def creatures(self):
        """Each live creature: (kind name, place, hunger, work)."""
        p, out = self.var('p'), []
        for o in range(p + 8, self.r.r(p), 8):
            kind = self.r.r(o)
            name = self.r.m[self.r.r(kind + 8):self.r.r(kind + 8) + 12].split(b'"')[0].decode()
            out.append((name, self.r.r(o + 2), self.r.r(o + 4), self.r.r(o + 6)))
        return out

    def status(self):
        """Every status line printed: (tick, food, dwarves, rats)."""
        return [tuple(map(int, m)) for m in
                re.findall(rb'Tick (\d+)   Food (\d+)   Dwarves (\d+)   Rats (\d+)', self.out)]


def ticks(n):
    return b'\0' * n


# The scenarios: (name, picture, keys, check). Each check gets the Game and the
# picture's cells, and returns None or what went wrong. Pictures are 20 x 8.
WALL = '#' * 20
SCENARIOS = []


def scenario(name, picture, keys):
    def add(check):
        SCENARIOS.append((name, picture, keys, check))
        return check
    return add


@scenario('a hungry dwarf reaches food and eats',
          [WALL, '#@.......3##########'] + [WALL] * 6, b'x' + ticks(75))
def _(g):
    st = g.status()
    (name, place, hunger, work), = g.creatures()
    if st[60][1] != 3:
        return 'food eaten before the dwarf was hungry'
    if st[-1][1] != 2 or place != g.cell(1, 9) or hunger > 10:
        return f'no meal: status {st[-1]}, dwarf at {place}, hunger {hunger}'
    if b'Food 2' not in g.out or g.world(g.cell(1, 9)) != '2':
        return 'the pile does not show 2'


@scenario('a marked rock gets dug, and the food map sees the new floor',
          [WALL, '#@...*3#############'] + [WALL] * 6, b'x' + ticks(12))
def _(g):
    if g.world(g.cell(1, 5)) != '.':
        return 'the rock was not dug'
    if g.food_map(g.cell(1, 1)) != 5:
        return f'food map at the dwarf: {g.food_map(g.cell(1, 1))}, not 5'


@scenario('then the dwarf eats from the pile it dug through to',
          [WALL, '#@...*3#############'] + [WALL] * 6, b'x' + ticks(75))
def _(g):
    if g.status()[-1][1] != 2:
        return f'the pile was not eaten: {g.status()[-1]}'


@scenario('rats eat, and breed',
          [WALL, '#r.....5############'] + [WALL] * 6, b'x' + ticks(150))
def _(g):
    st = g.status()
    if st[-1][1] >= 5:
        return f'no food eaten: {st[-1]}'
    if max(s[3] for s in st) < 2:
        return 'no rat was born'


@scenario('a rat gets squashed',
          [WALL, '#@r#################'] + [WALL] * 6, b'x' + ticks(40))
def _(g):
    if b'A rat was squashed.' not in g.out or g.status()[-1][3] != 0:
        return 'no rat squashed'
    if [c[0] for c in g.creatures()] != ['Dwarves']:
        return 'the rat is still in the pool'


@scenario('a dwarf starves when the food is gone',
          [WALL, '#@.1################'] + [WALL] * 6, b'x' + ticks(380))
def _(g):
    st = g.status()
    if b'A dwarf starved.' not in g.out or st[-1][2] != 0 or g.creatures():
        return f'the dwarf did not starve: {st[-1]}'
    t = int(re.search(rb'(\d+): A dwarf starved', g.out).group(1))
    if not 360 <= t <= 370:
        return f'starved at tick {t}'


@scenario('keys: the cursor, a mark, marking floor, a mark taken back, pause, quit',
          [WALL, '#@..################'] + [WALL] * 6,
          b'x' + b'iii' + b'j' * 10 + b'm' + b'jm' + b'kjj' + b'mm' + ticks(20)
          + b' ' + ticks(10) + b' q\0')
def _(g):
    if g.world(g.cell(1, 4)) != '.':
        return 'the marked rock was not dug'
    if g.world(g.cell(1, 3)) != '.':
        return 'm changed the floor'
    if g.world(g.cell(2, 1)) != '#' or g.r.m[g.var('g') + g.cell(2, 1)] != 255:
        return 'the rock marked and unmarked is not rock, closed in the dig map'
    st = g.status()
    if st[-1][0] != 21 or b'Paused.' not in g.out or b'Going on.' not in g.out:
        return f'pause: {st[-1]}'
    if not g.out.endswith(b'Bye.'):
        return 'q did not quit'


def scenarios():
    """Run every scenario on both files at both widths. Returns the failures."""
    bad = 0
    if strip(TXT) != B8S:
        print('FORT.B8S is not FORT.TXT stripped')
        bad += 1
    for name, picture, keys, check in SCENARIOS:
        before = bad
        for width in (64, 32):
            outs = []
            for prog, room in ((B8S, None), (TXT, ROOM)):
                try:
                    g = Game(variant(prog, picture, width), keys, room)
                    why = check(g)
                except AssertionError as e:
                    why = f'stopped: {e}'
                    g = None
                if why:
                    bad += 1
                    print(f'FAIL {name}, {width} wide, {"TXT" if room else "B8S"}: {why}')
                outs.append(g and g.out)
            if outs[0] != outs[1]:
                bad += 1
                print(f'FAIL {name}, {width} wide: the .TXT and the .B8S print differently')
        print(f'{"ok  " if bad == before else "    "}{name}')
    # FORT's own start, a while
    before = bad
    for width in (64, 32):
        g = Game(variant(B8S, width=width), b'x' + ticks(300))
        if g.status()[-1][0] != 300:
            bad += 1
            print(f'FAIL the start, {width} wide')
    if bad == before:
        print('ok  the start, 300 ticks at each width')
    return bad


def builds(out):
    """gamecheck.py's comparison on FORT alone, on every Z80 and Windows build in out."""
    import gamecheck
    gamecheck.ROOM['FORT.TXT'] = ROOM
    gamecheck.LONG['FORT.B8S'] = 20         # a longer run than most, to compare real play
    progs = [os.path.join(here, 'FORT.B8S'), os.path.join(here, 'FORT.TXT')]
    bad = 0
    for cpu in ('z80', 'win32'):
        h = importlib.import_module('harness_' + cpu)
        for f in sorted(glob.glob(f'{out}/{cpu}/*.hex') + glob.glob(f'{out}/{cpu}/*.EXE')):
            base = f[:-4]
            name = os.path.basename(base)
            if '-ed' in name or '-cpm' in name or re.fullmatch(r'B8SU?[SF]?E', name):
                continue
            checked = '-chk' in name or cpu == 'win32' and not name.startswith('B8SU')

            def run(prog, inp, x, f=f, base=base):
                if cpu == 'z80':
                    r = h.Run(base + '.hex', base + '.lst', prog, inp, cpu='z80', mode='generic',
                              maxticks=150_000_000 * x)
                else:
                    r = h.Run(f, prog, inp, maxinstr=30_000_000 * x)
                return r.run(), r.ended
            bad += gamecheck.compare(name, run, progs, False, gamecheck.RET.get(cpu, 0xC9), checked)
    print('builds:', 'all match' if not bad else f'{bad} DIFFER')
    return bad


if __name__ == '__main__':
    args = sys.argv[1:]
    if args[:1] == ['measure']:
        import measure_fort
        measure_fort.main(args[1] if len(args) > 1 else os.path.join(TESTING, 'out'))
        sys.exit(0)
    bad = scenarios()
    if args[:1] == ['depth']:
        print(f'| `experiments/fort/FORT` | {Play.peak[0]} | {Play.peak[1]} |')
    elif args:
        bad += builds(args[0])
    sys.exit(1 if bad else 0)
