/* The game itself: screens, turns, levels and settings. */
const TIERS = [['Beginner', 0, 2], ['Novice', 2, 4], ['Apprentice', 4, 6], ['Intermediate', 6, 8], ['Advanced', 8, 11],
  ['Skilled', 10, 14], ['Expert', 13, 17], ['Master', 16, 20], ['Grandmaster', 18, 25], ['Epic', 20, 30]];
const HARD = 100, KEY = 'matmatov';
const $ = q => document.querySelector(q);
const panel = $('#panel'), cover = $('#cover');

const S = { level: 0, games: 0, wins: 0, draws: 0, losses: 0, theme: 'teal', three: true,
  coach: 'voice', detail: 'Normal', voice: 'Male', volume: .8, side: 'white', saved: null };
try { Object.assign(S, JSON.parse(localStorage.getItem(KEY) || '{}')); } catch (e) { /* private window */ }
if (!THEMES[S.theme]) S.theme = 'teal';
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { /* not kept */ } };

const view = new BoardView($('#board'));
const rival = new Engine(), judge = new Engine();
const speaker = new Speaker(S);
let screen = 'home', G = null, L = null, demo = null, back = 'home';

/* ---------- coach ---------- */
const seen = new Map();
const coach = new Coach(async p => {
  const fen = toFen(p);
  if (seen.has(fen)) return seen.get(fen);
  const r = await judge.go('fen ' + fen, 'movetime 350 depth 20'), lines = r ? r.lines : [];
  if (seen.size > 12) seen.clear();
  if (r) seen.set(fen, lines);
  return lines;
});
let jobs = Promise.resolve(), said = [];
function comment(g, p, m, prev, over) {
  const foe = g.human !== null && p.white !== g.human;
  if (!foe) { g.turn = speaker.next(); said = []; }      // your move silences everything
  if (S.coach === 'off') return;
  const turn = g.turn, detail = S.detail;
  jobs = jobs.then(async () => {
    if (G !== g) return;
    const n = play(p, m);
    let lines = await coach[foe ? 'rival' : 'own'](p, m, n, prev, detail, over);
    if (over) lines = coach.summary(over);
    if (G !== g || turn !== g.turn || !lines.length) return;
    if (over) said = [];
    said.push(lines.join(' '));
    speaker.say(turn, lines);
    showCoach();
  }).catch(e => console.error(e));
}
function showCoach() {
  const el = $('.coach');
  if (!el) return;
  el.replaceChildren(...(said.length ? said : ['Make a move, and I will tell you what I think.']).map(t => Object.assign(document.createElement('p'), { textContent: t })));
}

/* ---------- a game ---------- */
function newGame(human, tier, moves = []) {
  speaker.next(); rival.stop(); judge.stop();
  said = []; demo = null;
  const g = G = { human, tier, pos: parseFen(START), keys: [], san: [], uci: [], took: { w: [], b: [] }, last: null, over: null, thinking: false, turn: speaker.turn };
  g.keys.push(posKey(g.pos));
  jobs = jobs.then(() => { if (G === g) coach.reset(human); });
  for (const u of moves) { const m = fromUci(g.pos, u); if (!m) break; apply(g, m); }
  if (human !== null) {
    rival.start().then(ok => { if (G === g && !ok) { g.noEngine = true; renderGame(); } });
    rival.option('Skill Level', tier === 'hard' ? 20 : TIERS[tier][1]);
  }
  if (S.coach !== 'off') judge.option('MultiPV', 2);
  clearPick();
  go('game');
  showBoard();
  think();
}
function apply(g, m) {
  const p = g.pos;
  g.san.push(toSan(p, m)); g.uci.push(toUci(m));
  if (m.cap) g.took[p.white ? 'b' : 'w'].push(m.cap);
  g.pos = play(p, m);
  g.keys.push(posKey(g.pos));
  g.last = m;
  g.over = outcome(g.pos, g.keys);
}
function move(m) {
  const g = G, p = g.pos, prev = g.last;
  apply(g, m);
  clearPick();
  comment(g, p, m, prev, g.over);
  if (g.over) finish(g);
  else S.saved = { human: g.human, tier: g.tier, uci: g.uci };
  save();
  showBoard(m);
  renderGame();
  think();
}
function think() {
  const g = G;
  if (!g || g.over || g.human === null || g.pos.white === g.human || g.thinking) return;
  g.thinking = true; renderGame();
  const limit = g.tier === 'hard' ? 'depth 40 movetime 8000' : `depth ${TIERS[g.tier][2]} movetime 5000`;
  const t0 = Date.now();
  rival.go('startpos' + (g.uci.length ? ' moves ' + g.uci.join(' ') : ''), limit).then(async r => {
    await new Promise(ok => setTimeout(ok, Math.max(0, 450 - (Date.now() - t0))));   // time to see your own move land
    if (G !== g) return;
    g.thinking = false;
    const all = legalMoves(g.pos);
    move(r && fromUci(g.pos, r.best) || all[Math.floor(Math.random() * all.length)]);
  });
}
function finish(g) {
  S.saved = null;
  if (g.human === null) return;
  const w = g.over.winner, [pts, txt, k] = w === null ? [2, 'Draw', 'draws'] : w === g.human ? [3, 'You won', 'wins'] : [1, 'You lost', 'losses'];
  S[k]++; S.games++; S.level += pts;
  g.award = `${txt}: +${pts} level points. You are at level ${S.level}.`;
}

