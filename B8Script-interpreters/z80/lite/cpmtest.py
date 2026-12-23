"""Run a few B8S Lite programs on real CP/M 2.2, in z80pack's cpmsim.

The cases are small programs, and rewrites from lite/ (top level). Uses cpmsim.py's pty driver (B8Script-interpreters/testing): drive A is the
CP/M boot disk, LITE.COM goes on B, the programs on C, and each is started as
B:LITE Tn.B8S from C> and run with G and Return at Lite's menu. Keys are
typed while it runs. When nothing has been printed for 2 seconds, a Ctrl-C is
typed: on an empty line at the menu it leaves to CP/M. Each output must
equal run.py's (the model tests.py uses), and the run must end back at C>.

Needs z80pack built and cpmtools, as cpmsim.py says; set Z80PACK to the
z80pack folder. Then: python3 cpmtest.py
"""
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'testing'))
import cpmsim  # noqa: E402
from run import run  # noqa: E402


def nest(n, inner):
    return '1(' * n + inner + '0)' * n


# (program, keys typed one at a time 0.3 s apart once it has started)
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
    ('[K0 1(;1?;:0=)] K\' K\' K\' "no"$', b'Hi\x03'),
    ('0?\' 0?\' 0?\' "no"$', b'Hi\x03'),
    ('32767 1/#" "$#" "$3 5/#" "$#" "$1234 10/#" "$#', b''),
    ('"a"$ 1( 1?;; 1) "no"$', b'\x03'),
]


def lite(name):
    return open(os.path.join(HERE, '..', '..', '..', 'lite', name), 'rb').read().decode('latin1')


# The rewrites in lite/. The games never end: a Ctrl-C while they wait for a key ends them.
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
    (lite('games/tweet280/CHOMP.B8S'), b'4711213141'),
]


def main():
    zp = cpmsim.ZP
    shutil.copy(os.path.join(zp, 'disks', 'library', 'cpm22-1.dsk'), os.path.join(zp, 'disks', 'drivea.dsk'))
    cpmsim.put(cpmsim.blank('driveb.dsk'), 'LITE.COM', open(os.path.join(HERE, 'LITE.COM'), 'rb').read())
    c = cpmsim.blank('drivec.dsk')
    for i, (text, _) in enumerate(CASES):
        cpmsim.put(c, f'T{i}.B8S', text.encode('latin1'))
    sim = cpmsim.Sim(False)
    bad = 0
    for i, (text, keys) in enumerate(CASES):
        cmd = f'B:LITE T{i}.B8S\r'.encode()
        mark = len(sim.out)
        sim.type(cmd)
        sim.until(cmd + b'\r\n', 10, mark)       # the CCP echoes the CR, then CR LF
        mark = sim.out.index(cmd + b'\r\n', mark) + len(cmd) + 2
        sim.type(b'G\r')                         # G and Return at the menu: run it
        sim.until(b'G\r\n', 10, mark)            # BDOS 10 echoes the G and the CR; Lite adds the LF
        start = sim.out.index(b'G\r\n', mark) + 3
        for k in keys:
            time.sleep(0.3)
            sim.pump(0.05)
            sim.type(bytes([k]))
        sim.settle(2, 600)                       # the program ends at the menu, with no sign
        sim.type(b'\x03')                        # Ctrl-C on an empty line there: back to CP/M
        ended = sim.until(b'\r\nC>', 600, start) or sim.until(b'C>', 1, start)
        got = bytes(sim.out[start:])
        got = got[:got.rfind(b'C>')] if ended else got
        want = run(text, keys, limit=20_000_000_000)[0].encode('latin1')
        # the CCP starts its prompt on a new line: CR LF, unless the output ended with one
        ok = ended and got in (want, want + b'\r\n')
        bad += not ok
        print(('ok  ' if ok else 'BAD ') + f'T{i} {text[:40]!r:44} {got[-50:]!r}')
    sim.close()
    print('bad:', bad)
    return bad


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
