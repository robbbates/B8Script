# Stage: NIBBLE, a Pac-Man-style maze game

Repository: `robbbates/B8Script`. Work on the branch `nibble` (this file is on it), and open a pull request when it's done and tested.

Follow `docs/new-program.md` for everything it covers: what to read, the gotchas, files and names, testing, and wiring the program in. The exceptions:

- **The design below is settled,** apart from the maze. Before writing code, show me the maze as it will look on screen (the 2-column layout below) and wait for my OK. Settle every other open detail yourself, and list those choices in the PR.
- **Test only this game.** Run `test_games.py NIBBLE`, not the whole list. On the real interpreters, build and `gamecheck.py` the Z80 and Windows folders only, and only for NIBBLE. Don't run other games' tests or the 6502 and 6809 runs.
- **Open the PR yourself** when you're done.

Size target: about 2,000 bytes for `NIBBLE.B8S`. Speed matters as much as size: it must play smoothly on a 4 MHz Z80 base build. Keep the frame loop, the ghost step and the drawing words free of comments, as BREAKOUT does.

## What it is

A Pac-Man-style game for an 80 × 24 terminal: eat every dot in the maze while four ghosts hunt you. Eating a pill turns the ghosts blue for a while, and you can eat them. It's a full-size game, so it goes in `games/` as `NIBBLE.TXT` and `NIBBLE.B8S`.

## Characters

| Thing | Character |
|---|---|
| Wall | `#` |
| Dot | `-` |
| Pill (power pellet) | `*` |
| Nibble (the player) | `C` and `O` alternating as he moves (67 + 12 × (step & 1)) |
| Ghost | `@` |
| Frightened ghost | `"` (remember that a `"` in a string is written `/"`, or print it with `34'`) |
| Ghost going home after being eaten | your choice, something small such as `:` |
| Ghost-house door | `=`. Ghosts pass through it; Nibble can't |

## Screen: two columns per cell, dots centred

The maze is about 28 cells wide and 21 tall, and it's left-right symmetric. Each cell is drawn at screen column 2x. The column between two cells, 2x + 1, is a `#` only when both cells beside it are walls, and a space otherwise. So walls join up into solid lines, and a dot or a character always sits centred in its gap: a wall, a dot and a wall read `# - #`. The between-columns never change after the maze is drawn. Everything that moves is drawn only on the cell columns.

The maze takes about 55 columns. The panel goes on the right: title, score, lives, level and the keys. Use the remaining lines (above or below the maze) for READY, GAME OVER and similar messages.

**Maze data:** store the left half as 14-character strings, one per row, and mirror it into the full board. Use one byte per cell on the heap: wall, empty, dot, pill or door. The board is also how a ghost leaving a cell redraws what was under it. The four pills go near the corners. Include a tunnel row whose ends wrap around, and a ghost house in the middle with the door on top. Count the dots when the board is built. The level is over when the count reaches 0.

## Keys: i j k l

`i` is up, `j` left, `k` down, `l` right. Use the arrow-key idiom from `docs/idioms.md` (`3&` on the key, then a 4-character step string with a bias). The low two bits of l i j k are 0 1 2 3, so a direction is a number 0–3, and its reverse is (d + 2) & 3. For a 28-wide board the steps for 0–3 are +1, −28, −1, +28. Check `q` before the `3&`, since every key lands on some direction. `q` quits.

A key is held as Nibble's *next* turn, and it's taken as soon as the way opens, as in the arcade. Nibble keeps going in his current direction until a wall stops him.

## Ghosts

All four share one step. At each cell, a ghost finds its exits: not a wall, and never straight back the way it came. Through the door only when leaving the house or going home as eyes. With one exit, it takes it. At a junction, it applies its own rule. A ghost's rule picks a **target cell**, and the ghost takes the exit closest to that target. Break ties in the fixed order up, left, down, right.

Distance is the across distance plus the down distance (no multiplies). Keep x and y wherever that saves a divide in the hot loop.

| Ghost | Colour | Rule at a junction (chase mode) |
|---|---|---|
| Blinky | red | Target Nibble's cell |
| Pinky | magenta | Target 4 cells ahead of Nibble, in the direction he's moving |
| Inky | cyan | Half the time Blinky's rule, half the time a random exit |
| Clyde | yellow | Target Nibble while more than 8 cells away (across plus down); closer than that, target his own corner |

**Modes, shared by all four:**

- **Scatter:** each ghost targets its own corner. It alternates with chase on a timer, with longer chase spells at higher levels. When a mode changes, each ghost reverses once.
- **Frightened:** after a pill, every ghost reverses, turns `"`, picks a random exit at each junction, and moves slower. It flashes `@`/`"` near the end. Eating one scores 200, 400, 800 and 1600 in a row. An eaten ghost goes home to the house as eyes, fast, then comes out again.
- **The house:** ghosts leave one at a time, released by a timer or by the dots eaten (your choice).

If the ghost logic is going well over budget, drop scatter mode first and say so in the PR. Keep the four junction rules.

**Colour is optional.** Send the colours with `/[` (Esc) and SGR codes such as `/[[31m`. Keep all the colour on or off from one line near the top, with a comment, as the games do with the hide-cursor line, so it can be deleted for a terminal without colour. Put the colours back to normal (`/[[0m`) at the end. The web player ignores colour codes, so there all ghosts are plain `@`.

## Play

- Three lives, plus a bonus life at 10,000.
- Scores: 10 a dot, 50 a pill, ghosts as above. A fruit worth 100 × level appears under the house twice a level, if the bytes allow.
- A level is cleared when every dot and pill is eaten. The board refills, and ghosts get faster and stay frightened for less time each level.
- When a ghost catches Nibble, he loses a life and everyone goes back to their starting places. The dots stay as they are.
- Frames come from the timed key wait (`20?` or similar). Nibble moves every n frames and the ghosts every m frames, both set by the level.
- Random numbers come from the Random kit, seeded by the key wait at the start.

## Tests (in test_games.py)

At least: Nibble eats some dots and the score shows it; Nibble dies to a ghost and the lives drop; a pill makes a ghost edible and eating it scores 200; game over after three lives; `q` quits. Real-time tests use NUL keys as empty frames, as BREAKOUT's do.

## Wire it in

Do everything that `docs/new-program.md` lists. The web player's KEYS entry is i j k l and q.
