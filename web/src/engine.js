/* Stockfish in a background worker, so the page never waits for it. */
let engineUrl = null, engineSlow = true;
try {                                    // some pages do not allow WebAssembly
  new WebAssembly.Module(new Uint8Array([0, 97, 115, 109, 1, 0, 0, 0]));
  engineSlow = false;
} catch (e) { /* the plain JavaScript engine is used */ }
function engineSource() {
  if (engineUrl) return engineUrl;
  const text = id => document.getElementById(id).textContent;
  const parts = !engineSlow
    ? [`self.engineWasm=Uint8Array.from(atob("${text('sf-wasm').trim()}"),c=>c.charCodeAt(0));`, text('sf-loader')]
    : [text('sf-plain')];
  return engineUrl = URL.createObjectURL(new Blob(parts, { type: 'text/javascript' }));
}

class Engine {
  constructor() { this.tail = Promise.resolve(); this.line = () => {}; }
  start() {
    if (!this.ready) this.ready = this.boot().catch(() => {      // no WebAssembly here: plain JavaScript
      if (!engineSlow) { engineSlow = true; engineUrl = null; }
      return this.boot();
    }).then(() => true, () => false);
    return this.ready;
  }
  boot() {
    return new Promise((ok, no) => {
      if (this.worker) this.worker.terminate();
      const w = this.worker = new Worker(engineSource());
      const late = setTimeout(() => no(new Error('engine timeout')), 15000);
      w.onerror = e => { clearTimeout(late); no(e); };
      w.onmessage = e => {
        const t = String(e.data);
        if (t === 'uciok') { clearTimeout(late); w.onmessage = m => this.line(String(m.data)); ok(); }
      };
      w.postMessage('uci');
    });
  }
  option(name, value) { this.start().then(ok => ok && this.worker.postMessage(`setoption name ${name} value ${value}`)); }
  stop() { if (this.worker) this.worker.postMessage('stop'); }
  /* -> {best: 'e2e4', lines: [{cp | mate, pv}]}; null when no engine runs. */
  go(position, limit) {
    return this.tail = this.tail.then(() => this.start()).then(ok => !ok ? null : new Promise(done => {
      const lines = [];
      this.line = t => {
        if (t.startsWith('info ') && / pv /.test(t) && !/ (lower|upper)bound /.test(t)) {
          const s = t.match(/ score (cp|mate) (-?\d+)/), n = +(t.match(/ multipv (\d+)/) || [0, 1])[1];
          if (s) lines[n - 1] = { [s[1]]: +s[2], pv: t.split(' pv ')[1].trim().split(' ') };
        } else if (t.startsWith('bestmove')) { this.line = () => {}; done({ best: t.split(' ')[1], lines: lines.filter(Boolean) }); }
      };
      this.worker.postMessage('position ' + position);
      this.worker.postMessage('go ' + limit);
    }));
  }
}
