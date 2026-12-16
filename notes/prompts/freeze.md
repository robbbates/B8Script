# Stage: the 1.0 freeze

Read `CLAUDE.md` first. End with a pull request into `main`. Docs only, plus a release: no program or interpreter
changes, so nothing needs running (CLAUDE.md, rule 3) beyond `web/build.py` if a file it carries changed.

## What 1.0 means (Robb, 2026-12-16)

The spec is frozen at 1.0. A 1.x only adds, giving new meanings only to what the spec now calls unsafe (a reserved
byte, a reserved escape, `[` with a character it doesn't take, an event digit kept for later), so a program written
for any earlier 1.x still runs. Anything that would change what a correct program does waits for 2.0. The version
byte of the version-and-flags cell is already 0, which the spec's Versions table defines as 1.0: no interpreter
changes.

## The job

1. **The spec's header** (`docs/b8script.md`): "Version 1.0" and today's date in place of the date line. Check the
   Versions section says the above plainly; tighten it if not, without changing its meaning.
2. **The README's top note:** replace the "In development" note with a short one: this is B8Script 1.0; a 1.x only
   adds, so a program written for 1.0 runs on every 1.x; a change that would break a program waits for 2.0. Link the
   spec's Versions section. Check the rest of the README, `docs/` and the READMEs for words that call B8Script
   unfinished or "heading for 1.0", and bring them up to date (notes/ is the coordinator's: leave it).
3. **The style guide** (`docs/style.md`): drop the "Draft" label and its note. It is still a guide, not part of the
   language, so it can change; say that in a line if the page doesn't already.
4. **The release notes.** The `v1.0` tag goes on the merge commit, so it is made after the merge, not in this stage.
   Write the release notes into the PR body under "Release notes" (what B8Script is, what's in 1.0: the language, the five interpreter
   targets and their tiers, the portable C interpreter if it is in this repo, the web player's link, the games and
   programs, the docs), and list the release files to attach: the built images in each CPU's `small/`, `base/` and
   `fast/` folders, as `mkrel.py` places them (check they are current: `mkrel.py` must leave no file changed after a
   fresh build of every interpreter; if a build is needed, that is the full build in
   `B8Script-interpreters/testing/README.md`, builds only, not the test run). Robb or the coordinator makes the tag
   and the release from those notes after the merge.

## Handoff

CLAUDE.md, rule 6: what changed, the release notes, the file list, whether `mkrel.py` left the images unchanged. Then
a plain line on whether the pull request is ready to merge.
Model: Sonnet, medium.
