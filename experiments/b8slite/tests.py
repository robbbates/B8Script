"""B8S Lite tests: python3 tests.py  (-v prints every case)"""
import sys
from run import run

bad = 0


def chk(text, out=None, tos=None, nos=None, keys=b''):
    global bad
    o, how, t, n = run(text, keys)
    ok = how == 'end' and (out is None or o == out) and (tos is None or t == tos) \
        and (nos is None or n == nos)
    bad += not ok
    if not ok or '-v' in sys.argv:
        print(('ok  ' if ok else 'BAD ') + f'{text[:48]!r:50} out={o[:30]!r} TOS={t:04X} NOS={n:04X} {how}')


# numbers, arithmetic, compares (signed; true is -1)
chk('2 3+', tos=5); chk('10 3-', tos=7); chk('3 7-', tos=0xFFFC); chk('65535 1+', tos=0)
chk('3 5<', tos=0xFFFF); chk('5 3<', tos=0); chk('0 1- 1<', tos=0xFFFF); chk('0 1- 1>', tos=0)
chk('1 0 1- >', tos=0xFFFF); chk('32767 1+ 0<', tos=0xFFFF); chk('2 2=', tos=0xFFFF); chk('2 3=', tos=0)
chk('12 10&', tos=8); chk('65535 255&', tos=255); chk('4660 3855&', tos=0x0204)
# * gives the low 16 bits, signed or unsigned
chk('6 7*', tos=42); chk('0 5*', tos=0); chk('5 0*', tos=0); chk('1 12345*', tos=12345)
chk('300 300*', tos=24464); chk('256 256*', tos=0); chk('255 257*', tos=65535); chk('32767 2*', tos=65534)
chk('0 3- 4*', tos=0xFFF4); chk('4 0 3- *', tos=0xFFF4); chk('0 3- 0 4- *', tos=12)
chk('9 6 7*', tos=42, nos=9); chk('2 3* 4* #', '24'); chk('[S:*] 12S#', '144')
# stack
chk('5:+', tos=10); chk('5 6;', tos=5); chk('1 2%', tos=1, nos=2); chk('7 8{1+}', tos=8, nos=8)
# variables, memory
chk('1234 x! x@', tos=1234); chk('5 a! 7 b! a@ b@ -', tos=0xFFFE); chk('65535 b! b@ 1+', tos=0)
# . stores the low byte only, and leaves the next byte alone
chk('4660 x! 0 x. x@', tos=0x1200); chk('0 x! 65535 x. x@', tos=0x00FF); chk('"xy"m! 321 m@. m@$', 'Ay')
chk('9 8 7 x.', tos=8, nos=9); chk('4660 x! 86 x1+. x@', tos=0x5634)
# , fetches one byte, 0-255
chk('4660 x! x,', tos=0x34); chk('4660 x! x1+,', tos=0x12); chk('65535 x! x,', tos=255)
chk('7 "AB",', tos=65, nos=7); chk('200 x. x,', tos=200)
# strings
chk('"a/"b//c/M/J"$', 'a"b/c\r\n'); chk('"' + 'x' * 300 + '"$ "end"$', 'x' * 300 + 'end')
chk('"comment"; "ok"$', 'ok')
# ' prints one character: the low byte
chk("65'", 'A'); chk("34'", '"'); chk("47'", '/'); chk("321'", 'A'); chk("72'105'13'10'", 'Hi\r\n')
chk("7 65'", 'A', tos=7)
# blocks, loops, else
chk('1("yes"$0)', 'yes'); chk('0("no"$0)"after"$', 'after'); chk('5i! 1( "x"$ i@1-:i! )', 'xxxxx')
chk('3i! 1( 2j! 1( "."$ j@1-:j! ) "|"$ i@1-:i! )', '..|..|..|'); chk('0(")("$0)"ok"$', 'ok')
chk('0( 1("in"$0) 0)"ok"$', 'ok')
chk('1("a"$0)("b"$0)("c"$0)"."$', 'a.'); chk('0("a"$0)("b"$0)("c"$0)"."$', 'b.')
chk('2v! v@1=("one"$0)(v@2=("two"$0)("other"$0)0)"."$', 'two.')
# numbers out
for n, s in [(0, '0'), (7, '7'), (10, '10'), (1234, '1234'), (32767, '32767'),
             (65535, '-1'), (32768, '-32768'), (65526, '-10')]:
    chk(f'{n}#', s)
# words
chk('[S"hi"$] S S', 'hihi'); chk('[D:+] 21D#', '42'); chk('[I"in"$] [O"<"$ I">"$] O', '<in>')
chk('[C:#:(1-C0);] 3C', '3210'); chk('[F"(]"$] F', '(]'); chk('[Q1("q"$0)] Q"."$', 'q.')
chk('[W 5i! 1( i@# i@1-:i! ) ] W', '54321')
# 1?: a key leaves ( key 1 ), none leaves ( 0 0 ); a loop waits
chk('1?', tos=1, nos=65, keys=b'A'); chk('1?', tos=0, nos=0)
chk('0 1( ; 1?; :0= )', tos=66, keys=b'\0\0\0B')
# 0? waits for a key and leaves only the key
chk('7 0?', tos=65, nos=7, keys=b'A'); chk('7 0?', tos=66, nos=7, keys=b'\0\0\0B'); chk("0?' 0?'", 'Hi', keys=b'H\0i')
# Ctrl-C (03h) at 1? or 0? ends the program, with nothing more printed
chk('"a"$ 1( 1?;; "b"$ 1) "c"$', 'abb', keys=b'\0\0\3')
chk('"a"$ 1?;; "c"$', 'a', keys=b'\3'); chk('"a"$ 0?; "c"$', 'a', keys=b'\0\3')
chk("1?;' 1?;' 1?;'", 'AB', keys=b'AB\3')
# [ and a space pushes the body's address (an anonymous block) and skips it;
# stored in a word's cell (A's is 64 below a's), it can be called
chk('7 [ "no"$] ;', '', tos=7); chk('[ "in"$] a64-! A A', 'inin'); chk('5 [ 1+] a64-! A A', tos=7)
chk('[ [ "x"$] ( ) ] ; "ok"$', 'ok'); chk('9 [ ] [ ]%-', tos=4, nos=9)
# `: call machine code. The code here adds 1 to the cell under its return
# address: POP DE / POP HL / INC HL / PUSH HL / PUSH DE / RET, poked as cells.
chk('"xxxxxx"m! 57809 m@! 58659 m@2+! 51669 m@4+! 5 m@` ', tos=6)
print('bad:', bad)
