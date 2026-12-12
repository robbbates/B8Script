"""Print the screen of each named program as it was when it first drew its
widest column, so you can see what makes it wide.

usage: python3 experiments/small-screens/snapshot.py NAME...   (e.g. IDOL MINES)
"""
import os, sys
from screen import programs, runs, play, show

want = {a.upper() for a in sys.argv[1:]}
if not want:
    raise SystemExit(__doc__)
for p in programs():
    name = os.path.splitext(os.path.basename(p))[0]
    if name.upper() not in want:
        continue
    best = ({}, 0)
    for out in runs(p):
        g, c, _ = play(out)
        if c > best[1]:
            best = (g, c)
    print(f'===== {name} (widest column {best[1]}) =====')
    print(show(best[0]))
    print()
