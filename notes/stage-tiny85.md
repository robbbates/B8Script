# Stage: B8Script on the ATtiny85 (the Tiny profile), with a web simulator

Repository: `robbbates/B8Script`. Work on a new branch and open a pull request when done.

## The goal

Build a B8Script interpreter for the ATtiny85 (8 KB flash, 512 bytes of SRAM, no hardware multiply, no UART), together with:

1. a flashing tool that packs programs into a flash image;
2. a reference model that gives the expected output for every test;
3. a test harness that runs the real binary in an AVR emulator;
4. a single-file web page that simulates the ATtiny85 running the real interpreter, with tools for the options below.

This is an experiment. Explore, measure and report: what worked, what didn't, the sizes and speeds, and anything that contradicts the design below. If the design turns out wrong, say so and fix it, rather than forcing it.

## Read first

- `README.md`, then `docs/b8script.md` (the spec), `docs/implementing.md` (techniques, tiers and the appendices per CPU) and `docs/benchmarks.md`.
- `B8Script-interpreters/README.md` and `B8Script-interpreters/testing/README.md`, then `testing/ref.py`, `testing/test_games.py`, `testing/test_tweets.py`, `testing/harness_6502.py` (a model for an emulator harness) and `testing/web_run.js` / `testing/test_web.py` (how the existing web player is tested).
- `web/b8script.html`: the existing web player. The new page should feel like its sibling.
- `docs/style.md` and `docs/new-program.md`, for the repository's conventions. In names people read or type, use "B8S", never "B8" alone (for example `b8s-tiny85.asm`). Byte values like $B8 are fine.

## What was measured (the design rests on this)

`B8Script-interpreters/testing/profile_tiny.py` (committed with this stage) runs every scripted test in `test_games.py` and `test_tweets.py`, plus SIEVE, PI, MANDEL and Tiny BASIC, on an instrumented `ref.py`. It records the peak data and return stacks, the heap peak, the letters used, where stores land, and where the IP runs. Re-run it first and check that these hold. They come from scripted play, not a worst case: heap peaks are reliable (games allocate at startup), and stack peaks may run a little higher in play the scripts don't reach.

