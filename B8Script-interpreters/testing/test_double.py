"""Tests for the Double kit in docs/idioms.md, on ref.py only.

usage: test_double.py [--measure]

Takes the kit's words from the "Double kit" section of docs/idioms.md (its
first text block, and the fast T in the second), runs each word on a checked
ref.py over edge and random values, and compares every answer with Python's
own integers. With --measure it prints each word's size, its dispatches per
call (an average over random arguments), the `*` and `/` it runs, and the
deepest it takes the two stacks."""
import os, re, sys, random
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import ref
from ref import Ref

IDIOMS = os.path.normpath(os.path.join(here, '..', '..', 'docs', 'idioms.md'))
M32 = 1 << 32


def s16(x):
    x &= 0xFFFF
    return x - 65536 if x >= 32768 else x


def s32(x):
    x %= M32
    return x - M32 if x >= 1 << 31 else x


def cells(v):
    """The double v as ( l h ), each cell signed."""
    v %= M32
    return s16(v), s16(v >> 16)


def lit(x):
    """x as B8Script source: a literal, negated with ~ when below 0."""
    return f'{-x}~' if x < 0 else str(x)


def tdiv(a, b):
    """a / b truncated toward zero, and its remainder, as B8Script's / gives them."""
    q = abs(a) // abs(b)
    q = q if (a < 0) == (b < 0) else -q
    return q, a - q * b


def kit():
    """The kit's words by letter, and the fast T: from docs/idioms.md."""
    b = blocks()
    words = {}
    for line in b[0].splitlines():
        if line.startswith('['):
            words[line[1]] = line
    fast = [l for l in b[1].splitlines() if l.startswith('[T')][0]
    return words, fast


def blocks():
    """The section's two text blocks, whole, comments and all."""
    text = open(IDIOMS, encoding='utf-8').read()
    sec = text.split('\n### Double kit\n', 1)[1].split('\n### ', 1)[0]
    return re.findall(r'```text\n(.*?)```', sec, re.S)


def run(defs, body, checked=True, steps=400_000_000):
    """Run the definitions, then body, with room for a long program."""
    r = Ref((defs + '\n' + body).encode(), checked=checked,
            prog_at=0x1000, let=0x0800, linebuf=0x0900, heaplim=0xF000)
    out = r.run(maxsteps=steps)
    return out.decode('latin-1'), r


EDGE16 = [0, 1, -1, 2, -2, 3, 10, -10, 255, 256, -255, -256, 257, 1000, -1000,
          16383, 16384, -16384, 32766, 32767, -32767, -32768]
EDGE32 = sorted({s32(v) for v in
                 [0, 1, -1, 2, -2, 10, 255, 256, 32767, 32768, -32768, -32769, 65535, 65536,
                  -65535, -65536, 65537, 98303, 98304, 1 << 24, (1 << 24) - 1, 2**31 - 1, -2**31,
                  -2**31 + 1, 2**31 - 65536, 2**31 - 32768, 1234567890, -1234567890, 999999999,
                  1000000000, -1000000000, 0x7FFF8000, 0x80007FFF, 0xFFFF8000, 0x00018000]})


def r16(rnd):
    return rnd.randrange(-32768, 32768)


def r32(rnd):
    return s32(rnd.randrange(M32))


