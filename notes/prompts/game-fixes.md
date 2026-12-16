# Stage: fixes from Robb's play-testing

Read `CLAUDE.md` first, then `docs/new-program.md` (it covers the tweets' limits, tweets.md, the README rows and the
web player). End with a pull request into `main`.

Robb played the games and found these (2026-12-15). Each item names its game. The code must be something Robb can
follow: plain, and every trick explained in the `.TXT` (CLAUDE.md). A tweet must stay within its limit (140 or 280
characters of `.B8S`); when a fix needs room, cut the title or other text first.

## The fixes

- **SIMON (tweet140): you can't lose.** Each round starts a new line (`"/;"$`), so the digits you typed last round
  stay on screen, and the line above shows all but the new digit. Show and type on one line, and wipe it before the
  next flash, so nothing of the last round is left.
- **BRKOUT28 (tweet280):**
  - The paddle leaves trails. It is drawn as `  ====  ` once a frame, but every key in the frame moves it 2 first,
    so a held key moves it past the blanks. Draw it so no trail is left however far it moved.
  - About 20% faster: the 250 ms frame becomes 200.
  - The ball hits the bricks in the same pattern every game. Make its bounce depend on where it meets the paddle (or
    another plain rule that varies the path), within the room left.
- **INVADERS (tweet280): add bombs.** Now you only shoot and can't lose. One bomb at a time, dropped from the column
  of a living invader, falling a row a frame or so; a bomb that reaches your ship ends the game. The score can go
  (Robb: "no need for a score"), and so can text. If bytes are left, speed the invaders up as they thin out.
- **TRON (tweet140): make it a game.** Alone, nothing threatens you; DUEL already has the opponent. Try anything that
  keeps it within 140 (blocks placed at random at the start, a wall, speeding up, a score for surviving). If nothing
  worthwhile fits in 140, retire it: delete its files and every mention (tweets.md, READMEs, the web player's menu,
  tests), and say so in the handoff. Don't move it to tweet280.
- **HANGMN28 (tweet280): hide its words** the way WORDY and HANGMAN do (letters shifted, words chained), as many as
  its room allows. `docs/idioms.md` has the trick; `testing/wordy.py` and `testing/hangman.py` show how the strings
  are made.
- **BLACKJCK (tweet280): a short pause** (about a second) after each side plays, so you can see what happened.
- **PIG (tweet140): label the line.** Each line is `/y+/s` then the roll: `0+8 2` means 0 banked, 8 riding on this
  turn, rolled a 2. The bank only grows on `h`, so Robb read the unchanging first number as a bug. Make the two
  numbers plain, as far as its 6 characters of room allow (say `bank 8 +4`), cutting the title if that helps.
- **A key restarts every game it can** (Robb: "every game you can without breaking tweet sized limits"). After a
  game ends, a key starts it again. Many full-size games already ask "Play again?": leave those. For each other game,
  full-size and tweet, add it if it fits; a tweet may cut text to make room, but never goes over its limit. List
  the games that got it, already had it, and couldn't take it.

Leave HOPPER's speed alone: Robb is tuning it himself.

## Tests

Rule 3 of CLAUDE.md for each game you change: `ref.py` and its own scripted tests (`test_games.py`,
`test_tweets.py`), then `gamecheck.py` on the Z80 and Windows builds for those games alone. `b8strip.py --same` for
each `.TXT`. Measure the stacks again (`stackdepth.py NAME`) for each changed game and update `docs/benchmarks.md`.
Rebuild the web player (`web/build.py`) and run `test_web.py` if a game's keys or menu changed. Update tweets.md's
listings and sizes and the README rows.

## Handoff

CLAUDE.md, rule 6: per game, what changed, its size before and after, and how you checked it. Robb will play each
one, so say what to try. Then a plain line on whether the pull request is ready to merge.
Model: Opus, medium.
