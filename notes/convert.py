"""Convert B8Script programs to the language of December 2026 (notes/rethink.md).

usage: python3 notes/convert.py upd FILE...    ^ adds to a cell: the increment idioms
       python3 notes/convert.py neg FILE...    ~ negates, - always subtracts

Each stage rewrites the files in place, and only their code: strings (and so
comments, which are strings) are left alone. Each prints what it changed.
Run them on the commented NAME.TXT files, then strip each to its NAME.B8S
with b8strip.py.

upd: a variable's fetch, an add and a store back to it, with or without the
dup that keeps the sum, becomes ^ ( n addr -- new ):
    x@1+:x!  -> 1x^       x@1+x!  -> 1x^;      x@1-:x! -> -1x^     x@N-x! -> -Nx^;
    x@y@+:x! -> y@x^      x@y@+x! -> y@x^;     x@+:x!  -> x^       x@+x!  -> x^;
    (:x@+x! is the last with a dup before it: :x^;)
White space may sit between the parts. A digit or a '-' just before the
replacement gets a space when the replacement starts with a digit, so that
it can't join a number or make one negative.

neg: a negative literal -N becomes N~; -1* and 0%- (negate) become ~; and
the space a subtracting '-' needed before a digit goes ("- 3" -> "-3"). The
bitwise-NOT sites (~ that isn't a negative literal's) are not touched here:
they need to be read one by one (see notes/rethink.md). It reports them.

SITES holds the conversions made by hand, as (file, old, new, count): each
was checked by reading the program (see the notes beside each).
"""
import re
import sys


# Files that keep code in strings: a string that ends with ] and is then stored,
# not dropped or printed, is a handler run by jumping to it (TINYBAS's keywords).
CODE_STRINGS = ('programs/TINYBAS.TXT',)
CODESTR = False


def code_spans(t):
    """(start, end) of each stretch of code: everything outside strings, and in
    a CODE_STRINGS file the text of a code string too."""
    i, n, st = 0, len(t), 0
    while i < n:
        if t[i] == '"':
            j = i + 1
            while j < n and t[j] != '"':
                j += 2 if t[j] == '/' else 1
            if CODESTR and t[j - 1] == ']' and t[j + 1:j + 2] not in (';', '$'):
                yield st, i
                yield i + 1, j            # the code string's text
                i = st = j + 1
                continue
            yield st, i
            i = j + 1
            st = i
        else:
            i += 1
    yield st, n


def in_code(t, fn):
    """Apply fn to each stretch of code; strings stay as they are."""
    out, last = [], 0
    for a, b in code_spans(t):
        out.append(t[last:a])
        out.append(fn(t[a:b], t[:a]))
        last = b
    out.append(t[last:])
    return ''.join(out)


W = r'[ \t]*'
NOTLET = r'(?<![\[`])'                # a variable, not [x (a grave's hex: below)
UPD = [
    # x@N+ x! and x@N- x! (N may be negative)
    (re.compile(NOTLET + r'([a-z])@' + W + r'(-?\d+)' + W + r'([+-])' + W + r'(:?)' + W + r'\1!'),
     lambda m: None if int(m.group(2)) == 0 else
     f'{int(m.group(2)) * (1 if m.group(3) == "+" else -1)}{m.group(1)}^' + ('' if m.group(4) else ';')),
    # x@y@+ x!  and  y@x@+ x!
    (re.compile(NOTLET + r'([a-z])@' + W + r'([a-z])@' + W + r'\+' + W + r'(:?)' + W + r'\1!'),
     lambda m: f'{m.group(2)}@{m.group(1)}^' + ('' if m.group(3) else ';')),
    (re.compile(NOTLET + r'([a-z])@' + W + r'([a-z])@' + W + r'\+' + W + r'(:?)' + W + r'\2!'),
     lambda m: f'{m.group(1)}@{m.group(2)}^' + ('' if m.group(3) else ';')),
    # x@+ x!: n is on the stack already
    (re.compile(NOTLET + r'([a-z])@' + W + r'\+' + W + r'(:?)' + W + r'\1!'),
     lambda m: f'{m.group(1)}^' + ('' if m.group(2) else ';')),
]


