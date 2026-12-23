"""Check the web player's Lite machine, lite.js, under Node (22 or so).

    python3 web/test_lite.py            all of it (a few minutes)
    python3 web/test_lite.py --quick    without the programs in lite/

It needs the z80 package (pip install z80), as Lite's own tests do.

1. The CPU: every instruction lite.js has, from random states, against the z80
   package: the registers, the flags Lite can see (S, Z, P/V and C), memory and
   the clock cycles. And LITE.COM meets no instruction that it hasn't.
2. The model: Lite's own tests (tests.py and edtests.py in
   B8Script-interpreters/z80/lite/) with every session run twice, on run.py and
   on lite.js. The two must print the same, end the same way, and leave the same
   disk, the same top of the stack and the same clock count. The tests' own
   checks are then made on lite.js's answers.
3. The keyboard: Backspace, DEL, ^X, ^U, ^R and ^C on a line, as CP/M 2.2 shows
   them, and what stops the machine.
4. Every program in lite/, with corpus.py's keys, on both in the same way.
"""
import base64
import contextlib
import io
import json
import os
import random
import runpy
import subprocess
import sys
import types
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
LITE = os.path.join(HERE, '..', 'B8Script-interpreters', 'z80', 'lite')
sys.path.insert(0, LITE)
import z80  # noqa: E402
import run as model  # noqa: E402

model_session = model.session           # run.py's own, before it is replaced below
b64 = lambda b: base64.b64encode(bytes(b)).decode()     # noqa: E731
un64 = base64.b64decode


class Node:
    """lite_run.js, kept running: one job in, one answer out."""
    def __init__(self):
        self.p = subprocess.Popen(['node', os.path.join(HERE, 'lite_run.js')], text=True,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def ask(self, job):
        self.p.stdin.write(json.dumps(job) + '\n')
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())

    def close(self):
        self.p.stdin.close()
        self.p.wait()


node = None
bad = 0


def ask(job):
    global node
    node = node or Node()
    return node.ask(job)


def chk(what, got, want):
    global bad
    if got != want:
        bad += 1
        print(f'BAD {what}\n   got  {str(got)[:300]}\n   want {str(want)[:300]}')


# ---- 2 and 4: a session on both ---------------------------------------------
sessions = 0


def both(lines, keys=b'', disk=None, name='PROG.B8S', limit=20_000_000, idle=None, fill=0, echo=False):
    """run.py's session(), run on lite.js, and checked against run.py's."""
    global sessions
    sessions += 1
    lines = list(lines)
    disk = disk if disk is not None else model.Disk()
    for d in disk.files.values():       # whole records, on both (one of edtests.py's files is a byte short)
        d += b'\x1a' * (-len(d) % 128)
    job = dict(com=b64(model.COM), name=name, lines=[b64(x) for x in lines], keys=b64(keys), limit=limit,
               idle=idle, fill=fill, echo=echo,
               disk=dict(maxrecs=disk.maxrecs, maxfiles=disk.maxfiles, files=[
                   (k[:8].decode('latin1').rstrip() + '.' + k[8:].decode('latin1').rstrip(), b64(d))
                   for k, d in disk.files.items()]))
    js = ask(job)
    out, how, end = model_session(lines, keys, disk, name, limit, idle, fill, echo)
    what = f'session {sessions}: {lines[:4]} '
    jsout = un64(js['out']).decode('latin1')
    if how != 'timeout':                # (the two stop at different places in the same loop)
        chk(what + 'output', jsout, out)
        # run.py steps over the menu's first instruction (20 cycles) without counting it
        chk(what + 'clock cycles', js['t'] - 20 * js['menus'], model.LAST['ticks'])
        chk(what + 'stack', (js['tos'], js['nos'], js['sp']), (end.tos, end.nos, end.m.sp))
    chk(what + 'how it ended', js['how'], how)
    files = {k.encode('latin1'): bytearray(un64(d)) for k, d in js['files']}
    chk(what + 'disk', (files, js['lost'], js['open']),
        (disk.files, disk.lost, [k.decode('latin1') for k in disk.open]))
    # the answer the caller sees is lite.js's
    disk.files = files
    m = types.SimpleNamespace(sp=js['sp'], memory=un64(js['mem']))
    model.LAST['ticks'] = js['t'] - 20 * js['menus']
    return jsout, js['how'], types.SimpleNamespace(m=m, disk=disk, tos=js['tos'], nos=js['nos'])


