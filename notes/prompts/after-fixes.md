# Stage: bring PR 129 up to date, HURKLE's prompt, TRON retired

Read `CLAUDE.md` first, then `docs/new-program.md` (the tweets' limits, tweets.md, the README rows, the web player).
End with a pull request into `main`. The code must stay something Robb can follow: plain, every trick explained in
its `.TXT`.

## 1. Bring in PR 129's work

PR 129 (branch `claude/hopper-lights-hurkle`) was made against `main` before PR 130 (the game fixes) landed. You
can't push to it, so merge that branch into yours (`git fetch --depth=50 origin claude/hopper-lights-hurkle`) and
resolve it against `main`. Its changes, all decided by Robb:

- **HOPPER**: a frame of `256 / (score + 4)` ms, and new traffic: every lane is `7267` (a full lane with three gaps
  of 3) rotated by v mod 16, v the seed plus 7 a lane. 280 bytes. PR 130 didn't touch HOPPER.
- **Lights Out in a tweet is one game**: LIGHTR14 renamed LIGHTS14 (the random start); the all-on LIGHTS14 and LIGHTK
  deleted with every mention. PR 130 didn't touch these files, but listed LIGHTR14 and LIGHTK in its docs and in
  "no room" for the restart: drop them there too.
- **HURKLE**: see 2. PR 129's HURKLE change is replaced; take `main`'s HURKLE as the base.

Where docs, counts, `test_tweets.py`, `docs/benchmarks.md` or `web/build.py` conflict, keep both sides' changes. The
game counts change again with TRON gone (3).

## 2. HURKLE: guesses at the left edge, keeping the restart

Each guess starts with `10'`, a line feed alone, so on many terminals the cursor stays in its column and each guess
starts further right. Replace that `10'` with `"/;"$` (CR LF). PR 130's restart left HURKLE at 140, and this costs 2
bytes, so shorten the start prompt from `"/;Key"$` to `"/;?"$` (Robb, 2026-12-15). Must come out at 140 or less.
Explain the `/;` in the `.TXT`. Update its test expectations (`\n` becomes `\r\n` after each guess) and its listing
in tweets.md.

## 3. Retire TRON

Robb, 2026-12-15: TRON is retired. Delete `games/tweet140/TRON.TXT` and `.B8S` and every mention: tweets.md (its
section, its table row, the counts, the tricks that name it), the READMEs and their counts, `docs/idioms.md` (where
it is an example, name another program that does the same, or drop the example), `docs/benchmarks.md`, the web
player's keys and menu, `test_tweets.py`. `grep -rn TRON` must find nothing outside git history (DUEL may still
describe itself; reword "DUEL is Tron for two" or the like without the name if it reads oddly). Don't move it to
tweet280.

## Tests

CLAUDE.md, rule 3: `test_tweets.py` (all, since the counts and files moved), `b8strip.py --same` for HOPPER,
LIGHTS14 and HURKLE, then `gamecheck.py` on the Z80 and Windows builds for those three. `stackdepth.py` for the three
into `docs/benchmarks.md`. Rebuild the web player (`web/build.py`) and run `test_web.py`.

## Handoff

CLAUDE.md, rule 6: what each item changed, sizes before and after, what was run. Then a plain line on whether the
pull request is ready to merge; the coordinator closes PR 129 once it is.
Model: Sonnet, high.
