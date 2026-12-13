# Overridable commands, and events: `[` + punctuation

December 2026. An idea to stew on, not a decision. Nothing here is in the spec or the interpreters.

**Contents**

- [Where it came from](#where-it-came-from)
- [The four problems](#the-four-problems)
- [Options looked at first](#options-looked-at-first)
- [The idea: `[` + punctuation](#the-idea--punctuation)
- [Overrides](#overrides)
- [Machine code](#machine-code)
- [How it would be built](#how-it-would-be-built)
- [Events on the digits](#events-on-the-digits)
- [The brainstorm, character by character](#the-brainstorm-character-by-character)
- [Open decisions](#open-decisions)
- [Separate: the skip cache covers the heap](#separate-the-skip-cache-covers-the-heap)

## Where it came from

B8SCALC (`experiments/b8scalc/`), a spreadsheet whose formulas are B8Script, worked, but it was fragile:

- A formula that consumes the stack below it, such as `+` on its own or `;`, eats the guard values the sheet puts under each formula. That stops a checked build and may crash an unchecked one.
- Counting what a formula left took a guard-and-count loop of about 37,000 cycles per cell (Z80 base build).
- A divide by zero or an undefined word in a formula stops a checked build, with no way for the program to recover.

That raised the general question of catching errors and resetting the stacks, which led here. A simpler path, restart or a handler with portable system values, is in [system.md](system.md).

## The four problems

1. **Isolation.** Code that's run can consume values that belong to its caller.
2. **Counting results.** There's no cheap way to check how many values some code left.
3. **Runtime errors:** divide by zero, an undefined word, overflow. Only checked builds detect them, and that's by design, so no language feature can make an unchecked build safe with code someone else typed.
4. **Recovery.** Getting back to a known state after a failure, rather than stopping.

## Options looked at first

| Option | What it is | Fixes | Builds | Cost |
|---|---|---|---|---|
| A. Error-handler cell, full reset | A system cell holding an address. On an error, the build clears both stacks, clears the cell, pushes the code and jumps there | 3, 4 | Checked | About 20 bytes; no syntax |
| B. Error-handler cell that also sets a floor | Storing the address also records both stacks' depths. While it's armed, popping below them is a caught underflow, and an error restores those depths rather than clearing everything | 1, 3, 4, and 2 in part | Checked | About 40–60 bytes; a store with a side effect |
| C. A depth value | A way to read the data stack's depth | 2 | Both | Needs a character, or machine code per CPU |
| D. CATCH and THROW | A protected block, using `[` + punctuation | 1–4, nestable | Both (throw), checked (catch) | About 80–150 bytes, a new form |
| E. Check the code before running it | The program works out a formula's stack effect from its characters before storing it, and allows only straight-line code | 1, 2, undefined words | Both | No spec change; a table in the program; formulas can't loop |

For B8SCALC on its own, E is the fix that holds even on unchecked builds. The `[` + punctuation discussion grew out of D.

## The idea: `[` + punctuation

At present `[` followed by anything but a letter or a space is an error (`W`), so every `[` + punctuation is unused. Square brackets mean routines: `[X` gives a routine a name the program calls.

- **`[` + punctuation:** gives a routine to that character, overriding the native command.
- **`[` + digit:** gives a routine to a numbered event that the system calls (see [Events on the digits](#events-on-the-digits)).

## Overrides

**The rules**

1. **`[c body]`**, for an overridable character `c`: from then on, every `c` the dispatcher meets calls `body`, exactly as a word call does. The override takes and leaves what the native command did. If it doesn't, that's unsafe, as with any word that breaks its stack effect.
2. **`[c]`**, with an empty body, restores the native command.
3. **Inside its own body, `c` means the native command,** so `[#` can print a number with `#`. Calling an override turns it off and pushes, as the return address, a two-byte stub in the interpreter: an internal "turn `c` back on" byte (one of the reserved bytes 80h–FFh) followed by `]`. Other overrides stay live inside the body, so `[$` can print through an overridden `'`.
4. **Native routines never call overrides.** Only characters in the program's text do. `#`'s own digits and the `/a` escapes in `$` don't go through an overridden `'`.

   The reason: on the Z80 and 8080 the data stack is the CPU stack, and a native routine has its own bytes pushed there mid-way, so calling back into B8Script from inside one would tangle the two. To redirect all output, override `'`, `#` and `$`. A kit could make that a one-liner.
5. **An error or the break key resets every override,** as it resets the stacks.

**Which characters**

| Can be overridden (23) | Can't, and why |
|---|---|
| `+ - * / & \| ~ < = > : ; % @ ! ^ , . _ # $ ' ?` | `( ) [ ] " \`: the skipper reads them directly, so overriding them would break structure. `{ }`: the override call itself uses the return stack. Digits: a number spans several characters. Letters: they're already the program's. `` ` ``: it reads the characters after it, and machine code has its own form (below) |

**What it opens up.** Features that were weighed as language additions become things a program switches on for itself.

| Override | Use |
|---|---|
| `#` | Print in hex, unsigned or fixed point (`12.50`) |
| `$` | Word wrap, or strings sent to a window (Cards on the B8SIC) or to a buffer |
| `'` | Redirect the console: a printer, a second serial port, a capture buffer for tests |
| `?` | Scripted input: replay a recording, or feed a program from a string |
| `/` | Safe divide, where x/0 = 0: the divide-by-zero handler for free |
| `*` and `/` | Fixed-point arithmetic throughout a program |
| `< = >` | Unsigned compares |
| `@ ! , .` | Banked or virtual memory, arrays with bounds checks, a watch that logs every store |
| `_` | An allocator that keeps track of what was allocated |
| `~` | NOT instead of negate, for bit-heavy code |
| `:` `;` `%` | Tracing, or counting how often they run |

**Readability.** A `#` may no longer mean `#`. The style guide would want overrides defined at the top of a program, each with a comment.

## Machine code

There are two ways in, with no syntax beyond the above:

- **Call it from the body:** `` [# m@`] ``, where `m` holds the address of code the hex loader put there. This works under the rules as they stand. It costs a word call and a fetch, a few hundred cycles each time: fine for `#`, too slow for `+` in a tight loop.
- **Bind the character to machine code:** `` addr [c`] ``. A body that is just `` ` `` means "the routine is the machine code at the address on the stack". The dispatcher jumps straight there, under the existing machine-code contract (the code ends with the return byte the appendix gives). That's native speed. With the hex loader:

```
20_:m! `3E2A...C9 ;   "load the code into 20 heap bytes";
m@[+`]                "+ is now that code";
[+]                   "native + again";
```

The `` ` `` means machine code here just as it does in the loader.

## How it would be built

- **Builds that run from RAM** (CP/M and the generic RAM images) patch the character's dispatch-table entry to point at an override stub. One stub calls the B8Script body; another jumps to bound machine code. Characters that aren't overridden cost nothing.
- **ROM builds** (6502, 6809) can't patch their table. They either copy it to RAM at startup or test a 32-bit mask of overridden characters on the punctuation path, which costs about 20 cycles per punctuation character.
- **RAM:** an override cell per overridable character, 23 × 2 = 46 bytes, plus a record of which are bound to machine code.
- **Code:** an estimated 70–110 bytes on the Z80 small build: the `[` handler's new case, the call stub, the turn-back-on stub, and the machine-code binding.
- **Unaffected:** the skipper and the skip cache, since they read raw characters.

**The skipper and five characters.** `[` reads the character after it before skipping the body, so the interpreter itself is fine with any character after `[`. But a definition such as `[(` or `["` inside text that is being skipped, such as a false block, makes the skipper count the `(` as an opener or start a string at the `"`. Two fixes:

- Never allow `(`, `)`, `[`, `]` or `"` after `[`. None of them is overridable anyway.
- Change the skipper to step over the character after `[`. That's a few bytes per interpreter, changes nothing for existing programs, and makes every `[` + character safe.

## Events on the digits

**Decided for a trial (Robb, 2026-12-13):** `[0` error `( addr code -- )`, code on top; `[1` break, leaving a flag
(0 ends the program, else it carries on); `[2` end, on every ending (normal, Ctrl-C, error); `[3` idle, during `0?`
only; `[4`–`[9` reserved for machine-specific events. The error event replaces the error plan in
[system.md](system.md); system values stay a separate question. The trial builds them in copies
(`notes/prompts/events-trial.md`) before anything goes into the spec. The sketch below is the earlier thinking.

The overrides take the punctuation names, so events need names of their own. The digits are free and can't be overridden: `[0`–`[9` as a numbered event table, like interrupt vectors. A first sketch:

| Event | Called with | When its `]` is reached |
|---|---|---|
| `[0` Error (checked builds) | `( code addr -- )`, where addr is the character that failed | See the decision below |
| `[1` Break key | nothing | Carries on where the program was interrupted. Two quick presses still stop it |
| `[2` Timer, every n ms (n in a system cell) | nothing | Carries on |
| `[3` End of the program | nothing | The program ends |
| `[4` Idle, while `?` waits for a key | nothing | Goes back to waiting |
| `[5`–`[9` | Machine-specific: interrupts, serial receive, the B8SIC's IRQs | |

**What the error event's `]` should do:**

| | Gain | Cost |
|---|---|---|
| End the program (or go back to the editor) | Simple; a custom report | No recovery |
| Carry on after the failing character | Recovery | Dangerous after an underflow |
| Like a catch: stacks restored to their depths when `[0` was defined, carrying on after its `]` | A real try-and-retry, with no new syntax | A loop if the error repeats every time |

**Re-entry:** while an event routine runs, its own event takes the default behaviour. An error inside `[0` gets the normal report.

**Overrides cover some events already:** `[/` with a safe divide handles divide by zero, and `[?` can watch for keys.

## The brainstorm, character by character

The first pass, before the override idea. It treated every character as a named system routine. Kept for the ideas; the ones that became overrides are now in the table above.

| | What it suggests | Ideas |
|---|---|---|
| `!` | Alarm | General error handler; a handler for stores outside the program; a panic routine |
| `"` | Text | Unclosed-string handler; a string-print hook (fights the skipper) |
| `#` | Number | Number-printing hook; an overflow hook |
| `$` | Strings | A hook for every string printed; a hook for unknown `/` escapes |
| `%` | Looks like 0/0 | Divide-by-zero handler |
| `&` | "And then" | An at-exit routine; chaining to the next program |
| `'` | Emit | Character-output hook; a terminal driver |
| `(` `)` | Block | A loop hook at each break-key poll, for background tasks (fights the skipper) |
| `*` | Wildcard | Undefined-word handler, given the letter: late binding, words loaded on demand |
| `+` `-` | More, fewer | Overflow and underflow handlers |
| `,` | Read a byte | A memory-read hook for virtual memory and devices |
| `.` | Full stop | Normal-end routine |
| `/` | Divide; the escape | User-defined string escapes; a divide-by-zero handler |
| `:` | Clock colon | A timer routine |
| `;` | End of statement | An idle routine while waiting for a key |
| `<` `>` | Shell redirection | Input and output hooks |
| `=` | Evaluate | A trace or single-step hook: a debugger in B8Script |
| `?` | Question | "What went wrong?" (the error handler), or the key-input hook |
| `@` | At | A cursor-position routine, so terminals that aren't ANSI (Cards) just work |
| `[` `]` | Nesting, return | A definition hook; a cold-start routine (fights the skipper) |
| `\` | Break | Break-key handler |
| `^` | Up | Heap-limit handler |
| `_` | Floor | Out-of-memory handler; a stack floor for isolation |
| `` ` `` | Machine level | Reserved bytes 80h–FFh as 128 user commands (the biggest risk of creep) |
| `{` `}` | The return stack | Call and return tracing, for profiling |
| `\|` | Pipe | Output piped into the next program's input (the B8SIC's pipes) |
| `~` | Wave, noise | A bell or sound hook; a random source |
| `0`–`9` | Numbers | Interrupt or event vectors (adopted above) |

## Open decisions

1. **Overrides at all?** They add about 70–110 bytes, and a `#` may no longer mean `#`. In return, many of the features weighed as additions (unsigned compares and printing, hex printing, fixed point, safe divide, redirection) become a program's own choice.
2. **The native command inside its own override.** Native inside its own body (the stub, about 30 bytes), or always the override (simplest, but it recurses forever if a body uses its own character). Recommended: native.
3. **Do native routines call overrides?** Never (simple and safe), or output through an overridden `'` (one override redirects everything, but it tangles the stacks on the Z80 and 8080). Recommended: never, plus a kit.
4. **Binding to machine code.** Body calls only, or also `` addr [c`] `` (about 15 bytes more, native speed). Recommended: both.
5. **The skipper.** Ban `( ) [ ] "` after `[`, or step over the character after `[`. Recommended: step over it.
6. **Events on the digits:** which ones, and what the error event's `]` does. Recommended: settle overrides first, keep the digits for events, and give the error event the catch behaviour.
7. **Which builds.** Overrides everywhere; the error event in checked builds only.

## Separate: the skip cache covers the heap

Found by B8SCALC, and a bug whatever happens to the above. The base and fast builds of the Z80, 8080, 6502 and 6809 remember where each skip ended, keyed by the low 6 bits of its start address, and that includes addresses in the heap. Code rewritten in the heap and run again (an edited formula) can be skipped using its old brackets: 27 of 48 edit cases went wrong on the Z80 base build. B8SCALC flushes the cache before each recalc (the flush idiom in `docs/idioms.md`).

The fix: cache only skips that start in the program text, as the Windows build already does. Then the flush idiom and its gotcha can go. That's an interpreter change, so it needs the full test run.
