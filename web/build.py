"""Builds b8script.html, the web player: template.html with b8s.js and every program
in games/ (with tweet140/ and tweet280/) and programs/ (with small/) put inside it, and B8S Lite (lite.js,
LITE.COM and every program in lite/), so that the one file works on its own, opened from disk or from any web server.

usage: build.py            write b8script.html
       build.py --check    only check that b8script.html is up to date

Each program's line of help comes from the tables in games/README.md and
programs/README.md: the bold name, what it is, and how to play. Each program's
NAME.TXT, its commented source, goes in too, for the Source button. The CP/M
programs in programs/cpm/ are left out, as machine code can't run here.

The page's Lite mode has a list of its own: whatever is in lite/, Lite versions of programs
in games/ and programs/ at the same paths. Each one takes its original's group, tagline (with
"(Lite)", unless TAG gives it one), help and keys, then its line from the table in
lite/README.md. A new program in lite/ needs nothing here. LITE.COM goes in from
B8Script-interpreters/z80/lite/, as built there."""
import os, re, sys, json, html, base64

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'b8script.html')

# (group in the menu, folder, README section that describes it, or None)
GROUPS = [
    ('Programs', 'programs', ('programs/README.md', None)),
    ('Programs for small screens', 'programs/small', ('programs/README.md', '## Small screens')),
    ('Games', 'games', ('games/README.md', '## Full-size games')),
    ('Tiny games: 140 characters', 'games/tweet140', ('games/README.md', '### `tweet140/`')),
    ('Tiny games: 280 characters', 'games/tweet280', ('games/README.md', '### `tweet280/`')),
]
LITE = 'lite'                            # the folder of the Lite mode's programs
LITECOM = os.path.join('B8Script-interpreters', 'z80', 'lite', 'LITE.COM')
# The menu lists each group's programs in alphabetical order, these first
FIRST = ['programs/TINYBAS.B8S']
# where the README says more than a line can
HOW = {'programs/B8SCALC.B8S': 'i j k l move, Return edits the cell, /H is the help, /Q quits. A cell that starts '
                               'with " is a label; anything else is a formula, such as A1 A2+ or 1 5 0 S (A1 to A5 added). '
                               'Keep Checked on. To load a saved sheet, type /L and paste it.',
       'programs/MON.B8S': 'XXXX shows 16 bytes, Return the next 16, XXXX.YYYY a range, XXXX: hh hh '
                           'stores bytes, ? is the help, Q quits. XXXXR (machine code) can\'t run here.',
       'programs/small/MON30.B8S': 'XXXX shows 8 bytes, Return the next 8, XXXX.YYYY a range, XXXX: hh hh '
                                   'stores bytes, ? is the help, Q quits. XXXXR (machine code) can\'t run here.',
       # Lite mode has a Z80 of a sort
       'lite/programs/MON.B8S': 'XXXX shows 16 bytes, Return the next 16, XXXX.YYYY a range, XXXX: hh hh '
                                'stores bytes, ? is the help, Q quits. XXXXR runs machine code, but only with the '
                                'Z80 instructions that LITE.COM uses.',
       'lite/programs/small/MON30.B8S': 'XXXX shows 8 bytes, Return the next 8, XXXX.YYYY a range, XXXX: hh hh '
                                        'stores bytes, ? is the help, Q quits. XXXXR runs machine code, but only with '
                                        'the Z80 instructions that LITE.COM uses.'}

