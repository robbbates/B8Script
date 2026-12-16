# Objects: an experiment

**The question:** B8Script won't become an object-oriented language, but are there jobs where an object style is
better than plain B8Script? And if so, what is the smallest kit that gives it? "Better" means shorter, clearer or
easier to extend, measured.

**The short answer:** the kit is two words, 22 bytes. On a dialog of six kinds of widget, the object version comes
out the same size as the plain one (1,042 bytes against 1,045), runs about 5% more characters, and is easier to read
and to extend: each kind's code sits in one place, and a new kind is added without touching any word that already
exists. The win is real but small at this size. It grows with the number of kinds and messages. The language has no
hole that needs a change; the one gap is that properties and messages are bare numbers.

**Contents**

- [The kit](#the-kit)
- [The demo: FORM, twice](#the-demo-form-twice)
- [Side by side](#side-by-side)
- [How a method finds its object](#how-a-method-finds-its-object)
- [Sharing behaviour](#sharing-behaviour)
- [Where the object style wins, and where it doesn't](#where-the-object-style-wins-and-where-it-doesnt)
- [Holes in the language](#holes-in-the-language)
- [Recommendation](#recommendation)
- [Walk-through](#walk-through)
- [Files and tests](#files-and-tests)

## The kit

An **object** is a block of cells on the heap. Cell 0 is its **kind**, and the other cells are its **properties**.
A kind is a table of **methods**: one anonymous block `[ body]` per message, in a fixed order. Sending message n to
an object runs method n of its kind, with the object at hand as **self**.

```text
"Objects kit: G P. Needs F (Tables kit) to make kinds and objects. Uses s.";
"G: ( obj n -- )  send message n to obj: s becomes obj, and its kind's method n";
"   runs in G's place, so the method's own ] returns to G's caller";
[G%:s!@%:++@{]
"P: ( n -- addr )  the address of property n of self, s";
[P:+s@+]
```

| Word | Effect | Bytes |
|---|---|---|
| `G` send | `( args obj n -- results )`: the method sees the args, and self in s | 14 |
| `P` property | `( n -- addr )`: `4P@` reads property 4 of self, `1 4P^` adds 1 to it | 8 |

Nothing else is needed. The Tables kit's `F` makes both kinds and objects, since each is just cells filled in order:

```text
[ draw] [ key] [ show] 3F n!       a kind: three methods, messages 0 1 2
n@ 4 4"Level  "3 1 9 0 8F          an object of that kind: kind, then 7 properties
o@ 1G                              send message 1 (key) to the object in o
```

**Letters.** `G` belongs to no kit, and reads as "go". `P` overlaps the CP/M kit's `P`; a program that needs both
renames one; kit letters may overlap when the kits are unlikely to be loaded together. `s` is self. IDOL's
`[G:+g@+]`, a cell of its state block, is the same idea as `P`.

## The demo: FORM, twice

`FORMP` and `FORM` are the same settings dialog (FORM now lives in [`programs/`](../../programs/), as the Objects idiom's demo; its + and − keys became l and j, in both): a name, a level, a colour, two checkboxes, a volume slider, and
OK and Cancel. Tab moves the focus mark, Esc cancels, and the widget with the focus takes the other keys. OK clears
the screen and shows every value; Cancel says so.

```
  Game settings

  > Name   [Robb......]
    Level  < 3 >
    Colour < Green >
    [x] Sound
    [ ] Hints
    Volume [#####...]

    [ OK ]  [ Cancel ]

  Tab: next   j l Space: change
  Return: press   Esc: cancel
```

Six kinds of widget, each answering three messages:

| Kind | Draw | Key | Show |
|---|---|---|---|
| text | `[Robb......]` | letters, Backspace | the text |
| number | `< 3 >` | `+` `-` change, Space steps round | the number |
| choice | `< Green >` | the number's | the name |
| checkbox | `[x] Sound` | the number's | `on` or `off` |
| slider | `[#####...]` | the number's | the number's |
| button | `[ OK ]` | Space or Return | nothing |

**Both versions keep the same records,** 8 cells per widget, and both reach a cell with `P` through s. The only
difference is how a message finds its code:

- **FORMP** keeps a kind number in cell 0, and has a word per message with a case ladder on it: `D` draws, `K`
  takes a key, `S` shows. The number, choice, checkbox and slider share their key code through a word, `J`.
- **FORM** keeps the kind's table in cell 0, and sends: `0G` draws, `1G` takes a key, `2G` shows. A kind that
  borrows a method puts the other kind's method in its table.

So the comparison is fair to plain B8Script: it gets the records and `P` too, which is most of what makes either
version readable.

## Side by side

From `python3 test_objects.py --measure`, on the `.B8S` files, over the seven scripted sessions:

| Program | Bytes | Characters run | Data stack | Return stack |
|---|---|---|---|---|
| FORMP.B8S | 1,045 | 40,934 | 19 | 9 |
| FORM.B8S | 1,042 | 42,824 | 19 | 8 |

**Size: a tie.** The object version spends bytes on the kit (22), the kinds' variables and `n@2+@` for each
borrowed method; the plain one spends them on the ladders and the per-case `:n-\ ;`.

**Speed: objects lose about 5%.** A send costs the same wherever the kind is; a ladder costs more for each case
before the one that matches:

| Dispatch | Characters run, from the call to the code |
|---|---|
| Plain case ladder, case 1 of 6 | 8 |
| Case 2, 3, 4 | 12, 16, 20 |
| Case 5, and the default | 24 |
| Send, `G` | 17 |
| A word call, for scale | 2 |

So a send beats a ladder from the third case on. FORMP's commonest cases come first (the text, then the number), so
its ladders are cheap here. Most of the time in both goes into drawing, which is the same code.

**Adding a kind.** The slider was added to both after the other five worked, as its own commit:

| | FORMP | FORM |
|---|---|---|
| Bytes added | 78 | 87 |
| Words changed | `D`, a case for the slider's drawing | none |
| What was added | one case line | a table: its draw method, and the number's key and show borrowed |

FORMP got off lightly: the slider keys and shows as a number does, and the number happened to be the default case
of `K` and `S`, so only `D` changed. A kind that keys or shows its own way would change all three ladders, each in
the right place in its order; in FORM it is three methods in a new table, and no existing word changes.

**How each reads.** Here is the number widget in each. In FORM it is one paragraph:

```text
"Number: a value from its lowest to its highest";
[ 3P@$ "< "$ 4P@# " >"$]
[ :43=( ; 4P@6P@<( 1 4P^; 0) 0)( ... ]
[ 3P@$ 4P@# L]
3F n!
```

In FORMP it is a case in `D`, the default of `K` (which calls `J`), the word `J`, and the default of `S`: four
places, found by the kind number 1. Reading FORM, a kind is a unit you can read, copy or delete; reading FORMP,
a message is the unit, and a kind is spread across every message.

## How a method finds its object

Two ways were tried, and a third for safety:

| Way | Send | Characters run per send | A property | The number's key method |
|---|---|---|---|---|
| **Self in s** (FORM) | `[G%:s!@%:++@{]`, 14 bytes | 17 | `4P@` | 83 bytes |
| **On the stack** | `[G:+{:@}+@{]`, 12 bytes | 16 | `:8+@`, keeping a copy | 111 bytes |
| **Self in s, put back** | `[GsV%:s!@%:++@{]`, 16 bytes, needs the Locals kit's `V` | 34 | `4P@` | 83 bytes |

**On the stack** costs nothing to send, but every method has to keep the object under its arguments, copy it
before each property and drop it at the end. A one-line draw method is fine that way; anything with a branch
isn't. The number's key method, the same job both ways:

```text
[ :43=( ; 4P@6P@<( 1 4P^; 0) 0)(
  :45-\ ; 4P@5P@>( 1~4P^; 0) 0)(
  :32-\ ; 1 4P^ 6P@>( 5P@4P! 0) 0)(
       ; 0)]
```

```text
[ %:43=( ; :8+@{:12+@}%<( :8+1%^; 0) 0)(
  :45-\ ; :8+@{:10+@}%>( :8+1~%^; 0) 0)(
  :32-\ ; :8+1%^{:12+@}<( :10+@{:}%8+! 0) 0)(
       ; 0);]
```

**Self in s** is a global variable, so a method that sends to another object finds s changed when that send
returns. FORM never does that: a method draws or keys only its own widget. A program whose objects send to each
other (a window drawing its children, say) uses the safe send: the Locals kit's `V` makes s local to `G`, so it is
put back however the method returns. That doubles the cost of a send. The rule for the plain `G`: **after a method
sends, it has no self**, so read what it needs first.

`4P@` runs 10 characters against 6 for `s@8+@` written out, so a hot method can write the offset out.

## Sharing behaviour

Robb's idea: an object "has the same properties as" another and borrows from it, with no inheritance chain, so
properties can't clash. FORM does exactly that:

- **The same properties.** Every widget has the same eight cells, so the choice, the checkbox and the slider are
  numbers as far as the number's methods can tell.
- **Borrowing by copy.** A kind's table is built from its own methods and other kinds' methods, named by slot:
  `n@2+@` is the number's key method (slot 1). The choice's table is its own draw, the number's key and its own
  show. Nothing is searched at run time, and nothing clashes: each borrow is written where it happens.

The other way is a **chain**: cell 0 of a kind's table points at the kind it inherits from, a 0 in a slot means "ask
that kind", and the send walks up until it finds a method:

```text
[G%:s!@%:+2+%1({:}%{:}%+@:(%;%;0 0)(;@1 0)){]
```

| Sharing | Send | Characters run per send | A borrowed slot | Changes later |
|---|---|---|---|---|
| **Copy** (FORM) | 14 bytes | 17 | `n@2+@`, 5 bytes | a method changed in a kind's table after the borrow isn't seen by the borrower |
| **Chain** | 45 bytes | 41, and 19 more for each kind it climbs | `0`, 1 byte, plus a parent cell per kind | seen at once |

The chain only pays when kinds are many and borrow most of their slots, or when methods change while the program
runs. Neither happens in FORM, nor in any program in the corpus. Copy is smaller, faster and easier to follow: the
table says which method runs.

## Where the object style wins, and where it doesn't

**It wins when:**

- **There are many kinds, each acting its own way,** and especially when more kinds may come. A kind is one unit:
  added, read or removed in one place, and no existing word changes. A program could even take kinds from a pasted
  library of them, which a ladder can't.
- **There are many messages.** A ladder per message repeats every kind's case in every message; a table doesn't.
- **The dispatch has more than about three cases,** where a send is also faster.

**It doesn't when:**

- **The kinds are few or alike.** Two or three kinds read better as `flag( ... 0)( ... 0)`.
- **Letters are short.** Each kind takes a variable for its table (FORM's x, n, c, k, b and v), where a kind number
  takes none. A program near the 26-variable limit keeps the kinds in one table instead, `n@kinds@:++@`.
- **Speed matters more than layout.** Every send is 17 characters, plus 10 for each `4P@` in place of 6.
- **Objects send to each other,** unless the safe send's cost is paid.

The records and `P` help both styles. Most programs with one kind of thing (DUNGEON's monsters, IDOL's state)
already get what they need from a block of numbered cells, with no methods at all.

## Holes in the language

**None that needs a change.** Everything the kit does is anonymous blocks, `{]` as a tail call, and `@`: the parts
were already in the language. The send works as a tail call because `]` jumps to whatever is on top of the return
stack, so the method's own `]` goes straight back to the sender.

**One gap: names for numbers.** Properties (`4P@`) and messages (`1G`) are bare numbers, and a reader learns what 4
is from a comment. FORMP has the same gap with its kind numbers (`:3-\`) and record cells, so it is not new with
objects, but objects use more numbers.

| Option | Gain | Cost |
|---|---|---|
| Comments, as now | Nothing to build | The reader looks numbers up |
| A variable per name, `4v!`, then `v@P@` | Reads by name in the source | A letter per name and 2 more characters per use; 26 letters run out fast |
| The pretty-printer's `.SYM` names the numbers before `P` and `G` (`4P@` listed as `value@`) | Names in the listing; no change to the language or the programs | A change to `b8pretty.py` and the `.SYM` format; the source still says 4 |
| Named constants in the language | Names everywhere | A language change, and the names still come from 26 letters |

Recommendation: leave the language alone, and if the gap bites, give the `.SYM` names for numbers after a word.

**Not holes, but worth knowing:** `{]` runs a code address only as a tail call; anywhere else it takes the eval word
`[X{]`. And self in a variable is lost across a nested send, which the safe send fixes at twice the cost.

## Recommendation

Recommendation: **put it in idioms.md as an idiom, not as a lettered kit.** A short entry under "Words and code as
data": the send and `P`, a kind made with `F`, borrowing by copy, the rule that a method has no self after it sends,
and when it pays (many kinds, or more to come). Keep FORMP and FORM here as the measurement. It closes the "Code as
values" row in `notes/rethink.md`: the kit takes code as values as far as programs here need. It goes into
idioms.md only on Robb's word.

The other choices: keep it as an experiment only (it stays findable here, but a reader of idioms.md won't meet it),
or drop it (the measurements say it isn't worse, so there is no reason to).

## Walk-through

How FORM sends a key to the Level widget, and how that method reaches its object.

**Making a kind.** Three anonymous blocks push their addresses, and `3F` stores them in a new table of three cells:

```text
[ ...draw... ] [ ...key... ] [ ...show... ] 3F n!
```

n now holds the number kind's table: cell 0 is the draw method's address, cell 1 the key's, cell 2 the show's.

**Making an object.** `8F` stores eight values: the kind first, then the properties.

```text
n@ 4 4"Level  "3 1 9 0 8F
```

That is a number widget at row 4, column 4, labelled "Level", with value 3, lowest 1 and highest 9. Its address goes
into the widget list t.

**Sending a message.** Robb presses `+` (43) while Level has the focus. The main loop runs `f@W 1G`: the key, the
widget w, and message 1. Inside G, `[G%:s!@%:++@{]`:

| Step | Data stack (top on the right) | Return stack | What happened |
|---|---|---|---|
| Called | `43 w 1` | `back` | back is the main loop, after `1G` |
| `%` | `43 1 w` | `back` | |
| `:s!` | `43 1 w` | `back` | **s is now w: self** |
| `@` | `43 1 n` | `back` | cell 0 of w: its kind's table |
| `%:+` | `43 n 2` | `back` | the message number made a cell offset |
| `+@` | `43 key` | `back` | cell 1 of the table: the key method's address |
| `{` | `43` | `back key` | |
| `]` | `43` | `back` | jumps to the key method |

The method starts with 43 on the stack, as if the main loop had called it directly. Its own `]` returns to back.

**How the method reaches its object.** Through s, with `P`. `[P:+s@+]` turns a property number into an address:
`4P` is s + 8, the value. So the number's key method reads:

```text
:43=( ; 4P@6P@<( 1 4P^; 0) 0)(
```

If the key is `+`: drop it, and if the value (4) is below the highest (6), add 1 to the value. The method never
names the widget: it works on whichever object s holds, so the same method serves every number widget.

**How the sharing works.** The choice kind's table is built from its own methods and one of the number's:

```text
[ ...choice draw... ]
n@2+@
[ ...choice show... ]
3F c!
```

`n@2+@` fetches cell 1 of the number's table, the number's key method, and it becomes cell 1 of the choice's table.
Pressing `+` on Colour sends message 1 to the choice widget, G finds the number's key method there, and that method
adds 1 to property 4 of s, which is the choice widget. The method can't tell the difference, because a choice has
the same properties as a number: only its drawing differs (it prints names, 5 characters each, from property 7).
The checkbox borrows the same method, with lowest 0 and highest 1, so Space toggles it; the slider borrows the key
and the show too.

## Files and tests

| File | What it is |
|---|---|
| `FORMP.TXT`, `FORMP.B8S` | The dialog written plainly: kind numbers and case ladders |
| `FORM.TXT`, `FORM.B8S` | The same dialog with the Objects kit |
| `test_objects.py` | The tests, and with `--measure` every figure in this README |

```
python3 experiments/objects/test_objects.py
python3 experiments/objects/test_objects.py --measure
python3 B8Script-interpreters/testing/ref.py experiments/objects/FORM.B8S "Robb\t+\t\r"
```

The tests type seven scripted sessions at both programs, as `.TXT` and `.B8S`, on a checked `ref.py`: all four must
print exactly the same, end without an error, and show what each session expects. Each `.B8S` must be its `.TXT`
stripped. Each variant of the kit above runs a small program of its own (nested sends, borrowing, the chain), and
every kit word and sample method in this README is checked against the test's copy. The stack depths are measured
over the same sessions, as `stackdepth.py` measures the corpus.
