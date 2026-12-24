/* Draws the board on a canvas, in 3D (pre-rendered pictures) or 2D. */
const THEMES = {
  teal: { name: 'Royal Teal', light: '#c4a47a', dark: '#2b6265', edge: '#402a20' },
  wood: { name: 'Classic Wood', light: '#e6cca4', dark: '#8a5e40', edge: '#462a1a' },
  crimson: { name: 'Crimson Court', light: '#d6c4ac', dark: '#483e3f', edge: '#221c1e' },
  neon: { name: 'Neon Night', light: '#565a7a', dark: '#26273c', edge: '#2b2358' },
  classic: { name: 'Classic', light: '#f0d9b5', dark: '#a1775a', edge: '#2e2018', flat: true },
};
const SIZE_2D = { P: .8, N: .91, B: .93, R: .87, Q: .97, K: 1 };
const VIEW_3D = { y: 92, w: 664, h: 556 };        // the part of the picture that is shown
const FLAT = { m: 26, q: 76.5, w: 664, h: 664 };  // margin and square of the 2D board

const picture = src => new Promise((ok, no) => {
  const i = new Image();
  i.onload = () => (i.decode ? i.decode().catch(() => {}) : Promise.resolve()).then(() => ok(i));
  i.onerror = no;
  i.src = src;
});

