"""HANGMAN's word string: the chained, shifted list in HANGMAN.TXT.

usage: hangman.py                  print the string for the words below
       hangman.py --show STRING     list the words a string holds
       hangman.py --make WORD ...   the string for chained 7-letter words of your own
       hangman.py --mixed N [SEED]  a string of N chained words from hangman.txt
       hangman.py --six ...         the same for 6-letter words (HANGMN28 in
                                    games/tweet280/), with --make or --show

HANGMAN (games/) keeps its words in one string, hidden the way WORDY's are
(docs/idioms.md, "Hiding words in a string"). The words are chained: each
word's last letter is the next word's first, so word n starts at byte 6n and
the string is 6 x 100 + 1 = 601 bytes. Each letter is stored 49 below its code,
a to z as 0 to I, so a reader of the program doesn't see the answers. Every
stored byte is printable and none is a quote or a slash.

HANGMN28, the tweet, hides its 6-letter words the same way: each byte is the
same, read as 17 below the letter's capital, since it prints capitals.

The words are below, in their chain order; the tests use them to know which
word a game picked.
"""

import sys, os, random
from collections import defaultdict

SHIFT = 49
LEN = 7
WORDS = '''heading gravity younger refresh hydrant tickets slipper respect turbine elevate episode explore equator reverse express storage entrant thought trumpet tsunami include emerald dungeon nucleus subject transit tourism machine example edition neutral luggage eastern nothing gourmet teacher rainbow workout turnips soprano outdoor revenue embrace exhibit thermal lantern numeral leisure extinct trainer recycle elegant typical lighter reflect texture elastic caravan natural logical lettuce element twister release evening garbage endless sapling genuine erosion neither raccoon network kingdom marbles stomach hundred dessert tornado orbital lobster reading gorilla attract thunder retreat theater rooftop patient tempest triumph housing gondola artwork knowing gradual limited diamond daytime eagerly'''.split()


def encode(words):
    for w in words:
        if len(w) != LEN or not all('a' <= c <= 'z' for c in w):
            raise SystemExit(f'not {LEN} letters a to z: {w!r}')
    for a, b in zip(words, words[1:]):
        if a[-1] != b[0]:
            raise SystemExit(f'not chained: {a} then {b}')
    text = words[0] + ''.join(w[1:] for w in words[1:])
    return ''.join(chr(ord(c) - SHIFT) for c in text)


def decode(s):
    if (len(s) - 1) % (LEN - 1) or not all('0' <= c <= 'I' for c in s):
        raise SystemExit('not a HANGMAN string')
    text = ''.join(chr(ord(c) + SHIFT) for c in s)
    return [text[(LEN - 1) * n:(LEN - 1) * n + LEN] for n in range((len(text) - 1) // (LEN - 1))]


def mixed(n, rnd):
    """n words from hangman.txt, each starting with the last one's last letter. A random walk
    soon runs into a letter few words start with, so each step leans towards a word whose last
    letter still has many words to go on with, and a walk that gets stuck starts again."""
    pool = [w.strip() for w in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hangman.txt')) if w.strip()]
    by_first = defaultdict(list)
    for w in pool:
        by_first[w[0]].append(w)
    while True:
        c = [rnd.choice(pool)]
        used = set(c)
        while len(c) < n:
            nxt = [w for w in by_first[c[-1][-1]] if w not in used]
            if not nxt:
                break
            nxt.sort(key=lambda w: rnd.random() * 3 - sum(x not in used for x in by_first[w[-1]]))
            w = nxt[0] if rnd.random() < 0.7 else rnd.choice(nxt)
            c.append(w)
            used.add(w)
        if len(c) == n:
            return c


if __name__ == '__main__':
    if sys.argv[1:2] == ['--six']:
        LEN = 6
        del sys.argv[1]
    if sys.argv[1:2] == ['--make']:
        n = len(sys.argv) - 2
        print(encode(sys.argv[2:]), f'({n} words: change 100R to {n}R)' if LEN == 7 else f'({n} words: change 12/ to {n}/)')
        sys.exit()
    if sys.argv[1:2] == ['--mixed']:
        n = int(sys.argv[2])
        rnd = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else None)
        print(encode(mixed(n, rnd)))
        sys.exit()
    if sys.argv[1:2] == ['--show']:
        print(' '.join(decode(sys.argv[2])))
    else:
        s = encode(WORDS)
        assert decode(s) == WORDS and len(s) == (LEN - 1) * len(WORDS) + 1
        print(s)
