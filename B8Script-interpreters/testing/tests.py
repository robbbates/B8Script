"""The test suite: (name, program, input). Expected output comes from ref.py."""

R = b'\r'
SUITE = [
    ('hello', b'"Hello, world!/M/J"$', b''),
    ('oneten', b'1i! 1( i@# " "$ i@1+:i! 11<)', b''),
    ('fact', b'[F :1>( :1-F* 0)] 7F#', b''),
    ('fib', b'0a!1b!1(a@#" "$b@20000>\\b@:a@+b!a!1)b@#', b''),
    ('sierp', b'0y!1(0x!1(x@y@&0=("*"$0)x@y@&(" "$0)x@1+:x!32<)"/M/J"$y@1+:y!32<)', b''),
    ('collatz', b'[M/%;]27n!1(n@#" "$n@2M:{(n@3*1+n!0)}0=(n@2/;n!0)n@1=0=)n@#', b''),
    ('times', b'1r!1(1c!1(r@c@*:10<(" "$0):100<(" "$0)#" "$c@1+:c!11<)"/M/J"$r@1+:r!11<)', b''),
    ('primes', b'[M/%;]2n!1(1p!2d!1(d@:*n@>\\n@d@M0=(0p!0)d@1+d!1)p@(n@#" "$0)n@1+:n!1000<)', b''),
    ('fizz', b'[M/%;]1i!1(0f!i@3M0=("Fizz"$1f!0)i@5M0=("Buzz"$1f!0)f@0=(i@#0)" "$i@1+:i!101<)', b''),
    ('escapes', b'"/@/A/[/_/ /0/?/\x7f>///""$ "x/"y"$ "a>b<c"$ "/O/_"$', b''),
    ('eschigh', b'"/\xc1/\x80/\xe0"$', b''),
    # /a to /z print a variable as # does, read when the string is printed
    ('escvar', b'5a! 7~b! 0c! 32768~d! 32767z! "a=/a b=/b c=/c d=/d z=/z."$ "v/x;"g! 1x! g@$ 2x! g@$', b''),
    ('escvar2', b'[P "[/i]"$] 0i! 1( P i@1+:i! 4<) 12345 7k! "/k/k"$ 12345=#', b''),
    # the console escapes
    ('esccon', b'"a/{b/}c/|d/`e"$', b''),
    # /~ ( row col addr -- ): the stack is balanced afterwards
    ('escat', b'12345 3 4 "/~x"$ 12345=# 7 1 2"/~a"$ #', b''),
    ('escat2', b'9 0 0 23 79"/~a/~b"$ #', b''),
    ('escat3', b'[P "/~*/i"$] 0i! 1( i@ :P i@1+:i! 3<) 77#', b''),
    ('escat4', b'5 6 [X{] "1 2 7a! 3 4]"X "/~/a/~"$ #', b''),
    # the skipper steps over / and the next character, whatever it is
    ('escskip2', b'0( "/~/{/a/"(" ) 1# 0( "/~"/~ 2#) 3#', b''),
    ('escskip', b'0( "a/"b)" 1#) 2# 0( "c//" 3#) 4# 1("//"$0) [A"/"]"$] A', b''),
    ('codestr', b'[X{] "9 2/;#]"X " "$ "7 2/%;#]"X', b''),
    ('divs', b'[P%#" "$#" "$] 7~ 2/P 7 2/P 7 2~/P 7~ 2~/P 100 7/P 32768~ 1~/P 100~ 7/P 32767 3~/P 1 2/P 1~ 2/P 0 5/P 0 5~/P 5 1/P 5~ 1/P 5 1~/P 9 9/P 3 9/P 3~ 9/P 30000 30000~/P 32768~ 2/P 32767 32767/P 12345 100/P 12345~ 100/P', b''),
    ('div2', b'[P%#" "$#" "$] 0 2/P 1 2/P 2 2/P 3 2/P 32767 2/P 32768~ 2/P 32767~ 2/P 9 2~/P 9~ 2~/P 32768~ 2~/P 32767 2~/P 10 2/;# 11 2/%;#', b''),
    ('divmod', b'17 5/;# " "$ 17 5/%;# " "$ 17~ 5/;# " "$ 17~ 5/%;#', b''),
    ('mul', b'7 6*# " "$ 7~ 6*# " "$ 300 300*# " "$ 1~ 1~*#', b''),
    ('cmp', b'[P#" "$] 1 2<P 2 1<P 1~ 1<P 1 1~<P 32768~ 32767<P 5 5=P 5 6=P 2 1>P 5~ 3>P 3 3>P', b''),
    ('logic', b'[P#" "$] 12 10&P 12 10|P 0~P 5~P', b''),
    # ^ ( n addr -- new ): add to a cell, store the sum and leave it; it wraps
    ('upd', b'[P#" "$] 5x! 3x^P x@P 1x^; x@P 1~x^P 10~x^P 32767y! 1y^P y@P 1~z! 1z^P z@P 9 0a! 1a^; P a@P', b''),
    # ... on a cell that is not a variable, and with a variable's address on the stack
    ('upd2', b'[P#" "$] 4_:h! 100h@! 7h@^P h@@P 200~h@^P h@@P 5m! m :{ 2%^P }@P', b''),
    # ... as a counter, and after every letter (the builds that join a variable to what follows it)
    ('upd3', b'0i! 1( 1i^ 5<) i@# " "$ 0t! 1( 3t^; t@ 30<) t@# " "$ ' + b''.join(b'0%c!1%c^;2%c^#' % (c, c, c) for c in range(97, 123)) + b' 0q! 5q^ 6q^+#', b''),
    ('nums', b'40000# " "$ 5~# " "$ 5 3~+# " "$ 8 5- # " "$ 65535# " "$ 0#', b''),
    # ~ negates; - always subtracts, a digit after it or not
    ('neg', b'[P#" "$] 5~P 0~P 1~P 32767~P 32768~P 5~~P 8 5-3+P 7 3~-P 5~ 3~-P 10 1-1-P 100 7~*P 7~ 7~*P 3~ 2/P P', b''),
    ('stack', b'1 2 3 %#" "$#" "$#" "$ 4:+# " "$ 7 8;# " "$ 9{1}+#', b''),
    ('bytes', b'4_x! 258x@! x@,# " "$ x@1+,# " "$ 65x@. x@@#', b''),
    ('emit', b"72'105'13'10'", b''),
    ('skip', b'0( "(]" 1#)" "$ 1("x)"$0) 0(1( ] ( 0)2#) 3#', b''),
    ('break', b'[W 1(:#" "$ 1-:0=\\ 1) ;"done"$] 5W " "$ [G :0<\\ "pos"$] 3G 3~G " "$ 1\\ "never"$', b''),
    ('words', b'[X{] [f 42#] f@X " "$ [ 7#]X " "$ [ 9#]:X X " "$ [A 1#] [A 2#] A', b''),
    ('vecjump', b'[T "t"$ x@{] [x "x"$] T "end"$', b''),
    ('heap', b'10_ 0_ %- # " "$ 0_m! 7_; m@0_-_; 0_ m@=#', b''),
    ('heapsigned', b'0_m! 100_; 30~_ m@- # " "$ 0_ m@- # " "$ 70~_; 0_ m@=# " "$ 0_ 0_=#', b''),
    ('hexload', b'4_:x! `414243 ; x@,# " "$ x@2+,# " "$ x@3+,#  4_:y! `4 ; y@,#', b''),
    ('key0', b'0?#" "$ 0?#', b'AB'),
    # n? leaves ( key rest ): a key that comes at once leaves rest = n; none leaves 0 0
    ('keyt', b'5?#" "$#" "$ 3?#" "$#" "$ 2?#" "$#', b'Z'),
    ('keyrest', b'1?#" "$#" "$ 32767?#" "$#" "$ 300?#" "$# " "$ 7 9?;;#', b'ab'),
    ('keyrest0', b'5?#" "$#" "$ 1?#" "$# " "$ 7 300?;;#', b''),
    # ... and both are cells like any other: used as addresses at once
    ('keyaddr', b'40000h! 1?; h@4+! h@4+@# " "$ h@# " "$ 1?% h@! h@@#', b'ab'),
    # the steady frame: wait out the rest after each key, until it is 0
    ('steady', b'20 1( ? % :( :\' 0) ; : ) ; "."$ 9 1( ? % :( :\' 0) ; : ) ; "."$', b'ab'),
    ('line', b'20~?a!1(a@,:#" "$13-a@1+a!)', b'hi\x01x\x08y\r'),
    ('line1', b'1~?a! a@,# " "$ a@1+,#', b'q\r'),
    ('linecap', b'3~?a! 1(a@,:#" "$13-a@1+a!)', b'abcdef\r'),
    ('linebs', b'5~?a! 1(a@,:#" "$13-a@1+a!)', b'\x08\x08ab\x08\x08\x08cdefgh\x08\x08ij\r'),
    ('line127', b'127~?a! 0n! 1(a@n@+,13-:(n@1+n!0)) n@#', b'x' * 140 + b'\r'),
    ('lineclamp', b'128~?a! 0n! 1(a@n@+,13-:(n@1+n!0)) n@#', b'x' * 140 + b'\r'),
    ('lineclamp2', b'256~?a! 0n! 1(a@n@+,13-:(n@1+n!0)) n@#', b'x' * 140 + b'\r'),
    ('lineclamp3', b'1000~?a! 0n! 1(a@n@+,13-:(n@1+n!0)) n@#', b'x' * 140 + b'\r'),
    ('lineclamp4', b'32768~?a! 0n! 1(a@n@+,13-:(n@1+n!0)) n@#', b'x' * 140 + b'\r'),
    ('line126', b'126~?a! 0n! 1(a@n@+,13-:(n@1+n!0)) n@#', b'x' * 140 + b'\r'),
    ('evalline', b'[X{] 72~?:{1(:,13=\\1+1)93%.}X', b'1 2+#\r'),
    ('ignored', b'1\x01\x7f 2+#\x7f', b''),
    ('highstr', b'"caf\xe9 \x80\xfe"$ 0( \xc1 "\x90" ) 1#', b''),
    # the depths every build guarantees: 64 data cells, 64 return-stack entries
    ('deepstk', b'0i! 1( i@ i@1+:i! 60<) 0 1( + i@1-:i! 0>) #', b''),
    ('deeprs', b'[R :( 1- R 0)] 31 R #', b''),
]

