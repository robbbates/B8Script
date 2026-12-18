# Prefix variables

An experiment (Robb, 2026-12-18): variables taken by a prefix rather than by a following `@`, `!` or `^`.

| Now | Prefix | Meaning |
|---|---|---|
| `x@` | `x` | push x's value |
| `x!` | `!x` | store into x |
| `x^` | `^x` | add to x and push the sum |
| `x` | `@x` | push x's address |
| `@` `!` `^` | the same | followed by anything but `a`–`z`, they work on the address on top of the stack, as now |

So `@`, `!` and `^` look at the next character, as `[` and the grave already do. Nothing else changes: `[x`
still defines a variable, `/x` in a string still prints one, and the hex-load rule after a grave is the same.

**Status:** an experiment, kept for now (Robb, 2026-12-18). Nothing in the spec or the interpreters has changed.
Prefixes on word letters (`@X`, `!X`: a word's cell) were looked at and set aside for now.

## What's here

| File | What it is |
|---|---|
| `refp.py` | `ref.py` with the prefix variables: a subclass that changes only the letters and `@ ! ^` |
| `conv.py` | Converts a stripped program: `x@` to `x`, `x!` to `!x`, `x^` to `^x`, a bare `x` to `@x`. A bare `@ ! ^` that would now run into a variable letter gets a space (`@ x`). A string ending in `]` is taken to be code kept as data and is converted too |
| `measure.py` | Converts the tweets (and with `--tinybas`, TINYBAS), runs each on `ref.py` and on `refp.py` with the same keys, and compares what they print |
| `converted/` | What `conv.py` made of TINYBAS and the tweets |

## Results

| Program | Bytes | Prints the same | Commands run |
|---|---|---|---|
| TINYBAS | 3,772 → 3,475 (−7.9%) | yes: all 21 sessions of `test_tinybas.py`, checked as well as unchecked | 6.53 M → 5.27 M (−19.2%) |
| the 10 tweet140 games | 1,384 → 1,342 (−3.0%) | yes, checked and unchecked | |
| the 15 tweet280 games | 4,122 → 3,941 (−4.4%) | yes, checked and unchecked | |
| all 60 programs | 86,756 → 81,955 (−5.5%) | not run | |

Commands run counts dispatches on `ref.py`. On a real CPU the time saved is less, since `!x` does more in one
dispatch than `!` did; it would be measured on the Z80 before anything is adopted.

Why it pays: across the corpus, `x@` is the commonest pair in the language (4,984 times), then `x!` (1,999) and
`x^` (641). Only 9 uses take a variable's address for anything else, and those now cost a byte (`@x`). That is
why LIGHTS14 grows by a byte (it uses `a` as an array base) and NIM, with no variables, is unchanged.

## What it showed

- **Code in strings.** TINYBAS keeps its statement handlers as strings ending in `]` and runs them. Left as
  they were, the converted program stopped with `O` on a checked `ref.py`. `conv.py` converts any string ending
  in `]`; that holds for the corpus (the other such strings are printed text such as `"[*]"`, with nothing to
  convert), but it is a guess, not a rule. A program that builds code in strings needs them converted by hand.
- **A new spacing rule.** A bare `@`, `!` or `^` before a variable letter needs a space. `b8strip.py` would have
  to learn it, or it would strip the space out.
- **Every program changes**, so adopting it means converting and retesting all of them, the spec, the five
  interpreters and the web player.

## Other prefixes considered

A prefix pays when an operator nearly always takes a one-character operand from a small set, so the two become
one command. The variables are the only big case.

| Candidate | Finding |
|---|---|
| `,` `.` (bytes) | Nothing to gain: `x@,` already becomes `x,`, and `,x` would be the same length |
| `$` before a string | `$"text"` is the length of `"text"$`; it saves a dispatch only in printing |
| `0!x`, `1!x`, `^x;` | Common, but they would need new commands, not a prefix |
| `@X` `!X` (a word's cell) | The one real candidate: read or replace a word's address directly. 46 bare `@ ! ^` before a word call in the converted corpus would need a space. Set aside for now |
| words, numbers, `[`, `(` | already one character, or already prefixes |
