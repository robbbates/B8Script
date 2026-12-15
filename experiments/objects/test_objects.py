"""Tests and measures for the Objects experiment, experiments/objects/, on ref.py.

usage: python3 test_objects.py             the tests
       python3 test_objects.py --measure   the tests, then the figures README.md gives

FORMP (the dialog written plainly) and FORM (written with the Objects kit) get
the same scripted keys, as their .TXT and their .B8S, on a checked build. All
four must print exactly the same, end without an error, and show what each
session expects. Each .B8S must be its .TXT stripped.

The kit's variants (KITS below, which README.md shows word for word) each run a
small program that shows what they do, nested sends and borrowing included.

--measure prints the sizes, the characters run per session, the peak stack
depths (as stackdepth.py measures them) and the characters each send costs.
"""
import os, sys
here = os.path.dirname(os.path.abspath(__file__))
TESTING = os.path.normpath(os.path.join(here, '..', '..', 'B8Script-interpreters', 'testing'))
sys.path.insert(0, TESTING)
from ref import Ref
from b8strip import strip

BUDGET = 5_000_000


PROGRAMS = os.path.normpath(os.path.join(here, '..', '..', 'programs'))


def load(name):
    """FORMP lives here; FORM, the object version, in programs/."""
    return open(os.path.join(PROGRAMS if name.startswith('FORM.') else here, name), 'rb').read()


def run(prog, keys=b'', checked=True):
    """( output, error, characters run, peak data depth, peak return depth )"""
    r = Ref(prog, keys, checked=checked)
    peak = [0, 0]
    step = r.step

    def counted():
        step()
        peak[0] = max(peak[0], len(r.ds))
        peak[1] = max(peak[1], len(r.rs))
    r.step = counted
    out = r.run(BUDGET)
    return out, r.error, BUDGET - r.left, peak[0], peak[1]


# The sessions: keys, and texts the output must hold. Tab is \t, Esc \x1b,
# Backspace \x08 and DEL \x7f
SCREEN = [b'Game settings', b'Name   [..........]', b'Level  < 3 >', b'Colour < Green >', b'[x] Sound',
          b'[ ] Hints', b'Volume [#####...]', b'[ OK ]', b'[ Cancel ]', b'\x1b[4;3H>']
SESSIONS = [
    ('every widget, then OK', b'Robb\tllllllllllljj\t \t \t \tlllllll\t\r',
     SCREEN + [b'Name   [Robb......]', b'Level  < 9 >', b'Colour < Blue  >', b'[ ] Sound', b'[x] Hints',
               b'Volume [########]',
               b'Name   Robb\r\nLevel  7\r\nColour Blue \r\nSound  off\r\nHints  on \r\nVolume 8\r\n']),
    ('Esc cancels', b'\x1b', SCREEN + [b'\x1b[H\x1b[JCancelled.\r\n']),
    ('the Cancel button', b'\t\t\t\t\t\t\t\r', [b'\x1b[11;11H>', b'\x1b[H\x1b[JCancelled.\r\n']),
    ('a full name, Backspace and DEL', b'abcdefghijkl\x08\x7f\t\t\t\t\tj j\t ',
     [b'Name   [abcdefghij]', b'Name   [abcdefgh..]', b'Name   abcdefgh\r\nLevel  3\r\nColour Green\r\n'
      b'Sound  on \r\nHints  off\r\nVolume 4\r\n']),
    ('limits and stepping round', b'Al\tj\tj \tl\t \t\t ',
     [b'Colour < Red   >', b'Name   Al\r\nLevel  2\r\nColour Green\r\nSound  on \r\nHints  on \r\nVolume 5\r\n']),
    ('lowest, highest, round to the lowest', b'\tjjjj \t\t\t\t llll \t\r',
     [b'Volume [........]', b'Name   \r\nLevel  2\r\nColour Green\r\nSound  on \r\nHints  off\r\nVolume 0\r\n']),
    ('keys a widget ignores', b'\x01\t?\t?\t?\t?\t?\t\x08\r',
     [b'Name   \r\nLevel  3\r\nColour Green\r\nSound  on \r\nHints  off\r\nVolume 5\r\n']),
]

