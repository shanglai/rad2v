"""The viewer of a viz file: one HTML file with its CSS, script and data inline.

It loads nothing: its Content-Security-Policy is `default-src 'none'`, with only inline style and
script allowed, so a browser refuses any network request. It shows the viz file it embeds, or one
that the user opens (file picker, or drag and drop; a `.rad2v` file, plain or gzip), so one build
of the page serves any project.

Three linked panes:
1. Left, the documents as tabs: the story told top-down, the parts, proof, where to look, how to
   read, definitions. Every sentence and row is a unit with its fact ids as separate chips.
2. Top right, the top-down diagram of the selected part: system, process, the call path from the
   entry point to the part, and what the part is made of and calls. Shape by kind, outline by
   status, dashed for an ambiguous call.
3. Bottom right, the process map of the selected function: its control skeleton as a flow, with
   branches and their conditions, loops with a back edge and their exits, calls (a dashed mark for
   a call that is not waited for), `?` exits and ends. Hovering a step shows its values and where
   its variables come from.
Selecting a unit highlights the map steps and diagram nodes it is about; selecting a step or node
highlights and scrolls to the units about it. Next / Previous (buttons, or the arrow keys) walk the
selected process's story and its map together. Light and dark themes.
"""

import base64
import gzip
import hashlib
import json
import re
import struct
import zlib

from . import iso

STYLE = r"""
:root { --bg:#fbfaf7; --panel:#ffffff; --ink:#1d1d1b; --muted:#5d5d58; --line:#d9d6cf; --accent:#2f5d8a;
  --code:#f0eee8; --proved:#2e7d4f; --assumed:#a86b00; --failed:#b3261e; --notrun:#7b7b76; --library:#2f5d8a;
  --focus:#e0a000; --sel:#fff1c2; --selline:#c98a00; --chip:#e9eef4; --chipink:#2f4f6f; --end:#7a3e9d; --err:#b3261e; }
:root.dark { --bg:#0b1628; --panel:#0f1d34; --ink:#e3eefa; --muted:#9db3cc; --line:#27405f; --accent:#8fd0f5;
  --code:#16294a; --proved:#6cd39a; --assumed:#e0aa45; --failed:#f08a80; --notrun:#9aa6b4; --library:#8fd0f5;
  --focus:#ffcc4d; --sel:#3d3512; --selline:#ffcc4d; --chip:#1b3150; --chipink:#b8d8f2; --end:#c79be6; --err:#f08a80; }
* { box-sizing:border-box; }
html, body { height:100%; }
body { margin:0; background:var(--bg); color:var(--ink); font:14px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif; }
header { display:flex; gap:.8rem; align-items:center; justify-content:space-between; padding:.45rem .9rem; border-bottom:1px solid var(--line); background:var(--panel); height:50px; }
header h1 { font-size:1.05rem; margin:0; white-space:nowrap; }
header p { margin:0; color:var(--muted); font-size:.78rem; }
.tools { display:flex; gap:.4rem; align-items:center; }
button, label.button { font:inherit; font-size:.85rem; color:inherit; background:none; border:1px solid var(--line); border-radius:6px; padding:.15rem .55rem; cursor:pointer; }
button:focus-visible, [tabindex]:focus-visible { outline:3px solid var(--focus); outline-offset:1px; }
input[type=file] { display:none; }
main { display:grid; grid-template-columns:minmax(340px, 44%) 1fr; height:calc(100vh - 50px); }
#left { display:flex; flex-direction:column; border-right:1px solid var(--line); min-height:0; }
#tabs { display:flex; gap:2px; padding:.35rem .5rem 0; border-bottom:1px solid var(--line); flex-wrap:wrap; }
#tabs button { border:1px solid var(--line); border-bottom:none; border-radius:6px 6px 0 0; padding:.2rem .6rem; }
#tabs button[aria-selected="true"] { background:var(--panel); font-weight:600; }
#doc { overflow:auto; padding:.4rem 1rem 2rem; flex:1; background:var(--panel); }
#doc h2 { font-size:1rem; margin:1.1rem 0 .4rem; }
#doc h3 { font-size:.95rem; margin:1rem 0 .3rem; cursor:pointer; }
#doc h4 { font-size:.9rem; margin:.8rem 0 .2rem; }
#doc ul { margin:.2rem 0; padding-left:1.1rem; }
#doc li, #doc p { margin:.15rem 0; }
.u { cursor:pointer; border-radius:4px; padding:1px 3px; }
.u:hover { background:var(--code); }
.u.sel { background:var(--sel); box-shadow:inset 3px 0 0 var(--selline); }
.u.rel { background:var(--sel); }
code { background:var(--code); padding:0 .25em; border-radius:3px; font:12.5px/1.4 ui-monospace, Consolas, monospace; }
pre { background:var(--code); padding:.5rem; border-radius:6px; overflow:auto; font:12px/1.4 ui-monospace, Consolas, monospace; }
.chips { display:inline-flex; flex-wrap:wrap; gap:3px; margin-left:4px; vertical-align:baseline; }
.chip { display:inline-block; font:11px/1.3 ui-monospace, Consolas, monospace; background:var(--chip); color:var(--chipink); padding:0 4px; border-radius:8px; cursor:pointer; border:none; }
.src { font-size:.72rem; color:var(--muted); margin-left:4px; border:1px solid var(--line); border-radius:6px; padding:0 4px; }
.src.unsure { color:var(--assumed); border-color:var(--assumed); }
.src.against { color:var(--failed); border-color:var(--failed); }
.src.model { color:var(--end); border-color:var(--end); }
table { border-collapse:collapse; margin:.3rem 0 .6rem; font-size:.82rem; width:100%; }
th, td { border:1px solid var(--line); padding:.2rem .35rem; vertical-align:top; text-align:left; }
th { background:var(--code); font-weight:600; }
pre.prose { white-space:pre-wrap; overflow-wrap:anywhere; }
details.fold { margin:.4rem 0; color:var(--muted); }
details.fold summary { cursor:pointer; }
details.fold.group { color:inherit; border-left:2px solid var(--line); padding-left:.6rem; }
details.fold.group > summary { padding:.15rem 0; }
td details.more, li details.more { margin:.15rem 0 0; font-size:.95em; }
.deflink { border:none; padding:0; background:none; font:inherit; color:var(--accent); text-decoration:underline; }
.deflink code { color:var(--accent); }
caption { text-align:left; font-weight:600; font-size:.8rem; color:var(--muted); padding:.2rem 0; }
#right { display:grid; grid-template-rows:42% 58%; min-height:0; }
.pane { position:relative; min-height:0; display:flex; flex-direction:column; }
.pane + .pane { border-top:1px solid var(--line); }
.pane h2 { font-size:.78rem; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); margin:0; padding:.3rem .6rem; display:flex; justify-content:space-between; align-items:center; gap:.5rem; }
.pane .canvas { flex:1; overflow:auto; min-height:0; }
svg text { font:11.5px ui-monospace, Consolas, monospace; fill:var(--ink); }
svg .label { font:10.5px system-ui, sans-serif; fill:var(--muted); }
.node, .step { cursor:pointer; }
.node rect, .node path, .node polygon, .node ellipse, .step rect, .step path, .step polygon { fill:var(--panel); stroke:var(--line); stroke-width:1.4; }
.node.verdict *:is(rect,path,polygon,ellipse) , .step.verdict rect { stroke:var(--proved); }
.node.assumed *:is(rect,path,polygon) { stroke:var(--assumed); }
.node.failed *:is(rect,path,polygon) { stroke:var(--failed); }
.node.notrun *:is(rect,path,polygon) { stroke:var(--notrun); }
.node.library *:is(rect,path,polygon) { stroke:var(--library); }
.node.ambiguous *:is(rect,path,polygon), .step.opaque rect { stroke-dasharray:4 3; }
.node.current *:is(rect,path,polygon,ellipse) { stroke-width:3; }
.node.hl *:is(rect,path,polygon,ellipse), .step.hl :is(rect,path,polygon) { fill:var(--sel); stroke:var(--selline); stroke-width:2.6; }
.step.end rect { stroke:var(--end); }
.step.loopbox > rect { fill:none; stroke:var(--accent); stroke-dasharray:2 2; }
.edge { stroke:var(--muted); stroke-width:1.2; fill:none; }
.edge.back { stroke:var(--accent); }
.edge.err { stroke:var(--err); stroke-dasharray:3 2; }
.edge.amb { stroke-dasharray:4 3; }
.callmark, .step rect.callmark { fill:var(--accent); stroke:none; }
.spawn { stroke:var(--accent); stroke-dasharray:3 2; fill:none; }
#stepper { display:flex; gap:.3rem; align-items:center; font-size:.78rem; text-transform:none; letter-spacing:0; }
#fact { position:fixed; right:.8rem; bottom:.8rem; max-width:min(560px, 46vw); max-height:50vh; overflow:auto; background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:.5rem .7rem; font-size:.8rem; box-shadow:0 4px 18px rgba(0,0,0,.18); display:none; z-index:5; }
#fact.open { display:block; }
#drop { position:fixed; inset:0; background:rgba(47,93,138,.18); border:4px dashed var(--accent); display:none; align-items:center; justify-content:center; font-size:1.3rem; z-index:20; }
#drop.open { display:flex; }
.muted { color:var(--muted); }
button[aria-pressed="true"] { background:var(--sel); }
#modelbtn[hidden] { display:none; }
""" + iso.STYLE

