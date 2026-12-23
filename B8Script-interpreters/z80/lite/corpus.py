"""What B8S Lite lacks, program by program: python3 corpus.py [--run or --depth [NAME...]]

Reads every .B8S in games/ and programs/ and counts the commands and forms
that B8Script has and B8S Lite does not, the way the interpreter reads the
text (strings, comments included, are stepped over whole, and only their
escapes are counted). It sorts each program into:

  as is   none of them: it should run on Lite unchanged;
  easy    only forms with a direct emulation in Lite (CORPUS.md lists
          them): \\ _ /; /a-/z and [ and a space;
  hard    a form with none: a console escape, an event, a hex load.

A / whose operands can be below 0 is the one thing it can't see: whether one
can is a matter of what the program does. CORPUS.md says which do.

Prints Markdown tables (CORPUS.md holds them, with notes on the hard ones).

lite/ (top level) holds the programs rewritten for Lite, at the same paths as
their originals. --run checks each, or those named: it must have none of the
forms Lite lacks and print what the original prints on ref.py with the same
keys (keys()), both run on Lite and run on ref.py itself (it must run on
B8Script too). ref.py times n? as Lite does, by looks at the keyboard
(run.py's LiteRef), so a seed taken from a key's timing is the same in all
three. HEXDUMP and LEDIT call the BDOS, which ref.py can't: files() checks
those on Lite and on the CP/M runners.

--depth prints, for each or those named, the peak depths of the two stacks with
those keys, and how much memory the program used above 680h, where its text
starts on Lite (up to the last byte that isn't 0).
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, os.path.join(HERE, '..', '..', 'testing'))
LITEDIR = os.path.join(ROOT, 'lite')
HEX = set(b'0123456789ABCDEFabcdef')

# (key, heading, class): the columns, in order
FORMS = [
    ('\\', '`\\`', 'easy'),             # a ( )( ) around the rest of the block
    ('/;', '`/;`', 'easy'),             # /M/J
    ('/x', '`/a`-`/z`', 'easy'),        # "..."$ x@# "..."$
    ('_', '`_`', 'easy'),               # h@ n h^;  with h past the end of the text
    ('[ ', '`[` and a space', 'easy'),  # [x ... ] x@
    ('esc', '`` /{ /} /\\| /` /~ ``', 'hard'),
    ('ev', 'events `[0`-`[3`', 'hard'),
    ('hex', 'hex load', 'hard'),
    ('other', 'other', 'hard'),         # a byte Lite does not take outside strings
]
LITE = set(b'0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'
           b'[]+-*~<=>&|:;%{}@!^,.()"$#\'?`/')


def scan(t):
    """Counts of the forms Lite lacks in program text t (bytes)."""
    n = {k: 0 for k, _, _ in FORMS}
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
        elif c == 0x5B and i < len(t) and 0x30 <= t[i] <= 0x33:
            n['ev'] += 1
        elif c == 0x5B and i < len(t) and t[i] <= 0x20:
            n['[ '] += 1
        elif c == 0x60 and i < len(t) and t[i] in HEX:
            n['hex'] += 1
        elif chr(c) in '\\_':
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


# --run: the keys each rewrite is checked with: the B8Script test suites' own
# (test_tweets.py, test_programs.py) and a few more.
def seed(rest, after=b'', key=b'k'):
    """Keys for a program that seeds its random numbers with 32767?: key comes
    when `rest` of the looks are left, which is then its seed."""
    return b'\0' * (32767 - rest) + key + after


class Break(bytes):
    """The keys of a rewrite that its own key stops, where Ctrl-C stops the
    original (Lite has no break event). orig is the original's keys, with that
    Ctrl-C, which it gets once its variable var is set (it is running then, not
    waiting for a key); the rewrite gets its key at its next look."""
    orig = var = None


def with_break(keys, stop, var):        # keys has the Ctrl-Cs; stop is the rewrite's key
    k = Break(keys.replace(b'\x03', stop))
    k.orig, k.var = keys, var
    return k


def keys():
    sys.path.insert(0, os.path.join(ROOT, 'B8Script-interpreters', 'testing'))
    from test_programs import HEX_IN, MON_IN, MON30_IN
    from test_games import TESTS, IDOL_SAVES
    from test_tinybas import SESSIONS
    from test_b8scalc import ed, CALC_SHEET, CALC_SAVED
    from test_tweets import TESTS as TWEETS, blackjack, breakout_clear, kingdom, lightr, mash, maze, seeded, simon, WW

    def frames(k, ms):                  # each NUL is a wait of ms with no key
        return k.replace(b'\0', b'\0' * ms)

    def unseed(t, n, ms=1):             # a test_tweets.seeded() run, its seed n
        return seed(n, frames(t.keys[1:], ms))

    def played(game):                   # the keys of test_games.py's tests of a game
        return [k for g, _, k, _ in TESTS if g == game]

    def tweet(game, ms=None):           # test_tweets.py's keys for a game, each NUL a wait of ms
        ks = [k for g, _, k, *_ in TWEETS['tweet280'] if g == game]
        return [frames(k, ms) for k in ks] if ms else ks

    # TINYBAS's sessions, but for those about its memory limit. The rewrite looks
    # at the keyboard while a BASIC program runs, so looks with no key follow each
    # line typed. The break sessions' own programs print counts that depend on
    # when the break comes, so these are others.
    tiny = [k.replace(b'\x03', b'').replace(b'\r', b'\r' + b'\0' * 400) for n, k in SESSIONS
            if n[:5] not in ('break', 'limit', 'memor')]
    tiny.append(b'10 FOR I=1 TO 100\r20 S=S+I\r30 NEXT I\r40 PRINT S\rS=0\rRUN\r')
    tiny.append(with_break(b'10 GOTO 10\rRUN\r\x03? "A"\rGOTO 10\r\x03? "B"\r10 IF 1 THEN 10\rRUN\r\x03? "C"\r'
                           b'10 RUN 10\rRUN\r\x03? "D"\r10 GOTO 20\r20 GOTO 10\r', b'\x1b', 'r'))
    # B8SCALC: sheets of each kind of formula, good and bad (but for one that never
    # ends, as Lite has no break event, and one that runs R, which the rewrite
    # defines), and the commands (but for the help, whose text differs).
    sheets = [
        ed(b'12') + b'k' + ed(b'30') + b'l' + ed(b'1A 2A+') + b'k' + ed(b'2 A 2 B+') + b'k' + ed(b'A12 1+') + b'k' +
        ed(b'H20 C1 G7+ +') + b'k' + ed(b'B8 2*') + b'kk' + ed(b'21') + b'/qn/qy',
        ed(b'B1 2/; 10+') + b'l' + ed(b'A1') + b'k' + ed(b'A3 1+') + b'k' + ed(b'B2'),
        ed(b'+') + b'k' + ed(b'1 0/') + b'k' + ed(b'1 0/;') + b'k' + ed(b';') + b'k' + ed(b'1 2 3') + b'iiiil' +
        ed(b'A1 A3 6+ +') + b'k' + ed(b'B1 2*') + b'k' + ed(b'1 0/') + b'k' + ed(b'B2 1+') + b'k' + ed(b';;;') + b'k' +
        ed(b'1 1(:1+:40=)'),
        ed(b'A2 1+') + b'k' + ed(b'1 0/') + b'k' + ed(b'4') + b'i' + ed(b'1') + b'ik',
        ed(b'7~2/;') + b'k' + ed(b'7~2/%;') + b'k' + ed(b'7 2~/;') + b'k' + ed(b'7 2~/%;') + b'k' + ed(b'0 32767-1-') +
        b'k' + ed(b'5A 1~/;') + b'k' + ed(b'5A 7/%;') + b'k' + ed(b'5A 5A/;') + b'k' + ed(b'5A 3 T') + b'k' + ed(b'9 5A Q'),
        b'/f2' + ed(b'12.5') + b'\r\x08\x0875\r=\x1b\r' + b'\x08' * 9 + b'\r' + ed(b'400') + ed(b'1.239') + b'/cn/cy' +
        ed(b'5') + b'/zn/zy',
        CALC_SHEET + b'/s x',
        CALC_SHEET + b'/l' + CALC_SAVED.replace(b'\r\n', b'\r\r\r') + b'x /s',
        b'/l' + b'\r\n'.join(ln.ljust(80) if ln else ln for ln in CALC_SAVED.split(b'\r\n')) + b'x /s',
        b'/l' + CALC_SAVED.replace(b'A1 A2 T', b'A1 2 T').replace(b'B6 "a/b', b'K6 "a/b') + b'x ',
        ed(b'7') + b'/lA1 5\r\n\x1b' + b'\x1b[B\x1b[C\x1b[C\x1b[A\x1b[D' + b'k' * 24 + b'l' * 10 + ed(b'1')]
    return {
        'games/MINES.B8S': played('MINES') + [b'\0' * 1234 + b'x' + b' dddd wwww aaa f sss s f' + b'\0' * 9 + b'dds ' * 5 +
                                              b'qy ssaa ddd ddd' + b' s' * 5 + b'qn'],
        'games/BATTLE.B8S': played('BATTLE') + [b'x' + b'\0' * 50 + b'sdtdw  aa ttss \r' + b'\0' * 7 + b'r' + b'c5d5e5' + b'\0' * 11 + b'wwaa sdd ' + b'z9j9a0' * 2 + b'qn'],
        'games/CONNECT4.B8S': played('CONNECT4') + [b'\0' * 40 + b'4433589x' + b'\0' * 7 + b'1122667755' * 6 + b'n' * 3, b'7654321' * 6 + b'y' + b'123' * 14 + b'n'],
        'games/G2048.B8S': played('G2048') + [b'\0' * 300 + b'x' + b'asdwASDW' * 40 + b'qyaaqn', b'x' + b'asaswd' * 120 + b'qn'],
        'games/GREED.B8S': played('GREED') + [b'\0' * 300 + b'x3' + b'hqweadzxc' * 30 + b'Qy7' + b'cxzdaewqh' * 30 + b'Qn'],
        'games/HANGMAN.B8S': played('HANGMAN') + [b'\0' * 300 + b'xetaoin7shrdluy' + b'\0' * 9 + b'aeiouzqxjvn', b'xzqjxvkyabcdefghijklmnopqrstuvwxyzn'],
        'games/KLONDIKE.B8S': played('KLONDIKE') + [b'\0' * 300 + b'x3h ' + (b'd' + b''.join(b'%c%c' % (a, z) for a in b'w1234567' for z in b'f1234567')) * 9 + b'qy1' + b'dwf' * 30 + b'wqqn', b'x1' + (b'd' + b''.join(b'%c%c' % (a, z) for a in b'7654321w' for z in b'f1234567')) * 40 + b'qn'],
        'games/LIGHTS.B8S': played('LIGHTS') + [b'\0' * 300 + b'x' + b' ddd aaaaa wwww ssss ' + b'\0' * 9 + b'n' + b'WASD w ' * 9 + b'nq'],
        'games/MASTER.B8S': played('MASTER') + [b'\0' * 300 + b'x' + b'112233447855616' + b'\0' * 9 + b'123456' * 8 + b'yx' + b'6543' * 10 + b'n'],
        'games/MERCHANT.B8S': played('MERCHANT') + [b'\0' * 300 + b'x' + b'b1' + b'9\rt2s1' + b'9\r' + b'\0' * 9 + b'f\rb2' + b'99\rb3' + b'0\rt1t5b9t9' * 9 + b'b19\rt3s19\r' * 20 + b'qnqn'],
        'games/QUBIC.B8S': [k + b'\r' if k.endswith(b'qn') else k for k in played('QUBIC')]
            + [b'\0' * 300 + b'n' + b''.join(b'%d\r' % i for i in range(111, 445))],
        'games/ROBOTS.B8S': played('ROBOTS') + [b'\0' * 300 + b'x' + b'qweadzxcs' * 9 + b'tt ' + b'\0' * 9 + b'y' + b'tsttqct ' * 9 + b'Qn'],
        'games/SUPERTRK.B8S': played('SUPERTRK') + [b'\0' * 300 + b'x' + b'hlgm1\r3\rt1\rp500\rz300\r' + b'\0' * 9 + b'j3\r2\rlgm9\rp9999\rz9999\rt9\r' + b'm5\r7\rt3\rj1\r1\r' * 9 + b'qnn'],
        'games/LIFE.B8S': played('LIFE') + [b'\0' * 3 + b'q', b'\0' * 205 + b' '],
        'games/FIFTEEN.B8S': played('FIFTEEN') + [b'\0' * 300 + b'xy' + b'\0' * 9 + b'wasd' * 20 + b'qy3' + b'dsawASDW' * 9 + b'qn'],
        'games/BREAKOUT.B8S': played('BREAKOUT') + [b'\0' * 300 + b'x ' + (b',' + b'\0' * 30 + b'.. ' + b'\0' * 40) * 9 + b'qyqn'],
        'games/TETRIS.B8S': played('TETRIS') + [b'\0' * 300 + b'x' + (b'aw' + b'\0' * 30 + b'dds ' + b'\0' * 9) * 9 + b'qyqn'],
        'games/DUNGEON.B8S': played('DUNGEON') + [b'\0' * 300 + b'x' + b'dsdsawpdwas' * 40 + b'qyxqn'],
        'games/INVADERS.B8S': played('INVADERS') + [b'\0' * 300 + b'4x3' + (b' ' + b'\0' * 30 + b',, ' + b'\0' * 25 + b'...') * 40 + b'\0' * 900 + b'x'],
        'games/NIBBLE.B8S': played('NIBBLE') + [b'\0' * 300 + b'42' + b'\0' * 1000 + b''.join(b'%c' % c + b'\0' * 400 for c in b'jikliJkljiiklLjk' * 14) + b'q' + b'\0' * 999 + b'n'],
        'games/IDOL.B8S': played('IDOL') + [k for k, *_ in IDOL_SAVES] + [
            b'\0' * n + b'xn?cms' + b'b7\rcs\rmx\rcss\rfrk1mb\r csw\ryssbsslbt1\rcsssss\rml\rcspf$sm\rx\rk2v' * 6 + b'qyn' + b's\r' * 30 + b'qn'
            for n in (300, 40000)],
        'games/MAZE3D.B8S': played('MAZE3D') + [b'\0' * 300 + b'x2' + b'iiJiiKliiliijiikj' * 9 + b'qxy1' + b'li' * 30 + b'qn'],
        'games/REVERSI.B8S': played('REVERSI') + [b'x' + b'\0' * 77 + b'yd3' + b'\0' * 30 + b'wwwaaa dddsm' + b'\0' * 3000 + b'e3f4 \rqn'],
        'games/WUMPUS.B8S': played('WUMPUS') + [
            b'\0' * 700 + b'yxz' + b'm2\rm5\rm8\r' + b's5\r1\r2\r1\r2\r3\r4\r9\r' * 3 + b'yn' + b'm8\rm99\rm1\r' * 5],
        'games/tweet140/HILO.B8S': [seed(4, b'64\r32\r16\r8\r4\r'), seed(1, b'100\r50\r25\r12\r6\r3\r2\r'),
                                    b'k0\rk0\r', seed(300, b'99\r')],
        'games/tweet140/HURKLE.B8S': [seed(23, b'32'), seed(23, b'0009952232'), seed(23, b'0009952233'),
                                      b'k00k00', seed(1234, b'43')],
        'games/tweet140/LANDER.B8S': [b'0' * 21 + b'99998999996', b'0' * 26, b'0' * 27 + b'9',
                                      b'3456789' * 4 + b'0' * 20],
        'games/tweet140/LIGHTS14.B8S': [lightr(k)[0] + lightr(k)[1] for k in (1, 2, 37, 50)] +
                                       [lightr(23)[0] + b' 0' + lightr(23)[1].upper() + b'0'],
        'games/tweet140/NIM.B8S': [seed(4, b'333333'), seed(1, b'333333'), b'k3', seed(1, b'333333') + b'k3',
                                   seed(6, b'123123123')],
        'games/tweet140/PIG.B8S': [b'r' + b''.join(seed(i % 7, key=b'r') for i in range(40)) + b'h',
                                   b''.join(seed(5, key=b'r') * 3 + b'h' for _ in range(7)) + b'r',
                                   b'h' * 3 + seed(12, key=b'r') + seed(7, key=b'h')],
        'games/tweet140/REFLEX.B8S': [b'k' + b'\0' * 2000 + b'x' + b'\0' * 1700 + b'yzk' + b'\0' * 9000 + b'ak',
                                      b'\0' * 500 + b'k' + (b'\0' * 2150 + b'x') * 6],
        'games/tweet140/RPS.B8S': [b'123123123', b'33323', b'33323k3', b'1' * 40 + b'k' + b'2' * 30],
        'games/tweet140/SIMON.B8S': [unseed(simon(7, 4), 7, 999), unseed(simon(20000, 6), 20000, 999),
                                     b'k' + b'\0' * 2000 + b'9k' + b'\0' * 1500],
        'games/tweet140/SKI.B8S': [b'\0' * 9000, b'\0' * 250 + b',' + b'\0' * 500 + b'.' + b'\0' * 3000,
                                   b'\0' * 90 + (b'.' + b'\0' * 180) * 20 + b'k' + b'\0' * 400],
        'games/tweet280/BLACKJCK.B8S': [unseed(blackjack(1, b'hs' * 8), 1, 999),
                                        unseed(blackjack(1, b'h' * 30), 1, 999),
                                        unseed(blackjack(500, b'shshsh'), 500, 999)],
        'games/tweet280/BRKOUT28.B8S': [frames(breakout_clear() + b'\0' * 120, 200), frames(b'\0' * 60, 200) + b'k' + b'\0' * 1000,
                                        frames(b'.' * 28 + b'\0' * 60 + b'k' + b'\0' * 5, 200)],
        'games/tweet280/CHOMP.B8S': [b'34', b'2111', b'1027', b'4711213141'],
        'games/tweet280/COPTER.B8S': [b'\0' * 5000, (b'\0' * 250 + b'k') * 40 + b'\0' * 3000 + b'k' + b'\0' * 500],
        'games/tweet280/DUEL.B8S': tweet('DUEL', 99) + [frames(mash(4, b'\0' * 4 + b',.', 400), 99)],
        'games/tweet280/HOPPER.B8S': [unseed(t, 1, 64) for t in tweet('HOPPER')] +
                                     [seed(n, frames(mash(n, b'\0\0iiijlk', 4000), 40)) for n in (77, 500, 4000, 30001)],
        'games/tweet280/HANGMN28.B8S': [seed(1, b'toggle'), seed(1, b'zqxjvw'), seed(1, b'toggle') + b'kTHREAD',
                                        seed(23, b'aeiouRNST')],
        'games/tweet280/KINGDOM.B8S': [kingdom(0), kingdom(0.5), b'500\r', b'500\rk',
                                       b'2000\r' * 10 + b'k' + b'9999\r' * 3,
                                       b'40000\r' + b'2000\r' * 9],     # wraps below 0
        'games/tweet280/MASTER28.B8S': [seed(64, b'1122\r3344\r5566\r1234\r4321\r'), seed(64, b'1111\r' * 10) + b'k',
                                        seed(9, b'3456\r' + b'6543\r' * 9)],
        'games/tweet280/MAZE.B8S': [seed(1, b'iiiillll'), unseed(maze(seeded(1))[0], 1),
                                    unseed(maze(seeded(20000))[0], 20000) + b'k'],
        'games/tweet280/NIM357.B8S': [b'1121111121212121', b'1121111121212121k', b'11' + b'31' * 6,
                                      b'3322113311'],
        'games/tweet280/REVERSE.B8S': [b'\0k29536286', b'\0k29536286k', b'\0' * 800 + b'k2345' + b'\0' * 300 + b'6789'],
        'games/tweet280/SNAKE.B8S': tweet('SNAKE', 99) + [frames(mash(8, b'\0' * 9 + b',,.', 3000), 99)],
        'games/tweet280/TICTAC.B8S': [b'1739', b'2938', b'5123', b'1234', b'9876', b'3x71',
                                      b'7?39'],                         # ? is -32768
        'games/tweet280/WORDY.B8S': [seed(16, WW[1].encode() + WW[0].upper().encode(), key=b'x'),
                                     seed(1, b'sassyabcdeeeeeeqqqqqzzzzzrrrrr', key=b'x') + b'k',
                                     seed(37, b'ABCDEfghijKLMNOpqrstUVWXYzzzzz')],
        'programs/B8SCALC.B8S': sheets,
        'programs/FORM.B8S': [b'Robb\tllllllllllljj\t \t \t \tlllllll\t\r', b'\x1b', b'\t\t\t\t\t\t\t\r',
                              b'abcdefghijkl\x08\x7f\t\t\t\t\tj j\t ', b'Al\tj\tj \tl\t \t\t ',
                              b'\tjjjj \t\t\t\t llll \t\r'],
        'programs/HEXLOAD.B8S': [HEX_IN, b'abc:\r' + HEX_IN],
        'programs/MANDEL.B8S': [b''],
        'programs/MON.B8S': [MON_IN, b'c000: 41 42\rc000\rC000.C003\r?\rq\r'],
        'programs/PI.B8S': [b'60\r', b'0\r', b'1\r', b'x'],
        'programs/SIEVE.B8S': [b'1\r', b'0\r', b'2x'],
        'programs/TINYBAS.B8S': tiny,
        'programs/small/MANDEL31.B8S': [b''],
        'programs/small/MON30.B8S': [MON30_IN, b'c000: 41 42\rc000\r?\rq\r'],
    }


# MON and MON30 first print where free memory starts, which differs between
# builds (and on Lite): the comparison starts after that line, as
# test_programs.py's does.
SKIP_FIRST_LINE = {'programs/MON.B8S', 'programs/small/MON30.B8S'}
# B8SCALC needs a checked build, for its error event, so ref.py runs the original.
CHECKED = {'programs/B8SCALC.B8S'}
IDLE = 1000                             # looks with no key left, and the run ends


def rewrites():
    out = []
    for d, _, fs in sorted(os.walk(LITEDIR)):
        for f in sorted(fs):
            if f.endswith('.B8S'):
                out.append(os.path.relpath(os.path.join(d, f), LITEDIR).replace(os.sep, '/'))
    return out


def compare(name, orig, lite, k):
    """One rewrite with one set of keys: (the line to print, is it right?)."""
    from run import run, LiteRef
    from ref import Ref
    from test_b8scalc import Z80
    ko, var = (k.orig, k.var) if isinstance(k, Break) else (k, None)
    o = run(lite.decode('latin1'), k, limit=20_000_000_000, idle=IDLE, echo=True)[0]
    ro, rl = (LiteRef(t, kt, idle=IDLE, brk=v).run(maxsteps=100_000_000).decode('latin1')
              for t, kt, v in ((orig, ko, var), (lite, k, None)))
    if name in CHECKED:
        ro = Ref(orig, k, checked=True, **Z80).run(400_000_000).decode('latin1')
    if name in SKIP_FIRST_LINE:
        o, ro, rl = (x.split('\r\n', 1)[1] for x in (o, ro, rl))
    same = o == ro and rl == ro
    shown = k.lstrip(b'\0')
    looks = f'{len(k) - len(shown)} looks, ' if len(shown) < len(k) else ''
    return (f'{name} ({len(orig)} -> {len(lite)} bytes): keys {looks}{shown[:14]!r}: {len(o)} bytes out, ' +
            ('the same' if same else 'DIFFERENT' + ' on Lite' * (o != ro) + ' on ref.py' * (rl != ro)), same)


def files(name, com, lite, i):
    """HEXDUMP or LEDIT, which call the BDOS through machine code that ref.py
    can't run: case i of test_cpm.py's for it, run by LITE.COM (com None) or by a
    B8Script runner (its .COM), with what is printed and the file left behind
    compared with test_cpm.py's model of the program. Lite prints a new line
    after a line read, so the empty lines are left out of both. As compare()."""
    import harness_z80
    from run import session, Disk
    from test_cpm import NAME, PROGRAMS, LEDIT_HEAP
    cases, model = {'programs/cpm/%s.B8S' % n: (c, m) for n, c, m in PROGRAMS}[name]
    what, data, typed, keys = cases[i]
    room = None
    if callable(data):                  # the room LEDIT has for its text: from
        start = 0x680 if com is None else harness_z80.symbols(com[:-3] + 'lst')['PROG']
        text = start + lite.index(b'""160+') + 1 + 160 + LEDIT_HEAP     # the text's start
        room = (0xE406 if com is None else harness_z80.TRAP) - 256 - text   # to 256 below the BDOS
        data = data(room)
    want, after = model(data, keys, typed, room)
    inp = (typed + b'\r' if typed is not None else b'') + keys
    tail = ' PROG.B8S' + (' TEST.DAT' if typed is None else '')
    if com is None:
        disk = Disk({'PROG.B8S': lite.decode('latin1')} | ({'TEST.DAT': data} if data is not None else {}))
        out, how, _ = session([b'G'], inp, disk, limit=20_000_000_000, idle=IDLE, echo=True, tail=tail)
        out = out.removeprefix('G\r\n')
        ended, left, out = how == 'end', disk.get('TEST.DAT'), out.encode('latin1')
        extra = [n for n in disk.names() if n not in ('PROG.B8S', 'TEST.DAT')]
    else:
        code = open(com, 'rb').read()
        harness_z80.load_hex = lambda f: (0x100, code)
        disk = {b'PROG    B8S': lite}
        if data is not None:
            disk[NAME] = data
        r = harness_z80.Run(None, com[:-3] + 'lst', lite, inp, mode='cpm', files=disk, tail=tail.encode())
        out = r.run()
        ended, left = r.ended == 'exit', disk.get(NAME)
        extra = [n for n in disk if n not in (b'PROG    B8S', NAME)]

    def lines(b):
        return [ln for ln in b.replace(b'\r', b'').split(b'\n') if ln]

    def whole(b):
        return b and b + b'\x1a' * (-len(b) % 128)
    same = lines(out) == lines(want) and ended and whole(left) == whole(after) and not extra
    return f'{name}, {os.path.basename(com or "LITE.COM")}: {what}: {"the same" if same else "DIFFERENT"}', same


def file_cases():
    """files()'s cases for a rewrite: test_cpm.py's, on Lite and on the three
    Z80 B8Script runners. Those with a Ctrl-C are left out, as Lite has no
    break event, and on Lite so is the line of more than 127 characters: Lite's
    lines are longer."""
    from test_cpm import PROGRAMS
    coms = [None] + [os.path.join(HERE, '..', d, 'B8S%s.COM' % x) for d, x in (('base', ''), ('fast', 'F'), ('small', 'S'))]
    return {'programs/cpm/%s.B8S' % n: [(com, i) for com in coms for i, c in enumerate(cases)
                                        if b'\x03' not in c[3] and (com or 'longer than 127' not in c[0])]
            for n, cases, _ in PROGRAMS}


def confirm(only):
    kk, ff = keys(), file_cases()
    bad, jobs, fjobs = 0, [], []
    names = [n for n in rewrites() if not only or os.path.basename(n)[:-4] in only]
    for name in names:
        lite = open(os.path.join(LITEDIR, name), 'rb').read()
        why = ('no original in games/ or programs/' if not os.path.exists(os.path.join(ROOT, name)) else
               'has forms Lite lacks' if classify(scan(lite)) != 'as is' else
               'has no keys to check it with' if name not in kk and name not in ff else '')
        if why:
            print(f'{name}: {why}')
            bad += 1
            continue
        orig = open(os.path.join(ROOT, name), 'rb').read()
        jobs += [(name, orig, lite, k) for k in kk.get(name, [])]
        fjobs += [(name, com, lite, i) for com, i in ff.get(name, [])]
    with ProcessPoolExecutor() as pool:
        runs = [pool.submit(compare, *j) for j in jobs] + [pool.submit(files, *j) for j in fjobs]
        for line, same in (r.result() for r in runs):
            bad += not same
            print(line, flush=True)
    print(f'{len(names)} rewrites, {len(runs)} runs; bad: {bad}')
    return bad


def depth(name, k):
    """(The peaks of the data stack and the return stack, and the bytes from the
    start of the text to the highest that isn't 0) in one run of a rewrite."""
    from run import LiteRef
    lite = open(os.path.join(LITEDIR, name), 'rb').read()
    r = LiteRef(lite, k, idle=IDLE)
    r.run(maxsteps=100_000_000)
    return r.dpeak, r.peak, len(bytes(r.m[r.prog_at:]).rstrip(b'\0'))


def depths(only):
    kk = keys()
    names = [n for n in rewrites() if n in kk and (not only or os.path.basename(n)[:-4] in only)]
    with ProcessPoolExecutor() as pool:
        runs = [(n, [pool.submit(depth, n, k) for k in kk[n]]) for n in names]
        for n, rr in runs:
            d, r, top = (max(x) for x in zip(*(f.result() for f in rr)))
            print(f'{n}: data stack {d}, return stack {r}, {top} bytes of memory, to {0x680 + top - 1:04X}h', flush=True)


if __name__ == '__main__':
    if '--depth' in sys.argv:
        sys.exit(depths(sys.argv[sys.argv.index('--depth') + 1:]))
    if '--run' in sys.argv:
        sys.exit(1 if confirm(sys.argv[sys.argv.index('--run') + 1:]) else 0)
    table([(name, len(t), scan(t), classify(scan(t))) for name, t in programs()])
