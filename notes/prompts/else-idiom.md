# Stage: the old if/else idiom to `)(`

Read `CLAUDE.md`. Programs written before the else (`)(`) still test a flag twice to make an if/else. Replace those
with `)(` (Robb, 2026-12-16, after 1.0). No language change: `)(` is in the 1.0 spec (*Else* under Control flow in
`docs/b8script.md`) and `docs/idioms.md` (Control flow, and "The way before `)(`").

## The old forms and the new

| Old form | Code | New |
|---|---|---|
| Flag copied on the data stack | `:( then 0)0=( else 0)` | `( then 0)( else 0)` |
| Flag parked on the return stack | `:{( then 0)}0=( else 0)` | `( then 0)( else 0)` |

The ROADMAP names nine games: LIGHTS, HANGMAN, SUPERTRK, G2048, KLONDIKE, BATTLE, QUBIC, REVERSI and IDOL. Look
through every other `.TXT` in `games/` and `programs/` (the tweets and `programs/cpm/` too) and convert any you find
there as well. `lite/` and `experiments/` are left alone.

## Where the two forms are not the same

Convert a site only when it runs exactly as before. Check each one:

- **`\` in the then-part.** In the old forms `\` leaves the then-part and the second test still skips the else. With
  `)(`, `\` hands over to the else (Traps, in the spec). A then-part that can leave with `\` is converted only if
  the else running after it is right, or rewritten so it is; otherwise leave the site and list it.
- **The flag's value.** `0=` tests for exactly 0. A flag that can be any nonzero value works the same in both forms,
  but say so if a site relied on the copy for something else (used after the else, say).
- **The stack.** The copied form needs the then-part to leave the stack as it found it, so the copy is on top at
  `0=(`. Make sure nothing below depended on that copy.
- **Not every `:(` or `)0=(` is this idiom.** A `)0=(` whose flag comes from something other than the same copied
  test is not one; leave it.

## The code

Plain and readable, as `CLAUDE.md` asks. Update the comments in each `.TXT` that describe the old form. Then make each
`.B8S` with `b8strip.py` and rebuild every generated file that holds these programs (`CLAUDE.md`, rule 2: the web
player with `web/build.py`). Tweets stay within their limits (they can only shrink).

Update the docs that give these programs' sizes or quote their code: the README rows, `docs/tweets.md` for a tweet,
the overviews in `docs/programs/`, and `docs/style.md`'s byte limits if a held file changes. In `docs/idioms.md`,
"The way before `)(`" stays as a description of the old forms, but no longer says programs use them, and the Else row
of the idioms table names programs that use `)(`.

## Tests

Test what the change reaches (`CLAUDE.md`, rule 3): for each program changed, its own scripted tests on `ref.py`
(`test_games.py`, `test_tweets.py`, `test_programs.py` or `test_cpm.py`), then `gamecheck.py` on the Z80 and Windows
builds for those programs alone. No interpreter changes, so no full run. Stack depths need measuring again only for a
program whose peak could change (a parked-flag site removed lowers the return stack): update `docs/benchmarks.md` if
one does.

## The pull request

List every site converted (program, word, old and new), every site left and why, the bytes saved per program, what
was run and its results.
