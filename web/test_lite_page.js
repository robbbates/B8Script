// Tests for the player's Lite mode: b8script.html's own scripts, run under Node.
//
// usage: node test_lite_page.js [--screens]     (--screens prints each Lite program's screen, to look at)
//
// test_lite.py checks lite.js, the machine, against run.py. This checks what the
// page does with it: the two modes and their lists, the disk, W and Save file,
// leaving and starting again, the clock, and that every program in lite/ starts,
// takes its keys and sends the screen nothing it doesn't understand. It runs in
// fake_browser.js, so it needs no browser, and doesn't see how the page looks.
'use strict';
const fs = require('fs'), path = require('path');
const { execFileSync } = require('child_process');
const { Page } = require('./fake_browser.js');
const { B8 } = require('./b8s.js');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(__dirname, 'b8script.html'), 'utf8');
let bad = 0;
function ok(what, cond, extra = '') {
  bad += !cond;
  console.log((cond ? 'PASS  ' : 'FAIL  ') + what + (cond ? '' : '\n      ' + extra));
}
const b8s = dir => fs.readdirSync(path.join(ROOT, dir), { recursive: true }).filter(f => f.endsWith('.B8S')).length;
const shown = p => p.screen().join('\n').trimEnd();
const file = f => fs.readFileSync(path.join(ROOT, f));

// ---------------------------------------------------------------- the two modes
let p = new Page(HTML);
ok('the page opens in B8Script mode', !p.doc.body.classList.contains('lite') && p.$('run').textContent === 'Run');
let ids = p.list().map(o => o.id);
const b8all = b8s('games') + b8s('programs') - (fs.existsSync(path.join(ROOT, 'programs/cpm')) ? b8s('programs/cpm') : 0);
ok(`its list has every program and no Lite one (${ids.length})`, ids.length === b8all && !ids.some(i => i.startsWith('lite')), b8all);
p.pick('programs/MANDEL.B8S');
p.$('run').click();
p.until(() => /^Ended/.test(p.status()));
{
  const b = new B8(file('programs/MANDEL.B8S'), {});
  b.run(4e8);
  const want = Buffer.from(b.out).toString('latin1').split('\r\n').map(l => l.trimEnd()).slice(0, 22);
  ok('MANDEL runs on B8Script and shows its picture', p.screen().slice(0, 22).join('\n') === want.join('\n'));
}
ok('... and picking a program does not start it', (p.pick('games/tweet140/HILO.B8S'), p.run(100), /^Ended/.test(p.status())));

