#!/bin/bash
# build_ev.sh [OUTDIR]: assemble every build of the events trial's copies, with
# the repository's build.sh, into OUTDIR (B8Script-interpreters/testing/out-ev):
#   z80/   b8s-z80-ev-{small,base}-{gen,cpm}[-chk]      (8 builds)
#   6502/  b8s-6502-ev-{small,base}-gen[-chk]           (4 builds)
#          b8s-6502-zp-ev-{small,base}-gen[-chk]        (4 builds)
# Then: python3 test_events.py OUTDIR
here=$(cd "$(dirname "$0")" && pwd)
t=$here/../../B8Script-interpreters/testing
out=$(realpath -m "${1:-$t/out-ev}")
cd "$t" || exit 1
for s in 0 1; do
  SPEED=$s ./build.sh Z80 "$here/b8s-z80-ev.asm" "$out/z80"
  SPEED=$s VARIANTS=$'0 0\n0 1' ./build.sh C6502 "$here/b8s-6502-ev.asm" "$out/6502"
  SPEED=$s VARIANTS=$'0 0\n0 1' ./build.sh C6502 "$here/b8s-6502-zp-ev.asm" "$out/6502"
done
