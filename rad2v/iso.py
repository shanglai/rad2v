"""The isometric map of the viewer: a layered, see-through model of the program, drawn as a blueprint.

It is part of the one self-contained page that `viewer.page` writes: plain SVG, a hand-written
isometric projection (orthographic, 30-degree axes), no library. It draws only what the viz file
holds, with a fixed mapping (`docs/ISO-MAP.md`):

- the ground slab is the system; floors above it, top to bottom: promises (the entry points' promise
  features), processes (one prism per entry point), parts (one room per function, grouped into zones
  by crate and module);
- under the slab, the foundation: the library and dependency functions the project calls (machines in
  the basement) and one pillar per function for its proof status;
- shafts are processes (from the prism down to the entry room), pipes are resolved calls between
  parts, ghosts (dashed cubes) are ambiguous calls and opaque steps, floating cubes are parts no
  process reaches; leader notes are the selected part's features;
- on every room, its function's control skeleton at three levels of detail: a silhouette (far), a
  miniature (middle), and for the selected room the full skeleton with its text (near). The marks and
  their places are the same at each level, so a room never changes shape.

Labels, notes, the reticle and the marker live in a second layer, in screen space: `isoPlace` puts each
label by a fixed rule (docs/ISO-MAP.md) so that no two overlap. A selection changes only the elements
whose state changes; a pan moves one group; detail that a level does not show is not in the document.

Shape is kind, line style is status, position is level and call order, color only separates the four
fact kinds (derived, contract, status, comment) and the selection. The layout is computed from the
file alone, in a fixed order with no randomness: the same file gives the same picture.
"""

STYLE = r"""
:root { --iso-bg:#ffffff; --iso-line:#34506b; --iso-faint:rgba(52,80,107,.22); --iso-face:rgba(52,80,107,.06); --iso-text:#1f2f40;
  --iso-grid:rgba(52,80,107,.10); --iso-sel:#c2410c; --iso-selface:rgba(247,222,208,.9); --k-derived:#34506b; --k-contract:#6b3fa0;
  --k-status:#1f7a4a; --k-comment:#9a5b00; --iso-room:rgba(222,231,240,.86); --iso-litface:rgba(206,220,233,.9); --end-iso:#8a3fb0; --err-iso:#b3261e; }
:root.dark { --iso-bg:#0a1730; --iso-line:#7fd8ff; --iso-faint:rgba(127,216,255,.25); --iso-face:rgba(127,216,255,.06); --iso-text:#e6f4ff;
  --iso-grid:rgba(127,216,255,.07); --iso-sel:#ffffff; --iso-selface:rgba(52,98,132,.9); --k-derived:#7fd8ff; --k-contract:#c9a6ff;
  --k-status:#7ef0b0; --k-comment:#ffc46b; --iso-room:rgba(22,54,88,.86); --iso-litface:rgba(30,74,112,.9); --end-iso:#d9a6ff; --err-iso:#ff8f84; }
main.iso { grid-template-columns:minmax(300px, 27%) minmax(0, 1fr) var(--rcw, minmax(280px, 29%)); }
main.iso.nocol { grid-template-columns:minmax(300px, 27%) minmax(0, 1fr) 0; }
main.iso.nocol #right { display:none; }
main.two-d #iso, main.two-d #colsplit { display:none; }
/* The right column beside the map: nothing is clipped, and its width can be dragged. */
main.iso #right { position:relative; min-width:0; grid-template-columns:minmax(0, 1fr); }
/* A long story: what is scrolled away is neither laid out nor painted. */
main.iso #doc.long > * { content-visibility:auto; contain-intrinsic-size:auto 60px; }
main.iso .pane { min-width:0; }
main.iso .pane h2 { flex-wrap:wrap; }
main.iso .pane h2 > span:first-child { min-width:0; overflow-wrap:anywhere; }
main.iso #stepper { flex-wrap:wrap; max-width:100%; }
main.iso #where { min-width:0; overflow-wrap:anywhere; }
main.iso .canvas { cursor:grab; }
main.iso .canvas.dragging { cursor:grabbing; user-select:none; }
main.iso .canvas svg { display:block; }
#colsplit { position:absolute; left:-4px; top:0; bottom:0; width:8px; cursor:col-resize; z-index:4; touch-action:none; }
#colsplit:hover, #colsplit:focus-visible, #colsplit.dragging { background:var(--accent); opacity:.55; outline:none; }
#iso { position:relative; min-height:0; min-width:0; background:var(--iso-bg); border-right:1px solid var(--line); display:flex; flex-direction:column; }
#isobar { display:flex; flex-wrap:wrap; gap:.25rem; align-items:center; padding:.25rem .5rem; font-size:.78rem; border-bottom:1px solid var(--iso-faint); color:var(--iso-text); }
#isobar button, #isobar select { font:inherit; font-size:.76rem; color:var(--iso-text); background:transparent; border:1px solid var(--iso-faint); border-radius:5px; padding:.08rem .45rem; }
#isobar select option { color:#111; }
#isobar .lvl { margin-left:auto; font:11px ui-monospace, Consolas, monospace; letter-spacing:.08em; text-transform:uppercase; opacity:.85; }
#isosvg { flex:1; min-height:0; width:100%; display:block; cursor:grab; touch-action:none; user-select:none; overflow:hidden; }
#isosvg.dragging { cursor:grabbing; }
#isosvg:focus-visible { outline:3px solid var(--focus); outline-offset:-3px; }
#isosvg text { fill:var(--iso-text); font-family:ui-monospace, Consolas, monospace; }
#isoworld { transform-origin:0 0; will-change:transform; }
#isoworld path, #isoworld ellipse { vector-effect:non-scaling-stroke; }
#isosvg .wire { fill:none; stroke:var(--iso-line); stroke-width:1.2; stroke-linejoin:round; }
#isosvg .back { fill:none; stroke:var(--iso-faint); stroke-width:.8; stroke-dasharray:2 3; }
#isosvg .face { fill:var(--iso-face); stroke:none; }
#isosvg .grid { stroke:var(--iso-grid); stroke-width:1; fill:none; }
#isosvg .plate .wire { stroke:var(--iso-faint); }
#isosvg .zone .wire { stroke:var(--iso-faint); stroke-dasharray:6 4; }
#isosvg .zone.crate .wire { stroke:var(--iso-line); stroke-opacity:.55; stroke-dasharray:none; }
#isosvg .room .face, #isosvg .cube .face { fill:var(--iso-room); }
#isosvg .process:not(.lit) .wire { stroke-opacity:.6; }
#isosvg .process.lit .face, #isosvg .machine.lit .face { fill:var(--iso-selface); fill-opacity:.5; }
#isosvg.near [data-floor="processes"], #isosvg.near [data-floor="prisms"], #isosvg.near [data-floor="shaft"], #isosvg.near [data-floor="promises"] { opacity:.16; }
#isosvg .lit .wire { stroke-width:2; }
#isosvg .room.lit .face, #isosvg .cube.lit .face { fill:var(--iso-litface); }
#isosvg .sel .wire, #isosvg .hl .wire { stroke:var(--iso-sel); stroke-width:2.6; }
#isosvg .sel .face { stroke:var(--iso-sel); stroke-width:9; stroke-opacity:.22; stroke-linejoin:round; }
#isosvg .sel .face, #isosvg .hl .face { fill:var(--iso-selface); }
#isosvg [data-k] { cursor:pointer; }
#isosvg [data-k]:focus { outline:none; }
#isosvg [data-k]:focus .wire, #isosvg path[data-k]:focus { stroke:var(--focus); stroke-width:3; }
#isosvg .st-notrun .wire { stroke-dasharray:1.5 3; }
#isosvg .st-assumed .wire { stroke-dasharray:7 4; }
#isosvg .st-below .wire { stroke-dasharray:14 3; }
#isosvg .st-failed .wire { stroke-dasharray:10 3 2 3; }
#isosvg .pillar .wire { stroke:var(--k-status); }
#isosvg .pillar.st-verdict .face { fill:var(--k-status); fill-opacity:.3; }
#isosvg .pillar.st-verdict.lit .face { fill-opacity:.6; }
#isosvg .pillar.hl .face, #isosvg .pillar.sel .face { fill:var(--iso-sel) !important; fill-opacity:.55 !important; }
#isosvg .pillar.st-notrun .face { fill:none; }
#isosvg .promise .wire { stroke:var(--k-contract); stroke-width:1.4; }
#isosvg .promise .face { fill:var(--k-contract); fill-opacity:.16; }
#isosvg .promise.lit .face { fill-opacity:.55; }
#isosvg .promise.sel .wire, #isosvg .promise.hl .wire { stroke:var(--iso-sel); }
#isosvg .ghost { fill:transparent; stroke:var(--iso-line); stroke-width:1; stroke-dasharray:3 3; stroke-opacity:.75; }
#isosvg .ghost.lit { stroke-opacity:1; }
#isosvg .ghost.sel, #isosvg .ghost.hl { stroke:var(--iso-sel); stroke-width:2; stroke-opacity:1; }
#isosvg .pipe { fill:none; stroke:var(--iso-line); stroke-width:1.2; stroke-opacity:.6; }
#isosvg .pipe.after { stroke-dasharray:7 3 1.5 3; }
#isosvg .libpipe { fill:none; stroke:var(--iso-line); stroke-width:1; stroke-dasharray:5 3; stroke-opacity:.45; }
#isosvg .shaft { fill:none; stroke:var(--iso-line); stroke-width:1; stroke-opacity:.45; }
#isosvg .shaft.lit, #isosvg .pipe.lit, #isosvg .libpipe.lit { stroke:var(--iso-sel); stroke-opacity:.95; stroke-width:2; }
/* The marks of a control skeleton: the same shapes at every level. */
#isosvg .sk { pointer-events:none; }
#isosvg .sk path, #isosvg .step path { fill:none; stroke:var(--iso-line); stroke-width:1.3; stroke-linejoin:round; }
#isosvg .sk .belt, #isosvg #isoinside .belt { fill:none; stroke:var(--iso-line); stroke-opacity:.6; stroke-width:1.2; }
#isosvg .sk .plain { fill:var(--iso-line); stroke:none; }
#isosvg .sk .open, #isosvg .sk .opaque { fill:var(--iso-bg); stroke:var(--iso-text); stroke-width:1.6; }
#isosvg .sk .opaque, #isosvg .step.st-assumed .shape { stroke-dasharray:3 2; }
#isosvg .sk .out { fill:var(--end-iso); stroke:none; }
#isosvg .sk .errx, #isosvg .step .errx { stroke:var(--err-iso); stroke-width:1.8; }
#isosvg .sk .door { fill:var(--iso-text); fill-opacity:.85; stroke:none; }
#isosvg .sk .nobody { stroke-dasharray:2 3; }
#isosvg .sk .dots, #isosvg .step .dots { fill:var(--iso-text); stroke:none; }
#isosvg .sk .circuit, #isosvg .step .circuit { fill:none; stroke:var(--iso-line); stroke-width:1.1; stroke-dasharray:4 2; }
#isosvg .sk.off { display:none; }
#isosvg .step .shape { fill:var(--iso-bg); stroke:var(--iso-text); stroke-width:2; }
#isosvg .step.end .shape { fill:var(--end-iso); stroke:var(--end-iso); }
#isosvg .step.hl .shape { fill:var(--iso-sel); stroke:var(--iso-sel); }
#isosvg .step:focus .shape { stroke:var(--focus); stroke-width:3; }
/* The overlay, in screen pixels. */
#isosvg .lb { font-size:10.5px; paint-order:stroke; stroke:var(--iso-bg); stroke-width:3px; stroke-linejoin:round; }
#isosvg .lb.flabel { font-size:10px; letter-spacing:.08em; text-transform:uppercase; }
#isosvg .lb.zl { font-size:10px; letter-spacing:.06em; text-transform:uppercase; opacity:.85; }
#isosvg .lb.promise { fill:var(--k-contract); }
#isosvg .lb.on { font-weight:700; }
#isosvg .lb.name { font-size:12px; font-weight:700; }
#isosvg .lb.steptext { font-size:11.5px; }
#isosvg .flabel-line { stroke:var(--iso-text); stroke-opacity:.7; stroke-width:1; fill:none; }
#isosvg .note rect { fill:var(--iso-bg); fill-opacity:.94; stroke:var(--iso-faint); }
#isosvg .note text { font-size:10.5px; }
#isosvg .note:focus rect { stroke:var(--focus); stroke-width:2; }
#isosvg .lead { fill:none; stroke:var(--k-derived); stroke-width:1; stroke-opacity:.9; pointer-events:none; }
#isosvg .note.k-contract text { fill:var(--k-contract); }
#isosvg .note.k-status text { fill:var(--k-status); }
#isosvg .note.st-failed text { fill:var(--failed); } #isosvg .note.st-notrun text { fill:var(--notrun); } #isosvg .note.st-assumed text { fill:var(--assumed); }
#isosvg .note.k-comment text { fill:var(--k-comment); }
#isosvg .lead.k-contract { stroke:var(--k-contract); }
#isosvg .lead.k-status { stroke:var(--k-status); }
#isosvg .lead.k-comment { stroke:var(--k-comment); }
#isosvg .note.rel rect { stroke:var(--iso-sel); stroke-width:2; }
#isosvg .reticle { fill:none; stroke:var(--iso-sel); stroke-width:1; stroke-opacity:.75; pointer-events:none; }
#isosvg .glyphs { pointer-events:none; }
#isosvg .glyphs rect { fill:var(--iso-bg); fill-opacity:.88; stroke:var(--iso-faint); }
#isosvg .glyphs text { font-size:9.5px; letter-spacing:.06em; }
#isosvg .axis { stroke:var(--iso-line); stroke-width:1; fill:none; }
#isosvg .axt { font-size:10.5px; }
#isosvg #isomarker { pointer-events:none; }
#isosvg #isomarker.move { transition:transform .35s ease; }
#isosvg #isomarker path { fill:var(--iso-sel); stroke:var(--iso-bg); stroke-width:1; }
#isotip { position:absolute; max-width:300px; background:var(--panel); color:var(--ink); border:1px solid var(--focus); border-radius:6px; padding:.3rem .5rem; font-size:.78rem; display:none; z-index:5; pointer-events:none; }
#legend { position:absolute; right:.6rem; top:2.2rem; max-width:min(560px, 92%); max-height:80%; overflow:auto; background:var(--panel); color:var(--ink);
  border:1px solid var(--line); border-radius:8px; padding:.5rem .8rem; font-size:.8rem; display:none; z-index:6; box-shadow:0 4px 18px rgba(0,0,0,.25); }
#legend.open { display:block; }
#legend td:first-child { white-space:nowrap; }
.sw { display:inline-block; width:2.2em; height:.9em; vertical-align:middle; border:2px solid var(--iso-line); background:var(--iso-bg); }
"""

