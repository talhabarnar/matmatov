/* The coach. Finds out what a move does and says it with ready-made sentences.
   Knows nothing about sound or the page. Same logic as coach.py. */
const WORTH = { p: 1, n: 3, b: 3, r: 5, q: 9, k: 100 };
const NAME = { p: 'pawn', n: 'knight', b: 'bishop', r: 'rook', q: 'queen', k: 'king' };
const SIDE = w => w ? 'White' : 'Black';
const CENTER = [27, 28, 35, 36];
const OWN_SQUARE = ['mate', 'promote', 'castle', 'win', 'recapture', 'trade', 'swap', 'sacrifice'];
const worthAt = (p, s) => p.b[s] ? WORTH[p.b[s].toLowerCase()] : 0;

function sayMove(p, m, short) {
  if (m.castle) return 'castling ' + (m.castle === 'K' ? 'kingside' : 'queenside');
  let t = NAME[p.b[m.from].toLowerCase()] + (m.cap ? ' takes on ' : ' to ') + sqName(m.to);
  if (m.promo && !short) t += ', promoting to a ' + NAME[m.promo];
  return t;
}
/* What the side to move wins by starting captures on s. */
function exchange(p, s) {
  const victim = worthAt(p, s);
  if (!victim) return 0;
  let best = null;
  for (let q = 0; q < 64; q++) {
    if (!p.b[q] || isWhite(p.b[q]) !== p.white || !attacks(p, q).includes(s)) continue;
    const v = worthAt(p, q);
    if (best && v >= best.v) continue;
    const m = legalMoves(p, q).find(x => x.to === s && x.cap);
    if (m) best = { v, m };
  }
  return best ? Math.max(0, victim - exchange(play(p, best.m), s)) : 0;
}
/* The same position with white (or Black) to move; null when impossible. */
function asIfTurn(p, white) {
  if (p.white === white) return p;
  if (inCheck(p)) return null;
  return { ...copyPos(p), white, ep: -1 };
}
function loosePieces(p, white) {
  const b = asIfTurn(p, !white), out = [];
  if (b) for (let s = 0; s < 64; s++) {
    if (!b.b[s] || isWhite(b.b[s]) !== white || b.b[s].toLowerCase() === 'k' || !attacked(b, s, !white)) continue;
    const g = exchange(b, s);
    if (g > 0) out.push([g, s]);
  }
  return out.sort((x, y) => y[0] - x[0] || y[1] - x[1]);
}
function pinnedToKing(p, s) {
  const w = isWhite(p.b[s]);
  if (inCheck(p, w)) return false;
  const q = copyPos(p); q.b[s] = '';
  return inCheck(q, w);
}
function forkTargets(p, s) {
  const c = p.b[s];
  if (!c || (c.toLowerCase() !== 'k' && pinnedToKing(p, s)) || exchange(p, s)) return [];
  const hits = attacks(p, s).filter(t => {
    const o = p.b[t];
    return o && isWhite(o) !== isWhite(c) && o.toLowerCase() !== 'p' &&
      (worthAt(p, t) > worthAt(p, s) || !attacked(p, t, isWhite(o)));
  }).sort((a, b) => worthAt(p, b) - worthAt(p, a));
  return hits.length > 1 ? hits : [];
}
function pinBy(p, s) {
  const c = p.b[s], k = c.toLowerCase();
  if (!'brq'.includes(k) || exchange(p, s)) return null;
  const now = attacks(p, s);
  for (const t of now) {
    const o = p.b[t], ok = o && o.toLowerCase();
    if (!o || isWhite(o) === isWhite(c) || ok === 'p' || ok === 'k') continue;
    const q = copyPos(p); q.b[t] = '';
    for (const x of attacks(q, s)) {
      const y = p.b[x], yk = y && y.toLowerCase();
      if (!now.includes(x) && y && isWhite(y) !== isWhite(c) && (yk === 'k' || (yk === 'q' && WORTH[ok] < 9 && k !== 'q'))) return [t, x];
    }
  }
  return null;
}
function isPassed(p, s, white) {
  for (let q = 0; q < 64; q++)
    if (p.b[q] === (white ? 'p' : 'P') && Math.abs(fileOf(q) - fileOf(s)) <= 1 &&
        (white ? rankOf(q) > rankOf(s) : rankOf(q) < rankOf(s))) return false;
  return true;
}
function phaseOf(p) {
  let v = 0;
  for (const c of p.b) if (c && !'pk'.includes(c.toLowerCase())) v += WORTH[c.toLowerCase()];
  return v <= 26 ? 'endgame' : p.full <= 12 ? 'opening' : 'middlegame';
}
const whose = (p, s, me) => `${isWhite(p.b[s]) === me ? 'your' : 'the'} ${NAME[p.b[s].toLowerCase()]}`;

