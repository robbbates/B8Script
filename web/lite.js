// B8S Lite's machine: LITE.COM itself, on a small Z80 and a tiny CP/M.
//
// Required Notice: Copyright 2026 Robb Bates (https://github.com/robbbates)
// Licence: PolyForm Noncommercial License 1.0.0,
// https://polyformproject.org/licenses/noncommercial/1.0.0
//
// This is NOT a full Z80 or CP/M. It covers what LITE.COM uses and no more:
// the Z80 instructions in lite.asm, and the BDOS calls it makes. Anything else
// stops the machine, with a message that says what it met. So machine code that
// a program calls with ` may not run here: use a real CP/M for that, or an
// emulator such as z80pack.
//
// The model is run.py's (B8Script-interpreters/z80/lite/), in JavaScript, so
// that the two can be checked against each other: test_lite.py does that.
//
// Three classes: Z80 (the CPU), Disk (one CP/M drive, in memory) and Lite (the
// two together, with CP/M's part played by the function bdos). Lite has the same
// face to the page as B8, the interpreter in b8s.js: run, out, type and so on.
'use strict';

// ---------------------------------------------------------------- the CPU
// An instruction's first byte is read as the Z80 itself reads it, in three
// fields of bits: xx yyy zzz. xx picks one of four quarters; in them yyy and zzz
// pick a register, an operation or a condition by its number:
//
//   number      0    1    2    3    4    5    6     7
//   register    B    C    D    E    H    L    (HL)  A
//   pair        BC   DE   HL   SP              (yyy without its last bit)
//   operation   ADD  ADC  SUB  SBC  AND  XOR  OR    CP
//   condition   NZ   Z    NC   C    PO   PE   P     M
//
// step() runs one instruction and adds the clock cycles it takes to t. It gives
// false, and changes nothing, at an instruction that isn't covered.
//
// The flags are four yes/no values: sign, zero, pv (parity or overflow) and carry.
// The Z80's other two, H and N, are only there for DAA, which Lite doesn't use.
class Z80 {
  constructor() {
    this.mem = new Uint8Array(65536);
    this.r = new Uint8Array(8);          // B C D E H L - A, by their numbers
    this.ix = this.iy = this.sp = this.pc = 0;
    this.sign = this.zero = this.pv = this.carry = false;
    this.t = 0;                          // clock cycles so far
  }

  // ---- memory, 16 bits at a time: the low byte first
  word(a) { return this.mem[a & 0xFFFF] | this.mem[(a + 1) & 0xFFFF] << 8; }
  setWord(a, v) { this.mem[a & 0xFFFF] = v; this.mem[(a + 1) & 0xFFFF] = v >> 8; }
  push(v) { this.sp = (this.sp - 2) & 0xFFFF; this.setWord(this.sp, v); }
  pop() { const v = this.word(this.sp); this.sp = (this.sp + 2) & 0xFFFF; return v; }

  // ---- what follows the instruction in the program
  nextByte() { const v = this.mem[this.pc]; this.pc = (this.pc + 1) & 0xFFFF; return v; }
  nextWord() { const v = this.word(this.pc); this.pc = (this.pc + 2) & 0xFFFF; return v; }
  nextSigned() { return this.nextByte() << 24 >> 24; }       // -128 to 127

  // ---- registers by number
  get a() { return this.r[7]; }
  set a(v) { this.r[7] = v; }
  get hl() { return this.pair(2); }
  set hl(v) { this.setPair(2, v); }
  get(n) { return n === 6 ? this.mem[this.hl] : this.r[n]; }
  set(n, v) { if (n === 6) this.mem[this.hl] = v; else this.r[n] = v; }
  pair(n) { return n === 3 ? this.sp : this.r[2 * n] << 8 | this.r[2 * n + 1]; }
  setPair(n, v) {
    if (n === 3) this.sp = v & 0xFFFF;
    else { this.r[2 * n] = v >> 8; this.r[2 * n + 1] = v; }
  }

