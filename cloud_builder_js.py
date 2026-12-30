"""Rho — Cloud Builder screen (runs in the browser). Words and rules live in cloud_builder.py."""

CSS = """
:host { display:block; }
.cb { font-family: var(--st-font, sans-serif); color:#1a1a2e; max-width:760px; }
button { font:inherit; cursor:pointer; -webkit-tap-highlight-color:transparent; }
button:focus-visible { outline:3px solid #38bdf8; outline-offset:1px; }
.modes { display:flex; gap:8px; margin-bottom:10px; }
.modes button { flex:1; min-height:44px; border-radius:8px; border:1.5px solid #94a3b8; background:#fff; color:#1a1a2e; font-weight:600; }
.modes button.on { background:#0d2a4a; border-color:#0d2a4a; color:#fff; }
.ask { background:#e0f2fe; border-left:4px solid #0284c7; border-radius:8px; padding:12px 14px; margin-bottom:10px; line-height:1.45; }
.ask b { font-size:18px; display:block; }
.scene { border-radius:12px; overflow:hidden; background:#7db8e8; line-height:0; }
svg { width:100%; height:auto; display:block; }
.dial { margin-top:12px; }
.dial > div:first-child { font-size:13px; font-weight:700; color:#475569; margin-bottom:5px; }
.opts { display:flex; flex-wrap:wrap; gap:7px; }
.opts button { min-height:42px; padding:6px 13px; border-radius:21px; border:1.5px solid #94a3b8; background:#fff; color:#1a1a2e; font-size:14.5px; }
.opts button.on { background:#0284c7; border-color:#0369a1; color:#fff; font-weight:600; }
.opts button.fix { box-shadow:0 0 0 3px #fbbf24; }
.go { width:100%; min-height:50px; margin-top:14px; border:0; border-radius:10px; background:#15803d; color:#fff; font-size:16px; font-weight:700; }
.go[disabled] { background:#cbd5e1; color:#475569; cursor:default; }
.card { background:#fff; border:1px solid #cbd5e1; border-radius:12px; padding:14px 16px; margin-top:12px; line-height:1.5; }
.card.good { border:2px solid #15803d; } .card.bad { border:2px solid #b45309; }
.card h3 { margin:0; padding:0; font-size:20px; color:#0d2a4a; }
.tag { font-size:13px; color:#475569; margin-bottom:8px; }
.verdict { font-weight:700; margin-bottom:8px; } .good .verdict { color:#15803d; } .bad .verdict { color:#92400e; }
.card p { margin:8px 0 0; font-size:15.5px; } .card p b { color:#0d2a4a; }
.fact { background:#fef9c3; border-radius:8px; padding:10px 12px; }
.row { display:flex; justify-content:space-between; align-items:baseline; gap:8px; margin:20px 0 6px; font-weight:700; }
.row span { color:#475569; font-weight:600; font-size:14px; }
.grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(104px,1fr)); gap:8px; }
.grid button { border:1px solid #cbd5e1; border-radius:10px; background:#fff; padding:0 0 7px; overflow:hidden; font-size:12.5px; font-weight:600; color:#1a1a2e; line-height:1.25; }
.grid button[disabled] { cursor:default; color:#64748b; background:#e2e8f0; }
.grid .q { height:59px; display:flex; align-items:center; justify-content:center; font-size:22px; color:#64748b; }
.grid svg { margin-bottom:6px; }
.note { font-size:13px; color:#475569; margin-top:14px; line-height:1.45; }
@keyframes grow { from { opacity:0; transform:translateY(26px) scale(.86); } to { opacity:1; transform:none; } }
@keyframes rise { 0% { opacity:0; transform:translateY(16px); } 40% { opacity:.9; } 100% { opacity:0; transform:translateY(-34px); } }
@keyframes drop { to { transform:translateY(24px); } }
@keyframes flash { 0%,91%,94%,100% { opacity:0; } 92%,93%,95% { opacity:1; } }
.grow { animation:grow 1.1s ease-out both; transform-box:fill-box; transform-origin:50% 100%; }
.rise { animation:rise 2.4s linear infinite; } .rise.b { animation-delay:.8s; } .rise.c { animation-delay:1.6s; }
.drop { animation:drop .55s linear infinite; } .flash { animation:flash 4s linear infinite; }
@media (prefers-reduced-motion: reduce) { .grow,.rise,.drop,.flash { animation:none; } .flash { opacity:1; } .rise { opacity:.7; } }
"""

