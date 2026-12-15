# How EVENTS works

[`programs/EVENTS.TXT`](../../programs/EVENTS.TXT) has the words, written to be read; this is the view from above.

EVENTS is a tour of B8Script's four events, a stop each. The stops are the words A, B and C, and C calls D, the last.
K waits for a key, R clears rows 11 to 18, and Y waits for y or n.

## The end event comes first

`0s! [2 "/|/;/;Goodbye from EVENTS, at stop /s of 4./;"$]` is defined before anything else runs. `[2` runs however
the program ends: at the end of its text, after a no at Ctrl-C, after two quick Ctrl-Cs, or after an error that
stops it. It shows the cursor again and reads s to say where the tour was: events see the program's variables.

The checked-build flag is read next, `0_2+@1&c!`, before anything allocates, since an allocation can overwrite that
cell.

## Stop 1: idle, `[3`

It defines `[3` to add 1 to n and redraw the count, then just waits with `0?`. While it waits, `[3` runs about once
a millisecond, so the number climbs: the wait is never idle. After the key, `[3]` switches it off, so a later `0?`
doesn't count.

## Stop 2: break, `[1`

Ctrl-C runs `[1` instead of stopping. It counts the press, asks "Continue? (y/n)", and leaves Y's answer as its flag:
true carries on, 0 ends the program (and `[2` says goodbye). Two quick Ctrl-Cs always stop it, whatever `[1` says:
that is the interpreter's own rule, so a broken `[1` can never trap you. `[1` stays set for the rest of the tour.

## Stop 3: error, `[0`

The three deliberate mistakes are one word, M, a case ladder on m: divide by zero, a drop from an empty stack, and a
call to Q, which is never defined. On a mistake a checked build clears both stacks, pushes the place and the letter,
and runs `[0`. The handler prints the letter, then `,'` prints the very character that failed, fetched from the
address it was given. Then it counts the mistake and calls M again for the next one, rather than returning: its `]`
would return into code whose stacks are gone. After the third it clears `[0` and calls D. `[0` stays set after it
runs, which is why one definition catches all three.

On an unchecked build `[0` never runs, so this stop says so and skips the mistakes rather than make them.

## Stop 4: end, `[2`

It explains `[2`, waits for a key, and the program ends: the `[2` defined at the start is the demonstration.
