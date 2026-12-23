"""B8S Lite tests: python3 tests.py  (-v prints every case)

Every case runs on LITE.COM (run.py) and on ref.py, B8Script's reference
interpreter: a Lite program must run the same on B8Script. A case fails
("BAD") when Lite does not give what the case expects. A case whose output, or
expected TOS or NOS, differs on ref.py is listed as "REF"; a case given
diff= is a known difference, and the text says why.

Keys: Lite looks at the keyboard only in ?, and `keys` gives one byte per
look (0: no key yet). ref.py is given the same keys the same way (LookRef):
each look takes the next byte, and n? looks once for each of its ms. Its
break polls see no keys, since on Lite nothing but ? looks. So a Ctrl-C
reaches both at the same ?. (On B8Script a Ctrl-C pressed while no ? runs
stops the program at the next poll instead, which Lite cannot do: no case
tests that.)
"""
import random
import sys
from run import run, LiteRef

bad = nref = cases = 0
diffs = []


class LookRef(LiteRef):
    """ref.py with n? timed as Lite times it: every ms of the wait is one
    look, so the key of the i-th look leaves n - i + 1 on top, and n looks
    with no key leave 0 0."""

    def timed_wait(self, n, k):
        rest = n
        while not k:
            rest -= 1
            if not rest:
                break
            k = self.getk(typed=False)
        self.push(k)
        self.push(rest)


def chk(text, out=None, tos=None, nos=None, keys=b'', depth=None, ref=True, diff=None):
    """depth: the return stack's peak depth that ref.py must reach (to show
    that a case goes as deep as it means to). ref=False: not run on ref.py
    (` with no hex, which ref.py does not model)."""
    global bad, nref, cases
    cases += 1
    o, how, t, n = run(text, keys)
    ok = how == 'end' and (out is None or o == out) and (tos is None or t == tos) \
        and (nos is None or n == nos)
    bad += not ok
    note = ''
    if ref:
        r = LookRef(text.encode('latin1'), keys)
        try:
            ro = r.run().decode('latin1')
        except Exception as e:                      # ref.py fails: improper code
            ro = f'<{type(e).__name__}>'
        same = ro == o and (tos is None or (r.ds and r.ds[-1] == tos)) \
            and (nos is None or (len(r.ds) > 1 and r.ds[-2] == nos))
        if depth is not None and r.peak != depth:
            ok = False
            bad += 1
            note = f' peak {r.peak}, not {depth}'
        if not same:
            if diff is None:
                nref += 1
            diffs.append((text, o, ro, diff))
            note += f' ref={ro[:30]!r}' + (' (known)' if diff else ' REF')
    if not ok or note.endswith('REF') or '-v' in sys.argv:
        print(('ok  ' if ok else 'BAD ') +
              f'{text[:48]!r:50} out={o[:30]!r} TOS={t:04X} NOS={n:04X} {how}{note}')


def nest(n, inner):
    """n blocks, one inside the other, each entered once."""
    return '1(' * n + inner + '0)' * n


def lit(n):
    """n as Lite writes it: there are no negative literals."""
    return str(n) if n >= 0 else f'0 {-n}-'


def divs(pairs, op='/'):
    """A program that divides each pair and prints "r q " for it."""
    return ''.join(f'{lit(a)} {lit(b)}{op}#" "$#" "$' for a, b in pairs)


