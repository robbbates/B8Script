"""A model of a CompactFlash card in 8-bit IDE mode, as notes/storage.md has it.

Eight registers, from the card's base:

    r  read            write
    0  data            data
    1  error           features
    2  sector count    sector count
    3  LBA 0-7         LBA 0-7
    4  LBA 8-15        LBA 8-15
    5  LBA 16-23       LBA 16-23
    6  LBA 24-27, E0h  LBA 24-27, with E0h: LBA mode, drive 0
    7  status          command

Status bits: BSY 80h, DRDY 40h, DRQ 08h, ERR 01h.

The commands the kits use, and nothing else:
    EFh with features 01h  8-bit mode (any other feature: ERR, ABRT)
    20h                    read one sector
    30h                    write one sector
Any other command ends with ERR and ABRT (04h) in the error register.

A sector past the end (n >= sectors) ends with ERR and IDNF (10h).

BSY: the card starts busy, as after power-up, and a command keeps it busy, for
`busy` reads of the status register each time (and a write keeps it busy as
long again once its 512th byte is in), so a kit that doesn't wait for it
reads BSY and is caught. While BSY is set the
other registers are not to be touched: a kit that reads or writes them then
is breaking the protocol, and so is one that moves data with DRQ clear, or
before 8-bit mode is set, or asks for more than one sector, or isn't in LBA
mode. Each is noted in `faults`; a correct kit leaves it empty.

The card's image is `image`, a dict of sector number to 512 bytes. A sector
that was never written reads as 512 copies of `fill`.

`read(r)` and `write(r, v)` are the register accesses, with r from 0 to 7.
Each harness maps its own addresses or ports onto them.
"""

BSY, DRDY, DRQ, ERR = 0x80, 0x40, 0x08, 0x01
ABRT, IDNF = 0x04, 0x10
SECTOR = 512


class Card:
    def __init__(self, sectors=1024, fill=0xE5, busy=2):
        self.sectors = sectors      # how many the card holds: 0 to sectors-1
        self.fill = fill            # what a never-written sector reads as
        self.busy = busy            # status reads that see BSY after a command
        self.image = {}             # sector number -> bytes(512)
        self.regs = [0] * 8         # what was last written to 1-6 (7 is the command)
        self.error = 0
        self.status = BSY           # busy at power-up
        self.left = busy            # status reads still to see BSY
        self.after = None           # what happens when BSY clears
        self.eight = False          # 8-bit mode is set
        self.buf = bytearray()      # the sector being moved
        self.pos = 0                # how far through it
        self.dir = None             # 'in' (the host reads), 'out' (the host writes) or None
        self.faults = []            # protocol mistakes the host made
        self.commands = []          # (command, sector) for each command given
        self.reads = self.writes = 0   # register accesses, for counting

    # --- the host's side -------------------------------------------------

    def read(self, r):
        self.reads += 1
        r &= 7
        if r == 7:
            return self.read_status()
        if self.status & BSY:
            self.fault('register %d read while BSY' % r)
        if r == 0:
            return self.read_data()
        if r == 1:
            return self.error
        return self.regs[r]

    def write(self, r, v):
        self.writes += 1
        r &= 7
        v &= 0xFF
        if self.status & BSY:
            self.fault('register %d written while BSY' % r)
            return
        if r == 0:
            self.write_data(v)
        elif r == 7:
            self.command(v)
        else:
            self.regs[r] = v

    # --- inside the card -------------------------------------------------

    def fault(self, what):
        self.faults.append(what)

    def lba(self):
        r = self.regs
        return r[3] | r[4] << 8 | r[5] << 16 | (r[6] & 0x0F) << 24

    def read_status(self):
        if self.status & BSY:
            if self.left > 0:
                self.left -= 1
                return self.status
            self.status &= ~BSY
            self.status |= DRDY
            if self.after:
                self.after()
                self.after = None
        return self.status

    def go_busy(self, then):
        """BSY for the next `busy` status reads, then `then` runs."""
        self.status = BSY
        self.left = self.busy
        self.after = then

    def fail(self, why):
        self.error = why
        self.status = DRDY | ERR
        self.dir = None

    def command(self, c):
        n = self.lba()
        self.commands.append((c, n))
        self.error = 0
        self.dir = None
        if c == 0xEF:
            def done():
                if self.regs[1] == 0x01:
                    self.eight = True
                    self.status = DRDY
                else:
                    self.fail(ABRT)
            self.go_busy(done)
            return
        if c not in (0x20, 0x30):
            self.go_busy(lambda: self.fail(ABRT))
            return
        if self.regs[2] != 1:
            self.fault('sector count %d, not 1' % self.regs[2])
        if self.regs[6] & 0xF0 != 0xE0:
            self.fault('drive/head register %02Xh: not LBA mode, drive 0' % self.regs[6])
        if not self.eight:
            self.fault('a data command before 8-bit mode')

        def done():
            if n >= self.sectors:
                self.fail(IDNF)
                return
            self.pos = 0
            if c == 0x20:
                self.buf = bytearray(self.image.get(n, bytes([self.fill]) * SECTOR))
                self.dir = 'in'
            else:
                self.buf = bytearray(SECTOR)
                self.dir = 'out'
                self.target = n
            self.status = DRDY | DRQ
        self.go_busy(done)

    def read_data(self):
        if self.dir != 'in' or not self.status & DRQ:
            self.fault('data read with DRQ clear')
            return 0xFF
        v = self.buf[self.pos]
        self.pos += 1
        if self.pos == SECTOR:
            self.dir = None
            self.status = DRDY
        return v

    def write_data(self, v):
        if self.dir != 'out' or not self.status & DRQ:
            self.fault('data written with DRQ clear')
            return
        self.buf[self.pos] = v
        self.pos += 1
        if self.pos == SECTOR:
            self.dir = None
            n, data = self.target, bytes(self.buf)

            def done():
                self.image[n] = data
                self.status = DRDY
            self.go_busy(done)

    # --- for the tests ---------------------------------------------------

    def sector(self, n):
        """What sector n holds now."""
        return self.image.get(n, bytes([self.fill]) * SECTOR)


if __name__ == '__main__':
    # The model on its own: the protocol by hand, as a kit does it.
    c = Card(sectors=8, busy=1)

    def wait():
        while c.read(7) & BSY:
            pass
        return c.read(7)

    def setup(n, cmd):
        wait()
        c.write(1, 1); c.write(2, 1)
        c.write(3, n & 255); c.write(4, n >> 8); c.write(5, 0); c.write(6, 0xE0)
        c.write(7, cmd)
        return wait()

    assert setup(0, 0xEF) & ERR == 0
    s = setup(3, 0x30)
    assert s & DRQ
    for i in range(SECTOR):
        c.write(0, i * 7)
    assert wait() & ERR == 0
    assert c.sector(3) == bytes(i * 7 & 255 for i in range(SECTOR))
    assert setup(3, 0x20) & DRQ
    assert bytes(c.read(0) for _ in range(SECTOR)) == c.sector(3)
    assert setup(5, 0x20) & DRQ
    assert bytes(c.read(0) for _ in range(SECTOR)) == bytes([0xE5]) * SECTOR
    s = setup(8, 0x20)
    assert s & ERR and c.read(1) == IDNF
    assert not c.faults, c.faults
    c.read(0)
    assert c.faults == ['data read with DRQ clear']
    print('cfmodel: ok')
