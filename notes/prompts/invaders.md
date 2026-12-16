# Stage: INVADERS, a full-size game

Read `CLAUDE.md` and `docs/new-program.md` first and follow them (the `.TXT` and its stripped `.B8S`, the README
row, the web player, the tests, `stackdepth.py` into `docs/benchmarks.md`). End with a pull request into `main`.
Plain code, every trick explained in the `.TXT` ("If you don't understand the code, you don't own it").

Wait for the `tweet-rework` stage to land first: it retires the INVADERS tweet, and this game takes the name
(`games/INVADERS.TXT` and `.B8S`).

## The game (Robb's choices, 2026-12-16)

An Invaders game after the arcade original:

- **Screen:** a choice at the start of a field 32 columns wide (fits a 32 × 24 screen) or 64 wide, held in variables
  (as SNAKE and DUEL do), with the formation, shields and every line of text laid out from the width. Every line at
  32 fits 32 columns, the start questions too, and the game fits 24 rows.
- **Features, all five:** shields that wear away as shots hit them (from either side); a UFO that crosses the top now
  and then for bonus points; three invader kinds in their rows, worth different points; the march speeding up as the
  formation thins; 3 lives, and a new wave after a clear (each wave starting a little lower or faster).
- **Firing:** one shot of yours on screen at a time, as in the arcade, so holding the fire key gains nothing. The
  invaders drop bombs.
- **Speed:** a choice of 1 to 5 at the start, as NIBBLE asks, on steady frames that a key press can't shorten
  (`n?` leaves the key and the time left; wait out the rest of the frame).
- **Keys:** `,` left, `.` right, space fires, as the tweets use; keyboard only. A key restarts after the game ends.
- Hide the cursor while playing and show it again on every ending (`[2`).

## Size and speed

Keep it as small as a clear program allows; it must run well on the Z80 base build at speed 3. Say in the handoff
how long a frame takes on the Z80 (the cycle count `gamecheck.py` or `stackdepth.py` can give, or a timed run).

## Tests

CLAUDE.md, rule 3: INVADERS only. Scripted tests in `test_games.py`: a start at each width, a shot, a hit, a
shield hit, losing a life, a cleared wave, the end and the restart. `b8strip.py --same`, then `gamecheck.py` on the
Z80 and Windows builds for INVADERS alone. `experiments/small-screens/survey.py INVADERS` at both widths: give the
numbers. `web/build.py` (its pad: `,` `.` and space) and `test_web.py`.

## Handoff

CLAUDE.md, rule 6, plus a walk-through for Robb: how the program is laid out (the variables, the words, the frame
loop, how the formation, shields, bombs and UFO are kept and drawn), as `docs/programs/INVADERS.md` if it is over
about 2.5 KB. Paste a screen at each width. Then a plain line on whether the pull request is ready to merge.
Model: Opus, medium.