# ---- numbers, arithmetic, compares (signed; true is -1) -----------------------
chk('2 3+', tos=5); chk('10 3-', tos=7); chk('3 7-', tos=0xFFFC); chk('65535 1+', tos=0)
chk('3 5<', tos=0xFFFF); chk('5 3<', tos=0); chk('0 1- 1<', tos=0xFFFF); chk('0 1- 1>', tos=0)
chk('1 0 1- >', tos=0xFFFF); chk('32767 1+ 0<', tos=0xFFFF); chk('2 2=', tos=0xFFFF); chk('2 3=', tos=0)
chk('12 10&', tos=8); chk('65535 255&', tos=255); chk('4660 3855&', tos=0x0204)
# wraparound: + and - and literals wrap at 16 bits
chk('0 1-', tos=0xFFFF); chk('32767 1+', tos=0x8000); chk('32768 1-', tos=0x7FFF)
chk('65535 65535+', tos=0xFFFE); chk('32768 32768+', tos=0); chk('0 32768-', tos=0x8000)
chk('65536', tos=0); chk('65537#', '1'); chk('99999#', '-31073'); chk('655360#', '0')
chk('40000#', '-25536'); chk('61440#', '-4096'); chk('000012#', '12')
# -32768: the one negative with no positive twin
chk('32768#', '-32768'); chk('0 32768-#', '-32768'); chk('32768 1-#', '32767')
chk('32767 1+#', '-32768'); chk('32768 32768=', tos=0xFFFF); chk('32768 0=', tos=0)
# compares across the sign boundary, where a - b overflows
chk('32768 32767<', tos=0xFFFF); chk('32767 32768<', tos=0); chk('32767 32768>', tos=0xFFFF)
chk('32768 32767>', tos=0); chk('32768 1<', tos=0xFFFF); chk('1 32768<', tos=0)
chk('65535 32768>', tos=0xFFFF); chk('32768 65535<', tos=0xFFFF); chk('32768 65535>', tos=0)
chk('32767 65535>', tos=0xFFFF); chk('65535 32767<', tos=0xFFFF); chk('32768 32768<', tos=0)
chk('32767 32767>', tos=0); chk('0 0<', tos=0); chk('0 0>', tos=0); chk('65535 0<', tos=0xFFFF)
chk('5 5 5<', tos=0, nos=5); chk('9 1 2=', tos=0, nos=9)
chk('32768 65535&', tos=0x8000); chk('43690 21845&', tos=0); chk('0 65535&', tos=0)
# | ( a b -- a OR b ): Lite works it out as (a + b) - (a AND b), so every bit
# pattern and the cell under the two are checked, and & beside it (they share
# the AND routine)
chk('12 10|', tos=14); chk('0 0|', tos=0); chk('43690 21845|', tos=65535); chk('65535 65535|', tos=65535)
chk('32768 1|', tos=0x8001); chk('4660 3855|', tos=0x1F3F); chk('7 0|#', '7'); chk('0 7|#', '7')
chk('9 1 2|', tos=3, nos=9); chk('9 12 10&', tos=8, nos=9); chk('1 2|4|8|#', '15'); chk('3 5| 6&#', '6')
chk('[O|] 3 5O#', '7'); chk('9{ 5 2| }+#', '16'); chk('2 3< 2 3>|#', '-1'); chk('2 3> 3 2<|#', '0')
chk('3i! 1( i@ 8|#" "$ i@1-:i! )', '11 10 9 ')                   # in a loop: the IP is kept
chk('[O{:}%{:}%&{+}-] 4660 3855O 4660 3855|=', tos=0xFFFF)       # the word Lite programs wrote for |
rnd = random.Random(2)
BITS = [0, 1, 2, 255, 256, 21845, 32767, 32768, 43690, 65535] + [rnd.randint(0, 65535) for _ in range(14)]
for a in BITS:
    chk(''.join(f'{a} {b}|#" "$' for b in BITS), ''.join(f'{(a | b) - 65536 * ((a | b) > 32767)} ' for b in BITS))
    chk(''.join(f'{a} {b}&#" "$' for b in BITS), ''.join(f'{(a & b) - 65536 * ((a & b) > 32767)} ' for b in BITS))
    chk(f'5 {a} 255|', tos=a | 255, nos=5)
