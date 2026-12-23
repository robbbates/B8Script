# B8S Lite: the corpus again, from the originals

Opus high. Lite only: it stays outside every B8Script test and check (Lite's README).

PRs 182 and 183 grew Lite to 768 bytes with a line editor, all three `?` forms (timed `n?` with any count, `0?`,
and the line read with a negative count), `~` and `^`. `CORPUS.md`, `corpus.py` and the 23 rewrites in `lite/` still
treat those five as missing and write around them. Robb (2026-12-22): scrap the rewrites and do them again.

## 1. First, a real CP/M

Run `cpmtest.py` on z80pack's cpmsim (`cpmsim.py`), which no session has yet: the editor (`I`, `L`, `D`, `G`, `W`,
Ctrl-C), a written file read back, `n?` and `0?`, a line read, and a few programs. If z80pack's site is blocked, ask
Robb, naming the hosts. Fix what real CP/M shows that `run.py`'s model missed, and fix the model too. A fix to
`lite.asm` must keep it at 768 bytes; if it can't, stop and report.

## 2. corpus.py and CORPUS.md

Lite now lacks: `\`, `_`, `/;`, `/a`-`/z`, `[` and a space, signed `/` (operands below 0), the console escapes,
events and hex load. Reclass: **easy** has only the first six (with their emulations); **hard** has an escape, an
event or a hex load. Drop the old `n?` and `?`-count columns and SeedRef if the originals' own seeds now run as they
are (they should: `32767?` is a timed read). Regenerate CORPUS.md, keep its notes true, and say what moved between
the classes.

## 3. The rewrites, from the originals

Delete `lite/` and write each rewrite again **from its original**, changing only what Lite lacks, so a rewrite reads
as close to the original as it can (a diff against the original should show only the emulations). Every program that
is now easy gets one, not only the old 23; a hard one only where its hard forms have a fair stand-in (as the ANSI
escapes in LIGHTS14, CHOMP and FORM did: say which, and why). `.B8S` from `.TXT` with `b8strip.py`. Each must pass
`corpus.py --run` (Lite and `ref.py`, the same output with the same keys). Lite's own key timing differs from
B8Script's ms (Lite's README), so a program whose output depends on time is compared as the old SeedRef did, or by
its tests' keys alone: say which.

Update Lite's README (What Lite leaves out, the divide word, anything the rewrites taught), `lite/README.md`, and
the web player's Lite menu group if its list changed (`web/build.py`, then check the page loads each one).

## Handoff

CLAUDE.md, rule 6: what real CP/M showed, the new class counts against the old (0/12/51), the programs added and
dropped, any program that needed more than the emulations and why, and a plain line on whether the pull request is
ready to merge.