SCRIPT = r"""
// ===== The isometric map =====
const ISO = { rot: 0, explode: false, only: 'all', k: 1, tx: 0, ty: 0, kFit: 1, L: null, els: {}, kinds: {}, floorOf: {}, list: [], focus: null, W: 800, H: 600, ready: false,
  lvl: '', marks: { lit: new Set(), hl: new Set(), sel: null }, stale: new Set(), bb: null, mid: null, midIn: false, steps: {}, notes: [], noteBottom: 0 };
const C30 = Math.cos(Math.PI / 6), S30 = 0.5;
const RW = 56, RH = 22, RG = 24, MPAD = 12, CGAP = 18, SLAB = 6, CW = 30;
// The notes' width follows the pane's, within limits.
// A phone's map has no room for them: there, the Text pane has the same sentences.
function noteW() { if (PHONE.matches) return 0; return Math.round(Math.max(200, Math.min(290, ISO.W * 0.41))); }
// In a workspace with more rooms than this, a crate is one block with its status at far zoom, and its rooms come with the middle level.
const MOST_ROOMS = 40, OUTW = 60;
const MIDDLE_AT = 1.3, MIDDLE = 1.4, NEAR_ROOM = 225, NEAR_AT = 1.9;
const CONTAINERS = new Set(['then', 'else', 'arm', 'block']);
const FLOOR_NAMES = { promises: 'Level 4 · promises', processes: 'Level 3 · processes', parts: 'Level 2 · parts', slab: 'Level 1 · the system', foundation: 'Foundation' };
const FLOOR_FULL = { ...FLOOR_NAMES, foundation: 'Foundation · library and proof' };
// The space between floors follows the size of the plan, so the building keeps its proportions.
function gap() { const e = ISO.L.ext.slab; return Math.max(70, Math.round((e.x1 - e.x0 + e.y1 - e.y0) * (ISO.explode ? 0.29 : 0.21))); }
function pillarH() { return Math.max(40, Math.round(gap() * 0.5)); }
function floorZ(f) { const G = gap(); return f === 'promises' ? 3 * G : f === 'processes' ? 2 * G : f === 'parts' ? G : f === 'foundation' ? -SLAB - pillarH() : 0; }
// A foundation function's outline, from its status fact: the same fact that the Proof tab's sentence on the library cites.
const LEAF_CLASS = { verdict: 'verdict', 'library-verdict': 'verdict', 'library-built': 'below', assumed: 'assumed', 'build-failed': 'failed', 'library-failed': 'failed' };
function leafStatus(m) { const f = FACTS[m.status]; return (f && LEAF_CLASS[f.value]) || 'notrun'; }
const CRATE_CLASS = { success: 'verdict', 'not-run': 'notrun', unknown: 'notrun', incompatible: 'notrun' };
function crateStatus(name) { const f = FACTS[(CRATES[name] || {}).status]; return f ? CRATE_CLASS[f.value] || 'failed' : 'notrun'; }
function crateLabel(name) { return (D.project.labels || {})[name] || name; }
function statusOf(fn) { const s = (FUNS[fn] || {}).status || 'not-run'; return s === 'verdict' ? 'verdict' : s === 'assumed' ? 'assumed' : (s === 'not-run' || s === 'trial-passed') ? 'notrun' : 'failed'; }
function moduleOf(fn) { const f = FUNS[fn]; if (f.module !== undefined) return f.module || '(crate root)'; return f.at ? D.files[f.at[0]].path : ''; }
function factKind(id) { const f = FACTS[id]; return f ? ({ contract: 'contract', status: 'status', comment: 'comment' }[f.kind] || 'derived') : 'derived'; }
// A function does IO when its contract has an IO clause, or when nothing confines it (the rule of lint L4).
function doesIO(fn) { return IOFNS.has(FUNS[fn].item) || FUNS[fn].io === 'unconfined'; }

// --- Layout: ground coordinates, from the file alone, in a fixed order ---
// Packs boxes {w, d} in shelves, in the order given; returns the size used.
function shelves(list, space) {
  const area = list.reduce((a, m) => a + (m.w + space) * (m.d + space), 0);
  const target = Math.max(Math.max(...list.map(m => m.w)), Math.sqrt(area) * 1.2);
  let x = 0, y = 0, rowH = 0, w = 0;
  for (const m of list) { if (x > 0 && x + m.w > target) { x = 0; y += rowH + space; rowH = 0; } m.x = x; m.y = y; x += m.w + space; rowH = Math.max(rowH, m.d); w = Math.max(w, x - space); }
  return { w, d: y + rowH };
}
function extent(rects, pad) {
  return { x0: Math.min(...rects.map(r => r[0])) - pad, y0: Math.min(...rects.map(r => r[1])) - pad, x1: Math.max(...rects.map(r => r[2])) + pad, y1: Math.max(...rects.map(r => r[3])) + pad };
}
function isoLayout() {
  const tree = D.insights.tree, unreached = new Set((tree.unreached || []).filter(f => FUNS[f]));
  const order = [], seen = new Set();
  for (const p of tree.processes) for (const f of p.parts) if (FUNS[f] && !seen.has(f) && !unreached.has(f)) { seen.add(f); order.push(f); }
  for (const f of D.signals.functions) if (!seen.has(f.id) && !unreached.has(f.id)) { seen.add(f.id); order.push(f.id); }
  const crateNames = D.project.crates.slice();
  for (const f of order) if (!crateNames.includes(FUNS[f].crate)) crateNames.push(FUNS[f].crate);
  const crates = [], rooms = {}, cubes = {};
  for (const name of crateNames) {
    const fns = order.filter(f => FUNS[f].crate === name); if (!fns.length) continue;
    const mods = [], byMod = {};
    for (const f of fns) { const m = moduleOf(f); if (!byMod[m]) { byMod[m] = { name: m, rooms: [] }; mods.push(byMod[m]); } byMod[m].rooms.push(f); }
    for (const m of mods) { const n = m.rooms.length; m.cols = Math.ceil(Math.sqrt(n)); m.rows = Math.ceil(n / m.cols);
      m.w = m.cols * RW + (m.cols - 1) * RG + 2 * MPAD; m.d = m.rows * RW + (m.rows - 1) * RG + 2 * MPAD; }
    const size = shelves(mods, 14);
    crates.push({ name, mods, w: size.w + 20, d: size.d + 20 });
  }
  if (crates.length) shelves(crates, CGAP);
  for (const c of crates) for (const m of c.mods) {
    m.x += c.x + 10; m.y += c.y + 10;
    m.rooms.forEach((f, i) => { rooms[f] = { x: m.x + MPAD + (i % m.cols) * (RW + RG), y: m.y + MPAD + Math.floor(i / m.cols) * (RW + RG) }; });
  }
  const plan = extent(crates.length ? crates.map(c => [c.x, c.y, c.x + c.w, c.y + c.d]) : [[0, 0, 100, 100]], 10);
  // Parts no process reaches float beside the stack, in columns along its side.
  const perCol = Math.max(1, Math.floor((plan.y1 - plan.y0) / (CW + 18)));
  [...unreached].forEach((f, i) => { cubes[f] = { x: plan.x1 + 20 + Math.floor(i / perCol) * (CW + 18), y: plan.y0 + 6 + (i % perCol) * (CW + 18), dz: (i % 2) * 14 }; });
  // What the project stands on: library and dependency functions, once each, in order of first call.
  const machines = [], byName = {}, libpipes = [], seenPipe = new Set();
  for (const p of tree.processes) for (const leaf of p.leaves || []) {
    if (!byName[leaf.name]) { byName[leaf.name] = { name: leaf.name, origin: leaf.origin, from: leaf.from, process: p.id, status: leaf.status }; machines.push(byName[leaf.name]); }
    const key = leaf.from + '>' + leaf.name; if (!seenPipe.has(key) && (rooms[leaf.from] || cubes[leaf.from])) { seenPipe.add(key); libpipes.push({ from: leaf.from, name: leaf.name, key }); }
  }
  const perRow = Math.max(1, Math.floor((plan.x1 - plan.x0 - 10) / 54));
  machines.forEach((m, i) => { m.x = plan.x0 + 28 + (i % perRow) * 54; m.y = plan.y1 + 14 + Math.floor(i / perRow) * 54; });
  const crossed = {};
  for (const p of tree.processes) for (const e of p.edges || []) { const a = FUNS[e.from] && FUNS[e.from].crate, b = FUNS[e.to] && FUNS[e.to].crate; if (a && b && a !== b) crossed[a + '>' + b] = { from: a, to: b, key: a + '>' + b }; }
  const pipes = [], seenEdge = new Set();
  for (const p of tree.processes) for (const e of p.edges || []) {
    const key = e.from + '>' + e.to; if (seenEdge.has(key) || !(rooms[e.from] || cubes[e.from]) || !(rooms[e.to] || cubes[e.to])) continue;
    seenEdge.add(key); pipes.push({ from: e.from, to: e.to, fact: e.fact, key, after: e.after });
  }
  const promises = [], byPart = {};
  for (const t of D.insights.features) if (t.group === 'promises') (byPart[t.part] = byPart[t.part] || []).push(t);
  for (const p of tree.processes) if (rooms[p.entry]) (byPart[p.entry] || []).forEach((t, i) => promises.push({ id: t.id, part: p.entry, i }));
  const ghosts = [], perFn = {};
  for (const g of D.insights.findings || []) {
    if (g.kind !== 'ambiguous' && g.kind !== 'opaque') continue;
    const f = FACTS[(g.ids || [])[0]]; if (!f) continue;
    const fn = f.subject && ITEMFN[f.subject] ? ITEMFN[f.subject] : (f.steps && f.steps.length ? f.steps[0].split(':')[0] : null);
    if (!fn || !(rooms[fn] || cubes[fn])) continue;
    const i = perFn[fn] = (perFn[fn] || 0) + 1;
    ghosts.push({ fact: f.id, fn, i: i - 1, kind: g.kind });
  }
  // Crates outside the project that its functions call: a row beside the parts floor, where far zoom draws blocks.
  const blocks = crates.length > 1 && order.length + unreached.size > MOST_ROOMS, outside = [];
  if (blocks) { const n = (D.project.outside || []).length, w = Math.max(OUTW, Math.round((plan.x1 - plan.x0) * 0.07)), step = Math.max(w + CGAP, (plan.x1 - plan.x0) * 0.86 / Math.max(1, n)); let x = plan.x0 + (plan.x1 - plan.x0) * 0.12; for (const o of D.project.outside || []) { outside.push({ ...o, x, y: plan.y1 + 22, w, d: w, from: [...new Set((o.callers || []).filter(f => FUNS[f]).map(f => FUNS[f].crate))] }); x += step; } }
  // Each floor is as large as what stands on it.
  const square = (r, s) => [r.x, r.y, r.x + s, r.y + s], middle = [[(plan.x0 + plan.x1) / 2 - 20, (plan.y0 + plan.y1) / 2 - 20, (plan.x0 + plan.x1) / 2 + 20, (plan.y0 + plan.y1) / 2 + 20]];
  const entries = tree.processes.filter(p => rooms[p.entry]).map(p => square(rooms[p.entry], RW));
  const tiled = promises.map(t => square(rooms[t.part], RW));
  const base = [...Object.values(rooms).map(r => square({ x: r.x + 16, y: r.y + 16 }, RW - 32)), ...Object.values(cubes).map(c => square(c, CW)), ...machines.map(m => [m.x - 15, m.y - 15, m.x + 15, m.y + 15])];
  const ext = { slab: plan, parts: plan, processes: extent(entries.length ? entries : middle, 10), promises: extent(tiled.length ? tiled : middle, 8), foundation: extent(base.length ? base : middle, 10) };
  return { crates, rooms, cubes, machines, libpipes, pipes, promises, ghosts, ext, cx: (plan.x0 + plan.x1) / 2, cy: (plan.y0 + plan.y1) / 2, order, unreached: [...unreached], crossed: Object.values(crossed), blocks, outside };
}

// --- Projection: true isometric, rotation in quarter turns about the floor's center ---
function rot(x, y) { const L = ISO.L; let a = x - L.cx, b = y - L.cy; for (let i = 0; i < ISO.rot; i++) { const t = a; a = -b; b = t; } return [a, b]; }
function P(x, y, z) { const [a, b] = rot(x, y); return [(a - b) * C30, (a + b) * S30 - z]; }
function depthOf(x, y) { const [a, b] = rot(x, y); return a + b; }
// While the building is being drawn, its bounding box grows with every shape: `isoFit` fits that box.
function grow(list) { const b = ISO.bb; if (!ISO.measuring) return; for (const p of list) { b[0] = Math.min(b[0], p[0]); b[1] = Math.min(b[1], p[1]); b[2] = Math.max(b[2], p[0]); b[3] = Math.max(b[3], p[1]); } }
function pathOf(list, close) { return 'M' + list.map(p => p[0].toFixed(2) + ',' + p[1].toFixed(2)).join('L') + (close ? 'Z' : ''); }
// A box: translucent faces toward the viewer, and its 12 edges (the hidden ones faint).
function boxShape(g, x, y, z, w, d, h) {
  const foot = [[x, y], [x + w, y], [x + w, y + d], [x, y + d]];
  const bot = foot.map(p => P(p[0], p[1], z)), top = foot.map(p => P(p[0], p[1], z + h));
  grow(bot); grow(top);
  const dep = foot.map(p => depthOf(p[0], p[1]));
  const far = dep.indexOf(Math.min(...dep));
  const faces = [];
  for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; if (i !== far && j !== far) faces.push([bot[i], bot[j], top[j], top[i]]); }
  if (h > 0) g.append(sv('path', { class: 'face', d: faces.map(f => pathOf(f, true)).join('') + pathOf(top, true) }));
  else g.append(sv('path', { class: 'face', d: pathOf(top, true) }));
  let back = '', front = pathOf(top, true);
  for (let i = 0; i < 4; i++) {
    const j = (i + 1) % 4; const seg = pathOf([bot[i], bot[j]]);
    if (i === far || j === far) back += seg; else front += seg;
    if (h > 0) { if (i === far) back += pathOf([bot[i], top[i]]); else front += pathOf([bot[i], top[i]]); }
  }
  if (back && h > 0) g.append(sv('path', { class: 'back', d: back }));
  g.append(sv('path', { class: 'wire', d: front }));
  return { top, bot };
}
function prismShape(g, cx, cy, z, r, h) {
  const ring = []; for (let i = 0; i < 6; i++) { const t = Math.PI / 6 + i * Math.PI / 3; ring.push([cx + r * Math.cos(t), cy + r * Math.sin(t)]); }
  const bot = ring.map(p => P(p[0], p[1], z)), top = ring.map(p => P(p[0], p[1], z + h));
  grow(bot); grow(top);
  let side = '', wire = pathOf(top, true);
  for (let i = 0; i < 6; i++) { const j = (i + 1) % 6; const mx = (ring[i][0] + ring[j][0]) / 2, my = (ring[i][1] + ring[j][1]) / 2;
    const n = depthOf(mx, my) - depthOf(cx, cy);
    if (n > 0) { side += pathOf([bot[i], bot[j], top[j], top[i]], true); wire += pathOf([bot[i], bot[j]]) + pathOf([bot[i], top[i]]) + pathOf([bot[j], top[j]]); } }
  g.append(sv('path', { class: 'face', d: side + pathOf(top, true) }));
  g.append(sv('path', { class: 'wire', d: wire }));
}
function drumShape(g, cx, cy, z, r, h) {
  const [bx, by] = P(cx, cy, z), [tx, ty] = P(cx, cy, z + h); const rx = r * Math.SQRT2 * C30, ry = r * Math.SQRT2 * S30;
  grow([[bx - rx, by + ry], [tx + rx, ty - ry]]);
  g.append(sv('path', { class: 'face', d: `M${bx - rx},${by} L${tx - rx},${ty} A${rx},${ry} 0 0 1 ${tx + rx},${ty} L${bx + rx},${by} A${rx},${ry} 0 0 1 ${bx - rx},${by} Z` }));
  g.append(sv('path', { class: 'back', d: `M${bx - rx},${by} A${rx},${ry} 0 0 1 ${bx + rx},${by}` }));
  g.append(sv('path', { class: 'wire', d: `M${bx - rx},${by} A${rx},${ry} 0 0 0 ${bx + rx},${by} M${bx - rx},${by} L${tx - rx},${ty} M${bx + rx},${by} L${tx + rx},${ty}` }));
  g.append(sv('ellipse', { class: 'wire', cx: tx, cy: ty, rx, ry }));
}
// The corner of a square that is farthest from the viewer in this rotation.
function farCorner(x, y, s, inset) {
  const c = [[x + inset, y + inset], [x + s - inset, y + inset], [x + s - inset, y + s - inset], [x + inset, y + s - inset]];
  return c.reduce((a, b) => depthOf(b[0], b[1]) < depthOf(a[0], a[1]) - 1e-6 ? b : a);
}
// Where a function stands: a room on the parts floor, or a cube beside the stack.
function boxOf(fn) { const L = ISO.L, G = gap(), r = L.rooms[fn], c = L.cubes[fn];
  return r ? { x: r.x, y: r.y, z: G, s: RW, h: RH } : c ? { x: c.x, y: c.y, z: G + 20 + c.dz, s: CW, h: 14 } : null; }
function processAt(p) { const r = ISO.L.rooms[p.entry]; return r ? farCorner(r.x, r.y, RW, 3) : null; }
function tileAt(t) { const r = ISO.L.rooms[t.part]; return { x: r.x + 2, y: r.y + 1 + (t.i % 4) * 14, z: 3 * gap() + Math.floor(t.i / 4) * 12 }; }
function mids(a, b) { return (a + b) / 2; }

function reg(key, kind, e) { ISO.els[key] = e; ISO.kinds[key] = kind; ISO.floorOf[key] = ISO.floorNow; return e; }
function isoEl(layer, key, kind, attrs) {
  const g = sv('g', Object.assign({ 'data-k': key, 'data-iso-kind': kind, tabindex: '-1', role: 'button' }, attrs || {}));
  layer.append(g); return reg(key, kind, g);
}
function n1(v) { return Math.round(v * 100) / 100; }

// --- A function's control skeleton: one drawing, three levels of detail ---
// Steps stand on the room's top in order, on a belt that turns at each row; the same places at every level.
function skeleton(fn) {
  if (ISO.skel[fn] !== undefined) return ISO.skel[fn];
  const b = boxOf(fn), c = CTL[fn]; let out = null;
  const steps = b && c ? c.steps.filter(s => !CONTAINERS.has(s.kind)) : [];
  if (steps.length) {
    const cols = Math.ceil(Math.sqrt(steps.length)), rows = Math.ceil(steps.length / cols), pad = b.s * 0.08, cw = (b.s - 2 * pad) / cols, ch = (b.s - 2 * pad) / rows, z = b.z + b.h;
    const ground = {}, at = {}, errs = {}, outs = {};
    steps.forEach((s, i) => { const row = Math.floor(i / cols), c0 = i % cols, col = row % 2 ? cols - 1 - c0 : c0;
      ground[s.id] = [b.x + pad + (col + 0.5) * cw, b.y + pad + (row + 0.5) * ch]; at[s.id] = P(ground[s.id][0], ground[s.id][1], z); });
    for (const e of c.ends || []) { const into = e.kind === 'try' || e.kind === 'panic' ? errs : outs; into[e.step] = (into[e.step] || 0) + 1; }
    out = { b, steps, ground, at, errs, outs, z, cell: Math.min(cw, ch), size: Math.min(Math.min(cw, ch) * 0.27, b.s * 0.1), start: P(b.x, ground[steps[0].id][1], z) };
  }
  ISO.skel[fn] = out; return out;
}
function markOf(s) { return s.kind === 'loop' ? 'ring' : s.kind === 'if' || s.kind === 'match' || (s.kind === 'let' && (s.children || []).length) ? 'diamond' : s.kind === 'return' || s.kind === 'end' ? 'outlet' : 'box'; }
function markPath(mark, x, y, s) {
  const p = (dx, dy) => n1(x + dx * s) + ',' + n1(y + dy * s);
  if (mark === 'ring') return `M${p(-1.25, 0)}a${n1(1.25 * s)},${n1(0.9 * s)} 0 1 0 ${n1(2.5 * s)},0a${n1(1.25 * s)},${n1(0.9 * s)} 0 1 0 ${n1(-2.5 * s)},0Z`;
  if (mark === 'diamond') return `M${p(0, -1.2)}L${p(1.3, 0)}L${p(0, 1.2)}L${p(-1.3, 0)}Z`;
  if (mark === 'outlet') return `M${p(-1, -0.75)}L${p(1, -0.75)}L${p(0, 0.95)}Z`;
  return `M${p(-0.95, -0.6)}L${p(0.95, -0.6)}L${p(0.95, 0.6)}L${p(-0.95, 0.6)}Z`;
}
function errPath(x, y, s, n) { let d = ''; for (let i = 0; i < n; i++) d += `M${n1(x + s * 0.9)},${n1(y - s * (0.2 + 0.55 * i))}l${n1(s * 1.3)},${n1(-s * 0.8)}`; return d; }
function dotsPath(x, y, s, n) { let d = ''; const r = n1(s * 0.24); for (let i = 0; i < n; i++) { const cx = x + s * (-0.9 + 0.62 * (i % 4)), cy = y + s * (1.55 + 0.6 * Math.floor(i / 4)); d += `M${n1(cx - r)},${n1(cy)}a${r},${r} 0 1 0 ${n1(2 * r)},0a${r},${r} 0 1 0 ${n1(-2 * r)},0Z`; } return d; }
function circuitPath(fn, sk, s) {
  // The loop's circuit: a dashed line around the steps inside it, and a tick where it leaves.
  const inner = [], byId = {}; for (const t of CTL[fn].steps) byId[t.id] = t;
  const walk = (id) => { const t = byId[id]; if (!t) return; if (sk.ground[id] && id !== s.id) inner.push(sk.ground[id]); for (const c of t.children || []) walk(c); }; walk(s.id);
  const [x, y] = sk.at[s.id], z = sk.size; let d = `M${n1(x + z * 1.3)},${n1(y + z * 0.2)}l${n1(z * 1.3)},${n1(z * 0.75)}`;
  if (inner.length) { const xs = inner.map(p => p[0]), ys = inner.map(p => p[1]), pad = sk.cell * 0.44, x0 = Math.min(...xs) - pad, x1 = Math.max(...xs) + pad, y0 = Math.min(...ys) - pad, y1 = Math.max(...ys) + pad;
    d += pathOf([[x0, y0], [x1, y0], [x1, y1], [x0, y1]].map(p => P(p[0], p[1], sk.z)), true); }
  return d;
}
// The door on a wall that faces the viewer: this function does IO.
function doorPath(b) {
  const c = [[b.x, b.y], [b.x + b.s, b.y], [b.x + b.s, b.y + b.s], [b.x, b.y + b.s]], near = c.reduce((p, q, i) => depthOf(q[0], q[1]) > depthOf(c[p][0], c[p][1]) + 1e-6 ? i : p, 0);
  const a = c[near], e = c[(near + 1) % 4], on = (t, z) => P(a[0] + (e[0] - a[0]) * t, a[1] + (e[1] - a[1]) * t, b.z + z);
  return pathOf([on(0.4, 0), on(0.4, b.h * 0.7), on(0.6, b.h * 0.7), on(0.6, 0)], true);
}
// What a room draws, counted: every mark that isn't an end is a step. The strip under the selection says these numbers.
function drawnIn(fn) {
  const sk = skeleton(fn), n = { steps: 0, ends: 0, calls: 0, exits: 0 }; if (!sk) return null;
  for (const s of sk.steps) { if (markOf(s) === 'outlet') n.ends++; else { n.steps++; if (sk.outs[s.id]) n.ends++; } n.calls += (s.calls || []).length; n.exits += sk.errs[s.id] || 0; }
  return n;
}
function drawnWords(fn) {
  const n = drawnIn(fn); if (!n) return 'NO BODY READ'; const say = (k, one, many) => k + ' ' + (k === 1 ? one : many);
  return [say(n.steps, 'STEP', 'STEPS'), say(n.ends, 'END', 'ENDS'), say(n.calls, 'CALL', 'CALLS'), ...(n.exits ? [say(n.exits, 'ERROR EXIT', 'ERROR EXITS')] : [])].join(' · ');
}
// Far: the silhouette. Steps, loops, branches, ends, `?` and panic exits, and the IO door.
function silhouette(layer, fn) {
  const sk = skeleton(fn), b = boxOf(fn), io = doesIO(fn);
  const g = sv('g', { class: 'sk', 'data-iso-kind': 'silhouette', 'data-fn': fn }); layer.append(g);
  ISO.sil[fn] = g;
  if (io) g.append(sv('path', { class: 'door', d: doorPath(b) }));
  if (!sk) { const p = [[0.3, 0.3], [0.7, 0.3], [0.7, 0.7], [0.3, 0.7]].map(q => P(b.x + q[0] * b.s, b.y + q[1] * b.s, b.z + b.h)); g.append(sv('path', { class: 'nobody', d: pathOf(p, true) })); return; }
  const d = { plain: '', open: '', opaque: '', out: '', errx: '' }, count = { steps: sk.steps.length, loops: 0, branches: 0, ends: 0, exits: 0 };
  for (const s of sk.steps) {
    const [x, y] = sk.at[s.id], m = markOf(s);
    if (m === 'ring') count.loops++; if (m === 'diamond') count.branches++;
    if (m === 'outlet') d.out += markPath(m, x, y, sk.size); else d[s.kind === 'opaque' ? 'opaque' : m === 'box' ? 'plain' : 'open'] += markPath(m, x, y, sk.size);
    // An end on a step that is not itself an end: a small outlet under it.
    if (m !== 'outlet' && sk.outs[s.id]) d.out += markPath('outlet', x, y + sk.size * 1.7, sk.size * 0.6);
    count.ends += sk.outs[s.id] || 0;
    if (sk.errs[s.id]) { d.errx += errPath(x, y, sk.size, sk.errs[s.id]); count.exits += sk.errs[s.id]; }
  }
  for (const [k, v] of Object.entries(count)) g.setAttribute('data-' + k, v);
  g.setAttribute('data-io', io ? 1 : 0);
  g.append(sv('path', { class: 'belt', d: pathOf([sk.start, ...sk.steps.map(s => sk.at[s.id])]) }));
  for (const k of ['plain', 'open', 'opaque', 'out', 'errx']) if (d[k]) g.append(sv('path', { class: k, d: d[k] }));
}
// Middle: what the miniature adds to the silhouette. A dot per call, each loop's circuit and exit tick.
function miniature(layer, fn) {
  const sk = skeleton(fn); if (!sk) return;
  const g = sv('g', { class: 'sk', 'data-iso-kind': 'miniature', 'data-fn': fn }); let dots = '', circuit = '', calls = 0;
  for (const s of sk.steps) { const n = (s.calls || []).length; if (n) { dots += dotsPath(sk.at[s.id][0], sk.at[s.id][1], sk.size, n); calls += n; } if (s.kind === 'loop') circuit += circuitPath(fn, sk, s); }
  g.setAttribute('data-calls', calls);
  if (circuit) g.append(sv('path', { class: 'circuit', d: circuit }));
  if (dots) g.append(sv('path', { class: 'dots', d: dots }));
  layer.append(g); ISO.mini[fn] = g;
}

// --- Build: the static picture for the current file, rotation and spread ---
function isoBuild() {
  const svg = $('isosvg'); if (!svg || !D) return;
  ISO.L = isoLayout(); const L = ISO.L, G = gap(), PHT = pillarH();
  Object.assign(ISO, { els: {}, kinds: {}, floorOf: {}, skel: {}, sil: {}, mini: {}, mid: null, midIn: false, inIn: false, detail: null, opened: {}, lvl: '', stale: new Set(), marks: { lit: new Set(), hl: new Set(), sel: null }, steps: {}, insideFor: null, bb: [Infinity, Infinity, -Infinity, -Infinity], measuring: true });
  const world = $('isoworld'); world.replaceChildren();
  const floorEls = {}, slots = {};
  const fl = (name) => { const g = sv('g', { 'data-floor': name }); world.append(g); floorEls[name] = g; ISO.floorNow = name; return g; };
  const slot = (parent, name) => { slots[name] = sv('g'); slots[name].dataset.slot = name; parent.append(slots[name]); };
  const plate = (parent, name, e, z, h) => { const g = isoEl(parent, name === 'slab' ? 'SYS' : 'floor:' + name, name === 'slab' ? 'slab' : 'floor', { class: 'plate' + (name === 'foundation' ? ' zone' : ''), 'aria-label': name === 'slab' ? 'the system ' + D.project.title : FLOOR_FULL[name] }); boxShape(g, e.x0, e.y0, z, e.x1 - e.x0, e.y1 - e.y0, h); };
  // Foundation: a pillar per function (proof status), standing under it, and the basement machines (what the project stands on).
  const fnd = fl('foundation'), baseZ = floorZ('foundation');
  plate(fnd, 'foundation', L.ext.foundation, baseZ, 0);
  const statusFact = {}; for (const f of D.signals.facts) if (f.kind === 'status' && f.subject) statusFact[f.subject] = f.id;
  ISO.statusFact = statusFact;
  slot(fnd, 'pillars');
  slot(fnd, 'libpipes');
  for (const m of L.machines.slice().sort((a, b) => depthOf(a.x, a.y) - depthOf(b.x, b.y))) {
    const g = isoEl(fnd, 'machine:' + m.name, 'machine', { class: 'machine ' + m.origin + ' st-' + leafStatus(m), 'aria-label': titleOf('machine:' + m.name) });
    if (m.origin === 'library') drumShape(g, m.x, m.y, baseZ, 13, 18); else boxShape(g, m.x - 12, m.y - 12, baseZ, 24, 24, 18);
  }
  // The slab: the system.
  const slab = fl('slab'), e = L.ext.slab;
  plate(slab, 'slab', e, -SLAB, SLAB);
  let gd = '';
  for (let x = Math.ceil(e.x0 / 40) * 40; x <= e.x1; x += 40) gd += pathOf([P(x, e.y0, 0), P(x, e.y1, 0)]);
  for (let y = Math.ceil(e.y0 / 40) * 40; y <= e.y1; y += 40) gd += pathOf([P(e.x0, y, 0), P(e.x1, y, 0)]);
  slab.append(sv('path', { class: 'grid', d: gd }));
  // Parts: the floor plate, crate and module zones, pipes and ghosts, rooms with their skeletons.
  const parts = fl('parts');
  plate(parts, 'parts', L.ext.parts, G, 0);
  slot(parts, 'zones');
  if (L.blocks) {
    slot(parts, 'blocks'); ISO.blocks = sv('g'); const at = {}; for (const c of L.crates) at[c.name] = c;
    let d = {}; for (const x of L.crossed) { const a = at[x.from], b = at[x.to], ax = a.x + a.w / 2, ay = a.y + a.d / 2, bx = b.x + b.w / 2, by = b.y + b.d / 2; d[x.key] = pathOf([P(ax, ay, G + 1), P(bx, ay, G + 1), P(bx, by, G + 1)]); }
    for (const x of L.crossed) { const e = sv('path', { class: 'pipe', d: d[x.key], 'data-iso-kind': 'crossing', 'data-pipe': x.key }); ISO.blocks.append(e); reg('crossing:' + x.key, 'crossing', e); }
    for (const c of L.crates.slice().sort((p, q) => depthOf(p.x + p.w / 2, p.y + p.d / 2) - depthOf(q.x + q.w / 2, q.y + q.d / 2)))
      boxShape(isoEl(ISO.blocks, 'block:' + c.name, 'block', { class: 'room block st-' + crateStatus(c.name), 'aria-label': titleOf('block:' + c.name) }), c.x + 4, c.y + 4, G, c.w - 8, c.d - 8, RH);
    // Code outside the project that its functions call: a box (a crate) or a drum (a library crate), outlined by its status.
    for (const o of L.outside) for (const from of o.from) { const a = at[from]; if (!a) continue; const ax = a.x + a.w / 2, ay = a.y + a.d / 2, bx = o.x + o.w / 2, by = o.y + o.d / 2;
      const e = sv('path', { class: 'pipe outpipe', d: pathOf([P(ax, ay, G + 1), P(bx, ay, G + 1), P(bx, by, G + 1)]), 'data-iso-kind': 'outpipe', 'data-pipe': from + '>' + o.crate }); ISO.blocks.append(e); reg('outpipe:' + from + '>' + o.crate, 'outpipe', e); }
    for (const o of L.outside) { ISO.kinds['outside:' + o.crate] = 'outside';
      const g = isoEl(ISO.blocks, 'outside:' + o.crate, 'outside', { class: 'machine outside ' + o.origin + ' st-' + leafStatus(o), 'aria-label': titleOf('outside:' + o.crate), 'data-fact': o.status });
      if (o.origin === 'library') drumShape(g, o.x + o.w / 2, o.y + o.d / 2, G, o.w * 0.4, RH); else boxShape(g, o.x + 4, o.y + 4, G, o.w - 8, o.d - 8, RH); }
  }
  slot(parts, 'modules'); slot(parts, 'pipes'); slot(parts, 'ghosts');
  slot(parts, 'rooms');
  slot(parts, 'minis');
  const inside = sv('g', { id: 'isoinside' }); parts.append(inside);
  // Processes: a prism above each entry room's far corner, and the shaft down to it.
  const procs = fl('processes');
  plate(procs, 'processes', L.ext.processes, 2 * G, 0);
  const shaftLayer = fl('shaft'); procs.after(shaftLayer);
  ISO.floorNow = 'processes';
  const prismFloor = sv('g', { 'data-floor': 'prisms' }); world.append(prismFloor); floorEls.prisms = prismFloor;
  slot(shaftLayer, 'shafts'); slot(prismFloor, 'prisms');
  // Promises: what the entry points guarantee, as tiles above them.
  const prom = fl('promises');
  plate(prom, 'promises', L.ext.promises, 3 * G, 0);
  slot(prom, 'tiles');
  // The keys of what is drawn later, so that selection and Tab know them before that.
  for (const c of L.crates) ISO.kinds['crate:' + c.name] = 'crate';
  for (const fn of [...L.order, ...L.unreached]) { ISO.kinds[fn] = L.rooms[fn] ? 'room' : 'cube'; ISO.kinds['pillar:' + fn] = 'pillar'; }
  for (const p of D.insights.tree.processes) if (L.rooms[p.entry]) { ISO.kinds['process:' + p.id] = 'process'; ISO.kinds['shaft:' + p.id] = 'shaft'; }
  for (const t of L.promises) ISO.kinds['promise:' + t.id] = 'promise';
  for (const c of L.crates) for (const m of c.mods) { ISO.kinds['module:' + c.name + ':' + m.name] = 'module'; }
  for (const gh of L.ghosts) ISO.kinds['ghost:' + gh.fact] = 'ghost';
  for (const p of L.pipes) ISO.kinds['pipe:' + p.key] = 'pipe';
  for (const p of L.libpipes) ISO.kinds['libpipe:' + p.key] = 'libpipe';
  ISO.floorEls = floorEls; ISO.slots = slots;
  if (!L.blocks) { ISO.detail = buildDetail(null); detailOn(true); }
  else { slots.blocks.append(ISO.blocks); if (!L.crates.some(c => c.name === ISO.open)) ISO.open = crateOf(selKey()) || L.crates[0].name; }
  isoStoryOrder();
  ISO.measuring = false; ISO.ready = true;
  applyFloors();
}
// Whether a function's room can be in the picture: in a workspace drawn as blocks, only the open crate has rooms.
function inCrate(fn, only) { return !only || FUNS[fn].crate === only; }
function openFns() { const L = ISO.L; if (!L.blocks) return [...L.order, ...L.unreached]; if (!ISO.midIn) return []; if (ISO.fnsFor !== ISO.open || ISO.fnsL !== L) { ISO.fnsFor = ISO.open; ISO.fnsL = L; ISO.fns = [...L.order, ...L.unreached].filter(fn => FUNS[fn].crate === ISO.open); } return ISO.fns; }
// The rooms with their silhouettes, the pillars under them, and the processes and promises above them: of the whole
// project, or of one crate of a workspace.
function buildDetail(only) {
  const L = ISO.L, G = gap(), baseZ = floorZ('foundation'), PHT = pillarH(), out = { pillars: sv('g'), zones: sv('g'), rooms: sv('g'), shafts: sv('g'), prisms: sv('g'), tiles: sv('g') };
  const fns = [...L.order.map(fn => [fn, 'room']), ...L.unreached.map(fn => [fn, 'cube'])].filter(([fn]) => inCrate(fn, only));
  ISO.floorNow = 'foundation';
  const pil = fns.map(([fn]) => { const b = boxOf(fn); return { fn, x: b.x + b.s / 2 - 5, y: b.y + b.s / 2 - 5 }; });
  pil.sort((a, b) => depthOf(a.x, a.y) - depthOf(b.x, b.y));
  for (const p of pil) {
    const st = statusOf(p.fn);
    const g = isoEl(out.pillars, 'pillar:' + p.fn, 'pillar', { class: 'pillar st-' + st, 'aria-label': 'proof of ' + titleOf('pillar:' + p.fn), 'data-fact': ISO.statusFact[FUNS[p.fn].item] || '' });
    if (st === 'failed') { boxShape(g, p.x, p.y, -SLAB - PHT * 0.45, 10, 10, PHT * 0.45); boxShape(g, p.x + 2, p.y + 2, baseZ, 10, 10, PHT * 0.42); }
    else boxShape(g, p.x, p.y, baseZ, 10, 10, PHT);
  }
  ISO.floorNow = 'parts';
  for (const c of L.crates) if (!only || c.name === only) boxShape(isoEl(out.zones, 'crate:' + c.name, 'crate', { class: 'zone crate', 'aria-label': 'crate ' + c.name }), c.x, c.y, G, c.w, c.d, 0);
  const placed = fns.map(([fn, kind]) => ({ fn, kind, b: boxOf(fn) }));
  placed.sort((p, q) => depthOf(p.b.x + p.b.s / 2, p.b.y + p.b.s / 2) - depthOf(q.b.x + q.b.s / 2, q.b.y + q.b.s / 2));
  for (const { fn, kind, b } of placed) {
    const g = isoEl(out.rooms, fn, kind, { class: kind + ' st-' + statusOf(fn), 'aria-label': 'function ' + FUNS[fn].name + (kind === 'cube' ? ', reached by no process' : ', status ' + (FUNS[fn].status || 'not-run')) });
    boxShape(g, b.x, b.y, b.z, b.s, b.s, b.h);
  }
  const sils = sv('g'); out.rooms.append(sils);
  for (const { fn } of placed) silhouette(sils, fn);
  ISO.floorNow = 'processes';
  for (const p of D.insights.tree.processes) {
    const at = inCrate(p.entry, only) && processAt(p); if (!at) continue;
    const up = L.promises.some(t => t.part === p.entry) ? 3 * G : 2 * G;
    const sh = sv('path', { class: 'shaft', d: pathOf([P(at[0], at[1], up), P(at[0], at[1], G + RH)]), 'data-iso-kind': 'shaft', 'data-proc': p.id });
    out.shafts.append(sh); reg('shaft:' + p.id, 'shaft', sh);
    prismShape(isoEl(out.prisms, 'process:' + p.id, 'process', { class: 'process st-' + statusOf(p.entry), 'aria-label': 'process ' + FUNS[p.entry].name }), at[0], at[1], 2 * G, 15, 14);
  }
  ISO.floorNow = 'promises';
  for (const t of L.promises) if (inCrate(t.part, only)) { const at = tileAt(t);
    boxShape(isoEl(out.tiles, 'promise:' + t.id, 'promise', { class: 'promise', 'aria-label': 'promise of ' + FUNS[t.part].name + ': ' + FEATURES[t.id].text }), at.x, at.y, at.z, RW - 4, 11, 3); }
  return out;
}
// The crate that an element belongs to, when it is one of the workspace's.
function crateOf(key) {
  if (!key) return null; const L = ISO.L, id = key.slice(key.indexOf(':') + 1); let name = null;
  if (FUNS[key]) name = FUNS[key].crate;
  else if (/^(crate|block):/.test(key)) name = id;
  else if (key.startsWith('process:')) name = PROCS[id] && FUNS[PROCS[id].entry].crate;
  else if (key.startsWith('ghost:')) { const g = L.ghosts.find(x => x.fact === id); name = g && FUNS[g.fn].crate; }
  else if (key.startsWith('machine:')) { const m = L.machines.find(x => x.name === id); name = m && FUNS[m.from] && FUNS[m.from].crate; }
  else if (key.startsWith('promise:')) name = FEATURES[id] && FUNS[FEATURES[id].part] && FUNS[FEATURES[id].part].crate;
  else if (FUNS[key.split(':')[0]]) name = FUNS[key.split(':')[0]].crate;
  return name && L.crates.some(c => c.name === name) ? name : null;
}
function crateAt(sx, sy) {
  // The crate whose ground is under a point of the screen, on the parts floor.
  const x = (sx - ISO.tx) / ISO.k, y = (sy - ISO.ty) / ISO.k, z = gap();
  for (const c of ISO.L.crates) { const q = [[c.x, c.y], [c.x + c.w, c.y], [c.x + c.w, c.y + c.d], [c.x, c.y + c.d]].map(p => P(p[0], p[1], z)); let side = 0, inside = true;
    for (let i = 0; i < 4; i++) { const a = q[i], b = q[(i + 1) % 4], t = Math.sign((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])); if (t && side && t !== side) inside = false; side = side || t; }
    if (inside) return c.name; }
  return null;
}
// A workspace's one open crate: its rooms stand in place of its block, from the middle level on.
function openCrate(name) {
  if (!ISO.L.blocks || !name || ISO.open === name) return false;
  const shown = ISO.midIn; if (shown) midOn(false); ISO.open = name; if (shown) midOn(true); return true;
}
// The middle level's own elements: built the first time they are needed, out of the document at far zoom.
function buildMid(only) {
  const L = ISO.L, G = gap(), baseZ = floorZ('foundation'), mid = { modules: sv('g'), pipes: sv('g'), ghosts: sv('g'), minis: sv('g'), libpipes: sv('g') };
  ISO.floorNow = 'parts';
  for (const c of L.crates) if (!only || c.name === only) for (const m of c.mods) boxShape(isoEl(mid.modules, 'module:' + c.name + ':' + m.name, 'module', { class: 'zone', 'aria-label': 'module ' + m.name }), m.x, m.y, G, m.w, m.d, 0);
  // Pipes run on the floor, from wall to wall: along one side of the plan, then the other.
  for (const p of L.pipes) {
    if (!inCrate(p.from, only) || !inCrate(p.to, only)) continue;
    const a = boxOf(p.from), b = boxOf(p.to), ax = a.x + a.s / 2, ay = a.y + a.s / 2, bx = b.x + b.s / 2, by = b.y + b.s / 2; let d;
    if (p.from === p.to) { const [x, y] = P(...farCorner(a.x, a.y, a.s, 0), a.z + a.h); d = `M${n1(x - 8)},${n1(y - 1)} a8,5 0 1 1 16,0`; }
    else {
      const ox = Math.sign(bx - ax), oy = Math.sign(by - ay), ea = a.s / 2 + 1, eb = b.s / 2 + 3, za = a.z + 1, zb = b.z + 1;
      const line = Math.abs(bx - ax) < 1 ? [[ax, ay + oy * ea, za], [bx, by - oy * eb, zb]] : Math.abs(by - ay) < 1 ? [[ax + ox * ea, ay, za], [bx - ox * eb, by, zb]] : [[ax + ox * ea, ay, za], [bx, ay, za], [bx, by - oy * eb, zb]];
      d = pathOf(line.map(q => P(q[0], q[1], q[2])));
    }
    const el = sv('path', { class: p.after ? 'pipe after' : 'pipe', d, 'data-iso-kind': 'pipe', 'data-pipe': p.key, 'marker-end': 'url(#isoarr)' });
    mid.pipes.append(el); reg('pipe:' + p.key, 'pipe', el);
  }
  // Ghosts hover outside the two walls that face away, level with the room's top, so they never cover its skeleton.
  for (const gh of L.ghosts) {
    if (!inCrate(gh.fn, only)) continue;
    const p = ghostAt(gh), g = { append(x) { this.d = (this.d || '') + (x.getAttribute('class') === 'wire' ? x.getAttribute('d') : ''); } };
    boxShape(g, p[0], p[1], p[2], 8, 8, 8);
    const el = sv('path', { class: 'ghost', d: g.d, 'data-k': 'ghost:' + gh.fact, 'data-iso-kind': 'ghost', tabindex: '-1', role: 'button', 'aria-label': (gh.kind === 'ambiguous' ? 'ambiguous call in ' : 'opaque step in ') + FUNS[gh.fn].name, 'data-fact': gh.fact });
    mid.ghosts.append(el); reg('ghost:' + gh.fact, 'ghost', el);
  }
  // Where the open crate's rooms call into another crate, or are called from one: a line between the room and that crate's block.
  if (only) { const at = {}, seen = new Set(); for (const c of L.crates) at[c.name] = c;
    for (const p of L.pipes) { const out = FUNS[p.from].crate === only, into = FUNS[p.to].crate === only; if (out === into) continue;
      const fn = out ? p.from : p.to, c = at[FUNS[out ? p.to : p.from].crate], key = out ? fn + '>' + c.name : c.name + '>' + fn; if (seen.has(key)) continue; seen.add(key);
      const b = boxOf(fn), x = b.x + b.s / 2, y = b.y + b.s / 2, cx = c.x + c.w / 2, cy = c.y + c.d / 2, z = b.z + 1, line = [[x, y], [cx, y], [cx, cy]].map(q => P(q[0], q[1], z));
      const el = sv('path', { class: 'pipe way', d: pathOf(out ? line : line.reverse()), 'data-iso-kind': 'way', 'data-pipe': key }); mid.pipes.append(el); ISO.kinds['way:' + key] = 'way'; reg('way:' + key, 'way', el); } }
  for (const fn of [...L.order, ...L.unreached]) if (inCrate(fn, only)) miniature(mid.minis, fn);
  ISO.floorNow = 'foundation';
  const machineOf = {}; for (const m of L.machines) machineOf[m.name] = m;
  for (const p of L.libpipes) {
    if (!inCrate(p.from, only)) continue;
    const b = boxOf(p.from), m = machineOf[p.name], x = b.x + b.s / 2 + 9, y = b.y + b.s / 2 + 9;
    const el = sv('path', { class: 'libpipe', d: pathOf([P(x, y, b.z), P(x, y, baseZ + 8), P(m.x, y, baseZ + 8), P(m.x, m.y - 14, baseZ + 8)]), 'data-iso-kind': 'libpipe', 'data-pipe': p.key });
    mid.libpipes.append(el); reg('libpipe:' + p.key, 'libpipe', el);
  }
  return mid;
}
function repaint() { for (const k of [...ISO.marks.lit, ...ISO.marks.hl, ISO.marks.sel]) if (k) paintMarks(k); }
function ghostAt(gh) {
  const b = boxOf(gh.fn), n = Math.floor((b.s + 2) / 11), layer = Math.floor(gh.i / (2 * n)), i = gh.i % (2 * n), far = farCorner(b.x, b.y, b.s, 0);
  const sx = far[0] === b.x ? 1 : -1, sy = far[1] === b.y ? 1 : -1, along = 2 + (i >> 1) * 11, off = 4;
  // Alternate the two far walls, starting at the far corner.
  const x = i % 2 ? (sx > 0 ? b.x - off - 8 : b.x + b.s + off) : (sx > 0 ? b.x + along : b.x + b.s - along - 8);
  const y = i % 2 ? (sy > 0 ? b.y + along : b.y + b.s - along - 8) : (sy > 0 ? b.y - off - 8 : b.y + b.s + off);
  return [x, y, b.z + b.h - 6 + layer * 11];
}
function detailOn(on) {
  if (ISO.inIn === on) return; ISO.inIn = on;
  for (const [name, g] of Object.entries(ISO.detail || {})) if (on) ISO.slots[name].append(g); else g.remove();
}
function midOn(on) {
  const blocks = ISO.L.blocks; if (ISO.midIn === on) return;
  let fresh = false;
  if (on && blocks) { let c = ISO.opened[ISO.open]; if (!c) { c = ISO.opened[ISO.open] = { detail: buildDetail(ISO.open), mid: buildMid(ISO.open) }; fresh = true; } ISO.detail = c.detail; ISO.mid = c.mid; }
  else if (on && !ISO.mid) { ISO.mid = buildMid(null); fresh = true; }
  if (blocks) { detailOn(on); const b = ISO.els['block:' + ISO.open]; if (b) b.style.display = on ? 'none' : ''; }
  ISO.midIn = on;
  for (const [name, g] of Object.entries(ISO.mid || {})) if (on) ISO.slots[name].append(g); else g.remove();
  if (fresh) repaint();
}

// Keyboard order follows the story: the system, its promises, then each process and its parts in call order.
function isoStoryOrder() {
  const L = ISO.L, set = new Set(['SYS']), add = (k) => { if (ISO.kinds[k]) set.add(k); }, ghosts = {}, machines = {};
  for (const gh of L.ghosts) (ghosts[gh.fn] = ghosts[gh.fn] || []).push('ghost:' + gh.fact);
  for (const m of L.machines) (machines[m.from] = machines[m.from] || []).push('machine:' + m.name);
  for (const t of L.promises) add('promise:' + t.id);
  const partStuff = (fn) => { add(fn); (ghosts[fn] || []).forEach(add); add('pillar:' + fn); (machines[fn] || []).forEach(add); };
  for (const p of D.insights.tree.processes) { add('process:' + p.id); p.parts.forEach(partStuff); }
  [...L.order, ...L.unreached].forEach(partStuff);
  for (const [k, kind] of Object.entries(ISO.kinds)) if (!['pipe', 'libpipe', 'shaft', 'crossing', 'outpipe', 'way'].includes(kind)) set.add(k);
  ISO.list = [...set];
}
// What Tab walks now: the elements in the document, the selected room followed by its steps and its notes.
function tabList() {
  const own = [...Object.keys(ISO.steps).filter(k => ISO.els[k]), ...ISO.notes.map(n => n.key)], out = [];
  for (const k of ISO.list) { if (ISO.els[k] && ISO.els[k].isConnected && floorShown(ISO.floorOf[k])) out.push(k); if (k === state.fn) out.push(...own.filter(x => ISO.els[x] && ISO.els[x].isConnected)); }
  return out;
}
function floorShown(name) { return ISO.only === 'all' || ISO.only === name; }
function applyFloors() {
  for (const [name, g] of Object.entries(ISO.floorEls || {})) g.style.display = floorShown(name === 'prisms' ? 'processes' : name) ? '' : 'none';
  flushStale();
}

// --- Camera: pan and zoom by one transform on the world; levels of detail by what is in the document ---
function isoSize() { const r = $('isosvg').getBoundingClientRect(), up = scaleUp(); ISO.W = Math.max(50, r.width / up); ISO.H = Math.max(50, r.height / up); $('isosvg').setAttribute('viewBox', `0 0 ${ISO.W} ${ISO.H}`); }
function isoFit() {
  if (!ISO.ready) return; isoSize();
  const [x0, y0, x1, y1] = ISO.bb, mx = 20, top = 24, bottom = 18;
  const k = Math.min((ISO.W - 2 * mx) / (x1 - x0), (ISO.H - top - bottom) / (y1 - y0));
  ISO.kFit = k; ISO.k = k; if (ISO.L.blocks) ISO.midAt = Math.max(1.05, Math.min(MIDDLE_AT, ...ISO.L.crates.map(c => frameOpen(c.name)[0] / k * 0.98))); ISO.tx = ISO.W / 2 - (x0 + x1) / 2 * k; ISO.ty = top + (ISO.H - top - bottom) / 2 - (y0 + y1) / 2 * k;
  isoCamera(true);
}
function isoLevel() { const rel = ISO.k / ISO.kFit; return { name: rel >= NEAR_AT && RW * ISO.k >= NEAR_ROOM ? 'near' : rel >= (ISO.L.blocks ? ISO.midAt : MIDDLE_AT) ? 'middle' : 'far' }; }
// Go to a level's default view: the whole building, or the selection at the middle or near scale, clear of the notes.
function isoGo(level) {
  if (!ISO.ready) return; if (level === 'far') return isoFit();
  isoSize(); const key = selKey() || 'SYS', f = footOf(key); if (!f) return;
  const nearK = Math.min((ISO.W - 56) / (2 * RW * C30), ISO.H * 0.6 / (RW + RH));
  if (level === 'middle' && ISO.L.blocks) { openCrate(crateOf(key)); const [k, x, y, c] = frameOpen(ISO.open); ISO.k = Math.max(k, ISO.kFit * ISO.midAt * 1.001); ISO.tx = x - c[0] * ISO.k; ISO.ty = y - c[1] * ISO.k; return isoCamera(true); }
  if (level === 'middle') { [ISO.k, ISO.tx, ISO.ty] = frameMiddle(key); return isoCamera(true); }
  ISO.k = Math.max(nearK, NEAR_ROOM / RW + 0.01, ISO.kFit * (NEAR_AT + 0.01));
  ISO.tx = ISO.W / 2 - f.c[0] * ISO.k; ISO.ty = ISO.H * 0.62 - f.c[1] * ISO.k;
  isoCamera(true);
  // Near: when the notes would hang over the room's top, move it below them, a little smaller if it must be.
  if (level === 'near' && ISO.notes.length) {
    const half = (RW + RH) / 2, top = ISO.noteBottom + 8 - Math.max(0, ISO.notes[0].x - 10 - ISO.W / 2) * S30 / C30;
    if (top <= ISO.H * 0.62 - half * ISO.k) return;
    ISO.k = Math.max(NEAR_ROOM / RW + 0.01, ISO.kFit * (NEAR_AT + 0.01), Math.min(ISO.k, (ISO.H - 48 - top) / (2 * half)));
    ISO.tx = ISO.W / 2 - f.c[0] * ISO.k; ISO.ty = top + half * ISO.k - f.c[1] * ISO.k; isoCamera(true);
  }
}
// The rooms on the selected path: from the process's entry down to the selection, and what the selection calls.
function pathRooms(key) {
  const proc = PROCS[state.process], out = new Set(); if (!FUNS[key]) return []; out.add(key);
  if (proc && proc.parts.includes(key)) {
    const prev = { [proc.entry]: null }, queue = [proc.entry];
    while (queue.length) { const a = queue.shift(); if (a === key) break; for (const e of proc.edges) if (e.from === a && !(e.to in prev)) { prev[e.to] = a; queue.push(e.to); } }
    for (let a = prev[key] === undefined ? null : key; a; a = prev[a]) out.add(a);
    for (const e of proc.edges) if (e.from === key) out.add(e.to);
  }
  return [...out].filter(fn => boxOf(fn));
}
// A workspace's middle view: the open crate as large as the pane allows beside the notes, still at the middle level.
function frameOpen(name) {
  const f = footOf('crate:' + name), free = ISO.W - noteW() - 14, top = 40, h = ISO.H - top - 60;
  const k = Math.min((free - 40) / (2 * f.rx), h / (2 * f.ry + RH), 2.5); return [Math.max(k, ISO.kFit * 1.06), free / 2, top + h / 2, f.c];
}
// The middle level's default view. Of a fixed grid of places at three scales, the first best one: no room of the selected
// path is cut by the pane's edge; as few of them as possible are outside or under the notes; the parts floor's name is in
// view; as much of the building as possible is inside; and the selection is near the middle of what the notes leave.
function frameMiddle(key) {
  const f = footOf(key), rooms = pathRooms(key).map(footOf), [bx0, by0, bx1, by1] = ISO.bb, M = 6, free = ISO.W - (FUNS[key] ? noteW() + 14 : 0);
  const e = ISO.L.ext.parts, floorY = [[e.x0, e.y0], [e.x1, e.y0], [e.x1, e.y1], [e.x0, e.y1]].map(c => P(c[0], c[1], gap())).reduce((a, b) => a[0] < b[0] ? a : b)[1];
  let best = null;
  for (const rel of [MIDDLE, (MIDDLE + MIDDLE_AT) / 2, MIDDLE_AT + 0.01]) {
    const k = ISO.kFit * rel, tx0 = M - bx0 * k, tx1 = ISO.W - M - bx1 * k, ty0 = M - by0 * k, ty1 = ISO.H - M - by1 * k, N = 16;
    for (let i = 0; i <= N; i++) for (let j = 0; j <= N; j++) {
      const tx = tx0 + (tx1 - tx0) * i / N, ty = ty0 + (ty1 - ty0) * j / N; let cut = 0, out = 0, under = 0;
      for (const r of rooms) { const x = r.c[0] * k + tx, y = r.c[1] * k + ty, rx = r.rx * k, ry = r.ry * k;
        const inside = x - rx >= M && x + rx <= ISO.W - M && y - ry >= M && y + ry <= ISO.H - M, away = x + rx <= 0 || x - rx >= ISO.W || y + ry <= 0 || y - ry >= ISO.H;
        if (!inside) { if (away) out++; else cut++; } else if (x + rx > free) under++; }
      const x = f.c[0] * k + tx, y = f.c[1] * k + ty, own = x - f.rx * k >= M && x + f.rx * k <= ISO.W - M && y - f.ry * k >= M && y + f.ry * k <= ISO.H - M ? 0 : 1, name = floorY * k + ty, lost = name < 20 || name > ISO.H - 20 ? 1 : 0;
      const w = bx1 * k - bx0 * k, h = by1 * k - by0 * k, spill = Math.max(0, M - bx0 * k - tx) + Math.max(0, bx1 * k + tx - ISO.W + M) + Math.max(0, M - by0 * k - ty) + Math.max(0, by1 * k + ty - ISO.H + M) - Math.max(0, w - ISO.W + 2 * M) - Math.max(0, h - ISO.H + 2 * M);
      const score = [own, cut, out, under, lost, Math.round(spill), Math.round(Math.abs(x - free / 2) + Math.abs(y - ISO.H * 0.55))];
      let less = !best; if (best) for (let n = 0; n < score.length; n++) if (score[n] !== best.score[n]) { less = score[n] < best.score[n]; break; }
      if (less) best = { score, at: [k, tx, ty] };
    }
    if (best.score[0] + best.score[1] + best.score[2] === 0) break;
  }
  return best.at;
}
function isoCamera(force) {
  const world = $('isoworld'); if (!world || !ISO.ready) return;
  world.style.transform = `translate(${n1(ISO.tx)}px,${n1(ISO.ty)}px) scale(${ISO.k})`;
  const name = isoLevel().name, pan = !force && ISO.placed && ISO.placed.k === ISO.k && name === ISO.lvl;
  if (name !== ISO.lvl) { ISO.lvl = name; $('isosvg').classList.toggle('near', name === 'near'); midOn(name !== 'far'); isoMarks(); isoInside(); isoNotes(); }
  if (ISO.stale.size) flushStale();
  if (!pan) $('isolvl').textContent = name + ' · ×' + (ISO.k / ISO.kFit).toFixed(1);
  $('isomarker').classList.remove('move'); placeMarker();
  if (pan) {
    // Labels move with the picture; they are placed again, for the new view, when the pan rests.
    $('isolabels').setAttribute('transform', `translate(${n1(ISO.tx - ISO.placed.tx)},${n1(ISO.ty - ISO.placed.ty)})`);
    isoReticle(); clearTimeout(ISO.timer); ISO.timer = setTimeout(isoPlace, 120);
  } else isoPlace();
}
function zoomAt(f, sx, sy, aimed) {
  const from = isoLevel().name;
  const k = Math.max(ISO.kFit * 0.4, Math.min(Math.max(ISO.kFit * 40, 14), ISO.k * f));
  ISO.tx = sx - (sx - ISO.tx) * (k / ISO.k); ISO.ty = sy - (sy - ISO.ty) * (k / ISO.k); ISO.k = k;
  // Zooming into a crate's block opens that crate.
  if (aimed && ISO.L.blocks && from === 'far' && isoLevel().name !== 'far') openCrate(crateAt(sx, sy));
  isoCamera();
}
function placeMarker() { const t = ISO.markerAt, m = $('isomarker'); if (!t || !m) return; const [x, y] = toScreen(t); m.style.transform = `translate(${n1(x)}px,${n1(y - 10)}px)`; }
function toScreen(p) { return [p[0] * ISO.k + ISO.tx, p[1] * ISO.k + ISO.ty]; }

// An element's place in the picture: its center `c` and half sizes `rx`, `ry`, in world units.
function footOf(key) {
  const L = ISO.L, G = gap(); if (!L || !key) return null;
  const box = (x, y, z, w, d, h) => { const c = P(x + w / 2, y + d / 2, z + h / 2); return { c, rx: (w + d) / 2 * C30, ry: (w + d) / 4 + h / 2 }; };
  if (FUNS[key]) { const b = boxOf(key); return b && box(b.x, b.y, b.z, b.s, b.s, b.h); }
  const id = key.slice(key.indexOf(':') + 1);
  if (key === 'SYS') { const e = L.ext.slab; return { c: P((e.x0 + e.x1) / 2, (e.y0 + e.y1) / 2, 0), rx: 14, ry: 8 }; }
  if (key.startsWith('process:')) { const p = D.insights.tree.processes.find(x => x.id === id), at = p && processAt(p); return at && { c: P(at[0], at[1], 2 * G + 7), rx: 19, ry: 17 }; }
  if (key.startsWith('block:')) { const c = L.crates.find(x => x.name === id); return c && box(c.x + 4, c.y + 4, G, c.w - 8, c.d - 8, RH); }
  if (key.startsWith('outside:')) { const o = L.outside.find(x => x.crate === id); return o && box(o.x + 4, o.y + 4, G, o.w - 8, o.d - 8, RH); }
  if (key.startsWith('crate:')) { const c = L.crates.find(x => x.name === id); return c && { ...box(c.x, c.y, G, c.w, c.d, 0), wide: true }; }
  if (key.startsWith('module:')) { for (const c of L.crates) for (const m of c.mods) if (id === c.name + ':' + m.name) return { ...box(m.x, m.y, G, m.w, m.d, 0), wide: true }; return null; }
  if (key.startsWith('floor:')) { const e = L.ext[id]; return e && { ...box(e.x0, e.y0, floorZ(id), e.x1 - e.x0, e.y1 - e.y0, 0), wide: true }; }
  if (key.startsWith('pillar:')) { const b = boxOf(id); return b && box(b.x + b.s / 2 - 5, b.y + b.s / 2 - 5, floorZ('foundation'), 10, 10, pillarH()); }
  if (key.startsWith('machine:')) { const m = L.machines.find(x => x.name === id); return m && box(m.x - 13, m.y - 13, floorZ('foundation'), 26, 26, 18); }
  if (key.startsWith('promise:')) { const t = L.promises.find(x => x.id === id); if (!t) return null; const a = tileAt(t); return box(a.x, a.y, a.z, RW - 4, 11, 3); }
  if (key.startsWith('ghost:')) { const gh = L.ghosts.find(x => x.fact === id); if (!gh) return null; const p = ghostAt(gh); return box(p[0], p[1], p[2], 8, 8, 8); }
  return null;
}
function anchorOf(key) { if (ISO.steps[key]) return ISO.steps[key].p; const f = footOf(key); return f ? f.c : null; }
function selKey() { return isoKeyOf(state.nodeSel) || state.part; }
function onScreen(key) { const f = footOf(key); if (!f) return true; const [x, y] = toScreen(f.c), rx = f.rx * ISO.k, ry = f.ry * ISO.k; return x + rx > 0 && x - rx < ISO.W && y + ry > 0 && y - ry < ISO.H; }
function ensureVisible(key) {
  const a = anchorOf(key); if (!a) return;
  const [x, y] = toScreen(a), m = 40, notes = ISO.lvl !== 'far' && ISO.notes.length;
  if (x < m || x > ISO.W - m || y < m || y > ISO.H - m || (notes && x > ISO.W - noteW() - 20 && y < ISO.noteBottom + 10)) {
    ISO.tx += (notes ? (ISO.W - noteW() - 14) / 2 : ISO.W / 2) - x; ISO.ty += ISO.H * 0.58 - y; isoCamera(true); }
}

// --- Selection: only the elements whose state changes are touched ---
function paintMarks(key) {
  const e = ISO.els[key]; if (!e) return;
  if (e.isConnected && (!floorShown(ISO.floorOf[key]) || !onScreen(key))) { ISO.stale.add(key); return; }
  ISO.stale.delete(key); const m = ISO.marks;
  e.classList.toggle('lit', m.lit.has(key)); e.classList.toggle('hl', m.hl.has(key)); e.classList.toggle('sel', m.sel === key);
}
function flushStale() { for (const key of [...ISO.stale]) paintMarks(key); }
function isoMarks() {
  const L = ISO.L, hl = highlighted(), proc = PROCS[state.process], lit = new Set(), hot = new Set();
  if (proc) {
    if (ISO.litFor !== proc.id || ISO.litL !== L) {
      const s = ISO.litSet = new Set(['process:' + proc.id, 'shaft:' + proc.id]), parts = new Set(proc.parts); ISO.litFor = proc.id; ISO.litL = L;
      for (const f of proc.parts) { s.add(f); s.add('pillar:' + f); if (L.blocks) s.add('block:' + FUNS[f].crate); }
      for (const e of proc.edges || []) { s.add('pipe:' + e.from + '>' + e.to); if (L.blocks && FUNS[e.from] && FUNS[e.to]) { const a = FUNS[e.from].crate, b = FUNS[e.to].crate; s.add('crossing:' + a + '>' + b); s.add('way:' + e.from + '>' + b); s.add('way:' + a + '>' + e.to); } }
      for (const o of L.outside) for (const f of o.callers || []) if (parts.has(f)) { s.add('outside:' + o.crate); s.add('outpipe:' + FUNS[f].crate + '>' + o.crate); }
      for (const l of proc.leaves || []) { s.add('machine:' + l.name); s.add('libpipe:' + l.from + '>' + l.name); }
      for (const t of L.promises) if (t.part === proc.entry) s.add('promise:' + t.id);
      for (const gh of L.ghosts) if (parts.has(gh.fn)) s.add('ghost:' + gh.fact);
    }
    for (const k of ISO.litSet) lit.add(k);
  }
  let sel = selKey();
  // At far zoom a ghost is not drawn: its room stands for it.
  if (sel && sel.startsWith('ghost:') && !ISO.midIn) sel = L.ghosts.find(g => 'ghost:' + g.fact === sel).fn;
  for (const n of hl.nodes) if (ISO.kinds[n] && n !== sel) { hot.add(n); if (L.blocks && n.startsWith('crate:')) hot.add('block:' + n.slice(6)); }
  // A row of the Proof tab lights its function's pillar.
  if (state.unit && UNITS[state.unit].cells && PROOFROW[UNITS[state.unit].nodes[0]] === state.unit) hot.add('pillar:' + UNITS[state.unit].nodes[0]);
  if (state.unit) { const u = UNITS[state.unit]; if (u.label && ISO.kinds['promise:' + u.label]) hot.add('promise:' + u.label); }
  const old = ISO.marks; ISO.marks = { lit, hl: hot, sel };
  const changed = new Set();
  if (old.litSrc !== ISO.litSet) { for (const k of old.lit) if (!lit.has(k)) changed.add(k); for (const k of lit) if (!old.lit.has(k)) changed.add(k); }
  for (const k of old.hl) if (!hot.has(k)) changed.add(k); for (const k of hot) if (!old.hl.has(k)) changed.add(k);
  if (old.sel !== sel) { if (old.sel) changed.add(old.sel); if (sel) changed.add(sel); }
  ISO.marks.litSrc = ISO.litSet;
  for (const k of changed) paintMarks(k);
}
function isoSelect() {
  if (!ISO.ready || !D || $('main').classList.contains('two-d')) return;
  isoMarks();
  const hl = highlighted(), sel = selKey(), sk = state.fn && skeleton(state.fn);
  ISO.steps = {};
  if (sk) for (const s of sk.steps) ISO.steps[state.fn + ':' + s.id] = { p: sk.at[s.id], step: s };
  // The marker: the step or element the story is at.
  let target = null;
  for (const s of hl.steps) if (ISO.steps[s]) { target = ISO.steps[s].p; break; }
  if (!target) { let key = sel; if (state.unit) for (const n of UNITS[state.unit].nodes || []) if (footOf(n)) key = n;
    const f = footOf(key || 'SYS'); target = f && [f.c[0] - (f.wide ? 0 : f.rx), f.c[1] - (f.wide ? 0 : f.ry * 0.25)]; }
  ISO.markerAt = target;
  // A workspace opens the crate of what is selected: the step or element that the story is at, else the selection.
  if (ISO.L.blocks) { const u = state.unit && UNITS[state.unit], at = [...hl.steps][0] || (u && (u.nodes || []).filter(n => crateOf(n)).pop()) || sel, now = crateOf(at) || crateOf(sel);
    if (ISO.openFor !== at) { ISO.openFor = at; if (openCrate(now) && ISO.lvl === 'middle') { const [k, x, y, c] = frameOpen(now); ISO.k = Math.max(k, ISO.kFit * ISO.midAt * 1.001); ISO.tx = x - c[0] * ISO.k; ISO.ty = y - c[1] * ISO.k; isoCamera(true); } } }
  isoInside(); isoNotes();
  isoPlace();
  $('isomarker').classList.add('move'); placeMarker();
}
// A diagram leaf (a library call, an ambiguous call) is a machine or a ghost in the map.
function isoKeyOf(node) {
  if (!node || !node.startsWith('leaf:')) return node;
  const name = node.slice(5);
  if (ISO.kinds['machine:' + name]) return 'machine:' + name;
  const ctl = CTL[state.part];
  if (ctl) for (const c of ctl.calls) { const fid = c.callee === name && ctl.facts[c.id]; if (fid && ISO.kinds['ghost:' + fid]) return 'ghost:' + fid; }
  return null;
}
// Near: the selected function's full skeleton, in the places its miniature has; its text is in the overlay.
function isoInside() {
  const box = $('isoinside'), fn = state.fn, near = ISO.lvl === 'near' && fn && (!ISO.L.blocks || FUNS[fn].crate === ISO.open), sk = near ? skeleton(fn) : null, hl = highlighted();
  const key = sk ? fn + '|' + [...hl.steps].join() : '';
  if (ISO.insideFor === key) return;
  ISO.insideFor = key;
  if (ISO.openRoom) { for (const g of [ISO.sil[ISO.openRoom], ISO.mini[ISO.openRoom]]) if (g) g.classList.remove('off'); ISO.openRoom = null; }
  for (const k of ISO.insideKeys || []) delete ISO.els[k];
  ISO.insideKeys = []; box.replaceChildren();
  if (!sk) return;
  ISO.openRoom = fn; for (const g of [ISO.sil[fn], ISO.mini[fn]]) if (g) g.classList.add('off');
  if (doesIO(fn)) box.append(sv('g', { class: 'sk' }, sv('path', { class: 'door', d: doorPath(sk.b) })));
  const line = [sk.start, ...sk.steps.map(s => sk.at[s.id])], half = line.slice(1).map((p, i) => [mids(line[i][0], p[0]), mids(line[i][1], p[1])]);
  box.append(sv('path', { class: 'belt', d: pathOf(line) }));
  box.append(sv('path', { class: 'belt', d: half.map((p, i) => { const q = line[i]; return `M${n1(q[0])},${n1(q[1])}L${n1(p[0])},${n1(p[1])}`; }).join(''), 'marker-end': 'url(#isoarr)', 'marker-mid': 'url(#isoarr)' }));
  for (const s of sk.steps) {
    const k = fn + ':' + s.id, [x, y] = sk.at[s.id], m = markOf(s);
    const g = sv('g', { class: 'step' + (m === 'outlet' ? ' end' : '') + (s.kind === 'opaque' ? ' st-assumed' : '') + (hl.steps.has(k) ? ' hl' : ''), 'data-k': k, 'data-iso-kind': 'step', tabindex: '-1', role: 'button', 'aria-label': 'step, line ' + s.line + ': ' + s.text });
    if (s.kind === 'loop') g.append(sv('path', { class: 'circuit', d: circuitPath(fn, sk, s) }));
    g.append(sv('path', { class: 'shape', d: markPath(m, x, y, sk.size) + (m !== 'outlet' && sk.outs[s.id] ? markPath('outlet', x, y + sk.size * 1.7, sk.size * 0.6) : '') }));
    if (sk.errs[s.id]) g.append(sv('path', { class: 'errx', d: errPath(x, y, sk.size, sk.errs[s.id]) }));
    if ((s.calls || []).length) g.append(sv('path', { class: 'dots', d: dotsPath(x, y, sk.size, s.calls.length) }));
    box.append(g); ISO.els[k] = g; ISO.floorOf[k] = 'parts'; ISO.insideKeys.push(k);
  }
}
// A step's words at near zoom: a condition as written, else the calls it makes, else its text.
function stepWords(fn, s) {
  const m = markOf(s), loop = m === 'ring' && (CTL[fn].loops || []).find(l => l.step === s.id);
  if (m === 'ring') return (s.head || 'loop') + (loop ? ' · exits ' + loop.exits.length : '');
  if (m === 'diamond') return s.kind === 'if' ? 'if ' + s.cond : s.kind === 'match' ? 'match ' + s.scrutinee : 'let ' + (s.pattern || '') + ' else';
  const names = [...new Set((s.calls || []).map(id => (CTL[fn].calls.find(c => c.id === id) || {}).callee).filter(Boolean))].map(n => n + '()');
  if (m === 'outlet') return 'ends: ' + (names.length ? names.join(', ') : s.value || s.text);
  return names.length ? names.join(', ') : s.text;
}

// --- The overlay, in screen pixels: notes, reticle, labels ---
const CH = 0.6;  // A monospace character is at most this wide, in ems.
function wrap(text, n, max) {
  // Lines of at most n characters, at most `max` of them; `cut` when words are left over.
  const words = text.split(/\s+/).flatMap(w => { const out = []; while (w.length > n) { out.push(w.slice(0, n)); w = w.slice(n); } out.push(w); return out; }), lines = [];
  let at = ''; for (const w of words) { if (!at) at = w; else if (at.length + 1 + w.length <= n) at += ' ' + w; else { lines.push(at); at = w; } } if (at) lines.push(at);
  if (lines.length <= max) return { lines, cut: false };
  const kept = lines.slice(0, max); kept[max - 1] = kept[max - 1].slice(0, n - 1) + '…'; return { lines: kept, cut: true };
}
function relatedLabels() { const out = new Set(); for (const u of MARKED.ids) if (DOCEL[u] && UNITS[u].label) out.add(UNITS[u].label); return out; }
// The selected part's features, at the right margin: full text on at most three lines, each a link to its sentence.
function isoNotes() {
  const box = $('isonotes'), sel = selKey(), feats = ISO.lvl !== 'far' && !PHONE.matches && FUNS[sel] ? (FEATS[sel] || []) : [], rel = relatedLabels();
  const key = sel + '|' + feats.length + '|' + ISO.W + 'x' + ISO.H + '|' + ISO.only;
  if (ISO.notesFor === key && ISO.notesL === ISO.L) { for (const n of ISO.notes) n.g.classList.toggle('rel', rel.has(n.id)); return; }
  ISO.notesFor = key; ISO.notesL = ISO.L;
  for (const n of ISO.notes) delete ISO.els[n.key];
  ISO.notes = []; box.replaceChildren(); ISO.noteBottom = 0;
  if (!feats.length) return;
  const NW = noteW(), x0 = ISO.W - NW - 6, chars = Math.floor((NW - 12) / (10.5 * CH)), LH = 13, texts = feats.map(t => t.group + ' · ' + t.text.replace(/`/g, ''));
  // Fewer lines per note when the function has many features, so that all of them fit.
  let rows, max = 3; for (; max >= 1; max--) { rows = texts.map(t => wrap(t, chars, max)); if (rows.reduce((a, r) => a + r.lines.length * LH + 8, 0) <= ISO.H * (max > 1 ? 0.5 : 0.92)) break; }
  let y = 8, left = 0;
  feats.forEach((t, i) => {
    const r = rows[i], h = r.lines.length * LH + 5;
    if (y + h > ISO.H - 22) { left++; return; }
    const k = 'note:' + t.id, full = t.group + ' · ' + t.text + '  [' + (t.basis || []).join(', ') + ']', kind = factKind((t.basis || [])[0]);
    const bad = kind === 'status' && statusOf(sel) !== 'verdict' ? ' st-' + statusOf(sel) : '';
    const g = sv('g', { class: 'note k-' + kind + bad + (rel.has(t.id) ? ' rel' : ''), 'data-iso-kind': 'note', 'data-k': k, tabindex: '-1', role: 'button', 'aria-label': full, 'data-cut': r.cut ? 1 : 0 });
    g.append(sv('path', { class: 'lead k-' + kind, d: `M${x0},${y + h / 2} h-10` }), sv('rect', { x: x0, y, width: NW, height: h, rx: 3 }));
    r.lines.forEach((line, j) => g.append(sv('text', { x: x0 + 6, y: y + 12 + j * LH }, line)));
    g.append(sv('title', {}, full));
    box.append(g); ISO.els[k] = g; ISO.notes.push({ key: k, id: t.id, g, x: x0, y, w: NW, h }); y += h + 3;
  });
  if (left) { box.append(sv('text', { class: 'axt', x: x0 + 6, y: ISO.H - 8 }, left + ' more in the Parts tab')); }
  const first = ISO.notes[0], last = ISO.notes[ISO.notes.length - 1];
  if (last) { ISO.noteBottom = last.y + last.h; ISO.trunk = { x: x0 - 10, y0: first.y + first.h / 2, y1: last.y + last.h / 2 }; box.append(sv('path', { class: 'lead', d: `M${ISO.trunk.x},${ISO.trunk.y0}V${ISO.trunk.y1}` })); }
}
// The ring around the selection (never through it), its glyph strips, and one thin line to the notes' trunk.
function isoRing() {
  const f = footOf(selKey()); if (!f || (ISO.only !== 'all' && !floorShown(ISO.floorOf[ISO.marks.sel]))) return null;
  const [x, y] = toScreen(f.c); return f.wide ? { x, y, rx: 22, ry: 13 } : { x, y, rx: Math.max(18, f.rx * ISO.k * 1.04 + 8), ry: Math.max(14, f.ry * ISO.k * 1.04 + 8) };
}
function leadLine(r) {
  const t = ISO.trunk; if (!ISO.notes.length || !r || !t) return null;
  if (r.x + r.rx > t.x - 6 && r.y - r.ry < t.y1) return null;
  const y = Math.max(t.y0, Math.min(t.y1, r.y - r.ry * 0.5)), dx = (t.x - r.x) / r.rx, dy = (y - r.y) / r.ry, n = Math.hypot(dx, dy); if (n <= 1) return null;
  return [t.x, y, r.x + (t.x - r.x) / n, r.y + (y - r.y) / n];
}
function isoReticle() {
  const box = $('isoret'), r = isoRing(), sel = selKey(); ISO.ring = r; ISO.lead = null; ISO.strips = [];
  if (!r || r.x + r.rx < 0 || r.x - r.rx > ISO.W || r.y + r.ry < 0 || r.y - r.ry > ISO.H) { box.replaceChildren(); return; }
  const kids = []; let ticks = '';
  for (let i = 0; i < 36; i++) { const a = i * Math.PI / 18, e = i % 9 === 0 ? 8 : 4, c = Math.cos(a), s = Math.sin(a); ticks += `M${n1(r.x + r.rx * c)},${n1(r.y + r.ry * s)}l${n1(e * c)},${n1(e * s)}`; }
  kids.push(sv('g', { class: 'reticle' }, sv('ellipse', { cx: n1(r.x), cy: n1(r.y), rx: n1(r.rx), ry: n1(r.ry) }), sv('path', { d: ticks })));
  ISO.lead = leadLine(r);
  if (ISO.lead) kids.push(sv('path', { class: 'lead', id: 'isolead', d: `M${ISO.lead.slice(0, 2).map(n1)}L${ISO.lead.slice(2).map(n1)}` }));
  if (FUNS[sel]) {
    const f = FUNS[sel];
    const rows = [(f.status || 'not-run').toUpperCase() + ' · ' + f.behavior.toUpperCase(), drawnWords(sel)];
    const top = Math.max(4, Math.min(ISO.H - 40, r.y + r.ry + 11));
    rows.forEach((text, i) => { const w = Math.ceil(text.length * ((PHONE.matches ? 10.5 : 9.5) * CH + 0.57)) + 10, x = Math.max(4, Math.min(ISO.W - w - 4, r.x - w / 2)), y = top + i * 18;
      ISO.strips.push([x, y, x + w, y + 15]);
      kids.push(sv('g', { class: 'glyphs' }, sv('rect', { x: n1(x), y: n1(y), width: w, height: 15, rx: 2 }), sv('text', { x: n1(x + 5), y: n1(y + 11) }, text))); });
  }
  box.replaceChildren(...kids);
}
function promiseWords(t) { return / has no clause /.test(t.text) ? 'default promise' : t.text.replace(/`/g, '').replace(/^(When it returns( \([^)]*\))?|After each system call|Of its system calls, once it returns|At the end)\s*:\s*/, '').replace(/^["“]/, '').replace(/^the /i, '').replace(/\.$/, ''); }
// The placement rule (docs/ISO-MAP.md): labels in a fixed order of priority; each takes the first of its
// places that is free, whole, then shortened, else it is hidden. Free: inside the pane, and clear of the
// notes, the strips, the ring, the leader, the marker and every label already placed.
function isoLabels() {
  const L = ISO.L, G = gap(), out = [], sel = ISO.marks.sel, far = ISO.lvl === 'far', near = ISO.lvl === 'near', lit = ISO.marks.lit;
  const add = (key, text, prio, cls, places, full, cut) => out.push({ key, text, prio, cls, places, full: full || text, cut: cut || 14, n: out.length });
  const around = (f, over) => { const [x, y] = toScreen(f.c), rx = f.rx * ISO.k, ry = f.ry * ISO.k; const p = [[x, y - ry - 5, 'middle'], [x, y - ry - 19, 'middle'], [x + rx + 5, y + 4, 'start'], [x - rx - 5, y + 4, 'end'], [x, y + ry + 13, 'middle']]; return over ? [[x, y + 4, 'middle'], p[4], p[0], ...p.slice(2, 4)] : p; };
  for (const [name, z] of [['promises', 3 * G], ['processes', 2 * G], ['parts', G], ['slab', 0], ['foundation', floorZ('foundation')]]) {
    if (!floorShown(name)) continue; const e = L.ext[name];
    const left = [[e.x0, e.y0], [e.x1, e.y0], [e.x1, e.y1], [e.x0, e.y1]].map(c => toScreen(P(c[0], c[1], z))).reduce((a, b) => a[0] < b[0] ? a : b);
    add('floor:' + name, FLOOR_NAMES[name], 0, 'flabel', [0, -13, 13, -26, 26, -39, 39].map(d => [8, left[1] + 3 + d, 'start']), FLOOR_FULL[name]); Object.assign(out[out.length - 1], { left, brief: FLOOR_NAMES[name].split(' · ')[0] });
  }
  const r = ISO.ring;
  if (sel && r) { const name = FUNS[sel] ? FUNS[sel].name : sel === 'SYS' ? D.project.title : sel.startsWith('ghost:') ? (FACTS[sel.slice(6)] || {}).text : sel.startsWith('process:') ? 'process ' + FUNS[PROCS[sel.slice(8)].entry].name : sel.startsWith('promise:') ? promiseWords(FEATURES[sel.slice(8)]) : sel.slice(sel.indexOf(':') + 1);
    add(sel, short(name, 34), 1, 'name', [[r.x, r.y - r.ry - 10, 'middle'], [r.x - r.rx * 0.6, r.y - r.ry - 10, 'end'], [r.x, r.y - r.ry - 25, 'middle'], [r.x - r.rx - 12, r.y, 'end'], [r.x, r.y + r.ry + 60, 'middle'], [r.x, 16, 'middle']], name, 20); }
  const show = (key) => key !== sel && onScreen(key), only = L.blocks ? ISO.open : null, onFloor = (f) => floorShown(f);
  if (near && state.fn && onFloor('parts')) { const sk = skeleton(state.fn); if (sk) for (const s of sk.steps) {
    const [x, y] = toScreen(sk.at[s.id]), u = sk.size * ISO.k, m = markOf(s), words = stepWords(state.fn, s), low = y + u * ((s.calls || []).length ? 2 + 0.6 * Math.floor((s.calls.length - 1) / 4) : 1.1) + 12;
    add(state.fn + ':' + s.id, short(words, 30), m === 'ring' || m === 'diamond' ? 2 : (s.calls || []).length ? 3 : 4, 'steptext', [[x, low, 'middle'], [x, y - u * 1.2 - 6, 'middle'], [x + u * 1.4 + 5, y + 4, 'start'], [x - u * 1.4 - 5, y + 4, 'end']], hoverText(state.fn, s), 15); } }
  if (far && !L.blocks) for (const t of L.promises) { const k = 'promise:' + t.id; if (onFloor('promises') && show(k)) add(k, short(promiseWords(FEATURES[t.id]), 26), 2, 'promise', around(footOf(k), true), FEATURES[t.id].text, 13); }
  if (!far) {
    if (onFloor('processes')) for (const p of D.insights.tree.processes) { const k = 'process:' + p.id; if (inCrate(p.entry, only) && L.rooms[p.entry] && show(k)) add(k, 'process ' + short(FUNS[p.entry].name, 24), 5, lit.has(k) ? 'on' : '', around(footOf(k)), 'process ' + FUNS[p.entry].name, 18); }
    if (onFloor('parts')) for (const fn of openFns()) if (show(fn)) add(fn, short(FUNS[fn].name, 26), lit.has(fn) ? 6 : 8, lit.has(fn) ? 'on' : '', around(footOf(fn)), FUNS[fn].name);
    if (onFloor('foundation')) for (const m of L.machines) { const k = 'machine:' + m.name; if (show(k)) add(k, short(m.name, 26), lit.has(k) ? 7 : 9, '', around(footOf(k)).reverse(), m.name); }
    if (!near && onFloor('promises')) for (const t of L.promises) { const k = 'promise:' + t.id; if (inCrate(t.part, only) && show(k)) add(k, short(promiseWords(FEATURES[t.id]), 26), 10, 'promise', around(footOf(k), true), FEATURES[t.id].text, 13); }
  }
  if (onFloor('parts')) for (const c of L.crates) {
    const zone = (key, text, z) => { if (key === sel) return; const top = toScreen(P(...(z.w ? cornerOf(z) : [0, 0]), G)); add(key, text, 11, 'zl', [[top[0], top[1] - 4, 'middle'], [top[0] + 8, top[1] + 4, 'start'], [top[0] - 8, top[1] + 4, 'end']]); };
    if (L.blocks && (far || c.name !== only)) { const k = 'block:' + c.name; if (show(k)) add(k, short(crateLabel(c.name), 24), lit.has(k) ? 2 : 3, lit.has(k) ? 'on' : '', around(footOf(k), true), 'crate ' + c.name, 10); continue; }
    zone('crate:' + c.name, 'crate ' + short(crateLabel(c.name), 24), c);
    if (!far) for (const m of c.mods) zone('module:' + c.name + ':' + m.name, short(m.name, 28), m);
  }
  if (L.blocks && onFloor('parts')) for (const o of L.outside) { const k = 'outside:' + o.crate; if (show(k)) add(k, short('outside: ' + (o.origin === 'library' ? o.name : o.crate.split('/').pop()), 28), lit.has(k) ? 2 : 3, lit.has(k) ? 'on' : '', around(footOf(k)).reverse(), titleOf(k), 12); }
  return out.sort((a, b) => a.prio - b.prio || a.n - b.n);
}
function cornerOf(z) { const c = [[z.x, z.y], [z.x + z.w, z.y], [z.x + z.w, z.y + z.d], [z.x, z.y + z.d]]; return c.reduce((a, b) => depthOf(b[0], b[1]) < depthOf(a[0], a[1]) - 1e-6 ? b : a); }
function hitsLine(q, s) {
  // Does the segment s cross the box q? (Liang and Barsky's clipping.)
  let t0 = 0, t1 = 1; const dx = s[2] - s[0], dy = s[3] - s[1];
  for (const [p, d] of [[-dx, s[0] - q[0]], [dx, q[2] - s[0]], [-dy, s[1] - q[1]], [dy, q[3] - s[1]]]) { if (p === 0) { if (d < 0) return false; } else { const t = d / p; if (p < 0) t0 = Math.max(t0, t); else t1 = Math.min(t1, t); if (t0 > t1) return false; } }
  return true;
}
function isoPlace() {
  clearTimeout(ISO.timer); if (!ISO.ready || $('main').classList.contains('two-d')) return;
  isoReticle();
  const taken = [...ISO.strips, ...ISO.notes.map(n => [n.x - 12, n.y - 2, n.x + n.w, n.y + n.h + 2])], r = ISO.ring, kids = [];
  if (ISO.markerAt) { const [x, y] = toScreen(ISO.markerAt); taken.push([x - 7, y - 20, x + 7, y]); }
  // Its text: whole, then its short form.
  const forms = (it) => it.brief ? [it.text, it.brief] : [it.text, ...(it.cls === 'steptext' ? [it.cut, 8] : [it.cut]).filter(n => it.text.length > n).map(n => short(it.text, n))];
  const least = PHONE.matches ? 10.5 : 10, SIZE = { name: 12, steptext: 11.5, flabel: least, zl: least }, SPACE = { flabel: 0.8, zl: 0.6 };
  const boxAt = (it, text, p) => { const s = SIZE[it.cls] || 10.5, w = text.length * (s * CH + (SPACE[it.cls] || 0)) + 2, x = p[2] === 'middle' ? p[0] - w / 2 : p[2] === 'end' ? p[0] - w : p[0]; return [x - 1, p[1] - s, x + w + 1, p[1] + s * 0.32]; };
  const free = (it, q) => {
    if (q[0] < 2 || q[1] < 1 || q[2] > ISO.W - 2 || q[3] > ISO.H - 1) return false;
    if (r && it.cls !== 'steptext') { const dx = Math.max(q[0] - r.x, 0, r.x - q[2]) / (r.rx + 5), dy = Math.max(q[1] - r.y, 0, r.y - q[3]) / (r.ry + 5); if (dx * dx + dy * dy < 1) return false; }
    if (ISO.lead && hitsLine([q[0] - 2, q[1] - 2, q[2] + 2, q[3] + 2], ISO.lead)) return false;
    for (const t of taken) if (q[0] < t[2] && q[2] > t[0] && q[1] < t[3] && q[3] > t[1]) return false;
    return true;
  };
  // Two things a label only avoids: a name beside or under its room must not reach another room (it would read as
  // that room's name), and a step's words should not cover another mark, while there is any other place.
  const feet = [], marks = [];
  if (ISO.lvl !== 'far') for (const fn of openFns()) { const f = footOf(fn), [x, y] = toScreen(f.c), rx = f.rx * ISO.k, ry = f.ry * ISO.k; if (x + rx > 0 && x - rx < ISO.W && y + ry > 0 && y - ry < ISO.H) feet.push([x - rx, y - ry, x + rx, y + ry, fn]); }
  if (ISO.openRoom) { const sk = skeleton(ISO.openRoom), u = sk.size * ISO.k; for (const s of sk.steps) { const [x, y] = toScreen(sk.at[s.id]); marks.push([x - u, y - u * 0.8, x + u, y + u * 0.8]); } }
  const meets = (q, list, own = null) => list.some(t => t[4] !== own && q[0] < t[2] && q[2] > t[0] && q[1] < t[3] && q[3] > t[1]);
  // What a floor's name must never cover: the rooms, cubes and pillars that reach the left margin, and the axes in the corner.
  const solid = [[8, ISO.H - 54, 62, ISO.H]]; for (const fn of openFns()) for (const key of [fn, 'pillar:' + fn]) { const f = footOf(key), [x, y] = toScreen(f.c), rx = f.rx * ISO.k + 2, ry = f.ry * ISO.k + 2; if (x - rx < 190 && x + rx > 0 && y + ry > 0 && y - ry < ISO.H) solid.push([x - rx, y - ry, x + rx, y + ry]); }
  ISO.hidden = 0;
  for (const it of isoLabels()) {
    let done = false;
    const tries = forms(it).flatMap(text => it.places.map(p => [text, p]));
    for (const [text, p, clear] of it.cls === 'steptext' ? [...tries.map(t => [...t, true]), ...tries] : tries) {
        const q = boxAt(it, text, p); if (!free(it, q)) continue;
        if (it.cls === 'flabel' && meets([q[0], q[1], q[2] + 16, q[3]], solid)) continue;
        if ((p[2] !== 'middle' || p === it.places[4]) && FUNS[it.key] && it.cls !== 'name' && meets(q, feet, it.key)) continue;
        if (clear && meets(q, marks)) continue;
        const t = sv('text', { class: 'lb ' + it.cls, x: n1(p[0]), y: n1(p[1]), 'text-anchor': p[2], 'data-k': it.key }, text);
        if (text !== it.full) t.append(sv('title', {}, it.full));
        // A short tick from the name toward its floor's height, inside the margin.
        if (it.left) kids.push(sv('path', { class: 'flabel-line', d: `M${n1(q[2] + 2)},${n1(p[1] - 3)}L${n1(q[2] + 14)},${n1(it.left[1])}` }));
        kids.push(t); taken.push(q); done = true; break;
    }
    if (!done) ISO.hidden++;
  }
  const g = $('isolabels'); g.removeAttribute('transform'); g.replaceChildren(...kids);
  ISO.placed = { k: ISO.k, tx: ISO.tx, ty: ISO.ty };
  isoAxis();
}
function isoAxis() {
  const g = $('isoaxis'), key = ISO.rot + '|' + ISO.H; if (g.dataset.key === key) return; g.dataset.key = key;
  const L = ISO.L, o = [30, ISO.H - 22], oc = P(L.cx, L.cy, 0), v = [P(L.cx + 20, L.cy, 0), P(L.cx, L.cy + 20, 0)].map(p => [p[0] - oc[0], p[1] - oc[1]]);
  g.replaceChildren(sv('path', { class: 'axis', d: `M${o}l${v[0].map(n1)}M${o}l${v[1].map(n1)}M${o}l0,-18` }), ...v.map((p, i) => sv('text', { class: 'axt', x: n1(o[0] + p[0] * 1.3 - 3), y: n1(o[1] + p[1] * 1.3 + 3) }, 'xy'[i])), sv('text', { class: 'axt', x: o[0] - 3, y: o[1] - 21 }, 'z'));
}

// --- What a click or Enter on an element does: select it everywhere ---
function unitLabelled(id) { for (const [k, u] of Object.entries(UNITS)) if (u.label === id) return k; return null; }
function activate(key) {
  const fact = (k) => { const el = ISO.els[k]; return el && el.getAttribute('data-fact'); };
  ISO.focus = key;
  if (key === 'SYS' || key.startsWith('process:') || FUNS[key]) { selectNode(key, true); }
  else if (key.startsWith('pillar:')) { const fn = key.slice(7); selectNode(fn, true); const f = fact(key); if (f) showFact(f); }
  else if (key.startsWith('ghost:')) { const gh = ISO.L.ghosts.find(x => 'ghost:' + x.fact === key); selectNode(gh.fn, true); showFact(gh.fact); }
  else if (key.startsWith('machine:')) { const m = ISO.L.machines.find(x => 'machine:' + x.name === key); selectNode(m.from, true); }
  else if (key.startsWith('promise:') || key.startsWith('note:')) { const id = key.split(':')[1]; const u = unitLabelled(id);
    if (u) { selectUnit(u, true); scrollToUnit([u]); } else showFact((FEATURES[id].basis || [])[0]); }
  else if (ISO.steps && ISO.steps[key]) { selectStep(key); }
  else if (key.startsWith('crate:')) { selectNode(key, true); }
  else if (key.startsWith('block:')) { selectNode('crate:' + key.slice(6), true); isoGo('middle'); }
  else if (key.startsWith('outside:')) { const o = ISO.L.outside.find(x => 'outside:' + x.crate === key); showFact(o.status); }
}

function isoSetup() {
  const svg = $('isosvg');
  const defs = sv('defs');
  defs.append(sv('marker', { id: 'isoarr', viewBox: '0 0 8 8', refX: 7, refY: 4, markerWidth: 5, markerHeight: 5, orient: 'auto' }, sv('path', { d: 'M0,0 L8,4 L0,8 z', fill: 'var(--iso-line)' })));
  // The world, moved and scaled as one; then the overlay, in screen pixels.
  svg.append(defs, sv('g', { id: 'isoworld' }), sv('g', { id: 'isoov' }, sv('g', { id: 'isoaxis' }), sv('g', { id: 'isoret' }), sv('g', { id: 'isolabels' }),
    sv('g', { id: 'isomarker' }, sv('path', { d: 'M0,-9 L6,0 L0,9 L-6,0 Z' })), sv('g', { id: 'isonotes' })));
  let drag = null; const pointers = new Map(); let pinch = null;
  svg.addEventListener('pointerdown', (ev) => { svg.setPointerCapture(ev.pointerId); pointers.set(ev.pointerId, [ev.clientX, ev.clientY]);
    if (pointers.size === 2) { const [a, b] = [...pointers.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]); }
    drag = { x: ev.clientX, y: ev.clientY, tx: ISO.tx, ty: ISO.ty, moved: false, target: ev.target }; });
  svg.addEventListener('pointermove', (ev) => {
    if (!pointers.has(ev.pointerId)) return; pointers.set(ev.pointerId, [ev.clientX, ev.clientY]);
    if (pointers.size === 2 && pinch) { const [a, b] = [...pointers.values()]; const d = Math.hypot(a[0] - b[0], a[1] - b[1]); const r = svg.getBoundingClientRect();
      zoomAt(d / pinch, ((a[0] + b[0]) / 2 - r.left) / scaleUp(), ((a[1] + b[1]) / 2 - r.top) / scaleUp(), true); pinch = d; if (drag) drag.moved = true; return; }
    if (!drag) return; const dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 3) { drag.moved = true; svg.classList.add('dragging'); }
    if (drag.moved) { ISO.tx = drag.tx + dx / scaleUp(); ISO.ty = drag.ty + dy / scaleUp(); isoCamera(); } });
  const up = (ev) => { pointers.delete(ev.pointerId); if (pointers.size < 2) pinch = null;
    // One finger of a pinch is left: it pans from where it is now.
    if (drag && pointers.size === 1) { const [p] = [...pointers.values()]; drag = { ...drag, x: p[0], y: p[1], tx: ISO.tx, ty: ISO.ty }; }
    if (drag && !drag.moved && pointers.size === 0) { const g = drag.target.closest && drag.target.closest('[data-k]'); if (g) activate(g.getAttribute('data-k')); }
    if (pointers.size === 0) { drag = null; svg.classList.remove('dragging'); } };
  // An element's title is written when the pointer first reaches it; focus shows a note's or a step's full text beside it.
  svg.addEventListener('pointerover', (ev) => { const g = ev.target.closest && ev.target.closest('[data-k]'); if (g && !g.querySelector('title')) { const t = titleOf(g.getAttribute('data-k')); if (t) g.append(sv('title', {}, t)); } });
  svg.addEventListener('focusin', (ev) => { const g = ev.target.closest('[data-k]'), tip = $('isotip'); if (!g || !/^(note|step)/.test(g.getAttribute('class') || '')) { tip.style.display = 'none'; return; }
    const t = g.querySelector('title'); tip.textContent = t ? t.textContent : titleOf(g.getAttribute('data-k')) || g.getAttribute('aria-label'); tip.style.display = 'block';
    const r = g.getBoundingClientRect(), o = $('iso').getBoundingClientRect(); tip.style.left = Math.max(6, Math.min(r.left - o.left - 310, o.width - 310)) + 'px'; tip.style.top = Math.max(40, Math.min(r.top - o.top, o.height - tip.offsetHeight - 8)) + 'px'; });
  svg.addEventListener('focusout', () => { $('isotip').style.display = 'none'; });
  svg.addEventListener('pointerup', up); svg.addEventListener('pointercancel', up);
  svg.addEventListener('wheel', (ev) => { ev.preventDefault(); const r = svg.getBoundingClientRect(); zoomAt(Math.exp(-ev.deltaY * 0.0015), (ev.clientX - r.left) / scaleUp(), (ev.clientY - r.top) / scaleUp(), true); }, { passive: false });
  svg.addEventListener('keydown', (ev) => {
    const k = ev.key;
    if (k === '+' || k === '=') { zoomAt(1.25, ISO.W / 2, ISO.H / 2); ev.preventDefault(); }
    else if (k === '-' || k === '_') { zoomAt(0.8, ISO.W / 2, ISO.H / 2); ev.preventDefault(); }
    else if (k === '0') { isoFit(); ev.preventDefault(); }
    else if (k.startsWith('Arrow')) { const d = 40; ISO.tx += k === 'ArrowLeft' ? d : k === 'ArrowRight' ? -d : 0; ISO.ty += k === 'ArrowUp' ? d : k === 'ArrowDown' ? -d : 0; isoCamera(); ev.preventDefault(); ev.stopPropagation(); }
    else if (k === 'Tab') {
      const list = tabList(); let i = ISO.focus ? list.indexOf(ISO.focus) : -1;
      const inside = ev.target !== svg;
      const next = ev.shiftKey ? (inside ? i - 1 : -1) : (inside ? i + 1 : Math.max(0, i));
      if (next >= 0 && next < list.length) { focusEl(list[next]); ev.preventDefault(); }
      else if (inside) { svg.focus(); if (!ev.shiftKey) { ev.preventDefault(); const after = $('right').querySelector('button, [tabindex="0"]'); (after || $('theme')).focus(); } else ev.preventDefault(); }
    }
    else if ((k === 'Enter' || k === ' ') && ev.target !== svg) { activate(ev.target.closest('[data-k]').getAttribute('data-k')); ev.preventDefault(); }
  });
  new ResizeObserver(() => { const r = svg.getBoundingClientRect(); if (ISO.ready && r.width > 0 && (Math.abs(r.width / scaleUp() - ISO.W) > 0.5 || Math.abs(r.height / scaleUp() - ISO.H) > 0.5)) { const k = ISO.k / ISO.kFit; isoFit(); if (Math.abs(k - 1) > 0.01) zoomAt(k, ISO.W / 2, ISO.H / 2); } }).observe(svg);
  $('iso-fit').addEventListener('click', isoFit);
  $('iso-focus').addEventListener('click', () => isoGo('near'));
  $('iso-left').addEventListener('click', () => { ISO.rot = (ISO.rot + 3) % 4; isoRebuild(); });
  $('iso-right').addEventListener('click', () => { ISO.rot = (ISO.rot + 1) % 4; isoRebuild(); });
  $('iso-explode').addEventListener('click', () => { ISO.explode = !ISO.explode; $('iso-explode').setAttribute('aria-pressed', ISO.explode); isoRebuild(true); });
  $('iso-floor').addEventListener('change', (ev) => { ISO.only = ev.target.value; applyFloors(); isoNotes(); isoPlace(); });
  $('iso-legend').addEventListener('click', () => $('legend').classList.toggle('open'));
}
// The hover text of an element of the map.
function titleOf(key) {
  if (FUNS[key]) return FUNS[key].name + (ISO.L.cubes[key] ? ' · reached by no process' : '') + ' · ' + (FUNS[key].status || 'not-run') + ' · ' + FUNS[key].behavior + (doesIO(key) ? ' · does IO' : '');
  if (ISO.steps[key]) return hoverText(key.split(':')[0], ISO.steps[key].step);
  const kind = ISO.kinds[key], id = key.slice(key.indexOf(':') + 1);
  if (kind === 'pillar') { const r = PROOFROW[id]; return FUNS[id].name + ' · ' + (r ? UNITS[r].cells[1].replace(/`/g, '') : FUNS[id].status || 'not-run'); }
  if (kind === 'machine') { const m = ISO.L.machines.find(x => x.name === id), f = FACTS[m.status]; return m.origin + ' · ' + id + (f ? ' · ' + f.text.replace(/`/g, '') : ''); }
  if (kind === 'block' || key.startsWith('block:')) { const n = D.signals.functions.filter(f => f.crate === id).length, f = FACTS[(CRATES[id] || {}).status]; return 'crate ' + id + ' · ' + n + ' functions' + (f ? ' · ' + f.text.replace(/`/g, '') : ''); }
  if (kind === 'outside' || key.startsWith('outside:')) { const o = ISO.L.outside.find(x => x.crate === id), f = FACTS[o.status]; return 'outside this project · ' + (f ? f.text.replace(/`/g, '') : id); }
  if (kind === 'ghost') return FACTS[id].text.slice(0, 220);
  if (kind === 'process') return 'process ' + FUNS[PROCS[id].entry].name + ' (' + PROCS[id].kind + ')';
  if (kind === 'promise') return FEATURES[id].text;
  return kind === 'slab' ? 'the system ' + D.project.title : kind === 'crate' || kind === 'module' ? kind + ' ' + id : null;
}
function focusEl(key) { const prev = ISO.focus && ISO.els[ISO.focus]; if (prev) prev.setAttribute('tabindex', '-1');
  ISO.focus = key; const e = ISO.els[key]; if (!e) return; e.setAttribute('tabindex', '0'); e.focus({ preventScroll: true }); if (!key.startsWith('note:')) ensureVisible(key); }
function isoRebuild(fit) { const rel = ISO.k / ISO.kFit; isoBuild(); isoFit(); isoSelect(); if (!fit && rel > 1.01) zoomAt(rel, ISO.W / 2, ISO.H / 2); }
function isoLoad() { if (!$('isosvg')) return; ISO.focus = null; ISO.lastSel = selKey(); isoBuild(); isoFit(); isoSelect(); }
// For checks: every element's place in picture coordinates, in a fixed order, drawn at this level or not.
function isoDump() { const out = []; for (const k of Object.keys(ISO.kinds).sort()) { const a = anchorOf(k); out.push([k, ISO.kinds[k], a ? [n1(a[0]), n1(a[1])] : null]); } return out; }
window.rad2vIso = { drawn: drawnIn, path: pathRooms, open: () => ISO.L.blocks ? ISO.open : null, openCrate, foot: footOf, screen: toScreen, dump: isoDump, state: () => ISO, level: isoLevel, fit: isoFit, go: isoGo, settle: isoPlace, zoomAt, activate };
"""

