# Stage: implementing.md as a how-to

Read `CLAUDE.md`, the spec (`docs/b8script.md`) and `docs/implementing.md`. Rewrite implementing.md as a how-to for
someone writing a B8Script interpreter (Robb, 2026-12-21). Today it is a set of requirements, techniques and notes in
no teaching order. It should read top to bottom: what an interpreter needs, how a program flows through it, how to
build it plainly, then the tricks for size and speed.

## The order

1. **What an interpreter needs.** The parts and the state: memory and the program text ending in NUL, the IP, the
   two stacks, the letter page (words and variables), the heap and its pointer, the system cells, the console, the
   events. What is fixed (cells, stack minimums, the break key) and what a build chooses.
2. **How a program flows.** Load, start-up, the main loop (fetch the character at the IP, dispatch, step), the
   skipper and when it runs, word calls and returns, blocks and `)(`, events, the end. Prose, with a diagram or a
   short trace where it helps. No large flowchart: the Mermaid flowchart of the skipper goes (Robb: it didn't turn
   out as he expected).
3. **The skipper**, its own focused section, since it is the trickiest part to get right: what it must do (both
   bracket kinds counted together, strings stepped over whole, `)(`, where it stops), in prose with pseudocode, and
   the traps an implementer meets. Short traces of a skip or two can show it working.
   Then, in the same section, the skip cache for the builds that have one: what it remembers (a skip's start and
   where it ended), how an entry is found and replaced, when it is used and when it isn't, why a program changing
   its own text doesn't break it (the spec's rule on changing program text), and what it gains, from benchmarks.md.
4. **Building it plainly.** The straightforward interpreter, in prose with pseudocode: the loop, the dispatch, then
   each command. Simple and correct first; no tricks here.
5. **The commands.** One entry per command (or per family where they share everything, such as `0`-`9` or `a`-`z`).
   Each entry gives **the requirements**: what the implementation must do, the state it reads and changes, its edge
   cases, what a checked build stops with, and any speed duty (`/` fast for 2 and −2, say). It does not restate the
   meaning: it links to the spec's entry for that (Robb's choice: the spec stays the only description of the
   language). A short pseudocode sketch where the plain way isn't obvious.
6. **Tricks for size and speed.** What the existing interpreters do and why: the techniques now in the doc, the speed
   tiers, the skip cache, host stacks, and so on, each with what it costs and gains.
7. **Builds and environments.** Build options, checked builds, the environments, the line editor's suggested
   standard and the screen editor.
8. **The appendices**, kept as they are (Robb): one per CPU and the C one. Correct what is wrong; don't restructure.

Adjust the order if the material asks for it, and say why in the pull request.

## Rules for the rewrite

- **Every requirement now in the doc survives**, placed where it belongs (the Fixed requirements list, the skipper
  step by step, the events and system cells, and the rest). List in the PR where each old section went, so nothing
  is lost unseen.
- **Pseudocode is plain** and follows the C interpreter (`B8Script-interpreters/c/src/b8s.c`), which is the plainest
  real one. It isn't run, so check each sketch against the C code and the spec by reading; where they disagree, the
  spec wins, and say so in the PR.
- **Nothing is invented.** A requirement comes from the spec or from what every interpreter does; a trick names the
  build that uses it.
- **The B8S Lite section moves** to `B8Script-interpreters/z80/lite/README.md` (Robb): implementing.md keeps one line
  pointing there. Lite stands alone; merge its text into that README's own order.
- Plain sentences, as `CLAUDE.md` asks. Docs describe what is, not how it got there.
- **Links.** Other files link into implementing.md by anchor (`#speed-tiers`, `#appendix-g-c`, `#environments`, and
  others). Find every one across the repo and keep it working, by keeping the heading or by fixing the link. Update
  the contents list.

## Tests

Docs only: nothing to run (`CLAUDE.md`, rule 3). Check every link into and out of implementing.md resolves.

## The pull request

The new outline, the map from old sections to new, anything found wrong along the way (a doc that disagreed with the
spec or the code), and open questions for Robb.
