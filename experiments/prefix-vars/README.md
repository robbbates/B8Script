# Prefix variables

An experiment (Robb, 2026-12-18): a variable's letter pushes its value, and storing, adding and taking the
address are spelled differently. Two styles were tried:

| Now | A: operator first | B: letter first | Meaning |
|---|---|---|---|
| `x@` | `x` | `x` | push x's value |
| `x!` | `!x` | `x!` | store into x |
| `x^` | `^x` | `x^` | add to x and push the sum |
| `x` | `@x` | `x@` | push x's address |
| `@` `!` `^` | the same | the same | on their own, they work on the address on top of the stack, as now |

In A, `@`, `!` and `^` look at the next character, as `[` and the grave already do. In B the letter does: that is
what the base unchecked builds' `lowq` already does as a speed-up (a letter followed by `@`, `!` or `^` in one
step), so B is `lowq` with two cases swapped, but every build would have to do it, small and checked ones too. In
both, nothing else changes: `[x` still defines a variable, `/x` in a string still prints one, and the hex-load rule
after a grave is the same.

**Status:** an experiment, kept for now (Robb, 2026-12-18). Nothing in the spec or the interpreters has changed.
1.0 stays as it is; adopted, this would be 2.0, starting as a 2.0 beta. Prefixes on word letters (`@X`, `!X`: a
word's cell) were looked at and set aside for now.

## What's here

| File | What it is |
|---|---|
| `refp.py` | `ref.py` with the prefix variables: `RefP` for A, `RefB` for B, subclasses that change only the letters (and in A, `@ ! ^`) |
| `conv.py` | Converts a stripped program to A (or with `-b`, B). In A a bare `@ ! ^` that would run into a variable letter gets a space (`@ x`); in B a variable's value that would run into a bare `@ ! ^` does (`x !`). A string ending in `]` is taken to be code kept as data and is converted too |
| `measure.py` | Converts the tweets (and with `--tinybas`, TINYBAS) to each style, runs each on `ref.py` and on `refp.py` with the same keys, and compares what they print |
| `converted/A/`, `converted/B/` | What `conv.py` made of TINYBAS and the tweets |

## Results

| Program | Now | A | B | Prints the same |
|---|---|---|---|---|
| TINYBAS, bytes | 3,772 | 3,475 (−7.9%) | 3,466 (−8.1%) | yes, both: all 21 sessions of `test_tinybas.py` (A checked as well) |
| TINYBAS, commands run | 6.53 M | 5.27 M (−19.2%) | 5.26 M (−19.4%) | |
| the 10 tweet140 games | 1,384 | 1,342 (−3.0%) | 1,342 (−3.0%) | yes, both, checked and unchecked |
| the 15 tweet280 games | 4,122 | 3,941 (−4.4%) | 3,940 (−4.4%) | yes, both, checked and unchecked |
| all 60 programs, bytes | 86,756 | 81,933 (−5.6%) | 81,816 (−5.7%) | not run |

The two are almost the same. B is a little smaller because it needs fewer spaces: 58 across the corpus (a
variable's value before a bare `@ ! ^`, as in old `p@!`, now `p !`) against A's 225 (a bare `@ ! ^` before a
letter). Against B: `x@` turns from a fetch into the address, the reverse of what it means now and in Forth, and
a plain fetch, the commonest case, tests the next character three times (as `lowq` does now) where A's is direct.

Commands run counts dispatches on `ref.py`, spaces included. On a real CPU the time saved is less, since `!x` does more in one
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
