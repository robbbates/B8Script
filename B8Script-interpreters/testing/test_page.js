// Tests for the web player's page, web/b8script.html, in Chromium (Playwright).
//
// usage: node test_page.js [SHOTDIR]     (with SHOTDIR, screenshots go there)
//
// The interpreter itself is checked against ref.py by test_web.py; this checks
// what the page adds: the screen (its rows must be the program's output lines),
// the keyboard (a computer's keys, a phone's text input, the on-screen keys),
// n?'s clock, the break key, checked reports, Edit, Source and the menu.
'use strict';
const path = require('path');
const { chromium, devices } = require('playwright');
const { B8 } = require(path.join(__dirname, '..', '..', 'web', 'b8s.js'));
const fs = require('fs');

const ROOT = path.join(__dirname, '..', '..');
const URL = 'file://' + path.join(ROOT, 'web', 'b8script.html');
const shots = process.argv[2];
let bad = 0;
function ok(what, cond, extra) {
  bad += !cond;
  console.log(`${cond ? 'PASS' : 'FAIL'}  ${what}${!cond && extra !== undefined ? '\n      ' + extra : ''}`);
}

// What a program prints with these keys (the core in test mode, as test_web.py checks it).
function expected(file, keys) {
  const b = new B8(fs.readFileSync(path.join(ROOT, file)), { inp: Buffer.from(keys) });
  b.run(400000000);
  return Buffer.from(b.out).toString('latin1');
}
const LINE = '10~? 13\'10\' :,#" "$1+:,#" "$1+,# ';   // reads a line, prints its first three codes
const rows = s => s.split('\r\n').map(l => l.replace(/\s+$/, ''));

async function screen(page) {
  return (await page.$eval('#screen', e => e.textContent)).split('\n').map(l => l.replace(/[\s ]+$/, ''));
}
// the whole 80 x 24 screen shows, inside its box, and the page doesn't scroll sideways
async function fits(p, tag) {
  const f = await p.evaluate(() => {
    const s = document.getElementById('screen').getBoundingClientRect(), w = document.getElementById('wrap').getBoundingClientRect();
    return { in: s.top >= w.top - 1 && s.bottom <= w.bottom + 1 && s.left >= w.left - 1 && s.right <= w.right + 1,
      fs: parseFloat(getComputedStyle(document.getElementById('screen')).fontSize),
      page: document.documentElement.scrollWidth <= innerWidth && document.documentElement.scrollHeight <= innerHeight + 1 };
  });
  ok(`${tag}: 80 x 24 fits (font ${f.fs}px), the page doesn't scroll`, f.in && f.page, JSON.stringify(f));
}
async function status(page) { return page.$eval('#st', e => e.textContent); }
async function until(page, re, ms = 20000) {
  await page.waitForFunction(r => new RegExp(r).test(document.getElementById('st').textContent), re.source, { timeout: ms });
}
async function runSrc(page, src) {
  await page.click('#edit');
  await page.fill('#src', src);
  await page.click('#erun');
}

