# The corpus, for B8S Lite

A copy of `games/` and `programs/`. Twelve programs are rewritten to run on B8S Lite, and still on B8Script:
LANDER, NIM357, RPS, KINGDOM, TICTAC, HEXLOAD, SIEVE, MANDEL, MANDEL31, MON, MON30 and PI. Each `.TXT` was
edited by hand and its `.B8S` made from it with `b8strip.py`. The other 51 are the originals, unchanged; each
needs a form Lite has no emulation for.

`../CORPUS.md` says what each program lacks and how the twelve were rewritten; `python3 ../corpus.py --run`
checks the copies.
