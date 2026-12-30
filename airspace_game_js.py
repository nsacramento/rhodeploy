"""Rho — Airspace screen (runs in the browser). Slices, rules and questions come from airspace_game.py."""

CSS = """
.ag { font-family:var(--st-font, sans-serif); color:#1a1a2e; max-width:900px; }
.sky { position:relative; border-radius:14px; overflow:hidden; touch-action:none; user-select:none; -webkit-user-select:none; } .sky canvas { display:block; width:100%; }
.pad { display:flex; gap:10px; margin-top:10px; } .pad button { flex:1; min-height:56px; border-radius:12px; border:0; background:#0d2a4a; color:#fff; font-size:17px; font-weight:700; touch-action:none; user-select:none; -webkit-user-select:none; } .pad button:active { background:#0284c7; }
.hud { display:flex; flex-wrap:wrap; gap:7px; margin:10px 0; } .hud span { font-size:14px; font-weight:700; padding:5px 10px; border-radius:7px; background:#e2e8f0; color:#475569; } .hud span.on { background:#15803d; color:#fff; } .hud span.stat { background:none; padding-left:2px; color:#334155; font-weight:600; }
.toast { min-height:24px; font-size:15px; font-weight:600; line-height:1.4; margin:8px 2px 0; color:#334155; } .toast.bad { color:#9f1239; }
.layer { display:flex; gap:12px; padding:11px 2px; border-bottom:1px solid #dbe2ea; line-height:1.45; font-size:14.5px; } .layer i { flex:0 0 10px; border-radius:4px; } .layer b { font-size:16px; } .layer small { font-size:14px; color:#475569; display:block; }
"""

