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

## Where things stand (2026-12-16, night)

**B8Script 1.0 is frozen** (PR 146): the spec reads "Version 1.0 · Dec 16, 2026", the README's note says a 1.x only
adds (a program written for 1.0 runs on every 1.x; anything that would break a program waits for 2.0), and the style
guide is no longer a draft. 1.0 stays as it is: the repository is public and has been starred by someone else, so a change that
breaks programs, such as variables by prefix (`experiments/prefix-vars/`), would be 2.0, starting as a 2.0 beta
(Robb, 2026-12-18). The README ends with an AI content disclaimer in Robb's words (PR 117); don't change its
wording without him. Robb's coordinate-only rule of 2026-12-15 is lifted (2026-12-16): the coordinator may do small
work itself again.

**Released** (2026-12-16): Robb published the `v1.0` tag and release himself (a session can't make tags or
releases: it pushes only to `claude/...` branches). The files are one zip per CPU with the tier folders inside, no
listings. The B8SIC coordinator is told and its sync is under way.

**After 1.0** (Robb, 2026-12-16): not much, and no more squeezing the interpreters ("we've squeezed all we can out of
2K"). The spec changes only as a 1.x (additions in reserved places) or a 2.0. Likely:
- new games, the usual way (`docs/new-program.md`, a stage prompt, Opus medium);
- exploring the neater emergent behaviours B8Script can show, which Robb enjoys most (simple parts combining into
  something unguided): cellular automata, small ecosystems and the like;
- the game built on objects (ROADMAP, Later): many kinds of creature, each acting its own way;
- the after-1.0 items in the ROADMAP (the old if/else idiom in nine games, the small-screen fits left over).
A 2.0 idea is in `notes/rethink.md` ("A variable that fetches by default"), left as is for 1.0.

**The next game** (2026-12-17): Robb isn't sure about the ecosystem game below; he is choosing among the options in
the ROADMAP ("The next emergent game") and will bring it up. Don't press it.

**Was: the game built on objects** (Robb, 2026-12-16). The new chat opens by discussing it with Robb, as
design talk, not a stage yet. ROADMAP, Later, has the idea: many kinds of thing that each act their own way, such as a
small ecosystem of creature kinds. It sits next to the emergent-behaviour item (simple parts combining into something
unguided), which is what Robb enjoys most. Read first:
- the Objects idiom in `docs/idioms.md` (the 22-byte kit: `G` sends a message, `P` reaches a property of self;
  sharing is by copy, "has the same properties as", not inheritance);
- `experiments/objects/README.md` (FORMP against FORMO: same size, about 5% slower, a new kind added without editing
  an old word);
- `programs/FORM.TXT`, the idiom's demo.
Lay out the fundamentals first (what the world is, what a creature is, what one turn does), then the options.

**Waiting on Robb:** the choice of the next game (above). The menu taglines are approved, and B8SCALC's save is
copied out through the web player's Log (2026-12-17).

Every program is play-tested (2026-12-16).

**Decisions worth knowing** (all built):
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
- the C interpreter is ported; kit letters may overlap between kits unlikely to be loaded together.
