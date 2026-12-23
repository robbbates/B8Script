// For test_lite.py: runs lite.js under Node. It reads one job a line on standard
// input, as JSON, and writes one line of JSON for each. Bytes are base64 in both.
//
//   {com, name, disk, lines, keys, limit, idle, fill, echo}   a session, as run.py's
//   {type, com, name, disk}   keys typed at the page's own machine, editing keys and all
//   {cpu: [[state, code], ...]}   single instructions, each from a given state
'use strict';
const { Z80, Disk, Lite } = require('./lite.js');

const b64 = a => Buffer.from(a).toString('base64');
const un64 = s => Uint8Array.from(Buffer.from(s, 'base64'));

function disk(d) {
  const disk = new Disk(d.maxrecs ?? Infinity, d.maxfiles ?? Infinity);
  for (const [name, data] of d.files) disk.put(name, un64(data));
  return disk;
}
function files(disk) {
  return [...disk.files].map(([k, recs]) => [k, b64(Buffer.concat(recs))]);
}

// run.py's keyboard: the keys for a program's looks and the lines typed are two lists.
class Scripted extends Lite {
  constructor(j) {
    super(un64(j.com), j.name, disk(j.disk), { fill: j.fill, bdosT: 0 });
    this.keys = un64(j.keys); this.at = 0;             // at: the next key's place (a program may look a million times)
    this.lines = j.lines.map(l => [...un64(l)]);
    this.idle = j.idle; this.echo = j.echo;
    this.tos = this.nos = null; this.menus = 0;
  }
  menu() {                               // back at the menu: the data stack is as the program left it
    super.menu(); this.menus++;
    this.tos = this.cpu.hl; this.nos = this.cpu.word(this.cpu.sp);
  }
  key() {
    if (this.at < this.keys.length) return this.keys[this.at++];
    if (this.idle !== null && --this.idle < 0) this.end('waits');
    return 0;
  }
  readLine(at) {
    const cr = this.keys.indexOf(13, this.at);
    let line;
    if (this.lines.length) line = this.lines.shift();
    else if (cr >= 0 && !this.atMenu) { line = [...this.keys.subarray(this.at, cr)]; this.at = cr + 1; }
    else { this.end(this.atMenu || this.idle === null ? 'end' : 'waits'); return false; }
    // typed at the real readLine; then its echo is made run.py's
    const max = this.cpu.mem[at], mark = this.out.length;
    this.inp = line.length < max ? [...line, 13] : line.slice(0, max);
    let done;
    do done = super.readLine(at); while (!done && !this.ended && this.inp.length);
    this.out.length = mark;
    // (a line from run.py may have a line feed in it, which ends a line typed at CP/M: put in all of it)
    if (done) { this.cpu.mem[at + 1] = Math.min(line.length, max); this.cpu.mem.set(line.slice(0, max), at + 2); }
    if (done) this.out.push(...(this.echo ? line.slice(0, max) : []), 13);
    return done;
  }
}

function session(j) {
  const m = new Scripted(j);
  let st = 'run';
  while (st === 'run' && m.cpu.t < j.limit) st = m.run(j.limit - m.cpu.t);
  return { out: b64(m.out), how: st === 'end' ? { cpm: 'boot' }[m.why] || m.why : 'timeout',
           files: files(m.disk), lost: m.disk.lost, open: [...m.disk.open], tos: m.tos, nos: m.nos,
           sp: m.cpu.sp, t: m.cpu.t, menus: m.menus, mem: b64(m.cpu.mem) };
}

function typed(j) {
  const m = new Lite(un64(j.com), j.name, disk(j.disk), { bdosT: 0 });
  for (const k of un64(j.type)) m.type(k);
  let st;
  do st = m.run(1e6); while (st === 'run');
  return { out: b64(m.out), how: st === 'end' ? m.why : st, files: files(m.disk) };
}

// state: the registers B C D E H L A F, then IX, IY, SP; memory is a pattern both sides know
function cpu(cases) {
  const m = new Z80(), pattern = m.mem.map((_, i) => i * 7 + (i >> 8) * 13);
  return cases.map(([s, code]) => {
    m.mem.set(pattern);
    m.mem.set(code, 0x4000);
    m.r.set([s[0], s[1], s[2], s[3], s[4], s[5], 0, s[6]]); m.f = s[7];
    m.ix = s[8]; m.iy = s[9]; m.sp = s[10]; m.pc = 0x4000; m.t = 0;
    const before = m.mem.slice();
    if (!m.step()) return null;
    const changed = [];
    if (Buffer.compare(m.mem, before)) for (let i = 0; i < 65536; i++) if (m.mem[i] !== before[i]) changed.push([i, m.mem[i]]);
    return [[...m.r.slice(0, 6), m.a, m.f, m.ix, m.iy, m.sp, m.pc], m.t, changed];
  });
}

require('readline').createInterface({ input: process.stdin }).on('line', l => {
  const j = JSON.parse(l);
  process.stdout.write(JSON.stringify(j.cpu ? cpu(j.cpu) : 'type' in j ? typed(j) : session(j)) + '\n');
});
