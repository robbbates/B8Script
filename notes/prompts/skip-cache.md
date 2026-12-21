# Stage: the skip cache's shape, in the spec

Read `CLAUDE.md`, the spec's *How skipping works* (`docs/b8script.md`, "A skip may be remembered") and
`docs/implementing.md`'s *The skip cache*. Robb (2026-12-21) approved a spec change: **the skip cache's shape becomes
part of the spec, so a program can forget every remembered skip in a portable way.**

## Why

B8SCALC edits its formulas, which live on the heap and are run again. Before each recalculation its word `q` runs 64
empty `0()` skips, 3 bytes apart, so that every cache entry is replaced and no edited formula is skipped by its old
brackets. That works only because every assembly build's cache has 64 entries picked by the low 6 bits of the skip's
start. The spec doesn't promise that, and the C interpreter's cache is different (256 entries, picked by the start's
two bytes XORed together; it keeps only skips that start in the program text). "We need code to be portable"
(Robb).

## The rule (put it in the spec in plain words; this is the meaning, not the wording)

An implementation may remember where skips ended. If it does:

- it has at most 64 entries, one for each value of the low 6 bits of a skip's start (the address just after the
  opener), and a hit needs the whole start to match;
- **every** skip, from anywhere in memory (program text, heap, line buffer), leaves the entry for its start holding
  that skip or empty. A skip the build doesn't keep (one that ran out, or one from a place it never caches) empties
  that entry.

So 64 skips whose starts cover all 64 values of the low 6 bits forget every remembered skip, and a program that has
changed text it will run or skip again may do that first. The existing rule stays: changing text that is run or
skipped later is unsafe, **unless** every remembered skip has been forgotten this way after the change and before the
text is run or skipped again. Add a dated note under the spec's Versions, as for the program-text note (the version
byte stays 0), and the way to forget the cache as an idiom in `docs/idioms.md` (B8SCALC's `q` is the example).

## The interpreters

- **C** (`B8Script-interpreters/c/`): change its cache to 64 entries picked by the low 6 bits, and make every skip it
  doesn't keep empty its entry. Remeasure its gain for `docs/benchmarks.md` if it changes.
- **Every assembly build with a cache** (Z80, 8080, 6502, 6809, Windows; base and fast): check by reading the code
  that each one keeps the rule, the second point above all: a skip the build doesn't keep (below the program text's
  page on the Z80, say, or one that ran out) must empty its entry, not leave an old one. Fix any that don't, plainly,
  and list every build in the PR with what you found.
- The web player (`web/b8s.js`) and `ref.py` have no cache: nothing to do; say so.
- Add an interpreter test that edits code it will run again (on the heap, and in program text where a build keeps
  those skips), runs the 64 forgetting skips, then runs the edited code, and checks it runs as edited, on every build.

## Docs

- implementing.md: *The skip cache* (its table, the pseudocode, *When it is used*), and the skipper's requirements.
- B8SCALC: its comment at `q` and `docs/programs/B8SCALC.md`'s *The skip cache* point to the spec rule instead of to
  the builds' caches. Its code needn't change if `q` already meets the rule; check that it does.

## Tests

An interpreter change: the full run in `B8Script-interpreters/testing/README.md`, every CPU, every game, and the
layout and branch checks (`CLAUDE.md`, rule 3).

## The pull request

The spec text as written, every build checked and what changed in each, bytes and speed per build where they changed,
what was run and its results, and open questions for Robb.