  // ---- the flags
  // F, as PUSH AF puts it in memory
  get f() { return (this.sign ? 0x80 : 0) | (this.zero ? 0x40 : 0) | (this.pv ? 4 : 0) | (this.carry ? 1 : 0); }
  set f(v) { this.sign = !!(v & 0x80); this.zero = !!(v & 0x40); this.pv = !!(v & 4); this.carry = !!(v & 1); }
  signZero(v) { this.sign = v >= 0x80; this.zero = v === 0; }
  // Even parity: true if v has an even number of 1 bits. (Each line folds the byte in
  // half: the parity of the two halves is the parity of one half XORed with the other.)
  parity(v) { v ^= v >> 4; v ^= v >> 2; v ^= v >> 1; return (v & 1) === 0; }
  condition(n) {
    const flag = [this.zero, this.carry, this.pv, this.sign][n >> 1];
    return n & 1 ? flag : !flag;         // the even ones ask for the flag to be off
  }

  // ---- arithmetic
  // Signed overflow: the operands' signs agree and the answer's doesn't (adding), or
  // the operands' signs differ and the answer's isn't the first one's (subtracting).
  add8(v, c) {
    const a = this.a, sum = a + v + c, res = sum & 0xFF;
    this.signZero(res);
    this.carry = sum > 0xFF;
    this.pv = ((a ^ res) & (v ^ res) & 0x80) !== 0;
    return res;
  }
  sub8(v, c) {
    const a = this.a, dif = a - v - c, res = dif & 0xFF;
    this.signZero(res);
    this.carry = dif < 0;
    this.pv = ((a ^ v) & (a ^ res) & 0x80) !== 0;
    return res;
  }
  logic(res) { this.signZero(res); this.carry = false; this.pv = this.parity(res); return res; }
  operation(n, v) {                      // A with v
    switch (n) {
      case 0: this.a = this.add8(v, 0); break;
      case 1: this.a = this.add8(v, +this.carry); break;
      case 2: this.a = this.sub8(v, 0); break;
      case 3: this.a = this.sub8(v, +this.carry); break;
      case 4: this.a = this.logic(this.a & v); break;
      case 5: this.a = this.logic(this.a ^ v); break;
      case 6: this.a = this.logic(this.a | v); break;
      case 7: this.sub8(v, 0); break;    // CP: a subtraction that keeps only the flags
    }
  }
  // INC and DEC change every flag but the carry
  inc8(v) { v = (v + 1) & 0xFF; this.signZero(v); this.pv = v === 0x80; return v; }
  dec8(v) { v = (v - 1) & 0xFF; this.signZero(v); this.pv = v === 0x7F; return v; }
  adcHL(v) {
    const h = this.hl, sum = h + v + this.carry, res = sum & 0xFFFF;
    this.sign = res >= 0x8000; this.zero = res === 0; this.carry = sum > 0xFFFF;
    this.pv = ((h ^ res) & (v ^ res) & 0x8000) !== 0;
    this.hl = res;
  }
  sbcHL(v) {
    const h = this.hl, dif = h - v - this.carry, res = dif & 0xFFFF;
    this.sign = res >= 0x8000; this.zero = res === 0; this.carry = dif < 0;
    this.pv = ((h ^ v) & (h ^ res) & 0x8000) !== 0;
    this.hl = res;
  }

  // ---- one instruction
  step() {
    const start = this.pc, op = this.nextByte();
    const x = op >> 6, y = op >> 3 & 7, z = op & 7;
    let t = 0;                           // its clock cycles; still 0 at the end: not covered
    if (x === 1 && op !== 0x76) {        // LD r,r'  (76h would be HALT)
      this.set(y, this.get(z));
      t = y === 6 || z === 6 ? 7 : 4;
    } else if (x === 2) {                // ADD ... CP with a register
      this.operation(y, this.get(z));
      t = z === 6 ? 7 : 4;
    } else if (x === 0) t = this.quarter0(op, y, z);
    else if (x === 3) t = this.quarter3(op, y, z);
    if (!t) { this.pc = start; return false; }
    this.t += t;
    return true;
  }

