# Stage: the C interpreter

Read `CLAUDE.md` first. End with a pull request into `main`.

**Start this stage only after events phase B (PR 93) has been merged.** The C interpreter implements the spec as it
stands then: events, the `/;` escape and the heap-limit cell included.

## The goal

A portable B8Script interpreter in C. It's the one port that reaches every microcontroller and modern machine:
Raspberry Pi Pico, ESP32, Linux, macOS and Windows terminals, and later the web through WebAssembly. Robb chose it as
the first new port (`notes/ports.md`).

It must give the same output as `ref.py` on everything `ref.py` runs. It is an implementation like the assembly ones,
with its own appendix in `docs/implementing.md`.

## The design

- **The machine model is the spec's 64 KB machine,** held in a 64 KB byte array, as the Windows build does. A B8Script
  address is an offset into it, so programs that compute addresses behave the same as on the 8-bit builds. The memory
  map follows the Windows build's unless there's a reason to differ.
- **An embeddable core with no OS in it:** `b8s.c` and `b8s.h`, in C99, with no dynamic allocation and nothing from
  the C library beyond `<stdint.h>`, `<stddef.h>` and `<string.h>`. The host supplies a small set of callbacks:
  - print a character;
  - read a key without waiting (0 if none);
  - read the time in milliseconds, for `n?`;
  - optionally, the console routines for a screen without ANSI, as the `ANSI = 0` builds have.

  The core offers: initialise, load a program, run it, and run for at most n steps then return. It also offers
  `b8s_break()`, which the host calls when the break key is pressed (a signal, a 03h byte on a serial port, a key):
  it sets a flag the core checks wherever the assembly builds check the break key (Robb, 2026-12-14). The core never
  treats a 03h from the key callback as break by itself. The last is so a host
  with its own main loop (a microcontroller, or WebAssembly later) can share time with it.
- **`CHECKED`** as a compile-time switch, giving checked and unchecked builds as on every other target. One speed
  tier: a plain dispatch (a `switch`, or a table of handlers, whichever measures faster). No skip cache unless it is
  simple and measured to pay.
- **A command-line runner,** `b8s` (`main.c`): `b8s PROG.B8S`, for POSIX terminals (raw mode through termios) and the
  Windows console. It gives redirected input the spec's end-of-input rules, and the break key: Ctrl-C from the
  keyboard, never from a file or pipe.
- **Microcontroller examples,** compile-only: an Arduino-style sketch for the Pico or ESP32 that runs a program held in
  flash over the serial port. Build them only if the toolchain is at hand. Otherwise write them, mark them untested,
  and say so in the handoff.
- **Names** in the repository: `B8Script-interpreters/c/`. Anything a person reads or types uses "B8S", never "B8"
  alone (CLAUDE.md, Robb's naming).

## Testing

This is a new interpreter, so it is tested as an interpreter (CLAUDE.md, rule 3), with a harness of its own,
`B8Script-interpreters/testing/run_c.py`. It builds with `gcc` (`-std=c99 -Wall -Wextra -pedantic`, no warnings) and
runs, for both the checked and unchecked builds:

- the whole suite in `run_tests.py`, Tiny BASIC included;
- `gamecheck.py`'s comparison for every game and program;
- `test_programs.py`, `test_events.py` and `test_tinybas.py`;
- the break-key cases, and the end-of-input cases with redirected input.

Every result must equal `ref.py`'s. The existing interpreters aren't touched, so their runs aren't needed.

## Measuring

- Speed: the benchmark set in `docs/benchmarks.md`, on the host, in wall-clock time and instructions if available,
  next to `ref.py`. It isn't comparable with the 8-bit cycle counts, so say so.
- Size: the compiled size of the core for x86-64, and for ARM Cortex-M0+ (`arm-none-eabi-gcc -Os`) if the toolchain
  can be installed.

## Docs

- `docs/implementing.md`: an appendix for C: the callbacks, the memory map, the switches, how to embed it, and its
  limits.
- `B8Script-interpreters/README.md` and the root README's "Where things are": the new folder.
- `notes/ports.md`: mark the C interpreter done.

## Not in this stage

- Running from flash on 2 KB parts (the ATmega328P).
- WebAssembly, and replacing the web player's JavaScript interpreter.
- Microcontroller I/O (pins and ports) from B8Script. Machine code through `` ` `` means "the host's own code" in
  C (Robb, 2026-12-14): the host may register an optional callback, which `` ` `` calls with the address. With no
  callback, a checked build stops with an error and an unchecked build does nothing. The `b8s` runner registers none.
  The appendix for C says so.

## Handoff

Follow CLAUDE.md rule 6. List the choices made (dispatch style, memory map, the error code for `` ` `` with no callback), what wasn't
built or tested, and anything in the spec the C build found unclear.