# * gives the low 16 bits, signed or unsigned
chk('6 7*', tos=42); chk('0 5*', tos=0); chk('5 0*', tos=0); chk('1 12345*', tos=12345)
chk('300 300*', tos=24464); chk('256 256*', tos=0); chk('255 257*', tos=65535); chk('32767 2*', tos=65534)
chk('0 3- 4*', tos=0xFFF4); chk('4 0 3- *', tos=0xFFF4); chk('0 3- 0 4- *', tos=12)
chk('9 6 7*', tos=42, nos=9); chk('2 3* 4* #', '24'); chk('[S:*] 12S#', '144')
chk('0 1- 0 1- *#', '1'); chk('32768 0 1- *#', '-32768'); chk('32768 2*#', '0')
chk('181 181*#', '32761'); chk('182 182*#', '-32412'); chk('0 7- 9*#', '-63')
chk('0 7- 0 9- *#', '63'); chk('1000 1000*#', '16960'); chk('0 1000- 1000*#', '-16960')
chk('65535 32768*#', '-32768'); chk('32767 32767*#', '1'); chk('32768 32768*#', '0')
chk('0 1- 32767*#', '-32767'); chk('256 255*#', '-256'); chk('65535 0*#', '0')
# / ( a b -- q r ) is unsigned, the remainder on top. For operands 0-32767 it
# is B8Script's /, and a Lite program gives it no others
chk('7 2/', tos=1, nos=3); chk('100 7/', tos=2, nos=14); chk('1234 10/', tos=4, nos=123)
chk('32767 1/', tos=0, nos=32767); chk('32767 2/', tos=1, nos=16383); chk('32767 32767/', tos=0, nos=1)
chk('3 5/', tos=3, nos=0); chk('32766 32767/', tos=32766, nos=0); chk('0 9/', tos=0, nos=0)   # a quotient of 0
chk('1 1/', tos=0, nos=1); chk('10000 100/', tos=0, nos=100); chk('32767 256/', tos=255, nos=127)
chk('9 7 2/++', tos=13); chk('8 5 100 7/++', tos=21, nos=8)      # the cells under a and b stay
chk('20 6/;#', '3'); chk('20 6/%;#', '2'); chk('[M/%;] 17 5M#', '2'); chk('1234 10/#" "$#', '4 123')
chk('3i! 1( 100 i@/#" "$#" "$ i@1-:i! )', '1 33 0 50 0 100 ')    # in a loop: the IP is kept
EDGE = [0, 1, 2, 3, 7, 9, 10, 11, 99, 100, 255, 256, 257, 1000, 9999, 10000, 16383, 16384, 32766, 32767]
for b in EDGE[1:]:
    chk(divs((a, b) for a in EDGE), ''.join(f'{a % b} {a // b} ' for a in EDGE))
rnd = random.Random(1)
for _ in range(10):
    pairs = [(rnd.randint(0, 32767), rnd.choice([rnd.randint(1, 32767), rnd.randint(1, 300)])) for _ in range(25)]
    chk(divs(pairs), ''.join(f'{a % b} {a // b} ' for a, b in pairs))
chk('40000 3/#" "$#', '1 13333', diff='/ is signed on B8Script: 40000 is -25536 there')
# the README's signed divide word, D ( a b -- q r ): for every a and b but
# -32768 it must print what B8Script's own / prints
SDIV = '[D b!a! a@0<s! b@0<t! s@(a@~a! 0) t@(b@~b! 0) a@b@/ s@(~ 0) % s@t@=0=(~ 0) %] '
SIGNED = [0, 1, 2, 3, 7, 10, 100, 255, 256, 9999, 32767]
SIGNED += [-v for v in SIGNED if v]
for b in SIGNED[1:]:
    pairs = [(a, b) for a in SIGNED]
    chk(SDIV + divs(pairs, 'D'), LiteRef(divs(pairs).encode('latin1'), b'').run().decode('latin1'))
for _ in range(10):
    pairs = [(rnd.randint(-32767, 32767), rnd.choice([1, -1]) * rnd.choice([rnd.randint(1, 32767), rnd.randint(1, 300)]))
             for _ in range(25)]
    chk(SDIV + divs(pairs, 'D'), LiteRef(divs(pairs).encode('latin1'), b'').run().decode('latin1'))
