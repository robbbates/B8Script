"""Tiny BASIC conformance: the original is the oracle.

usage: test_tinybas.py [NAME...]          the sessions on ref.py, unchecked and checked
       test_tinybas.py --z80 DIR NAME...  the sessions on every generic Z80 build in DIR

The original, programs/TINYBAS.B8S, runs on ref.py and gives the expected output
of each typed session below. Every other version (NAME: TBSPEED, TBSIZE, or a
path to a .B8S or .TXT) must print exactly the same, keystroke for keystroke,
both its .B8S and its .TXT. With no NAME the two versions in
experiments/tinybas-opt/ are checked. Every version, the original too, must run
clean on a checked ref.py and print there what it prints unchecked.

Keys are typed as a person types them. 0? (the prompt and INPUT) reads the
next key, and n? sees none. A Ctrl-C (3) after the key just read is pressed
once the BASIC program runs (every version's variable r, its running flag, is
set): the next break poll sees it, as the builds' do, and the break event [1
runs. The key typed after it counts as the second key a build waits for, and
is held for the next ?, as ref.py has it.

Memory is the same for every version: each is loaded where its heap top at
the first prompt lands at the same address (the letter page is moved down out
of the way), so a session that runs out of memory does so at the same line in
every version. Tiny BASIC's memory limit is the heap limit, which it reads
from the first heap cell at start-up: DF00h here, so the bytes left for BASIC
are 57088 minus that heap top. Two sessions put the heap top just below the
limit: in 'limit' two 68-byte lines and the 4-byte sentinel fit; in 'limit2',
one byte higher, the second line is SORRY. 'limit_low' and 'limit2_low' do the
same with the heap limit at BF00h. Every version must show all four, which
pins its limit to the heap limit.

With --z80, the sessions run on the Z80 builds and are compared with plain
ref.py given the build's own layout, as run_tests.py does for TINYBAS: there
1? takes any waiting key, in both. There the memory session doesn't reach the
limit, nor do 'limit' and 'limit2': running out of memory is tested on ref.py,
where the heap top is set.
"""
import sys, os, re, glob
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from ref import Ref, NeedKey
from b8strip import strip

ROOT = os.path.normpath(os.path.join(here, '..', '..'))
ORIG = os.path.join(ROOT, 'programs', 'TINYBAS.B8S')
OPT = os.path.join(ROOT, 'experiments', 'tinybas-opt')
STEPS = 400_000_000

LET, LB, LIMIT = 0x1000, 0x1100, 0xDF00     # letter page, line buffer, heap limit
LOW = 0xBF00                                # the heap limit in the _low sessions
TOP = 0xC000                                # the heap top at the first prompt
TOPS = {'memory': LIMIT - 0xA00,            # and in these sessions
        'limit': LIMIT - 141, 'limit2': LIMIT - 140,
        'limit_low': LOW - 141, 'limit2_low': LOW - 140}


