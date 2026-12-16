# Stage: fit to 32 columns, the tweets

Read `notes/prompts/fit32-common.md` first and follow it. Programs: SNAKE, DUEL, MAZE, BRKOUT28, NIM357, MASTER28,
BLACKJCK (all tweet280), and INVADERS (already fits; see below).

- SNAKE, DUEL, BRKOUT28: the playfield's width to fit 32 with its walls, if the bytes allow.
- MAZE (Robb): 31 wide and 23 tall, with "Out in n keys" on the line right under the maze, not one line lower.
- BLACKJCK (Robb): the computer's ("Me") hand on the next line. A line with many small cards may wrap: that's fine.
- NIM357, MASTER28: reword or split text within the limit.
- INVADERS (Robb): the keys become `,` and `.` (44 and 46, two digits each, instead of 106 and 108), saving 2 bytes,
  as DUEL and SNAKE use them; the help, tweets.md, the README row and the web pad follow. Then hide the cursor with
  `/`` in the opening `"/{"$`, and show it again at the end. Showing it on a normal end costs 5 (`"/|"$`), on every
  end 8 (`[2"/|"$]`, which covers Ctrl-C too, as the other tweets do); the swap pays only for the hide, so look for
  the 3 or 6 bytes more without losing the bombs or the speed-up. If neither fits, keep the swap and leave the
  cursor showing; say which you got.

Model: Opus, medium.
