# Stage: fit to 32 columns, GREED, QUBIC and NIBBLE

Read `notes/prompts/fit32-common.md` first and follow it. These three need more than moving text (Robb,
2026-12-15). Each keeps working as now on an 80-column screen.

- **GREED:** a choice of screen size, asked at the start (as NIBBLE asks its speed): the current 70 × 20 grid, or one
  that fits 32 columns with its walls (about 30 × 20). Its other text squeezed to the left, all within 32 columns, the
  start question too.
- **QUBIC:** the four layers stacked down the screen from the top left, "Layer n" to the right of each layer, a blank
  line between layers, and each layer 4 columns further right than the one above, for a 3D look (about 23 rows).
  Help at the top right, the move entry to the right of the layers, wherever there is room within 32. If the stagger
  costs much more code than a plain vertical stack (more than the cursor arithmetic in its drawing loop), make the
  plain stack and say why (the coordinator's call, which Robb left to it).
- **NIBBLE:** a choice of 2 columns a cell (as now) or 1, asked at the start with the speed. The text (score, lives
  and so on) goes under the maze in both. The maze is already stored one byte a cell, so the layout can be worked out
  from the cell width rather than written twice: a cell's screen column is its maze column times the width. At width 1
  the dots and walls are single characters. Every line, the start questions too, within 32 columns. Keep it plain
  and fast: NIBBLE is real-time. `docs/programs/` has no NIBBLE overview yet; the program-overviews stage writes it
  later.

Model: Opus, medium.