/* ---------- board input ---------- */
let picked = null, targets = [];
function clearPick() { picked = null; targets = []; }
function showBoard(slide) {
  const s = G ? { pos: G.pos, last: G.last, flip: G.human === false }
    : L ? { pos: L.pos, last: L.last, flip: false }
    : demo ? { pos: demo.pos, last: demo.last, flip: false } : { pos: parseFen(START), last: null, flip: false };
  view.state = { ...s, selected: screen === 'game' ? picked : null, targets: screen === 'game' ? targets : [] };
  if (slide) view.slide(slide); else { view.moving = null; view.token = null; view.draw(); }
}
const canMove = () => screen === 'game' && G && !G.over && !G.thinking && (G.human === null || G.pos.white === G.human) && !cover.firstChild;
let pressed = null;
$('#board').addEventListener('pointerdown', e => {
  if (!canMove()) return;
  const s = view.pick(e, q => isWhite(G.pos.b[q]) === G.pos.white && q !== picked && legalMoves(G.pos, q).length > 0);
  pressed = null;
  if (s === null) return;
  if (picked !== null && targets.includes(s)) return tryMove(picked, s);
  const c = G.pos.b[s];
  if (c && isWhite(c) === G.pos.white && s !== picked) {
    picked = pressed = s; targets = legalMoves(G.pos, s).map(m => m.to);
  } else clearPick();
  showBoard();
});
addEventListener('pointerup', e => {                    // press, drag and let go also works
  if (pressed === null || !canMove()) return;
  const s = view.pick(e);
  if (s !== null && s !== pressed && targets.includes(s)) tryMove(pressed, s);
  pressed = null;
});
function tryMove(from, to) {
  const ms = legalMoves(G.pos, from).filter(m => m.to === to);
  if (ms.length < 2) return ms[0] && move(ms[0]);
  const w = G.pos.white ? 'w' : 'b';                    // promotion
  cover.innerHTML = '<div class="over promo"><h2>Promote to</h2><div></div></div>';
  for (const m of ms) {
    const b = document.createElement('button');
    b.setAttribute('aria-label', NAME[m.promo]);
    b.append(icon(w + m.promo.toUpperCase(), 160));
    b.onclick = () => { cover.replaceChildren(); move(m); };
    cover.querySelector('.over > div').append(b);
  }
}
function icon(key, size) {
  const c = Object.assign(document.createElement('canvas'), { width: size, height: size });
  if (view.set) view.set.icon(c.getContext('2d'), key, 0, 0, size);
  return c;
}

/* ---------- screens ---------- */
const btn = (id, label, cls = '', extra = '') => `<button id="${id}" class="${cls}" ${extra}>${label}</button>`;
const choice = (name, items, now) => `<div class="row" role="group">${items.map(([v, t]) => `<button data-set="${name}" data-value="${v}" aria-pressed="${v === now}">${t}</button>`).join('')}</div>`;
const head = (title, to = 'home') => `<div class="top"><h2>${title}</h2><button data-go="${to}">Back</button></div>`;

function go(to) {
  if (screen === 'game' && to !== 'game' && to !== 'theme' && to !== 'coach') leaveGame();
  if (screen === 'lesson' && to !== 'lesson') { if (to !== 'theme' && to !== 'coach') L = null; else L.on = false; }
  if ((to === 'theme' || to === 'coach') && screen !== 'theme' && screen !== 'coach') back = screen;
  screen = to;
  cover.replaceChildren();
  SCREENS[to]();
  panel.scrollTop = 0;
  showBoard();
}
function leaveGame() { speaker.next(); rival.stop(); judge.stop(); G = null; clearPick(); }

