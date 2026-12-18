# Stage: B8SMON, a minimal OS in B8Script

Read `CLAUDE.md`. Build B8SMON (Robb, 2026-12-18) in `experiments/mini-os/`: an experiment, not in `programs/` (Robb
keeps the mini-OS as an experiment for now). It joins three tested pieces into one monitor for the smallest machines:

- `programs/MON.TXT`, the memory monitor (its commands, its hex printing and reading);
- `programs/HEXLOAD.TXT`, the Intel HEX loader (its pacing notes too);
- the CompactFlash kit A in `experiments/cf-storage/` (`CFAMEM.TXT` and `CFAPORT.TXT`, with their README).

MON stays as it is, in two pages; B8SMON is a new program beside it.

## Two files

`B8SMON.TXT` for a card in the memory map (6502, 6809), `B8SMONP.TXT` for a card on I/O ports (Z80, 8080), each with
its `.B8S`. They differ only in the register words (`T`, `C`) and the port gateways; say so at the top of each.

## The commands

MON's, unchanged, plus four:

| Command | Does |
|---|---|
| `XXXX`, `XXXX.YYYY`, Return, `XXXX: hh hh`, `: hh`, `XXXXR`, `?`, `Q` | As MON |
| `L` | Load Intel HEX until the end record, as HEXLOAD |
| `XXXX<nnnn` | Read sector nnnn (hex) into the 512 bytes at XXXX |
| `XXXX>nnnn` | Write the 512 bytes at XXXX to sector nnnn |
| `XXXXG` | Run the B8Script text at XXXX (it takes over: its words replace B8SMON's, and its end is the run's end) |

A card error prints its error register. Init the card once at the start, and say if that fails.

## Letters and sharing

The pieces' letters clash (HEXLOAD's D reads a digit where MON's prints one; the CF kit's b and e are MON's
variables, and others). Choose a set without clashes and list every word and variable at the top, as MON does.
Share what can be shared, such as one hex-digit reader for MON's addresses and HEXLOAD's records. Keep the code plain
and explained; size matters, but not at the cost of clarity. Report the size; four pages (1023 bytes, with the NUL)
would be nice, if plain code allows.

## Tests

- MON's own command tests (`test_programs.py`, MON_IN and MON_OUT) still pass on B8SMON, reminder line aside.
- HEXLOAD's file loads with `L`, the memory compared.
- `<` and `>`: sectors written from memory and read back elsewhere, compared, against the card model
  (`experiments/cf-storage/cfmodel.py`), memory-mapped on `ref.py` (as `test_cf.py` does) and on the 6502 and 6809
  builds, ports on the Z80 and 8080 builds. A sector past the end prints its error.
- `G`: a short B8Script text stored with `:` (or loaded with `L`) runs.
- Peak stack depths (`stackdepth.py`), in the README.

Put the tests in `experiments/mini-os/` and reuse `test_cf.py`'s pieces rather than copying them. Test only what this
reaches (`CLAUDE.md`, rule 3): no interpreter changes, so no full run.

The pull request gives the size, the letters, a walk-through of how B8SMON works (Robb reads it to understand the
program), what was run, and anything left open.
