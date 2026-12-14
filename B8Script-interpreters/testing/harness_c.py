"""Runs a program on the C interpreter's test host (harness_c.c, built by
run_c.py into out/c: harness-chk checked, harness unchecked). Same interface
as the other harnesses: Run(exe, prog, inp, timed=...).run() gives the
output, and the run keeps .ended ('exit', 'needkey' or 'budget'), .looks
(how often the keyboard was looked at), .ns (how long the run took, in
nanoseconds, the process's start not counted) and .handles ('out' or 'err' for each
byte: the program's output, or the report).

redirected=True gives the input as a file or a pipe (every byte data, the
end as the end of input); console=True registers the console callbacks, the
screen without ANSI (they print the same ANSI bytes, so the output compares
with ref.py's just the same); mcode=True registers the test host's code for
the grave (01h doubles the top cell, 02h pushes 7, anything else returns).
"""
import subprocess

# The C build's addresses, for ref.py (b8s.h)
PLAT = dict(prog_at=0x0200, let=0x0100, linebuf=0x0180, heaplim=0xFF00)
RETBYTE = 0xC9


class Run:
    def __init__(self, exe, prog, inp=b'', timed=(), maxsteps=4_000_000_000, redirected=False,
                 console=False, mcode=True):
        self.exe, self.prog, self.inp, self.timed = exe, bytes(prog), bytes(inp), list(timed)
        self.maxsteps = maxsteps
        self.flags = redirected * 1 + console * 2 + mcode * 4

    def run(self):
        parts = [b'%d %d %d\n' % (self.flags, self.maxsteps, len(self.timed))]
        for n, k in self.timed:
            k = bytes([k]) if isinstance(k, int) else bytes(k)
            parts += [b'%d %d\n' % (n, len(k)), k]
        parts += [b'%d %d\n' % (len(self.prog), len(self.inp)), self.prog, self.inp]
        p = subprocess.run([self.exe], input=b''.join(parts), capture_output=True)
        if p.returncode:
            raise RuntimeError(f'{self.exe}: exit {p.returncode}: {p.stderr[-300:]!r}')
        head, rest = p.stdout.split(b'\n', 1)
        ended, looks, n, ns = head.split()
        n = int(n)
        self.ended, self.looks, self.ns = ended.decode(), int(looks), int(ns)
        self.out = rest[:n]
        self.handles = ['err' if c == ord('e') else 'out' for c in rest[n:2 * n]]
        return self.out
