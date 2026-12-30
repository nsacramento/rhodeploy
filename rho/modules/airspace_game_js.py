"""Rho — Airspace screen (runs in the browser). Slices, rules and questions come from airspace_game.py."""

CSS = """
.ag { font-family:var(--st-font, sans-serif); color:#1a1a2e; max-width:900px; }
.sky { position:relative; border-radius:14px; overflow:hidden; touch-action:none; user-select:none; -webkit-user-select:none; } .sky canvas { display:block; width:100%; }
.pad { display:flex; gap:10px; margin-top:10px; } .pad button { flex:1; min-height:56px; border-radius:12px; border:0; background:#0d2a4a; color:#fff; font-size:17px; font-weight:700; touch-action:none; user-select:none; -webkit-user-select:none; } .pad button:active { background:#0284c7; }
.hud { display:flex; flex-wrap:wrap; gap:7px; margin:10px 0; } .hud span { font-size:14px; font-weight:700; padding:5px 10px; border-radius:7px; background:#e2e8f0; color:#475569; } .hud span.on { background:#15803d; color:#fff; } .hud span.stat { background:none; padding-left:2px; color:#334155; font-weight:600; }
.toast { min-height:24px; font-size:15px; font-weight:600; line-height:1.4; margin:8px 2px 0; color:#334155; } .toast.bad { color:#9f1239; }
.chart { position:relative; margin-top:10px; border-radius:14px; overflow:hidden; border:1px solid #94a3b8; background:#e8eef5; } .chart canvas { display:block; width:100%; touch-action:none; cursor:grab; }
.chart .btns { position:absolute; right:9px; bottom:9px; display:flex; gap:7px; } .chart .btns button { min-width:44px; min-height:44px; border-radius:10px; border:1.5px solid #0d2a4a; background:#fff; color:#0d2a4a; font-size:20px; font-weight:700; } .chart .btns .txt { font-size:14px; padding:0 11px; }
.chart .pick { position:absolute; left:9px; top:9px; min-height:44px; padding:0 14px; border:2px solid #fff; border-radius:10px; background:#15803d; color:#fff; font-size:15.5px; font-weight:700; }
details { margin-top:9px; background:#fff; border:1px solid #cbd5e1; border-radius:11px; font-size:15px; line-height:1.5; } summary { padding:11px 14px; font-weight:700; cursor:pointer; min-height:22px; } details > div { padding:0 14px 12px; } details p { margin:0 0 7px; } details .key { display:inline-block; width:34px; height:0; vertical-align:middle; margin-right:9px; }
.layer { display:flex; gap:12px; padding:11px 2px; border-bottom:1px solid #dbe2ea; line-height:1.45; font-size:14.5px; } .layer i { flex:0 0 10px; border-radius:4px; } .layer b { font-size:16px; } .layer small { font-size:14px; color:#475569; display:block; }
"""