  quarter0(op, y, z) {
    const n = y >> 1;                    // the pair's number
    switch (op) {
      case 0x0A: case 0x1A: this.a = this.mem[this.pair(n)]; return 7;     // LD A,(BC)  LD A,(DE)
      case 0x12: this.mem[this.pair(1)] = this.a; return 7;                // LD (DE),A
      case 0x32: this.mem[this.nextWord()] = this.a; return 13;            // LD (nn),A
      case 0x17: {                                                         // RLA
        const v = this.a << 1 | this.carry;
        this.a = v; this.carry = v > 0xFF; return 4;
      }
      case 0x1F: {                                                         // RRA
        const v = this.a | this.carry << 8;
        this.a = v >> 1; this.carry = (v & 1) === 1; return 4;
      }
      case 0x3F: this.carry = !this.carry; return 4;                       // CCF
      case 0x10: {                                                         // DJNZ
        const d = this.nextSigned();
        if (--this.r[0] === 0) return 8;
        this.pc = (this.pc + d) & 0xFFFF; return 13;
      }
      case 0x18: case 0x20: case 0x28: case 0x30: case 0x38: {             // JR, JR NZ Z NC C
        const d = this.nextSigned();
        if (op !== 0x18 && !this.condition(y - 4)) return 7;
        this.pc = (this.pc + d) & 0xFFFF; return 12;
      }
    }
    switch (z) {
      case 1:
        if (y & 1) {                                                       // ADD HL,pair
          const sum = this.hl + this.pair(n);
          this.hl = sum & 0xFFFF; this.carry = sum > 0xFFFF; return 11;
        }
        this.setPair(n, this.nextWord()); return 10;                       // LD pair,nn
      case 3: this.setPair(n, this.pair(n) + (y & 1 ? -1 : 1) & 0xFFFF); return 6;   // INC pair, DEC pair
      case 4: this.set(y, this.inc8(this.get(y))); return y === 6 ? 11 : 4;          // INC r
      case 5: this.set(y, this.dec8(this.get(y))); return y === 6 ? 11 : 4;          // DEC r
      case 6: this.set(y, this.nextByte()); return y === 6 ? 10 : 7;                 // LD r,n
    }
    return 0;
  }

  quarter3(op, y, z) {
    switch (op) {
      case 0xC3: this.pc = this.nextWord(); return 10;                     // JP
      case 0xC9: this.pc = this.pop(); return 10;                          // RET
      case 0xCD: { const to = this.nextWord(); this.push(this.pc); this.pc = to; return 17; }   // CALL
      case 0xE3: { const v = this.pop(); this.push(this.hl); this.hl = v; return 19; }          // EX (SP),HL
      case 0xE9: this.pc = this.hl; return 4;                              // JP (HL)
      case 0xEB: { const v = this.hl; this.hl = this.pair(1); this.setPair(1, v); return 4; }   // EX DE,HL
      case 0xF1: { const v = this.pop(); this.a = v >> 8; this.f = v & 0xFF; return 10; }       // POP AF
      case 0xF5: this.push(this.a << 8 | this.f); return 11;               // PUSH AF
      case 0xC1: case 0xD1: case 0xE1: this.setPair(y >> 1, this.pop()); return 10;             // POP pair
      case 0xC5: case 0xD5: case 0xE5: this.push(this.pair(y >> 1)); return 11;                 // PUSH pair
      case 0xCB: return this.prefixCB();
      case 0xED: return this.prefixED();
      case 0xDD: return this.prefixIndex('ix');
      case 0xFD: return this.prefixIndex('iy');
    }
    switch (z) {
      case 0: if (!this.condition(y)) return 5; this.pc = this.pop(); return 11;                // RET cc
      case 2: { const to = this.nextWord(); if (this.condition(y)) this.pc = to; return 10; }   // JP cc
      case 4: {                                                                                 // CALL cc
        const to = this.nextWord();
        if (!this.condition(y)) return 10;
        this.push(this.pc); this.pc = to; return 17;
      }
      case 6: this.operation(y, this.nextByte()); return 7;                                     // ADD ... CP with n
    }
    return 0;
  }

  prefixCB() {                           // the shifts and bit tests
    const op = this.nextByte(), y = op >> 3 & 7, z = op & 7, v = this.get(z);
    if (op >= 0x40 && op < 0x80) {                                         // BIT y,r
      this.zero = (v & 1 << y) === 0;
      this.pv = this.zero; this.sign = y === 7 && !this.zero;
      return z === 6 ? 12 : 8;
    }
    if (y !== 2 && y !== 4 || op >= 0x40) return 0;
    const res = (v << 1 | (y === 2 && this.carry)) & 0xFF;                 // RL r (y = 2), SLA r (y = 4)
    this.set(z, res); this.signZero(res);
    this.pv = this.parity(res); this.carry = v >= 0x80;
    return z === 6 ? 15 : 8;
  }

