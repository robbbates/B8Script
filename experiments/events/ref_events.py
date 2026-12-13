"""ref.py with the trial's events: the oracle for experiments/events/.

    [d body]   gives the routine to event d (0-3); [d] clears it
    [0  error  a checked build's error (not a break): the stacks are cleared, then
               ( addr code -- ) pushed, the code (the error's letter) on top.
               Its ] ends the program (running [2)
    [1  break  Ctrl-C, at the break poll or while ? waits. Leaves ( -- f ):
               0 ends the program (running [2), else it carries on
    [2  end    every ending: the end of the text, \\ at the top level, a stop
               by Ctrl-C, a stop by an error (after the report). Run with
               both stacks cleared; [1, [2 and the break-off cell are cleared,
               so a Ctrl-C during it stops at once. Its ] ends the program
    [3  idle   while 0? waits with no key; its ] goes back to the ?

While a body runs, its own event's cell is cleared: the event behaves as if it
were unset. [1 and [3 put it back when their body returns; [0 and [2 never
return. An unchecked build accepts [0 and never runs it. [4 to [9 are
reserved: a checked build stops with W; an unchecked one takes them as [ .

The model of the keyboard (what the builds do, and what the harnesses give):
 - `timed` is a list of (n, keys), as the harnesses take it: the keys are
   pressed once n characters have been printed, and the next look at the
   keyboard finds them, one per look.
 - A look happens at each break poll (a word call, a block entered, a true
   ")", "{"; the builds poll at only one in 256 of these, so a test must not
   depend on exactly when a key is seen) and at each key read by ?.
 - A key from a poll other than Ctrl-C is held for the next ?, the newest
   winning. ? takes the held key first, then pressed keys, then typed input.
 - Ctrl-C with neither [1 nor the break-off cell set stops the program. With
   either, the build waits about 250 ms for one more key: a second Ctrl-C
   stops it; any other key is held. Typed input counts as that key (the
   harnesses give a typed key to a tight loop of looks). Then the break-off
   cell wins (Ctrl-C is the program's key, 3), or else [1 runs.
 - [1 seen while ? waits abandons the ?, and the ? runs again when the body
   returns true, with its count (a line read starts again, empty).

Endings: NUL, \\ with no closer, a stop by Ctrl-C, an error. NeedKey (0? or a
line read with no more scripted input, and no idle routine) is not an ending:
the run stops there, as the harnesses stop a build that waits for input.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..', 'B8Script-interpreters', 'testing')))
import ref
from ref import Ref, Err, NeedKey, DS_MAX, RS_MAX

# Where a body returns to: three NUL bytes the model keeps below the letter
# page (the builds have them in their image). Only their being NUL matters.
STUB_BRK, STUB_IDLE, STUB_END = 0x0010, 0x0011, 0x0012


class End(Exception):
    """The program ends: [2 runs if it is set."""


class Budget(Exception):
    """The step budget ran out."""


class RefEv(Ref):
    def __init__(self, prog, inp=b'', timed=(), **kw):
        super().__init__(prog, inp, **kw)
        self.ev = [0, 0, 0, 0]
        self.keybuf = 0
        self.timed = list(timed)
        self.pressed = []
        self.brkoff = self.let + 0x7B
        self.fired = []                  # (event, place) each time one runs: for tests

    # ---- the keyboard ---------------------------------------------------
    def look(self):
        """One look at the keyboard: a pressed key, or 0."""
        while self.timed and len(self.out) >= self.timed[0][0]:
            k = self.timed.pop(0)[1]
            self.pressed += list(k) if isinstance(k, (bytes, list, tuple)) else [k]
        return self.pressed.pop(0) if self.pressed else 0

    def ctlc(self):
        """Ctrl-C was read. Returns 'key' (the break key is off: 3 goes to the
        program), or 'event' ([1 is to run); raises End to stop."""
        if not self.m[self.brkoff] and not self.ev[1]:
            raise End('break')
        second = self.look() or (self.inp.pop(0) if self.inp else 0)
        if second == 3:
            raise End('break')
        if second:
            self.keybuf = second
        if self.m[self.brkoff]:
            return 'key'
        if self.keybuf == 3:
            self.keybuf = 0
        return 'event'

    def poll(self):
        """The break poll, between commands. The IP is the next character."""
        k = self.look()
        if not k:
            return
        self.keybuf = k
        if k == 3 and self.ctlc() == 'event':
            self.call(1, self.ip, STUB_BRK)

    def getk(self, typed=True):
        """A key for ?, or 0. 3 only when the break key is off. Returns None
        when [1 was started (the ? is to run again)."""
        k = self.keybuf
        self.keybuf = 0
        if not k:
            k = self.look()
        if not k and typed and self.inp:
            k = self.inp.pop(0)
        if k == 3:
            return 3 if self.ctlc() == 'key' else None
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
        self.m[self.brkoff] = 0
        self.ds, self.rs = [], [STUB_END]
        self.ip = body
        self.fired.append((2, None))
        return True

    def fire_error(self, e):
        body = self.ev[0]
        if not (self.checked and body and e.code != 'B'):
            return False
        self.ev[0] = 0
        self.ds, self.rs = [e.place, ord(e.code)], [STUB_END]
        self.ip = body
        self.fired.append((0, e.place))
        return True

    # ---- the run --------------------------------------------------------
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
        """ref.Ref.run's loop, without its handlers: they are run()'s now."""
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
            except IndexError:
                if not self.checked:
                    raise
                if self.under == 's':
                    self.ds = []
                else:
                    self.rs = []
                raise Err(self.under, self.at)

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
        super().step()
        # the break polls: a word call, "{", a block entered, a true ")"
        if (0x41 <= c <= 0x5A or c == 0x7B or (c in b'(\\' and len(self.rs) > rs)
                or (c == 0x29 and len(self.rs) == rs and self.ip != ip + 1)):
            self.poll()

    def define(self):
        self.under = 's'
        self.ip += 1
        n = self.m[self.ip]
        if 0x30 <= n <= 0x33:                   # [0 to [3
            self.ip += 1
            self.ev[n - 0x30] = 0 if self.m[self.ip] == 0x5D else self.ip
            self.skip(0x5B)
            return
        self.ip -= 1
        Ref.step(self)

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
        if k or n > 0:
            self.push(k)
            return
        # 0? and no key
        if self.ev[3]:
            self.push(0)
            self.call(3, self.at, STUB_IDLE)
            return
        raise NeedKey

    def readline(self, n):
        buf = bytearray()
        n = min(n, 127)
        while True:
            c = self.getk()
            if c is None:
                return None
            if c == 0:
                raise NeedKey
            if c == ref.CR:
                break
            elif c == 8:
                if buf:
                    buf.pop()
                    self.emit(8)
            elif len(buf) < n:
                buf.append(c)
                self.emit(c)
        buf.append(ref.CR)
        self.m[self.lb:self.lb + len(buf)] = buf
        return self.lb


def run(prog, inp=b'', **kw):
    return RefEv(prog, inp, **kw).run()


if __name__ == '__main__':
    src = open(sys.argv[1], 'rb').read()
    inp = sys.argv[2].encode().decode('unicode_escape').encode('latin-1') if len(sys.argv) > 2 else b''
    sys.stdout.buffer.write(run(src, inp, checked='-c' in sys.argv))
