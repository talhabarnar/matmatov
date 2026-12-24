/* Chess rules. Squares are 0..63, a1 = 0, h8 = 63. White pieces are capitals. */
const FILES = 'abcdefgh';
const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';
const fileOf = s => s & 7, rankOf = s => s >> 3;
const sqName = s => FILES[s & 7] + ((s >> 3) + 1);
const isWhite = p => p < 'a';
const N_STEP = [[1, 2], [2, 1], [2, -1], [1, -2], [-1, -2], [-2, -1], [-2, 1], [-1, 2]];
const K_STEP = [[1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1], [0, -1], [1, -1]];
const R_DIR = [[1, 0], [0, 1], [-1, 0], [0, -1]], B_DIR = [[1, 1], [-1, 1], [-1, -1], [1, -1]];
const step = (s, d) => {
  const f = (s & 7) + d[0], r = (s >> 3) + d[1];
  return f < 0 || f > 7 || r < 0 || r > 7 ? -1 : r * 8 + f;
};

function parseFen(fen) {
  const [rows, turn, castle, ep, half, full] = fen.split(' ');
  const b = Array(64).fill('');
  rows.split('/').forEach((row, i) => {
    let f = 0;
    for (const c of row) if (c > '0' && c < '9') f += +c; else b[(7 - i) * 8 + f++] = c;
  });
  return { b, white: turn === 'w', castle: castle === '-' ? '' : castle,
    ep: ep && ep !== '-' ? FILES.indexOf(ep[0]) + (ep[1] - 1) * 8 : -1, half: +half || 0, full: +full || 1 };
}

function toFen(p) {
  let s = '';
  for (let r = 7; r >= 0; r--) {
    let e = 0;
    for (let f = 0; f < 8; f++) {
      const c = p.b[r * 8 + f];
      if (c) { s += (e || '') + c; e = 0; } else e++;
    }
    s += (e || '') + (r ? '/' : '');
  }
  return `${s} ${p.white ? 'w' : 'b'} ${p.castle || '-'} ${p.ep < 0 ? '-' : sqName(p.ep)} ${p.half} ${p.full}`;
}

const copyPos = p => ({ ...p, b: p.b.slice() });

/* Squares the piece on s attacks. */
function attacks(p, s) {
  const c = p.b[s], out = [];
  if (!c) return out;
  const k = c.toLowerCase();
  if (k === 'p') {
    const d = isWhite(c) ? 1 : -1;
    for (const f of [-1, 1]) { const t = step(s, [f, d]); if (t >= 0) out.push(t); }
  } else if (k === 'n' || k === 'k') {
    for (const d of k === 'n' ? N_STEP : K_STEP) { const t = step(s, d); if (t >= 0) out.push(t); }
  } else {
    for (const d of k === 'r' ? R_DIR : k === 'b' ? B_DIR : [...R_DIR, ...B_DIR])
      for (let t = step(s, d); t >= 0; t = step(t, d)) { out.push(t); if (p.b[t]) break; }
  }
  return out;
}

function attacked(p, s, byWhite) {
  const is = (t, k) => t >= 0 && p.b[t] === (byWhite ? k.toUpperCase() : k);
  const d = byWhite ? -1 : 1;
  if (is(step(s, [-1, d]), 'p') || is(step(s, [1, d]), 'p')) return true;
  if (N_STEP.some(q => is(step(s, q), 'n')) || K_STEP.some(q => is(step(s, q), 'k'))) return true;
  for (const [dirs, k] of [[R_DIR, 'r'], [B_DIR, 'b']])
    for (const q of dirs) {
      let t = step(s, q);
      while (t >= 0 && !p.b[t]) t = step(t, q);
      if (is(t, k) || is(t, 'q')) return true;
    }
  return false;
}

const kingOf = (p, white) => p.b.indexOf(white ? 'K' : 'k');
const inCheck = (p, white = p.white) => attacked(p, kingOf(p, white), !white);

/* A move: {from, to, promo, cap (captured letter), ep, castle}. */
function play(p, m) {
  const n = copyPos(p), c = n.b[m.from], w = p.white;
  n.b[m.from] = '';
  n.b[m.to] = m.promo ? (w ? m.promo.toUpperCase() : m.promo) : c;
  if (m.ep) n.b[m.to + (w ? -8 : 8)] = '';
  if (m.castle) {
    const r = m.from - fileOf(m.from), [a, z] = m.castle === 'K' ? [7, 5] : [0, 3];
    n.b[r + z] = n.b[r + a]; n.b[r + a] = '';
  }
  const lost = { 4: 'KQ', 0: 'Q', 7: 'K', 60: 'kq', 56: 'q', 63: 'k' };
  for (const s of [m.from, m.to]) if (lost[s]) for (const x of lost[s]) n.castle = n.castle.replace(x, '');
  const pawn = c.toLowerCase() === 'p';
  n.ep = pawn && Math.abs(m.to - m.from) === 16 ? (m.from + m.to) / 2 : -1;
  n.half = pawn || m.cap ? 0 : p.half + 1;
  if (!w) n.full++;
  n.white = !w;
  return n;
}