  prefixED() {
    const op = this.nextByte(), n = op >> 4 & 3;
    if ((op & 0xCF) === 0x42) { this.sbcHL(this.pair(n)); return 15; }     // SBC HL,pair
    if ((op & 0xCF) === 0x4A) { this.adcHL(this.pair(n)); return 15; }     // ADC HL,pair
    if (op === 0x7B) { this.sp = this.word(this.nextWord()); return 20; }  // LD SP,(nn)
    if (op === 0xA0) {                                                     // LDI
      this.mem[this.pair(1)] = this.mem[this.hl];
      for (const [p, d] of [[1, 1], [2, 1], [0, -1]]) this.setPair(p, this.pair(p) + d & 0xFFFF);
      this.pv = this.pair(0) !== 0;
      return 16;
    }
    return 0;
  }

  prefixIndex(reg) {                     // the instructions on IX and IY
    const op = this.nextByte(), y = op >> 3 & 7, z = op & 7;
    switch (op) {
      case 0x21: this[reg] = this.nextWord(); return 14;                   // LD IX,nn
      case 0x23: this[reg] = this[reg] + 1 & 0xFFFF; return 10;            // INC IX
      case 0x2B: this[reg] = this[reg] - 1 & 0xFFFF; return 10;            // DEC IX
      case 0xE1: this[reg] = this.pop(); return 14;                        // POP IX
      case 0xE5: this.push(this[reg]); return 15;                          // PUSH IX
      case 0xE9: this.pc = this[reg]; return 8;                            // JP (IX)
    }
    if (op >> 6 !== 1 || (y === 6) === (z === 6)) return 0;
    const at = this[reg] + this.nextSigned() & 0xFFFF;
    if (z === 6) this.r[y] = this.mem[at];                                 // LD r,(IX+d)
    else this.mem[at] = this.r[z];                                         // LD (IX+d),r
    return 19;
  }
}

// ---------------------------------------------------------------- the disk
// One CP/M drive, as far as Lite's editor uses it: files by their 11-character
// name (8 for the name and 3 for the type, padded with spaces), each a whole
// number of 128-byte records. The tests can make the disk full (maxrecs, in
// records) or its directory (maxfiles); the page's has no limits.
// open: the files made and not closed. lost: the records no longer free because
// such a file was deleted: its directory entry never got its blocks, so CP/M
// frees them only at a warm boot.
const REC = 128, CTRLZ = 0x1A;

class Disk {
  constructor(maxrecs = Infinity, maxfiles = Infinity) {
    this.files = new Map();              // name -> an array of records
    this.maxrecs = maxrecs; this.maxfiles = maxfiles;
    this.open = new Set(); this.lost = 0;
  }
  static key(name) {                     // 'HILO.B8S' as 'HILO    B8S'
    const [n, t = ''] = name.split('.');
    return n.padEnd(8) + t.padEnd(3);
  }
  put(name, bytes) {                     // the last record is filled up with ^Z
    const recs = [];
    for (let i = 0; i < bytes.length; i += REC) {
      const rec = new Uint8Array(REC).fill(CTRLZ);
      rec.set(bytes.slice(i, i + REC));
      recs.push(rec);
    }
    this.files.set(Disk.key(name), recs);
  }
  get(name) {                            // the file's bytes, or null
    const recs = this.files.get(Disk.key(name));
    if (!recs) return null;
    const all = new Uint8Array(recs.length * REC);
    recs.forEach((rec, i) => all.set(rec, i * REC));
    return all;
  }
  text(name) {                           // its text: up to its first ^Z
    const all = this.get(name);
    if (!all) return null;
    const end = all.indexOf(CTRLZ);
    return end < 0 ? all : all.slice(0, end);
  }
  used() {
    let n = this.lost;
    for (const recs of this.files.values()) n += recs.length;
    return n;
  }
}

// ---------------------------------------------------------------- Lite on CP/M
// LITE.COM is loaded at 0100h, as CP/M's command line LITE NAME.B8S leaves it: the
// file's name is in the FCB (file control block) at 005Ch. The jump at 0005h goes to
// the BDOS, at the top of memory. There is no BDOS there: when the CPU gets to that
// address, the function bdos does what the call asks for, and returns for it.
const BDOS = 0xE406, FCB = 0x5C;

// The Z80's clock, in Hz: an RC2014's. The page runs it at this pace.
const CLOCK = 7372800;

