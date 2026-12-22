# Fit DUNGEON to 32 columns

Read `notes/prompts/fit32-common.md` first and follow it; this prompt gives only what differs.

**The program:** `games/DUNGEON.TXT` (1,914 bytes of `.B8S`).

**Now:** 69 wide, 21 rows: a 69-wide status line; the map itself is exactly 40 wide.

**The fit, in place, with a size asked at the start** (as GREED does): `Map 30 or 40 wide? (3/4)`, asked once, other
keys ignored. The status goes on two lines at both sizes (each within 32), for example
`DUNGEON  Level 1  HP 20/20` and `Gold 0  Potions 0  Sword none  Armor none` shortened to fit. The map generator
works from one width value; the 40-wide map plays as it does now for the same seed. Check that rooms, monsters and
items still fit and the game stays winnable on the 30-wide map (say how you checked).

The existing tests pick the 40-wide map (prepend its key) and keep their moves; update their expected status lines.
Add tests for the small map. Add DUNGEON to `SMALL` in `experiments/small-screens/screen.py`.
