"""Seed search that checks the story, not only the texts: for MERCHANT and SUPERTRK, keep the
test's keys after the leading NULs and try 1, 2, 3 ... NULs until every pattern below is in the
output (for SUPERTRK, with exactly one Klingon hit, as the test's story needs).
usage: story.py MERCHANT|SUPERTRK   prints the first seed that fits"""
import os, sys, re
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                      # testing/
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))  # the repository
import test_games as tg
G = {'MERCHANT': (tg.waited(b'xb130\rt2s130\rfq')[1:], [rb'Day 1 of 40[\s\S]*Hold 30/30', rb'Day 3 of 40[\s\S]*Hold 0/30', rb'Stores filled\.', rb'You made a profit of']),
     'SUPERTRK': (tg.waited(b'xj41\rxp50\rxz500\rxq')[1:], [rb'Warp drive engaged\.[\s\S]*Condition  RED', rb'Klingon at \d,\d hit for \d+\.', rb'Klingon at \d,\d fires: \d+ units\.', rb'Shields    500', rb'Time is up\. The Klingons win\.'])}
g = sys.argv[1]; rest, pats = G[g]; prog = open(f'{ROOT}/games/{g}.B8S', 'rb').read()
def trial(k):
    r = tg.Play(prog, b'\0' * k + rest, checked=False); out = r.run(20_000_000)
    return k, all(re.search(p, out) for p in pats) and (g != 'SUPERTRK' or len(re.findall(rb'hit for', out)) == 1)
if __name__ == '__main__':
    with Pool(4) as p:
        for k, ok in p.imap(trial, range(1, 1500), chunksize=4):
            if ok: print(g, 'FOUND', k); p.terminate(); break
