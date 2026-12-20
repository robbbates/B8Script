# B8Script Style

Dec 8, 2026 · @ROB8S

B8Script packs a lot into each character, so a program is easy to write and hard to read. This guide is about the reading: how to lay out, name and comment a program so that someone else (or you, next month) can follow it. Each rule comes from what the corpus already does. The language is in [b8script.md](b8script.md), and the idioms this guide recommends are in [idioms.md](idioms.md).

This is Robb's house style, a guide and not part of the language: it can change, and a program that ignores it is still correct B8Script.

**Contents**

- [Two files](#two-files)
- [Comments](#comments)
- [Stack effects](#stack-effects)
- [Spacing](#spacing)
- [Indentation](#indentation)
- [Control flow](#control-flow)
- [Naming](#naming)
- [Values and flags](#values-and-flags)
- [The return stack](#the-return-stack)
- [A checklist](#a-checklist)

## Two files

Every program is written twice over, by one hand and one tool:

| File | For | What it holds |
| --- | --- | --- |
| `NAME.TXT` | Reading | The program with every comment, laid out as this guide says. It runs the same as the `.B8S`, more slowly |
| `NAME.B8S` | Running | `NAME.TXT` stripped by `b8strip.py`: no comments, and only the spaces that separate |

Write and change the `.TXT`, and make the `.B8S` from it, never the other way. So the `.TXT` can spend characters on the reader: the stripper takes them out of the program that runs.

[↑ Back to top](#b8script-style)

## Comments

**A comment is a string dropped at once:** `"text";`. It does nothing, but in the `.TXT` it is still read each time it runs.

- **Comment before, not inside.** Put a word's notes just before its definition, and a loop's explanation above the loop. A comment inside a loop runs on every pass, so it slows the `.TXT` each time round.
- **Open with what the program is**: the game, its rules, its keys, the screen size it needs. In the opening comment, plain prose is flush left, and a keyed list (`Statements:`, `Errors:`, `Keys:`) gives its entries' second and later lines a two-space hanging indent:

  ```text
  "Errors: WHAT? (syntax)  HOW? (no such line, divide by 0, RND(0), RETURN or NEXT";
  "  without GOSUB or FOR)  SORRY (out of memory, which ends at the heap limit, or";
  "  stack)  BREAK (Ctrl-C while running).";
  ```

- **Then a Variables block**, one line per variable or group, saying what each holds and which words use it as scratch:

  ```text
  "Variables";
  "  g  the grid, 7 cells: row 0 spare, rows 1 to 5 the lights, row 6 spare";
  "  x y  the cursor, column and row, each 0 to 4   n  key";
  "  a  play on   b j  used by P   d i j  used by V   r  random state";
  ```

- **Then sections**, each opened by a one-word comment: `"Routines";`, `"Main program";`.
- **Setup code that has to sit between word definitions** gets a comment saying why it sits there: a word above it has to exist first, or a word below it reads what it sets up. For example, EVENTS sets its end event `[2` before anything else runs, "so that it is set however the tour ends", and FORM builds each form's table of methods (`3F n!`) right after the words that go in it, because the next form borrows from that table.
- **Say why, not what,** where the code is clear: `"one division gives both row and column"` helps; `"divide by 40"` doesn't.
- **A slash in a comment** needs doubling only right before the closing quote, where it would escape the quote: a comment that ends in a slash ends in `//`. A single slash anywhere else is fine, as in `"How it works: docs/programs/CHESS.md"`, since a comment is never printed.
- **A note for the stripped program** starts with `!`, which `b8strip.py` keeps: `"! K tests Break key.";`. Keep one only to mark a setting a user may need to change for their own machine, so that someone holding only the `.B8S` can find it. Make it one short line, and put the explanation in an ordinary comment, which the strip drops. Every other comment is ordinary.

[↑ Back to top](#b8script-style)

## Stack effects

Give every word a stack effect in its comment: what it takes, `--`, and what it leaves, top of the stack on the right. Then a short line on what it does:

```text
"R: ( n -- r )  a random number from 0 to n-1";
[Rr@25173*13849+:r!256/;255&%M]
"S: ( x y -- )  make that cell alive (x 1-32, y 1-16)";
[S 34*+g@+ 1%.]
```

- `( -- )` for a word that takes and leaves nothing; still write it.
- `R:` marks the return stack, when a word leaves something there: `( a -- ) R:( -- a )`.
- **Name what each value is**, not just how many: `( row col -- )`, not `( a b -- )`.
- **Name the variables a word changes**, after the effect: `"P: ( -- )  print the grid; uses j and a"`.
- **Across a long stretch of the main program**, note what the stack holds where it isn't obvious: `"the score is under the loop's counter";`.

[↑ Back to top](#b8script-style)

## Spacing

Spaces cost nothing in the `.B8S`, so in the `.TXT` they show the program's grammar.

- **A phrase is written solid**: a value and what is done to it at once. `x@1+`, `1i^`, `g@s@<`, `13'10'`, `:0<(~0)`.
- **A space between phrases**, as between words of a sentence: `1i! 1( i@# " "$ 1i^ 11<)`.
- **The flag hugs its bracket**, `g@s@<(` and `11<)`; a space after `(` when the body is more than a phrase: `g@s@<( "Higher."$ L 0)`.
- **Two spaces** between groups on a line that does several things, as LIFE's neighbour count does: `a@35-,  a@34-,+  a@33-,+`.
- **The spaces that must stay**: between two numbers (`5 3~`), between `)` and a `(` that is not an else (`0) (`), and after a grave before a hex character. The stripper keeps them.

[↑ Back to top](#b8script-style)

## Indentation

**One step is three spaces**, as in most of the corpus. The rule is one line:

**A line is indented one step for each block open where it starts**, counting a word's `[` as a block.

- **Closers trail.** End the last line of a block with its closer (`0)`, `11<)`, `]`), rather than starting a line with one. Then the rule above needs no exceptions, and a case ladder's last case lines up with the others.
- **A word's body** starts on the `[X` line and goes on one step in:

  ```text
  [P 0 0Y
     1j! 1( R 32 1( 1a^, ".O"+,' 1-: ); L 1j^ 17<)
     "Generation /k"$]
  ```

- **A loop's body** the same, its test the last phrase of its last line:

  ```text
  1( "Your guess: "$ N g! L 1t^;
     g@s@<( "Higher."$ L 0)
     g@s@>( "Lower."$ L 0)
     g@s@-)
  ```

- **Nested blocks** add a step each. LIFE's G opens the word and two loops on its first line, so the inner body is three steps in, and the outer loop's closer trails the inner loop's:

  ```text
  [G 1j! 1( R 32 1(
           1a^;  N a@,| 3= 1&  a@g@-h@+.
           1-: ); 1j^ 17<)
     g@h@g!h!]
  ```

- **A block that opens and closes on one line** doesn't change the indent of the next.
- **Keep lines under about 90 characters**, as nine in ten lines of the corpus are. Break a long line between phrases, never inside one. A printed string longer than that is exempt: splitting it into two prints would change the code.
- **Four programs bend the layout to a byte limit**, since every space and comment of a `.TXT` is in memory while it runs:
  - **CHESS.TXT** stays at 18,216 bytes or under. With it loaded, `ref.py` leaves about 690 bytes for the move lists, and a search at depth 5 needs 562. So each piece's moves in its generators stay on one line however long, and the story of the search, the thinking and the key stop is told in its overview, [docs/programs/CHESS.md](programs/CHESS.md), rather than in the `.TXT`.
  - **SUPERTRK.TXT** stays under 19,900 bytes: at 20,194 it ran a checked `ref.py` out of heap. So a note's second and later lines are indented two spaces rather than three, and its notes stay short. Its help, word X, prints in strings of at most 79 bytes, two lines of the screen each, so that `b8strip.py --wrap` gives it lines an editor can take (Robb, 2026-12-17); the header points to X rather than listing the keys, which paid for the split.
  - **REVERSI.TXT** stays at 19,250 bytes or under. A checked `ref.py` runs it up to 19,366 bytes; one byte more and the search's 912-byte block no longer fits under its heap limit. So its notes don't repeat one another: the overview, [docs/programs/REVERSI.md](programs/REVERSI.md), gives the whole picture, and each word's note says what that word does.
  - **B8SCALC.TXT** stays at 15,731 bytes or under. The load command reads a file into a 6,144-byte block on the heap, and with one more byte that block no longer fits under the generic Z80 build's heap limit (`test_b8scalc.py` lays the heap out as that build does). So Y's body is not indented a step for its word, the cases of its ladders sit at the selector's level, and a few long lines stay long.

[↑ Back to top](#b8script-style)

## Control flow

**`)(` is never split.** A space or a line break between `)` and `(` is not an else: it makes an ordinary block start, which takes a flag. So `)(` goes **at the end of a line**, closing one case and opening the next.

**One case per line** in a case ladder or an else-if chain. The first case opens on the line of the selector; the cases after it are indented one step; the last one ends with `0)`:

```text
k@ :121=( ; "yes"$ 0)(
   :110-\ ; "no"$ 0)(
   ; "other"$ 0)
```

That is the indentation rule above at work: each line ends with `)(`, which leaves one block open, and the last line closes it.

- **A short if-else** may stay on one line when it fits: `a@5>( "Big"$ 0)( "Small"$ 0)`. Two cases that don't fit, and every chain of three or more, go one case per line:

  ```text
  e@1<( "The Enterprise has been destroyed."$ L 1q! 0)(
     "Energy /e"$ L 0)
  ```

- **The fast switch** `:N=:( ;; work 1 0)\` tests the selector against N, does the case's work and leaves the word, so no case falls through to the next. Write one case per line, at the body's level, since each line closes its own block:

  ```text
  [F 1~y^,
     :16=:( ;; + 1 0)\
     :17=:( ;; - 1 0)\
     :24=:( ;; * 1 0)\
  ```

- **Else-if by nesting** adds a step for each level, so it drifts right. Prefer the flat case ladder ([Control flow](idioms.md#control-flow) in idioms.md) for more than two levels.
- **Use `)(` for an else**, not the old copied flag (`:( then 0)0=( else 0)`).
- **A guard clause** leaves a word early on its own line, at the top of the body: `[T t@1<:( "No torpedoes left."$ L 0)\`.
- **Leaving with `\`** reads best at the start or end of a line, where the eye looks for exits: `1( test 0=\ body 1)` or `1( ... cond\`.
- **An if ends with `0)`, a loop with its test.** A loop's test is the last phrase before its `)`: `1i^ 11<)`, `g@s@-)`.

[↑ Back to top](#b8script-style)

## Naming

- **Kit words keep their kit letters.** `M` modulo, `R` random, `K` the seeding key wait, `L` new line, `Y` the cursor, and the rest in [Kit letters](idioms.md#kit-letters). A reader who knows the kits then knows them in every program. Don't give a kit's letter to anything else in a program that loads that kit.
- **Pick a letter that says what a word does** where one is free: `D` draw, `P` print or place, `T` turn, `W` win test. Where none is, say what the word is in its comment and in a names file.
- **Variables by what they hold**: `s` score, `t` tries or time, `x y` a position, `l` level, `q` quit, `g` a grid's address, `r` the random state. `i j k` count loops and are scratch.
- **Scratch is shared, so say who uses it.** The 26 variables are global: a word that reuses one its caller still needs breaks the caller quietly. List each word's scratch variables in the Variables block, and prefer the stack in short reusable words.
- **A names file**, `NAME.SYM` beside the program, names the letters for `b8pretty.py`, which then lists the program with those names (`games/MASTER.SYM` is an example).

[↑ Back to top](#b8script-style)

## Values and flags

- **Store true as 1 when it is only tested.** `(`, `)`, `\` and `0=` take any nonzero value as true, so a flag that is only tested can be 1: `1q!` rather than `1~q!`, and `1f@-f!` toggles it. Keep −1 where the flag is masked (`flag n&`), compared with `=`, added, or used as a number.
- **Not-equal in a test is `-`:** `-(`, `-)`, `-\`. The difference is nonzero exactly when the two differ, so `k@113-(` reads "unless k is q". Write `=0=` only where a real −1/0 flag is needed.
- **NOT of a flag is `0=`;** `~` negates.
- **Character codes are numbers,** so say which character: `113=` with "q" in the comment that lists the keys.
- **Constants that run hot go in variables,** with their meaning in the Variables block: a literal is read digit by digit every time it runs.
- **Hex in comments, decimal in code.** Write `61440` and say F000h beside it.

[↑ Back to top](#b8script-style)

## The return stack

- **Keep `{` and `}` balanced inside a block,** and close to each other: `{:}%` (over) and `{%}%` (rot) are a phrase each. `)` jumps to whatever is on top of the return stack, so an unbalanced `{` inside a block is a bug unless it is the point.
- **A value parked across a whole body** marks its edges: the counted loop `n 1( { body } 1-: );` reads as brackets round the body, and the body keeps its own `{ }` balanced inside.
- **Return-stack tricks** (goto, eval, leaving a caller) get a comment that says what is on the return stack at that point.

[↑ Back to top](#b8script-style)

## A checklist

- [ ] An opening comment: what it is, the keys, the screen it needs.
- [ ] A Variables block, with each word's scratch.
- [ ] A stack effect on every word.
- [ ] Kit words under their kit letters.
- [ ] Three-space steps, one for each block open where a line starts; closers trail.
- [ ] `)(` at the end of a line, never split; one case per line in a chain.
- [ ] `-(` for not-equal; true stored as 1 where it is only tested.
- [ ] `{ }` balanced inside every block.
- [ ] A loop's explanation above the loop, not inside it.
- [ ] The `.B8S` made from the `.TXT` with `b8strip.py`, and both run.

[↑ Back to top](#b8script-style)
