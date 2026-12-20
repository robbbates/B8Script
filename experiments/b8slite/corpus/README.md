# The corpus, for B8S Lite

A copy of `games/` and `programs/`. Four programs are rewritten to run on B8S Lite, and still on B8Script:
LANDER, NIM357, HEXLOAD and SIEVE. Each `.TXT` was edited by hand and its `.B8S` made from it with
`b8strip.py`. The other 59 are the originals, unchanged, for rewrites still to come.

`../CORPUS.md` says what each program lacks and how the four were rewritten; `python3 ../corpus.py --run` checks
the copies.
