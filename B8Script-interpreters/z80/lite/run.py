"""Run LITE.COM on a tiny model of CP/M 2.2, in the z80 package's emulator.

The model: LITE.COM loads at 0100h, with a file name in the FCB at 005Ch as
the CCP leaves it, and a Disk of files (each a whole number of 128-byte
records, the last padded with ^Z, as CP/M text files are).
BDOS calls modelled: 6 (console out; with E = FFh, a key or 0), 10 (read a
line), 15 (open), 16 (close), 19 (delete), 20 and 21 (read and write a
record), 22 (make), 23 (rename), 26 (set the DMA address), 33 (read the record
of a number), 35 (a file's size in records).

session(lines, ...) types lines at the editor's menu; run(text, keys) runs
one program (G) and returns (output, how it ended, TOS, the cell under TOS).
keys: bytes given out one per key check; a 0 byte means "no key yet". A line
a program reads (n~?) is its characters and a CR in the keys, too.
idle: once the keys are used up, stop after this many more key checks
('waits'), as ref.py stops when it needs a key; None: never.
LiteRef(text, keys) is ref.py (B8Script) given the keys the same way, with
Lite's timing of n? and its new line after a line read.
"""
import os
import sys
import types
import z80

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                '..', '..', 'testing'))
from ref import Ref, NeedKey  # noqa: E402

COM = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'LITE.COM'), 'rb').read()
BDOS = 0xE406                       # where the jump at 0005h goes
MENU = 0x100 + COM.index(bytes([0xED, 0x7B, 6, 0]))     # the menu: its LD SP,(0006h)
LAST = {}                           # the last run's clock cycles, in 'ticks'


