"""Reference B8Script interpreter, written from docs/b8script.md (2026-11-24).

Used only to produce expected output for the test suite. It models memory, the
letter cells (packed layout: A at LET, a at LET+64), the heap pointer (a cell
of the interpreter's own, in the letter page), the line buffer, and console
input as a byte queue.

With checked=True it behaves as a checked build: variables start at 0, words
start undefined, and every error in the spec's table stops the program with
the full report (see report() for what the stack lines show), or with
short=True the short one: CR LF, the letter and the place as a byte offset.

The events (the spec's "Events"):
    [d body]   gives the routine to event d (0-3); [d] clears it
    [0  error  a checked build's error (not a break): the stacks are cleared, then
               ( addr code -- ) pushed, the code (the error's letter) on top.
               Its ] ends the program (running [2). It stays set when it fires,
               but an error in its own text (its body, up to its ]) doesn't fire it
    [1  break  Ctrl-C, at the break poll or while ? waits. Leaves ( -- f ):
               0 ends the program (running [2), else it carries on
    [2  end    every ending: the end of the text, \\ at the top level, a stop
               by Ctrl-C, a stop by an error (after the report). Run with
               both stacks cleared; [1 and [2 are cleared, so a Ctrl-C during
               it stops at once. Its ] ends the program
    [3  idle   while 0? waits with no key; its ] goes back to the ?
While [1 or [3 runs, its own cell is cleared: the event behaves as if it were
unset, and the cell is put back when the body returns. An unchecked build
accepts [0 and never runs it. [4 to [9 are reserved: a checked build stops
with W; an unchecked one takes them as [ and a space.

The model of the keyboard (what the builds do, and what the harnesses give):
 - `timed` is a list of (n, keys), as the harnesses take it: the keys are
   pressed once n characters have been printed, and the next look at the
   keyboard finds them, one per look.
 - A look happens at each break poll (a word call, a block entered, a true
   ")", "{"; the builds poll at only one in 256 of these, so a test must not
   depend on exactly when a key is seen) and at each key read by ?.
 - A key from a poll other than Ctrl-C is held for the next ?, the newest
   winning. ? takes the held key first, then pressed keys, then typed input.
 - Ctrl-C with [1 unset stops the program. With [1 set, the build waits
   about 250 ms for one more key: a second Ctrl-C stops it; any other key is
   held. Typed input counts as that key (the harnesses give a typed key to a
   tight loop of looks). Then [1 runs.
 - [1 seen while ? waits abandons the ?, and the ? runs again when the body
   returns true, with its count (a line read starts again, empty).
 - n? (n > 0) leaves ( key rest ). The model has a clock in ms that only n?
   moves: a key found at once (held, pressed or typed) leaves rest = n and
   takes no time, as in every build a key that comes in the wait's first
   millisecond does; with none, the wait runs the clock on by n and leaves
   0 0. keys_at, a list of (ms, keys), presses keys when the clock gets to
   ms: a wait that reaches one ends there and leaves the time that was left.
   until stops the run when the clock reaches it (for the frame tests).
Endings: NUL, \\ with no closer, a stop by Ctrl-C, an error. NeedKey (0? or a
line read with no more scripted input, and no idle routine) is not an ending:
the run stops there, as the harnesses stop a build that waits for input.

At the start of a run the heap limit (the first address the heap may not
reach) is written in the first heap cell, without moving the heap top, so
that 0_@ reads it, and beside it the version-and-flags cell (0_2+@): the
version in the high byte, then the CPU (bits 4-7), the sub ID (bits 1-3) and
the checked bit (bit 0). This model's CPU and sub ID are 0 unless a test
gives the cell's whole value (vcell), as the runners do with the build's.
"""
import sys

CR = 13


class NeedKey(Exception):
    """0? (or a line read) found no more scripted input: the test ends here."""


class End(Exception):
    """The program ends: [2 runs if it is set."""


class Budget(Exception):
    """The step budget ran out."""


class TimeUp(Budget):
    """The model's clock reached until: the run stops there."""


# Where a body returns to: three NUL bytes the model keeps below the letter
# page (the builds have them in their image). Only their being NUL matters.
STUB_BRK, STUB_IDLE, STUB_END = 0x0010, 0x0011, 0x0012


class Err(Exception):
    """A checked build's error: the letter and the address of the place."""
    def __init__(self, code, place):
        self.code, self.place = code, place