LEGEND = """
<div id="legend" role="dialog" aria-label="Legend of the isometric map"><button type="button" id="legend-close" style="float:right">Close</button>
<strong>How to read the isometric map</strong>
<table><thead><tr><th>In the picture</th><th>In the program</th></tr></thead><tbody>
<tr><td>Ground slab and its grid</td><td>The project (the system)</td></tr>
<tr><td>Level 4, top floor</td><td>Promises: what the entry points guarantee (one tile per promise feature)</td></tr>
<tr><td>Level 3, hexagonal prisms</td><td>Processes: one per entry point</td></tr>
<tr><td>Level 2, rooms in zones</td><td>Parts: one room per function, zones by crate and module, rooms in call order</td></tr>
<tr><td>Marks on a room, at every zoom</td><td>Its function's control skeleton. The line is the belt: steps in order, from the wall inward. Bar = a step; ring = a loop; diamond = a branch; triangle = an end; red tick = a <code>?</code> or panic exit; dashed mark = an opaque step; bright door in the wall = it does IO; dashed square = no body read</td></tr>
<tr><td>Added at middle zoom</td><td>Dot = a call; dashed line around steps = a loop's circuit, with a tick where it leaves</td></tr>
<tr><td>Added at near zoom</td><td>The selected room only: each condition, call and end in words, the same marks in the same places</td></tr>
<tr><td>Foundation: drums / boxes</td><td>Library functions / dependency functions the project calls</td></tr>
<tr><td>Crate blocks</td><td>In a workspace of several crates and more than 40 functions, each crate is one block with its verdict build's outline, and lines where a process crosses crates. Select a crate or zoom into it to open it: its rooms take its block's place, one crate at a time</td></tr>
<tr><td>Outside blocks, beside the parts floor</td><td>Code outside the project that its functions call: a box is a crate, a drum is a crate of Rattle's library. The outline is its status, as below: dotted = no verdict build was captured</td></tr>
<tr><td>Their outline</td><td>What the project's own evidence says of them: solid = a verdict of its own; long dashes = built as part of this build, no separate verdict captured; dotted = the build record doesn't mention its crate, or the library lists its module as <code>unproved</code></td></tr>
<tr><td>Foundation: pillars</td><td>Proof status of each function: solid lit = <code>verdict</code>, hollow dotted = <code>not-run</code>, dashed = <code>assumed</code>, broken = <code>build-failed</code> or another failure</td></tr>
<tr><td>Vertical shaft</td><td>A process: from its prism down to its entry function. Lit = the selected process; the marker is where the story is</td></tr>
<tr><td>Pipes between rooms</td><td>Calls that rad2v resolved; dashed pipes down = calls to the foundation</td></tr>
<tr><td>A pipe of dashes and dots</td><td>A call that comes after an ambiguous one in the same function: that earlier call may lead somewhere the map doesn't show</td></tr>
<tr><td>Small dashed cubes behind a room</td><td>Ambiguous calls and opaque steps: not known statically</td></tr>
<tr><td>Floating cubes beside the stack</td><td>Parts no process reaches</td></tr>
<tr><td>Notes at the right margin</td><td>The selected part's features, each a link to its sentence; hover or Tab to one for its full text and fact ids</td></tr>
<tr><td>Ring and glyph strips</td><td>The selection, its status, and how many steps, ends, calls and error exits its room draws</td></tr>
</tbody></table>
<p><strong>Channels.</strong> Shape is kind. Line style is status: <span class="sw"></span> solid = verdict,
<span class="sw" style="border-style:dotted"></span> dotted = not run, long dashes = library code built on the way, <span class="sw" style="border-style:dashed"></span> dashed = assumed or not known statically.
Position is level and call order. Color separates only the four fact kinds:
<span style="color:var(--k-derived)">derived (structure, calls)</span>, <span style="color:var(--k-contract)">contract</span>,
<span style="color:var(--k-status)">status</span>, <span style="color:var(--k-comment)">author's comment</span>; and the selection.</p>
<p><strong>Keys.</strong> In the map: drag or arrow keys to pan, wheel, pinch or <code>+</code>/<code>-</code> to zoom, <code>0</code> to fit,
Tab to go through the elements in story order, Enter to select. Anywhere: <code>j</code>/<code>k</code> walk the story.</p>
</div>
"""