class Disk:
    """One CP/M drive, as far as Lite's editor uses it: files by their 11-byte
    name (bytes of whole 128-byte records). maxrecs and maxfiles make a full
    disk and a full directory. open: the files made and not closed. lost: the
    records no longer free because such a file was deleted: its directory
    entry never got its blocks, so CP/M frees them only at a warm boot."""

    def __init__(self, files=None, maxrecs=None, maxfiles=None):
        self.files = {}
        self.maxrecs, self.maxfiles = maxrecs, maxfiles
        self.open, self.lost = set(), 0
        for name, data in (files or {}).items():
            self.put(name, data)

    @staticmethod
    def key(name):
        """'NAME.TYP' as the 11 bytes of an FCB."""
        n, _, t = name.partition('.')
        return (n.ljust(8) + t.ljust(3)).encode('latin1')

    def put(self, name, data):
        data = data if isinstance(data, bytes) else data.encode('latin1')
        self.files[self.key(name)] = bytearray(data + b'\x1a' * (-len(data) % 128))

    def get(self, name):
        """The file's bytes, or None if there is no such file."""
        d = self.files.get(self.key(name))
        return None if d is None else bytes(d)

    def text(self, name):
        """The file's text: up to its first ^Z."""
        d = self.get(name)
        return None if d is None else d.split(b'\x1a')[0].decode('latin1')

    def names(self):
        return sorted((k[:8].decode().rstrip() + '.' + k[8:].decode().rstrip()) for k in self.files)

    def used(self):
        return sum(len(d) // 128 for d in self.files.values()) + self.lost


def session(lines, keys=b'', disk=None, name='PROG.B8S', limit=20_000_000, idle=None, fill=0,
            echo=False, tail=None):
    """Start LITE.COM with `name` on the command line and type `lines` at its
    editor: each is what is typed before Return (bytes). keys are for the key
    checks (BDOS 6), as in run().
    The run ends when the editor asks for a line and none is left ('end'), or
    as run() says. A line read by a program comes from `lines` too; when none
    is left there, it is the keys up to the next CR (no editing keys in it).
    echo: BDOS 10 echoes the line, as CP/M's does; without it, only the CR it
    ends with is printed. fill: the byte the rest of memory starts with (real
    CP/M memory is not cleared). tail: the command tail at 0080h, which CP/M
    makes of what follows LITE; None: a space and the name.
    Returns (output, how it ended, end): end.disk is the disk, end.m the
    machine, and end.tos and end.nos the top two cells of the data stack as
    the last program left them (read when it came back to the menu)."""
    m = z80.Z80Machine()
    mem = bytearray([fill]) * 65536
    mem[0:0x100] = bytes(0x100)
    mem[0x100:0x100 + len(COM)] = COM
    mem[5:8] = bytes([0xC3, BDOS & 255, BDOS >> 8])
    mem[0x5C:0x68] = b'\0' + Disk.key(name)       # the CCP's FCB: the name,
    mem[0x6B] = 6                                 #   a record count it left behind,
    mem[0x6C:0x78] = b'\0' + b' ' * 11            #   and a second, empty name
    t = (' ' + name if tail is None else tail).encode('latin1')
    mem[0x80:0x82 + len(t)] = bytes([len(t)]) + t + b'\0'
    for i, b in enumerate(mem):
        m.memory[i] = b
    disk = disk if disk is not None else Disk()
    lines = list(lines)
    keys = bytearray(keys)
    m.set_breakpoint(BDOS)
    m.set_breakpoint(0)
    m.set_breakpoint(MENU)
    m.sp, m.pc = 0xE3F0, 0x100                     # (the CCP's own small stack)
    m.memory[0xE3F0], m.memory[0xE3F1] = 0, 0      # a RET would be a warm boot
    dma, out, ticks = 0x80, bytearray(), 0
    end = types.SimpleNamespace(m=m, disk=disk, tos=None, nos=None)
    menu = False                                   # the next line is the menu's

    def fcb():
        a = m.de
        return a, bytes(m.memory[a + 1 + i] & 0x7F for i in range(11))

    def recno(a):
        return m.memory[a + 12] * 128 + m.memory[a + 32]

    def step(a):
        m.memory[a + 32] += 1
        if m.memory[a + 32] == 128:
            m.memory[a + 32] = 0
            m.memory[a + 12] += 1

    while True:
        chunk = min(limit - ticks, 1 << 30)     # (the emulator's count is 32 bits)
        m.ticks_to_stop = chunk
        m.run()
        ticks += chunk - m.ticks_to_stop
        if ticks >= limit:
            how = 'timeout'
            break
        if m.pc == 0:
            how = 'boot'                # a warm boot: back to CP/M
            break
        if m.pc == MENU:                # back at the menu: HL is TOS, and the
            sp = m.sp                   # rest of the data stack is still there
            end.tos, end.nos = m.hl, m.memory[sp] | m.memory[sp + 1] << 8
            menu = True
            m.step_over_breakpoint()
            continue
        if m.pc != BDOS:                # the emulator's run also stops at the
            continue                    # end of each frame: carry on
        c = m.c
        if c == 6 and m.e == 0xFF:
            if not keys and idle is not None:
                idle -= 1
                if idle < 0:
                    how = 'waits'
                    break
            m.a = keys.pop(0) if keys else 0
        elif c == 6:
            out.append(m.e)
        elif c == 10:
            if lines:
                ln = lines.pop(0)
            elif 13 in keys and not menu:
                ln = bytes(keys[:keys.index(13)])
                del keys[:len(ln) + 1]
            else:
                how = 'end' if menu or idle is None else 'waits'
                break
            menu = False
            if ln == b'\x03':           # Ctrl-C on an empty line: BDOS 10 itself
                how = 'boot'            # leaves to CP/M
                break
            ln = ln[:m.memory[m.de]]
            m.memory[m.de + 1] = len(ln)
            for i, b in enumerate(ln):
                m.memory[m.de + 2 + i] = b
            out += (ln if echo else b'') + b'\r'
        elif c == 15:                   # open
            a, k = fcb()
            m.a = 0 if k in disk.files else 0xFF
        elif c == 16:                   # close
            a, k = fcb()
            m.a = 0 if k in disk.files else 0xFF
            disk.open.discard(k)
        elif c == 19:                   # delete
            a, k = fcb()
            if k in disk.open:
                disk.lost += len(disk.files[k]) // 128
                disk.open.remove(k)
            m.a = 0 if disk.files.pop(k, None) is not None else 0xFF
        elif c == 20:                   # read the next record
            a, k = fcb()
            d = disk.files.get(k, b'')
            r = recno(a)
            if r * 128 < len(d):
                for i, b in enumerate(d[r * 128:r * 128 + 128]):
                    m.memory[dma + i] = b
                step(a)
                m.a = 0
            else:
                m.a = 1
        elif c == 21:                   # write the next record
            a, k = fcb()
            r = recno(a)
            if k not in disk.files:     # never made: real CP/M would write to
                how = 'wrote to a file that was never made'     # blocks it does not own
                break
            if disk.maxrecs is not None and disk.used() >= disk.maxrecs and r * 128 >= len(disk.files[k]):
                m.a = 2                 # the disk is full
            else:
                d = disk.files[k]
                d[r * 128:r * 128 + 128] = bytes(m.memory[dma + i] for i in range(128))
                step(a)
                m.a = 0
        elif c == 22:                   # make
            a, k = fcb()
            assert k not in disk.files, 'make: the file is there already'
            if disk.maxfiles is not None and len(disk.files) >= disk.maxfiles:
                m.a = 0xFF              # the directory is full
            else:
                disk.files[k] = bytearray()
                disk.open.add(k)
                m.a = 0
        elif c == 23:                   # rename: the new name is at FCB + 16
            a, k = fcb()
            new = bytes(m.memory[a + 17 + i] & 0x7F for i in range(11))
            assert new not in disk.files, 'rename: the new name is there already'
            m.a = 0 if k in disk.files else 0xFF
            if k in disk.files:
                disk.files[new] = disk.files.pop(k)
        elif c == 26:
            dma = m.de
        elif c in (33, 35):             # the record number is at FCB + 33, 3 bytes
            a, k = fcb()
            d = disk.files.get(k, b'')
            if c == 35:
                n = len(d) // 128
                for i in range(3):
                    m.memory[a + 33 + i] = n >> 8 * i & 255
                m.a = 0 if k in disk.files else 0xFF
            else:
                r = m.memory[a + 33] | m.memory[a + 34] << 8 | m.memory[a + 35] << 16
                rec = d[r * 128:r * 128 + 128]
                for i, b in enumerate(rec):
                    m.memory[dma + i] = b
                m.a = 0 if rec else 1
        else:
            how = 'BDOS %d' % c
            break
        m.bc = m.de = m.hl = 0xA5A5     # a real BDOS call keeps none of BC, DE and HL
        if c >= 15:                     # a file call's answer is in HL too
            m.hl = m.a
        sp = m.sp                       # return from the BDOS call
        m.pc = m.memory[sp] | m.memory[sp + 1] << 8
        m.sp = sp + 2
    LAST['ticks'] = ticks
    return out.decode('latin1'), how, end


def run(text, keys=b'', limit=20_000_000, idle=None, echo=False, disk=None, tail=None):
    """Run the program `text`: it is the file on the command line, and G is
    typed at the menu. Returns (its output, how it ended, TOS, the cell
    under TOS); the output starts after the new line that follows the G. disk and
    tail: a Disk with the program's files, and the command tail."""
    disk = disk or Disk()
    disk.put('PROG.B8S', text)
    out, how, end = session([b'G'], keys, disk, limit=limit, idle=idle, echo=echo, tail=tail)
    start = 'G\r\n' if echo else '\r\n'
    out = out[len(start):] if out.startswith(start) else out
    return out, how, end.tos or 0, end.nos or 0


class LiteRef(Ref):
    """ref.py with the keys given as Lite takes them, and the peak depths of
    the return stack (peak) and the data stack (dpeak) kept.
    0? looks until a key that is not 0 comes, as Lite's does. n? is timed as
    Lite times it: every ms of the wait is one look, so the key of the i-th
    look leaves n - i + 1 on top, and n looks with no key leave 0 0. A line
    for n~? is its characters and a CR in the keys; a new line is printed
    after it, as Lite prints one. idle is as run()'s. brk: a variable's
    letter; while it isn't 0, a Ctrl-C next in the keys is found by the break
    polls (B8Script's; Lite has none), as if pressed while the program runs."""

    def __init__(self, prog, keys, idle=None, brk=None):
        super().__init__(prog, filepad=True)       # a CP/M file: ^Z-padded
        self.lk = bytearray(keys)
        self.idle = idle
        self.wait0 = False
        self.peak = self.dpeak = 0
        self.brk = brk and self.let + 2 * (ord(brk) - 0x41)

    def look(self):                                 # the break polls
        return self.lk.pop(0) if self.brk and self.lk[:1] == b'\x03' and self.r(self.brk) else 0

    def key_cmd(self):
        self.wait0 = bool(self.ds) and self.ds[-1] == 0
        return super().key_cmd()

    def getk(self, typed=True):
        while self.lk:
            k = self.lk.pop(0)
            if k == 3:
                self.ctlc()                         # ends the run: [1 is unset
                return None
            if k or not self.wait0 or self.ev[3]:       # the idle event runs at each look
                return k
        if self.idle is not None:                   # no more keys
            self.idle -= 1
            if self.idle < 0:
                raise NeedKey
        return 0

    def timed_wait(self, n, k):
        rest = n
        while not k:
            rest -= 1
            if not rest:
                break
            k = self.getk(typed=False)
        self.push(k)
        self.push(rest)

    def readline(self, n):
        line = super().readline(n)
        self.out += b'\r\n'
        return line

    def step(self):
        super().step()
        self.peak = max(self.peak, len(self.rs))
        self.dpeak = max(self.dpeak, len(self.ds))
