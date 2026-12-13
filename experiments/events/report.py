"""Tables for checked-unchecked.md from checked-unchecked.json and the builds' sizes.
usage: report.py JSON OUTDIR     (OUTDIR is B8Script-interpreters/testing/out)"""
import sys, os, json
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', '..', 'B8Script-interpreters', 'testing'))
from harness_z80 import load_hex
data = json.load(open(sys.argv[1]))
out = sys.argv[2]
RUNS = ['SIEVE', 'PI', 'MANDEL', 'TINYBAS', 'ROBOTS', 'REVERSI', 'QUBIC', 'TETRIS']
CPUS = [('z80', 'Z80'), ('8080', '8080'), ('6502', '6502'), ('6502-zp', '6502 zp'), ('6809', '6809'), ('win32', 'Windows')]
WIN = {'small': ('SS', 'SUS'), 'base': ('S', 'SU'), 'fast': ('SF', 'SUF')}


def paths(cpu, tier):
    """(checked, unchecked) build paths."""
    if cpu == 'win32':
        c, u = WIN[tier]
        return [f'{out}/win32/B8{c}.EXE', f'{out}/win32/B8{u}.EXE']
    f = f'{out}/{cpu[:4]}/b8s-{cpu}-{tier}-gen'
    return [f + '-chk', f]


def find(p):
    for k in data:
        if os.path.normpath(k) == os.path.normpath(p) or os.path.abspath(k) == os.path.abspath(p):
            return data[k]


def size(p):
    if p.endswith('.EXE'):
        return os.path.getsize(p)
    return len(load_hex(p + '.hex')[1])


md = []
for tier in ('small', 'base', 'fast'):
    md.append(f'### {tier.capitalize()} tier: checked / unchecked\n')
    md.append('| Run | ' + ' | '.join(n for _, n in CPUS) + ' |')
    md.append('|---|' + '---|' * len(CPUS))
    for r in RUNS:
        row = []
        for cpu, _ in CPUS:
            c, u = (find(p) for p in paths(cpu, tier))
            row.append(f'{c[r] / u[r]:.2f}×' if c and u and c.get(r) and u.get(r) else 'n/a')
        md.append(f'| {r} | ' + ' | '.join(row) + ' |')
    md.append('')
md.append('### Sizes in bytes (checked / unchecked)\n')
md.append('| Tier | ' + ' | '.join(n for _, n in CPUS) + ' |')
md.append('|---|' + '---|' * len(CPUS))
for tier in ('small', 'base', 'fast'):
    row = []
    for cpu, _ in CPUS:
        c, u = (size(p) for p in paths(cpu, tier))
        row.append(f'{c:,} / {u:,}')
    md.append(f'| {tier} | ' + ' | '.join(row) + ' |')
print('\n'.join(md))