# The kit's variants. README.md shows each word for word
TABLES = '[F:2*_%:2*{%}+%1({2-:{!}}1-:);]'
LOCALS = '[V}%:@{{[ }}%!]{{]'
KITS = {
    'send': '[G%:s!@%:++@{]',
    'safe send': '[GsV%:s!@%:++@{]',
    'chain send': '[G%:s!@%:+2+%1({:}%{:}%+@:(%;%;0 0)(;@1 0)){]',
    'property': '[P:+s@+]',
    'stack send': '[G:+{:@}+@{]',
}
# The number's key method written both ways, as README.md shows them
SAMPLES = {
    'self key': r'''[ :43=( ; 4P@6P@<( 1 4P^; 0) 0)(
  :45-\ ; 4P@5P@>( 1~4P^; 0) 0)(
  :32-\ ; 1 4P^ 6P@>( 5P@4P! 0) 0)(
       ; 0)]''',
    'stack key': r'''[ %:43=( ; :8+@{:12+@}%<( :8+1%^; 0) 0)(
  :45-\ ; :8+@{:10+@}%>( :8+1~%^; 0) 0)(
  :32-\ ; :8+1%^{:12+@}<( :10+@{:}%8+! 0) 0)(
       ; 0);]''',
}
# ( program, what it prints )
KIT_TESTS = [
    ('send: s is the object, P its properties, and a nested send leaves s on the inner object',
     TABLES + KITS['send'] + KITS['property'] +
     '[ 1P@# 2P@:(0G0)(;0) 1P@#]1F a! a@ 7 0 3F c! a@ 5 c@ 3F p! p@0G', b'5777'),
    ('safe send: s is put back when the method returns, however deep',
     TABLES + LOCALS + KITS['safe send'] + KITS['property'] +
     '[ 1P@# 2P@:(0G0)(;0) 1P@#]1F a! a@ 7 0 3F c! a@ 5 c@ 3F p! p@0G', b'5775'),
    ('chain send: a 0 in a kind asks the kind in its cell 0',
     TABLES + KITS['chain send'] + KITS['property'] +
     '0[ 1P@#][ 2P@#]3F a! a@ 0 [ "-"$1P@#]3F b! b@ 4 5 3F o! o@0G o@1G a@ 4 5 3F o! o@0G o@1G', b'4-445'),
    ('borrowing by copy: a kind built from another kind\'s methods',
     TABLES + KITS['send'] + KITS['property'] +
     '[ 1P@#][ 2P@#]2F a! [ "-"$1P@#]a@2+@2F b! b@ 4 5 3F o! o@0G o@1G', b'-45'),
    ('the number\'s key method with the object on the stack: 3, + + + (to 4), Space (round to 1), - - - -',
     TABLES + KITS['stack send'] + '[ ]' + SAMPLES['stack key'] +
     '2F a! a@0 0 0 3 1 4 0 8F o! 43o@1G 43o@1G 43o@1G o@8+@# 32o@1G o@8+@# 45o@1G 45o@1G 45o@1G 45o@1G o@8+@#',
     b'411'),
    ('the same method with the object in s, as FORM has it',
     TABLES + KITS['send'] + KITS['property'] + '[ ]' + SAMPLES['self key'] +
     '2F a! a@0 0 0 3 1 4 0 8F o! 43o@1G 43o@1G 43o@1G o@8+@# 32o@1G o@8+@# 45o@1G 45o@1G 45o@1G 45o@1G o@8+@#',
     b'411'),
    ('stack send: the method finds its object on the stack',
     TABLES + KITS['stack send'] + '[ :2+@#;][ 4+@#]2F a! a@ 4 5 3F o! o@0G o@1G', b'45'),
]


