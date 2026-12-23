# B8Script

> **B8Script 1.0.** The language is frozen at 1.0. A 1.x only adds, so a program written for 1.0 runs on every 1.x;
> a change that would break a program waits for 2.0. The spec's [Versions](docs/b8script.md#versions) section says
> exactly what may change.

A postfix stack language for 64 KB 8-bit computers, by Robb Bates. Every instruction is one ASCII character, and the source text runs in place, with no compile step.

```
"Hello, world!/;"$      "Prints Hello World";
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

**[robbbates.github.io/B8Script/web/b8script.html](https://robbbates.github.io/B8Script/web/b8script.html)**: nothing to install, on a computer or a phone. Pick any of fifty games from the menu (Chess, Star Trek, Tetris, a Pac-Man-style maze chase, Idol, a space trading game, and twenty-five that each fit in a tweet), press **Source** to see how it's written, or type your own B8Script and run it. **Or load Tiny BASIC, a BASIC interpreter written in B8Script, and program in one language running inside another.**

**B8S Lite (experimental): a 768-byte interpreter for a subset of B8Script, with a line editor, Z80 CP/M.** Every Lite program also runs
unchanged on B8Script, and 61 of the games and programs have Lite versions, which the web player runs in its Lite mode. See
[the interpreter](B8Script-interpreters/z80/lite/README.md) and [its programs](lite/).

## What B8Script is, and why it exists

**B8Script is a hobby project and a playground.** It was inspired by VTL, the Very Tiny Language: a language for
machines with 2 or 4 KB of RAM, whose interpreter is so small that most of the memory is left for the program.

It grew from there, and its author let it: games, a Tiny BASIC written in it, events, interpreters for five CPUs, a
web player. Most of all it has been a place to explore how a handful of simple parts combine into something far more
capable than any of them, and it keeps surprising its author that way.

**What it's good for:** tiny vintage and homebrew computers, small microcontrollers and single-board computers, and
the puzzle-like pleasure of writing very compact code.

**What it isn't:** a language for production work. Be honest with yourself about what it costs:

- **It's hard to read.** One character per instruction is dense. The commented `.TXT` version of every program and
  the pretty-printer help, but only so far.
- **Programs stay small.** 26 words and 26 variables are a real ceiling.
- **Common needs are idioms you paste in** (hex, arrays, XOR and others), because every feature added to the
  interpreter costs bytes on the smallest machines.
- **Practical alternatives exist.** For real work on an 8-bit machine, BASIC is easier and Forth is far more capable.
  Its closest relatives, such as MINT, offer more conveniences per byte. Appendix F of the spec compares them fairly.

If you enjoy it, or find a use for it on some small machine, that's the best outcome it could have.

**Tested in emulators; real hardware wanted.** Every interpreter is tested in an emulator against a reference
interpreter, but not all of them have been run on an actual machine yet. If you run B8Script on real hardware, a
homebrew computer or a vintage one, whether it works or not, feedback is very welcome: please say how it went in an
issue or a discussion here.

## Where things are

| Path | What it is |
|---|---|
| [`docs/tutorial.md`](docs/tutorial.md) | A short tutorial for someone new to B8Script, from the stack to a small game |
| [`docs/cheatsheet.md`](docs/cheatsheet.md) | One printable page: every character, the string escapes, the error letters and ten common idioms |
| [`docs/b8script.md`](docs/b8script.md) | The spec: what every implementation must do, the traps, and how B8Script compares with its family |
| [`docs/idioms.md`](docs/idioms.md) | Idioms, tips and ready-to-paste kits of words with standard letters, grouped by job, each idiom with the game it came from |
| [`docs/style.md`](docs/style.md) | A style guide for readable B8Script: comments, stack effects, naming, indentation and control flow |
| [`docs/implementing.md`](docs/implementing.md) | How to write an interpreter: what it needs, how a program flows, the skipper, what each command must do, the tricks for size and speed, environments, an appendix per CPU and one for C |
| [`docs/benchmarks.md`](docs/benchmarks.md) | How fast and how big each tier of the interpreters is, and how it was measured |
| [`docs/new-program.md`](docs/new-program.md) | Writing a new game or program: what to read, the usual mistakes, where the files go, testing, and what else to update. It doubles as a prompt for an AI coding session |
| [`B8Script-interpreters/`](B8Script-interpreters/) | Interpreters for the Z80, 8080, 6502 and 6809 (generic ROM images and CP/M .COM files) and for the Windows command shell (32-bit .EXE files), checked and unchecked, with and without a line editor, in three tiers for every CPU: small, base and fast (about twice as fast as small). In `c/`, a portable interpreter in C for Linux, macOS and Windows terminals and microcontrollers such as the Raspberry Pi Pico. Its README covers sizes, speed and building |
| [`B8Script-interpreters/z80/lite/`](B8Script-interpreters/z80/lite/) | **B8S Lite (experimental)**: a 768-byte Z80 CP/M interpreter for a subset of B8Script, with a line editor, whose programs all run on B8Script too. Its README lists what it leaves out and how to write each instead |
| [`web/`](web/) | The web player: [`b8script.html`](web/b8script.html) runs B8Script and every game and program in a browser, on a computer or a phone, and B8S Lite in a mode of its own. [Play it online](https://robbbates.github.io/B8Script/web/b8script.html), or download the one file and open it |
| [`games/`](games/) | Fifty games, from Star Trek and Klondike to twenty-five that each fit in a tweet. Its README says how to run and play each one, and has two short games to read |
| [`programs/`](programs/) | Programs that aren't games: Tiny BASIC, B8SCALC (a spreadsheet whose formulas are B8Script), a memory monitor, the BYTE sieve benchmark, the digits of pi and the Mandelbrot set, copies of the monitor and the Mandelbrot set for a 32-column screen, and for CP/M a file viewer and a line editor. Its README also has short example programs |
| [`lite/`](lite/) | Lite versions of 61 games and programs, for B8S Lite, at the same paths as their originals, with a line each on what changed |
| [`experiments/`](experiments/) | Proofs of concept and studies that aren't ready for general use, such as a survey of how the programs fit small screens |
| [`B8Script-interpreters/testing/`](B8Script-interpreters/testing/) | The reference interpreter, the test suite and emulator harnesses, which also run the games |
| [`docs/programs/`](docs/programs/) | How the bigger programs work, from above: the idea, how the parts fit, the tricks |
| [`docs/tweets.md`](docs/tweets.md) | Twenty-five tiny games, each in a tweet: ten in 140 characters and fifteen in 280, with how each one fits |
| [`editors/vscode-b8script/`](editors/vscode-b8script/) | Syntax highlighting for Visual Studio Code: words, variables, numbers, strings and their escapes, comments, and the command groups each in their own color |

## Licence

B8Script is copyright 2026 Robb Bates ([@robbbates](https://github.com/robbbates)), under the [PolyForm Noncommercial License 1.0.0](LICENSE.md).

- **Free for any non-commercial use:** run it, study it, change it, port it to your own machine, and share it, changed or not.
- **The licence and the credit go with every copy,** including the `Required Notice:` line at the top of [`LICENSE.md`](LICENSE.md). Don't present the work, or your changes to it, as anyone else's.
- **Commercial use needs permission first:** putting it in a product, selling it, or anything else that makes money from it. [Open an issue](https://github.com/robbbates/B8Script/issues) to ask.

## AI content disclaimer

I invented B8Script from scratch, knowing nothing of the other languages in its family ([the spec compares them](docs/b8script.md#appendix-f-the-family)). VTL was a vague inspiration, and the one thing I took from it was a single character for each command. I wrote the first interpreter, for the Z80 under CP/M, by hand. The current interpreters were created or refined with the help of AI, as was much of the rest of this repository.

The AI tools were used for drafting code, generating test cases, writing documentation, and exploring design ideas. I see this as part of a long tradition. Scientific calculators replaced slide rules, assemblers replaced hand-coded opcodes, optimizers tightened loops, logic minimizers fitted GAL equations, and simulators replaced breadboarding every idea. Each of those tools let builders spend less time on the mechanical parts and more time on the interesting ones. AI is the latest tool of that kind.

What hasn't changed is responsibility. The language, its concept, the architecture, the design decisions and the direction of the project are entirely mine. My instructions to the AI were specific: I must understand all the code, so it is written plainly, and every trick it uses is explained, so that I, or anyone else, can wrap their head around it. If you don't understand the code, you don't own it. Everything here has been reviewed, tested, and run. If something is wrong, that's on me, not the tool.

I know some people prefer to build without AI, and I respect that. For me, it shortens the distance between an idea and a working machine, which leaves more time for exploring, and exploring is the part I enjoy.

— Robb Bates

> There once was a game small and sweet
> That Mr. Bates crammed in a tweet
> With all the fluff stripped
> It ran on B8Script
> A CP/M programming feat!
