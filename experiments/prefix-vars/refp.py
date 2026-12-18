"""ref.py with Robb's prefix variables (an experiment, 2026-12-18), in two styles.

RefP, A, operator first:
  x   pushes the value of variable x          ( -- n )
  @x  pushes the address of x                 ( -- addr )
  !x  stores into x                           ( n -- )
  ^x  adds n to x and pushes the sum          ( n -- new )
  @ ! ^ followed by anything but a-z work on the top of the stack, as now.

RefB, B, letter first: the letter looks at the character after it.
  x   pushes the value of variable x          ( -- n )
  x@  pushes the address of x                 ( -- addr )
  x!  stores into x                           ( n -- )
  x^  adds n to x and pushes the sum          ( n -- new )
  A bare @ ! ^ (not after a letter) works on the top of the stack, as now."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'B8Script-interpreters', 'testing'))
from ref import Ref


class RefP(Ref):
    def command(self):
        c = self.m[self.ip]
        if 0x61 <= c <= 0x7A:                          # x: the value
            self.under = 's'
            self.ch()
            self.push(self.r(self.cell(c)))
            return
        if c in b'@!^' and 0x61 <= self.m[(self.ip + 1) & 0xFFFF] <= 0x7A:
            self.under = 's'
            self.ch()
            a = self.cell(self.ch())
            if c == 0x40:                              # @x: the address
                self.push(a)
            elif c == 0x21:                            # !x: store
                self.w(a, self.pop())
            else:                                      # ^x: add and fetch
                v = (self.r(a) + self.pop()) & 0xFFFF
                self.w(a, v)
                self.push(v)
            return
        return super().command()


class RefB(Ref):
    def command(self):
        c = self.m[self.ip]
        if 0x61 <= c <= 0x7A:
            self.under = 's'
            self.ch()
            a = self.cell(c)
            n = self.m[self.ip]
            if n == 0x40:                              # x@: the address
                self.ch()
                self.push(a)
            elif n == 0x21:                            # x!: store
                self.ch()
                self.w(a, self.pop())
            elif n == 0x5E:                            # x^: add and fetch
                self.ch()
                v = (self.r(a) + self.pop()) & 0xFFFF
                self.w(a, v)
                self.push(v)
            else:                                      # x: the value
                self.push(self.r(a))
            return
        return super().command()
