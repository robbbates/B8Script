// Just enough of a browser to run b8script.html's own scripts under Node, for
// test_lite_page.js, where there is no real one: elements that hold what the page
// puts in them, keys, files, and a clock.
//
// The clock is not real time. Each look at it adds a hundredth of a ms, and when
// the page has nothing to do it jumps to the page's next timer. So a wait of a
// second passes at once, and still counts as a second.
//
// What it can't show: how the page looks. test_page.js, in Chromium, is for that.
'use strict';
const vm = require('vm');

class Element {
  constructor(tag, id = '') {
    this.tagName = tag.toUpperCase(); this.id = id;
    this.children = []; this.dataset = {}; this.style = {}; this.on = {};
    this.textContent = ''; this.hidden = this.disabled = this.readOnly = false;
    this.clientWidth = 800; this.clientHeight = 500;
    const names = new Set();
    this.classList = {
      add: c => names.add(c), remove: c => names.delete(c), contains: c => names.has(c),
      toggle: (c, on = !names.has(c)) => { if (on) names.add(c); else names.delete(c); return on; },
    };
  }
  options() { return this.tagName === 'OPTION' ? [this] : this.children.flatMap(c => c.options()); }
  get value() { return this.tagName === 'SELECT' && this.children.length && !this.options().some(o => o.value === this.v) ? '' : this.v || ''; }
  set value(v) { this.v = v; }
  get textContent() { return this.text; }
  set textContent(s) { this.text = s; this.children = []; }
  set innerHTML(s) { this.html = s; this.children = []; }
  get innerHTML() { return this.html || ''; }
  appendChild(e) { this.children.push(e); return e; }
  addEventListener(type, f) { (this.on[type] = this.on[type] || []).push(f); }
  click() { if (this.onclick && !this.disabled) this.onclick(); }
  getBoundingClientRect() { return { width: 4800, height: 100, top: 0, left: 0 }; }
  focus() {} blur() {} remove() {} select() {} setSelectionRange() {}
}

// Opens the page (its text). saved: localStorage's contents. hash: the address's part after #.
class Page {
  constructor(html, { saved = {}, hash = '' } = {}) {
    this.saved = saved; this.downloads = []; this.now = 0;
    this.todo = [];                                    // timers and messages: { at, f }
    const byId = {}, data = {}, scripts = [];
    for (const m of html.matchAll(/<(\w+)[^>]* id="(\w+)"[^>]*>/g)) {
      byId[m[2]] = new Element(m[1], m[2]);
      byId[m[2]].hidden = / hidden>/.test(m[0]);
    }
    for (const m of html.matchAll(/<script([^>]*)>([^]*?)<\/script>/g)) {
      const id = /id="(\w+)"/.exec(m[1]);
      if (id) byId[id[1]].textContent = m[2]; else scripts.push(m[2]);
    }
    byId.speed.options = () => ['9600', '115200', '0'].map(value => ({ value }));
    byId.speed.children = [0];
    const doc = new Element('document');
    Object.assign(doc, {
      body: new Element('body'), documentElement: new Element('html'), activeElement: null,
      getElementById: id => byId[id] || null,
      createElement: tag => {
        const e = new Element(tag);
        if (tag === 'a') e.click = () => this.downloads.push({ name: e.download, data: e.href.data });
        return e;
      },
      querySelectorAll: () => [],
    });
    const at = (f, ms) => { const t = { at: this.now + Math.max(0, ms || 0), f }; this.todo.push(t); return t; };
    const page = this;
    this.context = vm.createContext({
      window: {}, document: doc, console, Uint8Array, atob, innerHeight: 800, navigator: {}, location: { hash },
      localStorage: { getItem: k => saved[k] ?? null, setItem: (k, v) => { saved[k] = String(v); } },
      performance: { now: () => (this.now += 0.01) },
      setTimeout: at, clearTimeout: t => { this.todo = this.todo.filter(x => x !== t); },
      setInterval: () => 0, clearInterval() {}, requestAnimationFrame() {},
      matchMedia: () => ({ matches: false }), getComputedStyle: () => ({ fontFamily: 'monospace' }),
      MessageChannel: class {
        constructor() { this.port1 = {}; this.port2 = { postMessage: () => at(() => this.port1.onmessage(), 0) }; }
      },
      Blob: class { constructor(parts) { this.data = Buffer.from(parts[0]); } },
      URL: { createObjectURL: blob => blob, revokeObjectURL() {} },
      FileReader: class { readAsArrayBuffer(f) { this.result = f.data; at(() => this.onload(), 0); } },
      addEventListener() {},
    });
    this.byId = byId; this.doc = doc;
    scripts.forEach((s, i) => vm.runInContext(s, this.context, { filename: 'script ' + i }));
  }
  run(ms) {                                            // let the page run for this long
    const end = this.now + ms;
    for (;;) {
      const next = this.todo.reduce((a, b) => (a && a.at <= b.at ? a : b), null);
      if (!next || next.at > end) break;
      this.todo.splice(this.todo.indexOf(next), 1);
      this.now = Math.max(this.now, next.at);
      next.f();
    }
    this.now = Math.max(this.now, end);
  }
  until(what, ms = 60000) {                            // ... until what() is true: gives the ms it took, or fails
    const from = this.now;
    while (!what()) {
      if (this.now - from > ms) throw new Error(`nothing after ${ms} ms: ${this.status()} | ${this.screen().filter(Boolean).slice(-3).join(' | ')}`);
      this.run(1);
    }
    return this.now - from;
  }
  $(id) { return this.byId[id]; }
  eval(s) { return vm.runInContext(s, this.context); }
  pick(id) { this.$('prog').value = id; this.$('prog').onchange(); }
  key(key, ctrlKey = false) {
    for (const f of this.doc.on.keydown) f({ key, ctrlKey, target: this.doc.body, preventDefault() {} });
  }
  type(s, ms = 20) { for (const ch of s) { this.key(ch === '\r' ? 'Enter' : ch); this.run(ms); } }
  screen() { return this.eval('term.rows.map(r => String.fromCharCode(...r).trimEnd())'); }
  status() { return this.$('st').textContent; }
  list() { return this.$('prog').options().map(o => ({ id: o.value, name: o.textContent })); }
}
module.exports = { Page };
