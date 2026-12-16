"""Measure how deep each program's two stacks go.

usage: stackdepth.py [NAME...]

Runs the scripted play of test_tweets.py, test_games.py, test_programs.py,
test_chess.py and test_b8scalc.py on the reference interpreter (ref.py), and
records the deepest the data stack and the return stack get for each program.
It prints a Markdown table for "Stack depth" in docs/benchmarks.md. A stack
filled to ref.py's limit was overrun on purpose (B8SCALC makes a formula that
leaves too many values overflow): it shows as "full".

With NAMEs (such as HURKLE CHESS), only the tests of those programs run. The
whole corpus takes about five minutes.

The figures are peaks under the tests' key sequences, not proven worst cases:
a longer game or another position can go deeper. A .TXT and its .B8S count as
one program, the deeper of the two.
"""
import sys, os, io, glob, runpy, contextlib

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.normpath(os.path.join(here, '..', '..'))
sys.path.insert(0, here)
import ref
from b8strip import strip

peak = {}
_init, _step = ref.Ref.__init__, ref.Ref.step


def init(self, prog, *a, **k):
    _init(self, prog, *a, **k)
    self._peak = peak.setdefault(bytes(prog), [0, 0])


def step(self):
    _step(self)
    p = self._peak
    if len(self.ds) > p[0]:
        p[0] = len(self.ds)
    if len(self.rs) > p[1]:
        p[1] = len(self.rs)


ref.Ref.__init__, ref.Ref.step = init, step

want = [a.upper() for a in sys.argv[1:]]
files = {}
for f in (glob.glob(f'{root}/games/**/*.B8S', recursive=True) + glob.glob(f'{root}/games/**/*.TXT', recursive=True)
          + glob.glob(f'{root}/programs/*.B8S') + glob.glob(f'{root}/programs/*.TXT')
          + glob.glob(f'{root}/programs/small/*.B8S') + glob.glob(f'{root}/programs/small/*.TXT')):
    name = os.path.splitext(os.path.relpath(f, root))[0]
    files[name] = open(f, 'rb').read()
progs = {os.path.basename(n) for n in files if n.startswith('programs/')}

suites = [('test_tweets.py', want), ('test_games.py', want)]
if not want or any(n in progs for n in want):
    suites.append(('test_programs.py', []))
if not want or 'CHESS' in want:
    suites.append(('test_chess.py', []))
if not want or 'B8SCALC' in want:
    suites.append(('test_b8scalc.py', []))

os.chdir(here)
for mod, args in suites:
    sys.argv = [mod] + args
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            runpy.run_path(mod, run_name='__main__')
        except SystemExit:
            pass

if not want or 'TINYBAS' in want:
    # Tiny BASIC is played only in run_tests.py, on the CPU builds: the same
    # BASIC program here, on ref.py with keys typed as test_tinybas.py types them
    # (the Break check sees no key, so it doesn't take one of the next command's)
    from test_tinybas import Tiny
    Tiny(files['programs/TINYBAS'],
            b'10 FOR I=1 TO 5\r20 PRINT I*I;" ";\r30 NEXT I\r40 PRINT\r50 IF 3>2 THEN PRINT "YES"\r'
            b'60 GOSUB 100\r70 END\r100 PRINT "SUB",RND(1),ABS(-7)\r110 RETURN\rLIST\rRUN\r'
            b'200 LET A=7*(3+4)/2\r210 PRINT A,A-50,-A\rRUN 200\rBYE\r').run(200_000_000)


def owner(code):
    """The program this code is: the file itself, a CP/M-padded copy, or a test
    harness built on its stripped code (test_chess.py adds words to CHESS)."""
    code = code.rstrip(b'\x1a')
    for n, c in files.items():
        if code == c or code == c.rstrip(b'\x1a'):
            return n
    for n, c in files.items():
        s = strip(c)
        if len(s) > 100 and code.startswith(s[:100]):
            return n
    return None


table = {}
for code, (d, r) in peak.items():
    n = owner(code)
    if n is None or (want and os.path.basename(n) not in want):
        continue
    t = table.setdefault(n, [0, 0])
    t[0], t[1] = max(t[0], d), max(t[1], r)

print('| Program | Data stack | Return stack |')
print('|---|---|---|')
for n, (d, r) in sorted(table.items(), key=lambda kv: (-max(kv[1]), kv[0])):
    print(f'| `{n}` | {"full" if d >= ref.DS_MAX else d} | {"full" if r >= ref.RS_MAX else r} |')