class Tiny(Ref):
    """ref.py with keys typed as a person types them (see the header)."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.brk = None

    def key(self):
        c = super().key()
        if self.inp and self.inp[0] == 3:
            self.inp.pop(0)
            self.brk = True
        return c

    def step(self):
        if self.brk and self.r(self.let + 2 * (ord('r') - 0x41)):     # the program runs
            self.pressed.append(3)
            self.brk = None
        if self.m[self.ip] == 0x3F and self.ds and 0 < self.s(self.ds[-1]) < 0x8000:
            self.at = self.ip
            self.ip += 1
            self.ds.pop()
            self.push(0)
            return
        super().step()


def heaptop(prog, prog_at, lim=LIMIT):
    r = Ref(prog, b'', prog_at=prog_at, let=LET, linebuf=LB, heaplim=lim)
    r.run(STEPS)
    return r.r(r.heapcell)


def place(prog, top, lim=LIMIT):
    """Where to load prog so that its heap top at the first prompt is top."""
    base = 0x2000
    return base + top - heaptop(prog, base, lim)


def run(prog, keys, checked=False, top=TOP, lim=LIMIT):
    r = Tiny(prog, keys, prog_at=place(prog, top, lim), let=LET, linebuf=LB, heaplim=lim, checked=checked)
    out = r.run(STEPS)
    return out, r.error


# Lines that fill memory: each stores 4 + 64 bytes.
FILL = b''.join(b'%d REM %s\r' % (n, b'X' * 62) for n in range(1000, 1060))
FILL2 = FILL[:2 * 72]                       # the first two

SESSIONS = [
    # run_tests.py's session, as it is there
    ('run_tests', b'10 FOR I=1 TO 5\r20 PRINT I*I;" ";\r30 NEXT I\r40 PRINT\r50 IF 3>2 THEN PRINT "YES"\r'
                  b'60 GOSUB 100\r70 END\r100 PRINT "SUB",RND(1),ABS(-7)\r110 RETURN\rLIST\rRUN\r'
                  b'200 LET A=7*(3+4)/2\r210 PRINT A,A-50,-A\rRUN 200\rBYE\r'),
    # PRINT and expressions, typed directly
    ('print', b'PRINT\rPRINT "HI"\r? "Q";\r? 1,2;3\r? "A";"B","C",\rPRINT 1;\r? 5, "X" ;\r'
              b'? 1+2*3, (1+2)*3, 7/2, -7/2, 7/-2, 0-3*-2, --5, -(2+3)\r'
              b'? 32767+1, 40000, 65535, 200*300, 1-2-3, 2*3*4/5, 100/7*7\r'
              b'? 1=1, 1=2, 1<>2, 2<>2, 1<2, 2<1, 2>1, 1>2, 1<=1, 2<=1, 1>=1, 1>=2\r'
              b'? 1><2, 1=<2, 2=>1, 3+(1<2)*4, (1=1)+(2=2), -1<0, 5>3>0\r'
              b'? ((((((1)))))), (((2+3)*(4-1))), 2*(3+(4*(5-6)))\r'
              b'? ABS(-5), ABS(5), ABS(0), ABS(-32767), ABS(3-10)*2, -ABS(-2)\r'
              b'? RND(10), RND(10), RND(1), RND(100), RND(32767)\r'
              b'A=5:B=-3:? A, B, A*B, A/B, A-B*2, -A\rZ=26:Y=Z+1:? Z;Y\r'
              b'@(0)=7:@(1)=8:@(255)=9:? @(0), @(1), @(255), @(256), @(1+1-1)*@(0)\r'
              b'@(@(0))=11:? @(7), @(-1)\r? "A:B" : ? "C"\r? """\r? "X\rPRINT ;\rPRINT ,\r'
              b'? 1:? 2:?3\r? A,\r? 12345, -12345, 0, -0\r? 2*-3, 2--3, 2+-3\r'),
    # crunching, LIST and its spacing, lowercase, line editing
    ('list', b'10 print "lower case",a\r20 IFA=1THENGOTO10\r30 FORI=1TO9STEP2:NEXTI\r40 REM IF THEN "x" goto\r'
             b'50 ?"PRINT":LETX=RND(3):?ABS(X)\r 60 GOSUB 10 : RETURN\r70 A = ( 1 + 2 ) * 3\r'
             b'80 INPUT "Q";A,B\r90 PRINT"TO";TO\r100 END:STOP\r110 @(1)=2\r120 IF(1)THEN(2)\r'
             b'LIST\rLIST 50\rLIST 55\rLIST 200\rlist 100\r'
             b'50 PRINT 5\r55 PRINT 55\r5 PRINT 0\r40\r200\r999\rLIST\r'
             b'0 PRINT 1\r32767 PRINT 1\r32766 PRINT 1\r40000 PRINT 1\rLIST 32000\r'
             b'NEW\rLIST\r10 ?1\rLIST\r10\rLIST\rRUN\r'),
    # backspace and delete, quotes, long lines, control keys
    ('keys', b'PRINX\x08T 1\rPRINT "AB\x7fC"\rPRI\x08\x08\x08\x08\x08PRINT 2\r'
             b'PRINT "ab"\x08\x08cd"\r? "x\x08"+1\r? "q" ; "w\x08\x08e"\r'
             b'10 ? "' + b'Z' * 80 + b'"\rLIST\r? 1' + b'1' * 75 + b'\r'
             b'? 1\x01\x1b2\r\x7f\x08? 3\rprint "MiXeD" ; abs(-4)\r'),
    # errors typed directly
    ('errors', b'X\rFOO\rPRINT 1+\rPRINT (1\rPRINT 1)\rLET =3\rLET A\rA=\r=1\r1+2\r? ABS 3\r? RND(\r'
               b'? 1/0\r? 5/(2-2)\rGOTO 999\rGOSUB 5\rRETURN\rNEXT\rNEXT I\rFOR\rFOR I\rFOR I=1\rFOR I=1 TO\r'
               b'IF\rIF 1\rTHEN\rTO\rSTEP\r@(1\r@1=2\rINPUT\rINPUT 1\rPRINT "OK"\r? 3 4\r? A B\r'
               b'?"A"1\r10 X\r20 ? 1/0\r30 GOTO 77\rRUN\r10\rRUN\r20\rRUN\rLIST\r30\r40 RETURN\rRUN\r'
               b'40 NEXT J\rRUN\r40 PRINT 1:FOOD\rRUN\r40 ?(\rRUN\r40 ? 2:? 1/0:? 3\rRUN\r'
               b'40 GOSUB 40\rRUN\r40 FORI=1TO2:FORJ=1TO2:FORK=1TO2:FORL=1TO2:FORM=1TO2:FORN=1TO2\r'
               b'41 FORO=1TO2:FORP=1TO2:FORQ=1TO2\rRUN\r40\r41\r\x03RUN\r\x03\r'),
    # FOR and NEXT: nesting, unwinding, negative STEP, the depth limit; the FOR stack is
    # emptied at every prompt, so a NEXT typed or reached after the prompt finds no FOR
    ('for', b'10 FOR I=1 TO 3\r20 FOR J=I TO 3\r30 PRINT I*10+J;" ";\r40 NEXT J\r50 NEXT I\r60 PRINT\r'
            b'70 FOR K=10 TO 1 STEP -3:PRINT K;:NEXT K\r80 PRINT\r90 FOR K=5 TO 1:PRINT K:NEXT\r'
            b'100 FOR I=1 TO 2\r103 FOR J=1 TO 5:PRINT I;J;" ";:IF J=2 THEN GOTO 109\r106 NEXT J\r'
            b'109 NEXT I\r'
            b'120 PRINT:PRINT "OUT",I,J\r'
            b'130 FOR A=1 TO 2:FOR B=1 TO 2:FOR A=7 TO 8:PRINT A;B;" ";:NEXT A\r140 PRINT\r'
            b'150 FOR N=-5 TO -9 STEP -2:? N;:NEXT N:?\r160 FOR N=32765 TO 32767:? N;:NEXT N:?\r'
            b'170 FOR N=1 TO 6 STEP 2*1:? N;:NEXT:?\r180 FOR S=3 TO 0 STEP 1:? "Z";:NEXT S:?\r'
            b'190 END\rRUN\rNEXT B\rNEXT A\r'
            b'NEW\r10 FOR A=1 TO 2\r11 FOR B=1 TO 2\r12 FOR C=1 TO 2\r13 FOR D=1 TO 2\r14 FOR E=1 TO 2\r'
            b'15 FOR F=1 TO 2\r16 FOR G=1 TO 2\r17 FOR H=1 TO 2\r18 PRINT "EIGHT"\r19 FOR I=1 TO 2\r'
            b'20 PRINT "NINE"\rRUN\rFOR Q=1 TO 3:? Q;:NEXT Q\rFOR Q=1 TO 3\rNEXT Q\rNEXT Q\r'
            b'NEW\r10 FOR I=1 TO 3\r20 NEXT X\rRUN\r20 NEXT\rRUN\r'
            b'NEW\r10 FOR I=1 TO 3:? I;\r20 END\r30 NEXT I\rRUN\rNEXT I\rGOTO 30\r'
            b'100 NEXT I\r110 ? "END"\rFOR I=1 TO 3:GOTO 100\rFOR I=1 TO 3:? I;:GOTO 110\rGOTO 100\r? "OK"\r'),
    # GOSUB and RETURN, to the depth limit
    ('gosub', b'10 N=0\r20 GOSUB 100\r30 PRINT "BACK",N\r40 END\r100 N=N+1\r110 IF N<20 THEN GOSUB 100\r'
              b'120 RETURN\rRUN\r110 IF N<16 THEN GOSUB 100\rRUN\r110 IF N<17 THEN GOSUB 100\rRUN\r'
              b'NEW\r10 GOSUB 30:PRINT "A":GOSUB 30:PRINT "B":END\r30 PRINT "S";:RETURN\rRUN\r'
              b'NEW\r10 GOSUB 20+10\r20 PRINT "TWENTY"\r30 PRINT "THIRTY":RETURN\rRUN\r'
              b'NEW\r10 X=40\r20 GOTO X\r30 PRINT "NO"\r40 PRINT "YES"\r50 GOTO 2*30\r60 STOP\r70 ? 7\rRUN\r'
              b'GOTO 70\rGOSUB 70\r'),
    # IF, several statements, LET, REM, END and STOP, RUN n
    ('statements', b'10 A=1:B=2:C=A+B:PRINT C:IF C=3 THEN PRINT "THREE":PRINT "SAME LINE"\r'
                   b'20 IF C=4 THEN PRINT "FOUR":PRINT "NOT SEEN"\r30 PRINT "NEXT":IF 1 PRINT "NO THEN"\r'
                   b'40 IF 0 THEN 99\r50 IF 1 THEN 70\r60 PRINT "SKIPPED"\r70 REM HERE: ? "NOT":?\r'
                   b'80 LET D=4:LETE=5:PRINT D;E\r90 IF D>E THEN PRINT "BIG" : END\r'
                   b'100 IF D<E THEN PRINT "SMALL" : STOP\r110 PRINT "AFTER"\rRUN\rRUN 50\rRUN 110\r'
                   b'IF 1 THEN 110\rGOTO 110\r:\r::? 1::? 2:\rREM ANYTHING " AT ALL\rEND\rSTOP\r? "Z":END:? "Y"\r'),
    # INPUT
    ('input', b'10 INPUT A\r20 INPUT "TWO";B,C\r30 PRINT A,B,C\r40 INPUT @(3)\r50 PRINT @(3)\r'
              b'60 INPUT "X=" X\r70 PRINT X\r80 INPUT Y,\r90 ? Y\rRUN\r'
              b'5\r6\r7\r8*2\r-9\r1+\rRUN\rA\r2,3\r4\r5\r6\r7\rINPUT Q\r(1+2)*3\r? Q\r'
              b'INPUT "NO VAR"\rINPUT "P";P\rRND(1)\r? P\r'),
    # BREAK: Ctrl-C while running, and a long running program
    ('break', b'10 I=0\r20 I=I+1\r30 GOTO 20\rRUN\r\x03? I\rRUN\r\x03? I\r'
              b'NEW\r10 FOR I=1 TO 100\r20 S=S+I\r30 NEXT I\r40 PRINT S\rS=0\rRUN\r'),
    # BREAK stops a loop that never ends a line: GOTO, IF THEN, RUN n and GOSUB count, as line ends do
    ('break2', b'10 GOTO 10\rRUN\r\x03? "A"\rGOTO 10\r\x03? "B"\r10 IF 1 THEN 10\rRUN\r\x03? "C"\r'
               b'10 RUN 10\rRUN\r\x03? "D"\r10 A=A+1:GOTO 10\rRUN\r\x03? A\rGOTO 10\r\x03? A\r'
               b'10 A=A+1:IF A<5 THEN 10\r20 GOTO 30\r30 A=A+1:GOTO 20\rRUN\r\x03? A\r'
               b'NEW\r10 GOSUB 20:GOTO 10\r20 RETURN\rRUN\r\x03? "E"\r'),
    # running out of memory: SORRY, and what is left still runs
    ('memory', b'10 PRINT "FIRST"\r' + FILL + b'LIST 1050\r20 PRINT "SECOND"\rRUN\r1000\r1001\r1002\r'
               b'1050 REM ' + b'Y' * 62 + b'\r1051 REM ' + b'Y' * 62 + b'\rLIST 1036\r'
               b'20 PRINT "SECOND"\rRUN\rNEW\r10 PRINT "EMPTY"\rRUN\r'),
    # line 32767 is the end-of-program sentinel, never a target: HOW?, as for any missing line
    ('sentinel', b'GOTO 32767\rGOSUB 32767\rRUN 32767\rIF 1 THEN 32767\r10 PRINT "TEN"\rGOTO 32767\r'
                 b'20 GOTO 32767\rRUN\r20 GOSUB 32767\rRUN\r20 IF 1 THEN 32767\rRUN\r20 RUN 32767\rRUN\r'
                 b'20 GOTO 32766\r32766 PRINT "LAST"\rRUN\rGOTO 32766\r20 GOTO 32767-1+1\rRUN\rLIST\r? "OK"\r'),
    # RND(0) is HOW?, as dividing by 0 is, and leaves 0
    ('rnd0', b'? RND(0)\r? RND(1-1)+5\rA=RND(0)\r? A\rB=7/0\r? B\r? RND(\r? 1/\r? RND(1)\r'
             b'10 X=3:X=RND(0)\r20 ? "NO"\rRUN\r? X\r10 X=RND(-5):? X\rRUN\r'),
    # GOSUB and RETURN typed at the prompt, each followed by a statement
    ('direct', b'10 PRINT "SUB";:RETURN\r20 PRINT "TWENTY"\r30 GOSUB 10:RETURN\r40 PRINT 1/0\r'
               b'GOSUB 10:PRINT " BACK"\r? "NEXT"\rGOSUB 10\r? 2\rRETURN\r? 3\r'
               b'GOSUB 30:? " X"\rGOSUB 30:GOSUB 10:? " Y"\rFOR I=1 TO 3:GOSUB 10:NEXT I:? " D"\r'
               b'GOSUB 20\r? 4\rRETURN\r? 5\rGOSUB 40\r? 6\rGOSUB 99\r? 7\r'
               b'50 GOSUB 10:END\rGOSUB 50\r? 8\rRETURN\r? 9\rRUN\r? 10\rRETURN\r? 11\r'
               b'60 GOSUB 70:PRINT "BACK"\r70 RETURN\rGOSUB 60:? "AGAIN"\rIF 1 THEN GOSUB 10:? " IF"\r'),
    # RUN n: as GOTO n; RUN alone starts at the first line
    ('run', b'10 PRINT "TEN"\r20 PRINT "TWENTY"\r30 END\r35 GOTO 40\r40 RUN 20\r'
            b'RUN\rRUN 20\rRUN 25\rRUN 30\rRUN 5\rRUN 10+10\rA=20:RUN A\r? A\rRUN 0\rRUN 1+\r'
            b'RUN 35\rRUN:? "NOT"\rRUN 99:? "NOT"\rRUN 2*(5+5)\rRUN 40000\r'
            b'NEW\rRUN\rRUN 10\r10 ? "A":RUN 20\r20 ? "B"\rRUN\rRUN 20:? "NOT"\r'),
    # memory full at the limit, to the byte
    ('limit', FILL2 + b'LIST\rRUN\r'),
    ('limit2', FILL2 + b'LIST\rRUN\r'),
    ('limit_low', FILL2 + b'LIST\rRUN\r'),
    ('limit2_low', FILL2 + b'LIST\rRUN\r'),
    ('bye', b'BYE\r'),
]


