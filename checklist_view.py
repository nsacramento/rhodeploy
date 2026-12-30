"""
Rho — the checklist screen: one continuous list that runs in the browser.

Ticks are instant and keep working if the connection drops while the page is open. Only
which boxes are ticked is kept, in this browser tab. The checklist text is not stored there.
All text goes in as plain text, so it shows exactly as written.
"""

import hashlib

import streamlit as st

_CSS = """
:host { display:block; }
.ck { font-family: var(--st-font, sans-serif); color:#1a1a2e; max-width: 760px; }
.bar { position: sticky; top: 0; z-index: 5; background:#eef2f7; padding: 8px 0 10px; border-bottom:1px solid #cbd5e1; }
.row { display:flex; gap:8px; align-items:center; }
.count { font-weight:700; font-size:15px; flex:1; min-width:0; }
.track { height:6px; border-radius:3px; background:#cbd5e1; overflow:hidden; margin:7px 0 9px; }
.fill { height:100%; width:0; background:#15803d; transition: width .15s; }
button, select { font: inherit; font-size:14px; font-weight:600; min-height:42px; border-radius:8px; border:1.5px solid #94a3b8;
  background:#fff; color:#1a1a2e; padding:0 12px; cursor:pointer; }
select { flex:1; min-width:0; font-weight:500; }
button:focus-visible, select:focus-visible, label:focus-within { outline:3px solid #38bdf8; outline-offset:1px; }
button.em { background:#991b1b; border-color:#991b1b; color:#fff; }
button.skip { width:100%; margin-top:8px; background:#fef3c7; border-color:#b45309; color:#7c2d12; }
h3 { font-size:14px; letter-spacing:.04em; margin:22px 0 6px; padding:0; display:flex; justify-content:space-between; gap:8px; color:#0d2a4a; scroll-margin-top:150px; }
h3 span { font-weight:600; color:#475569; letter-spacing:0; white-space:nowrap; }
h3.done, h3.done span { color:#15803d; }
h3.red { color:#991b1b; }
.box { border:1px solid #cbd5e1; border-radius:10px; background:#fff; overflow:hidden; }
label { display:flex; gap:12px; align-items:center; padding:11px 12px; min-height:46px; box-sizing:border-box; border-bottom:1px solid #e2e8f0;
  cursor:pointer; scroll-margin-top:170px; -webkit-tap-highlight-color: transparent; }
label:last-child { border-bottom:0; }
input { width:24px; height:24px; flex:none; margin:0; accent-color:#15803d; }
.t { flex:1; font-size:16px; line-height:1.35; overflow-wrap:anywhere; }
.n { display:block; font-size:14px; color:#1d4ed8; }
label.on .t { color:#64748b; }
label.next { background:#e0f2fe; box-shadow: inset 4px 0 0 #0284c7; }
.sub { padding:9px 12px 5px; font-size:13px; font-weight:700; color:#475569; background:#f8fafc; border-bottom:1px solid #e2e8f0; }
.sub.plain { padding:0; height:5px; }
.rem { padding:8px 12px; font-size:14px; color:#475569; font-style:italic; border-bottom:1px solid #e2e8f0; }
.ref { padding:9px 12px; font-size:15px; border-bottom:1px solid #e2e8f0; overflow-wrap:anywhere; }
.emer .box { border-color:#991b1b; }
.end { margin:22px 0 6px; padding:14px; border-radius:10px; background:#dcfce7; color:#14532d; font-weight:700; text-align:center; }
.end.open { background:#fff; border:1px solid #cbd5e1; color:#475569; font-weight:600; }
.foot { margin:14px 0 30px; display:flex; gap:8px; }
.hide { display:none !important; }
"""

