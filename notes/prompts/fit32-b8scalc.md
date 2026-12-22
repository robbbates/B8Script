# B8SCALC32: a small copy of B8SCALC for 32 columns

Read `notes/prompts/fit32-common.md` first and follow it; this prompt gives only what differs. Overview of the
original: `docs/programs/B8SCALC.md`. Its tests: `test_b8scalc.py`.

**Why a copy:** B8SCALC is made for 80 × 24 (8 columns of 9 on screen, a 75-wide help page), and B8SCALC.TXT is held
to a byte limit (style.md). So `programs/B8SCALC.TXT` stays untouched and the copy goes in
`programs/small/B8SCALC32.TXT` (`.B8S` from `b8strip.py`), like MANDEL31 and MON30.

**The copy:** the same sheet, formulas, cells, `ERR` handling, save and load format (a sheet saved by one loads in
the other), and keys. On screen, 3 columns of 9 that scroll left and right to follow the cursor, the row numbers at
the left, the entry line and messages within 32 columns, and the help rewrapped to 32 (two pages if it must be).
Checked builds only, as B8SCALC.

Tests: a `test_b8scalc.py` run of the copy (the same sheets, its own expected screens), plus scrolling past column C
and back. Add a menu entry in `programs/small/` in the web player's source if that is how MANDEL31 is listed (the
coordinator rebuilds the page). An overview section in `docs/programs/B8SCALC.md` on what the copy changes.
