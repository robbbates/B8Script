"""WORDY's word strings: the chained, shifted lists that go in WORDY.B8S.

usage: wordy.py [COUNT] [SEED]      print COUNT word strings (default 5)
       wordy.py --show STRING       list the words a string holds
       wordy.py --make WORD ...     the string for 16 chained words of your own

WORDY (games/tweet280/) keeps its 16 words in one string. The words are chained:
each word's last letter is the next word's first, so word n starts at byte 4n
and the string is 4 x 16 + 1 = 65 bytes. Each letter is stored 49 below its
code, a to z as 0 to I, so a reader of the program doesn't see the answers.
Every stored byte is printable and none is a quote or a slash.

The words come from wordy.txt, common, family-friendly 5-letter words, one a
line. A chain is a trail through a graph whose nodes are the 26 letters and
whose edges are the words (first letter to last); each string here is 16 words
of one random trail, no word twice. Paste a string over the one after the first
quote in WORDY.B8S (or WORDY.TXT) for a new set of words. The tests use
--show's decoding to know the words.
"""
import sys, os, random
from collections import defaultdict

N = 16          # words in a string: WORDY's code divides by 16
SHIFT = 49

here = os.path.dirname(os.path.abspath(__file__))
WORDS = [w.strip() for w in open(os.path.join(here, 'wordy.txt')) if w.strip()]


def encode(words):
    for w in words:
        if len(w) != 5 or not all('a' <= c <= 'z' for c in w):
            raise SystemExit(f'not 5 letters a to z: {w!r} (a capital S, say, would become a quote)')
    for a, b in zip(words, words[1:]):
        if a[-1] != b[0]:
            raise SystemExit(f'not chained: {a} then {b}')
    text = words[0] + ''.join(w[1:] for w in words[1:])
    return ''.join(chr(ord(c) - SHIFT) for c in text)


def decode(s):
    if len(s) != 4 * N + 1 or not all('0' <= c <= 'I' for c in s):
        raise SystemExit('not a WORDY string: it must be 65 characters, each 0 to 9, : ; < = > ? @ or A to I')
    text = ''.join(chr(ord(c) + SHIFT) for c in s)
    return [text[4 * n:4 * n + 5] for n in range((len(text) - 1) // 4)]


def chain(rnd):
    """N words from wordy.txt, each starting with the last one's last letter."""
    by_first = defaultdict(list)
    for w in WORDS:
        by_first[w[0]].append(w)
    while True:
        c = [rnd.choice(WORDS)]
        while len(c) < N:
            nxt = [w for w in by_first[c[-1][-1]] if w not in c]
            if not nxt:
                break
            c.append(rnd.choice(nxt))
        if len(c) == N:
            return c


if __name__ == '__main__':
    if sys.argv[1:2] == ['--make']:
        words = sys.argv[2:]
        if len(words) != N:
            raise SystemExit(f'give {N} words, not {len(words)}')
        print(encode(words))
        sys.exit()
    if sys.argv[1:2] == ['--show']:
        print(' '.join(decode(sys.argv[2])))
        sys.exit()
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    rnd = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else None)
    for _ in range(count):
        s = encode(chain(rnd))
        assert len(s) == 4 * N + 1 and '"' not in s and '/' not in s
        print(s)