# Each program's own keys, for the on-screen pad: (left side, right side), each a list of
# rows; a key is a character, or Spc, Ret, Bs, Tab, Esc or Dot (the . key), and . is a gap. Rows follow the
# program's layout (w a s d as a cross, TICTAC's 1-9 as its board). Programs that need
# typing use the phone's keyboard as well.
DIGITS = ['7 8 9', '4 5 6', '1 2 3', 'Bs 0 Ret']
KEYS = {
    'programs/B8SCALC.B8S': (['. i .', 'j k l'], ['/ Ret', '. Bs']),
    'programs/EVENTS.B8S': ([], ['y n', 'Spc']),
    'programs/FORM.B8S': ([], ['Tab j l', 'Spc Ret', 'Esc Bs']),
    'programs/MON.B8S': ([], ['Ret']),
    'programs/small/MON30.B8S': ([], ['Ret']),
    'programs/PI.B8S': ([], DIGITS),
    'programs/SIEVE.B8S': ([], DIGITS),
    'programs/TINYBAS.B8S': ([], ['Ret']),
    'games/BATTLE.B8S': (['. w .', 'a s d'], ['t r', 'Spc q']),
    'games/BREAKOUT.B8S': ([', Dot'], ['Spc', 'q']),
    'games/CHESS.B8S': (['a b c d', 'e f g h', 'y n q'], ['1 2 3 4', '5 6 7 8', 'Bs Ret']),
    'games/CONNECT4.B8S': (['1 2', '3 4'], ['5 6', '7 y']),
    'games/DUNGEON.B8S': (['. w .', 'a s d'], ['p', 'q', 'y n']),
    'games/FIFTEEN.B8S': (['. w .', 'a s d'], ['q']),
    'games/G2048.B8S': (['. w .', 'a s d'], ['q']),
    'games/GREED.B8S': (['q w e', 'a . d', 'z x c'], ['3 7', 'h Q', 'y n']),
    'games/HANGMAN.B8S': ([], ['y n']),
    'games/IDOL.B8S': (['c m y', 'k l f', 'r t v'], ['w ?', 's q', 'b x', 'Ret n']),
    'games/INVADERS.B8S': ([', Dot'], ['Spc', '1 2 3', '4 5 6']),
    'games/KLONDIKE.B8S': (['1 2', '3 4', '5 6', '7 .'], ['d w f', 'h q']),
    'games/LIFE.B8S': ([], ['Spc']),
    'games/LIGHTS.B8S': (['. w .', 'a s d'], ['Spc', 'n q']),
    'games/MASTER.B8S': (['y', 'n'], ['1 2 3', '4 5 6', 'Bs . Ret']),
    'games/MAZE3D.B8S': (['. i .', 'j k l'], ['1 2 3', '4 5', 'y n q']),
    'games/MINES.B8S': (['. w .', 'a s d'], ['Spc f', 'q']),
    'games/NIBBLE.B8S': (['. i .', 'j k l'], ['1 2 3', '4 5', 'y n q']),
    'games/QUBIC.B8S': ([], ['1 2', '3 4', 'Bs Ret']),
    'games/REVERSI.B8S': (['. w .', 'a s d'], ['Spc m', 'q']),
    'games/ROBOTS.B8S': (['q w e', 'a s d', 'z x c'], ['Spc t', 'Q']),
    'games/SUPERTRK.B8S': (['m j l', 'g p t', 'z h q', 'y n .'], DIGITS),
    'games/TETRIS.B8S': (['. w .', 'a s d'], ['Spc', 'q']),
    'games/MERCHANT.B8S': (['b s', 'f t', 'q .', 'y n'], DIGITS),
    'games/WUMPUS.B8S': (['m', 's'], DIGITS),
}
d = 'games/tweet140'
KEYS.update({
    d + '/HILO.B8S': ([], DIGITS),
    d + '/HURKLE.B8S': ([], ['7 8 9', '4 5 6', '1 2 3', '. 0 .']),
    d + '/LANDER.B8S': ([], ['7 8 9', '4 5 6', '1 2 3', '. 0 .']),
    d + '/LIGHTS14.B8S': (['a b c d e', 'f g h i j', 'k l m n o', 'p q r s t', 'u v w x y'], []),
    d + '/NIM.B8S': ([], ['1 2 3']),
    d + '/PIG.B8S': (['Spc'], ['h']),
    d + '/REFLEX.B8S': ([], ['Spc']),
    d + '/RPS.B8S': ([], ['1 2 3']),
    d + '/SIMON.B8S': ([], ['1 2 3 4', '5 6 7 8']),
    d + '/SKI.B8S': ([','], ['Dot']),
})
KEYS.update({
    'games/tweet280/BLACKJCK.B8S': (['h'], ['Spc']),
    'games/tweet280/BRKOUT28.B8S': ([','], ['Dot']),
    'games/tweet280/CHOMP.B8S': ([], ['1 2 3 4', '5 6 7']),
    'games/tweet280/COPTER.B8S': ([], ['Spc']),
    'games/tweet280/DUEL.B8S': ([','], ['Dot']),
    'games/tweet280/HOPPER.B8S': (['. i .', 'j k l'], []),
    'games/tweet280/KINGDOM.B8S': ([], DIGITS),
    'games/tweet280/MASTER28.B8S': ([], ['1 2 3', '4 5 6', 'Bs . Ret']),
    'games/tweet280/MAZE.B8S': (['. i .', 'j k l'], []),
    'games/tweet280/NIM357.B8S': ([], ['1 2 3', '4 5 6', '7 . .']),
    'games/tweet280/REVERSE.B8S': ([], DIGITS),
    'games/tweet280/SNAKE.B8S': ([','], ['Dot']),
    'games/tweet280/TICTAC.B8S': ([], ['1 2 3', '4 5 6', '7 8 9']),
    'games/tweet280/WORDY.B8S': ([], ['Spc']),
})


