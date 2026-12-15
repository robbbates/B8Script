# Stage: `n?` leaves the time that was left

Read `CLAUDE.md` first. This is a language change, approved by Robb (2026-12-15), then an interpreter change, then
updates to every program that uses a timed wait. End with one pull request into `main`.

Start once PR 113 (REVERSI) is merged, and scan `main` as it is then.

## The problem

`n?` (n > 0) is B8Script's only clock, and a key ends it early. So a game timed by `n?` runs faster while keys
are pressed: hammering the space bar in INVADERS makes the invaders march faster. No idiom can fix this from inside
a program. Every way to wait reads keys, and every key ends the wait.

## The change (decided)

- **`n?` (n > 0) leaves `( key rest )`.** It still returns as soon as a key comes. `key` is the key, or 0 if none
  came. `rest` is about how many milliseconds of the n were left, 0 if the time ran out. It is as approximate as
  the wait itself, but it never goes above n and is 0 when no key came.
- **`0?` and `n~?` don't change:** each leaves one value. Say so plainly in the spec, and say why (`0?` has no
  time to give back), next to `/`, which also leaves two.
- **Redirected input:** `n?` returns at once with the next byte, or with 0 at the end, as now, and **rest is
  always 0**. That way a loop that waits out the rest of a frame can never spin on redirected input.
- **Ctrl-C, the events and checked builds** behave exactly as now. `[3` still runs only during `0?`.

Two idioms come with it. Both go in `docs/idioms.md` and replace "A frame a key can't shorten" and the advice in
"Time with the wait":

- **A steady frame:** wait n ms in all, handling every key the moment it comes, then carry on. This is the shape;
  write it correctly and test it, keeping the key where the handler needs it:
  `20 1( ? % :( ...handle the key... 0) ; : ) ;`
  It must never call `0?`: the loop goes round only while rest is above 0.
- **A seed from the player's timing:** `32767?%;` keeps the time that was left when a key came. Compare it with the
  counting loop `0 1(1+1?0=)` it replaces, which is 3 characters longer.
  If no key comes within about 32 seconds, rest is 0 and the game starts anyway with seed 0. That does no harm,
  and a game built for it can treat it as an attract mode that plays itself. Don't put this wait in a loop
  (`32767?` again and again would only stall). Judge each program: where a game needs the player's key to begin,
  keep a `0?` for that and take the seed from a shorter timed wait before it, or from the counting loop (Robb,
  2026-12-15).

Update the spec's `?` entry, "A key ends a wait early", "Ends redirected input with 0", the cheat sheet, the
tutorial, and anything else that shows `n?`'s effect.

## The interpreters

Every build: Z80, 8080, 6502, 6809, Windows, the C interpreter, `ref.py` and the web player. That includes the
editor builds and the checked and unchecked builds. The countdown each wait already keeps is the rest, so this
should be a few bytes. Keep `,` and the other code `?` shares its ending with working.

**Sizes:** every checked small and base runner must stay within 2,048 bytes. The 6502 base checked builds have only
a few bytes spare (2,044 the tightest). If they need room, the free saving PR 105 left is to move `HEAP`, `PEND`,
`KEYBUF` and `CDOWN` into zero page (about 18 bytes, no speed cost). That changes addresses the docs list, so
update them. Don't take any saving that costs speed without asking Robb. Report every build's size before and
after.

## The corpus

There are about 31 timed waits (Robb's scan, 2026-12-15). Scan again, since REVERSI may add some. Every one must
do what it did, or better:

- **Seed loops** (`0 1(1+1?0=)` and its variants, about 12): use `32767?%;` where it does the same job, and keep
  any reduction the loop had (HURKLE's `100/%;`).
- **Frames** (about 11): every real-time game should get **steady frames** with the idiom. For full-size games
  (BREAKOUT, TETRIS, NIBBLE) that's just code. NIBBLE's four split waits become one steady frame.
- **Pauses** (NIBBLE, SIMON, B8SCALC): drop the rest, or use it.
- **REFLEX** can say "early" as before. Using rest to time the reaction more exactly is welcome if it fits.
- **The tweets must stay within 140 or 280.** Find the room with the seed savings, and with these, which Robb
  pointed out:
  - DUEL's help text is long;
  - INVADERS's title and keys line could be shorter;
  - SNAKE repeats its score code, which could be a word.

  Shorten text before cutting play. If a tweet still can't take a steady frame, say which, with the characters it
  is short, and give it the plain `;` for now.
- **INVADERS:** Robb found it far too fast. With steady frames, give it a frame of about 9 ms a remaining invader
  (`s@9*`) or whatever plays well. Robb picks the final number after he plays it, so say in the PR where it is.
- **BRKOUT28's** 250 ms frame and **HOPPER's** computed one: keep their pace, and steady them.

Each changed program: `.TXT` first, `.B8S` from it with `b8strip.py`. Its write-up in `docs/tweets.md` must match
the file exactly, with its size. Run `stackdepth.py` for any whose depth changes.

## Tests

This changes the interpreters, so CLAUDE.md, rule 3: the full run in `B8Script-interpreters/testing/README.md`,
every CPU, every game, and the layout and branch checks. Add tests for:

- rest with no key (0);
- rest with a key early (above 0, at most n);
- `0?` and `n~?` unchanged;
- redirected input (rest 0, including at the end);
- the steady-frame idiom: a burst of keys doesn't shorten the frame. Count the frames over a fixed time in
  `ref.py`'s timed input.

## Handoff

CLAUDE.md, rule 6:

- every interpreter's size before and after;
- the corpus sites, each with what it became;
- any tweet that couldn't take a steady frame;
- where INVADERS's speed number is;
- **a list of the real-time games for Robb to replay**, since every one now feels different. Don't guess about
  feel: he plays them.
