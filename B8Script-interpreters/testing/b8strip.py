"""Strip a B8Script program of its comments and white space.

usage: b8strip.py [WRAP] SRC [OUT]  write the stripped program to OUT (or print it)
       b8strip.py --same A B        check that A and B hold the same code: equal
                                    once both are stripped (exit 1 if not)

The stripped program is one line, with no line end at all: the .B8S files in
this repository are kept that way. For an editor that can't take a long line,
WRAP breaks it into lines:
  --wrap       break it, at 79 columns, with CR LF line ends
  --width W    break it at W columns (and turn --wrap on)
  --lf, --cr   end lines with LF only, or CR only (and turn --wrap on)

A comment is a string dropped at once: '"text";', with white space allowed
between the closing quote and the ';'. It pushes an address and drops it, so
it does nothing, and taking it out changes nothing (unless a program works
out addresses inside its own text, which none of the games does). A comment
whose text starts with '!' is kept, as '"!text";': a note meant for the
stripped program too (put it outside loops: it runs). Use one only to mark a
setting a user may need to change for their own machine, such as Tiny BASIC's
Break key, so that someone holding only the stripped program can find it; keep
it to one short line, and every other comment ordinary.

White space is space, the other control characters and DEL. All of it goes,
except one space wherever taking it out would join two things into something
else. Only three characters look at the character after them, digits join
into numbers, and ')(' is an else, so a space is kept:
  - between two digits: '12 34' is two numbers, '1234' one (and '5 3~' stays
    so: the ~ negates the 3). Not after the character right after a '[',
    which is never part of a number: '[3 1r^;]' becomes '[31r^;]', the idle
    event's body '1r^;';
  - after a '[' : '[ ' is an anonymous block, and '[' before a letter would
    define that letter;
  - after a grave with a hex character next: '` b' executes, '`b' would load
    hex; and after a hex load, before a hex character, which it would load;
  - between ')' and '(': ') (' is a block end and then a block start that
    takes a flag, ')(' an else, which takes none.
A comment taken out counts as white space, so '5"c";3' becomes '5 3'.

Strings are kept exactly as they are, '/' escapes and all.

Wrapping. A line end is white space too, so it can go where a gap changes
nothing (see wrap_points): it takes the place of a kept space, or goes between
two characters that don't join, but never in a string, and never after a '['
('[' and a space is an anonymous block, but '[' and CR stops with W). Each
line end costs its bytes, and a dispatch each time it runs, so wrap puts one
after each word defined at the top level, where it runs once, and breaks a
line inside a word only where it would pass the width. A line that can't be
broken in time (a long string or hex load) stays long; b8strip.py lists those
lines, with where in SRC the string or hex load starts, so it can be split. Stripping a wrapped program gives
the one-line program back, so --same still works on it.
"""
import sys

HEX = b'0123456789ABCDEFabcdef'
DIG = b'0123456789'
QUOTE, SEMI, OPEN, GRAVE, SLASH = 0x22, 0x3B, 0x5B, 0x60, 0x2F
LPAR, RPAR, CLOSE = 0x28, 0x29, 0x5D


def blank(c):
    return c <= 32 or c == 127


def string_end(src, i):
    """src[i] is an opening quote: the index just past the closing quote."""
    j = i + 1
    while j < len(src) and src[j] != QUOTE:
        j += 2 if src[j] == SLASH else 1
    return j + 1


def strip(src):
    return strip_map(src)[0]


def strip_map(src):
    """The stripped program, and for each of its bytes the index in src it
    came from (b8sloc.py uses it). A space kept for a gap maps to the last
    byte of the gap."""
    out = bytearray()
    where = []
    gap = False            # white space or a comment since the last character kept
    inhex = False          # the last characters kept were a hex load
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if blank(c):
            gap = True
            i += 1
            continue
        if c == QUOTE:
            j = string_end(src, i)
            k = j
            while k < n and blank(src[k]):
                k += 1
            keep = None
            if k < n and src[k] == SEMI:
                if j - i > 2 and src[i + 1] == ord('!'):
                    keep = k                       # "!...": kept, with its ';'
                else:                              # a comment: drop it and its ';'
                    gap = True
                    i = k + 1
                    continue
        if gap and out:
            p = out[-1]
            if ((p in DIG and c in DIG and not (len(out) > 1 and out[-2] == OPEN)) or p == OPEN
                    or (p == GRAVE and c in HEX) or (inhex and c in HEX)
                    or (p == RPAR and c == LPAR)):
                out.append(32)
                where.append(i - 1)
        gap = False
        if c == QUOTE:
            out += src[i:j]
            where += range(i, j)
            inhex = False
            i = j
            if keep is not None:
                out.append(SEMI)
                where.append(keep)
                i = keep + 1
            continue
        # a hex load is a grave followed at once by a hex character, and runs
        # on while the characters that follow at once are hex
        p = out[-1] if out else 32
        inhex = c in HEX and (p == GRAVE or (inhex and p != 32))
        out.append(c)
        where.append(i)
        i += 1
    return bytes(out), where