chk(SDIV + '9 0 7- 2D++', tos=5)                                 # 9 + -3 + -1: the cell under stays
# ~ ( n -- -n ): 0 - n. 0 and -32768 are their own negatives; the cell under
# it is left alone
chk('5~', tos=0xFFFB); chk('5~~', tos=5); chk('0~', tos=0); chk('1~', tos=0xFFFF); chk('65535~', tos=1)
chk('32768~', tos=0x8000); chk('32767~', tos=0x8001); chk('256~', tos=0xFF00); chk('255~', tos=0xFF01)
chk('9 7~', tos=0xFFF9, nos=9); chk('7~#', '-7'); chk('3 4~+#', '-1'); chk('10 3~-#', '13'); chk('6~7~*#', '42')
chk('4660~#" "$ 4660~~#', '-4660 4660'); chk('1~1~=', tos=0xFFFF); chk('2~1~<', tos=0xFFFF); chk('1~0>', tos=0)
chk('1~(5# 0)', '5'); chk('0~(5# 0)(6# 0)', '6')
chk(''.join(f'{n}~#" "$' for n in (1, 2, 127, 128, 255, 256, 257, 32767, 32768, 32769, 65280, 65535)))
# after a compare, a block and a string: ~ must not count on a flag they leave
chk('3 2<~#', '0'); chk('2 3<~#', '1'); chk('5 1(1+ 0)~#', '-6'); chk('"x"$ 9~#', 'x-9'); chk('65535 1+ 3~#;', '-3')
chk('40000 30000+ ; 8~#', '-8'); chk('1 2- ; 8~#', '-8'); chk('[N~] 5N#', '-5'); chk('3 x! x@~#', '-3')
# stack
chk('5:+', tos=10); chk('5 6;', tos=5); chk('1 2%', tos=1, nos=2); chk('7 8{1+}', tos=8, nos=8)
chk('1 2 3%', tos=2, nos=3); chk('4::++', tos=12); chk('1 2 3{%}', tos=3, nos=1)
# variables, memory
chk('1234 x! x@', tos=1234); chk('5 a! 7 b! a@ b@ -', tos=0xFFFE); chk('65535 b! b@ 1+', tos=0)
chk('1 a! 2 b! 3 z! a@ b@ z@++#', '6'); chk('7 a! 8 a64-! a@#', '7')   # A's cell is not a's
# ^ ( n addr -- new ): n is added to the cell at addr, and the sum is stored
# there and left on the stack. It wraps at 16 bits; the carry goes from the
# low byte into the high one; the cells on each side are left alone
chk('5 x! 3 x^', tos=8); chk('5 x! 3 x^; x@', tos=8); chk('9 5 x! 3 x^', tos=8, nos=9); chk('0 x! 1 x^ 1 x^ 1 x^+ +#', '6')
chk('255 x! 1 x^', tos=256); chk('65535 x! 1 x^', tos=0); chk('65535 x! 65535 x^', tos=0xFFFE)
chk('32767 x! 1 x^#', '-32768'); chk('0 x! 1~ x^#', '-1'); chk('256 x! 1~ x^#', '255'); chk('7 x! 0 x^#', '7')
chk('4660 x! 4660 x^# x,# x1+,#', '932010436'); chk('511 x! 513 x^ x@=', tos=0xFFFF)
chk('65535 w! 65535 y! 65535 x! 1 x^# w@# y@#', '0-1-1'); chk('0 w! 0 y! 255 x! 65281 x^# w@# y@#', '000')
chk('5 x! 1~ x^:(1~ x^:)# x@#', '00'); chk('0 s! 100 i! i@(i@ s^; 1~ i^:); s@#', '5050')
chk('"abcd"m! 257 m@^; m@$', 'bccd'); chk('"a/z"m! 1 m@1+^; 7', tos=7)
chk('100 h! 7 h@%h^;# h@#', '100107')   # the README's n_
chk('[C 1 c^;] 0 c! CCCCC c@#', '5'); chk('0 a! 3 a^ a^ a^#', '12'); chk('3 a! a@ a^ a@*#', '36')
chk(''.join(f'{a} x! {b} x^#" "$ x@#" "$' for a in (0, 1, 255, 256, 32767, 32768, 65535) for b in (0, 1, 255, 256, 65280, 65535)))
# . stores the low byte only, and leaves the next byte alone
chk('4660 x! 0 x. x@', tos=0x1200); chk('0 x! 65535 x. x@', tos=0x00FF); chk('"xy"m! 321 m@. m@$', 'Ay')
chk('9 8 7 x.', tos=8, nos=9); chk('4660 x! 86 x1+. x@', tos=0x5634)
chk('65535 w! 65535 y! 0 x! 4660 x1+. w@# y@#', '-1-1')   # x's high byte: w and y untouched
chk('65535 w! 65535 y! 0 x! 65535 x. w@# y@# x@#', '-1-1255')
chk('0 x! 65535 y! 513 x1+. y@#', '-1'); chk('0 x! 65535 x1+. x@#', '-256')
chk('"abcd"m! 90 m@1+. m@$', 'aZcd'); chk('"abcd"m! 90 m@2+. m@1+,#', '98')
# , fetches one byte, 0-255
chk('4660 x! x,', tos=0x34); chk('4660 x! x1+,', tos=0x12); chk('65535 x! x,', tos=255)
chk('7 "AB",', tos=65, nos=7); chk('200 x. x,', tos=200)
chk('65535 x! 0 x1+. x,# x1+,#', '2550'); chk('"/J"1+,#', '74'); chk('"' + '\xe9' + '",#', '233')
# ! stores a whole cell, low byte first; @ reads both
chk('4660 x! x,# x1+,#', '5218'); chk('0 y! 65535 x! y@#', '0'); chk('"abcd"m! 16961 m@! m@$', 'AB' + 'cd')
# strings: every escape form
chk('"a/"b//c/M/J"$', 'a"b/c\r\n'); chk('"' + 'x' * 300 + '"$ "end"$', 'x' * 300 + 'end')
chk('"comment"; "ok"$', 'ok'); chk('""$"."$', '.'); chk('"/""$', '"'); chk('"//"$', '/')
chk('"/@/A/G/H/I/[/\\/]/^/_"$', '\x00\x01\x07\x08\x09\x1b\x1c\x1d\x1e\x1f')     # /@ to /_
chk('"/\t/\r/\x01/\x1f"$', '\t\r\x01\x1f')                 # / before 00h-1Fh: itself
chk('"/\x7f"$', '?')                                        # /DEL
chk('"/\xc1/\xff/\x80"$', '\x81\xbf\x80')                   # / before 80h-FFh: bit 6 cleared
chk('"\xe9\x80"$', '\xe9\x80')                              # 80h-FFh in a string: themselves
chk('"\xff"$', '', diff='FFh is a key read on Lite (BDOS 6): it prints nothing')
chk('"/ /!/0/9/(/)/[/]/</?"$', ' !09()\x1b\x1d<?')          # reserved escapes print themselves
chk('"a/"/"/"b"$', 'a"""b'); chk('"///""$', '/"'); chk('"/M"$ "/J"$', '\r\n')
chk('"x" "y"$$', 'yx'); chk('"a" :$$', 'aa')
# Lite clears bit 6 for every escape; B8Script gives /; and /` a-z { | } ~ their own meanings
chk('"/;"$', ';', diff='/; is CR LF on B8Script')
chk('5 a! "/a"$', '!', diff='/a prints variable a on B8Script')
chk('"/{/}"$', ';=', diff='/{ /} are clear screen and clear line on B8Script')
# brackets inside strings: inside skipped blocks, words, [x, elses
chk('0("("$ 0)"ok"$', 'ok'); chk('0(")"$ 0)"ok"$', 'ok'); chk('0("]"$ "["$ 0)"ok"$', 'ok')
chk('0( 1( ")]" 0) "((" 0)"ok"$', 'ok'); chk('0( "/")" "/"(" 0)"ok"$', 'ok')
chk('0( "//" ")" 0)"ok"$', 'ok'); chk('[F"(]"$] F', '(]'); chk('[G"]"$ "/"]"$] G', ']"]')
chk('[H"[A"$ 0("])"$0)] H', '[A'); chk('[x ")" "]" ] "ok"$', 'ok')
chk('0("a"$0)(")("$0)"."$', ')(.'); chk('1("a"$0)(")"$ "]"$ 0)"."$', 'a.')
chk('[K "(" ; "[" ; "]" ;] K "ok"$', 'ok'); chk('0( [Z"]"$] 0) "ok"$', 'ok')
chk('0( "comment ) ]" ; 0)"ok"$', 'ok')
# ' prints one character: the low byte
chk("65'", 'A'); chk("34'", '"'); chk("47'", '/'); chk("321'", 'A'); chk("72'105'13'10'", 'Hi\r\n')
chk("7 65'", 'A', tos=7); chk("34' \"a\"$ 47'", '"a/'); chk("47'47'34'34'", '//""')
chk("0'", '\x00'); chk("200'", '\xc8'); chk("65535 1- '", '\xfe'); chk("512 47+'", '/')
chk("255' 1?;'", 'B', keys=b'AB', diff="255' is a key read on Lite (BDOS 6): it prints nothing and eats a key")
# numbers out
for n, s in [(0, '0'), (7, '7'), (10, '10'), (1234, '1234'), (32767, '32767'),
             (65535, '-1'), (32768, '-32768'), (65526, '-10'), (10000, '10000'), (9999, '9999'),
             (100, '100'), (55536, '-10000'), (32769, '-32767')]:
    chk(f'{n}#', s)
