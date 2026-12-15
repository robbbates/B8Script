// B8Script in JavaScript: the interpreter of the web player (b8script.html).
//
// It follows ref.py, the reference interpreter in B8Script-interpreters/testing,
// step for step, so that the test suite can check it byte for byte
// (test_web.py). Two modes:
//   live  (the page): ? waits for real. A wait is not done in a loop; step()
//         throws WAIT and leaves the ? to run again, so the page can give the
//         browser its turn and come back when a key comes or the time is up.
//         The wait for a second Ctrl-C (about 250 ms) is done the same way.
//   test  (test_web.py): input is a list of keys, as in ref.py. 0? (or a line)
//         with no keys left ends the run; n? with none left returns 0 0, and
//         with a key it leaves all of n as the rest, as ref.py does.
//         With play set, any ? with no keys left ends the run (test_games.py).
// Output is bytes, the same bytes ref.py prints: the console escapes are ANSI.
//
// The keyboard, as in ref.py: typed keys (inp) are read only by ?; pressed
// keys (pressed, and timed ones, given as ref.py's timed list) are what the
// break poll looks at. The page types every key but Ctrl-C, and presses
// Ctrl-C, so the break poll sees it and typing ahead is never lost.
//
// The events: [0 error, [1 break, [2 end, [3 idle, as ref.py has them. A body
// of [1 or [3 returns to a stub, a NUL byte at STUB_BRK or STUB_IDLE, below
// the letter page; [0 and [2 return to STUB_END.
'use strict';

const CR = 13;
const STOP = { stop: true };                 // the program ends: [2 runs
const BREAK = { brk: true };                 // a stop by the break key: B, then [2
const HALT = { halt: true };                 // the run stops here, [2 or not (test: no keys left)
const WAIT = { wait: true };                 // a ? is waiting (live mode)
const VERSION = 0;                           // the spec's version count: 0 is 1.0
const DS_MAX = 250, RS_MAX = 120;            // as in ref.py: so that a runaway ends
const STUB_BRK = 0x0010, STUB_IDLE = 0x0011, STUB_END = 0x0012;
const SECOND = 250;                          // ms to wait for a second Ctrl-C
const isDig = c => c >= 48 && c <= 57;
const isHex = c => isDig(c) || (c >= 65 && c <= 70) || (c >= 97 && c <= 102);

class Err {
  constructor(code, place) { this.code = code; this.place = place; }
}

class B8 {
  constructor(prog, o = {}) {
    this.m = new Uint8Array(65536);
    this.progAt = o.progAt ?? 0x9000;
    this.let = o.let ?? 0x8000;
    this.lb = o.linebuf ?? 0x8100;
    this.heaplim = o.heaplim ?? 0xE000;
    this.retbyte = o.retbyte ?? 0xC9;
    this.checked = !!o.checked;
    this.live = !!o.live;
    this.play = !!o.play;
    this.now = o.now || (() => Date.now());
    this.m.set(prog, this.progAt);
    this.m[this.progAt + prog.length] = 0;
    this.ip = this.progAt;
    this.heapcell = this.let + 0x7C;
    this.progend = this.progAt + prog.length + 1;
    this.w(this.heapcell, this.progend);
    this.w(this.progend, this.heaplim);      // the heap limit, in the first heap cell
    // the version-and-flags cell, the second: the version (0 is 1.0) in the high
    // byte; the CPU 0, as this runs on none of its own; bit 0 for checked
    this.vcell = o.vcell ?? (VERSION << 8 | (this.checked ? 1 : 0));
    this.w(this.progend + 2, this.vcell);
    this.undef = new Set();
    if (this.checked) for (let c = 0x41; c <= 0x5A; c++) this.undef.add(c);
    this.at = this.progAt;
    this.ds = [];
    this.rs = [];
    this.inp = Array.from(o.inp || []);      // typed keys not yet read
    this.timed = (o.timed || []).map(([n, k]) => [n, Array.from(typeof k === 'number' ? [k] : k)]);
    // keys pressed when a test's clock gets to their ms: the clock (ms) moves only
    // in a test's n? (not live), as ref.py's keys_at
    this.keysAt = (o.keysAt || []).map(([t, k]) => [t, Array.from(typeof k === 'number' ? [k] : k)])
      .sort((a, b) => a[0] - b[0]);
    this.clock = 0;
    this.pressed = [];                       // pressed keys, for the next look
    this.keybuf = 0;                         // a key held for the next ?
    this.ev = [0, 0, 0, 0];                  // the event cells
    this.pend = null;                        // live: waiting for a second Ctrl-C {until, poll}
    this.out = [];
    this.outLimit = Infinity;
    this.steps = 0;                          // steps run, for the page's 8-bit pace
    this.left = 0;
    this.error = null;                       // the letter of a checked build's error
    this.ended = false;
    this.why = '';                           // why the run ended, for the page
    this.waitAt = -1;                        // the ? that is waiting, and till when
    this.waitUntil = 0;
    this.line = null;                        // an n~? line being typed (live)
  }