def own_tests(name):
    """Run Lite's own test file with both() in place of run.py's session()."""
    global bad, sessions
    sessions = 0
    text = io.StringIO()
    model.session = both
    code = 0
    try:
        with contextlib.redirect_stdout(text):
            runpy.run_path(os.path.join(LITE, name))
    except SystemExit as e:
        code = e.code
    model.session = model_session
    said = text.getvalue().splitlines()
    if code or any(s.startswith('BAD ') for s in said):
        bad += 1
        print('\n'.join(said))
    print(f'{name}: {sessions} sessions on both. It says: {[s for s in said if "cases:" in s][0]}')


# ---- 1: the CPU ---------------------------------------------------------------
def covered():
    """The instructions lite.js has: it is asked about every one there is."""
    codes = [[a, 3, 0x51] for a in range(256) if a not in (0xCB, 0xDD, 0xED, 0xFD)]
    codes += [[p, a, 3, 0x51] for p in (0xCB, 0xDD, 0xED, 0xFD) for a in range(256)]
    has = ask({'cpu': [[[1, 2, 0x60, 4, 0x70, 6, 7, 0, 0x8000, 0x8100, 0x9000], c] for c in codes]})
    return [c for c, h in zip(codes, has) if h]


def cpu_tests():
    rnd = random.Random(1)
    codes = covered()
    edge = [0, 1, 0x7F, 0x80, 0x81, 0xFF]
    cases = []
    for c in codes:
        for _ in range(20):
            s = [rnd.choice(edge) if rnd.random() < .5 else rnd.randrange(256) for _ in range(8)]
            s[7] &= 0xC5                                    # S, Z, P/V and C
            if (c[0] & 0xC7) in (0x46, 0x86) or c[0] in (0x34, 0x35, 0x36) or c[0] & 0xF8 == 0x70:
                s[4] = 0x70                                 # (HL): not on the instruction itself
            s += [0x8000 + rnd.randrange(0x4000) for _ in range(3)]
            code = [c[0]] + ([c[1]] if c[0] in (0xCB, 0xDD, 0xED, 0xFD) else [])
            cases.append([s, code + [rnd.randrange(0xF0), rnd.randrange(256)]])    # (never a jump to itself)
    pattern = bytes((i * 7 + (i >> 8) * 13) & 255 for i in range(65536))
    for i in range(0, len(cases), 500):
        for (s, code), js in zip(cases[i:i + 500], ask({'cpu': cases[i:i + 500]})):
            m = z80.Z80Machine()
            mem = bytearray(pattern)
            mem[0x4000:0x4000 + len(code)] = bytes(code)
            m.set_memory_block(0, bytes(mem))
            m.b, m.c, m.d, m.e, m.h, m.l, m.a, m.f = s[:8]
            m.ix, m.iy, m.sp, m.pc = s[8:] + [0x4000]
            m.set_breakpoint(js[0][-1])                     # one instruction: up to where lite.js went
            m.ticks_to_stop = 1000
            m.run()
            t = 1000 - m.ticks_to_stop
            now = bytes(m.memory)
            changed = [[a, now[a]] for a in range(65536) if now[a] != mem[a]] if now != bytes(mem) else []
            f = m.f & 0xC5
            regs = [m.b, m.c, m.d, m.e, m.h, m.l, m.a, f, m.ix, m.iy, m.sp, m.pc]
            chk(f'{bytes(code).hex()} from {s}', js, [regs, t, changed])
    print(f'CPU: {len(codes)} instructions, {len(cases)} cases against the z80 package')


