"""Rho — Airport Signs screen (runs in the browser). Missions come from signs_game.py."""

CSS = """
.sg { font-family:var(--st-font, sans-serif); color:#1a1a2e; max-width:860px; }
.view { position:relative; border-radius:14px; overflow:hidden; background:#7dd3fc; } .view canvas { display:block; width:100%; touch-action:none; }
.mapbtn { position:absolute; top:10px; right:10px; min-height:44px; padding:0 13px; border-radius:10px; border:2px solid #fff; background:#0d2a4a; color:#fff; font-weight:700; font-size:15px; display:flex; align-items:center; gap:7px; }
.mapbtn svg { width:20px; height:20px; } .where { position:absolute; top:10px; left:10px; background:rgba(10,22,40,.82); color:#fff; font-weight:700; font-size:14px; padding:7px 11px; border-radius:8px; max-width:55%; }
.map { position:absolute; inset:0; background:#eef2f7; } .map canvas { height:100%; }
.zoom { position:absolute; right:10px; bottom:10px; display:flex; gap:8px; } .zoom button { min-width:44px; min-height:44px; border-radius:10px; border:1.5px solid #0d2a4a; background:#fff; color:#0d2a4a; font-size:20px; font-weight:700; } .zoom .txt { font-size:14px; padding:0 12px; }
.brief { background:#0d2a4a; color:#fff; border-radius:12px; padding:11px 14px; margin-bottom:10px; font-size:15px; line-height:1.45; } .brief b { font-size:17px; display:block; }
.radio { margin:0 0 11px; padding:10px 12px; border-radius:9px; background:#f1f5f9; border:1px solid #cbd5e1; font-size:15.5px; line-height:1.45; } .radio b { display:block; font-size:13px; color:#0369a1; }
.hot { font-size:13.5px; line-height:1.45; color:#7c2d12; background:#fff7ed; border-left:4px solid #ea580c; border-radius:7px; padding:9px 11px; margin-top:12px; }
.school canvas { width:100%; display:block; border-radius:12px; background:#8fb573; }
"""

