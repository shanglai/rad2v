"""A read-only viewer of `story.json`: one HTML file with its CSS, script and data inline.

It loads nothing: its Content-Security-Policy is `default-src 'none'`, with only inline style and
script allowed, so a browser refuses any network request it might try. It shows the facts of
`story.json` and nothing else: the same ids, the same readings and originals as `STORY.md`.
Left: crates, functions and a strip per entry point's process (shape by step kind, outline by
status). Right: the selected item, its facts in four blocks by kind, each reading beside its
original text, and each status with its evidence line. Light and dark themes; every control is a
button or a link, so the keyboard reaches all of it.
"""

import json

STYLE = r"""
:root { --bg:#fbfaf7; --panel:#ffffff; --ink:#1d1d1b; --muted:#5d5d58; --line:#d9d6cf; --accent:#2f5d8a;
  --code:#f2f0ea; --proved:#2e7d4f; --assumed:#a86b00; --failed:#b3261e; --notrun:#7b7b76; --library:#2f5d8a;
  --dependency:#6b4fa0; --focus:#e0a000; --sel:#e8eef5; }
:root.dark { --bg:#16181b; --panel:#1e2125; --ink:#e7e5e0; --muted:#a3a19b; --line:#363a40; --accent:#8fb6dd;
  --code:#25292e; --proved:#6cc38f; --assumed:#e0aa45; --failed:#f08a80; --notrun:#9a9a94; --library:#8fb6dd;
  --dependency:#b9a2e6; --focus:#ffcc4d; --sel:#28323d; }
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--ink); font:15px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; }
header { display:flex; gap:1rem; align-items:center; justify-content:space-between; padding:.75rem 1.25rem; border-bottom:1px solid var(--line); background:var(--panel); }
header h1 { font-size:1.15rem; margin:0; }
header p { margin:0; color:var(--muted); font-size:.85rem; }
.tools { display:flex; gap:.5rem; }
button, .link { font:inherit; color:inherit; background:none; border:1px solid var(--line); border-radius:6px; padding:.2rem .6rem; cursor:pointer; }
button:focus-visible, a:focus-visible { outline:3px solid var(--focus); outline-offset:2px; }
main { display:grid; grid-template-columns:minmax(260px, 30%) 1fr; min-height:calc(100vh - 60px); }
nav { border-right:1px solid var(--line); padding:1rem; overflow:auto; max-height:calc(100vh - 60px); position:sticky; top:0; }
nav h2 { font-size:.8rem; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); margin:1.2rem 0 .4rem; }
nav ul { list-style:none; margin:0; padding:0; }
nav li button { border:none; width:100%; text-align:left; padding:.15rem .4rem; border-radius:4px; font-family:ui-monospace, Consolas, monospace; font-size:.85rem; }
nav li button[aria-current="true"], .strip button[aria-current="true"] { background:var(--sel); }
.strip { display:flex; flex-wrap:wrap; gap:3px; align-items:center; margin:.3rem 0 .2rem; }
.strip button { border:none; padding:2px; border-radius:4px; line-height:0; }
.strip svg { width:20px; height:20px; display:block; }
.stepper { display:flex; gap:.4rem; align-items:center; font-size:.85rem; color:var(--muted); }
.legend { font-size:.8rem; color:var(--muted); display:grid; grid-template-columns:auto 1fr; gap:.1rem .5rem; align-items:center; }
.legend svg { width:16px; height:16px; }
section#detail { padding:1rem 1.5rem 3rem; overflow:auto; max-height:calc(100vh - 60px); }
#detail h2 { margin:.2rem 0 .2rem; font-size:1.2rem; font-family:ui-monospace, Consolas, monospace; }
#detail .where { color:var(--muted); margin:0 0 1rem; font-size:.9rem; }
.kind { border:1px solid var(--line); border-radius:8px; background:var(--panel); margin:0 0 1rem; }
.kind > h3 { margin:0; padding:.5rem .9rem; font-size:.85rem; border-bottom:1px solid var(--line); display:flex; justify-content:space-between; gap:1rem; }
.kind > h3 span { color:var(--muted); font-weight:normal; }
.kind.comment > h3 { border-left:4px solid var(--assumed); }
.kind.contract > h3 { border-left:4px solid var(--accent); }
.kind.status > h3 { border-left:4px solid var(--proved); }
.kind.derived > h3 { border-left:4px solid var(--dependency); }
.fact { display:grid; grid-template-columns:3.2rem 1fr 1fr; gap:.75rem; padding:.55rem .9rem; border-top:1px solid var(--line); }
.fact:first-of-type { border-top:none; }
.fact.highlight { background:var(--sel); }
.fact .id { font-family:ui-monospace, Consolas, monospace; font-size:.8rem; color:var(--muted); }
.fact .label { font-size:.7rem; text-transform:uppercase; letter-spacing:.05em; color:var(--muted); display:block; }
.fact pre, .fact code { font-family:ui-monospace, Consolas, monospace; font-size:.82rem; background:var(--code); border-radius:4px; }
.fact pre { margin:0; padding:.4rem .5rem; white-space:pre-wrap; word-break:break-word; }
.fact .evidence { grid-column:2 / 4; font-size:.82rem; color:var(--muted); word-break:break-word; }
.refs { grid-column:2 / 4; font-size:.82rem; }
.refs button { padding:0 .35rem; margin:0 .15rem .15rem 0; font-family:ui-monospace, Consolas, monospace; font-size:.78rem; }
.story h3 { margin:1.4rem 0 .4rem; }
.story p { margin:.35rem 0; }
.story pre { background:var(--code); padding:.5rem; border-radius:4px; white-space:pre-wrap; font-size:.82rem; }
.story .ids button { padding:0 .3rem; font-family:ui-monospace, Consolas, monospace; font-size:.75rem; margin-left:.2rem; }
.empty { color:var(--muted); }
@media (max-width: 800px) { main { grid-template-columns:1fr; } nav { position:static; max-height:none; border-right:none; border-bottom:1px solid var(--line); } .fact { grid-template-columns:3rem 1fr; } .fact .evidence, .refs { grid-column:2; } }
"""

