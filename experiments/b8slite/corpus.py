"""What B8S Lite lacks, program by program: python3 corpus.py [--run]

Reads every .B8S in games/ and programs/ and counts the commands and forms
that B8Script has and B8S Lite does not, the way the interpreter reads the
text (strings, comments included, are stepped over whole, and only their
escapes are counted). It sorts each program into:

  as is   none of them: it should run on Lite unchanged;
  easy    only forms with a direct emulation in Lite (CORPUS.md lists
          them): ~ | ^ \\ /; /a-/z, _, n~?, 0? and [ and a space;
  hard    a form with none: a timed key read, a console escape, an event,
          a hex load.

Prints Markdown tables (CORPUS.md holds them, with notes on the hard ones).

corpus/ holds the programs rewritten for Lite, at the same paths as their
originals. --run checks each: it must have none of the forms Lite lacks and
print what the original prints on ref.py with the same keys (keys()), both
run on Lite and run on ref.py itself (it must run on B8Script too). Some
originals seed their random numbers with 32767?, the ms left when a key came;
the rewrites count looks at the keyboard instead. ref.py's 32767? is given
that count as its rest (SeedRef), so both draw the same numbers.
"""
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
HEX = set(b'0123456789ABCDEFabcdef')

# (key, heading, class): the columns, in order
FORMS = [
    ('~', '`~`', 'easy'),               # 0 x-
    ('|', '`\\|`', 'easy'),             # a b: { & } + % - ... : a+b-(a&b)
    ('^', '`^`', 'easy'),               # n a: :{ @ + :} !  ... ( n addr -- new )
    ('\\', '`\\`', 'easy'),             # a ( ) around the rest of the block
    ('/;', '`/;`', 'easy'),             # /M/J
    ('/x', '`/a`-`/z`', 'easy'),        # "..."$ x@# "..."$
    ('_', '`_`', 'easy'),               # h@%h@+h!, over a string or past the end
    ('n~?', '`n~?`', 'easy'),           # a line read: a word, into a string
    ('0?', '`0?`', 'easy'),             # K: 1? in a loop until a key
    ('[ ', '`[` and a space', 'easy'),  # [x ... ] then x@
    ('n?', '`n?` n>1', 'hard'),         # a timed key
    ('?', '`?` count not a literal', 'hard'),
    ('esc', '`` /{ /} /\\| /` /~ ``', 'hard'),
    ('ev', 'events `[0`-`[3`', 'hard'),
    ('hex', 'hex load', 'hard'),
    ('other', 'other', 'hard'),         # a byte Lite does not take outside strings
]
LITE = set(b'0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'
           b'[]+-*<=>&:;%{}@!,.()"$#\'?`/')


def scan(t):
    """Counts of the forms Lite lacks in program text t (bytes)."""
    n = dict.fromkeys(k for k, _, _ in FORMS)
    n = {k: 0 for k in n}
    i = 0
    while i < len(t):
        c = t[i]
        i += 1
        if c == 0x22:                                   # a string: only its escapes
            while i < len(t) and t[i] != 0x22:
                if t[i] == 0x2F:                        # /
                    e = t[i + 1]
                    if e == 0x3B:
                        n['/;'] += 1
                    elif 0x61 <= e <= 0x7A:
                        n['/x'] += 1
                    elif e in b'{}|`~':
                        n['esc'] += 1
                    i += 1
                i += 1
            i += 1
        elif c == 0x3F:                                 # ?: what is its count?
            j = i - 1
            neg = j > 0 and t[j - 1] == 0x7E
            if neg:
                j -= 1
            k = j
            while k > 0 and 0x30 <= t[k - 1] <= 0x39:
                k -= 1
            if k == j:
                n['?'] += 1
            elif neg:
                n['n~?'] += 1
                n['~'] -= 1                             # that ~ is the n~?'s own
            elif int(t[k:j]) == 0:
                n['0?'] += 1
            elif int(t[k:j]) > 1:
                n['n?'] += 1
        elif c == 0x5B and i < len(t) and 0x30 <= t[i] <= 0x33:
            n['ev'] += 1
        elif c == 0x5B and i < len(t) and t[i] <= 0x20:
            n['[ '] += 1
        elif c == 0x60 and i < len(t) and t[i] in HEX:
            n['hex'] += 1
        elif chr(c) in '~|^\\_':
            n[chr(c)] += 1
        elif c > 0x20 and c not in LITE:
            n['other'] += 1
    return n


def classify(n):
    if any(n[k] for k, _, cl in FORMS if cl == 'hard'):
        return 'hard'
    if any(n.values()):
        return 'easy'
    return 'as is'


def programs():
    out = []
    for top in ('games', 'programs'):
        for d, _, fs in sorted(os.walk(os.path.join(ROOT, top))):
            for f in sorted(fs):
                if f.endswith('.B8S'):
                    p = os.path.join(d, f)
                    out.append((os.path.relpath(p, ROOT), open(p, 'rb').read()))
    return out