JS = r"""
export default function ({ data, parentElement }) {
  const old = parentElement.querySelector('.sg');
  if (old && old.dataset.id === data.id) return;
  if (old) { old.stop && old.stop(); old.remove(); }
  const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
  const root = el('div', 'sg'); root.dataset.id = data.id; parentElement.append(root);
  const DPR = Math.min(2, window.devicePixelRatio || 1), RAD = Math.PI / 180, YEL = '#facc15';

  // ── One sign array, drawn flat: x is the left edge, base is the bottom ──
  const FONT = (h) => '800 ' + h + 'px "Arial Narrow", Arial, sans-serif';
  function arrow(c, x, y, r, a, col) {
    c.save(); c.translate(x, y); c.rotate(a * RAD); c.strokeStyle = c.fillStyle = col; c.lineWidth = r * .32; c.beginPath(); c.moveTo(0, r); c.lineTo(0, -r * .3); c.stroke();
    c.beginPath(); c.moveTo(0, -r * 1.05); c.lineTo(r * .72, -r * .05); c.lineTo(-r * .72, -r * .05); c.fill(); c.restore();
  }
  function panelW(c, p, h) {
    c.font = FONT(h * .66); const w = c.measureText(p.t || '').width;
    return p.k === 'dir' ? w + h * 1.15 : p.k === 'noentry' ? h * 1.05 : ['bound', 'stripes'].includes(p.k) ? h * 2.1 : Math.max(h * .95, w + h * .5);
  }
  function signW(c, ps, h) { return ps.reduce((s, p) => s + panelW(c, p, h), 0); }
  function drawSign(c, ps, x, base, h) {
    const tot = signW(c, ps, h), y = base - h;
    c.fillStyle = '#334155'; c.fillRect(x + tot * .12, base, Math.max(1, h * .07), h * .3); c.fillRect(x + tot * .88, base, Math.max(1, h * .07), h * .3);
    let px = x;
    for (const p of ps) {
      const w = panelW(c, p, h), mid = y + h * .53; c.textAlign = 'center'; c.textBaseline = 'middle'; c.font = FONT(h * .66);
      const bg = { red: '#c1121f', noentry: '#c1121f', dir: YEL, bound: YEL, stripes: YEL }[p.k] || '#0b0b0b'; c.fillStyle = bg; c.fillRect(px, y, w, h);
      c.lineWidth = Math.max(1, h * .045);
      if (p.k === 'red') { c.lineJoin = 'round'; c.lineWidth = h * .07; c.strokeStyle = '#000'; c.strokeText(p.t, px + w / 2, mid); c.fillStyle = '#fff'; c.fillText(p.t, px + w / 2, mid); }
      else if (p.k === 'loc' || p.k === 'rloc') { c.strokeStyle = YEL; c.strokeRect(px + h * .08, y + h * .08, w - h * .16, h * .84); c.fillStyle = YEL; c.fillText(p.t, px + w / 2, mid); }
      else if (p.k === 'dist') { c.fillStyle = '#fff'; c.fillText(p.t, px + w / 2, mid); }
      else if (p.k === 'dir') { const left = p.a < -20; arrow(c, left ? px + h * .52 : px + w - h * .52, y + h * .5, h * .27, Math.round(p.a / 45) * 45, '#0b0b0b'); c.fillStyle = '#0b0b0b'; c.fillText(p.t, left ? px + w / 2 + h * .32 : px + w / 2 - h * .32, mid); }
      else if (p.k === 'noentry') { c.strokeStyle = '#fff'; c.lineWidth = h * .09; c.beginPath(); c.arc(px + w / 2, y + h / 2, h * .33, 0, 7); c.stroke(); c.fillStyle = '#fff'; c.fillRect(px + w / 2 - h * .2, y + h * .44, h * .4, h * .12); }
      else if (p.k === 'bound') { c.fillStyle = '#0b0b0b'; for (const f of [.62, .76]) c.fillRect(px + w * .06, y + h * f, w * .88, h * .07); for (const f of [.2, .36]) for (let i = 0; i < 6; i++) c.fillRect(px + w * (.06 + i * .155), y + h * f, w * .1, h * .07); }
      else if (p.k === 'stripes') { c.save(); c.beginPath(); c.rect(px, y, w, h); c.clip(); c.strokeStyle = '#0b0b0b'; c.lineWidth = h * .2; for (let i = -2; i < 8; i++) { c.beginPath(); c.moveTo(px + i * h * .42, y + h); c.lineTo(px + i * h * .42 + h, y); c.stroke(); } c.restore(); }
      c.strokeStyle = 'rgba(0,0,0,.55)'; c.lineWidth = 1; c.strokeRect(px, y, w, h); px += w;
    }
  }

  // ── Questions: shared by both modes ──
  const got = []; let at = 0, right = 0, busy = false;
  const prog = el('div', 'prog'), track = el('div', 'track'), fill = el('div', 'fill'), box = el('div', 'q'); track.append(fill); box.setAttribute('aria-live', 'polite');
  function bar(n) { prog.textContent = ''; prog.append(el('span', '', at < n ? (data.school ? 'Sign ' : 'Decision ') + (at + 1) + ' of ' + n : 'Finished'), el('span', '', right + ' right')); fill.style.width = 100 * at / n + '%'; }
  function ask(s, n, next, lastLabel) {
    box.textContent = ''; box.className = 'q'; bar(n);
    if (s.radio) { const r = el('div', 'radio'); r.append(el('b', '', s.radio.who), (s.radio.who === 'Your plan' ? '' : '') + s.radio.text); box.append(r); }
    box.append(el('h3', '', s.q));
    const opts = s.options.map((t, i) => { const b = el('button', 'opt', t); b.onclick = () => {
      const ok = i === s.answer; if (ok) right++; got[at] = ok;
      opts.forEach((o, j) => { o.disabled = true; if (j === s.answer) o.classList.add('right'); else if (j === i) o.classList.add('wrong'); });
      const w = el('div', 'why'); w.append(el('b', '', ok ? 'Right.' : 'Not quite.'), (!ok && s.whys && s.whys[i] ? s.whys[i] + ' ' : '') + s.explain); box.append(w);
      const nx = el('button', 'next', at + 1 < n ? next : lastLabel); nx.onclick = () => { at++; go(); }; box.append(nx); bar(n); fill.style.width = 100 * (at + 1) / n + '%';
      nx.scrollIntoView({ block: 'nearest' }); nx.focus({ preventScroll: true });
    }; box.append(b); return b; });
  }
  function reset() { at = 0; right = 0; got.length = 0; }
  let go = () => {};

  // ══ Sign school ══
  if (data.school) {
    root.classList.add('school'); const cv = el('canvas'); cv.width = 760; cv.height = 300; cv.setAttribute('role', 'img'); cv.setAttribute('aria-label', 'The sign or marking in this question'); root.append(cv, prog, track, box); const c = cv.getContext('2d');
    const show = (s) => {
      c.fillStyle = '#9cc3e6'; c.fillRect(0, 0, 760, 110); c.fillStyle = '#7fa564'; c.fillRect(0, 110, 760, 190);
      if (['solid', 'dashed', 'ilsline', 'twline', 'enhanced', 'closed'].includes(s.k)) {
        c.fillStyle = '#5b6470'; c.beginPath(); c.moveTo(-120, 300); c.lineTo(230, 90); c.lineTo(530, 90); c.lineTo(880, 300); c.fill(); c.fillStyle = c.strokeStyle = YEL;
        const row = (y, h, dash) => { const k = (y - 90) / 210, l = 230 - 350 * k, r = 530 + 350 * k; if (!dash) c.fillRect(l, y, r - l, h); else for (let i = 0; i < 12; i++) c.fillRect(l + (r - l) * i / 12, y, (r - l) / 19, h); };
        const mid = (y0, y1) => { c.beginPath(); c.moveTo(376, y1); c.lineTo(378, y0); c.lineTo(382, y0); c.lineTo(384, y1); c.fill(); };
        if (s.k === 'solid') { mid(212, 300); row(130, 7, 1); row(146, 8, 1); row(165, 9); row(185, 10); }
        if (s.k === 'dashed') { mid(212, 300); row(130, 7); row(146, 8); row(165, 9, 1); row(185, 10, 1); }
        if (s.k === 'twline') { mid(190, 300); row(165, 11, 1); }
        if (s.k === 'ilsline') { mid(212, 300); row(150, 8); row(190, 10); const L = 230 - 350 * .4, R = 530 + 350 * .4; for (let i = 0; i < 9; i++) for (const d of [0, 14]) c.fillRect(L + 20 + (R - L - 40) * i / 9 + d, 150, 6, 48); }
        if (s.k === 'enhanced') { mid(120, 300); for (let i = 0; i < 5; i++) { const y = 130 + i * 34, w = 5 + i * 1.6, o = 20 + i * 8; c.fillRect(380 - o - w, y, w, 20); c.fillRect(380 + o, y, w, 20); } }
        if (s.k === 'closed') { c.lineWidth = 22; c.beginPath(); c.moveTo(270, 250); c.lineTo(490, 130); c.moveTo(300, 130); c.lineTo(500, 260); c.stroke(); }
      } else { c.fillStyle = '#5b6470'; c.beginPath(); c.moveTo(-40, 300); c.lineTo(330, 110); c.lineTo(430, 110); c.lineTo(800, 300); c.fill(); const p = [{ k: s.k, t: s.t, a: s.a }], w = signW(c, p, 128); drawSign(c, p, 380 - w / 2, 212, 128); }
    };
    go = () => { if (at < data.school.length) { show(data.school[at]); ask(data.school[at], data.school.length, 'Next sign', 'See your score'); return; }
      box.textContent = ''; box.className = 'q done'; bar(data.school.length); box.append(el('h3', '', right + ' of ' + data.school.length + (right === data.school.length ? '. Perfect.' : right > 12 ? '. Nearly there.' : '. Worth another round.')));
      const miss = data.school.filter((_, i) => !got[i]); if (miss.length) { const p = el('p'); p.append(el('b', '', 'Look at these again: '), miss.map(m => m.options[m.answer]).join('. ') + '.'); box.append(p); }
      const b = el('button', 'next', 'Go again'); b.onclick = () => { reset(); go(); }; box.append(b); };
    go(); return;
  }

  // ══ Taxi ══
  const brief = el('div', 'brief'); brief.append(el('b', '', 'Mission: taxi to runway ' + data.runway + ' at ' + data.airport), 'Route: ' + data.via.join(', ') + '. Check the map, then move one decision at a time.');
  const view = el('div', 'view'), cv = el('canvas'), where = el('div', 'where'), mb = el('button', 'mapbtn'); cv.setAttribute('role', 'img'); cv.setAttribute('aria-label', 'View from the cockpit');
  const ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M9 4 3 6.5v13L9 17l6 3 6-2.500v-13L15 7 9 4zM9 4v13M15 7v13"/></svg>';
  mb.innerHTML = ICON + '<span>Map</span>'; mb.setAttribute('aria-expanded', 'false'); view.append(cv, where, mb); root.append(brief, view, prog, track, box);
  const P = data.path, N = P.length - 1; let S = 0, raf = 0, mapEl = null;
  const pos = (s) => { const f = Math.max(0, Math.min(N, s / data.len * N)), i = Math.min(N - 1, Math.floor(f)), k = f - i; return [P[i][0] + (P[i + 1][0] - P[i][0]) * k, P[i][1] + (P[i + 1][1] - P[i][1]) * k]; };
  const dirAt = (s) => { const a = pos(Math.max(0, s - 7)), b = pos(Math.min(data.len, s + 7)); return Math.atan2(b[0] - a[0], b[1] - a[1]); };

  function draw() {
    const W = view.clientWidth || 360, H = Math.round(mapEl ? Math.min(560, Math.max(430, W * .7)) : Math.min(460, Math.max(270, W * .62))); if (cv.width !== W * DPR || cv.height !== H * DPR) { cv.width = W * DPR; cv.height = H * DPR; cv.style.height = H + 'px'; }
    const c = cv.getContext('2d'); c.setTransform(DPR, 0, 0, DPR, 0, 0);
    const hz = H * .36, f = W * .66 + 60, eye = 3.3, p = pos(S), th = dirAt(S), sn = Math.sin(th), cs = Math.cos(th), NEAR = 2.2;
    const cam = (q) => { const dx = q[0] - p[0], dy = q[1] - p[1]; return [dx * cs - dy * sn, dx * sn + dy * cs]; };
    const scr = (r, z) => [W / 2 + f * r / z, hz + f * eye / z];
    let g = c.createLinearGradient(0, 0, 0, hz); g.addColorStop(0, '#4a90c4'); g.addColorStop(1, '#dbeafe'); c.fillStyle = g; c.fillRect(0, 0, W, hz + 1);
    g = c.createLinearGradient(0, hz, 0, H); g.addColorStop(0, '#9dbb86'); g.addColorStop(1, '#6f9a55'); c.fillStyle = g; c.fillRect(0, hz, W, H - hz);
    c.fillStyle = '#5f7f5c'; const off = ((th / RAD) * f / 57) % 90; for (let i = -2; i < W / 45 + 4; i++) { c.beginPath(); c.arc(i * 45 - off, hz + 6, 16 + ((i * 37) % 9 + 9) % 9, Math.PI, 0); c.fill(); }
    const poly = (pts, col) => {
      const q = pts.map(cam), out = [];
      for (let i = 0; i < q.length; i++) { const a = q[i], b = q[(i + 1) % q.length]; if (a[1] >= NEAR) out.push(a); if ((a[1] >= NEAR) !== (b[1] >= NEAR)) { const k = (NEAR - a[1]) / (b[1] - a[1]); out.push([a[0] + (b[0] - a[0]) * k, NEAR]); } }
      if (out.length < 3) return; c.fillStyle = col; c.beginPath(); out.forEach((o, i) => { const s = scr(o[0], o[1]); i ? c.lineTo(s[0], s[1]) : c.moveTo(s[0], s[1]); }); c.closePath(); c.fill();
      if (col === '#6b7280') { c.strokeStyle = col; c.lineWidth = 1; c.stroke(); }
    };
    const strip = (a, b, w, col) => { const d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / d * w / 2, ny = (b[0] - a[0]) / d * w / 2; poly([[a[0] + nx, a[1] + ny], [b[0] + nx, b[1] + ny], [b[0] - nx, b[1] - ny], [a[0] - nx, a[1] - ny]], col); };
    const close = (q, r) => Math.abs(q[0] - p[0]) < r && Math.abs(q[1] - p[1]) < r;
    for (const t of data.near) poly(t, '#6b7280');
    for (const r of data.rwys) {
      poly(r.poly, '#3b4048'); const L = Math.hypot(r.b[0] - r.a[0], r.b[1] - r.a[1]), u = [(r.b[0] - r.a[0]) / L, (r.b[1] - r.a[1]) / L];
      for (let d = 60; d < L - 60; d += 61) { const a = [r.a[0] + u[0] * d, r.a[1] + u[1] * d]; if (close(a, 420)) strip(a, [a[0] + u[0] * 36, a[1] + u[1] * 36], 1, '#fff'); }
      for (const sd of [-1, 1]) for (let d = 4; d < L - 30; d += 30) { const o = sd * (r.w / 2 - 1.2), a = [r.a[0] + u[0] * d - u[1] * o, r.a[1] + u[1] * d + u[0] * o]; if (close(a, 240)) strip(a, [a[0] + u[0] * 30, a[1] + u[1] * 30], .9, '#fff'); }
      for (const [e, dir] of [[r.a, 1], [r.b, -1]]) if (close(e, 300)) for (let i = -4; i <= 4; i++) if (i) { const o = i * r.w / 10.5, a = [e[0] + dir * u[0] * 7 - u[1] * o, e[1] + dir * u[1] * 7 + u[0] * o]; strip(a, [a[0] + dir * u[0] * 42, a[1] + dir * u[1] * 42], 1.8, '#fff'); }
    }
    for (const l of data.lines) for (let i = 1; i < l.length; i++) if (close(l[i], 230)) strip(l[i - 1], l[i], .42, YEL);
    for (const h of data.holds) if (close(h, 200)) {
      const u = [Math.sin(h[2] * RAD), Math.cos(h[2] * RAD)], n = [u[1], -u[0]], w = h[3] / 2;
      strip([h[0] - u[0] * .9, h[1] - u[1] * .9], [h[0] + u[0] * 4.4, h[1] + u[1] * 4.4], h[3], '#4b5563');
      [0, 1.1, 2.2, 3.3].forEach((d, i) => { const m = [h[0] + u[0] * d, h[1] + u[1] * d]; if (i < 2) strip([m[0] - n[0] * w, m[1] - n[1] * w], [m[0] + n[0] * w, m[1] + n[1] * w], .5, YEL);
        else for (let x = -w; x < w; x += 1.9) strip([m[0] + n[0] * x, m[1] + n[1] * x], [m[0] + n[0] * (x + 1.1), m[1] + n[1] * (x + 1.1)], .5, YEL); });
    }
    const signs = []; const seen = new Set();
    for (const s of data.stops) for (const sg of s.signs) { const key = s.s + '|' + sg.side; if (seen.has(key)) continue; seen.add(key); const b = pos(s.s), h = dirAt(s.s), q = [b[0] + Math.sin(h) * sg.ahead + Math.cos(h) * sg.side * 9.5, b[1] + Math.cos(h) * sg.ahead - Math.sin(h) * sg.side * 9.5], k = cam(q); if (k[1] > 5 && k[1] < 95 && s.s > S - 4) signs.push([k, sg]); }
    signs.sort((a, b) => b[0][1] - a[0][1]);
    for (const [k, sg] of signs) { const z = k[1], h = f * 1.75 / z, b = scr(k[0], z), w = signW(c, sg.panels, h); let x = b[0] - w / 2; if (z < 30) x = Math.max(5, Math.min(W - w - 5, x)); drawSign(c, sg.panels, x, b[1] - h * .3, h); }
    // glareshield and heading
    c.fillStyle = '#111827'; c.beginPath(); c.moveTo(0, H); c.lineTo(0, H * .93); c.quadraticCurveTo(W / 2, H * .82, W, H * .93); c.lineTo(W, H); c.fill();
    c.fillStyle = '#e2e8f0'; c.font = '700 13px ui-monospace, Menlo, monospace'; c.textAlign = 'center'; c.textBaseline = 'middle'; let d = Math.round(((th / RAD) % 360 + 360) % 360) || 360; c.fillText('HDG ' + String(d).padStart(3, '0') + '\u00b0', W / 2, H * .945);
    if (mapEl) drawMap();
  }

  // ── The map ──
  let mcv, zoom = 1, pan = [0, 0], drag = null, showRoute = false, hints = 0;
  function drawMap() {
    const W = view.clientWidth, H = view.clientHeight; if (mcv.width !== W * DPR || mcv.height !== H * DPR) { mcv.width = W * DPR; mcv.height = H * DPR; }
    const c = mcv.getContext('2d'); c.setTransform(DPR, 0, 0, DPR, 0, 0); c.fillStyle = '#eef2f7'; c.fillRect(0, 0, W, H);
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const r of data.rwys) for (const q of r.poly) { x0 = Math.min(x0, q[0]); x1 = Math.max(x1, q[0]); y0 = Math.min(y0, q[1]); y1 = Math.max(y1, q[1]); }
    for (const m of data.map) for (const q of m[1]) { x0 = Math.min(x0, q[0]); x1 = Math.max(x1, q[0]); y0 = Math.min(y0, q[1]); y1 = Math.max(y1, q[1]); }
    const k = Math.min((W - 40) / (x1 - x0), (H - 116) / (y1 - y0)) * zoom, me = pos(S), cx = zoom > 1 ? me[0] : (x0 + x1) / 2, cy = zoom > 1 ? me[1] : (y0 + y1) / 2;
    const X = (q) => [W / 2 + (q[0] - cx) * k + pan[0], H / 2 - 28 - (q[1] - cy) * k + pan[1]];
    const shape = (pts, col) => { c.fillStyle = c.strokeStyle = col; c.lineWidth = 1; c.beginPath(); pts.forEach((q, i) => { const s = X(q); i ? c.lineTo(s[0], s[1]) : c.moveTo(s[0], s[1]); }); c.closePath(); c.fill(); c.stroke(); };
    for (const r of data.rwys) shape(r.poly, '#1f2937'); for (const m of data.map) shape(m[1], '#94a3b8');
    if (showRoute) { c.strokeStyle = '#db2777'; c.lineWidth = 4; c.lineJoin = 'round'; c.beginPath(); P.forEach((q, i) => { const s = X(q); i ? c.lineTo(s[0], s[1]) : c.moveTo(s[0], s[1]); }); c.stroke(); }
    const taken = [], put = (t, s, font, fg, bg) => { c.font = font; const w = c.measureText(t).width + 8, h = 19, b = [s[0] - w / 2, s[1] - h / 2, w, h]; if (b[0] < -5 || b[0] + w > W + 5 || taken.some(o => o[0] < b[0] + w && b[0] < o[0] + o[2] && o[1] < b[1] + h && b[1] < o[1] + o[3])) return; taken.push(b); c.fillStyle = bg; c.beginPath(); c.roundRect(b[0], b[1], w, h, 4); c.fill(); c.fillStyle = fg; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(t, s[0], s[1] + 1); };
    const m0 = X(me); taken.push([m0[0] - 12, m0[1] - 12, 24, 24]);
    for (const r of data.rwys) [[r.a, r.b, 0], [r.b, r.a, 1]].forEach(([a, b, i]) => { const s = X(a), t = X(b), d = Math.hypot(s[0] - t[0], s[1] - t[1]) || 1; put(r.ids[i], [s[0] + (s[0] - t[0]) / d * 13, s[1] + (s[1] - t[1]) / d * 13], '800 14px Arial', '#fff', r.ids[i] === data.runway ? '#15803d' : '#1f2937'); });
    const mid = (m) => [m[1].reduce((a, q) => a + q[0], 0) / m[1].length, m[1].reduce((a, q) => a + q[1], 0) / m[1].length], size = (m) => { const xs = m[1].map(q => q[0]), ys = m[1].map(q => q[1]); return Math.max(...xs) - Math.min(...xs) + Math.max(...ys) - Math.min(...ys); };
    const placed = {}; [...data.map].filter(m => !m[0].includes('/')).sort((a, b) => (data.via.includes(b[0]) - data.via.includes(a[0])) || a[0].length - b[0].length || size(b) - size(a)).forEach(m => { const s = X(mid(m)); if ((placed[m[0]] || []).some(o => Math.hypot(o[0] - s[0], o[1] - s[1]) < 110)) return; const n = taken.length; put(m[0], s, '700 12.500px Arial', '#0b0b0b', YEL); if (taken.length > n) (placed[m[0]] = placed[m[0]] || []).push(s); });
    c.save(); c.translate(m0[0], m0[1]); c.rotate(dirAt(S)); c.fillStyle = '#db2777'; c.strokeStyle = '#fff'; c.lineWidth = 2; c.beginPath(); c.moveTo(0, -13); c.lineTo(9, 10); c.lineTo(0, 5); c.lineTo(-9, 10); c.closePath(); c.fill(); c.stroke(); c.restore();
    c.fillStyle = '#0d2a4a'; c.font = '700 13px Arial'; c.textAlign = 'left'; c.fillText('N \u2191', 12, H - 16);
  }
  mb.onclick = () => {
    if (mapEl) { mapEl.remove(); mapEl = null; mb.innerHTML = ICON + '<span>Map</span>'; mb.setAttribute('aria-expanded', 'false'); where.style.display = ''; draw(); return; }
    mapEl = el('div', 'map'); mcv = el('canvas'); mcv.setAttribute('role', 'img'); mcv.setAttribute('aria-label', 'Airport map with your position'); const z = el('div', 'zoom');
    const hint = el('button', 'txt', showRoute ? 'Hide route' : 'Show route'), out = el('button', '', '\u2212'), inn = el('button', '', '+'); out.setAttribute('aria-label', 'Zoom out'); inn.setAttribute('aria-label', 'Zoom in');
    hint.onclick = () => { showRoute = !showRoute; if (showRoute) hints++; hint.textContent = showRoute ? 'Hide route' : 'Show route'; drawMap(); };
    out.onclick = () => { zoom = Math.max(1, zoom / 1.7); pan = [0, 0]; drawMap(); }; inn.onclick = () => { zoom = Math.min(9, zoom * 1.7); drawMap(); };
    mcv.onpointerdown = (e) => { drag = [e.clientX - pan[0], e.clientY - pan[1]]; mcv.setPointerCapture(e.pointerId); }; mcv.onpointermove = (e) => { if (drag) { pan = [e.clientX - drag[0], e.clientY - drag[1]]; drawMap(); } }; mcv.onpointerup = mcv.onpointercancel = () => { drag = null; };
    z.append(hint, out, inn); mapEl.append(mcv, z); view.insertBefore(mapEl, mb); mb.innerHTML = ICON + '<span>Close</span>'; mb.setAttribute('aria-expanded', 'true'); where.style.display = 'none'; draw();
  };

  function drive(to, then) {
    const from = S, d = to - from; if (d < 1 || matchMedia('(prefers-reduced-motion: reduce)').matches) { S = to; draw(); then(); return; }
    const ms = Math.min(8500, Math.max(1100, 700 + d * 17)), t0 = performance.now(); box.textContent = ''; box.append(el('div', 'tip', 'Taxiing. Tap the picture to skip ahead.')); let skip = false; cv.onclick = () => { skip = true; };
    const tick = (t) => { const k = skip ? 1 : Math.min(1, (t - t0) / ms), r = .18, e = (k < r ? k * k / (2 * r) : k > 1 - r ? (1 - r) - (1 - k) * (1 - k) / (2 * r) : k - r / 2) / (1 - r); S = from + d * e; draw(); if (k < 1) raf = requestAnimationFrame(tick); else { cv.onclick = null; then(); } }; raf = requestAnimationFrame(tick);
  }
  go = () => {
    const n = data.stops.length; bar(n);
    if (at < n) { const s = data.stops[at]; drive(s.s, () => { where.textContent = s.title; ask(s, n, 'Continue', 'Finish'); if (!at && data.hot) { const h = el('div', 'hot'); h.textContent = data.hot.length ? 'FAA hot spots at this airport. ' + data.hot.map(x => x[0] + ': ' + x[1]).join(' ') : 'No FAA hot spots are listed for this airport.'; box.append(h); } }); return; }
    box.textContent = ''; box.className = 'q done'; where.textContent = 'Runway ' + data.runway; showRoute = true;
    box.append(el('h3', '', right + ' of ' + n + (right === n ? '. Perfect taxi.' : right / n > .7 ? '. Nicely done.' : '. Good practice.')));
    const miss = data.stops.filter((_, i) => !got[i]); const p = el('p'); if (miss.length) p.append(el('b', '', 'Review: '), miss.map(m => m.options[m.answer]).join('. ') + '.'); else p.textContent = 'You reached runway ' + data.runway + ' without a single wrong move.'; box.append(p);
    if (hints) box.append(el('p', '', 'You looked at the route line. Try the next one with just the signs and the map.'));
    const b = el('button', 'next', 'Taxi this one again'); b.onclick = () => { reset(); S = 0; showRoute = false; hints = 0; go(); }; box.append(b, el('div', 'tip', 'For a different route, press New mission at the top.')); draw();
  };
  const ro = new ResizeObserver(() => draw()); ro.observe(view); root.stop = () => { cancelAnimationFrame(raf); ro.disconnect(); };
  draw(); go();
}
"""