def sub_safe(pat, fn, s, before, log):
    """re.sub, but a replacement that starts with a digit gets a space after a
    digit or a '-' (which would join it into a number, or make it negative)."""
    out, last = [], 0
    for m in pat.finditer(s):
        r = fn(m)
        if r is None:
            continue
        k = m.start()                    # after a grave, a-f is hex
        while k and s[k - 1] in '0123456789ABCDEFabcdef':
            k -= 1
        if k and s[k - 1] == '`':
            continue
        prev = (s[:m.start()] or before[-1:] or ' ')[-1:]
        if r[0].isdigit() and (prev.isdigit() or prev == '-'):
            r = ' ' + r
        out.append(s[last:m.start()])
        out.append(r)
        log.append((m.group(0), r))
        last = m.end()
    out.append(s[last:])
    return ''.join(out)


def upd(t, log):
    def fn(code, before):
        for pat, rep in UPD:
            code = sub_safe(pat, rep, code, before, log)
        return code
    return in_code(t, fn)


# ---------------------------------------------------------------- neg

def code_mask(t):
    """For each character of t, whether it is code."""
    mask = [False] * len(t)
    for a, b in code_spans(t):
        for i in range(a, b):
            mask[i] = True
    return mask


def nots(t, log):
    """The bitwise NOT sites that two rules settle (run before SITES):
    a=~( a=~) a=~\\  ->  a-( a-) a-\\   a difference is nonzero exactly when the
                                       two are not equal, and ( ) \\ take any
                                       nonzero as true;
    :( a 0)~( b 0)  ->  ( a 0)( b 0)  the else, which takes no flag, instead of
                                       a second test of the flag, turned round."""
    def fn(code, before):
        def r1(m):
            log.append((m.group(0), '-' + m.group(1)))
            return '-' + m.group(1)
        return re.sub(r'=[ \t]*~[ \t]*([()\\])', r1, code)
    t = in_code(t, fn)
    while True:
        mask = code_mask(t)
        for m in re.finditer(r'\)~\(', t):
            if not mask[m.start() + 1]:
                continue
            d, o = 0, None                  # the '(' this ')' closes
            for i in range(m.start(), -1, -1):
                if not mask[i]:
                    continue
                d += (t[i] == ')') - (t[i] == '(')
                if d == 0:
                    o = i
                    break
            k = o - 1 if o is not None else -1
            while k >= 0 and t[k] in ' \t':
                k -= 1
            if k >= 0 and mask[k] and t[k] == ':':
                log.append((t[k:k + 12] + '...' + t[m.start():m.end()], 'else'))
                t = t[:k] + t[k + 1:m.start() + 1] + t[m.start() + 2:]
                break
        else:
            return t


NEGLIT = re.compile(r'-(\d+)')
NEGATE = re.compile(r'-1\*|(?<!\d)0%-(?!\d)')
SPACE = re.compile(r'-[ \t]+(?=\d)')


def neg(t, log):
    def fn(code, before):
        # negate first: -1* is a negative literal and a multiply
        def rep_negate(m):
            log.append((m.group(0), '~'))
            return '~'
        code = NEGATE.sub(rep_negate, code)
        out, i, n = [], 0, len(code)
        while i < n:
            c = code[i]
            if c == '-' and i + 1 < n and code[i + 1].isdigit():
                j = i + 1
                while j < n and code[j].isdigit():
                    j += 1
                prev = (code[:i] or before[-1:] or ' ')[-1:]
                r = code[i + 1:j] + '~'
                if prev.isdigit():
                    r = ' ' + r          # 5-3 was 5 and -3: now 5 3~
                out.append(r)
                log.append((code[i:j], r))
                i = j
            elif c == '-':
                m = SPACE.match(code, i)
                if m:                    # a subtract that needed its space
                    out.append('-')
                    log.append((m.group(0), '-'))
                    i = m.end()
                else:
                    out.append(c)
                    i += 1
            elif c.isdigit():
                j = i
                while j < n and code[j].isdigit():
                    j += 1
                out.append(code[i:j])
                i = j
            else:
                out.append(c)
                i += 1
        return ''.join(out)
    return in_code(t, fn)


# ---------------------------------------------------------------- by hand

