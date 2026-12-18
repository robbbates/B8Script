"""Convert a stripped B8Script program to the prefix-variable experiment:
  x@ -> x     x! -> !x     x^ -> ^x     x (an address) -> @x
A top-of-stack @ ! ^ that would now run into a variable letter gets a space.
A string ending in ] is code kept as data (the eval idiom): it is converted too."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'B8Script-interpreters', 'testing'))
from b8strip import string_end, QUOTE, GRAVE, OPEN, HEX

LOWER = range(0x61, 0x7B)


def convert(s):
    out = []                 # tokens: (bytes, kind); kind 'tos' for a bare @ ! ^
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        nx = s[i + 1] if i + 1 < n else None
        if c == QUOTE:                         # a string: as it is
            j = string_end(s, i)
            if s[j - 2] == 0x5D and s[j - 3] != 0x2F:   # code kept as a string ("...]"): convert it too
                out.append((b'"' + convert(s[i + 1:j - 1]) + b'"', 'str'))
            else:
                out.append((s[i:j], 'str'))
            i = j
        elif c == OPEN and nx is not None:     # [x [X [  [0: two characters as they are
            out.append((s[i:i + 2], 'def')); i += 2
        elif c == GRAVE and nx is not None and nx in HEX:   # a hex load
            j = i + 1
            while j < n and s[j] in HEX:
                j += 1
            out.append((s[i:j], 'hex')); i = j
        elif c in LOWER:
            v = bytes([c])
            if nx == 0x40:   out.append((v, 'var')); i += 2          # x@ -> x
            elif nx == 0x21: out.append((b'!' + v, 'op')); i += 2   # x! -> !x
            elif nx == 0x5E: out.append((b'^' + v, 'op')); i += 2   # x^ -> ^x
            else:            out.append((b'@' + v, 'op')); i += 1   # x  -> @x
        elif c in b'@!^':
            out.append((bytes([c]), 'tos')); i += 1
        else:
            out.append((bytes([c]), 'other')); i += 1
    r = bytearray()
    for k, (t, kind) in enumerate(out):
        if k and out[k - 1][1] == 'tos' and t[0] in LOWER:
            r += b' '                          # "@ x": fetch, then x's value
        r += t
    return bytes(r)


if __name__ == '__main__':
    # usage: conv.py SRC.B8S [OUT]   (a stripped program: comments are strings, and would be converted
    # only if they ended in ])
    out = convert(open(sys.argv[1], 'rb').read())
    if len(sys.argv) > 2:
        open(sys.argv[2], 'wb').write(out)
    else:
        sys.stdout.buffer.write(out)
