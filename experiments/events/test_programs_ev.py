"""The events trial's program rewrites (experiments/events/programs/), on ref_events.py.

    python3 test_programs_ev.py [-v] [tinybas tetris life master idol]

Each rewrite is run beside the original (the original on ref.py, as the repository's own
tests run it) with the same keys, or with keys changed only where the rewrite reads them
differently, and the outputs are compared. Then the new behaviour is checked:

  TINYBAS  every session of test_tinybas.py. Sessions without Ctrl-B give the original's
           output exactly. In sessions with Ctrl-B, Ctrl-C takes its place; the output must
           be the original's, except the line a BREAK names and a number printed right after
           it, which say how far the loop got and so depend on when the key is seen. Then: Ctrl-C at the
           prompt does nothing; two quick presses end Tiny BASIC.
  TETRIS   test_games.py's games; the cursor comes back (/|) when the game ends with q, and
           also when it is stopped by Ctrl-C.
  LIFE     generations run while 0? waits: each typed NUL is one wait with no key.
  MASTER   test_games.py's games. K's loop added one to r per look, and a NUL is a look
           with no key; with idle, a NUL is a wait with no key. So the original with keys
           k1 k2 ... and the rewrite with NUL k1 NUL k2 ... draw the same codes.
  IDOL     test_games.py's games give the same output; then Ctrl-C in a game shows the save
           code and asks; n carries on, y ends.
"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
T = os.path.join(ROOT, 'B8Script-interpreters', 'testing')
sys.path.insert(0, HERE)
sys.path.insert(0, T)
from ref_events import RefEv
from ref import NeedKey
from b8strip import strip
import test_games, test_tinybas

VERBOSE = '-v' in sys.argv
PROGS = os.path.join(HERE, 'programs')
fails = 0


def fail(msg):
    global fails
    fails += 1
    print('  FAIL ' + msg)


def load(name, orig_dir):
    new = open(os.path.join(PROGS, name + '.B8S'), 'rb').read()
    if strip(open(os.path.join(PROGS, name + '.TXT'), 'rb').read()) != new:
        fail(f'{name}.B8S is not {name}.TXT stripped')
    old = open(os.path.join(ROOT, orig_dir, name + '.B8S'), 'rb').read()
    return old, new


def first_diff(a, b):
    return next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))


def same(what, got, exp):
    if got != exp:
        d = first_diff(got, exp)
        fail(f'{what} at byte {d}:\n    got {got[max(0, d - 60):d + 40]!r}\n    exp {exp[max(0, d - 60):d + 40]!r}')
        return False
    return True


def ev(prog, keys, checked=False, steps=200_000_000, **kw):
    r = RefEv(prog, keys, checked=checked, **kw)
    out = r.run(steps)
    if r.left <= 0:
        fail('ran out of steps')
    return out, r


# ---- Tiny BASIC -------------------------------------------------------------
class TinyEv(RefEv):
    """A Ctrl-C (3) next in the typed keys is pressed while the program runs: a person presses
    it some time after typing RUN, so the 300th look at the keyboard after the keys before it
    are used sees it (at a prompt, the line read takes it at once, as a typed key)."""
    WAIT = 300

    def look(self):
        k = super().look()
        if not k and self.inp and self.inp[0] == 3:
            self.waited = getattr(self, 'waited', 0) + 1
            if self.waited >= self.WAIT:
                self.waited = 0
                k = self.inp.pop(0)
        return k


def tiny_ev(prog, keys, top, checked=False):
    LET, LB, LIMIT = test_tinybas.LET, test_tinybas.LB, test_tinybas.LIMIT
    probe = TinyEv(prog, b'', prog_at=0x2000, let=LET, linebuf=LB, heaplim=LIMIT)
    probe.run(test_tinybas.STEPS)
    at = 0x2000 + top - probe.r(probe.heapcell)
    r = TinyEv(prog, keys, prog_at=at, let=LET, linebuf=LB, heaplim=LIMIT, checked=checked)
    out = r.run(test_tinybas.STEPS)
    return out, r


def after_break(out):
    """The output with what depends on when the key was seen hidden: the line a BREAK
    names, and a number printed just after it."""
    out = re.sub(rb'BREAK IN \d+', b'BREAK IN #', out)
    return re.sub(rb'(BREAK[^\r]*\r\n>[^\r]*\r\n) *-?\d+', rb'\1#', out)


def tinybas():
    old, new = load('TINYBAS', 'programs')
    print(f'TINYBAS: {len(old)} -> {len(new)} bytes')
    n = 0
    for name, keys in test_tinybas.SESSIONS:
        top = test_tinybas.TOPS.get(name, test_tinybas.TOP)
        exp, err = test_tinybas.run(old, keys, top=top)
        brk = b'\x02' in keys
        for checked in (False, True):
            got, r = tiny_ev(new, keys.replace(b'\x02', b'\x03'), top, checked)
            if r.error:
                fail(f'TINYBAS {name}: error {r.error}')
            elif brk:
                if got.count(b'BREAK') != exp.count(b'BREAK'):
                    fail(f'TINYBAS {name}: {got.count(b"BREAK")} BREAKs, expected {exp.count(b"BREAK")}')
                else:
                    same(f'TINYBAS {name}', after_break(got), after_break(exp))
                if VERBOSE and got != exp and not checked:
                    print(f'    {name}: differs from Ctrl-B only after a BREAK, as allowed')
            else:
                same(f'TINYBAS {name}{" checked" if checked else ""}', got, exp)
        n += 1
    # Ctrl-C at the prompt: the line read starts again, nothing else happens
    got, r = tiny_ev(new, b'\x03PRINT 5\rBYE\r', test_tinybas.TOP)
    if b'\r\n5\r\n' not in got or r.error:
        fail(f'TINYBAS Ctrl-C at the prompt: {got[-60:]!r}')
    # Two quick presses during a run end Tiny BASIC: nothing after them is read
    got, r = tiny_ev(new, b'10 GOTO 10\rRUN\r\x03\x03PRINT 5\r', test_tinybas.TOP)
    if b'5' in got.split(b'RUN')[-1] or r.inp != bytearray(b'PRINT 5\r') and list(r.inp) != list(b'PRINT 5\r'):
        fail(f'TINYBAS two Ctrl-Cs: {got[-60:]!r}, left {bytes(r.inp)!r}')
    # One press stops the loop; the prompt comes back and works
    got, r = tiny_ev(new, b'10 GOTO 10\rRUN\r\x03PRINT 5\rBYE\r', test_tinybas.TOP)
    if b'BREAK' not in got or not got.rstrip().endswith(b'5\r\n>BYE') and b'\r\n5\r\n' not in got:
        fail(f'TINYBAS one Ctrl-C: {got[-80:]!r}')
    print(f'  {n} sessions as the original (BREAK by Ctrl-C), Ctrl-C at the prompt, twice to leave')


# ---- the games --------------------------------------------------------------
def play(prog, keys):
    r = test_games.Play(prog, keys)
    return r.run(200_000_000)


def games_of(name):
    return [(what, keys, texts) for g, what, keys, texts in test_games.TESTS if g == name]


def tetris():
    old, new = load('TETRIS', 'games')
    print(f'TETRIS: {len(old)} -> {len(new)} bytes')
    for what, keys, texts in games_of('TETRIS'):
        same(f'TETRIS {what}', ev(new, keys)[0], play(old, keys))
    # stopped by Ctrl-C in the middle of a game: the cursor still comes back
    out, r = ev(new, b'x', timed=[(400, 3)])
    if not out.endswith(b'\x1b[?25h') or b'GAME OVER' in out:
        fail(f'TETRIS Ctrl-C: the cursor is not shown at the end: {out[-30:]!r}')
    print('  games as the original; Ctrl-C shows the cursor again')


def life():
    old, new = load('LIFE', 'games')
    print(f'LIFE: {len(old)} -> {len(new)} bytes')
    # the original runs one generation, then looks; the rewrite looks, then runs one.
    # So the original's n NULs and a key run n + 1 generations, the rewrite's n.
    for n in (0, 1, 10, 250):
        same(f'LIFE {n} waits', ev(new, b'\0' * (n + 1) + b'x')[0], play(old, b'\0' * n + b'x'))
    print('  generations run while 0? waits, as the original\'s loop ran them')


def master():
    old, new = load('MASTER', 'games')
    print(f'MASTER: {len(old)} -> {len(new)} bytes')
    for what, keys, texts in games_of('MASTER'):
        out = ev(new, b''.join(b'\0' + bytes([k]) for k in keys))[0]
        same(f'MASTER {what}', out, play(old, keys))
        for t in texts:
            if t not in out:
                fail(f'MASTER {what}: {t!r} not printed')
    # a slower player gets another code
    code = lambda k: re.findall(rb'The code was (\d{4})', ev(new, b'\0' * k + b'x' + b'1111' * 10 + b'n')[0])
    if code(5) == code(6) or not code(5):
        fail('MASTER: the wait does not change the code')
    print('  the same codes with idle as with K\'s loop')


def idol():
    old, new = load('IDOL', 'games')
    print(f'IDOL: {len(old)} -> {len(new)} bytes')
    for what, keys, texts in games_of('IDOL'):
        same(f'IDOL {what}', ev(new, keys)[0], play(old, keys))
    # Ctrl-C in a game, then n: the save code, the question, and the game goes on
    keys = b'nmsssb\rcss\r'
    out_v = ev(new, keys + b'v')[0]
    out, r = ev(new, keys + b'\x03n' + b'v')
    code = re.findall(rb'Save code: ([A-Za-z0-9_-]{48})', out_v)
    got = re.findall(rb'Save code: ([A-Za-z0-9_-]{48})', out)
    if not code or got[:1] != code[:1] or b'Quit? (y/n) ' not in out or r.error:
        fail(f'IDOL Ctrl-C, n: codes {got} (v gives {code})')
    if b'Save code' not in out.split(b'Quit? (y/n) ')[-1]:
        fail('IDOL Ctrl-C, n: the game did not go on (v after it shows no code)')
    if b'Save code' in ev(new, keys + b'\x03n')[0].split(b'Quit? (y/n) ')[-1]:
        fail('IDOL Ctrl-C, n: a code shows after the question without v')
    # Ctrl-C at the title stops at once; Ctrl-C then y in a game ends it
    out, r = ev(new, b'\x03n')
    if b'Save code' in out or list(r.inp) != [ord('n')]:
        fail(f'IDOL Ctrl-C at the title: left {bytes(r.inp)!r}')
    out, r = ev(new, keys + b'\x03ysss')
    if b'Quit? (y/n) ' not in out or len(r.inp) != 3:
        fail(f'IDOL Ctrl-C, y: left {bytes(r.inp)!r}')
    print('  games as the original; Ctrl-C shows the save code, n goes on, y ends')


ONLY = [a for a in sys.argv[1:] if not a.startswith('-')]
for f in (tinybas, tetris, life, master, idol):
    if not ONLY or f.__name__ in ONLY:
        f()
        sys.stdout.flush()
print('PASS' if not fails else f'{fails} FAILED')
sys.exit(1 if fails else 0)
