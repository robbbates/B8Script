# Fit BATTLE to 32 columns

Read `notes/prompts/fit32-common.md` first and follow it; this prompt gives only what differs.

**The program:** `games/BATTLE.TXT` (2,822 bytes of `.B8S`). Overview: `docs/programs/BATTLE.md`.

**Now:** 79 wide, 23 rows: two 10 × 10 boards side by side, two columns a cell.

**The fit, in place:** cells one column wide, with the column letters `ABCDEFGHIJ` written without gaps, so the two
boards fit side by side in about 28 columns. Messages, prompts and the opening text within 32 columns. The game plays
the same: the same ships, rules, input and computer play.

Keep the keys and the existing scripted tests' moves; update only their expected screens. Update the overview where
it describes the layout.