JS = r"""
export default function ({ data, parentElement }) {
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
    c.fillStyle = '#6b8e4e'; c.fillRect(0, H - PADB, W, PADB); c.fillStyle = '#334155'; const ax = X(0); if (ax > -40 && ax < W + 40) { c.fillRect(ax - 22, H - PADB, 44, 4); c.fillStyle = '#fff'; c.font = '700 12px Arial'; c.fillText(data.icao, ax, H - PADB / 2 + 2); }
    c.fillStyle = 'rgba(255,255,255,.84)'; c.fillRect(0, 0, PADL, H - PADB); c.textAlign = 'right'; c.font = '600 11.500px Arial'; c.fillStyle = '#334155';
    for (const [ft, t] of [[18000, '18,000'], [10000, '10,000'], [4000, '4,000'], [G + 1200, nm(G + 1200)], [G, 'ground']]) if (ft >= G && !(ft === 4000 && G > 2600)) { c.fillText(t, PADL - 5, Y(ft) + (ft === G ? -6 : 0)); c.fillRect(PADL - 3, Y(ft) - .5, 5, 1); }
  }
  function plane(x, y, tilt) { c.save(); c.translate(x, y); c.rotate(tilt); c.scale(1.15, 1.15); c.fillStyle = '#fff'; c.strokeStyle = '#0d2a4a'; c.lineWidth = 1.6; c.lineJoin = 'round'; c.beginPath(); c.moveTo(19, 1); c.quadraticCurveTo(17, -4, 9, -5); c.lineTo(4, -10); c.lineTo(-5, -10); c.lineTo(-8, -5); c.lineTo(-20, -3); c.lineTo(-24, -11); c.lineTo(-28, -11); c.lineTo(-27, 1); c.quadraticCurveTo(-8, 7, 12, 5); c.closePath(); c.fill(); c.stroke(); c.fillStyle = '#7dd3fc'; c.fillRect(-3, -8.500, 7, 4); c.fillStyle = '#0284c7'; c.fillRect(-7, -12, 18, 2.600); c.strokeStyle = '#0d2a4a'; c.beginPath(); c.moveTo(20, -7); c.lineTo(20, 8); c.stroke(); c.restore(); }

  function question(box, s, head, done, label) {
    box.textContent = ''; box.className = 'q'; box.style.display = ''; if (head) box.append(el('div', 'tok', head)); box.append(el('h3', '', s.q));
    const opts = s.options.map((t, i) => { const b = el('button', 'opt', t); b.onclick = () => { const ok = i === s.answer; opts.forEach((o, j) => { o.disabled = true; if (j === s.answer) o.classList.add('right'); else if (j === i) o.classList.add('wrong'); }); const w = el('div', 'why'); w.append(el('b', '', ok ? 'Right.' : 'Not quite.'), s.explain); const nx = el('button', 'next', label || 'Continue'); nx.onclick = () => done(ok); box.append(w, nx); nx.scrollIntoView({ block: 'nearest' }); nx.focus({ preventScroll: true }); }; box.append(b); return b; });
    box.scrollIntoView({ block: 'nearest', behavior: still ? 'auto' : 'smooth' });
  }

  // ══ Checkride drill: one column, top to bottom ══
  if (data.mode === 'drill') {
    const d = data.drill, prog = el('div', 'prog'), track = el('div', 'track'), fill = el('div', 'fill'), box = el('div', 'q'), intro = el('div', 'toast', 'Your examiner points down: \u201cWe\u2019re ' + d.where + ' at 18,000 ft. From here to the ground, name each airspace and what it needs.\u201d'); track.append(fill); root.append(intro, view, prog, track, box); view.style.marginTop = '10px';
    let at = 0, right = 0; const miss = [];
    const draw = () => { size(W < 560 ? 330 : 400); const open = at >= d.qs.length ? 99 : d.qs[at].layer, X = (x) => PADL + (x + data.half) / (2 * data.half) * (W - PADL); if (at >= d.qs.length) scene(X, -data.half, data.half); else { c.fillStyle = '#e8eef5'; c.fillRect(0, 0, W, H);
        scene(X, -999, -998); const w = Math.min(190, W * .5), cx = PADL + (W - PADL) / 2; d.layers.forEach((l, i) => { const y0 = Y(l.hi), y1 = Y(l.lo), known = i < open || (i === open && !d.qs[at].q.startsWith('Going') && !d.qs[at].q.startsWith('You')); c.fillStyle = known ? FILL[l.cls] : '#fff'; c.fillRect(cx - w / 2, y0, w, y1 - y0); if (known || i === open) { c.strokeStyle = known ? EDGE[l.cls] : '#0284c7'; c.lineWidth = i === open ? 3 : 1.5; c.strokeRect(cx - w / 2, y0, w, y1 - y0); } if (y1 - y0 > 13) { c.textAlign = 'center'; c.textBaseline = 'middle'; c.font = '800 ' + Math.min(22, (y1 - y0) * .6) + 'px Arial'; if (known || i === open) { c.fillStyle = known ? EDGE[l.cls] : '#0284c7'; c.fillText(known ? 'Class ' + l.cls : '?', cx, (y0 + y1) / 2); } } }); if (open < d.layers.length) plane(cx - w / 2 - 34, Math.max(18, (Y(d.layers[open].hi) + Y(d.layers[open].lo)) / 2), 0); }
      if (at >= d.qs.length) { c.strokeStyle = '#0d2a4a'; c.lineWidth = 2; c.setLineDash([4, 4]); c.beginPath(); c.moveTo(X(d.x), 0); c.lineTo(X(d.x), H - PADB); c.stroke(); c.setLineDash([]); } };
    const go = () => { prog.textContent = ''; prog.append(el('span', '', at < d.qs.length ? 'Question ' + (at + 1) + ' of ' + d.qs.length : 'Finished'), el('span', '', right + ' right')); fill.style.width = 100 * at / d.qs.length + '%'; draw();
      if (at < d.qs.length) return question(box, d.qs[at], '', (ok) => { if (ok) right++; else miss.push(d.qs[at]); at++; go(); }, at + 1 < d.qs.length ? 'Next' : 'See the full answer');
      box.textContent = ''; box.className = 'q done'; box.append(el('h3', '', right + ' of ' + d.qs.length + (right === d.qs.length ? '. Checkride ready.' : '. Now say it out loud.')), el('p', '', 'The full answer, ' + d.where + ', from the top down:'));
      for (const l of d.layers) { const r = el('div', 'layer'), i = el('i'); i.style.background = EDGE[l.cls]; const t = el('div'); t.append(el('b', '', l.title + (l.name ? ' (' + l.name + ')' : '')), el('small', '', l.range)); t.append(el('div', '', 'Enter: ' + l.enter + '.'), el('div', '', 'VFR weather, ' + (data.night ? 'night' : 'day') + ': ' + l.wx + '.'), el('div', '', 'Equipment: ' + l.gear + '.')); r.append(i, t); box.append(r); }
      const b = el('button', 'next', 'Try this spot again'); b.onclick = () => { at = 0; right = 0; miss.length = 0; go(); }; box.append(b, el('div', 'tip', 'Practice saying each line without looking. Press New spot for a different place.')); };
    const ro = new ResizeObserver(() => draw()); ro.observe(view); root.stop = () => ro.disconnect(); go(); return;
  }

  // ══ Fly it ══
  const hud = el('div', 'hud'), toast = el('div', 'toast', 'Hold Climb or Descend (or use the arrow keys, or drag on the picture). Visit every airspace before you run out of map.'), pad = el('div', 'pad'), box = el('div', 'q'), upB = el('button', '', '\u25B2 Climb'), dnB = el('button', '', '\u25BC Descend'); toast.setAttribute('role', 'status'); pad.append(upB, dnB); box.style.display = 'none'; root.append(hud, view, toast, pad, box);
  cv.setAttribute('aria-label', 'Side view of the airspace with your airplane');
  let seed = data.seed; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const START = -data.half + .5, END = data.half - .5; let x, alt, vy, held, target, clear, seen, clouds, right, asked, close, state, last = 0, raf = 0, nextCloud, flash;
  const want = [...new Set(data.cells.flatMap(q => q.col.map(l => l.cls)))].sort();
  function reset() { x = START; alt = Math.max(G + 500, G + 500); vy = 0; held = 0; target = null; clear = new Set(); seen = new Set(); clouds = []; right = 0; asked = 0; close = 0; state = 'ready'; nextCloud = START + 5; flash = 0; }
  function chips() { hud.textContent = ''; for (const k of want) { const s = el('span', seen.has(k) ? 'on' : '', 'Class ' + k); hud.append(s); } hud.append(el('span', 'stat', right + ' of ' + asked + ' right' + (close ? ' \u00b7 ' + close + ' too close to cloud' : ''))); }
  const say = (t, bad) => { toast.textContent = t; toast.className = 'toast' + (bad ? ' bad' : ''); };
  const boxOf = (q) => data.rules[layerAt(q.x, q.ft).key].box, FTNM = 6076;

  function draw() {
    size(W < 560 ? 400 : 470); const px = PADL + (W - PADL) * .2, k = (W - PADL) / VIEW, X = (v) => px + (v - x) * k; scene(X, x - 5, x + VIEW);
    for (const q of clouds) { const cx = X(q.x); if (cx < -120 || cx > W + 120) continue; const b = boxOf(q), w = q.w * k / 2, y0 = Y(q.ft + q.h / 2), y1 = Y(q.ft - q.h / 2), sx = b[2] / FTNM * k, vfr = layerAt(q.x, q.ft).cls !== 'A';
      if (vfr && b[1]) { const u = Y(q.ft + q.h / 2 + b[1]), d = Math.min(H - PADB, Y(q.ft - q.h / 2 - b[0])); c.fillStyle = 'rgba(190,18,60,.10)'; c.strokeStyle = '#be123c'; c.lineWidth = 1.6; c.setLineDash([5, 4]); c.fillRect(cx - w - sx, u, 2 * (w + sx), d - u); c.strokeRect(cx - w - sx, u, 2 * (w + sx), d - u); c.setLineDash([]); c.fillStyle = '#9f1239'; c.font = '700 11px Arial'; c.textAlign = 'center'; c.textBaseline = 'middle'; if (y0 - u > 12) c.fillText(nm(b[1]) + ' ft', cx, (u + y0) / 2); if (d - y1 > 12) c.fillText(nm(b[0]) + ' ft', cx, (d + y1) / 2); }
      c.fillStyle = '#fff'; c.strokeStyle = '#94a3b8'; c.lineWidth = 1.5; const h = y1 - y0; c.beginPath(); c.ellipse(cx, y1 - h * .32, w, h * .34, 0, 0, 7); c.ellipse(cx - w * .38, y0 + h * .48, w * .42, h * .4, 0, 0, 7); c.ellipse(cx + w * .3, y0 + h * .42, w * .5, h * .42, 0, 0, 7); c.save(); c.shadowColor = 'rgba(71,85,105,.55)'; c.shadowBlur = 5; c.fill(); c.restore(); if (vfr && !b[1]) { c.fillStyle = '#334155'; c.font = '700 11px Arial'; c.textAlign = 'center'; c.fillText('stay clear', cx, (y0 + y1) / 2); } }
    plane(px, Y(alt), Math.max(-.3, Math.min(.3, -vy * .5))); if (flash > 0) { c.strokeStyle = 'rgba(190,18,60,' + flash + ')'; c.lineWidth = 10; c.strokeRect(0, 0, W, H); }
    c.textAlign = 'left'; c.textBaseline = 'middle'; c.font = '800 15px Arial'; const l = layerAt(x, alt), t = nm(Math.round(alt / 50) * 50) + ' ft \u00b7 Class ' + l.cls, w = c.measureText(t).width + 18; c.fillStyle = '#0d2a4a'; c.beginPath(); c.roundRect(W - w - 8, 8, w, 30, 8); c.fill(); c.fillStyle = '#fff'; c.fillText(t, W - w + 1, 24);
    if (state === 'ready') { c.fillStyle = 'rgba(13,42,74,.88)'; c.beginPath(); c.roundRect(W / 2 - 105, H * .45 - 26, 210, 52, 12); c.fill(); c.fillStyle = '#fff'; c.textAlign = 'center'; c.font = '800 18px Arial'; c.fillText('Tap to take off', W / 2, H * .45 + 1); }
  }
  const who = (l) => l.name ? ' (' + l.name + ')' : '', idOf = (l) => l.cls + '|' + l.name;
  function gate(l) {
    const r = data.rules[l.key], k = l.key, first = !seen.has('q' + k), needs = 'ABCD'.includes(l.cls); state = 'ask'; held = 0; target = null; vy = 0; pad.style.display = 'none';
    say((needs ? 'Stop: ' : 'New airspace: ') + r.name + who(l) + (needs ? ' is right ahead.' : '.'));
    const resume = () => { clear.add(idOf(l) + (needs ? '' : k)); seen.add('q' + k); if (l.cls !== 'A') seen.add(l.cls); if (l.cls === 'A') { seen.add('A'); alt = 17400; clear.delete(idOf(l)); say('VFR stops at 18,000. Stay below it, at 17,500 or lower.'); } else say(needs ? (l.cls === 'B' ? '\u201cSkyhawk 123, cleared into the Class Bravo.\u201d You\u2019re in.' : (l.cls === 'C' ? '\u201cSkyhawk 123, Approach, go ahead.\u201d' : '\u201cSkyhawk 123, Tower, go ahead.\u201d') + ' Contact made. You\u2019re in.') : 'Fly on. ' + data.rules[k].name + ' needs no call.'); box.style.display = 'none'; pad.style.display = ''; chips(); state = 'fly'; last = 0; view.scrollIntoView({ block: 'nearest' }); };
    const mark = (ok) => { asked++; if (ok) right++; chips(); };
    if (l.cls === 'A' && !first) { alt = 17400; say('Class A again: VFR stays below 18,000.', true); pad.style.display = ''; state = 'fly'; last = 0; return; }
    question(box, { ...r.enter, q: 'What do you need to enter ' + r.name + '?' }, r.name + who(l), (ok) => { mark(ok); if (!first || l.cls === 'A') return resume(); question(box, { ...r.wx, q: 'VFR weather here, by ' + (data.night ? 'night' : 'day') + '?' }, r.name + who(l), (ok2) => { mark(ok2); resume(); }, 'Fly on'); }, first && l.cls !== 'A' ? 'Next' : 'Fly on');
  }
  function finish() { state = 'done'; pad.style.display = 'none'; box.style.display = ''; box.className = 'q done'; box.textContent = ''; const left = want.filter(k => !seen.has(k)); say('You ran out of map.');
    box.append(el('h3', '', right + ' of ' + asked + ' right' + (left.length ? '' : ', and you visited every airspace')), el('p', '', (close ? 'You came too close to ' + close + (close === 1 ? ' cloud. ' : ' clouds. ') : 'You kept your distance from every cloud. ') + (left.length ? 'Still to visit: Class ' + left.join(', Class ') + '.' : 'Now try the Checkride question at the top.')));
    const b = el('button', 'next', 'Fly it again'); b.onclick = () => { reset(); chips(); box.style.display = 'none'; pad.style.display = ''; say('Same airspace, new clouds.'); draw(); }; box.append(b); box.scrollIntoView({ block: 'nearest' }); }
  function step(t) {
    raf = requestAnimationFrame(step); if (state !== 'fly') { last = 0; return; } if (!root.isConnected) return root.stop(); const dt = last ? Math.min(.05, (t - last) / 1000) : 0; last = t;
    let v = lift(alt); if (target != null) { const d = target - v; vy += (Math.max(-1, Math.min(1, d * 14)) - vy) * Math.min(1, dt * 9); } else vy += (held - vy) * Math.min(1, dt * 7);
    v = Math.max(.035, Math.min(.985, v + vy * .26 * dt)); const na = unlift(v), nx = x + .62 * dt; flash = Math.max(0, flash - dt * 1.6);
    const l = layerAt(nx + .15, na), needs = 'ABCD'.includes(l.cls), id = idOf(l) + (needs ? '' : l.key); if (!clear.has(id)) { if (!needs || l.cls === 'A') { x = nx; alt = na; } draw(); return gate(l); }
    if (l.cls !== 'A' && !seen.has(l.cls)) { seen.add(l.cls); chips(); } x = nx; alt = na;
    if (x + VIEW > nextCloud && nextCloud < END - 3) { const base = lift(alt) + (rnd() - .5) * .5, ft = unlift(Math.max(.2, Math.min(.88, base))), h = ft < 4000 ? 500 : ft < 10000 ? 900 : 1500; clouds.push({ x: Math.max(nextCloud, x + VIEW * .8), ft, h, w: 1.7 + rnd() * 1.3, hit: false }); nextCloud = Math.max(nextCloud, x + VIEW * .8) + 7 + rnd() * 3.5; }
    for (const q of clouds) { if (q.hit) continue; const r = layerAt(x, alt), b = r.cls === 'A' ? [0, 0, 0] : boxOf(q), dx = Math.abs(x - q.x) - q.w / 2, up = alt - (q.ft + q.h / 2), dn = (q.ft - q.h / 2) - alt; if (dx < b[2] / FTNM && up < b[1] && dn < b[0]) { q.hit = true; close++; flash = 1; chips(); const inside = dx < 0 && up < 0 && dn < 0; say(inside ? 'You flew into a cloud. VFR pilots stay out, always.' : b[1] ? 'Too close to that cloud. In ' + data.rules[layerAt(q.x, q.ft).key].name + ' you need ' + nm(b[0]) + ' ft below, ' + nm(b[1]) + ' ft above, ' + (b[2] > 5000 ? '1 mile' : '2,000 ft') + ' to the side.' : 'Stay clear of clouds here.', true); } }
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
