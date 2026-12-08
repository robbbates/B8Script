"""Count B8Script commands and common idioms across the program corpus.

Run from the repository root:  python3 notes/corpus_stats.py
Add --old to read the language as it was before ^ and ~ changed (- before a digit
a negative literal, ^ XOR, ~ NOT): on a checkout from before that change, that
reproduces the tables in notes/rethink.md. Used for notes/rethink.md. Strings are collapsed to one '"' and hex loads to one
'`' before counting, so text inside them never counts as commands.
"""
import collections
import glob
import re
import sys

OLD = '--old' in sys.argv
FILES = sorted(set(glob.glob('games/*.B8S') + glob.glob('games/tweet*/*.B8S')
                   + glob.glob('programs/*.B8S') + glob.glob('programs/cpm/*.B8S')))
HEX = '0123456789ABCDEFabcdef'


def code(t):
    """Program text with each string reduced to '"' and each hex load to '`H'."""
    out, i, n = [], 0, len(t)
    while i < n:
        c = t[i]
        if c == '"':
            i += 1
            while i < n and t[i] != '"':
                i += 2 if t[i] == '/' else 1
            out.append('"')
            i += 1
        elif c == '`' and i + 1 < n and t[i + 1] in HEX:
            i += 1
            while i < n and t[i] in HEX:
                i += 1
            out.append('`H')
        else:
            out.append(c)
            i += 1
    return re.sub(r'\s+', ' ', ''.join(out))


def kind(s, i):
    c = s[i]
    nxt = s[i + 1] if i + 1 < len(s) else ''
    prev = s[i - 1] if i else ''
    if c.isdigit():
        return 'digits'
    if c.isupper():
        return 'A-Z call'
    if c.islower():
        return 'a-z variable'
    if c == '-':
        return '- negative' if OLD and nxt.isdigit() else '- subtract'
    if c == '~' and not OLD:
        return '~ negative' if prev.isdigit() else '~ negate'
    if c == '[':
        return '[X word' if nxt.isupper() else '[x variable' if nxt.islower() else '[ anonymous'
    if c == '`':
        return '` load' if nxt == 'H' else '` execute'
    return c


COMMON = {
    'x@1+:x!  increment, keep': r'([a-z])@1\+:\1!',
    'x@1+x!   increment': r'([a-z])@1\+\1!',
    'x@1-:x! / x@1-x!  decrement': r'([a-z])@1-:?\1!',
    'x@N+..x!  add a constant': r'([a-z])@(?!1\+)\d+\+:?\1!',
    'x@N-..x!  subtract a constant': r'([a-z])@(?!1-)\d+-:?\1!',
    'x@y@+..x!  add a variable': r'([a-z])@[a-z]@\+:?\1!',
    '0=  logical not': r'0=',
    ':x!  dup-store': r':[a-z]!',
    '{:}%  over': r'\{:\}%',
    '}:{  R@': r'\}:\{',
    '1-:  countdown': r'1-:',
    '/;  quotient only': r'/;',
    '/%;  remainder only': r'/%;',
    '[M/%;]  mod word defined': r'\[M/%;\]',
    '- digit after a forced space': r'- \d',
    "char code emitted  NN'": r"(?<![0-9])(3[2-9]|[4-9][0-9]|1[01][0-9]|12[0-6])'",
    'char code compared  NN= NN< NN>': r'(?<![0-9])(3[2-9]|[4-9][0-9]|1[01][0-9]|12[0-6])[=<>]',
    '256/; / 255&  byte split': r'256/;|255&',
    '[H / [D  hex print words': r'\[[HD]:',
    'n_ then ` load': r'_[^`]{0,4}`H',
}
BEFORE = {
    '-1 literal': r'(?<![0-9])-1(?![0-9])',
    '-1* / 0%-  negate': r'-1\*|0%-',
    '32768^  unsigned flip': r'32768\^',
}
AFTER = {
    '1x^ / 1x^;  add 1': r'(?<![0-9])1[a-z]\^',
    '1~x^  subtract 1': r'(?<![0-9])1~[a-z]\^',
    'N^ other constant to a variable': r'(?<![0-9])(?!1[a-z~])\d+~?[a-z]\^',
    'y@x^  add a variable': r'[a-z]@[a-z]\^',
    ':x^;  add, keep the value': r':[a-z]\^;',
    '^ on any other address': r'[^a-z0-9~@]\^|@\^',
    '1~ literal': r'(?<![0-9])1~',
    'N~  negative literal': r'\d~',
    '~  negate (not after a digit)': r'(?<![0-9])~',
    '~1-  bitwise NOT': r'~1-',
    '32768+  unsigned flip': r'32768\+',
    'the XOR word': r'\[[A-Z]\{:\}%\{:\}%&\{\|\}-\]',
}
IDIOMS = {**COMMON, **(BEFORE if OLD else AFTER)}


def main():
    counts, files, total = collections.Counter(), collections.defaultdict(set), 0
    idioms, ifiles = collections.Counter(), collections.defaultdict(set)
    for f in FILES:
        s = code(open(f, encoding='latin1').read())
        total += len(s.replace(' ', ''))
        for i, c in enumerate(s):
            if c != ' ':
                k = kind(s, i)
                counts[k] += 1
                files[k].add(f)
        for name, pat in IDIOMS.items():
            n = len(re.findall(pat, s))
            idioms[name] += n
            if n:
                ifiles[name].add(f)
    size = sum(len(open(f, 'rb').read()) for f in FILES)
    print(f'{len(FILES)} files, {total} characters of code, {size} bytes\n')
    print(f'{"command":16}{"uses":>7}{"%":>7}{"files":>7}')
    for k, v in counts.most_common():
        print(f'{k:16}{v:7}{100 * v / total:7.1f}{len(files[k]):7}')
    print(f'\n{"idiom":40}{"uses":>7}{"files":>7}')
    for k in IDIOMS:
        print(f'{k:40}{idioms[k]:7}{len(ifiles[k]):7}')


if __name__ == '__main__':
    main()