TOOLBAR = (
    "<div id=\"isobar\" role=\"toolbar\" aria-label=\"Isometric map\">"
    "<button type=\"button\" id=\"iso-fit\" title=\"Fit (0)\">Fit</button>"
    "<button type=\"button\" id=\"iso-focus\" title=\"Zoom to the selection\">Focus selection</button>"
    "<button type=\"button\" id=\"iso-left\" title=\"Rotate a quarter turn left\">⟲</button>"
    "<button type=\"button\" id=\"iso-right\" title=\"Rotate a quarter turn right\">⟳</button>"
    "<button type=\"button\" id=\"iso-explode\" aria-pressed=\"false\" title=\"Spread the floors apart\">Explode</button>"
    "<select id=\"iso-floor\" aria-label=\"Floors shown\"><option value=\"all\">All floors</option><option value=\"promises\">Promises</option>"
    "<option value=\"processes\">Processes</option><option value=\"parts\">Parts</option><option value=\"slab\">The system</option>"
    "<option value=\"foundation\">Foundation</option></select>"
    "<button type=\"button\" id=\"iso-legend\">Legend</button>"
    "<span class=\"lvl\" id=\"isolvl\"></span></div>"
)


def section():
    """The isometric pane's markup."""
    return (
        "<section id=\"iso\" aria-label=\"Isometric map of the program\">" + TOOLBAR +
        "<svg id=\"isosvg\" tabindex=\"0\" role=\"application\" aria-roledescription=\"isometric map\" "
        "aria-label=\"Isometric map. Its text alternative is the story on the left; Tab goes through the elements in story order.\" "
        "aria-describedby=\"doc\"></svg><div id=\"isotip\" role=\"tooltip\"></div>" + LEGEND + "</section>"
    )
