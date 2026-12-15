#!/usr/bin/env python3
r"""Pretty-print a B8Script program: the stripper in reverse.

usage: b8pretty.py PROGRAM [NAMES]     print the listing

PROGRAM is a .B8S or a .TXT (comments are left out, as b8strip.py leaves them
out). NAMES is an optional names file, such as ../../games/MASTER.SYM.

Each line of the listing is one statement in infix pseudo-code, with the
source it came from on the right:

    word K ( -- 1 )                       | [K
        t1 = 0
        repeat {                          | 0 1(
            r += 1                        | ;1r^
            t2, t3 = pollkey(1ms)         | ;1?
            t1 = t2
        } while t2 = 0                    | ;:0=)
        return t1                         | ]

Read the right-hand column top to bottom and you have the whole program back,
so the listing explains the code without hiding any of it.

How it works: it runs the program symbolically. The stack holds expressions
(r * 75 + 74) instead of numbers, and a line is printed whenever something
happens that a reader must see: a store, a print, a call, a block.
  - Words' stack effects are worked out by counting: K ( -- 1 ).
  - Values carried on the stack round a loop or out of an if get names (t1,
    t2 ...), and so does anything with a side effect (a key read, a call), so
    the listing shows things in the order they really happen.
  - Switch arms that leave values, p@1=(4 5 0)p@2=(4 3 0), set the same
    names in each arm; a pair of if-blocks that each take a value, an if and
    an else, both see the same stack.
  - A guard, :(...0)\, runs its block only on the way out, so the code after
    the break doesn't see what the block took.
  - A loop that ends only at its break, 1(...1), shows as repeat { } again,
    and leaves what the stack held at the break.
  - An else, a ( written right after a ), shows as else { }. It sees the
    stack the block before it saw, and the two arms are taken to leave the
    same. A chain of them, )( ... )( ..., is a case ladder: a block that
    starts by leaving with \ hands over to the next, so its test goes into
    its head, :110-\ as else if t = 110 { }, and the last shows as else { }.

The names file gives the letters names, one per line, with # for comments:
    s secret              a variable: the letter, then its name
    R random  ( n -- r )  a number 0..n-1
                          a word: the letter, its name, then a stack effect
                          and a note, both optional
The stack effect, if given, names the word's inputs in the listing and
replaces the one worked out by counting: use it for a word that fools the
count. Names also show inside strings: "/t: " lists as "{try}: ".

What it can't do: it assumes each block leaves the stack the same however it
ends, so a word whose early exit leaves a different stack may count one off
(a few in IDOL do; the names file can set them right), and a value it can't
follow shows as ?. Return-stack tricks ({ } as goto or eval) are listed as
they are (rpush, rpop), not followed. test_pretty.py checks it on every
program in the repository.
"""
import re
import sys

BIN = {'+': ('+', 4), '-': ('-', 4), '*': ('*', 5), '&': ('&', 2), '|': ('|', 1),
       '<': ('<', 3), '=': ('=', 3), '>': ('>', 3)}
HEX = set('0123456789ABCDEFabcdef')


# ---------------------------------------------------------------- tokens

class Tok:
    def __init__(self, kind, val, src):
        self.kind, self.val, self.src = kind, val, src

    def __repr__(self):
        return f'{self.kind}:{self.src}'


