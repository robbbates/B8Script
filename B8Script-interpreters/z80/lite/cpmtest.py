"""Run B8S Lite on real CP/M 2.2, in z80pack's cpmsim: python3 cpmtest.py

Four parts (name some to run only those). The first three are compared with run.py's model of CP/M (what tests.py
and edtests.py use), byte for byte:

  programs  small programs, and programs from lite/ (top level): their output
            with the same keys. A program whose random numbers come from a
            key's timing can't be compared, so none of those is here as it is:
            unseeded() takes the count out of a game's waiting word.
  editor    sessions at the menu: what is printed, and the file that W leaves.
  full      the same on a full disk and on one with a full directory.
  files     lite/'s HEXDUMP and LEDIT, with test_cpm.py's cases (but those at
            the limits of memory and those with a Ctrl-C): the output, less its
            empty lines, and the file left behind are compared with
            test_cpm.py's model of the two programs, as corpus.py does.

Uses cpmsim.py's pty driver (B8Script-interpreters/testing): drive A is the
CP/M boot disk, LITE.COM goes on B, the programs on C, and each is started as
B:LITE NAME.B8S from C>. When nothing has been printed for a while, the next
thing is typed; a Ctrl-C at the menu leaves to CP/M, and every run must end
back at C>.

Needs z80pack built and cpmtools, as cpmsim.py says; set Z80PACK to the
z80pack folder.
"""
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'testing'))
import cpmsim  # noqa: E402
from run import Disk, run, session  # noqa: E402


def nest(n, inner):
    return '1(' * n + inner + '0)' * n


# Programs: (its text, the keys, typed one at a time 0.3 s apart once it has started)
CASES = [
    ('2 3+# 32767 1+# 0 3- 0 4- *# 65537# 182 182*#', b''),
    ('"a/"b//c/M/J/@/["$ 34\'47\'', b''),
    ('0(")(" "]" 0)("e/M/J"$0) [F"(]"$] F', b''),
    (nest(64, '"deep"$') + ' 12345#', b''),
    ('[P:#:(:1-P0)(0);] 31P', b''),
    ('[F:2<(0)(:1-F%2-F+0)] 20F#', b''),
    (' ' * 126 + '12345#' + ' ' * 250 + '"' + 'z' * 300 + '"$', b''),
    (''.join(f'[{chr(65 + i)}"{chr(97 + i)}"$ ' + ' ' * 150 + ']' for i in range(26)) +
     ''.join(chr(65 + i) for i in range(26)), b''),
    ('"?"$ 0 1( ; 1?; :0= ) \'', b'B'),
    ('0?\' 0?\' 0?\' "no"$', b'Hi\x03'),
    ('32767 1/#" "$#" "$3 5/#" "$#" "$1234 10/#" "$#', b''),
    ('"a"$ 1( 1?;; 1) "no"$', b'\x03'),
    ('20000?0>## 300?## 1?##', b'k'),                       # a key, with ms left; no key; no key
    ('20000?##"no"$', b'\x03'),
    # lines read and typed back up to their CR: two, and an empty one
    ('[L 1~?x! x@,13-(x@,\' 1x^,13-) "."$] LLL', b'hello\ra/b;"c\r\r'),
]


def lite(name):
    return open(os.path.join(HERE, '..', '..', '..', 'lite', name), 'rb').read().decode('latin1')


