# System values and error recovery

December 2026. A brainstorm to come back to. Two parts are decided (Robb, 2026-12-13) and in the spec:

- **Error recovery is the error event, `[0`** (see [Events](../docs/b8script.md#events)): on an error a checked build
  clears both stacks, pushes the place and the code, and runs `[0`'s routine; its `]` ends the program, and a program
  recovers by calling back into itself. `[0` stays set, so it covers the next error too. The break key reaches the
  program through `[1`, on every build. This is R3 below, with the event as the handler's home.
- **The heap limit is in the first heap cell** (see the Heap paragraph of the spec's Memory section): at the start of
  every run the interpreter writes it at the heap top, without moving the top, so `0_@` reads it. This is option F
  below with a single slot, a value; there is no slot count.

- **No table of system values** (Robb, 2026-12-14). The heap limit stays in the first heap cell, kept with `2_@`.
  The only other value is a version-and-flags cell, settled with Versioning in the ROADMAP. The rest of this note is
  the brainstorm that led there.

**Contents**

- [Why the two go together](#why-the-two-go-together)
- [What the system values would be](#what-the-system-values-would-be)
- [How a program finds them](#how-a-program-finds-them)
- [The heap-top table](#the-heap-top-table)
- [Naming the slots](#naming-the-slots)
- [What an error does](#what-an-error-does)
- [Where the handler lives](#where-the-handler-lives)
- [Which errors reach it](#which-errors-reach-it)
- [Packages](#packages)
- [Open decisions](#open-decisions)

## Why the two go together

Recovering from an error needs somewhere to say *where to go* and somewhere to learn *what went wrong*. Those are system values, the same kind as the heap limit and the break-off cell, which today have no portable home: each build lists its own addresses in its appendix in [implementing.md](../docs/implementing.md), and under CP/M the break-off cell even moves when the image changes size. One mechanism can serve both.

A simple recovery behaviour is the goal: restart the program, or clear the stacks and go to a routine the program chose. That's what the rest of this note works toward. The larger ideas (overrides, events on the digits, catch with stack floors) are in [overrides.md](overrides.md).

## What the system values would be

| Value | Read/write | Notes |
|---|---|---|
| Error handler | RW | 0 = report and stop, as today |
| Last error code, and its place | R | What a handler or a restarted program needs |
| Break-off | RW | Exists today, at a different address in every build |
| Program start, heap limit | R | For restarting, and free memory (limit − `0_`) |
| Build flags | R | Checked or not, the CPU, a version |
| Screen rows and columns | R | A program could lay itself out to fit (see `experiments/small-screens/`) |
| Tick counter | R | Where the machine has a timer (the B8SIC's 64 Hz tick); 0 where it doesn't |

## How a program finds them

The same program must find them the same way on every build. A fixed absolute address can't do that: CP/M owns page zero and the top of memory, the 6502's zero page is precious, and the ROM builds' maps differ. So the program has to be told, somehow.

| Option | Example | Gain | Cost |
|---|---|---|---|
| A. An offset from the letter cells | `z2+` | Nothing to build | Arithmetic on a variable's address: ties programs to the letter layout and reads like a mistake. Disliked |
| B. A constant per build (today) | `33403` | Nothing new | Not portable; moves with the CP/M image |
| C. A variable starts holding the address | `z@` | No new syntax | Variables start undefined today; the program must copy it before reusing the letter |
| D. A word starts defined to push it | `Z` | No new syntax; the letter can be redefined after use | Programs with all 26 words also use all 26 variables, so there is nowhere to keep it |
| E. The one unused `_` count | `32768_` | No letters, no syntax; `_` is the memory command and `0_` already asks it a question. −32768 is outside the ±32767 one call may move | A magic number (a kit word can name it); about 6–10 bytes and a compare on every `_` (estimate) |
| F. **A table at the heap top** | `0_` | No letters, no syntax, no new meaning for anything; the interpreter keeps its cells where they are | Must be read before the first allocation. See below |
| G. Cells just before the heap | `0_2-` at start | The cells are permanent | The cells move with the program's length, so the interpreter must reach them through a pointer (bytes and speed); `0_` is only the heap start until the first allocation, so the base must still be saved |

Option F is the strongest so far.

## The heap-top table

At startup, and at every restart, the interpreter writes a table at the heap top, **without moving the top past it**. `0_` gives the table's address. A program copies the slots it wants, then uses the heap as normal; the first allocation overwrites the table.

- **Values and addresses mixed.** Constants are stored as values (read with one `@`). Cells the program writes (the handler, the break-off cell) are stored as their addresses, so each build keeps those cells wherever it already does (read the address with `@`, then `@` or `!` the cell).
- **The rule: read the system values first.** Anything that allocates must come after, including kits that allocate when they load (the Stack kit's `64_2-u!`). One line in the spec and one in the style guide.
- **Cost:** a startup copy. About 11 bytes of code on the Z80 (`LD HL`, `LD DE`, `LD BC`, `LDIR`) plus 2 bytes a slot in the image; more on the 6502 and 6809. Nothing at run time. (Estimates.)
- **Checked builds:** unchanged, as long as each build keeps the writable cells inside the range `!` may write (the letter page up to the heap limit, on the Z80).
- **Builds without it:** slot 0 holds the slot count, and a build with no table must still write 0 there, so a program can tell. Later builds can add slots.
- **A program that wants nothing** pays nothing. Copying one slot out costs one variable.

A first layout:

| Slot | Offset | Holds | Kind |
|---|---|---|---|
| 0 | 0 | Number of slots (0 = no table) | Value |
| 1 | 2 | Last error code (0 on a normal start) | Value |
| 2 | 4 | Last error place | Value |
| 3 | 6 | Error handler cell (0 = report and stop) | Address |
| 4 | 8 | Break-off cell | Address |
| 5 | 10 | Heap limit | Value |
| 6 | 12 | Build flags: checked, CPU | Value |
| 7 | 14 | Screen rows | Value |
| 8 | 16 | Screen columns | Value |

A program that catches errors would start:

```text
0_ 6+@ h!          "h: the handler cell's address";
[ …handler… ]h@!   "store the handler's address in it";
0_ 2+@ ( …a restart after an error: look at the code and place… 0)
```

## Naming the slots

Whatever the base, slot n is base + 2n unless each slot gets its own name.

| Option | Example | Gain | Cost |
|---|---|---|---|
| Offsets in the spec | `0_ 6+@` | Nothing to define | Numbers to look up |
| The most-used slot at offset 0 | | The common case reads cleanly | Helps one slot; slot 0 is better spent on the count |
| Kit words per slot | `[E 0_6+@]` | Readable | Letters (only E, G and Z are free in the kits), and the words only work before the first allocation |

Offsets are read once, at the top of a program, so their cost is small; a comment beside each does the naming.

## What an error does

| Behaviour | Gain | Cost / risk |
|---|---|---|
| R1. Stop with the report (today) | Simple | No recovery |
| R2. **Restart**: clear both stacks, put the heap back at the program's end, keep the variables, rewrite the table with the error's code and place, and run from the top | Very cheap. The program reads the error where it reads everything else at startup, and decides (back to the menu, say) | Variables may be half-updated. Re-running the definitions is harmless |
| R3. **Jump to a handler**: clear both stacks, push the code and place, and go to the handler as a goto | One general mechanism. R2 is the handler set to the program's start | The handler's `]` has nothing to return to, so it must loop or end |
| R4. Call a handler, then carry on after the failing character | Fixes small faults | Dangerous after an underflow |
| R5. Catch: put the stacks back to their depths when the handler was set | A true retry (what B8SCALC wanted) | Needs stack floors recorded: more bytes and rules. See [overrides.md](overrides.md) |

The checked builds already clear both stacks on an error and on the break key, so R2 and R3 are a small step from what they do now: clear, then go somewhere other than the exit.

R2 and the heap-top table fit together: the restart rewrites the table, and the error arrives in the same slots a program reads on any start. On a normal start the error slots are 0.

## Where the handler lives

| Option | Gain | Cost |
|---|---|---|
| A cell, reached through the table, filled from an anonymous block: `[ …]h@!` | No new syntax; anonymous blocks earn their keep | Needs the table (or another base) |
| An event, `[0 …]` | No base needed | `[` + digit parsing; see [overrides.md](overrides.md) |
| A fixed word letter, used if defined | Nothing new | A program that uses that letter for anything else jumps into it on an error |
| None: R2 only | Smallest | The program can only restart |

## Which errors reach it

- **Checked builds:** every error they detect.
- **Every build: the break key**, if wanted. Ctrl-C back to a menu is the one recovery an unchecked build can offer, and the break-off cell already exists.
- **A program raising its own error:** B8Script can't clear the stacks itself. It would need a store with a side effect (the break poll already reads a cell, but only one time in 256) or a command. Left out of a first version.
- **Unchecked builds** detect no errors, by design: no handler makes them safe with code someone else typed.

## Packages

| Package | Contents | Rough cost |
|---|---|---|
| **Restart only** | The heap-top table; R2; error code and place in the table | Smallest: the table copy and a jump to the start |
| **Small** | The heap-top table; R3 with a handler cell (0 = report, as today); restart by setting the handler to the start; the break key into the handler | About 20–30 bytes per build beyond the table (estimate); no new syntax |
| **Events** | `[0` and friends, with overrides | The largest; see [overrides.md](overrides.md) |

## Open decisions

Decided: the heap limit as the first heap cell (F, one value); on an error, R3 through the `[0` event; the break key
through `[1` on every build. Still open:

1. **More system values,** and how a program finds them once the first heap cell holds the heap limit: more cells
   after it (a table), `32768_` (E), or another way.
2. **Slot kinds,** if there are more: values and addresses mixed, or addresses only. Leaning: mixed.
3. **A slot count,** so a program can tell how many there are. The heap-limit cell has none.
4. **Restart (R2)** as well as `[0`.
5. **Which values** would come next (the screen size and tick slots need each build to know them).
