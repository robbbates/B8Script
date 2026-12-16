"""Run every game in games/ (at the root of the repository), both the stripped NAME.B8S and the commented
NAME.TXT, on every build under DIR for a short while and compare what it
prints with the reference interpreter.

usage: gamecheck.py OUTDIR [NAME...] (OUTDIR holds CPU build folders, c/ among them. NAME restricts
                                      the run; it includes matching tweet games.)

The same keys are typed at each game. A run is cut off after a set amount of
work, so only the output up to the shorter of the two runs is compared. A
checked build is compared with a checked reference, as a program may test for
one (B8SCALC needs it).

A NAME.TXT listed in DOCS_ONLY is documentation only: it need not run (it may not
fit in memory), so only its NAME.B8S is run. test_games.py checks that the .B8S
is the .TXT stripped.
"""
import re, sys, os, glob
here = os.path.dirname(os.path.abspath(__file__))
GAMES = os.path.normpath(os.path.join(here, '..', '..', 'games'))   # games/ at the root of the repository
PROGS = os.path.normpath(os.path.join(here, '..', '..', 'programs'))   # and programs/
sys.path.insert(0, here)
from ref import Ref

INP = b'y12345 nswe\rabc\r3\r7\r' * 20
DOCS_ONLY = {'IDOL.TXT', 'MON.B8S', 'MON.TXT', 'MON30.B8S', 'MON30.TXT'}   # (MON and MON30 show memory, which differs: test_programs.py)
LONG = {'IDOL.B8S': 10, 'CHOMP.B8S': 4, 'CHOMP.TXT': 4,   # more work before the cut-off, to get past the start
        'B8SCALC.B8S': 40, 'B8SCALC.TXT': 40}              # (CHOMP's table, B8SCALC's sheet)
KEYS = {'LIFE': b''}        # LIFE runs while it waits for a key: no key, so its generations run
ROOM = {'B8SCALC.TXT': dict(prog_at=0x8300, let=0x8200, linebuf=0x8280, heaplim=0xF000)}   # the Z80's room
RET = {'6502': 0x60, '6809': 0x39, 'win32': 0xC3}


def programs_for(want):
    """The programs to run: every game and program, or those NAMEd (tweet games too)."""
    programs = sorted(glob.glob(f'{GAMES}/*.B8S') + glob.glob(f'{GAMES}/*.TXT') +
                      glob.glob(f'{PROGS}/*.B8S') + glob.glob(f'{PROGS}/*.TXT') +
                      glob.glob(f'{PROGS}/small/*.B8S') + glob.glob(f'{PROGS}/small/*.TXT'))
    if want:
        programs += sorted(glob.glob(f'{GAMES}/tweet140/*.B8S') + glob.glob(f'{GAMES}/tweet140/*.TXT') +
                           glob.glob(f'{GAMES}/tweet280/*.B8S') + glob.glob(f'{GAMES}/tweet280/*.TXT'))
        programs = [g for g in programs
                    if os.path.splitext(os.path.basename(g))[0].upper() in want]
        if not programs:
            raise SystemExit('no matching programs')
    return [g for g in programs if os.path.basename(g) not in DOCS_ONLY]


def compare(name, run, programs, cpm=False, retbyte=0xC9, checked=False):
    """Run each program on one build, run(prog, inp, x) giving its output and
    how the run ended (x: how much longer than usual), and compare it with
    ref.py's (a checked ref.py on a checked build, since a program may catch
    errors with [0). A run that ends in a fault fails too. Returns the number
    that differ."""
    bad = 0
    short = []
    for g in programs:
        prog = open(g, 'rb').read()
        x = LONG.get(os.path.basename(g), 1)
        inp = KEYS.get(os.path.splitext(os.path.basename(g))[0], INP)
        exp = Ref(prog, inp, cpm=cpm, retbyte=retbyte, checked=checked,
                  **ROOM.get(os.path.basename(g), {})).run(300_000 * x)
        got, ended = run(prog, inp, x)
        k = min(len(got), len(exp))
        if got[:k] != exp[:k] or k < 20:
            bad += 1
            d = next((i for i in range(k) if got[i] != exp[i]), k)
            print(f'  {name}: {os.path.basename(g)} differs at byte {d} of {k}: got {got[max(0,d-20):d+20]!r} exp {exp[max(0,d-20):d+20]!r}')
        elif str(ended).startswith(('fault', 'bdos')):      # a crash is a failure, however much matched before it
            bad += 1
            print(f'  {name}: {os.path.basename(g)} ended with {ended} after {len(got)} bytes')
        short.append(k)
        if x > 1:
            print(f'    {os.path.basename(g)}: {k} bytes of output compared')
    print(f'{name:24} {len(short)} programs, {min(short)}-{max(short)} bytes of output compared')
    return bad


def main():
    import importlib
    out = sys.argv[1]
    programs = programs_for({name.upper() for name in sys.argv[2:]})
    bad = 0
    for cpu in ('z80', '8080', '6502', '6809', 'win32', 'c'):
        builds = (sorted(glob.glob(f'{out}/{cpu}/harness*')) if cpu == 'c' else
                  sorted(glob.glob(f'{out}/{cpu}/*.hex') + glob.glob(f'{out}/{cpu}/*.EXE')))
        for hexf in builds:
            base = hexf[:-4]
            name = os.path.basename(hexf if cpu == 'c' else base)     # (the C harnesses have no extension)
            if '-ed' in name or re.fullmatch(r'B8SU?[SF]?E', name):               # the editor builds have their own test
                continue
            cpm = '-cpm' in name
            checked = '-chk' in name or cpu == 'win32' and not name.startswith('B8SU')
            h = importlib.import_module('harness_' + {'8080': 'z80'}.get(cpu, cpu))   # (only those built)

            def run(prog, inp, x):
                if cpu in ('z80', '8080'):
                    r = h.Run(base + '.hex', base + '.lst', prog, inp, cpu=cpu,
                                        mode='cpm' if cpm else 'generic', maxticks=150_000_000 * x)
                elif cpu == '6502':
                    r = h.Run(base + '.hex', base + '.lst', prog, inp, maxsteps=3_000_000 * x)
                elif cpu == 'win32':
                    r = h.Run(hexf, prog, inp, maxinstr=30_000_000 * x)
                elif cpu == 'c':
                    r = h.Run(hexf, prog, inp, maxsteps=3_000_000 * x)
                else:
                    r = h.Run(base + ".hex", base + ".lst", prog, inp, maxops=3_000_000 * x)
                return r.run(), r.ended
            bad += compare(name, run, programs, cpm, RET.get(cpu, 0xC9),
                           checked)
    print('games:', 'all match' if not bad else f'{bad} DIFFER')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