JS = r"""
export default function ({ data, parentElement, setTriggerValue }) {
  const old = parentElement.querySelector('.ag');
  if (old && old.dataset.id === data.id) return;
  if (old) { old.stop && old.stop(); old.remove(); }
  const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
  const root = el('div', 'ag'); root.dataset.id = data.id; root.tabIndex = -1; parentElement.append(root);
  const DPR = Math.min(2, window.devicePixelRatio || 1), G = data.ground, TOP = 19500, still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const FILL = { A: '#cbd5e1', B: '#bfdbfe', C: '#f0c4f7', D: '#a5e3f5', E: '#fce7f3', G: '#eef7e6' }, EDGE = { A: '#475569', B: '#1d4ed8', C: '#a21caf', D: '#0369a1', E: '#db2777', G: '#65a30d' };
  // Heights are stretched near the ground: [ft, share of the picture]
  const SC = [[G, 0], [G + 1200, .17], [Math.max(4000, G + 2500), .42], [Math.max(10000, G + 4000), .72], [18000, .93], [TOP, 1]];
  const lift = (ft) => { for (let i = 1; i < SC.length; i++) if (ft <= SC[i][0] || i === SC.length - 1) return SC[i - 1][1] + (ft - SC[i - 1][0]) / (SC[i][0] - SC[i - 1][0]) * (SC[i][1] - SC[i - 1][1]); };
  const unlift = (v) => { for (let i = 1; i < SC.length; i++) if (v <= SC[i][1] || i === SC.length - 1) return SC[i - 1][0] + (v - SC[i - 1][1]) / (SC[i][1] - SC[i - 1][1]) * (SC[i][0] - SC[i - 1][0]); };
  data.cells = data.cells.map((q, i, a) => ({ ...q, x0: i ? q.x0 : -90, x1: i + 1 < a.length ? q.x1 : 90 }));
  const cellAt = (x) => data.cells.find(c => x >= c.x0 && x < c.x1) || data.cells[data.cells.length - 1];
  const layerAt = (x, ft) => { const col = cellAt(x).col; return col.find(l => ft >= l.lo && ft < l.hi) || col[col.length - 1]; };
  const nm = (n) => n.toLocaleString('en-US');
  let W = 360, H = 400, VIEW = 13; const PADB = 24, PADL = 50;
  const view = el('div', 'sky'), cv = el('canvas'); cv.setAttribute('role', 'img'); view.append(cv); const c = cv.getContext('2d');
  const Y = (ft) => H - PADB - lift(ft) * (H - PADB - 6);
  function size(h) { W = view.clientWidth || 360; H = h; VIEW = W < 560 ? 13 : 22; if (cv.width !== W * DPR || cv.height !== H * DPR) { cv.width = W * DPR; cv.height = H * DPR; cv.style.height = H + 'px'; } c.setTransform(DPR, 0, 0, DPR, 0, 0); }

  function scene(X, x0, x1, dim) {
    for (const q of data.cells) { if (q.x1 < x0 || q.x0 > x1) continue; const a = X(q.x0), b = X(q.x1); for (const l of q.col) { c.fillStyle = FILL[l.cls]; c.fillRect(a, Y(l.hi), b - a + .6, Y(l.lo) - Y(l.hi) + .6); } }
    c.lineWidth = 2.2;
    data.cells.forEach((q, i) => { if (q.x1 < x0 || q.x0 > x1) return; const a = X(q.x0), b = X(q.x1), prev = data.cells[i - 1];
      q.col.forEach((l, j) => { const up = q.col[j + 1]; if (up) { const s = 'GEDCBA'.indexOf(l.cls) > 'GEDCBA'.indexOf(up.cls) ? l : up; c.strokeStyle = EDGE[l.key === 'E' && up.key === 'EH' ? 'E' : s.cls]; c.setLineDash(['D', 'E'].includes(s.cls) ? [7, 5] : []); c.beginPath(); c.moveTo(a, Y(l.hi)); c.lineTo(b, Y(l.hi)); c.stroke(); } });
      if (prev) { const cuts = [...new Set([...q.col, ...prev.col].flatMap(l => [l.lo, l.hi]))].sort((m, n) => m - n); for (let k = 0; k + 1 < cuts.length; k++) { const m = (cuts[k] + cuts[k + 1]) / 2, u = q.col.find(l => m >= l.lo && m < l.hi), v = prev.col.find(l => m >= l.lo && m < l.hi); if (!u || !v || (u.cls === v.cls && u.name === v.name)) continue; const s = 'GEDCBA'.indexOf(u.cls) > 'GEDCBA'.indexOf(v.cls) ? u : v; c.strokeStyle = EDGE[s.cls]; c.setLineDash(['D', 'E'].includes(s.cls) ? [7, 5] : []); c.beginPath(); c.moveTo(a, Y(cuts[k])); c.lineTo(a, Y(cuts[k + 1])); c.stroke(); } } });
    c.setLineDash([]);
    // One label per block that is the same across neighbouring cells
    const runs = []; data.cells.forEach((q) => q.col.forEach(l => { const r = runs.find(o => o.x1 === q.x0 && o.l.key === l.key && o.l.name === l.name && o.l.lo === l.lo && o.l.hi === l.hi); if (r) r.x1 = q.x1; else runs.push({ x0: q.x0, x1: q.x1, l }); }));
    c.textAlign = 'center'; c.textBaseline = 'middle';
    for (const r of runs) { const a = Math.max(r.x0, x0), b = Math.min(r.x1, x1); if (b <= a) continue; const w = X(b) - X(a), h = Y(r.l.lo) - Y(r.l.hi), mx = (X(a) + X(b)) / 2, my = (Y(r.l.lo) + Y(r.l.hi)) / 2; if (w < 26 || h < 13) continue; c.fillStyle = EDGE[r.l.cls]; const big = Math.min(30, Math.max(12, h * .3)); c.font = '800 ' + big + 'px Arial'; c.fillText(r.l.cls, mx, my - (h > 52 && r.l.name && w > 90 ? 9 : 0)); if (h > 52 && r.l.name && w > 90) { c.font = '600 12px Arial'; c.fillText(r.l.name.length * 6.6 > w ? r.l.name.split(' ')[0] : r.l.name, mx, my + big * .62); } }
    c.fillStyle = '#6b8e4e'; c.fillRect(0, H - PADB, W, PADB); c.fillStyle = '#334155'; const ax = X(0); if (ax > -40 && ax < W + 40) { if (data.mode !== 'drill') c.fillRect(ax - 22, H - PADB, 44, 4); c.fillStyle = '#fff'; c.font = '700 12px Arial'; c.fillText(data.mode === 'drill' ? 'your spot' : data.icao, ax, H - PADB / 2 + 2); }
    c.fillStyle = 'rgba(255,255,255,.84)'; c.fillRect(0, 0, PADL, H - PADB); c.textAlign = 'right'; c.font = '600 11.500px Arial'; c.fillStyle = '#334155';
    for (const [ft, t] of [[18000, '18,000'], [10000, '10,000'], [4000, '4,000'], [G + 1200, nm(G + 1200)], [G, 'ground']]) if (ft >= G && !(ft === 4000 && G > 2600)) { c.fillText(t, PADL - 5, Y(ft) + (ft === G ? -6 : 0)); c.fillRect(PADL - 3, Y(ft) - .5, 5, 1); }
  }
  function plane(x, y, tilt) { c.save(); c.translate(x, y); c.rotate(tilt); c.scale(1.15, 1.15); c.fillStyle = '#fff'; c.strokeStyle = '#0d2a4a'; c.lineWidth = 1.6; c.lineJoin = 'round'; c.beginPath(); c.moveTo(19, 1); c.quadraticCurveTo(17, -4, 9, -5); c.lineTo(4, -10); c.lineTo(-5, -10); c.lineTo(-8, -5); c.lineTo(-20, -3); c.lineTo(-24, -11); c.lineTo(-28, -11); c.lineTo(-27, 1); c.quadraticCurveTo(-8, 7, 12, 5); c.closePath(); c.fill(); c.stroke(); c.fillStyle = '#7dd3fc'; c.fillRect(-3, -8.500, 7, 4); c.fillStyle = '#0284c7'; c.fillRect(-7, -12, 18, 2.600); c.strokeStyle = '#0d2a4a'; c.beginPath(); c.moveTo(20, -7); c.lineTo(20, 8); c.stroke(); c.restore(); }

  function question(box, s, head, done, label) {
    box.textContent = ''; box.className = 'q'; box.style.display = ''; if (head) box.append(el('div', 'tok', head)); box.append(el('h3', '', s.q));
    const opts = s.options.map((t, i) => { const b = el('button', 'opt', t); b.onclick = () => { const ok = i === s.answer; opts.forEach((o, j) => { o.disabled = true; if (j === s.answer) o.classList.add('right'); else if (j === i) o.classList.add('wrong'); }); const w = el('div', 'why'); w.append(el('b', '', ok ? 'Right.' : 'Not quite.'), s.explain); const nx = el('button', 'next', label || 'Continue'); nx.onclick = () => done(ok); box.append(w, nx); nx.scrollIntoView({ block: 'nearest' }); nx.focus({ preventScroll: true }); }; box.append(b); return b; });
    box.scrollIntoView({ block: 'nearest', behavior: still ? 'auto' : 'smooth' });
  }

  // ══ The chart: the FAA's own sectional, with the spot marked ══
  function chart(where) {
    const C = data.chart, wrap = el('div', 'chart'), cc = el('canvas'), g = cc.getContext('2d'), btns = el('div', 'btns'), plain = el('button', 'txt', 'Lines only'), out = el('button', '', '\u2212'), inn = el('button', '', '+'); let z = 10, lines = false, off = [0, 0], down = null, pin = null, pick = null, failed = 0, got = 0; const cache = {};
    cc.setAttribute('role', 'img'); cc.setAttribute('aria-label', 'Sectional chart with your spot marked, ' + where); out.setAttribute('aria-label', 'Zoom out'); inn.setAttribute('aria-label', 'Zoom in'); btns.append(plain, out, inn); wrap.append(cc, btns);
    const K = Math.cos(C.lat * Math.PI / 180) * 60, size0 = () => 256 * Math.pow(2, z), px = (la, lo) => { const s = size0(), q = Math.sin(la * Math.PI / 180); return [(lo + 180) / 360 * s, (.5 - Math.log((1 + q) / (1 - q)) / (4 * Math.PI)) * s]; }, geo = (X, Y) => { const s = size0(); return [Math.atan(Math.sinh(Math.PI * (1 - 2 * Y / s))) * 180 / Math.PI, X / s * 360 - 180]; };
    const URL_ = (x, y) => 'https://tiles.arcgis.com/tiles/ssFJjBXIUyZDrSYZ/arcgis/rest/services/VFR_Sectional/MapServer/tile/' + z + '/' + y + '/' + x;
    function paint() {
      const w = wrap.clientWidth || 360, h = Math.round(w < 560 ? 340 : 440); if (cc.width !== w * DPR || cc.height !== h * DPR) { cc.width = w * DPR; cc.height = h * DPR; cc.style.height = h + 'px'; } g.setTransform(DPR, 0, 0, DPR, 0, 0); g.fillStyle = lines ? '#f8fafc' : '#dfe8dc'; g.fillRect(0, 0, w, h);
      const c0 = px(C.spot[0], C.spot[1]), L = c0[0] - w / 2 - off[0], T = c0[1] - h / 2 - off[1], at = (la, lo) => { const p = px(la, lo); return [p[0] - L, p[1] - T]; };
      if (!lines) for (let x = Math.floor(L / 256); x <= (L + w) / 256; x++) for (let y = Math.floor(T / 256); y <= (T + h) / 256; y++) { const k = z + '/' + y + '/' + x; let im = cache[k]; if (!im) { im = cache[k] = new Image(); im.onload = () => { got++; paint(); }; im.onerror = () => { failed++; if (!got && failed > 2 && !lines) { lines = true; plain.textContent = 'Try the chart'; paint(); } }; im.src = URL_(x, y); } if (im.complete && im.naturalWidth) g.drawImage(im, Math.round(x * 256 - L), Math.round(y * 256 - T), 256, 256); }
      else {
        const nmAt = (q) => at(C.lat + q[1] / 60, C.lon + q[0] / K), ring = (r) => { g.beginPath(); r.forEach((q, i) => { const p = nmAt(q); i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]); }); g.closePath(); }, st = { E7: ['rgba(192,38,211,.28)', 9, []], E0: ['#c026d3', 2, [6, 5]], D: ['#0369a1', 2.4, [7, 5]], C: ['#a21caf', 3, []], B: ['#1d4ed8', 3.2, []] }, taken = [];
        for (const kind of ['E7', 'E0', 'D', 'C', 'B']) for (const l of C.lines) if (l[0] === kind) for (const r of l[3]) { ring(r); g.strokeStyle = st[kind][0]; g.lineWidth = st[kind][1]; g.setLineDash(st[kind][2]); g.stroke(); } g.setLineDash([]); g.textAlign = 'center'; g.textBaseline = 'middle';
        for (const l of C.lines) if (l[1]) { const p = nmAt(l[2]); if (p[0] < 14 || p[0] > w - 14 || p[1] < 14 || p[1] > h - 14 || taken.some(q => Math.hypot(q[0] - p[0], q[1] - p[1]) < 32)) continue; taken.push(p); g.fillStyle = st[l[0]][0]; const t = l[1].split('/'); g.font = '800 14px Arial'; if (t.length > 1) { g.fillText(t[0], p[0], p[1] - 9); g.fillRect(p[0] - 15, p[1] - 1, 30, 2); g.fillText(t[1], p[0], p[1] + 10); } else g.fillText(t[0], p[0], p[1]); }
        const a = at(C.lat, C.lon); g.fillStyle = '#0d2a4a'; g.beginPath(); g.arc(a[0], a[1], 4, 0, 7); g.fill(); g.font = '700 12px Arial'; g.fillText(data.icao, a[0], a[1] - 12);
      }
      const mark = (p, col) => { g.lineWidth = 7; g.strokeStyle = '#fff'; for (let i = 0; i < 2; i++) { g.beginPath(); g.arc(p[0], p[1], 13, 0, 7); g.moveTo(p[0] - 23, p[1]); g.lineTo(p[0] - 7, p[1]); g.moveTo(p[0] + 7, p[1]); g.lineTo(p[0] + 23, p[1]); g.moveTo(p[0], p[1] - 23); g.lineTo(p[0], p[1] - 7); g.moveTo(p[0], p[1] + 7); g.lineTo(p[0], p[1] + 23); g.stroke(); g.lineWidth = 3; g.strokeStyle = col; } g.fillStyle = col; g.beginPath(); g.arc(p[0], p[1], 2.6, 0, 7); g.fill(); };
      mark(at(C.spot[0], C.spot[1]), '#be123c'); if (pin) mark(at(pin[0], pin[1]), '#15803d');
      wrap.view = { L, T };
    }
    plain.onclick = () => { lines = !lines; plain.textContent = lines ? 'Sectional' : 'Lines only'; failed = 0; for (const k in cache) if (!cache[k].naturalWidth) delete cache[k]; paint(); };
    const zoom = (d) => { const n = Math.max(8, Math.min(12, z + d)); if (n === z) return; const f = Math.pow(2, n - z); off = [off[0] * f, off[1] * f]; z = n; paint(); }; out.onclick = () => zoom(-1); inn.onclick = () => zoom(1);
    cc.onpointerdown = (e) => { cc.setPointerCapture(e.pointerId); down = [e.clientX, e.clientY, off[0], off[1], false]; };
    cc.onpointermove = (e) => { if (!down) return; const dx = e.clientX - down[0], dy = e.clientY - down[1]; if (Math.hypot(dx, dy) > 7) down[4] = true; if (down[4]) { off = [down[2] + dx, down[3] + dy]; paint(); } };
    cc.onpointerup = (e) => { if (!down) return; const moved = down[4]; down = null; if (moved) return; const r = cc.getBoundingClientRect(), q = geo(wrap.view.L + e.clientX - r.left, wrap.view.T + e.clientY - r.top), dist = Math.hypot((q[1] - C.lon) * K, (q[0] - C.lat) * 60); if (pick) { pick.remove(); pick = null; }
      if (dist > C.reach) { pin = null; intro_('That spot is ' + Math.round(dist) + ' NM from ' + data.icao + '. Stay within ' + C.reach + ' NM, or pick another airport at the top.'); return paint(); }
      pin = q; pick = el('button', 'pick', 'Quiz me here'); pick.onclick = () => { pick.textContent = 'Loading...'; setTriggerValue('spot', { lat: q[0], lon: q[1] }); }; wrap.append(pick); paint(); };
    cc.onpointercancel = () => { down = null; };
    const ro2 = new ResizeObserver(() => paint()); ro2.observe(wrap); wrap.stop = () => ro2.disconnect(); wrap.recenter = paint; return wrap;
  }
  let intro_ = () => {};

  // ══ Checkride drill: one column, top to bottom ══
  if (data.mode === 'drill') {
    const d = data.drill, prog = el('div', 'prog'), track = el('div', 'track'), fill = el('div', 'fill'), box = el('div', 'q'), intro = el('div', 'toast', 'Your examiner points at the chart: \u201cWe\u2019re here, ' + d.where + ', at 18,000 ft. From here to the ground, name each airspace and what it needs.\u201d Tap anywhere on the chart to try another spot.'); track.append(fill); intro_ = (t) => { intro.textContent = t; }; const ch = chart(d.where), read = el('details'), cheat = el('details'); root.append(intro, ch, read, prog, track, box, view, cheat); view.style.marginTop = '12px';
    read.append(el('summary', '', 'How to read the chart')); { const w = el('div'); for (const [st, t] of [['4px solid #1d4ed8', 'Solid blue: Class B. 100 over 30 means the ceiling is 10,000 ft and the floor is 3,000 ft MSL. SFC means it starts at the ground.'], ['4px solid #a21caf', 'Solid magenta: Class C, labeled the same way. T means the top meets the Class B above.'], ['3px dashed #0369a1', 'Dashed blue: Class D, from the ground up. The number in the small box is its ceiling in hundreds of feet.'], ['3px dashed #c026d3', 'Dashed magenta: Class E that starts at the ground.'], ['9px solid rgba(192,38,211,.35)', 'Soft magenta shading: inside it, Class E starts at 700 ft above the ground. Outside, usually 1,200 ft.']]) { const p = el('p'), k = el('span', 'key'); k.style.borderTop = st; p.append(k, t); w.append(p); } w.append(el('p', '', 'Not drawn at all: Class A, from 18,000 ft up, and the Class E and G that fill in everything else.')); read.append(w); }
    cheat.append(el('summary', '', 'Look up the rules')); { const w = el('div'); for (const [n, en, wx, gear] of data.cheat) { const p = el('p'); p.append(el('b', '', n + '. '), 'Enter: ' + en + '. Weather, ' + (data.night ? 'night' : 'day') + ': ' + wx + '. Equipment: ' + gear + '.'); w.append(p); } cheat.append(w); }
    let at = 0, right = 0; const miss = [];
    const draw = () => { size(W < 560 ? 270 : 330); const open = at >= d.qs.length ? 99 : d.qs[at].layer, X = (x) => PADL + (x + data.half) / (2 * data.half) * (W - PADL); if (at >= d.qs.length) scene(X, -data.half, data.half); else { c.fillStyle = '#e8eef5'; c.fillRect(0, 0, W, H);
        scene(X, -999, -998); const w = Math.min(190, W * .5), cx = PADL + (W - PADL) / 2; d.layers.forEach((l, i) => { const y0 = Y(l.hi), y1 = Y(l.lo), known = i < open || (i === open && !d.qs[at].q.startsWith('Going') && !d.qs[at].q.startsWith('You')); c.fillStyle = known ? FILL[l.cls] : '#fff'; c.fillRect(cx - w / 2, y0, w, y1 - y0); if (known || i === open) { c.strokeStyle = known ? EDGE[l.cls] : '#0284c7'; c.lineWidth = i === open ? 3 : 1.5; c.strokeRect(cx - w / 2, y0, w, y1 - y0); } if (y1 - y0 > 13) { c.textAlign = 'center'; c.textBaseline = 'middle'; c.font = '800 ' + Math.min(22, (y1 - y0) * .6) + 'px Arial'; if (known || i === open) { c.fillStyle = known ? EDGE[l.cls] : '#0284c7'; c.fillText(known ? 'Class ' + l.cls : '?', cx, (y0 + y1) / 2); } } }); if (open < d.layers.length) plane(cx - w / 2 - 34, Math.max(18, (Y(d.layers[open].hi) + Y(d.layers[open].lo)) / 2), 0); }
      if (at >= d.qs.length) { c.strokeStyle = '#0d2a4a'; c.lineWidth = 2; c.setLineDash([4, 4]); c.beginPath(); c.moveTo(X(d.x), 0); c.lineTo(X(d.x), H - PADB); c.stroke(); c.setLineDash([]); } };
    const go = () => { prog.textContent = ''; prog.append(el('span', '', at < d.qs.length ? 'Question ' + (at + 1) + ' of ' + d.qs.length : 'Finished'), el('span', '', right + ' right')); fill.style.width = 100 * at / d.qs.length + '%'; draw();
      if (at < d.qs.length) return question(box, d.qs[at], '', (ok) => { if (ok) right++; else miss.push(d.qs[at]); at++; go(); }, at + 1 < d.qs.length ? 'Next' : 'See the full answer');
      box.textContent = ''; box.className = 'q done'; box.append(el('h3', '', right + ' of ' + d.qs.length + (right === d.qs.length ? '. Checkride ready.' : '. Now say it out loud.')), el('p', '', 'The full answer, ' + d.where + ', from the top down:'));
      for (const l of d.layers) { const r = el('div', 'layer'), i = el('i'); i.style.background = EDGE[l.cls]; const t = el('div'); t.append(el('b', '', l.title + (l.name ? ' (' + l.name + ')' : '')), el('small', '', l.range)); t.append(el('div', '', 'Enter: ' + l.enter + '.'), el('div', '', 'VFR weather, ' + (data.night ? 'night' : 'day') + ': ' + l.wx + '.'), el('div', '', 'Equipment: ' + l.gear + '.')); r.append(i, t); box.append(r); }
      const b = el('button', 'next', 'Try this spot again'); b.onclick = () => { at = 0; right = 0; miss.length = 0; go(); }; box.append(b, el('div', 'tip', 'Practice saying each line without looking. Press Random spot, or tap the chart, for a different place.')); };
    const ro = new ResizeObserver(() => draw()); ro.observe(view); root.stop = () => { ro.disconnect(); ch.stop(); }; go(); return;
  }

  // ══ Fly it ══
  const hud = el('div', 'hud'), toast = el('div', 'toast', 'Hold Climb or Descend (or use the arrow keys, or drag on the picture). Visit every airspace before you run out of map.'), pad = el('div', 'pad'), box = el('div', 'q'), upB = el('button', '', '\u25B2 Climb'), dnB = el('button', '', '\u25BC Descend'); toast.setAttribute('role', 'status'); pad.append(upB, dnB); box.style.display = 'none'; root.append(hud, view, toast, pad, box);
  cv.setAttribute('aria-label', 'Side view of the airspace with your airplane');
  let seed = data.seed; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const START = -data.half + .5, END = data.half - .5; let x, alt, vy, held, target, cur, left, times, seen, clouds, right, asked, close, state, last = 0, raf = 0, nextCloud, flash, wallNext, lastGap;
  const want = [...new Set(data.cells.flatMap(q => q.col.map(l => l.cls)))].sort();
  function reset() { x = START; alt = Math.max(G + 500, G + 500); vy = 0; held = 0; target = null; left = {}; times = {}; seen = new Set(); { const l = layerAt(START + .15, alt); cur = idOf(l); seen.add(l.cls); } clouds = []; right = 0; asked = 0; close = 0; state = 'ready'; nextCloud = START + 7; wallNext = false; lastGap = ''; flash = 0; }
  function chips() { hud.textContent = ''; for (const k of want) { const s = el('span', seen.has(k) ? 'on' : '', 'Class ' + k); hud.append(s); } hud.append(el('span', 'stat', right + ' of ' + asked + ' right' + (close ? ' \u00b7 ' + close + ' too close to cloud' : ''))); }
  const say = (t, bad) => { toast.textContent = t; toast.className = 'toast' + (bad ? ' bad' : ''); };
  const FTNM = 6076, WIDE = 2.5, ruleAt = (vx, ft) => { const l = layerAt(vx, ft); return l.cls === 'A' ? [0, 0, 0] : data.rules[l.key].box; };
  // The distance to keep belongs to the airspace YOU are in, so it changes as a cloud passes through different airspaces
  function cloud(cx, lo, hi, w) { const zones = cellAt(cx).col.filter(l => l.cls !== 'A').map(l => ({ l, b: data.rules[l.key].box })).map(({ l, b }) => ({ a: Math.max(l.lo, lo - b[0]), z: Math.min(l.hi, hi + b[1]), b })).filter(q => q.b[2] && q.z > q.a); return { x: cx, lo, hi, w, zones, hit: false, s: Math.floor(rnd() * 1e6) }; }
  // Every second obstacle is a wall with one way through, in an airspace you haven't visited if there is one
  function wall(cx) {
    const col = cellAt(cx).col.filter(l => l.cls !== 'A'), here = layerAt(x, alt).key, fresh = col.filter(l => !seen.has(l.cls) && l.key !== here && l.key !== lastGap), other = col.filter(l => l.key !== here && l.key !== lastGap), pool = fresh.length ? fresh : other.length ? other : col, l = pool[Math.floor(rnd() * pool.length)]; lastGap = l.key;
    const a = Math.max(lift(l.lo), .02), b = Math.min(lift(l.hi), .925), need = .15, room = b - a; let g0, g1; if (room <= need) { g0 = a; g1 = b; } else { const m = a + need / 2 + rnd() * (room - need); g0 = m - need / 2; g1 = m + need / 2; }
    const lo = unlift(g0), hi = unlift(g1), box = data.rules[l.key].box, top = lo - box[1], bot = hi + box[0]; if (top > G + 250) clouds.push(cloud(cx, G, top, 1.5)); if (bot < 17300) clouds.push(cloud(cx, bot, 17995, 1.5));
    say('Cloud wall ahead. The way through is in ' + data.rules[l.key].name + '.');
  }

  function draw() {
    size(W < 560 ? 400 : 470); const px = PADL + (W - PADL) * .2, k = (W - PADL) / VIEW, X = (v) => px + (v - x) * k; scene(X, x - 5, x + VIEW);
    for (const q of clouds) {
      const cx = X(q.x), w = q.w * k / 2, reach = 2.3 * k; if (cx + w + reach < 0 || cx - w - reach > W) continue;
      const y0 = Y(q.hi), y1 = Y(q.lo), mark = '#9f1239';
      for (const t of q.zones) { const sx = t.b[2] / FTNM * k * WIDE, a = Y(t.z), d = Y(t.a); c.fillStyle = 'rgba(190,18,60,.13)'; c.fillRect(cx - w - sx, a, 2 * (w + sx), d - a); c.strokeStyle = '#be123c'; c.lineWidth = 1.6; c.setLineDash([5, 4]); c.strokeRect(cx - w - sx, a, 2 * (w + sx), d - a); c.setLineDash([]); }
      c.save(); c.beginPath(); c.rect(cx - w, y0, 2 * w, y1 - y0); c.clip(); c.fillStyle = '#dfe7f0'; c.fillRect(cx - w * .86, y0 + 4, w * 1.72, y1 - y0 - (q.lo > G ? 8 : 0)); c.restore();
      let z = q.s; const rr = () => (z = (z * 16807 + 11) % 2147483647) / 2147483647, n = Math.max(1, Math.round((y1 - y0) / (w * .62))); c.save(); c.beginPath(); c.rect(cx - w - 2, y0 - 1, 2 * w + 4, y1 - y0 + 2); c.clip();
      for (let i = 0; i < n; i++) { const cy = y0 + (i + .5) * (y1 - y0) / n, rh = Math.max(5, (y1 - y0) / n * .72); for (const [o, f] of [[-.5, .5], [.48, .52], [0, .66]]) { c.fillStyle = ['#ffffff', '#f4f7fb', '#e9eff6'][Math.floor(rr() * 3)]; c.beginPath(); c.ellipse(cx + o * w + (rr() - .5) * 4, cy + (rr() - .5) * rh * .5, w * f, rh, 0, 0, 7); c.fill(); } } c.restore();
      c.strokeStyle = 'rgba(71,85,105,.45)'; c.lineWidth = 1; c.beginPath(); c.roundRect(cx - w, y0, 2 * w, y1 - y0, Math.min(14, (y1 - y0) / 2)); c.stroke();
      c.fillStyle = mark; c.textAlign = 'center'; c.textBaseline = 'middle'; c.font = '700 12px Arial';
      let clearOf = true;
      for (const t of q.zones) { const sx = t.b[2] / FTNM * k * WIDE, a = Y(t.z), d = Y(t.a), side = t.b[2] > 5000 ? '1 mile' : nm(t.b[2]) + ' ft'; clearOf = false;
        if (t.z > q.hi && y0 - a > 13) c.fillText(nm(t.b[1]) + ' ft', cx, (a + y0) / 2); if (t.a < q.lo && d - y1 > 13) c.fillText(nm(t.b[0]) + ' ft', cx, (d + y1) / 2);
        const flat = sx >= 50; if (d - a > (flat ? 15 : 50)) for (const sgn of [-1, 1]) { c.save(); c.translate(cx + sgn * (w + sx / 2), (a + d) / 2); if (!flat) c.rotate(-Math.PI / 2); c.fillText(side, 0, 0); c.restore(); } }
      c.fillStyle = '#334155'; if (clearOf && y1 - y0 > 12 && y1 - y0 < 60) c.fillText('stay clear', cx, (y0 + y1) / 2);
      else for (const l of cellAt(q.x).col) { if (l.cls === 'A' || data.rules[l.key].box[2]) continue; const a = Math.max(y0, Y(l.hi)), d = Math.min(y1, Y(l.lo)); if (d - a > 40) { c.fillText('stay', cx, (a + d) / 2 - 7); c.fillText('clear', cx, (a + d) / 2 + 7); } }
    }
    plane(px, Y(alt), Math.max(-.3, Math.min(.3, -vy * .5))); if (flash > 0) { c.strokeStyle = 'rgba(190,18,60,' + flash + ')'; c.lineWidth = 10; c.strokeRect(0, 0, W, H); }
    c.textAlign = 'left'; c.textBaseline = 'middle'; c.font = '800 15px Arial'; const l = layerAt(x, alt), t = nm(Math.round(alt / 50) * 50) + ' ft \u00b7 Class ' + l.cls, w = c.measureText(t).width + 18; c.fillStyle = '#0d2a4a'; c.beginPath(); c.roundRect(W - w - 8, 8, w, 30, 8); c.fill(); c.fillStyle = '#fff'; c.fillText(t, W - w + 1, 24);
    if (state === 'ready') { c.fillStyle = 'rgba(13,42,74,.88)'; c.beginPath(); c.roundRect(W / 2 - 105, H * .45 - 26, 210, 52, 12); c.fill(); c.fillStyle = '#fff'; c.textAlign = 'center'; c.font = '800 18px Arial'; c.fillText('Tap to take off', W / 2, H * .45 + 1); }
  }
  const who = (l) => l.name ? ' (' + l.name + ')' : '', idOf = (l) => l.key + '|' + l.name;
  function gate(l) {
    const r = data.rules[l.key], k = l.key, first = !seen.has('q' + k), needs = 'ABCD'.includes(l.cls); state = 'ask'; held = 0; target = null; vy = 0; pad.style.display = 'none';
    say('Leaving Class ' + cur[0] + '. ' + r.name + who(l) + (needs ? ' is right ahead.' : ' is next.'));
    const enter = () => { left[cur] = x; cur = idOf(l); seen.add('q' + k); seen.add(l.cls); };
    const resume = () => { if (l.cls === 'A') { seen.add('qA'); seen.add('A'); alt = 17400; say('VFR stops at 18,000. Stay below it, at 17,500 or lower.'); } else { enter(); say(needs ? (l.cls === 'B' ? '\u201cSkyhawk 123, cleared into the Class Bravo.\u201d You\u2019re in.' : (l.cls === 'C' ? '\u201cSkyhawk 123, Approach, go ahead.\u201d' : '\u201cSkyhawk 123, Tower, go ahead.\u201d') + ' Contact made. You\u2019re in.') : 'Fly on. ' + r.name + ' needs no call.'); } box.style.display = 'none'; pad.style.display = ''; chips(); state = 'fly'; last = 0; view.scrollIntoView({ block: 'nearest' }); };
    const mark = (ok) => { asked++; if (ok) right++; chips(); };
    if (l.cls === 'A' && !first) { alt = 17400; say('Class A again: VFR stays below 18,000.', true); pad.style.display = ''; state = 'fly'; last = 0; return; }
    const ent = { ...r.enter, q: 'What do you need to enter ' + r.name + '?' }, wx = { ...r.wx, q: 'VFR weather in ' + r.name + ', by ' + (data.night ? 'night' : 'day') + '?' }, n = times[k] = (times[k] || 0) + 1;
    // First visit: how to get in, then the weather. After that, one question each time you come in
    if (first && l.cls !== 'A') question(box, ent, r.name + who(l), (ok) => { mark(ok); question(box, wx, r.name + who(l), (ok2) => { mark(ok2); resume(); }, 'Fly on'); }, 'Next');
    else question(box, n % 2 && l.cls !== 'A' ? wx : l.cls === 'A' ? ent : n % 2 ? wx : ent, r.name + who(l), (ok) => { mark(ok); resume(); }, 'Fly on');
  }
  function finish() { state = 'done'; pad.style.display = 'none'; box.style.display = ''; box.className = 'q done'; box.textContent = ''; const left = want.filter(k => !seen.has(k)); say('You ran out of map.');
    box.append(el('h3', '', right + ' of ' + asked + ' right' + (left.length ? '' : ', and you visited every airspace')), el('p', '', (close ? 'You came too close to ' + close + (close === 1 ? ' cloud. ' : ' clouds. ') : 'You kept your distance from every cloud. ') + (left.length ? 'Still to visit: Class ' + left.join(', Class ') + '.' : 'Now try the Checkride question at the top.')));
    const b = el('button', 'next', 'Fly it again'); b.onclick = () => { reset(); chips(); box.style.display = 'none'; pad.style.display = ''; say('Same airspace, new clouds.'); draw(); }; box.append(b); box.scrollIntoView({ block: 'nearest' }); }
  function step(t) {
    raf = requestAnimationFrame(step); if (state !== 'fly') { last = 0; return; } if (!root.isConnected) return root.stop(); const dt = last ? Math.min(.05, (t - last) / 1000) : 0; last = t;
    let v = lift(alt); if (target != null) { const d = target - v; vy += (Math.max(-1, Math.min(1, d * 14)) - vy) * Math.min(1, dt * 9); } else vy += (held - vy) * Math.min(1, dt * 7);
    v = Math.max(.035, Math.min(.985, v + vy * .26 * dt)); const na = unlift(v), nx = x + .62 * dt; flash = Math.max(0, flash - dt * 1.6);
    const l = layerAt(nx + .15, na), needs = 'ABCD'.includes(l.cls), id = idOf(l);
    if (id !== cur) { if (left[id] != null && x - left[id] < 2.5) { left[cur] = x; cur = id; }          // just clipping a boundary: don't ask again
      else { if (!needs || l.cls === 'A') { x = nx; alt = na; } draw(); return gate(l); } }
    x = nx; alt = na;
    if (x + VIEW * .82 > nextCloud && nextCloud < END - 2) { const cx = nextCloud; if (wallNext) wall(cx); else { const v0 = Math.max(.2, Math.min(.86, lift(alt) + (rnd() - .5) * .22)), ft = unlift(v0), h = ft < 4000 ? 600 : ft < 10000 ? 1100 : 1700; clouds.push(cloud(cx, Math.max(G + 300, ft - h / 2), ft + h / 2, 1.5 + rnd())); } nextCloud += (wallNext ? 6.2 : 5.6) + rnd() * 1.4; wallNext = !wallNext; }
    for (const q of clouds) { const l2 = layerAt(x, alt); if (q.hit || l2.cls === 'A') continue; const need = data.rules[l2.key].box, dx = Math.abs(x - q.x) - q.w / 2, inside = dx < 0 && alt < q.hi && alt > q.lo;
      if (inside || (need[2] && dx < need[2] / FTNM * WIDE && alt < q.hi + need[1] && alt > q.lo - need[0])) { q.hit = true; close++; flash = 1; chips(); say(inside ? 'You flew into a cloud. VFR pilots stay out, always.' : 'Too close. In ' + data.rules[l2.key].name + ' you need ' + nm(need[0]) + ' ft below, ' + nm(need[1]) + ' ft above, and ' + (need[2] > 5000 ? '1 mile' : nm(need[2]) + ' ft') + ' to the side.', true); } }
    if (x >= END) { draw(); return finish(); } draw();
  }
  const start = () => { if (state === 'ready') { state = 'fly'; last = 0; } }, hold = (b, v) => { b.onpointerdown = (e) => { e.preventDefault(); b.setPointerCapture(e.pointerId); start(); target = null; held = v; }; b.onpointerup = b.onpointercancel = b.onlostpointercapture = () => { held = 0; }; b.oncontextmenu = (e) => e.preventDefault(); }; hold(upB, 1); hold(dnB, -1);
  let dragging = false; const aim = (e) => { const r = cv.getBoundingClientRect(); target = Math.max(.035, Math.min(.985, (H - PADB - (e.clientY - r.top)) / (H - PADB - 6))); };
  cv.onpointerdown = (e) => { cv.setPointerCapture(e.pointerId); if (state === 'ready') return start(); if (state === 'fly') { dragging = true; aim(e); } }; cv.onpointermove = (e) => { if (dragging && state === 'fly') aim(e); }; cv.onpointerup = cv.onpointercancel = () => { dragging = false; target = null; };
  const key = (e) => { const v = { ArrowUp: 1, ArrowDown: -1 }[e.key]; if (!v || !root.isConnected || !['fly', 'ready'].includes(state) || /INPUT|TEXTAREA|SELECT/.test((e.composedPath()[0] || {}).tagName || '')) return; e.preventDefault(); if (e.type === 'keydown') { start(); target = null; held = v; } else held = 0; }; addEventListener('keydown', key); addEventListener('keyup', key);
  const ro = new ResizeObserver(() => draw()); ro.observe(view); root.stop = () => { cancelAnimationFrame(raf); ro.disconnect(); removeEventListener('keydown', key); removeEventListener('keyup', key); };
  reset(); chips(); draw(); raf = requestAnimationFrame(step);
}
"""
