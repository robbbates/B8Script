# Programs for B8S Lite (experimental)

[B8S Lite](../B8Script-interpreters/z80/lite/README.md) is an experimental 768-byte interpreter for a subset of
B8Script, with a line editor, for the Z80 under CP/M. Every Lite program also runs unchanged on B8Script.

These are Lite versions of programs in [`games/`](../games/) and [`programs/`](../programs/), at the same paths as
their originals, which stay as they are. Each `.TXT` is its original with only what Lite lacks written another way,
and its `.B8S` is made from it with `b8strip.py`.
Each one prints what its original prints, with the same keys, on Lite and on B8Script:
`python3 corpus.py --run`, in the interpreter's folder, checks them all. Its
[`CORPUS.md`](../B8Script-interpreters/z80/lite/CORPUS.md) says why these programs and not the others, and how each
missing command is written in Lite.

Run one on CP/M with `LITE NAME.B8S`, then G and Return. They are in the web player too, under "B8S Lite (experimental)".

Every program has its string escapes (`/;` for a new line, `/a` for a variable's value) and its `\` written out, where
it uses them. The table says that as "the escapes" and "`\`", and gives what else changed.

- **Memory past the text**: Lite has no heap (`_`), so the program uses the free memory past the end of its text, and
  its main program is a word, run last.
- **The high byte**: Lite's `/` takes no number below 0, so the high byte of a cell is read from memory.
- **ANSI codes**: Lite has no console escapes, so the program sends the codes that B8Script's ANSI builds send. It
  needs an ANSI terminal, on B8Script too.

| Program | What changed for Lite |
|---|---|
| `games/tweet140/HILO.B8S` | The escapes; `\`. |
| `games/tweet140/HURKLE.B8S` | The escapes; `\`. |
| `games/tweet140/LANDER.B8S` | The escapes. |
| `games/tweet140/LIGHTS14.B8S` | ANSI codes; `\`. |
| `games/tweet140/NIM.B8S` | The escapes; `\`. |
| `games/tweet140/PIG.B8S` | The escapes. |
| `games/tweet140/REFLEX.B8S` | The escapes; the idle event that counts the ms as a word, K, that waits for the key and counts. |
| `games/tweet140/RPS.B8S` | The escapes; memory past the text. |
| `games/tweet140/SIMON.B8S` | The escapes; ANSI codes; the high byte. |
| `games/tweet140/SKI.B8S` | The escapes; `\`; the high byte. |
| `games/tweet280/BLACKJCK.B8S` | The escapes; the high byte. |
| `games/tweet280/BRKOUT28.B8S` | The escapes; ANSI codes; memory past the text. |
| `games/tweet280/CHOMP.B8S` | The escapes; `\`; ANSI codes; memory past the text. |
| `games/tweet280/COPTER.B8S` | The escapes; `\`; the high byte. |
| `games/tweet280/HANGMN28.B8S` | The escapes; memory past the text. |
| `games/tweet280/KINGDOM.B8S` | The escapes; `\`; the high byte; a number that wraps below 0 isn't divided. |
| `games/tweet280/MASTER28.B8S` | The escapes; `\`; memory past the text; the high byte. |
| `games/tweet280/MAZE.B8S` | ANSI codes; memory past the text; the state's top four bits from the high byte. |
| `games/tweet280/NIM357.B8S` | The escapes; `\`; memory past the text. |
| `games/tweet280/REVERSE.B8S` | The escapes; `\`; memory past the text; the high byte; the idle event that stirs the random numbers as a word, K, that waits for the key and counts. |
| `games/tweet280/TICTAC.B8S` | The escapes; `\`; the halving of −32768 done by hand. |
| `games/tweet280/WORDY.B8S` | The escapes; memory past the text. |
| `programs/FORM.B8S` | The escapes; `\`; ANSI codes; memory past the text; the 14 anonymous blocks as named ones. |
| `programs/HEXLOAD.B8S` | The escapes. |
| `programs/MANDEL.B8S` | The escapes; `\`; memory past the text; the signed divide by 64 as a divide of the number's size, with its sign put back. |
| `programs/MON.B8S` | The escapes; `\`; memory past the text; the high byte. |
| `programs/PI.B8S` | The escapes; `\`; memory past the text. |
| `programs/SIEVE.B8S` | The escapes; `\`; memory past the text. |
| `programs/small/MANDEL31.B8S` | As MANDEL. |
| `programs/small/MON30.B8S` | As MON. |
