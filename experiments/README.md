# Experiments

Proofs of concept and studies: programs that work but aren't ready for general use, and work kept for later. They stay out of the web player and out of the test runs on every build. Each has a folder of its own.

| Program | What it is | Status |
|---|---|---|
| [`b8scalc/`](b8scalc/) `B8SCALC.B8S` | **B8SCALC**, a spreadsheet whose formulas are B8Script: 8 columns by 20 rows on an 80 × 24 ANSI terminal, recalculated until it settles. Cell references put the row first (`1A 2A+`). `/H` shows the help; `B8SCALC.TXT` is the commented source. Tested with `B8Script-interpreters/testing/test_b8scalc.py`. | Too big for B8Script's aims (6,952 bytes stripped), and fragile: a formula that consumes the stack below it (`+` alone, `;`) eats the guard values, which stops a checked build and may crash an unchecked one. Waits on a better way to catch errors or check the stack |
| [`small-screens/`](small-screens/) | **Small screens**, a survey of how every program fits screens narrower than 80 columns (the C64's 40, the 32-column machines): each one's width, what makes it wide, a proposed fix and how hard it is, the C64 problem characters, the layouts drafted so far, and the tools that measure them | A study: nothing is changed yet. Target 32 columns |
