"""Check the dispatch layout of a 6502 build that has the one-byte table.

usage: chktab6502.py LISTING...

PTAB holds one byte per handler: the low byte of (handler - 1). The
dispatcher works the high byte out from the character's index: the image's
second page for an index below N1, the third for N1 to N2-1, the fourth for
the rest. So each handler must start where its index says, which the
assembler can't check. For each of the three pages this prints how many bytes
are to spare before its last handler would start too late, and how many
before its first would start too early.
The first page holds the dispatch: STEP, the routines it branches to and
PTAB must all be in it, so that no branch of the dispatch, and no read of the
table, crosses a page (which would cost a cycle each time).
A listing with no N1 has the whole-address table, 64 bytes, with one rule:
the table is all in one page (a read of it that crosses a page costs a cycle).
The fast build (SPEED = 2) dispatches through a full table: no rules.
Every build: the event stubs are in one page, and the image ends below the
machine's routines (KEY, CONOUT and the console routines, from FF00h), which
the assembler would let it run into. The zero-page interpreter has three
stubs, consecutive (see chktab.py), and the break stub's low byte is not 0
(evcall's BNE evgo takes it as always taken). The other has four, one for each event
number, from EVST: the break stub is EVST+1, the idle stub EVST+3, and the
address just past the last must be in their page too.
"""
import re, sys
from chktab import stubs, report

def ceiling(text, sym):
    """What is wrong with the image's end: [] if nothing."""
    top = min([0xFF00] + [sym[k] for k in ('KEY', 'CONOUT', 'EXIT', 'CONCLS', 'CONEOL', 'CONCUR', 'CONAT')
                          if k in sym and sym[k] > sym.get('BASE', 0)])
    end = max(int(m.group(1), 16) + len(m.group(2).split()) - 1
              for m in re.finditer(r'^([0-9A-F]{4})\s+((?:[0-9A-F]{2} )+)', text, re.M))
    return [f'the image ends at {end:04X}h, past {top - 1:04X}h: it runs into the machine\'s routines'] if end >= top else []

def stubs4(sym):
    """What is wrong with the four stubs of b8s-6502.asm: [] if nothing."""
    e = sym['EVST']
    bad = []
    if (sym.get('EVSTB'), sym.get('EVSTI')) != (e + 1, e + 3):
        bad.append('the break and idle stubs are not at EVST+1 and EVST+3')
    if e >> 8 != (e + 4) >> 8:
        bad.append(f'the event stubs at {e:04X}h, with the address past them, cross a page')
    return bad

def stubs3(sym):
    """What is wrong with the three stubs of b8s-6502-zp.asm: [] if nothing."""
    bad = stubs(sym)
    if 'EVSTB' in sym and sym['EVSTB'] & 0xFF == 0:
        bad.append(f'the break stub is at {sym["EVSTB"]:04X}h: evcall\'s BNE evgo needs its low byte not 0')
    return bad

def check(lst):
    text = open(lst, errors='replace').read()
    sym = {m.group(1): int(m.group(2), 16)
           for m in re.finditer(r'^([A-Z_0-9.]+):\s+([0-9A-F]{4}) DEFINED', text, re.M)}
    name = lst.split('/')[-1]
    bad0 = (stubs4(sym) if 'EVST' in sym else stubs3(sym)) + ceiling(text, sym)
    if sym.get('FAST') == 1:        # the fast build dispatches through a full table: no rules
        return report(name, bad0, '(speed build: a full table, no layout rules)')
    if 'N1' not in sym:
        t = sym['PTAB']
        if t >> 8 != (t + 63) >> 8:
            bad0.append(f'PTAB is at {t:04X}h: the table crosses a page')
        return report(name, bad0, f'(whole-address table, in one page: {t & 255} bytes into it, {192 - (t & 255)} to spare)')
    base, n1, n2 = sym['BASE'], sym['N1'], sym['N2']
    names = re.findall(r'^[0-9A-F]{4}\s+[0-9A-F]{2}\s.*\bDB\s+\((\w+)-1\)\s*&\s*0FFh', text, re.M | re.I)
    bad = bad0
    if len(names) != 32:
        bad.append(f'{len(names)} table entries found, not 32')
    if base % 512:
        bad.append(f'BASE is {base:04X}h: it must be a multiple of 512')
    spare = [256, 256, 256]
    early = [256, 256, 256]
    for i, n in enumerate(names):
        page = (i >= n1) + (i >= n2)
        off = sym[n.upper()] - 1 - base - 256 * (page + 1)
        if not 0 <= off <= 255:
            bad.append(f'entry {i:2} {n} starts at {sym[n.upper()]:04X}h: not in page {page + 2} of the image')
        spare[page] = min(spare[page], 255 - off)
        early[page] = min(early[page], off)
    for n in ('STEP', 'IGN', 'DIGIT', 'UPPER', 'LOWER'):
        if sym[n] >> 8 != base >> 8:
            bad.append(f'{n} is at {sym[n]:04X}h: the dispatch is not all in the first page')
    if sym['PTAB'] >> 8 != base >> 8 or (sym['PTAB'] + 31) >> 8 != base >> 8:
        bad.append(f'PTAB is at {sym["PTAB"]:04X}h: the table is not all in the first page')
    return report(name, bad, f'N1={n1} N2={n2}  to spare in each page: {spare[0]}, {spare[1]}, {spare[2]}'
                             f'  (before each: {early[0]}, {early[1]}, {early[2]})')

if __name__ == '__main__':
    sys.exit(1 if sum(check(f) for f in sys.argv[1:]) else 0)
