# B8Script Tutorial

Dec 8, 2026 · @ROB8S

B8Script is a tiny programming language in which every command is one character. It was made for little 8-bit computers with 64 KB of memory, and it is fun on a modern computer or a phone too. This tutorial takes you from nothing to a small game in ten short steps. You need no programming experience.

**Contents**

- [Getting started](#getting-started)
- [1. The stack](#1-the-stack)
- [2. Printing](#2-printing)
- [3. Moving things on the stack](#3-moving-things-on-the-stack)
- [4. Variables](#4-variables)
- [5. Decisions](#5-decisions)
- [6. Loops](#6-loops)
- [7. Words of your own](#7-words-of-your-own)
- [8. Keys](#8-keys)
- [9. Random numbers](#9-random-numbers)
- [10. A game: guess the number](#10-a-game-guess-the-number)
- [Where next](#where-next)

## Getting started

The easiest place to try B8Script is the web player, [`web/b8script.html`](../web/b8script.html): download it and open it in a browser. Pick any program from its menu, press **Edit**, replace the text with your own, and run it.

On Windows, `B8SE.EXE` in [`B8Script-interpreters/win32/base/`](../B8Script-interpreters/win32/base/) is a line editor: type a line, press Return, and it runs. Start each line with a space, because a line that starts with a digit is stored as a numbered program line instead. For a whole program, save it in a text file such as `GUESS.B8S` and run it with `B8S GUESS.B8S`.

Both are *checked*: when you make a mistake, they stop and say what went wrong. If a program runs away, press **Ctrl-C**.

What went wrong is a letter, such as `Z` for dividing by zero, and where. These two print the full report: `Err Z @ 3,5` is line 3, column 5, and the next two lines show the stacks. The smallest checked interpreters for the 8-bit machines print only the letter and how many bytes into the program the mistake is, such as `Z14`; `python3 b8sloc.py GUESS 14` (the script is in `B8Script-interpreters/testing/`) turns that into a line and a column of `GUESS.B8S`, or of `GUESS.TXT` if the `.B8S` was stripped from it. The [cheat sheet](cheatsheet.md) lists the letters.

[↑ Back to top](#b8script-tutorial)

## 1. The stack

B8Script keeps its numbers on a **stack**, like a stack of plates: you put a number on top, and you take numbers off the top. A number in your program goes onto the stack; `+` takes two off, adds them, and puts the sum back; `#` takes one off and prints it.

```text
2 3+#
```

This prints `5`. The numbers come first and the operator after them, so the order you write things in is the order they happen:

| Ordinary maths | B8Script | Prints |
| --- | --- | --- |
| (2 + 3) × 4 | `2 3+4*#` | 20 |
| 2 + 3 × 4 | `2 3 4*+#` | 14 |
| 10 − 4 | `10 4-#` | 6 |

Two numbers next to each other need a space between them: `12 34` is two numbers, `1234` is one. Spaces are otherwise ignored. Numbers are whole numbers from −32768 to 32767. A negative number is a number and `~`, which negates: `5~` is −5.

[↑ Back to top](#b8script-tutorial)

## 2. Printing

`"` starts and ends a piece of text, a **string**, and `$` prints it. `/;` inside a string starts a new line.

```text
"Hello, world!/;"$
"The answer is "$ 6 7*#
```

This prints `Hello, world!` and, on the next line, `The answer is 42`. `#` prints a number with no spaces around it, so the space before the closing quote matters.

`'` prints one character from its code: `72'105'` prints `Hi`.

A string that is never printed is a **comment**: write it and drop it with `;`.

```text
"This is a note to myself";
```

A slash in a string starts an escape, so a real slash is written twice: `"either//or"$`.

[↑ Back to top](#b8script-tutorial)

## 3. Moving things on the stack

Three characters rearrange the stack:

| Char | Name | Does | Example | Prints |
| --- | --- | --- | --- | --- |
| `:` | dup | Copies the top | `5:*#` | 25 |
| `;` | drop | Throws the top away | `1 2;#` | 1 |
| `%` | swap | Swaps the top two | `10 3%-#` | −7 |

`/` divides and leaves two answers, the quotient and then the remainder on top. Usually you want one of them: `17 5/;#` prints the quotient, 3, and `17 5/%;#` prints the remainder, 2.

[↑ Back to top](#b8script-tutorial)

## 4. Variables

The 26 lowercase letters are **variables**, boxes that each hold one number. `!` stores into a box and `@` fetches from it:

```text
7x! x@#
```

This prints `7`: "7, into x, store", then "x, fetch, print". The letter alone gives *which box*, not what is in it, so reading a variable is always `x@`.

`^` adds to a variable and leaves the new value: `1i^` adds 1 to i. Drop the value with `;` when you don't need it.

```text
100m! 25~m^; "You have /m coins./;"$
```

This prints `You have 75 coins.`: inside a string, a slash and a variable's letter print its value. (That's why a real slash is `//`.)

A variable holds rubbish until you store into it, so always store before you read.

[↑ Back to top](#b8script-tutorial)

## 5. Decisions

`<`, `>` and `=` compare two numbers and leave a **flag**: −1 for true, 0 for false. Any number other than 0 counts as true.

Round brackets make a **block**. `(` takes a flag: if it is true the block runs, and if it is false the block is skipped. The closing `)` takes a flag too, which asks "go round again?", so a block that should run once ends with `0)`.

```text
7a! a@5>( "Big"$ 0)( "Small"$ 0)
```

This prints `Big`. A second block written straight after the first one's `)`, with no space, is the **else**: it runs when the first one didn't. With `3a!` it prints `Small`. A space between `)` and `(` would make the second block an ordinary one, wanting a flag of its own.

To test "not equal", subtract: `a@5-(` is true whenever a isn't 5. To flip a flag, `0=`.

[↑ Back to top](#b8script-tutorial)

## 6. Loops

A loop is a block whose `)` gets a true flag when it should go round again. `1(` always goes in.

```text
1i! 1( i@# " "$ 1i^ 11<)
```

This prints `1 2 3 4 5 6 7 8 9 10`. Each time round, it prints i and a space, adds 1 to i, and goes round again while the new value is less than 11.

A count can live on the stack instead of in a variable:

```text
5 1( :# " "$ 1-: ); "Liftoff!"$
```

This prints `5 4 3 2 1 Liftoff!`. `1-:` takes one off the count and copies it for `)` to test; at 0 the loop ends, and `;` drops the leftover 0.

`\` leaves a block early when it gets a true flag:

```text
0n! 1( 1n^# " "$ n@5=\ 1)
```

This prints `1 2 3 4 5`: `1)` would go round for ever, but `n@5=\` leaves once n is 5.

[↑ Back to top](#b8script-tutorial)

## 7. Words of your own

The uppercase letters are yours to define. `[` and a capital letter start a **word**, and `]` ends it. After that, the letter runs it:

```text
[S:*] 7S#
```

This prints `49`: S squares a number. A word takes what it needs from the stack and leaves its results there, just like `+`. Define a word before you use it.

```text
[L"/;"$] 12# L 34# L
```

L prints a new line, here after each number. There are four ways to end a line, each with its place:

- `/;` in a string, as in `"one/;two/;"$`: the shortest, where the line ends in text you print anyway.
- `L`, a word that prints `/;`: one character at each place, for a program that ends many lines after numbers.
- `13'10'`: the two codes that `/;` stands for, CR and LF, printed with `'`: for a place or two in a program with no L.
- `/M/J` in a string: the same two codes as escapes. Alone, `/M` goes back to the start of the line, to print over it.

Many programs need the same few words, such as L, so [idioms.md](idioms.md#kits) keeps them as **kits**: blocks of words to paste at the top of a program, each with a standard letter. The game below uses four of them.

[↑ Back to top](#b8script-tutorial)

## 8. Keys

`?` reads the keyboard. Its number says how to wait:

| Code | Does |
| --- | --- |
| `0?` | Waits for a key and leaves its code |
| `20?` | Waits up to about 20 milliseconds and leaves two numbers: the key's code, or 0 if none came, and on top the milliseconds that were left, 0 if none came. `20?;` keeps just the key |

`?` doesn't show the key, so print it if you want it seen:

```text
"Press a key: "$ 0? :' " is code "$ #
```

Press A and it prints `Press a key: A is code 65`.

To read a number, the Console kit's N takes digits until another key, such as Return:

```text
[N0 1(0?:48<{:57>}|\:'48-%10*+1);]
"Pick a number: "$ N "/;Double that is "$ :+#
```

Type 21 and Return, and it prints `Double that is 42`. You don't need to follow how N works yet; [idioms.md](idioms.md#input) takes a reader like it apart.

[↑ Back to top](#b8script-tutorial)

## 9. Random numbers

B8Script has no random numbers of its own, so the Random kit makes them from you. `[3 1r^;]` gives the **idle event** a job: while `0?` waits for a key, it runs over and over, adding 1 to r each time, so the moment you press the key sets r. R then works out a new random number from r each time it is called. R needs M, the Math kit's remainder word.

```text
[M/%;]
0r! [3 1r^;]
[Rr@25173*13849+:r!256/;255&%M]
"Press a key to roll."$ 0?; 6R1+#
```

`6R` leaves 0 to 5, so `6R1+` is a die roll from 1 to 6. The `;` after `0?` drops the key: only the time you took mattered. Every `0?` in the program stirs r again.

The kit's other way to seed is K, a word that waits for a key and counts in r as it waits: `0r! [K0 1(;1r^;1?;:0=)]`, then `K;` in place of `0?;`. It suits a program whose idle event does something else.

[↑ Back to top](#b8script-tutorial)

## 10. A game: guess the number

The computer picks a number from 1 to 99, and you guess it, with hints of higher and lower. Save this as `GUESS.B8S` and run it with `B8S GUESS.B8S`, or paste it into the web player's Edit:

```text
"GUESS: guess the number from 1 to 99.";
"Kits: M (Math), the idle event and R (Random), N and L (Console).";
"M: ( n d -- r ) remainder";
[M/%;]
"[3: the idle event, stirring r while 0? waits for a key";
0r! [3 1r^;]
"R: ( n -- r ) random, 0 to n-1";
[Rr@25173*13849+:r!256/;255&%M]
"N: ( -- n ) read a number";
[N0 1(0?:48<{:57>}|\:'48-%10*+1);]
"L: ( -- ) new line";
[L"/;"$]

"I'm thinking of a number from 1 to 99. Press a key./;"$ 0?;
99R1+s! 0t!
1( "Your guess: "$ N g! L 1t^;
   g@s@<( "Higher./;"$ 0)
   g@s@>( "Lower./;"$ 0)
   g@s@-)
"Got it in /t tries!/;"$
```

Everything in it is something you've met:

- **The top** pastes in the kit words and the idle event, each with a comment that gives its stack effect: what it takes, `--`, and what it leaves.
- **`0?;`** waits for a key while the idle event counts, which seeds the random numbers.
- **New lines** come from `/;` where a line ends in text, and from L after N, where it doesn't.
- **`99R1+s!`** keeps the secret, 1 to 99, in s. t counts the tries.
- **The loop** reads a guess into g, adds 1 to t, and gives a hint. Its last line, `g@s@-)`, goes round again while the guess minus the secret isn't 0: while the guess is wrong.
- **The last line** prints the count with the `/t` escape.

Ideas to make it yours: a range of 1 to 999 (change three numbers), or a limit of seven guesses (end the loop on `|`, "either", and pick the message with an else). One way to do each is under [Exercises](idioms.md#exercises) in idioms.md.

[↑ Back to top](#b8script-tutorial)

## Where next

- [cheatsheet.md](cheatsheet.md): every character on one page.
- [idioms.md](idioms.md): the kits, and short pieces of B8Script for jobs the language has no command for, from stack shuffles to screen drawing. Its [Exercises](idioms.md#exercises) are more practice.
- [style.md](style.md): how to lay out a program so that it reads well.
- [games/](../games/): forty-seven games, each with a commented `.TXT` source that explains it. `/{` clears the screen and `/~` puts the cursor anywhere: the console escapes are in the [spec](b8script.md#the-console).
- [b8script.md](b8script.md): the spec, for exactly what each character does. Its [Events](b8script.md#events) let a program act when it ends, when Ctrl-C is pressed, on an error, or while it waits for a key: `[2 "Bye!"$]` at the top prints Bye! however the program stops.

[↑ Back to top](#b8script-tutorial)