def cases(rnd):
    """For each test, (name, the words it needs, [(code, expected output)])."""
    out = []
    pr = "#32'"

    # P: every pair of edge doubles (carries at every edge), and random ones.
    c = []
    pairs = [(a, b) for a in EDGE32 for b in EDGE32[::2]]
    pairs += [(r32(rnd), r32(rnd)) for _ in range(200)]
    for a, b in pairs:
        al, ah = cells(a)
        bl, bh = cells(b)
        sl, sh = cells(a + b)
        c.append((f'{lit(al)} {lit(ah)} {lit(bl)} {lit(bh)}P{pr}{pr}', f'{sh} {sl} '))
    out.append(('P add', 'P', c))

    # C, and CP: negate, subtract.
    c = []
    for a in EDGE32 + [r32(rnd) for _ in range(200)]:
        l, h = cells(a)
        nl, nh = cells(-a)
        c.append((f'{lit(l)} {lit(h)}C{pr}{pr}', f'{nh} {nl} '))
    out.append(('C negate', 'C', c))
    c = []
    pairs = [(a, b) for a in EDGE32[::2] for b in EDGE32]
    pairs += [(r32(rnd), r32(rnd)) for _ in range(200)]
    for a, b in pairs:
        al, ah = cells(a)
        bl, bh = cells(b)
        dl, dh = cells(a - b)
        c.append((f'{lit(al)} {lit(ah)} {lit(bl)} {lit(bh)}CP{pr}{pr}', f'{dh} {dl} '))
    out.append(('CP subtract', 'PC', c))

    # T, the short and the fast: every pair of edge cells, and random ones.
    def mult():
        c = []
        pairs = [(a, b) for a in EDGE16 for b in EDGE16]
        pairs += [(r16(rnd), r16(rnd)) for _ in range(300)]
        for a, b in pairs:
            l, h = cells(a * b)
            c.append((f'{lit(a)} {lit(b)}T{pr}{pr}', f'{h} {l} '))
        return c
    out.append(('T multiply', 'PCT', mult()))
    out.append(('T multiply, fast', 'fast', mult()))

    # Q: divide by 1 and -1, the largest quotients, every edge divisor, random ones.
    c = []
    trials = []
    for d in EDGE16:
        if d == 0:
            continue
        for q in (32767, -32768, 0, 1, -1, rnd.randrange(-32768, 32768)):
            for r in {0, abs(d) - 1, rnd.randrange(abs(d))}:
                n = q * d + (r if q * d >= 0 else -r)
                trials.append((n, d))
    for _ in range(300):
        d = r16(rnd) or 7
        n = r32(rnd)
        if not -32768 <= tdiv(n, d)[0] <= 32767:
            n = r16(rnd) * d + rnd.randrange(-abs(d) + 1, abs(d))
        trials.append((n, d))
    for n, d in trials:
        q, r = tdiv(n, d)
        if not -32768 <= q <= 32767:
            continue
        l, h = cells(n)
        c.append((f'{lit(l)} {lit(h)} {lit(d)}Q{pr}{pr}', f'{r} {q} '))
    out.append(('Q divide', 'CQ', c))

    # W: the edge doubles, every power of ten and its neighbours, random ones.
    c = []
    vals = EDGE32 + [r32(rnd) for _ in range(200)]
    for k in range(10):
        vals += [10**k - 1, 10**k, -(10**k), -(10**k) + 1]
    for v in vals:
        l, h = cells(v)
        c.append((f'{lit(l)} {lit(h)}W32\'', f'{v} '))
    out.append(('W print', 'CW', c))

    # F: a*b/c where a*b overflows a cell and the answer doesn't.
    c = []
    while len(c) < 400:
        a = rnd.choice(EDGE16 + [r16(rnd)])
        b = rnd.choice(EDGE16 + [r16(rnd)])
        d = rnd.choice(EDGE16 + [r16(rnd)])
        if d == 0:
            continue
        q = tdiv(a * b, d)[0]
        if -32768 <= q <= 32767:
            c.append((f'{lit(a)} {lit(b)} {lit(d)}F{pr}', f'{q} '))
    out.append(('F scaled multiply', 'PCTQF', c))

    # The jobs with no word, and the doc's examples.
    c = []
    for n in EDGE16 + [r16(rnd) for _ in range(50)]:
        c.append((f'{lit(n)}:0<W32\'', f'{n} '))
        c.append((f'{lit(n)} 0W32\'', f'{n & 0xFFFF} '))
        c.append((f'{lit(n)}:0<;{pr}', f'{n} '))
    for a, b in [(r32(rnd), r32(rnd)) for _ in range(100)] + [(5, 5), (-2**31, -2**31), (0, 1), (1, 0)]:
        al, ah = cells(a)
        bl, bh = cells(b)
        c.append((f'{lit(al)} {lit(ah)} {lit(bl)} {lit(bh)}CP|0={pr}', f'{-1 if a == b else 0} '))
        if -2**31 <= a - b < 2**31:
            c.append((f'{lit(al)} {lit(ah)} {lit(bl)} {lit(bh)}CP%;0<{pr}', f'{-1 if a < b else 0} '))
    c.append(("32760s! 0t! 3 1( s@ t@ 10 0P t!s! 1-:); s@t@W32'", '32790 '))
    out.append(('Jobs with no word', 'PCW', c))
    return out