chk('5 6 7###', '765')
# blocks, loops, else
chk('1("yes"$0)', 'yes'); chk('0("no"$0)"after"$', 'after'); chk('5i! 1( "x"$ i@1-:i! )', 'xxxxx')
chk('3i! 1( 2j! 1( "."$ j@1-:j! ) "|"$ i@1-:i! )', '..|..|..|'); chk('0(")("$0)"ok"$', 'ok')
chk('0( 1("in"$0) 0)"ok"$', 'ok'); chk('256("t"$0)', 't'); chk('65535("t"$0)', 't')
chk('1("a"$0)("b"$0)("c"$0)"."$', 'a.'); chk('0("a"$0)("b"$0)("c"$0)"."$', 'b.')
chk('2v! v@1=("one"$0)(v@2=("two"$0)("other"$0)0)"."$', 'two.')
# else chains
chk('0("a"$0)("b"$1 0)("c"$0)"."$', 'b.')               # the else ends false: c skipped
chk('5 0("a"$0) ("b"$0)"."$', 'b.')                     # ") (" is no else: the 5 is a flag
chk('0("a"$0)(3i! 1( i@# i@1-:i! ) "!"$ 0)"."$', '321!.')  # a loop inside an else
chk('3i! 0("a"$0)( i@# i@1-:i! )"."$', '321.')            # the else is the loop
chk('3i! 1( i@# i@1-:i! )("e"$0)"."$', '321.')           # a loop's end skips its else
chk('0("a"$0)(0("b"$0)("c"$0)0)("d"$0)"."$', 'c.')        # an else inside an else
chk('1("a"$0)(0)(0)(0)(0)"."$', 'a.'); chk('0(0)(0)(0)("x"$0)"."$', '.')
for v, s in [(1, 'one'), (2, 'two'), (3, 'three'), (4, 'many')]:
    chk(f'{v}v! v@1=("one"$0)(v@2=("two"$0)(v@3=("three"$0)("many"$0)0)0)', s)
