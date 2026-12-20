"""The measurements in README.md: FORT's size by part, its heap, and clock cycles
on the Z80 builds. Run as `python3 test_fort.py measure [OUT]`, OUT holding the
Z80 builds in OUT/z80 (B8Script-interpreters/testing/out by default).

Sizes: FORT.TXT is cut where each part's first comment starts, and each piece is
stripped as b8strip.py strips the whole; the pieces add up to FORT.B8S.

Heap: FORT.B8S runs on ref.py to its first frame; the heap used is its top then,
less the end of the program.

Cycles: FORT.B8S is cut before its game loop, after the set-up and the first
screen, and a bench driver (BENCH below) goes in its place. The driver wraps each
kind's act and draw methods in a pair of marker bytes, and every rebuild (W) too,
and runs ticks with no frame and no key. The harness records the clock (Z80
T-states) at every byte printed, so the cycles between two markers are what ran
between them. A wrapped empty method, timed the same way, is the cost of the
wrapping, and is taken off. Then it opens every rock of the map to floor and
times rebuilds of the whole map. The driver's own text is in BENCH; it prints
the counts it needs to check itself (the creatures alive at the end).
"""
import os, sys, re, statistics
here = os.path.dirname(os.path.abspath(__file__))
TESTING = os.path.normpath(os.path.join(here, '..', '..', 'B8Script-interpreters', 'testing'))
sys.path.insert(0, TESTING)
from b8strip import strip
from ref import Ref, NeedKey
import test_fort

CLOCK = 4000      # T-states a millisecond, at 4 MHz
FRAME = 200       # FORT's frame, ms
TICKS = 300       # ticks the bench runs from FORT's start

# The parts, by the first words of the comment that starts each in FORT.TXT
PARTS = [('Opening comments', '"FORT for B8Script'),
         ('Kits: F Y R G P', '"Kits"'),
         ('Screen words: C D Z S', '"The screen"'),
         ('Distance maps: B I N L H W', '"The distance maps"'),
         ('Shared creature words: T Q J M A E O K X V', '"Moving and acting'),
         ('The tick: U', '"The tick"'),
         ('The kinds list', '"Main program"'),
         ('Dwarf: three methods, table', '"Dwarf. Act'),
         ('Rat: three methods, table, the list y', '"Rat. Act'),
         ('Set-up: world, maps, pool, lists', '"The world, w wide'),
         ('Title and seed', '"The title'),
         ('Start picture and its loader', '"The start, a picture'),
         ('Maps from the world, first rebuild', '"Both maps from'),
         ('First screen', '"Draw the screen'),
         ('Game loop: frame, keys, tick', '"The game: a steady')]

# The bench driver, in place of FORT's game loop. Markers: 1 2 a dwarf's act,
# 3 4 its draw, 5 6 a rat's act, 7 8 its draw, 9 10 an empty method (the cost of
# the wrapping); 11 12 a whole tick (U); 16+v before a rebuild (v: the maps it
# rebuilds, 0 none) and 15 after it; 26 27 a tick and 28 29 a W with the pool
# emptied (the cost of a tick with no creatures); 20 21 the whole map open,
# both maps; 22 23 the food map alone; 24 25 the dig map alone, with one marked
# rock in a corner.
BENCH = b''.join(x.strip() for x in b'''
10_k! y@2+@:@k@! 2+@k@2+! y@4+@:@k@4+! 2+@k@6+! [ ] k@8+!
[ 1' k@@F 2'] y@2+@!   [ 3' k@2+@F 4'] y@2+@2+!
[ 5' k@4+@F 6'] y@4+@! [ 7' k@6+@F 8'] y@4+@2+!
[F{]
TICKS 1( { 9' k@8+@F 10' 11' U 12' v@16+' W 15' } 1-: );
p@8+p@! 0v! 20 1( { 26' U 27' 28' W 29' } 1-: );
0 1( :a@+:,35=( 46%. :f@+254%. :g@+254%. 0)( ; 0) 1+:n@<);
3v! 20' W 21' 1v! 22' W 23'
w@1+:a@+42%. :l@! l@2+m! 2v! W 2v! 24' W 25'
"/{"$ y@2+@6+@# 32' y@4+@6+@#
'''.split(b'\n'))


def sizes():
    txt = open(os.path.join(here, 'FORT.TXT')).read()
    starts = [txt.index(s) for _, s in PARTS] + [len(txt)]
    assert starts == sorted(starts)
    rows = [(name, len(strip(txt[a:b].encode()))) for (name, _), a, b in zip(PARTS, starts, starts[1:])]
    total = len(open(os.path.join(here, 'FORT.B8S'), 'rb').read())
    return rows, total


def heap(width):
    prog = test_fort.variant(test_fort.B8S, width=width)
    r = test_fort.Play(prog, b'x', checked=True)
    r.run(50_000_000)
    top = r.r(r.heapcell)
    n = 20 * width
    parts = [('world', n), ('food map: its end, the map, its list', 2 + 3 * n),
             ('dig map: the same', 2 + 3 * n), ('occupancy map', n), ('pool, 32 slots of 8', 256),
             ('marked rocks, 128', 256), ('food cells, 32', 66), ('the kinds: two tables and the list', 26)]
    return top - r.progend, parts


