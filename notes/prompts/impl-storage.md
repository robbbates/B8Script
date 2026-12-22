# A Storage section in implementing.md

Docs only (CLAUDE.md, rule 3: nothing to run). Sonnet high.

`docs/implementing.md` (rewritten as a how-to in PR 175) has no section on storage; the ROADMAP's Known table asks
for one. Add a **Storage** section where it reads best (near Builds and environments), saying what is:

- every build can load a program by paste and save it by printing: what each build does today (the runners, the
  editor builds' ^R and ^W, the web player's Log), from `B8Script-interpreters/README.md` and the sources;
- storage routines are optional and supplied by a porter: what they must do (open by name, read and write a program's
  raw text, report a missing file), and how ^R and ^W use them when present (`name`^R, `name`^W), as the CP/M and
  Windows builds do;
- a program's own storage is outside the language (machine code or the OS, the CompactFlash kit as the worked
  example: `experiments/cf-storage/`).

Link to the spec for anything the language says, and don't restate it (the spec is the only description of the
language). Fix the table of contents. Keep the style of the rest of the file: short plain sentences.

Handoff as CLAUDE.md, rule 6, and a line on whether the PR is ready to merge.