// A BDOS call's clock cycles. A real one runs a few hundred instructions of CP/M; this
// is about what a look at the keyboard takes, and it makes each ms that n? counts (256
// turns of 22 cycles, and one look) 1 ms at 7.3728 MHz.
const BDOS_T = 1550;

class Lite {
  // com: LITE.COM's bytes. name: the file on the command line. disk: a Disk.
  // opts, for the tests: fill, what memory holds at the start; bdosT, a call's cycles.
  constructor(com, name, disk, opts = {}) {
    const cpu = this.cpu = new Z80(), mem = cpu.mem;
    this.disk = disk;
    this.bdosT = opts.bdosT ?? BDOS_T;
    mem.fill(opts.fill || 0);
    mem.fill(0, 0, 0x100);
    mem.set(com, 0x100);
    mem.set([0xC3, BDOS & 0xFF, BDOS >> 8], 5);
    const key = Disk.key(name);
    for (let i = 0; i < 11; i++) { mem[FCB + 1 + i] = key.charCodeAt(i); mem[FCB + 17 + i] = 32; }
    cpu.sp = 0xE3F0; cpu.setWord(cpu.sp, 0);   // a RET from LITE.COM would go to 0, back to CP/M
    cpu.pc = 0x100;
    // The menu of Lite's editor starts with LD SP,(0006h): ED 7B 06 00, found nowhere else
    this.menuAt = 0x100 + com.findIndex((b, i) => b === 0xED && com[i + 1] === 0x7B && com[i + 2] === 6 && com[i + 3] === 0);
    this.dma = 0x80;                     // where records are read and written
    this.inp = [];                       // keys typed and not yet taken
    this.out = [];                       // printed, not yet taken by the page
    this.outLimit = Infinity;            // run stops when out holds this many
    this.line = null;                    // the line BDOS 10 is reading, or null
    this.atMenu = false;                 // is that line one for the editor's menu?
    this.wrote = false;                  // a W has written the file (the page puts it back)
    this.ended = false; this.why = '';   // why: 'cpm' (back to CP/M), 'off', or what stopped it
    this.wake = Infinity;                // (B8's: when a wait ends by itself. Here none does)
  }

  get steps() { return this.cpu.t; }     // the page counts Lite's time in clock cycles
  type(k) { this.inp.push(k); }
  press(k) { this.type(k); }             // Ctrl-C is a key like any other
  hasInput() { return this.inp.length > 0; }
  brk() { this.end('off'); }             // Stop: the machine is switched off
  end(why) { this.ended = true; this.why = why; return 'end'; }

  // Run for n clock cycles, or until there is something for the page to do.
  // Gives 'run' (more to do), 'wait' (a line is being typed) or 'end'.
  run(n) {
    const cpu = this.cpu, until = cpu.t + n;
    if (this.ended) return 'end';
    while (cpu.t < until) {
      if (cpu.pc === BDOS) {
        const done = this.bdos();
        if (this.ended) return 'end';
        if (done) {                      // return from the call. A real one keeps none of BC, DE and HL
          for (const p of [0, 1, 2]) cpu.setPair(p, 0xA5A5);
          cpu.pc = cpu.pop();
          cpu.t += this.bdosT;
        }
        if (this.out.length >= this.outLimit) return 'run';
        if (!done && !this.inp.length) return 'wait';
        continue;
      }
      if (cpu.pc === 0) return this.end('cpm');
      if (cpu.pc === this.menuAt) this.menu();
      if (!cpu.step()) {
        const hex = (v, n) => v.toString(16).toUpperCase().padStart(n, '0') + 'h';
        return this.end(`a Z80 instruction this page doesn't have (${hex(cpu.mem[cpu.pc], 2)} at ${hex(cpu.pc, 4)})`);
      }
    }
    return 'run';
  }
  menu() { this.atMenu = true; }

  key() { return this.inp.length ? this.inp.shift() : 0; }       // a look at the keyboard

