# B8Script

> **In development.** B8Script is heading for a 1.0 release and still changing: the language, the interpreters and
> the programs may all change without notice until then. Try it, enjoy it, but don't count on today's version staying
> the same.

A postfix stack language for 64 KB 8-bit computers, by Robb Bates. Every instruction is one ASCII character, and the source text runs in place, with no compile step.

```
"Hello, world!/M/J"$    "Prints Hello World";
[F :1>( :1-F* 0)] 7F#   "Recursive factorial function";
```

```
0-9          literals
:;%{}        stack
+-*/~&|      math and logic
<=>          comparison
A-Z[]()\     flow control
a-z!@^,._    storage
"$'#?        console
`            machine code
```

That's the entire language.

## ▶ Try it now: [play B8Script in your browser](https://robbbates.github.io/B8Script/web/b8script.html)

**[robbbates.github.io/B8Script/web/b8script.html](https://robbbates.github.io/B8Script/web/b8script.html)**: nothing to install, on a computer or a phone. Pick any of over 50 games from the menu (Chess, Star Trek, Tetris, a Pac-Man-style maze chase, Idol, a space trading game, and twenty-six that each fit in a tweet), press **Source** to see how it's written, or type your own B8Script and run it. **Or load Tiny BASIC, a BASIC interpreter written in B8Script, and program in one language running inside another.**

## Where things are

| Path | What it is |
|---|---|
| [`docs/tutorial.md`](docs/tutorial.md) | A short tutorial for someone new to B8Script, from the stack to a small game |
| [`docs/cheatsheet.md`](docs/cheatsheet.md) | One printable page: every character, the string escapes, the error letters and ten common idioms |
| [`docs/b8script.md`](docs/b8script.md) | The spec: what every implementation must do, the traps, and how B8Script compares with its family |
| [`docs/idioms.md`](docs/idioms.md) | Idioms, tips and ready-to-paste kits of words with standard letters, grouped by job, each idiom with the game it came from |
| [`docs/style.md`](docs/style.md) | A style guide for readable B8Script: comments, stack effects, naming, indentation and control flow (a draft) |
| [`docs/implementing.md`](docs/implementing.md) | For interpreter writers: the fixed requirements, techniques, speed tiers, environments and an appendix per CPU |
| [`docs/benchmarks.md`](docs/benchmarks.md) | How fast and how big each tier of the interpreters is, and how it was measured |
| [`docs/new-program.md`](docs/new-program.md) | Writing a new game or program: what to read, the usual mistakes, where the files go, testing, and what else to update. It doubles as a prompt for an AI coding session |
| [`B8Script-interpreters/`](B8Script-interpreters/) | Interpreters for the Z80, 8080, 6502 and 6809 (generic ROM images and CP/M .COM files) and for the Windows command shell (32-bit .EXE files), checked and unchecked, with and without a line editor, in three tiers for every CPU: small, base and fast (about twice as fast as small). Its README covers sizes, speed and building |
| [`web/`](web/) | The web player: [`b8script.html`](web/b8script.html) runs B8Script and every game and program in a browser, on a computer or a phone. [Play it online](https://robbbates.github.io/B8Script/web/b8script.html), or download the one file and open it |
| [`games/`](games/) | Fifty games, from Star Trek and Klondike to twenty-six that each fit in a tweet. Its README says how to run and play each one, and has two short games to read |
| [`programs/`](programs/) | Programs that aren't games: Tiny BASIC, a memory monitor, the BYTE sieve benchmark, the digits of pi and the Mandelbrot set, and for CP/M a file viewer and a line editor. Its README also has short example programs |
| [`experiments/`](experiments/) | Proofs of concept that work but aren't ready for general use, such as B8SCALC, a spreadsheet whose formulas are B8Script, and a survey of how the programs fit small screens |
| [`B8Script-interpreters/testing/`](B8Script-interpreters/testing/) | The reference interpreter, the test suite and emulator harnesses, which also run the games |
| [`docs/tweets.md`](docs/tweets.md) | Twenty-six tiny games, each in a tweet: thirteen in 140 characters and thirteen in 280, with how each one fits |
| [`editors/vscode-b8script/`](editors/vscode-b8script/) | Syntax highlighting for Visual Studio Code: words, variables, numbers, strings and their escapes, comments, and the command groups each in their own color |

## Licence

B8Script is copyright 2026 Robb Bates ([@robbbates](https://github.com/robbbates)), under the [PolyForm Noncommercial License 1.0.0](LICENSE.md).

- **Free for any non-commercial use:** run it, study it, change it, port it to your own machine, and share it, changed or not.
- **The licence and the credit go with every copy,** including the `Required Notice:` line at the top of [`LICENSE.md`](LICENSE.md). Don't present the work, or your changes to it, as anyone else's.
- **Commercial use needs permission first:** putting it in a product, selling it, or anything else that makes money from it. [Open an issue](https://github.com/robbbates/B8Script/issues) to ask.

> There once was a game small and sweet
> That Mr. Bates crammed in a tweet
> With all the fluff stripped
> It ran on B8Script
> A CP/M programming feat!
