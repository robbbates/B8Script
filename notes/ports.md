# Ports: where B8Script could go next

December 2026. A survey to choose from, not a plan. The first pick, the C interpreter, is done
(`B8Script-interpreters/c/`, Appendix G of [implementing.md](../docs/implementing.md#appendix-g-c)).

B8Script runs today on the Z80, 8080, 6502, 6809 and 32-bit x86 (Windows), and in C. Three things decide how easy another target
is:

1. **Whether an existing interpreter core runs on it.** A new machine with one of those CPUs is mostly console and
   loader work.
2. **Whether its keyboard and character set have what B8Script needs:** `\ { } ~ _ |` and `` ` ``, and lowercase for
   the variables a–z.
3. **Whether it has a terminal, or ROM calls, for the console escapes.** Without ANSI, the porter supplies the console
   routines that the `ANSI = 0` builds call.

## Machines that reuse an existing core

| Machine | CPU (core) | Community | Ease | Catch |
|---|---|---|---|---|
| Agon Light | eZ80, runs Z80 code | Active, modern | Very easy: an ANSI-like terminal (VDP) and a file system (MOS), so an editor build can load and save | Little |
| Commander X16 | 65C02 | Active, modern | Easy: a C64-like KERNAL, an 80-column mode, ASCII and ISO modes | A small audience |
| Commodore 64 | 6502 | Very large | Easy core; the console is real work (KERNAL calls, 40 columns) | PETSCII's keyboard lacks several of B8Script's characters (`{ } ~ \ \| _`): typing programs in is awkward |
| ZX Spectrum | Z80 | Very large | Easy core; the console through the ROM | 32 columns; the character set has `£` where `` ` `` is |
| MSX | Z80 | Large (Japan, Europe, Brazil) | Easy: BIOS calls, 40 or 80 columns, a disk OS | Little |
| BBC Micro | 6502 | Strong (UK) | Easy: clean OS calls (OSWRCH, OSRDCH) | Mode 7 is Teletext: use another mode |
| TRS-80 Color Computer, Dragon | 6809 | Active | Easy core | 32 columns; early models have no lowercase |
| Apple II | 6502 | Strong | Easy core | The II and II+ have no lowercase; the IIe and later are fine |
| MS-DOS, FreeDOS | x86, 16-bit | Large retro audience | Moderate: the Windows source is 32-bit, so a 16-bit `.COM` means rewriting parts | Little |

## New CPUs

| CPU | Where it lives | Ease | Notes |
|---|---|---|---|
| 65816 | Apple IIgs, SNES, Foenix, Neo6502 | Moderate: a superset of the 6502 | The 6502 core runs as it is; a native one would be faster |
| 6800, 6803 | SWTPC, Altair 680, TRS-80 MC-10 | Moderate: close to the 6809 and 6502 | A small community |
| 68000 | Amiga, Atari ST, early Macintosh | Moderate | Large communities, but a 32-bit CPU strays from "64 KB, 8-bit" |
| 1802 | COSMAC Elf, Membership Card | Hard: an unusual instruction set and no real stack | A small, devoted community |

## Microcontrollers and modern machines: the C interpreter (done)

One portable C interpreter covers most of them at once, with `ref.py` as its oracle. It is built and tested:

- Linux, macOS and Windows terminals: the `b8s` runner. Tested on Linux; the Windows build compiles but hasn't been
  run on Windows.
- Raspberry Pi Pico (RP2040, RP2350) and ESP32: the Arduino example builds for the Pico; not yet run on a board.

Still to do:

- Arduino (ATmega328P): 2 KB of RAM, so programs would have to run from flash.
- The web through WebAssembly.

## Suggested order

1. The C interpreter (done).
2. Agon Light and the Commander X16: the easiest new machines, with ASCII keyboards.
3. The C64 and the ZX Spectrum: the largest audiences, once the keyboard characters have a good answer.
4. The Color Computer, MSX and the BBC Micro: easy wins on existing cores.

Half of these machines have 32 or 40 columns, so designing programs for 32 columns (the small-screens study in
`experiments/small-screens/`) pays off directly in ports.
