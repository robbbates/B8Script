# Stage: Objects, an experiment

Read `CLAUDE.md` first, then `docs/idioms.md` (above all "Words and code as data", and "More than 26 words") and
the "Code as values" and "More than 26 names" parts of `notes/rethink.md`. The work goes in `experiments/objects/`.
End with a pull request into `main`.

## The question

B8Script won't become an object-oriented language. Robb's question is narrower: **are there jobs where an object
style is better than plain B8Script, and if so, what is the smallest kit that gives it?** "Better" means shorter,
clearer or easier to extend, and it has to be measured, not assumed. "Not worth it" is a fine answer, if the
experiment shows why.

The pieces are already in the language: a heap block per object for its properties, anonymous blocks `[ body]` for
methods, a table of them per kind of object, and a word that sends a message (finds the method and runs it, with
the object at hand). The first sketch in the ROADMAP is about 40 bytes. Things to try:

- **How a method finds its object:** on the stack, or in a variable that the send word sets (the Locals kit's `V`
  could keep it safe).
- **Sharing behaviour.** Classes with inheritance, or an idea of Robb's: an object "has the
  same properties as" another and borrows from it, with no inheritance chain, so properties can't clash. A
  prototype or delegation style is close to that. Compare them on size and clarity.
- **Properties by number** (`3G@`, as IDOL keeps its state block) and how a reader is meant to know what 3 is.
- **Letters:** pick what reads best. Kit letters may overlap with another kit's when the two are unlikely to be
  loaded together; a user renames a word if they clash (Robb, 2026-12-14).

## Before writing code

Robb asked what program would show this off. Propose two or three, each one where the object style ought to win:
many kinds of things that each act in their own way (monsters in DUNGEON, the parts of an Idol ship, the entities of
a small simulation), or windows and menus on the screen. Do the same job twice, plainly and with objects, either in
a new demo or by redoing a slice of an existing program in `experiments/objects/` (never in place). Post the
choices to Robb with a "Recommendation:", and wait for his OK.

## What to report

`experiments/objects/README.md`:

- the kit, its words, letters and size;
- the plain and object versions side by side, with their size and speed (dispatches, or `ref.py` timing) and how
  each one reads;
- where the object style wins and where it doesn't;
- **any hole in the language** the work runs into. This stage happens before the 1.0 freeze so that holes show up
  now. Describe each one with options and a recommendation, but don't change the language (CLAUDE.md, rule 1);
- a recommendation: put the kit into idioms.md, keep it as an experiment, or drop it. It goes into idioms.md only
  on Robb's word.

## Tests

Each program in the experiment runs on `ref.py` with a scripted test that shows both versions behave the same.
Nothing outside `experiments/objects/` and its test changes, so nothing else needs to run.

## Handoff

CLAUDE.md, rule 6, with **a walk-through for Robb** of how a message is sent, how a method reaches its object, and
how the sharing works.
