# Tiny BASIC for speed and for size

Two rewrites of [`programs/TINYBAS`](../../programs/TINYBAS.TXT), the Palo Alto-style Tiny BASIC:

- **TBSPEED** is built for speed alone. It runs BASIC programs about 3 times as fast and stores typed lines 6.6 times as fast.
- **TBSIZE** is built for size alone. It is 2,394 bytes stripped, 38% smaller than TINYBAS's 3,833.

Both behave exactly as TINYBAS does, keystroke for keystroke: the same statements, functions, messages, limits, output, errors, LIST spacing, Ctrl-B and line editing. Only the insides differ. Neither replaces TINYBAS.

| File | What it is |
|---|---|
| `TBSPEED.TXT`, `TBSPEED.B8S` | The speed version: commented source, and the stripped program made from it by `b8strip.py` |
| `TBSIZE.TXT`, `TBSIZE.B8S` | The size version, the same way |
| `measure.py` | Measures all three on the Z80 small and fast generic builds |

## Contents

- [Running and testing](#running-and-testing)
- [Results](#results)
- [What gave the most](#what-gave-the-most)
- [Stack depths](#stack-depths)
- [Tricks in TBSPEED](#tricks-in-tbspeed)
- [Tricks in TBSIZE](#tricks-in-tbsize)
- [The fixes](#the-fixes)
- [Ideas that would change behaviour](#ideas-that-would-change-behaviour)

## Running and testing

Run either version the same way you run TINYBAS, for example `python3 ref.py ../../experiments/tinybas-opt/TBSPEED.B8S` from `B8Script-interpreters/testing`.

`B8Script-interpreters/testing/test_tinybas.py` holds the check. It types 19 scripted sessions into the original TINYBAS and into a version, then compares every byte of output. The sessions cover run_tests' session, PRINT and expressions, LIST and crunching, line editing, every error, FOR (and the FOR stack emptied at the prompt), GOSUB, the other statements, INPUT, Ctrl-B, Ctrl-B in a loop that never ends a line, running out of memory, line 32767 as a target, RND(0), GOSUB and RETURN typed at the prompt, `RUN n`, the memory limit to the byte, and BYE.

```bash
python3 test_tinybas.py TBSPEED TBSIZE
```

```bash
python3 test_tinybas.py --z80 out/z80 TBSPEED TBSIZE
```

The first runs on `ref.py`. The original is the oracle, and it must run clean on a checked `ref.py` too. Each version must match it both unchecked and on a checked `ref.py`, and its `.B8S` must equal what `b8strip.py` makes from its `.TXT`. The second compares each version with `ref.py` on every Z80 generic build in `out/z80` (small and fast, checked and unchecked). Both `.TXT` and `.B8S` are tested.

```bash
python3 ../../experiments/tinybas-opt/measure.py out
```

This prints the tables below. It needs the Z80 builds made by `build.sh`.

## Results

Clock cycles on the Z80 generic builds, from `harness_z80.py`, in millions:

- **startup:** from reset to the first prompt.
- **entry:** typing the sieve's 14 lines, from each line's CR to the next prompt (crunching and storing), summed.
- **sieve:** the sieve below (primes to 255, twice, with a GOSUB per prime), from the CR of RUN to the prompt after it.
- **session:** run_tests.py's Tiny BASIC session, to its last character.
- **free:** the bytes left for BASIC: the memory limit, 57088, minus the heap top at the first prompt.

```text
10 FOR K=1 TO 2
20 FOR I=0 TO 255:@(I)=1:NEXT I
30 C=0:S=0
40 FOR I=2 TO 255
50 IF @(I)=0 THEN GOTO 90
60 C=C+1:GOSUB 200
70 IF I>15 THEN GOTO 90
80 FOR J=I*I TO 255 STEP I:@(J)=0:NEXT J
90 NEXT I
100 NEXT K
110 PRINT C,S
120 END
200 S=S+I*(I-1)/7-(I+3)*2
210 RETURN
```

| Version | Build | Startup | Entry | Sieve | Session | .B8S | Heap at startup | Free |
|---|---|---|---|---|---|---|---|---|
| TINYBAS | small | 2.18 | 76.77 | 614.0 | 57.0 | 3,833 | 2,020 | 17,698 |
| | fast | 1.06 | 29.46 | 237.5 | 22.1 | | | |
| TBSPEED | small | 5.37 | 11.67 | 205.2 | 23.2 | 4,741 | 5,738 | 13,072 |
| | fast | 2.43 | 3.89 | 87.6 | 9.1 | | | |
| TBSIZE | small | 3.73 | 574.94 | 13,777.0 | 449.7 | 2,394 | 996 | 20,161 |
| | fast | 1.65 | 236.64 | 5,737.7 | 185.6 | | | |

At 4 MHz the sieve takes 2.6 minutes on the small build with TINYBAS, 51 seconds with TBSPEED and 57 minutes with TBSIZE.

On the fast build, times move by a few percent with where the text happens to sit, because of the skip cache: one byte of padding moved TINYBAS's sieve by 3%. Compare the small build's figures.

- **TBSPEED** runs the sieve 3.0 times as fast as TINYBAS on the small build and 2.7 times on the fast one. It stores typed lines 6.6 and 7.6 times as fast. Startup is slower, since it fills its tables (3.2 M more cycles on small, 0.8 seconds at 4 MHz). It leaves **4,626 fewer bytes for BASIC** (13,072 against 17,698): its tables take 3,718 more bytes of heap, and the program is 908 bytes longer.
- **TBSIZE** is 1,439 bytes smaller and leaves **2,463 more bytes for BASIC**: it has no tables (its heap is the 996-byte block alone), and the program is shorter. It runs the sieve about 22 times as slowly as TINYBAS, and stores lines about 7.5 times as slowly.

## What gave the most

These steps were measured as the versions were built, before [the fixes](#the-fixes).

**TBSPEED.** The sieve's cycles on the small build, step by step (each step is a commit):

| Step | Sieve | Entry |
|---|---|---|
| TINYBAS | 618.4 | 76.8 |
| Dispatch through tables of handlers (statements, operands, operators); keywords grouped by first letter | 269.9 | 11.6 |
| The expression evaluator as a chain of tail calls; numbers read through a table; no blanks in handler strings | 243.8 | |
| NEXT with `^`; a GOTO cache; rare branches moved out of the hot handlers | 225.6 | |
| A permanent bottom mark on the operator stack; operator handlers given the character; brackets closed by table | 203.7 | 11.6 |

The tables gave the most by far: they cut 56% of the sieve's cycles and 85% of the line entry's. TINYBAS spends much of its time on tests that fail and on text that is skipped, and on the Z80 skipped text costs about as much as text that runs. A table lookup replaces all of that with one fetch and a jump.

**TBSIZE.** The stripped size, step by step:

| Step | Bytes |
|---|---|
| TINYBAS | 3,793 |
| No character table: the statement handlers live in the keyword list; characters are tested where they are needed | 2,700 |
| Operators through a handler list; single-use words inlined; short words for repeated phrases | 2,480 |
| One pass for the end of an expression; Z counts in z; STOP and NEW reuse END; a cheaper statement pick | 2,370 |
| Smaller G, LIST, NEXT and PRINT; NEW writes its sentinel with the hex loader | 2,339 |
| The crunch walks the keyword list once per character, not once per keyword | 2,343 |

The character table and the code that builds it gave the most: about 1,100 bytes. The last step costs 4 bytes, and it is worth them. Walking the list from the start for every keyword made the crunch about 13.5 M cycles a character on the fast build, several seconds a character at 4 MHz. Once per character, it takes about 1.35 M.

## Stack depths

Peak depths over the 19 sessions, measured as `stackdepth.py` does: the most data cells and return-stack entries in use at once, on `ref.py`.

| Version | Data stack | Return stack | Deepest session |
|---|---|---|---|
| TINYBAS | 8 | 18 | input (return 18) |
| TBSPEED | 8 | 22 | input (return 22) |
| TBSIZE | 8 | 15 | input (return 15) |

All are well inside the 64 that every build holds. The `.TXT` and `.B8S` of each version give the same depths. In all three the return stack is deepest in the INPUT session, which reads and evaluates a line from inside a statement. TBSPEED's expressions are chains of tail calls, so their depth doesn't grow with their length.

## Tricks in TBSPEED

Cycles are for the small build unless the text says otherwise.

**Dispatch a character through a table of handlers.** TINYBAS looks a character's class up in a table of 4 bytes per character code, then tests the class; after each statement it tests for colon and CR. TBSPEED keeps one cell per character code in each of several tables, and jumps straight to the handler. Colon and CR have handlers of their own, so the loop has no test between statements.

```text
TINYBAS: [S B 4*z@+2+@{]   and after each statement: x@q@|0=( B4*z@+,:l! 5=(1t^;0) l@6=( ... ) ... )
TBSPEED: [X 1( t@,::+h@+@Y x@0=)]
```

With the operand and operator tables below, this took the sieve from 618 M to 270 M.

**The expression evaluator as a chain of tail calls.** Each operand handler ends by dispatching the operator after it, and each operator handler ends by dispatching the next operand: `t@,::+o@+@{]`. There is no loop, no flag and nothing skipped. A binary operator applies those stacked at or above its group, pushes its code, and dispatches the next operand:

```text
";1t^;y@,31>(F y@,31>)32 1y^.t@,::+o@+@{]"43:+z@+!
```

**A permanent bottom mark.** The operator stack's bottom byte is 0, set at startup and never popped. The end of an expression is then one tail dispatch on the top operator's finishing handler, with no test for the bottom. With the two tricks after it, this took the sieve from 226 M to 204 M.

**Numbers go on through a table.** After a digit, the next character is dispatched through table k, which is table z with the digits changed to "times 10 plus this digit, and go on". A number needs no loop of its own.

**Keywords grouped by first letter, the end letter as the token.** The crunch looks a character up in a table of the keywords starting with it, so it compares only those. Each word ends with a lowercase letter, which is its token minus 31: `PRINTa`, `IFb`, and so on. Typed text holds no lowercase outside strings, so a compare that reaches the end letter is a match. With the dispatch tables, line entry for the sieve fell from 76.8 M to 11.6 M.

**Relations by a byte table.** `<`, `=` and `>` give their codes, 18, 20 and 24 (16 plus twice 1, 2 and 4), from a byte table, and other characters give 0. The next character's code is ORed in, so `<=`, `<>` and `>=` (22, 26, 28) cost no tests:

```text
"d@+256+,1t^,d@+256+,:{|}0=1+t^;{ ... }"
```

**NEXT with `^`.** `^` adds the step to the variable and leaves the new value in one go: 7 characters fewer to run. TINYBAS now does the same.

```text
before:  @:@a@4+@+:{%!}
TBSPEED: 4+@i@@^
```

**Move a rare branch out of the hot path.** NEXT drops FOR entries above its variable's, which is rare. Written inline, that loop makes every NEXT skip 25 characters. TBSPEED moves it into the word D, so the skip is 3 characters. TINYBAS now does the same, in its word R; there it costs 7 bytes and saves 0.9% of the sieve on the small build.

```text
before:  ( f@b@ -0> f@10-@u@-&( 10~f^ b@ -0> f@10-@u@-&) 0)
TBSPEED: f@10-@u@-(D 0)
```

**A GOTO cache.** GOTO, GOSUB and IF…THEN n look up their line in a 256-slot cache by `n&255` before searching the program. A slot counts only if its number is n and its address isn't 0. Any change to the program sets a flag, and the next GOTO empties the cache first, clearing only the addresses. The run_tests session edits the program between runs, so there the cache costs time: 22.5 M without it, 25.7 M with a full clear, 24.1 M clearing only the addresses. The sieve gains; its share of the step above wasn't measured apart.

**No blanks in handler strings.** A handler runs as code, and every blank in it is dispatched like any command. The strings are written without the blanks that separate nothing.

**Tried and not kept:**

| Idea | Why not |
|---|---|
| GOTO searches from the current line when the target is ahead | A GOSUB typed at the prompt left the running flag set with a stale current line, so starting from it could find a different line. That is fixed now (see [The fixes](#the-fixes)), but this hasn't been tried again. The gain on short programs is small anyway |
| A false IF jumps to the CR by the line's length | The same stale-line problem, now fixed, and not tried again; the gain is about 1% |
| One reduce table per operator group | The code to push can't wait on the return stack across tail calls, and a memory cell for it costs more than the skip it saves: equal on small, slower on fast |
| Chain statements by tail calls | Saves only about 3 steps a statement |
| A recursive-descent evaluator | 35 nested brackets in a 72-character line would need about 70 return-stack entries; TINYBAS's byte stack takes them. Behaviour would change |
| Binary line numbers in the stored line | Lines would get longer, so memory would run out sooner |

## Tricks in TBSIZE

Bytes are for the stripped program.

**Handlers in the keyword list.** TINYBAS keeps 4 bytes for each character code (operator, class and handler) and builds that table at startup. TBSIZE has no table. Its keyword list is one string of entries, each a word, a blank and the word's handler, ending in `]`. Z walks to entry n by counting `]` characters. Y skips the word and its blank, then jumps into the handler, whose own `]` returns. The crunch matches a word up to its blank, and LIST prints one up to its blank.

```text
[Zz!z@(:,93=z^;1+z@)]
[Yw@%Z1(:,32-%1+%){]
"PRINT 1n!I0=(...)...]IF E0=(8Y0)144C;BD(NJ0)]GOTO EJ]...ABS ]"w!
```

The table, the code that fills it and the tests it needed came to about 1,100 bytes.

**Pseudo statements, and a pick by flag sums.** The five tokens that are never statements (THEN, TO, STEP, RND, ABS) need entries all the same, so the crunch can find them. Their handlers hold what a statement start needs for a character that isn't a keyword: THEN's is the WHAT? error, TO's steps over a colon, STEP's stores a typed line (for a digit), and RND's goes to the next line (for a CR). The pick adds flags to 16, THEN's entry, with no tests:

```text
16 B13=3*- B58=- BD2*- B:63>%91<&+ B127>( B144-:0<&+ A 0) Y
```

A CR adds 3 (RND's entry, 19), a colon 1 (TO, 17), a digit 2 (STEP, 18), and a letter or `@` takes 1 away (LET, 15). A token adds token − 144, clamped at 0 by `:0<&` (a value ANDed with its own sign flag is itself when negative, else 0), so PRINT, 128, gives 0, and tokens from 144 up stay on WHAT?. Without the clamp, the five entries would need code of their own to give WHAT?: 7 bytes more.

**Operators through a handler list.** F pops an operator code and runs entry number `code` (counting from 0) of one string, walked by Z as above. Unused codes are empty entries, one `]` each: codes 0 to 3 are the bottom mark, `(` and two spares.

```text
[F"]]]]s@25173*...]:0<(~0)]P@]]]-0<~]-0=~]...+]-]]]]]]]*]:(/;0)(%;4x!0)]~]"1~y^1+,Z{]
```

A chain of tests on the code took 44 bytes more. The operator codes were chosen to keep the list short: the openers `(`, RND, ABS and `@` are 1, 4, 5 and 6, so one test, `j@4&`, finds the three that step over a `(` of their own.

**One reduce rule for `)` and the end.** The evaluator is a shunting yard. O gives a binary operator's code, and 8 for anything else, so a `)`, a comma or the end of the line reduces the stack with the same comparison as an operator of the lowest priority. Merging the two final reduces saved 10 bytes. Unary minus is code 26, in the `*` `/` group, which gives the same results as a group of its own and spares 6 empty list entries.

**Messages 7 bytes apart.** The error codes are renumbered so that each message is found by arithmetic. `[ ` pushes the address of the first quote, and each message takes 7 bytes with its quotes, so message x starts 7x − 6 bytes on. HOW? is shorter, so it goes last. TINYBAS now does the same.

```text
before:  x@1=("WHAT?"$0) x@2=("HOW?"$0) x@3=("SORRY"$0) x@4=("BREAK"$0)     59 bytes
TBSIZE:  [ "WHAT?""SORRY""BREAK""HOW?"]x@7*6-+$                              38 bytes
```

An anonymous block holds the strings because `b8strip.py` drops a string followed by `;` as a comment, so a plain `"WHAT?""SORRY""BREAK""HOW?";` would vanish from the stripped program.

**Run another statement's handler.** `9Y` runs entry 9, END, and `8Y` runs entry 8, REM. STOP, NEW, RUN's empty program and the CR at the end of a direct line all end with END's handler. A false IF skips the rest of its line with REM's, and storing a typed line finds its end the same way.

**Count with a flag.** A comparison gives −1 or 0, so adding it counts down. Z counts the `]` characters it passes this way:

```text
before: :,93=(1~z^0)
TBSIZE: :,93=z^;            4 bytes fewer
```

**Short words for repeated phrases.** `[A1t^;]` steps the text pointer, `[Bt@,]` reads the character there, `[CB=:(A0)]` steps over a given character, `[WC0=(1x!0)]` expects one or gives WHAT?, `[L13'10']` ends a line. A phrase used 3 or more times is cheaper as a word; a word used once is cheaper inlined, by 4 bytes each.

**Write a record with the hex loader.** NEW puts the end-of-program sentinel (32767, a length of 4, a CR) at p. The loader stores bytes from an address, so one load writes all three, low byte first. It also writes the platform's RET byte after them, into free memory, where it does no harm. TINYBAS now does the same, at startup too.

```text
before:  32767p@!4p@2+.13p@3+.     21 bytes
TBSIZE:  p@`FF7F040D;              12 bytes
```

**A clear loop that counts by twos on the stack.** RUN sets A to Z to 0. TINYBAS now does the same:

```text
before:  0a!1(0v@a@+!2a^52<)       19 bytes
TBSIZE:  52:(2-:v@+0%!:);           16 bytes
```

**A range test with one compare.** A line number must be 1 to 32766. Adding 32767 wraps that range onto −32768 to −3 and sends every other value to −2 or above, so one compare tests both ends. TINYBAS now does the same:

```text
before:  :u!1<u@32766>|            14 bytes
TBSIZE:  :u!32767+3~>              12 bytes
```

**The crunch stores every character.** A blank is stored as −1 but doesn't move the write pointer, so the next store covers it: `l@n@. l@0<1+n^;`. The two branches of TINYBAS's store become one.

**The crunch walks the list once.** After a failed compare, `j@1Z` carries on to the next entry from wherever the compare stopped. Starting from the top of the list for every keyword was 4 bytes shorter and 10 times as slow (see [What gave the most](#what-gave-the-most)).

**Tried and not kept:**

| Idea | Why not |
|---|---|
| A recursive-descent evaluator | Deep brackets would need far more return-stack entries than TINYBAS's byte stack, so behaviour would change |
| The messages as entries in the keyword list | Bigger than the 7-byte spacing |
| A walker that counts separators of any kind | Bigger than counting `]` |
| The stop flag q merged into the error code x | 3 bytes more |
| Pseudo entries without the clamp in the pick | 7 bytes more |
| RUN through the CR handler | Changes when Ctrl-B is polled, so a Break could land on a different line |
| The ` IN ` line written into the line buffer and printed from there | No gain |
| A word for the move U's two directions share | No gain |
| Unary minus as 26 with the openers at 2, 4 and 6 | 26 & 6 isn't 0, so unary minus looked like an opener; the openers moved to 4, 5 and 6 and the test to `j@4&` |
| Walking the keyword list from the top for each keyword | 4 bytes smaller, 10 times as slow to crunch |

## The fixes

PR 88 and PR 89 found bugs that all three share. They are fixed in all three, the same way, so the versions still match TINYBAS keystroke for keystroke:

- **The memory limit is 57088 (DF00h),** at or below the heap limit of every generic build. It was 65024, past the Z80 builds' F000h. It sits in a word of its own near the top, marked by a one-line note that `b8strip.py` keeps, `"! A is memory limit.";`, so that someone holding only the `.B8S` can find it: A in TINYBAS and TBSPEED, T in TBSIZE (all 26 letters were taken; TBSPEED's INPUT word moved from A to R, with RUN's code moved into its handler, and TBSIZE's crunch moved into G, its only caller). Keep it below the heap limit: a machine with less memory, or CP/M with the BDOS lower, needs it lowered. That explanation is an ordinary comment in the `.TXT`, which the strip drops. The only other note kept is K's, the Break key.
- **RND(0)** gives HOW?, as dividing by 0 does, with no division done. It leaves 0, as a division by 0 does. A missing operand counts as 0, so `RND(` gives HOW?, as `1/` always has.
- **A GOSUB typed at the prompt** comes back to the typed line. Each typed line now starts with the current line at 0 and the GOSUB stack empty, and RETURN sets the running flag from the line it returns to, so a RETURN to the typed line stops running there. A RETURN typed with no GOSUB before it on the same line is HOW?. Before, the RETURN left the running flag set with a stale current line, and the end of the typed line ran on into the line buffer.
- **`RUN n`** starts at line n, as `GOTO n` does: HOW? if there is no line n. The number is worked out before A to Z are cleared. `RUN` alone starts at the first line.
- **Line 32767 is never a target.** The end-of-program sentinel is numbered 32767, so `GOTO 32767`, `GOSUB 32767`, `IF … THEN 32767` and `RUN 32767` found it and ran on past it. All four go through one word, J, which now turns 32767 (and any n below 1) into 0 with `:1+0>&` before the search: no line is numbered 0, so the answer is HOW?, as for any missing line. In TBSPEED this is in the GOTO cache's miss handler only, so a cache hit pays nothing, and the sentinel is never filed.
- **The FOR stack is emptied at every prompt**, as the GOSUB stack is. A FOR typed at the prompt left its entry, pointing into the line buffer, so a later NEXT (`FOR I=1 TO 3:? I:GOTO 110` with `110 END`, then `GOTO 100` with `100 NEXT I`) went back into whatever the buffer held, with the running flag set. Now that NEXT, typed or in the program, is HOW?. The reset moved from the error report into the command loop.
- **Ctrl-B stops any loop that jumps.** The Break check ran only at the end of a line, so `10 GOTO 10` couldn't be stopped. Every jump through J (GOTO, GOSUB, `IF … THEN n`, `RUN n`) now counts on the same 1-in-16 counter as a line end, after it has set the new line, so BREAK reports the line jumped to, as at a line end. TBSPEED's counter moved from a cell in its block to the free variable q, which also makes each line end a little faster; the check costs its sieve 0.7% on the small build. TBSIZE's line end goes through J itself (the next line's number, then J, unless it is the sentinel's or the line was typed): J's check then serves both, 29 bytes fewer than keeping the line end's own, for 0.1% of its sieve.
- **`FOR … STEP 0`** still loops for ever, as in Palo Alto Tiny BASIC.

TINYBAS also runs clean on a checked build now, as the versions always have: dividing by 0 gives HOW? and 0 without dividing, and FOR with no variable stores its start value into h, a temporary, rather than address 0. And it took the free savings from TBSIZE (messages 7 bytes apart, the sentinel by the hex loader, the clear loop, the one-compare line test) and NEXT with `^` and its unwinding loop in a word from TBSPEED.

Two gaps remain in all three, left as they are (Robb, 2026-12-13):

- **A loop on one line through NEXT can't be stopped**: `FOR I=1 TO 2 STEP 0:NEXT I` neither ends a line nor jumps, so Ctrl-B never stops it. Counting in NEXT too would close it, but at a cost in every loop.
- **NEXT can still run a typed line with the running flag set** within that line: with `100 NEXT I`, typing `FOR I=1 TO 3:IF I=1 THEN 100` jumps to 100 (running), and NEXT returns into the typed line still running; when IF is false the end of the typed line is taken for a program line, and the bytes after it in the buffer as the next line's number. RETURN avoids this by setting the running flag from the line it returns to; NEXT doesn't.

## Ideas that would change behaviour

| Idea | For | What it would save | Cost |
|---|---|---|---|
| GOTO searches from the current line when the target is ahead | TBSPEED | Little on short programs; more on long ones with forward jumps | Possible now that the stale current line is fixed |
| A false IF jumps to the CR by the line's length | TBSPEED | About 1% of the sieve | Possible now, as above |
| Binary line numbers in the stored line | TBSPEED | Faster line lookup | Longer lines: memory runs out sooner |
| A recursive-descent evaluator | TBSIZE | Probably a shorter evaluator (not measured) | Bracket depth limited by the return stack, below TINYBAS's |