  // memory
  w(a, v) { this.m[a & 0xFFFF] = v & 0xFF; this.m[(a + 1) & 0xFFFF] = (v >> 8) & 0xFF; }
  r(a) { return this.m[a & 0xFFFF] | (this.m[(a + 1) & 0xFFFF] << 8); }
  cell(c) { return this.let + 2 * (c - 0x41); }

  // stacks: an empty one is an underflow (s or r) in a checked build, 0 otherwise
  push(v) { this.ds.push(v & 0xFFFF); }
  pop() {
    if (!this.ds.length) { if (this.checked) throw new Err('s', this.at); return 0; }
    return this.ds.pop();
  }
  top() {
    if (!this.ds.length) { if (this.checked) throw new Err('s', this.at); return 0; }
    return this.ds[this.ds.length - 1];
  }
  rpop() {
    if (!this.rs.length) { if (this.checked) { this.rs = []; throw new Err('r', this.at); } return 0; }
    return this.rs.pop();
  }
  static s(v) { return v & 0x8000 ? v - 0x10000 : v; }

  ch() { const c = this.m[this.ip]; this.ip = (this.ip + 1) & 0xFFFF; return c; }
  emit(c) { this.out.push(c & 0xFF); }
  emits(s) { for (let i = 0; i < s.length; i++) this.out.push(s.charCodeAt(i) & 0xFF); }
  pnum(v) { this.emits(String(B8.s(v & 0xFFFF))); }

  skipString() {          // past the closing quote; false if the text ran out first
    for (;;) {
      let c = this.ch();
      if (c === 47) { c = this.ch(); if (c) continue; }
      if (c === 0) return false;
      if (c === 34) return true;
    }
  }

  skipElse() {           // a block completed: skip every else, )( ..., after it
    while (this.m[this.ip] === 40) { this.at = this.ip++; this.skip(40); }   // an N is reported at its (
  }

  skip(opener) {          // to the closer at this level (see ref.py)
    let d = 0;
    const at = this.at;
    for (;;) {
      let c = this.ch();
      if (c === 34 && !this.skipString()) c = 0;
      if (c === 0) {
        if (opener === 92 || !this.checked) throw STOP;
        throw new Err('N', at);
      } else if (c === 40 || c === 91) d++;
      else if (c === 41 || c === 93) {
        if (d === 0) {
          if (this.checked && ((opener === 40 && c === 93) || (opener === 91 && c === 41))) throw new Err('N', at);
          return c;
        }
        d--;
      }
    }
  }

  // ---- the keyboard (see ref.py) ----------------------------------------
  // The page: type a key (for ?), or press one (Ctrl-C, for the break poll).
  type(k) { this.inp.push(k); }
  press(k) { this.pressed.push(k); }
  hasInput() { return this.inp.length > 0 || this.pressed.length > 0; }
  // When the page must come back: a timed ? or the wait for a second Ctrl-C.
  get wake() { return this.pend ? this.pend.until : this.waitAt >= 0 ? this.waitUntil : Infinity; }

  noKey() {               // a ? found no key: wait (live) or stop the run (test)
    if (this.live) throw WAIT;
    this.why = 'input'; throw HALT;
  }

  look() {                // one look at the keyboard: a pressed key, or 0
    while (this.timed.length && this.out.length >= this.timed[0][0]) this.pressed.push(...this.timed.shift()[1]);
    while (this.keysAt.length && this.clock >= this.keysAt[0][0]) this.pressed.push(...this.keysAt.shift()[1]);
    return this.pressed.length ? this.pressed.shift() : 0;
  }