SITES = {
    'upd': [
        # ^ was XOR. 32768^ flips the sign bit for an unsigned compare;
        # 32768+ does the same, as bit 15's carry falls off the top.
        ('programs/cpm/LEDIT.TXT', '32768^', '32768+', 8),
        ('programs/MON.TXT', '32768^', '32768+', 2),
        ('programs/TINYBAS.TXT', '32768^', '32768+', 2),
        # CHESS: a board byte is 0 (empty), 1-6 (white), 8 (border) or 9-14
        # (black), and 8^8>( is true for white. :8<&( is too: it leaves the
        # byte itself, nonzero exactly for 1-6. c is only ever 0 or 8 (set
        # by a@,98=8&c!), and every constant XORed with it has bit 3 set,
        # so c@K^ is K-c.
        ('games/CHESS.TXT', '8^8>(', ':8<&(', 20),
        ('games/CHESS.TXT', 'c@8^c!', '8c@-c!', 6),
        ('games/CHESS.TXT', 'c@14^', '14c@-', 1),
        ('games/CHESS.TXT', 'c@12^', '12c@-', 1),
        ('games/CHESS.TXT', 'c@9^', '9c@-', 3),
        ('games/CHESS.TXT', 'c@8^', '8c@-', 3),
        # FIFTEEN: the opposite of direction l (0-3) is l XOR 2; l starts at
        # 9, which no direction matches. k is the opposite of l exactly when
        # l = (k+2)&3. (l@2+3& would make the 9 match direction 3.)
        ('games/FIFTEEN.TXT', 'l@2^=', '2+3&l@=', 1),
        # The tiny Lights games: every byte is 0 or 1, so 1 XOR b is 1-b
        ('games/tweet140/LIGHTK.TXT', '1^', '1%-', 1),
        ('games/tweet140/LIGHTR14.TXT', '1^', '1%-', 1),
        ('games/tweet140/LIGHTS14.TXT', '1^', '1%-', 1),
        # TICTAC: the bit was set with m@| just before, so XOR clears it: m-v
        ('games/tweet280/TICTAC.TXT', '%:m@^m!%', '%:m@%-m!%', 1),
        # IDOL's save code: each 6-bit value v becomes r-v mod 64 (r a draw
        # of 64R), which undoes itself as XOR did. The mask keeps it 0-63:
        # the value picks one of 64 letters. Old save codes no longer load.
        ('games/IDOL.TXT', '64R^', '64R%- 63&', 1),
        # LIGHTS: real XOR, a row with a bit or a row with its copy: the word X
        ('games/LIGHTS.TXT', 'b@^ %!', 'b@X %!', 2),
        ('games/LIGHTS.TXT', '31& ^ %!', '31& X %!', 1),
        ('games/LIGHTS.TXT', 'h@+@ ^ d!', 'h@+@ X d!', 1),
        # NIM357: the nim-sum is real XOR too (the word Z; Z, not X, which
        # NIM357 already uses). The rest of its changes, made to fit 280
        # characters with the word, are by hand in the file.
        ('games/tweet280/NIM357.TXT', ':x@^x!', ':x@Zx!', 1),
        ('games/tweet280/NIM357.TXT', ':x@^x@0=+', ':x@Zx@0=+', 1),
    ],
    'neg': [
        # Flags NOTed by 0= (C, D, <, > give -1 or 0; the result is only tested)
        ('programs/TINYBAS.TXT', '7|<~', '7|<0=', 2),
        ('programs/TINYBAS.TXT', 'C~(1x!0)', 'C0=(1x!0)', 5),
        ('programs/TINYBAS.TXT', '<~(3x!0)', '<0=(3x!0)', 1),
        ('games/SUPERTRK.TXT', 'D ~\\', 'D 0=\\', 3),
        ('games/SUPERTRK.TXT', 'd@1<| ~)', 'd@1<| 0=)', 1),
        ('games/KLONDIKE.TXT', 'p@>~)', 'p@>0=)', 1),
        ('games/WUMPUS.TXT', 'k@>~)', 'k@>0=)', 1),
        ('games/TRADER.TXT', 'c@113=| ~)', 'c@113=| 0=)', 1),
        ('games/HANGMAN.TXT', 'm@5>| ~:(', 'm@5>| 0=:(', 1),
        # TINYBAS's quote toggle: o is 0 (G sets it) or -1, tested only
        ('programs/TINYBAS.TXT', 'o@~o!', 'o@0=o!', 2),
        # None of several: NOT a & NOT b is NOT (a | b), one 0= for all
        ('programs/TINYBAS.TXT', 'o@32=~o@58=~&o@40=~&(', 'o@32=o@58=|o@40=|0=(', 1),
        ('programs/TINYBAS.TXT', ':34=~%13=~&', ':34=%13=|0=', 4),
        ('games/WUMPUS.TXT', 'k@>~ g@0=&)', 'k@>g@|0=)', 1),
        ('games/DUNGEON.TXT', '35= ~ t@O 0= & t@z@= ~ &]', '35= t@O| t@z@=| 0=]', 1),
        # Not-equal ANDed with a -1/0 flag: -1 & d is d, nonzero when not equal
        ('programs/TINYBAS.TXT', 'f@10-@u@=~&', 'f@10-@u@-&', 2),
        ('programs/TINYBAS.TXT', ',:u@,=%32=~&', ',:u@,=%32-&', 2),
        ('programs/TINYBAS.TXT', 'l@0=j@,34=~&)', 'l@0=j@,34-&)', 1),
        ('games/DUNGEON.TXT', 'c@113=~& )', 'c@113-& )', 1),
        # NOT (x = 0) where only nonzero matters: x itself (h is only tested)
        ('programs/TINYBAS.TXT', 'd@1=y@1-,0=~&:h!', 'd@1=y@1-,&:h!', 1),
        ('programs/TINYBAS.TXT', 'l@0=~( l@n@.', 'l@( l@n@.', 1),
        ('games/SUPERTRK.TXT', 'a@b@C,0=~:(', 'a@b@C,:(', 1),
        # NOT (x > 0) is x < 1
        ('programs/TINYBAS.TXT', '0>~\n', '1<\n', 1),
        # Else by NOT across a line or a comment: a real else, )(
        ('programs/TINYBAS.TXT', '0<:(n@(m@,d@.1m^;1d^;-1n^)0)\n ~(',
         '0<(n@(m@,d@.1m^;1d^;-1n^)0)(\n ', 1),
        ('programs/TINYBAS.TXT', '127>:(', '127>(', 1),
        ('programs/TINYBAS.TXT', '32o! 0)\n', '32o! 0)(\n', 1),
        ('programs/TINYBAS.TXT', '~( a@\'a@o! 0)', 'a@\'a@o! 0)', 1),
        # T: o (in a string) is only tested by o@(: store true as 1
        ('programs/TINYBAS.TXT', 'o@:( a@n@.1n^; 1m^; a@34=(0o!0) 0)',
         'o@( a@n@.1n^; 1m^; a@34=(0o!0) 0)(', 1),
        ('programs/TINYBAS.TXT', '~(\n   a@34=:( a@n@.1n^; 1m^; -1o! 0)',
         'a@34=( a@n@.1n^; 1m^; 1o! 0)(', 1),
        ('programs/TINYBAS.TXT', '~( a@32=:( 1m^; 0)', 'a@32=( 1m^; 0)(', 1),
        ('programs/TINYBAS.TXT', '~( 0l! a@63=', '0l! a@63=', 1),
        ('programs/cpm/HEXDUMP.TXT', ':e@<:{( d@+c! L 0)}~(', ':e@<( d@+c! L 0)(', 1),
        # NOT of a value (a AND NOT b): ~1-
        ('games/IDOL.TXT', '26G@25G@~&', '26G@25G@~1-&', 2),
    ],
}


def main():
    stage, files = sys.argv[1], sys.argv[2:]
    root = __file__.rsplit('/notes/', 1)[0] if '/notes/' in __file__ else '.'
    global CODESTR
    for f in files:
        t = open(f, encoding='latin1').read()
        CODESTR = f.endswith(CODE_STRINGS)
        log = []
        if stage == 'neg':
            t = nots(t, log)
        for sf, old, new, k in SITES[stage]:
            if f.endswith(sf):
                got = 0

                def rep(code, before, old=old, new=new):
                    nonlocal got
                    got += code.count(old)
                    return code.replace(old, new)
                t = in_code(t, rep)
                if got != k:
                    sys.exit(f'{f}: {old!r} found {got} times, not {k}')
                log.append((f'{old} x{k}', new))
        t = {'upd': upd, 'neg': neg}[stage](t, log)
        if log:
            open(f, 'w', encoding='latin1').write(t)
            print(f'{f}: {len(log)} changes')
            for a, b in log:
                print(f'    {a!r:24} -> {b!r}')
    del root


if __name__ == '__main__':
    main()