# Programs from lite/. The games never end: a Ctrl-C while they wait for a key ends them.
CASES += [
    (lite('games/tweet140/LANDER.B8S'), b'0' * 21 + b'99998999996\x03'),
    (lite('games/tweet280/NIM357.B8S'), b'1121111121212121k\x03'),
    (lite('programs/HEXLOAD.B8S'), b':03C020004869214B\r:00000001FF\r'),
    (lite('programs/SIEVE.B8S'), b'2\r'),
    (lite('games/tweet140/RPS.B8S'), b'33323\x03'),
    (lite('games/tweet280/KINGDOM.B8S'), b'500\r\x03'),
    (lite('games/tweet280/TICTAC.B8S'), b'173'),
    (lite('programs/small/MANDEL31.B8S'), b''),
    (lite('programs/PI.B8S'), b'30\r'),
    # MON30 dumps only bytes it wrote: real CP/M RAM is not zeroed as the model's is
    (lite('programs/small/MON30.B8S'), b'c000: 41 42 43 44 45 46 47 48\rc000\rq\r'),
    (lite('programs/MON.B8S'), b'c000: 41 42 43 44 45 46 47 48 49 4A 4B 4C 4D 4E 4F 50\rc000\rq\r'),
    (lite('programs/FORM.B8S'), b'Robb\tlll\tj\t \t\t\t\r'),
    (lite('games/tweet280/CHOMP.B8S'), b'4711'),
]


def unseeded(name):
    """A game from lite/ whose word K counts its looks at the keyboard into r, its random state. Here the count
    is taken out, so r starts at 0 and the game is the same however long a key takes."""
    text, count = lite(name), '(1r^;0)'
    assert text.count(count) == 1, name
    return text.replace(count, '(0)')


# The larger programs. TINYBAS looks at the keyboard at the end of each line it runs, where a key is lost: a NUL is a
# look with no key, for the model, whose keys are all there from the start. (CP/M has 0.3 s before the next key.)
CASES += [
    (lite('programs/TINYBAS.B8S'),
     b'10 FOR I=1 TO 5\r20 PRINT I,I*I;" ";I/2\r30 NEXT I\r15 REM\r15\rLIST\rRUN\r' + b'\0' * 400 +
     b'PRINT -7/2,(1+2)*3\rGOTO 99\r\x03'),
    (unseeded('games/MINES.B8S'), b'x dddd wwww aaa f sss s f dds dds qn'),
    (unseeded('games/WUMPUS.B8S'), b'yxm2\rm5\rs5\r1\r2\rm8\rm99\rm1\r\x03'),
    (unseeded('games/MERCHANT.B8S'), b'xb19\rt2s19\rb299\rt3s29\rqn'),
    (unseeded('games/CONNECT4.B8S'), b'x4433589112\x03'),
]


BIG = ''.join(f'"line {i}"$ {i}#\r\n' for i in range(1300)).encode()       # 27 KB: two extents
FULL = b''.join(b'"%02d%s"$\r\n' % (i, b'x' * 121) for i in range(31))     # just under 4 KB, four blocks
LINE = b'"' + b'y' * 220 + b'"$'

# The editor: (file name, its contents, '' for the file as the session before
# left it, or None for none; what is typed). A line ends in Return; the rest
# are keys for a running program (the model has them all from the start, and L
# stops at a key: so no L before the last of them). A Ctrl-C is typed after the
# last step, at the menu or where lines are being put in: it leaves to CP/M.
EDITOR = [
    ('NEW.B8S', None, [b'L1\r', b'I\r', b'"one"$\r', b'"two"$ 300?##\r', b'0?\'\r', b'5~?,#\r', b'\r', b'L1\r',
                       b'l2\r', b'D2\r', b'L1\r', b'I1\r', b'"first"$\r', b'[Q65\']\r', b'\r', b'L\r', b'L1\r',
                       b'x\r', b'5#\r', b'W\r']),
    # run: a key and a line; again, with Ctrl-C at the key; the text is as it was
    ('NEW.B8S', '', [b'G\r', b'k', b'hello\r', b'G\r', b'\x03', b'L4\r', b'D9\r', b'I99\r', b'Q\r', b'\r', b'L1\r',
                     b'W\r']),
    ('NEW.B8S', '', [b'L1\r', b'I2\r', b'lost\r']),                  # leaves from I: nothing is written
    ('NEW.B8S', '', [b'L1\r', b'I1\r', b'"abX\x08\x08\x08hi"$\r', b'\r', b'L1\r', b'W\r']),    # Backspace
    ('BIG.B8S', BIG, [b'L1296\r', b'I2\r', b'7 7*#\r', b'\r', b'D1\r', b'L1295\r', b'W\r', b'W\r']),
    ('BIG.B8S', '', [b'L1297\r']),
    ('EXACT.B8S', b'"' + b'x' * 379 + b'"$\r\n', [b'G\r', b'W\r', b'L1\r']),     # 384 bytes, three whole records
]
# On a disk with no room but the file's own four blocks: a line too many, and
# the W that fails; the line out again, and the W that works.
FULLDISK = [('P.B8S', FULL, [b'I\r', LINE + b'\r', b'\r', b'W\r', b'W\r', b'D32\r', b'W\r', b'L31\r'])]
# On a disk whose directory has no entry free
FULLDIR = [('P.B8S', None, [b'I\r', b'5#\r', b'\r', b'W\r', b'L1\r', b'G\r'])]