# At a phone's width: one pane at a time, chosen by the buttons under the header, and no text under 14 px.
# The three panes lie over one another and keep their sizes, so what is drawn in a hidden one is right when it is shown.
# The drawings are scaled by 4/3 (`scaleUp` in the script): their smallest text is 10.5 of their own units.
PHONE_STYLE = r"""
#panes { display:none; }
@media (max-width: 700px) {
  body { display:flex; flex-direction:column; height:100vh; height:100dvh; }
  header { height:auto; flex-wrap:wrap; gap:.3rem .8rem; padding:.4rem .6rem; }
  header > div { min-width:0; }
  header h1 { white-space:normal; overflow-wrap:anywhere; }
  header p { font-size:14px; overflow-wrap:anywhere; }
  .tools { flex-wrap:wrap; }
  #twod, #rightcol, #colsplit { display:none; }
  button, label.button { font-size:14px; }
  #panes { display:flex; border-bottom:1px solid var(--line); background:var(--panel); }
  #panes button { flex:1; min-height:44px; border:none; border-bottom:3px solid transparent; border-radius:0; }
  #panes button[aria-pressed="true"] { background:none; border-bottom-color:var(--accent); font-weight:600; }
  main.iso, main.iso.nocol { flex:1; min-height:0; height:auto; grid-template-columns:minmax(0, 1fr); grid-template-rows:minmax(0, 1fr); }
  main > section { grid-area:1 / 1; min-width:0; visibility:hidden; border-right:none; }
  main.iso.nocol #right { display:grid; }
  main[data-pane="left"] > #left, main[data-pane="iso"] > #iso, main[data-pane="right"] > #right { visibility:visible; }
  #tabs button { min-height:36px; }
  #doc { padding:.4rem .7rem 2rem; overflow-wrap:anywhere; }
  code, pre, .chip, .deflink code { font-size:14px; }
  .src, table, caption, .pane h2, #stepper, #fact, #isotip, #legend, #isobar, #isobar button { font-size:14px; }
  #isobar select { font-size:16px; }
  #isobar .lvl { font-size:14px; }
  td details.more, li details.more { font-size:1em; }
  .chip { padding:2px 6px; }
  /* A row of a table is a block, each cell under its column's name. */
  #doc table, #doc tbody, #doc tr, #doc td, #doc caption { display:block; }
  #doc thead { display:none; }
  #doc tr { border:1px solid var(--line); margin-bottom:.4rem; }
  #doc td { border:none; }
  #doc td::before { content:attr(data-col); display:block; font-weight:600; color:var(--muted); }
  #fact { visibility:visible; left:.5rem; right:.5rem; bottom:.5rem; max-width:none; max-height:60vh; overflow-wrap:anywhere; }
  #legend { left:.4rem; right:.4rem; top:.4rem; max-width:none; max-height:94%; }
  #legend td:first-child { white-space:normal; }
  #isosvg .lb.flabel, #isosvg .lb.zl, #isosvg .glyphs text { font-size:10.5px; }
}
"""

STYLE += PHONE_STYLE