_JS = """
export default function ({ data, parentElement }) {
  const old = parentElement.querySelector('.ck');
  if (old && old.dataset.sig === data.sig) return;      // same checklist: keep it, and its scroll position
  if (old) old.remove();

  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const key = 'rho_ck_' + data.sig;
  let ticks = {};
  try { ticks = JSON.parse(sessionStorage.getItem(key) || '{}'); } catch (e) {}
  const save = () => { try { sessionStorage.setItem(key, JSON.stringify(ticks)); } catch (e) {} };

  const root = el('div', 'ck'); root.dataset.sig = data.sig;
  const bar = el('div', 'bar'), top = el('div', 'row'), count = el('div', 'count');
  count.setAttribute('role', 'status');
  const track = el('div', 'track'), fill = el('div', 'fill'); track.append(fill);
  const tools = el('div', 'row'), jump = el('select'); jump.setAttribute('aria-label', 'Jump to a section');
  jump.append(new Option('Jump to section', ''));
  const skip = el('button', 'skip hide');
  top.append(count); tools.append(jump); bar.append(top, track, tools, skip); root.append(bar);

  const views = {}, sections = [], items = [];
  for (const v of ['normal', 'emergency', 'reference']) { views[v] = el('div', v === 'emergency' ? 'emer' : ''); root.append(views[v]); }

  data.sections.forEach((s, si) => {
    const h = el('h3', s.style === 'emergency' ? 'red' : '', s.name), c = el('span'); h.append(c);
    const box = el('div', 'box'), sec = { h, c, style: s.style, items: [] };
    views[s.style].append(h, box); sections.push(sec);
    s.rows.forEach(([kind, text, note], ri) => {
      if (kind === 'item') {
        const id = si + '_' + ri, l = el('label'), i = el('input'), t = el('span', 't', text);
        i.type = 'checkbox'; i.checked = !!ticks[id];
        if (note) t.append(el('span', 'n', note));
        l.append(i, t); box.append(l);
        const it = { id, l, i, sec }; sec.items.push(it); if (s.style === 'normal') items.push(it);
        i.addEventListener('change', () => { if (i.checked) ticks[id] = 1; else delete ticks[id]; save(); paint(); });
      } else if (kind === 'box') box.append(el('div', text ? 'sub' : 'sub plain', text));
      else box.append(el('div', kind === 'remark' ? 'rem' : 'ref', text));
    });
    if (s.style === 'normal') jump.append(new Option(s.name, si));
  });

  const end = el('div', 'end'); views.normal.append(end);
  const foot = el('div', 'foot'), reset = el('button', '', 'Start over'); foot.append(reset); views.normal.append(foot);

  let skipped = null, view = 'normal', back = 0;
  const scroller = () => { let p = root; while (p) { p = p.parentElement || (p.getRootNode && p.getRootNode().host);
      if (p && p.scrollHeight > p.clientHeight + 2 && /auto|scroll/.test(getComputedStyle(p).overflowY)) return p; } return document.scrollingElement; };
  const show = (v) => {
    const sc = scroller(); if (view === 'normal') back = sc.scrollTop;
    view = v; for (const k in views) views[k].classList.toggle('hide', k !== v);
    jump.classList.toggle('hide', v !== 'normal'); track.classList.toggle('hide', v !== 'normal');
    buttons.forEach(b => { b.textContent = b.dataset.v === v ? 'Back to checklist' : b.dataset.label; b.style.flex = v === 'normal' ? '' : '1';
      b.classList.toggle('em', b.dataset.v === 'emergency' && v !== 'emergency'); });
    paint(); if (v === 'normal') sc.scrollTop = back; else root.scrollIntoView({ block: 'start' });
  };
  const buttons = [['reference', 'Speeds', ''], ['emergency', 'Emergency', 'em']].filter(([v]) => sections.some(s => s.style === v)).map(([v, label, cls]) => {
    const b = el('button', cls, label); b.dataset.v = v; b.dataset.label = label; b.addEventListener('click', () => show(view === v ? 'normal' : v)); tools.append(b); return b; });

  function paint() {
    const done = items.filter(x => x.i.checked).length;
    let last = -1; items.forEach((x, n) => { if (x.i.checked) last = n; });
    const next = items.find((x, n) => n > last && !x.i.checked);
    // Missed: unticked items behind you, in a section you started
    const missed = items.filter((x, n) => n < last && !x.i.checked && x.sec.items.some(y => y.i.checked));
    skipped = missed[0] || null;
    for (const s of sections) {
      const d = s.items.filter(x => x.i.checked).length, all = s.items.length && d === s.items.length;
      s.c.textContent = s.items.length ? (all ? 'Done' : d + ' of ' + s.items.length) : ''; s.h.classList.toggle('done', !!all);
      s.items.forEach(x => { x.l.classList.toggle('on', x.i.checked); x.l.classList.toggle('next', x === next); });
    }
    count.textContent = view === 'normal' ? done + ' of ' + items.length + ' done' : view === 'emergency' ? 'Emergency: fly the airplane first' : 'Speeds and data';
    fill.style.width = (items.length ? 100 * done / items.length : 0) + '%';
    skip.classList.toggle('hide', view !== 'normal' || !skipped);
    if (skipped) skip.textContent = missed.length + (missed.length === 1 ? ' item' : ' items') + ' missed. Go to: ' + skipped.sec.h.firstChild.textContent;
    const left = items.length - done; end.classList.toggle('open', left > 0);
    end.textContent = left ? left + ' items not ticked' : 'Checklist complete';
  }
  skip.addEventListener('click', () => { if (skipped) { skipped.l.scrollIntoView({ block: 'center' }); skipped.i.focus({ preventScroll: true }); } });
  jump.addEventListener('change', () => { if (jump.value !== '') { const h = sections[+jump.value].h; h.style.scrollMarginTop = bar.offsetHeight + 8 + 'px'; h.scrollIntoView({ block: 'start' }); } jump.value = ''; });
  let armed = 0;
  reset.addEventListener('click', () => {
    if (Date.now() - armed > 4000) { armed = Date.now(); reset.textContent = 'Tap again to clear every tick'; setTimeout(() => { reset.textContent = 'Start over'; }, 4000); return; }
    armed = 0; ticks = {}; save(); root.querySelectorAll('input').forEach(i => { i.checked = false; }); reset.textContent = 'Start over'; paint(); root.scrollIntoView({ block: 'start' });
  });

  // A checklist with only emergency or reference sections opens on that part
  parentElement.append(root);
  const first = ['normal', 'emergency', 'reference'].find(v => sections.some(s => s.style === v)) || 'normal';
  show(first);
}
"""


@st.cache_resource
def _component():
    return st.components.v2.component("rho_checklist", css=_CSS, js=_JS)


def show_checklist(doc_id, body, parsed):
    """Draw a parsed checklist (my_files.parse_checklist)."""
    sig = hashlib.sha256(("%s\n%s" % (doc_id, body)).encode("utf-8")).hexdigest()[:20]
    _component()(data={"sig": sig, "sections": parsed["sections"]}, key="ck_%s" % doc_id)
