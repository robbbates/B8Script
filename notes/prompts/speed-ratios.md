# Re-measure the speed ratios in benchmarks.md

Mechanical. Sonnet high. **Run after the ROBOTS fitting stage has landed** (ROBOTS is one of the eight runs).

`docs/benchmarks.md` says its speed ratios are not re-measured since PR 54 (`^`/`~`) and PR 53 (the case ladder).
Re-measure them with `bench.py` on every build it covers, update the tables and the text around them, and remove the
note that they are stale. Say in the handoff which numbers moved by more than 2%.

While there: re-measure the C core's sizes in `docs/implementing.md` (x86-64 `-Os` and `-O2`, and the ARM Cortex-M0+
with `arm-none-eabi-gcc -Os -mthumb` if the toolchain installs), and update them if they changed.

No interpreter or program changes. Testing: only what the measuring itself runs. If a site the tools need is blocked,
ask Robb, naming the hosts.

Handoff as CLAUDE.md, rule 6, and a line on whether the PR is ready to merge.
