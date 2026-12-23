# A failed ^W keeps the old file

An interpreter change. Opus high. Robb decided (2026-12-22): a save that fails must not lose the program.

**The problem.** The editor builds' ^W (the Z80 CP/M editors and the Windows editors) don't notice a failed write.
On CP/M, ^W deletes the old file before writing the new one, so a full disk or directory leaves the file short or
missing: both copies can be lost (`B8Script-interpreters/README.md`, the editor sections;
`docs/implementing.md`, Program storage).

**The fix:**

- Write to a temporary file first (on CP/M `NAME.$$$` on the same drive; on Windows a temporary name beside the
  target). Check every write and the close.
- Only when all of it succeeded: delete the old file and rename the temporary one (CP/M BDOS 19 and 23; Windows
  `MoveFileEx` with `MOVEFILE_REPLACE_EXISTING`, or the plain equivalent).
- On a failure: delete the temporary file, keep the old one, keep the text in memory, and say so in the fewest
  bytes that read plainly (propose the wording in the handoff; for example `Not saved`). The user can then free
  space and press ^W again.
- A read (^R) of a missing file stays as it is.

Keep the code plain, with each step commented, so Robb can follow it. Editor builds are outside the 2,048-byte rule;
give each build's size before and after.

**Then squeeze the Z80 source** (Robb, 2026-12-23), at least enough to pay for the safe save, more if it's there.
B8S Lite (`B8Script-interpreters/z80/lite/lite.asm`, each squeeze marked TRICK) found bytes with layout tricks:
handlers that run on into the next instead of jumping, shared tails, code placed so a JR reaches, register values
reused (A is 0 after a `SUB`), digits tested by range. Look for the same in `b8s-z80.asm`, every tier and build that
shares the code; leave out anything Lite got by dropping features, since the full builds keep the whole spec. Each
squeeze stays plain: a comment marked TRICK says what it leans on. Don't trade speed in the base or fast tiers for
size. In the handoff, a table of each squeeze, the bytes it saved in each build, and the build sizes before and after.
The 8080 source stays as it is.

**Tests.** A model of a full disk and a full directory in the CP/M test harness (`cpmsim.py` / the editor tests,
`test_editor.py`), and a write failure on Windows if the harness can make one: each shows the old file intact and the
message. Then, as an interpreter change, the full run in `B8Script-interpreters/testing/README.md` (CLAUDE.md, rule
3). Update the README's editor sections and implementing.md's Program storage section to say what ^W now does.

Handoff as CLAUDE.md, rule 6, and a plain line on whether the PR is ready to merge.