# Machine-code tests, per CPU (expected output given directly)
MC = {
    'z80': [('mcdouble', b'8_:d! `D1E129E5D5 ; 21 d@` #', b'', b'42')],
    '8080': [('mcdouble', b'8_:d! `D1E129E5D5 ; 21 d@` #', b'', b'42')],
}

# Unchecked builds only. brack: anything but a letter or an event's digit (0 to 3)
# after [ is taken as the space, so each of these pushes an address. ignored: reserved bytes outside
# strings are ignored. div0: dividing by zero leaves two cells of no meaning,
# and the stack stays balanced. (A checked build stops on all three.)
LOOSE = [
    ('brack', b'1 [@ 0#] ; # 2 [[ 0#] ; # 3 [{ 0#] ; # 4 [~ 0#] ; # 5 [^ 0#] ; # 6 [` 0#] ; # 7 [5 0#] ; # 8 [_ 0#] ; # 9 [\x7f 0#] ; # 1 [\xc1 0#] ; #', b''),
    ('ignored8', b'1\x01\x7f\xc0 2\x80+\xff#', b''),
    ('div0', b'7 0/;; 7~ 0/;; 0 0/;; 5#', b''),
]

# Checked builds only: programs that end normally. A checked build zeros the
# variables at startup.
CHK = [
    ('zerovars', b'a@# m@# z@# 5a! a@#', b''),
    # \ with no closer ends the program quietly even when the text it skips
    # holds openers and a string with no closing quote (in an unchecked
    # build an unclosed string is unsafe)
    ('breakend2', b'"b"$ 1\\ "no"$ ( [ "x', b''),
]

