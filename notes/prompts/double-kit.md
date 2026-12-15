# Stage: the Double kit, numbers in two cells

Read `CLAUDE.md` first, then the Kits section of `docs/idioms.md`. End with a pull request into `main`.

## The goal

B8Script's cells are 16 bits, and nothing goes past that but the base-10,000 idiom (IDOL's money, G2048). That idiom
can't multiply or divide across cells. Robb decided on a kit for real two-cell numbers, functional though slow
(2026-12-14). It is not a language change.

A double is two cells on the stack, low then high (high on top), in two's complement. The kit's words:

| Job | Effect |
|---|---|
| Add | `( al ah bl bh -- sl sh )` |
| Subtract | `( al ah bl bh -- dl dh )` |
| Multiply, 16 × 16 → 32 | `( a b -- pl ph )` |
| Divide, 32 ÷ 16 | `( nl nh d -- q r )` |
| Print a double in signed decimal | `( l h -- )` |
| **Scaled multiply**, `a × b ÷ c` through 32 bits | `( a b c -- n )` |

The scaled multiply is the one programs need most: fixed point (B8SCALC's hundredths, MANDEL) overflows in the middle
of `a × b`. Add anything else that falls out cheaply, such as negate, or turning a cell into a double, and say why.

## How

- **The carry of an add:** the low sum wrapped if, unsigned, it is below one of its inputs. That is the `32768+`
  unsigned-compare idiom.
- **The multiply** from byte partial products (`256/;`, `255&`), or by shift and add. Pick the shorter one that
  is correct, and give both sizes.
- **Signed or unsigned:** say which each word is, and make the signed cases correct where the word is signed. The
  print and the scaled multiply must handle negative values.
- **Letters.** Give each word the letter that reads best. Kit
  letters may overlap with another kit's when the two are unlikely to be loaded together: with 26 letters some
  overlap is expected, and a user renames a word if two kits clash (Robb, 2026-12-14). Say which kits it overlaps
  in the kit-letters tables of idioms.md ("Loads with"), and change the line there that says no letter means two
  things, to match.

## Tests

A new script in `B8Script-interpreters/testing/` that runs each word on `ref.py` over a few hundred random and edge
values (0, −1, 32767, −32768, 65535 as a low cell, a carry and a borrow at every edge, divide by 1, the largest
quotient) and checks them against Python's integers. That proves the kit. Docs aside, nothing else changes, so
nothing else needs to run. Give each word's size and a rough speed: dispatches per call, or milliseconds on
`ref.py`'s Z80 timing if there is one.

## Handoff

CLAUDE.md, rule 6, with a short walk-through for Robb of how the carry, the multiply and the divide work.