const SCREENS = {
  home() {
    if (!demo) startDemo();
    panel.innerHTML = `<div><h1>Matmatov</h1><p class="dim">Play Stockfish, or learn from famous checkmates.</p></div>
<div class="stack">${S.saved ? btn('resume', 'Continue your game', 'main') : ''}
<button data-go="play" class="${S.saved ? '' : 'main'}">Play chess</button><button data-go="learn">Learn: famous games</button>
<button data-go="theme">Board and theme</button><button data-go="coach">Coach voice</button></div>
<div class="stack"><div class="top"><span>Level ${S.level}</span><small>Hardcore AI unlocks at ${HARD}</small></div>
<div class="bar"><i style="width:${Math.min(100, S.level)}%"></i></div>
<small>${S.games} games: ${S.wins} won, ${S.draws} drawn, ${S.losses} lost</small></div>
<small class="end">© 2026 Talha Barnar. Chess engine: Stockfish 10, GPL v3 (<a href="https://github.com/niklasf/stockfish.js" target="_blank" rel="noopener">source</a>). Classic pieces: Cburnett, <a href="https://creativecommons.org/licenses/by-sa/3.0/" target="_blank" rel="noopener">CC BY-SA 3.0</a>.</small>`;
    const r = $('#resume');
    if (r) r.onclick = () => newGame(S.saved.human, S.saved.tier, S.saved.uci);
  },
  play() {
    const locked = S.level < HARD;
    panel.innerHTML = head('Play chess') + `<div class="stack"><span>Your side</span>${choice('side', [['white', 'White'], ['black', 'Black']], S.side)}</div>
<div class="stack"><span>Opponent</span><div class="two">${TIERS.map(([n, , d], i) => `<button data-tier="${i}">${i + 1}. ${n}<br><small>sees ~${d} moves ahead</small></button>`).join('')}</div>
<button data-tier="hard" ${locked ? 'disabled' : ''}>Hardcore AI<br><small>${locked ? `reach level ${HARD} to unlock it` : 'full strength, no mercy'}</small></button>
<button data-tier="pvp">Two players on this screen</button></div>`;
    panel.querySelectorAll('[data-tier]').forEach(b => b.onclick = () => {
      const t = b.dataset.tier;
      if (t === 'pvp') newGame(null, 0); else newGame(S.side === 'white', t === 'hard' ? t : +t);
    });
  },
  game() { renderGame(); },
  learn() {
    panel.innerHTML = head('Famous games') + `<p class="dim">Pick one. It plays itself, and you can pause at any move.</p><div class="list">${GAMES.map((g, i) =>
      `<button data-game="${i}">${g.name}${g.year === '-' ? '' : ` (${g.year})`}<br><small>${g.year === '-' ? 'Classic pattern' : `${g.white} vs ${g.black}`}, difficulty ${g.difficulty} of 5</small></button>`).join('')}</div>`;
    panel.querySelectorAll('[data-game]').forEach(b => b.onclick = () => openLesson(GAMES[+b.dataset.game]));
  },
  lesson() { renderLesson(); },
  theme() {
    const list = Object.keys(THEMES).filter(t => !S.three || !THEMES[t].flat);
    panel.innerHTML = head('Board and theme', back) + choice('three', [['1', '3D board'], ['', '2D board']], S.three ? '1' : '') +
      `<div class="cards">${list.map(t => `<button data-set="theme" data-value="${t}" aria-pressed="${t === S.theme}"><img alt="" src="${THUMBS[t + (S.three ? '_3d' : '_2d')]}">${THEMES[t].name}</button>`).join('')}</div>`;
  },
  coach() {
    const has = speaker.voices().length;
    panel.innerHTML = head('Coach voice', back) + `<div class="stack"><span>Coach</span>${choice('coach', [['voice', 'Voice'], ['text', 'Text only'], ['off', 'Off']], S.coach)}</div>
<div class="stack"><span>Detail</span>${choice('detail', [['Short', 'Short'], ['Normal', 'Normal'], ['Detailed', 'Detailed']], S.detail)}</div>
<div class="stack"><span>Voice</span>${choice('voice', [['Male', 'Male'], ['Female', 'Female']], S.voice)}</div>
<label>Volume<input id="volume" type="range" min="0" max="1" step=".05" value="${S.volume}"></label>
<small>${has ? `Speaking with “<span id="who"></span>” from this device.` : 'This browser has no English voice yet, so the coach writes instead.'}</small>`;
    if (has) $('#who').textContent = speaker.choose().name;
    $('#volume').onchange = e => { S.volume = +e.target.value; save(); hello(); };
  },
};
const hello = () => speaker.say(speaker.next(), ['Hello, I am your chess coach.']);