# Checked builds only: programs that stop with an error. The whole output, the
# report included, must be what ref.py gives, run with the build's own
# addresses. Where a pattern is given instead (the last field), the output
# must match that: a stack overrun is found once per character, so its place
# can be a character late, and the sizes of the stacks differ from build to
# build. No test may reach the "no" (it would be in the output twice).
PLACE = rb'\r\nErr %c @ \d+,\d+\r\n'


def shortpat(pat):
    """A pattern of ERRS for a build that gives the short report: what comes
    before the report, then CR LF, the letter and an offset."""
    i = pat.index(rb'\r\nErr ') + len(rb'\r\nErr ')
    return pat[:i - 4] + pat[i:i + 1] + rb'\d+'
ERRS = [
    # data stack: s underflow (the stack then counts as empty), S overflow
    ('e_under', b'1 2+ ;; "no"$', b'', PLACE % b's' + rb'D:0:\r\nR:0\r\n'),
    ('e_under2', b'1( + "no"$ 0)', b'', PLACE % b's' + rb'D:0:\r\nR:1\r\n'),
    ('e_over', b'1( 7 1)', b'', PLACE % b'S' + rb'D:\d{3}: \.\.\.( [71]){8}\r\nR:1\r\n'),
    # ... and at the top level, with the return stack empty
    ('e_over2', b'1 ' * 300, b'', PLACE % b'S' + rb'D:\d{3}: \.\.\.( 1){8}\r\nR:0\r\n'),
    # return stack: r underflow (it then counts as empty), R overflow
    ('e_rund', b'1 2 ] "no"$', b'', PLACE % b'r' + rb'D:2: 1 2\r\nR:0\r\n'),
    ('e_rund2', b'3 } "no"$', b'', PLACE % b'r' + rb'D:\d: .*\r\nR:0\r\n'),
    ('e_rover', b'[R R] 5 R', b'', PLACE % b'R' + rb'D:1: 5\r\nR:\d{2,3}\r\n'),
    # W: [ not followed by a letter or a space. The place is that character
    ('e_brack', b'[5 1] "no"$', b'', None),
    ('e_brack2', b'1 2 [[ 1] "no"$', b'', None),
    ('e_brack3', b'"ok"$\r\n[{ 1] "no"$', b'', None),
    ('e_brack4', b'[@ 1] "no"$', b'', None),
    ('e_brack5', b'1 [', b'', None),
    # O: a store outside the program's space
    ('e_store', b'1 0! "no"$', b'', None),
    ('e_store2', b'"ok"$ 7 0. "no"$', b'', None),
    ('e_store3', b'1 2 3 1~! "no"$', b'', None),
    ('e_store4', b'5x! [A 9 1~.] 1( A "no"$ 0)', b'', None),
    # ... and with ^, which stores as ! does; with no n under the address it is s
    ('e_upd', b'1 0^ "no"$', b'', None),
    ('e_upd2', b'5x! [A 9 1~^] 1( A "no"$ 0)', b'', None),
    ('e_upd3', b'7 8 3x! 2x^ 1x^ 0^ "no"$', b'', None),
    ('e_updu', b'x^; "no"$', b'', PLACE % b's' + rb'D:0:\r\nR:0\r\n'),
    # a '-' before a digit subtracts: with nothing beneath, an underflow
    ('e_negs', b'-3 "no"$', b'', PLACE % b's' + rb'D:0:\r\nR:0\r\n'),
    # H: the heap past its limit, or released below the program's end
    ('e_heap', b'1~_ "no"$', b'', None),
    ('e_heap2', b'10_; 4 11~_ "no"$', b'', None),
    ('e_heap3', b'32767_; 32767_; 32767_; "no"$', b'', None),
    ('e_heap4', b'32767_; 9_; 32767_; "no"$', b'', None),      # wraps to just above the program
    ('e_heap5', b'100_; 32768~_; "no"$', b'', None),
    ('e_heap6', b'32768~_; 32768~_; "no"$', b'', None),
    # U: a word that was never defined. The place is the call
    ('e_undef', b'1 2 Q "no"$', b'', None),
    ('e_undef2', b'[A 5 B "no"$]\r\n"ok"$ 1 A "no"$', b'', None),
    ('e_undef3', b'[Z 1] [y 2] Y', b'', None),
    # Q: no closing quote: a string that runs into the end, or $ that does
    ('e_quote', b'1 "abc', b'', None),
    ('e_quote2', b'7 "abc//" "de/"', b'', None),
    ('e_quote3', b'3_:x! 65x@. 66x@1+. 0x@2+. 4 x@$ "no"$', b'', None),
    ('e_quote4', b'"x/', b'', None),
    # X: a reserved byte outside a string
    ('e_resv', b'1 2\xc0 "no"$', b'', None),
    ('e_resv2', b'"\x80 is fine in a string"$ 1(\x80 "no"$ 0)', b'', None),
    ('e_resv3', b'\x80', b'', None),
    # Z: dividing by zero
    ('e_zero', b'7 0/ "no"$', b'', None),
    ('e_zero2', b'1 2 3 4 5 6 7 8 9 10~ 0/ "no"$', b'', None),
    ('e_zero3', b'[D/] 1( 5 0 D "no"$ 0)', b'', None),
    # N: a skip from ( or [ that runs into the end, or finds the wrong closer
    ('e_nest', b'0( 1 2', b'', None),
    ('e_nest2', b'5 0( 1 ] 2) "no"$', b'', None),
    ('e_nest3', b'[A 1 ) 2] "no"$', b'', None),
    ('e_nest4', b'7 [ 1 2', b'', None),
    ('e_nest5', b'5 0( "abc', b'', None),
    ('e_nest6', b'1(\r\n  2 [x 1 ( 2 ) ) "no"$ ]\r\n0)', b'', None),
    ('e_nest7', b'[a 1( [ ( ) ] 0) ) "no"$', b'', None),
    # an else that does not balance: N, at the else's "(" (where its skip
    # started), with the stacks as the block end left them
    ('e_else', b'1( 1 0)( 2 3', b'', None),
    ('e_else2', b'7 1( 1\\ 0)( 0)( ] "no"$', b'', None),
    ('e_else3', b'0( 0)( 1 0)( 5 ] "no"$', b'', None),
    ('e_else4', b'"ok"$\r\n5 1( 0)(\r\n 1( 0)', b'', None),
    ('e_else5', b'[A 1( 0)( ] "no"$] 9 A "no"$', b'', None),
    # the return stack: an entered else holds its start, a skipped one holds nothing
    # (an r is found a character late, after ] or } has used what it found,
    # so the place and what } pushed are not compared: see e_rund)
    ('e_else_r', b'0( 0)( 1 2 ] "no"$', b'', PLACE % b'r' + rb'D:4: 1 2 1 2\r\nR:0\r\n'),
    ('e_else_r2', b'0( 0)( }} "no"$', b'', PLACE % b'r' + rb'D:[12]: -?\d+( -?\d+)?\r\nR:0\r\n'),
    ('e_else_rd', b'[A 0( 0)( 5 0/ 0)] A "no"$', b'', None),
    ('e_else_rd2', b'[A 1( 0)( 0) 5 0/] A "no"$', b'', None),
    ('e_else_rd3', b'[A 1( 1\\ 0)( 5 0/ 0)] A "no"$', b'', None),
    ('e_else_S', b'0( 0)( 7 1)', b'', PLACE % b'S' + rb'D:\d{3}: \.\.\.( [71]){8}\r\nR:1\r\n'),
    # the place: a line and a column from 1, in a program of several lines
    ('e_place', b'1 2\r\n3 4\r\n 5 0/ "no"$\r\n6', b'', None),
    ('e_place2', b'1\n2\n\n3 [5', b'', None),
    ('e_place3', b'\r\n' * 300 + b'  9 0/', b'', None),
    ('e_place4', b'"' + b'x' * 300 + b'"; 9 0/ ' + b'y' * 40, b'', None),
    # a line read by n~? and then run is line 0
    ('e_line0', b'[X{] 72~?X "no"$', b'7 0/ 1\r', None),
    # more than 8 cells on the stack: "..." and the top 8, negative ones too
    ('e_stk9', b'1 2 3 4 5 6 7 8 9 0/', b'', None),
    ('e_stk8', b'1~ 2~ 3~ 4~ 5~ 6~ 32768~ 0/', b'', None),
    # /~ with no row and column beneath the address: data-stack underflow,
    # found before the /~ does anything (nothing more of the string prints)
    ('e_atund', b'"/~x"$ "no"$', b'', PLACE % b's' + rb'D:0:\r\nR:0\r\n'),
    ('e_atund2', b'5"/~x"$ "no"$', b'', PLACE % b's' + rb'D:0:\r\nR:0\r\n'),
    ('e_atund3', b'1 2"/~/~/~/~/~x"$ "no"$', b'', rb'\x1b\[2;3H' + PLACE % b's' + rb'D:0:\r\nR:0\r\n'),
    ('e_atund4', b'[A 1 2 3 "/~/~"$ "no"$] A "no"$', b'', rb'\x1b\[3;4H' + PLACE % b's' + rb'D:0:\r\nR:1\r\n'),
    # $ with nothing on the stack at all: s (it may print junk first)
    ('e_dollar0', b'$ "no"$', b'', rb'.*' + PLACE % b's' + rb'D:0:\r\nR:0\r\n'),
    # $ running into a NUL after /~ took its two cells: the stack shows the rest
    ('e_atq', b'4_x! 47x@. 126x@1+. 65x@2+. 0x@3+. 1 2 3 4 x@$ "no"$', b'', None),
    # ... and when a /~ took cells that weren't there first, it is s (found
    # at the /~, or at the NUL at the latest)
    ('e_atq2', b'4_x! 47x@. 126x@1+. 0x@2+. x@$ "no"$', b'', rb'.*' + PLACE % b's' + rb'D:0:\r\nR:0\r\n'),
    ('e_atq3', b'4_x! 47x@. 126x@1+. 0x@2+. 7 x@$ "no"$', b'', rb'.*' + PLACE % b's' + rb'D:0:\r\nR:0\r\n'),
    # the report starts on a new line, whatever was printed before it
    ('e_out', b'"abc"$ 1 0/', b'', None),
]