  // Ctrl-C was read. 'event' ([1 is to run), or BREAK to stop. Live, with no second key yet, it
  // starts the wait for one: at the poll it returns 'wait', in a ? it throws
  // WAIT (the ? runs again and finishes it in getk).
  ctlc(poll) {
    if (!this.ev[1]) throw BREAK;
    const second = this.look() || (this.inp.length ? this.inp.shift() : 0);
    if (!second && this.live) {
      this.pend = { until: this.now() + SECOND, poll };
      if (poll) return 'wait';
      throw WAIT;
    }
    return this.ctlcEnd(second);
  }
  ctlcWait() {            // live: the wait for a second key goes on
    const second = this.look() || (this.inp.length ? this.inp.shift() : 0);
    if (!second && this.now() < this.pend.until) throw WAIT;
    this.pend = null;
    return this.ctlcEnd(second);
  }
  ctlcEnd(second) {
    if (second === 3) throw BREAK;
    if (second) this.keybuf = second;
    if (this.keybuf === 3) this.keybuf = 0;
    return 'event';
  }

  poll() {                // the break poll, between commands; the IP is the next character
    const k = this.look();
    if (!k) return;
    this.keybuf = k;
    if (k === 3 && this.ctlc(true) === 'event') this.call(1, this.ip, STUB_BRK);
  }

  getk() {                // a key for ?, or 0 (never Ctrl-C); null when [1 started
    let k;
    if (this.pend) { this.ctlcWait(); k = null; }
    else {
      k = this.keybuf;
      this.keybuf = 0;
      if (!k) k = this.look();
      if (!k && this.inp.length) k = this.inp.shift();
      if (k === 3) { this.ctlc(false); k = null; }
    }
    if (k === null) { this.line = null; this.waitAt = -1; }   // the ? runs again from the start
    return k;
  }

  // n~?: Backspace takes one back and is echoed; CR ends the line, stored and not
  // echoed; any other key is stored and echoed while there is room. null when
  // [1 was started.
  readline(n) {
    n = Math.min(n, 127);
    if (!this.line) this.line = [];
    const buf = this.line;
    for (;;) {
      const c = this.getk();
      if (c === null) return null;
      if (c === 0) this.noKey();
      if (c === CR) break;
      if (c === 8) { if (buf.length) { buf.pop(); this.emit(8); } }
      else if (buf.length < n) { buf.push(c); this.emit(c); }
    }
    buf.push(CR);
    this.m.set(buf, this.lb);
    this.line = null;
    return this.lb;
  }

  // ---- events -------------------------------------------------------------
  call(n, resume, stub) { // run event n's body, coming back to resume ([1 and [3)
    const body = this.ev[n];
    this.ev[n] = 0;
    this.rs.push(resume, body, stub);
    this.ip = body;
  }

  fireEnd() {
    const body = this.ev[2];
    if (!body) return false;
    this.ev[1] = this.ev[2] = 0;
    this.ds = []; this.rs = [STUB_END];
    this.ip = body;
    this.pend = null; this.line = null; this.waitAt = -1;
    return true;
  }

  fireError(e) {          // [0: not for a break, nor for an error in [0's own text
    const body = this.ev[0];
    if (!(this.checked && body && e.code !== 'B')) return false;
    const ip = this.ip, at = this.at;
    this.ip = body;
    this.skip(91);                                  // to just past [0's ]
    const end = this.ip;
    this.ip = ip; this.at = at;
    if (body <= e.place && e.place < end) return false;
    this.ds = [e.place & 0xFFFF, e.code.charCodeAt(0)]; this.rs = [STUB_END];
    this.ip = body;
    return true;
  }

  linecol(place) {
    if (place < this.progAt) return [0, ((place - this.lb) & 0xFFFF) + 1];
    let start = this.progAt, line = 1;
    for (let a = this.progAt; a < place; a++) if (this.m[a] === 10) { line++; start = a + 1; }
    return [line, place - start + 1];
  }

  report(code, place) {
    const [line, col] = this.linecol(place);
    this.emits(`\r\nErr ${code} @ ${line},${col}\r\n`);
    this.emits(`D:${this.ds.length}:`);
    if (this.ds.length > 8) this.emits(' ...');
    for (const v of this.ds.slice(-8)) this.emits(' ' + B8.s(v));
    this.emits(`\r\nR:${this.rs.length}\r\n`);
  }