/* What a move does, most important first: [[tag, words]]. prev = the move before it. */
function purpose(p, m, me, prev) {
  const w = p.white, k = p.b[m.from].toLowerCase(), n = play(p, m), to = m.to, out = [];
  const x = { to: sqName(to), own: NAME[k] };
  if (inCheck(n) && !legalMoves(n).length) return [['mate', x]];
  if (m.promo) out.push(['promote', { ...x, new: NAME[m.promo] }]);
  if (m.castle) return [...out, ['castle', x]];
  if (m.cap) {
    x.victim = NAME[m.cap];
    const lost = exchange(n, to), net = WORTH[m.cap] - lost;
    const tag = prev && prev.cap && prev.to === to ? 'recapture' : net > 0 && !lost ? 'win' : net < 0 ? 'sacrifice' : m.cap === k ? 'swap' : 'trade';
    out.push([tag, x]);
  }
  const fork = forkTargets(n, to);
  if (fork.length) out.unshift(['fork', { ...x, a: whose(n, fork[0], me), b: whose(n, fork[1], me) }]);
  const pin = pinBy(n, to);
  if (pin) out.push(['pin', { ...x, a: whose(n, pin[0], me), b: whose(n, pin[1], me) }]);
  if (inCheck(n)) out.push(['check', x]);
  const old = loosePieces(p, !w).map(l => l[1]);
  const fresh = loosePieces(n, !w).filter(l => !old.includes(l[1]));
  if (fresh.length && !(pin && fresh[0][1] === pin[0]))
    out.push(['attack', { ...x, a: whose(n, fresh[0][1], me), at: sqName(fresh[0][1]) }]);
  const was = loosePieces(p, w).map(l => l[1]), now = loosePieces(n, w).map(l => l[1]);
  if (!m.cap && k !== 'k' && was.includes(m.from) && !now.includes(to)) out.push(['save', x]);
  const helped = was.find(s => s !== m.from && !now.includes(s) && attacks(n, to).includes(s) && n.b[s]);
  if (helped !== undefined) out.push(['defend', { ...x, a: whose(n, helped, me), at: sqName(helped) }]);
  const ph = phaseOf(p), back = w ? 0 : 7;
  if (k === 'p' && CENTER.includes(to) && ph === 'opening') out.push(['center', x]);
  if ('nb'.includes(k) && ph !== 'endgame' && rankOf(m.from) === back && rankOf(to) !== back) out.push(['develop', x]);
  if (k === 'r' && fileOf(m.from) !== fileOf(to) && p.b.some(c => c.toLowerCase() === 'p') &&
      !n.b.some((c, s) => c.toLowerCase() === 'p' && fileOf(s) === fileOf(to))) out.push(['file', x]);
  if (k === 'p' && !m.promo && ph !== 'opening' && isPassed(n, to, w)) out.push(['passed', x]);
  const far = s => Math.max(Math.abs(fileOf(s) - 3.5), Math.abs(rankOf(s) - 3.5));
  if (k === 'k' && ph === 'endgame' && far(to) < far(m.from)) out.push(['king', x]);
  return out;
}

const winPct = s => 100 / (1 + Math.exp(-0.00368208 * Math.max(-10000, Math.min(10000, s.mate ? Math.sign(s.mate) * 10000 : s.cp))));

class Coach {
  /* evaluate(pos) -> promise of [{cp | mate, pv: [uci]}], best first, for the side to move. */
  constructor(evaluate) { this.evaluate = evaluate; this.used = {}; this.reset(null); }
  reset(human) { this.human = human; this.records = []; this.tips = {}; this.warned = []; }

  /* A random sentence that has not been used lately. */
  pick(key, options, x = {}) {
    const all = options.map(o => o.replace(/\{(\w+)\}/g, (_, k) => x[k]));
    let ok = all.map((t, i) => i).filter(i => all[i].split(/\s+/).length <= 15);
    if (!ok.length) ok = [all.map((t, i) => [t.split(/\s+/).length, i]).sort((a, b) => a[0] - b[0])[0][1]];
    const used = this.used[key] || (this.used[key] = []);
    let fresh = ok.filter(i => !used.includes(i));
    if (!fresh.length) { const last = used.pop(); used.length = 0; fresh = ok.filter(i => i !== last); if (!fresh.length) fresh = ok; }
    const i = fresh[Math.floor(Math.random() * fresh.length)];
    used.push(i);
    return all[i][0].toUpperCase() + all[i].slice(1);
  }
  say(key, x) { return this.pick(key, LINES[key], x); }
  phrase([tag, x]) { const s = this.pick('does_' + tag, DOES[tag], x); return s[0].toLowerCase() + s.slice(1); }
  due(key, n, gap) { if (n - (this.tips[key] ?? -99) < gap) return false; this.tips[key] = n; return true; }