def md(s):
    s = html.escape(s, quote=False)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    s = re.sub(r'`(.+?)`', r'<code>\1</code>', s)
    return re.sub(r'\[(.+?)\]\(.+?\)', r'\1', s)


def table(readme, heading):
    """{NAME.B8S: (title, what it is, how to play)} from the table under heading."""
    lines = open(os.path.join(ROOT, readme), encoding='utf-8').read().split('\n')
    if heading:
        lines = lines[next(i for i, l in enumerate(lines) if l.startswith(heading)) + 1:]
    rows = {}
    for l in lines:
        if heading and l.startswith('#'):
            break
        m = re.match(r'\| `([A-Z0-9]+\.B8S)` \| (.*) \| (.*) \|$', l)
        if m:
            what = m.group(2)
            t = re.match(r'\*\*(.+?)\*\*', what)
            rows[m.group(1)] = (t.group(1) if t else '', what, m.group(3))
    return rows

# The menu: each program's name without .B8S, then a tagline short enough for a phone.
# Keep each one under about 32 characters.
TAG = {
    'programs/TINYBAS.B8S': 'a BASIC interpreter',
    'programs/B8SCALC.B8S': 'spreadsheet of B8Script formulas',
    'programs/EVENTS.B8S': 'a tour of the four events',
    'programs/FORM.B8S': 'settings dialog built of objects',
    'programs/MANDEL.B8S': 'the Mandelbrot set in text',
    'programs/MON.B8S': 'a memory monitor, like Wozmon',
    'programs/HEXLOAD.B8S': 'an Intel HEX loader',
    'programs/small/MANDEL31.B8S': 'the Mandelbrot set, 31 x 11',
    'programs/small/MON30.B8S': 'MON, 8 bytes a line',
    'programs/PI.B8S': 'the digits of pi',
    'programs/SIEVE.B8S': "BYTE's prime sieve benchmark",
    'games/BATTLE.B8S': 'Battleship against the computer',
    'games/BREAKOUT.B8S': 'knock out the wall',
    'games/CHESS.B8S': 'chess, full rules, 3 levels',
    'games/CONNECT4.B8S': 'four in a row, falling discs',
    'games/DUNGEON.B8S': 'a small roguelike',
    'games/FIFTEEN.B8S': 'slide the tiles into order',
    'games/G2048.B8S': 'merge tiles up to 2048',
    'games/GREED.B8S': 'eat a field of digits',
    'games/HANGMAN.B8S': 'guess the word, a letter a time',
    'games/IDOL.B8S': 'space trading and an old idol',
    'games/INVADERS.B8S': 'shoot the marching invaders',
    'games/KLONDIKE.B8S': 'Klondike solitaire',
    'games/LIFE.B8S': "Conway's Life (a demo)",
    'games/LIGHTS.B8S': 'Lights Out, levels',
    'games/MASTER.B8S': 'Mastermind: break the code',
    'games/MAZE3D.B8S': 'a maze in 3D wireframe',
    'games/MERCHANT.B8S': 'trade by sail in 40 days',
    'games/MINES.B8S': 'Minesweeper, 15 x 16',
    'games/NIBBLE.B8S': 'eat the dots, dodge the ghosts',
    'games/QUBIC.B8S': 'four in a row on a 4x4x4 cube',
    'games/REVERSI.B8S': 'Othello; it thinks on your time',
    'games/ROBOTS.B8S': 'make the robots crash',
    'games/SUPERTRK.B8S': 'Super Star Trek',
    'games/TETRIS.B8S': 'falling blocks',
    'games/WUMPUS.B8S': 'Hunt the Wumpus',
    'games/tweet140/HILO.B8S': 'guess a number, 7 tries',
    'games/tweet140/HURKLE.B8S': 'find the Hurkle on a grid',
    'games/tweet140/LANDER.B8S': 'land on the moon, little fuel',
    'games/tweet140/LIGHTS14.B8S': 'Lights Out, a random start',
    'games/tweet140/NIM.B8S': "don't take the last stick",
    'games/tweet140/PIG.B8S': 'dice to 100; a 1 loses all',
    'games/tweet140/REFLEX.B8S': 'test your reaction time',
    'games/tweet140/RPS.B8S': 'rock paper scissors; it learns',
    'games/tweet140/SIMON.B8S': 'repeat the growing digits',
    'games/tweet140/SKI.B8S': 'slalom between the poles',
    'games/tweet280/BLACKJCK.B8S': 'beat the dealer to 21',
    'games/tweet280/BRKOUT28.B8S': 'knock out the bricks',
    'games/tweet280/CHOMP.B8S': "don't eat the poison square",
    'games/tweet280/COPTER.B8S': 'fly down a narrowing cave',
    'games/tweet280/DUEL.B8S': "beat the computer's light cycle",
    'games/tweet280/HANGMN28.B8S': 'hangman, computer words',
    'games/tweet280/HOPPER.B8S': 'get across the traffic',
    'games/tweet280/KINGDOM.B8S': 'rule for ten years (Hamurabi)',
    'games/tweet280/MASTER28.B8S': 'Mastermind with pegs',
    'games/tweet280/MAZE.B8S': 'find the way out',
    'games/tweet280/NIM357.B8S': 'take the last stick to win',
    'games/tweet280/REVERSE.B8S': 'sort 1-9 by reversing',
    'games/tweet280/SNAKE.B8S': "grow; don't bite yourself",
    'games/tweet280/TICTAC.B8S': 'noughts and crosses, unbeatable',
    'games/tweet280/WORDY.B8S': 'guess the 5-letter word',
    # Lite programs whose original's tagline, with (Lite) after it, would pass 32 characters
    'lite/games/tweet140/LANDER.B8S': 'land on the moon (Lite)',
    'lite/games/tweet140/LIGHTS14.B8S': 'Lights Out (Lite)',
    'lite/games/tweet140/PIG.B8S': 'dice to 100 (Lite)',
    'lite/games/tweet140/RPS.B8S': 'rock paper scissors (Lite)',
    'lite/games/tweet280/CHOMP.B8S': "don't eat the poison (Lite)",
    'lite/games/tweet280/KINGDOM.B8S': 'rule for ten years (Lite)',
    'lite/games/tweet280/NIM357.B8S': 'take the last stick (Lite)',
    'lite/games/tweet280/TICTAC.B8S': 'tic-tac-toe, unbeatable (Lite)',
    'lite/programs/FORM.B8S': 'a settings dialog (Lite)',
    'lite/programs/MANDEL.B8S': 'the Mandelbrot set (Lite)',
    'lite/programs/MON.B8S': 'a memory monitor (Lite)',
    'lite/programs/SIEVE.B8S': "BYTE's prime sieve (Lite)",
    'lite/programs/small/MANDEL31.B8S': 'the Mandelbrot set, 31x11 (Lite)',
}