function legalMoves(p, from = -1) {
  const out = [], w = p.white;
  const add = m => { const n = play(p, m); if (!inCheck(n, w)) out.push(m); };
  for (let s = 0; s < 64; s++) {
    const c = p.b[s];
    if (!c || isWhite(c) !== w || (from >= 0 && s !== from)) continue;
    const k = c.toLowerCase();
    if (k === 'p') {
      const d = w ? 8 : -8, last = w ? 7 : 0;
      const go = m => { if (rankOf(m.to) === last) for (const q of 'qrbn') add({ ...m, promo: q }); else add(m); };
      if (!p.b[s + d]) {
        go({ from: s, to: s + d });
        if (rankOf(s) === (w ? 1 : 6) && !p.b[s + 2 * d]) add({ from: s, to: s + 2 * d });
      }
      for (const t of attacks(p, s)) {
        if (p.b[t] && isWhite(p.b[t]) !== w) go({ from: s, to: t, cap: p.b[t].toLowerCase() });
        else if (t === p.ep && rankOf(t) === (w ? 5 : 2)) add({ from: s, to: t, cap: 'p', ep: true });
      }
    } else {
      for (const t of attacks(p, s))
        if (!p.b[t] || isWhite(p.b[t]) !== w) add({ from: s, to: t, ...(p.b[t] && { cap: p.b[t].toLowerCase() }) });
      if (k === 'k' && s === (w ? 4 : 60) && !attacked(p, s, !w)) {
        const free = (...q) => q.every(t => !p.b[t]);
        if (p.castle.includes(w ? 'K' : 'k') && free(s + 1, s + 2) && !attacked(p, s + 1, !w)) add({ from: s, to: s + 2, castle: 'K' });
        if (p.castle.includes(w ? 'Q' : 'q') && free(s - 1, s - 2, s - 3) && !attacked(p, s - 1, !w)) add({ from: s, to: s - 2, castle: 'Q' });
      }
    }
  }
  return out;
}

function toSan(p, m) {
  let s;
  if (m.castle) s = m.castle === 'K' ? 'O-O' : 'O-O-O';
  else {
    const k = p.b[m.from].toUpperCase();
    if (k === 'P') s = m.cap ? FILES[fileOf(m.from)] + 'x' : '';
    else {
      const twins = legalMoves(p).filter(o => o.to === m.to && o.from !== m.from && p.b[o.from] === p.b[m.from]);
      let x = '';
      if (twins.length) {
        if (!twins.some(o => fileOf(o.from) === fileOf(m.from))) x = FILES[fileOf(m.from)];
        else if (!twins.some(o => rankOf(o.from) === rankOf(m.from))) x = '' + (rankOf(m.from) + 1);
        else x = sqName(m.from);
      }
      s = k + x + (m.cap ? 'x' : '');
    }
    s += sqName(m.to) + (m.promo ? '=' + m.promo.toUpperCase() : '');
  }
  const n = play(p, m);
  return s + (inCheck(n) ? (legalMoves(n).length ? '+' : '#') : '');
}
const toUci = m => sqName(m.from) + sqName(m.to) + (m.promo || '');
const fromUci = (p, u) => legalMoves(p).find(m => toUci(m) === u);
const fromSan = (p, san) => legalMoves(p).find(m => toSan(p, m) === san);

/* Same position for the repetition rule. */
function posKey(p) {
  const ep = p.ep >= 0 && legalMoves(p).some(m => m.ep) ? p.ep : -1;
  return p.b.map(c => c || '.').join('') + p.white + p.castle + ep;
}

function bareBoard(p) {
  const rest = [];
  p.b.forEach((c, s) => { if (c && c.toLowerCase() !== 'k') rest.push([c.toLowerCase(), (fileOf(s) + rankOf(s)) % 2]); });
  if (rest.length <= 1) return rest.every(x => x[0] === 'n' || x[0] === 'b');
  return rest.every(x => x[0] === 'b' && x[1] === rest[0][1]);
}

/* null while the game goes on, else {winner: true (White) | false | null, how}. */
function outcome(p, keys = []) {
  if (!legalMoves(p).length) return inCheck(p) ? { winner: !p.white, how: 'checkmate' } : { winner: null, how: 'stalemate' };
  if (bareBoard(p)) return { winner: null, how: 'not enough pieces to mate' };
  if (p.half >= 100) return { winner: null, how: 'fifty moves without a capture or pawn move' };
  if (keys.length && keys.filter(k => k === keys[keys.length - 1]).length >= 3) return { winner: null, how: 'threefold repetition' };
  return null;
}