def table(rows):
    used = [(k, h) for k, h, _ in FORMS if any(n[k] for _, _, n, _ in rows)]
    print('| Program | Bytes | Class | ' + ' | '.join(h for _, h in used) + ' |')
    print('|---|--:|---|' + '--:|' * len(used))
    order = {'as is': 0, 'easy': 1, 'hard': 2}
    for name, size, n, cl in sorted(rows, key=lambda r: (order[r[3]], r[0])):
        print(f'| {name} | {size} | {cl} | ' + ' | '.join(str(n[k] or '') for k, _ in used) + ' |')
    tot = {cl: sum(1 for r in rows if r[3] == cl) for cl in order}
    print(f'\n{len(rows)} programs: {tot["as is"]} as is, {tot["easy"]} easy, {tot["hard"]} hard.\n')
    print('| Hard form | Programs using it | Hard only because of it |')
    print('|---|--:|---|')
    for k, h, cl in FORMS:
        if cl != 'hard' or not any(n[k] for _, _, n, _ in rows):
            continue
        only = [os.path.basename(nm)[:-4] for nm, _, n, _ in rows
                if n[k] and not any(n[j] for j, _, c in FORMS if c == 'hard' and j != k)]
        print(f'| {h} | {sum(1 for _, _, n, _ in rows if n[k])} | {", ".join(only)} |')


# --run: the keys each rewrite is checked with, from the B8Script test suites
# (test_tweets.py, test_programs.py) and a few more.
def keys():
    sys.path.insert(0, os.path.join(ROOT, 'B8Script-interpreters', 'testing'))
    from test_programs import HEX_IN, MON_IN, MON30_IN
    from test_tweets import kingdom, blackjack, WW, lightr

    def unseed(t, n):                   # a test_tweets.seeded() run, its seed n looks
        return seed(n, t.keys[1:])
    return {
        'games/tweet140/LANDER.B8S': [b'0' * 21 + b'99998999996', b'0' * 26, b'0' * 27 + b'9',
                                      b'3456789' * 4 + b'0' * 20],
        'games/tweet140/RPS.B8S': [b'123123123', b'33323', b'33323k3', b'1' * 40 + b'k' + b'2' * 30],
        'games/tweet280/KINGDOM.B8S': [kingdom(0), kingdom(0.5), b'500\r', b'500\rk',
                                       b'2000\r' * 10 + b'k' + b'9999\r' * 3,
                                       b'40000\r' + b'2000\r' * 9],     # wraps negative: D
        'games/tweet280/NIM357.B8S': [b'1121111121212121', b'1121111121212121k', b'11' + b'31' * 6,
                                      b'3322113311'],
        'games/tweet280/TICTAC.B8S': [b'1739', b'2938', b'5123', b'1234', b'9876', b'3x71',
                                      b'7?39'],                  # ? doubles to -32768
        'programs/HEXLOAD.B8S': [HEX_IN, b'abc\x08\x08x:\x08\r' + HEX_IN, b'x' * 100 + b'\r' + HEX_IN],
        'programs/MANDEL.B8S': [b''],
        'programs/MON.B8S': [MON_IN, b'c000: 41 42\rc000\r\x08\x08C000.C003\r?\rq\r'],
        'programs/PI.B8S': [b'60\r', b'0\r', b'1\r', b'x'],
        'programs/FORM.B8S': [b'Robb\tllllllllllljj\t \t \t \tlllllll\t\r', b'\x1b', b'\t\t\t\t\t\t\t\r',
                              b'abcdefghijkl\x08\x7f\t\t\t\t\tj j\t ', b'Al\tj\tj \tl\t \t\t ',
                              b'\tjjjj \t\t\t\t llll \t\r'],
        'programs/SIEVE.B8S': [b'1\r', b'0\r', b'2x'],
        'games/tweet140/HILO.B8S': [seed(4, b'64\r32\r16\r8\r4\r'), seed(1, b'100\r50\r25\r12\r6\r3\r2\r'),
                                    b'k0\rk0\r', seed(300, b'99\r'), b'k\x03'],
        'games/tweet140/HURKLE.B8S': [seed(23, b'32'), seed(23, b'0009952232'), seed(23, b'0009952233'),
                                      b'k00k00', seed(1234, b'43')],
        'games/tweet140/NIM.B8S': [seed(4, b'333333'), seed(1, b'333333'), b'k3', seed(1, b'333333') + b'k3',
                                   seed(6, b'123123123')],
        'games/tweet280/BLACKJCK.B8S': [unseed(blackjack(1, b'hs' * 8), 1), unseed(blackjack(1, b'h' * 30), 1),
                                        unseed(blackjack(500, b'shshsh'), 500)],
        'games/tweet280/HANGMN28.B8S': [seed(1, b'toggle'), seed(1, b'zqxjvw'), seed(1, b'toggle') + b'kTHREAD',
                                        seed(23, b'aeiouRNST')],
        'games/tweet280/MASTER28.B8S': [seed(64, b'1122\r3344\r5566\r1234\r4321\r'), seed(64, b'1111\r' * 10) + b'k',
                                        seed(9, b'12\r1\x08\x0834567\r\x08\r65\x084\r' + b'6543\r' * 7)],
        'games/tweet280/WORDY.B8S': [seed(16, WW[1].encode() + WW[0].upper().encode(), key=b'x'),
                                     seed(1, b'sassyabcdeeeeeeqqqqqzzzzzrrrrr', key=b'x') + b'k',
                                     seed(37, b'ABCDEfghijKLMNOpqrstUVWXYzzzzz')],
        'games/tweet140/LIGHTS14.B8S': [lightr(k)[0] + lightr(k)[1] for k in (1, 2, 37, 50)] +
                                       [lightr(23)[0] + b' 0' + lightr(23)[1].upper() + b'0'],
        'games/tweet280/CHOMP.B8S': [b'34', b'2111', b'1027', b'4711213141'],
        'games/tweet140/PIG.B8S': [b'r' + b''.join(seed(i % 7, key=b'r') for i in range(40)) + b'h',
                                   b''.join(seed(5, key=b'r') * 3 + b'h' for _ in range(7)) + b'r',
                                   b'h' * 3 + seed(12, key=b'r') + seed(7, key=b'h')],
        'programs/small/MANDEL31.B8S': [b''],
        'programs/small/MON30.B8S': [MON30_IN, b'c000: 41 42\rc000\r' + b'x' * 40 + b'\rq\r'],
    }


