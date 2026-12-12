"""The small-screen survey: for every program in games/ and programs/, the
widest column and lowest row it draws, whether it places the cursor, and the
C64 problem characters it prints.

usage: python3 experiments/small-screens/survey.py [NAME...]   (about 10 minutes for all)
"""
import os, sys, re
from screen import ROOT, BAD, programs, runs, play

want = {a.upper() for a in sys.argv[1:]}
print(f'{"program":30} {"cols":>4} {"rows":>4}  pos  C64 characters')
for p in programs():
    name = os.path.splitext(os.path.basename(p))[0]
    if want and name.upper() not in want:
        continue
    src = open(p, 'rb').read()
    w = h = 0; chars = set()
    for out in runs(p):
        _, c, r = play(out)
        w, h = max(w, c), max(h, r)
        chars |= set(chr(b) for b in re.sub(rb'\x1b\[[0-9;?]*[@-~]', b'', out) if b in BAD)
    pos = 'yes' if b'/~' in src else ''
    print(f'{os.path.relpath(p, ROOT):30} {w:4} {h:4}  {pos:3}  {" ".join(sorted(chars))}', flush=True)