panel.addEventListener('click', e => {
  const b = e.target.closest('button');
  if (!b) return;
  if (b.dataset.go) return go(b.dataset.go);
  if (b.dataset.set === undefined) return;
  const { set, value } = b.dataset;
  S[set] = set === 'three' ? !!value : value;
  if (set === 'three' && S.three && THEMES[S.theme].flat) S.theme = 'teal';
  save();
  if (set === 'theme' || set === 'three') view.use(S.theme, S.three);
  SCREENS[screen]();
  if (set === 'voice' || (set === 'coach' && value === 'voice')) hello(); else if (set === 'coach') speaker.next();
});

function took(side) {
  const list = G.took[side], order = 'qrbnp', el = document.createElement('canvas');
  el.width = 520; el.height = 60;
  const g = el.getContext('2d');
  [...list].sort((a, b) => order.indexOf(a) - order.indexOf(b)).forEach((k, i) => view.set && view.set.icon(g, side + k.toUpperCase(), i * 32, 0, 60));
  return el;
}
const sum = l => l.reduce((a, k) => a + WORTH[k], 0);
function renderGame() {
  const g = G;
  if (screen !== 'game' || !g) return;
  const name = g.human === null ? 'Two players' : g.tier === 'hard' ? 'Hardcore AI' : `${g.tier + 1}. ${TIERS[g.tier][0]}`;
  const side = g.pos.white ? 'White' : 'Black';
  const note = g.over ? 'Game over' : g.noEngine && g.human !== null ? 'The engine could not start, so moves are random.' : g.thinking ? 'Computer is thinking…'
    : g.human === null ? `${side} to move` : inCheck(g.pos) ? 'You are in check' : 'Your move';
  const rows = [];
  for (let i = 0; i < g.san.length; i += 2) rows.push(`<span>${i / 2 + 1}.</span><div>${g.san[i]}</div><div>${g.san[i + 1] || ''}</div>`);
  const d = sum(g.took.b) - sum(g.took.w);
  panel.innerHTML = `<div><div class="top"><h2>${name}</h2><small>Level ${S.level}</small></div><p class="dim">${note}</p></div>
${S.coach === 'off' ? '' : '<div class="coach" aria-live="polite"></div>'}
<div><div class="took" id="tb"><b>${d > 0 ? '+' + d : ''}</b></div><div class="took" id="tw"><b>${d < 0 ? '+' + -d : ''}</b></div></div>
<div class="moves">${rows.join('')}</div>
<div class="row"><button data-go="theme">Board</button><button data-go="coach">Coach</button></div>
<div class="row">${btn('again', 'New game')}<button data-go="home">Menu</button></div>
<small class="keys"><kbd>B</kbd> 3D or 2D, <kbd>T</kbd> theme, <kbd>R</kbd> new game, <kbd>M</kbd> menu</small>`;
  $('#tb').prepend(took('b')); $('#tw').prepend(took('w'));
  $('#again').onclick = () => newGame(g.human, g.tier);
  const mv = $('.moves'); mv.scrollTop = mv.scrollHeight;
  showCoach();
  cover.replaceChildren();
  if (g.over) {
    const w = g.over.winner;
    cover.innerHTML = `<div class="over"><h1>${w === null ? 'Draw' : g.human === null ? SIDE(w) + ' wins' : w === g.human ? 'You won' : 'You lost'}</h1>
<p>${w === null ? g.over.how : `${SIDE(w)} wins by checkmate`}</p>${g.award ? `<p class="dim">${g.award}</p>` : ''}<div class="row">${btn('more', 'Play again', 'main')}${btn('look', 'Look at the board')}</div></div>`;
    $('#more').onclick = () => newGame(g.human, g.tier);
    $('#look').onclick = () => cover.replaceChildren();
  }
}