def defs_for(need, words, fast):
    if need == 'fast':
        return fast
    return '\n'.join(words[k] for k in need)


def test():
    words, fast = kit()
    rnd = random.Random(1979)
    bad = 0
    for i, block in enumerate(blocks()):   # each block, pasted as it is, runs clean and prints nothing
        out, r = run(block, '')
        if out or r.error is not None:
            print(f'  FAIL text block {i + 1}: {out!r} (error {r.error})')
            bad += 1
    for name, need, cs in cases(rnd):
        defs = defs_for(need, words, fast)
        fails = 0
        for i in range(0, len(cs), 200):
            part = cs[i:i + 200]
            out, r = run(defs, '\n'.join(code for code, _ in part))
            want = ''.join(e for _, e in part)
            if out == want and r.error is None:
                continue
            for code, e in part:          # find the failing cases one by one
                o, rr = run(defs, code)
                if o != e or rr.error is not None:
                    fails += 1
                    if fails <= 3:
                        print(f'  FAIL {name}: {code} gave {o!r} (error {rr.error}), want {e!r}')
        print(f'{name}: {len(cs)} cases, {"pass" if not fails else f"{fails} FAIL"}')
        bad += fails
    print('all pass' if not bad else f'{bad} failures')
    return bad == 0


def measure():
    """Size, dispatches per call, * and / per call, and stack peaks."""
    words, fast = kit()
    peak = [0, 0]
    count = {}
    _step = ref.Ref.step

    def step(self):
        c = self.m[self.ip] if 0 <= self.ip < len(self.m) else 0
        count[c] = count.get(c, 0) + 1
        _step(self)
        peak[0] = max(peak[0], len(self.ds))
        peak[1] = max(peak[1], len(self.rs))
    ref.Ref.step = step
    rnd = random.Random(7)

    def two():
        return f'{lit(r16(rnd))} {lit(r16(rnd))}'

    def four():
        return f'{two()} {two()}'
    rows = [('P', 'P', 'P', four, 2), ('C', 'C', 'C', two, 2), ('CP', 'PC', 'CP', four, 2),
            ('T', 'PCT', 'T', two, 2), ('T fast', 'fast', 'T', two, 2),
            ('Q', 'CQ', 'Q', lambda: f'{lit(r16(rnd))} {lit(rnd.randrange(-2000, 2000))} 20000', 2),
            ('W', 'CW', 'W', two, 0), ('F', 'PCTQF', 'F', lambda: f'{two()} 32767', 1)]
    print('| Word | Size | Dispatches | `*` | `/` | Data stack | Return stack |')
    print('| --- | --- | --- | --- | --- | --- | --- |')
    for name, need, call, args, results in rows:
        defs = defs_for(need, words, fast)
        size = len(words[call][2:-1]) if len(call) == 1 and need != 'fast' else (
            len(fast[2:-1]) if need == 'fast' else '')
        n = 40
        tot = [0, 0, 0]
        pk = [0, 0]
        for _ in range(n):
            a = args()
            k = len(a.split())
            res = []
            for body in (a + ' ' + call + ';' * results, a + ' ' + ';' * k):
                count.clear()
                peak[:] = [0, 0]
                _, r = run(defs, body, checked=False)
                res.append((r.left, count.get(ord('*'), 0), count.get(ord('/'), 0), peak[:]))
            (l1, m1, d1, p1), (l0, m0, d0, _) = res
            tot = [tot[0] + l0 - l1, tot[1] + m1 - m0, tot[2] + d1 - d0]
            pk = [max(pk[0], p1[0] - k), max(pk[1], p1[1])]
        print(f'| {name} | {size} | {tot[0] / n:.0f} | {tot[1] / n:.0f} | {tot[2] / n:.0f} '
              f'| +{pk[0]} | {pk[1]} |')
    ref.Ref.step = _step


if __name__ == '__main__':
    if '--measure' in sys.argv[1:]:
        measure()
    else:
        sys.exit(0 if test() else 1)
