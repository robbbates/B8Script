# B8S Lite: an editor in 768 bytes, then options for what else fits

A squeeze stage. **Fable.** To save its usage: the source, a quick build and the quick tests it needs only. An Opus
stage does the full Lite test set and the corpus afterwards (as for Lite before).

Lite is in `B8Script-interpreters/z80/lite/` (read its README and CORPUS.md first). It stays experimental and
outside every B8Script test and check. Its rule stands: every Lite program runs unchanged on B8Script. Code must be
plain enough for Robb to follow: every trick explained in a comment.

## Part 1: build the editor (Robb, 2026-12-22)

The hard limit grows from 512 to **768 bytes** (`LITE.COM`). Put in the editor of B8Script's Z80 CP/M builds
(`B8Script-interpreters/README.md`, "The Z80 line editor"), with the line typed through CP/M's own line input
(BDOS 10) instead of the editor's own:

- keep: `n text` (insert as line n), `n` (delete line n), any other line runs at once, ^G run, `n`^L list (a key
  holds it, Ctrl-C ends it), ^R and `name`^R read, ^W and `name`^W write, ^N new, ^X back to CP/M; the file named
  on the command line is the program and the default name; lines counted, not numbered;
- leave out: the arrow keys inside a line and ^E (CP/M 2.2 can't pre-fill BDOS 10's buffer), which BDOS 10's own
  editing replaces;
- ^W keeps the old file when a write fails: write `NAME.$$$`, and only when every write and the close succeed, delete
  the old file and rename (BDOS 19, 23). Robb decided this for B8Script's editors today (`safe-save.md`). Give its
  cost on its own, so Robb can weigh it;
- the program text keeps its line ends (CR LF) between lines, and Lite must step over them as B8Script does (they
  are ignored bytes in the spec). Check that it does.

Keep everything Lite has now. If the editor and Lite don't fit in 768 together, stop and report how far over, and what
you would cut.

## Part 2: what's left, and options (don't build these)

Once the editor fits, measure the bytes left. Then, from CORPUS.md and `corpus.py`, give Robb options for what to
squeeze into them, each with:

- **cheapness**: its cost in Lite, measured where you can (prototype it), else estimated and marked so;
- **usefulness**: programs and uses in the corpus, and the bytes each use would save over its emulation;
- **non-emulability**: whether Lite can do it another way at all, and how many programs it would let run unchanged
  (alone, and together with the others).

The candidates (the coordinator's ordering, which you may change with reasons): timed `n?` with `?` taking its count
from the stack; events `[1` `[2` `[3`; console escapes, **assuming an ANSI terminal** (Robb); `^`; `/;`; `~`; `0?`;
`n~?` (BDOS 10 is in already); signed `/`; `\`; `_`; `/a`-`/z`; `[` with a space; hex load. Also any byte the editor
lets Lite share (BDOS calls, the line buffer).

End with two or three packages that fit the space left (for example "the unlockers", "the most bytes saved", a
mix), each listing exactly what goes in, its total and what it unlocks, and "Recommendation:".

## Handoff

CLAUDE.md, rule 6: the size (code, table, spare), the memory map if it moved, what was tested, the options above, and
a plain line on whether the pull request is ready to merge (Part 1 alone).
