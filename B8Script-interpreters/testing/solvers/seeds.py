"""Seed search: for a failing scripted test, keep its keys after the leading NULs
and try k leading NULs for k in a range, reporting the k where every text appears.
usage: seeds.py games|tweets GAME 'what' [kmax]"""
import sys, os
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                      # testing/
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))  # the repository
import test_games as tg
import test_tweets as tt
from ref import NeedKey

which, game, what = sys.argv[1:4]
kmax = int(sys.argv[4]) if len(sys.argv) > 4 else 600

if which == 'games':
    test = next(t for t in tg.TESTS if t[0] == game and t[1] == what)
    keys, texts = test[2], test[3]
    prog = open(os.path.join(tg.GAMES, game + '.B8S'), 'rb').read()
    Cls, steps = tg.Play, tg.STEPS.get(game, 20_000_000)
else:
    folder = next(f for f in tt.TESTS for t in tt.TESTS[f] if t[0] == game and t[1] == what)
    test = next(t for t in tt.TESTS[folder] if t[0] == game and t[1] == what)
    keys, texts = test[2], test[3]
    prog = open(tt.path(folder, game), 'rb').read()
    Cls, steps = tt.Play, 200_000_000

rest = keys.lstrip(b'\0')


def trial(k):
    r = Cls(prog, b'\0' * k + rest, checked=False)
    out = r.run(steps)
    return k, all(t in out for t in texts)


if __name__ == '__main__':
    with Pool(4) as p:
        for k, ok in p.imap(trial, range(kmax), chunksize=4):
            if ok:
                print('FOUND', k)
                p.terminate()
                break
        else:
            print('none below', kmax)