def tokenize(s):
    toks, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c == '\0':
            break
        if ord(c) <= 32 or ord(c) == 127:
            i += 1
            continue
        if c.isdigit():
            j = i + 1
            while j < n and s[j].isdigit():
                j += 1
            v = int(s[i:j])
            if j < n and s[j] == '~':          # N~ is the literal -N
                v, j = -v, j + 1
            v = ((v + 32768) & 0xFFFF) - 32768
            toks.append(Tok('num', v, s[i:j]))
            i = j
        elif c == '"':
            j = i + 1
            while j < n and s[j] != '"':
                j += 2 if s[j] == '/' else 1
            k = j + 1
            while k < n and (ord(s[k]) <= 32 or ord(s[k]) == 127):
                k += 1
            if k < n and s[k] == ';' and not s[i + 1:j].startswith('!'):
                i = k + 1           # a comment, as b8strip.py sees one: skip it
                continue
            toks.append(Tok('str', s[i + 1:j], s[i:j + 1]))
            i = j + 1
        elif c == '[':
            nx = s[i + 1] if i + 1 < n else ' '
            toks.append(Tok('def', nx, s[i:i + 2]))
            i += 2
        elif c == '`':
            j = i + 1
            while j < n and s[j] in HEX:
                j += 1
            toks.append(Tok('mc', s[i + 1:j], s[i:j]))
            i = j
        elif c.islower():
            toks.append(Tok('var', c, c))
            i += 1
        elif c.isupper():
            toks.append(Tok('call', c, c))
            i += 1
        elif c == '(' and i > 0 and s[i - 1] == ')':
            toks.append(Tok('op', 'else', c))    # )( : an else, which takes no flag
            i += 1
        else:
            toks.append(Tok('op', c, c))
            i += 1
    return toks


# ---------------------------------------------------------------- tree

class Block:                      # ( ... ), or an else: )( ... )
    def __init__(self, items, is_else=False):
        self.items, self.is_else = items, is_else


class Def:                        # [X ... ]  [x ... ]  [ ... ]
    def __init__(self, name, items, src):
        self.name, self.items, self.src = name, items, src


def parse(toks, i=0, closer=None):
    items = []
    while i < len(toks):
        t = toks[i]
        if t.kind == 'op' and t.val in ')]':
            return items, i + 1
        if t.kind == 'op' and t.val in ('(', 'else'):
            body, i = parse(toks, i + 1, ')')
            items.append(Block(body, t.val == 'else'))
        elif t.kind == 'def':
            body, i = parse(toks, i + 1, ']')
            items.append(Def(t.val, body, t.src))
        else:
            items.append(t)
            i += 1
    return items, i


# ---------------------------------------------------------------- counting

def dollar_args(text):
    return 2 * len(re.findall(r'/~', re.sub(r'//', '', text)))


def is_again(blk):
    last = blk.items[-1] if blk.items else None
    return isinstance(last, Tok) and last.kind == 'num' and last.val != 0


def is_if(blk):
    last = blk.items[-1] if blk.items else None
    return isinstance(last, Tok) and last.kind == 'num' and last.val == 0


def count(items, eff):
    """Stack depth after items, and the lowest it went (from 0)."""
    d = mn = 0
    prev = None
    sw = None
    brk = None
    base = None                           # the depth the last block started at

    def move(pop, push):
        nonlocal d, mn
        d -= pop
        mn = min(mn, d)
        d += push

    for idx, t in enumerate(items):
        if isinstance(t, Block) and t.is_else and base is not None:
            # an else runs instead of the block before it, from the depth that
            # one started at, and is taken to leave the same
            bd, bmn, _ = count(t.items, eff)
            mn = min(mn, base + bmn, base + bd - 1)
            continue
        if isinstance(t, Block):
            if not t.is_else:
                move(1, 0)
            base = d
            bd, bmn, bbrk = count(t.items, eff)
            mn = min(mn, d + bmn, d + bd - 1)
            k = bd - 1                        # the closing flag is popped
            if is_again(t) and bbrk is not None:
                k = bbrk                      # it only ends at its break
            nx = items[idx + 1] if idx + 1 < len(items) else None
            if is_if(t) and k < 0 and isinstance(nx, Tok) and nx.val == '\\':
                # a guard: :( ...0)\ The block runs only on the way out, so
                # the code after the break never sees what it took.
                k = 0
                sw = None
            elif is_if(t) and k != 0:
                # an arm of a switch that leaves values: p@1=(4 5 0)p@2=(4 3 0)
                # Only one arm runs, so arms in a row count once.
                if sw != (d, k):
                    d += k
                sw = (d, k)
            else:
                d += k
                sw = None
        elif isinstance(t, Def):
            move(0, 1 if t.name == ' ' else 0)
        elif t.kind in ('num', 'str', 'var'):
            move(0, 1)
        elif t.kind == 'call':
            move(*eff.get(t.val, (0, 0)))
        elif t.kind == 'mc':
            move(1, 1 if t.val else 0)
        else:
            c = t.val
            if c in BIN or c == '^':
                move(2, 1)
            elif c == '?':
                # 0? and n~? leave the key; any other n? the key and the time left
                one = prev is not None and (prev.kind == 'num' and prev.val <= 0 or prev.val == '~')
                move(1, 1 if one else 2)
            elif c in '~@,_':
                move(1, 1)
            elif c == ':':
                move(1, 2)
            elif c in ';\'#{\\':
                move(1, 0)
                if c == '\\' and brk is None:
                    brk = d
            elif c == '%' or c == '/':
                move(2, 2)
            elif c == '}':
                move(0, 1)
            elif c in '!.':
                move(2, 0)
            elif c == '$':
                k = dollar_args(prev.val) if prev is not None and prev.kind == 'str' else 0
                move(1 + k, 0)
        prev = t if not isinstance(t, (Block, Def)) else None
    return d, mn, brk