  async grade(p, m, n, over) {
    const r = { white: p.white, n: p.full, loss: 0, gap: 0, move: sayMove(p, m, true), best: null, why: 'general', grade: null, win: 50 };
    const pre = await this.evaluate(p);
    if (!pre.length) return [r, [], pre];
    const top = winPct(pre[0]);
    r.best = fromUci(p, pre[0].pv[0]);
    if (pre[1]) r.gap = top - winPct(pre[1]);
    const post = over ? [] : await this.evaluate(n);
    let now;
    if (over) now = over.how === 'checkmate' ? 100 : 50;
    else if (post.length) now = 100 - winPct(post[0]);
    else return [r, [], pre];
    const hit = r.best && toUci(r.best) === toUci(m);
    r.loss = hit ? 0 : Math.max(0, top - now);
    r.win = now;
    r.grade = r.loss >= 20 ? 'blunder' : r.loss >= 10 ? 'mistake' : r.loss >= 5 ? 'inaccuracy' : hit && r.gap >= 8 ? 'best' : 'good';
    return [r, post, pre];
  }

  whyBad(p, n, post, r, me, m) {
    const foe = SIDE(!me);
    if (post.length) {
      if (post[0].mate > 0) return ['it allows a forced checkmate', 'mate'];
      const reply = fromUci(n, post[0].pv[0]);
      if (reply) {
        const t = play(n, reply);
        if (reply.cap && WORTH[reply.cap] - exchange(t, reply.to) > 0) return [`${foe} can take your ${NAME[reply.cap]} on ${sqName(reply.to)}`, 'material'];
        const hit = forkTargets(t, reply.to);
        if (hit.length) return [`${foe} can now fork ${whose(t, hit[0], me)} and ${whose(t, hit[1], me)}`, 'fork'];
      }
    }
    const tag = r.best && purpose(p, r.best, me)[0];
    if (tag && tag[0] === 'mate') return ['you missed a checkmate', 'missed'];
    if (tag && tag[0] === 'win') return [`you missed a free ${tag[1].victim}`, 'missed'];
    return [['it gives ' + foe + ' a stronger position', 'it makes your position weaker', 'it lets ' + foe + ' take over'][Math.floor(Math.random() * 3)], 'general'];
  }

  async own(p, m, n, prev, detail, over) {
    const me = p.white, [r, post, pre] = await this.grade(p, m, n, over);
    this.records.push(r);
    if (over) return [];
    const g = r.grade, bestName = r.best && sayMove(p, r.best, true);
    if (r.best && pre[0].mate === 1 && ['good', 'best', 'inaccuracy'].includes(g)) { r.why = 'missed'; return [this.say('missed_mate', { best: bestName })]; }
    if (r.best && (g === 'blunder' || g === 'mistake')) {
      const [why, kind] = this.whyBad(p, n, post, r, me, m);
      r.why = kind;
      const tags = purpose(p, r.best, me, prev);
      const does = tags.length ? this.phrase(tags[0]) : ['keeps your position healthy', 'holds everything together', 'leaves you in better shape'][Math.floor(Math.random() * 3)];
      if (detail === 'Short') return [this.say('short_bad', { grade: g[0].toUpperCase() + g.slice(1), best: bestName, does })];
      return [this.say(g, { why }), this.say('better', { best: bestName, does })];
    }
    if (r.best && g === 'inaccuracy' && detail !== 'Short') return [this.say('inaccuracy', { best: bestName })];
    const tags = purpose(p, m, me, prev), kind = g === 'best' ? 'best' : 'good';
    if (detail === 'Short' || !tags.length) return [this.say(kind + '_plain')];
    const line = this.say(kind, { does: this.phrase(tags[0]) });
    if (detail === 'Detailed' && kind === 'good' && g) {
      const mood = r.win >= 70 ? 'eval_up' : r.win <= 30 ? 'eval_down' : 'eval_even';
      if (this.due(mood, p.full, 6)) return [line, this.say(mood)];
    }
    return [line];
  }

  async rival(p, m, n, prev, detail, over) {
    const me = !p.white, foe = SIDE(p.white), [r, post] = await this.grade(p, m, n, over);
    this.records.push(r);
    if (over) return [];
    const tags = purpose(p, m, me, prev), move = sayMove(p, m), tag = tags.length ? tags[0][0] : null;
    const first = tag
      ? this.say(OWN_SQUARE.includes(tag) || tags[0][1].own === 'king' ? 'foe_capture' : 'foe', { foe, move, does: this.phrase(tags[0]) })
      : this.say('foe_quiet', { foe, move });
    const [urgent, warning] = this.threats(n, me, post, tag, detail);
    if (detail === 'Short') return [urgent && warning ? warning : first];
    let second = warning;
    if (!second && (r.grade === 'blunder' || r.grade === 'mistake')) second = this.say('foe_error', { foe });
    if (!second) second = this.tip(n, me, detail);
    return second ? [first, second] : [first];
  }

