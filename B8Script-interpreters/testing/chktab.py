"""Check the layout rules of a Z80 or 8080 build that the assembler can't.

usage: chktab.py LISTING...

- In a generic build (image at 0000h), the RST routines sit at their vectors
  (08h, 18h, 20h, 28h, 30h). A CP/M build leaves page zero alone.
- PTAB does not cross a page.
- PTAB holds only the low byte of each handler's address, so every handler
  must start in the page the dispatcher expects: the first NPG1 entries in
  the image's second page, the rest in its first. (NPG1 is worked out by
  the assembler from where ] \\ [ @ landed.)
- The three event stubs (EVSTB, EVSTI, EVSTE: the NULs a break, idle or
  error/end body returns to) are consecutive and in one page, since the end
  routine tells them apart by the low byte of the IP. Every build.
"""
import re, sys

def stubs(sym):
    """What is wrong with the event stubs: [] if nothing."""
    if not all(k in sym for k in ('EVSTB', 'EVSTI', 'EVSTE')):
        return ['the event stubs EVSTB, EVSTI, EVSTE are not all in the listing']
    b = sym['EVSTB']
    bad = []
    if (sym['EVSTI'], sym['EVSTE']) != (b + 1, b + 2):
        bad.append('the event stubs are not consecutive')
    if b >> 8 != (b + 2) >> 8:
        bad.append(f'the event stubs at {b:04X}h cross a page')
    return bad

def report(name, bad, text):
    print(f'{name:28} {"ok" if not bad else "BAD"}   {text}')
    for b in bad:
        print('   ', b)
    return len(bad)

def check(lst):
    text = open(lst, errors='replace').read()
    sym = {m.group(1): int(m.group(2), 16)
           for m in re.finditer(r'^([A-Z_0-9.]+):\s+([0-9A-F]{4}) DEFINED', text, re.M)}
    base = sym['BASE']
    if sym.get('FAST') == 1:        # the fast build dispatches through a full table: no rules
        return report(lst.split('/')[-1], stubs(sym), '(speed build: a full table, no layout rules)')
    bad = stubs(sym)
    for name, off in (('RPOP', 0x08), ('RST18', 0x18), ('NEG16', 0x20), ('RST28', 0x28), ('RST30', 0x30)):
        if base == 0 and sym.get(name) != base + off:
            bad.append(f'{name} is at {sym.get(name, 0):04X}h, not {base + off:04X}h')
    if sym['PTAB'] >> 8 != (sym['PTABEND'] - 1) >> 8:
        bad.append('PTAB crosses a page')
    # (only lines that assembled to a byte: the table is a macro, and its
    # definition is in the listing too)
    names = re.findall(r'^[0-9A-F]{4}\s+[0-9A-F]{2}\s.*\bDB\s+(H_\w+)\s*&\s*0FFh', text, re.I | re.M)
    if len(names) != 32:
        bad.append(f'{len(names)} table entries found, not 32')
    npg1 = sym['NPG1']
    for i, n in enumerate(names):
        a = sym[n.upper()]
        want = (base >> 8) + (1 if i < npg1 else 0)
        if a >> 8 != want:
            bad.append(f'entry {i:2} {n} is at {a:04X}h: must be in page {want:02X}h')
    last = max(sym[n.upper()] for n in names[:npg1])
    room = ((base >> 8) + 2) * 256 - 1 - last
    first = min(sym[n.upper()] for n in names[:npg1])
    return report(lst.split('/')[-1], bad, f'NPG1={npg1}  second-page handlers {first:04X}h-{last:04X}h ({room} to spare)')

if __name__ == '__main__':
    sys.exit(1 if sum(check(f) for f in sys.argv[1:]) else 0)
