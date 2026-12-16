# Stage: fit to 32 columns, the board games

Read `notes/prompts/fit32-common.md` first and follow it. Programs: KLONDIKE, FIFTEEN, G2048, MINES, LIGHTS,
REVERSI, CHESS (all in games/).

- KLONDIKE, FIFTEEN, G2048: the layouts drafted in the survey README ("Layouts drafted"). They are drafts; improve
  them where it helps and say what you changed.
- MINES (Robb): a 15 × 16 field (15 columns, 16 rows), with the box and the spaces between cells kept, but no space
  between each side wall and the outermost cells: 31 wide. The header on two lines. The mine count may need to drop
  in proportion; say what you chose.
- LIGHTS: the board recentred (it is 23), the help split, the opening text rewrapped.
- REVERSI and CHESS (Robb): remove the extra gap after the row numbers on the left; the help and messages go under
  the board.
- **CHESS.TXT must not grow.** `ref.py` leaves it only about 660 bytes for move lists, and depth 5 needs 562. Show
  the `.TXT` and `.B8S` sizes before and after. If the layout costs bytes, find them in CHESS's text; never in the
  search. Run `test_chess.py` as well as its scripted tests. `docs/programs/CHESS.md` and `REVERSI.md` describe the
  screens: update them.

Model: Opus, medium.