def versions(names):
    out = []
    for n in names:
        if os.path.exists(n):
            out.append(n)
        else:
            out += [os.path.join(OPT, n.upper() + '.B8S'), os.path.join(OPT, n.upper() + '.TXT')]
    return out


def main_ref(names):
    orig = open(ORIG, 'rb').read()
    fails = 0
    exp = {}
    for name, keys in SESSIONS:
        top, lim = TOPS.get(name, TOP), LOW if name.endswith('_low') else LIMIT
        out, err = run(orig, keys, top=top, lim=lim)
        chk, cerr = run(orig, keys, checked=True, top=top, lim=lim)
        exp[name] = out
        if chk != out or cerr:
            fails += 1
            print(f'  FAIL TINYBAS on a checked ref.py, {name}: error {cerr}, {chk[-50:]!r}')
    for low in ('', '_low'):
        if b'SORRY' in exp['limit' + low] or exp['limit2' + low].count(b'SORRY') != 1:
            fails += 1
            print(f'  FAIL TINYBAS\'s memory limit is not the heap limit (limit{low})')
    print(f'TINYBAS: {len(SESSIONS)} sessions{"" if fails else ", clean on a checked ref.py"}')
    for f in versions(names):
        prog = open(f, 'rb').read()
        if f.endswith('.TXT'):
            b = f[:-4] + '.B8S'
            if os.path.exists(b) and strip(prog) != open(b, 'rb').read():
                fails += 1
                print(f'  FAIL {os.path.basename(b)} is not {os.path.basename(f)} stripped')
        bad = 0
        for name, keys in SESSIONS:
            top, lim = TOPS.get(name, TOP), LOW if name.endswith('_low') else LIMIT
            for checked in (False, True):
                out, err = run(prog, keys, checked=checked, top=top, lim=lim)
                if out != exp[name] or err:
                    bad += 1
                    d = next((i for i in range(min(len(out), len(exp[name]))) if out[i] != exp[name][i]),
                             min(len(out), len(exp[name])))
                    print(f'  FAIL {os.path.basename(f)} {name} {"checked" if checked else ""} error {err}'
                          f' at byte {d}:\n    got {out[max(0, d - 60):d + 40]!r}\n    exp {exp[name][max(0, d - 60):d + 40]!r}')
                    break
        fails += bad
        print(f'{os.path.basename(f)}: {"PASS" if not bad else str(bad) + " FAILED"}')
    sys.exit(1 if fails else 0)