def item(folder, f, rows, orig=None, note=''):
    """The menu entry for folder/f. A Lite program takes the tagline, help and keys of orig, its original's id."""
    pid = f'{folder}/{f}'
    title, what, how = rows.get(f, ('', '', ''))
    how = HOW.get(pid) or HOW.get(orig, how)
    info = (md(what) + (' <i>' + md(how) + '</i>' if how else '')) if what else ''
    if note:
        info += ' <b>Changed for Lite:</b> ' + md(note.replace('\\|', '|'))
    src = open(os.path.join(ROOT, folder, f), 'rb').read().decode('latin-1')
    t = os.path.join(ROOT, folder, f[:-4] + '.TXT')         # the commented source, for Source
    txt = open(t, 'rb').read().decode('latin-1') if os.path.exists(t) else ''
    tag = TAG.get(pid) or (TAG[orig] + ' (Lite)' if orig in TAG else title or 'for Lite')
    return dict(id=pid, name=f[:-4] + ' — ' + tag, file=f, info=info.strip(), src=src, txt=txt,
                keys=KEYS.get(orig or pid, ([], [])))


def lite():
    """The Lite mode's list: a new program, then every .B8S under lite/, in its original's group."""
    notes = dict(re.findall(r'^\| `(.+?\.B8S)` \| (.*) \|$', open(os.path.join(ROOT, LITE, 'README.md'),
                                                                 encoding='utf-8').read(), re.M))
    known = {folder: (name, table(readme, heading)) for name, folder, (readme, heading) in GROUPS}
    new = dict(id='lite:new', name='New program', src='', info='An empty program: <b>I</b> and Return, type its '
               'lines, an empty line ends them. <b>G</b> runs it, <b>W</b> writes it.')
    groups = [dict(group='New', items=[new])]
    # the folders in GROUPS' order, then any other
    folders = [d for d, _, fs in os.walk(os.path.join(ROOT, LITE)) if any(f.endswith('.B8S') for f in fs)]
    folders = {os.path.relpath(d, os.path.join(ROOT, LITE)).replace(os.sep, '/') for d in folders}
    for d in [d for d in known if d in folders] + sorted(folders - set(known)):
        name, rows = known.get(d, (d, {}))
        files = sorted(f for f in os.listdir(os.path.join(ROOT, LITE, d)) if f.endswith('.B8S'))
        groups.append(dict(group=name, items=[item(f'{LITE}/{d}', f, rows, f'{d}/{f}', notes.get(f'{d}/{f}', ''))
                                              for f in files]))
    return groups