- **`` ` `` is never executed** by any program (machine code or the hex loader). MON uses it but wasn't profiled.
- **`_` is used by 36 of the 49 programs.** It's the only allocator, so it must stay.
- **No program stores into its own text, no program runs code outside its text, and nothing touches the system cells.**
- **Data stack:** peak of 9 cells or fewer in 44 of the 49 programs; the deepest are TETRIS 30 and CHESS 23. **Return stack:** 15 or fewer in 47 of the 49; the deepest are TICTAC 38 and CHESS 27.
- **`n~?`:** of the programs that fit, only WUMPUS (3), MASTER28 (4) and QUBIC (8) read a line, with the lengths shown.
- **Letters are spread across the alphabet:** 22 of the 49 programs use Z or z. So cutting an interleaved table short saves nothing.
- **LIGHTK and LIGHTR14** use the cells of `a` to `y` as one array (`idioms.md` notes that the spec doesn't promise this layout).

RAM needed with the text in flash: 28 fixed bytes + the cells + 2 × return-stack peak + 2 × data-stack peak + heap peak + the line read. "Fits" means 480 bytes or fewer; up to 512 is tight.

- **Fits even with all 52 cells (30 programs):** NIM, LANDER, HILO, PIG, REFLEX, SKI, SIMON, RPS, LIGHTK, LIGHTR14, LIGHTS14, COPTER, KINGDOM, HANGMN28, NIM357, BLACKJCK, MASTER28, TICTAC, MASTER, HANGMAN, FIFTEEN, WUMPUS, TRADER, LIGHTS, CONNECT4, G2048, BREAKOUT, REVERSI (374), KLONDIKE (439), BATTLE (474).
- **Fit only with the letter map, and tightly:** QUBIC (483) and TETRIS (502).
- **Don't fit:** SUPERTRK (608), DUNGEON, PI, BRKOUT28, MAZE, TRON, DUEL, SNAKE, MINES, LIFE, ROBOTS, GREED, MANDEL, TINYBAS and SIEVE (all limited by the heap), plus CHESS and IDOL (too big even for flash).
- **With the text in RAM as well:** only the tweet games fit. That's 17 of the 18 above with all 52 cells, and TICTAC too with the letter map.

## The design: the Tiny profile

The Tiny profile departs from the spec on purpose. Write it up as `docs/tiny.md`, listing every departure and why. The departures:

- **Smaller stacks:** both stacks share one pool, with no 64-entry minimums.
- **The heap doesn't start after the text.**
- **The text is in flash, read-only, and the IP runs only from flash** (in the flash build).
- **There is no hex loader** (`` ` `` + a hex digit): a checked build stops with `X`; decide what an unchecked build does and document it. `` ` `` + any other character stays: it calls the machine code at an address in flash, which is how programs reach the native I/O library (see "I/O" below).
- **The `n~?` limit is set by free RAM,** not 127 or more.
- **The letter cells may be packed by a map.**

A program that runs at all must behave as the spec says.

**Address map.** A B8Script address is:
- 0000h–025Fh: the ATtiny85's real data space (registers, I/O and SRAM), so `@`, `,`, `!` and `.` reach the I/O registers directly. For example, `1 55. 1 56.` sets DDRB and PORTB bit 0.
- 8000h and up: flash, read-only. The text lives here.

`@`, `,` and `$` read from both regions. `!`, `.` and `^` into flash are unsafe in an unchecked build and stop with `O` (or whatever fits the error table best) in a checked build.

**RAM layout (512 bytes, 0060h–025Fh):**

```
[system cells][letter cells][heap ↑][data stack ↑ …… free …… ↓ return stack = hardware SP]
```

- **Keep the interpreter's state in registers:** the IP, TOS, the data-stack pointer, the heap top and scratch.
- **The data stack grows up, directly on top of the heap.** A program can never take the address of a stack entry, so when `_` grows or shrinks the heap, slide the data stack's contents along with it. That's a rare and small copy.
- **The return stack is the hardware stack, growing down from the top.** It needs no fixed size.
- **One collision test per character:** compare the data-stack pointer with SP. Keep a few guard bytes for interrupts and for the interpreter's own calls; measure how many are needed.
- **The `n~?` line** goes in the free gap above the data stack, and stays valid until the stack grows over it.

**Letter cells: two layouts, chosen per program.**
- **Full:** 104 bytes, A–Z then a–z, as `ref.py` lays them out.
- **Mapped:** the flashing tool lists the letters the program's text uses (outside strings, plus `/a`–`/z` escapes inside them). It stores a 52-byte table in flash, from letter to slot, and RAM holds only those cells. That costs no RAM and one LPM per letter.

A program in the corpus that does arithmetic on letter addresses (LIGHTK and LIGHTR14) must get the full layout. Let the tool take a flag for it, and detect what it can: for example, the profiler's "stray" check, run as part of the fit check.

**Two builds, as an assembly switch (`TEXT = FLASH` or `TEXT = RAM`):**
- **Flash, the main build.** One or more programs in flash, with a menu at startup when there's more than one. This is the build for the 32 programs above.
- **RAM.** The text is in SRAM and the heap starts after it, as in the spec. Programs are typed in or pasted over serial, then saved to and loaded from the 512-byte EEPROM; every program that fits is 280 bytes or less. Use the line editor's suggested standard from `implementing.md` if it fits in flash, or a simpler prompt if not, and report which.

Don't combine the two in one build: that would put an address check back into the inner loop. Note the option in the report.

**Checked and unchecked builds:** both, as for the other CPUs. Only the small tier: the base tier's 256-byte skip cache can't fit. If a cheap speed-up does fit, report it.

**Hardware:**
- 8 MHz internal oscillator by default; make the clock an equate.
- Software serial, interrupt-driven on receive, so the break-key poll and `n?` can check for a key without waiting.
- Timer0 for the millisecond clock.
- Choose the pins and the baud rate (9600 or faster if it's reliable at 8 MHz) and document them. Keep the Digispark's pins in mind: USB uses PB3 and PB4.
- The console escapes send ANSI.
- Ctrl-C breaks, as the spec says.

**I/O.** It's a microcontroller: programs must be able to use its pins. There are three layers.

1. **Raw registers.** The I/O registers are in the data space, so `@`, `,`, `!` and `.` reach them directly. Check every address against the datasheet. From memory: PINB 0036h (54), DDRB 0037h (55), PORTB 0038h (56), ADCL/ADCH 0024h/0025h (36/37), ADCSRA 0026h (38), ADMUX 0027h (39), GTCCR 004Ch, OCR1C 004Dh, OCR1A 004Eh, OCR1B 004Bh, TCCR1 0050h.
   - `@` must read the low byte first, because reading ADCL latches ADCH. Then `36@` reads all 10 ADC bits at once. Document this as a guarantee of this build.
   - Timer0 belongs to the interpreter (the millisecond clock). Timer1, the ADC and the USI belong to programs. The serial pins are the interpreter's: say what a program that writes to them gets.
2. **A kit of B8Script words** in `idioms.md`, in the same form as the existing kits: set, clear, toggle and read a pin; set a pin's mode; read the ADC; PWM on Timer1. Each needs its stack effect, its size, and one example on real pins.
3. **A native library**, called with `` ` ``. Put small AVR routines in flash, each at a fixed, published address (for example a jump table at a fixed place), with a contract in the same form as the other appendices' machine-code contracts: how arguments come from the data stack, what they may change, and what they return. Candidates, in rough order of value:
   - a wait in microseconds;
   - `tone` (Timer1);
   - servo pulses;
   - WS2812 output;
   - I2C and SPI through the USI (start, stop, write a byte, read a byte);
   - read a pulse length;
   - sleep until a pin changes or the watchdog fires.

   Write the ones that fit and report sizes. The flashing tool and the web page's cartridge builder choose which routines go into an image, and show the flash each one costs. Test each routine in the emulator (pin waveforms at the right cycle times).

