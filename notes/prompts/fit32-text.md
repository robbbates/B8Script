# Stage: fit to 32 columns, the text programs

Read `notes/prompts/fit32-common.md` first and follow it. Programs: SUPERTRK, MASTER, MERCHANT, HANGMAN (games/),
MANDEL, MON, SIEVE, PI, EVENTS, FORM (programs/), and FORMP in `experiments/objects/`, which prints the same as FORM
and changes with it.

Each row in `experiments/small-screens/README.md` gives the fix: reword or split text lines, SUPERTRK's command line
split and its map checked, MANDEL's picture width to 31, MON 8 bytes a line without the character column (30 wide),
HANGMAN's status line split, EVENTS's pages rewrapped at 32, FORM's key help on two lines.

## Also: BRKOUT28 gets 192 bricks

Robb, 2026-12-16: six rows of 32 instead of three (rows 1 to 6), which makes it more of a challenge and fixes a few
other issues. Keep it within 280 bytes, the paddle and ball rows as they are, and the wall still clearable: update
the `.TXT`'s comments (the brick count, the rows, the "every brick can be reached" paragraph if its numbers change),
the clear-the-wall test (score 192), tweets.md's listing and its text, the README row, and benchmarks.md. Check the
ball's start (row 11) is still clear of the bricks and has room to fall before the first hit. Say what the size is
after.

Model: Sonnet, high.