def too_long(src, width=79):
    """The lines of src, wrapped at width, that are still longer than width,
    as (line, length, src_line, src_col): line counts from 1 in the wrapped
    copy, and src_line and src_col (from 1) are where, in src, the string or
    hex load that holds the line long starts, for whoever wants to break it."""
    s, where = strip_map(src)
    found = []
    for n, (a, b) in enumerate(wrap_lines(s, width), 1):
        if b - a <= width:
            continue
        # the first string or hex load that runs past the width
        i = a
        while i < b:
            if s[i] == QUOTE:
                j = string_end(s, i)
            elif s[i] == GRAVE and i + 1 < b and s[i + 1] in HEX:
                j = i + 1
                while j < b and s[j] in HEX:
                    j += 1
            else:
                i += 1
                continue
            if j - a > width:
                break
            i = j
        at = where[min(i, b - 1)]
        line = src.count(b'\n', 0, at) + 1
        col = at - (src.rfind(b'\n', 0, at) + 1) + 1
        found.append((n, b - a, line, col))
    return found


def wrap_points(s):
    """The places a line end can go in the stripped program s, in order, as
    (index, replace, after_word): the line end goes before s[index]; replace
    is True when s[index] is a kept space that the line end takes the place
    of; after_word is True right after a word or block defined at the top
    level, where the line end runs only once."""
    points = []
    square = paren = 0       # how deep in [ ] and ( ) the code is
    inhex = False            # the characters just before are a hex load
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        p = s[i - 1] if i else None
        if p is not None:
            if c == 32:
                if p != OPEN:                      # '[ ' must stay a space
                    points.append((i, True, False))
            elif p != 32 and not (
                    p == OPEN                          # '[' looks at the next character
                    or p == GRAVE                      # so does a grave
                    or (inhex and c in HEX)            # it would split a hex load
                    or (p in DIG and c in DIG)         # it would split a number
                    or (p == RPAR and c == LPAR)):     # it would undo an else
                points.append((i, False, p == CLOSE and square == 0 and paren == 0))
        if c == QUOTE:                             # a string: nothing inside it
            i = string_end(s, i)
            inhex = False
            continue
        if c == OPEN:
            square += 1
        elif c == CLOSE:
            square -= 1
        elif c == LPAR:
            paren += 1
        elif c == RPAR:
            paren -= 1
        inhex = c in HEX and (p == GRAVE or (inhex and p != 32))
        i += 1
    return points


def wrap(s, width=79, eol=b'\r\n'):
    """The stripped program s in lines of at most width characters where it
    can be, with a line end after every word defined at the top level."""
    return eol.join(s[a:b] for a, b in wrap_lines(s, width))


def wrap_lines(s, width=79):
    """Where wrap breaks s: each line as (start, end), indexes in s."""
    points = wrap_points(s)
    lines = []
    start = 0                # where the line being made starts in s
    k = 0                    # the first point not yet passed
    while True:
        while k < len(points) and points[k][0] <= start:
            k += 1
        rest = points[k:]
        word = next((q for q in rest if q[2]), None)
        if word and word[0] - start <= width:
            cut = word                             # the end of a word, if it fits
        elif len(s) - start <= width:
            cut = word                             # the rest fits: only a word's end
        else:
            fits = [q for q in rest if q[0] - start <= width]
            cut = fits[-1] if fits else (rest[0] if rest else None)
        if cut is None:
            lines.append((start, len(s)))
            return lines
        lines.append((start, cut[0]))
        start = cut[0] + 1 if cut[1] else cut[0]


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == '--same':
        x, y = (strip(open(f, 'rb').read()) for f in a[1:3])
        if x == y:
            print(f'same code: {a[1]} and {a[2]} ({len(x)} bytes stripped)')
            sys.exit(0)
        d = next((k for k in range(min(len(x), len(y))) if x[k] != y[k]), min(len(x), len(y)))
        print(f'DIFFERENT CODE at stripped byte {d}:\n  {a[1]}: {x[max(0, d-30):d+30]!r}\n  {a[2]}: {y[max(0, d-30):d+30]!r}')
        sys.exit(1)
    width, eol, wrapped = 79, b'\r\n', False
    while a and a[0].startswith('--'):
        o = a.pop(0)
        if o == '--wrap':
            wrapped = True
        elif o == '--width':
            width, wrapped = int(a.pop(0)), True
        elif o == '--lf':
            eol, wrapped = b'\n', True
        elif o == '--cr':
            eol, wrapped = b'\r', True
        else:
            sys.exit(f'b8strip.py: unknown option {o}')
    src = open(a[0], 'rb').read()
    s = strip(src)
    if wrapped:
        s = wrap(s, width, eol)
        long = too_long(src, width)
        if long:
            print(f'b8strip.py: {len(long)} line{"s" * (len(long) > 1)} longer than {width}: a string or a hex '
                  f'load can\'t be broken. To shorten one, split it in {a[0]}:', file=sys.stderr)
            for n, length, line, col in long:
                print(f'  wrapped line {n}: {length} characters; its string or hex load starts at line {line}, '
                      f'column {col}', file=sys.stderr)
    if len(a) > 1:
        open(a[1], 'wb').write(s)
    else:
        sys.stdout.buffer.write(s)
