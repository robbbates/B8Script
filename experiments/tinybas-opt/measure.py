"""Measure Tiny BASIC versions on the Z80 small and fast generic builds.

usage: measure.py OUTDIR [FILE...]   (OUTDIR holds z80/, as built by build.sh;
                                      the files default to the original and both versions)

Clock cycles from the harness (harness_z80.py), for each version:
  startup   from reset to the first prompt
  entry     the sieve's lines typed: from each line's CR to the next prompt
            (crunching and storing), summed
  sieve     the sieve below: from the CR of RUN to the prompt after it
  session   run_tests.py's Tiny BASIC session, to its last character
and sizes: the .B8S, the heap allocated at startup, and the bytes left for BASIC
(57088, the memory limit, DF00h, minus the heap top at the first prompt).
"""
import sys, os
here = os.path.dirname(os.path.abspath(__file__))
T = os.path.normpath(os.path.join(here, '..', '..', 'B8Script-interpreters', 'testing'))
sys.path.insert(0, T)
import harness_z80
from ref import Ref

SIEVE = (b'10 FOR K=1 TO 2\r20 FOR I=0 TO 255:@(I)=1:NEXT I\r30 C=0:S=0\r'
         b'40 FOR I=2 TO 255\r50 IF @(I)=0 THEN GOTO 90\r60 C=C+1:GOSUB 200\r'
         b'70 IF I>15 THEN GOTO 90\r80 FOR J=I*I TO 255 STEP I:@(J)=0:NEXT J\r'
         b'90 NEXT I\r100 NEXT K\r110 PRINT C,S\r120 END\r'
         b'200 S=S+I*(I-1)/7-(I+3)*2\r210 RETURN\r')
SESSION = (b'10 FOR I=1 TO 5\r20 PRINT I*I;" ";\r30 NEXT I\r40 PRINT\r50 IF 3>2 THEN PRINT "YES"\r'
           b'60 GOSUB 100\r70 END\r100 PRINT "SUB",RND(1),ABS(-7)\r110 RETURN\rLIST\rRUN\r'
           b'200 LET A=7*(3+4)/2\r210 PRINT A,A-50,-A\rRUN 200\rBYE\r')
MAXTICKS = 200_000_000_000     # TBSIZE's sieve takes far more than the harness's default
# The interpreter polls for Ctrl-C as it runs, and the harness takes 20,000 empty polls in a
# row as waiting for input. TBSIZE's sieve runs long enough without printing to pass that.
harness_z80.IDLE = 2_000_000


class Timed(harness_z80.Run):
    """Records the clock at every key given and every character printed."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.keys, self.outs = [], []

    def key(self):
        c = super().key()
        if c:
            self.keys.append((self.now, c))
        return c

    def ret(self):
        if len(self.out) > len(self.outs):
            self.outs.append(self.now)
        super().ret()


def prompts_after(r, t):
    """The clock when the first '>' after time t was printed."""
    return next(r.outs[i] for i, c in enumerate(r.out) if c == 62 and r.outs[i] > t)


def measure(build, prog):
    hexf, lst = build + '.hex', build + '.lst'
    r = Timed(hexf, lst, prog, SIEVE + b'RUN\r', maxticks=MAXTICKS)
    out = r.run()
    startup = prompts_after(r, 0)
    crs = [t for t, c in r.keys if c == 13]
    entry = sum(prompts_after(r, t) - t for t in crs[:-1])
    sieve = prompts_after(r, crs[-1]) - crs[-1]
    result = out.split(b'RUN\r\n')[-1].split(b'\r\n')[0]
    s = Timed(hexf, lst, prog, SESSION, maxticks=MAXTICKS)
    s.run()
    plat = harness_z80.plat(lst)
    ref = Ref(prog, b'', **plat)
    ref.run(50_000_000)
    top = ref.r(ref.heapcell)
    return dict(startup=startup, entry=entry, sieve=sieve, session=s.outs[-1], result=result,
                size=len(prog), heap=top - ref.progend, free=57088 - top)


def main():
    out = sys.argv[1]
    root = os.path.normpath(os.path.join(here, '..', '..'))
    files = sys.argv[2:] or [os.path.join(root, 'programs', 'TINYBAS.B8S'),
                             os.path.join(here, 'TBSPEED.B8S'), os.path.join(here, 'TBSIZE.B8S')]
    files = [f for f in files if os.path.exists(f)]
    for tier in ('small', 'fast'):
        build = os.path.join(out, 'z80', f'b8s-z80-{tier}-gen')
        print(f'Z80 {tier}')
        print(f'| {"version":12} | startup | entry | sieve | session | .B8S | heap | free | result')
        for f in files:
            m = measure(build, open(f, 'rb').read())
            print(f'| {os.path.basename(f):12} | {m["startup"] / 1e6:.2f} M | {m["entry"] / 1e6:.2f} M | '
                  f'{m["sieve"] / 1e6:.1f} M | {m["session"] / 1e6:.1f} M | {m["size"]} | {m["heap"]} | '
                  f'{m["free"]} | {m["result"].decode()}')


if __name__ == '__main__':
    main()