chk('[T:1=("one"$0)(:2=("two"$0)("x"$0)0);] 1T 2T 3T', 'onetwox')
chk('0("a"$0)  "."$', '.'); chk('0()("e"$0)', 'e'); chk('1(0)("e"$0)"."$', '.')
# deep nesting: 64 blocks open at once fill the return stack
chk(nest(64, '"deep"$') + '"."$', 'deep.', depth=64)
chk(nest(32, nest(32, '"d"$')) + '12345#', 'd12345', depth=64)
chk('0(' + '(' * 128 + ')' * 128 + ')"ok"$', 'ok')                 # 128 levels skipped
chk('0(' + '[' * 100 + ']' * 100 + ')"ok"$', 'ok')
# { } with 64 cells on the return stack
chk(''.join(f'{i}{{' for i in range(1, 65)) + '0' + '}+' * 64 + '#', '2080', depth=64)
# words
chk('[S"hi"$] S S', 'hihi'); chk('[D:+] 21D#', '42'); chk('[I"in"$] [O"<"$ I">"$] O', '<in>')
chk('[C:#:(:1-C0);] 3C', '3210'); chk('[F"(]"$] F', '(]'); chk('[Q1("q"$0)] Q"."$', 'q.')
chk('[W 5i! 1( i@# i@1-:i! ) ] W', '54321'); chk('[A[B"b"$]"a"$] A B', 'ab')
chk('[S"one"$] S [S"two"$] S', 'onetwo')                 # a word redefined
chk('[E] E E "ok"$', 'ok'); chk('[Z"z"$] [Y Z Z] Y', 'zz')
# recursion: R n leaves 0. Each level holds a word call and a block; the last,
# n = 0, a call and its else: 2n + 2 cells. 31 fills all 64.
chk('[R:(1-R0)(0)] 31R#', '0', depth=64)
chk('[R:(1-R0)(0)] 31R 31R + 7+#', '7', depth=64)
chk('[P:#:(:1-P0)(0);] 31P', ''.join(str(i) for i in range(31, -1, -1)), depth=64)
# 26 words, each calling the next, 2 return cells apiece with a block each: 52
chk(''.join(f'[{chr(65 + i)}1({chr(66 + i)}0)]' for i in range(25)) + '[Z"z"$] A', 'z', depth=51)
# fib by recursion: three cells a level
chk('[F:2<(0)(:1-F%2-F+0)] 10F#', '55')
# 1?: a key leaves ( key 1 ), none leaves ( 0 0 ) after one look; a loop waits
chk('1?', tos=1, nos=65, keys=b'A'); chk('1?', tos=0, nos=0)
chk('0 1( ; 1?; :0= )', tos=66, keys=b'\0\0\0B'); chk('9 1? 1?', tos=1, nos=66, keys=b'\0B')
chk('1?;# 1?;# 1?;#', '06567', keys=b'\0AC')
# n?: up to n looks, a ms apart; a key leaves the ms that were left on top
chk('5?', tos=5, nos=65, keys=b'A'); chk('5?', tos=0, nos=0); chk('5?', tos=3, nos=65, keys=b'\0\0A')
chk('5?', tos=1, nos=65, keys=b'\0\0\0\0A'); chk('5? 1?', tos=1, nos=65, keys=b'\0\0\0\0\0A')
chk('9 3?;; 1?', tos=1, nos=66, keys=b'\0\0\0B'); chk('300?', tos=44, nos=67, keys=bytes(256) + b'C')
chk("3?;' 9?#' 2?##", 'A8B00', keys=b'A\0B'); chk('1000?+#', '0'); chk('32767?', tos=32767, nos=68, keys=b'D')
chk('"a"$ 9?;; "b"$', 'a', keys=b'\0\0\3'); chk('[W 5?;\' W] W', 'xy', keys=b'\0x\0\0y\0\0\0\0\3')
chk('7 20 1(?%;:)', tos=0, nos=7, keys=b'\0\0A\0B')       # a frame loop: each wait takes what the last left
chk("20 1(?%;:); 1?;'", 'C', keys=b'\0\0A\0B' + bytes(17) + b'C')
chk('256?', tos=0, nos=0); chk('256?', tos=1, nos=65, keys=bytes(255) + b'A'); chk('257?', tos=2, nos=65, keys=bytes(255) + b'A')
chk('512?', tos=0, nos=0); chk('513?+#', '0')
# 0?: waits for a key, with no limit, and leaves the key alone
chk('7 0?', tos=65, nos=7, keys=b'A'); chk('7 0?', tos=66, nos=7, keys=b'\0\0\0B')
chk("0?' 0?'", 'Hi', keys=b'H\0i'); chk('0?# 0?#', '1310', keys=b'\r\n')
chk('0?#', '255', keys=b'\xff'); chk('0?#', '1', keys=b'\1'); chk('7 8 0?', tos=67, nos=8, keys=bytes(700) + b'C')
chk('0?; 5?', tos=4, nos=66, keys=b'\0A\0B'); chk('9 3?;; 0?', tos=65, nos=9, keys=b'\0\0\0\0A')
chk('"a"$ 0?; "b"$', 'a', keys=b'\0\0\3'); chk("[W 0?' W] W", 'xy', keys=b'\0x\0\0y\0\3')
# Ctrl-C (03h) at 1? ends the program, with nothing more printed
chk('"a"$ 1( 1?;; "b"$ 1) "c"$', 'abb', keys=b'\0\0\3')
chk('"a"$ 1?;; "c"$', 'a', keys=b'\3'); chk('"a"$ 0?; "c"$', 'a', keys=b'\0\3')
chk("1?;' 1?;' 1?;'", 'AB', keys=b'AB\3')
chk("0?' 0?' 0?'", 'AB', keys=b'A\0\0B\0\3C')            # while 0? waits
chk('[W 1?;\' W] W', 'xy', keys=b'xy\3')                  # in a word, with calls open
chk('[K 1( 1?(\'0)("."$;0) 1) ] K', '..a.', keys=b'\0\0a\0\3')
chk(nest(20, '1?;;"no"$'), '', keys=b'\3')
chk('1?;; "a"$ 1?;\'', 'ab', keys=b'\0b')                 # 0 is no key, not Ctrl-C
# [x: the body's address goes in variable x, and the body is skipped. x@ then
# gives the address; stored in a word's cell (A's is 64 below a's), it can be
# called
chk('7 [x "no"$] x@;', '', tos=7); chk('[x "in"$] x@ a64-! A A', 'inin'); chk('5 [x 1+] x@ a64-! A A', tos=7)
chk('[x [y "x"$] ( ) ] "ok"$', 'ok'); chk('9 [x ] [y ] y@ x@-', tos=5, nos=9)
chk('[x "(]" ] x@2+$', '(]')
chk('[x"hi"$] x@1+$', 'hi'); chk('[x 5 6+] x@ a64-! A#', '11'); chk('7 [x] x@,', tos=0x5D, nos=7)
chk('[x"a"$] [y"b"$] y@ a64-! x@ b64-! A B', 'ba'); chk('3 [z 1 ]', tos=3)
# `: call machine code. The code here adds 1 to the cell under its return
# address: POP DE / POP HL / INC HL / PUSH HL / PUSH DE / RET, poked as cells.
# (ref.py models only ` with hex after it, so these run on Lite alone.)
mc = '"xxxxxx"m! 57809 m@! 58659 m@2+! 51669 m@4+! '
chk(mc + '5 m@` ', tos=6, ref=False); chk(mc + '9 5 m@`\t', tos=6, nos=9, ref=False)
chk(mc + '1 m@` m@` m@`#', '4', ref=False); chk(mc + '[I m@` ] 0 I I I#', '3', ref=False)
chk('"x"m! 201 m@. 7 8 m@` ', tos=8, nos=7, ref=False)     # a bare RET: the cell under it is TOS
# programs that cross 128-byte record boundaries
for pad in (120, 123, 124, 125, 126, 127, 128, 129):
    chk(' ' * pad + '12345#', '12345')                    # a number split between records
    chk(' ' * pad + '"abcdefgh"$', 'abcdefgh')            # a string split
