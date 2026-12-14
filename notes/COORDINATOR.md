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

## Where things stand (2026-12-13, night)

B8Script is heading for a 1.0: see "Toward 1.0" in the ROADMAP. The README says it is in development.

**Running:** nothing. **Next:** the C interpreter (`notes/prompts/c-port.md`, Opus high), then the corpus stage,
B8SCALC, REVERSI pondering and the EVENTS tour; and the 1.0 list.

**Start here: system values (Robb comes back to it first).** Nothing is decided yet; the heap limit in the first heap
cell (PR 93) stands until he chooses. What he has said:
- they must not be overwritten and should be readable any time from one address;
- he would rather the values be *in the loaded image* than written by startup code, and they must work in ROM builds;
- none need to be writable (the break-off cell, the only writable one, goes now that `[1` exists), so read-only.

Candidates laid out: version, build flags (bits: checked, editor, storage, native console or ANSI), heap limit, CPU or
platform ID (for guarding `` ` `` machine code). Rejected before: screen size, tick counter, stack sizes. Proposed
order, at fixed offsets so later cells never move the old ones: version first (fixed forever), flags, heap limit, CPU
ID, then future cells. All constants except the CP/M heap limit (the BDOS page), which the CP/M loader patches into
its own image (RAM).

The open question is how a program finds them, since in-image cells sit at a per-build address:

| Option | How | Cost |
|---|---|---|
| A. Below the heap's start | written at startup; the program saves `0_` | startup writes, which Robb would rather avoid |
| E. In the image, address pushed at start | a run begins with the table's address on the stack; `s!` keeps it | a stray cell for programs that ignore it (shows in checked error reports); about 3–4 bytes |
| B. In the image, address per build | appendix constant | not portable |
| D. A character returns it | e.g. a `[` form | language change, bytes on every build |

Last recommendation given: E (A the fallback). He had first picked A, before the in-image point came up; that pick is
withdrawn.

2K check for 8 bytes of in-image data (estimates from the README's sizes; generic builds also drop the heap-limit
write): Z80, 8080 and 6809 fine; 8080 CP/M base 2,034 → 2,042; 6502 small pages 2–3 ANSI 0 2,039 → 2,047; 6502 small
zero page ANSI 0 2,045 → 2,053, over unless the dropped write pays for it. Found: the 6502 small `ANSI = 1` checked
builds are already over 2K (2,082 and 2,093), though the records name only the 6502 base as an exception; raise it
with Robb. One Windows small file has 1 byte before its next 512-byte step.

**Also open for Robb** (laid out to him already, with recommendations):
- fresh heap memory: say in the spec that it's undefined? (recommended: yes);
- the trial's program rewrites in `experiments/events/programs/`: adopt which, then delete the folder? (recommended:
  all five, in the corpus stage);
- the break-off cell: drop it now that `[1` exists? (recommended: yes, in the corpus stage);
- kits expanded by `b8strip.py` (an idea he hasn't answered yet).

**Recent decisions worth knowing:** events, `/;` and the heap-limit cell are in the spec and every build (PR 93). All
unchecked builds stay (they're always faster). Checked small and base runners must fit 2,048 bytes; exceptions: fast,
Windows, editor builds, the 6502 base. No other escapes. PR 96: the README's "Try it now" section comes first, and
B8Script "was inspired by VTL".
