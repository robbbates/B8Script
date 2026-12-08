# Stage: B8SCALC, a spreadsheet whose formulas are B8Script

Repository: `robbbates/B8Script`. Work on a branch, and open a pull request when it's done and tested.

Follow `docs/new-program.md` for everything it covers: what to read, the gotchas, files and names, testing, and wiring the program in. There are two exceptions:

- **The design below is settled,** so don't stop to propose one and wait. Settle the details it leaves open yourself, and list them in the PR.
- **Open the PR yourself** when you're done.

Get it running first. Tuning comes later, so favour clear and correct over small and fast.

## What it is

A spreadsheet for an 80 × 24 ANSI terminal that runs on every interpreter and in the web player. It doesn't use CP/M or files, so it goes in `programs/` as `B8SCALC.TXT` (commented) and `B8SCALC.B8S` (stripped).

**Every cell holds a short piece of B8Script text:**

- A cell starting with `"` is a **label**, shown as text.
- Anything else is a **formula**. A plain number is a formula too: `42` pushes 42.
- Recalculating runs each formula through the eval idiom (`[X{]` in `docs/idioms.md`, so each stored formula ends in `]`), and keeps the one value it leaves as the cell's value.

**Cell references put the row first.** Words `A` to `H` are the columns, each `( row -- value )`, fetching that cell's computed value. So `1A 2A+` is A1 + A2, and `3B 2*` is twice B3. Rows are 1 to 20.

**Letters:**

- `A`–`H` are the columns.
- The sheet's own words and the formula helpers use `I`–`Z`.
- Variables are the sheet's own. Formulas should use only the stack and the helpers.

**Grid:** 8 columns (A–H) × 20 rows.

**Storage:** fixed slots of 32 bytes per cell (formula text, its `]`, and a NUL or length as you choose), plus a value cell and a state byte per cell. That's about 5.6 KB on the heap; no allocation per edit.

**Numbers are 16-bit integers, shown with a decimal format set per column:**

- Each column has 0, 1 or 2 decimal places, as a display format only: in a 2-place column, 1250 shows as `12.50`.
- The range limit is real. In hundredths a cell holds only −327.67 to 327.67. Say so in the help, and default every column to 0 places so whole numbers get the full range.
- Formulas work on the stored integers.
- Provide helper words for fixed point: multiply two hundredths values, and divide one by another, rescaling without overflow on the way (no 32-bit cells, so split the work: see the multiplication and division idioms).
- **Entry convenience:** a cell typed as a plain decimal number (optional leading `-`, digits, at most one `.`) is stored as the integer for that column's places. With 2 places, `12.5` is stored as the text `1250` and `-3` as `300~`. Anything else is stored exactly as typed.
- Document the helpers' letters and stack effects in the on-screen help.

At least these helpers:

- a range sum down one column: from row r1 to row r2 in a given column. Choose how the column is passed, perhaps as a number 0–7, and document it;
- the two fixed-point helpers above;
- min and max, if they fit easily.

**Recalculation:**

- After every edit or load, run passes over all cells in row-major order.
- Repeat until a pass changes no value, up to 10 passes. Then a forward reference just works, and a circular reference that converges settles by itself.
- If it hasn't settled after 10 passes, say so on the status line and mark the cells that still changed.

**Broken formulas:**

- Before running each formula, push guard values. Afterwards, check that exactly one value sits above the guards. If none or more than one, show `ERR` in that cell and restore the stack.
- A formula that pops past the guards, or hits a real error (divide by zero, an undefined word), is unsafe in an unchecked build. A checked build stops with its report.
- Keep the eval of one cell in a single word: a later stage may add an error-handler cell to the spec, and it should drop in there.
- Keep the recalc loop's state in variables, not on the data stack, for the same reason.

**The screen:**

- A header row of column letters; row numbers down the left; 8 columns about 9 characters wide.
- A status line showing the current cell's address, its text and its value.
- An entry line at the bottom.
- Redraw only what changed where that's simple; a full redraw after a recalc is fine to start with.

**The keys** (the web player shows on-screen keys, so every key must be one it can offer):

- **Moving:** `i` `j` `k` `l` move the cursor (as in `docs/idioms.md`), and the arrow keys too if the terminal sends them (Esc `[` A–D).
- **Editing:** Return or `=` edits the current cell, with the old text in the line to change. `n~?` with a cap of about 30 reads the line; Esc or an empty line leaves the cell as it was.
- **`/` opens a command line:**
  - `/F` sets the current column's decimal places;
  - `/C` clears the cell, and `/Z` the whole sheet, after asking;
  - `/S` saves;
  - `/L` loads;
  - `/H` shows help;
  - `/Q` quits.

**Saving and loading go through the terminal only, with no files:**

- **`/S`** clears the screen and prints the sheet as text, then waits for a key so it can be copied:
  - one line per non-empty cell, the address and then the text, as in `B3 1A 2A+`;
  - then one line per column whose format isn't 0, such as `#B 2`;
  - then an end line, `END n`, where n is the total of the bytes printed in the lines before it, as a 16-bit sum, so a dropped character is caught.
- **`/L`** asks for the text to be pasted:
  - It reads lines until `END`, checks the sum, and reports success, or what was wrong and that the sheet may be incomplete.
  - Loading replaces the sheet.
  - Tolerate CR, LF and CR LF line ends, and blank lines.
- **Lost characters.** The interpreters don't buffer input, so characters that arrive while a line is being stored can be lost. Say in the help that the terminal should send a short delay after each line (20–50 ms; Tera Term and minicom have the setting).
  - Try reading the whole paste raw into a buffer with a tight `0?` loop first, then parsing. Measure whether it keeps up at 9600, 38400 and 115200 baud in the Z80 build's cycle counts (about 0.14 ms per character at 7.3728 MHz would be needed for 115200 with no buffer).
  - Keep whichever approach is more robust, and report the numbers.

## Tests

Add to `test_programs.py`, with scripted key sequences on a checked `ref.py` build. Cover:

- entering numbers, labels and formulas;
- a forward reference;
- a converging circular reference, and one that never settles;
- the range sum and the fixed-point helpers;
- a column format;
- a formula left with two values, and one with none (`ERR`);
- editing a cell;
- clearing;
- saving, with the exact printed text;
- loading that text back and getting the same sheet;
- a load with a character dropped (the sum must catch it).

Then run it through `gamecheck.py` on the Z80 and Windows builds at least, and add it to the web player with its keys in `web/build.py`. Run `test_web.py`.

## Wire it in, and report

- A row in `programs/README.md`, giving the formula rules, the helpers and the keys in brief. Full help goes in the program (`/H`) and in the `.TXT` header.
- Any new idioms in `docs/idioms.md`.
- In the PR description:
  - sizes: the `.B8S` length and the heap used;
  - recalc time for a full sheet on the Z80 build, in cycles and seconds at 7.3728 MHz;
  - the paste measurements;
  - the details you settled;
  - anything that fought the language and could be tuned later.
- Say plainly at the end whether Robb should merge it.