# ---- 3: the keyboard, and what stops the machine --------------------------------
def typed(keys, prog='', name='P.B8S'):
    j = ask(dict(type=b64(keys), com=b64(model.COM), name=name, 
                 disk=dict(files=[(name, b64(prog.encode()))] if prog else [])))
    return un64(j['out']).decode('latin1'), j['how'], {k: un64(d) for k, d in j['files']}


def keyboard_tests():
    start = typed(b'')[0]
    def t(what, keys, want, how='wait', prog=''):       # noqa: E306
        out, h, _ = typed(keys, prog)
        chk(what, (out[len(start):], h), (want, how))
    bs = '\b \b'
    t('a line, and the menu asks again', b'I\r5#\r\r', 'I\r\n5#\r\n\r\n')
    t('Backspace', b'IX\b', 'IX' + bs)
    t('Backspace on an empty line does nothing', b'\bI', 'I')
    t('Backspace over a control character takes two columns', b'I\x01\b', 'I^A' + bs * 2)
    t('Backspace over a tab goes back to where it started', b'ab\t\b', 'ab      ' + bs * 6)
    t('DEL shows what it takes out', b'IX\x7f', 'IXX')
    t('^X wipes the line', b'abc\x18I', 'abc' + bs * 3 + 'I')
    t('^U starts a new line', b'abc\x15I', 'abc#\r\nI')
    t('^R shows the line again', b'abc\x7f\x12', 'abcc#\r\nab')
    t('^C at the start of a line leaves', b'\x03', '^C', 'cpm')
    t('^C later in a line is only a character', b'I\x03', 'I^C')
    out, how, files = typed(b'I\r5#\b\b7#\r\rW\r')
    chk('an edited line is what goes in the file', files['P       B8S'].split(b'\x1a')[0], b'7#\r\n')
    t('a program that calls code with DAA in it: the machine stops and says so', b'G\r', 'G\r\n',
      "a Z80 instruction this page doesn't have (27h at C000h)", '39 49152. 49152` ')
    t('... and a CP/M call Lite never makes', b'G\r', 'G\r\n',
      "a CP/M call this page doesn't have (BDOS 0)", '14 49152. 0 49153. 205 49154. 5 49155. 0 49156. 49152` ')
    print('keyboard: done')


# ---- 4: the programs --------------------------------------------------------------
def program(job):
    import corpus
    global bad
    bad = 0
    name, text, k = job
    out, how, _ = both([b'G'], k, model.Disk({'PROG.B8S': text}), limit=20_000_000_000, idle=corpus.IDLE, echo=True)
    return bad, f'{name}: keys {k.lstrip(bytes(1))[:14]!r}: {len(out)} bytes out, ended {how!r}'


def program_tests():
    global bad
    import corpus
    keys, jobs = corpus.keys(), []
    for name in corpus.rewrites():
        text = open(os.path.join(corpus.LITEDIR, name), 'rb').read()
        jobs += [(name, text, k) for k in keys.get(name, [b''])]
    jobs.sort(key=lambda j: -len(j[2]))             # the longest first, so that they run side by side
    with ProcessPoolExecutor() as pool:
        for n, line in pool.map(program, jobs):
            bad += n
            print(('BAD ' if n else 'same ') + line, flush=True)
    print(f'programs: {len(corpus.rewrites())}, {len(jobs)} runs on both')


if __name__ == '__main__':
    cpu_tests()
    own_tests('tests.py')
    own_tests('edtests.py')
    keyboard_tests()
    node.close()
    node = None
    if '--quick' not in sys.argv:
        program_tests()
    print(f'bad: {bad}')
    sys.exit(1 if bad else 0)