def bench(hexf, width):
    """Run the bench on one Z80 build: (marks, the last line it printed)."""
    import harness_z80

    class Timed(bytearray):
        def append(self, b):
            super().append(b)
            times.append((b, run.now))
    times = []
    prog = test_fort.variant(test_fort.B8S, width=width)
    prog = prog[:prog.index(b'1(200 1(')] + BENCH.replace(b'TICKS', b'%d' % TICKS)
    run = harness_z80.Run(hexf, hexf[:-4] + '.lst', prog, b'x', cpu='z80', mode='generic',
                          maxticks=60_000_000_000)
    run.out = Timed()
    out = run.run()
    exp = Ref(prog, b'x').run(500_000_000)
    assert out == exp, 'the bench prints differently on ref.py'
    return times, out.rsplit(b'\x1b[J', 1)[1].decode()


def spans(times, start, end):
    """The cycles from each marker start to the next marker end."""
    got, t0 = [], None
    for b, t in times:
        if b == start:
            t0 = t
        elif b == end and t0 is not None:
            got.append(t - t0)
            t0 = None
    return got


def ms(c):
    return c / CLOCK


def report(build, times, tail, width):
    wrap = statistics.mean(spans(times, 9, 10))
    kinds = {}
    for name, a, b in (('dwarf act', 1, 2), ('dwarf draw', 3, 4), ('rat act', 5, 6), ('rat draw', 7, 8)):
        s = [x - wrap for x in spans(times, a, b)]
        kinds[name] = s
    tick = spans(times, 11, 12)
    rebuild = {v: [] for v in range(4)}
    t0, v0 = None, None
    for b, t in times:
        if 16 <= b <= 19:
            t0, v0 = t, b - 16
        elif b == 15 and t0 is not None:
            rebuild[v0].append(t - t0)
            t0 = None
    full = {k: spans(times, a, a + 1)[0] for k, a in (('both', 20), ('food', 22), ('dig', 24))}
    empty = statistics.mean(spans(times, 26, 27)) + statistics.mean(spans(times, 28, 29))
    return dict(build=build, width=width, wrap=wrap, kinds=kinds, tick=tick, rebuild=rebuild,
                full=full, tail=tail, empty=empty)


def main(out):
    rows, total = sizes()
    print('## Size of FORT.B8S by part\n')
    print('| Part | Bytes |\n|---|---|')
    for name, n in rows:
        print(f'| {name} | {n:,} |')
    print(f'| **Sum of the parts** | {sum(n for _, n in rows):,} |\n| **FORT.B8S** | {total:,} |\n')

    print('## Heap\n')
    for width in (64, 32):
        used, parts = heap(width)
        print(f'{width} wide: {used:,} bytes used; ' + ', '.join(f'{k} {v:,}' for k, v in parts)
              + f' (sum {sum(v for _, v in parts):,})')
    print()

    builds = [b for b in ('small', 'base', 'fast')
              if os.path.exists(f'{out}/z80/b8s-z80-{b}-gen.hex')]
    results = []
    for width in (64, 32):
        for b in builds:
            times, tail = bench(f'{out}/z80/b8s-z80-{b}-gen.hex', width)
            results.append(report(b, times, tail, width))
    print(f'## Z80 clock cycles (T-states); ms at {CLOCK // 1000} MHz\n')
    print(f'{TICKS} ticks from FORT\'s start, then the whole map opened. Each figure is a mean '
          'over every time it ran, with the least and most.\n')
    for r in results:
        print(f'### {r["build"]} build, {r["width"]} wide  (left alive, dwarves and rats: {r["tail"]})\n')
        print('| What | Runs | Mean cycles | ms | Least | Most |\n|---|---|---|---|---|---|')
        for k, s in r['kinds'].items():
            print(f'| {k} | {len(s)} | {statistics.mean(s):,.0f} | {ms(statistics.mean(s)):.2f} | '
                  f'{min(s):,.0f} | {max(s):,.0f} |')
        t = r['tick']
        print(f'| a whole tick (U) | {len(t)} | {statistics.mean(t):,.0f} | {ms(statistics.mean(t)):.2f} | '
              f'{min(t):,} | {max(t):,} |')
        for v, name in ((0, 'W, nothing to rebuild'), (1, 'rebuild food map'), (2, 'rebuild dig map'),
                        (3, 'rebuild both')):
            s = r['rebuild'][v]
            if s:
                print(f'| {name} | {len(s)} | {statistics.mean(s):,.0f} | {ms(statistics.mean(s)):.2f} | '
                      f'{min(s):,} | {max(s):,} |')
        print(f'| a tick and W with no creature | 20 | {r["empty"]:,.0f} | {ms(r["empty"]):.2f} | | |')
        for k, name in (('both', 'whole map open: rebuild both'), ('food', 'whole map open: food map'),
                        ('dig', 'whole map open: dig map, one goal')):
            print(f'| {name} | 1 | {r["full"][k]:,} | {ms(r["full"][k]):.1f} | | |')
        print(f'| (the wrapping, taken off each method) | | {r["wrap"]:,.0f} | | | |\n')
    return results