  escape(c) {             // $ met / and a character from 60h to 7Eh
    if (c >= 0x61 && c <= 0x7A) this.pnum(this.r(this.cell(c)));
    else if (c === 0x7E) {
      if (this.checked && this.ds.length < 3) { this.ds = []; throw new Err('s', this.at); }
      const n = this.ds.length;
      const col = n >= 2 ? this.ds.splice(n - 2, 1)[0] : 0;
      const row = this.ds.length >= 2 ? this.ds.splice(this.ds.length - 2, 1)[0] : 0;
      this.emits(`\x1b[${(row + 1) & 0xFFFF};${(col + 1) & 0xFFFF}H`);
    } else this.emits({ 0x60: '\x1b[?25l', 0x7B: '\x1b[H\x1b[J', 0x7C: '\x1b[?25h', 0x7D: '\x1b[K' }[c]);
  }

  // Run up to n steps. Returns 'run' (steps used up), 'out' (outLimit bytes or
  // more are waiting in out: the page sets it to pace output to a serial line),
  // 'wait', 'end' or 'error'.
  run(n = 5000000) {
    this.left = n;
    for (;;) {
      try {
        return this.loop();
      } catch (e) {
        if (e === WAIT) { this.ip = this.at; return 'wait'; }
        const st = this.ending(e);
        if (st) return st;
      }
    }
  }

  loop() {
    while (this.left > 0) {
      this.left--;
      this.at = this.ip;
      if (this.pend && this.pend.poll) {          // live: Ctrl-C at a poll, waiting for a second key
        if (this.ctlcWait() === 'event') this.call(1, this.ip, STUB_BRK);
        this.at = this.ip;
      }
      this.steps++;
      this.step();
      if (this.checked && this.ds.length > DS_MAX) throw new Err('S', this.at);
      if (this.checked && this.rs.length > RS_MAX) throw new Err('R', this.at);
      if (this.out.length >= this.outLimit) return 'out';
    }
    return 'run';
  }

  // Something stopped the program: [0 or [2 may take over (null: it carries on).
  ending(e) {
    if (e instanceof Err) {
      if (this.fireError(e)) return null;
      this.error = e.code;
      this.report(e.code, e.place);
    } else if (e === BREAK) {
      this.why = 'break';
      if (this.checked) { this.error = 'B'; this.report('B', this.at); }   // the place: where it was seen
    } else if (e === HALT) return this.finish();
    else if (e !== STOP) throw e;
    return this.fireEnd() ? null : this.finish();
  }

  finish() {
    this.ended = true;
    return this.error ? 'error' : 'end';
  }

  // The page's Stop: a stop by the break key, at once ([1 doesn't run; [2
  // does, and a Stop while it runs stops it). Returns as run() does.
  brk() {
    if (this.ended) return this.error ? 'error' : 'end';
    this.pend = null;
    this.at = this.ip;
    return this.ending(BREAK) || 'run';
  }

  storeOk(a, n) { return !this.checked || (this.let <= a && a + n <= this.heaplim); }

  step() {
    const ip = this.ip;
    if (ip === STUB_BRK || ip === STUB_IDLE) {    // a body of [1 or [3 returns here
      this.ip = ip + 1;
      this.ev[ip === STUB_BRK ? 1 : 3] = this.rpop();
      if (ip === STUB_BRK && !this.pop()) { this.why = 'break'; throw STOP; }
      this.ip = this.rpop();
      return;
    }
    const c = this.m[ip];
    if (c === 91) return this.define();
    if (c === 63) return this.keyCmd();
    const rs = this.rs.length;
    this.command();
    // the break polls: a word call, {, a block entered, a true )
    if ((c >= 65 && c <= 90) || c === 123 || ((c === 40 || c === 92) && this.rs.length > rs)
        || (c === 41 && this.rs.length === rs && this.ip !== ip + 1)) this.poll();
  }

  define() {              // [ and a digit 0-3 gives the body to an event, or clears it ([d])
    const n = this.m[(this.ip + 1) & 0xFFFF];
    if (n >= 0x30 && n <= 0x33) {
      this.ip += 2;
      this.ev[n - 0x30] = this.m[this.ip] === 0x5D ? 0 : this.ip;
      this.skip(91);
      return;
    }
    this.command();
  }

