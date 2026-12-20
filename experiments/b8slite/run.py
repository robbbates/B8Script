"""Run LITE.COM on a tiny model of CP/M 2.2, in the z80 package's emulator.

The model: LITE.COM loads at 0100h; the program text is the one file, opened
through the FCB at 005Ch (its last record padded with ^Z, as CP/M does).
BDOS calls modelled: 6 (console out; with E = FFh, a key or 0), 15 (open),
20 (read a record), 26 (set the DMA address). A jump to 0000h (warm boot,
which the NUL at the program's end does) ends the run.

run(text, keys) returns (output, how it ended, TOS, the cell under TOS).
keys: bytes given out one per key check; a 0 byte means "no key yet".
idle: once the keys are used up, stop after this many more key checks
('waits'), as ref.py stops when it needs a key; None: never.
LiteRef(text, keys) is ref.py (B8Script) given the keys the same way.
"""
import os
import sys
import z80

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                '..', '..', 'B8Script-interpreters', 'testing'))
from ref import Ref  # noqa: E402

COM = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'LITE.COM'), 'rb').read()
BDOS = 0xE406                       # where the jump at 0005h goes
LAST = {}                           # the last run's clock cycles, in 'ticks'


def run(text, keys=b'', limit=20_000_000, idle=None):
    m = z80.Z80Machine()
    mem = bytearray(65536)
    mem[0x100:0x100 + len(COM)] = COM
    mem[5:8] = bytes([0xC3, BDOS & 255, BDOS >> 8])
    mem[0x5C:0x68] = b'\0PROG    B8S'
    for i, b in enumerate(mem):
        m.memory[i] = b
    data = text.encode('latin1')
    data += b'\x1a' * (-len(data) % 128)
    recs = [data[i:i + 128] for i in range(0, len(data), 128)]
    keys = bytearray(keys)
    m.set_breakpoint(BDOS)
    m.set_breakpoint(0)
    m.sp, m.pc = 0xE400, 0x100
    dma, rec, out, ticks = 0x80, 0, bytearray(), 0
    while True:
        chunk = min(limit - ticks, 1 << 30)     # (the emulator's count is 32 bits)
        m.ticks_to_stop = chunk
        m.run()
        ticks += chunk - m.ticks_to_stop
        if ticks >= limit:
            how = 'timeout'
            break
        if m.pc == 0:
            how = 'end'
            break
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
        elif c == 15:
            m.a = 0
        elif c == 26:
            dma = m.de
        elif c == 20:
            if rec < len(recs):
                for i, b in enumerate(recs[rec]):
                    m.memory[dma + i] = b
                rec += 1
                m.a = 0
            else:
                m.a = 1
        else:
            how = 'BDOS %d' % c
            break
        sp = m.sp                   # return from the BDOS call
        m.pc = m.memory[sp] | m.memory[sp + 1] << 8
        m.sp = sp + 2
    sp = m.sp + 2                   # (RST 0 pushed a return address)
    LAST['ticks'] = ticks
    return out.decode('latin1'), how, m.hl, m.memory[sp] | m.memory[sp + 1] << 8


class LiteRef(Ref):
    """ref.py with the keys given as Lite takes them, and the peak depth of
    the return stack kept. 0? looks until a key that is not 0 comes, as the
    README's K word does on Lite: Lite has no 0?, but the originals that
    corpus.py --run checks the rewrites against use it."""

    def __init__(self, prog, keys):
        super().__init__(prog, filepad=True)       # a CP/M file: ^Z-padded
        self.lk = list(keys)
        self.wait0 = False
        self.peak = 0

    def look(self):
        return 0                                    # the break polls

    def key_cmd(self):
        self.wait0 = bool(self.ds) and self.ds[-1] == 0
        return super().key_cmd()

    def getk(self, typed=True):
        while self.lk:
            k = self.lk.pop(0)
            if k == 3:
                self.ctlc()                         # ends the run: [1 is unset
                return None
            if k or not self.wait0:
                return k
        return 0                                    # no more keys

    def step(self):
        super().step()
        self.peak = max(self.peak, len(self.rs))
