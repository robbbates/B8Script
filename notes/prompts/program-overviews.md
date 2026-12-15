# Stage: overviews of the bigger programs

Read `CLAUDE.md` first, then `docs/new-program.md`, "Explain the bigger ones", and the four overviews already in
`docs/programs/` (B8SCALC, EVENTS, FORM, REVERSI): they set the shape. Docs only. End with a pull request into
`main`.

## Why

Each program's `.TXT` explains it word by word, which says what each piece does but not how the whole thing flows.
For the longer or cleverer programs, Robb wants the view from above (2026-12-15): the idea, how the parts fit
together, and the tricks that make it work, so the comments make sense when a reader gets to them. If you don't
understand the code, you don't own it.

## Which programs

Every program over about 2.5 KB stripped, or whose main idea isn't plain from its code. At least these:

- IDOL
- TINYBAS
- SUPERTRK
- NIBBLE
- MAZE3D
- BATTLE

Check WUMPUS, KLONDIKE and DUNGEON by the same rule, and say which you added or left out, and why.

**CHESS waits** until the CHESS pondering stage (`chess-ponder.md`) has landed, since that changes it. If that stage
has already landed, do CHESS too.

## How

- **Read the program, don't guess.** Every claim in an overview must be true of the code as it is. Quote the key
  lines, as the existing four do, and explain them.
- **Shape:**
  - what the program is;
  - the main idea or problem;
  - the data: what lives where, and why;
  - the flow: what calls what, in what order;
  - each clever trick: what it does and why it works;
  - anything a reader would trip over.

  Plain, short sentences. Headings a reader can scan.
- **Link each overview** from the program's README row ("How it works") and from the top of its `.TXT`, the four
  existing ones included. A `.TXT` link is a comment, so the `.B8S` doesn't change: prove it with
  `b8strip.py --same`. Some `.TXT` files are close to `ref.py`'s room (B8SCALC, REVERSI, CHESS): keep the link to one
  short line, and run each program's own tests if its `.TXT` grew.
- Add each one to `docs/programs/README.md`'s table.

## Tests

Docs only, apart from the `.TXT` links: run `b8strip.py --same` for every `.TXT` you touched, and each touched
program's own tests if its `.TXT` grew. Then `web/build.py --check`, since the README rows feed the web player.

## Handoff

CLAUDE.md, rule 6, with the list of overviews written and of the programs you judged didn't need one.
Model: Opus, medium.
