# Coordinator notes

Read this first when a new coordinating chat starts, then `notes/ROADMAP.md`. The coordinator is the chat Robb talks
to between stages: it writes the stage prompts, checks each stage's pull request, lays out decisions for him, and
records what he decides. **Updated 2026-12-16, at the end of the seventh coordinator chat, with 1.0 released.**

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
- **Follow-up work that fits a stage session still open goes to that session** as a message Robb sends, not a new
  stage (2026-12-16). Give him the text, with every option and answer spelled out: the session can't see this chat.
- **After a new program lands, add it to "To play-test" in the ROADMAP and remind Robb to try it** (2026-12-15);
  remind him again of anything still there when a coordinator chat starts or ends.
- **After a new program lands, offer Robb a walk-through** of how it works: its design, its main words and the tricks
  in it. He wants to understand what gets built, not only to have it. The same goes for any interpreter mechanism he
  asks about (a "nerdy deep dive"). A program big enough for an overview gets one in `docs/programs/`
  (`docs/new-program.md`, "Explain the bigger ones"): write the walk-through there, not only in the PR.
- **Robb merges PRs himself and tells the coordinator when he has** (2026-12-15). Then check that everything pushed
  to that PR is in `main` (`git merge-base --is-ancestor`): twice a push landed a minute after he merged, and had
  to go in a new PR. Don't call a PR ready while still pushing to it.
- **Code must be something Robb understands** (2026-12-15): plain, and every trick explained in its `.TXT` or an
  overview. "If you don't understand the code, you don't own it." Prompts say so.
- **Fable is for the hard, valuable work** (the 6502 squeeze, CHESS); to save its usage, a Fable stage runs only the
  quick tests it needs and an Opus stage runs the long ones after it (`chess-verify.md` is the pattern).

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

## Where things stand (2026-12-21)

**A new chat starts quietly** (Robb, 2026-12-18): read the repository (this file, `CLAUDE.md`, the ROADMAP), then say
it is ready, in a line or two. Don't list the work ahead or open the waiting questions; Robb brings up what he wants.

**B8Script 1.0 is frozen and released** (PR 146, the `v1.0` tag Robb published, 2026-12-16), and it stays so: the
repository is public and someone outside has starred it, so a change that breaks programs would be 2.0, starting as
a 2.0 beta (Robb, 2026-12-18). The spec changes otherwise only as a 1.x, in its reserved places. The README ends with
an AI content disclaimer in Robb's words (PR 117); don't change its wording without him. No more squeezing the
interpreters: the 6502 base checked builds are within a few bytes of 2,048. The coordinator may do small work
itself.

**What Robb has been exploring** (2026-12-17/18), all in the ROADMAP: a minimal system for the smallest machines,
B8SMON (`experiments/mini-os/`: MON, HEXLOAD and the CompactFlash kit in one monitor, an experiment Robb is letting
sit); the CF kit (`experiments/cf-storage/`); prefix variables (`experiments/prefix-vars/`, kept for a possible 2.0);
the choice of the next emergent game; FORT, a micro Dwarf Fortress trial (`experiments/fort/`), not to become a full
game (Robb, 2026-12-20); B8S Lite (2026-12-19, built outside the coordinator: `B8Script-interpreters/z80/lite/`, `lite/`). Robb's interest is
simple parts combining into something unguided.

**Lately** (2026-12-20/21): every program's if/else uses `)(` now (PR 173); `docs/implementing.md` was rewritten as a
how-to: needs, flow, the skipper and skip cache, a plain build, each command's requirements linked to the spec, then
the tricks (PR 175); `/~` is described as taking its pair from the top of the stack once `$` has the address (PR 176).
The skip cache's shape in the spec is under Next, its prompt written and not yet run.

**Decisions worth knowing** (all built):
- no number escapes (`/#` `/$` `/%`) in 1.x: no room on the 6502; reverse video, bold and colour wait for 2.0, as
  many homebrew computers can't show them (Robb, 2026-12-18);
- MON fits two pages (501 bytes), MON30 too; the Console kit has `B` (a byte in hex), shared with the CP/M kit's `B`;
- every `.B8S` is one line, with no line breaks, and so is every new one; `b8strip.py --wrap` makes a copy in lines
  for whoever needs it (Robb, 2026-12-17);
- `,` and `.` move left and right in a game that only moves left and right, where they save space and break no
  trick (`docs/new-program.md`);
- small screens: every program fits 32 × 24 but BATTLE, ROBOTS, B8SCALC, BREAKOUT, DUNGEON, MAZE3D and IDOL (after
  1.0), and MANDEL and MON, kept at 80 with copies in `programs/small/`; GREED, NIBBLE and INVADERS ask their size at
  the start;
- CHESS.TXT, SUPERTRK.TXT and B8SCALC.TXT are held to byte limits (style.md names them);
- `n?` leaves `( key rest )`: steady frames;
- the heap limit and the version-and-flags cell are the first two heap cells (`0_@`, `0_2+@`); version byte 0 is 1.0;
- events and `/;` are in every build; every checked small and base runner fits 2,048 bytes (the fast tier, Windows
  and the editor builds are outside the rule); all unchecked builds stay;
- B8S Lite is an experiment that stands alone: outside every B8Script test and check, and a change to a program in
  `games/` or `programs/` needn't touch its Lite version; the originals stay untouched; a Lite mode for the web
  player is deferred (Robb, 2026-12-19);
- changing program text is unsafe only for text run or skipped later: a top-level string, run once, is a safe
  buffer (the spec, Robb, 2026-12-19), with a dated note under the spec's Versions; the version byte stays 0;
- implementing.md gives each command's obligations and links to the spec for its meaning: the spec stays the only
  description of the language; its plain build is prose with pseudocode; its CPU appendices stay (Robb,
  2026-12-21);
- the web player shows "Running" while a program polls `1?`, as built (Robb, 2026-12-19);
- the C interpreter is ported; kit letters may overlap between kits unlikely to be loaded together.