def boot(files):
    """CP/M with LITE.COM on drive B and these files on C: (the simulator, disk C)."""
    zp = cpmsim.ZP
    shutil.copy(os.path.join(zp, 'disks', 'library', 'cpm22-1.dsk'), os.path.join(zp, 'disks', 'drivea.dsk'))
    cpmsim.put(cpmsim.blank('driveb.dsk'), 'LITE.COM', open(os.path.join(HERE, 'LITE.COM'), 'rb').read())
    c = cpmsim.blank('drivec.dsk')
    for name, data in files:
        cpmsim.put(c, name, data)
    return cpmsim.Sim(False), c


def start(sim, name):
    """Start Lite with a file. Returns where its output starts."""
    cmd = f'B:LITE {name}\r'.encode()
    mark = len(sim.out)
    sim.type(cmd)
    sim.until(cmd + b'\r\n', 10, mark)           # the CCP echoes the CR, then CR LF
    return sim.out.index(cmd + b'\r\n', mark) + len(cmd) + 2


def leave(sim, at):
    """Ctrl-C where Lite reads a line: back to CP/M. Returns the output from `at` on, or None if C> never came."""
    sim.type(b'\x03')
    if not (sim.until(b'\r\nC>', 10, at) or sim.until(b'C>', 1, at)):
        return None
    got = bytes(sim.out[at:])
    return got[:got.rfind(b'C>')]


def same(got, want):
    """CP/M shows the Ctrl-C it leaves on as ^C, and starts its prompt on a new line."""
    return got == want + b'^C\r\n'


def programs():
    sim, _ = boot((f'T{i}.B8S', text.encode('latin1')) for i, (text, _) in enumerate(CASES))
    bad = 0
    for i, (text, keys) in enumerate(CASES):
        mark = start(sim, f'T{i}.B8S')
        sim.type(b'G\r')                          # G and Return at the menu: run it
        sim.until(b'G\r\n', 10, mark)             # BDOS 10 echoes the G and the CR; Lite adds the LF
        at = sim.out.index(b'G\r\n', mark) + 3
        for k in keys.replace(b'\0', b''):
            time.sleep(0.3)
            sim.pump(0.05)
            sim.type(bytes([k]))
        sim.settle(2, 600)                       # the program ends at the menu, with no sign
        got = leave(sim, at)
        ok = same(got, run(text, keys, limit=20_000_000_000, echo=True)[0].encode('latin1'))
        bad += not ok
        print(('ok  ' if ok else 'BAD ') + f'T{i} {text[:40]!r:44} {(got or b"hung")[-50:]!r}', flush=True)
    sim.close()
    return bad


