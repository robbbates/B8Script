"""usage: profile_tiny.py [OUT.json]

Profile the B8Script corpus for a 512-byte-RAM target (ATtiny85).

Runs every scripted test on an instrumented ref.py and records, per program:
peak data stack, peak return stack, heap peak, letters used, characters used,
`_` and ` use, n~? line lengths, and where stores land (cells, system cells,
program text, heap, elsewhere), and whether the IP ever runs outside the text.
"""
import sys, os, json, collections
T = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, T)
os.chdir(T)
from ref import Ref, NeedKey
import test_games, test_tweets

ROOT = os.path.normpath(os.path.join(T, '..', '..'))


class Prof(Ref):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.dsmax = self.rsmax = 0
        self.heapmax = self.progend
        self.calls = set(); self.vars = set(); self.defs = set()
        self.chars = collections.Counter()
        self.under_ = []; self.grave = collections.Counter()
        self.readline_n = set()
        self.stores = collections.Counter()
        self.ipzones = collections.Counter()
        self.sysreads = set(); self.touched = set()

    def zone(self, a):
        L = self.let
        if L <= a < L + 0x34 or L + 0x40 <= a < L + 0x74:
            return 'cells'
        if L <= a < L + 0x80:
            return 'sys'
        if self.lb <= a < self.lb + 0x80:
            return 'linebuf'
        if self.prog_at <= a < self.progend:
            return 'text'
        if self.progend <= a < self.heaplim:
            return 'heap'
        return 'other'

    def owner(self, a):
        if self.zone(a) == 'cells':
            self.touched.add(chr(0x41 + (a - self.let) // 2))

    def step(self):
        if self.m[self.ip] == ord('?') and not self.inp:
            raise NeedKey
        c = self.m[self.ip]
        z = self.zone(self.ip)
        self.ipzones[z] += 1
        C = chr(c)
        if 33 <= c < 127:
            self.chars[C] += 1
        if 'A' <= C <= 'Z':
            self.calls.add(C)
        elif 'a' <= C <= 'z':
            self.vars.add(C)
        elif C == '[':
            n = chr(self.m[(self.ip + 1) & 0xFFFF])
            if n.isalpha():
                self.defs.add(n)
        elif C in '!.^' and self.ds:
            self.stores[self.zone(self.ds[-1])] += 1
            self.owner(self.ds[-1])
        elif C in '@,' and self.ds:
            self.owner(self.ds[-1])
            if self.zone(self.ds[-1]) in ('sys', 'other'):
                self.sysreads.add(self.ds[-1])
        elif C == '_' and self.ds:
            self.under_.append(self.s(self.ds[-1]))
        elif C == '`':
            n = chr(self.m[(self.ip + 1) & 0xFFFF])
            self.grave['load' if n in '0123456789ABCDEFabcdef' else 'exec'] += 1
        elif C == '?' and self.ds and self.s(self.ds[-1]) < 0:
            self.readline_n.add(-self.s(self.ds[-1]))
        super().step()
        self.dsmax = max(self.dsmax, len(self.ds))
        self.rsmax = max(self.rsmax, len(self.rs))
        self.heapmax = max(self.heapmax, self.r(self.heapcell))


def merge(acc, p):
    if acc is None:
        acc = dict(dsmax=0, rsmax=0, heap=0, calls=set(), vars=set(), defs=set(), chars=collections.Counter(),
                   under=[], grave=collections.Counter(), readline=set(), stores=collections.Counter(),
                   ipz=collections.Counter(), sysreads=set(), touched=set(), textlen=0, runs=0, errors=0)
    acc['dsmax'] = max(acc['dsmax'], p.dsmax); acc['rsmax'] = max(acc['rsmax'], p.rsmax)
    acc['heap'] = max(acc['heap'], p.heapmax - p.progend)
    for k, v in (('calls', p.calls), ('vars', p.vars), ('defs', p.defs), ('readline', p.readline_n),
                 ('sysreads', p.sysreads), ('touched', p.touched)):
        acc[k] |= v
    acc['chars'] += p.chars; acc['under'] += p.under_; acc['grave'] += p.grave
    acc['stores'] += p.stores; acc['ipz'] += p.ipzones
    acc['textlen'] = p.progend - p.prog_at - 1
    acc['runs'] += 1; acc['errors'] += p.error is not None
    return acc


R = {}
def go(name, path, keys, steps):
    src = open(path, 'rb').read()
    p = Prof(src, keys, checked=True)
    p.run(steps)
    R[name] = merge(R.get(name), p)

for game, what, keys, texts in test_games.TESTS:
    go(game, os.path.join(ROOT, 'games', game + '.B8S'), keys, test_games.STEPS.get(game, 20_000_000))
for folder, tests in test_tweets.TESTS.items():
    for game, what, keys, texts, end in tests:
        go(f'{folder}/{game}', os.path.join(ROOT, 'games', folder, game + '.B8S'), keys, 20_000_000)
P = os.path.join(ROOT, 'programs')
go('SIEVE', os.path.join(P, 'SIEVE.B8S'), b'1\r', 100_000_000)
go('PI', os.path.join(P, 'PI.B8S'), b'100\r', 400_000_000)
go('MANDEL', os.path.join(P, 'MANDEL.B8S'), b'', 100_000_000)
go('TINYBAS', os.path.join(P, 'TINYBAS.B8S'),
   b'10 FOR I=1 TO 5\r20 PRINT I*I;" ";\r30 NEXT I\r40 PRINT\r50 IF 3>2 THEN PRINT "YES"\r'
   b'60 GOSUB 100\r70 END\r100 PRINT "SUB",RND(1),ABS(-7)\r110 RETURN\rLIST\rRUN\r'
   b'200 LET A=7*(3+4)/2\r210 PRINT A,A-50,-A\rRUN 200\rBYE\r', 200_000_000)

out = {}
for n, a in R.items():
    out[n] = dict(text=a['textlen'], ds=a['dsmax'], rs=a['rsmax'], heap=a['heap'],
                  words=''.join(sorted(a['calls'] | {d for d in a['defs'] if d.isupper()})),
                  vars=''.join(sorted(a['vars'] | {d for d in a['defs'] if d.islower()})),
                  under=sorted(set(a['under']))[:12], grave=dict(a['grave']), readline=sorted(a['readline']),
                  stores=dict(a['stores']), ipz=dict(a['ipz']), sysreads=sorted(hex(x) for x in a['sysreads'])[:8],
                  chars=''.join(sorted(a['chars'])), stray=''.join(sorted(a['touched'] - a['vars'] - a['calls'] - a['defs'])), undercount=len(a['under']), negunder=any(x<0 for x in a['under']), runs=a['runs'], errors=a['errors'])
json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else 'profile.json', 'w'), indent=1)
print('done', len(out))
