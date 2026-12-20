"""What B8S Lite lacks, program by program: python3 corpus.py [--run]

Reads every .B8S in games/ and programs/ and counts the commands and forms
that B8Script has and B8S Lite does not, the way the interpreter reads the
text (strings, comments included, are stepped over whole, and only their
escapes are counted). It sorts each program into:

  as is   none of them: it should run on Lite unchanged;
  easy    only forms with a direct, local emulation in Lite;
  hard    a form with none: / , a timed or line key read, a console escape,
          an event, _ (the heap), a hex load.

Prints Markdown tables (CORPUS.md holds them, with notes on the hard ones).
--run runs each program found as is, and each easy one rewritten (REWRITES),
on Lite, and the original on ref.py with the same keys: the outputs must be
the same.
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
    ('/', '`/`', 'hard'),               # divide
    ('n?', '`n?` n>1', 'hard'),         # a timed key
    ('?', '`?` count not a literal', 'hard'),
    ('n~?', '`n~?`', 'hard'),           # a line read: needs a buffer
    ('esc', '`` /{ /} /\\| /` /~ ``', 'hard'),
    ('_', '`_`', 'hard'),
    ('ev', 'events `[0`-`[3`', 'hard'),
    ('hex', 'hex load', 'hard'),
    ('other', 'other', 'hard'),         # a byte Lite does not take outside strings
]
LITE = set(b'0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'
           b'[]+-*<=>&:;%{}@!,.()"$#\'?`')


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
            elif int(t[k:j]) > 1:
                n['n?'] += 1
        elif c == 0x5B and i < len(t) and 0x30 <= t[i] <= 0x33:
            n['ev'] += 1
        elif c == 0x60 and i < len(t) and t[i] in HEX:
            n['hex'] += 1
        elif chr(c) in '~|^\\/_':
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


# --run: each program found "as is", and each easy one rewritten here, runs
# on Lite; the original runs on ref.py with the same keys (given as tests.py
# gives them); the outputs must be the same.
REWRITES = {
    'games/tweet140/LANDER.B8S': [('"/;h/h v/v f/f ?"$', '"/M/Jh"$h@#" v"$v@#" f"$f@#" ?"$'),
                                  ('" v/v"$', '" v"$v@#')],
}
KEYS = {
    'games/tweet140/LANDER.B8S': [b'0' * 28, b'9' * 23, b'3456789' * 4 + b'0' * 20],
}


def confirm(rows):
    from run import run, LiteRef
    bad = 0
    for name, _, _, cl in rows:
        if cl == 'hard' or cl == 'easy' and name not in REWRITES:
            continue
        orig = open(os.path.join(ROOT, name), 'rb').read().decode('latin1')
        text = orig
        for old, new in REWRITES.get(name, ()):
            text = text.replace(old, new)
        if classify(scan(text.encode('latin1'))) != 'as is':
            print(f'{name}: the rewrite still has forms Lite lacks')
            bad += 1
            continue
        for keys in KEYS.get(name, [b'']):
            o, how, _, _ = run(text, keys, limit=1_000_000_000)
            ro = LiteRef(orig.encode('latin1'), keys).run().decode('latin1')
            same = o == ro
            bad += not same
            print(f'{name} ({cl}, {len(text)} bytes on Lite): keys {keys[:12]!r}: '
                  f'{len(o)} bytes out, ' + ('the same' if same else 'DIFFERENT'))
    print('bad:', bad)
    return bad


if __name__ == '__main__':
    rows = [(name, len(t), scan(t), None) for name, t in programs()]
    rows = [(a, b, n, classify(n)) for a, b, n, _ in rows]
    if '--run' in sys.argv:
        sys.exit(1 if confirm(rows) else 0)
    else:
        table(rows)