# MON and MON30 first print where free memory starts, which differs between
# builds (and on Lite): the comparison starts after that line, as
# test_programs.py's does.
SKIP_FIRST_LINE = {'programs/MON.B8S', 'programs/small/MON30.B8S'}


def seed(n, after=b'', key=b'k'):
    """Keys for a seeded program: n looks that find no key, then key: the seed is n."""
    return b'\0' * n + key + after


def seedref():
    from run import LiteRef
    from ref import NeedKey

    class SeedRef(LiteRef):
        """32767? leaves the key and, as its rest, the looks that found none
        before it, which is what the rewrites' poll loop counts. Once the keys
        are used up, 1000 more looks end the run (it waits), as run()'s idle
        does: a rewrite waits for a key with 1? in a loop."""
        idle = 1000

        def getk(self, typed=True):
            if not self.lk:
                self.idle -= 1
                if self.idle < 0:
                    raise NeedKey
            return super().getk(typed)

        def key_cmd(self):
            if not (self.ds and self.ds[-1] == 32767):
                return super().key_cmd()
            self.under = 's'
            self.ip += 1
            self.pop()
            n = 0
            while self.lk and self.lk[0] == 0:
                self.lk.pop(0)
                n += 1
            if not self.lk:
                raise NeedKey                   # the keys are used up: it waits
            k = self.lk.pop(0)
            if k == 3:
                self.ctlc()
            self.push(k)
            self.push(n if k else 0)
    return SeedRef


def rewrites():
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'corpus')
    out = []
    for d, _, fs in sorted(os.walk(here)):
        for f in sorted(fs):
            if f.endswith('.B8S'):
                out.append(os.path.relpath(os.path.join(d, f), here).replace(os.sep, '/'))
    return out


def confirm():
    from run import run
    SeedRef = seedref()
    here = os.path.dirname(os.path.abspath(__file__))
    kk = keys()
    bad = 0
    names = rewrites()
    for name in names:
        lite = open(os.path.join(here, 'corpus', name), 'rb').read()
        if not os.path.exists(os.path.join(ROOT, name)):
            print(f'{name}: no original in games/ or programs/')
            bad += 1
            continue
        orig = open(os.path.join(ROOT, name), 'rb').read()
        if classify(scan(lite)) != 'as is' or name not in kk:
            print(f'{name}: ' + ('has forms Lite lacks' if name in kk else 'has no keys to check it with'))
            bad += 1
            continue
        for k in kk[name]:
            o, how, _, _ = run(lite.decode('latin1'), k, limit=20_000_000_000, idle=1000)
            ro = SeedRef(orig, k).run(maxsteps=100_000_000).decode('latin1')
            rl = SeedRef(lite, k).run(maxsteps=100_000_000).decode('latin1')
            if name in SKIP_FIRST_LINE:
                o, ro, rl = (x.split('\r\n', 1)[1] for x in (o, ro, rl))
            same = o == ro and rl == ro
            bad += not same
            print(f'{name} ({len(orig)} -> {len(lite)} bytes): keys {k[:14]!r}: '
                  f'{len(o)} bytes out, ' + ('the same' if same else
                                             'DIFFERENT' + ' on Lite' * (o != ro) + ' on ref.py' * (rl != ro)))
    print(f'{len(names)} rewrites; bad: {bad}')
    return bad


if __name__ == '__main__':
    if '--run' in sys.argv:
        sys.exit(1 if confirm() else 0)
    table([(name, len(t), scan(t), classify(scan(t))) for name, t in programs()])
