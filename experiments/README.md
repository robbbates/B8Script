# Experiments

Proofs of concept and studies: programs that work but aren't ready for general use, and work kept for later. They stay out of the web player and out of the test runs on every build. Each has a folder of its own.

| Program | What it is | Status |
|---|---|---|
| [`events/`](events/) | **Events, a trial**: the record of the trial that built four numbered events (`[0` error, `[1` break, `[2` end, `[3` idle) into copies of the Z80 and 6502 interpreters: the size and speed measured, checked builds measured against unchecked ones, and five programs rewritten to use them (now in the programs themselves) | Adopted (Robb, 2026-12-13): the events are in the spec and every interpreter |
| [`small-screens/`](small-screens/) | **Small screens**, a survey of how every program fits screens narrower than 80 columns (the C64's 40, the 32-column machines): each one's width, what makes it wide, a proposed fix and how hard it is, the C64 problem characters, the layouts drafted so far, and the tools that measure them | A study: nothing is changed yet. Target 32 columns |
| [`tinybas-opt/`](tinybas-opt/) `TBSPEED.B8S`, `TBSIZE.B8S` | **Tiny BASIC for speed and for size**: two rewrites of `programs/TINYBAS` that behave exactly as it does, keystroke for keystroke. TBSPEED dispatches through tables and runs BASIC about 3 times as fast; TBSIZE keeps its handlers in the keyword list and is 2,356 bytes against 3,772. The README compares all three on the Z80 and lists the tricks, kept and dropped. | Retired (Robb, 2026-12-14): no longer built or tested. Neither replaced TINYBAS: TBSPEED leaves 4,618 fewer bytes for BASIC; TBSIZE runs about 23 times as slowly |
