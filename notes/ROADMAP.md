# Roadmap

The work ahead. The coordinator keeps it current: a line moves when a stage lands or is planned, or an idea is decided
or closed.

## Running now

Nothing.

## Next

- **The 1.0 interpreter stage** ([prompts/one-oh.md](prompts/one-oh.md)): the version-and-flags cell, the break-off
  cell dropped, the events' guard band checked, the 6502 small checked builds under 2K. Opus, high.
- **Use `/;` and the events across the corpus** (after the 1.0 interpreter stage; also: RPS clears its table, and
  HEXDUMP and LEDIT test the version-and-flags cell for an 8080 or Z80 under CP/M): the newline escape where it saves bytes (about 188 bytes measured),
  idle in the Random kit's K, the cursor restored in `[2`, all five of the trial's rewrites
  (`experiments/events/programs/`, Robb 2026-12-14; the folder goes once they're in). And every program carries the
  kit code it uses written out in its own `.TXT`, in the kits' current form: only the parts it uses, in the form that
  suits it (Robb, 2026-12-14). `b8strip.py` only strips; it never adds or changes an author's code.
- **B8SCALC, reworked and released:** `[0` turns a bad formula into an `ERR` cell; it says it needs a checked build,
  read from bit 0 of the version-and-flags cell;
  measure how much of the guard-and-count check can go.
- **REVERSI pondering:** the search runs in idle slices on the player's time.
- **An EVENTS tour program** for `programs/` and the web player: each event in turn, Ctrl-C with its "continue?" flag
  included.

## Toward 1.0

Robb plans to freeze a 1.0 once these are done (2026-12-13). Order to suit; the freeze comes last.

- **The corpus stage** (in Next above).
- **The `.TXT` sources reformatted** for reading: indentation and one construct per line in the style guide's layout,
  `b8pretty.py` doing the first pass, comments added where they help. Every `.B8S` must come out byte for byte the
  same (`b8strip.py --same` for each program, tweets included): that is the whole test.
- **A last pass through [rethink.md](rethink.md)**, with a final brainstorm for any hole not yet listed.
- **The Objects kit:** dig into objects, messages, properties and methods as an idiom kit (a heap block per object, a
  class table of anonymous blocks, a send word, about 40 bytes). An experiment first, in `experiments/`. Don't let
  this one slip.
- **Versioning:** decided (see Decided, not built); the 1.0 interpreter stage builds it.
- **The freeze:** the spec marked 1.0, the README's "in development" note replaced.

## Known

Small items, none of them language changes.

| Item | Where it stands |
|---|---|
| **Speed ratios** | Not re-measured since PR 54 (`^`/`~`) and PR 53 (case ladder); [benchmarks.md](../docs/benchmarks.md) says so. Re-measure when convenient |
| **6809 fast build size** | Fusing `^` with each variable (PR 54) added about 702 bytes to the 6809 fast builds (the 6502 fast +260, the Windows fast .EXEs +512 to +1024). Decide whether the fusion is worth it there, or fuse less |
| **8080 fast checked build, `ANSI = 0`** | One page bigger (4,608 → 4,864) since the case ladder: the ladder's separate drop (`fs_brk`, 12 bytes) overshoots the table's page boundary by 4. Either share the drop with the false `)` again (costs that build's false `)` a `JM`) or find 4 bytes elsewhere |
| **Storage in implementing.md** | Docs only: a Storage section. Every build can load by paste and save by printing; optional storage routines a porter supplies, used by ^R and ^W when present |
| **Editor builds for the 8080, 6502 and 6809** | Only the Z80 and Windows have them. For later, if there's call |
| **Fresh heap memory** | From PR 93: the spec doesn't say what memory past the program holds at the start. RPS reads its table uncleared and now sees the heap-limit cell. Say in the spec that it's undefined? Robb to decide |
| **Return stack and events** | From PR 93: an event call pushes three entries, so a full return stack can overrun by three, and checked builds don't catch that case |
| **IDOL save codes** | Codes saved before PR 54 no longer load: the save scrambling changed from XOR to `r − v` (both undo themselves) |
| **A fast XOR in machine code** | For XOR-heavy programs (XOR sprites, xorshift, CRCs), the Math kit's `X` word costs about 10 dispatches. On the Z80 and 8080 the same job is 11 bytes of machine code, checked in a Z80 emulator, not yet inside the interpreter: `12_:x! `D1E1C17DA96F7CA867E5D5 ;  [Xx@`]` (pop the return address, pop b and a, XOR the bytes, push the result, push the return address). Other CPUs need their own bytes |

## Decided, not built

All Robb, 2026-12-14; the 1.0 interpreter stage builds them.

- **The version-and-flags cell** is the second heap cell, `0_2+@`, written at the start of every run like the heap
  limit; `4_` keeps both cells. Bits 8–15: the version, a count from 0 (1.0 is 0), with its table in the docs.
  Bits 4–7: the CPU, one exact ID: 1 Z80, 2 8080, 3 6502, 4 6809, 5 x86, 6 C host; $F means the ID is in the next
  heap cell (`0_4+@`), written only then. Bits 1–3: a sub ID whose meaning is per CPU: Z80 and 8080, 0 generic and 1
  CP/M; x86, 0 generic and 1 Windows; the others 0 until a program needs one. Bit 0: 1 in a checked build.
- **The break-off cell is dropped**: `[1` is how a program handles the break key.
- **Fresh heap memory is undefined**: the spec says so, and a program clears what it reads (RPS).
- **The 6502 small checked builds fit 2,048 bytes**, `ANSI = 1` too; only if that can't be done without slowing them
  are they named as an exception.
- **After 1.0, a 1.x only adds**: new meanings only for characters the spec calls unsafe now; anything that would
  break a 1.0 program waits for 2.0. A program checks that the version is at least the one it needs.

## Ideas

Under discussion, nothing decided unless the note says so:

- [rethink.md](rethink.md): what B8Script lacks, gap by gap.
- [system.md](system.md): system values and error recovery. Decided: no table; see Versioning above.
- [overrides.md](overrides.md): overridable commands and events, `[` + punctuation.
- [ports.md](ports.md): where B8Script could go next.

## Landed

- 2026-12-14: PR 98, the C interpreter in `B8Script-interpreters/c/`: a C99 core with no OS (`b8s.c`, `b8s.h`), the
  `b8s` runner for POSIX and Windows, and an Arduino example (Tiny BASIC over serial, built for the Pico, not run on a
  board); every result equals `ref.py`'s, checked and unchecked. Appendix G of implementing.md. The Windows runner and
  macOS are still to run. Robb chose `U` for `` ` `` with no callback (2026-12-14).
  The same PR: a 00h byte ends redirected input for good, in the Windows and C builds (as the spec says). PR 97, the `2_@` idiom; no table of system values.
- 2026-12-13: PR 93, events (`[0` error, `[1` break, `[2` end, `[3` idle), the `/;` newline escape and the heap limit
  in the first heap cell, in the spec, `ref.py`, the web player and every interpreter; every checked small and base
  runner fits 2,048 bytes (the 6502 base builds excepted). TINYBAS reads its limit (3,821 bytes). The trial's record is
  `experiments/events/README.md`.
- 2026-12-13: PR 92, the events trial's prompt. PR 91, the corpus rescanned in rethink.md.
- 2026-12-13: PR 90, Tiny BASIC fixes round 2 in all three versions: line 32767 is never a jump target, the FOR
  stack is emptied at each prompt, Break is checked on jumps (TINYBAS 3,833 bytes). `!` notes only for per-machine
  settings; CHESS's marker is an ordinary comment. Left as built (Robb): NEXT into a typed line within that line, and
  a one-line `STEP 0` loop that Break can't stop.
- 2026-12-13: PR 89, Tiny BASIC fixes in TINYBAS, TBSPEED and TBSIZE (memory limit 57088 in a word of its own,
  RND(0) is HOW?, direct GOSUB/RETURN, `RUN n`); TINYBAS runs clean on checked builds (3,793 → 3,904 bytes).
- 2026-12-13: PR 88, Tiny BASIC rewritten two ways in `experiments/tinybas-opt/`: TBSPEED (sieve 3.0× as fast, 4,584
  bytes less for BASIC) and TBSIZE (2,343 bytes, 38% smaller, about 22× as slow); `test_tinybas.py`; tricks in
  idioms.md.
- 2026-12-12: PR 85, the rethink notes split (rethink.md covers only the gaps; system.md added). PR 84, the Locals kit
  (V) in idioms.md. PR 83, TRADER becomes MERCHANT; Idol is the Space Trader.
