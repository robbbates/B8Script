# IDOL on 32 columns: the design

A design stage. Opus high. It changes no program: it lays out the choices for Robb.

IDOL (`games/IDOL.TXT`, 13,503 bytes of `.B8S`; overview `docs/programs/IDOL.md`) is 80 × 24: a 56-wide star map, a
21-wide panel and an 80-wide status line. Fitting it to 32 × 24 is decided for after 1.0
(`experiments/small-screens/README.md`). Every jump range and distance is in map units, so a smaller map changes the
game's balance: the survey asks for a design first.

**Write** `experiments/small-screens/IDOL.md` with:

1. What on the screen depends on the map's size, and what in the rules does (jump ranges, fuel, distances, events).
2. Two or three layouts for 32 × 24, each drawn as a mock screen (the map, the panel, the status), with what it costs
   in code and what it changes in play. Include at least: a smaller map with the rules rescaled; the same map in
   map units shown through a scrolling 30-wide window; and a copy in `games/small/` versus changing IDOL in place
   (IDOL.TXT's size counts).
3. A table of the options (gain, cost) and "Recommendation:".

Measure what you can with `ref.py` and the survey tools; prototype only as far as a mock-up needs. Nothing else
changes. Handoff as CLAUDE.md, rule 6.
