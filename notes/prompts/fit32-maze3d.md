# Fit MAZE3D to 32 columns

Read `notes/prompts/fit32-common.md` first and follow it; this prompt gives only what differs.

**The program:** `games/MAZE3D.TXT` (2,202 bytes of `.B8S`). Overview: `docs/programs/MAZE3D.md`.

**Now:** 64 wide, 21 rows: a 46-wide 3D view and a side panel.

**The fit, in place:** the 3D view scaled to 30 columns (its depth steps worked out for the narrower view, still
symmetric), and the panel moved under the view. The game plays the same: the same mazes for the same seed and size,
the same keys, the same step counts.

The existing walk-out tests must still walk out with the same keys. If the scaled view can't keep every depth step
readable, say which steps merged and show the views before and after in the handoff.
