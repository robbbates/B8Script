# Fit BREAKOUT to 32 columns

Read `notes/prompts/fit32-common.md` first and follow it; this prompt gives only what differs.

**The program:** `games/BREAKOUT.TXT` (1,190 bytes of `.B8S`).

**Now:** 74 wide, 24 rows: 12 bricks a row, each 4 wide, and a side panel.

**The fit, in place, with a size asked at the start** (as GREED does): `Wall 30 or 60 wide? (3/6)`, asked once,
other keys ignored. The wide wall keeps 12 bricks a row as now; the narrow one has 7 (30 wide with its walls 32).
The panel goes on the top line at both sizes, so one layout serves both; everything that depends on the width works
from one value. The paddle, ball and speeds play the same.

The existing tests pick the wide wall (prepend its key) and keep their moves; add a test that clears the narrow wall.
Add BREAKOUT to `SMALL` in `experiments/small-screens/screen.py`.