def build():
    groups = []
    for name, folder, (readme, heading) in GROUPS:
        rows = table(readme, heading)
        files = sorted(f for f in os.listdir(os.path.join(ROOT, folder)) if f.endswith('.B8S'))
        first = [p.split('/')[-1] for p in FIRST if p.rsplit('/', 1)[0] == folder]
        order = [f for f in first if f in files] + [f for f in files if f not in first]
        items = [item(folder, f, rows) for f in order]
        groups.append(dict(group=name, items=items))
    ids = {it['id'] for g in groups for it in g['items']}
    assert set(KEYS) <= ids, set(KEYS) - ids
    assert ids <= set(TAG), ('give these a tagline in TAG:', ids - set(TAG))
    long = [t for t in TAG.values() if len(t) > 32]
    assert not long, ('taglines over 32 characters:', long)
    com = base64.b64encode(open(os.path.join(ROOT, LITECOM), 'rb').read()).decode()
    page = read('template.html')
    for mark, text in [('/*PROGRAMS*/', data(groups)), ('/*LITE*/', data(dict(com=com, groups=lite()))),
                       ('/*CORE*/', read('b8s.js')), ('/*LITECORE*/', read('lite.js'))]:
        assert '</script' not in text.lower()
        page = page.replace(mark, text, 1)
    return page


def read(name):
    return open(os.path.join(HERE, name), encoding='utf-8').read()


def data(value):
    """value as JSON to put in a <script>."""
    return json.dumps(value, ensure_ascii=True, separators=(',', ':')).replace('</', '<\\/')


if __name__ == '__main__':
    text = build()
    if '--check' in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding='utf-8').read() == text
        print('b8script.html is', 'up to date' if ok else 'out of date: run web/build.py')
        sys.exit(0 if ok else 1)
    open(OUT, 'w', encoding='utf-8', newline='\n').write(text)
    print(f'wrote {OUT}: {len(text.encode()):,} bytes')