def sym_effects(desc):
    out = {}
    for w, d in desc.items():
        m = re.search(r'\(([^()]*)--([^()]*)\)', d)
        if w.isupper() and m:
            out[w] = (len(m.group(1).split()), len(m.group(2).split()))
    return out


def word_effects(tree, fixed=None):
    fixed = fixed or {}
    defs = []

    def walk(items):
        for t in items:
            if isinstance(t, Def):
                if t.name.isupper():
                    defs.append(t)
                walk(t.items)
            elif isinstance(t, Block):
                walk(t.items)

    walk(tree)
    eff = {}
    for _ in range(4):                       # until calls to later words settle
        for df in defs:
            d, mn, _ = count(df.items, eff)
            eff[df.name] = fixed.get(df.name, (-mn, d - mn))
    return eff


# ---------------------------------------------------------------- symbolic run

class E:
    """An expression on the symbolic stack."""
    def __init__(self, text, prec=9, side=False, lit=None, flag=False, sw=None):
        self.text, self.prec, self.side, self.lit, self.flag = text, prec, side, lit, flag
        self.sw = sw

    def p(self, prec):
        return f'({self.text})' if self.prec < prec else self.text


CHARNAMES = {13: 'CR', 10: 'LF', 32: 'space', 27: 'ESC', 8: 'BS', 7: 'BEL', 9: 'TAB'}