class BoardView {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.probe = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true });
    this.sets = {};
    this.state = { pos: parseFen(START), last: null, selected: null, targets: [], flip: false };
    this.three = true;
    new ResizeObserver(() => this.fit()).observe(canvas.parentElement);
  }

  async use(theme, three) {
    const want = this.want = theme + three;
    if (!this.sets[theme]) this.sets[theme] = await this.load(theme);
    if (this.want !== want) return;                 // another theme was chosen meanwhile
    this.theme = theme; this.three = three && !THEMES[theme].flat;
    // Big pictures of themes that are not in use are let go.
    for (const t in this.sets) if (t !== theme) delete this.sets[t];
    this.fit();
  }
  async load(theme) {
    const a = ASSETS[theme];
    if (theme === 'classic') {
      const out = {};
      await Promise.all(Object.keys(a).map(async k => { out[k] = await picture(a[k]); }));
      return { icon: (g, k, x, y, s) => g.drawImage(out[k], x, y, s, s) };
    }
    const [atlas, plate] = await Promise.all([picture(a.atlas), picture(a.board)]);
    if (!this.shadows) this.shadows = await picture(ASSETS.shadows.img);
    const d = a.data;
    return { ...d, atlas, plate, icon: (g, k, x, y, s) => g.drawImage(atlas, ...d.icons[k], x, y, s, s) };
  }
  get set() { return this.sets[this.theme]; }

  fit() {
    const v = this.three ? VIEW_3D : FLAT, box = this.canvas.parentElement;
    box.style.setProperty('--ratio', v.w / v.h);
    const w = this.canvas.clientWidth, dpr = Math.min(3, window.devicePixelRatio || 1);
    if (!w) return;
    this.scale = w * dpr / v.w;
    this.canvas.width = Math.round(v.w * this.scale);
    this.canvas.height = Math.round(v.h * this.scale);
    this.draw();
  }

  /* file and rank as seen from the front */
  seen(s) { return this.state.flip ? [7 - fileOf(s), 7 - rankOf(s)] : [fileOf(s), rankOf(s)]; }
  corner(f, r, u, w) {
    const c = this.set.corners, [ax, ay] = c[r][f], [bx, by] = c[r][f + 1], [dx, dy] = c[r + 1][f], [cx, cy] = c[r + 1][f + 1];
    const lx = ax + (bx - ax) * u, ly = ay + (by - ay) * u, hx = dx + (cx - dx) * u, hy = dy + (cy - dy) * u;
    return [lx + (hx - lx) * w, ly + (hy - ly) * w];
  }
  center(s) {
    const [f, r] = this.seen(s);
    return this.three ? this.set.base[r][f] : [FLAT.m + (f + .5) * FLAT.q, FLAT.m + (7.5 - r) * FLAT.q];
  }
  key(c, s) { const [f, r] = this.seen(s); return (isWhite(c) ? 'w' : 'b') + c.toUpperCase() + f + r; }

  set_(state) { Object.assign(this.state, state); this.draw(); }
  slide(m) {                                         // the piece glides to its square
    if (matchMedia('(prefers-reduced-motion: reduce)').matches || !m) return this.draw();
    const [ax, ay] = this.center(m.from), [bx, by] = this.center(m.to), t0 = performance.now();
    const token = this.token = {};
    const go = now => {
      if (this.token !== token) return;
      const t = Math.min(1, (now - t0) / 190), e = 1 - (1 - t) ** 3;
      this.moving = t < 1 ? { s: m.to, dx: (ax - bx) * (1 - e), dy: (ay - by) * (1 - e) } : null;
      this.draw();
      if (t < 1) requestAnimationFrame(go);
    };
    go(t0);
  }

  draw() {
    if (!this.set || !this.scale) return;
    const g = this.ctx, k = this.scale;
    g.setTransform(k, 0, 0, k, 0, 0);
    g.imageSmoothingQuality = 'high';
    if (this.three) { g.translate(0, -VIEW_3D.y); this.draw3D(g); } else this.draw2D(g);
  }

  draw3D(g) {
    const { pos, last, selected, targets, flip } = this.state, set = this.set;
    g.drawImage(set.plate, 0, 0, 664, 688);
    g.fillStyle = '#d6b274'; g.font = '600 13px system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    for (let i = 0; i < 8; i++) {
      const j = flip ? 7 - i : i;
      g.fillText(FILES[j], ...set.files[i]); g.fillText(j + 1, ...set.ranks[i]);
    }
    const poly = pts => pts.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p));
    const square = (s, inset) => { const [f, r] = this.seen(s), a = inset, b = 1 - inset; return [[a, a], [b, a], [b, b], [a, b]].map(p => this.corner(f, r, ...p)); };
    const fill = (s, color) => { g.fillStyle = color; g.beginPath(); poly(square(s, .015)); g.fill(); };
    if (last) { fill(last.from, '#ffc44669'); fill(last.to, '#ffc44669'); }
    if (inCheck(pos)) fill(kingOf(pos, pos.white), '#eb3028a5');
    if (selected !== null) fill(selected, '#60ecc882');
    g.fillStyle = '#ffd678d7';
    for (const t of new Set(targets)) {
      const [f, r] = this.seen(t);
      g.beginPath();
      if (pos.b[t]) { poly(square(t, .02)); g.closePath(); poly(square(t, .11).reverse()); g.closePath(); }
      else poly(Array.from({ length: 28 }, (_, i) => this.corner(f, r, .5 + .15 * Math.cos(i * Math.PI / 14), .5 + .15 * Math.sin(i * Math.PI / 14))));
      g.fill();
    }
    const list = this.pieces().sort((a, b) => b.r - a.r || Math.abs(b.f - 3.5) - Math.abs(a.f - 3.5));
    const mv = this.moving, put = (key, s) => {
      const [x, y, w, h, ox, oy] = set.sprites[key], d = mv && mv.s === s ? mv : { dx: 0, dy: 0 };
      g.drawImage(set.atlas, x, y, w, h, ox + d.dx, oy + d.dy, w, h);
    };
    for (const p of list) {
      const [x, y, w, h, ox, oy] = ASSETS.shadows.at['s' + this.key(p.c, p.s).slice(1)], d = mv && mv.s === p.s ? mv : { dx: 0, dy: 0 };
      g.drawImage(this.shadows, x, y, w, h, ox + d.dx, oy + d.dy, w, h);
    }
    for (const p of list) if (!mv || mv.s !== p.s) put(this.key(p.c, p.s), p.s);
    if (mv && pos.b[mv.s]) put(this.key(pos.b[mv.s], mv.s), mv.s);
  }

  draw2D(g) {
    const { pos, last, selected, targets, flip } = this.state, t = THEMES[this.theme], { m, q } = FLAT;
    g.clearRect(0, 0, FLAT.w, FLAT.h);
    g.fillStyle = t.edge; g.beginPath(); g.roundRect ? g.roundRect(0, 0, FLAT.w, FLAT.h, 8) : g.rect(0, 0, FLAT.w, FLAT.h); g.fill();
    g.fillStyle = '#e8dcc6'; g.font = '600 14px system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    for (let i = 0; i < 8; i++) {
      const j = flip ? 7 - i : i;
      g.fillText(FILES[j], m + (i + .5) * q, FLAT.h - m / 2); g.fillText(j + 1, m / 2, m + (7.5 - i) * q);
    }
    const at = s => { const [x, y] = this.center(s); return [x - q / 2, y - q / 2]; };
    for (let s = 0; s < 64; s++) {
      const [x, y] = at(s);
      g.fillStyle = (fileOf(s) + rankOf(s)) % 2 ? t.light : t.dark; g.fillRect(x, y, q + .3, q + .3);
      const c = s === selected ? '#60ecc8a0' : last && (s === last.from || s === last.to) ? '#ffd24690' : null;
      if (c) { g.fillStyle = c; g.fillRect(x, y, q, q); }
    }
    if (inCheck(pos)) { g.fillStyle = '#e63028b0'; g.fillRect(...at(kingOf(pos, pos.white)), q, q); }
    for (const p of this.pieces()) {
      const L = p.c.toUpperCase(), h = q * .97 * (this.theme === 'classic' ? .88 : SIZE_2D[L]), [cx, cy] = this.center(p.s);
      const d = this.moving && this.moving.s === p.s ? this.moving : { dx: 0, dy: 0 };
      this.set.icon(g, (isWhite(p.c) ? 'w' : 'b') + L, cx - h / 2 + d.dx, cy - h / 2 + (q - h) / 6 + d.dy, h);
    }
    for (const s of new Set(targets)) {
      const [x, y] = this.center(s);
      g.beginPath();
      if (pos.b[s]) { g.strokeStyle = '#ffd678'; g.lineWidth = 5; g.strokeRect(x - q / 2 + 3, y - q / 2 + 3, q - 6, q - 6); }
      else { g.fillStyle = '#ffd678dd'; g.strokeStyle = '#0006'; g.lineWidth = 1.5; g.arc(x, y, q * .14, 0, 7); g.fill(); g.stroke(); }
    }
  }
  pieces() {
    const out = [];
    this.state.pos.b.forEach((c, s) => { if (c) { const [f, r] = this.seen(s); out.push({ c, s, f, r }); } });
    return out;
  }

  /* The square a tap means. In 3D a tall piece hides part of the squares behind it,
     so of the pieces under the finger the nearest one that can move is meant. */
  pick(ev, usable = () => true) {
    if (!this.set) return null;
    const b = this.canvas.getBoundingClientRect(), v = this.three ? VIEW_3D : FLAT;
    const x = (ev.clientX - b.left) * v.w / b.width, y = (ev.clientY - b.top) * v.h / b.height + (this.three ? v.y : 0);
    if (!this.three) {
      let f = Math.floor((x - v.m) / v.q), r = 7 - Math.floor((y - v.m) / v.q);
      if (f < 0 || f > 7 || r < 0 || r > 7) return null;
      if (this.state.flip) { f = 7 - f; r = 7 - r; }
      return r * 8 + f;
    }
    let ground = null;
    for (let s = 0; s < 64; s++) {
      const [f, r] = this.seen(s), p = [[0, 0], [1, 0], [1, 1], [0, 1]].map(c => this.corner(f, r, ...c));
      if (p.every((a, i) => { const n = p[(i + 1) % 4]; return (n[0] - a[0]) * (y - a[1]) - (n[1] - a[1]) * (x - a[0]) <= 0; })) { ground = s; break; }
    }
    const over = this.pieces().filter(p => this.solid(this.key(p.c, p.s), x, y)).sort((a, c) => a.r - c.r).map(p => p.s);
    const { selected, targets } = this.state;
    if (selected !== null) for (const s of [ground, ...over]) if (s !== null && targets.includes(s)) return s;
    const all = ground === null || over.includes(ground) ? over : [...over, ground];
    return all.find(s => this.state.pos.b[s] && usable(s)) ?? over[0] ?? ground;
  }
  solid(key, px, py) {
    const [x, y, w, h, ox, oy] = this.set.sprites[key], dx = Math.floor(px - ox), dy = Math.floor(py - oy);
    if (dx < 0 || dy < 0 || dx >= w || dy >= h) return false;
    this.probe.clearRect(0, 0, 1, 1);
    this.probe.drawImage(this.set.atlas, x + dx, y + dy, 1, 1, 0, 0, 1, 1);
    return this.probe.getImageData(0, 0, 1, 1).data[3] > 90;
  }
}
