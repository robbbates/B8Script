# Coordinator notes

Read this first when a new coordinating chat starts, then `notes/ROADMAP.md`. The coordinator is the chat Robb talks
to between stages: it writes the stage prompts, checks each stage's pull request, lays out decisions for him, and
records what he decides. **Updated 2026-12-15, at the end of the fifth coordinator chat.**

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

## Where things stand (2026-12-15, evening)

B8Script is heading for a 1.0: see "Toward 1.0" in the ROADMAP. The README says it is in development, and ends with
an AI content disclaimer in Robb's words (PR 117); don't change its wording without him.

**Running:** nothing. PR 130 (game fixes) is ready to merge. PR 129 (HOPPER traffic and 256 ms, HURKLE's `/;`,
LIGHTS14 as the random start) was made against main before PR 130: once 130 is merged it needs main merged in. Its
HURKLE change no longer fits (PR 130's restart took HURKLE to 140; `/;` costs 2 more): waiting on Robb's choice.
Robb asked (2026-12-15) that the coordinator only coordinate for now, to spend Duet credit rather than his own usage:
build nothing in the coordinator chat; small fixes go to a stage too.

**Next:** `program-overviews.md` (Opus medium), once PR 130 is merged: both edit full-size games' `.TXT` files and
`games/README.md`, so not side by side. `docs/programs/CHESS.md` is already written.

**Then, before the freeze:** the `.TXT` reformat (Sonnet high, last of the program work), then the freeze itself.
`CHESS.TXT` must not grow: `ref.py` leaves it only about 660 bytes for move lists, and depth 5 needs 562.

**Waiting on Robb:**
- HOPPER's speed: he tunes it himself at his PC (line 53 of its `.TXT`: `320`; `256` is about 20% faster). If he
  gives a number instead, put it in, strip, and run HOPPER's tests;
- his play-testing (the list in the ROADMAP): the real-time games all feel different since PR 121;
- the INVADERS speed number (now `s@9*`, line 56 of its `.TXT`);
- a look at the web player's menu taglines (`TAG` in `web/build.py`).

**Decided 2026-12-15** (all built unless said):
- CHESS's board framed, with `[ ]` round each dark square (PR 126); `CHESS.TXT` must not grow (move-list room);
- the tweets keep their mix of seeds; `32767?%;` is a byte-saver to reach for when a program runs short, and a
  timeout that starts the game is fine (attract mode, or restart) (PR 127, idioms.md);
- from play-testing: INVADERS gets bombs (score and text may go); TRON made a game in 140 or retired, never moved to
  tweet280; a key restarts every game that fits, never over a tweet's limit; PIG's line labelled (game-fixes.md);
- `n?` leaves `( key rest )`: steady frames, `32767?%;` seeds (PR 121);
- the escapes `/` + 20h–3Fh (but `/`, `"`, `;`) reserved for a 1.x;
- the Double kit; the Objects idiom, with FORM in `programs/` as its demo;
- MORRIS removed; HANGMAN's words hidden and chained like WORDY's, 100 of them, and a dozen extra lists each in
  `docs/wordy-lists.md` and `docs/hangman-lists.md`;
- B8SCALC with A1 references, released;
- the web menu without `.B8S`, with taglines;
- the overviews in `docs/programs/`;
- kit letters may overlap between kits unlikely to be loaded together;
- a game built on objects (a creature ecosystem), deferred (ROADMAP, Later).

**Earlier decisions worth knowing:**
- the heap limit and the version-and-flags cell are the first two heap cells (`0_@`, `0_2+@`);
- "1.x only adds";
- events and `/;` are in every build;
- checked small and base runners must fit 2,048 bytes (exceptions: fast, Windows, editor builds; the zero-page 6502
  checked base is at 2,047);
- all unchecked builds stay;
- the C interpreter is already ported.
