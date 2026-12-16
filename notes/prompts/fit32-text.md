# Stage: fit to 32 columns, the text programs

Read `notes/prompts/fit32-common.md` first and follow it. Programs: SUPERTRK, MASTER, MERCHANT, HANGMAN (games/),
MANDEL, MON, SIEVE, PI, EVENTS, FORM (programs/), and FORMP in `experiments/objects/`, which prints the same as FORM
and changes with it.

Each row in `experiments/small-screens/README.md` gives the fix: reword or split text lines, SUPERTRK's command line
split and its map checked, MANDEL's picture width to 31, MON 8 bytes a line without the character column (30 wide),
HANGMAN's status line split, EVENTS's pages rewrapped at 32, FORM's key help on two lines.

Also: PR 132 brought WUMPUS to 32. Correct its row (32, yes, yes, none) and the Counts.

Model: Sonnet, high.
