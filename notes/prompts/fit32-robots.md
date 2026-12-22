# Fit ROBOTS to 32 columns

Read `notes/prompts/fit32-common.md` first and follow it; this prompt gives only what differs.

**The program:** `games/ROBOTS.TXT` (1,464 bytes of `.B8S`). ROBOTS is one of the eight benchmark runs
(`docs/benchmarks.md`), so keep the benchmark's key script working.

**Now:** 79 wide, 24 rows: a 60 × 20 arena and a side panel.

**The fit, in place, with a size asked at the start** (as GREED does): `Arena 30 or 60 wide? (3/6)`, asked once,
other keys ignored. The 60-wide arena plays as it does now. The 30 × 20 arena with its walls is 32 wide. The panel
goes on the bottom lines at both sizes, so one layout serves both. Everything that depends on the width works from one
value. Scale the robot count for the small arena so it plays about as hard (say how you chose it).

The existing tests and the benchmark's script pick the large arena (prepend its key), so they keep playing the same
game; add tests for the small one. The survey's key scripts pick the small size first (`SMALL` in
`experiments/small-screens/screen.py`: add ROBOTS there).