  // ? : the count stays on the stack until the ? is done, so that a wait can
  // run the ? again, and so that [1 and [3 find it there.
  keyCmd() {
    this.ip = (this.at + 1) & 0xFFFF;
    const n = B8.s(this.top());
    if (n < 0) {
      const l = this.readline(-n);
      if (l === null) this.call(1, this.at, STUB_BRK);
      else { this.pop(); this.push(l); }
      return;
    }
    let k = this.getk();
    if (k === null) { this.call(1, this.at, STUB_BRK); return; }
    if (n > 0) {                               // n?: ( -- key rest )
      let rest = k ? n : 0;                      // a key at the first look: all of n is left
      if (this.live && this.waitAt === this.at) {  // waiting by the clock
        const left = Math.ceil(this.waitUntil - this.now());
        rest = k ? Math.max(0, Math.min(n, left)) : 0;
        if (!k && left > 0) throw WAIT;
      } else if (!k && this.live) {
        this.waitAt = this.at; this.waitUntil = this.now() + n;
        throw WAIT;
      } else if (!k) {                         // a test: the clock runs to a key or the end
        rest = n;
        if (this.keysAt.length && this.keysAt[0][0] < this.clock + n) {
          const t = Math.max(this.keysAt[0][0], this.clock);
          rest -= t - this.clock;
          this.clock = t;
          let k2 = this.look();
          if (k2 === 3) { this.ctlc(false); k2 = null; }
          if (k2 === null) { this.line = null; this.call(1, this.at, STUB_BRK); return; }
          k = k2;
        }
        if (!k) { this.clock += rest; rest = 0; }
      }
      this.waitAt = -1; this.pop(); this.push(k); this.push(rest);
      return;
    }
    if (k) { this.pop(); this.push(k); return; }
    if (this.ev[3]) { this.call(3, this.at, STUB_IDLE); return; }   // 0? and no key
    this.noKey();
  }