JS = r"""
export default function ({ data, parentElement }) {
  if (parentElement.querySelector('.cb')) return;
  const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
  const KEY = 'rho_clouds';
  let found = {}; try { found = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) {}
  const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(found)); } catch (e) {} };
  const names = Object.keys(data.clouds);

  // ---- drawing (600 x 340). Ground at y=300, 6,500 ft at 214, 20,000 ft at 112 ----
  let uid = 0;
  const rng = (s) => () => (s = (s * 16807) % 2147483647) / 2147483647;
  const E = (x, y, rx, ry, f, o) => `<ellipse cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" rx="${rx.toFixed(1)}" ry="${ry.toFixed(1)}" fill="${f}"${o != null ? ` opacity="${o}"` : ''}/>`;
  // One solid cloud: shape gives [height 0..1, half width] pairs, bottom to top. Shaded below, lit from the right.
  function heap(x, base, h, shape, seed, dark, base2) {
    const r = rng(seed), id = 'h' + (++uid), wide = Math.max(...shape.map(s => s[1])); let edge = '', core = '', lit = '';
    const half = (v) => { let i = 1; while (i < shape.length - 1 && shape[i][0] < v) i++; const [a, b] = [shape[i - 1], shape[i]]; return a[1] + (b[1] - a[1]) * Math.min(1, Math.max(0, (v - a[0]) / (b[0] - a[0] || 1))); };
    const puff = Math.min(26, Math.max(9, wide * .3)), rows = Math.max(3, Math.round(h / (puff * .62)));
    for (let j = 0; j <= rows; j++) {
      const v = j / rows, w = half(v), y = base - v * h, n = Math.max(1, Math.round(w * 2 / (puff * .8)));
      for (let i = 0; i <= n; i++) {
        const px = x - w + 2 * w * i / n + (r() - .5) * puff * .5, py = y + (r() - .5) * puff * .45, s = puff * (.72 + r() * .5);
        edge += E(px, py + s * .3, s * 1.06, s, dark || '#a3b3c6'); core += E(px, py, s, s * .94, '#e3eaf2');
        if (v > .12) lit += E(px + s * .2, py - s * .26, s * .66, s * .58, '#ffffff');
      }
    }
    const g = 'g' + uid;
    return `<defs><clipPath id="${id}"><rect x="0" y="0" width="600" height="${base}"/></clipPath><linearGradient id="${g}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${base2 || '#7d8fa5'}" stop-opacity="0"/><stop offset="1" stop-color="${base2 || '#7d8fa5'}" stop-opacity="${base2 ? .95 : .6}"/></linearGradient><mask id="m${id}"><g clip-path="url(#${id})">${edge.replace(/fill="#[0-9a-f]+"/g, 'fill="#fff"')}</g></mask></defs>`
      + `<g clip-path="url(#${id})">${edge}${core}${lit}</g><rect x="${x - wide - 40}" y="${base - Math.min(h * .55, 70)}" width="${wide * 2 + 80}" height="${Math.min(h * .55, 70)}" fill="url(#${g})" mask="url(#m${id})"/>`;
  }
  const PUFF = (w) => [[0, w], [.35, w * .95], [.7, w * .6], [1, w * .22]];
  const sheet = (y, h, f, o, seed) => { const r = rng(seed); let s = ''; for (let i = 0; i < 26; i++) s += E(i * 25 + r() * 16 - 12, y + r() * h * .45, 46 + r() * 26, h * (.4 + r() * .2), f, o); return s; };
  const rain = (x1, x2, y1, y2, n, seed, f) => { const r = rng(seed); let s = ''; for (let i = 0; i < n; i++) { const x = x1 + r() * (x2 - x1), y = y1 + r() * (y2 - y1 - 26); s += `<line x1="${x}" y1="${y}" x2="${x - 4}" y2="${y + 15}" stroke="${f || '#5b7fa6'}" stroke-width="1.6" opacity=".75"/>`; } return `<g class="drop">${s}</g>`; };
  const sun = (x, y, dim) => dim ? E(x, y, 30, 30, '#fff7d6', .35) + E(x, y, 17, 17, '#fff3c4', .75) : E(x, y, 34, 34, '#fff3b0', .4) + E(x, y, 19, 19, '#ffe27a');
  const D = {
    cumulus: () => heap(140, 208, 44, PUFF(54), 11) + heap(320, 208, 58, PUFF(72), 29) + heap(500, 208, 34, PUFF(42), 47),
    towering: () => heap(130, 210, 32, PUFF(44), 41) + heap(312, 212, 158, [[0, 78], [.2, 74], [.45, 56], [.62, 60], [.8, 42], [1, 20]], 7) + heap(490, 210, 38, PUFF(48), 53),
    cumulonimbus: () => rain(212, 392, 216, 304, 70, 5) + `<path d="M46 50 Q150 30 300 26 Q460 28 566 46 Q500 60 430 66 Q390 74 372 96 L232 96 Q214 76 176 68 Q100 62 46 50Z" fill="#e3eaf2"/><path d="M46 50 Q180 60 300 60 Q440 60 566 46 Q500 62 430 68 Q390 76 372 98 L232 98 Q214 78 176 70 Q100 64 46 50Z" fill="#b7c5d5"/>`
      + heap(302, 216, 148, [[0, 112], [.15, 108], [.4, 88], [.65, 78], [.85, 72], [1, 62]], 3, '#8496ab', '#3f4e63')
      + `<path class="flash" d="M286 214 L268 250 L284 250 L262 300 L304 242 L288 242 L302 214Z" fill="#fff2a8" stroke="#facc15"/>`,
    stratus: () => sheet(196, 40, '#b4bfcc', .75, 13) + sheet(188, 30, '#ccd5df', .7, 17),
    fog: () => sheet(276, 30, '#e8edf2', .62, 5) + sheet(288, 26, '#f4f7fa', .7, 9) + sheet(262, 18, '#e2e8ef', .4, 21),
    stratocumulus: () => { const r = rng(9); let s = ''; for (let i = 0; i < 9; i++) s += heap(20 + i * 70 + r() * 16, 196 + (i % 2) * 14, 20 + r() * 8, [[0, 40], [.6, 34], [1, 20]], 50 + i * 7, '#8698ad'); return s; },
    nimbostratus: () => rain(0, 600, 186, 302, 110, 7, '#6f8aa8') + sheet(94, 44, '#8b98a8', .95, 3) + sheet(126, 50, '#76849a', .95, 8) + sheet(160, 36, '#667487', .92, 15),
    altostratus: () => sun(430, 92, true) + sheet(118, 46, '#a9b6c6', .55, 4) + sheet(138, 36, '#b9c4d1', .5, 12),
    altocumulus: () => { let s = ''; for (let j = 0; j < 4; j++) for (let i = 0; i < 12; i++) { const r = rng(i * 31 + j * 97 + 5), x = 16 + i * 53 + (j % 2) * 24 + r() * 10, y = 122 + j * 20 + r() * 6, w = 17 + r() * 7; s += E(x, y + 3, w, 7, '#a8b7c8', .9) + E(x, y, w * .92, 6.4, '#f6f9fc'); } return s; },
    lenticular: () => [[300, 172, 150, 15], [306, 154, 124, 13], [302, 138, 94, 11], [306, 124, 60, 8]].map(([x, y, a, b]) => E(x, y + 4, a, b, '#9fb0c4') + E(x, y, a * .98, b * .9, '#f1f5f9')).join(''),
    cirrus: () => { const r = rng(17); let s = ''; for (let i = 0; i < 24; i++) { const x = 20 + r() * 520, y = 36 + r() * 58, l = 60 + r() * 90; s += `<path d="M${x} ${y} q${l * .5} ${-6 - r() * 10} ${l} ${4 + r() * 8} q10 4 8 12" fill="none" stroke="#fff" stroke-width="${1.4 + r() * 2.6}" stroke-linecap="round" opacity="${.45 + r() * .45}"/>`; } return s; },
    cirrostratus: () => `<linearGradient id="v${++uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".35"/><stop offset=".5" stop-color="#fff" stop-opacity=".62"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><rect y="0" width="600" height="165" fill="url(#v${uid})"/>` + sun(430, 84, true) + '<circle cx="430" cy="84" r="58" fill="none" stroke="#fff" stroke-width="5" opacity=".75"/><circle cx="430" cy="84" r="54" fill="none" stroke="#fbbf77" stroke-width="2" opacity=".7"/>',
    cirrocumulus: () => { let s = ''; for (let j = 0; j < 8; j++) for (let i = 0; i < 34; i++) { const r = rng(i * 13 + j * 71 + 3); s += E(66 + i * 14 + (j % 2) * 7 + Math.sin(i / 3 + j) * 4, 42 + j * 8 + Math.sin(i / 4) * 5, 4.6, 2.5, '#fff', (.6 + r() * .4).toFixed(2)); } return s; },
  };
  const GRAY = { stratus: 1, nimbostratus: 1, fog: 1, altostratus: 1 };
  function scene(cloud, pick, small) {
    const p = pick || {}, night = p.lift === 'night', id = 's' + (++uid), storm = cloud === 'cumulonimbus';
    const sky = night ? ['#0f2440', '#5b7ba3'] : storm ? ['#4b6078', '#a9bccd'] : GRAY[cloud] ? ['#8ea3b8', '#d5dee7'] : ['#3d8fd4', '#cfe6f7'];
    const mtn = p.lift === 'mountain' || cloud === 'lenticular';
    let s = `<defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${sky[0]}"/><stop offset="1" stop-color="${sky[1]}"/></linearGradient></defs><rect width="600" height="340" fill="url(#${id})"/>`;
    if (night) s += E(500, 60, 17, 17, '#f5f1d8') + E(508, 55, 15, 15, '#1b3352');
    else if (!GRAY[cloud] && cloud !== 'cirrostratus' && !storm) s += sun(530, 48);
    if (mtn) s += '<path d="M150 304 L262 196 L300 222 L336 186 L470 304Z" fill="#64748b"/><path d="M262 196 L240 217 L262 214 L278 224 L292 217Z M336 186 L316 205 L334 205 L350 214 L360 207Z" fill="#fff"/>';
    s += `<path d="M0 302 Q150 288 300 300 T600 296 V340 H0Z" fill="${night ? '#28442f' : '#5f9a57'}"/><path d="M0 318 Q200 306 600 322 V340 H0Z" fill="${night ? '#1e3626' : '#4d8547'}"/>`;
    if (cloud) s += `<g class="${small ? '' : 'grow'}">${D[cloud]()}</g>`;
    if (!small && p.lift && p.lift !== 'night') {
      const arrow = (x, y, c, k) => `<path class="rise ${k}" d="M${x} ${y} v-26 m-7 9 l7 -9 l7 9" fill="none" stroke="${c}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>`, c = p.lift === 'sun' ? '#f97316' : '#0d2a4a';
      if (p.lift === 'mountain') s += '<path d="M30 250 Q150 246 240 180 T420 214 T580 196" fill="none" stroke="#0d2a4a" stroke-width="3" stroke-dasharray="9 8" opacity=".7"/>';
      else (p.lift === 'strong' ? [180, 240, 300, 360, 420] : [170, 300, 430]).forEach((x, i) => { s += arrow(x, 292, c, ['', 'b', 'c'][i % 3]); });
    }
    if (!small) [[112, '20,000 ft'], [214, '6,500 ft']].forEach(([y, t]) => { s += `<line x1="0" x2="600" y1="${y}" y2="${y}" stroke="#fff" stroke-width="1" stroke-dasharray="3 7" opacity=".7"/><text x="8" y="${y - 5}" font-size="18" font-weight="700" fill="#fff" stroke="#0d2a4a" stroke-width="3.4" paint-order="stroke">${t}</text>`; });
    return `<svg viewBox="0 0 600 340" role="img" aria-label="${cloud ? data.clouds[cloud].name : 'Clear sky'}">${s}</svg>`;
  }

  // ---- screen ----
  const root = el('div', 'cb'); let mode = 'free', pick = {}, target = null, tries = 0, solved = false, streak = 0, order = [];
  const modes = el('div', 'modes'), ask = el('div', 'ask'), view = el('div', 'scene'), dials = el('div'), go = el('button', 'go'), out = el('div'), coll = el('div');
  out.setAttribute('aria-live', 'polite');
  const mb = [['free', 'Free build'], ['quest', 'Cloud orders']].map(([k, t]) => { const b = el('button', '', t); b.onclick = () => { mode = k; start(); }; modes.append(b); return [k, b]; });
  root.append(modes, ask, view, out, dials, go, coll, el('div', 'note', 'A teaching model. Real skies mix these ingredients, and clouds form and change in more ways than this. For a real flight, use the official weather.'));
  const btn = {};
  data.dials.forEach(([key, label, opts]) => {
    const d = el('div', 'dial'), o = el('div', 'opts'); d.append(el('div', '', label), o); btn[key] = {};
    opts.forEach(([v, t]) => { const b = el('button', '', t); b.onclick = () => { if (solved) return; pick[key] = v; paint(); if (out.firstChild) out.textContent = ''; view.innerHTML = scene(null, pick); }; o.append(b); btn[key][v] = b; });
    dials.append(d);
  });
  function paint(fix) {
    let n = 0; for (const k in btn) { if (pick[k]) n++; for (const v in btn[k]) { const b = btn[k][v], on = pick[k] === v; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); b.classList.toggle('fix', !!fix && fix === k && on); } }
    go.disabled = n < 4; go.textContent = solved ? 'Next cloud' : n < 4 ? 'Pick ' + (4 - n) + ' more' : 'Build it'; if (solved) go.disabled = false;
    mb.forEach(([k, b]) => { b.classList.toggle('on', k === mode); b.setAttribute('aria-pressed', k === mode); });
  }
  function card(cloud, why, verdict, good) {
    const c = el('div', 'card' + (good === true ? ' good' : good === false ? ' bad' : ''));
    if (verdict) c.append(el('div', 'verdict', verdict));
    if (!cloud) { c.append(el('h3', '', 'No cloud')); c.append(el('p', '', why)); return c; }
    const d = data.clouds[cloud], para = (b, t, cls) => { const p = el('p', cls || ''); p.append(el('b', '', b + ' '), t); c.append(p); };
    c.append(el('h3', '', d.name), el('div', 'tag', d.height)); if (why) c.append(el('p', '', why));
    para('Looks like:', d.looks); para('Why it forms:', d.why); para('In the airplane:', d.fly); para('Fun fact:', d.fact, 'fact'); return c;
  }
  function collection() {
    coll.textContent = ''; const n = names.filter(k => found[k]).length, r = el('div', 'row', 'Your cloud collection'); r.append(el('span', '', n + ' of ' + names.length + (n === names.length ? '. You found them all!' : ''))); const g = el('div', 'grid');
    names.forEach(k => { const b = el('button'); if (found[k]) { b.innerHTML = scene(k, null, true); b.append(data.clouds[k].name); b.onclick = () => { out.textContent = ''; out.append(card(k, '')); view.innerHTML = scene(k, null); view.scrollIntoView({ block: 'center' }); }; } else { b.disabled = true; b.append(el('div', 'q', '?'), 'Not built yet'); } g.append(b); });
    coll.append(r, g);
  }
  // Fewest changes from what they picked to a recipe that works
  function hint() {
    let best = null, bd = 9; const mine = data.dials.map(d => pick[d[0]]);
    for (const k in data.table) if (data.table[k][0] === target) { const v = k.split('|'), diff = v.map((x, i) => x !== mine[i] ? i : -1).filter(i => i >= 0); if (diff.length < bd) { bd = diff.length; best = [diff, v]; } }
    const i = best[0][0], d = data.dials[i]; return { key: d[0], n: bd, label: d[1], want: d[2].find(o => o[0] === best[1][i])[1] };
  }
  function start() {
    pick = {}; solved = false; tries = 0; out.textContent = '';
    if (mode === 'quest') {
      if (!order.length) { const r = names.slice().sort(() => Math.random() - .5); order = r.sort((a, b) => (!!found['q_' + a] - !!found['q_' + b]) || data.clouds[a].level - data.clouds[b].level); }
      target = order.shift(); ask.textContent = ''; ask.append('Cloud order' + (streak > 1 ? ', ' + streak + ' in a row' : '') + ':', el('b', '', 'Build a ' + data.clouds[target].name), data.clouds[target].looks);
    } else { target = null; ask.textContent = ''; ask.append(el('b', '', 'What will you make?'), 'Pick one of each and build it. Every mix gives you an answer.'); }
    view.innerHTML = scene(null, pick); paint(); collection();
  }
  go.onclick = () => {
    if (solved) { start(); root.scrollIntoView({ block: 'start' }); return; }
    const [cloud, why] = data.table[data.dials.map(d => pick[d[0]]).join('|')]; view.innerHTML = scene(cloud, pick); out.textContent = '';
    if (cloud) found[cloud] = 1;
    if (mode === 'free') { out.append(card(cloud, why)); paint(); }
    else if (cloud === target) { solved = true; streak = tries ? 0 : streak + 1; found['q_' + target] = 1; out.append(card(cloud, why, tries ? 'Got it, in ' + (tries + 1) + ' tries' : 'Perfect, first try', true)); paint(); }
    else {
      tries++; streak = 0; const h = hint(), c = el('div', 'card bad');
      c.append(el('div', 'verdict', cloud ? 'You built a ' + data.clouds[cloud].name + ' instead' : 'No cloud formed')); if (why) c.append(el('p', '', why)); if (cloud) c.append(el('p', '', data.clouds[cloud].why));
      c.append(el('p', '', tries === 1 ? 'Hint: change ' + (h.n === 1 ? 'just one thing: \u201c' : h.n + ' things. Start with \u201c') + h.label + '\u201d.' : 'Try \u201c' + h.label + '\u201d: ' + h.want + '.')); out.append(c); paint(h.key);
    }
    keep(); collection(); view.scrollIntoView({ block: 'start' });
  };
  start(); parentElement.append(root);
}
"""