(async () => {
  const browser = await chromium.launch();

  // ------------------------------------------------------------ a computer
  const page = await browser.newPage({ viewport: { width: 1200, height: 800 } });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(URL);
  const n = await page.$$eval('#prog option', o => o.length);
  const count = d => fs.readdirSync(path.join(ROOT, d)).filter(f => f.endsWith('.B8S')).length;
  const all = count('programs') + count('programs/small') + count('games') + count('games/tweet140') + count('games/tweet280');
  ok(`the menu holds every program (${n} of ${all})`, n === all);                // programs, games, the tiny games

  await page.selectOption('#prog', 'programs/MANDEL.B8S');
  await page.click('#run');
  await until(page, /^Ended/);
  const want = rows(expected('programs/MANDEL.B8S', ''));
  let got = await screen(page);
  ok('MANDEL: the screen shows its picture', JSON.stringify(got.slice(0, 22)) === JSON.stringify(want.slice(0, 22)),
     JSON.stringify(got.slice(0, 3)));
  if (shots) await page.screenshot({ path: path.join(shots, 'desktop-mandel.png') });

  // Source shows the commented NAME.TXT, for the games, the programs and the tiny games;
  // an edited program has none
  for (const prog of ['programs/MANDEL.B8S', 'games/LIFE.B8S', 'games/tweet140/HILO.B8S', 'games/tweet280/MAZE.B8S']) {
    await page.selectOption('#prog', prog);
    await page.click('#txtb');
    const txt = fs.readFileSync(path.join(ROOT, prog.replace(/\.B8S$/, '.TXT')), 'latin1').replace(/\r\n?/g, '\n');
    const shown = await page.$eval('#src', e => e.value), title = await page.$eval('#ename', e => e.textContent);
    ok(`Source shows ${prog.replace(/\.B8S$/, '.TXT')}`, shown === txt && /\.TXT/.test(title), title);
    await page.click('#eclose');
  }
  await runSrc(page, '"x"$');
  await until(page, /^Ended/);
  ok('Source is off for an edited program', await page.$eval('#txtb', e => e.disabled));

  await page.selectOption('#prog', 'programs/PI.B8S');
  await page.click('#run');
  await until(page, /Waiting/);
  await page.keyboard.type('50');
  await page.keyboard.press('Enter');
  await until(page, /^Ended/);
  got = await screen(page);
  const pi = rows(expected('programs/PI.B8S', '50\r'));
  ok('PI: typed digits and Return; 50 digits shown', JSON.stringify(got.slice(0, pi.length - 1)) === JSON.stringify(pi.slice(0, -1)),
     JSON.stringify(got.slice(0, 4)) + ' / ' + JSON.stringify(pi.slice(0, 4)));

  // the serial line: a byte is 10 bits, and the program waits for the line
  const DOTS = '0i! 1( 46\' i@1+:i! 960<)';                // 960 dots
  for (const [b, ms] of [['9600', 1000], ['115200', 960 * 10000 / 115200]]) {
    await page.selectOption('#speed', b);
    const t = Date.now();
    await runSrc(page, DOTS);
    if (b === '9600') {
      await page.waitForTimeout(500);
      const half = (await screen(page)).join('').split('.').length - 1;
      ok(`${b} baud: half a second shows about half the dots (${half})`, half > 330 && half < 630);
    }
    await until(page, /^Ended/, 5000);
    const took = Date.now() - t;
    ok(`${b} baud: 960 bytes take about ${Math.round(ms)} ms (${took} ms)`, took >= ms * 0.9 && took < ms * 1.4 + 150);
  }
  // a wait starts when the program gets to it: after the line has sent what came before
  await page.selectOption('#speed', '9600');
  let t = Date.now();
  await runSrc(page, '0i! 1( 46\' i@1+:i! 96<) 200?;; "x"$');
  await until(page, /^Ended/, 5000);
  t = Date.now() - t;
  ok(`9600 baud: 96 bytes and then 200? take about 300 ms (${t} ms)`, t >= 270 && t < 500);
  await page.selectOption('#speed', '0');
  t = Date.now();
  await runSrc(page, '0i! 1( 46\' i@1+:i! 1920<)');
  await until(page, /^Ended/, 5000);
  t = Date.now() - t;
  ok(`full speed: 1920 bytes at once (${t} ms)`, t < 300);
  await page.selectOption('#speed', '115200');

  // the 8-bit CPU: about 24,600 steps a second (7.3728 MHz / 300)
  {
    const src = '0i! 1( i@1+:i! 1000<) "x"$';
    const b = new B8(Buffer.from(src), {});
    b.run(1e7);
    const ms = b.steps / (7372800 / 300 / 1000);
    await page.selectOption('#speed', '0');
    await page.click('#cpu');
    let t = Date.now();
    await runSrc(page, src);
    await until(page, /^Ended/, 5000);
    t = Date.now() - t;
    ok(`8-bit CPU: ${b.steps} steps take about ${Math.round(ms)} ms (${t} ms)`, t >= ms * 0.9 && t < ms * 1.3 + 150);
    ok('8-bit CPU: the status bar says so', (await page.$eval('#where', e => e.textContent)).includes('8-bit CPU'));
    await page.click('#cpu');
    t = Date.now();
    await runSrc(page, src);
    await until(page, /^Ended/, 5000);
    t = Date.now() - t;
    ok(`8-bit CPU off: the same at full speed (${t} ms)`, t < 300);
    await page.selectOption('#speed', '115200');
  }

  // a line read with -n?: Backspace takes a typo back, and the echo shows it
  await runSrc(page, LINE);
  await until(page, /Waiting for a line/);
  await page.keyboard.type('5O');
  await page.keyboard.press('Backspace');
  await page.keyboard.type('0');
  await page.keyboard.press('Enter');
  await until(page, /^Ended/, 2000);
  got = await screen(page);
  ok('-n?: typed, Backspace, Return', got[0] === '50' && got[1] === '53 48 13', got.slice(0, 2).join('|'));

  // n? waits by the clock, and a key ends the wait
  await runSrc(page, '"a"$ 400?;; "b"$ 3000? 0>%# # "c"$');
  const t0 = Date.now();
  await page.waitForFunction(() => document.getElementById('screen').textContent.includes('ab'));
  const t1 = Date.now() - t0;
  ok(`400? waits about 400 ms (${t1} ms)`, t1 >= 350 && t1 < 900);
  await page.keyboard.press('x');
  await until(page, /^Ended/, 2000);
  got = await screen(page);
  ok('a key ends a wait early: the key, and time left', got[0] === 'ab120-1c', got[0]);

  // arrows send Esc [ letter; Ctrl-letters are control keys
  await runSrc(page, '0?# " "$ 0?# " "$ 0?# " "$ 0?#');
  await page.keyboard.press('ArrowUp');
  await page.keyboard.press('Control+b');
  await until(page, /^Ended/, 2000);
  got = await screen(page);
  ok('ArrowUp sends 27 91 65, Ctrl-B 2', got[0] === '27 91 65 2', (await status(page)) + ' | ' + got.slice(0, 3).join('|'));

  // the break key: unchecked stops quietly, checked reports B
  if ((await page.$eval('#chk', e => e.classList.contains('on')))) await page.click('#chk');
  await runSrc(page, '"x"$ 1(1)');
  await page.waitForTimeout(300);
  ok('a busy loop runs until stopped', /^Running/.test(await status(page)));
  await page.keyboard.press('Control+c');
  await until(page, /Ctrl-C/, 2000);
  ok('Ctrl-C stops it (unchecked: no report)', !(await screen(page)).join('').includes('Err'));
  await page.click('#chk');
  await runSrc(page, '"x"$ 1(1)');
  await page.waitForTimeout(200);
  await page.click('#stop');
  await until(page, /error B/, 2000);
  got = await screen(page);
  ok('Stop in a checked run: Err B with the place', /^Err B @ 1,[89]$/.test(got[1]), got.slice(0, 4).join('|'));

  // the events: Ctrl-C and Break reach [1 (after the wait for a second key), two
  // quick presses stop, Stop runs [2, and [3 runs while 0? waits
  await runSrc(page, '[1 "<B>"$ 1] [2 "/;end"$] 1( 1)');
  await page.waitForTimeout(100);
  await page.keyboard.press('Control+c');
  await page.waitForTimeout(400);
  await page.locator('[data-act="brk"]').first().dispatchEvent('pointerdown');
  await page.waitForTimeout(400);
  ok('[1: Ctrl-C and Break run it, and the program carries on',
     (await screen(page))[0] === '<B><B>' && /^Running/.test(await status(page)), (await screen(page))[0]);
  await page.keyboard.press('Control+c');
  await page.keyboard.press('Control+c');
  await until(page, /error B/, 2000);
  got = await screen(page);
  ok('[1: two quick Ctrl-Cs stop, and [2 runs after the report', got[1].startsWith('Err B') && got[5] === 'end',
     got.slice(0, 6).join('|'));
  await runSrc(page, '[2 "/;bye"$] 1( 1)');
  await page.waitForTimeout(100);
  await page.click('#stop');
  await until(page, /error B/, 2000);
  got = await screen(page);
  ok('Stop runs [2', got[5] === 'bye', got.slice(0, 6).join('|'));
  await runSrc(page, '0r! [3 1r!] 0?# " "$ r@#');
  await page.waitForTimeout(300);
  ok('[3 runs while 0? waits', /^Running/.test(await status(page)), await status(page));
  await page.keyboard.press('k');
  await until(page, /^Ended/, 2000);
  got = await screen(page);
  ok('[3: then the key ends the wait', got[0] === '107 1', got[0]);

  // a checked error, as ref.py reports it
  await runSrc(page, '1 2\n3 0/');
  await until(page, /error Z/);
  got = await screen(page);
  ok('a checked error: the report', got.slice(1, 4).join('|') === 'Err Z @ 2,4|D:4: 1 2 3 0|R:0', got.slice(0, 4).join('|'));

  // machine code can't run, and says so
  await runSrc(page, '16_:x! `C9 ; x@`');
  await until(page, /machine code/);
  ok('executing machine code stops with a message', true);

  // pasting types the text: a BASIC program into Tiny BASIC
  await page.selectOption('#prog', 'programs/TINYBAS.B8S');
  await page.click('#run');
  await page.waitForTimeout(200);
  await page.evaluate(() => {
    const d = new DataTransfer(); d.setData('text/plain', '10 PRINT "HI"\n20 PRINT 6*7\nRUN\n');
    document.dispatchEvent(new ClipboardEvent('paste', { clipboardData: d, bubbles: true }));
  });
  await page.waitForFunction(() => document.getElementById('screen').textContent.includes('42'), null, { timeout: 5000 });
  got = await screen(page);
  ok('paste: a BASIC program typed into Tiny BASIC runs', got.includes('HI') && got.includes('42'), got.join('|'));
  await page.keyboard.press('Control+c');

  // the log: off when the page opens; Record keeps what programs print as text,
  // without escape sequences, with Backspace taken back; it can be changed, saved
  // and cleared, and Record off stops it
  await runSrc(page, '"/{not kept/;"$');
  await until(page, /^Ended/, 3000);
  await page.click('#logb');
  ok('log: off at first, and empty', (await page.$eval('#logtext', e => e.value)) === '' && !(await page.$eval('#lrec', e => e.classList.contains('on'))));
  await page.click('#lrec');
  await page.keyboard.press('Escape');
  ok('log: Escape closes it', await page.$eval('#log', e => e.hidden));
  await runSrc(page, '"/{onx"$ 8\' "e/;/}two/;"$ "3"$');
  await until(page, /^Ended/, 3000);
  await page.click('#logb');
  let lg = await page.$eval('#logtext', e => e.value);
  ok('log: the text, without escapes, Backspace taken back', lg === 'one\ntwo\n3', JSON.stringify(lg));
  await page.fill('#logtext', 'edited\n');
  const [dl] = await Promise.all([page.waitForEvent('download'), page.click('#lsave')]);
  const saved = fs.readFileSync(await dl.path(), 'latin1');
  ok('log: Save downloads it as NAME-log.txt, with CR LF', dl.suggestedFilename() === 'TINYBAS-log.txt' && saved === 'edited\r\n', dl.suggestedFilename() + ' ' + JSON.stringify(saved));
  await page.click('#lclose');
  await runSrc(page, '"more/;"$');
  await until(page, /^Ended/, 3000);
  await page.click('#logb');
  lg = await page.$eval('#logtext', e => e.value);
  ok('log: a change is kept, new output goes on the end', lg === 'edited\nmore\n', JSON.stringify(lg));
  await page.click('#lrec'); await page.click('#lclear'); await page.click('#lclose');
  await runSrc(page, '"off/;"$');
  await until(page, /^Ended/, 3000);
  await page.click('#logb');
  ok('log: Clear empties it, and Record off keeps nothing', (await page.$eval('#logtext', e => e.value)) === '');
  await page.click('#lclose');

  // a real-time game takes keys while it runs
  await page.selectOption('#prog', 'games/BREAKOUT.B8S');
  await page.click('#run');
  await page.waitForTimeout(500);
  await page.keyboard.press('Space');
  for (let i = 0; i < 8; i++) { await page.keyboard.press('d'); await page.waitForTimeout(40); }
  await page.waitForTimeout(500);
  ok('BREAKOUT runs and takes keys', /^Running/.test(await status(page)), await status(page));
  if (shots) await page.screenshot({ path: path.join(shots, 'desktop-breakout.png') });
  await page.keyboard.press('Control+c');

  // Lite mode: its own list, its note, a program listed and run, and back again
  // (web/test_lite_page.js tests the rest)
  const seen = sel => page.$eval(sel, e => getComputedStyle(e).display !== 'none');
  await page.click('#mode');
  const lite = fs.readdirSync(path.join(ROOT, 'lite'), { recursive: true }).filter(f => f.endsWith('.B8S')).length;
  const ln = await page.$$eval('#prog option', o => o.length);
  ok(`Lite mode: the menu holds every Lite program and a new one (${ln} of ${lite + 1})`, ln === lite + 1);
  ok('Lite mode: the note and the G button show, and Edit does not', await seen('#litenote') && await seen('#go') && !(await seen('#edit')));
  await fits(page, 'Lite mode');
  await page.selectOption('#prog', 'lite/games/tweet140/HILO.B8S');
  await until(page, /Waiting for a line/);
  ok('Lite mode: the note and the description hide while Lite runs', !(await seen('#litenote')) && !(await seen('#info')));
  await page.click('#go');
  await page.waitForFunction(() => document.getElementById('screen').textContent.includes('0-127, 7 tries. Key'), null, { timeout: 5000 });
  ok('Lite mode: G runs HILO', true);
  if (shots) await page.screenshot({ path: path.join(shots, 'desktop-lite.png') });
  await page.click('#mode');
  ok('and back in B8Script mode, the B8Script programs', (await page.$$eval('#prog option', o => o.length)) === n && !(await seen('#litenote')));
  ok('no errors in the page', errors.length === 0, errors.join(' | '));
  await page.close();

  // the template, opened as it is, says to open b8script.html
  {
    const t = await browser.newPage();
    const terrs = [];
    t.on('pageerror', e => terrs.push(String(e)));
    await t.goto('file://' + path.join(ROOT, 'web', 'template.html'));
    const txt = await t.$eval('#screen', e => e.textContent);
    ok('template.html says to open b8script.html, with no errors', txt.includes('Open b8script.html') && !terrs.length
       && await t.$eval('#run', e => e.disabled), terrs.join(' | '));
    await t.close();
  }

  // ------------------------------------------------------------ a phone
  for (const [dev, land] of [['Pixel 7', false], ['Pixel 7', true], ['iPhone 13', false]]) {
    const d = { ...devices[dev] };
    if (land) d.viewport = { width: d.viewport.height, height: d.viewport.width };
    const ctx = await browser.newContext(d);
    const p = await ctx.newPage();
    const errs = [];
    p.on('pageerror', e => errs.push(String(e)));
    await p.goto(URL);
    const tag = `${dev}${land ? ' sideways' : ''}`;
    const vis = sel => p.locator(sel + ' >> visible=true').first();
    if (land) {
      // sideways: the screen has the whole height, the bars are behind the menu button
      ok(`${tag}: the bars above and below are hidden`, await p.$eval('#top', e => getComputedStyle(e).display === 'none')
         && await p.$eval('#bottom', e => getComputedStyle(e).display === 'none'));
      const h = await p.evaluate(() => document.getElementById('wrap').getBoundingClientRect().height / innerHeight);
      ok(`${tag}: the screen's box has the whole height (${(h * 100).toFixed(0)}%)`, h > 0.99);
      await vis('[data-act=menu]').tap();
      ok(`${tag}: the menu shows the bars`, await p.$eval('#top', e => getComputedStyle(e).display !== 'none'));
    } else {
      ok(`${tag}: the on-screen keys show`, await p.$eval('#keys', e => getComputedStyle(e).display !== 'none'));
    }
    await fits(p, tag);
    const openMenu = async () => { if (land && !(await p.evaluate(() => document.body.classList.contains('menu')))) await vis('[data-act=menu]').tap(); };
    const runIt = async src => { await openMenu(); await runSrc(p, src); };

    // a phone's keyboard: text arrives by input events, keydown says 'Unidentified'
    await runIt(LINE);
    await until(p, /Waiting for a line/);
    await p.evaluate(() => {
      const k = document.getElementById('kbd');
      const typeText = (v, inputType) => {
        k.dispatchEvent(new KeyboardEvent('keydown', { key: 'Unidentified', keyCode: 229, bubbles: true }));
        k.value = v; k.dispatchEvent(new InputEvent('input', { inputType, bubbles: true }));
      };
      typeText('  ' + '3', 'insertText');
      typeText('  ' + '9', 'insertText');
      typeText(' ', 'deleteContentBackward');        // Backspace takes the 9 back
      typeText('  ' + '0', 'insertText');
    });
    await vis('button[data-key="13"]').tap();             // the on-screen Return
    await until(p, /^Ended/);
    const g = await screen(p);
    ok(`${tag}: typed by input events (Backspace too) and the on-screen Return`, g[0] === '30' && g[1] === '51 48 13', g.slice(0, 2).join('|'));

    // the phone's keyboard closed (the visible height comes back): the input lets go of
    // the focus, so a pad key pressed after it doesn't bring the keyboard back
    {
      const vp = p.viewportSize();
      await vis('[data-act=kbd]').tap();
      const f0 = await p.evaluate(() => document.activeElement.id);
      await p.setViewportSize({ width: vp.width, height: vp.height - 300 });   // the keyboard opens
      await p.waitForTimeout(150);
      await p.setViewportSize(vp);                                              // and closes
      await p.waitForTimeout(150);
      const f1 = await p.evaluate(() => document.activeElement.id);
      ok(`${tag}: the keyboard closed, the input lets go (${f0} -> ${f1 || 'none'})`, f0 === 'kbd' && f1 !== 'kbd');
      await vis('[data-act=kbd]').tap();                                        // focused, keyboard not up
      await vis('button[data-key="13"]').tap();
      ok(`${tag}: a key pressed with the keyboard down takes no focus`, await p.evaluate(() => document.activeElement.id !== 'kbd'));
    }
    if (!land) {
      // upright: while the keyboard is up (opened by a tap on the screen), everything but
      // the screen makes way, and comes back when it closes
      const vp = p.viewportSize();
      await p.tap('#screen');
      ok(`${tag}: a tap on the screen opens the keyboard`, await p.evaluate(() => document.activeElement.id === 'kbd'));
      await p.setViewportSize({ width: vp.width, height: vp.height - 330 });   // the keyboard opens
      await p.waitForTimeout(200);
      const r = await p.evaluate(() => ({
        hidden: ['top', 'bottom'].every(id => getComputedStyle(document.getElementById(id)).display === 'none'),
        h: document.getElementById('wrap').getBoundingClientRect().height / innerHeight }));
      ok(`${tag}: keyboard up: everything but the screen makes way (the screen's box ${(r.h * 100).toFixed(0)}% of what is left)`, r.hidden && r.h > 0.99);
      await p.setViewportSize(vp);                                              // and closes
      await p.waitForTimeout(200);
      ok(`${tag}: keyboard down: it all comes back`, await p.$eval('#top', e => getComputedStyle(e).display !== 'none')
         && await p.$eval('#bottom', e => getComputedStyle(e).display !== 'none'));
      await p.tap('#screen');
      ok(`${tag}: and a tap on the screen opens the keyboard again`, await p.evaluate(() => document.activeElement.id === 'kbd'));
      await p.evaluate(() => document.activeElement.blur());
    }

    // the program's own keys: MINES has w a s d as a cross, Space, f and q
    await openMenu();
    await p.selectOption('#prog', 'games/MINES.B8S');
    await p.waitForTimeout(100);
    const pk = await p.evaluate(() => [...document.querySelectorAll('#pkl button, #pkr button')].map(b => b.textContent).join(' '));
    ok(`${tag}: MINES's keys (${pk})`, pk === 'w a s d Space f q');
    ok(`${tag}: Pad is on, and they show`, await p.$eval('#pkl', e => e.getBoundingClientRect().height > 40));
    await fits(p, tag + ' with the keys');
    if (land) {
      const h2 = await p.evaluate(() => document.getElementById('wrap').getBoundingClientRect().height / innerHeight);
      ok(`${tag}: with the keys too, the screen's box has the whole height (${(h2 * 100).toFixed(0)}%)`, h2 > 0.99);
    }
    await runIt('0?# " "$ 0?# " "$ 0?#');                     // an edited program keeps the keys
    await p.tap('#pkl button[data-key="119"]');
    await p.tap('#pkr button[data-key="32"]');
    await vis('[data-act=ctrl]').tap();
    await p.evaluate(() => {
      const k = document.getElementById('kbd');
      k.value = '  b'; k.dispatchEvent(new InputEvent('input', { inputType: 'insertText', bubbles: true }));
    });
    await until(p, /^Ended/, 3000);
    ok(`${tag}: w, Space, and Ctrl then b`, (await screen(p))[0] === '119 32 2', (await screen(p))[0]);
    await openMenu();
    await p.selectOption('#prog', 'games/tweet280/TICTAC.B8S');
    await p.waitForTimeout(100);
    const tt = await p.evaluate(() => [...document.querySelectorAll('#pkr button')].map(b => b.textContent).join(''));
    ok(`${tag}: TICTAC's keys are its board, 1 to 9`, tt === '123456789', tt);
    if (shots) {
      for (const prog of ['games/G2048.B8S', 'games/BREAKOUT.B8S', 'games/tweet280/TICTAC.B8S']) {
        await openMenu();
        await p.selectOption('#prog', prog);
        await p.click('#run');
        await p.waitForTimeout(700);
        await p.screenshot({ path: path.join(shots, `${dev.replace(' ', '')}${land ? '-side' : ''}-${path.basename(prog, '.B8S')}.png`) });
        await vis('[data-act="brk"]').tap();
      }
    }
    ok(`${tag}: no errors in the page`, errs.length === 0, errs.join(' | '));
    await ctx.close();
  }

  await browser.close();
  console.log('page:', bad ? `${bad} FAILED` : 'all pass');
  process.exit(bad ? 1 : 0);
})();
