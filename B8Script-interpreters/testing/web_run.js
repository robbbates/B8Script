// Runs web/b8s.js for test_web.py: one JSON request a line on stdin, one JSON
// answer a line on stdout. A request: {prog, inp (both base64), checked, play,
// steps, and optionally timed and plat}. timed is ref.py's list of [n, keys]
// (keys an array of codes), pressed once n characters have been printed, as the
// harnesses press them; keysAt is ref.py's keys_at, [ms, keys]; plat is the layout (progAt, let, linebuf, heaplim).
// An answer: {out (base64), error, why, ds (the data stack's depth)}.
'use strict';
const path = require('path');
const { B8, Play } = require(path.join(__dirname, '..', '..', 'web', 'b8s.js'));
const rl = require('readline').createInterface({ input: process.stdin });
rl.on('line', line => {
  const q = JSON.parse(line);
  const K = q.play ? Play : B8;
  const b = new K(Buffer.from(q.prog, 'base64'),
    { ...(q.plat || {}), inp: Buffer.from(q.inp, 'base64'), checked: q.checked, timed: q.timed || [], keysAt: q.keysAt || [] });
  b.run(q.steps);
  process.stdout.write(JSON.stringify({ out: Buffer.from(b.out).toString('base64'), error: b.error, why: b.why, ds: b.ds.length }) + '\n');
});