// The note on Lite and the program's description show while nothing runs, and leave the screen the room when Lite does
const boxes = q => !q.doc.body.classList.contains('running');
ok('the note and the description hide in body.running', /body\.running #info, body\.running #litenote \{ display: none; \}/.test(HTML));
p.$('mode').click(); p.run(100);
ok('Lite: the mode changes, says what to do, and shows the note', p.doc.body.classList.contains('lite')
   && p.screen()[0] === 'B8S Lite' && p.$('run').textContent === 'Start' && boxes(p), shown(p));
p.$('run').click(); p.run(100);
ok('Start starts the program picked, and the note hides', p.screen()[0] === 'A>LITE HILO.B8S' && !boxes(p), shown(p));
ids = p.list().map(o => o.id);
ok(`its list is a new program and every one in lite/ (${ids.length})`, ids[0] === 'lite:new' && ids.length === 1 + b8s('lite')
   && ids.slice(1).every(i => i.startsWith('lite/')));
ok('each has its tagline, with (Lite)', p.list().slice(1).every(o => / — .+ \(Lite\)$/.test(o.name)), JSON.stringify(p.list()));
{
  const note = HTML.slice(HTML.indexOf('<div id="litenote"'), HTML.indexOf('<div id="info"'));
  ok('the page says it is not a full Z80 or CP/M, and names z80pack', /Not a full Z80 or CP\/M/.test(note)
     && /real CP\/M or an emulator such as z80pack/.test(note) && /768-byte/.test(note) && /z80\/lite\/README\.md/.test(note));
}
p.$('mode').click(); p.run(50);
ok('back again: B8Script, its list, its greeting', !p.doc.body.classList.contains('lite') && p.list().length === b8all
   && p.$('prog').value === 'games/tweet140/HILO.B8S' && p.screen()[0] === 'B8Script' && p.status() === 'Ready', shown(p));
ok('the page comes back in the mode it was left in', new Page(HTML, { saved: { 'b8s.lite': '1' } }).screen()[0] === 'B8S Lite');
{
  const q = new Page(HTML, { hash: '#lite/PI' });
  ok('#lite/PI in the address starts the Lite one', q.screen()[0] === 'A>LITE PI.B8S' && q.$('prog').value === 'lite/programs/PI.B8S');
  ok('#PI picks the B8Script one', new Page(HTML, { hash: '#PI', saved: { 'b8s.lite': '1' } }).$('prog').value === 'programs/PI.B8S');
}

// ---------------------------------------------------------------- a program: list, run, leave, start again
p = new Page(HTML, { hash: '#lite/NIM' });
p.run(100);
const atMenu = q => q.eval('core.atMenu && core.line !== null && !core.inp.length');
p.type('L1\r'); p.until(() => atMenu(p));
{
  const text = p.eval('current().src').replace(/\r\n$/, '');
  ok('L1 lists the program', p.screen().join('').includes(text.slice(0, 60)), shown(p));
}
p.$('go').click(); p.run(500);
ok('the G button runs it', p.eval('!core.atMenu') && p.screen().filter(Boolean).length > 3, shown(p));
{ const n = p.eval('core.inp.length'); p.$('go').click(); ok('... and does nothing while it runs', p.eval('core.inp.length') === n); }
p.key('c', true); p.until(() => atMenu(p));
ok('Ctrl-C where it waits for a key comes back to the menu', p.status() === 'Waiting for a line');
p.key('c', true); p.run(100);
ok('Ctrl-C at the menu leaves for CP/M, says so, and the note is back', boxes(p) && shown(p).endsWith('^C\nA>') && /back to CP\/M.*Start runs Lite again/.test(p.status()), shown(p) + p.status());
p.type('G\r');
ok('... and keys do nothing then', shown(p).endsWith('^C\nA>'));
p.$('run').click(); p.run(100);
ok('Start starts it again', !boxes(p) && shown(p) === 'A>LITE NIM.B8S' && atMenu(p), shown(p));

// ---------------------------------------------------------------- a new program: write it, save it, change it
p.pick('lite:new'); p.run(100);
ok('a new program has a new name, no Save file yet, and the note hidden', !boxes(p) && shown(p) === 'A>LITE NEW1.B8S' && p.$('save').disabled);
p.type('I\r2 3+#\r"!"$\r\rG\r'); p.until(() => atMenu(p));
ok('typed in with I, it runs with G', shown(p).endsWith('\nG\n5!'), shown(p));
p.type('W\r'); p.until(() => atMenu(p));
ok('W writes it: it joins the list, picked, Save file is on, and the note stays hidden', !boxes(p) && p.$('prog').value === 'written:NEW1.B8S' && !p.$('save').disabled
   && p.list().some(o => o.name === 'NEW1.B8S (written)'));
p.$('save').click();
ok('Save file downloads it', p.downloads.length === 1 && p.downloads[0].name === 'NEW1.B8S'
   && p.downloads[0].data.toString() === '2 3+#\r\n"!"$\r\n', JSON.stringify(p.downloads.map(d => d.data.toString())));
p.type('D1\rI1\r7#\r\rW\r'); p.until(() => atMenu(p));
p.$('run').click(); p.run(100); p.type('L1\r'); p.until(() => atMenu(p));
ok('changed and written again, Start has the new text', /1 7#\n2 "!"\$/.test(shown(p).replace(/\n +/g, '\n').replace(/ +/g, ' ')), shown(p));
p.pick('lite:new'); p.run(50);
ok('the next new program has the next name', shown(p) === 'A>LITE NEW2.B8S');
p.pick('lite/games/tweet140/NIM.B8S'); p.run(50);
p.type('D1\rW\r'); p.until(() => atMenu(p));
ok("a changed program doesn't change the list's own", p.$('prog').value === 'written:NIM.B8S'
   && p.eval("byId['lite/games/tweet140/NIM.B8S'].src") === file('lite/games/tweet140/NIM.B8S').toString('latin1'));
p.eval('openFile')({ name: 'my program.txt', data: Buffer.from('1#\n2#\n') }); p.run(200);
p.type('G\r'); p.until(() => atMenu(p));
ok('Open puts a file on the disk, with a CP/M name', p.screen()[0] === 'A>LITE MYPROGRA.TXT' && shown(p).endsWith('12'), shown(p));

// ---------------------------------------------------------------- the clock, Stop, and what the machine lacks
function newProgram(text) {
  p.pick('lite:new'); p.run(50); p.type('I\r' + text + '\r\r'); p.until(() => atMenu(p));
  p.type('G\r', 0);
}
newProgram('"a"$ 2000?;; "b"$');
p.until(() => shown(p).endsWith('\na'));
let ms = p.until(() => shown(p).endsWith('ab'));
ok(`2000? waits about 2 seconds (${Math.round(ms)} ms)`, ms > 1900 && ms < 2100);
newProgram('"a"$ 0i! 1( 1i^30000<) "b"$');
p.until(() => shown(p).endsWith('\na'));
{
  const t0 = p.eval('core.steps');
  ms = p.until(() => shown(p).endsWith('ab'));
  const mhz = (p.eval('core.steps') - t0) / ms / 1000;
  ok(`the Z80 runs at its clock (${mhz.toFixed(2)} MHz over ${Math.round(ms)} ms)`, mhz > 7.2 && mhz < 7.5);
}
newProgram('1(1)'); p.run(500);
ok('a loop that never ends runs', p.status() === 'Running');
p.$('stop').click(); p.run(50);
ok('Stop switches the machine off', boxes(p) && /^Stopped\. Start/.test(p.status()));
newProgram('39 49152. 49152`'); p.run(500);
ok('an instruction the machine lacks stops it, and it says what to use instead', /Stopped: a Z80 instruction this page doesn't have \(27h at C000h\)/.test(shown(p))
   && /not a full Z80 or CP\/M/.test(shown(p)) && /z80pack/.test(shown(p)), shown(p));
for (const [baud, want] of [['9600', 600 * 10 / 9.6], ['115200', 0]]) {
  p.$('speed').value = baud; p.$('speed').onchange();
  newProgram('"<"$ 0i! 1( 46\' 1i^600<) ">"$');
  p.until(() => shown(p).includes('\n<'));
  ms = p.until(() => shown(p).endsWith('>'));
  ok(`${baud} baud: 600 characters take ${Math.round(ms)} ms`, want ? ms > want * 0.95 && ms < want * 1.2 : ms < 400);
}

// ---------------------------------------------------------------- every program
// with corpus.py's longest set of keys for it, one every 300 ms (HEXLOAD's first
// set: its longest has a junk line that takes it two minutes at this clock). CHOMP and TICTAC print little until they have thought.
// The screen must know every escape code it is sent.
const THINKS = { 'games/tweet280/CHOMP.B8S': 30000, 'games/tweet280/TICTAC.B8S': 10000 };
const code = `import sys, json; sys.path.insert(0, ${JSON.stringify(path.join(ROOT, 'B8Script-interpreters/z80/lite'))})
import corpus
print(json.dumps({n: [x for x in (k[0] if 'HEXLOAD' in n else max(k, key=len)) if x] for n, k in corpus.keys().items()}))`;
const keys = JSON.parse(execFileSync('python3', ['-c', code], { encoding: 'utf8', maxBuffer: 1 << 26 }));
p.eval('var sent = [], show = term.write; term.write = b => { sent.push(...b); show.call(term, b); }');
for (const { id } of p.list().filter(o => o.id.startsWith('lite/'))) {
  p.pick(id);
  p.eval('sent = []');
  p.run(100);
  p.$('go').click(); p.run(500);
  for (const k of (keys[id.slice(5)] || []).slice(0, 600)) { p.eval('send')([k]); p.run(300); }
  p.run(THINKS[id.slice(5)] || 2000);
  const out = Buffer.from(p.eval('sent')).toString('latin1');
  const codes = [...new Set([...out.matchAll(/\x1b(\[[?\d;]*.|.)/gs)].map(m => m[1].replace(/\d+/g, 'n')))];
  const known = codes.every(c => /^\[\??[n;]*[HfABCDJKmhl]$/.test(c));
  const odd = [...out.replace(/\x1b\[[?\d;]*./g, '')].filter(c => c < ' ' && !'\r\n\b\t\x07'.includes(c));
  ok(`${id.slice(5)}: ${out.length} characters, codes ${codes.join(' ') || 'none'}: ${p.status()}`,
     known && !odd.length && out.length > 40 && !/lacks/.test(p.status()), JSON.stringify([codes, odd.slice(0, 5)]));
  if (process.argv.includes('--screens')) console.log(p.screen().map(l => '      |' + l).join('\n'));
}

console.log(bad ? `${bad} FAILED` : 'all pass');
process.exit(bad ? 1 : 0);
