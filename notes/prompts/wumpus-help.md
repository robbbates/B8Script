# Stage: WUMPUS's instructions fit the screen, and 32 columns

Read `CLAUDE.md` first, then `docs/new-program.md`. End with a pull request into `main`. The code must stay
something Robb can follow: plain, every trick explained in the `.TXT`.

## The problem

Robb, 2026-12-15: the help scrolls off the screen. Answering y to "Instructions?" prints word `I`: 20 lines of text
after the title's lines, and the game's first room report follows at once, so on a 24-line screen the top of the
instructions is gone before it can be read.

## The fix

Show the instructions in pages that each fit a 24-line screen with room for a prompt. Fit the whole game to 32
columns while you are in it (Robb, 2026-12-15: the easy programs fit 32 before 1.0): wrap the instructions and every
other line at 32, so a page has fewer words; three pages is fine. After
each page, wait for a key ("Press a key" or the like), then clear the screen (`/{`) before the next page and before
the game starts, so the first room report starts on a clean screen. Two pages is likely enough. Keep the text's
content; reflow or trim wording only where a page needs it. If the key waits can share one small word, good.

## Tests

CLAUDE.md, rule 3: WUMPUS only: `ref.py` and its scripted tests (`test_games.py WUMPUS`; update any that answer y to
the instructions, which now need a key per page), `b8strip.py --same`, then `gamecheck.py` on the Z80 and Windows
builds for WUMPUS alone. `stackdepth.py WUMPUS` into `docs/benchmarks.md` if it changes. Rebuild the web player
(`web/build.py`) and run `test_web.py` only if WUMPUS's keys or menu changed.

## Handoff

CLAUDE.md, rule 6: what changed, the size before and after (2,459 bytes), how the pages look (paste them), what was
run. Then a plain line on whether the pull request is ready to merge.
Model: Sonnet, high.
