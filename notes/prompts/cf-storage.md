# Stage: a CompactFlash storage kit

Read `CLAUDE.md`, then `notes/storage.md`: it is the design. This stage builds and tests it, in
`experiments/cf-storage/` (an experiment until Robb decides where it goes).

1. **A Python model of the card** (`cfmodel.py`): the eight registers, BSY and DRQ, commands EFh (features 01h),
   20h and 30h, a count of 1, LBA mode, ERR and the error register for a sector past the end, and an image of
   sectors (a never-written sector reads as a fill byte).
2. **Kit A** (the hex loader and B8Script loops), as `CF.TXT` with its `.B8S`, one per register access: memory-mapped
   (6502, 6809) and ports (Z80, 8080, with the two gateways in `notes/storage.md`). Init, Read and Write as words;
   leave the letters easy to change, and say which you used.
3. **Tests:** on `ref.py` through a subclass that maps `,` and `.` at the register addresses to the model; on the
   Z80 and 8080 builds in `harness_z80.py` through `set_input_callback` and `set_output_callback`; on the 6502 and
   6809 harnesses through their memory hooks. Write several sectors, read them back, compare with the image;
   check err for a sector past the end.
4. **Kit B** (machine code for the 512 bytes): the Z80 with `INIR`/`OTIR`, the 8080 with its jump address stored
   after loading, the 6502 and the 6809 with relative branches. The same tests.
5. **Measure** each kit's size, and the clock cycles for one sector read and one written on the Z80, A against B.

Keep the code plain and explained, line by line for the machine code, as the CP/M kit's table does in
`docs/idioms.md`. Don't change the interpreters or the spec. Test only what this reaches (`CLAUDE.md`, rule 3): no
interpreter changed, so no full run.

The pull request says what was built, the sizes and timings, the letters chosen, and anything that didn't work.