for size in (127, 128, 129, 255, 256, 257, 384):
    chk(('"ok"$' + ' ' * size)[:size], 'ok')               # the file's exact length
chk(' ' * 125 + '[S"s"$]' + ' ' * 125 + 'S S', 'ss')
chk('0(' + ' ' * 300 + '"no"$ ' + ' ' * 300 + ')"ok"$', 'ok')
chk('[L ' + '"y"$ ' * 100 + '] L', 'y' * 100)              # a word's body 400 bytes long
chk('"' + 'z' * 600 + '"$', 'z' * 600)
chk('0(' + '(' * 60 + ' ' * 200 + ')' * 60 + ')"ok"$', 'ok')
chk(' ' * 127 + '"/M/J"$', '\r\n')                     # an escape ...
chk(' ' * 126 + '"/M"$', '\r'); chk(' ' * 127 + '"' + '"$', '')  # ... and a quote on the edge
big = ''.join(f'[{chr(65 + i)}"{chr(97 + i)}"$ ' + ' ' * 150 + ']' for i in range(26))
chk(big + ''.join(chr(65 + i) for i in range(26)), 'abcdefghijklmnopqrstuvwxyz')
chk('1\r\n2\t+#', '3')                                   # CR, LF and tab are spaces
chk('1\x1a2+#', '', tos=1, diff='a ^Z ends the text of a file on Lite')

print(f'cases: {cases}  bad: {bad}  differs from ref.py: {nref}  known differences: {sum(1 for d in diffs if d[3])}')
for text, o, ro, why in diffs:
    print(f'  {"known" if why else "NEW  "} {text[:40]!r}: Lite {o[:20]!r}, ref.py {ro[:20]!r}' +
          (f'  ({why})' if why else ''))
sys.exit(1 if bad or nref else 0)
