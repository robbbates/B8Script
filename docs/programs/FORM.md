# How FORM works

[`programs/FORM.TXT`](../../programs/FORM.TXT) has the words; this is the view from above. The idiom it uses is
*Objects* in [idioms.md](../idioms.md#objects).

FORM is a settings dialog with six kinds of widget: a text field, a number, a choice, checkboxes, a slider and
buttons. Each draws itself, takes keys and reports itself in its own way. Written plainly
([`experiments/objects/FORMP`](../../experiments/objects/)), every job is a case ladder over the kinds. Written with
objects, each kind carries its own code.

## Objects and kinds

An **object** is a block of cells on the heap. Cell 0 is its **kind**; the rest are its **properties**, by number:
1 row, 2 column, 3 label, 4 value, 5 lowest, 6 highest, 7 extra. All eight widgets are made with the Tables kit's F:
`n@ 4 4"Level  "3 1 9 0 8F` is a number widget at row 4, column 4, labelled Level, value 3, from 1 to 9.

A **kind** is a table of methods, an anonymous block per message (0 draw, 1 key, 2 show): `[ draw...] [ key...]
[ show...] 3F n!`. Each `[ ...]` leaves its body's address, and `3F` packs the three into a table.

## Two words

- **G sends a message,** `( obj n -- )`: `[G%:s!@%:++@{]`. It sets s, self, to the object, fetches its kind from cell
  0, finds method n in it at kind + 2n, pushes that address with `{`, and its own `]` jumps there. So the method runs
  in G's place, and the method's own `]` returns straight to G's caller.
- **P gives the address of a property of self:** `[P:+s@+]`, s + 2n. `4P@` reads self's value, `1 4P^` adds 1 to it.

## Sharing by copying

`[ choice's draw] n@2+@ [ choice's show] 3F c!`: `n@2+@` is cell 1 of the number kind's table, its key method, and
the choice kind simply puts the same address in its own table. Nothing is searched while it runs. The slider borrows
two methods this way. It works because every widget keeps the same property in the same cell: a kind "has the same
properties as" another.

## The main loop

Tab moves the focus mark on, Esc cancels, and any other key goes to the widget with the focus: `f@W 1G f@W D`, which
sends the key as message 1 and then redraws the widget with message 0. In the name, letters type; on the others, l
and j change the value and Space steps it round.

## What the comparison found

The same size as the plain version, about 5% slower because every send goes through G, and a new kind of widget (the
slider) went in without editing a single existing word. Sharing by copy beat an inheritance chain, which made the send
45 bytes and costs time for every level it climbs.