# Else: a "(" written directly after ")" takes no flag. A block that
# completes (a false ")") skips it, and every block that follows it directly;
# one that does not (a false "(", or a true "\\" that finds its ")") hands
# over to it: it is entered. ") (" is not else.
SUITE += [
    ('else_t', b'1( "T"$ 0)( "E"$ 0)', b''),
    ('else_f', b'0( "T"$ 0)( "E"$ 0)', b''),
    ('else_nest', b'0( "A"$ 0)( 1( "B"$ 0)( "C"$ 0) 0) "!"$', b''),
    # "\\" gives up on the block: the next one runs
    ('else_brk', b'1( "x"$ 1\\ "no"$ 0)( "E"$ 0)"end"$', b''),
    ('else_loop', b'5 1( :# 1-: )( "never"$ 0)', b''),
    ('else_chain1', b'1( "A"$ 0)( "B"$ 0)( "C"$ 0) "."$', b''),
    ('else_chain0', b'0( "A"$ 0)( "B"$ 0)( "C"$ 0) "."$', b''),
    ('else_chain00', b'0( "A"$ 0)( 0)( "C"$ 0)( "D"$ 0) "."$', b''),
    # a loop with an else: it runs when the body never ran, or was left by "\\"
    ('else_while', b'0n! n@( "b"$ n@1-:n! n@)( "E"$ 0) 2n! n@( "b"$ n@1-:n! n@)( "E"$ 0)', b''),
    ('else_while2', b'0i! 1( i@ 3= \\ i@# i@1+i! 1)( "E"$ 0) "."$', b''),
    # else-if by nesting
    ('else_if', b'[T :1=( ;"one"$ 0)( 2=( "two"$ 0)( "many"$ 0) 0)] 1T 2T 3T', b''),
    # the space matters: ") (" is a block end and a block start
    ('else_space', b'0 0( "A"$ 0) ( "B"$ 0) "."$ 1 1( "C"$ 0) ( "D"$ 0) "."$', b''),
    # a skipped else is skipped whole: strings, brackets and definitions in it
    ('else_skip', b'1( "a"$ 0)( ")(" [Q "q"$] 0) "."$ 0( 0)( [Q "q"$] 0) Q', b''),
    ('else_inner', b'1( 1( 1\\ 0)( "no"$ 0) "in"$ 0)( "no2"$ 0) "out"$', b''),
    # the else is a block like any other: a true ")" loops, a "\\" hands over
    ('else_again', b'3n! 0( 0)( n@# n@1-:n! )', b''),
    ('else_leave', b'0( 0)( "e"$ 1\\ "no"$ 0)( "c"$ 0) "."$', b''),
    # in a loop, so that the skip cache's remembered skips are taken
    ('else_cache', b'0i! 1( i@1&( "o"$ 0)( "e"$ 0) i@1+:i! 6<)', b''),
    ('else_cache2', b'0i! 1( i@3/%;:0=( ;"a"$ 0)( 1=( "b"$ 0)( "c"$ 0) 0) i@1+:i! 7<)', b''),
    ('else_word', b'[E( "t"$ 0)( "f"$ 0)] 1E 0E 0i! 1( i@1&E i@1+:i! 4<)', b''),
    # the case ladder: the selector stays on the stack, each case drops it
    ('ladder', b'[L :121=( ;"yes"$ 0)( :110-\\ ;"no"$ 0)( :113-\\ ;"quit"$ 0)( ;"other"$ 0)" |"$]'
               b' 121L 110L 113L 7L 1#', b''),
    ('ladder_cache', b'0i! 1( i@ :0=( ;"a"$ 0)( :1-\\ ;"b"$ 0)( :2-\\ ;"c"$ 0)( ;"d"$ 0) 1i^ 5<)', b''),
    # "\\" hands over again and again, and a block that completes ends it
    ('ladder_pass', b'1( 1\\ 0)( 1\\ 0)( "C"$ 0)( "no"$ 0) "."$', b''),
    ('ladder_nest', b'1( 1( 1\\ 0)( "a"$ 1\\ 0)( "b"$ 0) "c"$ 0)( "no"$ 0) "."$', b''),
    # "\\" with no block right after its ")": it just leaves
    ('ladder_last', b'1( 1\\ "no"$ 0)"."$ 0 1( 1\\ 0) ( "no"$ 0) "."$', b''),
    # in a loop: left by "\\", the loop's else runs; left by its ")", not
    ('ladder_loop', b'0i! 1( i@ 2= \\ 1i^; 1)( "E"$ 0) i@# 0j! 1( 1j^ 3<)( "no"$ 0) j@#', b''),
    # the counted loop that keeps the outside stack clear (idioms.md)
    ('count_loop', b'100 3 1( { :# "-"$ }:{# " "$ } 1-: );"| "$#', b''),
    # in the line buffer (not cached)
    ('else_line', b'[X{] 72~?:{1(:,13=\\1+1)93%.}X "."$', b'0( 1#0)( 2#1( 3#0)( 4#0)0)\r'),
]

# Unchecked and checked builds: \ with no closer ends the program quietly,
# even from inside a block (it is not an N).
SUITE += [
    ('breakend', b'"a"$ 1( 1\\ "no"$', b''),
]