SCRIPT = r"""
const D = JSON.parse(document.getElementById('data').textContent);
const F = Object.fromEntries(D.facts.map(f => [f.id, f]));
const KIND_ORDER = ['comment', 'contract', 'status', 'derived'];
const KIND_TITLE = {comment: 'Comment', contract: 'Contract', status: 'Status', derived: 'Derived'};
const SHAPES = {
  entry: '<circle cx="10" cy="10" r="7"/>',
  function: '<rect x="3.5" y="3.5" width="13" height="13" rx="1"/>',
  closure: '<polygon points="10,2.5 17.5,10 10,17.5 2.5,10"/>',
  library: '<polygon points="10,2.5 17.5,16.5 2.5,16.5"/>',
  dependency: '<polygon points="6,3 14,3 18,10 14,17 6,17 2,10"/>',
  repeat: '<circle cx="10" cy="10" r="4"/>'
};
const STATUS_COLOR = {verdict: 'var(--proved)', assumed: 'var(--assumed)', 'unanswered-goal': 'var(--failed)',
  'tactic-failed': 'var(--failed)', 'build-failed': 'var(--failed)', 'trial-passed': 'var(--assumed)',
  'not-run': 'var(--notrun)', library: 'var(--library)', '': 'var(--notrun)'};
const el = (tag, attrs = {}, ...kids) => { const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === 'text') n.textContent = v; else if (k.startsWith('on')) n.addEventListener(k.slice(2), v); else n.setAttribute(k, v); }
  for (const kid of kids) if (kid != null) n.append(kid); return n; };
const inline = text => { const span = document.createElement('span');
  String(text).split('`').forEach((part, i) => span.append(i % 2 ? el('code', {text: part}) : document.createTextNode(part))); return span; };
const svg = (kind, status) => { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('viewBox', '0 0 20 20'); s.setAttribute('aria-hidden', 'true');
  s.innerHTML = `<g fill="var(--panel)" stroke="${STATUS_COLOR[status] || 'var(--notrun)'}" stroke-width="2.6">${SHAPES[kind] || SHAPES.function}</g>`; return s; };
let current = null, stepState = null;

function setTheme(dark) { document.documentElement.classList.toggle('dark', dark);
  document.getElementById('theme').textContent = dark ? 'Light theme' : 'Dark theme';
  try { localStorage.setItem('rad2v-theme', dark ? 'dark' : 'light'); } catch (e) {} }

function factBlock(ids, highlight) {
  const wrap = el('div');
  const groups = {};
  for (const id of ids) { const f = F[id]; if (f) (groups[f.kind] = groups[f.kind] || []).push(f); }
  for (const kind of KIND_ORDER) {
    const facts = groups[kind] || [];
    const box = el('div', {class: 'kind ' + kind}, el('h3', {}, KIND_TITLE[kind], el('span', {text: D.kinds[kind]})));
    if (!facts.length) box.append(el('div', {class: 'fact'}, el('span'), el('span', {class: 'empty', text: 'No ' + kind + ' fact.'})));
    for (const f of facts) box.append(factRow(f, highlight && highlight.includes(f.id)));
    wrap.append(box);
  }
  return wrap;
}

function factRow(f, highlight) {
  const original = f.original != null ? el('pre', {text: f.original}) : el('span', {class: 'empty', text: '(no original text: the reading is the fact)'});
  const row = el('div', {class: 'fact' + (highlight ? ' highlight' : ''), id: 'fact-' + f.id},
    el('span', {class: 'id', text: f.id}),
    el('div', {}, el('span', {class: 'label', text: 'Original'}), original),
    el('div', {}, el('span', {class: 'label', text: 'Reading (' + f.template + ')'}), inline(f.reading)));
  const where = f.source && f.source.file ? f.source.file + (f.source.line ? ':' + f.source.line : '') : null;
  if (f.evidence) row.append(el('div', {class: 'evidence', text: f.evidence}));
  else if (where) row.append(el('div', {class: 'evidence', text: 'Source: ' + where + (f.rule ? ' · rule ' + f.rule : '')}));
  else if (f.rule) row.append(el('div', {class: 'evidence', text: 'Rule: ' + f.rule}));
  const refs = (f.definitions || []).concat(f.target && F[idOfSubject(f.target)] ? [idOfSubject(f.target)] : []);
  if (refs.length) { const r = el('div', {class: 'refs'}, 'See: ');
    for (const id of refs) r.append(el('button', {text: id, title: F[id] ? F[id].reading : id, onclick: () => showFact(id)}));
    row.append(r); }
  return row;
}

function idOfSubject(item) { const fn = D.functions.find(x => x.item === item);
  if (fn) return fn.facts.find(id => id.startsWith('F')) || null; return null; }

function mark(button) { document.querySelectorAll('[aria-current="true"]').forEach(b => b.setAttribute('aria-current', 'false'));
  if (button) button.setAttribute('aria-current', 'true'); }

function showFunction(fn, button, highlight) {
  mark(button); current = fn;
  const d = document.getElementById('detail'); d.replaceChildren();
  d.append(el('h2', {text: fn.name}), el('p', {class: 'where', text: `${fn.kind} in crate ${fn.crate}, ${fn.file}:${fn.line}`}));
  d.append(factBlock(fn.facts, highlight));
}

function showFact(id) {
  const f = F[id]; if (!f) return; mark(null);
  const d = document.getElementById('detail'); d.replaceChildren();
  d.append(el('h2', {text: f.id}), el('p', {class: 'where', text: `${f.kind} fact, template ${f.template}`}));
  d.append(factBlock([id], [id]));
  if (f.subject) { const fn = D.functions.find(x => x.item === f.subject);
    if (fn) d.append(el('p', {}, el('button', {text: 'All facts of ' + fn.name, onclick: () => showFunction(fn, null)}))); }
}

function showCrate(crate, button) {
  mark(button);
  const d = document.getElementById('detail'); d.replaceChildren();
  d.append(el('h2', {text: crate}), el('p', {class: 'where', text: 'Crate'}));
  d.append(factBlock(D.crate_facts[crate] || []));
}

function showStep(process, index, button) {
  stepState = {process, index};
  const step = process.steps[index];
  const fn = {name: step.name, kind: 'step ' + (index + 1) + ' of ' + process.steps.length + ' (' + step.kind + ', ' + step.origin + ')',
    crate: '', file: '', line: '', facts: [step.fact].concat(step.facts.filter(id => id !== step.fact))};
  showFunction(fn, button, [step.fact]);
  const where = document.querySelector('#detail .where');
  const own = D.functions.find(x => x.item === step.item);
  where.textContent = fn.kind + (own ? ` · ${own.file}:${own.line}` : '');
  document.getElementById('stepper-' + process.item).querySelector('output').textContent = `Step ${index + 1} of ${process.steps.length}: ${step.name}`;
}

function showStory() {
  mark(document.getElementById('story-button'));
  const d = document.getElementById('detail'); d.replaceChildren();
  const box = el('div', {class: 'story'}, el('h2', {text: 'The story of ' + D.title}));
  for (const s of D.sections) { box.append(el('h3', {text: s.title}));
    for (const line of s.lines) {
      if (line.type === 'heading') { box.append(el('h4', {text: line.text.replace(/`/g, '')})); continue; }
      if (line.type === 'code') { box.append(el('pre', {text: line.text})); continue; }
      const p = el('p', {}, inline(line.text));
      const ids = el('span', {class: 'ids'});
      for (const id of line.ids) ids.append(el('button', {text: id, title: F[id] ? F[id].reading : id, onclick: () => showFact(id)}));
      p.append(ids); box.append(p);
    } }
  d.append(box);
}

function build() {
  document.title = 'rad2v: the story of ' + D.title;
  document.getElementById('title').textContent = 'The story of ' + D.title;
  document.getElementById('sub').textContent = `rad2v ${D.rad2v} · crates: ${D.crates.join(', ')} · ${D.facts.length} facts · read-only`;
  const nav = document.getElementById('nav');
  nav.append(el('button', {id: 'story-button', class: 'link', text: 'Read the whole story', onclick: showStory}));
  nav.append(el('h2', {text: 'Processes'}));
  if (!D.processes.length) nav.append(el('p', {class: 'empty', text: 'No entry point.'}));
  for (const p of D.processes) {
    nav.append(el('div', {text: `${p.name} (${p.entry_kind}, ${p.crate})`}));
    const strip = el('div', {class: 'strip', role: 'toolbar', 'aria-label': 'Steps of ' + p.name});
    p.steps.forEach((s, i) => { const b = el('button', {'aria-label': `Step ${i + 1}: ${s.name}, ${s.kind}, ${s.status || 'no status'}`, title: `Step ${i + 1}: ${s.name} (${s.kind}, ${s.status || 'no status'})`,
      onclick: () => showStep(p, i, b), onkeydown: e => { const k = {ArrowRight: 1, ArrowLeft: -1}[e.key];
        if (k) { e.preventDefault(); const next = strip.children[Math.max(0, Math.min(p.steps.length - 1, i + k))]; next.focus(); next.click(); } }});
      b.append(svg(s.kind, s.status)); strip.append(b); });
    nav.append(strip);
    const stepper = el('div', {class: 'stepper', id: 'stepper-' + p.item},
      el('button', {text: '◀ Previous', 'aria-label': 'Previous step', onclick: () => go(p, -1)}),
      el('button', {text: 'Next ▶', 'aria-label': 'Next step', onclick: () => go(p, 1)}), el('output', {'aria-live': 'polite'}));
    nav.append(stepper);
  }
  const legend = el('div', {class: 'legend'});
  for (const [k, label] of [['entry', 'entry point'], ['function', 'function of the project'], ['closure', 'closure'], ['library', "Rattle's library"], ['dependency', 'dependency crate'], ['repeat', 'shown above']])
    legend.append(svg(k, 'not-run'), el('span', {text: label}));
  for (const [st, label] of [['verdict', 'outline: proved (crate verdict)'], ['assumed', 'outline: assumed or trial only'], ['build-failed', 'outline: not proved'], ['not-run', 'outline: not run'], ['library', 'outline: library, not ingested']])
    legend.append(svg('function', st), el('span', {text: label}));
  nav.append(el('h2', {text: 'Legend'}), legend);
  for (const crate of D.crates) {
    nav.append(el('h2', {}, el('button', {class: 'link', text: 'Crate ' + crate, onclick: e => showCrate(crate, e.currentTarget)})));
    const list = el('ul');
    for (const fn of D.functions.filter(x => x.crate === crate)) {
      const b = el('button', {text: fn.name, title: `${fn.file}:${fn.line}`, onclick: () => showFunction(fn, b)});
      list.append(el('li', {}, b)); }
    nav.append(list);
  }
  const prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
  let saved = null; try { saved = localStorage.getItem('rad2v-theme'); } catch (e) {}
  setTheme(location.hash === '#dark' || (location.hash !== '#light' && (saved ? saved === 'dark' : prefersDark)));
  document.getElementById('theme').addEventListener('click', () => setTheme(!document.documentElement.classList.contains('dark')));
  showStory();
}

function go(process, delta) {
  const index = stepState && stepState.process === process ? stepState.index + delta : 0;
  const i = Math.max(0, Math.min(process.steps.length - 1, index));
  const strip = document.querySelector(`[aria-label="Steps of ${CSS.escape(process.name)}"]`);
  showStep(process, i, strip ? strip.children[i] : null);
}

build();
"""


def page(data):
    """The viewer for one story, as text. The same data gives the same bytes."""
    embedded = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    # Inside <script>, `</` could end the element; `<!--` could start a comment.
    embedded = embedded.replace("</", "<\\/").replace("<!--", "<\\!--")
    title = data.get("title", "")
    return (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; "
        "script-src 'unsafe-inline'; img-src data:\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>rad2v: the story of {escape(title)}</title>\n<style>{STYLE}</style>\n</head>\n<body>\n"
        "<header><div><h1 id=\"title\"></h1><p id=\"sub\"></p></div>"
        "<div class=\"tools\"><button id=\"theme\" type=\"button\">Dark theme</button></div></header>\n"
        "<main><nav id=\"nav\" aria-label=\"Project\"></nav><section id=\"detail\" aria-live=\"polite\"></section></main>\n"
        f"<script type=\"application/json\" id=\"data\">{embedded}</script>\n"
        f"<script>{SCRIPT}</script>\n</body>\n</html>\n"
    )


def escape(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