VERSION = 0                    # the spec's version count: 0 is 1.0

DS_MAX, RS_MAX = 250, 120      # only so that a runaway test ends: the real
                               # sizes differ from build to build


class Ref:
    def __init__(self, prog, inp=b'', prog_at=0x9000, let=0x8000, linebuf=0x8100,
                 heaplim=0xE000, retbyte=0xC9, cpm=False, checked=False, filepad=None, timed=(),
                 vcell=None, short=False, keys_at=(), until=None):
        self.m = bytearray(65536)
        self.pad = cpm if filepad is None else filepad
        if self.pad:
            # the program is a CP/M file: its last record is padded with ^Z,
            # and the NUL goes after the last record (control characters are
            # ignored, so only the heap's first address can show it; a
            # report's text line ends at the first ^Z, as the CP/M runners'
            # does. The CP/M editor's loader ends the text there instead.)
            prog = prog + b'\x1a' * (-len(prog) % 128)
        self.m[prog_at:prog_at + len(prog)] = prog
        self.m[prog_at + len(prog)] = 0
        self.ip = prog_at
        self.prog_at = prog_at
        self.let = let
        self.lb = linebuf
        self.heaplim = heaplim
        self.retbyte = retbyte
        self.checked = checked
        self.short = short
        self.heapcell = let + 0x7C
        self.progend = prog_at + len(prog) + 1      # the first byte after the NUL
        self.w(self.heapcell, self.progend)
        self.w(self.progend, heaplim)               # the heap limit, in the first heap cell
        self.vcell = (VERSION << 8 | checked) if vcell is None else vcell
        self.w(self.progend + 2, self.vcell)        # the version-and-flags cell, the second
        self.undef = set(range(0x41, 0x5B)) if checked else set()
        self.at = prog_at                           # where the character being run is
        self.ds = []
        self.rs = []
        self.inp = list(inp)
        self.out = bytearray()
        self.ev = [0, 0, 0, 0]                      # the event cells
        self.keybuf = 0                             # a key held for the next ?
        self.timed = list(timed)
        self.keys_at = sorted(keys_at, key=lambda t: t[0])
        self.until = until                          # stop the run when the clock gets there
        self.clock = 0                              # the model's clock, in ms: only n? moves it
        self.pressed = []
        self.fired = []                             # (event, place) each time one runs: for tests

    # memory
    def w(self, a, v):
        self.m[a & 0xFFFF] = v & 0xFF
        self.m[(a + 1) & 0xFFFF] = (v >> 8) & 0xFF

    def r(self, a):
        return self.m[a & 0xFFFF] | (self.m[(a + 1) & 0xFFFF] << 8)

    def cell(self, c):
        return self.let + 2 * (c - 0x41)

    # stacks
    def push(self, v):
        self.ds.append(v & 0xFFFF)

    def pop(self):
        return self.ds.pop()

    @staticmethod
    def s(v):
        return v - 0x10000 if v & 0x8000 else v

    def ch(self):
        c = self.m[self.ip]
        self.ip = (self.ip + 1) & 0xFFFF
        return c

    def emit(self, c):
        self.out.append(c & 0xFF)

    def skip_string(self):
        """Step past the closing quote. False if the text ran out first."""
        while True:
            c = self.ch()
            if c == ord('/'):
                c = self.ch()
                if c:
                    continue
            if c == 0:
                return False
            if c == ord('"'):
                return True

    def skip(self, opener):
        """Skip to the closer at this level; return it. Brackets of both kinds
        count together; strings are stepped over whole. opener is the
        character that started the skip: a ( must end at ) and a [ at ], and
        neither may run into the NUL (N, reported at the opener). A \\ takes
        either closer, and with none the program ends."""
        d = 0
        at = self.at
        while True:
            c = self.ch()
            if c == ord('"') and not self.skip_string():
                c = 0
            if c == 0:
                if opener == ord('\\') or not self.checked:
                    raise StopIteration
                raise Err('N', at)
            elif c in b'([':
                d += 1
            elif c in b')]':
                if d == 0:
                    if self.checked and chr(opener) + chr(c) in ('(]', '[)'):
                        raise Err('N', at)
                    return c
                d -= 1

    def skip_else(self):
        """A block completed (a false ")"): a "(" right after its ")" is an
        else block, which is skipped, and so is every one that follows it
        directly."""
        while self.m[self.ip] == 0x28:
            self.at = self.ip                       # an N is reported at its "("
            self.ip += 1
            self.skip(0x28)

    def key(self):
        """The next typed key. NeedKey if there are none."""
        if not self.inp:
            raise NeedKey
        return self.inp.pop(0)

    def readline(self, n):
        """n~?: read a line of at most n characters, and 127 at the very most.
        Every build (CP/M ones too) reads it the same way: Backspace takes one
        character back and is echoed as it is; every other key but CR is
        stored and echoed while there is room; CR ends the line and is stored,
        not echoed. None if [1 was started (the ? is to run again)."""
        buf = bytearray()
        n = min(n, 127)
        while True:
            c = self.getk()
            if c is None:
                return None
            if c == 0:
                raise NeedKey
            if c == CR:
                break
            elif c == 8:
                if buf:
                    buf.pop()
                    self.emit(8)
            elif len(buf) < n:
                buf.append(c)
                self.emit(c)
        buf.append(CR)
        self.m[self.lb:self.lb + len(buf)] = buf
        return self.lb

    # ---- the keyboard ---------------------------------------------------
    def look(self):
        """One look at the keyboard: a pressed key, or 0."""
        while self.timed and len(self.out) >= self.timed[0][0]:
            k = self.timed.pop(0)[1]
            self.pressed += list(k) if isinstance(k, (bytes, list, tuple)) else [k]
        while self.keys_at and self.clock >= self.keys_at[0][0]:
            k = self.keys_at.pop(0)[1]
            self.pressed += list(k) if isinstance(k, (bytes, list, tuple)) else [k]
        return self.pressed.pop(0) if self.pressed else 0

    def ctlc(self):
        """Ctrl-C was read. Returns 'event' ([1 is to run); raises End to
        stop."""
        if not self.ev[1]:
            raise End('break')
        second = self.look() or (self.inp.pop(0) if self.inp else 0)
        if second == 3:
            raise End('break')
        if second:
            self.keybuf = second
        if self.keybuf == 3:
            self.keybuf = 0
        return 'event'

    def poll(self):
        """The break poll, between commands. The IP is the next character."""
        k = self.look()
        if not k:
            return
        self.keybuf = k
        if k == 3:
            self.ctlc()
            self.call(1, self.ip, STUB_BRK)

    def getk(self, typed=True):
        """A key for ?, or 0 (never Ctrl-C). Returns None when [1 was started
        (the ? is to run again)."""
        k = self.keybuf
        self.keybuf = 0
        if not k:
            k = self.look()
        if not k and typed and self.inp:
            k = self.key()
        if k == 3:
            self.ctlc()
            return None
        return k

    # ---- events ---------------------------------------------------------
    def call(self, n, resume, stub):
        """Run event n's body, coming back to resume ([1 and [3)."""
        body = self.ev[n]
        self.ev[n] = 0
        self.rs += [resume, body, stub]
        self.ip = body
        self.fired.append((n, resume))

    def fire_end(self):
        body = self.ev[2]
        if not body:
            return False
        self.ev[1] = self.ev[2] = 0
        self.ds, self.rs = [], [STUB_END]
        self.ip = body
        self.fired.append((2, None))
        return True

    def fire_error(self, e):
        """[0: not for a break, nor for an error in [0's own text, from its first
        character to its ]. It stays set."""
        body = self.ev[0]
        if not (self.checked and body and e.code != 'B'):
            return False
        ip, at = self.ip, self.at
        self.ip = body
        try:
            self.skip(0x5B)                         # to just past [0's ]
        except Err:                                 # its text no longer balances
            self.ip, self.at = ip, at
            return False
        end, self.ip, self.at = self.ip, ip, at
        if body <= e.place < end:
            return False
        self.ds, self.rs = [e.place, ord(e.code)], [STUB_END]
        self.ip = body
        self.fired.append((0, e.place))
        return True

    def pnum(self, v):
        self.out += str(self.s(v)).encode()

    def linecol(self, place):
        """The line and column of an address, both from 1. Anything below the
        program text is taken to be in the line buffer: line 0."""
        if place < self.prog_at:
            return 0, ((place - self.lb) & 0xFFFF) + 1
        start = self.prog_at
        line = 1
        for a in range(self.prog_at, place):
            if self.m[a] == 10:
                line += 1
                start = a + 1
        return line, place - start + 1

    def offset(self, place):
        """The short report's place: its distance from the program's first
        byte, or from the line buffer's when it is below the program."""
        return (place - (self.lb if place < self.prog_at else self.prog_at)) & 0xFFFF

    def report(self, code, place):
        """The error report. The stack lines show the stacks as they were
        before the failing character ran. Three kinds of error can't do that:
        a stack overrun (S s R r) is found after the character has run; an N
        or a Q from an unclosed string is found after the opener took its
        flag or pushed its address; and a break comes when it comes."""
        o = self.out
        if self.short:
            o += b'\r\n%c%d' % (ord(code), self.offset(place))
            return
        line, col = self.linecol(place)
        o += b'\r\nErr %c @ %d,%d\r\n' % (ord(code), line, col)
        o += b'D:%d:' % len(self.ds)
        if len(self.ds) > 8:
            o += b' ...'
        for v in self.ds[-8:]:
            o += b' %d' % self.s(v)
        o += b'\r\nR:%d\r\n' % len(self.rs)

    # What the console escapes send. A build with ANSI = 0 calls the
    # machine's own routines instead; the harnesses model those as sending
    # these same bytes.
    CLS, EOL, SHOW, HIDE = b'\x1b[H\x1b[J', b'\x1b[K', b'\x1b[?25h', b'\x1b[?25l'

    def escape(self, c):
        """$ met / and a character from 60h to 7Eh. a-z print that variable
        as # does, read now; the rest are the console escapes. $ has already
        taken the address, so /~ takes the column and the row from the top
        of the stack: a stack too shallow for them is a data-stack
        underflow (s)."""
        if 0x61 <= c <= 0x7A:
            self.pnum(self.r(self.cell(c)))
        elif c == 0x7E:
            if self.checked and len(self.ds) < 3:
                self.ds = []
                raise Err('s', self.at)
            col = self.ds.pop(-2); row = self.ds.pop(-2)
            self.out += b'\x1b[%d;%dH' % ((row + 1) & 0xFFFF, (col + 1) & 0xFFFF)
        else:
            self.out += {0x60: self.HIDE, 0x7B: self.CLS, 0x7C: self.SHOW, 0x7D: self.EOL}[c]

    def run(self, maxsteps=5_000_000):
        self.error = None
        self.left = maxsteps
        while True:
            try:
                self.loop()
            except (NeedKey, Budget):
                break
            except (StopIteration, End) as e:
                if isinstance(e, End) and e.args == ('break',) and self.checked:
                    self.error = 'B'
                    self.report('B', self.at)   # the place: where the break was seen
                if not self.fire_end():
                    break
            except Err as e:
                if self.fire_error(e):
                    continue
                self.error = e.code
                self.report(e.code, e.place)
                if not self.fire_end():
                    break
        return bytes(self.out)

    def loop(self):
        while True:
            if self.left <= 0:
                raise Budget
            self.left -= 1
            self.at = self.ip
            try:
                self.step()
                if self.checked and len(self.ds) > DS_MAX:
                    raise Err('S', self.at)
                if self.checked and len(self.rs) > RS_MAX:
                    raise Err('R', self.at)
            except IndexError:          # a pop from an empty stack
                if not self.checked:
                    raise
                if self.under == 's':
                    self.ds = []
                else:
                    self.rs = []
                raise Err(self.under, self.at)

    def rpop(self):
        self.under = 'r'
        v = self.rs.pop()
        self.under = 's'
        return v

    def store_ok(self, a, n):
        """May ! or . write n bytes at a? Only inside the program's space."""
        return not self.checked or (self.let <= a and a + n <= self.heaplim)

    def step(self):
        ip = self.ip
        if ip in (STUB_BRK, STUB_IDLE):        # a body of [1 or [3 returns here
            self.under = 's'
            self.ip += 1
            self.ev[1 if ip == STUB_BRK else 3] = self.rpop()
            if ip == STUB_BRK:
                f = self.pop()
                if not f:
                    raise End('break: f = 0')
            self.ip = self.rpop()
            return
        c = self.m[ip]
        if c == ord('['):
            return self.define()
        if c == ord('?'):
            return self.key_cmd()
        rs = len(self.rs)
        self.command()
        # the break polls: a word call, "{", a block entered, a true ")"
        if (0x41 <= c <= 0x5A or c == 0x7B or (c in b'(\\' and len(self.rs) > rs)
                or (c == 0x29 and len(self.rs) == rs and self.ip != ip + 1)):
            self.poll()

    def define(self):
        """[ and a digit 0-3 gives the body to an event, or clears it ([d])."""
        self.under = 's'
        n = self.m[(self.ip + 1) & 0xFFFF]
        if 0x30 <= n <= 0x33:
            self.ip += 2
            self.ev[n - 0x30] = 0 if self.m[self.ip] == 0x5D else self.ip
            self.skip(0x5B)
            return
        self.command()

    def key_cmd(self):
        self.under = 's'
        self.ip += 1
        n = self.s(self.pop())
        if n < 0:
            r = self.readline(-n)
            if r is None:                       # [1 started: the ? runs again
                self.push(n)
                self.call(1, self.at, STUB_BRK)
            else:
                self.push(r)
            return
        k = self.getk(typed=True)
        if k is None:
            self.push(n)
            self.call(1, self.at, STUB_BRK)
            return
        if n > 0:
            self.timed_wait(n, k)
            return
        if k:
            self.push(k)
            return
        # 0? and no key
        if self.ev[3]:
            self.push(0)
            self.call(3, self.at, STUB_IDLE)
            return
        raise NeedKey

    def timed_wait(self, n, k):
        """n? (n > 0) after its first look found k: ( -- key rest ). A key
        found at once leaves rest = n, as every build does for a key that
        comes within the wait's first millisecond. With none, the clock runs
        on to the first key of keys_at inside the wait, which leaves the time
        that was left, or to the wait's end, which leaves 0 0."""
        rest = n
        if not k and self.keys_at and self.keys_at[0][0] < self.clock + n:
            t = max(self.keys_at[0][0], self.clock)
            rest -= t - self.clock
            self.clock = t
            self.tick()
            k = self.getk(typed=False)
            if k is None:                       # a Ctrl-C: [1 runs, then the ?
                self.push(n)                    #   again with its count
                self.call(1, self.at, STUB_BRK)
                return
        if not k:
            self.clock += rest
            self.tick()
            rest = 0
        self.push(k)
        self.push(rest)

    def tick(self):
        if self.until is not None and self.clock >= self.until:
            raise TimeUp

    def command(self):
        """One command, as the spec has it apart from the events."""
        self.under = 's'
        c = self.ch()
        if c == 0:
            raise StopIteration
        if c >= 128 and self.checked:
            raise Err('X', self.at)
        if c <= 32 or c >= 127:
            return
        C = chr(c)
        if C.isdigit():
            v = 0
            while True:
                v = v * 10 + c - 48
                if not chr(self.m[self.ip]).isdigit():
                    break
                c = self.ch()
            self.push(v)
            return
        if 'A' <= C <= 'Z':
            if c in self.undef:
                raise Err('U', self.at)
            self.rs.append(self.ip)
            self.ip = self.r(self.cell(c))
            return
        if 'a' <= C <= 'z':
            self.push(self.cell(c))
            return
        P, p = self.push, self.pop
        if C == '+':
            b = p(); a = p(); P(a + b)
        elif C == '-':
            b = p(); a = p(); P(a - b)
        elif C == '*':
            b = p(); a = p(); P(a * b)
        elif C == '/':
            if self.checked and len(self.ds) > 1 and self.ds[-1] == 0:
                raise Err('Z', self.at)
            b = self.s(p()); a = self.s(p())
            if b == 0:
                q, r = 0, a     # undefined in the interpreters: tests must not rely on it
            else:
                q = abs(a) // abs(b)
                if (a < 0) != (b < 0):
                    q = -q
                r = a - q * b
            P(q); P(r)          # ( a b -- q r ): the remainder is on top
        elif C == '&':
            b = p(); a = p(); P(a & b)
        elif C == '|':
            b = p(); a = p(); P(a | b)
        elif C == '^':
            # ( n addr -- new ): add n to the cell, store the sum, leave it.
            # The store is range-checked as '!' is.
            if len(self.ds) > 1 and not self.store_ok(self.ds[-1], 2):
                raise Err('O', self.at)
            a = p(); n = p(); v = (self.r(a) + n) & 0xFFFF
            self.w(a, v); P(v)
        elif C == '~':
            P(-p())
        elif C in '<=>':
            b = self.s(p()); a = self.s(p())
            P(-1 if {'<': a < b, '=': a == b, '>': a > b}[C] else 0)
        elif C == ':':
            a = p(); P(a); P(a)
        elif C == ';':
            p()
        elif C == '%':
            b = p(); a = p(); P(b); P(a)
        elif C == '{':
            self.rs.append(p())
        elif C == '}':
            P(self.rpop())
        elif C == '@':
            P(self.r(p()))
        elif C == '!':
            if len(self.ds) > 1 and not self.store_ok(self.ds[-1], 2):
                raise Err('O', self.at)
            a = p(); v = p(); self.w(a, v)
        elif C == ',':
            P(self.m[p()])
        elif C == '.':
            if len(self.ds) > 1 and not self.store_ok(self.ds[-1], 1):
                raise Err('O', self.at)
            a = p(); v = p(); self.m[a] = v & 0xFF
        elif C == '_':
            # the count is signed: a negative one releases
            h = self.r(self.heapcell)
            if self.checked and self.ds and not self.progend <= h + self.s(self.ds[-1]) < self.heaplim:
                raise Err('H', self.at)
            n = p()
            P(h); self.w(self.heapcell, h + n)
        elif C == '(':
            if p():
                self.rs.append(self.ip)
            else:
                self.skip(c)
                if self.m[self.ip] == 0x28:         # ")(": the else block runs
                    self.ip += 1
                    self.rs.append(self.ip)
        elif C == ')':
            if p():
                self.under = 'r'
                self.ip = self.rs[-1]
            else:
                self.rpop()
                self.skip_else()
        elif C == '\\':
            if p():
                k = self.skip(c)
                if k == ord(')'):                   # leave the block, and
                    self.rpop()                     # enter a "(" right after
                    if self.m[self.ip] == 0x28:     # it: the next case
                        self.ip += 1
                        self.rs.append(self.ip)
                else:
                    self.ip = self.rpop()
        elif C == '[':
            n = self.ch()
            if (n | 0x20) in range(0x61, 0x7B):     # an ASCII letter
                self.w(self.cell(n), self.ip)
                self.undef.discard(n)
            elif n != 32 and self.checked:
                raise Err('W', self.ip - 1)         # the place is the bad character
            else:
                P(self.ip)
            self.skip(c)
        elif C == ']':
            self.ip = self.rpop()
        elif C == '"':
            P(self.ip)
            if not self.skip_string():
                if self.checked:
                    raise Err('Q', self.at)
                raise StopIteration
        elif C == '$':
            a = self.ds[-1]
            while True:
                c = self.m[a]; a += 1
                if c == ord('"'):
                    break
                if c == ord('/'):
                    c = self.m[a]; a += 1
                    if 0x60 <= c <= 0x7E:
                        self.escape(c)
                        continue
                    if c == 0x3B:                   # /; : the newline, CR LF
                        self.emit(CR)
                        c = 10
                    c &= 0xBF                       # the others: clear bit 6
                elif c == 0 and self.checked:
                    raise Err('Q', self.at)
                self.emit(c)
            p()
        elif C == "'":
            self.emit(p())
        elif C == '#':
            self.pnum(p())
        elif C == '`':
            nx = chr(self.m[self.ip])
            if nx in '0123456789ABCDEFabcdef':
                a = p()
                while True:
                    h = chr(self.m[self.ip])
                    if h not in '0123456789ABCDEFabcdef':
                        break
                    self.ip += 1
                    l = chr(self.m[self.ip])
                    if l not in '0123456789ABCDEFabcdef':
                        break
                    self.ip += 1
                    self.m[a] = int(h + l, 16); a += 1
                self.m[a] = self.retbyte
                P(a)
            else:
                raise RuntimeError('machine code execute: not modelled')


def run(prog, inp=b'', **kw):
    return Ref(prog, inp, **kw).run()


if __name__ == '__main__':
    # ref.py [--checked] [--short] PROG [INPUT]: --checked runs it as a
    # checked build (full report), --short with the short report
    flags = {a for a in sys.argv[1:] if a.startswith('--')}
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src = open(args[0], 'rb').read()
    inp = args[1].encode().decode('unicode_escape').encode('latin-1') if len(args) > 1 else b''
    sys.stdout.buffer.write(run(src, inp, checked=bool(flags & {'--checked', '--short'}),
                                short='--short' in flags))
