# Programs for B8S Lite (experimental)

[B8S Lite](../B8Script-interpreters/z80/lite/README.md) is an experimental 512-byte interpreter for a subset of
B8Script, for the Z80 under CP/M. Every Lite program also runs unchanged on B8Script.

These are Lite versions of programs in [`games/`](../games/) and [`programs/`](../programs/), at the same paths as
their originals, which stay as they are. Each `.TXT` is edited by hand and its `.B8S` made from it with `b8strip.py`.
Each one prints what its original prints, with the same keys, on Lite and on B8Script:
`python3 corpus.py --run`, in the interpreter's folder, checks them all. Its
[`CORPUS.md`](../B8Script-interpreters/z80/lite/CORPUS.md) says why these programs and not the others, and how each
missing command is written in Lite.

Run one on CP/M with `LITE NAME.B8S`. They are in the web player too, under "B8S Lite (experimental)".

`K` below is the word `[K0 1(;1?;:0=)]`, which waits for a key as `0?` does. "The seed" is the `32767?` that seeds
a game's random numbers from the time a key took: in Lite it counts the looks at the keyboard until a key comes.

| Program | What changed for Lite |
|---|---|
| `games/tweet140/HILO.B8S` | The seed. |
| `games/tweet140/HURKLE.B8S` | The seed, its digits counted directly; `0?` as K. |
| `games/tweet140/LANDER.B8S` | The `/;` and `/h /v /f` escapes written out; `0?` as K. At 165 bytes, it no longer fits its tweet. |
| `games/tweet140/LIGHTS14.B8S` | The console escapes as the ANSI bytes B8Script's ANSI builds send. |
| `games/tweet140/NIM.B8S` | The seed. |
| `games/tweet140/PIG.B8S` | The seed, and its value modulo 6 counted directly. |
| `games/tweet140/RPS.B8S` | The 9-byte table as a string; `^` and `~` written out; `0?` as K. |
| `games/tweet280/BLACKJCK.B8S` | The seed; the one-second pause as a count of looks at the keyboard; the random state's high byte divided by Q, a signed divide. |
| `games/tweet280/CHOMP.B8S` | The console escapes as ANSI bytes; `0?` as K. |
| `games/tweet280/HANGMN28.B8S` | The seed, and its value modulo 12 counted directly. |
| `games/tweet280/KINGDOM.B8S` | Signed divides by the word D; the year loop and N without `\`; `^` and the escapes written out; `0?` as K. |
| `games/tweet280/MASTER28.B8S` | The seed; the random state's high byte divided by D. |
| `games/tweet280/NIM357.B8S` | XOR without `\|`; the two `\` exits as flags; the 4-byte heap as a string; `0?` as K. |
| `games/tweet280/TICTAC.B8S` | `\|` as the word O; `~` written out; the win's `\` as the loop's flag; the halving of −32768 done by hand. |
| `games/tweet280/WORDY.B8S` | The seed. |
| `programs/FORM.B8S` | The console escapes as ANSI bytes; the 14 anonymous blocks as named ones. |
| `programs/HEXLOAD.B8S` | The line read (`80~?`) as the word L over an 81-byte string; `\|` as O; `^` and the escapes written out. |
| `programs/MANDEL.B8S` | The signed divide by D; the 2048-byte table past the end of the text, with the main program as a word; `\` as a flag. |
| `programs/MON.B8S` | The line read (`72~?`) as a word over a string; free memory past the end of the text; the high byte read from the cell; `\|` as O. |
| `programs/PI.B8S` | The array past the end of the text, with the main program as a word; `\|` and `\` in N written out. |
| `programs/SIEVE.B8S` | The 8191 flags past the end of the text, with the main program as a word; N without `\|` and `\`. |
| `programs/small/MANDEL31.B8S` | As MANDEL. |
| `programs/small/MON30.B8S` | As MON, with `30~?`. |