  // The BDOS call in register C, with DE. True when it is done; false while a line is typed.
  bdos() {
    const cpu = this.cpu, disk = this.disk, call = cpu.r[1], de = cpu.pair(1);
    switch (call) {
      case 6:                            // the console: E = FFh a look at the keyboard, else print E
        if (cpu.r[3] === 0xFF) cpu.a = this.key(); else this.out.push(cpu.r[3]);
        return true;
      case 10: return this.readLine(de);
      case 26: this.dma = de; return true;                // where records go
    }
    // the rest are about a file: its name is in the FCB at DE
    let name = '';
    for (let i = 1; i <= 11; i++) name += String.fromCharCode(cpu.mem[de + i] & 0x7F);
    const recs = disk.files.get(name);
    const extent = de + 12, record = de + 32;             // the next record's number, in two parts:
    const n = cpu.mem[extent] * 128 + cpu.mem[record];    //   128 records are an extent
    const next = () => { if (++cpu.mem[record] === 128) { cpu.mem[record] = 0; cpu.mem[extent]++; } };
    switch (call) {
      case 15: cpu.a = recs ? 0 : 0xFF; return true;      // open
      case 16:                                            // close
        cpu.a = recs ? 0 : 0xFF;
        if (disk.open.delete(name)) this.wrote = true;
        return true;
      case 19:                                            // delete
        cpu.a = recs ? 0 : 0xFF;
        if (disk.open.delete(name)) disk.lost += recs.length;
        disk.files.delete(name);
        return true;
      case 20:                                            // read the next record: 1 is the end of the file
        if (!recs || n >= recs.length) { cpu.a = 1; return true; }
        cpu.mem.set(recs[n], this.dma);
        next(); cpu.a = 0; return true;
      case 21:                                            // write the next record: 2 is a full disk
        if (!recs) { this.end('a write to a file that was never made'); return false; }
        if (n >= recs.length && disk.used() >= disk.maxrecs) { cpu.a = 2; return true; }
        recs[n] = cpu.mem.slice(this.dma, this.dma + REC);
        next(); cpu.a = 0; return true;
      case 22:                                            // make: FFh is a full directory
        if (recs) { this.end('a make of a file that is there already'); return false; }
        if (disk.files.size >= disk.maxfiles) { cpu.a = 0xFF; return true; }
        disk.files.set(name, []); disk.open.add(name);
        cpu.a = 0; return true;
    }
    this.end(`a CP/M call this page doesn't have (BDOS ${call})`);
    return false;
  }

  // BDOS 10: a line from the keyboard into the buffer at `at`: the most it may hold, then
  // the count, then the text. It ends with Return, or when it is full, and prints a CR.
  // The editing keys are those Lite's README names, shown as CP/M 2.2 shows them:
  // Backspace, DEL (which prints the character it takes out), ^U, ^X and ^R. A Ctrl-C as
  // the first key goes back to CP/M. One key a call, so that the page can keep up.
  readLine(at) {
    const cpu = this.cpu, print = s => { for (const ch of s) this.out.push(ch.charCodeAt(0)); };
    if (!this.line) this.line = [];
    if (!this.inp.length) return false;
    const line = this.line, k = this.inp.shift() & 0x7F;
    const width = () => asTyped(line).length;
    const erase = n => print('\b \b'.repeat(n));
    let full = false;
    switch (k) {
      case 10: case 13: full = true; break;
      case 8: { const w = width(); line.pop(); erase(w - width()); break; }
      case 127: if (line.length) print(asTyped([line.pop()])); break;
      case 24: erase(width()); line.length = 0; break;                     // ^X: wipe the line out
      case 21: print('#\r\n'); line.length = 0; break;                     // ^U: start again below
      case 18: print('#\r\n' + asTyped(line)); break;                        // ^R: show it again below
      default: {
        const w = width();
        line.push(k);
        print(asTyped(line).slice(w));
        if (k === 3 && line.length === 1) { this.end('cpm'); return false; }
        full = line.length >= cpu.mem[at];
      }
    }
    if (!full) return false;
    cpu.mem[at + 1] = line.length;
    cpu.mem.set(line, at + 2);
    print('\r');
    this.line = null; this.atMenu = false;
    return true;
  }
}

// A typed line as CP/M shows it: a tab goes to the next column of 8, and any other
// control character is ^ and its letter.
function asTyped(line) {
  let s = '';
  for (const k of line) {
    if (k === 9) s += ' '.repeat(8 - s.length % 8);
    else if (k < 32) s += '^' + String.fromCharCode(k + 64);
    else s += String.fromCharCode(k);
  }
  return s;
}

if (typeof module !== 'undefined') module.exports = { Z80, Disk, Lite, CLOCK };