SCRIPT = r"""
'use strict';
let D = null, UNITS = {}, FACTS = {}, FUNS = {}, FEATURES = {}, CTL = {};
// Indexes from an id to what it names, so that a selection never scans the whole file.
let CRATES = {}, ITEMFN = {}, PROCS = {}, FEATS = {}, IOFNS = new Set(), ABOUT = {}, PROOFROW = {}, DOCEL = {}, MARKED = { ids: [], els: [] };
let state = { tab: 'topdown', part: null, fn: null, process: null, unit: null, step: null, walk: [], at: -1 };
const $ = (id) => document.getElementById(id);
// A phone's width shows one pane at a time and draws everything larger, so that no text is under 14 px.
const PHONE = window.matchMedia('(max-width: 700px)');
function scaleUp() { return PHONE.matches ? 4 / 3 : 1; }
function whole(size) { return PHONE.matches ? Math.ceil(size) : Math.floor(size); }
function showPane(id) { $('main').dataset.pane = id; for (const b of $('panes').children) b.setAttribute('aria-pressed', String(b.dataset.pane === id)); }
const NS = 'http://www.w3.org/2000/svg';

function el(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) { if (v !== null && v !== undefined) e.setAttribute(k, v); }
  for (const k of kids) { if (k !== null && k !== undefined) e.append(k); }
  return e;
}
function sv(tag, attrs, ...kids) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) { if (v !== null && v !== undefined) e.setAttribute(k, v); }
  for (const k of kids) { if (k !== null && k !== undefined) e.append(k); }
  return e;
}
// Inline text: `code` and **bold**, nothing else; all text is set as text, never as HTML.
// The name of a definition that a sentence words (`names`: name -> its fact) is a link to Definitions.
function inline(text, names) {
  const frag = document.createDocumentFragment();
  const re = /(\*\*[^*]+\*\*|``\s?.+?\s?``|`[^`]+`)/g;
  let last = 0, m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) frag.append(text.slice(last, m.index));
    const t = m[0];
    if (t.startsWith('**')) frag.append(el('strong', {}, inline(t.slice(2, -2), names)));
    else if (t.startsWith('``')) frag.append(el('code', {}, t.slice(2, -2).trim()));
    else if (names && names[t.slice(1, -1)]) frag.append(defLink(t.slice(1, -1), names[t.slice(1, -1)]));
    else frag.append(el('code', {}, t.slice(1, -1)));
    last = m.index + t.length;
  }
  if (last < text.length) frag.append(text.slice(last));
  return frag;
}
function namesOf(u) { if (!u.names) return null; const found = {}; for (const [name, id] of u.names) if (id) found[name] = id; return found; }
function defLink(name, id) {
  const b = el('button', { class: 'deflink', type: 'button', title: 'show the definition of ' + name }, el('code', {}, name));
  b.addEventListener('click', (ev) => { ev.stopPropagation(); showTab('definitions'); const at = document.getElementById('def-' + id); if (at) at.scrollIntoView({ block: 'start' }); });
  return b;
}
// The longer material of a sentence or row, folded under it.
function moreEl(u) {
  if (!u.more) return null;
  const d = el('details', { class: 'fold more' }, el('summary', {}, 'More')), names = namesOf(u);
  for (const t of u.more) d.append(el('p', {}, inline(t, names)));
  d.addEventListener('click', (ev) => ev.stopPropagation());
  return d;
}
function openFolds(node) { for (let d = node.closest('details'); d; d = d.parentElement && d.parentElement.closest('details')) d.open = true; }
function chips(ids) {
  const box = el('span', { class: 'chips' });
  for (const id of ids || []) {
    const b = el('button', { class: 'chip', type: 'button', title: 'fact ' + id }, id);
    b.addEventListener('click', (ev) => { ev.stopPropagation(); showFact(id); });
    box.append(b);
  }
  return box;
}
function short(t, n) { t = String(t || ''); return t.length > n ? t.slice(0, n - 1) + '…' : t; }

function load(data) {
  D = data; ISO.ready = false; state.model = null;
  UNITS = D.renderings.units; FACTS = {}; FUNS = {}; FEATURES = {}; CTL = D.signals.control || {};
  for (const f of D.signals.facts) FACTS[f.id] = f;
  for (const f of D.signals.functions) FUNS[f.id] = f;
  ITEMFN = {}; PROCS = {}; FEATS = {}; IOFNS = new Set(); ABOUT = {}; PROOFROW = {}; MARKED = { ids: [], els: [] };
  // The Proof tab has one row per function: what is proved about it, in plain words.
  for (const b of D.renderings.documents.proof || []) if (b.t === 'table') for (const r of b.rows) PROOFROW[UNITS[r].nodes[0]] = r;
  CRATES = {}; for (const p of D.insights.parts) if (p.kind === 'crate') CRATES[p.name] = p;
  for (const f of D.signals.functions) ITEMFN[f.item] = f.id;
  for (const f of D.insights.features) { FEATURES[f.id] = f; (FEATS[f.part] = FEATS[f.part] || []).push(f); }
  for (const p of D.insights.tree.processes) PROCS[p.id] = p;
  for (const f of D.signals.facts) if (f.kind === 'contract' && / io$/.test(f.clause_kind || '')) IOFNS.add(f.subject);
  for (const [id, u] of Object.entries(UNITS)) for (const k of new Set([...(u.steps || []), ...(u.nodes || [])])) (ABOUT[k] = ABOUT[k] || []).push(id);
  Object.assign(state, { unit: null, step: null, nodeSel: null });
  $('title').textContent = 'rad2v: ' + D.project.title;
  $('sub').textContent = D.format + (D.project.crates.length > 4 ? ' · ' + D.project.crates.length + ' crates' : ' · crates ' + D.project.crates.join(', ')) + ' · ' + D.signals.facts.length + ' facts · ' + Object.keys(UNITS).length + ' units';
  const procs = D.insights.tree.processes;
  // A workspace starts at its first program.
  const start = procs.find(p => p.kind === 'main') || procs[0];
  state.process = start ? start.id : null;
  const first = start ? start.entry : (D.signals.functions[0] || {}).id;
  setPart(first); drawAll();
  setupModel();
  showTab('topdown');
  isoLoad();
}

const TABS = [['topdown', 'Story'], ['parts', 'Parts'], ['proof', 'Proof'], ['look', 'Where to look'], ['howto', 'How to read'], ['definitions', 'Definitions']];
function buildTabs() {
  const tabs = $('tabs'); tabs.replaceChildren();
  for (const [key, label] of TABS) {
    const b = el('button', { type: 'button', role: 'tab', 'aria-selected': 'false', 'data-tab': key }, label);
    b.addEventListener('click', () => showTab(key));
    tabs.append(b);
  }
}
function showTab(key) {
  state.tab = key;
  for (const b of $('tabs').children) b.setAttribute('aria-selected', b.dataset.tab === key ? 'true' : 'false');
  renderDoc(key);
  markUnits();
}
function unitEl(id, tag) {
  const u = UNITS[id];
  const node = el(tag, { class: 'u', 'data-u': id, tabindex: '0' });
  (DOCEL[id] = DOCEL[id] || []).push(node);
  const worded = modelText(u);
  node.append(inline(worded ? worded.text : (u.text || ''), namesOf(u)));
  if (worded) node.append(el('span', { class: 'src model', title: 'worded by ' + worded.model + '; checked for citations, contradicting words and claims against the facts; not proved' }, 'model-worded · ' + worded.provider));
  if (worded && worded.unsure.length) node.append(el('span', { class: 'src unsure', title: worded.unsure.join('\n') }, worded.unsure.length + ' sentence(s) not established by the facts cited'));
  if (worded && worded.against.length) node.append(el('span', { class: 'src against', title: worded.against.join('\n') }, worded.against.length + ' sentence(s) that the claim check reads as contradicted (the check is on trial)'));
  if (u.source === 'author') node.append(el('span', { class: 'src', title: "the author's words: nothing checks them" }, "author's words"));
  node.append(chips(worded ? [...new Set([...(u.ids || []), ...worded.ids])] : u.ids));
  const more = moreEl(u); if (more) node.append(more);
  node.addEventListener('click', () => selectUnit(id, true));
  node.addEventListener('keydown', (ev) => { if (ev.key === 'Enter') selectUnit(id, true); });
  return node;
}
// A cell's text; with "Model wording" on, a model's words stand where the contract has no plain ones, labelled.
function cellParts(u, text) {
  const names = namesOf(u), section = state.model && D.model && D.model[state.model];
  for (const [feature, own] of (section && u.slots) || []) {
    const row = (section.features || {})[feature], i = text.indexOf(own);
    if (!row || row.verdict !== 'accepted' || i < 0) continue;
    return [inline(text.slice(0, i), names), inline(row.text, names), el('span', { class: 'src model', title: 'worded by ' + section.model + '; not proved' }, 'model-worded · ' + state.model), inline(text.slice(i + own.length), names)];
  }
  return [inline(text, names)];
}
function renderDoc(key) {
  const box = $('doc'); box.replaceChildren(); DOCEL = {}; MARKED = { ids: [], els: [] };
  const blocks = (D.renderings.documents[key] || []);
  box.classList.toggle('long', blocks.length > 600);
  let list = null, at = box;
  for (const b of blocks) {
    if (b.t !== 'li') list = null;
    if (b.t === 'fold') {
      const d = el('details', { class: 'fold group', 'data-node': b.node || null }, el('summary', {}, inline(b.text)));
      if (b.node) d.firstChild.addEventListener('click', () => selectNode(b.node, false));
      at.append(d); at = d;
    } else if (b.t === 'end') {
      at = at.parentElement;
    } else if (b.t === 'h') {
      const h = el('h' + Math.min(6, b.level + 0), { 'data-node': b.node || null, id: b.anchor || null }, inline(b.text));
      if (b.node) h.addEventListener('click', () => selectNode(b.node, true));
      at.append(h);
    } else if (b.t === 'li') {
      if (!list) { list = el('ul'); at.append(list); }
      list.append(unitEl(b.u, 'li'));
    } else if (b.t === 'p') {
      if (b.fold) { const d = el('details', { class: 'fold' }, el('summary', {}, inline(b.fold)), unitEl(b.u, 'p')); at.append(d); } else at.append(unitEl(b.u, 'p'));
    } else if (b.t === 'code') {
      const pre = el('pre', b.lang ? { class: 'prose' } : {}, b.text); at.append(pre); at.append(chips(b.ids));
    } else if (b.t === 'table') {
      const t = el('table');
      if (b.caption) t.append(el('caption', {}, b.caption));
      const head = el('tr'); for (const c of b.cols) head.append(el('th', {}, c));
      const withIds = !b.cols.includes('Basis');
      if (withIds) head.append(el('th', {}, 'Ids'));
      t.append(el('thead', {}, head));
      const body = el('tbody');
      for (const r of b.rows) {
        const u = UNITS[r];
        const tr = el('tr', { class: 'u', 'data-u': r, tabindex: '0' });
        (DOCEL[r] = DOCEL[r] || []).push(tr);
        const moreAt = u.more ? Math.min(1, u.cells.length - 1) : -1;
        u.cells.forEach((c, i) => {
          const td = el('td', { 'data-col': b.cols[i] });
          if (b.cols[i] === 'Basis') td.append(chips(u.ids)); else td.append(...cellParts(u, String(c)));
          if (i === moreAt) td.append(moreEl(u));
          tr.append(td);
        });
        if (withIds) { const td = el('td', { 'data-col': 'Ids' }); td.append(chips(u.ids)); tr.append(td); }
        tr.addEventListener('click', () => selectUnit(r, true));
        body.append(tr);
      }
      t.append(body); at.append(t);
    }
  }
}

// Selection and linking

function unitsAbout(stepKey, nodeKey) { return ABOUT[stepKey || nodeKey] || []; }
function selectUnit(id, fromText) {
  state.unit = id; state.step = null;
  const u = UNITS[id];
  const steps = u.steps || [];
  const fns = steps.map(s => s.split(':')[0]);
  const nodes = (u.nodes || []).filter(n => FUNS[n]);
  const fn = fns[0] || nodes[nodes.length > 1 && u.nodes[0] === 'SYS' ? 1 : 0] || null;
  if (fn && fn !== state.fn) setPart(fn);
  markUnits();
  drawAll();
  const w = state.walk.indexOf(id); if (w >= 0) state.at = w;
  updateStepper();
}
function selectStep(key) {
  state.step = key; state.unit = null;
  const about = unitsAbout(key, null);
  markUnits(about);
  drawAll();
  scrollToUnit(about);
}
function selectNode(node, scroll) {
  if (FUNS[node]) setPart(node);
  state.unit = null; state.step = null; state.nodeSel = node;
  const about = unitsAbout(null, node);
  markUnits(about);
  drawAll();
  if (scroll) scrollToUnit(about);
}
function setPart(fn) {
  state.part = fn; state.fn = FUNS[fn] ? fn : null; state.nodeSel = null;
  const procs = D.insights.tree.processes.filter(p => p.parts.includes(fn));
  if (procs.length && !procs.some(p => p.id === state.process)) state.process = procs[0].id;
  buildWalk();
}
function selectPart(fn) { setPart(fn); drawAll(); }
function scrollToUnit(ids) {
  for (const id of ids) {
    const node = (DOCEL[id] || [])[0];
    if (node) { openFolds(node); node.scrollIntoView({ block: 'nearest' }); return; }
  }
  // Not on this tab: switch to the first tab that has one.
  for (const [key] of TABS) {
    const blocks = D.renderings.documents[key] || [];
    const has = blocks.some(b => ids.includes(b.u) || (b.rows || []).some(r => ids.includes(r)));
    if (has && key !== state.tab) { showTab(key); markUnits(ids); return scrollToUnit(ids); }
  }
}
function markUnits(related) {
  // Only the sentences marked before and the ones to mark now are touched.
  related = related || (state.unit ? [state.unit] : []);
  for (const node of MARKED.els) node.classList.remove('sel', 'rel');
  MARKED = { ids: related, els: [] };
  for (const id of new Set(related)) for (const node of DOCEL[id] || []) { node.classList.add(id === state.unit ? 'sel' : 'rel'); MARKED.els.push(node); }
  const sel = state.unit && (DOCEL[state.unit] || [])[0];
  if (sel) { openFolds(sel); sel.scrollIntoView({ block: 'nearest' }); }
}
function highlighted() {
  const steps = new Set(), nodes = new Set();
  if (state.unit) {
    const u = UNITS[state.unit];
    for (const s of u.steps || []) steps.add(s);
    for (const n of u.nodes || []) nodes.add(n);
    for (const s of u.steps || []) nodes.add(s.split(':')[0]);
  }
  if (state.step) { steps.add(state.step); nodes.add(state.step.split(':')[0]); }
  if (state.nodeSel) nodes.add(state.nodeSel);
  return { steps, nodes };
}

// The walk: the selected process's story, unit by unit

function buildWalk() {
  const blocks = D.renderings.documents.topdown || [];
  const proc = D.insights.tree.processes.find(p => p.id === state.process);
  const walk = [];
  let inside = !proc;
  for (const b of blocks) {
    if (b.t === 'h' && b.node && b.node.startsWith('process:')) inside = proc && b.node === 'process:' + proc.id;
    else if (inside && b.u) walk.push(b.u);
  }
  state.walk = walk; state.at = -1;
  updateStepper();
}
function walkTo(delta) {
  if (!state.walk.length) return;
  state.at = Math.max(0, Math.min(state.walk.length - 1, state.at + delta));
  if (state.tab !== 'topdown') showTab('topdown');
  selectUnit(state.walk[state.at], true);
}
function updateStepper() {
  const proc = D && D.insights.tree.processes.find(p => p.id === state.process);
  $('where').textContent = proc ? ('process ' + FUNS[proc.entry].name + ' · ' + (state.at + 1) + '/' + state.walk.length) : 'no process';
}

// The top-down diagram

function statusClass(fn) {
  const f = FUNS[fn]; if (!f) return '';
  const s = f.status || 'not-run';
  return s === 'verdict' ? 'verdict' : s === 'assumed' ? 'assumed' : (s === 'not-run' || s === 'trial-passed') ? 'notrun' : 'failed';
}
function nodeShape(kind, w, h) {
  if (kind === 'system') return sv('rect', { x: 0, y: 0, width: w, height: h, rx: 14 });
  if (kind === 'process') return sv('polygon', { points: `10,0 ${w - 10},0 ${w},${h / 2} ${w - 10},${h} 10,${h} 0,${h / 2}` });
  if (kind === 'library') return sv('polygon', { points: `0,${h} ${w / 2 - 0},0 ${w},${h}`.replace(/(\d+),0 /, (m) => m) });
  return sv('rect', { x: 0, y: 0, width: w, height: h, rx: 3 });
}
function drawNode(svg, n, hl) {
  const g = sv('g', { class: 'node ' + (n.cls || '') + (hl.nodes.has(n.key) ? ' hl' : '') + (n.key === state.part ? ' current' : ''),
                      transform: `translate(${n.x},${n.y})`, 'data-node': n.key, tabindex: '0' });
  let shape;
  if (n.kind === 'library') shape = sv('path', { d: `M0,${n.h} L10,0 L${n.w - 10},0 L${n.w},${n.h} Z` });
  else shape = nodeShape(n.kind, n.w, n.h);
  g.append(shape);
  g.append(sv('text', { x: n.w / 2, y: n.h / 2 + 4, 'text-anchor': 'middle' }, short(n.label, Math.floor(n.w / 7))));
  g.append(sv('title', {}, n.title || n.label));
  g.addEventListener('click', () => { if (n.key && (FUNS[n.key] || n.key === 'SYS' || n.key.startsWith('process:'))) selectNode(n.key, true); });
  svg.append(g);
}
function drawDiagram() {
  const box = $('diagram'); box.replaceChildren();
  if (!D) return;
  const hl = highlighted();
  const fn = state.part;
  const proc = D.insights.tree.processes.find(p => p.id === state.process);
  const nodes = [], edges = [];
  const W = 132, H = 28, GX = 26, GY = 34;
  nodes.push({ key: 'SYS', kind: 'system', label: D.project.title, title: 'the system', tier: 0 });
  if (proc) nodes.push({ key: 'process:' + proc.id, kind: 'process', label: 'process ' + FUNS[proc.entry].name, tier: 1 });
  // The call path from the entry point to the part (breadth-first over the process's edges).
  let path = [];
  if (proc && FUNS[fn] && proc.parts.includes(fn)) {
    const prev = {}; const queue = [proc.entry]; prev[proc.entry] = null;
    while (queue.length) { const a = queue.shift(); if (a === fn) break;
      for (const e of proc.edges) if (e.from === a && !(e.to in prev)) { prev[e.to] = a; queue.push(e.to); } }
    for (let a = fn; a; a = prev[a]) path.unshift(a);
  } else if (FUNS[fn]) path = [fn];
  path.forEach((p, i) => nodes.push({ key: p, kind: 'function', label: FUNS[p].name, tier: 2, col: i, cls: statusClass(p), title: FUNS[p].name + ' · ' + (FUNS[p].status || '') + ' · ' + FUNS[p].behavior }));
  // What it is made of and calls.
  const below = [];
  if (FUNS[fn]) {
    for (const m of FUNS[fn].made_of || []) below.push({ key: m, kind: 'function', label: FUNS[m].name, cls: statusClass(m), title: FUNS[m].name });
    const ctl = CTL[fn];
    const seen = new Set();
    if (ctl) for (const c of ctl.calls) {
      const fid = ctl.facts[c.id]; if (!fid) continue;
      const fact = FACTS[fid]; if (!fact || (fact.target && ITEMFN[fact.target])) continue;
      const amb = fact.text.includes('(ambiguous');
      const lib = fact.text.includes("the library's");
      if (!amb && !lib) continue;
      const key = 'leaf:' + c.callee; if (seen.has(key)) continue; seen.add(key);
      below.push({ key, kind: lib ? 'library' : 'function', label: c.callee, cls: amb ? 'ambiguous' : 'library', title: fact.text, fact: fid });
    }
  }
  below.slice(0, 12).forEach((b, i) => { b.tier = 3; b.col = i; nodes.push(b); });
  // Layout: tiers top to bottom, columns left to right.
  const flat = $('main').classList.contains('two-d');
  if (!flat) return fitDiagram(box, nodes, path, proc, fn, hl);
  const perTier = {};
  for (const n of nodes) { perTier[n.tier] = (perTier[n.tier] || 0) + 1; }
  const widest = Math.max(...Object.values(perTier));
  const width = Math.max(420, widest * (W + GX) + GX);
  const counters = {};
  for (const n of nodes) {
    const k = counters[n.tier] = (counters[n.tier] || 0) + 1;
    const count = perTier[n.tier];
    n.w = n.kind === 'system' ? Math.min(260, width - 40) : W; n.h = H;
    const span = count * (W + GX) - GX;
    n.x = n.kind === 'system' ? (width - n.w) / 2 : (width - span) / 2 + (k - 1) * (W + GX);
    n.y = 12 + n.tier * (H + GY);
  }
  const at = (key) => nodes.find(n => n.key === key);
  const svg = sv('svg', { width, height: 12 + 4 * (H + GY), viewBox: `0 0 ${width} ${12 + 4 * (H + GY)}`, role: 'img', 'aria-label': 'top-down diagram' });
  const defs = sv('defs'); defs.append(sv('marker', { id: 'arr', viewBox: '0 0 8 8', refX: 7, refY: 4, markerWidth: 7, markerHeight: 7, orient: 'auto' }, sv('path', { d: 'M0,0 L8,4 L0,8 z', fill: 'currentColor', class: 'callmark' })));
  svg.append(defs);
  const link = (a, b, cls) => { if (!a || !b) return; svg.append(sv('path', { class: 'edge ' + (cls || ''), d: `M${a.x + a.w / 2},${a.y + a.h} C${a.x + a.w / 2},${a.y + a.h + 16} ${b.x + b.w / 2},${b.y - 16} ${b.x + b.w / 2},${b.y}`, 'marker-end': 'url(#arr)' })); };
  if (proc) link(at('SYS'), at('process:' + proc.id));
  if (path.length) link(at(proc ? 'process:' + proc.id : 'SYS'), at(path[0]));
  for (let i = 1; i < path.length; i++) { const a = at(path[i - 1]), b = at(path[i]);
    svg.append(sv('path', { class: 'edge', d: `M${a.x + a.w},${a.y + a.h / 2} L${b.x},${b.y + b.h / 2}`, 'marker-end': 'url(#arr)' })); }
  const cur = at(fn);
  for (const b of nodes.filter(n => n.tier === 3)) link(cur, b, b.cls === 'ambiguous' ? 'amb' : '');
  for (const n of nodes) drawNode(svg, n, hl);
  box.append(svg);
  $('diagram-title').textContent = 'Top-down: ' + (FUNS[fn] ? FUNS[fn].name : D.project.title);
}

// Beside the isometric map: long rows are folded, and the drawing is scaled down to its pane.
const DIAGRAM_MIN = 0.45;
function fitDiagram(box, nodes, path, proc, fn, hl) {
  const W = 132, H = 28, GX = 26, GY = 34, RY = 16, up = scaleUp(), paneW = Math.max(120, box.clientWidth) / up, paneH = Math.max(80, box.clientHeight) / up;
  const tiers = [0, 1, 2, 3].map(t => nodes.filter(n => n.tier === t)), most = Math.max(...tiers.map(t => t.length));
  const sizeFor = (cols) => { let h = 12; for (const t of tiers) if (t.length) { const rows = Math.ceil(t.length / cols); h += rows * H + (rows - 1) * RY + GY; } const w = Math.max(280, Math.min(cols, most) * (W + GX) + GX); return { cols, w, h: h - GY + 12 }; };
  let best = null;
  for (let c = 1; c <= most; c++) { const s = sizeFor(c); s.scale = Math.min(1, paneW / s.w, paneH / s.h); if (!best || s.scale > best.scale - 1e-9) best = s; }
  // On a phone the text keeps its size: as many columns as fit, and the pane scrolls down.
  if (up > 1) { best = sizeFor(1); for (let c = 2; c <= most; c++) if (sizeFor(c).w <= paneW) best = sizeFor(c); best.scale = up; }
  const scale = Math.max(DIAGRAM_MIN, best.scale), cols = best.cols, width = best.w;
  let y = 12;
  for (const t of tiers) { if (!t.length) continue;
    t.forEach((n, i) => { const row = Math.floor(i / cols), k = i % cols, count = Math.min(cols, t.length - row * cols); n.w = n.kind === 'system' ? Math.min(260, width - 20) : W; n.h = H; n.row = row;
      n.x = n.kind === 'system' ? (width - n.w) / 2 : (width - ((t.length > cols && n.tier === 3 ? cols : count) * (W + GX) - GX)) / 2 + k * (W + GX); n.y = y + row * (H + RY); });
    y += (t[t.length - 1].row + 1) * (H + RY) - RY + GY; }
  const svg = sv('svg', { width: whole(width * scale), height: whole(best.h * scale), viewBox: `0 0 ${width} ${best.h}`, role: 'img', 'aria-label': 'top-down diagram', style: 'margin:0 auto' });
  svg.append(sv('defs', {}, sv('marker', { id: 'arr', viewBox: '0 0 8 8', refX: 7, refY: 4, markerWidth: 7, markerHeight: 7, orient: 'auto' }, sv('path', { d: 'M0,0 L8,4 L0,8 z', fill: 'currentColor', class: 'callmark' }))));
  const at = {}; for (const n of nodes) at[n.key] = n;
  const down = (a, b, cls) => { if (a && b) svg.append(sv('path', { class: 'edge ' + (cls || ''), d: `M${a.x + a.w / 2},${a.y + a.h} C${a.x + a.w / 2},${a.y + a.h + 16} ${b.x + b.w / 2},${b.y - 16} ${b.x + b.w / 2},${b.y}`, 'marker-end': 'url(#arr)' })); };
  if (proc) down(at.SYS, at['process:' + proc.id]);
  if (path.length) down(at[proc ? 'process:' + proc.id : 'SYS'], at[path[0]]);
  for (let i = 1; i < path.length; i++) { const a = at[path[i - 1]], b = at[path[i]];
    if (a.row === b.row) svg.append(sv('path', { class: 'edge', d: `M${a.x + a.w},${a.y + a.h / 2} L${b.x},${b.y + b.h / 2}`, 'marker-end': 'url(#arr)' })); else down(a, b); }
  // Folded rows: every edge runs down the gutter beside its column, so none passes behind another node and reads as that node's call.
  const folded = tiers[3].length > cols, a = at[fn];
  for (const b of tiers[3]) { const cls = b.cls === 'ambiguous' ? 'amb' : ''; if (!folded || !a) { down(a, b, cls); continue; }
    svg.append(sv('path', { class: 'edge ' + cls, 'data-to': b.key, d: `M${a.x + a.w / 2},${a.y + a.h}V${a.y + a.h + 14}H${b.x - GX / 2}V${b.y + b.h / 2}H${b.x}`, 'marker-end': 'url(#arr)' })); }
  for (const n of nodes) drawNode(svg, n, hl);
  box.append(svg);
  $('diagram-title').textContent = 'Top-down: ' + (FUNS[fn] ? FUNS[fn].name : D.project.title);
}

// The process map

const BW = 250, GAP = 18, PAD = 14;
function stepOf(fn, id) { return CTL[fn].steps.find(s => s.id === id); }
function kids(fn, s) { return (s.children || []).map(id => stepOf(fn, id)); }
function boxHeight(fn, s) { return 26 + 13 * Math.min(3, callsOf(fn, s).length); }
function callsOf(fn, s) { const ctl = CTL[fn]; return (s.calls || []).map(id => ctl.calls.find(c => c.id === id)).filter(c => c && ctl.facts[c.id]); }
function measureSeq(fn, list) {
  let w = 0, h = 0;
  for (const s of list) { const m = measure(fn, s); w = Math.max(w, m.w); h += m.h + GAP; }
  return { w: Math.max(w, 60), h: Math.max(0, h - GAP) };
}
function measure(fn, s) {
  if (s._m) return s._m;
  let m;
  if (s.kind === 'if' || s.kind === 'match') {
    const branches = kids(fn, s);
    let w = 0, h = 0;
    for (const b of branches) { const inner = measureSeq(fn, kids(fn, b)); b._m = { w: Math.max(inner.w, 110), h: inner.h + 18 }; w += b._m.w + GAP; h = Math.max(h, b._m.h); }
    if (s.kind === 'if' && branches.length < 2) { w += 110 + GAP; }
    m = { w: Math.max(BW, w - GAP), h: 34 + GAP + h + GAP };
  } else if (s.kind === 'let' && (s.children || []).length) {
    // let-else: the let's box, then a test of the pattern whose `else` block is the "no" branch.
    let w = 110 + GAP, h = 0;
    for (const b of kids(fn, s)) { const inner = measureSeq(fn, kids(fn, b)); b._m = { w: Math.max(inner.w, 110), h: inner.h + 18 }; w += b._m.w + GAP; h = Math.max(h, b._m.h); }
    m = { w: Math.max(BW, w - GAP), h: boxHeight(fn, s) + GAP + 34 + GAP + h + GAP };
  } else if (s.kind === 'loop') {
    const inner = measureSeq(fn, kids(fn, s));
    m = { w: Math.max(BW, inner.w) + 2 * PAD + 18, h: 30 + inner.h + PAD + 18 };
  } else if (s.kind === 'block' || s.kind === 'then' || s.kind === 'else' || s.kind === 'arm') {
    const inner = measureSeq(fn, kids(fn, s)); m = { w: inner.w, h: inner.h };
  } else {
    m = { w: BW, h: boxHeight(fn, s) };
  }
  s._m = m; return m;
}
function endsAt(fn, sid) { return (CTL[fn].ends || []).filter(e => e.step === sid); }
function drawSeq(svg, fn, list, x, y, width, hl) {
  let cy = y, prev = null;
  for (const s of list) {
    const m = measure(fn, s);
    const sx = x + (width - m.w) / 2;
    if (prev) svg.append(sv('path', { class: 'edge', d: `M${x + width / 2},${prev} L${x + width / 2},${cy}`, 'marker-end': 'url(#arr2)' }));
    drawStep(svg, fn, s, sx, cy, m.w, hl);
    prev = cy + m.h; cy += m.h + GAP;
  }
  return cy - GAP;
}
function stepGroup(fn, s, extra, hl) {
  const key = fn + ':' + s.id;
  const g = sv('g', { class: 'step ' + extra + (hl.steps.has(key) ? ' hl' : ''), 'data-step': key, tabindex: '0' });
  g.addEventListener('click', (ev) => { ev.stopPropagation(); selectStep(key); });
  g.append(sv('title', {}, hoverText(fn, s)));
  return g;
}
function hoverText(fn, s) {
  const ctl = CTL[fn];
  const lines = ['line ' + s.line + ': ' + s.text];
  for (const b of ctl.bindings || []) {
    if (b.step === s.id) {
      const f = ctl.facts[b.id] && FACTS[ctl.facts[b.id]];
      lines.push(f ? f.text : (b.name + ' ← ' + JSON.stringify(b.from)));
    }
  }
  for (const v of ctl.values || []) if (v.step === s.id && ctl.facts[v.id]) lines.push(FACTS[ctl.facts[v.id]].text);
  for (const c of callsOf(fn, s)) lines.push('calls ' + c.text + (c.checked ? ' · ' + c.checked : ''));
  for (const e of endsAt(fn, s.id)) if (ctl.facts[e.id]) lines.push(FACTS[ctl.facts[e.id]].text);
  return lines.join('\n');
}
function drawStep(svg, fn, s, x, y, w, hl) {
  const m = measure(fn, s);
  if (s.kind === 'if' || s.kind === 'match') {
    const g = stepGroup(fn, s, '', hl);
    const label = s.kind === 'if' ? 'if ' + s.cond : 'match ' + s.scrutinee;
    const dw = Math.min(w, BW);
    g.append(sv('polygon', { points: `${x + w / 2 - dw / 2},${y + 15} ${x + w / 2},${y} ${x + w / 2 + dw / 2},${y + 15} ${x + w / 2},${y + 30}` }));
    g.append(sv('text', { x: x + w / 2, y: y + 19, 'text-anchor': 'middle' }, short(label, 34)));
    svg.append(g);
    const branches = kids(fn, s);
    let bx = x + (w - (branches.reduce((a, b) => a + b._m.w + GAP, 0) - GAP + (s.kind === 'if' && branches.length < 2 ? 110 + GAP : 0))) / 2;
    const top = y + 34 + GAP;
    const bottoms = [];
    for (const b of branches) {
      const label2 = s.kind === 'if' ? (b.kind === 'then' ? 'true' : 'false') : b.pattern + (b.guard_text ? ' if ' + b.guard_text : '');
      svg.append(sv('path', { class: 'edge', d: `M${x + w / 2},${y + 30} L${bx + b._m.w / 2},${top}`, 'marker-end': 'url(#arr2)' }));
      const lg = stepGroup(fn, b, '', hl);
      lg.append(sv('text', { x: bx + b._m.w / 2, y: top + 9, 'text-anchor': 'middle', class: 'label' }, short(label2, 30)));
      svg.append(lg);
      const end = drawSeq(svg, fn, kids(fn, b), bx, top + 16, b._m.w, hl);
      const inner = kids(fn, b); const last = inner[inner.length - 1];
      if (!last || !['return', 'end', 'break', 'continue'].includes(last.kind)) bottoms.push([bx + b._m.w / 2, Math.max(end, top + 14)]);
      bx += b._m.w + GAP;
    }
    if (s.kind === 'if' && branches.length < 2) {
      svg.append(sv('path', { class: 'edge', d: `M${x + w / 2},${y + 30} L${bx + 55},${top}` }));
      svg.append(sv('text', { x: bx + 55, y: top + 9, 'text-anchor': 'middle', class: 'label' }, 'false: go on'));
      bottoms.push([bx + 55, top + 14]);
    }
    const merge = y + m.h - 2;
    for (const [mx, my] of bottoms) svg.append(sv('path', { class: 'edge', d: `M${mx},${my} L${mx},${merge} L${x + w / 2},${merge}` }));
    return;
  }
  if (s.kind === 'let' && (s.children || []).length) {
    const bh = boxHeight(fn, s);
    drawBox(svg, fn, s, x + (w - BW) / 2, y, BW, bh, hl);
    const dy = y + bh + GAP;
    svg.append(sv('path', { class: 'edge', d: `M${x + w / 2},${y + bh} L${x + w / 2},${dy}`, 'marker-end': 'url(#arr2)' }));
    const g = stepGroup(fn, s, '', hl);
    const dw = Math.min(w, BW);
    g.append(sv('polygon', { points: `${x + w / 2 - dw / 2},${dy + 15} ${x + w / 2},${dy} ${x + w / 2 + dw / 2},${dy + 15} ${x + w / 2},${dy + 30}` }));
    g.append(sv('text', { x: x + w / 2, y: dy + 19, 'text-anchor': 'middle' }, short('matches ' + (s.pattern || '') + '?', 34)));
    svg.append(g);
    const top = dy + 34 + GAP;
    let bx = x;
    const bottoms = [];
    for (const b of kids(fn, s)) {
      svg.append(sv('path', { class: 'edge', d: `M${x + w / 2},${dy + 30} L${bx + b._m.w / 2},${top}`, 'marker-end': 'url(#arr2)' }));
      const lg = stepGroup(fn, b, '', hl);
      lg.append(sv('text', { x: bx + b._m.w / 2, y: top + 9, 'text-anchor': 'middle', class: 'label' }, 'no: else'));
      svg.append(lg);
      const end = drawSeq(svg, fn, kids(fn, b), bx, top + 16, b._m.w, hl);
      const inner = kids(fn, b); const last = inner[inner.length - 1];
      if (!last || !['return', 'end', 'break', 'continue'].includes(last.kind)) bottoms.push([bx + b._m.w / 2, Math.max(end, top + 14)]);
      bx += b._m.w + GAP;
    }
    svg.append(sv('path', { class: 'edge', d: `M${x + w / 2},${dy + 30} L${bx + 55},${top}` }));
    svg.append(sv('text', { x: bx + 55, y: top + 9, 'text-anchor': 'middle', class: 'label' }, 'yes: go on'));
    bottoms.push([bx + 55, top + 14]);
    const merge = y + m.h - 2;
    for (const [mx, my] of bottoms) svg.append(sv('path', { class: 'edge', d: `M${mx},${my} L${mx},${merge} L${x + w / 2},${merge}` }));
    return;
  }
  if (s.kind === 'loop') {
    const g = stepGroup(fn, s, 'loopbox', hl);
    g.append(sv('rect', { x: x + 18, y, width: w - 18, height: m.h - 4, rx: 10 }));
    g.append(sv('text', { x: x + 28, y: y + 17 }, short(s.head || 'loop', 40)));
    const loop = (CTL[fn].loops || []).find(l => l.step === s.id);
    const exits = loop ? loop.exits.map(e => e.kind === 'condition' ? 'exit when ' + e.text.replace(/`/g, '') : e.kind === 'try' ? '?' : e.kind).join(' · ') : '';
    g.append(sv('text', { x: x + 28, y: y + m.h - 10, class: 'label' }, short(exits || 'no exit', 60)));
    svg.append(g);
    // The back edge, on the left side.
    svg.append(sv('path', { class: 'edge back', d: `M${x + 18},${y + m.h - 18} L${x + 6},${y + m.h - 18} L${x + 6},${y + 10} L${x + 18},${y + 10}`, 'marker-end': 'url(#arr2)' }));
    drawSeq(svg, fn, kids(fn, s), x + 18 + PAD, y + 28, w - 18 - 2 * PAD, hl);
    return;
  }
  if (s.kind === 'block' || s.kind === 'then' || s.kind === 'else' || s.kind === 'arm') {
    drawSeq(svg, fn, kids(fn, s), x, y, w, hl);
    return;
  }
  drawBox(svg, fn, s, x, y, w, m.h, hl);
}
function drawBox(svg, fn, s, x, y, w, h, hl) {
  const isEnd = s.kind === 'end' || s.kind === 'return';
  const g = stepGroup(fn, s, (isEnd ? 'end ' : '') + (s.kind === 'opaque' ? 'opaque' : ''), hl);
  g.append(sv('rect', { x, y, width: w, height: h, rx: isEnd ? h / 2 : 4 }));
  const head = s.kind === 'end' ? 'ends with ' + (s.value || s.text) : s.kind === 'opaque' ? 'opaque: ' + s.text : s.text;
  g.append(sv('text', { x: x + 8, y: y + 16 }, short(head, 36)));
  let ly = y + 16;
  for (const c of callsOf(fn, s).slice(0, 3)) {
    ly += 13;
    const spawned = c.spawned;
    g.append(sv(spawned ? 'circle' : 'rect', spawned ? { cx: x + 12, cy: ly - 4, r: 3.5, class: 'spawn' } : { x: x + 9, y: ly - 7, width: 6, height: 6, class: 'callmark' }));
    g.append(sv('text', { x: x + 20, y: ly, class: 'label' }, short('calls ' + c.callee + (c.awaited ? ' (.await)' : '') + (spawned ? ' (not waited for)' : ''), 40)));
  }
  svg.append(g);
  const errs = endsAt(fn, s.id).filter(e => e.kind === 'try' || e.kind === 'panic');
  errs.forEach((e, i) => {
    const ey = y + 10 + i * 12;
    svg.append(sv('path', { class: 'edge err', d: `M${x + w},${ey} L${x + w + 22},${ey}`, 'marker-end': 'url(#arr2)' }));
    svg.append(sv('text', { x: x + w + 25, y: ey + 4, class: 'label' }, e.kind === 'try' ? '? → Err' : 'panic'));
  });
}
function drawMap() {
  const box = $('map'); box.replaceChildren();
  const fn = state.fn;
  if (!fn || !CTL[fn]) { box.append(el('p', { class: 'muted', style: 'padding:.6rem' }, fn ? 'This function has no body that rad2v read.' : 'Select a function.')); $('map-title').textContent = 'Process map'; return; }
  const hl = highlighted();
  for (const s of CTL[fn].steps) delete s._m;
  const roots = CTL[fn].steps.filter(s => !s.parent);
  const size = measureSeq(fn, roots);
  // Room at the right for the labels of `?` and panic exits; beside the isometric map, only when there are any.
  const flat = $('main').classList.contains('two-d'), exits = (CTL[fn].ends || []).some(e => e.kind === 'try' || e.kind === 'panic');
  const width = size.w + (flat || exits ? 120 : 20), height = size.h + 70;
  // Beside the isometric map it is scaled to its pane's width, down to 42%; past that, drag to pan. On a phone its text keeps its size.
  const fit = scaleUp() > 1 ? scaleUp() : flat ? 1 : Math.max(0.42, Math.min(1, box.clientWidth / width));
  const svg = sv('svg', { width: whole(width * fit), height: whole(height * fit), viewBox: `0 0 ${width} ${height}`, role: 'img', 'aria-label': 'process map of ' + FUNS[fn].name });
  const defs = sv('defs'); defs.append(sv('marker', { id: 'arr2', viewBox: '0 0 8 8', refX: 7, refY: 4, markerWidth: 6, markerHeight: 6, orient: 'auto' }, sv('path', { d: 'M0,0 L8,4 L0,8 z', class: 'callmark' })));
  svg.append(defs);
  svg.append(sv('rect', { x: 10 + size.w / 2 - 40, y: 6, width: 80, height: 18, rx: 9, fill: 'none', stroke: 'currentColor', class: 'edge' }));
  svg.append(sv('text', { x: 10 + size.w / 2, y: 19, 'text-anchor': 'middle', class: 'label' }, 'start'));
  svg.append(sv('path', { class: 'edge', d: `M${10 + size.w / 2},24 L${10 + size.w / 2},36`, 'marker-end': 'url(#arr2)' }));
  drawSeq(svg, fn, roots, 10, 40, size.w, hl);
  box.append(svg);
  $('map-title').textContent = 'Process map: ' + FUNS[fn].name + (CTL[fn].opaque && CTL[fn].opaque.length ? ' (' + CTL[fn].opaque.length + ' opaque)' : '');
  const first = box.querySelector('.step.hl');
  if (first) first.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  else if (PHONE.matches) box.scrollLeft = (10 + size.w / 2) * fit - box.clientWidth / 2;  // Its start is in view.
}
function drawAll() { drawDiagram(); drawMap(); if (ISO.ready) { const key = isoKeyOf(state.nodeSel) || state.part; isoSelect(); if (key !== ISO.lastSel) { ISO.lastSel = key; ensureVisible(key); } } }

// Facts

function showFact(id) {
  const f = FACTS[id]; const box = $('fact'); box.replaceChildren();
  if (!f) { box.append('No fact ' + id); box.classList.add('open'); return; }
  const close = el('button', { type: 'button', style: 'float:right' }, 'Close');
  close.addEventListener('click', () => box.classList.remove('open'));
  box.append(close, el('strong', {}, id + ' · ' + f.kind + ' · ' + f.template));
  box.append(el('p', {}, inline(f.text)));
  if (f.original) box.append(el('pre', {}, f.original));
  if (f.at) { const file = D.files[f.at[0]]; box.append(el('p', { class: 'muted' }, 'Source: ' + file.path + (f.at[1] ? ':' + f.at[1] : '') + (file.sha256 ? ' · sha256 ' + file.sha256.slice(0, 12) : ''))); }
  if (f.evidence) box.append(el('p', { class: 'muted' }, inline(f.evidence)));
  if (f.rule) box.append(el('p', { class: 'muted' }, 'Rule: ' + f.rule));
  if (f.steps) { const b = el('button', { type: 'button' }, 'Show in the map'); b.addEventListener('click', () => { const fn = f.steps[0].split(':')[0]; selectPart(fn, false); selectStep(f.steps[0]); }); box.append(b); }
  box.classList.add('open');
}

// Theme, file opening, keys

// Layout: the isometric map as the main view, or P3's two panes ("2D only").
function setLayout(mode) {
  const m = $('main'); m.classList.toggle('two-d', mode === '2d'); m.classList.toggle('iso', mode !== '2d');
  if (mode === '2d') m.classList.remove('nocol');
  $('twod').setAttribute('aria-pressed', String(mode === '2d'));
  $('rightcol').hidden = mode === '2d';
  $('rightcol').setAttribute('aria-pressed', String(!m.classList.contains('nocol')));
  if (D) drawAll();
}
// Model wording: off by default; shown labelled, per provider, only when the file has a model section.
function setupModel() {
  const providers = Object.keys(D.model || {}).sort();
  $('modelbtn').hidden = !providers.length;
  state.model = null; $('modelbtn').textContent = 'Model wording: off'; $('modelbtn').setAttribute('aria-pressed', 'false');
}
function cycleModel() {
  const providers = Object.keys(D.model || {}).sort();
  const i = state.model ? providers.indexOf(state.model) + 1 : 0;
  state.model = i < providers.length ? providers[i] : null;
  $('modelbtn').textContent = 'Model wording: ' + (state.model || 'off');
  $('modelbtn').setAttribute('aria-pressed', String(!!state.model));
  renderDoc(state.tab); markUnits();
}
function modelText(u) {
  if (!state.model || !u.label || !D.model || !D.model[state.model]) return null;
  const section = D.model[state.model], row = (section.features || {})[u.label];
  if (!row || row.verdict !== 'accepted' || u.text === undefined) return null;
  const feature = FEATURES[u.label]; const own = feature ? feature.text.replace(/\.$/, '') : '';
  const text = own && u.text.includes(own) ? u.text.replace(own, row.text.replace(/\.$/, '')) : u.text + ' Model-worded: ' + row.text;
  const checked = (verdict) => (D.prose_checks || []).filter(c => c.provider === state.model && c.feature === u.label && c.verdict === verdict).map(c => c.sentence);
  return { text, unsure: checked('not-established'), against: checked('contradicted'), ids: row.ids || [], provider: state.model, model: section.model };
}
function setTheme(dark) {
  document.documentElement.classList.toggle('dark', dark);
  $('theme').textContent = dark ? 'Light theme' : 'Dark theme';
}
// The right column: drag its edge (or focus it and use the arrow keys) to size it; drag a drawing to pan it.
// The width lives in this variable only, so it lasts as long as the page is open.
let columnWidth = null;
function setColumn(w) { columnWidth = Math.round(Math.max(240, Math.min(window.innerWidth * 0.55, w))); $('main').style.setProperty('--rcw', columnWidth + 'px'); }
function columnSetup() {
  const bar = $('colsplit'); let from = null;
  bar.addEventListener('pointerdown', (ev) => { bar.setPointerCapture(ev.pointerId); from = { x: ev.clientX, w: $('right').getBoundingClientRect().width }; bar.classList.add('dragging'); ev.preventDefault(); });
  bar.addEventListener('pointermove', (ev) => { if (from) setColumn(from.w + from.x - ev.clientX); });
  const stop = () => { from = null; bar.classList.remove('dragging'); };
  bar.addEventListener('pointerup', stop); bar.addEventListener('pointercancel', stop);
  bar.addEventListener('keydown', (ev) => { const d = { ArrowLeft: 24, ArrowRight: -24 }[ev.key]; if (d) { setColumn($('right').getBoundingClientRect().width + d); ev.preventDefault(); ev.stopPropagation(); } });
  let seen = ''; new ResizeObserver(() => { const now = $('diagram').clientWidth + 'x' + $('diagram').clientHeight + 'x' + $('map').clientWidth; if (D && now !== seen && !$('main').classList.contains('two-d')) { seen = now; drawDiagram(); drawMap(); } }).observe($('diagram'));
  for (const id of ['diagram', 'map']) { const box = $(id); let at = null;
    box.addEventListener('pointerdown', (ev) => { if (ev.button === 0 && ev.pointerType !== 'touch' && !$('main').classList.contains('two-d')) at = { x: ev.clientX, y: ev.clientY, l: box.scrollLeft, t: box.scrollTop }; });
    window.addEventListener('pointermove', (ev) => { if (!at) return; const dx = ev.clientX - at.x, dy = ev.clientY - at.y; if (Math.abs(dx) + Math.abs(dy) > 4) { at.moved = true; box.classList.add('dragging'); } if (at.moved) { box.scrollLeft = at.l - dx; box.scrollTop = at.t - dy; } });
    window.addEventListener('pointerup', () => { if (at && at.moved) { const stopClick = (ev) => { ev.stopPropagation(); }; box.addEventListener('click', stopClick, { capture: true, once: true }); setTimeout(() => box.removeEventListener('click', stopClick, { capture: true }), 0); } at = null; box.classList.remove('dragging'); }); }
}
async function gunzip(bytes) {
  if (typeof DecompressionStream === 'undefined') throw new Error('this browser cannot read gzip (it has no DecompressionStream); use a current browser');
  return new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
}
async function readFile(file) {
  let bytes = new Uint8Array(await file.arrayBuffer());
  if (bytes[0] === 0x1f && bytes[1] === 0x8b) bytes = await gunzip(bytes);
  const data = JSON.parse(new TextDecoder().decode(bytes));
  if (!String(data.format || '').startsWith('rad2v/')) throw new Error('not a rad2v viz file');
  load(data);
}
// The embedded viz file: JSON as text, or its gzip bytes in base64 when that makes the page smaller.
async function embedded() {
  const text = $('data').textContent.trim(); if (!text) return null;
  if ($('data').dataset.encoding !== 'gzip-base64') return JSON.parse(text);
  const raw = atob(text), bytes = new Uint8Array(raw.length); for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
  return JSON.parse(new TextDecoder().decode(await gunzip(bytes)));
}
window.rad2vReady = false;  // For checks: true once the file is drawn.
async function setup() {
  buildTabs();
  // `#dark`, `#walk=6`, or both: `#dark&walk=6` (the walk opens on its sixth step).
  const hash = new Map(location.hash.slice(1).split('&').filter(Boolean).map(p => p.split('=')));
  setTheme(!hash.has('light'));
  isoSetup(); columnSetup();
  // "2D only" and the hidden column are for wide windows: a phone has a button for each pane.
  for (const b of $('panes').children) b.addEventListener('click', () => showPane(b.dataset.pane));
  showPane('left');
  PHONE.addEventListener('change', () => { $('main').classList.remove('nocol'); setLayout('iso'); if (ISO.ready) isoFit(); });
  setLayout(hash.has('2d') && !PHONE.matches ? '2d' : 'iso');
  $('twod').addEventListener('click', () => setLayout($('main').classList.contains('two-d') ? 'iso' : '2d'));
  $('rightcol').addEventListener('click', () => { const m = $('main'); m.classList.toggle('nocol'); $('rightcol').setAttribute('aria-pressed', String(!m.classList.contains('nocol'))); });
  $('modelbtn').addEventListener('click', cycleModel);
  $('legend-close').addEventListener('click', () => $('legend').classList.remove('open'));
  $('theme').addEventListener('click', () => setTheme(!document.documentElement.classList.contains('dark')));
  $('open').addEventListener('change', (ev) => { const f = ev.target.files[0]; if (f) readFile(f).catch(e => alert(e.message)); });
  $('prev').addEventListener('click', () => walkTo(-1));
  $('next').addEventListener('click', () => walkTo(1));
  document.addEventListener('keydown', (ev) => {
    if (ev.target.tagName === 'INPUT' || ev.target.tagName === 'SELECT') return;
    if (ev.target.closest && ev.target.closest('#isosvg') && ev.key.startsWith('Arrow')) return;
    if (ev.key === 'ArrowRight' || ev.key === 'j') { walkTo(1); ev.preventDefault(); }
    if (ev.key === 'ArrowLeft' || ev.key === 'k') { walkTo(-1); ev.preventDefault(); }
    if (ev.key === 'Escape') { $('fact').classList.remove('open'); $('legend').classList.remove('open'); }
  });
  window.addEventListener('dragover', (ev) => { ev.preventDefault(); $('drop').classList.add('open'); });
  window.addEventListener('dragleave', (ev) => { if (ev.target === $('drop')) $('drop').classList.remove('open'); });
  window.addEventListener('drop', (ev) => { ev.preventDefault(); $('drop').classList.remove('open');
    const f = ev.dataTransfer.files[0]; if (f) readFile(f).catch(e => alert(e.message)); });
  const data = await embedded();
  if (data) {
    load(data);
    for (let n = Number(hash.get('walk') || 0); n > 0; n--) walkTo(1);
  }
  else { $('doc').append(el('p', {}, 'Open a .rad2v file (button above, or drop it on the page).')); }
  window.rad2vReady = true; performance.mark('rad2v-ready');
}
"""