def check():
    fails = 0
    progs = {}
    for n in ('FORMP', 'FORM'):
        t, b = load(n + '.TXT'), load(n + '.B8S')
        if strip(t) != b:
            print(f'FAIL {n}.B8S is not {n}.TXT stripped')
            fails += 1
        progs[n + '.TXT'], progs[n + '.B8S'] = t, b
    for title, keys, want in SESSIONS:
        outs = {}
        for n, p in progs.items():
            out, err, *_ = run(p, keys)
            outs[n] = out
            if err:
                print(f'FAIL {title}: {n} stopped with {err}')
                fails += 1
        first = outs['FORMP.B8S']
        for n, out in outs.items():
            if out != first:
                print(f'FAIL {title}: {n} prints something else than FORMP.B8S')
                fails += 1
        for w in want:
            if w not in first:
                print(f'FAIL {title}: no {w!r}')
                fails += 1
    for title, prog, want in KIT_TESTS:
        out, err, *_ = run(prog.encode())
        if out != want or err:
            print(f'FAIL {title}: {out!r} {err}')
            fails += 1
    readme = load('README.md') if os.path.exists(os.path.join(here, 'README.md')) else b''
    for k, code in list(KITS.items()) + list(SAMPLES.items()):
        if code.encode() not in readme:
            print(f'FAIL README.md does not show the {k} word: {code}')
            fails += 1
    print(f'{len(SESSIONS)} sessions on 4 programs, {len(KIT_TESTS)} kit programs:',
          'all pass' if not fails else f'{fails} failures')
    return fails


def per(body, setup, n=100):
    """Characters one pass of body runs, less the loop's own."""
    def cost(code):
        a = run((setup + f'{n} 1( {{ {code} }} 1-:);').encode())
        b = run((setup + f'{2 * n} 1( {{ {code} }} 1-:);').encode())
        assert not a[1] and not b[1], (code, a[1], b[1])
        return (b[2] - a[2]) / n
    return cost(body) - cost('')


def measure():
    print()
    print('| Program | Bytes | Characters run, all sessions | Data stack | Return stack |')
    print('|---|---|---|---|---|')
    for n in ('FORMP', 'FORM'):
        p = load(n + '.B8S')
        total = dp = rp = 0
        for _, keys, _ in SESSIONS:
            _, _, steps, d, r = run(p, keys)
            total += steps
            dp, rp = max(dp, d), max(rp, r)
        print(f'| {n}.B8S | {len(p):,} | {total:,} | {dp} | {rp} |')

    print()
    print('Characters run by one dispatch, counted from the call to the first character of the method or case')
    empty = per('E', '[E]')
    s = TABLES + KITS['property'] + '[E]'
    print(f'- a word call and its return: {empty:g}')
    ladder = r'[K:0=(;0)(:1-\;0)(:2-\;0)(:3-\;0)(:4-\;0)(;0)]'
    for k in range(6):
        print(f'- plain case ladder, case {k + 1} of 6: {per(f"{k}K", ladder) - empty:g}')
    print(f'- send: {per("o@0G", TABLES + KITS["send"] + "[ ]1F a! a@ 0 0 0 4F o!"):g}')
    print(f'- safe send: {per("o@0G", TABLES + LOCALS + KITS["safe send"] + "[ ]1F a! a@ 0 0 0 4F o!"):g}')
    ch = TABLES + KITS['chain send'] + '0[ ]2F a! a@ 0 2F b! b@ 0 2F c!'
    for k, kind in enumerate('abc'):
        print(f'- chain send, method found {k} kinds up: '
              f'{per("o@0G", ch + f"{kind}@ 0 0 0 4F o!"):g}')
    print(f'- stack send: {per("o@0G", TABLES + KITS["stack send"] + "[ ;]1F a! a@ 0 0 0 4F o!"):g}')
    print(f'- a property read, 4P@: {per("4P@;", TABLES + KITS["property"] + "0s!"):g};'
          f' written out, s@8+@: {per("s@8+@;", "0s!"):g}')

    print()
    print('Sizes of the kit words, in bytes')
    for k, code in KITS.items():
        print(f'- {k}: {len(code)}')
    for k, code in SAMPLES.items():
        print(f'- the number\'s key method, {k}: {len(strip(code.encode()))} stripped')


if __name__ == '__main__':
    f = check()
    if '--measure' in sys.argv:
        measure()
    sys.exit(1 if f else 0)