def editor(cases, others=(), **limits):
    """Editor sessions, one after another on one disk with `others` on it too.
    limits: the model disk's maxrecs and maxfiles (run.py's Disk)."""
    sim, c = boot([(n, d) for n, d, _ in cases if d] + list(others))
    disk = Disk({n: d for n, d, _ in cases if d}, **limits)
    bad = 0
    for name, _, steps in cases:
        at = start(sim, name)
        for s in steps:
            sim.settle(0.4, 60)
            sim.type(s)
        sim.settle(1.5, 60)
        got = leave(sim, at)
        while got and b'\b \b' in got:           # a character taken back
            got = re.sub(rb'[^\b]\x08 \x08', b'', got, count=1)
        lines = [s[:-1] for s in steps if s.endswith(b'\r')] + [b'\x03']
        while any(b'\b' in ln for ln in lines):
            lines = [re.sub(rb'[^\b]\x08', b'', ln, count=1) for ln in lines]
        keys = b''.join(s for s in steps if not s.endswith(b'\r'))
        want = session(lines, keys, disk, name, limit=20_000_000_000, echo=True)[0].encode('latin1')
        file, model = cpmsim.get(c, name), disk.get(name)
        text = [d and d.split(b'\x1a')[0] for d in (file, model)]       # after the ^Z is what memory held
        ok = same(got, want) and text[0] == text[1] and len(file or b'') == len(model or b'')
        bad += not ok
        print(('ok  ' if ok else 'BAD ') + f'{name:10} {len(steps)} steps, {len(got or b"")} bytes out, ' +
              (f'a file of {len(file)} bytes' if file is not None else 'no file'), flush=True)
        if not ok:
            print('   got ', got, '\n   want', want, '\n   file', text)
    sim.close()
    return bad


def files():
    """HEXDUMP and LEDIT with a file on the command line, or a name typed."""
    import test_cpm
    names = [n for n, _, _ in test_cpm.PROGRAMS]
    sim, c = boot((n + '.B8S', lite(f'programs/cpm/{n}.B8S').encode('latin1')) for n in names)
    bad = 0

    def whole(b):
        return b and b + b'\x1a' * (-len(b) % 128)
    for name, cases, model in test_cpm.PROGRAMS:
        for what, data, typed, keys in cases:
            if callable(data) or b'\x03' in keys or 'longer than 127' in what:
                continue
            for f in ('F.DAT', 'F.$$$'):
                subprocess.run(['cpmrm', '-f', cpmsim.FMT, c, '0:' + f], capture_output=True)
            if data is not None:
                cpmsim.put(c, 'F.DAT', whole(data))
            mark = len(sim.out)
            sim.type(b'\x03')                     # CP/M reads the disk's directory again
            sim.until(b'C>', 10, mark)
            mark = start(sim, f'{name}.B8S' + ('' if typed else ' F.DAT'))
            sim.type(b'G\r')
            sim.until(b'G\r\n', 10, mark)
            at = sim.out.index(b'G\r\n', mark) + 3
            sim.settle(0.5)
            if typed:                            # a name typed in lower case, with a drive, where the case has one
                sim.type((b'c:f.dat' if typed.startswith(b'a:test') else typed) + b'\r')
                sim.settle(0.5)
            for k in re.findall(rb'[^\r]*\r|[^\r]+', keys) if name == 'LEDIT' else [bytes([k]) for k in keys]:
                sim.type(k)                      # LEDIT's keys a line at a time, HEXDUMP's one by one
                sim.settle(0.3)
            sim.settle(0.6)
            got = leave(sim, at)
            left = cpmsim.get(c, 'F.DAT')
            want, after = model(data, keys, typed, None)

            def lines(b):
                return [ln for ln in b.replace(b'\r', b'').split(b'\n') if ln]
            want = lines(want.replace(b'a:test.dat', b'c:f.dat')) + [b'^C']
            ok = got is not None and lines(got) == want and whole(left) == whole(after) and not cpmsim.get(c, 'F.$$$')
            bad += not ok
            print(('ok  ' if ok else 'BAD ') + f'{name} {what}', flush=True)
            if not ok:
                print('   got ', got, '\n   want', want)
    sim.close()
    return bad


def full():
    # 241 blocks of 1 KB, less four; and 64 directory entries
    return (editor(FULLDISK, [('FILL.DAT', b'x' * 237 * 1024)], maxrecs=32) +
            editor(FULLDIR, [(f'F{i}.X', b'x') for i in range(64)], maxfiles=0))


PARTS = {'programs': programs, 'editor': lambda: editor(EDITOR), 'full': full, 'files': files}


def main():
    bad = sum(PARTS[p]() for p in sys.argv[1:] or PARTS)
    print('bad:', bad)
    return bad


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
