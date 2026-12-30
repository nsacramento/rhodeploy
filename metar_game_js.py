"""Rho — Crack the METAR screen (runs in the browser). Questions come from metar_game.py."""

CSS = """
:host { display:block; }
.mg { font-family:var(--st-font, sans-serif); color:#1a1a2e; max-width:760px; }
button { font:inherit; cursor:pointer; -webkit-tap-highlight-color:transparent; }
button:focus-visible { outline:3px solid #38bdf8; outline-offset:1px; }
.raw { background:#0d2a4a; border-radius:12px; padding:14px 12px; display:flex; flex-wrap:wrap; gap:6px; }
.raw button { font-family:ui-monospace, Menlo, Consolas, monospace; font-size:15.5px; font-weight:600; color:#e2ecf7; background:transparent; border:1.5px solid rgba(255,255,255,.28);
  border-radius:7px; padding:6px 8px; min-height:38px; text-align:left; overflow-wrap:anywhere; }
.raw button.ok { border-color:#4ade80; color:#bbf7d0; } .raw button.no { border-color:#fbbf24; color:#fde68a; }
.raw button.now { background:#38bdf8; border-color:#38bdf8; color:#0a1628; }
.raw button.extra { border-style:dashed; font-size:13.5px; font-weight:500; }
.prog { display:flex; justify-content:space-between; font-size:14px; font-weight:600; color:#475569; margin:12px 2px 6px; }
.track { height:6px; border-radius:3px; background:#cbd5e1; overflow:hidden; } .fill { height:100%; background:#15803d; transition:width .2s; }
.q { background:#fff; border:1px solid #cbd5e1; border-radius:12px; padding:14px; margin-top:12px; }
.q .tok { font-family:ui-monospace, Menlo, Consolas, monospace; font-weight:700; color:#0284c7; font-size:19px; overflow-wrap:anywhere; }
.q h3 { margin:2px 0 10px; padding:0; font-size:18px; line-height:1.35; }
.opt { display:block; width:100%; text-align:left; min-height:48px; margin-top:8px; padding:10px 13px; border-radius:10px; border:1.5px solid #94a3b8; background:#fff; color:#1a1a2e; font-size:15.5px; line-height:1.35; }
.opt[disabled] { cursor:default; color:#475569; border-color:#cbd5e1; }
.opt.right[disabled] { border:2px solid #15803d; background:#dcfce7; color:#14532d; font-weight:600; }
.opt.wrong[disabled] { border:2px solid #b45309; background:#fef3c7; color:#7c2d12; }
.why { margin-top:12px; padding:11px 13px; background:#e0f2fe; border-left:4px solid #0284c7; border-radius:8px; font-size:15px; line-height:1.5; } .why b { display:block; }
.next { width:100%; min-height:50px; margin-top:12px; border:0; border-radius:10px; background:#15803d; color:#fff; font-size:16px; font-weight:700; }
.done h3 { font-size:22px; color:#0d2a4a; } .done p { font-size:15.5px; line-height:1.55; margin:8px 0 0; }
.tip { font-size:13px; color:#475569; margin-top:10px; }
"""

JS = r"""
export default function ({ data, parentElement }) {
  const old = parentElement.querySelector('.mg');
  if (old && old.dataset.raw === data.raw) return;
  if (old) old.remove();
  const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
  const root = el('div', 'mg'); root.dataset.raw = data.raw;
  const steps = data.pieces.map((p, i) => ({ i, ...p.question })).filter(s => s.q).concat(data.finals.map(f => ({ i: -1, ...f })));
  const got = {}; let at = 0, right = 0;
  const raw = el('div', 'raw'), prog = el('div', 'prog'), track = el('div', 'track'), fill = el('div', 'fill'), box = el('div', 'q');
  raw.setAttribute('aria-label', 'The report, piece by piece'); track.append(fill); box.setAttribute('aria-live', 'polite'); root.append(raw, prog, track, box);

  const chips = data.pieces.map((p, i) => {
    const b = el('button', p.question ? '' : 'extra', p.tok);
    b.onclick = () => { if (!p.question) peek(p.tok, p.note); else if (got[i] != null) peek(p.tok, p.question.options[p.question.answer] + '. ' + p.question.explain); };
    raw.append(b); return b;
  });
  let tip = null;
  function peek(tok, text) { if (tip) tip.remove(); tip = el('div', 'why'); tip.append(el('b', '', tok), text); box.before(tip); }
  function head() {
    prog.textContent = ''; prog.append(el('span', '', at < steps.length ? 'Question ' + (at + 1) + ' of ' + steps.length : 'Finished'), el('span', '', right + ' right'));
    fill.style.width = 100 * at / steps.length + '%';
    chips.forEach((b, i) => { b.classList.toggle('now', at < steps.length && steps[at].i === i); b.classList.toggle('ok', got[i] === true); b.classList.toggle('no', got[i] === false); });
  }
  function show() {
    if (tip) { tip.remove(); tip = null; }
    head(); box.textContent = ''; box.className = 'q';
    if (at >= steps.length) return finish();
    const s = steps[at];
    box.append(s.i >= 0 ? el('div', 'tok', data.pieces[s.i].tok) : el('div', 'tok', 'Now put it together'), el('h3', '', s.q));
    const opts = s.options.map((t, n) => { const b = el('button', 'opt', t); b.onclick = () => answer(n, opts); box.append(b); return b; });
  }
  function answer(n, opts) {
    const s = steps[at], ok = n === s.answer; if (ok) right++; if (s.i >= 0) got[s.i] = ok;
    opts.forEach((b, i) => { b.disabled = true; if (i === s.answer) b.classList.add('right'); else if (i === n) b.classList.add('wrong'); });
    const w = el('div', 'why'); w.append(el('b', '', ok ? 'Right.' : 'Not quite.'), s.explain); box.append(w);
    const nx = el('button', 'next', at + 1 < steps.length ? 'Next' : 'See the whole report'); nx.onclick = () => { at++; show(); root.scrollIntoView({ block: 'nearest' }); }; box.append(nx);
    head(); fill.style.width = 100 * (at + 1) / steps.length + '%'; nx.scrollIntoView({ block: 'nearest' }); nx.focus({ preventScroll: true });
  }
  function finish() {
    const pct = right / steps.length; box.className = 'q done';
    box.append(el('h3', '', right + ' of ' + steps.length + (pct === 1 ? '. You cracked it!' : pct >= .7 ? '. Nice decoding.' : '. Good practice. Try another.')));
    const p = el('p'); p.append(el('b', '', 'In plain English: '), data.plain); box.append(p);
    const again = el('button', 'next', 'Play this one again'); again.onclick = () => { at = 0; right = 0; for (const k in got) delete got[k]; show(); }; box.append(again);
    box.append(el('div', 'tip', 'Tap any piece of the report to see what it means. For a new one, use the controls at the top.'));
  }
  parentElement.append(root); show();
}
"""