  threats(p, me, post, tag, detail) {
    const foe = SIDE(!me), forced = post.length && post[0].mate < 0;
    if (inCheck(p)) return forced ? [true, this.say('forced_mate', { foe })] : [false, this.say('in_check')];
    const b = asIfTurn(p, !me), moves = legalMoves(b);
    for (const m of moves) {
      const n = play(b, m);
      if (inCheck(n) && !legalMoves(n).length) return [true, this.say('mate_threat', { foe, move: sayMove(b, m, true) })];
    }
    if (forced) return [true, this.say('forced_mate', { foe })];
    if (tag === 'fork') return [false, this.say('fork_help')];
    if (tag === 'attack') return [false, this.say('under_attack')];
    const floor = detail === 'Detailed' ? 1 : 2;
    const loose = loosePieces(p, me).filter(l => l[0] >= floor).map(l => l[1]);
    this.warned = this.warned.filter(s => loose.includes(s));
    const s = loose.filter(q => !this.warned.includes(q)).sort((x, y) => worthAt(p, y) - worthAt(p, x))[0];
    if (s !== undefined) {
      this.warned.push(s);
      return [worthAt(p, s) >= 3, this.say('loose', { own: NAME[p.b[s].toLowerCase()], at: sqName(s) })];
    }
    if (tag === 'pin') return [false, this.say('pin_help')];
    for (const m of moves) {
      if (!'np'.includes(b.b[m.from].toLowerCase()) || m.promo) continue;
      const n = play(b, m), hit = forkTargets(n, m.to);
      if (hit.length && worthAt(n, hit[1]) >= 5) {
        if (this.due('fork_threat', p.full, 3)) return [true, this.say('fork_threat', { foe, a: whose(n, hit[0], me), b: whose(n, hit[1], me), move: sayMove(b, m, true) })];
        break;
      }
    }
    return [false, null];
  }

  tip(p, me, detail) {
    const n = p.full, opts = [];
    if (!this.due('any', n, detail === 'Detailed' ? 2 : 3)) return null;
    const ph = phaseOf(p), my = c => me ? c.toUpperCase() : c, home = me ? 0 : 7;
    if (ph === 'opening') {
      if (legalMoves(p).some(m => m.castle)) opts.push(['tip_castle', {}]);
      if (!CENTER.some(s => p.b[s] === my('p'))) opts.push(['tip_center', {}]);
      if (p.b.filter((c, s) => (c === my('n') || c === my('b')) && rankOf(s) === home).length >= 2) opts.push(['tip_develop', {}]);
    } else if (ph === 'endgame') {
      const passed = p.b.map((c, s) => s).filter(s => p.b[s] === my('p') && isPassed(p, s, me)).sort((a, b) => me ? rankOf(b) - rankOf(a) : rankOf(a) - rankOf(b));
      if (passed.length) opts.push(['tip_passed', { at: sqName(passed[0]) }]);
      if (Math.abs(rankOf(kingOf(p, me)) - home) < 2) opts.push(['tip_king', {}]);
    }
    if (detail === 'Detailed') opts.push(['tip_plan', {}]);
    for (const [k, x] of opts) if (this.due(k, n, 6)) return this.say(k, x);
    delete this.tips.any;
    return null;
  }

  summary(over) {
    const me = this.human, out = [];
    if (over.winner === null) out.push(this.say('end_draw'));
    else if (me === null) out.push(this.say('end_pvp', { foe: SIDE(over.winner) }));
    else out.push(this.say(over.winner === me ? 'end_win' : 'end_loss'));
    const mine = this.records.filter(r => r.grade && (me === null || r.white === me));
    const lesson = k => this.pick('lesson_' + k, LESSONS[k]);
    if (!mine.length) return [...out, lesson('general')];
    const who = r => me === null ? SIDE(r.white) + "'s" : 'Your';
    const top = list => list.reduce((a, b) => b[0] > a[0] ? b : a)[1];
    const fine = mine.filter(r => r.loss < 5);
    if (fine.length) { const r = top(fine.map(r => [r.grade === 'best' ? r.gap : -r.loss, r])); out.push(this.say('sum_best', { who: who(r), move: r.move, n: r.n })); }
    const worst = top(mine.map(r => [r.loss, r]));
    if (worst.loss >= 10) out.push(this.say('sum_worst', { who: who(worst), move: worst.move, n: worst.n }), lesson(worst.why));
    else { if (me !== null) out.push(this.say('sum_clean')); out.push(lesson('general')); }
    return out;
  }
}