def gzip_bytes(raw):
    """Gzip with a fixed header (no name, no time, unknown OS), so the same bytes give the same bytes."""
    deflate = zlib.compressobj(9, zlib.DEFLATED, -zlib.MAX_WBITS, 9)
    body = deflate.compress(raw) + deflate.flush()
    return b"\x1f\x8b\x08\0\0\0\0\0\x02\xff" + body + struct.pack("<II", zlib.crc32(raw), len(raw) & 0xFFFFFFFF)


def data_text(data):
    """A viz file's data as one text: what is the same on every machine, whatever compressed it."""
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(data):
    """The SHA-256 of a viz file's data. A page carries it, and no compressor changes it."""
    return hashlib.sha256(data_text(data).encode("utf-8")).hexdigest()


def unpack(text):
    """(the page around its data block, the data) of a page that `page` wrote: what is the same on every machine,
    where the block's compressed bytes depend on the platform's zlib."""
    found = re.search(r'(<script type="application/json" id="data")(?: data-sha256="[0-9a-f]{64}")?( data-encoding="gzip-base64")?>(.*?)</script>', text, re.S)
    if not found:
        raise ValueError("not a page of rad2v's viewer")
    body = found.group(3)
    body = gzip.decompress(base64.b64decode(body)).decode("utf-8") if found.group(2) else body
    return text[:found.start()] + text[found.end():], json.loads(body) if body.strip() else None