**Serial pins.** By default, two wires (TX and RX), leaving three free pins, or four with RESET given up. Add a one-wire half-duplex build option that frees a pin. Measure and document what it loses: keys that arrive while it is sending, Ctrl-C included. Pick pins that keep Timer1's PWM outputs and the USI free where possible, and say which pins are free in each option.

**Assembler:** whichever builds cleanly from the command line in this environment: `avra` (Atmel syntax) or `avr-gcc`/`avr-as` from `gcc-avr` and `binutils-avr`. If a package site or any other host is blocked, stop and ask Robb, naming the hosts; he will grant access.

## Files

- `B8Script-interpreters/attiny85/b8s-tiny85.asm` and its builds in `attiny85/` (`.hex` for avrdude, plus `.bin`), named in the pattern of the other CPUs.
- `B8Script-interpreters/testing/b8s_tiny_pack.py`, the flashing tool. It:
  - takes one or more `.B8S` files and strips them if needed;
  - checks fit, by running each program's scripted tests on the reference model with the profiler, or by a stated estimate when there is no scripted test;
  - builds the letter maps and the menu;
  - writes the flash image as Intel hex, merged with the interpreter;
  - prints a RAM budget per program.
- A Tiny mode in `ref.py`, or a subclass in its own file if that keeps `ref.py` clean, that follows the Tiny profile: text in flash, the sliding data stack, the letter map, and the collision and limit errors. It gives the expected output.
- An AVR emulator, enough of the ATtiny85 to run the interpreter: the instruction set the code uses, cycle counts, SREG, the stack, LPM, the EEPROM, Timer0 (the parts used), pin-change or INT0 interrupts, and the serial pin, modelled at the byte level or bit-exactly at the stated baud rate (your choice; document it).
  - Write it once in JavaScript, so the web page and a Node test harness share the same core, and drive it from Python the way `test_web.py` drives `web_run.js`.
  - If it's clearly better, write it in Python for the harness and port it; say why.
