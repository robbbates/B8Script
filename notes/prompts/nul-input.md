# Stage: a 00h byte ends redirected input for good

Read `CLAUDE.md` first. End with a pull request into `main`.

## The change

The spec already says it (`docs/b8script.md`, the `?` note on redirected input): a 00h byte in redirected input reads
as the end, and every read after the end gives 0 at once (`0?` and `n?` give 0, `n~?` gives address 0). Robb chose
this reading on 2026-12-14: **a 00h ends all of the input, not only the read that meets it**, so a 0 from redirected
input always means the end.

Two builds differ from it today: a 00h ends only that one read, and later reads carry on with the rest.

- the Windows builds (`B8Script-interpreters/win32/b8s-win32.asm`), every tier and the editor builds;
- the C interpreter (`B8Script-interpreters/c/src/b8s.c` and `c/main.c`, whichever holds it).

Make both follow the spec. Check the other builds that take redirected input (their appendices in
`docs/implementing.md` say which) and fix any that differ the same way. If the spec's sentence can be made plainer
without changing its meaning ("A 00h byte in the input is the end of it: every read after it gives 0 too"), do so.

## Tests

- Change the C-only case in `testing/run_c.py` that expects reads to carry on after a 00h, and add the same case for
  the Windows builds' tests: input `A`, 00h, `B` gives `A`, then 0, then 0 again (not `B`), for `0?`, `n?` and `n~?`.
- This changes interpreters, so run the full run in `B8Script-interpreters/testing/README.md` for the builds you
  change (CLAUDE.md, rule 3), and `run_c.py` for C. The Windows runs go through its harness as the README says.

## Docs

- `docs/implementing.md`: Appendix E (Windows) and Appendix G (C) where they describe a 00h in redirected input.
- Any size in the READMEs that changes (the Windows small unchecked file has 1 byte before its next 512-byte step:
  say in the handoff if it crosses).

## Handoff

Follow CLAUDE.md rule 6: what changed in each build, the bytes it cost, and what was run.