def page(data):
    """The viewer with a viz file embedded, as text; `data` None gives the empty viewer that opens
    a file. The same data gives the same page around the same data; the compressed block's bytes also
    depend on the platform's zlib."""
    embedded, encoding, digested = "", "", ""
    title = "viewer"
    if data is not None:
        embedded = data_text(data)
        digested = f' data-sha256="{digest(data)}"'
        # Inside <script>, `</` could end the element; `<!--` could start a comment.
        plain = embedded.replace("</", "<\\/").replace("<!--", "<\\!--")
        packed = base64.b64encode(gzip_bytes(embedded.encode("utf-8"))).decode("ascii")
        smaller = len(packed) < len(plain.encode("utf-8"))
        embedded, encoding = (packed, " data-encoding=\"gzip-base64\"") if smaller else (plain, "")
        title = data["project"]["title"]
    return (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; "
        "script-src 'unsafe-inline'; img-src data:\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>rad2v: {escape(title)}</title>\n<style>{STYLE}</style>\n</head>\n<body>\n"
        "<header><div><h1 id=\"title\">rad2v</h1><p id=\"sub\"></p></div>"
        "<div class=\"tools\"><label class=\"button\" for=\"open\">Open a .rad2v file</label><input type=\"file\" id=\"open\" accept=\".rad2v,.json,.gz\">"
        "<button id=\"twod\" type=\"button\" aria-pressed=\"false\" title=\"Show only the story and the two diagrams, as in P3\">2D only</button>"
        "<button id=\"rightcol\" type=\"button\" aria-pressed=\"true\" title=\"Show or hide the top-down diagram and the process map\">Diagrams</button>"
        "<button id=\"modelbtn\" type=\"button\" aria-pressed=\"false\" hidden>Model wording: off</button>"
        "<button id=\"theme\" type=\"button\">Dark theme</button></div></header>\n"
        "<nav id=\"panes\" aria-label=\"Panes\"><button type=\"button\" data-pane=\"left\">Text</button><button type=\"button\" data-pane=\"iso\">Map</button><button type=\"button\" data-pane=\"right\">Diagrams</button></nav>\n"
        "<main id=\"main\" class=\"iso\" data-pane=\"left\"><section id=\"left\" aria-label=\"Story and parts\"><div id=\"tabs\" role=\"tablist\"></div><div id=\"doc\"></div></section>"
        + iso.section() +
        "<section id=\"right\"><div id=\"colsplit\" role=\"separator\" aria-orientation=\"vertical\" tabindex=\"0\" aria-label=\"Width of the diagrams column\" title=\"Drag to resize\"></div><div class=\"pane\"><h2><span id=\"diagram-title\">Top-down</span></h2><div class=\"canvas\" id=\"diagram\"></div></div>"
        "<div class=\"pane\"><h2><span id=\"map-title\">Process map</span><span id=\"stepper\"><button id=\"prev\" type=\"button\" title=\"Previous (←)\">◀ Previous</button>"
        "<span id=\"where\"></span><button id=\"next\" type=\"button\" title=\"Next (→)\">Next ▶</button></span></h2>"
        "<div class=\"canvas\" id=\"map\"></div><div id=\"fact\" role=\"dialog\" aria-label=\"fact\"></div></div></section></main>\n"
        "<div id=\"drop\">Drop a .rad2v file to open it</div>\n"
        f"<script type=\"application/json\" id=\"data\"{digested}{encoding}>{embedded}</script>\n"
        f"<script>{SCRIPT}{iso.SCRIPT}\nsetup().catch(e => {{ $('doc').textContent = 'rad2v could not open its viz file: ' + e.message; throw e; }});</script>\n</body>\n</html>\n"
    )


def escape(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