/* ---------- famous games ---------- */
function reach(game, ply) {
  let p = parseFen(START), last = null;
  for (let i = 0; i < ply; i++) { last = fromSan(p, game.moves[i]); p = play(p, last); }
  return { pos: p, last };
}
function openLesson(game) { L = { game, ply: 0, on: true, ...reach(game, 0) }; go('lesson'); }
function seek(ply, on = false) {
  const n = L.game.moves.length, was = L.ply;
  L.ply = Math.max(0, Math.min(n, ply)); L.on = on && L.ply < n;
  Object.assign(L, reach(L.game, L.ply));
  showBoard(L.ply === was + 1 ? L.last : null);
  renderLesson();
}
function renderLesson() {
  const { game: g, ply, on } = L, n = g.moves.length, rows = [];
  for (let i = 0; i < n; i += 2) rows.push(`<span>${i / 2 + 1}.</span><div class="${ply === i + 1 ? 'on' : ''}">${g.moves[i]}</div><div class="${ply === i + 2 ? 'on' : ''}">${g.moves[i + 1] || ''}</div>`);
  panel.innerHTML = head('', 'learn') + `<p>${g.year === '-' ? 'Classic pattern' : `${g.white} vs ${g.black}, ${g.year}`}</p><p class="dim">${g.info}</p>
<div class="row"><button data-ply="0" aria-label="Start">|‹</button><button data-ply="${ply - 1}" aria-label="One move back">‹</button>${btn('play', on ? 'Pause' : 'Play', 'main')}
<button data-ply="${ply + 1}" aria-label="One move forward">›</button><button data-ply="${n}" aria-label="End">›|</button></div>
<div class="top"><small>Move ${ply} of ${n}</small><button data-ply="${Math.max(0, n - 10)}">Jump to the finish</button></div><div class="moves">${rows.join('')}</div>`;
  panel.querySelector('h2').textContent = g.name;
  panel.querySelectorAll('[data-ply]').forEach(b => b.onclick = () => seek(+b.dataset.ply));
  $('#play').onclick = toggle;
  const now = panel.querySelector('.on'), box = $('.moves');
  if (now) box.scrollTop = now.offsetTop - box.offsetTop - box.clientHeight / 2;
}
function toggle() { if (L.ply >= L.game.moves.length) seek(0, true); else { L.on = !L.on; renderLesson(); } }
setInterval(() => {
  if (document.hidden) return;
  if (screen === 'lesson' && L && L.on) seek(L.ply + 1, true);
  else if (demo && !G && screen !== 'lesson') {         // the menu shows a famous game being played
    const g = demo.game;
    if (demo.ply >= g.moves.length) { if (++demo.wait > 4) { startDemo(); showBoard(); } return; }
    const m = fromSan(demo.pos, g.moves[demo.ply++]);
    demo.pos = play(demo.pos, m); demo.last = m; showBoard(m);
  }
}, 1100);
function startDemo() {
  const l = GAMES.filter(g => g.moves.length > 20 && g.moves.length < 50 && (!demo || g !== demo.game));
  demo = { game: l[Math.floor(Math.random() * l.length)], ply: 0, pos: parseFen(START), last: null, wait: 0 };
}

addEventListener('keydown', e => {
  if (e.ctrlKey || e.metaKey || e.altKey || e.target.tagName === 'INPUT') return;
  const k = e.key.toLowerCase(), playing = screen === 'game' || screen === 'lesson';
  if (playing && k === 'b') { S.three = !S.three; if (S.three && THEMES[S.theme].flat) S.theme = 'teal'; }
  else if (playing && k === 't') { const l = Object.keys(THEMES).filter(t => !S.three || !THEMES[t].flat); S.theme = l[(l.indexOf(S.theme) + 1) % l.length]; }
  else if (screen === 'game' && k === 'r') return newGame(G.human, G.tier);
  else if (playing && k === 'm') return go(screen === 'lesson' ? 'learn' : 'home');
  else if (screen === 'lesson' && (k === 'arrowright' || k === 'arrowleft')) { e.preventDefault(); return seek(L.ply + (k === 'arrowright' ? 1 : -1)); }
  else if (screen === 'lesson' && k === ' ' && e.target.tagName !== 'BUTTON') { e.preventDefault(); return toggle(); }
  else return;
  save(); view.use(S.theme, S.three).then(() => renderGame());
});

view.use(S.theme, S.three).catch(() => { S.theme = 'classic'; return view.use('classic', false); }).then(() => go('home'));
