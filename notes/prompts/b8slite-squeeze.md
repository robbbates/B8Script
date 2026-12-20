# Stage: squeeze B8S Lite to 512 bytes

Model: Fable, medium effort. Keep the session cheap: build, test, squeeze, report. Nothing else.

Work in `experiments/b8slite/`. Read its README.md first. Set up with `npm i -g asm80` and
`pip install z80 --break-system-packages`, then check that `bash build.sh && python3 tests.py` gives
528 bytes and `bad: 0`.

**Task:** squeeze `lite.asm` to 512 bytes or less without changing what any command does.

1. After every change, run `bash build.sh && python3 tests.py`. Every test must pass and both layout checks must
   print ok. Nothing else needs running: Lite is not part of the interpreter test runs.
2. Plain code. Every trick gets a comment explaining it in plain words, so a reader who knows the Z80 can follow
   it. No unexplained cleverness.
3. Don't add, remove or change commands. Don't add tests, docs or tools beyond what a squeeze needs.
4. Keep it short: no broad searches, no long reports. Commit, update the size in the README (and in
   `experiments/README.md`), and open a pull request. Its body gives the final size and a table of each squeeze
   with the bytes it saved. If 512 can't be reached, stop and say how close it got.
   Delete this prompt in the same pull request.

Ideas to try first: putting TABLE in the same page as the handlers it points to (then `next` needs only one
`LD D`); jumping into shared endings (`POP HL / JP (IX)` is `h_drop`); return-stack push and pop routines shared by
`{ } ] (` and words; the loader's two BDOS calls.