  command() {             // one command, as the spec has it apart from the events
    let c = this.ch();
    if (c === 0) throw STOP;
    if (c >= 128 && this.checked) throw new Err('X', this.at);
    if (c <= 32 || c >= 127) return;
    if (isDig(c)) {
      let v = 0;
      for (;;) {
        v = (v * 10 + c - 48) & 0xFFFF;
        if (!isDig(this.m[this.ip])) break;
        c = this.ch();
      }
      this.push(v);
      return;
    }
    if (c >= 65 && c <= 90) {                                  // A-Z: call a word
      if (this.undef.has(c)) throw new Err('U', this.at);
      this.rs.push(this.ip);
      this.ip = this.r(this.cell(c));
      return;
    }
    if (c >= 97 && c <= 122) { this.push(this.cell(c)); return; }   // a-z: a variable
    let a, b, v;
    switch (c) {
      case 43: b = this.pop(); a = this.pop(); this.push(a + b); break;           // +
      case 45: b = this.pop(); a = this.pop(); this.push(a - b); break;           // -
      case 42: b = this.pop(); a = this.pop(); this.push((a * b) % 65536); break;  // *
      case 47: {                                                                   // /
        if (this.checked && this.ds.length > 1 && this.ds[this.ds.length - 1] === 0) throw new Err('Z', this.at);
        b = B8.s(this.pop()); a = B8.s(this.pop());
        let q, r;
        if (b === 0) { q = 0; r = a; }
        else {
          q = Math.floor(Math.abs(a) / Math.abs(b));
          if ((a < 0) !== (b < 0)) q = -q;
          r = a - q * b;
        }
        this.push(q); this.push(r);
        break;
      }
      case 38: b = this.pop(); a = this.pop(); this.push(a & b); break;           // &
      case 124: b = this.pop(); a = this.pop(); this.push(a | b); break;          // |
      case 94:                                                                    // ^
        // ( n addr -- new ): add n to the cell, store the sum, leave it
        if (this.ds.length > 1 && !this.storeOk(this.ds[this.ds.length - 1], 2)) throw new Err('O', this.at);
        a = this.pop(); b = (this.r(a) + this.pop()) & 0xFFFF; this.w(a, b); this.push(b); break;
      case 126: this.push(-this.pop()); break;                                    // ~
      case 60: case 61: case 62: {                                                // < = >
        b = B8.s(this.pop()); a = B8.s(this.pop());
        this.push((c === 60 ? a < b : c === 61 ? a === b : a > b) ? -1 : 0);
        break;
      }
      case 58: a = this.pop(); this.push(a); this.push(a); break;                 // :
      case 59: this.pop(); break;                                                 // ;
      case 37: b = this.pop(); a = this.pop(); this.push(b); this.push(a); break; // %
      case 123: this.rs.push(this.pop()); break;                                  // {
      case 125: this.push(this.rpop()); break;                                    // }
      case 64: this.push(this.r(this.pop())); break;                              // @
      case 33:                                                                    // !
        if (this.ds.length > 1 && !this.storeOk(this.ds[this.ds.length - 1], 2)) throw new Err('O', this.at);
        a = this.pop(); v = this.pop(); this.w(a, v);
        break;
      case 44: this.push(this.m[this.pop()]); break;                              // ,
      case 46:                                                                    // .
        if (this.ds.length > 1 && !this.storeOk(this.ds[this.ds.length - 1], 1)) throw new Err('O', this.at);
        a = this.pop(); v = this.pop(); this.m[a] = v & 0xFF;
        break;
      case 95: {                                                                  // _
        const h = this.r(this.heapcell);
        if (this.checked && this.ds.length) {
          const e = h + B8.s(this.top());
          if (!(this.progend <= e && e < this.heaplim)) throw new Err('H', this.at);
        }
        const n = this.pop();
        this.push(h); this.w(this.heapcell, h + n);
        break;
      }
      case 40:                                                                    // (
        if (this.pop()) this.rs.push(this.ip);
        else {
          this.skip(c);
          if (this.m[this.ip] === 40) this.rs.push(++this.ip);   // )( : the else runs
        }
        break;
      case 41:                                                                    // )
        if (this.pop()) {
          if (!this.rs.length) { if (this.checked) throw new Err('r', this.at); this.ip = 0; }
          else this.ip = this.rs[this.rs.length - 1];
        } else { this.rpop(); this.skipElse(); }
        break;
      case 92:                                                                    // \
        if (this.pop()) {
          const k = this.skip(c);
          if (k === 41) {                       // the block is left: the next one, )(, runs
            this.rpop();
            if (this.m[this.ip] === 40) this.rs.push(++this.ip);
          } else this.ip = this.rpop();
        }
        break;
      case 91: {                                                                  // [
        const n = this.ch();
        if ((n | 0x20) >= 0x61 && (n | 0x20) <= 0x7A) { this.w(this.cell(n), this.ip); this.undef.delete(n); }
        else if (n !== 32 && this.checked) throw new Err('W', this.ip - 1);   // [4 to [9 too
        else this.push(this.ip);
        this.skip(c);
        break;
      }
      case 93: this.ip = this.rpop(); break;                                      // ]
      case 34:                                                                    // "
        this.push(this.ip);
        if (!this.skipString()) { if (this.checked) throw new Err('Q', this.at); throw STOP; }
        break;
      case 36: {                                                                  // $
        a = this.top();
        for (;;) {
          let k = this.m[a & 0xFFFF]; a++;
          if (k === 34) break;
          if (k === 47) {
            k = this.m[a & 0xFFFF]; a++;
            if (k >= 0x60 && k <= 0x7E) { this.escape(k); continue; }
            if (k === 0x3B) { this.emit(CR); k = 10; }   // /; : the newline, CR LF
            k &= 0xBF;
          } else if (k === 0 && this.checked) throw new Err('Q', this.at);
          this.emit(k);
        }
        this.pop();
        break;
      }
      case 39: this.emit(this.pop()); break;                                      // '
      case 35: this.pnum(this.pop()); break;                                      // #
      case 96: {                                                                  // `
        if (isHex(this.m[this.ip])) {
          a = this.pop();
          for (;;) {
            const h = this.m[this.ip];
            if (!isHex(h)) break;
            this.ip++;
            const l = this.m[this.ip];
            if (!isHex(l)) break;
            this.ip++;
            this.m[a & 0xFFFF] = parseInt(String.fromCharCode(h, l), 16); a++;
          }
          this.m[a & 0xFFFF] = this.retbyte;
          this.push(a);
        } else { this.why = 'mc'; throw HALT; }    // no CPU here to run machine code
        break;
      }
    }
  }
}

// In play mode (test_games.py's Play), a ? with no keys left ends the run.
class Play extends B8 {
  step() {
    if (this.m[this.ip] === 63 && !this.inp.length) { this.why = 'input'; throw HALT; }
    super.step();
  }
}

if (typeof module !== 'undefined') module.exports = { B8, Play };
