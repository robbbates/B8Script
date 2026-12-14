# Coordinator notes

Read this first when a new coordinating chat starts, then `notes/ROADMAP.md`. The coordinator is the chat Robb talks
to between stages: it writes the stage prompts, checks each stage's pull request, lays out decisions for him, and
records what he decides. **Updated 2026-12-13, at the end of the third coordinator chat.**

## How the work runs

- **A stage** is one session working from a prompt in `notes/prompts/NAME.md`, ending in a pull request. Don't name
  its branch: a session can push only to the `claude/...` branch it is given. A new program's prompt points at `docs/new-program.md` and gives only what differs: the design, what
  is settled, what to test (CLAUDE.md, rule 3). Robb starts each stage and says when it is done.
- **When handing Robb a stage, always say the model and effort:** Opus high for the spec and the interpreters; Opus
  medium for a new game or program; Sonnet high for docs and mechanical work (renames, re-measuring, README rows).
- **Stages run side by side** when their files don't meet. Two that both touch an interpreter, the web player or the
  same doc wait for each other.
- **When a stage's pull request is still open, push coordinator changes onto its branch**, so Robb merges one PR. Open
  a coordinator PR only when none is open. Never push to a branch a session is still working on.
- **Keep `notes/ROADMAP.md` current** after every stage: Running now, Next, the item it closes, and a Landed line.
- **A landed stage's prompt is deleted** with the ROADMAP update; it stays in git.
- **After a new program lands, offer Robb a walk-through** of how it works: its design, its main words and the tricks
  in it. He wants to understand what gets built, not only to have it. The same goes for any interpreter mechanism he
  asks about (a "nerdy deep dive").

## Checking a pull request

1. Read its body (the handoff) and its diff. Check it changes only what its prompt allows.
2. Trust the results it reports when they ran on the final commit (CLAUDE.md, rule 3). Rerun only with a reason, and
   say the reason: a test it didn't run, a merge that changes what was tested, a result that looks wrong.
3. Run only the checks that prove the change, never broad runs for small ones.
4. Lay out its open questions for Robb, then say plainly: "PR N is ready to merge", or "don't merge N yet, because ...".

## Recording a decision

- A language decision goes into the spec, `docs/b8script.md`, in the same PR that builds it, or under "Decided, not
  built" in the ROADMAP until a stage builds it.
- An idea decided or dropped is marked in its note and moved in the ROADMAP.
- Record an answer at exactly the scope Robb gave it.

## Talking with Robb

- Ask every question that is ready in one message, two or three at a time when many wait. Each one short: the
  problem, its table, "Recommendation:".
- When he asks a question, answer it; don't plan or build unless he asks.
- Never weigh the cost of a rewrite or rebuild against a change (CLAUDE.md).
- Start a fresh coordinator chat after about a dozen decisions or a day's work. Before it ends, bring "Where things
  stand" up to date.

## Tools here

- `gh pr create` may be refused: open PRs with `gh api repos/robbbates/B8Script/pulls -f base=main -f head=BRANCH -f
  title=... -f body=...`.
- The clone is shallow: fetch a PR's head with `--depth=50` before merging or comparing.
- The interpreters' tests need asm80, NASM and a few Python packages (`B8Script-interpreters/testing/README.md`,
  Setup); install them only when a check needs them.

## Where things stand (2026-12-14, evening)

B8Script is heading for a 1.0: see "Toward 1.0" in the ROADMAP. The README says it is in development.

**Running:** the 6502 base squeeze (`notes/prompts/squeeze-6502.md`, Fable high), started late on 2026-12-14. When
its PR lands: check every 6502 base checked build is under 2,048 (2,050, 2,104, 2,022, 2,081 before it), that the
README's `*` marks and the key's 6502 note follow, and that nothing hot got slower; then update the ROADMAP (Landed,
and the 2K rule's 6502 base exception gone from the "Recent decisions" line below and wherever the docs list it).
If it stopped short, lay out its candidates for Robb.

**Next, prompts still to write:**
- **B8SCALC** (Opus, medium): `[0` turns a bad formula into an `ERR` cell; it checks bit 0 of the version-and-flags
  cell (`0_2+@1&`) and says it needs a checked build; `/;` for new lines (it still has `/M/J`); measure how much of the
  guard-and-count check can go; released into `programs/` with a walk-through for Robb. Also LEDIT's insert mode
  shows its line number again after a cancelled Ctrl-C.
- **REVERSI pondering** and **the EVENTS tour** (Opus, medium each); they can run beside B8SCALC, as their files
  don't meet. Each new or reworked program gets a walk-through for Robb.

**Then, before the freeze:** the last rethink.md pass (a discussion with Robb here; start it any time), the Objects
kit experiment (Opus, high: it may show a hole in the language), the reformat (last, once every program change is
in), then the freeze itself.

**Decided 2026-12-14** (all built): no table of system values; the heap limit in the first heap cell, kept with
`2_@`; the version-and-flags cell in the second (`0_2+@`: version count from 0 in the high byte, CPU 1 Z80, 2 8080,
3 6502, 4 6809, 5 x86, 6 C host in bits 4-7, a per-CPU sub ID in bits 1-3, checked in bit 0); "1.x only adds"; a 00h
ends redirected input; the break-off cell gone; fresh heap memory undefined; the short report (`Z6535`, a byte
offset from 0) in the small and base 8-bit runners, the full report elsewhere; `b8sloc.py`; the kits' L, R (IDOL's
full-period generator) and F; TBSPEED and TBSIZE retired.

**Known, not blocking 1.0:** the C core's Cortex-M0+ size to re-measure; `b8s.exe` never run on real Windows; the
"What each idea is worth" table in benchmarks.md is from an earlier version; the 6809 fast size; the Storage section;
the IDOL save codes; the fast XOR.

**Recent decisions worth knowing:** events, `/;` and the heap-limit cell are in the spec and every build (PR 93). All
unchecked builds stay (they're always faster). Checked small and base runners must fit 2,048 bytes; exceptions: fast,
Windows, editor builds, the 6502 base (until the squeeze lands). No other escapes. PR 96: the README's "Try it now"
section comes first, and B8Script "was inspired by VTL". The interpreters README marks sizes over 2,048 with `*`.