class Printer:
    def __init__(self, tree, names, desc, used=None):
        self.names, self.desc = names, desc
        self.eff = word_effects(tree, sym_effects(desc))
        self.lines = []          # (indent, text, src)
        self.src = ''
        self.ntemp = 0
        self.tree = tree
        self.brk = []
        self.last_arm = None
        self.last_block = None   # (stack before, stack after) the last block: for an else
        self.case = False        # the next block is a case of a ladder (see case_head)
        # the variables the program uses: a parameter name in a names file
        # that would read as one of them gets a ' added
        self.used = used if used is not None else set('abcdefghijklmnopqrstuvwxyz')

    # -- naming
    def vname(self, c):
        return self.names.get(c, c)

    def wname(self, c):
        return self.names.get(c, c)

    def temp(self):
        self.ntemp += 1
        return f't{self.ntemp}'

    # -- output
    def addsrc(self, txt):
        # keep the one space the stripper keeps, so the column reads back exactly
        if self.src and txt and self.src[-1].isdigit() and txt[0].isdigit():
            txt = ' ' + txt
        self.src += txt

    def emit(self, ind, text, take=True):
        src = self.src if take else ''
        if take:
            self.src = ''
        self.lines.append((ind, text, src))

    def settle(self, st, ind):
        """Give every side-effecting expression on the stack a temp, in order,
        so the listing shows things happening in the order they really do."""
        for i, e in enumerate(st):
            if e.side:
                t = self.temp()
                self.emit(ind, f'{t} = {e.text}')
                st[i] = E(t)

    @staticmethod
    def atomic(e):
        return e.lit is not None or re.fullmatch(r't\d+|in\d+|"[^"]*"|&?\w+', e.text) and not e.side

    def freeze(self, st, ind):
        """Before a call: a word may change any variable, so give a temp to
        every stack value that reads one."""
        for i, e in enumerate(st):
            if not e.side and e.lit is None and not re.fullmatch(r't\d+|in\d+|"[^"]*"|&\w+|<code block>', e.text):
                t = self.temp()
                self.emit(ind, f'{t} = {e.text}', take=False)
                st[i] = E(t)

    def protect(self, st, ind, var):
        """Before var changes, freeze stack expressions that read it."""
        pat = re.compile(r'(?<![\w&])' + re.escape(var) + r'(?!\w)')
        for i, e in enumerate(st):
            if e.lit is None and (var == '*mem*' and ('[' in e.text or '(' in e.text)
                                  or var != '*mem*' and pat.search(e.text)):
                t = self.temp()
                self.emit(ind, f'{t} = {e.text}', take=False)
                st[i] = E(t)

    def pretty_str(self, s):
        out, i = '', 0
        while i < len(s):
            c = s[i]
            if c == '/' and i + 1 < len(s):
                d = s[i + 1]
                i += 2
                if d.islower():
                    out += '{' + self.vname(d) + '}'
                elif d == '{':
                    out += '{cls}'
                elif d == '}':
                    out += '{clear-eol}'
                elif d == '|':
                    out += '{cursor on}'
                elif d == '`':
                    out += '{cursor off}'
                elif d == '~':
                    out += '{at}'
                elif d == 'M':
                    out += '{CR}'
                elif d == 'J':
                    out += '{LF}'
                elif d == '[':
                    out += '{ESC}'
                elif '@' <= d <= '_':
                    out += '{^' + d + '}'
                else:
                    out += d
            else:
                out += c
                i += 1
        return '"' + out + '"'

    # -- the run
    def run(self, items, st, ind, ctx, under):
        """ctx: 'top', 'word' or 'block'.  under: names for values taken from
        below this level (a list, used from the end)."""

        def pop():
            if st:
                return st.pop()
            if under:
                return E(under.pop())
            return E('?')

        i = 0
        while i < len(items):
            t = items[i]
            nxt = items[i + 1] if i + 1 < len(items) else None
            nop = nxt.val if isinstance(nxt, Tok) and nxt.kind == 'op' else None

            if isinstance(t, Def):
                self.do_def(t, st, ind)
                i += 1
                continue
            if isinstance(t, Block):
                self.do_block(t, st, ind, ctx, under, pop, nxt)
                i += 1
                continue

            self.addsrc(t.src)
            k = t.kind
            if k == 'num':
                st.append(E(str(t.val), lit=t.val))
            elif k == 'str':
                if nop == '$':
                    self.src += '$'
                    n = dollar_args(t.val)
                    args = [pop() for _ in range(n)][::-1]
                    self.settle(st, ind)
                    at = ''
                    if args:
                        pairs = [f'{args[j].text},{args[j + 1].text}' for j in range(0, n, 2)]
                        at = ' at ' + '; '.join(pairs[::-1])
                    self.emit(ind, f'print{at} {self.pretty_str(t.val)}')
                    i += 1
                else:
                    st.append(E(self.pretty_str(t.val)))
            elif k == 'var':
                v = self.vname(t.val)
                if nop == '@':
                    self.src += '@'
                    st.append(E(v))
                    i += 1
                elif nop == '!':
                    self.src += '!'
                    val = pop()
                    self.protect(st, ind, v)
                    self.settle(st, ind)
                    self.emit(ind, f'{v} = {val.text}')
                    i += 1
                elif nop == '^':
                    self.src += '^'
                    val = pop()
                    self.protect(st, ind, v)
                    self.settle(st, ind)
                    self.emit(ind, f'{v} {self.addto(val)}')
                    st.append(E(v))
                    i += 1
                else:
                    st.append(E('&' + v))
            elif k == 'call':
                n_in, n_out = self.eff.get(t.val, (0, 0))
                args = [pop() for _ in range(n_in)][::-1]
                call = f'{self.wname(t.val)}({", ".join(a.text for a in args)})'
                self.freeze(st, ind)
                self.settle(st, ind)
                if n_out == 0:
                    self.emit(ind, call)
                elif n_out == 1:
                    st.append(E(call, side=True))
                else:
                    ts = [self.temp() for _ in range(n_out)]
                    self.emit(ind, f'{", ".join(ts)} = {call}')
                    st.extend(E(x) for x in ts)
            elif k == 'mc':
                a = pop()
                self.settle(st, ind)
                if t.val:
                    tt = self.temp()
                    self.emit(ind, f'{tt} = hexload({a.text}, {t.val})')
                    st.append(E(tt))
                else:
                    self.emit(ind, f'machine code at {a.text}')
            else:
                dupstore = t.val == ':' and isinstance(nxt, Tok) and nxt.kind == 'var' and \
                    i + 2 < len(items) and isinstance(items[i + 2], Tok) and items[i + 2].val == '!'
                self.op(t.val, st, ind, ctx, pop, nxt if dupstore else None)
                if dupstore:
                    i += 2           # handled inside op()
            i += 1

    @staticmethod
    def addto(v):
        """'^' as an assignment: += n, or -= n for a negative constant."""
        return f'-= {-v.lit}' if v.lit is not None and v.lit < 0 else f'+= {v.text}'

    def op(self, c, st, ind, ctx, pop, nxt):
        if c in BIN:
            b, a = pop(), pop()
            sym, prec = BIN[c]
            if c == '=' and b.lit == 0 and a.flag:
                st.append(E(f'not {a.p(6)}', 6, a.side, flag=True))
                return
            if c == '=' and b.lit == 0:
                st.append(E(f'{a.p(4)} = 0', 3, a.side or b.side, flag=True))
                return
            if c in '&|' and a.flag and b.flag:
                w = 'and' if c == '&' else 'or'
                st.append(E(f'{a.p(2)} {w} {b.p(2)}', 1 if c == '|' else 2, a.side or b.side, flag=True))
                return
            if c == '-' and b.lit is not None and b.lit < 0:
                st.append(E(f'{a.p(4)} + {-b.lit}', 4, a.side))
                return
            rp = prec + 1 if c in '-<=>' else prec
            st.append(E(f'{a.p(prec)} {sym} {b.p(rp)}', prec, a.side or b.side, flag=c in '<=>'))
        elif c == '~':
            a = pop()
            if a.lit is not None:
                v = ((-a.lit + 32768) & 0xFFFF) - 32768
                st.append(E(str(v), lit=v))
            else:
                st.append(E(f'-{a.p(6)}', 6, a.side))
        elif c == '/':
            b, a = pop(), pop()
            if a.side or a.prec < 9:
                ta = self.temp(); self.settle(st, ind); self.emit(ind, f'{ta} = {a.text}', take=False); a = E(ta)
            if b.side or b.prec < 9:
                tb = self.temp(); self.emit(ind, f'{tb} = {b.text}', take=False); b = E(tb)
            st.append(E(f'{a.text} / {b.text}', 5))
            st.append(E(f'{a.text} mod {b.text}', 5))
        elif c == ':':
            a = pop()
            if isinstance(nxt, Tok) and nxt.kind == 'var':
                v = self.vname(nxt.val)          # dup-store:  expr :v!
                self.src += nxt.src + '!'
                self.protect(st, ind, v)
                self.settle(st, ind)
                self.emit(ind, f'{v} = {a.text}')
                st.append(E(v))
                return
            if not self.atomic(a):
                t = self.temp()
                self.settle(st, ind)
                self.emit(ind, f'{t} = {a.text}')
                a = E(t)
            st.extend([a, a])
        elif c == ';':
            a = pop()
            if a.side:
                self.settle(st, ind)
                self.emit(ind, f'discard {a.text}')
        elif c == '%':
            b, a = pop(), pop()
            st.extend([b, a])
        elif c == '@':
            a = pop()
            st.append(E(f'cell[{a.text}]', side=a.side))
        elif c == ',':
            a = pop()
            st.append(E(f'byte[{a.text}]', side=a.side))
        elif c == '^':
            a, v = pop(), pop()
            self.protect(st, ind, '*mem*')
            self.settle(st, ind)
            self.emit(ind, f'cell[{a.text}] {self.addto(v)}')
            st.append(E(f'cell[{a.text}]', side=a.side))
        elif c in '!.':
            a, v = pop(), pop()
            self.protect(st, ind, '*mem*')
            self.settle(st, ind)
            self.emit(ind, f'{"cell" if c == "!" else "byte"}[{a.text}] = {v.text}')
        elif c == '_':
            a = pop()
            st.append(E(f'heap({a.text})', side=True))
        elif c == '?':
            a = pop()
            if a.lit == 0:
                txt = 'waitkey()'
            elif a.lit is not None and a.lit < 0:
                txt = f'readline({-a.lit})'
            else:
                # n? leaves the key and the milliseconds left
                self.settle(st, ind)
                tk, tr = self.temp(), self.temp()
                n = f'{a.lit}ms' if a.lit is not None else f'{a.text} ms'
                self.emit(ind, f'{tk}, {tr} = pollkey({n})')
                st.append(E(tk))
                st.append(E(tr))
                return
            st.append(E(txt, side=True))
        elif c == "'":
            a = pop()
            self.settle(st, ind)
            if a.lit is not None and a.lit in CHARNAMES:
                self.emit(ind, f'emit {CHARNAMES[a.lit]}')
            elif a.lit is not None and 33 <= a.lit < 127:
                self.emit(ind, f"emit '{chr(a.lit)}'")
            else:
                self.emit(ind, f'emit {a.text}')
        elif c == '#':
            a = pop()
            self.settle(st, ind)
            self.emit(ind, f'print number {a.text}')
        elif c == '$':
            a = pop()
            self.settle(st, ind)
            self.emit(ind, f'print string at {a.text}')
        elif c == '{':
            a = pop()
            self.settle(st, ind)
            self.emit(ind, f'rpush {a.text}')
        elif c == '}':
            st.append(E('rpop()', side=True))
        elif c == '\\':
            a = pop()
            self.settle(st, ind)
            if ctx == 'block' and self.brk and self.brk[-1] is None:
                self.brk[-1] = list(st)
            what = {'block': 'leave block', 'word': 'return', 'top': 'end program'}[ctx]
            if a.lit not in (None, 0):
                self.emit(ind, what)
            elif a.text.startswith('not '):
                rest = a.text[4:]
                if rest.startswith('(') and rest.endswith(')') and rest.count('(') == 1:
                    rest = rest[1:-1]
                self.emit(ind, f'{what} unless {rest}')
            else:
                self.emit(ind, f'{what} if {a.text}')

    def do_block(self, blk, st, ind, ctx, under, pop, nxt=None):
        items = blk.items
        last = items[-1] if items else None
        closes_once = isinstance(last, Tok) and last.kind == 'num' and last.val == 0
        body = items[:-1] if closes_once else items
        dd, _, _ = count(items, self.eff)
        net = dd - 1
        if blk.is_else:
            self.do_else(blk, st, ind, ctx, under, pop, items, closes_once, body, net)
            return
        # a block entered at once with an else after it: the first case of a
        # ladder, whose \ test can read as an if
        self.case = isinstance(nxt, Block) and nxt.is_else
        cond = pop()
        self.settle(st, ind)
        guard = closes_once and net < 0 and isinstance(nxt, Tok) and nxt.val == '\\'
        if closes_once and net < 0 and not guard:
            # the second arm of an if/else that both take values: it sees
            # the stack the first arm saw
            la = self.last_arm
            if la and la[2] is not None and la[0] == net and len(st) == len(la[2]) and all(a is b for a, b in zip(st, la[2])):
                st[:] = la[1]
            self.last_arm = (net, list(st), None)
        before = list(st)
        self.enter_block(blk, st, ind, ctx, under, pop, items, closes_once, body, cond)
        self.last_block = (before, list(st), False)
        if guard:
            st[:] = before
        if closes_once and net < 0 and not guard:
            self.last_arm = (net, self.last_arm[1], list(st))

    def do_else(self, blk, st, ind, ctx, under, pop, items, closes_once, body, net):
        """An else, )( ... ): it runs only when the block before it was
        skipped, so it starts from the stack that block started from. Values
        it leaves go to the names the first arm left (as the arms of a
        switch do); one that takes values sees them as the first arm did."""
        self.settle(st, ind)
        prev = self.last_block
        if prev is not None:
            before, after, chained = prev
            if net > 0 and len(st) == len(after):
                st[:] = after
            elif len(st) == len(after):
                st[:] = before
        else:
            before, chained = list(st), False
        self.case = True
        self.enter_block(blk, st, ind, ctx, under, pop, items, closes_once, body, E('else'))
        self.last_block = (before, list(st), True)

    def case_head(self, at, ind, word):
        """A case of a ladder: a block whose first statement leaves it with
        \\ runs its body only when that test fails, so the test goes into
        the head, with the source of both. a - b reads as a = b, since '-'
        is the ladder's not-equal."""
        i2, text, src = self.lines[at + 1]
        m = re.fullmatch(r'leave block (if|unless) (.*)', text)
        if i2 != ind + 1 or not m:
            return
        how, c = m.groups()
        if how == 'unless':
            test = c
        elif re.fullmatch(r'not \(.*\)', c) and c.count('(') == 1:
            test = c[5:-1]
        elif c.startswith('not '):
            test = c[4:]
        else:
            d = re.fullmatch(r'([\w\[\]&.]+) - ([\w\[\]&.]+)', c)
            test = f'{d.group(1)} = {d.group(2)}' if d else f'{c} = 0'
        self.lines[at] = (ind, f'{word} {test} {{', self.lines[at][2] + src)
        del self.lines[at + 1]

    def enter_block(self, blk, st, ind, ctx, under, pop, items, closes_once, body, cond):
        # values the body takes from below get slot names, so a loop that
        # carries values round on the stack reads correctly
        d, mn, _ = count(items, self.eff)
        need = -mn
        slots = []
        for _ in range(need):
            slots.insert(0, pop())
        names = []
        for e in slots:
            if re.fullmatch(r't\d+', e.text) or (
                    # an else (a case of a ladder) that only reads a word's input
                    cond.text == 'else' and closes_once and re.fullmatch(r'in\d+', e.text)):
                names.append(e.text)
            else:
                t = self.temp()
                self.emit(ind, f'{t} = {e.text}', take=False)
                names.append(t)
        inner = [E(x) for x in names]
        case, self.case = self.case, False
        loop = cond.lit == 1 and not closes_once
        once = cond.lit == 1 and closes_once
        head = 'repeat {' if loop else 'block {' if once else f'if {cond.text} {{'
        if not loop and not once and not closes_once:
            head = f'if {cond.text}, repeat {{'
        if cond.text == 'else' and cond.lit is None:
            head = 'else {' if closes_once else 'else, repeat {'
        self.src += '('
        at = len(self.lines)
        self.emit(ind, head)
        self.brk.append(None)
        self.run(body, inner, ind + 1, 'block', [])
        if case and closes_once and (once or cond.text == 'else') and len(self.lines) > at + 1:
            self.case_head(at, ind, 'if' if once else 'else if')
        snap = self.brk.pop()
        flag = None
        if not closes_once:
            flag = inner.pop() if inner else E('?')
        self.settle(inner, ind + 1)
        k = len(inner) - len(names)
        if closes_once and k > 0 and not names:
            # a switch arm that leaves values: give them names shared by
            # every arm in the row, since only one arm runs
            top = st[-k:] if len(st) >= k else []
            if top and all(e.sw is not None and e.sw == (top[0].sw[0], k) for e in top):
                tnames = [e.text for e in top]
                fresh = False
            else:
                tnames = [self.temp() for _ in range(k)]
                fresh = True
            self.emit(ind + 1, f'{", ".join(tnames)} = {", ".join(e.text for e in inner)}', take=True)
            self.src += '0)'
            self.emit(ind, '}')
            if fresh:
                g = (self.ntemp, k)
                st.extend(E(x, sw=g) for x in tnames)
            return
        # carried values: write the new ones back into the slot names
        for j in range(min(len(names), len(inner))):
            if inner[j].text != names[j]:
                self.emit(ind + 1, f'{names[j]} = {inner[j].text}', take=closes_once)
        if closes_once:
            self.src += '0'
        result = [E(names[j]) if j < len(names) else inner[j] for j in range(len(inner))]
        if is_again(blk) and snap is not None:
            result = snap                     # the loop only ends at its break
        self.src += ')'
        if flag is None:
            self.emit(ind, '}')
        elif flag.lit not in (None, 0):
            self.emit(ind, '} again')
        else:
            self.emit(ind, f'}} while {flag.text}')
        st.extend(result)

    def do_def(self, df, st, ind):
        self.settle(st, ind)
        self.src += df.src
        if df.name.isupper():
            n_in, n_out = self.eff.get(df.name, (0, 0))
            args = [f'in{j + 1}' for j in range(n_in)]
            outs = str(n_out)
            note = self.desc.get(df.name, '')
            m = re.search(r'\(([^()]*)--([^()]*)\)', note)
            if m:                              # the sidecar names the stack effect
                given = m.group(1).split()
                taken = {self.vname(c) for c in self.used}
                args = [a if a not in taken else a + "'" for a in given]
                outs = m.group(2).strip()
                note = (note[:m.start()] + note[m.end():]).strip()
            nm = self.wname(df.name)
            label = df.name if nm == df.name else f'{nm} ({df.name})'
            note = f'   -- {note}' if note else ''
            self.lines.append((0, '', ''))
            self.emit(ind, f'word {label} ( {" ".join(args) + " " if args else ""}-- {outs} ){note}')
            local = []
            self.run(df.items, local, ind + 1, 'word', args[:])
            self.src += ']'
            self.emit(ind + 1, 'return ' + ', '.join(e.text for e in local) if local else 'end')
            self.lines.append((0, '', ''))
        else:
            v = 'anonymous' if df.name == ' ' else self.vname(df.name)
            self.emit(ind, f'code for {v} {{' if df.name != ' ' else 'code block {  (its address is pushed)')
            local = []
            self.run(df.items, local, ind + 1, 'word', [])
            self.src += ']'
            self.emit(ind, '}')
            if df.name == ' ':
                st.append(E('<code block>'))

    def listing(self, width=46):
        top = []
        self.run(self.tree, top, 0, 'top', [])
        if self.src:
            self.emit(0, '(end)')
        out = []
        for ind, text, src in self.lines:
            if not text and not src:
                if out and out[-1] != '':
                    out.append('')
                continue
            left = '    ' * ind + text
            out.append(f'{left:<{width}} | {src}' if src else left)
        return '\n'.join(out).rstrip() + '\n'


def pretty(src, names=None, desc=None):
    """The listing of a program's text, as one string."""
    return printer(src, names, desc).listing()


def printer(src, names=None, desc=None):
    toks = tokenize(src)
    tree, _ = parse(toks)
    used = {t.val for t in toks if t.kind == 'var'} | \
        {c for t in toks if t.kind == 'str' for c in re.findall(r'/([a-z])', t.val)}
    return Printer(tree, names or {}, desc or {}, used)


def read_sym(path):
    names, desc = {}, {}
    for line in open(path, encoding='utf-8'):
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        parts = line.split(None, 2)
        names[parts[0]] = parts[1]
        if len(parts) > 2:
            desc[parts[0]] = parts[2]
    return names, desc


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    src = open(sys.argv[1], encoding='latin-1').read()
    names, desc = read_sym(sys.argv[2]) if len(sys.argv) > 2 else ({}, {})
    sys.stdout.write(pretty(src, names, desc))
    return 0


if __name__ == '__main__':
    sys.exit(main())
