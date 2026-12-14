#!/usr/bin/env python3
"""b8s2h.py: write a B8Script program as a C header, for a host that keeps
the program in flash (the Arduino example, examples/B8SSerial).

usage: b8s2h.py PROG.B8S [OUT.h]        (with no OUT, print it)

The header holds the program's bytes as B8S_PROGRAM[], and its length as
B8S_PROGRAM_LEN. It is a const array, which the Pico and ESP32 cores keep
in flash. The Arduino example's program.h is made from TINYBAS.B8S with
    python3 b8s2h.py ../../programs/TINYBAS.B8S examples/B8SSerial/program.h
and run_c.py checks that it is up to date.
"""
import os, sys


def header(name, data):
    lines = ['/* Made by b8s2h.py from %s: not to be edited by hand. */' % name,
             '#define B8S_PROGRAM_LEN %d' % len(data),
             'static const unsigned char B8S_PROGRAM[B8S_PROGRAM_LEN] = {']
    for i in range(0, len(data), 16):
        lines.append('    ' + ','.join('%d' % b for b in data[i:i + 16]) + ',')
    lines.append('};')
    return '\n'.join(lines) + '\n'


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__.strip().splitlines()[2])
    src = sys.argv[1]
    with open(src, 'rb') as f:
        text = header(os.path.basename(src), f.read())
    if len(sys.argv) == 3:
        with open(sys.argv[2], 'w', newline='\n') as f:
            f.write(text)
    else:
        sys.stdout.write(text)


if __name__ == '__main__':
    main()
