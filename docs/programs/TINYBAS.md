# How TINYBAS works

[`programs/TINYBAS.TXT`](../../programs/TINYBAS.TXT) has the words; this is the view from above.

TINYBAS is a Tiny BASIC interpreter written in B8Script: an interpreter running inside an interpreter. It has PRINT,
LET, IF..THEN, GOTO, GOSUB, RETURN, FOR..TO..STEP, NEXT, INPUT, REM, END, STOP, LIST, RUN, NEW and BYE, several
statements to a line, 16-bit signed numbers, the variables A to Z, an array `@(0..255)`, RND and ABS. A line typed
with a number is stored; a line without one runs at once.

It is about 3.8 KB once stripped. Three ideas keep it that small: lines are crunched to tokens as they are typed,
every character's meaning is in one table, and the statement handlers are strings of B8Script that are jumped to.

## The flow

```
M  read a line (G), crunch it (T), run it (X), report any error (O), until BYE
X  run statements one after another: S runs one, then a colon, the next line or a stop
S  look up the statement's handler in the table, and jump to it
```

`M` is the command loop. A typed line runs with the same `X` that runs a stored program: RUN only sets the line `c`
and the text pointer `t`, and so do GOTO, GOSUB, FOR and NEXT. A line that starts with a number isn't a statement:
the digits' handler stores it (`I`) instead.

## Lines and crunching

`T` crunches a line in place as it is typed: keywords become one byte (80h plus their place in the keyword list),
blanks outside strings are dropped, `?` becomes PRINT, and after REM the rest is copied as it is. The keyword list is
one string, each word ending in a blank:

```
"PRINT IF GOTO GOSUB RETURN FOR NEXT INPUT REM LET END STOP LIST RUN NEW BYE THEN TO STEP RND ABS "
```

`T` and `L` (LIST) both search it, and the closing quote ends their search. `L` spells the tokens out again, with
spaces round them.

Stored lines sit from `p` to `e`, above the heap's top, in memory that is never allocated. They are kept in order of
their numbers, and each is: number (2 bytes), length (1 byte, the whole line), text, CR. A line numbered 32767 is
always last, a sentinel, so a walk through the lines needs no end test. It is put there by the hex loader:

```
p@`FF7F040D;
```

`I` stores a line: it finds the first line numbered as much or more (`Q`), takes out an old line with that number,
and moves the rest up to make room (`U`, a move safe for overlaps). Lines may grow up to the memory limit `A`, which
the interpreter leaves in the first heap cell.

## The character table

`z` holds 4 bytes for every byte value c, at z + 4c:

| Byte | Holds |
|---|---|
| 0 | operator class: 16 `+`, 17 `-`, 24 `*`, 25 divide, 9 to 12 a relation, 1 `)`, 5 colon, 6 CR |
| 1 | operand class: 64 a digit, 65 a letter, or a prefix: 32 unary minus, 1 `(`, 10 RND, 11 ABS, 12 `@` |
| 2, 3 | the address of the statement handler |

So one lookup answers "what is this?" for every character, in the expression reader and in the statement runner
alike. Every entry starts with a handler that reports WHAT?, and the start-up fills in the rest.

## The handlers: strings jumped to

A statement handler is a string of B8Script code that ends in `]`. The program keeps its address in the table:

```
"1t^; E J]"130 4*z@+2+!
```

This is GOTO (token 130): step past the token, evaluate the expression, jump to that line. `S` runs a statement by
pushing the handler's address on the return stack with `{`, and its own `]` then returns into it:

```
[S B 4*z@+2+@{]
```

The handler's `]` returns to the word that called `S`. So the table drives the interpreter, with no chain of tests on
the token. Letters share one handler (LET without the word), and END and STOP share one string.

## Expressions

`E` reads an expression in one pass, with operator precedence. Operands go on the data stack; operators go on a byte
stack at `y`, as codes whose priority is the code OR 7. Before pushing an operator, `E` applies (`F`) every stacked
operator of the same or higher priority. A bracket, RND(, ABS( and @( are pushed as openers, and `)` applies down to
its opener.

Relations are joined from their characters: `<` is 9, `=` is 10, `>` is 12, and a pair is ORed, so `<>` is 13 and
`<=` is 11. Each relation is 8 plus a mask of 1 less, 2 equal, 4 greater, and `F` tests it with one compare:

```
7&{- :0<1&%:0=2&%0>4&||}&0=0=1&
```

a − b gives the flag 1, 2 or 4, and the mask keeps it or not. True is 1.

`F` picks the operator with a fast switch, a chain of `:N=:(;; work 1 0)\`, where each case leaves `F` as soon as it
has run.

## Errors

A mistake stores a code in `x` (1 WHAT?, 2 SORRY, 3 BREAK, 4 HOW?) and the word carries on, keeping the stack
balanced, until `X` sees it and stops. `O` prints the message. The four messages are one string block, and with their
quotes each takes 7 bytes, so message x starts 7x − 6 bytes in:

```
[O x@( [ "WHAT?""SORRY""BREAK""HOW?"]x@7*6-+$
```

A divide by zero is HOW? and gives 0, with no division done, so a build that checks for errors runs clean.

## Tricks

- **One compare for a range.** A line number must be 1 to 32766. Adding 32767 wraps that range onto −32768 to −3 and
  everything else onto −2 and up, so `32767+3~>` tests both ends at once.
- **Unsigned compares.** Memory addresses can pass 32767, so they are compared with 32768 added to both sides.
- **The sentinel is never a target.** `J` (GOTO) turns 32767 and anything below 1 into 0 with `:1+0>&`, and no line
  is numbered 0.
- **BREAK.** The break event `[1` only sets `k`. The program looks at `k` at the end of each line and at each GOTO,
  so a loop that never ends still stops, at a clean point.
- **RND** takes 12 bits from the middle of a linear congruential generator; RND(0) is HOW?.
- **A GOSUB typed at the prompt** comes back to the prompt, because the typed line runs as line 0.

## Memory

`v` is one block: the variables A to Z at v + 0, the GOSUB stack at v + 52, the FOR stack at v + 116 (10 bytes an
entry: variable, limit, step, line, text pointer), the line buffer at v + 196, INPUT's buffer at v + 276, the `@`
array at v + 356, the operator stack at v + 868, the keyword list's address at v + 990 and the BYE flag at v + 992.
The cell just below `v` is the first heap cell, which keeps the memory limit.

## Things to know when reading it

- A FOR body always runs once: the test is in NEXT. STEP 0 loops for ever. NEXT V unwinds to V's loop.
- INPUT evaluates what you type as an expression, with the same `E`, by parking `t` on the return stack.
- `E` is never re-entered, so its temporaries are safe: `V` calls it for an `@(` target only from outside `E`, and
  inside `E` an `@(` is an operator.