- `testing/harness_tiny85.py` (or its equivalent) and a test script. Every program that fits runs its scripted tests from `test_games.py` and `test_tweets.py` on the real binary, and the output must match the Tiny reference byte for byte. Add the edge-case tests from `run_tests.py` that apply, the break-key tests, and for the checked build the errors that apply.
- `web/b8s-tiny85.html`: see the next section.
- Documentation:
  - `docs/tiny.md`, the profile;
  - an appendix for the ATtiny85 in `implementing.md`, in the same form as the others (memory map, stacks, heap limit, system addresses, pins, build options, the I/O contract);
  - updates to the interpreters README and to `docs/benchmarks.md`;
  - a line in the top-level README's table.

## The web page: `web/b8s-tiny85.html`

One self-contained file, like `web/b8script.html`: it works offline, on a phone too. It runs the **real assembled interpreter** in the JavaScript AVR emulator, not a reimplementation of B8Script. Embed the builds it needs, which are small.

**The simulator:**
- An ANSI terminal connected to the serial pins, so keys go in and output appears, with Ctrl-C.
- Run, pause, step a character and reset.
- A clock speed setting (1, 8, 16 MHz and unlimited), with cycles and characters per second shown.
- **A pin panel for PB0–PB5:** each pin as an LED for an output, or a clickable switch for an input, live from DDRB, PORTB and PINB, with the serial pins marked.
  - A slider on each ADC pin sets its voltage.
  - A small logic-analyser strip shows the last few milliseconds of each pin, so PWM, tone, servo and the native library's waveforms can be seen and timed.
  - Optional simulated parts on the pins, whichever are worth the effort: a WS2812 strip, a piezo for `tone`, a servo arm, an I2C device such as a small OLED or an EEPROM.

**The RAM map, live.** 512 bytes drawn as a strip or a grid, with the regions coloured: system cells, letter cells, heap, data stack, free space and return stack. It shows the high-water marks and the free bytes. Hovering over a byte shows its address and which letter or region owns it. This is the centrepiece, so make it good to watch.

**Tools:**
- **Program picker:** every game and program in the repository, with a mark for fits, tight or doesn't fit, plus pasting or typing your own.
- **Fit checker:** runs a program and reports its peaks and RAM budget, the way the flashing tool does.
- **Letter map viewer:** which letters a program uses, the full layout against the mapped one, and the bytes saved.
- **Cartridge builder:** choose several programs, see the flash use against 8 KB (counting a bootloader if one is chosen, such as Micronucleus's about 2 KB on a Digispark), and download the merged `.hex`.
- **The cartridge builder's native library list:** each routine with its flash cost, ticked in or out.
- **A few short example programs for the pins** (blink, fade with PWM, read a knob on the ADC, play a tune, drive LEDs), also added to `programs/` with their `.TXT` files.
- **Options:** the serial option (two wires or one), checked or unchecked, text in flash or RAM, full layout or mapped, the guard bytes, and the clock. Each change reloads the matching build.
- **In the RAM build:** the EEPROM shown, with save and load.

Test the page headlessly as `test_web.py` tests the existing player: load it, run a few programs, and compare the output with the reference.

## What to report at the end

- The interpreter's size for each build (checked and unchecked, flash and RAM), against these estimates: about 1.6–2.0 KB unchecked and 2.1–2.6 KB checked.
- Its speed in cycles: per character on the scripted runs, and against the other CPUs where the same run exists.
- Which programs fit, against the list above, and why any differ.
- The guard bytes needed, measured.
- Anything that didn't work, and what you'd change in the design.
- Open questions for Robb, a few at once, each short: the problem, a small table of options with their cost and gain, and a Recommendation: line.

Run the test suites for the ATtiny85 itself; the slow runs of the existing CPUs aren't needed. Commit as you go. When the pull request is ready, say plainly whether Robb should merge it.