Z80_TICKS = 40_000_000_000      # TBSIZE is slow: some sessions pass the harness's 4 billion


def main_z80(d, names):
    import harness_z80
    fails = 0
    for f in versions(names):
        prog = open(f, 'rb').read()
        for hexf in sorted(glob.glob(f'{d}/*-gen*.hex')):
            base = hexf[:-4]
            plat = harness_z80.plat(base + '.lst')
            bad = 0
            for name, keys in SESSIONS:
                checked = base.endswith('-chk')
                exp = Ref(prog, keys, checked=checked, **plat).run(STEPS)
                r = harness_z80.Run(hexf, base + '.lst', prog, keys, maxticks=Z80_TICKS)
                got = r.run()
                if got != exp:
                    bad += 1
                    d0 = next((i for i in range(min(len(got), len(exp))) if got[i] != exp[i]), min(len(got), len(exp)))
                    print(f'  FAIL {os.path.basename(base)} {os.path.basename(f)} {name} ({r.ended}) at {d0}:'
                          f'\n    got {got[max(0, d0 - 40):d0 + 40]!r}\n    exp {exp[max(0, d0 - 40):d0 + 40]!r}')
            fails += bad
            print(f'{os.path.basename(base):24} {os.path.basename(f):12} {"PASS" if not bad else str(bad) + " FAILED"}')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--z80']:
        main_z80(a[1], a[2:] or [ORIG])
    else:
        main_ref(a or ['TBSPEED', 'TBSIZE'])
