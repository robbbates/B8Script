"""Tests for b8pretty.py, the pretty-printer.

usage: test_pretty.py [-v]

For every program in the repository (games/, its tiny-game folders, programs/
programs/cpm/ and programs/small/, both .B8S and .TXT):
  - the listing must cover the whole program: the source column, read top to
    bottom, must be the program as b8strip.py strips it (white space aside);
  - a names file beside it (NAME.SYM) must only name letters the program uses.
Then, as notes rather than failures, it compares each word's stack effect, as
worked out by counting, with the one written in the .TXT's comments
('"K: ( -- key )'), and counts the places the listing shows as ?. -v lists
them. A few words count wrong on purpose: see "What it can't do" in
b8pretty.py.
"""
import sys, os, re, glob
here = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(here, '..', '..'))
sys.path.insert(0, here)
from b8strip import strip
import b8pretty

verbose = '-v' in sys.argv


def programs():
    for pat in ('games/*', 'games/*/*', 'programs/*', 'programs/cpm/*', 'programs/small/*'):
        for f in sorted(glob.glob(os.path.join(ROOT, pat))):
            if f.endswith(('.B8S', '.TXT')):
                yield f


def nows(b):
    return re.sub(rb'\s', b'', b)


bad = 0
unknown = {}
for f in programs():
    raw = open(f, 'rb').read()
    pr = b8pretty.printer(raw.decode('latin-1'))
    pr.listing()
    col = ''.join(s for _, _, s in pr.lines).encode('latin-1')
    ok = nows(col) == nows(strip(raw))
    bad += not ok
    name = os.path.relpath(f, ROOT)
    print(f'{"PASS" if ok else "FAIL"}  {name}: the listing covers the program')
    q = sum(1 for _, t, _ in pr.lines if re.search(r'(^|[ (,=])\?($|[ ,)])', t))
    if q:
        unknown[name] = q

for sym in sorted(glob.glob(os.path.join(ROOT, '**', '*.SYM'), recursive=True)):
    prog = sym[:-4] + '.B8S'
    names, desc = b8pretty.read_sym(sym)
    src = open(prog, encoding='latin-1').read()
    pr = b8pretty.printer(src, names, desc)
    words = set(re.findall(r'\[([A-Z])', b8pretty.re.sub(r'"(?:/.|[^"])*"', '', src)))
    stale = [c for c in names if c not in pr.used and c not in words]
    ok = not stale
    bad += not ok
    pr.listing()
    print(f'{"PASS" if ok else "FAIL"}  {os.path.relpath(sym, ROOT)} names only letters '
          f'{os.path.basename(prog)} uses' + (f' (not: {" ".join(stale)})' if stale else ''))

# notes: counted stack effects against the comments
match = differ = 0
for txt in sorted(glob.glob(os.path.join(ROOT, 'games', '*.TXT'))):
    src = open(txt[:-4] + '.B8S', encoding='latin-1').read()
    tree, _ = b8pretty.parse(b8pretty.tokenize(src))
    eff = b8pretty.word_effects(tree)
    for m in re.finditer(r'"\s*([A-Z])\s*:?\s*\(\s*([^"()]*?)\s*--\s*([^"()]*?)\s*\)',
                         open(txt, encoding='latin-1').read()):
        w, ins, outs = m.groups()
        if w not in eff or any(x in ins + outs for x in ('|', ' or ', '..', '?')):
            continue          # a word not defined in the program, or an effect in prose
        n_in = len(ins.split())
        n_out = 1 if ' mod ' in outs else len(outs.split())
        if eff[w] == (n_in, n_out):
            match += 1
        else:
            differ += 1
            if verbose:
                print(f'NOTE  {os.path.basename(txt)} {w}: comment ( {ins} -- {outs} ), '
                      f'counted {eff[w][0]} in, {eff[w][1]} out')
print(f'NOTE  stack effects: {match} of {match + differ} counted as the comments give them')
print(f'NOTE  places shown as ?: {sum(unknown.values())}, in {len(unknown)} programs'
      + (''.join(f'\n        {k}: {v}' for k, v in sorted(unknown.items())) if verbose else ''))
print('all passed' if not bad else f'{bad} failed')
sys.exit(1 if bad else 0)
